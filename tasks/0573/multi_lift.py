"""Task 0573 (study prototype, not app code): multi-crane lift plans on 0572's lead-motion core – no Blender.

One load on two (or more) hooks, one **master slider** 0 … 100 % over each crane's lead motions (0572's ``Sequence``
with (crane, lead motion) children and (crane, joint) answers), **events** at a % ("Off the saddles", "Handed over to
crane 1"), and at every moment the **share** of each hook, each crane's checks (``lifting_path.Checks.at`` with the
crane's share as its load) and the clearance between the two cranes' booms and ropes.

Three layers, each usable alone:

* ``plumb_shares`` / ``upend_shares`` – the statics of the share with plumb hoist ropes (hand-checkable, the tests);
* ``Crane`` – a library crane placed in the world (``lifting_reach.Rig`` + ``hook_to`` + ``readout``, the app's own);
* ``Lift`` – the load, its planned path ("the load drives the hooks": every crane's joint values come from
  ``hook_to`` at keys of the path, written as the cranes' lead motions), and ``Lift.moment`` = the master slider played
  ("the hooks drive the load": the cranes' joint values from the Sequence -> hook points -> ``lifting_hang.solve`` with
  the hooks as fixed tops -> each rope's force and angle).

Units: world in m (x along the lying load, z up), cranes' joints in their files' degrees / mm, masses kg, forces N.
Everything here is invented: the load "Column C-24" and its lugs; the two cranes are the library's SAMPLE AT-100 and
CC-300 (sample charts, never real makes).
"""

from __future__ import annotations

import math
import os
import sys
import time
from dataclasses import dataclass, field

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in (ROOT, os.path.join(ROOT, "tasks", "0572")):
    if p not in sys.path:
        sys.path.insert(0, p)

import lead_compose as LC                                     # noqa: E402  (0572's prototype core)
from lead_motions import LeadMotion, Row                       # noqa: E402
from fresing_render.core import lifting, lifting_hang as LH    # noqa: E402
from fresing_render.core import lifting_library as LL, lifting_path as LP, lifting_reach as LR   # noqa: E402

G = lifting.G
LIB = os.path.join(ROOT, "fresing_render", "data", "lifting")


# =====================================================================================================================
# 1 · the statics of the share (plumb ropes) – what the app may calculate
# =====================================================================================================================

def plumb_shares(weight: float, cog, points, tol: float = 1e-6):
    """The vertical force on each lift point when every rope hangs plumb (from directly above its point).

    ``points`` / ``cog``: world (x, y[, z]) – only the plan position counts. Returns (shares, words):

    * 1 point: all of it (the CoG must lie under it, else the load turns until it does);
    * 2 points: the lever rule along the line between them; a CoG off that line makes the load turn about it until the
      CoG hangs under it – the shares are those of the CoG's foot on the line (said in words);
    * 3 points not on one line: three equations, three forces – determinate;
    * 4 or more: **statically indeterminate** – the share depends on the stiffness of ropes, cranes and load, so the
      app gives no share (None) and says to plan with fewer carrying (as a 4-leg sling, study 0180 C3).
    A negative share means that rope would have to push: the load tips off it (said in words)."""
    P = np.asarray(points, float)[:, :2]
    g = np.asarray(cog, float)[:2]
    n = len(P)
    if n == 0:
        return None, "No lift point."
    if n == 1:
        off = float(np.linalg.norm(g - P[0]))
        return [float(weight)], ("" if off < tol else f"The load turns until its CoG hangs under the hook "
                                                      f"({off:.2f} m in plan from it now).")
    if n == 2:
        d = P[1] - P[0]
        L2 = float(d @ d)
        if L2 < tol * tol:
            return None, "Both hooks over one point: the share cannot be worked out."
        s = float((g - P[0]) @ d) / L2                     # the CoG's foot on the line, 0 at point 1, 1 at point 2
        words = []
        side = abs(float(d[0] * (g - P[0])[1] - d[1] * (g - P[0])[0])) / math.sqrt(L2)
        if side > tol:
            words.append(f"The load turns about the line between its lift points until its CoG hangs under it "
                         f"(now {side:.2f} m beside it).")
        sh = [float(weight) * (1.0 - s), float(weight) * s]
        if s < -tol or s > 1 + tol:
            words.append("The CoG lies outside the two lift points: one rope would have to push – the load tips.")
        return sh, " ".join(words)
    if n == 3:
        A = np.vstack([np.ones(3), P[:, 0], P[:, 1]])
        if abs(np.linalg.det(A)) < tol:
            return None, "Three lift points on one line: the share cannot be worked out."
        f = np.linalg.solve(A, np.array([weight, weight * g[0], weight * g[1]]))
        words = "" if (f >= -tol * weight).all() else "The CoG lies outside the three lift points: the load tips."
        return [float(x) for x in f], words
    return None, (f"{n} hooks on one load: the share depends on how stiff the ropes, the cranes and the load are – "
                  "plan as if only the hooks the competent person names carry (the app gives no share).")


