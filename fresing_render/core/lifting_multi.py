"""Multi-crane lifts (task 0609, Lifting lane M1; study 0573, the owner's picks 10 Dec 2026) – plain Python + NumPy,
no Blender.

One load on two or three hooks, one **master slider** 0 … 100 % over each crane's lead motions (a
``lead_motions.Sequence`` with (crane, lead motion) bars and (crane, joint) answers), and at every slider position:
each hook's **share** of the load, each crane's own checks with that share (``lifting_path.Checks.at``), three rows a
single-crane lift does not have – the **tandem limit**, the **rope off plumb** and the **distance between the
cranes** –, the **events** ("Off the saddles", "Handed over to Crane 1", "Set down") and each crane's worst moment.

Two directions (pick 2 "load-first", pick 4 "played-live"):

* **The load drives the hooks – the plan** (``propose``): the planner sets a few poses of the *load*; every hook is put
  over its lift points with its legs tight, at keys placed until every rope stays within 1° of plumb (pick 3 – there
  is no key count), and written as each crane's lead motions (one per phase) plus the ``Sequence``.
* **The hooks drive the load – the check** (``Lift.moment``): the slider gives the cranes' joint values, these give
  the hook points, and the load hangs where the ropes put it (``planar_hang`` live, ``lifting_hang.solve`` with the
  hooks as fixed tops at Check). The shares and every row come from this played hang, never from the plan; the plan's
  share is given beside it (``Moment.plan_share``) for a dashed mark.

What the app calculates and what it leaves alone (study 0180's rule, kept): it **computes** each crane's share from
statics and compares it with limits the planner **entered** – the tandem limit per crane and who entered it, the
rope's angle, the distance between the cranes. It never has a default for these (nothing entered = an amber row that
says so) and never calls a lift safe. Four or more hooks are refused in words (``refused_words``): statics cannot say.

Before lift-off and after set-down the load rests on its **supports** (saddles, the ground): points that only push.
They give way over ``Load.give`` metres (the rope stretch and boom deflection statics does not know – 5 cm unless
entered), so the shares ramp up from 0 and "Off the saddles" is where the supports' reaction reaches 0; the shares at
that moment and after it are plain statics.

Units: world in m (z up), kg, N; a crane's joint values in its file's degrees / mm (as ``lifting_reach``); the slider
in %. Hooks are taken as the points the cranes' joints put them at (the hook block hanging plumb under the boom head):
a rope pulled off plumb is *reported* (the row), the hook is not moved sideways for it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import lead_motions as LM
from . import lifting
from . import lifting_hang as LH
from . import lifting_multi_sea as MS
from . import lifting_path as LP
from . import lifting_reach as LR
from . import units_text as ut

G = lifting.G

CARRIES = 0.01           # a crane "carries" from this share of the load up (the hand-over: below it)
RESTS = 1.0e-4           # the load "rests on its supports" while they carry more than this share of it
GIVE = 0.05              # m: how far the hooks rise between the ropes going tight and the load coming free
REACH = 1.0              # m: a support acts on its point only while the point is this close to it in plan
STEADY = 0.5             # m: supports on one line are taken this wide either side of it (the load stands steady)
BAND_MOVE = 0.10         # m of hook place …
BAND_KG = 300.0          # … that moves a share by more than this: the hand-over band (pick 7)
PLUMB_TOL = 1.0          # degrees: the proposal's keys keep every rope within this of plumb (pick 3)
PLACE_TOL = 0.10         # m: … and every hook this near where the plan has it (a path round something is kept)
AS_PLANNED = 15.0        # degrees the hanging load may be turned from the plan's pose before a sentence says so
PLAN_TIPS = ("The load's CoG lies outside its lift points as planned: one rope would have to push – the load tips "
             "off that hook.")
HOOK_BLOCK_M = 1.0       # m of the rope above the hook that is called "hook block" in the distance row
SLACK_MARGIN = 0.25      # m: a crane that has let go keeps its rope at least this slack until the end
LOWER_STEP = 0.25        # m: the steps a released hook's lowering is found in
HANG_TOL = 1.0e-8        # the 3-D hang stops when less than this share of the weight is left unbalanced
SETTLED = 1.0e-3         # … and counts as worked out below this (a rope exactly as long as the way to its hook – a
#                          load still on its supports with the ropes just tight – is a kink the search creeps round)

TANDEM, PLUMB, APART, LETGO = "TANDEM", "PLUMB", "APART", "LETGO"
TITLES = dict(LP.TITLES, **{TANDEM: "Tandem limit", PLUMB: "Rope off plumb", APART: "Between the cranes",
                            LETGO: "After the hand-over", **MS.TITLES})
ORDER = ("C1", TANDEM, PLUMB, APART, LETGO, MS.BETWEEN, MS.SEA) + tuple(c for c in LP.ORDER if c != "C1")

# the sentences other tasks put on screen and on paper (0611, 0612) -----------------------------------------------
SHEET_STATICS = "Shares from statics with ropes as the plan places them"
SHEET_DIRECTED = "A multi-crane lift is a planned, directed lift: name the person who directs it."
SHEET_DIRECTOR_LINE = "Lift directed by: ____"
NO_TANDEM_LIMIT = ("no tandem limit entered: enter the share of its chart this crane may use in a multi-crane lift")
NO_PLUMB_LIMIT = "no limit entered for the rope's angle"
NO_APART_LIMIT = "no distance entered that the cranes must keep"


class LiftError(ValueError):
    """A multi-crane lift that cannot be worked out, said in plain words (the app shows the message as it is)."""


def refused_words(n: int) -> str:
    """Pick 8: why 4 or more hooks get no share."""
    return (f"With {int(n)} hooks the shares depend on how stiff the ropes and the load are – statics cannot say. "
            "Use a spreader or equaliser, or ask the engineer.")


def _t(kg: float) -> str:
    return LP._t(kg)


def _pct(u: float) -> str:
    return f"{u * 100:.0f} %"


def _deg(a: float) -> str:
    return ut.deg(a, 1)


def lifting_words(n: int) -> str:
    return "1 spreader" if n == 1 else f"{n} spreaders"


# =====================================================================================================================
# 1 · the statics of the share with plumb ropes – what the app may calculate by hand
# =====================================================================================================================

def plumb_shares(weight: float, cog, points, tol: float = 1e-6):
    """The vertical force on each hook when every hoist rope hangs plumb. ``points`` / ``cog``: world (x, y[, z]) –
    only the place in plan counts. Returns (shares in the units of ``weight``, words):

    * 1 hook: all of it (the CoG must come under it, else the load turns until it does – said in words);
    * 2 hooks: the lever rule along the line between them; a CoG beside that line makes the load turn about it until
      the CoG hangs under it – the shares are those of the CoG's foot on the line;
    * 3 hooks not on one line: three equations, three forces;
    * 4 or more: **no share** (None) and ``refused_words`` – statics cannot say.
    A negative share means that rope would have to push: the load tips off it (said in words)."""
    P = np.asarray(points, float).reshape(len(points), -1)[:, :2] if len(points) else np.zeros((0, 2))
    g = np.asarray(cog, float)[:2]
    n = len(P)
    if n == 0:
        return None, "No hook holds the load."
    if n == 1:
        off = float(np.linalg.norm(g - P[0]))
        return [float(weight)], ("" if off < tol else f"The load turns until its CoG hangs under the hook "
                                                      f"({ut.m(off, 2)} in plan from it now).")
    if n == 2:
        d = P[1] - P[0]
        L2 = float(d @ d)
        if L2 < tol * tol:
            return None, "Both hooks over one point: the share cannot be worked out."
        s = float((g - P[0]) @ d) / L2                     # the CoG's foot on the line: 0 at hook 1, 1 at hook 2
        words = []
        side = abs(float(d[0] * (g - P[0])[1] - d[1] * (g - P[0])[0])) / math.sqrt(L2)
        if side > tol:
            words.append(f"The load turns about the line between its lift points until its CoG hangs under it "
                         f"(now {ut.m(side, 2)} beside it).")
        if s < -tol or s > 1 + tol:
            words.append("The CoG lies outside the two lift points: one rope would have to push – the load tips.")
        return [float(weight) * (1.0 - s), float(weight) * s], " ".join(words)
    if n == 3:
        A = np.vstack([np.ones(3), P[:, 0], P[:, 1]])
        scale = max(1.0, float(np.max(np.abs(P - P.mean(axis=0)))))
        if abs(float(np.linalg.det(A))) < tol * scale * scale:
            return None, ("Three hooks on one line: the shares depend on how stiff the ropes and the load are – "
                          "statics cannot say.")
        f = np.linalg.solve(A, np.array([weight, weight * g[0], weight * g[1]]))
        words = "" if (f >= -tol * abs(weight)).all() else ("The CoG lies outside the three lift points: one rope "
                                                           "would have to push – the load tips.")
        return [float(x) for x in f], words
    return None, refused_words(n)


def upend_shares(weight: float, a: float, b: float, e: float, c: float, theta_deg: float):
    """The hand form of an upending (the tests' reference): a long load turned up by ``theta`` (0 lying, 90 standing)
    on a main hook at its top lug (``a`` m along the axis above the CoG, on the axis) and a tailing hook at its bottom
    lug (``b`` m below the CoG along the axis, ``e`` m off the axis to the side that faces up when lying); the CoG
    ``c`` m off the axis to that same side. Both ropes plumb. Returns (main, tail) in the units of ``weight``.

    Places along the ground (the CoG's axis point at 0): x_A = a cos θ, x_G = −c sin θ, x_B = −b cos θ − e sin θ;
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


@dataclass
class Planar:
    """``planar_hang``'s answer. Tensions and reactions in the units of ``weight``; angles in degrees from plumb."""

    theta: float               # the load's turn in the plane, degrees
    t: tuple                   # its shift (along, up), m
    ta: float                  # rope a's tension
    tb: float
    angle_a: float
    angle_b: float
    taut_a: bool = True
    taut_b: bool = True
    reactions: tuple = ()      # per support, pushing up

    @property
    def share_a(self) -> float:
        """Rope a's vertical part – its hook's share."""
        return self.ta * math.cos(math.radians(self.angle_a))

    @property
    def share_b(self) -> float:
        return self.tb * math.cos(math.radians(self.angle_b))

    @property
    def resting(self) -> float:
        return float(sum(self.reactions))


def _circles(c1x, c1z, r1, c2x, c2z, r2):
    """The two points where two circles in a plane meet ([] when they do not)."""
    dx, dz = c2x - c1x, c2z - c1z
    D = math.hypot(dx, dz)
    if D < 1e-12 or D > r1 + r2 or D < abs(r1 - r2):
        return []
    a = (r1 * r1 - r2 * r2 + D * D) / (2 * D)
    h = math.sqrt(max(0.0, r1 * r1 - a * a))
    mx, mz = c1x + a * dx / D, c1z + a * dz / D
    nx, nz = -dz / D, dx / D
    return [(mx + h * nx, mz + h * nz), (mx - h * nx, mz - h * nz)]


def planar_hang(weight, cog, pa, la, ha, pb, lb, hb, guess_deg: float, span: float = 25.0, n: int = 241,
                supports=(), x_ref: float | None = None) -> Planar:
    """A load on two ropes in one vertical plane (along, up): body points ``cog``, ``pa``, ``pb`` as (along, off) in
    the load, ropes of length ``la`` / ``lb`` from hook points ``ha`` / ``hb``. The load comes to rest where its CoG is
    lowest with both ropes at most their length (a rope may go slack) – the live share while the slider is dragged
    (plain numbers: about 2 ms on a 4-core web session, where the 3-D hang takes about 25).

    ``supports``: [((along, off) of a body point, height of the support's free surface, stiffness per unit of the
    weight in 1/m)] – points the load may rest on; they only push up and do not hold it sideways. With the ropes slack
    the load lies where the supports hold it, its CoG at ``x_ref`` along the plane when given.

    For every tilt the CoG's lowest place is the lowest point of the meeting of two discs (each rope's reach), or with
    supports the height they hold the load at when that is higher; the tilt is scanned ±``span``° round ``guess_deg``
    and refined (golden section)."""
    gx, gz = float(cog[0]), float(cog[1])
    ax, az = float(pa[0]), float(pa[1])
    bx, bz = float(pb[0]), float(pb[1])
    hax, haz = float(ha[0]), float(ha[1])
    hbx, hbz = float(hb[0]), float(hb[1])
    la, lb = float(la), float(lb)
    sup = [(float(q[0]), float(q[1]), float(h), float(k)) for q, h, k in supports]
    eps = 1e-9

    def place(th):
        r = math.radians(th)
        c, s = math.cos(r), math.sin(r)
        cax, caz = hax - (c * ax - s * az), haz - (s * ax + c * az)   # where the shift may lie: within la of ca …
        cbx, cbz = hbx - (c * bx - s * bz), hbz - (s * bx + c * bz)   # … and within lb of cb
        rgx, rgz = c * gx - s * gz, s * gx + c * gz
        both = _circles(cax, caz, la, cbx, cbz, lb)
        low = None
        for tx, tz in [(cax, caz - la), (cbx, cbz - lb)] + both:
            if math.hypot(tx - cax, tz - caz) <= la + eps and math.hypot(tx - cbx, tz - cbz) <= lb + eps:
                if low is None or tz < low[1]:
                    low = (tx, tz)
        if low is None:
            return math.inf, None
        t = low
        if sup:
            # the height the supports alone hold the load at: the sum of their pushes equals the weight
            br = sorted(((h - (s * qx + c * qz), k) for qx, qz, h, k in sup), reverse=True)
            sk = skb = 0.0
            star = -math.inf
            for i, (b, k) in enumerate(br):
                sk += k
                skb += k * b
                z = (skb - 1.0) / sk
                if i + 1 == len(br) or z >= br[i + 1][0]:
                    star = z
                    break
            if star > low[1]:                             # the ropes would let it lower than its supports hold it
                high = None
                for tx, tz in [(cax, caz + la), (cbx, cbz + lb)] + both:
                    if math.hypot(tx - cax, tz - caz) <= la + eps and math.hypot(tx - cbx, tz - cbz) <= lb + eps:
                        if high is None or tz > high[1]:
                            high = (tx, tz)
                tz = min(star, high[1])
                wa = math.sqrt(max(0.0, la * la - (tz - caz) ** 2))
                wb = math.sqrt(max(0.0, lb * lb - (tz - cbz) ** 2))
                lo, hi = max(cax - wa, cbx - wb), min(cax + wa, cbx + wb)
                if lo > hi:
                    lo = hi = 0.5 * (lo + hi)
                want = 0.5 * (lo + hi) if x_ref is None else float(x_ref) - rgx
                t = (min(max(want, lo), hi), tz)
        e = rgz + t[1]
        for qx, qz, h, k in sup:
            d = h - (s * qx + c * qz) - t[1]
            if d > 0:
                e += 0.5 * k * d * d
        return e, t

    best_e, best_th = math.inf, float(guess_deg)
    step = 2.0 * span / (n - 1)
    for i in range(n):
        th = guess_deg - span + step * i
        e = place(th)[0]
        if e < best_e:
            best_e, best_th = e, th
    if not math.isfinite(best_e):
        raise LiftError("The ropes do not reach the load: the hooks stand too far from its lift points.")
    lo, hi = best_th - step, best_th + step
    g = (math.sqrt(5.0) - 1.0) / 2.0
    for _ in range(40):
        m1, m2 = hi - g * (hi - lo), lo + g * (hi - lo)
        if place(m1)[0] < place(m2)[0]:
            hi = m2
        else:
            lo = m1
    th = 0.5 * (lo + hi)
    _e, t = place(th)
    if t is None:
        th = best_th
        _e, t = place(th)
    r = math.radians(th)
    c, s = math.cos(r), math.sin(r)
    A = (c * ax - s * az + t[0], s * ax + c * az + t[1])
    B = (c * bx - s * bz + t[0], s * bx + c * bz + t[1])
    Gw = (c * gx - s * gz + t[0], s * gx + c * gz + t[1])
    da, db = math.hypot(hax - A[0], haz - A[1]), math.hypot(hbx - B[0], hbz - B[1])
    taut_a = da >= la - 1e-4 * max(1.0, la)
    taut_b = db >= lb - 1e-4 * max(1.0, lb)
    ua = ((hax - A[0]) / da, (haz - A[1]) / da) if da > 1e-12 else (0.0, 1.0)
    ub = ((hbx - B[0]) / db, (hbz - B[1]) / db) if db > 1e-12 else (0.0, 1.0)
    react, rz, rm = [], 0.0, 0.0
    for qx, qz, h, k in sup:
        sx, sz = c * qx - s * qz + t[0], s * qx + c * qz + t[1]
        f = k * max(0.0, h - sz) * weight
        react.append(f)
        rz += f
        rm += f * (sx - Gw[0])
    cols = []
    for taut, P, u in ((taut_a, A, ua), (taut_b, B, ub)):
        if taut:
            cols.append([u[0], u[1], (P[0] - Gw[0]) * u[1] - (P[1] - Gw[1]) * u[0]])
    T = [0.0, 0.0]
    if cols:
        # the forces and the moment about the CoG (plumb ropes are parallel: the moment decides between them)
        got = np.linalg.lstsq(np.array(cols, float).T, np.array([0.0, weight - rz, -rm]), rcond=None)[0]
        k = 0
        for i, taut in enumerate((taut_a, taut_b)):
            if taut:
                T[i] = max(0.0, float(got[k]))
                k += 1
    ang = lambda u: math.degrees(math.atan2(abs(u[0]), u[1]))   # noqa: E731
    return Planar(th, (float(t[0]), float(t[1])), T[0], T[1], ang(ua), ang(ub), bool(taut_a), bool(taut_b),
                  tuple(react))


def seg_dist(p1, q1, p2, q2) -> float:
    """The least distance between the segments p1 q1 and p2 q2 (m)."""
    p1, q1, p2, q2 = (np.asarray(v, float) for v in (p1, q1, p2, q2))
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = float(d1 @ d1), float(d2 @ d2), float(d2 @ r)
    if a <= 1e-18 and e <= 1e-18:
        return float(np.linalg.norm(r))
    if a <= 1e-18:
        s, t = 0.0, min(max(f / e, 0.0), 1.0)
    else:
        c = float(d1 @ r)
        if e <= 1e-18:
            t, s = 0.0, min(max(-c / a, 0.0), 1.0)
        else:
            b = float(d1 @ d2)
            den = a * e - b * b
            s = min(max((b * f - c * e) / den, 0.0), 1.0) if den > 1e-18 else 0.0
            t = (b * s + f) / e
            if t < 0.0:
                t, s = 0.0, min(max(-c / a, 0.0), 1.0)
            elif t > 1.0:
                t, s = 1.0, min(max((b - c) / a, 0.0), 1.0)
    return float(np.linalg.norm(p1 + d1 * s - (p2 + d2 * t)))


# =====================================================================================================================
# 2 · the things of a lift: cranes, the load, what holds what, the load's poses
# =====================================================================================================================

def placed(place, heading: float = 0.0, up=(0.0, 0.0, 1.0)) -> np.ndarray:
    """4 x 4 from a crane's file frame (in m, its up axis ``up``) to the world: standing at ``place`` = (x, y[, z])
    with its +x turned ``heading`` degrees about the world's up."""
    h = math.radians(heading)
    Rz = np.array([[math.cos(h), -math.sin(h), 0.0], [math.sin(h), math.cos(h), 0.0], [0.0, 0.0, 1.0]])
    A = np.eye(3)
    if abs(float(np.asarray(up, float)[1])) > 0.5:          # a file with Y up: its y becomes the world's z
        A = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])
    M = np.eye(4)
    M[:3, :3] = Rz @ A
    p = list(place) + [0.0] * (3 - len(place))
    M[:3, 3] = p[:3]
    return M


