"""Task 0833a: the ONE place that says what a load's lifting gear set is rated with. The Lifting gear window (dots, header,
words) and the plan sheet's gear list both ask ``of(load)``, so they give the plan's number for the same load:

* the load's mass × its contingency (as Hang on the hook and the plan count it);
* every sling's real angle and pull – from the hang on the crane's hook while it is up to date, else worked out here at
  rest as Put on the load does (``placed`` / ``wrapped``: Put on takes the same results);
* a shackle's side pull, a sling's hitch round a part (choke angle, the basket's leg angle), the "3 / 4 legs" rule, a
  spreader's own top slings; ``core/lifting_set.rate`` adds the spreader's own mass.

Nothing here is saved in the project. A result is kept under the numbers it was made from (``Key``): a changed mass, set,
pose or library item gives another key, so an old result is never shown for a new load – ``fresh`` is the cheap question
a drawing asks. What cannot be worked out is ``assumed`` or ``not_checked``: said in words, and never a green tick.
While a number is dragged in the window the slow part waits until the mouse rests (``WAIT_S``); until then "working out".
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

import bpy
import numpy as np

from ..core import gear_points as GP
from ..core import lifting_hang as HG
from ..core import lifting_set as LS
from ..core import lifting_snap as SN
from ..core import lifting_wrap as CW
from ..core import units_text as UT
from . import lifting

G = 9.80665
ASSUMED = 30.0                   # degrees: every leg's angle until the set can be worked out on the load
MOVED = 2e-4                     # m: points that moved less than this have not moved (32-bit places far from the origin)
WAIT_S = 0.15                    # s: the window works the angles out this long after the last change
QUICK_MS = 8.0                   # ms: a set that is worked out faster than this never waits
KEEP = 12                        # results kept
NOT_PUT = "legs taken at {a}: put the set on the load for its own angles"
WORKING = "working out the legs' angles …"
SEVERAL = "Slings and shackles: not checked – this set hangs from two or more hooks."
SEVERAL_PLAN = ("Slings and shackles: not checked for a lift with several cranes – check each one by hand against its WLL "
                "and leg angle.")

_KEPT: list = []                 # [(exact, places, result)] – newest last
_COST: dict = {}                 # load ref -> ms the last working out took
STATS = {"worked": 0, "ms": 0.0}


@dataclass
class Input:
    """Everything ``core/lifting_set.rate`` needs for one load, and what has to be said about it."""
    graph: object = None
    mass: float = 0.0             # kg, as entered
    contingency: float = 1.0
    angles: object = ASSUMED
    derate: dict = field(default_factory=dict)
    hitch: dict | None = None
    pull: dict = field(default_factory=dict)
    tops: dict = field(default_factory=dict)
    multi: str = "rigid"
    lookup: object = None
    source: str = "assumed"       # "assumed" | "rest" (as Put on the load) | "hook" (as Hang on the hook)
    assumed: str = ""             # why the angles are not the load's own ("" = they are)
    reds: list = field(default_factory=list)          # refusals and red checks in plain words
    not_checked: list = field(default_factory=list)
    ends: dict = field(default_factory=dict)          # {round-part end: "bad" | "warn"} – its dot is never green then
    pending: bool = False
    key: tuple | None = None

    @property
    def kg(self) -> float | None:
        return self.mass * self.contingency if self.mass > 0 else None

    def rate(self) -> LS.Rating:
        r = LS.rate(self.graph, angles=self.angles, load=self.kg, lookup=self.lookup, derate=self.derate,
                    hitch=self.hitch, multi=self.multi, pull=self.pull, tops=self.tops)
        r.not_checked = r.not_checked + [x for x in self.not_checked if x not in r.not_checked]
        return r


def load_words(kg: float | None, mass: float = 0.0, contingency: float = 1.0) -> str:
    """' · load 7.8 t (6 t × 1.3)' – the mass the set is rated against, and the contingency in it."""
    if not kg:
        return ""
    t = f" · load {UT.t(kg / 1000)}"
    return t + (f" ({UT.t(mass / 1000)} × {contingency:g})" if mass and abs(contingency - 1.0) > 1e-6 else "")


def is_load(ld) -> bool:
    return type(ld).__name__ == "FRLiftLoad"


def _mass(ld) -> float:
    try:
        return max(0.0, float(lifting.load_mass(ld.id_data, ld)[0]))
    except Exception:  # noqa: BLE001 – a load without its parts: no mass, said as "no load"
        return 0.0


def _contingency(ld) -> float:
    return round(float(getattr(ld, "contingency", 1.0) or 1.0), 6)       # (a 32-bit 1.3 reads 1.2999999523)


def design_kg(ld) -> float:
    """The load's mass × its contingency (kg): what its gear is rated against everywhere."""
    return _mass(ld) * _contingency(ld)


