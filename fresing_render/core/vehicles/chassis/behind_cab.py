"""What stands behind the cab (task 0883e). x = 0 its front (the cab's back wall, or the thing before it), z = 0 the frame's upper edge."""
from __future__ import annotations

import math

import numpy as np

from ..kit import SIDE, bar, join, plate, revolve, rounded, tube
from ..truck_frame import Number, Thing
from . import _steel as S
from ._steel import rbox
from ._kit import Bench
from .on_frame import bottle, loose_wheel

FRONT = np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]])


def deflectors(v):
    """Upright panels behind the cab's corners: they lead the air past the gap to the trailer. Hinged on two arms, a rubber edge behind."""
    b, x1, h = Bench(v), -min(.45, v.gap * .4 if v.gap else .3), v.cab_roof - v.frame_z - .35
    y = v.cab_width / 2 - .02
    b.boxes = [((-x1, .04, h), (x1 / 2, s * y, h / 2)) for s in (1, -1)]
    o = rounded([(-.02, .05), (x1 + .10, .05), (x1, h), (-.02, h)], [.01, .06, .08, .01], v.pick(5, 4, 1))
    out = [plate("SIDE FAIRING", "body", o, SIDE, y - .028, y, .010 if v.near else 0)]
    if v.near:
        out += [bar("FAIRING EDGE", "rubber", [(x1 + .100, y - .014, .10), (x1 + .004, y - .014, h - .08)], [(-.030, -.006), (.004, -.008), (.004, .008), (-.030, .006)], [1.0, 0, 0], angle=30)]
        for z in (h * .18, h * .52, h * .86):
            if v.close:
                out.extend([rbox("FAIRING PAD", "rubber", (.018, .095, .08), (.003, y-.26, z), .005, 1),
                            rbox("FAIRING PLATE", "steel", (.010, .090, .074), (-.01, y-.26, z), .004, 1),
                            S.bolts("FAIRING SCREW", "steel", [(-.015, y-.26+dy, z) for dy in (-.032, .032)],
                                    (-1, 0, 0), .013, .008)])
            out += [tube("FAIRING ARM", "chassis", [(-.01, y - .26, z), (x1 * .55, y - .034, z)], .014, 8 if v.close else 5), rbox("FAIRING STAY", "chassis", (-x1 * .80, .016, .045), (x1 * .52, y - .036, z), .004, 1)]
        if v.close:
            out += [S.bolts("FAIRING BOLT", "steel", [(x, y - .044, z) for x in (x1 * .25, x1 * .75) for z in (h * .18, h * .52, h * .86)], (0, -1, 0), .016, .010), *[tube("FAIRING HINGE", "steel", [(-.012, y - .035, z - .05), (-.012, y - .035, z + .05)], .009, 8) for z in (h * .18, h * .52, h * .86)]]
    b.pair(out)
    return b.done()


