"""The reach stacker (task 0891e): 45 t in three wheelbases, today's and one of the nineties. Sizes: ``tasks/0891/REF-port.md``."""
from __future__ import annotations

import math

from ..machine_parts.steering import Link
from ..machine_frame import Klass, Machine, Mount, Plan


def n(wheelbase, top, out, long, raise_):
    return {"wheelbase": wheelbase, "width": 4.19, "top": top, "r1": .81, "w1": .50, "r2": .81, "w2": .50, "rear_half": 1.42, "tail": 1.30, "hood": 2.45, "boom_wide": .92, "foot_x": -.45, "foot_z": 2.03, "ram_y": .95, "out": out, "past": long, "most": raise_}


SIZES = (Klass("45s", "45 t, short", 45.0, n(6.0, 3.53, 6.7, 3.62, 62.0), 1), Klass("45", "45 t", 45.0, n(6.2, 3.53, 7.5, 3.62, 65.0), 4), Klass("45l", "45 t, long", 45.0, n(7.0, 3.52, 7.6, 3.70, 65.0), 2))


def steering(ahead, y, radius, width):
    # Cylinder behind the rear axle, tie rods above the yokes.
    return Link(.08, .206, .044, .315, .105, .14, .352, .225, offset=.245)


def plan(g) -> Plan:
    wb = g.wheelbase
    px = -wb + .15
    room = (1.52, 1.50)
    seat = (-3.20 if wb < 6.5 else -3.50, 0.0)
    floor = 1.97
    rear = -wb - g.tail
    hb = g.width / 2 - 2 * g.w1 - .03 - .085
    mounts = {"back": Mount((rear, 0.0, 2.10), (-1, 0, 0), .5), "hood": Mount((rear + .75, 0.0, g.hood), (0, 0, 1), .75)}
    return Plan(rear, .80, .30, floor, g.hood, seat, room, (px, 0.0, round(3.35 + max(0.0, g.top - 3.53), 3)), 2 * hb, g.past, mounts=mounts, link=steering,
                angle={"rear": round(math.degrees(math.atan2(wb, g.width / 2 + 1.20)), 2)},
                solids=((-wb - .82, .86, g.width / 2, 0.0, 1.86, False), (px - .55, px + .60, .58, g.hood, 3.5, False),
                        (px - .90, 3.0, g.boom_wide / 2 + .02, 3.60, 4.60, "boom"), (px + 1.2, 3.85, g.boom_wide / 2 + .02, 3.78, 4.60, "boom_2"), (rear, -1.8, 1.66, .6, g.hood, False), (seat[0] - room[0] / 2, seat[0] + room[0] / 2, room[1] / 2, floor, g.top, False)))


MODULE = Machine("reach_stacker", "Reach stacker", None, full=True, full_roles=("body", "arm", "place"), kind=("reach_stacker", "Reach stacker"), sizes=SIZES, plan=plan, steers=("rear",), tyres=("air",),
                 has={"body": ("port_reach", "port_reach_old"), "run": ("port_twin", "port_twin_old"), "place": ("port_cab", "port_cab_old"), "arm": ("port_boom", "port_boom_old"), "tool": ("port_spreader",)},
                 usual={"size": "45", "things": ("beacon",)}, colour="RAL 1028", about="Lifts a full container by its top and reaches over the first row; it is a picture, not a load chart.",
                 starts={"reach_45t": ("Reach stacker, 45 t", {}), "reach_old": ("Reach stacker of the nineties", {"body": "port_reach_old", "place": "port_cab_old", "run": "port_twin_old", "arm": "port_boom_old"}),
                         "reach_box": ("Reach stacker with a 40 ft container", {"tool_load": "c40"})})