def upend_shares(weight: float, a: float, b: float, e: float, c: float, theta_deg: float):
    """Hand form of an upending (the tests' reference): a long load turned up by ``theta`` (0 lying, 90 standing) on
    a main hook at its top lug (``a`` m along the axis above the CoG, on the axis) and a tailing hook at its bottom lug
    (``b`` m below the CoG along the axis, ``e`` m off the axis to the side that faces up when lying); the CoG ``c`` m
    off the axis to that same side. Both ropes plumb. Returns (main, tail) in the units of ``weight``.

    Horizontal places along the lift (CoG's axis point at 0): x_A = a cos θ, x_G = −c sin θ, x_B = −b cos θ − e sin θ;
    lever rule: F_tail = W (x_A − x_G) / (x_A − x_B)."""
    t = math.radians(theta_deg)
    xa = a * math.cos(t)
    xg = -c * math.sin(t)
    xb = -b * math.cos(t) - e * math.sin(t)
    tail = weight * (xa - xg) / (xa - xb)
    return weight - tail, tail


def handover_angle(a: float, c: float) -> float:
    """The tilt (degrees) at which the tailing crane's share reaches 0 – the main hook over the CoG:
    a cos θ = −c sin θ  ->  θ = 90° + atan(c / a). With the CoG on the axis (c = 0) exactly 90°."""
    return 90.0 + math.degrees(math.atan2(c, a))


def _circles(c1, r1, c2, r2):
    """The two points where circles (c, r) in a plane meet ([] when they do not)."""
    d = c2 - c1
    D = float(np.hypot(*d))
    if D < 1e-12 or D > r1 + r2 or D < abs(r1 - r2):
        return []
    a = (r1 * r1 - r2 * r2 + D * D) / (2 * D)
    h = math.sqrt(max(0.0, r1 * r1 - a * a))
    m = c1 + a * d / D
    n = np.array([-d[1], d[0]]) / D
    return [m + h * n, m - h * n]


