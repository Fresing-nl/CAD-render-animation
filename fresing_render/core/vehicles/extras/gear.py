"""What hangs and stands on a truck to work with (task 0883f; no Blender): the deck behind the cab with its ladder, the ladder on the cab, the
holder for broom and shovel, fire extinguisher, cones, water can.

On a side: x from 0 (its front) back, y outwards from the frame (0.45) to the truck's edge (1.22), z = 0 the frame's upper edge."""
from __future__ import annotations

import math

import numpy as np

from ..kit import join, plate, rbox, rounded, tube
from ..truck_frame import Field, Number, Option, Thing
from . import _kit as K
from ._kit import BUILD, DUTY, LONG, OLD, TOWN, WORK, Bench, S


def side_ladder(b, x, y, z0, z1, w=.30, out=1):
    """Rungs between two rails from ``z0`` up to ``z1`` at the truck's edge."""
    v = b.v
    for q in (-w / 2, w / 2):
        b.rail("LADDER RAIL", "alu", [(x + q, y, z0), (x + q, y, z1)], .014, 10)
    n = max(2, round((z1 - z0) / .28))
    for k in range(n):
        z = z0 + .05 + k * (z1 - z0 - .08) / max(1, n - 1)
        b.rail("LADDER RUNG", "alu", [(x - w / 2, y, float(z)), (x + w / 2, y, float(z))], .012, 10)
        if v.close:                                                    # grip rings on the rung
            b.add(*[tube("LADDER RUNG GRIP", "rubber", [(x + q, y, float(z)), (x + q + .012, y, float(z))], .0145, 8) for q in np.linspace(-w * .34, w * .34, 6)])


def deck(v):
    """A walkway behind the cab: folded chequer plate over the frame on two bearers, a ladder up to it, a rail to hold."""
    b, c = Bench(v), v.close
    L, W, z = v.width or .60, 1.16, .085
    if not v.near:
        b.block("DECK", "alu", (L, 2 * W, .05), (-L / 2, 0, z), 0, 0)
        return b.done()
    b.boxes.append(((L, 2 * W, .05), (-L / 2, 0, z - .025)))
    for y0, y1 in ((-W, -.40), (-.396, .396), (.40, W)):               # three plates with a joint between them, their edges folded down
        b.add(rbox("DECK PLATE", "alu", (L, y1 - y0, .004), (-L / 2, (y0 + y1) / 2, z - .002), .001, v.pick(1, 0, 0)),
              *[rbox("DECK EDGE", "alu", (.004, y1 - y0, .045), (x, (y0 + y1) / 2, z - .0265), .001, 0) for x in (-.002, -L + .002)])
        if c:
            b.add(S.tread("DECK TREAD", "alu", -L, 0, y0, y1, z, .055), S.bolts("DECK BOLT", "stainless", [(x, y, z) for x in (-.06, -L + .06) for y in (y0 + .05, y1 - .05)], (0, 0, 1), .013, .005))
    b.add(*[rbox("DECK EDGE", "alu", (L, .004, .045), (-L / 2, y, z - .0265), .001, 0) for y in (-W + .002, W - .002)])
    for x in (-.12, -L + .12):
        b.add(rbox("DECK BEARER", "chassis", (.05, 2 * W - .06, .040), (x, 0, z - .027), .004, v.pick(1, 0, 0)))
    y = W + .022
    side_ladder(b, -L / 2, y, .46 - v.frame_z, z - .01)
    b.add(*[rbox("LADDER BRACKET", "chassis", (.040, .07, .008), (-L / 2 + q, y - .03, z - .035), .001, v.pick(1, 0, 0)) for q in (-.15, .15)])
    K.pipe(b, "DECK HAND RAIL", "stainless", [(-L + .05, W - .06, z), (-L + .05, W - .06, z + .80), (-L + .16, W - .06, z + .92), (-L + .32, W - .06, z + .92), (-L + .32, W - .06, z)], .016, .07, ends=False)
    if c:
        b.add(*[S.turned("HAND RAIL FOOT", "stainless", [(0, 0), (.036, 0), (.036, .006), (.018, .010), (0, .010)], (x, W - .06, z), (x, W - .06, z + 1), 18) for x in (-L + .05, -L + .32)])
    return b.done()


