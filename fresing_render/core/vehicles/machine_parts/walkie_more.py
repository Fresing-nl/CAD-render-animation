"""The other trucks of a hand's lift (task 0891c): the pallet truck one rides on standing, the one pumped by hand."""
from __future__ import annotations

import math

import numpy as np

from ..machine_arm import Move, Node, Put
from ..machine_frame import Arm, Body, Run, Shape
from . import _lift as L
from ._lift import FLAT, FRONT, SIDE, TOP, K, arc, ball_box, bolt, circle, drawn, ext, few, join, less, pin, rbox, rect, revolve, rod, rounded, shell, slab, soft, tube, turned              # noqa: F401
from .walkie import AA, ASKS, HIGH, SLOT, STANDS, buttons, lift_rig, skirt, tiller_nodes


# --------------------------------------------------------------------------------------------- ridden, standing
PLATFORM = .40


def at_ride(v):
    """x of the drive wheel, the cover's back, its front."""
    return -v.wheelbase, v.rear + PLATFORM, v.nose


@drawn("body")
def ridden(m, v):
    """A tall cover with the tiller on its shoulder, behind it the folding platform (the arm's)."""
    x, X0, X1, y, h = *at_ride(v), v.width / 2, v.deck
    z1 = skirt(v) + .018
    plan = soft([(X0, -y), (X1, -y), (X1, y), (X0, y)], [.13, .02, .02, .13])
    m.add(shell("CHASSIS", "greypaint", [(plan, TOP, .045, z1)], .014, holes=[(circle(x, 0, v.rear_r + .020, 32), TOP, -1, z1 - .042, .006)]))
    side = soft([(X0, z1 + .002), (X1, z1 + .002), (X1, h), (X0 + .17, h), (X0 + .02, h - .16), (X0, h - .40)], [.036, .036, .036, .10, .14, .25], 2)
    m.add(shell("DRIVE COVER", "body", [(soft([(X0, -y + .002), (X1, -y + .002), (X1, y - .002), (X0, y - .002)], [.13, .036, .036, .13]), TOP, 0, 3), (side, SIDE, -2, 2)], .030))
    if m.near:
        for s in L.BOTH:
            m.add(turned("CASTOR", "poly_black", [(0, -.024), (.055, -.024), (.061, -.018), (.061, .018), (.055, .024), (0, .024)], 30).moved(t=(x + .02, s * (y - .075), .061)),
                  L.seam((X0 + .15, s * (y - .0015), z1 + .10), (X1 - .02, s * (y - .0015), z1 + .10), (0, s, 0)))
        m.add(slab("COVER TOP", "plastic", soft([(X0 + .185, -y + .05), (X1 - .02, -y + .04), (X1 - .02, y - .04), (X0 + .185, y - .05)], .04), TOP, h - .010, h + .010, .006))
        m.add(slab("KNEE PAD", "vinyl", soft([(-.19, z1 + .16), (.19, z1 + .16), (.17, h - .30), (-.17, h - .30)], .05), FRONT, X0 - .014, X0 + .02, .010))
        buttons(m, X1 - .07, y - .10, h + .010)
        m.add(L.screen((X1 - .085, -.17, h + .030), (-.45, 0, 1), .13, .08), few([slab("CLIP TRAY", "dark", rect(X0 + .21, -y + .07, X1 - .16, -.06, .012, 4), TOP, h + .009, h + .0105, 0)]))
        L.badge(m, (X0 + .098, 0, h - .080), (-1, 0, .95), .042)
        L.signs(m, [("FR T%dR" % round(v.lifts * 10), .044, ((X0 + X1) / 2 + .02, s * (y - .001), z1 + .30), (0, s, 0)) for s in L.BOTH] + [("warn", .04, (X1 - .07, y - .001, z1 + .05), (0, 1, 0)), ("round", .036, (X1 - .07, y - .001, z1 + .17), (0, 1, 0))])
        for s in L.BOTH:                                              # the hinges of the platform and of the bars
            m.add(rbox("PLATFORM HINGE", "blackpaint", (.05, .05, .06), (X0 + .008, s * .19, .175), .004, 1))
    m.box(X0, X1, y, .05, h)


