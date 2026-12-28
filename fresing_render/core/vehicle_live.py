"""A vehicle on its wheels while somebody drives it (task 0916b): the ride, the steering and the rolling of the picture that is shown now.
No Blender.

Build knows the whole way before it works anything out (``core/vehicle_ride.solve``, ``core/vehicle_roll.rolled``); here the next moment is not
known yet. The sums are the same ones – the same masses and springs (``Body``, ``run``), the same wheels laid on the same ground (``rest``,
``_climbs``, ``_places``, ``_stand``), the same rolling (``turned``) – carried on from picture to picture. Two things differ:

* **the carrying plane.** Build smooths it over the ground before *and* behind; here it swings after the ground where the wheels will be a
  moment later. The picture stays the same: the plane's own speeding up is counted on the springs, so plane + springs are one vehicle on the
  real ground whatever plane is taken (measured: ``tests/test_vehicle_live.py``);
* **what stands in the way.** How high it has to climb ahead (``_climbs``) is looked up a short way along the bend it drives now.

``LiveRide`` = the body and each wheel's height, ``LiveRoll`` = how far each wheel has turned: worked out from film picture to film picture as
Build does, plus the piece since the last one, so a long drive does not add up a difference. ``mark`` / ``back_to`` take either back to an
earlier moment (Backspace).
"""

from __future__ import annotations

import math

import numpy as np

from . import drive_car as DC
from . import drive_fit
from . import vehicle_ground as VG
from . import vehicle_ride as R
from . import vehicle_rig as V
from . import vehicle_roll as VL
from . import vehicle_tyres as VT

DT = R.STEP
SWING = math.sqrt(2.0) / R.PLANE_S   # rad/s: the carrying plane swings after the ground as smoothly as Build's
LATE = 2.0 / SWING                # s that takes it: so far ahead of the wheels it looks at the ground
AHEAD = 0.75                      # m: so far ahead it looks for what it has to climb
EVERY = 0.05                      # m between two looks ahead
AGAIN = 0.4                       # m it goes before it looks again whether the ground ahead is steep, and whether its tiles are there
ROUGH = 0.005                     # m the ground ahead bends within two looks: the film's pictures between two moments are worked out as well
STEEP = 0.9                       # m per m: ground ahead that is nowhere steeper needs no such look
SOON = 1.2                        # s of way whose ground is laid ahead
ASKEW = math.radians(3.0)         # a kept stop's crab angle fits the drive round it within this


