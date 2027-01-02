"""What bodies one works, lives or carries cars in are built from (task 0893b; no Blender): the shell with its walls and places, furniture, lamps, legs down to the road, stairs,
a large awning with posts and a floor, a room that slides out, a car under its cover, straps and nets. On the bench of ``_closed.py``: ``d`` = metres behind the front wall, y to the
left, z up from the frame; the road is at ``road(b)``. What is written is the left side's; ``with b.only(-1)`` it stands on the right."""
from __future__ import annotations

import math

import numpy as np

from .. import body_places as P
from .. import interior_fittings as fittings
from .. import interior_wheels as wheels, interior_workshop as shop
from ..kit import FRONT, SIDE, TOP, Door, Part, plate, rect, vertex_normals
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
    if v.level == "close" and any(p.name == "TREAD BLOCK" for p in m.parts):
        from ..truck_frame import BUDGET
        m.parts = wheels.preserve_tread(m.parts, BUDGET["body"][0])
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
        fittings.lamp(b, a, e, y, z, y != 0)
        b.box("INSIDE LAMP", "plate_white", (a, e), (y - .05, y + .05), (z - .020, z + .012), .006, both=y != 0)
        if y == 0:                                                           # in the middle there is one
            b.lamp("INSIDE LAMP", f"inside_{k + first}", "cab", (e - a - .05, .06, .010), (-(a + e) / 2, 0, z - .022), (0, 0, -1), b.v.pick(.004, 0, 0), "lens_white")
            continue
        for s, q in ((1, "L"), (-1, "R")) if len(b.sides) > 1 else ((b.sides[0], "L" if b.sides[0] > 0 else "R"),):
            b.lamp("INSIDE LAMP", f"inside_{k + first}.{q}", "cab", (e - a - .05, .06, .010), (-(a + e) / 2, s * y, z - .022), (0, 0, -1), b.v.pick(.004, 0, 0), "lens_white")


# --------------------------------------------------------------------------------------------- furniture, along the wall of ``b.sides``
DRAWERS = (.300, .220, .140, .100)       # a workshop bay's drawers from below: their shares of the front


def cupboards(b, d0, d1, z0, z1, deep, mat="grey", rows=1, kind="doors", wall=None, wide=.62, wells=()):
    """A row of cupboards against the wall: doors, or drawers of different heights, with their grips. ``wall`` = the y of its back; ``wells`` = [(from, to), …] where a basin hangs in it."""
    y = b.h - IN if wall is None else wall
    if not b.near or d1 - d0 < .15:
        return
    f = y - deep
    cuts = sorted({d0, d1, *(min(d1, max(d0, q)) for w in wells for q in w)})
    for a, e in zip(cuts, cuts[1:]):
        well = any(w[0] <= (a + e) / 2 <= w[1] for w in wells)
        b.box("CUPBOARD", mat, (a, e), (f, y + .002), (z0, z1 - (.215 if well else 0)), 0 if len(cuts) > 2 else .004, both=True)
        if well:                                                             # its front goes up to the top all the same
            b.box("CUPBOARD", mat, (a, e), (f, f + .018), (z1 - .216, z1), 0, both=True, seg=0)
    n = max(1, round((d1 - d0) / wide))
    w = (d1 - d0) / n
    if kind == "drawers":
        part = np.concatenate([[0], np.cumsum(DRAWERS)]) / sum(DRAWERS)
    else:
        part = np.linspace(0, 1, rows + 1)
    for k in range(n):
        a, e = d0 + w * k + .006, d0 + w * (k + 1) - .006
        if kind == "drawers" and not b.v.close:                              # further off one sees the bays and the lines between the drawers
            b.box("CUPBOARD DOOR", "case_blue", (a, e), (f - .016, f + .001), (z0 + .006, z1 - .006), 0, both=True, seg=0)
            for q in part[2:-2]:
                b.box("CUPBOARD GRIP", "alu", (a + .04, e - .04), (f - .024, f - .015), (z0 + (z1 - z0) * q - .040, z0 + (z1 - z0) * q - .022), 0, both=True, seg=0)
            continue
        for q in range(len(part) - 1) if b.v.close else ():
            u, o = z0 + (z1 - z0) * part[q] + .003, z0 + (z1 - z0) * part[q + 1] - .003
            if kind == "drawers":
                shop.drawer(b, a, e, f, u, o, .115 if k == 1 and q == 2 and b.v.open == "set" else 0)
            else:
                b.box("CUPBOARD DOOR", "plate_white" if mat == "grey" else mat, (a, e), (f - .016, f + .001), (u, o), .003, both=True)
                g = e - .045 if k % 2 == 0 else a + .045
                b.box("CUPBOARD GRIP", "alu", (g - .008, g + .008), (f - .040, f - .015), ((u + o) / 2 - .06, (u + o) / 2 + .06), 0, both=True, seg=0)


def bench_top(b, d0, d1, z, deep, mat="wood", wall=None, legs=False, thick=.040, holes=()):
    """A worktop; ``holes`` = [(d0, d1, y0, y1), …] cut for basins."""
    y = b.h - IN if wall is None else wall
    if not b.near:
        return
    if holes:
        b.put(plate("BENCH TOP", mat, rect(-d1, y - deep, -d0, y + .002, .004, 1), TOP, z - thick, z, 0, "body", tuple(rect(-q, u, -p, w, .035, b.v.pick(4, 1, 1)) for p, q, u, w in holes)), both=True)
    else:
        b.box("BENCH TOP", mat, (d0, d1), (y - deep, y + .002), (z - thick, z), .006, both=True)
    if b.v.close:
        b.box("BENCH NOSING", "stainless", (d0, d1), (y - deep - .002, y - deep + .002), (z - thick + .005, z - .006), 0, both=True)
    for d in (d0 + .05, d1 - .05) if legs else ():
        b.box("BENCH LEG", "alu", (d - .022, d + .022), (y - deep + .04, y - deep + .084), (FLOOR, z - thick + .002), .003, both=True)


