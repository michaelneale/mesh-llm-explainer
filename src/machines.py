import math
import random

from animation import interpolation, spin
from materials import (
    AMBER,
    aluminium,
    black_plastic,
    glass,
    glow,
    gunmetal,
    perforated_metal,
    picture,
    rack_metal,
    surface,
)
from objects import (
    UPRIGHT,
    box,
    cushion,
    cylinder,
    group,
    panel,
    point_light,
    ring,
    sphere,
)
from timing import BUILD, TOTAL_FRAMES

LED_GREEN = (0.1, 1, 0.35)
LED_BLUE = (0.2, 0.6, 1)
LED_COLORS = [LED_GREEN, AMBER, LED_BLUE]
RACK_UNIT = 0.045
LAPTOP_SCREENS = BUILD / "laptop"


def power_light(radius, location, parent, segments):
    sphere(radius, location, glow("power light", (0.8, 0.95, 1), 12), parent, segments)


def led(parent, location, color, radius=0.0032, blink_seed=0):
    light = sphere(radius, location, glow(f"led {color}", color, 14), parent, 8)
    if not blink_seed:
        return
    rng = random.Random(blink_seed)
    with interpolation("CONSTANT"):
        f = rng.randint(1, 20)
        while f < TOTAL_FRAMES:
            light.hide_render = not light.hide_render
            light.keyframe_insert("hide_render", frame=f)
            f += rng.randint(4, 30)


def fan_blades(hub, count, size, distance, tilt, material, bevel=0):
    for i in range(count):
        angle = i * 2 * math.pi / count
        location = (distance * math.cos(angle), distance * math.sin(angle), 0)
        box(size, location, material, bevel, hub, (tilt, 0, angle))


def laptop(location, parent):
    body = group(location, parent)
    dark = surface("keyboard well", (0.02, 0.02, 0.024), 0.6)
    keys = surface("laptop keys", (0.05, 0.052, 0.06), 0.55)
    trackpad = surface("trackpad", (0.42, 0.44, 0.47), 0.25, 1)
    bezel = surface("bezel", (0.008, 0.008, 0.01), 0.15, coat=0.5)
    box((0.34, 0.235, 0.014), (0, 0, 0.009), aluminium(), 0.006, body)
    box((0.29, 0.1, 0.002), (0, 0.045, 0.0165), dark, 0.001, body)
    for row in range(5):
        for column in range(13):
            location = (-0.129 + column * 0.0215, 0.084 - row * 0.0195, 0.0185)
            box((0.0185, 0.0165, 0.003), location, keys, 0.002, body, segments=1)
    box((0.12, 0.07, 0.001), (0, -0.065, 0.0166), trackpad, 0.002, body)
    lid = group((0, 0.116, 0.016), body, (math.radians(-18), 0, 0))
    box((0.34, 0.007, 0.22), (0, 0.004, 0.112), aluminium(), 0.004, lid)
    box((0.334, 0.002, 0.214), (0, -0.0002, 0.112), bezel, 0.001, lid)
    display = picture("laptop screen", LAPTOP_SCREENS / "0001.png", 1.35, sequence_frames=TOTAL_FRAMES)
    panel(0.318, 0.198, (0, -0.0016, 0.113), display, lid)


def monitor(parent, location, width, height, display, turn=0):
    stand = group(location, parent, (0, 0, turn))
    plastic = surface("monitor plastic", (0.018, 0.018, 0.021), 0.42)
    middle = height / 2 + 0.12
    box((width + 0.024, 0.03, height + 0.024), (0, 0.017, middle), plastic, 0.006, stand)
    screen = panel(width, height, (0, 0.0005, middle), display, stand)
    box((0.05, 0.03, 0.2), (0, 0.045, 0.12), plastic, 0.006, stand)
    box((0.24, 0.17, 0.012), (0, 0.04, 0.007), plastic, 0.005, stand)
    return screen


