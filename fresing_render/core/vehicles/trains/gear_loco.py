"""What a modern locomotive runs on (task 0905b): wheels with brake discs bolted to them; a bogie with welded side frames, axle boxes on arms, coil springs, dampers, sand pipes, block brakes
that clean the wheels, two motors. x forward, z from the rail; the bogie's middle at x = 0. Sizes: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, revolve, rounded, tube
from ..train_frame import Gear, Shape
from ._look import LIMITS, Look, drawn


@drawn
def wheelset(v):
    model = _wheelset(v)
    if v.rubber_run:
        # Keep the flanged wheels for points. The outer tyres turn with
        # their axle, including in the film. Dimensions in tasks/1045/REF.md.
        r = v.wheel_r
        tread = [(r - .09, 1.09), (r - .02, 1.09), (r, 1.12), (r, 1.28), (r - .02, 1.31), (r - .09, 1.31)]
        if v.close:
            for y in (1.245, 1.20, 1.155):
                tread[3:3] = [(r, y - .005), (r - .012, y - .004), (r - .012, y + .004), (r, y + .005)]
        for name, mat, profile in (("LOAD TYRE", "rubber", tread),
                                   ("TYRE RIM", "wheelpaint", [(0, .96), (.11, .96), (.11, 1.17), (r - .09, 1.11),
                                                               (r - .09, 1.29), (r - .12, 1.29), (.10, 1.22), (0, 1.25)])):
            part = M._revolved(name, mat, profile, v.pick(52, 22, 8))
            model.parts.extend((part, part.mirrored()))
    return model


def _wheelset(v):
    if v.full:
        from ._gear_pit import wheelset as whole
        return whole(v)
    return _simple(v)


def _simple(v):
    """Turns as one: x = z = 0 is its axle. Rim 135 mm wide, flange 28 mm high; the backs of the wheels 1,360 mm apart on 1,435 mm track."""
    s, r, back = Look(v, LIMITS["set"]), v.wheel_r, (v.gauge - .075) / 2
    city = bool(getattr(v, "city", False))                      # a metro's or tram's: its gear case belongs to the bogie, its brake discs turn with it
    big = bool(v.driven) and r > .48
    k = min(1.0, r / .46)
    hub = .115 * k if not big else .135
    n = v.pick(56, 26, 12)
    if not v.near:
        prof = [(0, .135), (r, .135), (r + .024, .0), (0, .0)]
        s.both(M._revolved("WHEEL", "wheelrust", [(a, back + b) for a, b in prof[::-1]], n, 40))
        return s.ready()
    if v.close:
        inner = [(hub, -.02), (hub + .03, .040), (r - .105 * k, .030), (r - .066 * k, 0), (r + .010, 0)]
        flange = [(r + .010, 0), (r + .028, .010), (r + .022, .024), (r + .002, .042), (r - .004, .130), (r - .010, .135)]
        outer = [(r - .010, .135), (r - .062 * k, .135), (r - .068 * k, .126), (r - .078 * k, .084), (r - .115 * k, .070), (hub + .03, .092), (hub + .010, .132), (.085, .140)]
    else:
        inner = [(.085, 0), (hub + .02, .0), (hub + .03, .04), (r - .10 * k, .03), (r - .07 * k, 0), (r + .012, 0)]
        flange = [(r + .012, 0), (r + .028, .012), (r + .002, .040), (r - .008, .135)]
        outer = [(r - .008, .135), (r - .066 * k, .135), (r - .08 * k, .075), (hub + .03, .092), (hub, .140), (.085, .140)]
    rim = "wheelpaint" if big else "wheelrust"
    for name, mat, prof in (("WHEEL", rim, inner), ("WHEEL TREAD", "tread", flange), ("WHEEL", rim, outer)):
        s.both(M._revolved(name, mat, [(a, back + b) for a, b in prof], n, 34))
    if big:                                                     # the brake disc bolted on: a ring in the wheel's hollow
        a0, a1 = r * .60, r - .088
        ring = [(a0, .080), (a0, .118), (a0 + .008, .124), (a1 - .008, .124), (a1, .118), (a1, .080)]
        s.both(M._revolved("BRAKE DISC", "discrust", [(a, back + b) for a, b in ring[::1 if v.close else 5] or ring], n, 34) if v.close else
               M._revolved("BRAKE DISC", "discrust", [(a0, back + .080), (a0, back + .122), (a1, back + .122), (a1, back + .080)], n, 34))
        for q, m in (((a0 + a1) / 2, 22),):
            s.close(M.around([M.slab("DISC BOLT", "wheelpaint", M.arc(0, 0, .0140, 0, 360, 9)[:-1], SIDE, back + .1235, back + .132, .0, both=False).moved(t=(q, 0, 0))], m), both=True)
    if .28 < r < .32:                                           # a low-floor tram's: no axle between them, the aisle is there; each turns on a stub
        s.both(tube("AXLE", "castiron", [(0, back - .020, 0), (0, back + .30, 0)], .070, v.pick(20, 12, 6)))
    elif .32 <= r < .34:                                        # an old tram's: its frame lies between the wheels, outside only the hub's cap shows
        s.put(tube("AXLE", "castiron", [(0, -back - .13, 0), (0, back + .13, 0)], .070, v.pick(20, 12, 6)))
        s.both(M._revolved("HUB CAP", "wheelpaint", [(.098, back + .10), (.098, back + .150), (.080, back + .162), (.030, back + .168), (0, back + .168)], v.pick(28, 14, 6)))
        if v.driven and not city:
            s.put(revolve("GEAR WHEEL CASE", "chassis", [(0, .20), (r * .60, .20), (r * .64, .22), (r * .64, .34), (r * .60, .36), (0, .36)], v.pick(28, 14, 6), "y"))
    else:
        s.put(tube("AXLE", "castiron", [(0, -back - .30, 0), (0, -back - .13, 0), (0, back + .13, 0), (0, back + .30, 0)], np.array([.070, .080, .080, .070]), v.pick(20, 12, 6)))
        if v.driven and not city:
            s.put(revolve("GEAR WHEEL CASE", "chassis", [(0, .20), (r * .60, .20), (r * .64, .22), (r * .64, .34), (r * .60, .36), (0, .36)], v.pick(28, 14, 6), "y"))
    if city and v.close:
        from ._gear_pit import discs_near
        s.put(*discs_near(v))
    if v.close:                                                 # what shows it turn: a paint mark across rim and disc, the balance weight's dent
        s.both(M.slab("WHEEL MARK", "white", [(r - .058, -.012), (r - .014, -.012), (r - .014, .012), (r - .058, .012)], SIDE, back + .1345, back + .1356, 0))
    return s.ready()


# --------------------------------------------------------------------------------------------- the bogie
def damper(name, a, b, r, share=.58, mat="bogiegrey"):
    """A hydraulic damper: its two barrels, one over the other, an eye with a rubber at each end."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = (b - a) / np.linalg.norm(b - a)
    L = np.linalg.norm(b - a)
    n = 18 if M.close() else 9 if not M.light() else 5
    y = np.array([0, 1.0, 0])
    if M.light():
        return [tube(name, mat, [a, b], r, 5)]
    e = r * .5                                                   # both barrels end inside the eyes
    out = [M.turned(name, mat, [(0, 0), (r * .8, 0), (r, .010), (r, L * share), (r * .9, L * share + .006), (0, L * share + .006)], n).moved(_along(t), a + t * e),
           M.turned(name, "castiron" if mat != "castiron" else mat, [(0, 0), (r * .74, 0), (r * .74, L * (1 - share) - e), (0, L * (1 - share) - e)], n).moved(_along(t), a + t * L * share)]
    for p in (a, b):
        out.append(tube(name + " EYE", mat, [p - y * .030, p + y * .030], r * .86, 12 if M.close() else 7))
        if M.close():
            out.append(tube(name + " RUBBER", "rubber", [p - y * .033, p + y * .033], r * .60, 10))
            out.append(tube(name + " PIN", "zinc", [p - y * .042, p + y * .042], r * .32, 6))
    return out