def counter(b, d0, d1, z0, z, deep, mat="plate_white", top="stainless", sinks=(), rows=1, wide=.62, kind="doors", thick=.040, wall=None):
    """Cupboards under a worktop, basins let into it at ``sinks``."""
    y = b.h - IN if wall is None else wall
    m = y - deep / 2 - .02
    cupboards(b, d0, d1, z0, z - thick + .002, deep - .04, mat, rows, kind, wall, wide, wells=[(q - .215, q + .215) for q in sinks])
    bench_top(b, d0, d1, z, deep, top, wall, thick=thick, holes=[(q - .19, q + .19, m - .13, m + .13) for q in sinks])
    for q in sinks:
        basin(b, q, m, z)


def basin(b, d, y, z):
    """A bowl under a hole in a worktop, its rim, drain and tap."""
    if not b.near:
        return
    n = b.v.pick(4, 1, 1)
    b.put(plate("SINK", "stainless", rect(-d - .196, y - .136, -d + .196, y + .136, .040, n), TOP, z - .180, z - .001, 0, "body", (rect(-d - .188, y - .128, -d + .188, y + .128, .035, n),)), both=True)
    b.box("SINK", "stainless", (d - .190, d + .190), (y - .130, y + .130), (z - .184, z - .176), 0, both=True, seg=0)
    if b.v.close:
        b.put(plate("SINK RIM", "stainless", rect(-d - .215, y - .155, -d + .215, y + .155, .045, n), TOP, z - .001, z + .003, 0, "body", (rect(-d - .188, y - .128, -d + .188, y + .128, .035, n),)), both=True)
        b.rod("SINK DRAIN", "dark", [(d, y, z - .1765), (d, y, z - .1745)], .030, 16, both=True)
    b.rod("TAP", "chrome", [(d, y + .175, z - .002), (d, y + .175, z + .20), (d, y + .13, z + .25), (d, y + .04, z + .235)], .011, b.v.pick(10, 5, 3), both=True)
    if b.v.close:
        b.rod("TAP", "chrome", [(d, y + .175, z + .05), (d + .055, y + .175, z + .075)], .008, 8, both=True)


def tools(b, d0, d1, z0, z1, wall=None):
    """A perforated sheet with tools on hooks: spanners by size, hammers, pliers."""
    y = b.h - IN if wall is None else wall
    if not b.near or d1 - d0 < .16 or z1 - z0 < .25:
        return
    b.box("TOOL WALL", "grey", (d0, d1), (y - .014, y + .002), (z0, z1), .003, both=True)
    f, k = H.Face(b), 0
    if b.v.close:
        f.heads([(d, y - .014, z) for d in np.arange(d0 + .05, d1 - .03, .06) for z in np.arange(z0 + .05, z1 - .03, .10)], .005, "dark", "dot", out="in")
    for d in np.arange(d0 + .09, d1 - .06, .104 if b.v.close else .80):
        t, w = z1 - .036, y - .013
        if b.v.close:
            if k < 9:
                b.rod("TOOL HOOK", "steel", [(d, y - .008, t - .012), (d, y - .034, t - .012), (d, y - .038, t - .002)], .003, 5, both=True)
            else:
                shop.tool_clip(b, d, y, t, k in (12, 17))
        if k in (12, 17):                                                       # a hammer, its head on two pins
            b.box("TOOL", "wood", (d - .012, d + .012), (y - .038, w), (t - .26, t), 0, both=True, seg=0)
            b.box("TOOL", "steel", (d - .045, d + .045), (y - .046, w), (t - .04, t), 0, both=True, seg=0)
        elif k >= 9:                                                     # a screwdriver
            b.rod("TOOL", "steel", [(d, y - .027, t - .222 + .012 * (k % 4)), (d, y - .027, t - .09)], .0045, b.v.pick(8, 4, 3), both=True)
            b.rod("TOOL", ("red_hose", "case_blue", "black")[k % 3], [(d, y - .027, t - .10), (d, y - .027, t)], .014, b.v.pick(10, 5, 3), both=True)
        elif not b.v.close:
            b.box("TOOL", "chrome", (d - .009, d + .009), (y - .022, w), (t - .26, t), 0, both=True, seg=0)
        else:                                                                # a spanner: a ring above, an open jaw below, each a size smaller
            q, long = 1 - .052 * k, .214 - .011 * k
            e = .024 * q
            shop.outline(b, d, y - .014, t, long, e)
            b.across("TOOL", "chrome", rect(d - e, t - 2 * e + .004, d + e, t + .004, e * .95, 5), y - .024, w, both=True, holes=(rect(d - e * .55, t - e * 1.55 + .004, d + e * .55, t - e * .45 + .004, e * .5, 3),))
            b.box("TOOL", "chrome", (d - .008 * q, d + .008 * q), (y - .021, w - .001), (t - long, t - 1.9 * e + .004), 0, both=True, seg=0)
            g = t - long
            b.across("TOOL", "chrome", [(d - .010, g + .012), (d - e, g - .010), (d - e * .8, g - .036), (d - e * .42, g - .036), (d - e * .42, g - .012), (d + e * .42, g - .012), (d + e * .42, g - .036), (d + e * .8, g - .036), (d + e, g - .010), (d + .010, g + .012)], y - .024, w, both=True)
        k += 1


