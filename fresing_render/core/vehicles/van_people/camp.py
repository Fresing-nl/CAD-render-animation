"""What makes a van a camper (task 0887g): kitchen, wardrobe, washroom, beds, a table, a lifting roof, a high top, an awning, a roof window."""
from __future__ import annotations

import math

import numpy as np

from ..chassis._kit import Bench
from ..kit import part, rbox, revolve, rounded, smooth, box_cage, tris, tube
from ..spec import Field, Number, Option
from ..van_frame import Thing
from ._draw import cupboard

WOOD = Field("wood", "Cupboards", (Option("oak", "Oak", 3), Option("cabinet", "White", 3), Option("grey", "Dark grey", 1)))
OUT = (Option("in", "Rolled up", 3), Option("out", "Out", 1))


def kitchen(v):
    b, L, w = Bench(v), v.length or .8, v.wood or "oak"
    if not v.near:
        return b.done()
    n, d = 24 if v.close else 12, .46
    fridge = .50 if L >= 1.1 else 0.0
    cupboard(b, "KITCHEN", w, 0, -L + fridge, d, .06, .84, max(1, round((L - fridge) / .42)), drawers=2)
    if fridge:
        b.block("FRIDGE", "dark", (fridge - .01, d - .01, .78), (-L + fridge / 2, -d / 2, .45), .01, 1)
        b.block("FRIDGE DOOR", "gloss", (fridge - .03, .02, .74), (-L + fridge / 2, -d + .004, .45), .012, 1)
        b.rail("FRIDGE GRIP", "alu", [(-L + .06, -d - .02, .60), (-L + .06, -d - .02, .78)], .008, 6)
    b.block("KITCHEN PLINTH", "dark", (L - .02, d - .08, .06), (-L / 2, -d / 2 + .03, .03), 0, 0)
    b.block("WORKTOP", "grey", (L, d + .02, .03), (-L / 2, -d / 2 - .01, .855), .008, 2 if v.close else 0)
    x = -.22                                                      # the sink, its tap
    b.add(revolve("SINK", "stainless", [(.155, .006), (.150, .008), (.140, -.002), (.130, -.09), (0, -.10), (0, -.105), (.135, -.105), (.150, -.004)][::-1], n, "z").moved(t=(x, -.24, .871)))
    b.rail("TAP", "chrome", [(x, -.05, .87), (x, -.05, 1.05), (x, -.09, 1.09), (x, -.16, 1.07)], .010, 8)
    for y in (-.13, -.33) if L < .95 else (-.23,):                # two rings
        for q in (0, 1) if L >= .95 else (0,):
            x = -.56 - q * .27 if L >= .95 else -.60
            b.add(revolve("HOB", "dark", [(0, .012), (.085, .012), (.09, 0), (0, 0)][::-1], n, "z").moved(t=(x, y, .871)), revolve("HOB RING", "castiron", [(.03, .02), (.045, .02), (.045, .010), (.03, .010)][::-1], n, "z").moved(t=(x, y, .873)))
            if v.close:
                b.add(*(rbox("HOB GRATE", "castiron", (.15, .008, .008), (x, y, .896), .002, 0).moved() if k == 0 else rbox("HOB GRATE", "castiron", (.008, .15, .008), (x, y, .896), .002, 0) for k in (0, 1)))
    return b.done()


def wardrobe(v):
    b = Bench(v)
    if v.near:
        cupboard(b, "WARDROBE", v.wood or "oak", 0, -(v.length or .5), .46, .06, high_one(v), max(1, round((v.length or .5) / .5)))
        b.block("KITCHEN PLINTH", "dark", ((v.length or .5) - .02, .38, .06), (-(v.length or .5) / 2, -.20, .03), 0, 0)
    return b.done()


def high_one(v):
    return round(min(1.80, v.inside_high - .10), 3)


def lockers(v):
    """Cupboards under the ceiling along the wall."""
    b, h = Bench(v), v.inside_high - .10
    if v.near:
        L = v.length or 1.0
        cupboard(b, "LOCKER", v.wood or "oak", 0, -L, .32, h - .34, h, max(1, round(L / .6)))
    return b.done()


def cell(v):
    """As high as the van lets it, room to stand in it wanted."""
    return round(min(1.87, max(1.78, v.inside_high - .03)), 3)


