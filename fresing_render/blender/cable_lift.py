"""Lift a cable over (task 0870d): the animation step in which a crane takes cables from a rack, one after another, and lays each
over a quadrant of a machine; from the picture it lets go the machine's own cable shows (``paths_ground.py``, task 0870b).

* **What is stored.** One ``FRCableLift`` per step (``scene.fresing.cable_lifts``, named by the step's ``cable_lift``): the crane, the
  rack, what holds the cable, and a row per cable – which one, where it lies on the rack, how high and how long.
* **Which cables.** Only cables that run over the clicked quadrant already (4 Motion > Cables and paths > From / into the ground): that
  cable is what a lifted one becomes, so it is drawn by one object from the first picture to the last. Before it is let go its points
  are those of ``core/lift_over.py`` (``drawn``, asked by ``paths_ground._work``), afterwards its own.
* **Build** (``bake``): the crane's joints get a value per frame, the slings a place per frame; the cables' films are worked out from
  the crane's real way (``core/cable_lift.py``) and kept in memory. Nothing runs in Python while playing or rendering, and nothing of it
  is stored but the last frame of each cable's lift (``until``): when only the cables are worked out again, the lifted pictures are taken
  from what is drawn.
* The machine must stand still until the last cable lies: else it is said and that cable shows as it is.

It looks right; it is no calculation of forces: the crane's load is checked in Lifting."""

from __future__ import annotations

import math
from types import SimpleNamespace
from typing import NamedTuple

import bpy
import numpy as np
from bpy.props import (CollectionProperty, EnumProperty, FloatProperty, FloatVectorProperty, IntProperty, PointerProperty,
                       StringProperty)
from mathutils import Matrix

from ..core import cable_lift as CL
from ..core import lift_over as LO
from ..core import units_text as ut
from ..core.words import plural
from . import build, joints, units_fields

KIND = "CABLE_LIFT"
TAG = "fr_cable_lift"                   # on the drawn slings: the name of their set
CABLE = "fr_cable_lift_of"              # … and on a sling that holds: its cable
COLLECTION = "FR cable lifts"
SLING_T = 3.0                           # t: the round slings drawn (a size to look at: nothing is worked out from it)
WIRE = 0.018                            # m: the wire rope over a cable grip
GRIP_LONG = 0.5                         # m
SLIDES = 0.1                             # friction on the rack and the machine: more, and a loose end catches on an edge as it is pulled off
RESTS = 0.02                            # m: a support this near a cable on the rack bears it
SKIN = 0.012                            # m: a lifted cable keeps this far off the machine's parts beside its quadrant
STILL = 0.003                           # m: the machine stands still when its cable moves less than this
_READY: dict = {}                       # (scene, cable) -> _Built, from this Build
_FILMS: dict = {}                       # a set's name -> (what it was made from, the films): the same Build again costs nothing
_BUSY = [0]
STATS = {"films": 0, "seconds": 0.0}


class CableLiftError(ValueError):
    """A sentence for the user."""


# ------------------------------------------------------------------------------------------------- what is stored

def _changed(self, context):
    """A time or a height was changed: the step's length follows."""
    if not _BUSY[0] and context is not None and context.scene is not None:
        retime_all(context.scene)
        changed(context.scene)


def changed(scene) -> None:
    """The film that is built no longer shows what is set here: "changed - Build & play"."""
    from . import animation
    a = next((x for x in scene.fresing.animations if x.name == scene.fresing.anim_baked), None)
    if a is not None and any(b.kind == KIND and b.enabled for b in a.blocks) and not scene.get(animation.STALE):
        scene[animation.STALE] = True


class FRCableLiftRow(bpy.types.PropertyGroup):
    """One cable of the step."""
    name: StringProperty(default="")                                         # the cable (``FRCable.name``)
    part: PointerProperty(type=bpy.types.Object)                             # the CAD cable that lies on the rack
    spot: FloatVectorProperty(size=3, default=(0.0, 0.0, 0.0))               # no CAD cable: the clicked place, in the rack's numbers
    clear: FloatProperty(
        name="Goes over by", unit="LENGTH", default=1.5, min=0.2, soft_max=10.0, precision=2, update=_changed,
        description="How far the cable is lifted over the top of its quadrant before it goes down onto it. Too low, and it brushes "
                    "along the machine")
    fetch: FloatProperty(
        name="To the cable", default=6.0, min=0.5, soft_max=60.0, precision=1, step=50, update=_changed,
        description="Seconds the empty hook takes to get to this cable on the rack")
    lift: FloatProperty(
        name="Lift it over", default=9.0, min=1.0, soft_max=120.0, precision=1, step=50, update=_changed,
        description="Seconds from the rack to the quadrant: up, over and down. Under 3 s the cable does not come to lie well")
    until: IntProperty(default=0)                                            # derived: from this frame on it is its own
    problem: StringProperty(default="")                                      # derived: what the last Build said


class FRCableLift(bpy.types.PropertyGroup):
    """The cables one step lifts, and by what."""
    name: StringProperty(default="")
    crane: PointerProperty(type=bpy.types.Object)                            # model, or a hook part for a shared model
    rack: PointerProperty(type=bpy.types.Object)
    gear: EnumProperty(
        name="Held by", default="TWO", update=_changed,
        items=[("TWO", "Two slings", "Two round slings, 1.2 m to both sides of the middle: the cable keeps a wide bend", 0),
               ("ONE", "One sling", "One round sling in the middle. A thin or stiff cable may bend too tight in it", 1),
               ("GRIP", "Cable grip", "A grip that sits on the cable, on one wire rope", 2)],
        description="What hangs between the hook and the cable")
    leg: FloatProperty(
        name="Sling length", unit="LENGTH", default=2.5, min=0.5, soft_max=10.0, precision=2, update=_changed,
        description="From the hook to the cable")
    rows: CollectionProperty(type=FRCableLiftRow)
    rows_index: IntProperty(name="Cable", default=0, min=0, description="Which cable of the step is chosen")


units_fields.twins(FRCableLiftRow, "distance", None, "clear")
units_fields.twins(FRCableLift, "distance", None, "leg")

SCENE_PROPS = {"cable_lifts": CollectionProperty(type=FRCableLift)}
STEP_PROPS = {"cable_lift": StringProperty(default="")}


def sets(scene):
    return scene.fresing.cable_lifts


def get(scene, name: str):
    i = sets(scene).find(name) if name else -1
    return sets(scene)[i] if i >= 0 else None


def step_of(scene, item):
    """(animation, step) that plays the set, or (None, None)."""
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.kind == KIND and b.cable_lift == item.name:
                return a, b
    return None, None


def crane_of(scene, item):
    return _owner(scene, item.crane) if item is not None and item.crane is not None else None


def _owner(scene, ob):
    """The carrier can hold several cranes. Never take the first crane on a shared root."""
    from . import lifting
    root = build.model_root_of(ob) or ob
    placed = lifting.crane_of_root(scene, root)
    if placed is not None:
        return placed
    matches = [c for c in lifting.plan(scene).cranes if c.in_ship and c.root == root
               and ob != root and not any(r.obj == ob for r in c.foot) and ob in lifting.crane_objects(scene, c)]
    return matches[0] if len(matches) == 1 else None


def crane_reference(scene, crane):
    if not crane.in_ship:
        return crane.root
    from . import lifting_path
    hook = lifting_path._hook_part(scene, crane)
    if hook is None or _owner(scene, hook) != crane:
        raise CableLiftError(f"Cannot identify the hook of '{crane.name}'. Check its hook block in Lifting.")
    return hook


def _name(ob) -> str:
    return str(ob.get(build.PROP_NAME) or ob.name) if ob is not None else "?"


def _alive(scene, ob) -> bool:
    return ob is not None and ob.name in scene.objects


def cable_label(scene, row) -> str:
    from . import paths
    it = paths.find(scene, row.name)
    name = paths.label(it) if it is not None else row.name
    return f"'{name}'" if name.lower().startswith("cable") else f"Cable '{name}'"


