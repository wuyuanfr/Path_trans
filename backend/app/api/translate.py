from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.core.translator import translate_text
from backend.app.db.models import TranslationRecord

router = APIRouter(prefix="/api/translate", tags=["translate"])

VALID_DOMAINS = {"medical", "pathology", "radiology", "lab", "pharmacy"}


class TranslateRequest(BaseModel):
    text: str
    direction: str = "en_to_zh"
    backend: str | None = None
    model_name: str | None = None
    domain: str = "medical"          # 改进②


class TermWarning(BaseModel):
    source: str
    expected: str
    status: str                      # ok / fixed / missing


class TranslateResponse(BaseModel):
    translated_text: str
    model_backend: str
    model_name: str
    tokens_used: int
    duration_ms: int
    segments_count: int              # 改进④
    term_warnings: list[TermWarning] # 改进③


@router.post("", response_model=TranslateResponse)
async def translate(req: TranslateRequest, db: Session = Depends(get_db)):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="文本不能为空")
    if req.direction not in ("en_to_zh", "zh_to_en"):
        raise HTTPException(status_code=400, detail="direction 必须是 en_to_zh 或 zh_to_en")
    domain = req.domain if req.domain in VALID_DOMAINS else "medical"

    try:
        result = await translate_text(
            text=req.text,
            direction=req.direction,
            db=db,
            backend=req.backend,
            model_name=req.model_name,
            domain=domain,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"翻译失败: {e}")

    return TranslateResponse(
        translated_text=result.translated_text,
        model_backend=result.model_backend,
        model_name=result.model_name,
        tokens_used=result.tokens_used,
        duration_ms=result.duration_ms,
        segments_count=result.segments_count,
        term_warnings=[TermWarning(**w) for w in result.term_warnings],
    )


@router.get("/history")
def get_history(
    skip: int = 0,
    limit: int = 50,
    direction: str | None = None,
    domain: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(TranslationRecord).order_by(TranslationRecord.created_at.desc())
    if direction:
        query = query.filter(TranslationRecord.direction == direction)
    if domain:
        query = query.filter(TranslationRecord.domain == domain)
    total = query.count()
    records = query.offset(skip).limit(limit).all()
    return {
        "total": total,
        "records": [
            {
                "id": r.id,
                "source_text": r.source_text[:200],
                "translated_text": r.translated_text[:200] if r.translated_text else "",
                "direction": r.direction,
                "domain": r.domain,
                "model_name": r.model_name,
                "duration_ms": r.duration_ms,
                "is_reviewed": r.is_reviewed,
                "created_at": r.created_at.isoformat(),
            }
            for r in records
        ],
    }


@router.get("/history/{record_id}")
def get_record(record_id: int, db: Session = Depends(get_db)):
    record = db.query(TranslationRecord).filter(TranslationRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    return {
        "id": record.id,
        "source_text": record.source_text,
        "translated_text": record.translated_text,
        "direction": record.direction,
        "domain": record.domain,
        "model_backend": record.model_backend,
        "model_name": record.model_name,
        "tokens_used": record.tokens_used,
        "duration_ms": record.duration_ms,
        "is_reviewed": record.is_reviewed,
        "review_note": record.review_note,
        "created_at": record.created_at.isoformat(),
    }


@router.patch("/history/{record_id}/review")
def review_record(
    record_id: int,
    reviewed_text: str,
    note: str = "",
    db: Session = Depends(get_db),
):
    record = db.query(TranslationRecord).filter(TranslationRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    record.translated_text = reviewed_text
    record.is_reviewed = True
    record.review_note = note
    db.commit()
    return {"status": "ok"}
