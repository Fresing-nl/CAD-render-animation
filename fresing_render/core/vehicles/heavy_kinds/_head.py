"""The tractor head of pot and slab carriers (task 0889b), a tug for the harbour, and what bends between them and what they pull.

``head``: its zero on the ground under its axle; the joint's pin stands at x = -``joint``. ``tug``: its zero on the ground under its front axle, its fifth wheel at x = -``joint``.
"""
from __future__ import annotations

import math

import numpy as np

from ._carrier import shape
from ._marks import lettering
from ._steel import BED, FRONT, GREY, STEEL, TOP, Bench, badge, bar, bolts, cab, engine_house, girder, ladder, railing, rbox, revolve, rounded, slab, tube
from ._table import low_cab


def mudguard(b, x, y, r, w, a0=15, a1=165, mat=BED, t=.02, out=0):
    """A bent plate over a wheel, with an edge that stands down on the outside (``out`` = +1 / -1)."""
    n = b.v.pick(17, 8, 4)
    a = np.radians(np.linspace(a0, a1, n))
    P = [(x + r * math.cos(q), y, b.axle + r * math.sin(q)) for q in a]
    up = [(math.cos(q), 0, math.sin(q)) for q in a]
    b.add(bar("MUDGUARD", mat, P, [(-t / 2, -w / 2), (t / 2, -w / 2), (t / 2, w / 2), (-t / 2, w / 2)], up=up, angle=32))
    if b.v.near and out:
        b.add(bar("MUDGUARD EDGE", mat, P, [(-.09, -out * (-w / 2) - .008), (.006, -out * (-w / 2) - .008), (.006, -out * (-w / 2) + .008), (-.09, -out * (-w / 2) + .008)], up=up, angle=32))


