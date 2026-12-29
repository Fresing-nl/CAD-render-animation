"""Grain and wood chips (task 0893c): a tight tipper with high sides of aluminium planks, a chute in its tailgate, a cover that rolls over it."""
import numpy as np

from ..kit import FRONT, Door, plate
from ..trailer_walls import tarp_roof
from ..truck_frame import Body, Field, Number, Option
from . import _loads as G
from ._open import BARE, FILL, HALF, MORE, OVER_THE_REAR, SUB, Bed, arms, cargo, full, hinge, holds, ladder, loose, ram, rear_lid, subframe, tipped
from .tipper import GATES, tailgate

D0, TH, FLOOR = .34, SUB + .16, SUB + .26


def high_of(v):
    return v.height or 1.80


def tilt(v):
    return v.tilt or 48.0


def make(v):
    s, L, h, up = Bed(v), v.length, high_of(v), v.pose == "up"
    y, z1, pin = HALF - .030, FLOOR + h, (L - .32, TH)
    subframe(s, .04, L - .06)
    hinge(s, L - .32, TH, .56)
    arms(s, L)
    s.box("RAM CRADLE", "chassis", (.03, .31), (-.355, .355), (-.06, SUB + .02), .010)
    for d in np.arange(.8, L - .7, .9) if s.near else ():
        s.box("REST BLOCK", "black", (d - .06, d + .06), (.345, .445), (SUB, FLOOR - .13), .008, both=True)
    B = lambda *a, **k: s.box(*a, node="tip", **k)                                         # noqa: E731
    B("BRIDGE BEAM", "chassis", (D0 + .02, L - .10), (.345, .445), (FLOOR - .129, FLOOR - .061), .006, both=True)
    for d in np.arange(D0 + .10, L - .05, .38 if s.near else 1.4):
        B("BRIDGE BEARER", "chassis", (d - .03, d + .03), (-y + .05, y - .05), (FLOOR - .060, FLOOR - .013), .003)
    B("TIPPER FLOOR", "alu", (D0, L - .01), (-y + .045, y - .045), (FLOOR - .012, FLOOR), 0)
    B("BRIDGE SILL", "alu", (D0, L - .01), (y - .044, y), (FLOOR - .14, FLOOR + .05), .010, both=True)
    skin = "alu" if v.look == "alu" else "body"
    m = max(4, round(h / .245)) if s.near else 1
    for k in range(m):                                                                      # planks, a fine groove between them
        a, b = FLOOR + .052 + (h - .13) * k / m, FLOOR + .052 + (h - .13) * (k + 1) / m
        B("GRAIN SIDE", skin, (D0 + .045, L - .07), (y - .040, y - .006), (a + .0025, b - .0025), .006, both=True)
        B("GRAIN FRONT", skin, (D0 + .006, D0 + .040), (-y + .075, y - .075), (a + .0025, b - .0025), .006)
    for d, w in ((D0 + .035, .035), (L - .045, .035), *(((D0 + L) / 2, .030),) * (L > 5.6)):
        B("GRAIN POST", "alu", (d - w, d + w), (y - .074, y + .002), (FLOOR + .051, z1 - .02), .012, both=True)
    B("GRAIN RIM", "alu", (D0, L - .01), (y - .062, y + .004), (z1 - .078, z1), .014, 2 if s.close else 1, both=True)
    B("GRAIN RIM", "alu", (D0, D0 + .055), (-y + .063, y - .063), (z1 - .078, z1), .012)
    tailgate(s, v, L, 2 * y - .04, FLOOR, z1 - .04, None, tilt(v) if up else 0.0)
    if v.window == "yes" and s.near:                                                        # a slit of glass in the front wall: how full it is
        s.box("GRAIN WINDOW", "glass", (D0 + .001, D0 + .005), (-.75, -.55), (z1 - .85, z1 - .25), .004, node="tip")
    ends = z1 + .03
    if v.cover == "tarp":
        if up:
            s.tube("COVER ROLL", "tarp", [(D0 + .05, y - .045, z1 + .06), (L - .05, y - .045, z1 + .06)], .060, 14 if s.close else 7, node="tip")
        else:                                                                               # a rolled cloth, held by straps on the left
            tarp_roof(s, -D0, L - .01, ends, 2 * y + .01, .15, node="tip")
            for q in (1, -1):
                s.box("COVER HEM", "tarp", (D0, L - .01), (q * y - .004 + (.008 if q > 0 else -.008), q * y + .004 + (.008 if q > 0 else -.008)), (z1 - .14, ends), 0, node="tip")
            for d in np.arange(D0 + .4, L - .2, .8) if s.near else ():
                s.box("COVER STRAP", "black", (d - .02, d + .02), (y + .013, y + .017), (z1 - .55, z1 - .10), 0, node="tip")
            s.tube("COVER CRANK", "steel", [(D0 - .03, y + .005, z1 - .02), (D0 - .06, y + .005, FLOOR + .35), (D0 - .16, y + .005, FLOOR + .33)], .012, 6, node="tip")
    if v.ladder == "yes" and s.near and not up:
        ladder(s, D0, -.95, FLOOR + .2, z1, -.34, "tip")
    if v.cargo != "empty":
        f = full(v)
        a = D0 + (L - D0) * .42 if up else D0 + .05
        z = FLOOR + h * (.36 if up else .80) * f
        G.heap(s, a, L - .02, y - .046, z, min(z + h * .20, z1 + (.02 if v.cover == "tarp" else .15)), v.cargo, "tip", lumps=.015 if v.cargo == "grain" else .03, foot=(FLOOR, 1.6) if up and v.tailgate != "chute" else None)
    head = (.17, z1 - .55)
    s.m.doors["tip"] = Door((s.x(pin[0]), 0.0, pin[1]), "y", tilt(v))
    s.pin("RAM HEAD PIN", head[0], (-.30, .30), head[1], .032, node="tip")
    s.box("RAM BRACKET", "body", (head[0] - .05, D0 + .005), (.22, .25), (head[1] - .07, head[1] + .07), .006, both=True, node="tip")
    ram(s, (.17, .05), tipped(head, pin, tilt(v)), .090, 4, .30) if up else ram(s, (.17, .05), head, .090, 1, .86)
    far = [plate("w", "body", [(-y, z1), (-y, FLOOR), (y, FLOOR), (y, z1)], FRONT, s.x(L), s.x(D0), node="tip")]
    return s.finish([(0, L, .45, 0, SUB)], {"tip": 1.0} if up else None, far)


