"""The electric scissor lifts for floors (task 0891d): a narrow one that goes through a door, 5.6 m, and the 1.2 m wide ones of 8, 10 and 12 m.

Measured from the makers' side, front and top drawings (``tasks/0891/REF-scissors.md``). The body is a tub: an apron with the rollers' rails goes round it, under it the
sides stand in between the wheels – a tray with a hinged door on each –, the front wheels turn in open corners under the apron, on yokes with their motors.
"""
from __future__ import annotations

import math

import numpy as np

from . import _lift as D
from . import _people as P
from . import _scissor_fit as Q
from . import runs
from . import scissor_cable as C
from . import scissor_steer as Z
from ._kit import Body, Run, Shape
from ._lift import FRONT, K, SIDE, TOP, arc, badge, bent, bolt, circle, drawn, few, rbox, rounded, signs, slab, tube
from ._people import revolve
from .scissors import geo

DECK_MOST, OUT_MOST = (19000, 4200, 300), (21000, 4200, 260)
BODY_MOST = (62000, 15500, 850)
BOTH = (1, -1)
OUTR = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]                              # what is turned about z now looks to the left


def pocket(g, W, deep) -> list:
    """The room for the scissor in the chassis, seen from the front: the cylinder in the middle, the arms beside it, a ledge the rollers run on, the wall."""
    a, b, c = g.yi - g.t / 2 + .004, g.yo + g.t / 2 + .009, W / 2 - .020
    z1, z2 = g.z0 - g.deep / 2 - .012, g.z0 - g.rr
    half = [(a - .03, deep), (a, deep + .03), (a, z1), (b, z1), (b, z2), (c, z2), (c, g.z0 + 1.0)]
    return half + [(-y, z) for y, z in half[::-1]]


