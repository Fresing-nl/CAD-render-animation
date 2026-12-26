"""Drill rigs for bored piles (task 0891g): 50 and 93 t with a Kelly bar, today's and one of the eighties. Sizes: ``tasks/0891/REF-machines.md`` g.

The 93 t rig is after a real size class; the 50 t one is an estimate, that rig made smaller.
"""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan
from ..machine_parts.rig_house import HOUSE, RING


def r(big, long, width, out, wheel, shoe, top, **more):
    """``long`` = between idler and sprocket; ``width`` = tracks in, ``out`` = how far each goes out; ``big`` = its size against the 93 t rig."""
    return {"wheelbase": long, "width": width, "top": top, "rear": round(-long / 2 - 3.87 * big, 3), "r1": wheel, "w1": shoe, "floor": round(1.32 * big, 3), "deck": round(2.66 * big, 3), "big": big, "out": out,
            "sleeve": round((width - shoe) / 2 - .03, 3), "beam": round((width - shoe) / 2 - .02, 3), **more}


SIZES = (Klass("50", "50 t", 50.0, r(.80, 3.55, 2.60, .55, .40, .60, 2.95, mast=21.0, kelly=14.8, travel=5.0, down=36.0, saddle=9.2, bay=.50), 3),
         Klass("93", "93 t", 93.0, r(1.0, 4.49, 2.98, .70, .47, .70, 3.33, mast=23.95, kelly=17.2, travel=6.5, down=54.0, saddle=10.4), 4))


def plan(g) -> Plan:
    s, W = g.big, getattr(g, "house", g.width)
    ring = (-g.wheelbase / 2, 0.0, round(1.12 * s, 3))
    x = lambda a: round(ring[0] + (a - RING) * s, 4)                  # noqa: E731
    room = (round(1.72 * min(1.0, s * 1.12), 3), round(W / 2 - getattr(g, "bay", .45) * s, 3))
    seat = (round(x(getattr(g, "cab", -.32)) - room[0] / 2, 3), round(W / 2 - room[1] / 2, 3))
    mounts = {"back": Mount((g.rear + .005, 0.0, g.deck * .8), (-1, 0, 0), W * .22), "hood": Mount((x(-4.4), -W * .33, g.deck + .003), (0, 0, 1), W * .1)}
    reach = g.width / 2 + g.out
    return Plan(g.rear, x(-.62), round(.40 * s, 3), g.floor, g.deck, seat, room, (x(0), 0.0, 3.30 * s), .43 * s, x(1.0), ring=ring, mounts=mounts, exhaust=(x(-4.9), -W * .30, g.deck - .05), flap=(),
                solids=((-g.wheelbase - g.r1, g.r1, reach, 0.0, 2 * g.r1, False), (x(HOUSE[0]), x(HOUSE[1]), W / 2, ring[2], g.deck, True), (g.rear, x(HOUSE[0]), W / 2, ring[2], g.deck, True)))


def machine(i, label, arms, colour, about, starts, usual, sizes=SIZES):
    return Machine(i, label, None, kind=(i, label), sizes=sizes, plan=plan, steers=("skid",), gives=("turns",), colour=colour, about=about, starts=starts, usual=usual,
                   has={"body": ("rig_house", "rig_house_old"), "weight": ("rig_weight", "rig_weight_old"), "drive": ("diesel",), "run": ("rig_out",), "place": ("rig_cab", "rig_cab_old"), "arm": arms})


OLD = {"body": "rig_house_old", "weight": "rig_weight_old", "place": "rig_cab_old"}
MODULE = machine("drill_rig", "Drill rig", ("drill_mast", "drill_mast_lattice"), "RAL 2004", "Bores holes for concrete piles: a bar of tubes goes down through the drive on its mast.",
                 {"drill_93t": ("Drill rig, 93 t", {}), "drill_50t": ("Drill rig, 50 t, with an auger", {"size": "50", "arm_bit": "auger"}), "drill_old": ("Drill rig of the eighties, 50 t", {"size": "50", "arm": "drill_mast_lattice", **OLD})}, {"size": "93", "things": ("beacon",)})
