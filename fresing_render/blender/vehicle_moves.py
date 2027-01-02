"""Ready moves of a truck, a trailer or a van (task 0884j): ``core/vehicle_moves.py``'s list made into joints and lead motions, its scenes into steps.

``make(scene, ob)`` puts one of the app's vehicles on its wheels (``vehicle_combos.ready``), gives every part that moves an ordinary joint and every move an
ordinary **lead motion**: a slider with named stops, in 4 Motion > Ready moves, in the Lead motions menu, on the 3D page and on the time line. Nothing here is
a kind of step of its own: a scene is Lead motion steps and Drive steps that can be changed like any other.

A lead motion made here says so: ``made_by`` = "moves:<the vehicle's id>:<the move>"; a joint has ``motion["fr_moves"]`` = "<id>:<axis>". What others call:
tasks/0884/MOVES-API.md."""

from __future__ import annotations

from dataclasses import dataclass

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from ..core import lead_motions as L, vehicle_moves as M, vehicle_rig as V
from . import build, drive, joints, lead_motions as LM, logic, vehicle_combos as VC, vehicle_rig as VR

TAG = "fr_moves"                          # on a joint's motion: "<rig id>:<axis>"
BY = "moves:"                             # a lead motion's ``made_by``
LOOKS = 14                                # places along a move where it is asked what is in the way
TOUCH = 0.03                              # m: what comes no deeper than this only touches


# ------------------------------------------------------------------------------------------------------------ which vehicle

def rig_of(scene, ob):
    """The vehicle on its wheels that ``ob`` belongs to, or None (a joint or a part of it counts)."""
    while ob is not None:
        rig = VR.of_top(scene, ob)
        if rig is not None:
            return rig
        ob = ob.parent
    return None


def top_of(scene, ob):
    """The vehicle ``ob`` is, or is a part of: one of the app's own, on its wheels or not. None = no such thing."""
    from . import vehicles
    while ob is not None:
        if vehicles.is_vehicle(ob):
            return ob
        ob = ob.parent
    return None


def can(ob) -> bool:
    from . import vehicles
    return ob is not None and vehicles.is_vehicle(ob)


def listed(scene) -> list:
    """The vehicles that have their moves, as rigs."""
    ids = {m.made_by.split(":")[1] for m in scene.fresing.lead_motions if m.made_by.startswith(BY)}
    return [r for r in VR.rigs(scene) if r.uid in ids and r.top is not None]


def short_name(top) -> str:
    """"Tipper, half round, steel, semi-trailer, 3 axles" -> "Tipper": what its sliders and joints are called after."""
    return drive.shown_name(top).split(",")[0].strip() or "Vehicle"


def moves_of(scene, rig) -> list:
    """[(the move's id, its lead motion)] in the order of the list."""
    if rig is None:
        return []
    head = f"{BY}{rig.uid}:"
    return [(m.made_by[len(head):], m) for m in scene.fresing.lead_motions if m.made_by.startswith(head)]


def move(scene, rig, ident: str):
    return next((m for i, m in moves_of(scene, rig) if i == ident), None)


def joints_of(scene, rig) -> dict:
    """{axis: joint}, the wheels' own landing legs too."""
    head, out = f"{rig.uid}:", {}
    for j in scene.fresing.joints:
        t = j.motion.get(TAG, "") if j.motion is not None else ""
        if isinstance(t, str) and t.startswith(head):
            out[t[len(head):]] = j
    legs = VR.joint(scene, rig, "legs")
    if legs is not None:
        out["legs"] = legs
    return out


# ---------------------------------------------------------------------------------------------------------- what it can do

