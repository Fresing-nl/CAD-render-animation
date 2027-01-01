"""Reversing a trailer on purpose: a way is given for the trailer's rear, or the dock it has to stand at, and the truck's way comes
out, within its steering (task 0884b). No Blender. ``tasks/0846/CORE-API.md``, "Trailers that steer".

``back_in(model, trailer, x, y, heading, angle, dock=(x, y, heading))`` or ``way=[(x, y), …]`` -> ``Backing``. One trailer on a fifth wheel, or
one with its axles in the middle; nothing else is offered, and said so.

How: the way of the trailer's own point (the middle of its axles, or the line it turns about) follows from that of its rear. The angle
at the hitch and the bend of the truck that belong to it follow from the geometry – for a hitch ahead of the truck's rear axle
worked out from the dock outwards, where the sum is steady. Then the truck is really driven along it, with its own steering, by a
steady hand (a linear regulator on: beside the way, turned from it, angle at the hitch, bend), so what comes out is a recording
like a driver's: ``Backing.drive`` plays as driven and the trailer behind it lands at the dock.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import drive as D, drive_fit
from .drive_car import Wheeled
from .drive_controls import Controls
from .drive_trailer import Follower, Trailer, _Law, _rows, units

SPEED = 0.8                       # m/s
TICK = 0.02                       # s
STEP = 0.05                       # m along the way
NEAR, TURNED = 0.10, math.radians(1.0)   # it stands at the dock
BESIDE = 0.50                     # m: further off the way it was given on the way there is not "along it"
AHEAD = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 15.0, 18.0, 22.0, 26.0, 30.0, 35.0, 40.0)
FAR = 200.0


@dataclass
class Backing:
    """``ok``: it gets there. ``why`` = the sentence for the panel. ``drive`` = the truck's ``Drive`` (as driven; None when it cannot), ``samples`` its
    recording, ``angles`` and ``lands`` = what ``drive_trailer.behind`` needs beside its track so the trailer lands there too.
    ``rear`` = where the trailer's rear ends (x, y, heading of the trailer), ``miss`` = (metres,
    rad) from where it should. ``way`` = the way of the rear, n x 2. ``ahead`` = metres to drive straight ahead first, when that helps."""
    ok: bool
    why: str
    drive: object = None
    samples: np.ndarray | None = None
    angles: list | None = None
    lands: list | None = None
    rear: tuple = ()
    miss: tuple = (math.inf, math.inf)
    way: np.ndarray | None = None
    ahead: float | None = None
    beside: float = 0.0
    notes: list = field(default_factory=list)


class _Rig:
    """The numbers of a truck and one trailer going back: ``L`` = from the hitch to the line it turns about, ``e`` = the hitch ahead of the truck's
    own point, ``tail`` = from that line to the trailer's rear."""

    def __init__(self, model, trailer):
        if not isinstance(model, Wheeled):
            raise ValueError("Reversing to a dock is for a vehicle on wheels.")
        if isinstance(trailer, (list, tuple)):
            if len(trailer) != 1:
                raise ValueError("Reversing two trailers behind each other to a dock is not offered: drive them back by hand, or take one off.")
            trailer = trailer[0]
        if not isinstance(trailer, Trailer):
            raise ValueError("One or two trailers hang behind each other.")
        if trailer.kind not in ("semi", "centre") or trailer.dolly:
            raise ValueError("Reversing to a dock is offered for a semi-trailer and for a trailer with its axles in the middle, not for one that hangs "
                             "on a turning bar.")
        self.model, self.trailer = model, trailer
        self.e = model.hitch(trailer.kind == "semi")[0]
        body = units(trailer)[0]
        self.law = body.law
        x0 = body.line
        if self.law is not None and self.law.kind in ("self", "hand"):
            x0 = self.law.mean                                    # locked, or left alone
        self.L, self.fold, self.shift = -x0, body.fold, x0 - body.line
        self.tail = body.ends[1] + self.shift
        # the turn of the trailer per metre: rho = (vy - m vx) / Lm, m = share of its bend the axles' middle is steered for
        self.Lm = -self.law.mean if self.law is not None else self.L
        self.mX = self.law.meanX if self.law is not None and self.law.kind not in ("self", "hand") else 0.0
        self.kmax = model.kmax
        f = Follower(model, trailer, 0.0, 0.0, 0.0)
        self.most = min(f.back_most, self.fold)

    def angle_of(self, k):
        """The angle at the hitch (the truck's heading less the trailer's) on a steady bend ``k`` of the trailer."""
        k = np.asarray(k, float)
        return np.arctan(k * self.L) - np.arcsin(np.clip(k * self.e / np.sqrt(1.0 + (k * self.L) ** 2), -1.0, 1.0))

    def bend_of(self, beta):
        """The truck's bend that keeps the hitch at that angle."""
        return np.sin(beta) / np.maximum(self.L - self.e * np.cos(beta), 1e-3)

    def gains(self) -> np.ndarray:
        """The steady hand: how the change of the truck's bend per metre back answers (beside, turned, hitch, bend)."""
        L, e, Lm = self.L, self.e, self.Lm
        # a metre back, near straight: rho = (beta + e k - m) / Lm with m = beta / (L - e) * mX
        rb, rk = (1.0 - self.mX / (L - e)) / Lm, e / Lm
        A = np.array([[0.0, -1.0, 0.0, 0.0], [0.0, 0.0, -rb, -rk], [0.0, 0.0, rb, rk - 1.0], [0.0, 0.0, 0.0, 0.0]])
        B = np.array([[0.0], [0.0], [0.0], [1.0]])
        h = 0.05
        F = np.eye(4) + h * A + h * h / 2 * A @ A
        G = h * B + h * h / 2 * A @ B
        rate = self.model.rate / SPEED                            # the bend's change per metre at full tilt
        Q = np.diag([1.0 / 0.10 ** 2, 1.0 / math.radians(2.0) ** 2, 1.0 / math.radians(6.0) ** 2, 1.0 / (0.6 * self.kmax) ** 2]) * h
        R = np.array([[1.0 / (0.7 * rate) ** 2]]) * h
        a, g, q = F, G @ np.linalg.solve(R, G.T), Q               # doubling: a few rounds are thousands of steps
        for _ in range(24):
            w = np.linalg.inv(np.eye(4) + g @ q)
            a, g, q = a @ w @ a, g + a @ w @ g @ a.T, q + a.T @ q @ w @ a
        return np.linalg.solve(R + G.T @ q @ G, G.T @ q @ F)[0]


