#!/usr/bin/env python3
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) < 2:
        print("NoneType failed")
        return 0
    p = Path(sys.argv[1])
    if not p.is_file():
        print("NoneType failed")
        return 0
    print(len(p.read_text(encoding="utf-8").splitlines()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
