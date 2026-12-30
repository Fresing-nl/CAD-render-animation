"""The goods bogie of Europe with 1.8 m between its axles (task 0905b): two side frames of welded I-beams, axle boxes in horns with a nest of coil springs on each side,
a middle beam with the bowl and two side bearers, end beams, brake blocks on both sides of every wheel. x forward, z from the rail, the pivot at x = 0."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, rect, revolve, rounded, tube
from ..train_frame import Gear
from ._look import LIMITS, Look, drawn
from .gear_loco import spring

B = "chassis"


def along(line, y, wide, thick, name="BOGIE FLANGE", mat=B):
    """A flat bar bent along a side view's line, ``wide`` across: the flange of a welded beam."""
    out, way = [], [np.arctan2(q[1] - p[1], q[0] - p[0]) for p, q in zip(line[:-1], line[1:])]
    reach = [0.0, *(thick / 2 * np.tan(min(abs(b - a), 1.2) / 2) + .0004 for a, b in zip(way[:-1], way[1:])), 0.0]      # so far that the outer edges just meet
    for i, (p0, p1) in enumerate(zip(line[:-1], line[1:])):
        p0, p1 = np.array([p0[0], y, p0[1]]), np.array([p1[0], y, p1[1]])
        n = np.linalg.norm(p1 - p0)
        t = (p1 - p0) / n
        out.append(M.slab(name, mat, rect(-reach[i], -wide / 2, n + reach[i + 1], wide / 2, 0), TOP, -thick / 2, thick / 2, 0).moved(np.stack([t, [0, 1.0, 0], np.cross(t, [0, 1.0, 0])], 1), p0))
    return out


def brake_arc(X, r, k, out=0.0):
    """The outline of a brake block that lies on the wheel's tread: ``k`` = 1 before it, -1 behind it."""
    a = np.radians(np.linspace(-26, 22, 9))
    inner = [(X + k * (r + .006) * np.cos(t), r + (r + .006) * np.sin(t)) for t in a]
    return inner + [(X + k * (r + .062 + out) * np.cos(t), r + (r + .062 + out) * np.sin(t)) for t in a[::-1]]