class Crane:
    """A crane of a multi-crane lift: its file's ``data`` and ``charts`` (as ``lifting_path.Checks`` takes them), where
    it stands (``world``: 4 x 4 from its file frame in m to the world; or ``place`` + ``heading``), the lift plan's
    numbers for it (``plan``: a ``lifting_path.Plan`` – hook block, counterweight, spread, the ground, the line pull;
    its ``load_kg`` is set to the crane's share at every moment) and the **tandem limit** the planner entered for it:
    ``limit`` = the share of its chart it may use in this lift (0.75 = 75 %; None = none entered) and ``limit_by`` =
    who entered it. ``drop`` (task 0813): how far under the hook point its legs start, m – the link that hangs in the
    hook, or the eye round its bowl. ``hook`` is that point everywhere here: the ropes hang plumb, so it hangs straight
    under the hook."""

    def __init__(self, key: str, data: dict, charts=(), world=None, place=(0.0, 0.0), heading: float = 0.0,
                 plan: LP.Plan | None = None, start: dict | None = None, limit: float | None = None,
                 limit_by: str = "", drop: float = 0.0):
        self.key = str(key)
        self.drop = max(0.0, float(drop))
        self.data = data
        self.charts = list(charts or ())
        self.rig = LR.rig_for(data, plan.hold if plan is not None else None)
        self.world = np.asarray(world, float) if world is not None else placed(place, heading, self.rig.up)
        self.R = self.world[:3, :3]
        self.t = self.world[:3, 3]
        if plan is None:
            have = LR.setup_values(self.charts)
            hb = (data.get("mass") or {}).get("hook_block") or 0.0
            unit = lifting.MASS_UNITS.get((data.get("units") or {}).get("mass", "t"), 1000.0) \
                if isinstance(data.get("units"), dict) else 1000.0
            plan = LP.Plan(hook_block_kg=float(hb) * unit,
                           counterweight_kg=(have.get("counterweight") or [None])[-1],
                           spread=(have.get("outriggers") or [None])[-1])
        self.plan = plan
        self.checks = LP.Checks(data, self.charts, plan)
        poses = {p["name"]: dict(p["values"]) for p in (data.get("rig") or {}).get("poses") or ()}
        self.start = dict(start) if start is not None else dict(poses.get("Working") or
                                                               (next(iter(poses.values())) if poses else {}))
        self.limit = None if limit is None else float(limit)
        self.limit_by = str(limit_by or "")

    @property
    def entered(self):
        """The tandem limit entered for this crane, or None (nothing entered; 0 or less counts as nothing)."""
        try:
            v = None if self.limit is None else float(self.limit)
        except (TypeError, ValueError):
            v = None
        return v if v is not None and math.isfinite(v) and v > 0 else None

    @classmethod
    def from_item(cls, key: str, path: str, **kw) -> "Crane":
        """A crane read from a library item's folder (``lifting_library.read_item``)."""
        from . import lifting_library as LL
        it = LL.read_item(path)
        return cls(key, it.data, LL.charts_of(it), **kw)

    # file frame (mm) <-> world (m)
    def to_model(self, p) -> np.ndarray:
        return (self.R.T @ (np.asarray(p, float) - self.t)) * 1000.0

    def to_world(self, q) -> np.ndarray:
        return self.R @ (np.asarray(q, float) / 1000.0) + self.t

    def setup(self, values: dict) -> dict:
        return self.checks.setup(values)

    def hook(self, values: dict) -> np.ndarray:
        """Where the legs start (world, m) for these joint values: the hook point, less ``drop``."""
        return self.to_world(self.rig.hook(values)) - np.array([0.0, 0.0, self.drop])

    def segments(self, values: dict) -> list:
        """[(name, from, to)] in the world (m): the boom (and a jib), the rope, the hook block – centre lines, for
        the distance between the cranes."""
        rig = self.rig
        foot = self.to_world(rig.point(rig.role["luff"], values))
        head = self.to_world(rig.point(rig.role["hoist"], values))
        hook = self.hook(values)
        out = []
        if "second" in rig.role:
            knee = self.to_world(rig.point(rig.role["second"], values))
            out += [("boom", foot, knee), ("jib", knee, head)]
        else:
            out.append(("boom", foot, head))
        rope = head - hook
        L = float(np.linalg.norm(rope))
        block = HOOK_BLOCK_M + self.drop
        if L > block + 1e-6:
            mid = hook + rope * (block / L)
            out += [("rope", head, mid), ("hook block", mid, hook)]
        else:
            out.append(("hook block", head, hook))
        return out

    def hook_to(self, target, current: dict, load_kg: float = 0.0) -> dict:
        """Joint values that put ``hook`` on ``target`` (world, m) – ``lifting_reach.hook_to`` from ``current``.
        Raises ``LiftError`` with the reason when the crane cannot reach."""
        # Hook-to compares boom positions by chart use. It takes the load
        # and rigging together, with the block separate for charts that include it.
        point = self.to_model(np.asarray(target, float) + [0.0, 0.0, self.drop])
        a = LR.hook_to(self.rig, point, current, self.charts, self.setup(current),
                       load_kg=max(0.0, load_kg) + self.plan.rigging_kg, hook_block_kg=self.plan.hook_block_kg)
        if not a.ok:
            x, y, z = (float(v) for v in target)
            raise LiftError(f"{self.key} cannot put its hook at ({x:.1f}, {y:.1f}, {z:.1f}) m: "
                            f"{a.reason or 'out of reach'}".rstrip(".") + ".")
        out = dict(current)
        out.update(a.values)
        return out

    def rows(self, values: dict, share_kg: float) -> list:
        """The crane's own checks at one moment with its share as the load (0348's ``Checks.at``)."""
        self.plan.load_kg = max(0.0, float(share_kg))
        return self.checks.at(values)

    def readout(self, values: dict, share_kg: float):
        p = self.plan
        return LR.readout(self.rig, values, self.charts, self.setup(values), load_kg=max(0.0, float(share_kg)),
                          contingency=p.contingency, hook_block_kg=p.hook_block_kg, rigging_kg=p.rigging_kg,
                          limits=p.limits)


