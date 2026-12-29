"""The Lifting gear window (task 0546, Lifting G2b; study 0503 + 0478's window A).

Fresing > 8 Lifting plan > Rigging > **Lifting gear…** opens a window of its own (screen mark ``MARK``), made like the app's
other windows (``ops_setup.open_window``), then laid out in timer steps (CLAUDE.md section 8: no area change in a
handler, nothing set on a 3D view before it was drawn):

* **the cards strip on top** – a 3D view's toolbar region used as a page (``ui_gear.FRESING_PT_gear_cards``): the
  templates of G1 and the user's saved sets (Mine / Department / Company) with their pictures (0544), Load a saved set,
  Save to my library, Use once, Put on the load, Take off;
* **the canvas left** (0545, ``gear_nodes.canvas``) and under it **the words** – a second page
  (``ui_gear.FRESING_PT_gear_words``): the set's problems, its rating, what Put on the load found, the picked point;
* **the load's own 3D view right**: hovering a round hole of the load lights it (the app's hover look), a click makes
  a **lifting point** of it (``core/gear_points``) for the selected lift-point node or the next one without a point;
  numbered markers on the load carry the numbers the canvas shows on its lift-point nodes.

**The truth** stays where 0545 put it: the set's text on the load (``gear_nodes.KEY`` on the lifting plan's load, an
``FRLiftLoad``). The picked points are the load's lift points (``FRLiftPoint`` with ``node`` = the lift-point node's
id, the hole's axis, Ø and plate). What Put on the load found (``PUT``) is derived – made again by pressing it.
Today's Rigging (``lifting_rig.py``) reads the set: Hang on the hook hangs the load on it.

**Slings round a part** (task 0604c, Lifting W3 P2; study 0504 picks 2 and 4): with a "Round a part" end selected (or
none selected, every lift point taken and a round part still without its spot), the load's view lights the **section
under the mouse** – the slice of that part where the sling would go round it, drawn thick in the hover look, its plane
as a faint disc (``blender/lifting_wrap.preview``) – and a click on ANY face of a load part stores the end's spot
(``lifting_wrap.pick``: ``FRLiftLoad.wraps``, never ``ld.points``), one undo step. A marker with the end's letter sits
on the spot. **Put on the load** puts a set of round-part ends on through ``lifting_wrap.put_on``: only red checks stop
it (pick 4), amber ones are said. What cannot be hung – two spreaders, some ends below one and some not – is refused in
words (``gear_points.refusal``). **Both in one set** (task 0656a): a click in a hole a shackle fits is the next lift
point's, any other the next sling's; Put on writes the length of each lift point's sling as it hangs (``FRLiftPoint.length``).
"""
from __future__ import annotations

import json
import math
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

from .areas import set_regions
from ..core import axis_radii
from ..core import gear_points as GP
from ..core import lifting_set as LS
from ..core import places
from ..core import units_text as UT
from . import gear_nodes as GN
from . import lifting

MARK = "fr_gear"                 # the window's screen carries it
PLACE = "gear"                   # the key its size and place are kept under (ops_make.place_key)
SIZE = (1800, 1250)              # px at UI scale 1: 0478 (b) at 100 % in the canvas (task 0546; study 0503: 1715 x 978)
STRIP_H = 236                    # the cards strip (px at 100 %)
WORDS_H = 176                    # the words under the canvas (px at 100 %)
CANVAS_SHARE = 0.60              # of the width under the strip
PUT = "fr_gear_put"              # on the load: what Put on the load found (JSON; derived)
MARKER = 11                      # px: a marker's radius at 100 %
NEAR = 15                        # px: a click this near a marker selects its node
TITLE = "Lifting gear"
VIEW_TURN = (1.18, 0.0, 0.62)    # the load view's angle (the study's)

W = {"load": "", "hover": None, "mouse": None, "msg": "", "bad": False, "lit": None, "view": 0, "laid": False,
     "t_open": 0.0, "layout_s": None, "tries": 0, "picks": 0, "refused": 0, "labels": {}, "put_ms": 0.0,
     "label_key": None, "preview_ms": 0.0, "previews": 0, "slow": 0, "last_preview": 0.0}
LIVE_EVERY = 0.05                # s: a slow section preview (a huge part) is worked out at most this often (task 0604c)
SLOW_MS = 20.0                   # ms: a preview slower than this makes the hover wait LIVE_EVERY (or twice the
#                                  preview's own time, whichever is longer) between previews – the window stays free


# --------------------------------------------------------------------------------------------------------------------
# the load the window shows

def load_key(ld) -> str:
    return ld.id_data.name + "\t" + ld.name if ld is not None else ""


def the_load(scene=None):
    """The load the window works on: the one it was opened for, else the lifting plan's active load."""
    sname, _, lname = W["load"].partition("\t")
    sc = bpy.data.scenes.get(sname) if sname else None
    if sc is not None:
        ld = next((x for x in lifting.plan(sc).loads if x.name == lname), None)
        if ld is not None:
            return ld
    scene = scene if scene is not None else bpy.context.scene
    return lifting.active_load(scene) if scene is not None else None


def set_load(ld) -> None:
    W["load"] = load_key(ld)
    W["label_key"] = None
    if has_set(ld):                                 # task 0833a: never the last load's numbers beside this one
        GN.solve(graph(ld), ld)


def graph(ld) -> LS.Graph:
    return GN.graph(ld) if ld is not None else LS.Graph()


def has_set(ld) -> bool:
    return ld is not None and bool(ld.get(GN.KEY))


def say(text: str, bad: bool = False) -> None:
    W["msg"], W["bad"] = text, bad
    redraw()


# --------------------------------------------------------------------------------------------------------------------
# the points

def taken(ld) -> dict:
    """{node id: index of the load's point} of the points that belong to a node of the set."""
    out = {}
    for i, p in enumerate(ld.points):
        if p.node:
            out[p.node] = i
    return out


def point_of(ld, nid: str):
    i = taken(ld).get(nid)
    return ld.points[i] if i is not None else None


def number_of(ld, nid: str) -> int:
    return GP.number_of(graph(ld), nid)


def wraps_taken(ld) -> dict:
    """{node id: index of the load's wrap} of the round-part ends that have their spot on a part (task 0604c)."""
    out = {}
    for i, w in enumerate(ld.wraps):
        if w.node and w.obj is not None:
            out[w.node] = i
    return out


def wrap_of(ld, nid: str):
    i = wraps_taken(ld).get(nid)
    return ld.wraps[i] if i is not None else None


def wrap_world(w) -> np.ndarray | None:
    """A sling's stored spot in the world (the part as it stands)."""
    if w.obj is None:
        return None
    from . import logic
    return np.array(logic.world(w.obj) @ Vector(tuple(w.co)))


def is_round(g, nid) -> bool:
    return bool(nid) and (LS.as_graph(g).node(nid) or {}).get("kind") == LS.ROUND_PART


def has_wraps(g) -> bool:
    """The set has "Round a part" ends (its Put on the load goes through ``lifting_wrap``)."""
    return bool(GP.round_parts(g))


def _part_name(ob) -> str:
    from . import build
    return str(ob.get(build.PROP_NAME) or ob.name) if ob is not None else ""


def world_point(p) -> np.ndarray | None:
    if p.obj is None:
        return None
    from . import logic
    return np.array(logic.world(p.obj) @ Vector(tuple(p.co)))


def lift_point(p, name: str):
    """A picked point as G1's ``LiftPoint`` (world, m): its hole's middle, axis, Ø and plate."""
    from ..core import lifting_snap as SN
    M = p.obj.matrix_world
    c = np.array(M @ Vector(tuple(p.co)))
    a = Vector(tuple(p.axis))
    axis = np.array((M.to_3x3() @ a).normalized()) if a.length > 1e-9 else np.array([0.0, 1.0, 0.0])
    hole = float(p.hole) if p.hole > 0 else 0.040
    plate = float(p.plate) if p.plate >= GP.PLATE_MIN else 0.020
    return SN.LiftPoint(name, c, axis, hole, plate)


def newer_line(ld, nid: str) -> tuple[str, str]:
    """Task 0607: (the card's sentence, the project copy's name) when the node is own gear kept in the project and the
    library holds a newer one – else ('', ''). Nothing changes until Use the new one is clicked."""
    from ..core import lifting_own as LO
    from . import lifting_rig as RG
    n = graph(ld).node(nid) if nid else None
    ref = str((n or {}).get("ref") or "")
    if not LO.is_project_ref(ref):
        return "", ""
    row = RG.project_row(ref)
    words = RG.newer_words(row) if row is not None else ""
    return (words, row.name) if words else ("", "")


def _load_objects(ld) -> set:
    try:
        return {o.name for o in lifting.load_parts(ld)}
    except Exception:  # noqa: BLE001
        return set()


_HOLES: dict = {}


