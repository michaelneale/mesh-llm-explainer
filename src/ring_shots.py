import math

from mathutils import Vector

from animation import interpolation, key, key_pose, key_scale, sway
from easing import smootherstep, smoothstep
from laps import COUNTED_LAP, EXPLAINED_LAP, FAST_LAPS, MACHINES, SLOW_LAP
from machines import desktop_tower, mini_pc, server_stack
from materials import (
    AMBER,
    BLUE,
    RED,
    WHITE,
    fade_with_distance,
    glow,
    glow_node,
    hologram_gain,
    opaque,
    plinth,
    surface,
)
from objects import (
    area_light,
    box,
    cylinder,
    group,
    model_layer,
    model_stack,
    point_light,
    ring,
    text,
    tube,
)
from stage import anchor_label, camera, new_scene
from timing import TOTAL_FRAMES, frame

RING_RADIUS = 4.2
RING_LENGTH = 2 * math.pi * RING_RADIUS
TOKEN_HEIGHT = 1.05
GATE_GLOW = 0.45

GUESSES = ["because", "air", "scatters", "blue", "soup"]
WRONG_GUESS = len(GUESSES) - 1
GUESS_COLOR = (1, 0.72, 0.35)
RIGHT_COLOR = (0.12, 1, 0.35)
SMALL_MODEL = Vector((-2.35, -6.0, 0))


def studio_scene():
    return new_scene("studio", ambient=0.10, exposure=0.45, sky=(0.006, 0.009, 0.016))


def studio_floor(roughness=0.22):
    floor = surface(
        "studio floor", (0.018, 0.02, 0.026), roughness, coat=0.25, roughness_noise=0.09, noise_scale=3
    )
    box((160, 160, 0.1), (0, 0, -0.05), fade_with_distance(floor, 11, 34), 0)


def on_ring(turns, height=TOKEN_HEIGHT):
    angle = -math.pi / 2 + turns * 2 * math.pi
    return Vector((RING_RADIUS * math.cos(angle), RING_RADIUS * math.sin(angle), height))


def tile_width(word):
    return max(0.56, 0.145 * len(word) + 0.24)


def word_tile(word, color):
    tile = group()
    width = tile_width(word)
    body = surface(
        f"{word} tile", (0.02, 0.05, 0.09), 0.15, coat=0.8, emission=color, emission_strength=0.05
    )
    rim, letters = glow(f"{word} rim", color, 3.0), glow(f"{word} letters", color, 4.2)
    box((width, 0.09, 0.36), (0, 0, 0), body, 0.03, tile, segments=4)
    x, z = width / 2 - 0.02, 0.16
    tube([(-x, -0.05, -z), (x, -0.05, -z), (x, -0.05, z), (-x, -0.05, z)], 0.007, rim, tile, closed=True)
    text(word, 0.235, (0, -0.055, 0), letters, tile)
    return tile, (body, rim, letters)


def face_camera(tile, rig):
    constraint = tile.constraints.new("LOCKED_TRACK")
    constraint.target = rig
    constraint.track_axis = "TRACK_NEGATIVE_Y"
    constraint.lock_axis = "LOCK_Z"
    return constraint


def machine_ring():
    studio_floor()
    gates = []
    for i in range(MACHINES):
        stand = group(on_ring(i / MACHINES, 0), rotation=(0, 0, i * 2 * math.pi / MACHINES))
        cylinder(0.62, 0.16, (0, 0, 0.08), plinth(), stand, segments=64, bevel=0.02)
        edge = glow("plinth edge", (0.05, 0.4, 1), 6)
        ring(0.6, 0.006, edge, stand, (0, 0, 0.165), segments=64)
        machine = group(parent=stand, rotation=(0, 0, math.pi if 3 <= i <= 7 else 0))
        kind = i % 5
        if kind in (0, 3):
            desktop_tower(machine, (0, 0, 0.16), (0.12, 0.45, 1), 0.24, 0.44, 0.44)
        elif kind == 2:
            server_stack(machine)
        else:
            mini_pc(machine, (0, 0, 0.16))
            if kind == 4:
                mini_pc(machine, (0, 0, 0.277))
        gate = group((0, 0, TOKEN_HEIGHT), stand)
        for side in (-1, 0, 1):
            location = (side * 0.16, 0, 0)
            layer = model_layer(
                (0.035, 0.95, 0.62), location, BLUE, gate, f"gate {i}", GATE_GLOW, 0.075, 0.009, 1.9
            )
        light = point_light((0, 0, 0), 5, BLUE, 0.25, gate, shadow=False)
        gates.append((light.data, layer.active_material))
    track = [on_ring(k / 160, TOKEN_HEIGHT - 0.2) for k in range(160)]
    tube(track, 0.008, glow("track", (0.03, 0.38, 1), 2.0), closed=True)
    area_light((-6, -7, 7), (0.75, 0, -0.7), 5, 620, (0.75, 0.86, 1))
    area_light((7, 5, 6), (-0.9, 0, 2.2), 4, 760, (1, 0.72, 0.45))
    area_light((0, 0, 9), (0, 0, 0), 6, 420, (0.55, 0.72, 1))
    return gates


