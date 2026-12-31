"""An axle with all that holds it (task 0883e): beam or housing, springs, arms, dampers, brakes. x = 0 its middle, z = 0 the road.

What moves has a name of its own (``node``), so 0847's rig can use it: ``beam`` (goes up and down and leans), ``knuckle.L`` / ``.R`` (steers),
``track_rod``, ``damper_low.L``, ``damper_high.L``, ``springs``. What is bolted to the frame stays "body". ``points(v)`` = the rig's points.

Air: two bellows on each side under the rail, on a beam that hangs from a bracket before it; a V-shaped stay holds the axle across.
Steel: a pack of parabolic leaves; two driven axles share one that turns on a pin between them (``v.partner`` = metres to that pin).
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import Part, bar, plate, revolve, rounded, tube
from ..truck_frame import Shape
from . import _steel as S
from ._steel import rbox
from ._kit import Bench
from .guards import guard, spots
from .rails import BAG, HIGH, MID, WIDE

RAIL = .385                                                           # the middle of a rail: the springs stand under it
PIN = .200                                                            # the king pin stands this far inside the tyre's middle
FRONT = np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]])


def shape_of(v) -> str:
    """front (a dropped beam) · driven · driven_front · tag (a tube, steered or not)."""
    if v.driven:
        return "driven_front" if v.lead else "driven"
    return "front" if v.lead else "tag"


def pin_y(v) -> float:
    return round(v.track - PIN - (.02 if not v.lead else 0), 4)


def points(v) -> dict:
    """What the rig needs to know, on the left: king pin, the damper's ends, the spring's, the track rod's end."""
    z, y, zf = v.axle_z, pin_y(v), v.frame_z
    back = -1 if v.lead else 1
    # With dual tyres hang the shock on the inside of the channel,
    # clear of its lower flange even at full suspension travel.
    low, high = (.285, .285) if v.twin else (DAMP[1], WIDE + .055)
    out = {"spring_low": [back * DAMP[0], low, z + DAMP[2]], "spring_top": [back * DAMP[0] * 1.5, high, zf - .07]}
    if v.steered:
        out.update(kingpin=[0.0, y, z - .10], kingpin_top=[0.0, y - .012, z + .10], tie_out=[-.20, y - .03, z - .09])
    return out


DAMP = (.20, .490, -.02)                                              # the damper's lower eye: x, y, above the axle


# --------------------------------------------------------------------------------------------- beams and housings (node "beam")
def front_beam(b, v, z, y):
    """The forged beam of a steered axle: an I across, dropped between the wheels, with an eye for the king pin at each end."""
    c, drop = b.v.close, .155
    k = np.array([0.0, .30, .42, .50, .58, .66, .74, y - .05]) if c else np.array([0.0, .42, .60, y - .05])
    k = k[k <= y - .05 + 1e-9]
    t = np.clip((k - .46) / (y - .10 - .46), 0, 1)
    zz = z - drop + (drop - .015) * t * t * (3 - 2 * t)
    P = np.r_[np.c_[0 * k[::-1], -k[::-1], zz[::-1]], np.c_[0 * k[1:], k[1:], zz[1:]]]
    I = [(-.048, -.060), (.048, -.060), (.050, -.050), (.046, -.040), (.014, -.030), (.014, .030), (.046, .040), (.050, .050), (.048, .060), (-.048, .060), (-.050, .050), (-.046, .040), (-.014, .030), (-.014, -.030), (-.046, -.040), (-.050, -.050)]
    b.add(bar("FRONT AXLE", "castiron", P, I if c else [(-.048, -.06), (.048, -.06), (.048, .06), (-.048, .06)], [1.0, 0, 0], "beam", angle=30))
    for s in (1, -1):
        b.add(S.turned("KING PIN EYE", "castiron", [(0, 0), (.050, 0), (.056, .006), (.056, .114), (.050, .12), (0, .12)], (0, s * y, z - .062), (0, s * y, z + .06), 18 if c else 8, node="beam"))
        if b.near:                                                    # the seat the spring stands on
            b.add(rbox("SPRING SEAT", "castiron", (.16, .125, .035), (0, s * RAIL, z - drop + .070), .008, 1, "beam"))