# ---------------------------------------------------------------------------------------------------------------------
# what a result was made from

def _flat(g):
    """``g`` without groups, to read only (``lifting_set.flatten`` copies the whole set: a millisecond at every step of
    a drag)."""
    return LS.flatten(g) if any(n.get("kind") == "group" for n in g.nodes) else g


def _text(g, ld) -> str:
    """The set without what changes no number (where its nodes stand on the canvas) and the library items in it as they
    are now: an item changed in the library is another set."""
    from . import lifting_rig as RG
    g = LS.as_graph(g)
    nodes = [{k: v for k, v in n.items() if k != "pos"} for n in g.nodes]
    look = RG.lookup(ld.id_data)
    items = [look(r) for r in sorted({str(n["ref"]) for n in _flat(g).nodes if n.get("ref")})]
    return repr((nodes, g.links, g.method, items))


def key(ld, g=None) -> tuple:
    """(what must be equal, places in metres that may differ by ``MOVED``) of a load and its set. Cheap: no mesh is
    read and nothing worked out."""
    from . import gear_nodes as GN
    from . import lifting_rig as RG
    lib = (RG.project_stamp(ld.id_data), lifting._LIB.get("at"))
    raw = (ld.get(GN.KEY, ""), lib)
    if g is None:
        if raw != _TEXT.get("raw"):
            _TEXT.update(raw=raw, text=_text(GN.graph(ld), ld))
        text = _TEXT["text"]
    else:
        text = _text(g, ld)
    c = lifting.cog_world(ld)
    exact = [text, round(_mass(ld), 3), _contingency(ld), RG.multi_of(ld)]
    places = []
    hung = ld.rig_state != "NONE"
    try:
        Mi = np.linalg.inv(np.asarray(RG.rest_matrix(ld), float)) if hung else np.eye(4)
    except np.linalg.LinAlgError:
        Mi = np.eye(4)
    c0 = (Mi @ np.r_[np.asarray(c, float), 1.0])[:3] if c is not None else np.zeros(3)
    from . import logic
    for items, extra in ((ld.points, True), (ld.wraps, False)):
        for p in items:
            if p.obj is None:
                exact.append((p.node, ""))
                continue
            M = Mi @ np.asarray(logic.world(p.obj), float)
            q = (M @ np.r_[np.asarray(p.co, float), 1.0])[:3] - c0
            a = M[:3, :3] @ np.asarray(p.axis, float)
            places += [*q, *(a * 0.1)]              # (an axis turned by 0.1° is a change)
            if extra:
                exact.append((p.node, p.obj.name))
                places += [float(p.hole), float(p.plate)]
            else:
                me = p.obj.data
                exact.append((p.node, p.obj.name, len(getattr(me, "vertices", ())), len(getattr(me, "polygons", ()))))
                places += [*M[0, :3], *M[1, :3]]    # a turned part is cut by its sling elsewhere
                places += [float(v) for i in (0, 6) for v in p.obj.bound_box[i]]
    if hung:
        exact.append(("hook", hash(ld.rig_result)))
    return tuple(exact), tuple(float(x) for x in places)


