"""Library parts in the scene (task 0859a): the shapes and rules are ``core/parts`` (mm), this puts them in Blender (m).

A part is a **model like an imported one**, so everything that works on a model works on it – 2 Structure, looks, hide,
X-ray, joints, dimensions, the clash check, copies, the 3D page: a root empty in a collection of its own, its
sub-assemblies, and a mesh per part with the face data the importer writes (``fr_face_starts``, ``fr_axes`` …).

**What a project stores of it** is one text on the root (``TAG``): the kind, the kind's version that drew it, and its
settings. The shapes are worked out from them – when the part is made or changed, **never when a project is opened**: a part
keeps the shape it has until someone changes it or asks for the newer one (``is_old``, ``take_new``).

What a panel or a tool needs (0859b): ``make``, ``change``, ``settings`` / ``kind_of``, ``attach`` / ``let_go`` / ``host``,
``turn`` (its joints), ``take_new``, ``to_step``. Each is one change of the project, to be called inside an operator with an
undo step; none may be called from a handler (they give objects new meshes: CLAUDE.md, live updates). Refusals are a
``PartError`` with a sentence for the user.

**Held by a machine's part** (``attach``): one Child Of (``build.HOLD``) on the root, so it rides with that part through
joints, animations and a ship's motion; a model update hands it to the new part (``repoint``).
"""
from __future__ import annotations

import hashlib
import json
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from . import build, joints
from ..core import parts as core
from ..core.axis_radii import KEY as RADII
from ..core.parts import shapes

TAG = "fr_part"                          # on a root: {"kind", "v", "s"} as JSON
KEY = "fr_part_key"                      # on every object below it: "Gear 1" (a sub-assembly) or "Gear 1/Gear" (a part)
SHAPES = "fr_shapes"                     # on the scene: tells another shape of any library part (``_changed``)
LOOK = "fr_part_look"                    # on a part: the kind's look it was given
MM = 0.001


class PartError(RuntimeError):
    """Something that cannot be done, said for the user."""


# ---- finding ----------------------------------------------------------------------------------------------------------

def is_part(root) -> bool:
    return root is not None and TAG in root


def roots(scene) -> list:
    """The library parts of the scene."""
    return [r for r in build.model_roots(scene) if TAG in r]


def root_of(ob):
    """The library part an object belongs to (its root), or None."""
    r = build.model_root_of(ob) if ob is not None else None
    return r if is_part(r) else None


def objects(root) -> dict:
    """{key: object}: "Gear 1" = that sub-assembly, "Gear 1/Gear" or "/Beam" = a part."""
    return {ob[KEY]: ob for ob in bpy.data.objects if KEY in ob and build.model_root_of(ob) == root}


def data(root) -> dict:
    try:
        d = json.loads(root[TAG])
        return {"kind": str(d["kind"]), "v": int(d["v"]), "s": dict(d["s"])}
    except (KeyError, TypeError, ValueError):
        raise PartError("This is no part of the library") from None


def kind_of(root) -> core.Kind:
    """Its kind; ``PartError`` when it comes from a newer app that has more kinds, or drew this one another way."""
    d = data(root)
    try:
        k = core.get(d["kind"])
    except KeyError:
        k = None
    if k is None or d["v"] > k.version:
        raise PartError(f"'{_name(root)}' was made with a newer version of the app: update the app to change it. It stays "
                        "as it is")
    return k


def settings(root) -> dict:
    """Its settings, as the kind of this app wants them."""
    k, d = kind_of(root), data(root)
    return k.settle(k.upgrade(d["s"], d["v"]) if d["v"] < k.version else d["s"]).s


def is_old(root) -> bool:
    """True when the app draws this kind better today than when the part was made ("Take the new shape")."""
    try:
        return data(root)["v"] < kind_of(root).version
    except PartError:
        return False


def _name(root) -> str:
    return root.get(build.PROP_NAME, root.name)


# ---- frames -----------------------------------------------------------------------------------------------------------

def to_m(frame) -> Matrix:
    """A frame of ``core/parts`` (4 x 4, mm) as a Blender matrix (m)."""
    m = np.array(frame, dtype=float)
    m[:3, 3] *= MM
    return Matrix(m.tolist())


