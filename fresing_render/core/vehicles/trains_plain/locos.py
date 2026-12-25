"""Bodies of locomotives as plain shapes (task 0905a)."""
from __future__ import annotations

from ..train_frame import Body, Field, Number, Option
from ..trains._kit import Bench, shell, sized

LOCO = ("rail_loco",)


def tank(s, v, z0, z1, share=.8, name="FUEL TANK"):
    """What hangs between the bogies: a tank, a transformer."""
    L = v.low * share
    if L > .8:
        x = (v.front_x + v.rear_x) / 2
        s.box(name, "chassis", (x - L / 2, x + L / 2), (-1.2, 1.2), (z0, z1), .05)


def box(v):
    s, h, L = Bench(v, 0), v.high, v.length
    s.section("BODY SHELL", "body", shell(v.wide, v.floor - .1, h, .45), -L / 2, L / 2)
    s.box("UNDERFRAME", "chassis", (-L / 2, L / 2), (-v.wide / 2 + .1, v.wide / 2 - .1), (v.floor - .3, v.floor - .08), .01, 1)
    n = max(2, round(L / 3.2))
    for k in range(n):
        x = -L / 2 + L * (k + .5) / n
        if v.near:
            s.box("SIDE GRILLE", "chassis", (x - 1.1, x + 1.1), (v.wide / 2 - .02, v.wide / 2 + .012), (h - 1.0, h - .66), .01, 1, both=True)
    tank(s, v, .42, v.floor - .3)
    s.boxes.append(((L, v.wide, h - v.floor + .3), (0, 0, (h + v.floor - .3) / 2)))
    return s.ready()


CAB_AT = {"middle": .0, "rear": -.26, "front": .36, "end": -.42}


def hood(v):
    s, L, z, h = Bench(v, 0), v.length, v.floor, v.high
    s.box("WALKWAY", "chassis", (-L / 2, L / 2), (-v.wide / 2, v.wide / 2), (z - .28, z), .01, 1)
    long = v.cab_long
    cx = max(-L / 2 + long / 2, min(L / 2 - long / 2, CAB_AT[v.cab] * L))
    s.box("CAB SHELL", "body", (cx - long / 2, cx + long / 2), (-v.wide / 2 + .03, v.wide / 2 - .03), (z, h), .06, 2, far=True)
    glass = (z + (h - z) * .52, z + (h - z) * .84)
    for k in (1, -1):
        s.box("CAB SCREEN GLASS", "gloss", (cx + k * long / 2 - .02, cx + k * long / 2 + .012), (-v.wide / 2 + .25, v.wide / 2 - .25), glass, .01, 1)
    s.box("CAB SIDE GLASS", "gloss", (cx - long / 2 + .25, cx + long / 2 - .25), (v.wide / 2 - .05, v.wide / 2 - .018), glass, .01, 1, both=True)
    top, w = z + (h - z) * v.hood_high, v.hood_wide / 2
    for a, b in ((cx + long / 2, L / 2 - .1), (-L / 2 + .1, cx - long / 2)):
        if b - a > .5:
            s.box("HOOD SHELL", "body", (a, b), (-w, w), (z, top), .06, 2, far=True)
            if v.near and b - a > 1.5:
                n = max(1, int((b - a) / 1.1))
                for k in range(n):
                    x = a + (b - a) * (k + .5) / n
                    s.box("HOOD DOOR", "body", (x - .45, x + .45), (w - .01, w + .012), (z + .15, top - .25), .01, 1, both=True)
                s.box("HOOD GRILLE", "dark", (b - 1.3 if b > cx else a + .2, b - .2 if b > cx else a + 1.3), (-w + .15, w - .15), (top - .01, top + .02), .01, 1)
    y = v.wide / 2 - .03
    for k in (1, -1):
        s.rail("HAND ASKS", "yellow_hose", [(-L / 2 + .05, k * y, z + 1.05), (L / 2 - .05, k * y, z + 1.05)], .018, 8)
        if v.near:
            for q in range(int(L / 1.6) + 1):
                x = -L / 2 + .05 + (L - .1) * q / int(L / 1.6)
                s.rail("HAND ASKS", "yellow_hose", [(x, k * y, z), (x, k * y, z + 1.05)], .015, 6)
    tank(s, v, .42, z - .28)
    return s.ready()