def problem(scene, item, name: str = "", *, adding=False) -> str:
    """Why the step cannot run ('' = it can)."""
    from . import lifting, paths, paths_ground, vessel_motion
    from . import lifting_hook_choice as HC
    if item is None:
        return (f"the cables of '{name}' are gone: click them again" if name else
                "click a cable on its rack, the rack, the crane's hook and the quadrant")
    if not adding and not len(item.rows):
        return "no cable is left in it: click the next one"
    crane = crane_of(scene, item)
    if crane is None:
        return "its crane is gone: click a crane's hook again"
    if HC.in_use(crane):
        return f"'{crane.name}' has its hook fixed to the boom: pick the hook on the rope in Lifting"
    if not _alive(scene, item.rack):
        return "its rack is gone: click the cables again"
    for r in item.rows:
        it = paths.find(scene, r.name)
        if it is None or not paths_ground.is_ground(it):
            return f"{cable_label(scene, r)} runs over no quadrant any more: take it out of the list"
        if not it.enabled:
            return f"{cable_label(scene, r)} is switched off in 4 Motion > Cables and paths"
        why = paths_ground.broken(scene, it)
        if why:
            return f"{cable_label(scene, r)}: {why}"
        other = lifted_by(scene, item, r.name, r.part)
        if other:
            return f"{cable_label(scene, r)} is lifted by the step '{other}' already: take it off the list of one of the two"
        lay = paths_ground.lay_of(scene, it)
        if vessel_motion.effective(scene) and lay is not None and vessel_motion.rig_of(lay.guide) is not None:
            return ("the machine moves with its ship, and a cable is lifted over a machine that stands still: switch Vessel motion off "
                    "(5 Scene & Render)")
    try:
        lifting.rig_of(crane)
    except Exception as exc:  # noqa: BLE001 - its own sentence
        return str(exc)
    return ""


def _others(scene, a, mine, earlier=False):
    """Build gives the first step precedence. New picks respect reservations on either side."""
    for b in a.blocks if a is not None else ():
        if b == mine:
            if earlier:
                break
            continue
        other = get(scene, b.cable_lift) if b.kind == KIND and b.enabled else None
        if other is not None:
            yield b, other


def lifted_by(scene, item, cable: str, part=None) -> str:
    for b, other in _others(scene, *step_of(scene, item), earlier=True):
        if any(r.name == cable or (part is not None and r.part == part) for r in other.rows):
            return step_label(b)
    return ""


def step_label(b) -> str:
    item = get(b.id_data, b.cable_lift) if b.cable_lift else None
    n = len(item.rows) if item is not None else 0
    return f"Lift {plural(n, 'cable')} over" if n else "Lift a cable over"


# ------------------------------------------------------------------------------------------------- clicks -> what they mean

def quadrant_cable(scene, ob, hit):
    """The cable that runs over the clicked wheel or quadrant, the nearest of them to the click; None: none does."""
    from . import paths, paths_ground
    best = None
    for it in scene.fresing.cables:
        if not paths_ground.is_ground(it):
            continue
        for w in paths._wheels(it):
            if w.part != ob or not paths._alive(scene, w.carrier):
                continue
            m = np.array(paths._world(w.carrier))
            d = abs(float((np.asarray(hit, float) - (m[:3, :3] @ np.array(w.centre) + m[:3, 3])) @ _unit(m[:3, :3] @ np.array(w.axis))))
            if best is None or d < best[0]:
                best = d, it
    return best[1] if best is not None else None


def _unit(v):
    v = np.asarray(v, float)
    return v / max(float(np.linalg.norm(v)), 1e-12)


_TUBES: dict = {}


def line_of(ob):
    """(points (n, 3) world, radius) of a CAD cable, or None when the part is no long round thing."""
    from ..core import paths as P
    from . import flex, logic
    if ob is None or ob.type != "MESH" or not len(ob.data.polygons):
        return None
    key = (build.mesh_id(ob.data), len(ob.data.vertices))
    if key not in _TUBES:
        v, t = flex._mesh_arrays(ob.data)
        size = np.ptp(v, axis=0)
        got = P.centreline(v, t) if float(size.max()) > 5.0 * float(np.sort(size)[0]) else None
        ok = got is not None and got.ok and got.length > 10.0 * got.radius
        if len(_TUBES) > 60:
            _TUBES.clear()
        _TUBES[key] = (np.asarray(got.points, float), float(got.radius)) if ok else None
    got = _TUBES[key]
    if got is None:
        return None
    m = np.array(logic.world(ob))
    return got[0] @ m[:3, :3].T + m[:3, 3], got[1] * float(np.linalg.norm(m[:3, 0]))


def _box(scene, ob, skip=()) -> tuple:
    """(lowest, highest) corner of everything shown under ``ob`` in ``ob``'s own turned frame (m), and that frame."""
    from . import ground_drag as GD
    from . import logic
    M = np.array(logic.world(ob))
    R = M[:3, :3] / np.maximum(np.linalg.norm(M[:3, :3], axis=0), 1e-12)
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for o in GD.members(scene, [ob]).values():
        if o.type != "MESH" or o in skip or not len(o.data.vertices):
            continue
        W = np.array(logic.world(o))
        c = np.array([W[:3, :3] @ np.array(p) + W[:3, 3] for p in o.bound_box]) @ R
        lo, hi = np.minimum(lo, c.min(axis=0)), np.maximum(hi, c.max(axis=0))
    return lo, hi, R


def _borne(line, radius: float, bodies) -> np.ndarray:
    """The part of a cable's line on the rack from its first to its last support: what sticks out past them hangs by its weight."""
    s = CL.metres(line)
    m = np.linspace(0.0, s[-1], max(int(s[-1] / 0.02), 2) + 1)
    p = LO.at(line, s, m)
    near = np.full(len(m), np.inf)
    for sup in bodies:
        R = np.eye(4) if sup.matrix is None else sup.matrix
        near = np.minimum(near, sup.body.distance((p - R[:3, 3]) @ R[:3, :3])[0])
    on = np.flatnonzero(near < radius + RESTS)
    if not len(on) or m[on[-1]] - m[on[0]] < 0.3:           # (a rack that does not reach it is as long as the cable on it)
        return line
    a, b = m[on[0]], m[on[-1]]
    keep = line[(s > a + 0.05) & (s < b - 0.05)]
    return np.concatenate([LO.at(line, s, [a]), keep, LO.at(line, s, [b])])


def rack_line(scene, item, row, radius: float) -> np.ndarray:
    """The cable's middle line on its rack (world): the CAD cable's, else straight along the rack through the clicked place."""
    from . import logic
    if _alive(scene, row.part):
        got = line_of(row.part)
        if got is None:
            raise CableLiftError(f"'{_name(row.part)}' cannot be read as a cable any more: click it again.")
        p, r = got
        p = p + (0.0, 0.0, radius - r)
        chord = _unit(p[-1] - p[0])
        rel = p - p[0]
        if float(np.linalg.norm(rel - (rel @ chord)[:, None] * chord, axis=1).max()) < 0.02:
            return p[[0, -1]]
        return p
    m = np.array(logic.world(item.rack))
    spot = m[:3, :3] @ np.array(row.spot) + m[:3, 3]
    parts = {r.part for r in item.rows if r.part is not None}
    lo, hi, R = _box(scene, item.rack, parts)
    if not np.isfinite(lo).all():
        raise CableLiftError(f"The rack '{_name(item.rack)}' shows no part.")
    level = [k for k in range(3) if abs(R[2, k]) < 0.7] or [0, 1]
    k = max(level, key=lambda i: hi[i] - lo[i])
    way = _unit(R[:, k] * (1.0, 1.0, 0.0))
    at = float(spot @ R[:, k])
    a, b = spot + (lo[k] - at) * way, spot + (hi[k] - at) * way
    return np.array([a, b]) + (0.0, 0.0, radius)


# ------------------------------------------------------------------------------------------------- working it out

class Work:
    """Everything of one set, worked out for where the machine, the rack and the crane stand now."""

    def __init__(self):
        self.rows, self.turns, self.starts, self.supports, self.radii, self.bends, self.names = [], [], [], [], [], [], []
        self.plan, self.notes, self.crane, self.films, self.stiff = None, [], None, [], []