def stack(v):
    """The exhaust led up behind the cab: silencer below, a tube in a shield full of holes, the end cut slanting; it stands on a frame of its own."""
    b, top, c = Bench(v), v.cab_roof - v.frame_z, v.close
    x, y = -.165, -.86
    if not v.near:
        b.add(tube("UPRIGHT PIPE", "steel", [(x, y, 0), (x, y, top)], .09, 6))
        return b.done()
    n = 24 if c else 12
    b.add(S.turned("SILENCER", "steel", [(0, 0), (.10, 0), (.138, .02), (.145, .03), (.145, .66), (.138, .67), (.10, .70), (0, .70)], (x, y, .06), (x, y, 9), n),
          S.hose("EXHAUST", "steel", [(x, y, .10), (x, y, -.06), (x + .01, -.80, -.14), *(
              [(x-.057, -.568, -.171), (x+.018, -.535, -.171)] if c else
              [(x+.02, -.62, -.16), (x+.02, -.45, -.18)])], .055, 14 if c else 7, 3 if c else 1),
          tube("EXHAUST", "stainless", [(x, y, .74), (x, y, top - .20), (x - .010, y, top - .12), (x - .045, y, top - .05), (x - .11, y, top - .010), (x - .16, y, top)], .058, n))
    b.add(revolve("EXHAUST END", "dark", [(0, 0), (.050, 0)], 16).moved(S.turn_to((-.98, 0, .19)), (x - .1605, y, top + .0002)))
    z0, z1, r = .82, top - .32, .088                                  # the shield: half a tube round the pipe, 2 mm, with rows of holes
    a = np.radians(np.linspace(-115, 115, 24 if c else 10)) - math.pi / 2
    o = np.r_[np.stack([x + r * np.cos(a), y + r * np.sin(a)], 1), np.stack([x + (r - .003) * np.cos(a), y + (r - .003) * np.sin(a)], 1)[::-1]]
    b.add(S.loft("EXHAUST SHIELD", "stainless", [(z0, o), (z1, o)], "z", 35, caps=False))
    if c:
        rows = np.arange(z0 + .08, z1 - .05, .055)
        slot = plate("SHIELD HOLE", "dark", rounded([(-.016, -.008), (.016, -.008), (.016, .008), (-.016, .008)], .0075, 2), np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]]), 0, .0006)
        for t in np.radians((-60, -20, 20, 60)):
            q = t - math.pi / 2
            R = np.array([[math.cos(q), -math.sin(q), 0], [math.sin(q), math.cos(q), 0], [0, 0, 1]])
            one = slot.moved(R, (x + r * math.cos(q), y + r * math.sin(q), 0))
            b.add(join([one.moved(t=(0, 0, float(z))) for z in rows]))
    for z in (.20, .62, (z0 + z1) / 2, z1 - .04):
        rr = .147 if z < .74 else .090
        if c:
            b.add(S.bolts("CLAMP PINCH BOLT", "steel", [(x+.085, y+rr, z+.015)], (1, 0, 0), .017, .014),
                  rbox("CLAMP EAR", "steel", (.045, .05, .027), (x+.064, y+rr-.004, z+.015), .004, 1))
        b.add(S.turned("EXHAUST CLAMP", "steel", [(rr, 0), (rr + .004, 0), (rr + .004, .030), (rr, .030)], (x, y, z), (x, y, 9), n), rbox("EXHAUST STAY", "chassis", (.05, .30, .045), (x + .06, y + .24, z + .015), .006, 1))
    b.add(*[rbox("EXHAUST FRAME", "chassis", (.06, .06, top * .86), (x + .06, y + q, top * .43), .008, 1) for q in (.40,)], rbox("EXHAUST FRAME", "chassis", (.16, .50, .012), (x, -.66, .006), .003, 1), rbox("EXHAUST FRAME", "chassis", (.012, .40, .18), (x + .06, -.62, .09), .003, 1))
    return b.done()