def housing(b, v, z, y, off=0.0):
    """A driven axle's housing: a cast body round the crown wheel, arms that get slimmer, the nose the propeller shaft goes into, the cover behind."""
    c = b.v.close
    n = 24 if c else 8
    end = y if v.steered else (.60 if v.twin else v.track - .22)
    st = [(-end, .070, .070, 2.4), (-end + .06, .072, .075, 2.8), (-.46, .078, .085, 3.4), (-.30, .086, .105, 3.4), (-.20, .115, .165, 2.8), (-.12, .140, .215, 2.4), (-.05, .150, .235, 2.2), (.05, .150, .235, 2.2)]
    st = [*st, *[(-q[0], *q[1:]) for q in st[:-2][::-1]]]
    b.add(S.loft("AXLE HOUSING", "castiron", [(max(-end, min(end, w + off if abs(w) < .4 else w)), S.ring(hx, hz, p, n, 0, z)) for w, hx, hz, p in st], "y", 40, "beam"))
    f = -1 if v.lead else 1                                           # a front axle's nose looks back
    at = lambda q: (f * q, off, z + .015)                                                              # noqa: E731
    b.add(S.turned("DIFFERENTIAL", "castiron", [(.205, 0), (.205, .030), (.170, .042), (.150, .075), (.105, .13), (.080, .165), (.080, .19), (.060, .195), (0, .195)], at(.115), at(1), n, 32, "beam"),
          S.turned("AXLE COVER", "castiron", [(.190, 0), (.190, .018), (.165, .030), (.12, .058), (.05, .070), (0, .072)], (-f * .125, off, z), (-f, off, z), n, 32, "beam"))
    if c:
        b.add(S.bolts("DIFFERENTIAL BOLT", "steel", [(f * .144, off + .188 * math.cos(a), z + .015 + .188 * math.sin(a)) for a in np.radians(np.arange(16) * 22.5)], (f, 0, 0), .018, .013, "beam"),
              S.bolts("AXLE COVER BOLT", "steel", [(-f * .142, off + .177 * math.cos(a), z + .177 * math.sin(a)) for a in np.radians(np.arange(12) * 30)], (-f, 0, 0), .015, .011, "beam"),
              S.turned("OIL PLUG", "steel", [(.020, 0), (.020, .012), (0, .012)], (-f * .183, off, z - .05), (-f, off, z - .05), 6, node="beam"),
              *[rbox("HOUSING RIB", "castiron", (.012, .20, .06), (0, s * .36, z + .085), .004, 1, "beam") for s in (1, -1)])
    if v.lead:                                                        # the joints of a driven steered axle: a ball at each end
        for s in (1, -1):
            b.add(revolve("STEERING BALL", "steel", [(.075, -.05), (.115, -.035), (.128, 0), (.128, .03), (.10, .06), (0, .06)], n, "y", 40, "beam").moved(np.diag([1., s, 1.]), (0, s * (y - .02), z)))


def tag_beam(b, v, z, y):
    """The beam of an axle that only carries: a square tube, bent down under the shaft when it stands before the driven one."""
    end = y if v.steered else v.track - .22
    low = z - (.13 if v.pusher else 0)
    n = 16 if b.v.close else 8
    st = [(end, z), (end - .06, z), (.56, z), (.40, low), (0.0, low)] if v.pusher else [(end, z), (0.0, z)]
    st = [(-w, q) for w, q in st] + [(w, q) for w, q in st[:-1][::-1]]
    b.add(S.loft("REAR AXLE BEAM", "castiron", [(w, S.ring(.066, .066, 5.0 if abs(w) < end - .05 else 2.6, n, 0, q)) for w, q in st], "y", 35, "beam"))
    if v.steered:
        for s in (1, -1):
            b.add(S.turned("KING PIN EYE", "castiron", [(0, 0), (.050, 0), (.056, .006), (.056, .114), (.050, .12), (0, .12)], (0, s * y, z - .06), (0, s * y, z + .06), 16 if b.v.close else 8, node="beam"))


