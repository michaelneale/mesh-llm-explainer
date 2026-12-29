import math
import random

from mathutils import Vector

import furniture as f
from animation import sway
from house import (
    CABLE_HEIGHT,
    CABLE_RADIUS,
    CABLE_Y,
    LAMPLIGHT,
    ROOM_DEPTH,
    cable_material,
    cables,
    closet_entry,
    concrete,
    slate,
    study_entry,
)
from machines import desktop_tower
from materials import black_metal, glow, pine, surface, tiled, walnut, wood
from objects import (
    area_light,
    box,
    cushion,
    cylinder,
    group,
    mesh,
    model_stack,
    place,
    point_light,
    sphere,
    tube,
)
from timing import TOTAL_FRAMES

HOUSE_X = 13.1
HOME_WALL_X = 5.9
LINK_RISE = 1.9
MIDDLE = ROOM_DEPTH / 2


class FriendsHouse:
    """A neighbour with one machine. `side` is -1 left of the main house, 1 right of it."""

    def __init__(self, side, color):
        self.side = side
        self.house = group((side * HOUSE_X, 0, 0))
        self.lights = []
        self.build()

        machine_x, desk_top, cable_height, exit_x = self.machine_spot
        desktop_tower(self.house, (machine_x, 2.55, desk_top), color)
        machine = self._at(machine_x, 2.5, desk_top + 0.5)
        self.model = model_stack(
            color, machine + Vector((0, -0.12, 0.4)), width=0.6, depth=0.4, name=f"friend {side}", light=9
        )
        sway(self.model, TOTAL_FRAMES, side)

        drop = Vector((machine.x, CABLE_Y, cable_height))
        cable = [machine + Vector((0, 0.12, -0.08)), Vector((machine.x, CABLE_Y, machine.z - 0.1)), drop]
        tube(cable, CABLE_RADIUS, cable_material())
        leaves = self._at(exit_x, CABLE_Y, cable_height)
        arrives = Vector((side * HOME_WALL_X, CABLE_Y, CABLE_HEIGHT))
        arc = [
            leaves.lerp(arrives, k / 32) + Vector((0, 0, LINK_RISE * math.sin(math.pi * k / 32)))
            for k in range(33)
        ]
        entry, room = (study_entry(), "study") if side < 0 else (closet_entry(), "closet")
        self.link = [drop, *arc, *entry]
        self.route_home = [*cable, *self.link[1:], *reversed(cables[room])]

    def _at(self, x, y, z):
        return self.house.location + Vector((x, y, z))


