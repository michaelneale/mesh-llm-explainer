import math
import re

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from animation import interpolation, key, key_pose, pulse
from easing import smootherstep, smoothstep
from house import MODEL_COLORS, MODEL_ROOMS, cable_route, machine_positions, models
from house_shots import TOKEN, TOUR, background_traffic, house_scene
from materials import CYAN, WHITE, glow
from objects import UPRIGHT, group, place
from stage import camera
from timing import ASSETS, frame

LOGO_DEPTH, LOGO_HEIGHT = 1.0, 13.2
UNITS_PER_SVG_PIXEL = 0.0285
LOGO_CENTER = (343, 103.5)
MARK_CENTER = (101.5, 103.5)
MARK_RIGHT_EDGE = 190
MARK_OFFSET = (LOGO_CENTER[0] - MARK_CENTER[0]) * UNITS_PER_SVG_PIXEL


class Outline:
    def __init__(self, path):
        self.points = []
        self.handles = []
        for command, numbers in re.findall(r"([MLC])([^MLCZ]*)", path):
            values = [float(n) for n in re.findall(r"-?\d*\.?\d+", numbers)]
            pairs = list(zip(values[::2], values[1::2]))
            if command == "C":
                for leave, arrive, point in zip(pairs[::3], pairs[1::3], pairs[2::3]):
                    self.handles[-1][1] = leave
                    self._add(point, arrive)
            else:
                for point in pairs:
                    self._add(point, point)
        if len(self.points) > 2 and math.dist(self.points[0], self.points[-1]) < 0.05:
            self.handles[0][0] = self.handles.pop()[0]
            self.points.pop()
        xs, ys = zip(*self.points)
        self.left, self.right = min(xs), max(xs)
        self.center = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)

    def _add(self, point, arriving_handle):
        self.points.append(point)
        self.handles.append([arriving_handle, point])

    def build(self, center, material, thickness, parent):
        def to_scene(point):
            x, y = point
            return (x - center[0]) * UNITS_PER_SVG_PIXEL, -(y - center[1]) * UNITS_PER_SVG_PIXEL, 0

        curve = bpy.data.curves.new("logo", "CURVE")
        curve.dimensions = "2D"
        curve.fill_mode = "BOTH"
        curve.extrude = thickness
        curve.resolution_u = 4
        curve.materials.append(material)
        spline = curve.splines.new("BEZIER")
        spline.bezier_points.add(len(self.points) - 1)
        spline.use_cyclic_u = True
        for knot, point, (arriving, leaving) in zip(spline.bezier_points, self.points, self.handles):
            knot.co = to_scene(point)
            knot.handle_left_type = knot.handle_right_type = "FREE"
            knot.handle_left = to_scene(arriving)
            knot.handle_right = to_scene(leaving)
        return place(curve, rotation=UPRIGHT, parent=parent)


def _read_logo():
    svg = (ASSETS / "logo.svg").read_text()
    path = re.search(r' d="([^"]+)"', svg)[1]
    outlines = [Outline(part) for part in re.findall(r"M[^M]+", path)]
    mark = [outline for outline in outlines if outline.right < MARK_RIGHT_EDGE]
    letters = [outline for outline in outlines if outline.right >= MARK_RIGHT_EDGE]
    return sorted(mark, key=lambda o: o.center[0]), sorted(letters, key=lambda o: o.left)


def logo(first, last):
    scene = house_scene()
    rise, named = frame("none of them", -0.1), frame("That's Mesh LLM")
    for room in MODEL_ROOMS:
        models[room].scale = (1.15,) * 3
    for i in range(9):
        start = first - 20 + i * 17
        pulse(cable_route(*TOUR), start, start + 66, **{**TOKEN, "beads": 30})
    background_traffic(named, last - 10, 16, 31, (WHITE, CYAN))

    mark, letters = _read_logo()
    lockup = group((0, LOGO_DEPTH, LOGO_HEIGHT))
    centered_mark = (MARK_OFFSET, LOGO_DEPTH, LOGO_HEIGHT)
    key(lockup, "location", [(named + 4, centered_mark), (named + 34, (0, LOGO_DEPTH, LOGO_HEIGHT))])
    left_to_right = sorted(MODEL_ROOMS, key=lambda room: machine_positions[room].xz.to_tuple())
    for i, (chevron, room) in enumerate(zip(mark, left_to_right)):
        _fly_chevron_from_machine(chevron, room, rise + i * 3, lockup)
    for i, letter in enumerate(letters):
        _raise_letter(letter, named + 16 + min(i, 4) * 2, lockup)

    views = [
        (first - 10, (0.4, -16.0, 3.0), (0, 1.5, 3.2), 36),
        (rise - 14, (0, -18.2, 3.1), (0, 1.5, 3.6), 36),
        (rise + 60, (0, -20.0, 8.3), (0, 1.0, 11.9), 36),
        (last + 30, (0, -21.4, 8.4), (0, 1.0, 12.0), 36),
    ]
    camera(first, last, views, fstop=5)
    _clear_stars_behind_logo(scene, last)


def _fly_chevron_from_machine(chevron, room, departs, lockup):
    material = glow("logo mark", (0.80, 0.92, 1), 1.7)
    shape = chevron.build(MARK_CENTER, material, 0.10, lockup)
    seat = Vector((-MARK_OFFSET, 0, 0))
    outward = Vector(
        (chevron.center[0] - MARK_CENTER[0], 0, MARK_CENTER[1] - chevron.center[1])
    ).normalized()
    machine = machine_positions[room]
    start = machine + Vector((0, -0.2, 0.6))
    above = Vector((start.x * 1.15, -2.6, start.z + 3))
    end = Vector((0, LOGO_DEPTH, LOGO_HEIGHT)) + outward * 1.6
    flight = [
        start * (1 - t) ** 2 + above * 2 * t * (1 - t) + end * t * t for t in (k / 24 for k in range(25))
    ]
    arrives = departs + 24
    pulse(flight, departs, arrives, MODEL_COLORS[room], 0.13, 44, 0.082, 60)
    with interpolation("LINEAR"):
        for f in range(arrives - 3, arrives + 34):
            unsettled = 1 - smootherstep((f - arrives) / 22)
            shape.location = seat + outward * 1.6 * unsettled
            shape.rotation_euler = (math.pi / 2, -1.2 * unsettled, 0)
            shape.scale = (max(0.001, smoothstep((f - arrives + 3) / 7)),) * 3
            key_pose(shape, f, "location", "rotation_euler", "scale")


def _raise_letter(letter, starts, lockup):
    shape = letter.build(letter.center, glow("logo letters", (0.93, 0.96, 1), 1.35), 0.05, lockup)
    x = (letter.center[0] - LOGO_CENTER[0]) * UNITS_PER_SVG_PIXEL
    z = (LOGO_CENTER[1] - letter.center[1]) * UNITS_PER_SVG_PIXEL
    key(shape, "location", [(starts, (x, 0, z - 0.7)), (starts + 16, (x, 0, z))])
    key(shape, "scale", [(starts - 1, (0, 0, 0)), (starts + 5, (1, 1, 1))])


def _clear_stars_behind_logo(scene, last):
    for f in (last - 60, last):
        scene.frame_set(f)
        for star in [obj for obj in scene.objects if obj.get("star")]:
            view = world_to_camera_view(scene, scene.camera, star.matrix_world.translation)
            if 0.04 < view.x < 0.96 and 0.36 < view.y < 0.94:
                bpy.data.objects.remove(star)