_TEXT: dict = {}


def same(a, b) -> bool:
    return (a is not None and b is not None and a[0] == b[0] and len(a[1]) == len(b[1])
            and all(abs(x - y) <= MOVED for x, y in zip(a[1], b[1])))


def stamp(k) -> list:
    """A key as Put on the load stores it (JSON): a check sum of what must be equal, and the places."""
    import hashlib
    exact, places = _rest(k)
    return [hashlib.sha1(repr(exact).encode("utf-8")).hexdigest()[:16], [round(x, 6) for x in places]]


def same_stamp(a, b) -> bool:
    try:
        return a[0] == b[0] and len(a[1]) == len(b[1]) and all(abs(x - y) <= MOVED for x, y in zip(a[1], b[1]))
    except (TypeError, IndexError, KeyError):
        return False


def _rest(k) -> tuple:
    """A key without the hang on the hook: what is worked out at rest does not ask for it."""
    return tuple(x for x in k[0] if not (isinstance(x, tuple) and x and x[0] == "hook")), k[1]


def _kept(k):
    k = _rest(k)
    for i, (kk, v) in enumerate(_KEPT):
        if same(kk, k):
            _KEPT.append(_KEPT.pop(i))
            return v
    return None


def _keep(k, v) -> None:
    k = _rest(k)
    _KEPT[:] = [x for x in _KEPT if not same(x[0], k)][-(KEEP - 1):] + [(k, v)]


def forget() -> None:
    """Another project was opened, or the parts were made again (a model update)."""
    _KEPT.clear()
    _TEXT.clear()
    _COST.clear()


# ---------------------------------------------------------------------------------------------------------------------
# worked out on the load at rest (Put on the load takes the same)

@dataclass
class Worked:
    """What the hang at rest gives for one key."""
    angles: dict = field(default_factory=dict)
    derate: dict = field(default_factory=dict)
    hitch: dict | None = None
    pull: dict = field(default_factory=dict)
    tops: dict = field(default_factory=dict)
    ends: dict = field(default_factory=dict)            # {round-part end: its sling's worst check, "bad" | "warn"}
    reds: list = field(default_factory=list)
    error: str = ""               # it cannot be worked out: why, in plain words


def rest_points(ld, ids) -> list:
    """The picked points as ``core/lifting_snap.LiftPoint`` s, named 1, 2 …, where they are with the load at rest."""
    from . import gear_window as GW
    from . import lifting_rig as RG
    have = GW.taken(ld)
    pts = [GW.lift_point(ld.points[have[nid]], str(k)) for k, nid in enumerate(ids, 1)]
    if ld.rig_state != "NONE":
        Mi = np.linalg.inv(np.asarray(RG.rest_matrix(ld), float))
        pts = [SN.hanging(p, Mi) for p in pts]
    return pts


def rest_cog(ld) -> np.ndarray:
    from . import lifting_rig as RG
    c = np.asarray(lifting.cog_world(ld), float)
    if ld.rig_state == "NONE":
        return c
    return (np.linalg.inv(np.asarray(RG.rest_matrix(ld), float)) @ np.r_[c, 1.0])[:3]


def place(ld, g, kg: float):
    """The set put on its picked points at rest: ``core/lifting_snap.place`` / ``place_spreader``. ValueError in words."""
    from . import lifting_rig as RG
    look = RG.lookup(ld.id_data)
    ids = GP.numbered(g)
    pts = rest_points(ld, ids)
    cog = rest_cog(ld)
    by_end = dict(zip(ids, pts))
    spread = any(n.get("kind") == "spreader" for n in LS.flatten(g).nodes)
    try:
        if spread:
            return SN.place_spreader(g, list(pts), kg, cog, lookup=look)
        named = SN.name_points(list(pts), cog)            # (names them A, B … by angle: the swap below)
        return SN.place(g, named, kg, cog, swap=GP.swap_for(ids, by_end, named), lookup=look,
                        multi=RG.multi_of(ld))            # task 0689: as the plan's C3 row
    except ValueError:
        raise
    except Exception as exc:  # noqa: BLE001 – G1 cannot solve this kind of set yet: said, never a traceback
        raise ValueError("This set cannot be put on the load yet: a spreader with legs beside it is not solved by "
                         f"this version ({type(exc).__name__}).") from None