def trough(m, g, wide, deep, high, x0, x1, xs, outer):
    """The folded sheet the scissor lies in, from ``x0`` to ``x1``: its floor at ``deep``, ahead of ``xs`` only at ``high``, so that there is room under it for what steers the wheels. ``wide`` = over its walls, ``outer`` = its
    outside from the wall's top down to the floor's edge (half of it, seen from the front), ``high`` = that edge."""
    for a, b, z in ((x0, xs, deep), (xs, x1, high - .002)):
        pk = pocket(g, wide, z)
        q = [p for p in pk[: len(pk) // 2] if p[1] < outer[0][1]] + [*outer, (g.yi - g.t / 2 + .016, z - .006), (g.yi - g.t / 2 - .02, z - .014)]
        m.add(slab("CHASSIS", "body", [*q, *((-y, z_) for y, z_ in q[::-1])], FRONT, a, b, 0))
    m.add(rbox("CHASSIS", "body", (.006, 2 * (g.yi - g.t / 2), high - deep + .010), (xs + .001, 0, (high + deep) / 2 - .007), 0, 0))


def side_door(m, x0, x1, z0, z1, y, latch=1):
    """A tray's door on the left side: a pressed sheet with a folded edge, two hinges at its front edge, a sunk latch at the other, its label."""
    o = rounded([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], .018, 4)
    m.add(D.cover("TRAY DOOR", "body", o, y, 1, .0065, .003))
    if m.light:
        return
    xh, xl = (x1, x0) if latch > 0 else (x0, x1)
    for z in (z0 + .16 * (z1 - z0), z1 - .16 * (z1 - z0)):
        m.add(K.hinge((xh + .004 * latch, y + .0040, z), (0, 0, 1), (0, 1, 0), .058, .0065, .026, "body"))
    xl = xl + .085 * latch
    zl = (z0 + z1) / 2 + .02
    m.add(slab("LATCH POCKET", "dark", rounded([(xl - .052, zl - .038), (xl + .052, zl - .038), (xl + .052, zl + .038), (xl - .052, zl + .038)], .010, 4), SIDE, y + .005, y + .0072, 0),
          slab("LATCH FRAME", "blackpaint", rounded([(xl - .056, zl - .042), (xl + .056, zl - .042), (xl + .056, zl + .042), (xl - .056, zl + .042)], .012, 4), SIDE, y + .005, y + .0090, .001, holes=[rounded([(xl - .046, zl - .032), (xl + .046, zl - .032), (xl + .046, zl + .032), (xl - .046, zl + .032)], .008, 4)]),
          rbox("LATCH", "zinc", (.062, .007, .024), (xl + .008, y + .0085, zl), .003, 1))
    m.add(few(bolt((xl, y + .0065, z), (0, 1, 0), .008) for z in (z0 + .035, z1 - .035)))


@drawn("body", limits=BODY_MOST)
def tub(m, v):
    g, n, W, wb, r = geo(v), dict(v.n), v.width, v.wheelbase, v.tyre_r
    wide = n["ladder"] > 0
    x1, x0, h = v.nose - .009, v.rear + n["ladder"] + .008, W / 2 - .005
    zu, za, zt = v.under, n["apron"], n["rim"]
    deep = n["deep_z"]
    xr = -wb
    ra, xf = r + .022, -(math.hypot(r, v.tyre_w / 2) + .022)            # room round the rear wheels; where the sides begin behind the front ones
    lean = .055
    yi_, yr = v.clear - .012, W / 2 - v.tyre_w - .028
    # the trough: one folded sheet along the whole chassis, the scissor lies in it
    trough(m, g, W, deep, za, x0, x1, -(r + .020), [(W / 2 - .020, zt - .004), (h, zt - .004), (h, za), (g.yi - g.t / 2 + .016, za)])
    # under it a floor between the wheels, a narrow one before and behind; the front one ends under the cylinder that steers
    zs = r * 1.985 + .036 - .012
    m.add(D.rbox("CHASSIS", "body", (xf - lean - .012 - (xr + ra + .05), 2 * (W / 2 - .054), za - zu), ((xf - lean - .012 + xr + ra + .05) / 2, 0, (za + zu) / 2), .003, 1 if m.near else 0),
          D.rbox("CHASSIS", "body", (xr + ra + .06 - x0, 2 * yr, za - zu - .010), ((xr + ra + .06 + x0) / 2, 0, (za + zu + .010) / 2), .003, 1 if m.near else 0),
          D.rbox("CHASSIS", "body", (x1 - .012 + r + .020, 2 * yi_, zs - zu - .004), ((x1 - .012 - r - .020) / 2, 0, (zs + zu + .004) / 2), .002, 1 if m.near else 0),
          D.rbox("CHASSIS", "body", (.10 - r - .020 - xf, 2 * yi_, za - zu - .004), ((xf - .10 - r - .020) / 2, 0, (za + zu + .004) / 2), .002, 1 if m.near else 0))
    # the sides: a sheet each, curved round the front wheel's corner and the rear wheel's arch, folded in along both
    lean = lean if not wide else .012
    edge = K.soft([(xf - lean, zu), (xf - lean, za - .085), (xf + .060, za - .010), (xf + .062, za + .002)], [0, .10, .02, 0]) if m.near and wide else K.soft([(xf - lean, zu), (xf - .015, zu + .12), (xf + .02, za - .03), (xf + .035, za + .002)], [0, .30, .06, 0]) if m.near else [(xf - lean, zu), (xf + .03, za)]
    t0 = math.degrees(math.asin(min(1.0, (zu + .0 - r) / ra)))
    arch = arc(xr, r, ra, t0, 180 - math.degrees(math.asin((zu + .070 - r) / ra)), 30)
    side = [(xr + ra + .001, zu), *map(tuple, edge), (x0, za + .002), (x0, zu + .070), *map(tuple, arch[::-1])]
    m.two(slab("CHASSIS SIDE", "body", side, SIDE, h - .008, h, .0025))
    for line, y0, out in ((edge, yi_ - .01, -1), (arch, yr - .01, 1)) if m.near else ():
        P_ = np.asarray(line, float)
        d = np.gradient(P_, axis=0)
        nrm = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
        c = P_.mean(0) if out > 0 else np.array([.3, .2])
        nrm *= np.sign(np.einsum("ij,ij->i", nrm, P_ - (np.array([xr, r]) if out > 0 else c)))[:, None]
        m.two(slab("CHASSIS WELL", "body", np.concatenate([P_, (P_ + nrm * .006)[::-1]]), SIDE, y0, h - .004, 0))
    m.box(x0, x1, h, zu + .02, za, 0)
    m.box(xr + ra, xf, W / 2, zu, za, 0)
    if m.light:
        m.two(rbox("CHASSIS RAIL", "body", (x1 - x0, .018, zt - g.z0 + g.rr), ((x0 + x1) / 2, W / 2 - .010, (zt + g.z0 - g.rr) / 2), 0, 0))
    # the apron: a band that stands out a little from the sides, its upper edge folded over the rollers
    lip = g.yo + g.t / 2 + .013
    band = [(W / 2 - .008, za), (W / 2, za + .004), (W / 2, zt), (lip, zt), (lip, zt - .005), (W / 2 - .008, zt - .005)]
    m.two(slab("CHASSIS APRON", "body", band, FRONT, x0, x1, .0015))
    if m.near and wide:                                                # one long joint instead of the slots, a step along the foot
        m.two(few(slab("APRON SEAM", "dark", [(x0 + .30, zt - .040), (x1 - .30, zt - .040), (x1 - .30, zt - .036), (x0 + .30, zt - .036)], SIDE, W / 2 - .001, W / 2 + .0005, 0)))
        m.two(slab("SIDE STEP", "body", [(xr + ra + .03, zu + .002), (xf - lean - .02, zu + .002), (xf - lean - .02, zu + .014), (xr + ra + .03, zu + .014)], SIDE, h - .004, W / 2 - .001, .002))
    if m.near and not wide:
        for x in np.linspace(x0 + .22, x1 - .24, 6):
            m.two(few(slab("APRON SLOT", "dark", rounded([(x - .07, za + .066), (x + .07, za + .066), (x + .07, za + .072), (x - .07, za + .072)], .003, 2), SIDE, W / 2 - .001, W / 2 + .0006, 0)))
    front_plate(m, v, g, n, W, zu, za, zt, x1)
    rear_plate(m, v, g, n, W, zu, za, zt, x0)
    for s in (1, -1):                                                  # the arms' fixed ears, their pin
        m.add(slab("CHASSIS EAR", "body", rounded([(g.xf - .07, g.z0 - g.deep / 2 - .02), (g.xf + .040, g.z0 - g.deep / 2 - .02), (g.xf + .034, g.z0 + .034), (g.xf - .034, g.z0 + .034)], [.004, .004, .030, .030], 5), SIDE, *sorted((s * (g.yo - .016), s * (g.yo + .016))), .003))
        y = s * (W / 2 - .001)
        m.add(few(revolve("CHASSIS PIN", "zinc", [(0, .004), (.017, .004), (.019, .002), (.019, -.004), (0, -.004)], 20, "z").moved(OUTR if s > 0 else [[1, 0, 0], [0, 0, -1], [0, 1, 0]], (g.xf, y, g.z0))))
    chassis_fit(m, g, "blackpaint", za - .002)
    # the trays between the wheels
    xa, xb = xf - lean - .075, xr + ra + (.075 if not wide else .30)
    zd0, zd1 = zu + .018, za - (.060 if not wide else .075)
    y = W / 2 - .0055
    n0 = len(m.parts)
    side_door(m, xb, xa, zd0, zd1, y)
    m.add(slab("TRAY LIP", "body", [(xb - .02, zd1 + .012), (xa + .02, zd1 + .012), (xa + .02, zd1 + .020), (xb - .02, zd1 + .020)], SIDE, y - .004, y + .004, .002) if m.near else None)
    if m.near:
        m.add(few(bolt((x, W / 2 - .005, za - .026), (0, 1, 0), .008) for x in (xa - .04, xb + .06, xb - .05)))
        m.add(rbox("SIDE PLATE", "body", (.050, .010, za - zu - .10), (xf - lean * .35 - .035, W / 2 - .008, (za + zu) / 2 + .02), .004, 1))
    m.parts += [p.mirrored() for p in m.parts[n0:]]
    if m.near:
        t = f"FR {round(n['lift'] * 3.2808)}"
        xm = (xa + xb) / 2
        for s in (1, -1):
            P.fleet_plate(m, (xm + .06, s * (y + .0062), zd1 - .100), (0, s, 0), t)
            for x in (x0 + .045, x1 - .045):
                P.hazard(m, (x, s * W / 2, (za + zt) / 2), (0, s, 0))
            signs(m, [("warn", .055, (xm + .30 if not wide else xm + .44, s * (y + .0005), zd1 - .07), (0, s, 0)), ("round", .05, (xr + ra + .04 if not wide else xb - .20, s * (W / 2 - .005), za - .10), (0, s, 0)),
                      ("hook", .042, (g.xf - .30, s * W / 2, za + .035), (0, s, 0)), ("hook", .042, (x0 + .16, s * W / 2, za + .035), (0, s, 0)), ("load", .05, (xm + (.05 if not wide else -.22), s * (y + .0005), zd0 + .06), (0, s, 0))])
        # controls for the ground on the right, the charger's plug and the air of its box on the left
        xc = xb + .02 if wide else xr + ra + .02
        if wide:
            P.service_panel(m, (xb - .130, -(W / 2 - .005), za - .15), (0, -1, 0))
            m.add(D.vents((xb - .115, W / 2 - .005, za - .16), (0, 1, 0), (1, 0, 0), .17, .16, 7))
        else:
            P.service_panel(m, (xm - .205, -(y + .0062), zd1 - .092), (0, -1, 0))
            m.add(D.vents((xm - .20, y + .0005, zd0 + .055), (0, 1, 0), (1, 0, 0), .16, .055, 4))
        m.add(few(revolve("CHARGER PLUG", "plastic", [(0, .034), (.020, .034), (.024, .026), (.030, .020), (.030, 0), (0, 0)], 24, "z").moved(OUTR, (xc - .02, W / 2 - .005, zu + .15 if not wide else zd0 + .05))))
    m.two(tube("REAR AXLE", "forged", [(xr, W / 2 - v.tyre_w - .040, r * .985), (xr, W / 2 - v.tyre_w * .399, r * .985)], .030, 20 if m.close else 8), few(revolve("REAR AXLE", "body", [(0, 0), (.062, 0), (.062, .012), (.044, .016), (0, .016)], 28, "z").moved(OUTR, (xr, W / 2 - v.tyre_w - .030, r * .985))))
    # what the front wheels hang on: the bushes of the yokes (what turns them: ``scissor_steer``)
    trk = (W - v.tyre_w) / 2
    m.two(tube("YOKE BUSH", "body", [(0, trk, za - .034), (0, trk, za + .004)], .047, 24 if m.close else 12))


def chassis_fit(m, g, mat, deep):
    """In the trough: the brackets the cable and the oil leave the chassis at, the bright line the low rollers leave on their ledge and the stop at its front end."""
    (x, z), y = C.leaves(g), C.inside(g.room, g.t)
    m.two(rbox("CABLE BRACKET", mat, (.034, .034, .016), (x, y, z - .008), .003, 1), rbox("CABLE BRACKET", mat, (.006, .034, z - deep + .010), (x + .014, y, (z + deep) / 2 - .008), .001, 0))
    if m.light:
        return
    zr = g.z0 - g.rr
    m.two(few(rbox("ROLLER TRACK", "worn", (g.L * .66, .020, .0012), (g.xf - g.L * .67, g.y_low, zr + .0002), 0, 0)))
    Q.buffer(m, (g.xf - .3665 * g.L + g.rr + .023, g.y_low, zr), -1)


def front_plate(m, v, g, n, W, zu, za, zt, x1):
    """The plate across the front: ears with a hole to tie it down, cut away for the scissor above and for the wheels below; under it the covers of the motors' wires."""
    e = W / 2
    top, dip = g.z0 + .006 if n["ladder"] == 0 else za + .10, g.z0 - .070
    k = W / .81
    half = [(e - .30 * k * .95, zu + .22), (e - .185 * k, za - .024), (e, za - .007), (e, zt + .045), (e - .008, zt + .070), (e - .030, zt + .080), (e - .056, zt + .070), (e - .078, top + .004), (.125 * k, top), (.080 * k, dip)]
    o = rounded(half + [(-y, z) for y, z in half[::-1]], [.03, .04, .012, 0, .01, .02, .01, .012, .012, .012, .012, .012, .012, .01, .02, .01, 0, .012, .04, .03], 4)
    hole = [circle(s * (e - .038), zt + .042, .015, 20) for s in (1, -1)]
    if n["ladder"]:                                                    # the wide ones: no ears, a straight upper edge with a dip for the cylinder
        half = [(e - .33, zu + .20), (e - .20, za - .040), (e, za - .012), (e, zt), (.24, zt), (.18, g.z0 - .085)]
        o = rounded(half + [(-y, z) for y, z in half[::-1]], [.03, .05, .012, .010, .03, .03, .03, .03, .010, .012, .05, .03], 5)
        hole = [rounded([(s * .39 - .045, zt - .055), (s * .39 + .045, zt - .055), (s * .39 + .045, zt - .030), (s * .39 - .045, zt - .030)], .012, 4) for s in BOTH]
    slot = rounded([(-.052, zu + .25), (.052, zu + .25), (.052, zu + .285), (-.052, zu + .285)], .017, 5)
    m.add(slab("FRONT PLATE", "body", o, FRONT, x1 + .001, x1 + .009, .002, holes=[*hole, slot] if m.near else []))
    if m.light:
        return
    m.add(slab("SLOT", "dark", K.grown(slot, .004), FRONT, x1 - .001, x1 + .0015, 0))
    a, b = v.clear - .030, .062 if n["ladder"] == 0 else .09
    c = [(b, zu + .028), (b + .022, zu + .004), (a, zu + .004), (a, zu + .172), (b + .022, zu + .172), (b, zu + .148)]
    m.two(slab("MOTOR COVER", "body", rounded(c, .006, 3), FRONT, x1 - .0125, x1 + .004, .0015))
    m.two(few(bolt((x1 + .004, y, z), (1, 0, 0), .008) for y in (a - .014, b + .034) for z in (zu + .022, zu + .152)))
    signs(m, [("warn", .055, (x1 + .0092, .19 * k, za + .045), (1, 0, 0)), ("round", .05, (x1 + .0092, -.19 * k, za + .045), (1, 0, 0))])
    badge(m, (x1 + .0092, 0, za - .038), (1, 0, 0), .062)


def rear_plate(m, v, g, n, W, zu, za, zt, x0):
    """The rear: a plate with its two ears, steps up to the platform, the pockets for a forklift's forks; on the wide ones a ladder frame stands behind it."""
    e = W / 2
    k = W / .81
    top = g.z0 - g.deep / 2 - .014
    half = [(e - v.tyre_w - .034, zu + .010), (e - v.tyre_w - .034, zu + .16), (e, zu + .20), (e, zt + .045), (e - .008, zt + .070), (e - .030, zt + .080), (e - .056, zt + .070), (e - .066, zt - .01), (e - .080, top)]
    o = rounded(half + [(-y, z) for y, z in half[::-1]], [.01, .02, .02, 0, .01, .02, .01, .005, .005, .005, .005, .01, .02, .01, 0, .02, .02, .01], 4)
    hole = [circle(s * (e - .038), zt + .042, .015, 20) for s in (1, -1)]
    if n["ladder"]:
        half = [(yr_ := e - v.tyre_w - .034, zu + .010), (yr_, zu + .16), (e, zu + .20), (e, zt), (e - .060, zt), (e - .080, top)]
        o = rounded(half + [(-y, z) for y, z in half[::-1]], [.01, .02, .02, .01, .01, .01, .01, .01, .01, .02, .02, .01], 4)
        hole = []
    if n["ladder"] == 0:
        w = .125 * k
        feet = [rounded([(-w, z), (w, z), (w, z + .105), (-w, z + .105)], .016, 4) for z in (zu + .05, zu + .215)]
        m.add(slab("REAR PLATE", "body", o, FRONT, x0 - .008, x0, .002, holes=[*hole, *feet] if m.near else []))
        if m.near:
            for f, z in zip(feet, (zu + .05, zu + .215)):
                m.add(slab("STEP HOLE", "dark", K.grown(f, .003), FRONT, x0 - .0015, x0 + .0004, 0), rbox("STEP", "galv", (.030, 2 * w - .01, .006), (x0 - .012, 0, z - .001), .001, 1))
            m.two(few(bolt((x0 - .008, e - .16 * k, z), (-1, 0, 0), .010) for z in (zu + .05, zu + .30)))
            badge(m, (x0 - .0082, -.23 * k, za + .0), (-1, 0, 0), .05)
            Q.lower_pull(m, (x0 - .0080, -.235 * k, zu + .235), (-1, 0, 0))
            signs(m, [("warn", .05, (x0 - .0082, .235 * k, za - .005), (-1, 0, 0))])
        return
    m.add(slab("REAR PLATE", "body", o, FRONT, x0 - .008, x0, .002, holes=hole if m.near else []))
    # the ladder frame: two side plates with a window, treads, a handle on top
    xb, zl, hw = v.rear, n["ladder_z"], .27
    s0 = rounded([(x0 - .004, zu + .10), (xb + .04, zu + .10), (xb, zu + .16), (xb, zl - .06), (xb + .05, zl), (xb + .10, zl), (x0 - .004, zl - .20)], [.004, .03, .03, .04, .03, .03, .02], 5)
    win = [rounded(t, .012, 4) for t in ([(x0 - .030, zl - .30), (xb + .034, zl - .16), (xb + .034, zl - .09), (x0 - .030, zl - .225)], [(x0 - .030, zu + .43), (xb + .034, zu + .33), (xb + .034, zu + .56), (x0 - .030, zu + .56)], [(x0 - .030, zu + .16), (xb + .034, zu + .18), (xb + .034, zu + .28), (x0 - .030, zu + .38)])]
    m.two(slab("LADDER SIDE", "body", s0, SIDE, hw - .008, hw, .002, holes=win if m.near else []))
    for z in np.arange(zu + .20, zl - .25, .225):
        m.add(rbox("STEP", "galv", (.115, 2 * hw - .012, .006), ((x0 + xb) / 2 + .004, 0, z), .001, 1), rbox("STEP", "body", (.004, 2 * hw - .012, .034), (xb + .012, 0, z - .012), .001, 1))
        m.add(few(rbox("STEP RIB", "galv", (.006, 2 * hw - .05, .003), ((x0 + xb) / 2 + d, 0, z + .004), 0, 0) for d in (-.03, 0, .03)))
    m.box(xb, x0, hw, zu + .1, zl)
    if m.near:
        m.add(tube("LADDER RAIL", "body", [(xb + .055, -hw + .004, zl - .035), (xb + .055, hw - .004, zl - .035)], .014, 14 if m.close else 8))
        for s in (1, -1):
            signs(m, [("warn", .055, (x0 - .0082, s * .38, za - .02), (-1, 0, 0))])
        badge(m, (x0 - .0082, .0, zt - .10), (-1, 0, 0), .05)
        Q.lower_pull(m, (x0 - .0080, -.40, za - .09), (-1, 0, 0))


# --------------------------------------------------------------------------------------------- the front wheels
@drawn("arm", limits=(5200, 900, 60))
def yoke(m, v):
    """What the left front wheel turns in, 0 = the wheel's middle: a post up into the chassis, a bent plate over the tyre, its cheek inside with the motor and the arm that steers it."""
    r, w, h, ins = v.r, v.wide / 2, v.high, -(v.wide / 2)
    mat = "greypaint" if v.look == "scissor_old" else "body"
    z = r + .020
    y0 = ins - .034
    m.add(tube("YOKE POST", mat, [(0, 0, z + .010), (0, 0, h - .034)], .036, 24 if m.close else 10))
    if m.light:
        m.add(rbox("YOKE", mat, (.12, .022, z + r * .4), (0, ins - .021, (z - r * .4) / 2), 0, 0))
        return
    k = r / .155
    m.add(slab("YOKE", mat, rounded([(-.105 * k, y0), (.105 * k, y0), (.105 * k, -.02), (.06 * k, w * .82), (-.06 * k, w * .82), (-.105 * k, -.02)], [.012, .012, .03, .03, .03, .03], 5), TOP, z, z + .016, .003))
    m.add(slab("YOKE", mat, rounded([(-.098 * k, z + .004), (-.090 * k, .02), (-.058 * k, -.070 * k), (.058 * k, -.070 * k), (.090 * k, .02), (.098 * k, z + .004)], [.004, .05, .03, .03, .05, .004], 5), SIDE, ins - .026, ins - .012, .003))
    Z.arm(m, v.ahead, v.over, z + .016, mat)
    m.add(revolve("MOTOR", "greypaint", [(0, .062), (.034, .062), (.050, .054), (.054, .046), (.054, .012), (.064, .010), (.064, 0), (0, 0)], 36 if m.close else 16, "z").moved([[1, 0, 0], [0, 0, -1], [0, 1, 0]], (0, ins - .025, 0)))
    m.add(tube("WHEEL HUB", "forged", [(0, ins - .014, 0), (0, w * (.02 if v.look == "scissor_old" else .20), 0)], .040, 20 if m.close else 10))
    m.add(few([bolt((s * .05, ins - .026, q), (0, -1, 0), .008) for s in (1, -1) for q in (.045, -.030)]))
    m.add(few([tube("MOTOR HOSE", "hose", bent([(s * .030, ins - .060, .036), (s * .034, ins - .078, .070), (s * .034, ins - .055, z - .004)], .02, 4), .007, 8) for s in (1, -1)]))


@drawn("arm", limits=(1400, 500, 24))
def guard(m, v):
    """The two plates that come down between the wheels before the platform goes up, so that a wheel in a hole does not tip it over; 0 = the road under the front wheels."""
    L, x, y, z = v.long, -v.back, v.wide, v.up
    o = [(x - L / 2, z + .070), (x - L / 2, z + .012), (x - L / 2 + .03, z), (x + L / 2 - .03, z), (x + L / 2, z + .012), (x + L / 2, z + .070)]
    m.two(slab("POTHOLE PLATE", "body", rounded(o, .010, 4), SIDE, y - .004, y + .004, .0015))
    m.two(rbox("POTHOLE GUIDE", "body", (.050, .022, .100), (x + q * L * .36, y + .007, z + .108), .002, 1) for q in BOTH)
    m.two(few(slab("POTHOLE EDGE", "signal", [(x - L / 2 + .04, z + .004), (x + L / 2 - .04, z + .004), (x + L / 2 - .04, z + .016), (x - L / 2 + .04, z + .016)], SIDE, y + .0035, y + .0046, 0)))


GREY, RIM = "trim", "rim"


@drawn("wheel", limits=(7600, 1500, 100))
def wheel(m, v):
    """The left wheel, its middle at 0: a solid tyre that leaves no marks, pressed on a cast rim with six windows."""
    r, w = v.tyre_r, v.tyre_w
    h, q = w / 2, r * .735
    if m.light:
        m.add(revolve("TYRE", GREY, [(q, -h), (r * .97, -h), (r, -h * .7), (r, h * .7), (r * .97, h), (q, h), (q, h * .5), (0, h * .5)], 12, angle=50))
        return
    m.add(K.turned("TYRE", GREY, [(q, -h * .94), (r * .90, -h), (r * .965, -h * .97), (r * .992, -h * .86), (r, -h * .70), (r, -h * .36), (r * .984, -h * .33), (r * .984, -h * .27), (r, -h * .24), (r, h * .24), (r * .984, h * .27), (r * .984, h * .33), (r, h * .36), (r, h * .70),
                                       (r * .992, h * .86), (r * .965, h * .97), (r * .90, h), (q + .010, h * .97), (q, h * .92)], 64, 36))
    m.add(K.turned("RIM", RIM, [(q + .001, -h * .90), (q + .001, h * .90), (q - .006, h * .96), (q - .016, h * .94), (q - .020, h * .70), (q - .024, h * .52), (r * .36, h * .42), (r * .33, h * .60), (r * .27, h * .66), (.006, h * .66), (.006, h * .20), (q - .03, h * .20), (q - .012, -h * .90)], 56, 32))
    a = [(r * .400, -.36), (r * .400, .36), (q - .030, .40), (q - .030, -.40)]
    win = rounded([(p * math.cos(t), p * math.sin(t)) for p, t in a], .012, 4)
    one = [slab("RIM WINDOW", "dark", win, SIDE, h * .30, h * .30 + .0012 + h * .20, 0)]
    m.add(K.around(one, 6, .3))
    if m.close:
        rib = [rbox("RIM RIB", RIM, (q - .030 - r * .36, h * .22, .012), ((q - .030 + r * .36) / 2, h * .50, 0), 0, 0)]
        m.add(K.around(rib, 6, .3 + math.pi / 6))
    m.add(K.turned("HUB CAP", "forged", [(0, h * .92), (r * .10, h * .92), (r * .15, h * .86), (r * .16, h * .64), (0, h * .64)], 24, 32))
    nut = bolt((r * .235, h * .655, 0), (0, 1, 0), .012, washer=False) if m.close else []
    if nut:
        m.add(K.around(nut, 5))


# --------------------------------------------------------------------------------------------- the platform
def loop(m, name, mat, pts, r, bend=.07, sides=None):
    m.add(tube(name, mat, bent(pts, bend, 7 if m.close else 4) if bend and len(pts) > 2 else pts, r, sides or (12 if m.close else 7)))


def rails_far(m, x0, x1, hw):
    """What one sees of a railing from far away: its upper tube on each side."""
    for s in BOTH:
        m.box(x0, x1, .018, P.HIGH - .045, P.HIGH - .005, s * (hw - .02))


def under_floor(m, v, hw, x0, x1):
    """What carries the platform: a beam along each side, the rails of the scissor's upper rollers, the ears of its fixed ends with their pin, ribs across."""
    over, yo, yi, rr, L, ahead, yt, t, back = v.sizes
    deep = over + .040
    xf = -ahead
    inn = yo + t / 2 + .010
    low = max(inn + .004, C.lane(yo, t) + C.thick(t) + .004)           # the cable to the box comes up past its lower edge
    o = [(hw - .004, -deep), (hw, -deep + .004), (hw, -.002), (inn, -.002), (inn, -.012), (hw - .010, -.012), (hw - .010, -deep + .010), (low, -deep + .010), (low, -deep)]
    m.two(slab("DECK BEAM", "body", o, FRONT, x0, x1, .0015))
    if m.light:
        return
    zr = -over + rr
    m.two(rbox("ROLLER RAIL", "worn", (L * .74, inn - yt + .024, .008), (xf - L * .65, (inn + yt - .024) / 2, zr + .0045), .001, 1), rbox("DECK BEAM", "body", (L * .74, .010, -zr - .010), (xf - L * .65, inn + .004, (zr - .004) / 2), .001, 0))
    for s in (1, -1):
        m.add(slab("DECK EAR", "body", rounded([(xf - .075, -.006), (xf - .034, -over - .026), (xf + .034, -over - .026), (xf + .038, -.006)], [.002, .022, .022, .002], 5), SIDE, *sorted((s * (yi - .018), s * (yi + .018))), .003))
        m.add(tube("DECK PIN", "zinc", [(xf, s * (yi - .030), -over), (xf, s * (yo + t / 2 + .006), -over)], .0155, 18 if m.close else 10))
    for x in np.linspace(x0 + .10, x1 - .16, 7 if m.close else 5):
        m.add(rbox("DECK RIB", "body", (.040, 2 * (yi - .040), .014), (x, 0, -.011), .002, 1))
    C.box_under(m, C.lane(yo, t), hw - .010, C.thick(t))
    Q.lock_strip(m, v.ahead, -lock_y(hw - .078))
    if back:
        Q.lock_strip(m, back, -lock_y(hw - .078), -v.long)


def lock_y(y) -> float:
    """How far from the middle the lock of the end that slides sits; ``y`` = its railing."""
    return y - .064


def eyes(m, at, ribs=True):
    """Harness eyes on a floor at [(x, y), …], where the end that slides never covers them, each bolted through to a rail across under the floor."""
    for x, y in at:
        P.anchor(m, (x, y, .001), (1, 0, 0), back=.004, under=.0)
        if ribs and m.near:
            m.add(rbox("EYE RAIL", "body", (.040, 2 * abs(y) + .10, .004), (x, 0, -.0064), .001, 0))


@drawn("arm", limits=DECK_MOST)
def deck(m, v):
    """The platform with its railing, 0 = the middle of its front edge at the floor."""
    L, hw = v.long, v.wide / 2
    wide = v.wide > 1.0
    x0, r, top, mid = -L, .0175, P.HIGH, P.MID
    under_floor(m, v, hw, x0, 0.0)
    P.tread(m, x0 + .004, -.004, -hw + .012, hw - .012, 0.0)
    m.box(x0, 0, hw, -v.sizes[0] - .04, .15)
    rails_far(m, x0, 0, hw)
    toe = [(hw - .002, 0), (hw - .002, P.TOE), (hw - .030, P.TOE), (hw - .030, P.TOE - .004), (hw - .006, P.TOE - .004), (hw - .006, 0)][::-1]
    m.two(slab("TOE BOARD", "body", toe, FRONT, x0 + .010, -.10, .001))
    m.add(rbox("TOE BOARD", "body", (.004, 2 * hw - .02, P.TOE), (x0 + .012, 0, P.TOE / 2), .001, 1))
    y, xr = hw - .022, x0 + .038
    # the sides: a hoop at the front end, the rail from there to the rear, bent down to a post
    a, b = -.030, -.265
    if wide:
        hoop = [(a, y, .02), (a, y, top), (-.50, y, top)]
    else:
        hoop = [(a, y, .02), (a, y, top), (b, y, top), (b, y, .02)]
    n0 = len(m.parts)
    loop(m, "RAILING", "body", hoop, r, .085)
    if wide:                                                           # their front end leans: a strut from the rail down to the hoop's foot
        loop(m, "RAILING", "body", [(-.24, y, top), (-.52, y, mid + .06), (-.52, y, .02)], r, .06)
        loop(m, "RAILING", "body", [(-.40, y, top), (xr, y, top), (xr, y, .02)], r, .085)
        loop(m, "RAILING", "body", [(-.52, y, mid), (xr, y, mid)], .0155)
        loop(m, "RAILING", "body", [(a, y, mid), (-.50, y, mid)], .0155)
        loop(m, "RAILING", "body", [((xr - .52) / 2, y, .02), ((xr - .52) / 2, y, top)], r * .95)
    else:
        loop(m, "RAILING", "body", [(-.15, y, top), (xr, y, top), (xr, y, .02)], r, .085)
        loop(m, "RAILING", "body", [(b, y, mid), (xr, y, mid)], .0155)
        loop(m, "RAILING", "body", [(a, y, mid), (b, y, mid)], .0155)
    if m.near:
        for x, d in ((b if not wide else -.52, -1), (xr, 1)):         # corner pieces under the middle rail, the hinges the railing folds on
            m.add(slab("RAIL BRACE", "body", [(x + d * .010, mid - .19), (x + d * .022, mid - .19), (x + d * .125, mid - .030), (x + d * .125, mid - .012), (x + d * .108, mid - .012), (x + d * .010, mid - .165)], SIDE, y - .004, y + .004, 0))
        for x in [a, b, xr] if not wide else [a, -.52, (xr - .52) / 2, xr]:
            m.add(rbox("RAIL SOCKET", "body", (.050, .046, .165), (x, y - .001, .075), .004, 1))
            m.add(few([*bolt((x, y + .022, .045), (0, 1, 0), .008), *bolt((x, y + .022, .120), (0, 1, 0), .008)]))
        P.diagonal(m, (xr + .020 + .340, y, mid + .012), (xr + .040, y, top - .040))
    m.parts += [p.mirrored() for p in m.parts[n0:]]
    gate(m, xr, y, r, top, mid)
    if m.light:
        return
    # the sockets at the front left corner, the foot lever that frees the end that slides out
    m.add(rbox("SOCKET BOX", "body", (.110, .030, .185), (-.155, hw - .012, .236), .006, 2), few(revolve("SOCKET", "plastic", [(0, .024), (.021, .024), (.026, .018), (.026, 0), (0, 0)], 20, "z").moved(OUTR, (-.155, hw + .002, .272))), few(rbox("SOCKET PLATE", "zinc", (.060, .002, .060), (-.155, hw + .0036, .190), .004, 1)))
    Q.ways_fixed(m, hw - .078 + .026, P.TOE - .012, .026)
    at = [(-1.160, -(y - .105)), (-1.522, y - .105)] if not wide else [(-1.250, q * (y - .130)) for q in BOTH] + [(xr + .36, q * (y - .130)) for q in BOTH]
    eyes(m, at)
    for x, q in at:                                                    # the mark over each, on the plate along the foot
        P.hook_mark(m, (x, math.copysign(hw - .0062, q), .085), (0, -math.copysign(1, q), 0))
    m.two(few(rbox("TOE SLOT", "dark", (.10, .0012, .005), (x, hw - .0016, .012), 0, 0) for x in np.linspace(x0 + .25, -.35, 6)))
    m.two(few(bolt((x, hw, -.030), (0, 1, 0), .010) for x in (x0 + .05, x0 + L * .5, x0 + L * .5 + .06)))
    signs(m, [(f"FR {v.count}", .060 if not wide else .070, (x0 + L * (.46 if not wide else .22), s * (hw - .002), .076), (0, s, 0)) for s in (1, -1)])


def gate(m, x, y, r, top, mid):
    """The way in at the rear: a frame of tube that swings inwards, hinged at the left post, a latch at the right one."""
    g, z0 = y - .052, .19
    if m.light:
        m.add(tube("GATE", "body", [(x, -y, top), (x, y, top)], r, 6), tube("GATE", "body", [(x, -y, mid), (x, y, mid)], r, 6))
        return
    m.add(tube("GATE", "body", bent([(x, 0, z0), (x, g, z0), (x, g, top - .012), (x, -g, top - .012), (x, -g, z0), (x, 0, z0)], .045, 6 if m.close else 3), .0145, 12 if m.close else 7))
    m.add(tube("GATE", "body", [(x, -g, mid), (x, g, mid)], .0135, 12 if m.close else 7))
    for z in (.32, .95):
        m.add(rbox("GATE HINGE", "zinc", (.030, .052, .034), (x, y - .026, z), .003, 1))
    m.add(rbox("GATE LATCH", "zinc", (.018, .066, .040), (x, -y + .030, .86), .003, 1), few(tube("GATE LATCH", "gasred", [(x + .012, -y + .050, .86), (x + .050, -y + .050, .875)], .008, 10)))


def bow(m, x, y, w, z1, mat="body"):
    """The bracket of the control box: a bent bow at each side of it, from the top rail down and round."""
    pts = [(x + .135, z1), (x + .135, z1 - .11), (x + .045, z1 - .235), (x - .105, z1 - .235), (x - .150, z1 - .180), (x - .150, z1 - .085), (x - .070, z1)]
    for s in (1, -1):
        c = [(px, y + s * w / 2, pz) for px, pz in pts]
        m.add(tube("BOX BOW", mat, bent(c, .025, 4 if m.close else 2), .010, 10 if m.close else 6))
    m.add(rbox("BOX BOW", mat, (.20, w - .012, .006), (x - .030, y, z1 - .222), .001, 1))


@drawn("arm", limits=OUT_MOST)
def deck_out(m, v):
    """The end that slides out over the floor, its railing inside the platform's: 0 = the middle of the platform's front edge at the floor."""
    hw, wide = v.wide / 2, v.wide > 1.0
    L = v.ahead + C.TAIL
    x1, y, r, top, mid, zf = .008, hw - .078, .0165, P.HIGH - .004, P.MID, .030
    P.tread(m, -L, -.004, -y - .022, y + .022, zf)
    Q.sheets(m, y + .026, v.ahead, .0235, P.TOE - .012)
    panel = rounded([(-hw + .012, .055), (-hw + .040, .022), (hw - .040, .022), (hw - .012, .055), (hw - .012, .175), (-hw + .012, .175)], .008, 3)
    m.add(slab("FRONT TOE PLATE", "body", panel, FRONT, .001, x1, .002))
    m.box(-.01, x1, hw, .02, .17)
    xp = -.012
    rail = [(-L + .03, y), (xp, y), (xp, -y), (-L + .03, -y)]
    P.railing(m, rail, zf - .01, [(-L + .03, y), (-L + .03, -y)], high=top - zf + .01, mid=mid - zf + .01, bend=.055, r=r, feet=False)
    ups = [y - .010, .100 if not wide else .19]
    for q in ups:
        m.two(tube("RAILING", "body", [(xp, q, .03), (xp, q, top)], r * .95, 12 if m.close else 7))
    if wide and m.near:                                                # a sheet closes the front up to the middle rail
        m.add(slab("FRONT PANEL", "body", rounded([(-y + .02, .17), (y - .02, .17), (y - .02, mid - .02), (-y + .02, mid - .02)], .012, 3), FRONT, xp + .012, xp + .016, .0008))
    if m.light:
        m.add(rbox("CONTROL BOX", "plastic", (.16, .20, .14), (-.13, -y + .17, .96), 0, 0))
        return
    m.two(few(p for q in (ups[1], y - .010) for z in (.060, .130) for p in bolt((x1, q, z), (1, 0, 0), .010)))
    by = -y + .165
    bow(m, -.150, by, .235, top)
    P.control_box(m, (-.175, by, top - .216), 0.0, .185, .185, .105, 1, guard="", feet=False, pendant=True)
    lead(m, v, (-.066, by - .030), (-.0825, top - .185), top - .195, zf, .026)
    # the papers' box, the plate with the load, on the front railing
    m.add(rbox("PAPER BOX BRACKET", "body", (.005, 2 * ups[1] + .05, .030), (xp - .017, 0, z), .001, 1) for z in (.70, .86))
    m.add(rbox("PAPER BOX", "trim", (.046, .250, .295), (-.055, .02, .7675), .010, 3), rbox("PAPER BOX LID", "trim", (.052, .262, .028), (-.056, .02, .925), .006, 2), few(rbox("PAPER BOX CLIP", "plastic", (.006, .030, .036), (-.083, .02, .905), .002, 1)))
    P.paper_mark(m, (-.0781, .02, .775), (-1, 0, 0))
    signs(m, [("load", .085, (x1 + .0002, .0, .100), (1, 0, 0)), ("warn", .055, (x1 + .0002, -.16 if not wide else -.32, .100), (1, 0, 0))])
    badge(m, (x1 + .0002, .165 if not wide else .32, .100), (1, 0, 0), .055)
    P.anchor(m, (-.42, -(y - .070), zf + .001), (1, 0, 0), back=.0045)           # (on the right: the cable's loop runs under the left)
    P.hook_mark(m, (-.42, -(y + .0228), .085), (0, 1, 0))
    Q.lock(m, v.ahead, -lock_y(y), zf)


def lead(m, v, at, box, z, zf, sheet):
    """The cable at the end that slides: out of the box's front (``box`` = x, z), curled down to the floor at ``at`` (x, y), under the floor in its tray to where the loop hangs on."""
    _over, yo, _yi, _rr, _L, _ahead, _yt, t, _back = v.sizes
    x, y = at
    m.add(tube("CABLE GLAND", "black", [(box[0] - .002, y, box[1]), (box[0] + .010, y, box[1])], .008, 12 if m.close else 7), tube("CABLE", "hose", bent([(box[0], y, box[1]), (x, y, box[1]), (x, y, z - .006)], .012, 4), .0042, 7))
    C.coil(m, (x, y, z), (x, y, zf + .024))
    C.tray_under(m, C.lane(yo, t), v.ahead, zf, sheet=zf - sheet, to=(x, y))


BODY = ("wheelbase", "width", "tyre_r", "tyre_w", "rear", "nose", "under", "arm", "arm_wide", "face", "clear", "n", "look")
MODULES = (Body("scissor_tub", "Tub with a tray at each side", tub, budget=BODY_MOST, asks=BODY),
           Run("scissor_run", "Four solid wheels, the front ones on yokes", None, asks=runs.ROWS, wheels=runs.four, steers=("front",), angle={"front": 76.0}, wheel="scissor_wheel", beam=False),
           Shape("scissor_wheel", "Solid wheel", wheel, budget=(7600, 1500, 100), asks=("tyre_r", "tyre_w")), Shape("scissor_yoke", "Front wheel's yoke", yoke, budget=(5200, 900, 60), asks=("r", "wide", "high", "look", "ahead", "over"), version=2), Shape("scissor_guard", "Pothole plates", guard, budget=(1400, 500, 24), asks=("long", "back", "wide", "up")),
           Shape("scissor_deck", "Platform", deck, version=2, budget=DECK_MOST, asks=("long", "wide", "sizes", "count", "ahead")), Shape("scissor_deck_out", "Platform's end", deck_out, version=2, budget=OUT_MOST, asks=("wide", "ahead", "sizes")))
