import math
import random

import bpy
from mathutils import Vector

import furniture as f
from animation import key, key_scale, sway
from machines import desktop_tower, laptop, monitor, server_rack
from materials import (
    AMBER,
    CORAL,
    GREEN,
    VIOLET,
    black_laminate,
    black_metal,
    brass,
    chrome,
    glass,
    glow,
    picture,
    pine,
    surface,
    tiled,
    walnut,
    wood,
)
from objects import (
    area_light,
    box,
    cylinder,
    group,
    light_in,
    mesh,
    model_stack,
    place,
    point_light,
    rounded_path,
    sphere,
    spot_light,
    tube,
)
from timing import ASSETS, TOTAL_FRAMES

COLUMN_X = [-3.85, 0, 3.85]
FLOOR_Z = [0, 2.95]
ROOM_WIDTH, ROOM_DEPTH, ROOM_HEIGHT = 3.6, 3.1, 2.65
HOUSE_WIDTH = COLUMN_X[2] * 2 + ROOM_WIDTH
WALLS_TOP = FLOOR_Z[1] + ROOM_HEIGHT

ROOMS = {
    "study": (0, 0),
    "gaming": (1, 0),
    "closet": (2, 0),
    "code": (0, 1),
    "clinic": (2, 1),
    "library": (1, 1),
}
MODEL_ROOMS = [room for room in ROOMS if room != "study"]
MODEL_COLORS = {"gaming": VIOLET, "closet": AMBER, "code": GREEN, "clinic": CORAL, "library": CORAL}
NEIGHBORS = {
    "study": ("gaming", "code"),
    "gaming": ("study", "closet", "library"),
    "closet": ("gaming", "clinic"),
    "code": ("study", "library"),
    "library": ("code", "clinic", "gaming"),
    "clinic": ("library", "closet"),
}

CABLE_Y = ROOM_DEPTH - 0.05
CABLE_HEIGHT = 2.3
CABLE_RADIUS = 0.012
CABLE_GLOW = 2.6
JUNCTION_GLOW = 5
LAMPLIGHT = (1, 0.62, 0.32)

machine_positions = {}
models = {}
room_lights = {}
cables = {}
clinic_devices = []


def room_origin(room):
    column, floor = ROOMS[room]
    return Vector((COLUMN_X[column], 0, FLOOR_Z[floor]))


def build_house():
    _build_rooms_shell()
    _build_structure()
    _build_roof()
    _build_surroundings()
    _light_sky()
    interiors = {
        "study": _furnish_study,
        "gaming": _furnish_gaming_room,
        "closet": _furnish_closet,
        "code": _furnish_code_studio,
        "library": _furnish_library,
        "clinic": _furnish_clinic,
    }
    for room, furnish in interiors.items():
        furnish(group(room_origin(room)))
    for room in MODEL_ROOMS:
        height = 0.42 if room == "closet" else 0.40
        location = machine_positions[room] + Vector((0, -0.12, height))
        models[room] = model_stack(
            MODEL_COLORS[room], location, width=0.44, depth=0.3, name=f"model {room}", light=5
        )
        sway(models[room], TOTAL_FRAMES, location.x)
    _run_cables()


def concrete():
    return surface(
        "concrete", (0.34, 0.33, 0.32), 0.85, roughness_noise=0.1, noise_scale=7, bump=0.3, variation=0.25
    )


def cut_plaster():
    return surface(
        "cut plaster", (0.62, 0.58, 0.52), 0.8, bump=0.2, noise_scale=60, variation=0.12, variation_scale=9
    )


def brick(axes):
    return tiled(
        f"brick {axes}",
        (0.36, 0.13, 0.08),
        (0.26, 0.09, 0.06),
        0.24,
        0.08,
        0.85,
        gap=0.008,
        gap_color=(0.38, 0.35, 0.32),
        coat=0,
        axes=axes,
        bump=0.8,
    )


def slate():
    return tiled(
        "slate",
        (0.085, 0.095, 0.115),
        (0.055, 0.063, 0.08),
        0.3,
        0.22,
        0.5,
        gap=0.012,
        gap_color=(0.01, 0.01, 0.012),
        axes="YX",
        bump=1,
    )