def _wheels_of(scene, its, seats=None) -> list:
    """[(cable's name, wheel as ``core.paths.Wheel``)] of every wheel the cables run over, world."""
    from ..core import paths as P
    from . import paths, paths_ground
    if seats is None:
        seats = paths_ground.seats_of(scene, its)
    out = []
    for it in its:
        for w in paths._wheels(it):
            m = np.array(paths._world(w.carrier))
            centre, radius = seats[w.as_pointer()]
            out.append((it.name, P.Wheel(m[:3, :3] @ centre + m[:3, 3], _unit(m[:3, :3] @ np.array(w.axis)), radius, int(w.side))))
    return out


def _body(ob):
    """A part's shape for the film: a plain box as a box (much quicker), else its mesh."""
    from ..core.flex_avoid import Box
    from . import flex_avoid
    got = flex_avoid.body_of(ob)
    if got is None:
        return None
    v = got.mesh.v
    if 8 <= len(v) <= 48 and float(np.minimum(np.abs(v - got.lo), np.abs(v - got.hi)).max()) < 1e-4:     # (corners only)
        return Box(got.lo, got.hi)
    return got


def _supports(scene, roots, lines, skip, whose: str, clear=None) -> list:
    """The shown parts under ``roots`` that the cables may touch on their way: near the ``lines``. ``clear`` [(line, radius)]: a part one
    of these cables runs through in the end (its guide) is none."""
    from . import flex_avoid, logic
    from . import ground_drag as GD
    P = np.concatenate(lines)
    low, high = P.min(axis=0) - 0.6, P.max(axis=0) + 0.6
    out = []
    for o in GD.members(scene, roots).values():
        if o.type != "MESH" or o in skip or not flex_avoid._shown(o) or not len(o.data.polygons):
            continue
        W = np.array(logic.world(o))
        c = np.array([W[:3, :3] @ np.array(p) + W[:3, 3] for p in o.bound_box])
        lo, hi = c.min(axis=0) - 0.6, c.max(axis=0) + 0.6
        if (lo > high).any() or (hi < low).any() or (clear is None and not ((P >= lo) & (P <= hi)).all(axis=1).any()):
            continue
        body = _body(o)
        if body is None:
            continue
        M = np.asarray(flex_avoid._rigid(W), float)
        if any(float(body.distance((q - M[:3, 3]) @ M[:3, :3])[0].min()) < r - 0.01 for q, r in clear or ()):
            continue
        out.append(CL.Support(LO.Thicker(body, SKIN) if clear else LO.Chamfered(body, M), M, f"the {whose}'s '{_name(o)}'", SLIDES))
    return out


def work_out(scene, item, fps: float, now: dict | None = None, times: bool = False, ahead=None) -> Work:
    """The crane's plan and the cables' places. ``now``: the crane's joint values it starts from; ``times``: the seconds the app
    proposes instead of the rows' own. Raises ``CableLiftError``."""
    from ..core import land_lay as L
    from ..core import lifting_reach as LR
    from . import ground_drag as GD
    from . import lifting, logic, paths, paths_ground, paths_sea
    why = problem(scene, item, item.name if item is not None else "")
    if why:
        raise CableLiftError(why[0].upper() + why[1:] + ".")
    out = Work()
    crane = out.crane = crane_of(scene, item)
    skip = {r.part for r in item.rows if r.part is not None}
    more = set(GD.members(scene, [item.rack, item.crane, *skip])) | {o.name for o in gear_of(scene)}
    if crane.in_ship:
        more.update(o.name for o in lifting.crane_objects(scene, crane))
    lays, solved, seats = {}, {}, {}
    for r in item.rows:
        it = paths.find(scene, r.name)
        lays.setdefault(it.ground, paths_ground.lay_of(scene, it))
    soft = 0.0
    for name, lay in lays.items():
        its = paths_ground._usable(scene, lay)
        mats = paths_ground._mats_now(scene, lay, its)
        try:
            seats.update(paths_ground.seats_of(scene, its))
            laid = paths_ground._solve(scene, lay, its, mats, behind=0.0 if lay == ahead else None, seats=seats)
        except L.LayError as exc:
            raise CableLiftError(str(exc)) from None
        entry = np.array(logic.world(lay.guide)) @ np.array([*lay.entry, 1.0])
        solved[name] = its, laid, entry[:3], paths_ground.ground_of(scene, lay, its, entry[None, :3], out=more)
    rows = []
    for r in item.rows:
        it = paths.find(scene, r.name)
        its, laid, entry, height = solved[it.ground]
        c = laid.cables[[i.name for i in its].index(it.name)]
        path, s = c.at(0)
        rows.append((r, it, path, s, entry, height, its))
        out.bends.append(float(paths_sea.min_bend(it)))
        soft = max(soft, out.bends[-1])
    lies: list = []
    stout = max(0.5 * float(row[1].diameter) for row in rows)
    for (r, it, path, s, entry, height, its), bend in zip(rows, out.bends):
        radius, name = 0.5 * float(it.diameter), cable_label(scene, r)
        mine = [w for n, w in _wheels_of(scene, [it], seats)]
        top = max(mine, key=lambda w: float(w.centre[2]) + float(w.radius))
        into = float(s[int(np.argmin(((path - entry) ** 2).sum(axis=1)))])
        end = into                                          # (its end runs down inside the guide)
        rack = rack_line(scene, item, r, radius)
        rack = _borne(rack, radius, _supports(scene, [item.rack], [rack], skip, "rack"))
        near = path[(path[:, :2] > rack[:, :2].min(axis=0) - 40.0).all(axis=1) & (path[:, :2] < rack[:, :2].max(axis=0) + 40.0).all(axis=1)]
        grid = LO.Grid(height, [rack, near if len(near) else path[-2:]], room=12.0)
        try:
            st = LO.start(path, s, end, LO.top_metre(path, s, top.centre, top.radius), rack, radius, bend, grid, name, soft, stout)
            t = LO.turn_of(st, item.gear == "TWO", float(r.clear), name, 0.0 if times else float(r.fetch), 0.0 if times else float(r.lift))
        except LO.LiftError as exc:
            raise CableLiftError(str(exc)) from None
        if not st.rack[0] - 0.05 <= st.hold <= st.rack[1] + 0.05:
            beside = max(st.rack[0] - st.hold, st.hold - st.rack[1])
            out.notes.append(f"{name} is taken {ut.m(beside, 1)} {'before' if st.hold < st.rack[0] else 'behind'} the rack: the rack stands "
                             f"best where the cable's middle lies beside the quadrant")
        out.rows.append(r)
        out.names.append(name)
        out.radii.append(radius)
        out.starts.append(st)
        lies.append(st.over[CL.metres(st.over) <= into - st.first + 0.05])       # (in the guide they lie close and cross each other)
        out.turns.append(t)
        out.stiff.append(None)
        sup = [CL.Support(grid.body(), name="the ground"), CL.Support(LO.Plank(st.line[CL.metres(st.line) >= st.rack[0]], radius), name="the rack", friction=SLIDES)]
        for n, w in _wheels_of(scene, its, seats):
            if n == it.name:
                sup += CL.groove(w, radius, width=3.0 * radius, rim=1.1 * radius, name="its quadrant")
            else:
                other = paths.find(scene, n)
                rr = 0.5 * float(other.diameter)
                m = CL.frame(w.centre, w.axis)
                sup.append(CL.Support(CL.Drum(float(w.radius) - rr, -1.5 * rr, 1.5 * rr), m, f"the quadrant of cable '{paths.label(other)}'"))
        out.supports.append(sup)
    around = _supports(scene, [item.rack], [st.line for st in out.starts], skip, "rack")
    ends = [(st.over, radius) for st, radius in zip(out.starts, out.radii)]
    for name in lays:                                       # the machine's own parts: its other wheels, its cab
        used = {w.part for it in solved[name][0] for w in paths._wheels(it)} | {it.part for it in solved[name][0]} | \
            {lays[name].guide}
        root = build.model_root_of(lays[name].guide)
        around += _supports(scene, [root] if root is not None else [], [q[-120:] for st in out.starts for q in (st.line, st.over)],
                            skip | used, "machine", ends)
    for i in range(len(out.rows)):
        out.supports[i] += around
        for j in range(len(out.rows)):                      # (what lies already, and what still waits: it is pulled over that)
            a, b = out.starts[min(i, j)], out.starts[max(i, j)]
            if j != i and (LO.cross(a.line, b.line, out.radii[i], out.radii[j]) or LO.cross(a.over, b.line, out.radii[i], out.radii[j])):
                continue                                    # (they cross as they lie: that is said, and nothing can lead one over)
            if j != i:
                out.supports[i].append(CL.Support(CL.Rope(lies[j] if j < i else out.starts[j].line, out.radii[j]), name=out.names[j],
                                                  friction=SLIDES))
    out.notes += LO.crossings(out.starts, out.radii, out.names)
    rig, charts, setup = lifting.rig_of(crane), lifting.charts_of(crane), lifting.setup(scene, crane)
    boom = lifting.boom_kept(crane)

    def solve(p, v):
        try:
            return LR.hook_to(rig, lifting.to_model(crane, p), v, charts, setup, boom_m=boom)
        except LR.ReachError as exc:
            return LR.Answer(False, reason=str(exc))
    place = np.array(crane.root.matrix_world)
    place = np.block([[place[:3, :3], place[:3, 3:4]], [np.zeros((1, 3)), np.ones((1, 1))]])
    try:
        out.plan = LO.plan(rig, place, now or lifting.values(scene, crane), out.turns, fps, float(item.leg), solve)
    except LO.LiftError as exc:
        raise CableLiftError(str(exc)) from None
    out.notes += out.plan.notes
    return out


