"""The loose things of a workshop in the scene (task 0860d): one ordinary object per row of ``ws.more["things"]``
(``core/workshop_things.py`` has the shapes and the rows' rules; hand-over note ``tasks/0860/THINGS-API.md``).

- The objects lie in a collection of their own, "FR workshop things", each a prop (``fr_prop`` = "THING"): click, drag over the
  floor (0797), turn, Shift+D, delete. Never a model's part: out of the clash check, the part tree and the sorting.
- **What stands there counts.** ``current(scene)`` = the rows as the objects stand now: an object that was not touched
  gives its row back unchanged; one that was moved, turned, scaled or copied gives a row with ``hand``; a deleted one gives
  none. ``maker_workshop.copy`` fills them in before every change, so every change of the workshop – and a saved one – has
  them. Nothing is written while the user drags: the settings follow at the next change (or ``take_over``).
- ``after`` (in ``maker_workshop.AFTER``) makes the objects agree with the rows: only what differs is written, meshes are
  shared by kind, look and size, both levels of detail in one mesh (``fr_lod``, the props' own modifier).
- A rack's goods are instances: points in its mesh, ``core.workshop_things.LOADS`` pallets of goods for all racks.
"""

from __future__ import annotations

import hashlib
import json
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from ..core import surroundings as S
from ..core import workshop as W
from ..core import workshop_things as T
from . import close_up
from . import maker_workshop as MW
from . import props_scale as PS
from . import surroundings as sur

COLLECTION = "FR workshop things"
STAMP = "fr_ws_things"                     # on the collection: what the rows were when the objects were made (JSON)
TAG = "fr_ws_thing"                        # on an object: {"row": its row, "at": its place as it was put, "own": its name}
PROP = "THING"                          # its ``fr_prop``: a prop like the others (drag, select), not of the library
MESH = "fr_ws_thing_mesh"
LOAD_ATTR, TURN_ATTR = "fr_load", "fr_load_turn"
GOODS_MOD = GOODS_GROUP = "FR rack goods"
SHAPES_VERSION = 2                      # raise it when a shape changes
MAT_VERSION = 2
TREE_VERSION = 1
NEAR = 0.002                            # m, and the same as a turn: less is "not moved"


# ------------------------------------------------------------------------------------------------------- materials

def _jitter(t, socket, amount):
    """A colour a little lighter or darker per object (two cabinets of one colour never are quite the same)."""
    rnd = t.node("ShaderNodeObjectInfo").outputs["Random"]
    v = sur._ramp(t, rnd, 1.0 - amount, 1.0 + amount, 0.0, 1.0)
    h = t.node("ShaderNodeHueSaturation")
    t.link(v, h.inputs["Value"])
    if isinstance(socket, tuple):
        h.inputs["Color"].default_value = (*socket[:3], 1.0)
    else:
        t.link(socket, h.inputs["Color"])
    return h.outputs["Color"]


def _pale(t, colour, fac):
    """Bleached by the light: less colour, a little lighter."""
    h = t.node("ShaderNodeHueSaturation", Color=colour)
    t.link(sur._ramp(t, fac, 1.0, 0.72, 0.0, 1.0), h.inputs["Saturation"])
    t.link(sur._ramp(t, fac, 1.0, 1.18, 0.0, 1.0), h.inputs["Value"])
    return h.outputs["Color"]


def _own_place(t):
    """Object coordinates, another corner of the pattern for every object."""
    rnd = t.node("ShaderNodeObjectInfo").outputs["Random"]
    far = t.node("ShaderNodeVectorMath", _operation="SCALE")
    far.inputs[0].default_value = (37.0, 91.0, 0.0)
    t.link(rnd, far.inputs["Scale"])
    add = t.node("ShaderNodeVectorMath", _operation="ADD")
    t.link(t.node("ShaderNodeTexCoord").outputs["Object"], add.inputs[0])
    t.link(far.outputs["Vector"], add.inputs[1])
    return add.outputs["Vector"]


def _island(t, a, b):
    """A number from a to b that differs per piece of the mesh (a box, a board)."""
    return sur._ramp(t, t.node("ShaderNodeNewGeometry").outputs["Random Per Island"], a, b, 0.0, 1.0)


def _shade(t, colour, fac):
    h = t.node("ShaderNodeHueSaturation")
    t.link(fac, h.inputs["Value"])
    if isinstance(colour, tuple):
        h.inputs["Color"].default_value = (*colour[:3], 1.0)
    else:
        t.link(colour, h.inputs["Color"])
    return h.outputs["Color"]


def _colour(c) -> tuple:
    return tuple(sur._ral(c))[:3] if isinstance(c, str) else tuple(PS._lin(c))[:3]


def _mix(t, fac, a, b):
    m = t.node("ShaderNodeMixShader")
    if isinstance(fac, float):
        m.inputs[0].default_value = fac
    else:
        t.link(fac, m.inputs[0])
    t.link(a, m.inputs[1])
    t.link(b, m.inputs[2])
    return m.outputs[0]


