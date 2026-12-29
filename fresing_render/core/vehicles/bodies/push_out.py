"""A body that pushes its load out (task 0893c): it never tips, so it works under roofs and wires; a wall slides to the rear on a long ram."""
import numpy as np

from ..kit import FRONT, Door, plate
from ..truck_frame import Body, Field, Number, Option
from . import _loads as G
from ._open import BARE, COVERS, FILL, HALF, OVER_THE_REAR, SUB, Bed, cargo, draped, full, holds, loose, mark, ram, rear_lid, subframe

FLOOR, D0 = SUB + .16, .10
WALL = .62                                  # how deep the sliding wall is


def high_of(v):
    return v.height or 1.80


def out(v):
    """How far the wall has gone, 0 … 1."""
    return 0.0 if v.pose == "rest" else 1.0 if v.pushed is None else v.pushed / 100


def way(v):
    return v.length - D0 - WALL - .12


def make(v):
    s, L, h, part = Bed(v), v.length, high_of(v), out(v)
    y, z1 = HALF - .112, FLOOR + h
    subframe(s, .04, L - .06)
    for d in np.arange(.20, L - .08, .42 if s.near else 1.5):
        s.box("CROSS BEARER", "chassis", (d - .035, d + .035), (-y + .06, y - .06), (SUB + .001, FLOOR - .013), .004)
    s.box("PUSH FLOOR", "steel", (.04, L - .02), (-y + .055, y - .055), (FLOOR - .012, FLOOR), 0)
    s.box("PUSH SILL", "body", (.02, L), (y - .060, y), (FLOOR - .15, FLOOR + .03), .012, both=True)
    s.box("PUSH SIDE", "body", (.02, L - .04), (y - .054, y - .046), (FLOOR + .03, z1 - .04), 0, both=True)
    for d in np.linspace(.07, L - .06, max(4, round(L / (.58 if s.near else 1.5))) + 1):
        s.box("PUSH POST", "body", (d - .038, d + .038), (y - .045, y - .002), (FLOOR + .031, z1 - .08), .012, both=True)
    for z in (FLOOR + h * .5,) if s.near else ():
        s.box("PUSH BELT", "body", (.03, L - .03), (y - .045, y - .020), (z - .035, z + .035), .006, both=True)
    s.box("PUSH RIM", "body", (.0, L), (y - .085, y + .004), (z1 - .09, z1), .018, 2 if s.close else 1, both=True)
    s.box("PUSH GUIDE", "steel", (.12, L - .10), (y - .100, y - .055), (FLOOR + .20, FLOOR + .24), .004, both=True)       # rails the wall slides along
    s.box("PUSH FRONT", "body", (.02, .08), (-y + .086, y - .086), (z1 - .09, z1), .010)
    s.box("PUSH FRONT", "body", (.02, .07), (-y + .06, y - .06), (FLOOR + .001, FLOOR + .30), .010)
    mark(s, L, y + .002, FLOOR - .07)
    # the wall that slides: a leaning plate on a frame
    W = lambda *a, **k: s.box(*a, node="push", **k)                                          # noqa: E731
    d1, b = D0 + WALL, y - .062
    tall = z1 - .10
    s.side_plate("PUSH WALL", "body", [(d1, FLOOR + .006), (d1 - .20, FLOOR + h * .42), (d1 - .20, tall), (d1 - .212, tall), (d1 - .212, FLOOR + h * .42), (d1 - .012, FLOOR + .006)], (-b, b), both=False, node="push")
    for q in (b - .04, .55, .10):
        s.side_plate("PUSH WALL RIB", "body", [(d1 - .013, FLOOR + .006), (d1 - .213, FLOOR + h * .42), (d1 - .213, tall), (d1 - .27, tall), (D0 + .06, FLOOR + h * .30), (D0 + .02, FLOOR + .006)], (q - .006, q + .006), node="push")
    for z in (FLOOR + .10, FLOOR + h * .42, tall - .05):
        W("PUSH WALL BEAM", "body", (D0 + (.06 if z < FLOOR + .2 else .26), D0 + (.14 if z < FLOOR + .2 else .34)), (-b + .05, b - .05), (z - .04, z + .04), .008)
    W("PUSH SHOE", "black", (D0 + .05, d1 - .05), (y - .108, y - .101), (FLOOR + .15, FLOOR + .29), 0, both=True)
    s.m.doors["push"] = Door((0, 0, 0), "slide", (-way(v), 0.0, 0.0))
    foot, head = (.10, FLOOR + .16), (D0 + .30 + way(v) * part, FLOOR + .16)
    ram(s, foot, (max(head[0], foot[0] + .28), head[1]), .085, 4 if part > .1 else 1, max(.18, .85 - .62 * part) if part else .85)
    # the tailgate: hinged above, two rams swing it up
    zone, s.zone = s.zone, 2
    s.box("PUSH GATE", "body", (L + .001, L + .010), (-y + .02, y - .02), (FLOOR - .03, z1 - .10), 0, node="push_gate")
    for z in np.linspace(FLOOR + .02, z1 - .16, max(3, round(h / .45) + 1)):
        s.box("PUSH GATE BEAM", "body", (L + .011, L + .062), (-y + .11, y - .11), (z - .04, z + .04), .010, node="push_gate")
    s.box("PUSH GATE POST", "body", (L + .001, L + .070), (y - .109, y - .012), (FLOOR - .05, z1 + .02), .012, both=True, node="push_gate")
    s.box("PUSH GATE ARM", "body", (L - .16, L + .070), (y - .080, y - .020), (z1 + .021, z1 + .09), .010, both=True, node="push_gate")
    s.pin("PUSH GATE PIN", L - .12, (y - .10, y), z1 + .055, .028, both=True)
    s.box("PUSH GATE BRACKET", "body", (L - .16, L - .08), (y - .105, y - .082), (z1 - .02, z1 + .10), .005, both=True)
    s.zone = zone
    s.m.doors["push_gate"] = Door((s.x(L - .12), 0.0, z1 + .055), "y", -100.0)
    k = 1.0 if v.pose == "out" else 0.0
    foot, a = (L - .55, FLOOR + h * .52), np.radians(-100.0 * k)
    e = (.19, -.62)                                                                         # its eye on the gate, seen from the hinge
    eye = (L - .12 + e[0] * np.cos(a) + e[1] * np.sin(a), z1 + .055 - e[0] * np.sin(a) + e[1] * np.cos(a))
    ram(s, foot, (float(eye[0]), float(eye[1])), .032, 1, .60 if not k else .48, y=y + .028, both=True)
    if v.cargo != "empty" and part < .97:
        f = full(v)
        x0, x1 = d1 + way(v) * part + .01, L - .015
        z = FLOOR + h * .74 * f
        if x1 - x0 > .30:
            G.heap(s, x0, x1, y - .066, z, z + h * .24 * min(1, .3 + f), v.cargo, peaks=2 if x1 - x0 > 4.6 else 1, foot=(FLOOR, .9) if v.pose == "out" else None)
    if v.pose == "rest":
        draped(s, .05, L - .02, y - .01, z1 + .012, z1 + (.17 if v.cargo != "empty" and full(v) > .85 else .02), v.net)
    far = [plate("w", "body", [(-y, z1), (-y, FLOOR), (y, FLOOR), (y, z1)], FRONT, s.x(L), s.x(.02))]
    return s.finish([(0, L, .45, 0, SUB)], {"push": part, "push_gate": k}, far)


