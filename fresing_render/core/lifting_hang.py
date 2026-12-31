"""The hang solver (task 0232, Lifting lane L5): where a load comes to rest under the hook, and what each leg carries –
plain Python + NumPy, no Blender.

**The model.** Rigid bodies (the load; a spreader beam or frame above it) and legs of a fixed length (slings, with
their shackles). A leg runs from the hook point – or a point of one body (a spreader's bottom padeye) – to a point of
another body (a lift point). A leg pulls when it is taut and carries nothing when it is slack; it never pushes. Every
body has its mass and its centre of gravity (CoG).

**How it is found.** The bodies come to rest where their weight is as low as the legs let it be (least potential
energy). The legs are taken as very stiff springs that only pull (``STIFF``: under the whole weight a leg stretches
about 0.1 mm – the forces change by about 0.003 % for it), and the energy is minimised by damped Newton steps; each body turns about its own CoG, so its weight
pulls only its CoG down. The start is the load as it stands, moved under the hook until its first leg is taut.
What comes out is the pose of each body (``Hang.poses``: rest -> hanging, 4 x 4, m) and each leg's force (stiffness x
stretch). With one, two or three taut legs to one hook a leg's force follows from statics alone; with four taut legs
it is the share of four equally stiff legs (study 0180 C3: plan with "two legs carry" – ``lifting.multi_leg``).

**Odd CoGs.** At the solution the energy's curvature (its Hessian, eigenvalues) tells whether the pose is stable: a
negative one means the slightest push makes the load roll over (a CoG above its lift points); a further zero one
(besides turning about the vertical through the hook) means it turns freely about a line (a CoG exactly on the line
between two lift points). Both are said in plain words (``Hang.problems`` / ``Hang.notes``), as are slack legs and
legs too short to reach.

**Several hooks, a start pose, supports** (task 0609, multi-crane lifts – all optional, a one-hook hang is worked out
exactly as before). ``solve(start=)`` starts each body from a given pose instead of level under its tops (a load being
upended on two hooks is tilted on purpose). A ``Support`` is a point of a body resting on something below it: it only
pushes up, with a stiffness of its own (soft: a saddle that lets go over a few centimetres), and never holds the load
sideways. ``several_hooks=True`` words the notes for a load held by several hooks.

Units: m, kg, N, degrees at the interface. Study 0180 section 3 (C2, C3) has the hand cases the tests use.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import lifting, units_text as ut

G = lifting.G
STIFF = 1.0e4        # a leg's stiffness per unit of the whole weight, 1/m (stretch under the whole weight: 0.1 mm)
SLACK = 1.0e-9       # m: a leg stretched less than this carries nothing (slack)
TOO_SHORT = 0.01     # m: a leg stretched more than this does not reach its point
TILT_NOTE = 10.0     # degrees: a load tilted more than this gets a note
ROLL_TILT = 90.0     # degrees: a load turned further than this has rolled over
_H = 1.0e-6          # step of the numerical Hessian (well below a taut leg's stretch)
YAW = 3.0e-4         # a hair of stiffness that keeps the load's heading where turning about the vertical is free
FLAT = 1.0e-3        # an eigenvalue of the energy's curvature this close to 0 counts as 0


@dataclass
class Body:
    """A rigid body at rest: its mass (kg) and CoG (world, m). Its points are given with the legs."""
    mass: float
    cog: tuple
    name: str = "load"
    point: bool = False        # task 0813: a point (the lower end of a link that takes legs): it does not turn


FIXED = -1           # task 0479: a leg's top (FIXED, world point) is a fixed point – a hoist's hook, a second crane's


def fixed(point) -> tuple:
    """A fixed top for a leg (task 0479, kept ready for tandem lifts): ``Leg(name, fixed(p), (0, q), L)``."""
    return (FIXED, np.asarray(point, float))


@dataclass
class Leg:
    """A leg of fixed ``length`` (m) from ``top`` to ``bottom``. ``top``: None = the hook point, (body index, point), or
    ``fixed(point)`` = a fixed world point (task 0479); ``bottom``: (body index, point). Points are world coordinates of
    the body at rest (m)."""
    name: str
    top: tuple | None
    bottom: tuple
    length: float


@dataclass
class Support:
    """Task 0609: a point of a body resting on something below it (a saddle, the ground): it **only pushes up** – with
    ``stiffness`` × how far the point is below ``height`` (world z, m) – and holds nothing sideways. ``stiffness`` is
    per unit of the whole weight, 1/m (as ``STIFF``: 1 / stiffness = how far the point sinks under the whole weight)."""
    name: str
    point: tuple               # (body index, point) – world coordinates of the body at rest (m)
    height: float              # world z of the support's free surface (m)
    stiffness: float = STIFF


@dataclass
class SupportResult:
    name: str
    point: np.ndarray          # world, as the body now lies (m)
    force: float               # N, pushing up (0 when the point is clear of it)
    sunk: float                # m its point is pressed below the free surface (0 when clear of it)


@dataclass
class LegResult:
    name: str
    top: np.ndarray            # world, hanging (m)
    bottom: np.ndarray
    length: float
    force: float               # N (0 when slack)
    angle: float               # degrees from vertical
    taut: bool
    stretch: float             # m (negative: slack by that much)
    at_hook: bool = True       # the leg's top is the hook point (not a spreader's padeye)


@dataclass
class Hang:
    poses: list                # per body: 4 x 4 rest -> hanging (m)
    legs: list                 # LegResult
    cogs: list                 # per body: CoG hanging (world, m)
    tilts: list                # per body: degrees between its own up and the world's up
    hook: np.ndarray
    weight: float              # N, all bodies
    stable: bool = True
    neutral: bool = False
    rolled: bool = False
    notes: list = field(default_factory=list)
    problems: list = field(default_factory=list)
    iterations: int = 0
    supports: list = field(default_factory=list)   # SupportResult (task 0609)
    residual: float = 0.0      # the largest out-of-balance force / moment left, per unit of the weight (task 0609)

    @property
    def ok(self) -> bool:
        return not self.problems

    @property
    def taut(self) -> list:
        return [lg for lg in self.legs if lg.taut]

    def leg(self, name: str) -> LegResult:
        return next(lg for lg in self.legs if lg.name == name)


def _skew(v):
    x, y, z = v
    return np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]])


def _rot(r):
    """Rotation matrix of the rotation vector r (Rodrigues)."""
    th = float(np.linalg.norm(r))
    if th < 1e-15:
        return np.eye(3) + _skew(r)
    k = np.asarray(r, float) / th
    K = _skew(k)
    return np.eye(3) + math.sin(th) * K + (1.0 - math.cos(th)) * (K @ K)


class _System:
    """The bodies' poses as (R, c): a rest point p of body b lies at R_b (p - cog_b) + c_b."""

    def __init__(self, bodies, legs, hook, supports=()):
        self.bodies = list(bodies)
        self.legs = list(legs)
        self.supports = list(supports)
        self.frozen = bool(self.supports)             # see ``hessian``; ``solve`` sets it for several hooks too
        self.hook = np.asarray(hook, float)
        self.M = sum(float(b.mass) for b in self.bodies)
        if self.M <= 0:
            raise ValueError("The load has no mass: enter its mass first.")
        self.w = [float(b.mass) / self.M for b in self.bodies]
        self.rest = [np.asarray(b.cog, float) for b in self.bodies]
        n = len(self.bodies)
        self.R = [np.eye(3) for _ in range(n)]
        self.c = [c.copy() for c in self.rest]
        self.exact = False                            # task 0813: the curvature worked out, not by differences
        self.hold = None                              # task 0813: every body's heading held this stiffly (``solve``)

    def yaw(self, x=None, b: int = 0) -> float:
        """Body ``b``'s (the load's) turn about the vertical from where it stood (a 2-leg sling leaves it free: task 0232's
        independent tester found the answer turning with the crane's heading)."""
        R = self.R[b] if x is None else _rot(x[6 * b + 3:6 * b + 6]) @ self.R[b]
        return math.atan2(R[1, 0] - R[0, 1], R[0, 0] + R[1, 1])

    def yaw_slope(self, x=None, b: int = 0) -> np.ndarray:
        """How ``yaw`` changes with a turn of body ``b`` about x, y, z (a tilted body: not about z alone)."""
        R = self.R[b] if x is None else _rot(x[6 * b + 3:6 * b + 6]) @ self.R[b]
        s, c = R[1, 0] - R[0, 1], R[0, 0] + R[1, 1]
        ds = np.array([-R[2, 0], -R[2, 1], R[0, 0] + R[1, 1]])
        dc = np.array([-R[2, 1], R[2, 0], R[0, 1] - R[1, 0]])
        return (c * ds - s * dc) / max(1e-12, s * s + c * c)

    def point(self, end, R=None, c=None, x=None):
        if end is None:
            return self.hook
        b, p = end
        if b == FIXED:
            return np.asarray(p, float)
        if x is not None:
            Rb = _rot(x[6 * b + 3:6 * b + 6]) @ self.R[b]
            cb = self.c[b] + x[6 * b:6 * b + 3]
        else:
            Rb, cb = self.R[b], self.c[b]
        return Rb @ (np.asarray(p, float) - self.rest[b]) + cb

    def energy(self, x):
        e = 0.0
        for b in range(len(self.bodies)):
            e += self.w[b] * (self.c[b][2] + x[6 * b + 2])
        for lg in self.legs:
            d = self.point(lg.top, x=x) - self.point(lg.bottom, x=x)
            s = float(np.linalg.norm(d)) - float(lg.length)
            if s > 0:
                e += 0.5 * STIFF * s * s
        for sp in self.supports:
            s = float(sp.height) - float(self.point(sp.point, x=x)[2])
            if s > 0:
                e += 0.5 * float(sp.stiffness) * s * s
        if self.hold is not None:
            return e + 0.5 * self.hold * sum(self.yaw(x, b) ** 2 for b in range(len(self.bodies)))
        return e + 0.5 * YAW * self.yaw(x) ** 2

    def gradient(self, x, held=None):
        """dE/dx (translations, then rotation vectors about each CoG); exact where x's turns are 0. ``held`` (task
        0609): (the legs, the supports) that pull / push whatever their stretch at ``x`` – see ``hessian``."""
        n = len(self.bodies)
        g = np.zeros(6 * n)
        for b in range(n):
            g[6 * b + 2] += self.w[b]
        if self.hold is not None:
            for b in range(n):
                g[6 * b + 3:6 * b + 6] += self.hold * self.yaw(x, b) * self.yaw_slope(x, b)
        else:
            g[5] += YAW * self.yaw(x)
        for i, lg in enumerate(self.legs):
            P, Q = self.point(lg.top, x=x), self.point(lg.bottom, x=x)
            d = P - Q
            L = float(np.linalg.norm(d))
            s = L - float(lg.length)
            if (s <= 0 if held is None else i not in held[0]) or L < 1e-15:
                continue
            f = STIFF * s * d / L                     # dE/dP; dE/dQ = -f
            for end, sign, X in ((lg.top, 1.0, P), (lg.bottom, -1.0, Q)):
                if end is None or end[0] == FIXED:
                    continue
                b = end[0]
                cb = self.c[b] + x[6 * b:6 * b + 3]
                g[6 * b:6 * b + 3] += sign * f
                g[6 * b + 3:6 * b + 6] += np.cross(X - cb, sign * f)
        for i, sp in enumerate(self.supports):
            Q = self.point(sp.point, x=x)
            s = float(sp.height) - float(Q[2])
            if s <= 0 if held is None else i not in held[1]:
                continue
            f = np.array([0.0, 0.0, -float(sp.stiffness) * s])   # dE/dQ: the support pushes the point up
            b = sp.point[0]
            g[6 * b:6 * b + 3] += f
            g[6 * b + 3:6 * b + 6] += np.cross(Q - (self.c[b] + x[6 * b:6 * b + 3]), f)
        return g

    def hessian(self, x):
        """The gradient's change per step, by differences. ``self.frozen`` (task 0609: supports, or several hooks):
        the legs that pull and the supports that push at ``x`` stay the same ones at the steps either side – a rope
        only just tight (a load still on its supports) is stretched by less than the step, and the differences
        otherwise mix "tight" and "slack" and the search creeps for hundreds of steps."""
        n = x.size
        if self.exact and not self.supports and not x.any():
            return self._curvature()
        held = None
        if self.frozen:
            legs = set()
            for i, lg in enumerate(self.legs):
                d = self.point(lg.top, x=x) - self.point(lg.bottom, x=x)
                if float(np.linalg.norm(d)) - float(lg.length) > 0:
                    legs.add(i)
            held = (legs, {i for i, sp in enumerate(self.supports)
                           if float(sp.height) - float(self.point(sp.point, x=x)[2]) > 0})
        H = np.zeros((n, n))
        for i in range(n):
            e = np.zeros(n)
            e[i] = _H
            H[:, i] = (self.gradient(x + e, held) - self.gradient(x - e, held)) / (2 * _H)
        for b, bd in enumerate(self.bodies):
            if bd.point:
                H[range(6 * b + 3, 6 * b + 6), range(6 * b + 3, 6 * b + 6)] += 1.0
        return 0.5 * (H + H.T)

    def _curvature(self) -> np.ndarray:
        """The energy's second derivatives where the bodies are now, worked out (task 0813: a hang on two horns is
        solved several times): what ``hessian`` finds by differences with ``frozen``, a hundredth of the time."""
        n = len(self.bodies)
        H = np.zeros((6 * n, 6 * n))
        eye = np.eye(3)
        for lg in self.legs:
            P, Q = self.point(lg.top), self.point(lg.bottom)
            d = P - Q
            L = float(np.linalg.norm(d))
            s = L - float(lg.length)
            if s <= 0 or L < 1e-15:
                continue
            u = d / L
            K = STIFF * (np.outer(u, u) + s / L * (eye - np.outer(u, u)))
            f = STIFF * s * u
            J, at = [], []
            for end, sign, X in ((lg.top, 1.0, P), (lg.bottom, -1.0, Q)):
                if end is None or end[0] == FIXED:
                    continue
                b = end[0]
                rho = X - self.c[b]
                J.append(sign * np.hstack([eye, -_skew(rho)]))
                at.append(6 * b)
                fr = np.outer(sign * f, rho)
                H[6 * b + 3:6 * b + 6, 6 * b + 3:6 * b + 6] += 0.5 * (fr + fr.T) - float(np.trace(fr)) * eye
            for Ja, a in zip(J, at):
                for Jb, b in zip(J, at):
                    H[a:a + 6, b:b + 6] += Ja.T @ K @ Jb
        for b, bd in enumerate(self.bodies):
            if bd.point:
                H[range(6 * b + 3, 6 * b + 6), range(6 * b + 3, 6 * b + 6)] += 1.0
            if self.hold is not None:
                y = self.yaw_slope(None, b)
                H[6 * b + 3:6 * b + 6, 6 * b + 3:6 * b + 6] += self.hold * np.outer(y, y)
        if self.hold is None:
            y = 0.5 * YAW * self.yaw_slope()          # (as the differences find it: the gradient has it about z alone)
            H[3:6, 5] += y
            H[5, 3:6] += y
        return H

    def take(self, x):
        for b in range(len(self.bodies)):
            self.R[b] = _rot(x[6 * b + 3:6 * b + 6]) @ self.R[b]
            self.c[b] = self.c[b] + x[6 * b:6 * b + 3]


