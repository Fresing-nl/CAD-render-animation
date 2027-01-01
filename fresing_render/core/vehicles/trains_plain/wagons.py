"""Bodies of goods wagons as plain shapes (task 0905a). Sizes: ``tasks/0905/REF-trains.md``, family 2."""
from __future__ import annotations

import math

from ..train_frame import Bay, Body, Field, Number, Option
from ..trains._kit import Bench, sized

ASKS = ("wide", "floor", "high", "length", "front_x", "rear_x", "low")
OPEN = ("container", "flat", "vehicle", "model")


def beams(s, v, z1=None, deep=.45):
    """Two long beams, deeper between the bogies, and cross beams."""
    L, z = v.length, v.floor if z1 is None else z1
    a, b = v.low / 2, max(0.0, v.low / 2 - .8)
    mid = (v.front_x + v.rear_x) / 2
    out = [(-L / 2, z - .22), (mid - a, z - .22), (mid - b, z - deep), (mid + b, z - deep), (mid + a, z - .22), (L / 2, z - .22), (L / 2, z), (-L / 2, z)] if b > .3 else [(-L / 2, z - .22), (L / 2, z - .22), (L / 2, z), (-L / 2, z)]
    y = v.wide / 2 - .16
    s.side("LONG BEAM", "body", out, y - .06, y + .06, .004, both=True)
    n = max(2, round(L / (2.2 if s.near else 6)))
    for k in range(n + 1):
        x = -L / 2 + .06 + (L - .12) * k / n
        s.box("CROSS BEAM", "body", (x - .05, x + .05), (-y, y), (z - .2, z - .03), .005, 1)
    s.boxes.append(((L, v.wide - .2, .3), (0, 0, z - .15)))


def container(v):
    s = Bench(v)
    beams(s, v)
    if v.near:
        for x in {round(k * (v.length / 2 - .12), 3) for k in (-1, -.5, 0, .5, 1)}:
            s.box("TWIST LOCK", "steel", (x - .06, x + .06), (1.05, 1.2), (v.floor - .02, v.floor + .03), .01, 1, both=True)
    return s.ready()


def pocket(v):
    """A frame with a low trough between the bogies: a trailer's wheels stand in it, its king pin on a stand."""
    s, z, L = Bench(v), v.floor, v.length
    beams(s, v, z, .3)
    x = (v.front_x + v.rear_x) / 2
    a, b = x - v.sunk / 2, x + v.sunk / 2
    s.box("POCKET FLOOR", "body", (a, b), (-1.35, 1.35), (.21, .27), .01, 1)
    s.box("POCKET SIDE", "body", (a, b), (1.35, 1.43), (.21, z), .01, 1, both=True)
    for q in (a, b):
        s.box("POCKET END", "body", (q - .04, q + .04), (-1.35, 1.35), (.21, z - .1), .01, 1)
    s.boxes.append(((v.sunk, 2.86, z - .21), (x, 0, (z + .21) / 2)))
    return s.ready()


def flat(v):
    s, L, z = Bench(v), v.length, v.floor
    beams(s, v, z - .06)
    s.box("WOOD FLOOR", "wood", (-L / 2, L / 2), (-v.wide / 2 + .06, v.wide / 2 - .06), (z - .06, z), .005, 1)
    if v.stakes != "none":
        n = max(2, round(L / (2.1 if v.near else 5)))
        for k in range(n + 1):
            x = -L / 2 + .1 + (L - .2) * k / n
            s.box("STAKE", "steel", (x - .05, x + .05), (v.wide / 2 - .06, v.wide / 2 + .02), (z - .1, z + v.stake_high), .01, 1, both=True, far=k in (0, n))
    if v.ends == "yes":
        for k in (1, -1):
            s.box("END WALL", "body", (k * (L / 2 - .06) - .04, k * (L / 2 - .06) + .04), (-v.wide / 2 + .08, v.wide / 2 - .08), (z, z + .5), .01, 1)
    return s.ready()


