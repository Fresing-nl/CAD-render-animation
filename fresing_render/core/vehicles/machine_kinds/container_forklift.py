"""Heavy lift trucks for full containers (task 0891e): the box hangs under a frame on a thick mast, three or four high. Sizes: ``tasks/0891/REF-port.md``."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan
from ..machine_parts.port_masts import LADEN, tilt_y

LOW = 2.30                              # the locks with the mast down


def n(wheelbase, down, locks, floor, top, tail=1.35, **more):
    return {"wheelbase": wheelbase, "width": 4.16, "top": top, "r1": .81, "w1": .50, "r2": .81, "w2": .50, "rear_half": 1.306, "tail": tail, "floor": floor, "hood": 1.90,
            "mast_down": down, "mast_lift": round(locks - LOW, 3), "tilt_front": 10.0, "tilt_back": 2.0, "tilt_x": -2.02, "tilt_z": 1.915, "tilt_down": .195, "tilt_y": round(tilt_y(LADEN), 3), "tilt_r": LADEN.tilt_r, "face": .87, **more}


SIZES = (Klass("37", "37 t, 3 high", 37.0, n(5.0, 6.15, 9.50, 1.90, 3.66), 3), Klass("37h", "37 t, 4 high", 37.0, n(5.0, 7.60, 12.40, 1.90, 3.66), 2),
         Klass("45", "45 t, 3 high", 45.0, n(5.5, 6.15, 9.50, 2.72, 4.50), 2), Klass("45h", "45 t, 4 high", 45.0, n(5.5, 7.60, 12.40, 2.72, 4.50), 2))
BASE = {k.id: k.n["wheelbase"] for k in SIZES}


def plan(g) -> Plan:
    wb = g.wheelbase
    rear = -(wb + g.tail)
    x1 = -(wb * .5 - .15)                                             # the cab: in the middle, behind the tilt cylinders' feet
    x0 = x1 - 1.45
    twin = 2 * g.w1 + .07
    side = g.width / 2 - .34
    mounts = {"hood": Mount((rear + .45, 0.0, g.hood), (0, 0, 1), .9), "back": Mount((rear - .002, 0.0, 1.30), (-1, 0, 0), 1.0), "side_l": Mount((-.5 * wb, side, 1.05), (0, 1, 0), .30)}
    return Plan(rear, .10, .30, g.floor, g.hood, ((x0 + x1) / 2, 0.0), (x1 - x0, 1.45), (0.0, 0.0, g.r1), g.width - 2 * twin - .04, g.face, mounts=mounts, exhaust=(x0 - .20, -.62, g.hood),
                solids=((rear, -.12, 1.2, .3, g.hood - .10, False), (x0, x1, .725, g.hood, g.top, False)))


MODULE = Machine(
    "container_forklift", "Container forklift", None, kind=("container_forklift", "Container forklift"), sizes=SIZES, plan=plan, steers=("rear",),
    has={"body": ("port_truck", "port_truck_old"), "run": ("port_twin", "port_twin_old"), "place": ("port_cab", "port_cab_old"), "arm": ("port_mast_laden",), "tool": ("port_top",)},
    usual={"size": "37", "things": ("beacon",)}, colour="RAL 6033", about="Lifts full containers from above on a heavy mast.", often=1.0,
    starts={"laden_45": ("Container forklift, 45 t, raised cab", dict(size="45", things=["beacon"])),
            "laden_37_old": ("Container forklift of the nineties", dict(paint={"scheme": "one", "c1": "RAL 1003"}, size="37", run="port_twin_old", body="port_truck_old", place="port_cab_old", things=["beacon"]))})
