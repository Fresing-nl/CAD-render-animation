"""The backhoe loader (task 0891f): a shovel in front, a digging arm behind. Sizes: ``tasks/0891/REF-machines.md`` f."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan


def n(wheelbase, width, top, rear, face, nose, r1, w1, r2, w2, floor, deck, ax, az, hoe):
    return {"wheelbase": wheelbase, "width": width, "top": top, "rear": rear, "face": face, "nose": nose, "r1": r1, "w1": w1, "r2": r2, "w2": w2, "floor": floor, "deck": deck, "ax": ax, "az": az, "hoe": hoe}


SIZES = (Klass("6", "6 t, compact", 1.7, n(1.99, 1.89, 2.60, -2.66, 1.04, .58, .42, .28, .50, .32, .92, 1.60, -.80, 1.36, 2.00), 1), Klass("8", "8 t", 2.5, n(2.17, 2.35, 3.075, -3.00, .96, .62, .47, .33, .71, .44, 1.04, 1.935, -.87, 1.70, 2.45), 5),
         Klass("9", "9 t, four large wheels", 3.0, n(2.22, 2.36, 3.075, -3.04, 1.26, .74, .66, .42, .66, .42, 1.08, 1.95, -.92, 1.72, 2.60), 2))
TOOLS = ("bucket", "forks", "forks_move", "pipe_grab", "broom", "plough", "hook")


def plan(g) -> Plan:
    k = g.width / 2.35
    floor = max(g.floor, 2 * g.r2 * .985 + .075)                     # over its rear wheels, as wide as down to the wings
    room = (min(1.89 * k ** .6, g.ax - .19 * k - g.rear - .05), .705 * g.width)
    xc = g.ax - .19 * k                                               # the cab's front
    seat = (xc - room[0] / 2, 0.0)
    under = .36 * k
    w = min(.545 * k ** .5, g.clear - .050)                           # the shovel's arms between the wheels, turned too
    s = ((g.face - g.ax) ** 2 + g.az ** 2) ** .5 / 2.45
    mounts = {"back": Mount((g.rear - .002, 0.0, g.floor), (-1, 0, 0), .3), "hood": Mount((xc + .40 * k, 0.0, g.deck - .13 * k * .37 * k / (g.nose - xc - .03) - .004), (0, 0, 1), .2)}
    return Plan(g.rear, g.nose, under, floor, g.deck, seat, room, (g.ax, 0.0, g.az), 2 * w, g.face, legs=((g.rear - .20, g.rear + .12),), leg_z=under + .3, mounts=mounts,
                exhaust=(xc + .17 * k, -min(.21 * k, w - .145 * s - .11 * k), g.top - .505 * k),
                solids=((-g.wheelbase - g.r2, xc, g.width / 2, 0.0, 2 * g.r2, False), (seat[0] - room[0] / 2, xc, room[1] / 2, floor, g.top, False), (xc, g.nose, w, .5, g.deck, False)))


MODULE = Machine("backhoe", "Backhoe loader", None, kind=("backhoe", "Backhoe loader"), sizes=SIZES, plan=plan, steers=("front", "all"), tyres=("air",),
                 has={"body": ("backhoe", "backhoe_old"), "drive": ("diesel",), "run": ("four_hoe", "four_hoe_all"), "place": ("backhoe_cab",), "arm": ("hoe_loader",), "coupler": ("", "quick"), "tool": TOOLS, "legs": ("hoe",)},
                 usual={"size": "8", "things": ("beacon",)}, colour="RAL 1006", about="A shovel in front and a digging arm behind that slides from side to side.",
                 starts={"backhoe_8t": ("Backhoe loader, 8 t", {}), "backhoe_6t": ("Backhoe loader, compact", {"size": "6"}), "backhoe_9t": ("Backhoe loader, four large wheels", {"size": "9", "run": "four_hoe_all"})})