@drawn("arm")
def platform(m, v):
    """The step he stands on, its hinge at 0, it lies towards -x."""
    d, w = PLATFORM - .015, v.wide
    o = soft([(-d, -w * .42), (-.03, -w / 2), (0, -w / 2), (0, w / 2), (-.03, w / 2), (-d, w * .42)], [.09, .03, .01, .01, .03, .09])
    m.add(slab("PLATFORM", "greypaint", o, TOP, -.050, -.012, .010), slab("PLATFORM MAT", "rubber", soft([(-d + .025, -w * .42 + .03), (-.03, -w / 2 + .03), (-.03, w / 2 - .03), (-d + .025, w * .42 - .03)], [.07, .02, .02, .07]), TOP, -.014, -.004, .003))
    if m.near:
        m.two(tube("PLATFORM PIN", "zinc", [(.004, .160, -.020), (.004, .225, -.020)], .014, 14), rbox("PLATFORM EAR", "greypaint", (.05, .030, .030), (-.018, .180, -.020), .004, 1))
    if m.close:
        m.add(*(rbox("FLOOR MAT RIB", "rubber", (.011, w * .74 - .10 * (k / 9) ** 3, .005), (-.05 - k * .033, 0, -.002), .002, 1) for k in range(10)))
    m.box(-d, 0, w / 2, -.05, 0)


@drawn("arm")
def side_bar(m, v):
    """A padded bar at his hip, its hinge at 0, towards -x."""
    L_ = v.long
    m.add(L.post("SIDE BAR", "blackpaint", [(0, 0, 0), (-L_ + .05, 0, .02), (-L_, 0, -.02), (-L_, 0, -.17), (-L_ + .06, 0, -.21), (-.10, 0, -.13), (-.004, 0, -.012)], .022, .022, (0, 1, 0), .006, .05))
    if m.near:
        m.add(tube("SIDE PAD", "vinyl", [(-.10, 0, .010), (-L_ + .07, 0, .026)], [.030, .030], 18 if m.close else 9), tube("SIDE HINGE", "zinc", [(0, -.022, 0), (0, .022, 0)], .020, 16))


def ride_rig(v, b):
    r = lift_rig(v, b, frame="pallet_heel")
    x, X0, X1 = at_ride(v)
    n, p, mv = tiller_nodes(b, X0 + .235, .075, v.deck + .030, .46, 25.0)
    mv = Move("tiller", "Tiller down", 5.0, 62.0, "°", 1.0, 25.0)
    n[0] = Node("tiller_foot", "Tiller, steering", b, (X0 + .235, 0.0, v.deck + .03), "z", lambda q, at: .72 * q.get("steer", 0.0))
    r.nodes.update({q.id: q for q in n})
    r.puts += p
    r.marks.append(("tiller", (X0 + .16, 0.0, v.deck + .50)))
    h = (X0 - .018, 0.0, .215)
    r.nodes["platform"] = Node("platform", "Platform", b, h, "y", lambda q, at: -q["platform"])
    r.puts.append(Put("ride_platform", {"wide": round(v.width - .10, 3)}, "platform", h, "arm"))
    for s, t in ((1, "l"), (-1, "r")):
        at = (X0 + .10, s * (v.width / 2 + .018), v.deck - .10)
        r.nodes[f"bar_{t}"] = Node(f"bar_{t}", "Side bar", b, at, "y", lambda q, at_: q["platform"])
        r.puts.append(Put("ride_bar", {"long": .42}, f"bar_{t}", at, "arm", (1, s)))
        r.marks.append((b, (X0 + .10, s * (v.width / 2 + .044), .5)))
    r.moves = [r.moves[0], mv, MOVES[2]]
    return r


