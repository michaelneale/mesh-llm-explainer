import json

from PIL import Image, ImageDraw

from easing import smoothstep
from fonts import avenir
from laps import TRIP_FRAMES
from shots import SHOTS
from timing import FPS, TOTAL_FRAMES, frame

WIDTH, HEIGHT = 1920, 1080
CENTER = WIDTH / 2
WHITE = (244, 248, 252)
SOFT = (178, 196, 214)
CYAN = (112, 206, 255)
AMBER = (255, 190, 104)
GREEN = (120, 240, 160)
CORAL = (255, 140, 124)
VIOLET = (190, 156, 255)


def visibility(f, start, end, fade_in=9, fade_out=8):
    return smoothstep((f - start) / fade_in) * (1 - smoothstep((f - end + fade_out) / fade_out))


class LabelLayer:
    def __init__(self, scale, shot, f, tracks):
        self.scale = scale
        self.f = f
        self.first, self.last = SHOTS[shot]
        self.tracks = tracks.get(shot, {})
        self.image = Image.new("RGBA", (round(WIDTH * scale), round(HEIGHT * scale)), (0, 0, 0, 0))
        self.canvas = ImageDraw.Draw(self.image)

    def anchor(self, name):
        x, y, depth = self.tracks[name][self.f - self.first]
        return (x * WIDTH, y * HEIGHT) if depth > 0 else None

    def fade(self, start, end=None, *speeds):
        return visibility(self.f, start, self.last + 1 if end is None else end, *speeds)

    def text(self, x, y, content, size, alpha, color=WHITE, style="Medium", anchor="ms", outline=0):
        if alpha > 0.01:
            font = avenir(round(size * self.scale), style)
            fill = (*color, int(255 * alpha))
            self.canvas.text(
                (x * self.scale, y * self.scale), content, font=font, fill=fill, anchor=anchor,
                stroke_width=round(outline * self.scale), stroke_fill=(4, 9, 19, int(210 * alpha)),
            )

    def tag(self, name, content, alpha, color, rise=58, size=34, offset=0):
        point = self.anchor(name)
        if not point or alpha < 0.01:
            return
        x, y = max(120, min(WIDTH - 120, point[0])), point[1]
        line = [(x, y - 6), (x + offset * alpha, y - 6 - (rise - 12) * alpha)]
        line = [(a * self.scale, b * self.scale) for a, b in line]
        fill = (*color, int(255 * alpha * 0.9))
        self.canvas.line(line, fill=fill, width=max(1, round(2.5 * self.scale)))
        self.text(x + offset, y - rise - 4, content, size, alpha, style="Demi Bold", outline=3)

    def beside(self, name, content, alpha):
        x, y = self.anchor(name)
        self.text(x - 185 + (1 - alpha) * 18, y + 150, content, 54, alpha, style="Demi Bold", anchor="rs")

    def figure(self, x, y, number, unit, alpha, note=None, color=WHITE, size=150, anchor="ms"):
        y += (1 - alpha) * 16
        indent = 3 if anchor == "ls" else 0
        self.text(x, y, number, size, alpha, color, "Demi Bold", anchor)
        self.text(x + indent, y + 58, unit, 40, alpha, anchor=anchor)
        if note:
            self.text(x + indent, y + 106, note, 32, alpha * 0.95, SOFT, anchor=anchor)


def routing(layer):
    known, sent = frame("which machines are running"), frame("it passes your question")
    specialties = [
        ("gaming", "Writing", VIOLET),
        ("closet", "Science", AMBER),
        ("code", "Code", GREEN),
        ("clinic", "Medicine", CORAL),
        ("library", "Medicine", CORAL),
    ]
    for i, (room, specialty, color) in enumerate(specialties):
        gone = sent + (64 if room == "closet" else 30)
        rise = 96 if room == "gaming" else 58
        layer.tag(room, specialty, layer.fade(known + 4 + i * 8, gone), color, rise)


def code(layer):
    layer.beside("code", "Code", layer.fade(frame("This one's great") + 8))


def medicine(layer):
    layer.beside("clinic", "Medicine", layer.fade(layer.first + 5))


def offline(layer):
    lost = frame("offline")
    layer.tag("clinic", "Medicine", layer.fade(layer.first, lost + 4, 2), CORAL, 60, 42)
    clinic = layer.anchor("clinic")
    if clinic:
        x = max(160, min(WIDTH - 160, clinic[0]))
        layer.text(x, clinic[1] - 40, "Offline", 42, layer.fade(lost + 4, lost + 30), SOFT, "Demi Bold")
    layer.tag("library", "Medicine", layer.fade(lost - 20), CORAL, 60, 42, offset=142)