def _make_material(key: str, mat) -> None:
    how, colour, rough, wear = T.MATS[key]
    c, t = _colour(colour), sur._NT(mat)
    from .close_mesh import FRESH, wear_group
    worn = t.node("ShaderNodeGroup", _node_tree=wear_group()).outputs         # how worn: never fixed in here (0 = brand new)

    def by(fac, key):
        n = t.node("ShaderNodeMath", _operation="MULTIPLY", _use_clamp=True)
        for i, v in enumerate((fac, worn[key])):
            t.link(v, n.inputs[i])
        return n.outputs[0]

    def dusty(col, k=0.30):
        z = t.node("ShaderNodeSeparateXYZ", Vector=t.node("ShaderNodeNewGeometry").outputs["Normal"]).outputs["Z"]
        return sur._mix_color(t, by(sur._ramp(t, z, 0.0, k, 0.55, 1.0), "dust"), col, (0.33, 0.30, 0.26))

    mat.diffuse_color = (*c, 0.45 if how in ("film", "curtain") else 1.0)
    if how == "paint":
        co = _own_place(t)
        n = sur._noise(t, 2.6, 3.0, 0.5, co)
        col = _jitter(t, _shade(t, c, sur._ramp(t, n, 0.94, 1.06)), 0.10)
        spots = sur._noise(t, 17.0, 6.0, 0.72, co)
        col = sur._mix_color(t, by(sur._ramp(t, spots, 0.0, 0.85, 0.72 - 0.10 * wear, 0.79 - 0.06 * wear), "paint"), col, PS._lin((0.30, 0.22, 0.18)))
        z = t.node("ShaderNodeSeparateXYZ", Vector=t.node("ShaderNodeTexCoord").outputs["Object"]).outputs["Z"]
        col = dusty(sur._mix_color(t, by(sur._ramp(t, z, 0.30 * wear, 0.0, 0.0, 0.5), "dirt"), col, PS._lin((0.24, 0.22, 0.19))))
        col = _pale(t, col, by(sur._ramp(t, n, 0.6, 1.0), "faded"))
        shader = sur._principled(t, col, sur._ramp(t, n, rough * 0.85, rough * 1.25), normal=sur._bump(t, n, 0.03, 0.01))
    elif how == "metal":
        co = _own_place(t)
        n = sur._noise(t, 5.0, 5.0, 0.6, co)
        col = _shade(t, sur._mix_color(t, by(sur._ramp(t, n, 0.45 * wear, 0.0), "dirt"), c, tuple(0.45 * x for x in c)), _island(t, 0.88, 1.08))
        if wear > 0.5:                                               # mill scale with a breath of rust
            col = sur._mix_color(t, by(sur._ramp(t, sur._noise(t, 3.1, 6.0, 0.7, co), 0.0, 0.6, 0.55, 0.75), "rust"), col, PS._lin((0.33, 0.20, 0.13)))
        shader = sur._principled(t, col, sur._ramp(t, n, rough * 0.75, min(1.0, rough * 1.35)), 1.0 if wear < 0.5 else 0.75)
    elif how == "wood":
        vm = t.node("ShaderNodeVectorMath", _operation="MULTIPLY", Vector=_own_place(t))
        vm.inputs[1].default_value = (1.6, 22.0, 22.0)
        n = sur._noise(t, 1.6, 5.0, 0.6, vm.outputs["Vector"])
        if key == "wood_old":                                        # (its colour is that of years: fresh at 0)
            c = sur._mix_color(t, by(sur._ramp(t, n, 1.0, 1.6), "faded"), FRESH, c)
        col = _jitter(t, _shade(t, _shade(t, c, sur._ramp(t, n, 0.80, 1.12)), _island(t, 0.86, 1.08)), 0.10)
        if wear > 0.4:
            col = sur._mix_color(t, by(sur._ramp(t, sur._noise(t, 6.0, 6.0, 0.7, _own_place(t)), 0.0, 0.7, 0.55, 0.8), "dirt"), col, PS._lin((0.22, 0.17, 0.12)))
        shader = sur._principled(t, dusty(col, 0.2), rough, normal=sur._bump(t, n, 0.15, 0.003))
    elif how == "card":
        n = sur._noise(t, 3.0, 3.0, 0.5, _own_place(t))
        col = _jitter(t, _shade(t, _shade(t, c, sur._ramp(t, n, 0.95, 1.04)), _island(t, 0.84, 1.10)), 0.10)
        shader = sur._principled(t, col, rough)
    elif how == "chips":
        v = t.node("ShaderNodeTexVoronoi", Scale=70.0, Vector=_own_place(t))
        col = _shade(t, c, sur._ramp(t, v.outputs["Distance"], 1.25, 0.25, 0.0, 0.8))
        shader = sur._principled(t, col, rough, 0.9, normal=sur._bump(t, v.outputs["Distance"], 1.0, 0.03))
    elif how == "cloth":
        n = sur._noise(t, 4.0, 5.0, 0.6, _own_place(t))
        col = _jitter(t, _shade(t, _shade(t, c, sur._ramp(t, n, 0.85, 1.1)), _island(t, 0.92, 1.05)), 0.08)
        shader = sur._principled(t, col, rough, normal=sur._bump(t, n, 0.35, 0.02))
    elif how == "film":
        n = sur._noise(t, 7.0, 4.0, 0.65, _own_place(t))
        shine = sur._principled(t, c, rough, normal=sur._bump(t, n, 0.7, 0.03))
        shader = _mix(t, sur._ramp(t, n, 0.16, 0.42), t.node("ShaderNodeBsdfTransparent").outputs[0], shine)
    elif how == "curtain":
        through = t.node("ShaderNodeBsdfTransparent")
        through.inputs[0].default_value = (*[min(1.0, x * 1.05 + 0.01) for x in c], 1.0)
        glow = t.node("ShaderNodeBsdfTranslucent")
        glow.inputs[0].default_value = (*c, 1.0)
        body = _mix(t, 0.45, glow.outputs[0], sur._principled(t, c, rough))
        shader = _mix(t, 0.5, through.outputs[0], body)
    elif how == "glow":
        p = t.node("ShaderNodeBsdfPrincipled")
        p.inputs["Base Color"].default_value = (0.02, 0.02, 0.025, 1.0)
        p.inputs["Roughness"].default_value = rough
        p.inputs["Emission Color"].default_value = (*c, 1.0)
        p.inputs["Emission Strength"].default_value = 0.9
        shader = p.outputs["BSDF"]
    else:
        n = sur._noise(t, 6.0, 3.0, 0.5, _own_place(t))
        shader = sur._principled(t, sur._mix_color(t, by(sur._ramp(t, n, 0.6 * wear, 0.0), "dirt"), c, tuple(0.3 * x for x in c)), rough)
    sur._output(t, shader, cutaway=False)


