"""Slings round a part in the app (task 0604a, Lifting W3 P0; study 0504, the owner's picks 10 Dec 2026).

The calls every other W3 piece uses (0604b canvas, 0604c the window's click, 0604d the end's settings, 0604e Rigging)
– no buttons here. Design: ``tasks/0604_prep/DESIGN.md`` "Interfaces"; the core is 0602's ``core/lifting_wrap.py``,
the shapes 0603's ``core/lifting_shapes.sling_round_part``.

* **The stored end** – a "Round a part" end keeps its place on the load in a collection of its own,
  ``FRLiftLoad.wraps`` (``FRLiftWrap``: ``node`` = the end node's id, ``obj`` = the part, ``co`` = the clicked spot in
  the part's own coordinates, ``axis`` = the part's direction there in its own coordinates when a CAD round face gave
  one, else 0) – so nothing that reads ``ld.points`` (Rigging's legs, lengths, masses, the plan) takes a wrap for a
  padeye. The end's choices (hitch, wraps, turn, choke place, pads) stay in the set's text (0602's node keys); the part
  and the spot are filled into a COPY of the set when it is solved (``filled``) – the load's own set never carries
  them, so a set saved to the library never holds one project's part.
* **The click** – any face of a part of the load (not only a hole): ``pick`` / ``pick_ray``. The caller pushes the
  undo step.
* **The plane preview** – ``preview``: the slice round the hovered spot as a closed line in the world (the part's mesh
  read once, ``mesh_local``; the cache is dropped at every load, ``forget``).
* **The wrap** – ``solve``: the ends as ``core/lifting_wrap.End`` from the parts' meshes **at rest** (a load on the
  hook is worked out where it stood), the load's mass and CoG, a hook straight over the CoG unless one is given.
* **Drawn** – ``draw``: one object per sling, 0603's meshes (both detail levels in one mesh, face attribute
  ``fr_lod``, switched by the props-for-scale modifier "FR prop detail" – task 0155), the part's section handed in as
  ``outline=`` so nothing of the sling lies inside the part; the mesh in the part's own coordinates, parented to the
  part: it rides with the load (the hang's Child Of moves the part) – nothing is worked out per frame.
* **After a model update** – ``after_model_update``: each wrap to its part's new object by uid (task 0345); a spot the
  part changed under (amber) or a part that is gone (red) said in words; a set that was put on is put on again.
* **Over the balance point** – ``balance``: the end moved along its part (``core/lifting_wrap.balance``).
* **From a spreader** (task 0655a, W4) – a set whose round-part ends hang from a spreader's bottom padeyes: ``solve``
  hangs spreader and load together as two bodies (``core/lifting_wrap.from_spreader``; the plan from
  ``spreader_plan`` with 0607's lookup), ``draw_spreader`` draws the spreader, its top legs and the master link in the
  load's rest frame (G1 / 0603 shapes, tagged ``SPREADER_KEY``, taken off with the wraps), ``put_on`` draws it,
  ``balance`` passes it on. The refusals stay where the user meets them (the gear window, Rigging: 0655b / c).
"""

from __future__ import annotations

import json
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import gear_slings as GS
from ..core import lifting_set as LS
from ..core import lifting_shapes as SH
from ..core import lifting_wrap as LW
from . import build, lifting

WRAP = "FR wrap "                       # the drawn sling round a part: "FR wrap <load> <end>"
KEY = "fr_wrap"                         # on a drawn wrap: its end, hitch, angle and the hook it hung from (derived)
SPREADER_KEY = "fr_wrap_spreader"       # task 0655a: on the spreader, top legs and link drawn above the wraps (derived)
NOT_LOAD = "Not the load – click a part of the load (the parts of 8 Lifting plan > Load)"
NOTHING = "Nothing under the mouse – click a part of the load"
DIRS = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z], float)
DIRS /= np.linalg.norm(DIRS, axis=1)[:, None]
_MESH: dict = {}                        # {(*build.mesh_id, verts, polys): (V local, T)} – the part meshes read
_SPOT: dict = {}                        # {(mesh name, verts, polys, spot): the spot is off the part} (task 0689)


def forget() -> None:
    """Drop the meshes read (``lifting.forget`` at every load: a new file's mesh may have an old one's name)."""
    _MESH.clear()
    _SPOT.clear()


# ---------------------------------------------------------------------------------------------------------------------
# the stored end (FRLiftLoad.wraps)

def _graph(ld) -> LS.Graph:
    from . import gear_nodes as GN
    return GN.graph(ld)


def end_ids(g) -> list:
    """The set's "Round a part" ends, in the set's order: [node id, …]."""
    return [n["id"] for n in LS.as_graph(g).nodes if n.get("kind") == LS.ROUND_PART]


def point_of(ld, nid: str):
    """The end ``nid``'s stored spot (``FRLiftWrap``) or None."""
    return next((p for p in ld.wraps if p.node == nid), None)


def mesh_local(ob):
    """(V, T) of a part's mesh in its own coordinates (m), read once per mesh (``foreach_get``)."""
    me = ob.data
    key = (*build.mesh_id(me), len(me.vertices), len(me.polygons))
    hit = _MESH.get(key)
    if hit is not None:
        return hit
    me.calc_loop_triangles()
    V = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", V)
    T = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", T)
    _MESH[key] = (V.reshape(-1, 3).astype(np.float64), T.reshape(-1, 3).astype(np.int64))
    return _MESH[key]


def _rest_matrix(ld) -> np.ndarray:
    """rest -> now (4 x 4): the hang's empty while the load's parts hang from it (its Child Of on them), else the
    identity – also during a model update, when the constraints are off for a moment."""
    from . import lifting_rig as RG
    if ld.rig_state == "NONE" or ld.hang is None or ld.hang.name not in bpy.data.objects:
        return _ship(ld)
    if not any(ob.constraints.get(RG.CON) is not None for ob in RG.top_objects(ld)):
        return _ship(ld)
    return np.array(ld.hang.matrix_world)


def _ship(ld) -> np.ndarray:
    """rest -> now of a load that hangs on nothing: the identity, on a moving ship its motion now (task 0817)."""
    from . import lifting_rig as RG, vessel_motion
    ob = next(iter(RG.top_objects(ld)), None)
    if ob is None or vessel_motion.rig("pivot") is None:
        return np.eye(4)
    return np.array(vessel_motion.moved(ob))


def rest_world(ld, ob) -> np.ndarray:
    """The part's world matrix with the load at rest (4 x 4)."""
    from . import logic
    return np.linalg.inv(_rest_matrix(ld)) @ np.array(logic.world(ob))


def mesh_world(ob, M=None):
    """(V, T) of a part's mesh in the world (or by the matrix ``M``)."""
    from . import logic
    V, T = mesh_local(ob)
    M = np.array(logic.world(ob)) if M is None else np.asarray(M, float)
    return V @ M[:3, :3].T + M[:3, 3], T


def spot_of_hit(ob, polygon: int, loc, normal):
    """(spot, axis) in the part's own coordinates for a click on its face: the axis of the CAD round face clicked (a
    pipe's outside), else (0, 0, 0) – the core then reads the direction from the mesh (``axis_at``)."""
    from . import joints, logic
    Mi = logic.world(ob).inverted()
    co = Mi @ Vector(loc)
    _o, d, desc = joints.axis_from_hit(ob, polygon, Vector(loc), Vector(normal))
    axis = (Mi.to_3x3() @ d).normalized() if desc.startswith("round face") else Vector((0.0, 0.0, 0.0))
    return tuple(co), tuple(axis)


def pick(ld, nid: str, ob, polygon: int, loc, normal):
    """The end ``nid``'s spot on the load: a click (world ``loc``, face ``polygon``) on any face of one of its parts.
    Returns the ``FRLiftWrap``; raises ValueError in words. The caller pushes the undo step."""
    if ob is None or ob not in lifting.load_parts(ld):
        raise ValueError(NOT_LOAD)
    co, axis = spot_of_hit(ob, polygon, loc, normal)
    p = point_of(ld, nid)
    if p is None:
        p = ld.wraps.add()
    p.obj, p.co, p.axis, p.node = ob, co, axis, nid
    node = LS.as_graph(_graph(ld)).node(nid) or {}
    p.name = str(node.get("name") or nid)
    lifting._READ.clear()
    return p


def pick_ray(scene, ld, nid: str, origin, direction):
    """A click along a ray (tests, the tour, the PC check): ``scene.ray_cast`` → ``pick``."""
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, normal, poly, ob, _M = scene.ray_cast(dg, Vector(origin), Vector(direction).normalized())
    if not hit:
        raise ValueError(NOTHING)
    return pick(ld, nid, getattr(ob, "original", ob), poly, loc, normal)


def forget_end(ld, nid: str) -> None:
    """Take the stored spot of the end ``nid`` away (its node was removed from the set)."""
    for i in reversed(range(len(ld.wraps))):
        if ld.wraps[i].node == nid:
            ld.wraps.remove(i)


