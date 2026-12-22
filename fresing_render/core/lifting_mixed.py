"""Prep 0656 (prototype): lift points and slings round a part in ONE set – to one hook, or below one spreader.

``lifting_wrap.solve`` already takes "any other legs" (``lifting_hang.Leg``, body 0): this module makes those legs from
the set's lift points (``PointLeg``: hole, shackle, sling), hangs both together and rates the whole by its SUPPORTS.

* A support = one lift point's leg or one sling round a part (a basket is one support, not two).
* The shackle's crown turns with its leg, so load, wraps and crowns are worked out in rounds (``ROUNDS``).
* ``level=True``: each lift point's sling gets the length at which the load hangs level – the slings round the part keep
  theirs (they are what they are); a chain in whole links, never longer than as made. Straps are not shortened.
* Forces to plan with (``Mixed.planned``): 1–2 supports the hang's own; 3 or more by the project's "3 / 4 legs" rule
  (C3, ``mode``), never less than the hang's own: 'rigid' = two carry – half the load, or what the support carries in any
  pair that can hold the load by itself when that is more; 'equalised' = W / n; 'dnv' = 1.25 W / n.

SI units: m, kg, N. World coordinates of the load at rest, z up."""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field

import numpy as np

from . import lifting_hang as HG
from . import lifting_set as LS
from . import lifting_snap as SN
from . import lifting_wrap as LW

ROUNDS = 6                     # rounds of crowns / lengths and hang
SETTLED = 0.0005               # m: the crowns stand still
G = LW.G


@dataclass
class PointLeg:
    """A lift point's leg: hole, shackle (None: the sling's own hook in the hole), sling."""
    node: str                  # the lift_point node
    point: SN.LiftPoint
    shackle: SN.Shackle | None
    leg: str                   # the sling's node
    length: float              # m, as used (``level`` writes it)
    nominal: float = 0.0       # m, as made (0 = ``length``)
    pitch: float = 0.0         # m, a chain's link pitch (0 = cannot be shortened)
    wll: float = 0.0           # kg, one leg straight
    fitting: str = ""          # the shackle's node
    port: int | None = None    # the spreader's bottom padeye (None: to the hook)
    extra: float = 0.0         # m between padeye and sling (a shackle there)
    crown: np.ndarray | None = None      # rest frame
    snap: SN.Snap | None = None

    @property
    def name(self) -> str:
        return self.point.name


@dataclass
class Mixed:
    wrap: LW.Result            # paths, hang (body 0 the load, body 1 the spreader), spreader
    points: list               # PointLeg, with crown / snap / length as used
    planned: dict = field(default_factory=dict)     # support name -> planned force / own force (≥ 1)
    rows: list = field(default_factory=list)        # one per lift point: dict (force, planned, angle, use, status, words)
    words: list = field(default_factory=list)       # (words, "bad" | "warn" | "ok")
    rounds: int = 0

    @property
    def problems(self) -> list:
        return self.wrap.problems

    @property
    def blocked(self) -> bool:
        return self.wrap.blocked or any(s == "bad" for _w, s in self.words)

    def leg(self, name):
        return next(lg for lg in self.wrap.hang.legs if lg.name == name)


def point_legs(graph, points: dict, lookup=None, groups=None) -> list:
    """The ``PointLeg``s of a set: ``points`` = {lift_point node id: LiftPoint} (their names are the legs' names)."""
    g = LS.flatten(graph, groups)
    out = []
    for n in g.nodes:
        if n.get("kind") != "lift_point":
            continue
        e = n["id"]
        if e not in points:
            raise LW.WrapError(f"Pick the hole of {g.title(e)} on the load first.")
        up = LS.path_up(g, e)[1:]
        leg = next((x for x in up if g.kind(x) in LS.LEGS), None)
        if leg is None:
            raise LW.WrapError(f"The end {g.title(e)} has no sling above it.")
        fit = next((x for x in up[:up.index(leg)] if g.kind(x) == "shackle"), None)
        s = None
        if fit is not None:
            nd = g.node(fit)
            data = (lookup or LS.default_lookup)(nd["ref"]) if nd.get("ref") else None
            s = SN.Shackle.of_item(data) if data else SN.Shackle.of_wll(float(nd.get("wll", 4.75)), nd.get("style", "bow"))
        num = LS.numbers(g.node(leg), lookup)
        pl = PointLeg(e, points[e], s, leg, num.length, num.nominal or num.length, num.pitch, float(num.wll or 0.0),
                      fit or "")
        sp = next((i for i, x in enumerate(up) if g.kind(x) == "spreader"), None)
        if sp is not None:
            link = next(k for k in g.links if k["from"] == up[sp] and k["to"] == up[sp - 1])
            pl.port = int(link.get("port", 0) or 0)
            pl.extra = sum(LW._inside_length(g.node(x), lookup) for x in up[up.index(leg) + 1:sp]
                           if g.kind(x) == "shackle")
        out.append(pl)
    return out


def _move(M, p):
    return (np.asarray(M, float) @ np.r_[np.asarray(p, float), 1.0])[:3]