def material(key: str):
    if key not in T.MATS:
        return PS.material(key)                                      # the props' own (bottles, tank, trolley)
    name = "FR_thing " + key
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.library is None and mat.get("fr_ws_thing_mat") == MAT_VERSION:
        return mat
    if mat is None or mat.library is not None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    _make_material(key, mat)
    mat["fr_ws_thing_mat"] = MAT_VERSION
    mat["fr_env"] = key
    return mat


# ---------------------------------------------------------------------------------------------------------- meshes

def _kept(name: str, key: str):
    me = bpy.data.meshes.get(name)
    return me if me is not None and me.library is None and me.get(MESH) == key else None


_CORNERS = np.array(((-1, -1), (1, -1), (1, 1), (-1, 1)), float)
_EIGHT = np.asarray(sur._BOX_FACES, np.int64)


def _frames(p0, p1):
    """``surroundings._frame`` for many bars at once."""
    a = p1 - p0
    n = np.linalg.norm(a, axis=1, keepdims=True)
    a = np.where(n > 1e-9, a / np.maximum(n, 1e-12), (0.0, 0.0, 1.0))
    up = np.where(np.abs(a[:, 2:3]) < 0.9, (0.0, 0.0, 1.0), (1.0, 0.0, 0.0))
    side = np.cross(a, up)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    return side, np.cross(a, side)


def _add_all(m, shapes: list, index: dict) -> None:
    """``_Mesh.shape`` for all of them, the boxes, bars and tubes in one go each (a long rack has thousands)."""
    boxes = [s for s in shapes if type(s) is S.Box]
    beams = [s for s in shapes if type(s) is S.Beam]
    if boxes:
        v = np.array([(b.x, b.y, b.z, b.sx, b.sy, b.sz, b.rot) for b in boxes], float)
        x, y = _CORNERS[None, :, 0] * v[:, 3:4] / 2, _CORNERS[None, :, 1] * v[:, 4:5] / 2
        c, s = np.cos(v[:, 6:7]), np.sin(v[:, 6:7])
        flat = np.stack([v[:, 0:1] + x * c - y * s, v[:, 1:2] + x * s + y * c, np.broadcast_to(v[:, 2:3], x.shape)], axis=2)
        top = flat + v[:, None, 5:6] * np.array((0.0, 0.0, 1.0))
        _blocks(m, np.concatenate([flat, top], axis=1), [index[b.mat] for b in boxes])
    if beams:
        p0, p1 = np.array([b.p0 for b in beams], float), np.array([b.p1 for b in beams], float)
        side, u = _frames(p0, p1)
        w, h = (np.array([getattr(b, k) for b in beams], float)[:, None, None] / 2 for k in ("w", "h"))
        ring = side[:, None, :] * _CORNERS[None, :, 0:1] * w + u[:, None, :] * _CORNERS[None, :, 1:2] * h
        _blocks(m, np.concatenate([p0[:, None] + ring, p1[:, None] + ring], axis=1), [index[b.mat] for b in beams])
    for n in sorted({max(3, s.seg) for s in shapes if type(s) is S.Tube}):
        tubes = [s for s in shapes if type(s) is S.Tube and max(3, s.seg) == n]
        p0, p1 = np.array([t.p0 for t in tubes], float), np.array([t.p1 for t in tubes], float)
        side, u = _frames(p0, p1)
        ang = np.linspace(0, 2 * math.pi, n, endpoint=False)[None, :, None]
        ring = (np.cos(ang) * side[:, None] + np.sin(ang) * u[:, None]) * np.array([t.r for t in tubes])[:, None, None]
        base = m.n + 2 * n * np.arange(len(tubes))[:, None, None]
        i = np.arange(n)
        walls = np.stack([i, (i + 1) % n, n + (i + 1) % n, n + i], axis=1)
        ends = np.array([range(n - 1, -1, -1), range(n, 2 * n)])
        which = np.array([index[t.mat] for t in tubes])
        for f, smooth in ((walls, True), (ends, False)):
            m.faces.append((f[None] + base).reshape(-1, f.shape[1]))
            m.mats.extend(np.repeat(which, len(f)).tolist())
            m.smooth.extend([smooth] * (len(f) * len(tubes)))
        m.verts.append(np.concatenate([p0[:, None] + ring, p1[:, None] + ring], axis=1).reshape(-1, 3))
        m.n += 2 * n * len(tubes)
    for s in shapes:
        if type(s) not in (S.Box, S.Beam, S.Tube):
            m.shape(s, index[s.mat])


def _blocks(m, pts, which: list) -> None:
    m.faces.append((_EIGHT[None] + m.n + 8 * np.arange(len(pts))[:, None, None]).reshape(-1, 4))
    m.mats.extend(np.repeat(which, 6).tolist())
    m.smooth.extend([False] * (6 * len(pts)))
    m.verts.append(pts.reshape(-1, 3))
    m.n += 8 * len(pts)