class LiveRide:
    """The ride of ``spec`` over ``ground`` (``height(x, y, z)``; a ``Growing`` one is laid as it goes). ``at`` = where on the vehicle the point
    is that follows the way (``x``, ``y``, ``heading``), ``z`` = the way's height there. ``walls``: as ``solve`` has them – its tyres squash."""

    def __init__(self, spec: dict, ground, feel: R.Feel | None = None, kind: str = "", limits: dict | None = None, at: float = 0.0,
                 walls: dict | None = None):
        self.spec, self.ground, self.at = spec, ground, float(at)
        b = self.body = R.Body(spec, feel or R.feel_of(spec), kind, limits)
        self.wheels = b.wheels
        self.A, self.pin = R._plane_of(b)
        self.line = V.turn_line(spec)
        self.most = max(abs(V.curve_of(spec, V.largest_steer(spec))), 1e-6)
        self.wx, self.wy = np.array([w.x for w in self.wheels]), np.array([w.y for w in self.wheels])
        self.wr = np.array([w.r for w in self.wheels])
        self.steered = np.array([w.steered for w in self.wheels])
        self.sizes = R._sizes(b)
        self.far = float(np.hypot(self.wx - self.at, self.wy).max())
        self.reach = float(max(w.r + w.w / 2 for w in self.wheels)) + VG.CELL + AGAIN
        w2 = SWING * SWING                                             # the plane: one step of DT, the pull held during it
        self.squash = VT.still(b.sink, list(walls.values()), VT.pressure_of(spec)) if walls and VT.pressure_of(spec) != VT.ROUND else 0.0
        self.swing = np.array([[1.0 - w2 * DT * DT / 2, DT - SWING * DT * DT], [-w2 * DT, 1.0 - 2.0 * SWING * DT]])
        self.t = None

    # -------------------------------------------------------------------------------------------- where its wheels stand

    def _wheels(self, x, y, h, bend, raw) -> tuple:
        """(cx, cy, the way each looks (wheels, n), its height as the plane has it, which way up is, the plane's slope to the left)."""
        x, y, h = (np.atleast_1d(np.asarray(v, float)) for v in (x, y, h))
        c, s = np.cos(h), np.sin(h)
        p = _slopes(raw)
        fx, fy = 1.0 / math.sqrt(1.0 + p[1] ** 2), 1.0 / math.sqrt(1.0 + p[2] ** 2)
        ax, ay = ((self.wx - self.at) * fx)[:, None], (self.wy * fy)[:, None]
        cx, cy = x + c * ax - s * ay, y + s * ax + c * ay
        turn = np.arctan2(bend * (self.wx - self.line), 1.0 - bend * self.wy) * self.steered
        up = R._up(c, s, np.broadcast_to(p[:, None], (3, len(x))))
        x0, y0, h0 = self.on                                           # (elsewhere on its way: as the plane goes on)
        c, s = math.cos(h0), math.sin(h0)
        far = p[1] * (c * (x - x0) + s * (y - y0)) + p[2] * (c * (y - y0) - s * (x - x0))
        return cx, cy, h + turn[:, None], (self.A @ raw)[:, None] + far, up, p[2]

    def _looks(self, x, y, h, bend, raw) -> tuple:
        """((wheels, n) how high the ground lifts each wheel, cx, cy)."""
        cx, cy, hw, z, up, bank = self._wheels(x, y, h, bend, raw)
        out = np.empty_like(cx)
        for on in self.sizes:
            w = self.wheels[on[0]]
            out[on] = (VG.rest(self.ground, cx[on] + w.r * up[0], cy[on] + w.r * up[1], hw[on], z[on], w.r, w.w, bank)
                       .reshape(len(on), -1) - w.r * up[2])
        return out, cx, cy

    def _lay(self, x, y, h, bend, raw, ahead) -> None:
        """The ground's tiles under the wheels where they are and come to at once, and a few of those further on (``ahead``)."""
        lay = getattr(self.ground, "missing", None)
        if lay is None:
            return
        r = self.reach
        dx, dy = np.array([-r, 0.0, r, -r, 0.0, r, -r, 0.0, r]), np.repeat([-r, 0.0, r], 3)
        cx, cy, _h, z, _u, _b = self._wheels(x, y, h, bend, raw)
        self.ground.need((cx[..., None] + dx).ravel(), (cy[..., None] + dy).ravel(), np.repeat(z.ravel(), 9))
        if ahead is not None:
            cx, cy, _h, z, _u, _b = self._wheels(*ahead, bend, raw)
            code, z = lay((cx.T[..., None] + dx).ravel(), (cy.T[..., None] + dy).ravel(), np.repeat(z.T.ravel(), 9))
            self.ground.lay(code[:self.tiles], z[:self.tiles])

    tiles = 3                                                          # laid ahead at once at most

    def _look_out(self, u, v, r, x, y, h, bend, raw, fast: float) -> None:
        """Every ``AGAIN`` m, and when it turns its wheels or goes the other way: are the tiles there, is the ground ahead steep?"""
        head = np.array([u, v, r * self.far]) / fast
        if self.clear > 0.0 and abs(bend - self.clear_bend) * AHEAD < 0.02 and np.abs(head - self.clear_way).max() < 0.05:
            return
        s = np.array([0.0, 0.25, 0.5, 0.75, 1.0]) * (AHEAD + AGAIN + LATE * fast) / fast
        now = _along(x, y, h, u, v, r, s)
        self._lay(*now, bend, raw, _along(x, y, h, u, v, r, np.linspace(0.3, SOON, 4)))
        self.clear, self.clear_bend, self.clear_way = AGAIN, bend, head
        n = int((AHEAD + AGAIN) / EVERY)
        cx, cy, hw, z, _up, _b = self._wheels(*_along(x, y, h, u, v, r, np.arange(n + 1) * EVERY / fast), bend, raw)
        d = np.linspace(-1.0, 1.0, 9)[:, None] * self.wr[:, None, None]      # (a coarse look: is anything steep there?)
        q = self.ground.height(cx[:, None] + d * np.cos(hw)[:, None], cy[:, None] + d * np.sin(hw)[:, None], z[:, None])
        d = np.diff(q, axis=2)
        self.steep = bool((np.abs(d) >= STEEP * EVERY).any())
        self.rough = bool((np.abs(np.diff(d, axis=2)) >= ROUGH).any())

    # -------------------------------------------------------------------------------------------- the drive

    def start(self, t: float, x: float, y: float, h: float, z: float, bend: float = 0.0, along: float = 0.0, across: float = 0.0,
              state=None, lean=(0.0, 0.0)) -> None:
        """It stands (or is) here at ``t``, at rest on its springs, or with the springs' ``state`` of an earlier ride. ``lean``: how much
        its front and its left go up per metre as it stands (a long vehicle on a steep hill looks for its ground there)."""
        self.t = self.done = float(t)
        self.on = np.array([x, y, h], float)                           # where the carrying plane is meant for
        self.pose = np.array([x, y, h], float)
        self.vel, self.acc, self.bend = np.zeros(3), np.array([along, across], float), self._bend(bend)
        self.clear, self.steep, self.rough = 0.0, False, False
        raw = np.array([z, *lean], float)
        for _ in range(3):
            self._lay(x, y, h, self.bend, raw, None)
            lift, _cx, _cy = self._looks(x, y, h, self.bend, raw)
            raw = self.pin @ lift[:, 0]
        self.raw, self.speed, self.want = raw, np.zeros(3), raw.copy()
        self.real = self.lift = lift[:, 0]
        self.extra = np.zeros(len(self.wheels))
        self.lift_t = self.t
        p = _slopes(raw)
        fx, fy = 1.0 / np.sqrt(1.0 + p[1:] ** 2)
        Q, _hill = R._forces(self.body, self.A, p[:, None], np.array([fx]), np.array([fy]), np.array([along]), np.array([across]))
        road = np.repeat((self.lift - self.A @ raw)[None], 2, 0)
        got = R.run(self.body, np.repeat(Q, 2, 0), road, DT, None if state is None else np.asarray(state, float))
        self.X = got[0][0]
        self.load = got[2][0]
        self._show()

    def _bend(self, bend: float) -> float:
        return min(max(float(bend), -self.most), self.most)

    def go(self, t: float, x: float, y: float, h: float, u: float, v: float, r: float, bend: float, along: float, across: float) -> None:
        """On to the moment ``t``: it is at (x, y, h) now, goes ``u`` ahead, ``v`` left, turns ``r``, along a bend ``bend`` (1 / m), and speeds up
        ``along`` and ``across`` itself (m/s²)."""
        t0, p0 = self.t, self.pose
        gap = t - t0
        if gap <= 0.0:
            return
        p1 = np.array([x, y, h], float)
        self.vel, bend = np.array([u, v, r], float), self._bend(bend)
        raw, self.on = self.raw, p1
        fast = math.hypot(u, v) + abs(r) * self.far
        moved = float(np.hypot(*(p1 - p0)[:2]) + abs(p1[2] - p0[2]) * self.far)
        self.clear -= moved
        if fast > R.STANDS:
            self._look_out(u, v, r, x, y, h, bend, raw, fast)
        # ---- how high the ground lifts the wheels on the way here, and what they have to climb ahead of it
        want = self.want                                               # (what the plane swings after: the ground they will stand on soon)
        if moved > 1e-6 or fast > R.STANDS or bend != self.bend:
            n = max(int(math.ceil(moved / R.LOOK)), 1)
            e = np.arange(1, n + 1) / n
            way = p0[:, None] + (p1 - p0)[:, None] * np.r_[e, 1.0]
            way[:, -1] = np.concatenate(_along(x, y, h, u, v, r, np.array([LATE])))
            real, cx, cy = self._looks(*way, bend, raw)
            want = self.pin @ real[:, -1]
            real, cx, cy = real[:, :-1], cx[:, :-1], cy[:, :-1]
            if not self.steep or fast <= R.STANDS:
                lift = R._climbs(real, cx, cy) if n > 1 else real
            else:
                more = self._looks(*_along(x, y, h, u, v, r, np.arange(1, int(AHEAD / EVERY) + 1) * EVERY / fast), bend, raw)
                lift = R._climbs(*(np.concatenate([a, b], 1) for a, b in zip((real, cx, cy), more)))[:, :n]
            # (what it sees only now - it turned its wheels, it starts off again - does not throw it up)
            most = R.climbed(self.extra[:, None], fast, gap * e)
            lift = np.minimum(lift, real + most)
            times = np.r_[self.lift_t, t0 + gap * e]
            lifts = np.concatenate([self.lift[:, None], lift], 1)
            self.real, self.lift, self.extra = real[:, -1], lift[:, -1], lift[:, -1] - real[:, -1]
        else:
            times, lifts = np.array([self.lift_t, t]), np.stack([self.lift, self.lift], 1)
        self.lift_t = t
        # ---- the springs, up to the last whole step before now
        n = int((t - self.done) / DT + 1e-6)
        if n > 0:
            at = self.done + DT * np.arange(n + 1)
            road = _between(times, lifts, at)
            raws, acc = self._plane(_between(np.array([t0, t]), np.stack([self.want, want], 1), at), n)
            p = _slopes(raws[:, :n])
            fx, fy = 1.0 / np.sqrt(1.0 + p[1] ** 2), 1.0 / np.sqrt(1.0 + p[2] ** 2)
            Q, _hill = R._forces(self.body, self.A, p, fx, fy, np.full(n, float(along)), np.full(n, float(across)), acc)
            left = (road - self.A @ raws).T
            _rows, self.X, load = R.run(self.body, Q, left[:n], DT, self.X, moves=np.diff(left, axis=0) / DT)
            self.load, self.done = load[-1], self.done + n * DT
        self.want = want
        self.t, self.pose, self.bend = float(t), p1, bend
        self.acc[:] = along, across
        self._show()

    def _plane(self, want, n: int) -> tuple:
        """The carrying plane over ``n`` steps towards ``want`` (3, n + 1): ((3, n + 1) its places, (3, n) how it speeds up)."""
        out, acc = np.empty((3, n + 1)), np.empty((3, n))
        a, b = self.raw, self.speed
        for i in range(n):
            out[:, i] = a
            q = acc[:, i] = SWING * SWING * (want[:, i] - a) - 2.0 * SWING * b
            a, b = a + b * DT + q * (DT * DT / 2), b + q * DT
        out[:, n] = a
        self.raw, self.speed = a, b
        return out, acc

    def _show(self) -> None:
        """``place`` (4, 4) of the vehicle's frame and ``travel`` (wheels,) now."""
        b, late = self.body, self.t - self.done
        raw = self.raw + self.speed * late
        q = self.X[:b.n] + self.X[b.n:] * late
        p = _slopes(raw)
        x, y, h = self.pose
        place = R._places(b, self.at, [np.array([v]) for v in (x, y, h, *p)], q[None])
        travel = np.clip(((b.JW - b.JB) @ q), *np.array([w.travel for w in self.wheels]).T)[:, None]
        _cx, _cy, hw, z, _up, _bank = self._wheels(x, y, h, self.bend, raw)
        off = (b.JW @ q - (self.lift - self.A @ raw))[:, None]
        R._stand(b, self.spec, self.ground, place, travel, off, hw, z)
        self.place, self.travel = place[0], travel[:, 0]
        self.place[:3, 3] -= self.place[:3, 2] * self.squash

    # -------------------------------------------------------------------------------------------- back

    KEPT = ("t", "done", "on", "pose", "vel", "acc", "bend", "raw", "speed", "want", "real", "lift", "extra", "lift_t", "X", "load", "place", "travel")

    def mark(self) -> tuple:
        return tuple(np.copy(v) if isinstance(v, np.ndarray) else v for v in (getattr(self, k) for k in self.KEPT))

    def back_to(self, mark: tuple) -> None:
        for k, v in zip(self.KEPT, mark):
            setattr(self, k, np.copy(v) if isinstance(v, np.ndarray) else v)
        self.clear = 0.0


