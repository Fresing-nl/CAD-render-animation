"""Steering that really pushes (task 0891d, round 2): a cylinder across the axle with a rod out of both ends, a tie rod at each end, an arm on each wheel's hub.

A machine says where it lies (``Plan.link`` -> ``Link``); ``fitted`` finds the arm and the lengths, ``Linkage.at`` where all of it stands. Seen from the axle, "ahead" is away from the
machine's middle. The cylinder lies nearly over the axle and the arm's ball well ahead of it: so the tie rod slants past the edge of the rim that turns, and the outer wheel turns less than the inner one.
As on a real axle the rods are right for a machine that steers with two wheels; when all four steer, the outer wheel turns some degrees more than it would have to."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from ..kit import Model
from ._kit import Bench, Shape, math, np, rbox, revolve, tube


ROD = .48                               # the rods' radius, a share of the barrel's


@dataclass(frozen=True)
class Link:
    """One steered axle's; metres. ``rod`` = the cylinder's middle line: ahead of the axle and ``high`` over the wheels' middle; ``r`` = its barrel's radius; ``root`` = how far out from the upright pin the hub
    goes to the wheel's disc; ``tall`` = half the height between the two ears of the axle's yoke; ``beam`` = the axle tube's radius, which the cylinder is clamped on."""
    rod: float
    high: float
    r: float
    root: float
    tall: float
    beam: float
    rim: float                          # the rim's inner radius
    reach: float                        # how far ahead of the upright pin the arm's ball may stand
    out: float = .006                   # how far inside the tyre's inner side the rim's edge may come to the tie rod
    offset: float = 0.0                 # from the upright out to the tyre centre plane



@dataclass(frozen=True)
class Linkage:
    """``back`` = the arm's ball ahead of the upright pin, ``arm`` = how far outside it; ``end`` = the rod's balls from the machine's middle; ``long`` = a tie rod."""
    y: float
    rod: float
    back: float
    arm: float
    end: float
    long: float
    stroke: float                       # how far the rod goes to each side
    off: float                          # radians the outer wheel is off its true way, at most

    def shift(self, a):
        """How far the rod goes to the side of the wheel that turns by ``a`` (+ = its ball inwards … as the inner wheel does)."""
        x, y = self.back * np.cos(a) - self.arm * np.sin(a), self.back * np.sin(a) + self.arm * np.cos(a) + self.y
        return y - self.end - np.sqrt(np.maximum(self.long ** 2 - (x - self.rod) ** 2, 1e-9))

    def angle(self, u):
        """The way back: the wheel's angle when the rod stands ``u`` to its side."""
        x, y = self.rod, self.end + u - self.y
        D, r = np.hypot(x, y), math.hypot(self.back, self.arm)
        c = (r * r + D * D - self.long ** 2) / (2 * r * D)
        return np.arctan2(y, x) + np.arccos(np.clip(c, -1, 1)) - math.atan2(self.arm, self.back)

    def at(self, inner: float) -> tuple:
        """(the rod's shift to the inner wheel's side, the outer wheel's angle, < 0) for the inner wheel's angle; radians."""
        u = float(self.shift(inner))
        return u, float(self.angle(-u))

    def both(self, mean: float) -> float:
        """The inner wheel's angle when both together turn by ``mean`` (all wheels the same way)."""
        lo, hi = mean, mean * 1.8
        for _k in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if mid - self.at(mid)[1] < 2 * mean else (lo, mid)
        return (lo + hi) / 2


@lru_cache(512)
def fitted(k: Link, y: float, wide: float, inner_most: float, base: float) -> Linkage:
    """The arm and the lengths for wheels ``y`` from the middle, ``wide`` wide, the inner one turned by ``inner_most`` degrees at most; right for a machine with ``base`` between its axles."""
    inner = np.radians(np.linspace(inner_most / 8, inner_most, 8))
    outer = np.arctan2(1.0, 1 / np.tan(inner) + 2 * y / base)
    best = None
    for back in k.reach * np.linspace(.40, 1.0, 13):
        for arm in np.linspace(-.35 * back, min(k.root - 2.2 * ROD * k.r, .5 * back), 7):
            for end in y * np.array([.45, .55, .62]):
                q = Linkage(y, k.rod, float(back), float(arm), float(end), math.hypot(back - k.rod, y + arm - end), 0.0, 0.0)
                if q.long ** 2 <= (back + abs(arm) - k.rod) ** 2:
                    continue
                u = q.shift(inner)
                o = -q.angle(-u)
                if not np.isfinite(o).all() or (o <= 0).any():
                    continue
                free = 9.0
                for g, w in ((inner, u), (-o, -u)):                    # the tie rod beside the rim's edge
                    B = np.stack([back * np.cos(g) - arm * np.sin(g), back * np.sin(g) + arm * np.cos(g)])
                    E = np.stack([k.rim * np.cos(g) + (.41 * wide - k.offset) * np.sin(g), k.rim * np.sin(g) - (.41 * wide - k.offset) * np.cos(g)])
                    t = np.clip((E[1] - B[1]) / (end + w - y - B[1]), 0, 1)
                    free = min(free, float((E[0] - B[0] - (k.rod - B[0]) * t).min()))
                off, stroke = float(np.abs(o - outer).max()), float(np.abs(u).max())
                q = Linkage(q.y, q.rod, q.back, q.arm, q.end, q.long, stroke, off)
                cost = off + max(0.0, k.out + k.r * ROD - free) * 20 + max(0.0, stroke - .25 * end) * 3 + max(0.0, end + stroke + k.r - y + wide / 2 - k.offset) * 3
                if best is None or cost < best[0]:
                    best = (cost, Linkage(y, k.rod, q.back, q.arm, q.end, q.long, stroke, off))
    return best[1]


