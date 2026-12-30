"""A plain dashboard (task 1017a: it shows how a part grows). The instruments' box and the pedals' space stand where the driver sits, the middle panel beside
him, a locker before the passenger; what is left over becomes plain pieces with an air vent each, never a wider locker.
"""
from __future__ import annotations

import numpy as np

from ..cab_room import Inner, loft, spread
from ..kit import Model, rbox

HOOD, MIDDLE, LOCKER, VENT = .52, .34, .42, .16                        # metres: they keep these at any width


def make(v):
    half, deep = v.wide / 2, v.deep
    y, x = zip(*v.front)
    on = lambda q, back=.0: float(np.interp(q, y, x)) - back                                                               # noqa: E731 – the front's inside at y
    out = []

    def across(name, mat, a, b, section, back=.012):
        """A piece from a to b: ``section(d)`` = its outline [(along, up)] where the front lies d metres ahead."""
        ys = np.linspace(a, b, max(2, int((b - a) / v.pick(.10, .20, 1.0)) + 2))
        out.append(loft(name, mat, [[(x, q, z) for x, z in section(max(.05, min(on(q, back), deep)))] for q in ys]))
    low = -min(v.knee, .30)
    # the pad, whole over the whole width, and the body under it in pieces
    gap = .004
    across("DASHBOARD PAD", "interior", -half, half, lambda d: [(0.0, -.036), (.012, -.016), (.05, -.002), (d - .02, -.002), (d, -.012), (d, -.060), (0.0, -.060)])
    side = lambda a, b, name, mat, inset: across(name, mat, a + gap / 2, b - gap / 2, lambda d: [(inset, -.064), (d, -.064), (d, low), (inset + .04, low), (inset + .012, low + .02)])        # noqa: E731
    # from the driver's door to the other one: a vent, the driver's box, the middle, what is left over, the locker, a vent
    hand, mid = v.hand, v.hand * v.driver_y
    rest = half - mid - HOOD / 2                                       # what stands between the door and the driver's box
    if rest < .03:
        hood, rest = 2 * (half - mid - .03), .03
    else:
        hood = HOOD
    row = [("", 0.0, rest), ("HOOD", rest, rest + hood)]
    more = spread(2 * half - rest - hood, [("MIDDLE", MIDDLE), ("LOCKER", min(LOCKER, 2 * half - rest - hood - MIDDLE)), ("", .03)], (.04, .24))
    row += [(n, a + rest + hood, b + rest + hood) for n, a, b in more]
    for name, a, b in row:
        if b - a < .012:
            continue
        ya, yb = sorted((hand * (half - a), hand * (half - b)))
        c, w = (ya + yb) / 2, yb - ya
        side(ya, yb, f"DASHBOARD {name}".strip(), "dark" if name == "HOOD" else "interior", {"HOOD": .035, "MIDDLE": .0, "LOCKER": .010}.get(name, .014))
        if name == "LOCKER":
            out.append(rbox("DASHBOARD LID", "interior", (.012, w - .03, -low - .11), (.012, c, (low - .064) / 2 + .005), .005, 2))
            out.append(rbox("DASHBOARD LATCH", "black", (.010, .07, .018), (.003, c, -.090), .003, 1))
        elif name == "MIDDLE":
            for k in range(1 + (low < -.235)):
                out.append(rbox("DASHBOARD TRAY", "black", (.008, w - .06, .055), (-.002, c, -.105 - .085 * k), .003, 1))
            out.append(rbox("DASHBOARD SCREEN", "gloss", (.018, w - .10, .15), (.045, c, .070), .006, 1))        # it stands on the pad, on a foot
            out.append(rbox("DASHBOARD SCREEN FOOT", "dark", (.030, .12, .060), (.062, c, .015), .006, 1))
        elif name == "HOOD":
            far = min(.17, min(on(ya), on(yb)) - .05)                  # a shallow one gets a shallow cowl: the screen leans back over it
            out.append(rbox("DASHBOARD COWL", "dark", (far, w - .02, .11 if far > .16 else .08), (.015 + far / 2, c, .045 if far > .16 else .032), .035, v.pick(3, 2, 1)))
            out.append(rbox("DASHBOARD DIAL", "gloss", (.012, w - .12, .085 if far > .16 else .060), (.014, c, .045 if far > .16 else .034), .005, 1))
        elif not name and w > VENT * .8:
            out.append(rbox("DASHBOARD VENT", "black", (.010, VENT * .8, .060), (.012, c, -.115), .008, 2))
            out += [rbox("DASHBOARD VENT", "dark", (.012, VENT * .72, .005), (.008, c, -.115 + q), 0, 0) for q in np.linspace(-.020, .020, v.pick(4, 3, 1))]
    return Model(out)


MODULE = Inner("plain_dashboard", "Plain dashboard", make, slot="in_dashboard", takes=("in_instruments", "in_screen"), wide=(1.60, 2.40), deep=(.16, .60), high=(.30, 9.0), asks=("front", "driver_y", "knee", "hand"), weight=0.5)
