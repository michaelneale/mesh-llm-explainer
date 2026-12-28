import math
import random

from mathutils import Vector

from materials import (
    black_metal,
    brass,
    chrome,
    fabric,
    glow,
    oak,
    picture,
    pine,
    surface,
    walnut,
    wood,
)
from objects import (
    UPRIGHT,
    box,
    cushion,
    cylinder,
    group,
    mesh,
    panel,
    place,
    ring,
    rounded_path,
    signed_power,
    sphere,
    spot_light,
    tube,
    wrapped_surface,
)
from timing import ASSETS

BOOK_COLORS = [
    (0.42, 0.10, 0.07),
    (0.08, 0.16, 0.26),
    (0.55, 0.42, 0.22),
    (0.10, 0.22, 0.15),
    (0.62, 0.58, 0.50),
    (0.25, 0.12, 0.20),
    (0.05, 0.05, 0.06),
]


def desk(parent, x, y, width, depth=0.62, height=0.74, top=None):
    legs = black_metal()
    leg_height = height - 0.036
    box((width, depth, 0.036), (x, y, height - 0.018), top or oak(), 0.006, parent)
    for side in (-1, 1):
        for end in (-1, 1):
            corner = (x + side * (width / 2 - 0.06), y + end * (depth / 2 - 0.06), leg_height / 2)
            box((0.045, 0.045, leg_height), corner, legs, 0.005, parent)
    box((width - 0.12, 0.02, 0.08), (x, y + depth / 2 - 0.05, height - 0.09), legs, 0.003, parent)


def office_chair(parent, x, y, turn, color):
    chair = group((x, y, 0), parent, (0, 0, turn))
    cloth = fabric(f"chair fabric {color}", tuple(min(1, c * 1.5) for c in color))
    plastic = surface("chair plastic", (0.028, 0.029, 0.032), 0.5, roughness_noise=0.08, noise_scale=60)
    cushion((0.47, 0.46, 0.075), (0, 0.01, 0.47), cloth, chair, outline=0.45, edge=0.5, crown=0.006)
    box((0.30, 0.30, 0.018), (0, 0, 0.426), plastic, 0.006, chair)

    half = 0.215

    def backrest(u, v):
        around, across = u * 2 * math.pi, (v - 0.5) * math.pi * 0.9999
        rim = signed_power(math.cos(across), 0.35)
        px = half * signed_power(math.cos(around), 0.42) * rim
        pz = half * signed_power(math.sin(around), 0.42) * rim
        thickness = 0.026 * signed_power(math.sin(across), 0.6)
        curve = 0.055 * (px / half) ** 2 - 0.018 * math.cos(pz / half * 1.5)
        return px * (1 - 0.06 * max(0, pz / half)), thickness + curve, pz

    back = group((0, -0.235, 0.80), chair, (0.10, 0, 0))
    wrapped_surface(backrest, 64, 20, cloth, back)
    support = [(0, 0.02, 0.412), (0, -0.25, 0.412), (0, -0.29, 0.50), (0, -0.262, 0.80)]
    tube(rounded_path(support, 0.07), 0.015, plastic, chair)
    cylinder(0.016, 0.16, (0, 0, 0.33), chrome(), chair)
    cylinder(0.025, 0.17, (0, 0, 0.20), plastic, chair, bevel=0.003)
    for i in range(5):
        angle = i * 1.2566 + 0.3
        c, s = math.cos(angle), math.sin(angle)
        leg = [(0.02 * c, 0.02 * s, 0.112), (0.15 * c, 0.15 * s, 0.098), (0.27 * c, 0.27 * s, 0.07)]
        tube(leg, 0.013, plastic, chair)
        castor = group((0.27 * c, 0.27 * s, 0.027), chair, (0, 0, angle + 0.8 + i))
        for side in (-1, 1):
            wheel = (0, side * 0.012, 0)
            cylinder(0.026, 0.015, wheel, plastic, castor, UPRIGHT, segments=20, bevel=0.004)


