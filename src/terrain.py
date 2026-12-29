import math
import random

from mathutils import Vector, geometry, noise

from easing import smoothstep
from materials import fade_with_distance, glow, surface
from objects import box, mesh, place, sphere, tube

SPAIN = [
    (-9.27, 42.9), (-8.9, 43.3), (-8.2, 43.4), (-7.9, 43.77), (-7.0, 43.57), (-5.85, 43.66),
    (-4.5, 43.4), (-3.8, 43.49), (-3.0, 43.4), (-1.79, 43.38), (-1.4, 43.05), (-0.7, 42.9),
    (0, 42.7), (0.7, 42.84), (1.45, 42.6), (1.75, 42.5), (2.5, 42.35), (3.17, 42.43),
    (3.3, 42.3), (3.2, 41.9), (2.2, 41.35), (1.2, 41.08), (0.75, 40.75), (0, 40.0),
    (-0.33, 39.45), (-0.2, 39.0), (0.23, 38.73), (-0.45, 38.3), (-0.7, 37.65), (-1.6, 37.4),
    (-2.1, 36.75), (-2.9, 36.75), (-4.4, 36.7), (-5.35, 36.13), (-5.65, 36.02), (-6.25, 36.5),
    (-6.4, 36.85), (-7.4, 37.18), (-7.5, 37.6), (-7.0, 38.1), (-7.25, 38.5), (-7.0, 39.05),
    (-7.5, 39.6), (-6.95, 39.7), (-6.85, 40.3), (-6.8, 40.95), (-6.3, 41.55), (-6.6, 41.95),
    (-8.1, 41.85), (-8.75, 41.95), (-8.85, 42.2),
]
PORTUGAL = [
    (-8.75, 41.95), (-8.1, 41.85), (-6.6, 41.95), (-6.3, 41.55), (-6.8, 40.95), (-6.85, 40.3),
    (-6.95, 39.7), (-7.5, 39.6), (-7.0, 39.05), (-7.25, 38.5), (-7.0, 38.1), (-7.5, 37.6),
    (-7.4, 37.18), (-7.9, 36.97), (-8.95, 37.02), (-8.8, 37.9), (-8.75, 38.45), (-9.2, 38.42),
    (-9.45, 38.75), (-9.35, 39.35), (-8.9, 40.2), (-8.65, 41.1),
]
FRANCE = [
    (-1.79, 43.38), (-1.4, 43.05), (-0.7, 42.9), (0, 42.7), (0.7, 42.84), (1.45, 42.6),
    (1.75, 42.5), (2.5, 42.35), (3.17, 42.43), (3.0, 43.1), (4.0, 43.55), (5.2, 43.35),
    (7, 43.2), (9, 44.2), (16, 44.5), (30, 44), (30, 66), (-2, 66), (-1.2, 46), (-1.25, 44.6),
]
AFRICA = [
    (-5.9, 35.8), (-5.3, 35.9), (-4.8, 35.4), (-3.6, 35.2), (-2.9, 35.35), (-1.9, 35.1),
    (-0.6, 35.75), (1, 36.4), (3, 36.85), (9, 37), (30, 37), (30, 20), (-14, 20),
    (-9.8, 31.5), (-6.8, 34),
]
BALEARICS = [
    (2.9, 39.6, 0.36, 0.22),
    (4.1, 39.95, 0.2, 0.1),
    (1.4, 38.98, 0.16, 0.12),
]


def project(longitude, latitude):
    return (longitude + 3.6) * math.cos(math.radians(40)) * 1.3, (latitude - 40) * 1.3


def _rough_coast(outline):
    corners = [Vector(project(*point)) for point in outline]
    coast = []
    for a, b in zip(corners, corners[1:] + corners[:1]):
        steps = max(1, int((b - a).length / 0.12))
        across = Vector((-(b - a).y, (b - a).x)).normalized()
        same_side_for_neighbors = 1 if (a.x, a.y) < (b.x, b.y) else -1
        for i in range(steps):
            t = i / steps
            point = a.lerp(b, t)
            wobble = 0.15 * math.sin(math.pi * t) * noise.noise(Vector((point.x * 4, point.y * 4, 3)))
            coast.append(point + across * same_side_for_neighbors * wobble)
    return coast


