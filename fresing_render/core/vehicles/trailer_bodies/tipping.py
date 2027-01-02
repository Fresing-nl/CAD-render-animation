"""Bodies that tip to the rear (task 0884a, from the twenty of 0836d1; in detail: 0884f). x = 0 the front of the frame, z = 0 its top. What tips has the node "tip"."""
from __future__ import annotations

import math

import numpy as np

from .. import rams, trailer_walls as TW
from ..kit import FRONT, prism, solid
from ..spec import Field, Option
from ..trailer_chassis._kit import Bench, Door, cross, opened, plate, rbox
from ..trailer_frame import REAR_DOORS, Body
from . import _tools as G

TILT, BACK, LOW = 45.0, .42, -.15        # degrees; the hinge: ahead of the frame's rear edge, below its top


def ram(s, foot, head, stages, up):
    """The front cylinder: a cardanic frame at its foot, stages that come out of each other. (d, z) of both pins."""
    s.box("RAM FRAME", "chassis", (foot[0] - .22, foot[0] + .22), (-.36, .36), (foot[1] - .06, foot[1] + .10), .012)
    (d0, z0), (d1, z1) = foot, head
    L = math.hypot(d1 - d0, z1 - z0)
    one = min(.98, L - .08)
    n = 1 if not up else stages
    s.tube("RAM", "chassis", [(d0, 0, z0), (d0 + (d1 - d0) * one / L, 0, z0 + (z1 - z0) * one / L)], .105, 20)
    for k in range(n):
        a, b = (one + (L - one) * k / n) / L, (one + (L - one) * (k + 1) / n) / L
        s.tube("RAM STAGE", "chrome", [(d0 + (d1 - d0) * a, 0, z0 + (z1 - z0) * a), (d0 + (d1 - d0) * b, 0, z0 + (z1 - z0) * b)], .092 - .013 * (k if up else stages - 1), 20)
    s.tube("RAM PIN", "steel", [(d1, -.22, z1), (d1, .22, z1)], .035, 10)


def tipped(p, hinge, deg=TILT):
    """Where a point (d, z) of the body is when it is tipped."""
    a, d, z = math.radians(deg), p[0] - hinge[0], p[1] - hinge[1]
    return hinge[0] + d * math.cos(a) + z * math.sin(a), hinge[1] - d * math.sin(a) + z * math.cos(a)


def _done(s, v, head, foot, stages, far):
    hinge, up = (v.long - BACK, LOW), v.tip == "up"
    s.m.doors["tip"] = Door((s.x(hinge[0]), 0.0, hinge[1]), "y", TILT)
    s.zone = 0
    if up:
        ram(s, foot, tipped(head, hinge), stages, up)
    else:                                                               # in: a part of its own that goes along when the body tips (task 0884j)
        s.box("RAM FRAME", "chassis", (foot[0] - .22, foot[0] + .22), (-.36, .36), (foot[1] - .06, foot[1] + .10), .012)
        s.tube("RAM PIN", "steel", [(head[0], -.22, head[1]), (head[0], .22, head[1])], .035, 10, node="tip")
        rams.draw(s, foot, head, hinge, TILT)
    return s.ready((), opened(far, s.m.doors, {"tip": 1.0} if up else {}), {"tip": 1.0} if up else None)


ROUND = .42                              # the round body's front behind the frame's


