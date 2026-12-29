import math
import random

from mathutils import Vector

from animation import Path, hide_from, interpolation, key, key_pose, key_scale, pulse
from easing import linear, smootherstep, smoothstep
from friends import Cabin, ModernHouse, link_material
from house import (
    CABLE_GLOW,
    CABLE_RADIUS,
    COLUMN_X,
    JUNCTION_GLOW,
    MODEL_COLORS,
    MODEL_ROOMS,
    build_house,
    cable_material,
    cable_route,
    clinic_devices,
    flash_model,
    junction_material,
    machine_positions,
    models,
    room_lights,
    room_origin,
)
from materials import AMBER, BLUE, CORAL, CYAN, GREEN, VIOLET, WHITE, glow_node
from objects import group, light_in, model_layer, point_light, tube
from shots import SHOTS
from stage import anchor_label, camera, new_scene
from timing import frame

LAPTOP = Vector((COLUMN_X[0] + 0.05, 2.56, 0.875))
ROOM_ORDER = ("study", "gaming", "closet", "code", "clinic", "library")
TOUR = ("study", "code", "library", "clinic", "closet", "gaming", "study")

DOT = dict(radius=0.05, beads=23, spacing=0.053, light=8)
SMALL_DOT = dict(radius=0.05, beads=17, spacing=0.047, light=6)
MESSAGE = dict(radius=0.075, beads=30, spacing=0.053, light=16)
REQUEST = dict(radius=0.06, beads=27, spacing=0.047, light=12)
REROUTED = dict(radius=0.065, beads=27, spacing=0.047, light=12)
FRIEND_MESSAGE = dict(radius=0.11, beads=30, spacing=0.08, light=20)
TOKEN = dict(radius=0.07, beads=34, spacing=0.059, light=14, ease=linear)


def house_scene(label_height=0.27):
    scene = new_scene("night", ambient=0.5, exposure=0.55)
    build_house()
    for room in MODEL_ROOMS:
        anchor_label(room, models[room].location + Vector((0, 0, label_height)))
    return scene


def flicker_lights(room, keys):
    for light in room_lights[room]:
        energy = light.data.energy
        key(light.data, "energy", [(f, energy * factor) for f, factor in keys])


def fade_model(room, keys):
    key_scale(models[room], keys)
    light = light_in(models[room]).data
    energy = light.energy
    key(light, "energy", [(f, energy * factor) for f, factor in keys])


def light_up_cables(start, end):
    for material, strength in ((cable_material(), CABLE_GLOW), (junction_material(), JUNCTION_GLOW)):
        keys = [(start, 0), (end, strength * 2.2), (end + 22, strength)]
        key(glow_node(material).inputs[1], "default_value", keys)


def background_traffic(first, last, count, seed, colors=(WHITE,), radius=0.05):
    rng = random.Random(seed)
    for i in range(count):
        origin = rng.choice(ROOM_ORDER)
        destination = rng.choice([room for room in ROOM_ORDER[1:] if room != origin])
        start = int(first + (last - first) * i / count)
        route = cable_route(origin, destination)
        duration = int(8 + Path(route).length * 3.6)
        pulse(route, start, start + duration, rng.choice(colors), radius, 15, 0.047, 5)


def pull_back_from_laptop():
    study = COLUMN_X[0]
    return [
        (SHOTS["question"][1] - 26, (study + 0.12, 1.40, 1.06), LAPTOP + Vector((0, 0, 0.01)), 42),
        (frame("You ask your own") + 8, (-0.2, -18.6, 3.2), (-0.1, 1.5, 3.4), 41),
        (frame("which machines are running") + 6, (-0.7, -15.6, 2.9), (-0.55, 1.7, 3.05), 40),
        (frame("to the right one") + 8, (0.6, -14.8, 2.9), (0.5, 1.7, 3.0), 40),
        (frame("There's no central") + 20, (0.2, -17.8, 3.3), (0, 1.5, 3.4), 41),
        (SHOTS["routing"][1], (0.5, -17.4, 3.4), (0, 1.5, 3.4), 41),
        (frame("even your friends'") + 22, (0.2, -30.6, 4.6), (0, 1.5, 4.4), 32),
        (SHOTS["friends"][1] + 30, (-0.2, -29.8, 4.4), (0, 1.5, 4.4), 32),
    ]