# --------------------------------------------------------------------------------------------- the wheel's end
def wheel_end(b, v, z, y, s, node):
    """Hub carrier, brake caliper and brake cylinder of one side (``node``: the knuckle of a steered axle, else the beam)."""
    c = b.v.close
    deep = v.rim_r * .83
    disc = v.track - (.16 if v.twin else .155)                        # (``wheel.py`` draws the disc there: it turns with the wheel)
    n = 16 if c else 8
    P = lambda name, mat, prof, a, e, k=n: S.turned(name, mat, prof, a, e, k, node=node)               # noqa: E731
    b.add(P("HUB CARRIER", "castiron", [(0, 0), (.085, 0), (.095, .02), (.080, .07), (.080, disc - y + .05 if v.steered else .10)], (0, s * (y - .01 if v.steered else disc - .10), z), (0, s * 5, z)))
    if v.steered:
        yoke = [(-.045, z - .115), (.045, z - .115), (.075, z - .05), (.075, z + .05), (.045, z + .115), (-.045, z + .115), (-.075, z + .05), (-.075, z - .05)]
        b.add(plate("KNUCKLE", "castiron", yoke, np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), *sorted((s * (y + .058), s * (y + .098))), .004 if c else 0, node))
        for q in (-1, 1):
            b.add(P("KNUCKLE EYE", "castiron", [(0, 0), (.046, 0), (.052, .006), (.052, .036), (.046, .042), (0, .042)], (0, s * y, z + q * .064), (0, s * y, z + q * 5)),
                  rbox("KNUCKLE ARM", "castiron", (.085, .075, .036), (0, s * (y + .045), z + q * .085), .008, 1, node))
            if c:
                b.add(P("KING PIN COVER", "steel", [(0, 0), (.036, 0), (.036, .006), (.012, .009), (0, .009)], (0, s * y, z + q * .106), (0, s * y, z + q * 5), 12))
        b.add(tube("STEERING ARM", "castiron", [(-.03, s * (y + .05), z - .085), (-.11, s * (y + .015), z - .092), (-.20, s * (y - .03), z - .09)], [.026, .022, .024], 10 if c else 6, node))
    # the caliper grips the disc from behind and above; its cylinder points inwards
    a = math.radians(150)
    R = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    m = np.array([0, s * disc, z])
    if b.near:
        b.add(rbox("BRAKE CALIPER", "castiron", (.075, .155, .24), (0, 0, 0), .018, 1, node).moved(R, m + R @ np.array([deep - .042, -s * .015, 0])),
              rbox("BRAKE CALIPER", "castiron", (.13, .06, .20), (0, 0, 0), .016, 1, node).moved(R, m + R @ np.array([deep - .085, -s * .070, 0])))
    lever = m + R @ np.array([deep - .105, -s * .095, .0])
    if b.near:
        b.add(*S.brake_cylinder(lever, (0, -s, 0), not v.lead, node, c, 16 if c else 8, .92))
    if c:
        b.add(*[rbox("BRAKE CALIPER RIB", "castiron", (.080, .10, .012), (0, 0, 0), 0, 0, node).moved(R, m + R @ np.array([deep - .040, -s * .01, q])) for q in (-.07, 0.0, .07)],
              S.bolts("BRAKE CALIPER BOLT", "steel", [m + R @ np.array([deep - .12, -s * .105, q]) for q in (-.075, .075)], (0, -s, 0), .024, .015, node),
              S.hose("BRAKE HOSE", "black", [lever + [0, -s * .06, .08], lever + [-.05, -s * .16, .16], [-.16, s * .30, v.frame_z - .27], [-.22, s * .36, v.frame_z - .20]], .0075, node="body"),
              S.hose("SENSOR CABLE", "black", [(.093, s * (y + .01 if v.steered else disc - .08), z + .015), m + [.135, -s * .16, .06], [.135, s * .42, v.frame_z - .24]], .0045, 5, node="body"))


