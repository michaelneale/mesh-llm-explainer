import functools

from PIL import ImageFont

AVENIR = "/System/Library/Fonts/Avenir Next.ttc"


@functools.cache
def avenir(size, style="Medium"):
    faces = (ImageFont.truetype(AVENIR, size, index=i) for i in range(12))
    return next(face for face in faces if face.getname()[1] == style)