def cab_ladder(v):
    """A ladder beside the door up to the roof, on four feet; the top rung bent over the roof's edge as a grip."""
    b, c = Bench(v), v.close
    h, y, w = v.deep * .92, .062, min(.13, v.half - .016)
    for x in (-w, w):
        K.pipe(b, "LADDER RAIL", "stainless", [(x, y - .062, h + .02), (x, y, h - .03), (x, y, -h)], .013, .04, ends=False)
    n = max(4, round(2 * h / .29))
    for z in np.linspace(-h + .06, h - .10, n):
        z = float(z)
        b.rail("LADDER RUNG", "stainless", [(-w, y, z), (w, y, z)], .011, 10)
        if c:
            b.add(*[tube("LADDER RUNG GRIP", "rubber", [(q, y, z), (q + .012, y, z)], .0132, 8) for q in np.linspace(-w * .66, w * .56, 5)])
    if v.near:
        for x in (-w, w):
            for z in (-h * .72, h * .30):
                b.add(tube("LADDER FOOT", "stainless", [(x, -.01, z), (x, y, z)], .010, v.pick(12, 5, 3)), S.turned("LADDER FOOT", "rubber", [(0, -.012), (.024, -.012), (.024, .004), (.012, .008), (0, .008)], (x, 0, z), (x, 1, z), v.pick(16, 6, 4)))
    return b.done()


def broom_shovel(v):
    """Broom, shovel and a spade lying along the frame in a holder with two clamps and a strap."""
    b, c = Bench(v), v.close
    y, z, L = 1.10, -.21, 1.42
    if not v.near:
        b.block("BROOM AND SHOVEL", "wood", (L, .10, .20), (-L / 2, y, z), 0, 0)
        return b.done()
    b.boxes.append(((L, .12, .30), (-L / 2, y, z)))
    n = v.pick(12, 5, 3)
    # the holder: two uprights with forks, on arms from the frame
    for x in (-.34, -L + .30):
        b.add(rbox("TOOL HOLDER", "chassis", (.045, .008, .36), (x, y - .055, z + .02), .002, v.pick(1, 0, 0)), rbox("TOOL HOLDER ARM", "chassis", (.045, .62, .010), (x, y - .36, z + .175), .002, v.pick(1, 0, 0)))
        for k in range(3):
            zz = z + .11 - .11 * k
            b.add(rbox("TOOL HOLDER FORK", "chassis", (.030, .070, .006), (x, y - .018, zz - .022), .001, 0), rbox("TOOL HOLDER FORK", "chassis", (.030, .006, .030), (x, y + .018, zz - .010), .001, 0))
            if c:
                b.add(tube("TOOL STRAP", "rubber", [(x + .024, y - .05, zz + .02), (x + .024, y + .005, zz + .024), (x + .024, y + .026, zz + .002), (x + .024, y + .018, zz - .024)], .004, 6))
        if c:
            b.add(S.bolts("TOOL HOLDER BOLT", "steel", [(x, y - .050, z + .15), (x, y - .050, z - .12)], (0, 1, 0), .015, .008))

    def handle(zz, x0, x1, r=.014, mat="wood"):
        b.add(tube("TOOL HANDLE", mat, [(x0, y, zz), (x1, y, zz)], r, n))
        if c:
            b.add(S.turned("TOOL HANDLE END", mat, [(0, -.004), (r * .8, -.002), (r, .004), (r, .02), (0, .02)], (x0, y, zz), (x0 - 1, y, zz), 12))
    # the broom: its head stands up, red bristles
    zz = z + .11
    handle(zz, -.05, -L + .10)
    b.add(rbox("BROOM HEAD", "wood", (.050, .060, .42), (-L + .085, y, zz - .02), .010, v.pick(3, 1, 0)))
    if c:
        rows = [(yy, z0) for yy in (-.018, 0, .018) for z0 in np.linspace(-.19, .19, 17)]
        b.add(join([tube("BROOM BRISTLE", "red_hose", [(-L + .062, y + yy, zz - .02 + z0), (-L - .010, y + yy * 1.5, zz - .02 + z0 * 1.05)], .0085, 5) for yy, z0 in rows]))
    else:
        b.add(rbox("BROOM BRISTLE", "red_hose", (.075, .055, .40), (-L + .025, y, zz - .02), 0, 0))
    # the shovel: a pressed blade with a socket and a rim
    zz = z
    handle(zz, -.12, -L + .42)
    from .roof import shell
    b.add(shell("SHOVEL BLADE", "steel", lambda a, e: (-L + .36 - .30 * a, y + .010 - .036 * (1 - (2 * e - 1) ** 2) * (1 - .6 * a) + .03 * a, zz + (2 * e - 1) * .125 * (1 - .28 * a ** 4)), v.pick(11, 5, 3), v.pick(11, 5, 3), .003))
    b.add(S.turned("SHOVEL SOCKET", "steel", [(.016, 0), (.018, .002), (.021, .14), (.012, .22), (0, .22)], (-L + .55, y, zz), (-L, y, zz), v.pick(14, 6, 4)))
    # the crowbar under them
    zz = z - .11
    b.add(K.bent("CROWBAR", "lens_red", [(-.16, y, zz), (-L + .30, y, zz), (-L + .20, y, zz + .03), (-L + .17, y, zz + .07)], .011, .05, v.pick(10, 5, 3), v.pick(5, 2, 1)))
    return b.done()


