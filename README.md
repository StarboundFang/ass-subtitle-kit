# ass-subtitle-kit

Three-row ASS subtitles for language-learning video: English on top, pinyin
in the middle, Chinese at the bottom — the layout used by children's English
shorts, generated from a simple JSON line list or existing SRT files instead
of hand-edited in a subtitle editor.

Built for a daily children's-English video pipeline where every episode ships
with follow-along subtitles a parent can read with their kid.

## Usage

```bash
pip install .   # from source
asskit examples/lines.json -o subs.ass
ffmpeg -i clip.mp4 -vf "ass=subs.ass" -c:a copy out.mp4
```

Already have SRT subtitles? Import them directly — a second SRT merges
into the Chinese row by time overlap (same for `--pinyin-srt`):

```bash
asskit examples/en.srt --cn-srt examples/zh.srt -o subs.ass
```

WebVTT works the same way (the format YouTube and most transcription
tools export) — file type is picked by extension, and the merge flags
accept `.vtt` too:

```bash
asskit examples/en.vtt --cn-srt examples/zh.srt -o subs.ass
```

Subtitles timed against a different cut? Shift the whole track by a
constant offset (negative = earlier; a cue pushed fully before 0 is
dropped, a cue crossing 0 is clamped to start at 0):

```bash
asskit examples/en.srt --cn-srt examples/zh.srt --shift 1.5 -o subs.ass
asskit examples/en.srt --shift -0.8 -o subs.ass   # track runs late
```

Timed for a different frame rate, so the drift grows the longer the
video runs? A constant shift can't fix that — rescale instead. Every
timestamp is stretched by a factor around 0 (23.976 → 25 fps is
`25 / 23.976 ≈ 1.0427`); `--shift` still applies first if both are off:

```bash
asskit examples/en.srt --cn-srt examples/zh.srt --scale 1.0427 -o subs.ass
```

Not sure the timings are sane? Lint them before rendering — `--check`
reports overlapping cues, bad/empty cues, cues too short to read or too
long to be current, and rows too dense to read in their on-screen time
(characters-per-second). Exit code is 0 when clean, 1 when issues are
found, and no `.ass` file is written:

```bash
asskit examples/en.srt --cn-srt examples/zh.srt --check
# ok: 12 line(s), no issues
asskit messy.srt --check
# line 4: [overlap] starts at 12.0 before previous cue ends at 13.5
```

Need the subtitles back out as plain SRT or WebVTT — for a YouTube
upload, or to keep editing in another tool? Export a single row
(lines missing that row are skipped, cues renumbered from 1):

```bash
asskit examples/lines.json --format srt -o subs.en.srt            # English row
asskit examples/lines.json --format vtt --export-row cn -o subs.zh.vtt
```

No pinyin row yet? Generate it from the Chinese row (optional dependency,
hand-written pinyin always wins):

```bash
pip install ".[pinyin]"   # adds pypinyin
asskit examples/en.srt --cn-srt examples/zh.srt --auto-pinyin -o subs.ass
asskit lines.json --auto-pinyin --pinyin-style plain -o subs.ass  # ni hao
```

Input is a JSON list of timed lines (seconds); `cn` and `pinyin` are optional:

```json
[{"start": 0.5, "end": 3.0, "en": "Zip up your coat!",
  "cn": "把外套拉链拉上！", "pinyin": "bǎ wàitào lāliàn lā shàng"}]
```

## Layout (1080x1920 default)

| Row | Size | Color | MarginV |
|-----|------|-------|---------|
| English | 56pt bold | white | 250 |
| Pinyin | 32pt | light blue | 175 |
| Chinese | 40pt bold | pale yellow | 100 |

Canvas size and font are CLI options (`--width --height --font`).

## Python API

```python
from asskit.core import (build_ass, merge_rows, parse_srt, parse_vtt,
                         rescale_lines, shift_lines, to_srt, to_vtt,
                         validate_lines)
from asskit.pinyin import fill_pinyin        # optional: needs pypinyin
lines = merge_rows(parse_srt(en_srt_text), parse_srt(zh_srt_text, row="cn"))
lines = parse_vtt(vtt_text)                  # WebVTT input, same line dicts
lines = fill_pinyin(lines)                  # 你好 -> nǐ hǎo, where missing
lines = shift_lines(lines, 1.5)             # whole track 1.5s later
lines = rescale_lines(lines, 1.0427)        # or stretch: 23.976 -> 25 fps
issues = validate_lines(lines)              # [] = clean; thresholds are params
ass_text = build_ass(lines)          # str, ready to write as .ass
srt_text = to_srt(lines, row="cn")   # export one row back to SRT / WebVTT
vtt_text = to_vtt(lines)             # round-trips through parse_vtt()
```

## License

MIT