def high(v):
    z1 = FLOOR + high_of(v)
    if v.pose == "up":
        return max(tipped((D0 - .06, z1 + .14), (v.length - .32, TH), tilt(v))[1], z1 + .20)
    return z1 + .22


def reach(v):
    out = {"chute": .44, "top": .12, "bottom": .12, "doors": .14}[v.tailgate]
    if v.pose == "rest":
        return out
    lean = tipped((v.length + .06, FLOOR + high_of(v)), (v.length - .32, TH), tilt(v))[0] - v.length
    return max(0.0, lean) + {"chute": .60, "top": .65, "bottom": high_of(v) + .4, "doors": 1.3}[v.tailgate]


def inside(v):
    z1, half = FLOOR + high_of(v), HALF - .076
    chute = v.tailgate == "chute"
    return holds(-v.length, -D0 - .04, half, FLOOR, z1, v, (rear_lid(-v.length, .27 if chute else half, FLOOR, FLOOR + .46 if chute else z1, "Tailgate", {"bottom": "top", "doors": "side"}.get(v.tailgate, "bottom")),))


MODULE = Body("grain_tipper", "Grain and wood chips", make, weight=.8, length=(3.8, 6.8, .05, 5.6), asks=("bed", "frame_z"), usual=BARE, needs=OVER_THE_REAR, gives=("open", "tips"),
              fields=(Field("look", "Look", (Option("alu", "Aluminium", 3), Option("paint", "Painted", 2))), Number("height", "Side height", 1.20, 2.20, .10),
                      Field("tailgate", "Tailgate", (GATES["chute"], GATES["doors"], GATES["top"], GATES["bottom"])), Field("cover", "Cover", (Option("tarp", "Cloth that rolls", 3), Option("none", "None", 1))),
                      Field("pose", "Position", (Option("rest", "Down", 1), Option("up", "Tipped up", 0))), Number("tilt", "Tipped by", 5, 50, 5, "°", group=MORE), cargo(*loose("grain", "wood_chips")), FILL,
                      Field("ladder", "Ladder at the front", (Option("yes", "Yes", 1), Option("none", "None", 0)), group=MORE), Field("window", "Window in the front wall", (Option("yes", "Yes", 1), Option("none", "None", 0)), group=MORE)),
              holds=inside, says=lambda v: {"height": 1.80, "tilt": 48, "fill": 100}, high=high, reach=reach, mass=lambda v: .8 + .30 * v.bed, least=lambda v: 4.5, standing=lambda v: v.pose == "up", width=lambda v: 3.25 if v.pose == "up" and v.tailgate == "doors" else 2.55)
