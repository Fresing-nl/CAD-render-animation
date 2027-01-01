"""The tow tractor and the trolleys behind it (task 0891c). x = 0 is its front wheel. Sizes: ``tasks/0891/REF-machines.md`` c."""
from __future__ import annotations

import math

import numpy as np

from .. import goods
from ..machine_arm import Move, Node, Put, Rig
from ..machine_frame import Arm, Body, Field, Mount, Number, Option, Place, Run, Shape
from . import _lift as L
from ._lift import FRONT, SIDE, TOP, bolt, circle, drawn, few, rbox, rect, revolve, rounded, shell, slab, soft, tube, turned

ASKS = ("wheelbase", "width", "rear", "nose", "deck", "under", "floor", "top", "seat", "rear_r", "rear_w", "tyre_r", "tyre_w", "lifts")
SEAT, DECK = .64, .645
COWL, BOX = -.10, -.62                                         # x of the cowl's back and of the front of the box one sits on
HITCH = .10                                                    # the pin's middle behind the bumper
PIN = .285


@drawn("body")
def tractor(m, v):
    """Chassis with its bumper, cowl over the front wheel, low step, the box with the battery, the deck behind."""
    y, X0, X1, xr, r = v.width / 2 - .004, v.rear, v.nose, -v.wheelbase, v.rear_r
    f = v.floor
    side = soft([(X0, .150), (X1 - .06, .150), (X1, .20), (X1, .36), (X1 - .03, .40), (COWL + .06, .40), (COWL + .02, f - .004), (BOX - .02, f - .004), (BOX - .05, .40), (X0, .40)], [.02, .04, .03, .03, .02, .06, .03, .03, .06, .02])
    plan = soft([(X0, -y), (X1 - .10, -y), (X1, -y * .72), (X1, y * .72), (X1 - .10, y), (X0, y)], [.05, .10, .12, .12, .10, .05])
    w = v.rear_w + .035
    arch = [(circle(xr, r * .985, r + .035, 44), SIDE, *sorted((s * (y - v.rear_w - .013), s * (y + .1))), .012) for s in L.BOTH]
    front = (circle(0, 0, max(v.tyre_r, .14) + .035, 36), TOP, 0, 1.985 * v.tyre_r + .008, .006)
    m.add(shell("CHASSIS", "greypaint", [(plan, TOP, 0, 1), (side, SIDE, -2, 2)], .016, holes=[*arch, front]))
    # the cowl: over the front wheel up to the wheel's column
    cowl = soft([(COWL, .405), (X1 - .015, .405), (X1 - .035, .60), (X1 - .20, .93), (X1 - .27, 1.00), (COWL, 1.00)], [.01, .02, .22, .14, .05, .06])
    yc = y - .03
    m.add(shell("COWL", "body", [(cowl, SIDE, -2, 2), (soft([(COWL - .1, -yc), (X1 - .12, -yc), (X1 - .01, -yc * .70), (X1 - .01, yc * .70), (X1 - .12, yc), (COWL - .1, yc)], [.01, .10, .10, .10, .10, .01]), TOP, 0, 2),
                                    (soft([(-yc, .3), (yc, .3), (yc - .012, .80), (yc - .030, 1.01), (-yc + .030, 1.01), (-yc + .012, .80)], [.01, .01, .3, .05, .05, .3]), FRONT, -2, 2)], .024))
    # the box under seat and deck
    box = soft([(X0 + .01, .405), (BOX, .405), (BOX, .60), (xr + .15, .60), (xr + .15, DECK - .012), (X0 + .01, DECK - .012)], [.02, .02, .03, .004, .004, .02])
    m.add(shell("BATTERY BOX", "body", [(box, SIDE, -2, 2), (soft([(X0 + .01, -y), (BOX, -y), (BOX, y), (X0 + .01, y)], [.05, .03, .03, .05]), TOP, 0, 2)], .018, holes=arch))
    m.add(slab("DECK", "greypaint", rounded([(X0 + .005, -y), (xr + .155, -y), (xr + .155, y), (X0 + .005, y)], [.05, .01, .01, .05], 6), TOP, DECK - .013, DECK, .004))
    if m.near:
        m.add(slab("DECK MAT", "rubber", rounded([(X0 + .03, -y + .03), (xr + .13, -y + .03), (xr + .13, y - .03), (X0 + .03, y - .03)], .03, 5), TOP, DECK - .001, DECK + .007, .003),
              L.mat_of(BOX + .01, COWL - .01, -y + .03, y - .03, f - .006))
        # lamps, bumper, name
        m.add(slab("BUMPER", "rubber", soft([(X1 - .13, -y - .004), (X1 - .10, -y - .010), (X1 + .012, -y * .72), (X1 + .012, y * .72), (X1 - .10, y + .010), (X1 - .13, y + .004), (X1 - .10, y - .012), (X1 - .010, y * .68), (X1 - .010, -y * .68), (X1 - .10, -y + .012)], [.004, .09, .11, .11, .09, .004, .004, .08, .08, .004]), TOP, .235, .305, .012))
        for s, t in ((1, "L"), (-1, "R")):
            L.work(m, f"head.{t}", (X1 - .012, s * yc * .52, .52), (1, 0, .02), (.15, .085, .035), "dipped", bow=False)
            L.tail(m, f"tail.{t}", (X0 + .006, s * (y - .075), .525), (-1, 0, 0), .06, .17, s)
            m.add(L.seam((BOX - .06, s * (y - .0005), .46), (xr + r + .07, s * (y - .0005), .46), (0, s, 0)))
        m.add(L.vents((BOX + .0005, 0, .50), (1, 0, 0), (0, 1, 0), .44, .09, 4))
        L.badge(m, (X1 - .068, 0, .70), (.86, 0, .50), .058)
        L.signs(m, [("FR TT%d" % round(v.lifts * 10), .048, (BOX - .30, s * y, .535), (0, s, 0)) for s in L.BOTH] + [("warn", .05, (COWL + .06, yc - .002, .52), (0, 1, 0)), ("round", .045, (COWL + .13, yc - .002, .52), (0, 1, 0))])
    # the coupling: three heights, one pin
    m.add(slab("HITCH", "blackpaint", rect(-.15, .20, .15, .39, .02, 4), FRONT, X0 - .012, X0 + .004, .003))
    n = 4 if m.near else 2
    for z in np.linspace(.232, .368, n):
        m.add(slab("HITCH", "blackpaint", rounded([(X0 - .01, -.075), (X0 - .01, .075), (X0 - HITCH - .035, .045), (X0 - HITCH - .035, -.045)], [.004, .004, .035, .035], 6), TOP, z - .006, z + .006, .002))
    if m.near:
        m.add(tube("HITCH PIN", "zinc", [(X0 - HITCH, 0, .20), (X0 - HITCH, 0, .40)], .011, 16), tube("HITCH PIN", "zinc", [(X0 - HITCH, 0, .395), (X0 - HITCH, 0, .425), (X0 - HITCH, .035, .435), (X0 - HITCH, .050, .425)], .006, 8), [q for s in L.BOTH for z in (.23, .36) for q in bolt((X0 - .012, s * .125, z), (-1, 0, 0), .009)])
    m.box(X0, X1, y, .15, .40), m.box(COWL, X1 - .1, yc, .4, 1.0), m.box(X0, BOX, y, .4, DECK)