def head(v, d):
    """Frame, engine house, cab, mudguards, steps, lamps, the fork the rear half hangs in. ``r``, ``w`` its tyres, ``y`` their middle, ``front`` its nose."""
    b = Bench(v)
    b.axle = r = d.r
    c = .012 if v.close else 0
    yi = d.y - d.w / 2 - .10                                        # up to here the frame may go
    smooth = d.look == "smooth"
    F, J, zf = d.front, d.joint, 2 * r + .16                         # nose, joint, the floor over the wheels
    fw = min(yi, .95)
    # frame: a box between the wheels, a nose, the axle's housing
    girder(b, "HEAD FRAME", (F - .15, 0, r * 1.08), (-J + .42, 0, r * 1.08), (2 * fw * .82, r * .85), mat=GREY, far=True)
    b.block("HEAD NOSE", BED, (.32, 2 * (d.y + d.w / 2), r * .78), (F - .16, 0, r * 1.05), .05 if smooth and v.near else c, v.pick(3, 1, 1), far=True)
    if v.near:
        n = v.pick(28, 14, 7)
        for s in (1, -1):
            b.add(revolve("AXLE HOUSING", GREY, [(0, 0), (r * .30, 0), (r * .22, yi - fw * .7), (r * .22, yi - fw * .7 + .12), (0, yi - fw * .7 + .12)], n).moved(np.diag([1., s, 1]), (0, s * fw * .78, r)))
            for k in range(6):                                       # warning stripes on the nose
                y0 = s * (d.y + d.w / 2 - .10 - k * .22)
                b.add(slab("STRIPES", "black", [(y0, r * .74), (y0 - s * .11, r * .74), (y0 - s * .22, r * .92), (y0 - s * .11, r * .92)], FRONT, F, F + .003))
            if v.close:
                b.add(tube("TOWING EYE", STEEL, [(F + .02, s * .55 + .07 * math.cos(a), r * 1.05 + .07 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)], .022, 7, closed=True))
    for s in (1, -1):
        mudguard(b, 0, s * d.y, r + .13, d.w + .10, 8, 172, out=s)
        b.lamp("HEAD LAMP", f"low_{'l' if s > 0 else 'r'}", "dipped", (.05, .26, .16), (F + .012, s * (d.y + d.w / 2 - .30), r * 1.22), (1, 0, -.1), .02, "white_lamp")
        b.lamp("INDICATOR", f"indicator_f{'l' if s > 0 else 'r'}", "indicator", (.05, .12, .12), (F + .012, s * (d.y + d.w / 2 - .55), r * 1.22), (1, 0, 0), .015, "lens_amber", function="left" if s > 0 else "right")
    # floor over the wheels, with a railing
    x1 = -J + .75
    b.block("HEAD FLOOR", GREY, (F - .05 - x1, 2 * (d.y + d.w / 2) - .10, .06), ((F - .05 + x1) / 2, 0, zf - .03), c, 1, far=True)
    cl, cw, ch = 1.60, min(1.35, d.y + d.w / 2 - .55), 1.95
    cy = (d.y + d.w / 2) - .08 - cw / 2
    cx = F - .10 - cl / 2
    detailed = v.full and getattr(d, "cab_top", None) is not None
    if detailed:
        from ._operator import station
        ch = d.cab_top - zf - .085
        station(b, (cx, cy, zf), ch)
    elif smooth:
        low_cab(b, (cx, cy, zf), (cl, cw, ch), 1, 1)
    else:
        cab(b, (cx, cy, zf), (cl, cw, ch), (1, 0, 0), side=1, floor=False, roof=GREY)
    ex0, ex1 = x1 + .10, F - .45                                      # the engine beside and behind the cab
    ey1 = cy - cw / 2 - .16
    ey0 = -(d.y + d.w / 2) + .55
    if ey1 - ey0 < .9:
        ey0 = ey1 - .9
    if detailed:
        from ._diesel import package
        package(b, ((ex0+ex1)/2, (ey0+ey1)/2, zf), ex1-ex0, ey1-ey0, d.engine)
    else:
        engine_house(b, ex0, ex1, ey0, ey1, zf, zf + d.engine, mat=BED if smooth else "panel_grey", doors=max(2, round((ex1 - ex0) / .8)))
    if v.near:
        ys = -(d.y + d.w / 2) + .08
        railing(b, [(F - .15, ys, zf), (x1 + .08, ys, zf)], high=1.0, every=1.1)
        yo = d.y + d.w / 2 - .08
        railing(b, [(x1 + .55, yo, zf), (x1 + .08, yo, zf), (x1 + .08, ey1 + .10, zf)], high=1.0, every=1.1)
        if detailed:
            from ._service import tractor_access
            tractor_access(b, zf, yo, ex0, ex1, ey0, ey1, r)
        else:
            ladder(b, (x1 + .85, yo + .13, .42), zf, (0, -1, 0), wide=.42, cage=False, off=.10)
        lettering(b, d.text, (F + .001, 0, r * 1.22), (1, 0, 0), .30, board=False)
        badge(b, (ex1 + .003, (ey0 + ey1) / 2, zf + d.engine * .84), (1, 0, 0), .15)
    if detailed:
        cx, cy, ch = ex1+.57, ey0+.17, d.engine
        b.block("BEACON BRACKET", GREY, (.19, .13, .08), (ex1+.086, cy, zf+ch-.086))
        from ._service import lamps
        lamps(b)
    b.add(revolve("BEACON POST", "black", [(0, .02), (.045, .02), (.045, -.16), (0, -.16)], v.pick(20, 10, 5), "z").moved(t=(cx - .45, cy, zf + ch + .05)))
    b.lamp("BEACON", "beacon_h", "beacon", (.13, .13, .16), (cx - .45, cy, zf + ch + .12), (1, 0, 0), .05, "lens_amber")
    # the fork: two thick plates with the pin through them
    if v.near:
        for z in (r * .74, r * 1.42):
            o = rounded([(-J + .45, -.42), (-J + .10, -.30), (-J - .20, -.26), (-J - .20, .26), (-J + .10, .30), (-J + .45, .42)], .10, v.pick(5, 2, 1))
            b.add(slab("JOINT FORK", GREY, o, TOP, z - .05, z + .05, .01 if v.close else 0, sides=2))
        b.add(revolve("JOINT PIN", STEEL, [(0, r * .60), (.13, r * .60), (.13, r * 1.56), (.17, r * 1.56), (.17, r * 1.60), (0, r * 1.60)], v.pick(28, 14, 7), "z").moved(t=(-J, 0, 0)))
        if v.close:
            b.add(bolts("JOINT BOLTS", [(-J + .125 * math.cos(a), .125 * math.sin(a), r * 1.60) for a in np.arange(8) * math.pi / 4], "z", .013, .012))
    model = b.done()
    # Full includes the cab (300k budget) as well as the tractor head.
    if detailed:
        from ..kit import within
        model.parts = within(model.parts, 300000)
        model.made = True
    return model


