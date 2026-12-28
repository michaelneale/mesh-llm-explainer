import json
import sys
from pathlib import Path

import bpy

sys.path.append(str(Path(__file__).parent))

from merge import merge_static_meshes
from scenes import SCENES
from shots import SHOTS
from stage import label_tracks, use_draft_quality
from timing import BUILD


def main(shot, worker, workers, quality):
    first, last = SHOTS[shot]
    frames = BUILD / quality
    frames.mkdir(parents=True, exist_ok=True)
    SCENES[shot](first, last)
    if worker == 0:
        (frames / f"{shot}.json").write_text(json.dumps(label_tracks(first, last)))

    scene = bpy.context.scene
    if quality == "draft":
        use_draft_quality(scene)
    merge_static_meshes()
    length = last - first + 1
    for f in range(first + length * worker // workers, first + length * (worker + 1) // workers):
        finished = frames / f"{f:04d}.jpg"
        if finished.exists():
            continue
        unfinished = frames / f"unfinished_{f:04d}.jpg"
        scene.frame_set(f)
        scene.render.filepath = str(unfinished)
        bpy.ops.render.render(write_still=True)
        unfinished.rename(finished)


shot, worker, workers, quality = sys.argv[sys.argv.index("--") + 1 :]
main(shot, int(worker), int(workers), quality)
