"""A machine on uneven ground (task 0908a; no Blender): ``stand`` = its legs' angles so that the upper part is level, ``steps`` = how it walks from one place to
another, ``reach`` = the arm's numbers for the tool at a place. How to use them: ``tasks/0908/JOINTS-API.md``.

A ground is ``ground(x, y) -> z`` in metres, for whole arrays; a place without ground (nan) is a hole. World: x forward at heading 0, y left, z up. Angles in
degrees: heading to the left, pitch front up, roll left side up. It looks right and stands right; it is no calculation of what a machine may do.

How it is worked out: how high the frame would be when a wheel just touches does not depend on where the frame is in height. So for every leg one row – the
frame's height at each of the leg's angles –, and it stands level when the four rows have a height in common. When they have not, it leans as little as gives one.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Optional

import numpy as np

HOLE = -1e6                             # the height of a place without ground
CLEAR = .12                             # metres that stay free under the frame
NEAR = .004                             # metres a wheel that stands may be off the ground
MOST = 50.0                             # degrees it leans at most: more is not standing
STEEP = .8                              # metres up or down a metre, against the slope as a whole, that a standing wheel rolls over
EASY = 20.0                             # degrees of a slope it simply drives up
STROKE = 2.3                            # metres one pull of the arm brings it on at most


# --------------------------------------------------------------------------------------------- a leg in numbers
@dataclass(frozen=True)
class Leg:
    """One leg, all in the machine's coordinates with every joint at zero. ``pin`` = its upright pin at the height of its level one; ``foot`` = (past the leg's
    end, beside the leg, its sole under the leg's end, how far it slides out, its radius) or None."""
    id: str
    name: str
    sx: int                             # 1 in front, -1 at the rear
    sy: int                             # 1 left, -1 right
    pin: tuple
    hang: float                         # from the upright pin to the level one
    long: float
    past: float                         # the kingpin past the leg's end …
    aside: float                        # … and beside it, outwards
    wheel_out: float                    # from the kingpin to the wheel's middle
    r: float
    w: float
    updown: tuple = (-28.0, 61.0)
    sideways: tuple = (-10.0, 50.0)
    most_in: float = 10.0               # degrees its wheel turns towards its own leg
    foot: Optional[tuple] = None        # … and how far it goes up from there

    def inwards(self, side, turn):
        """How far the wheel is turned towards its leg, in degrees."""
        return self.sx * self.sy * turn - side

    def end(self, lift, side) -> tuple:
        """(the leg's end, along the leg, outwards beside it), unit vectors level."""
        lift, side = np.broadcast_arrays(np.asarray(lift, float), np.asarray(side, float))
        a = np.radians(side) * self.sx * self.sy + (0.0 if self.sx > 0 else math.pi)
        u = np.stack([np.cos(a), np.sin(a), 0 * a], -1)
        n = self.sx * self.sy * np.stack([-u[..., 1], u[..., 0], 0 * a], -1)
        q = np.radians(lift)
        p = np.asarray(self.pin) + u * (self.hang + self.long * np.cos(q))[..., None]
        p[..., 2] -= self.long * np.sin(q)
        return p, u, n

    def wheel(self, lift, side=0.0, turn=0.0) -> np.ndarray:
        """The wheel's middle."""
        p, u, n = self.end(lift, side)
        b = np.radians(turn)
        return p + u * self.past + n * self.aside + self.sy * self.wheel_out * np.stack(np.broadcast_arrays(-np.sin(b), np.cos(b), 0.0), -1)

    def tyre(self, lift, side=0.0, turn=0.0, fine=True) -> np.ndarray:
        """Points all over the lower half of the tyre: (…, n, 3). ``fine`` = every 4°, .5 = every 8°, 0 = every 15°."""
        a = np.radians(np.linspace(-88, 88, 45 if fine is True or fine == 1 else 23 if fine else 13) if np.isscalar(fine) else fine)
        b = np.radians(turn)
        f, y = np.array([math.cos(b), math.sin(b), 0.0]), np.array([-math.sin(b), math.cos(b), 0.0])
        W = np.linspace(-.5, .5, 13) if not np.isscalar(fine) else (-.5, -.3, 0, .3, .5) if fine is True or fine == 1 else (-.5, 0, .5)
        O = np.concatenate([(np.sin(a) * r)[:, None] * f - (np.cos(a) * r)[:, None] * (0, 0, 1.0) + y * w for w, r in ((q * self.w, self.r * (1 - .2 * max(0.0, abs(q) - .3))) for q in W)])
        return self.wheel(lift, side, turn)[..., None, :] + O

    def sole(self, lift, side=0.0, out=0.0) -> np.ndarray:
        """Points round the foot's sole: (…, n, 3)."""
        fx, fy, low, _way, r = self.foot[:5]
        p, u, n = self.end(lift, side)
        p = p + u * fx + n * -fy * -1.0
        p[..., 2] -= low + out
        O = [(0, 0), *((r * math.cos(t), r * math.sin(t)) for t in np.radians(np.arange(0, 360, 22.5)))]
        return np.stack([p + (a, b, 0) for a, b in O], -2)


def turned(heading, pitch, roll) -> np.ndarray:
    """The machine's own directions in the world (…, 3, 3)."""
    h, p, r = np.broadcast_arrays(*(np.radians(np.asarray(q, float)) for q in (heading, pitch, roll)))
    ch, sh, cp, sp, cr, sr, o = np.cos(h), np.sin(h), np.cos(p), np.sin(p), np.cos(r), np.sin(r), 0 * h
    H = np.stack([np.stack([ch, -sh, o], -1), np.stack([sh, ch, o], -1), np.stack([o, o, o + 1], -1)], -2)
    P = np.stack([np.stack([cp, o, -sp], -1), np.stack([o, o + 1, o], -1), np.stack([sp, o, cp], -1)], -2)
    R = np.stack([np.stack([o + 1, o, o], -1), np.stack([o, cr, -sr], -1), np.stack([o, sr, cr], -1)], -2)
    return H @ P @ R


def lean_of(pitch, roll) -> float:
    """How far from upright, in degrees."""
    return math.degrees(math.acos(max(-1.0, min(1.0, float(turned(0, pitch, roll)[2, 2])))))


def heights(ground, x, y) -> np.ndarray:
    z = np.asarray(ground(x, y), float)
    return np.where(np.isfinite(z), z, HOLE) if z.shape == np.shape(x) else np.broadcast_to(np.where(np.isfinite(z), z, HOLE), np.shape(x))


# --------------------------------------------------------------------------------------------- the results
@dataclass
class Foot:
    """What of a leg stands: ``on`` = "wheel", "foot" or "" (in the air), ``gap`` = metres over the ground, ``at`` = the lowest point over it, in the world."""
    leg: str
    on: str
    gap: float
    at: tuple


@dataclass
class Stand:
    pose: dict
    place: tuple                        # of the machine's 0
    heading: float
    pitch: float
    roll: float
    feet: list
    level: bool
    words: list = field(default_factory=list)

    @property
    def lean(self) -> float:
        return lean_of(self.pitch, self.roll)

    def matrix(self) -> np.ndarray:
        """Machine -> world."""
        M = np.eye(4)
        M[:3, :3], M[:3, 3] = turned(self.heading, self.pitch, self.roll), self.place
        return M


# --------------------------------------------------------------------------------------------- the machine as it is reckoned with
class Legged:
    """A machine whose legs carry it: its legs, the middle of its frame, what it weighs where."""
    def __init__(self, sp: dict):
        from . import machine_frame as F
        self.sp, self.lay = sp, F.FRAME.layout(sp)
        legs = self.lay.has.get("legs")
        self.legs = legs.feet(self.lay.v("legs")) if legs is not None and legs.feet is not None else []
        if not self.legs:
            return
        P = np.array([g.pin for g in self.legs])
        self.mid = P.mean(0)
        (x0, y0), (x1, y1), low = P[:, :2].min(0), P[:, :2].max(0), self.lay.plan.under
        self.belly = np.array([(x, y, low) for x in np.linspace(x0, x1, 7) for y in np.linspace(y0, y1, 5)]) - self.mid
        self.given = {q: self.lay.pose.get(q, 0.0) for q in self.lay.pose}
        g = self.legs[0]
        self.fine = np.linspace(*g.updown, 90)
        self.few = np.linspace(*g.updown, 15)

    def side(self, g) -> float:
        return self.given.get("side_" + g.id, 0.0)

    def turn(self, g) -> float:
        return self.given.get("turn_" + g.id, 0.0)

    def weight(self, pose=None) -> np.ndarray:
        """About where its weight is: most of it in the upper part, behind the ring."""
        s = self.lay.rig.solve({**self.lay.pose, **(pose or {})}) if pose else self.lay.state
        p = self.lay.plan
        up = s.at("upper", ((p.rear + p.ring[0]) / 2 + .3, 0.0, p.floor + .35)) if "upper" in s.M else np.array((self.mid[0], 0.0, p.floor + .35))
        arm = up
        if self.lay.tool_at is not None and "arm" in self.lay.has:
            arm = (s.at("upper" if "upper" in s.M else "body", p.arm) * .6 + s.at(*self.lay.tool_at) * .4)
        return .56 * up + .26 * self.mid + .18 * arm

    def row(self, g, ground, xy, R, lifts, side=None, turn=None, foot=None, fine=True) -> np.ndarray:
        """The height of the frame's middle at which this leg just touches, for each of ``lifts``. ``R`` (…, 3, 3), ``xy`` (…, 2) -> (…, n)."""
        side = self.side(g) if side is None else side
        P = g.sole(lifts, side, foot) if foot is not None else g.tyre(lifts, side, self.turn(g) if turn is None else turn, fine)
        return touching(ground, xy, R, P - self.mid)

    def over(self, ground, xy, R) -> np.ndarray:
        """The lowest its middle may be for the frame to stay ``CLEAR`` of the ground."""
        return touching(ground, xy, R, self.belly) + CLEAR


def touching(ground, xy, R, P) -> np.ndarray:
    """How high the middle is when the first of the points ``P`` (…, n, 3; seen from it) touches the ground."""
    xy, R = np.asarray(xy, float), np.asarray(R, float)
    k = P.ndim - 1
    lead = R.shape[:-2]
    R = R.reshape(lead + (1,) * (k - 1) + (3, 3))
    W = P @ np.swapaxes(R, -1, -2)
    xy = np.broadcast_to(xy, lead + (2,)).reshape(lead + (1,) * k + (2,))
    return (heights(ground, W[..., 0] + xy[..., 0], W[..., 1] + xy[..., 1]) - W[..., 2]).max(-1)


