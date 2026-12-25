"""Timber body (task 0883h): bunks with stakes on the bare frame, a barred wall behind the cab; the number of bunks follows the length."""
import numpy as np

from ..truck_frame import Body, Field, Floor, Number, Option
from . import _loads as G
from ._open import GUARDED, HALF, SUB, Bed, mark, subframe

BUNK = SUB + .16                            # the bunks' upper side


def bunks(L, logs):
    """Where the bunks stand: two or three under every stack of logs ``logs`` m long. -> ([d], [(from, to) of a stack])."""
    free = L - .45
    n = max(1, int(free / (logs + .15)))
    each = min(logs, free / n - .12)
    out, stacks = [], []
    for k in range(n):
        a = .40 + (free / n) * k
        stacks.append((a, a + each))
        m = 2 if each < 4.2 else 3
        out += [float(q) for q in np.linspace(a + each * .18, a + each * .82, m)]
    return out, stacks


def wall(s, high):
    """The guard behind the cab: posts, bars, a strong frame."""
    y, top = HALF - .06, BUNK + high
    s.box("TIMBER WALL POST", "body", (.02, .11), (y - .09, y), (SUB, top), .014, 2 if s.close else 1, both=True)
    s.box("TIMBER WALL BEAM", "body", (.02, .11), (-y + .091, y - .091), (top - .10, top), .014)
    s.box("TIMBER WALL BEAM", "body", (.02, .11), (-y + .091, y - .091), (SUB + .06, SUB + .18), .014)
    s.box("TIMBER WALL BEAM", "body", (.03, .10), (-y + .091, y - .091), (BUNK + high * .48, BUNK + high * .48 + .07), .010)
    for q in np.linspace(-y + .24, y - .24, 11 if s.near else 4):
        s.box("TIMBER WALL BAR", "body", (.045, .085), (q - .015, q + .015), (SUB + .17, top - .09), .005)
    s.side_plate("TIMBER WALL STAY", "body", [(.10, BUNK + high * .42), (.10, BUNK + high * .55), (.62, SUB + .02), (.50, SUB + .02)], (.37, .42))


def make(v):
    s, L, h = Bed(v), v.length, v.stake_height or 2.0
    subframe(s, .02, L - .03)
    at, stacks = bunks(L, {"short": 3.0, "long": 5.0}[v.logs])
    wall(s, min(h + .10, 2.3))
    post = {"steel": "body", "alu": "alu"}[v.look]
    for d in at:
        s.box("BUNK", "body", (d - .09, d + .09), (-HALF + .02, HALF - .02), (SUB + .012, BUNK - .012), .014)
        s.box("BUNK RIB", "steel", (d - .025, d + .025), (-HALF + .14, HALF - .14), (BUNK - .013, BUNK + .010), .006)
        for q in (1, -1):                                                                   # the stake: thick below, thinner above, leaning out a little
            y = q * (HALF - .055)
            s.box("BUNK SOCKET", "body", (d - .085, d + .085), (y - .055, y + .055), (SUB + .0, BUNK + .16), .014, 2 if s.close else 1)
            s.box("TIMBER STAKE", post, (d - .060, d + .060), (y - .040, y + .040), (BUNK + .10, BUNK + h * .58), .012)
            s.box("TIMBER STAKE TOP", post, (d - .045, d + .045), (y - .030, y + .030), (BUNK + h * .56, BUNK + h), .010)
            if s.near:
                s.box("STAKE CAP", "black", (d - .049, d + .049), (y - .034, y + .034), (BUNK + h, BUNK + h + .014), .005)
                s.box("BUNK CLAMP", "chassis", (d - .13, d + .13), (q * .44 - .006, q * .44 + .006), (-.14, SUB + .06), .003)
                s.bolts([(d - .10, .446, z) for z in (-.10, .03)] + [(d + .10, .446, z) for z in (-.10, .03)]) if q > 0 else None
    s.box("TIMBER RAIL", "chassis", (.12, L - .02), (HALF - .13, HALF - .07), (SUB - .055, SUB + .005), .010, both=True)     # ties the bunks together, carries the lamps
    for d in np.linspace(.35, L - .3, max(2, round(L / 1.6))) if s.near else ():
        s.box("TIMBER RAIL ARM", "chassis", (d - .03, d + .03), (.43, HALF - .13), (SUB - .05, SUB - .005), .005, both=True)
    mark(s, L, HALF - .068, SUB - .025)
    s.tape(.2, L - .1, SUB - .015, HALF - .069)
    s.box("END BEAM", "chassis", (L - .06, L), (-HALF + .12, HALF - .12), (SUB - .06, SUB + .03), .008)
    boxes = [(0, .1, HALF - .06, SUB, BUNK + h)]
    if v.cargo == "logs":
        for k, (a, b) in enumerate(stacks):
            z = BUNK + G.logs(s, a, b, HALF - .12, BUNK + .010, h * .90, .18 if k % 2 == 0 else .15)
            boxes.append((a, b, HALF - .12, BUNK, BUNK + h * .85)) if len(boxes) < 3 else None
            if s.near:
                for d in np.linspace(a + (b - a) * .3, a + (b - a) * .7, 2):
                    s.tube("LOAD STRAP", "strap", [(d, HALF - .06, BUNK), (d, HALF - .10, z - .12), (d, .7, z + .02), (d, -.7, z + .02), (d, -HALF + .10, z - .12), (d, -HALF + .06, BUNK)], .014, 6, flat=.35)
    else:
        boxes.append((.2, L, .45, 0, BUNK))
    return s.finish(boxes)


MODULE = Body("timber", "Timber, with stakes", make, weight=2, length=(4.4, 9.0, .05, 6.8), asks=("bed",), usual=GUARDED, gives=("open", "timber"),
              fields=(Field("look", "Stakes", (Option("steel", "Steel, painted", 2), Option("alu", "Aluminium", 2))), Number("stake_height", "Stake height", 1.40, 2.60, .10),
                      Field("logs", "Logs", (Option("short", "3 m", 2), Option("long", "5 m", 1))), Field("cargo", "On it", (Option("logs", "Logs", 3), Option("empty", "Empty", 2)))),
              high=lambda v: BUNK + max((v.stake_height or 2.0) + .02, min((v.stake_height or 2.0) + .10, 2.3)), mass=lambda v: .7 + .22 * v.bed, least=lambda v: 5.0,
              floor=lambda v: Floor(BUNK, -.15, -v.length, 2 * HALF - .3, tuple((-round(d, 3), k * .9) for d in bunks(v.length, {"short": 3.0, "long": 5.0}[v.logs])[0] for k in (1, -1)), 2.5))
