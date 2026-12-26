"""The bus stop with its shelter and the charging mast (task 0888f): props for scale, detailed and light, no Blender.

The road runs along x in front of them (−y). **Bus stop:** 14 m of pavement with a kerb of ``KERB``; the kerb's face lies at ``EDGE``. **Mast:** its foot
stands ``REACH`` behind the middle of its rails, whose lower faces hang ``CONTACT`` above the ground the mast stands on. Sizes:
``tasks/0888/REF-buses.md``, part 3; no make and no real timetable.
"""
from __future__ import annotations

import math

KERB = .15
LONG, DEEP = 14.0, 3.2
EDGE = -DEEP / 2                        # the kerb's face
CONTACT, REACH = 4.50, 2.95
SHELTER = (3.9, 1.45, 2.45)             # long, deep, high over the pavement


def _pavement(n: int) -> list:
    from .surroundings import Box
    s = [Box("concrete", 0.0, EDGE + .075, 0.0, LONG, .15, KERB), Box("concrete", 0.0, .075, 0.0, LONG, DEEP - .15, KERB - .004)]
    if n:
        s.append(Box("line_white", 0.0, EDGE + .52, KERB - .004, LONG, .30, .004))                    # the strip of ribs a blind passenger feels
        s += [Box("line_white", 0.0, EDGE + .52 + (k - 3) * .045, KERB, LONG, .018, .005) for k in range(7)]
        s += [Box("concrete", x, .075, KERB - .004, .012, DEEP - .16, .0015) for x in (k * 1.0 - 6.5 for k in range(14))]
    return s