def _along(t):
    """The turn that lays y along ``t``."""
    t = np.asarray(t, float)
    a = np.array([0, 0, 1.0]) if abs(t[2]) < .9 else np.array([1.0, 0, 0])
    x = np.cross(t, a)
    x /= np.linalg.norm(x)
    return np.stack([x, t, np.cross(x, t)], 1)


def spring(name, at, r, wire, z0, z1, turns, mat="blackpaint"):
    """A coil spring between two seats."""
    x, y = at
    if M.light():
        return []
    if not M.close():
        return [revolve(name, mat, [(0, z0), (r, z0), (r, z1), (0, z1)], 9, "z").moved(t=(x, y, 0))]
    n = int(turns * 12)
    a = np.linspace(0, 2 * math.pi * turns, n + 1)
    rise = np.clip((a / a[-1] - .06) / .88, 0, 1)
    P = np.stack([x + (r - wire) * np.cos(a), y + (r - wire) * np.sin(a), z0 + wire + (z1 - z0 - 2 * wire) * rise], 1)
    return [tube(name, mat, P, wire, 6), revolve(name + " SEAT", "bogiegrey", [(0, z0 - .016), (r * 1.10, z0 - .016), (r * 1.10, z0), (0, z0)], 20, "z").moved(t=(x, y, 0)),
            revolve(name + " SEAT", "bogiegrey", [(0, z1), (r * 1.10, z1), (r * 1.10, z1 + .012), (0, z1 + .012)], 20, "z").moved(t=(x, y, 0))]


