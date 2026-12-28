import itertools
import math

import bmesh
import bpy
from mathutils import Vector

from materials import glow, hologram

UPRIGHT = (math.pi / 2, 0, 0)
FONT = "/System/Library/Fonts/Avenir Next.ttc"
BOX_FACES = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def place(data, location=(0, 0, 0), rotation=(0, 0, 0), parent=None):
    name = data.name if data else "group"
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    obj.rotation_euler = rotation
    obj.parent = parent
    bpy.context.scene.collection.objects.link(obj)
    return obj


def group(location=(0, 0, 0), parent=None, rotation=(0, 0, 0), scale=1):
    obj = place(None, location, rotation, parent)
    obj.scale = (scale,) * 3
    return obj


def mesh(name, vertices, faces, material, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.materials.append(material)
    for face in data.polygons:
        face.use_smooth = smooth
    return data


def box_corners(low, high):
    (x0, y0, z0), (x1, y1, z1) = low, high
    return [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]


def boxes_mesh(name, bounds, material):
    vertices, faces = [], []
    for low, high in bounds:
        faces += [tuple(len(vertices) + corner for corner in face) for face in BOX_FACES]
        vertices += box_corners(low, high)
    return mesh(name, vertices, faces, material)


def round_edges(obj, width, segments=2):
    bevel = obj.modifiers.new("bevel", "BEVEL")
    bevel.width = width
    bevel.segments = segments
    bevel.limit_method = "ANGLE"


def box(size, location, material, bevel=0.008, parent=None, rotation=(0, 0, 0), segments=2):
    half = [side / 2 for side in size]
    data = mesh("box", box_corners([-h for h in half], half), BOX_FACES, material, smooth=bool(bevel))
    obj = place(data, location, rotation, parent)
    if bevel:
        round_edges(obj, min(bevel, min(size) * 0.45), segments)
        obj.modifiers.new("weighted normals", "WEIGHTED_NORMAL")
    return obj


def cylinder(
    radius,
    height,
    location,
    material,
    parent=None,
    rotation=(0, 0, 0),
    top_radius=None,
    segments=32,
    bevel=0,
):
    shape = bmesh.new()
    bmesh.ops.create_cone(
        shape,
        cap_ends=True,
        segments=segments,
        radius1=radius,
        radius2=radius if top_radius is None else top_radius,
        depth=height,
    )
    data = bpy.data.meshes.new("cylinder")
    shape.to_mesh(data)
    shape.free()
    data.materials.append(material)
    for face in data.polygons:
        face.use_smooth = len(face.vertices) == 4
    obj = place(data, location, rotation, parent)
    if bevel:
        round_edges(obj, bevel)
    return obj


def sphere(radius, location, material, parent=None, segments=24, scale=(1, 1, 1)):
    shape = bmesh.new()
    bmesh.ops.create_uvsphere(shape, u_segments=segments, v_segments=segments // 2, radius=radius)
    data = bpy.data.meshes.new("sphere")
    shape.to_mesh(data)
    shape.free()
    data.materials.append(material)
    for face in data.polygons:
        face.use_smooth = True
    obj = place(data, location, parent=parent)
    obj.scale = scale
    return obj


def panel(width, height, location, material, parent=None):
    x, y = width / 2, height / 2
    data = mesh("panel", [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], [(0, 1, 2, 3)], material)
    uv = data.uv_layers.new()
    for i, corner in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = corner
    return place(data, location, UPRIGHT, parent)


def tube(points, radius, material, parent=None, closed=False, resolution=3):
    data = bpy.data.curves.new("tube", "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = resolution
    data.materials.append(material)
    spline = data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    spline.use_cyclic_u = closed
    for knot, point in zip(spline.points, points):
        knot.co = (*point, 1)
    return place(data, parent=parent)


def ring(radius, thickness, material, parent=None, location=(0, 0, 0), rotation=(0, 0, 0), segments=40):
    angles = [i * 2 * math.pi / segments for i in range(segments)]
    points = [(radius * math.cos(a), radius * math.sin(a), 0) for a in angles]
    obj = tube(points, thickness, material, parent, closed=True, resolution=2)
    obj.location = location
    obj.rotation_euler = rotation
    return obj


def rounded_path(points, radius=0.14, steps=7):
    points = [Vector(p) for p in points]
    path = [points[0]]
    for before, corner, after in zip(points, points[1:], points[2:]):
        cut = min(radius, (before - corner).length * 0.48, (after - corner).length * 0.48)
        start = corner + (before - corner).normalized() * cut
        end = corner + (after - corner).normalized() * cut
        for i in range(steps + 1):
            t = i / steps
            path.append(start * (1 - t) ** 2 + corner * 2 * t * (1 - t) + end * t * t)
    return path + [points[-1]]


def text(content, size, location, material, parent=None):
    data = bpy.data.curves.new("text", "FONT")
    data.body = content
    data.size = size
    data.extrude = 0.004
    data.align_x = "CENTER"
    data.align_y = "CENTER"
    data.font = bpy.data.fonts.load(FONT, check_existing=True)
    data.materials.append(material)
    return place(data, location, UPRIGHT, parent)


def signed_power(value, exponent):
    return math.copysign(abs(value) ** exponent, value)


def wrapped_surface(shape, columns, rows, material, parent=None, location=(0, 0, 0), rotation=(0, 0, 0)):
    vertices = [shape(i / columns, j / (rows - 1)) for j in range(rows) for i in range(columns)]
    faces = [
        (j * columns + i, j * columns + k, (j + 1) * columns + k, (j + 1) * columns + i)
        for j in range(rows - 1)
        for i in range(columns)
        for k in [(i + 1) % columns]
    ]
    faces.append(tuple(reversed(range(columns))))
    faces.append(tuple(range((rows - 1) * columns, rows * columns)))
    return place(mesh("surface", vertices, faces, material, smooth=True), location, rotation, parent)


def cushion(
    size,
    location,
    material,
    parent=None,
    rotation=(0, 0, 0),
    outline=0.32,
    edge=0.34,
    crown=0,
    columns=48,
    rows=22,
):
    x, y, z = [side / 2 for side in size]

    def shape(u, v):
        around, up = u * 2 * math.pi, (v - 0.5) * math.pi * 0.9999
        width = signed_power(math.cos(up), edge)
        px = x * width * signed_power(math.cos(around), outline)
        py = y * width * signed_power(math.sin(around), outline)
        pz = z * signed_power(math.sin(up), edge)
        dome = crown * (1 - (px / x) ** 2) * (1 - (py / y) ** 2) if pz > 0 else 0
        return px, py, pz + dome

    return wrapped_surface(shape, columns, rows, material, parent, location, rotation)


def area_light(location, rotation, size, energy, color=(1, 1, 1), parent=None, height=None):
    light = bpy.data.lights.new("area light", "AREA")
    light.energy = energy
    light.color = color
    light.size = size
    if height:
        light.shape = "RECTANGLE"
        light.size_y = height
    return place(light, location, rotation, parent)


def point_light(location, energy, color=(1, 1, 1), radius=0.05, parent=None, shadow=True):
    light = bpy.data.lights.new("point light", "POINT")
    light.energy = energy
    light.color = color
    light.shadow_soft_size = radius
    light.use_shadow = shadow
    light.specular_factor = 1 if shadow else 0
    return place(light, location, parent=parent)


def spot_light(location, energy, color, angle, radius, blend=0.6, rotation=(0, 0, 0), parent=None):
    light = bpy.data.lights.new("spot light", "SPOT")
    light.energy = energy
    light.color = color
    light.spot_size = math.radians(angle)
    light.spot_blend = blend
    light.shadow_soft_size = radius
    return place(light, location, rotation, parent)


def light_in(obj):
    return next(child for child in obj.children if child.type == "LIGHT")


def model_layer(
    size,
    location,
    color,
    parent,
    name,
    strength=1.0,
    cell=0.05,
    rim=0.005,
    rim_glow=2.6,
    shimmer=True,
):
    x, y, z = [side / 2 for side in size]
    layer = box(size, location, hologram(f"{name} {color}", color, strength, cell, shimmer), 0, parent)
    edges = [
        edge
        for a, b in itertools.product((-1, 1), repeat=2)
        for edge in (
            ((-x, a * y, b * z), (x, a * y, b * z)),
            ((a * x, -y, b * z), (a * x, y, b * z)),
            ((a * x, b * y, -z), (a * x, b * y, z)),
        )
    ]
    bounds = [([c - rim / 2 for c in low], [c + rim / 2 for c in high]) for low, high in edges]
    place(boxes_mesh("rim", bounds, glow(f"{name} rim {color}", color, rim_glow)), parent=layer)
    return layer


def model_stack(
    color, location, parent=None, name="model", layers=5, width=0.46, depth=0.32, strength=1.0, light=6
):
    stack = group(location, parent)
    thickness, gap = 0.035, 0.045
    for i in range(layers):
        height = (i - (layers - 1) / 2) * (thickness + gap)
        size = (width, depth, thickness)
        model_layer(size, (0, 0, height), color, stack, name, strength, width / 11, 0.007)
    point_light((0, 0, 0), light, color, 0.2, stack, shadow=False)
    return stack
