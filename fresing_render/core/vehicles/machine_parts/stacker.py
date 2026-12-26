"""Stackers (task 0891c): the one that is walked with a tiller, the one that drives itself. A mast between the drive and the load, the forks over two legs with rollers."""
from __future__ import annotations

import numpy as np

from ..machine_arm import Move
from ..machine_frame import Arm, Body, Number
from . import _lift as L
from ._lift import FRONT, SIDE, TOP, arc, circle, drawn, few, rbox, rect, revolve, rounded, shell, slab, soft, tube, turned              # noqa: F401
from .lift_mast import STAGES, Way, height, stand
from .walkie import ASKS, SLOT, buttons, skirt, tiller_marks, tiller_nodes

DEEP, FOOT = .090, .075
RB = .335                                                      # the round of the drive's cover


def mast_back(face, lifts) -> float:
    """x of the back of the mast's outer rails, as ``lift_mast.stand`` puts them."""
    return face - (.03 + .045 * max(.75, (lifts / 3.5) ** .45)) - .040 * SCALE - .018 - DEEP


SCALE = .60


def legs(m, v, x0, x1, half):
    """The cross piece under the mast and the two legs that lie in the forks, their rollers at x = 0."""
    g, w = v.arm_wide / 2, .058
    m.add(slab("STACKER FOOT", "greypaint", rounded([(x0, -half), (x1, -half), (x1, half), (x0, half)], [.004, .03, .03, .004], 4), TOP, .028, .074, .004))
    if m.light:
        m.two(rbox("STACKER LEG", "greypaint", (.05 - x1, 2 * w, .044), ((x1 + .05) / 2, g, .050), 0, 0))
        return
    o = [(x1 - .03, .030), (.040, .030), (.049, .044), (.044, .070), (x1 - .03, .072)]
    r = v.tyre_r + .010
    cut = np.array([(x1 - .03, .030), (-r, .030), (-r, .066), (r, .066), (r, .030), (.044, .030), (.049, .044), (.046, .071), (x1 - .03, .072)])
    m.two(slab("STACKER LEG", "greypaint", cut, SIDE, g - .044, g + .044, .002), slab("STACKER LEG", "greypaint", rounded(o, .006, 2), SIDE, g + .044, g + .053, .002), slab("STACKER LEG", "greypaint", rounded(o, .006, 2), SIDE, g - .053, g - .044, .002),
          few([tube("LEG AXLE", "zinc", [(0, g - .056, v.tyre_r * .985), (0, g + .056, v.tyre_r * .985)], .011, 14)]))


def hood(m, x0, x1, half, z0, h, mat="body"):
    """The battery's cover in front of the mast's back, over the full width."""
    side = soft([(x0, z0), (x1, z0), (x1, h), (x0 + .07, h), (x0, h - .10)], [.008, .008, .02, .05, .08])
    m.add(shell("BATTERY HOOD", mat, [(soft([(x0, -half), (x1, -half), (x1, half), (x0, half)], [.075, .012, .012, .075]), TOP, 0, 3), (side, SIDE, -2, 2)], .024))