def flash_gate(gate, at_frame, strength=14, glow_scale=1):
    light, material = gate
    key(light, "energy", [(at_frame - 3, 5), (at_frame, 5 * strength), (at_frame + 9, 5)])
    keys = [(at_frame - 3, GATE_GLOW), (at_frame, 2.6 * glow_scale), (at_frame + 9, GATE_GLOW)]
    key(hologram_gain(material), "default_value", keys)


def run_lap(tile, lap):
    with interpolation("LINEAR"):
        for f in range(lap.first, lap.last + 1):
            tile.location = on_ring(lap.position(f))
            tile.keyframe_insert("location", frame=f)


def laps(first, last):
    studio_scene()
    gates = machine_ring()
    token, _ = word_tile("sky", WHITE)
    point_light((0, -0.3, 0.1), 16, WHITE, 0.1, token, shadow=False)
    key_scale(token, [(first + 6, 0), (first + 16, 1)])
    token.location = on_ring(EXPLAINED_LAP.origin)
    token.keyframe_insert("location", frame=first - 2)
    for lap in (EXPLAINED_LAP, COUNTED_LAP, *FAST_LAPS, SLOW_LAP):
        run_lap(token, lap)

    for lap in (EXPLAINED_LAP, COUNTED_LAP, SLOW_LAP):
        for stop, f in lap.visits():
            flash_gate(gates[stop % MACHINES], f)
    last_flash = {}
    for lap in FAST_LAPS:
        for stop, f in lap.visits():
            machine = stop % MACHINES
            if f - last_flash.get(machine, -99) > 10:
                flash_gate(gates[machine], f, 8, 0.6)
                last_flash[machine] = f

    views = [
        (first, (-0.9, -6.9, 1.25), (-0.75, -4.1, 1.02), 42),
        (frame("Every token") + 26, (-0.6, -6.7, 1.22), (-0.75, -4.1, 1.03), 44),
        (EXPLAINED_LAP.first + 46, (1.0, -9.9, 4.2), (0, -0.4, 0.6), 33),
        (frame("Ten machines"), (0.9, -9.6, 4.9), (0, -0.3, 0.5), 33),
        (frame("ten trips", end=True) + 20, (0.2, -9.3, 5.6), (0, -0.3, 0.42), 33),
        (frame("On a slower one"), (-0.6, -9.6, 4.6), (0, -0.3, 0.5), 33),
        (last + 14, (0.5, -9.1, 3.5), (0.1, -0.5, 0.65), 35),
    ]
    face_camera(token, camera(first, last, views, fstop=2.4))