# ---------------------------------------------------------------------------------------------------------------------
# the plane preview (hover)

def preview(ob, loc, turn: float = 0.0, axis=None):
    """The slice round ``loc`` (world) of the part ``ob``: (closed outline as world points, the plane's normal) – what
    the window draws while the mouse moves over the part with a "Round a part" end selected. ``axis`` (world): the
    part's direction when known. Raises ``core/lifting_wrap.WrapError`` in words when the cut is not closed."""
    V, T = mesh_world(ob)
    sec = LW.section(V, T, np.asarray(loc, float), None if axis is None else np.asarray(axis, float), turn)
    hull3 = sec.to3(sec.hull)
    return np.vstack([hull3, hull3[:1]]), sec.n


# ---------------------------------------------------------------------------------------------------------------------
# the wrap

def filled(g, ld) -> LS.Graph:
    """A copy of the set whose round-part ends carry their part (its uid, else name) and spot (world at rest, m) – what
    ``lifting_set.problems(solving=True)`` asks for. Never written back to the load."""
    g = LS.Graph.from_json(LS.as_graph(g).to_json())
    for n in g.nodes:
        if n.get("kind") != LS.ROUND_PART:
            continue
        p = point_of(ld, n["id"])
        if p is None or p.obj is None:
            continue
        M = rest_world(ld, p.obj)
        n["part"] = str(p.obj.get(build.PROP_UID) or p.obj.name)
        n["spot"] = [float(x) for x in (M @ np.r_[np.asarray(p.co, float), 1.0])[:3]]
    return g


def ends(ld, g=None) -> tuple[list, list]:
    """(core ``End``s, problems in words) of the set's round-part ends, from the parts' meshes at rest."""
    g = _graph(ld) if g is None else LS.as_graph(g)
    out, probs = [], []
    for n, leg, top in LW.wrap_ends(g):
        name = n.get("name", "")
        p = point_of(ld, n["id"])
        if p is None or p.obj is None:
            probs.append(f"Round a part {name}: pick the spot on the part.")
            continue
        if leg is None:
            probs.append(f"Round a part {name}: put a sling above it.")
            continue
        try:
            sling = LW.sling_of(leg)
        except LW.WrapError as exc:
            probs.append(str(exc))
            continue
        M = rest_world(ld, p.obj)
        V, T = mesh_world(p.obj, M)
        spot = (M @ np.r_[np.asarray(p.co, float), 1.0])[:3]
        a = np.asarray(p.axis, float)
        axis = M[:3, :3] @ a if np.linalg.norm(a) > 1e-9 else None
        try:
            out.append(LW.end_of(n, sling, V, T, spot, axis, top_target=(top or {}).get("kind", "crane_hook"),
                                 top_node=(top or {}).get("id", "")))
        except LW.WrapError as exc:
            probs.append(str(exc))
    return out, probs


def rest_cog(ld) -> np.ndarray:
    """The load's CoG with the load at rest (world, m)."""
    Mi = np.linalg.inv(_rest_matrix(ld))
    c = np.asarray(lifting.cog_world(ld), float)
    return Mi[:3, :3] @ c + Mi[:3, 3]


def hook_over(ends_, cog) -> np.ndarray:
    """A hook straight over the CoG, high enough for the longest sling (the rest hang of the gear window; Hang on the
    hook uses the crane's own hook instead – 0604e)."""
    top = max(float(np.max(e.V[:, 2])) for e in ends_)
    reach = max(e.sling.length for e in ends_)
    return np.array([float(cog[0]), float(cog[1]), top + reach])


def _setup(scene, ld, with_plan: bool = False):
    """(ends, mass kg, CoG at rest) – with ``with_plan`` also the spreader's plan (``core/lifting_wrap.spreader_plan``
    with 0607's lookup: project → library → built-ins; None without a spreader) – or ValueError in words. A spreader
    above the ends is no problem here (task 0655a; the window allows it since 0655b)."""
    from . import lifting_rig as RG
    g = _graph(ld)
    probs = [p for p in LS.problems(filled(g, ld), solving=True, lookup=RG.lookup(scene))   # 0655c: project copies
             if p != LS.WRAP_UNDER_SPREADER]
    if probs:
        raise ValueError(probs[0])
    es, probs = ends(ld, g)
    if probs:
        raise ValueError(probs[0])
    if not es:
        raise ValueError("The set has no end round a part.")
    kg, _src = lifting.load_mass(scene, ld)
    if kg <= 0:
        raise ValueError("The load has no mass yet: enter it in 8 Lifting plan > Load.")
    if not with_plan:
        return es, float(kg), rest_cog(ld)
    return es, float(kg), rest_cog(ld), plan_of(scene, ld, g)


def plan_of(scene, ld, g=None):
    """The spreader the set's round-part ends hang from (``core/lifting_wrap.spreader_plan``, 0607's lookup), its top
    legs as Rigging measures them (``lifting_rig.top_length``) when the set names none; None without one. ValueError in
    words for what W4 does not hang (two spreaders, some ends under it and some not)."""
    from . import lifting_rig as RG
    g = _graph(ld) if g is None else LS.as_graph(g)
    try:
        plan = LW.spreader_plan(g, lookup=RG.lookup(scene))
    except LW.WrapError as exc:
        raise ValueError(str(exc)) from exc
    if plan is None:
        return None
    sp = LS.flatten(g).node(plan["node"]) or {}
    if len(plan["top_nodes"]) < 2 and not isinstance(sp.get("top_length"), (int, float)):
        plan["top_lengths"] = [float(RG.top_length(ld))] * len(plan["top"])
    if not plan["bottom"]:
        raise ValueError("The spreader has no bottom padeyes: pick a spreader beam or frame from the library.")
    return plan


def spreader_args(es, plan) -> tuple:
    """(``ports``, the keyword arguments of ``core/lifting_wrap.from_spreader`` / ``spreader_hang``) of a plan."""
    ids = [e.node for e in es]
    kw = {"sp_mass": plan["mass"], "sp_cog": plan["cog"], "sp_top": plan["top"], "sp_bottom": plan["bottom"],
          "top_lengths": plan["top_lengths"], "extras": [plan["extra"].get(i, 0.0) for i in ids],
          "between": [plan["between"].get(i, []) for i in ids]}
    if plan.get("ports2"):                          # task 0655e: baskets across two padeyes
        kw.update(ports2=[plan["ports2"].get(i) for i in ids], extras2=[plan["extra2"].get(i, 0.0) for i in ids],
                  between2=[plan["between2"].get(i, []) for i in ids])
        for e in es:
            e.top2_node = plan["top2"].get(e.node, "")
    return [plan["ports"][i] for i in ids], kw


def hook_over_spreader(es, cog, plan) -> np.ndarray:
    """A hook straight over the CoG for a set under a spreader: above the slings (``hook_over``), the spreader's height,
    its top padeyes and the longest top leg."""
    h = hook_over(es, cog)
    top_z = max((float(t[2]) for t in plan["top"]), default=0.0) - min(float(b[2]) for b in plan["bottom"])
    extra = max((float(x) for x in [*plan["extra"].values(), *plan.get("extra2", {}).values()]), default=0.0)
    h[2] += max(top_z, 0.0) + max(plan["top_lengths"]) + extra
    return h


def points_of(ld, g=None) -> list:
    """Task 0656a: the lift-point nodes of a set that has slings round a part too, numbered as in the gear window."""
    from ..core import gear_points as GP
    g = _graph(ld) if g is None else LS.as_graph(g)
    return GP.numbered(g) if GP.round_parts(g) else []


def points_gone(ld, g=None) -> list:
    """The numbers (words) of such a set's lift points whose part is no longer in the model."""
    from . import gear_window as GW
    have = GW.taken(ld)
    return [str(k) for k, nid in enumerate(points_of(ld, g), 1)
            if nid in have and (ld.points[have[nid]].obj is None
                                or ld.points[have[nid]].obj.name not in bpy.data.objects)]


def gone_words(nums) -> str:
    return f"The part lift point {' and '.join(nums)} was on is gone: pick its hole again in the Lifting gear window."