# --------------------------------------------------------------------------------------------- springs
def air(b, v, z, front):
    """Two bellows a side on a beam from a bracket before the axle, a damper, a stabiliser, the V-stay above a driven axle."""
    c, zf = b.v.close, v.frame_z
    under = zf - HIGH
    y = RAIL + .02
    rear_y = .47 if v.lead else RAIL + .02
    low = z - .115 if not v.pusher else z - .05
    if v.lead:                                                        # a front axle: one large bellow above the beam, a long arm to the front
        low = z - .03
        for s in (1, -1):
            b.add(*S.bellows(low + .02, under + .01, (0, s * RAIL), .125, 22 if c else 10, c, "beam"))
            b.add(*S.rod("SUSPENSION ARM", "castiron", (.66, s * RAIL, under - .06), (.03, s * RAIL, z - .13), .028, "beam", 12 if c else 6, .042, close=c))
            hanger(b, .66, s, under, .10, .13)
        steady(b, z, -1, .47, c, under)
    else:
        seat = z + .015 if front else z - .03
        for s in (1, -1):
            zs = [(BAG + .10, seat - .035), (BAG - .10, seat - .035), (.17, low), (-.17, low), (-BAG + .10, seat - .035), (-BAG - .10, seat - .035)]
            o = [(x, q) for x, q in zs] + [(x, q - (.050 if abs(x) > .3 else .075)) for x, q in zs[::-1]]
            b.add(S.bracket("SPRING BEAM", "castiron", rounded(o, .025, 2 if c else 1), *sorted((s * (y - .040), s * (y + .040))), node="beam", bevel=.004 if c else 0))
            for d in (BAG, -BAG):
                if b.near:
                    b.add(revolve("AIR SPRING SEAT", "castiron", [(0, .006), (.085, .006), (.095, 0), (.095, -.030), (0, -.034)] if c else [(.09, .006), (.09, -.034)], 16 if c else 8, "z", 32, "beam").moved(t=(d, s * y, seat)))
                b.add(*S.bellows(seat + .006, under - .012, (d, s * y), .135, 22 if c else 10 if b.near else 6, c, "beam"))
                if c:                                                 # the plate under the rail the bellow is bolted to
                    b.add(rbox("AIR SPRING BRACKET", "chassis", (.20, .19, .012), (d, s * (y - .01), under - .006), .003, 1), S.bracket("AIR SPRING BRACKET", "chassis", [(d - .09, under), (d + .09, under), (d + .06, under + .12), (d - .06, under + .12)], *sorted((s * WIDE, s * (WIDE + .010)))),
                          S.bolts("FRAME BOLT", "chassis", S.pattern(d, under + .065, .075, .06, s * (WIDE + .010)), (0, s, 0), .022, .014),
                          S.turned("AIR FITTING", "steel", [(0, 0), (.012, 0), (.012, .02), (0, .02)], (d + .07, s * (y - .05), under - .004), (d + .07, s * (y - .05), under + 1), 8))
            if b.near:
                b.add(*S.u_bolts(0, s * y, low - .085, z + .11 if v.driven else z + .085, .105, .17, .011, "beam", c))
            b.add(*S.rod("RADIUS ROD", "castiron", (MID, s * y, under - .10), (BAG - .17, s * y, low - .015), .030, "beam", 12 if c else 6, .044, close=c))
            hanger(b, MID, s, under, .10, .15, rear_y)
        if v.driven:
            stay(b, z, zf, c)
        else:
            b.add(*S.rod("PANHARD ROD", "castiron", (-.12, -.40, z + .03), (-.12, .34, under + .02), .022, "beam", 10 if c else 6, .036, "x", c))
        steady(b, z, -1, RAIL + .10, c, under, BAG + .20)
    dampers(b, v, z, c)


def hanger(b, x, s, under, drop, wide, y=None):
    """A cast bracket on the rail's outside that reaches down to the eye of an arm or a spring."""
    c = b.v.close
    w = wide / 2
    o = rounded([(x - w, under + .16), (x + w, under + .16), (x + w, under + .02), (x + .045, under - drop - .045), (x - .045, under - drop - .045), (x - w, under + .02)], [.02, .02, .04, .045, .045, .04], 3 if c else 1)
    b.add(S.bracket("SPRING HANGER", "castiron", o, *sorted((s * WIDE, s * (WIDE + .020))), bevel=.003 if c else 0))
    if not b.near:
        return
    b.add(S.bracket("SPRING HANGER", "castiron", rounded([(x - .06, under - .002), (x + .06, under - .002), (x + .045, under - drop - .045), (x - .045, under - drop - .045)], .03, 2), *sorted((s * (WIDE - .100), s * (WIDE - .085))), bevel=0),
          rbox("SPRING HANGER", "castiron", (wide * .9, .115, .016), (x, s * (WIDE - .05), under - .008), .003, 1))
    if c:
        b.add(tube("SPRING HANGER PIN", "steel", [(x, s * (WIDE - .115), under - drop), (x, s * (WIDE + .034), under - drop)], .017, 10),
              S.bolts("SPRING HANGER NUT", "steel", [(x, s * (WIDE + .020), under - drop)], (0, s, 0), .036, .022),
              S.bolts("FRAME BOLT", "chassis", [(x + dx, s * (WIDE + .020), under + z) for dx in (-w + .028, w - .028) for z in (.13, .055)] + [(x, s * (WIDE + .020), under + .095)], (0, s, 0), .024, .015))


