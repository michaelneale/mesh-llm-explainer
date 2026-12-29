import math

import bpy
from mathutils import Matrix, Vector

from animation import interpolation, key, key_pose, key_scale, pulse
from easing import smootherstep
from machines import graphics_card
from materials import BLUE, CYAN, WHITE, NodeGraph, glow, glow_node, plinth, surface
from objects import (
    area_light,
    box,
    boxes_mesh,
    cylinder,
    group,
    model_layer,
    place,
    point_light,
    ring,
    tube,
)
from ring_shots import studio_floor, studio_scene
from stage import anchor_label, camera
from terrain import build_map, project
from timing import frame

PLACEHOLDER_SITES = [(-6.0, 40.6), (-0.9, 41.3)]
MODEL_CENTER = Vector((0, -1.0, 3.4))
QUARTER_COLUMNS, QUARTER_ROWS, QUARTER_LAYERS = 17, 2, 7
CUBE, CUBE_SPACING = 0.105, 0.125

BLOCK, BLOCK_SPACING, BLOCKS_PER_ROW = 0.30, 0.335, 8


def inkling(first, last):
    studio_scene()
    lands, linked = frame("on four GPUs"), frame("at two sites")
    ground_height = build_map((lands - 12, lands + 22))
    area_light((-7, -5, 8), (0.7, 0, -0.9), 4, 760, (1, 0.80, 0.58))
    area_light((7, 6, 6), (-0.8, 0, 2.3), 4, 300, (0.45, 0.65, 1))
    map_light = area_light((0, -9, 5), (1.05, 0, 0), 5, 320, (0.7, 0.82, 1))
    key(map_light.data, "energy", [(lands - 6, 25), (lands + 30, 320)])

    fill = area_light((0, -2, 1.8), (math.pi, 0, 0), 3, 32, (0.35, 0.62, 1))
    key(fill.data, "energy", [(lands - 6, 32), (lands + 18, 0)])

    sites = [_build_site(*project(*site), ground_height) for site in PLACEHOLDER_SITES]
    cards = [
        graphics_card((site.x, site.y + offset, site.z + 0.05), (0.1, 0.5, 1), 0.98)
        for site in sites
        for offset in (-0.32, 0.42)
    ]
    for i, card in enumerate(cards):
        _drop_model_quarter(i, card, lands - 4 + i * 4, first, last)

    anchor_label("left site", sites[0] + Vector((-1.0, -1.1, 0)))
    anchor_label("right site", sites[1] + Vector((1.0, -1.1, 0)))
    anchor_label("link", (sites[0] + sites[1]) / 2 + Vector((0, 0, 2.75)))
    _link_sites(sites, linked, last)
    views = [
        (first, (-1.5, -5.6, 3.5), (0, -1.0, 3.42), 46),
        (lands - 22, (1.0, -6.4, 3.9), (0, -1.0, 3.36), 46),
        (linked + 34, (-0.4, -11.2, 6.4), (0, 0, 1.15), 36),
        (last + 30, (0.8, -12.0, 7.4), (0, 0.1, 0.92), 36),
    ]
    camera(first, last, views, fstop=2.4)


def _build_site(x, y, ground_height):
    offsets = (-1, -0.5, 0, 0.5, 1)
    z = max(ground_height(x + dx, y + dy) for dx in offsets for dy in offsets) + 0.02
    cylinder(1.12, 0.10, (x, y, z + 0.02), plinth(), segments=64, bevel=0.02)
    ring(1.1, 0.012, glow("site edge", (0.05, 0.45, 1), 4), location=(x, y, z + 0.075), segments=80)
    return Vector((x, y, z))


def _parameter_cubes():
    if "parameter cubes" in bpy.data.materials:
        return bpy.data.materials["parameter cubes"]
    material = bpy.data.materials.new("parameter cubes")
    graph = NodeGraph(material)
    half_cell = (CUBE_SPACING / 2, CUBE_SPACING, CUBE_SPACING / 2)
    shifted = graph.add("VectorMath", {0: graph.object_position(), 1: half_cell}, operation="ADD")
    cell = graph.add("VectorMath", {0: shifted.outputs[0], 1: (CUBE_SPACING,) * 3}, operation="SNAP")
    step = graph.add("Value").outputs[0]
    step.driver_add("default_value").driver.expression = "floor(frame/6)"
    random = graph.add("TexWhiteNoise", {"Vector": cell.outputs[0], "W": step}, noise_dimensions="4D")
    flicker = graph.math("MULTIPLY_ADD", graph.math("POWER", random.outputs[0], 4), 0.9, 0.035)
    graph.set(
        graph.surface,
        {
            "Base Color": (0.008, 0.04, 0.13, 1),
            "Roughness": 0.35,
            "Coat Weight": 0.15,
            "Emission Color": (0.08, 0.42, 1, 1),
            "Emission Strength": flicker,
        },
    )
    return material


