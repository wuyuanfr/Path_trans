"""
改进③：翻译后术语验证

逻辑：
  - 遍历本次翻译命中的术语，检查对应 target_term 是否出现在译文中
  - 分三种状态：ok / fixed（自动修正）/ missing（需人工核查）
  - 仅当 target_term 具有唯一性（不是高频通用词）时才尝试自动修正
  - 绝不暴力替换有歧义的词，宁可报 missing 让人工介入

自动修正适用条件（同时满足）：
  1. target_term 长度 ≥ 3 字符（避免单字母/单字替换出错）
  2. target_term 不在通用高频词黑名单中
  3. 译文中能找到 source_term 的对应位置附近存在可替换目标
     （简化实现：确认 target 完全不在译文中再替换）
"""
from __future__ import annotations
import re
from backend.app.core.terminology import TermData

# 不做自动替换的通用高频词（太短或语义过于宽泛）
_SKIP_AUTO_FIX = {
    # 中文高频词
    "炎", "癌", "瘤", "症", "病", "术", "素",
    # 英文高频词
    "the", "and", "of", "in", "a", "an", "to", "is",
}


def verify_and_fix(
    translated: str,
    matched_terms: list[TermData],
    direction: str,
) -> tuple[str, list[dict]]:
    """
    检验译文中的术语使用情况，尝试自动修正可修复的缺失。

    返回：
        (fixed_text, warnings)
        warnings 中每条包含：source, expected, status ("ok"/"fixed"/"missing")
    """
    result = translated
    warnings: list[dict] = []

    for term in matched_terms:
        target = term.target_term
        source = term.source_term

        # 检测 target_term 是否存在于译文（EN 目标不区分大小写）
        if direction == "zh_to_en":
            found = bool(re.search(re.escape(target), result, re.IGNORECASE))
        else:
            found = target in result

        if found:
            warnings.append({"source": source, "expected": target, "status": "ok"})
            continue

        # 尝试自动修正
        if _can_auto_fix(target):
            fixed_result = _attempt_fix(result, source, target, direction)
            if fixed_result != result:
                result = fixed_result
                warnings.append({"source": source, "expected": target, "status": "fixed"})
                continue

        # 无法自动修正，标记为 missing
        warnings.append({"source": source, "expected": target, "status": "missing"})

    return result, warnings


def _can_auto_fix(target: str) -> bool:
    """判断该术语是否适合自动替换。"""
    if len(target) < 3:
        return False
    if target.lower() in _SKIP_AUTO_FIX or target in _SKIP_AUTO_FIX:
        return False
    return True


def _attempt_fix(
    text: str,
    source: str,
    target: str,
    direction: str,
) -> str:
    """
    在已知 target 不存在于译文时，尝试寻找并替换常见变体。

    策略：
    - EN→ZH：如果存在已知的同义变体（如 "adenoma" → "腺瘤" 但模型写了 "腺体瘤"），
      不做替换（无法枚举所有变体），直接返回原文。
    - ZH→EN：如果 source（中文）的直接对应英文被替换为同义词，同样不干预。

    当前实现：仅处理最简单的情况——译文中出现了 source_term 本身未被翻译。
    例如："The adenocarcinoma..." 被错误保留为英文原文时，直接替换为 target。
    """
    if direction == "en_to_zh":
        # 如果模型把英文术语原样保留在中文译文中，直接替换
        pattern = re.compile(re.escape(source), re.IGNORECASE)
        if pattern.search(text):
            return pattern.sub(target, text)
    else:
        # 如果模型把中文术语原样保留在英文译文中，直接替换
        if source in text:
            return text.replace(source, target)

    return text  # 无法确定修复方案，返回原文