def _write(name: str, key: str, levels: list, points: list | None = None):
    """A mesh of ``levels`` = [(1 near / 2 far, shapes)], and a rack's goods as loose points."""
    mats = sorted({sh.mat for _lv, shapes in levels for sh in shapes})
    index, m, lods = {k: i for i, k in enumerate(mats)}, sur._Mesh(), []
    for lv, shapes in levels:
        n = len(m.mats)
        _add_all(m, shapes, index)
        lods += [lv] * (len(m.mats) - n)
    steel = m.n
    if points:
        m._add([p[:3] for p in points], [], 0)
    me = m.to_mesh(name)
    if len(levels) > 1:                                              # (one level: the detail modifier leaves it alone)
        me.attributes.new(PS.LOD_ATTR, "INT", "FACE").data.foreach_set("value", np.asarray(lods, np.int32))
    if points is not None:
        which, turn = np.full(m.n, -1, np.int32), np.zeros(m.n, np.float32)
        which[steel:] = [p[4] for p in points]
        turn[steel:] = [p[3] for p in points]
        me.attributes.new(LOAD_ATTR, "INT", "POINT").data.foreach_set("value", which)
        me.attributes.new(TURN_ATTR, "FLOAT", "POINT").data.foreach_set("value", turn)
        # its steel is one piece, so a picture can exchange it alone
        me.attributes.new(close_up.PIECE, "INT", "FACE").data.foreach_set("value", np.ones(len(m.mats), np.int32))
    for k in mats:
        me.materials.append(material(k))
    me[MESH] = key
    return me


def _look(ws, q: dict, n: int) -> int:
    if "look" in q or q["kind"] != "workbench":
        return T.look_of(q, n)
    return T.look_of(q, n, T.board_fits(ws, q))


def _key(q: dict, look: int) -> str:
    size = [round(q[k], 3) for k in ("length", "depth", "height")]
    more = [int(q["levels"]), round(float(q.get("load", 0.7)), 3)] if q["kind"] == "racking" else []
    return json.dumps([SHAPES_VERSION, q["kind"], look, *size, *more])


def mesh_for(q: dict, look: int):
    key = _key(q, look)
    name = f"FR workshop thing {q['kind']} {hashlib.sha256(key.encode()).hexdigest()[:8]}"
    me = _kept(name, key)
    if me is not None:
        return me
    lv = int(q.get("levels") or 0)
    a = (q["kind"], look, q["length"], q["depth"], q["height"])
    if q["kind"] == "racking":                                       # its steel in one level (two cost 1 ms a rack for every
        return _write(name, key, [(1, T.shapes(*a, True, lv))],      # picture while the camera rides), its goods in both
                      T.rack_loads(q["length"], q["depth"], lv, float(q.get("load", 0.7)), look))
    return _write(name, key, [(1, T.shapes(*a, True, lv)), (2, T.shapes(*a, False, lv))])


# ---------------------------------------------------------------------------------------------- close up (task 0918 shows it)

def close_material(key: str):
    from ..core import workshop_things_close as C
    from . import close_mesh as CM
    how, colour, rough, wear = C.spec(key)
    return CM.material("FR_close " + key, how, _colour(colour), rough, wear)


def close_mesh(q: dict, look: int, name: str | None = None):
    """A new mesh of a thing as a photo from 0.5 – 5 m shows it (of racking its steel; its goods: ``close_load``). The
    caller keeps it and throws it away: nothing in the project points at it."""
    from ..core import workshop_things_close as C
    from . import close_mesh as CM
    from ..core import props_detail as P
    prop = {"trolley": "TOOL_TROLLEY"}.get(q["kind"])
    if prop in P.CLOSE:                                              # (the library's prop has one: the same)
        from .close_props import make
        me = make({"kind": prop}, [])
        for i, k in enumerate(P.CLOSE[prop].looks):                  # (its shape, in the looks of this module: they can be new)
            how, colour, rough, wear = C.PROP_LOOKS[k]
            me.materials[i] = CM.material("FR_close prop " + k, how, _colour(colour), rough, wear, True)
        return me
    f = C.form(q["kind"], look, q["length"], q["depth"], q["height"], int(q.get("levels") or 0))
    return CM.mesh(name or f"FR close {q['kind']}", f, close_material)


def close_load(which: int, name: str | None = None):
    """A new mesh of one of the ``T.LOADS`` pallets of goods, close up."""
    from ..core import workshop_things_close as C
    from . import close_mesh as CM
    return CM.mesh(name or f"FR close goods {which:02d}", C.load_form(which), close_material)


def _close_thing(recipe: dict, have):
    q = {"kind": recipe["kind"], "length": recipe["l"], "depth": recipe["d"], "height": recipe["h"], "levels": recipe["levels"]}
    return close_mesh(q, recipe["look"])


def _close_goods(recipe: dict, have):
    return close_load(recipe["which"])


def close_things(ob, near=None) -> list:
    """What of an object has a Close-up form, for ``blender/close_up.py``: the thing as its mesh says it was drawn, and
    every pallet of goods on a rack."""
    Thing = close_up.Thing
    me = ob.data
    try:
        ver, kind, look, ln, dp, hi, *more = json.loads(me.get(MESH, ""))
    except (TypeError, ValueError):
        return []
    if ver != SHAPES_VERSION or kind not in T.KINDS:
        return []
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    recipe = {"kind": kind, "look": look, "l": ln, "d": dp, "h": hi, "levels": more[0] if more else 0}
    if LOAD_ATTR not in me.attributes:
        return [Thing("workshop_thing", recipe, box=np.stack([co.min(0), co.max(0)]), slots=[])]
    which, turn = np.empty(len(co), np.int32), np.empty(len(co), np.float32)
    me.attributes[LOAD_ATTR].data.foreach_get("value", which)
    me.attributes[TURN_ATTR].data.foreach_get("value", turn)
    steel = co[which < 0]
    out = [Thing("workshop_thing", recipe, box=np.stack([steel.min(0), steel.max(0)]), piece=1, slots=[])]
    for i in np.flatnonzero(which >= 0):
        c, s = math.cos(turn[i]), math.sin(turn[i])
        M = np.array(((c, -s, 0, co[i][0]), (s, c, 0, co[i][1]), (0, 0, 1, co[i][2]), (0, 0, 0, 1)), float)
        out.append(Thing("workshop_goods", {"which": int(which[i])}, M, np.array(((-0.6, -0.4, 0.0), (0.6, 0.4, 1.0))), instance=True, slots=[]))
    return out


