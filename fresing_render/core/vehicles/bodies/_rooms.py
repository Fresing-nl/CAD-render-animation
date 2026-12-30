"""What bodies one works, lives or carries cars in are built from (task 0893b; no Blender): the shell with its walls and places, furniture, lamps, legs down to the road, stairs,
a large awning with posts and a floor, a room that slides out, a car under its cover, straps and nets. On the bench of ``_closed.py``: ``d`` = metres behind the front wall, y to the
left, z up from the frame; the road is at ``road(b)``. What is written is the left side's; ``with b.only(-1)`` it stands on the right."""
from __future__ import annotations

import math

import numpy as np

from .. import body_places as P
from ..kit import FRONT, SIDE, Door, Part, plate, rect, vertex_normals
from . import _fittings as H, _inside as I, _places as S
from ._closed import FLOOR, HARD, SUB, base, front, roof

IN = .047                                # how thick a side wall is with its lining
OUTLINE = [(0, .60), (.05, .74), (.22, .88), (.38, 1.26), (.62, 1.32), (.80, 1.14), (.96, .98), (1.0, .58)]        # a low car: (share of its length, height)
CAR = (4.50, 1.80, 1.32)                 # its length, width, height
OPENED = ("closed", "set")


def road(b) -> float:
    return -b.v.frame_z


def tall(v, want, lift=0.0) -> float:
    """The height a tall body has when none is chosen: ``want``, but no higher than 3.98 m over the road; in steps of 5 cm."""
    return round(min(want, math.floor((3.98 - v.frame_z - SUB - S.tops(v) - lift) * 20) / 20), 3)


def item(sort, wall, at, up, wide, high, open=0.0, hinge="") -> P.Item:
    """Something that belongs to the body itself, drawn as if it had been set in its wall."""
    return P.Item(90, sort, wall, at, up, wide, high, hinge or ("top" if sort in ("flap", "hatch", "window") else ""), open)


def keep(wall: P.Wall, *items, why="", pad=.05) -> P.Wall:
    """The wall with the body's own openings kept free."""
    from dataclasses import replace
    more = tuple(P.Keep(i.at - pad, i.end + pad, i.up - pad, i.top + pad, why) for i in items if i.wall == wall.id)
    return replace(wall, kept=(*wall.kept, *more))


def shell(b, v, own=(), cut=None, look="plain", inner="plate_white", floor="ply_floor", lit=False, rear=True, gone=(), over=True, **kw):
    """Floor, walls with their openings, roof, the rear as it was chosen. ``own`` = the body's own items; ``cut`` = more openings, {"left": ((d0, d1, z0, z1), …)}; ``gone`` = sides without a wall (they open as a whole); -> (things, holes, the rear frame)."""
    things = S.Things(b, v)
    k = max([i.number for i in things.items], default=-1)
    for q, i in enumerate(own):
        i.number = k + 1 + q
        things.items.append(i)
    base(b, floor=floor)
    front(b)
    S.cut_front(b, things)
    holes = {}
    for s, name in ((1, "left"), (-1, "right")):
        holes[name] = (*things.holes(name), *(cut or {}).get(name, ()))
        if name not in gone:
            with b.only(s):
                S.side_wall(b, look, holes[name], inside=inner)
    if over:
        roof(b, "milk" if lit else "body")
        S.cut_roof(b, things)
    fr = S.rear_of(b, v, things, kw.pop("behind", False), kw.pop("metal", "alu"), **kw) if rear else None
    return things, holes, fr


def finish(b, v, things, boxes=(), logo=-.0115):
    things.draw()
    m = b.finish(boxes, logo=logo)
    if m.logo:
        things.sticker(m)
    return m


def lamps(b, n=2, y=.80, where=None, z=None, first=1):
    """Light strips under the roof, on with the cab light."""
    if not b.near:
        return
    z = b.top - .095 if z is None else z
    d0, d1 = where or (.35, b.L - .35)
    for k in range(n):
        a, e = d0 + (d1 - d0) * k / n + .08, d0 + (d1 - d0) * (k + 1) / n - .08
        b.box("INSIDE LAMP", "plate_white", (a, e), (y - .05, y + .05), (z - .020, z + .012), .006, both=True)
        for s, q in ((1, "L"), (-1, "R")) if len(b.sides) > 1 else ((b.sides[0], "L" if b.sides[0] > 0 else "R"),):
            b.lamp("INSIDE LAMP", f"inside_{k + first}.{q}", "cab", (e - a - .05, .06, .010), (-(a + e) / 2, s * y, z - .022), (0, 0, -1), b.v.pick(.004, 0, 0), "lens_white")


