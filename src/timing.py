import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
BUILD = ROOT / "build"

FPS = 24
LEAD_IN = 0.5
TAIL = 2.4

CHUNKS = json.loads((ASSETS / "narration.json").read_text())


def _place_chunks():
    clock = LEAD_IN
    words = []
    for chunk, following in zip(CHUNKS, CHUNKS[1:] + [None]):
        first, last = chunk["words"][0][1], chunk["words"][-1][2]
        chunk["film_start"] = clock
        words += [
            (text, round(start - first + clock, 3), round(end - first + clock, 3))
            for text, start, end in chunk["words"]
        ]
        clock += last - first
        if following:
            clock += following["words"][0][1] - last + chunk["extra_pause"]
    return words, clock + TAIL


def _plain_words(text):
    return re.sub(r"[^a-z0-9']", " ", text.lower()).split()


WORDS, DURATION = _place_chunks()
TOTAL_FRAMES = int(DURATION * FPS)
_SPOKEN = [(plain, word) for word in WORDS for plain in _plain_words(word[0])]


def frame(phrase, offset=0.0, end=False):
    wanted = _plain_words(phrase)
    for i in range(len(_SPOKEN) - len(wanted) + 1):
        match = _SPOKEN[i : i + len(wanted)]
        if [plain for plain, _ in match] == wanted:
            seconds = match[-1][1][2] if end else match[0][1][1]
            return round((seconds + offset) * FPS) + 1
    raise KeyError(phrase)