@drawn
def bogie(v):
    return _bogie(v)


def _bogie(v):
    s, r, X, top = Look(v, LIMITS["bogie"]), v.wheel_r, v.axles_x[0], v.gear_high
    g = (v.gauge - 1.435) / 2
    y = 1.005 + g                                                # the middle of the side frame
    B = "bogiegrey"
    q = []                                                       # one quarter: front left
    end = X + .56
    hi, lo = top - .10, r + .185
    beam = [(0, .565), (X * .43, .565), (X * .68, lo - .015), (X + .36, lo), (end, lo + .03), (end, hi - .07), (X + .36, hi), (X * .66, hi), (X * .42, hi - .165), (0, hi - .165)]
    if not v.near:
        half = [*beam[1:], *((-a, b) for a, b in beam[1:-1][::-1])]
        s.both(M.slab("BOGIE SIDE", B, np.array(half), SIDE, y - .08, y + .08, 0))
        for x in (X, -X):
            s.box("AXLE BOX", B, (x - .17, x + .17), (y - .05, y + .16), (r - .17, r + .17), 0, 0, both=True)
        s.box("BOGIE MIDDLE", "chassis", (-.28, .28), (-y, y), (.45, hi - .2), 0, 0)
        for k in (1, -1):
            s.boxes.append(((2 * end, .2, hi - .5), (0, k * y, (hi + .5) / 2)))
        return s.ready()
    full = [*beam[1:], *((-a, b) for a, b in beam[1:-1][::-1])]
    outline = rounded(full, [.12, .16, .10, .03, .04, .12, .12, .20, 0, .20, .12, .12, .04, .03, .10, .16, .12], 5)
    for h0, h1, holes in ((y - .085, y + .060, ()), (y + .060, y + .085, (rounded([(-.36, .640), (.36, .640), (.36, .740), (-.36, .740)], .045, 4),))):
        s.both(M.slab("BOGIE SIDE", B, outline, SIDE, h0, h1, .010 if h1 > y + .07 else 0, holes=holes, both=False))
    # welded lips above and below, as boxed beams have them
    for line in (beam[1:4], beam[6:9]):
        P = [(a, y, b) for a, b in line]
        for k in (1, -1):
            for p0, p1 in zip(P[:-1], P[1:]):
                p0, p1 = np.array(p0) * [k, 1, 1], np.array(p1) * [k, 1, 1]
                t = (p1 - p0) / np.linalg.norm(p1 - p0)
                if v.close:
                    s.both(M.slab("BOGIE FLANGE", B, [(0, -.105), (np.linalg.norm(p1 - p0), -.105), (np.linalg.norm(p1 - p0), .105), (0, .105)], TOP, -.007, .007, .002, seg=1).moved(np.stack([t, [0, 1.0, 0], np.cross(t, [0, 1.0, 0])], 1), p0))
    axle_box(q, v, r, X, y, lo, B)
    dampers(q, v, r, X, y, top, hi, B)
    s.both(side_dampers(v, y, top, B))
    brakes(q, v, r, X, y, end, hi, B, g)
    for p in q:
        s.put(p, p.mirrored(), p.moved(np.diag([-1., -1, 1])), p.mirrored().moved(np.diag([-1., -1, 1])))
    # ---- across: the middle beam with the pivot, the two end tubes, two motors
    s.put(M.slab("BOGIE MIDDLE", B, rounded([(-.34, .30), (.34, .30), (.40, .44), (.36, hi - .18), (-.36, hi - .18), (-.40, .44)], .03, 3), SIDE, -y + .08, y - .08, .008))
    s.put(revolve("PIVOT", "greased", [(0, .56), (.20, .56), (.20, hi - .10), (.15, hi - .06), (.11, top - .02), (0, top - .02)], v.pick(28, 14, 6), "z"))
    for k in (1, -1):
        s.put(tube("END TUBE", B, [(k * (end - .07), -y, hi - .13), (k * (end - .07), y, hi - .13)], .058, v.pick(16, 9, 5)))
        m = k * X * .54
        s.put(M.turned("MOTOR", "chassis", [(0, -.50), (.27, -.50), (.31, -.46), (.31, .40), (.27, .44), (0, .44)], v.pick(28, 14, 6)).moved(t=(m, 0, r + .04)))
        s.close(*[M.slab("MOTOR RIB", "chassis", M.arc(m, r + .04, .325, 0, 360, 25)[:-1], SIDE, h, h + .016, 0) for h in np.linspace(-.38, .34, 7)])
        # the gear case that hides the wheel on the axle: its lower half hangs deep between the wheels
        s.put(M.slab("GEAR CASE", "chassis", rounded([(k * .46, .33), (k * .95, .24), (k * (X + .10), .27), (k * (X + .36), .47), (k * (X + .36), .80), (k * X, .97), (k * .60, .93), (k * .46, .70)], .10, v.pick(5, 3, 1)), SIDE, -.52, -.22, .012),
              M.slab("MOTOR CASE", "chassis", rounded([(k * .44, .34), (k * 1.02, .34), (k * 1.10, .44), (k * 1.10, .86), (k * .44, .86)], .05, 3), SIDE, -.18, .58, .012))
    s.put(tube("TRACTION ROD", "castiron", [(-.10, 0, .40), (X + .35, 0, .47)], .045, v.pick(12, 7, 4)), M.slab("TRACTION LUG", "castiron", rounded([(-.24, .33), (.10, .33), (.10, .55), (-.24, .55)], .03, 3), SIDE, -.12, .12, .006))
    return s.ready()