def planar_hang(weight, cog, pa, la, ha, pb, lb, hb, guess_deg: float, span: float = 25.0, n: int = 241):
    """A load on two plumb-ish ropes in one vertical plane (x, z): body points ``cog``, ``pa``, ``pb`` as (along, off)
    in the load, ropes of length ``la`` / ``lb`` from hook points ``ha`` / ``hb`` (x, z). The load comes to rest where
    its CoG is lowest with both ropes at most their length (a rope may go slack). Returns (theta deg, t (x, z), tension
    a, tension b, rope angles a / b from plumb, deg) – tensions in the units of ``weight``.

    For every tilt the CoG's lowest place is the lowest point of the meeting of two discs (each rope's reach); the
    tilt is scanned ±``span``° round ``guess_deg`` and refined (golden section). About 1 ms – fast enough for a slider."""
    cog, pa, pb = (np.asarray(v, float) for v in (cog, pa, pb))
    ha, hb = np.asarray(ha, float), np.asarray(hb, float)

    def place(th):
        t_ = math.radians(th)
        R = np.array([[math.cos(t_), -math.sin(t_)], [math.sin(t_), math.cos(t_)]])
        ca, cb = ha - R @ pa, hb - R @ pb          # where t may lie: within la of ca and within lb of cb
        cand = [ca - np.array([0.0, la]), cb - np.array([0.0, lb])]
        cand += _circles(ca, la, cb, lb)
        ok = [t for t in cand if np.hypot(*(t - ca)) <= la + 1e-9 and np.hypot(*(t - cb)) <= lb + 1e-9]
        if not ok:
            return math.inf, None, R
        t = min(ok, key=lambda t: (R @ cog + t)[1])
        return float((R @ cog + t)[1]), t, R

    ths = np.linspace(guess_deg - span, guess_deg + span, n)
    zs = [place(float(t))[0] for t in ths]
    k = int(np.argmin(zs))
    lo, hi = ths[max(0, k - 1)], ths[min(n - 1, k + 1)]
    g = (math.sqrt(5) - 1) / 2
    for _ in range(40):
        m1, m2 = hi - g * (hi - lo), lo + g * (hi - lo)
        if place(m1)[0] < place(m2)[0]:
            hi = m2
        else:
            lo = m1
    th = 0.5 * (lo + hi)
    _z, t, R = place(th)
    A, B = R @ pa + t, R @ pb + t
    ua, ub = ha - A, hb - B
    taut_a = abs(np.hypot(*ua) - la) < 1e-4 * max(1.0, la)
    taut_b = abs(np.hypot(*ub) - lb) < 1e-4 * max(1.0, lb)
    ua, ub = ua / np.hypot(*ua), ub / np.hypot(*ub)
    if taut_a and taut_b:
        Gw = R @ cog + t                              # forces and the moment about the CoG (plumb ropes are parallel:
        cr = lambda r, u: float(r[0] * u[1] - r[1] * u[0])  # noqa: E731   the moment decides)
        Mx = np.array([[ua[0], ub[0]], [ua[1], ub[1]], [cr(A - Gw, ua), cr(B - Gw, ub)]])
        Ta, Tb = np.linalg.lstsq(Mx, np.array([0.0, weight, 0.0]), rcond=None)[0]
    elif taut_a:
        Ta, Tb = weight / ua[1], 0.0
    else:
        Ta, Tb = 0.0, weight / ub[1]
    ang = lambda u: math.degrees(math.atan2(abs(u[0]), u[1]))   # noqa: E731
    return th, t, float(Ta), float(Tb), ang(ua), ang(ub)


# =====================================================================================================================
# 2 · a library crane placed in the world
# =====================================================================================================================