@dataclass
class Support:
    """A point of the load that rests on something (a saddle, the ground). ``point``: on the load, world at rest (m).
    ``at``: "start" = it rests there as the load stands before the lift; "end" = where the plan's last pose puts it
    (the set-down place); or a 4 x 4 pose of the load in which the point rests."""
    point: tuple
    name: str = ""
    at: object = "start"


@dataclass
class Load:
    """The load as it stands before the lift: mass (kg), CoG (world, m), what it rests on. ``stands_on`` is the word
    in the found events ("Off the saddles"); ``give`` see the module's docstring."""
    name: str
    mass: float
    cog: tuple
    supports: list = field(default_factory=list)
    stands_on: str = "ground"
    give: float = GIVE


@dataclass
class Hold:
    """A leg from a crane's hook to a lift point: ``point`` on body ``body`` (0 = the load, 1 … = ``Lift.spreaders``),
    world at rest (m); ``length`` hook → point with every shackle in it (m)."""
    crane: str
    point: tuple
    length: float
    name: str = ""
    body: int = 0


@dataclass
class Link:
    """A leg between two bodies (below a spreader beam): ``top`` / ``bottom`` = (body, point at rest)."""
    top: tuple
    bottom: tuple
    length: float
    name: str = ""


@dataclass
class Pose:
    """A pose of the load the planner set – the end of one phase of the lift ("Lift off", "Upend", "Set down").

    ``matrix``: 4 x 4, the load at rest -> this pose (world, m); None = where it was (a phase in which only a crane
    lets go). ``span``: the phase's part of the slider (weights; they are scaled to 100 %). ``via``: only a point on
    the way to the next pose – no phase ends here. ``release``: the cranes that let go in this phase (their hooks are
    lowered until their ropes stay slack to the end). ``about``: the point of the load (at rest) that moves in a
    straight line while the load turns evenly from the pose before to this one (None: its CoG). ``path``: instead, a
    function u (0 … 1) -> 4 x 4 for the way from the pose before (a recipe's curve; ``plan_to_data`` writes it out as
    via poses). ``names``: {crane: its lead motion's name for this phase} where it differs from the phase's name."""
    name: str
    matrix: object = None
    span: float = 1.0
    via: bool = False
    release: tuple = ()
    about: tuple | None = None
    path: object = None
    names: dict = field(default_factory=dict)


def shift(dx: float = 0.0, dy: float = 0.0, dz: float = 0.0) -> np.ndarray:
    M = np.eye(4)
    M[:3, 3] = (dx, dy, dz)
    return M


def turn(axis, deg: float, about=(0.0, 0.0, 0.0)) -> np.ndarray:
    """4 x 4: a turn by ``deg`` about the line through ``about`` along ``axis`` (world)."""
    a = np.asarray(axis, float)
    R = LH._rot(a / np.linalg.norm(a) * math.radians(deg))
    M = np.eye(4)
    M[:3, :3] = R
    p = np.asarray(about, float)
    M[:3, 3] = p - R @ p
    return M


def _apply(M, p) -> np.ndarray:
    M = np.asarray(M, float)
    return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]


def _rotvec(R) -> np.ndarray:
    """The rotation vector of a rotation matrix (the turn back: ``LH._rot``)."""
    c = max(-1.0, min(1.0, (float(np.trace(R)) - 1.0) / 2.0))
    th = math.acos(c)
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if th < 1e-9:
        return 0.5 * w
    if math.pi - th < 1e-6:                                # a half turn: the axis from the diagonal
        A = (R + np.eye(3)) / 2.0
        k = int(np.argmax(np.diag(A)))
        v = A[:, k] / math.sqrt(max(A[k, k], 1e-18))
        return v * th
    return w / (2.0 * math.sin(th)) * th


def between(M0, M1, u: float, about) -> np.ndarray:
    """The pose a share ``u`` of the way from ``M0`` to ``M1``: the load turns evenly, its point ``about`` (at rest)
    moves in a straight line."""
    M0, M1 = np.asarray(M0, float), np.asarray(M1, float)
    R0 = M0[:3, :3]
    R = R0 @ LH._rot(_rotvec(R0.T @ M1[:3, :3]) * u)
    a = np.asarray(about, float)
    p = _apply(M0, a) * (1.0 - u) + _apply(M1, a) * u
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = p - R @ a
    return M


def apex(points, lengths) -> np.ndarray:
    """Where a hook hangs over its lift points with every leg tight – the highest place the legs allow. One leg:
    straight above its point. Two: the top of the circle both legs allow. Three or more: the upper point all legs
    reach (three: exactly; more: as near as they allow)."""
    P = [np.asarray(p, float) for p in points]
    L = [float(x) for x in lengths]
    if not P:
        raise LiftError("A crane holds no lift point.")
    up = np.array([0.0, 0.0, 1.0])
    if len(P) == 1:
        return P[0] + up * L[0]
    if len(P) == 2:
        d = P[1] - P[0]
        D = float(np.linalg.norm(d))
        if D < 1e-9:
            return P[0] + up * min(L)
        if D > L[0] + L[1] or D < abs(L[0] - L[1]):
            raise LiftError(f"Two legs of {ut.m(L[0], 2)} and {ut.m(L[1], 2)} cannot meet over lift points {ut.m(D, 2)} apart.")
        a = (L[0] ** 2 - L[1] ** 2 + D * D) / (2 * D)
        h = math.sqrt(max(0.0, L[0] ** 2 - a * a))
        e = d / D
        n = up - (up @ e) * e                              # up, square to the line between the points
        nn = float(np.linalg.norm(n))
        n = n / nn if nn > 1e-9 else np.array([1.0, 0.0, 0.0])
        return P[0] + a * e + h * n
    c = np.mean(P, axis=0)
    H = c + up * max(L)
    for _ in range(60):                                    # Gauss-Newton from high above: the upper answer
        r = np.array([float(np.linalg.norm(H - p)) - l for p, l in zip(P, L)])
        J = np.array([(H - p) / max(1e-12, float(np.linalg.norm(H - p))) for p in P])
        dH = np.linalg.lstsq(J, -r, rcond=None)[0]
        H = H + dH
        if float(np.max(np.abs(dH))) < 1e-12:
            break
    return H


# =====================================================================================================================
# 3 · a moment of the lift
# =====================================================================================================================

@dataclass
class Apart:
    """The least distance between two cranes' booms, ropes and hook blocks (centre lines) at one moment."""
    m: float = math.inf
    a: str = ""                # crane keys
    b: str = ""
    part_a: str = ""           # "boom", "jib", "rope", "hook block"
    part_b: str = ""

    @property
    def between(self) -> str:
        return f"{self.a}'s {self.part_a} and {self.b}'s {self.part_b}"


@dataclass
class Moment:
    """Everything at one slider position."""

    p: float
    values: dict               # {crane: {joint: value}} – the file's degrees / mm
    hooks: dict                # {crane: hook point, world m}
    share: dict                # {crane: kg} – played: from where the hooks really are
    angle: dict                # {crane: degrees its rope's pull is off plumb}
    plan_share: dict | None    # {crane: kg} by the plan (plumb ropes at the planned pose); None without a plan
    resting: float             # kg the supports carry
    rows: dict                 # {crane: [lifting_path.Row]} – its own checks + TANDEM, PLUMB, APART (+ LETGO)
    poses: list                # per body: 4 x 4, at rest -> now
    tilt: float                # degrees the load is tilted from how it stood (a turn about the upright line: none)
    apart: dict                # {crane: Apart to the nearest other crane}
    per_10cm: float            # kg a share moves when a hook is moved 10 cm (plumb statics at the played hooks)
    method: str                # "planar" | "3-D"
    notes: list = field(default_factory=list)
    problems: list = field(default_factory=list)
    hang: object = None        # the lifting_hang.Hang of a 3-D moment

    @property
    def status(self) -> str:
        return lifting.worst_status(r.status for rows in self.rows.values() for r in rows)

    def row(self, crane: str, cid: str):
        return next((r for r in self.rows.get(crane, ()) if r.id == cid), None)


@dataclass
class Band:
    """A range of the slider where a few centimetres of hook place move tonnes (pick 7)."""
    start: float
    end: float
    most_kg: float
    words: str = ""


@dataclass
class Checked:
    """``Lift.check``'s answer."""
    events: list
    bands: list
    worst: dict                # {crane: lifting_path.Found}
    rows: dict                 # {crane: [Row]} – each check's worst, in the table's order
    problems: list
    notes: list
    moments: int
    seconds: float


def ordered(rows) -> list:
    """Rows in the table's order (``ORDER``)."""
    rows = list(rows.values()) if isinstance(rows, dict) else list(rows)
    return sorted(rows, key=lambda r: (ORDER.index(r.id) if r.id in ORDER else len(ORDER), r.id))


class _PlanarForm:
    """A lift that is two ropes in one plane: two cranes, one body, each crane one leg or two mirrored legs, the
    load's plane upright as it stands. ``make`` gives None when the lift is not that."""

    @staticmethod
    def make(lift):
        cranes = [c.key for c in lift.cranes]
        if len(cranes) != 2 or lift.spreaders or lift.links:
            return None
        eff = []
        for k in cranes:
            hs = [h for h in lift.holds if h.crane == k]
            if len(hs) == 1 and hs[0].body == 0:
                eff.append((np.asarray(hs[0].point, float), float(hs[0].length), None))
            elif len(hs) == 2 and hs[0].body == 0 and hs[1].body == 0 and abs(hs[0].length - hs[1].length) < 1e-6:
                p1, p2 = np.asarray(hs[0].point, float), np.asarray(hs[1].point, float)
                w = float(np.linalg.norm(p2 - p1)) / 2.0
                if w >= hs[0].length:
                    return None
                eff.append(((p1 + p2) / 2.0, math.sqrt(hs[0].length ** 2 - w * w), p2 - p1))
            else:
                return None
        (A, la, sa), (B, lb, sb) = eff
        Gp = np.asarray(lift.load.cog, float)
        u = A - B
        if float(np.linalg.norm(u)) < 1e-6:
            return None
        u = u / np.linalg.norm(u)
        n = np.cross(A - Gp, B - Gp)
        if float(np.linalg.norm(n)) < 1e-6 * max(1.0, float(np.linalg.norm(A - B))):
            n = np.cross(u, np.array([0.0, 0.0, 1.0]))     # the CoG on the line: the upright plane through it
            if float(np.linalg.norm(n)) < 1e-6:
                return None
        n = n / np.linalg.norm(n)
        if abs(float(n[2])) > 0.01:                        # the load's plane must stand upright as it stands
            return None
        for sp in (sa, sb):                                # two legs of one crane: mirrored in that plane
            if sp is not None and float(np.linalg.norm(np.cross(sp, n))) > 1e-4 * max(1.0, float(np.linalg.norm(sp))):
                return None
        v = np.cross(n, u)
        if float(v[2]) < 0 or (abs(float(v[2])) < 1e-9 and float(u[2]) < 0):
            n, v = -n, -v
        f = _PlanarForm()
        f.a, f.b = cranes
        f.O, f.u, f.v, f.n = Gp, u, v, n
        f.q = lambda P: (float((np.asarray(P, float) - Gp) @ u), float((np.asarray(P, float) - Gp) @ v))  # noqa: E731
        f.qa, f.qb, f.la, f.lb = f.q(A), f.q(B), la, lb
        d0 = np.cross(np.array([0.0, 0.0, 1.0]), n)        # along the plane, level, as the load stands
        f.d0 = d0 / np.linalg.norm(d0)
        f.theta0 = math.degrees(math.atan2(float(u[2]), float(u @ f.d0)))
        f.side = n.copy()                                  # where the load's plane faced at the last hang
        return f

    def frame(self, ha, hb, ref=None):
        """(d, origin): the level direction of the upright plane through the two hooks, and hook b's place in plan.
        Which way d points decides which side of that plane the load's own side ``n`` faces – it is taken from the
        pose ``ref`` (the plan's) when given, else from the last hang: the load does not turn over between two looks.
        (Hooks that pass over each other in plan, as at the end of an upending, so keep one description.)"""
        up = np.array([0.0, 0.0, 1.0])
        side = self.side if ref is None else np.asarray(ref, float)[:3, :3] @ self.n
        side = np.array([side[0], side[1], 0.0])
        d = np.array([ha[0] - hb[0], ha[1] - hb[1], 0.0])
        L = float(np.linalg.norm(d))
        if L > 1e-6:
            d = d / L
        else:                                              # one hook straight over the other: the plane as it was
            d = np.cross(up, side)
            d = d / max(1e-12, float(np.linalg.norm(d)))
        if float(np.cross(d, up) @ side) < 0:
            d = -d
        self.side = np.cross(d, up)
        return d, np.array([hb[0], hb[1], 0.0])

    def pose(self, d, origin, theta, t) -> np.ndarray:
        r = math.radians(theta)
        c, s = math.cos(r), math.sin(r)
        up = np.array([0.0, 0.0, 1.0])
        W = np.column_stack([d, up, np.cross(d, up)])
        R = W @ np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]]) @ np.column_stack([self.u, self.v, self.n]).T
        M = np.eye(4)
        M[:3, :3] = R
        M[:3, 3] = origin + t[0] * d + t[1] * up - R @ self.O
        return M

    def theta_of(self, M, d) -> float:
        """The planar tilt of a pose (the load's own line u against the hooks' level direction)."""
        ui = np.asarray(M, float)[:3, :3] @ self.u
        return math.degrees(math.atan2(float(ui[2]), float(ui @ d)))