def half_round(v):
    """Short, strong, half round: gravel, sand, broken stone."""
    s = Bench(v, zone=1)
    D0, W, Z0, Z1, q = ROUND, 2.40, .035, .035 + v.height, v.long - .18
    out = TW.half_pipe(s, D0, q, W, Z0, Z1, .035)
    for y in (.44, -.44):
        s.box("BODY RUNNER", "body", (D0 + .35, q - .17), (y - .05, y + .05), (.003, .20), .006, node="tip")
    for d in np.linspace(D0 + 1.1, q - .5, max(3, round((q - D0) / 1.2))):       # saddles under the round floor
        M = prism(cross([(-.95, Z0 + .34), (-.50, .015), (.50, .015), (.95, Z0 + .34)]), FRONT, s.x(d) - .03, s.x(d) + .03) - prism(cross(out), FRONT, s.x(d) - 1, s.x(d) + 1)
        s.add(solid("BODY SADDLE", "body", M, 30, "tip"))
    s.box("BODY RIM", "body", (D0 - .22, q), (W / 2 - .04, W / 2 + .065), (Z1 - .11, Z1 + .02), .020, 2, both=True, node="tip")
    s.box("BODY RIM", "body", (D0 - .30, D0 - .20), (-W / 2 - .04, W / 2 + .04), (Z1 - .11, Z1 + .02), .020, 2, node="tip")
    s.side_plate("SPILL SHIELD", "body", [(D0 - .25, Z1), (D0 - .20, Z1), (D0 - .52, Z1 + .18), (D0 - .56, Z1 + .16)], (-W / 2, W / 2), both=False, node="tip")
    s.side_plate("RAM BRACKET", "body", [(D0 - .02, Z1 - .75), (D0 - .20, Z1 - .15), (D0 - .34, Z1 - .15), (D0 - .34, Z1 - .32)], (.13, .17), node="tip")
    g = [(y * .99, z if z < Z1 else Z1 + .10) for y, z in out]        # the tailgate hangs from pins above
    s.add(plate("TAILGATE", "body", g, FRONT, s.x(q + .055), s.x(q + .008), .004, "tailgate"))
    for z in (Z0 + .62, Z1 - .30) if Z1 - Z0 > 1.05 else ((Z0 + Z1) / 2,):
        s.box("TAILGATE RIB", "body", (q + .045, q + .115), (-W / 2 + .10, W / 2 - .10), (z - .05, z + .05), .012, node="tailgate")
    for y in (.80, 0, -.80):
        s.box("TAILGATE RIB", "body", (q + .045, q + .10), (y - .045, y + .045), (Z0 + (.12 if y == 0 else .36), Z1 + .06), .010, node="tailgate")
    s.box("TAILGATE PIN", "steel", (q - .16, q + .09), (W / 2 - .01, W / 2 + .045), (Z1 + .05, Z1 + .15), .015, 2, both=True, node="tip")
    s.m.doors["tailgate"] = Door((s.x(q + .03), 0.0, Z1 + .10), "y", -TILT, "tip")          # opened it hangs upright while the body is tipped
    if v.skin == "warm":                                             # boards over a layer that keeps asphalt hot
        for k in range(6 if s.near else 1):
            z0, z1 = Z0 + .62 + (Z1 - Z0 - .76) * k / (6 if s.near else 1), Z0 + .62 + (Z1 - Z0 - .76) * (k + 1) / (6 if s.near else 1)
            s.box("WARM BOARD", "body", (D0 + .06, q - .16), (W / 2 + .004, W / 2 + .044), (z0 + .003, z1 - .003), .005, both=True, node="tip")
        for d in np.linspace(D0 + .08, q - .18, max(3, round((q - D0) / 1.5))):
            s.box("WARM RIB", "alu", (d - .025, d + .025), (W / 2, W / 2 + .052), (Z0 + .60, Z1 - .12), .004, both=True, node="tip")
        s.tube("HEAT GAUGE", "plate_white", [(D0 + .9, W / 2 + .04, Z0 + .95), (D0 + .9, W / 2 + .058, Z0 + .95)], .055, 16, node="tip")
    if v.filled != "none":
        up = v.tip == "up"
        G.heap(s, D0 + .15 if not up else D0 + (q - D0) * .45, q - .03, W / 2 - .13, Z0 + (Z1 - Z0) * (.62 if not up else .42), Z0 + (Z1 - Z0) * (1.02 if not up else .60), v.filled, "tip", 3 if not up else 1)
    if v.cover == "on":
        TW.tarp_roof(s, -(D0 - .20), q, Z1 + (.03 if v.filled == "none" else .08), W + .04, .10, node="tip", mat="black")
    else:
        s.tube("ROLLED COVER", "black", [(D0 - .2, W / 2 + .02, Z1 + .07), (q, W / 2 + .02, Z1 + .07)], .055, 12, node="tip")
    if v.close:
        G.bolts(s, "steel", [(q - .16 + .06 * k, W / 2 + .046, Z1 + .10) for k in range(4)], .012, "y", node="tip")
        for d in np.linspace(D0 + .4, q - .4, round((q - D0) / .8)):
            s.box("COVER STRAP", "black", (d - .015, d + .015), (W / 2 + .066, W / 2 + .070), (Z1 - .30, Z1 + .01), 0, 0, both=True, node="tip")
    far = [plate("w", "body", [(-W / 2, Z1 + .05), (-W / 2, Z0 + .75), (-W / 4, Z0 + .08), (W / 4, Z0 + .08), (W / 2, Z0 + .75), (W / 2, Z1 + .05)], FRONT, s.x(q), s.x(D0 - .1), node="tip")]
    return _done(s, v, (D0 - .29, Z1 - .26), (D0 - .20, .09), 5, far)