@dataclass
class Crane:
    """A crane of the library standing at ``place`` = (x, y) m, its model's +x turned ``heading`` degrees about up."""
    key: str                       # "Crane 1" – the Sequence's machine key
    item: str                      # "CC-300"
    place: tuple
    heading: float = 0.0
    allowable_pa: float | None = None
    mat: tuple | None = None

    def __post_init__(self):
        it = LL.read_item(os.path.join(LIB, self.item))
        self.data = it.data
        self.charts = LL.charts_of(it)
        self.rig = LR.Rig(self.data)
        have = LR.setup_values(self.charts)
        self.setup = {k: v[-1] for k, v in have.items()}          # the most counterweight / widest spread it has
        self.poses = {p["name"]: dict(p["values"]) for p in self.data["rig"]["poses"]}
        self.start = dict(self.poses.get("Working") or next(iter(self.poses.values())))
        hb = (self.data.get("mass") or {}).get("hook_block") or 0.0
        self.hook_block_kg = float(hb) * 1000.0
        h = math.radians(self.heading)
        self.R = np.array([[math.cos(h), -math.sin(h), 0.0], [math.sin(h), math.cos(h), 0.0], [0.0, 0.0, 1.0]])
        self.t = np.array([self.place[0], self.place[1], 0.0])
        self.plan = LP.Plan(load_kg=0.0, hook_block_kg=self.hook_block_kg,
                            counterweight_kg=self.setup.get("counterweight"), spread=self.setup.get("outriggers"),
                            allowable_pa=self.allowable_pa, mat=self.mat)
        self.checks = LP.Checks(self.data, self.charts, self.plan)

    # model frame (mm) <-> world (m)
    def to_model(self, p):
        return (self.R.T @ (np.asarray(p, float) - self.t)) * 1000.0

    def to_world(self, q):
        return self.R @ (np.asarray(q, float) / 1000.0) + self.t

    def hook(self, values) -> np.ndarray:
        return self.to_world(self.rig.hook(values))

    def boom(self, values):
        """(foot, head) of the boom in the world (m): the luff joint's point and the hoist's head point."""
        foot = self.to_world(self.rig.point(self.rig.role["luff"], values))
        head = self.to_world(self.rig.point(self.rig.role["hoist"], values))
        return foot, head

    def hook_to(self, target_world, current, load_kg: float = 0.0) -> dict:
        a = LR.hook_to(self.rig, self.to_model(target_world), current, self.charts, self.setup, load_kg=load_kg,
                       hook_block_kg=self.hook_block_kg)
        if not a.ok:
            raise ValueError(f"{self.key} ({self.item}) cannot reach {np.round(target_world, 2)}: {a.reason}")
        out = dict(current)
        out.update(a.values)
        return out

    def rows(self, values, share_kg: float) -> list:
        """The crane's checks at one moment with its share of the load (0348's ``Checks.at``)."""
        self.plan.load_kg = max(0.0, share_kg)
        return self.checks.at(values)

    def readout(self, values, share_kg: float):
        return LR.readout(self.rig, values, self.charts, self.setup, load_kg=max(0.0, share_kg),
                          hook_block_kg=self.hook_block_kg)


# =====================================================================================================================
# 3 · the load, its planned path, the cranes' lead motions, the master slider
# =====================================================================================================================

@dataclass
class Column:
    """The invented load: a column lying along +x, bottom end at x = 0. Body points as (along the axis from the bottom,
    across (y), off the axis to the side that faces up when lying)."""
    name: str = "Column C-24"
    mass: float = 20000.0          # kg (invented)
    length: float = 24.0
    cog: tuple = (12.0, 0.0, 0.3)  # 0.3 m off the axis: platforms on one side (invented)
    trunnions: tuple = ((22.5, 1.3, 0.0), (22.5, -1.3, 0.0))
    tail_lug: tuple = (0.0, 0.0, 0.9)
    main_leg: float = 6.0          # m, each of the main crane's two legs (hook -> trunnion)
    tail_leg: float = 4.0          # m, the tailing crane's one leg (hook -> tail lug)
    rest_height: float = 1.5       # the axis on its saddles (m)

    @property
    def a(self):                   # main lug above the CoG along the axis
        return self.trunnions[0][0] - self.cog[0]

    @property
    def b(self):
        return self.cog[0] - self.tail_lug[0]

    @property
    def main_drop(self):           # hook above the trunnions' middle with both legs taut
        return math.sqrt(self.main_leg ** 2 - self.trunnions[0][1] ** 2)


def pose(theta_deg: float, bottom_xz) -> tuple:
    """(R, t): body (along, across, off) -> world. Tilted up by ``theta`` about the world's y (top end rising), the
    bottom end's axis point at (x, 0, z)."""
    t = math.radians(theta_deg)
    R = np.array([[math.cos(t), 0.0, -math.sin(t)], [0.0, 1.0, 0.0], [math.sin(t), 0.0, math.cos(t)]])
    return R, np.array([bottom_xz[0], 0.0, bottom_xz[1]])


def world(Rt, p):
    R, t = Rt
    return R @ np.asarray(p, float) + t


# the phases of the plan on the master slider (%); the hand-over % is found, not typed
PHASES = (("Lift off", 0.0, 10.0), ("Upend", 10.0, 85.0), ("Release the tail", 85.0, 90.0), ("Set down", 90.0, 100.0))