def extinguisher(v):
    """A fire extinguisher in its box with a red lid and a clear window, or in the open in its holder."""
    b, c = Bench(v), v.close
    n = v.pick(28, 10, 6)
    y = 1.00
    if v.box == "box":
        x, z, H = -.18, -.33, .66
        if not v.near:
            b.block("EXTINGUISHER BOX", "lens_red", (.30, .27, H), (x, y + .02, z), 0, 0, far=True)
            return b.done()
        b.boxes.append(((.30, .27, H), (x, y + .02, z)))
        b.add(rbox("EXTINGUISHER BOX", "black", (.30, .19, H), (x, y - .02, z), .022, v.pick(4, 1, 0)))
        o = rounded([(-.15, -H / 2), (.15, -H / 2), (.15, H / 2), (-.15, H / 2)], .030, v.pick(5, 1, 1))
        b.add(plate("EXTINGUISHER BOX LID", "lens_red", [(x + p, z + q) for p, q in o], K.SIDE, y + .080, y + .150, .016 if c else 0))
        b.add(rbox("EXTINGUISHER BOX LATCH", "black", (.034, .016, .075), (x - .10, y + .155, z), .005, v.pick(2, 0, 0)))
        w = rounded([(-.055, -.10), (.055, -.10), (.055, .10), (-.055, .10)], .02, v.pick(4, 1, 1))
        b.add(plate("EXTINGUISHER SIGN", "plate_white", [(x + .02 + p, z + .10 + q) for p, q in w], K.SIDE, y + .150, y + .1512))
        b.add(plate("EXTINGUISHER SIGN", "lens_red", [(x + .02 + p, z + .10 + q) for p, q in ((-.018, -.075), (.022, -.075), (.022, .030), (.012, .050), (-.008, .050), (-.018, .030))], K.SIDE, y + .1512, y + .1522), plate("EXTINGUISHER SIGN", "lens_red", [(x + .02 + p, z + .10 + q) for p, q in ((-.030, .058), (.030, .058), (.030, .070), (-.030, .070))], K.SIDE, y + .1512, y + .1522))
        b.add(*[rbox("BOX ARM", "chassis", (.045, .48, .040), (x, y - .33, q), .004, v.pick(1, 0, 0)) for q in (-.12, -.48)])
        if c:
            b.add(*[tube("BOX HINGE", "steel", [(x + .150, y + .076, z + q - .03), (x + .150, y + .076, z + q + .03)], .009, 10) for q in (-.2, .2)])
        return b.done()
    x, z0 = -.16, -.62
    b.boxes.append(((.20, .20, .58), (x, y, z0 + .29)))
    b.add(S.turned("EXTINGUISHER", "lens_red", [(0, .012), (.060, .012), (.075, .022), (.080, .040), (.080, .400), (.074, .432), (.050, .458), (.022, .468), (0, .468)], (x, y, z0), (x, y, 9), n, 40))
    if v.near:
        b.add(S.turned("EXTINGUISHER FOOT", "black", [(.080, 0), (.083, 0), (.083, .035), (.080, .036)], (x, y, z0), (x, y, 9), n), S.turned("EXTINGUISHER NECK", "steel", [(0, .46), (.018, .46), (.018, .488), (.012, .492), (.012, .51), (0, .51)], (x, y, z0), (x, y, 9), v.pick(16, 6, 4)),
              rbox("EXTINGUISHER LEVER", "black", (.120, .018, .010), (x - .040, y, z0 + .512), .003, v.pick(1, 0, 0)), rbox("EXTINGUISHER LEVER", "lens_red", (.115, .020, .008), (x - .048, y, z0 + .536), .003, v.pick(1, 0, 0)).moved(t=(0, 0, 0)),
              S.hose("EXTINGUISHER HOSE", "rubber", [(x + .015, y, z0 + .49), (x + .070, y + .030, z0 + .47), (x + .094, y + .040, z0 + .34), (x + .092, y + .040, z0 + .16)], .008, v.pick(9, 5, 3), 5), S.turned("EXTINGUISHER NOZZLE", "black", [(.010, 0), (.017, .05), (.014, .05), (0, .02)], (x + .092, y + .040, z0 + .165), (x + .092, y + .04, -9), v.pick(12, 5, 3)),
              rbox("EXTINGUISHER LABEL", "plate_white", (.105, .002, .150), (x, y + .0795, z0 + .25), 0, 0))
        for q in (.10, .34):                                           # the straps of the holder
            a = np.linspace(-.5, math.pi + .5, v.pick(16, 8, 4))
            b.add(tube("EXTINGUISHER STRAP", "stainless", [(x + .083 * math.cos(t), y + .083 * math.sin(t), z0 + q) for t in a], .006, v.pick(6, 4, 3)))
        b.add(rbox("EXTINGUISHER HOLDER", "chassis", (.12, .010, .56), (x, y - .090, z0 + .27), .003, v.pick(1, 0, 0)), rbox("EXTINGUISHER HOLDER", "chassis", (.17, .17, .008), (x, y - .01, z0 - .004), .003, v.pick(1, 0, 0)), *[rbox("BOX ARM", "chassis", (.045, .46, .040), (x, y - .32, q), .004, v.pick(1, 0, 0)) for q in (-.13, -.42)])
        if c:
            b.add(tube("EXTINGUISHER GAUGE", "chrome", [(x + .016, y, z0 + .478), (x + .016, y + .016, z0 + .478)], .012, 14), tube("EXTINGUISHER PIN", "yellow_hose", [(x - .02, y + .010 + .013 * math.cos(t), z0 + .525 + .013 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)], .0018, 5, closed=True))
    return b.done()