class Lift:
    """A multi-crane lift: the load, 1–3 cranes (4 or more are refused in words), what holds what, the limits the
    planner entered, and – once ``propose`` or ``set_motions`` has given them – each crane's lead motions and the
    master slider.

    ``holds``: every leg from a crane's hook to a lift point. ``spreaders``: further bodies (``lifting_hang.Body``:
    mass, CoG at rest, name) – body 1, 2 … – with ``links`` for the legs between bodies. ``plumb_limit`` (degrees) /
    ``plumb_by``: the rope-off-plumb limit and who entered it; ``apart_m`` / ``apart_by``: the distance the cranes must
    keep. None = not entered (an amber row that says so)."""

    def __init__(self, name: str, load: Load, cranes, holds, spreaders=(), links=(), plumb_limit: float | None = None,
                 plumb_by: str = "", apart_m: float | None = None, apart_by: str = "",
                 limits: lifting.Limits = lifting.DEFAULT_LIMITS):
        self.name = str(name)
        self.load = load
        self.cranes = list(cranes)
        self.holds = list(holds)
        self.spreaders = list(spreaders)
        self.links = list(links)
        self.plumb_limit = None if plumb_limit is None else float(plumb_limit)
        self.plumb_by = str(plumb_by or "")
        self.apart_m = None if apart_m is None else float(apart_m)
        self.apart_by = str(apart_by or "")
        self.limits = limits
        keys = [c.key for c in self.cranes]
        if len(set(keys)) != len(keys):
            raise LiftError("Two cranes of the lift have the same name: give each its own.")
        if not keys:
            raise LiftError("A lift needs a crane.")
        if len(keys) >= 4:
            raise LiftError(refused_words(len(keys)))
        self.by = {c.key: c for c in self.cranes}
        if not float(load.mass) > 0:
            raise LiftError("The load has no mass: enter its mass first.")
        for h in self.holds:
            if h.crane not in self.by:
                raise LiftError(f"A leg is held by “{h.crane}”, which is not a crane of this lift.")
            if not float(h.length) > 0:
                raise LiftError(f"{h.crane}'s leg {h.name or 'to its lift point'} has no length.")
        for k in keys:
            if not any(h.crane == k for h in self.holds):
                raise LiftError(f"{k} holds no lift point: hook it to the load, or take it out of the lift.")
        nb = 1 + len(self.spreaders)

        def body_of(b, what):
            if not (isinstance(b, (int, np.integer)) and 0 <= int(b) < nb):
                raise LiftError(f"{what} names body {b}: this lift has the load (0)"
                                + (f" and {lifting_words(nb - 1)} (1 … {nb - 1})." if nb > 1 else " only."))
            return int(b)
        for h in self.holds:
            body_of(h.body, f"{h.crane}'s leg {h.name or 'to its lift point'}")
        held = {int(h.body) for h in self.holds}
        for i, ln in enumerate(self.links):
            what = f"The leg {ln.name or i + 1} between two bodies"
            body_of(ln.top[0], what)
            held.add(body_of(ln.bottom[0], what))
            if not float(ln.length) > 0:
                raise LiftError(f"{what} has no length.")
        for b in range(nb):
            if b not in held and not (b == 0 and load.supports):
                name = load.name if b == 0 else (self.spreaders[b - 1].name or f"body {b}")
                raise LiftError(f"Nothing holds the {name}: hook a crane to it, or hang it under something.")
        for b in self.spreaders:
            if not float(b.mass) > 0:
                raise LiftError(f"The {b.name or 'spreader'} has no mass: enter its mass.")
        self.bodies = [LH.Body(float(load.mass), tuple(load.cog), load.name)] + \
                      [LH.Body(float(b.mass), tuple(b.cog), b.name) for b in self.spreaders]
        self.mass = sum(b.mass for b in self.bodies)
        self.machines: dict = {k: {} for k in keys}
        self.seq = LM.Sequence(self.name, [], [], 60.0)
        self.look = LM.machines_lib(self.machines)
        self.start_values = {c.key: dict(c.start) for c in self.cranes}
        self.plan: _Plan | None = None
        self.events: list = []
        self.names: dict = {}                  # {event id: the user's name for it} (pick 6: renamed)
        self.let_go: dict = {}                 # {crane: the slider % from which it should carry nothing}
        self._pf = _PlanarForm.make(self)
        self._sup = None
        self.sea: MS.Sea | None = None         # task 0858f: the ship moves in the sea (None: no number of it here)

    # ---- the master slider ------------------------------------------------------------------------------------
    def set_motions(self, machines: dict, seq, start_values: dict | None = None) -> None:
        """Play these lead motions: ``machines`` = {crane: {name: lead motion}} (joint values in the crane file's
        degrees / mm), ``seq`` = the master ``Sequence`` with (crane, name) bars, ``start_values`` = where each
        crane's joints stand before any bar moves them."""
        self.machines = {k: dict(v) for k, v in machines.items()}
        self.seq = seq
        self.look = LM.machines_lib(self.machines)
        if start_values is not None:
            self.start_values = {k: dict(v) for k, v in start_values.items()}
        self.events = list(getattr(seq, "events", None) or [])

    def set_plan(self, poses, lowered: dict | None = None) -> None:
        """The load's planned way from its ``poses`` without proposing (task 0610: a project reopened reads its lead
        motions back with ``set_motions`` and its saved poses here). ``lowered``: {crane: m} a released hook is lowered
        by, as the proposal found it (None: found again, ``_Plan._lower_for``)."""
        self.plan = _Plan(self, poses, lowered)
        self._sup = None

    def joint_values(self, p: float) -> dict:
        """{crane: {joint: value}} at slider position ``p`` (%): the Sequence's values on top of where each crane
        starts (a joint no lead motion moves stays there)."""
        out = {k: dict(v) for k, v in self.start_values.items()}
        for (mach, j), v in LM.values(self.seq, p, self.look).items():
            if mach in out:
                out[mach][j] = v
        return out

    def hooks(self, values: dict) -> dict:
        return {c.key: c.hook(values[c.key]) for c in self.cranes}

    # ---- supports ----------------------------------------------------------------------------------------------
    def _supports(self) -> list:
        """[(name, point of the load at rest, place of the point where it rests (world), stiffness per unit of the
        whole weight, the give)] – the load's supports as the hang takes them.

        Each point carries its share of the load as it rests there (statics) and gives way over ``Load.give``. Two
        things are done so that the load *stands* on these springs as it stands on the real saddles or ground: supports
        on one line (or a single one) are taken ``STEADY`` m wide across it, and the give is shortened where the load
        would tip over on springs that soft (a tall load on a small base)."""
        if self._sup is not None and self._sup[0] is self.plan:
            return self._sup[1]
        out = []
        groups: dict = {}
        for i, s in enumerate(self.load.supports):
            if isinstance(s.at, str):
                if s.at == "end":
                    if self.plan is None:
                        continue                           # no plan yet: the set-down place is not known
                    M = self.plan.pose(100.0)
                    key = "end"
                else:
                    M, key = np.eye(4), "start"
            else:
                M = np.asarray(s.at, float)
                key = M.round(9).tobytes()
            groups.setdefault(key, (M, []))[1].append((i, s))
        for M, items in groups.values():
            Minv = np.linalg.inv(M)
            names = [s.name or f"support {i + 1}" for i, s in items]
            P = np.array([_apply(M, s.point) for _i, s in items])
            g = _apply(M, self.load.cog)

            def shares(P):
                A = np.vstack([np.ones(len(P)), P[:, 0] - g[0], P[:, 1] - g[1]])
                f = np.maximum(np.linalg.pinv(A) @ np.array([1.0, 0.0, 0.0]), 0.02)
                return f / f.sum()

            def spread(P, f):                              # the springs' hold against tipping, per direction (m²)
                c = (f[:, None] * P[:, :2]).sum(axis=0)
                d = P[:, :2] - c
                return np.linalg.eigh((f[:, None, None] * d[:, :, None] * d[:, None, :]).sum(axis=0))
            f = shares(P)
            lam, vec = spread(P, f)
            if lam[0] < 1e-3 * max(lam[1], 1e-6) or lam[0] < 1e-4:    # on one line (or one point): give them width
                across = vec[:, 0] if lam[1] > 1e-9 else np.array([0.0, 1.0])
                wide, nn = [], []
                dirs = [across] if lam[1] > 1e-9 else [across, np.array([1.0, 0.0])]
                for p, n in zip(P, names):
                    for dv in dirs:
                        for sg in (1.0, -1.0):
                            wide.append(p + np.array([dv[0], dv[1], 0.0]) * sg * STEADY)
                            nn.append(n)
                P, names = np.array(wide), nn
                f = shares(P)
                lam, vec = spread(P, f)
            give = max(float(self.load.give), 1e-4)
            high = float(g[2] - (f * P[:, 2]).sum())       # the CoG above what it rests on
            if high > 0:
                give = min(give, float(lam[0]) / (2.0 * high))
            give = max(give, 1e-4)
            for n, p, fi in zip(names, P, f):
                out.append((n, _apply(Minv, p), p, float(fi) * float(self.load.mass) / self.mass / give, give))
        self._sup = (self.plan, out)
        return out

    def _near(self, pose0) -> list:
        """The supports whose point (with the load at ``pose0``) is close to them in plan: [(name, point, the height
        of the support's free surface, stiffness)]."""
        out = []
        for name, q, place, k, give in self._supports():
            now = _apply(pose0, q)
            if math.hypot(now[0] - place[0], now[1] - place[1]) <= REACH:
                out.append((name, q, float(place[2]) + give, k))
        return out

    # ---- the hang ----------------------------------------------------------------------------------------------
    def _legs(self, hooks: dict) -> list:
        legs = []
        for i, h in enumerate(self.holds):
            legs.append(LH.Leg(f"{h.crane} · {h.name or i + 1}", LH.fixed(hooks[h.crane]),
                               (h.body, np.asarray(h.point, float)), float(h.length)))
        for i, ln in enumerate(self.links):
            legs.append(LH.Leg(ln.name or f"link {i + 1}", (ln.top[0], np.asarray(ln.top[1], float)),
                               (ln.bottom[0], np.asarray(ln.bottom[1], float)), float(ln.length)))
        return legs

    def _fit(self, start, legs) -> list:
        """A start the search settles from in a few steps: no leg stretched. First the start is moved up until no leg
        is more than a few cm too long; then the bodies are moved and turned the least that makes every stretched leg
        exactly tight (ropes are a thousand times stiffer than the swing of the load: from a start with ropes
        stretched by centimetres the search zigzags); last a hair down, so the ropes start as tight as they will be."""
        start = [np.array(M, float) for M in start]
        cogs = [np.asarray(b.cog, float) for b in self.bodies]

        def end(e):
            return np.asarray(e[1], float) if e[0] == LH.FIXED else _apply(start[e[0]], e[1])

        def over():
            return [float(np.linalg.norm(end(lg.top) - end(lg.bottom))) - lg.length for lg in legs]
        for _ in range(60):
            most = max(over())
            if most <= 0.05:
                break
            for M in start:
                M[2, 3] += most - 0.02
        n = len(start)
        for _ in range(8):
            ov = over()
            rows, res = [], []
            for lg, o in zip(legs, ov):
                if o <= 1e-7:
                    continue
                P, Q = end(lg.top), end(lg.bottom)
                e = (P - Q) / max(1e-12, float(np.linalg.norm(P - Q)))
                row = np.zeros(6 * n)
                for (b, _p), X, sg in ((lg.top, P, 1.0), (lg.bottom, Q, -1.0)):
                    if b == LH.FIXED:
                        continue
                    c = _apply(start[b], cogs[b])
                    row[6 * b:6 * b + 3] += sg * e
                    row[6 * b + 3:6 * b + 6] += sg * np.cross(X - c, e)
                rows.append(row)
                res.append(-o)
            if not rows:
                break
            dx = np.linalg.lstsq(np.array(rows), np.array(res), rcond=None)[0]
            for b in range(n):
                c = _apply(start[b], cogs[b])
                R = LH._rot(dx[6 * b + 3:6 * b + 6])
                T = np.eye(4)
                T[:3, :3] = R
                T[:3, 3] = c - R @ c + dx[6 * b:6 * b + 3]
                start[b] = T @ start[b]
        for M in start:
            M[2, 3] -= 5.0e-5
        return start

    def hang(self, hooks: dict, start=None, supports=None) -> LH.Hang:
        """The 3-D hang: the bodies on the hooks as fixed tops (``lifting_hang.solve``). ``start``: one pose per body
        (rest -> start) – a tilted load needs one near where it hangs; None = level under its hooks. ``supports``: the
        ``_near`` list (None = those near the start)."""
        legs = self._legs(hooks)
        if start is not None:
            start = self._fit(start, legs)
        if supports is None:
            supports = self._near(start[0] if start is not None else np.eye(4))
        sup = [LH.Support(name, (0, q), h, k) for name, q, h, k in supports]
        origin = np.mean([hooks[c.key] for c in self.cranes], axis=0)
        h = LH.solve(self.bodies, legs, hook=origin, start=start, supports=sup, several_hooks=True, tol=HANG_TOL)
        if h.residual > SETTLED and start is not None:     # did not settle from there: from level under the hooks
            h2 = LH.solve(self.bodies, legs, hook=origin, supports=sup, several_hooks=True, tol=HANG_TOL)
            if h2.residual < h.residual:
                h = h2
        return h

    def planar(self, hooks: dict, guess: float | None = None, ref=None, supports: bool = True) -> tuple:
        """The fast hang for a lift that is two ropes in one plane: (``Planar``, the load's pose 4 x 4, the supports
        used). ``guess``: the tilt to look round (degrees in the plane); ``ref``: a pose near where the load is (the
        plan's) – it says which supports are near, where the load lies along them and round which tilt to look.
        With neither the tilt is looked for all the way round (the lowest hang there is); a tilt found at the edge of
        the range looked at is looked for again all round. ``supports`` False: nothing stands under the load."""
        f = self._pf
        if f is None:
            raise LiftError("This lift is not two ropes in one plane: use the 3-D hang.")
        ha, hb = hooks[f.a], hooks[f.b]
        d, origin = f.frame(ha, hb, ref)
        if guess is None and ref is not None:
            guess = f.theta_of(ref, d)
        two = lambda H: (float((np.asarray(H, float) - origin) @ d), float(H[2]))   # noqa: E731
        W = float(self.load.mass)
        cog = (0.0, 0.0)

        def run(near, x_ref=None):
            sup = [(f.q(q), h, k * self.mass / W) for _n, q, h, k in near]
            try:
                if guess is not None:
                    pl = planar_hang(W, cog, f.qa, f.la, two(ha), f.qb, f.lb, two(hb), guess, supports=sup,
                                     x_ref=x_ref)
                    if abs(pl.theta - guess) < 24.0:
                        return pl
                return planar_hang(W, cog, f.qa, f.la, two(ha), f.qb, f.lb, two(hb), 0.0, span=180.0, n=1441,
                                   supports=sup, x_ref=x_ref)
            except LiftError:
                raise LiftError(f"The ropes do not reach the load: {f.a}'s and {f.b}'s hooks stand too far from "
                                "its lift points.") from None
        near = []
        if self.load.supports and supports:
            if ref is None:
                pl = run([])
                ref = f.pose(d, origin, pl.theta, pl.t)
            near = self._near(ref)
        x_ref = float((_apply(ref, self.load.cog) - origin) @ d) if (near and ref is not None) else None
        pl = run(near, x_ref)
        return pl, f.pose(d, origin, pl.theta, pl.t), near

    # ---- one moment --------------------------------------------------------------------------------------------
    def moment(self, p: float, exact: bool = False, start=None) -> Moment:
        """Everything at slider position ``p`` (%). ``exact`` False: the live share – the planar hang when the lift is
        two ropes in one plane (else the 3-D hang, started from the plan's pose); True: the 3-D hang (Check, the
        hand-over). ``start``: poses to start the 3-D hang from (per body), e.g. the moment before."""
        p = float(p)
        vals = self.joint_values(p)
        hooks = self.hooks(vals)
        ref = self.plan.pose(p) if self.plan is not None else None
        notes, problems = [], []
        hang = None
        if self._pf is not None:
            pl, M, near = self.planar(hooks, ref=ref)
        if self._pf is not None and not exact:
            f = self._pf
            share = {f.a: pl.share_a / 1.0, f.b: pl.share_b / 1.0}
            angle = {f.a: pl.angle_a if pl.taut_a and pl.ta > 0 else 0.0,
                     f.b: pl.angle_b if pl.taut_b and pl.tb > 0 else 0.0}
            resting = pl.resting
            poses = [M]
            method = "planar"
        else:
            if start is None:
                if self._pf is not None:
                    start = [M]
                elif ref is not None:
                    # the plan's pose, moved as far as the hooks are from where the plan has them
                    off = np.mean([hooks[c.key] - self.plan.hook(c.key, p) for c in self.cranes
                                   if self.plan.holding(c.key, p)] or [np.zeros(3)], axis=0)
                    start = [shift(*off) @ ref for _b in self.bodies]
            near = None
            if self._pf is None and self.load.supports and start is None:
                free = self.hang(hooks, None, supports=[])
                start = [np.array(m) for m in free.poses]
            hang = self.hang(hooks, start, supports=near if self._pf is not None else None)
            share = {c.key: 0.0 for c in self.cranes}
            pull = {c.key: np.zeros(3) for c in self.cranes}
            for lg, h in zip(hang.legs, self.holds):
                if not lg.taut:
                    continue
                dv = lg.top - lg.bottom
                dv = dv / max(1e-12, float(np.linalg.norm(dv)))
                share[h.crane] += lg.force * float(dv[2]) / G
                pull[h.crane] += lg.force * dv
            angle = {k: (math.degrees(math.atan2(math.hypot(v[0], v[1]), v[2])) if v[2] > 0 else 0.0)
                     for k, v in pull.items()}
            resting = sum(s.force for s in hang.supports) / G
            poses = [np.array(m) for m in hang.poses]
            method = "3-D"
            notes += hang.notes
            problems += hang.problems
            if hang.residual > SETTLED:
                problems.append("The hang could not be worked out exactly at this moment: check the lift points and "
                                "the leg lengths.")
        R0 = poses[0][:3, :3]
        tilt = math.degrees(math.acos(max(-1.0, min(1.0, float(R0[2, 2])))))
        carrying = [c.key for c in self.cranes if share[c.key] >= CARRIES * self.mass]
        for c in self.cranes:
            if share[c.key] < -RESTS * self.mass:
                problems.append(f"{c.key}'s rope pulls its hook upwards with {_t(-share[c.key])}: the load has "
                                "tipped over that hook – a hook cannot hold a load down.")
        unknown = ""
        if len(carrying) == 3:
            got, words = plumb_shares(1.0, (0.0, 0.0), [hooks[k] for k in carrying])
            if got is None:
                unknown = words
                problems.append(words)
        if ref is not None and resting < CARRIES * self.mass:
            said = self.plan.words(p, self)
            if said and said not in problems:
                problems.append(said)
            cos = 0.5 * (float(np.trace(ref[:3, :3].T @ R0)) - 1.0)
            off = math.degrees(math.acos(max(-1.0, min(1.0, cos))))
            if off > AS_PLANNED:
                problems.append(f"The load does not hang as planned here: it is turned {ut.deg(off, 0)} from the plan's "
                                "pose – its CoG does not come under its lift points the way the plan has it.")
        apart = self.apart(vals)
        per = self._per_10cm(hooks, poses, carrying, resting)
        plan_share = self.plan.shares(p, self) if self.plan is not None else None
        rows = {}
        for c in self.cranes:
            k = c.key
            own = c.rows(vals[k], share[k])
            c1 = next((r for r in own if r.id == "C1"), None)
            own.append(self.tandem_row(c, c1, share[k], unknown if k in carrying else ""))
            own.append(self.plumb_row(c, angle[k], share[k]))
            own.append(self.apart_row(apart.get(k)))
            lg = self.letgo_row(c, p, share[k])
            if lg is not None:
                own.append(lg)
            rows[k] = ordered(own)
        return Moment(p, vals, hooks, share, angle, plan_share, resting, rows, poses, tilt, apart, per, method,
                      notes, problems, hang)

    def live(self, p: float) -> Moment:
        """The moment while the slider is dragged (pick 4): ``moment(p)`` with the fast hang."""
        return self.moment(p, exact=False)

    # ---- the three rows of a multi-crane lift (and the one after a hand-over) ---------------------------------------
    def tandem_row(self, crane: Crane, c1, share_kg: float, unknown: str = "") -> LP.Row:
        """Pick 5: the crane's use of its chart with its share against the tandem limit entered for it.
        ``unknown``: why the share cannot be said (three hooks on one line) – the row is then not checked."""
        row = LP.Row(TANDEM, TITLES[TANDEM], amber_at=1.0)
        k = crane.key
        if unknown:
            row.status = lifting.NOT_CHECKED
            row.words = f"Tandem limit: not checked – {unknown[0].lower()}{unknown[1:]}"
            return row
        if c1 is None or c1.use is None:
            row.status = lifting.NOT_CHECKED
            row.words = f"Tandem limit: not checked – {k}'s crane use is not checked."
            return row
        row.value = f"{_pct(c1.use)} of its chart"
        row.measure = c1.use
        head = f"{k} at {_pct(c1.use)} of its chart with its share of {_t(share_kg)}"
        limit = crane.entered
        if limit is None:
            row.status = lifting.AMBER
            row.limit = "no limit entered"
            row.words = f"{head} – {NO_TANDEM_LIMIT} – amber."
            return row
        who = f"entered by {crane.limit_by}" if crane.limit_by else "entered (not said by whom)"
        row.use = c1.use / limit
        row.limit = f"{_pct(limit)} of its chart, {who}"
        row.status = lifting.RED if row.use > 1.0 + 1e-9 else lifting.OK
        how = "above" if row.status == lifting.RED else "within"
        row.words = (f"{head} – {how} the tandem limit of {_pct(limit)} {who} – "
                     f"{LP.COLOUR[row.status]}.")
        return row

    def plumb_row(self, crane: Crane, angle: float, share_kg: float) -> LP.Row:
        """Pick 9: the angle the hoist rope's pull is off plumb against the limit entered."""
        row = LP.Row(PLUMB, TITLES[PLUMB], amber_at=1.0)
        k = crane.key
        row.value = _deg(angle)
        row.measure = angle
        if share_kg < 1e-6 * self.mass:
            head = f"{k}'s rope is slack"
        else:
            head = f"{k}'s hoist rope pulls {_deg(angle)} off plumb"
        if self.plumb_limit is None or not self.plumb_limit > 0:
            row.status = lifting.AMBER
            row.limit = "no limit entered"
            row.words = f"{head} – {NO_PLUMB_LIMIT} – amber."
            return row
        who = f"entered by {self.plumb_by}" if self.plumb_by else "entered"
        row.use = angle / self.plumb_limit
        row.limit = f"{ut.angle(self.plumb_limit)} {who}"
        row.status = lifting.RED if row.use > 1.0 + 1e-9 else lifting.OK
        how = "above" if row.status == lifting.RED else "within"
        row.words = f"{head} – {how} the limit of {ut.angle(self.plumb_limit)} {who} – {LP.COLOUR[row.status]}."
        return row

    def apart(self, values: dict) -> dict:
        """{crane: ``Apart`` to the nearest other crane} – booms, ropes and hook blocks as centre lines."""
        segs = {c.key: c.segments(values[c.key]) for c in self.cranes}
        out = {}
        keys = [c.key for c in self.cranes]
        for i, a in enumerate(keys):
            for b in keys[i + 1:]:
                best = Apart(math.inf, a, b)
                for na, p1, q1 in segs[a]:
                    for nb, p2, q2 in segs[b]:
                        dd = seg_dist(p1, q1, p2, q2)
                        if dd < best.m:
                            best = Apart(dd, a, b, na, nb)
                for k in (a, b):
                    if k not in out or best.m < out[k].m:
                        out[k] = best
        return out

    def apart_row(self, ap) -> LP.Row:
        """Pick 10: the distance between the cranes against the distance entered (like 0349's clearance row)."""
        row = LP.Row(APART, TITLES[APART], amber_at=self.limits.crane)
        if ap is None:
            row.status = lifting.NOT_CHECKED
            row.words = "Between the cranes: not checked – the lift has one crane."
            return row
        d = ap.m
        row.value = ut.m(d, 2)
        row.measure = -d
        head = f"{ap.between} are {ut.m(d, 2)} apart (centre lines)"
        if self.apart_m is None or not self.apart_m > 0:
            row.status = lifting.AMBER
            row.limit = "no distance entered"
            row.words = f"{head[0].upper()}{head[1:]} – {NO_APART_LIMIT} – amber."
            return row
        who = f", entered by {self.apart_by}" if self.apart_by else ""
        req = self.apart_m
        row.use = req / max(d, 1e-6)
        row.limit = f"{ut.m(req, 2)} needed{who}"
        row.status = lifting.status_of(row.use, self.limits.crane)
        amber = req / self.limits.crane if self.limits.crane else req
        tail = f"{ut.m(req, 2)} needed{who}"
        if row.status != lifting.RED and amber > req + 1e-6:
            tail += f", amber below {ut.m(amber, 2)}"
        row.words = f"{head[0].upper()}{head[1:]} – {LP.COLOUR[row.status]}: {tail}."
        return row

    def letgo_row(self, crane: Crane, p: float, share_kg: float):
        """The set-down trap (study 0573 §3): a crane that has let go must carry nothing to the end – a tailing crane
        whose hook was not lowered far enough catches the load again when the other crane sets it down. None before
        the crane has let go."""
        at = self.let_go.get(crane.key)
        if at is None or p < at - 1e-9:
            return None
        row = LP.Row(LETGO, TITLES[LETGO], value=_t(share_kg), limit="carries nothing", measure=share_kg)
        if share_kg >= CARRIES * self.mass:
            row.status, row.use = lifting.RED, share_kg / (CARRIES * self.mass)
            row.words = (f"{crane.key} takes {_t(share_kg)} of the load again after it let go: lower its hook "
                         "further before the load is set down – red.")
        else:
            row.status, row.use = lifting.OK, 0.0
            row.words = f"{crane.key} has let go and carries nothing – green."
        return row

    # ---- pick 7: how much a few centimetres move ---------------------------------------------------------------
    def _per_10cm(self, hooks, poses, carrying, resting) -> float:
        """kg the largest change of a share when one carrying hook is moved ``BAND_MOVE`` in plan (plumb statics
        at the played hooks; 0 while the load rests on its supports or one crane carries alone)."""
        if len(carrying) < 2 or resting > RESTS * self.mass:
            return 0.0
        cog = sum(b.mass * _apply(poses[i], b.cog) for i, b in enumerate(self.bodies)) / self.mass
        pts = [np.array(hooks[k][:2], float) for k in carrying]
        base, _w = plumb_shares(self.mass, cog, pts)
        if base is None:
            return 0.0
        most = 0.0
        if len(pts) == 2:
            d = pts[1] - pts[0]
            L = float(np.linalg.norm(d))
            dirs = [d / L] if L > 1e-9 else [np.array([1.0, 0.0])]
        else:
            dirs = [np.array([1.0, 0.0]), np.array([0.0, 1.0])]
        for i in range(len(pts)):
            for dv in dirs:
                for sgn in (1.0, -1.0):
                    moved = [q.copy() for q in pts]
                    moved[i] = moved[i] + sgn * BAND_MOVE * dv
                    got, _w = plumb_shares(self.mass, cog, moved)
                    if got is None:
                        return float("inf")
                    most = max(most, max(abs(a - b) for a, b in zip(got, base)))
        return float(most)

    def bands(self, moments=None, n: int = 101) -> list:
        """Pick 7: the slider ranges where 10 cm of hook place moves a share by more than 0.3 t, each with the
        warning's words. ``moments``: live moments along the slider (else ``n`` are played)."""
        ms = moments if moments is not None else [self.moment(100.0 * i / (n - 1)) for i in range(n)]
        out, cur = [], None
        for m in ms:
            if m.per_10cm > BAND_KG:
                if cur is None:
                    cur = [m.p, m.p, m.per_10cm]
                cur[1], cur[2] = m.p, max(cur[2], m.per_10cm)
            elif cur is not None:
                out.append(cur)
                cur = None
        if cur is not None:
            out.append(cur)
        bands = []
        for a, b, most in out:
            words = (f"Between {a:.0f} % and {b:.0f} % of the slider a few centimetres move tonnes: 10 cm of hook "
                     f"place moves a crane's share by up to {ut.t(most / 1000.0, 1)}.")
            ev = next((e for e in self.events if str(e.data.get("id", "")).startswith("handover:")
                       and a - 1.0 <= e.at <= b + 2.0), None)
            if ev is not None:
                words += f" {ev.data.get('crane')} lets go at {ev.at:.0f} %."
            bands.append(Band(float(a), float(b), float(most), words))
        return bands

    # ---- pick 6: events found --------------------------------------------------------------------------------------
    def find_events(self, n: int = 201, exact: bool = True, moments=None) -> list:
        """The events of the lift, found from the played slider (never typed): the load leaves its supports, a crane
        hands over (its share falls below 1 % of the load while the load hangs), a crane's rope goes slack, the load
        is set down. Each ``lead_motions.Event`` has ``data["id"]`` ("off", "handover:<crane>", "slack:<crane>",
        "down") – the user's own names are kept by id in ``Lift.names`` and put on. ``exact``: the hand-over's place
        is refined with the 3-D hang. Sets ``Lift.events``, the Sequence's events and ``Lift.let_go``."""
        ms = moments if moments is not None else [self.moment(100.0 * i / (n - 1)) for i in range(n)]
        W = self.mass
        cache: dict = {}

        def at(p, ex=False):
            key = (round(p, 9), ex)
            if key not in cache:
                cache[key] = self.moment(p, exact=ex)
            return cache[key]

        def cross(p0, p1, test, ex=False, rounds=24):
            """The first p in (p0, p1] where ``test`` holds (it does not at p0, it does at p1)."""
            for _ in range(rounds):
                mid = 0.5 * (p0 + p1)
                if test(at(mid, ex)):
                    p1 = mid
                else:
                    p0 = mid
                if p1 - p0 < 1e-4:
                    break
            return p1

        events = []
        carried = {c.key: False for c in self.cranes}
        gone = {c.key: False for c in self.cranes}
        slack = {c.key: False for c in self.cranes}
        word = self.load.stands_on or "ground"
        for m0, m1 in zip(ms, ms[1:]):
            r0, r1 = m0.resting > RESTS * W, m1.resting > RESTS * W
            if r0 and not r1:
                p = cross(m0.p, m1.p, lambda m: m.resting <= RESTS * W)
                events.append(LM.Event(round(p, 2), f"Off the {word}", {
                    "id": "off", "text": "The load hangs on its hooks."}))
            elif not r0 and r1:
                p = cross(m0.p, m1.p, lambda m: m.resting > RESTS * W)
                events.append(LM.Event(round(p, 2), "Set down", {
                    "id": "down", "text": "The load touches down: the hooks carry less from here."}))
            for c in self.cranes:
                k = c.key
                if m0.share[k] >= CARRIES * W and not r0:
                    carried[k] = True
                if carried[k] and not gone[k] and not r1 and m0.share[k] >= CARRIES * W > m1.share[k]:
                    test = lambda m, k=k: m.share[k] < CARRIES * W          # noqa: E731
                    p = cross(m0.p, m1.p, test)
                    if exact:
                        lo = max(m0.p, p - 0.5)
                        hi = min(100.0, p + 0.5)
                        if not test(at(lo, True)) and test(at(hi, True)):
                            p = cross(lo, hi, test, ex=True, rounds=14)
                    left = [o.key for o in self.cranes if o.key != k and m1.share[o.key] >= CARRIES * W]
                    name = f"Handed over to {left[0]}" if len(left) == 1 else f"{k} lets go"
                    events.append(LM.Event(round(p, 2), name, {
                        "id": f"handover:{k}", "crane": k, "text": f"{k} carries less than 1 % of the load."}))
                    gone[k] = True
                if gone[k] and not slack[k] and m0.share[k] > 1e-6 * W >= m1.share[k]:
                    p = cross(m0.p, m1.p, lambda m, k=k: m.share[k] <= 1e-6 * W)
                    events.append(LM.Event(round(p, 2), f"{k}'s rope slack", {
                        "id": f"slack:{k}", "crane": k, "text": f"{k}'s rope hangs slack: it carries nothing."}))
                    slack[k] = True
        events.sort(key=lambda e: e.at)
        seen: dict = {}
        for e in events:                                   # a second event of one kind: its own id
            i = e.data["id"]
            seen[i] = seen.get(i, 0) + 1
            if seen[i] > 1:
                e.data["id"] = f"{i}#{seen[i]}"
        for e in events:
            e.name = self.names.get(e.data["id"], e.name)
        self.events = events
        self.seq.events = list(events)
        # from where a crane should carry nothing: the end of its release in the plan, else where its rope went slack
        let = dict(self.plan._release_end) if self.plan is not None else {}
        for e in events:
            if e.data["id"].startswith("slack:"):
                let.setdefault(e.data["crane"], e.at)
        self.let_go = let
        return events

    def rename(self, event_id: str, name: str) -> None:
        """Pick 6: the user's name for a found event – kept by the event's id, so it stays when events are found
        again."""
        self.names[str(event_id)] = str(name)
        for e in self.events:
            if e.data.get("id") == event_id:
                e.name = str(name)

    def stops(self) -> list:
        """The lift's stops: the events (``lead_motions.stops_at_events``)."""
        return LM.stops_at_events(self.seq)

    # ---- the worst moment per crane ----------------------------------------------------------------------------
    def keys(self) -> list:
        """The slider positions the worst-moment search starts from: the bars' ends and the events."""
        ks = {0.0, 100.0}
        for r in self.seq.rows:
            a, b = LM.window(r)
            ks |= {a, b}
        ks |= {float(e.at) for e in self.events}
        return sorted(ks)

    def worst(self, exact: bool = True, inner: int = 2, rounds: int | None = None, cache: dict | None = None) -> dict:
        """{crane: ``lifting_path.Found``}: each crane's worst moment per check over the master slider (0348's
        ``search``; the moments are shared between the cranes). The search runs on the live hang; with ``exact`` every
        worst moment it finds is then worked out again with the 3-D hang, and that row is the one given (a lift that
        is not two ropes in one plane has only the 3-D hang: its search takes fewer rounds). ``cache``:
        {(slider position, exact): Moment} – filled here, read by ``check``."""
        cache = {} if cache is None else cache
        keys = self.keys()
        planar = self._pf is not None
        if rounds is None:
            rounds = 10 if planar else 6

        def moment(t, ex=False):
            t = round(float(t), 6)
            ex = bool(ex) or not planar
            if (t, ex) not in cache:
                cache[(t, ex)] = self.moment(t, exact=ex)
            return cache[(t, ex)]
        out = {}
        for c in self.cranes:
            k = c.key
            found = LP.search(lambda t, k=k: moment(t).rows[k], 0.0, 100.0, keys=keys, inner=inner, rounds=rounds)
            if exact and planar:
                live = sorted((t for (t, ex) in cache if not ex))
                for cid, r in list(found.worst.items()):
                    if r.t is None:
                        continue
                    # the live search's best few moments of this check, each worked out with the 3-D hang
                    ranked = sorted(((x.key, t) for t in live for x in cache[(t, False)].rows[k] if x.id == cid),
                                    reverse=True)
                    tries = [round(float(r.t), 6)]
                    for _key, t in ranked:
                        if len(tries) >= 3:
                            break
                        if all(abs(t - u) >= 0.5 for u in tries):
                            tries.append(t)
                    best = None
                    for t in tries:
                        again = next((x for x in moment(t, True).rows[k] if x.id == cid), None)
                        if again is not None and (best is None or again.key > best.key):
                            again.t = t
                            best = again
                    if best is not None:
                        found.worst[cid] = best
            out[k] = found
        return out

    def check(self, exact: bool = True, n: int | None = None, *, hook_room=None) -> Checked:
        """Check the lift: the events, the hand-over bands, each crane's worst moment per check (with the 3-D hang
        when ``exact``) and what is wrong, in words."""
        import time
        t0 = time.perf_counter()
        if n is None:
            n = 101 if self._pf is not None else 51
        live = [self.moment(100.0 * i / (n - 1)) for i in range(n)]
        events = self.find_events(exact=exact, moments=live)
        bands = self.bands(moments=live)
        cache: dict = {(round(m.p, 6), self._pf is None): m for m in live}
        worst = self.worst(exact=exact, cache=cache)
        self.add_sea(worst)
        problems, notes = [], []
        for k, f in worst.items():
            for r in f.worst.values():
                w = f"{r.words.rstrip('.')} (at {r.t:.0f} % of the slider)."
                if r.status == lifting.RED and w not in problems:       # (between two sides: the same words for both cranes)
                    problems.append(w)
        for m in list(cache.values()):
            for w in m.problems:
                if w not in problems:
                    problems.append(w)
        for b in bands:
            notes.append(b.words)
        self.add_hook_room(hook_room, worst, problems)
        return Checked(events, bands, worst, {k: ordered(f.worst) for k, f in worst.items()}, problems, notes,
                       len(cache), time.perf_counter() - t0)

    def add_hook_room(self, check_crane, worst, problems):
        """Check each block on the played path. Both Check and the sheet use the same search and stops."""
        if check_crane is None:
            return
        keys = self.keys()
        for name, found in worst.items():
            times = keys + [t for t, _ in found.moments]
            room = check_crane(name, lambda t, key=name: self.joint_values(t)[key], times)
            if room is None:
                continue
            room.words = f"{name} – {room.words}"
            found.worst[room.id] = room
            problems.append(room.words)
            if room.t is not None:
                found.moments.append((room.t, room.status))
                found.moments.sort()
                eid = f"room:{name}"
                self.events.append(LM.Event(float(room.t), self.names.get(eid, f"{name} hook room"),
                                            {"id": eid, "crane": name, "text": room.words}))
        self.events.sort(key=lambda e: e.at)
        self.seq.events = list(self.events)

    def add_sea(self, worst: dict) -> None:
        """Task 0858f: the rows of the sea (``Lift.sea``) go into the worst moments; nothing on land."""
        if self.sea is not None:
            for k, rows in self.sea.rows(self, worst).items():
                worst[k].worst.update({r.id: r for r in rows})

    # ---- the words for the plan sheet (0612 puts them on paper) --------------------------------------------------
    def sheet_words(self) -> list:
        """The sentences the combined sheet carries: where the shares come from and who entered each crane's limit,
        that the lift is a directed one, and the hand-over warning(s) once ``find_events`` / ``bands`` ran."""
        who = []
        for c in self.cranes:
            if c.entered is None:
                who.append(f"no limit entered for {c.key}")
            else:
                who.append(f"{_pct(c.entered)} for {c.key}, entered by {c.limit_by or '____'}")
        names = {c.limit_by for c in self.cranes if c.entered is not None}
        if all(c.entered is not None for c in self.cranes) and len(names) == 1 and \
                len({round(c.entered, 6) for c in self.cranes}) == 1:
            c = self.cranes[0]
            limit = f"the limit per crane ({_pct(c.entered)} of its chart) entered by {c.limit_by or '____'}"
        else:
            limit = "the limit per crane: " + "; ".join(who)
        return [f"{SHEET_STATICS}; {limit}.", SHEET_DIRECTED, SHEET_DIRECTOR_LINE]