def walls(s, v, z0, z1, mat="body", ribs=1.3, thick=.05, name="WAGON WALL"):
    """Four walls round the bed, with posts outside."""
    L, w = v.length, v.wide / 2 - .06
    s.box(name, mat, (-L / 2, L / 2), (w - thick, w), (z0, z1), .01, 1, both=True)
    for k in (1, -1):
        s.box(name, mat, (k * (L / 2 - thick / 2) - thick / 2, k * (L / 2 - thick / 2) + thick / 2), (-w, w), (z0, z1), .01, 1)
    if ribs and s.near:
        n = max(2, round(L / ribs))
        for k in range(n + 1):
            x = -L / 2 + .05 + (L - .1) * k / n
            s.box("WALL POST", mat, (x - .04, x + .04), (w, w + .06), (z0, z1), .005, 1, both=True)
    s.boxes.append(((L, v.wide, z1 - z0), (0, 0, (z0 + z1) / 2)))


def closed(v):
    """A covered wagon: one box, a round or a flat roof, sliding walls or a door in each side."""
    s, L, z, h = Bench(v), v.length, v.floor, v.high
    beams(s, v, z - .03)
    r, w = (.55 if v.roof == "round" else .12), v.wide / 2
    out = [(w, z - .03)] + [(w - .6 + .6 * math.cos(a), h - r + r * math.sin(a)) for a in (math.pi / 2 * k / 5 for k in range(6))]
    s.section("WAGON SHELL", "body", [*out, *((-y, q) for y, q in reversed(out))], -L / 2, L / 2)
    s.boxes.append(((L, v.wide, h - z), (0, 0, (h + z) / 2)))
    if v.door == "walls":
        if v.near:
            for x in (-L / 2 + .1, 0, L / 2 - .1):
                s.box("SLIDING WALL EDGE", "steel", (x - .04, x + .04), (w - .01, w + .03), (z + .02, h - r - .05), .01, 1, both=True)
            for q in (z + .02, h - r - .02):
                s.box("SLIDING WALL RAIL", "steel", (-L / 2, L / 2), (w - .01, w + .04), (q - .04, q + .04), .01, 1, both=True)
    elif v.door != "none":
        s.box("WAGON DOOR", "body", (-1.3, 1.3), (w, w + .05), (z + .02, min(h - r, z + 2.2)), .01, 1, both=True)
        if v.near:
            s.box("DOOR RAIL", "steel", (-1.5, 3.9 if L > 9 else 2.8), (w, w + .08), (min(h - r, z + 2.2), min(h - r, z + 2.2) + .06), .01, 1, both=True)
    if v.near and v.door != "walls":
        n = max(4, round(L / 1.3))
        for k in range(n + 1):
            x = -L / 2 + .05 + (L - .1) * k / n
            if abs(x) > 1.35:
                s.box("WALL POST", "body", (x - .03, x + .03), (w, w + .04), (z, h - r), .005, 1, both=True)
    return s.ready()


def opened(v):
    s, z, h = Bench(v), v.floor, v.high
    beams(s, v, z - .05)
    s.box("STEEL FLOOR", "body", (-v.length / 2, v.length / 2), (-v.wide / 2 + .1, v.wide / 2 - .1), (z - .05, z), .005, 1)
    walls(s, v, z, h)
    if v.near:
        for x in (-v.length / 4, v.length / 4):
            s.box("SIDE DOOR", "body", (x - .9, x + .9), (v.wide / 2 - .06, v.wide / 2 - .03), (z + .1, z + 1.8), .02, 1, both=True)
    if v.fill > 0:
        s.heap(-v.length / 2 + .06, v.length / 2 - .06, v.wide / 2 - .12, z, z + (h - z) * v.fill)
    return s.ready()


