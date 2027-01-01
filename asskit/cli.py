"""CLI: asskit lines.json -o subs.ass   (JSON list of timed lines)
       asskit subs.srt --cn-srt subs.zh.srt -o subs.ass   (SRT import)
       asskit subs.vtt --cn-srt subs.zh.vtt -o subs.ass   (WebVTT import)
       asskit lines.json --format srt --export-row cn -o subs.zh.srt
"""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .core import (build_ass, merge_rows, parse_srt, parse_vtt, rescale_lines,
                   shift_lines, to_srt, to_vtt, validate_lines)
from .pinyin import fill_pinyin


def _load(path: str, row: str) -> list[dict]:
    with open(path, encoding="utf-8-sig") as f:
        if path.lower().endswith(".srt"):
            return parse_srt(f.read(), row=row)
        if path.lower().endswith(".vtt"):
            return parse_vtt(f.read(), row=row)
        return json.load(f)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="asskit",
        description="Three-row (EN / pinyin / CN) ASS subtitles "
                    "for language-learning video, from JSON, SRT or WebVTT.")
    p.add_argument("--version", action="version", version=f"asskit {__version__}")
    p.add_argument("input", help="JSON [{start, end, en, cn, pinyin}, ...] "
                                 "or an .srt/.vtt file (fills the --row row)")
    p.add_argument("-o", "--out", default="subs.ass")
    p.add_argument("--row", choices=("en", "cn", "pinyin"), default="en",
                   help="which row an SRT/WebVTT input fills (default: en)")
    p.add_argument("--cn-srt", help="second SRT/WebVTT whose cues merge "
                                    "into the cn row")
    p.add_argument("--pinyin-srt",
                   help="second SRT/WebVTT whose cues merge into the pinyin row")
    p.add_argument("--auto-pinyin", action="store_true",
                   help="generate the pinyin row from cn where missing "
                        "(needs: pip install \"ass-subtitle-kit[pinyin]\")")
    p.add_argument("--pinyin-style", choices=("tone", "plain"), default="tone",
                   help="tone marks (nǐ hǎo, default) or plain (ni hao)")
    p.add_argument("--shift", type=float, default=0.0,
                   help="shift all cue times by this many seconds "
                        "(negative = earlier; cues ending before 0 are dropped)")
    p.add_argument("--scale", type=float, default=None,
                   help="rescale all cue times by this factor around 0 "
                        "(frame-rate conversion, e.g. 23.976->25 fps = "
                        "1.0427); applied after --shift")
    p.add_argument("--check", action="store_true",
                   help="lint the loaded lines (overlap, timing, reading "
                        "speed) and exit: 0 = clean, 1 = issues found; "
                        "no .ass file is written")
    p.add_argument("--format", choices=("ass", "srt", "vtt"), default="ass",
                   help="output format (default: ass); srt/vtt export a "
                        "single row (see --export-row) for YouTube and "
                        "other editors instead of the three-row ASS")
    p.add_argument("--export-row", choices=("en", "cn", "pinyin"),
                   default="en",
                   help="which row --format srt/vtt writes (default: en)")
    p.add_argument("--width", type=int, default=1080)
    p.add_argument("--height", type=int, default=1920)
    p.add_argument("--font", default="Noto Sans CJK SC")
    args = p.parse_args(argv)
    lines = _load(args.input, args.row)
    if args.cn_srt:
        lines = merge_rows(lines, _load(args.cn_srt, "cn"))
    if args.pinyin_srt:
        lines = merge_rows(lines, _load(args.pinyin_srt, "pinyin"))
    if args.shift:
        lines = shift_lines(lines, args.shift)
    if args.scale is not None:
        try:
            lines = rescale_lines(lines, args.scale)
        except ValueError as e:
            print(f"asskit: {e}", file=sys.stderr)
            return 2
    if args.auto_pinyin:
        try:
            lines = fill_pinyin(lines, style=args.pinyin_style)
        except ImportError as e:
            print(f"asskit: {e}", file=sys.stderr)
            return 2
    if args.check:
        issues = validate_lines(lines)
        for issue in issues:
            print(f"line {issue['index'] + 1}: [{issue['code']}] "
                  f"{issue['message']}")
        if issues:
            print(f"{len(issues)} issue(s) in {len(lines)} line(s)")
            return 1
        print(f"ok: {len(lines)} line(s), no issues")
        return 0
    if args.format == "srt":
        text = to_srt(lines, row=args.export_row)
    elif args.format == "vtt":
        text = to_vtt(lines, row=args.export_row)
    else:
        text = build_ass(lines, args.width, args.height, args.font)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(text)
    print(args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
