"""Normal detail for saved trucks from before the drive choices (1019c).

Keep just the superseded drawings from 0883e. No shelf entries here. Current
wheels, guards, wheel ends and steering are shared. A new choice uses the
current modules and no longer calls these drawings.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from ..kit import SIDE, bar, plate, revolve, rounded, tube
from ..modular import Values
from . import _steel as S
from ._kit import Bench
from ._steel import rbox
from .axle import RAIL, front_beam, guard, pin_y, rods, shape_of, tag_beam, wheel_end
from .rails import BAG, HIGH, MID, WEB, WIDE

SHAFT = (-1.47, -.27)
FRONT = np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]])


def pieces(lay, parts):
    """The earlier engine lived in the rail piece and the shafts in the axles."""
    start = SHAFT[0]
    for i, p in enumerate(parts):
        if p.kind == "cab" and p.module.id == "site":
            m, extra = p.module, {"previous": True}
        elif p.kind == "rails":
            m = replace(p.module, budget=(30000, 2700, 70))
            extra = {"motor": "electric" if "traction" in lay.tags else "diesel"}
        elif p.kind == "axle":
            m = replace(p.module, make=axle, version=1)
            driven = p.v.driven and not p.v.lead
            extra = {"to_axle": round(start - p.at[0], 3) if driven else 0.}
            if driven:
                start = round(p.at[0] - .315, 3)
        else:
            continue
        parts[i] = replace(p, module=m, v=Values(m, {**p.v._got, **extra}))
    return parts


def engine(b):
    """Six cylinders in line with its gearbox, low between the rails: what one sees through the wheel arch and from below."""
    v, c = b.v, b.v.close
    n = 20 if c else 10
    R = lambda hy, hz, z, p=6.0: S.ring(hy, hz, p, n, 0, z)                                            # noqa: E731
    b.add(S.loft("ENGINE BLOCK", "castiron", [(.56, R(.17, .20, -.20)), (.54, R(.19, .23, -.20)), (-.52, R(.19, .23, -.20)), (-.55, R(.20, .24, -.20))]),
          S.loft("SUMP", "castiron", [(.50, R(.13, .06, -.46)), (.48, R(.17, .09, -.46)), (.16, R(.17, .09, -.46)), (.09, R(.17, .06, -.44)), (-.10, R(.17, .06, -.44)), (-.17, R(.17, .14, -.49)), (-.50, R(.17, .14, -.49)), (-.52, R(.13, .10, -.48))]),
          S.loft("ENGINE HEAD", "castiron", [(.53, R(.13, .06, .07)), (-.53, R(.13, .06, .07))]),
          S.loft("VALVE COVER", "black", [(.52, R(.10, .045, .14)), (.50, R(.125, .06, .14)), (-.50, R(.125, .06, .14)), (-.52, R(.10, .045, .14))]))
    # bell housing, gearbox, its output flange
    G = [(-.55, .27, .27, -.21), (-.60, .27, .27, -.21), (-.74, .19, .21, -.23), (-.76, .185, .205, -.23), (-1.24, .175, .195, -.235), (-1.27, .16, .18, -.24), (-1.38, .11, .13, -.26), (-1.40, .10, .11, -.265)]
    b.add(S.loft("GEARBOX", "alu", [(x, S.ring(y, h, 2.6 if x > -.7 else 3.6, n, 0, z)) for x, y, h, z in G]))
    b.add(S.turned("GEARBOX FLANGE", "castiron", [(.055, 0), (.055, .03), (.080, .035), (.080, .05), (0, .05)], (-1.40, 0, SHAFT[1]), (-1.47, 0, SHAFT[1]), n))
    if not c:
        return
    b.add(*[rbox("GEARBOX RIB", "alu", (.010, .37, .40), (x, 0, -.235), .05, 1) for x in (-.86, -.98, -1.10)],
          rbox("GEAR ACTUATOR", "black", (.34, .17, .075), (-1.0, .03, -.02), .02, 1), S.turned("CLUTCH CYLINDER", "black", [(0, 0), (.05, 0), (.055, .01), (.055, .10), (0, .11)], (-.70, -.19, -.16), (-.86, -.19, -.16), 12),
          S.turned("STARTER", "castiron", [(0, 0), (.05, 0), (.055, .01), (.055, .20), (.04, .22), (0, .22)], (-.52, .235, -.32), (-.25, .235, -.32), 12),
          S.loft("INTAKE", "grey", [(.46, S.ring(.022, .035, 3, 12, .262, .05)), (.44, S.ring(.036, .05, 3, 12, .262, .05)), (-.44, S.ring(.036, .05, 3, 12, .262, .05)), (-.46, S.ring(.022, .035, 3, 12, .262, .05))]),
          *[rbox("INTAKE RUNNER", "grey", (.070, .11, .050), (x, .185, .058), .010, 1) for x in np.linspace(.40, -.40, 6)], S.hose("CHARGE AIR PIPE", "grey", [(.40, .262, .06), (.52, .262, .06), (.60, .25, .02), (.64, .20, -.10)], .034, 12, 3),
          *[rbox("VALVE COVER RIB", "black", (.012, .215, .010), (x, 0, .201), .004, 1) for x in np.linspace(.42, -.42, 7)], rbox("VALVE COVER EDGE", "castiron", (1.03, .262, .012), (0, 0, .094), .004, 1),
          S.turned("OIL CAP", "black", [(.034, 0), (.036, .004), (.036, .024), (.028, .030), (0, .030)], (.34, .05, .198), (.34, .05, 9), 14),
          S.bolts("VALVE COVER BOLT", "steel", [(x, s * .126, .100) for s in (1, -1) for x in np.linspace(.46, -.46, 7)], (0, 0, 1), .014, .010),
          *[rbox("ENGINE RIB", "castiron", (.016, .398, .30), (x, 0, -.21), .004, 1) for x in np.linspace(.36, -.36, 5)],
          rbox("CONTROL UNIT", "black", (.26, .030, .16), (-.28, .212, -.13), .008, 1), S.hose("ENGINE LOOM", "black", [(.45, .15, .115), (.10, .150, .125), (-.30, .150, .125), (-.44, .18, .02), (-.34, .235, -.05)], .012),
          S.turned("ALTERNATOR", "alu", [(0, 0), (.05, 0), (.068, .012), (.068, .10), (.05, .115), (0, .115)], (.50, .235, -.03 - .05), (0, .235, -.08), 16),
          tube("EXHAUST MANIFOLD", "castiron", [(.40, -.235, .02), (-.36, -.235, .02)], .035, 10),
          S.turned("TURBO", "castiron", [(0, 0), (.04, 0), (.085, .02), (.092, .05), (.075, .08), (.045, .09), (.045, .12), (.08, .13), (.085, .17), (.04, .19), (0, .19)], (.06, -.30, -.04), (-.13, -.30, -.04), 16),
          S.turned("OIL FILTER", "black", [(0, 0), (.045, 0), (.05, .01), (.05, .17), (.035, .185), (0, .185)], (-.10, .25, -.18), (-.10, .25, -.37), 12),
          S.turned("OIL FILTER", "black", [(0, 0), (.045, 0), (.05, .01), (.05, .17), (.035, .185), (0, .185)], (.02, .25, -.18), (.02, .25, -.37), 12))
    b.add(S.bolts("SUMP BOLT", "steel", [(x, s * .182, -.395) for s in (1, -1) for x in np.linspace(.42, -.46, 8)], (0, 0, -1), .013, .010),
          S.bolts("BELL BOLT", "steel", [(-.60, .255 * math.cos(a), -.21 + .255 * math.sin(a)) for a in np.radians(np.arange(12) * 30 + 15)], (-1, 0, 0), .015, .012))
    for r, y, z in ((.095, 0, -.22), (.06, .17, -.03), (.05, -.16, -.08), (.045, .05, -.02)):               # the belt drive before the block
        b.add(S.turned("PULLEY", "steel", [(0, 0), (r * .4, 0), (r * .4, .02), (r, .02), (r, .045), (r * .4, .045), (0, .05)], (.565, y, z), (.70, y, z), 18))
    b.add(tube("BELT", "rubber", [(.597, .0, -.318), (.597, -.21, -.09), (.597, -.14, -.03), (.597, .05, .026), (.597, .20, .022), (.597, .232, -.04)], .006, 5, closed=True))
    for x in (.42, -.62):                                             # the engine's feet on the rails
        for s in (1, -1):
            o = [(x - .06, -.22), (x + .06, -.22), (x + .08, -.06), (x - .08, -.06)]
            y0, y1 = sorted((s * (WIDE - WEB), s * (WIDE - WEB - .012)))
            b.add(S.bracket("ENGINE FOOT", "castiron", o, y0, y1, bevel=0), rbox("ENGINE FOOT", "castiron", (.09, .22, .035), (x, s * .30, -.205), .01, 1),
                  S.turned("ENGINE MOUNT", "rubber", [(0, 0), (.05, 0), (.055, .02), (.05, .045), (0, .045)], (x, s * .335, -.187), (x, s * .335, -.1), 12))


def motor(b):
    """An electric truck: an axle motor with its gearbox, the inverters above it, and the orange cables."""
    n = 24 if b.v.close else 12
    b.add(S.turned("E-MOTOR", "alu", [(0, 0), (.15, 0), (.19, .02), (.19, .45), (.175, .47), (.14, .50), (.14, .56), (.10, .62), (0, .62)], (-.78, 0, -.24), (-1.42, 0, -.24), n),
          S.turned("GEARBOX FLANGE", "castiron", [(.055, 0), (.055, .03), (.080, .035), (.080, .05), (0, .05)], (-1.40, 0, SHAFT[1]), (-1.47, 0, SHAFT[1]), n),
          rbox("INVERTER", "alu", (.62, .56, .16), (.10, 0, .02), .02, 1), rbox("INVERTER", "alu", (.50, .50, .14), (.10, 0, -.16), .02, 1), rbox("COOLING PUMP", "black", (.22, .20, .16), (-.40, .16, -.14), .03, 1))
    if not b.v.close:
        return
    b.add(*[S.turned("E-MOTOR RIB", "alu", [(.188, 0), (.200, .002), (.200, .008), (.188, .010)], (x, 0, -.24), (x - 1, 0, -.24), n) for x in np.linspace(-.83, -1.18, 8)],
          *[S.hose("HIGH-VOLTAGE CABLE", "orange_plate", [(-.20, y, .03), (-.42, y, .06), (-.72, y * .8, .02), (-.95, y * .6, -.035)], .013, 7) for y in (-.10, 0.0, .10)],
          *[rbox("INVERTER RIB", "alu", (.56, .008, .014), (.10, y, .105), 0, 0) for y in np.linspace(-.24, .24, 9)],
          S.bolts("INVERTER BOLT", "steel", [(x, y, .10) for x in (-.18, .38) for y in (-.255, .255)], (0, 0, 1), .013, .010))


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