def hopper(v):
    """Sides that run together to slots at the bottom; open, or closed with a roof."""
    s, L, z, h = Bench(v), v.length, v.floor, v.high
    beams(s, v, z)
    a, w = L / 2 - .7, v.wide / 2 - .05
    knee, low = z + .9, z - .45 if v.low > 2 else z
    side = [(-a, knee), (-max(.8, v.low / 2 - .3), low), (max(.8, v.low / 2 - .3), low), (a, knee), (a, h - .3), (-a, h - .3)]
    if v.cover == "open":
        s.side("HOPPER WALL", "body", side, w - .04, w, both=True)
        for k in (1, -1):
            s.box("HOPPER END", "body", (k * a - .03, k * a + .03), (-w, w), (knee, h - .3), .01, 1)
        s.side("HOPPER FLOOR", "body", [(-a, knee), (-max(.8, v.low / 2 - .3), low), (max(.8, v.low / 2 - .3), low), (a, knee), (a, knee + .05), (0, low + .3), (-a, knee + .05)], -w + .02, w - .02)
        s.box("TOP EDGE", "body", (-a - .05, a + .05), (w - .06, w + .05), (h - .38, h - .28), .01, 1, both=True)
        if v.fill > 0:
            s.heap(-a + .05, a - .05, w - .06, knee, knee + (h - .35 - knee) * v.fill)
    else:
        s.side("HOPPER SHELL", "body", side, -w, w)
        s.side("HOPPER ROOF", "body", [(-a, h - .32), (a, h - .32), (a - .1, h - .05), (.1 - a, h - .05)], -w + .1, w - .1)
        for k in range(4):
            x = -a + 2 * a * (k + .5) / 4
            s.drum("ROOF HATCH", "alu", [(0, h - .07), (.3, h - .07), (.3, h), (0, h)], (x, 0, 0), "z", (28, 16, 6))
    if v.near:
        n = max(4, round(2 * a / 1.2))
        for k in range(n + 1):
            x = -a + .04 + (2 * a - .08) * k / n
            s.box("WALL POST", "body", (x - .04, x + .04), (w, w + .06), (knee, h - .3), .005, 1, both=True)
    for k in (1, -1):
        s.box("END POST", "body", (k * (L / 2 - .1) - .06, k * (L / 2 - .1) + .06), (.8, .95), (z, knee + .4), .01, 1, both=True)
        s.box("END STAIR", "steel", (k * (L / 2 - .35) - .3, k * (L / 2 - .35) + .3), (-w + .1, w - .1), (z, z + .04), .01, 1)
    top = h - .28 if v.cover == "open" else h
    s.boxes.append(((2 * a, 2 * w, top - knee), (0, 0, (top + knee) / 2)))
    return s.ready()


def tipping(v):
    """Tubs that tip to the side by cylinders; v.tubs = how many."""
    s, L, z, h = Bench(v), v.length, v.floor, v.high
    beams(s, v, z - .2)
    n, w = int(v.tubs), v.wide / 2 - .04
    each = (L - .5) / n
    for k in range(n):
        x = -L / 2 + .25 + each * (k + .5)
        a = each / 2 - .1
        out = [(-w * .8, z), (w * .8, z), (w, z + .5), (w, h), (w - .05, h), (w - .05, z + .52), (w * .8 - .03, z + .05), (-w * .8 + .03, z + .05), (.05 - w, z + .52), (.05 - w, h), (-w, h), (-w, z + .5)]
        s.section("TIP TUB", "body", out, x - a, x + a)
        for q in (x - a, x + a):
            s.section("TIP TUB END", "body", [(-w * .8, z), (w * .8, z), (w, z + .5), (w, h), (-w, h), (-w, z + .5)], q - .03, q + .03)
        s.boxes.append(((2 * a, 2 * w, h - z), (x, 0, (h + z) / 2)))
        for q in (-.6, .6):
            s.drum("TIP CYLINDER", "steel", [(0, z - .55), (.09, z - .55), (.09, z), (0, z)], (x + q * a, w * .7, 0), "z", (20, 12, 6))
        if v.fill > 0:
            s.heap(x - a + .05, x + a - .05, w - .1, z + .4, z + .4 + (h - z - .4) * v.fill)
    return s.ready()


