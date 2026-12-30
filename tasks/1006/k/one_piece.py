"""1006k experiment. Only for a throwaway process with a newly made test grid.

The caller supplies the complete set of parts it just made, after Build. No
discovery from a project, no saving, no reuse of the process on failure.
"""
import bpy
from mathutils import Matrix


def eligible(ob):
    """Extra vetoes only for freshly generated parts. Never a project allow-list."""
    if (ob.type != "MESH" or ob.parent or ob.animation_data or ob.constraints or ob.modifiers
            or ob.hide_render or ob.hide_viewport or ob.is_holdout or ob.is_shadow_catcher
            or ob.instance_type != "NONE" or ob.pass_index or ob.users != 1
            or ob.library or ob.rigid_body or ob.keys()):
        return False
    if (ob.matrix_world != Matrix.Translation(ob.location) or tuple(ob.scale) != (1, 1, 1)
            or ob.delta_location.length_squared or ob.rotation_mode != "XYZ" or any(ob.rotation_euler)):
        return False
    mesh = ob.data
    return (mesh.users < 100 and not mesh.materials and not mesh.shape_keys
            and not mesh.animation_data and not mesh.has_custom_normals and not mesh.library
            and all(getattr(ob, "visible_" + k) for k in
                    ("camera", "diffuse", "glossy", "transmission", "volume_scatter", "shadow")))


def combine(collection, certified, *, swap=False):
    """Collapse plain translated boxes in runs of 100. Preserve disconnected faces."""
    # No caller can replace a foreign object or unlink an unexamined child.
    members = set(collection.objects)
    if (collection.children or len(set(certified)) != len(certified)
            or not members.issuperset(certified)):
        raise ValueError("Unverified grid members")
    parts = [o for o in certified if eligible(o)]
    if swap:
        # Only the complete private collection just inserted by grid().
        if set(parts) != members or len(parts) % 100 or not parts:
            raise ValueError("Incomplete fixed collection")
        target = bpy.data.collections.new("1006k blocks")
    else:
        target = collection
    geometry = {}
    remove = []
    for i in range(0, len(parts), 100):
        group = parts[i:i+100]
        if len(group) < 2:
            continue
        vertices, faces = [], []
        for ob in group:
            data = ob.data
            if data not in geometry:
                geometry[data] = ([v.co.copy() for v in data.vertices],
                                  [tuple(p.vertices) for p in data.polygons])
            coords, polys = geometry[data]
            offset = len(vertices)
            vertices.extend(co + ob.location for co in coords)
            faces.extend(tuple(offset + v for v in face) for face in polys)
        mesh = bpy.data.meshes.new("Block")
        mesh.from_pydata(vertices, [], faces)
        target.objects.link(bpy.data.objects.new("Block", mesh))
        remove.extend(group)
    if swap:
        children = bpy.context.scene.collection.children
        children.unlink(collection)
        children.link(target)
    else:
        bpy.data.batch_remove(ids=remove)
    return len(remove)