def point_legs(scene, ld, hook, typed: bool = False) -> list:
    """Task 0656a: the ``core/lifting_mixed.PointLeg``s of the set's lift points, where the load stands at rest ([]: the
    set has slings round a part only). A box's point is the hole of the lug welded there. ``typed``: each sling at the length in Rigging ("Leg"; Put on the load writes it), 0 = as the set has it.
    ValueError in words."""
    from ..core import lifting_mixed as MX
    from . import gear_lug, gear_window as GW
    from . import lifting_inhook as HK
    from . import lifting_rig as RG
    g = _graph(ld)
    ids = points_of(ld, g)
    if not ids:
        return []
    have = GW.taken(ld)
    missing = [str(k) for k, nid in enumerate(ids, 1) if nid not in have]
    if missing:
        raise ValueError("Pick the hole of point " + ", ".join(missing)
                         + " on the load first (click it in the view on the right).")
    gone = points_gone(ld, g)
    if gone:
        raise ValueError(gone_words(gone))
    pts, lengths = {}, {}
    for k, nid in enumerate(ids, 1):
        p = ld.points[have[nid]]
        pt = GW.lift_point(p, str(k))                    # where it is now → at rest
        n = gear_lug.normal(ld, p)
        a = HK.hole_axis(p)
        pt.centre = pt.centre + gear_lug.rise(ld, p)
        D = rest_world(ld, p.obj) @ np.linalg.inv(np.array(p.obj.matrix_world))
        pt.centre = (D @ np.r_[pt.centre, 1.0])[:3]
        if a is None or n is not None:                   # a lug, or no hole known: the shackle square to its leg
            pt.axis = gear_lug.axis([0.0, 0.0, 1.0] if n is None else D[:3, :3] @ n, np.asarray(hook, float) - pt.centre)
        else:
            pt.axis = D[:3, :3] @ a
        pts[nid] = pt
        if typed:
            lengths[nid] = float(p.length)
    try:
        pls = MX.point_legs(g, pts, lookup=RG.lookup(scene), lengths=lengths)
    except LW.WrapError as exc:
        raise ValueError(str(exc)) from exc
    for pl in pls:                                       # task 0926: no shackle on a box: the sling through its lug
        if pl.shackle is None and gear_lug.normal(ld, ld.points[have[pl.node]]) is not None:
            pl.point.hole, pl.point.plate = gear_lug.bore(ld)
    return pls


def typed_lengths(ld) -> bool:
    """A lift point of the set has a length of its own in Rigging (typed there, or written by Put on the load)."""
    ids = set(points_of(ld))
    return any(p.node in ids and p.length > 0 for p in ld.points)


def solve_mixed(ld, es, pls, kg, cog, hook, plan, level: bool) -> LW.Result:
    """Task 0656a: slings round a part and lift points hung together: the wraps' ``Result`` with ``.mixed`` = the
    ``core/lifting_mixed.Mixed`` it belongs to. ValueError in words."""
    from ..core import lifting_mixed as MX
    from . import lifting_rig as RG
    if plan is not None:
        spreader_args(es, plan)                          # (names the second padeye of a basket across two)
    try:
        mx = MX.solve(es, pls, kg, cog, hook, plan=plan, level=level, mode=RG.multi_of(ld))
    except LW.WrapError as exc:
        raise ValueError(str(exc)) from exc
    res = mx.wrap
    res.mixed = mx
    if plan is not None:
        res.plan = plan
    return res


def solve(scene, ld, hook=None, factor: float = 1.0, level: bool | None = None) -> LW.Result:
    """The set's wraps on the load at rest: ``core/lifting_wrap.solve`` – or, with a spreader above the ends,
    ``from_spreader`` (task 0655a: spreader and load hung as two bodies; ``res.spreader``). ``hook`` (world at rest, m):
    None = straight over the CoG (``hook_over`` / ``hook_over_spreader``). Raises ValueError in words. The result's
    paths are in the load's rest frame. ``factor``: on the load's mass (its contingency, as Hang on the hook counts it).
    Task 0656a: lift points in the same set hang with them (``res.mixed``); ``level``: their chains at the length that
    levels the load (Put on the load), False: at the lengths in Rigging, None: those when there are any."""
    es, kg, cog, plan = _setup(scene, ld, with_plan=True)
    kg *= factor
    if points_of(ld):
        level = not typed_lengths(ld) if level is None else level
        at = (hook_over(es, cog) if plan is None else hook_over_spreader(es, cog, plan)) if hook is None else \
            np.asarray(hook, float)
        pls = point_legs(scene, ld, at, typed=not level)
        if hook is None:                                 # (over the lift points too: they may be on a higher part)
            at[2] += max(0.0, max(p.point.centre[2] for p in pls) - max(float(np.max(e.V[:, 2])) for e in es))
        hook = at
        res = solve_mixed(ld, es, pls, kg, cog, hook, plan, level)
    elif plan is None:
        hook = hook_over(es, cog) if hook is None else np.asarray(hook, float)
        res = LW.solve(es, kg, cog, hook)
    else:
        hook = hook_over_spreader(es, cog, plan) if hook is None else np.asarray(hook, float)
        ports, kw = spreader_args(es, plan)
        try:
            res, _sh = LW.from_spreader(es, ports, kg, cog, hook, **kw)
        except LW.WrapError as exc:
            raise ValueError(str(exc)) from exc
        res.plan = plan
    if res.problems:
        raise ValueError(res.problems[0])
    res.hook = hook
    return res


# ---------------------------------------------------------------------------------------------------------------------
# drawn (0603's shapes)

def outline_of(ld, path) -> np.ndarray | None:
    """The part's convex section where the sling goes round it (rest frame, 3D points) – the ``outline=`` of 0603's
    ``sling_round_part``: the section in the path's own plane, worked out again from the part's mesh."""
    p = point_of(ld, path.end)
    if p is None or p.obj is None:
        return None
    V, T = mesh_world(p.obj, rest_world(ld, p.obj))
    pl = path.plane
    try:
        sec = LW.section(V, T, np.asarray(pl["origin"], float), np.asarray(pl["axis"], float), 0.0)
    except LW.WrapError:
        return None
    return sec.to3(sec.hull)


def _srgb_hex(rgb) -> str:
    """Linear RGB 0 … 1 → "#RRGGBB" (screen values, as a colour text of the material library)."""
    def one(c):
        c = min(1.0, max(0.0, float(c)))
        s = 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
        return int(round(s * 255))
    return "#" + "".join(f"{one(c):02X}" for c in rgb)


#: the pieces of ``sling_round_part``, in the order of the drawn mesh's material slots
PIECES = ("textile", "steel", "fittings", "pads")


def _materials(path: dict, only=PIECES) -> list:
    """A material per piece (0603's looks): the textile in its WLL colour (``sling_round`` / ``sling_web``), the chain's
    steel, a chain choke's hook painted red, the edge pads as black webbing. ``only``: the pieces drawn (a look not made
    before costs ~0.1 s once), None for the others."""
    from . import lifting_rig as RG
    from . import materials
    out = []
    for piece in PIECES:
        if piece not in only:
            out.append(None)
            continue
        try:
            if piece == "textile":
                look = "sling_web" if path["kind"] == "web_sling" else "sling_round"
                col = _srgb_hex(SH.sling_colour(path))
                mat = materials.ensure_material(f"Sling {path['kind'].replace('_', ' ')} {col}", look, col)
            elif piece == "steel":
                mat = RG._mat("chain")
            elif piece == "fittings":
                mat = materials.ensure_material("Sling hook", "paint_satin", "RAL 3020")
            else:
                mat = materials.ensure_material("Edge pads", "sling_web", "#1C1C1E")
        except Exception:  # noqa: BLE001 – a look that cannot be made leaves the slot empty, never the drawing
            mat = None
        out.append(mat)
    return out


def pieces(path, outline=None, seats=None) -> list:
    """[(level 1 near / 2 far, slot, Mesh)] – 0603's meshes of one sling at both detail levels (rest frame). ``seats``
    (task 0813): what each top bears on – the crane hook's own steel, a link (``in_hook``)."""
    d = path.data() if hasattr(path, "data") else dict(path)
    out = []
    for lv, detail in ((1, "near"), (2, "far")):
        got = SH.sling_round_part(d, seats, detail, outline=outline)
        for slot, piece in enumerate(PIECES):
            m = got.get(piece)
            if m is not None and len(m.tris):
                out.append((lv, slot, m))
    return out