def frame_on(point, normal, up=None) -> Matrix:
    """Where a part goes on a clicked face (world, m): its origin there, its z out of the face, its x along ``up`` as well
    as the face lets it."""
    z = Vector(normal).normalized()
    x = Vector(up) if up is not None else Vector((1, 0, 0)) if abs(z.x) < 0.9 else Vector((0, 1, 0))
    x = x - z * x.dot(z)
    if x.length < 1e-6:
        x = z.orthogonal()
    x.normalize()
    return Matrix.LocRotScale(Vector(point), Matrix((x, z.cross(x), z)).transposed(), None)


def _placed(at) -> Matrix:
    """A place without a scale: a part's sizes are its settings."""
    m = np.asarray(at, dtype=float)
    if m.shape == (3,):
        m = np.array(Matrix.Translation(m.tolist()))
    if m.shape != (4, 4) or not np.isfinite(m).all():
        raise ValueError("at: a point or a 4 x 4 matrix, in metres")
    loc, rot, _scale = Matrix(m.tolist()).decompose()
    return Matrix.LocRotScale(loc, rot, None)


def _motion_now(on) -> Matrix:
    """What a ship's motion adds to a place at this moment."""
    from . import vessel_motion
    if on is not None:
        return vessel_motion.moved(on)
    rig = vessel_motion.rig("pivot")
    return rig.matrix_world.copy() if rig is not None else Matrix.Identity(4)


# ---- meshes and looks -------------------------------------------------------------------------------------------------

