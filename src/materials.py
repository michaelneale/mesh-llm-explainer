import functools

import bpy

BLUE = (0.07, 0.32, 1.0)
CYAN = (0.10, 0.62, 1.0)
WHITE = (1.0, 0.93, 0.82)
AMBER = (1.0, 0.42, 0.06)
GREEN = (0.18, 1.0, 0.32)
CORAL = (1.0, 0.13, 0.09)
VIOLET = (0.48, 0.20, 1.0)
RED = (1.0, 0.05, 0.03)

HOLOGRAM_REST_PATTERN = 362 * 0.731

_materials = {}


def forget_materials():
    _materials.clear()


def one_per_name(build):
    @functools.wraps(build)
    def lookup(name, *args, **kwargs):
        if name not in _materials:
            _materials[name] = build(name, *args, **kwargs)
        return _materials[name]

    return lookup


class NodeGraph:
    def __init__(self, material, empty=False):
        material.use_nodes = True
        self.tree = material.node_tree
        if empty:
            self.tree.nodes.clear()

    @property
    def surface(self):
        return self.tree.nodes["Principled BSDF"]

    def add(self, kind, inputs=None, **settings):
        node = self.tree.nodes.new("ShaderNode" + kind)
        for name, value in settings.items():
            setattr(node, name, value)
        self.set(node, inputs or {})
        return node

    def set(self, node, inputs):
        for name, value in inputs.items():
            if isinstance(value, bpy.types.NodeSocket):
                self.tree.links.new(value, node.inputs[name])
            else:
                node.inputs[name].default_value = value

    def math(self, operation, *operands, **settings):
        node = self.add("Math", dict(enumerate(operands)), operation=operation, **settings)
        return node.outputs[0]

    def object_position(self):
        return self.add("TexCoord").outputs["Object"]

    def mix_colors(self, factor, a, b, **settings):
        return self.add("Mix", {0: factor, 6: a, 7: b}, data_type="RGBA", **settings).outputs[2]

    def bump(self, height, strength, distance, **settings):
        inputs = {"Height": height, "Strength": strength, "Distance": distance}
        return self.add("Bump", inputs, **settings).outputs[0]


def opaque(color):
    return (*color, 1)


def scaled(color, factor):
    return tuple(min(1, c * factor) for c in color)


@one_per_name
def surface(
    name,
    color,
    roughness=0.5,
    metallic=0,
    coat=0,
    sheen=0,
    emission=None,
    emission_strength=0,
    roughness_noise=0,
    bump=0,
    noise_scale=20,
    variation=0,
    variation_scale=6,
):
    material = bpy.data.materials.new(name)
    graph = NodeGraph(material)
    graph.set(
        graph.surface,
        {
            "Base Color": opaque(color),
            "Roughness": roughness,
            "Metallic": metallic,
            "Coat Weight": coat,
            "Coat Roughness": 0.08,
            "Sheen Weight": sheen,
        },
    )
    if emission:
        graph.set(
            graph.surface,
            {"Emission Color": opaque(emission), "Emission Strength": emission_strength},
        )
    if not (roughness_noise or bump or variation):
        return material

    position = graph.object_position()
    noise = graph.add("TexNoise", {"Vector": position, "Scale": noise_scale, "Detail": 6}).outputs[0]
    if roughness_noise:
        uneven = graph.add(
            "MapRange",
            {
                "Value": noise,
                "From Min": 0.3,
                "From Max": 0.7,
                "To Min": max(0.02, roughness - roughness_noise),
                "To Max": min(1, roughness + roughness_noise),
            },
        )
        graph.set(graph.surface, {"Roughness": uneven.outputs[0]})
    if bump:
        graph.set(graph.surface, {"Normal": graph.bump(noise, bump, 0.01)})
    if variation:
        patches = graph.add("TexNoise", {"Vector": position, "Scale": variation_scale, "Detail": 5})
        darker, lighter = scaled(color, 1 - variation), scaled(color, 1 + variation)
        mixed = graph.mix_colors(patches.outputs[0], opaque(darker), opaque(lighter))
        graph.set(graph.surface, {"Base Color": mixed})
    return material


@one_per_name
def wood(name, light, dark):
    material = surface(name, light, 0.42, coat=0.15)
    graph = NodeGraph(material)
    stretched = graph.add("Mapping", {0: graph.object_position(), "Scale": (1.2, 14, 14)})
    grain = graph.add(
        "TexNoise", {"Vector": stretched.outputs[0], "Scale": 2.2, "Detail": 8, "Distortion": 1.2}
    ).outputs[0]
    ramp = graph.add("ValToRGB", {0: grain})
    for stop, position, color in zip(ramp.color_ramp.elements, (0.32, 0.66), (dark, light)):
        stop.position = position
        stop.color = opaque(color)
    graph.set(
        graph.surface, {"Base Color": ramp.outputs[0], "Normal": graph.bump(grain, 0.12, 0.004)}
    )
    return material