def desktop_tower(parent, location, color, width=0.23, depth=0.46, height=0.47):
    tower = group(location, parent)
    case = surface("tower case", (0.03, 0.031, 0.036), 0.38, 0.35, roughness_noise=0.08, noise_scale=60)
    board = surface("motherboard", (0.014, 0.018, 0.022), 0.42, coat=0.3)
    blade = surface("fan blade", (0.07, 0.073, 0.083), 0.4)
    memory_glow = glow(f"memory glow {color}", color, 3.2)
    card_glow = glow(f"graphics card glow {color}", color, 7)
    fan_glow = glow(f"fan glow {color}", color, 14)
    wall = 0.012
    s = height / 0.47

    box((depth, wall, height), (0, width / 2, height / 2), case, 0.003, tower)
    box((depth, width, wall), (0, 0, 0.018), case, 0.003, tower)
    box((depth, width, wall), (0, 0, height), case, 0.003, tower)
    for side in (-1, 1):
        box((wall, width, height), (side * depth / 2, 0, height / 2 + 0.006), case, 0.003, tower)
        for end in (-1, 1):
            foot = (side * (depth / 2 - 0.05), end * (width / 2 - 0.03), 0.006)
            box((0.05, 0.03, 0.012), foot, black_plastic(), 0.004, tower)
    window = (0, -width / 2 + 0.002, height / 2 + 0.008)
    panel(depth - 0.02, height - 0.02, window, glass("glass"), tower)

    board_y = width / 2 - 0.02
    box((0.27 * s, 0.006, 0.31 * s), (-0.045 * s, board_y, 0.275 * s), board, 0.001, tower)
    pump_x, pump_z = -0.075 * s, 0.355 * s
    cylinder(0.036 * s, 0.04, (pump_x, board_y - 0.024, pump_z), gunmetal(), tower, UPRIGHT, bevel=0.004)
    ring(0.029 * s, 0.0028, memory_glow, tower, (pump_x, board_y - 0.0455, pump_z), UPRIGHT)
    for i in range(2):
        stick = ((0.012 + i * 0.024) * s, board_y - 0.018, 0.355 * s)
        box((0.008 * s, 0.03, 0.12 * s), stick, memory_glow, 0.001, tower)

    card_y, card_z = width / 2 - 0.078, 0.19 * s
    box((0.30 * s, 0.058, 0.095 * s), (-0.05 * s, card_y, card_z), gunmetal(), 0.010, tower)
    light_bar = (-0.05 * s, card_y - 0.031, card_z + 0.040 * s)
    box((0.30 * s, 0.004, 0.007), light_bar, card_glow, 0, tower)
    box((depth - 0.04, width - 0.05, 0.078 * s), (0, 0.01, 0.065 * s), case, 0.004, tower)

    radius = 0.045 * s
    for i in range(3):
        x, z = depth / 2 - 0.062, (0.158 + i * 0.118) * s
        ring(radius, 0.0036 * s, fan_glow, tower, (x, -0.028, z), UPRIGHT)
        mount = group((x, -0.02, z), tower, UPRIGHT)
        hub = group(parent=mount)
        cylinder(radius * 0.28, 0.014, (0, 0, 0), black_plastic(), hub, bevel=0.002, segments=24)
        fan_blades(hub, 7, (radius * 0.66, radius * 0.42, 0.0018), radius * 0.60, 0.5, blade)
        spin(hub, math.radians(12), TOTAL_FRAMES)

    point_light((0.02, -0.03, height * 0.6), 2.2, color, 0.04, tower, shadow=False)
    power_light(0.005, (depth / 2 - 0.03, -width / 2 - 0.001, height - 0.02), tower, 10)
    return tower


def rack_unit(parent, kind, bottom, height, width, depth, seed):
    rng = random.Random(seed)
    middle, front = bottom + height / 2, -depth / 2
    face_height, inner = height - 0.005, width - 0.05
    detail = front - 0.0035
    body = surface("unit body", (0.10, 0.102, 0.108), 0.45, 0.8)
    face = surface("unit face", (0.125, 0.13, 0.142), 0.42, 0.55, roughness_noise=0.06, noise_scale=50)
    box((inner, depth - 0.02, face_height - 0.004), (0, 0.01, middle), body, 0, parent)
    box((width, 0.004, face_height), (0, front, middle), face, 0.0015, parent)

    if kind == "storage":
        sled = surface("drive sled", (0.075, 0.078, 0.086), 0.45, 0.5)
        handle = surface("drive handle", (0.55, 0.56, 0.58), 0.3, 1)
        slot = inner * 0.96 / 4
        for i in range(4):
            x = -inner * 0.48 + slot * (i + 0.5)
            box((slot - 0.006, 0.008, face_height * 0.80), (x, detail, middle), sled, 0.002, parent)
            grip = (x + slot * 0.30, detail - 0.005, middle)
            box((0.004, 0.006, face_height * 0.55), grip, handle, 0.001, parent)
            color = LED_GREEN if rng.random() < 0.75 else LED_BLUE
            blink = seed * 97 + i + 1 if rng.random() < 0.5 else 0
            led(parent, (x + slot * 0.40, detail - 0.0052, middle), color, 0.003, blink)
    elif kind == "server":
        grille = perforated_metal("server grille", 0.0062)
        box((inner * 0.66, 0.004, face_height * 0.62), (-inner * 0.13, detail, middle), grille, 0.001, parent)
        led(parent, (inner * 0.40, detail - 0.002, middle), LED_GREEN)
        led(parent, (inner * 0.44, detail - 0.002, middle), rng.choice(LED_COLORS), blink_seed=seed * 7 + 3)
    elif kind == "switch":
        port = surface("network port", (0.03, 0.031, 0.035), 0.5, 0.4)
        for i in range(16):
            x = -inner * 0.42 + i * 0.0235
            box((0.0165, 0.004, 0.016), (x, detail, middle - 0.002), port, 0, parent)
            if i % 3:
                led(parent, (x, detail - 0.002, middle + 0.0125), LED_GREEN, 0.0019, seed * 31 + i)
    elif kind == "gpu":
        grille = perforated_metal("gpu grille", 0.0088)
        box((inner * 0.94, 0.005, face_height * 0.82), (0, detail, middle), grille, 0.002, parent)
        light_bar = (0, detail - 0.001, middle + face_height * 0.44)
        box((inner * 0.94, 0.007, 0.005), light_bar, glow("gpu light bar", AMBER, 4), 0, parent)


