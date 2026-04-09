"""
翻译引擎 - 统一入口

串联四项改进：
  ① 术语索引缓存（在 terminology.py 中）
  ② 领域感知 Prompt
  ③ 翻译后术语验证
  ④ 长文本自动分段
"""
from __future__ import annotations
import time
from sqlalchemy.orm import Session

from backend.app.config import get_settings
from backend.app.core.models.base import BaseTranslationModel, TranslationResult
from backend.app.core.models.ollama import OllamaModel
from backend.app.core.models.openai_compat import OpenAICompatModel
from backend.app.core.terminology import find_matching_terms, build_system_prompt
from backend.app.core.splitter import split_text, join_segments
from backend.app.core.postprocess import verify_and_fix
from backend.app.db.models import TranslationRecord

settings = get_settings()

_model_cache: dict[str, BaseTranslationModel] = {}


def get_model(backend: str | None = None, model_name: str | None = None) -> BaseTranslationModel:
    backend = backend or settings.default_model_backend
    if backend == "ollama":
        model_name = model_name or settings.ollama_model
        key = f"ollama:{model_name}"
        if key not in _model_cache:
            _model_cache[key] = OllamaModel(
                base_url=settings.ollama_base_url,
                model=model_name,
                timeout=settings.translation_timeout,
            )
    else:
        model_name = model_name or settings.openai_model
        key = f"openai:{model_name}"
        if key not in _model_cache:
            _model_cache[key] = OpenAICompatModel(
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
                model=model_name,
                timeout=settings.translation_timeout,
            )
    return _model_cache[key]


async def _translate_segment(
    model: BaseTranslationModel,
    segment: str,
    direction: str,
    domain: str,
    db: Session,
) -> tuple[TranslationResult, list[dict]]:
    """翻译单个文本段，返回结果和术语警告。"""
    matched_terms = find_matching_terms(segment, direction, db)       # ①
    system_prompt = build_system_prompt(direction, matched_terms, domain)  # ②

    result = await model.translate(
        text=segment,
        direction=direction,
        system_prompt=system_prompt,
        temperature=settings.temperature,
        max_tokens=settings.max_tokens,
    )

    fixed_text, warnings = verify_and_fix(                            # ③
        result.translated_text, matched_terms, direction
    )
    result.translated_text = fixed_text
    return result, warnings


async def translate_text(
    text: str,
    direction: str,
    db: Session,
    backend: str | None = None,
    model_name: str | None = None,
    domain: str = "medical",
    save_record: bool = True,
) -> TranslationResult:
    """
    翻译文本（支持长文本自动分段）。

    参数：
        domain: medical / pathology / radiology / lab / pharmacy
    """
    model = get_model(backend, model_name)

    # 改进④：长文本分段
    segments = split_text(text)

    start = time.monotonic()

    if len(segments) == 1:
        # 短文本：直接翻译
        result, warnings = await _translate_segment(model, text, direction, domain, db)
        result.segments_count = 1
        result.term_warnings = warnings
    else:
        # 长文本：逐段翻译后合并
        translated_parts: list[str] = []
        all_warnings: list[dict] = []
        total_tokens = 0
        last_result = None

        for segment in segments:
            seg_result, seg_warnings = await _translate_segment(
                model, segment, direction, domain, db
            )
            translated_parts.append(seg_result.translated_text)
            all_warnings.extend(seg_warnings)
            total_tokens += seg_result.tokens_used
            last_result = seg_result

        result = TranslationResult(
            translated_text=join_segments(translated_parts),
            model_backend=last_result.model_backend,
            model_name=last_result.model_name,
            tokens_used=total_tokens,
            duration_ms=int((time.monotonic() - start) * 1000),
            segments_count=len(segments),
            term_warnings=all_warnings,
        )

    if save_record:
        missing_count = sum(1 for w in result.term_warnings if w["status"] == "missing")
        record = TranslationRecord(
            source_text=text,
            translated_text=result.translated_text,
            direction=direction,
            model_backend=result.model_backend,
            model_name=result.model_name,
            domain=domain,
            tokens_used=result.tokens_used,
            duration_ms=result.duration_ms,
        )
        db.add(record)
        db.commit()

    return result
