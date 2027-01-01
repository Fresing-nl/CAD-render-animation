"""Doors that open in the workshop (task 0622a, from prep P0622; the design: ``tasks/0622_prep/DESIGN.md``; shapes
and rig: ``core/workshop_doors.py``).

The workshop's leaf hook (``maker_workshop.LEAF_HOOKS``): every opening of a kind that opens is *claimed* – 0620 then
builds its frame but not its still leaf, and this module hangs a door in it:

* ONE app-made model **"Workshop doors"** (a model root, in its own collection, left out of the clash check like the
  workshop) – under it one sub-assembly per door ("Roller door o1"), placed on the opening's frame
  (``core.workshop_doors.frame``);
* under each door its empties (hinges, the roller's bar carrier, the sectional's track) at their places in the door's
  frame, and its parts (meshes in the empty's coordinates, written with ``maker_workshop.write_mesh`` so the surface
  kinds get 0621's looks);
* its **joints** made by ``joints.create``: a hinged leaf turns about its hinge (a pair: leaf 2 follows leaf 1), a
  roller door's bottom bar slides up, a sectional door's joint moves nothing – the panels follow its value through a
  Geometry Nodes modifier whose input "Lift" a simple-expression driver reads from the joint (works with scripts off,
  nothing in Python while playing). A roller curtain the same way ("FR door roll").

A change of the workshop (``update``) moves a door's sub-assembly and empties and writes its meshes again – the
objects, the joints, their names and values, keys and lead-motion rows stay. Only a change of what the door IS (its
kind, a gate's style, one leaf ↔ two) makes it again. A size change moves an empty, never a joint's axis.
"""

from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import build, joints
from . import maker_workshop as MW
from ..core import workshop as W
from ..core import workshop_doors as D

COLLECTION = "FR workshop doors"
COL_TAG = "fr_ws_doors_col"         # on a scene's doors collection (task 0699: one per scene, found in that scene)
ROOT_TAG = "fr_ws_doors"            # on the doors' model root
JOINT_TAG = "fr_ws_door_joint"      # on a door joint's motion empty: "o1/leaf 1" (its opening and the model's key)
DOOR_TAG = "fr_ws_door"             # on a door's sub-assembly: its opening id
KEY_TAG = "fr_ws_door_key"          # on its empties and parts: "o1/hinge 1", "o1/leaf 1"
SHAPE_TAG = "fr_ws_door_shape"      # on a door's sub-assembly: what the door is (kind/style/leaves) – a change remakes it
MOD = "FR door"
ROOT_NAME = "Workshop doors"


# ----------------------------------------------------------------------------------------------------------------------
# finding (never a walk over the scene: through the doors' own collection)
# ----------------------------------------------------------------------------------------------------------------------

def collection(scene, make: bool = True):
    """The scene's own doors collection (task 0699, review 0666 B 0622a-1: found by name in the file, a second scene's
    workshop got none of its doors). Looked for among the scene's top collections only – a few, never a walk."""
    for col in scene.collection.children:
        if col.get(COL_TAG) or (col.name == COLLECTION and col.library is None):
            return col
    if not make:
        return None
    col = bpy.data.collections.new(COLLECTION)
    col[COL_TAG] = True
    scene.collection.children.link(col)
    return col


def root(scene, make: bool = True):
    col = collection(scene, make)
    if col is None:
        return None
    for ob in col.objects:
        if ob.get(ROOT_TAG):
            return ob
    if not make:
        return None
    from . import clash
    r = bpy.data.objects.new(ROOT_NAME, None)
    r.empty_display_type = "PLAIN_AXES"
    r.empty_display_size = 0.3
    col.objects.link(r)
    _mark(r, "assembly", "fr-ws-doors", ROOT_NAME)
    r[build.PROP_ROOT] = True
    r[build.PROP_UID_SCOPE] = ""
    r[ROOT_TAG] = True
    clash.leave_out(r)                                           # scenery, like the workshop (0620 Q5)
    return r


def objects(scene, oid: str) -> dict:
    """{"door": its sub-assembly, "hinge 1": …, "leaf 1": …} of the door in opening ``oid``."""
    col = collection(scene, make=False)
    out = {}
    if col is None:
        return out
    for ob in col.objects:
        if ob.get(DOOR_TAG) == oid:
            out["door"] = ob
        k = ob.get(KEY_TAG, "")
        if k.startswith(oid + "/"):
            out[k.split("/", 1)[1]] = ob
    return out


def doors(scene) -> list:
    col = collection(scene, make=False)
    return [] if col is None else [ob for ob in col.objects if DOOR_TAG in ob]


