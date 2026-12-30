"""Food truck and market stall (task 0893b): a serving flap held up over a counter, a kitchen or a cooled display behind it, a hood with its chimney, gas bottles.
Sizes: ``tasks/0893/REF-closed-more.md``."""
from __future__ import annotations

import numpy as np

from ..truck_frame import Body, Field, Number, Option
from . import _places as S, _rooms as R
from ._closed import FLOOR, SUB, W, Closed, bearing, height
from ._inside import MORE

LAMPS = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}
UP = 1.02                                # the counter above the floor


def high(v) -> float:
    return v.height or 2.40


def deep(v) -> float:
    return (v.counter or 35) / 100


def make(v):
    b = Closed(v, high(v))
    s = 1 if v.side == "left" else -1
    things, holes, _ = R.shell(b, v, rear=True, floor="alu")
    serving = [i for i in things.on("left" if s > 0 else "right") if i.sort == "flap" and S.share(v, i) > 0]
    if S.shows(v):
        kitchen(b, v, holes, s) if v.kind == "food" else display(b, v, things, holes, s)
        R.lamps(b, 2, .45)
    for i in serving:                                                        # the counter folds down outside under the open flap
        with b.only(s):
            z = S.BASE + i.up - .02
            y = b.h - .012
            b.box("COUNTER", "stainless", (i.at + .02, i.end - .02), (y - .35, y + deep(v) + .02), (z - .034, z), .006, both=True)
            if b.near:
                for d in np.linspace(i.at + .20, i.end - .20, max(2, round(i.wide / .9))):
                    b.across("COUNTER ARM", "alu", [(d - .012, z - .035), (d + .012, z - .035), (d + .012, z - .24), (d - .012, z - .24)], y + .004, y + .022, both=True)
                    b.rod("COUNTER ARM", "alu", [(d, y + .012, z - .23), (d, y + deep(v) - .04, z - .040)], .009, 8, both=True)
                b.box("MENU BOARD", "black", (i.end + .10, i.end + .62), (y - .004, y + .014), (z + .02, z + .82), .006, both=True) if i.end + .75 < b.L - .1 and not [h for h in holes["left" if s > 0 else "right"] if h[0] < i.end + .7 and h[1] > i.end + .05] else None
                for k, d in enumerate(np.arange(i.at + .15, i.end - .10, .24 if b.v.close else .48)):               # a string of bulbs under the flap's upper edge
                    b.rod("BULB", "white_lamp", [(d, y - .025, z + i.high + .04), (d, y - .025, z + i.high - .06)], (.012, .026), 8, both=True)
    if v.kind == "food" and b.near and v.chimney == "yes":
        d = b.L * .5
        b.rod("CHIMNEY", "stainless", [(d, -s * .55, b.top - .02), (d, -s * .55, b.top + .14)], .11, 18)
        b.rod("CHIMNEY", "stainless", [(d, -s * .55, b.top + .15), (d, -s * .55, b.top + .165)], .16, 18)
        b.rod("CHIMNEY", "stainless", [(d + .08, -s * .55, b.top + .12), (d + .08, -s * .55, b.top + .155)], .008, 6)
    if v.open != "closed":
        R.stairs(b, v, things)
        if v.legs == "yes":
            R.legs(b, (.25, b.L - .35))
    return R.finish(b, v, things)


