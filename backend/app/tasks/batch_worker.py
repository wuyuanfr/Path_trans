"""
批量翻译任务处理器

在 FastAPI BackgroundTasks 中运行，处理 CSV/TXT 文件批量翻译。
实时更新任务进度到数据库。
"""
from __future__ import annotations
import asyncio
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from backend.app.core.translator import translate_text
from backend.app.core.processors.csv_proc import read_csv, write_output as csv_write
from backend.app.core.processors.txt_proc import read_txt, write_output as txt_write
from backend.app.db.models import BatchTask, TaskStatus


async def run_batch_task(task_id: int, db: Session) -> None:
    """执行批量翻译任务（在后台运行）"""
    task = db.query(BatchTask).filter(BatchTask.id == task_id).first()
    if not task:
        return

    task.status = TaskStatus.RUNNING
    task.started_at = datetime.utcnow()
    db.commit()

    try:
        if task.source_format in ("csv", "xlsx", "xls"):
            await _process_csv(task, db)
        elif task.source_format == "txt":
            await _process_txt(task, db)
        else:
            raise ValueError(f"不支持的格式: {task.source_format}")

        task.status = TaskStatus.COMPLETED
        task.completed_at = datetime.utcnow()
    except Exception as e:
        task.status = TaskStatus.FAILED
        task.error_message = str(e)
        task.completed_at = datetime.utcnow()
    finally:
        db.commit()


async def _process_csv(task: BatchTask, db: Session) -> None:
    df, source_col = read_csv(task.source_file, task.source_column)
    translated_col = f"{source_col}_translated"
    task.total_rows = len(df)
    db.commit()

    results = []
    for i, text in enumerate(df[source_col].astype(str)):
        try:
            result = await translate_text(
                text=text,
                direction=task.direction,
                db=db,
                backend=task.model_backend,
                model_name=task.model_name,
                save_record=False,
            )
            results.append(result.translated_text)
        except Exception:
            results.append("")
            task.failed_rows += 1

        task.processed_rows = i + 1
        if (i + 1) % 10 == 0:
            db.commit()

    df[translated_col] = results
    output_path = _make_output_path(task.source_file)
    csv_write(df, output_path)
    task.output_file = output_path
    db.commit()


async def _process_txt(task: BatchTask, db: Session) -> None:
    segments = read_txt(task.source_file)
    task.total_rows = len(segments)
    db.commit()

    translated = []
    for i, seg in enumerate(segments):
        try:
            result = await translate_text(
                text=seg,
                direction=task.direction,
                db=db,
                backend=task.model_backend,
                model_name=task.model_name,
                save_record=False,
            )
            translated.append(result.translated_text)
        except Exception:
            translated.append(seg)
            task.failed_rows += 1

        task.processed_rows = i + 1
        if (i + 1) % 10 == 0:
            db.commit()

    output_path = _make_output_path(task.source_file)
    txt_write(translated, output_path)
    task.output_file = output_path
    db.commit()


def _make_output_path(source_path: str) -> str:
    p = Path(source_path)
    return str(p.parent / f"{p.stem}_translated{p.suffix}")