def steady(b, z, way, y, c, under, back=.36):
    """The stabiliser: a bent round bar behind the axle, its ends linked to the frame."""
    if not b.near:
        return
    x = way * back
    b.add(tube("STABILISER", "chassis", [(way * .06, -y - .05, z - .02), (x + .06 * -way, -y - .05, z - .06), (x, -y + .02, z - .07), (x, y - .02, z - .07), (x + .06 * -way, y + .05, z - .06), (way * .06, y + .05, z - .02)], .021, 10 if c else 5, "beam"))
    for s in (1, -1):                                                 # a link a side, up to an eye under the rail
        lo, up = (x, s * .37, z - .07), (x, s * .37, under - .045)
        if c:
            b.add(*S.rod("STABILISER LINK", "chassis", lo, up, .013, "beam", 10, .030, "x"), S.bracket("STABILISER EYE", "chassis", rounded([(x - .040, under), (x + .040, under), (x + .025, under - .065), (x - .025, under - .065)], .012, 2), *sorted((s * .325, s * .332))),
                  rbox("STABILISER EYE", "chassis", (.09, .075, .008), (x, s * .365, under - .004), .002, 1), tube("STABILISER PIN", "steel", [(x, s * .322, under - .045), (x, s * .405, under - .045)], .010, 8))
        else:
            b.add(tube("STABILISER LINK", "chassis", [lo, (up[0], up[1], under)], .016, 4, "beam"))


def ears(b, x, y, z0, z1, c, w=.050):
    """A fork on an axle for a rod's eye at (x, y, z1); it stands on the axle at z0."""
    d = .035 if z1 > z0 else -.035
    o = [(x - w - .02, z0), (x + w + .02, z0), (x + w * .8, z1 + d), (x - w * .8, z1 + d)]
    for q in (-.049, .049) if c else (0,):
        b.add(S.bracket("ROD BRACKET", "castiron", rounded(o, .02, 2) if c else o, y + q - .006, y + q + .006, node="beam"))
    if c:
        b.add(S.bolts("ROD BRACKET NUT", "steel", [(x, y + .055, z1)], (0, 1, 0), .034, .020, "beam"))


def stay(b, z, zf, c):
    """The V-shaped stay: from the top of the axle to both rails; it holds the axle across and against turning over."""
    top = (0.0, 0.0, z + .275)
    b.add(rbox("V-STAY SEAT", "castiron", (.15, .15, .06), (0, 0, z + .235), .02, 1, "beam"))
    for s in (1, -1):
        b.add(*S.rod("V-STAY", "castiron", (.72, s * .33, zf - .155), (.03, s * .035, top[2]), .027, "beam", 12 if c else 6, .042, "z", c))
    b.add(S.turned("V-STAY EYE", "castiron", [(0, 0), (.058, 0), (.062, .006), (.062, .064), (.058, .07), (0, .07)], (0, 0, top[2] - .035), (0, 0, 9), 18 if c else 8, node="beam"))
    if c:
        b.add(S.bolts("V-STAY BOLT", "steel", [(0, 0, top[2] + .035)], (0, 0, 1), .046, .026, "beam"))


def dampers(b, v, z, c):
    if not b.near:
        return
    p = points(v)
    for s, side in ((1, ".L"), (-1, ".R")):
        a, e = [np.array(p[k]) * [1, s, 1] for k in ("spring_low", "spring_top")]
        b.add(*S.damper(a, e, .034, ("damper_low" + side, "damper_high" + side), 14 if c else 7, c))
        outward = -s if v.twin else s
        if v.twin:
            b.add(rbox("DAMPER BRACKET", "castiron", (.17, .05, .05), (a[0] * .64, a[1], a[2] - .02), .006, 1, "beam"))
        else:
            b.add(rbox("DAMPER BRACKET", "castiron", (.07, .10, .05), (a[0], a[1] - s * .06, a[2] - .005), .012, 1 if c else 0, "beam"))
        if c:
            b.add(S.bracket("DAMPER BRACKET", "castiron", rounded([(e[0] - .06, e[2] - .06), (e[0] + .06, e[2] - .06), (e[0] + .05, e[2] + .05), (e[0] - .05, e[2] + .05)], .02, 2), *sorted((s * WIDE, s * (WIDE + .016)))),
                  tube("DAMPER PIN", "steel", [(e[0], s * WIDE, e[2]), (e[0], e[1] + outward * .045, e[2])], .013, 8),
                  S.bolts("DAMPER NUT", "steel", [(e[0], e[1] + outward * .030, e[2])], (0, outward, 0), .026, .016), S.bolts("DAMPER NUT", "steel", [(a[0], a[1] + s * .030, a[2])], (0, s, 0), .026, .016, "beam"),
                  S.bolts("FRAME BOLT", "chassis", S.pattern(e[0], e[2] - .005, .075, .065, s * (WIDE + .016)), (0, s, 0), .018, .012))