def look(top) -> M.Vehicle:
    """What ``core.read`` wants to know of a vehicle, from its choices."""
    from . import vehicles
    sp = vehicles.spec(top)
    lib = vehicles._library(sp, True)
    meta = vehicles.meta_of(lib)
    names, d = {}, vehicles.SP.design_of(sp)
    lay = d.frame.layout(sp) if d is not None and d.frame is not None else None
    if hasattr(lay, "moves"):
        names = {q["node"]: q["name"] for q in lay.moves()}
    nodes = tuple(k[5:] for k in lib if k.startswith("near:"))
    axles = meta["axles"]
    semi = "fifth_wheel" in str(vehicles.SP.trait(sp, "hitch"))
    springs, lifts = None, ()
    if axles and max(a["r"] for a in axles) > .37 and "dolly" not in nodes:              # (a car's or a van's wheel is smaller: steel springs)
        hitch = vehicles.SP.trait(sp, "hitch")
        rear = min(a["x"] for a in axles)
        if hitch is not None and semi:
            springs = (float(hitch[1][0]), float(hitch[1][2]), sum(a["x"] for a in axles) / len(axles))
        elif hitch is None and len(axles) > 1:
            front = max(axles, key=lambda a: a["x"])
            springs = (float(front["x"]), float(front["r"]), float(rear))
        if hitch is not None and semi and lay is not None and hasattr(lay, "lifted") and not lay.lifted and lay.A.id == "beam" and 2 <= len(axles) <= 3 and not lay.C.turns:
            lifts = (1,)
    # The driveline already follows the wheels. It has no hand sliders.
    doors, plates = {n: d for n, d in meta["doors"].items() if d["how"] != "spin"}, {}
    for n in [n for n in doors if (M.known(n) or _NONE).id == "tail_lift" and f"near:{n}" in lib]:
        got = _plate(lib[f"near:{n}"], doors[n])
        if got is None:                                                    # (chosen "at the floor" or "on the ground": it is drawn lying and stays there)
            del doors[n]
        else:
            plates[n] = got
    return M.Vehicle(doors, nodes, names, dict(vehicles.SP.get(sp["kind"]).pose(sp)), springs, lifts, plates)


_NONE = M.Known("", "", "")


def _plate(shape, door) -> tuple | None:
    """(how far a tail lift's plate reaches below its hinge, how far to the rear) when it lies flat; its shape is drawn standing up. None = it is drawn lying."""
    from . import vehicle_pieces as pieces, vehicles
    parts = [(shape, np.eye(4))]
    if pieces.ROWS in shape:                                               # put together from shared shapes
        level = shape[vehicles.PART + "_level"].partition(":")[0]
        have = {o[pieces.PIECE]: o for o in bpy.data.objects if o.get(pieces.PIECE) and o.library is None and o.get(vehicles.PART + "_level") == level}
        parts = [(have[key], A) for key, A in pieces.places(shape) if key in have]
    P = np.concatenate([_tree(o.data)[0] @ A[:3, :3].T + A[:3, 3] for o, A in parts])
    size = np.ptp(P, axis=0)
    if size[0] > size[2]:
        return None
    a = np.radians(abs(float(door["far"])))                                # it folds out to the rear: what stood up points back, its rear face down
    x, z = P[:, 0] * np.cos(a) - P[:, 2] * np.sin(a), P[:, 0] * np.sin(a) + P[:, 2] * np.cos(a)
    return max(float(-z.min()), 0.0), max(float(-x.min()), 0.0)