def armchair(parent, x, y, turn):
    chair = group((x, y, 0), parent, (0, 0, turn))
    leather = surface(
        "leather",
        (0.25, 0.085, 0.035),
        0.42,
        coat=0.18,
        bump=0.10,
        noise_scale=150,
        variation=0.2,
        variation_scale=5,
    )
    firm = dict(outline=0.16, edge=0.2, columns=72, rows=26)
    for side in (-1, 1):
        for end in (-1, 1):
            foot = (side * 0.32, end * 0.27, 0.065)
            cylinder(0.015, 0.13, foot, walnut(), chair, top_radius=0.022, segments=20)
    cushion((0.78, 0.70, 0.17), (0, 0, 0.215), leather, chair, **firm)
    seat = dict(outline=0.2, edge=0.4, crown=0.012, columns=64, rows=24)
    cushion((0.54, 0.58, 0.13), (0, -0.05, 0.365), leather, chair, **seat)
    cushion((0.76, 0.17, 0.62), (0, 0.29, 0.55), leather, chair, (-0.16, 0, 0), **firm)
    for side in (-1, 1):
        cushion((0.13, 0.68, 0.42), (side * 0.335, -0.01, 0.36), leather, chair, **firm)


def desk_lamp(parent, location):
    lamp = group(location, parent)
    shade = surface("lamp shade", (0.03, 0.09, 0.075), 0.35, 0.2, coat=0.4)
    warm = (1, 0.63, 0.3)
    cylinder(0.075, 0.016, (0, 0, 0.008), brass(), lamp, bevel=0.004)
    tube([(0, 0, 0.01), (0.02, 0, 0.24), (-0.13, 0, 0.43)], 0.007, brass(), lamp)
    cylinder(0.085, 0.1, (-0.16, 0, 0.41), shade, lamp, (0, 0.35, 0), top_radius=0.035)
    sphere(0.026, (-0.165, 0, 0.385), glow("lamp bulb", (1, 0.7, 0.4), 40), lamp, 12)
    spot_light((-0.17, 0, 0.375), 34, warm, 125, 0.04, 0.7, (0, 0.3, 0), lamp)


def plant(parent, location, scale, seed):
    pot = group(location, parent, scale=scale)
    clay = surface("clay", (0.55, 0.30, 0.19), 0.8, variation=0.15)
    green = surface("plant leaf", (0.045, 0.16, 0.05), 0.45, coat=0.2, variation=0.4, variation_scale=8)
    cylinder(0.12, 0.22, (0, 0, 0.11), clay, pot, top_radius=0.15, bevel=0.006)
    rng = random.Random(seed)
    for i in range(15):
        length, droop = rng.uniform(0.28, 0.6), rng.uniform(0.35, 1.0)
        vertices, faces = [], []
        for k in range(8):
            along = k / 7
            half_width = 0.052 * math.sin(math.pi * min(1, along * 0.93 + 0.07)) ** 0.8
            bend = droop * along
            x, z = length * along * math.sin(bend), length * along * math.cos(bend * 0.8)
            vertices += [(x, -half_width, z), (x, 0, z - 0.012), (x, half_width, z)]
            if k:
                j = 3 * k
                faces += [(j - 3, j - 2, j + 1, j), (j - 2, j - 1, j + 2, j + 1)]
        leaf = mesh("leaf", vertices, faces, green, smooth=True)
        place(leaf, (0, 0, 0.2), (0, 0, i * 2.4), pot)


def books(parent, x, y, z, width, seed, height):
    rng = random.Random(seed)
    filled = 0
    while filled < width:
        thickness = rng.uniform(0.018, 0.045)
        book_height = height * rng.uniform(0.72, 1)
        if rng.random() < 0.1:
            filled += 0.06
            continue
        location = (x + filled + thickness / 2, y + rng.uniform(-0.01, 0.01), z + book_height / 2)
        cover = f"book cover {rng.randint(0, 6)}"
        material = surface(cover, BOOK_COLORS[int(rng.random() * 7)], 0.7)
        box((thickness - 0.002, 0.16, book_height), location, material, 0.002, parent, segments=1)
        filled += thickness