def bus_stop(detailed: bool = True) -> list:
    from .props_detail import rbox, rounded_path, sweep
    from .surroundings import Box, Tube
    L, D, H = SHELTER
    s, z, back = _pavement(detailed), KERB, DEEP / 2 - .22
    mid, x0, x1, front = back - D / 2, -L / 2, L / 2, back - D
    if not detailed:
        s += [Box("machine_dark", x, y, z, .08, .08, H - .08) for x in (x0 + .04, x1 - .04) for y in (back - .04, front + .25)]
        s += [Box("machine_dark", 0.0, mid, z + H - .10, L + .16, D + .16, .10), Box("glass_clear", 0.0, back - .04, z + .15, L - .16, .012, H - .35), Box("glass_clear", x0 + .04, mid, z + .15, .012, D - .4, H - .35),
              Box("cabinet_grey", x1 - .04, mid, z + .35, .09, D - .4, H - .65), Box("wood", 0.0, back - .35, z + .43, 2.3, .38, .05), Box("machine_dark", -.8, back - .33, z, .05, .3, .43), Box("machine_dark", .8, back - .33, z, .05, .3, .43),
              Tube("galvanized", (-L / 2 - 1.5, EDGE + .75, z), (-L / 2 - 1.5, EDGE + .75, z + 2.75), .038, 8), Box("machine_blue", -L / 2 - 1.5, EDGE + .75, z + 2.25, .46, .04, .46), Tube("machine_dark", (L / 2 + .8, back - .3, z), (L / 2 + .8, back - .3, z + .85), .2, 8)]
        return s
    for x in (x0 + .04, x1 - .04):
        for y in (back - .04, front + .25):
            s += [rbox("machine_dark", x, y, z, .08, .08, H - .10, .008, 2), Box("galvanized", x, y, z, .17, .17, .012)]
            s += [Tube("galvanized", (x + a, y + b, z + .012), (x + a, y + b, z + .026), .010, 6) for a in (-.065, .065) for b in (-.065, .065)]
    s += [rbox("machine_dark", 0.0, mid, z + H - .10, L + .16, D + .16, .10, .02, 3), Box("cabinet_grey", 0.0, mid, z + H - .112, L - .1, D - .1, .012), Box("lamp_head", 0.0, mid, z + H - .13, L - 1.0, .10, .018)]
    for k in range(3):                                                   # the back's panes in their rails
        w = (L - .16) / 3
        x = x0 + .08 + w * (k + .5)
        s += [Box("glass_clear", x, back - .04, z + .17, w - .03, .010, H - .42), Box("machine_dark", x, back - .04, z + .13, w - .004, .035, .04), Box("machine_dark", x, back - .04, z + H - .25, w - .004, .035, .04)]
        s += [Box("line_white", x, back - .047, z + 1.35 + q * .12, w - .10, .002, .03) for q in (0, 1)]
        if k:
            s.append(Box("machine_dark", x - w / 2, back - .04, z + .13, .035, .035, H - .34))
    s += [Box("glass_clear", x0 + .04, mid + .05, z + .17, .010, D - .45, H - .42), Box("machine_dark", x0 + .04, mid + .05, z + .13, .035, D - .4, .04), Box("machine_dark", x0 + .04, mid + .05, z + H - .25, .035, D - .4, .04)]
    s += [rbox("cabinet_grey", x1 - .04, mid + .05, z + .32, .13, D - .38, H - .58, .02, 2), Box("line_white", x1 - .108, mid + .05, z + .42, .004, D - .52, H - .78), Box("machine_blue", x1 - .111, mid + .05, z + .42, .003, D - .52, .55)]       # the lit case, an empty poster
    for i in range(5):                                                   # the bench
        s.append(rbox("wood", 0.0, back - .20 - i * .082, z + .445, 2.3, .070, .035, .008, 2))
    s += [q for x in (-.85, .85) for q in (Box("machine_dark", x, back - .36, z + .40, .05, .42, .045), Box("machine_dark", x, back - .33, z, .05, .08, .40), Box("galvanized", x, back - .33, z, .14, .18, .010))]
    px, py = -L / 2 - 1.5, EDGE + .75                                    # the pole with the stop's sign, its timetable
    s += [Tube("galvanized", (px, py, z), (px, py, z + 2.75), .038, 20), Tube("galvanized", (px, py, z), (px, py, z + .02), .09, 20), Tube("galvanized", (px, py, z + 2.75), (px, py, z + 2.765), .042, 20)]
    s += [rbox("machine_blue", px, py, z + 2.24, .47, .055, .47, .02, 3), rbox("line_white", px, py, z + 2.29, .36, .060, .36, .012, 2)]
    s += [Box("machine_dark", px, py, z + 2.38, .24, .064, .15), Box("line_white", px, py, z + 2.445, .20, .066, .06), *(Tube("machine_dark", (px + q, py - .034, z + 2.375), (px + q, py + .034, z + 2.375), .025, 14) for q in (-.07, .07))]      # a little bus
    s += [rbox("cabinet_grey", px, py - .02, z + 1.15, .34, .06, .52, .012, 2), Box("line_white", px, py - .052, z + 1.19, .28, .004, .44), *(Box("machine_dark", px, py - .055, z + 1.24 + k * .05, .22, .002, .008) for k in range(7))]
    bx, by = L / 2 + .8, back - .3                                       # a bin
    s += [Tube("machine_dark", (bx, by, z + .06), (bx, by, z + .80), .20, 28), Tube("machine_dark", (bx, by, z), (bx, by, z + .06), .13, 20), Tube("galvanized", (bx, by, z + .80), (bx, by, z + .85), .205, 28), Tube("rubber", (bx, by, z + .85), (bx, by, z + .853), .12, 20)]
    s.append(sweep("galvanized", rounded_path([(L / 2 + 2.0, py, z), (L / 2 + 2.0, py, z + .95), (L / 2 + 3.2, py, z + .95), (L / 2 + 3.2, py, z)], .12, 5), .024, 12, True))      # a rail to lean on
    s.append(Tube("galvanized", (L / 2 + 2.0, py, z + .50), (L / 2 + 3.2, py, z + .50), .016, 10))
    return s


