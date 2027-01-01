"""What turns the front wheels of the lifts whose wheels sit in yokes (task 0891d, round 2): one cylinder across the chassis with a rod out of both ends, and from each end of
the rod a tie rod to a ball on the yoke's plate, ahead of its post. The wheel inside turns nearly square to the machine, so the tie rods are bent forward round the posts.

The frame says how far each wheel turns (about a point beside the rear axle). ``fitted`` looks for the places of ball and rod at which a tie rod that keeps its length
follows that at both wheels; the rod stands where both agree best, what is left – a millimetre – goes into the balls.

Places: x ahead of the yokes' posts, y from the middle outwards, both sides alike.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from ._kit import Node, Put, Shape
from ._lift import TOP, bolt, circle, drawn, few, rbox, slab, tube
from ._people import revolve

R, ROD, TIE, EYE = .018, .0075, .0065, .013                            # radii: the barrel, its rod, a tie rod, the eye at its ends
UP, OVER = .0115, .012                                                 # the rod over the yokes' plate, the tie rods over the rod
FREE = .045                                                            # from the post's middle to the middle of a tie rod
YOKES = ("scissor_slab", "scissor_old", "mast_lift")


@dataclass(frozen=True)
class Gear:
    y: float                                                           # the yokes' posts
    ahead: float                                                       # the ball on the yoke's plate: ahead of the post, …
    over: float                                                        # … and outside it
    rod: float                                                         # how far ahead of the posts the cylinder lies
    end: float                                                         # half the rod
    bend: float                                                        # how far a tie rod is bent forward
    long: float = 0.0                                                  # a tie rod, from ball to ball
    stroke: float = 0.0
    off: float = 0.0                                                   # the farthest a ball is off its place

    def ball(self, a):
        """Where the ball is when its wheel is turned by ``a`` (radians, + = its front outwards)."""
        c, s = np.cos(a), np.sin(a)
        return self.ahead * c - self.over * s, self.y + self.ahead * s + self.over * c

    def shift(self, a):
        """How far out the rod's end stands on the side whose wheel is turned by ``a``."""
        x, y = self.ball(a)
        return y - self.end - np.sqrt(np.maximum(self.length ** 2 - (x - self.rod) ** 2, 0.0))

    @property
    def length(self):
        return math.hypot(self.ahead - self.rod, self.y + self.over - self.end)

    def at(self, left, right):
        """The rod's place (+ = to the left) with the left yoke turned by ``left`` and the right one by ``right``, both seen from above."""
        return (self.shift(left) - self.shift(-right)) / 2


T = np.linspace(0, 1, 9)


def way(x0, y0, x1, y1, bend) -> tuple:
    """x and y along a tie rod's middle line from (x0, y0) to (x1, y1), bent forward."""
    dx, dy = x1 - x0, y1 - y0
    q = 4 * T * (1 - T) * bend / np.hypot(dx, dy)
    return x0 + dx * T + dy * q, y0 + dy * T - dx * q


def turns(base, y, most, n=19):
    """How far the inner and the outer wheel turn (radians) over the whole way."""
    a = np.radians(np.linspace(1e-3, most, n))
    return np.arctan2(base, base / np.tan(a) - y), np.arctan2(base, base / np.tan(a) + y)


def judged(y, P, inn, out, front) -> tuple:
    """(what is wrong with them, how far a ball is off, the stroke) of a row of gears, each (ahead, over, rod, end, bend), at posts ``y`` from the middle."""
    ahead, over, rod_, end, bend = (q[:, None] for q in np.asarray(P, float).T)
    a = np.concatenate([inn, -out])[None]
    bx, by = ahead * np.cos(a) - over * np.sin(a), y + ahead * np.sin(a) + over * np.cos(a)
    u = by - end - np.sqrt(np.maximum((ahead - rod_) ** 2 + (y + over - end) ** 2 - (bx - rod_) ** 2, 0.0))
    n = len(inn)
    off, stroke = np.abs(u[:, :n] + u[:, n:]).max(1) / 2, np.abs(u).max(1)
    qx, qy = way(rod_[..., None], (end + u)[..., None], bx[..., None], by[..., None], bend[..., None])
    near, far = np.hypot(qx, qy - y).min((1, 2)), qx.max((1, 2))
    ends = np.minimum(np.hypot(rod_, end + u - y).min(1), np.hypot(ahead, over)[:, 0])                               # the eyes beside the post
    lever, ahead, over, rod_, end, bend = bx.min(1), *(q[:, 0] for q in (ahead, over, rod_, end, bend))            # (the ball must not come beside the post: there the rod cannot pull)
    more = lambda q: np.maximum(q, 0.0)                                                                              # noqa: E731
    return (off + .4 * more(FREE - near) + .5 * more(FREE + .007 - ends) + more(far + EYE - front) + .3 * more(.15 * np.hypot(ahead, over) - lever) + more(2 * stroke + .062 - end)
            + more(.055 - np.hypot(ahead - rod_, y + over - end)) + .003 * bend, off, stroke)