def _build_rooms_shell():
    light_floor = tiled("light floor", (0.33, 0.17, 0.08), (0.24, 0.12, 0.055), 1.3, 0.13, 0.36, coat=0.25)
    dark_floor = tiled("dark floor", (0.12, 0.085, 0.065), (0.085, 0.06, 0.045), 1.2, 0.12, 0.35, coat=0.3)
    clinic_floor = tiled(
        "clinic floor",
        (0.72, 0.76, 0.76),
        (0.66, 0.71, 0.71),
        0.4,
        0.4,
        0.2,
        gap=0.008,
        gap_color=(0.35, 0.38, 0.38),
        coat=0.4,
    )
    finishes = {
        "study": ((0.30, 0.36, 0.42), light_floor),
        "gaming": ((0.10, 0.09, 0.15), dark_floor),
        "closet": ((0.52, 0.44, 0.33), concrete()),
        "code": ((0.16, 0.25, 0.22), light_floor),
        "library": ((0.50, 0.31, 0.17), light_floor),
        "clinic": ((0.66, 0.74, 0.75), clinic_floor),
    }
    trim = surface("trim", (0.78, 0.76, 0.72), 0.5)
    ceiling = surface("ceiling", (0.7, 0.68, 0.64), 0.9)
    middle = ROOM_DEPTH / 2
    for room, (wall_color, floor) in finishes.items():
        at = room_origin(room)
        wall = surface(f"{room} wall", wall_color, 0.9, variation=0.06, variation_scale=3)
        box((ROOM_WIDTH, ROOM_DEPTH, 0.06), at + Vector((0, middle, -0.03)), floor, 0)
        if room == "study":
            _build_window_wall(at, wall, trim)
        else:
            back = at + Vector((0, ROOM_DEPTH + 0.03, ROOM_HEIGHT / 2))
            box((ROOM_WIDTH, 0.06, ROOM_HEIGHT), back, wall, 0)
        box((ROOM_WIDTH, 0.02, 0.11), at + Vector((0, ROOM_DEPTH - 0.01, 0.055)), trim, 0.004)
        for side in (-1, 1):
            edge = side * ROOM_WIDTH / 2
            box((0.03, ROOM_DEPTH, ROOM_HEIGHT), at + Vector((edge, middle, ROOM_HEIGHT / 2)), wall, 0)
            box((0.02, ROOM_DEPTH, 0.11), at + Vector((edge - side * 0.02, middle, 0.055)), trim, 0.004)
        box((ROOM_WIDTH, ROOM_DEPTH, 0.05), at + Vector((0, middle, ROOM_HEIGHT + 0.025)), ceiling, 0)


def _build_window_wall(at, wall, trim):
    back, height = ROOM_DEPTH + 0.03, ROOM_HEIGHT
    wall_pieces = [
        ((1.25, 0.06, height), (-1.175, back, height / 2)),
        ((1.05, 0.06, height), (1.275, back, height / 2)),
        ((1.3, 0.06, 1.15), (0.1, back, 0.575)),
        ((1.3, 0.06, height - 2.02), (0.1, back, (height + 2.02) / 2)),
    ]
    frame_pieces = [
        ((1.42, 0.1, 0.06), (0.1, ROOM_DEPTH, 1.13)),
        ((1.42, 0.08, 0.06), (0.1, ROOM_DEPTH, 2.05)),
        ((0.06, 0.08, 0.92), (-0.56, ROOM_DEPTH, 1.59)),
        ((0.06, 0.08, 0.92), (0.76, ROOM_DEPTH, 1.59)),
        ((0.03, 0.05, 0.9), (0.1, ROOM_DEPTH + 0.02, 1.59)),
        ((1.3, 0.05, 0.03), (0.1, ROOM_DEPTH + 0.02, 1.62)),
    ]
    for size, location in wall_pieces:
        box(size, at + Vector(location), wall, 0)
    for size, location in frame_pieces:
        box(size, at + Vector(location), trim, 0.006)