def busy_mesh_traffic():
    colors = (WHITE, CYAN, AMBER, GREEN, CORAL, VIOLET)
    background_traffic(frame("There's no central") - 6, SHOTS["routing"][1] + 5, 16, 9, colors, 0.055)


def question(first, last):
    house_scene()
    for room in MODEL_ROOMS:
        fade_model(room, [(1, 0)])
    light_up_cables(last + 40, last + 50)
    opening = (first - 10, (COLUMN_X[0] - 0.62, 1.15, 1.22), LAPTOP + Vector((-0.08, -0.02, 0)), 42)
    camera(first, last, [opening, *pull_back_from_laptop()[:2]], fstop=1.8)


def mesh(first, last):
    house_scene()
    computers, share = frame("a group of computers") + 8, frame("share their")
    for i, room in enumerate(("gaming", "closet", "library", "code", "clinic")):
        f = computers + i * 10
        flicker_lights(room, [(f, 0), (f + 3, 1.5), (f + 5, 0.5), (f + 16, 1)])
        f = share + i * 5 - 8
        fade_model(room, [(f, 0), (f + 9, 1.25), (f + 16, 1)])
    joined = frame("It's part of")
    light_up_cables(joined + 8, joined + 34)
    pulse(cable_route("study", "closet"), joined + 50, joined + 90, **DOT)
    pulse(cable_route("study", "code"), joined + 58, joined + 90, **DOT)
    pulse(cable_route("closet", "clinic", "library"), joined + 80, joined + 120, **DOT)
    background_traffic(share, last, 9, 4)
    camera(first, last, pull_back_from_laptop(), fstop=1.8)


def routing(first, last):
    house_scene()
    known = frame("which machines are running")
    for i, room in enumerate(ROOM_ORDER[1:]):
        f = known + i * 9
        fade_model(room, [(f, 1), (f + 5, 1.3), (f + 18, 1)])
        pulse(cable_route(room, "study"), f + 2, f + 34, MODEL_COLORS[room], **SMALL_DOT)

    sent, arrived = frame("it passes your question"), frame("to the right one") + 8
    answered = frame("brings back the answer")
    pulse(cable_route("study", "closet"), sent, arrived, **MESSAGE)
    light = light_in(models["closet"]).data
    key(light, "energy", [(arrived - 2, 5), (arrived + 4, 60), (answered + 4, 40), (answered + 20, 5)])
    key_scale(models["closet"], [(arrived - 2, 1), (arrived + 5, 1.35), (answered, 1.3), (answered + 12, 1)])
    pulse(cable_route("closet", "study"), answered - 4, answered + 30, AMBER, **MESSAGE)

    busy_mesh_traffic()
    camera(first, last, pull_back_from_laptop(), fstop=1.8)


def friends(first, last):
    house_scene()
    introduced, shared = frame("even your friends'"), frame("if you share your mesh") - 8
    for i, friend in enumerate((Cabin(-1, VIOLET), ModernHouse(1, GREEN))):
        f = introduced + i * 7
        flicker = [(f, 0.12), (f + 3, 1.4), (f + 5, 0.5), (f + 14, 1)]
        for light in friend.lights:
            energy = light.data.energy
            key(light.data, "energy", [(at, energy * factor) for at, factor in flicker])
        key_scale(friend.model, [(f + 4, 0), (f + 13, 1.25), (f + 20, 1)])
        model_light = light_in(friend.model).data
        key(model_light, "energy", [(f + 4, 0), (f + 13, model_light.energy)])

        line = tube(friend.link, CABLE_RADIUS * 1.5, link_material())
        key(line, "hide_render", [(shared - 1, True), (shared, False)], "CONSTANT")
        for k in range(3):
            start = shared + 6 + i * 7 + k * 16
            route = friend.route_home if k % 2 == 0 else friend.route_home[::-1]
            pulse(route, start, start + 32, (VIOLET, GREEN)[i] if k % 2 == 0 else WHITE, **FRIEND_MESSAGE)
    key(glow_node(link_material()).inputs[1], "default_value", [(shared, 0), (shared + 16, CABLE_GLOW * 1.6)])
    busy_mesh_traffic()
    background_traffic(first + 10, last, 7, 21, (WHITE, CYAN))
    camera(first, last, pull_back_from_laptop(), fstop=1.8)


