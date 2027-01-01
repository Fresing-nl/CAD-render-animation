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


def ram_tube(v, port=True):
    """A cylinder's tube along x from 0 to ``long``, hollow down to its cap; with ``foot`` it is the barrel with its eye at 0, its two ports with the pipe between them and the valve that holds the load."""
    r, L, b, n = v.r, v.long, v.bore, v.pick(26, 16, 5)
    if not v.near:
        return Model([tube("CYLINDER", "chassis" if v.foot else "steel", [(r * .8 if v.foot else 0, 0, 0), (L, 0, 0)], r, 5)])
    s, i = r * .9 if v.foot else 0.0, max(b, r * .86)
    g = max(L - .72 * r, s + r * .8)                                   # behind the gland: a rod right out still has 1.2 r inside
    if not v.foot:
        return Model([revolve("CYLINDER", "steel", [(0, 0), (r, 0), (r, L - .004), (r * .98, L), (b, L), (b, g), (i, g), (i, min(r * .4, .017)), (0, min(r * .4, .017))], n, "x", 35)])
    e = L - r * .45
    if not v.close:
        parts = [revolve("CYLINDER", "chassis", [(0, s), (r, s), (r, e), (0, e)], n, "x", 35), revolve("CYLINDER GLAND", "steel", [(0, e), (r * 1.01, e), (r * 1.01, L), (0, L)], n, "x", 35),
                      pinned(v, "CYLINDER EYE", (0, 0, 0), r * .9, r * 1.0), rbox("CYLINDER PORT", "steel", (r * .8, r * .9, r * .62), (s + r * .75, 0, r * 1.18), 0, 1)]
        return Model(parts if port else parts[:-1])
    out = [revolve("CYLINDER", "chassis", [(0, s), (r, s), (r, e - r * .18), (r * 1.05, e - r * .16), (r * 1.05, e), (i, e), (i, s + r * .4), (0, s + r * .4)], n, "x", 35),
           revolve("CYLINDER GLAND", "steel", [(i, g), (i, e), (r * 1.0, e), (r * 1.0, L - .006), (r * .96, L - .002), (b * 1.16, L - .002), (b * 1.10, L), (b, L), (b, g)], n, "x", 35, closed=True),
           pinned(v, "CYLINDER EYE", (0, 0, 0), r * .9, r * 1.0), rbox("CYLINDER PORT", "steel", (r * .8, r * .9, r * .62), (s + r * .75, 0, r * 1.18), .003, 1)]
    if not port:
        return Model(out[:-1])
    if v.close and r >= .045:                                          # the valve block that holds the load when a hose bursts, on two screws; its two inserts look out to the side
        x, zb = s + r * .75, r * 1.18 + r * .31
        out += [rbox("HOLDING VALVE", "zinc", (.090, .055, .030), (x + .012, 0, zb + .013), .003, 1), tube("HOLDING VALVE INSERT", "steel", [(x + .030, -.020, zb + .014), (x + .030, -.052, zb + .014)], .011, 6),
                *(tube("HOLDING VALVE SCREW", "steel", [(x + .012 + d, .012, zb + .026), (x + .012 + d, .012, zb + .034)], .006, 6) for d in (-.030, .030))]
    if v.close and L - s > 5 * r:
        z, w = r * 1.24, r * .12
        out += [revolve("CYLINDER GLAND", "black", [(b, L - .001), (b * 1.09, L - .001), (b, L + .004)], 20, "x", 35, closed=True), rbox("CYLINDER PORT", "steel", (r * .5, r * .5, r * .5), (e - r * .85, 0, r * 1.18), .003, 1),
                tube("CYLINDER PIPE", "steel", [(s + r * 1.1, 0, z), (e - r * 1.05, 0, z)], w, 8), rbox("CYLINDER CLIP", "steel", (r * .3, r * .6, .004), ((s + e) / 2, 0, z + w), 0, 1)]
    return Model(out)


def ram_rod(v):
    """A cylinder's rod: its eye at 0, the rod back to -``long`` where its piston runs in the ``bore``."""
    r, e, L = v.r, v.eye, v.long
    if not v.near:
        return Model([tube("CYLINDER ROD", "chrome", [(-L, 0, 0), (0, 0, 0)], r, 5)])
    out = [tube("CYLINDER ROD", "chrome", [(-L, 0, 0), (-e * .6, 0, 0)], r, v.pick(24, 14, 5)), pinned(v, "ROD EYE", (0, 0, 0), e * .9, e * .9)]
    if v.close:
        out.append(revolve("CYLINDER PISTON", "steel", [(0, -L - .001), (v.bore, -L - .001), (v.bore, -L + e * .42), (r, -L + e * .42), (r, -L + e * .44), (0, -L + e * .44)], 18, "x", 35))
    return Model(out)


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
    Shape("ram_tube", "Cylinder", ram_tube, version=2, asks=("long", "r", "bore", "foot")), Shape("ram_rod", "Cylinder rod", ram_rod, version=2, asks=("long", "r", "eye", "bore")),
    Shape("hose", "Hose", hose, asks=("points", "r")), Shape("chain", "Chain", chain, asks=("points", "wide", "thick")), Shape("rope", "Rope", rope, asks=("points", "r")))