# --------------------------------------------------------------------------------------------- what one sees; g = which way is ahead, +1 or -1
def _ball(v, name, at, r):
    """A ball joint's housing with its stud's nut."""
    n = v.pick(18, 10, 4)
    x, y, z = at
    return [revolve(name, "castiron", [(0, -r), (r * .75, -r), (r, -r * .5), (r, r * .45), (r * .7, r * .8), (0, r * .8)], n, "z").moved(t=at), tube(name + " NUT", "zinc", [(x, y, z + r * .8), (x, y, z + r * 1.35)], r * .55, 6)]


def barrel(v) -> Model:
    """The cylinder's fixed part across the axle, its middle at 0: barrel, a gland at each end, two saddles down on the axle's tube (``back`` behind, ``drop`` below), the block between its hoses."""
    r, h, b, g = v.r, v.half, v.back, v.ahead
    if not v.near:
        return Model([tube("STEERING CYLINDER", "blackpaint", [(0, -h, 0), (0, h, 0)], r, 4)])
    b_ = Bench(v)
    n, i = v.pick(30, 16, 5), r * (ROD + .04)
    b_.add(revolve("STEERING CYLINDER", "blackpaint", [(i, -h), (r * .80, -h), (r * .92, -h + .004), (r * 1.10, -h + .010), (r * 1.10, -h + r * .9), (r, -h + r * .95), (r, h - r * .95), (r * 1.10, h - r * .9), (r * 1.10, h - .010), (r * .92, h - .004), (r * .80, h), (i, h)], n, "y", closed=True))
    for s in (1, -1):
        y = s * h * .62
        b_.add(rbox("STEERING CYLINDER FOOT", "castiron", (r * 2.5, r * 1.1, v.drop - r * .72), (-g * b * .4, y, -v.drop / 2 - r * .36), .006 if v.close else 0, 1))
        if v.close:
            b_.add(rbox("STEERING CYLINDER CLAMP", "castiron", (r * 2.5, r * 1.0, r * .5), (0, y, r * .95), .005, 1), *(tube("STEERING CYLINDER BOLT", "zinc", [(q * r * 1.08, y, r * 1.1), (q * r * 1.08, y, r * 1.38)], r * .18, 6) for q in (1, -1)))
    z = r * 1.02                                                      # the hoses run on top of the barrel from the block in its middle to the ports
    b_.add(rbox("STEERING VALVE", "zinc", (r * 1.1, r * 1.7, r * 1.0), (0, 0, z + r * .3), .004 if v.close else 0, 1))
    if v.close:
        for s in (1, -1):
            y1 = s * (h - r * .45)
            P = [(0, s * r * .7, z + r * .45), (0, s * r * 1.4, z + r * .5), (0, s * h * .5, z + r * .62), (0, y1 - s * r * .35, z + r * .62), (0, y1, z + r * .40), (0, y1, z - r * .08)]
            b_.add(tube("STEERING HOSE", "black", _soft(P), r * .17, 10), tube("STEERING HOSE END", "zinc", [(0, y1, z - r * .10), (0, y1, z + r * .30)], r * .26, 8), tube("STEERING HOSE END", "zinc", [(0, s * r * .8, z + r * .46), (0, s * r * 1.25, z + r * .49)], r * .25, 8))
    return b_.done()


def _soft(P, n=4):
    """Points with their corners cut twice."""
    P = np.asarray(P, float)
    for _k in range(2):
        Q = np.stack([P[:-1] * .75 + P[1:] * .25, P[:-1] * .25 + P[1:] * .75], 1).reshape(-1, 3)
        P = np.concatenate([P[:1], Q[1:-1], P[-1:]])
    return P


