# Mesh LLM explainer

A 1:43 narrated video about [Mesh LLM](https://meshllm.cloud), built with Python and Blender.

## Render

Needs macOS, [Blender 5.3](https://www.blender.org/download/), ffmpeg and Python 3.12.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./render.sh draft
./render.sh
```

Videos land in `build/`. A draft takes about 6 minutes and the full render about 50 on an Apple silicon Mac.
Finished frames are reused, so delete `build/full` (or `build/draft`) after changing a scene.

If Blender isn't in `/Applications`, set `BLENDER` to its executable.

## Layout

- `assets/`: narration, music, logo and screen images. `narration.json` holds the word timings that drive every shot.
- `src/shots.py`: when each shot starts and ends
- `src/*_shot*.py`: the shots
- `src/labels.py`: on-screen text
- `src/compose.py`: labels, grading and sound

Music: "First Snow" by HoliznaCC0.
