import io
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
import pandas as pd

from backend.app.db.database import get_db
from backend.app.db.models import TermEntry
from backend.app.core.terminology import invalidate_term_index

router = APIRouter(prefix="/api/terminology", tags=["terminology"])


class TermCreate(BaseModel):
    source_term: str
    target_term: str
    direction: str = "en_to_zh"
    domain: str = "medical"
    definition: str = ""
    priority: int = 1


class TermUpdate(BaseModel):
    source_term: str | None = None
    target_term: str | None = None
    domain: str | None = None
    definition: str | None = None
    is_verified: bool | None = None
    priority: int | None = None


@router.get("")
def list_terms(
    skip: int = 0,
    limit: int = 100,
    direction: str | None = None,
    domain: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(TermEntry).order_by(TermEntry.priority.desc(), TermEntry.id.desc())
    if direction:
        query = query.filter(TermEntry.direction == direction)
    if domain:
        query = query.filter(TermEntry.domain == domain)
    if search:
        query = query.filter(
            TermEntry.source_term.ilike(f"%{search}%") |
            TermEntry.target_term.ilike(f"%{search}%")
        )
    total = query.count()
    terms = query.offset(skip).limit(limit).all()
    return {
        "total": total,
        "terms": [_term_dict(t) for t in terms],
    }


@router.post("")
def create_term(term: TermCreate, db: Session = Depends(get_db)):
    existing = db.query(TermEntry).filter(
        TermEntry.source_term == term.source_term,
        TermEntry.direction == term.direction,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="术语已存在")
    entry = TermEntry(**term.model_dump(), source="手动录入", is_verified=True)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    invalidate_term_index()          # ① 索引失效
    return _term_dict(entry)


@router.patch("/{term_id}")
def update_term(term_id: int, update: TermUpdate, db: Session = Depends(get_db)):
    entry = db.query(TermEntry).filter(TermEntry.id == term_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="术语不存在")
    for field, val in update.model_dump(exclude_none=True).items():
        setattr(entry, field, val)
    db.commit()
    invalidate_term_index()          # ① 索引失效
    return _term_dict(entry)


@router.delete("/{term_id}")
def delete_term(term_id: int, db: Session = Depends(get_db)):
    entry = db.query(TermEntry).filter(TermEntry.id == term_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="术语不存在")
    db.delete(entry)
    db.commit()
    invalidate_term_index()          # ① 索引失效
    return {"status": "ok"}


@router.post("/import")
async def import_terms(
    file: UploadFile = File(...),
    direction: str = "en_to_zh",
    domain: str = "medical",
    db: Session = Depends(get_db),
):
    """从 CSV 批量导入术语（格式：source_term, target_term[, definition]）"""
    content = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(content), encoding="utf-8-sig")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"文件读取失败: {e}")

    if "source_term" not in df.columns or "target_term" not in df.columns:
        raise HTTPException(status_code=400, detail="CSV 必须包含 source_term 和 target_term 列")

    added, skipped = 0, 0
    for _, row in df.iterrows():
        src = str(row["source_term"]).strip()
        tgt = str(row["target_term"]).strip()
        if not src or not tgt:
            skipped += 1
            continue
        existing = db.query(TermEntry).filter(
            TermEntry.source_term == src,
            TermEntry.direction == direction,
        ).first()
        if existing:
            skipped += 1
            continue
        entry = TermEntry(
            source_term=src,
            target_term=tgt,
            direction=direction,
            domain=domain,
            definition=str(row.get("definition", "")).strip(),
            source="CSV导入",
            is_verified=False,
        )
        db.add(entry)
        added += 1

    db.commit()
    if added > 0:
        invalidate_term_index()      # ① 索引失效
    return {"added": added, "skipped": skipped}


@router.get("/export")
def export_terms(
    direction: str | None = None,
    domain: str | None = None,
    db: Session = Depends(get_db),
):
    """导出术语库为 CSV"""
    query = db.query(TermEntry)
    if direction:
        query = query.filter(TermEntry.direction == direction)
    if domain:
        query = query.filter(TermEntry.domain == domain)
    terms = query.all()
    rows = [
        {
            "source_term": t.source_term,
            "target_term": t.target_term,
            "direction": t.direction,
            "domain": t.domain,
            "definition": t.definition or "",
            "is_verified": t.is_verified,
            "priority": t.priority,
        }
        for t in terms
    ]
    df = pd.DataFrame(rows)
    output = io.StringIO()
    df.to_csv(output, index=False, encoding="utf-8-sig")
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue().encode("utf-8-sig")]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=terminology_export.csv"},
    )


def _term_dict(t: TermEntry) -> dict:
    return {
        "id": t.id,
        "source_term": t.source_term,
        "target_term": t.target_term,
        "direction": t.direction,
        "domain": t.domain,
        "definition": t.definition,
        "source": t.source,
        "is_verified": t.is_verified,
        "priority": t.priority,
        "created_at": t.created_at.isoformat(),
    }
