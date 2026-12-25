"""Tipper with a round steel body, short: gravel, sand, broken stone (task 0836d1)."""
from __future__ import annotations

import math

from ..kit import FRONT, Door, cross, plate, prism, solid
from ..spec import Design
from ..trailer_bodies import half_pipe, tarp_roof
from ..trailer_parts import SINGLE, Semi, hitch, rest, size as _size

FIRST, FRONT_, REAR, Z0, Z1 = 3.35, 1.05, 6.85, 1.27, 2.765
AX = (3.35, 4.66, 5.97)
D0, W, HINGE, TILT = -.62, 2.40, (6.45, 1.10), 45.0


def ram(s, foot, head, stages, up):
    """The front cylinder: a cardanic frame at its foot, stages that come out of each other. (d, z) of both pins."""
    s.box("RAM FRAME", "chassis", (foot[0] - .22, foot[0] + .22), (-.40, .40), (foot[1] - .06, foot[1] + .10), .012)
    (d0, z0), (d1, z1) = foot, head
    L, one = math.hypot(d1 - d0, z1 - z0), .98
    n = 1 if not up else stages
    s.tube("RAM", "chassis", [(d0, 0, z0), (d0 + (d1 - d0) * one / L, 0, z0 + (z1 - z0) * one / L)], .105, 20)
    for k in range(n):
        a, b = (one + (L - one) * k / n) / L, (one + (L - one) * (k + 1) / n) / L
        s.tube("RAM STAGE", "chrome", [(d0 + (d1 - d0) * a, 0, z0 + (z1 - z0) * a), (d0 + (d1 - d0) * b, 0, z0 + (z1 - z0) * b)], .092 - .013 * (k if up else stages - 1), 20)
    s.tube("RAM PIN", "steel", [(d1, -.22, z1), (d1, .22, z1)], .035, 10)