@drawn("body")
def walked(m, v):
    W, x, h = v.width / 2 - .004, -v.wheelbase, v.deck
    xm = mast_back(v.face, v.lifts)
    x1 = xm - .066                                            # behind the lifting cylinder's room
    xb = x + .064
    z1, z0 = skirt(v), skirt(v) + SLOT
    low = h - .24
    turn = arc(x, 0, RB, 90, 270, 8 if m.light else 40)
    plan = rounded([(x1, -W), (x1, W), (xb, W), (xb, RB), *turn, (xb, -RB), (xb, -W)], [0, 0, .045, .010, *[0] * len(turn), .010, .045], 6)
    m.add(shell("CHASSIS", "greypaint", [(plan, TOP, .045, z1)], .014, holes=[(circle(x, 0, v.rear_r + .020, 32), TOP, -1, z1 - .024, .006)], tol=2.0))
    m.add(slab("CHASSIS DRUM", "blackpaint", np.concatenate([[(xb + .05, -RB + .055), (xb + .05, RB - .055)], arc(x, 0, RB - .055, 90, 270, 8 if m.light else 36)]), TOP, z1 - .004, z0 + .006, 0))
    legs(m, v, x1 - .02, v.face - .016, min(W, .38))
    hood(m, xb, x1, W - .002, z1 + .004, h)
    side = soft([(x - RB, z0), (xb + .03, z0), (xb + .03, low + .02), (x - .02, low), (x - RB + .05, low - .12), (x - RB, z0 + .14)], [.02, .01, .02, .25, .16, .16])
    m.add(shell("DRIVE COVER", "body", [(np.concatenate([[(xb + .03, -RB + .001), (xb + .03, RB - .001)], arc(x, 0, RB - .001, 90, 270, 8 if m.light else 40)]), TOP, 0, 3), (side, SIDE, -2, 2)], .028))
    if m.near:
        for s in L.BOTH:
            m.add(turned("CASTOR", "poly_black", [(0, -.020), (.045, -.020), (.050, -.015), (.050, .015), (.045, .020), (0, .020)], 30).moved(t=(x + .16, s * (W - .075), .050)),
                  L.seam((xb + .080, s * (W - .003), h - .16), (x1 - .02, s * (W - .003), h - .16), (0, s, 0)))
        m.add(slab("COVER TOP", "plastic", soft([(xb + .080, -W + .05), (x1 - .02, -W + .04), (x1 - .02, W - .04), (xb + .080, W - .05)], .035), TOP, h - .010, h + .008, .005))
        buttons(m, (xb + .080 + x1) / 2 + .01, W - .10, h + .007)
        m.add(L.screen(((xb + .080 + x1) / 2, -.10, h + .026), (-.35, 0, 1), .13, .08), few([slab("CLIP TRAY", "dark", rect(xb + .11, -W + .07, x1 - .045, -.20, .012, 4), TOP, h + .007, h + .0085, 0)]))
        L.badge(m, (x - RB + .049, 0, low - .105), (-1, 0, .75), .042)
        L.signs(m, [("FR S%d" % round(v.lifts * 10), .029, ((xb + x1) / 2 + .012, s * (W - .003), h - .25), (0, s, 0)) for s in L.BOTH] + [("warn", .042, (x1 - .06, W - .003, z1 + .06), (0, 1, 0)), ("round", .038, (x1 - .06, W - .003, z1 + .16), (0, 1, 0)), ("load", .10, ((xb + x1) / 2 + .02, -(W - .003), h - .42), (0, -1, 0))])
        shield(m, v, xm - .052)
    m.box(x - RB, xb, RB, .05, low), m.box(xb, x1, W, .05, h)


def shield(m, v, x):
    """The clear guard between the hands and the chains, in a thin frame, up to over a head."""
    y, z0, z1 = .235, v.deck - .10, 1.78
    m.add(L.post("MAST GUARD", "blackpaint", [(x, -y, z0), (x, -y, z1), (x, y, z1), (x, y, z0)], .016, .020, (1, 0, 0), .004, .05), slab("MAST GUARD GLASS", "clear", rect(-y + .012, z0 + .06, y - .012, z1 - .010, .03, 3), FRONT, x - .003, x + .001, 0))