MOVES = (Move("lift", "Forks up", 0.0, .125, "m", .005, .04), Move("tiller", "Tiller down", 5.0, 62.0, "°", 1.0, 25.0), Move("platform", "Platform folded up", 0.0, 88.0, "°", 1.0))


# --------------------------------------------------------------------------------------------- by hand
@drawn("body")
def pump_foot(m, v):
    """The pin the pump turns on: all that neither turns nor lifts."""
    m.add(turned("STEER PIN", "zinc", [(0, 0), (.020, 0), (.020, .10), (0, .10)], 18).moved(L.UP, (-v.wheelbase, 0, .10)))
    m.box(-v.wheelbase - .10, -v.wheelbase + .10, .09, .05, .36)


@drawn("arm")
def pump(m, v):
    """What turns with the handle: the axle's fork, the pump's casting with its piston, the pedal; the wheels' axle at 0."""
    r, t = v.r, v.wide
    z = .40 - r
    m.add(tube("PUMP AXLE", "zinc", [(0, -t - .034, 0), (0, t + .034, 0)], .011, 14))
    if m.light:
        m.add(rbox("PUMP", "castiron", (.12, .10, z), (0, 0, z / 2 + .02), 0, 0))
        return
    # between the two wheels a narrow foot, over them the body of the pump
    f = join(ball_box((-.032, -t + .031, -.034), (.032, t - .031, r + .03), .010), ball_box((-.062, -.052, r + .006), (.058, .052, r + .105), .018), .02)
    f = join(f, rod((.0, 0, r + .06), (.0, 0, z - .015), .030, .006), .018)
    f = join(f, rod((-.050, 0, r + .02), (-.050, 0, r + .115), .021, .005), .014)
    f = less(f, rod((0, 0, r + .02), (0, 0, z + .02), .0178, .001), .002)              # the bore its piston runs in
    m.add(L.cast("PUMP", "castiron", f, .0065))
    m.add(tube("PUMP PLUNGER", "chrome", [(-.050, 0, r + .10), (-.050, 0, r + .150)], .010, 14), revolve("PUMP SEAL", "seal", [(.0182, .012), (.026, .012), (.030, .006), (.030, 0), (.0182, 0), (.0182, .012)], 24, "z").moved(t=(0, 0, z - .016)))
    m.add(revolve("PUMP SPRING SEAT", "zinc", [(0, .006), (.022, .006), (.022, 0), (0, 0)], 20, "z").moved(t=(-.050, 0, r + .1525)))
    m.two(slab("HANDLE EAR", "body", np.concatenate([arc(-.080, r + .150, .024, 60, 240, 12), [(-.030, r + .02), (.02, r + .02), (.02, r + .10)]]), SIDE, .040, .047, .002))
    m.add(pin((-.080, -.052, r + .150), (-.080, .052, r + .150), .010), few([bolt((.030, .053, r + .055), (0, 1, 0), .007), tube("PUMP SCREW", "zinc", [(.052, .02, r + .08), (.070, .02, r + .08)], .007, 6)]))