# =====================================================================================================================
# the way of the trailer
# =====================================================================================================================

@dataclass
class _Way:
    """The trailer's point on its way back: ``s`` metres, places, the trailer's heading there (not the way's), its bend (1/m, as going ahead), the
    angle at the hitch and the truck's bend that belong to it."""
    s: np.ndarray
    xy: np.ndarray
    h: np.ndarray
    k: np.ndarray
    beta: np.ndarray
    truck: np.ndarray
    change: np.ndarray


def _worked(rig: _Rig, s, xy, h, k, heading: float) -> _Way:
    """The truck that belongs to a way of the trailer. ``heading`` = the truck's at the start."""
    n = len(s)
    c, d = np.cos(h), np.sin(h)
    H = xy + rig.L * np.stack([c, d], -1)                         # the hitch
    go = np.arctan(k * rig.L) + h                                 # the way it goes (ahead)
    e, ds = rig.e, np.diff(s)
    far = np.hypot(*np.diff(H, axis=0).T)
    if abs(e) < 0.05:
        t = go.copy()
    else:
        t = np.zeros(n)
        if e > 0.0:                                               # steady from the dock outwards
            t[-1] = h[-1] + float(rig.angle_of(k[-1]))
            order = range(n - 2, -1, -1)
        else:
            t[0] = D.nearest_turn(heading, h[0])
            order = range(1, n)
        go_, far_ = go.tolist(), far.tolist()
        now = float(t[-1] if e > 0.0 else t[0])
        for i in order:
            a, b = (0.5 * (go_[i] + go_[i + 1]), far_[i]) if e > 0.0 else (0.5 * (go_[i] + go_[i - 1]), far_[i - 1])
            q = 0.5 * D.wrap(now - a)
            now = a + 2.0 * math.atan2(math.sin(q) * math.exp(-b / abs(e)), math.cos(q))
            t[i] = now
    beta = t - h
    turn = np.gradient(t, s) if n > 2 else np.zeros(n)            # per metre of the trailer's point, back
    speed = np.sqrt(np.maximum(1.0 + (k * rig.L) ** 2, 1.0)) * np.cos(go - t)      # the truck's own point per metre of it
    truck = -turn / np.maximum(speed, 0.2)
    return _Way(s, xy, h, k, beta, truck, np.r_[np.diff(truck) / np.maximum(ds, 1e-9), 0.0])