# --------------------------------------------------------------------------------------------- furniture, along the wall of ``b.sides``
def cupboards(b, d0, d1, z0, z1, deep, mat="grey", rows=1, kind="doors", wall=None, wide=.62):
    """A row of cupboards against the wall: doors or drawers with their grips. ``wall`` = the y of its back."""
    y = b.h - IN if wall is None else wall
    if not b.near or d1 - d0 < .15:
        return
    b.box("CUPBOARD", mat, (d0, d1), (y - deep, y + .002), (z0, z1), .004, both=True)
    n = max(1, round((d1 - d0) / wide))
    w, h = (d1 - d0) / n, (z1 - z0) / rows
    f = y - deep
    for k in range(n):
        a, e = d0 + w * k + .006, d0 + w * (k + 1) - .006
        for q in range(rows if b.v.close else 0):
            u, o = z0 + h * q + .006, z0 + h * (q + 1) - .006
            b.box("CUPBOARD DOOR", "plate_white" if mat == "grey" else mat, (a, e), (f - .016, f + .001), (u, o), .003, both=True)
            if kind == "drawers":
                b.box("CUPBOARD GRIP", "alu", (a + .04, e - .04), (f - .034, f - .015), (o - .040, o - .024), .003, both=True)
            else:
                g = e - .045 if k % 2 == 0 else a + .045
                b.box("CUPBOARD GRIP", "alu", (g - .008, g + .008), (f - .040, f - .015), ((u + o) / 2 - .06, (u + o) / 2 + .06), .003, both=True)


def bench_top(b, d0, d1, z, deep, mat="wood", wall=None, legs=False, thick=.040):
    y = b.h - IN if wall is None else wall
    if not b.near:
        return
    b.box("BENCH TOP", mat, (d0, d1), (y - deep, y + .002), (z - thick, z), .006, both=True)
    for d in (d0 + .05, d1 - .05) if legs else ():
        b.box("BENCH LEG", "alu", (d - .022, d + .022), (y - deep + .04, y - deep + .084), (FLOOR, z - thick + .002), .003, both=True)


def tools(b, d0, d1, z0, z1, wall=None):
    """A perforated sheet with tools on hooks: spanners by size, hammers, pliers."""
    y = b.h - IN if wall is None else wall
    if not b.near:
        return
    b.box("TOOL WALL", "grey", (d0, d1), (y - .014, y + .002), (z0, z1), .003, both=True)
    f, k = H.Face(b), 0
    if b.v.close:
        f.heads([(d, y - .014, z) for d in np.arange(d0 + .05, d1 - .03, .06) for z in np.arange(z0 + .05, z1 - .03, .10)], .005, "dark", "dot", out="in")
    for d in np.arange(d0 + .09, d1 - .06, .085 if b.v.close else .45):
        long = .30 - .16 * ((k % 6) / 6)
        t = z1 - .06
        if k % 6 == 5:                                                       # a hammer
            b.box("TOOL", "wood", (d - .012, d + .012), (y - .038, y - .012), (t - .26, t), .004, both=True)
            b.box("TOOL", "steel", (d - .045, d + .045), (y - .046, y - .012), (t - .04, t), .006, both=True)
        else:
            b.box("TOOL", "chrome" if k % 6 < 3 else "red_hose", (d - .009, d + .009), (y - .026, y - .012), (t - long, t), .003, both=True)
            if b.v.close:
                b.box("TOOL", "chrome", (d - .020, d + .020), (y - .028, y - .012), (t - .035, t), .008, both=True)
        k += 1


def wheel(b, name, d, y, z, r=.33, w=.24, rim="rim", axis="y", node="body"):
    """A wheel with its tyre; ``axis`` y = as it rolls along the truck."""
    n = 26 if b.v.close else 9                                               # 36 triangles: below what ``kit.within`` thins (a thinned tyre comes out crumpled)
    if axis == "y":
        ends = lambda o: [(d, y - o, z), (d, y + o, z)]                                                          # noqa: E731
    else:
        ends = lambda o: [(d - o, y, z), (d + o, y, z)]                                                          # noqa: E731
    kw = {"node": node}
    b.rod(name, "rubber", ends(w / 2), r, n, **kw)
    if b.near:
        b.rod(name + " RIM", rim, ends(w / 2 + .006), r * .66, min(n, 20) if b.v.close else 6, **kw)
        if b.v.close:
            b.rod(name + " RIM", "black", ends(w / 2 + .010), r * .16, 10, **kw)


