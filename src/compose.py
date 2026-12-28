import subprocess
import sys
from functools import partial
from multiprocessing import get_context

import numpy as np
from PIL import Image, ImageFilter

from audio import MIX
from easing import smoothstep
from labels import draw_labels, load_tracks
from timing import BUILD, FPS, TOTAL_FRAMES

SHADOW_COLOR = (2, 5, 9)
WIDTHS = {"full": 1920, "draft": 1280}


def add_labels(picture, labels):
    if not labels.getbbox():
        return picture
    opacity = labels.getchannel("A")
    blurred = opacity.filter(ImageFilter.GaussianBlur(13 * picture.width / 1920))
    shadow = blurred.point(lambda v: int(min(255, int(v * 1.1)) * 0.62))
    result = Image.composite(Image.new("RGB", picture.size, SHADOW_COLOR), picture, shadow)
    result.paste(labels, (0, 0), opacity)
    return result


def vignette(width, height):
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    distance = np.hypot(x / width - 0.5, (y / height - 0.5) * 0.8) / 0.64
    return (1 - 0.24 * np.clip(distance, 0, 1) ** 2.6)[..., None]


def finish_frame(f, folder, width, tracks, shading):
    height = width * 9 // 16
    picture = Image.open(folder / f"{f:04d}.jpg").convert("RGB")
    if picture.size != (width, height):
        picture = picture.resize((width, height), Image.LANCZOS)
    picture = add_labels(picture, draw_labels(f, width, tracks))
    pixels = np.asarray(picture, np.float32) * shading
    pixels += np.random.default_rng(f).normal(0, 1.5, (height, width, 1)).astype(np.float32)
    pixels *= smoothstep((f - 1) / 16) * (1 - smoothstep((f - (TOTAL_FRAMES - 22)) / 20))
    return np.clip(pixels, 0, 255).astype(np.uint8).tobytes()


def encoder(output, width):
    height = width * 9 // 16
    color = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
    return subprocess.Popen(
        [
            *("ffmpeg", "-y", "-loglevel", "error"),
            *("-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(FPS), "-i", "-"),
            *("-i", MIX, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k"),
            *("-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", *color),
            *("-movflags", "+faststart", "-shortest", output),
        ],
        stdin=subprocess.PIPE,
    )


def main(quality):
    folder, width = BUILD / quality, WIDTHS[quality]
    shading = vignette(width, width * 9 // 16)
    finish = partial(finish_frame, folder=folder, width=width, tracks=load_tracks(folder), shading=shading)
    video = encoder(BUILD / f"mesh-llm-explainer-{quality}.mp4", width)
    with get_context("fork").Pool(8) as pool:
        for pixels in pool.imap(finish, range(1, TOTAL_FRAMES + 1), chunksize=4):
            video.stdin.write(pixels)
    video.stdin.close()
    sys.exit(video.wait())


if __name__ == "__main__":
    main(sys.argv[1])
