"""CSV / Excel 文件处理器"""
from __future__ import annotations
import io
import pandas as pd
from pathlib import Path


def read_csv(file_path: str, column: str | None = None) -> tuple[pd.DataFrame, str]:
    """
    读取 CSV/Excel 文件。
    返回 (DataFrame, 实际使用的列名)
    """
    path = Path(file_path)
    if path.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(file_path)
    else:
        df = pd.read_csv(file_path, encoding="utf-8-sig")

    if column and column in df.columns:
        return df, column

    # 自动检测文本列
    text_cols = [c for c in df.columns if df[c].dtype == object]
    if not text_cols:
        raise ValueError("未找到可翻译的文本列")

    return df, text_cols[0]


def write_output(df: pd.DataFrame, output_path: str) -> None:
    """将结果写回 CSV"""
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