def mesh_of(name: str, parts, M=None) -> bpy.types.Mesh:
    """One Blender mesh of the pieces (``pieces``), moved by ``M`` (rest → the part's own coordinates): face
    attribute ``fr_lod`` (task 0155's levels), the slots as material indices, ``custom_normal`` and 0603's look
    attributes ``fr_sling`` / ``fr_sling_w`` per point, a wire rope's ``fr_cable`` (task 0825b)."""
    M = np.eye(4) if M is None else np.asarray(M, float)
    Vs, Ts, lods, slots, nrm, att, attw = [], [], [], [], [], [], []
    off = 0
    corners = any("corner" in m.attrs for _lv, _s, m in parts)
    sling = any(SH.SLING_ATTR in m.attrs for _lv, _s, m in parts)
    cable = any(GS.CABLE in m.attrs for _lv, _s, m in parts)
    A = M[:3, :3]                                       # (across a stretched face the normal turns the other way)
    C = np.stack([np.cross(A[1], A[2]), np.cross(A[2], A[0]), np.cross(A[0], A[1])])
    for lv, slot, m in parts:
        v = np.asarray(m.verts, float)
        Vs.append(v @ M[:3, :3].T + M[:3, 3])
        Ts.append(np.asarray(m.tris, np.int64) + off)
        off += len(v)
        lods.append(np.full(len(m.tris), lv, np.int32))
        slots.append(np.full(len(m.tris), slot, np.int32))
        n = m.attrs.get("normal")
        if corners:                                     # task 0825a: a normal per corner (flat faces flat)
            n = m.attrs["corner"] if "corner" in m.attrs else (SH.vertex_normals(m) if n is None else n)[m.tris.reshape(-1)]
        elif n is None:
            n = SH.vertex_normals(m)
        nrm.append(np.asarray(n, float) @ C.T)
        if sling:
            z = np.zeros((len(v), 3))
            att.append(np.asarray(m.attrs.get(SH.SLING_ATTR, z), float))
            attw.append(np.asarray(m.attrs.get(SH.SLING_WIDTH, z), float))
    V, T = np.vstack(Vs), np.vstack(Ts)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(V, np.float32).reshape(-1))
    me.loops.add(len(T) * 3)
    me.attributes[".corner_vert"].data.foreach_set("value", np.ascontiguousarray(T, np.int32).reshape(-1))
    me.polygons.add(len(T))
    me.polygons.foreach_set("loop_start", np.arange(0, len(T) * 3, 3, dtype=np.int32))
    me.polygons.foreach_set("material_index", np.concatenate(slots))
    me.update(calc_edges=True)
    from . import props_scale
    lod = me.attributes.new(props_scale.LOD_ATTR, "INT", "FACE")
    lod.data.foreach_set("value", np.concatenate(lods))
    from . import close_gear
    close_gear.mark(me, parts, M)                       # task 0918: the pieces with a Close-up form
    nv = np.vstack(nrm)
    nv /= np.maximum(np.linalg.norm(nv, axis=1), 1e-12)[:, None]
    rows = [("custom_normal", nv, "CORNER" if corners else "POINT")]
    if sling:
        rows += [(SH.SLING_ATTR, np.vstack(att), "POINT"), (SH.SLING_WIDTH, np.vstack(attw), "POINT")]
    if cable:
        rows.append((GS.CABLE, np.vstack([m.attrs.get(GS.CABLE, np.zeros((len(m.verts), 3))) for _lv, _s, m in parts]), "POINT"))
    for key, arr, domain in rows:
        a = me.attributes.new(key, "FLOAT_VECTOR", domain)
        a.data.foreach_set("vector", np.ascontiguousarray(arr, np.float32).reshape(-1))
    if any("weld" in m.attrs for _lv, _s, m in parts):  # task 0825a: where on the weld a corner lies, for its ripples
        from . import weld_looks
        uv = np.vstack([m.attrs.get("weld", np.zeros((3 * len(m.tris), 2))) for _lv, _s, m in parts])
        me.uv_layers.new(name=weld_looks.UV).data.foreach_set("uv", np.ascontiguousarray(uv, np.float32).reshape(-1))
    return me


def _leaves(res) -> list:
    """[(path, which top, where that leg leaves the part (rest frame))]."""
    rows = []
    for path in res.paths:
        P, on = np.asarray(path.points, float), np.flatnonzero(np.asarray(path.on_part, bool))
        for i in range(len(path.tops)):
            rows.append((path, i, P[on[0] if len(path.tops) > 1 and i == 0 else on[-1]]))
    return rows


def point_look(ld, leg) -> tuple:
    """(material, its sizes, its colour) of one sling node of the set, as Hang on the hook draws it."""
    from ..core import sling_standard as SS
    from . import lifting_inhook as HK
    from . import lifting_rig as RG
    node = LS.flatten(_graph(ld)).node(leg)
    num = LS.numbers(node, RG.lookup())
    mat = {"web_sling": "web", "round_sling": "round", "chain": "chain"}.get(node.get("kind"), "wire")
    own = node.get("colour")
    return mat, HK.size_of(mat, num.wll or 0.0, num.diameter or 0.016), (
        own if SS.is_colour(own) else SS.en_colour(round((num.wll or 1000.0) / 1000.0, 3)))


def _rim(ld, q, p, top) -> float:
    """Task 0926: how much steel lies over the hole of the lift point ``p`` towards ``top`` (rest frame, m), measured on
    the part's mesh from the hole's edge out; where that finds none, or the hole lies deep in a part: 0.6 x the hole."""
    hole = float(p.point.hole)
    a = np.asarray(p.point.axis, float)
    u = np.asarray(top, float) - np.asarray(p.point.centre, float)
    u = u - a * float(u @ a)
    n = float(np.linalg.norm(u))
    if n < 1e-9 or q is None or q.obj is None:
        return 0.6 * hole
    u = u / n
    V, T = mesh_world(q.obj, rest_world(ld, q.obj))
    A, B, C = (V[T[:, k]] for k in range(3))
    o = np.asarray(p.point.centre, float) + u * 0.25 * hole
    e1, e2, s = B - A, C - A, o - A                       # (every triangle the line out of the hole goes through)
    h = np.cross(u, e2)
    det = np.einsum("ij,ij->i", e1, h)
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        f = 1.0 / det
        x = f * np.einsum("ij,ij->i", s, h)
        k = np.cross(s, e1)
        y = f * (k @ u)
        t = f * np.einsum("ij,ij->i", e2, k)
        ok = (np.abs(det) > 1e-14) & (x >= -1e-6) & (y >= -1e-6) & (x + y <= 1 + 1e-6) & (t > 0)
    hits = np.sort(t[ok]) - 0.25 * hole                   # from the hole's edge: in there, out again at the rim
    out = hits[hits > 1e-3]
    if not (np.abs(hits) < 1e-3).any() or not len(out) or out[0] > max(0.15, 3.0 * hole):
        return 0.6 * hole
    return float(out[0])


def _in_hole(ld, p, rest, pin, axis, top):
    """The ``lifting_hook.Bar`` a sling put straight on the lift point ``p`` hangs round (no shackle; task 0926), in the
    frame of ``pin``, ``axis`` and ``top`` (``rest``: where its leg goes to with the load at rest)."""
    from ..core import lifting_hook as LH
    from . import gear_window as GW
    q = GW.point_of(ld, p.node)
    plate = float(p.point.plate) or 0.5 * float(p.point.hole)
    return LH.in_hole(pin, top, axis, float(p.point.hole), plate, _rim(ld, q, p, rest))


HOOK = "FR hook "        # task 0930b: a sling's own hook at a lift point, as Hang on the hook names it


def _hook_node(ld, p) -> dict | None:
    """The set's hook between the lift point ``p`` and its sling (task 0930b), or None."""
    g = LS.flatten(_graph(ld))
    up = LS.path_up(g, p.node)[1:]
    n = next((x for x in up[:up.index(p.leg)] if g.kind(x) == "hook"), None) if p.leg in up else None
    return g.node(n) if n is not None else None


def _on_hook(ld, p, low, towards) -> tuple:
    """(what the sling of ``p`` hangs round, the hook's level -> mesh or None): its hook's eye where the set has a hook
    between the sling and the point (task 0930b), else ``low`` – the steel over the hole or the shackle's bow – itself."""
    from ..core import lifting_hook as LH
    from . import lifting_rig as RG
    n = _hook_node(ld, p)
    if n is None:
        return low, None
    wll = float(LS.numbers(n, RG.lookup()).wll or 1000.0) / 1000.0
    size = LH.sling_hook_size(wll, float(p.point.hole) if p.shackle is None else 0.0)
    mesh, eye = LH.hook_on(low, towards, size, p.kind == "chain")
    return eye, mesh


def _pins(ld, res) -> list:
    """Per lift point of ``res.mixed``: (its ``PointLeg``, the pin as hung (world), the hole's axis, the way out of the
    face its lug is welded on or None, its shackle's sizes – without one, those its box's lug is made for)."""
    from . import gear_lug, gear_window as GW
    from . import lifting_inhook as HK
    from . import lifting_rig as RG
    mx = getattr(res, "mixed", None)
    M = np.asarray(res.hang.poses[0], float)
    out = []
    for p in (mx.points if mx is not None else ()):
        q = GW.point_of(ld, p.node)
        n = gear_lug.normal(ld, q) if q is not None else None
        if n is not None:
            n = M[:3, :3] @ np.linalg.inv(_rest_matrix(ld))[:3, :3] @ n
        s = p.shackle
        size = HK.shackle_size(RG.shackle_of(ld)) if s is None else (s.pin, s.jaw, s.inside, s.bar or 0.85 * s.pin)
        out.append((p, (M @ np.r_[p.point.centre, 1.0])[:3], M[:3, :3] @ p.point.axis, n, size))
    return out