# =====================================================================================================================
# 4 · the plan: the load's poses on the slider, and the cranes' lead motions proposed from them
# =====================================================================================================================

@dataclass
class _Phase:
    name: str
    a: float                   # its window on the slider, %
    b: float
    pieces: list               # [(u0, u1, M0, M1, about, path)] – the way through its via poses
    release: tuple
    names: dict
    easing: str = "SMOOTH"

    def pose(self, p: float) -> np.ndarray:
        s = 1.0 if self.b - self.a < 1e-9 else LM.ease(self.easing, (p - self.a) / (self.b - self.a))
        for u0, u1, M0, M1, about, path in self.pieces:
            if s <= u1 + 1e-12 or u1 >= 1.0 - 1e-12:
                u = 0.0 if u1 - u0 < 1e-12 else min(max((s - u0) / (u1 - u0), 0.0), 1.0)
                if path is not None:
                    return np.asarray(path(u), float)
                return between(M0, M1, u, about)
        return self.pieces[-1][3]


class _Plan:
    """The load's planned way on the slider, and where each hook is planned to be."""

    def __init__(self, lift: Lift, poses, lower: dict | None = None):
        self.lift = lift
        poses = list(poses)
        if not poses or poses[-1].via:
            raise LiftError("The load needs at least one pose to go to (the last pose cannot be a point on the way).")
        total = sum(max(float(q.span), 0.0) for q in poses)
        if total <= 0:
            raise LiftError("The poses' parts of the slider add up to nothing.")
        cog = tuple(lift.load.cog)
        self.phases = []
        M = np.eye(4)
        at = 0.0
        group = []
        for q in poses:
            group.append(q)
            if q.via:
                continue
            span = sum(max(float(x.span), 0.0) for x in group)
            a, b = at, at + 100.0 * span / total
            pieces, u, M0 = [], 0.0, M
            for x in group:
                M1 = M0 if x.matrix is None else np.asarray(x.matrix, float)
                u1 = u + (max(float(x.span), 0.0) / span if span > 0 else 1.0)
                pieces.append((u, u1, M0, M1, tuple(x.about) if x.about is not None else cog, x.path))
                u, M0 = u1, M1
            names = {}
            for x in group:
                names.update(x.names)
            self.phases.append(_Phase(q.name, a, b, pieces, tuple(r for x in group for r in x.release), names))
            for r in self.phases[-1].release:
                if r not in lift.by:
                    raise LiftError(f"“{q.name}” lets go “{r}”, which is not a crane of this lift.")
            M, at = M0, b
            group = []
        self.phases[-1].b = 100.0
        self.released = {}                         # {crane: the % its release phase starts}
        self.lowered = {}                          # {crane: m its hook is lowered in its release phase}
        for ph in self.phases:
            for r in ph.release:
                self.released.setdefault(r, ph.a)
        self._release_end = {r: next(ph.b for ph in self.phases if r in ph.release) for r in self.released}
        self.problems = []
        for r in self.released:
            self.lowered[r] = (lower or {}).get(r)
            if self.lowered[r] is None:
                self.lowered[r] = self._lower_for(r)

    def phase(self, p: float) -> _Phase:
        for ph in self.phases:
            if p <= ph.b + 1e-9:
                return ph
        return self.phases[-1]

    def pose(self, p: float) -> np.ndarray:
        """The load's planned pose at slider position p: 4 x 4, at rest -> there."""
        p = min(max(float(p), 0.0), 100.0)
        return self.phase(p).pose(p)

    def _apex(self, crane: str, M) -> np.ndarray:
        hs = [h for h in self.lift.holds if h.crane == crane]
        return apex([_apply(M, h.point) for h in hs], [h.length for h in hs])

    def _lower_for(self, crane: str) -> float:
        """How far a released hook is lowered: the least (in steps) that keeps every leg slack by ``SLACK_MARGIN``
        at every later moment of the plan – further than the set-down, or the crane catches the load again."""
        a, b = self.released[crane], self._release_end[crane]
        hs = [h for h in self.lift.holds if h.crane == crane]
        H0 = self._apex(crane, self.pose(b))
        later = [self.pose(b + (100.0 - b) * i / 60.0) for i in range(61)]
        top = float(max(h.length for h in hs))
        d = LOWER_STEP
        best = (math.inf, d)
        while d <= 2.0 * top + 1e-9:
            H = H0 - np.array([0.0, 0.0, d])
            over = max(float(np.linalg.norm(H - _apply(M, h.point))) - h.length for M in later for h in hs)
            if over < best[0]:
                best = (over, d)
            if over <= -SLACK_MARGIN:
                return d
            d += LOWER_STEP
        self.problems.append(f"{crane}'s rope cannot be kept slack by lowering its hook alone: unhook it after the "
                             "hand-over.")
        return best[1]

    def holding(self, crane: str, p: float) -> bool:
        return crane not in self.released or p <= self.released[crane] + 1e-9

    def hook(self, crane: str, p: float) -> np.ndarray:
        """Where the crane's hook is planned at p: over its lift points with every leg tight; once it lets go,
        lowered and then left where it is."""
        p = min(max(float(p), 0.0), 100.0)
        if crane not in self.released or p <= self.released[crane]:
            return self._apex(crane, self.pose(p))
        a, b = self.released[crane], self._release_end[crane]
        q = min(p, b)
        s = 1.0 if b - a < 1e-9 else LM.ease("SMOOTH", (q - a) / (b - a))
        return self._apex(crane, self.pose(q)) - np.array([0.0, 0.0, self.lowered[crane] * s])

    def shares(self, p: float, lift: Lift) -> dict:
        """{crane: kg} by the plan: plumb ropes over the planned hooks, the load taken as hanging."""
        M = self.pose(p)
        keys = [c.key for c in lift.cranes if self.holding(c.key, p)]
        cog = sum(b.mass * _apply(M, b.cog) for b in lift.bodies) / lift.mass
        got, _w = plumb_shares(lift.mass, cog, [self.hook(k, p) for k in keys])
        out = {c.key: 0.0 for c in lift.cranes}
        if got is not None:
            for k, f in zip(keys, got):
                out[k] = max(0.0, float(f))
        return out

    def words(self, p: float, lift: Lift) -> str:
        """What statics says against the planned pose at p ("" = nothing): hung on plumb ropes as planned the load
        would tip off a hook, or its share cannot be said."""
        M = self.pose(p)
        keys = [c.key for c in lift.cranes if self.holding(c.key, p)]
        cog = sum(b.mass * _apply(M, b.cog) for b in lift.bodies) / lift.mass
        got, w = plumb_shares(lift.mass, cog, [self.hook(k, p) for k in keys])
        if got is None:
            return w
        if min(got) < -RESTS * lift.mass:
            return PLAN_TIPS
        return ""


