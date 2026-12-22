"""Study 0827 (PROTOTYPE): a library part in the scene = an app-made model, as the overhead crane (blender/workshop_crane.py):
a model root that holds only the kind and its numbers (``fr_part``), its parts as real parts, joints by the app's own calls.
``make`` / ``change`` (in place: same objects, same joints) / ``attach`` / ``to_step``."""
import json
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kinds  # noqa: E402
import shapes  # noqa: E402
from kinds import KINDS, LOOKS  # noqa: E402


def _pkg():
    n = next((m for m in sys.modules if m.endswith("fresing_render") and not m.startswith("bl_app") and hasattr(sys.modules[m], "register")), "fresing_render")
    return n


def mod(name):
    import importlib
    return importlib.import_module(f"{_pkg()}.{name}")


TAG, KEY = "fr_part", "fr_part_key"
TIMES = {}


def is_part(ob):
    return ob is not None and TAG in ob


def data(root):
    return json.loads(root[TAG])


def root_of(ob):
    """the library part an object belongs to (through joints and up to its root)"""
    if ob is None:
        return None
    for c in ob.users_collection:
        for o in c.objects:
            if TAG in o:
                return o
    return None


def objects(root):
    return {o[KEY]: o for c in root.users_collection for o in c.objects if KEY in o}


def _mark(ob, kind, uid, name, key):
    B = mod("blender.build")
    for k, v in ((B.PROP_KIND, kind), (B.PROP_UID, uid), (B.PROP_NAME, name), (B.PROP_INSTANCE, ""), (B.PROP_COLOR, ""),
                 (B.PROP_CAD_MATERIAL, "")):
        ob[k] = v
    if key:
        ob[KEY] = key
    for k in (B.PROP_CAD_BASIS, B.PROP_REST_BASIS):
        B.set_mat(ob, k, Matrix.Identity(4))