def intake(v):
    """The air intake led up behind the cab: a flat duct in two pieces, a rubber joint, the hood with its slats, a drain below."""
    b, top, c = Bench(v), v.cab_roof - v.frame_z, v.close
    y, h = .88, top * .80
    if not v.near:
        b.block("AIR INTAKE", "black", (.20, .30, top * .72), (-.13, y, top * .40), .04, 1)
        b.block("AIR INTAKE HOOD", "black", (.24, .40, .32), (-.14, y, top * .80), .05, 1)
        return b.done()
    n = 28 if c else 14
    R = lambda hx, hy: S.ring(hx, hy, 5, n, -.135, y, math.pi / n)                                    # noqa: E731
    b.add(S.loft("AIR INTAKE", "black", [(.05, R(.085, .13)), (.06, R(.095, .14)), (h * .46, R(.095, .14)), (h * .46 + .004, R(.088, .133)), (h * .50, R(.088, .133))], "z"),
          S.loft("INTAKE JOINT", "rubber", [(h * .46 + .006, R(.100, .145)), (h * .47, R(.106, .151)), (h * .49, R(.106, .151)), (h * .50, R(.100, .145))], "z"),
          S.loft("AIR INTAKE", "black", [(h * .495, R(.095, .14)), (h * .86, R(.095, .14)), (h * .92, R(.115, .19))], "z"),
          S.loft("AIR INTAKE HOOD", "black", [(h * .92, R(.120, .195)), (h * .935, R(.126, .201)), (h * 1.16, R(.126, .201)), (h * 1.19, R(.115, .19)), (h * 1.20, R(.09, .165))], "z"))
    b.add(rbox("AIR INTAKE GRILLE", "dark", (.16, .006, h * .20), (-.135, y + .1995, h * 1.045), .003, 1))
    if c:
        b.add(*[rbox("AIR INTAKE SLAT", "black", (.165, .022, .006), (0, 0, 0), .002, 1).moved([[1, 0, 0], [0, .8, .6], [0, -.6, .8]], (-.135, y + .209, z)) for z in np.linspace(h * .96, h * 1.13, 9)],
              *[rbox("INTAKE RIB", "black", (.194, .284, .010), (-.135, y, z), .012, 1) for z in np.linspace(.16, h * .40, 4)], S.turned("DUST VALVE", "rubber", [(.022, 0), (.016, .05), (0, .052)], (-.135, y, .05), (-.135, y, -9), 10),
              *[rbox("INTAKE HOLDER", "chassis", (.05, .20, .03), (-.035, y - .16, z), .004, 1) for z in (h * .20, h * .70)])
    b.add(S.hose("INTAKE HOSE", "rubber", [(-.135, y - .06, .10), (-.12, .62, .06), (-.10, .44, .03), (-.05, .30, .00)], .075, 16 if c else 8, 3 if c else 1))
    return b.done()


def rack(v):
    """A rack for chains, straps and boards: round posts, a mesh wall, hooks with what hangs on them, a box below."""
    b, h, c = Bench(v), 1.35, v.close
    if not v.near:
        b.block("RACK", "alu", (.05, 2.1, h), (-.20, 0, h / 2), .02, 1)
        return b.done()
    n = 12 if c else 6
    b.pair([tube("RACK POST", "alu", [(-.20, 1.05, .02), (-.20, 1.05, h - .08), (-.20, 1.02, h - .02), (-.20, .96, h)], .03, n), rbox("RACK FOOT", "alu", (.14, .14, .012), (-.20, 1.05, .008), .003, 1)] + ([S.bolts("RACK BOLT", "steel", [(-.20 + q, 1.05 + w, .014) for q in (-.05, .05) for w in (-.05, .05)], (0, 0, 1), .018, .012)] if c else []))
    if c:
        for y in (-.43, .43):
            b.block("RACK PAD", "rubber", (.31, .092, .008), (-.20, y, .003), .003, 1)
            b.add(S.bolts("RACK ANCHOR", "steel", [(x, y, .006) for x in (-.32, -.08)], (0, 0, 1), .022, .014))
    b.add(tube("RACK BAR", "alu", [(-.20, -.96, h), (-.20, .96, h)], .03, n), *[tube("RACK BAR", "alu", [(-.20, -1.05, z), (-.20, 1.05, z)], .022, n) for z in (.14, .80)], rbox("RACK FLOOR", "alu", (.36, 2.16, .006), (-.20, 0, .003), 0, 0))
    b.add(*[tube("RACK MESH", "galv", [(-.176, y, .14), (-.176, y, h)], .0035, 4) for y in np.arange(-.98, 1.0, .10 if c else .20)], *([tube("RACK MESH", "galv", [(-.171, -1.02, z), (-.171, 1.02, z)], .0035, 4) for z in np.arange(.24, h, .10)] if c else ()))
    for y in np.linspace(-.8, .8, 5 if not c else 7):
        y = float(y)
        b.add(tube("RACK HOOK", "steel", [(-.20, y, .80), (-.27, y, .80), (-.285, y, .815), (-.285, y, .84)], .008, 6 if c else 4))
        if c:                                                         # chains: links lying across each other
            for k in range(11):
                R = np.eye(3) if k % 2 else np.array([[0., -1, 0], [1, 0, 0], [0, 0, 1]])
                z = .785 - .040 * k
                a = np.radians(np.arange(8) * 45)
                p = np.stack([0 * a, .016 * np.cos(a), .026 * np.sin(a)], 1)
                b.add(tube("LASHING CHAIN", "galv", p @ R.T + [-.270, y, z], .0055, 4, closed=True))
        else:
            b.add(tube("LASHING CHAIN", "galv", [(-.27, y, .80), (-.27, y, .32)], .012, 4))
    return b.done()