ROUND = np.arange(-88.0, 88.5, 1.0)                                   # so close together that no corner pokes in between two of them


def rests(m, g, ground, xy, R, lift, side, turn=0.0) -> tuple:
    """(how high the frame's middle is when this wheel touches, where it touches): looked at closely, also on a sharp edge – every quarter degree round the tyre."""
    best = None
    for q, step in ((ROUND, 0), (1.25, .25)):
        if step:
            a = math.degrees(math.asin(max(-1.0, min(1.0, best[2]))))
            q = np.arange(max(-90.0, a - q), min(90.0, a + q) + 1e-6, step)
        P = g.tyre(lift, side, turn, q)
        W = (P - m.mid) @ R.T
        h = heights(ground, W[:, 0] + xy[0], W[:, 1] + xy[1]) - W[:, 2]
        k = int(np.argmax(h))
        if best is None or h[k] > best[0]:
            c, b = g.wheel(lift, side, turn), math.radians(turn)
            best = float(h[k]), W[k] + (*xy, 0.0), float((P[k] - c) @ (math.cos(b), math.sin(b), 0.0)) / g.r
    return best[0], best[1]


def sole_at(m, g, ground, xy, R, lift, side, out) -> float:
    """How high the frame's middle is when this leg's foot touches."""
    return float(m.row(g, ground, xy, R, np.array([lift]), side, foot=out)[0])


def tuck(m, g, ground, xy, R, z, lift, side, clear=.03) -> float:
    """How far a foot is drawn up (below 0) so that it is off the ground beside its wheel."""
    out = 0.0
    for _n in range(3):
        over = sole_at(m, g, ground, xy, R, lift, side, out) - z + clear
        out = max(-g.foot[5], min(0.0, out - over))
        if out == 0.0 or out == -g.foot[5]:
            break
    return out


def _root(f, a, b, least, most) -> Optional[float]:
    """Where ``f`` is 0 between ``a`` and ``b`` (or a step beside: the tables look at fewer points); None = it jumps over 0."""
    fa, fb = f(a), f(b)
    if (fa <= 0) == (fb <= 0):
        a, b = max(least, 2 * a - b), min(most, 2 * b - a)
        fa, fb = f(a), f(b)
        if (fa <= 0) == (fb <= 0):
            return None
    x, y = (a, fa) if abs(fa) < abs(fb) else (b, fb)
    for n in range(24):
        if abs(y) < 1e-4:
            break
        x = a - fa * (b - a) / (fb - fa) if n % 3 < 2 and abs(fb - fa) > 1e-12 else (a + b) / 2
        y = f(x)
        if (y <= 0) == (fa <= 0):
            a, fa = x, y
        else:
            b, fb = x, y
    return float(x) if abs(y) < NEAR else None


# --------------------------------------------------------------------------------------------- standing
def stand(sp: dict, ground, at=(0.0, 0.0), heading: float = 0.0, before: Optional[Stand] = None) -> Stand:
    """The machine on a ground, the middle of its frame over ``at``. Its legs are bent so that the upper part is level, or leans as little as it can; how far they
    are out to the side, where the wheels point and how the arm stands is as the text says. ``before`` = take the answer nearest to that one."""
    m = Legged(sp)
    if not np.isfinite(np.asarray([*at, heading], float)).all():
        return Stand({}, (0.0, 0.0, 0.0), 0.0, 0.0, 0.0, [], True, ["That is no place to stand: a number of it is missing"])
    if not m.legs:
        return _stiff(m, ground, at, heading)
    P = np.array([g.wheel(5.0, m.side(g), m.turn(g)) - m.mid for g in m.legs]) @ turned(heading, 0, 0).T + (*at, 0)
    if heights(ground, P[:, 0], P[:, 1]).max() < HOLE / 2:
        return _nowhere(m, ground, np.asarray(at, float), float(heading))
    return _best(m, ground, np.asarray(at, float), float(heading), before)


def _spans(m, ground, xy, R, lifts, fine) -> tuple:
    """Per leg the lowest and the highest the frame's middle can be with it on the ground (its foot out, if it has one), and the lowest for the frame itself."""
    lo, hi = [], []
    for g in m.legs:
        H = m.row(g, ground, xy, R, lifts, fine=fine)
        if g.foot:                                                    # drawn up as far as it goes, its foot still comes down first on a steep side slope
            H = np.maximum(H, m.row(g, ground, xy, R, lifts, foot=-g.foot[5]))
        top = H.max(-1)
        if g.foot:
            top = np.maximum(top, m.row(g, ground, xy, R, lifts, foot=g.foot[3]).max(-1))
        lo.append(H.min(-1))
        hi.append(top)
    return np.stack(lo, -1), np.stack(hi, -1), m.over(ground, xy, R)


def _least(m, ground, xy, heading, legs, near=None) -> Optional[tuple]:
    """(lean, pitch, roll) of the least lean at which the legs ``legs`` (their numbers) all stand and the others are off the ground, None = none."""
    use = list(legs)

    def free(p, r, lifts, fine):
        lo, hi, belly = _spans(m, ground, xy, turned(heading, p, r), lifts, fine)
        return hi[..., use].min(-1) - np.maximum(lo.max(-1), belly) - .012

    def polar(a, t):
        return a * np.cos(np.radians(t)), a * np.sin(np.radians(t))
    if float(free(0.0, 0.0, m.few, True)) >= 0 or float(free(0.0, 0.0, m.fine, True)) >= 0:
        return 0.0, 0.0, 0.0
    t = np.arange(0, 360, 20.0)
    a = np.arange(3, MOST + 1, 3.0)
    A, T = (q.ravel() for q in np.meshgrid(a, t, indexing="ij"))
    ok = free(*polar(A, T), m.few, False) >= 0
    if not ok.any():
        return None
    da, dt = 3.0, 20.0
    k = int(np.argmax(ok))
    best = (A[k], T[k])
    for _n in range(4):
        A, T = (q.ravel() for q in np.meshgrid(np.linspace(max(best[0] - da, .02), best[0], 7), best[1] + np.linspace(-dt, dt, 7), indexing="ij"))
        A, T = np.append(A, best[0]), np.append(T, best[1])
        ok = free(*polar(A, T), m.fine[::3] if _n < 2 else m.fine[::2], _n > 1) >= 0
        if ok.any():
            k = int(np.argmin(np.where(ok, A, 1e9)))
            best = (A[k], T[k])
        elif _n > 1:                                                  # (seen closely it does not quite go there: a little more)
            best = (best[0] + da, best[1])
        da, dt = da / 3, dt / 2.5
    for _n in range(12):
        p, r = polar(*best)
        if float(free(p, r, m.fine, True)) >= 0:
            return float(best[0]), float(p), float(r)
        best = (best[0] + .25, best[1])
    return None


def _contact(m, g, ground, xy, R, z, near, side=None, turn=None) -> Optional[tuple]:
    """(lift, foot slid out) with which a leg stands when the frame's middle is at ``z``; the nearest to ``near``."""
    q = (m.side(g) if side is None else side), (m.turn(g) if turn is None else turn)
    H = m.row(g, ground, xy, R, m.fine, side, turn) - z

    def high(x):
        h = rests(m, g, ground, xy, R, x, *q)[0]
        return (h if not g.foot else max(h, sole_at(m, g, ground, xy, R, x, q[0], -g.foot[5]))) - z
    if g.foot:
        H = np.maximum(H, m.row(g, ground, xy, R, m.fine, side, foot=-g.foot[5]) - z)
    k = np.flatnonzero((H[:-1] <= 0) != (H[1:] <= 0))
    for i in sorted(k, key=lambda i: abs(m.fine[i] - near)):
        x = _root(high, m.fine[i], m.fine[i + 1], *g.updown)
        if x is not None and all(abs(max(rests(m, replace(g, w=g.w + e), ground, xy, R, x, *q)[0], sole_at(m, g, ground, xy, R, x, q[0], -g.foot[5]) if g.foot else -1e9) - z) < .03 for e in (-.02, .02)):      # (not one that only grazes a wall)
            return x, tuck(m, g, ground, xy, R, z, x, q[0]) if g.foot else 0.0
    if g.foot:                                                        # the wheel does not come down to it: its foot
        F = np.stack([m.row(g, ground, xy, R, m.fine[::3], side, foot=o) for o in (0.0, g.foot[3])], -1) - z
        W = m.row(g, ground, xy, R, m.fine[::3], side, turn) - z
        k = np.flatnonzero((F[:, 0] <= 0) & (F[:, 1] >= 0) & (W <= -.01))
        for i in sorted(k, key=lambda i: abs(m.fine[::3][i] - near)):
            x = m.fine[::3][i]
            o = -F[i, 0]                                              # (it slides straight down: metre for metre when the machine is level)
            for _n in range(6):
                o = min(g.foot[3], max(0.0, o - float(m.row(g, ground, xy, R, np.array([x]), side, foot=o)[0]) + z))
            if abs(float(m.row(g, ground, xy, R, np.array([x]), side, foot=o)[0]) - z) < NEAR:
                return float(x), float(o)
    return None


def _set_down(m, ground, xy, heading, pitch, roll, legs, before=None) -> Optional[tuple]:
    """(height of the frame's middle, {leg's number: (lift, foot)}) with those legs on the ground; the height as near as it goes to how it drives."""
    R = turned(heading, pitch, roll)
    lo, hi, belly = _spans(m, ground, xy, R, m.fine, True)
    a, b = max(float(lo.max()), float(belly)), float(hi[list(legs)].min())
    if a > b:
        return None
    rest = [float(m.row(g, ground, xy, R, np.array([5.0]))[0]) for i, g in enumerate(m.legs) if i in legs]
    want = sum(rest) / len(rest) if before is None else before
    want = min(b - min(.01, (b - a) / 2), max(a + min(.01, (b - a) / 2), want))
    for z in sorted({want, *np.linspace(a + .1 * (b - a), b - .1 * (b - a), 9), *np.linspace(a + 1e-3, b - 1e-3, 24)}, key=lambda z: abs(z - want)) if b - a > 2e-3 else [(a + b) / 2]:
        got = {}
        for i in legs:
            c = _contact(m, m.legs[i], ground, xy, R, z, 5.0)
            if c is None:
                break
            got[i] = c
        else:
            return float(z), got
    return None


def _hull(P) -> np.ndarray:
    """The outline round points in a plane, to the left."""
    P = sorted({(round(float(x), 6), round(float(y), 6)) for x, y in P})
    if len(P) < 3:
        return np.array(P)

    def half(Q):
        out = []
        for p in Q:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return np.array(half(P) + half(P[::-1]))