def _build_structure():
    plaster, middle = cut_plaster(), ROOM_DEPTH / 2
    for z in (-0.14, FLOOR_Z[1] - 0.15, WALLS_TOP + 0.13):
        box((HOUSE_WIDTH + 0.5, ROOM_DEPTH + 0.12, 0.17), (0, middle, z), plaster, 0.01)
    for x in (-COLUMN_X[2] / 2, COLUMN_X[2] / 2):
        for floor in FLOOR_Z:
            location = (x, middle, floor + ROOM_HEIGHT / 2)
            box((0.2, ROOM_DEPTH + 0.06, ROOM_HEIGHT + 0.08), location, plaster, 0.01)
    for side in (-1, 1):
        location = (side * (HOUSE_WIDTH / 2 + 0.14), middle + 0.02, WALLS_TOP / 2)
        box((0.22, ROOM_DEPTH + 0.2, WALLS_TOP + 0.5), location, brick("YZ"), 0.01)
    window_left, window_right = COLUMN_X[0] - 0.55, COLUMN_X[0] + 0.75
    for left, right in ((-HOUSE_WIDTH / 2, window_left), (window_right, HOUSE_WIDTH / 2)):
        location = ((left + right) / 2, ROOM_DEPTH + 0.16, WALLS_TOP / 2)
        box((right - left, 0.16, WALLS_TOP + 0.4), location, brick("XZ"), 0)
    box((HOUSE_WIDTH + 0.62, ROOM_DEPTH + 0.3, 0.5), (0, middle + 0.02, -0.46), concrete(), 0.02)


def _build_roof():
    base, rise = WALLS_TOP + 0.22, 2.0
    half_span = HOUSE_WIDTH / 2 + 0.55
    slope_length, slope = math.hypot(half_span, rise), math.atan2(rise, half_span)
    middle = ROOM_DEPTH / 2
    for side in (-1, 1):
        location, tilt = (side * half_span / 2, middle, base + rise / 2), (0, side * slope, 0)
        box((slope_length + 0.05, ROOM_DEPTH + 0.7, 0.14), location, slate(), 0.01, rotation=tilt)
        lining = box((slope_length - 0.02, ROOM_DEPTH + 0.60, 0.012), location, slate(), 0, rotation=tilt)
        lining.location += lining.matrix_basis.to_3x3() @ Vector((0, 0, -0.078))
        lining["moonless"] = True

    attic = surface("attic wall", (0.20, 0.13, 0.08), 0.9, variation=0.2)
    gable = [
        (-half_span + 0.6, ROOM_DEPTH, base),
        (half_span - 0.6, ROOM_DEPTH, base),
        (0, ROOM_DEPTH, base + rise - 0.15),
    ]
    place(mesh("gable", gable, [(0, 1, 2)], attic))
    beam = wood("roof beam", (0.33, 0.20, 0.11), (0.2, 0.11, 0.06))
    for x in (-3.6, -1.8, 0, 1.8, 3.6):
        height = rise * (1 - abs(x) / half_span)
        box((0.1, 0.1, height - 0.12), (x, 0.25, base + height / 2 - 0.06), beam, 0.01)

    rng = random.Random(5)
    for _ in range(9):
        size = rng.uniform(0.3, 0.55)
        location = (rng.uniform(-3, 3), rng.uniform(1.2, 2.4), base + size * 0.4)
        f.cardboard_box(None, (size * 1.2, size, size * 0.8), location, rng.uniform(-0.4, 0.4))
    point_light((0, 1.2, base + 1.1), 26, (1, 0.62, 0.3), 0.1)
    box((0.7, 0.7, 1.9), (3.4, 2.2, base + 1.35), brick("XZ"), 0.01)
    box((0.84, 0.84, 0.1), (3.4, 2.2, base + 2.3), cut_plaster(), 0.01)