@drawn("cab")
def place(m, v):
    """The seat with its back to the deck, the wheel on the cowl, a roof on four posts."""
    y = v.width / 2 - .004
    xb = -v.wheelbase + .15
    L.guard(m, [(COWL + .045, 1.002), (COWL - .10, v.top - .025)], [(xb + .035, .602), (xb + .010, 1.30), (xb + .040, v.top - .025)], y - .080, v.top, .045, .040, 9, inset=.0, along=True)
    x = BOX - .19
    m.add(L.seat((x, .0, .600), 0, .92))
    cx = COWL - .165
    m.add(L.wheel_column((cx, 0, 1.055), 0, .42))
    m.steer = ((cx, 0, 1.055), (-.5, 0, .866))
    if m.near:
        m.add(L.pedals((COWL - .07, .02, v.floor + .012), 0))
        m.add(slab("DASH", "plastic", soft([(COWL + .004, -.34), (.02, -.30), (.02, .30), (COWL + .004, .34)], [.01, .05, .05, .01]), TOP, .992, 1.014, .008), L.screen((COWL + .05, -.17, 1.058), (-.80, 0, .60), .15, .10, (COWL + .08, -.17, 1.01)),
              few([slab("CLIP TRAY", "dark", rect(COWL + .03, .06, .0, .26, .01, 3), TOP, 1.0135, 1.015, 0)]))
        L.blue_spot(m, (COWL - .09, .20, v.top - .10), (1, 0, -.6))
        m.add(rbox("BLUE SPOT BRACKET", "blackpaint", (.03, .03, .055), (COWL - .115, .20, v.top - .065), .003, 1))


# --------------------------------------------------------------------------------------------- behind it
LONG, WIDE, HIGH, TR = 1.30, .85, .265, .090
BAR = .62                                                      # from the pin before it to the trolley's front axle
FRONT_AXLE, REAR_AXLE, TAIL = .20, 1.08, LONG + .09           # from its front edge back: the axles, the pin behind it


