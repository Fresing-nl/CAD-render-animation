"""What drives an axle (task 0896b): its housing with the differential, the gears in the hubs, the shaft on to the next axle, locks, motors.

``final`` = where the last reduction sits: "single" (one large crown wheel, a large housing), "hub" (a small crown wheel and planet gears in the
hubs: half as much housing over the road), "electric" (motors at the housing), "" (not driven). Every pinion flange stands at x = ±0.315 m,
0.015 m above the axle's middle, a front axle's at y = ``FRONT_OFF``: what drives them (``shafts``) needs nothing else.
Real ones: ``tasks/0896/REF-axles.md``.
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import revolve
from ..modular import Fact
from . import _steel as S
from ._steel import rbox

FRONT_OFF = -.20                                                      # a driven front axle's differential stands beside the oil pan
NOSE = .315                                                           # the pinion's flange before the axle's middle
LOW = {"single": .235, "hub": .165, "electric": .200, "": .080}       # the housing's lowest point under the axle's middle
MASS = {"single": 0.0, "hub": .070, "electric": .35, "": 0.0}         # tonnes more than a single reduction (Volvo RSH1370F 735 kg, RSS1344C 665 kg; electric: an estimate, its motors' weight)
LOCK_MASS = .012
MOTOR_MASS = .35                                                      # hydraulic motors in the front hubs with pump and pipes: an estimate (Mercedes: 350 – 500 kg less than a driven front axle)

FACTS = {
    "final": Fact("axle: its last reduction: single, hub, electric, \"\" = not driven", lambda lay: lay.one("final_drive"), "single"),
    "through": Fact("axle: a shaft goes on through it to the next driven one", lambda lay: False, False),
    "lock": Fact("axle: its differential has a lock", lambda lay: lay.one("locks") != "none", True),
    "fed": Fact("axle: a driven front one: (metres from its middle to where its shaft begins, that end's y, its height under the frame's upper edge, is that end a transfer box)", lambda lay: (), ()),
    "hub_drive": Fact("axle, wheel: what turns it inside its hub: planets, motor, \"\" = the half shaft", lambda lay: "", "")}


def housing(b, v, z, y):
    """The housing of a driven axle with its differential, cover and what goes on through it."""
    c, off = b.v.close, FRONT_OFF if v.lead else 0.0
    n = 24 if c else 8
    kind = v.final or "single"
    small = kind == "hub"
    end = y if v.steered else (.60 if v.twin else v.track - .22)
    if small:                                                         # cast in one piece with its spring seats: stout arms, a small middle
        st = [(-end, .078, .080, 2.8), (-end + .07, .082, .090, 3.6), (-.44, .086, .100, 4.0), (-.27, .088, .106, 4.0), (-.17, .100, .130, 3.2), (-.10, .116, .154, 2.6), (-.04, .122, .165, 2.3), (.04, .122, .165, 2.3)]
    else:
        st = [(-end, .070, .070, 2.4), (-end + .06, .072, .075, 2.8), (-.46, .078, .085, 3.4), (-.30, .086, .105, 3.4), (-.20, .115, .165, 2.8), (-.12, .140, .215, 2.4), (-.05, .150, .235, 2.2), (.05, .150, .235, 2.2)]
        if kind == "electric":
            st = st[:4] + [(-.24, .100, .130, 3.4), (-.20, .150, .190, 4.5), (-.05, .150, .195, 4.5), (.05, .150, .195, 4.5)]
    st = [*st, *[(-q[0], *q[1:]) for q in st[:-2][::-1]]]
    b.add(S.loft("AXLE HOUSING", "castiron", [(max(-end, min(end, w + off if abs(w) < .4 else w)), S.ring(hx, hz, p, n, 0, z)) for w, hx, hz, p in st], "y", 40, "beam"))
    f = -1 if v.lead else 1                                           # a front axle's nose looks back
    if kind == "electric":
        motors(b, v, z)
    else:
        nose(b, v, z, off, f, small, n)
    if c:
        b.add(*[rbox("HOUSING RIB", "castiron", (.012, .20, .06), (0, s * .36, z + .085), .004, 1, "beam") for s in (1, -1)])
    if v.lead:
        ends(b, z, y, n)


def nose(b, v, z, off, f, small, n):
    """Pinion bearing and flange on one side, the cover – or the shaft that goes on – on the other, the lock's cylinder."""
    c = b.v.close
    at = lambda q: (f * q, off, z + .015)                                                              # noqa: E731
    if small:
        r, x0, hz, k = .148, .090, .165, 12
        prof = [(r, 0), (r, .026), (.128, .034), (.112, .070), (.090, .12), (.074, .17), (.074, .20), (.060, .205), (.060, .220), (0, .220)]
        lid = [(.136, 0), (.136, .018), (.118, .030), (.080, .050), (.035, .058), (0, .059)]
    else:
        r, x0, hz, k = .205, .115, .235, 16
        prof = [(r, 0), (r, .030), (.170, .042), (.150, .075), (.105, .13), (.080, .165), (.080, .19), (.060, .195), (0, .195)]
        lid = [(.190, 0), (.190, .018), (.165, .030), (.12, .058), (.05, .070), (0, .072)]
    b.add(S.turned("DIFFERENTIAL", "castiron", prof, at(x0), at(1), n, 32, "beam"))
    xl = x0 + .010
    if v.through:                                                     # the gear case that shares the drive out, and the way out behind for the next axle
        w, q = r * .74, S.ring
        case = [(x0 + .012, q(w, r * .92, 3.2, n, off, z + .045)), (x0 + .020, q(w + .012, r + .008, 3.2, n, off, z + .045)), (x0 + .112, q(w + .010, r + .004, 3.2, n, off, z + .045)), (x0 + .128, q(w - .014, r * .86, 3.0, n, off, z + .040))]
        b.add(S.loft("TRANSFER GEAR", "castiron", [(f * x, s) for x, s in case], "x", 32, "beam"),
              S.turned("AXLE COVER", "castiron", [(lid[0][0], 0), (lid[1][0], .018), (lid[2][0], .032), (.090, .075), (.074, .110), (.074, NOSE - xl - .020), (.058, NOSE - xl - .015), (0, NOSE - xl - .015)], (-f * xl, off, z + .010), (-f, off, z + .010), n, 32, "beam"),
              S.turned("PROPSHAFT FLANGE", "castiron", [(0, 0), (.080, 0), (.080, .016), (0, .016)], (-f * (NOSE - .016), off, z + .015), (-f, off, z + .015), n, 30, "beam"))
        if c:
            b.add(S.bolts("TRANSFER GEAR BOLT", "steel", [(f * (x0 + .112), off + (w - .010) * math.cos(a) * 1.02, z + .045 + (r - .012) * math.sin(a)) for a in np.radians(np.arange(12) * 30 + 15)], (f, 0, 0), .016, .012, "beam"))
    else:
        b.add(S.turned("AXLE COVER", "castiron", lid, (-f * xl, off, z), (-f, off, z), n, 32, "beam"))
    if c:
        b.add(S.bolts("DIFFERENTIAL BOLT", "steel", [(f * (x0 + (.027 if small else .029)), off + (r - .013) * math.cos(a), z + .015 + (r - .013) * math.sin(a)) for a in np.radians(np.arange(k) * 360 / k)], (f, 0, 0), .018, .013, "beam"),
              S.bolts("AXLE COVER BOLT", "steel", [(-f * (xl + .017), off + (lid[0][0] - .013) * math.cos(a), z + (lid[0][0] - .013) * math.sin(a)) for a in np.radians(np.arange(12) * 30)], (-f, 0, 0), .015, .011, "beam"),
              S.turned("OIL PLUG", "steel", [(.020, 0), (.020, .012), (0, .012)], (-f * (xl + (.045 if small else .058)), off, z - .05), (-f, off, z - .05), 6, node="beam"))
    if v.lock:
        lock(b, z, off + (.165 if off == 0 or small else .19), f, hz)
        if v.through and c:                                           # … and the one between the two axles
            b.add(*_cylinder((f * (x0 + .120), off + r * .50, z + .15), (f, 0, 0), n))


