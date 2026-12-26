"""Lift trucks for empty containers (task 0891e): five to eight boxes high, the box held by its long side. Sizes: ``tasks/0891/REF-port.md``."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan
from ..machine_parts.port_masts import EMPTY, tilt_y

LOW = 2.30                              # the locks as it drives


def n(wheelbase, width, top, r, w, r2, w2, rear_wide, down, locks, tail, floor, **more):
    return {"wheelbase": wheelbase, "width": width, "top": top, "r1": r, "w1": w, "r2": r2, "w2": w2, "rear_half": round((rear_wide - w2) / 2, 3), "tail": tail, "floor": floor, "hood": 1.75,
            "mast_down": down, "mast_lift": round(locks - LOW, 3), "tilt_front": 3.0, "tilt_back": 6.0, "tilt_x": -(wheelbase - 1.08), "tilt_z": round(2 * r + .26, 3), "tilt_down": .16, "tilt_y": round(tilt_y(EMPTY), 3), "tilt_r": EMPTY.tilt_r, "face": .74, **more}


SIZES = (Klass("5", "5 high, 8 t", 8.0, n(4.0, 3.50, 3.815, .562, .310, .562, .310, 2.41, 7.468, 13.50, 1.0, 2.15), 3), Klass("6", "6 high, 8 t", 8.0, n(4.0, 3.50, 3.815, .562, .310, .562, .310, 2.41, 8.768, 16.10, 1.0, 2.15), 4),
         Klass("7", "7 high, 9 t", 9.0, n(4.5, 4.00, 3.87, .612, .315, .612, .315, 2.415, 10.123, 18.755, 1.0, 2.20), 3), Klass("8", "8 high, 10 t", 10.0, n(4.5, 4.20, 4.10, .680, .370, .680, .370, 2.50, 11.40, 21.40, .80, 2.40), 2))
BASE = {k.id: k.n["wheelbase"] for k in SIZES}


def plan(g) -> Plan:
    wb, more = g.wheelbase, g.wheelbase - BASE[g.id]
    rear = -(wb + g.tail)
    x0, x1 = -(wb + .35), -(wb - .95)
    twin = 2 * g.w1 + .07
    side = g.width / 2 - .30
    mounts = {"hood": Mount((rear + .30, 0.0, g.hood), (0, 0, 1), .8), "back": Mount((rear - .002, 0.0, 1.20), (-1, 0, 0), .9), "side_l": Mount((-.5 * wb, side, 1.05), (0, 1, 0), .30)}
    return Plan(rear, .10, .28, g.floor, g.hood, ((x0 + x1) / 2, 0.0), (x1 - x0, 1.42), (0.0, 0.0, g.r1), g.width - 2 * twin - .04, g.face, mounts=mounts, exhaust=(x0 - .16, -.45, g.hood),
                solids=((rear, -.10, 1.2, .3, g.hood - .10, False), (x0, x1, .71, g.hood, g.top, False)))


MODULE = Machine(
    "empty_handler", "Empty container handler", None, kind=("empty_handler", "Empty container handler"), sizes=SIZES, plan=plan, steers=("rear",),
    has={"body": ("port_truck", "port_truck_old"), "run": ("port_twin", "port_twin_old"), "place": ("port_cab", "port_cab_old"), "arm": ("port_mast",), "tool": ("port_side", "port_side_two")},
    usual={"size": "6", "things": ("beacon",)}, colour="RAL 9003", about="Stacks empty containers up to eight high, each held by its long side.", often=1.0,
    starts={"empty_6": ("Empty container handler, 6 high", dict(size="6", things=["beacon"])),
            "empty_5_old": ("Empty container handler of the nineties", dict(paint={"scheme": "one", "c1": "RAL 2004"}, size="5", run="port_twin_old", body="port_truck_old", place="port_cab_old", things=["beacon"]))})
