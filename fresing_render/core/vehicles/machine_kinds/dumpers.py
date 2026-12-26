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

MODULES = (BENT,)