def bookshelf(parent, x, y, width, height, shelves, seed, material=None, fullness=0.8):
    material = material or walnut()
    depth = 0.28
    spacing = (height - 0.07) / shelves
    for side in (-1, 1):
        box((0.025, depth, height), (x + side * width / 2, y, height / 2), material, 0.003, parent)
    for i in range(shelves + 1):
        z = 0.05 + i * (height - 0.07) / shelves
        box((width, depth, 0.024), (x, y, z), material, 0.003, parent)
        if i < shelves:
            row = (width - 0.06) * random.Random(seed + i).uniform(fullness - 0.25, fullness)
            books(parent, x - width / 2 + 0.03, y - 0.02, z + 0.012, row, seed * 7 + i, spacing * 0.82)


def framed_art(parent, x, y, z, width, height, number):
    frame = surface("picture frame", (0.03, 0.025, 0.02), 0.4)
    art = picture(f"art {number}", ASSETS / f"screens/art{number}.png", 0.05)
    box((width + 0.05, 0.025, height + 0.05), (x, y, z), frame, 0.004, parent)
    panel(width, height, (x, y - 0.0135, z), art, parent)


def rug(parent, x, y, width, depth, color):
    pile = surface(
        f"rug {color}",
        color,
        1,
        sheen=0.6,
        bump=1,
        noise_scale=140,
        variation=0.35,
        variation_scale=14,
    )
    box((width, depth, 0.018), (x, y, 0.009), pile, 0.008, parent)


def mug(parent, location, color):
    x, y, z = location
    glaze = surface(f"mug {color}", color, 0.25, coat=0.6)
    cylinder(0.04, 0.09, (x, y, z + 0.045), glaze, parent, bevel=0.004)
    ring(0.026, 0.006, glaze, parent, (x + 0.045, y, z + 0.047), UPRIGHT, 16)


def mouse(parent, location):
    x, y, z = location
    shape = dict(outline=0.75, edge=0.7, columns=32, rows=16)
    cushion((0.062, 0.105, 0.036), (x, y, z + 0.017), keycaps(), parent, **shape)


def keycaps():
    return surface("keycaps", (0.70, 0.71, 0.73), 0.6)


def hanging_jacket(parent, x, y, rail_height, color, length, number):
    rng = random.Random(number)
    cloth = fabric(f"jacket {number}", color, 300)
    hanger = group((x, y, rail_height), parent, (0, 0, rng.uniform(-0.10, 0.10)))
    phase = rng.uniform(0, 6)
    hook = [(0, -0.012, 0.004), (0, 0.004, 0.016), (0, 0.016, 0), (0, 0, -0.03), (0, 0, -0.062)]
    bar = [(0, -0.13, -0.115), (0, -0.07, -0.09), (0, 0, -0.062), (0, 0.07, -0.09), (0, 0.13, -0.115)]
    tube(rounded_path(hook, 0.012, 4), 0.0024, chrome(), hanger)
    tube(rounded_path(bar, 0.05, 5), 0.007, pine(), hanger)

    def body(u, down):
        a = u * 2 * math.pi
        shoulder = math.sin(min(1, down / 0.16) * math.pi / 2)
        half_width = 0.035 + 0.150 * shoulder**0.9 + 0.018 * down
        half_depth = 0.018 + 0.030 * shoulder + 0.012 * down
        fold = 0.007 * min(1, down * 3) * math.sin(a * 4 + phase)
        fold += 0.0035 * down * math.sin(a * 9 + phase * 2)
        slope = math.sin(a) ** 2 * 0.052 * shoulder * (1 - down)
        hem = 0.006 * math.sin(a * 2 + phase) * down
        return (
            (half_depth + fold) * math.cos(a),
            (half_width + fold * 0.5) * math.sin(a),
            -0.058 - length * down - slope + hem,
        )

    def sleeve(side, u, down):
        a = u * 2 * math.pi
        cap = math.sqrt(max(0, 1 - (1 - min(1, down / 0.12)) ** 2))
        radius = max(0.0008, (0.043 - 0.013 * down) * cap)
        reach = 0.140 + 0.052 * math.sin(min(1, down * 2.2) * math.pi / 2) - 0.006 * down
        return (
            radius * 0.72 * math.cos(a) + 0.006 * math.sin(down * 3 + phase),
            side * reach + radius * math.sin(a),
            -0.088 - down * min(0.56, length * 0.86),
        )

    wrapped_surface(body, 72, 36, cloth, hanger)
    for side in (-1, 1):
        wrapped_surface(lambda u, down: sleeve(side, u, down), 28, 30, cloth, hanger)