def _build_surroundings():
    grass = surface(
        "grass", (0.02, 0.035, 0.018), 0.95, bump=1, noise_scale=40, variation=0.5, variation_scale=2
    )
    asphalt = surface(
        "asphalt", (0.035, 0.038, 0.045), 0.32, roughness_noise=0.22, noise_scale=1.6, bump=0.25
    )
    paving = tiled(
        "paving", (0.17, 0.17, 0.18), (0.13, 0.13, 0.14), 0.8, 0.8, 0.5, gap=0.012, bump=0.7
    )
    kerb = surface("kerb", (0.25, 0.25, 0.25), 0.7)
    box((160, 120, 0.2), (0, 30, -0.55), grass, 0)
    box((160, 14, 0.1), (0, -11.6, -0.42), asphalt, 0)
    box((160, 3.2, 0.16), (0, -3.0, -0.33), paving, 0.02)
    box((160, 0.18, 0.2), (0, -4.7, -0.33), kerb, 0.03)

    rng = random.Random(11)
    trunk = surface("trunk", (0.06, 0.04, 0.03), 0.9)
    needles = surface("needles", (0.012, 0.035, 0.022), 0.85, variation=0.6, variation_scale=3)
    for _ in range(34):
        x, y, height = rng.uniform(-30, 30), rng.uniform(8, 30), rng.uniform(4, 9)
        cylinder(0.12, height * 0.3, (x, y, height * 0.1 - 0.4), trunk, segments=8)
        for tier in range(5):
            radius = height * 0.21 * (1 - tier * 0.17)
            location = (x, y, height * (0.22 + tier * 0.165) - 0.4)
            cylinder(radius, height * 0.32, location, needles, top_radius=0.02, segments=9)

    metal = surface("street lamp metal", (0.03, 0.03, 0.035), 0.4, 0.8)
    for x in (-9.4, 9.6):
        inward = -1 if x > 0 else 1
        head = x + 0.7 * inward
        cylinder(0.05, 4.2, (x, -3.7, 1.75), metal)
        box((0.9, 0.12, 0.07), (x + 0.35 * inward, -3.7, 3.85), metal, 0.02)
        box((0.4, 0.09, 0.02), (head, -3.7, 3.81), glow("street light", (1, 0.72, 0.42), 14), 0)
        spot_light((head, -3.7, 3.78), 260, (1, 0.7, 0.4), 110, 0.12)


def _light_sky():
    scene = bpy.context.scene
    light = bpy.data.lights.new("moon", "SUN")
    light.energy = 0.22
    light.color = (0.5, 0.66, 1)
    light.angle = 0.02
    moon = place(light, rotation=(0.85, 0.25, 0.4))
    moonless = bpy.data.collections.new("moonless")
    moon.light_linking.receiver_collection = moonless
    for obj in scene.objects:
        if obj.get("moonless"):
            moonless.objects.link(obj)
    for item in moonless.collection_objects:
        item.light_linking.link_state = "EXCLUDE"

    rng = random.Random(3)
    starlight = glow("star", (0.8, 0.88, 1), 2.2)
    for _ in range(420):
        around, up, distance = rng.uniform(-1.3, 1.3), rng.uniform(0.05, 1.2), 140
        location = (
            distance * math.sin(around) * math.cos(up),
            distance * math.cos(around) * math.cos(up),
            distance * math.sin(up),
        )
        star = sphere(rng.choice([0.08, 0.09, 0.11, 0.17]), location, starlight, segments=6)
        star["star"] = True


def _set_machine(room, x, y, z):
    machine_positions[room] = room_origin(room) + Vector((x, y, z))


def _add_room_light(room, light):
    room_lights.setdefault(room, []).append(light)


def _light_ceiling(room, parent, energy, color, size=1.6):
    location = (0, 1.3, ROOM_HEIGHT - 0.04)
    _add_room_light(room, area_light(location, (0, 0, 0), size, energy, color, parent))


def _screen_image(name, brightness, scroll_speed=0):
    return picture(f"{name} screen", ASSETS / f"screens/{name}.png", brightness, scroll_speed=scroll_speed)