@one_per_name
def tiled(
    name,
    color_a,
    color_b,
    length,
    height,
    roughness,
    gap=0.004,
    gap_color=(0.02, 0.015, 0.01),
    coat=0.1,
    axes="XY",
    bump=0.3,
):
    material = surface(name, color_a, roughness, coat=coat)
    graph = NodeGraph(material)
    position = graph.object_position()
    axis = graph.add("SeparateXYZ", {0: position}).outputs
    plane = graph.add("CombineXYZ", {"X": axis[axes[0]], "Y": axis[axes[1]]})
    pattern = graph.add(
        "TexBrick",
        {
            "Vector": plane.outputs[0],
            "Color1": opaque(color_a),
            "Color2": opaque(color_b),
            "Mortar": opaque(gap_color),
            "Scale": 1,
            "Brick Width": length,
            "Row Height": height,
            "Mortar Size": gap,
        },
    )
    dirt = graph.add("TexNoise", {"Vector": position, "Scale": 5, "Detail": 7}).outputs[0]
    dirty = graph.mix_colors(0.65, pattern.outputs["Color"], dirt, blend_type="MULTIPLY")
    graph.set(
        graph.surface,
        {
            "Base Color": graph.add("Gamma", {0: dirty, 1: 0.8}).outputs[0],
            "Normal": graph.bump(pattern.outputs["Fac"], bump, 0.01, invert=True),
        },
    )
    return material


@one_per_name
def fabric(name, color, thread_density=420):
    material = surface(name, color, 0.88, sheen=0.35, variation=0.16, variation_scale=22)
    graph = NodeGraph(material)
    threads = graph.add("TexVoronoi", {"Vector": graph.object_position(), "Scale": thread_density})
    graph.set(graph.surface, {"Normal": graph.bump(threads.outputs["Distance"], 0.22, 0.002)})
    return material


@one_per_name
def perforated_metal(name, pitch):
    color, roughness, metallic, hole_radius = (0.13, 0.135, 0.15), 0.42, 0.7, 0.33
    row_height = 0.866
    material = surface(name, color, roughness, metallic)
    graph = NodeGraph(material)
    math = graph.math
    axis = graph.add("SeparateXYZ", {0: graph.object_position()}).outputs

    rows = math("DIVIDE", axis["Z"], pitch * row_height)
    odd_row = math("FLOORED_MODULO", math("FLOOR", rows), 2.0)
    columns = math("ADD", math("DIVIDE", axis["X"], pitch), math("MULTIPLY", odd_row, 0.5))
    dx = math("SUBTRACT", math("FRACT", columns), 0.5)
    dz = math("MULTIPLY", math("SUBTRACT", math("FRACT", rows), 0.5), row_height)
    distance = math("SQRT", math("ADD", math("MULTIPLY", dx, dx), math("MULTIPLY", dz, dz)))
    hole = math("LESS_THAN", distance, hole_radius)

    graph.set(
        graph.surface,
        {
            "Base Color": graph.mix_colors(hole, opaque(color), (0.002, 0.002, 0.002, 1)),
            "Roughness": graph.add("Mix", {0: hole, 2: roughness, 3: 1}).outputs[0],
            "Metallic": math("SUBTRACT", metallic, math("MULTIPLY", hole, metallic)),
        },
    )
    return material


@one_per_name
def glow(name, color, strength):
    material = bpy.data.materials.new(name)
    graph = NodeGraph(material, empty=True)
    emission = graph.add("Emission", {0: opaque(color), 1: strength})
    graph.add("OutputMaterial", {0: emission.outputs[0]})
    return material


def glow_node(material):
    return material.node_tree.nodes["Emission"]


@one_per_name
def hologram(name, color, strength, cell, shimmer=True):
    material = bpy.data.materials.new(name)
    material.surface_render_method = "DITHERED"
    graph = NodeGraph(material, empty=True)
    math = graph.math

    offset = graph.add("VectorMath", {0: graph.object_position(), 1: (cell * 0.37,) * 3}, operation="ADD")
    snapped = graph.add("VectorMath", {0: offset.outputs[0], 1: (cell,) * 3}, operation="SNAP")
    pattern = graph.add("Value").outputs[0]
    if shimmer:
        pattern.driver_add("default_value").driver.expression = "floor(frame/7)*0.731"
    else:
        pattern.default_value = HOLOGRAM_REST_PATTERN
    random = graph.add(
        "TexWhiteNoise", {"Vector": snapped.outputs[0], "W": pattern}, noise_dimensions="4D"
    )
    sparkle = math("POWER", random.outputs[0], 5)

    facing = graph.add("LayerWeight", {0: 0.35}).outputs["Facing"]
    edge_light = math("MULTIPLY_ADD", facing, 1.5, 0.28)
    gain = graph.add("Value", name="gain").outputs[0]
    gain.default_value = strength
    brightness = math("MULTIPLY", math("MULTIPLY_ADD", sparkle, 3.2, edge_light), gain)

    emission = graph.add("Emission", {0: opaque(color), 1: brightness})
    reflection = graph.add("BsdfGlossy", {"Roughness": 0.12})
    lit = graph.add("AddShader", {0: emission.outputs[0], 1: reflection.outputs[0]})
    opacity = math("MULTIPLY_ADD", math("ADD", facing, sparkle), 0.5, 0.10, use_clamp=True)
    clear = graph.add("BsdfTransparent")
    mixed = graph.add("MixShader", {0: opacity, 1: clear.outputs[0], 2: lit.outputs[0]})
    graph.add("OutputMaterial", {0: mixed.outputs[0]})
    return material