class Cabin(FriendsHouse):
    """A timber A-frame with a wood stove and string lights."""

    half_width, ridge = 2.95, 5.0
    machine_spot = (-0.35, 0.742, 2.2, 1.65)

    def build(self):
        half, ridge, house = self.half_width, self.ridge, self.house
        planks = tiled(
            "cabin planks", (0.40, 0.21, 0.10), (0.30, 0.15, 0.07), 2.6, 0.16, 0.6, gap=0.006, axes="XZ"
        )
        floor = tiled("light floor", (0.33, 0.17, 0.08), (0.24, 0.12, 0.055), 1.3, 0.13, 0.36, coat=0.25)
        beam = wood("cabin beam", (0.36, 0.20, 0.10), (0.22, 0.12, 0.06))
        box((half * 2 + 0.5, ROOM_DEPTH + 0.4, 0.5), (0, MIDDLE, -0.46), concrete(), 0.02, house)
        box((half * 2 + 0.3, ROOM_DEPTH + 0.2, 0.2), (0, MIDDLE, -0.1), floor, 0.01, house)
        back = [(-half, ROOM_DEPTH, 0), (half, ROOM_DEPTH, 0), (0, ROOM_DEPTH, ridge)]
        place(mesh("cabin back", back, [(0, 1, 2)], planks), parent=house)

        length, slope = math.hypot(half, ridge), math.atan2(ridge, half)
        for side in (-1, 1):
            middle, tilt = (side * half / 2, MIDDLE, ridge / 2), (0, side * slope, 0)
            for size, lift, material in (
                ((length + 0.45, ROOM_DEPTH + 0.5, 0.12), 0.15, slate()),
                ((length, ROOM_DEPTH, 0.05), 0.04, pine()),
            ):
                outward = Vector((side * math.sin(slope), 0, math.cos(slope))) * lift
                box(size, Vector(middle) + outward, material, 0.008, house, tilt)
            for y in (-0.12, 1.5):
                box((length + 0.4, 0.13, 0.15), (side * half / 2, y, ridge / 2), beam, 0.015, house, tilt)
        box((1.9, 0.12, 0.13), (0, -0.1, 3.35), beam, 0.015, house)
        self._hang_string_lights()
        self._add_stove()

        f.desk(house, -0.35, 2.55, 1.25)
        f.rug(house, 0, 1.35, 2.6, 1.4, (0.42, 0.10, 0.06))
        f.armchair(house, 0.75, 1.5, -0.5)
        f.plant(house, (1.5, 2.6, 0), 0.7, 6)
        self.lights.append(area_light((0, 1.2, 3.2), (0, 0, 0), 1.2, 85, LAMPLIGHT, house))

    def _hang_string_lights(self):
        bulb = glow("string light", (1, 0.68, 0.34), 9)
        for side in (-1, 1):
            low = Vector((side * (self.half_width + 0.12), -0.3, 0.25))
            high = Vector((side * 0.1, -0.3, self.ridge + 0.05))
            count = 11
            wire = [low.lerp(high, i / count) for i in range(count + 1)]
            for i, point in enumerate(wire):
                point.z -= 0.05 * (i % 2)
                sphere(0.045, point, bulb, self.house, 10)
            tube(wire, 0.008, black_metal(), self.house)

    def _add_stove(self):
        iron = surface("stove iron", (0.03, 0.03, 0.032), 0.55, 0.6)
        x, y = -1.6, 2.45
        box((0.52, 0.42, 0.56), (x, y, 0.42), iron, 0.02, self.house)
        for foot in (-0.2, 0.2):
            box((0.05, 0.34, 0.14), (x + foot, y, 0.07), iron, 0.005, self.house)
        box((0.34, 0.01, 0.26), (x, y - 0.214, 0.44), glow("stove fire", (1, 0.32, 0.06), 9), 0.004, self.house)
        cylinder(0.075, 4.6, (x, y, 2.95), iron, self.house)
        cylinder(0.14, 0.08, (x, y, 5.25), iron, self.house)
        self.lights.append(point_light((x, y - 0.5, 0.5), 14, (1, 0.42, 0.14), 0.1, self.house, shadow=False))
        log = wood("firewood", (0.42, 0.26, 0.14), (0.25, 0.14, 0.07))
        for row, count in enumerate((4, 3, 2)):
            for i in range(count):
                location = (3.25 + (i + row / 2) * 0.17, 0.9, row * 0.15 - 0.36)
                cylinder(0.08, 0.7, location, log, self.house, (math.pi / 2, 0, 0), segments=12)


