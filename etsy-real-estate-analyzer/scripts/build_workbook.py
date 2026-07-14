"""Builds the final distributable workbook."""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from rental_analyzer.workbook import build_workbook

OUTPUT_PATH = pathlib.Path(__file__).resolve().parent.parent / "dist" / "rental-property-analyzer.xlsx"


def main() -> None:
    OUTPUT_PATH.parent.mkdir(exist_ok=True)
    wb = build_workbook()
    wb.save(str(OUTPUT_PATH))
    print(f"Wrote {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