def _cylinder(p, look, n):
    """A lock's small air cylinder: a cap on a neck, its hose on top."""
    p, d = np.asarray(p, float), np.asarray(look, float)
    e = p + d * .075
    return [S.turned("LOCK CYLINDER", "alu", [(0, 0), (.030, 0), (.030, .030), (.044, .034), (.044, .066), (.036, .075), (0, .075)], p, p + d, n, 30, "beam"),
            S.hose("LOCK HOSE", "black", [e - d * .012 + [0, 0, .035], e + d * .02 + [0, 0, .12], [0.0, p[1] + .05 * np.sign(p[1] or 1), p[2] + .20]], .006, 6, node="beam")]


def lock(b, z, y, f, hz):
    """The lock of the differential: an air cylinder on the housing's shoulder."""
    if not b.near:
        return
    p = (f * .070, y, z + hz * .50)
    if b.v.close:
        b.add(*_cylinder(p, (f, 0, 0), 16))
    else:
        b.add(S.turned("LOCK CYLINDER", "alu", [(0, 0), (.044, 0), (.044, .075), (0, .075)], p, (f * 9, y, p[2]), 6, node="beam"))


def ends(b, z, y, n):
    """The joints of a driven steered axle: a hollow ball at each end, the wiper ring on it, the shaft's double joint in it."""
    c = b.v.close
    for s in (1, -1):
        M, at = np.diag([1., s, 1.]), (0, s * (y - .02), z)
        b.add(revolve("STEERING BALL", "steel", [(.075, -.05), (.115, -.035), (.128, 0), (.128, .03), (.10, .06), (0, .06)], n, "y", 40, "beam").moved(M, at))
        if c:
            b.add(revolve("STEERING BALL RING", "castiron", [(.090, -.068), (.124, -.066), (.136, -.052), (.136, -.036), (.118, -.032)], n, "y", 30, "beam").moved(M, at),
                  S.bolts("STEERING BALL BOLT", "steel", [(.112 * math.cos(a), s * (y - .086), z + .112 * math.sin(a)) for a in np.radians(np.arange(10) * 36)], (0, -s, 0), .015, .011, "beam"))
        if b.near:                                                    # the fork of the joint shows between ball and knuckle
            b.add(revolve("DRIVE JOINT", "steel", [(0, 0), (.040, 0), (.052, .012), (.052, .040), (.034, .050), (0, .050)], 14 if c else 6, "y", 30, "beam").moved(M, (0, s * (y + .036), z)))