class ModernHouse(FriendsHouse):
    """Two white concrete boxes, the upper one hanging past the lower, with solar panels on top."""

    machine_spot = (0.75, 3.35, 4.45, -1.6)
    upper_floor = 2.62

    def build(self):
        white = surface("white render", (0.74, 0.75, 0.76), 0.6, variation=0.05, variation_scale=2)
        house, upper = self.house, self.upper_floor
        box((5.2, ROOM_DEPTH + 0.4, 0.5), (0, MIDDLE, -0.46), concrete(), 0.02, house)
        self._add_box(white, -0.35, 3.9, 0, 2.4, (0.16, 0.30, 0.34), concrete())
        self._add_box(white, 0.55, 4.2, upper, 2.15, (0.72, 0.70, 0.66), walnut())

        slat = wood("cedar slat", (0.42, 0.20, 0.09), (0.28, 0.13, 0.06))
        for i in range(9):
            box((0.06, 0.09, 2.5), (1.78 + i * 0.105, 0.1, 1.2), slat, 0.006, house)
        glow_strip = glow("soffit strip", (0.25, 0.85, 0.9), 7)
        box((4.0, 0.03, 0.025), (0.55, -0.42, upper - 0.195), glow_strip, 0, house)
        self._add_solar_panels(upper + 2.32)
        self._furnish_downstairs()
        self._furnish_upstairs(upper)

    def _add_box(self, shell, x, width, floor, height, wall_color, floor_material):
        house, depth = self.house, ROOM_DEPTH + 0.5
        middle = MIDDLE - 0.2
        wall = surface(f"modern wall {wall_color}", wall_color, 0.9)
        box((width, 0.08, height), (x, ROOM_DEPTH + 0.04, floor + height / 2), wall, 0, house)
        box((width, depth, 0.03), (x, middle, floor + 0.012), floor_material, 0, house)
        for z in (floor - 0.09, floor + height + 0.09):
            box((width + 0.36, depth, 0.18), (x, middle, z), shell, 0.012, house)
        for side in (-1, 1):
            location = (x + side * (width / 2 + 0.09), middle, floor + height / 2)
            box((0.18, depth, height + 0.02), location, shell, 0.012, house)

    def _add_solar_panels(self, roof):
        cell = tiled(
            "solar cell", (0.012, 0.03, 0.10), (0.016, 0.04, 0.13), 0.2, 0.2, 0.12,
            gap=0.012, gap_color=(0.35, 0.4, 0.45), coat=0.8,
        )
        frame = surface("solar frame", (0.6, 0.62, 0.65), 0.35, 0.9)
        for i in range(3):
            mount = group((-0.75 + i * 1.3, 1.1, roof + 0.34), self.house, (math.radians(38), 0, 0))
            box((1.16, 1.0, 0.03), (0, 0, 0), frame, 0.005, mount)
            box((1.10, 0.94, 0.01), (0, 0, 0.021), cell, 0, mount)

    def _furnish_downstairs(self):
        house = self.house
        fabric = surface("sofa fabric", (0.62, 0.30, 0.10), 0.95)
        cushion((1.7, 0.8, 0.34), (-0.7, 2.3, 0.30), fabric, house)
        cushion((1.7, 0.26, 0.55), (-0.7, 2.66, 0.62), fabric, house)
        for side in (-1, 1):
            cushion((0.24, 0.8, 0.42), (-0.7 + side * 0.85, 2.3, 0.44), fabric, house)
        f.rug(house, -0.6, 1.3, 2.2, 1.2, (0.55, 0.52, 0.44))
        f.plant(house, (0.95, 2.4, 0), 1.35, 9)
        f.framed_art(house, -0.7, ROOM_DEPTH - 0.02, 1.62, 0.8, 0.55, 2)
        self.lights.append(area_light((-0.3, 1.3, 2.33), (0, 0, 0), 1.6, 70, (1, 0.84, 0.66), house))

    def _furnish_upstairs(self, floor):
        house = self.house
        f.desk(group((0, 0, floor), house), 0.75, 2.55, 1.5, top=walnut())
        f.bookshelf(group((0, 0, floor), house), 2.0, 2.9, 0.85, 1.6, 4, seed=31)
        shade = glow("globe lamp", (1, 0.86, 0.66), 5)
        rng = random.Random(4)
        for i in range(3):
            x, z = -0.95 + i * 0.36, floor + 1.72 - rng.uniform(0.1, 0.55)
            tube([(x, 1.5, floor + 2.15), (x, 1.5, z)], 0.006, black_metal(), house)
            sphere(0.11, (x, 1.5, z), shade, house)
        f.armchair(group((0, 0, floor), house), -0.7, 1.9, 0.5)
        self.lights.append(area_light((0.5, 1.2, floor + 2.08), (0, 0, 0), 1.6, 60, (0.86, 0.93, 1), house))


def link_material():
    return glow("friend link", (0.03, 0.38, 1.0), 0)