def steel(b, v, z):
    """Leaf springs under the rail: a fixed eye before the axle, a shackle behind it."""
    c, zf = b.v.close, v.frame_z
    under = zf - HIGH
    y = RAIL
    half = .80 if v.lead else .74
    seat = z - .155 + .087 if v.lead and not v.driven else z + .115
    leaves = 2 if v.lead else 4
    eye_z = under - (.075 if v.lead else .06)
    eye_z = max(eye_z, seat + .06)
    for s in (1, -1):
        for k in range(leaves if b.near else 1):
            top = seat + .020 + (leaves - 1 - k) * .040
            h = half - k * (.02 if v.lead else .10)
            up = eye_z - (0 if k == 0 else .045 * k * (1.0 if v.lead else .8))
            b.add(*S.leaf(h, -h, y * 0 + up, up, top - up, s * y, .085, (.028, .013), (k == 0 and c, k == 0 and c), "springs", 11 if c else 5))
            if c and k:
                b.add(rbox("LEAF SPACER", "chassis", (.13, .080, .010), (0, s * y, top + .020), 0, 0, "springs"))
        if not b.near:
            continue
        b.add(rbox("SPRING CLAMP", "castiron", (.17, .115, .028), (0, s * y, seat + .020 + leaves * .040 - .010), .008, 1, "beam"))
        b.add(*S.u_bolts(0, s * y, seat - (.15 if v.lead and not v.driven else .26), seat + leaves * .040 + .045, .108, .11, .012, "beam", c))
        hanger(b, half, s, under, under - eye_z, .14)
        hanger(b, -half - .03, s, under, under - eye_z - .085 if under - eye_z > .13 else .0, .14)
        b.add(*[rbox("SPRING SHACKLE", "castiron", (.055, .014, .13), (-half - .012, s * y + q, eye_z + .035), .012, 1) for q in (-.056, .056)])
        if v.driven:
            b.add(rbox("SPRING SEAT", "castiron", (.18, .115, .05), (0, s * y, seat - .018), .01, 1, "beam"))
        b.add(rbox("BUMP STOP", "rubber", (.09, .08, .05), (0, s * y, under - .028), .02, 1))
    steady(b, z, -1, RAIL + .09, c, under, .42)
    dampers(b, v, z, c)


def bogie(b, v, z):
    """Two driven axles on one pack of leaves that turns on a pin between them: this axle's half of it (``v.partner`` = where the pin is)."""
    c, zf, P = b.v.close, v.frame_z, v.partner
    w, under, y = (1 if P < 0 else -1), zf - HIGH, .470               # w: from the pin towards this axle
    pin = z - .02
    pack = 5 if b.near else 1
    for s in (1, -1):
        for k in range(pack):
            L, top = abs(P) + .10 - k * .13, pin + .110 + k * .032
            t = np.linspace(0, 1, 9 if c else 4)
            x, q = P + w * L * t, top - (.095 + .0 * k) * t ** 2 * (L / (abs(P) + .1)) ** 2
            th = .026 - .010 * t
            b.add(plate("LEAF SPRING", "chassis", np.r_[np.c_[x, q + th / 2], np.c_[x, q - th / 2][::-1]], np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), *sorted((s * (y - .045), s * (y + .045))), .002 if c else 0, "springs"))
        if not b.near:
            continue
        b.add(rbox("SPRING SLIDE", "castiron", (.19, .13, .055), (0, s * y, pin + .110 - .095 - .045), .012, 1, "beam"), *[rbox("SPRING SLIDE", "castiron", (.19, .014, .13), (0, s * y + q, pin + .035), .006, 1, "beam") for q in (-.062, .062)])
        for h, dz in ((.10, -.20), (.10, .27)) if c else ((.10, -.20),):   # the rods to the bracket in the middle: two below, one above
            yy = s * y if dz < 0 else s * .16
            b.add(*S.rod("TORQUE ROD", "castiron", (P + w * h, yy, z + dz * .9), (w * .02, yy, z + dz), .030, "beam", 12 if c else 6, .044, close=c))
            ears(b, w * .02, yy, z + (-.05 if dz < 0 else .14), z + dz, c)
        if P < 0:                                                     # the first of the two brings the bracket and its pin
            if s > 0 and c:                                           # … and the member under the frame that the upper rods push against
                b.add(rbox("BOGIE MEMBER", "castiron", (.13, .62, .10), (P, 0, z + .235), .012, 1), *[rbox("BOGIE MEMBER", "castiron", (.24, .11, .070), (P, q * .355, under - .035), .010, 1) for q in (1, -1)])
            o = rounded([(P - .22, zf - .03), (P + .22, zf - .03), (P + .22, under), (P + .13, pin - .24), (P - .13, pin - .24), (P - .22, under)], [.02, .02, .06, .05, .05, .06], 3 if c else 1)
            b.add(S.bracket("BOGIE BRACKET", "castiron", o, *sorted((s * WIDE, s * (WIDE + .024))), holes=[(P - .10, under - .03, .035), (P + .10, under - .03, .035)] if c else (), bevel=.004 if c else 0),
                  S.turned("BOGIE PIN", "castiron", [(0, 0), (.085, 0), (.085, .012), (.10, .016), (.10, .115), (.075, .125), (.070, .135), (0, .135)], (P, s * (WIDE + .010), pin), (P, s * 9, pin), 24 if c else 10),
                  rbox("SPRING CLAMP", "castiron", (.20, .115, .030), (P, s * y, pin + .110 + pack * .032), .008, 1, "springs"), *S.u_bolts(P, s * y, pin - .03, pin + .110 + pack * .032 + .035, .108, .13, .012, "springs", c))
            if c:
                b.add(S.bolts("BOGIE PIN BOLT", "steel", [(P + .055 * math.cos(a), s * (WIDE + .145), pin + .055 * math.sin(a)) for a in np.radians(np.arange(5) * 72 + 18)], (0, s, 0), .017, .012),
                      S.bolts("FRAME BOLT", "chassis", [(P + dx, s * (WIDE + .024), zf + dz) for dx in (-.18, -.09, 0, .09, .18) for dz in (-.07, -.21)], (0, s, 0), .026, .016))


