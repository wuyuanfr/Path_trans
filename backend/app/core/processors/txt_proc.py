"""TXT 文本文件处理器"""
from pathlib import Path


def read_txt(file_path: str, split_by: str = "\n\n") -> list[str]:
    """
    读取 TXT 文件并分段。
    默认按空行分段（段落模式）；可指定分隔符。
    """
    text = Path(file_path).read_text(encoding="utf-8")
    if split_by == "line":
        segments = [line.strip() for line in text.splitlines() if line.strip()]
    else:
        segments = [s.strip() for s in text.split(split_by) if s.strip()]
    return segments


def write_output(segments: list[str], output_path: str) -> None:
    """将翻译后的段落写回 TXT"""
    Path(output_path).write_text("\n\n".join(segments), encoding="utf-8")
