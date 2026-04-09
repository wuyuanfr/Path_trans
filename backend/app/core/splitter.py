"""
改进④：长文本自动分段翻译

策略：
  1. 文本 ≤ SPLIT_THRESHOLD 字符 → 直接翻译
  2. 超过阈值 → 先按段落（空行）切分
  3. 仍过大的段落 → 按句子边界切分
  4. 将过短的片段合并，避免产生过多 API 调用
"""
from __future__ import annotations
import re

SPLIT_THRESHOLD = 1500   # 超过此字符数触发分段
MERGE_MIN = 300          # 小于此长度的片段尽量合并到前一段
SENTENCE_MAX = 1200      # 单句翻译的最大字符数（防止极长单句）

# 中英文句子边界（后接空格或行尾）
_SENTENCE_END = re.compile(r'(?<=[.!?。！？])\s+')
# 段落边界
_PARA_SPLIT = re.compile(r'\n\s*\n')


def split_text(text: str, max_chars: int = SPLIT_THRESHOLD) -> list[str]:
    """
    将长文本切分为可独立翻译的片段列表。
    短文本直接返回单元素列表，不做任何处理。
    """
    if len(text) <= max_chars:
        return [text]

    # 第一步：按段落切分
    paragraphs = [p.strip() for p in _PARA_SPLIT.split(text) if p.strip()]

    # 第二步：过大段落再按句子切分；合并过短片段
    chunks: list[str] = []
    buffer = ""

    for para in paragraphs:
        if len(para) > max_chars:
            # 先提交缓冲区
            if buffer:
                chunks.append(buffer)
                buffer = ""
            # 按句子切分大段落
            chunks.extend(_split_by_sentence(para, max_chars))
        else:
            candidate = (buffer + "\n\n" + para).strip() if buffer else para
            if len(candidate) <= max_chars:
                buffer = candidate
            else:
                if buffer:
                    chunks.append(buffer)
                buffer = para

    if buffer:
        chunks.append(buffer)

    return chunks if chunks else [text]


def _split_by_sentence(text: str, max_chars: int) -> list[str]:
    """按句子边界切分，合并短句，限制单段上限。"""
    raw_sentences = _SENTENCE_END.split(text)
    chunks: list[str] = []
    buffer = ""

    for sent in raw_sentences:
        sent = sent.strip()
        if not sent:
            continue
        # 单句超限：强制截断（极端情况）
        if len(sent) > SENTENCE_MAX:
            if buffer:
                chunks.append(buffer)
                buffer = ""
            # 按字符硬切
            for i in range(0, len(sent), SENTENCE_MAX):
                chunks.append(sent[i:i + SENTENCE_MAX])
            continue

        candidate = (buffer + " " + sent).strip() if buffer else sent
        if len(candidate) <= max_chars:
            buffer = candidate
        else:
            if buffer:
                chunks.append(buffer)
            buffer = sent

    if buffer:
        chunks.append(buffer)

    return chunks if chunks else [text]


def join_segments(segments: list[str], separator: str = "\n\n") -> str:
    """将各段翻译结果拼合为完整文本。"""
    return separator.join(s.strip() for s in segments if s.strip())