def tyre_rack(b, d0, d1, z0, rows=2, r=.33, wall=None):
    """Tyres standing side by side between two rails, a row above the other."""
    y = b.h - IN if wall is None else wall
    if not b.near:
        return
    step, n = .30, max(1, int((d1 - d0 - .10) / .30))
    for q in range(rows):
        z = z0 + q * (2 * r + .10)
        for w in (.14, 2 * r - .14):
            b.rod("TYRE RACK", "alu", [(d0, y - w, z + .040), (d1, y - w, z + .040)], .018, 10 if b.v.close else 4, both=True)
        for s in b.sides:
            for k in range(n):
                wheel(b, "RACK TYRE", d0 + .05 + step * (k + .5), s * (y - r), z + r + .035, r, .25, axis="x")
    top = z0 + rows * (2 * r + .10)
    for d in (d0, d1):
        for w in (.02, 2 * r - .02):
            b.box("TYRE RACK", "alu", (d - .018, d + .018), (y - w - .018, y - w + .018), (FLOOR, top), .003, both=True)
        for q in range(rows):
            z = z0 + q * (2 * r + .10)
            b.box("TYRE RACK", "alu", (d - .012, d + .012), (y - 2 * r + .02, y - .02), (z + .012, z + .040), .002, both=True)


def seat(b, d, y, z=FLOOR, turn=0.0, mat="seat"):
    """An office chair on its foot with five arms; ``turn`` = the way it looks, degrees from the rear."""
    if not b.near:
        return
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    at = lambda u, w: (d + u * c - w * s, y + u * s + w * c)                                                       # noqa: E731
    for k in range(5 if b.v.close else 0):
        a = math.radians(72 * k)
        b.rod("CHAIR FOOT", "black", [(d, y, z + .075), (d + .27 * math.cos(a), y + .27 * math.sin(a), z + .045)], .016, 6)
        b.rod("CHAIR FOOT", "black", [(d + .27 * math.cos(a), y + .27 * math.sin(a), z), (d + .27 * math.cos(a), y + .27 * math.sin(a), z + .060)], .024, 8)
    b.rod("CHAIR FOOT", "chrome", [(d, y, z + .06), (d, y, z + .42)], .022, 10)
    o = [at(u, w) for u, w in ((-.22, -.22), (.24, -.22), (.24, .22), (-.22, .22))]
    b.upright("CHAIR SEAT", mat, o, z + .41, z + .48)
    o = [at(u, w) for u, w in ((-.26, -.21), (-.20, -.21), (-.20, .21), (-.26, .21))]
    b.upright("CHAIR BACK", mat, o, z + .47, z + .96)


def sofa(b, d0, d1, deep=.62, mat="seat", back=True, wall=None, z=FLOOR):
    """A bench to sit on against the wall, a box below it."""
    y = b.h - IN if wall is None else wall
    if not b.near:
        return
    b.box("BENCH BOX", "wood", (d0, d1), (y - deep + .03, y + .002), (z, z + .36), .004, both=True)
    b.box("BENCH CUSHION", mat, (d0 + .004, d1 - .004), (y - deep, y - .002), (z + .355, z + .47), .030, both=True, seg=b.v.pick(2, 0, 0))
    if back:
        b.box("BENCH CUSHION", mat, (d0 + .004, d1 - .004), (y - .13, y - .002), (z + .46, z + .86), .030, both=True, seg=b.v.pick(2, 0, 0))


def table(b, d0, d1, y0, y1, z=.74, mat="wood", foot=True):
    if not b.near:
        return
    b.box("TABLE", mat, (d0, d1), (y0, y1), (FLOOR + z - .028, FLOOR + z), .010)
    if foot:
        c, m = (d0 + d1) / 2, (y0 + y1) / 2
        b.rod("TABLE FOOT", "alu", [(c, m, FLOOR), (c, m, FLOOR + z - .026)], .032, 12)
        b.rod("TABLE FOOT", "alu", [(c, m, FLOOR), (c, m, FLOOR + .014)], .20, 20)