def joint_names(scene, oid: str) -> dict:
    """{joint key: the joint's name} of a door (the joints know their members / bases, not the door)."""
    have = objects(scene, oid)
    out = {}
    for j in scene.fresing.joints:
        for key, ob in have.items():
            if ob is not None and (j.frame is not None and j.frame.parent is ob or ob in joints.members(j)):
                out.setdefault(key, j.name)
    return out


_LEADS = ("leaf 1", "bar", "lift", "gate")      # a door's joint the user moves: it is named after the door


def door_joints(scene, oid: str) -> dict:
    """{the model's joint key: joint name} of the door in opening ``oid`` – "" for the joint the user moves (a pair's
    leaf 1, a roller's bar …), "leaf 2" …  for the others. Read from the tags on the joints' motion empties (task
    0699); a door made before 0699 has none: its lead joint by ``joint``, the others by their parts."""
    out = {}
    pre = oid + "/"
    for j in scene.fresing.joints:
        tag = j.motion.get(JOINT_TAG, "") if j.motion is not None else ""
        if tag.startswith(pre):
            k = tag[len(pre):]
            out["" if k in _LEADS else k] = j.name
    if out:
        return out
    lead = joint(scene, oid)
    for key, name in joint_names(scene, oid).items():
        if lead is not None and name == lead.name:
            out[""] = name
        elif key in ("leaf 2", "hinge 2"):
            out["leaf 2"] = name
    return out


def joint(scene, oid: str, key: str = ""):
    """The door's (first) joint: the one the user moves (a pair's leaf 1)."""
    names = joint_names(scene, oid)
    for k in (key, "leaf 1", "bar", "track", "carrier", "hinge 1"):
        if k and k in names:
            return joints.find(scene, names[k])
    return None


# ----------------------------------------------------------------------------------------------------------------------
# objects
# ----------------------------------------------------------------------------------------------------------------------

def _mark(ob, kind: str, uid: str, name: str) -> None:
    ob[build.PROP_KIND] = kind
    ob[build.PROP_UID] = uid
    ob[build.PROP_NAME] = name
    ob[build.PROP_INSTANCE] = ""
    ob[build.PROP_COLOR] = ""
    ob[build.PROP_CAD_MATERIAL] = ""
    ob.lock_location = ob.lock_rotation = ob.lock_scale = (True,) * 3


def _set_place(ob, m: Matrix) -> None:
    """An app-made empty's place under its parent – with its CAD and rest basis, so it is never "moved by hand"."""
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = m
    for k in (build.PROP_CAD_BASIS, build.PROP_REST_BASIS):
        build.set_mat(ob, k, m)


def _empty(col, parent, name: str, uid: str, key: str):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = "PLAIN_AXES"
    ob.empty_display_size = 0.05
    col.objects.link(ob)
    _mark(ob, "assembly", uid, name)
    ob[build.PROP_LOCKED] = True
    ob[KEY_TAG] = key
    ob.parent = parent
    return ob


def _write(ob, piece: D.Piece) -> None:
    MW.write_mesh(ob.data, piece.part)
    for name, values in piece.attrs.items():
        a = ob.data.attributes.get(name) or ob.data.attributes.new(name, "FLOAT", "POINT")
        a.data.foreach_set("value", np.asarray(values, np.float32))
    ob.data.update()


def _shape(o: W.Opening) -> str:
    """What the door IS: its kind, a gate's style and – where it turns or runs the joint the other way (a single
    leaf's hinge side, a sliding gate's run) – its hand. Another shape = the door is made again."""
    d = D.door_of(o)
    style = d.style if d.kind == "gate" else ""
    hand = d.hand if d.kind == "door" or (d.kind == "gate" and d.style == "sliding") else ""
    return f"{d.kind}/{style}/{hand}"


CHOICES = {"hand": D.HANDS, "style": D.STYLES, "hood": D.HOODS}     # + "swing" (degrees, 30 … 180)


def set_choices(scene, oid: str, **choices) -> None:
    """A door's choices (``hand``, ``style``, ``swing``, ``hood``) into its opening's ``more`` – one workshop change
    (0622b's page fields call it). The door follows: a new hinge side or gate style makes it again, a new swing angle
    changes its limits, a roller's hood its still frame. Refused in words: a choice it does not have, a value outside
    its list, an opening that does not open."""
    def edit(ws):
        o = ws.opening(oid)
        if not D.opens(o):
            raise W.WorkshopError(f"The {D.words(o.kind).lower()} {oid} does not open.")
        more = dict(o.more or {})
        for k, v in choices.items():
            if k == "swing":
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not 30.0 <= v <= 180.0:
                    raise W.WorkshopError("A door opens to between 30° and 180°.")
                v = float(v)
            elif k not in CHOICES:
                raise W.WorkshopError(f"A door has no choice \"{k}\".")
            elif v not in CHOICES[k]:
                raise W.WorkshopError(f"A door's {k} is one of: {', '.join(CHOICES[k])}.")
            more[k] = v
        o.more = more
    MW._change(scene, edit, opening=oid)