BOX = .84


def planked(v):
    """Long, high and light, of aluminium planks: grain, wood chips, scrap."""
    s = Bench(v, zone=1)
    D0, W, Z0, Z1, q = BOX, 2.53, .15, .15 + v.height, v.long - .10
    h, H = W / 2, Z1 - Z0
    s.box("BODY FLOOR", "alu", (D0, q), (-h + .02, h - .02), (Z0, Z0 + .05), .004, node="tip")
    for y in (.44, -.44):
        s.box("BODY RUNNER", "alu", (D0 + .2, q - .1), (y - .05, y + .05), (.004, Z0), .006, node="tip")
    for d in np.arange(D0 + .5, q, .62 if s.near else 2.5):
        s.box("BODY BEARER", "alu", (d - .03, d + .03), (-h + .04, h - .04), (Z0 - .06, Z0), .004, node="tip")
    n = 9 if s.near else 1
    for k in range(n):
        a, b = Z0 + .10 + (H - .22) * k / n, Z0 + .10 + (H - .22) * (k + 1) / n
        s.box("BODY PLANK", "body", (D0 + .05, q - .05), (h - .045, h - .012), (a + .0025, b - .0025), .008, both=True, node="tip")
        s.box("BODY PLANK", "body", (D0, D0 + .035), (-h + .06, h - .06), (a + .0025, b - .0025), .008, node="tip")
        s.box("DOOR PLANK", "body", (q - .035, q), (.02, h - .06), (a + .0025, b - .0025), .008, both=True, node="door_rl")
    for d in np.linspace(D0 + .055, q - .06, max(3, round((q - D0) / 3.4) + 1)):
        s.box("BODY POST", "alu", (d - .06, d + .06), (h - .05, h), (Z0 - .04, Z1), .012, both=True, node="tip")
    s.box("BODY SILL", "alu", (D0, q), (h - .05, h - .002), (Z0 - .06, Z0 + .10), .010, both=True, node="tip")
    s.box("BODY RIM", "alu", (D0 - .02, q + .01), (h - .07, h), (Z1 - .12, Z1), .020, 2, both=True, node="tip")
    s.box("BODY RIM", "alu", (D0 - .02, D0 + .06), (-h, h), (Z1 - .12, Z1), .020, 2, node="tip")
    s.box("BODY RIM", "alu", (q - .06, q + .02), (-h, h), (Z1 - .12, Z1), .020, 2, node="tip")
    s.box("DOOR SILL", "alu", (q - .05, q + .01), (-h + .05, h - .05), (Z0 - .06, Z0 + .10), .010, node="tip")
    for y in (.15, .62):
        s.tube("LOCK BAR", "galv", [(q + .03, y, Z0), (q + .03, y, Z1 - .06)], .016, 8, both=True, node="door_rl")
        s.box("LOCK HANDLE", "galv", (q + .035, q + .05), (y, y + .30), (Z0 + .55, Z0 + .59), .005, both=True, node="door_rl")
    s.box("CHUTE", "steel", (q, q + .05), (-.30, .30), (Z0 + .14, Z0 + .58), .008, node="door_rl")                 # the small slide for grain
    s.box("CHUTE GATE", "steel", (q + .045, q + .065), (-.24, .24), (Z0 + .18, Z0 + .66), .008, node="door_rl")
    TW.leaves(s, q + .030, h - .010, on="tip")
    for z in np.arange(Z0 + .3, Z1 - .1, .30):                                                                  # rungs and a stand at the front
        s.box("BODY STEP", "alu", (D0 - .075, D0 - .045), (.62, 1.02), (z - .012, z + .012), .004, node="tip")
    for y in (.62, 1.02):
        s.box("BODY STEP", "alu", (D0 - .08, D0 + .0), (y - .015, y + .015), (Z0 + .1, Z1 - .15), .004, node="tip")
    s.box("RAM BRACKET", "alu", (D0 - .26, D0), (-.22, .22), (Z1 - .60, Z1 - .20), .02, node="tip")
    if v.filled != "none":
        up = v.tip == "up"
        G.heap(s, D0 + .05 if not up else D0 + (q - D0) * .45, q - .05, h - .055, Z0 + H * (.70 if not up else .05), Z0 + H * (.98 if not up else .45), v.filled, "tip", 4 if not up else 1)
    if v.cover == "on":
        TW.tarp_roof(s, -D0, q, Z1 + .01, W - .04, .16, node="tip")
    else:
        s.tube("ROLLED COVER", "tarp", [(D0, h - .06, Z1 + .055), (q, h - .06, Z1 + .055)], .055, 12, node="tip")
        for d in np.linspace(D0 + .8, q - .8, max(2, round((q - D0) / 2.4))) if s.near else ():
            s.tube("COVER BOW", "galv", [(d, -h + .05, Z1 - .01), (d, 0, Z1 + .10), (d, h - .05, Z1 - .01)], .016, 8, node="tip")
    if v.close:
        for d in np.linspace(D0 + .3, q - .3, round((q - D0) / .6)):
            s.box("SILL BOLT", "steel", (d - .012, d + .012), (h - .002, h + .008), (Z0 + .02, Z0 + .044), .003, both=True, node="tip")
        for z in np.linspace(Z0 + .3, Z1 - .3, 4):
            for y in (.15, .62):
                s.box("LOCK GUIDE", "galv", (q + .002, q + .050), (y - .035, y + .035), (z - .020, z + .020), .004, both=True, node="door_rl")
    for d in np.arange(D0 + .6, q, 1.7):
        s.box("COVER STRAP", "black", (d - .02, d + .02), (h + .001, h + .006), (Z1 - .75, Z1 - .02), 0, 0, both=True, node="tip")
    s.tube("COVER BAR", "alu", [(D0, h + .03, Z1 - .06), (q, h + .03, Z1 - .06)], .028, 10, node="tip")
    far = [rbox("w", "body", (q - D0, W, Z1 + .08 - Z0), (s.x((q + D0) / 2), 0, (Z1 + .08 + Z0) / 2), 0, 0, "tip")]
    return _done(s, v, (D0 - .20, Z1 - .30), (D0 - .20, .09), 6, far)


