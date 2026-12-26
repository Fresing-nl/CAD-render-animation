"""The tractor of a port's yard (task 0891e): it lifts a trailer's nose with its coupling plate and drives off. Sizes: ``tasks/0891/REF-port.md``."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan
from ..machine_parts.port_tractor import PIN, STEP_OFF, TOP_Z


def n(wheelbase, width, top, front, behind, all_=0, w1=.315):
    return {"wheelbase": wheelbase, "width": width, "top": top, "front": front, "behind": behind, "r1": .53, "w1": w1, "r2": .53, "w2": .315, "all": all_}


SIZES = (Klass("4x2", "4x2, for the yard", 36, n(3.30, 2.53, 3.23, 1.45, .85), 4), Klass("4x4", "4x4, for a ship's ramp", 45, n(3.50, 2.55, 3.28, 1.50, .90, 1, .385), 1))


def plan(g) -> Plan:
    old = g.place.endswith("_old")
    W, x = g.width, g.front
    wide = min(1.36, .54 * W)
    long = min(1.52, 1.46 + .06 * (g.top - 3.0))
    seat = (x - .055 - long / 2, W / 2 - .055 - wide / 2)
    pin, floor = -g.wheelbase + PIN, 1.275
    back = seat[0] - long / 2
    xb = pin + STEP_OFF
    mounts = {"hood": Mount((.30, -W / 2 + .5, 1.73), (0, 0, 1), .30)}
    return Plan(rear=-g.wheelbase - g.behind, nose=x, under=.30, floor=floor, deck=1.05, seat=seat, room=(long, wide), arm=(pin, 0.0, TOP_Z), arm_wide=.8, mounts=mounts,
                look="port_old" if old else "", solids=((back, x, W / 2, 1.2, g.top, False), (xb + .02, back, W / 2, 1.2, 2.0, False)))


MODULE = Machine(
    "terminal_tractor", "Terminal tractor", None, kind=("terminal_tractor", "Terminal tractor"), sizes=SIZES, plan=plan, steers=("front",), tyres=("air",),
    has={"body": ("port_tractor", "port_tractor_old"), "drive": ("port_tractor_diesel", "port_tractor_electric"), "run": ("port_tractor_run", "port_tractor_run_old"),
         "place": ("port_tractor_cab", "port_tractor_cab_old"), "arm": ("port_plate",), "tool": ("", "port_yard_trailer", "port_roll_trailer")},
    usual={"size": "4x2", "things": ("beacon", "work_rear")}, colour="RAL 1028", about="Pulls container trailers about a port: its coupling plate lifts, so the trailer's legs stay down.", often=.5,
    starts={
        "terminal_tractor": ("Terminal tractor with a container trailer", dict(paint={"scheme": "one", "c1": "RAL 1028"}, size="4x2", tool="port_yard_trailer", tool_load="box")),
        "terminal_tractor_alone": ("Terminal tractor, electric", dict(paint={"scheme": "one", "c1": "RAL 9016"}, size="4x2", drive="port_tractor_electric", tool="none")),
        "terminal_tractor_ramp": ("Terminal tractor 4x4 with a roll trailer", dict(paint={"scheme": "one", "c1": "RAL 2004"}, size="4x4", tool="port_roll_trailer", tool_load="coil")),
        "terminal_tractor_old": ("Terminal tractor of the nineties", dict(paint={"scheme": "one", "c1": "RAL 9010"}, size="4x2", body="port_tractor_old", place="port_tractor_cab_old", run="port_tractor_run_old", tool="none"))})
