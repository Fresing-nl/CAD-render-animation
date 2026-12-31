"""Forklifts with a counterweight (task 0891a): 1.6 to 16 t. Sizes: ``tasks/0891/REF-machines.md`` b and c, ``tasks/0836/REFERENCES-f1.md``."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan
from ..machine_parts import forklift_35
from ..machine_parts.masts import scale


def n(wheelbase, width, top, face, rear, r1, w1, r2, w2):
    return {"wheelbase": wheelbase, "width": width, "top": top, "face": face, "rear": rear, "r1": r1, "w1": w1, "r2": r2, "w2": w2}


SIZES = (Klass("1_6", "1.6 t", 1.6, n(1.25, 1.09, 2.02, .36, -1.55, .225, .19, .185, .115), 1), Klass("2", "2 t", 2.0, n(1.40, 1.15, 2.06, .37, -1.76, .229, .20, .19, .115), 2), Klass("2_5", "2.5 t", 2.5, n(1.62, 1.18, 2.12, .46, -2.12, .335, .21, .27, .16), 3),
         Klass("3", "3 t", 3.0, n(1.70, 1.24, 2.17, .49, -2.21, .345, .215, .285, .165), 3), Klass("3_5", "3.5 t", 3.5, n(2.03, 1.446, 2.414, .512, -2.539, .366, .228, .366, .228), 4), Klass("5", "5 t", 5.0, n(2.07, 1.45, 2.42, .56, -2.60, .415, .25, .345, .20), 2),
         Klass("8", "8 t", 8.0, n(2.75, 2.10, 2.75, .70, -3.50, .50, .26, .47, .26), 1), Klass("16", "16 t", 16.0, n(3.60, 2.54, 2.98, .92, -4.62, .565, .30, .565, .30), 1))


def plan(g) -> Plan:
    if g.id == "3_5" and g.run == "four" and g.weight == "cast" and g.place in ("guard", "half", "cab"):         # the one with its finished look (0891b)
        return forklift_35.plan(g)
    wb, W = g.wheelbase, g.width
    big = max(0.0, min(1.0, (g.lifts - 5) / 11))
    rear = g.rear + (g.n_wb - wb)
    floor = .47 + .8 * (g.r1 - .23) if g.r1 < .45 else 1.18 + .22 * big
    deck = max(floor + .46, 2 * g.r2 + .34)
    under = max(.10, .30 * g.r1)
    tw = g.w1 * (2.1 if g.run == "twin" else 1.0)
    x0, x1 = -.66 * wb - .22 * (1 + big), -.05 * wb + .10
    if big:
        x0, x1 = -.52 * wb - .75, -.52 * wb + .75
    room = (x1 - x0, min(W * .86, 1.30))
    seat = ((x0 + x1) / 2, 0.0)
    mounts = {"hood": Mount((rear + .28, 0.0, deck - .005), (0, 0, 1), W * .30), "back": Mount((rear - .002, 0.0, .76 * deck), (-1, 0, 0), W * .30), "side_l": Mount((-.66 * wb + .24, W * .44 + .002, .62 * deck), (0, 1, 0), .20)}
    s = scale(g)
    nose = g.face - .105 - .05 * s - min(.135 * s, .24) - .085 * s       # clear of the mast and the cylinders behind it
    return Plan(rear, nose, under, floor, deck, seat, room, (0.0, 0.0, g.r1), W - 2 * tw - .05, g.face, mounts=mounts, exhaust=(rear + .42, -.30 * W, deck), bottle=(rear + .27, 0.0, deck),
                flap=(-.66 * wb + .03, -.31 * wb - .04, W * .44, under + .20, deck - .10), solids=((rear, .20, W / 2, under, deck - .05, False), (x0, x0 + .9 * (x1 - x0), .40, deck, g.top, False)))


SPECS = {k.id: k.n["wheelbase"] for k in SIZES}


def with_class(g):
    g.n_wb = SPECS[g.id]
    return plan(g)


MODULE = Machine(
    "forklift", "Forklift", None, kind=("forklift", "Forklift"), sizes=SIZES, plan=with_class, steers=("rear",),
    has={"body": ("forklift",), "weight": ("cast", "round", "short", "plates"), "drive": ("diesel", "gas", "electric"), "run": ("four", "three", "twin"), "place": ("guard", "half", "cab", "stand"), "arm": ("mast",), "tool": ("forks", "forks_move", "forks_turn", "clamp_bale", "clamp_roll", "clamp_drum", "coil_ram", "bale_spikes", "pipe_grab", "jib", "hook", "basket", "container_frame", "broom", "plough")},
    usual={"size": "3_5", "things": ("beacon", "work_front", "work_rear")}, colour="RAL 3003", about="Lifts pallets on a mast in front of the wheels, its weight behind them.", often=3.0,
    starts={"electric_2t": ("Electric, 2 t, three wheels", dict(paint={"scheme": "one", "c1": "RAL 6018"}, size="2", wheelbase=1.25, drive="electric", run="three", weight="round", place="guard", tyre="solid", arm_height=2.9, tool_long=1.10, things=["beacon"])),
            "diesel_3_5t": ("Diesel, 3.5 t, closed cab", dict(size="3_5", drive="diesel", place="cab", tyre="solid", arm_height=3.1, tool_long=1.20, tool_guard="no", things=["beacon", "work_front", "work_rear"])),
            "gas_3t": ("Gas, 3 t, an old one", dict(paint={"scheme": "one", "c1": "RAL 1006"}, size="3", drive="gas", place="guard", tyre="solid", arm_height=2.9, tool_long=1.15, things=["beacon"])),
            "heavy_16t": ("Heavy, 16 t, twin wheels", dict(paint={"scheme": "one", "c1": "RAL 2011"}, size="16", drive="diesel", run="twin", place="cab", arm_height=4.0, tool_long=2.40, things=["beacon", "work_front"]))})