def steam(v):
    s, L, h = Bench(v, 0), v.length, v.high
    z, r = v.floor + v.boiler / 2 + .55, v.boiler / 2
    cab, front = L * .17, L / 2
    s.box("FRAME", "chassis", (-L / 2, L / 2), (-.62, .62), (v.floor - .5, v.floor), .01, 1)
    s.drum("BOILER", "body", [(0, -L / 2 + cab), (r, -L / 2 + cab), (r, front - .15), (r * .9, front), (0, front)], (0, 0, z), n=(64, 36, 12))
    s.boxes.append(((L - cab, 1.7 * r, 1.9 * r), (cab / 2, 0, z)))
    s.box("CAB SHELL", "body", (-L / 2, -L / 2 + cab), (-v.wide / 2 + .05, v.wide / 2 - .05), (v.floor, h), .08, 2, far=True)
    s.box("CAB SIDE GLASS", "gloss", (-L / 2 + cab * .3, -L / 2 + cab * .8), (v.wide / 2 - .06, v.wide / 2 - .038), (h - 1.25, h - .5), .01, 1, both=True)
    s.drum("CHIMNEY", "black", [(0, z), (.26, z), (.3, h), (0, h)], (front - .9, 0, 0), "z", (32, 20, 8))
    s.drum("DOME", "body", [(0, z), (.38, z), (.38, h - .35), (.2, h - .1), (0, h - .1)], (front - 3.2 if L > 8 else 0, 0, 0), "z", (32, 20, 8))
    s.box("RUNNING BOARD", "chassis", (-L / 2 + cab, front - .3), (r * .7, v.wide / 2 - .1), (v.floor + .32, v.floor + .37), .01, 1, both=True)
    s.box("CYLINDER", "chassis", (front - 1.5, front - .5), (.8, v.wide / 2 - .08), (.55, 1.2), .15, both=True)
    s.lamps_three(front + .02, 1.6, min(h - .4, z + r * .9), .8, end="front")
    return s.ready()


def cart(v):
    """A small engine for the field railway: a bonnet, a seat under a roof."""
    s, L, z = Bench(v, 0), v.length, v.floor
    w = v.wide / 2
    s.box("FRAME", "chassis", (-L / 2, L / 2), (-w, w), (z - .3, z), .02)
    s.box("BONNET SHELL", "body", (-L * .05, L / 2 - .05), (-w * .7, w * .7), (z, z + .75), .06, far=True)
    s.box("CAB SHELL", "body", (-L / 2 + .05, -L * .12), (-w * .95, w * .95), (z, z + .8), .03, far=True)
    s.box("CAB ROOF", "body", (-L / 2, -L * .02), (-w, w), (v.high - .06, v.high), .02, far=True)
    for x in (-L / 2 + .08, -L * .08):
        for k in (1, -1):
            s.rail("CAB POST", "black", [(x, k * w * .9, z + .7), (x, k * w * .9, v.high - .03)], .02, 6)
    s.lamp_at("head", "white", (L / 2 - .04, 0, z + .5), (.04, .16, .16), end="front")
    return s.ready()


ASKS = ("wide", "floor", "high", "length", "front_x", "rear_x", "low")

MODULES = (
    Body("loco_box", "One long box", box, weight=6, kinds=LOCO, length=(10.0, 25.0, .01, 18.98), over=4.6, clear=lambda v: v.bed - .1, belly=lambda v: v.bed - .75, waist=lambda v: v.bed + .75, gives=("box",),
         roof=lambda v: ((v.length / 2 - .1, -v.length / 2 + .1),), mass=lambda v: 2.4 * v.length,
         usual={"body_across": 3.0, "body_bed": 1.3, "body_top": 3.9, "gear": "electric", "head": "loco_cab", "tail": "loco_cab"}, **sized(ASKS)),
    Body("loco_hood", "Hood and one cab", hood, weight=4, kinds=LOCO, length=(6.0, 23.5, .01, 14.7), over=3.7, clear=lambda v: v.bed - .28, belly=lambda v: v.bed - .75, waist=lambda v: v.bed + .5, gives=("hood",),
         mass=lambda v: 2.6 * v.length,
         usual={"body_across": 3.08, "body_bed": 1.45, "body_top": 4.22, "body_cab_long": 2.4, "body_hood_high": .62, "body_hood_wide": 1.7, "gear": "diesel", "head": "balcony", "tail": "balcony"},
         **sized(ASKS, fields=(Field("cab", "Cab", (Option("rear", "Behind the middle"), Option("middle", "In the middle"), Option("front", "At the front"), Option("end", "At the rear"))),
                               Number("cab_long", "Cab's length", 1.4, 4.5, .1), Number("hood_high", "Hood's height beside the cab's", .3, 1.0, .01, ""), Number("hood_wide", "Hood's width", 1.0, 3.0, .05)))),
    Body("loco_steam", "Steam: boiler and cab", steam, weight=.4, kinds=LOCO, length=(5.0, 18.0, .01, 13.9), over=5.0, clear=None, waist=lambda v: v.bed + 1.0, gives=("steam",), mass=lambda v: 3.4 * v.length,
         usual={"body_across": 3.0, "body_bed": 1.55, "body_top": 4.4, "body_boiler": 1.7, "gear": "stiff", "gear_axles": "5", "gear_wheel": 1.4, "under": "middle", "head": "wall", "tail": "wall"},
         **sized(ASKS, fields=(Number("boiler", "Boiler across", .7, 2.2, .05),))),
    Body("loco_cart", "Small engine, open cab", cart, weight=.2, kinds=LOCO, length=(1.8, 5.0, .01, 3.2), over=1.6, clear=lambda v: v.bed - .15, waist=lambda v: v.bed + .4, gives=("cart",), mass=lambda v: .8 * v.length,
         usual={"body_across": 1.1, "body_bed": .62, "body_top": 2.0, "gear": "tipcart", "gear_motor": "yes", "under": "middle", "gauge": "600", "front": "link", "rear": "link", "head": "wall", "tail": "wall"},
         **sized(ASKS, across=(.8, 1.8), bed=(.4, 1.0), top=(1.2, 3.0))),
)
