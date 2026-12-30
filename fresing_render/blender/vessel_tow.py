"""A vessel in tow (task 0843c): what a drive's ``extra["tow"] = {"uid": the towed vessel, "line": metres}`` makes of the film. The towed
one has no drive of her own: her way comes from the tug's (``core/manoeuvres.tow``), as a ``drive_sea.Way`` that ``vessel_sail``
keys like any other. The tow line is one object, "FR tow line <tug>": two points, each hooked to the empty its vessel follows, and
nodes that let it hang by what is slack and sweep a tube along it – no Python per frame.
"""

from __future__ import annotations

import hashlib
import json
import math
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Matrix

from ..core import manoeuvres as M
from ..core import vessel_kinds as VK
from ..core import vessel_track as VT
from . import drive as DR
from . import drive_sea as SEA
from . import vessel_sail as VS

TOW = "tow"
TAG = "fr_tow_line"                # on the line's object: the tug's uid
NAME = "FR tow line "
SPEED = 6.0 * VT.KNOT              # what a tug makes with a barge (core/vessel_kinds "BARGE")
THICK = 0.06                       # m: half of the line's thickness
DEEP = 6.0                         # m: it never hangs deeper than this under its ends' height


def of(item) -> tuple | None:
    """(uid of the towed vessel, line m) of a drive, or None."""
    try:
        t = DR.read(item).extra.get(TOW)
        uid, line = str(t["uid"]), float(t["line"])
    except (ValueError, TypeError, KeyError, AttributeError):
        return None
    return (uid, line) if uid and math.isfinite(line) and line > 0.0 else None


def take(scene, tug, other):
    """``other``'s model is a vessel that can be towed from now on -> her ``FRShip``. ValueError in words when she cannot be."""
    from . import build
    root = build.model_root_of(other) if other is not None and other.get(build.PROP_KIND) else None
    if root is None:
        raise ValueError("Only an imported model can be towed: click the barge")
    sh = SEA.vessel_of(scene, root)
    if sh is not None and sh.uid == tug.uid:
        raise ValueError("That is part of the tug herself: click the barge")
    if sh is not None:
        if any((q := SEA.ship_of(scene, it)) is not None and q.uid == sh.uid for it in DR.items(scene)):
            raise ValueError(f"'{sh.name}' drives herself: remove her own drive first, then she can be towed")
        t = next((t for it in DR.items(scene) if SEA.ship_of(scene, it) is not None and (t := of(it)) is not None and t[0] == tug.uid), None)
        if t is not None:
            raise ValueError(f"'{tug.name}' is in tow herself")
        return sh
    sh = VS.add(scene, [root])
    k = VK.BY_KEY["BARGE"]
    sh.kind = k.key
    sh.roll_period = min(max(k.roll_setting, 5.0), 25.0)
    return sh


def let_go(scene, item) -> None:
    """The tow ends: the barge stays where she lies."""
    from dataclasses import replace
    d = DR.read(item)
    DR.write(scene, item, replace(d, extra={k: v for k, v in d.extra.items() if k != TOW}))
    refresh(scene)


def set_line(scene, item, line: float) -> None:
    from dataclasses import replace
    d = DR.read(item)
    DR.write(scene, item, replace(d, extra={**d.extra, TOW: {**d.extra[TOW], "line": round(max(float(line), 2.0), 2)}}))
    refresh(scene)


# ------------------------------------------------------------------------------------------------- her way in the film

def steps(scene, sh) -> list:
    """[(step, the tug's drive, the tug, line m)] of the film's steps that tow ``sh``."""
    a = SEA.film(scene)
    out = []
    for _a, b, item, tug in SEA._drives(scene, [a] if a is not None else []):
        t = of(item)
        if t is not None and t[0] == sh.uid and tug.uid != sh.uid:
            out.append((b, item, tug, t[1]))
    return out


def key(scene, sh) -> str:
    got = steps(scene, sh)
    if not got:
        return ""
    h = VS.hull(scene, sh)
    where = [round(float(v), 4) for v in (*h.mid, h.psi, h.length)] if h is not None else []
    tugs = {t.uid: SEA.key(scene, t) for _b, _i, t, _l in got}
    return "tow:" + hashlib.md5(json.dumps([sorted(tugs.items()), [round(q[3], 3) for q in got], where]).encode()).hexdigest()