def _crowns(pls, tops) -> float:
    """Snap every shackle towards its leg's top (rest frame); how far the crowns moved (m)."""
    far = 0.0
    for p, t in zip(pls, tops):
        if p.shackle is None:
            q = p.point.centre.copy()
        else:
            p.snap = SN.snap(p.point, p.shackle, t)
            q = p.snap.crown
        far = max(far, math.inf if p.crown is None else float(np.linalg.norm(q - p.crown)))
        p.crown = q
    return far


def _level_lengths(pls, wrap_legs, cog, plan_tops) -> None:
    """The lift points' lengths at which the load hangs level, the slings round the part as they are: with the hook over
    the CoG (or the spreader's padeyes level, ``plan_tops`` {port: xy at rest}) at the height the wraps' legs give it."""
    zs = []
    for bottom, L, top_xy in wrap_legs:
        h2 = L * L - float(np.sum((np.asarray(top_xy) - bottom[:2]) ** 2))
        if h2 <= 0:
            return                                       # the wrap does not reach: said by the hang
        zs.append(bottom[2] + math.sqrt(h2))
    z = float(np.mean(zs))
    for p in pls:
        xy = cog[:2] if p.port is None else plan_tops[p.port][:2]
        dz = (0.0 if p.port is None else plan_tops[p.port][2]) + z - p.crown[2]
        need = math.hypot(float(np.linalg.norm(np.asarray(xy) - p.crown[:2])), dz) - p.extra
        if p.pitch > 0:                                  # a chain: whole links, the nearest (never longer than made)
            k = max(0, round((p.nominal - need) / p.pitch))
            p.length = p.nominal - k * p.pitch
        # a strap keeps its length


def solve(ends, pls, mass: float, cog, hook, plan: dict | None = None, level: bool = True,
          mode: str = "rigid") -> Mixed:
    """Hang the load from its slings round a part (``ends``: ``lifting_wrap.End``) and its lift points (``pls``).
    ``plan``: the spreader – {"mass", "cog", "top", "bottom", "top_lengths", "ports" {end node: padeye}, "extra"
    {end node: m}, "between"} as ``lifting_wrap.spreader_plan`` – then every end and every ``PointLeg`` hangs from it."""
    cog, hook = np.asarray(cog, float), np.asarray(hook, float)
    pls = list(pls)
    ends0 = list(ends)
    if plan is not None and any(p.port is None for p in pls):
        raise LW.WrapError("Hang every sling of the set from the spreader, or none of them.")
    M, bodies, tops_legs, top_names = None, [], [], []
    if plan is not None:
        more = [(p.point.centre, p.port) for p in pls]
        M, hang, top_names = LW.spreader_hang(
            ends0, [plan["ports"][e.node] for e in ends0], plan["mass"], plan["cog"], plan["top"], plan["bottom"],
            plan["top_lengths"], extras=[plan.get("extra", {}).get(e.node, 0.0) for e in ends0],
            between=[plan.get("between", {}).get(e.node, []) for e in ends0], more=more)
        tops_legs, bodies = hang["legs"], hang["bodies"]
        padeye = {p.port: _move(M, plan["bottom"][p.port]) for p in pls}
    tops = [hook if p.port is None else padeye[p.port] for p in pls]
    res, rnd = None, 0
    ends_now = [LW._fresh(e) for e in ends0]
    for e in ends_now:                                   # the slings round the part, laid with the load at rest
        LW.prepare(e)
        t = hook if e.top_on is None else np.asarray(e.top_on[1], float)
        LW.place(e, [t] * 2 if e.across else t)
    zref = float(np.mean([e.top_on[1][2] for e in ends_now])) if plan is not None else 0.0
    tz = None if plan is None else {p.port: np.r_[padeye[p.port][:2], padeye[p.port][2] - zref] for p in pls}
    for rnd in range(1, ROUNDS + 1):
        far = _crowns(pls, tops)
        if level:
            before = [p.length for p in pls]
            rows = [(np.asarray(q, float), L + e.top_extra, cog[:2] if plan is None else e.top_on[1][:2])
                    for e in ends_now for q, L in zip(e.points, e.lengths)]
            _level_lengths(pls, rows, cog, tz)
            far = max([far] + [abs(a - p.length) for a, p in zip(before, pls)])
        if res is not None and far < SETTLED:
            break
        legs = list(tops_legs) + [HG.Leg(p.name, None if p.port is None else (1, padeye[p.port]), (0, tuple(p.crown)),
                                         p.length + p.extra) for p in pls]
        ends_now = [LW._fresh(e) for e in ends0]
        res = LW.solve(ends_now, mass, cog, hook, legs=legs, bodies=bodies)
        if res.hang is None:
            return Mixed(res, pls, rounds=rnd)
        Pi = np.linalg.inv(res.hang.poses[0])
        by = {lg.name: lg for lg in res.hang.legs}
        tops = [_move(Pi, by[p.name].top) for p in pls]
    if plan is not None:
        checks = LW.plumb_checks(res, ends_now)
        for p in res.paths:
            if p.rating is not None and p.end in checks:
                p.rating.checks.extend(checks[p.end])
        res.spreader = LW.SpreaderHang(M, np.asarray(res.hang.poses[1], float), top_names, checks)
    out = Mixed(res, pls, rounds=rnd)
    _rate(out, ends_now, mass, mode)
    return out