def _key(work: Work, fps: float) -> tuple:
    """What the films depend on, as numbers."""
    import hashlib
    h = hashlib.sha1()
    for a in (work.plan.hook, *(st.line for st in work.starts), *(st.over for st in work.starts)):
        h.update(np.round(a, 6).tobytes())
    for sup in work.supports:
        for s in sup:
            b = s.body
            h.update(repr((type(b).__name__, np.round(b.lo, 5).tolist() if getattr(b, "lo", None) is not None else 0,
                           np.round(b.hi, 5).tolist() if getattr(b, "hi", None) is not None else 0,
                           getattr(b, "r", 0))).encode())
            if s.matrix is not None:
                h.update(np.round(np.asarray(s.matrix, float), 6).tobytes())
            if isinstance(b, CL.Ground) and b.height is not None:
                h.update(np.round(b.height.z, 4).tobytes())
    return h.hexdigest(), tuple(work.radii), tuple(work.bends), float(fps), work.plan.pictures


def films_of(scene, item, work: Work, fps: float, tell=None) -> list:
    """The cables' films, one after another; the same as last time costs nothing. ``tell(done 0 … 1)``."""
    import time
    key = _key(work, fps)
    got = _FILMS.get((scene.name, item.name))
    if got is not None and got[0] == key:
        return got[1]
    t0, out = time.perf_counter(), []
    n = len(work.turns)
    for i, (t, st) in enumerate(zip(work.turns, work.starts)):
        try:
            one = LO.film(work.plan, i, t, st, work.radii[i], work.bends[i], work.supports[i], fps, work.stiff[i])
            last = one.film.pictures - 1
            while not one.film.work(last, 0.5):
                if tell is not None:
                    tell((i + len(one.film._done) / (last + 1.0)) / n)
        except ValueError as exc:
            raise CableLiftError(f"{work.names[i]}: {exc}.") from None
        out.append(one)
        if tell is not None:
            tell((i + 1) / n)
    STATS.update(films=n, seconds=time.perf_counter() - t0)
    _FILMS[(scene.name, item.name)] = key, out
    return out


# ------------------------------------------------------------------------------------------------- the step's length

def seconds(item) -> float:
    """How long the step lasts: every cable's way to it and over, and the hook's way back."""
    if item is None or not len(item.rows):
        return 0.0
    rows = [(float(r.fetch), float(r.lift)) for r in item.rows]
    return sum(a + b + LO.TAKE + LO.LET_GO for a, b in rows) + LO.home_time(rows[0][0], rows[-1][0])


def retime(scene, a, b) -> None:
    item = get(scene, b.cable_lift)
    t = seconds(item)
    if item is not None and abs(b.duration - t) > 1e-4:
        b.duration = t


def retime_all(scene) -> None:
    """Every such step as long as its cables need (also while a set is being made: ``_BUSY`` keeps only the settings' own calls out)."""
    from . import animation
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.kind == KIND:
                was = b.duration
                retime(scene, a, b)
                if b.duration != was:
                    animation.resolve_times(a)


def propose(scene, item, only=None) -> Work:
    """The app's times for the rows (``only``: one row's name, the others keep theirs); what is to be said about the set is written
    down with the rows."""
    from . import animation, lifting
    a, _b = step_of(scene, item)
    fps = animation.fps_of(a) if a is not None else 25.0
    with lifting.on_still_sea(scene):
        w = work_out(scene, item, fps, times=True)
    _BUSY[0] += 1
    try:
        for r, (fetch, lift) in zip(w.rows, w.plan.seconds):
            if only is None or r.name == only:
                r.fetch, r.lift = fetch, lift
    finally:
        _BUSY[0] -= 1
    retime_all(scene)
    return w


# ------------------------------------------------------------------------------------------------- set up by clicks

def rack_at(scene, ob):
    """The rack a clicked part belongs to: its sub-assembly, or the model it is; never the whole machine."""
    from . import paths_ground
    machines = {build.model_root_of(lay.guide) for lay in paths_ground.lays(scene) if lay.guide is not None}
    up = build.above(ob)
    if up is None:
        return ob
    root = build.model_root_of(ob) or ob
    if root not in machines:
        return root
    rack = up if up != root else ob
    if _of_machine(scene, ob, rack):
        raise CableLiftError(f"'{_name(ob)}' is a part of the machine, not a rack: click the rack the cable lies on.")
    return rack


def _of_machine(scene, ob, rack=None) -> bool:
    """Is a part one of the machine's own: a wheel, the guide, a cable that is drawn over it, or with one of them in ``rack``?"""
    from . import paths, paths_ground
    own = {lay.guide for lay in paths_ground.lays(scene)}
    for it in scene.fresing.cables:
        if paths_ground.is_ground(it):
            own |= {it.part, *(w.part for w in paths._wheels(it))}
    own.discard(None)
    if ob in own:
        return True
    while rack is not None and own:
        up = {build.above(o) for o in own} - {None}
        if rack in own:
            return True
        own = up
    return False


def crane_at(scene, ob):
    """The crane a clicked part belongs to; ``CableLiftError`` in words when it is none."""
    c = _owner(scene, ob)
    if c is None:
        raise CableLiftError(f"'{_name(ob)}' belongs to no crane. Place one from Lifting (Place a crane…) or set yours up there first.")
    return c


def lifting_root(scene, ob) -> bool:
    """Does the part belong to a crane?"""
    return _owner(scene, ob) is not None


def _distance(rack, wheel) -> float:
    """How far a cable's quadrant stands from the rack's middle line (level)."""
    mid = rack.mean(axis=0)
    return float(np.linalg.norm((np.asarray(wheel.centre, float) - mid)[:2]))


def free_cables(scene, item) -> list:
    """The cables of the same machines that no row lifts yet, the farthest quadrant from the rack first."""
    from . import paths, paths_ground
    have = {r.name for r in item.rows}
    have.update(r.name for _, other in _others(scene, *step_of(scene, item)) for r in other.rows)
    grounds = {it.ground for it in (paths.find(scene, r.name) for r in item.rows) if it is not None}
    its = [it for it in scene.fresing.cables if paths_ground.is_ground(it) and it.name not in have
           and (it.ground in grounds or not grounds) and paths._usable(scene, it)]
    lo, hi, R = _box(scene, item.rack)
    mid = np.array([R @ (0.5 * (lo + hi))])

    def far(it):
        ws = _wheels_of(scene, [it])
        return _distance(mid, max((w for _n, w in ws), key=lambda w: float(w.centre[2]) + float(w.radius))) if ws else 0.0
    return sorted(its, key=far, reverse=True)


def _to_rack(rack, hit) -> tuple:
    return tuple(np.array(rack.matrix_world.inverted()) @ np.array([*hit, 1.0]))[:3]