def _weld_on(scene, ld, p, pin, axis, lug, size, F, coll, emp) -> None:
    """A box's lug under a sling that has no shackle (task 0926); ``pin`` and the directions in the frame ``F``."""
    from . import gear_lug
    from . import lifting_inhook as HK
    from . import lifting_rig as RG
    if lug is not None:
        parts = gear_lug.parts(size, gear_lug.place(pin, lug, axis, size))
        HK.piece(scene, f"{RG.SHACKLE}{ld.name} {p.hang} lug", parts, HK.shackle_mats(), F, coll, emp, ld)


def draw_points(scene, ld, res, coll, hook_ob, emp, held=None, bars=(), sp=None, S=None, lugs=()) -> None:
    """Task 0656a: Hang on the hook's drawing of the lift points beside slings round a part: a sling from its bar in the
    hook (``held``, ``bars``: ``in_hook``'s) or from its shackle in the spreader's padeye (``sp``, ``S``: its frame as
    hung, ``lugs``), and the shackle at the point – none where the set has none (task 0926): the sling's end then goes
    through the hole itself. Named as the lift points' rigging."""
    from ..core import lifting_hook as LH
    from . import gear_lug
    from . import lifting_inhook as HK
    from . import lifting_rig as RG
    sm = HK.shackle_mats()
    back = np.linalg.inv(np.asarray(res.hang.poses[0], float))

    def rest(p):
        return (back @ np.r_[np.asarray(res.mixed.leg(p.name).top, float), 1.0])[:3]
    for i, (p, pin, axis, lug, size) in enumerate(_pins(ld, res)):
        mat, own, colour = point_look(ld, p.leg)
        name = f"{RG.SLING}{ld.name} {p.hang}"
        if sp is not None:
            top = (S @ np.r_[np.asarray(sp.bottom[p.port], float), 1.0])[:3]
            if p.shackle is None:
                F, low = _shift(top), np.asarray(pin, float) - top
                up = LH.shackle_at(np.zeros(3), low, lugs[p.port], S[:3, 1])
                hole, hook = _on_hook(ld, p, _in_hole(ld, p, rest(p), low, axis, up.crown().top), up.crown().top)
                HK.piece(scene, name, HK.leg_parts(mat, up.crown(), hole, own),
                         HK.leg_mats(mat, colour), F, coll, hook_ob, ld)
                if hook is not None:
                    HK.piece(scene, f"{HOOK}{ld.name} {p.hang}", HK.both(hook), sm, F, coll, emp, ld)
                HK.piece(scene, f"{RG.LUG_SHACKLE}{ld.name} {p.hang}", HK.both(up.mesh), sm, F, coll, hook_ob, ld)
                _weld_on(scene, ld, p, low, axis, lug, size, F, coll, emp)
                continue
            HK.draw_between(scene, ld, top, pin, lugs[p.port], size, S[:3, 1], axis, own, mat, colour, coll, hook_ob, emp,
                            name, f"{RG.LUG_SHACKLE}{ld.name} {p.hang}", f"{RG.SHACKLE}{ld.name} {p.hang}", lug,
                            low_hook=(f"{HOOK}{ld.name} {p.hang}", lambda bar, to, p=p: _on_hook(ld, p, bar, to)))
            continue
        if i >= len(bars):
            continue
        R = held.F[:3, :3]
        if p.shackle is None:
            low = held.low(pin)
            hole, hook = _on_hook(ld, p, _in_hole(ld, p, rest(p), low, R.T @ axis, bars[i].top), bars[i].top)
            HK.piece(scene, name, HK.leg_parts(mat, bars[i], hole, own),
                     HK.leg_mats(mat, colour), held.G, coll, hook_ob, ld)
            if hook is not None:
                HK.piece(scene, f"{HOOK}{ld.name} {p.hang}", HK.both(hook), sm, held.G, coll, emp, ld)
            _weld_on(scene, ld, p, low, R.T @ axis, None if lug is None else R.T @ lug, size, held.G, coll, emp)
            continue
        sh = LH.shackle_at(held.low(pin), bars[i].top, size, R.T @ axis)
        eye, hook = _on_hook(ld, p, sh.crown(), bars[i].top)
        HK.piece(scene, name, HK.leg_parts(mat, bars[i], eye, own), HK.leg_mats(mat, colour), held.G, coll,
                 hook_ob, ld)
        if hook is not None:
            HK.piece(scene, f"{HOOK}{ld.name} {p.hang}", HK.both(hook), sm, held.G, coll, emp, ld)
        welded = [] if lug is None else gear_lug.parts(sh.size, gear_lug.place(sh.pin_at, R.T @ lug, sh.axis, sh.size))
        HK.piece(scene, f"{RG.SHACKLE}{ld.name} {p.hang}", HK.both(sh.mesh) + welded, sm, held.G, coll, emp, ld)


def in_hook(scene, ld, res, held, coll=None, hook_ob=None, bars_out: list | None = None) -> dict:
    """Task 0813: the slings' tops IN the crane's hook – per path name {"tops": the bearing points (rest frame),
    "seats": what they lie on}, and the link(s) between them and the hook drawn. ``held``: ``lifting_inhook.Held``
    ({} without one, or when no sling's top is the crane hook: under a spreader, ``in_shackles``). Task 0656a: the lift
    points' legs hang in the same link; their bars go into ``bars_out``."""
    from ..core import lifting_hook as LH
    from . import lifting_inhook as HK
    from . import lifting_rig as RG
    if held is None or getattr(res, "spreader", None) is not None:
        return {}
    M = np.asarray(res.hang.poses[0], float)
    to_hook = np.linalg.inv(held.G) @ M                  # the load's rest frame → the hook's
    rows = _leaves(res)
    ends = [to_hook[:3, :3] @ p + to_hook[:3, 3] for _path, _i, p in rows]
    ends += [held.low(pin) for _p, pin, *_rest in _pins(ld, res)]
    if len(ends) != held.plan.n:
        return {}
    links, bars = LH.upper(held.hook, held.plan, ends)
    links = list(links)
    if bars_out is not None:
        bars_out += bars[len(rows):]
    out: dict = {}
    links += _lie(rows, ends, bars, [held.plan] * len(rows), np.linalg.inv(to_hook), out)
    if links and hook_ob is not None:
        mat = [RG._mat("chain"), *(HK.shackle_mats() if held.plan.how == "hole" else HK.link_mats(HK.tag_colour(ld)))[1:]]
        HK.piece(scene, f"{RG.LINK}{ld.name}", links, mat, held.G, coll, hook_ob, ld)
    return out


def in_shackles(scene, ld, res, sp, S, lugs, coll, hook_ob) -> dict:
    """Task 0813: slings round a part under a spreader: a shackle in each bottom padeye they hang from (``lugs``: its
    sizes per padeye; ``S``: the spreader's frame as hung, world), the slings' tops in its bow. As ``in_hook``."""
    from ..core import lifting_hook as LH
    from . import lifting_inhook as HK
    from . import lifting_rig as RG
    M = np.asarray(res.hang.poses[0], float)
    rows = _leaves(res)
    ends = [M[:3, :3] @ p + M[:3, 3] for _path, _i, p in rows]
    eyes = [(S @ np.r_[np.asarray(b, float), 1.0])[:3] for b in sp.bottom]
    at: dict = {}
    for k, (path, i, _p) in enumerate(rows):
        top = M[:3, :3] @ np.asarray(path.data()["tops"][i]["point_rest"], float) + M[:3, 3]
        at.setdefault(min(range(len(eyes)), key=lambda e: float(np.linalg.norm(eyes[e] - top))), []).append(k)
    out: dict = {}
    mat = [RG._mat("chain"), *HK.shackle_mats()[1:]]
    for e, ks in at.items():
        mine = [ends[k] for k in ks]
        path = rows[ks[0]][0]
        d = path.data()
        kind = "round" if path.kind == "round_sling" else "chain" if path.kind == "chain" else "web"
        strand, thick = float(d.get("strand_width") or 0.05), float(d["thickness"])
        plan = LH.Plan("hole", len(ks), kind, _chain_dia(d) if kind == "chain" else strand, strand, thick)
        pull = sum(LH._unit(p - eyes[e]) for p in mine)
        sh = LH.shackle_at(eyes[e], eyes[e] + pull, lugs[e], S[:3, 1])
        parts = HK.both(sh.mesh) + _lie([rows[k] for k in ks], mine, LH.in_shackle(plan, sh, mine), [plan] * len(ks),
                                        np.linalg.inv(M), out)
        HK.piece(scene, f"{RG.LUG_SHACKLE}{ld.name} bottom {e + 1}", [(lv, s, m.moved(_shift(-eyes[e]))) for lv, s, m in parts],
                 mat, _shift(eyes[e]), coll, hook_ob, ld)
    return out


def _shift(v) -> np.ndarray:
    T = np.eye(4)
    T[:3, 3] = v
    return T