def supports(mx: Mixed, ends) -> list:
    """[(name, [its hang legs])] – a basket's two legs are one support."""
    by = {lg.name: lg for lg in mx.wrap.hang.legs}
    return [(e.name, [by[n] for n in e.leg_names]) for e in ends] + [(p.name, [by[p.name]]) for p in mx.points]


def _planned(sup, cog_w, W, mode: str = "rigid") -> dict:
    """{support: factor ≥ 1 on its own force}: with 3 or more supports, the most it carries (its vertical share) in any
    pair of supports the CoG lies between (within ``0.02 m`` + 5 % of their distance of the line)."""
    out = {n: 1.0 for n, _l in sup}
    if len(sup) < 3:
        return out
    at, up = {}, {}
    for n, legs in sup:
        at[n] = np.mean([lg.bottom for lg in legs], axis=0)
        up[n] = sum(lg.force * math.cos(math.radians(lg.angle)) for lg in legs)
    least = {"rigid": W / 2, "equalised": W / len(sup), "dnv": 1.25 * W / len(sup)}[mode]
    worst = {n: max(v, least) for n, v in up.items()}
    for a, b in itertools.combinations(out, 2) if mode == "rigid" else ():
        d = (at[b] - at[a])[:2]
        L = float(np.linalg.norm(d))
        if L < 1e-6:
            continue
        t = float((cog_w[:2] - at[a][:2]) @ d) / (L * L)
        off = float(np.linalg.norm(at[a][:2] + t * d - cog_w[:2]))
        if not 0.0 <= t <= 1.0 or off > 0.02 + 0.05 * L:
            continue
        worst[a], worst[b] = max(worst[a], W * (1 - t)), max(worst[b], W * t)
    top = max(up.values())
    return {n: (worst[n] / up[n] if up[n] > 1e-3 * top else 1.0) for n in out}


def _rate(mx: Mixed, ends, mass: float, mode: str = "rigid") -> None:
    h = mx.wrap.hang
    sup = supports(mx, ends)
    mx.planned = _planned(sup, np.asarray(_cog_w(h), float), mass * G, mode)
    paths = {p.name: p for p in mx.wrap.paths}
    for e in ends:
        f, p = mx.planned[e.name], paths[e.name]
        if f > 1.005 and p.rating is not None and p.rating.wll:
            use = LW.carried_by(e.hitch, dict(sup)[e.name], e.across) * f / p.rating.wll
            if use >= 0.8:
                mx.words.append((f"Sling {e.name}: {use * 100:.0f} % as planned for {len(sup)} supports",
                                 "bad" if use > 1 + 1e-9 else "warn"))
    for p in mx.points:
        lg = mx.leg(p.name)
        F = lg.force * mx.planned[p.name] / G
        row = {"node": p.node, "name": p.name, "force": lg.force, "planned": F * G, "angle": lg.angle, "taut": lg.taut,
               "length": p.length, "words": [], "status": "ok"}
        uses = [("the sling", F / p.wll)] if p.wll else []
        if p.shackle is not None:
            sn = SN.snap(SN.hanging(p.point, h.poses[0]), p.shackle, lg.top)
            row["side_angle"] = sn.side_angle
            row["words"] += [(w, "bad" if st == "red" else "warn") for st, w in sn.fit]
            if sn.share <= 0:
                row["words"].append((f"Point {p.name}: the leg pulls {sn.side_angle:.0f}° out of the shackle's plane – "
                                     "not allowed", "bad"))
            else:
                uses.append(("the shackle", F / (p.shackle.wll * sn.share)))
        if uses:
            what, row["use"] = max(uses, key=lambda x: x[1])
            if row["use"] >= 0.8:
                row["words"].append((f"Point {p.name}: {what} is used {row['use'] * 100:.0f} %",
                                     "bad" if row["use"] > 1 + 1e-9 else "warn"))
        if lg.angle > 60.0:
            row["words"].append((f"Point {p.name}: the leg stands {lg.angle:.0f}° from vertical – not rated above 60°", "bad"))
        if not lg.taut:
            row["words"].append((f"Point {p.name}: its sling is slack – it carries nothing", "warn"))
        st = {s for _w, s in row["words"]}
        row["status"] = "bad" if "bad" in st else "warn" if "warn" in st else "ok"
        mx.rows.append(row)
        mx.words += row["words"]
    if len(sup) >= 3:
        mx.words.append((f"{len(sup)} supports on a rigid load: planned as " + {
            "rigid": "two carrying it", "equalised": "an equal share each", "dnv": "1.25 x an equal share"}[mode], "ok"))


def _cog_w(h):
    return h.cogs[0]