def screen(b, d, z, wide=.90, wall=None, look="glass"):
    """A flat screen on the wall."""
    y = b.h - IN if wall is None else wall
    if b.near:
        b.box("SCREEN", "black", (d - wide / 2, d + wide / 2), (y - .050, y + .002), (z, z + wide * .58), .006, both=True)
        b.box("SCREEN", "gloss", (d - wide / 2 + .012, d + wide / 2 - .012), (y - .0525, y - .049), (z + .014, z + wide * .58 - .012), 0, both=True, seg=0)


def sink(b, d, z, wall=None, deep=.60):
    """A basin let into a worktop at ``z``, with its tap."""
    y = (b.h - IN if wall is None else wall) - deep / 2
    if not b.near:
        return
    f = H.Face(b)
    b.box("SINK", "stainless", (d - .23, d + .23), (y - .17, y + .17), (z - .002, z + .004), .003, both=True)
    b.box("SINK", "dark", (d - .19, d + .19), (y - .13, y + .13), (z + .003, z + .0055), 0, both=True, seg=0)
    f.rod("TAP", "chrome", [(d, y + .20, z), (d, y + .20, z + .22), (d, y + .15, z + .27), (d, y + .05, z + .25)], .011, 10)


def wall_across(b, d, mat="plate_white", door=None, z1=None, wide=.76, tall=1.95, y=None, window=False, node="room_door", open=0.0):
    """A partition across the body at ``d``; ``door`` = the y of its doorway's middle (None: closed)."""
    if not b.near:
        return
    y1, z1 = b.h - IN + .002 if y is None else y, b.top - .09 if z1 is None else z1
    holes = []
    if door is not None:
        a, e, t = door - wide / 2, door + wide / 2, min(FLOOR + tall, z1 - .10)
        holes.append(rect(a, FLOOR + .012, e, t, .01, 1))
    b.put(plate("PARTITION", mat, rect(-y1, FLOOR, y1, z1, 0, 1), FRONT, -d - .018, -d + .018, 0, "body", tuple(holes)))
    if door is None:
        return
    b.put(plate("PARTITION EDGE", "alu", rect(a - .035, FLOOR + .001, e + .035, t + .035, .01, 1), FRONT, -d - .026, -d + .026, 0, "body", tuple(holes)))
    pane = (rect(a + .16, t - .80, e - .16, t - .16, .04, 3),) if window else ()
    b.put(plate("PARTITION DOOR", mat, rect(a + .006, FLOOR + .020, e - .006, t - .006, .01, 1), FRONT, -d - .014, -d + .014, 0, node, pane))
    if pane:
        b.put(plate("WINDOW", "glass", pane[0], FRONT, -d - .004, -d + .004, 0, node))
    for s in (-1, 1):
        b.rod("PARTITION GRIP", "stainless", [(d + s * .010, a + .06, FLOOR + 1.02), (d + s * .050, a + .06, FLOOR + 1.02), (d + s * .050, a + .18, FLOOR + 1.02)], .009, 8, node=node)
    b.doors[node] = Door((-d - .014, e, 0), "z", -100.0)
    b.shares[node] = open


# --------------------------------------------------------------------------------------------- down to the road
def legs(b, ds, down=1.0, name="LEVEL LEG", y=None):
    """Hydraulic legs under the floor's edge, their feet on the road (or drawn up)."""
    y = b.h - .20 if y is None else y
    lo = road(b) + .012 if down else -.62
    for d in ds:
        if not b.near:
            b.box(name, "steel", (d - .05, d + .05), (y - .05, y + .05), (lo, .06), 0, both=True, seg=0)
            continue
        b.box(name, "chassis", (d - .070, d + .070), (y - .070, y + .070), (-.46, .152), .010, both=True)
        b.rod(name, "chrome", [(d, y, -.47), (d, y, lo + .04)] if down else [(d, y, -.47), (d, y, -.56)], .040, 18, both=True)
        b.box(name + " FOOT", "galv", (d - .16, d + .16), (y - .13, y + .13), (lo, lo + .026) if down else (-.60, -.574), .008, both=True)
        b.rod(name + " FOOT", "galv", [(d, y, lo + .02 if down else -.58), (d, y, lo + .085 if down else -.545)], (.085, .052), 14, both=True)
        if down:
            b.box("GROUND PAD", "wood", (d - .24, d + .24), (y - .21, y + .21), (road(b) - .012, lo + .002), .006, both=True)