def server_rack(parent, location):
    rack = group(location, parent)
    metal = rack_metal()
    width, depth, height = 0.56, 0.6, 1.2
    for side in (-1, 1):
        for end in (-1, 1):
            x, y = side * width / 2, end * depth / 2
            box((0.034, 0.034, height - 0.05), (x, y, height / 2 + 0.02), metal, 0.004, rack)
            cylinder(0.022, 0.03, (x, y, 0.016), metal, rack, bevel=0.003)
        wall = (side * (width / 2 + 0.006), 0, height / 2 + 0.01)
        box((0.006, depth - 0.05, height - 0.12), wall, metal, 0, rack)
    box((width + 0.04, depth + 0.04, 0.028), (0, 0, height), metal, 0.006, rack)
    box((width + 0.04, depth + 0.04, 0.04), (0, 0, 0.05), metal, 0.006, rack)

    storage, servers = [("storage", 2)] * 2, [("server", 1)] * 2
    units = [("blank", 2), *storage, *servers, *storage, *servers, *storage]
    units += [("blank", 1), ("switch", 1), ("blank", 2)]
    bottom = 0.085
    for i, (kind, size) in enumerate(units):
        rack_unit(rack, kind, bottom, size * RACK_UNIT, width - 0.02, depth - 0.03, i + 3)
        bottom += size * RACK_UNIT
    box((0.07, 0.06, 0.028), (0, 0.10, height + 0.03), metal, 0.005, rack)


def mini_pc(parent, location):
    case = group(location, parent)
    metal = surface("mini pc metal", (0.66, 0.68, 0.71), 0.36, 0.85, roughness_noise=0.05, noise_scale=80)
    shape = dict(outline=0.24, edge=0.16, columns=64, rows=18)
    cushion((0.36, 0.36, 0.098), (0, 0, 0.062), metal, case, **shape)
    cylinder(0.15, 0.012, (0, 0, 0.008), black_plastic(), case, bevel=0.003, segments=48)
    for i in range(2):
        port = (-0.10 + i * 0.042, -0.1802, 0.066)
        box((0.026, 0.004, 0.010), port, black_plastic(), 0.002, case)
    power_light(0.0045, (0.13, -0.181, 0.066), case, 8)


def server_stack(parent):
    stack = group((0, 0, 0.165), parent)
    metal = rack_metal()
    for side in (-1, 1):
        box((0.02, 0.44, 0.40), (side * 0.275, 0, 0.21), metal, 0.004, stack)
    for height in (0.41, 0.012):
        box((0.57, 0.44, 0.018), (0, 0, height), metal, 0.004, stack)
    bottom = 0.028
    units = [("gpu", 0.14), ("storage", 0.09), ("storage", 0.09), ("server", 0.05)]
    for i, (kind, height) in enumerate(units):
        rack_unit(stack, kind, bottom, height, 0.52, 0.42, 40 + i)
        bottom += height


def graphics_card(location, color, scale):
    card = group(location, scale=scale)
    shroud = surface("card shroud", (0.035, 0.037, 0.042), 0.32, 0.6, roughness_noise=0.06, noise_scale=40)
    well = surface("fan well", (0.008, 0.008, 0.01), 0.6)
    blade = surface("card fan blade", (0.09, 0.09, 0.1), 0.3)
    metal = surface("card metal", (0.72, 0.74, 0.77), 0.42, 0.75)
    gold = surface("gold contacts", (0.9, 0.6, 0.2), 0.25, 1)
    box((1.5, 0.22, 0.62), (0, 0.02, 0.40), shroud, 0.035, card, segments=3)
    box((1.46, 0.02, 0.58), (0, 0.14, 0.40), metal, 0.006, card)
    for i in range(34):
        box((0.012, 0.18, 0.5), (-0.7 + i * 0.0425, 0.02, 0.40), gunmetal(), 0, card)
    for side in (-1, 1):
        x, z = side * 0.37, 0.40
        cylinder(0.255, 0.02, (x, -0.099, z), well, card, UPRIGHT, segments=48)
        ring(0.262, 0.009, glow(f"card ring {color}", color, 5), card, (x, -0.107, z), UPRIGHT, 48)
        mount = group((x, -0.115, z), card, UPRIGHT)
        hub = group(parent=mount)
        cylinder(0.07, 0.022, (0, 0, 0), metal, hub, bevel=0.004)
        fan_blades(hub, 9, (0.17, 0.075, 0.006), 0.155, 0.55, blade, 0.002)
        spin(hub, math.radians(10), TOTAL_FRAMES)
    box((0.62, 0.02, 0.07), (-0.2, 0.06, 0.06), gold, 0.002, card)
    box((0.02, 0.2, 0.72), (-0.765, 0.03, 0.40), metal, 0.004, card)
    box((0.5, 0.012, 0.03), (0, -0.098, 0.735), glow(f"card light bar {color}", color, 6), 0, card)
    return card