SEAT = math.sqrt((.33 + .018) ** 2 - .19 ** 2)     # how far under a tyre's middle the tubes lie it stands on


def small_parts(b, d0, d1, z):
    """A row of open boxes on a rail along the wall over a bench, a vice, a tray with sockets."""
    if not b.v.close or d1 - d0 < .5:
        return
    y = b.h - IN
    b.box("PARTS RAIL", "grey", (d0, d1), (y - .010, y + .002), (z + .12, z + .15), 0, both=True, seg=0)
    for k, d in enumerate(np.arange(d0 + .02, d1 - .12, .125)):
        x0, x1, m = d, d + .112, ("yellow_hose", "case_blue", "case_red")[k // 3 % 3]
        b.run("PARTS BOX", m, [(y - .010, z + .012), (y - .165, z + .012), (y - .180, z + .062), (y - .176, z + .062), (y - .162, z + .017), (y - .014, z + .017), (y - .014, z + .13), (y - .010, z + .13)], x0, x1, both=True)
        for x in (x0, x1 - .003):
            b.run("PARTS BOX", m, [(y - .010, z + .012), (y - .165, z + .012), (y - .176, z + .055), (y - .130, z + .075), (y - .010, z + .125)], x, x + .003, both=True)
        b.box("PARTS", "steel" if k % 2 else "dark", (x0 + .004, x1 - .004), (y - .150, y - .016), (z + .016, z + .040), 0, both=True, seg=0)


def vice(b, d, y, z):
    """A vice bolted on a bench's edge at ``y``: foot, two jaws, spindle with its bar."""
    if not b.v.close:
        return
    put = dict(both=True)
    shop.vice_fixings(b, d, y, z)
    b.box("VICE", "case_blue", (d - .06, d + .06), (y + .02, y + .16), (z - .001, z + .035), .004, **put)
    b.box("VICE", "case_blue", (d - .055, d + .055), (y + .085, y + .135), (z + .034, z + .125), .006, **put)
    b.box("VICE", "case_blue", (d - .055, d + .055), (y - .005, y + .035), (z + .045, z + .125), .006, **put)
    b.rod("VICE", "steel", [(d, y + .034, z + .068), (d, y + .086, z + .068)], .022, 12, **put)
    b.box("VICE JAW", "stainless", (d - .056, d + .056), (y + .034, y + .040), (z + .096, z + .126), 0, seg=0, **put)
    b.box("VICE JAW", "stainless", (d - .056, d + .056), (y + .080, y + .086), (z + .096, z + .126), 0, seg=0, **put)
    b.rod("VICE", "chrome", [(d, y - .004, z + .068), (d, y - .070, z + .068)], .010, 10, **put)
    b.rod("VICE", "chrome", [(d - .085, y - .060, z + .068), (d + .085, y - .060, z + .068)], .005, 6, **put)


def socket_tray(b, d, y, z):
    """A dark tray with sockets by size."""
    if not b.v.close:
        return
    b.box("SOCKET TRAY", "dark", (d - .18, d + .18), (y - .055, y + .055), (z - .001, z + .014), .003, both=True)
    for k in range(9):
        r = .008 + .0011 * k
        b.rod("SOCKET", "chrome", [(d - .155 + .038 * k, y + .018, z + .013), (d - .155 + .038 * k, y + .018, z + .045)], r, 8, both=True)
    b.rod("SOCKET", "chrome", [(d - .14, y - .028, z + .021), (d + .10, y - .028, z + .021)], .008, 8, both=True)


def tyre_rack(b, d0, d1, z0, rows=2, r=.33, wall=None):
    """Tyres standing side by side between two rails, a row above the other."""
    y = b.h - IN if wall is None else wall
    if not b.near:
        return
    step, n = .30, max(1, int((d1 - d0 - .10) / .30))
    for q in range(rows):
        z = z0 + q * (2 * r + .10)
        for w in (r - .19, r + .19):                                          # two tubes the tyres sit in
            b.rod("TYRE RACK", "alu", [(d0, y - w, z + r + .035 - SEAT), (d1, y - w, z + r + .035 - SEAT)], .018, 10 if b.v.close else 4, both=True)
        if b.v.close:
            b.box("TYRE STRAP", "tape", (d0 + .02, d1 - .02), (y - 2 * r - .003, y - 2 * r + .001), (z + r + .02, z + r + .055), 0, both=True, seg=0)
        for d in (d0 + .010, d1 - .010) if b.v.close else ():
            b.rod("TYRE STRAP EYE", "steel", [(d, y - 2 * r + .02, z + r + .0375), (d, y - 2 * r - .010, z + r + .0375)], .014, 10, both=True)
        for s in b.sides:
            for k in range(n):
                wheels.wheel(b, "RACK TYRE", d0 + .05 + step * (k + .5), s * (y - r), z + r + .035, r, .25, axis="x", face=-1 if k == 0 else 1)
        wheels.rack(b, d0, d1, y, z, FLOOR, r)
    top = z0 + rows * (2 * r + .10)
    for d in (d0, d1):
        for w in (.02, 2 * r - .02):
            b.box("TYRE RACK", "alu", (d - .018, d + .018), (y - w - .018, y - w + .018), (FLOOR, top), .003, both=True)
        for q in range(rows):
            z = z0 + q * (2 * r + .10)
            b.box("TYRE RACK", "alu", (d - .012, d + .012), (y - 2 * r + .02, y - .02), (z + r + .035 - SEAT - .020, z + r + .035 - SEAT + .012), .002, both=True)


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


def desk(b, d0, d1, y, f, node="body", screens=()):
    """A desk against the wall at ``y`` on a floor at ``f``: top, legs, drawers on wheels, screens on an arm, keyboard, papers, a lamp, a tray."""
    if not b.near:
        return
    put = dict(both=True, node=node)
    b.box("DESK", "wood", (d0, d1), (y - .62, y - .002), (f + .710, f + .740), .006, **put)
    for d in (d0 + .05, d1 - .05):
        for w in (y - .58, y - .06):
            b.box("DESK", "alu", (d - .020, d + .020), (w - .020, w + .020), (f, f + .712), .003, **put)
        if b.v.close:
            b.box("DESK", "alu", (d - .015, d + .015), (y - .561, y - .079), (f + .655, f + .700), 0, seg=0, **put)
    if d1 - d0 > 1.1:                                                        # drawers under one end
        b.box("DESK DRAWERS", "plate_white", (d1 - .50, d1 - .09), (y - .55, y - .08), (f + (.05 if b.v.close else -.012), f + (.58 if b.v.close else .712)), .004, **put)
        for d in (d1 - .46, d1 - .13) if b.v.close else ():
            for w in (y - .51, y - .12):
                fittings.drawer_wheel(b, d, w, f, node)
        for q in range(3) if b.v.close else ():
            b.box("DESK DRAWERS", "grey", (d1 - .47, d1 - .12), (y - .556, y - .549), (f + .075 + .165 * q, f + .215 + .165 * q), 0, seg=0, **put)
            b.box("DESK DRAWERS", "alu", (d1 - .36, d1 - .23), (y - .566, y - .555), (f + .175 + .165 * q, f + .187 + .165 * q), 0, seg=0, **put)
    t = f + .740
    for d in screens:
        b.box("SCREEN", "black", (d - .29, d + .29), (y - .200, y - .172), (t + .12, t + .46), .006, **put)
        b.box("SCREEN FACE", "gloss", (d - .278, d + .278), (y - .2025, y - .199), (t + .135, t + .448), 0, seg=0, **put)
        b.box("SCREEN FOOT", "black", (d - .11, d + .11), (y - .27, y - .10), (t - .001, t + .012), .004, **put)
        b.box("SCREEN FOOT", "black", (d - .022, d + .022), (y - .173, y - .155), (t + .010, t + .30), .003, **put)
        if not b.v.close:
            continue
        for x in (d, d+.30):
            b.rod("DESK LEAD", "black", [(x,y-.38,t+.012), (x+.017,y-.321,t+.003), (d+.087,y-.240,t+.003), (d+.02,y-.17,t+.016)], .003, 5, **put)
        b.box("KEYBOARD", "dark", (d - .21, d + .21), (y - .50, y - .37), (t - .001, t + .018), .004, **put)
        if b.v.close:
            b.box("KEYBOARD", "grey", (d - .200, d + .200), (y - .490, y - .380), (t + .017, t + .0205), .001, **put)
            b.box("MOUSE", "black", (d + .27, d + .33), (y - .48, y - .38), (t - .001, t + .030), .012, seg=2, **put)
            b.box("PAPERS", "plate_white", (d + .40, d + .61), (y - .47, y - .17), (t - .0005, t + .012), 0, seg=0, **put) if d + .65 < d1 else None
            if d - .68 > d0:
                for h in (.0, .07):
                    b.box("DESK TRAY", "black", (d - .66, d - .42), (y - .36, y - .04), (t + h - .001, t + h + .008), .002, **put)
                for q in (d - .655, d - .425):
                    b.box("DESK TRAY", "black", (q - .004, q + .004), (y - .355, y - .045), (t, t + .095), 0, seg=0, **put)
                b.box("PAPERS", "plate_white", (d - .64, d - .44), (y - .34, y - .06), (t + .008, t + .030), 0, seg=0, **put)


def blind(b, d0, d1, z1, long, wall=None, z0=None):
    """A blind of slats before a window, drawn up most of the way."""
    y = b.h - IN if wall is None else wall
    if not b.near:
        return
    long = min(long, z1 - z0 - .06) if z0 is not None else long
    b.box("BLIND", "plate_white", (d0, d1), (y - .050, y - .004), (z1, z1 + .045), .004, both=True)
    for z in np.arange(z1 - .018, z1 - long, -.022 if b.v.close else -.066):
        b.box("BLIND", "plate_white", (d0 + .010, d1 - .010), (y - .040, y - .016), (z - .0022, z + .0022), 0, both=True, seg=0)
    for d in (d0 + .10, d1 - .10):
        b.box("BLIND", "plate_white", (d - .004, d + .004), (y - .0415, y - .0385), (z1 - long - .002, z1 + .002), 0, both=True, seg=0)
    b.box("BLIND", "alu", (d0 + .008, d1 - .008), (y - .040, y - .014), (z1 - long - .018, z1 - long), .003, both=True)


def sofa(b, d0, d1, deep=.62, mat="seat", back=True, wall=None, z=FLOOR):
    """A bench to sit on against the wall, a box below it."""
    y = b.h - IN if wall is None else wall
    if not b.near:
        return
    b.box("BENCH BOX", "wood", (d0, d1), (y - deep + .03, y + .002), (z, z + .36), .004, both=True)
    b.box("BENCH CUSHION", mat, (d0 + .004, d1 - .004), (y - deep, y - .002), (z + .355, z + .47), .030, both=True, seg=b.v.pick(2, 0, 0))
    if b.v.close:
        b.rod("CUSHION SEAM", "dark", [(x,y-deep,z+.423) for x in (d0+.026,d1-.026)], .003, 5, both=True)
        for x in np.arange(d0+.6,d1-.06,.6):
            b.rod("CUSHION JOINT", "dark", [(x,y-deep+.03,z+.47),(x,y-.03,z+.47)], .003, 5, both=True)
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


# --------------------------------------------------------------------------------------------- what a room one works in has on its walls and under its roof
def strap(b, d0, d1, z, deep, wall=None):
    """A lashing strap round what stands along the wall, its ends in eyes on the wall, a ratchet in it."""
    y = b.h - IN if wall is None else wall
    if not b.near:
        return
    b.box("LOAD STRAP", "strap", (d0, d1), (y - deep - .004, y - deep), (z - .025, z + .025), 0, both=True, seg=0)
    for d in (d0, d1):
        b.box("LOAD STRAP", "strap", (d - .002, d + .002), (y - deep - .004, y - .010), (z - .025, z + .025), 0, both=True, seg=0)
        b.box("STRAP EYE", "galv", (d - .030, d + .030), (y - .014, y + .002), (z - .040, z + .040), .004, both=True)
    m = d0 + (d1 - d0) * .30
    if b.v.close:
        return wheels.ratchet(b, m, y - deep - .004, z, wall=True)
    b.box("STRAP RATCHET", "galv", (m - .055, m + .055), (y - deep - .030, y - deep - .003), (z - .032, z + .032), .006, both=True)


def outlets(b, ds, z, wall=None):
    """Pairs of covered sockets on a strip over a dry bench."""
    y = b.h - IN if wall is None else wall
    for d in ds if b.v.close else ():
        fittings.sockets(b, d, y, z)


def trunking(b, d0, d1, z=None, drops=(), wall=None, low=FLOOR + 1.35):
    """An ivory cable duct along the corner under the roof, pipes going down from it."""
    y, z = b.h - IN if wall is None else wall, b.top - .166 if z is None else z
    if not b.v.close or d1 - d0 < .3:
        return
    b.box("CABLE DUCT", "plate_white", (d0, d1), (y - .045, y + .002), (z - .032, z + .032), .004, both=True)
    b.box("DUCT LID", "grey", (d0, d1), (y-.048, y-.045), (z-.027, z+.027), 0, both=True)
    for d in np.arange(d0 + .5, d1 - .1, 1.0):
        b.box("CABLE DUCT", "grey", (d - .012, d + .012), (y - .051, y - .044), (z - .034, z + .034), 0, both=True, seg=0)
    for d in drops:
        b.rod("CABLE PIPE", "plate_white", [(d, y - .0135, z - .030), (d, y - .0135, low)], .0125, 10, both=True)


def extinguisher(b, d, z=FLOOR + .55, wall=None):
    """A red cylinder on its bracket, the hose clipped back."""
    y = b.h - IN if wall is None else wall
    if not b.near:
        return
    c, n = y - .085, b.v.pick(18, 6, 4)
    b.rod("EXTINGUISHER", "red_hose", [(d, c, z), (d, c, z + .40), (d, c, z + .46)], (.0725, .0725, .028), n, both=True)
    b.rod("EXTINGUISHER", "black", [(d, c, z + .455), (d, c, z + .51)], .020, b.v.pick(10, 3, 3), both=True)
    if b.v.close:
        b.box("EXTINGUISHER", "black", (d - .015, d + .080), (c - .012, c + .012), (z + .505, z + .522), .004, both=True)
        b.rod("EXTINGUISHER", "black", [(d - .015, c, z + .49), (d - .080, c, z + .46), (d - .085, c, z + .34), (d - .083, c, z + .10)], .009, 8, both=True)
        b.box("EXTINGUISHER", "plate_white", (d - .045, d + .045), (c - .0745, c - .060), (z + .16, z + .30), 0, both=True, seg=0)
    for h in (z + .06, z + .33) if b.v.close else (z + .33,):
        b.box("EXTINGUISHER BRACKET", "steel", (d - .078, d + .078), (c - .001, y + .002), (h - .012, h + .012), .002, both=True)


def grilles(b, ds, y=0.0, wide=.55):
    """Square return grilles for the air under the roof."""
    z = b.top - .088
    for d in ds if b.near else ():
        b.box("AIR GRILLE", "grey", (d - wide / 2, d + wide / 2), (y - wide / 2, y + wide / 2), (z - .020, z + .006), .006)
        b.box("AIR GRILLE", "dark", (d - wide / 2 + .03, d + wide / 2 - .03), (y - wide / 2 + .03, y + wide / 2 - .03), (z - .0215, z - .019), 0, seg=0)
        for q in np.linspace(-wide / 2 + .06, wide / 2 - .06, 9) if b.v.close else ():
            b.across("AIR GRILLE", "grey", [(d + q - .016, z - .030), (d + q - .013, z - .032), (d + q + .013, z - .021), (d + q + .010, z - .019)], y - wide / 2 + .028, y + wide / 2 - .028)


def wall_across(b, d, mat="plate_white", door=None, z1=None, wide=.76, tall=1.95, y=None, window=False, node="room_door", open=0.0):
    """A partition across the body at ``d``; ``door`` = the y of its doorway's middle (None: closed)."""
    if not b.near:
        return
    y1, z1 = b.h - IN + .002 if y is None else y, b.top - .09 if z1 is None else z1
    holes = []
    if door is not None:
        a, e, t = door - wide / 2, door + wide / 2, min(FLOOR + tall, z1 - .10)
        holes.append(rect(a, FLOOR + .012, e, t, .01, 1))
    b.put(plate("PARTITION", mat, [(-y1, FLOOR), (y1, FLOOR), (y1, min(z1, b.top - .134)), (b.h - .054, min(z1, b.top - .134)), (b.h - .054, z1), (.054 - b.h, z1), (.054 - b.h, min(z1, b.top - .134)), (-y1, min(z1, b.top - .134))], FRONT, -d - .018, -d + .018, 0, "body", tuple(holes)))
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
    """Hydraulic legs under the floor's edge, their feet on the road (or drawn up): the bright rod runs in a gland and stays .12 m and more inside its tube; two hoses to the frame."""
    y = b.h - .20 if y is None else y
    lo = road(b) + .012 if down else -.62
    for d in ds:
        if not b.near:
            b.box(name, "steel", (d - .05, d + .05), (y - .05, y + .05), (lo, .06), 0, both=True, seg=0)
            continue
        b.box(name, "chassis", (d - .070, d + .070), (y - .070, y + .070), (-.46, .152), .010, both=True)
        b.rod(name + " GLAND", "black", [(d, y, -.440), (d, y, -.482), (d, y, -.490)], (.060, .060, .046), b.v.pick(18, 8, 4), both=True)
        b.rod(name, "chrome", [(d, y, -.32), (d, y, lo + .04 if down else -.56)], .040, b.v.pick(18, 9, 4), both=True)
        b.box(name + " FOOT", "galv", (d - .16, d + .16), (y - .13, y + .13), (lo, lo + .026) if down else (-.60, -.574), .008, both=True)
        b.rod(name + " FOOT", "galv", [(d, y, lo + .02 if down else -.58), (d, y, lo + .085 if down else -.545)], (.085, .052), 14, both=True)
        if b.v.close:
            for z, q in ((-.40, .035), (-.05, .060)):
                b.rod(name + " PORT", "steel", [(d + q, y - .066, z), (d + q, y - .092, z)], .013, 8, both=True)
                b.rod("LEG HOSE", "black", [(d + q, y - .088, z), (d + q, y - .150, z + .02), (d + q, y - .30, .02 + .1 * q), (d + q, .455, .05)], .008, 8, both=True, spline=4)
        if down:
            b.box("GROUND PAD", "wood", (d - .24, d + .24), (y - .21, y + .21), (road(b) - .012, lo + .002), .006, both=True)


def stair(b, d0, d1, z=FLOOR, out=None, rail=True, y=None, low=None):
    """Steps that stand on the road before a door in the side: treads between two strings, a handrail on each. ``out`` = where the top step ends."""
    y = b.h + .02 if y is None else y
    top, low = z - .03, road(b) if low is None else low
    n = max(2, math.ceil((top - low) / .205))
    rise, run = (top - low) / n, .255
    f = H.Face(b)
    if not b.near:
        for k in range(n - 1):
            b.box("STAIR", "alu", (d0, d1), (y + run * k, y + run * (k + 1)), (top - rise * (k + 1) - .04, top - rise * (k + 1)), 0, both=True, seg=0)
        return
    land = .30
    b.box("STAIR", "alu", (d0, d1), (y, y + land), (top - .045, top), 0, both=True, seg=0)
    for k in range(1, n):
        a, h = y + land + run * (k - 1), top - rise * k
        b.box("STAIR", "alu", (d0, d1), (a, a + run + .02), (h - .035, h), 0, both=True, seg=0)
        if b.v.close:
            for q in np.linspace(a + .03, a + run - .01, 6):
                b.box("STAIR GRIP", "alu", (d0 + .03, d1 - .03), (q - .004, q + .004), (h - .001, h + .004), 0, both=True, seg=0)
        b.box("STEP EDGE", "yellow_hose", (d0 + .01, d1 - .01), (a + run + .010, a + run + .024), (h - .020, h + .002), 0, both=True, seg=0)
    e = y + land + run * (n - 1) + .02
    for d in (d0, d1):
        o = [(y, top - .10), (y, top - .02), (y + land, top - .02), (e, low + rise - .02), (e, low), (e - .10, low), (y + land - .04, top - .14)]
        f.b.put(plate("STAIR SIDE", "alu", o, FRONT, -d - .014, -d + .014), both=True)
        for q, h in ((y + .03, top), (y + land, top)):
            b.rod("STAIR POST", "alu", [(d, q, h - .08), (d, q, h + .92)], .019, b.v.pick(10, 4, 3), both=True) if rail else None
        if rail:
            b.rod("STAIR POST", "alu", [(d, e - .10, low + rise * .6), (d, e - .10, low + rise + .92)], .019, b.v.pick(10, 4, 3), both=True)
            b.rod("STAIR RAIL", "alu", [(d, y + .03, top + .92), (d, y + land, top + .92), (d, e - .10, low + rise + .92)], .021, b.v.pick(12, 4, 3), both=True)
            not b.v.close or b.rod("STAIR RAIL", "alu", [(d, y + .03, top + .46), (d, y + land, top + .46), (d, e - .10, low + rise + .46)], .013, b.v.pick(8, 3, 3), both=True)
    b.box("STAIR HOOK", "galv", (d0 + .05, d1 - .05), (y - .022, y + .02), (top - .06, top - .035), .003, both=True)


def stairs(b, v, things, rail=True, low=None):
    """One before every open door in a side, beside its leaf; ``low`` = the ground, where that is not the road."""
    for w in ("left", "right"):
        with b.only(1 if w == "left" else -1):
            for i in things.on(w):
                if i.sort in ("door", "double", "sliding") and i.up < .3 and S.share(v, i) > 0:
                    leaf = i.sort != "sliding"                                # the leaf stands open at its hinge: the rail keeps clear of it
                    a = .15 if leaf and (i.sort == "double" or i.hinge == "front") else .04
                    e = .15 if leaf and (i.sort == "double" or i.hinge != "front") else .04
                    stair(b, i.at + a, i.end - e, rail=rail, low=low)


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
    b.box("TENT TRACK", "alu", (d0, d1), (b.h + .0065, y + .025), (z - .050, z + .012), .005, both=True)
    b.box("TENT BEAM", "alu", (d0, d1), (e - .040, e + .020), (top - .085, top + .008), .008, both=True)
    f = H.Face(b)
    for d in at:
        f.rod("TENT BEAM", "alu", [(d, y + .01, z - .030), (d, e - .02, top - .035)], .026, 10)
        b.box("TENT POST", "alu", (d - .035, d + .035), (e - .045, e + .025), (low + .02, top - .02), .008, both=True)
        b.box("TENT FOOT", "galv", (d - .13, d + .13), (e - .14, e + .12), (low - .004, low + .024), .006, both=True)
        f.rod("TENT BRACE", "alu", [(d, e - .75, top + (z - top) * (.75 / (e - y)) - .055), (d, e - .02, top - .75)], .014, 8)
        if b.v.close:
            fittings.canopy(b, d, y, e, z, top)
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


SLID = .090                              # a slid-out room's floor stands this much over the main floor
SILL = FLOOR + .034                      # … its lower edge: over the side sill


def between(b, want) -> float:
    """The middle between two cross bearers near ``want``: a beam across finds room there."""
    from ._closed import bearers
    at = bearers(b.L)
    m = (at[1:] + at[:-1]) / 2
    return float(m[np.abs(m - want).argmin()])


def slid_out(b, d0, d1, z0, z1, out, node, share, mat="body", inner="plate_white", window=True):
    """A room in the side that slides out: its outer wall lies in the body's side on the road; roof, floor and ends follow it, a strip that slopes down to the main floor before it. It
    hangs on two beams that run out from under the floor through sleeves in the sill. Drawn pushed in, moved by its hinge."""
    y, t = b.h - .012, .045
    deep = out + .06
    put = dict(both=True, node=node)
    pane = [rect(d0 + (d1 - d0) * .20, z0 + .95, d1 - (d1 - d0) * .20, z0 + 1.60, .06, b.v.pick(6, 3, 1))] if window else []
    b.across("SLIDE WALL", mat, rect(d0, z0, d1, z1, .02, b.v.pick(4, 2, 1)), y - t, y + .006, holes=tuple(pane), **put)
    if window:
        b.across("WINDOW", "smoke", pane[0], y - .020, y - .012, **put)
    if share or b.v.close:
        f0 = FLOOR + SLID
        b.box("SLIDE FLOOR", "ply_floor", (d0 + .01, d1 - .01), (y - deep, y - t + .001), (z0 + .004, f0), 0, seg=0, **put)
        b.box("SLIDE ROOF", mat, (d0 + .01, d1 - .01), (y - deep, y - t + .001), (z1 - .050, z1 - .004), 0, seg=0, **put)
        for a, e in ((d0 + .004, d0 + .040), (d1 - .040, d1 - .004)) if b.near else ():
            b.box("SLIDE END", mat, (a, e), (y - deep, y - t + .001), (z0 + .05, z1 - .045), 0, seg=0, **put)
        if b.near:                                                           # down to the main floor: a ribbed strip that drags along
            q = y - deep
            b.run("SLIDE THRESHOLD", "alu", [(q + .002, f0 + .003), (q + .002, f0 - .020), (q - .29, FLOOR + .003), (q - .30, FLOOR + .003), (q - .30, FLOOR + .007), (q - .02, f0 + .003)], d0 + .05, d1 - .05, **put)
            for u in np.linspace(.12, .88, 5) if b.v.close else ():
                b.box("SLIDE THRESHOLD", "dark", (d0 + .09, d1 - .09), (q - .30 * u - .006, q - .30 * u + .006), (f0 - (SLID - .006) * u + .002, f0 - (SLID - .006) * u + .0065), 0, seg=0, **put)
    if b.near:
        f = H.Face(b)
        f.ring("SLIDE SEAL", "rubber", d0 - .030, d1 + .030, z0 - .030, z1 + .030, .034, y - .030, y + .010, .03, f.n(4, 2))
        q = H.Face(b, node)
        q.ring("SLIDE EDGE", "alu", d0 + .002, d1 - .002, z0 + .002, z1 - .002, .030, y - .004, y + .010, .02, f.n(4, 2))
        if window:
            q.ring("WINDOW FRAME", "black", *(pane_box(pane[0])), .028, y - .024, y + .012, .06, f.n(5, 3))
        for d in (between(b, d0 + .40), between(b, d1 - .40)):
            if b.v.close:
                b.across("SLIDE SLEEVE", "steel", rect(d - .062, .030, d + .062, .150, .008, 2), y - .004, y + .008, both=True, holes=(rect(d - .040, .044, d + .040, .138, .004, 1),))
            b.box("SLIDE BEAM", "galv", (d - .035, d + .035), (y - deep - .25, y - .010), (.050, .134), .004, **put)
            if share:                                                        # what the room stands on at the beam's end
                b.box("SLIDE BRACKET", "galv", (d - .045, d + .045), (y - .16, y - .012), (.133, z0 + .006), .004, **put)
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
        # Pull the hem above the wheel straps, with the centre of the underbody inboard of them.
        arch_height = max(.0, min(1., (.56 - min(abs(d-d0-long*a) for a in (.185, .80))) / .17))
        lip = foot + (.68 + z - foot)*arch_height
        if b.v.close and arch_height:
            sec = [(w, max(u, lip + max(.0, u-foot)*.15)) for w, u in sec]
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
    b.box("CAR UNDERSIDE", "black", (d0 + .25, d0 + long - .25), (y - wide / 2 + .28, y + wide / 2 - .28), (z + low + .03, z + (.62 if b.v.close else low + .24)), .02, node=node)
    r = .32
    for u in (.185, .80):
        for s in (1, -1):
            d, w = d0 + long * u, y + s * (wide / 2 - .115)
            wheels.wheel(b, "CAR WHEEL", d, w, z + r, r, .20, node=node, face=s)
            if b.v.close:                                                    # a chock before the wheel, its foot in the track's holes
                q = d - r - .015
                b.across("WHEEL CHOCK", "yellow_hose", [(q - .045, z + .001), (q + .150, z + .001), (q + .110, z + .030), (q + .062, z + .092), (q + .035, z + .105), (q - .045, z + .02)], w - .165 if s > 0 else w + .035, w - .035 if s > 0 else w + .165, node=node)
            if hold == "straps":                                             # a strap over the tyre, a ratchet behind it
                a = np.linspace(.12, math.pi - .12, b.v.pick(10, 6, 3))
                pts = [(d - r - .10, z + .012), *((d - (r + .008) * math.cos(t), z + r + (r + .008) * math.sin(t)) for t in a), (d + r + .10, z + .012)]
                o = [(q, h) for q, h in pts] + [(d + (q - d) * 1.018, z + r + (h - z - r) * 1.018 if h > z + .05 else h - .006) for q, h in pts[::-1]]
                b.across("WHEEL STRAP", "strap", o, w - .025, w + .025, node=node)
                if b.v.close:
                    for side in (-1,1):
                        x = d + side*(r+.10)
                        wheels.anchor(b, x, w, z, side, node)
                    wheels.ratchet(b, d + r + .10, w, z + .009, node)
                else:
                    b.box("STRAP RATCHET", "galv", (d + r + .05, d + r + .15), (w - .035, w + .035), (z + .004, z + .055), .006, node=node)
            elif hold == "nets":
                if b.v.close:
                    for side in (-1, 1):
                        x = d + side * (r + .06)
                        b.box("NET ANCHOR", "steel", (x-.012, x+.012), (w-.092, w+.092), (z, z+.016), 0, node=node)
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
    step = .12 if b.busy else .085
    f = H.Face(b, node)
    f.heads([(d, w, z + .010) for j, w in enumerate(np.arange(y - wide / 2 + .07, y + wide / 2 - .03, .10)) for d in np.arange(d0 + .06 + step / 2 * (j % 2), d1 - .04, step)], .021, "dark", "dot", "TRACK HOLE", "z")


def winch(b, d, y, z, rope=0.0, hook=True):
    """An electric winch: drum between two cheeks, motor, a roller fairlead, its rope with a hook laid out by ``rope`` metres."""
    if not b.near:
        return
    b.box("WINCH", "black", (d - .11, d + .11), (y - .21, y + .21), (z - .001, z + .014), .003)
    for s in (-.13, .13):
        b.rod("WINCH", "black", [(d, y + s - .018, z + .095), (d, y + s + .018, z + .095)], .082, 18)
    if b.v.close and hook and not rope:                                               # the hook hangs in an eye before the rollers, the lead goes down through the floor
        b.rod("WINCH ROPE", "steel", [(d + .05, y, z + .062), (d + .13, y, z + .058), (d + .205, y, z + .044)], .005, 6)
        b.rod("WINCH HOOK", "yellow_hose", [(d + .200, y, z + .046), (d + .245, y, z + .034), (d + .272, y, z + .040), (d + .262, y, z + .058)], .007, 6)
        b.box("WINCH EYE", "galv", (d + .225, d + .305), (y - .028, y + .028), (z - .001, z + .008), .002)
        b.rod("WINCH EYE", "galv", [(d + .265, y - .018, z + .004), (d + .265, y - .014, z + .040), (d + .265, y + .014, z + .040), (d + .265, y + .018, z + .004)], .006, 6)
        for w, m in ((.262, "red_hose"), (.284, "black")):
            b.rod("WINCH LEAD", m, [(d, y - w, z + .10), (d - .09, y - w, z + .10), (d - .115, y - w, z + .06), (d - .115, y - w, z - .002)], .006, 6)
    b.rod("WINCH ROPE", "steel", [(d, y - .115, z + .095), (d, y + .115, z + .095)], .058, 16)
    b.rod("WINCH", "grey", [(d, y - .30, z + .095), (d, y - .145, z + .095)], .068, 16)
    b.rod("WINCH", "grey", [(d, y + .145, z + .095), (d, y + .24, z + .095)], .060, 16)
    for s in (-.085, .085):
        b.rod("WINCH ROLLER", "chrome", [(d + .13, y + s, z + .012), (d + .13, y + s, z + .15)], .015, 10)
    b.box("WINCH", "black", (d + .10, d + .15), (y - .12, y + .12), (z - .001, z + .014), .002)
    if rope:
        b.rod("WINCH ROPE", "steel", [(d + .05, y, z + .062), (d + .13, y, z + .055), (d + rope, y, z + .014)], .005, 6)
        b.box("WINCH HOOK", "yellow_hose", (d + rope - .01, d + rope + .09), (y - .02, y + .02), (z + .002, z + .034), .008)
