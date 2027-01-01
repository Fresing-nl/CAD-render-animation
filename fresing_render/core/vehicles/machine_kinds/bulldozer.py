"""Bulldozers (task 0891g): 8, 19 and 48 t, today's and one of the eighties. Sizes: ``tasks/0891/REF-machines.md`` g."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan


def b(long, width, top, r, shoe, floor, deck, blade, high, up, down, rip, big=1.0):
    """``long`` = track on the ground, ``blade`` x ``high`` = its size, ``up`` / ``down`` = how far it goes, ``rip`` = shanks behind; ``big`` = its body against a 19 t's."""
    return {"wheelbase": long, "width": width, "top": top, "rear": -long - r - .06 * big, "r1": r, "w1": shoe, "floor": floor, "deck": deck, "blade": blade, "high": high, "up": up, "down": down, "shanks": rip, "big": big}


SIZES = (Klass("8", "8 t", 8.0, b(2.25, 2.12, 2.75, .36, .46, 1.10, 1.78, 2.72, .93, .86, .44, 3, .80), 2), Klass("19", "19 t", 19.0, b(3.165, 2.50, 3.34, .47, .60, 1.38, 2.26, 3.25, 1.195, 1.025, .58, 3), 4),
         Klass("48", "48 t", 48.0, b(3.62, 2.95, 3.95, .64, .61, 1.78, 2.86, 4.30, 1.72, 1.40, .66, 3, 1.28), 1))


def plan(g) -> Plan:
    s, L, r, W = g.big, g.wheelbase, g.r1, g.width
    nose = .30 * s
    room = (1.50 * min(s, 1.08), min(1.46 * s, W * .60, 1.66))
    x1 = nose - 1.40 * s                                              # the cab's front
    x0 = x1 - room[0]
    seat = (x1 - room[0] / 2, 0.0)
    hood = .46 * s
    mounts = {"back": Mount((g.rear + .012, 0.0, g.floor * .80), (-1, 0, 0), .30 * s), "hood": Mount((nose - .9 * s, 0.0, g.deck - .10 * s), (0, 0, 1), hood * .6)}
    return Plan(g.rear, nose, (.390 if g.lifts == 19 else g.r1 * .85), g.floor, g.deck, seat, room, (-1.35 * s, 0.0, 1.16 * r), hood, 1.70 * s, mounts=mounts, exhaust=(x1 + .32 * s, .30 * s, g.deck - .06, 1), solids=((-L - r, r, W / 2, 0.0, 2 * r, False), (x0, x1, room[1] / 2, g.floor, g.top, False)))


MODULE = Machine("bulldozer", "Bulldozer", None, kind=("bulldozer", "Bulldozer"), sizes=SIZES, plan=plan, steers=("skid",),
                 has={"body": ("dozer", "dozer_old"), "drive": ("diesel",), "run": ("dozer_tracks",), "place": ("dozer_cab", "dozer_canopy"), "arm": ("dozer_blade", "dozer_push"), "extra": ("ripper", "winch", "")},
                 usual={"size": "19", "things": ("beacon",)}, colour="RAL 1003", about="Pushes earth with its blade, tears hard ground with the ripper behind.",
                 starts={"dozer_19t": ("Bulldozer, 19 t", {}), "dozer_8t": ("Bulldozer, 8 t", {"size": "8", "extra": "none"}), "dozer_48t": ("Bulldozer, 48 t", {"size": "48", "arm": "dozer_push"}),
                         "dozer_old": ("Bulldozer of the eighties, 19 t", {"body": "dozer_old", "place": "dozer_canopy", "arm": "dozer_push", "extra": "winch"})})