def washroom(v):
    """A cell with a door that is rounded at its corner; what stands in it is seen when the door is not there: from above, from the side window."""
    b, h, w = Bench(v), cell(v) - .01, v.wood or "oak"
    if not v.near:
        return b.done()
    L, d, t = .85, .78, .025
    for x in (-t / 2, -L + t / 2):
        b.block("WASHROOM WALL", w, (t, d, h), (x, -d / 2, h / 2), .004, 0)
    b.block("WASHROOM WALL", w, (.16, t, h), (-.08 - t, -d + t / 2, h / 2), .004, 0)
    b.block("WASHROOM DOOR", "cabinet", (L - .16 - 2 * t - .02, .022, h - .10), (-.16 - t - (L - .16 - 2 * t) / 2, -d + .012, h / 2 + .02), .008, 1)
    b.block("WASHROOM GRIP", "alu", (.02, .03, .12), (-L + .10, -d - .012, 1.0), .006, 1)
    b.block("WASHROOM FLOOR", "lamp_white", (L - 2 * t, d - t, .06), (-L / 2, -(d - t) / 2, .03), .01, 0)
    n = 20 if v.close else 10
    b.add(revolve("TOILET", "lamp_white", [(0, .40), (.17, .40), (.19, .36), (.16, .12), (.17, 0), (0, 0)], n, "z").moved(np.diag([1.0, 1.15, 1.0]), (-.55, -.30, .06)))
    b.block("BASIN", "lamp_white", (.36, .24, .10), (-.25, -.15, .86), .04, 3 if v.close else 1)
    b.rail("TAP", "chrome", [(-.25, -.04, .90), (-.25, -.04, 1.02), (-.25, -.12, 1.03)], .010, 8)
    b.block("BATHROOM MIRROR", "mirror", (.34, .008, .46), (-.25, -.012, 1.36), .004, 0)
    return b.done()


def mattress(b, x0, x1, y0, y1, z, high=.12):
    """A mattress with a cover, pillows at its left end."""
    g = 3 if b.v.close else 1
    b.block("MATTRESS", "white_sheet", (x0 - x1, y1 - y0, high), ((x0 + x1) / 2, (y0 + y1) / 2, z + high / 2), .04, g)
    b.block("BLANKET", "cloth_blue", (x0 - x1 + .012, (y1 - y0) * .66, high * .85), ((x0 + x1) / 2, y0 + (y1 - y0) * .33 - .006, z + high * .60), .045, g)
    for k in (.27, .73):
        b.block("PILLOW", "white_sheet", ((x0 - x1) * .40, .34, .11), (x0 - (x0 - x1) * k, y1 - .20, z + high + .045), .05, g)


def bed(v):
    """Across the rear, as wide as the van; under it room for bags and bicycles."""
    b, w, z = Bench(v), width(v) / 2, v.height or .75
    if not v.near:
        return b.done()
    L = v.length or 1.35
    b.block("BED FRAME", v.wood or "oak", (L, 2 * w, .05), (-L / 2, 0, z), .008, 1)
    b.block("BED FRONT", v.wood or "oak", (.022, 2 * w, z - .02), (-.011, 0, z / 2), .004, 0)
    for s in (1, -1):
        b.block("BED FRAME", "alu", (.04, .04, z - .02), (-L + .05, s * (w - .03), z / 2), .004, 0)
    mattress(b, -.02, -L + .02, -w + .02, w - .02, z + .025)
    return b.done()


def width(v):
    return round(min(1.90, v.van_width - .42), 3)


def table(v):
    b, n = Bench(v), 20 if v.close else 10
    if v.near:
        o = rounded([(-.02, -.22), (-.62, -.22), (-.62, .22), (-.02, .22)], .08, 6 if v.close else 2)
        from ..kit import plate, TOP
        b.add(plate("TABLE", v.wood or "oak", o, TOP, .70, .725, .004 if v.close else 0.0))
        b.add(revolve("TABLE LEG", "alu", [(0, .70), (.028, .70), (.028, .02), (.10, .015), (.10, 0), (0, 0)], n, "z").moved(t=(-.32, 0, 0)))
        if v.close:
            b.add(*(revolve("MUG", c, [(0, .09), (.035, .09), (.038, .0), (0, 0)], 16, "z").moved(t=(x, y, .725)) for c, x, y in (("shirt_red", -.20, .10), ("shirt_white", -.44, -.08))))
    return b.done()