def guessing(first, last):
    scene = studio_scene()
    scene.render.motion_blur_shutter = 0.18
    gates = machine_ring()
    _place_small_model()
    guessed, checked = frame("next few tokens"), frame("and the big one")
    returned = frame("in one lap", end=True) + 4
    good, bad = frame("Good guesses"), frame("Bad ones")
    boarded = checked + 14

    widths = [tile_width(word) for word in GUESSES]
    centers = [sum(widths[:i]) + 0.12 * i + width / 2 for i, width in enumerate(widths)]
    row_width = sum(widths) + 0.12 * (len(widths) - 1)

    tiles = []
    for i, word in enumerate(GUESSES):
        tile, materials = word_tile(word, GUESS_COLOR)
        tiles.append(tile)
        appears = guessed - 26 + i * 8
        source = SMALL_MODEL + Vector((0, 0, 0.62))
        row = Vector((centers[i] - row_width / 2 + 0.15, -6.0, 1.32))
        judged_row = row + Vector((-0.15, -0.15, 0))
        offset = (centers[i] - row_width / 2) * 1.18 / RING_LENGTH
        ring_entry = on_ring(offset, TOKEN_HEIGHT + 0.28)
        with interpolation("LINEAR"):
            for f in range(first - 1, last + 2):
                if f < checked - 4:
                    t = smootherstep((f - appears) / 16)
                    location = source.lerp(row, t) + Vector((0, 0, 0.95 * math.sin(math.pi * t)))
                    scale = max(0.001, t)
                elif f < boarded:
                    t = smoothstep((f - checked + 4) / 18)
                    location, scale = row.lerp(ring_entry, t), 1 - 0.12 * t
                elif f < returned:
                    t = (f - boarded) / (returned - boarded)
                    progress = t * 0.7 + smoothstep(t) * 0.3
                    turn = math.sin(math.tau * progress)
                    rank = i if turn > 0 else len(GUESSES) - 1 - i
                    height = ring_entry.z + 0.37 * rank * turn**2
                    location, scale = on_ring(offset + progress, height), 0.88
                else:
                    t = smoothstep((f - returned) / 14)
                    location, scale = ring_entry.lerp(judged_row, t), 0.88 + 0.12 * t
                tile.location = location
                tile.scale = (scale,) * 3
                key_pose(tile, f, "location", "scale")
        if i == WRONG_GUESS:
            _recolor(materials, bad - 4, RED)
            _toss(tile, judged_row, bad + 8, last)
        else:
            _recolor(materials, good + 2 + i * 4, RIGHT_COLOR)

    for i, gate in enumerate(gates):
        f = int(boarded + (returned - boarded) * i / MACHINES)
        flash_gate(gate, f)
        if f + 20 < returned:
            flash_gate(gate, f + 9, 12)

    anchor_label("small model", SMALL_MODEL + Vector((0, 0, 0.02)))
    views = [
        (first, (-2.7, -10.2, 1.6), (-1.7, -5.6, 0.85), 37),
        (guessed + 6, (-0.7, -12.2, 1.9), (-0.1, -5.5, 1.02), 36),
        (checked + 30, (0.2, -12.7, 3.1), (0.1, -4.4, 0.95), 36),
        (returned - 6, (0.35, -12.8, 3.0), (0.15, -4.6, 0.95), 36),
        (good + 16, (0.35, -13.3, 2.0), (0.25, -5.8, 0.95), 36),
        (last + 16, (0.45, -13.0, 1.8), (0.35, -6, 0.87), 36),
    ]
    rig = camera(first, last, views, fstop=2.4)
    for i, tile in enumerate(tiles):
        facing = face_camera(tile, rig)
        if i == WRONG_GUESS:
            key(facing, "influence", [(bad + 8, 1), (bad + 9, 0)], "CONSTANT")
            tumble = [
                (bad + 9, (0, 0, 0)),
                (bad + 28, (-2.2, 1.3, 0.4)),
                (bad + 40, (-math.pi / 2, 0, 0.7)),
            ]
            key(tile, "rotation_euler", tumble, "LINEAR")


def _place_small_model():
    stand = group(SMALL_MODEL)
    cylinder(0.42, 0.16, (0, 0, 0.08), plinth(), stand, segments=64, bevel=0.02)
    ring(0.4, 0.006, glow("small model edge", AMBER, 4), stand, (0, 0, 0.165), segments=48)
    mini_pc(stand, (0, 0, 0.16))
    layers = model_stack(
        AMBER,
        (0, 0, 0.62),
        stand,
        "small model",
        layers=2,
        width=0.34,
        depth=0.24,
        strength=0.8,
        light=8,
    )
    sway(layers, TOTAL_FRAMES, 0)


def _recolor(materials, at_frame, color):
    body, rim, letters = materials
    change = [(at_frame, opaque(GUESS_COLOR)), (at_frame + 4, opaque(color))]
    key(body.node_tree.nodes["Principled BSDF"].inputs["Emission Color"], "default_value", change)
    for material, strength in ((rim, 3), (letters, 4.2)):
        inputs = glow_node(material).inputs
        key(inputs[0], "default_value", change)
        pop = [(at_frame, strength), (at_frame + 4, strength * 2.2), (at_frame + 16, strength * 0.9)]
        key(inputs[1], "default_value", pop)


def _toss(tile, start, at_frame, last):
    floor = 0.19
    with interpolation("LINEAR"):
        for f in range(at_frame, last + 2):
            t = (f - at_frame) / 24
            height = start.z + 1.1 * t - 4.9 * t * t
            if height < floor:
                bounce = max(0, t - 0.72)
                height = floor + max(0, 0.9 * bounce - 4.9 * bounce * bounce)
            rolled = 0.55 * t if t < 0.8 else 0.55 * (0.8 + (t - 0.8) * 0.35)
            tile.location = (start.x + rolled, start.y - 0.7 * min(t, 0.9), height)
            tile.keyframe_insert("location", frame=f)