def make(scene, ob):
    """Give the vehicle ``ob`` its moves. -> its rig. Made before: made again as the vehicle is now, sliders where they stood. RuntimeError in words."""
    from . import animation, vehicles
    top = top_of(scene, ob)
    if top is None:
        raise RuntimeError("Select one of the app's trucks, trailers or vans first")
    drive.still(scene)
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    rig = VC.ready(scene, top)
    uid, top = rig.uid, rig.top
    was = {i: float(m.position) for i, m in moves_of(scene, rig)}
    if was:
        remove(scene, rig)
        rig = VR.by_uid(scene, uid)
    v = look(top)
    js, name = M.axes(v), short_name(top)
    ms = M.moves(v, js)
    if not ms:
        raise RuntimeError(f"Nothing on '{name}' moves but its wheels")
    obs = {o[vehicles.PART]: o for o in vehicles._own_objects(top)}
    legs, shift = VR.joint(scene, rig, "legs"), VC.legs_value(rig, False)
    rows = {"legs": (legs.name, shift or 0.0)} if legs is not None else {}               # axis -> (joint, its value where the axis says 0)
    _at_rest(top, obs, v, skip=("legs",) if legs is not None else ())
    F = Matrix(np.array(VR.frame(rig), float).tolist())
    moving = {}
    with joints._batch(scene, objs=[top, *obs.values()]):
        W = joints.world_of(scene, top) @ F
        for a in js:
            if a.key in rows:
                continue
            base = moving[a.on] if a.on in moving else top
            j = joints.create(scene, a.kind, [obs[n] for n in a.parts if n in obs], W @ Vector(a.at), W.to_3x3() @ Vector(a.dir), name=f"{name} {a.name}", base=base,
                              ref=base, stack=False, allow_empty=True)
            _limits(j, a)
            j.motion[TAG] = f"{uid}:{a.key}"
            rows[a.key], moving[a.key] = (j.name, 0.0), j.motion
        mine = VR.joints_of(scene, rig)
        if "air" in moving:                                                              # what the wheels' set-up put on the vehicle leans with its body
            for k in ("legs", "steer"):
                if k in mine and mine[k].frame.parent == top:
                    VR._reseat(scene, mine[k], moving["air"])
        for i in v.lifts:                                                                # an axle that lifts takes its wheels along
            for k, j in mine.items():
                if k.startswith((V.key(i - 1, "L"), V.key(i - 1, "R"))) and j.frame.parent == top:
                    VR._reseat(scene, j, moving[f"axle{i}.up"])
        for a in js:
            if a.by and a.key in rows and a.by in rows:
                joints.set_table(scene, joints.find(scene, rows[a.key][0]), rows[a.by][0], a.xs, a.ys, f"moves:{name}")
    with LM.quiet():
        for m in ms:
            lm = LM.add(scene, f"{name}: {m.title}", [_row(r, rows) for r in m.rows if r.axis in rows], m.seconds, m.says)
            lm.made_by = f"{BY}{uid}:{m.id}"
            LM.set_stops(lm, [L.Stop(s.name, s.at) for s in m.stops])
    for i, lm in moves_of(scene, VR.by_uid(scene, uid)):
        LM.set_position(lm, was.get(i, _stands(scene, lm, i, legs, next(m.rest for m in ms if m.id == i))))
    joints._update(scene)
    return VR.by_uid(scene, uid)


def _stands(scene, lm, ident: str, legs, rest: float) -> float:
    """Where a new slider starts: as the vehicle was made; its legs as they stand (a coupled trailer's are up)."""
    if ident != "legs" or legs is None:
        return rest
    r, v = lm.rows[0], joints.get_value(joints.find(scene, lm.rows[0].joint))
    return 100.0 * min(max((v - r.v0) / ((r.v1 - r.v0) or 1.0), 0.0), 1.0)


def _row(r: M.Row, rows: dict) -> L.Row:
    j, zero = rows[r.axis]
    return L.Row(j, r.v0 + zero, r.v1 + zero, r.start, r.end, r.easing)


def _limits(j, a: M.Axis) -> None:
    joints.set_limits(j, min(a.lo, a.hi) - 1e-6, max(a.lo, a.hi) + 1e-6)


def _at_rest(top, obs: dict, v: M.Vehicle, skip=()) -> None:
    """Every part that moves as its shape was drawn: joint value 0. (``vehicles._add_parts`` turned those that stand open.)"""
    for n, d in v.doors.items():
        if n in obs and n not in skip and n not in M.NOT_MOVES and v.now.get(n):
            on = d.get("on") if d.get("on") in obs else ""
            o = obs[n]
            o.rotation_euler = (0.0, 0.0, 0.0)
            o.location = Vector(d["pivot"]) - (Vector(v.doors[on]["pivot"]) if on in v.doors else Vector((0.0, 0.0, 0.0)))
    bpy.context.view_layer.update()


def remove(scene, rig) -> None:
    """Take a vehicle's moves away: the lead motions with their steps' joints; the vehicle stands as it was made and keeps its wheels."""
    uid, top = rig.uid, rig.top
    for _i, m in moves_of(scene, rig):
        m.made_by, m["name"] = f"{BY}{uid}:gone", m.name
    for k in reversed(range(len(scene.fresing.lead_motions))):
        if scene.fresing.lead_motions[k].made_by == f"{BY}{uid}:gone":
            LM.remove(scene, k)
    mine = {k: j.name for k, j in joints_of(scene, VR.by_uid(scene, uid)).items() if k != "legs"}
    tagged = [joints.find(scene, n).motion for n in mine.values()]
    with joints._batch(scene, objs=[top]):
        for j in VR.joints_of(scene, VR.by_uid(scene, uid)).values():
            if j.frame.parent in tagged:
                VR._reseat(scene, j, top)
    joints.remove_many(scene, list(mine.values()))
    joints._update(scene)