def _spreader(g, look):
    """(its node, its own mass kg, the slings of the set it hangs from) of the set's one spreader, or None."""
    f = LS.flatten(g)
    n = next((n for n in f.nodes if n.get("kind") == "spreader"), None)
    if n is None:
        return None
    ups = [k["from"] for k in LS.ins_in_order(f, n["id"]) if f.kind(k["from"]) in LS.SLINGS]
    return n["id"], float(LS.numbers(n, look).mass or 0.0), ups


def _pulls(h, kg: float, mode: str) -> dict:
    """{the hang's leg name: (its angle, its planned pull ÷ the weight below it)} for the legs of the load: the plan's
    force (``lifting_hang.design_force``); on a rigid load never less than the leg's own force in this hang."""
    out = {}
    three = len([x for x in h.legs if x.at_hook]) >= 3
    for lg in h.legs:
        f = HG.design_force(h, lg, kg, mode)
        if mode == "rigid" or not three:
            f = max(f, float(lg.force))
        out[lg.name] = (float(lg.angle), f / (G * kg))
    return out


def _top_pulls(h, kg: float, sp, mode: str, reds: list) -> tuple[dict, dict, dict]:
    """(angles, pulls, own top slings) of what the spreader ``sp`` hangs from: the set's slings above it, or its own."""
    sid, sm, ups = sp
    legs = [lg for lg in h.legs if lg.at_hook]
    if not legs:
        return {}, {}, {}
    if len(ups) > 1:
        by = {lg.name: lg for lg in legs}
        angles, pull = {}, {}
        for i, u in enumerate(ups):
            lg = by.get(f"top {u}") or (legs[i] if i < len(legs) else max(legs, key=lambda x: x.force))
            angles[u] = float(lg.angle)
            if mode == "rigid" or len(ups) < 3:
                pull[u] = float(lg.force) / (G * (kg + sm))
        return angles, pull, {}
    steep = max(float(lg.angle) for lg in legs if lg.taut) if any(lg.taut for lg in legs) else 0.0
    if steep > LS.MAX_BETA + 1e-9:
        reds.append(f"The spreader's own top slings stand {UT.deg(steep, 0)} from the vertical: above "
                    f"{UT.angle(LS.MAX_BETA)} a sling is not rated. Use longer top slings.")
    return {}, {}, {sid: max(float(lg.force) for lg in legs) / (G * (kg + sm))}


def _own_reds(ld, h, drops: list, kg: float) -> list:
    """The red checks of the user's own spreader (``lifting_own.use_checks``: its position, a point's own WLL, its top
    slings' limit), as the plan's Own gear row says them. ``drops``: (bottom padeye in its frame, the leg's force N)."""
    from ..core import lifting_own as LO
    from . import lifting_rig as RG
    own = RG.own_of(ld, ld.id_data)
    if own is None:
        return []
    item, i = own["item"], own["position"]
    pts = item.position_points(i) if (not item.positions or 0 <= i < len(item.positions)) else []
    shares = []
    for b in pts:
        q = np.asarray(b.p, float)
        k = min(range(len(drops)), key=lambda j: float(np.linalg.norm(np.asarray(drops[j][0], float) - q)),
                default=None)
        shares.append(drops[k][1] / G / 1000.0 if k is not None else float("nan"))
    angles = [lg.angle for lg in h.legs if lg.at_hook and lg.taut]
    return [c.words for c in LO.use_checks(item, position=i, top_angles=angles, load=kg / 1000.0, shares=shares or None)
            if c.level == LO.RED]