def rod(v) -> Model:
    """The rod through the cylinder, its middle at 0, a ball joint at each end."""
    e, r = v.end, v.r
    if not v.near:
        return Model([tube("AXLE ROD", "chrome", [(0, -e, 0), (0, e, 0)], r, 3)])         # (a "STEERING" part is left out far away, and then the machine that drives would miss its rod)
    b = Bench(v)
    b.add(tube("STEERING CYLINDER ROD", "chrome", [(0, -e + r, 0), (0, e - r, 0)], r, v.pick(22, 12, 4)))
    for s in (1, -1):
        b.add(*_ball(v, "STEERING ROD END", (0, s * e, 0), r * 1.75))
        if v.close:
            b.add(tube("STEERING ROD END", "castiron", [(0, s * (e - r * 1.2), 0), (0, s * (e - r * 3.4), 0)], r * 1.35, 14))
    return b.done()


def tie(v) -> Model:
    """A tie rod from the cylinder's rod (0) out along y to the arm's ball, with its lock nut."""
    L, r = v.long, v.r
    if not v.near:
        return Model([tube("TIE ROD", "castiron", [(0, 0, 0), (0, L, 0)], r, 3)])
    b = Bench(v)
    b.add(tube("TIE ROD", "castiron", [(0, r * 1.2, 0), (0, L - r * 1.2, 0)], r, v.pick(18, 10, 4)), *_ball(v, "TIE ROD END", (0, L, 0), r * 1.9))
    if v.close:
        b.add(tube("TIE ROD END", "castiron", [(0, L - r * 1.2, 0), (0, L - r * 4.2, 0)], r * 1.35, 14), tube("TIE ROD NUT", "zinc", [(0, L - r * 4.2, 0), (0, L - r * 5.0, 0)], r * 1.7, 6))
    return b.done()


def knuckle(v) -> Model:
    """What turns with the wheel, the upright pin at 0: the housing between the yoke's ears, the hub out to the wheel's disc, the arm to its ball (``ahead``, ``over`` outside the pin, ``high``)."""
    t, c, a, o, h, r = v.tall, v.root, v.ahead, v.over, v.high, v.r
    if not v.near:
        return Model([tube("STEERING KNUCKLE", "castiron", [(0, -t * .5, 0), (0, c, 0)], t * .7, 4)])
    b, n = Bench(v), v.pick(36, 18, 6)
    b.add(revolve("STEERING KNUCKLE", "castiron", [(0, -t * .985), (t * .62, -t * .985), (t * .70, -t * .90), (t * .74, -t * .6), (t * .74, t * .6), (t * .70, t * .90), (t * .62, t * .985), (0, t * .985)], n, "z"),
          revolve("STEERING KNUCKLE HUB", "castiron", [(0, 0), (t * .80, 0), (t * .86, .010), (t * .86, c * .55), (t * .97, c * .62), (t * .97, c), (0, c)], n, "y"))
    # the arm: from the housing's front round to the ball
    s = 1 if a > 0 else -1
    P = [(s * t * .35, 0.0, h), (s * t * .9, o * .25, h), (a * .80, o * .75, h), (a, o, h)]
    w, k = v.r * 1.55, v.r * .75
    P = _soft(P)
    d = np.gradient(P, axis=0)
    nn = np.stack([-d[:, 1], d[:, 0], 0 * d[:, 0]], 1)
    nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    W = np.linspace(1.35, 1.0, len(P))[:, None] * w
    ring = np.concatenate([P + nn * W, (P - nn * W)[::-1]])[:, :2]
    from ._lift import TOP, slab
    if ((ring * np.roll(ring[:, ::-1], -1, 0) * [1, -1]).sum()) < 0:
        ring = ring[::-1]
    z1 = min(h - v.r * 1.75, t * .93)                                  # under the ball joint, whose stud comes down to it; under the yoke's upper ear
    b.add(slab("STEERING ARM", "castiron", [tuple(p) for p in ring], TOP, z1 - 2 * k, z1, .004 if v.close else 0), tube("STEERING ARM", "castiron", [(a, o, z1 - 2 * k), (a, o, z1)], w * 1.12, v.pick(20, 12, 5)), tube("STEERING ARM STUD", "zinc", [(a, o, z1 - 2 * k - .008), (a, o, h - v.r * 1.2)], v.r * .75, v.pick(14, 8, 4)))
    return b.done()


MODULES = (Shape("steer_barrel", "Steering cylinder", barrel, asks=("half", "r", "back", "drop", "ahead")), Shape("steer_rod", "Steering cylinder's rod", rod, asks=("end", "r")),
           Shape("steer_tie", "Tie rod", tie, asks=("long", "r")), Shape("steer_knuckle", "Steered hub", knuckle, asks=("tall", "root", "ahead", "over", "high", "r")))