class LiveRoll:
    """How far each wheel of ``keys`` (roll joints of ``plan``) has turned, rad, + = forward."""

    def __init__(self, plan: list, keys: list, radii: list):
        by = {j.key: j for j in plan}
        self.keys, self.r = list(keys), np.asarray(radii, float)
        self.at = np.array([np.asarray(by[k].at, float) for k in keys]).reshape(-1, 3)
        self.axis = np.array([V.unit(by[k].axis) for k in keys]).reshape(-1, 3)
        need, todo = set(), [by[k].base for k in keys]                 # (only what carries a wheel)
        while todo:
            k = todo.pop()
            if k and k not in need:
                need.add(k)
                todo.append(by[k].base)
        chain = [j for j in plan if j.key in need]
        self.moving = VL.Moving(chain)
        self.base = np.array([self.moving.index[by[k].base] if by[k].base else len(chain) for k in keys], int)

    def start(self, place, values: dict, turned=None) -> None:
        self.turned = np.zeros(len(self.keys)) if turned is None else np.array(turned, float)
        self.last = self.turned.copy()
        self.was = self.now = np.array(place, float), {k: float(v) for k, v in values.items()}

    def go(self, place, values: dict, shares=()) -> np.ndarray:
        """On to ``place`` and ``values``, since the last call. ``shares`` (0 … 1): where on the way here the film's pictures were."""
        if not len(self.keys):
            return self.turned
        place = np.array(place, float)
        now = {k: float(v) for k, v in values.items()}
        old_p, old = self.now
        P = [self.was[0], *(old_p + (place - old_p) * e for e in shares), place]
        rows = [self.was[1], *({k: old.get(k, v) + (v - old.get(k, v)) * e for k, v in now.items()} for e in shares), now]
        every = {k: np.array([q.get(k, 0.0) for q in rows]) for k in now}
        B = self.moving.places(every, len(P))[self.base]
        q = VL.turned(np.stack(P)[None], B, self.at, self.axis, self.r)
        if len(shares):
            self.last = self.last + q[:, :-1].sum(1)
            self.was = P[-2], rows[-2]
        self.turned, self.now = self.last + q[:, -1], (place, now)
        return self.turned

    def mark(self) -> tuple:
        return self.turned, self.last, self.was, self.now              # (nothing writes into them)

    def back_to(self, mark: tuple) -> None:
        self.turned, self.last, self.was, self.now = mark