def cones(v):
    """Traffic cones one in the other on a peg, held by a rubber strap."""
    b, c, k = Bench(v), v.close, int(v.number or 5)
    n = v.pick(28, 12, 6)
    x, y, z = -.21, 1.00, -.60
    if not v.near:
        b.block("CONES", "orange_plate", (.22, .22, .5 + .03 * k), (x, y, z + .25), 0, 0)
        return b.done()
    b.boxes.append(((.36, .36, .5 + .045 * k), (x, y, z + .25)))
    for i in range(k):
        q = z + .045 * i
        b.add(plate("CONE FOOT", "orange_plate", [(x + a, y + e) for a, e in rounded([(-.158, -.158), (.158, -.158), (.158, .158), (-.158, .158)], .045, v.pick(4, 1, 1))], K.TOP, q, q + .022, .005 if c else 0))
        top = i == k - 1
        for m, z0, z1 in ((("orange_plate", .02, .50),) if not top else (("orange_plate", .02, .17), ("plate_white", .17, .26), ("orange_plate", .26, .34), ("plate_white", .34, .42), ("orange_plate", .42, .50))):
            r = lambda h: .130 - .100 * h / .50                        # noqa: E731
            if top or c:
                b.add(S.turned("CONE", m, [(r(z0), z0), (r(z1 if top else .10), z1 if top else .10), *([(r(.50) - .012, .502), (r(.5) - .012, .47)] if z1 == .50 and top else [])], (x, y, q), (x, y, q + 9), n))
    b.add(rbox("CONE HOLDER", "chassis", (.35, .35, .008), (x, y, z - .006), .003, v.pick(1, 0, 0)), *[rbox("BOX ARM", "chassis", (.045, .50, .045), (x + q, y - .36, z - .03), .004, v.pick(1, 0, 0)) for q in (-.12, .12)], rbox("CONE HOLDER", "chassis", (.35, .008, .07), (x, y + .174, z + .025), .002, v.pick(1, 0, 0)),
          rbox("BOX ARM", "chassis", (.045, .010, .50), (x, .455, z + .22), .003, v.pick(1, 0, 0)))
    if c:
        h = z + .045 * (k - 1) + .42
        b.add(tube("CONE STRAP", "rubber", [(x, y - .170, z), (x, y - .10, h - .05), (x, y, h + .095), (x, y + .10, h - .05), (x, y + .170, z)], .006, 6))
    return b.done()