def motors(b, v, z):
    """An electric axle: a gear case round the housing's middle, a motor before and behind it, along the axle; orange cables."""
    c = b.v.close
    n = 24 if c else 8
    b.add(rbox("GEAR CASE", "alu", (.46, .17, .34), (0, .18, z + .01), .045, 3 if c else 1, "beam"), rbox("GEAR CASE", "alu", (.40, .035, .28), (0, .283, z + .01), .04, 2 if c else 1, "beam"))
    for s in (1, -1):
        x, zz = s * .245, z + .030
        b.add(S.turned("AXLE MOTOR", "alu", [(0, 0), (.105, 0), (.128, .016), (.128, .30), (.118, .318), (.070, .330), (0, .330)], (x, .10, zz), (x, -1, zz), n, 30, "beam"))
        if c:
            b.add(*[S.turned("AXLE MOTOR RIB", "alu", [(.126, 0), (.136, .002), (.136, .007), (.126, .009)], (x, float(q), zz), (x, -9, zz), min(n, 14), 30, "beam") for q in np.linspace(.045, -.175, 6)],
                  S.bolts("AXLE MOTOR BOLT", "steel", [(x + .096 * math.cos(a), -.216, zz + .096 * math.sin(a)) for a in np.radians(np.arange(8) * 45)], (0, -1, 0), .015, .011, "beam"))
        if b.near:
            b.add(rbox("MOTOR TERMINAL", "alu", (.12, .13, .055), (x, -.03, zz + .145), .012, 1, "beam"))
        if c:
            top = [(x - s * .02, -.10 - .045 * k, zz + .150) for k in range(3)]
            b.add(*[S.hose("HIGH-VOLTAGE CABLE", "orange_plate", [p, (p[0] + .02, p[1] - .06, p[2] + .045), (.44, -.30 - .022 * k, v.frame_z - .26), (.60, -.335 - .016 * k, v.frame_z - .20)], .012, 5, node="body") for k, p in enumerate(top)])
    if c:
        b.add(S.bolts("GEAR CASE BOLT", "steel", [(x, .302, z + .01 + q) for x in (-.165, -.055, .055, .165) for q in (-.115, .115)] + [(x, .302, z + .01) for x in (-.175, .175)], (0, 1, 0), .017, .012, "beam"),
              S.turned("OIL PLUG", "steel", [(.022, 0), (.022, .014), (0, .014)], (.05, .302, z - .08), (.05, 1, z - .08), 6, node="beam"))


# --------------------------------------------------------------------------------------------- the way to a driven front axle
def front_shaft(b, v, z):
    """The shaft from the transfer box, or from the front axle behind this one, to the flange that looks back."""
    if not v.fed:
        return
    x, y, down, box = v.fed
    c, n = b.v.close, 14 if b.v.close else 8
    a = (x, y, v.frame_z - down if box else z + .015)
    b.add(*S.shaft(a, (-NOSE - .005, FRONT_OFF, z + .015), .042, n, c, "shaft"))
    if box and not v.first:                                           # … and the short one from the gearbox, over the axle, to the box
        b.add(*S.shaft((v.to_axle, 0.0, v.frame_z - .27), (x, 0.0, v.frame_z - .27), .058, n, c))
    if box:
        transfer_box(b, x, v.frame_z, down, v.first)