@drawn("arm")
def handle(m, v):
    """The handle, upright, its pin at 0: a tube, the loop to hold it by, the lever that lets the load down."""
    h = v.long
    w = .185
    m.add(tube("HANDLE", "body", [(0, 0, -.018), (0, 0, .10), (.0, 0, h - .30)], .0165, 18 if m.close else 9))
    if m.near:
        m.add(tube("HANDLE FOOT", "body", [(0, 0, -.022), (0, 0, .075)], .022, 18), tube("HANDLE ROLLER", "steel", [(.030, -.018, .022), (.030, .018, .022)], .013, 16), rbox("HANDLE ROLLER", "body", (.034, .036, .014), (.018, 0, .022), .003, 1))
    p = [(0, .0, h - .305), (0, .03, h - .262), (0, w * .92, h - .13), (0, w, h - .085), (0, w * .95, h - .022), (0, w * .80, h), (0, -w * .80, h), (0, -w * .95, h - .022), (0, -w, h - .085), (0, -w * .92, h - .13), (0, -.03, h - .262), (0, 0, h - .305)]
    m.add(tube("HANDLE LOOP", "body", L.bent(p, .05, 6), .0125, 16 if m.close else 7))
    m.box(-.02, .02, .02, 0, h - .26), m.box(-.02, .02, w, h - .26, h + .015)
    m.add(tube("GRIP", "rubber", [(0, -w * .72, h), (0, w * .72, h)], .0165, 18 if m.close else 8))
    if m.near:
        m.two(tube("GRIP", "rubber", [(0, w * .985, h - .098), (0, w * .985, h - .045)], .0160, 14))
        m.add(slab("RELEASE LEVER", "blackpaint", soft([(-.012, h - .27), (.012, h - .27), (.016, h - .13), (.060, h - .062), (.048, h - .045), (0, h - .10), (-.048, h - .045), (-.060, h - .062), (-.016, h - .13)], [.006, .006, .02, .008, .008, .02, .008, .008, .02]), FRONT, .004, .014, .003),
              tube("RELEASE LEVER", "zinc", [(-.004, 0, h - .245), (.024, 0, h - .245)], .006, 10), rbox("HANDLE PLATE", "blackpaint", (.008, .052, .085), (0, 0, h - .262), .003, 1))
        m.add(few([tube("RELEASE CHAIN", "zinc", [(.006, 0, h - .27), (.020, 0, h - .32), (.0195, 0, .10), (.012, 0, .02)], .0022, 6)]))


@drawn("arm")
def hand_heel(m, v):
    """The frame of a hand pallet truck: from the forks' heels up to the head the pump pushes; x = 0 the heels' front."""
    g, xw = v.bend / 2, v.long
    top = .415
    if m.light:
        m.add(rbox("TRUCK FRAME", "body", (.05, 2 * g + .16, .20), (-.03, 0, .16), 0, 0), rbox("TRUCK FRAME", "body", (xw, .14, .06), (-xw / 2, 0, top - .02), 0, 0))
        return
    # the front plate: wide at the forks, narrow at the head, leaning back
    o = soft([(-g - .080, .030), (-g + .078, .030), (-g + .10, .105), (g - .10, .105), (g - .078, .030), (g + .080, .030), (g + .080, .100), (.085, top), (-.085, top), (-g - .080, .100)], [.004, .004, .03, .03, .004, .004, .03, .02, .02, .03])
    a = math.atan2(.055, top)
    R = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    m.add(slab("TRUCK FRAME", "body", o, FRONT, -.010, -.002, .002).moved(R))
    m.two(slab("TRUCK FRAME", "body", rounded([(-.004, .030), (-.012, .030), (-xw * .62, .165), (-xw * .62, .20), (-.02, .200)], .008, 3), SIDE, g + .066, g + .073, .0015),
          slab("TRUCK FRAME", "body", rounded([(-.030, top - .10), (-.048, top), (-xw - .045, top), (-xw - .045, top - .045), (-xw + .06, top - .055)], [.01, .01, .012, .012, .04], 4), SIDE, .060, .067, .0015))
    m.add(slab("TRUCK HEAD", "body", rounded([(-.045, -.066), (-.045, .066), (-xw - .045, .052), (-xw - .045, -.052)], [.004, .004, .03, .03], 5), TOP, top - .008, top, .0015),
          revolve("TRUCK HEAD", "castiron", [(0, .0), (.030, .0), (.034, -.006), (.034, -.030), (0, -.030)], 28, "z").moved(t=(-xw, 0, top - .006)), revolve("HEAD NUT", "zinc", [(0, .012), (.013, .012), (.016, .009), (.016, 0), (0, 0)], 6, "z", 20).moved(t=(-xw, 0, top)))
    m.add(tube("PUMP PISTON", "chrome", [(-xw, 0, top - .175), (-xw, 0, top - .020)], .0168, 24 if m.close else 12))
    m.add(tube("TORSION BAR", "body", [(-xw * .54, -g - .070, .172), (-xw * .54, g + .070, .172)], .015, 16 if m.close else 8))
    m.two(tube("PUSH ROD", "zinc", [(-xw * .50, g, .150), (.03, g, .060)], .008, 10), few([bolt((-xw * .54, g + .073, .172), (0, 1, 0), .010)]))
    m.add(rbox("TYPE PLATE", "alu", (.001, .075, .045), (-.0012 - .055 * .60, 0, top * .60), 0, 0).moved(None, (0, 0, 0)))
    L.badge(m, (-.001 - .055 * .80 + .001, 0, top * .82), (1, 0, .13), .034)
    m.box(-xw, 0, .10, top - .06, top), m.box(-.04, 0, g + .08, .03, .2)