def stale(scene, rig) -> str:
    """Why a vehicle's moves must be made again ("" = they fit)."""
    if rig is None or rig.top is None:
        return "The vehicle is gone"
    for _i, m in moves_of(scene, rig):
        if any(joints.find(scene, r.joint) is None for r in m.rows if r.kind != "LEAD"):
            return "A joint of these moves is gone: press Make them again"
    return ""


# ------------------------------------------------------------------------------------------------------- what is in the way

@dataclass(frozen=True)
class Meets:
    at: float                            # the slider's %: up to here nothing is in the way
    part: str                            # what moves, in words
    what: str                            # what it meets
    ground: bool = False

    @property
    def words(self) -> str:
        if self.at <= 0.5:
            return f"{self.part}: {self.what} is in the way right from the start"
        return f"{self.part}: {self.what} is in the way at {self.at:.0f} %"


def _tree(me) -> tuple:
    """(points (n, 3), triangles) of a mesh."""
    P = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", P)
    me.calc_loop_triangles()
    T = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", T)
    return P.reshape(-1, 3).astype(float), T.reshape(-1, 3)


def _shapes(obs) -> list:
    """[(object, points in its own coordinates, triangles)] of what parts of a vehicle show."""
    from . import vehicles
    out = []
    for o in obs:
        got = vehicles.solid(o)
        for me, A in [(o.data, np.eye(4))] if got is None else [(c.data, np.array(A)) for c, A in got]:
            if len(me.polygons):
                P, T = _tree(me)
                out.append((o, P @ A[:3, :3].T + A[:3, 3], T))
    return out


def _with(scene, top) -> set:
    """The names of everything that belongs to a vehicle and to what hangs with it: that is made to fit."""
    tops = {top}
    for c in VC.living(scene):
        if top in (c.puller, c.trailer):
            tops |= {c.puller, c.trailer}
    out = set()
    for t in tops:
        out |= {o.name for o in [t, *t.children_recursive]}
    return out


def _parts_moved(scene, lm) -> list:
    """The vehicle's parts a lead motion moves."""
    from . import vehicles
    js = [joints.find(scene, r.joint) for r in lm.rows if r.kind != "LEAD"]
    more = [f for j in js if j is not None for f in [j, *joints.all_followers(scene, j)]]
    return list(dict.fromkeys(o for j in more for o in _below(j.motion) if o.type == "MESH" and vehicles.PART in o))


def _held_back(scene, rig, lm):
    """What another move of the vehicle itself must do first (doors behind a tail lift that is folded up), or None."""
    ident = lm.made_by.split(":")[-1]
    for i, other in moves_of(scene, rig):
        need = M.FIRST.get((ident, i))
        if need is not None and other.position < need - 0.5:
            title = other.name.rpartition(": ")[2]
            return Meets(0.0, lm.name.rpartition(": ")[2], f"the {title.lower()}")
    return None


def in_the_way(scene, rig, lm, to: float | None = None, frm: float | None = None):
    """What a move meets where the vehicle stands now, going from ``frm`` (its slider) to ``to`` (100 %): a ``Meets``, or None. The sliders stay where they are.
    The vehicle's own parts and what is coupled to it are left out; a part may touch what it meets by ``TOUCH``."""
    keep = float(lm.position)
    a, b = keep if frm is None else float(frm), 100.0 if to is None else float(to)
    held = {r.joint: joints.get_value(joints.find(scene, r.joint)) for r in lm.rows if r.kind != "LEAD" and joints.find(scene, r.joint) is not None}
    if not held or abs(a - b) < 1e-6:
        return None
    got = _held_back(scene, rig, lm) if b > a else None
    if got is not None:
        return got
    shapes = _shapes(_parts_moved(scene, lm))
    core_, lib = LM.to_core(lm), LM.lib_of(scene)
    at, places = [a + (b - a) * i / LOOKS for i in range(LOOKS + 1)], []
    try:
        for p in at:
            for n, x in L.values(core_, p, lib).items():
                if n in held:
                    joints.set_value(joints.find(scene, n), x)
            bpy.context.view_layer.update()
            places.append([np.array(logic.world(o), float) for o, _P, _T in shapes])
    finally:
        for n, x in held.items():
            joints.set_value(joints.find(scene, n), x)
        bpy.context.view_layer.update()
    return _first(scene, rig, shapes, places, at)