@lru_cache(256)
def fitted(base: float, y: float, most: float, front: float) -> Gear:
    """For yokes ``y`` from the middle that turn by ``most`` degrees; nothing of it comes farther ahead than ``front``. A row of guesses that mix the best of each other
    (always the same ones: the machine must come out the same every time)."""
    inn, out = turns(base, y, most)
    lo, hi = np.array([.055, -.045, -.030, y - .150, 0.0]), np.array([front - EYE - .002, .020, .070, y - .075, .070])
    dice = np.random.default_rng(7)
    P = lo + dice.random((48, 5)) * (hi - lo)
    cost = judged(y, P, inn, out, front)[0]
    for _k in range(220):
        a, b, c = (dice.permutation(48) for _ in range(3))
        Q = P[a] + .5 * (P[cost.argmin()] - P[a]) + .6 * (P[b] - P[c])
        Q = np.clip(np.where(dice.random(P.shape) < .85, Q, P), lo, hi)
        new = judged(y, Q, inn, out, front)[0]
        P, cost = np.where((new < cost)[:, None], Q, P), np.minimum(new, cost)
    p = P[cost.argmin()].round(4)
    _c, off, stroke = judged(y, p[None], inn, out, front)
    g = Gear(y, *map(float, p))
    return Gear(g.y, g.ahead, g.over, g.rod, g.end, g.bend, round(g.length, 4), round(float(stroke[0]), 4), round(float(off[0]), 5))


def linkage(v, base, nodes, puts, y, plate, most, turn) -> Gear:
    """Its nodes and pieces for yokes at ``y`` whose plates end at the height ``plate``; ``turn(s)`` = the value of the yoke's node on side ``s``."""
    n = dict(v.n)
    g = fitted(v.wheelbase, y, most, round(v.nose - .012, 4))
    z, zt = round(plate + UP, 4), round(plate + UP + OVER, 4)

    def now(p, at):
        a, b = (math.radians(turn(s)(p, at)) for s in (1, -1))
        return a, b, float(g.at(a, b))

    def lean(s):
        def value(p, at):
            a, b, u = now(p, at)
            x, w = g.ball(a if s > 0 else -b)
            d = math.atan2(x - g.rod, w - g.end - s * u) - math.atan2(g.ahead - g.rod, g.y + g.over - g.end)
            return -s * math.degrees(d)
        return value
    nodes.append(Node("steer_rod_f", "Steering cylinder's rod", base, (g.rod, 0.0, z), "slide", lambda p, at: now(p, at)[2], (0.0, 1.0, 0.0)))
    half = round(min(g.end - g.stroke - .030, .19), 4)
    roof = n["rim"] - .0086 if v.look == "mast_lift" else n["apron"] - .015
    puts += [Put("scissor_steer_barrel", {"half": half, "high": round(roof - z, 4)}, base, (g.rod, 0.0, z), "arm"), Put("scissor_steer_rod", {"end": g.end}, "steer_rod_f", (g.rod, 0.0, z), "arm")]
    for s, t, i in ((1, "left", "l"), (-1, "right", "r")):
        at = (g.rod, round(s * g.end, 4), zt)
        nodes.append(Node(f"steer_link_f{i}", f"Tie rod, {t}", "steer_rod_f", at, "z", lean(s)))
        puts.append(Put("scissor_steer_tie", {"long": g.long, "ahead": round(g.ahead - g.rod, 4), "bend": g.bend}, f"steer_link_f{i}", at, "arm", (1, s)))
    return g


# --------------------------------------------------------------------------------------------- what is drawn of it
@drawn("arm", limits=(1500, 420, 24))
def barrel(m, v):
    """The cylinder's fixed part, its middle at 0, hung with two feet under the chassis' floor ``high`` above."""
    h, n = v.half, 26 if m.close else 14
    if m.light:
        m.add(tube("STEERING CYLINDER", "blackpaint", [(0, -h, 0), (0, h, 0)], R, 4))
        return
    m.add(revolve("STEERING CYLINDER", "blackpaint", [(ROD + .0006, -h), (R - .003, -h), (R, -h + .003), (R, h - .003), (R - .003, h), (ROD + .0006, h)], n, "y", closed=True))
    y = h * .60
    m.two(rbox("STEERING CYLINDER FOOT", "blackpaint", (.052, .022, v.high - .010), (0, y, (v.high + .010) / 2), .002, 1), few(rbox("STEERING CYLINDER FOOT", "blackpaint", (.074, .036, .005), (0, y, v.high - .0025), .001, 0)))
    m.two(few([bolt((q * .031, y, v.high - .005), (0, 0, -1), .007, washer=False) for q in (1, -1)]))
    m.two(tube("STEERING HOSE END", "zinc", [(-R + .003, h - .016, 0), (-R - .012, h - .016, 0)], .006, 10 if m.close else 6), tube("STEERING HOSE", "hose", [(-R - .010, h - .016, 0), (-R - .026, h - .018, .001), (-R - .036, h - .030, .004), (-R - .040, h * .5, .006), (-R - .040, .012, .006)], .0045, 8 if m.close else 5))
    m.add(rbox("STEERING VALVE", "alu", (.026, .040, min(.026, 2 * (v.high - .007))), (-R - .040, 0, .006), .002, 1), rbox("STEERING VALVE FOOT", "blackpaint", (.020, .030, max(.004, v.high - .006)), (-R - .040, 0, (v.high + .006) / 2), .001, 0))