# ----------------------------------------------------------------------------------------------------------------------
# the nodes that move a curtain / a row of panels from the joint's value
# ----------------------------------------------------------------------------------------------------------------------

def _math(nodes, links, op, a, b=None):
    n = nodes.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = float(v)
        else:
            links.new(v, n.inputs[i])
    return n.outputs[0]


def _group(kind: str):
    """The node group "FR door roll" / "FR door panels" (made once per file). Inputs: Lift (the joint's value, by a
    driver) and the door's numbers."""
    name = "FR door roll" if kind == "roll" else "FR door panels"
    g = bpy.data.node_groups.get(name)
    if g is not None:
        return g
    from . import maker_cleanup
    g = bpy.data.node_groups.new(name, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    names = ("Lift", "Guide", "Core", "Layer", "AxleY", "AxleZ") if kind == "roll" else ("Lift", "Rise", "Radius", "Pitch")
    for n in names:
        g.interface.new_socket(n, in_out="INPUT", socket_type="NodeSocketFloat")
    N, L = g.nodes, g.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    pos = N.new("GeometryNodeInputPosition")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(pos.outputs[0], sep.inputs[0])
    x, y, z = sep.outputs
    comb = N.new("ShaderNodeCombineXYZ")
    setp = N.new("GeometryNodeSetPosition")
    L.new(gi.outputs["Geometry"], setp.inputs["Geometry"])
    L.new(setp.outputs[0], go.inputs["Geometry"])
    L.new(comb.outputs[0], setp.inputs["Position"])
    L.new(x, comb.inputs[0])
    if kind == "roll":                                          # core.workshop_doors.curtain_point, node for node
        _roll(N, L, gi, y, z, comb)
        return maker_cleanup.made(g, "workshop")
    att = N.new("GeometryNodeInputNamedAttribute")
    att.data_type = "FLOAT"
    att.inputs["Name"].default_value = "fr_s0"
    s0 = att.outputs["Attribute"]
    rise, rad, pitch = gi.outputs["Rise"], gi.outputs["Radius"], gi.outputs["Pitch"]

    def point(s):                                               # core.workshop_doors.track_point
        u = _math(N, L, "MAXIMUM", _math(N, L, "MINIMUM", _math(N, L, "DIVIDE", _math(N, L, "SUBTRACT", s, rise), rad),
                                         math.pi / 2), 0.0)
        pz = _math(N, L, "ADD", _math(N, L, "MINIMUM", s, rise), _math(N, L, "MULTIPLY", rad, _math(N, L, "SINE", u)))
        quarter = _math(N, L, "MULTIPLY", rad, math.pi / 2)
        level = _math(N, L, "MAXIMUM", _math(N, L, "SUBTRACT", _math(N, L, "SUBTRACT", s, rise), quarter), 0.0)
        py = _math(N, L, "ADD", _math(N, L, "MULTIPLY", rad, _math(N, L, "SUBTRACT", 1.0, _math(N, L, "COSINE", u))),
                   level)
        return py, pz

    sb = _math(N, L, "ADD", s0, gi.outputs["Lift"])
    yb, zb = point(sb)

    def chord(x):
        py, pz = point(x)
        dy, dz = _math(N, L, "SUBTRACT", py, yb), _math(N, L, "SUBTRACT", pz, zb)
        return _math(N, L, "SQRT", _math(N, L, "ADD", _math(N, L, "MULTIPLY", dy, dy), _math(N, L, "MULTIPLY", dz, dz)))

    # the upper roller one panel (a chord) away: a fixed-point step + secant steps (core.workshop_doors.panel_place)
    s1 = _math(N, L, "ADD", sb, pitch)
    c1 = chord(s1)
    s2 = _math(N, L, "ADD", s1, _math(N, L, "SUBTRACT", pitch, c1))
    c2 = chord(s2)
    for _ in range(D.CHORD_STEPS):
        step = _math(N, L, "DIVIDE", _math(N, L, "MULTIPLY", _math(N, L, "SUBTRACT", pitch, c2),
                                           _math(N, L, "SUBTRACT", s2, s1)), _math(N, L, "SUBTRACT", c2, c1))
        s1, c1, s2 = s2, c2, _math(N, L, "ADD", s2, step)
        c2 = chord(s2)
    yt, zt = point(s2)
    dy, dz = _math(N, L, "SUBTRACT", yt, yb), _math(N, L, "SUBTRACT", zt, zb)
    ln = _math(N, L, "SQRT", _math(N, L, "ADD", _math(N, L, "MULTIPLY", dy, dy), _math(N, L, "MULTIPLY", dz, dz)))
    dy, dz = _math(N, L, "DIVIDE", dy, ln), _math(N, L, "DIVIDE", dz, ln)
    u = _math(N, L, "SUBTRACT", z, s0)                          # along the panel from its lower edge
    w = y                                                       # across it (the panel's thickness)
    ny = _math(N, L, "ADD", yb, _math(N, L, "ADD", _math(N, L, "MULTIPLY", u, dy), _math(N, L, "MULTIPLY", w, dz)))
    nz = _math(N, L, "ADD", zb, _math(N, L, "SUBTRACT", _math(N, L, "MULTIPLY", u, dz), _math(N, L, "MULTIPLY", w, dy)))
    L.new(ny, comb.inputs[1])
    L.new(nz, comb.inputs[2])
    return maker_cleanup.made(g, "workshop")


def _roll(N, L, gi, w, m, comb) -> None:
    """The winding curtain (``core.workshop_doors.curtain_point``): in the guides, on the free run, on the roll."""
    lift, G, core, layer = gi.outputs["Lift"], gi.outputs["Guide"], gi.outputs["Core"], gi.outputs["Layer"]
    ay, az = gi.outputs["AxleY"], gi.outputs["AxleZ"]
    M = lambda op, a, b=None: _math(N, L, op, a, b)              # noqa: E731
    two_pi = 2.0 * math.pi

    def theta(a):
        root = M("SQRT", M("ADD", M("MULTIPLY", core, core), M("DIVIDE", M("MULTIPLY", layer, M("MAXIMUM", a, 0.0)),
                                                                 math.pi)))
        return M("DIVIDE", M("MULTIPLY", M("SUBTRACT", root, core), two_pi), layer)

    def radius(t):
        return M("ADD", core, M("DIVIDE", M("MULTIPLY", layer, t), two_pi))

    vy, vz = M("MULTIPLY", ay, -1.0), M("SUBTRACT", G, az)
    d = M("SQRT", M("ADD", M("MULTIPLY", vy, vy), M("MULTIPLY", vz, vz)))
    base = M("ARCTAN2", vz, vy)

    def span(r):
        ln = M("SQRT", M("MAXIMUM", M("SUBTRACT", M("MULTIPLY", d, d), M("MULTIPLY", r, r)), 0.0))
        return ln, M("SUBTRACT", base, M("ARCCOSINE", M("MINIMUM", M("DIVIDE", r, d), 1.0)))

    s0, _ = span(core)
    on = lift
    for _ in range(2):                                          # core.workshop_doors.wound
        on = M("MAXIMUM", M("SUBTRACT", M("ADD", lift, s0), span(radius(theta(on)))[0]), 0.0)
    tw = theta(on)
    rw = radius(tw)
    sp, pt = span(rw)
    ty, tz = M("ADD", ay, M("MULTIPLY", rw, M("COSINE", pt))), M("ADD", az, M("MULTIPLY", rw, M("SINE", pt)))
    dy, dz = M("DIVIDE", ty, sp), M("DIVIDE", M("SUBTRACT", tz, G), sp)
    mm = M("ADD", m, lift)
    k = M("SUBTRACT", mm, G)
    # the free run
    fy = M("ADD", M("MULTIPLY", dy, k), M("MULTIPLY", dz, w))
    fz = M("SUBTRACT", M("ADD", G, M("MULTIPLY", dz, k)), M("MULTIPLY", dy, w))
    # on the roll
    t = theta(M("SUBTRACT", on, M("SUBTRACT", k, sp)))
    r = M("SUBTRACT", radius(t), w)
    phi = M("SUBTRACT", pt, M("SUBTRACT", tw, t))
    ry, rz = M("ADD", ay, M("MULTIPLY", r, M("COSINE", phi))), M("ADD", az, M("MULTIPLY", r, M("SINE", phi)))
    # pick: 0/1 masks (no branch in a field)
    in_run, on_roll = M("GREATER_THAN", mm, G), M("GREATER_THAN", k, sp)

    def pick(a, b, c):
        return M("ADD", a, M("ADD", M("MULTIPLY", in_run, M("SUBTRACT", b, a)), M("MULTIPLY", on_roll, M("SUBTRACT", c, b))))

    L.new(pick(w, fy, ry), comb.inputs[1])
    L.new(pick(mm, fz, rz), comb.inputs[2])


def _inputs(g) -> dict:
    return {it.name: it.identifier for it in g.interface.items_tree
            if getattr(it, "in_out", "") == "INPUT" and it.socket_type == "NodeSocketFloat"}


def _nodes(ob, piece: D.Piece, numbers: dict) -> None:
    g = _group(piece.travel)
    mod = ob.modifiers.get(MOD) or ob.modifiers.new(MOD, "NODES")
    if mod.node_group is not g:
        mod.node_group = g
    ins = _inputs(g)
    for name, value in numbers.items():
        key = "".join(p.capitalize() for p in name.split("_"))
        if key in ins:
            getattr(mod.properties.inputs, ins[key]).value = float(value)


def _drive(ob, j) -> None:
    """The modifier's Lift = the joint's value (a simple expression: no Python, scripts may be off)."""
    ins = _inputs(ob.modifiers[MOD].node_group)
    path = f'modifiers["{MOD}"].properties.inputs.{ins["Lift"]}.value'
    try:
        ob.driver_remove(path)
    except TypeError:
        pass
    joints._scripted(ob.driver_add(path), j.motion, joints.expression(1.0, 0.0))


# ----------------------------------------------------------------------------------------------------------------------
# the hook
# ----------------------------------------------------------------------------------------------------------------------

class Hook:
    """``maker_workshop.LEAF_HOOKS`` entry."""

    @staticmethod
    def claims(ws, o) -> bool:
        return D.opens(o)

    @staticmethod
    def make(scene, ws, oid, coll=None):
        have = objects(scene, oid)
        if have.get("door") is not None:
            if have["door"].get(SHAPE_TAG) == _shape(ws.opening(oid)):
                return Hook.update(scene, ws, oid)
            return _again(scene, ws, oid)
        return make(scene, ws, oid, now=False)

    @staticmethod
    def update(scene, ws, oid):
        return update(scene, ws, oid)

    @staticmethod
    def remove(scene, oid):
        return remove(scene, oid)


HOOK = Hook()


PENDING: dict = {}                  # scene name -> [(door, model, have, open, joint names, opening id)]: joints to make
KEPT: dict = {}                     # scene name -> joint names a door made again takes back (couplings refreshed)


def _again(scene, ws, oid):
    """What the door IS changed (kind, gate style, hand): it is made again – its joints keep their names (task 0699,
    review 0666 B 0622c-1: an animation step, a coupling or a CNC axis naming the old joint was left behind), and a
    joint that followed it follows the new one."""
    kept = door_joints(scene, oid)
    remove(scene, oid, keep=set(kept.values()))
    KEPT.setdefault(scene.name, set()).update(kept.values())
    return make(scene, ws, oid, now=False, names=kept)


def make(scene, ws: W.Workshop, oid: str, now: bool = True, names: dict | None = None):
    """Hang a new door in opening ``oid`` (its joints at the opening's ``open``). Returns its sub-assembly.
    ``now=False`` (the hook): only the objects – the joints of every door made in one change are made together by
    ``finish`` (0620's ``AFTER``), in one joint batch: one scene update for all of them. ``names`` ({"" or a joint
    key: name}, ``door_joints``): the names its joints take – a door made again keeps its joints' names."""
    o = ws.opening(oid)
    spec = W.opening_spec(ws, oid)
    d = D.door_of(o)
    m = D.model(spec, d)
    r = root(scene)
    col = collection(scene)
    name = f"{D.words(o.kind)} {oid}"
    door = _empty(col, r, name, f"fr-ws-doors/{oid}", oid + "/door")
    del door[KEY_TAG]
    door[DOOR_TAG] = oid
    door[SHAPE_TAG] = _shape(o)
    door.empty_display_size = 0.2
    _set_place(door, Matrix(D.frame(spec)))
    have = {"": door}
    for e in m.empties:
        ob = _empty(col, have.get(e.on, door), f"{name} {e.key}", f"fr-ws-doors/{oid}/{e.key}", f"{oid}/{e.key}")
        _set_place(ob, Matrix.Translation(Vector(e.at)))
        have[e.key] = ob
    for p in m.pieces:
        me = bpy.data.meshes.new(f"FR door {oid} {p.key}")
        ob = bpy.data.objects.new(f"{name} {p.words.lower()}", me)
        col.objects.link(ob)
        _mark(ob, "part", f"fr-ws-doors/{oid}/{p.key}", f"{name} {p.words.lower()}")
        ob[KEY_TAG] = f"{oid}/{p.key}"
        ob.parent = have.get(p.on, door)
        _set_place(ob, Matrix.Identity(4))
        _write(ob, p)
        if p.travel:
            _nodes(ob, p, m.nodes)
        have["piece " + p.key] = ob
    PENDING.setdefault(scene.name, []).append((name, m, have, o.open, dict(names or {}), oid))
    if now:
        finish(scene)
    return door


def _missing(scene, ws) -> None:
    """Task 0699 (review 0666 B 0622a-4): every opening that opens has its door – a workshop from before 0622a (still
    leaves, no doors) lost every door its first change did not touch, and a door taken away by hand never came back.
    A door whose opening no longer opens (or is gone) goes."""
    if ws is None:
        return
    from . import maker_far
    want = {o.id for o in ws.openings if D.opens(o)} - maker_far.still(scene)      # task 0820c: drawn, not hung
    have = {door[DOOR_TAG] for door in doors(scene)}
    pending = {t[5] for t in PENDING.get(scene.name, ())}
    for oid in sorted(have - want):
        try:
            remove(scene, oid)
        except Exception:  # noqa: BLE001 – a door's fault never stops the building
            pass
    for oid in sorted(want - have - pending):
        try:
            make(scene, ws, oid, now=False)
        except Exception:  # noqa: BLE001
            pass


def finish(scene, ws=None, names=None) -> None:
    """The joints of the doors made since the last call, in ONE joint batch (one scene update at its end, task
    0093 / 0532a). Their new objects are told to the batch as made in it, so their places are worked out from their
    parents (no update first: an update after new objects costs ~1.5 s at 25,000 objects – 0498). First the doors a
    claimed opening lacks are made (``_missing``); last the couplings on the joints a door made again took back."""
    _missing(scene, ws)
    MW.empty_bin()
    todo = PENDING.pop(scene.name, [])
    kept = KEPT.pop(scene.name, set())
    if not todo:
        if kept:                                   # (a door made again that failed: its followers go free)
            joints.refresh_couplings(scene, names=kept)
        # Only making a door (below) or removing the last one (remove) changes the roots.
        # Counting here filled a missing Structure list even for a yard (1006i).
        return
    r = root(scene, make=False)
    fresh = [r] + [ob for t in todo for ob in t[2].values()]
    made: dict = {}
    with joints._batch(scene, objs=[]):
        joints.batch_made(scene, fresh)
        for name, m, have, _o, keep, oid in todo:
            door = have[""]
            F = joints.world_of(scene, door)
            for jd in m.joints:
                base = have.get(jd.base, door)
                moves = [have["piece " + jd.moves]] if jd.moves else []
                lead = jd.key in _LEADS
                jname = keep.get("" if lead else jd.key) or (name if lead else f"{name} {jd.key}")
                j = joints.create(scene, jd.kind, moves, F @ Vector(jd.origin), F.to_3x3() @ Vector(jd.direction),
                                  name=jname, base=base, ref=base, allow_empty=not moves, stack=False)
                jname = j.name
                j = joints.find(scene, jname)
                j.motion[JOINT_TAG] = f"{oid}/{jd.key}"
                j.use_limits = True
                if jd.kind == "ROTATE":
                    j.rot_min, j.rot_max = jd.limits
                else:
                    j.slide_min, j.slide_max = jd.limits
                made[(name, jd.key)] = jname
            for jd in m.joints:
                if jd.follows:
                    joints.set_follows(scene, joints.find(scene, made[(name, jd.key)]), made[(name, jd.follows)],
                                       ratio=1.0)
        if kept:                                   # the joints that followed a door made again follow it again
            joints.refresh_couplings(scene, names=kept, update=False)
        for name, m, have, _o, _k, _i in todo:     # the curtains' / panels' drivers inside the batch: their new
            top = next(jd for jd in m.joints if not jd.follows)    # relations go in with its one update (task 0699:
            lead = joints.find(scene, made[(name, top.key)])       # after it, a second rebuild – 1.7 s at 25k)
            for p in m.pieces:
                if p.travel:
                    _drive(have["piece " + p.key], lead)
    for name, m, have, opened, _k, _i in todo:
        top = next(jd for jd in m.joints if not jd.follows)
        joints.set_value(joints.find(scene, made[(name, top.key)]), min(max(opened, 0.0), 1.0) * top.travel)
    _count(scene)


def _count(scene) -> None:
    """Task 0746: the doors' root is a model – ``model_count`` and the list follow when it came or went."""
    from . import tree
    tree.count_models(scene)


def update(scene, ws: W.Workshop, oid: str):
    """The opening moved / got another size / its wall moved: the door follows – objects, joints and values kept."""
    have = objects(scene, oid)
    door = have.get("door")
    o = ws.opening(oid)
    if door is None:
        return make(scene, ws, oid, now=False)
    if door.get(SHAPE_TAG) != _shape(o):
        return _again(scene, ws, oid)
    spec = W.opening_spec(ws, oid)
    m = D.model(spec, D.door_of(o))
    _set_place(door, Matrix(D.frame(spec)))
    for e in m.empties:
        ob = have.get(e.key)
        if ob is not None:
            _set_place(ob, Matrix.Translation(Vector(e.at)))
    for p in m.pieces:
        ob = have.get(p.key)
        if ob is None:
            continue
        _write(ob, p)
        if p.travel:
            _nodes(ob, p, m.nodes)
    names = joint_names(scene, oid)
    for jd in m.joints:
        j = joints.find(scene, names.get(jd.moves or jd.base, ""))
        if j is None:
            continue
        v = joints.get_value(j)
        if jd.kind == "ROTATE":
            j.rot_min, j.rot_max = jd.limits
        else:
            j.slide_min, j.slide_max = jd.limits
        if not jd.follows:
            joints.set_value(joints.find(scene, j.name), min(max(v, jd.limits[0]), jd.limits[1]))
    return door


def remove(scene, oid: str, keep=()) -> None:
    """Take a door out: its joints in one pass (``joints.remove_many``: its parts go with them, so no CAD pose and no
    scene update – task 0699, review 0666 A 11), then its objects. ``keep``: joint names a door made again takes back
    at once (the joints that follow them stay coupled)."""
    have = objects(scene, oid)
    names = set(door_joints(scene, oid).values()) | set(joint_names(scene, oid).values())
    joints.remove_many(scene, sorted(names), gone=list(have.values()), keep=keep)
    obs = list(objects(scene, oid).values())
    col = collection(scene, make=False)
    last = col is not None and not any(DOOR_TAG in ob and ob.get(DOOR_TAG) != oid for ob in col.objects)
    if last:
        obs = list(col.objects)                    # the last door: the root and the collection go too
    meshes = {ob.data for ob in obs if ob.type == "MESH" and ob.data is not None and ob.data.users == 1}
    MW.throw_away(obs + list(meshes))              # one call (one by one: ~25 ms an object beside 25,000)
    if last:
        bpy.data.collections.remove(col)
        _count(scene)


def open_all(scene, name: str = "Open the doors", seconds: float = 8.0):
    """A lead motion that opens every door, one after the other."""
    from . import lead_motions
    from ..core import lead_motions as lm_core
    ds = doors(scene)
    rows = []
    n = max(1, len(ds))
    for i, door in enumerate(sorted(ds, key=lambda ob: ob[DOOR_TAG])):
        j = joint(scene, door[DOOR_TAG])
        if j is None:
            continue
        lo, hi = joints.limits(j)
        a, b = 100.0 * i / (n + 1), 100.0 * (i + 2) / (n + 1)
        rows.append(lm_core.Row(j.name, lo, hi if j.kind == "SLIDE" else math.radians(90.0), a, b, "SMOOTH", 1))
    return lead_motions.add(scene, name, rows, seconds=seconds, description="The workshop's doors open.")


# ----------------------------------------------------------------------------------------------------------------------
# the tour and the PC check (task 0622d)
# ----------------------------------------------------------------------------------------------------------------------

TEST_DOORS = {"o1": "roller", "o2": "door", "o3": "sectional", "o4": "door", "o10": "door", "o14": "roller",
              "o15": "double"}           # the doors of study 0571's example workshop (``core.workshop.example``)


def set_up_test(scene) -> dict:
    """The tour stop's and the PC check's doors (task 0622d): study 0571's two-room example workshop (two roller
    doors, a sectional, a double door, three personnel doors) round the model, the model placed in the hall's middle,
    and the lead motion "Open the doors" (0622c). Returns the times in s and the lead motion."""
    import time
    from . import maker_doors_motion
    t0 = time.perf_counter()
    MW.new_from(scene, W.example())
    made = time.perf_counter() - t0
    x, y = MW.room_middle(scene)
    MW.place_machine(scene, x, y)
    bpy.context.view_layer.update()
    lm, _ = maker_doors_motion.open_doors(scene)
    return {"made": made, "lead_motion": lm}


def _local(ob) -> np.ndarray:
    """An object's points as drawn now (after its nodes), in its own coordinates."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    ev.to_mesh_clear()
    return v.reshape(-1, 3).astype(float)


def _rest(ob) -> np.ndarray:
    v = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", v)
    return v.reshape(-1, 3).astype(float)


def _turn(axis, angle: float) -> np.ndarray:
    return np.array(Matrix.Rotation(angle, 3, Vector(axis)), float)


def check_places(scene) -> dict:
    """Every door's parts where the core model (``core.workshop_doors``) puts them at its joints' values NOW: a
    hinged leaf turned about its hinge, a slide moved along its way, a roller curtain's rows in the guides or wound on
    the roll (``curtain_point``), a sectional's panels on their track (``panel_place``). Returns {"worst": m,
    "doors": n, "joints": n, "per": {opening id: worst m}, "top_panel": (lowest z, highest z) of the sectional's top
    panel or None}. Raises with a plain reason when a door is missing its parts or joint."""
    ws = MW.get(scene)
    if ws is None:
        raise RuntimeError("there is no workshop in the project")
    bpy.context.view_layer.update()
    per, top = {}, None
    names = set()
    for door in doors(scene):
        oid = door[DOOR_TAG]
        o = ws.opening(oid)
        spec = W.opening_spec(ws, oid)
        m = D.model(spec, D.door_of(o))
        have = objects(scene, oid)
        F = np.array(have["door"].matrix_world, float)
        at = {e.key: e for e in m.empties}
        worst = 0.0
        lead = joint(scene, oid)
        if lead is None:
            raise RuntimeError(f"the door in opening {oid} has no joint")
        for p in m.pieces:
            ob = have.get(p.key)
            if ob is None:
                raise RuntimeError(f"the door in opening {oid} has no {p.key}")
            if p.travel:
                lift = joints.get_value(lead)
                v, r = _local(ob), _rest(ob)
                if len(v) != len(r):
                    raise RuntimeError(f"the {p.key} of opening {oid} lost points")
                if p.travel == "roll":
                    c = D.coil(spec)
                    want = np.array([D.curtain_point(float(r[i, 2]), float(r[i, 1]), lift, c) for i in range(len(r))])
                else:
                    s0 = np.empty(len(ob.data.vertices), np.float32)
                    ob.data.attributes["fr_s0"].data.foreach_get("value", s0)
                    nd = m.nodes
                    want = []
                    for i in range(len(r)):
                        (yb, zb), (dy, dz) = D.panel_place(float(s0[i]), lift, nd["pitch"], nd["rise"], nd["radius"])
                        u, w = r[i, 2] - s0[i], r[i, 1]
                        want.append((yb + u * dy + w * dz, zb + u * dz - w * dy))
                    want = np.array(want)
                    hi = s0 >= s0.max() - 1e-6
                    top = (float(v[hi, 2].min()), float(v[hi, 2].max()))
                worst = max(worst, float(np.abs(v[:, 1:] - want).max()), float(np.abs(v[:, 0] - r[:, 0]).max()))
                names.add(lead.name)
                continue
            chain, on = [], p.on
            while on:
                chain.append(at[on].at)
                on = at[on].on
            off = np.sum(np.array(chain, float), axis=0) if chain else np.zeros(3)
            pts = _rest(ob) + off                                    # in the door's frame, closed
            cj = next((j for j in m.joints if j.moves == p.key), None)
            if cj is not None:
                j = next((j for j in scene.fresing.joints if ob in joints.members(j)), None)
                if j is None:
                    raise RuntimeError(f"no joint moves the {p.key} of opening {oid}")
                names.add(j.name)
                val = joints.get_value(j)
                o3 = np.array(cj.origin, float)
                if cj.kind == "ROTATE":
                    pts = (pts - o3) @ _turn(cj.direction, val).T + o3
                else:
                    pts = pts + np.array(cj.direction, float) * val
            want = pts @ F[:3, :3].T + F[:3, 3]
            W4 = np.array(ob.matrix_world, float)
            got = _rest(ob) @ W4[:3, :3].T + W4[:3, 3]
            worst = max(worst, float(np.abs(got - want).max()))
        per[oid] = worst
    return {"worst": max(per.values(), default=0.0), "doors": len(per), "joints": len(scene.fresing.joints),
            "named": len(names), "per": per, "top_panel": top}


def test_camera(scene, name: str = "Workshop doors"):
    """A camera outside the example workshop's front wall at eye height: its roller door, personnel door and sectional
    door in one picture (study 0571's example: the front wall from (0, 0) to (40, 0))."""
    from . import cameras
    cam = cameras.add_camera(scene, "ISO", 22.0, name)
    eye, aim = Vector((20.0, -22.0, 3.0)), Vector((20.0, 1.0, 3.0))
    mm = (aim - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    mm.translation = eye
    cam.rotation_mode = "XYZ"
    cam.matrix_world = mm
    return cam


def register() -> None:
    if HOOK not in MW.LEAF_HOOKS:
        MW.LEAF_HOOKS.append(HOOK)
    if finish not in MW.AFTER:
        from . import maker_cranes                     # right behind the cranes (task 0860b: one update for both)
        MW.AFTER.insert(MW.AFTER.index(maker_cranes.sync) + 1 if maker_cranes.sync in MW.AFTER else 0, finish)
    if D.problems not in MW.PROBLEMS:
        MW.PROBLEMS.append(D.problems)


def unregister() -> None:
    if HOOK in MW.LEAF_HOOKS:
        MW.LEAF_HOOKS.remove(HOOK)
    if finish in MW.AFTER:
        MW.AFTER.remove(finish)
    if D.problems in MW.PROBLEMS:
        MW.PROBLEMS.remove(D.problems)
    PENDING.clear()
    KEPT.clear()