def _write(me, m):
    v, n, t, starts, axes, triples, radii = m
    me.clear_geometry()
    me.vertices.add(len(v)); me.loops.add(len(t) * 3); me.polygons.add(len(t))
    me.attributes["position"].data.foreach_set("vector", v.astype(np.float32).ravel())
    me.attributes[".corner_vert"].data.foreach_set("value", t.astype(np.int32).ravel())
    me.polygons.foreach_set("loop_start", np.arange(0, len(t) * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    a = me.attributes.new("custom_normal", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", n.astype(np.float32).ravel())
    for k, x in (("fr_face_starts", starts), ("fr_axes", axes), ("fr_axis_faces", triples), ("fr_axis_radii", radii)):
        if k in me:
            del me[k]
        me[k] = x


def _look(scene, ob, look):
    logic, materials, B = mod("blender.logic"), mod("blender.materials"), mod("blender.build")
    if ob.get("fr_group_manual"):
        return                                                       # the user's own group stays
    name, mat, col, wear = LOOKS[look]
    g = scene.fresing.groups.get(name)
    if g is None:
        g = logic.ensure_group(scene.fresing, name)
        g.material = mat
        if col:
            g.color = col
        g.wear = wear
    if not len(ob.data.materials):
        ob.data.materials.append(None)
    ob["fr_group_manual"] = name
    ob[B.PROP_GROUP] = name
    materials.assign(ob, materials.group_material(g))


def _uid(kind):
    n, have = 1, {o.get("fr_uid") for o in bpy.data.objects if TAG in o}
    while f"fr-part/{kind}/{n}" in have:
        n += 1
    return f"fr-part/{kind}/{n}"


def _sync(scene, root, kind, s):
    B = mod("blender.build")
    col, uid, have, keep = root.users_collection[0], root[B.PROP_UID], objects(root), set()
    t0 = time.perf_counter()
    made = {asm: {n: (look, shapes.mesh_of(p)) for n, (look, p) in ps.items()} for asm, ps in KINDS[kind].parts(s).items()}
    t1 = time.perf_counter()
    for asm, ps in made.items():
        owner = root
        if asm:
            keep.add(asm)
            owner = have.get(asm)
            if owner is None:
                owner = bpy.data.objects.new(asm, None)
                owner.empty_display_size = 0.02
                col.objects.link(owner)
                owner.parent = root
                _mark(owner, "assembly", f"{uid}/{asm}", asm, asm)
                owner[B.PROP_LOCKED] = True
        for n, (look, m) in ps.items():
            key = f"{asm}/{n}"
            keep.add(key)
            ob = have.get(key)
            new = ob is None
            if new:
                ob = bpy.data.objects.new(n, bpy.data.meshes.new(f"FR part {n}"))
                col.objects.link(ob)
                ob.parent = owner
                _mark(ob, "part", f"{uid}/{key}", n, key)
            if ob.data.users > 1:                                    # a pasted copy: its own mesh from the first change on
                ob.data = ob.data.copy()
            _write(ob.data, m)
            if new:
                _look(scene, ob, look)
            else:
                ob.data.update_tag()
    gone = [k for k in have if k not in keep]
    for k in gone:
        me = have[k].data
        bpy.data.objects.remove(have[k], do_unlink=True)
        if me is not None and not me.users:
            bpy.data.meshes.remove(me)
    TIMES.update(shape_ms=(t1 - t0) * 1000, write_ms=(time.perf_counter() - t1) * 1000,
                 tris=sum(len(m[2]) for ps in made.values() for _l, m in ps.values()))


def joint_name(root, j):
    return f"{root['fr_name']} {j['name']}"


def _joint(scene, root, j):
    J = mod("blender.joints")
    ob = objects(root).get(j["moves"])
    return J.joint_of_object(scene, ob) if ob is not None else None


def _joints(scene, root, kind, s, base=None):
    J = mod("blender.joints")
    M = root.matrix_world.copy()
    names = {}
    for j in KINDS[kind].joints(s):
        o, d = M @ Vector(j["at"]), M.to_3x3() @ Vector(j["along"])
        have = _joint(scene, root, j)
        if have is None:
            it = J.create(scene, "ROTATE", [objects(root)[j["moves"]]], o, d, name=joint_name(root, j), base=base)
        else:
            it = have
            p, _q = J.axis_world(it)
            if (p - o).length > 1e-5:
                J.set_axis(scene, it, o, d)
                it = J.find(scene, it.name)
        names[j["name"]] = it.name
        if j.get("follows"):
            it = J.find(scene, names[j["name"]])
            lead = names[j["follows"]]
            if it.follows != lead or abs(it.couple_ratio - j["ratio"]) > 1e-7:
                J.set_follows(scene, it, lead, ratio=j["ratio"])


def make(scene, kind, s=None, at=None, on=None, joints=False):
    """A new part. ``at`` = its frame (4x4), ``on`` = the part of a machine it is fixed to (it rides along)."""
    B, K = mod("blender.build"), KINDS[kind]
    s = {**K.start, **(s or {})}
    names = {o.get("fr_name") for o in bpy.data.objects if TAG in o}
    name, n = K.label, 2
    while name in names:
        name, n = f"{K.label} {n}", n + 1
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    root = bpy.data.objects.new(name, None)
    root.empty_display_size = 0.05
    col.objects.link(root)
    _mark(root, "assembly", _uid(kind), name, "")
    root[B.PROP_ROOT] = True
    root[B.PROP_UID_SCOPE] = ""
    root[B.PROP_LOCKED] = True
    root[TAG] = json.dumps({"kind": kind, "v": kinds.VERSION, "s": s})
    if at is not None:
        root.matrix_basis = Matrix(np.asarray(at, float).tolist())
    _sync(scene, root, kind, s)
    if on is not None:
        attach(root, on)
    if joints:
        bpy.context.view_layer.update()
        _joints(scene, root, kind, s)                             # (on the part itself: it rides along with it)
    return root


def change(scene, root, s):
    """Other numbers, in place: the same objects, joints, looks and names."""
    d = data(root)
    if d["s"] == s:
        return False
    d["s"] = s
    root[TAG] = json.dumps(d)
    _sync(scene, root, d["kind"], s)
    if any(_joint(scene, root, j) is not None for j in KINDS[d["kind"]].joints(s)):
        _joints(scene, root, d["kind"], s)
    return True


def attach(root, on):
    """Fixed to a part of a machine: rides with it (a Child Of on the root, the part's name kept for a model update)."""
    c = root.constraints.get("FR on part") or root.constraints.new("CHILD_OF")
    c.name = "FR on part"
    c.target = on
    c.set_inverse_pending = False
    c.inverse_matrix = on.matrix_world.inverted()
    root["fr_part_on"] = on.get("fr_uid", "")


def to_step(root, path):
    """The part as a STEP file (mm): every solid a part of its own, named and coloured. Returns the count of solids."""
    from OCP.TopAbs import TopAbs_ShapeEnum
    from OCP.TopExp import TopExp_Explorer
    G, ral = mod("demo_model.geom"), mod("core.ral")
    d = data(root)
    top, count = G.Asm(root["fr_name"]), 0
    for asm, ps in KINDS[d["kind"]].parts(d["s"]).items():
        to = top
        if asm:
            to = G.Asm(asm)
            top.add(to)
        for n, (look, pieces) in ps.items():
            flat = [q for p in pieces for q in ([shapes.Copies([x], [m]) for m in p.mats for x in p.pieces]
                                                if isinstance(p, shapes.Copies) else [p])]
            sh = G.fuse(*[shapes.solid_of([p]) for p in flat]) if len(flat) > 1 else shapes.solid_of(flat)
            e, sols = TopExp_Explorer(sh, TopAbs_ShapeEnum.TopAbs_SOLID), []
            while e.More():
                sols.append(e.Current()); e.Next()
            col = LOOKS[look][2]
            rgb = (0.45, 0.45, 0.46) if look != "rubber" else (0.03, 0.03, 0.03)
            if col:
                rgb = ral.lookup(col)[-1] if False else rgb
                rgb = ral.parse_colour(col)[1]
            for i, q in enumerate(sols):
                to.add(G.Part(n if len(sols) == 1 else f"{n} {i + 1}", q, rgb))
            count += len(sols)
    G.write_step(top, path)
    return count
