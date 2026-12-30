"""The shapes every machine is made of (task 0891a): wheels, axles, cylinders, hoses, chains."""
from __future__ import annotations

from ..kit import Model
from ..machines import rim
from ..wheels import tyre
from . import forklift_35 as F35, telehandler_17 as T17
from ._kit import Bench, Shape, bar, math, np, pinned, rbox, revolve, tube


def wheel(v):
    """The left wheel, its middle at 0: tyre and rim. Solid tyres are smoother and stand on a wider rim."""
    r, w, solid = v.tyre_r, v.tyre_w, v.tyre == "solid"
    if solid and v.look == F35.LOOK:
        return F35.wheel(v)
    if not solid and getattr(v, "look", "") in T17.WEARS:
        return T17.wheel(v)
    q = r * (.52 if solid else .56 if r < .5 else .50)
    if not v.near:
        return Model([revolve("TYRE", "rubber", [(q, -w / 2), (r * .96, -w / 2), (r, -w * .3), (r, w * .3), (r * .96, w / 2), (q, w / 2), (q, w * .3), (0, w * .3)], 8, angle=50)])
    ps = [tyre(r, w, q + .012, v.pick(56, 28, 10), True, truck=True, block=.006 if solid else .012 if r < .5 else .030), *rim(q, w, .05 if r < .5 else .10, 10 if r > .5 else 6)]
    if v.tyre == "foam":                                              # no valve: a plug where it was
        ps.append(rbox("FOAM PLUG", "seat", (.03, .012, .03), (q * .82, w * .30, 0), .004, 1))
    return Model(ps)


def twin(v):
    """The tyre behind the outer one."""
    r, w = v.tyre_r, v.tyre_w
    q = r * .54
    if not v.near:
        return Model([revolve("TYRE", "rubber", [(q, -w / 2), (r, -w / 2), (r, w / 2), (q, w / 2)], 8, angle=50)])
    return Model([tyre(r, w, q, v.pick(40, 24, 8), v.close, truck=True, block=.010), revolve("RIM", "rim", [(q, w * .42), (q * .5, w * .30), (0, w * .30)], 20)])


def axle(v):
    """A beam between the wheels, its middle at 0; ``track`` = where it ends on each side."""
    if v.look in T17.WEARS:
        return T17.axle(v)
    b, r = Bench(v), v.r
    t = max(v.track, .10)
    b.add(rbox("AXLE", "castiron", (1.7 * r, 2 * t, 1.6 * r), (0, 0, 0), r * .3 if v.near else 0, 2 if v.near else 0))
    if v.driven and v.near:
        b.add(revolve("DIFFERENTIAL", "castiron", [(0, -1.5 * r), (.8 * r, -1.4 * r), (1.5 * r, -.5 * r), (1.5 * r, .5 * r), (.8 * r, 1.4 * r), (0, 1.5 * r)], v.pick(28, 16, 6)))
    if v.near:                                                        # (a steered wheel has its own piece: ``spindle``)
        for s in (1, -1):
            b.add(tube("STEERING PIN" if v.steered else "HUB", "castiron", [(0, s * (t - r * .5), -r * 1.1), (0, s * (t - r * .5), r * 1.1)] if v.steered else [(0, s * (t - .02), 0), (0, s * (t + v.wide), 0)], r * (.5 if v.steered else .62), v.pick(18, 12, 6)))
    return b.done()


def spindle(v):
    """What a steered wheel turns on: from its disc, ``wide`` outside its middle (0), in to the axle's end, ``long`` further in; it turns with the wheel."""
    if v.look in T17.WEARS:
        return T17.spindle(v)
    return Model([tube("HUB", "castiron", [(0, -v.long, 0), (0, v.wide, 0)], v.r, v.pick(18, 12, 4))])


def bogie(v):
    """The fork that carries a steered pair of small wheels: it turns about its middle."""
    b, up = Bench(v), max(v.high - v.tyre_r, v.tyre_r + .06)
    b.add(rbox("STEERED PAIR", "castiron", (.16, max(2 * v.track - .135, .03), up - .01), (0, 0, up / 2 - .02), .01, 1), revolve("SLEW RING", "chassis", [(0, up - .04), (.12, up - .04), (.12, up), (0, up)], v.pick(28, 18, 8), "z"))
    return b.done()


