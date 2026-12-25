"""Market and food van (task 0887e): the right side opens as a flap over the counter; behind it a kitchen or a cooled counter."""
from __future__ import annotations

import math

import numpy as np

from ..bodies import _closed as C
from ..bodies._closed import FLOOR
from ..kit import rect
from ._kit import BUFFER, LOW_ASKS, Number, Shell, body, high, one

W = 2.16


def tall(v):
    return v.height or 2.25


def low(v):
    return v.form == "platform"


def hatch(v, b):
    """(d0, d1, z0, z1) of the opening: its sill at the height asked for above the road."""
    wide = min(3.0, max(1.6, v.length - .95))
    d0 = (v.length - wide) / 2 + .06
    z0 = max(FLOOR + .35, (v.counter or 1.15) - v.frame_z + b.down)
    return d0, d0 + wide, z0, min(b.top - .20, z0 + 1.15)


def flap(b, hole, is_open):
    """The flap and what it carries: frame, seal, two gas springs, an edge light; a counter that folds out under it."""
    d0, d1, z0, z1 = hole
    y = b.h - .012
    b.across("FLAP FRAME", "alu", rect(d0 - .04, z0 - .04, d1 + .04, z1 + .04, .02, 2), y - .050, y + .006, both=True, holes=(rect(d0, z0, d1, z1, .012, 2),))
    b.across("SALES FLAP", "body", rect(d0 - .015, z0 + .004, d1 + .015, z1 + .025, .015, 2), y + .007, y + .035, both=True, node="flap_l")
    if b.near:
        b.across("FLAP LINING", "plate_white", rect(d0 + .03, z0 + .05, d1 - .03, z1 - .05, .015, 1), y + .001, y + .007, both=True, node="flap_l")
        for q in (d0 + .5, d1 - .5):
            b.box("FLAP LOCK", "stainless", (q - .05, q + .05), (y + .034, y + .050), (z0 + .05, z0 + .10), .006, both=True, node="flap_l")
        b.rod("FLAP HINGE", "alu", [(d0 - .01, y + .030, z1 + .034), (d1 + .01, y + .030, z1 + .034)], .012, 8, both=True)
    turn = 98.0
    b.hinge("flap_l", (0, y + .030, z1 + .034), "x", turn, 1.0 if is_open else 0.0)
    a = math.radians(turn)
    if is_open:
        for q in (d0 + .035, d1 - .035):                                  # gas springs from the frame to the flap's middle
            foot = (q, y - .015, z1 - .50)
            r = .62
            tip = (q, y + .030 + r * math.sin(a) * 1.0, z1 + .034 - r * math.cos(a) - .02)
            m = tuple(f + (t - f) * .52 for f, t in zip(foot, tip))
            b.rod("GAS SPRING", "black", [foot, m], .013, 8, both=True)
            b.rod("GAS SPRING ROD", "chrome", [m, tip], .006, 6, both=True)
        b.box("COUNTER SHELF", "stainless", (d0 + .02, d1 - .02), (y + .005, y + .34), (z0 - .035, z0 - .005), .008, both=True)
        for q in (d0 + .3, (d0 + d1) / 2, d1 - .3) if b.near else ():
            b.across("SHELF BRACKET", "stainless", [(q - .012, z0 - .036), (q + .012, z0 - .036), (q + .012, z0 - .22), (q - .012, z0 - .22)], y + .002, y + .030, both=True)
            b.rod("SHELF BRACKET", "stainless", [(q, y + .02, z0 - .20), (q, y + .28, z0 - .038)], .009, 6, both=True)


