"""The sides of a coach (task 0888b): a belt line high above the wheels, under it a smooth band, under that the luggage flaps, a black sweep that falls from the belt to
the door and the driver's window. Drawn like every bay (``sides.py``), which hands over to this file where the belt lies as high as ``BELT``."""
from __future__ import annotations

import math

import numpy as np

from ..bus_kit import Tile, box, circle, cover, cross, m3, rounded, swing
from ..bus_open import Opens
from ..kit import Door as Hinge
from ..van_kit import through
from ._kit import flat, rbox

LINE = 1.45                             # the joint over the luggage flaps
BELT = 1.95                             # a panel that reaches this high is a coach's


def high(v) -> bool:
    return v.z0 <= v.skirt + .001 and v.z1 >= BELT


def sweep(v) -> list:
    """The black that falls from the belt line to the front: an outline in this bay, [] = none here."""
    if not v.sweep:
        return []
    L, z = v.length, v.z1
    w = min(L - .02, .80)
    d = z - v.sweep
    line = through([(0, v.sweep), (-.24 * w, v.sweep + .60 * d), (-.36 * w, v.sweep + .75 * d), (-.68 * w, z - .06 * d), (-w, z)], .03)
    return [*map(tuple, line), (.0, z)]


def bay(b, v, holes=(), lower=True):
    """The band under the windows and the sheet below it."""
    L, s = v.length, sweep(v)
    holes = [*holes, *([s] if s else [])]
    b.sheet("SIDE PANEL", "body", box(0, -L, LINE + .003, v.z1 - .003, 0, 1), holes=holes, gap=0, lip=False)              # one long sheet: no joint from bay to bay
    if s:
        b.sheet("SIDE SWEEP", "gloss", s, 0)
    if lower:
        b.sheet("LUGGAGE PANEL", "body", box(0, -L, v.z0, LINE, 0, 1), holes=holes, low=True, bow=.0012)


def inner(b, v):
    b.add(flat("FLOOR", "grey", [(0, .60, v.floor_z), (-v.length, .60, v.floor_z), (-v.length, v.half - .03, v.floor_z), (0, v.half - .03, v.floor_z)][::-1]))
    b.inner("LINING", "interior", 0, -v.length, v.floor_z, v.z1)


def markers(b, v, node="body"):
    L, z, n = v.length, v.z0 + .085, len(b.out)
    if L > .9:
        b.lamp("SIDE MARKER", "side.L", "side_marker", (.095, .016, .032), (-.24, v.half + .001, z), (0, 1, 0), .005, "reflex_amber")
        if v.close:
            b.ring("MARKER HOLDER", "black", box(-.187, -.293, z - .021, z + .021, .006, 2), [(-.004, -.003), (.004, -.002), (.004, .002), (-.004, .003)], n=0)
    for p in b.out[n:]:
        p.node = node


def grille(v) -> tuple:
    """Where the engine breathes in the last bay: (x0, x1, z0, z1)."""
    w = min(1.05, v.length - .14)
    return -v.length + .07 + w, -v.length + .07, v.z0 + .13, LINE - .16


def hung(b, v, top):
    """The luggage flap up to ``top``: a sheet on two arms that swings out and up and stays upright (the arm turns, the flap turns back on it)."""
    L, near = v.length, b.near
    b.sheet("LUGGAGE FLAP", "body", box(0, -L, v.z0, top, 0, 1), low=True, bow=.0012, node="flap")
    if near:
        b.sheet("LUGGAGE FLAP BACK", "dark", box(0, -L, v.z0, top, 0, 1), -.022, gap=.02, lip=False, node="flap", low=True)
        b.sheet("LUGGAGE FLAP BACK", "room_grey", box(0, -L, v.z0, top, 0, 1), -.024, gap=.03, lip=False, node="flap", look=-1, low=True)
        for x in (-.20, -L + .20):                                     # two locks to press, a grip between them
            b.sheet("FLAP LOCK", "black", circle(x, v.z0 + .19, .017, v.pick(18, 8, 4)), .003, gap=0, r=.002, depth=.004, node="flap")
        b.sheet("FLAP HANDLE", "black", box(-L / 2 + .085, -L / 2 - .085, v.z0 + .165, v.z0 + .215, .022), .003, gap=0, r=.002, depth=.004, node="flap")
    r = min(.545, top - .18 - v.z0)
    py, pz, dy = v.half - .125, top - .10, .070
    dz = math.sqrt(r * r - dy * dy)
    for x in (-.075, -L + .075) if near else ():
        b.rail("FLAP ARM", "black", [(x, py, pz), (x, py + dy, pz - dz)], .014, 8)
        b.out[-1].node = "flap_arm"
        b.add(rbox("FLAP ARM FOOT", "black", (.05, .03, .08), (x, v.half - .046, pz - dz), .004 if v.close else 0, v.pick(1, 0, 0), node="flap"))
    if not near:                                                       # far away the arm is one small face: the flap still has something to hang on
        b.add(flat("FLAP ARM", "black", [(-.07, py, pz), (-.09, py, pz), (-.09, py + dy, pz - dz), (-.07, py + dy, pz - dz)], "flap_arm"))
    turn = math.degrees(math.atan2(dz, dy)) + 24.0
    b.doors["flap_arm"] = Hinge((-L / 2, py, pz), "x", turn)
    b.doors["flap"] = Hinge((-L / 2, py + dy, pz - dz), "x", -turn, "flap_arm")
    swing(b, {"flap_arm": v.open_luggage, "flap": v.open_luggage})