def _high(v, d, z):
    """Above the frame: closed as it is, tipped its front upper corner."""
    return z if v.tip != "up" else tipped((d, z), (v.long - BACK, LOW))[1]


def _behind(v, d, z):
    return 0.0 if v.tip != "up" else max(0.0, tipped((d, z), (v.long - BACK, LOW))[0] - v.long)


_TIP = Field("tip", "Tipping body", (Option("down", "Down", 1), Option("up", "Tipped", 0)))
_USUAL = {"left": ("side_guard",), "right": ("side_guard",), "under": (("air_tanks", {"number": "1"}),)}
_COMMON = {"needs": (("tips", "A tipping body needs the frame made for it"),), "states": (_TIP,), "special": lambda v: v.tip == "up", "moving": {"tip": "The tipping body", "tailgate": "Tailgate", **REAR_DOORS}, "usual": _USUAL, "close": True}
_FILLED = Field("filled", "Loaded with", tuple(Option(*o) for o in G.FILLED))
_COVER = Field("cover", "Cover", (Option("on", "Over the body", 1), Option("off", "Rolled to the side", 1)))
MODULES = (
    Body("tipper_round", "Tipper, half round, steel", half_round, weight=2, asks=("long", "height", "tip"), high=lambda v: _high(v, ROUND - .56, .035 + v.height + .18) + (.02 if v.tip != "up" else 0),
         back=lambda v: _behind(v, v.long - .06, .035 + v.height + .15), out=lambda v: .56 - ROUND if v.tip != "up" else 0.0, fields=(_FILLED, _COVER, Field("skin", "Its walls", (Option("steel", "Bare steel", 3), Option("warm", "Kept warm, for asphalt", 1)))), height=(.90, 2.10, .01, 1.495), width=2.53, dense=4.0, mass=2.6, **_COMMON),
    Body("tipper_box", "Tipper, a long box of aluminium", planked, weight=1.5, asks=("long", "height", "tip"), width=2.55, high=lambda v: _high(v, BOX, .15 + v.height + .02) + (.14 if v.tip != "up" else .10),
         back=lambda v: _behind(v, v.long, .15 + v.height + .02), fields=(_FILLED, _COVER), height=(1.20, 2.35, .01, 2.05), dense=2.8, mass=2.2, **_COMMON),
)