def bend_cylinders(b, a, c, off, z, name="STEERING CYLINDER"):
    """Two cylinders beside the joint, from the head's lugs at x = ``a`` to the rear's at ``c``; they are drawn straight and go with the rear half."""
    n = b.v.pick(18, 8, 5)
    for s in (1, -1):
        p, q = np.array([a, s * off, z]), np.array([c, s * (off + .12), z])
        m = p + (q - p) * .55
        b.add(tube(name, "castiron", [q, m], .085, n), tube(name, "chrome", [m, p], .045, n))
        for e in (p, q):
            b.add(revolve(name + " EYE", GREY, [(0, .08), (.11, .08), (.11, -.08), (0, -.08)], n, "z").moved(t=e))


# --------------------------------------------------------------------------------------------- the tug
def tug(v, d):
    """A harbour tug: a low frame, a cab for one at the left, the engine beside it, a fifth wheel that lifts, ladders at the back."""
    b = Bench(v)
    b.axle = r = d.r
    smooth = d.look == "smooth"
    B, J, F = d.base, d.joint, 1.30
    c = .012 if v.close else 0
    rear = -B - 1.05
    z = 2 * r * .62
    for s in (1, -1):                                              # its two long beams
        girder(b, "TUG BEAM", (F - .10, s * .42, z + .12), (rear, s * .42, z + .12), (.12, .30), mat=GREY, far=False)
    b.boxes.append(((F - rear, 1.0, .34), ((F + rear) / 2, 0, z + .12)))
    b.block("TUG NOSE", BED, (.26, 2.44, .52), (F - .13, 0, z + .08), .08 if smooth and v.near else c, v.pick(4, 2, 1), far=True)
    fz = 2 * r + .13
    x1 = -1.05
    b.block("TUG FLOOR", BED, (F - .05 - x1, 2.44, .07), ((F - .05 + x1) / 2, 0, fz - .035), c, 1)
    for s in (1, -1):
        mudguard(b, 0, s * 1.02, r + .09, .42, 12, 168, out=s)
    cl, cw, ch = 1.62, 1.18, 1.86
    cx = F - .16 - cl / 2
    if smooth:
        low_cab(b, (cx, .60, fz), (cl, cw, ch), 1, 1)
    else:
        cab(b, (cx, .60, fz), (cl, cw, ch), (1, 0, 0), side=1, floor=False, roof=BED)
    engine_house(b, x1 + .10, F - .42, -1.18, -.10, fz, fz + .84, mat=BED, doors=2)
    b.add(revolve("BEACON POST", "black", [(0, .02), (.045, .02), (.045, -.16), (0, -.16)], v.pick(20, 10, 5), "z").moved(t=(cx - .45, .60, fz + ch + .03)))
    b.lamp("BEACON", "beacon_t", "beacon", (.13, .13, .16), (cx - .45, .60, fz + ch + .10), (1, 0, 0), .05, "lens_amber")
    for s in (1, -1):
        b.lamp("HEAD LAMP", f"low_{'l' if s > 0 else 'r'}", "dipped", (.05, .24, .14), (F + .012, s * .96, z + .14), (1, 0, -.1), .02, "white_lamp")
        b.lamp("INDICATOR", f"indicator_f{'l' if s > 0 else 'r'}", "indicator", (.05, .09, .14), (F + .012, s * 1.15, z + .14), (1, 0, 0), .015, "lens_amber", function="left" if s > 0 else "right")
        b.lamp("TAIL LAMP", f"tail_{'l' if s > 0 else 'r'}", "tail", (.04, .20, .10), (rear - .02, s * .30, z + .12), (-1, 0, 0), .012, "lens_red")
    if v.near:
        n = v.pick(36, 18, 8)
        for s in (1, -1):                                          # guards over the rear wheels, steps to the cab
            b.block("TUG GUARD", GREY, (2 * r + .30, .58, .03), (-B, s * .96, 2 * r + .13), 0, 0)
            for x in (-B - r - .08, -B + r + .08):
                b.block("TUG GUARD FOOT", GREY, (.04, .50, .05), (x, s * .70, 2 * r + .10), 0, 0)
                b.block("TUG GUARD FOOT", GREY, (.04, .05, 2 * r + .10 - z), (x, s * .47, (2 * r + .10 + z) / 2), 0, 0)
        for k in range(2):
            b.block("TUG STEP", "galv", (.50, .24, .035), (x1 + .32, 1.12, .40 + .32 * k), .005, 1)
        b.add(tube("GRAB RAIL", "yellow_hose", [(x1 + .06, 1.17, .45), (x1 + .06, 1.17, fz + 1.05), (x1 + .06, .40, fz + 1.05), (x1 + .06, .40, fz)], .019, v.pick(10, 6, 4)))
        b.add(tube("TUG TANK", "alu", [(-1.25, -.86, z + .02), (-1.95, -.86, z + .02)], .27, n))
        for s in (1, -1):
            for x in (-1.36, -1.72):
                b.block("TANK BRACKET", GREY, (.07, .26, .20), (x, s * .56, z + .05), 0, 0)
        b.block("TUG BATTERY", "black", (.62, .42, .40), (-1.50, .84, z + .02), .03 if v.close else 0, 1)
        # the fifth wheel on its lifting arm
        top = d.fifth
        b.add(revolve("FIFTH WHEEL", GREY, [(.10, top), (.46, top), (.46, top - .07), (.10, top - .09)], n, "z", closed=True).moved(t=(-J, 0, 0)))
        b.add(slab("FIFTH WHEEL HORN", GREY, [(-J - .30, -.40), (-J - .78, -.34), (-J - .78, -.16), (-J - .30, -.08)], TOP, top - .07, top - .01), slab("FIFTH WHEEL HORN", GREY, [(-J - .30, .08), (-J - .78, .16), (-J - .78, .34), (-J - .30, .40)], TOP, top - .07, top - .01))
        for s in (1, -1):
            girder(b, "FIFTH WHEEL ARM", (-1.35, s * .24, z + .34), (-J, s * .24, top - .12), (.10, .16), mat=GREY, far=False)
            b.add(tube("LIFT CYLINDER", "castiron", [(-J + .35, s * .24, z), (-J + .18, s * .24, (z + top) / 2)], .07, v.pick(16, 8, 5)), tube("LIFT CYLINDER", "chrome", [(-J + .18, s * .24, (z + top) / 2), (-J + .08, s * .24, top - .14)], .04, v.pick(16, 8, 5)))
        if v.close:
            for k, m in enumerate(("red_hose", "yellow_hose", "black")):
                if k == 0:
                    b.block("HOSE POST", GREY, (.05, .24, .62), (x1 + .065, .05, fz + .30), .01 if v.close else 0, 1)
                b.add(tube("AIR HOSE", m, [(x1 + .04, -.02 + .07 * k, fz + .55), (x1 - .35, .05 + .07 * k, fz + .15), (x1 - .8, .05 * k, fz + .02), (-J + .55, .05 * k, top - .02)], .013, 7, spline=5))
        lettering(b, d.text, (F + .001, 0, z + .10), (1, 0, 0), .22)
        badge(b, (F - .41, -.64, fz + .62), (1, 0, 0), .13)
        b.add(rbox("TUG REAR BEAM", GREY, (.12, .96, .26), (rear + .024, 0, z + .12), .01, 1))
    else:
        b.block("FIFTH WHEEL", GREY, (.9, .9, .10), (-J, 0, d.fifth - .05), 0, 0)
    return b.done()


shape("head", "Tractor head", head, full=True)
shape("tug", "Tug", tug)