def _on_rack(scene, ob, hit, rack):
    """(CAD cable or None, the clicked place in the rack's numbers) of a click on a cable or on the rack."""
    if _of_machine(scene, ob):
        raise CableLiftError(f"'{_name(ob)}' belongs to the machine: click the cable where it lies on the rack.")
    line = line_of(ob)
    lo, hi, R = _box(scene, rack, {ob})
    p = np.asarray(hit, float)[None] if line is None else np.linspace(0.0, 1.0, 60)[:, None] * (line[0][-1] - line[0][0]) + line[0][0]
    if not ((p @ R > lo - 0.5) & (p @ R < hi + (0.5, 0.5, 1.0))).all(axis=1).any():
        raise CableLiftError(f"'{_name(ob)}' does not lie on '{_name(rack)}': click the rack it lies on.")
    if line is not None:
        return ob, _to_rack(rack, hit)
    from . import ground_drag as GD
    if ob != rack and ob.name not in GD.members(scene, [rack]):
        raise CableLiftError(f"'{_name(ob)}' is no cable and does not belong to the rack: click the cable, or the rack where it lies.")
    return None, _to_rack(rack, hit)


def _new_name(scene) -> str:
    n = 1
    while get(scene, f"Lift {n}") is not None:
        n += 1
    return f"Lift {n}"


def _check_cable(scene, item, ob, hit):
    """The cable over a clicked quadrant that this set does not lift yet, or ``CableLiftError``."""
    from . import paths
    it = quadrant_cable(scene, ob, hit)
    if it is None:
        raise CableLiftError(f"No cable runs over '{_name(ob)}' yet. Lay it first: 4 Motion > Cables and paths > From / into the ground, "
                             "then click its wheel or quadrant here.")
    if item is not None and any(r.name == it.name for r in item.rows):
        raise CableLiftError(f"Cable '{paths.label(it)}' over '{_name(ob)}' is lifted by this step already: click another quadrant.")
    return it


def _try_pick(scene, a, b, rack, crane, it, on_rack, item=None):
    """Plan a detached list. Blender can move every set or row in memory even on a temporary append."""
    from . import animation, lifting, paths, paths_ground
    part, spot = _on_rack(scene, *on_rack, rack)
    rows = list(item.rows) if item is not None else []
    if part is not None and any(r.part == part for r in rows):
        raise CableLiftError(f"'{_name(part)}' is lifted by this step already: click another cable on the rack.")
    racks = [item] if item is not None else []
    for _, other in _others(scene, a, b):
        if other.rack == rack:
            racks.append(other)
        if any(r.name == it.name or (part is not None and r.part == part) for r in other.rows):
            raise CableLiftError("Another step already lifts this cable or uses this quadrant. Click another cable and quadrant.")
    # A click on a bare rack represents a whole cable, even if the second click is further along it.
    me = (np.array(rack.matrix_world) @ np.array([*spot, 1.0]))[:3]
    for owner in racks:
        for r in owner.rows:
            if part is not None and r.part is not None:
                continue
            existing = paths.find(scene, r.name)
            if existing is None:
                raise CableLiftError(f"{cable_label(scene, r)} is gone: take it out of the list.")
            line = rack_line(scene, owner, r, 0.0)
            room = 0.5 * (float(it.diameter) + float(existing.diameter))
            if float(CL.Rope(line, room).distance(me[None])[0][0]) < 0.0:
                raise CableLiftError(f"{cable_label(scene, r)} lies there already: click another place on the rack.")
    row = SimpleNamespace(name=it.name, part=part, spot=spot, clear=FRCableLiftRow.bl_rna.properties["clear"].default)
    defaults = FRCableLift.bl_rna.properties
    trial = SimpleNamespace(name=_new_name(scene), rack=rack, crane=crane_reference(scene, crane), rows=[*rows, row],
                            gear=item.gear if item else defaults["gear"].default, leg=item.leg if item else defaults["leg"].default)
    with lifting.on_still_sea(scene):
        w = work_out(scene, trial, animation.fps_of(a) if a is not None else 25.0, times=True, ahead=paths_ground.lay_of(scene, it))
    return row, w


def _accept(scene, item, it, pick, work):
    _BUSY[0] += 1
    try:
        row = item.rows.add()
        row.name, row.part, row.spot = it.name, pick.part, pick.spot
        item.rows_index = len(item.rows) - 1
        row.fetch, row.lift = work.plan.seconds[-1]
        _lie_ahead(scene, it)
        retime_all(scene)  # a duration change calls tidy, keep the replacement alive until the picker has read it
    finally:
        _BUSY[0] -= 1
    changed(scene)
    return row


def add(scene, on_rack, rack, crane, quadrant, step=None):
    """Make or replace a step only once all four picks and the crane's way have been checked."""
    from . import animation
    it = _check_cable(scene, None, *quadrant)
    a, b = step if step is not None else (animation.active(scene), None)
    pick, work = _try_pick(scene, a, b, rack, crane, it, on_rack)
    ref = crane_reference(scene, crane)
    s = scene.fresing
    if a is None:
        a = s.animations.add()
        a.name = animation.unique_name(scene)
        s.animations_index = len(s.animations) - 1
    if b is None:
        end = max((animation.block_end(x) for x in a.blocks), default=0.0)
        b = a.blocks.add()
        b.kind = KIND
        b.start, b.start_rule = round(end, 2), "AFTER"
        a.blocks_index = len(a.blocks) - 1
    name = _new_name(scene)
    item = sets(scene).add()
    item.name, item.crane, item.rack = name, ref, rack
    b.cable_lift = name
    _accept(scene, item, it, pick, work)
    return item, work.notes


def add_next(scene, item, on_rack, quadrant=None):
    """One more cable: a click on it (or on its place on the rack); its quadrant is the farthest one still free."""
    why = problem(scene, item, adding=True)
    if why:
        raise CableLiftError(why)
    if len(item.rows) >= LO.MOST:
        raise CableLiftError(f"A step lifts at most {LO.MOST} cables: add another step for the rest.")
    if quadrant is not None:
        it = _check_cable(scene, item, *quadrant)
    else:
        free = free_cables(scene, item)
        if not free:
            raise CableLiftError("Every cable over a quadrant is lifted already. Lay the next one first: 4 Motion > Cables and paths > From / "
                                 "into the ground > Next cable…")
        it = free[0]
    a, b = step_of(scene, item)
    pick, work = _try_pick(scene, a, b, item.rack, crane_of(scene, item), it, on_rack, item)
    return _accept(scene, item, it, pick, work), work.notes


def _lie_ahead(scene, cable) -> None:
    """Nothing lies in the ground yet when the cables are still to be lifted over: the machine starts with their ends in its guide."""
    from . import paths_ground
    lay = paths_ground.lay_of(scene, cable)
    if lay is not None and lay.behind > 0.0:
        lay.behind = 0.0
        scene.fresing.last_message = (f"'Lies behind' of guide '{lay.name}' is 0 now: before they are lifted over, no cable lies in the ground yet")


def remove_row(scene, item, index: int) -> None:
    item.rows.remove(index)
    item.rows_index = max(0, min(item.rows_index, len(item.rows) - 1))
    retime_all(scene)
    changed(scene)


def tidy(scene) -> None:
    """Sets no step names any more go (a step was removed)."""
    if _BUSY[0]:
        return
    used = {b.cable_lift for a in scene.fresing.animations for b in a.blocks if b.kind == KIND}
    for i in reversed(range(len(sets(scene)))):
        if sets(scene)[i].name not in used:
            _FILMS.pop((scene.name, sets(scene)[i].name), None)
            sets(scene).remove(i)


def copy_set(scene, name: str) -> str:
    """Duplicate step: a set of its own for the copy."""
    if get(scene, name) is None:
        return ""
    new = _new_name(scene)
    dst = sets(scene).add()
    src = get(scene, name)
    dst.name = new
    _BUSY[0] += 1
    try:
        for f in ("crane", "rack", "gear", "leg"):
            setattr(dst, f, getattr(src, f))
        for r in src.rows:
            d = dst.rows.add()
            for f in ("name", "part", "spot", "clear", "fetch", "lift"):
                setattr(d, f, getattr(r, f))
    finally:
        _BUSY[0] -= 1
    return new


# ------------------------------------------------------------------------------------------------- the slings, drawn