def _furnish_study(room):
    f.desk(room, 0.1, 2.55, 1.7)
    laptop((0.05, 2.47, 0.742), room)
    _set_machine("study", 0.05, 2.47, 0.76)
    f.desk_lamp(room, (0.72, 2.66, 0.742))
    f.mug(room, (-0.33, 2.42, 0.742), (0.62, 0.22, 0.14))
    f.plant(room, (-1.45, 2.65, 0), 1.25, 3)
    f.plant(room, (-0.62, 2.7, 0.742), 0.42, 5)
    f.office_chair(room, -0.95, 1.75, 0.75, (0.24, 0.13, 0.07))
    f.rug(room, 0.1, 1.5, 2.2, 1.5, (0.36, 0.12, 0.08))
    f.bookshelf(room, 1.45, 2.9, 0.55, 1.95, 5, seed=3)
    f.framed_art(room, -1.25, ROOM_DEPTH - 0.02, 1.62, 0.34, 0.44, 0)
    for i, color in enumerate([(0.1, 0.2, 0.28), (0.6, 0.45, 0.25), (0.45, 0.12, 0.08)]):
        cover = surface(f"desk book {i}", color, 0.7)
        size, location = (0.2 - 0.01 * i, 0.14, 0.022), (0.42, 2.7, 0.753 + 0.023 * i)
        box(size, location, cover, 0.003, room, (0, 0, 0.1 * i))
    _light_ceiling("study", room, 42, (1, 0.76, 0.52))
    point_light((0.1, 2.0, 1.15), 1.0, (0.55, 0.75, 1), 0.12, room, shadow=False)


def _furnish_gaming_room(room):
    keyboard = surface("gaming keyboard", (0.03, 0.03, 0.035), 0.5)
    f.desk(room, -0.05, 2.5, 2.1, 0.7, top=black_laminate())
    monitor(room, (-0.35, 2.62, 0.742), 1.05, 0.44, _screen_image("game", 1.8))
    desktop_tower(room, (0.68, 2.5, 0.742), VIOLET)
    _set_machine("gaming", 0.68, 2.5, 1.24)
    box((0.42, 0.14, 0.02), (-0.4, 2.27, 0.755), keyboard, 0.006, room)
    key_colors = [(0.5, 0.2, 1), (0.2, 0.4, 1), (1, 0.2, 0.6), (0.1, 0.8, 1)]
    for row in range(4):
        for column in range(14):
            band = (column + row) % 4
            location = (-0.586 + column * 0.0287, 2.32 - row * 0.031, 0.769)
            material = glow(f"lit key {band}", key_colors[band], 1.6)
            box((0.024, 0.024, 0.008), location, material, 0.003, room, segments=1)
    box((0.06, 0.1, 0.03), (-0.08, 2.27, 0.757), keyboard, 0.014, room)
    f.office_chair(room, -1.05, 1.7, 0.5, (0.09, 0.03, 0.13))
    f.rug(room, 0, 1.35, 2.0, 1.3, (0.07, 0.06, 0.12))
    strip = [(-1.77, ROOM_DEPTH - 0.03, 2.52), (1.77, ROOM_DEPTH - 0.03, 2.52)]
    tube(strip, 0.012, glow("led strip", (0.55, 0.12, 1), 16), room)
    strip_center = (0, ROOM_DEPTH - 0.12, 2.48)
    _add_room_light("gaming", area_light(strip_center, (-0.5, 0, 0), 3.4, 60, (0.55, 0.16, 1), room, 0.06))
    ceiling = (0, 0.6, ROOM_HEIGHT - 0.04)
    _add_room_light("gaming", area_light(ceiling, (0, 0, 0), 1.4, 42, (0.42, 0.45, 1), room))
    point_light((-0.35, 2.3, 1.1), 2.5, (1, 0.5, 0.6), 0.2, room, shadow=False)
    f.framed_art(room, -1.25, ROOM_DEPTH - 0.02, 1.72, 0.4, 0.52, 1)
    f.framed_art(room, 1.32, ROOM_DEPTH - 0.02, 1.9, 0.32, 0.42, 2)
    f.bookshelf(room, 1.45, 2.88, 0.5, 0.95, 2, seed=6, material=black_laminate())