def stair(b, d0, d1, z=FLOOR, out=None, rail=True, y=None):
    """Steps that stand on the road before a door in the side: treads between two strings, a handrail on each. ``out`` = where the top step ends."""
    y = b.h + .02 if y is None else y
    top, low = z - .03, road(b)
    n = max(2, math.ceil((top - low) / .205))
    rise, run = (top - low) / n, .255
    f = H.Face(b)
    if not b.near:
        for k in range(n - 1):
            b.box("STAIR", "alu", (d0, d1), (y + run * k, y + run * (k + 1)), (top - rise * (k + 1) - .04, top - rise * (k + 1)), 0, both=True, seg=0)
        return
    land = .30
    b.box("STAIR", "alu", (d0, d1), (y, y + land), (top - .045, top), .005, both=True)
    for k in range(1, n):
        a, h = y + land + run * (k - 1), top - rise * k
        b.box("STAIR", "alu", (d0, d1), (a, a + run + .02), (h - .035, h), .005, both=True)
        if b.v.close:
            for q in np.linspace(a + .03, a + run - .01, 6):
                b.box("STAIR GRIP", "alu", (d0 + .03, d1 - .03), (q - .004, q + .004), (h - .001, h + .004), 0, both=True, seg=0)
        b.box("STEP EDGE", "yellow_hose", (d0 + .01, d1 - .01), (a + run + .010, a + run + .024), (h - .020, h + .002), .003, both=True)
    e = y + land + run * (n - 1) + .02
    for d in (d0, d1):
        o = [(y, top - .10), (y, top - .02), (y + land, top - .02), (e, low + rise - .02), (e, low), (e - .10, low), (y + land - .04, top - .14)]
        f.b.put(plate("STAIR SIDE", "alu", o, FRONT, -d - .014, -d + .014), both=True)
        for q, h in ((y + .03, top), (y + land, top)):
            b.rod("STAIR POST", "alu", [(d, q, h - .08), (d, q, h + .92)], .019, b.v.pick(10, 6, 3), both=True) if rail else None
        if rail:
            b.rod("STAIR POST", "alu", [(d, e - .10, low + rise * .6), (d, e - .10, low + rise + .92)], .019, b.v.pick(10, 6, 3), both=True)
            b.rod("STAIR RAIL", "alu", [(d, y + .03, top + .92), (d, y + land, top + .92), (d, e - .10, low + rise + .92)], .021, b.v.pick(12, 6, 3), both=True)
            b.rod("STAIR RAIL", "alu", [(d, y + .03, top + .46), (d, y + land, top + .46), (d, e - .10, low + rise + .46)], .013, b.v.pick(8, 5, 3), both=True)
    b.box("STAIR HOOK", "galv", (d0 + .05, d1 - .05), (b.h - .010, y + .02), (top - .06, top - .035), .003, both=True)


def stairs(b, v, things, rail=True):
    """One before every open door in a side."""
    for w in ("left", "right"):
        with b.only(1 if w == "left" else -1):
            for i in things.on(w):
                if i.sort in ("door", "double", "sliding") and i.up < .3 and S.share(v, i) > 0:
                    stair(b, i.at + .04, i.end - .04, rail=rail)


