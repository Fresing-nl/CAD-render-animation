"""What stands before the engine and what cleans its exhaust (task 0896a): radiator, charge-air cooler, condenser, the shroud with its ring round the
fan, the hoses to the engine; the exhaust's treatment as a box of its own (on a truck it hangs on the frame: ``chassis/on_frame.py``).

In the engine's coordinates. ``ports`` = where the engine's pipes end: ((name, x, y, z), …) (``truck_drive.ports``); ``cooler_z`` = from where to
where it reaches, ``cooler_x`` = how far forward it stands at least.
"""
from __future__ import annotations

import numpy as np

from .. import lines
from ..chassis import _steel as S
from ..chassis._steel import rbox
from ..kit import rounded, tube
from ..truck_frame import Shape
from . import _draw as D


def core(b, name, mat, x, w, h, zc, t, rows):
    """A cooler: its core with the fins one sees, a frame, the tanks at its ends."""
    b.add(rbox(name, mat, (t, w, h), (x, 0, zc), 0, 0))
    if not b.c:
        return
    for f in (1, -1):                                                 # flat tubes with a shadow between them, on both faces
        for z in np.linspace(zc - h / 2 + h / rows / 2, zc + h / 2 - h / rows / 2, rows):
            b.add(rbox(name + " TUBE", mat, (.004, w - .01, h / rows * .42), (x + f * (t / 2 + .001), 0, float(z)), 0, 0))


