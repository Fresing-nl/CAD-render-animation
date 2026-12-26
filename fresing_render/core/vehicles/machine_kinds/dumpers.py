"""The dumpers (task 0891f): the big one that bends behind its cab, the small one of the building site, the one on rubber tracks.

Sizes: ``tasks/0891/REF-machines.md`` f. On the big one the driver sits on the front half: it ``gives`` "trails", so the still node "body" is the cab's half
and the half with the body is the node "tail" that turns.
"""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan


# ------------------------------------------------------------------------------------------------- bent, six wheels
def big(wheelbase, pair, width, top, rear, nose, r, w):
    return {"wheelbase": wheelbase, "pair": pair, "width": width, "top": top, "rear": rear, "nose": nose, "r1": r, "w1": w, "r2": r, "w2": w}


BIG = (Klass("25", "25 t", 25.0, big(5.845, 1.67, 2.776, 3.356, -7.605, 2.613, .81, .60), 4), Klass("29", "29 t", 29.0, big(5.845, 1.67, 2.976, 3.366, -7.640, 2.656, .81, .70), 3), Klass("39", "39 t", 39.0, big(6.458, 1.94, 3.430, 3.599, -8.290, 2.973, .94, .75), 2))


def big_plan(g) -> Plan:
    k = g.r1 / .81
    floor = 2 * g.r1 + .09
    room = (1.62 * k ** .5, min(1.50, g.width - 2 * g.w1 - .06))
    seat = (.86 * k - room[0] / 2, 0.0)
    back = seat[0] - room[0] / 2
    deck = floor + .40 * (g.top - floor)
    hinge = (-g.wheelbase - .56 * k, 0.0, 1.26 * k)
    return Plan(g.rear, g.nose, .46 * k, floor, deck, seat, room, hinge, g.width, 0.0, waist=back - .47 * k,
                mounts={"hood": Mount((seat[0] + room[0] / 2 + .55 * k, 0.0, deck - .09 * k), (0, 0, 1), .45 * k)}, exhaust=(back + .78 * k, -(room[1] / 2 + .17 * k), floor + .315))


BENT = Machine("dumper", "Articulated dumper", None, kind=("dumper", "Articulated dumper"), sizes=BIG, plan=big_plan, steers=("bent",), tyres=("air",), gives=("trails",),
               has={"body": ("dumper", "dumper_old"), "drive": ("diesel",), "run": ("six_dumper",), "place": ("dumper_cab",), "arm": ("dumper_bed",)},
               usual={"size": "25", "things": ("beacon",)}, colour="RAL 1004", about="Carries earth over rough ground on six wheels; it bends behind the cab and tips to the back.",
               starts={"dumper_25t": ("Articulated dumper, 25 t", {}), "dumper_29t": ("Articulated dumper, 29 t", {"size": "29"}), "dumper_39t": ("Articulated dumper, 39 t", {"size": "39"}),
                       "dumper_old": ("Articulated dumper of the nineties, 25 t", {"body": "dumper_old"})})


# ------------------------------------------------------------------------------------------------- the site's small one
def small(wheelbase, width, long, face, top, bar, tub, room, r, w):
    return {"wheelbase": wheelbase, "width": width, "top": top, "rear": face - long, "face": face, "bar": bar, "tub": tub, "room": room, "r1": r, "w1": w, "r2": r, "w2": w}


SITE = (Klass("1", "1 t", 1.0, small(1.50, .990, 3.08, 1.02, 2.40, 2.55, 1.34, 1.10, .36, .25), 2), Klass("3", "3 t", 3.0, small(1.95, 1.78, 3.90, 1.18, 2.70, 2.85, 1.52, 1.20, .43, .33), 3), Klass("6", "6 t", 6.0, small(2.48, 2.28, 4.752, 1.36, 3.14, 3.39, 1.80, 1.26, .53, .42), 3),
        Klass("9", "9 t", 9.0, small(2.70, 2.493, 5.185, 1.48, 3.16, 3.353, 1.95, 1.32, .59, .50), 2))


def site_plan(g) -> Plan:
    k = g.r1 / .53
    waist = -.44 * g.wheelbase
    floor = 2 * g.r1 + .09 * k
    x1 = waist - .27 * k
    seat = (x1 - g.room / 2, 0.0)
    deck = floor + .74 * k ** .5
    back = x1 - g.room
    return Plan(g.rear, g.face, .28 * k, floor, deck, seat, (g.room, min(g.width - .10, 1.70)), (.48 * k, 0.0, .80 * k), g.width, g.face, waist=waist, mounts={"hood": Mount(((g.rear + back) / 2, 0.0, deck - .07 * k), (0, 0, 1), .3 * k)},
                exhaust=(back - .12 * k, -.42 * k, deck - .03))


SMALL = Machine("site_dumper", "Site dumper", None, kind=("site_dumper", "Site dumper"), sizes=SITE, plan=site_plan, steers=("bent",), tyres=("air",),
                has={"body": ("site_dumper",), "drive": ("diesel", "electric"), "run": ("four_site",), "place": ("roll_bar", "site_cab"), "arm": ("site_tub", "site_turntable")},
                usual={"size": "6", "things": ("beacon",)}, colour="RAL 1003", about="Carries earth over a building site; the tub is in front of the driver and tips forward.",
                starts={"site_dumper_6t": ("Site dumper, 6 t, the tub turns", {"arm": "site_turntable"}), "site_dumper_cab": ("Site dumper, 6 t, with a cab", {"place": "site_cab"}), "site_dumper_1t": ("Site dumper, 1 t", {"size": "1"}),
                        "site_dumper_3t": ("Site dumper, 3 t", {"size": "3"}), "site_dumper_9t": ("Site dumper, 9 t", {"size": "9", "arm": "site_turntable"})})

MODULES = (BENT, SMALL)
