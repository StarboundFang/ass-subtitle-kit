"""CLI: asskit lines.json -o subs.ass  (JSON list of timed lines)."""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .core import build_ass


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="asskit",
        description="Three-row (EN / pinyin / CN) ASS subtitles "
                    "for language-learning video, from a JSON line list.")
    p.add_argument("--version", action="version", version=f"asskit {__version__}")
    p.add_argument("input", help="JSON file: [{start, end, en, cn, pinyin}, ...]")
    p.add_argument("-o", "--out", default="subs.ass")
    p.add_argument("--width", type=int, default=1080)
    p.add_argument("--height", type=int, default=1920)
    p.add_argument("--font", default="Noto Sans CJK SC")
    args = p.parse_args(argv)
    with open(args.input, encoding="utf-8") as f:
        lines = json.load(f)
    ass = build_ass(lines, args.width, args.height, args.font)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(ass)
    print(args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