def _depth_under(top_points, bottom_points, lengths, shift):
    """How far down a body (moved by ``shift`` in plan) may hang until its first leg is taut: the largest z-shift
    that keeps every leg within its length (None when a leg cannot reach in plan)."""
    best = None
    for T, B, L in zip(top_points, bottom_points, lengths):
        dx = T[0] - (B[0] + shift[0])
        dy = T[1] - (B[1] + shift[1])
        h2 = dx * dx + dy * dy
        if h2 > L * L:
            continue
        z = T[2] - math.sqrt(L * L - h2) - B[2]       # the z-shift that makes this leg just taut (hanging below)
        best = z if best is None else max(best, z)
    return best


def _start(sys: _System) -> None:
    """Each body level, its CoG under what carries it, just low enough that its first leg is taut."""
    order = []
    left = list(range(len(sys.bodies)))
    known = set()
    while left:                                       # bodies hung from the hook first, then those under them
        for b in list(left):
            tops = [lg.top for lg in sys.legs if lg.bottom[0] == b]
            if all(t is None or t[0] == FIXED or t[0] in known for t in tops):
                order.append(b)
                known.add(b)
                left.remove(b)
                break
        else:
            order += left
            break
    for b in order:
        legs = [lg for lg in sys.legs if lg.bottom[0] == b]
        tops = [sys.point(lg.top) for lg in legs]
        if not tops:
            continue
        over = np.mean([t for t in tops], axis=0)
        if any(lg.top is None for lg in legs):
            over = sys.hook
        shift = np.array([over[0] - sys.rest[b][0], over[1] - sys.rest[b][1], 0.0])
        bots = [np.asarray(lg.bottom[1], float) for lg in legs]
        z = _depth_under(tops, bots, [lg.length for lg in legs], shift)
        if z is None:                                 # no leg reaches: start with the lowest top a leg length below
            z = min(t[2] for t in tops) - max(lg.length for lg in legs) - min(p[2] for p in bots)
        shift[2] = z
        sys.c[b] = sys.rest[b] + shift