def cooling(v):
    b = D.Drive(v)
    b.tilt = 0
    c, P = b.c, {q[0]: np.array(q[1:], float) for q in v.ports}
    fan, r, W = P["fan"], v.fan_r, v.cooler_w
    H, zc = v.cooler_z[1] - v.cooler_z[0], (v.cooler_z[0] + v.cooler_z[1]) / 2
    compact = v._got.get("compact", False)
    xr = v.cooler_x if compact else max(fan[0] + .185, v.cooler_x)
    xc = xr + (.050 if compact else .085)
    if not v.near:
        b.add(rbox("RADIATOR", "black", (.13, W, H), (xr + .03, 0, zc), 0, 0))
        return b.done()
    if v.under and not c:                                             # Normal, under a closed cab: what shows through the grille and from below
        b.add(rbox("RADIATOR", "black", (.055, W, H), (xr, 0, zc), 0, 0), rbox("CHARGE AIR COOLER", "alu", (.048, W - .10, H - .16), (xc, 0, zc), 0, 0), rbox("CONDENSER", "black", (.018, W - .16, H * .62), (xc + .048, 0, zc - H * .06), 0, 0),
              rbox("COOLER FRAME", "chassis", (.13, W - .04, .030), (xr + .03, 0, zc - H / 2 + .012), 0, 0), S.turned("FAN SHROUD", "fan", [(r + .02, 0), (r + .02, xr - fan[0] - .03), (.05, xr - fan[0] - .03)], (fan[0], 0, fan[2]), (9, 0, fan[2]), 10))
        return b.done()
    n = 48 if c else 14
    # the shroud: a ring close round the blades, a hood that widens to the radiator
    ring = S.ring(r + .030, r + .030, 2, n, 0, fan[2])
    box = lambda g: S.ring(W / 2 - .03 - g, H / 2 - .02 - g, 9.0, n, 0, zc)                            # noqa: E731
    if compact:
        # Short bonnet. Keep the annular clearance at the blades and turn
        # out to the radiator flange after the blade tips.
        b.add(S.loft("FAN SHROUD", "fan", [(fan[0]-.018, ring), (fan[0]+.083, ring),
                    (xr-.024, box(0)), (xr-.024, box(.006)), (fan[0]+.078, ring*.984+[0, fan[2]*.016]),
                    (fan[0]-.018, ring*.984+[0, fan[2]*.016]), (fan[0]-.018, ring)], "x", 40, caps=False))
    else:
        b.add(S.loft("FAN SHROUD", "fan", [(fan[0] - .018, ring), (fan[0] + .076, ring), (fan[0] + .096, ring + (box(.05) - ring) * .45), (xr - .060, box(.02)), (xr - .032, box(0)), (xr - .032, box(.006)), (xr - .056, box(.026)), (fan[0] + .091, ring + (box(.055) - ring) * .42), (fan[0] + .072, ring + (np.array([0, fan[2]]) - ring) * .016), (fan[0] - .018, ring + (np.array([0, fan[2]]) - ring) * .016), (fan[0] - .018, ring)], "x", 40, caps=False))
    if c:
        b.add(S.turned("FAN SHROUD RING", "chrome", [(r + .028, 0), (r + .036, 0), (r + .036, .012), (r + .028, .012)], (fan[0] - .024, 0, fan[2]), (9, 0, fan[2]), n))
    core(b, "RADIATOR", "black", xr, W - .10, H - .09, zc, .040 if compact else .055, 46)
    for s in (1, -1):                                                 # plastic tanks at the sides, crimped on
        b.add(rbox("RADIATOR TANK", "black", (.046 if compact else .075, .055, H - .05), (xr, s * (W / 2 - .030), zc), .014, 2 if c else 0))
        b.add(rbox("COOLER FRAME", "chassis", (.104 if compact else .17, .010, .055), (xr + (.024 if compact else .045), s * (W / 2 + .003), zc - H / 2 + .10), .002, 1), rbox("COOLER FRAME", "chassis", (.104 if compact else .17, .010, .055), (xr + (.024 if compact else .045), s * (W / 2 + .003), zc + H / 2 - .10), .002, 1))
        b.add(rbox("CHARGE AIR COOLER TANK", "cast_alu", (.044 if compact else .070, .075, H - .16), (xc, s * (W / 2 - .040), zc), .022, 2 if c else 0))
        if c:
            b.add(*[rbox("RADIATOR TANK RIB", "black", (.049 if compact else .080, .060, .006), (xr, s * (W / 2 - .030), z), 0, 0) for z in np.linspace(zc - H / 2 + .07, zc + H / 2 - .07, 9)],
                  *[rbox("CHARGE AIR COOLER RIB", "cast_alu", (.048 if compact else .076, .080, .006), (xc, s * (W / 2 - .040), z), .002, 1) for z in np.linspace(zc - H / 2 + .16, zc + H / 2 - .16, 5)],
                  S.turned("COOLER MOUNT", "rubber", [(0, 0), (.032, 0), (.036, .008), (.036, .026), (.032, .034), (0, .034)], (xr, s * W * .32, zc - H / 2 + .012), (xr, s * W * .32, -9), 14))
    if "charge_in" not in P:                                          # an electric truck: a second radiator for the batteries instead
        xc = xr + .070
    core(b, "CHARGE AIR COOLER" if "charge_in" in P else "RADIATOR", "alu", xc, W - .15, H - .16, zc, .034 if compact else .048, 34)
    if not compact:
        b.add(rbox("CONDENSER", "black", (.018, W - .16, H * .62), (xc + .048, 0, zc - H * .06), .003, 1))
        if c:
            b.add(*[tube("CONDENSER TUBE", "alu", [(xc + .058, -W / 2 + .09, z), (xc + .058, W / 2 - .09, z)], .0032, 4) for z in np.linspace(zc - H * .35, zc + H * .23, round(H * .58 / .0115))],
                  tube("AIR CONDITIONING PIPE", "alu", [(xc + .055, W / 2 - .085, zc + H * .20), (xc + .03, W / 2 - .02, zc + H * .22), (xr - .01, max(W / 2 + .010, r + .057), zc + H * .22), (fan[0] + .02, max(W / 2 + .010, r + .057), zc + H / 2 - .05)], .008, 8, spline=4),
                  S.turned("DRYER", "black", [(0, 0), (.028, 0), (.032, .006), (.032, .17), (.026, .18), (0, .18)], (xc + .055, W / 2 - .062, zc - H * .34), (xc + .055, W / 2 - .062, 9), 16))
    top = zc + H / 2
    low_elbow = v._got.get("low_elbow", False)
    around_fan = low_elbow or (v.full and "charge_in" in P)
    b.add(rbox("COOLER FRAME", "chassis", (.11, W - .04, .022), (xr + .02, 0, top - .012), .004, 1), rbox("COOLER FRAME", "chassis", (.10 if compact else .13, W - .04, .030), (xr + (.02 if compact else .03), 0, zc - H / 2 + .012), .005, 1))
    if not v.under:                                                   # the tank with the cooling water above it, half see-through
        b.add(rbox("WATER TANK", "plate_white", (.13, .44, .15), (xr - .02, -.10, top + .095), .035, 3 if c else 1), S.turned("WATER TANK CAP", "black", [(0, 0), (.032, 0), (.034, .004), (.034, .024), (0, .028)], (xr - .02, -.24, top + .165), (xr - .02, -.24, 9), 16))
        if c:
            b.add(rbox("TANK BRACKET", "chassis", (.120, .40, .006), (xr - .02, -.10, top + .019), .002, 1), *[rbox("TANK BRACKET", "chassis", (.100, .035, .024), (xr - .01, y, top + .006), .003, 1) for y in (.05, -.25)], *[S.strap("TANK STRAP", "rubber", rounded([(xr - .087, top + .018), (xr + .047, top + .018), (xr + .047, top + .172), (xr - .087, top + .172)], .036, 5), y, .022, .003, "y") for y in (.03, -.19)])
            if v.full:
                # The charge cooler has two cast elbows running outboard to
                # meet the sleeves. The moulded water bends stay on the
                # outside of the fan ring even on the short electric unit.
                for sign in (-1, 1):
                    y = sign*W*.32
                    # Rubber bobbin on a folded saddle. The tube runs 142 mm
                    # below the core. Its upper face is 100 mm below the core.
                    b.add(rbox("COOLER SADDLE", "chassis", (.20, .09, .012), (xr-.05, y, zc-H/2-.028), .003, 1),
                          rbox("COOLER SADDLE WEB", "chassis", (.16, .008, .076), (xr-.035, y, zc-H/2-.072), .002, 1),
                          S.bolts("COOLER STUD", "zinc", [(xr, y, zc-H/2-.034)], (0, 0, -1), .019, .014))
                for route in lines.cooling(v).lines.values():
                    b.add(route.draw(14))
                    for a, end in ((route.points[0], route.points[1]), (route.points[-1], route.points[-2])):
                        u = np.array(lines.unit(a, end))
                        radius = route.diameter/2
                        if route.kind == "charge air":
                            b.add(tube("CHARGE AIR HOSE", "mark_blue", [a, a+.056*u], radius+.003, 14))
                            radius += .003
                        D.clamp(b, a+.012*u, u, radius)
                    if route.kind == "charge air":
                        x, y, z = route.points[-1]
                        b.add(S.turned("CHARGE AIR COOLER TANK", "cast_alu",
                                       [(0, 0), (.050, 0), (.053, .012), (.053, abs(y)-W/2+.03), (0, abs(y)-W/2+.03)],
                                       (x, y, z), (x, 0, z), 16))
                return b.done()
            if around_fan:
                # Even the higher tank can send this hose through the blades.
                # Follow the outer rim, then turn in behind the rotating blades.
                path = [(xr-.05, -.27, top+.03), (xr-.07, -.345, top+.018),
                        (xr-.10, -.360, top-.015), (fan[0]-.065, -.356, fan[2]+.19),
                        tuple(P["water_out"] + [.020, 0, .050])]
            else:
                path = [(xr - .05, -.27, top + .03), (xr - .09, -.29, top - .02), (xr - .12, -.31, top - .10), tuple(P["water_out"] + [.05, -.06, .02])]
            D.pipe(b, "WATER HOSE", "rubber", path, .012, 9, 4)
    # the hoses: water above and below on the right, charge air in silicone sleeves
    n1 = lambda *q: [tuple(float(i) for i in a) for a in q]                                            # noqa: E731
    y1 = W / 2 - .030
    if "charge_in" not in P:                                          # the small fan of an electric truck: both pass beside it
        for a, z in ((P["water_out"], top - .14), (P["water_in"], zc - H / 2 + .20)):
            e = np.array([xr - .030, -y1 + .035, z])
            D.pipe(b, "WATER HOSE", "rubber", n1(a, a + [.05, -.02, 0], [(a[0] + e[0]) / 2, -.268, a[2] * .6 + z * .4], [e[0] - .06, -.272, z], e), .024, 14, 5, True)
    elif "water_out" in P and not v.under:
        a, e = P["water_out"], np.array([xr - .030, -y1, top - .12])
        if compact:
            path = n1(a, a + [.018, -.090, .016], [fan[0]-.028, -.370, fan[2]+.16],
                      [xr-.082, -.384, e[2]], e)
        elif around_fan:
            path = n1(a, a + [.020, 0, .050], [fan[0]-.075, -.295, fan[2]+.15],
                      [fan[0], -.377, fan[2]+.105], [xr-.095, -.378, e[2]+.025],
                      [xr-.046, -.355, e[2]], e)
        else:
            path = n1(a, a + [.020, 0, .050], [fan[0] - .080, -.24, fan[2] + r - .01], [fan[0] + .03, -.23, fan[2] + r + .065], e + [-.09, .03, .02], e)
        D.pipe(b, "WATER HOSE", "rubber", path, .024, 14, 5, True)
    if "water_in" in P and "charge_in" in P:
        a, e = P["water_in"], np.array([xr - .030, -y1, zc - H / 2 + .13])
        # The longer elbow ends closer to the fan. Turn back at once.
        # Stay outside both the blade tips and their ring until past the rotor.
        side = -max(W / 2 + .040, r + .067) if around_fan else None
        bend = [-.025, -.045, -.05] if around_fan and fan[0] - a[0] < .060 else [.012, -.010, -.05]
        path = n1(a, a + bend,
                  [fan[0] - .085, side or -W / 2 + .035, min(a[2] - .15, fan[2] - r + .02)],
                  [(fan[0] + xr) / 2, side or -W / 2 + .022, e[2] + .01], e)
        if compact:
            path = n1(a, a + [-.025, -.064, -.061], [fan[0]-.024, side, e[2]+.036],
                      [fan[0]+.046, side, e[2]], e)
        D.pipe(b, "WATER HOSE", "rubber", path, .030, 14, 5, True)
    if not v.under:
        for k, s, z in (("charge_in", 1, .30), ("charge_out", -1, .30)) if "charge_in" in P else ():
            a, e = P[k], np.array([xc - .02, s * (W / 2 - .042), zc + H * z])
            rr = .044 if v.fan_r < .37 else .048
            y = s * (W / 2 + .050)
            D.pipe(b, "CHARGE AIR HOSE", "mark_blue", n1(a + [-.015, 0, 0], a + [.050, 0, .0]), rr + .003, 14, 0, True)
            if compact:
                path = n1(a + [.045, 0, 0], [a[0]+.118, y, (a[2]+e[2])/2], [xc-.055, y, e[2]])
                D.pipe(b, "CHARGE AIR PIPE", "cast_alu", path, rr, 16, 5)
            else:
                D.pipe(b, "CHARGE AIR PIPE", "cast_alu", n1(a + [.045, 0, 0], a + [.10, (y - a[1]) * .8, 0], [max(a[0] + .15, fan[0] + .02), y, (a[2] + e[2]) / 2 + .02], [xr - .06, y, e[2] + .01], [xc - .055, y, e[2]]), rr, 16, 6)
            D.pipe(b, "CHARGE AIR HOSE", "mark_blue", n1([xc - .075, y, e[2]], [xc - .025, y - s * .006, e[2]]), rr + .003, 14, 0, True)
            b.add(rbox("CHARGE AIR COOLER TANK", "cast_alu", (.055, .085, .115), (xc - .012, s * (W / 2 - .010), e[2]), .022, 2 if c else 0))
    return b.done()