def inside(P, q) -> float:
    """How many metres a point lies inside the outline round ``P``; below 0 = outside."""
    H = _hull(P)
    if len(H) < 3:
        return -float(min(np.linalg.norm(np.asarray(q) - p) for p in P)) if len(P) else -1e3
    d = np.roll(H, -1, 0) - H
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
    return float(((np.asarray(q) - H) * n).sum(1).min())


def _best(m, ground, xy, heading, before) -> Stand:
    """All four legs; when one hangs over a hole, the other three, as long as it does not fall over."""
    n = range(len(m.legs))
    c = m.weight() - m.mid
    found = []

    def attempt(legs):
        got = _least(m, ground, xy, heading, legs)
        for more in (0.0, .5, 1.5) if got else ():
            lean, p, r = got
            k = (lean + more) / lean if lean > 1e-9 else 1.0
            if more and lean <= 1e-9:
                break
            down = _set_down(m, ground, xy, heading, p * k, r * k, legs, None if before is None else before.place[2] + float((turned(before.heading, before.pitch, before.roll) @ m.mid)[2]))
            if down is None:
                continue
            S = _made(m, ground, xy, heading, p * k, r * k, *down)
            Q = [f.at[:2] for f in S.feet if f.on]
            found.append((S, inside(Q, xy + (turned(heading, p * k, r * k) @ c)[:2])))
            return
    attempt(tuple(n))
    if not found or found[0][0].lean > 3.0:
        for off in n:
            attempt(tuple(i for i in n if i != off))
    if not found:
        return _nowhere(m, ground, xy, heading)
    # as upright as it goes; a leg in the air only when that saves three degrees, and only when it does not fall over
    S, safe = min(found, key=lambda q: (q[1] < 0, q[0].lean + (0 if all(f.on for f in q[0].feet) else 3.0)))
    S.words += _why(m, ground, xy, heading, S)
    if safe < 0:
        S.words.append(f"It would tip over there: its weight lies {-safe:.2f} m outside the feet it stands on")
    return S


def _made(m, ground, xy, heading, pitch, roll, z, legs) -> Stand:
    R = turned(heading, pitch, roll)
    pose, feet = {}, []
    for i, g in enumerate(m.legs):
        if i in legs:
            lift, out = legs[i]
        else:                                                         # it hangs: as it drives, higher when something is under it
            H = m.row(g, ground, xy, R, m.fine) - z
            if g.foot:
                H = np.maximum(H, m.row(g, ground, xy, R, m.fine, foot=-g.foot[5]) - z)
            ok = np.flatnonzero(H < -.10) if (H < -.10).any() else np.array([int(np.argmin(H))])
            lift, out = float(m.fine[ok[np.argmin(abs(m.fine[ok] - 5.0))]]), 0.0
            out = tuck(m, g, ground, xy, R, z, lift, m.side(g)) if g.foot else 0.0
        pose["lift_" + g.id] = round(lift, 3)
        if g.foot:
            pose["foot_" + g.id] = round(out, 4)
        high, at = rests(m, g, ground, xy, R, lift, m.side(g), m.turn(g))
        gap, at, on = z - high, at + (0.0, 0.0, z), "wheel"
        if g.foot:
            W = (g.sole(lift, m.side(g), out) - m.mid) @ R.T + (*xy, z)
            d = W[:, 2] - heights(ground, W[:, 0], W[:, 1])
            k = int(np.argmin(d))
            if out > 0 or d[k] < gap - .002 and d[k] < NEAR:
                gap, at, on = float(d[k]), W[k], "foot"
        feet.append(Foot(g.id, on if i in legs else "", round(gap, 4), tuple(at.tolist())))
    place = np.array((*xy, z)) - R @ m.mid
    return Stand({"to_" + k: v for k, v in pose.items()}, tuple(place.tolist()), heading, float(pitch), float(roll), feet, lean_of(pitch, roll) < .05)


def slope_at(m, ground, xy, heading) -> tuple:
    """(degrees, the way it goes up seen from the machine (degrees to the left), how far the ground is off that slope, the ground's lowest and highest) under its wheels."""
    P = np.array([g.wheel(5.0, m.side(g), m.turn(g)) - m.mid for g in m.legs]) @ turned(heading, 0, 0).T + (*xy, 0)
    z = heights(ground, P[:, 0], P[:, 1])
    A = np.c_[P[:, :2], np.ones(len(P))]
    c = np.linalg.lstsq(A, z, rcond=None)[0]
    q = np.stack(np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 9)), -1).reshape(-1, 2)
    G = P[3, :2] + q[:, :1] * (P[1, :2] - P[3, :2]) + q[:, 1:] * (P[2, :2] - P[3, :2])         # all over the ground between them: is it a slope at all?
    off = max(float(abs(A @ c - z).max()), float(abs(np.c_[G, np.ones(len(G))] @ c - heights(ground, G[:, 0], G[:, 1])).max()))
    return math.degrees(math.atan(np.hypot(c[0], c[1]))), math.degrees(math.atan2(c[1], c[0])) - heading, off, float(z.min()), float(z.max())


def levels_to(m, way: float) -> float:
    """The steepest even slope (degrees) going up in the direction ``way`` on which its legs still hold it level."""
    u = np.array([math.cos(math.radians(way)), math.sin(math.radians(way))])
    lo, hi = 0.0, 60.0
    for _n in range(9):
        t = (lo + hi) / 2
        k = math.tan(math.radians(t))
        a, b, belly = _spans(m, lambda x, y: k * (x * u[0] + y * u[1]), (0.0, 0.0), turned(0, 0, 0), m.fine[::3], False)
        lo, hi = (t, hi) if float(b.min()) - max(float(a.max()), float(belly)) >= .012 else (lo, t)
    return lo


def _why(m, ground, xy, heading, S) -> list:
    out = []
    t, way, off, low, top = slope_at(m, ground, xy, heading)
    for g, f in zip(m.legs, S.feet):
        if not f.on:
            out.append(f"The leg {g.name} hangs in the air: the ground is {f.gap:.2f} m further down than its wheel" if f.gap < 50 else f"The leg {g.name} hangs in the air: there is no ground under it")
    if not S.level:
        if off < .15:
            out.append(f"The slope is {t:.0f}°, these legs level up to {levels_to(m, way):.0f}°: it leans {S.lean:.0f}°" if S.lean >= .5 else f"The slope is {t:.0f}°, just more than these legs level: it leans {S.lean:.1f}°")
        elif top - low < 50:
            out.append(f"The ground under its wheels differs {top - low:.2f} m in height, more than these legs take up there: it leans {S.lean:.0f}°" if S.lean >= .5 else f"The ground under its wheels differs {top - low:.2f} m in height, just more than these legs take up: it leans {S.lean:.1f}°")
        else:
            out.append(f"There is no ground under all its wheels: it leans {S.lean:.0f}°")
    return out


def _nowhere(m, ground, xy, heading) -> Stand:
    """It cannot stand there: drawn upright with its legs as they drive, on the highest of them; the words say why."""
    R = turned(heading, 0, 0)
    z = max(float(m.over(ground, xy, R)), *(float(m.row(g, ground, xy, R, np.array([5.0]))[0]) for g in m.legs))
    z = z if z > HOLE / 2 else float(m.mid[2])
    S = _made(m, ground, xy, heading, 0.0, 0.0, z, {})
    for g in m.legs:
        S.pose["to_lift_" + g.id] = 5.0
    t, way, off, low, top = slope_at(m, ground, xy, heading)
    S.level = True
    if low < HOLE / 2:
        S.words = ["It cannot stand there: there is no ground under two of its legs or more"]
    elif off < .15:
        S.words = [f"It cannot stand there: the slope is {t:.0f}°, these legs level up to {levels_to(m, way):.0f}°, and leaning does not help it"]
    else:
        S.words = [f"It cannot stand there: the ground under its wheels differs {top - low:.2f} m in height, more than its legs take up"]
    return S


def _stiff(m, ground, at, heading) -> Stand:
    """A machine without such legs: on its wheels or tracks, leaning as the ground does."""
    A = [a for a in m.lay.axle_list()]
    if not A:
        return Stand({}, (float(at[0]), float(at[1]), float(np.max(heights(ground, np.array([at[0]]), np.array([at[1]]))))), heading, 0.0, 0.0, [], True, ["It has no wheels or tracks to stand on"])
    tracks = m.lay.has["run"].tracks
    xs = np.linspace(min(a.x for a in A), max(a.x for a in A), 7) if tracks else [a.x for a in A]
    P = np.array([(x, s * a.y, 0.0) for x in xs for a in ([A[0]] if tracks else [q for q in A if q.x == x][:1]) for s in (1, -1)])
    mid = np.array([P[:, 0].mean(), 0.0, 0.0])
    Q = P - mid
    R, xy = turned(heading, 0, 0), np.asarray(at, float)
    W = Q @ R.T
    z = heights(ground, W[:, 0] + xy[0], W[:, 1] + xy[1])
    fin = z > HOLE / 2
    if not fin.all():
        if fin.sum() < 3 or inside(W[fin, :2], (0.0, 0.0)) < .05:
            p = np.array((*xy, float(z[fin].max()) if fin.any() else 0.0)) - R @ mid
            return Stand({}, tuple(p.tolist()), heading, 0.0, 0.0, [], True, ["It cannot stand there: there is no ground under it" if not fin.any() else "It cannot stand there: there is no ground under half of it or more"])
        Q = Q[fin]
    from itertools import combinations
    best = None
    for _n in range(8):                                               # (its points move a little as it leans)
        W = Q @ R.T
        z = heights(ground, W[:, 0] + xy[0], W[:, 1] + xy[1])
        best = None
        for t in combinations(range(len(Q)), 3):
            T = np.c_[W[list(t), :2], np.ones(3)]
            if abs(np.linalg.det(T)) < 1e-6:
                continue
            c = np.linalg.solve(T, z[list(t)])
            over = np.c_[W[:, :2], np.ones(len(W))] @ c - z
            u = inside(W[list(t), :2], (0.0, 0.0))
            key = (max(0.0, -float(over.min())) > 1e-4, u < -1e-6, max(0.0, -float(over.min())), -u)
            if best is None or key < best[0]:
                best = key, c
        if best is None:
            break
        c = best[1]
        f, l = turned(heading, 0, 0)[:2, 0], turned(heading, 0, 0)[:2, 1]
        pitch = math.degrees(math.atan(c[0] * f[0] + c[1] * f[1]))
        roll = math.degrees(math.atan((c[0] * l[0] + c[1] * l[1]) * math.cos(math.radians(pitch))))
        R = turned(heading, pitch, roll)
    p = (0.0, 0.0) if best is None else (pitch, roll)
    W = Q @ R.T + (*xy, 0.0)
    z = float((heights(ground, W[:, 0], W[:, 1]) - W[:, 2]).max())
    W[:, 2] += z
    g = W[:, 2] - heights(ground, W[:, 0], W[:, 1])
    lean = lean_of(*p)
    S = Stand({}, tuple(((*xy, z) - R @ mid).tolist()), float(heading), *p, [Foot(f"{'left' if q[1] > 0 else 'right'} {i // 2 + 1}", "wheel" if d < .01 else "", round(float(d), 4), tuple(w.tolist())) for i, (q, d, w) in enumerate(zip(Q, g, W))], lean < .05)
    if lean >= .5:
        S.words.append(f"It has no legs that hold it level: it leans {lean:.0f}°, as the ground does")
    return S