def transfer_box(b, x, zf, down, at_gearbox):
    """Shares the drive out between the front and the rear: three shafts' height, its low way out looks to the front. ``at_gearbox`` =
    flanged to the gearbox' side; else it hangs by itself behind the second axle, with a short shaft to it."""
    c = b.v.close
    n = 20 if c else 8
    top, y0 = -.27, FRONT_OFF
    if at_gearbox:
        ring = lambda k: S.ring(.150 * k, .175 * k, 3.2, n, y0 - .010, zf - down + .055)                # noqa: E731
        b.add(S.loft("TRANSFER BOX", "alu", [(x - .115, ring(.80)), (x - .105, ring(1.0)), (x - .030, ring(1.0)), (x - .018, ring(.84))]),
              S.turned("PROPSHAFT FLANGE", "castiron", [(0, 0), (.072, 0), (.072, .018), (0, .018)], (x - .018, y0, zf - down), (x + 1, y0, zf - down), n))
        return
    m, h = (top - down) / 2, (down + top) / 2 + .150                  # from above the upper shaft to below the lower one
    ring = lambda k: S.ring(.190 * k, h * k, 3.0, n, y0 / 2, zf + m)                    # noqa: E731
    b.add(S.loft("TRANSFER BOX", "alu", [(x - .290, ring(.84)), (x - .278, ring(1.0)), (x - .150, ring(1.0)), (x - .146, ring(1.05)), (x - .128, ring(1.05)), (x - .124, ring(1.0)), (x - .040, ring(1.0)), (x - .028, ring(.84))]),
          *[S.turned("PROPSHAFT FLANGE", "castiron", [(.050, -.03), (.050, 0), (.078, 0), (.078, .018), (0, .018)], (p, q, zf + h), (p + w, q, zf + h), n) for p, q, h, w in ((x - .018, y0, -down, 1), (x - .018, 0, top, 1), (x - .300, 0, top, -1))])
    if c:
        b.add(*[rbox("TRANSFER BOX RIB", "alu", (.20, .012, h * 1.3), (x - .155, y0 / 2 + q, zf + m), .003, 1) for q in (-.186, .186)], S.bolts("TRANSFER BOX BOLT", "steel", [(x - .126, y0 / 2 + .188 * math.cos(a), zf + m + (h - .012) * math.sin(a)) for a in np.radians(np.arange(14) * 360 / 14)], (1, 0, 0), .016, .012))
    if b.near:                                                        # it hangs from both rails
        for s in (1, -1):
            b.add(rbox("TRANSFER BOX STAY", "castiron", (.10, .30, .045), (x - .16, s * .285, zf - .24), .008, 1), S.turned("TRANSFER BOX MOUNT", "rubber", [(0, 0), (.045, 0), (.045, .05), (0, .05)], (x - .16, s * .385, zf - .235), (x - .16, s * .385, zf), 10 if c else 6))


# --------------------------------------------------------------------------------------------- oil motors in the front hubs
def hub_motors(b, v, z, y):
    """Hydraulic motors in the hubs of an axle that is not driven: their housings behind the brake, two pressure hoses and a thin one a side,
    the valve block on the frame."""
    if not b.near:
        return
    c, zf = b.v.close, v.frame_z
    n = 18 if c else 8
    for s, side in ((1, "knuckle.L"), (-1, "knuckle.R")):
        b.add(S.turned("HUB MOTOR", "castiron", [(0, 0), (.090, 0), (.108, .012), (.108, .050), (.088, .062), (0, .062)], (0, s * (y + .100), z), (0, s * 9, z), n, 30, side),
              rbox("HUB MOTOR PORT", "steel", (.10, .040, .055), (-.02, s * (y + .118), z + .118), .008, 1, side))
        for k, dx in enumerate((-.055, -.010, .035) if c else (-.02,)):
            r = (.013, .013, .007)[k]
            b.add(S.hose("DRIVE HOSE", "black", [(dx, s * (y + .118), z + .145), (dx - .04, s * (y + .04), z + .26), (-.16 + dx, s * (.58 - .02 * k), zf - .20 + .02 * k), (-.44, s * .48, zf - .315 - .026 * (k - 1)), (-.72, s * .375, zf - .315 - .026 * (k - 1)), (-.868, s * .335, zf - .165 - .035 * (k - 1))], r, 8, node="body"))
        x = -1.01                                                     # the valve block on the rail's inside, beside the gearbox
        b.add(rbox("DRIVE VALVE BLOCK", "steel", (.28, .085, .150), (x, s * .345, zf - .165), .008, 1))
        if c:
            b.add(*[S.turned("DRIVE VALVE", "black", [(0, 0), (.020, 0), (.020, .050), (0, .055)], (x + q, s * .345, zf - .092), (x + q, s * .345, zf + 1), 10) for q in (-.09, -.03, .03, .09)],
                  *[S.hose("DRIVE PIPE", "steel", [(x - .14, s * .34, zf - .165 + q), (x - .24, s * .33, zf - .165 + q), (x - .36, s * .24, zf - .22 + q), (x - .41, s * .06, zf - .27 + q)], .010, 8) for q in (-.03, .03)])
