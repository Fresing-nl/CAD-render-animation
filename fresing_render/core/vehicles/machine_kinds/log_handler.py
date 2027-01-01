"""Heavy lift trucks for logs and long pipes (task 0891e): the container forklift's smaller brothers with a grab that closes from above. Their sizes follow
the same truck family (``tasks/0891/REF-port.md``); the 25 t one is worked out between the sheets."""
from __future__ import annotations

from ..machine_frame import Klass, Machine
from ..machine_parts.port_masts import LADEN, tilt_y
from .container_forklift import plan_of


def n(wheelbase, width, r, w, rear_half, down, lift, floor, top, tail, **more):
    return {"wheelbase": wheelbase, "width": width, "top": top, "r1": r, "w1": w, "r2": r, "w2": w, "rear_half": rear_half, "tail": tail, "floor": floor, "hood": 2 * r + .30,
            "mast_down": down, "mast_lift": lift, "tilt_front": 8.0, "tilt_back": 6.0, "tilt_x": -(1.10 + 1.13 * r), "tilt_z": round(2 * r + .295, 3), "tilt_down": .195, "tilt_y": round(tilt_y(LADEN), 3), "tilt_r": LADEN.tilt_r, "face": .87, **more}


SIZES = (Klass("25", "25 t", 25.0, n(4.25, 3.62, .680, .370, 1.10, 5.00, 4.60, 1.66, 3.42, 1.20), 2), Klass("33", "33 t", 33.0, n(4.75, 4.16, .81, .50, 1.306, 5.40, 5.40, 1.90, 3.66, 1.35), 3), Klass("42", "42 t", 42.0, n(5.5, 4.16, .81, .50, 1.306, 5.40, 5.40, 2.72, 4.50, 1.35), 1))

MODULE = Machine(
    "log_handler", "Log and pipe handler", None, kind=("log_handler", "Log and pipe handler"), sizes=SIZES, plan=plan_of, steers=("rear",),
    has={"body": ("port_truck", "port_truck_old"), "run": ("port_twin", "port_twin_old"), "place": ("port_cab", "port_cab_old"), "arm": ("port_mast_laden",), "tool": ("port_clamp",)},
    usual={"size": "33", "things": ("beacon",)}, colour="RAL 2011", about="Grabs a whole load of logs or long pipes: forks below, arms from above.", often=1.0,
    starts={"logs_33": ("Log handler, 33 t, with logs", dict(size="33", tool_load="heap_logs", things=["beacon"])),
            "pipes_25_old": ("Pipe handler of the nineties", dict(paint={"scheme": "one", "c1": "RAL 1007"}, size="25", run="port_twin_old", body="port_truck_old", place="port_cab_old", things=["beacon"]))})