def axle_box(q, v, r, X, y, lo, B):
    """The axle's bearing in its housing at the end of an arm; two coil springs beside it carry the frame; a cover with the speed sensor and its cable."""
    o = y + .075                                                 # its outer face
    body = M.join(M.rod((X, y - .10, r), (X, o, r), .165, .012), M.ext(rounded([(X - .37, r - .085), (X + .37, r - .085), (X + .37, r - .045), (X + .13, r + .05), (X - .13, r + .05), (X - .37, r - .045)], .018, 3), SIDE, y - .095, y + .065, .008), .035)
    body = M.join(body, M.ext(rounded([(X - .10, r - .10), (X - .66, r - .115), (X - .72, r - .055), (X - .66, r + .005), (X - .10, r + .085)], .03, 3), SIDE, y - .04, y + .04, .010), .030)
    q.append(M.cast("AXLE BOX", "castiron", body, .020, tol=2.0))
    for k in (-1, 1):
        q += spring("AXLE SPRING", (X + k * .262, y), .083, .0145, r - .038, lo + .012, 4.3)
    q.append(tube("ARM BUSH", B, [(X - .68, y - .085, r - .055), (X - .68, y + .085, r - .055)], .062, v.pick(14, 8, 5)))
    q.append(M.slab("ARM BRACKET", B, rounded([(X - .78, r - .10), (X - .60, r - .10), (X - .52, lo + .06), (X - .80, lo + .06)], .03, 3), SIDE, y + .060, y + .076, .003))
    q.append(M.turned("AXLE COVER", B, [(0, o + .046), (.055, o + .046), (.066, o + .040), (.070, o + .016), (.118, o + .014), (.124, o + .008), (.150, o + .006), (.158, o - .002), (.158, o - .050), (0, o - .050)], v.pick(28, 14, 6)).moved(t=(X, 0, r)))
    if v.close:
        q += M.around([p.moved(t=(.100, o + .013, 0)) for p in M.bolt((0, 0, 0), (0, 1, 0), .013, washer=False)], 6)[:1] and [p.moved(t=(X, 0, r)) for p in M.around([p.moved(t=(.100, o + .013, 0)) for p in M.bolt((0, 0, 0), (0, 1, 0), .013, washer=False)], 6)]
    # the sensor's cable: off the cover, a bow, up to the frame
    q += M.hose([(X + .03, o + .040, r + .030), (X + .10, o + .070, r - .010), (X + .23, o + .080, r - .12), (X + .40, o + .060, r - .06), (X + .46, y + .10, r + .12), (X + .44, y + .095, lo + .08)], .010)
    if v.close:
        q += M.hose([(X - .26, y + .10, lo + .10), (X - .33, o + .06, r + .06), (X - .47, o + .075, r - .17), (X - .60, o + .045, r - .12), (X - .66, y + .095, r + .10)], .013)


