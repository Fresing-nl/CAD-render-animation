"""How a modular transporter drives (task 0889c; no Blender): every wheel pair is steered by itself.

* **Programs** (``PROGRAMS``, a piece's ``extra["program"]``): how the bed looks while its middle goes along the path. ``Transporter`` is the
  model the drive tool plans with; ``prepared`` turns programs into headings and gives the wheels time to turn over **before** it drives off.
* **Wheels** (``steer``): from where the bed really is at every frame. The axle stands a little beside its turntable's axis, so a pair does not
  simply point along its way: ``steer`` finds the one motion in which the axle's middle never slides (a tractrix, exact between two frames).
* **Two under one long load**: ``behind`` (``core/heavy_pair.py``).

It looks right; it is no transport plan (``spmt.SAID``). Metres, seconds, radians; body: x forward, y left, from the middle of the lines. The bed's
height is ``core/heavy_bed.py``'s. Hand-over note: ``tasks/0889/DRIVE-API.md``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import drive as D
from . import drive_models
from .drive_controls import Axis, Controls
from .vehicles import spmt

KIND = "spmt"
SLEW = math.radians(12.0)               # how fast a pair turns under the load (an estimate: no sheet says it)
SOFT = 1.65                             # it starts and stops turning softly: at most this much faster than on average
SETTLE = 0.6                            # s it waits after its wheels have turned over
CROSS = math.radians(110.0)             # as far as the wheels of the other one under the same load turn over before and after both turn as one
BACK = math.radians(20.0)               # … where it stops and goes back
FAR = math.radians(135.0)               # how far a pair turns each way
TOP = 1.4                               # m/s: about 5 km/h with little on it …
FULL = 0.28                             # … and 1 km/h with all it can carry
ACC, DEC, SIDE = 0.12, 0.20, 0.25       # m/s²: how gently it starts, stops and goes round a bend
NEAR = 1.5                              # m: a pair this close to the point it goes round has to swing right round
SMALL = 1e-5                            # m between two frames: less is standing still

# id -> (label, what it does)
PROGRAMS = {
    "along": ("All lines steer", "The front and rear lines steer opposite ways: it goes round the bends of the path like a snake, the tightest way"),
    "held": ("Rear lines straight", "The lines at its trailing end stay straight, the others steer: it takes a bend as a truck does, its end swings less"),
    "crab": ("Crab", "It keeps looking the same way: all wheels stand slanting, alike"),
    "side_l": ("Sideways to the left", "It goes along the path with its left side ahead"),
    "side_r": ("Sideways to the right", "It goes along the path with its right side ahead"),
    "point": ("Round a point", "It keeps the angle to the path it starts with: on an arc it goes round the arc's middle, whichever side looks there"),
}


def top_with(share: float) -> float:
    """The most speed (m/s) with this share (0 … 1) of what it can carry on it."""
    return TOP + (FULL - TOP) * min(max(float(share), 0.0), 1.0)


def program(piece) -> str:
    p = piece.extra.get("program") if isinstance(piece.extra, dict) else None
    return p if p in PROGRAMS else "along"


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


# ------------------------------------------------------------------------------------------------- the model

class Transporter(D.Model):
    """``places`` = (m, 2) the turntables from the middle, ``sides`` = 1 left, -1 right of its own bed."""

    kind, name, follows = KIND, "transporter", "exact"

    def __init__(self, places=((3, .7), (3, -.7), (-3, .7), (-3, -.7)), sides=None, type_="normal", height=None, close=False, top=TOP, slew=SLEW, start=None, apart=0.0):
        self.places = np.asarray(places, float).reshape(-1, 2)
        self.sides = np.asarray(sides if sides is not None else np.where(self.places[:, 1] >= 0, 1, -1), int)
        self.t = spmt.TYPES[type_]
        self.height = self.t.mid if height is None else float(height)
        self.close, self.top, self.slew = bool(close), float(top), float(slew)
        self.start_angles = np.zeros(len(self.places)) if start is None else np.asarray(start, float)
        self.half = max(float(np.abs(self.places[:, 0]).max()), .7)
        self.reach = max(float(np.hypot(*self.places.T).max()), 1.0)
        self.apart = float(apart)                                   # m to the farthest one that goes along with it: where both turn as one, that one goes a long way round
        self.length = 2 * self.half + self.t.spacing
        self.axes = {"go": Axis("pedal"), "steer": Axis("return", 1.2, 1.6), "side": Axis("return", 1.0, 1.4), "spin": Axis("return", 1.0, 1.4)}
        self.said: list = []
        self.end_angles = self.start_angles                         # how the pairs stand after the drive ``prepared`` saw last

    def limits(self, u: float = 0.0) -> D.Limits:
        return D.Limits(r_min=0.0, yaw_max=TOP / self.reach, steer_rate=0.0, acc=ACC, dec=DEC, u_max=self.top, u_reverse=self.top, v_side=self.top,
                        can_spin=True, a_lat=SIDE)

    @property
    def spin_most(self) -> float:
        """rad/s on the spot: the farthest wheel goes round, and the other one's too (it goes a long way round)."""
        return min(.5 * self.top, .45) / (self.reach + self.apart)

    # ---- driven by hand: the levers ask for a movement of the bed, which follows softly
    def step(self, s: D.State, c: Controls, dt: float, env=D.CALM) -> D.State:
        most, k = self.spin_most, .35 if c.fine else 1.0
        u1, v1 = (0.0, 0.0) if c.stop else (c.go * self.top * k, c.side * self.top * k)
        r1 = 0.0 if c.stop else max(-1.0, min(1.0, c.spin)) * most + max(-1.0, min(1.0, c.steer)) * u1 / (1.2 * self.half)
        r1 = max(-2 * most, min(2 * most, r1))
        a = (DEC if c.stop else ACC) * 2.0 * dt
        du, dv, dr = u1 - s.u, v1 - s.v, (r1 - s.r) * self.half
        big = math.sqrt(du * du + dv * dv + dr * dr)
        f = 1.0 if big <= a else a / big
        u, v, r = s.u + du * f, s.v + dv * f, s.r + dr * f / self.half
        h = s.heading + .5 * r * dt
        return D.State(s.x + (u * math.cos(h) - v * math.sin(h)) * dt, s.y + (u * math.sin(h) + v * math.cos(h)) * dt, s.heading + r * dt, u, v, r, s.t + dt, {})

    # ---- what the planner asks
    def ways(self, cv, h) -> np.ndarray:
        """(points of the curve, pairs): which way every turntable goes, in the body's frame, for the headings ``h``."""
        ss = cv.ss
        turn = np.gradient(h, ss) if len(ss) > 1 else np.zeros(len(ss))
        c, s = np.cos(cv.dir - h)[:, None], np.sin(cv.dir - h)[:, None]
        vx, vy = c - turn[:, None] * self.places[None, :, 1], s + turn[:, None] * self.places[None, :, 0]
        a = np.arctan2(vy, vx)
        return np.unwrap(a, axis=0) if len(a) > 1 else a

    def way_speed(self, p, cv, h) -> np.ndarray:
        """The most speed at every point of the curve: no pair turns faster than it can, no wheel rolls faster than the top speed
        (without a load: with one the middle is slow, a wheel on the outside may be quicker)."""
        ss = cv.ss
        if len(ss) < 3 or ss[-1] <= 0:
            return np.full(len(ss), self.top)
        a, over = self.ways(cv, h), .35
        lo, hi = np.maximum(ss - over, 0.0), np.minimum(ss + over, ss[-1])
        rate = np.zeros(len(ss))
        for i in range(a.shape[1]):
            rate = np.maximum(rate, np.abs(np.interp(hi, ss, a[:, i]) - np.interp(lo, ss, a[:, i])))
        rate /= np.maximum(hi - lo, 1e-9)
        turn = np.abs(np.gradient(h, ss))
        reach = self.reach + (self.apart / .7 if program(p) in ("side_l", "side_r", "point") else 0.0)
        return np.minimum(.8 * self.slew / np.maximum(rate, 1e-9), max(self.top, TOP) / np.maximum(1.0 + turn * reach * .7, 1.0))

    def prepared(self, drive: D.Drive) -> D.Drive:
        """The drive as it is planned: every drawn piece with the headings of its program, and before a piece the time its wheels need to turn
        over. Pieces driven by hand stay as they were driven."""
        self.said = []
        out, number, h = [], [], None if drive.heading is None else float(drive.heading)
        before = None                                               # (does it follow its way, back?) of the piece before
        ang, cross = self.start_angles.copy(), False                # does the one that goes along with it stand with its wheels crosswise?
        for i, p in enumerate(drive.pieces):
            number += [max(i - 1, 0)] * (len(out) - len(number))        # (what the piece before was made into is the piece before's)
            if p.samples is not None:
                a = p.samples
                h = float(a[-1, D.COL["heading"]])
                got = self._from_samples(a, ang)
                ang = got if got is not None else ang
                out.append(p)
                continue
            if p.kind == "spin":
                k = p.heading_keys
                way = np.arctan2(self.places[:, 0], -self.places[:, 1])                       # to the left; to the right the wheels only roll backwards
                need = self.branch(ang, way[None, :], True)[0]
                over = max(float(np.abs(need - ang).max()), CROSS if self.apart else 0.0)     # (the other one goes sideways round it)
                self._room(need, f"Piece {i + 1}: turning on the spot")
                if k is not None and len(k):                        # as slow as its load and the other one need it
                    if k[0, 0] > 1e-9:
                        k = np.vstack([[0.0, 0.0], k])
                    long = np.maximum(np.diff(k[:, 0]), np.abs(np.diff(k[:, 1])) / self.spin_most)
                    if long.sum() > (k[-1, 0] - k[0, 0]) * 1.05:
                        self.said.append(f"Piece {i + 1}: turning takes {long.sum():.0f} s instead of {k[-1, 0] - k[0, 0]:.0f} s: " + ("the other transporter goes a long way round"
                                         if self.apart else "it cannot go round faster"))
                        t = np.r_[k[0, 0], k[0, 0] + np.cumsum(long)]
                        p = replace(p, heading_keys=np.column_stack([t, k[:, 1]]), seconds=max(float(p.seconds) - float(k[-1, 0]), 0.0) + float(t[-1]))
                out.append(self._waited(p, over))
                ang, cross = need, True
                h = (h or 0.0) + (float(k[-1, 1]) if k is not None and len(k) else 0.0)
                continue
            if p.kind != "drive":
                out.append(p)
                continue
            cv = D.curve_of(p, self)
            back = math.pi if p.reverse else 0.0
            if h is None:
                h = float(cv.dir[0]) + {"side_l": -math.pi / 2, "side_r": math.pi / 2}.get(program(p), back)
            ho = offsets(program(p), cv.dir, cv.ss, back, h, self.half)
            if program(p) == "along" and p.heading_keys is not None and len(p.heading_keys):
                ho = np.interp(cv.ss, cv.at_to_s(p.heading_keys[:, 0]), p.heading_keys[:, 1])
            off = _wrap(float(cv.dir[0] + back + ho[0]) - h)
            small = 1e-5 < abs(off) <= math.radians(2.0)
            if small:                                               # hardly beside it: it comes round over its first metres, not at once
                f = np.clip(cv.ss / max(min(max(8.0, self.half), float(cv.ss[-1])), 1e-9), 0.0, 1.0)
                ho = ho - off * (1.0 - f * f * (3 - 2 * f))
            if abs(_wrap(float(cv.dir[0] + back + ho[0]) - h)) > math.radians(2.0):           # the planner turns it on the spot first
                way = np.arctan2(self.places[:, 0], -self.places[:, 1])
                need = self.branch(ang, way[None, :], True)[0]
                turn = _wrap(float(cv.dir[0] + back + ho[0]) - h)
                out.append(self._waited(D.Piece(points=np.array([cv.xy[0]]), kind="spin", heading_keys=np.array([(0.0, 0.0), (abs(turn) / self.spin_most, turn)]),
                                                seconds=abs(turn) / self.spin_most), max(float(np.abs(need - ang).max()), CROSS if self.apart else 0.0)))
                self.said.append(f"It turns {abs(math.degrees(turn)):.0f}° on the spot before piece {i + 1}")
                self._room(need, "Turning on the spot")
                ang, cross = need, True
            H = cv.dir + back + ho
            w = self.ways(cv, H)
            got = self.branch(ang, w, bool(np.ptp(w[0]) > math.radians(100)))
            over = max(float(np.abs(got[0] - ang).max()), CROSS if self.apart and (cross or program(p) == "point") else 0.0)
            cross = program(p) == "point"
            goes = program(p) in ("along", "held"), bool(p.reverse)
            if before is not None and (goes[1] != before[1] or self.apart and goes != before):      # it stops there: the wheels come round a little
                over = max(over, BACK)
            before = goes
            self._tight(cv, H, got, i)
            self._room(got[0], f"Piece {i + 1}: at its start")
            self._room(got[int(np.argmax(np.ptp(got, axis=1)))], f"Piece {i + 1}: in its bend")
            q = replace(p, extra=dict(p.extra), heading_keys=np.column_stack([cv.s_to_at(cv.ss), ho]) if small or program(p) != "along" else p.heading_keys)
            out.append(self._waited(q, over))
            ang, h = got[-1], float(H[-1])
        self.end_angles = ang
        got = replace(drive, pieces=out)
        n = len(drive.pieces)
        got.numbers = [min(k, n - 1) for k in number] + [n - 1] * (len(out) - len(number))      # which of the user's pieces each one is
        return got

    def _tight(self, cv, h, angles, i: int) -> None:
        """Say where a bend is so tight that the point it turns round comes under its own wheels."""
        turn = np.gradient(h, cv.ss)[:, None]
        c, s = np.cos(cv.dir - h)[:, None], np.sin(cv.dir - h)[:, None]
        near = np.hypot(c - turn * self.places[:, 1], s + turn * self.places[:, 0]).min(1) < NEAR * np.abs(turn[:, 0])
        past = np.abs(angles).max(1) > FAR + math.radians(.5)
        if near.any() or past.any():
            at = D.length_text(float(cv.ss[int(np.argmax(near | past))]))
            self.said.append(f"Piece {i + 1}: at {at} the bend is so tight that it would turn round a point under its own wheels: make it wider, or let it turn on the spot there")

    def _waited(self, p, over: float):
        if over < math.radians(.5):
            return p
        return replace(p, wait=max(float(p.wait), SOFT * over / self.slew + SETTLE))

    def _from_samples(self, a, ang):
        x, y, h = (a[:, D.COL[k]] for k in ("x", "y", "heading"))
        go = np.hypot(np.diff(x), np.diff(y)) + np.abs(np.diff(h)) * self.half
        far = np.nonzero(go > 1e-4)[0]
        if not len(far):
            return None
        k = int(far[-1])
        c, s, d = math.cos(-h[k]), math.sin(-h[k]), h[k + 1] - h[k]
        dx, dy = x[k + 1] - x[k], y[k + 1] - y[k]
        u, v = c * dx - s * dy, s * dx + c * dy
        w = np.arctan2(v + d * self.places[:, 0], u - d * self.places[:, 1])
        return self.branch(ang, w[None, :], bool(np.ptp(w) > math.radians(100)))[-1]

    def branch(self, now, ways, each: bool) -> np.ndarray:
        return branch(now, ways, self.sides, each, self.close)

    def _room(self, angles, when: str) -> None:
        bad = meeting(self.t, self.height, self.places, np.degrees(angles))
        if bad is not None:
            a, b = sorted(bad)
            text = f"{when} the wheels of pairs {a + 1} and {b + 1} meet at this bed height"
            if text not in self.said:
                self.said.append(text)


