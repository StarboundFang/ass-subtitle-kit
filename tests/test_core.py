import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from asskit.core import build_ass, merge_rows, parse_srt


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