# --------------------------------------------------------------------------------------------- the tool at a place
HANDS = ("slew", "swing", "raise", "knee", "knee_2", "offset", "stick", "out", "roll", "curl", "tilt_head", "rotor", "tilt_side")      # what brings a tool somewhere
LAZY = {"slew": .6, "swing": 3.0, "roll": 3.0, "out": 2.0, "rotor": .8, "offset": 3.0}      # how unwillingly a number changes, against the others
ARM_M = .8                              # metres a radian of a wrong direction counts as


@dataclass
class Reach:
    pose: dict                          # {"to_raise": …}: only what it may change
    off: float                          # metres the tool's point is from the place
    turned: float                       # degrees its edge, or the way it points, is off
    words: list = field(default_factory=list)
    anew: bool = False                  # it is no small move from the pose before: the words say so


SIGN = {"x": np.array((1.0, 0.0, 0.0)), "y": np.array((0.0, -1.0, 0.0)), "z": np.array((0.0, 0.0, 1.0))}      # as ``machine_arm``


class Arm:
    """A machine's arm as ``reach`` works it: only the parts that bring the tool somewhere."""
    def __init__(self, sp, free=None):
        from . import machine_frame as F
        self.lay = lay = F.FRAME.layout(sp)
        tool = lay.has.get("tool")
        self.ok = lay.tool_at is not None
        if not self.ok:
            return
        rig = lay.rig
        node, at = lay.tool_at
        self.point, self.along = np.asarray(at, float), (1.0, 0.0, 0.0)
        if tool is not None:
            v = lay.v("tool")
            lo, hi = tool.box(v)
            self.point = self.point + (tool.tip(v) if tool.tip is not None else (hi[0], (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
            node, self.along = tool.tip_on or node, tool.points
        self.node = node
        chain = []
        while node in rig.nodes:
            chain.append(rig.nodes[node])
            node = rig.nodes[node].on
        self.chain = chain[::-1]
        self.moves = [q for q in rig.moves if q.id in HANDS and q.hi > q.lo and (free is None or q.id in free or "to_" + q.id in free) and self.moves_it(rig, q, self.chain, rig.pose(lay.pose))]
        self.ids = [q.id for q in self.moves]
        self.lo, self.hi = np.array([q.lo for q in self.moves]), np.array([q.hi for q in self.moves])
        self.per = np.array([1.0 if q.unit == "m" else math.radians(1) * 3.0 for q in self.moves]) * [LAZY.get(q.id, 1.0) for q in self.moves]
        self.rest = p = rig.pose(lay.pose)
        zero = {**p, **{i: 0.0 for i in self.ids}}                    # every joint of an arm goes evenly with its numbers
        self.at0 = np.array([float(n.value(zero, None)) for n in self.chain])
        self.gain = np.array([[float(n.value({**zero, i: 1.0}, None)) - z for i in self.ids] for n, z in zip(self.chain, self.at0)]).reshape(len(self.chain), len(self.ids))

    @staticmethod
    def moves_it(rig, q, chain, p) -> bool:
        other = {**p, q.id: q.lo if p[q.id] > (q.lo + q.hi) / 2 else q.hi}
        return any(abs(n.value(p, None) - n.value(other, None)) > 1e-9 for n in chain)

    def solve(self, x, ways=False):
        """Where the tool is for the numbers ``x``: 4 x 4, from its place with all joints at zero. ``ways`` = also what each joint does: (turns about, through)."""
        M, out = np.eye(4), []
        for n, v in zip(self.chain, self.at0 + self.gain @ x):
            if n.how == "slide":
                w = M[:3, :3] @ np.asarray(n.way, float)
                out.append((None, w))
                M = M.copy()
                M[:3, 3] += w * v
            else:
                a, q, c, s = SIGN[n.how], np.asarray(n.at, float), math.cos(math.radians(v)), math.sin(math.radians(v))
                k, z = {"x": 0, "y": 1, "z": 2}[n.how], a[{"x": 0, "y": 1, "z": 2}[n.how]]
                i, j = (k + 1) % 3, (k + 2) % 3
                T = np.eye(4)
                T[i, i], T[j, j], T[i, j], T[j, i] = c, c, -s * z, s * z
                T[:3, 3] = q - T[:3, :3] @ q
                out.append((M[:3, :3] @ a, M[:3, :3] @ q + M[:3, 3]))
                M = M @ T
        return (M, out) if ways else M

    def state(self, M) -> tuple:
        return M[:3, :3] @ self.point + M[:3, 3], M[:3, :3] @ (0.0, 1.0, 0.0), M[:3, :3] @ np.asarray(self.along, float)


def reach(sp: dict, place, edge=None, into=None, before: Optional[dict] = None, stands: Optional[Stand] = None, free=None) -> Reach:
    """The arm's numbers that bring the tool's point – the middle of a bucket's edge – to ``place``: in the world when ``stands`` says how the machine stands, else in
    the machine's own coordinates. ``edge`` = the direction the edge lies along (either way round), ``into`` = the way the tool points (a bucket's teeth, a
    hammer's chisel). The answer is the one nearest to ``before`` (else to how the text has it), and comes from there without a jump."""
    return _reach(Arm(sp, free), place, edge, into, before, stands)


def _reach(a: Arm, place, edge=None, into=None, before=None, stands=None) -> Reach:
    if not a.ok or not a.moves:
        return Reach({}, float("inf"), 0.0, ["This machine has no arm that brings a tool to a place" if not a.ok else "Nothing of its arm may move"])
    if np.shape(place) != (3,) or any(q is not None and np.shape(q) != (3,) for q in (edge, into)):
        return Reach({}, float("inf"), 0.0, ["A place and a direction are three numbers each"])
    W = np.linalg.inv(stands.matrix()) if stands is not None else np.eye(4)
    goal = W[:3, :3] @ np.asarray(place, float) + W[:3, 3]
    ways = [None if q is None else W[:3, :3] @ (np.asarray(q, float) / max(np.linalg.norm(q), 1e-12)) for q in (edge, into)]
    if not np.isfinite(goal).all() or any(q is not None and (not np.isfinite(q).all() or np.linalg.norm(q) < .5) for q in ways):
        return Reach({}, float("inf"), 0.0, ["That is no place or no direction"])
    was = {k.removeprefix("to_"): float(v) for k, v in (before or {}).items() if v is not None and math.isfinite(v)}
    x0 = np.array([was.get(i, a.rest[i]) for i in a.ids], float)
    x0 = np.clip(x0, a.lo, a.hi)
    p, y, d = a.state(a.solve(x0))
    other = False

    def along(edge):
        """On its way there in small steps, so that it does not turn over."""
        far = float(np.linalg.norm(goal - p))
        turns = [(q, w) for q, w in ((y, edge), (d, ways[1])) if w is not None]
        n, x = min(40, max(1, math.ceil(far / .5), *(math.ceil(math.degrees(math.acos(max(-1.0, min(1.0, float(q @ w))))) / 20) for q, w in turns))), x0
        for k in range(1, n + 1):
            t = k / n
            x = _go(a, x, p + (goal - p) * t, [None if w is None else _between(q, w, t) for q, w in ((y, edge), (d, ways[1]))], x0, 60 if k == n else 6)
        return x, *_misses(a, x, goal, (edge, ways[1]))

    def there(q):
        return q[1] <= .002 and q[2] <= .2

    def far_from(q):
        return float(np.abs((q[0] - x0) * a.per).sum())
    first = ways[0] if ways[0] is None or y @ ways[0] >= 0 else -ways[0]      # an edge has no front end: the way round that is nearer
    best = along(first)
    if first is not None and (not there(best) or abs(float(y @ first)) < .35):
        got = along(-first)
        best = min((best, got), key=lambda q: (not there(q), far_from(q) if there(q) else q[1] + q[2] / 90))
    if not there(best):                                               # there may be a way from another pose
        turns = {"rotor": (0.0, 90.0, -90.0, 180.0), "tilt_head": (0.0,), "tilt_side": (0.0,)}
        seeds = []
        for k, t in enumerate((.5, .3, .7, .5, .3, .7, .6, .4, .85, .15, .5, .75)):
            z = np.array([turns[i][k % len(turns[i])] if i in turns else (-x0[n] if k % 2 and i == "slew" and abs(x0[n]) > 150 else x0[n]) if i in ("slew", "roll", "swing", "offset") else a.lo[n] + (a.hi[n] - a.lo[n]) * min(1.0, max(0.0, t + (.2 if (k >> n % 3) & 1 else -.2))) for n, i in enumerate(a.ids)])
            seeds.append(_aimed(a, np.clip(z, a.lo, a.hi), goal))
        got = []
        for n, z in enumerate(seeds):
            if n >= 6 and any(there(q) for q in got):
                break
            for e in (None,) if first is None else (first, -first):
                q = _go(a, z, goal, [e, ways[1]], x0, 50)
                got.append((q, *_misses(a, q, goal, (e, ways[1]))))
        if not any(there(q) for q in got) and np.linalg.norm(goal) < 1.1 * max(np.linalg.norm(a.state(a.solve(z))[0]) for z in seeds) + 1.0:
            r = np.random.default_rng(0)                              # it may be in reach all the same: other poses, until one comes there
            for _n in range(40):
                q = _go(a, _aimed(a, r.uniform(a.lo, a.hi), goal), goal, [first if _n % 2 or first is None else -first, ways[1]], x0, 50)
                got.append((q, *_misses(a, q, goal, ways)))
                if there(got[-1]):
                    break
        near = min(got, key=lambda q: q[1] + q[2] / 90)
        got = [q for q in got if there(q)]
        if got:
            best, other = min(got, key=far_from), before is not None
        elif near[1] + near[2] / 90 < best[1] + best[2] / 90 - .05:
            best, other = near, before is not None
    x, off, turned_ = best
    lost = sum(v is not None and not math.isfinite(v) for v in (before or {}).values())
    words = ["A number of the pose it comes from is missing: it is left out"] if lost else []
    if off > .02 or turned_ > 1.0:
        ends = [f"{q.label[:1].lower() + q.label[1:]} {v:.4g} {q.unit}".replace(" °", "°") for q, v in zip(a.moves, x) if min(v - q.lo, q.hi - v) < 1e-3 * (q.hi - q.lo)]
        tool = a.lay.has.get("tool")
        what = (tool.label if tool else "The arm's end")
        miss = f"{what} stays {off:.2f} m away from that place" if off > .02 else f"{what} comes there, but {turned_:.0f}° off the direction asked for"
        words.append(miss + (". At its end: " + ", ".join(ends) if ends else ""))
    if other:
        words.append("From the pose before it does not come there without a break: the arm has to be lifted and set down anew")
    return Reach({"to_" + i: round(float(v), 4) for i, v in zip(a.ids, x)}, off, turned_, words, other)


def _aimed(a, x, goal) -> np.ndarray:
    """The upper part turned so that the arm points at the place."""
    if "slew" not in a.ids:
        return x
    k = a.ids.index("slew")
    q = next(n for n in a.chain if n.id == "upper").at if any(n.id == "upper" for n in a.chain) else (0.0, 0.0, 0.0)
    p = a.state(a.solve(x))[0]
    d = math.degrees(math.atan2(goal[1] - q[1], goal[0] - q[0]) - math.atan2(p[1] - q[1], p[0] - q[0]))
    x = x.copy()
    v = (x[k] + d + 180) % 360 - 180
    x[k] = min(a.hi[k], max(a.lo[k], v))
    return x


def _between(q, w, t):
    v = q * (1 - t) + w * t
    s = np.linalg.norm(v)
    return w if s < .2 else v / s


def _misses(a, x, goal, ways) -> tuple:
    p, y, d = a.state(a.solve(x))
    turned_ = [math.degrees(math.atan2(np.linalg.norm(np.cross(q, w)), abs(q @ w) if edge else q @ w)) for q, w, edge in ((y, ways[0], True), (d, ways[1], False)) if w is not None]
    return float(np.linalg.norm(goal - p)), max(turned_, default=0.0)


def _go(a, x, goal, ways, x0, rounds) -> np.ndarray:
    """Least squares with limits, and among the answers the one nearest to ``x0``."""
    def off(x, slopes=False):
        M = a.solve(x, slopes)
        M, joints = M if slopes else (M, ())
        p, y, d = a.state(M)
        E, J = [p - goal], []
        dirs = [(q, w) for q, w in ((y, ways[0]), (d, ways[1])) if w is not None]
        for q, w in dirs:
            c = float(q @ w)
            r = q - w * c
            E.append(ARM_M * (r if c > 0 else r / max(np.linalg.norm(r), 1e-3)))
        if not slopes:
            return np.concatenate(E)
        for axis, q in joints:
            row = [q if axis is None else np.cross(axis, p - q)]
            for u, w in dirs:
                c = float(u @ w)
                du = np.zeros(3) if axis is None else np.cross(axis, u)
                r, dr = u - w * c, du - w * float(du @ w)
                if c <= 0:
                    n = max(np.linalg.norm(r), 1e-3)
                    dr = dr / n - r * float(r @ dr) / n ** 3
                row.append(ARM_M * dr)
            J.append(np.concatenate(row) * (1.0 if axis is None else math.pi / 180))
        return np.concatenate(E), np.array(J).T @ a.gain / a.per
    (e, J), lam, own = off(x, True), 1e-4, x0
    size = lambda e: float(e @ e)                                     # noqa: E731
    I = np.eye(len(x))
    for _k in range(rounds):
        held, back = np.zeros(len(x), bool), (own - x) * a.per
        for _n in range(len(x)):
            j = np.where(held, 0.0, 1.0) * J
            A = np.linalg.solve(j.T @ j + lam * I, j.T)
            s = -A @ e + np.where(held, 0.0, 1.0) * (back - A @ (j @ back))       # what does not move the tool goes back towards x0
            z = x + s / a.per
            out = ~held & ((z < a.lo - 1e-9) & (x <= a.lo + 1e-9) | (z > a.hi + 1e-9) & (x >= a.hi - 1e-9))
            if not out.any():
                break
            held |= out
        s *= min(1.0, 1.2 / max(np.abs(s).max(), 1e-9))
        z = np.clip(x + s / a.per, a.lo, a.hi)
        f = off(z)
        if size(f) <= size(e) + 1e-9 or size(f) < 1e-10:
            step = float(np.abs((z - x) * a.per).max())
            x, lam = z, max(lam * .3, 1e-10)
            if step < 1e-6:
                break
            e, J = off(x, True)
        else:
            lam *= 10
            own = own if lam < 1 else x                               # (going back is what stands in the way)
            if lam > 1e4:
                break
    return x


# --------------------------------------------------------------------------------------------- walking
EVERY = .04                             # metres between two rows while it moves
SPEED = {"roll": 1.0, "pull": .30, "push": .30, "lower": .40}      # metres a second
BITE = .08                              # metres the teeth stand in the ground
HELD = (4.4, 4.0, 4.8, 5.2, 3.7)        # metres before the middle where the bucket holds at the end of a pull (at scale 1), best first
CARRY = {"raise": 40.0, "stick": -95.0, "curl": -70.0, "out": 0.0, "slew": 0.0}


@dataclass
class Row:
    """One moment. Between two rows every number runs evenly."""
    t: float
    place: tuple
    heading: float
    pitch: float
    roll: float
    pose: dict
    wheels: dict                        # {leg: degrees rolled since the start, forward +}
    down: tuple                         # the legs that stand
    bucket: bool                        # it holds the ground
    what: str
    at: Optional[tuple] = None          # where it holds, in the world
    middle: tuple = ()                  # x, y of the middle of its frame

    def matrix(self) -> np.ndarray:
        M = np.eye(4)
        M[:3, :3], M[:3, 3] = turned(self.heading, self.pitch, self.roll), self.place
        return M


@dataclass
class Walk:
    rows: list
    words: list                         # what one should know
    why: str = ""                       # why it does not come there; ``rows`` go as far as it comes


class _Way:
    """The way from one place to another, worked out every ``ds`` metres: how it leans there, and between which heights its frame may be."""
    def __init__(self, m, ground, start, end):
        self.m, self.ground = m, ground
        a, b = np.asarray(start, float)[:2], np.asarray(end, float)[:2]
        self.long = float(np.linalg.norm(b - a))
        self.n = max(1, math.ceil(self.long / EVERY - 1e-9))
        self.s = np.linspace(0, self.long, self.n + 1)
        self.u = (b - a) / max(self.long, 1e-9)
        self.xy = a + self.s[:, None] * self.u
        self.heading = math.degrees(math.atan2(self.u[1], self.u[0]))
        self.lifts = np.linspace(*m.legs[0].updown, 60)
        self.lean_more = np.zeros(self.n + 1)
        self.known, self.short = {}, {}
        self.bad = np.zeros((self.n + 1, 4), bool)                    # places where a leg finds no hold after all
        self.leaning()
        self.rows()
        for _n in range(3):                                           # over the edge of a slope the wheels are further apart in height than the slope says
            all4 = _between_all(self, (0, 1, 2, 3))
            lack = np.where((np.abs(self.along) > .15) & (self.lo.max(1) < 9e7) & (self.hi.min(1) > -9e7), np.maximum(0.0, all4[0] - all4[1]), 0.0)
            if not (lack > 0).any() or lack.max() > 1.2:
                break
            w = abs(m.legs[0].pin[0] - m.legs[2].pin[0]) + 2 * m.legs[0].hang
            self.lean_more += np.sign(self.along) * (lack > 0) * (np.degrees(np.arctan(lack / w)) + 1.0)
            self.leaning()
            self.rows()

    def leaning(self) -> None:
        """How it leans along the way: as the slope asks, seen over four metres each way (a ditch is no slope), evenly changing."""
        m, w = self.m, self.m.legs[0]
        side = np.array([-self.u[1], self.u[0]])
        y = abs(w.pin[1]) + w.aside + w.wheel_out
        t = np.linspace(-5.0, 5.0, 41)
        q = np.arange(-7.5, self.long + 7.5 + .25, .25)
        Z = []
        for e in (1, -1):
            z = heights(self.ground, *(self.xy[0] + q[:, None] * self.u + e * y * side).T)
            for far in (np.max, np.min):                              # a hole less than four metres wide is no slope: filled up for this
                z = far(np.lib.stride_tricks.sliding_window_view(np.pad(z, 8, mode="edge"), 17), 1)
            Z.append(np.interp(self.s[:, None] + t, q, np.where(z > HOLE / 2, z, np.nan)))
        i, j = np.triu_indices(len(t), 12)


        def middle(a):                                                # (what is steeper than 70° is an edge)
            a = np.where(np.abs(a) < 2.75, a, np.nan)
            a[~np.isfinite(a).any(1)] = 0.0
            return np.nanmedian(a, 1)
        along = middle(np.concatenate([(z[:, j] - z[:, i]) / (t[j] - t[i]) for z in Z], 1))
        across = middle((Z[0] - Z[1]) / (2 * y))
        self.along, self.across = along, across
        self.down = (along < -math.tan(math.radians(5.0)))
        self.slope = np.degrees(np.arctan(np.hypot(along, across)))
        P = np.zeros((len(self.s), 2))
        P[:, 0] = self.lean_more
        known = {}
        for k in range(len(self.s)):
            if self.slope[k] < 1:
                continue
            way = round(math.degrees(math.atan2(across[k], along[k])) / 15) * 15
            if way not in known:
                known[way] = min(levels_to(m, way), levels_to(m, way + 7), levels_to(m, way - 7))
            more = self.slope[k] - known[way] + 3.0
            if more > 0:
                P[k] += more * along[k] / math.tan(math.radians(self.slope[k])), more * across[k] / math.tan(math.radians(self.slope[k]))
        self.even = np.concatenate([[0.0], np.cumsum((along[1:] + along[:-1]) / 2 * np.diff(self.s))])      # the slope as a whole, as a height
        r = round(1.5 / EVERY)
        if len(P) > 1:
            wide = np.pad(P, ((2 * r, 2 * r), (0, 0)), "edge")
            top = np.stack([wide[i:i + len(P) + 2 * r] for i in range(2 * r + 1)])
            most = np.take_along_axis(top, np.abs(top).argmax(0)[None], 0)[0]     # the most within 1.5 m each way …
            c = np.concatenate([np.zeros((1, 2)), np.cumsum(most, 0)])
            P = (c[2 * r + 1:] - c[:-2 * r - 1])[:len(P)] / (2 * r + 1)           # … evened out
        self.pitch, self.roll = P[:, 0], P[:, 1]
        self.R = turned(np.full(len(P), self.heading), self.pitch, self.roll)

    def rows(self) -> None:
        """For every place and leg: how far out to the side the leg goes at each angle so that its wheel keeps to its line, and the frame's height then."""
        m, n = self.m, len(self.s)
        side = np.array([-self.u[1], self.u[0], 0.0])
        self.sides, self.high, self.tops = [], [], []
        for g in m.legs:
            want = g.wheel(5.0, 0.0, 0.0)[1]                           # its line, metres beside the middle
            S = np.zeros((n, len(self.lifts)))
            for _k in range(5):
                f = (self._w(g, S) * side).sum(-1) - want
                d = ((self._w(g, S + .5) * side).sum(-1) - want - f) / .5
                S = np.clip(S - f / np.where(np.abs(d) < 1e-6, 1e-6, d), *g.sideways)
            f = (self._w(g, S) * side).sum(-1) - want
            P = np.stack([g.tyre(self.lifts, S[k], 0.0, .5) for k in range(n)]) - m.mid
            W = np.einsum("nab,nlpb->nlpa", self.R, P)
            H = (heights(self.ground, W[..., 0] + self.xy[:, None, None, 0], W[..., 1] + self.xy[:, None, None, 1]) - W[..., 2]).max(-1)
            H[H < HOLE / 2] = np.nan                                   # there is no ground
            H[np.abs(f) > .004] = np.nan                               # it does not get to its line there
            T = H
            if g.foot:                                                 # its foot, drawn up, must stay off the ground beside it
                P = np.stack([g.sole(self.lifts, S[k], -g.foot[5]) for k in range(n)]) - m.mid
                W = np.einsum("nab,nlpb->nlpa", self.R, P)
                Hs = (heights(self.ground, W[..., 0] + self.xy[:, None, None, 0], W[..., 1] + self.xy[:, None, None, 1]) - W[..., 2]).max(-1)
                T = np.fmax(H, Hs)
                H = np.where(Hs > H - .02, np.nan, H)
            self.tops.append(T)
            self.sides.append(S)
            self.high.append(H)
        self.belly = np.array([float(m.over(self.ground, self.xy[k], self.R[k])) for k in range(n)])
        with np.errstate(all="ignore"):
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                self.lo, self.hi = np.stack([np.nanmin(H, 1) for H in self.high], 1), np.stack([np.nanmax(H, 1) for H in self.high], 1)
                self.off = np.nan_to_num(np.stack([np.nanmin(H, 1) for H in self.tops], 1), nan=-1e9)
        self.lo, self.hi = np.where(np.isfinite(self.lo), self.lo, 1e8), np.where(np.isfinite(self.hi), self.hi, -1e8)

    def _w(self, g, S):
        """The wheel's middle seen from the frame's, in the world's directions: (places, lifts, 3)."""
        P = g.wheel(np.broadcast_to(self.lifts, S.shape), S, 0.0) - self.m.mid
        return np.einsum("nab,nlb->nla", self.R, P)

    def contact(self, i, k, z, near) -> Optional[tuple]:
        """(lift, side) with which leg ``i`` stands at place ``k`` with the frame's middle at ``z``."""
        key = i, k, round(z, 6)
        if key not in self.known:
            self.known[key] = self._contact(i, k, z, near)
        return self.known[key]

    def _contact(self, i, k, z, near) -> Optional[tuple]:
        g, H, L = self.m.legs[i], self.high[i][k] - z, self.lifts
        with np.errstate(invalid="ignore"):
            hit = np.flatnonzero(((H[:-1] <= 0) != (H[1:] <= 0)) & np.isfinite(H[:-1]) & np.isfinite(H[1:]))
        for j in sorted(hit, key=lambda j: abs(L[j] - near)):
            x = _root(lambda x: self.high_at(g, k, x, i)[1] - z, L[j], L[j + 1], *g.updown)
            if x is not None:
                return x, self.high_at(g, k, x, i)[0]
        return None

    def high_at(self, g, k, lift, i) -> tuple:
        """(side, the frame's height) for one angle of a leg."""
        side = float(np.interp(lift, self.lifts, self.sides[i][k]))
        want, across = g.wheel(5.0, 0.0, 0.0)[1], np.array([-self.u[1], self.u[0], 0.0])
        for _n in range(3):
            f = (self.R[k] @ (g.wheel(lift, side) - self.m.mid)) @ across - want
            d = ((self.R[k] @ (g.wheel(lift, side + .5) - self.m.mid)) @ across - want - f) / .5
            side = min(g.sideways[1], max(g.sideways[0], side - f / (d if abs(d) > 1e-6 else 1e-6)))
        return side, rests(self.m, g, self.ground, self.xy[k], self.R[k], lift, side)[0]

    def wheel(self, i, k, lift, side, z) -> np.ndarray:
        return self.R[k] @ (self.m.legs[i].wheel(lift, side) - self.m.mid) + (*self.xy[k], z)


FRONT, REAR = (0, 1), (2, 3)


def steps(sp: dict, start, end, ground) -> Walk:
    """The machine from ``start`` to ``end`` (x, y of the middle of its frame), straight on. On easy ground it rolls; up a steep slope and over a ditch it walks: the
    bucket set in the ground, the front legs up, the arm pulls while the rear wheels roll, the front legs down – and over a hole the rear legs the same way,
    the upper part turned round, the arm pushing."""
    m = Legged(sp)
    if not m.legs:
        return Walk([], [], "Only a machine on legs walks; this one drives")
    if not np.isfinite(np.asarray([*start[:2], *end[:2]], float)).all():
        return Walk([], [], "That is no way: a place on it is not a number")
    w = _Way(m, ground, start, end)
    if w.long < 1e-6:
        return Walk([], [], "It is there already")
    arm, best, ends = Arm(sp), None, None
    for _n in range(12):
        plan, z, upto = _plan(w)
        ends = upto if ends is None and plan is not None else ends    # how far the ground lets it, whatever the arm does
        if plan is None:
            best = best or ([], _stuck(w, 0), 0)
            break
        try:
            got = _Walker(w, z, arm).go(plan), "" if upto == w.n else _stuck(w, upto), upto
        except _No as e:
            got = e.args[1], e.args[0], e.args[2]
        if best is None or got[2] > best[2] or not got[1]:
            best = got
        if got[2] == upto:
            break
        kind, a, b = next(q for q in plan if q[1] == got[2])          # the arm does not come that far: a shorter pull from there
        w.short[kind, a] = max(0, round((b - a) * .7) if b - a > 12 else 0)
    rows, why, words = best[0], best[1], []
    if why and ends not in (None, w.n):
        why = _stuck(w, ends, best[2])
    if len(w.slope) and w.slope.max() > 45.5:
        words.append(f"The way is up to {w.slope.max():.0f}° steep; real ones go to about 45°")
    lean = max((lean_of(r.pitch, r.roll) for r in rows), default=0.0)
    if lean >= 1:
        words.append(f"On its way it leans up to {lean:.0f}°: its legs level no more than that")
    return Walk(rows, words, why)


class _No(Exception):
    pass


def _between_all(w, legs, off=()) -> tuple:
    """(lowest, highest) of the frame's middle per place with ``legs`` on the ground and the others ``off`` it, everything clear."""
    lo = np.maximum(np.maximum(w.lo[:, list(legs)].max(1), w.belly), w.off[:, list(off)].max(1) + .03 if off else -1e9) + .006
    return lo, w.hi[:, list(legs)].min(1) - .006


def _plan(w) -> tuple:
    """``_first`` until every leg of it finds its hold."""
    for _n in range(40):
        plan, z, last = _first(w)
        if plan is None:
            return plan, z, last
        q = {i: {k: w.contact(i, k, z[k], 5.0) for kind, a, b in plan for k in range(a, b + 1) if kind in ("roll", "lower") or k in (a, b) or i in (REAR if kind == "pull" else FRONT)} for i in range(4)}
        fails = {(k + e, i) for i, c in q.items() for k in c if k + 1 in c and c[k] and c[k + 1] and abs(c[k][0] - c[k + 1][0]) > 9 for e in (0, 1)}      # it would roll up a wall
        fails |= {(k, i) for kind, a, b in plan for k in range(a, b + 1) for i in ((0, 1, 2, 3) if kind in ("roll", "lower") or k in (a, b) else REAR if kind == "pull" else FRONT) if w.contact(i, k, z[k], 5.0) is None}
        if not fails:
            break
        for k, i in fails:
            w.bad[k, i] = True
    return plan, z, last


def _first(w) -> tuple:
    """([(kind, from place, to place)], the frame's height at every place, how far it comes): the way in as few pulls as it goes. Kinds: roll, lower (all four, held from above), pull (front legs up), push (rear legs up)."""
    all4, pull, push = _between_all(w, (0, 1, 2, 3)), _between_all(w, REAR, FRONT), _between_all(w, FRONT, REAR)
    ok = {k: (a <= b) & (w.slope <= MOST) for k, (a, b) in (("roll", all4), ("pull", pull), ("push", push))}
    rough = np.zeros((w.n + 1, 4), bool)
    for i in range(4):                                                # a wheel that stands does not roll over an edge or down a wall
        mid = np.where((w.lo[:, i] < 9e7) & (w.hi[:, i] > -9e7), (w.lo[:, i] + w.hi[:, i]) / 2, 1e6)
        jump = np.abs(np.diff(mid) - np.diff(w.even)) > STEEP * EVERY
        jump = np.concatenate([[False], jump]) | np.concatenate([jump, [False]])
        rough[:, i] = jump | np.concatenate([[False], jump[:-1]]) | np.concatenate([jump[1:], [False]]) | w.bad[:, i]
    ok["roll"] &= ~rough.any(1)
    ok["pull"] &= ~rough[:, list(REAR)].any(1)
    ok["push"] &= ~rough[:, list(FRONT)].any(1)
    easy = ok["roll"] & (w.slope <= EASY)
    ok["lower"] = ok["roll"] & w.down                                 # down a steep slope on all four, its bucket holding it from above
    if not ok["roll"][0]:
        return None, None, 0
    far, cost, come = round(STROKE * w.m.legs[0].long / 1.46 / EVERY), np.full(w.n + 1, np.inf), {}
    cost[0] = 0
    for k in range(w.n):
        if not np.isfinite(cost[k]):
            continue
        if easy[k] and easy[k + 1] and cost[k] + EVERY < cost[k + 1]:
            cost[k + 1], come[k + 1] = cost[k] + EVERY, ("roll", k)
        for kind, dear in (("lower", 5.0), ("pull", 6.0), ("push", 12.0)):
            for j in range(k + 1, min(w.n, k + w.short.get((kind, k), far)) + 1):
                if not ok[kind][j]:
                    break
                c = cost[k] + dear + (j - k) * EVERY + (2.0 * ((j - k) * EVERY > 1.6 * w.m.legs[0].long / 1.46))
                if ok["roll"][j] and c < cost[j]:
                    cost[j], come[j] = c, (kind, k)
    last = int(np.flatnonzero(np.isfinite(cost)).max())
    if last == 0:
        return None, None, 0
    plan, k = [], last
    while k:
        kind, a = come[k]
        if plan and kind == "roll" and plan[-1][0] == "roll":
            plan[-1] = ("roll", a, plan[-1][2])
        else:
            plan.append((kind, a, k))
        k = a
    plan = plan[::-1]
    # the height of the frame: within what every stretch allows, as even as that goes
    lo, hi = np.full(w.n + 1, -1e9), np.full(w.n + 1, 1e9)
    for kind, a, b in plan:
        q = {"roll": all4, "lower": all4, "pull": pull, "push": push}[kind]
        lo[a:b + 1], hi[a:b + 1] = np.maximum(lo[a:b + 1], q[0][a:b + 1]), np.minimum(hi[a:b + 1], q[1][a:b + 1])
        for e in (a, b):
            lo[e], hi[e] = max(lo[e], all4[0][e]), min(hi[e], all4[1][e])
    lo, hi = lo[:last + 1], hi[:last + 1]
    rest = np.array([[np.interp(5.0, w.lifts, w.high[i][k]) for i in range(4)] for k in range(last + 1)])
    want = np.where(np.isfinite(rest).all(1), np.nan_to_num(rest, nan=0).mean(1), (lo + hi) / 2)
    want = np.clip(want, lo + .15 * (hi - lo), hi - .15 * (hi - lo))
    z = want.copy()
    for _n in range(300 if last > 1 else 0):
        q = np.pad(z, 3, mode="reflect", reflect_type="odd") if last > 3 else np.pad(z, 3, mode="edge")
        q = np.convolve(q, np.ones(7) / 7, "valid")
        z = np.clip(.97 * q + .03 * want, lo, hi)
    return plan, z, last


def _stuck(w, k, here=None) -> str:
    """Why it does not come further than place ``k`` (``here`` = where it did stop)."""
    here = k if here is None else here
    at = f"after {w.s[here]:.1f} m" if here else "at its start"
    j = min(k + 1, w.n)
    G = [heights(w.ground, *(w.xy[j] + (turned(w.heading, 0, 0) @ (g.wheel(5.0) - w.m.mid))[:2])[:, None])[0] for g in w.m.legs]
    if not here and max(G) < HOLE / 2:
        return "There is no ground under its wheels where it starts"
    if w.slope[max(0, k - 5):j + 6].max() > MOST:
        return f"It comes no further {at}: the slope there is {w.slope[max(0, k - 5):j + 6].max():.0f}°"
    far = STROKE * w.m.legs[0].long / 1.46
    side = math.degrees(math.atan(abs(w.across[max(0, k - 5):j + 6]).max()))
    if side > 30:
        return f"It comes no further {at}: it goes across a slope of {side:.0f}° there, and its front feet would drag over the ground"
    hang = {}
    for name, legs in (("front", FRONT), ("rear", REAR)):
        q = w.hi[k:, list(legs)].min(1) < np.maximum(np.where(w.lo[k:] > 9e7, -1e9, w.lo[k:]).max(1), w.belly[k:])
        if q.any():
            a = int(np.argmax(q))
            b = a + int(np.argmin(q[a:])) if not q[a:].all() else len(q)
            hang[name] = (b - a) * EVERY
    if hang:
        most = max(hang.values())
        return f"It comes no further {at}: its {min(hang, key=lambda n: -hang[n])} wheels would hang over a hole for {most:.1f} m, and one pull of the arm brings it on {far:.1f} m at most"
    for i, g in enumerate(w.m.legs):
        if w.lo[j, i] > 9e7:
            return f"It comes no further {at}: the leg {g.name} does not get its wheel to its line there"
    return f"It comes no further {at}: the ground there goes up or down more than its legs take up"


class _Walker:
    """Puts the plan into rows."""
    def __init__(self, w, z, arm):
        self.w, self.z, self.arm, self.rows, self.t = w, z, arm, [], 0.0
        m = w.m
        self.lift, self.side = {}, {}
        self.roll, self.at = {g.id: 0.0 for g in m.legs}, {}
        self.k = 0
        for i in range(4):
            self.touch(i, 0)
        self.hand = {}
        if arm.ok:
            x = {**{i: v for i, v in arm.rest.items() if i in arm.ids}, **{i: v for i, v in CARRY.items() if i in arm.ids}}
            self.hand = {i: float(min(q.hi, max(q.lo, x[i]))) for q in arm.moves for i in (q.id,)}
        self.scale = m.legs[0].long / 1.46
        self.held = None
        self.hold_at = None

    def touch(self, i, k) -> None:
        g = self.w.m.legs[i]
        c = self.w.contact(i, k, self.z[k], self.lift.get(i, 5.0))
        if c is None:
            raise _No(f"It comes no further after {self.w.s[k]:.1f} m: the wheel {g.name} finds no hold on the ground there", self.rows, self.k)
        self.lift[i], self.side[i] = c

    def row(self, what, down, dt) -> None:
        w, k = self.w, self.k
        if self.rows:                                                 # no leg goes faster than 25° a second, however it stands
            was = self.rows[-1].pose
            dt = max(dt, *(abs(self.lift[i] - was["to_lift_" + g.id]) / 25 for i, g in enumerate(w.m.legs)))
            dt = max(dt, abs(self.z[k] - self.was) / .4, float(np.linalg.norm(np.subtract((*w.xy[k], self.z[k]), (*self.rows[-1].middle, self.was)))) / 1.2)
        self.was = self.z[k]
        self.t += dt
        pose = {}
        for i, g in enumerate(w.m.legs):
            pose["to_lift_" + g.id], pose["to_side_" + g.id], pose["to_turn_" + g.id] = round(self.lift[i], 3), round(self.side[i], 3), 0.0
            if g.foot:
                pose["to_foot_" + g.id] = 0.0
            at = w.wheel(i, k, self.lift[i], self.side[i], self.z[k])
            was = self.at.get(i)
            if was is not None and i in down and i in was[1]:
                d = at - was[0]
                self.roll[g.id] += math.degrees(math.copysign(float(np.linalg.norm(d)), float(d[:2] @ w.u)) / g.r)
            self.at[i] = (at, down)
        pose.update({"to_" + i: round(v, 3) for i, v in self.hand.items()})
        place = np.array((*w.xy[k], self.z[k])) - w.R[k] @ w.m.mid
        self.rows.append(Row(round(self.t, 3), tuple(place.tolist()), w.heading, float(w.pitch[k]), float(w.roll[k]), pose, dict(self.roll), tuple(w.m.legs[i].id for i in down), self.held is not None, what, None if self.held is None else tuple(self.held.tolist()), tuple(w.xy[k].tolist())))

    def go(self, plan) -> list:
        self.row("stands", (0, 1, 2, 3), 0.0)
        for kind, a, b in plan:
            if kind == "roll":
                self.carry()
                for k in range(a + 1, b + 1):
                    self.k = k
                    for i in range(4):
                        self.touch(i, k)
                    self.row("rolls", (0, 1, 2, 3), EVERY / SPEED["roll"])
            else:
                self.stroke(kind, a, b)
        self.carry()
        self.row("stands", (0, 1, 2, 3), .5)
        self.between()
        return self.feet_up()

    def between(self) -> None:
        """More rows where a wheel rolls over an edge: halfway between two rows it would hang over it, or go through it."""
        w, legs, new, more = self.w, self.w.m.legs, [self.rows[0]], dict.fromkeys(self.roll, 0.0)

        def mix(a, b, t):
            f = lambda x, y: x + (y - x) * t                          # noqa: E731
            return Row(f(a.t, b.t), tuple(f(np.array(a.place), np.array(b.place)).tolist()), a.heading, f(a.pitch, b.pitch), f(a.roll, b.roll), {k: f(v, b.pose[k]) for k, v in a.pose.items()}, {k: f(v, b.wheels[k]) for k, v in a.wheels.items()},
                       tuple(i for i in a.down if i in b.down), a.bucket and b.bucket, b.what, b.at, tuple(f(np.array(a.middle), np.array(b.middle)).tolist()))

        def exact(c):
            """The wheels of a row put on the ground, looked at closely; how far they were off."""
            R = turned(c.heading, c.pitch, c.roll)
            z, off = (np.array(c.place) + R @ w.m.mid)[2], 0.0
            for g in legs:
                if g.id not in c.down:
                    continue
                high = lambda x, side=c.pose["to_side_" + g.id], g=g: rests(w.m, g, w.ground, c.middle, R, x, side)[0] - z      # noqa: E731,B023
                x = c.pose["to_lift_" + g.id]
                e = abs(high(x))
                if e > .003:
                    for d in (.6, 1.5, 3.5):
                        q = _root(high, max(g.updown[0], x - d), min(g.updown[1], x + d), *g.updown)
                        if q is not None:
                            c.pose["to_lift_" + g.id], off = round(q, 3), max(off, e)
                            break
                    else:                                             # beside a sheer edge it stands on it or below it, nothing between: lifted clear, not standing
                        y = x
                        while high(y) > 0 and y > max(g.updown[0], x - 12):
                            y -= .5
                        if high(y) <= 0 < high(x):
                            a, b = y, min(x, y + .5)
                            for _n in range(8):
                                q = (a + b) / 2
                                a, b = (q, b) if high(q) <= 0 else (a, q)
                            y = a
                        if y != x:
                            c.pose["to_lift_" + g.id], off = round(y, 3), max(off, e)
                        if high(y) < -.008:
                            c.down = tuple(i for i in c.down if i != g.id)
            return off

        def settle(a, b, deep):
            """The rows between ``a`` and ``b``."""
            c = mix(a, b, .5)
            off = exact(c)
            if not off:
                return []
            return [c] if deep < 1 or off < .006 else [*settle(a, c, deep - 1), c, *settle(c, b, deep - 1)]
        L = np.array([[r.pose["to_lift_" + g.id] for g in legs] for r in self.rows])
        for k in range(1, len(self.rows)):
            a, b = self.rows[k - 1], self.rows[k]
            bend = max((np.abs(L[j + 1] - 2 * L[j] + L[j - 1]).max() for j in range(k - 3, k + 3) if 0 < j < len(L) - 1), default=0.0)
            if a.middle != b.middle and bend > .15:
                exact(b)
                new += settle(a, b, 2)
            new.append(b)
        late, was = 0.0, new[0].t
        for a, b in zip(new, new[1:]):                                # what each wheel rolled, anew; and in the time its legs need
            need = max(abs(b.pose["to_lift_" + g.id] - a.pose["to_lift_" + g.id]) for g in legs) / 40
            late += max(0.0, need - (b.t - was))
            was, b.t = b.t, b.t + late
            for g in legs:
                if g.id in a.down and g.id in b.down:
                    d = np.subtract(*(r.matrix()[:3, :3] @ g.wheel(r.pose["to_lift_" + g.id], r.pose["to_side_" + g.id]) + r.place for r in (b, a)))
                    more[g.id] += math.degrees(math.copysign(float(np.linalg.norm(d)), float(d[:2] @ w.u)) / g.r)
            b.wheels = dict(more)
        self.rows = new

    def feet_up(self) -> list:
        """The front feet drawn up where the ground beside their wheels asks for it, in time and evenly."""
        for g in self.w.m.legs:
            if not g.foot:
                continue
            need = np.array([-tuck(self.w.m, g, self.w.ground, r.middle, turned(r.heading, r.pitch, r.roll), (np.array(r.place) + r.matrix()[:3, :3] @ self.w.m.mid)[2], r.pose["to_lift_" + g.id], r.pose["to_side_" + g.id]) for r in self.rows])
            if need.max() <= 0:
                continue
            view = np.lib.stride_tricks.sliding_window_view
            need = view(np.pad(need, 8, mode="edge"), 17).max(1)
            need = np.convolve(np.pad(need, 7, mode="edge"), np.ones(15) / 15, "valid")
            for r, v in zip(self.rows, need):
                r.pose["to_foot_" + g.id] = -min(g.foot[5], round(float(v), 3))
        return self.rows

    # ---- one pull or push
    def stroke(self, kind, a, b) -> None:
        w, full = self.w, (0, 1, 2, 3)
        up, on = {"pull": (FRONT, REAR), "push": (REAR, FRONT), "lower": ((), full)}[kind]
        front = kind == "pull" and not w.down[a:b + 1].all()          # down a slope the bucket holds above it, whichever legs go up
        try:
            hands = self.hold(front, a, b)
        except _No:
            if kind == "lower":
                raise
            front = not front
            hands = self.hold(front, a, b)
        # the arm goes there: lifted, turned round, set down
        self.release()
        over = {**self.hand, **{i: v for i, v in CARRY.items() if i in self.hand}, "slew": hands[0]["slew"]}
        over = {i: float(np.clip(v, self.arm.lo[self.arm.ids.index(i)], self.arm.hi[self.arm.ids.index(i)])) for i, v in over.items()}
        turn = abs(over["slew"] - self.hand["slew"])
        lifted = {**over, "slew": self.hand["slew"]}
        if any(abs(lifted[i] - self.hand[i]) > .5 for i in lifted):
            self.over(lifted, "arm up", 1.2)
        if turn > .5:
            self.hand = over
            self.row("upper part turns", full, max(.8, turn / 45))
        above = {**hands[0], "raise": float(min(self.arm.hi[self.arm.ids.index("raise")], hands[0]["raise"] + 9.0))}
        self.over(above, "arm out", 1.6)
        self.hand = hands[0]
        self.held = self.hold_at
        self.row("bucket set in the ground", full, .8)
        # the legs that go up: one angle that is clear of the ground all the way
        most = {}
        for i in up:
            clear = min(self.free(i, k) for k in range(a, b + 1))
            most[i] = min(clear, self.lift[i])
        if any(most[i] < self.lift[i] - 1e-6 for i in up):
            for i in up:
                self.lift[i] = most[i]
                self.side[i] = w.high_at(w.m.legs[i], self.k, most[i], i)[0]
            self.row(("front" if kind == "pull" else "rear") + " legs up", on, 1.4)
        for n, k in enumerate(range(a + 1, b + 1), 1):
            self.k, self.hand = k, hands[n]
            for i in on:
                self.touch(i, k)
            for i in up:
                self.side[i] = w.high_at(w.m.legs[i], k, self.lift[i], i)[0]
            self.row("the arm lets it down" if w.down[k] and not front else "the arm pulls" if front else "the arm pushes", on, EVERY / SPEED[kind])
        if not up:
            return
        for i in up:
            self.touch(i, b)
        self.row(("front" if kind == "pull" else "rear") + " legs down", full, 1.4)

    def clear(self, a, b, t=(.1, .9)) -> float:
        """How far the tool stays above the ground while the arm goes from ``a`` to ``b``."""
        w, k = self.w, self.k
        P = np.array([self.arm.state(self.arm.solve(a + (b - a) * q))[0] for q in np.linspace(*t, 9)])
        P = (P - w.m.mid) @ w.R[k].T + (*w.xy[k], self.z[k])
        return float((P[:, 2] - heights(w.ground, P[:, 0], P[:, 1])).min())

    def over(self, hand, what, dt) -> None:
        """The arm to ``hand``, higher on its way there when the ground is in between."""
        ids, clear = self.arm.ids, self.clear
        was, now = (np.array([h[i] for i in ids]) for h in (self.hand, hand))
        j = ids.index("raise")
        if clear(was, now) < .05:
            best = clear(was, now), None
            for up in range(5, 61, 5):
                mid = (was + now) / 2
                mid[j] = min(self.arm.hi[j], mid[j] + up)
                c = min(clear(was, mid), clear(mid, now))
                if c > best[0] + .01:
                    best = c, mid
                if c >= .05:
                    break
            if best[1] is not None:
                self.hand = {i: float(v) for i, v in zip(ids, best[1])}
                self.row(what, (0, 1, 2, 3), dt * .6)
        self.hand = hand
        self.row(what, (0, 1, 2, 3), dt)

    def free(self, i, k) -> float:
        """The lowest a leg may hang at place ``k`` with its wheel clear of the ground, as it comes from above."""
        H, L = np.nan_to_num(self.w.tops[i][k], nan=-1e9) - self.z[k], self.w.lifts
        for gap in (.35, .25, .15, .06, .02):
            bad = np.flatnonzero(~(H < -gap))
            if not len(bad) or bad[0] > 0:
                return float(L[-1] if not len(bad) else L[bad[0] - 1])
        raise _No(f"It comes no further after {self.w.s[k]:.1f} m: the wheel {self.w.m.legs[i].name} cannot be lifted off the ground there", self.rows, self.k)

    def release(self) -> None:
        if self.held is not None:
            self.held = None
            ids, best = self.arm.ids, None
            was = np.array([self.hand[i] for i in ids])
            for up, out in ((9, 0), (9, 12), (9, -12), (15, 0), (15, 20), (15, -20), (25, 0), (25, 30), (25, -30)):      # straight up, or out of the side of a ditch
                x = was.copy()
                x[ids.index("raise")] += up
                x[ids.index("stick")] += out
                x = np.clip(x, self.arm.lo, self.arm.hi)
                c = self.clear(was, x, (.5, 1))
                if best is None or c > best[0] + .02:
                    best = c, x
                if c > .05:
                    break
            self.hand = {i: float(v) for i, v in zip(ids, best[1])}
            self.row("bucket out of the ground", (0, 1, 2, 3), .7)

    def carry(self) -> None:
        if self.held is None:
            return
        self.release()
        self.over({**self.hand, **{i: float(np.clip(v, self.arm.lo[self.arm.ids.index(i)], self.arm.hi[self.arm.ids.index(i)])) for i, v in CARRY.items() if i in self.hand and i != "slew"}}, "arm in", 1.4)
        if abs(self.hand.get("slew", 0.0)) > .5:
            self.hand = {**self.hand, "slew": 0.0}
            self.row("upper part turns", (0, 1, 2, 3), 4.0)

    def hold(self, front, a, b) -> list:
        """The arm's numbers at every place of a pull with the bucket in one spot of the ground."""
        w, arm = self.w, self.arm
        if not arm.ok or not {"slew", "raise", "stick", "curl"} <= set(arm.ids):
            raise _No(f"It comes no further after {w.s[a]:.1f} m: there it must hold itself with its arm, and this one has none that digs", self.rows, a)
        d = 1 if front else -1
        near = b if front else a
        for far, turn in ((q, t) for q in HELD for t in ((0.0,) if front else (180.0, -180.0))):      # (its boom stands a little beside the middle)
            for more in (0.0, .3, -.3):
                e = far * self.scale + more
                q = w.xy[near] + d * e * w.u
                g = float(heights(w.ground, *(q[None].T))[0])
                line = self.z[near] - float((w.R[near] @ (0, 0, w.m.mid[2]))[2])
                if g < line - 1.8 * self.scale + math.tan(math.radians(w.pitch[near])) * d * e and self.sunk(q, g):      # down in the ditch
                    continue
                spot = np.array((*q, g - BITE))
                x = {**self.hand, "slew": turn, "raise": 25.0, "stick": -80.0, "curl": -70.0}
                got = []
                for k in range(near, (a if front else b) + (-1 if front else 1), -1 if front else 1):
                    S = Stand({}, tuple((np.array((*w.xy[k], self.z[k])) - w.R[k] @ w.m.mid).tolist()), w.heading, float(w.pitch[k]), float(w.roll[k]), [], True)
                    R = _reach(arm, spot, before=x, stands=S)
                    if R.off > .005 or R.anew and k != near or abs(R.pose["to_slew"] - turn) > 40 and abs(abs(R.pose["to_slew"] - turn) - 360) > 40:
                        break
                    x = {i[3:]: v for i, v in R.pose.items()}
                    got.append(x)
                else:
                    got = got[::-1] if front else got
                    h = np.array([got[0][i] for i in arm.ids])
                    h[arm.ids.index("raise")] = min(arm.hi[arm.ids.index("raise")], h[arm.ids.index("raise")] + 9.0)
                    if self.clear(h, h) < -.05:                       # it would come to it through the side of a ditch
                        continue
                    self.hold_at = spot
                    return got
        raise _No(f"It comes no further after {w.s[a]:.1f} m: its bucket finds no hold {'before' if front else 'behind'} it from where the arm could {'pull' if front else 'push'} it {w.s[b] - w.s[a]:.1f} m", self.rows, a)

    def sunk(self, q, g) -> bool:
        """Is that spot down in a hole, against the ground round it?"""
        t = np.linspace(-4, 4, 33)
        P = q + t[:, None] * self.w.u
        z = heights(self.w.ground, P[:, 0], P[:, 1])
        return g < np.percentile(z, 70) - 1.0