def offsets(prog: str, way, ss, back: float, h0: float, half: float) -> np.ndarray:
    """The heading's angle off the way it goes, along a curve with directions ``way``: bed's heading = way + ``back`` (half a turn when it goes
    backwards) + this. ``h0`` = how it stands before; ``half`` = from its middle to its last line."""
    if prog == "crab":
        off = h0 - back - way
        return off - 2 * math.pi * round(float(off[0]) / (2 * math.pi))
    if prog == "side_l":
        return np.full(len(way), -math.pi / 2 - back)
    if prog == "side_r":
        return np.full(len(way), math.pi / 2 - back)
    if prog == "point":
        return np.full(len(way), float(_wrap(h0 - back - way[0])))
    if prog == "held":                                          # the trailing end follows as a trailer's axle does
        b = float(way[0]) + float(_wrap(h0 - back - way[0]))
        b = b if abs(b - way[0]) < math.radians(60) else float(way[0])
        out = [b]
        w, s = way.tolist(), np.asarray(ss, float).tolist()
        for i in range(1, len(w)):
            d, m = s[i] - s[i - 1], .5 * (w[i] + w[i - 1])
            q = .5 * _wrap(b - m)
            b = m + 2 * math.atan2(math.sin(q) * math.exp(-d / half), math.cos(q)) + (b - m - 2 * q)
            out.append(b)
        return np.array(out) - way
    return np.zeros(len(way))