def _holes_of(ob):
    """The round HOLES of a part's mesh, part coordinates: (first polygon, origin (n, 3), direction (n, 3), radius (n),
    span along the axis lo / hi (n)) – read once per mesh from the importer's axes (``fr_axes``, ``fr_axis_faces``)."""
    from . import build, hover
    me = ob.data if ob is not None and ob.type == "MESH" else None
    if me is None or "fr_axes" not in me or "fr_axis_faces" not in me:
        return None
    key = (build.mesh_id(me), len(me.polygons), len(me.vertices))
    hit = _HOLES.get(me.session_uid)
    if hit is not None and hit[0] == key:
        return hit[1]
    n, _starts, tris, co = hover._mesh(me)
    faces, axes = np.asarray(me["fr_axis_faces"], dtype=np.int64), np.asarray(me["fr_axes"], dtype=np.float64)
    own = axis_radii.of_mesh(me)                        # task 0608: each hole's own radius
    rows = []
    for k in range(0, len(faces) - 2, 3):
        start, count, idx = int(faces[k]), int(faces[k + 1]), int(faces[k + 2])
        a = axes[idx * 7: idx * 7 + 7]
        if count <= 0 or start + count > n or len(a) < 7 or a[6] == 0:
            continue
        o, d, r = a[0:3], a[3:6], abs(axis_radii.radius_of(axes, own, k // 3, idx))
        if r == 0:
            continue
        ln = float(np.linalg.norm(d))
        if ln < 1e-12:
            continue
        d = d / ln
        t = tris[start:start + count]
        P = co[t.reshape(-1)].astype(np.float64)
        s = (P - o) @ d
        # a hole: its faces look at the axis (a shaft's look away)
        tri = co[t].astype(np.float64)
        nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        mid = tri.mean(axis=1)
        radial = (mid - o) - np.outer((mid - o) @ d, d)
        if float(np.sum(np.einsum("ij,ij->i", nrm, radial))) >= 0:
            continue
        rows.append((start, *o, *d, r, float(s.min()), float(s.max())))
    arr = np.array(rows, dtype=np.float64).reshape(-1, 10)
    if len(_HOLES) > 200:
        _HOLES.clear()
    _HOLES[me.session_uid] = (key, arr)
    return arr


def _through_hole(context, origin, direction, ld):
    """A ray that goes through a hole of the load without touching its bore (a click in the middle of a hole, seen
    along its axis): (Hover of that hole, distance along the ray) – the hole met first – or (None, inf)."""
    from . import hover
    O, D = Vector(origin), Vector(direction).normalized()
    best, best_t = None, math.inf
    for name in _load_objects(ld):
        ob = bpy.data.objects.get(name)
        arr = _holes_of(ob)
        if arr is None or not len(arr):
            continue
        inv = ob.matrix_world.inverted()
        o = np.array(inv @ O)
        dv = np.array(inv.to_3x3() @ D)
        k = float(np.linalg.norm(dv))                   # local length of one world metre along the ray
        if k < 1e-12:
            continue
        dv /= k
        A, U, R = arr[:, 1:4], arr[:, 4:7], arr[:, 7]
        w0 = o - A
        b = U @ dv
        dd = w0 @ dv
        e = np.einsum("ij,ij->i", U, w0)
        den = 1.0 - b * b
        lo, hi = arr[:, 8], arr[:, 9]
        # the axis point nearest the ray, kept on the face's own span (a ray along the axis: the span's middle)
        sc = np.where(den > 1e-9, (e - b * dd) / np.where(den > 1e-9, den, 1.0), (lo + hi) / 2.0)
        sc = np.clip(sc, lo, hi)
        P = A + U * sc[:, None]
        tc = (P - o) @ dv                                # along the ray (local units)
        gap = np.linalg.norm(o + np.outer(tc, dv) - P, axis=1)
        good = (tc > 0) & (gap < 0.97 * R)
        if not good.any():
            continue
        i = int(np.argmin(np.where(good, tc, np.inf)))
        t_world = float(tc[i]) / k
        if t_world >= best_t:
            continue
        start = int(arr[i, 0])
        M = ob.matrix_world
        ow = M @ Vector(tuple(A[i] + U[i] * sc[i]))
        dw = (M.to_3x3() @ Vector(tuple(U[i]))).normalized()
        u = Vector(tuple(U[i])).orthogonal().normalized()
        v = Vector(tuple(U[i])).cross(u).normalized()
        r = float(R[i]) * 0.5 * ((M.to_3x3() @ u).length + (M.to_3x3() @ v).length)
        me = ob.data
        _n, starts, _t, _c = hover._mesh(me)
        face = int(np.searchsorted(starts, start, side="right") - 1)
        name_shown, member = hover._name_of(ob, start)
        h = hover.Hover(part=ob.name, face=face, tris=(int(starts[face]), int(starts[face + 1])), origin=ow,
                        direction=dw, kind="hole", diameter=r * 2000.0,
                        text=f"{name_shown}: Hole Ø{UT.mm(r * 2.0)} – axis through its centre", member=member,
                        member_name=name_shown if member >= 0 else "")
        h.ends = hover._axis_ends(ob, "hole", ow, dw)
        hover.face_shape(me, face)
        best, best_t = h, t_world
    return best, best_t


class WrapHover:
    """What the mouse is over with a "Round a part" end to place (task 0604c): the part, its face and the spot hit,
    the section there (``outline`` world points, closed; ``normal`` the plane's) – or only the part when refused."""
    kind = "wrap"

    def __init__(self, part="", face=-1, loc=None, normal=None):
        self.part, self.face, self.loc, self.normal = part, face, loc, normal
        self.outline, self.plane = None, None
        self.diameter, self.ends, self.member_name = 0.0, None, ""


def _turn(g, nid) -> float:
    try:
        return float((LS.as_graph(g).node(nid) or {}).get("turn", 0.0) or 0.0)
    except (TypeError, ValueError):
        return 0.0


_NEAR: dict = {}                 # {(mesh name, points, triangles): (lo, hi)} – each triangle's box, part coordinates


def axis_near(ob, loc) -> np.ndarray | None:
    """The part's direction at the world spot ``loc`` as 0602's core finds it (``axis_at``: the faces near the spot),
    worked out reach by reach from the triangles whose box is within that reach of the spot – the same triangles the
    core takes at that reach, so the same answer – instead of from every triangle of the part (43 of 93 ms a mouse move on the Stress model's largest
    part, task 0604c). World unit vector; None when the part is scaled (the core then reads it from the whole mesh)."""
    from ..core import lifting_wrap as LWC
    from . import lifting_wrap as LWB
    from . import logic
    M = np.array(logic.world(ob))
    R = M[:3, :3]
    if not np.allclose(R.T @ R, np.eye(3), atol=1e-5):
        return None
    V, T = LWB.mesh_local(ob)
    key = (ob.data.name, len(V), len(T))
    boxes = _NEAR.get(key)
    if boxes is None:
        P = V[T]
        boxes = (P.min(axis=1), P.max(axis=1))
        if len(_NEAR) > 50:
            _NEAR.clear()
        _NEAR[key] = boxes
    lo, hi = boxes
    spot = R.T @ (np.asarray(loc, float) - M[:3, 3])
    gap = np.maximum(np.max(lo - spot, axis=1), np.max(spot - hi, axis=1))     # a triangle's box from the spot
    for r in LWC.REACHES:                     # the core's reaches, smallest first: the first that shows a direction
        a, how = LWC.axis_at(V, T[gap < r], spot, reach=r)
        if how != "box":
            return R @ np.asarray(a, float)
    return R @ np.asarray(a, float)           # (no reach did: the long side of the part's box, as the core)


def look_wrap(context, origin, direction, ld, nid, why=""):
    """A ray with a round-part end to place: (WrapHover, why refused or '', the end or None). The section of the part
    hit, round the spot, is worked out for the preview (``lifting_wrap.preview``; timed into ``W["preview_ms"]``)."""
    from ..core import lifting_wrap as LWC
    from . import hover
    from . import lifting_wrap as LWB
    ob, poly, loc, normal = hover.cast(context.scene, context.evaluated_depsgraph_get(), origin, direction)
    h = WrapHover(ob.name if ob is not None and loc is not None else "", poly, loc, normal)
    if not h.part:
        return h, LWB.NOTHING, None
    if why:
        return h, why, None
    if h.part not in _load_objects(ld):
        return h, GP.NOT_PART, None
    t0 = time.perf_counter()
    try:
        _co, axis = LWB.spot_of_hit(ob, poly, loc, normal)
        a = Vector(axis)
        if a.length > 1e-9:
            from . import logic
            aw = np.array((logic.world(ob).to_3x3() @ a).normalized())
        else:
            aw = axis_near(ob, loc)
        h.outline, h.plane = LWB.preview(ob, np.array(loc), _turn(graph(ld), nid), aw)
    except (LWC.WrapError, ValueError, np.linalg.LinAlgError):
        return h, GP.NO_SECTION, None
    finally:
        ms = (time.perf_counter() - t0) * 1000.0
        W["preview_ms"], W["previews"] = ms, W["previews"] + 1
        if ms > SLOW_MS:
            W["slow"] += 1
    return h, "", nid


def look(context, origin, direction, ld):
    """What a click along this ray would do: (hover, why it is refused or '', the node it goes to or None)."""
    g0 = graph(ld)
    h = None
    if has_wraps(g0):                                          # task 0604c: a set of slings round a part
        pin = True
        if GP.numbered(g0):                                    # task 0656a: with lift points too – a hole or not?
            h = _look_hole(context, origin, direction, ld)
            pin = _pin_hole(h, ld)
        nid, why = GP.target(g0, GN.selected(), taken(ld), wraps_taken(ld), hole=pin)
        mine = nid is not None and nid == GN.selected()
        if (nid is None or is_round(g0, nid)) and not (pin and h is not None and not mine and _point_at(ld, h)):
            return look_wrap(context, origin, direction, ld, nid, why)      # (else: a lift point – the holes below)
    if h is None:
        h = _look_hole(context, origin, direction, ld)
    if not h.part:
        return h, GP.NOT_HOLE, None
    if h.part not in _load_objects(ld):
        return h, GP.NOT_LOAD, None
    if h.kind != "hole" or h.diameter <= 0:
        return h, GP.NOT_HOLE, None
    g = graph(ld)
    nid = _point_at(ld, h)
    if nid is not None:
        if GN.selected() == nid:
            return h, "", nid                                 # the same hole again for its own node: kept
        return h, GP.already(GP.number_of(g, nid) or 0), None
    nid, why = GP.target(g, GN.selected(), taken(ld), wraps_taken(ld))
    return h, why, nid


def _look_hole(context, origin, direction, ld):
    """The face under a ray, or the hole of the load it goes through without touching its bore."""
    from . import hover
    h = hover.look(context.scene, context.evaluated_depsgraph_get(), origin, direction)
    if h.kind != "hole" or h.part not in _load_objects(ld):
        thru, t = _through_hole(context, origin, direction, ld)
        if thru is not None:
            _ob, _i, loc, _n = hover.cast(context.scene, context.evaluated_depsgraph_get(), origin, direction)
            if loc is None or (Vector(loc) - Vector(origin)).length > t - 1e-4:
                h = thru
    return h


def _pin_hole(h, ld) -> bool:
    """The hovered face is a hole of the load a shackle's pin can go through (task 0656a: not a pipe's own bore)."""
    if h.kind != "hole" or h.diameter <= 0 or h.part not in _load_objects(ld):
        return False
    _c, _a, hole, plate = _hole_of(bpy.data.objects.get(h.part), h)
    return GP.pin_hole(hole, plate)


def _point_at(ld, h) -> str | None:
    """The set's lift point that has the hovered hole already."""
    if h.kind != "hole" or h.part not in _load_objects(ld):
        return None
    centre = _hole_of(bpy.data.objects.get(h.part), h)[0]
    return next((nid for nid, i in taken(ld).items() if ld.points[i].obj is not None
                 and GP.same_hole(world_point(ld.points[i]), centre)), None)


def _hole_of(ob, h):
    """(centre, axis, Ø m, plate m) of the hovered round face, world."""
    from . import hover
    fill, _outline = hover.face_shape(ob.data, h.face) if h.face >= 0 else (np.zeros((0, 3)), None)
    M = np.array(ob.matrix_world)
    P = np.asarray(fill, float).reshape(-1, 3)
    if len(P):
        P = P @ M[:3, :3].T + M[:3, 3]
    return GP.round_hole(P, np.array(h.origin), np.array(h.direction), h.diameter)


def pick(context, h, nid: str) -> int:
    """Make the lifting point of the hovered hole for the node ``nid``; its number. One undo step."""
    ld = the_load(context.scene)
    ob = bpy.data.objects.get(h.part)
    centre, axis, hole, plate = _hole_of(ob, h)
    inv = ob.matrix_world.inverted()
    p = point_of(ld, nid)
    if p is None:
        p = ld.points.add()
        p.name = f"P{len(ld.points)}"
    p.obj = ob
    p.co = tuple(inv @ Vector(tuple(centre)))
    p.axis = tuple((inv.to_3x3() @ Vector(tuple(axis))).normalized())
    p.hole = float(hole)
    p.plate = float(plate)
    p.node = nid
    p.named = False
    p.length = 0.0
    _drop_put(ld)
    n = number_of(ld, nid)
    _name_points(ld)
    W["lit"] = nid
    W["picks"] += 1
    GN.select_node(None)
    W["label_key"] = None
    words = f"Lifting point {n}: hole Ø{UT.mm(hole)}, plate {UT.mm(plate)}"
    if GP.is_eye_bolt(ob.get("fr_name", ob.name)) or GP.is_eye_bolt(h.member_name):
        words += " – " + GP.EYE_BOLT
    say(words)
    lifting._READ.clear()
    GN.solve(graph(ld), ld)
    GN.tag_redraw()
    GN._push(f"Lifting point {n}")
    return n


def pick_wrap(context, h, nid: str) -> str:
    """Store the round-part end ``nid``'s spot where the click hit the load (``lifting_wrap.pick``); its letter. One
    undo step (Ctrl+Z takes the spot back)."""
    from . import lifting_wrap as LWB
    ld = the_load(context.scene)
    ob = bpy.data.objects.get(h.part)
    LWB.pick(ld, nid, ob, h.face, h.loc, h.normal)
    _drop_put(ld)
    g = graph(ld)
    letter = GP.letter_of(g, nid)
    hitch = GP.hitch_words(g, nid)
    W["lit"] = nid
    W["picks"] += 1
    GN.select_node(None)
    W["label_key"] = None
    say(GP.picked_words(letter, _part_name(ob), hitch))
    lifting._READ.clear()
    GN.solve(graph(ld), ld)
    GN.tag_redraw()
    GN._push(f"Sling {letter}: its spot")
    return letter


def _name_points(ld) -> None:
    """The points of the set are named by their number (1, 2 …): the Rigging panel lists them so."""
    g = graph(ld)
    for nid, i in taken(ld).items():
        k = GP.number_of(g, nid)
        if k:
            ld.points[i].name = str(k)


def remove_point(ld, nid: str) -> bool:
    i = taken(ld).get(nid)
    if i is None:
        return False
    ld.points.remove(i)
    _drop_put(ld)
    if W["lit"] == nid:
        W["lit"] = None
    W["label_key"] = None
    lifting._READ.clear()
    return True


def unbind_missing(ld, g) -> int:
    """The points of nodes no longer in the set are taken off the load (Rigging hangs the load on the set's points
    only); their count."""
    ids = {n["id"] for n in g.nodes if n.get("kind") == "lift_point"}
    gone = [i for i, p in enumerate(ld.points) if p.node and p.node not in ids]
    for i in reversed(gone):
        ld.points.remove(i)
    rounds = set(GP.round_parts(g))                    # task 0604c: the spots of removed round-part ends go too
    lost = [i for i, w in enumerate(ld.wraps) if w.node and w.node not in rounds]
    for i in reversed(lost):
        ld.wraps.remove(i)
    if gone or lost:
        W["label_key"] = None
    return len(gone) + len(lost)


def clear_points(ld) -> int:
    """A new set (a card, a saved set): the load's lift points are taken off – the new set's points are picked anew
    (Ctrl+Z brings the old ones back). Their count."""
    n = len(ld.points) + len(ld.wraps)
    ld.points.clear()
    ld.wraps.clear()                                   # task 0604c: the slings' spots too
    W["lit"] = None
    W["label_key"] = None
    _drop_put(ld)
    return n


# --------------------------------------------------------------------------------------------------------------------
# the canvas's hooks

def _label(d) -> str | None:
    """The lift-point node's line: 'Point 2 · picked' / 'Point 2 · pick its hole'."""
    ld = GN.load_of()
    if type(ld).__name__ != "FRLiftLoad":
        return None
    key = (ld.get(GN.KEY, ""), len(ld.points), tuple(p.node for p in ld.points),
           tuple((w.node, w.obj is not None) for w in ld.wraps))
    if W["label_key"] != key:
        g = graph(ld)
        has = taken(ld)
        W["labels"] = {nid: (k, nid in has) for k, nid in enumerate(GP.numbered(g), 1)}
        on = wraps_taken(ld)
        for nid in GP.round_parts(g):                  # task 0604c: "A · choke · picked" / "A · pick the spot"
            n = g.node(nid) or {}
            W["labels"][nid] = (GP.letter_of(g, nid), nid in on, str(n.get("hitch") or "choke"))
        W["label_key"] = key
    got = W["labels"].get(d.get("id"))
    if got is None:
        return None
    if len(got) == 3:
        letter, done, hitch = got
        return f"{letter} · {hitch} · picked" if done else f"{letter} · pick the spot"
    k, done = got
    return f"Point {k} · picked" if done else f"Point {k} · pick its hole"


def _load_input(load):
    if type(load).__name__ != "FRLiftLoad":
        return None
    from . import gear_rating as RT
    got = RT.of(load, wait=True)                     # task 0833a: the mass with its contingency, the hang's own angles
    return got.kg, got.angles


def _on_change(load, g, what):
    if type(load).__name__ != "FRLiftLoad":
        return
    unbind_missing(load, g)
    _drop_put(load)
    W["label_key"] = None
    lifting._READ.clear()
    redraw()


def _on_click(gid):
    ld = GN.load_of()
    if type(ld).__name__ != "FRLiftLoad":
        return
    d = graph(ld).node(gid) or {}
    if d.get("kind") == "lift_point":
        W["lit"] = gid
        p = point_of(ld, gid)
        n = number_of(ld, gid)
        say(f"Point {n}: lit on the load" if p is not None else
            f"Point {n}: now click its hole on the load (on the right)")
    elif d.get("kind") == LS.ROUND_PART:                # task 0604c
        W["lit"] = gid
        letter = GP.letter_of(graph(ld), gid)
        say(f"Sling {letter}: its spot is lit on the load – click the part again to move it"
            if wrap_of(ld, gid) is not None else
            f"Sling {letter}: now click the part it goes round, on the load (on the right)")
    redraw()


# --------------------------------------------------------------------------------------------------------------------
# Put on the load

def _put(ld) -> dict:
    try:
        return json.loads(ld.get(PUT, "") or "{}")
    except (ValueError, TypeError):
        return {}


def _drop_put(ld) -> None:
    if PUT in ld.keys():
        del ld[PUT]
    if ld.rig_state == "NONE" and len(ld.rig_objects):
        from . import lifting_rig as RG
        RG._delete_drawn(ld)


OLD_PUT = ("Not checked: the load or the set has changed since Put on the load – press Put on the load again", "warn")


def put_current(ld) -> bool:
    """Was the set put on the load as both are now (task 0833a: mass, contingency, rule, set, points, pose)?"""
    from . import gear_rating as RT
    try:
        return RT.same_stamp(_put(ld).get("made"), RT.stamp(RT.key(ld)))
    except Exception:  # noqa: BLE001 – a load on its way out
        return False


def put_words(ld) -> list:
    """[(words, 'warn' | 'bad' | 'ok')] of the last Put on the load – never those of another mass, set or pose."""
    p = _put(ld)
    if p and not put_current(ld):
        return [OLD_PUT]
    return [(w, s) for w, s in p.get("words", [])]


def put_on(context, ld) -> object:
    """Put the set on the load: G1's ``place`` / ``place_spreader`` with the picked points, the load's mass and CoG; the
    gear drawn on the load at rest (shackles at ``Placed.snaps[…].frame``). Raises ValueError (plain words)."""
    from . import gear_rating as RT
    from . import lifting_rig as RG
    t0 = time.perf_counter()
    if ld.rig_state != "NONE":
        raise ValueError(f"The load is on the hook or set down: Remove the rigging in {places.where('lifting_rigging')} first.")
    g = graph(ld)
    if not g.nodes:
        raise ValueError(GP.NO_SET)
    if has_wraps(g):
        return put_on_wraps(context, ld, g, t0)
    look = RG.lookup(context.scene)                     # task 0607: project copies → library → built-ins
    probs = LS.problems(g, solving=True, lookup=look)
    if probs:
        raise ValueError(probs[0])
    ids = GP.numbered(g)
    have = taken(ld)
    missing = [k for k, nid in enumerate(ids, 1) if nid not in have]
    if missing:
        raise ValueError("Pick the hole of point " + ", ".join(str(k) for k in missing)
                         + " on the load first (click it in the view on the right).")
    kg, _src = lifting.load_mass(context.scene, ld)
    if kg <= 0:
        raise ValueError(f"The load has no mass yet: enter it in {places.where('lifting_load')}.")
    lifting._update()
    if lifting.cog_world(ld) is None:
        raise ValueError(f"The load has no CoG: work it out again in {places.where('lifting_load')}.")
    kg = RT.design_kg(ld)                               # task 0833a: with its contingency, as Hang on the hook
    spread = any(n.get("kind") == "spreader" for n in LS.flatten(g).nodes)
    placed = RT.place(ld, g, kg)
    _drop_put(ld)
    _draw(context.scene, ld, g, placed, spread)
    for nid, L in zip([e for e in placed.ends], placed.lengths):
        p = point_of(ld, nid)
        if p is not None:
            p.length = float(L)
    k = RT.key(ld)
    RT._keep(k, RT.from_placed(ld, g, placed, kg))      # task 0833a: the window and the list rate it from the same hang
    inp = RT.of(ld)
    placed.rating = inp.rate()
    words = []
    for w in placed.words:
        words.append((w, "bad" if any(x in w.lower() for x in ("over", "red", "too ", "does not", "cannot", "refus"))
                      else "warn"))
    for n in placed.notes:
        words.append((n, "ok"))
    if LS.TWO_CARRY in str(getattr(placed.rating, "words", "")):     # task 0689: the window rates as the sheet's C3
        words.append(("3 or 4 legs on a rigid load: rated as two legs carrying it, as the plan's C3 row "
                      f"({places.where('lifting_rigging')}: 3 / 4 legs)", "ok"))
    angles = {leg: float(lg.angle) for leg, lg in leg_pairs(placed)}
    rating = float(placed.rating.rating or 0.0)
    words[:0] = rating_words(inp, placed.rating, placed.hang.problems)
    put = {"words": words, "tilt": float(placed.tilt), "rating": rating, "angles": angles,
           "slack": list(placed.slack()), "load": float(kg), "made": RT.stamp(k)}
    ld[PUT] = json.dumps(put)
    lifting._READ.clear()
    GN.solve(graph(ld), ld)
    W["put_ms"] = (time.perf_counter() - t0) * 1000.0
    return placed


def rating_words(inp, r, said=()) -> list:
    """[(words, state)] Put on the load says of the set's rating (task 0833a: ``gear_rating``'s, the window's and the
    list's number): over the load, amber from 80 %, not rated, and what is not checked. ``said``: red lines the caller
    says itself."""
    kg, rating = inp.kg or 0.0, float(r.rating or 0.0)
    out = []
    use = max([kg / rating] + [x.use for x in r.rows if x.use is not None]) if rating else None
    load = UT.t(kg / 1000, 2) + (f" ({UT.t(inp.mass / 1000)} × {inp.contingency:g})" if inp.contingency > 1.0 + 1e-6
                                 else "")
    if use is None:
        out.append((str(r.words), "bad"))
    elif use >= 1.0 - 1e-9:
        out.append((f"The set carries {UT.t(rating / 1000, 2)} – less than the load's {load}", "bad"))
    elif use >= 0.8 - 1e-9:
        out.append((f"The set is used {use * 100:.0f} % (amber from 80 %)", "warn"))
    from . import gear_rating as RT
    out += RT.beside(inp, r)
    out += [(w, "bad") for w in inp.reds if w not in said]
    if r.not_checked:
        out.append((LS.not_checked_words(r.not_checked), "warn"))
    return out


class WrapPut:
    """What Put on the load did for slings round a part: ``lifting_wrap.put_on``'s result, objects, words, blocked
    and ms, plus ``tilt`` (°) and ``rating.rating`` (kg: the set's, as the window and the list say it) – the two numbers the
    Put on button says, as it says them for lift points."""

    def __init__(self, got: dict, tilt: float, rating: float):
        self.result, self.objects, self.words = got["result"], got["objects"], got["words"]
        self.spreader = list(got.get("spreader") or [])          # task 0655b: the spreader, top legs and link drawn
        self.blocked, self.ms = got["blocked"], got["ms"]
        self.tilt = tilt
        self.rating = type("Rated", (), {"rating": rating, "words": ""})()


def put_on_wraps(context, ld, g=None, t0=None) -> WrapPut:
    """Put on the load for a set of slings round a part (task 0604c): ``lifting_wrap.put_on`` – the slings worked out
    round the parts and drawn on the load at rest; only red checks stop it (nothing drawn, the words say why), amber
    ones are said. A ``WrapPut``; ValueError in plain words."""
    from . import lifting_wrap as LWB
    t0 = time.perf_counter() if t0 is None else t0
    g = graph(ld) if g is None else g
    from . import lifting_rig as RG
    why = GP.refusal(g, RG.lookup(context.scene))       # task 0926: a spreader kept in the project too
    if why:
        raise ValueError(why)
    have = wraps_taken(ld)
    missing = [GP.letter_of(g, nid) for nid in GP.round_parts(g) if nid not in have]
    if missing:
        raise ValueError("Pick the spot of sling " + ", ".join(missing)
                         + " on the load first (click the part it goes round, in the view on the right).")
    at = taken(ld)
    missing = [str(k) for k, nid in enumerate(GP.numbered(g), 1) if nid not in at]    # task 0656a: lift points beside them
    if missing:
        raise ValueError("Pick the hole of point " + ", ".join(missing)
                         + " on the load first (click it in the view on the right).")
    _drop_put(ld)
    LWB.take_off(ld)
    lifting._update()
    got = LWB.put_on(context.scene, ld)
    res = got["result"]
    words = [(w, s) for w, s in got["words"]]
    if got["blocked"]:
        words.insert(0, ("Not put on: a red check below – change the set or the spot and press again", "bad"))
    from . import gear_rating as RT                 # task 0833a: the same hang rates the window and the list
    kg = RT.design_kg(ld)
    k = RT.key(ld)                                  # (task 0656a: with the lift points' lengths Put on just wrote)
    if not (got["blocked"] and getattr(res, "mixed", None) is not None):    # (blocked: they were not written)
        RT._keep(k, RT.from_wrapped(ld, g, res, kg))
    inp = RT.of(ld, g)
    rated = inp.rate()
    rating = float(rated.rating or 0.0)
    words += [w for w in rating_words(inp, rated, [w for w, _s in words]) if w not in words]
    sp_words = spreader_words(g, getattr(res, "plan", None), kg)
    if sp_words:
        words.insert(0, sp_words)
    try:
        tilt = float(res.hang.tilts[0])
    except (AttributeError, IndexError, TypeError, ValueError):
        tilt = 0.0
    ld[PUT] = json.dumps({"words": words, "tilt": tilt, "rating": rating, "load": float(kg), "wraps": True,
                          "angles": inp.angles, "factors": inp.hitch or {}, "made": RT.stamp(k),
                          "objects": len(got["objects"]), "ms": float(got["ms"])})
    lifting._READ.clear()
    GN.rated(ld, res)                               # task 0690: each end's dot shows its sling's worst check (solves too)
    W["put_ms"] = (time.perf_counter() - t0) * 1000.0
    return WrapPut(got, tilt, rating)


def spreader_carries(g, plan, kg: float) -> float:
    """kg the spreader over slings round a part carries (task 0655b): the load and the gear below it (slings,
    shackles)."""
    from . import lifting_rig as RG
    flat = LS.flatten(LS.as_graph(g))
    look = RG.lookup()
    below = 0.0
    for n in flat.nodes:
        if n["id"] == plan["node"] or n.get("kind") in LS.END_KINDS or plan["node"] not in LS.path_up(flat, n["id"]):
            continue
        try:
            below += float(LS.numbers(n, look).mass or 0.0)
        except Exception:  # noqa: BLE001 – an item the library cannot give: its own problem is said elsewhere
            pass
    return float(kg) + below


def spreader_words(g, plan, kg: float):
    """(words, state) of the spreader above slings round a part against its WLL (task 0655b): red ("bad") over it,
    amber from 80 %; None below that or without a spreader."""
    if not plan or not plan.get("wll"):
        return None
    carried = spreader_carries(g, plan, kg)
    use = carried / float(plan["wll"])
    if use >= 1.0 - 1e-9:
        return (f"The spreader carries {UT.t(carried / 1000, 2)} – more than its WLL {UT.t(plan['wll'] / 1000, 2)}: "
                "choose a stronger spreader", "bad")
    if use >= 0.8 - 1e-9:
        return f"The spreader is used {use * 100:.0f} % of its WLL (amber from 80 %)", "warn"
    return None


def leg_pairs(placed) -> list:
    """[(leg node id, its hang leg)] – by the point each end is on (the hang names its legs by the points)."""
    by = {lg.name: lg for lg in placed.hang.legs}
    return [(leg, by[placed.ends[e]]) for leg, e in zip(placed.legs, placed.ends) if placed.ends[e] in by]


EXAMPLE_SHACKLE = 3.25            # t: a bow shackle whose pin (17.7 mm) fits the test IBC's 20 mm lifting eyes


HEAVE_BOX = (2.0, 1.5, 1.0)          # m: the box of the heave unit's example (length, width, height)
HEAVE_BOX_MASS = 5.0                  # t: inside the 3 .. 10 t of the smallest sample unit
HEAVE_CHAIN = 2.5                     # m: the example's chain legs


def set_up_heave(scene, at, name: str = "Heave box"):
    """Task 0858g: a 5 t box at ``at`` as a load on the card '4 legs' with a passive heave unit (HU-10) snapped in
    under the crane hook, its four top corners as lift points, Put on the load. Shared by the test tour's stop and the PC
    check. Returns the load; ValueError with the plain reason."""
    from mathutils import Vector

    from . import lifting_rig
    from ..core import gear_points as GP
    ld = lifting.new_box(scene, HEAVE_BOX, HEAVE_BOX_MASS, location=at, name=name)
    bpy.context.view_layer.update()
    set_load(ld)
    if bpy.ops.fresing.gear_card(card="4 legs") != {"FINISHED"}:
        raise ValueError("The card '4 legs' did not start the set")
    ld = the_load(scene)
    g = graph(ld)
    for n in g.nodes:
        if n["kind"] == "chain":
            n["length"] = HEAVE_CHAIN
    GN.set_graph(ld, g, "numbers")
    GN.select_node(next(n["id"] for n in g.nodes if n["kind"] == "crane_hook"))
    got = GN.add("heave_unit", numbers={"ref": "builtin:HU-10"})
    if not got.ok:
        raise ValueError(f"The heave unit did not snap in: {got.message}")
    ld = the_load(scene)
    lx, wy, hz = HEAVE_BOX
    corners = ((lx, wy), (-lx, wy), (-lx, -wy), (lx, -wy))
    for nid, (x, y) in zip(GP.numbered(graph(ld)), corners):
        lifting_rig.add_point(scene, ld, ld.box,
                              np.array(ld.box.matrix_world @ Vector((x / 2.0, y / 2.0, hz))))
        p = ld.points[len(ld.points) - 1]
        p.node, p.hole, p.plate, p.axis = nid, 0.040, 0.020, (0.0, 1.0, 0.0)
    put_on(bpy.context, ld)
    return the_load(scene)


def set_up_example(scene, part, name: str = "IBC", mass_t: float = 1.1):
    """The test IBC (``part``: its sub-assembly) as a load on a set made as a person makes it in the window – the card
    'Hoist + 2 legs', its two shackles set to 3.25 t, the hoist clicked and Swivel in the gear strip (it snaps in
    between), two opposite lifting eyes clicked (points 1 and 2), Put on the load. Shared by the test tour's stop
    and the PC check (the same steps; no window needed). Returns the load; ValueError with the plain reason."""
    from . import build, logic
    ld = lifting.new_load(scene, [part], name)
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", mass_t, "ESTIMATE"
    set_load(ld)
    if bpy.ops.fresing.gear_card(card="hoist") != {"FINISHED"}:
        raise ValueError("The card 'Hoist + 2 legs' did not start the set")
    ld = the_load(scene)
    g = graph(ld)
    for n in g.nodes:
        if n["kind"] == "shackle":
            n.pop("ref", None)
            n["wll"] = EXAMPLE_SHACKLE
    GN.set_graph(ld, g, "numbers")
    GN.select_node(next(n["id"] for n in g.nodes if n["kind"] == "hoist"))
    got = GN.add("swivel")
    if not got.ok:
        raise ValueError(f"The swivel did not snap in: {got.message}")
    eyes = sorted((o for o in logic.descendants(part) if o.get(build.PROP_NAME) == "LIFTING EYE"),
                  key=lambda o: (round(o.matrix_world.translation.x, 2), round(o.matrix_world.translation.y, 2)))
    if len(eyes) < 2:
        raise ValueError(f"{len(eyes)} lifting eyes on the IBC: 4 expected")
    for k, eye in ((1, eyes[0]), (2, eyes[-1])):           # opposite corners: the IBC hangs level on two legs
        rays = hole_rays(eye)
        if not rays:
            raise ValueError(f"{eye.name}: no round hole")
        o, d, _dia = rays[0]
        n, why = pick_ray(bpy.context, o, d)
        if n != k:
            raise ValueError(f"Lifting point {k}: {why or n}")
    put_on(bpy.context, the_load(scene))
    return the_load(scene)


def state_of(ld) -> str:
    """'ok' / 'warn' / 'bad' of the last Put on the load ('' when not put on)."""
    if not _put(ld):
        return ""
    st = [s for _w, s in put_words(ld)]
    return "bad" if "bad" in st else "warn" if "warn" in st else "ok"


def take_off(scene, ld) -> None:
    from . import lifting_rig as RG
    if ld.rig_state != "NONE":
        RG.remove(scene, ld)
    from . import lifting_wrap as LWB
    LWB.take_off(ld)                                    # task 0604c: the slings round a part (also in rig_objects)
    RG._delete_drawn(ld)
    if PUT in ld.keys():
        del ld[PUT]
    lifting._READ.clear()


def _frame_z(a, b) -> np.ndarray:
    """4 x 4 at ``a`` whose z points to ``b``."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    z = b - a
    z = z / max(1e-12, float(np.linalg.norm(z)))
    x = np.cross([0.0, 0.0, 1.0], z) if abs(z[2]) < 0.95 else np.cross([1.0, 0.0, 0.0], z)
    x = x / np.linalg.norm(x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, a
    return M


def _T(v) -> np.ndarray:
    M = np.eye(4)
    M[:3, 3] = v
    return M


def _draw(scene, ld, g, placed, spread) -> None:
    """The gear on the load at rest, with G1's shapes: the shackles at their snap frames, the legs, the link at the
    meeting point, a spreader; drawn hung, then brought back with the load's own pose (it hangs only on the hook)."""
    from ..core import lifting_shapes as S
    from . import lifting_rig as RG
    tops = RG.top_objects(ld)
    if not tops:
        return
    parent = tops[0]
    R = np.linalg.inv(np.asarray(placed.hang.poses[0], float))
    flat = LS.flatten(g)
    pieces = []                                    # (name, mesh in hung world, material key)
    for name, sn in placed.snaps.items():
        s = placed.shackles.get(name)
        if s is None:
            continue
        pieces.append((f"Shackle {name}", S.shackle_of(max(0.33, s.wll / 1000.0)).moved(sn.frame), "shackle"))
    look = RG.lookup(scene)                             # task 0607
    d0 = float(LS.numbers(flat.node(placed.legs[0]), look).diameter or 0.016)
    mine = {lg.name: leg for leg, lg in leg_pairs(placed)}
    for lg in placed.hang.legs:
        leg = mine.get(lg.name)
        d = float(LS.numbers(flat.node(leg), look).diameter or 0.016) if leg else d0
        k = flat.kind(leg) if leg else "chain"
        a, b = np.asarray(lg.bottom, float), np.asarray(lg.top, float)
        L = float(np.linalg.norm(b - a))
        if k == "chain":
            m = S.chain_tube(L, d).moved(_frame_z(a, b))
        else:
            m = S.cyl(a, b, d / 2 if k == "wire" else 0.45 * d, n=12)
        pieces.append((f"Leg {lg.name}", m, "chain" if k == "chain" else "wire" if k == "wire" else "round"))
    hk = np.asarray(placed.hook, float)
    up = LS.path_up(flat, placed.legs[0])
    meet = flat.kind(up[1]) if len(up) > 1 else ""
    if not spread:
        bar = max(0.012, 1.6 * d0)
        if meet == "quad_set":
            m = S.quad_set(bar, 8 * bar, 4.5 * bar, 0.75 * bar, 5 * bar, 2.6 * bar)
        else:
            m = S.master_link(bar, 8 * bar, 4.5 * bar)
        top = m.points.get("bottom", np.zeros(3))
        pieces.append(("Link", m.moved(_T(hk - top)), "chain"))
    else:
        sp = next(n for n in flat.nodes if n.get("kind") == "spreader")
        bottom = [list(b)[:3] for b in LS.spreader_bottom(sp, look)]
        nd = dict(sp)
        if sp.get("ref"):
            data = look(sp["ref"]) or {}
            nd = {**dict(data.get("rigging") or {}), **{k2: v for k2, v in sp.items() if k2 != "ref"}}
        sp_cog = np.asarray(nd.get("cog") or [0.0, 0.0, 0.0], float)
        zb = min(float(b[2]) if len(b) > 2 else 0.0 for b in bottom)
        rest = [R @ np.r_[np.asarray(lg.bottom, float), 1.0] for lg in placed.hang.legs if not lg.at_hook]
        cog = np.asarray(lifting.cog_world(ld), float)
        hi = max(float(p[2]) for p in rest) if rest else 0.0
        shift = np.array([cog[0] - sp_cog[0], cog[1] - sp_cog[1], hi + max(placed.lengths) - zb])
        M = np.asarray(placed.hang.poses[1], float) @ _T(shift) if len(placed.hang.poses) > 1 else _T(shift)
        m = S.spreader(bottom, float(nd.get("wll") or (LS.numbers(sp, look).wll or 0.0) / 1000.0 or 5.0), nd.get("top"))
        pieces.append(("Spreader", m.moved(M), "spreader"))
    from ..core import gear_swell as SW                  # task 0858g: the heave unit above the link, out as far as
    for n in SW.find(flat):                              # the load pulls it
        u = SW.unit_of(n, look)
        if u.problems:
            continue
        kg, _src = lifting.load_mass(scene, ld)
        long = SW.position(u, SW.carried(flat, n["id"], float(kg), look)).length
        bar = 0.0 if spread else max(0.012, 1.6 * d0)
        pieces.append(("Heave unit", SW.mesh(u, long).moved(_T(hk + np.array([0.0, 0.0, 8 * bar + long]))),
                       "spreader"))
    coll = parent.users_collection[0] if parent.users_collection else scene.collection
    for name, m, mat in pieces:
        _new_mesh(f"FR gear {ld.name} {name}", m.moved(R), coll, mat, parent, ld)


def _new_mesh(name, m, coll, mat, parent, ld):
    from . import gear_looks
    from . import lifting_rig as RG
    ob = bpy.data.objects.new(name, gear_looks.mesh(name, m, np.eye(4), mat))
    coll.objects.link(ob)
    ob.parent = parent
    ob.matrix_parent_inverse = parent.matrix_world.inverted()
    ob[RG.TAG] = ld.name
    ob.hide_select = True
    r = ld.rig_objects.add()
    r.obj = ob
    return ob


# --------------------------------------------------------------------------------------------------------------------
# the window

def window():
    wm = getattr(bpy.context, "window_manager", None)
    for w in (wm.windows if wm is not None else ()):
        try:
            if w.screen.get(MARK):
                return w
        except (AttributeError, ReferenceError):
            continue
    return None


def parts(win) -> dict:
    """{'strip', 'canvas', 'words', 'view'} areas of the gear window (None while it is being laid out)."""
    out = {"strip": None, "canvas": None, "words": None, "view": None}
    if win is None:
        return out
    areas = list(win.screen.areas)
    if len(areas) < 2:
        return out
    strip = max(areas, key=lambda a: a.y + a.height)
    out["strip"] = strip if strip.type == "VIEW_3D" else None
    rest = [a for a in areas if a != strip]
    out["canvas"] = next((a for a in rest if a.type == "NODE_EDITOR"), None)
    view = max(rest, key=lambda a: a.x) if len(rest) > 1 else None
    out["view"] = view if view is not None and view.type == "VIEW_3D" else None
    left = [a for a in rest if a != view and a.type == "VIEW_3D"]
    if len(left) == 1 and len(rest) >= 3:
        out["words"] = left[0]
    return out


def is_view(context) -> bool:
    """The mouse / drawing is in the gear window's 3D view of the load."""
    area = getattr(context, "area", None)
    return area is not None and W["view"] and area.as_pointer() == W["view"] and window_of(context) is not None


def window_of(context):
    win = getattr(context, "window", None)
    try:
        return win if win is not None and win.screen.get(MARK) else None
    except (AttributeError, ReferenceError):
        return None


def redraw() -> None:
    win = window()
    if win is not None:
        for a in win.screen.areas:
            a.tag_redraw()
    GN.tag_redraw()


def open_window(context, ld) -> str:
    """Open the window for ``ld`` (or bring it to the front). '' or why not."""
    from . import ops_make, ops_setup
    set_load(ld)
    there = window()
    if there is not None:
        from .. import winplace
        _show_load(there)
        winplace.raise_window(there, PLACE)
        return ""
    if bpy.app.background:
        return "The Lifting gear window opens only in the app's own window, not in a background run"
    if ops_setup.busy():
        return "A window is opening: a moment, then press again"
    win, area, _region = ops_setup.main_view(context)
    if area is None:
        return "The Lifting gear window needs a 3D view in the main window"
    if win.screen.show_fullscreen:
        return "The 3D view fills the whole window: go back to the normal layout first (Ctrl+Space)"
    W.update(laid=False, layout_s=None, t_open=time.perf_counter(), tries=0, view=0, hover=None, msg="", bad=False)
    GN.STATE["open"].clear()                  # task 0548: a window opened folds alike branches again
    size = ops_make.kept_size(PLACE) or SIZE
    _remember_side(win)
    ops_setup.open_window(win, area, mark=MARK, value=PLACE, done=_opened, size=size)
    return ""


def _main_views(win) -> list:
    return [a for a in win.screen.areas if a.type == "VIEW_3D"]


def _remember_side(win) -> None:
    """Task 0690 (0664 row 16): the main window's side panels as they are now, view by view – Blender squeezed one to
    ~27 px after the gear window had been closed (the split gives the main window new areas, so a view is told apart by
    its place in the list, not by its address). ``_watch_close`` puts the width back."""
    from . import ui_left
    side = []
    for a in _main_views(win):
        r = next((x for x in a.regions if x.type == "UI"), None)
        shown = r is not None and a.spaces.active.show_region_ui and r.width > 60
        ratio = ui_left.note_side(a) if shown else None
        side.append((int(r.width), ratio or 0.0) if shown else None)
    W["side"] = side


def _watch_close():
    """A timer while the window is open; once it is gone (its Close button, the window's own X) the main view's side
    panel gets its width back; it looks for about 6 s (a region takes its size at a draw, a little after the close)."""
    if window() is not None:
        W["side_tries"] = 0
        return 0.5
    side = W.get("side") or []
    if not any(side) or W.get("side_tries", 0) > 20:
        W["side"] = []
        W["watching"] = False
        return None
    W["side_tries"] = W.get("side_tries", 0) + 1        # (closed before this timer's first look: task 0821)
    from . import ui_left
    views = _main_views(bpy.context.window_manager.windows[0])
    for a, kept in zip(views, side):
        r = next((x for x in a.regions if x.type == "UI"), None)
        if kept and r is not None and a.spaces.active.show_region_ui and r.width < kept[0] - 8:
            if not (ui_left.fit_side(a, kept[0]) or ui_left.squeezed_side(a, kept[0], kept[1])):
                ui_left.note_side(a)
            W["side_tries"] = max(W["side_tries"], 8)       # it had to be put back: a few more looks
    return 0.3


def _opened(win) -> None:
    from . import ops_make
    try:
        ops_make._placed(win)
    finally:
        bpy.app.timers.register(_layout_timer, first_interval=0.15)
        if not W.get("watching"):
            W["watching"] = True
            bpy.app.timers.register(_watch_close, first_interval=0.5)


def _layout_timer():
    W["tries"] += 1
    try:
        done = layout_step()
    except (ReferenceError, RuntimeError, AttributeError) as exc:
        print("Fresing Render: the Lifting gear window was not laid out:", exc)
        return None
    if done:
        W["laid"] = True
        W["layout_s"] = time.perf_counter() - W["t_open"]
        return None
    return 0.1 if W["tries"] < 150 else None


def _split(win, area, direction, factor):
    from . import areas
    areas.split(win, area, direction, max(0.05, min(0.95, factor)))


def layout_step() -> bool:
    """One step of laying the window out; True when it is done."""
    from . import editors, ui_left
    win = window()
    if win is None:
        return True
    if not editors.settled():
        return False
    scale = bpy.context.preferences.system.ui_scale or 1.0
    areas = list(win.screen.areas)
    if len(areas) == 1:
        a = areas[0]
        if a.height < 300:
            return False
        _split(win, a, "HORIZONTAL", 1.0 - STRIP_H * scale / a.height)
        return False
    if len(areas) == 2:
        low = min(areas, key=lambda x: x.y)
        _split(win, low, "VERTICAL", CANVAS_SHARE)
        return False
    if len(areas) == 3:
        top = max(areas, key=lambda x: x.y + x.height)
        low = [a for a in areas if a != top]
        left = min(low, key=lambda x: x.x)
        _split(win, left, "HORIZONTAL", WORDS_H * scale / max(1, left.height))
        return False
    p = parts(win)
    if p["canvas"] is None:
        top = max(areas, key=lambda x: x.y + x.height)
        rest = [a for a in areas if a != top]
        view = max(rest, key=lambda a: a.x)
        left = [a for a in rest if a != view]
        upper = max(left, key=lambda a: a.y)
        GN.canvas(upper, the_load())
        return False
    view, strip, words = p["view"], p["strip"], p["words"]
    if view is None or strip is None or words is None:
        return False
    W["view"] = view.as_pointer()
    _dress_view(view)
    ok = True
    for a in (strip, words):
        sp = a.spaces.active
        if not sp.show_region_toolbar:
            set_regions(a, show_region_toolbar=True)
            ok = False
        if sp.show_region_ui:
            set_regions(a, show_region_ui=False)
        tools = next((r for r in a.regions if r.type == "TOOLS"), None)
        if tools is None or tools.width <= 1:
            ok = False
        elif abs(tools.width - (a.width - 4)) > 6:
            ui_left.fit_width(a, a.width - 4)
            ok = False
    if ok and not W.get("framed"):
        _show_load(win)
    return ok


def _dress_view(view) -> None:
    sp = view.spaces.active
    for name, value in (("show_region_toolbar", False), ("show_region_ui", False), ("show_region_header", False),
                        ("show_gizmo", False)):
        if getattr(sp, name, value) != value:
            set_regions(view, **{name: value})
    ov = sp.overlay
    if not ov.show_overlays:
        ov.show_overlays = True                   # (an add-on's drawing shows only with the overlays on)
    for name in ("show_floor", "show_axis_x", "show_axis_y", "show_cursor", "show_text", "show_stats",
                 "show_object_origins", "show_relationship_lines", "show_extras", "show_bones", "show_annotation"):
        if getattr(ov, name, False):
            setattr(ov, name, False)
    if sp.shading.type != "SOLID":
        sp.shading.type = "SOLID"
    if sp.shading.color_type != "MATERIAL":
        sp.shading.color_type = "MATERIAL"


def _show_load(win) -> None:
    """The load's view looks at the load (its parts' box), from the study's angle."""
    from mathutils import Euler
    view = parts(win)["view"]
    ld = the_load()
    if view is None or ld is None:
        return
    pts = []
    for ob in lifting.load_parts(ld):
        M = ob.matrix_world
        pts += [M @ Vector(c) for c in ob.bound_box]
    if not pts:
        return
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    rv = view.spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler(VIEW_TURN).to_quaternion()
    rv.view_location = (lo + hi) / 2
    rv.view_distance = max(0.5, (hi - lo).length * 1.25)
    W["framed"] = True
    view.tag_redraw()


def close() -> None:
    from . import ops_make
    win = window()
    if win is None:
        return
    try:
        ops_make.remember(win)
    except Exception:  # noqa: BLE001
        pass
    with bpy.context.temp_override(window=win, screen=win.screen, area=win.screen.areas[0]):
        bpy.ops.wm.window_close()
    W.update(view=0, hover=None, laid=False, framed=False)


# --------------------------------------------------------------------------------------------------------------------
# the mouse in the load's view

def hover_event(context, event) -> None:
    """A mouse move anywhere in the gear window: the hole under it in the load's view, or nothing."""
    from . import hover
    W["mouse"] = (event.mouse_x, event.mouse_y)
    ld = the_load(context.scene)
    old = W["hover"]
    if ld is None or GN.lock_on() or not is_view(context):
        W["hover"] = None
    else:
        ray = hover._region_ray(context, event)
        if ray is None:
            W["hover"] = None
        else:
            region, origin, direction = ray
            marker = marker_at(context, region, event)
            if marker is not None:
                W["hover"] = ("marker", marker)
            elif W["preview_ms"] > SLOW_MS and time.perf_counter() - W["last_preview"] < max(
                    LIVE_EVERY, 2.0 * W["preview_ms"] / 1000.0) \
                    and old is not None and old[0] != "marker" and getattr(old[0], "kind", "") == "wrap":
                return                                  # task 0604c: a huge part's section waits a moment
            else:
                h, why, nid = look(context, origin, direction, ld)
                W["hover"] = (h, why, nid)
                if getattr(h, "kind", "") == "wrap":
                    W["last_preview"] = time.perf_counter()
    if old is not None or W["hover"] is not None:
        a = getattr(context, "area", None)
        if a is not None:
            a.tag_redraw()
        win = window()
        if win is not None and old is not None and W["hover"] is None:
            for x in win.screen.areas:
                x.tag_redraw()


def markers(context, region) -> list:
    """[(node id, number, (x, y) region px)] of the load's picked points as seen in ``region``."""
    from bpy_extras import view3d_utils
    ld = the_load(context.scene)
    if ld is None or region is None or region.data is None:
        return []
    g = graph(ld)
    out = []
    for nid, i in taken(ld).items():
        p = ld.points[i]
        if p.obj is None:
            continue
        k = GP.number_of(g, nid)
        xy = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(tuple(world_point(p))))
        if xy is not None and k:
            out.append((nid, k, (float(xy.x), float(xy.y))))
    for nid, i in wraps_taken(ld).items():              # task 0604c: a sling's spot, with its letter
        w = ld.wraps[i]
        k = GP.letter_of(g, nid)
        at = wrap_world(w)
        xy = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(tuple(at))) if at is not None else None
        if xy is not None and k:
            out.append((nid, k, (float(xy.x), float(xy.y))))
    return out