@drawn
def bogie(v):
    s, r, X, top = Look(v, LIMITS["bogie"], 0, drop=("BOLT", "HANGER PIN")), v.wheel_r, v.axles_x[0], v.gear_high
    g = (v.gauge - 1.435) / 2
    y, end = 1.0 + g, X + .70
    dip = [((X - .40) * t, (1 + np.cos(np.pi * t)) / 2) for t in np.linspace(0, 1, v.pick(9, 5, 2))]      # between the axles the frame hangs in one bend, like a swan's neck
    low = [*((x, .655 - .215 * d) for x, d in dip), (X - .32, .690), (X + .33, .690), (X + .37, .620), (end, .575)]
    high = [(end, .735), (X + .36, .800), *((x, .800 - .095 * d) for x, d in dip[::-1])]
    both_ways = lambda line: [*((-a, b) for a, b in line[1:][::-1]), *line]                                        # noqa: E731
    web = [*both_ways(low), *high, *((-a, b) for a, b in high[:-1][::-1])]
    s.boxes += [((2 * end, .16, .34), (0, k * y, .62)) for k in (1, -1)]
    if not v.near:
        s.both(M.slab("BOGIE SIDE", B, web, SIDE, y - .07, y + .07, 0))
        for x in (X, -X):
            s.box("AXLE BOX", "chassis", (x - .33, x + .33), (y - .05, y + .08), (r - .10, .69), 0, 0, both=True)
        s.box("BOGIE MIDDLE", B, (-.17, .17), (-y, y), (.48, top - .09), 0, 0)
        return s.ready()
    s.both(M.slab("BOGIE SIDE", B, web, SIDE, y - .006, y + .006, 0), along(both_ways(low), y, .15, .014), along([(-a, b) for a, b in high[:-1]] + high[::-1], y, .15, .014))
    s.close(*[M.slab("BOGIE RIB", B, rect(x - .005, .475, x + .005, .720, 0), SIDE, y - .068, y + .068, 0) for x in (-.17, .17)], both=True)
    q = []                                                       # one quarter: the axle in front, left
    for k in (1, -1):                                            # the horns the box slides in, the springs beside them
        q.append(M.slab("HORN", B, rect(X + k * .155 - .011, .40, X + k * .155 + .011, .690, 0), SIDE, y - .070, y + .070, v.pick(.003, 0, 0), seg=1))
        q += spring("AXLE SPRING", (X + k * .268, y), .090, .0215, .408, .678, 4.9, "bogiegrey")
        if v.close:
            q.append(M.slab("SPRING CAP", "castiron", rounded([(X + k * .268 - .10, .655), (X + k * .268 + .10, .655), (X + k * .268 + .085, .690), (X + k * .268 - .085, .690)], .01, 2), SIDE, y - .085, y + .085, .003, seg=1))
            q.append(tube("SPRING LINK", "castiron", [(X + k * .215, y + .082, .735), (X + k * .240, y + .090, .672)], .013, 8))
    box = M.join(M.rod((X, y - .10, r), (X, y + .105, r), .150, .012), M.ext(rounded([(X - .375, .335), (X + .375, .335), (X + .375, .385), (X + .15, .430), (X + .135, .600), (X - .135, .600), (X - .15, .430), (X - .375, .385)], .018, 3), SIDE, y - .085, y + .085, .010), .025)
    q.append(M.cast("AXLE BOX", "castiron", box, .022, tol=2.0))
    q.append(M.turned("AXLE COVER", "castiron", [(0, y + .128), (.050, y + .128), (.062, y + .120), (.112, y + .118), (.124, y + .110), (.130, y + .100), (0, y + .100)], 30).moved(t=(X, 0, r)))
    if v.close:
        for p in M.around([p.moved(t=(.090, y + .119, 0)) for p in M.bolt((0, 0, 0), (0, 1, 0), .016, washer=False)], 3, .5):
            q.append(p.moved(t=(X, 0, r)))
        q.append(M.slab("AXLE NUMBER PLATE", "zinc", rect(X - .045, r - .018, X + .045, r + .018, .004, 1), SIDE, y + .128, y + .130, 0))
    # ---- brakes: a block before and behind each wheel in its holder, on a hanger; bars across
    c = .755 + g
    for k in (1, -1):
        q.append(M.slab("BRAKE BLOCK", "castiron", brake_arc(X, r, k), SIDE, c - .042, c + .042, 0))
        q.append(M.slab("BLOCK HOLDER", B, rounded([(X + k * (r + .062), r - .13), (X + k * (r + .11), r - .10), (X + k * (r + .12), r + .06), (X + k * (r + .055), r + .11)], .015, 2), SIDE, c - .030, c + .030, 0))
        q.append(tube("BRAKE HANGER", B, [(X + k * (r + .085), c + .045, r - .02), (X + k * (r + .06), c + .045, .800)], .014, v.pick(8, 5, 3)))
        q.append(tube("BRAKE BAR", B, [(X + k * (r + .090), 0, r - .040), (X + k * (r + .090), c + .06, r - .040)], .026, v.pick(10, 6, 4)))
        s.close(tube("HANGER PIN", "zinc", [(X + k * (r + .085), c + .02, r - .02), (X + k * (r + .085), c + .075, r - .02)], .013, 8), both=True)
    for p in q:
        s.put(p, p.mirrored(), p.moved(np.diag([-1., -1, 1])), p.mirrored().moved(np.diag([-1., -1, 1])))
    # ---- outside along the frame: the brake's pipe in its clips, the rod that pulls the blocks
    s.both(tube("BOGIE PIPE", "castiron", [(-X - .55, y + .055, .770), (-X + .42, y + .085, .755), (-.30, y + .090, .640), (.30, y + .090, .640), (X - .42, y + .085, .755), (X + .55, y + .055, .770)], .013, v.pick(8, 5, 3), spline=v.pick(4, 1, 0)))
    s.close(*[M.slab("PIPE CLIP", "zinc", rect(x - .016, z - .020, x + .016, z + .020, .004, 1), SIDE, y + .066, y + .106, 0) for x, z in ((-.42, .665), (.42, .665))], both=True)
    # ---- across: the middle beam with its bowl and the side bearers, the end beams, the brake's rods
    s.put(M.slab("BOGIE MIDDLE", B, [(-y, .50), (-.55, .455), (.55, .455), (y, .50), (y, .700), (.62, .790), (.42, .820), (-.42, .820), (-.62, .790), (-y, .700)], FRONT, -.165, .165, v.pick(.006, 0, 0), seg=1),
          revolve("PIVOT", "greased", [(0, .81), (.205, .81), (.205, top - .035), (.190, top - .020), (.170, top - .020), (.165, top - .035), (0, top - .035)], v.pick(28, 14, 6), "z"))
    s.both(M.slab("SIDE BEARER", B, rect(-.19, .785, .19, .860, .01, 1), SIDE, .765, .935, 0), M.slab("SIDE BEARER", "rubber", rect(-.15, .860, .15, top - .012, .01, 1), SIDE, .790, .910, 0))
    for k in (1, -1):
        s.put(M.slab("BOGIE END", B, [(-y, .565), (y, .565), (y, .730), (-y, .730)], FRONT, k * end - .012, k * end + .012, 0), *[M.slab("BOGIE END", B, rect(k * (end - .035) - .05, -y, k * (end - .035) + .05, y, 0), TOP, z - .006, z + .006, 0) for z in (.565, .730)])
        # A transverse pin carries the offset pull rod on the lower lever.
        s.put(tube("LEVER PIN", "zinc", [(k * .346, -.02, .40), (k * .346, .135, .40)], .021, v.pick(10, 6, 4)))
        s.put(tube("BRAKE ROD", B, [(k * .346, .11, .40), (k * (X + r + .09), .11, r - .04)], .017, v.pick(8, 5, 3)), M.slab("BRAKE LEVER", B, rounded([(k * .36 - .035, .30), (k * .36 + .035, .30), (k * .30 + .030, .74), (k * .30 - .030, .74)], .012, 2), SIDE, -.012, .012, 0))
    return s.ready()


MODULES = (
    Gear("goods", "Bogie, two axles", bogie, version=3, weight=9, kinds=("rail_wagon",), axles=lambda v: (.9, -.9), wheel=lambda v: .46, half=lambda v: 1.625, high=.925, load=22.5, speed=120, mass=4.7,
         asks=("axles_x", "wheel_r", "gauge", "gear_high")),
)