@dataclass
class Lift:
    col: Column = field(default_factory=Column)
    main: Crane = None
    tail: Crane = None
    x_final: float = 8.0           # where the main lugs end up (x), the column standing
    lift_off: float = 0.5          # m above the saddles
    tail_drop: float = 2.0         # m the tailing hook lowers to go slack (more than the set-down: else it catches the load again)
    set_down: float = 1.2          # m the main crane lowers at the end
    keys: int = 16                 # keys of the Upend phase per crane (the lead motions' rows; experiments.py: 2 … 32)

    def __post_init__(self):
        if self.main is None:
            self.main = Crane("Crane 1", "CC-300", (24.0, -14.0), heading=0.0, allowable_pa=400e3)
        if self.tail is None:
            self.tail = Crane("Crane 2", "AT-100", (4.5, -11.0), heading=0.0, allowable_pa=300e3, mat=(1.5, 1.5))
        self.theta_end = handover_angle(self.col.a, self.col.cog[2])

    # ---- the planned path of the load (what the engineer drags) ------------------------------------------------
    def planned(self, p: float):
        """(theta, bottom (x, z), main hook, tail hook) at master position p (%) – the load drives the hooks."""
        c = self.col
        z0 = c.rest_height
        x_top0 = c.trunnions[0][0]
        if p <= 10.0:
            s = LC.lm_core.ease("SMOOTH", p / 10.0)
            th, xb, zb = 0.0, 0.0, z0 + self.lift_off * s
        else:
            s = LC.lm_core.ease("SMOOTH", min(1.0, (p - 10.0) / 75.0))
            th = self.theta_end * s
            xa = x_top0 + (self.x_final - x_top0) * s           # the main lugs' x: from over them to the final place
            xb = xa - c.trunnions[0][0] * math.cos(math.radians(th))
            zb = z0 + self.lift_off
        drop_m = 0.0
        if p > 90.0:
            drop_m = self.set_down * LC.lm_core.ease("SMOOTH", (p - 90.0) / 10.0)
            zb -= drop_m
        Rt = pose(th, (xb, zb))
        mid = world(Rt, (c.trunnions[0][0], 0.0, 0.0))
        main_hook = mid + np.array([0.0, 0.0, c.main_drop])
        tail_hook = world(Rt, c.tail_lug) + np.array([0.0, 0.0, c.tail_leg])
        if p > 85.0:
            tail_hook = tail_hook - np.array([0.0, 0.0, self.tail_drop * LC.lm_core.ease("SMOOTH",
                                                                                           min(1.0, (p - 85.0) / 5.0))])
            tail_hook[2] += drop_m                              # the tail hook stays where it was while crane 1 lowers
        return th, (xb, zb), main_hook, tail_hook

    def share_planned(self, p: float):
        """(main, tail) kg by the hand form along the planned path (plumb ropes)."""
        th = self.planned(p)[0]
        if p >= 87.5:
            return float(self.col.mass), 0.0
        m, t = upend_shares(self.col.mass, self.col.a, self.col.b, self.col.tail_lug[2], self.col.cog[2], th)
        return m, t

    # ---- the cranes' lead motions from the plan --------------------------------------------------------------
    def build(self):
        """Each crane's lead motions (one per phase, its joints in rows between keys, LINEAR), the master Sequence on
        0572's core and the events. Returns (machines, seq, look)."""
        mk = {self.main.key: {}, self.tail.key: {}}
        cur = {self.main.key: dict(self.main.start), self.tail.key: dict(self.tail.start)}
        cranes = {self.main.key: self.main, self.tail.key: self.tail}
        seq_rows = []
        for name, a, b in PHASES:
            n = 2 if name != "Upend" else self.keys + 1
            ps = np.linspace(a, b, n)
            for key, cr in cranes.items():
                if name == "Set down" and key == self.tail.key:
                    continue
                vals = []
                for p in ps:
                    _th, _b, mh, th_ = self.planned(float(p))
                    target = mh if key == self.main.key else th_
                    share = self.share_planned(float(p))[0 if key == self.main.key else 1]
                    v = cr.hook_to(target, cur[key], load_kg=share)
                    cur[key] = v
                    vals.append(v)
                rows = []
                joints = [j for j in vals[0] if any(abs(vv[j] - vals[0][j]) > 1e-6 for vv in vals)]
                for j in joints:
                    for k in range(n - 1):
                        w0 = 100.0 * k / (n - 1)
                        w1 = 100.0 * (k + 1) / (n - 1)
                        rows.append(Row(j, vals[k][j], vals[k + 1][j], w0, w1, "LINEAR"))
                lname = {"Lift off": "Lift off", "Upend": "Upend" if key == self.main.key else "Follow in",
                         "Release the tail": "Hold" if key == self.main.key else "Release",
                         "Set down": "Set down"}[name]
                if rows:
                    mk[key][lname] = LeadMotion(lname, rows, 4.0 * (b - a) / 10.0)
                    seq_rows.append(LC.ChildRow((key, lname), a, b, 0.0, 100.0, "LINEAR"))
        self.start_values = {self.main.key: dict(self.main.start), self.tail.key: dict(self.tail.start)}
        # the first key of every crane is where it starts: its joints there
        for key, cr in cranes.items():
            th = self.planned(0.0)
            target = th[2] if key == self.main.key else th[3]
            self.start_values[key] = cr.hook_to(target, cr.start)
        self.machines = mk
        self.seq = LC.Sequence("Upend Column C-24", seq_rows, [], 60.0)
        self.look = LC.machines_lib(mk)
        return mk, self.seq, self.look

    def joint_values(self, p: float) -> dict:
        """{crane key: {joint: value}} at master position p – 0572's ``values`` over the Sequence, on top of where each
        crane starts (a joint no lead motion moves stays there)."""
        got = LC.values(self.seq, p, self.look)
        out = {k: dict(v) for k, v in self.start_values.items()}
        for (mach, j), v in got.items():
            out[mach][j] = v
        return out

    # ---- the master slider played: the hooks drive the load ---------------------------------------------------
    def hang(self, hooks: dict, prev=None):
        """The load on the two cranes' hooks (``lifting_hang.solve``, the hooks as fixed tops). ``prev``: the last
        moment's pose (R, t) – the load starts from it (warm start). Returns (Hang, pose)."""
        c = self.col
        Rt = prev if prev is not None else pose(0.0, (0.0, c.rest_height + self.lift_off))
        # never start with a leg longer than it may be: move the start up until every leg is at most its length
        tops = {0: hooks[self.main.key], 1: hooks[self.main.key], 2: hooks[self.tail.key]}
        pts = (c.trunnions[0], c.trunnions[1], c.tail_lug)
        lens = (c.main_leg, c.main_leg, c.tail_leg)
        for _ in range(60):
            over = max(np.linalg.norm(tops[i] - world(Rt, pts[i])) - lens[i] for i in range(3))
            if over <= 0.05:                   # a few cm too long: Newton pulls it in; slack legs start badly
                break
            Rt = (Rt[0], Rt[1] + np.array([0.0, 0.0, over - 0.02]))
        cog = world(Rt, c.cog)
        legs = [LH.Leg("Crane 1 · trunnion L", LH.fixed(hooks[self.main.key]), (0, world(Rt, c.trunnions[0])),
                       c.main_leg),
                LH.Leg("Crane 1 · trunnion R", LH.fixed(hooks[self.main.key]), (0, world(Rt, c.trunnions[1])),
                       c.main_leg),
                LH.Leg("Crane 2 · tail lug", LH.fixed(hooks[self.tail.key]), (0, world(Rt, c.tail_lug)), c.tail_leg)]
        keep = LH._start
        LH._start = lambda _sys: None              # start from Rt as it is (the app's start puts the load level under
        try:                                       # the mean of the tops – wrong for a tilting load on two hooks)
            h = LH.solve([LH.Body(c.mass, tuple(cog), c.name)], legs, hook=hooks[self.main.key])
        finally:
            LH._start = keep
        M = h.poses[0]
        R2 = M[:3, :3] @ Rt[0]
        t2 = M[:3, :3] @ Rt[1] + M[:3, 3]
        return h, (R2, t2)

    def moment(self, p: float, prev=None) -> dict:
        """Everything at master position p: joint values, hooks, the hang (shares, rope angles), each crane's checks,
        clearance between the cranes. ``prev``: the pose of the moment before (warm start)."""
        vals = self.joint_values(p)
        cranes = {self.main.key: self.main, self.tail.key: self.tail}
        hooks = {k: cr.hook(vals[k]) for k, cr in cranes.items()}
        pl = self.planar(hooks, self.planned(p)[0])
        if prev is None:
            prev = pose(pl["theta"], pl["bottom"])
        h, Rt = self.hang(hooks, prev)
        share = {self.main.key: 0.0, self.tail.key: 0.0}
        angle = {self.main.key: 0.0, self.tail.key: 0.0}
        for lg in h.legs:
            k = lg.name.split(" · ")[0]
            share[k] += lg.force * max(0.0, (lg.top - lg.bottom)[2]) / max(1e-12, np.linalg.norm(lg.top - lg.bottom)) / G
        # the rope from the boom head to the hook: off plumb when the legs pull sideways (their horizontal sum)
        for k in cranes:
            fh = np.zeros(3)
            for lg in h.legs:
                if lg.name.startswith(k) and lg.taut:
                    d = lg.top - lg.bottom
                    fh += lg.force * d / np.linalg.norm(d)
            angle[k] = math.degrees(math.atan2(math.hypot(fh[0], fh[1]), max(1e-12, fh[2]))) if fh[2] > 0 else 0.0
        rows = {k: cranes[k].rows(vals[k], share[k]) for k in cranes}
        tilt = math.degrees(math.atan2(Rt[0][2, 0], Rt[0][0, 0]))
        return {"p": p, "values": vals, "planar": pl, "hooks": hooks, "hang": h, "pose": Rt, "share": share, "angle": angle,
                "rows": rows, "tilt": tilt, "clear": self.clearance(vals)}

    def play(self, ps) -> list:
        """Each moment starts from the planned pose at that % (always within a few dm of where it hangs); a chain of
        warm starts from the moment before was tried and fails now and then (lifting_hang's Newton from a pose with a
        slack leg) – see the report."""
        return [self.moment(float(p)) for p in ps]

    def planar(self, hooks, guess_deg) -> dict:
        """The fast planar hang (``planar_hang``) for the hooks (their x, z): shares (kg, vertical), rope angles, the
        pose's tilt and bottom point – the live share, and the 3-D solver's start."""
        c = self.col
        two = lambda p: np.array([p[0], p[2]])                    # noqa: E731
        th, t, Ta, Tb, aa, ab = planar_hang(c.mass, two(c.cog), two(c.trunnions[0]), c.main_drop,
                                            two(hooks[self.main.key]), two(c.tail_lug), c.tail_leg,
                                            two(hooks[self.tail.key]), guess_deg)
        return {"theta": th, "bottom": (float(t[0]), float(t[1])),
                "share": {self.main.key: Ta * math.cos(math.radians(aa)), self.tail.key: Tb * math.cos(math.radians(ab))},
                "angle": {self.main.key: aa, self.tail.key: ab}}

    # ---- clearance between the two cranes (booms and ropes as lines) ------------------------------------------
    def clearance(self, vals) -> dict:
        """The least distance (m) between crane 1's boom / rope and crane 2's boom / rope (segments)."""
        segs = {}
        for k, cr in ((self.main.key, self.main), (self.tail.key, self.tail)):
            foot, head = cr.boom(vals[k])
            segs[k] = {"boom": (foot, head), "rope": (head, cr.hook(vals[k]))}
        best = (math.inf, "", "")
        for n1, s1 in segs[self.main.key].items():
            for n2, s2 in segs[self.tail.key].items():
                d = seg_dist(*s1, *s2)
                if d < best[0]:
                    best = (d, n1, n2)
        return {"m": best[0], "between": f"crane 1's {best[1]} and crane 2's {best[2]}"}