def tank(v):
    s, L, h = Bench(v), v.length, v.high
    beams(s, v, v.floor)
    r = v.tank / 2
    z, a = h - r - .25, L / 2 - .5
    s.drum("TANK SHELL", "body", [(0, -a), (r * .6, -a + .04), (r * .92, -a + .22), (r, -a + .5), (r, a - .5), (r * .92, a - .22), (r * .6, a - .04), (0, a)], (0, 0, z), n=(72, 40, 14))
    s.boxes.append(((2 * a, 1.72 * r, 1.8 * r), (0, 0, z)))
    for x in (v.front_x, v.rear_x):
        if abs(x) < a - .2:
            s.box("TANK SADDLE", "body", (x - .25, x + .25), (-1.1, 1.1), (v.floor - .05, z - r * .8), .02, 1)
    s.drum("DOME", "body", [(0, h - .35), (.32, h - .35), (.32, h - .05), (0, h - .05)], (0, 0, 0), "z", (36, 20, 8))
    s.boxes.append(((.64, .64, .35), (0, 0, h - .175)))
    if not v.near:
        for y in (-.95, .95):
            s.box("HAND RAIL", "steel", (-1.2, 1.2), (y - .018, y + .018), (h - .04, h), 0, 0)
    if v.band == "yes":
        s.drum("TANK BAND", "lens_amber", [(r + .004, -.15), (r + .008, -.15), (r + .008, .15), (r + .004, .15)], (0, 0, z), n=(72, 40, 14))
    if v.near:
        s.box("TOP WALKWAY", "steel", (-1.2, 1.2), (.4, .95), (h - .32, h - .28), .01, 1, both=True)
        for k in (1, -1):
            s.rail("HAND RAIL", "steel", [(-1.2, k * .95, h - .3), (-1.2, k * .95, h - .02), (1.2, k * .95, h - .02), (1.2, k * .95, h - .3)], .018, 6)
        for y in (.2, -.2):
            s.rail("LADDER", "steel", [(1.3, r * .75 + .2, v.floor - .1), (1.3, r + .06, z), (1.3, r * .6, h - .3)] if y > 0 else [(1.75, r * .75 + .2, v.floor - .1), (1.75, r + .06, z), (1.75, r * .6, h - .3)], .02, 6)
    return s.ready()


def silo(v):
    """Upright cones side by side under a round shell: cement and powder, emptied by air."""
    s, L, h = Bench(v), v.length, v.high
    beams(s, v, v.floor)
    r, a = v.tank / 2, L / 2 - .6
    z = h - r - .2
    s.drum("SILO SHELL", "body", [(0, -a), (r * .8, -a + .15), (r, -a + .5), (r, a - .5), (r * .8, a - .15), (0, a)], (0, 0, z), n=(72, 40, 14))
    s.boxes.append(((2 * a, 1.72 * r, 1.8 * r), (0, 0, z)))
    n = max(2, round(v.low / 2.4)) if v.low > 2 else 0
    for k in range(n):
        x = (v.front_x + v.rear_x) / 2 + v.low * ((k + .5) / n - .5)
        s.drum("SILO CONE", "body", [(0, .55), (.15, .55), (min(r * .9, v.low / n / 2), z - r * .5), (0, z - r * .5)], (x, 0, 0), "z", (40, 24, 8))
    for k in range(3):
        s.boxes.append(((.54, .54, .35), (-a + 2 * a * (k + .5) / 3, 0, h - .225)))
        s.drum("ROOF HATCH", "steel", [(0, h - .25), (.27, h - .25), (.27, h - .05), (0, h - .05)], (-a + 2 * a * (k + .5) / 3, 0, 0), "z", (28, 16, 6))
    return s.ready()


def cars(v):
    """One half of a wagon for cars: two decks on slender posts."""
    s, L, z = Bench(v), v.length, v.floor
    beams(s, v, z - .02, .3)
    top = z + v.upper
    for q in (z, top):
        s.box("CAR DECK", "steel", (-L / 2, L / 2), (.35, v.wide / 2 - .1), (q - .05, q), .01, 1, both=True)
        s.box("DECK EDGE", "body", (-L / 2, L / 2), (v.wide / 2 - .12, v.wide / 2 - .04), (q - .12, q + .08), .01, 1, both=True)
    n = 5 if v.near else 3
    for k in range(n):
        x = -L / 2 + .12 + (L - .24) * k / (n - 1)
        s.box("DECK POST", "body", (x - .06, x + .06), (v.wide / 2 - .1, v.wide / 2 - .02), (z, top + .02), .01, 1, both=True)
    s.boxes.append(((L, v.wide, .14), (0, 0, top)))
    return s.ready()


