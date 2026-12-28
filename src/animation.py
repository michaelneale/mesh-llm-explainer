import math
from contextlib import contextmanager

import bpy
from mathutils import Vector

from easing import clamp, smoothstep
from materials import WHITE, glow
from objects import point_light, sphere


@contextmanager
def interpolation(kind):
    preferences = bpy.context.preferences.edit
    previous = preferences.keyframe_new_interpolation_type
    preferences.keyframe_new_interpolation_type = kind
    yield
    preferences.keyframe_new_interpolation_type = previous


def key(target, path, keys, kind="BEZIER"):
    with interpolation(kind):
        for frame, value in keys:
            setattr(target, path, value)
            target.keyframe_insert(path, frame=frame)


def key_scale(obj, keys):
    key(obj, "scale", [(frame, (scale,) * 3) for frame, scale in keys])


def key_pose(obj, frame, *paths):
    for path in paths:
        obj.keyframe_insert(path, frame=frame)


def hide_from(obj, frame):
    key(obj, "hide_render", [(1, False), (frame, True)], "CONSTANT")


def spin(obj, radians_per_frame, last_frame):
    x, y, _ = obj.rotation_euler
    turn = [(1, (x, y, 0)), (last_frame, (x, y, last_frame * radians_per_frame))]
    key(obj, "rotation_euler", turn, "LINEAR")


class Path:
    def __init__(self, points):
        self.points = [Vector(p) for p in points]
        self.distances = [0]
        for a, b in zip(self.points, self.points[1:]):
            self.distances.append(self.distances[-1] + (b - a).length)
        self.length = self.distances[-1]

    def at(self, progress):
        distance = clamp(progress) * self.length
        last = len(self.points) - 2
        i = next(i for i in range(last + 1) if distance <= self.distances[i + 1] or i == last)
        step = max(1e-9, self.distances[i + 1] - self.distances[i])
        return self.points[i].lerp(self.points[i + 1], min(1, (distance - self.distances[i]) / step))


def pulse(points, first, last, color=WHITE, radius=0.07, beads=20, spacing=0.053, light=12, ease=smoothstep):
    path = Path(points)
    material = glow(f"pulse {color}", color, 13)
    head = {f: ease((f - first) / (last - first)) for f in range(first, last + 1)}
    with interpolation("LINEAR"):
        for i in range(beads):
            bead = sphere(radius * (1 - i / beads) ** 0.8, (0, 0, 0), material, segments=12)
            for f, progress in head.items():
                bead.location = path.at(progress - i * spacing / path.length)
                bead.keyframe_insert("location", frame=f)
            for f, scale in ((first - 1, 0), (first, 1), (last, 1), (last + 2, 0)):
                bead.scale = (scale,) * 3
                bead.keyframe_insert("scale", frame=f)
        lamp = point_light((0, 0, 0), 0, color, 0.08, shadow=False)
        for f, progress in head.items():
            lamp.location = path.at(progress) - Vector((0, 0.15, 0))
            lamp.keyframe_insert("location", frame=f)
        for f, energy in ((first - 1, 0), (first + 2, light), (last - 1, light), (last + 3, 0)):
            lamp.data.energy = energy
            lamp.data.keyframe_insert("energy", frame=f)


def sway(obj, last_frame, phase):
    for f in range(1, last_frame, 48):
        obj.rotation_euler = (0, 0, 0.45 * math.sin(f * 0.018 + phase))
        obj.keyframe_insert("rotation_euler", frame=f)