# --------------------------------------------------------------------------------------------- the whole axle
def rods(b, v, z, y, c):
    """The rod between the two wheels, and on the first axle the steering gear with its arm and rod."""
    n, zz = 12 if c else 6, z - .09
    e = y - .03
    b.add(S.turned("TRACK ROD", "chassis", [(0, .03), (.017, .03), (.020, .09), (.020, 2 * e - .09), (.017, 2 * e - .03), (0, 2 * e - .03)], (-.20, -e, zz - .045), (-.20, e, zz - .045), n, node="track_rod"))
    for s in (1, -1):
        b.add(S.turned("TRACK ROD END", "castiron", [(0, 0), (.024, 0), (.032, .01), (.032, .040), (.022, .048), (.014, .052), (.014, .07), (0, .07)], (-.20, s * e, zz - .066), (-.20, s * e, 9), n, node="track_rod"))
        if c:
            b.add(S.turned("TRACK ROD CLAMP", "steel", [(.020, 0), (.029, 0), (.029, .035), (.020, .035)], (-.20, s * (e - .12), zz - .045), (-.20, 0, zz - .045), 12, node="track_rod"))
    if v.lead and v.first and b.near:                                 # on the left before the axle: gear, drop arm, drag link
        zf = v.frame_z
        b.add(rbox("STEERING GEAR", "castiron", (.30, .15, .17), (.52, WIDE + .085, zf - .16), .035, 2 if c else 1), S.turned("STEERING GEAR", "castiron", [(0, 0), (.055, 0), (.062, .01), (.062, .10), (.045, .12), (0, .12)], (.52, WIDE + .085, zf - .10), (.60, WIDE + .085, zf + .3), n),
              S.turned("STEERING GEAR", "castiron", [(0, 0), (.048, 0), (.048, .05), (0, .05)], (.50, WIDE + .15, zf - .17), (.50, 9, zf - .17), n),
              S.bracket("DROP ARM", "castiron", rounded([(.46, zf - .13), (.54, zf - .13), (.535, zf - .40), (.475, zf - .40)], .03, 2), WIDE + .20, WIDE + .225),
              S.turned("DRAG LINK", "chassis", [(0, .02), (.024, .02), (.024, .05), (.019, .07), (.019, .52), (.024, .54), (.024, .57), (0, .57)], (.505, WIDE + .25, zf - .385), (-.06, y + .02, z - .02 + .13), n, node="track_rod"))
        if c:
            b.add(S.bolts("STEERING GEAR BOLT", "steel", [(.52 + dx, WIDE + .008, zf - .16 + dz) for dx in (-.17, .17) for dz in (-.05, .05)], (0, 1, 0), .026, .016), S.bolts("DROP ARM NUT", "steel", [(.50, WIDE + .225, zf - .17)], (0, 1, 0), .05, .028),
                  S.hose("STEERING HOSE", "black", [(.60, WIDE + .06, zf - .10), (.42, WIDE + .03, zf - .02), (.20, .37, zf - .06), (0.0, .30, zf - .10)], .010), S.hose("STEERING HOSE", "black", [(.60, WIDE + .10, zf - .10), (.40, WIDE + .06, zf + .0), (.18, .39, zf - .10), (-.05, .30, zf - .14)], .010))