# (modifiers: the goods stay on the rack when only its steel is exchanged)
CLOSE_UP = (close_up.Source("workshop_thing", _close_thing, tag=TAG, things=close_things, modifiers=(GOODS_MOD,)),
            close_up.Source("workshop_goods", _close_goods))


def _load_object(i: int, near: bool):
    """One pallet of goods for the racks: an object outside every scene that the racks' nodes point at."""
    name = f"FR goods {i:02d}" + ("" if near else " far")
    key = f"{SHAPES_VERSION} {name}"
    me = _kept(name, key) or _write(name, key, [(1 if near else 2, T.load_shapes(i, near))])
    ob = bpy.data.objects.get(name)
    if ob is None or ob.library is not None or ob.type != "MESH":
        ob = bpy.data.objects.new(name, me)
    if ob.data is not me:
        ob.data = me
    return ob


GOODS_SET = "FR goods set"


def _goods_set():
    """An object outside every scene whose nodes give all the goods as instances in order (near 0 …, then far): put
    together once, not once per rack. The goods go along as pieces of geometry, so a click on them is a click on the rack."""
    ver = TREE_VERSION * 1000 + SHAPES_VERSION
    ob = bpy.data.objects.get(GOODS_SET)
    ng = bpy.data.node_groups.get(GOODS_SET)
    if ob is not None and ob.library is None and ob.modifiers and ng is not None and ob.modifiers[0].node_group is ng \
            and ng.get("fr_version") == ver:
        return ob
    if ob is None or ob.library is not None:
        ob = bpy.data.objects.new(GOODS_SET, bpy.data.meshes.new(GOODS_SET))
    if ng is None or ng.library is not None:
        ng = bpy.data.node_groups.new(GOODS_SET, "GeometryNodeTree")
    ng.nodes.clear()
    ng.interface.clear()
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    join, out = N.new("GeometryNodeJoinGeometry"), N.new("NodeGroupOutput")
    for i in reversed(range(2 * T.LOADS)):                           # (a multi-input socket shows its newest link first)
        o, one = N.new("GeometryNodeObjectInfo"), N.new("GeometryNodeGeometryToInstance")
        o.inputs["Object"].default_value = _load_object(i % T.LOADS, i < T.LOADS)
        o.location, one.location = (0, -60 * i), (200, -60 * i)
        L.new(o.outputs["Geometry"], one.inputs[0])
        L.new(one.outputs[0], join.inputs[0])
    join.location, out.location = (400, 0), (600, 0)
    L.new(join.outputs[0], out.inputs[0])
    mod = ob.modifiers[0] if ob.modifiers else ob.modifiers.new(GOODS_MOD, "NODES")
    mod.node_group = ng
    ng["fr_version"] = ver
    return ob