def well(v):
    """A low bed between two goose necks: ``v.sunk`` = the low bed's length, ``v.bed_low`` its height above the rail."""
    s, L, z = Bench(v), v.length, v.floor
    x, w = (v.front_x + v.rear_x) / 2, v.wide / 2
    a, b, low = x - v.sunk / 2, x + v.sunk / 2, v.bed_low
    slope = .55
    out = [(-L / 2, z - .35), (a - slope, z - .35), (a, low - .35), (b, low - .35), (b + slope, z - .35), (L / 2, z - .35), (L / 2, z), (b + slope, z), (b, low), (a, low), (a - slope, z), (-L / 2, z)]
    s.side("WELL BEAM", "body", out, w - .3, w, .006, both=True)
    s.box("WELL FLOOR", "body", (a, b), (-w + .3, w - .3), (low - .2, low - .02), .01, 1)
    for p, q in ((b + slope, L / 2), (-L / 2, a - slope)):
        if q - p > .5:
            s.box("NECK PLATE", "body", (p, q), (-w + .3, w - .3), (z - .25, z - .03), .01, 1)
    s.boxes += [((v.sunk, 2 * w, .35), (x, 0, low - .17)), ((L / 2 - b, 2 * w, .35), ((L / 2 + b) / 2, 0, z - .17)), ((L / 2 + a, 2 * w, .35), ((a - L / 2) / 2, 0, z - .17))]
    return s.ready()


def half(v):
    """One half of a wagon whose load hangs between two halves: a frame with the pivot the load's arm rests on, in its middle."""
    s, L, z = Bench(v), v.length, v.floor
    s.box("MAIN BEAM", "body", (-L / 2, L / 2), (-1.0, 1.0), (z - .4, z), .02, 1, far=True)
    s.box("PIVOT TOWER", "body", (v.front_x - 1.1, v.front_x + 1.1), (-1.2, 1.2), (z, z + .45), .05, 2, far=True)
    for x in (-L / 2 + .5, L / 2 - .5):
        s.box("END STAIR", "steel", (x - .4, x + .4), (-1.2, 1.2), (z, z + .04), .01, 1)
    return s.ready()


def hung(v):
    """The load itself: it is the bridge between the two halves; its arms reach up and over to their middles."""
    s, L = Bench(v), v.length
    s.box("HEAVY LOAD", "grey", (-L / 2, L / 2), (-v.wide / 2, v.wide / 2), (v.floor, v.high), .08, 2, far=True)
    if v.arm:
        for k in (1, -1):
            out = [(L / 2 - .3, v.high - 1.4), (L / 2 + v.arm + .8, 2.25), (L / 2 + v.arm + .8, 2.7), (L / 2 + 1.5, v.high), (L / 2 - .3, v.high)]
            s.side("LOAD ARM", "body", [(k * x, z) for x, z in (out if k > 0 else out[::-1])], .55, .95, .01, both=True)
            s.box("ARM HEAD", "body", tuple(sorted((k * (L / 2 + v.arm - .7), k * (L / 2 + v.arm + .7)))), (-1.0, 1.0), (2.2, 2.5), .04)
    if v.near:
        n = max(3, round(L / 1.1))
        for k in range(n + 1):
            x = -L / 2 + .1 + (L - .2) * k / n
            s.box("LOAD RIB", "grey", (x - .04, x + .04), (v.wide / 2, v.wide / 2 + .06), (v.floor + .1, v.high - .1), .01, 1, both=True)
    return s.ready()


def coil_hood(v):
    """Steel coils in cradles under three hoods that slide into each other."""
    s, L, z, h = Bench(v), v.length, v.floor, v.high
    beams(s, v, z)
    w, each = v.wide / 2, L / 3
    for k in range(3):
        d = .05 if k == 1 else 0
        out = [(w - .02 + d, z)] + [(w - .5 + d + .5 * math.cos(a), h - .45 - .05 + d + .45 * math.sin(a)) for a in (math.pi / 2 * q / 4 for q in range(5))]
        s.section("COIL HOOD", "body" if k != 1 else "body", [*out, *((-y, q) for y, q in reversed(out))], -L / 2 + each * k - (.1 if k == 1 else 0), -L / 2 + each * (k + 1) + (.1 if k == 1 else 0))
    s.boxes.append(((L, v.wide, h - z), (0, 0, (h + z) / 2)))
    return s.ready()