def water_can(v):
    """A water can with its tap and a soap dispenser beside it, in a tray under the bed."""
    b, c = Bench(v), v.close
    x, y, z, L, H = -.27, 1.01, -.36, .40, .29
    if not v.near:
        b.block("WATER CAN", "plate_white", (L, .22, H), (x, y, z), 0, 0)
        return b.done()
    b.boxes.append(((L, .24, H), (x, y, z)))
    b.add(rbox("WATER CAN", "plate_white", (L, .22, H), (x, y, z), .045, v.pick(5, 2, 0)))
    if c:
        b.add(*[rbox("WATER CAN RIB", "plate_white", (.022, .226, H * .70), (x + q, y, z), .010, 2) for q in (-.12, -.04, .04, .12)])
    b.add(S.turned("WATER CAN CAP", "mark_blue", [(0, 0), (.036, 0), (.036, .020), (.030, .025), (0, .025)], (x - .11, y, z + H / 2 - .002), (x - .11, y, 9), v.pick(24, 8, 5)),
          K.bent("WATER CAN GRIP", "plate_white", [(x - .02, y, z + H / 2 - .01), (x - .01, y, z + H / 2 + .04), (x + .13, y, z + H / 2 + .04), (x + .14, y, z + H / 2 - .01)], .011, .025, v.pick(10, 5, 3), v.pick(4, 1, 1)),
          tube("WATER TAP", "mark_blue", [(x + .10, y + .10, z - .095), (x + .10, y + .155, z - .095)], .012, v.pick(12, 5, 3)), tube("WATER TAP", "mark_blue", [(x + .10, y + .150, z - .085), (x + .10, y + .150, z - .135)], .010, v.pick(12, 5, 3)), rbox("WATER TAP GRIP", "mark_blue", (.050, .010, .012), (x + .10, y + .143, z - .066), .003, v.pick(1, 0, 0)),
          rbox("WATER CAN TRAY", "chassis", (.52, .26, .005), (x, y, z - H / 2 - .003), .001, 0), *[rbox("WATER CAN TRAY", "chassis", (.52, .005, .055), (x, y + s * .130, z - H / 2 + .022), .001, 0) for s in (1, -1)], *[rbox("WATER CAN TRAY", "chassis", (.005, .26, .055), (x + s * .260, y, z - H / 2 + .022), .001, 0) for s in (1, -1)],
          *[rbox("BOX ARM", "chassis", (.045, .48, .040), (x + q, y - .30, z - H / 2 - .026), .004, v.pick(1, 0, 0)) for q in (-.16, .16)], rbox("BOX ARM", "chassis", (.045, .010, .30), (x + .16, .455, z), .003, v.pick(1, 0, 0)), rbox("BOX ARM", "chassis", (.045, .010, .30), (x - .16, .455, z), .003, v.pick(1, 0, 0)))
    b.add(*[tube("WATER CAN STRAP", "stainless", [(x + q, y - .132, z - H / 2 + .03), (x + q, y - .122, z + H / 2 - .01), (x + q, y - .08, z + H / 2 + .006), (x + q, y + .08, z + H / 2 + .006), (x + q, y + .122, z + H / 2 - .01), (x + q, y + .132, z - H / 2 + .03)], .004, v.pick(6, 4, 3)) for q in (-.165, .165)])
    b.add(rbox("SOAP BOX", "black", (.06, .07, .12), (x + .235, y + .03, z - .05), .010, v.pick(2, 0, 0)))
    return b.done()


MODULES = (
    Thing("deck", "Chequer-plate deck with a ladder", deck, weight=2, where="behind", asks=("frame_z",), fields=(Number("width", "Width", .40, 1.0, .1),), room=lambda v: (v.width or .60) + .04, high=lambda v: 1.03, mass=.04, types=(*LONG, *OLD), uses=("container", "curtain", "cold", "steel")),
    Thing("ladder", "Ladder beside the door", cab_ladder, version=2, weight=1, where="door", mount="door", asks=("half", "deep"), area=lambda v: ((-min(.15, v.half), min(.15, v.half), -v.deep, v.deep),), show="", types=(*WORK, *LONG, *OLD), uses=(*BUILD, "heavy", "timber")),
    Thing("broom_shovel", "Broom, shovel and crowbar", broom_shovel, weight=2, room=lambda v: 1.48, mass=.02, types=(*WORK, *OLD, "town", "long_square"), uses=(*BUILD, *DUTY, "animals", "powder", "timber")),
    Thing("extinguisher", "Fire extinguisher", extinguisher, weight=2, room=lambda v: .36, most=2, fields=(Field("box", "Holder", (Option("box", "In a red box", 4), Option("open", "In the open", 2))),), mass=.02, types=(), uses=("fuel", "container", *BUILD, "heavy")),
    Thing("cones", "Traffic cones", cones, weight=1.5, room=lambda v: .44, fields=(Number("number", "How many", 2, 5, 1, ""),), mass=.02, types=(*WORK, *TOWN), uses=(*DUTY, "heavy", "builder", "parcels")),
    Thing("water_can", "Water can with a tap", water_can, weight=1.5, room=lambda v: .56, mass=.04, types=(), uses=("animals", "timber", *BUILD, "curtain", "cold")),
)