def marker_at(context, region, event):
    f = GN.fac()
    mx, my = event.mouse_x - region.x, event.mouse_y - region.y
    best = None
    for nid, k, (x, y) in markers(context, region):
        d = math.hypot(x - mx, y - my)
        if d <= NEAR * f and (best is None or d < best[0]):
            best = (d, nid, k)
    return (best[1], best[2]) if best else None


def hole_rays(ob) -> list:
    """[(origin, direction, Ø mm)] world: one ray per round face of ``ob`` that starts on the face's axis and points at
    the face – what a click in the middle of a hole would cast (tests, the tour, the PC check: no mouse there)."""
    me = ob.data if ob is not None and ob.type == "MESH" else None
    if me is None or "fr_axes" not in me or "fr_axis_faces" not in me:
        return []
    faces, axes = list(me["fr_axis_faces"]), list(me["fr_axes"])
    own = axis_radii.of_mesh(me)                        # task 0608
    M = ob.matrix_world
    out = []
    for k in range(0, len(faces), 3):
        start, count, idx = int(faces[k]), int(faces[k + 1]), int(faces[k + 2])
        a = axes[idx * 7: idx * 7 + 7]
        if count <= 0 or start >= len(me.polygons):
            continue
        poly = me.polygons[start + count // 2] if start + count // 2 < len(me.polygons) else me.polygons[start]
        c = M @ poly.center
        o = M @ Vector(a[0:3])
        d = (M.to_3x3() @ Vector(a[3:6])).normalized()
        foot = o + d * (c - o).dot(d)
        if (c - foot).length < 1e-6:
            continue
        out.append((foot, (c - foot).normalized(), abs(axis_radii.radius_of(axes, own, k // 3, idx)) * 2000.0))
    return out


def pick_ray(context, origin, direction) -> tuple:
    """A click along this ray (no mouse: tests, the tour, the PC check): (point number or 0, why refused or '')."""
    ld = the_load(context.scene)
    h, why, nid = look(context, origin, direction, ld)
    if why:
        W["refused"] += 1
        say(why, True)
        return 0, why
    if getattr(h, "kind", "") == "wrap":                 # task 0604c: the sling's letter
        return pick_wrap(context, h, nid), ""
    return pick(context, h, nid), ""


def click(context, event) -> bool:
    """A click in the load's view: a marker selects its node; a round hole of the load becomes a lifting point."""
    from . import hover
    ld = the_load(context.scene)
    ray = hover._region_ray(context, event)
    if ld is None or ray is None:
        return False
    region, origin, direction = ray
    m = marker_at(context, region, event)
    if m is not None:
        nid, k = m
        GN.select_node(nid)
        W["lit"] = nid
        if isinstance(k, str):
            say(f"Sling {k}: its node is selected on the canvas – click the part to move its spot")
        else:
            say(f"Point {k}: its node is selected on the canvas – click another hole to move the point")
        return True
    h, why, nid = look(context, origin, direction, ld)
    W["hover"] = (h, why, nid)
    if why:
        W["refused"] += 1
        say(why, True)
        return True
    if getattr(h, "kind", "") == "wrap":
        pick_wrap(context, h, nid)
    else:
        pick(context, h, nid)
    W["hover"] = None
    return True


# --------------------------------------------------------------------------------------------------------------------
# drawing in the load's view

_SH: dict = {}


def _shader(name):
    import gpu
    if name not in _SH:
        _SH[name] = gpu.shader.from_builtin(name)
    return _SH[name]


def draw_view() -> None:
    """POST_VIEW: the hole under the mouse, lit (the app's hover look), and the lit point's ring."""
    ctx = bpy.context
    if not W["view"] or not is_view(ctx):
        return
    hv = W["hover"]
    if hv is None or hv[0] == "marker":
        return
    h, why, _nid = hv
    if not h.part or h.face < 0:
        return
    if getattr(h, "kind", "") == "wrap":
        _draw_section(h, why)
        return
    try:
        import gpu
        from gpu_extras.batch import batch_for_shader
        from . import hover
        ob = bpy.data.objects.get(h.part)
        if ob is None or ob.type != "MESH":
            return
        col = hover.NO if why else hover.COLOUR
        fill, outline = hover.face_shape(ob.data, h.face)
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("NONE")
        gpu.matrix.push()
        gpu.matrix.multiply_matrix(ob.matrix_world)
        flat = _shader("UNIFORM_COLOR")
        flat.uniform_float("color", (*col, hover.FILL_ALPHA))
        batch_for_shader(flat, "TRIS", {"pos": fill}).draw(flat)
        if len(outline):
            line = _shader("POLYLINE_UNIFORM_COLOR")
            hover._lines(line, outline, hover.DARK, 4.0)
            hover._lines(line, outline, (*col, 1.0), 2.0)
        gpu.matrix.pop()
        if h.ends and not why:
            line = _shader("POLYLINE_UNIFORM_COLOR")
            pts = [tuple(p) for p in h.ends]
            hover._lines(line, pts, hover.DARK, 5.0)
            hover._lines(line, pts, (*col, 1.0), 2.5)
        gpu.state.blend_set("NONE")
    except Exception:  # noqa: BLE001 – drawing never breaks the view
        pass


def plane_disc(outline, normal, n: int = 32) -> np.ndarray:
    """Triangles (world) of the faint disc the section's plane is drawn as: round the outline's middle, a third wider
    than the outline (task 0604c)."""
    P = np.asarray(outline, float).reshape(-1, 3)
    nrm = np.asarray(normal, float)
    nrm = nrm / max(1e-12, float(np.linalg.norm(nrm)))
    c = P.mean(axis=0)
    r = 1.35 * float(np.max(np.linalg.norm(P - c, axis=1))) if len(P) else 0.1
    u = np.cross(nrm, [0.0, 0.0, 1.0]) if abs(nrm[2]) < 0.9 else np.cross(nrm, [1.0, 0.0, 0.0])
    u /= max(1e-12, float(np.linalg.norm(u)))
    v = np.cross(nrm, u)
    a = np.linspace(0.0, 2 * math.pi, n + 1)
    rim = c + r * (np.outer(np.cos(a), u) + np.outer(np.sin(a), v))
    tris = np.empty((n, 3, 3))
    tris[:, 0], tris[:, 1], tris[:, 2] = c, rim[:-1], rim[1:]
    return tris.reshape(-1, 3)


def _draw_section(h, why) -> None:
    """The section under the mouse (task 0604c): the outline thick in the hover look, the plane a faint disc; a part
    refused: its face in the refused colour."""
    try:
        import gpu
        from gpu_extras.batch import batch_for_shader
        from . import hover
        col = hover.NO if why else hover.COLOUR
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("NONE")
        line = _shader("POLYLINE_UNIFORM_COLOR")
        if h.outline is not None and len(h.outline) > 2 and not why:
            flat = _shader("UNIFORM_COLOR")
            flat.uniform_float("color", (*col, 0.2))
            disc = [tuple(p) for p in plane_disc(h.outline, h.plane)]
            batch_for_shader(flat, "TRIS", {"pos": disc}).draw(flat)
            pts = [tuple(p) for p in h.outline]
            hover._lines(line, pts, hover.DARK, 6.0)
            hover._lines(line, pts, (*col, 1.0), 3.0)
        else:
            ob = bpy.data.objects.get(h.part)
            if ob is not None and ob.type == "MESH" and h.face >= 0:
                fill, outline = hover.face_shape(ob.data, h.face)
                gpu.matrix.push()
                gpu.matrix.multiply_matrix(ob.matrix_world)
                flat = _shader("UNIFORM_COLOR")
                flat.uniform_float("color", (*col, hover.FILL_ALPHA))
                batch_for_shader(flat, "TRIS", {"pos": fill}).draw(flat)
                if len(outline):
                    hover._lines(line, outline, (*col, 1.0), 2.0)
                gpu.matrix.pop()
        gpu.state.blend_set("NONE")
    except Exception:  # noqa: BLE001 – drawing never breaks the view
        pass


def _disc(cx, cy, r, n=20):
    pts = []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        pts += [(cx, cy), (cx + r * math.cos(a0), cy + r * math.sin(a0)), (cx + r * math.cos(a1), cy + r * math.sin(a1))]
    return pts


def draw_pixel() -> None:
    """POST_PIXEL: the numbered markers on the load, and the words beside the mouse."""
    ctx = bpy.context
    if not W["view"] or not is_view(ctx):
        return
    try:
        import blf
        import gpu
        from gpu_extras.batch import batch_for_shader
        from . import hover
        region = ctx.region
        f = GN.fac()
        gpu.state.blend_set("ALPHA")
        flat = _shader("UNIFORM_COLOR")
        lit = W["lit"]
        sel = GN.selected()
        hv = W["hover"]
        over = hv[1][0] if hv is not None and hv[0] == "marker" else None
        many = GN.lit_points(GN.STATE.get("over")) | GN.lit_points(sel)   # task 0548: a folded node lights all its legs
        for nid, k, (x, y) in markers(ctx, region):
            on = nid in (lit, sel, over) or nid in many
            r = MARKER * f * (1.25 if on else 1.0)
            if on:
                flat.uniform_float("color", (*hover.COLOUR, 1.0))
                batch_for_shader(flat, "TRIS", {"pos": _disc(x, y, r + 3 * f)}).draw(flat)
            flat.uniform_float("color", hover.DARK)
            batch_for_shader(flat, "TRIS", {"pos": _disc(x, y, r + 1.5 * f)}).draw(flat)
            flat.uniform_float("color", (0.20, 0.50, 0.95, 1.0))
            batch_for_shader(flat, "TRIS", {"pos": _disc(x, y, r)}).draw(flat)
            blf.size(0, 13 * f)
            w, h = blf.dimensions(0, str(k))
            blf.color(0, 1, 1, 1, 1)
            blf.position(0, x - w / 2, y - h / 2, 0)
            blf.draw(0, str(k))
        text, bad = _mouse_words()
        if text and W["mouse"] is not None:
            mx, my = W["mouse"][0] - region.x, W["mouse"][1] - region.y
            blf.size(0, 13 * f)
            w, th = blf.dimensions(0, text)
            pad = 5 * f
            x = min(mx + 18 * f, region.width - w - 2 * pad)
            y = max(pad, my - 30 * f)
            box = [(x - pad, y - pad), (x + w + pad, y - pad), (x + w + pad, y + th + pad), (x - pad, y + th + pad)]
            flat.uniform_float("color", hover.DARK)
            batch_for_shader(flat, "TRI_FAN", {"pos": box}).draw(flat)
            col = hover.NO if bad else hover.COLOUR
            blf.color(0, *col, 1.0)
            blf.position(0, x, y, 0)
            blf.draw(0, text)
        gpu.state.blend_set("NONE")
    except Exception:  # noqa: BLE001
        pass


def _mouse_words() -> tuple:
    """(words, refused) beside the mouse in the load's view."""
    hv = W["hover"]
    ld = the_load()
    if hv is None or ld is None:
        return "", False
    if hv[0] == "marker":
        k = hv[1][1]
        return (f"Sling {k} – click to select its node" if isinstance(k, str) else
                f"Point {k} – click to select its node"), False
    h, why, nid = hv
    if getattr(h, "kind", "") == "wrap" and not h.part:
        return "", False                        # (over empty space: nothing said while the mouse only moves)
    if why:
        return why, True
    if getattr(h, "kind", "") == "wrap":
        ob = bpy.data.objects.get(h.part)
        return f"{_part_name(ob)} – click: sling {GP.letter_of(graph(ld), nid)} goes round it here", False
    k = number_of(ld, nid) if nid else 0
    return f"Hole Ø{UT.mm(h.diameter / 1000.0)} – click: lifting point {k}", False


# --------------------------------------------------------------------------------------------------------------------
# the two operators the keymap starts (not Fresing buttons: never counted, never in the lock's list)

class FRGEAR_OT_window_hover(bpy.types.Operator):
    """The Lifting gear window: lights the hole under the mouse in the load's view, or the section a sling round a
    part would go round"""
    bl_idname = "frgear.window_hover"
    bl_label = "Lifting gear: hover"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return window_of(context) is not None

    def invoke(self, context, event):
        try:
            hover_event(context, event)
        except Exception as exc:  # noqa: BLE001 – a mouse move never stops the app
            print("Fresing Render: the gear window's hover failed:", exc)
        return {"PASS_THROUGH"}


class FRGEAR_OT_window_pick(bpy.types.Operator):
    """The Lifting gear window: click a round hole of the load to make it a lifting point, or the part a sling goes
    round to put its spot there; click a number or a letter to select its node on the canvas"""
    bl_idname = "frgear.window_pick"
    bl_label = "Lifting gear: pick a lifting point"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return is_view(context) and not GN.lock_on()

    def invoke(self, context, event):
        try:
            done = click(context, event)
        except Exception as exc:  # noqa: BLE001
            say(f"Not picked: {exc}", True)
            done = True
        context.area.tag_redraw()
        return {"FINISHED"} if done else {"PASS_THROUGH"}


REGISTERS_ITSELF = True                     # task 0585e: its register() registers CLASSES (blender/registry.py)
CLASSES = (FRGEAR_OT_window_hover, FRGEAR_OT_window_pick)
_H: list = []
_KEYS: list = []


@bpy.app.handlers.persistent
def _on_load(_d=None):
    _NEAR.clear()
    W.update(load="", hover=None, lit=None, view=0, laid=False, framed=False, msg="", bad=False, label_key=None)


def register():
    from . import ui_gear
    for c in CLASSES + ui_gear.PAGES:
        if c.__doc__:
            c.__doc__ = " ".join(c.__doc__.split())
        bpy.utils.register_class(c)
    for hooks, fn in ((GN.POINT_LABEL, _label), (GN.LOAD_INPUT, _load_input), (GN.ON_CHANGE, _on_change),
                      (GN.ON_CLICK, _on_click)):
        if fn not in hooks:
            hooks.append(fn)
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
    if bpy.app.background:
        return
    S = bpy.types.SpaceView3D
    _H.append(S.draw_handler_add(draw_view, (), "WINDOW", "POST_VIEW"))
    _H.append(S.draw_handler_add(draw_pixel, (), "WINDOW", "POST_PIXEL"))
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is not None:
        km = kc.keymaps.new(name="Window", space_type="EMPTY")
        _KEYS.append((km, km.keymap_items.new(FRGEAR_OT_window_hover.bl_idname, "MOUSEMOVE", "ANY", head=True)))
        km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
        for value in ("PRESS", "DOUBLE_CLICK"):     # a quick second click on the next hole is a double click
            _KEYS.append((km, km.keymap_items.new(FRGEAR_OT_window_pick.bl_idname, "LEFTMOUSE", value, head=True)))


def unregister():
    from . import ui_gear
    while _KEYS:
        km, kmi = _KEYS.pop()
        try:
            km.keymap_items.remove(kmi)
        except (ReferenceError, RuntimeError):
            pass
    while _H:
        bpy.types.SpaceView3D.draw_handler_remove(_H.pop(), "WINDOW")
    for hooks, fn in ((GN.POINT_LABEL, _label), (GN.LOAD_INPUT, _load_input), (GN.ON_CHANGE, _on_change),
                      (GN.ON_CLICK, _on_click)):
        if fn in hooks:
            hooks.remove(fn)
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    for c in reversed(CLASSES + ui_gear.PAGES):
        try:
            bpy.utils.unregister_class(c)
        except RuntimeError:
            pass
    _SH.clear()
