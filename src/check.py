import sys
from multiprocessing import get_context

import numpy as np
from PIL import Image

from shots import SHOTS
from timing import BUILD, TOTAL_FRAMES


def thumbnail(path):
    try:
        return np.asarray(Image.open(path).convert("RGB").resize((192, 108), Image.BOX), np.float32)
    except OSError:
        return None


def difference(a, b):
    return np.abs(a - b).mean()


def is_glitch(before, frame, after):
    jump = min(difference(frame, before), difference(frame, after))
    return jump > 1.2 and jump > 1.6 * difference(before, after)


def main(quality):
    paths = [BUILD / quality / f"{f:04d}.jpg" for f in range(1, TOTAL_FRAMES + 1)]
    with get_context("fork").Pool(8) as pool:
        frames = dict(enumerate(pool.map(thumbnail, paths, chunksize=16), 1))
    missing = [f for f, frame in frames.items() if frame is None]
    if missing:
        sys.exit(f"Missing or broken frames: {missing}")
    cuts = {f for first, last in SHOTS.values() for f in (first, last)}
    glitches = [
        f
        for f in range(2, TOTAL_FRAMES)
        if f not in cuts and is_glitch(frames[f - 1], frames[f], frames[f + 1])
    ]
    if glitches:
        print(f"Frames worth a look: {glitches}")


if __name__ == "__main__":
    main(sys.argv[1])