def in_the_film(scene, anim) -> list:
    """[(step's name, seconds in the film, ``Meets``)] of every ready move in the built animation, where its vehicle stands at that time."""
    from . import animation
    out, keep, fps = [], scene.frame_current, animation.fps_of(anim)
    try:
        for b in anim.blocks:
            lm = scene.fresing.lead_motions.get(b.lead) if b.enabled and b.kind == "LEAD" else None
            rig = VR.by_uid(scene, lm.made_by.split(":")[1]) if lm is not None and lm.made_by.startswith(BY) else None
            if rig is None or rig.top is None:
                continue
            f0, f1 = 1 + b.start * fps, 1 + (b.start + b.duration) * fps
            shapes, places = _shapes(_parts_moved(scene, lm)), []
            for i in range(LOOKS + 1):
                scene.frame_set(int(round(f0 + (f1 - f0) * i / LOOKS)))
                places.append([np.array(logic.world(o), float) for o, _P, _T in shapes])
            scene.frame_set(int(round(f0)))
            got = _first(scene, rig, shapes, places, [100.0 * i / LOOKS for i in range(LOOKS + 1)])
            if got is not None:
                out.append((animation.block_label(b), b.start + b.duration * got.at / 100.0, got))
    finally:
        scene.frame_set(keep)
    return out


def _first(scene, rig, shapes: list, places: list, at: list):
    """The first place along ``at`` where a shape runs into something it did not touch at the start."""
    from . import ground_drag as GD
    if not shapes:
        return None
    g = GD.Ground(scene, _with(scene, rig.top))
    pts, trees, begin = [_dense(P, T) for _o, P, T in shapes], {}, set()
    for i in range(len(at)):
        for (o, P, T), D, W in zip(shapes, pts, places[i]):
            for w, name in _hits(g, P, T, D, W, trees):
                if i == 0:
                    begin.add((o.name, w))
                elif (o.name, w) not in begin:
                    return Meets(at[i - 1], _part_words(rig, o), name, w < 0)
    return None


def _below(ob) -> list:
    out, todo = [], [ob]
    while todo:
        o = todo.pop()
        out.append(o)
        todo += list(o.children)
    return out


def _part_words(rig, o) -> str:
    from . import vehicles
    n = o[vehicles.PART]
    return look(rig.top).names.get(n) or M.plain(n)


def _dense(P, T, step: float = 0.25, most: int = 700) -> np.ndarray:
    """Points of a shape for the ground: its corners and points on its bigger faces."""
    q = P[T]
    big = np.nonzero(np.linalg.norm(q[:, 1] - q[:, 0], axis=1) + np.linalg.norm(q[:, 2] - q[:, 0], axis=1) > step)[0]
    more = [q[big].mean(axis=1)] + [(q[big, i] + q[big, (i + 1) % 3]) / 2 for i in range(3)] if len(big) else []
    A = np.unique(np.round(np.concatenate([P, *more]), 3), axis=0)
    if len(A) > most:                                                      # the outermost are kept, the others thinned
        ends = np.unique(np.concatenate([[A[:, k].argmin(), A[:, k].argmax()] for k in range(3)]))
        A = np.concatenate([A[ends], A[np.linspace(0, len(A) - 1, most).astype(int)]])
    return A


