"""1052f. Temporary, editable parts. Ownership follows the objects, never the collection or a name."""
from __future__ import annotations

import math
from pathlib import Path
import uuid

import bmesh
import bpy
from bpy.props import EnumProperty

from . import build, logic, panel_cache

TAG = "fr_test_piece"
KINDS = {"box": "Box", "cylinder": "Cylinder", "plate": "Plate with holes", "crane_a": "Test crane",
         "car": "Test car", "truck": "Truck", "person": "Person"}
DATA = Path(__file__).resolve().parents[1] / "data" / "samples"


def roots(scene):
    return [r for r in panel_cache.model_roots(scene) if TAG in r]


def _mesh(scene, kind):
    if kind == "person":
        from ..core import props_detail, surroundings
        from .surroundings import _Mesh
        # A regular part needs just one mesh, without the prop's distance modifier.
        person = _Mesh()
        for shape in surroundings.prop_shapes("PERSON", props_detail.DETAILED):
            person.shape(shape, 0)
        return person.to_mesh("Person")
    mesh = bpy.data.meshes.new(KINDS[kind])
    bm = bmesh.new()
    if kind == "box":
        bmesh.ops.create_cube(bm, size=1)
    elif kind == "cylinder":
        bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=.35, radius2=.35, depth=1)
    else:
        # Four square cells. Join the flat rings before extruding, so there are no internal walls.
        for x in (-.25, .25):
            for y in (-.25, .25):
                inside, outside = [], []
                for i in range(32):
                    a = i * math.tau / 32
                    u, v = math.cos(a), math.sin(a)
                    for loop, r in ((inside, .085), (outside, .25 / max(abs(u), abs(v)))):
                        loop.append(bm.verts.new((x + r*u, y + r*v, 0)))
                for i in range(32):
                    bm.faces.new((inside[i-1], outside[i-1], outside[i], inside[i]))
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
        result = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
        bmesh.ops.translate(bm, vec=(0, 0, .06), verts=[v for v in result["geom"] if isinstance(v, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def _simple(scene, kind, token):
    name = KINDS[kind]
    root = bpy.data.objects.new("Test " + name, None)
    root[build.PROP_ROOT] = True
    part = bpy.data.objects.new(name, _mesh(scene, kind))
    part.parent = root
    if kind in {"box", "cylinder"}:
        part.location.z = .5
    for ob, role in ((root, "assembly"), (part, "part")):
        scene.collection.objects.link(ob)
        ob[build.PROP_UID] = token + "/" + role
        ob[build.PROP_NAME] = ob.name
        ob[build.PROP_KIND] = role
        ob[build.PROP_LOCKED] = True
        for key in (build.PROP_CAD_BASIS, build.PROP_REST_BASIS):
            build.set_mat(ob, key, ob.matrix_basis)
    return root


def refresh(scene):
    panel_cache.drop()
    bpy.context.view_layer.update()
    logic.rebuild_tree(scene)
    logic.update_bounds(scene)


def add(scene, kind):
    token = uuid.uuid4().hex
    if (DATA / kind).is_dir():
        root = build.build(str(DATA / kind), collection=scene.collection, scope=token + "/")
        del root["fr_cache"]
        del root[build.PROP_IMPORTED]
        bpy.context.view_layer.update()
        build.put_on_floor_centred(scene, root)
    else:
        root = _simple(scene, kind, token)
    root["fr_model_name"] = KINDS[kind]
    objects = [root, *root.children_recursive]
    for ob in objects:
        ob[TAG] = token
    logic.apply_rules(scene, objs=objects)
    refresh(scene)
    return root


def remove(scene, pieces=None):
    tokens = {r[TAG] for r in (roots(scene) if pieces is None else pieces)}
    owned = {o for o in scene.objects if o.get(TAG) in tokens}
    from . import joints, machining
    mill = machining.settings(scene)
    for index in reversed(range(len(mill.bits))):
        if mill.bits[index].obj in owned:
            machining.remove_bit(scene, index)
    if mill.finished in owned:
        machining.set_finished(scene, None)
    if mill.workpiece in owned:
        machining.set_workpiece(scene, None)
    gone, mixed = [], {}
    for joint in scene.fresing.joints:
        members = set(joints.members(joint))
        if members and members <= owned:
            gone.append(joint.name)
        elif members & owned:
            mixed[joint.name] = members & owned
    for name, parts in mixed.items():
        joints.remove_members(scene, scene.fresing.joints[name], parts)
    joints.remove_many(scene, gone, gone=owned)
    # Leave unrelated attachments where they were.
    for ob in scene.objects:
        if ob.parent in owned and ob not in owned:
            matrix = ob.matrix_world.copy()
            ob.parent = None
            ob.matrix_world = matrix
    meshes = {ob.data for ob in owned if ob.type == "MESH"}
    for ob in owned:
        bpy.data.objects.remove(ob, do_unlink=True)
    for mesh in meshes:
        if not mesh.users:
            bpy.data.meshes.remove(mesh)
    panel_cache.drop()
    logic.apply_rules(scene)
    refresh(scene)


class FRESING_OT_sample_add(bpy.types.Operator):
    """Put editable test parts at the origin. Remove test pieces takes them out again"""
    bl_idname = "fresing.sample_add"
    bl_label = "Put in something to test with"
    bl_options = {"REGISTER", "UNDO"}

    kind: EnumProperty(name="Test piece", items=[(k, v, "Try " + v + " in this project") for k, v in KINDS.items()])

    def execute(self, context):
        add(context.scene, self.kind)
        return {"FINISHED"}


class FRESING_OT_sample_remove(bpy.types.Operator):
    """Take out all test pieces, keeping imported parts and the scene. Undo brings the pieces back"""
    bl_idname = "fresing.sample_remove"
    bl_label = "Remove test pieces"
    bl_options = {"UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and bool(roots(context.scene))

    def execute(self, context):
        remove(context.scene)
        return {"FINISHED"}


class FRESING_MT_samples(bpy.types.Menu):
    bl_label = "Put in something to test with"

    def draw(self, context):
        for kind, title in KINDS.items():
            self.layout.operator("fresing.sample_add", text=title).kind = kind


def help_row(layout, text):
    layout.label(text=text, icon="INFO")
    row = layout.column(align=True)
    row.operator("fresing.import_step", text="Import…", icon="IMPORT")
    row.menu("FRESING_MT_samples", text="Put in something to test with")


CLASSES = (FRESING_OT_sample_add, FRESING_OT_sample_remove, FRESING_MT_samples)


PART_TOOLS = {
    "structure": "Structure lists parts and assemblies.",
    "joints": "Joints move parts.",
    "welds": "A weld joins two parts.",
    "clash": "Check where parts touch.",
    "faces": "Pick a face of a part to paint.",
    "cutaway": "A cut shows the inside of a part.",
    "decals": "Place decals on parts.",
    "cylinders": "Select cylinder parts to move together.",
    "spools": "Pick the drum of a spool.",
    "tracks": "Select wheels for a track.",
    "flex": "Pick parts for the flexible connection.",
    "waycover": "A way cover follows moving parts.",
    "trails": "A trail follows a moving part.",
    "platforms": "Choose the parts of a moving platform.",
    "swashplates": "Select the parts of a swashplate.",
    "track_sets": "A track set needs a vehicle.",
}


def need_parts(layout, panel):
    text = PART_TOOLS.get(panel.removeprefix("FRESING_PT_"))
    if text:
        help_row(layout, text)
    return bool(text)