def _port_eyes(g, placed, look) -> list:
    """[(bottom padeye in the spreader's frame, its leg's force N)] of a set put on lift points."""
    f = LS.flatten(g)
    sp = next(n for n in f.nodes if n.get("kind") == "spreader")
    eyes = LS.spreader_bottom(sp, look)
    by = {lg.name: lg for lg in placed.hang.legs}
    out = []
    for e, name in placed.ends.items():
        up = LS.path_up(f, e)
        child = up[up.index(sp["id"]) - 1]
        port = next((int(k.get("port", 0) or 0) for k in f.links if k["from"] == sp["id"] and k["to"] == child), 0)
        if name in by and port < len(eyes):
            out.append((eyes[port], float(by[name].force)))
    return out


def from_placed(ld, g, placed, kg: float) -> Worked:
    """What ``core/lifting_snap``'s result gives the rating."""
    from . import gear_window as GW
    from . import lifting_rig as RG
    w = Worked(reds=list(placed.hang.problems))
    mode = RG.multi_of(ld)
    look = RG.lookup(ld.id_data)
    got = _pulls(placed.hang, kg, mode)
    for leg, lg in GW.leg_pairs(placed):
        w.angles[leg], w.pull[leg] = got[lg.name]
    f = LS.flatten(g)
    for e, name in placed.ends.items():                 # the shackle at each point, at its side share as it hangs
        sn = placed.snaps.get(name)
        up = LS.path_up(f, e)[1:]
        sh = next((x for x in up[:next((i for i, x in enumerate(up) if f.kind(x) in LS.SLINGS), 0)]
                   if f.kind(x) == "shackle"), None)
        if sn is not None and sh is not None:
            w.derate[sh] = float(sn.share)
    sp = _spreader(g, look)
    if sp is not None and len(placed.hang.poses) > 1:
        a, p, w.tops = _top_pulls(placed.hang, kg, sp, mode, w.reds)
        w.angles.update(a)
        w.pull.update(p)
        w.reds += _own_reds(ld, placed.hang, _port_eyes(g, placed, look), kg)
    return w


def from_wrapped(ld, g, res, kg: float) -> Worked:
    """What ``core/lifting_wrap``'s result gives the rating: each sling's factor in its hitch, its leg's angle (a basket's
    factor holds its legs' angle already) and the mass it is planned for, as the plan's C4 row (``planned_by``)."""
    from . import lifting_rig as RG
    mode = RG.multi_of(ld)
    look = RG.lookup(ld.id_data)
    w = Worked(hitch=dict(res.factors()), reds=[])
    leg_of = {end["id"]: leg for leg, end, _f in LS._wrapped_legs(LS.flatten(g), None)}
    plan = getattr(res, "plan", None)
    owner = {}
    for p in res.paths:
        for nm in ([f"{p.name}1", f"{p.name}2"] if p.hitch == "basket" else [p.name]):
            owner[nm] = p
    for p in res.paths:
        mine = [lg for lg in res.hang.legs if owner.get(lg.name) is p]
        leg = leg_of.get(p.end)
        worst = {c for c, _x in p.rating.checks} if p.rating and p.rating.wll else {CW.RED}
        if worst & {CW.RED, CW.AMBER}:
            w.ends[p.end] = "bad" if CW.RED in worst else "warn"
        if p.rating is None or not p.rating.wll or not p.rating.factor:
            w.reds.append(f"Sling {p.name}: " + (p.rating.words if p.rating else "not rated"))
            w.hitch.pop(p.end, None)
        elif any(c == CW.RED for c, _x in p.rating.checks):
            w.reds += [x for c, x in p.rating.checks if c == CW.RED]
        if leg is None:
            continue
        steep = max((float(lg.angle) for lg in mine), default=0.0)
        carried = CW.carried_by(p.hitch, mine, p.across)
        w.angles[leg] = 0.0 if p.hitch == "basket" else steep
        w.pull[leg] = CW.planned_by(carried, p.hitch, kg, len(res.paths), steep, plan is not None, mode) / kg
    sp = _spreader(g, look) if plan is not None else None
    if sp is not None:
        a, p, w.tops = _top_pulls(res.hang, kg, sp, mode, w.reds)
        w.angles.update(a)
        w.pull.update(p)
        eyes = [(plan["bottom"][plan["ports"][x.end]], sum(float(lg.force) for lg in res.hang.legs
                                                           if owner.get(lg.name) is x)) for x in res.paths
                if not x.across]
        if len(eyes) == len(res.paths):
            w.reds += _own_reds(ld, res.hang, eyes, kg)
    return w