def _chain_dia(d) -> float:
    dia = float(d.get("diameter") or 0.0)
    return dia if dia > 1e-6 else float(d["thickness"]) / 3.35


CHAIN_SLOT = "textile"         # a chain sling's coupling link among a shackle's or the hook's pieces: the chain's steel


def _lie(rows, ends, bars, plans, to_rest, out: dict) -> list:
    """The tops of ``rows`` (``_leaves``) on their ``bars`` into ``out`` (``in_hook``'s answer; ``to_rest``: the bars'
    frame → the load's rest frame); returns what is drawn between: a chain sling's connecting links."""
    from ..core import lifting_hook as LH
    links = []
    turn = lambda v: to_rest[:3, :3] @ np.asarray(v, float)                           # noqa: E731
    for (path, i, _p), end, bar, plan in zip(rows, ends, bars, plans):
        d = path.data()
        pull = LH._unit(bar.top - end)
        got = out.setdefault(path.name, {"tops": [None] * len(path.tops), "seats": [None] * len(path.tops)})
        if path.kind == "chain":
            dia = _chain_dia(d)
            ring = LH._ring_on(bar, -pull, LH.connector(bar, dia))
            links += LH._both(lambda lv, ring=ring, bar=bar, dia=dia: [(CHAIN_SLOT, ring.coupling(lv, 2 * bar.r, dia))])
            got["tops"][i] = to_rest[:3, :3] @ (ring.bottom + pull * 0.5 * dia) + to_rest[:3, 3]
            continue
        sw, th = float(d["strand_width"]), float(d["thickness"])
        size = LH.lie(sw, th, bar.R, bar.n) if path.kind == "round_sling" else (
            LH.loop_width(plan, bar.R, bar.n), 2.0 * th)
        c, up, ax, rad = bar.bar(pull, *size, path.kind == "web_sling")
        top = c + up * float(rad)
        if isinstance(rad, SH.SectionBar):
            rad = SH.SectionBar(rad.section, turn(rad.across), turn(rad.out))
        got["tops"][i] = to_rest[:3, :3] @ top + to_rest[:3, 3]
        got["seats"][i] = {"radius": rad, "axis": turn(ax), "up": turn(up), "shift": 0.0}
    return links


def draw(scene, ld, res, parent=None, seats=None) -> list:
    """Each path as one object parented to its part (``parent``: another object to carry it), in the part's own
    coordinates – it rides with the load (the hang's Child Of moves the part, the wrap goes with it). 0603's meshes
    with the part's section as ``outline=``; both detail levels with the props-for-scale switch. The objects are the
    rigging's (``lifting_rig.TAG``, ``ld.rig_objects``)."""
    from . import lifting_rig as RG
    from . import props_scale
    out = []
    hook = getattr(res, "hook", None)
    for path in res.paths:
        p = point_of(ld, path.end)
        part = parent or (p.obj if p is not None else None)
        if part is None:
            continue
        Mi = np.linalg.inv(rest_world(ld, part))
        d = path.data()
        at = (seats or {}).get(path.name)                # task 0813: its tops lie in the hook
        if at is not None:
            for t, q in zip(d["tops"], at["tops"]):
                t["point_rest"] = [float(x) for x in q]
        me = mesh_of(f"{WRAP}{ld.name} {path.name}", pieces(d, outline_of(ld, path), at and at["seats"]), Mi)
        for mat in _materials(d):
            me.materials.append(mat)
        ob = bpy.data.objects.new(me.name, me)
        (part.users_collection[0] if part.users_collection else scene.collection).objects.link(ob)
        ob.parent = part
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = Matrix.Identity(4)
        ob[RG.TAG] = ld.name
        ob[KEY] = json.dumps({"end": path.end, "hitch": path.hitch, **_held(ld, part, path.plane),
                              "angle": (path.choke or {}).get("angle"),
                              "hook": None if hook is None else [float(x) for x in hook],
                              "line": _round_it(path),
                              **({"in": [path.name, _seat_data(at)]} if at else {})})
        ob.hide_select = True
        props_scale.ensure_modifier(ob, scene)
        r = ld.rig_objects.add()
        r.obj = ob
        out.append(ob)
    return out


def _round_it(path) -> list:
    """The middle line of what lies round the part (rest, m), without the legs up to the hook (task 0852m)."""
    legs = [(s["first"], s["last"]) for s in path.stretches if s["what"] == "leg"]
    keep = [i for i in range(len(path.points)) if not any(i == (b if a > 0 else a) for a, b in legs)]
    return np.round(np.asarray(path.points, float)[keep], 4).tolist()


def _seat_data(at: dict) -> dict:
    """What a sling's tops lie in (``in_hook``'s answer for one path) as plain numbers, kept with the drawn sling: a
    model update draws it again there (task 0813)."""
    def nums(v):
        return np.round(np.asarray(v, float), 6).tolist()

    def seat(s):
        r = s["radius"]
        bar = [nums(r.section), nums(r.across), nums(r.out)] if isinstance(r, SH.SectionBar) else float(r)
        return {"radius": bar, "axis": nums(s["axis"]), "up": nums(s["up"]), "shift": float(s["shift"])}
    return {"tops": [nums(t) for t in at["tops"]], "seats": [s and seat(s) for s in at["seats"]]}


def _seats_kept(slings) -> dict:
    """``in_hook``'s answer again from the drawn slings."""
    out = {}
    for o in slings:
        name, at = json.loads(o[KEY]).get("in") or (None, None)
        if name is None:
            continue
        for s in at["seats"]:
            if s and isinstance(s["radius"], list):
                s["radius"] = SH.SectionBar(*s["radius"])
        out[name] = at
    return out


def _held(ld, part, plane) -> dict:
    """What a drawn sling holds, kept with it (task 0817): its plane, the part's rest place and the part's section there
    as its reach in 26 directions – a model update sees from it whether the sling still fits as it is drawn."""
    W, at = rest_world(ld, part), {k: [float(x) for x in np.asarray(plane[k], float)] for k in ("origin", "axis")}
    try:
        sec = LW.section(*mesh_world(part, W), np.asarray(at["origin"]), np.asarray(at["axis"]), 0.0)
    except LW.WrapError:
        return {}
    H = np.asarray(sec.to3(sec.hull), float)
    return {"plane": at, "rest": np.asarray(W, float).tolist(), "reach": (DIRS @ H.T).max(axis=1).tolist()}


def _still_fits(ld, ob, tol: float = 5e-4) -> bool:
    """The part (a new object, perhaps) has the same section in the same place as when the sling ``ob`` was drawn."""
    info = json.loads(ob[KEY])
    p = point_of(ld, info.get("end"))
    if p is None or p.obj is None or "reach" not in info:
        return False
    now = _held(ld, p.obj, info["plane"])
    return bool(now) and float(np.abs(np.subtract(now["reach"], info["reach"])).max()) <= tol


def _plain(name: str, m, M, mat, part, scene, ld, info: dict):
    """One drawn piece of the spreader (an ``SH.Mesh`` in the load's rest frame), moved by ``M`` (rest → the part's own
    coordinates), parented to the part as the wraps are – it rides with the load."""
    from . import lifting_rig as RG
    from . import gear_looks
    me = gear_looks.mesh(name, m, M, mat)
    ob = bpy.data.objects.new(name, me)
    gear_looks.rope(ob, [(1, 0, m)])
    (part.users_collection[0] if part.users_collection else scene.collection).objects.link(ob)
    ob.parent = part
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = Matrix.Identity(4)
    ob[RG.TAG] = ld.name
    ob[SPREADER_KEY] = json.dumps(info)
    ob.hide_select = True
    gear_looks.two_levels(ob, scene, m)
    r = ld.rig_objects.add()
    r.obj = ob
    return ob