def laps(layer):
    slow = frame("On a slower one")
    latency_start = frame("about a millisecond") - 14
    trips = max(1, min(10, sum(f <= layer.f for f in TRIP_FRAMES)))
    unit = "trips for one token" if trips > 1 else "trip for one token"
    trips_shown = layer.fade(frame("Ten machines") - 4, latency_start - 2)
    layer.figure(CENTER, 500, str(trips), unit, trips_shown, "10 machines")
    fast_shown = layer.fade(latency_start, slow - 3)
    layer.figure(CENTER, 500, "+1 ms", "per token", fast_shown, "Fast network", CYAN)
    slow_shown = layer.fade(frame("more like twenty") - 6)
    layer.figure(CENTER, 500, "+20 ms", "for every token", slow_shown, "Slower network", AMBER)


def guessing(layer):
    checked = frame("and the big one")
    small_model = layer.anchor("small model")
    if small_model:
        shown = layer.fade(frame("A small model") + 6, checked - 6)
        layer.text(small_model[0], small_model[1] + 92, "Small model", 36, shown, AMBER, "Demi Bold")
    shown = layer.fade(checked + 16, frame("in one lap", end=True) - 2)
    layer.text(CENTER, 835, "5 guesses, 1 lap", 68, shown, style="Demi Bold")


def inkling(layer):
    counting, landing = frame("Nine hundred") - 4, frame("on four GPUs")
    fade_end = landing - 2
    fade_frames = 8
    count_end = fade_end - fade_frames - FPS // 2
    billions = int(952 * smoothstep((layer.f - counting) / max(1, count_end - counting)))
    shown = layer.fade(counting, fade_end, 9, fade_frames)
    note = "Each cube is one billion"
    layer.figure(CENTER, 860, f"{billions} billion", "parameters", shown, note, size=140)
    for i, (site, shift, anchor) in enumerate((("left site", -18, "rs"), ("right site", 18, "ls"))):
        point = layer.anchor(site)
        if point:
            shown = layer.fade(landing + 30 + i * 6)
            x, y = point[0] + shift, point[1] - 34
            layer.text(x, y, "2 GPUs", 46, shown, style="Demi Bold", anchor=anchor)
    link = layer.anchor("link")
    if link:
        shown = layer.fade(frame("over the internet") - 3)
        layer.text(link[0], link[1] - 22, "over the internet", 36, shown, CYAN, "Demi Bold")
    shown = layer.fade(frame("It ran at") + 10)
    layer.figure(110, 220, "15–19", "tokens per second", shown, color=CYAN, anchor="ls")


def typing(layer):
    started = frame("Like this")
    shown = layer.fade(started + 2, None, 6, 4)
    count = max(1, min(58, 1 + int((layer.f - started) / FPS * 17)))
    layer.figure(1330, 390, "17", "tokens per second", shown, color=CYAN, size=190, anchor="ls")
    layer.text(1333, 512, f"{count} so far", 36, shown, anchor="ls")
    layer.text(1333, 562, "Sample text at real speed", 28, shown * 0.95, (222, 226, 230), anchor="ls")


def speeds(layer):
    measured = layer.fade(layer.first + 8)
    _speed(layer, "measured", "15–19", 100, measured, CYAN, "Measured", measured, SOFT)
    estimated = layer.fade(frame("sixty to seventy"))
    caveat = layer.fade(frame("A best case on paper") - 2)
    note = "Best case on paper, not measured"
    _speed(layer, "estimated", "60–76", 116, estimated, WHITE, note, caveat, AMBER)


def _speed(layer, name, number, size, shown, color, note, note_shown, note_color):
    x, y = layer.anchor(name)
    y += (1 - shown) * 14
    layer.text(x, y - 104, number, size, shown, color, "Demi Bold")
    layer.text(x, y - 58, "tokens per second", 34, shown)
    layer.text(x, y - 18, note, 31, note_shown, note_color, "Demi Bold")


def logo(layer):
    never = TOTAL_FRAMES + 40
    source = layer.fade(frame("It's open source") - 2, never)
    address = layer.fade(frame("check it out") - 2, never)
    layer.text(CENTER, 734, "Open source", 44, source, SOFT)
    layer.text(CENTER, 800 + (1 - address) * 14, "meshllm.cloud", 62, address, style="Demi Bold")


LABELS = {
    "routing": routing,
    "code": code,
    "medicine": medicine,
    "offline": offline,
    "laps": laps,
    "guessing": guessing,
    "inkling": inkling,
    "typing": typing,
    "speeds": speeds,
    "logo": logo,
}


def load_tracks(folder):
    return {shot: json.loads((folder / f"{shot}.json").read_text()) for shot in SHOTS}


def draw_labels(f, width, tracks):
    shot = next(name for name, (first, last) in SHOTS.items() if first <= f <= last)
    layer = LabelLayer(width / WIDTH, shot, f, tracks)
    if shot in LABELS:
        LABELS[shot](layer)
    return layer.image