def branch(now, ways, sides, each: bool, close: bool = False) -> np.ndarray:
    """A pair rolls as well forwards as backwards: which of the two it takes so that it turns least from ``now`` and stays within its 135 degrees
    all along ``ways`` (rows, pairs). ``each`` = every pair for itself (round a point under the bed); else all alike. -> ``ways`` shifted by whole
    or half turns."""
    ways = np.atleast_2d(np.asarray(ways, float))
    now = np.asarray(now, float)
    lo, hi = ways.min(0), ways.max(0)
    best, cost = None, None
    for k in range(-3, 4):
        a = k * math.pi
        c = np.abs(ways[0] + a - now) + 200.0 * np.maximum(np.maximum(hi + a - FAR, -FAR - lo - a), 0.0)
        # crosswise from straight it is as far to either side: arms outside (alone), all to the left (side by side)
        c = c + 1e-3 * np.abs(ways[0] + a - np.where(each and not close, sides, 1) * math.pi / 2)
        c = c if each else np.full(len(now), c.max())
        if best is None:
            best, cost = np.full(len(now), a), c.copy()
        else:
            m = c < cost - 1e-9
            best[m], cost[m] = a, c[m]
    if not each and cost.max() > 100.0:                         # alike they do not all stay within it: every pair for itself
        return branch(now, ways, sides, True, close)
    return ways + best