def hand_rig(v, b):
    r = lift_rig(v, b, frame="hand_heel")
    xw = -v.wheelbase
    r.puts[0].v["long"] = round(v.face - xw, 3)
    n, _p, _mv = tiller_nodes(b, xw, .080, v.rear_r * .985 + v.rear_r + .150, .90)
    r.nodes.update({q.id: q for q in n})
    r.puts += [Put("hand_pump", {"r": round(v.rear_r, 3), "wide": round(dict(v.n)["w2"] / 2 + .031, 3)}, "tiller_foot", (xw, 0.0, v.rear_r * .985), "arm"), Put("hand_handle", {"long": .90}, "tiller", (xw - .080, 0.0, v.rear_r * 1.985 + .150), "arm")]
    r.marks.append(("tiller", (xw - .080, 0.0, v.rear_r * 1.985 + 1.055)))
    r.moves = list(HAND)
    return r


HAND = (Move("lift", "Forks up", 0.0, .120, "m", .005, .0), Move("tiller", "Handle down", 0.0, 80.0, "°", 1.0, 4.0))


def hand_rows(v):
    return [(0.0, (dict(v.n)["over"] - .165) / 2, True, False, False, False), (-v.wheelbase, dict(v.n)["w2"] / 2 + .031, False, True, False, False)]


def ride_rows(v):
    return [(0.0, (dict(v.n)["over"] - .165) / 2, True, False, False, False), (-v.wheelbase, 0.0, False, True, True, False)]


MODULES = (
    Body("pallet_ride", "Pallet truck to ride on", ridden, asks=ASKS), Shape("ride_platform", "Folding platform", platform, asks=("wide",)), Shape("ride_bar", "Side bar", side_bar, asks=("long",)),
    Arm("pallet_ride_lift", "Lifts a hand's width, a folding platform", None, asks=(*AA, "rear"), rig=ride_rig, moves=MOVES, high=lambda v: v.deck + .47, wide=.30, gives=("lifts_forks",), stands={**STANDS, "out": {"lift": 1.0, "platform": 1.0}}),
    Body("pallet_hand", "Pallet truck by hand", pump_foot, asks=ASKS), Shape("hand_pump", "Pump", pump, asks=("r", "wide")), Shape("hand_handle", "Handle", handle, asks=("long",)), Shape("hand_heel", "Frame of a hand pallet truck", hand_heel, asks=("wide", "high", "long", "r", "bend")),
    Arm("hand_lift", "Pumped up by hand", None, asks=(*AA, "n"), rig=hand_rig, moves=HAND, high=lambda v: v.rear_r * 1.985 + 1.05, wide=.25, gives=("lifts_forks",), stands={"half": {"lift": .5}, "up": {"lift": 1.0}, "out": {"lift": 1.0, "tiller": .7}}),
    Run("hand_wheels", "Two wheels that steer with the handle", asks=("wheelbase", "n"), wheels=hand_rows, steers=("rear",), angle={"rear": 85.0}, wheel="poly_wheel", pair=True, beam=False))
assert HIGH and SLOT and K and ext and rect