@drawn("arm")
def trolley(m, v):
    """The bed on its frame, a pin behind it, two fixed wheels; its front axle's middle at x = 0."""
    a, b, y = FRONT_AXLE, FRONT_AXLE - LONG, WIDE / 2
    if m.light:
        m.add(rbox("TROLLEY", "body", (LONG, WIDE, .07), ((a + b) / 2, 0, HIGH - .035), 0, 0))
        m.two(rbox("TROLLEY WHEEL", "polyurethane", (2 * TR, .04, 2 * TR), (a - REAR_AXLE, y - .10, TR), 0, 0))
        m.box(b, a, y, HIGH - .07, HIGH)
        return
    m.two(slab("TROLLEY FRAME", "body", rect(b, HIGH - .075, a, HIGH - .003, .010, 3), SIDE, y - .040, y, .003))
    m.add(*(slab("TROLLEY FRAME", "body", rect(-y + .035, HIGH - .070, y - .035, HIGH - .006, .008, 2), FRONT, x, x + .040, .003) for x in (b + .001, a - .041, -.020, a - REAR_AXLE - .020)))
    m.add(slab("TROLLEY BED", "wood", rect(b + .012, -y + .012, a - .012, y - .012, .01, 2), TOP, HIGH - .006, HIGH + .010, .002))
    m.add([q for x in np.linspace(b + .10, a - .10, 5) for s in L.BOTH for q in bolt((x, s * (y - .03), HIGH + .010), (0, 0, 1), .006)])
    m.two(few([slab("TROLLEY EDGE", "rubber", rect(b + .03, HIGH - .058, a - .03, HIGH - .024, .010, 3), SIDE, y - .001, y + .008, .003)]))
    x = a - REAR_AXLE
    m.add(revolve("TURNTABLE", "zinc", [(0, -.076), (.085, -.076), (.090, -.082), (.090, -.092), (0, -.092)], 36 if m.close else 14, "z").moved(t=(0, 0, HIGH)))
    for s in L.BOTH:
        wheel(m, x, s * (y - .115))
        m.add(*(rbox("WHEEL FORK", "zinc", (.055, .005, HIGH - .066 - TR + .02), (x, s * (y - .115) + q * .034, (HIGH - .066 + TR - .02) / 2), .001, 1) for q in L.BOTH), rbox("WHEEL FORK", "zinc", (.12, .085, .006), (x, s * (y - .115), HIGH - .072), .001, 1))
    xp = a - TAIL
    m.add(slab("TROLLEY HITCH", "blackpaint", rounded([(b + .02, -.10), (b + .02, .10), (xp - .03, .035), (xp - .03, -.035)], [.004, .004, .03, .03], 5), TOP, HIGH - .030, HIGH - .022, .002),
          slab("TROLLEY HITCH", "blackpaint", rounded([(b + .02, -.10), (b + .02, .10), (xp - .03, .035), (xp - .03, -.035)], [.004, .004, .03, .03], 5), TOP, HIGH - .076, HIGH - .068, .002), tube("HITCH PIN", "zinc", [(xp, 0, HIGH - .10), (xp, 0, HIGH + .012)], .010, 14))
    m.box(b, a, y, HIGH - .07, HIGH)


def wheel(m, x, y):
    k = 40 if m.close else 14
    w = .020
    m.add(turned("TROLLEY WHEEL", "polyurethane", [(TR * .72, -w), (TR * .94, -w), (TR, -w * .5), (TR, w * .5), (TR * .94, w), (TR * .72, w)], k).moved(t=(x, y, TR)),
          turned("WHEEL HUB", "greypaint", [(0, -w * 1.1), (.024, -w * 1.1), (.028, -w * .35), (TR * .66, -w * .35), (TR * .73, -w * .95), (TR * .73, w * .95), (TR * .66, w * .35), (.028, w * .35), (.024, w * 1.1), (0, w * 1.1)], k).moved(t=(x, y, TR)), tube("WHEEL AXLE", "zinc", [(x, y - .042, TR), (x, y + .042, TR)], .009, 8))