def dampers(q, v, r, X, y, top, hi, B):
    """What is the same at all four corners: a small damper at every axle, the big springs under the body."""
    q += damper("AXLE DAMPER", (X + .415, y + .100, r - .03), (X + .415, y + .100, hi - .02), .031, .55)
    q += spring("BODY SPRING", (.185, y - .02), .125, .021, hi - .160, top + .045, 3.6)


def side_dampers(v, y, top, B):
    """In the middle of each side: one upright damper on a foot of its own, and behind it the long thick one against swinging, that ends in an arm hanging from the body."""
    o = y + .205
    x = .235
    out = damper("LIFT DAMPER", (x, o - .02, .640), (x, o - .02, top + .015), .068, .62)
    foot = rounded([(x - .13, .560), (x + .20, .560), (x + .062, .700), (x - .062, .700)], [.015, .015, .06, .06], 4)
    out += [M.slab("DAMPER FOOT", B, foot, SIDE, o - .072, o - .056, .003), M.slab("DAMPER FOOT", B, foot, SIDE, o + .016, o + .032, .003), M.slab("DAMPER FOOT", B, [(x - .13, y + .06), (x + .20, y + .06), (x + .20, o + .032), (x - .13, o + .032)], TOP, .560, .578, .003, seg=1)]
    a, b = (.060, o + .01, .745), (-.760, o + .01, .850)
    out += damper("YAW DAMPER", a, b, .074, .60)
    out += [M.slab("DAMPER BRACKET", B, rounded([(-.02, .66), (.150, .66), (.150, .81), (-.02, .81)], .02, 3), SIDE, y + .070, y + .182, .006)]
    # the arm: it comes down from the body in a bow, forked round the damper's eye
    arm = rounded([(-1.02, top + .06), (-.60, top + .06), (-.655, 1.00), (-.690, .800), (-.830, .800), (-.850, .93), (-.93, 1.03)], [0, 0, .10, .055, .055, .06, .08], v.pick(5, 3, 1))
    out += [M.slab("DAMPER ARM", "chassis", arm, SIDE, h, h + .020, .004) for h in (o - .056, o + .056)]
    out += [M.slab("DAMPER ARM", "chassis", [(-1.0, top + .02), (-.62, top + .02), (-.62, top + .06), (-1.0, top + .06)], SIDE, o - .056, o + .076, .003), M.slab("DAMPER ARM", "chassis", [(-.86, .95), (-.80, .95), (-.80, top + .05), (-.95, top + .05)], SIDE, o - .040, o + .060, .002, seg=1)]
    return out