@dataclass
class Proposal:
    """``propose``'s answer (the lift has taken the motions over)."""
    machines: dict             # {crane: {lead motion name: LeadMotion}} – joint values in the file's degrees / mm
    seq: object                # the master lead_motions.Sequence
    start_values: dict         # {crane: {joint: value}} at 0 %
    keys: dict                 # {phase name: its key positions on the slider, %}
    rope_deg: float            # the most a rope is off plumb between the keys (as tried)
    lowered: dict              # {crane: m its hook is lowered when it lets go}
    notes: list = field(default_factory=list)
    problems: list = field(default_factory=list)


def propose(lift: Lift, poses, tol_deg: float = PLUMB_TOL, keys: int | None = None, lower: dict | None = None,
            seconds: float = 60.0) -> Proposal:
    """Pick 2 "load-first" and pick 3 "rope-1deg": from the load's ``poses`` (``Pose``, in order; the load starts as it
    stands) each crane's lead motions – one per phase, its own joints – and the master ``Sequence``; the lift takes
    them over (``lift.machines``, ``lift.seq``, ``lift.start_values``, ``lift.plan``).

    Every hook is put over its lift points with its legs tight (``apex``) by ``lifting_reach.hook_to`` at keys of the
    phase; between two keys the crane's joints move evenly, which takes the hooks off their planned places – so a key
    is added in the middle of every stretch where a rope would leave plumb by more than ``tol_deg``, until none does.
    ``keys``: a fixed number of even stretches per phase in which the load moves instead (the study's experiments
    and tests; the app never asks for one). ``lower``: {crane: m} to lower a released hook by (None: found – further
    than everything that follows, see ``_Plan._lower_for``). Raises ``LiftError`` when a crane cannot reach."""
    plan = _Plan(lift, poses, lower)
    old = lift.plan
    lift.plan = plan
    lift._sup = None
    turned: dict = {}
    try:
        while True:
            try:
                return _propose(lift, plan, float(tol_deg), keys, float(seconds), turned)
            except _Stop as stop:
                if stop.crane in turned:
                    raise LiftError(str(stop)) from None
                turned[stop.crane] = (stop.way, str(stop))   # once more, its slew started a whole turn on
    except Exception:
        lift.plan = old
        lift._sup = None
        raise