# --------------------------------------------------------------------------------------------- the one without a driver
@drawn("body")
def driverless(m, v):
    """A taller box that sees: a scanner low at each corner, a laser on a post over the mast, a bow of light, a screen, an emergency stop on every side."""
    W, x, h = v.width / 2 - .004, -v.wheelbase, v.deck
    xm = mast_back(v.face, v.lifts)
    x0, x1 = v.rear, xm - .066
    z1 = .30
    ear = .150                                                 # what is cut off at the two rear corners for the scanners
    plan = soft([(x0, -W + ear), (x0 + ear, -W), (x1, -W), (x1, W), (x0 + ear, W), (x0, W - ear)], [.05, .05, .012, .012, .05, .05])
    big = soft([(x0, -W), (x1, -W), (x1, W), (x0, W)], [.10, .012, .012, .10])
    m.add(shell("CHASSIS", "greypaint", [(big, TOP, .040, .105)], .012, holes=[(circle(x, 0, v.rear_r + .020, 32), TOP, -1, .3, .006)]), shell("CHASSIS", "greypaint", [(plan, TOP, .104, z1)], .010, holes=[(circle(x, 0, v.rear_r + .020, 32), TOP, -1, 1.985 * v.rear_r + .008, .006)]))
    m.add(shell("CHASSIS", "greypaint", [(big, TOP, z1 - .001, z1 + .05)], .012))
    side = soft([(x0, z1 + .060), (x1, z1 + .060), (x1, h), (x0 + .10, h), (x0 + .012, h - .14)], [.012, .012, .02, .10, .20])
    m.add(shell("AGV COVER", "body", [(big, TOP, 0, 3), (side, SIDE, -2, 2)], .030))
    m.add(slab("LIGHT BOW", "led", soft([(x0 + .008, -W + .008), (x1 - .01, -W + .008), (x1 - .01, W - .008), (x0 + .008, W - .008)], [.095, .01, .01, .095]), TOP, z1 + .046, z1 + .062, 0))
    legs(m, v, x1 - .02, v.face - .016, min(W, .42))
    top = 2.10
    if m.near:
        for s in L.BOTH:
            c = np.array([x0 + .062, s * (W - .062), 0])
            m.add([p.moved(t=c) for p in (revolve("SCANNER", "signal", [(0, .262), (.046, .262), (.050, .256), (.050, .214), (0, .214)], 32 if m.close else 14, "z"), revolve("SCANNER WINDOW", "dark", [(0, .214), (.043, .214), (.043, .160), (0, .160)], 32 if m.close else 14, "z"),
                  revolve("SCANNER", "signal", [(0, .160), (.050, .160), (.050, .112), (.046, .106), (0, .106)], 32 if m.close else 14, "z"))])
            m.add(L.seam((x0 + .12, s * W, h - .30), (x1 - .02, s * W, h - .30), (0, s, 0)))
            m.add([p.moved(L.K.against((0, 0, 0), (0, s, 0))[0], (x1 - .10, s * (W + .001), h - .12)) for p in (revolve("STOP RING", "signal", [(0, .004), (.026, .004), (.028, 0), (0, 0)], 26, "z"), revolve("STOP KNOB", "gasred", [(0, .034), (.017, .033), (.021, .028), (.014, .020), (.011, .004), (0, .004)], 24, "z"))])
        m.add(L.vents((x0 + .0005, 0, z1 + .19), (-1, 0, 0), (0, 1, 0), .34, .12, 6), L.screen((x0 + .062, 0, h - .012), (-.72, 0, .70), .22, .14))
        L.badge(m, (x0 + .0045, .0, h - .30), (-1, 0, .03), .055)
        L.signs(m, [("FR AUTO %d" % round(v.lifts * 10), .050, ((x0 + x1) / 2 + .05, s * W, .205), (0, s, 0)) for s in L.BOTH] + [("warn", .05, (x1 - .07, W, z1 + .11), (0, 1, 0)), ("warn", .05, (x1 - .07, -W, z1 + .11), (0, -1, 0))])
        for s in L.BOTH:
            m.add(turned("CASTOR", "poly_black", [(0, -.018), (.036, -.018), (.040, -.014), (.040, .014), (.036, .018), (0, .018)], 30).moved(t=(x + .02, s * .22, .040)))
    # the laser that finds its way, on its own post beside the mast
    px = x1 - .075
    m.add(L.post("LASER POST", "blackpaint", [(px, W - .16, h - .02), (px, W - .16, top - .10), (px, 0, top - .10)], .034, .034, (1, 0, 0), .005, .05), L.post("LASER POST", "blackpaint", [(px, -W + .16, h - .02), (px, -W + .16, top - .10), (px, .0, top - .10)], .034, .034, (1, 0, 0), .005, .05))
    n = 32 if m.close else 14 if m.near else 6
    m.add([p.moved(t=(px, 0, top - .084)) for p in (revolve("LASER", "blackpaint", [(0, .046), (.062, .046), (.066, .040), (.066, 0), (0, 0)], n, "z"), revolve("LASER WINDOW", "dark", [(0, .100), (.052, .100), (.056, .046), (0, .046)], n, "z"), revolve("LASER", "blackpaint", [(0, .130), (.040, .128), (.058, .114), (.060, .100), (0, .100)], n, "z"))])
    for s in L.BOTH:
        c = (px - .02, s * (W - .16), top - .075)
        q = revolve("SIGNAL LAMP", "lens_amber", [(0, .058), (.018, .056), (.024, .046), (.025, 0), (0, 0)], 20 if m.close else 8, "z").moved(t=(px, c[1], top - .085))
        m.add(L.tagged(q, f"beacon.{'L' if s > 0 else 'R'}", "face") if m.near else q)
        if m.near:
            m.lamps.append(L.Lamp(f"beacon.{'L' if s > 0 else 'R'}", "beacon", (px, c[1], top - .055), (1.0, 0, 0), .05, .05))
    if m.near:
        L.blue_spot(m, (px - .034, W - .16, 1.72), (-.55, 0, -1))
        m.add(rbox("BLUE SPOT BRACKET", "blackpaint", (.03, .03, .03), (px - .022, W - .16, 1.735), .003, 1))
    m.box(x0, x1, W, .05, h), m.box(px - .03, px + .03, .06, h, top)