def _contains(coast, x, y):
    inside = False
    for a, b in zip(coast, coast[-1:] + coast[:-1]):
        if (a.y > y) != (b.y > y) and x < (b.x - a.x) * (y - a.y) / (b.y - a.y) + a.x:
            inside = not inside
    return inside


def _scatter_inside(coast, spacing):
    rng = random.Random(4)
    points = []
    x, right = min(p.x for p in coast), max(p.x for p in coast)
    bottom, top = min(p.y for p in coast), max(p.y for p in coast)
    while x < right:
        y = bottom
        while y < top:
            point = Vector((x + rng.uniform(-0.2, 0.2) * spacing, y + rng.uniform(-0.2, 0.2) * spacing))
            if _contains(coast, *point) and min((point - c).length for c in coast) > spacing * 0.6:
                points.append(point)
            y += spacing
        x += spacing
    return points


def _mountain_height(coast, x, y):
    point = Vector((x, y))
    inland = smoothstep(min((point - c).length for c in coast) / 0.7)
    hills = max(0, 0.35 + noise.fractal(Vector((x * 0.9, y * 0.9, 7)), 1.0, 2.0, 6) * 0.55) * 0.42
    pyrenees = math.exp(-(((y - 3.55) / 0.35) ** 2)) * (1 if x > 1.2 else 0.55) * 0.45
    sierra_nevada = math.exp(-((x - 0.3) ** 2 / 0.5 + (y + 3.7) ** 2 / 0.06)) * 0.4
    return inland * (hills + pyrenees + sierra_nevada)


def _build_land(outline, height, material, mountains=False):
    coast = _rough_coast(outline)
    points = coast + _scatter_inside(coast, 0.085 if mountains else 0.6)
    edges = [(i, (i + 1) % len(coast)) for i in range(len(coast))]
    flat, _, triangles, *_ = geometry.delaunay_2d_cdt(points, edges, [], 1, 1e-5)
    top = [(p.x, p.y, height + (_mountain_height(coast, *p) if mountains else 0)) for p in flat]
    rim = [(p.x, p.y, height) for p in coast]
    base = [(p.x, p.y, -0.02) for p in coast]
    n, m = len(top), len(coast)
    walls = [(n + m + i, n + m + (i + 1) % m, n + (i + 1) % m, n + i) for i in range(m)]
    land = mesh("land", top + rim + base, [tuple(t) for t in triangles] + walls, material)
    if mountains:
        for face in land.polygons[: len(triangles)]:
            face.use_smooth = True
    place(land)
    return coast


def build_map(reveal):
    sea = surface(
        "sea", (0.006, 0.016, 0.03), 0.16, coat=0.4, roughness_noise=0.07, noise_scale=2.5, bump=0.12
    )
    box((90, 90, 0.1), (0, 0, -0.08), fade_with_distance(sea, 13, 30, reveal=reveal), 0)
    spain = surface(
        "spain", (0.44, 0.39, 0.33), 0.75, bump=0.35, noise_scale=16, variation=0.35, variation_scale=2.2
    )
    neighbors = surface("neighbors", (0.05, 0.055, 0.065), 0.85, variation=0.2)
    fade_with_distance(neighbors, 11, 20, reveal=reveal)
    spanish_coast = _build_land(SPAIN, 0.16, spain, mountains=True)
    border = [(p.x, p.y, 0.172) for p in spanish_coast]
    tube(border, 0.014, glow("border", (1, 0.55, 0.18), 2.4), closed=True)
    for outline in (PORTUGAL, FRANCE, AFRICA):
        _build_land(outline, 0.09, neighbors)
    for longitude, latitude, width, depth in BALEARICS:
        sphere(1, (*project(longitude, latitude), 0), spain, scale=(width, depth, 0.14))
    return lambda x, y: 0.16 + _mountain_height(spanish_coast, x, y)
