"""The wheel loader, small to large (task 0891f): 5, 12, 20 and 52 t, today's and one of the nineties. Sizes: ``tasks/0891/REF-machines.md`` f."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan


def w(wheelbase, width, top, rear, face, r, tw, ax, az):
    return {"wheelbase": wheelbase, "width": width, "top": top, "rear": rear, "face": face, "r1": r, "w1": tw, "r2": r, "w2": tw, "ax": ax, "az": az}


SIZES = (Klass("5", "5 t", 5.0, w(2.10, 1.80, 2.50, -3.30, 1.35, .52, .38, -.55, 1.80), 2), Klass("12", "12 t", 12.0, w(3.00, 2.43, 3.27, -4.45, 1.80, .67, .50, -.62, 1.80), 3), Klass("20", "20 t", 20.0, w(3.20, 2.67, 3.38, -4.90, 2.02, .78, .60, -.70, 2.05), 3),
         Klass("52", "52 t", 52.0, w(4.30, 4.10, 4.18, -6.90, 2.65, 1.02, .90, -.92, 2.62), 1))
TOOLS = ("bucket", "forks", "forks_move", "forks_turn", "clamp_bale", "coil_ram", "bale_spikes", "pipe_grab", "jib", "hook", "container_frame", "broom", "plough")


def plan(g) -> Plan:
    wb, W, r = g.wheelbase, g.width, g.r1
    s, k = r / .75, r / .67
    under = .45 * s + .05
    floor = 2 * r + .16
    waist = -wb / 2
    room = (1.50 * min(1.12, .62 * s + .42), min(1.62, W * .585))
    seat = (waist + .375 * s - room[0] / 2, 0.0)                      # its nose stands over the hinge: that is where one sees the bucket from
    deck = floor + .43 * (g.top - floor) + .02
    back = seat[0] - room[0] / 2
    if g.top < 2.8:                                                   # a compact one: low between its wheels, the cab nearly as wide as the machine, a tall pipe
        floor = 2 * r + .085
        room, deck = (1.42, .765 * W), 1.60 / 2.485 * g.top
        seat = (waist + .04 - room[0] / 2, 0.0)
        back = seat[0] - room[0] / 2
    mounts = {"back": Mount((g.rear + .018, 0.0, under + .12), (-1, 0, 0), W * .20), "hood": Mount((back - .5 * s, 0.0, deck - .12 * k * (.5 * s - .035) / (back - .035 - g.rear - .45 * k) - .004), (0, 0, 1), W * .16)}
    return Plan(g.rear, r + .10 * s, under, floor, deck, seat, room, (g.ax, 0.0, g.az), min(W - 2 * g.w1 - .20, 1.15 * s), g.face, waist=waist, axle_roll=3.0 if g.lifts == 20 else 0., mounts=mounts, exhaust=(back - .26, -.30, deck + .37) if g.top < 2.8 else (back - .30 * s, -.24 * s, deck - .04 + .12 * max(0, s - 1)), solids=((-wb - r, r, W / 2, 0.0, 2 * r, False), (back, seat[0] + room[0] / 2, room[1] / 2, floor, g.top, False)))


MODULE = Machine("wheel_loader", "Wheel loader", None, kind=("wheel_loader", "Wheel loader"), sizes=SIZES, plan=plan, steers=("bent",), tyres=("air", "foam"), version=2,
                 has={"body": ("loader", "loader_old"), "drive": ("diesel", "electric"), "run": ("four_block", "four_old"), "place": ("loader_cab", "loader_cab_old"), "arm": ("loader",), "coupler": ("", "quick"), "tool": TOOLS},
                 usual={"size": "12", "things": ("beacon",)}, colour="RAL 1004", about="Scoops and carries; it bends in the middle to steer.",
                 starts={"loader_12t": ("Wheel loader, 12 t", {}), "loader_5t": ("Wheel loader, 5 t", {"size": "5"}), "loader_20t": ("Wheel loader, 20 t", {"size": "20"}), "loader_52t": ("Wheel loader, 52 t", {"size": "52"}),
                         "loader_old": ("Wheel loader of the nineties, 12 t", {"body": "loader_old", "place": "loader_cab_old", "run": "four_old"})})