def treatment(v):
    """Oxidation, soot filter and the catalyst for the urea in one insulated box: two drums, a frame, the dosing unit, probes, bands."""
    b = D.Drive(v)
    b.tilt = 0
    c, near = b.c, b.near
    if not near:
        b.add(rbox("EXHAUST TREATMENT", "stainless", (.72, .62, .60), (0, 0, 0), .02, 1))
        return b.done()
    n = 36 if c else 14
    for z, r in ((.150, .150), (-.155, .140)):
        b.add(S.turned("EXHAUST DRUM", "stainless", [(0, 0), (r * .72, .0), (r * .96, .012), (r, .034), (r, .20), (r + .008, .206), (r + .008, .224), (r, .230), (r, .48), (r + .008, .486), (r + .008, .504), (r, .510), (r, .666), (r * .96, .688), (r * .72, .70), (0, .70)], (.35, .11, z), (-9, .11, z), n))
        if c:
            for x in (.236, -.044):
                b.add(rbox("EXHAUST DRUM CLAMP", "zinc", (.022, .03, .022), (x + -.0, .11 + r * .75, z + r * .75), .004, 1), S.bolts("EXHAUST DRUM BOLT", "steel", [(x, .11 + r * .75, z + r * .75 + .010)], (0, .4, .9), .013, .010))
    b.add(rbox("HEAT SHIELD", "alu", (.56, .012, .56), (0, .278, 0), .004, 1), *[rbox("TREATMENT FRAME", "chassis", (.05, .54, .030), (x, .02, z), .006, 1) for x in (.27, -.27) for z in (.315, -.315)], *[rbox("TREATMENT FRAME", "chassis", (.05, .014, .64), (x, -.25, 0), .004, 1) for x in (.27, -.27)])
    D.pipe(b, "EXHAUST PIPE", "hot", [(.40, -.16, .25), (.41, -.14, .20), (.40, -.06, .152), (.33, .08, .150)], .058, 18, 6)
    D.pipe(b, "EXHAUST PIPE", "stainless", [(-.33, .10, .150), (-.42, .09, .12), (-.44, .08, 0), (-.42, .09, -.13), (-.33, .11, -.155)], .066, 18, 6)
    D.pipe(b, "EXHAUST PIPE", "stainless", [(.33, .09, -.160), (.40, .10, -.19), (.42, .11, -.28), (.42, .12, -.40)], .056, 18, 6)
    if c:
        b.add(*[rbox("HEAT SHIELD RIB", "alu", (.50, .010, .014), (0, .285, z), .004, 1) for z in np.linspace(-.22, .22, 6)], S.bolts("HEAT SHIELD BOLT", "steel", [(x, .284, z) for x in (-.26, .26) for z in (-.26, .26)], (0, 1, 0), .013, .008),
              rbox("DOSING UNIT", "black", (.10, .07, .09), (-.44, .0, .06), .012, 2), S.turned("DOSING UNIT", "alu", [(0, 0), (.026, 0), (.026, .05), (0, .05)], (-.44, .08, .035), (-.44, 9, 0), 14), rbox("CONTROL UNIT", "black", (.19, .035, .13), (0, -.272, .16), .006, 1),
              *[S.turned("PROBE", "zinc", [(0, 0), (.011, 0), (.011, .018), (.007, .020), (.007, .055), (0, .055)], (x, .11, z), (x, .11 - .3, z + .9), 8) for x, z in ((.17, .296), (-.10, .296), (.10, -.018), (-.17, -.018))])
        D.plug(b, (-.05, -.29, .16), (0, -1, 0)), D.plug(b, (.05, -.29, .16), (0, -1, 0))
        for x, z in ((.17, .345), (-.10, .345)):
            D.loom(b, [(x, .095, z), (x - .02, .02, z + .03), (x * .6, -.12, z + .02), (x * .4, -.24, .30), (x * .3, -.275, .235)], .005)
        D.loom(b, [(-.45, -.03, .07), (-.44, -.12, .10), (-.34, -.22, .13), (-.12, -.285, .14)], .006), D.pipe(b, "UREA HOSE", "black", [(-.47, -.03, .04), (-.47, -.12, .02), (-.40, -.24, -.06), (-.36, -.27, -.20)], .007, 8, 4)
    return b.done()


MODULES = (Shape("cooling", "Coolers", cooling, version=2, full=True, asks=("low_elbow", "ports", "fan_r", "cooler_w", "cooler_z", "cooler_x", "under", "condition")), Shape("treatment", "Exhaust treatment", treatment, asks=("condition",)))