def lower_flap(v):
    """A luggage flap under a floor that is less high than a coach's: the bay below the floor, a sheet above it."""
    b, L, top = Tile(v), v.length, hold_top(v)
    if v.z1 - top > .03:
        b.behind(0, -L, top - .02, v.z1 + .02)
        b.sheet("SIDE PANEL", "body", box(0, -L, top, v.z1, 0, 1), bow=.0012)
    markers(b, v, "flap")
    hung(b, v, top)
    inner(b, v)
    return b.done()


def hold_top(v) -> float:
    if v.build == "ribbed":                                            # an old coach: up to its ribs (``old_sides.RIB_FROM``)
        return 1.34
    return LINE if high(v) else max(v.z0 + .45, min(v.z1, v.floor_z - .07))


def panel(v, flap):
    b, L = Tile(v), v.length
    if flap:
        b.behind(0, -L, LINE - .02, v.z1 + .02)
        bay(b, v, lower=False)
        markers(b, v, "flap")
        hung(b, v, LINE)
    elif v.vent and L > .55:
        x0, x1, z0, z1 = grille(v)
        o = rounded([(x1, z0), (x0 - .02, z0), (x0, z0 + .10), (x0 - .06, z1 - .12), (x0 - .20, z1), (x1 + .02, z1)], [.05, .06, .08, .10, .12, .06], v.pick(5, 3, 1))
        b.behind(0, -L, v.z0 + .12, v.z1 + .02, [o])
        bay(b, v, [o])
        b.sheet("ENGINE GRILLE", "dark", o, -.055, gap=0, lip=False)
        if v.near:
            b.ring("ENGINE GRILLE", "body", o, [(-.052, -.010), (.002, -.010), (.003, -.004), (-.002, .002), (-.052, .002)], n=0)
            n = v.pick(15, 9, 0)
            c = cross(o).offset(-.008, m3.JoinType.Miter, 2.0)
            for k in range(n):                                         # blades that lean down and out
                z = z0 + .03 + (z1 - z0 - .06) * k / (n - 1)
                hit = (c ^ cross(box(5, -5, z - .003, z + .003, 0, 1))).bounds()
                if hit[2] - hit[0] > .05:
                    b.strip("ENGINE GRILLE", "body", [(hit[2], z), (hit[0], z)], [(-.044, .026), (-.041, .029), (-.006, -.012), (-.009, -.016)])
    else:
        b.behind(0, -L, v.z0 + .12, v.z1 + .02)
        bay(b, v)
    if not v.vent and not flap:
        markers(b, v)
    inner(b, v)
    return b.done()


def post(v):
    b = Tile(v)
    b.behind(0, -v.length, v.z0 + .12, v.z1 + .02)
    bay(b, v)
    inner(b, v)
    return b.done()


def last_pane(b, v, clear) -> tuple:
    """The last window of a side: its black ends in a slant that comes forward again at the top, the body's own corner behind it. -> (black, clear)"""
    L, n = v.length, v.pick(7, 3, 1)
    z = v.z0 + .30
    way = [(-L + .27, v.z0), (-L + .015, z), (-L + .10, v.z1)]
    black = rounded([(0, v.z0), (0, v.z1), way[2], way[1], way[0]][::-1], [.05, .10, .09, 0, 0], n)
    b.sheet("SIDE PANEL", "body", box(0, -L, v.z0, v.z1, 0, 1), holes=[black], low=False)
    z0, z1 = clear[:, 1].min(), clear[:, 1].max()
    pane = rounded([(-.030, z0), (-.030, z1), (way[2][0] + .055, z1), (way[1][0] + .055, z), (way[0][0] + .035, z0)][::-1], [.05, .10, .09, .03, .03], n)
    return black, pane


def tail(v):
    """Behind the last pane: the body's own corner, the glass ends in a slant."""
    b, L = Tile(v), v.length
    w = min(.24, L - .06)
    o = [(0, v.z0), (0, v.z1), *([(-w, v.z1), (-w, v.z0 + .52)] if v.near else [(-w, v.z1), (-w, v.z0 + .5)])]
    b.sheet("SIDE POST", "gloss", rounded([o[0], o[3], o[2], o[1]], [0, .12, .08, 0], v.pick(6, 3, 1)), gap=.004)
    b.behind(0, -L, v.z0, v.z1)
    b.sheet("SIDE POST PANEL", "body", box(0, -L, v.z0, v.z1, 0, 1), 0, [rounded([o[0], o[3], o[2], o[1]], [0, .12, .08, 0], v.pick(6, 3, 1))])
    b.inner("LINING", "interior", 0, -L, v.z0, v.z1)
    return b.done()


