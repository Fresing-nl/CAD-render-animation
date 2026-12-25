"""Tipper with a long, light aluminium box: grain, chips, scrap (task 0836d1)."""
from __future__ import annotations

import numpy as np

from ..kit import Door
from ..parts import opened
from ..kit import rbox
from ..spec import Design
from ..trailer_bodies import leaves, tarp_roof
from ..trailer_parts import SINGLE, Semi, hitch, rest, size as _size
from .semi_tipper_round import ram, tipped

FIRST, FRONT, REAR, Z0, Z1 = 6.35, 1.05, 10.45, 1.42, 3.47
AX = (6.35, 7.66, 8.97)
D0, W, HINGE, TILT = -.24, 2.53, (10.0, 1.12), 45.0


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    s = Semi(FIRST, level == "near")
    up = sp["tip"] == "up"
    s.girder([(-FRONT, 1.27), (REAR - .35, 1.27)], [(-FRONT, 1.165), (1.35, 1.165), (2.2, .84), (REAR - 1.2, .84), (REAR - .35, 1.0)], .44, .15)
    s.king_pin(1.15, -FRONT + .05, .9)
    for d in (-1.0, .5, 1.6, 3.0, 4.4, 5.6, 7.0, 8.3, 9.9):
        s.box("CROSS MEMBER BEAM", "chassis", (d - .05, d + .05), (-.44, .44), (1.18 if d < 1.4 else 1.0, 1.26), .006)
    s.axles(AX, SINGLE, "steel")
    s.guards(AX, SINGLE, "wide", top=1.14, gap=.06)
    s.legs(2.35, 1.12, y=.74, up=sp["legs"] == "up")
    s.side_guard(2.95, AX[0] - .72)
    for d in np.linspace(3.2, 5.3, 3):
        s.box("GUARD ARM", "chassis", (d - .03, d + .03), (.44, 1.17), (.96, 1.0), .006, both=True)
    s.tanks(4.0)
    s.tool_box(9.75 - .1, 10.2, (.74, 1.20), (.60, .98))
    s.tube("TIP SHAFT", "steel", [(HINGE[0], -.62, HINGE[1]), (HINGE[0], .62, HINGE[1])], .045, 12)
    # the box: planks lying along, posts between
    s.zone, q = 1, REAR - .10
    h, H = W / 2, Z1 - Z0
    s.box("BODY FLOOR", "alu", (D0, q), (-h + .02, h - .02), (Z0, Z0 + .05), .004, node="tip")
    for y in (.44, -.44):
        s.box("BODY RUNNER", "alu", (D0 + .2, q - .1), (y - .05, y + .05), (1.274, Z0), .006, node="tip")
    for d in np.arange(D0 + .5, q, .62 if s.near else 2.5):
        s.box("BODY BEARER", "alu", (d - .03, d + .03), (-h + .04, h - .04), (Z0 - .06, Z0), .004, node="tip")
    n = 9 if s.near else 1
    for k in range(n):
        a, b = Z0 + .10 + (H - .22) * k / n, Z0 + .10 + (H - .22) * (k + 1) / n
        s.box("BODY PLANK", "body", (D0 + .05, q - .05), (h - .045, h - .012), (a + .0025, b - .0025), .008, both=True, node="tip")
        s.box("BODY PLANK", "body", (D0, D0 + .035), (-h + .06, h - .06), (a + .0025, b - .0025), .008, node="tip")
        s.box("DOOR PLANK", "body", (q - .035, q), (.02, h - .06), (a + .0025, b - .0025), .008, both=True, node="door_rl")
    for d in (D0 + .055, 3.05, 6.45, q - .06):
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
    for z in np.arange(Z0 + .3, Z1 - .1, .30):                                                                  # rungs and a stand at the front
        s.box("BODY STEP", "alu", (D0 - .075, D0 - .045), (.62, 1.02), (z - .012, z + .012), .004, node="tip")
    for y in (.62, 1.02):
        s.box("BODY STEP", "alu", (D0 - .08, D0 + .0), (y - .015, y + .015), (Z0 + .1, Z1 - .15), .004, node="tip")
    s.box("RAM BRACKET", "alu", (D0 - .26, D0), (-.22, .22), (Z1 - .60, Z1 - .20), .02, node="tip")
    tarp_roof(s, -D0, q, Z1 + .01, W - .04, .16, node="tip")
    for d in np.arange(D0 + .6, q, 1.7):
        s.box("COVER STRAP", "black", (d - .02, d + .02), (h + .001, h + .006), (Z1 - .75, Z1 - .02), 0, 0, both=True, node="tip")
    s.tube("COVER BAR", "alu", [(D0, h + .03, Z1 - .06), (q, h + .03, Z1 - .06)], .028, 10, node="tip")
    s.m.doors["tip"] = Door((s.x(HINGE[0]), 0.0, HINGE[1]), "y", TILT)
    leaves(s, q + .030, h - .010, on="tip")
    s.zone = 0
    head = (D0 - .20, Z1 - .30)
    ram(s, (D0 - .20, 1.36), tipped(head, HINGE, TILT) if up else head, 6, up)
    s.markers((3.2, 5.4, (7.66, 1.115), (9.9, .93)), 1.0, 1.225, (.10, .014, .034))
    s.box("LAMP BAR", "chassis", (-FRONT, -FRONT + .06), (-1.18, 1.18), (1.18, 1.25), .008)
    s.front_lamps(-FRONT, 1.215, 1.10)
    s.head(-FRONT, 1.215)
    s.rear(REAR - .05, .62, "round", arms=.44, arm_top=1.02)
    shares = {"tip": 1.0} if up else None
    far = [rbox("w", "body", (q - D0, W, Z1 + .08 - Z0), (s.x((q + D0) / 2), 0, (Z1 + .08 + Z0) / 2), 0, 0, "tip")]
    return s.done([(-FRONT, REAR - .35, .52, .85, 1.27), (REAR - .15, REAR - .05, 1.21, .55, .69)], shares=shares, far=opened(far, s.m.doors, shares or {}))


def size(sp):
    if sp["tip"] == "up":
        return _size(FIRST, FRONT + .02, tipped((REAR, Z1 + .02), HINGE, TILT)[0], 2.55, tipped((D0, Z1 + .02), HINGE, TILT)[1] + .1, special=True)
    return _size(FIRST, FRONT + .02, REAR, 2.55, Z1 + .16)


DESIGN = Design("semi_tipper_box", "Tipper, long aluminium box", "semi_tipper", size, make, weight=1.5, colour="RAL 9006", hitch=hitch(FIRST),
                about="Long, high and light, with a rolled cover, rear doors and a small grain slide: grain, wood chips, scrap.")