def ram_tube(v):
    """A cylinder's tube along x from 0 to ``long``; with ``foot`` it is the barrel with its eye at 0."""
    r, L, b, n = v.r, v.long, v.bore, v.pick(28, 16, 5)
    if not v.near:
        return Model([tube("CYLINDER", "chassis" if v.foot else "steel", [(r * .8 if v.foot else 0, 0, 0), (L, 0, 0)], r, 5)])
    s = r * .9 if v.foot else 0.0
    out = [revolve("CYLINDER", "chassis" if v.foot else "steel", [(0, s), (r, s), (r, L - r * .5), (r * 1.10 if v.foot else r, L - r * .5), (r * 1.10 if v.foot else r, L - .004), (r * .98, L), (b, L), (b, max(L - 3 * r, s + r * .4)), (0, max(L - 3 * r, s + r * .4))], n, "x", 35)]
    if v.foot:
        out += [pinned(v, "CYLINDER EYE", (0, 0, 0), r * .9, r * 1.0), rbox("CYLINDER PORT", "steel", (r * .7, r * .5, r * .7), (s + r * .9, 0, r * 1.15), .003, 1)]
    return Model(out)


def ram_rod(v):
    """A cylinder's rod: its eye at 0, the rod back to -``long``."""
    r, e = v.r, v.eye
    if not v.near:
        return Model([tube("CYLINDER ROD", "chrome", [(-v.long, 0, 0), (0, 0, 0)], r, 5)])
    return Model([tube("CYLINDER ROD", "chrome", [(-v.long, 0, 0), (-e * .6, 0, 0)], r, v.pick(24, 14, 5)), pinned(v, "ROD EYE", (0, 0, 0), e * .9, e * .9)])


def hose(v):
    n = v.pick(10, 6, 3)
    P = [p for k, p in enumerate(v.points) if v.near or k % 4 == 0 or k == len(v.points) - 1]
    out = [tube("HOSE", "black", P, v.r, n)]
    if v.close:
        P = np.array(v.points)
        for a, c in ((P[0], P[1]), (P[-1], P[-2])):
            d = (c - a) / np.linalg.norm(c - a)
            out.append(tube("HOSE END", "steel", [a, a + d * v.r * 5], v.r * 1.3, 8))
    return Model(out)


def chain(v):
    """A leaf chain along its way, ``wide`` across (y), ``thick`` deep; close by one sees its links."""
    P, w, t = np.array(v.points), v.wide / 2, v.thick / 2
    if v.close:
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        n = min(int(d[-1] / .0381), 150)
        at = np.stack([np.interp(np.linspace(0, d[-1], n + 1), d, P[:, k]) for k in range(3)], 1)
        out = []
        for q in range(4):
            out.append(bar("CHAIN", "grease", P, [(-t, w * (q / 2 - 1) + .001), (t, w * (q / 2 - 1) + .001), (t, w * (q / 2 - .5) - .001), (-t, w * (q / 2 - .5) - .001)], _out(P)))
        out += [tube("CHAIN PIN", "steel", [a - [0, w * 1.08, 0], a + [0, w * 1.08, 0]], t * .55, 4) for a in at[1:-1]]
        return Model(out)
    P = P if v.near else P[[0, *range(1, len(P) - 1, 4), len(P) - 1]]
    return Model([bar("CHAIN", "grease", P, [(-t, -w), (t, -w), (t, w), (-t, w)], _out(P))])


def _out(P):
    """Square to the chain's way, in its plane."""
    d = np.gradient(P, axis=0)
    n = np.stack([d[:, 2], 0 * d[:, 0], -d[:, 0]], 1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def rope(v):
    return Model([tube("ROPE", "steel", v.points, v.r, v.pick(8, 5, 3))])


MODULES = (
    Shape("wheel", "Wheel", wheel, version=3, budget=lambda v: (T17 if getattr(v, "look", "") in T17.WEARS else F35).MOST["wheel"], asks=("tyre_r", "tyre_w", "tyre", "driven", "look")), Shape("tyre", "Second tyre", twin, asks=("tyre_r", "tyre_w", "tyre")),
    Shape("axle", "Axle", axle, version=2, asks=("track", "r", "driven", "steered", "wide", "look")), Shape("spindle", "Steered hub", spindle, version=2, asks=("long", "wide", "r", "look")), Shape("bogie", "Steered pair", bogie, asks=("tyre_r", "track", "high")),
    Shape("ram_tube", "Cylinder", ram_tube, asks=("long", "r", "bore", "foot")), Shape("ram_rod", "Cylinder rod", ram_rod, asks=("long", "r", "eye")),
    Shape("hose", "Hose", hose, asks=("points", "r")), Shape("chain", "Chain", chain, asks=("points", "wide", "thick")), Shape("rope", "Rope", rope, asks=("points", "r")))