def inside(v):
    z1, half = FLOOR + high_of(v), HALF - .172
    return holds(-v.length, -D0 - WALL - way(v) * out(v), half, FLOOR, z1, v, (rear_lid(-v.length, half, FLOOR, z1 - .10, "Tailgate", "bottom", 100),), "body")


def high(v):
    z1 = FLOOR + high_of(v)
    return z1 + (.72 if v.pose == "out" else .22)


MODULE = Body("push_out", "Pushes its load out", make, weight=.4, length=(4.2, 7.4, .05, 6.0), asks=("bed",), usual=BARE, needs=OVER_THE_REAR, gives=("open",),
              fields=(Number("height", "Side height", 1.20, 2.40, .10), Field("pose", "Position", (Option("rest", "Closed", 1), Option("out", "Pushing out", 0))), Number("pushed", "How far the wall has gone", 0, 100, 10, "%"),
                      cargo(*loose("wood_chips", "gravel", "asphalt")), FILL, COVERS), holds=inside,
              says=lambda v: {"height": 1.80, "pushed": 100, "fill": 100}, high=high, reach=lambda v: .10 if v.pose == "rest" else high_of(v) + .10, mass=lambda v: 1.4 + .42 * v.bed, least=lambda v: 5.0, standing=lambda v: v.pose == "out",
              width=lambda v: 2.55)
