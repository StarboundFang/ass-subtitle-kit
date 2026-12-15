import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from asskit.core import build_ass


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