def meeting(t, height: float, places, degrees):
    """The first two pairs that stand in each other's way, or None."""
    P, a = np.asarray(places, float), np.asarray(degrees, float)
    if np.ptp(a) < 1e-6 and abs(a[0]) < 45:
        return None
    order = np.argsort(P[:, 0], kind="stable")
    for i, p in enumerate(order):
        for q in order[i + 1:]:
            if P[q, 0] - P[p, 0] > 2.4:
                break
            if spmt.touch(t, height, (*P[p], a[p]), (*P[q], a[q])):
                return int(p), int(q)
    return None


drive_models.register(KIND, lambda preset="": Transporter(), "Modular transporter", own=True)


# ------------------------------------------------------------------------------------------------- the wheels

@dataclass
class Wheels:
    turn: np.ndarray                    # (frames, pairs) radians from straight ahead, + = to the left, never jumping
    stretches: list = field(default_factory=list)       # (first frame, last frame, rolls forwards?) of every stretch without a stop
    quick: float = 0.0                  # the fastest a pair had to turn while it stood, rad/s


def turntables(x, y, h, places) -> np.ndarray:
    """(frames, pairs, 2) where the turntables are."""
    c, s = np.cos(h)[:, None], np.sin(h)[:, None]
    P = np.asarray(places, float)
    return np.stack([x[:, None] + c * P[:, 0] - s * P[:, 1], y[:, None] + s * P[:, 0] + c * P[:, 1]], -1)