def gear_of(scene) -> list:
    col = bpy.data.collections.get(COLLECTION)
    return [o for o in col.objects if TAG in o] if col is not None and col.name in scene.collection.children else []


def _collection(scene):
    col = bpy.data.collections.get(COLLECTION)
    if col is None:
        col = bpy.data.collections.new(COLLECTION)
        col.hide_select = True
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def drop_gear(scene) -> None:
    col = bpy.data.collections.get(COLLECTION)
    if col is None:
        return
    for ob in list(col.objects):
        me = ob.data
        bpy.data.objects.remove(ob)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.data.collections.remove(col)


def _leg_mesh(name: str, leg: float, radius: float, wire: bool):
    """One sling from the hook (the origin) down to a cable of ``radius`` lying along x, its middle ``leg`` below; near and far."""
    from ..core import lifting_hook as LH
    from . import lifting_inhook as IH
    from . import lifting_wrap
    kind = "wire" if wire else "round"
    size = IH.size_of(kind, SLING_T * 1000.0, WIRE)
    x, z = np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0])
    a = LH.Bar(np.zeros(3), z, x, r=0.03, R=0.08)
    b = LH.Bar(np.array([0.0, 0.0, -leg - radius]), -z, x, r=radius)
    parts = IH.leg_parts(kind, a, b, size)
    mats = IH.leg_mats(kind, "yellow")
    return _mesh(name, parts, mats, lifting_wrap)


def _mesh(name, parts, mats, lifting_wrap):
    from . import gear_looks
    from .lifting_inhook import SH_SLOT
    parts = gear_looks.by_slot(parts, SH_SLOT)
    used = sorted({s for _lv, s, _m in parts})
    me = lifting_wrap.mesh_of(name, [(lv, used.index(s), m) for lv, s, m in parts])
    for s in used:
        me.materials.append(mats[s])
    return me


def _grip_mesh(name: str, radius: float):
    """A cable grip: a saddle over the cable, open below, with a lug on top. The origin is the cable's middle, x along it."""
    from ..core import lifting_hook as LH
    from ..core import lifting_shapes as SH
    from . import lifting_inhook as IH
    from . import lifting_wrap
    t = max(0.012, 0.22 * radius)
    r0, half = radius + 0.004, 0.5 * GRIP_LONG

    def shape(n: int):
        a = np.radians(np.linspace(-12.0, 192.0, n))
        out = np.stack([np.cos(a), np.sin(a)], axis=1)
        ring = np.concatenate([(r0 + t) * out, r0 * out[::-1]])
        m = len(ring)
        v = np.concatenate([np.c_[np.full(m, x), ring[:, 0], ring[:, 1]] for x in (-half, half)])
        f = []
        for i in range(m):
            j = (i + 1) % m
            f += [(i, j, m + j), (i, m + j, m + i)]
        for i in range(n - 1):
            p, q = i, 2 * n - 1 - i
            f += [(p, q, q - 1), (p, q - 1, p + 1), (m + p, m + q - 1, m + q), (m + p, m + p + 1, m + q - 1)]
        return SH.join(SH.Mesh(np.array(v), np.array(f, int)),
                       SH.box((0.0, 0.0, r0 + t + 0.05), (0.16, 0.024, 0.11)),
                       *(SH.box((x, 0.0, r0 + 0.6 * t), (0.03, 2.3 * (r0 + t), 1.4 * t)) for x in (-0.7 * half, 0.7 * half)))
    parts = [(LH.NEAR, "steel", shape(25)), (LH.FAR, "steel", shape(9))]
    return _mesh(name, parts, IH.shackle_mats(), lifting_wrap)


def _cap_mesh(name: str, radius: float):
    """The cap that closes a cable's loose end: a sleeve over its last bit with a round nose. The origin is the end, x out of it."""
    from ..core import lifting_shapes as SH
    from . import lifting_wrap, materials
    r = 1.06 * radius + 0.001

    def shape(n: int, m: int):
        a = np.linspace(0.0, 0.5 * math.pi, m)
        x = np.concatenate([[-3.0 * radius, -3.0 * radius], 0.55 * radius * np.sin(a)])
        rr = np.concatenate([[0.98 * radius, r], np.maximum(r * np.cos(a), 1e-4)])
        t = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
        v = np.stack([np.repeat(x, n), np.outer(rr, np.cos(t)).ravel(), np.outer(rr, np.sin(t)).ravel()], axis=1)
        i, j = np.meshgrid(np.arange(len(x) - 1), np.arange(n), indexing="ij")
        p, q = (i * n + j).ravel(), (i * n + (j + 1) % n).ravel()
        return SH.Mesh(v, np.concatenate([np.stack([p, p + n, q], axis=1), np.stack([q, p + n, q + n], axis=1)])[:, ::-1])
    me = lifting_wrap.mesh_of(name, [(1, 0, shape(32, 8)), (2, 0, shape(10, 3))])
    me.materials.append(materials.ensure_material("Cable end caps", "plastic", "RAL 7037"))
    return me


class _Gear:
    """The drawn objects of one set and what each of them follows."""

    def __init__(self, scene, item, work: Work):
        from . import clash, gear_looks, props_scale
        col = _collection(scene)
        n = len(work.turns[0].off0)
        self.rows = []                                      # (object, kind "leg" | "end", which leg, which cable or -1 = empty)

        def put(name, me, *what):
            ob = bpy.data.objects.new(name, me)
            ob[TAG] = item.name
            ob[clash.NO_CLASH] = True
            ob.hide_select = True
            if what[-1] is not None and what[-1] >= 0:
                ob[CABLE] = work.rows[what[-1]].name
            col.objects.link(ob)
            props_scale.ensure_modifier(ob, scene)
            self.rows.append((ob, *what))
        for i, rad in enumerate(work.radii):
            put(f"FR cable end {i + 1}", _cap_mesh(f"FR cable end {i + 1}", rad), "cap", 0, i)
        leg = float(item.leg)
        if item.gear == "GRIP":
            r = max(work.radii)
            put("FR grip rope", _leg_mesh("FR grip rope", leg - r - 0.09, 0.02, True), "leg", 0, None)
            gear_looks.rope_look(self.rows[-1][0], WIRE)
            for i, rad in enumerate(work.radii):
                put(f"FR cable grip {i + 1}", _grip_mesh(f"FR cable grip {i + 1}", rad), "end", 0, i)
            return
        for j in range(n):
            put(f"FR sling {j + 1}", _leg_mesh(f"FR sling {j + 1}", leg, 0.012, False), "leg", j, -1)
            for i, rad in enumerate(work.radii):
                put(f"FR sling {j + 1} cable {i + 1}", _leg_mesh(f"FR sling {j + 1} cable {i + 1}", leg, rad, False), "leg", j, i)


# ------------------------------------------------------------------------------------------------- Build

class _Built(NamedTuple):
    lifted: LO.Lifted
    start: int
    crane: str
    lengths: dict                       # frame -> hanging metres, only for pictures visited in Lifting
    machine: np.ndarray                 # its position when the lift was planned


def prepare(scene, anim, b, warnings) -> None:
    """Before the steps are timed: the step's length."""
    retime(scene, anim, b)


def bake(k, b, f0: int, _f1: int) -> None:
    """The crane's joints, the slings and the cables' pictures; a sentence instead when it cannot be done."""
    from . import animation, lifting, paths, paths_ground
    scene, label = k.scene, animation.block_label(b)
    item = get(scene, b.cable_lift)
    wm = bpy.context.window_manager
    shown = not bpy.app.background and wm is not None
    if shown:
        wm.progress_begin(0, 100)
    try:
        with lifting.on_still_sea(scene):
            crane = crane_of(scene, item)
            now = _at_start(scene, crane, k.jstate) if crane is not None else None
            fps = animation.fps_of(k.anim)
            work = work_out(scene, item, fps, now)
            films = films_of(scene, item, work, fps, (lambda x: wm.progress_update(int(100 * x))) if shown else None)
    except (CableLiftError, ValueError) as exc:
        k.warnings.append(f"'{label}': {exc}")
        return
    finally:
        if shown:
            wm.progress_end()
    p = work.plan
    _joint_keys(k, scene, crane, label, p, f0)
    _gear_keys(k, scene, item, work, films, f0)
    said = list(work.notes)
    for i, (r, one) in enumerate(zip(work.rows, films)):
        words = LO.said(one, work.bends[i], work.names[i], f0)
        said += words
        r.until, r.problem = f0 + one.until, " ".join(w.split(": ", 1)[-1] + "." for w in words)
        lay = paths_ground.lay_of(scene, paths.find(scene, r.name))
        machine = paths_ground.mover(scene, lay)
        _READY[scene.name, r.name] = _Built(one, f0, crane.name, {}, paths._world(machine)[:3, 3].copy())
        if _alive(scene, r.part):                           # the CAD cable gives way to the one that is lifted
            k.vkeys[r.part.name] = [(1, True, "CONSTANT", "AUTO")]
    k.last_key = max(k.last_key, f0 + p.pictures - 1)
    k.warnings += [f"'{label}': {t}" for t in said]