def goods_group():
    """The racks' nodes: a pallet of goods on every point, the light form beyond the props' distance."""
    ng = bpy.data.node_groups.get(GOODS_GROUP)
    ver = TREE_VERSION * 1000 + SHAPES_VERSION
    if ng is not None and ng.library is None and ng.get("fr_version") == ver:
        return ng
    if ng is None or ng.library is not None:
        ng = bpy.data.node_groups.new(GOODS_GROUP, "GeometryNodeTree")
    ng.nodes.clear()
    ng.interface.clear()
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    s = ng.interface.new_socket("Mode", in_out="INPUT", socket_type="NodeSocketInt")
    s.min_value, s.max_value = 0, 2
    ng.interface.new_socket("Distance", in_out="INPUT", socket_type="NodeSocketFloat").default_value = 30.0
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links

    def new(kind, **kw):
        n = N.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        n.location = (170 * (len(N) % 12), -170 * (len(N) // 12))
        return n

    def compare(a, op, b, kind="INT"):
        c = new("FunctionNodeCompare", data_type=kind, operation=op)
        L.new(a, c.inputs["A"])
        if isinstance(b, (int, float)):
            c.inputs["B"].default_value = b
        else:
            L.new(b, c.inputs["B"])
        return c.outputs[0]

    def attr(name, kind):
        a = new("GeometryNodeInputNamedAttribute", data_type=kind)
        a.inputs["Name"].default_value = name
        return a.outputs["Attribute"]
    gin, gout = new("NodeGroupInput"), new("NodeGroupOutput")
    cam, info = new("GeometryNodeInputActiveCamera"), new("GeometryNodeObjectInfo", transform_space="RELATIVE")
    L.new(cam.outputs[0], info.inputs["Object"])
    away = new("ShaderNodeVectorMath", operation="DISTANCE")
    L.new(info.outputs["Location"], away.inputs[0])
    L.new(new("GeometryNodeInputPosition").outputs[0], away.inputs[1])
    far = compare(away.outputs["Value"], "GREATER_THAN", gin.outputs["Distance"], "FLOAT")
    auto = new("FunctionNodeBooleanMath", operation="AND")
    L.new(compare(gin.outputs["Mode"], "EQUAL", 0), auto.inputs[0])
    L.new(far, auto.inputs[1])
    light = new("FunctionNodeBooleanMath", operation="OR")
    L.new(compare(gin.outputs["Mode"], "EQUAL", 2), light.inputs[0])
    L.new(auto.outputs[0], light.inputs[1])
    add = new("ShaderNodeMath", operation="MULTIPLY_ADD")            # a far form's number = its near one's + LOADS
    L.new(light.outputs[0], add.inputs[0])
    add.inputs[1].default_value = float(T.LOADS)
    L.new(attr(LOAD_ATTR, "INT"), add.inputs[2])
    goods = new("GeometryNodeObjectInfo")
    goods.inputs["Object"].default_value = _goods_set()
    turn = new("ShaderNodeCombineXYZ")
    L.new(attr(TURN_ATTR, "FLOAT"), turn.inputs["Z"])
    inst = new("GeometryNodeInstanceOnPoints")
    L.new(gin.outputs["Geometry"], inst.inputs["Points"])            # (the steel is passed on as it is: no copy a frame)
    L.new(compare(attr(LOAD_ATTR, "INT"), "GREATER_EQUAL", 0), inst.inputs["Selection"])
    L.new(goods.outputs["Geometry"], inst.inputs["Instance"])
    inst.inputs["Pick Instance"].default_value = True
    L.new(add.outputs[0], inst.inputs["Instance Index"])
    L.new(turn.outputs[0], inst.inputs["Rotation"])
    both = new("GeometryNodeJoinGeometry")
    L.new(gin.outputs["Geometry"], both.inputs[0])
    L.new(inst.outputs[0], both.inputs[0])
    L.new(both.outputs[0], gout.inputs[0])
    ng["fr_version"] = ver
    return ng


def ensure_modifiers(ob, scene) -> None:
    """Near or far as the scene's props ("Detail", "Light beyond"), and a rack's goods."""
    # A generated row can keep its id but change kind. A previous form before
    # the goods modifier loses the rack's point mask and every vertex gets a load.
    rack = LOAD_ATTR in ob.data.attributes
    wrong = PS.MODIFIER if rack else GOODS_MOD
    if wrong in ob.modifiers:
        if close_up.MODIFIER in ob.modifiers:
            close_up.drop()
        ob.modifiers.remove(ob.modifiers[wrong])
    if not rack:
        PS.ensure_modifier(ob, scene)
        return
    mod = ob.modifiers.get(GOODS_MOD) or ob.modifiers.new(GOODS_MOD, "NODES")
    ng = goods_group()
    if mod.node_group is not ng:
        mod.node_group = ng
    PS._set(mod, ng, "Mode", PS.MODES.get(scene.fresing.props_detail, 0))
    PS._set(mod, ng, "Distance", float(scene.fresing.props_far))


# --------------------------------------------------------------------------------------------- objects and their rows

def collection(scene):
    """The things' own collection, or None."""
    for c in scene.collection.children:
        if STAMP in c:
            return c
    for c in scene.collection.children_recursive:                    # the user put it under another one
        if STAMP in c:
            return c
    return None


def _make_collection(scene):
    c = bpy.data.collections.new(COLLECTION)
    c[STAMP] = "{}"
    scene.collection.children.link(c)
    return c


def _record(ob) -> dict | None:
    try:
        d = json.loads(ob.get(TAG, ""))
        return d if isinstance(d, dict) and T.rows(_Holder([d["row"]])) and len(d["at"]) == 16 else None
    except (TypeError, ValueError, KeyError):
        return None


class _Holder:                                                       # what ``T.rows`` reads: the rows alone
    def __init__(self, rows):
        self.more = {T.KEY: rows}


def objects(scene) -> list:
    """The things that stand in the workshop."""
    c = collection(scene)
    return [ob for ob in c.objects if TAG in ob] if c is not None else []


def is_thing(ob) -> bool:
    return ob is not None and TAG in ob


def _digest(rows) -> str:
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()[:16]


def _stamp(ws) -> dict:
    from ..core import workshop_presets as P
    try:
        mid = [round(v, 3) for v in P.main_room_middle(ws)]
    except Exception:  # noqa: BLE001 – a workshop without a room
        mid = [0.0, 0.0]
    more = ws.more if isinstance(ws.more, dict) else {}
    return {"rows": _digest(more.get(T.KEY)), "made": "generated" in more, "mid": mid, "from": str(more.get("source_key") or "")}


def _was(coll) -> dict:
    try:
        d = json.loads(coll.get(STAMP, "{}"))
        return d if isinstance(d, dict) else {}
    except (TypeError, ValueError):
        return {}


def _levels(ws) -> list:
    """[(outline, floor height)] of the rooms."""
    frames = W.room_frames(ws)
    return [(frames[r.id].outline, W.room_level(ws, r.id)) for r in ws.rooms if r.id in frames]


def _floor(levels, x, y):
    return next((z for poly, z in levels if W._point_in(poly, x, y)), None)


def _place(ob) -> Matrix:
    """Where it stands now – also right after it was set, before Blender has worked it out."""
    return ob.matrix_basis.copy() if ob.parent is None and not ob.constraints else ob.matrix_world.copy()


def matrix(q: dict, levels, n: int) -> Matrix:
    """Where a row stands in the world."""
    a, dx, dy = T.slack(q, n)
    z = _floor(levels, q["x"], q["y"])
    if z is None:
        z = q["z"] if T._num(q.get("z")) else (levels[0][1] if levels else 0.0)
        z += 0.0 if T._num(q.get("z")) else MW.FLOOR_LIFT
    else:
        z += MW.FLOOR_LIFT + (q["up"] if T._num(q.get("up")) else 0.0)
    m = Matrix.Rotation(math.radians(q["turn"] + a), 4, "Z")
    lean = q.get("tilt")
    if isinstance(lean, list) and len(lean) == 3 and all(T._num(v) for v in lean):
        v = Vector(lean)
        if v.length > 1e-9:
            m = Matrix.Rotation(v.length, 4, v.normalized()) @ m
    size = q.get("size")
    if isinstance(size, list) and len(size) == 3 and all(T._num(v) and abs(v) > 1e-6 for v in size):
        m = m @ Matrix.Diagonal((*size, 1.0))
    m.translation = (q["x"] + dx, q["y"] + dy, z)
    return m


def _same_place(a, b) -> bool:
    return all(abs(p - q) < (NEAR if i % 4 == 3 else 0.0005) for i, (p, q) in enumerate(zip(a, b)))


def _flat(m) -> list:
    return [round(v, 6) for r in m for v in r]


def _row_of(q: dict, look: int, m: Matrix, levels) -> dict:
    """The row of a thing the user moved: its place read from the object."""
    loc, rot, size = m.decompose()
    twist = Quaternion((rot.w, 0.0, 0.0, rot.z))
    twist = twist.normalized() if twist.magnitude > 1e-6 else Quaternion()
    lean = rot @ twist.inverted()
    out = {k: v for k, v in q.items() if k not in ("up", "z", "tilt", "size", "in")}
    out.update(x=round(loc.x, 6), y=round(loc.y, 6), turn=round(math.degrees(2 * math.atan2(twist.z, twist.w)) % 360.0, 6),
               look=look, hand=True)
    z = _floor(levels, loc.x, loc.y)
    if z is None:
        out["z"] = round(loc.z, 6)
    else:
        out["in"] = True
        up = loc.z - z - MW.FLOOR_LIFT
        if abs(up) > 0.003:
            out["up"] = round(up, 6)
    axis, angle = lean.to_axis_angle()
    if angle > math.pi:
        axis, angle = -axis, 2 * math.pi - angle
    if angle > math.radians(0.1):
        out["tilt"] = [round(v * angle, 6) for v in axis]
    if any(abs(v - 1.0) > 0.002 for v in size):
        out["size"] = [round(v, 6) for v in size]
    return out


def current(scene, ws=None) -> list:
    """``ws.more["things"]`` as the things stand in the scene now (``ws``: the stored workshop). A new list; an untouched
    row in it is equal to the stored one. **Ask this, not the stored rows**, before anything reads or changes them."""
    ws = ws or MW.get(scene)
    if ws is None:
        return []
    stored = ws.more.get(T.KEY) if isinstance(ws.more, dict) else None
    stored = stored if isinstance(stored, list) else []
    coll = collection(scene)
    if coll is None or _was(coll).get("rows") != _digest(ws.more.get(T.KEY)):
        return [dict(q) if isinstance(q, dict) else q for q in stored]          # the objects are not made from these
    return _gather(coll, stored, _levels(ws))


def _gather(coll, stored: list, levels) -> list:
    drawn = {q["id"] for q in T.rows(_Holder(stored))}
    of: dict = {}
    for ob in coll.objects:
        d = _record(ob) if TAG in ob else None
        if d is not None:
            m = _place(ob)
            of.setdefault(d["row"]["id"], []).append((ob.name != d.get("own"), not _same_place(_flat(m), d["at"]), ob.name, d, m))
    out, extra, ids = [], [], {q["id"] for q in stored if isinstance(q, dict) and isinstance(q.get("id"), str)}
    for q in stored:
        qid = q.get("id") if isinstance(q, dict) else None
        if qid not in drawn:
            out.append(dict(q) if isinstance(q, dict) else q)        # a row this version cannot draw stays as it is
            continue
        for k, (_copy, moved, _name, d, m) in enumerate(sorted(of.pop(qid, []), key=lambda v: v[:3])):
            row = _row_of(d["row"], d["look"], m, levels) if moved or k else dict(d["row"])
            if k:
                row["id"] = T.free_id(ids)
                extra.append(row)
            else:
                out.append(row)
    for left in of.values():                                         # pasted in from elsewhere
        for _copy, _moved, _name, d, m in left:
            row = _row_of(d["row"], d["look"], m, levels)
            row["id"] = T.free_id(ids)
            extra.append(row)
    return out + extra


def _set_rows(ws, rows: list) -> bool:
    if ws.more.get(T.KEY, []) == rows:
        return False
    ws.more[T.KEY] = rows
    return True


def fill(scene, ws) -> None:
    """``maker_workshop.copy``: the copy about to be changed holds the things as they stand."""
    if T.KEY in ws.more or collection(scene) is not None:
        _set_rows(ws, current(scene))


def take_over(scene) -> bool:
    """Store the rows as the things stand now (before a save to a file, a page that shows them). True = something had
    changed. No object is touched."""
    ws = MW.get(scene)
    if ws is None or MW.locked(scene):
        return False
    ws = MW.copy(scene)
    if ws.more.get(T.KEY) == MW.get(scene).more.get(T.KEY):
        return False
    MW.put(scene, ws)
    _sync(scene, ws)
    return True


def after(scene, ws, names) -> None:
    """``maker_workshop.AFTER``: the things agree with the workshop just built. When the rows are the ones the objects
    were made from, the objects win (Rebuild all keeps what was moved); else the rows win – and in a workshop that was
    made again at its place, what the user had put down stays (``core.workshop_things.carried``)."""
    if ws is None:
        remove_all(scene)
        return
    coll = collection(scene)
    rows = ws.more.get(T.KEY) if isinstance(ws.more.get(T.KEY), list) else []
    if coll is None and not rows:
        return
    if coll is not None:
        was, now = _was(coll), _stamp(ws)
        if was.get("rows") == now["rows"]:
            new = _gather(coll, rows, _levels(ws))
        elif (was.get("made") and now["made"] and was.get("from") == now["from"]
              and math.dist(was.get("mid", (1e9, 1e9)), now["mid"]) < 1.0):
            new = T.carried(rows, [q for q in _gather(coll, _rows_there(coll), _levels(ws)) if q.get("hand")])
        else:
            new = rows
        if _set_rows(ws, new):
            MW.put(scene, ws)
    _sync(scene, ws)


def _rows_there(coll) -> list:
    out = {}
    for ob in coll.objects:
        d = _record(ob) if TAG in ob else None
        if d is not None:
            out.setdefault(d["row"]["id"], d["row"])
    return list(out.values())


def _sync(scene, ws) -> None:
    """Make, move and remove objects until they are the rows."""
    rows, n = T.rows(ws), T.number(ws)
    coll = collection(scene)
    if coll is None and rows:
        coll = _make_collection(scene)
    if coll is None:
        return
    levels, have, spare = _levels(ws), {}, []
    for ob in list(coll.objects):
        if TAG not in ob:
            continue
        d = _record(ob)
        if d is None:
            spare.append(ob)
            continue
        have.setdefault(d["row"]["id"], []).append((ob.name != d.get("own"), ob.name, ob, d))
    old = {}
    for qid, obs in have.items():
        obs.sort(key=lambda v: v[:2])
        old[qid] = obs[0][2:]
        spare += [v[2] for v in obs[1:]]
    ids = {q["id"] for q in rows}
    spare += [ob for qid, (ob, _d) in old.items() if qid not in ids]
    if spare:
        bpy.data.batch_remove(spare)
    for q in rows:
        ob, d = old.get(q["id"], (None, None))
        look = _look(ws, q, n)
        me, m = mesh_for(q, look), matrix(q, levels, n)
        if ob is None:
            ob = bpy.data.objects.new(f"{T.KINDS[q['kind']].words} {q['id'][1:]}", me)
            ob[sur.PROP_TAG] = PROP
            ob.matrix_basis = m
            ensure_modifiers(ob, scene)
            coll.objects.link(ob)
        else:
            if ob.data is not me:
                if close_up.MODIFIER in ob.modifiers:
                    close_up.drop()
                ob.data = me
                ensure_modifiers(ob, scene)
            if not _same_place(_flat(_place(ob)), _flat(m)):
                if ob.parent is None:
                    ob.matrix_basis = m
                else:
                    ob.matrix_world = m
        text = json.dumps({"row": q, "look": look, "at": _flat(m), "own": ob.name}, sort_keys=True)
        if ob.get(TAG) != text:
            from . import condition
            from ..core import condition as CO
            ob[TAG] = text
            if CO.START not in ob:
                condition.begins(ob)
            condition.dress(scene, [ob])
    text = json.dumps(_stamp(ws), sort_keys=True)
    if coll.get(STAMP) != text:
        coll[STAMP] = text
    _tidy()


def _tidy() -> None:
    """The meshes no thing uses any more go."""
    left = [me for me in bpy.data.meshes if me.users == 0 and me.library is None and me.name.startswith("FR workshop thing ") and MESH in me]
    if left:
        bpy.data.batch_remove(left)


def remove_all(scene) -> None:
    coll = collection(scene)
    if coll is None:
        return
    mine = [ob for ob in coll.objects if TAG in ob]
    for ob in list(coll.objects):                                    # what the user put into it stays in the scene
        if TAG not in ob and ob.name not in scene.collection.objects:
            scene.collection.objects.link(ob)
    if mine:
        bpy.data.batch_remove(mine)
    bpy.data.collections.remove(coll)
    _tidy()


def add(scene, kind: str, x: float, y: float, turn: float = 0.0, look: int = 0):
    """Put one more thing of ``kind`` on the floor at (x, y) – any of ``T.KINDS``. Returns its object."""
    if kind not in T.KINDS or MW.locked(scene):
        return None
    ws = MW.copy(scene)
    rows = list(ws.more.get(T.KEY) or [])
    ln, dp, hi = T.KINDS[kind].size
    qid = T.free_id({q["id"] for q in rows if isinstance(q, dict) and isinstance(q.get("id"), str)})
    q = {"id": qid, "kind": kind, "x": float(x), "y": float(y), "turn": float(turn) % 360.0, "length": ln, "depth": dp,
         "height": hi, "hand": True, "look": int(look)}
    if kind == "racking":
        q.update(levels=3, load=0.7)
    if any(W._point_in(p, x, y) for p, _z in _levels(ws)):
        q["in"] = True
    ws.more[T.KEY] = rows + [q]
    MW.put(scene, ws)
    _sync(scene, ws)
    return next((ob for ob in objects(scene) if (_record(ob) or {}).get("row", {}).get("id") == qid), None)


def apply_detail(scene) -> None:
    """The props' Detail setting changed (``props_scale.apply_detail``)."""
    for ob in objects(scene):
        ensure_modifiers(ob, scene)


# ------------------------------------------------------------------------------------------------------ web 3D page

def web_objects(scene) -> list:
    return objects(scene)


def web_left_out(scene) -> list:
    return ["the goods on the racks"] if any(LOAD_ATTR in ob.data.attributes and ob.visible_get() for ob in objects(scene)) else []


WEB_PARTS = web_objects
WEB_LEFT = web_left_out


def register():
    if after not in MW.AFTER:
        MW.AFTER.append(after)
    if T.problems not in MW.PROBLEMS:
        MW.PROBLEMS.append(T.problems)


def unregister():
    if after in MW.AFTER:
        MW.AFTER.remove(after)
    if T.problems in MW.PROBLEMS:
        MW.PROBLEMS.remove(T.problems)