def tent(b, d0, d1, out, z, walls=False, floor=True, mat="tarp", bays=None):
    """A large awning beside the body: a roof of cloth on beams from the roof's edge to posts, its floor laid on the road; ``walls`` = cloth round it, open at the front end."""
    y, e, low, top = b.h + .012, b.h + out, road(b), z - .55
    if not b.near:
        b.run("TENT ROOF", mat, [(y, z), (e, top), (e, top - .03), (y, z - .03)], d0, d1, both=True)
        for d in (d0 + .04, d1 - .04):
            b.box("TENT POST", "alu", (d - .04, d + .04), (e - .08, e), (low, top), 0, both=True, seg=0)
        return
    n = bays or max(1, round((d1 - d0) / 3.0))
    at = np.linspace(d0 + .04, d1 - .04, n + 1)
    k, m = b.v.pick(7, 4, 2), b.v.pick(8, 5, 2)
    D, U = np.meshgrid(np.linspace(d0, d1, n * k + 1), np.linspace(0, 1, m), indexing="ij")
    sag = -.075 * np.abs(np.sin(np.pi * n * (D - d0) / (d1 - d0))) * np.sin(np.pi * U)
    from ._closed import sheet
    for o, look in ((0, 1), (-.006, -1)):
        V = np.stack([-D, y + (e - y) * U, z + (top - z) * U + sag + o], 2).reshape(-1, 3)
        b.put(sheet("TENT ROOF", mat, V, D.shape[0], m, (0, 0, look)), both=True)
    b.box("TENT TRACK", "alu", (d0, d1), (b.h - .004, y + .025), (z - .050, z + .012), .005, both=True)
    b.box("TENT BEAM", "alu", (d0, d1), (e - .040, e + .020), (top - .085, top + .008), .008, both=True)
    f = H.Face(b)
    for d in at:
        f.rod("TENT BEAM", "alu", [(d, y + .01, z - .030), (d, e - .02, top - .035)], .026, 10)
        b.box("TENT POST", "alu", (d - .035, d + .035), (e - .045, e + .025), (low + .02, top - .02), .008, both=True)
        b.box("TENT FOOT", "galv", (d - .13, d + .13), (e - .14, e + .12), (low - .004, low + .024), .006, both=True)
        f.rod("TENT BRACE", "alu", [(d, e - .75, top + (z - top) * (.75 / (e - y)) - .055), (d, e - .02, top - .75)], .014, 8)
        if b.v.close:
            b.box("TENT CLAMP", "black", (d - .044, d + .044), (e - .054, e + .034), (low + 1.05, low + 1.17), .006, both=True)
    b.box("TENT EDGE", mat, (d0, d1), (e + .018, e + .023), (top - .30, top), 0, both=True, seg=0)                       # the valance
    if walls:
        b.box("TENT WALL", mat, (d0 + .02, d1 - .02), (e - .012, e - .006), (low + .03, top - .03), 0, both=True, seg=0)
        o = [(y, low + .03), (e - .03, low + .03), (e - .03, top - .04), (y, z - .05)]
        b.run("TENT WALL", mat, o, d1 - .046, d1 - .040, both=True)
    if floor:
        y0 = b.h - .30
        b.box("TENT FLOOR", "grey", (d0, d1), (y0, e - .16), (low - .002, low + .030), .004, both=True)
        for d in np.arange(d0 + 1.0, d1 - .3, 1.0) if b.v.close else ():
            b.box("FLOOR JOINT", "dark", (d - .003, d + .003), (y0 + .01, e - .17), (low + .029, low + .0306), 0, both=True, seg=0)
        for q in np.arange(y0 + 1.0, e - .4, 1.0) if b.v.close else ():
            b.box("FLOOR JOINT", "dark", (d0 + .01, d1 - .01), (q - .003, q + .003), (low + .029, low + .0306), 0, both=True, seg=0)


def slid_out(b, d0, d1, z0, z1, out, node, share, mat="body", inner="plate_white", window=True):
    """A room in the side that slides out: its outer wall lies in the body's side on the road; roof, floor and ends follow it. Drawn pushed in, moved by its hinge."""
    y, t = b.h - .012, .045
    deep = out + .06
    put = dict(both=True, node=node)
    pane = [rect(d0 + (d1 - d0) * .20, z0 + .95, d1 - (d1 - d0) * .20, z0 + 1.60, .06, b.v.pick(6, 3, 1))] if window else []
    b.across("SLIDE WALL", mat, rect(d0, z0, d1, z1, .02, b.v.pick(4, 2, 1)), y - t, y + .006, holes=tuple(pane), **put)
    if window:
        b.across("WINDOW", "smoke", pane[0], y - .020, y - .012, **put)
    if share or b.v.close:
        b.box("SLIDE FLOOR", "ply_floor", (d0 + .01, d1 - .01), (y - deep, y - t + .001), (z0 + .004, z0 + .055), 0, seg=0, **put)
        b.box("SLIDE ROOF", mat, (d0 + .01, d1 - .01), (y - deep, y - t + .001), (z1 - .050, z1 - .004), 0, seg=0, **put)
        for a, e in ((d0 + .004, d0 + .040), (d1 - .040, d1 - .004)) if b.near else ():
            b.box("SLIDE END", mat, (a, e), (y - deep, y - t + .001), (z0 + .05, z1 - .045), 0, seg=0, **put)
    if b.near:
        f = H.Face(b)
        f.ring("SLIDE SEAL", "rubber", d0 - .030, d1 + .030, z0 - .030, z1 + .030, .034, y - .030, y + .010, .03, f.n(4, 2))
        q = H.Face(b, node)
        q.ring("SLIDE EDGE", "alu", d0 + .002, d1 - .002, z0 + .002, z1 - .002, .030, y - .004, y + .010, .02, f.n(4, 2))
        if window:
            q.ring("WINDOW FRAME", "black", *(pane_box(pane[0])), .028, y - .024, y + .012, .06, f.n(5, 3))
        if share:
            for d in (d0 + .35, d1 - .35):                                   # the beams it runs on
                b.box("SLIDE BEAM", "galv", (d - .035, d + .035), (y - .50, y + out - .10), (z0 - .085, z0 + .006), .004, both=True)
    b.hinge(node, (0, y, 0), "slide", (0, out, 0), share)


