"""Build a three-row ASS subtitle file from timed lines.

Row layout (bottom-anchored, 1080x1920 canvas by default):
  English  56pt white       MarginV 250
  Pinyin   32pt light blue  MarginV 175
  Chinese  40pt pale yellow MarginV 100

Each input line is a dict: {"start": 0.0, "end": 2.5, "en": "...",
"cn": "...", "pinyin": "..."} — cn/pinyin optional. Times are seconds.
"""
from __future__ import annotations

import re

HEADER = """[Script Info]
Title: asskit three-row subtitles
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: EN,{font},56,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,1,2,40,40,250,1
Style: PY,{font},32,&H00F5D76E,&H000000FF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,2,1,2,40,40,175,1
Style: CN,{font},40,&H00A8E6FF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,1,2,40,40,100,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _ts(seconds: float) -> str:
    if seconds < 0:
        raise ValueError("negative timestamp")
    cs = int(round(seconds * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _clean(text: str) -> str:
    return text.replace("\n", r"\N").replace("{", "(").replace("}", ")")


def build_ass(lines: list[dict], width: int = 1080, height: int = 1920,
              font: str = "Noto Sans CJK SC") -> str:
    """Return the full .ass file content for the given timed lines."""
    out = [HEADER.format(w=width, h=height, font=font)]
    for line in lines:
        start, end = float(line["start"]), float(line["end"])
        if end <= start:
            raise ValueError(f"line end <= start: {line!r}")
        for key, style in (("en", "EN"), ("pinyin", "PY"), ("cn", "CN")):
            text = (line.get(key) or "").strip()
            if text:
                out.append(
                    f"Dialogue: 0,{_ts(start)},{_ts(end)},{style},,0,0,0,,"
                    f"{_clean(text)}"
                )
    return "\n".join(out) + "\n"


_SRT_TIME = re.compile(
    r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*"
    r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})")
_TAG = re.compile(r"<[^>]+>|\{\\[^}]*\}")


def _srt_seconds(h, m, sec, ms) -> float:
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms.ljust(3, "0")) / 1000


def parse_srt(text: str, row: str = "en") -> list[dict]:
    """Parse SRT content into timed lines for build_ass().

    `row` names which subtitle row the text fills: "en", "cn" or "pinyin".
    Handles BOM/CRLF, optional cue numbers, multi-line cues (joined with a
    space) and inline HTML/ASS override tags (stripped). Cues with no text
    left after stripping are skipped; malformed timing raises ValueError.
    """
    if row not in ("en", "cn", "pinyin"):
        raise ValueError(f"unknown row: {row!r}")
    lines = []
    for block in re.split(r"\n\s*\n", text.lstrip("\ufeff").replace("\r\n", "\n")):
        block = block.strip()
        if not block:
            continue
        rows = block.split("\n")
        if rows[0].strip().isdigit():
            rows = rows[1:]
        if not rows:
            continue
        m = _SRT_TIME.search(rows[0])
        if not m:
            raise ValueError(f"bad SRT timing line: {rows[0]!r}")
        start = _srt_seconds(*m.groups()[:4])
        end = _srt_seconds(*m.groups()[4:])
        if end <= start:
            raise ValueError(f"SRT cue end <= start: {rows[0]!r}")
        cue = " ".join(_TAG.sub("", r).strip() for r in rows[1:]).strip()
        cue = re.sub(r"\s+", " ", cue)
        if cue:
            lines.append({"start": start, "end": end, row: cue})
    return lines


_VTT_TIME = re.compile(
    r"(?:(\d+):)?(\d{1,2}):(\d{2})\.(\d{1,3})\s*-->\s*"
    r"(?:(\d+):)?(\d{1,2}):(\d{2})\.(\d{1,3})")
_VTT_SKIP = ("WEBVTT", "NOTE", "STYLE", "REGION")


def _vtt_seconds(h, m, sec, ms) -> float:
    return (int(h or 0) * 3600 + int(m) * 60 + int(sec)
            + int(ms.ljust(3, "0")) / 1000)


def parse_vtt(text: str, row: str = "en") -> list[dict]:
    """Parse WebVTT content into timed lines for build_ass().

    `row` names which subtitle row the text fills: "en", "cn" or "pinyin".
    Handles the WEBVTT header, NOTE/STYLE/REGION blocks, optional cue
    identifiers, cue settings after the end time (ignored), timestamps
    with or without an hours field, multi-line cues (joined with a space)
    and inline tags (stripped, incl. <v ...> voice spans). Blocks with no
    timing line are skipped; a cue whose end <= start raises ValueError.
    """
    if row not in ("en", "cn", "pinyin"):
        raise ValueError(f"unknown row: {row!r}")
    lines = []
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    for block in re.split(r"\n\s*\n", text):
        rows = [r for r in block.split("\n") if r.strip()]
        if not rows or rows[0].strip().startswith(_VTT_SKIP):
            continue
        t_idx = next((i for i, r in enumerate(rows) if "-->" in r), None)
        if t_idx is None:
            continue
        m = _VTT_TIME.search(rows[t_idx])
        if not m:
            raise ValueError(f"bad VTT timing line: {rows[t_idx]!r}")
        start = _vtt_seconds(*m.groups()[:4])
        end = _vtt_seconds(*m.groups()[4:])
        if end <= start:
            raise ValueError(f"VTT cue end <= start: {rows[t_idx]!r}")
        cue = " ".join(_TAG.sub("", r).strip() for r in rows[t_idx + 1:]).strip()
        cue = re.sub(r"\s+", " ", cue)
        if cue:
            lines.append({"start": start, "end": end, row: cue})
    return lines


def shift_lines(lines: list[dict], offset: float) -> list[dict]:
    """Return copies of `lines` with every start/end moved by `offset` seconds.

    For the common fix where subtitles were timed against a different cut
    of the audio/video and the whole track is early or late by a constant.
    A negative offset that would push a cue's start before 0 clamps that
    start to 0; a cue whose end would land at or before 0 is dropped.
    Inputs are not mutated; order is preserved.
    """
    out = []
    for line in lines:
        start, end = float(line["start"]) + offset, float(line["end"]) + offset
        if end <= 0:
            continue
        moved = dict(line)
        moved["start"], moved["end"] = max(start, 0.0), end
        out.append(moved)
    return out


def rescale_lines(lines: list[dict], factor: float,
                  anchor: float = 0.0) -> list[dict]:
    """Return copies of `lines` with times stretched by `factor` around `anchor`.

    For the frame-rate conversion case shift_lines() cannot fix: subtitles
    timed for a 23.976 fps cut drift further and further against a 25 fps
    cut, so each timestamp t becomes anchor + (t - anchor) * factor
    (25/23.976 ≈ 1.0427 in that direction). Unlike a constant shift, the
    correction grows with distance from the anchor, which is exactly how
    the drift accumulates. `factor` must be > 0; a rescaled cue whose end
    lands at or before its start raises ValueError instead of silently
    producing an unrenderable cue. Inputs are not mutated; order preserved.
    """
    if factor <= 0:
        raise ValueError(f"scale factor must be > 0: {factor!r}")
    out = []
    for line in lines:
        start = anchor + (float(line["start"]) - anchor) * factor
        end = anchor + (float(line["end"]) - anchor) * factor
        if end <= start:
            raise ValueError(f"rescale would invert line: {line!r}")
        moved = dict(line)
        moved["start"], moved["end"] = start, end
        out.append(moved)
    return out


def validate_lines(lines: list[dict], max_cps: float = 25.0,
                     min_duration: float = 0.4,
                     max_duration: float = 7.0) -> list[dict]:
    """Lint timed lines and return a list of issue dicts (empty = clean).

    Each issue is {"index": int, "code": str, "message": str} where index
    is the line's position in the input list. Checks, in input order:
      bad_timing  end <= start
      empty       no text in any of en/pinyin/cn
      overlap     start is before the previous non-empty cue ends
      too_short   duration < min_duration (flashes by before it can be read)
      too_long    duration > max_duration (stale cue, probably a missed cut)
      fast_text   a row's characters-per-second exceeds max_cps
                  (too much text to read in the time the cue is on screen)
    Inputs are not mutated. Thresholds are parameters so a fast-paced
    short-form pipeline and a slow read-along pipeline can lint differently.
    """
    issues = []
    prev_end = None
    for i, line in enumerate(lines):
        start, end = float(line["start"]), float(line["end"])
        texts = {k: (line.get(k) or "").strip() for k in ("en", "pinyin", "cn")}
        if end <= start:
            issues.append({"index": i, "code": "bad_timing",
                           "message": f"end ({end}) <= start ({start})"})
            continue
        if not any(texts.values()):
            issues.append({"index": i, "code": "empty",
                           "message": "no text in any row"})
            continue
        if prev_end is not None and start < prev_end:
            issues.append({"index": i, "code": "overlap",
                           "message": f"starts at {start} before previous cue "
                                      f"ends at {prev_end}"})
        prev_end = max(prev_end if prev_end is not None else end, end)
        duration = end - start
        if duration < min_duration:
            issues.append({"index": i, "code": "too_short",
                           "message": f"duration {duration:.2f}s < "
                                      f"{min_duration}s"})
        if duration > max_duration:
            issues.append({"index": i, "code": "too_long",
                           "message": f"duration {duration:.2f}s > "
                                      f"{max_duration}s"})
        for key, text in texts.items():
            if text and len(text) / duration > max_cps:
                issues.append({"index": i, "code": "fast_text",
                               "message": f"{key} row: {len(text)} chars in "
                                          f"{duration:.2f}s "
                                          f"({len(text) / duration:.1f} cps > "
                                          f"{max_cps})"})
    return issues


def _export_ts(seconds: float, sep: str) -> str:
    if seconds < 0:
        raise ValueError("negative timestamp")
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def _export(lines: list[dict], row: str, sep: str, header: str) -> str:
    if row not in ("en", "cn", "pinyin"):
        raise ValueError(f"unknown row: {row!r}")
    blocks = []
    for line in lines:
        text = (line.get(row) or "").strip()
        if not text:
            continue
        start, end = float(line["start"]), float(line["end"])
        if end <= start:
            raise ValueError(f"line end <= start: {line!r}")
        blocks.append(f"{len(blocks) + 1}\n"
                      f"{_export_ts(start, sep)} --> {_export_ts(end, sep)}\n"
                      f"{text}")
    if header:
        blocks.insert(0, header)
    return "\n\n".join(blocks) + "\n" if blocks else (header + "\n" if header else "")


def to_srt(lines: list[dict], row: str = "en") -> str:
    """Serialize timed lines to SRT text for one row (default: en).

    The reverse of parse_srt(): lines missing that row (or with empty
    text) are skipped, remaining cues are renumbered from 1, and bad
    timing (end <= start, negative times) raises ValueError. Round-trips:
    parse_srt(to_srt(lines, row), row=row) returns the timed lines for
    that row.
    """
    return _export(lines, row, ",", "")


def to_vtt(lines: list[dict], row: str = "en") -> str:
    """Serialize timed lines to WebVTT text for one row (default: en).

    Same contract as to_srt(), with a WEBVTT header and '.' millisecond
    separator. Round-trips through parse_vtt().
    """
    return _export(lines, row, ".", "WEBVTT")


def merge_rows(primary: list[dict], secondary: list[dict]) -> list[dict]:
    """Attach each secondary line's text row to the primary line it overlaps.

    Lets an English SRT and a Chinese SRT become one three-row timeline:
    a secondary cue joins the primary cue with the largest time overlap;
    cues overlapping nothing are appended as their own lines. Result is
    sorted by start time. Inputs are not mutated.
    """
    out = [dict(line) for line in primary]
    for sec in secondary:
        best, best_overlap = None, 0.0
        for line in out:
            overlap = min(line["end"], sec["end"]) - max(line["start"], sec["start"])
            if overlap > best_overlap:
                best, best_overlap = line, overlap
        if best is None:
            out.append(dict(sec))
        else:
            for key in ("en", "cn", "pinyin"):
                if sec.get(key) and not best.get(key):
                    best[key] = sec[key]
    return sorted(out, key=lambda l: (l["start"], l["end"]))