def _furnish_closet(room):
    server_rack(room, (0.42, 2.45, 0))
    _set_machine("closet", 0.42, 2.35, 1.24)
    box((1.35, 0.42, 0.03), (-1.05, 2.85, 1.78), pine(), 0.004, room)
    tube([(-1.72, 2.75, 1.62), (-0.4, 2.75, 1.62)], 0.014, chrome(), room)
    rng = random.Random(2)
    jacket_colors = [
        (0.20, 0.055, 0.045),
        (0.06, 0.095, 0.15),
        (0.27, 0.20, 0.12),
        (0.045, 0.045, 0.05),
        (0.09, 0.14, 0.10),
        (0.38, 0.35, 0.30),
    ]
    for i, color in enumerate(jacket_colors):
        f.hanging_jacket(room, -1.60 + i * 0.215, 2.75, 1.62, color, rng.uniform(0.58, 0.80), i)
    for x, size in ((-1.5, 0.42), (-1.02, 0.36), (-0.62, 0.3)):
        f.cardboard_box(room, (size, 0.34, size * 0.7), (x, 2.85, 1.796 + size * 0.35))
    for x, y, size, z in ((-1.4, 2.6, 0.44, 0), (-0.9, 2.7, 0.38, 0), (-1.35, 2.6, 0.34, 0.36)):
        f.cardboard_box(room, (size, size * 0.8, size * 0.8), (x, y, z + size * 0.4 + 0.001), x * 0.2)
    f.broom(room, (1.36, 2.72, 0), (1.30, 2.975, 1.42))

    ceiling = ROOM_HEIGHT
    cylinder(0.045, 0.02, (0, 1.5, ceiling - 0.12), black_metal(), room)
    tube([(0, 1.5, ceiling), (0, 1.5, ceiling - 0.3)], 0.005, black_metal(), room)
    sphere(0.05, (0, 1.5, ceiling - 0.35), glow("bare bulb", (1, 0.66, 0.34), 22), room)
    fill = area_light((-0.55, 0.75, 1.75), (1.15, 0, -0.62), 0.7, 15, (1, 0.82, 0.62), room)
    bulb = point_light((0, 1.5, ceiling - 0.36), 230, (1, 0.66, 0.36), 0.06, room)
    _add_room_light("closet", fill)
    _add_room_light("closet", bulb)


def _furnish_code_studio(room):
    f.desk(room, -0.1, 2.52, 2.2, 0.72)
    monitor(room, (-0.78, 2.66, 0.742), 0.72, 0.42, _screen_image("code", 1.3, 0.0007), 0.12)
    monitor(room, (-0.02, 2.66, 0.742), 0.72, 0.42, _screen_image("code2", 1.3, 0.0004), -0.12)
    desktop_tower(room, (0.68, 2.55, 0.742), GREEN)
    _set_machine("code", 0.68, 2.45, 1.24)
    _build_keyboard(room)
    f.mouse(room, (-0.09, 2.30, 0.744))
    f.mug(room, (0.3, 2.32, 0.742), (0.12, 0.3, 0.34))
    f.office_chair(room, -0.95, 1.72, 0.6, (0.09, 0.13, 0.13))
    f.plant(room, (-1.5, 2.75, 0), 1.15, 8)
    f.framed_art(room, -1.3, ROOM_DEPTH - 0.02, 1.75, 0.34, 0.44, 3)
    f.rug(room, 0, 1.35, 2.1, 1.3, (0.10, 0.2, 0.17))
    _light_ceiling("code", room, 85, (1, 0.78, 0.55))
    box((1.0, 0.2, 0.025), (0.1, ROOM_DEPTH - 0.11, 1.72), walnut(), 0.004, room)
    f.books(room, -0.35, ROOM_DEPTH - 0.12, 1.735, 0.8, 21, 0.24)


def _build_keyboard(room):
    metal = surface("keyboard metal", (0.62, 0.63, 0.65), 0.4, 0.5)
    box((0.44, 0.145, 0.014), (-0.4, 2.3, 0.752), metal, 0.006, room)
    letters = [(-0.592 + column * 0.0296, 0.0245) for column in range(14)]
    space_row = [
        (-0.592, 0.0245),
        (-0.56, 0.03),
        (-0.52, 0.036),
        (-0.40, 0.18),
        (-0.28, 0.036),
        (-0.24, 0.03),
        (-0.207, 0.0245),
    ]
    for i, row in enumerate([letters] * 4 + [space_row]):
        for x, width in row:
            location = (x, 2.352 - i * 0.0265, 0.7625)
            box((width, 0.0225, 0.007), location, f.keycaps(), 0.003, room, segments=1)