def _missing(ld, g) -> str:
    """What still has to be picked or given before the set can be worked out on the load ('' = nothing)."""
    from . import gear_window as GW
    if _mass(ld) <= 0:
        return "the load has no mass yet"
    if lifting.cog_world(ld) is None:
        return "the load has no CoG yet"
    f = _flat(g)
    ends = [n["id"] for n in f.nodes if n.get("kind") in LS.END_KINDS]
    if not ends:
        return "the set has no end on the load"
    have = {**GW.taken(ld), **GW.wraps_taken(ld)}
    points = {n: ld.points[i].obj for n, i in GW.taken(ld).items()}
    if any(e not in have or points.get(e, True) is None for e in ends):
        return "its points are not all picked"
    return ""


def work(ld, g, k=None) -> Worked:
    """The set worked out on the load at rest (kept under its key). Never raises: ``Worked.error`` says why not."""
    k = k or key(ld, g)
    hit = _kept(k)
    if hit is not None:
        return hit
    t0 = time.perf_counter()
    kg = design_kg(ld)
    try:
        if GP.round_parts(g):
            from . import lifting_wrap as LWB
            w = from_wrapped(ld, g, LWB.solve(ld.id_data, ld, factor=_contingency(ld)), kg)
        else:
            w = from_placed(ld, g, place(ld, g, kg), kg)
    except Exception as exc:  # noqa: BLE001 – a set that cannot be hung: said, and never a tick
        w = Worked(error=str(exc) or type(exc).__name__)
    ms = (time.perf_counter() - t0) * 1000.0
    from . import gear_nodes as GN
    _COST[GN._ref(ld)] = ms
    STATS["worked"] += 1
    STATS["ms"] = ms
    _keep(k, w)
    return w


def _angle(rest: float | None, hook: float) -> float:
    """The angle a sling's factor is looked up at: Put on's, which starts a leg at the shackle's bow – the hang on the hook
    starts it at the padeye's hole, up to a few degrees flatter on a short sling. What the leg pulls on the hook counts in
    full beside it (``Input.pull``: the plan's own force), so the flatter leg is never lost; above 60° it is not rated."""
    return rest if rest is not None and hook <= LS.MAX_BETA else hook


