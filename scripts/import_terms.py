"""
命令行工具：从 CSV 批量导入术语

用法：
    python scripts/import_terms.py --file terms.csv --direction en_to_zh --domain pathology
"""
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
from backend.app.db.database import SessionLocal, init_db
from backend.app.db.models import TermEntry


def main():
    parser = argparse.ArgumentParser(description="批量导入医学术语")
    parser.add_argument("--file", required=True, help="CSV 文件路径")
    parser.add_argument("--direction", default="en_to_zh", choices=["en_to_zh", "zh_to_en"])
    parser.add_argument("--domain", default="medical")
    args = parser.parse_args()

    init_db()
    df = pd.read_csv(args.file, encoding="utf-8-sig")
    assert "source_term" in df.columns and "target_term" in df.columns

    db = SessionLocal()
    added = skipped = 0
    for _, row in df.iterrows():
        src = str(row["source_term"]).strip()
        tgt = str(row["target_term"]).strip()
        if not src or not tgt:
            skipped += 1
            continue
        if db.query(TermEntry).filter(TermEntry.source_term == src, TermEntry.direction == args.direction).first():
            skipped += 1
            continue
        db.add(TermEntry(
            source_term=src, target_term=tgt,
            direction=args.direction, domain=args.domain,
            definition=str(row.get("definition", "")).strip(),
            source="CSV导入", is_verified=False,
        ))
        added += 1
    db.commit()
    db.close()
    print(f"完成：新增 {added} 条，跳过 {skipped} 条")


if __name__ == "__main__":
    main()