def arch(b, v, hole, top):
    """The sheet over a wheel, a small flap above it, the band."""
    L = v.length
    b.behind(0, -L, v.z0 + .12, v.z1, [hole])
    bay(b, v, lower=False)
    z = min(top + .035, LINE - .08)
    b.sheet("WHEEL ARCH PANEL", "body", box(0, -L, v.z0, z, 0, 1), 0, [hole], .006, .006, .034)
    b.sheet("SERVICE PANEL", "body", box(0, -L, z, LINE, 0, 1), bow=.0008)
    if v.close:
        b.sheet("FLAP LOCK", "black", circle(-L / 2, (z + LINE) / 2, .014, 16), .003, gap=0, r=.002, depth=.004)


# --------------------------------------------------------------------------------------------- beside the driver
SILL, HEAD = 1.39, 2.31                 # the driver's window: the driver sits under the passengers' belt line


def glass(v) -> tuple:
    """The driver's window: (x0, x1, z0, z1)."""
    return -.075, -v.length + .045, SILL, HEAD


def driver(b, v, lid):
    """All black from under the driver's window up to the roof's edge; the window's front half slides."""
    L, low = v.length, v.sweep
    x0, x1, z0, z1 = glass(v)
    m = (x0 + x1) / 2
    clear = rounded([(x1, z0 + .060), (m, z0 - .020), (x0, z0 - .020), (x0, z1), (x1, z1)], [.03, .20, .03, .03, .03], v.pick(4, 2, 1))
    dip = [(0, low), (-.16 * L, low - .19), (-.62 * L, low - .19), (-.84 * L, low), (-L, low)]                                          # the black runs down to a foot under the window
    if b.near:
        dip = [tuple(q) for q in through(dip, .035 if v.close else .12)]
    f = [box(*lid, .03)] if lid else []
    b.behind(0, -L, v.z0 + .12, v.z1 + .02, [clear])
    b.sheet("SIDE PANEL", "body", [*dip, (-L, v.z0), (0, v.z0)], holes=f, low=True, bow=.0014)
    if lid:                                                            # the lid before the caps where it is filled
        cover(b, "filler_lid", "FILLER LID", "body", f[0], Hinge((lid[0] + .004, v.half - .006, (lid[2] + lid[3]) / 2), "z", -112.0))
        if v.close:
            b.sheet("FLAP LOCK", "black", circle(lid[1] + .055, (lid[2] + lid[3]) / 2, .013, 14), .002, gap=0, r=.001, depth=.003, node="filler_lid")
    b.sheet("DRIVER WINDOW GLASS", "tint", clear, holes=[box(x0 + .01, m + .004, z0 - .05, z1 + .01, 0, 1)], gap=0, lip=False, bow=.003)
    b.sheet("DRIVER WINDOW GLASS EDGE", "frit", [*dip, (-L, v.z1), (0, v.z1)], 0, [clear], .008, .0015, .006, bow=.003)
    b.sheet("DRIVER WINDOW GLASS", "tint", box(x0 - .004, m - .012, z0 - .014, z1 - .006, .025), -.016, gap=0, lip=False, node="drivers_window")
    b.doors["drivers_window"] = Hinge((x0, v.half - .016, (z0 + z1) / 2), "slide", (-(x0 - m) + .03, 0.0, 0.0))
    if b.near:
        b.ring("WINDOW FRAME", "black", clear, [(-.022, -.007), (.001, -.006), (.0015, .006), (-.022, .007)], n=0)
        b.strip("WINDOW FRAME", "black", [(m, z0 - .015), (m, z1 - .005)], [(-.012, -.010), (.002, -.008), (.002, .008), (-.012, .010)])
        b.strip("WINDOW GRIP", "black", [(x0 - .022, z0 + .07), (x0 - .022, z1 - .07)], [(-.030, -.006), (-.018, -.008), (-.018, .008), (-.030, .006)], node="drivers_window")
        for x in (0, -L):
            b.add(rbox("PILLAR", "interior", (.05, .05, v.z1 - low), (x + (-.025 if x == 0 else .025), v.half - .054, (low + v.z1) / 2), 0, 0))
        b.inner("LINING", "interior", 0, -L, z1, v.z1, .080)
    b.inner("LINING", "interior", 0, -L, v.floor_z, z0)


# --------------------------------------------------------------------------------------------- the luggage behind the flaps
def luggage_room(v) -> list:
    return [(-v.length + .035, -.035, .02, v.half - .155, v.z0 + .075, min(hold_top(v) - .02, v.floor_z - .06))]


LUGGAGE = Opens("luggage", {"flap_arm": "Luggage flap arms", "flap": "Luggage flap"}, "luggage_room", luggage_room)