def kitchen(b, v, holes, s):
    """Along the wall across from the flap: cooker, fryer, grill, sink, fridge; a hood over them; a worktop under the flap."""
    z, y = FLOOR + .90, b.h - R.IN
    with b.only(-s):
        far = holes["left" if s < 0 else "right"]
        free = max(S.spans(.14, b.L - .16, far, FLOOR, z + .1), key=lambda q: q[1] - q[0], default=(0, 0))
        a, e = free
        if e - a > 1.5:
            R.cupboards(b, a, e, FLOOR + .06, z - .038, .62, mat="stainless", wide=.75)
            R.bench_top(b, a, e, z, .66, "stainless")
            R.sink(b, a + .35, z, deep=.62)
            if b.near:
                q = a + .85
                for k in range(4):                                           # the cooker's plates
                    b.rod("HOT PLATE", "black", [(q + .18 + .34 * (k % 2), y - .19 - .28 * (k // 2), z - .001), (q + .18 + .34 * (k % 2), y - .19 - .28 * (k // 2), z + .010)], .115, 18, both=True)
                if e - a > 2.6:
                    b.box("GRILL", "castiron", (q + .85, q + 1.45), (y - .56, y - .06), (z - .001, z + .06), .010, both=True)
                    b.box("GRILL", "stainless", (q + .85, q + 1.45), (y - .06, y - .02), (z - .001, z + .20), .004, both=True)
                    for w in np.arange(q + .89, q + 1.44, .055 if b.v.close else .11):
                        b.box("GRILL BAR", "black", (w - .009, w + .009), (y - .54, y - .08), (z + .058, z + .068), 0, both=True, seg=0)
                b.across("HOOD", "stainless", [(q - .02, b.top - .10), (q - .02, z + .95), (min(e, q + 1.6), z + .95), (min(e, q + 1.6), b.top - .10)], y - .52, y + .002, both=True)
                b.box("HOOD EDGE", "stainless", (q - .05, min(e + .02, q + 1.63)), (y - .70, y + .002), (z + .88, z + .96), .004, both=True)
                if e - q > 2.3:
                    b.box("FRIDGE", "stainless", (e - .66, e), (y - .66, y + .001), (z - .001, b.top - .35), .006, both=True)
                    b.box("FRIDGE GRIP", "black", (e - .60, e - .575), (y - .69, y - .655), (z + .30, z + .75), .004, both=True)
    with b.only(s):
        near = holes["left" if s > 0 else "right"]
        for a, e in S.spans(.14, b.L - .16, [h for h in near if h[2] < FLOOR + .4], FLOOR, z):
            if e - a > .8:
                R.cupboards(b, a, e, FLOOR + .06, FLOOR + UP - .075, .46, mat="stainless", wide=.8)
                R.bench_top(b, a, e, FLOOR + UP - .038, .50, "stainless")
    if b.near and v.gas == "yes":
        for k in range(2):
            d = .30 + .33 * k
            b.rod("GAS BOTTLE", "red_hose", [(d, 0, FLOOR), (d, 0, FLOOR + .50)], .15, 18)
            b.rod("GAS BOTTLE", "red_hose", [(d, 0, FLOOR + .49), (d, 0, FLOOR + .57)], (.15, .05), 18)
            b.rod("GAS BOTTLE", "grey", [(d, 0, FLOOR + .56), (d, 0, FLOOR + .66)], .065, 12)


def display(b, v, things, holes, s):
    """A cooled glass counter with goods under the flap, shelves behind the seller."""
    y = b.h - R.IN
    with b.only(s):
        for i in things.on("left" if s > 0 else "right"):
            if i.sort != "flap":
                continue
            a, e, z = i.at + .04, i.end - .04, S.BASE + i.up - .02
            b.box("DISPLAY", "plate_white", (a, e), (y - .90, y - .02), (FLOOR + .06, z - .035), .004, both=True)
            if not b.near:
                continue
            b.across("DISPLAY SIDE", "plate_white", [(a, z), (a + .02, z), (a + .02, z + .30), (a, z + .30)], y - .88, y - .36, both=True)
            b.across("DISPLAY SIDE", "plate_white", [(e - .02, z), (e, z), (e, z + .30), (e - .02, z + .30)], y - .88, y - .36, both=True)
            b.box("DISPLAY FLOOR", "stainless", (a, e), (y - .90, y - .34), (z - .036, z + .006), .002, both=True)
            b.run("DISPLAY GLASS", "clear", [(y - .350, z), (y - .344, z), (y - .394, z + .32), (y - .60, z + .345), (y - .60, z + .338), (y - .399, z + .314)], a, e, both=True)
            for k, d in enumerate(np.arange(a + .10, e - .28, .30)):         # trays with goods
                b.box("TRAY", "stainless", (d, d + .26), (y - .84, y - .42), (z + .005, z + .035), .004, both=True)
                b.box("GOODS", ("mark_green", "red_hose", "yellow_hose", "wood")[k % 4], (d + .02, d + .24), (y - .82, y - .44), (z + .030, z + .075 + .02 * (k % 3)), .020, both=True, seg=2 if b.v.close else 1)
    with b.only(-s):
        far = holes["left" if s < 0 else "right"]
        for z in (FLOOR + .55, FLOOR + 1.00, FLOOR + 1.45) if b.near else ():
            for a, e in S.spans(.20, b.L - .20, far, z, z + .3):
                b.box("SHELF", "wood", (a, e), (y - .34, y + .001), (z, z + .024), .004, both=True)
                for k, d in enumerate(np.arange(a + .06, e - .36, .42)):
                    b.box("GOODS", ("carton", "wood", "yellow_hose")[(k + int(z * 9)) % 3], (d, d + .34), (y - .31, y - .04), (z + .023, z + .20 + .05 * (k % 2)), .006, both=True)


def walls(v, lay):
    return S.walls(v, lay, high(v), W)


def stands(v):
    s, L = v.side, v.bed
    room = SUB + high(v) - .22 - S.BASE
    n = 2 if v.flaps == "two" else 1
    wide = round(min(4.4, (L - 1.0 - .30 * (n - 1)) / n), 2) if v.kind == "market" or n > 1 else round(min(3.0, L - 1.3), 2)
    a = round((L - n * wide - .30 * (n - 1)) / 2, 2)
    out = [["flap", {"wall": s, "at": round(a + k * (wide + .30), 2), "up": UP - .03, "wide": wide, "high": round(min(1.15, room - UP - .02), 2), "hinge": "top"}] for k in range(n)]
    out.append(["door", {"wall": "rear", "at": .84, "wide": .80, "high": round(min(1.95, room), 2)}])
    return out


FIELDS = (Field("kind", "Sells", (Option("food", "Hot food: a kitchen inside", 2), Option("market", "Market goods: a glass counter", 2))), Field("side", "Serving flap", (Option("right", "On the right", 3), Option("left", "On the left", 1))),
          Field("flaps", "Flaps", (Option("one", "One", 3), Option("two", "Two", 1))), Field("open", "Stands", (Option("closed", "Closed", 12), Option("side", "Flap up", 0), Option("all", "Open for customers", 0))),
          height(2.2, 2.8), S.PLACES,
          Number("counter", "Counter outside, depth", 20, 60, 5, "cm", True, MORE), Field("chimney", "Chimney", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE),
          Field("gas", "Gas bottles", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE), Field("legs", "Legs on the road", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE))
MODULE = Body("food_truck", "Food truck, market stall", make, version=1, weight=0, fields=FIELDS, length=(3.8, 8.4, .05, 4.8), high=lambda v: SUB + high(v) + max(S.tops(v), .18 if v.kind == "food" and v.chimney == "yes" else 0), width=lambda v: W,
              floor_at=FLOOR, bearing=bearing, gives=("closed",), mass=lambda v: 1.2 + .30 * v.bed, asks=("bed", "frame_z"), usual=LAMPS, standing=lambda v: v.open != "closed", reach=lambda v: .85 if v.open == "all" else 0.0, walls=walls, stands=stands, fitted=True, says=lambda v: {"counter": 35})