def seg_dist(p1, q1, p2, q2) -> float:
    """Least distance between segments p1q1 and p2q2 (sampled + refined; exact enough for a clearance in m)."""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1 @ d1, d2 @ d2, d2 @ r
    c, b = d1 @ r, d1 @ d2
    den = a * e - b * b
    s = np.clip((b * f - c * e) / den, 0.0, 1.0) if den > 1e-12 else 0.0
    t = (b * s + f) / e if e > 1e-12 else 0.0
    if t < 0.0:
        t, s = 0.0, np.clip(-c / a, 0.0, 1.0)
    elif t > 1.0:
        t, s = 1.0, np.clip((b - c) / a, 0.0, 1.0)
    return float(np.linalg.norm(p1 + d1 * s - (p2 + d2 * t)))


# =====================================================================================================================
# 4 · events and the worst moment per crane
# =====================================================================================================================

def find_events(lift: Lift, moments) -> list:
    """Events the app finds from the played slider (not typed): off the saddles (both hooks carry the whole load),
    the hand-over (the tailing crane's share falls below 1 % of the load) and the tail rope slack."""
    ev = [LC.Event(10.0, "Off the saddles", {"text": "The load hangs on both hooks."})]
    W = lift.col.mass
    for m0, m1 in zip(moments, moments[1:]):
        t0, t1 = m0["share"][lift.tail.key], m1["share"][lift.tail.key]
        if t0 >= 0.01 * W > t1:
            at = m0["p"] + (m1["p"] - m0["p"]) * (t0 - 0.01 * W) / max(1e-9, t0 - t1)
            ev.append(LC.Event(round(at, 2), "Handed over to crane 1", {"text": "Crane 2 carries less than 1 %."}))
            break
    ev.append(LC.Event(100.0, "Set down", {}))
    return ev