def charging_mast(detailed: bool = True) -> list:
    """Two contact rails along the bus's length and one across under a hood, on an arm over the road."""
    from .props_detail import rbox, rounded_path, sweep
    from .surroundings import Box, Tube
    z, y = CONTACT, -REACH / 2                                           # the prop's middle lies between foot and rails
    foot = REACH / 2
    s = [Box("concrete", 0.0, foot, 0.0, .95, .80, .10)]
    if not detailed:
        s += [Box("cabinet_grey", 0.0, foot, .10, .34, .34, 5.25), Box("cabinet_grey", 0.0, (foot + y) / 2, 5.12, .24, REACH + .3, .23), Box("machine_dark", 0.0, y, z + .20, 1.60, 1.24, .10), Box("machine_body", .62, foot + .02, .10, .55, .50, 1.65)]
        s += [Box("aluminium", 0.0, y + q, z, 1.30, .05, .10) for q in (-.42, -.14, .14, .42)] + [Box("machine_dark", 0.0, y, z + .30, .16, .16, .85)]
        return s
    s += [rbox("cabinet_grey", 0.0, foot, .125, .34, .34, 5.22, .05, 5), Box("galvanized", 0.0, foot, .10, .60, .56, .025)]
    s += [Tube("galvanized", (a, foot + b, .125), (a, foot + b, .17), .018, 6) for a in (-.25, .25) for b in (-.23, 0.0, .23)]
    s += [rbox("cabinet_grey", 0.0, (foot + y) / 2, 5.12, .24, REACH + .30, .23, .03, 3), rbox("cabinet_grey", 0.0, foot - .42, 4.90, .08, .55, .24, .01, 1)]
    s.append(rbox("machine_dark", 0.0, y, z + .22, 1.62, 1.26, .08, .03, 3))                            # the hood, its skirts lead the arm in
    s += [Box("machine_dark", 0.0, y + q, z + .06, 1.56, .03, .18) for q in (-.60, .60)]
    for q in (-.42, -.14, .14, .42):                                     # the rails on their insulators
        s.append(sweep("aluminium", rounded_path([(-.72, y + q, z + .14), (-.58, y + q, z + .025), (.58, y + q, z + .025), (.72, y + q, z + .14)], .10, 5), .025, 12, True))
        s += [Tube("bottle_red", (x, y + q, z + .045), (x, y + q, z + .22), .028, 14) for x in (-.38, .38)]
        s += [Tube("bottle_red", (x, y + q, z + .09 + k * .045), (x, y + q, z + .10 + k * .045), .046, 14) for x in (-.38, .38) for k in range(3)]
    s += [Tube("machine_dark", (a, y + b, z + .30), (a, y + b, 5.13), .035, 14) for a in (-.09, .09) for b in (-.14, .14)]
    for k, dx in enumerate((-.05, 0.0, .05)):                            # the leads from the arm's end down to the hood
        s.append(sweep("rubber", rounded_path([(dx, y + .55, 5.12), (dx, y + .55, 4.98 - k * .02), (dx * 5, y + .25, z + .45), (dx * 5, y + .25, z + .30)], .08, 5), .022, 10, True))
    s += [Tube("lamp_head", (.19, foot - .1, 3.2), (.19, foot - .1, 3.32), .05, 16), Tube("bottle_red", (.19, foot - .1, 3.32), (.19, foot - .1, 3.40), .045, 16)]
    s += [rbox("machine_body", .62, foot + .02, .10, .56, .52, 1.66, .02, 3), Box("machine_dark", .62, foot - .243, .22, .48, .006, 1.42), rbox("machine_body", .62, foot - .249, .24, .46, .012, 1.38, .006, 2)]
    s += [Box("machine_dark", .62, foot - .258, 1.30, .26, .006, .16), Tube("cabinet_red", (.78, foot - .25, 1.12), (.78, foot - .285, 1.12), .028, 18), Tube("rail_yellow", (.78, foot - .25, 1.12), (.78, foot - .262, 1.12), .042, 18)]
    s += [Box("machine_dark", .62, foot - .258, .34 + k * .035, .30, .006, .014) for k in range(7)]
    return s


SHAPES = {"BUS_STOP": bus_stop, "CHARGING_MAST": charging_mast}
