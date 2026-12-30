# Mesh LLM explainer

A 2:03 narrated video about [Mesh LLM](https://meshllm.cloud), built with Python and Blender.

## Render

Needs macOS or Windows, [Blender 5.3](https://www.blender.org/download/), ffmpeg and Python 3.12.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./render.sh draft
./render.sh
```

Videos land in `build/`. A draft takes about 6 minutes and the full render about 50 on an Apple silicon Mac.
Finished frames are reused, so delete `build/full` (or `build/draft`) after changing a scene.

If Blender isn't in `/Applications`, set `BLENDER` to its executable.

On Windows, run the same commands in Git Bash, with `python -m venv .venv && source .venv/Scripts/activate` as the first line.
`BLENDER` is only needed if Blender isn't in `C:\Program Files\Blender Foundation\Blender 5.3`. The text uses Segoe UI there, because Avenir Next only ships with macOS.

## Changing the script

1. Edit `assets/script.txt`. Add `[pause 0.5]` anywhere you want extra seconds of silence. It is added to any silence already in the recording.
2. Record it and replace `assets/voice.mp3`.
3. Run `pip install mlx-whisper`, then `python3 src/transcribe.py`. It rewrites `assets/narration.json` with new word timings.
   Needs Apple silicon and downloads a 1.6 GB speech model the first time.
4. Shots start on spoken phrases, like `frame("There's a catch")`. Update any the script lists as missing.
5. Update the on-screen text in `src/labels.py` if it no longer matches.
6. Delete `build/full` and `build/draft`, then render.

## Layout

- `assets/`: narration, music, logo and screen images. `narration.json` holds the word timings that drive every shot, generated from `script.txt` and `voice.mp3`.
- `src/shots.py`: when each shot starts and ends
- `src/*_shot*.py`: the shots
- `src/labels.py`: on-screen text
- `src/compose.py`: labels, grading and sound

Music: "First Snow" by HoliznaCC0.