def spreader_pieces(scene, ld, res) -> list:
    """[(name, ``SH.Mesh`` in the load's rest frame, material kind)] of the spreader above the wraps: the spreader
    (G1's ``lifting_shapes.spreader``, its bottom padeyes where the hang put them), a top leg per top padeye up to the
    hook and the master link on the hook (as the gear window draws them for lift points)."""
    sh, plan = getattr(res, "spreader", None), getattr(res, "plan", None)
    if sh is None or plan is None or res.hang is None:
        return []
    from . import lifting_inhook as HK
    from . import lifting_rig as RG
    R0 = np.linalg.inv(np.asarray(res.hang.poses[0], float))
    Ms = R0 @ np.asarray(sh.pose, float) @ np.asarray(sh.rest, float)          # the spreader's own frame → load's rest
    look = RG.lookup(scene)
    g = LS.flatten(_graph(ld))
    wll_t = float(plan.get("wll") or 0.0) / 1000.0 or 5.0
    m = SH.spreader(plan["bottom"], wll_t, plan["top"], rated=bool(plan.get("wll")))
    out = [("Spreader", m.moved(Ms @ _fit_height(m, plan, wll_t)), "spreader")]
    tops = [lg for lg in res.hang.legs if lg.name in sh.top_legs]
    nodes = list(plan.get("top_nodes") or [])
    d0 = 0.016
    for i, lg in enumerate(tops):
        node = g.node(nodes[i]) if i < len(nodes) else None
        kind = g.kind(nodes[i]) if node else "wire"
        d = float(LS.numbers(node, look).diameter or d0) if node else d0
        a = (R0 @ np.r_[np.asarray(lg.bottom, float), 1.0])[:3]
        b = (R0 @ np.r_[np.asarray(lg.top, float), 1.0])[:3]
        if kind in ("chain", "wire"):                    # task 0825b: a real leg, its couplings / its eyes
            piece = GS.whole([(s, m) for lv, s, m in HK.free_leg(kind, b, a, HK.size_of(kind, 0.0, d)) if lv == 1])
        else:
            piece = SH.cyl(a, b, 0.45 * d, n=12)
        out.append((f"Top leg {i + 1}", piece, "chain" if kind == "chain" else "wire" if kind == "wire" else "round"))
    if tops:
        hk = (R0 @ np.r_[np.asarray(tops[0].top, float), 1.0])[:3]
        bar = max(0.012, 1.6 * d0)
        link = SH.master_link(bar, 8 * bar, 4.5 * bar)
        T = np.eye(4)
        T[:3, 3] = hk - np.asarray(link.points["bottom"], float)
        out.append(("Link", link.moved(T), "chain"))
    return out


def _fit_height(m, plan, wll_t: float) -> np.ndarray:
    """4 x 4 along z: G1's spreader shape (its padeyes' holes ``eye`` above / below the beam) moved and stretched so its
    bottom holes lie at the plan's bottom padeyes' height and its top holes at the top ones' – where the hang put the
    slings' and the top legs' ends."""
    eye = float(SH.padeye(wll_t * 0.6, base=False).points["eye"][2])
    z_b = float(m.points["bottom"][2]) - eye
    z_t = float(m.points["top"][2]) + eye
    pb = float(np.mean([float(b[2]) for b in plan["bottom"]]))
    pt = float(np.mean([float(t[2]) for t in plan["top"]])) if plan["top"] else pb + (z_t - z_b)
    a = (pt - pb) / (z_t - z_b) if pt - pb > 1e-3 else 1.0
    M = np.eye(4)
    M[2, 2], M[2, 3] = a, pb - a * z_b
    return M


def point_pieces(scene, ld, res) -> list:
    """Task 0656a: [(name, mesh in the load's rest frame, material kind)] Put on the load draws for the lift points beside
    slings round a part: a shackle and a sling each, and the link on the hook (with a spreader ``spreader_pieces`` has it)."""
    mx = getattr(res, "mixed", None)
    if mx is None or res.hang is None:
        return []
    from ..core import lifting_hook as LH
    from . import lifting_rig as RG
    from . import gear_lug
    g, look, out = LS.flatten(_graph(ld)), RG.lookup(scene), []
    R0 = np.linalg.inv(np.asarray(res.hang.poses[0], float))
    d = 0.016
    for p, pin, axis, lug, size in _pins(ld, res):
        if lug is not None:
            back = R0[:3, :3]
            M = gear_lug.place((R0 @ np.r_[pin, 1.0])[:3], back @ lug, back @ axis, size)
            out.append((f"Lug {p.name}", gear_lug.parts(size, M)[0][2], "spreader"))
        if p.snap is not None:
            out.append((f"Shackle {p.name}", SH.shackle_of(max(0.33, p.shackle.wll / 1000.0)).moved(p.snap.frame),
                        "shackle"))
        d = float(LS.numbers(g.node(p.leg), look).diameter or 0.016)
        k = g.kind(p.leg)
        a = np.asarray(p.crown, float)
        b = (R0 @ np.r_[np.asarray(mx.leg(p.name).top, float), 1.0])[:3]
        hooked = _hook_node(ld, p) is not None
        # its end through the hole, as Hang on the hook (task 0926), or round the shackle's bow; a real leg (task 0825b)
        mat, own, _colour = point_look(ld, p.leg)
        low = _in_hole(ld, p, b, a, p.point.axis, b) if p.shackle is None else \
            LH.Bar(a, -p.snap.frame[:3, 2], p.snap.frame[:3, 0], r=(p.shackle.bar or 0.85 * p.shackle.pin) / 2)
        if p.shackle is None or hooked:
            low, hook = _on_hook(ld, p, low, b)           # task 0930b: its hook between them
            if hook is not None:
                out.append((f"Hook {p.name}", hook(LH.NEAR), "shackle"))
        u = LH._unit(b - low.top)
        up = LH.Bar(b, u, LH._unit(np.cross(u, low.ax if abs(float(u @ low.ax)) < 0.9 else p.point.axis)),
                    r=0.8 * d, R=3.6 * d)
        leg = LH.leg(mat, up, low, own, LH.NEAR)
        out.append((f"Leg {p.name}", GS.whole(leg) if k in ("chain", "wire") else SH.join(*[m for _s, m in leg]),
                    "chain" if k == "chain" else "wire" if k == "wire" else "round"))
    if getattr(res, "spreader", None) is None:
        bar = max(0.012, 1.6 * d)
        link = SH.master_link(bar, 8 * bar, 4.5 * bar)
        T = np.eye(4)
        T[:3, 3] = (R0 @ np.r_[np.asarray(res.hang.hook, float), 1.0])[:3] - np.asarray(link.points["bottom"], float)
        out.append(("Link", link.moved(T), "chain"))
    return out


def draw_spreader(scene, ld, res, parent=None) -> list:
    """Task 0655a: the spreader above the wraps (``spreader_pieces``), its top legs and the master link, parented to the
    first end's part (``parent``: another object) in its own coordinates, named ``FR gear <load> Spreader`` … and
    tagged ``SPREADER_KEY`` – ``take_off`` removes them with the wraps. [] without a spreader. Task 0656a: with them the
    lift points' shackles and slings (``point_pieces``)."""
    from . import lifting_rig as RG
    got = spreader_pieces(scene, ld, res) + point_pieces(scene, ld, res)
    if not got:
        return []
    part = parent
    if part is None:
        for path in res.paths:
            p = point_of(ld, path.end)
            if p is not None and p.obj is not None:
                part = p.obj
                break
    if part is None:
        return []
    Mi = np.linalg.inv(rest_world(ld, part))
    plan = getattr(res, "plan", None) or {}
    out = []
    for name, m, mat in got:
        out.append(_plain(f"FR gear {ld.name} {name}", m, Mi, mat, part, scene, ld,
                          {"piece": name, "node": plan.get("node", "")}))
    return out


def drawn(ld) -> list:
    """The load's drawn wraps."""
    return [r.obj for r in ld.rig_objects if r.obj is not None and KEY in r.obj]


def drawn_spreader(ld) -> list:
    """The spreader, its top legs and link drawn above the load's wraps (task 0655a)."""
    return [r.obj for r in ld.rig_objects if r.obj is not None and SPREADER_KEY in r.obj]


def take_off(ld) -> None:
    """Remove the load's drawn wraps and the spreader drawn above them (only those: the lift points' rigging stays)."""
    for i in reversed(range(len(ld.rig_objects))):
        ob = ld.rig_objects[i].obj
        if ob is not None and KEY not in ob and SPREADER_KEY not in ob:
            continue
        if ob is not None:
            me = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
        ld.rig_objects.remove(i)


def words(res) -> list:
    """[(text, "bad" / "warn" / "ok")] – the rating's checks of every sling (red = "bad": only those stop Put on the
    load, ``core/lifting_wrap.blocks`` – the owner's pick 4) and the hang's notes."""
    out = []
    for path in res.paths:
        for st, text in (path.rating.checks if path.rating else []):
            out.append((text, {LW.RED: "bad", LW.AMBER: "warn"}.get(st, "ok")))
    if getattr(res, "mixed", None) is not None:          # task 0656a: the lift points', and off level
        out += res.mixed.words
    out += [(n, "ok") for n in res.notes]
    return out


def put_on(scene, ld, hook=None) -> dict:
    """Put on the load for a set with round-part ends: solve, draw (the old wraps taken off first), the words.
    {"result", "objects" (the wraps), "spreader" (task 0655a: the spreader, top legs and link drawn above them), "words",
    "blocked", "ms"}. Red checks (``blocked``) draw nothing. Raises ValueError. Task 0833a: with the load's contingency,
    as Hang on the hook."""
    t0 = time.perf_counter()
    res = solve(scene, ld, hook, factor=round(float(ld.contingency), 6), level=True)
    take_off(ld)
    mx = getattr(res, "mixed", None)
    blocked = res.blocked if mx is None else mx.blocked
    if mx is not None and not blocked:                   # task 0656a: as it hangs now, so Hang on the hook takes the same
        for p in ld.points:
            L = next((q.length for q in mx.points if q.node == p.node), None)
            if L is not None:
                p["length"] = float(L)               # (not through its update: that would work the set out again)
    obs = [] if blocked else draw(scene, ld, res)
    sp = [] if blocked else draw_spreader(scene, ld, res)
    from . import condition                              # task 0921a: as worn as the load's gear was chosen
    condition.follow_gear(scene, ld)
    return {"result": res, "objects": obs, "spreader": sp, "words": words(res), "blocked": blocked,
            "ms": (time.perf_counter() - t0) * 1000.0}