def solve(bodies, legs, hook=(0.0, 0.0, 0.0), max_iter: int = 400, start=None, supports=(),
          several_hooks: bool = False, tol: float = 1e-10, frozen: bool = False,
          hold: float | None = None, exact: bool = False) -> Hang:
    """Hang the bodies from the hook point (world, m). Raises ValueError for input that cannot hang (no mass, a leg
    of no length, a body nothing holds).

    Task 0609 (all optional): ``start`` = one 4 x 4 per body (rest -> where it starts, m) instead of "level under its
    tops"; ``supports`` = ``Support`` s the bodies may rest on (they only push up); ``several_hooks`` = the load is held
    by several hooks (fixed tops): its notes are worded for that – a load tilted between two hooks is tilted on purpose,
    so nothing is said about the tilt or about lift points above the CoG, only whether it is steady; ``tol`` = the
    largest force left unbalanced (per unit of the weight) at which the search stops. ``frozen`` (task 0655e) = the
    curvature is worked out with the legs that pull now (``_System.hessian``, as for supports): with more legs than
    are needed, some only just tight, the search otherwise creeps for hundreds of steps. The same answer.

    Task 0813: ``hold`` = how stiffly each body's heading is held (per unit of the weight): the legs of a double hook go
    to two horns, which would turn the load until its lift points lie along them – on site the hook turns on its shank
    instead. ``exact`` = the curvature worked out instead of found by differences: the same answer, several times
    quicker."""
    bodies = list(bodies)
    legs = list(legs)
    supports = list(supports or ())
    if not bodies:
        raise ValueError("Nothing to hang.")
    if not legs:
        raise ValueError("No legs: pick lift points and a sling set first.")
    for lg in legs:
        if not (float(lg.length) > 0 and math.isfinite(float(lg.length))):
            raise ValueError(f"Leg {lg.name}: its length must be above 0.")
    for sp in supports:
        if not (float(sp.stiffness) > 0 and math.isfinite(float(sp.stiffness))):
            raise ValueError(f"Support {sp.name}: its stiffness must be above 0.")
    if start is not None and len(start) != len(bodies):
        raise ValueError(f"The start has {len(start)} poses for {len(bodies)} bodies: they must be as many.")
    held = {lg.bottom[0] for lg in legs} | {sp.point[0] for sp in supports}
    for b in range(len(bodies)):
        if b not in held:
            raise ValueError(f"Nothing holds the {bodies[b].name}.")
    o = np.asarray(hook, float)                       # worked out round the hook (small numbers: less rounding)
    sh = lambda end: None if end is None else (end[0], np.asarray(end[1], float) - o)   # noqa: E731
    sys = _System([Body(b.mass, tuple(np.asarray(b.cog, float) - o), b.name, b.point) for b in bodies],
                  [Leg(lg.name, sh(lg.top), sh(lg.bottom), lg.length) for lg in legs], np.zeros(3),
                  [Support(sp.name, sh(sp.point), float(sp.height) - float(o[2]), float(sp.stiffness))
                   for sp in supports])
    sys.frozen = sys.frozen or bool(several_hooks) or bool(frozen)
    sys.hold = None if hold is None else float(hold)
    sys.exact = bool(exact)
    if start is None:
        _start(sys)
    else:
        for b, M in enumerate(start):
            M = np.asarray(M, float)
            sys.R[b] = M[:3, :3].copy()
            sys.c[b] = M[:3, :3] @ np.asarray(bodies[b].cog, float) + M[:3, 3] - o
    n = 6 * len(bodies)
    mu = 1e-9
    it = 0
    scale = STIFF
    for it in range(1, max_iter + 1):
        x0 = np.zeros(n)
        g = sys.gradient(x0)
        if float(np.max(np.abs(g))) < tol:
            break
        H = sys.hessian(x0)
        e0 = sys.energy(x0)
        step = None
        for _ in range(40):
            try:
                d = np.linalg.solve(H + mu * scale * np.eye(n), -g)
            except np.linalg.LinAlgError:
                mu *= 10.0
                continue
            # keep a step physical: at most 0.5 m and 0.3 rad at once
            sc = 1.0
            for b in range(len(bodies)):
                sc = min(sc, 0.5 / max(1e-30, float(np.linalg.norm(d[6 * b:6 * b + 3]))),
                         0.3 / max(1e-30, float(np.linalg.norm(d[6 * b + 3:6 * b + 6]))))
            d = d * sc
            e1 = sys.energy(d)
            if e1 <= e0 - 1e-4 * abs(float(g @ d)) or e1 <= e0 - 1e-15 * max(1.0, abs(e0)):
                step = d
                break
            mu *= 8.0
        if step is None:
            break
        sys.take(step)
        mu = max(mu / 4.0, 1e-12)
        if float(np.max(np.abs(step))) < 1e-13:
            break
    return _result(sys, it, o, several_hooks)