def _furnish_library(room):
    f.bookshelf(room, -1.1, 2.92, 1.2, 2.2, 6, seed=11, fullness=0.98)
    f.bookshelf(room, 1.15, 2.92, 1.1, 2.2, 6, seed=17, fullness=0.98)
    f.desk(room, 0.03, 2.72, 0.95, 0.5, 0.7, walnut())
    desktop_tower(room, (0.03, 2.72, 0.70), CORAL, 0.2, 0.4, 0.42)
    _set_machine("library", 0.03, 2.62, 1.16)
    f.rug(room, 0, 1.4, 2.3, 1.5, (0.30, 0.10, 0.07))
    f.armchair(room, -1.0, 1.7, 0.6)
    shade = glow("floor lamp shade", LAMPLIGHT, 2.2)
    cylinder(0.14, 0.02, (1.25, 1.9, 0.01), brass(), room)
    cylinder(0.012, 1.45, (1.25, 1.9, 0.74), brass(), room)
    cylinder(0.2, 0.26, (1.25, 1.9, 1.52), shade, room, top_radius=0.13)
    _add_room_light("library", point_light((1.25, 1.9, 1.33), 30, LAMPLIGHT, 0.1, room))
    _light_ceiling("library", room, 60, (1, 0.7, 0.42))


def _furnish_clinic(room):
    lacquer = surface("white lacquer", (0.72, 0.75, 0.76), 0.3, coat=0.5)
    counter = surface("counter top", (0.25, 0.3, 0.32), 0.2, coat=0.5)
    seam = surface("cabinet seam", (0.12, 0.13, 0.14), 0.8)
    kick = surface("kick board", (0.08, 0.085, 0.09), 0.7)
    red = surface("red cross", (0.7, 0.05, 0.05), 0.4)
    seat = surface("stool seat", (0.1, 0.25, 0.28), 0.5, coat=0.3)
    box((2.3, 0.56, 0.72), (-0.2, 2.74, 0.4), lacquer, 0.012, room)
    box((2.36, 0.6, 0.035), (-0.2, 2.73, 0.775), counter, 0.006, room)
    for i in range(3):
        box((0.005, 0.004, 0.66), (-0.765 + i * 0.57, 2.4595, 0.40), seam, 0, room)
    box((2.28, 0.06, 0.07), (-0.2, 2.478, 0.035), kick, 0, room)
    for i in range(4):
        box((0.12, 0.012, 0.012), (-1.05 + i * 0.57, 2.45, 0.62), chrome(), 0.003, room)

    screen = monitor(room, (-0.62, 2.74, 0.79), 0.68, 0.42, _screen_image("med", 1.5))
    tower = desktop_tower(room, (0.42, 2.72, 0.79), CORAL, 0.2, 0.42, 0.42)
    clinic_devices[:] = [screen, tower]
    _set_machine("clinic", 0.42, 2.62, 1.25)

    box((1.0, 0.26, 0.7), (0.9, 2.96, 1.95), glass("cabinet glass"), 0, room)
    bottle_colors = [(0.5, 0.2, 0.05), (0.75, 0.78, 0.8), (0.1, 0.3, 0.4)]
    for shelf in range(3):
        box((1.04, 0.28, 0.02), (0.9, 2.95, 1.6 + shelf * 0.35), lacquer, 0.003, room)
    for shelf in range(2):
        rng = random.Random(shelf)
        for i in range(9):
            bottle = surface(f"bottle {i % 3}", bottle_colors[i % 3], 0.2, coat=0.5)
            location = (0.47 + i * 0.105, 2.95, 1.7 + shelf * 0.35)
            cylinder(0.032, rng.uniform(0.1, 0.2), location, bottle, room, bevel=0.006, segments=20)
    box((0.3, 0.03, 0.1), (-1.3, ROOM_DEPTH - 0.02, 1.85), red, 0.005, room)
    box((0.1, 0.03, 0.3), (-1.3, ROOM_DEPTH - 0.021, 1.85), red, 0.005, room)
    cylinder(0.19, 0.05, (1.15, 1.85, 0.55), seat, room, bevel=0.02)
    cylinder(0.022, 0.5, (1.15, 1.85, 0.28), chrome(), room)
    cylinder(0.17, 0.025, (1.15, 1.85, 0.02), chrome(), room)
    _light_ceiling("clinic", room, 52, (0.80, 0.93, 1), 1.8)
    f.plant(room, (-1.5, 2.3, 0), 0.95, 12)


