import os
import asyncio
from pathlib import Path
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.db.models import BatchTask, TaskStatus
from backend.app.tasks.batch_worker import run_batch_task
from backend.app.config import get_settings

router = APIRouter(prefix="/api/documents", tags=["documents"])
settings = get_settings()

UPLOAD_DIR = Path("data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/upload")
async def upload_and_translate(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    direction: str = Form("en_to_zh"),
    backend: str = Form(None),
    model_name: str = Form(None),
    source_column: str = Form(None),
    db: Session = Depends(get_db),
):
    """上传文件并创建批量翻译任务"""
    suffix = Path(file.filename).suffix.lower().lstrip(".")
    if suffix not in ("csv", "txt", "xlsx", "xls"):
        raise HTTPException(status_code=400, detail="仅支持 CSV、TXT、XLSX 格式")

    save_path = UPLOAD_DIR / f"{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
    content = await file.read()
    save_path.write_bytes(content)

    _settings = settings
    task = BatchTask(
        task_name=file.filename,
        direction=direction,
        model_backend=backend or _settings.default_model_backend,
        model_name=model_name or (
            _settings.ollama_model if (backend or _settings.default_model_backend) == "ollama"
            else _settings.openai_model
        ),
        source_format=suffix,
        source_file=str(save_path),
        source_column=source_column,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    background_tasks.add_task(_run_task_bg, task.id)

    return {"task_id": task.id, "status": "pending"}


def _run_task_bg(task_id: int):
    """在后台线程中运行异步任务"""
    from backend.app.db.database import SessionLocal
    db = SessionLocal()
    try:
        asyncio.run(run_batch_task(task_id, db))
    finally:
        db.close()


@router.get("/tasks")
def list_tasks(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    total = db.query(BatchTask).count()
    tasks = (
        db.query(BatchTask)
        .order_by(BatchTask.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return {
        "total": total,
        "tasks": [_task_dict(t) for t in tasks],
    }


@router.get("/tasks/{task_id}")
def get_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(BatchTask).filter(BatchTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return _task_dict(task)


@router.get("/tasks/{task_id}/download")
def download_result(task_id: int, db: Session = Depends(get_db)):
    task = db.query(BatchTask).filter(BatchTask.id == task_id).first()
    if not task or task.status != TaskStatus.COMPLETED:
        raise HTTPException(status_code=404, detail="任务未完成或不存在")
    if not task.output_file or not Path(task.output_file).exists():
        raise HTTPException(status_code=404, detail="输出文件不存在")
    return FileResponse(
        path=task.output_file,
        filename=Path(task.output_file).name,
    )


def _task_dict(task: BatchTask) -> dict:
    progress = 0
    if task.total_rows > 0:
        progress = round(task.processed_rows / task.total_rows * 100, 1)
    return {
        "id": task.id,
        "task_name": task.task_name,
        "status": task.status,
        "direction": task.direction,
        "model_name": task.model_name,
        "source_format": task.source_format,
        "total_rows": task.total_rows,
        "processed_rows": task.processed_rows,
        "failed_rows": task.failed_rows,
        "progress": progress,
        "error_message": task.error_message,
        "created_at": task.created_at.isoformat(),
        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
    }