def tub(v):
    """A small tub of a field railway that tips to either side."""
    s, L, z, h, w = Bench(v), v.length, v.floor, v.high, v.wide / 2
    s.box("FRAME", "chassis", (-L / 2, L / 2), (.22, .30), (z - .14, z), .01, 1, both=True)
    a = L / 2 - .2
    out = [(-.18, z + .02), (.18, z + .02), (w, h), (w - .02, h), (.16, z + .04), (-.16, z + .04), (.02 - w, h), (-w, h)]
    s.section("TIP TUB", "body", out, -a, a)
    for k in (1, -1):
        s.section("TIP TUB END", "body", [(-.18, z + .02), (.18, z + .02), (w, h), (-w, h)], k * a - .01, k * a + .01)
    s.boxes.append(((2 * a, 1.5 * w, h - z), (0, 0, (h + z) / 2)))
    if v.fill > 0:
        s.heap(-a + .03, a - .03, w * .85, z + (h - z) * .5, z + (h - z) * (.5 + .5 * v.fill))
    return s.ready()


def tender(v):
    s, L, z, h = Bench(v), v.length, v.floor, v.high
    beams(s, v, z)
    s.box("TENDER SHELL", "body", (-L / 2 + .1, L / 2 - .1), (-v.wide / 2 + .05, v.wide / 2 - .05), (z, h - .45), .12, 2, far=True)
    if v.fill > 0:
        x0, x1, w = -L / 6, L / 2 - .3, v.wide / 2 - .35
        s.heap(x0, x1, w, h - .5, h - .5 + .5 * v.fill)
        s.boxes.append(((x1 - x0, 2 * w, .5 * v.fill), ((x0 + x1) / 2, 0, h - .5 + .25 * v.fill)))
    return s.ready()


FULL = ("wide", "floor", "high", "length", "front_x", "rear_x", "low", "fill")
OVER = dict(clear=lambda v: v.bed - .22)
ROOF = Field("roof", "Roof", (Option("flat", "Flat"), Option("round", "Round")))
TANK = Number("tank", "Tank across", 1.6, 3.4, .01)


def bed(v, z=None, end=.15, takes=OPEN):
    up = v.stakes != "none"                                           # nothing wider goes between stakes
    return (Bay(v.length / 2 - end, -v.length / 2 + end, v.bed if z is None else z, v.across - .12 if up else v.across, takes, up),)


def dense(tonnes_a_metre):
    """What a full one holds, by its inside: length x width x height x tonnes a cubic metre."""
    return lambda v: round(max(0.0, (v.length - 1.0) * (v.across - .2) * max(.3, v.top - v.bed) * tonnes_a_metre), 1)


def bays_of_pocket(v):
    x = (v.front_x + v.rear_x) / 2
    return (Bay(v.length / 2 - .15, -v.length / 2 + .15, v.bed, 2.6, ("container",)),) if v.set == "containers" else (
        Bay(v.length / 2 + .2, x - v.sunk / 2, .27, 2.7, ("semi",), True, v.length / 2 - 1.9),)