def axles(T, h, turn, off) -> np.ndarray:
    """(frames, pairs, 2) the axles' middles: ``off`` metres from the turntable's axis along the way the pair points."""
    a = h[:, None] + turn
    return T + (np.asarray(off, float) * np.ones(a.shape))[..., None] * np.stack([np.cos(a), np.sin(a)], -1)


def _runs(T, h) -> list:
    """The stretches of frames [first, last] in which it goes on without a stop or a turn-back."""
    d = np.diff(T, axis=0)
    far = np.hypot(d[..., 0], d[..., 1])
    go = far.max(1) > SMALL if len(d) else np.zeros(0, bool)
    a = np.arctan2(d[..., 1], d[..., 0]) - (.5 * (h[1:] + h[:-1]))[:, None] if len(d) else np.zeros((0, T.shape[1]))
    out, i, n = [], 0, len(go)
    while i < n:
        if not go[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and go[j + 1]:
            both = (far[j] > SMALL) & (far[j + 1] > SMALL)
            if both.any() and np.median(np.abs(_wrap(a[j + 1] - a[j])[both])) > math.radians(100):
                break
            j += 1
        out.append((i, j + 1))
        i = j + 1
    return out


def calm(x, y, h, fps: float = 25.0, seconds: float = .24) -> tuple:
    """The same way with its corners in the movement taken off (a running mean over a quarter of a second each side): a bend that begins or ends from
    one picture to the next would throw the pairs near the point it turns round about. It ends where it ended."""
    from .heavy_bed import soft
    n = int(round(seconds * fps))
    return tuple(soft(np.unwrap(v) if k == 2 else v, n) for k, v in enumerate((x, y, h)))


def steer(x, y, h, places, off, sides, start=None, close=False, slew=SLEW, fps=25.0) -> Wheels:
    """The pairs' angles at every frame for a bed that stands at ``x``, ``y``, ``h``. ``off`` = the axle beside the turntable's axis (a number, or
    (frames, pairs)). While it drives the axle's middle never slides; while it stands the pairs turn to what comes next."""
    x, y, h = (np.asarray(v, float) for v in (x, y, h))
    P = np.asarray(places, float).reshape(-1, 2)
    n, m = len(x), len(P)
    T = turntables(x, y, h, P)
    A = np.broadcast_to(np.asarray(off, float), (n, m)) if np.ndim(off) != 1 else np.broadcast_to(np.asarray(off, float)[:, None], (n, m))
    A = np.where(np.abs(A) < 1e-4, 1e-4, A)
    now = np.zeros(m) if start is None else np.asarray(start, float).copy()
    turn = np.empty((n, m))
    turn[:] = now
    at, runs, quick, seen = 0, _runs(T, h), 0.0, []
    for i, j in runs:
        d = np.diff(T[i:j + 1], axis=0)
        far = np.hypot(d[..., 0], d[..., 1])
        way = np.arctan2(d[..., 1], d[..., 0])
        hold = far <= SMALL
        if hold.any():                                          # (a pair right in the point it turns round)
            for k in np.nonzero(hold.any(0))[0]:
                good = np.nonzero(~hold[:, k])[0]
                hm = .5 * (h[i:j] + h[i + 1:j + 1])
                way[:, k] = hm + (np.interp(np.arange(len(way)), good, np.unwrap(way[good, k] - hm[good])) if len(good) else now[k])
        hm = .5 * (h[i:j] + h[i + 1:j + 1])[:, None]
        body = np.unwrap(way - hm, axis=0)
        spread = body[len(body) // 2]
        got = branch(now, body, sides, bool(np.ptp(spread) > math.radians(100)), close)
        flip = np.round((got[0] - body[0]) / math.pi).astype(int) % 2 == 1
        W = got + hm                                            # the way each pair points when it follows exactly
        a = np.empty((j - i + 1, m))
        # rolling towards its axle's side the angle is settled by what comes, rolling away from it by what was; an arm that swings through
        # changes its axle's side on the way (there the pair points just as it goes)
        ahead = (~flip)[None, :] ^ (A[i:j + 1] < 0)
        L = np.abs(A)
        L[1:] = .5 * (L[1:] + L[:-1])                           # (row k: between the frames k - 1 and k)
        # going round steadily it stands off its way by so much that it stays there (far from the point it turns round: hardly)
        # (looked at over its first or last few centimetres: where it only just moves the way is not known to a degree)
        z, gone = len(W) - 1, np.concatenate([np.zeros((1, m)), np.cumsum(far, axis=0)])
        few = min(z, max(1, int(np.searchsorted(gone.max(1), .05))))
        late_ = max(0, min(z - 1, int(np.searchsorted(gone.max(1), gone[-1].max() - .05))))
        lean = lambda k, k1: np.arcsin(np.clip(L[i + k] * (W[k1] - W[k]) / np.maximum(gone[k1] - gone[k], 1e-3), -.95, .95))      # noqa: E731
        a[-1] = W[-1] + (lean(late_, z) if z else 0.0)
        for k in range(j - i - 1, -1, -1):
            q = .5 * (a[k + 1] - W[k])
            a[k] = W[k] + 2 * np.arctan(np.tan(np.clip(q, -1.5, 1.5)) * np.exp(-far[k] / L[i + k + 1]))
            a[k] = np.where(ahead[k], a[k], W[k])
        b = np.empty_like(a)
        b[0] = W[0]
        first = W[0] - (lean(0, few) if z else 0.0)
        b[0] = np.where(np.abs(now + h[i] - first) < math.radians(8.0 if i == at and seen else .3), now + h[i], first)
        for k in range(1, j - i + 1):
            q = .5 * (b[k - 1] - W[k - 1])
            b[k] = W[k - 1] + 2 * np.arctan(np.tan(np.clip(q, -1.5, 1.5)) * np.exp(-far[k - 1] / L[i + k]))
            b[k] = np.where(ahead[k], W[min(k, z)], b[k])
        a = np.where(ahead, a, b) - h[i:j + 1, None]
        _stand(turn, at, i, now, a[0])
        if i > at:
            quick = max(quick, float(np.abs(a[0] - now).max()) * fps * SOFT / (i - at))
        elif np.abs(a[0] - now).max() > math.radians(1.0):      # no time to turn over: it does so in its first metres
            k = min(len(a), max(2, int(np.abs(a[0] - now).max() / slew * fps)))
            f = np.linspace(0, 1, k)[:, None]
            a[:k] += (now - a[0]) * (1 - f * f * (3 - 2 * f))
            quick = max(quick, slew * SOFT)
        turn[i:j + 1] = a
        now, at = a[-1].copy(), j
        seen.append((i, j, not flip.all()))
    turn[at:] = now
    return Wheels(turn, seen, quick)


def _stand(turn, i, j, a, b) -> None:
    """Between two stretches: from ``a`` to ``b`` as late as it needs, softly, done a little before it drives off."""
    n = j - i
    if n <= 0:
        return
    f = np.clip(np.arange(n + 1) / max(n * .92, 1.0), 0, 1)
    turn[i:j + 1] = a + (b - a) * (f * f * (3 - 2 * f))[:, None]


def late(turn, stretches, fps, slew=SLEW) -> np.ndarray:
    """The same angles, but a long wait is spent standing: the pairs turn over in the last seconds before it drives off."""
    out, at = turn.copy(), 0
    for i, j, _f in stretches:
        a, b = turn[at], turn[i]
        n = int(math.ceil((float(np.abs(b - a).max()) / slew * SOFT + SETTLE) * fps))
        if n < i - at:
            out[at:i - n] = a
            _stand(out, i - n, i, a, b)
        at = j
    return out


def rolls(T, h, turn, off, half: float, r: float) -> tuple:
    """((frames, pairs) left wheels, right wheels): how far each has rolled, radians, + = forwards. ``half`` = a wheel from its pair's middle."""
    C, a = axles(T, h, turn, off), h[:, None] + turn
    d, m, da = np.diff(C, axis=0), .5 * (a[1:] + a[:-1]), np.diff(a, axis=0)
    on = d[..., 0] * np.cos(m) + d[..., 1] * np.sin(m)
    zero = np.zeros((1, T.shape[1]))
    return tuple(np.concatenate([zero, np.cumsum((on - s * half * da) / r, axis=0)]) for s in (1, -1))


def slide(T, h, turn, off) -> np.ndarray:
    """(frames - 1, pairs) degrees between the way an axle's middle went and the way its wheels stood; 0 where its turntable moved less than a mm (a pair
    that turns over swivels on its tyres)."""
    C, a = axles(T, h, turn, off), h[:, None] + turn
    d, m = np.diff(C, axis=0), .5 * (a[1:] + a[:-1])
    on, side = d[..., 0] * np.cos(m) + d[..., 1] * np.sin(m), -d[..., 0] * np.sin(m) + d[..., 1] * np.cos(m)
    return np.where(np.hypot(*np.moveaxis(np.diff(T, axis=0), -1, 0)) > 1e-3, np.degrees(np.arctan2(np.abs(side), np.abs(on))), 0.0)


# ------------------------------------------------------------------------------------------------- two under one load

def behind(x, y, h, apart: float, place=None) -> tuple:
    """(x, y, heading) of the second transporter whose middle stays ``apart`` metres (as the crow flies: the load is stiff) from the first one's
    (``heavy_pair.follow``: ahead it comes after, back it leads). ``place`` = (x, y, heading) where it stands at first; None: straight behind."""
    from . import heavy_pair
    x, y, h = (np.asarray(v, float) for v in (x, y, h))
    f = heavy_pair.follow(x, y, h, place if place is not None else (x[0] - apart * math.cos(h[0]), y[0] - apart * math.sin(h[0]), h[0]))
    return (*f.place(x, y, apart), f.heading)


def round_point(at, heading: float, centre, degrees: float) -> D.Piece:
    """The piece that takes it round ``centre`` (x, y) by so many degrees (+ = to the left), its angle to the middle kept."""
    c, p = np.asarray(centre, float)[:2], np.asarray(at, float)[:2]
    r, a0 = math.hypot(*(p - c)), math.atan2(p[1] - c[1], p[0] - c[0])
    if r < .05:
        raise ValueError("That point is right under its middle: let it turn on the spot instead")
    n = max(2, int(math.ceil(abs(degrees) / 15.0)))
    a = a0 + np.radians(np.linspace(0, degrees, n + 1))
    s = 1 if degrees >= 0 else -1
    way = lambda q: (-s * math.sin(q), s * math.cos(q))                             # noqa: E731
    return D.Piece(points=np.column_stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)]), start_dir=way(a[0]), end_dir=way(a[-1]), extra={"program": "point"})
