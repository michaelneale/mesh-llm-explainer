import ast
import json
import re
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path

import mlx_whisper

from audio import RATE, decode
from timing import ASSETS, plain_words

MODEL = "mlx-community/whisper-large-v3-turbo"
VOICE = ASSETS / "voice.mp3"
SCRIPT = ASSETS / "script.txt"
NARRATION = ASSETS / "narration.json"
WORD_SLACK = 0.02
PHRASE_SLACK = 0.15


def read_script():
    words, pauses = [], {}
    for pause, word in re.findall(r"\[pause ([\d.]+)\]|(\S+)", SCRIPT.read_text()):
        if pause:
            pauses[len(words) - 1] = float(pause)
        elif plain_words(word):
            words.append(word)
    return words, pauses


def spread(tokens, start, end):
    letters = sum(map(len, tokens))
    spans = []
    for token in tokens:
        spans.append((start, start + (end - start) * len(token) / letters))
        start = spans[-1][1]
    return spans


def transcribe():
    result = mlx_whisper.transcribe(
        str(VOICE), path_or_hf_repo=MODEL, word_timestamps=True, condition_on_previous_text=False
    )
    tokens, spans = [], []
    for segment in result["segments"]:
        for word in segment["words"]:
            heard = plain_words(word["word"])
            tokens += heard
            spans += spread(heard, float(word["start"]), float(word["end"]))
    return tokens, spans


def trim(start, end, silences, slack):
    for quiet, loud in silences:
        if quiet - slack <= start < loud < end:
            start = loud
        if start < quiet < end <= loud + slack:
            end = quiet
    return start, end


def align(words, heard, heard_spans, silences, duration):
    tokens = [token for word in words for token in plain_words(word)]
    matcher = SequenceMatcher(None, tokens, heard, autojunk=False)
    if matcher.ratio() < 0.8:
        sys.exit("The recording doesn't match assets/script.txt.")
    spans = []
    for kind, i, i_end, j, j_end in matcher.get_opcodes():
        if kind == "equal":
            spans += heard_spans[j:j_end]
        elif i_end > i:
            wanted, instead = tokens[i:i_end], " ".join(heard[j:j_end])
            if not re.search(r"\d", instead):
                print(f'Script says "{" ".join(wanted)}", recording sounds like "{instead}"')
            start = heard_spans[j - 1][1] if j else 0
            end = heard_spans[j_end][0] if j_end < len(heard) else duration
            spans += spread(wanted, *trim(start, end, silences, PHRASE_SLACK))
    remaining = iter(spans)
    timed = []
    for word in words:
        parts = [next(remaining) for _ in plain_words(word)]
        timed.append([word, *trim(parts[0][0], parts[-1][1], silences, WORD_SLACK)])
    return timed


def find_silences():
    command = ["ffmpeg", "-hide_banner", "-nostats", "-i", VOICE]
    command += ["-af", "silencedetect=n=-42dB:d=0.12", "-f", "null", "-"]
    report = subprocess.run(command, capture_output=True, text=True, check=True).stderr
    starts, ends = (re.findall(rf"silence_{edge}: ([\d.]+)", report) for edge in ("start", "end"))
    return [(float(start), float(end)) for start, end in zip(starts, ends)]


def split_chunks(timed, pauses):
    chunks = [[]]
    for i, word in enumerate(timed):
        chunks[-1].append(word)
        if word[0][-1] in ".?!" or i in pauses:
            chunks.append([])
    return [chunk for chunk in chunks if chunk]


def snap_gaps(chunks, silences, duration):
    gaps = []
    for chunk, following in zip(chunks, chunks[1:]):
        last, first = chunk[-1], following[0]
        between = [s for s in silences if last[1] < s[0] < first[2] and last[2] - 0.12 < s[1] < first[2]]
        if between:
            last[2], first[1] = max(between, key=lambda s: s[1] - s[0])
        gaps.append((last[2], first[1]))
    final = chunks[-1][-1]
    final[2] = max((quiet for quiet, _ in silences if quiet > final[1]), default=final[2])
    return [(0, chunks[0][0][1]), *gaps, (final[2], duration)]


def write_narration(chunks, gaps, pauses):
    lines, spoken = [], 0
    for chunk, before, after in zip(chunks, gaps, gaps[1:]):
        spoken += len(chunk)
        start, end = chunk[0][1], chunk[-1][2]
        cut = [max(sum(before) / 2, start - 0.12), min(sum(after) / 2, end + 0.3)]
        entry = {
            "cut": [round(edge, 3) for edge in cut],
            "extra_pause": pauses.get(spoken - 1, 0),
            "words": [[word, round(a, 3), round(b, 3)] for word, a, b in chunk],
        }
        lines.append("  " + json.dumps(entry, ensure_ascii=False))
    NARRATION.write_text("[\n" + ",\n".join(lines) + "\n]\n")


def broken_cues(words):
    spoken = " ".join(token for word in words for token in plain_words(word))
    for path in sorted(Path(__file__).parent.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "frame":
                phrase = getattr(node.args[0], "value", None)
                if isinstance(phrase, str) and f" {' '.join(plain_words(phrase))} " not in f" {spoken} ":
                    yield f'src/{path.name}:{node.lineno}: "{phrase}"'


def main():
    words, pauses = read_script()
    duration = len(decode(VOICE)) / RATE
    silences = find_silences()
    chunks = split_chunks(align(words, *transcribe(), silences, duration), pauses)
    write_narration(chunks, snap_gaps(chunks, silences, duration), pauses)
    broken = list(broken_cues(words))
    if broken:
        sys.exit("\n".join(["These cues are no longer in the script. Point them at new words:", *broken]))


if __name__ == "__main__":
    main()