def _from_hook(ld, g, w: Worked, kg: float) -> bool:
    """Angles, pulls and hitch factors of the hang on the crane's hook over those at rest – while the hang is up to date.
    The plan's rows are made from the same numbers."""
    from . import lifting_rig as RG
    if ld.rig_state == "NONE" or RG.stale(ld.id_data, ld):
        return False
    r = RG.result(ld)
    if not r or not r.get("legs"):
        return False
    look = RG.lookup(ld.id_data)
    f = LS.flatten(g)
    mode = RG.multi_of(ld)
    by: dict = {}
    for lg in r["legs"]:
        by.setdefault(lg.get("sling") or lg["name"], []).append(lg)
    if r.get("wraps"):
        w.hitch = {x["end"]: x["factor"] for x in r["wraps"] if x.get("factor")}
        leg_of = {end["id"]: leg for leg, end, _f in LS._wrapped_legs(f, None)}
        w.reds = []
        for x in r["wraps"]:
            leg = leg_of.get(x["end"])
            if not x.get("factor"):
                w.reds.append(f"Sling {x['name']}: " + (x.get("rating") or "not rated"))
            w.reds += [c[1] for c in x.get("checks", []) if c[0] == CW.RED]
            if leg is not None:
                a = 0.0 if x["hitch"] == "basket" else max((lg["angle"] for lg in by.get(x["name"], [])), default=0.0)
                w.angles[leg] = _angle(w.angles.get(leg), a)
                if x.get("use") is not None:
                    w.pull[leg] = x["use"] * x["wll"] / kg
    else:
        name_of = {p.node: p.name for p in ld.points if p.node}
        for e in LS.ends_of(f):
            leg = next((x for x in LS.path_up(f, e["id"])[1:] if f.kind(x) in LS.SLINGS), None)
            lg = next(iter(by.get(name_of.get(e["id"]), [])), None)
            if leg is None or lg is None:
                return False
            w.angles[leg] = _angle(w.angles.get(leg), float(lg["angle"]))
            three = sum(1 for x in r["legs"] if x["at_hook"]) >= 3
            force = lg.get("planned", lg["force"])
            w.pull[leg] = (max(force, lg["force"]) if mode == "rigid" or not three else force) / (G * kg)
        w.reds = list(r.get("problems") or [])
    sp = _spreader(g, look)
    tops = [lg for lg in r["legs"] if lg["at_hook"]]
    if sp is not None and tops:
        from types import SimpleNamespace
        a, p, w.tops = _top_pulls(SimpleNamespace(legs=[SimpleNamespace(**lg) for lg in tops]), kg, sp, mode, w.reds)
        w.angles.update({u: _angle(w.angles.get(u), x) for u, x in a.items()})
        w.pull.update(p)
    w.reds += [p["message"] for c in r.get("checks", []) if c.get("check") == "Own gear" for p in c.get("parts", [])
               if p.get("status") == "red"]
    return True


def of(ld, g=None, wait: bool = False, sound: bool | None = None) -> Input:
    """The one input of the set's rating for the load ``ld`` (an ``FRLiftLoad``). ``wait``: True = the window while it is
    worked in: a slow working out is left for ``settle`` and the answer says so. ``sound``: whether the set has no problem
    (``lifting_set.problems``), when the caller has just asked."""
    import copy

    from . import gear_nodes as GN
    from . import lifting_rig as RG
    k = key(ld, g)
    g = GN.graph(ld) if g is None else LS.as_graph(g)
    if GP.round_parts(g):
        from . import lifting_wrap as LWB
        g = LWB.filled(g, ld)
    out = Input(graph=g, mass=_mass(ld), contingency=_contingency(ld), multi=RG.multi_of(ld),
                lookup=RG.lookup(ld.id_data), key=k)
    if len(_flat(g).starts()) > 1:
        out.assumed = SEVERAL
        return out
    w = _kept(k)
    if w is None:
        if sound is None:
            sound = not LS.problems(g, solving=True, lookup=out.lookup)
        if not sound or _missing(ld, g):
            out.assumed = NOT_PUT.format(a=UT.angle(ASSUMED))
            return out
        if wait and not bpy.app.background and _COST.get(GN._ref(ld), 1e9) > QUICK_MS:
            out.assumed, out.pending = WORKING, True
            return out
        w = work(ld, g, k)
    if w.error:
        out.assumed = "not worked out on the load: " + w.error
        return out
    w = copy.deepcopy(w)
    out.source = "hook" if _from_hook(ld, g, w, out.kg) else "rest"
    out.angles, out.derate, out.hitch, out.pull, out.tops = w.angles, w.derate, w.hitch, w.pull, w.tops
    out.reds = list(dict.fromkeys(w.reds))
    out.ends = w.ends
    return out


# ---------------------------------------------------------------------------------------------------------------------
# what is said