def _at_start(scene, crane, jstate: dict) -> dict:
    """The crane's joints where the steps before this one leave them, in its file's units."""
    from . import lifting
    out, pre = lifting.values(scene, crane), lifting.prefix(crane)
    for name in list(out):
        j = joints.find(scene, pre + name)
        if j is not None and j.name in jstate:
            v = float(jstate[j.name])
            out[name] = math.degrees(v) if j.kind == "ROTATE" else v * 1000.0
    return out


def _joint_keys(k, scene, crane, label, p, f0) -> None:
    from . import lifting
    pre = lifting.prefix(crane)
    last = f0 + p.pictures - 1
    for name, vals in p.values.items():
        j = joints.find(scene, pre + name)
        if j is None or j.follows:
            continue
        if k.busy_until.get(j.name, 0) > f0:
            k.warnings.append(f"Two steps move '{j.name}' at the same time; the later one takes over")
        k.busy_until[j.name] = last
        k.jwin.setdefault(j.name, []).append((f0, last))
        k.jsid.setdefault(j.name, []).append(k.cur_step[0])
        v = (np.radians(vals) if j.kind == "ROTATE" else vals / 1000.0).tolist()
        keys = k.jkeys.setdefault(j.name, [(1, k.jstate[j.name], "CONSTANT", "AUTO")])
        for i, x in enumerate(v):
            if 0 < i < len(v) - 1 and abs(v[i - 1] - x) < 1e-12 and abs(v[i + 1] - x) < 1e-12:
                continue
            k.merge(keys, f0 + i, x, "LINEAR" if i < len(v) - 1 else "CONSTANT")
        k.jstate[j.name] = v[-1]


def _moves_too(k, scene, item) -> bool:
    """Does another step of the animation move the crane (then the slings are there only while this one does)?"""
    from . import lifting
    crane = crane_of(scene, item)
    pre, mine = lifting.prefix(crane), 0
    for b in k.anim.blocks:
        if not b.enabled:
            continue
        other = get(scene, b.cable_lift) if b.kind == KIND else None
        mine += b.kind == KIND and b.cable_lift == item.name
        if b.kind in {"POSE", "LEAD"} or b.kind == "JOINT" and b.joint.startswith(pre) \
                or other is not None and other.name != item.name and other.crane == item.crane:
            return True
    return mine > 1


def _gear_keys(k, scene, item, work, films, f0) -> None:
    """The slings go with the hook; on the cable where it is held."""
    from . import animation
    p = work.plan
    L = LO.legs(p, work.turns, films, float(item.leg), animation.fps_of(k.anim))
    frames = np.arange(p.pictures) + f0
    alone = not _moves_too(k, scene, item)
    for ob, kind, j, which in _Gear(scene, item, work).rows:
        if kind == "cap":                                   # on the loose end, until the machine's own cable takes over
            one = films[which]
            rows, at0 = [Matrix(m) for m in one.end().tolist()], f0 + one.first
            keys = [(1, rows[0], "CONSTANT", "AUTO")] + [(at0 + i, m, "LINEAR", "AUTO") for i, m in enumerate(rows) if at0 + i > 1]
            keys[-1] = (*keys[-1][:2], "CONSTANT", "AUTO")
            k.okeys[ob.name] = keys
            k.vkeys[ob.name] = [(1, False, "CONSTANT", "AUTO"), (f0 + one.until, True, "CONSTANT", "AUTO")]
            continue
        M = (L.top if kind == "leg" else L.end)[:, j]
        if which is None:
            on = np.ones(p.pictures, bool)
        elif kind == "end":                                 # (a grip is chosen for the cable it goes to)
            on = p.turn == which
        else:
            on = L.holds == which
        rows = [Matrix(m) for m in M.tolist()]
        keep = np.flatnonzero(on | np.roll(on, 1) | np.roll(on, -1))
        if not len(keep):
            continue
        keys = [(int(frames[i]), rows[i], "LINEAR", "AUTO") for i in keep]
        keys[-1] = (*keys[-1][:2], "CONSTANT", "AUTO")
        if keys[0][0] > 1:
            keys.insert(0, (1, keys[0][1], "CONSTANT", "AUTO"))
        k.okeys[ob.name] = keys
        # (before and after the step they hang there too, as long as nothing else moves the crane)
        vis = [(1, not (alone and on[0]), "CONSTANT", "AUTO")]
        for i in np.flatnonzero(np.diff(np.concatenate([[alone and on[0]], on, [alone and on[-1]]]).astype(int))):
            show = bool(i < len(on) and on[i])
            f = int(f0 + i)
            if vis[-1][0] == f:
                vis[-1] = (f, not show, "CONSTANT", "AUTO")
            else:
                vis.append((f, not show, "CONSTANT", "AUTO"))
        k.vkeys[ob.name] = vis


def cleared(scene) -> None:
    """Stop, or Build's own clear: no slings, and every cable is drawn as it lies."""
    for key in [q for q in _READY if q[0] == scene.name]:
        del _READY[key]
    drop_gear(scene)
    for item in sets(scene):
        for r in item.rows:
            if r.until:
                r.until = 0
            if r.problem:
                r.problem = ""


# ------------------------------------------------------------------------------------------------- the cable that is drawn

def rows_of(scene, cable: str) -> list:
    return [r for item in sets(scene) for r in item.rows if r.name == cable]


def lifts(scene, its) -> bool:
    """Does the film now being built lift one of these cables (then they need a shape per frame though the machine stands still)?"""
    return any((scene.name, it.name) in _READY for it in its)


def drawn(scene, item, pack, first: int, said: list):
    """``paths_ground._work`` asks: the pictures of a cable (``ground_cable.Pack``, its first frame ``first``) with those in which it is
    lifted. When it no longer lies where the lift ends, it is drawn as it lies and ``said`` gets the sentence."""
    from . import paths, paths_ground
    rows = [r for r in rows_of(scene, item.name) if r.until > 0]
    if not rows:
        return pack
    r = rows[0]
    until = int(r.until) - int(first)
    got = _READY.get((scene.name, item.name))
    if got is None:                                         # (only the cables are worked out again, or the project was opened)
        old = paths_ground.pack_of(scene, item)
        out = LO.keep(pack, old, until) if old is not None else None
        why = "it lies elsewhere since the last Build: press Build & play again"
    else:
        lifted, f0 = got.lifted, got.start
        out, why = None, "the machine does not stand still until it is laid in: start its drive after this step"
        end = min(until, len(pack.table) - 1)
        if end > 0:
            match = LO.handover(pack, lifted, end)
            if match.off > LO.NEAR:
                # The drive already recorded every pose. A distant bend in
                # the cable says nothing about where the machine started.
                lay = paths_ground.lay_of(scene, item)
                poses = paths_ground._stored(scene, lay, paths_ground._usable(scene, lay))
                if poses is not None:
                    machine = paths_ground.mover(scene, lay)
                    xyz = poses[0][machine.name][:, :3, 3]
                    drove = np.linalg.norm(xyz[end, :2] - xyz[0, :2]) > LO.NEAR
                    why = LO.mismatch(match, xyz[end] - got.machine, xyz[end:, :2], drove=drove)
                else:
                    why = "its starting position is missing. Press Build & play again"
            elif _still(pack, end, match.shift, lifted):
                out = LO.splice(pack, lifted, f0 - int(first), match.shift, match.trim)
    if out is not None:
        return out
    _not_lifted(scene, r)
    if r.problem != why:
        r.problem = why
    said.append(f"Cable '{paths.label(item)}' is not lifted over: {why}")
    return pack