def cardboard_box(parent, size, location, turn=0):
    width, depth, height = size
    card = surface(
        "cardboard",
        (0.40, 0.26, 0.145),
        0.9,
        bump=0.08,
        noise_scale=55,
        variation=0.10,
        variation_scale=5,
    )
    tape = surface("packing tape", (0.47, 0.33, 0.18), 0.35, coat=0.3)
    tape_width = min(0.045, depth * 0.15)
    carton = group(location, parent, (0, 0, turn))
    box(size, (0, 0, 0), card, 0.004, carton)
    box((width + 0.0016, tape_width, 0.0012), (0, 0, height / 2 + 0.0004), tape, 0, carton)
    for side in (-1, 1):
        flap = (side * (width / 2 + 0.0004), 0, height / 2 - height * 0.12)
        box((0.0012, tape_width, height * 0.24), flap, tape, 0, carton)


def broom(parent, foot, top):
    direction = Vector(top) - Vector(foot)
    length = direction.length
    broom = group(foot, parent)
    broom.rotation_mode = "QUATERNION"
    broom.rotation_quaternion = direction.to_track_quat("Z", "Y")
    handle = wood("broom handle", (0.55, 0.33, 0.16), (0.42, 0.24, 0.11))
    straw = surface("straw", (0.62, 0.44, 0.17), 0.85, variation=0.35, variation_scale=30)
    dark_straw = surface("dark straw", (0.47, 0.31, 0.11), 0.9, variation=0.3, variation_scale=30)
    thread = surface("broom stitching", (0.45, 0.05, 0.04), 0.7)
    cylinder(0.0115, length - 0.30, (0, 0, 0.30 + (length - 0.30) / 2), handle, broom, segments=20)
    sphere(0.0125, (0, 0, length), handle, broom, 14)
    cylinder(0.019, 0.055, (0, 0, 0.325), chrome(), broom, top_radius=0.013, segments=24)

    def half_width(down):
        return 0.020 + 0.115 * down**0.72

    def half_depth(down):
        return 0.016 + 0.012 * down

    def bundle(u, v):
        a = u * 2 * math.pi
        return (
            half_width(1 - v) * 0.93 * signed_power(math.cos(a), 0.8),
            half_depth(1 - v) * 0.8 * signed_power(math.sin(a), 0.8),
            0.012 + 0.30 * v,
        )

    wrapped_surface(bundle, 40, 14, dark_straw, broom)
    rng = random.Random(4)
    for _ in range(210):
        across = rng.uniform(-1, 1)
        side = rng.choice((-1, 1)) * math.sqrt(1 - abs(across) ** 2.4)
        stray, tip = rng.uniform(-0.004, 0.004), rng.uniform(-0.002, 0.016)
        strand = [
            (across * half_width(t) + stray * t, side * half_depth(t), 0.31 + (tip - 0.31) * t)
            for t in (0, 0.3, 0.65, 1)
        ]
        radius = rng.uniform(0.0014, 0.0024)
        tube(strand, radius, straw if rng.random() < 0.7 else dark_straw, broom, resolution=1)
    for down in (0.34, 0.46, 0.58):
        stitch = [
            (
                (half_width(down) + 0.002) * signed_power(math.cos(a), 0.8),
                (half_depth(down) + 0.003) * signed_power(math.sin(a), 0.8),
                0.31 * (1 - down),
            )
            for a in (k * 2 * math.pi / 40 for k in range(40))
        ]
        tube(stitch, 0.0022, thread, broom, closed=True)