def pane_box(o) -> tuple:
    a = np.array(o)
    return a[:, 0].min() - .010, a[:, 0].max() + .010, a[:, 1].min() - .010, a[:, 1].max() + .010


# --------------------------------------------------------------------------------------------- cars
def car(b, d0, z, y=0.0, long=CAR[0], high=CAR[2], wide=CAR[1], cover="plate_white", node="body", hold="none", low=.10):
    """A car on its way under a tight cover, nose to the front, its wheels showing; ``hold`` = straps or nets over its wheels."""
    k = high / CAR[2]
    if not b.near:
        return b.box("COVERED CAR", cover, (d0, d0 + long), (y - wide / 2 + .06, y + wide / 2 - .06), (z + .25, z + high * .78), 0, node=node, seg=0)
    top = np.array([(d0 + long * u, h * k) for u, h in OUTLINE], float)
    f = np.linspace(0, len(top) - 1, b.v.pick(5, 3, 1) * (len(top) - 1) + 1)
    top = np.column_stack([np.interp(f, range(len(top)), top[:, c]) for c in (0, 1)])
    for _ in range(2):
        top[1:-1] = top[:-2] * .25 + top[1:-1] * .5 + top[2:] * .25
    n = b.v.pick(9, 5, 2)
    qs = np.sin(np.linspace(-1, 1, 2 * n + 1) * math.pi / 2)
    foot = z + low + .20
    rows = []
    for d, h in top:
        belt = .62 * k + .10 * k * (h > .9 * k)                              # the roof is narrower than the flanks
        half = wide / 2 * (1 - .20 * max(0.0, (h - belt) / (1.32 * k - .62 * k)))
        end = min(1.0, (min(d - d0, d0 + long - d) + .16) / .55) ** .45      # round at nose and tail
        sec = [(-half * 1.0, foot), (-wide / 2, z + belt * .75)]
        arch = [(q * half, z + h - (abs(q) ** 5) * (h - belt) * .55 - (h - belt * 1.0) * .02) for q in qs]
        sec = [(-wide / 2 * .985, foot), (-wide / 2, z + min(belt, h) * .80), *arch, (wide / 2, z + min(belt, h) * .80), (wide / 2 * .985, foot)]
        rows.append([(-d, y + w * end, u) for w, u in sec])
    R = np.array(rows)
    m, c = R.shape[0], R.shape[1]
    V = R.reshape(-1, 3)
    idx = np.arange(m * c).reshape(m, c)
    T = []
    for i in range(m - 1):
        for j in range(c - 1):
            T += [(idx[i, j], idx[i, j + 1], idx[i + 1, j + 1]), (idx[i, j], idx[i + 1, j + 1], idx[i + 1, j])]
        T += [(idx[i, c - 1], idx[i, 0], idx[i + 1, 0]), (idx[i, c - 1], idx[i + 1, 0], idx[i + 1, c - 1])]
    for i, flip in ((0, False), (m - 1, True)):
        for j in range(1, c - 1):
            t = (idx[i, 0], idx[i, j + 1], idx[i, j])
            T.append(t if not flip else t[::-1])
    T = np.array(T)
    vol = np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum()
    if vol < 0:
        T = T[:, ::-1]
    b.put(Part("COVERED CAR", cover, V, T, vertex_normals(V, T), node))
    b.box("CAR UNDERSIDE", "black", (d0 + .25, d0 + long - .25), (y - wide / 2 + .28, y + wide / 2 - .28), (z + low + .03, z + low + .24), .02, node=node)
    r = .32
    for u in (.185, .80):
        for s in (1, -1):
            d, w = d0 + long * u, y + s * (wide / 2 - .115)
            wheel(b, "CAR WHEEL", d, w, z + r, r, .20, node=node)
            if hold == "straps":                                             # a strap over the tyre, a ratchet behind it
                a = np.linspace(.12, math.pi - .12, b.v.pick(10, 6, 3))
                pts = [(d - r - .10, z + .012), *((d - (r + .008) * math.cos(t), z + r + (r + .008) * math.sin(t)) for t in a), (d + r + .10, z + .012)]
                o = [(q, h) for q, h in pts] + [(d + (q - d) * 1.018, z + r + (h - z - r) * 1.018 if h > z + .05 else h - .006) for q, h in pts[::-1]]
                b.across("WHEEL STRAP", "strap", o, w - .025, w + .025, node=node)
                b.box("STRAP RATCHET", "galv", (d + r + .05, d + r + .15), (w - .035, w + .035), (z + .004, z + .055), .006, node=node)
            elif hold == "nets":
                for q in (-.075, 0, .075):
                    a = np.linspace(.25, math.pi - .25, b.v.pick(10, 6, 3))
                    b.rod("WHEEL NET", "strap", [(d - r - .06, w + q, z + .01), *((d - (r + .006) * math.cos(t), w + q, z + r + (r + .006) * math.sin(t)) for t in a), (d + r + .06, w + q, z + .01)], .009, 5, node=node)
                for t in np.linspace(.35, math.pi - .35, 6):
                    b.rod("WHEEL NET", "strap", [(d - (r + .008) * math.cos(t), w - .085, z + r + (r + .008) * math.sin(t)), (d - (r + .008) * math.cos(t), w + .085, z + r + (r + .008) * math.sin(t))], .009, 5, node=node)