def tipped(p, hinge, deg):
    """Where a point (d, z) of the body is when it is tipped."""
    a, d, z = math.radians(deg), p[0] - hinge[0], p[1] - hinge[1]
    return hinge[0] + d * math.cos(a) + z * math.sin(a), hinge[1] - d * math.sin(a) + z * math.cos(a)


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    s = Semi(FIRST, level == "near")
    up = sp["tip"] == "up"
    s.girder([(-FRONT_, 1.235), (REAR - .30, 1.235)], [(-FRONT_, 1.165), (.95, 1.165), (1.75, .86), (REAR - 1.0, .86), (REAR - .30, 1.0)], .44, .15)
    s.king_pin(1.15, -FRONT_ + .05, .9)
    for d in (-1.0, .4, 1.3, 2.4, 4.0, 5.3, 6.45):
        s.box("CROSS MEMBER BEAM", "chassis", (d - .05, d + .05), (-.44, .44), (1.17 if d < 1 else 1.0, 1.225), .006)
    s.axles(AX, SINGLE, "alu", hang=.95)
    s.guards(AX, SINGLE, "each", top=1.14, gap=.06)
    s.legs(1.55, 1.10, y=.74, up=sp["legs"] == "up")
    s.side_guard(1.95, AX[0] - .72, "three", (.42, .98))
    for d in (2.1, 2.5):
        s.box("GUARD ARM", "chassis", (d - .03, d + .03), (.44, 1.17), (.96, 1.0), .006, both=True)
    s.tanks(2.15, n=1)
    s.tube("TIP SHAFT", "steel", [(HINGE[0], -.62, HINGE[1]), (HINGE[0], .62, HINGE[1])], .045, 12)
    for y in (.52, -.52):
        s.side_plate("TIP BLOCK", "chassis", [(HINGE[0] - .16, 1.0), (HINGE[0] + .16, 1.0), (HINGE[0] + .08, HINGE[1] + .08), (HINGE[0] - .08, HINGE[1] + .08)], (y - .02, y + .02), both=False)
    # the body
    s.zone = 1
    out = half_pipe(s, D0, REAR - .18, W, Z0, Z1, .035)
    for y in (.44, -.44):
        s.box("BODY RUNNER", "body", (D0 + .35, REAR - .35), (y - .05, y + .05), (1.238, 1.42), .006, node="tip")
    for d in (.5, 1.65, 2.8, 3.95, 5.1, 6.2):                                                          # saddles under the round floor
        M = prism(cross([(-.95, Z0 + .34), (-.50, 1.25), (.50, 1.25), (.95, Z0 + .34)]), FRONT, s.x(d) - .03, s.x(d) + .03) - prism(cross(out), FRONT, s.x(d) - 1, s.x(d) + 1)
        s.add(solid("BODY SADDLE", "body", M, 30, "tip"))
    s.box("BODY RIM", "body", (D0 - .22, REAR - .18), (W / 2 - .04, W / 2 + .065), (Z1 - .11, Z1 + .02), .020, 2, both=True, node="tip")
    s.box("BODY RIM", "body", (D0 - .30, D0 - .20), (-W / 2 - .04, W / 2 + .04), (Z1 - .11, Z1 + .02), .020, 2, node="tip")
    s.side_plate("SPILL SHIELD", "body", [(D0 - .25, Z1), (D0 - .20, Z1), (D0 - .52, Z1 + .18), (D0 - .56, Z1 + .16)], (-W / 2, W / 2), both=False, node="tip")
    s.side_plate("RAM BRACKET", "body", [(D0 - .02, Z1 - .75), (D0 - .20, Z1 - .15), (D0 - .34, Z1 - .15), (D0 - .34, Z1 - .32)], (.13, .17), node="tip")
    # the tailgate: hangs from pins above, thicker frame round it
    q = REAR - .18
    g = [(y * .99, z if z < Z1 else Z1 + .10) for y, z in out]
    s.add(plate("TAILGATE", "body", g, FRONT, s.x(q + .055), s.x(q + .008), .004, "tailgate"))
    for z in (Z0 + .62, Z1 - .30):
        s.box("TAILGATE RIB", "body", (q + .045, q + .115), (-W / 2 + .10, W / 2 - .10), (z - .05, z + .05), .012, node="tailgate")
    for y in (.80, 0, -.80):
        s.box("TAILGATE RIB", "body", (q + .045, q + .10), (y - .045, y + .045), (Z0 + (.12 if y == 0 else .36), Z1 + .06), .010, node="tailgate")
    s.box("TAILGATE PIN", "steel", (q - .16, q + .09), (W / 2 - .01, W / 2 + .045), (Z1 + .05, Z1 + .15), .015, 2, both=True, node="tip")
    tarp_roof(s, -(D0 - .20), q, Z1 + .03, W + .04, .10, node="tip", mat="black")
    s.m.doors["tip"] = Door((s.x(HINGE[0]), 0.0, HINGE[1]), "y", TILT)
    s.m.doors["tailgate"] = Door((s.x(q + .03), 0.0, Z1 + .10), "y", -TILT, "tip")          # opened it hangs upright while the body is tipped
    s.zone = 0
    shares = {"tip": 1.0} if up else None
    head = (D0 - .29, Z1 - .26)
    ram(s, (D0 - .20, 1.33), tipped(head, HINGE, TILT) if up else head, 5, up)
    s.markers((2.25, (4.66, 1.105), (5.97, 1.105)), 1.0, 1.225, (.10, .014, .034))
    s.box("LAMP BAR", "chassis", (-FRONT_, -FRONT_ + .06), (-1.18, 1.18), (1.17, 1.235), .008)
    s.front_lamps(-FRONT_, 1.20, 1.10)
    s.head(-FRONT_, 1.20)
    s.rear(REAR - .05, .60, "strip", arms=.44, arm_top=1.02)
    boxes = [(-FRONT_, REAR - .3, .52, .87, 1.24), (REAR - .15, REAR - .05, 1.21, .53, .67)]
    far = [plate("w", "body", [(-W / 2, Z1 + .05), (-W / 2, Z0 + .75), (-W / 4, Z0 + .08), (W / 4, Z0 + .08), (W / 2, Z0 + .75), (W / 2, Z1 + .05)], FRONT, s.x(q), s.x(D0 - .1), node="tip")]
    return s.done(boxes, shares=shares, far=opened_far(far, s, shares))


def opened_far(far, s, shares):
    from ..parts import opened
    return opened(far, s.m.doors, shares) if shares else far


def size(sp):
    if sp["tip"] == "up":
        z = tipped((D0 - .56, Z1 + .18), HINGE, TILT)[1]
        return _size(FIRST, FRONT_ + .02, tipped((REAR - .06, Z1 + .15), HINGE, TILT)[0], 2.53, z, special=True)
    return _size(FIRST, max(FRONT_, -D0 + .56), REAR, 2.53, Z1 + .20)


DESIGN = Design("semi_tipper_round", "Tipper, round steel body", "semi_tipper", size, make, weight=2, colour="RAL 2011", hitch=hitch(FIRST),
                about="Short, half-round and strong: gravel, sand, broken stone. The body tips to 45 degrees on a ram at the front.")
