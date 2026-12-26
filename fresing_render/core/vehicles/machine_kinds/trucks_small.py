"""The small forklifts with a counterweight (task 0891c): electric on three and on four wheels, diesel or gas. Sizes: ``tasks/0891/REF-trucks-small.md``."""
from __future__ import annotations

import math

from ..machine_frame import Klass, Machine, Mount, Plan
from ..machine_parts._kit import back_of
from ..machine_parts.truck_small import mast_scale


def n(wheelbase, width, top, face, rear, r1, w1, r2, w2):
    return {"wheelbase": wheelbase, "width": width, "top": top, "face": face, "rear": rear, "r1": r1, "w1": w1, "r2": r2, "w2": w2}


E3 = (Klass("1_4", "1.4 t", 1.4, n(1.311, 1.086, 2.055, .342, -1.519, .229, .176, .190, .114), 2), Klass("1_6", "1.6 t", 1.6, n(1.419, 1.086, 2.055, .342, -1.627, .229, .176, .190, .114), 5),
      Klass("1_8", "1.8 t", 1.8, n(1.460, 1.12, 2.055, .355, -1.665, .234, .196, .200, .120), 3), Klass("2", "2 t", 2.0, n(1.500, 1.15, 2.055, .365, -1.710, .234, .200, .205, .125), 3))
E4 = (Klass("1_6", "1.6 t", 1.6, n(1.459, 1.086, 2.055, .342, -1.735, .229, .176, .200, .150), 4), Klass("2", "2 t", 2.0, n(1.547, 1.162, 2.055, .355, -1.830, .234, .200, .205, .155), 4), Klass("2_5", "2.5 t", 2.5, n(1.665, 1.19, 2.18, .42, -1.985, .300, .205, .235, .175), 5),
      Klass("3", "3 t", 3.0, n(1.735, 1.22, 2.20, .44, -2.085, .310, .215, .245, .180), 4), Klass("3_5", "3.5 t", 3.5, n(1.835, 1.27, 2.22, .455, -2.215, .325, .225, .260, .190), 3), Klass("5", "5 t", 5.0, n(2.05, 1.42, 2.36, .53, -2.48, .355, .260, .300, .215), 2))
IC = (Klass("1_6", "1.6 t", 1.6, n(1.60, 1.086, 2.123, .345, -1.965, .240, .185, .225, .165), 2), Klass("2", "2 t", 2.0, n(1.65, 1.152, 2.123, .365, -2.040, .255, .200, .230, .170), 3), Klass("2_5", "2.5 t", 2.5, n(1.865, 1.18, 2.24, .454, -2.21, .337, .215, .290, .185), 5),
      Klass("3", "3 t", 3.0, n(1.905, 1.256, 2.28, .454, -2.27, .337, .235, .290, .195), 4), Klass("3_5", "3.5 t", 3.5, n(1.965, 1.30, 2.32, .465, -2.36, .350, .245, .300, .200), 4), Klass("5", "5 t", 5.0, n(2.16, 1.46, 2.42, .555, -2.68, .405, .275, .345, .230), 2))
OLD = (Klass("1_5", "1.5 t", 1.5, n(1.40, 1.065, 2.08, .385, -1.80, .285, .175, .230, .140), 2), Klass("2", "2 t", 2.0, n(1.48, 1.11, 2.09, .400, -1.90, .295, .180, .235, .145), 3),
       Klass("2_5", "2.5 t", 2.5, n(1.60, 1.15, 2.13, .455, -2.06, .335, .195, .265, .155), 5), Klass("3", "3 t", 3.0, n(1.70, 1.21, 2.16, .475, -2.19, .350, .220, .285, .170), 3))


def plan_of(sizes, e):
    wb = {k.id: k.n["wheelbase"] for k in sizes}

    def plan(g) -> Plan:
        W, r1 = g.width, g.r1
        rear = g.rear + wb[g.id] - g.wheelbase
        floor = .475 + .80 * (r1 - .229)
        if not e:
            floor += .03
        deck = max(floor + (.355 if e else .375), 2 * g.r2 + .345)
        s = mast_scale(g)
        x0 = g.face - back_of(g) - .040 * s - .018 - .135 * s                          # the mast's back
        nose = x0 - .024 - 2 * (.026 * s + .004) - .022                                  # clear of the cylinders behind it
        xs = max(rear + (.70 if e else .74), -.80 - 1.3 * (r1 - .229))
        under = max(.085, .30 * r1) if not e else .085 + .30 * (r1 - .229)
        zt = deck + (.165 if e else .215)
        xg = max(rear + (.30 if e else .36), xs - .66)
        bottle = ((rear + xg) / 2 - .015, 0.0, zt - .025)
        half = W / 2 - .008
        mounts = {"hood": Mount(((rear + xg) / 2, 0.0, zt - .02), (0, 0, 1), W * .28), "back": Mount((rear + .002, 0.0, .62 * deck), (-1, 0, 0), W * .28), "side_l": Mount((xs - .10, half - .01, .72 * deck), (0, 1, 0), .16)}
        solids = [(rear, .10, half, under, deck, False), (xg, -.25, half - .05, deck, g.top, False)]
        if g.drive == "truck_gas":
            solids.append((bottle[0] - .16, bottle[0] + .16, .40, zt, zt + .35, False))
        return Plan(rear, nose, under, floor, deck, (xs, .045), (1.30, W * .94), (0.0, 0.0, r1), W - 2 * g.w1 - .05, g.face, mounts=mounts, bottle=bottle, solids=tuple(solids))
    return plan


