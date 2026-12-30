import functools

from PIL import ImageFont

from typeface import AVENIR, ON_WINDOWS, SEGOE


@functools.cache
def avenir(size, style="Medium"):
    if ON_WINDOWS:
        return ImageFont.truetype(SEGOE[style], size)
    faces = (ImageFont.truetype(AVENIR, size, index=i) for i in range(12))
    return next(face for face in faces if face.getname()[1] == style)