def worst_per_crane(lift: Lift, ps=None) -> dict:
    """Each crane's worst moment per check over the master slider (0348's ``search``, the keys = the bars' ends)."""
    keys = sorted({0.0, 100.0} | {r.start for r in lift.seq.rows} | {r.end for r in lift.seq.rows})
    out = {}
    for k in (lift.main.key, lift.tail.key):
        cache: dict = {}

        def at(t, k=k):
            t = round(float(t), 6)
            if t not in cache:
                cache[t] = lift.moment(t)
            return cache[t]["rows"][k]
        out[k] = LP.search(at, 0.0, 100.0, keys=keys, inner=2, rounds=10)
    return out


if __name__ == "__main__":
    lift = Lift()
    t0 = time.time()
    lift.build()
    print("build", round(time.time() - t0, 2), "s;", {k: list(v) for k, v in lift.machines.items()})
    ps = np.linspace(0, 100, 41)
    t0 = time.time()
    ms = lift.play(ps)
    print("play", len(ms), "moments in", round(time.time() - t0, 2), "s")
    for m in ms[::2]:
        c1 = {r.id: r for r in m["rows"]["Crane 1"]}["C1"]
        c2 = {r.id: r for r in m["rows"]["Crane 2"]}["C1"]
        print(f"{m['p']:5.1f}%  tilt {m['tilt']:6.1f}°  share {m['share']['Crane 1'] / 1000:6.2f} / "
              f"{m['share']['Crane 2'] / 1000:6.2f} t  ropes {m['angle']['Crane 1']:4.2f}° / {m['angle']['Crane 2']:4.2f}°"
              f"  use {c1.use or 0:5.1%} / {c2.use or 0:5.1%}  clear {m['clear']['m']:5.1f} m"
              f"  planar {m['planar']['share']['Crane 2'] / 1000:6.2f} t")
    print(find_events(lift, ms))