def _hits(g, P, T, D, W, trees: dict) -> list:
    """[(who, its name)] a shape at ``W`` runs into: the ground's number is negative."""
    q = D @ W[:3, :3].T + W[:3, 3]
    lo, hi = q.min(0) + TOUCH, q.max(0) - TOUCH
    out = []
    low = q[q[:, 2] < lo[2] + 1.0]                                         # the ground: below what lies under it, asked from a little above
    z, who = g.under(low[:, :2], low[:, 2] + 0.4)
    deep = (who < 0) & (z - low[:, 2] > TOUCH)                             # (a thing on the ground is asked by its faces, below)
    if deep.any():
        out.append((int(who[deep][0]), "the ground"))
    if not len(g.lo) or (hi <= lo).any():
        return out
    for i in np.nonzero((g.lo < hi).all(axis=1) & (g.hi > lo).all(axis=1))[0].tolist():
        ob, inst = g.objs[i]
        M4 = np.array(ob.matrix_world if inst is None else inst[1], float)
        if i not in trees:
            me = ob.data if inst is None else inst[0]
            if me is None or not hasattr(me, "polygons") or not len(me.polygons):
                trees[i] = None
            else:
                QP, QT = _tree(me)
                QW = QP @ M4[:3, :3].T + M4[:3, 3]
                flat = QW[:, 2].max() - QW[:, 2].min() < TOUCH
                trees[i] = (BVHTree.FromPolygons(QW.tolist(), QT.tolist()), flat, float(QW[:, 2].max()))
        got = trees[i]
        if got is None:
            continue
        tree, flat, top = got
        if flat:                                                           # a painted line, a yard's slab: ground
            if (top - low[:, 2]).max(initial=0.0) > TOUCH:
                zz, w2 = g.under(low[:, :2], low[:, 2] + 0.4)
                if ((w2 == i) & (zz - low[:, 2] > TOUCH)).any():
                    out.append((-3, "the ground"))
            continue
        c = q.mean(0)
        size = np.maximum(q.max(0) - q.min(0), 1e-6)
        S = (P @ W[:3, :3].T + W[:3, 3] - c) * np.clip(1.0 - 2.0 * TOUCH / size, 0.2, 1.0) + c     # a little smaller: what only touches does not count
        if tree.overlap(BVHTree.FromPolygons(S.tolist(), T.tolist())):
            out.append((i, f"'{g.name(i)}'" if ob.type != "EMPTY" else g.name(i)))
    return out


# ------------------------------------------------------------------------------------------- on the ground: stops there, is not dragged

def _lift(scene, rig):
    """(the joint a tail lift goes down with, the joint of the air springs or None, the vehicle as ``look`` has it, the lift's part), or None."""
    if move(scene, rig, "tail_lift") is None:
        return None
    js, v = joints_of(scene, rig), look(rig.top)
    n = next((n for n in v.doors if f"{n}.down" in js), None)
    return (js[f"{n}.down"], js.get("air"), v, n) if n is not None else None


def _road(scene, own: set):
    """fn(x, y, z) -> the height of the road under a point: the first ground below it that is no part of the vehicles ``own``."""
    from . import ground_drag, maker_terrain, place, vehicles
    from mathutils import Vector
    dg, got, floor = bpy.context.evaluated_depsgraph_get(), {}, float(place.floor_z(scene))

    def at(x, y, z):
        key = (round(x, 2), round(y, 2))
        if key not in got:
            got[key], o = floor, Vector((x, y, z + 0.6))                   # (from above: a point may already be under it)
            for _i in range(40):
                hit, loc, _n, _f, ob, W = scene.ray_cast(dg, o, Vector((0.0, 0.0, -1.0)), distance=50.0)
                if not hit:
                    break
                whose = vehicles.met(scene, ob, W) or ob
                if vehicles.of(whose) is None and whose.name not in own and (ground_drag._is_ground(ob.original) or maker_terrain.is_tile(ob.original)):
                    got[key] = float(loc.z)
                    break
                o = loc - Vector((0.0, 0.0, 1e-3))
        return got[key]
    return at


def _most(scene, rig, got, frame=None, lean=None, road=None) -> float:
    """How far the lift ``got`` (``_lift``) can go down where the vehicle stands."""
    down, air, v, n = got
    return M.plate_most(v, n, np.array(logic.world(rig.top), float) @ np.array(VR.frame(rig), float) if frame is None else frame,
                        (joints.get_value(air) if air is not None else 0.0) if lean is None else lean, road or _road(scene, _with(scene, rig.top)))