def way(scene, sh) -> tuple:
    """(her ``drive_sea.Way``, "") | (None, why not)."""
    from . import animation
    a = SEA.film(scene)
    if a is None:
        return None, ""
    fps = animation.fps_of(a)
    h = VS.hull(scene, sh)
    if h is None:
        return None, "she has no model on the water"
    flow, (ox, oy) = VS.current(scene), VS._sea_place(scene)
    at = (h.mid.x, h.mid.y, h.psi)
    parts, notes, why = [], [], ""
    for b, item, _tug, line in steps(scene, sh):
        if DR.problem(scene, item, b.drive):
            continue
        try:
            tr, model = DR.track_of(scene, item, fps), DR.model_of(item)
        except (ValueError, RuntimeError) as exc:
            why = str(exc)
            continue
        T = M.tow(np.c_[M.stern(model, tr.x, tr.y, tr.heading)], fps, at, h.length, line, flow)
        n = len(tr)
        at = (float(T.x[-1]), float(T.y[-1]), float(T.heading[-1]))
        x, y = T.x - ox, T.y - oy
        gone = np.r_[0.0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
        t = VT.Track(tr.t, x, y, T.heading, T.u, T.v, T.r, np.gradient(x, 1.0 / fps) if n > 1 else np.zeros(n),
                     np.gradient(y, 1.0 / fps) if n > 1 else np.zeros(n), x, y, gone, np.full(n, math.nan), np.zeros(n))
        f0 = animation.frame_of(a, b.start)
        parts.append(SimpleNamespace(f0=f0, f1=f0 + n - 1, name=item.name, model=None, track=None, way=t, push=None))
        notes += T.notes
    if not parts:
        return None, why
    w = SEA.Way(parts, fps, flow)
    w.notes = notes
    return w, ""


# ------------------------------------------------------------------------------------------------------- the line

def _tree(name: str, metres: float):
    """Nodes: the straight line between the two ends, bent by what is slack, as a tube."""
    from . import flex
    ng = bpy.data.node_groups.get(name) or bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.nodes.clear()
    if not len(ng.interface.items_tree):
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    b = flex._Nodes(ng)

    def math_(op, x, y=None):
        n = b.new("ShaderNodeMath", operation=op)
        for i, v in enumerate((x, y)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = float(v)
            elif v is not None:
                b.link(v, n.inputs[i])
        return n.outputs[0]
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    line = b.new("GeometryNodeMeshToCurve")
    b.link(gin.outputs[0], line.inputs["Mesh"])
    long = b.new("GeometryNodeCurveLength")
    b.link(line.outputs[0], long.inputs[0])
    fine = b.new("GeometryNodeResampleCurve")
    b.link(line.outputs[0], fine.inputs["Curve"])
    fine.inputs["Count"].default_value = 33
    d = long.outputs[0]
    slack = math_("MAXIMUM", math_("SUBTRACT", metres, d), 0.0)
    sag = math_("MINIMUM", math_("SQRT", math_("MULTIPLY", math_("MULTIPLY", slack, d), 0.375)), DEEP)      # a flat arc's
    f = b.new("GeometryNodeSplineParameter").outputs["Factor"]
    bow = math_("MULTIPLY", math_("MULTIPLY", f, math_("SUBTRACT", 1.0, f)), -4.0)
    off = b.new("ShaderNodeCombineXYZ")
    b.link(math_("MULTIPLY", bow, sag), off.inputs["Z"])
    put = b.new("GeometryNodeSetPosition")
    b.link(fine.outputs[0], put.inputs["Geometry"])
    b.link(off.outputs[0], put.inputs["Offset"])
    ring = b.new("GeometryNodeCurvePrimitiveCircle")
    ring.inputs["Resolution"].default_value = 8
    ring.inputs["Radius"].default_value = THICK
    tube = b.new("GeometryNodeCurveToMesh")
    b.link(put.outputs[0], tube.inputs["Curve"])
    b.link(ring.outputs["Curve"], tube.inputs["Profile Curve"])
    tube.inputs["Fill Caps"].default_value = True
    b.link(flex._slot(b, flex._shade(b, tube.outputs[0])), gout.inputs[0])
    return ng


def lines(scene) -> list:
    return [o for o in scene.objects if o.get(TAG)] if len(scene.fresing.vessel.ships) or len(DR.items(scene)) else \
        [o for o in bpy.data.objects if o.get(TAG) and o.name in scene.objects]


def _deck(scene, sh, x: float, y: float) -> float:
    """The height of her deck at a place: where the line is made fast."""
    from . import ground_drag as GD, manoeuvres
    h = VS.hull(scene, sh)
    root = VS._roots(scene).get(sh.m_root)
    if root is None:
        return h.mid.z + 1.0
    g = GD.Ground(scene, only=list(SEA.goes_along(scene, root)))
    if not len(g.lo):
        return h.mid.z + 1.0
    top = float(g.hi[:, 2].max()) + 1.0
    d, _n, _w = manoeuvres.cast(g, [(x, y, top)], (0.0, 0.0, -1.0))
    return max(top - float(d[0]) + 0.15, h.mid.z + 0.3) if np.isfinite(d[0]) else h.mid.z + 1.0


def refresh(scene, without=None) -> None:
    """The tow lines as the drives say (``without``: a drive that is about to go). Called by the buttons and before a Build."""
    from . import lifting_rope, vessel_motion as VM
    want = {}
    for it in DR.items(scene):
        t = of(it) if without is None or it.name != without.name else None
        tug = SEA.ship_of(scene, it) if t is not None else None
        sh = VS.ship(scene, t[0]) if tug is not None else None
        if sh is not None and sh.uid != tug.uid and VS.hull(scene, sh) is not None and VS.hull(scene, tug) is not None:
            want.setdefault(tug.uid, (tug, sh, t[1], it))
    for ob in lines(scene):
        if ob[TAG] not in want:
            me = ob.data
            trees = [m.node_group for m in ob.modifiers if m.type == "NODES" and m.node_group is not None]
            bpy.data.objects.remove(ob, do_unlink=True)
            for lst, d in ((bpy.data.meshes, me), *((bpy.data.node_groups, q) for q in trees)):
                if d.users == 0:
                    lst.remove(d)
    if not want:
        return
    VM.sync(scene)
    have = {o[TAG]: o for o in lines(scene)}
    with VM.at_rest(scene):
        for uid, (tug, sh, line, it) in want.items():
            ends = [VS._target(scene, q, "pivot") for q in (tug, sh)]
            if None in ends:
                continue
            a, b = VS.hull(scene, tug), VS.hull(scene, sh)
            ax, ay = a.mid.x - 0.48 * a.length * math.cos(a.psi), a.mid.y - 0.48 * a.length * math.sin(a.psi)
            bx, by = b.mid.x + 0.48 * b.length * math.cos(b.psi), b.mid.y + 0.48 * b.length * math.sin(b.psi)
            P = [(ax, ay, _deck(scene, tug, ax, ay)), (bx, by, _deck(scene, sh, bx, by))]
            ob = have.get(uid)
            if ob is None:
                me = bpy.data.meshes.new(NAME + tug.name)
                me.from_pydata([tuple(map(float, p)) for p in P], [(0, 1)], [])
                ob = bpy.data.objects.new(NAME + tug.name, me)
                ob[TAG] = uid
                scene.collection.objects.link(ob)
                ob.hide_select = True
                mat = lifting_rope._material("rope")
                if mat is not None:
                    me.materials.append(None)
                    ob.material_slots[0].link = "OBJECT"
                    ob.material_slots[0].material = mat
                for i, name in enumerate(("tug", "barge")):
                    ob.vertex_groups.new(name=name).add([i], 1.0, "REPLACE")
                    m = ob.modifiers.new(f"FR hook {name}", "HOOK")
                    m.vertex_group, m.falloff_type = name, "NONE"
                ob.modifiers.new("FR rope tube", "NODES")
            ob.data.vertices.foreach_set("co", np.array(P, float).ravel())
            ob.data.update()
            for m, end in zip([m for m in ob.modifiers if m.type == "HOOK"], ends):
                m.object = end
                m.matrix_inverse = Matrix.Identity(4)                       # at rest such an empty stands at 0, unturned (``vessel_sail._nodes``)
            tube = ob.modifiers["FR rope tube"]
            tube.node_group = _tree(NAME + uid, max(line, math.dist(P[0], P[1])))


def gone(scene, item) -> None:
    """For ``drive.GONE``."""
    if of(item) is not None:
        refresh(scene, without=item)


def register() -> None:
    if gone not in DR.GONE:
        DR.GONE.append(gone)


def unregister() -> None:
    if gone in DR.GONE:
        DR.GONE.remove(gone)
