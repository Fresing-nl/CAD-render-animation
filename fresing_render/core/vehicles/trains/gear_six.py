"""Bogies with three driven axles (task 0905c1): the one with large wheels of a heavy electric locomotive, and the shorter one of a diesel. The pieces at the axles, the springs, dampers and
the end's brake are those of ``gear_loco``; the long frame, clasp brakes, cylinders and sand boxes are drawn here. x forward, z from the rail; its middle axle at x = 0."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M
from ..kit import SIDE, TOP, rect, revolve, rounded, tube
from ..train_frame import Field, Gear, Number, Option
from ..trains_plain.gear import WIDE, at_axles
from ._look import LIMITS, Look, drawn
from .gear_loco import axle_box, brakes, damper, side_dampers, spring

B = "bogiegrey"


def three(clasp, yaw):
    """``clasp`` = brake blocks on both sides of every wheel, with their cylinders outside on the frame; ``yaw`` = long dampers against swinging."""
    @drawn
    def make(v):
        return _three(v, clasp, yaw)
    return make


def _three(v, clasp, yaw):
    s, r, X, top = Look(v, LIMITS["bogie"]), v.wheel_r, v.axles_x[0], v.gear_high
    g = (v.gauge - 1.435) / 2
    y, w = 1.005 + g, .755 + g                                   # the middle of the side frame, of the wheel's tread
    end, hi, lo = X + .56, top - .09, r + .185
    low = lo - .235
    half = [(0, lo), (.36, lo), (.60, low), (X - .60, low), (X - .36, lo), (X + .36, lo), (end, lo + .03), (end, hi - .07), (X + .36, hi), (0, hi)]
    full = [*half[1:-1], *((-a, b) for a, b in half[1:-1][::-1])]
    if not v.near:
        s.both(M.slab("BOGIE SIDE", B, np.array(full), SIDE, y - .08, y + .08, 0))
        for x in v.axles_x:
            s.box("AXLE BOX", B, (x - .17, x + .17), (y - .05, y + .16), (r - .17, r + .17), 0, 0, both=True)
        s.box("BOGIE MIDDLE", "chassis", (-X + .3, X - .3), (-.5, .5), (.40, hi - .1), 0, 0)
        for k in (1, -1):
            s.boxes.append(((2 * end, .2, hi - .5), (0, k * y, (hi + .5) / 2)))
        return s.ready()
    n = len(full)
    outline = rounded(full, [.10, .12, .12, .10, .03, .04, .12, .06, .06, .12, .04, .03, .10, .12, .12, .10][:n], 4)
    s.both(M.slab("BOGIE SIDE", B, outline, SIDE, y - .075, y + .075, .010, both=False))
    s.both(M.slab("BOGIE FLANGE", B, [(-X - .36, y - .10), (X + .36, y - .10), (X + .36, y + .10), (-X - .36, y + .10)], TOP, hi - .012, hi + .004, .003, seg=1))
    for a, b in ((.60, X - .60), (-X + .60, -.60)):
        s.both(M.slab("BOGIE FLANGE", B, [(a, y - .10), (b, y - .10), (b, y + .10), (a, y + .10)], TOP, low - .012, low + .004, .003, seg=1))
    # ---- at the outer axles: four times the same; the middle one has a side of its own
    q, m = [], []
    axle_box(q, v, r, X, y, lo, B)
    brakes(q, v, r, X, y, end, hi, B, g)
    q += damper("AXLE DAMPER", (X + .415, y + .110, r - .03), (X + .415, y + .110, hi - .02), .036, .55)
    q += spring("BODY SPRING", (X * .50 - .17, y - .01), .118, .020, hi, top + .05, 2.2) + spring("BODY SPRING", (X * .50 + .17, y - .01), .118, .020, hi, top + .05, 2.2)
    if clasp:
        clasps(q, v, r, X, y, w, lo, hi)
    axle_box(m, v, r, 0.0, y, lo, B)
    m += damper("AXLE DAMPER", (.415, y + .110, r - .03), (.415, y + .110, hi - .02), .036, .55)
    for p in q:
        s.put(p, p.mirrored(), p.moved(np.diag([-1., -1, 1])), p.mirrored().moved(np.diag([-1., -1, 1])))
    s.both(m)
    if yaw:
        s.both([p.moved(t=(X * .5 + .12, 0, 0)) for p in side_dampers(v, y, top, B)])
    # ---- across, inside: two beams with the pivot between them, the end tubes, three motors with their gear cases
    for x in (X * .5, -X * .5):
        s.put(M.slab("BOGIE MIDDLE", B, rounded([(x - .16, .46), (x + .16, .46), (x + .16, hi - .04), (x - .16, hi - .04)], .03, 2), SIDE, -y + .07, y - .07, .006))
    for k in (1, -1):
        s.put(tube("END TUBE", B, [(k * (end - .07), -y, hi - .13), (k * (end - .07), y, hi - .13)], .058, v.pick(16, 9, 5)))
    for axle, way in ((X, -1), (0, -1), (-X, 1)):
        c = axle + way * r * 1.28
        s.put(M.turned("MOTOR", "chassis", [(0, -.50), (.25, -.50), (.29, -.46), (.29, .40), (.25, .44), (0, .44)], v.pick(24, 12, 6)).moved(t=(c, 0, r + .02)))
        s.put(M.slab("GEAR CASE", "chassis", rounded([(c - .33 * -way, .33), (axle + .30 * -way, .24), (axle + .42 * -way, r), (axle + .28 * -way, r + .34), (c - .33 * -way, r + .30)][::way], .08, v.pick(4, 2, 1)), SIDE, -.52, -.30, .010))
    s.put(tube("TRACTION ROD", "castiron", [(-X * .5, 0, .38), (X + .35, 0, .47)], .045, v.pick(12, 7, 4)))
    return s.ready()


def clasps(q, v, r, X, y, w, lo, hi):
    """Blocks before and behind the wheels on hangers; outside on the frame, between two axles, the two cylinders that press them, their levers, hoses, a box for sand with its lid."""
    a = np.radians(np.linspace(-15, 15, v.pick(9, 5, 3)))
    for x, way in ((X, -1), (0, 1)):
        arc = lambda e: [(x + way * (r + e) * math.cos(t), r - .04 + (r + e) * math.sin(t)) for t in a]                                   # noqa: E731
        q.append(M.slab("BRAKE BLOCK", "castiron", arc(.010) + arc(.060)[::-1], SIDE, w - .045, w + .045, .004))
        h = x + way * (r + .085)
        q.append(M.slab("BRAKE HANGER", B, rounded([(h - .030, r - .16), (h + .030, r - .16), (h + .026 + way * .02, hi - .10), (h - .026 + way * .02, hi - .10)], .02, 2), SIDE, w - .012, w + .012, .003))
        q.append(tube("BRAKE BEAM", B, [(h, .0, r - .11), (h, w + .16, r - .11)], .026, v.pick(10, 6, 4)))
    mid, o = X * .5, y + .165
    # the cylinder lies along the frame, its rod out to a lever on either side
    c = np.array([mid + .06, o + .02, lo - .13])
    turn = np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]])
    q.append(M.turned("BRAKE CYLINDER", B, [(0, -.17), (.075, -.17), (.100, -.15), (.100, .03), (.118, .035), (.118, .060), (.100, .065), (.094, .15), (.05, .17), (0, .17)], v.pick(26, 12, 6)).moved(turn, c))
    q.append(tube("BRAKE ROD", "worn", [c + [.15, 0, 0], c + [.27, -.02, -.01]], .018, v.pick(10, 6, 4)))
    for k, z1 in ((.29, hi - .06), (-.27, hi - .10)):
        q.append(M.slab("BRAKE LEVER", B, rounded([(c[0] + k - .030, low_of(r)), (c[0] + k + .030, low_of(r)), (c[0] + k + .024, z1), (c[0] + k - .024, z1)], .022, 2), SIDE, o - .012, o + .012, .003))
        q.append(tube("LEVER PIN", "zinc", [(c[0] + k, y + .07, z1 - .04), (c[0] + k, o + .03, z1 - .04)], .018, v.pick(10, 6, 4)))
    q.append(M.slab("CYLINDER FOOT", B, rounded([(c[0] - .13, c[2] - .02), (c[0] + .10, c[2] - .02), (c[0] + .10, c[2] + .16), (c[0] - .13, c[2] + .16)], .02, 2), SIDE, y + .06, y + .080, .003))
    # its hose, from the pipe along the frame
    q += M.hose([(c[0] - .16, o + .02, c[2] + .02), (c[0] - .26, o + .055, c[2] - .03), (c[0] - .34, o + .04, c[2] + .10), (c[0] - .33, y + .10, hi - .05)], .012)
    q.append(tube("BRAKE PIPE", "galv", [(.45, y + .092, hi - .035), (X - .45, y + .092, hi - .035)], .0085, v.pick(8, 5, 4)))


@drawn
def stiff(v):
    return _stiff(v)


def _stiff(v):
    """The axles of a small locomotive in the frame itself: a long plate over the boxes, two coil springs at each, blocks before and behind every wheel, a sand pipe and a guard at both ends."""
    s, r, top, A = Look(v, LIMITS["bogie"]), v.wheel_r, v.gear_high, v.axles_x
    g = (v.gauge - 1.435) / 2
    X, y, w = max(A), 1.005 + g, .755 + g
    end, hi, lo = X + min(.56, r + .10), top - .06, min(r + .185, top - .22)
    if not v.near:
        s.both(M.slab("BOGIE SIDE", "chassis", rect(-end, lo, end, hi, 0), SIDE, y - .06, y + .06, 0))
        for x in A:
            s.box("AXLE BOX", "chassis", (x - .17, x + .17), (y - .05, y + .14), (r - .17, r + .17), 0, 0, both=True)
        for k in (1, -1):
            s.boxes.append(((2 * end, .2, hi - .5), (0, k * y, (hi + .5) / 2)))
        return s.ready()
    s.both(M.slab("BOGIE SIDE", "chassis", rounded(rect(-end, lo, end, hi, 0), .05, 3), SIDE, y - .060, y + .060, .008, both=False))
    room = min(abs(a - b) for a, b in zip(A[:-1], A[1:])) if len(A) > 1 else 9.0
    q = []
    axle_box(q, v, r, 0.0, y, lo, "chassis") if room > 1.5 else small_box(q, v, r, 0.0, y, lo)
    a = np.radians(np.linspace(-15, 15, v.pick(9, 5, 3)))
    for way in (1, -1):                                          # a block on each side of the wheel on its hanger
        arc = lambda e: [(way * (r + e) * math.cos(t), r - .04 + (r + e) * math.sin(t)) for t in a]                               # noqa: E731,B023
        h = way * (r + .085)
        if 2 * (r + .12) < room or len(A) < 2:
            q += [M.slab("BRAKE BLOCK", "castiron", (arc(.010) + arc(.060)[::-1])[::way], SIDE, w - .045, w + .045, .004), tube("BRAKE BEAM", "chassis", [(h, .0, r - .11), (h, w + .16, r - .11)], .026, v.pick(10, 6, 4)),
                  M.slab("BRAKE HANGER", "chassis", rounded([(h - .030, r - .16), (h + .030, r - .16), (h + .026, hi - .10), (h - .026, hi - .10)], .02, 2), SIDE, w - .012, w + .012, .003)]
    for x in A:
        s.both([p.moved(t=(x, 0, 0)) for p in q])
    e = []
    f = X + r
    e += [tube("SAND PIPE", "blackpaint", [(f + .16, y - .06, top + .05), (f + .15, w + .08, .52), (f + .06, w + .010, .30), (f - .010, w, .175)], .032, v.pick(12, 7, 4), spline=v.pick(5, 3, 0)), tube("SAND NOZZLE", "worn", [(f + .010, w, .215), (f - .060, w, .125)], .024, v.pick(12, 7, 4))]
    for p in e:
        s.put(p, p.mirrored(), p.moved(np.diag([-1., -1, 1])), p.mirrored().moved(np.diag([-1., -1, 1])))
    # ---- inside: beams across, a shaft from the gearbox in the middle to a case on every axle
    s.put(M.slab("GEARBOX", "chassis", rounded([(-.42, r - .10), (.42, r - .10), (.42, top - .06), (-.42, top - .06)], .06, 3), SIDE, -.42, .42, .015) if len(A) % 2 == 0 else M.slab("GEARBOX", "chassis", rounded([(-.60, r + .13), (.60, r + .13), (.60, top + .10), (-.60, top + .10)], .06, 3), SIDE, -.42, .42, .015))
    for x in A:
        s.put(M.slab("GEAR CASE", "chassis", rounded([(x - .26, r - .24), (x + .26, r - .24), (x + .30, r + .05), (x + .16, r + .26), (x - .16, r + .26), (x - .30, r + .05)], .07, v.pick(4, 2, 1)), SIDE, -.24, .24, .012))
    for a_, b_ in zip(A[:-1], A[1:]):
        s.put(tube("DRIVE SHAFT", "castiron", [(a_ - .28, 0, r + .06), (b_ + .28, 0, r + .06)], .052, v.pick(14, 8, 5)))
        s.box("FRAME TIE", "chassis", ((a_ + b_) / 2 - .05, (a_ + b_) / 2 + .05), (-y + .06, y - .06), (hi - .16, hi - .04), .006, 1)
    s.both(tube("BRAKE PIPE", "galv", [(-end + .1, y + .075, hi - .03), (end - .1, y + .075, hi - .03)], .0085, v.pick(8, 5, 4)))
    return s.ready()


def small_box(q, v, r, X, y, lo):
    """An axle box between two straight guides under a leaf of springs: for axles that stand close together."""
    q += [M.slab("AXLE BOX", "castiron", rounded([(X - .15, r - .16), (X + .15, r - .16), (X + .15, r + .12), (X - .15, r + .12)], .05, 3), SIDE, y - .08, y + .09, .012),
          M.turned("AXLE COVER", "chassis", [(0, y + .13), (.07, y + .13), (.085, y + .12), (.115, y + .115), (.115, y + .085), (0, y + .085)], v.pick(24, 12, 6)).moved(t=(X, 0, r))]
    for k in (-1, 1):
        q.append(M.slab("AXLE GUIDE", "chassis", [(X + k * .19 - .03, r - .22), (X + k * .19 + .03, r - .22), (X + k * .19 + .03, lo + .04), (X + k * .19 - .03, lo + .04)], SIDE, y - .06, y + .07, .004))


def low_of(r):
    return r - .16


MODULES = (
    Gear("six_large", "Bogie, three axles, large wheels", three(True, False), version=1, weight=2, kinds=("rail_loco",), axles=lambda v: (2.225, 0.0, -2.225), wheel=lambda v: .625, half=lambda v: 2.87, high=1.12, load=22.5, speed=140, mass=25.0,
         driven=lambda v: tuple(range(9)), bend=100, asks=("axles_x", "wheel_r", "gauge", "gear_high")),
    Gear("six", "Bogie, three axles", three(False, True), version=2, weight=3, kinds=("rail_loco",), axles=lambda v: (2.075, 0.0, -2.075), wheel=lambda v: .533, half=lambda v: 2.7, high=1.08, load=22.5, speed=160, mass=21.0,
         driven=lambda v: tuple(range(9)), bend=90, asks=("axles_x", "wheel_r", "gauge", "gear_high")),
    Gear("stiff", "Axles in one stiff frame", stiff, version=2, weight=1, kinds=("rail_loco",), axles=at_axles, wheel=lambda v: (v.wheel or 1.25) / 2, half=lambda v: at_axles(v)[0] + (v.wheel or 1.25) / 2 + .15, high=1.05, load=22.5,
         speed=80, mass=lambda v: 2.6 * int(v.axles), driven=lambda v: tuple(range(9)), bend=50, gauges=tuple(sorted((1.0, 1.067, .75, *WIDE))),
         fields=(Field("axles", "Axles", tuple(Option(str(n), str(n)) for n in (2, 3, 4, 5, 6))), Number("wheel", "Wheels across", .6, 2.1, .01), Number("base", "First to last axle", 1.4, 9.0, .01)), asks=("axles_x", "wheel_r", "gauge", "gear_high")),
)
