"""Portable toilets (task 0893c): cabins of 1.12 x 1.12 x 2.29 m on a flat bed, a tank for waste and water behind the cab."""
import numpy as np

from ..trailer_parts import revolve
from ..trailer_walls import suitcase, tank
from ..truck_frame import Body, Field, Number, Option
from ._open import EMPTY, GUARDED, HALF, RINGS, Bed, bed, flat_floor, headboard

TOP, BOX, TALL = .24, 1.12, 2.29
SKINS = {"blue": "toilet_blue", "green": "gas_green", "grey": "gas_grey", "body": "body"}


def rooms(v):
    """Where the cabins begin, how many rows there is room for."""
    d0 = .15 + (1.45 if v.tank == "yes" else 0)
    return d0, int((v.length - .10 - d0 + .03) / (BOX + .03))


def cabins(v):
    most = 2 * rooms(v)[1]
    return int(min(most, v.toilets)) if v.toilets is not None else most


def make(v):
    s, L, w = Bed(v), v.length, 2 * HALF
    bed(s, 0.0, L, w, TOP, "chassis", "galv", tall=.15, rings=True if v.rings_side is None else v.rings_side)
    headboard(s, w, TOP, 1.05, mat="alu")
    if v.tank == "yes":
        o = suitcase(2.36, TOP + .10, TOP + 1.42, 44 if s.close else 22 if s.near else 10, 3.6)
        tank(s, [(.32, o), (1.30, o)], .10, "alu_paint", "WASTE TANK")
        for d in (.45, 1.18):
            s.end_plate("TANK SADDLE", "chassis", [(-1.10, TOP), (1.10, TOP), (1.0, TOP + .30), (.6, TOP + .125), (-.6, TOP + .125), (-1.0, TOP + .30)], (d - .04, d + .04))
        s.add(revolve("TANK LID", "black", [(0, .06), (.19, .06), (.21, .03), (.21, -.05)], 20 if s.close else 10, "z").moved(t=(s.x(.80), .45, TOP + 1.42)))
        s.box("PUMP BOX", "steel", (1.45, 1.55), (.62, 1.20), (TOP + .02, TOP + .55), .012)
        if s.near:                                                                    # the hose on its hook
            for k in range(3):
                a = np.linspace(0, 2 * np.pi, 17 if s.close else 9)
                s.tube("SUCTION HOSE", "black", [(.80 + (.26 + .012 * k) * np.cos(q), 1.180 + .035 * k, TOP + .75 + (.26 + .012 * k) * np.sin(q)) for q in a], .022, 7 if s.close else 4)
    if v.cargo != "empty":
        d0, n = rooms(v)
        for k in range(cabins(v)):
            d, q = d0 + (BOX + .03) * (k // 2), 1 if k % 2 == 0 else -1
            cabin(s, d, q, SKINS[v.toilet_look])
        if s.near and n:
            for z in (TOP + .75, TOP + 1.75):                                          # two straps hold them
                m = cabins(v) // 2
                e = d0 + (BOX + .03) * m - .03
                if m:                                                                  # once round them all
                    s.box("LOAD STRAP", "strap", (d0 - .003, e + .003), (1.166, 1.169), (z - .025, z + .025), 0, both=True)
                    for d in (d0 - .003, e):
                        s.box("LOAD STRAP", "strap", (d, d + .003), (-1.166, 1.166), (z - .025, z + .025), 0)
    boxes = [(0, L, HALF, .10, TOP), (0, .08, HALF, TOP, TOP + 1.0)] + ([(rooms(v)[0], rooms(v)[0] + (BOX + .03) * ((cabins(v) + 1) // 2), 1.18, TOP, TOP + TALL)] if v.cargo != "empty" and cabins(v) else [])
    return s.finish(boxes)


def cabin(s, d, q, mat):
    """One cabin, its door to the outside."""
    y = lambda a, b: tuple(sorted((q * a, q * b)))                                         # noqa: E731
    a, b, i, o, z = d, d + BOX, .045, 1.165, TOP
    s.box("TOILET FOOT", "black", (a + .02, b - .02), y(i + .02, o - .02), (z + .001, z + .12), .012)
    s.box("TOILET WALL", mat, (a + .03, b - .03), y(i + .03, o - .035), (z + .121, z + 2.02), .025, 2 if s.close else 1)
    for d_ in (a + .055, b - .055):                                                    # corner posts
        for y_ in (i + .055, o - .055):
            s.box("TOILET POST", mat, (d_ - .040, d_ + .040), y(y_ - .040, y_ + .040), (z + .12, z + 2.03), .018)
    s.box("TOILET ROOF RIM", mat, (a, b), y(i, o), (z + 2.03, z + 2.11), .020)
    s.box("TOILET ROOF", "toilet_door", (a + .05, b - .05), y(i + .05, o - .05), (z + 2.111, z + TALL - .06), .07, 3 if s.close else 1)
    s.box("TOILET DOOR", "toilet_door", (a + .15, b - .15), y(o - .034, o - .015), (z + .17, z + 1.98), .012)
    if s.near:
        s.box("TOILET LOCK", "steel", (a + .19, a + .26), y(o - .014, o + .008), (z + 1.02, z + 1.14), .006)
        for k in range(6 if s.close else 2):                                            # slots for air above and in the sides
            zz = z + 1.72 + .034 * k
            s.box("TOILET SLOT", "dark", (a + .24, b - .24), y(o - .0145, o - .0135), (zz, zz + .014), 0)
        for zz in (.55, 1.05, 1.55):                                                     # ribs of the walls
            s.box("TOILET RIB", mat, (a + .018, a + .030), y(i + .12, o - .12), (z + zz - .16, z + zz + .16), .006)
            s.box("TOILET RIB", mat, (b - .030, b - .018), y(i + .12, o - .12), (z + zz - .16, z + zz + .16), .006)
        s.tube("TOILET VENT", "black", [(a + .16, q * (i + .15), z + 2.0), (a + .16, q * (i + .15), z + TALL - .01)], .045, 12 if s.close else 6)


def check(v, lay):
    most = 2 * rooms(v)[1]
    if v.cargo != "empty" and v.toilets and v.toilets > most:
        yield f"There is room for {most} toilets on {v.length:.2f} m, not {int(v.toilets)}", ("body_toilets", "body_length", "body_tank")


MODULE = Body("toilets", "Portable toilets", make, weight=.3, length=(3.4, 8.2, .05, 5.2), asks=("bed",), usual=GUARDED, gives=("floor", "open"), check=check,
              fields=(Field("cargo", "On it", (EMPTY, Option("toilets", "Toilets", 3))), Number("toilets", "Number of toilets", 1, 14, 1, ""),
                      Field("toilet_look", "Colour of the toilets", (Option("blue", "Blue", 3), Option("green", "Green", 1), Option("grey", "Grey", 1), Option("body", "As the truck", 1))),
                      Field("tank", "Tank behind the cab", (Option("yes", "Yes", 3), Option("none", "None", 1))), RINGS),
              says=lambda v: {"toilets": cabins(v)}, floor=flat_floor(TOP), high=lambda v: TOP + (TALL + .02 if v.cargo != "empty" else 1.50), mass=lambda v: .6 + .20 * v.bed + (.4 if v.tank == "yes" else 0),
              grows=lambda v: round(.25 + (1.45 if v.tank == "yes" else 0) + (BOX + .03) * -(-(v.toilets or 0) // 2), 2) if v.toilets and v.cargo != "empty" else 0.0)
