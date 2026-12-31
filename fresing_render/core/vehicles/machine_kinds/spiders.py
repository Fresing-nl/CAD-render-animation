"""Spider lifts on tracks and lifts on a trailer (task 0891d). Sizes: ``tasks/0891/REF-spiders.md``; what is where on each: the rows in ``machine_parts/spider.py`` and ``trailer_lift.py``."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan
from ..machine_parts import spider, trailer_lift  # noqa: F401  (they bring their rows)
from ..machine_parts.lift_turntable import LOOKS, Stood
from .boom_lifts import paint


def n(look, r1, w1, r2, w2, height) -> dict:
    s = LOOKS[look]
    return {"wheelbase": s.wb, "width": s.wide, "top": s.top, "r1": r1, "w1": w1, "r2": r2, "w2": w2, "lift": height, "reach": s.out_most}


SPIDERS = (Klass("17", "17 m, narrow", 2.1, n("spider_17", .19, .19, .19, .19, 14.9), 3), Klass("23", "23 m", 3.0, n("spider_23", .22, .22, .22, .22, 21.0), 3), Klass("30", "30 m", 4.2, n("spider_30", .25, .28, .25, .28, 28.0), 1))
TRAILERS = (Klass("12", "12 m", 1.4, n("trailer_12", .15, .07, .32, .19, 10.4), 2), Klass("15", "15 m", 2.1, n("trailer_15", .16, .075, .353, .225, 15.1), 3))


def plan_of(kind):
    def plan(g) -> Plan:
        P = Stood(f"{kind}_{g.id}", g.wheelbase, g.width, g.top)
        s = P.s
        ring = (round(P.x(s.ring), 4), 0.0, s.zr)
        A = (P.x(s.arms["A"][0]), P.z(s.arms["A"][1]))
        xs, half = [P.x(q[0]) for q in s.hood], P.y(s.plan[0][1])
        z0, z1 = P.z(s.hood[0][1]), max(P.z(q[1]) for q in s.hood)
        rows = tuple((P.x(a), P.x(b), P.y(h), 0.0 if kind == "spider" else .30, z, False) for a, b, h, z in s.under)
        k = s.legs["x"]
        dx = g.wheelbase - s.wb
        nose = .19 if kind == "spider" else -g.wheelbase + 4.42 * g.wheelbase / trailer_lift.PX
        rear = k[1] - dx - .20
        mounts = {"hood": Mount((round(xs[0] + .30, 3), round((half + s.slot[1]) / 2 - .03, 3), round(z1 - .012, 3)), (0, 0, 1), .06), "back": Mount((round(xs[0], 3), round((half + s.slot[1]) / 2, 3), round((z0 + z1) / 2 - .03, 3)), (-1, 0, 0), .06)}
        return Plan(round(rear, 4), round(nose, 4), .16 if kind == "spider" else .25, s.zr, round(z1, 4), arm=(round(A[0], 4), 0.0, round(A[1], 4)), arm_wide=round(2 * s.slot[1], 3), ring=ring, mounts=mounts, look=P.name,
                    legs=((k[0] - .15, k[0] + .15), (k[1] - dx - .15, k[1] - dx + .15)), leg_z=s.legs["z"], solids=(*rows, (min(xs), max(xs), half, s.zr, z1, True)))
    return plan


HAS = {"arm": ("fold_arm",), "legs": ("fold_legs",)}
MODULES = (
    Machine("spider", "Spider lift on tracks", None, kind=("boom_lift", "Boom lift"), sizes=SPIDERS, plan=plan_of("spider"), steers=("skid",), tyres=("solid",), gives=("turns",), has={**HAS, "body": ("spider_house",), "run": ("spider_tracks",)}, usual={"size": "17", "things": ()}, colour="RAL 3020",
            about="It drives through a door on its tracks, then stands on four long legs and reaches far up: for halls, gardens and old buildings.",
            starts={"spider_17m": ("Spider, 17 m", dict(size="17", paint=paint("RAL 1003", "RAL 7016", "RAL 7021"))), "spider_23m": ("Spider, 23 m", dict(size="23", paint=paint("RAL 3020", "RAL 9003", "RAL 7021"))),
                    "spider_30m": ("Spider, 30 m", dict(size="30", paint=paint("RAL 5012", "RAL 7035", "RAL 7021")))}),
    Machine("trailer_lift", "Lift on a trailer", None, kind=("boom_lift", "Boom lift"), sizes=TRAILERS, plan=plan_of("trailer"), steers=("skid",), tyres=("air",), gives=("turns",), has={**HAS, "body": ("trailer_house",), "run": ("trailer_wheels",)}, usual={"size": "15", "things": ()}, colour="RAL 5015",
            drives={"slew": 180.0}, about="Towed behind a van, it stands on four legs. As it is towed its basket rides behind.",
            starts={"trailer_12m": ("On a trailer, 12 m", dict(size="12", paint=paint("RAL 2004", "RAL 7035", "RAL 7021", "RAL 9002"))), "trailer_15m": ("On a trailer, 15 m", dict(size="15", paint=paint("RAL 5015", "RAL 7035", "RAL 7021", "RAL 9002")))}))