def _applied(scene, lm) -> None:
    """For ``lead_motions.APPLIED``: the plate stops on the road, also when the air springs go down under it."""
    ident = lm.made_by.split(":")[-1] if lm.made_by.startswith(BY) else ""
    rig = VR.by_uid(scene, lm.made_by.split(":")[1]) if ident in ("tail_lift", "air") else None
    got = _lift(scene, rig) if rig is not None and rig.top is not None else None
    if got is None:
        return
    down, air, v, n = got
    now, most = joints.get_value(down), _most(scene, rig, got)
    other = move(scene, rig, "tail_lift")
    want = next((x for q, x in LM.values_at(other, float(other.position)).items() if q == down.name), now)
    to = min(want, most) if ident == "air" and want > now else min(now, most)       # (they come up again: the plate goes along to where its slider has it)
    if abs(to - now) > 1e-6:
        joints.set_value(down, to)


def _note(scene, lm) -> str:
    """For ``lead_motions.NOTES``: the slider says "on the ground", the plate got there earlier."""
    if not lm.made_by.startswith(BY) or not lm.made_by.endswith(":tail_lift"):
        return ""
    rig = VR.by_uid(scene, lm.made_by.split(":")[1])
    got = _lift(scene, rig) if rig is not None and rig.top is not None else None
    if got is None:
        return ""
    down, air, v, n = got
    now, most = joints.get_value(down), _most(scene, rig, got)
    want = LM.values_at(lm, float(lm.position)).get(down.name, now)
    return "Rests on the ground" if want > most + 1e-5 and abs(now - most) < 1e-4 else ""


def key_values(keys, frames) -> np.ndarray:
    """What a joint's keys [(frame, value, interpolation …)] give at ``frames``, straight between two."""
    f, v = np.array([q[0] for q in keys], float), np.array([q[1] for q in keys], float)
    i = np.clip(np.searchsorted(f, frames, side="right") - 1, 0, len(f) - 1)
    held = np.array([q[2] == "CONSTANT" for q in keys])[i] | (i == len(f) - 1) | (np.asarray(frames) < f[0])
    return np.where(held, v[i], np.interp(frames, f, v))


def _frames(k, rig, frames) -> np.ndarray:
    """(n, 4, 4) where the vehicle is at ``frames`` in the film that is built."""
    from . import vehicle_drive
    if k.okeys.get(rig.top.name):
        return vehicle_drive._places(k, rig.top, rig, frames)
    return np.repeat((np.array(logic.world(rig.top), float) @ np.array(VR.frame(rig), float))[None], len(frames), 0)


def settle(k) -> None:
    """For ``animation.SETTLE``: no plate goes below the road in the film."""
    for rig in listed(k.scene):
        got = _lift(k.scene, rig)
        if got is None or got[0].name not in k.jkeys and (got[1] is None or got[1].name not in k.jkeys):
            continue
        down, air, v, n = got
        rows = [k.jkeys.get(j.name) or [(1, float(k.jstate.get(j.name, joints.get_value(j))), "CONSTANT", "AUTO")] for j in (down, air) if j is not None]
        last = int(max(q[0] for r in rows for q in r))
        frames = np.arange(1, last + 1)
        want = key_values(rows[0], frames)
        lean = key_values(rows[1], frames) if air is not None else np.zeros(len(frames))
        F = _frames(k, rig, frames)
        road, most, before = _road(k.scene, _with(k.scene, rig.top)), np.full(len(frames), np.inf), None
        for i in np.nonzero(want > 0.3)[0].tolist():                       # (far above the road nothing is asked)
            now = (np.round(F[i], 4).tobytes(), round(float(lean[i]), 6))
            most[i] = most[i - 1] if now == before else M.plate_most(v, n, F[i], float(lean[i]), road)
            before = now
        low = want > most + 1e-6
        if not low.any():
            continue
        keys = {q[0]: q for q in rows[0]}
        for i in np.nonzero(low)[0].tolist():
            keys[int(frames[i])] = (int(frames[i]), float(most[i]), "LINEAR", "AUTO")
        for i in np.nonzero(~low[1:] & low[:-1])[0].tolist():              # where it lets go of the ground its own way goes on
            keys.setdefault(int(frames[i + 1]), (int(frames[i + 1]), float(want[i + 1]), "LINEAR", "AUTO"))
        out = [keys[f] for f in sorted(keys)]
        out[-1] = (*out[-1][:2], "CONSTANT", "AUTO")
        k.jkeys[down.name] = out
        k.jstate[down.name] = out[-1][1]


