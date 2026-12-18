"""Optional pinyin auto-generation for the middle subtitle row.

Requires the optional ``pypinyin`` dependency::

    pip install "ass-subtitle-kit[pinyin]"

Only lines that have Chinese text (``cn``) and no ``pinyin`` yet get a
generated row, so hand-written pinyin always wins. Punctuation is dropped
from the generated row (``你好，世界！`` -> ``nǐ hǎo shì jiè``); Latin words
and digits pass through unchanged. Polyphonic characters use pypinyin's
phrase-aware reading (重庆 -> chóng qìng, not zhòng qìng).
"""
from __future__ import annotations

import re

_STYLES = ("tone", "plain")
_KEEP = re.compile(r"[0-9A-Za-zÀ-ɏḀ-ỿ]")


def to_pinyin(text: str, style: str = "tone") -> str:
    """Return space-joined pinyin for a Chinese string.

    ``style="tone"`` keeps tone marks (nǐ hǎo); ``style="plain"`` strips
    them (ni hao). Raises ImportError with an install hint when the
    optional pypinyin dependency is missing.
    """
    if style not in _STYLES:
        raise ValueError(f"unknown pinyin style: {style!r} (want tone|plain)")
    try:
        from pypinyin import Style, lazy_pinyin
    except ImportError as e:
        raise ImportError(
            "pinyin auto-generation needs the optional pypinyin package: "
            'pip install "ass-subtitle-kit[pinyin]"') from e
    syllables = lazy_pinyin(
        text, style=Style.TONE if style == "tone" else Style.NORMAL)
    return " ".join(s for s in syllables if _KEEP.search(s))


def fill_pinyin(lines: list[dict], style: str = "tone") -> list[dict]:
    """Return copies of lines with missing pinyin generated from ``cn``.

    Lines that already have pinyin, or have no Chinese text, are returned
    unchanged. Inputs are not mutated.
    """
    out = []
    for line in lines:
        line = dict(line)
        cn = (line.get("cn") or "").strip()
        if cn and not (line.get("pinyin") or "").strip():
            generated = to_pinyin(cn, style=style)
            if generated:
                line["pinyin"] = generated
        out.append(line)
    return out