class _Stop(LiftError):
    """A crane's slew jumped to the other end of its range between two keys: it met its stop. ``way``: +1 / -1."""

    def __init__(self, text: str, crane: str, way: int):
        super().__init__(text)
        self.crane, self.way = crane, way


def _propose(lift, plan, tol_deg, keys, seconds, turned=None) -> Proposal:
    cranes = lift.cranes
    cur = {}
    slew = {}
    for c in cranes:
        name = c.rig.role.get("slew")
        slew[c.key] = (name, c.rig.limits(name)) if name else None
        try:
            cur[c.key] = c.hook_to(plan.hook(c.key, 0.0), c.start, load_kg=0.0)
        except LiftError as exc:
            raise LiftError(f"At the start: {exc}") from None
    for k, (way, text) in (turned or {}).items():
        # a boom that stands at one end of a slew range of a whole turn stands at its other end as well: start there
        name, (lo, hi) = slew[k]
        v = cur[k].get(name, 0.0) + 360.0 * way
        if not lo - 1e-6 <= v <= hi + 1e-6:
            raise LiftError(text)
        cur[k][name] = min(max(v, lo), hi)
    start_values = {k: dict(v) for k, v in cur.items()}
    machines = {c.key: {} for c in cranes}
    seq_rows = []
    key_log, notes, problems = {}, list(plan.problems), list(plan.problems)
    worst_deg = 0.0
    used: dict = {c.key: set() for c in cranes}

    def values_at(ph, p, before):
        out = {}
        sh = plan.shares(p, lift)
        for c in cranes:
            k = c.key
            if k in plan.released and p > plan._release_end[k] + 1e-9:
                out[k] = before[k]                          # it has let go and stays where it is
                continue
            try:
                out[k] = c.hook_to(plan.hook(k, p), before[k], load_kg=sh.get(k, 0.0))
            except LiftError as exc:
                raise LiftError(f"In “{ph.name}” at {p:.0f} % of the slider: {exc}") from None
            if slew[k] is not None:
                name, (lo, hi) = slew[k]
                jump = out[k].get(name, 0.0) - before[k].get(name, 0.0)
                if abs(jump) > 180.0:
                    raise _Stop(f"In “{ph.name}” at {p:.0f} % of the slider: {k} would have to slew through its "
                                f"stop to follow the load (its slew goes from {ut.angle(lo)} to {ut.angle(hi)}) – turn the crane "
                                "(its heading) so that its boom does not pass that stop.", k, 1 if jump > 0 else -1)
        return out

    def stray(ph, p, va, vb, u, quick=True):
        """(degrees, m) with the joints a share u of the way from va to vb: the most a rope is off plumb (the played
        hang) and the most a holding hook is from where the plan has it at p. ``quick``: no hang (None) when a hook
        is further than ``PLACE_TOL`` – the stretch is cut anyway."""
        vals = {k: {j: va[k][j] + (vb[k].get(j, va[k][j]) - va[k][j]) * u for j in va[k]} for k in va}
        hooks = lift.hooks(vals)
        far = max((float(np.linalg.norm(hooks[c.key] - plan.hook(c.key, p))) for c in cranes
                   if plan.holding(c.key, p)), default=0.0)
        if quick and far > PLACE_TOL:
            return None, far
        return off_plumb(ph, p, hooks), far

    def off_plumb(ph, p, hooks):
        ref = plan.pose(p)
        if lift._pf is not None:
            pl, _M, _near = lift.planar(hooks, ref=ref)
            return max(pl.angle_a if pl.taut_a and pl.ta > 0 else 0.0, pl.angle_b if pl.taut_b and pl.tb > 0 else 0.0)
        h = lift.hang(hooks, [ref for _b in lift.bodies])
        worst = 0.0
        for c in cranes:
            pull = np.zeros(3)
            for lg, hd in zip(h.legs, lift.holds):
                if hd.crane == c.key and lg.taut:
                    dv = lg.top - lg.bottom
                    pull += lg.force * dv / max(1e-12, float(np.linalg.norm(dv)))
            if pull[2] > 0:
                worst = max(worst, math.degrees(math.atan2(math.hypot(pull[0], pull[1]), pull[2])))
        return worst

    for ph in plan.phases:
        a, b = ph.a, ph.b
        moving = any(not np.allclose(M0, M1, atol=1e-9) or path is not None for _u0, _u1, M0, M1, _ab, path in ph.pieces)
        ps = [a, b]
        if moving and keys is None and b - a > 1e-9:
            # a key at every point on the way (a via pose): the load's way is kept, whatever the ropes say
            ps = sorted({a, b} | {min(max(_unease(ph, u1), a), b) for _u0, u1, *_r in ph.pieces[:-1]})
        vals = [dict((k, dict(v)) for k, v in cur.items())]
        for p in ps[1:]:
            vals.append(values_at(ph, p, vals[-1]))
        if moving and keys is not None and keys > 1:
            ps = [a + (b - a) * i / keys for i in range(keys + 1)]
            vals = vals[:1]
            for p in ps[1:]:
                vals.append(values_at(ph, p, vals[-1]))
        elif moving and b - a > 1e-9 and not any(plan.words(p, lift) for p in ps):
            # (a load that tips as planned cannot follow its plan: no keys can help, the sentence below says so)
            # one stretch plays eased (SMOOTH, as the load's own way): its middle in joint space is the plan's middle
            mid_p = lambda p0, p1: 0.5 * (p0 + p1)         # noqa: E731
            todo = list(range(len(ps) - 1))[::-1]
            least = (b - a) / 512.0
            left = [0.0, 0.0, 0.0, 0.0]                     # what stayed above the tolerances: °, at %, m, at %
            while todo:
                i = todo.pop()
                p0, p1 = ps[i], ps[i + 1]
                single = len(ps) == 2
                # the slider position whose planned pose the joints' halfway point should match
                pm = _unease(ph, 0.5) if single else mid_p(p0, p1)
                last = p1 - p0 <= least
                ang, far = 0.0, 0.0
                for u in (0.5, 0.25, 0.75):
                    got, f = stray(ph, _unease(ph, u) if single else p0 + (p1 - p0) * u, vals[i], vals[i + 1], u,
                                   quick=not last)
                    far = max(far, f)
                    if got is None:
                        ang = None
                        break
                    ang = max(ang, got)
                if last or (ang is not None and ang <= tol_deg * 0.9 and far <= PLACE_TOL):
                    worst_deg = max(worst_deg, ang)
                    if ang > tol_deg and ang > left[0]:
                        left[:2] = ang, pm
                    if far > PLACE_TOL and far > left[2]:
                        left[2:] = far, pm
                    continue
                if single:                                  # from one eased stretch to even stretches: start over
                    ps = [a, 0.5 * (a + b), b]
                    vals = [vals[0], values_at(ph, ps[1], vals[0]), vals[1]]
                    todo = [1, 0]
                    continue
                pk = mid_p(p0, p1)
                vk = values_at(ph, pk, vals[i])
                ps.insert(i + 1, pk)
                vals.insert(i + 1, vk)
                todo = [j + 1 if j > i else j for j in todo] + [i + 1, i]
            if left[0]:
                notes.append(f"In “{ph.name}” a rope still goes {ut.deg(left[0], 1)} off plumb near {left[1]:.0f} % of the "
                             "slider.")
            if left[2]:
                notes.append(f"In “{ph.name}” a hook is still {ut.m(left[2], 2)} from its planned place near "
                             f"{left[3]:.0f} % of the slider.")
        if keys is not None and moving and len(ps) > 2:
            for i in range(len(ps) - 1):
                worst_deg = max(worst_deg, stray(ph, 0.5 * (ps[i] + ps[i + 1]), vals[i], vals[i + 1], 0.5,
                                                 quick=False)[0])
        kname, i = ph.name, 1
        while kname in key_log:                             # two phases of one name: "Move", "Move (2)"
            i += 1
            kname = f"{ph.name} ({i})"
        key_log[kname] = [round(float(p), 4) for p in ps]
        said = next((w for w in (plan.words(p, lift) for p in ps) if w), "")
        if said:
            problems.append(f"In “{ph.name}”: {said}")
        n = len(ps) - 1
        for c in cranes:
            k = c.key
            if k in plan.released and a >= plan._release_end[k] - 1e-9:
                continue                                    # it has let go: no bar for it any more
            series = [v[k] for v in vals]
            joints = [j for j in series[0] if any(abs(v.get(j, series[0][j]) - series[0][j]) > 1e-6 for v in series)]
            rows = []
            for j in joints:
                if n == 1:
                    rows.append(LM.Row(j, series[0][j], series[1][j], 0.0, 100.0, ph.easing))
                    continue
                for i in range(n):
                    w0 = 100.0 * (ps[i] - a) / (b - a)
                    w1 = 100.0 * (ps[i + 1] - a) / (b - a)
                    rows.append(LM.Row(j, series[i][j], series[i + 1][j], w0, w1, "LINEAR"))
            if not rows:
                continue
            name = ph.names.get(k, ph.name)
            base, i = name, 1
            while name in used[k]:
                i += 1
                name = f"{base} ({i})"
            used[k].add(name)
            machines[k][name] = LM.LeadMotion(name, rows, round(seconds * (b - a) / 100.0, 3))
            seq_rows.append(LM.ChildRow((k, name), a, b, 0.0, 100.0, "LINEAR"))
        cur = {k: dict(v) for k, v in vals[-1].items()}
    seq = LM.Sequence(lift.name, seq_rows, [], seconds)
    lift.set_motions(machines, seq, start_values)
    lift.let_go = dict(plan._release_end)
    return Proposal(machines, seq, start_values, key_log, worst_deg, dict(plan.lowered), notes, problems)