def _drop_model_quarter(number, card, starts, first, last):
    corner = Vector((QUARTER_COLUMNS - 1, QUARTER_ROWS - 1, QUARTER_LAYERS - 1)) * CUBE_SPACING / 2
    centers = [
        Vector((x, y, z)) * CUBE_SPACING - corner
        for x in range(QUARTER_COLUMNS)
        for y in range(QUARTER_ROWS)
        for z in range(QUARTER_LAYERS)
    ]
    half = Vector((CUBE, CUBE, CUBE)) / 2
    bounds = [(center - half, center + half) for center in centers]
    quarter = place(boxes_mesh("parameters", bounds, _parameter_cubes()))
    point_light((0, 0, 0), 25, BLUE, 0.3, quarter, shadow=False)
    offset = Vector((0, (number - 1.5) * QUARTER_ROWS * CUBE_SPACING, 0))
    seat = card.location + Vector((0, 0.02, 1.22))
    with interpolation("LINEAR"):
        for f in range(first - 1, last + 2):
            t = smootherstep((f - starts) / 34)
            turn = (0.30 * math.sin((f - first) * 0.012) + 0.25) * (1 - t)
            floating = MODEL_CENTER + Matrix.Rotation(turn, 3, "Z") @ offset
            lift = 1.1 * math.sin(math.pi * t) + 0.03 * math.sin(f * 0.06 + number)
            quarter.location = floating.lerp(seat, t) + Vector((0, 0, lift))
            quarter.rotation_euler = (0, 0, turn)
            quarter.scale = (1 - 0.32 * t,) * 3
            key_pose(quarter, f, "location", "rotation_euler", "scale")


def _link_sites(sites, linked, last):
    start, end = (site + Vector((0, 0.05, 1.0)) for site in sites)
    arc = [
        start.lerp(end, k / 40) + Vector((0, 0, 1.7 * math.sin(math.pi * k / 40))) for k in range(41)
    ]
    material = glow("link", (0.05, 0.45, 1), 0)
    line = tube(arc, 0.018, material)
    key(line, "hide_render", [(linked - 2, True), (linked - 1, False)], "CONSTANT")
    key(glow_node(material).inputs[1], "default_value", [(linked, 0), (linked + 14, 3)])
    for i, f in enumerate(range(linked + 10, last, 13)):
        outward = i % 2 == 0
        points, color = (arc, WHITE) if outward else (arc[::-1], CYAN)
        pulse(points, f, f + 17, color, 0.06, 23, 0.059, 10)


def speeds(first, last):
    studio_scene()
    studio_floor(roughness=0.2)
    guess, estimate = frame("With guessing"), frame("sixty to seventy")
    _measured_tower(-2.1, first - 30, first - 12)
    _estimated_tower(2.1, guess + 10, frame("seventy-six", end=True))
    anchor_label("measured", (-2.1, -0.2, 1.32))
    anchor_label("estimated", (2.1, -0.2, 3.62))
    area_light((-5, -6, 7), (0.8, 0, -0.7), 4, 330, (0.85, 0.92, 1))
    area_light((6, 4, 6), (-0.9, 0, 2.2), 4, 360, (1, 0.70, 0.42))
    views = [
        (first, (-3.0, -6.6, 1.5), (-1.9, 0, 1.05), 36),
        (estimate + 2, (-0.3, -11.2, 2.3), (0, 0, 1.95), 36),
        (last + 20, (0.8, -10.9, 2.5), (0, 0, 1.98), 36),
    ]
    camera(first, last, views, fstop=2.8)


def _measured_tower(x, first, last):
    bright = surface(
        "certain token",
        (0.03, 0.13, 0.35),
        0.25,
        coat=0.6,
        emission=(0.08, 0.42, 1),
        emission_strength=0.55,
    )
    dim = surface(
        "variable token",
        (0.02, 0.08, 0.2),
        0.3,
        coat=0.5,
        emission=(0.05, 0.3, 0.9),
        emission_strength=0.22,
    )

    def solid_block(location, parent, certain):
        look = bright if certain else dim
        return box((BLOCK,) * 3, location, look, 0.025, parent, segments=3)

    _stack_tokens(x, 15, 19, first, last, solid_block)


def _estimated_tower(x, first, last):
    def outlined_block(location, parent, certain):
        color, rim_glow = ((0.55, 0.75, 1), 1.0) if certain else ((0.32, 0.45, 0.65), 0.5)
        name = "certain estimate" if certain else "variable estimate"
        block = model_layer(
            (BLOCK,) * 3, location, color, parent, name, 0.10, 0.4, 0.011, rim_glow, shimmer=False
        )
        block.active_material.surface_render_method = "BLENDED"
        return block

    _stack_tokens(x, 60, 76, first, last, outlined_block)


def _stack_tokens(x, certain, total, first, last, build_block):
    tower = group((x, 0, 0))
    base = (BLOCKS_PER_ROW * BLOCK_SPACING + 0.24, 1.0, 0.12)
    box(base, (0, 0, 0.06), plinth(), 0.02, tower)
    for i in range(total):
        row, column = divmod(i, BLOCKS_PER_ROW)
        location = Vector(
            ((column - 3.5) * BLOCK_SPACING, 0, 0.13 + BLOCK_SPACING / 2 + row * BLOCK_SPACING)
        )
        block = build_block(location, tower, i < certain)
        f = int(first + (last - first) * i / total)
        key_scale(block, [(f, 0), (f + 5, 1.12), (f + 9, 1)])
        key(block, "location", [(f, location + Vector((0, 0, 0.5))), (f + 8, location)])