def code(first, last):
    house_scene()
    praised = frame("This one's great")
    background_traffic(first, praised, 4, 3)
    pulse(cable_route("study", "code"), praised - 12, praised + 10, **REQUEST)
    flash_model("code", praised + 12)
    pulse(cable_route("code", "study"), praised + 30, praised + 60, GREEN, **REQUEST)
    room = room_origin("code")
    views = [
        (first - 10, room + Vector((1.5, -6.2, 1.35)), room + Vector((0.75, 2.5, 1.2)), 36),
        (last + 24, room + Vector((0.55, -2.4, 1.5)), room + Vector((0.12, 2.5, 1.28)), 36),
    ]
    camera(first, last, views)


def medicine(first, last):
    house_scene()
    pulse(cable_route("study", "clinic")[-7:], first - 2, first + 13, **REQUEST)
    flash_model("clinic", first + 13)
    room = room_origin("clinic")
    views = [
        (first - 30, room + Vector((-1.1, -1.75, 1.6)), room + Vector((-0.1, 2.6, 1.35)), 36),
        (last + 30, room + Vector((-0.5, -1.0, 1.5)), room + Vector((-0.05, 2.6, 1.35)), 36),
    ]
    camera(first, last, views)


def cut_clinic_power(at_frame):
    screen, tower = clinic_devices
    hide_from(screen, at_frame)
    for part in tower.children_recursive:
        if part.type == "LIGHT":
            key(part.data, "energy", [(at_frame - 1, part.data.energy), (at_frame + 4, 0)])
        elif part.type != "EMPTY" and "Emission" in part.active_material.node_tree.nodes:
            hide_from(part, at_frame)


def offline(first, last):
    house_scene()
    lost = frame("offline", 0.05)
    flicker = [(-1, 1), (0, 0.15), (2, 0.8), (4, 0.05), (6, 0.35), (8, 0)]
    flicker_lights("clinic", [(lost + delay, factor) for delay, factor in flicker])
    fade_model("clinic", [(lost - 1, 1), (lost + 2, 1.1), (lost + 9, 0)])
    cut_clinic_power(lost + 3)

    rerouted = frame("a machine with the same") + 22
    pulse(cable_route("closet", "clinic"), first - 8, lost - 6, **REQUEST)
    pulse(cable_route("closet", "clinic")[:-2], lost + 6, lost + 22, **REROUTED)
    handover = {**REROUTED, "beads": 30, "light": 14}
    pulse(cable_route("clinic", "library")[2:], lost + 22, rerouted, **handover)
    light = light_in(models["library"]).data
    key(light, "energy", [(rerouted - 2, 5), (rerouted + 4, 34), (rerouted + 40, 13)])
    key_scale(models["library"], [(rerouted - 2, 1), (rerouted + 5, 1.4), (rerouted + 22, 1.15)])
    pulse(cable_route("library", "closet"), rerouted + 14, rerouted + 50, CORAL, **REROUTED)
    views = [
        (first - 6, (2.9, -5.4, 4.5), (2.7, 2.4, 4.35), 37),
        (rerouted + 34, (0.95, -4.2, 4.5), (0.8, 2.5, 4.32), 37),
        (last + 40, (0.85, -4.0, 4.5), (0.7, 2.5, 4.32), 37),
    ]
    camera(first, last, views, fstop=1.8)