def state(use: float | None) -> str:
    return "" if use is None else "bad" if use >= 1.0 - 1e-9 else "warn" if use >= 0.8 - 1e-9 else "ok"


def verdict(inp: Input, r: LS.Rating) -> tuple[str, str]:
    """(the summary line, its state) of a rated set: 'ok' – the tick – only when the load's own angles are known, nothing
    is left unchecked and the hardest used piece stands below 80 %."""
    kg = inp.kg
    tail = [inp.assumed] if inp.assumed and kg else []
    if r.not_checked:
        tail.append(LS.not_checked_words(r.not_checked))
    if not r.rating:
        return " · ".join([r.words] + tail), "bad" if kg else "warn"
    use = max([kg / r.rating] + [x.use for x in r.rows if x.use is not None]) if kg else None
    st = state(use)
    if inp.reds and not inp.assumed:
        if st != "bad":                              # (over the rating is said by the numbers)
            tail.insert(0, inp.reds[0])
        st = "bad"
    if st == "ok" and tail:
        st = ""
    text = f"Rating {UT.t(r.rating / 1000, 2)}" + load_words(kg, inp.mass, inp.contingency)
    weak = LS.weakest_words(r)
    return " · ".join([text] + ([weak] if weak else []) + tail), st


# ---------------------------------------------------------------------------------------------------------------------
# never an old tick

def solved(ld, g, inp: Input) -> None:
    """The canvas shows the set of ``ld`` as of now (``gear_nodes.solve`` calls this)."""
    from . import gear_nodes as GN
    GN.STATE["rated_for"] = (GN._ref(ld), inp.key or key(ld, g)) if is_load(ld) else None
    if inp.pending:
        _later()


def _shown():
    """(the load the canvas's numbers are for, their key), or (None, None)."""
    from . import gear_nodes as GN
    ref, k = GN.STATE.get("rated_for") or ("", None)
    if not ref.startswith("LD:"):
        return None, None
    sname, _, lname = ref[3:].partition("\t")
    sc = bpy.data.scenes.get(sname)
    ld = next((x for x in lifting.plan(sc).loads if x.name == lname), None) if sc is not None else None
    return ld, k


def fresh() -> bool:
    """Are the numbers the window shows those of the load as it is now? Asked by every drawing (about 0.1 ms)."""
    ld, k = _shown()
    if ld is None:
        return True
    try:
        return same(key(ld), k)
    except Exception:  # noqa: BLE001 – a load on its way out (a part deleted): worked out again
        return False


def check_shown() -> bool:
    """For a drawing: True when the shown numbers are right; else they are worked out again a moment later."""
    if fresh():
        return True
    _later()
    return False


def again() -> None:
    """The shown load may have changed (its mass, contingency, rule …): worked out again now, with the window closed too."""
    from . import gear_nodes as GN
    ld, _k = _shown()
    if ld is None or fresh():
        return
    GN.solve(GN.graph(ld), ld)


_TIMER = {"at": 0.0}


def _later() -> None:
    from . import gear_nodes as GN
    ref = (GN.STATE.get("rated_for") or ("",))[0]       # (a set that takes long waits longer for the mouse to rest)
    _TIMER["at"] = time.monotonic() + WAIT_S + min(_COST.get(ref, 0.0) / 1000.0, 0.6)
    if bpy.app.background:
        return
    if not bpy.app.timers.is_registered(settle):
        bpy.app.timers.register(settle, first_interval=WAIT_S)


def settle():
    """(timer) Work out what the window waits for, once nothing has changed for ``WAIT_S``."""
    left = _TIMER["at"] - time.monotonic()
    if left > 0.005:
        return left
    from . import gear_nodes as GN
    ld, _k = _shown()
    if ld is None:
        return None
    try:
        g = GN.graph(ld)
        of(ld, g)
        GN.solve(g, ld)
    except Exception as exc:  # noqa: BLE001 – never an error in a timer
        print("Fresing Render: the lifting gear could not be worked out:", exc)
    return None
