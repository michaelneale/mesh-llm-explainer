import math

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from animation import interpolation
from easing import clamp, smoothstep
from materials import NodeGraph, forget_materials, opaque
from timing import FPS, TOTAL_FRAMES

WIDTH, HEIGHT = 1920, 1080
CAMERA_SMOOTHING = 9

_label_anchors = {}


def new_scene(backdrop, ambient, exposure, bloom=0.3, sky=(0.012, 0.018, 0.032)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    forget_materials()
    _label_anchors.clear()
    scene = bpy.context.scene
    _configure_renderer(scene, exposure)
    _light_with_backdrop(scene, backdrop, ambient, sky)
    _add_bloom(scene, bloom)
    return scene


def _configure_renderer(scene, exposure):
    render, eevee = scene.render, scene.eevee
    render.engine = "BLENDER_EEVEE"
    render.resolution_x = WIDTH
    render.resolution_y = HEIGHT
    render.fps = FPS
    render.use_motion_blur = True
    render.motion_blur_shutter = 0.45
    render.image_settings.file_format = "JPEG"
    render.image_settings.quality = 96
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = exposure
    eevee.taa_render_samples = 8
    eevee.use_raytracing = True
    eevee.ray_tracing_options.resolution_scale = "2"
    eevee.use_shadows = True
    eevee.shadow_ray_count = 4
    eevee.shadow_resolution_scale = 0.5
    eevee.shadow_pool_size = "1024"
    eevee.shadow_step_count = 6
    eevee.use_fast_gi = True
    eevee.fast_gi_distance = 4


def use_draft_quality(scene):
    scene.render.resolution_percentage = 33
    scene.render.use_motion_blur = False
    scene.eevee.taa_render_samples = 1
    scene.eevee.shadow_ray_count = 1
    scene.eevee.use_raytracing = False
    scene.eevee.use_fast_gi = False


def _light_with_backdrop(scene, backdrop, ambient, sky):
    scene.world = bpy.data.worlds.new("world")
    graph = NodeGraph(scene.world)
    nodes = graph.tree.nodes
    graph.set(nodes["Background"], {0: opaque(sky), 1: 1})
    folder = bpy.utils.system_resource("DATAFILES", path="studiolights/world")
    texture = graph.add("TexEnvironment", image=bpy.data.images.load(f"{folder}/{backdrop}.exr"))
    lighting = graph.add("Background", {0: texture.outputs[0], 1: ambient})
    seen_by_camera = graph.add("LightPath").outputs["Is Camera Ray"]
    mixed = graph.add(
        "MixShader",
        {0: seen_by_camera, 1: lighting.outputs[0], 2: nodes["Background"].outputs[0]},
    )
    graph.set(nodes["World Output"], {0: mixed.outputs[0]})


def _add_bloom(scene, strength):
    tree = bpy.data.node_groups.new("bloom", "CompositorNodeTree")
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    picture = tree.nodes.new("CompositorNodeRLayers")
    glare = tree.nodes.new("CompositorNodeGlare")
    output = tree.nodes.new("NodeGroupOutput")
    settings = {
        "Type": "Bloom",
        "Quality": "Medium",
        "Threshold": 1.2,
        "Strength": strength,
        "Size": 0.55,
        "Clamp": True,
        "Maximum": 12,
    }
    for name, value in settings.items():
        glare.inputs[name].default_value = value
    tree.links.new(picture.outputs[0], glare.inputs[0])
    tree.links.new(glare.outputs[0], output.inputs[0])
    scene.compositing_node_group = tree
    scene.render.use_compositing = True
    scene.render.compositor_device = "GPU"


def anchor_label(name, position):
    _label_anchors[name] = position


def label_tracks(first, last):
    scene = bpy.context.scene
    tracks = {name: [] for name in _label_anchors}
    for f in range(first, last + 1):
        scene.frame_set(f)
        for name, position in _label_anchors.items():
            view = world_to_camera_view(scene, scene.camera, Vector(position))
            tracks[name].append((round(view.x, 5), round(1 - view.y, 5), round(view.z, 3)))
    return tracks


def _blend_views(a, b, t):
    (_, position_a, target_a, lens_a), (_, position_b, target_b, lens_b) = a, b
    offset_a, offset_b = position_a - target_a, position_b - target_b
    width_a, width_b = offset_a.length / lens_a, offset_b.length / lens_b
    lens = lens_a + (lens_b - lens_a) * t
    width = width_a * (width_b / width_a) ** t
    zooming = abs(math.log(width_b / width_a)) >= 0.1
    slide = (width - width_a) / (width_b - width_a) if zooming else t
    target = target_a.lerp(target_b, slide)
    direction = offset_a.normalized().lerp(offset_b.normalized(), t).normalized()
    return (*(target + direction * width * lens), *target, lens)


def _smooth_over_time(rows, padding):
    offsets = np.arange(-padding, padding + 1)
    weights = np.exp(-0.5 * (offsets / CAMERA_SMOOTHING) ** 2)
    weights /= weights.sum()
    return np.stack([np.convolve(column, weights, "valid") for column in np.array(rows).T], 1)


def _handheld_drift(f):
    def wave(phase):
        return (
            math.sin(f * 0.031 + phase) * 0.6
            + math.sin(f * 0.073 + phase * 2.1) * 0.3
            + math.sin(f * 0.017 + phase * 0.7) * 0.8
        )

    return Vector((wave(0), wave(2), wave(4)))


def camera(first, last, views, fstop=2.0, drift=0.004, ease=smoothstep):
    views = [(f, Vector(position), Vector(target), lens) for f, position, target, lens in views]
    padding = int(CAMERA_SMOOTHING * 3.5)
    rows = []
    for f in range(first - 1 - padding, last + 2 + padding):
        i = 0
        while i < len(views) - 2 and f >= views[i + 1][0]:
            i += 1
        start, end = views[i][0], views[i + 1][0]
        rows.append(_blend_views(views[i], views[i + 1], ease(clamp((f - start) / max(1, end - start)))))

    lens = bpy.data.cameras.new("camera")
    lens.dof.use_dof = True
    lens.dof.aperture_fstop = fstop
    lens.sensor_width = 36
    lens.clip_start = 0.02
    lens.clip_end = 500
    rig = bpy.data.objects.new("camera", lens)
    rig.rotation_mode = "QUATERNION"
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.scene.camera = rig

    previous = None
    with interpolation("LINEAR"):
        for f, row in enumerate(_smooth_over_time(rows, padding), first - 1):
            position, target = Vector(row[:3]), Vector(row[3:6])
            distance = (position - target).length
            position += _handheld_drift(f) * drift * distance
            rotation = (target - position).to_track_quat("-Z", "Y")
            if previous and previous.dot(rotation) < 0:
                rotation.negate()
            previous = rotation.copy()
            rig.location = position
            rig.rotation_quaternion = rotation
            lens.lens = row[6]
            lens.dof.focus_distance = distance
            rig.keyframe_insert("location", frame=f)
            rig.keyframe_insert("rotation_quaternion", frame=f)
            lens.keyframe_insert("lens", frame=f)
            lens.dof.keyframe_insert("focus_distance", frame=f)
    return rig