def _goes_along(scene, ob, item) -> list:
    """The vehicles that move when ``ob`` drives (along ``item``): itself and what hangs behind it, less what it lets go right at the start: [(top, its pair)]."""
    out = [(ob, None)]
    let = {name for t, what, name in (VC.events(item) if item is not None else ()) if what == "PUT" and t != "END" and float(t) < 0.02}
    for c in VC.chain(scene, ob, VC.coupled_at(scene, item) if item is not None else None):
        if c.name in let:
            break
        out.append((c.trailer, c))
    return out


def _last_set(scene, k, b, names):
    """When the last step before ``b`` that moves one of these joints began (s), or None."""
    return next((x.start for x in reversed(LM._before(k.anim, b)) if LM._moves(scene, x) & names), None)


def dragged(scene, ob, item=None, k=None, b=None, f0: int = 0, f1: int = 0) -> str:
    """For ``drive.REFUSES``: what of a vehicle, or of what it pulls, would be dragged over the road, in words."""
    from . import animation
    for top, c in _goes_along(scene, ob, item):
        rig = rig_of(scene, top)
        for i, lm in moves_of(scene, rig):
            if i not in M.DRAGS:
                continue
            rows = [(r.joint, float(r.v0), float(r.v1)) for r in lm.rows if r.kind != "LEAD"]
            names = {r[0] for r in rows}
            if i == "legs":
                if c is None:
                    continue                                               # (only what is pulled has them up)
                if k is not None:                                          # coupling cranks them up by itself: what counts is a step after that
                    since = max((t for t, on, _n, name in VC._film(scene) if name == c.name and on and t <= b.start + 1e-6), default=None)
                    at = _last_set(scene, k, b, names)
                    if since is not None and (at is None or at < since) or not c.on and at is None:
                        continue
            now = {n: joints.get_value(joints.find(scene, n)) for n in names if joints.find(scene, n) is not None}
            stands = [now]
            if k is not None:
                fs = np.unique(np.linspace(f0, f1, 24).astype(int))
                v = {n: key_values(k.jkeys[n], fs) if n in k.jkeys else np.full(len(fs), float(k.jstate.get(n, x))) for n, x in now.items()}
                stands = [{n: float(q[t]) for n, q in v.items()} for t in range(len(fs))]
                for x in k.anim.blocks:                                    # a step that is worked out later but goes on while it drives
                    if x.enabled and x.kind == "LEAD" and x.lead == lm.name and f0 <= animation.frame_of(k.anim, x.start) < f1:
                        stands.append({**now, **LM.values_at(lm, LM.step_to(scene, x, lm)[0])})
            if any(M.on_ground(i, rows, q) for q in stands):
                _share, first, says = M.DRAGS[i]
                who = "" if top == ob else f" ('{drive.shown_name(top)}')"
                return f"{says}{who}. First comes a step that {first}"
    return ""


def register() -> None:
    from . import animation
    for fn, where in ((_applied, LM.APPLIED), (_note, LM.NOTES), (settle, animation.SETTLE), (dragged, drive.REFUSES)):
        if fn not in where:
            where.append(fn)


def unregister() -> None:
    from . import animation
    for fn, where in ((_applied, LM.APPLIED), (_note, LM.NOTES), (settle, animation.SETTLE), (dragged, drive.REFUSES)):
        if fn in where:
            where.remove(fn)


# ------------------------------------------------------------------------------------------------------------- the time line

def step(scene, lm, to: float, start: float | None = None, seconds: float | None = None, label: str = ""):
    """A Lead motion step from where the slider then is to ``to`` %, at the end of the film (or at ``start``). -> (animation, step)."""
    from . import animation
    a = animation.active(scene)
    if a is None:
        a = scene.fresing.animations.add()
        a.name = animation.unique_name(scene)
        scene.fresing.animations_index = len(scene.fresing.animations) - 1
    b = LM.add_step(scene, a, lm, 0.0, to, start, seconds, use_from=True, label=label)
    b.start_rule = "AFTER" if start is None else "AT"
    animation.resolve_times(a)
    return a, b