def spare(v):
    """The spare wheel upright behind the cab, on a post with a crank."""
    b, r, c = Bench(v), v.tyre_r, v.close
    up = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]
    y, x = -.45, -.06 - v.tyre_w / 2
    for p in loose_wheel(v, v.near, c):
        b.add(p.moved(up, (x, y, r + .03)))
    if not v.near:
        return b.done()
    b.add(rbox("SPARE WHEEL STAY", "chassis", (.04, .10, 2 * r * .80), (-.025, y, r * .82), .006, 1), rbox("SPARE WHEEL STAY", "chassis", (.05, .60, .08), (-.030, y, r + .03), .008, 1), rbox("SPARE WHEEL FOOT", "chassis", (v.tyre_w + .02, .70, .012), (x, y, .008), .003, 1),
          *[bar("SPARE WHEEL CHOCK", "chassis", [(x - v.tyre_w * .42, y + q * .30, .014), (x + v.tyre_w * .42, y + q * .30, .014)], [(-.04, 0), (.04, 0), (-q * .03, .06)], [0, 1.0, 0]) for q in (1, -1)],
          tube("SPARE WHEEL SCREW", "steel", [(-.02, y, r + .03), (x - .10, y, r + .03)], .014, 10 if c else 5))
    if c:
        b.add(rbox("SPARE WHEEL CLAMP", "chassis", (.014, .42, .07), (x - .075, y, r + .03), .004, 1), S.bolts("SPARE WHEEL NUT", "steel", [(x - .082, y, r + .03)], (-1, 0, 0), .04, .03), S.bolts("SPARE WHEEL BOLT", "steel", [(x + e, y + q, .014) for e in (-.10, .10) for q in (-.32, .32)], (0, 0, 1), .018, .012))
    return b.done()