def _unease(ph: _Phase, u: float) -> float:
    """The slider position in a phase at which its eased share is ``u``."""
    lo, hi = 0.0, 1.0
    for _ in range(50):
        m = 0.5 * (lo + hi)
        if LM.ease(ph.easing, m) < u:
            lo = m
        else:
            hi = m
    return ph.a + (ph.b - ph.a) * 0.5 * (lo + hi)


# ---- the plan as data (what 0610 saves) ----------------------------------------------------------------------------

def plan_to_data(poses, steps: int = 24) -> list:
    """The poses as plain data: [{"name", "matrix" (16 numbers, row by row) or None, "span", "via", "release",
    "about", "names"}]. A pose with a ``path`` (a recipe's curve) is written out as ``steps`` via poses along it."""
    out = []
    for q in poses:
        if q.path is not None:
            for i in range(1, steps):
                out.append({"name": q.name, "matrix": [float(x) for x in np.asarray(q.path(i / steps), float).ravel()],
                            "span": float(q.span) / steps, "via": True, "release": [], "about": None, "names": {}})
            span = float(q.span) / steps
        else:
            span = float(q.span)
        out.append({"name": q.name,
                    "matrix": None if q.matrix is None else [float(x) for x in np.asarray(q.matrix, float).ravel()],
                    "span": span, "via": bool(q.via), "release": list(q.release),
                    "about": None if q.about is None else [float(x) for x in q.about], "names": dict(q.names)})
    return out


def plan_from_data(data) -> list:
    out = []
    for d in data or ():
        m = d.get("matrix")
        out.append(Pose(str(d.get("name", "")), None if m is None else np.array(m, float).reshape(4, 4),
                        float(d.get("span", 1.0)), bool(d.get("via", False)), tuple(d.get("release") or ()),
                        None if d.get("about") is None else tuple(d["about"]), None, dict(d.get("names") or {})))
    return out


# =====================================================================================================================
# 5 · two recipes: the load's poses for 0611's buttons
# =====================================================================================================================

def upend_poses(lift: Lift, main: str, tail: str, move: float = 0.0, lift_off: float = 0.5, set_down: float = 0.0,
                foot=None, spans=(10.0, 75.0, 5.0, 10.0)) -> list:
    """Recipe "Upend with a tailing crane": the load's poses for a long load lying on its supports, the ``main``
    crane on its top lift points and the ``tail`` crane on its bottom one.

    1. "Lift off": straight up by ``lift_off`` m.
    2. "Upend": the load turns up about the level line square to it; its top lift points move ``move`` m along the
       load's own direction in plan (negative: towards its bottom end) while ``foot`` (a point of the load at rest;
       None: the tail's lift point) keeps its height. It turns until the main hook is over the CoG – there the tailing
       crane's share is 0 (found from the lift points and the CoG, not taken as 90°).
    3. "Release the tail": the load stays, the tailing crane lets go (``propose`` lowers its hook).
    4. "Set down": straight down by ``set_down`` m (left out when 0).
    ``spans``: the four phases' parts of the slider."""
    if main not in lift.by or tail not in lift.by or main == tail:
        raise LiftError("Upending needs a main crane and a tailing crane of this lift.")
    mp = [np.asarray(h.point, float) for h in lift.holds if h.crane == main and h.body == 0]
    tp = [np.asarray(h.point, float) for h in lift.holds if h.crane == tail and h.body == 0]
    if not mp or not tp:
        raise LiftError("Upending needs the main crane and the tailing crane each on a lift point of the load.")
    A, B = np.mean(mp, axis=0), np.mean(tp, axis=0)
    Gp = np.asarray(lift.load.cog, float)
    up = np.array([0.0, 0.0, 1.0])
    d = A - B
    d[2] = 0.0
    if float(np.linalg.norm(d)) < 1e-6:
        raise LiftError("The load already stands: its top lift points are over its bottom one.")
    d = d / np.linalg.norm(d)
    w = np.cross(d, up)                                    # turning about it lifts the top end
    alpha, beta = float((A - Gp) @ d), float((A - Gp) @ up)
    theta_end = math.degrees(math.atan2(alpha, beta))      # the main lift points over the CoG
    F = B if foot is None else np.asarray(foot, float)
    L1 = shift(0.0, 0.0, lift_off)

    def path(u):
        th = theta_end * u
        R = turn(w, th)
        M = R.copy()
        # the top lift points: along d by move * u; the foot: at its lifted height
        a_now = _apply(R, A)
        f_now = _apply(R, F)
        want_a = float(A @ d) + move * u
        t = d * (want_a - float(a_now @ d))
        t = t + up * (float(F[2]) + lift_off - float(f_now[2]))
        side = np.cross(up, d)
        t = t + side * (float(A @ side) - float(a_now @ side))
        M[:3, 3] = R[:3, 3] + t
        return M
    M_end = path(1.0)
    out = [Pose("Lift off", L1, spans[0]),
           Pose("Upend", M_end, spans[1], path=path, names={tail: "Follow in"}),
           Pose("Release the tail", None, spans[2], release=(tail,), names={tail: "Release", main: "Hold"})]
    if set_down > 0:
        out.append(Pose("Set down", shift(0.0, 0.0, -set_down) @ M_end, spans[3]))
    return out


def tandem_poses(lift: Lift, lift_by: float = 1.0, travel=(0.0, 0.0), turn_deg: float = 0.0, set_down=None,
                 spans=(15.0, 70.0, 15.0)) -> list:
    """Recipe "Tandem: lift, travel, set down": the load goes straight up by ``lift_by`` m, travels level by
    ``travel`` = (dx, dy) m – turning ``turn_deg`` about the upright line through its CoG on the way –, and comes
    down by ``set_down`` m (None: as far as it went up)."""
    g = np.asarray(lift.load.cog, float)
    up = shift(0.0, 0.0, lift_by)
    over = shift(travel[0], travel[1], lift_by) @ turn((0.0, 0.0, 1.0), turn_deg, g)
    down = shift(0.0, 0.0, -(lift_by if set_down is None else float(set_down))) @ over
    return [Pose("Lift", up, spans[0]), Pose("Travel", over, spans[1], about=tuple(g)),
            Pose("Set down", down, spans[2])]
