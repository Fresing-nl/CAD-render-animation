"""Boom lifts, the ones that lift people on an arm (task 0891d): bent ones, straight ones, and how they were about 1990. Sizes: ``tasks/0891/REF-boom-lifts.md``;
what is where on each: ``machine_parts/lift_turntable.LOOKS``."""
from __future__ import annotations

import math

from ..machine_frame import Klass, Machine, Mount, Plan
from ..machine_parts.lift_turntable import LOOKS, TURNS, Stood, boxes, link_of


def n(look, r, w, height, reach) -> dict:
    s = LOOKS[look]
    return {"wheelbase": s.wb, "width": s.wide, "top": s.top, "r1": r, "w1": w, "r2": r, "w2": w, "lift": height, "reach": reach}


BENT = (Klass("11", "11 m, electric, narrow", 3.7, n("bent_11", .28, .23, 10.0, 5.57), 3), Klass("14", "14 m", 6.1, n("bent_14", .428, .31, 13.86, 7.52), 4), Klass("18", "18 m", 10.1, n("bent_18", .47, .36, 18.87, 12.42), 2))
STRAIGHT = (Klass("14", "14 m", 7.0, n("straight_14", .428, .31, 13.56, 11.02), 2), Klass("20", "20 m", 11.4, n("straight_20", .47, .36, 19.81, 16.51), 4), Klass("26", "26 m", 17.5, n("straight_26", .50, .40, 25.8, 22.71), 2),
            Klass("40", "40 m", 20.7, n("straight_40", .58, .45, 38.1, 24.38), 1))
OLD = (Klass("12", "12 m", 5.3, n("old_12", .43, .32, 12.19, 9.67), 1),)


def four_steer(wheelbase, y) -> float:
    """How far one with four steered wheels turns them: the inner ones no more than 45 degrees."""
    f = wheelbase / 2
    return min(TURNS["all"], math.floor(2 * math.degrees(math.atan2(f, f + y))) / 2)


def plan_of(kind):
    """The places of one kind, all taken from its row of ``LOOKS``."""
    def plan(g) -> Plan:
        P = Stood(f"{kind}_{g.id}", g.wheelbase, g.width, g.top)
        s = P.s
        ring = (round(P.x(s.ring), 4), 0.0, s.zr)
        xs, x0, x1 = [P.x(q[0]) for q in s.hood], P.under(s.chassis[0]), P.under(s.chassis[1])
        rear, deck, W = min([*xs, P.x(s.weight[0])]), max(P.z(q[1]) for q in s.hood), P.y(max(q[1] for q in s.plan))
        lo, hi = P.y(s.slot[0]), P.y(s.slot[1])
        r = g.tyre_r
        mounts = {"hood": Mount((round(rear + .55, 3), round(-(W - lo) / 2, 3), round(deck - .03, 3)), (0, 0, 1), .12), "back": Mount((round(rear, 3), 0.0, round((s.zr + deck) / 2, 3)), (-1, 0, 0), .20)}
        solids = [(x0, x1, P.y(s.chassis[2]) * .96, s.chassis[3], s.chassis[4], False), (-g.wheelbase - r, -g.wheelbase + r, g.width / 2, 0.0, 2 * r - .04, False), (-r, r, g.width / 2, 0.0, 2 * r - .04, False),
                  *((a, b, h, s.zr, z, True) for a, b, h, z in boxes(P))]
        return Plan(round(rear, 4), round(max(r, x1), 4), s.chassis[3], s.zr, round(deck, 4), arm=(round(P.x(s.pivot[0]), 4), 0.0, round(P.z(s.pivot[1]), 4)), arm_wide=round(hi - lo, 3), ring=ring, mounts=mounts,
                    look=P.name, solids=tuple(solids), link=link_of(P.name), angle={"all": four_steer(g.wheelbase, (g.width - g.tyre_w) / 2)})
    return plan


def paint(boom, hood, frame="", wheels="", **more):
    """Arms and basket in one colour, the hoods in another, the chassis and the rims in theirs."""
    return {"scheme": "cab", "c1": boom, "c2": hood, **({"frame": frame} if frame else {}), **({"wheels": wheels} if wheels else {}), **more}


HAS = {"body": ("lift_house",), "run": ("lift_four",)}
STEERS = ("rear", "all", "crab")
MODULES = (
    Machine("boom_lift_bent", "Boom lift, bent", None, kind=("boom_lift", "Boom lift"), sizes=BENT, plan=plan_of("bent"), steers=STEERS, tyres=("foam", "solid"), gives=("turns",), has={**HAS, "arm": ("lift_bent",)}, usual={"size": "14", "things": ()}, colour="RAL 5012", often=2.0,
            about="It lifts people up and over things: arms that fold, a boom that slides out, a basket that stays level.",
            starts={"bent_11m": ("Bent, 11 m, electric and narrow", dict(size="11", tyre="solid", paint=paint("RAL 5015", "RAL 7044", "RAL 5015", "RAL 7044"))),
                    "bent_14m": ("Bent, 14 m", dict(size="14", paint=paint("RAL 2009", "RAL 9002", "RAL 7021", "RAL 9002"))),
                    "bent_18m": ("Bent, 18 m", dict(size="18", paint=paint("RAL 3020", "RAL 7035", "RAL 7021", "RAL 7035")))}),
    Machine("boom_lift_straight", "Boom lift, straight", None, kind=("boom_lift", "Boom lift"), sizes=STRAIGHT, plan=plan_of("straight"), steers=STEERS, tyres=("foam",), gives=("turns",), has={**HAS, "run": ("lift_four", "lift_wide"), "arm": ("lift_straight",)}, usual={"size": "20", "things": ()}, colour="RAL 1007", often=2.0,
            about="It reaches farthest out: one long boom that slides out, a jib and a basket that stays level.",
            starts={"straight_20m": ("Straight, 20 m", dict(size="20", paint=paint("RAL 1007", "RAL 7016", "RAL 7021", "RAL 1007"))),
                    "straight_40m": ("Straight, 40 m", dict(size="40", steer="all", paint=paint("RAL 5010", "RAL 7035", "RAL 7021", "RAL 9002")))}),
    Machine("boom_lift_old", "Boom lift, about 1990", None, kind=("boom_lift", "Boom lift"), sizes=OLD, plan=plan_of("old"), steers=("rear",), tyres=("air", "foam"), gives=("turns",), has={**HAS, "arm": ("lift_straight",)}, usual={"size": "12", "things": ()}, colour="RAL 2002", often=.6,
            about="An older one: square hoods, a plain square boom, no jib.",
            starts={"boom_old_12m": ("About 1990, 12 m", dict(size="12", paint=paint("RAL 1013", "RAL 1005", "RAL 7022", "RAL 9002", wear="faded")))}))
