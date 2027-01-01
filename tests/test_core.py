import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from asskit.core import (build_ass, merge_rows, parse_srt, parse_vtt,
                         shift_lines, to_srt, to_vtt, validate_lines)


def test_three_rows_and_timestamps():
    ass = build_ass([{"start": 0.5, "end": 3.0, "en": "Zip up your coat!",
                      "cn": "把外套拉链拉上！", "pinyin": "bǎ wàitào"}])
    assert "PlayResX: 1080" in ass
    assert "Dialogue: 0,0:00:00.50,0:00:03.00,EN,,0,0,0,,Zip up your coat!" in ass
    assert ",PY,," in ass and ",CN,," in ass


def test_optional_rows_skipped():
    ass = build_ass([{"start": 0, "end": 1, "en": "Hello!"}])
    assert ass.count("Dialogue:") == 1


def test_bad_timing_rejected():
    try:
        build_ass([{"start": 2, "end": 2, "en": "x"}])
    except ValueError:
        return
    raise AssertionError("expected ValueError")


SRT = """1
00:00:00,500 --> 00:00:03,000
Zip up <i>your</i> coat!

2
00:00:03,500 --> 00:00:05,250
Wash your
hands please.
"""


def test_parse_srt():
    lines = parse_srt(SRT)
    assert lines == [
        {"start": 0.5, "end": 3.0, "en": "Zip up your coat!"},
        {"start": 3.5, "end": 5.25, "en": "Wash your hands please."},
    ]


def test_parse_srt_crlf_bom_and_row():
    lines = parse_srt("\ufeff1\r\n00:00:01,000 --> 00:00:02,000\r\n你好\r\n", row="cn")
    assert lines == [{"start": 1.0, "end": 2.0, "cn": "你好"}]