def _junction(room):
    return room_origin(room) + Vector((1.62, CABLE_Y, CABLE_HEIGHT))


def _machine_drop(room):
    x = machine_positions[room].x - (0.86 if room == "study" else 0)
    return Vector((x, CABLE_Y, room_origin(room).z + CABLE_HEIGHT))


def _cable_to_wall(room):
    machine, drop = machine_positions[room], _machine_drop(room)
    if room == "study":
        return rounded_path(
            [
                machine + Vector((-0.165, 0.05, -0.008)),
                machine + Vector((-0.26, 0.05, -0.012)),
                machine + Vector((-0.42, 0.33, -0.012)),
                Vector((drop.x + 0.02, CABLE_Y - 0.03, 0.765)),
                Vector((drop.x, CABLE_Y, 0.95)),
                drop,
            ]
        )
    if room == "closet":
        inlet = [
            Vector((machine.x, 2.55, 1.245)),
            Vector((machine.x, 2.55, 1.36)),
            Vector((machine.x, CABLE_Y, 1.46)),
        ]
        return rounded_path([*inlet, drop], 0.08)
    wall = Vector((drop.x, CABLE_Y, machine.z - 0.1))
    return [machine + Vector((0, 0.12, -0.08)), wall, drop]


def cable_material():
    return glow("cable", (0.03, 0.38, 1.0), CABLE_GLOW)


def junction_material():
    return glow("junction", (0.05, 0.45, 1), JUNCTION_GLOW)


def _run_cables():
    for room in ROOMS:
        cables[room] = _cable_to_wall(room)
        if room == "study":
            tube(cables[room], 0.0035, cable_material(), resolution=4)
        else:
            tube(cables[room], CABLE_RADIUS, cable_material())
        tube([_machine_drop(room), _junction(room)], CABLE_RADIUS, cable_material())
        sphere(0.035, _junction(room), junction_material(), segments=16)
    along = [("study", "gaming"), ("gaming", "closet"), ("code", "library"), ("library", "clinic")]
    upstairs = [("study", "code"), ("gaming", "library"), ("closet", "clinic")]
    for left, right in along:
        tube([_junction(left), _machine_drop(right)], CABLE_RADIUS, cable_material())
    for lower, upper in upstairs:
        tube([_junction(lower), _junction(upper)], CABLE_RADIUS, cable_material())


def study_entry():
    return [_machine_drop("study")]


def closet_entry():
    return [_junction("closet"), _machine_drop("closet")]


def _shortest_walk(start, goal):
    queue, seen = [[start]], {start}
    while True:
        walk = queue.pop(0)
        if walk[-1] == goal:
            return walk
        for room in NEIGHBORS[walk[-1]]:
            if room not in seen:
                seen.add(room)
                queue.append([*walk, room])


def cable_route(*stops):
    points = []
    for start, goal in zip(stops, stops[1:]):
        walk = _shortest_walk(start, goal)
        points += cables[start]
        for here, there in zip(walk, walk[1:]):
            if ROOMS[here][1] != ROOMS[there][1]:
                points += [_junction(here), _junction(there)]
            elif ROOMS[there][0] > ROOMS[here][0]:
                points += [_junction(here), _machine_drop(there)]
            else:
                points += [_machine_drop(here), _junction(there)]
        points += reversed(cables[goal])
    route = [points[0]]
    for point in points[1:]:
        if (point - route[-1]).length > 1e-3:
            route.append(point)
    return route


def flash_model(room, at_frame, strength=8, duration=40):
    light = light_in(models[room]).data
    key(light, "energy", [(at_frame - 4, 5), (at_frame + 3, 5 * strength), (at_frame + duration, 5)])
    key_scale(models[room], [(at_frame - 4, 1), (at_frame + 3, 1.22), (at_frame + duration, 1)])