def _slopes(raw) -> np.ndarray:
    """A plane's height and rise per metre along itself -> its height and rise per metre on the map."""
    raw = np.asarray(raw, float)
    e = np.clip(raw[1:], -0.98, 0.98)
    return np.concatenate([raw[:1], e / np.sqrt(1.0 - e * e)])


def _along(x, y, h, u, v, r, s) -> tuple:
    """Where it is ``s`` seconds on when it goes on as now."""
    a = r * s
    sin = np.where(np.abs(a) > 1e-6, np.sin(a) / np.where(np.abs(a) > 1e-6, a, 1.0), 1.0) * s
    cos = np.where(np.abs(a) > 1e-6, (1.0 - np.cos(a)) / np.where(np.abs(a) > 1e-6, a, 1.0), 0.0) * s
    dx, dy = u * sin - v * cos, u * cos + v * sin
    c, q = math.cos(h), math.sin(h)
    return x + c * dx - q * dy, y + q * dx + c * dy, h + a


def _between(times, rows, at) -> np.ndarray:
    """``rows`` (m, k) at ``times`` (k,), straight between them, at ``at``."""
    i = np.clip(np.searchsorted(times, at, side="right") - 1, 0, len(times) - 2)
    d = times[i + 1] - times[i]
    f = np.clip(np.where(d > 0.0, (at - times[i]) / np.where(d > 0.0, d, 1.0), 1.0), 0.0, 1.0)
    return rows[:, i] + (rows[:, i + 1] - rows[:, i]) * f