W = {"head": "wall", "tail": "wall", "gear": "goods"}
MODULES = (
    Body("containers", "Container frame", container, weight=8, length=(6.0, 28.0, .01, 19.74), over=2.77, belly=lambda v: v.bed - .8, bays=lambda v: (Bay(v.length / 2 + .075, -v.length / 2 - .075, v.bed, 2.5, ("container",)),), gives=("bays",),
         mass=lambda v: .55 * v.length, usual={**W, "body_across": 2.6, "body_bed": 1.155, "body_top": 1.155}, **OVER, **sized(ASKS, top=(.5, 1.6), bed=(.7, 1.6))),
    Body("pocket", "Pocket for trailers", pocket, weight=2, length=(12.0, 22.0, .01, 17.1), over=2.9, low=lambda v: v.sunk, bays=bays_of_pocket, gives=("bays",), mass=lambda v: .7 * v.length,
         usual={**W, "body_across": 2.86, "body_bed": 1.155, "body_top": 1.155, "body_sunk": 9.6}, **OVER,
         **sized(ASKS, top=(.5, 1.6), bed=(1.0, 1.4), fields=(Number("sunk", "Pocket's length", 6.0, 13.0, .05), Field("set", "Set for", (Option("trailer", "A trailer"), Option("containers", "Containers")))))),
    Body("flat", "Flat", flat, version=2, weight=4, length=(5.0, 27.0, .01, 22.35), over=2.7, belly=lambda v: v.bed - .8, bays=lambda v: bed(v, takes=(*OPEN, "coil")), gives=("bays",), mass=lambda v: .7 * v.length,
         usual={**W, "body_across": 2.8, "body_bed": 1.25, "body_top": 1.25, "body_stake_high": 1.3}, **OVER,
         **sized(ASKS, top=(.3, 1.8), bed=(.4, 1.6), fields=(Field("stakes", "Stakes", (Option("none", "Down"), Option("up", "Up"))), Number("stake_high", "Stakes' height", .4, 3.0, .05), Field("ends", "End walls", (Option("no", "Down"), Option("yes", "Up"))))) | {"high": lambda v: max(v.top, v.bed + (v.stake_high if v.stakes != "none" else 0), v.bed + (.5 if v.ends == "yes" else 0))}),
    Body("closed", "Closed", closed, weight=4, length=(7.0, 25.0, .01, 23.9), over=2.6, belly=lambda v: v.bed - .8, holds=dense(.35), mass=lambda v: .8 * v.length,
         usual={**W, "body_across": 2.9, "body_bed": 1.2, "body_top": 4.25}, **OVER,
         **sized(FULL[:-1], fields=(Field("door", "Doors", (Option("walls", "Sliding walls"), Option("one", "One door a side"), Option("none", "None"))), ROOF))),
    Body("open", "Open box", opened, weight=5, length=(6.0, 20.0, .01, 14.04), over=2.52, belly=lambda v: v.bed - .8, holds=dense(.8), mass=lambda v: .85 * v.length, usual={**W, "body_across": 3.0, "body_bed": 1.235, "body_top": 3.25}, **OVER,
         **sized(FULL)),
    Body("hopper", "Hopper", hopper, version=2, weight=4, length=(8.0, 21.0, .01, 12.54), over=2.52, holds=dense(.85), mass=lambda v: 1.1 * v.length, usual={**W, "body_across": 3.0, "body_bed": 1.25, "body_top": 4.0}, **OVER,
         **sized(FULL, fields=(Field("cover", "Top", (Option("open", "Open"), Option("roof", "Roof with hatches"))),))),
    Body("tipping", "Tipping tubs", tipping, weight=2, length=(9.0, 16.0, .01, 12.54), over=2.52, holds=dense(.8), mass=lambda v: 1.3 * v.length, usual={**W, "body_across": 3.05, "body_bed": 1.5, "body_top": 3.45}, clear=lambda v: v.bed - .42,
         **sized(FULL, fields=(Field("tubs", "Tubs", (Option("2", "Two"), Option("1", "One"), Option("3", "Three"))),))),
    Body("tank", "Tank", tank, version=2, weight=5, length=(8.0, 20.0, .01, 17.0), over=2.77, holds=lambda v: round((v.length - 1.6) * .785 * (v.tank - .02) ** 2 * .85, 1), mass=lambda v: .9 * v.length,
         usual={**W, "body_across": 2.7, "body_bed": 1.2, "body_top": 4.28, "body_tank": 2.75}, **sized(FULL[:-1], fields=(TANK, Field("band", "Orange band", (Option("no", "No"), Option("yes", "Yes"))))) | {"width": lambda v: max(v.across, v.tank), "clear": lambda v: min(v.bed - .22, v.top - v.tank - .25)}),
    Body("silo", "Silo for powder", silo, version=2, weight=2, length=(8.0, 20.0, .01, 16.24), over=2.52, low=lambda v: 0.0, holds=lambda v: round((v.length - 1.8) * .785 * v.tank ** 2 * 1.0, 1), mass=lambda v: .7 * v.length,
         usual={**W, "body_across": 2.9, "body_bed": 1.2, "body_top": 4.28, "body_tank": 2.8}, clear=lambda v: min(v.bed - .22, v.top - v.tank - .2), **sized(FULL[:-1], fields=(TANK,))),
    Body("cars", "Two decks for cars", cars, weight=2, length=(12.0, 20.0, .01, 15.5), over=2.6, mass=lambda v: .75 * v.length, gives=("bays",),
         bays=lambda v: (Bay(v.length / 2 - .1, -v.length / 2 + .1, v.bed, 2.9, ("vehicle", "model"), high=v.upper - .05), Bay(v.length / 2 - .1, -v.length / 2 + .1, v.bed + v.upper, 2.9, ("vehicle", "model"))),
         usual={**W, "gear": "single", "body_across": 3.0, "body_bed": 1.17, "body_top": 3.2, "body_upper": 2.0}, **OVER, **sized(ASKS, top=(1.0, 4.0), bed=(.9, 1.4), fields=(Number("upper", "Upper deck above the lower one", 1.4, 2.4, .05),))),
    Body("well", "Low bed", well, weight=.6, length=(14.0, 45.0, .01, 24.78), over=3.79, low=lambda v: v.sunk, gives=("bays",), mass=lambda v: .75 * v.length,
         bays=lambda v: (Bay((v.front_x + v.rear_x + v.sunk) / 2 - .05, (v.front_x + v.rear_x - v.sunk) / 2 + .05, v.bed_low, 3.0, ("flat", "vehicle", "model", "coil")),), clear=lambda v: v.bed - .35,
         usual={**W, "body_across": 3.0, "body_bed": 1.6, "body_top": 1.6, "body_sunk": 8.5, "body_bed_low": .7, "under": "two"},
         **sized(ASKS, top=(1.0, 2.2), bed=(1.2, 2.2), fields=(Number("sunk", "Low bed's length", 4.0, 16.0, .05), Number("bed_low", "Low bed above the rail", .4, 1.2, .01)))),
    Body("half", "Half of a wagon, the load hangs between two", half, weight=.1, length=(6.0, 30.0, .01, 15.9), over=6.0, clear=lambda v: v.bed - .45, mass=lambda v: .75 * v.length,
         usual={**W, "body_across": 2.5, "body_bed": 1.75, "body_top": 3.8, "gear": "goods_five", "under": "middle_two", "rear": "holds"}, **sized(ASKS, bed=(1.2, 2.3))),
    Body("hung", "Load that is the bridge", hung, weight=.05, length=(4.0, 20.0, .01, 9.0), over=0.0, mass=lambda v: v.weighs or 180.0,
         usual={"head": "wall", "tail": "wall", "gear": "goods", "front": "hangs", "rear": "hangs", "body_across": 3.0, "body_bed": .45, "body_top": 4.2, "body_weighs": 180.0},
         **sized((*ASKS, "arm"), bed=(.2, 1.5), fields=(Number("weighs", "Weight", 20.0, 480.0, 1.0, "t"),))),
    Body("coils", "Coils under hoods", coil_hood, weight=2, length=(9.0, 16.0, .01, 12.04), over=2.52, holds=lambda v: 6.2 * v.length, mass=lambda v: 1.05 * v.length, usual={**W, "body_across": 2.9, "body_bed": 1.17, "body_top": 3.95}, **OVER, **sized(FULL[:-1])),
    Body("tub", "Tipping tub, field railway", tub, weight=.1, length=(1.2, 4.0, .01, 1.9), over=.95, holds=lambda v: round(.45 * v.length * v.across * max(.1, v.top - v.bed) * 1.6, 1), mass=lambda v: .15 * v.length, clear=lambda v: v.bed - .05,
         usual={"body_across": 1.3, "body_bed": .55, "body_top": 1.25, "gear": "tipcart", "under": "middle", "gauge": "600", "front": "link", "rear": "link", "head": "wall", "tail": "wall"}, **sized(FULL, across=(.7, 1.9), bed=(.35, .9), top=(.6, 2.0))),
    Body("tender", "Tender: water and coal", tender, version=2, weight=.2, length=(5.0, 11.0, .01, 9.0), over=2.4, holds=lambda v: 3.8 * v.length, mass=lambda v: 1.5 * v.length, usual={**W, "body_across": 2.95, "body_bed": 1.3, "body_top": 3.3, "front": "bar"}, **OVER, **sized(FULL)),
)
