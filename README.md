# ass-subtitle-kit

Three-row ASS subtitles for language-learning video: English on top, pinyin
in the middle, Chinese at the bottom — the layout used by children's English
shorts, generated from a simple JSON line list instead of hand-edited in a
subtitle editor.

Built for a daily children's-English video pipeline where every episode ships
with follow-along subtitles a parent can read with their kid.

## Usage

```bash
pip install .   # from source
asskit examples/lines.json -o subs.ass
ffmpeg -i clip.mp4 -vf "ass=subs.ass" -c:a copy out.mp4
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
from asskit.core import build_ass
ass_text = build_ass(lines)          # str, ready to write as .ass
```

## License

MIT