def _result(sys: _System, iterations: int, o, several_hooks: bool = False) -> Hang:
    W = sys.M * G
    poses = []
    for b in range(len(sys.bodies)):
        M = np.eye(4)
        M[:3, :3] = sys.R[b]
        M[:3, 3] = sys.c[b] - sys.R[b] @ sys.rest[b] + o - sys.R[b] @ o
        poses.append(M)
    legs = []
    problems, notes = [], []
    for lg in sys.legs:
        P, Q = sys.point(lg.top), sys.point(lg.bottom)
        d = P - Q
        L = float(np.linalg.norm(d))
        s = L - float(lg.length)
        taut = s > SLACK
        force = STIFF * s * W if taut else 0.0
        angle = math.degrees(math.atan2(math.hypot(d[0], d[1]), d[2])) if L > 0 else 0.0
        legs.append(LegResult(lg.name, P + o, Q + o, float(lg.length), force, angle, bool(taut), s, lg.top is None))
        if s > TOO_SHORT:
            problems.append(f"Leg {lg.name} is too short to reach its point ({ut.mm(s, 0)} short): choose longer "
                            "slings.")
    tilts = []
    for b in range(len(sys.bodies)):
        up = sys.R[b] @ np.array([0.0, 0.0, 1.0])
        tilts.append(math.degrees(math.acos(max(-1.0, min(1.0, float(up[2]))))))
    h = Hang(poses=poses, legs=legs, cogs=[c + o for c in sys.c], tilts=tilts, hook=sys.hook + o, weight=W,
             iterations=iterations)
    for sp in sys.supports:
        Q = sys.point(sp.point)
        s = float(sp.height) - float(Q[2])
        h.supports.append(SupportResult(sp.name, Q + o, float(sp.stiffness) * s * W if s > 0 else 0.0, max(s, 0.0)))
    # stability: the curvature of the energy at the answer
    x0 = np.zeros(6 * len(sys.bodies))
    if sys.supports or several_hooks:
        h.residual = float(np.max(np.abs(sys.gradient(x0))))
    if several_hooks:
        return _result_several(sys, h, problems, notes)
    H = sys.hessian(x0)
    for b, bd in enumerate(sys.bodies):               # a link none of whose legs pulls hangs freely: no word about it
        if bd.point and not any(lg.taut for lg, own in zip(legs, sys.legs) if own.top is not None and own.top[0] == b):
            H[range(6 * b, 6 * b + 3), range(6 * b, 6 * b + 3)] += 1.0
    lam = np.linalg.eigvalsh(H)
    neg = int(np.sum(lam < -FLAT))
    zero = int(np.sum(np.abs(lam) <= FLAT))
    slack = [lg.name for lg in legs if not lg.taut and not lg.name.startswith(LINK)]
    if slack:
        notes.append(f"Leg {slack[0]} is slack: it carries nothing." if len(slack) == 1 else
                     "Legs " + ", ".join(slack) + " are slack: they carry nothing.")
    if tilts[0] > ROLL_TILT:
        h.rolled = True
        problems.append(f"The load would roll over ({ut.deg(tilts[0], 0)}): its CoG lies above its lift points. Lift it at "
                        "points above its CoG, or with a spreader frame.")
    elif neg:
        h.stable = False
        problems.append("The load would roll over: its CoG lies above its lift points, so the slightest push turns it "
                        "over. Lift it at points above its CoG, or with a spreader frame.")
    elif zero > (1 if sys.hold is None else 0) and not any(sp.force > 0 for sp in h.supports):
        h.neutral = True
        notes.append("The load turns freely about the line between its lift points (its CoG lies on that line): "
                     "steady it with tag lines.")
    if not h.rolled and tilts[0] > TILT_NOTE:
        notes.append(f"The load hangs tilted by {ut.deg(tilts[0], 1)}: its CoG is not under the middle of its lift points.")
    h.problems, h.notes = problems, notes
    return h


