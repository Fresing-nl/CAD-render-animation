"""Graders (task 0891g): 12, 16 and 24 t, today's and one of the eighties. Sizes: ``tasks/0891/REF-machines.md`` g."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan


def g(wheelbase, pair, width, top, r, w, nose, rear, floor, deck, waist, cab, long, room, blade, high, edge, circle, ring, big=1.0):
    """``wheelbase`` = front axle to the last one, ``pair`` = between the two rear ones, ``cab`` = its front, ``long`` x ``room``; ``blade`` x ``high`` with its edge at -``edge``; ``circle`` = the ring's middle, ``ring`` its radius; ``big`` = its body against a 16 t's."""
    return {"wheelbase": wheelbase, "pair": pair, "width": width, "top": top, "r1": r, "w1": w, "r2": r, "w2": w, "nose": nose, "rear": rear, "floor": floor, "deck": deck, "waist": waist, "cab": cab, "long": long, "room_w": room,
            "blade": blade, "high": high, "edge": edge, "circle": circle, "ring": ring, "big": big}


SIZES = (Klass("12", "12 t", 12.0, g(6.55, 1.42, 2.45, 3.10, .62, .33, .56, -7.70, 1.56, 2.12, -4.30, -2.92, 1.28, 1.26, 3.66, .56, 2.32, -1.98, .66, .90), 2),
         Klass("16", "16 t", 16.0, g(7.2425, 1.525, 2.63, 3.20, .675, .36, .62, -8.50, 1.62, 2.26, -4.75, -3.25, 1.38, 1.34, 4.32, .61, 2.58, -2.20, .75), 4),
         Klass("24", "24 t", 24.0, g(7.95, 1.80, 3.05, 3.55, .80, .50, .74, -9.45, 1.88, 2.58, -5.18, -3.56, 1.46, 1.44, 4.88, .72, 2.84, -2.42, .84, 1.16), 2))
LONG = {k.id: k.n["wheelbase"] for k in SIZES}


def plan(g) -> Plan:
    s, d = g.big, LONG[g.id] - g.wheelbase                            # (one made shorter has its front axle nearer)
    seat = (g.cab + d - g.long / 2, 0.0)
    return Plan(g.rear + d, g.nose, .38 * s, g.floor, g.deck, seat, (g.long, g.room_w), (-.56 * s, 0.0, .985 * g.r1 + .065 * s), .5 * s, -g.edge + d - min(.30 * s, max(0.0, d - .25 * s)), waist=g.waist + d)


MODULE = Machine("grader", "Grader", None, kind=("grader", "Grader"), sizes=SIZES, plan=plan, steers=("front",),
                 has={"body": ("grader_front", "grader_front_old"), "run": ("grader_wheels", "grader_wheels_old"), "place": ("grader_cab", "grader_cab_old"), "arm": ("grader_blade",), "extra": ("", "grader_ripper")},
                 usual={"size": "16", "things": ("beacon",)}, colour="RAL 1007", about="Draws earth and gravel flat to the centimetre with the long blade under its bent neck; its front wheels lean, its rear half bends away.",
                 starts={"grader_16t": ("Grader, 16 t", {"extra": "grader_ripper"}), "grader_12t": ("Grader, 12 t", {"size": "12"}), "grader_24t": ("Grader, 24 t, with a ripper", {"size": "24", "extra": "grader_ripper"}),
                         "grader_old": ("Grader of the eighties, 16 t", {"body": "grader_front_old", "run": "grader_wheels_old", "place": "grader_cab_old"})})
del Mount
