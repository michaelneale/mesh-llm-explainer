#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"

quality=${1:-full}
workers=${WORKERS:-3}
case "$(uname -s)" in
  MINGW* | MSYS*)
    python=${PYTHON:-python}
    blender=${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}
    ;;
  *)
    python=${PYTHON:-python3}
    blender=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
    ;;
esac

"$python" src/audio.py
"$python" src/screens.py

shots=$("$python" src/shots.py | tr -d '\r')
for worker in $(seq 0 $((workers - 1))); do
  for shot in $shots; do
    "$blender" --background --factory-startup --enable-autoexec --python-exit-code 1 \
      --python src/render.py -- "$shot" "$worker" "$workers" "$quality"
  done > "build/worker-$worker.log" 2>&1 &
done
wait

"$python" src/check.py "$quality"
"$python" src/compose.py "$quality"
echo "build/mesh-llm-explainer-$quality.mp4"
