from datetime import datetime
from sqlalchemy import String, Text, Integer, Float, DateTime, Boolean, Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.database import Base
import enum


class TranslationDirection(str, enum.Enum):
    EN_TO_ZH = "en_to_zh"
    ZH_TO_EN = "zh_to_en"


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class TranslationRecord(Base):
    """单条翻译记录（实时翻译历史）"""
    __tablename__ = "translation_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_text: Mapped[str] = mapped_column(Text, nullable=False)
    translated_text: Mapped[str] = mapped_column(Text, nullable=True)
    direction: Mapped[str] = mapped_column(String(20), default=TranslationDirection.EN_TO_ZH)
    model_backend: Mapped[str] = mapped_column(String(50), nullable=False)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), default="medical")
    tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    is_reviewed: Mapped[bool] = mapped_column(Boolean, default=False)
    review_note: Mapped[str] = mapped_column(Text, nullable=True)


class BatchTask(Base):
    """批量翻译任务"""
    __tablename__ = "batch_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    task_name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=TaskStatus.PENDING)
    direction: Mapped[str] = mapped_column(String(20), default=TranslationDirection.EN_TO_ZH)
    model_backend: Mapped[str] = mapped_column(String(50), nullable=False)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    source_format: Mapped[str] = mapped_column(String(20), nullable=False)  # csv, txt, xlsx, db
    source_file: Mapped[str] = mapped_column(String(500), nullable=True)
    source_column: Mapped[str] = mapped_column(String(100), nullable=True)  # for CSV/Excel
    total_rows: Mapped[int] = mapped_column(Integer, default=0)
    processed_rows: Mapped[int] = mapped_column(Integer, default=0)
    failed_rows: Mapped[int] = mapped_column(Integer, default=0)
    output_file: Mapped[str] = mapped_column(String(500), nullable=True)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)


class TermEntry(Base):
    """医学术语词条"""
    __tablename__ = "term_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_term: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    target_term: Mapped[str] = mapped_column(String(500), nullable=False)
    direction: Mapped[str] = mapped_column(String(20), default=TranslationDirection.EN_TO_ZH)
    domain: Mapped[str] = mapped_column(String(100), default="medical")  # medical, pathology, pharmacy, etc.
    definition: Mapped[str] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(200), nullable=True)  # e.g., "人工导入", "内置词典"
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    priority: Mapped[int] = mapped_column(Integer, default=1)  # higher = inject first
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