@drawn("arm", limits=(900, 260, 24))
def rod(m, v):
    """The rod through the cylinder, a lug and a pin at each end; its middle at 0."""
    e = v.end
    m.add(tube("STEERING CYLINDER ROD", "chrome", [(0, -e + EYE * .8, 0), (0, e - EYE * .8, 0)], ROD, 16 if m.close else 8 if m.near else 4))
    if m.light:
        return
    for s in (1, -1):
        m.add(slab("STEERING ROD END", "castiron", circle(0, s * e, EYE, 22 if m.close else 12), TOP, -.0055, .0055, .001 if m.close else 0),
              tube("STEERING PIN", "zinc", [(0, s * e, -.0065), (0, s * e, OVER + .0095)], .0055, 12 if m.close else 7))


@drawn("arm", limits=(1100, 320, 16))
def tie(m, v):
    """The left tie rod, 0 = its eye on the rod's end; it goes ``ahead`` and outwards to the ball on the yoke, bent forward by ``bend``."""
    b = (v.ahead, math.sqrt(v.long ** 2 - v.ahead ** 2))
    q = [(float(x), float(y), 0.0) for x, y in zip(*way(0.0, 0.0, *b, v.bend))]
    if m.light:
        m.add(tube("TIE ROD", "blackpaint", [q[0], q[4], q[-1]], TIE, 4))
        return
    e = EYE - .004                                                     # from ring to ring
    q[0], q[-1] = tuple(np.array(q[1]) * e / math.hypot(*q[1])), tuple(np.array(q[-1]) + (np.array(q[-2]) - q[-1]) * e / math.dist(q[-1], q[-2]))
    m.add(tube("TIE ROD", "blackpaint", q, TIE, 12 if m.close else 7))
    for x, y in ((0.0, 0.0), b):
        m.add(revolve("TIE ROD END", "castiron", [(.0058, -.006), (EYE - .0015, -.006), (EYE, -.0045), (EYE, .0045), (EYE - .0015, .006), (.0058, .006)], 22 if m.close else 12, "z", closed=True).moved(t=(x, y, 0)),
              few(revolve("TIE ROD END NUT", "zinc", [(.0050, .0062), (.0095, .0062), (.0095, .0100), (.0050, .0100)], 6, "z", closed=True).moved(t=(x, y, 0))))


def arm(m, x, y, z, mat):
    """On the left yoke's plate, whose upper face is at ``z``: the nose the ball stands on and its stud up to the tie rod's eye."""
    d = math.hypot(x, y)
    a = math.atan2(y, x)
    o = [(x + .0165 * math.cos(a + t), y + .0165 * math.sin(a + t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 13 if m.close else 7)]
    back = [((d - .050) * math.cos(a) + s * .020 * math.sin(a), (d - .050) * math.sin(a) - s * .020 * math.cos(a)) for s in (-1, 1)]
    m.add(slab("STEERING ARM", mat, [*o, *back], TOP, z - .015, z - .0005, .0012 if m.close else 0), tube("STEERING PIN", "zinc", [(x, y, z - .006), (x, y, z + UP + OVER + .0095)], .0055, 12 if m.close else 7),
          revolve("BALL BOOT", "rubber", [(.0052, 0), (.0105, 0), (.0115, .004), (.0085, UP + OVER - .0065), (.0052, UP + OVER - .0065)], 18 if m.close else 9, "z", closed=True).moved(t=(x, y, z)))


MODULES = (Shape("scissor_steer_barrel", "Steering cylinder", barrel, budget=(1500, 420, 24), asks=("half", "high")), Shape("scissor_steer_rod", "Steering cylinder's rod", rod, budget=(900, 260, 24), asks=("end",)),
           Shape("scissor_steer_tie", "Tie rod", tie, budget=(1100, 320, 16), asks=("long", "ahead", "bend")))