def hydrogen(v):
    """Hydrogen bottles lying across in a steel rack behind the cab, a pipe from each to one valve, louvred doors on the sides, a vent on top."""
    b, c = Bench(v), v.close
    k, r = int(v.bottles or 4), .205
    h = .10 + k * (2 * r + .035)
    b.boxes = [((.62, 2.4, h), (-.37, 0, h / 2))]
    if not v.near:
        b.add(rbox("GAS RACK", "chassis", (.62, 2.40, h), (-.37, 0, h / 2), .02, 1))
        return b.done()
    for q in range(k):
        x = -.37
        z = .10 + r + q * (2 * r + .035)
        b.add(*bottle("GAS BOTTLE", "grey", 2.16, r, (x, 1.08, z), c, (0, -1.0, 0)))
        for y in (.70, -.70):
            b.add(S.turned("GAS BOTTLE STRAP", "stainless", [(r, 0), (r + .005, 0), (r + .005, .05), (r, .05)], (x, y, z), (x, y - 1, z), 26 if c else 12), rbox("GAS BOTTLE CRADLE", "chassis", (.56, .05, .012), (x, y - .025, z - r - .012), .003, 1))
        if c:
            b.add(S.hose("GAS PIPE", "steel", [(x, 1.14, z), (x, 1.165, z + .02), (x + .20, 1.165, z + .02), (x + .27, 1.165, z - .03)], .005, 5, 3))
    top = .10 + k * (2 * r + .035) + .03
    for y in (1.195, .675, -.675, -1.195):
        for x in (-.07, -.67):
            b.add(rbox("GAS RACK POST", "chassis", (.05, .05, top), (x, y, top / 2), .006, 1 if c else 0))
        b.add(rbox("GAS RACK BEAM", "chassis", (.60, .045, .05), (-.37, y, top - .025), .006, 1 if c else 0), rbox("GAS RACK BEAM", "chassis", (.60, .045, .05), (-.37, y, .030), .006, 1 if c else 0))
    for x in (-.07, -.67):
        b.add(rbox("GAS RACK BEAM", "chassis", (.045, 2.42, .05), (x, 0, top - .025), .006, 1 if c else 0), rbox("GAS RACK BEAM", "chassis", (.045, 2.42, .05), (x, 0, .030), .006, 1 if c else 0))
    b.add(rbox("GAS RACK ROOF", "alu", (.66, 2.45, .006), (-.37, 0, top + .003), .002, 1 if c else 0))
    if c:
        b.add(tube("GAS PIPE", "steel", [(-.10, 1.165, .14), (-.10, 1.165, top - .06)], .007, 6), rbox("GAS VALVE BOX", "stainless", (.10, .06, .16), (-.12, 1.16, .30), .008, 1), S.turned("VENT", "stainless", [(.02, 0), (.02, .10), (.034, .11), (.034, .13), (0, .135)], (-.37, .9, top), (-.37, .9, 9), 12),
              *[S.bracket("GAS RACK BRACE", "chassis", [(-.09, z0), (-.09, z0 + .045), (-.65, z0 + .40), (-.65, z0 + .355)], *sorted((s * 1.185, s * 1.191))) for s in (1, -1) for z0 in np.arange(.10, top - .42, .45)],
              plate("GAS SIGN", "mark_green", [(-.37, top * .5 - .09), (-.28, top * .5), (-.37, top * .5 + .09), (-.46, top * .5)], SIDE, 1.222, 1.225), rbox("GAS SIGN PLATE", "chassis", (.62, .006, .20), (-.37, 1.219, top * .5), .002, 1))
    return b.done()


MODULES = (
    Thing("deflectors", "Air deflectors", deflectors, version=2, weight=5, where="behind", mount="back_wall", asks=("gap", "cab_roof", "cab_width", "frame_z"), high=lambda v: v.cab_roof - v.frame_z - .35,
          needs=(("-side_fairings", "This cab brings its own side fairings, as long as there is room for them"),)),
    Thing("stack", "Upright exhaust", stack, version=2, weight=2, where="behind", asks=("cab_roof", "frame_z"), room=lambda v: .32, high=lambda v: v.cab_roof - v.frame_z, mass=.12),
    Thing("intake", "Raised air intake", intake, weight=2, where="behind", asks=("cab_roof", "frame_z"), room=lambda v: .28, needs=(("-air_intake", "This cab has its raised air intake already"),)),
    Thing("rack", "Rack for chains and straps", rack, version=2, weight=1, where="behind", room=lambda v: .40, high=lambda v: 1.4, mass=.12),
    Thing("spare_up", "Spare wheel, upright", spare, weight=1, where="behind", asks=("tyre_r", "tyre_w", "rim_r"), room=lambda v: v.tyre_w + .08, high=lambda v: 2 * v.tyre_r + .05, mass=.10),
    Thing("hydrogen", "Hydrogen bottles", hydrogen, weight=0, where="behind", room=lambda v: .74, high=lambda v: .13 + (v.bottles or 4) * .445 + .14, mass=lambda v: .15 * (v.bottles or 4) + .2, gives=("traction", "hydrogen"), fields=(Number("bottles", "Bottles", 2, 5, 1),)),
)