# ---------------------------------------------------------------------------------------------------------------------
# after a model update, the spots' checks, over the balance point

def check_spots(ld) -> list:
    """[(state, words)] for the ends whose part changed under the spot (amber) or is gone (red)
    (``core/lifting_wrap.spot_words``)."""
    out = []
    g = _graph(ld)
    for nid in end_ids(g):
        p = point_of(ld, nid)
        if p is None:
            continue
        name = (g.node(nid) or {}).get("name", "")
        if p.obj is None or p.obj.name not in bpy.data.objects or p.obj.type != "MESH":
            out.append(LW.spot_words(name, gone=True))
            continue
        me = p.obj.data
        key = (*build.mesh_id(me), len(me.vertices), len(me.polygons), tuple(round(float(x), 7) for x in p.co))
        far = _SPOT.get(key)
        if far is None:                     # task 0689 (review 0667 slings #4): once per mesh and spot, not per redraw
            V, T = mesh_local(p.obj)
            far = _SPOT[key] = bool(LW.spot_distance(V, T, np.asarray(p.co, float)) > LW.CHANGED)
        if far:
            out.append(LW.spot_words(name))
    return out


def after_model_update(scene, by_uid) -> list:
    """The load's parts are new objects (``lifting.after_model_update`` – the hang's constraints are off for this):
    each wrap goes to its part's new object (the part's uid, task 0345); a changed or lost spot is said; a set that was
    put on is put on again (the owner's answer of 11 Dec: the spot is kept, the wrap is derived). Returns notes."""
    forget()
    from . import gear_rating                    # task 0833a: another shape under the same name is worked out again
    gear_rating.forget()
    notes = []
    kept = {o.as_pointer() for o in by_uid.values() if o is not None}
    for ld in lifting.plan(scene).loads:
        if not len(ld.wraps):
            continue
        for w in ld.wraps:
            ob = w.obj
            if ob is None or ob.as_pointer() in kept:
                continue
            uid = ob.get(build.PROP_UID)
            new = by_uid.get(uid) if uid is not None else None
            if new is not None and new != ob:
                w.obj = new
            elif new is None:
                w.obj = None                     # the part is gone in the new revision
        ids = set(points_of(ld))                 # task 0656a: the set's lift points go to the new parts with them
        for p in ld.points:
            ob = p.obj
            if p.node not in ids or ob is None or ob.as_pointer() in kept:
                continue
            uid = ob.get(build.PROP_UID)
            p.obj = by_uid.get(uid) if uid is not None else None
        was = drawn(ld)
        hooks = [json.loads(o[KEY]).get("hook") for o in was]
        probs = check_spots(ld)
        lost = points_gone(ld) if ids else []
        if lost:
            probs = probs + [(LW.RED, gone_words(lost))]
        for _st, text in probs:
            notes.append(f"Lifting load '{ld.name}': {text}")
        if not was:
            continue
        if ld.rig_state != "NONE" and not probs:
            notes += _again_on_hook(scene, ld, was, hooks[0])
            continue
        take_off(ld)
        if probs:
            notes.append(f"Lifting load '{ld.name}': its slings round a part were taken off – put them on again once "
                         "the spots are picked.")
            continue
        try:
            put = put_on(scene, ld, hook=hooks[0] if hooks and hooks[0] is not None else None)
        except ValueError as exc:
            notes.append(f"Lifting load '{ld.name}': its slings round a part could not be put on again: {exc}")
            continue
        if put["blocked"]:
            bad = next((t for t, s in put["words"] if s == "bad"), "")
            notes.append(f"Lifting load '{ld.name}': its slings round a part were not put on again: {bad}")
    return notes


def _again_on_hook(scene, ld, was, hook) -> list:
    """Task 0817: after a model update, the slings round the parts of a load that hangs on a hook (or was set down from
    it) drawn again. The spreader, its top legs and the link hang on the hook, not on the load: they are still there
    and stay as they are (they were drawn a second time). Returns notes."""
    slings = [o for o in was if "end" in json.loads(o[KEY])]
    if slings and all(_still_fits(ld, o) for o in slings):       # nothing changed where they hold: they stay as drawn
        for ob in slings:
            info = json.loads(ob[KEY])
            part = point_of(ld, info["end"]).obj
            if ob.parent != part:
                ob.parent = part
                ob.matrix_parent_inverse = Matrix.Identity(4)
            M = np.linalg.inv(rest_world(ld, part)) @ np.asarray(info["rest"], float)
            ob.matrix_basis = Matrix.Identity(4) if np.allclose(M, np.eye(4), atol=1e-5) else Matrix(M.tolist())
        return []
    hidden = [(o.hide_viewport, o.hide_render) for o in was][0]
    seats = _seats_kept(slings)                 # task 0813: they lie in the hook or its shackles, which stay
    try:
        res = solve(scene, ld, hook, factor=float(ld.contingency))
    except ValueError as exc:
        take_off(ld)
        return [f"Lifting load '{ld.name}': its slings round a part could not be put on again: {exc}"]
    take_off(ld)
    if res.blocked:
        bad = next((t for t, st in words(res) if st == "bad"), "")
        return [f"Lifting load '{ld.name}': its slings round a part were not put on again: {bad}"]
    for ob in draw(scene, ld, res, seats=seats):
        ob.hide_viewport, ob.hide_render = hidden
    if _moved_under(ld, res):
        return [f"Lifting load '{ld.name}': the new revision changed it where its slings hold it – press Hang on the hook "
                "again (8 Lifting plan > Rigging)."]
    return []


def _moved_under(ld, res, tol: float = 0.002) -> bool:
    """The slings hold the load at another place than when it was hung (m, in the load's rest frame)."""
    try:
        old = {lg["name"]: lg["bottom_rest"] for lg in json.loads(ld.rig_result or "{}").get("legs", [])}
    except (ValueError, KeyError, TypeError):
        return False
    if res.hang is None or not old:
        return False
    Pi = np.linalg.inv(np.asarray(res.hang.poses[0], float))
    return any(lg.name in old and np.linalg.norm((Pi @ np.r_[np.asarray(lg.bottom, float), 1.0])[:3]
                                                 - np.asarray(old[lg.name], float)) > tol for lg in res.hang.legs
               if not lg.at_hook or getattr(res, "plan", None) is None)


def balance(scene, ld, nid: str | None = None) -> float:
    """Over the balance point: the end ``nid`` (default: the last) moved along its part so the load hangs level
    (``core/lifting_wrap.balance``), its spot stored; returns the pitch left (degrees). The caller pushes the undo
    step. Raises ValueError in words."""
    es, kg, cog, plan = _setup(scene, ld, with_plan=True)
    ids = [e.node for e in es]
    nid = nid or ids[-1]
    if nid not in ids:
        raise ValueError("Pick the sling round a part to move first.")
    i = ids.index(nid)
    hang = {}
    try:
        if plan is None:
            hook = hook_over(es, cog)
        else:                                       # task 0655a: the spreader stays where it was put, the end moves
            hook = hook_over_spreader(es, cog, plan)
            ports, kw = spreader_args(es, plan)
            pls = point_legs(scene, ld, hook, typed=typed_lengths(ld))
            M, hang, _names = LW.spreader_hang(es, ports, **kw, more=[(p.point.centre, p.port) for p in pls])
        if points_of(ld):                           # task 0656a: the lift points hold the load too
            from ..core import lifting_mixed as MX
            if plan is None:
                pls, M = point_legs(scene, ld, hook, typed=typed_lengths(ld)), None
            hang["legs"] = list(hang.get("legs", [])) + MX.legs_at_rest(pls, hook, None if plan is None else plan["bottom"], M)
        s, left = LW.balance(es, kg, cog, hook, index=i, **hang)
    except LW.WrapError as exc:
        raise ValueError(str(exc)) from exc
    LW.prepare(es[i])
    a = np.asarray(es[i].sec.n, float)
    p = point_of(ld, nid)
    M = rest_world(ld, p.obj)
    world = (M @ np.r_[np.asarray(p.co, float), 1.0])[:3] + a * s
    p.co = tuple((np.linalg.inv(M) @ np.r_[world, 1.0])[:3])
    lifting._READ.clear()
    return float(left)
