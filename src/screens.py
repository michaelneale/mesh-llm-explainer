import math
import os
import shutil

from PIL import Image, ImageDraw

from fonts import avenir
from timing import BUILD, FPS, TOTAL_FRAMES, frame

WIDTH, HEIGHT = 1440, 900
FOLDER = BUILD / "laptop"
TOKENS_PER_SECOND = 17
STREAMED_TOKENS = 58

QUESTION = "Why is the sky blue?"
ANSWER = (
    "Sunlight is a mix of every color. When it hits the air, tiny molecules scatter blue light "
    "far more than red, so blue reaches your eyes from every direction."
).split()
STREAM = (
    "A river does not hurry , and yet it reaches the sea . It bends around stone , slows in the "
    "wide places , and gathers every small stream it meets . No single drop could carve a canyon . "
    "Together , given time , they do . That is how the water learns the shape of the land , and"
).split()


def _window():
    image = Image.new("RGB", (WIDTH, HEIGHT), (14, 17, 22))
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, WIDTH, 64), fill=(22, 26, 33))
    for i, color in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        draw.ellipse((26 + i * 34, 22, 46 + i * 34, 42), fill=color)
    draw.text((WIDTH / 2, 32), "Ask", font=avenir(30, "Demi Bold"), fill=(200, 208, 218), anchor="mm")
    return image, draw


def _wrap(draw, words, font, width):
    lines = [""]
    for word in words:
        longer = f"{lines[-1]} {word}".strip()
        if draw.textlength(longer, font=font) > width:
            lines.append(word)
        else:
            lines[-1] = longer
    return lines


def _sent_message(draw, y, message):
    font, right = avenir(46, "Regular"), WIDTH - 110
    width = draw.textlength(message, font=font)
    draw.rounded_rectangle((right - width - 60, y, right, y + 96), 30, fill=(38, 92, 160))
    draw.text((right - 30 - width, y + 48), message, font=font, fill=(245, 249, 255), anchor="lm")


def draw_question(letters, cursor):
    image, draw = _window()
    font, typed, middle = avenir(46, "Regular"), QUESTION[:letters], WIDTH / 2
    heading = "What do you want to know?"
    draw.text((middle, 300), heading, font=avenir(58, "Demi Bold"), fill=(228, 234, 242), anchor="mm")
    draw.rounded_rectangle(
        (170, 400, WIDTH - 170, 520), 36, fill=(30, 36, 45), outline=(74, 110, 150), width=3
    )
    draw.text((220, 460), typed, font=font, fill=(245, 249, 255), anchor="lm")
    if cursor:
        x = 226 + draw.textlength(typed, font=font)
        draw.rectangle((x, 432, x + 5, 488), fill=(120, 200, 255))
    if typed == QUESTION:
        draw.rounded_rectangle((middle - 295, 580, middle + 295, 644), 32, fill=(58, 34, 26))
        draw.ellipse((middle - 263, 602, middle - 243, 622), fill=(255, 140, 80))
        warning = "Not enough power to run AI locally"
        draw.text((middle + 14, 612), warning, font=avenir(28), fill=(255, 186, 150), anchor="mm")
    return image


def draw_waiting(step):
    image, draw = _window()
    _sent_message(draw, 130, QUESTION)
    for i in range(3):
        brightness = 0.35 + 0.65 * max(0, math.sin(step * 0.35 - i * 0.9))
        color = tuple(int(channel * brightness) for channel in (120, 205, 255))
        draw.ellipse((130 + i * 44, 310, 154 + i * 44, 334), fill=color)
    return image


def draw_answer(words):
    image, draw = _window()
    _sent_message(draw, 130, QUESTION)
    font = avenir(40, "Regular")
    for i, line in enumerate(_wrap(draw, ANSWER[:words], font, 1100)):
        draw.text((130, 300 + i * 62), line, font=font, fill=(230, 236, 243))
    return image


def draw_stream(tokens):
    image, draw = _window()
    _sent_message(draw, 110, "Write something about rivers.")
    font = avenir(44, "Regular")
    written = " ".join(STREAM[:tokens]).replace(" ,", ",").replace(" .", ".")
    lines = _wrap(draw, written.split(), font, 1160)
    for i, line in enumerate(lines):
        draw.text((130, 262 + i * 70), line, font=font, fill=(236, 241, 247))
    x, y = 140 + draw.textlength(lines[-1], font=font), 266 + (len(lines) - 1) * 70
    draw.rectangle((x, y, x + 18, y + 48), fill=(110, 215, 245))
    return image


def screen_at(f):
    sent, answered = frame("it passes your question"), frame("brings back the answer") + 6
    streaming, cleared = frame("Like this"), frame("With guessing") + 12
    blink = (f // 12) % 2
    if f < frame("You ask your own"):
        typed = frame("has a question", end=True) + 4
        letters = max(0, min(len(QUESTION), int((f - 14) / ((typed - 14) / len(QUESTION)))))
        return draw_question, letters, blink if letters in (0, len(QUESTION)) else 1
    if f < sent:
        return draw_question, len(QUESTION), blink
    if f < answered:
        return draw_waiting, f % 36
    if f < streaming - 6:
        return draw_answer, max(1, min(len(ANSWER), (f - answered) // 2))
    if f < cleared:
        elapsed = int((f - streaming) / FPS * TOKENS_PER_SECOND)
        return draw_stream, max(1, min(STREAMED_TOKENS, 1 + elapsed))
    return draw_answer, len(ANSWER)


def main():
    shutil.rmtree(FOLDER, ignore_errors=True)
    FOLDER.mkdir(parents=True)
    drawn = {}
    for f in range(1, TOTAL_FRAMES + 1):
        path = FOLDER / f"{f:04d}.png"
        draw, *state = screen_at(f)
        key = (draw, *state)
        if key in drawn:
            try:
                os.link(drawn[key], path)
            except OSError:  # NTFS allows 1024 links to one file
                shutil.copyfile(drawn[key], path)
                drawn[key] = path
        else:
            draw(*state).save(path, compress_level=1)
            drawn[key] = path


if __name__ == "__main__":
    main()
