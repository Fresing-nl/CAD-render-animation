"""Silo for powder: a tall lying vessel with three funnels, blown empty through a pipe below (task 0836d1)."""
from __future__ import annotations

import numpy as np

from ..kit import solid
from ..spec import Design
from ..trailer_bodies import cylinder, ladder, loft, manhole
from ..trailer_parts import SINGLE, Semi, hitch, rest, size as _size

FIRST, FRONT, REAR, R = 5.75, 1.15, 9.55, 1.255
AX = (5.75, 7.06, 8.37)
ZT = 3.72                                                                                     # the top of the vessel in the middle


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    s = Semi(FIRST, level == "near")
    zc, a, b = ZT - R, -FRONT + .55, REAR - .85
    s.zone = 1
    # the vessel: a cylinder with cone-shaped ends, three funnels cut into its underside
    M = cylinder(a, zc, R, b, zc, R, s)
    dome = ((0, 1.0), (.10, .975), (.20, .90), (.30, .77), (.38, .58), (.44, .32), (.46, .02))
    for (o0, k0), (o1, k1) in zip(dome, dome[1:]):
        M += cylinder(a - o1, zc, R * k1, a - o0 + 1e-4, zc, R * k0, s) + cylinder(b + o0 - 1e-4, zc, R * k0, b + o1, zc, R * k1, s)
    for d in (1.70, 4.05, 6.40):
        low = .74 if d < 5 else 1.16
        c = cylinder(d, zc - .10, 1.18, d, low, .14, s)
        M += c
    s.add(solid("SILO SHELL", "body", M, 34))
    from ..trailer_parts import revolve
    for d in (a, (a + b) / 2 - 1.2, (a + b) / 2 + 1.2, b):
        s.add(revolve("SILO HOOP", "body", [(R - .02, -.035), (R + .012, -.035), (R + .012, .035), (R - .02, .035)], 40, "x", closed=True).moved(t=(s.x(d), 0, zc)))
    s.zone = 0
    # the frame: a neck under the front, two beams beside the funnels
    s.side_plate("SADDLE", "chassis", [(-FRONT + .1, 1.165), (1.0, 1.165), (1.0, 1.60), (.6, 1.75), (-.2, 1.75), (-FRONT + .1, 1.36)], (.40, .43))
    s.girder([(-FRONT + .1, 1.36), (1.0, 1.36), (2.1, 1.22), (REAR - .2, 1.22)], [(-FRONT + .1, 1.165), (1.0, 1.165), (1.6, .98), (REAR - .9, .98), (REAR - .2, 1.04)], .60, .12)
    s.king_pin(1.15, -FRONT + .15, .95)
    for d in (3.0, 5.0, 7.0, 8.4):
        s.side_plate("SADDLE", "chassis", [(d - .12, 1.2), (d + .12, 1.2), (d + .06, 1.70), (d - .06, 1.70)], (.90, .93))
        s.box("SADDLE FOOT", "chassis", (d - .10, d + .10), (.58, .94), (1.18, 1.24), .006, both=True)
    s.axles(AX, SINGLE, "steel", hang=1.0)
    s.guards(AX, SINGLE, "each", top=1.16, gap=.065)
    s.legs(2.80, 1.12, y=.76, up=sp["legs"] == "up")
    s.side_guard(3.25, AX[0] - .72, "three", (.42, 1.0))
    for d in (3.5, 4.7):
        s.box("GUARD ARM", "chassis", (d - .03, d + .03), (.60, 1.17), (1.0, 1.05), .006, both=True)
    # pipes: air in along the side, the powder out at the rear
    s.tube("AIR PIPE", "stainless", [(.1, .86, 1.42), (1.0, .86, 1.36), (2.2, .86, 1.12), (REAR - 1.0, .86, 1.12), (REAR - .5, .80, 1.10)], .045, 10)
    s.tube("POWDER PIPE", "stainless", [(1.55, 0, .62), (3.0, 0, .60), (4.4, 0, .60), (5.0, 0, .66), (REAR - .75, .0, .78), (REAR + .02, .0, .84)], .062, 12)
    for d, z in ((1.70, .72), (4.05, .72), (6.40, 1.14)):
        s.tube("FUNNEL VALVE", "steel", [(d, 0, z + .05), (d, 0, z - .16)], .10, 14)
        s.tube("VALVE LEVER", "red_hose", [(d, .08, z - .04), (d, .32, z - .02)], .012, 6)
    s.tube("PIPE FLANGE", "stainless", [(REAR, 0, .84), (REAR + .04, 0, .84)], .095, 16)
    # the catwalk on top with its rail, lids, the ladder
    s.box("CATWALK", "alu", (a + .15, b + .2), (-.72, -.28), (ZT + .04, ZT + .065), .004)
    for d in np.linspace(a + .3, b, 6):
        s.box("CATWALK FOOT", "alu", (d - .02, d + .02), (-.70, -.10), (ZT - .16, ZT + .045), .003)
        s.tube("TOP RAIL POST", "alu", [(d, -.74, ZT + .05), (d + .08, -.80, ZT + .225)], .015, 6)
    s.tube("TOP RAIL", "alu", [(a + .3, -.80, ZT + .225), (b + .1, -.80, ZT + .225)], .019, 8)
    for d in (a + .75, (a + b) / 2, b - .75):
        manhole(s, d, ZT + .02, .24)
    ladder(s, REAR - .12, -.50, .85, ZT + .12, lean=.0)
    for y in (-.68, -.32):
        s.tube("LADDER", "alu", [(REAR - .12, y, ZT + .12), (b, y, ZT + .08)], .017, 6)
    s.tool_box(9.15, 9.45, (.72, 1.16), (.60, .98))
    s.markers((3.5, (6.4, 1.12), (9.0, .92)), .93, 1.225, (.10, .014, .034))
    s.box("LAMP BAR", "chassis", (-FRONT, -FRONT + .06), (-1.14, 1.14), (1.20, 1.30), .008)
    s.front_lamps(-FRONT, 1.25, 1.06)
    s.head(-FRONT, 1.30)
    s.rear(REAR - .02, .60, "round", arms=.60, arm_top=1.05, plate_y=0.0)
    ring = lambda d, r, z: np.column_stack([np.full(12, s.x(d)), z_ring(r, z)])                    # noqa: E731
    far = [loft("w", "body", [ring(a - .44, .4, zc), ring(a, R, zc), ring(b, R, zc), ring(b + .44, .4, zc)])]
    return s.done([(-FRONT + .1, REAR - .2, .62, 1.0, 1.36), (1.0, 2.4, .55, .74, 1.4), (3.4, 4.7, .55, .74, 1.4), (REAR - .1, REAR, 1.21, .53, .67)], far=far)


def z_ring(r, z, n=12):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([r * np.cos(t), z + r * np.sin(t)], 1)


def size(sp):
    return _size(FIRST, FRONT + .02, REAR + .04, 2.55, ZT + .25)


DESIGN = Design("semi_tank_silo", "Silo for powder", "semi_tank", size, make, weight=1.5, colour="RAL 7035", hitch=hitch(FIRST),
                about="A tall round vessel with three funnels, blow-out pipe, a catwalk on top: cement, flour, plastic grains.")