def test_parse_srt_bad_timing():
    for bad in ("1\nnot a timing\nHi\n",
                "1\n00:00:02,000 --> 00:00:02,000\nHi\n"):
        try:
            parse_srt(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_merge_rows_by_overlap():
    en = parse_srt(SRT)
    cn = parse_srt("1\n00:00:00,600 --> 00:00:02,900\n把外套拉链拉上！\n\n"
                   "2\n00:00:09,000 --> 00:00:10,000\n单独一句\n", row="cn")
    merged = merge_rows(en, cn)
    assert merged[0]["cn"] == "把外套拉链拉上！"
    assert merged[-1] == {"start": 9.0, "end": 10.0, "cn": "单独一句"}
    assert "cn" not in en[0]  # inputs not mutated


VTT = """WEBVTT - demo

NOTE
a comment block

cue-1
00:00:00.500 --> 00:00:03.000 align:start position:0%
Zip up <i>your</i> coat!

00:03.500 --> 00:05.250
<v Narrator>Wash your
hands please.</v>
"""


def test_parse_vtt():
    lines = parse_vtt(VTT)
    assert lines == [
        {"start": 0.5, "end": 3.0, "en": "Zip up your coat!"},
        {"start": 3.5, "end": 5.25, "en": "Wash your hands please."},
    ]


def test_parse_vtt_hours_and_row():
    lines = parse_vtt("WEBVTT\n\n1:02:03.250 --> 1:02:04.000\n你好\n", row="cn")
    assert lines == [{"start": 3723.25, "end": 3724.0, "cn": "你好"}]


def test_parse_vtt_bad_timing():
    for bad in ("WEBVTT\n\n00:02.000 --> 00:02.000\nHi\n",
                "WEBVTT\n\n00:00:0X.000 --> 00:00:02.000\nHi\n"):
        try:
            parse_vtt(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_parse_vtt_bad_row():
    try:
        parse_vtt(VTT, row="fr")
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_shift_lines_positive_and_negative():
    lines = [{"start": 0.5, "end": 3.0, "en": "A"},
             {"start": 3.5, "end": 5.0, "en": "B"}]
    assert shift_lines(lines, 1.25) == [
        {"start": 1.75, "end": 4.25, "en": "A"},
        {"start": 4.75, "end": 6.25, "en": "B"}]
    assert lines[0]["start"] == 0.5  # inputs not mutated


def test_shift_lines_clamps_and_drops():
    lines = [{"start": 0.0, "end": 0.8, "en": "gone"},
             {"start": 0.5, "end": 3.0, "en": "clamped"}]
    assert shift_lines(lines, -1.0) == [{"start": 0.0, "end": 2.0, "en": "clamped"}]


def _pinyin_or_skip():
    try:
        import pypinyin  # noqa: F401
    except ImportError:
        return None
    from asskit.pinyin import fill_pinyin, to_pinyin
    return fill_pinyin, to_pinyin


def test_to_pinyin_tone_plain_and_punctuation():
    got = _pinyin_or_skip()
    if got is None:
        return  # optional dependency not installed
    _, to_pinyin = got
    assert to_pinyin("你好，世界！") == "nǐ hǎo shì jiè"
    assert to_pinyin("你好", style="plain") == "ni hao"
    assert to_pinyin("重庆") == "chóng qìng"  # polyphone, phrase-aware
    try:
        to_pinyin("你好", style="bogus")
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")


def test_fill_pinyin_only_missing_rows():
    got = _pinyin_or_skip()
    if got is None:
        return
    fill_pinyin, _ = got
    lines = [{"start": 0, "end": 1, "en": "Hello!", "cn": "你好"},
             {"start": 1, "end": 2, "en": "Bye!", "cn": "再见",
              "pinyin": "hand written"},
             {"start": 2, "end": 3, "en": "No Chinese here"}]
    out = fill_pinyin(lines)
    assert out[0]["pinyin"] == "nǐ hǎo"
    assert out[1]["pinyin"] == "hand written"  # hand-written wins
    assert "pinyin" not in out[2]
    assert "pinyin" not in lines[0]  # inputs not mutated


def test_validate_clean_lines():
    lines = [{"start": 0.0, "end": 2.0, "en": "Hello!"},
             {"start": 2.0, "end": 4.0, "en": "Bye!", "cn": "再见"}]
    assert validate_lines(lines) == []


def test_validate_flags_each_code():
    lines = [
        {"start": 2.0, "end": 2.0, "en": "bad"},          # bad_timing
        {"start": 3.0, "end": 4.0},                        # empty
        {"start": 5.0, "end": 6.0, "en": "first"},
        {"start": 5.5, "end": 6.5, "en": "overlap"},       # overlap
        {"start": 7.0, "end": 7.2, "en": "flash"},         # too_short
        {"start": 8.0, "end": 20.0, "en": "stale"},        # too_long
        {"start": 21.0, "end": 22.0, "en": "x" * 40},      # fast_text
    ]
    codes = [i["code"] for i in validate_lines(lines)]
    assert codes == ["bad_timing", "empty", "overlap", "too_short",
                     "too_long", "fast_text"]
    issues = validate_lines(lines)
    assert issues[3]["index"] == 4 and "duration" in issues[3]["message"]


def test_validate_thresholds_are_parameters():
    lines = [{"start": 0.0, "end": 1.0, "en": "x" * 30}]
    assert [i["code"] for i in validate_lines(lines)] == ["fast_text"]
    assert validate_lines(lines, max_cps=100.0) == []
    assert validate_lines(lines, max_cps=100.0, min_duration=2.0)[0]["code"] == "too_short"


EXPORT_LINES = [
    {"start": 0.5, "end": 3.0, "en": "Zip up your coat!", "cn": "把外套拉链拉上！"},
    {"start": 3.5, "end": 5.25, "en": "Wash your hands please."},
    {"start": 6.0, "end": 7.0, "cn": "只有中文"},
]


def test_to_srt_exact_and_skips_missing_row():
    assert to_srt(EXPORT_LINES) == (
        "1\n00:00:00,500 --> 00:00:03,000\nZip up your coat!\n\n"
        "2\n00:00:03,500 --> 00:00:05,250\nWash your hands please.\n")
    assert to_srt(EXPORT_LINES, row="cn") == (
        "1\n00:00:00,500 --> 00:00:03,000\n把外套拉链拉上！\n\n"
        "2\n00:00:06,000 --> 00:00:07,000\n只有中文\n")


def test_to_srt_round_trip():
    assert parse_srt(to_srt(EXPORT_LINES), row="en") == [
        {"start": 0.5, "end": 3.0, "en": "Zip up your coat!"},
        {"start": 3.5, "end": 5.25, "en": "Wash your hands please."}]


def test_to_vtt_exact_and_round_trip():
    vtt = to_vtt(EXPORT_LINES)
    assert vtt.startswith("WEBVTT\n\n1\n00:00:00.500 --> 00:00:03.000\n")
    assert parse_vtt(vtt, row="en") == [
        {"start": 0.5, "end": 3.0, "en": "Zip up your coat!"},
        {"start": 3.5, "end": 5.25, "en": "Wash your hands please."}]


def test_to_vtt_empty_is_header_only():
    assert to_vtt([], row="en") == "WEBVTT\n"
    assert to_srt([], row="en") == ""


def test_export_rejects_bad_timing_and_row():
    for fn in (to_srt, to_vtt):
        for bad_lines, kw in (([{"start": 2, "end": 2, "en": "x"}], {}),
                              ([{"start": -1, "end": 1, "en": "x"}], {}),
                              ([{"start": 0, "end": 1, "en": "x"}], {"row": "fr"})):
            try:
                fn(bad_lines, **kw)
            except ValueError:
                continue
            raise AssertionError(f"expected ValueError from {fn.__name__} {bad_lines} {kw}")


def test_export_hours_over_99_and_ms_rounding():
    out = to_srt([{"start": 360000.0, "end": 360001.5, "en": "late"}])
    assert "100:00:00,000 --> 100:00:01,500" in out


def test_validate_does_not_mutate():
    lines = [{"start": 0.0, "end": 0.1, "en": "hi"}]
    validate_lines(lines)
    assert lines == [{"start": 0.0, "end": 0.1, "en": "hi"}]


def test_rescale_lines_stretches_from_zero():
    from asskit.core import rescale_lines
    lines = [{"start": 10.0, "end": 12.0, "en": "a"},
             {"start": 100.0, "end": 104.0, "en": "b"}]
    out = rescale_lines(lines, 1.0427)
    assert abs(out[0]["start"] - 10.427) < 1e-9
    assert abs(out[1]["start"] - 104.27) < 1e-9
    assert abs(out[1]["end"] - 108.4408) < 1e-9
    assert lines[0]["start"] == 10.0  # input not mutated


def test_rescale_lines_anchor_and_identity():
    from asskit.core import rescale_lines
    lines = [{"start": 60.0, "end": 62.0, "en": "a"}]
    assert rescale_lines(lines, 1.0) == lines
    out = rescale_lines(lines, 2.0, anchor=60.0)
    assert out[0]["start"] == 60.0 and out[0]["end"] == 64.0


def test_rescale_lines_rejects_bad_factor():
    from asskit.core import rescale_lines
    for bad in (0, -1.5):
        try:
            rescale_lines([{"start": 0, "end": 1, "en": "x"}], bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for factor {bad}")