def hologram_gain(material):
    return material.node_tree.nodes["gain"].outputs[0]


@one_per_name
def glass(name):
    material = bpy.data.materials.new(name)
    material.surface_render_method = "BLENDED"
    graph = NodeGraph(material, empty=True)
    tint = [1 - (1 - c) * 0.35 for c in (0.6, 0.7, 0.75)]
    clear = graph.add("BsdfTransparent", {0: opaque(tint)})
    reflection = graph.add("BsdfGlossy", {"Roughness": 0.04})
    fresnel = graph.add("Fresnel", {0: 1.5})
    mixed = graph.add(
        "MixShader", {0: fresnel.outputs[0], 1: clear.outputs[0], 2: reflection.outputs[0]}
    )
    graph.add("OutputMaterial", {0: mixed.outputs[0]})
    return material


@one_per_name
def picture(name, path, brightness, sequence_frames=0, scroll_speed=0):
    material = surface(name, (0.01, 0.01, 0.01), 0.18, coat=0.3)
    graph = NodeGraph(material)
    texture = graph.add("TexImage", image=bpy.data.images.load(str(path)), extension="REPEAT")
    if sequence_frames:
        texture.image.source = "SEQUENCE"
        texture.image_user.frame_duration = sequence_frames
        texture.image_user.frame_start = 1
        texture.image_user.frame_offset = 0
        texture.image_user.use_auto_refresh = True
    if scroll_speed:
        uv = graph.add("TexCoord").outputs["UV"]
        mapping = graph.add("Mapping", {0: uv, "Scale": (1, 0.42, 1)})
        scroll = mapping.inputs["Location"].driver_add("default_value", 1).driver
        scroll.expression = f"-frame*{scroll_speed}"
        graph.set(texture, {0: mapping.outputs[0]})
    graph.set(
        graph.surface, {"Emission Color": texture.outputs[0], "Emission Strength": brightness}
    )
    return material


def fade_with_distance(material, near, far, color=(0.006, 0.009, 0.016), reveal=None):
    graph = NodeGraph(material)
    output = next(n for n in graph.tree.nodes if n.type == "OUTPUT_MATERIAL")
    original = output.inputs[0].links[0].from_socket
    distance = graph.add("CameraData").outputs["View Distance"]
    amount = graph.add(
        "MapRange",
        {"Value": distance, "From Min": near, "From Max": far},
        interpolation_type="SMOOTHSTEP",
    )
    if reveal:
        start, end = reveal
        for name, initial, final in (("From Min", 6, near), ("From Max", 10, far)):
            socket = amount.inputs[name]
            socket.default_value = initial
            socket.keyframe_insert("default_value", frame=start)
            socket.default_value = final
            socket.keyframe_insert("default_value", frame=end)
    background = graph.add("Emission", {0: opaque(color)})
    mixed = graph.add("MixShader", {0: amount.outputs[0], 1: original, 2: background.outputs[0]})
    graph.set(output, {0: mixed.outputs[0]})
    return material


def chrome():
    return surface("chrome", (0.7, 0.7, 0.72), 0.15, 1)


def brass():
    return surface("brass", (0.62, 0.40, 0.16), 0.25, 1)


def aluminium():
    return surface("aluminium", (0.72, 0.74, 0.77), 0.42, 0.75, roughness_noise=0.05, noise_scale=80)


def gunmetal():
    return surface("gunmetal", (0.10, 0.105, 0.115), 0.3, 0.9)


def black_metal():
    return surface("black metal", (0.02, 0.02, 0.022), 0.45, 0.7)


def black_plastic():
    return surface("black plastic", (0.018, 0.018, 0.02), 0.5)


def black_laminate():
    return surface("black laminate", (0.03, 0.03, 0.034), 0.35, coat=0.2)


def rack_metal():
    return surface("rack metal", (0.065, 0.068, 0.076), 0.42, 0.5, roughness_noise=0.08, noise_scale=60)


def plinth():
    return surface("plinth", (0.05, 0.053, 0.06), 0.35, coat=0.2, roughness_noise=0.06, noise_scale=30)


def oak():
    return wood("oak", (0.40, 0.22, 0.11), (0.23, 0.115, 0.05))


def walnut():
    return wood("walnut", (0.20, 0.105, 0.055), (0.11, 0.055, 0.028))


def pine():
    return wood("pine", (0.62, 0.42, 0.23), (0.48, 0.30, 0.15))
