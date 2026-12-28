import bpy
import numpy as np


def merge_static_meshes():
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    evaluated = bpy.context.evaluated_depsgraph_get()
    by_material = {}
    for obj in scene.objects:
        if _can_merge(obj):
            by_material.setdefault(obj.active_material.name, []).append(obj)
    for name, objects in by_material.items():
        if len(objects) > 1:
            _merge(name, objects, evaluated)


def _can_merge(obj):
    if obj.type != "MESH" or obj.hide_render or obj.get("moonless"):
        return False
    if len(obj.data.materials) != 1 or obj.data.uv_layers:
        return False
    return not _moves(obj)


def _moves(obj):
    while obj:
        if obj.animation_data or obj.constraints:
            return True
        obj = obj.parent
    return False


def _read(collection, attribute, width, kind):
    values = np.empty(len(collection) * width, kind)
    collection.foreach_get(attribute, values)
    return values.reshape(-1, width) if width > 1 else values


def _merge(name, objects, evaluated):
    parts = []
    vertex_count = 0
    for obj in objects:
        source = obj.evaluated_get(evaluated)
        mesh = source.to_mesh()
        matrix = np.array(obj.matrix_world)
        local = _read(mesh.vertices, "co", 3, "f")
        normals = _read(mesh.corner_normals, "vector", 3, "f") @ np.linalg.inv(matrix[:3, :3])
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
        parts.append(
            (
                local @ matrix[:3, :3].T + matrix[:3, 3],
                local,
                _read(mesh.loops, "vertex_index", 1, "i") + vertex_count,
                _read(mesh.polygons, "loop_total", 1, "i"),
                _read(mesh.polygons, "use_smooth", 1, "?"),
                normals,
            )
        )
        vertex_count += len(local)
        source.to_mesh_clear()
    positions, local, corners, face_sizes, smooth, normals = map(np.concatenate, zip(*parts))

    merged = bpy.data.meshes.new(name)
    merged.vertices.add(len(positions))
    merged.vertices.foreach_set("co", positions.astype("f").ravel())
    merged.loops.add(len(corners))
    merged.loops.foreach_set("vertex_index", corners)
    merged.polygons.add(len(face_sizes))
    merged.polygons.foreach_set("loop_start", (np.cumsum(face_sizes) - face_sizes).astype("i"))
    merged.polygons.foreach_set("use_smooth", smooth)
    original_position = merged.attributes.new("original position", "FLOAT_VECTOR", "POINT")
    original_position.data.foreach_set("vector", local.astype("f").ravel())
    merged.update(calc_edges=True)
    merged.normals_split_custom_set(normals.tolist())
    merged.materials.append(_textured_by_original_position(bpy.data.materials[name]))

    collection = bpy.context.scene.collection
    collection.objects.link(bpy.data.objects.new(name, merged))
    for obj in objects:
        collection.objects.unlink(obj)


def _textured_by_original_position(material):
    material = material.copy()
    tree = material.node_tree
    for node in [n for n in tree.nodes if n.type == "TEX_COORD"]:
        attribute = tree.nodes.new("ShaderNodeAttribute")
        attribute.attribute_name = "original position"
        for link in list(node.outputs["Object"].links):
            tree.links.new(attribute.outputs["Vector"], link.to_socket)
    return material