def kitchen(b, v, hole, side):
    """Seen through the open flap: the counter, cooking on the far wall, a hood, a price board, lamps under the roof."""
    d0, d1, z0, z1 = hole
    s, h = side, b.h
    f = lambda a, c: (s * a, s * c)                                       # noqa: E731
    z = max(z0 - .02, FLOOR + .85)
    b.box("COUNTER", "stainless", (d0 - .10, d1 + .10), f(h - .62, h - .07), (z - .04, z), .006)
    b.box("COUNTER FRONT", "plate_white", (d0 - .10, d1 + .10), f(h - .60, h - .09), (FLOOR, z - .042), 0, seg=0)
    b.box("BACK COUNTER", "stainless", (.25, b.L - .30), f(-h + .06, -h + .62), (FLOOR + .84, FLOOR + .88), .006)
    b.box("BACK CUPBOARD", "plate_white", (.25, b.L - .30), f(-h + .06, -h + .58), (FLOOR, FLOOR + .84), 0, seg=0)
    top = FLOOR + .88
    if not b.near:
        return
    for d in np.arange(.25, b.L - .35, .60):
        b.box("CUPBOARD JOINT", "dark", (d - .003, d + .003), f(-h + .575, -h + .584), (FLOOR + .10, FLOOR + .82), 0, seg=0)
        b.box("CUPBOARD GRIP", "steel", (d + .08, d + .24), f(-h + .58, -h + .60), (FLOOR + .74, FLOOR + .76), .004)
    if v.sells == "hot":
        m = (d0 + d1) / 2
        b.box("GRILL", "stainless", (m - .60, m), f(-h + .10, -h + .60), (top, top + .16), .010)
        b.box("GRILL PLATE", "dark", (m - .56, m - .04), f(-h + .14, -h + .56), (top + .155, top + .165), 0, seg=0)
        b.box("FRYER", "stainless", (m + .06, m + .60), f(-h + .10, -h + .60), (top, top + .22), .010)
        for q in (m + .20, m + .46):
            b.box("FRYER BASIN", "dark", (q - .10, q + .10), f(-h + .18, -h + .50), (top + .215, top + .225), 0, seg=0)
            b.box("FRYER BASKET", "steel", (q - .008, q + .008), f(-h + .46, -h + .74), (top + .25, top + .27), .004)
        b.across("HOOD", "stainless", [(m - .75, b.top - .20), (m + .75, b.top - .20), (m + .70, b.top - .52), (m - .70, b.top - .52)], *sorted(f(-h + .06, -h + .72)))
        b.box("HOOD EDGE", "stainless", (m - .77, m + .77), f(-h + .05, -h + .76), (b.top - .56, b.top - .51), .006)
    else:                                                                # a glass counter with crates of fruit or cheese in it
        b.box("SHOW TRAY", "plate_white", (d0 + .05, d1 - .05), f(h - .58, h - .12), (z + .001, z + .05), .006)
        g = np.random.default_rng(17)
        for d in np.arange(d0 + .10, d1 - .30, .32):
            b.box("SHOW CRATE", "wood", (d, d + .29), f(h - .55, h - .15), (z + .051, z + .13), .004)
            b.box("GOODS", ("lens_red", "yellow_hose", "mark_green", "orange_plate", "tape")[int(g.integers(5))], (d + .02, d + .27), f(h - .53, h - .17), (z + .10, z + .165), .02)
        b.box("SHOW GLASS", "clear", (d0 + .05, d1 - .05), f(h - .112, h - .104), (z, z + .30), 0, seg=0)
        b.box("SHOW GLASS", "clear", (d0 + .05, d1 - .05), f(h - .46, h - .104), (z + .30, z + .308), 0, seg=0)
    for k, q in enumerate((d0 + .25, d1 - .85)):                          # two price boards without words
        b.box("PRICE BOARD", "dark", (q, q + .60), f(-h + .055, -h + .075), (b.top - .85, b.top - .45), .006)
        for j in range(4):
            b.box("PRICE LINE", "plate_white", (q + .05, q + .32 + .05 * ((j + k) % 3)), f(-h + .075, -h + .078), (b.top - .54 - .08 * j, b.top - .52 - .08 * j), 0, seg=0)
            b.box("PRICE LINE", "yellow_hose", (q + .47, q + .55), f(-h + .075, -h + .078), (b.top - .54 - .08 * j, b.top - .52 - .08 * j), 0, seg=0)


def make(v):
    b = Shell(v, tall(v), W, low=low(v))
    is_open = v.open in ("flap", "all")
    b.floor("alu")
    C.front(b)
    hole = hatch(v, b)
    where = {"right": (-1,), "left": (1,), "both": (1, -1)}[v.side]
    for s in (1, -1):
        with b.only(s):
            b.side((hole,) if s in where else ())
            if s in where:
                flap(b, hole, is_open)
    C.roof(b)
    C.rear(b, "double", v.open == "all", bars=1, hinges=3)
    C.tape(b, b.h - .009, .30 + b.mid + b.arch if b.low else .188)
    if is_open:
        kitchen(b, v, hole, where[0])
        for q in (hole[0] + .4, hole[1] - .4):
            b.lamp("COUNTER LAMP", f"work_{'a' if q < b.L / 2 else 'b'}", "work", (.50, .06, .03), (-q, where[0] * (b.h - .30), b.top - .16), (0, 0, -1), .008, "white_lamp")
    if b.near:                                                           # a vent on the roof
        b.box("ROOF VENT", "alu", (.55, .95), (-.20, .20), (b.top - .02, b.top + .10), .02)
    e = min(3.0, .66 * b.L)
    m = b.finish(logo=False)
    m.logo = [(-where[0], -b.L / 2, b.top - .85 - b.down, e, .8, b.h - .0115)] if len(where) == 1 else []
    return m


MODULE = body("food", "Market and food van", make, weight=1.2, length=(2.9, 4.8, .05, 3.9), gives=("closed", "sells"), needs=(), asks=LOW_ASKS,
              fields=(one("sells", "Sells", ("hot", "Hot food", 2), ("market", "Fruit, cheese, bread", 1)), one("side", "Opens", ("right", "On the right", 4), ("left", "On the left", 1), ("both", "On both sides", .3)),
                      Number("counter", "Counter above the road", 1.10, 1.45, .05), high(2.10, 2.45),
                      one("open", "Stands", ("closed", "Closed", 6), ("flap", "Flap up, open for customers", 0), ("all", "Flap up, rear doors open", 0))),
              high=lambda v: tall(v) + .11, reach=lambda v: BUFFER, width=lambda v: W + (.05 if v.open == "closed" else 2.55), mass=lambda v: .35 + .16 * v.bed, least=lambda v: .15, standing=lambda v: v.open != "closed")