def brakes(q, v, r, X, y, end, hi, B, g):
    """At the end of the frame: the block that cleans the wheel with its cylinder, the sand pipe, the guard before the wheel; the brake's caliper inside."""
    w = .755 + g                                                 # the middle of the wheel's tread
    f = X + r + .028
    a = np.radians(np.linspace(-13, 13, v.pick(9, 5, 3)) + 6)
    shoe = [(X + (r + .010) * math.cos(t), r + (r + .010) * math.sin(t)) for t in a] + [(X + (r + .058) * math.cos(t), r + (r + .058) * math.sin(t)) for t in a[::-1]]
    q.append(M.slab("BRAKE BLOCK", "castiron", shoe, SIDE, w - .045, w + .045, .004))
    q.append(M.slab("BRAKE HOLDER", B, rounded([(f + .030, r - .02), (f + .13, r + .02), (f + .13, r + .20), (f + .030, r + .17)], .025, 3), SIDE, w - .065, w + .065, .008))
    q.append(M.turned("BRAKE CYLINDER", B, [(0, w + .06), (.052, w + .06), (.052, w + .16), (.066, w + .17), (.066, w + .27), (.056, w + .285), (0, w + .285)], v.pick(18, 10, 5)).moved(t=(f + .085, 0, r + .09)))
    q.append(M.slab("BRAKE HANGER", B, rounded([(f + .02, r + .10), (f + .12, r + .10), (end + .02, hi - .02), (end - .14, hi - .02)], .02, 3), SIDE, w + .16, w + .18, .003))
    # sand: a thick pipe from the box on the body, a nozzle just over the rail before the wheel
    q += [tube("SAND PIPE", "blackpaint", [(end + .02, y - .04, top_of(v) + .05), (end + .045, y - .06, hi - .03), (end + .040, w + .10, .52), (end - .030, w + .010, .30), (f - .045, w, .175)], .036, v.pick(12, 7, 4), spline=v.pick(5, 3, 0)),
          tube("SAND NOZZLE", "worn", [(f - .010, w, .215), (f - .085, w, .125)], .026, v.pick(12, 7, 4))]
    q.append(M.slab("RAIL GUARD", B, rounded([(end - .02, .13), (end + .02, .13), (end + .05, .55), (end + .01, hi - .10), (end - .07, hi - .10), (end - .02, .55)], .01, 2), SIDE, w - .055, w + .055, .004))
    q.append(M.slab("RAIL GUARD SHOE", "rubber", [(end - .025, .075), (end + .012, .075), (end + .012, .20), (end - .025, .20)], SIDE, w - .070, w + .070, .003))
    # the caliper over the disc, from the frame's side
    q.append(M.slab("BRAKE CALIPER", B, rounded([(X - .50, r + .02), (X - .30, r + .02), (X - .27, r + .20), (X - .52, r + .20)], .03, 3), SIDE, .815 + g, .870 + g, .008))
    # pipes along the frame
    q.append(tube("BRAKE PIPE", "galv", [(0, y + .092, hi - .20), (X * .38, y + .092, hi - .20), (X * .64, y + .092, hi - .035), (X + .34, y + .092, hi - .035), (end - .06, y + .092, hi - .10)], .0085, v.pick(8, 5, 4)))


def top_of(v):
    return v.gear_high


MODULES = (
    Shape("wheelset", "Wheelset", wheelset, version=3, full=True, asks=("wheel_r", "gauge", "driven", "city", "rubber_run")),
    Gear("electric", "Bogie, two axles, large wheels", bogie, version=2, weight=6, kinds=("rail_loco",), axles=lambda v: (1.5, -1.5), wheel=lambda v: .625, half=lambda v: 2.25, high=1.12, load=22.5, speed=230, mass=16.5,
         driven=lambda v: tuple(range(9)), bend=100, asks=("axles_x", "wheel_r", "gauge", "gear_high")),
    Gear("diesel", "Bogie, two axles", bogie, version=2, weight=5, kinds=("rail_loco",), axles=lambda v: (1.2, -1.2), wheel=lambda v: .5, half=lambda v: 1.85, high=1.02, load=22.5, speed=140, mass=12.0,
         driven=lambda v: tuple(range(9)), bend=60, asks=("axles_x", "wheel_r", "gauge", "gear_high")),
)