def lift(b, v, z, c):
    """What lifts the axle: a short bellow a side on the bracket before it, that pushes the arm down in front of its pin."""
    under = v.frame_z - HIGH
    for s in (1, -1):
        y = s * (RAIL + .02)
        b.add(rbox("LIFT ARM", "castiron", (.24, .075, .035), (MID - .13, y, under - .20), .01, 1, "beam"), *S.bellows(under - .185, under - .012, (MID - .16, y), .085, 18 if c else 8, c, "beam"))


def axle(v):
    b = Bench(v)
    z, zf, y, kind = v.axle_z, v.frame_z, pin_y(v), shape_of(v)
    c = v.close
    if not v.near:
        b.add(rbox("AXLE", "castiron", (.13, 2 * y, .13), (0, 0, z - (.12 if kind == "front" else 0)), 0, 0))
        if v.driven:
            b.add(rbox("AXLE", "castiron", (.36, .36, .36), (0, 0, z), 0, 0))
        if not (v.lead and v.first):
            guard(b, v)
        return b.done()
    if kind == "front":
        front_beam(b, v, z, y)
    elif v.driven:
        housing(b, v, z, y, -.20 if v.lead else 0.0)
    else:
        tag_beam(b, v, z, y)
    for s in (1, -1):
        wheel_end(b, v, z, y, s, ("knuckle.L" if s > 0 else "knuckle.R") if v.steered else "beam")
    if v.steered:
        rods(b, v, z, y, c)
    if v.springs == "steel" and v.partner:
        bogie(b, v, z)
    elif v.springs == "steel" and (v.lead or v.driven):
        steel(b, v, z)
    else:
        air(b, v, z, v.lead)
        if v.lifts:
            lift(b, v, z, c)
    if v.driven and not v.lead and v.to_axle:
        propshaft(b, v, z, c)
    if v.driven and v.lead:
        b.add(*S.shaft((-1.25, -.20, zf - .42), (-.32, -.20, z + .015), .042, 14 if c else 8, c))
    if not (v.lead and v.first):
        guard(b, v)
    return b.done()


def propshaft(b, v, z, c):
    """From the gearbox, or from the axle before this one; a long way gets a bearing in the middle."""
    e = np.array([.315, 0.0, z + .015])
    a = np.array([v.to_axle, 0.0, v.frame_z - .27 if v.to_axle > 1.2 else z + .015])
    n = 18 if c else 8
    if a[0] - e[0] < 2.6:
        b.add(*S.shaft(a, e, .058, n, c))
        return
    k = max(1, math.ceil((a[0] - e[0]) / 1.9) - 1)
    p, zf = [a], v.frame_z
    for q in range(1, k + 1):
        x = a[0] + (e[0] + 1.35 - a[0]) * q / k
        p.append(np.array([x, 0.0, zf - .29]))
    for q, m in enumerate(p[1:]):
        b.add(*S.shaft(p[q], m, .058, n, c))
        if b.near:                                                    # the bearing hangs from a beam between the rails
            b.add(S.turned("SHAFT BEARING", "rubber", [(.055, 0), (.095, 0), (.095, .045), (.055, .045)], m + [.16, 0, 0], m, n), rbox("SHAFT BEARING", "chassis", (.06, .82, .045), (m[0] + .137, 0, zf - .165), .006, 1),
                  *[rbox("SHAFT BEARING", "chassis", (.055, .016, .13), (m[0] + .137, s * .098, zf - .235), .004, 1) for s in (1, -1)], rbox("SHAFT BEARING", "chassis", (.055, .21, .014), (m[0] + .137, 0, zf - .39), .004, 1))
    b.add(*S.shaft(p[-1], e, .058, n, c))


MODULE = Shape("axle", "Axle", axle, asks=("axle_z", "tyre_r", "tyre_w", "rim_r", "frame_z", "springs", "driven", "steered", "twin", "track", "to_axle", "lead", "first", "partner", "lifts", "pusher", "guards"), spots=spots)
_ = Part