# ------------------------------------------------------------------------------- wheels turned over while it stands
#
# A path does not say how the wheels of a standing vehicle are turned: Build turns them over evenly until it goes on. Somebody at the
# wheel does it when they like, so a take keeps it: ``Drive.extra["stands"]`` = per stop in which they were turned, [[s, bend 1/m, crab rad] …].

def chase(bend: float, crab: float, u: float, v: float, r: float, dt: float, model) -> tuple:
    """How the wheels of ``model`` stand ``dt`` s on, on a vehicle that is driven as something without wheels of its own (it glides, it floats):
    they turn after the way as fast as they can and stay as they are at a stop."""
    speed = math.hypot(u, v)
    if speed <= DC.STANDS:
        return bend, crab
    sign = -1.0 if u < 0.0 else 1.0
    kmax, most = getattr(model, "kmax", math.inf), 2.5 * getattr(model, "rate", 0.0) * dt
    want = min(max(r / (sign * speed), -kmax), kmax)
    bend = min(max(want, bend - most), bend + most) if most else want
    side = math.atan2(sign * v, sign * u)
    if getattr(model, "crab_max", 0.0):
        most = 2.5 * model.crab_max / model.spec.crab_time * dt
        side = min(max(side, crab - most), crab + most)
    return bend, side