def big_model_section():
    section = group()
    for i in range(3):
        location = (0, 0, (i - 1) * 0.31)
        model_layer((3.3, 1.9, 0.22), location, BLUE, section, "big model", 0.42, 0.11, 0.022, 1.7)
    return section


def split(first, last):
    house_scene()
    too_big, splits = frame("too big for any"), frame("Then the mesh splits")
    landed = frame("few layers to each", end=True)
    destinations = ("closet", "gaming", "clinic", "library", "code")
    sections = [big_model_section() for _ in destinations]
    for i, (section, room) in enumerate(zip(sections, destinations)):
        stacked = Vector((0, -3.6, 1.55 + i * 0.93))
        home = machine_positions[room] + Vector((0, -0.12, 0.42))
        above = Vector((home.x * 0.9, -3.4, home.z + 0.5))
        leaves = splits + 8 + i * 5
        arrives = min(landed + 6, leaves + 34)
        light = point_light((0, -1.7, 0), 70, BLUE, 0.8, section, shadow=False).data
        with interpolation("LINEAR"):
            for f in range(first - 1, last + 2):
                lowered = smootherstep((f - first + 6) / (too_big - first + 4))
                apart = smoothstep((f - splits + 6) / 16)
                moved = smootherstep((f - leaves) / (arrives - leaves))
                rise = 9.5 * (1 - lowered) + 0.05 * math.sin(f * 0.06) + (i - 2) * 0.32 * apart
                start = stacked + Vector((0, 0, rise))
                section.location = (
                    start * (1 - moved) ** 2 + above * 2 * moved * (1 - moved) + home * moved * moved
                )
                section.scale = (1 - 0.73 * moved,) * 3
                section.rotation_euler = (
                    0.05 * math.sin(f * 0.03) * (1 - moved),
                    0,
                    0.16 * math.sin(f * 0.022 + 0.4) * (1 - moved),
                )
                key_pose(section, f, "location", "scale", "rotation_euler")
        key(light, "energy", [(leaves, 70), (arrives, 8), (arrives + 2, 60), (arrives + 20, 10)])
        fade_model(room, [(leaves - 8, 1), (leaves + 6, 0)])

    settled = frame("The heavy part") - 18
    for i in range(3):
        pulse(cable_route(*TOUR), settled + i * 26, settled + i * 26 + 62, **TOKEN)
    concurrent = frame("multiple users") - 6
    colors = (CYAN, AMBER, GREEN, CORAL)
    for i in range(6):
        start = concurrent + i * 18
        pulse(cable_route(*TOUR), start, start + 62, colors[i % len(colors)], **TOKEN)
    views = [
        (first, (2.2, -15.5, 1.4), (0, 0, 3.5), 32),
        (too_big + 10, (1.2, -17.5, 1.6), (0, 0, 3.75), 32),
        (splits + 4, (0.6, -17.8, 1.9), (0, 0, 3.7), 32),
        (landed + 4, (0, -14.6, 3.1), (0, 2, 3.15), 36),
        (last + 16, (-0.3, -12.4, 3.1), (0, 2, 3.1), 36),
    ]
    camera(first, last, views, fstop=2.2)


def typing(first, last):
    house_scene()
    x, target = COLUMN_X[0] + 0.15, LAPTOP + Vector((0.095, 0, -0.002))
    views = [(first, (x, 1.93, 0.96), target, 40), (last + 10, (x, 2.0, 0.95), target, 40)]
    camera(first, last, views, fstop=4, drift=0.002, ease=linear)


def home(first, last):
    house_scene(label_height=0.3)
    background_traffic(first, last, 8, 13, (WHITE, CYAN), 0.045)
    left, right = COLUMN_X[0], COLUMN_X[2]
    views = [
        (first - 6, (left + 0.1, -4.0, 1.5), (left + 0.25, 2.6, 1.3), 34),
        (last + 14, (right - 0.35, -3.5, 1.5), (right + 0.05, 2.6, 1.3), 34),
    ]
    camera(first, last, views, fstop=2.2)