# --------------------------------------------------------------------------------------------- on the roof
LONG, HALF, UP = 2.35, .60, 1.00


def shell(v, high, at, tilt=0.0, name="LIFTING ROOF", L=LONG, half=HALF):
    """A smooth cap: flat underneath, rounded at its edges; ``tilt`` turns it round its rear end."""
    def pos(i, j, k):
        x, y = -1 + 2 * i / 5, -1 + 2 * j / 4
        s = 1 - .10 * (k == 2) - .03 * (k == 1)
        return (x * L / 2 * s + (.0 if k < 2 else -.05 * (x > 0)), y * half * s, (0, .55, 1)[k] * high * (1 - .12 * max(0, x) * (k == 2)))
    V, F, _ = box_cage(6, 5, 3, pos)
    crease = {}
    for f in F:                                                   # the lower rim stays sharp
        for p, q in zip(f, np.roll(f, -1)):
            if V[p][2] == 0 and V[q][2] == 0 and (abs(abs(V[p][1]) - half) < 1e-6 and abs(abs(V[q][1]) - half) < 1e-6 or abs(abs(V[p][0]) - L / 2) < 1e-6 and abs(abs(V[q][0]) - L / 2) < 1e-6):
                crease[(min(p, q), max(p, q))] = 3
    V, F = smooth(V, F, 2 if v.close else 1 if v.near else 0, crease)
    c, s = math.cos(tilt), math.sin(tilt)
    V = (V + [L / 2, 0, 0]) @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]).T + [-L / 2, 0, 0] + np.array(at)
    return part(name, "body", V, tris(F), 40)


def lifting_roof(v):
    """Up at the front, hinged at the rear, cloth between; a bed for two under it."""
    b, up = Bench(v), v.up == "up"
    a = math.asin(UP / LONG) if up else 0.0
    b.block("ROOF RIM", "bumper_black", (LONG - .04, 2 * HALF - .04, .05), (0, 0, .012), .015, 1)
    b.add(shell(v, .11, (0, 0, .035), a))
    b.boxes.append(((LONG, 2 * HALF, .10), (0, 0, .07)))
    if not up:
        return b.done()
    c, s = math.cos(a), math.sin(a)

    def at(q, y, h=0.0):                                          # a place on the lid's lower side, q metres from its hinge
        return (-LONG / 2 + q * c - h * s, y, .035 + q * s + h * c)
    n = 9 if v.close else 4
    y = HALF - .05
    f = LONG - .06
    for k in (1, -1):                                             # the cloth: folds hang a little inwards
        q = np.linspace(.08, f, n)
        top = np.array([at(t, k * y, -.004) for t in q])
        low = np.array([(-LONG / 2 + .08 + (LONG - .16) * j / (n - 1), k * y, .035) for j in range(n)])
        mid = (top + low) / 2 - [0, k * .035, 0]
        V = np.concatenate([low, mid, top])
        T = np.concatenate([np.stack([np.arange(n - 1) + r * n, np.arange(1, n) + r * n, np.arange(1, n) + (r + 1) * n], 1) for r in (0, 1)] + [np.stack([np.arange(n - 1) + r * n, np.arange(1, n) + (r + 1) * n, np.arange(n - 1) + (r + 1) * n], 1) for r in (0, 1)])
        T = T if k < 0 else T[:, ::-1]
        b.add(part("ROOF CLOTH", "canvas_grey", V, T, 60), part("ROOF CLOTH", "canvas_grey", V - [0, k * .004, 0], T[:, ::-1], 60))
        x0, x1 = .55, .95                                         # a window with a net
        w = np.array([(x, k * (y + .004), z) for x, z in ((x0 - .18, .30), (x1 - .02, .32), (x1 - .02, .32 + .30), (x0 - .18, .30 + .20))])
        w[:, 1] -= k * .035 * np.minimum(1, w[:, 2] / .45)
        t = np.array([[0, 1, 2], [0, 2, 3]])
        b.add(part("ROOF CLOTH WINDOW", "dark", w, t if k < 0 else t[:, ::-1], 60))
    F = np.array([(LONG / 2 - .08, y, .035), (LONG / 2 - .08, -y, .035), at(f, -y, -.004), at(f, y, -.004)])
    b.add(part("ROOF CLOTH", "canvas_grey", F, np.array([[0, 2, 1], [0, 3, 2]]), 60), part("ROOF CLOTH", "canvas_grey", F - [.004, 0, 0], np.array([[0, 1, 2], [0, 2, 3]]), 60))
    if v.near:
        W = F * [1, .55, 1] + [.006, 0, 0]
        z0, z1 = W[:2, 2].mean(), W[2:, 2].mean()
        m = np.array([W[0] + (W[3] - W[0]) * .30, W[1] + (W[2] - W[1]) * .30, W[1] + (W[2] - W[1]) * .72, W[0] + (W[3] - W[0]) * .72])
        b.add(part("ROOF CLOTH WINDOW", "dark", m, np.array([[0, 2, 1], [0, 3, 2]]), 60))
        for k in (1, -1):
            b.rail("ROOF STRUT", "alu", [(LONG / 2 - .55, k * (y - .07), .04), at(f - .30, k * (y - .07), -.01)], .012, 8)
        b.block("ROOF BED", "white_sheet", (1.75, 2 * y - .12, .06), (.05, 0, .055), .025, 2 if v.close else 1)
    return b.done()