def _result_several(sys: _System, h: Hang, problems: list, notes: list) -> Hang:
    """Task 0609: the words for a load held by several hooks. It is tilted on purpose (an upending) and its CoG need
    not lie under "the middle of its lift points", so neither is said; what is said: slack legs, legs too short (both
    found by the caller already), and whether the load is steady where it hangs."""
    slack = [lg.name for lg in h.legs if not lg.taut]
    if slack:
        notes.append(f"Leg {slack[0]} is slack: it carries nothing." if len(slack) == 1 else
                     "Legs " + ", ".join(slack) + " are slack: they carry nothing.")
    resting = any(sp.force > 0 for sp in h.supports)     # what it rests on holds it: nothing is said about steadiness
    lam = np.linalg.eigvalsh(sys.hessian(np.zeros(6 * len(sys.bodies))))
    if not resting and int(np.sum(lam < -FLAT)):
        h.stable = False
        problems.append("The load is not steady between its hooks: the slightest push turns it over (its CoG lies "
                        "above the line between its lift points). Hold it at points above its CoG.")
    elif not resting and int(np.sum(np.abs(lam) <= FLAT)) > 1:
        h.neutral = True
        notes.append("The load turns freely about the line between its lift points (its CoG lies on that line): "
                     "steady it with tag lines.")
    h.problems, h.notes = problems, notes
    return h


