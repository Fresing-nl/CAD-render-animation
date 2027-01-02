"""Scissor lifts for rough ground (task 0891d): 10, 13 and 16 m, a diesel between lugged wheels, four legs that push down and lift the machine off them, a wide
platform that slides out at both ends.

Measured from the maker's side and front drawings (``tasks/0891/REF-scissors.md``): a black frame with two tall trays between the wheels, engine right, tanks left,
a ladder in front of the left one; the scissor and the legs in the machine's colour; the radiator's hood upright between the arms at the rear.
"""
from __future__ import annotations

import numpy as np

from . import _lift as D
from . import _people as P
from . import _scissor_fit as Q
from . import runs
from . import scissor_cable as C
from ._kit import Arm, Body, Legs, Move, Node, Put, Ram, Rig, Run, Shape
from ._lift import FRONT, K, SIDE, TOP, bolt, circle, drawn, few, rbox, rounded, signs, slab, tube
from ._people import revolve
from .scissor_electric import BODY, BOTH, OUTR, bow, chassis_fit, eyes, lead, lock_y, pocket, rails_far, under_floor
from .scissor_old import bar, side_rail
from .scissors import DECK, DECK_REAR, HOW, LIFT, geo, low, rig as scissor_rig, work, yokes

BODY_MOST, SQ = (34000, 9500, 850), .038
FLIP = np.diag([-1.0, -1.0, 1.0])