# --------------------------------------------------------------------------------------------- the mast
def way(v) -> Way:
    n = int(v.stages)
    return Way(n, "small", v.height or 2.8, SCALE, DEEP, .044, .60, .58, foot=FOOT, middle=n == 2, side=False)


def work(v):
    n = int(v.stages)
    lift = float(v.height or (4.7 if n == 3 else 2.8))
    bad = []
    if n == 2 and lift > 4.3:
        bad.append(("Two sections lift a stacker's forks to 4.3 m, three to 5.4 m", ("height", "stages")))
    return {"height": round(lift, 3)}, bad


def moves(v):
    return [Move("lift", "Forks up", 0.0, round(float(v.height or 2.8), 3), "m", .05, .10)]


def rig(v, b):
    r = stand(v, b, way(v))
    x = -v.wheelbase
    n, p, mv = tiller_nodes(b, x, RB + .035, skirt(v) + SLOT / 2, 1.02)
    r.nodes.update({q.id: q for q in n})
    r.puts += p
    r.marks += tiller_marks(x - RB - .035, skirt(v) + SLOT / 2, 1.02)
    r.moves = [*moves(v), mv]
    return r


def auto_rig(v, b):
    r = stand(v, b, way(v))
    r.marks.append((b, (v.nose, 0.0, 2.146)))
    r.moves = moves(v)
    return r


def widest():
    return (Move("lift", "Forks up", 0.0, 5.4, "m", .05, .10), Move("tiller", "Tiller down", 0.0, 82.0, "°", 1.0, 8.0))


HOW = dict(work=work, wide=.30, gives=("lifts_forks",), fields=(STAGES, Number("height", "Lifts to", 1.6, 5.4, .05)))
AA = ("lifts", "face", "nose", "arm_wide", "width", "deck", "tyre_r", "tyre_w", "wheelbase", "rear_r")
MODULES = (
    Body("stacker", "Stacker, walked", walked, asks=(*ASKS, "arm_wide", "tyre_r")), Body("stacker_auto", "Stacker without a driver", driverless, asks=(*ASKS, "arm_wide", "tyre_r")),
    Arm("stacker_mast", "Stacker's mast, a tiller", None, asks=AA, rig=rig, high=lambda v: height(way(v)), moves=widest(), stands={"half": {"lift": .5}, "up": {"lift": 1.0}, "out": {"lift": 1.0, "tiller": .7}}, **HOW),
    Arm("auto_mast", "Stacker's mast", None, asks=AA, rig=auto_rig, high=lambda v: max(height(way(v)), 2.15), moves=widest()[:1], stands={"half": {"lift": .5}, "up": {"lift": 1.0}}, **HOW))