def high_half(v):
    """Out to where the roof rounds down to the sides."""
    return round(min(v.van_width / 2 - .15, v.roof_half + .14), 3)


def high_top(v):
    """A plastic roof fixed on the low one: one can stand under it."""
    b, L, half = Bench(v), v.length, high_half(v)
    b.add(shell(v, .49, (0, 0, -.045), 0.0, "HIGH TOP", L - .04, half))
    b.boxes.append(((L - .1, 2 * half - .1, .42), (0, 0, .21)))
    if v.near:
        b.block("ROOF RIM", "rubber", (L - .03, 2 * half + .01, .03), (0, 0, -.045), .010, 1)
        for s in (1, -1):                                         # a small window on each side
            b.block("HIGH TOP WINDOW", "frit", (.62, .02, .17), (.10, s * (half * .955), .20), .008, 1)
    return b.done()


def roof_window(v):
    b = Bench(v)
    b.block("ROOF WINDOW", "smoke", (.46, .46, .06), (0, 0, .045), .025, 2 if v.near else 0)
    b.block("ROOF WINDOW FRAME", "lamp_white", (.52, .52, .035), (0, 0, .008), .012, 1)
    return b.done()


# --------------------------------------------------------------------------------------------- the awning
def awning(v):
    """A roller at the roof's right edge; out: the cloth slopes away over the side door, on two legs."""
    b, L, out = Bench(v), v.length or 2.6, v.out == "out"
    x0 = v.door_from + .15 if v.side_door != "none" else v.bulkhead - .1
    x1, y, z = x0 - L, -(v.van_width / 2 - .035), v.roof_z - .17
    n = 14 if v.close else 8 if v.near else 5
    b.rail("AWNING BOX", "alu_paint", [(x0, y, z), (x1, y, z)], .052, n)
    if v.near:
        for x in (x0 + .012, x1 - .012):
            b.block("AWNING END", "black", (.024, .115, .115), (x, y, z), .02, 2)
        for x in np.linspace(x0 - .15, x1 + .15, 3):
            b.block("AWNING HOLDER", "black", (.06, .16, .03), (float(x), y + .10, z + .045), .008, 1)
    if out:
        far, low = y - (v.reach or 2.0), z - .30
        k = 6 if v.near else 2
        t = np.linspace(0, 1, k)
        rows = np.stack([y - .03 + (far - y) * t, z + .02 + (low - z) * t - .07 * np.sin(np.pi * t)], 1)
        V = np.concatenate([[(x0 - .03, *r), (x1 + .03, *r)] for r in rows])
        i = np.arange(k - 1) * 2
        T = np.concatenate([np.stack([i, i + 1, i + 3], 1), np.stack([i, i + 3, i + 2], 1)])
        p = part("AWNING CLOTH", "awning", V, T, 60)
        up = p if p.N[:, 2].mean() > 0 else part("AWNING CLOTH", "awning", V, T[:, ::-1], 60)
        b.add(up, part("AWNING CLOTH", "awning", V - [0, 0, .003], up.T[:, ::-1], 60))
        b.rail("AWNING BAR", "alu_paint", [(x0 - .02, far, low), (x1 + .02, far, low)], .028, n)
        for x in (x0 - .10, x1 + .10):
            b.rail("AWNING LEG", "alu", [(x, far, low), (x, far, .02)], .014, 8)
            if v.near:
                b.rail("AWNING ARM", "alu", [(x, y, z - .02), (x - .45 * (1 if x > (x0 + x1) / 2 else -1), (y + far) / 2, (z + low) / 2 - .02), (x, far, low)], .014, 8)
                b.block("AWNING FOOT", "black", (.09, .09, .015), (x, far, .008), .004, 0)
    return b.done()