# ---------------------------------------------------------------------------------------------------------------------
# the usual set-ups

def single(mass: float, cog, points, lengths, hook, names=None) -> Hang:
    """One load on 1–4 legs (or more) that all meet at the hook. ``points``: the lift points (world at rest)."""
    points = [np.asarray(p, float) for p in points]
    lengths = list(lengths) if np.ndim(lengths) else [float(lengths)] * len(points)
    names = list(names) if names else [chr(ord("A") + i) for i in range(len(points))]
    legs = [Leg(names[i], None, (0, points[i]), float(lengths[i])) for i in range(len(points))]
    return solve([Body(float(mass), tuple(cog), "load")], legs, hook)


LINK = "\0link "             # a horn's link as a leg of the hang (its name; never shown)


def on_tops(h: Hang, hook, names, bodies: int) -> Hang:
    """Task 0813: a hang whose legs ``names`` hang from places of their own ON the hook (a double hook's horns, given as
    ``fixed`` tops, or the links in them): they count as the legs at the hook, ``hook`` is the hook point. ``bodies``:
    how many of the bodies are the load's own – the links' lower ends after them are left out."""
    h.hook = np.asarray(hook, float)
    h.poses, h.cogs, h.tilts = h.poses[:bodies], h.cogs[:bodies], h.tilts[:bodies]
    h.legs = [lg for lg in h.legs if not lg.name.startswith(LINK)]
    for lg in h.legs:
        lg.at_hook = lg.name in names
    return h


