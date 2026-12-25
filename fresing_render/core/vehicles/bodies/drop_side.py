"""Drop sides with stakes between them (task 0883h). Every side folds down on its hinges."""
import numpy as np

from ..kit import Door
from ..truck_frame import Body, Field, Number, Option
from . import _loads as G
from ._open import GUARDED, HALF, Bed, bed, cargo, flat_floor, headboard, side_panel, stake
from .flat import HIGH, laid

TOP = .28
W = 2 * HALF


def fields_of(L):
    """How many drop sides one behind the other: none longer than 2.6 m."""
    return max(1, int(np.ceil((L - .2) / 2.6)))


def make(v, W=W, more=None):
    """``W``: a van's bed is narrower; ``more(s)`` draws what else stands on it -> (its far boxes, how far its doors are open) (task 0887e)."""
    s, L, h, HALF = Bed(v), v.length, v.side_height or .60, W / 2
    mat = {"alu": "alu", "paint": "body", "wood": "wood"}[v.look]
    bed(s, 0.0, L, W, TOP, "chassis" if v.look != "paint" else "body")
    headboard(s, W, TOP, max(1.0, h + .25), mat=mat)
    n = fields_of(L)
    at = np.linspace(.09, L - .06, n + 1)
    z, y = TOP + .014, HALF - .028
    tall = h if v.stakes == "low" else 1.60
    for k, d in enumerate(at):
        if k == 0:
            continue
        for q in (1, -1):
            stake(s, float(d) - (.02 if k == n else 0), q * (HALF - .014), z, z + tall)
    gap = .046
    shares = {}
    for k in range(n):
        a, b = float(at[k]) + (gap if k else .012), float(at[k + 1]) - (gap if k < n - 1 else .066)
        for q, side in (("l", 1), ("r", -1)):
            node = f"side_{q}{k + 1}"
            side_panel(s, a, b, y, z, h, mat, node, side=side)
            s.m.doors[node] = Door((s.x(a), side * (y + .008), z - .012), "x", -174.0 * side)
            shares[node] = 1.0 if v.sides == "open" or (v.sides == "left" and side > 0) else 0.0
    zone, s.zone, t = s.zone, 2, L - .012                                     # the rear wall
    n0 = s.count
    m = max(1, round(h / .20)) if s.near else 1
    for k in range(m):
        s.box("DROP SIDE", mat, (t - .030, t - .002), (-HALF + .10, HALF - .10), (z + h * k / m + .0025, z + h * (k + 1) / m - .0025), .007)
    if s.near:
        s.box("DROP SIDE RIM", mat, (t - .034, t + .002), (-HALF + .098, HALF - .098), (z + h - .032, z + h + .004), .009)
        for q in (-.85, -.28, .28, .85):
            s.box("DROP HINGE", "galv", (t - .004, t + .012), (q - .03, q + .03), (z - .055, z + .13), .004)
            s.pin("DROP HINGE PIN", t + .010, (q - .045, q + .045), z - .012, .011)
        for q in (1, -1):
            s.box("DROP LATCH", "galv", (t - .002, t + .014), (q * (HALF - .15) - .035, q * (HALF - .15) + .035), (z + h - .165, z + h - .055), .005)
    for p in s.m.parts[n0:]:
        p.node = "side_rear"
    s.m.doors["side_rear"] = Door((s.x(t + .010), 0.0, z - .012), "y", 174.0)
    shares["side_rear"] = 1.0 if v.sides == "open" else 0.0
    s.zone = zone
    if v.cargo in ("sand", "gravel"):
        G.heap(s, .11, L - .05, HALF - .045, TOP + h * (.62 if v.sides == "closed" else .02), TOP + h * .62 + .42, v.cargo)
    else:
        laid(s, v.cargo, .12, L - .10, W, TOP + .001)
    boxes = [(0, L, HALF, .10, TOP + (h if v.sides == "closed" else 0)), (0, .08, HALF, TOP, TOP + 1.0)] + ([(.15, L - .1, HALF - .125, TOP, TOP + 1.1)] if v.cargo != "empty" else [])
    if more:
        got = more(s)
        boxes, shares = [*boxes, *got[0]], {**shares, **got[1]}
    return s.finish(boxes, shares)


def high(v):
    h = v.side_height or .60
    more = h * .62 + .47 if v.cargo in ("sand", "gravel") else HIGH[v.cargo]
    return TOP + .03 + max(1.0, h + .25, 1.63 if v.stakes == "tall" else 0, more)


MODULE = Body("drop_side", "Drop sides", make, weight=4, length=(3.0, 9.6, .05, 6.2), asks=("bed",), usual=GUARDED, reach=lambda v: .12 if v.sides == "open" else 0.0, width=lambda v: 2 * HALF if v.sides == "closed" else 2.75, gives=("floor", "open"),
              fields=(Field("look", "Look", (Option("alu", "Aluminium", 4), Option("paint", "Painted", 2), Option("wood", "Wood", 1))),
                      Number("side_height", "Side height", .40, 1.00, .20),
                      Field("stakes", "Stakes", (Option("low", "As high as the sides", 4), Option("tall", "Tall, for long loads", 1))),
                      Field("sides", "Sides", (Option("closed", "Up", 1), Option("left", "Left side down", 0), Option("open", "All down", 0))),
                      cargo(("sand", "Sand"), ("gravel", "Gravel"), ("pallets", "Pallets"), ("pipes", "Steel pipes"))),
              high=high, mass=lambda v: .45 + .21 * v.bed, standing=lambda v: v.sides != "closed", floor=flat_floor(TOP))