INSIDE = ("van", "A chassis cab has no room for it")
MODULES = (
    Thing("kitchen", "Kitchen", kitchen, weight=.5, where="wall", room=lambda v: v.length or .8, grow="length", likes=1.3, deep=lambda v: .50, high=lambda v: 1.10, most=1, fields=(Number("length", "Length", .8, 1.8, .1), WOOD), mass=lambda v: .05 * (v.length or .8), needs=(INSIDE,)),
    Thing("wardrobe", "Wardrobe", wardrobe, weight=.4, where="wall", room=lambda v: v.length or .5, deep=lambda v: .48, high=high_one, asks=("inside_high",), most=2, fields=(Number("length", "Length", .4, 1.2, .1), WOOD), mass=.03),
    Thing("lockers", "Cupboards under the ceiling", lockers, weight=.2, where="wall", room=lambda v: v.length or 1.0, deep=lambda v: .34, high=lambda v: v.inside_high - .06, asks=("inside_high",), most=2, fields=(Number("length", "Length", .6, 3.0, .1), WOOD), mass=.03,
          needs=(("-roof_low", "Cupboards under the ceiling need a higher roof"),)),
    Thing("washroom", "Washroom", washroom, weight=.3, where="wall", room=lambda v: .85, deep=lambda v: .81, high=cell, asks=("inside_high",), over=False, most=1, fields=(WOOD,), mass=.07),
    Thing("bed", "Bed across the rear", bed, weight=.4, where="floor", mount="rear", above=True, room=lambda v: v.length or 1.35, wide=width, high=lambda v: (v.height or .75) + .31, asks=("van_width",), most=1, mass=.05,
          fields=(Number("length", "Width", 1.2, 1.8, .05), Number("height", "Height", .45, 1.10, .05), WOOD)),
    Thing("table", "Table", table, weight=.4, where="floor", room=lambda v: .64, wide=lambda v: .46, high=lambda v: .83, most=1, mass=.012, fields=(WOOD,)),
    Thing("lifting_roof", "Lifting roof", lifting_roof, weight=.4, where="roof", mount="middle", area=lambda v: ((-HALF - .01, HALF + .01, -LONG / 2 - .02, LONG / 2 + .02),), high=lambda v: 1.16 if v.up == "up" else .16, mass=.045, gives=("camper",),
          fields=(Field("up", "Lifting roof", (Option("down", "Down", 3), Option("up", "Up", 1))),), needs=(("roof_low", "A lifting roof is made for a low roof"),)),
    Thing("high_top", "High roof of plastic", high_top, weight=.2, where="roof", mount="middle", fills=True, area=lambda v: ((-high_half(v), high_half(v), -v.length / 2, v.length / 2),), high=lambda v: .48, asks=("length", "roof_half", "van_width"), mass=.06, gives=("camper",),
          needs=(("roof_low", "A plastic roof is made for a low roof"),)),
    Thing("roof_window", "Window in the roof", roof_window, weight=.4, where="roof", mount="middle", area=lambda v: ((-.27, .27, -.27, .27),), high=lambda v: .08, mass=.004),
    Thing("awning", "Awning", awning, weight=.4, where="outside", slots=("awning",), asks=("door_from", "side_door", "bulkhead", "van_width", "roof_z"), mass=.025, needs=(("van", "An awning hangs on the side of a van"),),
          fields=(Number("length", "Length", 2.0, 4.5, .1), Field("out", "Awning", OUT), Number("reach", "How far out", 1.0, 2.6, .1))),
)