def with_spreader(mass: float, cog, points, bottom_lengths, sp_mass: float, sp_cog, sp_top, sp_bottom, top_lengths,
                  hook, names=None, top_names=None) -> Hang:
    """A load under a spreader beam or frame: legs from the hook to the spreader's top padeyes (``sp_top``, lengths
    ``top_lengths``), and from its bottom padeye k (``sp_bottom[k]``) to lift point k. Spreader points are world
    coordinates of the spreader at rest; it may be anywhere above the load (the start moves it under the hook)."""
    points = [np.asarray(p, float) for p in points]
    if len(sp_bottom) != len(points):
        raise ValueError(f"The spreader has {len(sp_bottom)} bottom padeyes for {len(points)} lift points: they must "
                         "be as many.")
    blen = list(bottom_lengths) if np.ndim(bottom_lengths) else [float(bottom_lengths)] * len(points)
    tlen = list(top_lengths) if np.ndim(top_lengths) else [float(top_lengths)] * len(sp_top)
    names = list(names) if names else [chr(ord("A") + i) for i in range(len(points))]
    top_names = list(top_names) if top_names else [f"top {i + 1}" for i in range(len(sp_top))]
    legs = [Leg(top_names[i], None, (1, np.asarray(sp_top[i], float)), float(tlen[i])) for i in range(len(sp_top))]
    legs += [Leg(names[k], (1, np.asarray(sp_bottom[k], float)), (0, points[k]), float(blen[k]))
             for k in range(len(points))]
    return solve([Body(float(mass), tuple(cog), "load"), Body(float(sp_mass), tuple(sp_cog), "spreader")], legs, hook)