@drawn("arm")
def bar(m, v):
    """The drawbar with the axle it steers; 0 = the pin it hangs on, the axle's middle ``BAR`` behind; ``drop`` = that pin's height."""
    z, za = v.drop, HIGH - .092
    if m.light:
        m.add(rbox("DRAWBAR", "blackpaint", (BAR, .05, .04), (-BAR / 2, 0, (z + za) / 2 - .02), 0, 0))
        m.two(rbox("TROLLEY WHEEL", "polyurethane", (2 * TR, .04, 2 * TR), (-BAR, WIDE / 2 - .115, TR), 0, 0))
        return
    zb = za - .030
    m.two(L.post("DRAWBAR", "blackpaint", [(-.050, .012, z), (-.17, .030, z - .005), (-BAR + .10, .17, zb), (-BAR - .02, .17, zb)], .036, .022, (0, 1, 0), .004, .05))
    m.add(revolve("DRAWBAR EYE", "steel", [(.013, .012), (.030, .012), (.034, .006), (.034, -.006), (.030, -.012), (.013, -.012), (.013, .012)], 32 if m.close else 14, "z").moved(t=(0, 0, z)), rbox("DRAWBAR EYE", "steel", (.06, .048, .020), (-.055, 0, z), .004, 1))
    m.add(revolve("TURNTABLE", "blackpaint", [(0, .0), (.090, .0), (.090, -.012), (0, -.012)], 36 if m.close else 14, "z").moved(t=(-BAR, 0, za)), rbox("TROLLEY AXLE", "blackpaint", (.05, WIDE - .13, .036), (-BAR, 0, zb), .005, 1))
    for s in L.BOTH:
        y = s * (WIDE / 2 - .115)
        wheel(m, -BAR, y)
        m.add(*(rbox("WHEEL FORK", "zinc", (.055, .005, zb - TR + .035), (-BAR, y + q * .034, (zb + TR - .035) / 2), .001, 1) for q in L.BOTH), rbox("WHEEL FORK", "zinc", (.10, .078, .006), (-BAR, y, zb - .019), .001, 1))


def train(v, base) -> Rig:
    n = int(v.count_)
    x, z = v.rear - HITCH, PIN
    on, nodes, puts, marks = base, [], [], [(base, (v.rear - HITCH - .035, 0.0, v.deck))]
    for k in range(1, n + 1):
        nodes.append(Node(f"bar_{k}", f"Drawbar {k}", on, (x, 0.0, z), "z", lambda p, at: p.get("curve", 0.0)))
        puts.append(Put("tow_bar", {"drop": round(z, 3)}, f"bar_{k}", (x, 0.0, 0.0), "arm"))
        xa = x - BAR
        nodes.append(Node(f"trolley_{k}", f"Trolley {k}", f"bar_{k}", (xa, 0.0, HIGH - .092), "z", lambda p, at: p.get("curve", 0.0)))
        puts.append(Put("tow_trolley", {"count": 1}, f"trolley_{k}", (xa, 0.0, 0.0), "arm"))
        if v.load != "none":
            g = goods.GOODS[v.load]
            puts.append(Put("load", {"part": v.load}, f"trolley_{k}", (xa + FRONT_AXLE - LONG / 2 - g.size[0] / 2, 0.0, HIGH + .010), "tool"))
        marks += [(f"trolley_{k}", (xa + FRONT_AXLE - TAIL - .03, 0.0, HIGH)), *((f"trolley_{k}", (xa + q, y, HIGH)) for q in (FRONT_AXLE, FRONT_AXLE - LONG) for y in (WIDE / 2, -WIDE / 2))]
        on, x, z = f"trolley_{k}", xa + FRONT_AXLE - TAIL, HIGH - .049
    return Rig([MOVES[0]] if n else [], nodes, puts, marks=marks)


MOVES = (Move("curve", "Train in a curve", -20.0, 20.0, "°", 1.0),)


def wheels(v):
    n = dict(v.n)
    return [(0.0, 0.0, True, True, False, False), (-v.wheelbase, v.width / 2 - n["w2"] / 2 - .008, False, False, True, False)]


MODULES = (
    Body("tractor", "Tow tractor", tractor, asks=ASKS), Place("tractor_seat", "Seat, a roof over it", place, asks=ASKS, mounts=lambda v: {"roof_rear": Mount((-v.wheelbase + .19, 0.0, v.top), half=v.width / 2 - .12), "roof_front": Mount((COWL - .10, 0.0, v.top), half=v.width / 2 - .12)}),
    Run("tractor_wheels", "One wheel that steers, two behind that drive", asks=("wheelbase", "width", "n"), wheels=wheels, steers=("front",), angle={"front": 75.0}, wheel="poly_wheel", beam=False),
    Arm("trolleys", "Trolleys behind it", None, asks=("rear", "deck", "lifts"), rig=train, moves=MOVES, fields=(Number("count_", "How many trolleys", 0, 4, 1), Field("load", "Carries", (Option("none", "Nothing", 4), *(Option(i, goods.GOODS[i].label, goods.GOODS[i].often) for i in ("cartons", "pallet", "bags"))))),
        work=lambda v: ({"count_": 2 if v.count_ is None else int(v.count_)}, []), stands={"half": {"curve": .75}, "up": {"curve": 1.0}, "out": {"curve": 0.0}}),
    Shape("tow_trolley", "Trolley", trolley, asks=("count",)), Shape("tow_bar", "Drawbar with its axle", bar, asks=("drop",)))