def track(b, d0, d1, z, y=.76, wide=.44, node="body", mat="alu"):
    """A perforated wheel track on both sides, flush on a floor at ``z``."""
    if not b.near:
        return
    b.box("WHEEL TRACK", mat, (d0, d1), (y - wide / 2, y + wide / 2), (z - .002, z + .010), .002, both=True, node=node)
    for w in (y - wide / 2, y + wide / 2) if b.v.close else (y - wide / 2,):           # (at Normal only the edge towards the middle)
        b.box("TRACK EDGE", mat, (d0, d1), (w - .010, w + .010), (z - .002, z + .032), .003, both=True, node=node)
    if not b.v.close:
        return
    step = .085
    f = H.Face(b, node)
    f.heads([(d, w, z + .010) for j, w in enumerate(np.arange(y - wide / 2 + .07, y + wide / 2 - .03, .10)) for d in np.arange(d0 + .06 + step / 2 * (j % 2), d1 - .04, step)], .021, "dark", "dot", "TRACK HOLE", "z")


def winch(b, d, y, z, rope=0.0):
    """An electric winch: drum between two cheeks, motor, a roller fairlead, its rope with a hook laid out by ``rope`` metres."""
    if not b.near:
        return
    b.box("WINCH", "black", (d - .11, d + .11), (y - .21, y + .21), (z - .001, z + .014), .003)
    for s in (-.13, .13):
        b.rod("WINCH", "black", [(d, y + s - .018, z + .095), (d, y + s + .018, z + .095)], .082, 18)
    b.rod("WINCH ROPE", "steel", [(d, y - .115, z + .095), (d, y + .115, z + .095)], .058, 16)
    b.rod("WINCH", "grey", [(d, y - .30, z + .095), (d, y - .145, z + .095)], .068, 16)
    b.rod("WINCH", "grey", [(d, y + .145, z + .095), (d, y + .24, z + .095)], .060, 16)
    for s in (-.085, .085):
        b.rod("WINCH ROLLER", "chrome", [(d + .13, y + s, z + .012), (d + .13, y + s, z + .15)], .015, 10)
    b.box("WINCH", "black", (d + .10, d + .15), (y - .12, y + .12), (z - .001, z + .014), .002)
    if rope:
        b.rod("WINCH ROPE", "steel", [(d + .05, y, z + .062), (d + .13, y, z + .055), (d + rope, y, z + .014)], .005, 6)
        b.box("WINCH HOOK", "yellow_hose", (d + rope - .01, d + rope + .09), (y - .02, y + .02), (z + .002, z + .034), .008)
