"""
术语库查找与 Prompt 注入模块

改进①：编译正则索引缓存，单次扫描取代逐条匹配
改进②：领域感知 System Prompt（pathology/lab/radiology/pharmacy/medical）
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from sqlalchemy.orm import Session
from backend.app.db.models import TermEntry


@dataclass(frozen=True)
class TermData:
    """纯数据快照，不依赖 SQLAlchemy Session，可安全跨请求缓存。"""
    source_term: str
    target_term: str
    domain: str
    priority: int


# ── 索引缓存（存 TermData，而非 ORM 对象）────────────────────────────────────
_term_index_cache: dict[str, tuple[int, re.Pattern | None, dict[str, TermData]]] = {}
_cache_version: int = 0


def invalidate_term_index() -> None:
    """术语增删改后调用，使缓存失效。"""
    global _cache_version
    _cache_version += 1


def _build_index(
    direction: str, db: Session
) -> tuple[re.Pattern | None, dict[str, TermData]]:
    """
    构建编译正则索引，将 ORM 对象立即转为 TermData 纯数据。
    按源词长度降序，确保长词组（如 squamous cell carcinoma）先于短词（carcinoma）匹配。
    """
    rows = (
        db.query(TermEntry)
        .filter(TermEntry.direction == direction)
        .order_by(TermEntry.priority.desc())
        .all()
    )
    if not rows:
        return None, {}

    # 立即提取为纯数据，脱离 Session 生命周期
    terms = [
        TermData(
            source_term=r.source_term,
            target_term=r.target_term,
            domain=r.domain,
            priority=r.priority,
        )
        for r in rows
    ]

    term_map = {t.source_term.lower(): t for t in terms}
    sorted_terms = sorted(terms, key=lambda t: len(t.source_term), reverse=True)
    pattern = re.compile(
        "|".join(re.escape(t.source_term) for t in sorted_terms),
        re.IGNORECASE,
    )
    return pattern, term_map


def _get_index(
    direction: str, db: Session
) -> tuple[re.Pattern | None, dict[str, TermData]]:
    cached = _term_index_cache.get(direction)
    if cached is not None and cached[0] == _cache_version:
        return cached[1], cached[2]
    pattern, term_map = _build_index(direction, db)
    _term_index_cache[direction] = (_cache_version, pattern, term_map)
    return pattern, term_map


def find_matching_terms(
    text: str,
    direction: str,
    db: Session,
    max_terms: int = 20,
) -> list[TermData]:
    """改进①：单次正则扫描，O(n) 替代 O(n*m)。"""
    pattern, term_map = _get_index(direction, db)
    if pattern is None:
        return []

    matched: list[TermData] = []
    seen: set[str] = set()
    for m in pattern.finditer(text):
        key = m.group(0).lower()
        if key in term_map and key not in seen:
            seen.add(key)
            matched.append(term_map[key])
            if len(matched) >= max_terms:
                break
    return matched


# ── 改进②：领域感知 Prompt ────────────────────────────────────────────────────

_DOMAIN_INSTRUCTIONS: dict[str, dict[str, str]] = {
    "medical": {
        "en_to_zh": (
            "你是一位专业的医学翻译专家，精通临床医学、病理学、药学等领域。"
            "请将以下英文医学文本翻译为准确、规范的中文。\n"
            "要求：\n"
            "1. 使用标准医学术语，避免口语化表达\n"
            "2. 保留原文的专业性和精确性\n"
            "3. 专有名词、药品名称、检测指标等保持规范译法\n"
            "4. 只输出翻译结果，不添加任何解释或注释"
        ),
        "zh_to_en": (
            "You are a professional medical translator with expertise in clinical medicine, "
            "pathology, and pharmacology. "
            "Translate the following Chinese medical text into accurate, professional English.\n"
            "Requirements:\n"
            "1. Use standard medical terminology\n"
            "2. Maintain the precision and professionalism of the original\n"
            "3. Use proper English medical conventions\n"
            "4. Output only the translation, no explanations or annotations"
        ),
    },
    "pathology": {
        "en_to_zh": (
            "你是一位专业的病理学翻译专家，熟悉组织病理学、细胞病理学和分子病理学。"
            "请将以下病理报告/文本翻译为规范中文。\n"
            "要求：\n"
            "1. 使用中国病理学会推荐的标准术语\n"
            "2. 肿瘤分级（Grade I/II/III）、分期（Stage）保留原始格式\n"
            "3. 免疫组化标志物（ER、PR、HER2、Ki-67、PD-L1 等）保留英文缩写，"
            "首次出现时括号注中文全称\n"
            "4. 阳性（positive/+）译为阳性，阴性（negative/-）译为阴性\n"
            "5. 只输出翻译结果"
        ),
        "zh_to_en": (
            "You are a professional pathology translator with expertise in histopathology, "
            "cytopathology, and molecular pathology. "
            "Translate the following Chinese pathology report/text into professional English.\n"
            "Requirements:\n"
            "1. Use terminology consistent with WHO Classification standards\n"
            "2. Preserve tumor grade and stage notation (e.g., Grade II, pT2N1M0)\n"
            "3. IHC markers: use standard abbreviations (ER, PR, HER2, Ki-67)\n"
            "4. Render positive as 'positive', negative as 'negative'\n"
            "5. Output only the translation"
        ),
    },
    "radiology": {
        "en_to_zh": (
            "你是一位专业的放射学翻译专家，熟悉 CT、MRI、PET、超声等影像报告。"
            "请将以下影像报告/文本翻译为规范中文。\n"
            "要求：\n"
            "1. 解剖部位使用标准中文解剖术语\n"
            "2. 测量数值和单位保留原始格式（如 2.3 x 1.8 cm）\n"
            "3. 影像学描述词（如 hyperdense、T2 hyperintense）使用放射科标准译法\n"
            "4. Impression/Conclusion 部分译为印象/结论\n"
            "5. 只输出翻译结果"
        ),
        "zh_to_en": (
            "You are a professional radiology translator. "
            "Translate the following Chinese radiology report into professional English.\n"
            "Requirements:\n"
            "1. Use standard anatomical terminology\n"
            "2. Preserve all measurements and units exactly\n"
            "3. Use standard radiological descriptors (e.g., hyperdense, T2 hyperintense)\n"
            "4. Translate 印象/结论 as Impression/Conclusion\n"
            "5. Output only the translation"
        ),
    },
    "lab": {
        "en_to_zh": (
            "你是一位专业的医学检验翻译专家，熟悉临床生化、血液学、微生物学等检验报告。"
            "请将以下检验报告/文本翻译为规范中文。\n"
            "要求：\n"
            "1. 检验指标名称使用卫生健康委推荐标准术语\n"
            "2. 检测单位（mmol/L、g/dL 等）保留原始格式\n"
            "3. 参考区间（Reference Range）数值保留不翻译\n"
            "4. H（高）/L（低）等标注保留\n"
            "5. 只输出翻译结果"
        ),
        "zh_to_en": (
            "You are a professional clinical laboratory translator. "
            "Translate the following Chinese lab report/text into professional English.\n"
            "Requirements:\n"
            "1. Use IUPAC/IFCC standard terminology for test names\n"
            "2. Preserve all units exactly (mmol/L, g/dL, etc.)\n"
            "3. Keep reference range values unchanged\n"
            "4. Output only the translation"
        ),
    },
    "pharmacy": {
        "en_to_zh": (
            "你是一位专业的药学翻译专家，熟悉药品说明书、临床药理和药物不良反应报告。"
            "请将以下药学文本翻译为规范中文。\n"
            "要求：\n"
            "1. 药品通用名使用中国药典（ChP）收录名称\n"
            "2. 剂量、给药途径、频次格式保留（如 500 mg bid po）\n"
            "3. 药物相互作用、禁忌症等安全性信息措辞严格准确\n"
            "4. 只输出翻译结果"
        ),
        "zh_to_en": (
            "You are a professional pharmaceutical translator. "
            "Translate the following Chinese pharmaceutical text into professional English.\n"
            "Requirements:\n"
            "1. Use INN (International Nonproprietary Names) for drug names\n"
            "2. Preserve dosage, route, and frequency notation\n"
            "3. Translate safety information (contraindications, interactions) with precision\n"
            "4. Output only the translation"
        ),
    },
}


def build_system_prompt(
    direction: str,
    matched_terms: list[TermData],
    domain: str = "medical",
) -> str:
    """改进②：根据领域选择专业指令，再拼接术语约束。"""
    domain_prompts = _DOMAIN_INSTRUCTIONS.get(domain, _DOMAIN_INSTRUCTIONS["medical"])
    base = domain_prompts.get(direction, domain_prompts.get("en_to_zh", ""))

    if not matched_terms:
        return base

    term_lines = "\n".join(
        f"  - {t.source_term} -> {t.target_term}"
        for t in matched_terms
    )
    if direction == "en_to_zh":
        term_section = f"\n\n以下术语请严格按照对照表翻译：\n{term_lines}"
    else:
        term_section = f"\n\nPlease strictly follow this terminology reference:\n{term_lines}"

    return base + term_section
