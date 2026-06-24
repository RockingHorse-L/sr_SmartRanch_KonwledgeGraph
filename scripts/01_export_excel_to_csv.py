from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def export_excel_to_csv(input_xlsx: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    workbook = pd.ExcelFile(input_xlsx)

    for sheet_name in workbook.sheet_names:
        if sheet_name.strip().lower() == "readme":
            continue

        df = pd.read_excel(input_xlsx, sheet_name=sheet_name)
        for column in df.columns:
            if "date" in column.lower():
                df[column] = pd.to_datetime(df[column], errors="coerce").dt.strftime("%Y-%m-%d")

        output_path = output_dir / f"{sheet_name}.csv"
        df.to_csv(output_path, index=False, encoding="utf-8-sig")
        print(f"exported {sheet_name}: {len(df)} rows -> {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export every data sheet from the demo workbook to CSV.")
    parser.add_argument("--input", default="kg_demo_dataset.xlsx", type=Path)
    parser.add_argument("--output-dir", default="data/raw", type=Path)
    args = parser.parse_args()

    export_excel_to_csv(args.input, args.output_dir)


if __name__ == "__main__":
    main()
