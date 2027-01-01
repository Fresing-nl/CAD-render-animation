"""A ride-on trencher with a digging chain (task 0891g): 7.4 t, 4.22 m long without its boom and blade, digs 1.83 m deep. Sizes: ``tasks/0891/REF-machines.md`` g."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan

SIZES = (Klass("7", "7.4 t", 7.4, {"wheelbase": 2.20, "width": 2.34, "top": 2.77, "rear": -3.17, "r1": .42, "w1": .42, "floor": 1.08, "deck": 1.74, "long": 4.22, "bar": 2.75}, 1),)
SHAFT = (-2.98, .855)


def plan(g) -> Plan:
    nose = round(g.rear + g.long, 3)
    room = (1.16, 1.22)
    x1 = -1.06
    seat = (x1 - room[0] / 2, 0.0)
    mounts = {"back": Mount((x1 - room[0] - .055, 0.0, g.floor - .10), (-1, 0, 0), .30), "hood": Mount((x1 + .30, 0.0, g.deck + .002), (0, 0, 1), .30)}
    return Plan(g.rear, nose, .34, g.floor, g.deck, seat, room, (SHAFT[0], 0.0, SHAFT[1]), .47, nose + .06, mounts=mounts, exhaust=(x1 + .62, -.26, g.deck - .08, -1),
                solids=((-g.wheelbase - g.r1, g.r1, g.width / 2, 0.0, 2 * g.r1, False), (x1, nose, .47, g.floor, g.deck - .2, False), (x1 - room[0], x1, room[1] / 2, g.floor, g.top, False)))


MODULE = Machine("trencher", "Trencher", None, kind=("trencher", "Trencher"), sizes=SIZES, plan=plan, steers=("skid",),
                 has={"body": ("trencher", "trencher_old"), "drive": ("diesel",), "run": ("paver_tracks", "four_block"), "place": ("light_roof", "roll_bar", "dozer_canopy"), "arm": ("dig_boom",), "extra": ("plough", "")},
                 usual={"size": "7", "things": ("beacon",)}, colour="RAL 1007", about="Cuts a ditch for cables and pipes with the chain on its boom, pushes the earth back with the blade.",
                 starts={"trencher_7t": ("Trencher, 7.4 t", {}), "trencher_wheels": ("Trencher on wheels, 7.4 t", {"run": "four_block"}),
                         "trencher_old": ("Trencher of the eighties, 7.4 t", {"body": "trencher_old", "place": "roll_bar"})})