def plan_old(g) -> Plan:
    W, r1 = g.width, g.r1
    rear = g.rear + {k.id: k.n["wheelbase"] for k in OLD}[g.id] - g.wheelbase
    floor = 2 * r1 + .035
    deck = max(floor + .33, 2 * g.r2 + .40)
    s = mast_scale(g)
    x0 = g.face - back_of(g) - .040 * s - .018 - .125 * s
    under = .30 * r1
    xj = -g.wheelbase + math.hypot(g.r2, g.w2 / 2) + .095
    xs = max(xj + .23, -.86 - .9 * (r1 - .28))
    zt = deck + .035
    bottle = ((rear + xj) / 2 - .03, 0.0, zt)
    half = W / 2 - .010
    return Plan(rear, x0 - .030, under, floor, deck, (xs, .03), (1.20, W * .8), (0.0, 0.0, r1), W - 2 * g.w1 - .05, g.face, bottle=bottle,
                mounts={"back": Mount((rear + .002, 0.0, .58 * deck), (-1, 0, 0), W * .25), "side_l": Mount((xs - .1, half - .112, .78 * deck), (0, 1, 0), .16)},
                solids=((rear, .08, half, under, deck, False), (xj - .03, -.2, half - .07, deck, g.top, False), (bottle[0] - .16, bottle[0] + .16, .40, zt, zt + .35, False)))


GREEN, BLUE, YELLOW, ORANGE, GREY, RED, OLDYELLOW, OLDBLUE = (dict(scheme="one", c1=c) for c in ("RAL 6018", "RAL 5010", "RAL 1028", "RAL 2004", "RAL 7004", "RAL 3002", "RAL 1006", "RAL 5009"))
PLACES, TOOLS = ("truck_guard", "truck_cab"), ("forks",)
MODULES = (
    Machine("truck_e3", "Electric forklift, three wheels", None, kind=("forklift", "Forklift"), offered=False, sizes=E3, plan=plan_of(E3, True), steers=("rear",), tyres=("solid",),
            has={"body": ("truck_small",), "weight": ("truck_small_covers",), "drive": ("truck_battery",), "run": ("truck_three",), "place": PLACES, "arm": ("truck_mast",), "tool": TOOLS}, usual={"size": "1_6"}, colour="RAL 6018",
            about="The smallest forklift one sits on: it turns on the spot, in halls and at loading docks.", often=3.0,
            starts={"s_e3_16": ("Electric, 1.6 t, three wheels", dict(paint=GREEN, size="1_6", place="truck_guard", arm_height=3.0, tool_long=1.15, things=["beacon"])),
                    "s_e3_20": ("Electric, 2 t, three wheels, high mast", dict(paint=ORANGE, size="2", place="truck_guard", arm_stages="3", arm_height=4.7, tool_long=1.15, tool_guard="yes", things=["beacon", "spot"]))}),
    Machine("truck_e4", "Electric forklift, four wheels", None, kind=("forklift", "Forklift"), offered=False, sizes=E4, plan=plan_of(E4, True), steers=("rear",), tyres=("solid", "air"),
            has={"body": ("truck_small",), "weight": ("truck_small_covers",), "drive": ("truck_battery",), "run": ("truck_four",), "place": PLACES, "arm": ("truck_mast",), "tool": TOOLS}, usual={"size": "2_5"}, colour="RAL 5010",
            about="Quiet and clean, for halls and yards.", often=3.0,
            starts={"s_e4_25": ("Electric, 2.5 t, four wheels", dict(paint=BLUE, size="2_5", place="truck_guard", arm_height=3.2, tool_long=1.15, things=["beacon"])),
                    "s_e4_50": ("Electric, 5 t, closed cab", dict(paint=GREY, size="5", place="truck_cab", tyre="solid", arm_height=3.4, tool_long=1.40, things=["beacon"]))}),
    Machine("truck_ic", "Forklift, diesel or gas", None, kind=("forklift", "Forklift"), offered=False, sizes=IC, plan=plan_of(IC, False), steers=("rear",), tyres=("solid", "air"),
            has={"body": ("truck_small",), "weight": ("truck_small_covers",), "drive": ("truck_diesel", "truck_gas"), "run": ("truck_four",), "place": PLACES, "arm": ("truck_mast",), "tool": TOOLS}, usual={"size": "3"}, colour="RAL 1028",
            about="For yards and halls: strong, fills up in a minute.", often=3.0,
            starts={"s_ic_25g": ("Gas, 2.5 t, open guard", dict(paint=YELLOW, size="2_5", drive="truck_gas", place="truck_guard", tyre="solid", arm_height=3.1, tool_long=1.15, things=["beacon"])),
                    "s_ic_35d": ("Diesel, 3.5 t, closed cab", dict(paint=RED, size="3_5", drive="truck_diesel", place="truck_cab", tyre="air", arm_height=3.3, tool_long=1.20, things=["beacon"]))}),
    Machine("truck_old", "Old gas forklift", None, kind=("forklift", "Forklift"), offered=False, sizes=OLD, plan=plan_old, steers=("rear",), tyres=("solid", "air"),
            has={"body": ("truck_old_body",), "drive": ("truck_old_gas",), "run": ("truck_old_four",), "place": ("truck_old_guard",), "arm": ("truck_old_mast",), "tool": TOOLS}, usual={"size": "2_5"}, colour="RAL 1006",
            about="Forty years old and still at work: square sheet, one cylinder in the middle of the mast, the bottle across the back.", often=1.0,
            starts={"s_old_25": ("Old gas forklift, 2.5 t", dict(paint=OLDYELLOW, dirt=.75, size="2_5", tyre="air", arm_height=3.0, tool_long=1.10, tool_guard="yes")),
                    "s_old_15": ("Old gas forklift, 1.5 t", dict(paint=OLDBLUE, dirt=.7, size="1_5", tyre="solid", arm_height=3.0, tool_long=1.00, things=["beacon"]))}))