# ---------------------------------------------------------------------------------------------------------------------
# the checks C2–C4 on a hang

def checks(h: Hang, mass: float, leg_wll: float | None = None, shackle_wll: float | None = None,
           mode: str = "rigid", spreader_wll: float | None = None, spreader_mass: float = 0.0,
           limits: lifting.Limits = lifting.DEFAULT_LIMITS, sides: dict | None = None) -> list:
    """The checks of study 0180 on the solved geometry (``lifting.two_leg`` / ``multi_leg`` / ``wll_use``): the legs
    that meet at the hook (C4 for one, C2 for two, C3 for three or four), with a spreader its WLL (C4) and each of its
    bottom legs (C4), and the shackles at the lift points (C4 with the force their leg is planned for). ``mass``: the
    load's mass in kg (with contingency); the spreader's own mass is added for the legs above it.
    ``sides`` (task 0833b): {leg: (degrees its shackle is pulled sideways, the share of its WLL left, its own WLL kg)}."""
    out = []
    hook_legs = [lg for lg in h.legs if lg.at_hook]
    spread = len(h.poses) > 1
    above = mass + (spreader_mass if spread else 0.0)
    n = len(hook_legs)
    seen = [lg.bottom + (h.hook - lg.top) for lg in hook_legs]    # task 0813: legs on two horns, each from its own place
    if n == 1:
        lg = hook_legs[0]
        out.append(lifting.wll_use(lg.force, leg_wll, item=f"sling leg {lg.name}", angle=lg.angle, limits=limits))
    elif n == 2:
        out.append(lifting.two_leg(above, seen[0], seen[1], h.hook, leg_wll=leg_wll, limits=limits))
    elif n in (3, 4):
        out.append(lifting.multi_leg(above, seen, h.hook, leg_wll=leg_wll, mode=mode,
                                     limits=limits))
    if spread:
        out.append(lifting.wll_use(mass * G, spreader_wll, item="spreader", limits=limits))
        for lg in h.legs:
            if not lg.at_hook:
                out.append(lifting.wll_use(design_force(h, lg, mass, mode), leg_wll, item=f"sling leg {lg.name}",
                                           angle=lg.angle, limits=limits))
    if shackle_wll is not None:
        for lg in h.legs:
            if spread and lg.at_hook:
                continue
            angle, share, own = (sides or {}).get(lg.name, (None, None, None))
            out.append(lifting.wll_use(design_force(h, lg, mass, mode), shackle_wll, item=f"shackle {lg.name}",
                                       side_angle=angle, share=share, own_wll=own, limits=limits))
    return out


def design_force(h: Hang, lg: LegResult, mass: float, mode: str = "rigid") -> float:
    """The force a leg (and its shackle) is planned for: its own force; on a 3- or 4-leg set to the hook the C3
    rule's (``rigid``: two legs carry, T = (W/2)·L/h; ``equalised``: W/n·L/h; ``dnv``: x 1.25). Task 0812: with three or more drops below a spreader two of them carry (W/2·L/h, never less
    than its own force) – as the set's rating counts them (``lifting_set.rate``), whatever ``mode`` says."""
    hook_legs = [x for x in h.legs if x.at_hook]
    if lg.at_hook and len(hook_legs) in (3, 4) and len(h.poses) == 1:
        dz = float(lg.top[2] - lg.bottom[2])
        L = float(np.linalg.norm(lg.top - lg.bottom))
        if dz > 0:
            if mode == "rigid":
                return mass * G / 2.0 * L / dz
            share = mass * G / len(hook_legs) * L / dz
            return share * (lifting.SKEW_FACTOR_DNV if mode == "dnv" else 1.0)
    drops = [x for x in h.legs if not x.at_hook]
    if not lg.at_hook and len(h.poses) > 1 and len(drops) >= 3:
        dz = float(lg.top[2] - lg.bottom[2])
        if dz > 0:
            return max(lg.force, mass * G / 2.0 * float(np.linalg.norm(lg.top - lg.bottom)) / dz)
    return lg.force