def _write(me, m: shapes.Mesh) -> None:
    """The shape into a mesh (metres), with the face data the importer gives a CAD part."""
    me.clear_geometry()
    for k in [k for k in me.keys() if k.startswith("fr_") and k not in ("fr_face_sets",)]:
        del me[k]                                                        # what was worked out from the old shape
    n = len(m.t)
    me.vertices.add(len(m.v))
    me.loops.add(n * 3)
    me.polygons.add(n)
    me.attributes["position"].data.foreach_set("vector", (m.v * MM).astype(np.float32).ravel())
    me.attributes[".corner_vert"].data.foreach_set("value", m.t.astype(np.int32).ravel())
    me.polygons.foreach_set("loop_start", np.arange(0, n * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    a = me.attributes.new("custom_normal", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", m.n.astype(np.float32).ravel())
    axes = m.axes.copy()
    axes[:, :3] *= MM
    axes[:, 6] *= MM
    me["fr_face_starts"] = m.starts.astype(int).tolist()
    me["fr_axes"] = axes.ravel().tolist()
    me["fr_axis_faces"] = m.triples.astype(int).ravel().tolist()
    me[RADII] = (m.radii * MM).tolist()


def _mesh(ob, kind, m: shapes.Mesh) -> list:
    """The shape on the object: written into the mesh it has (another mesh would make Blender go over the whole scene: 1.6 s
    at 25,000 parts), or into one of its own when a copy shares it. **Its name tells the shape** (a hash of it): everything
    the app keeps per mesh is kept under the name or ``build.mesh_id``. Painted faces stay when the shape has the same faces;
    stickers when their spot is still there. Returns notes."""
    from . import decals, faces, finishes, materials
    notes, me = [], ob.data
    if me.users > 1:
        me = me.copy()
    was, name = me.name, f"{kind.label} #{hashlib.blake2b(m.v.tobytes() + m.t.tobytes(), digest_size=5).hexdigest()}"
    if was.split(".")[0] != name:
        me.name = name
        _changed(bpy.context.scene, ob, was, me.name)
    count = len(me.get("fr_face_starts", ()))
    _write(me, m)
    sets = faces.get_sets(me)
    if sets:
        if count == len(m.starts):
            faces._write(me, sets)
        else:
            faces._write(me, [])
            faces._put_copy(ob, {})
            notes.append(f"{ob.get(build.PROP_NAME, ob.name)}: it has other faces now, so its painted faces are gone")
    if not len(me.materials):
        me.materials.append(None)
    if ob.data != me:
        ob.data = me
    faces.link_slots(ob)
    materials.ensure_axes(me)
    if any(finishes.needs_faces(sl.material) for sl in ob.material_slots):
        finishes.ensure_faces(me)                                        # (a knurl follows the new round face)
    stuck = [*getattr(me, "fresing_decals", ()), *getattr(ob, "fresing_decals", ())]
    for it in stuck:
        found = decals.relocate(it, me)
        decals._set_quiet(it, "lost", not found)
        if not found:
            notes.append(f"{ob.get(build.PROP_NAME, ob.name)}: the spot of '{it.name}' is not on it any more, so it is off "
                         "until you place it again (3 Looks > Logos & stickers)")
        decals.rebuild(it)
    if stuck:
        decals.sync([ob])
    return notes


def _changed(scene, ob, *names) -> None:
    """``scene["fr_shapes"]``: another text as soon as a library part has another shape, the old one when it has its old shape
    again. What was worked out from the shapes with no other way to see that (a clash check) keeps it beside its result."""
    n = int(scene.get(SHAPES, "0"), 16)
    for name in names:
        if "#" in name:
            n ^= int(hashlib.blake2b(f"{ob.name}/{name.split('.')[0]}".encode(), digest_size=8).hexdigest(), 16)
    scene[SHAPES] = f"{n:x}"


def _group(scene, look: core.Look) -> str:
    """The group of a look; one that is there keeps the look the user gave it."""
    from . import logic
    from .props import held_looks
    s = scene.fresing
    if s.groups.get(look.group) is None:
        with held_looks():
            g = logic.ensure_group(s, look.group)
            g.material = look.material
            if look.colour:
                g.color = look.colour
            g.wear = look.wear
    return look.group


# ---- objects ----------------------------------------------------------------------------------------------------------

def _mark(ob, what: str, uid: str, name: str, key: str) -> None:
    for k, v in ((build.PROP_KIND, what), (build.PROP_UID, uid), (build.PROP_NAME, name), (build.PROP_INSTANCE, ""),
                 (build.PROP_COLOR, ""), (build.PROP_CAD_MATERIAL, "")):
        ob[k] = v
    if key:
        ob[KEY] = key
    for k in (build.PROP_CAD_BASIS, build.PROP_REST_BASIS):
        build.set_mat(ob, k, Matrix.Identity(4))
    ob.lock_location = ob.lock_rotation = ob.lock_scale = (True,) * 3


def _uid(scene) -> str:
    """An ID no model of the project has."""
    taken = {str(r.get(build.PROP_UID, "")) for r in build.model_roots(scene)}
    n = 1
    while f"part {n}" in taken:
        n += 1
    return f"part {n}"


def _sync(scene, root, kind, s, groups=None) -> tuple:
    """The objects under ``root`` made to agree with the settings: (new objects, names of parts that went, notes)."""
    col = root.users_collection[0]
    uid, have = root[build.PROP_UID], objects(root)
    try:                                                                 # every shape first: nothing half done when one fails
        want = {asm: {n: (look, shapes.mesh_of(pieces)) for n, (look, pieces) in ps.items()} for asm, ps in kind.parts(s).items()}
    except shapes.Impossible as e:
        raise PartError(f"{kind.label}: {e}") from None
    new, notes, keep = [], [], set()

    def under(ob, owner):
        ob.parent = owner
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = Matrix.Identity(4)

    for asm, ps in want.items():
        owner = root
        if asm:
            keep.add(asm)
            owner = have.get(asm)
            if owner is None:
                owner = have[asm] = bpy.data.objects.new(asm, None)
                owner.empty_display_size = 0.05
                col.objects.link(owner)
                _mark(owner, "assembly", f"{uid}/{asm}", asm, asm)
                owner[build.PROP_LOCKED] = True
                under(owner, root)
                new.append(owner)
        for n, (look, m) in ps.items():
            key = f"{asm}/{n}"
            keep.add(key)
            ob = have.get(key)
            if ob is None:
                me = bpy.data.meshes.new(kind.label)
                ob = have[key] = bpy.data.objects.new(n, me)
                col.objects.link(ob)
                _mark(ob, "part", f"{uid}/{key}", n, key)
                under(ob, owner)
                new.append(ob)
            notes += _mesh(ob, kind, m)
            _dress(scene, ob, kind, look, ob in new, (groups or {}).get(key, ""))
    gone = [k for k in have if k not in keep]
    _remove(scene, [have[k] for k in sorted(gone, key=lambda k: "/" not in k)])
    return new, gone, notes


def _dress(scene, ob, kind, look: str, new: bool, group: str = "") -> None:
    """The kind's look on a part. A part the user moved to another group stays there. ``group``: the one a new part goes in
    instead of its kind's (an own part's look, task 0859i)."""
    from . import materials
    was = ob.get(LOOK, "")
    if not new and was == look:
        return
    if new or not was or ob.get("fr_group_manual") == _look_of(kind, was).group:
        g = group or _group(scene, _look_of(kind, look))
        ob["fr_group_manual"] = g
        if not new:                                                      # (a new one: sorted by ``logic.apply_rules``)
            ob[build.PROP_GROUP] = g
            materials.assign(ob, materials.group_material(scene.fresing.groups[g]))
    ob[LOOK] = look


def _look_of(kind, name) -> core.Look:
    try:
        return kind.look(name)
    except KeyError:
        return core.LOOKS["steel"]


def _remove(scene, obs) -> None:
    """Objects of a part that the settings no longer have (their joints first)."""
    for ob in obs:
        j = joints.joint_of_object(scene, ob)
        if j is not None:
            joints.remove(scene, j)
    kids = [c for o in obs for c in o.children if KEY not in c]          # (stickers on it)
    data_ = [o.data for o in obs if o.type == "MESH"]
    for ob in [*kids, *obs]:
        bpy.data.objects.remove(ob, do_unlink=True)
    for me in data_:
        if me.users == 0:
            bpy.data.meshes.remove(me)


def _settled_in(scene, root, new) -> None:
    """After objects came or went: sorted, in the part tree, the model's size asked again."""
    from . import logic
    obs = [o for o in new if o.type == "MESH"]
    if obs:
        logic.apply_rules(scene, objs=obs)
    logic.drop_tree_cache()
    logic.rebuild_tree(scene, [root] if root in new else None)
    scene.fresing.bounds_valid = False


# ---- make and change --------------------------------------------------------------------------------------------------

def _known(kind, s: dict) -> dict:
    """A caller's slip (a setting the kind does not have) is said, not swallowed."""
    wrong = set(s) - set(kind.start)
    if wrong:
        raise KeyError(f"{kind.id} has no setting {sorted(wrong)}; it has {sorted(kind.start)}")
    return s


def make(scene, kind_id: str, s: dict | None = None, at=None, on=None, turns: bool = False, name: str = "",
         groups: dict | None = None):
    """A new part; returns its root. ``s``: its settings (missing ones = the kind's start). ``at``: where it goes as the
    scene stands now – a point or a 4 x 4 matrix in metres (``frame_on``, ``to_m``). ``on``: the part of a machine it is
    fixed to. ``turns``: with its joints. ``groups``: {key: group} for parts that do not go in their kind's group."""
    try:
        kind = core.get(kind_id)
    except KeyError as e:
        raise PartError(e.args[0]) from None
    s = kind.settle(_known(kind, s or {})).s
    label = base = name or kind.label
    taken = {_name(r) for r in roots(scene)}
    n = 2
    while label in taken:
        label, n = f"{base} {n}", n + 1
    col = bpy.data.collections.new(label)
    root = bpy.data.objects.new(label, None)
    root.empty_display_size = 0.05
    col.objects.link(root)
    _mark(root, "assembly", _uid(scene), label, "")
    root[build.PROP_ROOT] = True
    root[build.PROP_UID_SCOPE] = ""
    root[build.PROP_LOCKED] = True
    root[TAG] = json.dumps({"kind": kind.id, "v": kind.version, "s": s})
    if at is not None:
        root.matrix_basis = _motion_now(on).inverted() @ _placed(at)
    build.set_mat(root, build.PROP_REST_BASIS, root.matrix_basis)
    try:
        new, _gone, _notes = _sync(scene, root, kind, s, groups)
    except Exception:
        for ob in list(col.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(col)
        raise
    scene.collection.children.link(col)                                  # (whole: linking object by object is slow in a big one)
    if on is not None:
        _hold(root, on)
    _settled_in(scene, root, [root, *new])                               # (then one update for all of it)
    bpy.context.view_layer.update()
    if turns:
        turn(scene, root)
    _ride(scene)
    return root


def change(scene, root, s: dict) -> str:
    """Other settings, in place: the same objects, joints, looks, name and place, new shapes. Returns what there is to say
    ("" = nothing). A part an older version drew is drawn the new way from here on."""
    kind, d = kind_of(root), data(root)
    old = d["v"] < kind.version
    t = kind.settle({**settings(root), **_known(kind, s)})
    if t.s == settings(root) and not old:
        return t.note
    return core.say(t.note, "" if not old else f"'{_name(root)}' is drawn the new way now", _draw(scene, root, kind, t.s))


def take_new(scene, root) -> str:
    """The shape as the app draws it today, with the same settings."""
    return change(scene, root, {})


def _draw(scene, root, kind, s) -> str:
    was, now, have = kind.joints(settings(root)), kind.joints(s), objects(root)
    had = any(_joint(scene, have, j) is not None for j in was)
    same = {(j.moves, j.type) for j in was} & {(j.moves, j.type) for j in now}
    for j in reversed(was):                                              # one the new settings do not have
        it = _joint(scene, have, j)
        if it is not None and (j.moves, j.type) not in same:
            joints.remove(scene, it)
    new, gone, notes = _sync(scene, root, kind, s)
    root[TAG] = json.dumps({"kind": kind.id, "v": kind.version, "s": s})
    if new or gone:
        _settled_in(scene, root, new)
        bpy.context.view_layer.update()
    if had:
        _turn(scene, root, kind, s, {j.name for j in now if (j.moves, j.type) not in same})
    scene.fresing.bounds_valid = False
    return core.say(*notes)


# ---- held by a part of a machine --------------------------------------------------------------------------------------

def host(root):
    """The part of a machine it is fixed to, or None."""
    return build.held_on(root)


def _hold(root, on) -> None:
    from . import logic, vessel_motion
    rest = vessel_motion.moved(on).inverted() @ logic.world(on)
    try:
        inverse = rest.inverted()
    except ValueError:
        raise PartError("It cannot be fixed to a part that has no size") from None
    hold_by(root, on, inverse)


def hold_by(root, on, inverse) -> None:
    c = root.constraints.get(build.HOLD) or root.constraints.new("CHILD_OF")
    c.name = build.HOLD
    c.show_expanded = False
    c.set_inverse_pending = False                                        # (a new one would take the place it has now: 0085)
    c.target = on
    c.inverse_matrix = inverse
    root.constraints.move(root.constraints.find(build.HOLD), 0)          # nearest to its own place, the ship's after it


def _rest_world(root) -> Matrix:
    """Where it is on a still sea, whether held or not; also when it or what it is fixed to is hidden."""
    from . import logic, vessel_motion
    c, on = root.constraints.get(build.HOLD), host(root)
    if on is None:
        return root.matrix_basis.copy()
    return vessel_motion.moved(on).inverted() @ logic.world(on) @ c.inverse_matrix @ root.matrix_basis


def attach(scene, root, on) -> None:
    """Fix the part to ``on`` (a part or sub-assembly of a machine) where it is now: it rides along from here on."""
    if on is None or on.get(build.PROP_KIND) not in build.MODEL_KINDS:
        raise PartError("Click a part of a machine to fix it to")
    p = on
    while p is not None:
        if p == root:
            raise PartError("It cannot be fixed to itself, nor to something that is fixed to it")
        p = build.above(p)
    place = _rest_world(root)
    _hold(root, on)
    root.matrix_basis = place
    build.set_mat(root, build.PROP_REST_BASIS, place)
    bpy.context.view_layer.update()
    _ride(scene)


def let_go(scene, root) -> None:
    """Free again, where it is now."""
    c = root.constraints.get(build.HOLD)
    if c is None:
        return
    place = _rest_world(root) if c.target is not None else root.matrix_basis.copy()
    root.constraints.remove(c)
    root.matrix_basis = place
    build.set_mat(root, build.PROP_REST_BASIS, place)
    bpy.context.view_layer.update()
    _ride(scene)


def _ride(scene) -> None:
    """The ship's motion takes a new part along (nothing without vessel motion)."""
    from . import vessel_motion
    vessel_motion._STATE["sig"].pop(scene.name, None)                    # (held still at this moment: at its next look)
    if vessel_motion.effective(scene) and vessel_motion.rig("vessel") is not None:
        vessel_motion.sync(scene)


def repoint(scene, by_name: dict, notes: list) -> None:
    """A model update or a removal (``reimport._repoint``): parts held by an old object go to its new one; one whose host
    is gone (None) stays where it is, free."""
    for sc in bpy.data.scenes:
        for root in roots(sc):
            on = host(root)
            if on is None or on.name not in by_name:
                continue
            new = by_name[on.name]
            if new is not None:
                root.constraints[build.HOLD].target = new
            else:
                what = on.get(build.PROP_NAME, on.name)
                let_go(sc, root)
                notes.append(f"'{_name(root)}': the part '{what}' it was fixed to is gone; it stays where it was, free")


def held_copies(scene, copies: list) -> None:
    """After a paste (``copy._paste``): a part copied together with the machine it is fixed to sits on that one's copy as
    the original does; copied alone it stands free. ``copies``: the paste's rows (``_held`` = ``hold_of`` the original)."""
    seen: dict = {}
    for one in copies:
        if not one.get("_held"):
            continue
        root, name, inverse, basis = one["_held"]
        k = seen[root] = seen.get(root, -1) + 1                          # (a pattern: the k-th copy on the k-th machine)
        hosts = [c["_copies"][name] for c in copies if name in c["_copies"]]
        if k < len(hosts):
            hold_by(one["_top"], hosts[k], inverse)
            one["_top"].matrix_basis = basis
            build.set_mat(one["_top"], build.PROP_REST_BASIS, basis)
    if seen:
        bpy.context.view_layer.update()
        _ride(scene)


def hold_of(root):
    """(its own name, the host's name, the hold's inverse, its own place) of a held part, else None."""
    on = host(root)
    return None if on is None else (root.name, on.name, root.constraints[build.HOLD].inverse_matrix.copy(), root.matrix_basis.copy())


# ---- joints: "Make it turn" -------------------------------------------------------------------------------------------

def _joint(scene, have: dict, j: core.Joint):
    """The joint that moves what ``j`` moves (found by the part: the user may rename it), or None. ``have``: ``objects(root)``."""
    ob = have.get(j.moves)
    return joints.joint_of_object(scene, ob) if ob is not None else None


def can_turn(root) -> bool:
    """Whether its kind has joints ("Make it turn")."""
    return bool(kind_of(root).joints(settings(root)))


def turns(scene, root) -> list:
    """The names of the joints it has now, in the kind's order."""
    have = objects(root)
    found = [_joint(scene, have, j) for j in kind_of(root).joints(settings(root))]
    return [j.name for j in found if j is not None]


def turn(scene, root, on: bool = True) -> None:
    """Make it turn (its joints, one following the other), or take those joints away."""
    kind, s = kind_of(root), settings(root)
    if on:
        if not kind.joints(s):
            raise PartError(f"Nothing on a {kind.label.lower()} moves")
        return _turn(scene, root, kind, s)
    for name in reversed(turns(scene, root)):                            # (a rider before what it rides on)
        joints.remove(scene, joints.find(scene, name))


def _limits(j: core.Joint) -> tuple:
    f = math.radians if j.type == "ROTATE" else lambda v: v * MM
    return tuple(None if v is None else f(v) for v in (j.low, j.high))


def _turn(scene, root, kind, s, new=None) -> None:
    """The kind's joints made, or put right for new settings: axis, ratio, limits. ``new``: the names of those that may be
    made (a joint the user took away stays away); None = all."""
    from . import logic
    want, have, made = kind.joints(s), objects(root), []
    by = {j.name: j for j in want}
    there = {j.name for j in want if _joint(scene, have, j) is not None}
    missing = [j for j in want if j.name not in there and (new is None or j.name in new)]
    for j in want:                                                       # one that has to ride on a joint made only now
        if j.name in there and j.on in {x.name for x in missing}:
            joints.remove(scene, _joint(scene, have, j))
            missing.append(j)
    missing.sort(key=want.index)

    def follow(news: bool) -> None:
        names = {j.name: getattr(_joint(scene, have, j), "name", "") for j in want}
        for j in want:
            it, lead = _joint(scene, have, j), names.get(j.follows, "")
            if it is None or not lead or (j.name in made) != news:
                continue
            if news or (it.follows == lead and abs(it.couple_ratio - j.ratio) > 1e-6):
                joints.set_follows(scene, it, lead, ratio=j.ratio)

    if missing:
        M = logic.world(root)
        with joints._batch(scene, objs=[root, *(have[j.moves] for j in missing)]):       # (one update for all of it)
            for j in missing:
                on = _joint(scene, have, by[j.on]) if j.on else None
                joints.create(scene, j.type, [have[j.moves]], M @ (Vector(j.at) * MM), M.to_3x3() @ Vector(j.along),
                              name=f"{_name(root)} {j.name}", base=on.motion if on is not None else root, ref=root)
                made.append(j.name)
            follow(True)
    for j in want:
        it = _joint(scene, have, j)
        if it is None:
            continue
        name = it.name
        if j.name not in made:
            on = _joint(scene, have, by[j.on]) if j.on else None
            _set_axis(scene, root, it, j, on)
            it = joints.find(scene, name)
        lo, hi = _limits(j)
        if lo is not None and hi is not None:
            a, b = ("angle_min", "angle_max") if j.type == "ROTATE" else ("slide_min", "slide_max")
            for k, v in (("use_limits", True), (a, lo), (b, hi)):
                if v is True and not it.use_limits or v is not True and abs(getattr(it, k) - v) > 1e-6:
                    setattr(it, k, v)
    follow(False)


def _set_axis(scene, root, it, j: core.Joint, on=None) -> None:
    """The joint's arrow where the new size wants it; what it moves and what rides on it stay. Worked out in the part's own
    frame, so it holds in any pose and leaves a built animation alone."""
    from . import logic
    at, along = Vector(j.at) * MM, Vector(j.along).normalized()
    f = it.frame
    seat = Matrix.Identity(4)                                            # what it sits on, as the part is drawn
    if on is not None and f.parent == on.motion and on.frame.parent == root:
        seat = on.frame.matrix_parent_inverse @ on.frame.matrix_basis
    elif f.parent != root:                                               # (the user gave it another base)
        o, d = joints.axis_world(it)
        M = logic.world(root)
        want, w = M @ at, (M.to_3x3() @ along).normalized()
        if (o - want).length > 1e-6 or d.dot(w) < 1 - 1e-9:
            joints.set_axis(scene, it, want, w, ref=root)
        return
    old = seat @ f.matrix_parent_inverse @ f.matrix_basis
    z = (old.to_3x3() @ Vector((0, 0, 1))).normalized()
    if (old.translation - at).length < 1e-7 and z.dot(along) > 1 - 1e-12:
        return
    turn_ = z.rotation_difference(along) if z.dot(along) < 1 - 1e-12 else Quaternion()
    new = Matrix.LocRotScale(at, turn_ @ old.to_quaternion(), None)
    back = new.inverted() @ old
    for ob in joints.members(it):
        rest = build.get_mat(ob, build.PROP_REST_BASIS)
        ob.matrix_basis = back @ ob.matrix_basis
        if rest is not None:
            build.set_mat(ob, build.PROP_REST_BASIS, back @ rest)
    for r in joints.riders(scene, it):
        r.frame.matrix_basis = back @ r.frame.matrix_basis
    f.matrix_basis = f.matrix_parent_inverse.inverted() @ seat.inverted() @ new


# ---- out to CAD -------------------------------------------------------------------------------------------------------

def to_step(root, path: str) -> int:
    """The part as a STEP file (exact solids, mm). Returns the count of bodies. Takes 0.1 s (a beam) to ~10 s (a lorry
    wheel): the write itself needs no Blender (``core/parts/step.write``) and can run beside the app."""
    from ..core.parts import step
    try:
        return step.write(kind_of(root), settings(root), path, _name(root))
    except shapes.Impossible as e:
        raise PartError(f"{kind_of(root).label}: {e}") from None