@drawn("body", limits=BODY_MOST)
def frame(m, v):
    g, n, wb = geo(v), dict(v.n), v.wheelbase
    x1, x0, zu, zt, za, deep = v.nose + .070, v.rear, v.under, n["rim"], n["apron"], n["deep_z"]
    blk = "blackpaint"
    h = g.y_low + .045
    pk = pocket(g, 2 * h + .010, deep)
    q = [p for p in pk[: len(pk) // 2] if p[1] < zt] + [(h - .010, zt - .002), (h, zt - .002), (h, za), (g.yi - g.t / 2 + .016, za), (g.yi - g.t / 2 + .016, deep - .006), (g.yi - g.t / 2 - .02, deep - .014)]
    m.add(slab("CHASSIS", blk, [*q, *((-y, z) for y, z in q[::-1])], FRONT, x0, x1, 0))
    lip = g.yo + g.t / 2 + .013
    m.two(slab("CHASSIS RAIL", blk, [(h - .004, zt - .012), (lip, zt - .012), (lip, zt), (h + .012, zt), (h + .012, za), (h - .002, za)][::-1], FRONT, x0, x1, 0))
    m.box(x0, x1, h, za, zt)
    m.add(rbox("CHASSIS", blk, (wb - 1.10, .74, za - zu + .01), (-wb / 2, 0, (za + zu) / 2), .006, 1 if m.near else 0))
    zh = v.tyre_r * .985
    for x in (0.0, -wb):                                               # the axles hang on the frame, the front one on a pin along it so that it can swing
        m.add(rbox("AXLE PIVOT", blk, (.26, .30, .055), (x, 0, za - .010), .010, 1 if m.near else 0))
    m.two(rbox("AXLE EAR", "castiron", (.140, .055, .072), (-.118, .200, zh - .074), .006, 1 if m.near else 0), rbox("AXLE EAR", "castiron", (.060, .055, .012), (-.160, .200, zh - .1035), .002, 1 if m.near else 0),
          few(revolve("AXLE EAR PIN", "zinc", [(0, -.060), (.016, -.060), (.016, -.0505), (.0095, -.0505), (.0095, .004), (0, .004)], 18 if m.close else 9, "z").moved(t=(-.160, .200, zh - .109))))
    for s in BOTH:
        m.add(slab("CHASSIS EAR", blk, rounded([(g.xf - .15, g.z0 - g.deep / 2 - .02), (g.xf + .085, g.z0 - g.deep / 2 - .02), (g.xf + .070, g.z0 + .072), (g.xf - .070, g.z0 + .072)], [.004, .004, .06, .06], 5), SIDE, *sorted((s * (g.yo - .022), s * (g.yo + .022))), .003))
    chassis_fit(m, g, blk, deep)
    trays(m, v, g, n, h, zu)
    hood(m, v, g, x0, zu)
    if m.light:
        return
    # the steps of the frame's ends: the batteries' box in front, the plate with the machine's name
    m.add(rbox("BATTERY BOX", blk, (.10, .62, .20), (x1 + .040, 0, za + .075), .012, 2), few(rbox("BOX STRAP", "zinc", (.004, .030, .215), (x1 + .0925, y, za + .075), .001, 0) for y in (-.19, .19)))
    signs(m, [("warn", .07, (x1 + .090, .0, za + .10), (1, 0, 0))])


def trays(m, v, g, n, h, zu):
    """The two trays that swing out: engine on the right, tanks and valves on the left, the ladder in front of the left one."""
    blk, W, wb = "blackpaint", v.width, v.wheelbase
    c = -wb / 2 + .19
    xa, xb = c + .667, c - .667
    y0, y1, z0, z1 = h + .020, W / 2 - .195, zu + .002, 1.31
    for s in BOTH:
        ym = s * (y0 + y1) / 2
        m.add(rbox("TRAY", blk, (xa - xb, y1 - y0, z1 - z0 - .03), (c, ym, (z1 + z0 + .03) / 2), .020, (3 if m.close else 2) if m.near else 0), rbox("TRAY FLOOR", blk, (xa - xb - .06, y1 - y0 + .02, .050), (c, ym - s * .012, z0 + .025), .004, 1 if m.near else 0),
              rbox("TRAY HINGE", blk, (.09, .10, .16), (xa - .10, s * (h + .010), zu + .22), .006, 1 if m.near else 0))
        m.box(xb, xa, (y1 - y0) / 2, z0, z1, ym)
        if m.light:
            continue
        for a, b, k in ((c + .205, xa - .020, 1), (xb + .020, c - .205, -1)):       # a door on each side of the ladder, hinged at the outer edge
            o = rounded([(a, z0 + .075), (b, z0 + .075), (b, z1 - .045), (a, z1 - .045)], .030, 5)
            m.add(D.cover("TRAY DOOR", blk, o, y1, s, .010, .004))
            xh = b if k > 0 else a
            m.add(few(K.hinge((xh, s * (y1 + .010), z), (0, 0, 1), (0, s, 0), .080, .008, .030, blk) for z in (z0 + .20, z1 - .20)))
            xl = (a + .060) if k > 0 else (b - .060)
            m.add(slab("LATCH", "black", rounded([(xl - .036, .80), (xl + .036, .80), (xl + .036, .92), (xl - .036, .92)], .010, 4), SIDE, *sorted((s * (y1 + .008), s * (y1 + .015))), .002), rbox("LATCH", "zinc", (.026, .008, .080), (xl, s * (y1 + .017), .86), .003, 1))
        m.add(slab("TRAY LIP", blk, rounded([(xb + .01, z1 - .026), (xa - .01, z1 - .026), (xa - .01, z1 - .016), (xb + .01, z1 - .016)], .003, 1), SIDE, *sorted((s * (y1 - .01), s * (y1 + .008))), .002))
        P.fleet_plate(m, ((c + .205 + xa) / 2 - .010, s * (y1 + .0110), 1.10), (0, s, 0), f"FR {round(n['lift'] * 3.2808)}", .260, .160)
        signs(m, [("warn", .085, ((xb + c - .205) / 2, s * (y1 + .0105), 1.155), (0, s, 0)), ("load", .075, ((c + .205 + xa) / 2 + .02, s * (y1 + .0105), .56), (0, s, 0))])
    if m.near:
        yr = -(y1 + .0105)
        m.add(D.vents(((xb + c - .205) / 2, yr, .76), (0, -1, 0), (1, 0, 0), .33, .42, 11, "black"), D.vents(((c + .205 + xa) / 2 + .03, yr, .80), (0, -1, 0), (1, 0, 0), .20, .17, 6, "black"))
        # the ground controls between the engine's doors; its exhaust comes out behind
        P.service_panel(m, (c, -(y1 + .0005), 1.06), (0, -1, 0), .30, .20)
        m.add(tube("EXHAUST", "worn", D.bent([(xb + .03, -(y1 - .11), 1.16), (xb - .055, -(y1 - .11), 1.16), (xb - .085, -(y1 - .11), 1.06)], .04, 5), .027, 18 if m.close else 9), few(tube("EXHAUST", "dark", [(xb - .0835, -(y1 - .11), 1.066), (xb - .0862, -(y1 - .11), 1.0565)], .023, 14)))
        yl = y1 + .0105
        m.add(revolve("TANK CAP", "black", [(0, .030), (.040, .030), (.046, .024), (.046, 0), (0, 0)], 26, "z").moved(OUTR, ((xb + c - .205) / 2 + .02, yl, .98)), rbox("TANK GAUGE", "signal", (.030, .008, .22), ((xb + c - .205) / 2 + .02, yl, .74), .004, 1), few(rbox("TANK GAUGE", "white", (.012, .010, .19), ((xb + c - .205) / 2 + .02, yl, .74), .003, 1)))
    # the ladder: two folded sides, treads, tall enough to hold on to from the platform
    xl, yl, zl = .184, y1 + .012, 1.73
    side = [(yl - .004, zu + .02), (yl + .090, zu + .02), (yl + .105, zu + .06), (yl + .105, zl - .06), (yl + .070, zl), (yl + .035, zl), (yl + .035, z1 + .05), (yl - .004, z1 - .02)]
    for s in BOTH:
        a = c + s * xl
        m.add(slab("LADDER SIDE", "body", rounded(side, [.004, .012, .02, .04, .03, .02, .03, .01], 4), FRONT, *sorted((a, a - s * .007)), .002, holes=[rounded([(yl + .050, zl - .20), (yl + .085, zl - .20), (yl + .085, zl - .06), (yl + .050, zl - .06)], .015, 4)] if m.near else []))
    for k, z in enumerate(np.arange(zu + .085, zl - .18, .258)):
        m.add(rbox("STEP", "galv", (2 * xl - .012, .085 if z < z1 else .055, .006), (c, yl + (.055 if z < z1 else .070), z), .001, 1 if m.near else 0), rbox("STEP", "body", (2 * xl - .012, .006, .045), (c, yl + .099, z - .016), .002, 1 if m.near else 0))
        m.add(few(rbox("STEP RIB", "galv", (2 * xl - .04, .006, .003), (c, yl + d, z + .004), 0, 0) for d in ((.025, .055, .080) if z < z1 else ())))
        if z > zl - .18 - 2 * .258:                                    # the two upper treads: an edge with teeth, bright where the boots go, mud at the back
            teeth = [q for i in range(12) for q in ((-xl + .020 + i * .0275, .055), (-xl + .020 + i * .0275 + .0137, .062))]
            zz, y0 = z + .003, yl + (.0425 if z < z1 else .044)
            m.add(slab("STEP NOSING", "galv", [(c + a, y0 + b) for a, b in [(-xl + .020, 0), (xl - .020, 0), *teeth[::-1]]], TOP, zz, zz + .005, 0), rbox("STEP NOSING", "galv", (2 * xl - .040, .004, .022), (c, y0 + .056, zz - .008), .001, 0),
                  few([rbox("NOSING WEAR", "worn", (.17, .034, .0008), (c, y0 + .034, zz + .0052), 0, 0), rbox("NOSING MUD", "earth", (2 * xl - .050, .010, .004), (c, y0 + .001, zz + .003), .002, 1), *(bolt((c + q, y0 + .012, zz + .005), (0, 0, 1), .008, washer=False) for q in (-xl + .045, xl - .045))]))
    for s in BOTH:                                                     # a bent tube on each side goes on over the threshold: something to hold while one steps across
        x = c + s * (xl + .017)
        m.add(tube("LADDER HANDLE", "signal", D.bent([(x, yl + .088, zl - .26), (x, yl + .088, zl + .25), (x, yl + .022, zl + .25), (x, yl + .022, zl - .22)], .032, 6 if m.close else 3), .016, 14 if m.close else 7),
              few([bolt((x + s * .016, yl + b, z), (s, 0, 0), .010) for b, z in ((.088, zl - .10), (.088, zl - .22), (.022, zl - .18))]))
    m.box(c - xl, c + xl, .05, zu, zl, yl + .05)


def hood(m, v, g, x0, zu):
    """The radiator's hood at the rear, upright between the arms: two pressed panels, a round cap."""
    blk = "blackpaint"
    a, b, w = x0 - .030, x0 + .128, min(.330, C.past_bar(g.room, g.t) - C.thick(g.t) - .012)
    z0, z1 = zu + .121, 1.41
    o = rounded([(-w - .045, z0), (w + .045, z0), (w, z0 + .50), (w, z1), (-w, z1), (-w, z0 + .50)], [.02, .02, .10, .035, .035, .10], 6)
    m.add(slab("HOOD", blk, o, FRONT, a, b, .016 if m.near else 0, seg=4 if m.close else 2) if m.near else rbox("HOOD", blk, (b - a, 2 * w, z1 - z0), ((a + b) / 2, 0, (z0 + z1) / 2), 0, 0))
    m.box(a, b, w, z0, z1)
    if m.light:
        return
    B = np.array([[0., 0, -1], [-1, 0, 0], [0, 1, 0]])                 # drawn as one sees it from behind
    for s in BOTH:
        p = rounded([(s * w * .52 - w * .40, z0 + .20), (s * w * .52 + w * .40, z0 + .20), (s * w * .52 + w * .40, z1 - .21), (s * w * .52 - w * .40, z1 - .21)], .030, 6)
        m.add(slab("HOOD PANEL", blk, p, B, -a - .002, -a + .006, .004), few(rbox("HOOD HOLDER", "zinc", (.010, .020, .055), (a - .004, s * (w - .022), z), .003, 1) for z in (z0 + .30, z1 - .28)))
        m.add(few(D.vents((a - .0065, s * w * .52, z0 + .42), (-1, 0, 0), (0, 1, 0), w * .62, .30, 9, "black")))
    m.add(revolve("HOOD CAP", "black", [(0, .022), (.026, .022), (.030, .016), (.030, 0), (0, 0)], 22, "z").moved([[0, 0, -1], [0, 1, 0], [1, 0, 0]], (a, w * .28, z1 - .10)))
    D.badge(m, (a, -w * .32, z1 - .10), (-1, 0, 0), .070)


# --------------------------------------------------------------------------------------------- wheels
@drawn("wheel", limits=(8000, 1500, 110))
def wheel(m, v):
    """The left wheel: a tyre filled with foam, heavy slanted lugs, a white disc with eight bolts."""
    R, w = v.tyre_r, v.tyre_w
    rim, h = R * .56, w / 2
    lug = [(.52, 1.00), (.34, .68), (.10, .34), (-.24, -.04), (.12, -.04), (.60, .42), (.90, 1.00)]
    other = [(u + .5, -y) for u, y in lug[::-1]]
    if m.close:
        m.add(K.tyre(R, w, rim, [(lug, 0), (other, 0)], 17, R * .062, crown=.09, n=40))
    elif m.near:
        t = K.tyre(R, w, rim, [([(.40, .92), (-.10, .0), (.30, .0), (.80, .92)], 0), ([(1.30, -.92), (.80, .0), (.40, .0), (.90, -.92)], 0)], 15, R * .062, crown=.09, n=28)
        m.add(t)
    else:
        m.add(revolve("TYRE", "solid_rubber", [(rim, -h * .9), (R * .93, -h), (R, -h * .7), (R, h * .7), (R * .93, h), (rim, h * .9), (rim, h * .3), (0, h * .3)], 14, angle=50))
        return
    q = rim
    m.add(K.turned("RIM", "white", [(q - .004, -h * .84), (q + .004, h * .82), (q + .010, h * .90), (q + .002, h * .94), (q - .010, h * .88), (q - .016, h * .70), (q - .024, h * .52), (q - .045, h * .42), (q * .52, h * .36), (q * .48, h * .30), (.010, h * .30), (.010, h * .18), (q * .8, h * .18), (q - .02, -h * .84)], 56, 32))
    m.add(K.turned("HUB", "castiron", [(0, h * .66), (R * .105, h * .66), (R * .120, h * .60), (R * .125, h * .42), (R * .16, h * .40), (R * .16, h * .28), (0, h * .28)], 30, 32))
    m.add(few(K.around(bolt((q * .66, h * .375, 0), (0, 1, 0), .018), 8)), few(K.around(bolt((R * .075, h * .66, 0), (0, 1, 0), .010, washer=False), 3)))
    if m.close:
        m.add(K.turned("FOAM PLUG", "rubber", [(0, .004), (.012, .004), (.014, 0), (0, 0)], 12, 32).moved(t=(q * .84, h * .455, 0)))


@drawn("axle", limits=(1300, 420, 30))
def knuckle(m, v):
    """What the left front wheel turns on: a fork over the king pin's sleeve inside its rim, its web on the wheel's hub (``wide``), and the arm its cylinder pushes; 0 = the wheel's middle."""
    if v.long <= 0:                                                   # the sleeve, on the axle's end
        m.add(revolve("KING PIN SLEEVE", "castiron", [(0, -.0775), (v.wide * .6, -.0775), (v.wide * .6, .0775), (0, .0775)], 18 if m.close else 8, "z"))
        return
    b = 1 if m.near else 0
    m.add(rbox("STEER YOKE", "castiron", (.10, .010, .1935), (0, v.wide - .005, -.00175), .002 * b, b), rbox("STEER YOKE", "castiron", (.10, v.wide + .035, .016), (0, (v.wide - .035) / 2, .087), .003 * b, b),
          rbox("STEER YOKE", "castiron", (.10, v.wide + .035, .0195), (0, (v.wide - .035) / 2, -.08875), .003 * b, b))
    if m.near:
        m.add(revolve("KING PIN CAP", "castiron", [(0, .095), (v.wide * .7, .095), (v.wide * .7, .103), (0, .105)], 18 if m.close else 9, "z"))
    o = rounded([(-.195, -v.long - .030), (-.125, -v.long - .030), (.045, -v.long + .075), (.045, .010), (-.045, .010), (-.045, -v.long + .130)], .015, 4 if m.near else 1)
    m.add(*(slab("STEER EAR", "castiron", o, TOP, z, z + .012, .003 if m.near else 0) for z in (-.1715, -.1105)))                      # a fork over the cylinder's eye
    m.add(rbox("STEER EAR", "castiron", (.08, .060, .049), (0, -.030, -.135), .004 * b, b))
    if m.near:
        m.add(revolve("STEER EAR PIN", "zinc", [(0, -.1755), (.0095, -.1755), (.0095, -.0985), (.015, -.0985), (.015, -.092), (0, -.092)], 18 if m.close else 9, "z").moved(t=(-.160, -v.long, 0)))


# --------------------------------------------------------------------------------------------- legs
RISE, REST = .150, .33                   # metres the machine is lifted off its wheels; how high its feet hang when they are up


def leg_rig(v, base) -> Rig:
    nodes, puts, marks = [], [], []
    y = round(v.width / 2 - .180, 4)

    def down(p, at):
        t = p["legs"] / 100
        return REST * min(1.0, t / .7) + RISE * max(0.0, (t - .7) / .3)
    for k in range(2):
        f, e, end = 1 if k == 0 else -1, "front" if k == 0 else "rear", v.nose + .070 if k == 0 else v.rear
        x = round(end + f * .185, 4)
        puts.append(Put("scissor_leg_beam", {"long": round(abs(x - end) + .02, 4), "wide": round(y - .10, 4), "side": f}, base, (x, 0.0, 0.0), "leg"))
        for s, t in ((1, "left"), (-1, "right")):
            i = f"{e[0]}{t[0]}"
            puts.append(Put("scissor_leg_box", {"side": f, "long": round(y - .640, 4)}, base, (x, s * y, 0.0), "leg", (1, s)))
            nodes.append(Node(f"leg_{i}", f"Leg, {e} {t}", base, (x, s * y, REST), "slide", down, (0.0, 0.0, -1.0)))
            puts.append(Put("scissor_leg_foot", {"high": .92}, f"leg_{i}", (x, s * y, REST), "leg", (1, s)))
            marks.append((base, (x + f * .310, s * y, .5)))
    return Rig([Move("legs", "Legs down", 0.0, 100.0, "%", 5.0)], nodes, puts, marks=marks)


@drawn("leg", limits=(5000, 1200, 110))
def leg_box(m, v):
    """The left leg's housing, 0 = its cylinder's line on the road: a box of plate with a foot towards the frame, an ear outside to tie the machine down."""
    f, inn = v.side, -v.long
    front = [(.115, .36), (.115, 1.385), (.030, 1.385), (-.112, 1.270), (-.112, .86), (inn + .10, .605), (inn, .600), (inn, .395), (-.105, .36)]
    o = rounded(front, [.01, .012, .02, .02, .06, .04, .01, .02, .05], 4) if m.near else front
    m.add(*(slab("LEG PLATE", "body", o, FRONT, a, a + .012, .003) for a in (-.120, .108)))
    m.add(rbox("LEG BOX", "body", (.218, .016, 1.02), (0, .100, .875), .003, 1 if m.near else 0), rbox("LEG BOX", "body", (.218, .012, .42), (0, -.104, 1.060), .003, 1 if m.near else 0))
    m.box(-.12, .12, .115, .36, 1.385)
    if m.light:
        return
    m.add(tube("LEG CYLINDER", "blackpaint", [(0, 0, .43), (0, 0, 1.36)], .058, 28 if m.close else 14), rbox("LEG CAP", "body", (.216, .21, .012), (0, 0, 1.372), .003, 1), revolve("LEG CAP", "zinc", [(0, .030), (.050, .030), (.056, .022), (.056, 0), (0, 0)], 26 if m.close else 14, "z").moved(t=(0, 0, 1.378)),
          rbox("LEG GUIDE", "body", (.216, .20, .014), (0, 0, .45), .003, 1))
    ear = [(f * .118, .345), (f * .118, .600), (f * .200, .600), (f * .305, .490), (f * .305, .420), (f * .235, .345)]
    hole = [(f * .165, .430), (f * .215, .400), (f * .255, .450), (f * .205, .530), (f * .165, .520)]
    m.add(slab("LEG EAR", "body", rounded(ear, [.004, .004, .04, .04, .04, .03], 5), SIDE, .020, .036, .003, holes=[rounded(hole, .022, 4)]))
    m.add(few([bolt((f * .121, y, z), (f, 0, 0), .014) for y, z in ((-.080, .80), (.085, .80), (.085, 1.10), (.085, .50), (inn + .06, .53), (inn + .06, .45), (-.080, 1.22))]))
    signs(m, [("warn", .070, (f * .1202, .0, 1.03), (f, 0, 0)), ("hook", .055, (f * .1202, -.02, .60), (f, 0, 0))])


@drawn("leg", limits=(1600, 500, 60))
def leg_beam(m, v):
    """The beam across the machine between two legs, with its brackets to the frame; 0 = the road under it."""
    f, w = v.side, v.wide
    m.add(rbox("LEG BEAM", "body", (.150, 2 * w, .150), (0, 0, .455), .012, 2 if m.near else 0))
    m.two(rbox("LEG BRACKET", "blackpaint", (v.long, .10, .135), (-f * v.long / 2, .42, .462), .006, 1 if m.near else 0))
    m.box(-.075, .075, w, .38, .53)
    m.add(few([bolt((f * .0755, s * .40 + d, z), (f, 0, 0), .014) for s in BOTH for d in (-.03, .03) for z in (.42, .49)]))


@drawn("leg", limits=(1600, 500, 40))
def leg_foot(m, v):
    """A foot on its rod, 0 = its underside."""
    n = 30 if m.close else 14 if m.near else 8
    m.add(revolve("LEG FOOT", "galv", [(0, 0), (.128, 0), (.134, .008), (.130, .016), (.070, .044), (.044, .060), (.040, .072), (0, .072)], n, "z"), tube("LEG ROD", "chrome", [(0, 0, .060), (0, 0, v.high)], .034, n))
    m.box(-.13, .13, .13, 0, .06)


# --------------------------------------------------------------------------------------------- the platform
@drawn("arm", limits=(20000, 4600, 300))
def deck(m, v):
    """The platform, 0 = the middle of its front edge at the floor: railing of square tube, a gate over the ladder on the left."""
    L, hw = v.long, v.wide / 2
    x0, top, mid = -L, P.HIGH, P.MID
    under_floor(m, v, hw, x0, 0.0)
    P.tread(m, x0 + .004, -.004, -hw + .012, hw - .012, 0.0, pitch=.075)
    m.box(x0, 0, hw, -.15, .16)
    rails_far(m, x0, 0, hw)
    y, g0, g1 = hw - .006 - SQ / 2, -1.500, -2.090
    left, right = [(x0 + SQ / 2, g1), (g0, -SQ / 2)], [(x0 + SQ / 2, -SQ / 2)]
    for s, runs_ in ((1, left), (-1, right)):
        for a, b in runs_:
            n0 = len(m.parts)
            posts = [a, b] if s > 0 else [a, a + (b - a) * .335, a + (b - a) * .665, b]
            side_rail(m, a - SQ / 2, b + SQ / 2, y, posts, top, mid, .010, SQ)
            m.add(slab("TOE BOARD", "body", [(hw - .005, 0), (hw - .005, .152), (hw, .152), (hw, 0)][::-1], FRONT, a - SQ / 2, b + SQ / 2, 0))
            if m.near:
                for x in posts:                                        # the railing folds down on these
                    m.add(rbox("RAIL SOCKET", "body", (SQ + .016, SQ + .012, .16), (x, y, .30), .003, 1), few([bolt((x, hw, z), (0, 1, 0), .012) for z in (.255, .345)]))
            if s < 0:
                m.parts[n0:] = [p.mirrored() for p in m.parts[n0:]]
    # the gate, its latch plate at half height
    a, b = g1 + .050, g0 - .050
    for z in (top - SQ / 2, .085):
        bar(m, (a, y, z), (b, y, z), SQ, "GATE")
    for x in (a, b):
        bar(m, (x, y, .085 - SQ / 2), (x, y, top), SQ, "GATE")
    m.add(rbox("GATE", "body", (b - a + .10, .020, .105), ((a + b) / 2, y, mid), .004, 1 if m.near else 0))
    corner = [(-.05, -.165), (.050, -.165), (.090, -.125), (.090, -.075), (.040, -.060), (-.05, -.035)]
    for xe, f in ((0.0, 1), (x0, -1)):
        m.two(slab("DECK CORNER", "body", rounded([(xe + f * x, z) for x, z in corner], [.002, .03, .02, .02, .02, .002], 4) if m.near else [(xe + f * x, z) for x, z in corner], SIDE, hw - .030, hw - .0095, .003, holes=[circle(xe + f * .050, -.112, .022, 18)] if m.near else []))
    if m.light:
        return
    m.add(few(p for z in (.32, .92) for p in [rbox("GATE HINGE", "zinc", (.055, .030, .040), (a - .025, y, z), .003, 1)]), rbox("GATE LATCH", "black", (.062, .010, .062), (b - .06, y + .014, mid), .010, 2), few(rbox("GATE LATCH", "zinc", (.030, .008, .012), (b - .060, y + .022, mid), .002, 1)))
    Q.ways_fixed(m, hw - .096 + .029, .150, .030)
    n0 = len(m.parts)
    Q.ways_fixed(m, hw - .096 + .029, .150, .030)                      # the same at the rear end
    m.parts[n0:] = [p.moved(FLIP, (x0, 0, 0)) for p in m.parts[n0:]]
    at = [(-1.820, -(y - .115)), (-2.300, -(y - .115)), (-2.300, y - .115)]
    eyes(m, at)
    for x, q in at:
        P.hook_mark(m, (x, np.copysign(hw - .0052, q), .085), (0, -np.copysign(1, q), 0))
    m.add(rbox("SOCKET BOX", "greypaint", (.12, .070, .15), (g1 - .078, y - .010, .40), .006, 2), few(revolve("SOCKET", "plastic", [(0, .024), (.024, .024), (.028, .018), (.028, 0), (0, 0)], 20, "z").moved(OUTR, (g1 - .078, y + .022, .40))))
    m.two(few(bolt((x, hw, -.045), (0, 1, 0), .012) for x in np.linspace(x0 + .12, -.12, 7)))
    signs(m, [(f"FR {v.count}", .095, (-.80, s * hw, .076), (0, s, 0)) for s in BOTH] + [("load", .090, (x0 + .75, s * hw, .076), (0, s, 0)) for s in BOTH])


@drawn("arm", limits=(20000, 4000, 240))
def deck_out(m, v):
    """An end that slides out, 0 = the middle of the platform's front edge at the floor; ``part`` 2 = the rear one, turned round."""
    hw, L, zf = v.wide / 2, v.ahead + C.TAIL, .034
    y = hw - .096
    back = -(v.ahead - .055)
    top, mid = P.HIGH - .001, P.MID
    P.tread(m, -L, -.004, -y - .024, y + .024, zf, pitch=.075)
    Q.sheets(m, y + .029, v.ahead, .0265, .150, .005)
    face = [(-hw + .13, -.070), (hw - .13, -.070), (hw - .012, .035), (hw - .012, .215), (-hw + .012, .215), (-hw + .012, .035)]
    m.add(slab("FRONT TOE PLATE", "body", rounded(face, [.03, .03, .03, .02, .02, .03], 5) if m.near else face, FRONT, .002, .012, .003))
    m.box(-.01, .012, hw, -.07, .215)
    xp = -.010 - SQ / 2
    n0 = len(m.parts)
    side_rail(m, back - SQ / 2, xp + SQ / 2, y - .001, [back, (back + xp) / 2, xp], top - SQ, mid - SQ, .030, SQ * .92)
    m.parts += [p.mirrored() for p in m.parts[n0:]]
    for z in (top - SQ * 1.46, mid - SQ):
        bar(m, (xp, -y, z), (xp, y, z), SQ * .90)
    for q in (.345, -.345):
        bar(m, (xp, q, .034), (xp, q, top - SQ), SQ * .90)
    if m.near:                                                         # the sheet in the front railing
        m.add(slab("FRONT PANEL", "body", rounded([(-.345, mid - .02), (.345, mid - .02), (.345, top - .06), (-.345, top - .06)], .010, 3), FRONT, xp + .018, xp + .023, .001))
        D.badge(m, (xp + .023, 0.0, (mid + top) / 2 - .03), (1, 0, 0), .13) if v.part == 1 else None
        signs(m, [("warn", .085, (.0122, .40, .125), (1, 0, 0)), ("load", .100, (.0122, -.40, .125), (1, 0, 0))])
        m.two(few([bolt((.012, q, .175), (1, 0, 0), .012) for q in (.345, y)]))
        for q in BOTH:
            P.anchor(m, (-.62, q * (y - .080), zf + .001), (1, 0, 0), back=.0045)
            P.hook_mark(m, (-.62, q * (y + .0238), .095), (0, -q, 0))
        Q.lock(m, v.ahead, -lock_y(hw - .078), zf)
    if v.part == 1:
        by = -y + .26
        if m.light:
            m.add(rbox("CONTROL BOX", "plastic", (.20, .30, .17), (-.17, by, .98), 0, 0))
        else:
            bow(m, -.190, by, .355, top - SQ - .01)
            P.control_box(m, (-.215, by, top - SQ - .226), 0.0, .300, .200, .135, 2, guard="", feet=False)
            lead(m, v, (-.092, by - .06), (-.1155, top - SQ - .19), top - SQ - .20, zf, .030)
            m.add(rbox("PAPER BOX BRACKET", "body", (.008, .70, .032), (-.0505, 0, z), .001, 1) for z in (.70, .87))
            m.add(rbox("PAPER BOX", "trim", (.053, .300, .33), (-.0785, .16, .785), .012, 3), rbox("PAPER BOX LID", "trim", (.060, .312, .030), (-.079, .16, .960), .006, 2))
            P.paper_mark(m, (-.1051, .16, .80), (-1, 0, 0))
    if v.part == 2:
        m.parts[:] = [p.moved(FLIP) for p in m.parts]
        m.boxes[:] = [(s, (-c[0], -c[1], c[2])) for s, c in m.boxes]


def rig(v, base) -> Rig:
    """The scissor, and the cylinders that steer the front wheels."""
    own = []
    y, z, _turn = yokes(v, base, own)
    got = scissor_rig(v, base).add(Rig([], own))
    for s, t, i in ((1, "left", "l"), (-1, "right", "r")):
        got.rams.append(Ram(f"steer_{i}", f"Steering cylinder, {t}", (base, (-.160, s * .200, z - .135)), (f"yoke_{i}", (-.160, s * (y - .235), z - .135)), .026, (0.0, 0.0, 1.0)))
        for on, long in ((f"yoke_{i}", .235), (base, 0.0)):
            got.puts.append(Put("scissor_knuckle", {"long": long, "wide": round(v.tyre_w * .14, 4)}, on, (0.0, s * y, z), "axle", (1, s)))
    return got


def poses(v, pose):
    """The tallest goes all the way up only on its legs, as its maker allows it."""
    most = dict(v.n).get("drive_up", 0.0)
    if most and pose.get("legs", 0.0) < 99.0 and low(v, work(v)[0]["pairs"]) + pose["lift"] > most + .05:
        return [(f"Without its legs down this one goes up to {most:g} m: put the legs down first", ("to_lift", "to_legs" if "legs" in pose else "legs"))]
    return []


STANDS = {"half": {"lift": .5, "legs": 1.0}, "up": {"lift": 1.0, "legs": 1.0}, "out": {"lift": .8, "deck": 1.0, "deck_rear": 1.0, "legs": 1.0}}
MODULES = (Arm("scissor_rough", "Scissor, rough ground", None, moves=(LIFT, DECK, DECK_REAR), stands=STANDS, poses=poses, **{**HOW, "version": 1, "rig": rig}), Body("scissor_rough_frame", "Frame with two trays", frame, budget=BODY_MOST, asks=BODY),
           Legs("scissor_legs", "Four legs that push down", None, asks=("width", "legs", "leg_z", "nose", "rear"), room=lambda v: .30, pairs=2, rig=leg_rig, raises=lambda v: (RISE, lambda p: max(0.0, (p["legs"] / 100 - .7) / .3)), moves=(Move("legs", "Legs down", 0.0, 100.0, "%", 5.0),)),
           Run("scissor_rough_run", "Four wheels with lugs", None, asks=runs.ROWS, wheels=runs.four, steers=("front",), angle={"front": 30.0}, wheel="scissor_rough_wheel", hubs=False),
           Shape("scissor_rough_wheel", "Wheel with lugs, white disc", wheel, budget=(8000, 1500, 110), asks=("tyre_r", "tyre_w")), Shape("scissor_knuckle", "Steering arm", knuckle, budget=(1300, 420, 30), asks=("long", "wide")),
           Shape("scissor_leg_box", "Leg's housing", leg_box, budget=(5000, 1200, 110), asks=("side", "long")), Shape("scissor_leg_beam", "Beam between two legs", leg_beam, budget=(1600, 500, 60), asks=("long", "wide", "side")),
           Shape("scissor_leg_foot", "Leg's foot", leg_foot, budget=(1600, 500, 40), asks=("high",)), Shape("scissor_rough_deck", "Platform", deck, version=2, budget=(20000, 4600, 300), asks=("long", "wide", "sizes", "count", "ahead")),
           Shape("scissor_rough_out", "Platform's end", deck_out, version=2, budget=(20000, 4000, 240), asks=("wide", "ahead", "part", "sizes")))