def _not_lifted(scene, r) -> None:
    """A cable that is drawn as it lies all the time: no sling carries nothing, and the CAD cable stays on the rack."""
    for ob in [o for o in gear_of(scene) if o.get(CABLE) == r.name] + ([r.part] if _alive(scene, r.part) else []):
        if ob.animation_data is not None and ob.animation_data.action is not None:
            ob.animation_data.action = None
        ob.hide_viewport = ob.hide_render = ob is not r.part


def _still(pack, end: int, shift: float, lifted) -> bool:
    """The cable's own place does not move before the lift ends."""
    m = lifted.start.first + shift + CL.metres(lifted.start.over)
    b = LO.at(*pack.at(end), m)
    return all(float(np.abs(LO.at(*pack.at(int(f)), m) - b).max()) < STILL for f in np.unique(np.linspace(0, end, 8).astype(int)))


def lifted_lines(scene, item, first: int, middle):
    """One line per picture. Keep the drawn vertices during a lift: joining evenly spaced samples can cut across bends."""
    from . import paths_ground
    rows = [r for r in rows_of(scene, item.name) if r.until > int(first)]
    pack = paths_ground.pack_of(scene, item) if rows else None
    if pack is None or len(pack.table) != len(middle):
        return middle
    out = list(middle)
    for f in range(min(int(rows[0].until) - int(first), len(out))):
        out[f] = pack.at(f)[0]
    return out


# ------------------------------------------------------------------------------------------------- Hook & capacity

class HookLoad(NamedTuple):
    cable: float = 0.0                 # kg in air
    gear: float = 0.0                  # kg, sample gear
    missing: str = ""


def _hanging(one, frame):
    """Metres carried between the nearest supports outside the sling(s), including a free end.
    Count the whole span once. A brush against a wall or the underside of a part bears no weight."""
    f = one.film
    points = one.points(frame)
    rests = np.zeros(len(points), bool)
    for i in range(len(f.supports)):
        d, up = f._ask(i, points, f.radius + RESTS)
        rests |= (d <= f.radius + RESTS) & (up[:, 2] > 0.5)
    before = f.s[rests & (f.s < min(one.held))]
    after = f.s[rests & (f.s > max(one.held))]
    return float((after[0] if len(after) else f.s[-1]) - (before[-1] if len(before) else f.s[0]))


def _gear_kg(item, radius):
    """The example round slings, or the wire and the steel of the saddle, lug and ribs drawn in _grip_mesh."""
    from ..core import lifting_gear as LG, lifting_load as LD
    if item.gear != "GRIP":
        sling = LG.gear_of(LG.find(f"builtin:RS-1L-{SLING_T:g}"))
        return sling.sling_mass([item.leg]) * (2 if item.gear == "TWO" else 1)
    t, r = max(0.012, 0.22 * radius), radius + 0.004
    saddle = math.radians(204) * t * (r + 0.5 * t) * GRIP_LONG
    lug = 0.16 * 0.024 * 0.11
    ribs = 2 * 0.03 * 2.3 * (r + t) * 1.4 * t
    wire = math.pi * (WIRE / 2) ** 2 * item.leg * LD.density_of("wire_rope")
    return (saddle + lug + ribs) * LD.STEEL + wire


MISSING = "cable's weight not in it"


def load_key(scene, crane) -> tuple:
    """The cable inputs for this crane's built film, independent of the frame on screen."""
    if not scene.fresing.anim_baked or not sets(scene):
        return ()
    from . import animation, paths
    rows = []
    for item in sets(scene):
        if crane_of(scene, item) != crane:
            continue
        for row in item.rows:
            if not row.until:
                continue
            it = paths.find(scene, row.name)
            built = _READY.get((scene.name, row.name))
            rows.append((item.name, item.gear, item.leg, row.name, row.until, row.lift,
                         (it.sea_weight, it.diameter) if it else None, built is not None))
    return (animation.is_stale(scene), tuple(rows)) if rows else ()


def hook_load(scene, crane, frame=None):
    """What the built picture shows on this hook. Read visibility keys without moving the scene during Check."""
    from . import animation, paths, paths_sea
    if not scene.fresing.anim_baked:
        return HookLoad()

    def visible(ob):
        if frame is not None:
            curve = next((f for f in paths._fcurves(ob) if f.data_path == "hide_render" and not f.mute), None)
            if curve is not None:
                return curve.evaluate(frame) < 0.5
        return not ob.hide_render

    cable = gear = 0.0
    missing = ""
    held = {(o[TAG], o[CABLE]) for o in gear_of(scene)
            if CABLE in o and not o.data.name.startswith("FR cable end") and visible(o)}
    frame = scene.frame_current if frame is None else int(frame)
    for name, label in held:
        item = get(scene, name)
        built = _READY.get((scene.name, label))
        if item is not None and crane_of(scene, item) != crane:
            continue
        if item is None and built is not None and built.crane != crane.name:
            continue
        row = item.rows.get(label) if item is not None else None
        it = paths.find(scene, label)
        if row is None or it is None or not row.until or animation.is_stale(scene):
            missing = MISSING + " – press Build & play again"
            continue
        # The grip is visible on the empty trip too. Only count the pictures from take to release.
        if built is not None and built.start + built.lifted.until == row.until:
            one = built.lifted
            lift = one.film.lifts[0]
            if not lift.take <= frame - built.start - one.first <= lift.let_go:
                continue
        else:
            # On reopening the film survives, the solver's contacts do not.
            a, _ = step_of(scene, item)
            fps = animation.fps_of(a) if a is not None else 25
            end = row.until - max(round(LO.TAIL * fps), 20)
            if not end - max(round(row.lift * fps), 20) <= frame <= end:
                continue
            built = None
        gear += _gear_kg(item, 0.5 * it.diameter)
        if it.sea_weight <= 0.0 or not math.isfinite(it.sea_weight):
            missing = MISSING
        elif built is None:
            missing = MISSING + " – press Build & play again"
        else:
            if frame not in built.lengths:
                built.lengths[frame] = _hanging(one, frame - built.start)
            cable += built.lengths[frame] * paths_sea.dry_weight(it)
    return HookLoad(cable, gear, missing)


def rack_names(scene, item) -> set:
    """The parts a lifted cable lies on or was drawn for: no clash with it."""
    from . import ground_drag as GD
    # Only the built set has keyed gear for this cable. _not_lifted removes the keys on a failed handover.
    for ob in gear_of(scene):
        if ob.get(CABLE) != item.name or ob.animation_data is None or ob.animation_data.action is None:
            continue
        one = get(scene, ob[TAG])
        if one is not None and _alive(scene, one.rack):
            return set(GD.members(scene, [one.rack])) | {r.part.name for r in one.rows if r.part is not None}
    return set()


# ------------------------------------------------------------------------------------------------- the rest of the app

def cable_renamed(scene, old: str, new: str) -> None:
    for r in rows_of(scene, old):
        r.name = new
    for ob in gear_of(scene):
        if ob.get(CABLE) == old:
            ob[CABLE] = new
    if (scene.name, old) in _READY:
        _READY[scene.name, new] = _READY.pop((scene.name, old))


def carry_over(scene, ob_old, ob_new) -> None:
    """A model update: the rack, the crane or a CAD cable came back as another object."""
    if ob_old is ob_new:
        return
    for item in sets(scene):
        if item.rack == ob_old:
            item.rack = ob_new
        if item.crane == ob_old:
            item.crane = ob_new
        for r in item.rows:
            if r.part == ob_old:
                r.part = ob_new


def web_left_out(scene) -> list:
    return ["the slings of 'Lift a cable over'"] if any(not o.hide_render for o in gear_of(scene)) else []


WEB_LEFT = web_left_out


def forget() -> None:
    _READY.clear()
    _FILMS.clear()
    _TUBES.clear()


@bpy.app.handlers.persistent
def _on_load(_dummy=None):
    forget()


def register() -> None:
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)


def unregister() -> None:
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    forget()