def _from_rear(rig: _Rig, points, x, y, h) -> tuple:
    """The rear goes along ``points``: the trailer's point follows it as if towed by its rear. (s, places, headings, bend, the rear's way)."""
    cv = D.Curve(points, None, None, False, STEP)
    s = np.linspace(0.0, cv.length, max(int(cv.length / STEP), 4) + 1)
    P = cv.point(s)
    o, hh = rig.tail, [h]
    if o < 0.05:
        head = np.unwrap(cv.heading(s) + math.pi)
        head += D.nearest_turn(float(head[0]), h) - head[0]
    else:
        for a, b in zip(P[:-1].tolist(), P[1:].tolist()):
            dx, dy = a[0] - b[0], a[1] - b[1]                     # its heading follows the way back
            way, d = math.atan2(dy, dx), math.hypot(dx, dy)
            q = 0.5 * D.wrap(hh[-1] - way)
            hh.append(hh[-1] + D.wrap(way + 2.0 * math.atan2(math.sin(q) * math.exp(-d / o), math.cos(q)) - hh[-1]))
        head = np.array(hh)
    xy = P + o * np.stack([np.cos(head), np.sin(head)], -1)
    way = np.r_[0.0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
    k = -np.gradient(head, np.maximum.accumulate(way + 1e-9 * np.arange(len(way))))
    return way, xy, head, k, P


def _quintics(a, ha, ka, b, hb, runs, pulls):
    """Ways back from place ``a`` (heading ``ha``, bend ``ka``) to ``b`` (``hb``), the last ``run`` metres straight: (points, bends) of each."""
    ta, tb = -np.array([math.cos(ha), math.sin(ha)]), -np.array([math.cos(hb), math.sin(hb)])
    na = np.array([-ta[1], ta[0]])
    u = np.linspace(0.0, 1.0, 241)[:, None]
    for run in runs:
        q = np.asarray(b) - run * tb
        far = float(np.hypot(*(q - a)))
        if far < 0.5:
            continue
        for f in pulls:
            for g in pulls:
                p1, p2 = ta * far * f, tb * far * g
                c2 = -ka * na * (far * f) ** 2                    # its bend at the start (going back the sign turns round)
                d = q - a
                A3 = 10 * d - 6 * p1 - 4 * p2 - 1.5 * c2
                A4 = -15 * d + 8 * p1 + 7 * p2 + 1.5 * c2
                A5 = 6 * d - 3 * p1 - 3 * p2 - 0.5 * c2
                P = a + u * (p1 + u * (0.5 * c2 + u * (A3 + u * (A4 + u * A5))))
                V = p1 + u * (c2 + u * (3 * A3 + u * (4 * A4 + u * 5 * A5)))
                yield run, P, V


def _to_dock(rig: _Rig, x, y, h, beta, dock, heading) -> tuple | None:
    """The easiest way for the trailer's point to the dock: (cost, s, places, headings, bend). Cost 1 = it takes all the truck has."""
    dx, dy, dh = dock
    end = np.array([dx + rig.tail * math.cos(dh), dy + rig.tail * math.sin(dh)])
    k0 = float(math.sin(beta) / max(rig.L * math.cos(beta) - rig.e, 0.2 * rig.L))
    best = None
    runs = (max(0.5 * rig.L, 1.0), 0.0, 1.2 * rig.L)
    for run, P, V in _quintics(np.array([x, y]), h, k0, end, dh, runs, (0.5, 0.8, 1.1, 1.5, 2.0)):
        ds = np.hypot(*np.diff(P, axis=0).T)
        s = np.r_[0.0, np.cumsum(ds)]
        if (ds < 1e-6).any() or s[-1] > FAR:
            continue
        a = np.unwrap(np.arctan2(V[:, 1], V[:, 0]))
        k = -np.gradient(a, s)
        turned = abs(a[-1] - a[0] - D.wrap(dh - h))
        if turned > 0.1:                                          # once round itself
            continue
        be = rig.angle_of(k)
        tr = rig.bend_of(be) - np.gradient(be, s)
        cost = max(float(np.abs(tr).max()) / rig.kmax, float(np.abs(be).max()) / rig.most) + 0.002 * (s[-1] + run)
        if best is None or cost < best[0]:
            best = (cost, run, P, s, a)
    if best is None:
        return None
    cost, run, P, s, a = best
    if run > 0.0:
        m = int(math.ceil(run / STEP))
        q = np.linspace(0.0, run, m + 1)[1:, None]
        P = np.r_[P, P[-1] - q * np.array([math.cos(dh), math.sin(dh)])]
        a = np.r_[a, np.full(m, a[-1])]
        s = np.r_[s, s[-1] + q[:, 0]]
    g = np.linspace(0.0, s[-1], max(int(s[-1] / STEP), 4) + 1)
    xy = np.stack([np.interp(g, s, P[:, 0]), np.interp(g, s, P[:, 1])], -1)
    head = np.interp(g, s, a) + math.pi
    head += D.nearest_turn(float(head[0]), h) - head[0]
    return cost, g, xy, head, -np.gradient(head, g)


# =====================================================================================================================
# driving it
# =====================================================================================================================

def _pedal(model, s, a: float) -> float:
    """The pedal for speeding up by ``a`` (m/s², + = faster the way it goes back)."""
    q, v = model.spec, math.hypot(s.u, s.v)
    a += model._drag(v)
    most = min(q.acc * 0.6, q.power / max(v, 0.1))
    return -min(a / most, 1.0) if a >= 0.0 else min(-a / q.dec, 1.0)


def _driven(rig: _Rig, rec, f: Follower, way: _Way, gain, rears=None) -> tuple:
    """Drives back along ``way``. (furthest beside it, m; why it stopped short: "", "folds", "lost"). ``rears`` = a list for where the
    trailer's rear came by."""
    m, S, end = rig.model, way.s, float(way.s[-1])
    X, Y, H, K, B, T, C = (q.tolist() for q in (way.xy[:, 0], way.xy[:, 1], way.h, way.k, way.beta, way.truck, way.change))
    j, n, worst, g = 0, len(S), 0.0, gain.tolist()
    limit = rec.seconds + 20.0 + 3.0 * end / SPEED
    ss = S.tolist()
    while rec.seconds < limit:
        s = rec.state
        px, py, h = f.places[0]
        px, py = px + rig.shift * math.cos(h), py + rig.shift * math.sin(h)
        if rears is not None:
            rears.append((px - rig.tail * math.cos(h), py - rig.tail * math.sin(h)))
        while j < n - 2 and (px - X[j + 1]) * (X[j + 1] - X[j]) + (py - Y[j + 1]) * (Y[j + 1] - Y[j]) > 0.0:
            j += 1
        tx, ty, ds = X[j + 1] - X[j], Y[j + 1] - Y[j], max(ss[j + 1] - ss[j], 1e-9)
        along = ((px - X[j]) * tx + (py - Y[j]) * ty) / ds
        q = min(max(along / ds, 0.0), 1.0)

        def at(v):
            return v[j] + (v[j + 1] - v[j]) * q
        hr = at(H)
        beside = -(px - at(X)) * math.sin(hr) + (py - at(Y)) * math.cos(hr)          # + = left, seen along its heading
        left = end - ss[j] - along
        worst = max(worst, abs(beside))
        if left <= 0.004 and abs(s.u) < 0.02:
            break
        v = abs(s.u)
        beta = s.heading - h
        if f.jammed[0]:
            return worst, "folds"
        if f.lost and abs(beta - at(B)) > 0.05:
            return worst, "lost"
        bend = s.own["bend"]
        err = (beside, h - hr, beta - at(B), bend - at(T))
        u = at(C) - sum(a * b for a, b in zip(g, err))
        want = bend + u * max(v, 0.05) * TICK
        steer = max(-1.0, min(1.0, want / min(m.kmax, m.spec.a_lat / max(v * v, 1e-6))))
        # the pedals: no faster than it can still stop from
        goal = min(SPEED, math.sqrt(max(2.0 * 0.25 * (left - 0.002), 0.0))) if left > 0.002 else 0.0
        go = _pedal(m, s, max(-1.0, min(0.5, (goal - v) / 0.15))) if s.own["reverse"] else -1.0
        s = rec.tick(Controls(go=go, steer=steer), TICK)
        f.step(s.x, s.y, s.heading, abs(s.u))
        if left < -0.05 or math.hypot(px - X[-1], py - Y[-1]) > end + 30.0:
            break
    for _ in range(100):                                          # and it stands
        s = rec.state
        if abs(s.u) < 1e-9:
            break
        s = rec.tick(Controls(go=1.0, steer=s.own["bend"] / m.kmax), TICK)
        f.step(s.x, s.y, s.heading, abs(s.u))
    return worst, ""


def _ahead(rig: _Rig, rec, f: Follower, metres: float) -> None:
    """Straight ahead first, and stop."""
    m, x0, y0, way = rig.model, rec.state.x, rec.state.y, 0.0
    c, d = math.cos(rec.state.heading), math.sin(rec.state.heading)
    for _ in range(20000):
        s = rec.state
        way, v = (s.x - x0) * c + (s.y - y0) * d, s.u
        left = metres - way
        if left < 0.01 and v < 0.02:
            break
        goal = min(1.5, math.sqrt(max(2.0 * 0.4 * (left - 0.005), 0.0)))
        a = max(-1.5, min(0.7, (goal - v) / 0.15)) + m._drag(v)
        most = min(m.spec.acc, m.spec.power / max(v, 0.1))
        s = rec.tick(Controls(go=min(a / most, 1.0) if a >= 0.0 else -min(-a / m.spec.dec, 1.0), steer=0.0), TICK)
        f.step(s.x, s.y, s.heading, s.u)


def _rear(rig: _Rig, f: Follower) -> tuple:
    x, y, h = f.places[0]
    far = f.units[0].ends[1]
    return x - far * math.cos(h), y - far * math.sin(h), h


def _try(rig: _Rig, state: tuple, angle: float, dock, way, first: float, gain) -> tuple:
    """As ``_once``; a dock missed by some centimetres (axles that are led do not quite roll the way the sums say) is aimed at again
    that much to the other side."""
    cost, best = _once(rig, state, angle, dock, way, first, gain, dock)
    aim = dock
    for _ in range(2):
        if dock is None or best is None or best.why or not 0.012 < best.miss[0] + best.miss[1] < 1.0:
            break
        aim = tuple(a + d - r if k < 2 else a + D.wrap(d - r) for k, (a, d, r) in enumerate(zip(aim, dock, best.rear)))
        q = _once(rig, state, angle, dock, way, first, gain, aim)[1]
        if q is None or q.why or q.miss[0] + q.miss[1] >= best.miss[0] + best.miss[1]:
            break
        best = q
    return cost, best


def _off(P, line) -> float:
    """How far the furthest of the places ``P`` lies from a line of points."""
    a, d = line[:-1], np.diff(line, axis=0)
    n = np.maximum((d * d).sum(1), 1e-18)
    t = np.clip(((P[:, None] - a) * d).sum(2) / n, 0.0, 1.0)
    return float(np.sqrt((((P[:, None] - a) - t[..., None] * d) ** 2).sum(2).min(1)).max())


def _once(rig: _Rig, state: tuple, angle: float, dock, way, first: float, gain, aim) -> tuple:
    """(cost, Backing or None): from ``state`` with ``first`` metres ahead before it, steering for ``aim`` in place of the dock."""
    m = rig.model
    rec = D.Recorder(m, m.start(*state))
    start = [angle] + [0.0] * (len(units(rig.trailer)) - 1)
    f = Follower(m, rig.trailer, *state, start)
    if first > 0.0:
        _ahead(rig, rec, f, first)
    s = rec.state
    x, y, h = f.places[0]
    x, y = x + rig.shift * math.cos(h), y + rig.shift * math.sin(h)
    if dock is not None:
        q = _to_dock(rig, x, y, h, s.heading - h, aim, s.heading)
        if q is None:
            return math.inf, None
        cost, S, xy, head, k = q
        line = xy - rig.tail * np.stack([np.cos(head), np.sin(head)], -1)
        want = dock
    else:
        r = _rear(rig, f)
        P = np.asarray(way, float)
        gap = math.hypot(P[0, 0] - r[0], P[0, 1] - r[1])
        if gap < 0.3 and len(P) > 1:
            P = np.r_[[r[:2]], P[1:]]
        else:                                                     # from further off: the way keeps the shape it was drawn with
            cv = D.Curve(P, None, None, False, STEP)
            on = np.linspace(0.0, cv.length, max(int(cv.length / 1.0), 2) + 1)
            P = np.r_[[r[:2]], cv.point(on[(on >= min(gap, 2.0, 0.3 * cv.length)) | (on == on[-1])])]
        S, xy, head, k, line = _from_rear(rig, P, x, y, h)
        cost, want = None, (*line[-1], head[-1])
    w = _worked(rig, S, xy, head, k, s.heading)
    if cost is None:
        rest = w.s > 1.0                                          # where it starts it may have to be turned first
        cost = float(np.abs(rig.angle_of(w.k))[rest].max(initial=0.0)) / rig.most
        cost = max(cost, float(np.quantile(np.abs(w.truck)[rest], 0.98)) / rig.kmax if rest.any() else 0.0)
    if cost > 1.05:
        return cost, None
    rears = [] if dock is None else None
    worst, why = _driven(rig, rec, f, w, gain, rears)
    if rears:                                                     # drawn for the rear, so the rear is what counts
        worst = _off(np.array(rears[::5]), line)
    r = _rear(rig, f)
    miss = (math.hypot(r[0] - want[0], r[1] - want[1]), abs(D.wrap(r[2] - want[2])))
    ok = not why and miss[0] <= NEAR and miss[1] <= TURNED and worst <= BESIDE
    return cost, Backing(ok, why, None, rec.array(), start, [(float(rec._rows[-1][0]), f.angles)], r, miss, line, None, worst)


def back_in(model, trailer, x: float, y: float, heading: float, angle: float = 0.0, dock=None, way=None, first: float = 0.0) -> Backing:
    """The truck (its own point at (x, y), as in a track) puts the trailer's rear at ``dock`` = (x, y, the trailer's heading there: away from
    the dock), or drives it along ``way`` = points on the ground for the middle of the trailer's rear, the last one the dock.
    ``angle`` = how the trailer stands to the truck now, as ``Behind.angles`` has it (its heading less the truck's).
    ``first`` = metres straight ahead before it goes back (``Backing.ahead`` of an earlier answer)."""
    rig = _Rig(model, trailer)
    state = tuple(D.number(v, "Where the truck stands are numbers.") for v in (x, y, heading))
    angle = D.wrap(D.number(angle, "How a trailer stands is an angle."))
    first = D.number(first, "How far it goes ahead first is a number of metres, 0 or more.", 0.0)
    if (dock is None) == (way is None):
        raise ValueError("Give the dock, or a way for the trailer's rear.")
    if abs(angle) > rig.fold:
        raise ValueError(f"The trailer cannot stand at {math.degrees(abs(angle)):.0f}° to the truck.")
    if dock is not None:
        dock = _rows(dock, "A dock is a place and a direction.")
        if len(dock) != 3:
            raise ValueError("A dock is a place and a direction.")
        dock = tuple(D.number(v, "A dock is a place and a direction.") for v in dock)
        if math.hypot(dock[0] - x, dock[1] - y) > 10.0 * FAR:
            raise ValueError(f"The dock is too far away: drive to within {FAR:.0f} m of it first.")
    else:
        way = D.clean_points(way)
        if len(way) < 2:
            raise ValueError("The way for the trailer's rear needs two points.")
    gain = rig.gains()
    cost, got = _try(rig, state, angle, dock, way, first, gain)
    if got is not None and got.ok:
        return _said(rig, got, first)
    if first > 0.0:
        return Backing(False, "It cannot be done like this: start further from the dock, or make the bend wider.")
    why = _too_tight(rig, way)
    if why is None:
        for more in AHEAD:
            c, q = _try(rig, state, angle, dock, way, more, gain)
            if q is not None and q.ok:
                return Backing(False, f"It cannot be done from here: start {D.length_text(more)} further back (drive the truck {D.length_text(more)} straight "
                                      f"ahead first).", ahead=more, way=q.way)
        why = ("No way was found from here: bring the truck and its trailer more in line with the dock and further away from it first." if way is None else
               "It cannot follow that way with this truck: make its bends wider, or start further back and more in line with it.")
    return Backing(False, why, way=None if got is None else got.way, miss=(math.inf, math.inf) if got is None else got.miss)


def _too_tight(rig: _Rig, way) -> str | None:
    """A drawn way with a bend no start can help."""
    if way is None:
        return None
    cv = D.Curve(way, None, None, False, STEP)
    h = float(cv.heading(0.0)) + math.pi
    S, _xy, _h, k, _p = _from_rear(rig, way, 0.0, 0.0, h)
    lo, hi = 0.0, 1.0 / max(rig.L, 0.5) * 20.0
    for _ in range(50):                                           # the tightest bend of the trailer the truck can keep up
        q = 0.5 * (lo + hi)
        be = float(rig.angle_of(q))
        lo, hi = (q, hi) if be < 0.98 * rig.most and float(rig.bend_of(be)) < rig.kmax else (lo, q)
    m = min(int(round(1.0 / STEP)), len(k))                       # over a metre: a kink of a hand's width is steered over
    k = np.convolve(k, np.ones(m) / m, "same")
    i = int(np.argmax(np.abs(k)))
    if abs(k[i]) <= lo * 1.10:
        return None
    r = 1.0 / abs(float(k[i]))
    if r < 0.5:
        return f"It cannot follow that way: {D.length_text(float(S[i]))} along it is a corner no trailer goes round. Make the bend wider."
    return (f"It cannot follow that way: {D.length_text(float(S[i]))} along it the trailer would have to go round {D.length_text(r)} radius, the "
            f"tightest this truck can push it is {D.length_text(math.ceil(10.0 / lo) / 10.0)}. Make the bend wider.")


def _said(rig: _Rig, b: Backing, first: float) -> Backing:
    b.drive, report = drive_fit.fit(b.samples, rig.model)
    b.why = f"The trailer's rear stands within {D.length_text(math.ceil(b.miss[0] * 100.0) / 100.0)} of the dock, turned {math.degrees(b.miss[1]):.1f}°."
    if first > 0.0:
        b.why = f"{D.length_text(first)} ahead first, then back. " + b.why
    return b