def chased(track, model) -> tuple:
    """(bend, crab) of ``chase`` at every row of a track."""
    n = len(track)
    bend, crab, b, c = np.zeros(n), np.zeros(n), 0.0, 0.0
    for i in range(n):
        dt = float(track.t[i] - track.t[i - 1]) if i else 0.0
        b, c = bend[i], crab[i] = chase(b, c, float(track.u[i]), float(track.v[i]), float(track.r[i]), dt, model)
    return bend, crab


def stands(rows, still: float = DC.STANDS) -> list:
    """The stops of a take in which the wheels were turned over. ``rows`` (n, 4): s, speed, bend, crab at every moment."""
    a = np.asarray(rows, float).reshape(-1, 4)
    out = []
    for i, j in _runs(np.abs(a[:, 1]) <= still):
        q = a[max(i - 1, 0):min(j + 1, len(a))][:, [0, 2, 3]]          # (from the last moment it rolled to the next one)
        if len(q) < 2 or np.ptp(q[:, 1]) < 1e-5 and np.ptp(q[:, 2]) < 1e-5:
            continue
        keep = np.union1d(drive_fit.lines(q[:, 0], q[:, 1], 1e-4), drive_fit.lines(q[:, 0], q[:, 2], 1e-3)).astype(int)
        out.append([[round(float(t), 3), round(float(b), 5), round(float(c), 4)] for t, b, c in q[keep]])
    return out


def _runs(on) -> list:
    """[(first, after the last)] of the rows that are on."""
    e = np.diff(np.r_[0, np.asarray(on, np.int8), 0])
    return list(zip(np.nonzero(e == 1)[0].tolist(), np.nonzero(e == -1)[0].tolist()))


def stands_of(extra) -> list:
    """Those of ``Drive.extra`` that can be read, as arrays (n, 3), in the order of time."""
    got = extra.get("stands") if isinstance(extra, dict) else None
    out = []
    for r in got if isinstance(got, list) else ():
        try:
            a = np.array(r, float)
        except (TypeError, ValueError):
            continue
        if a.ndim == 2 and a.shape[1] == 3 and len(a) > 1 and np.isfinite(a).all() and (np.diff(a[:, 0]) >= 0.0).all():
            out.append(a)
    return sorted(out, key=lambda a: a[0, 0])


def stood(extra, t, speed, bend, crab, most: float, still: float = DC.STANDS) -> tuple:
    """``bend`` and ``crab`` of a drive at the times ``t`` with the stops as they were driven. A stop whose ends are not how the wheels stand
    before and after it any more (the path was edited: within a tenth of the lock ``most``) is left to Build. ``crab`` None: only the bend is asked for."""
    kept = stands_of(extra)
    if not kept or not len(t):
        return bend, crab
    asked = crab
    bend, crab = np.array(bend, float), np.zeros(len(t)) if crab is None else np.array(crab, float)
    t = np.asarray(t, float) - float(t[0])
    for i, j in _runs(np.abs(speed) <= still):
        for a in kept:
            if a[-1, 0] < t[i] or a[0, 0] > t[j - 1]:
                continue
            near = [abs(np.interp(t[k], a[:, 0], a[:, 1]) - bend[k]) <= 0.1 * most
                    and (asked is None or abs(np.interp(t[k], a[:, 0], a[:, 2]) - crab[k]) <= ASKEW)
                    for k in (i - 1, j) if 0 <= k < len(t)]
            if all(near):
                bend[i:j], crab[i:j] = np.interp(t[i:j], a[:, 0], a[:, 1]), np.interp(t[i:j], a[:, 0], a[:, 2])
            break
    return bend, crab


def stands_spliced(old, new, t0: float, taken: float, shift: float | None) -> list:
    """A drive with a stretch driven again (``drive_take.spliced``): the stops before ``t0``, the take's, and – back on the old path – the old ones
    after it, ``shift`` s later."""
    a = [q.tolist() for q in stands_of({"stands": old}) if q[-1, 0] <= t0 + 0.05]
    b = [(q + (t0, 0.0, 0.0)).tolist() for q in stands_of({"stands": new})]
    c = [] if shift is None else [(q + (shift, 0.0, 0.0)).tolist() for q in stands_of({"stands": old}) if q[0, 0] + shift >= t0 + taken - 0.05]
    return [[[round(t, 3), round(k, 5), round(w, 4)] for t, k, w in q] for q in a + b + c]
