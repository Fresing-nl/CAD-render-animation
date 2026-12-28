"""Loaders with one arm in the middle (task 0891f, round 2): the small yard loader, 1 to 3 t, and the bigger one whose arm slides out, 5 and 7 t. Both bend in the middle.
Sizes: ``tasks/0891/REF-yard-loader.md``."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan


def y(wheelbase, width, top, rear, face, r, tw, ax, az, out):
    return {"wheelbase": wheelbase, "width": width, "top": top, "rear": rear, "face": face, "r1": r, "w1": tw, "r2": r, "w2": tw, "ax": ax, "az": az, "out": out}


YARD = (Klass("1", "1.3 t", 1.3, y(1.20, 1.00, 2.10, -2.12, .62, .30, .22, -.33, 1.26, .40), 1), Klass("2", "2.3 t", 2.3, y(1.468, 1.10, 2.26, -2.55, .68, .36, .27, -.45, 1.42, .50), 4), Klass("3", "3.2 t", 3.2, y(1.65, 1.33, 2.38, -2.90, .80, .42, .32, -.46, 1.58, .55), 2))
TELE = (Klass("5", "5 t", 5.0, y(2.19, 1.75, 2.45, -3.72, 1.40, .50, .38, -.60, 1.66, .75), 2), Klass("7", "7 t", 7.0, y(2.50, 2.14, 2.70, -4.25, 1.55, .60, .46, -.70, 1.90, .85), 3))
TOOLS = ("bucket", "forks", "forks_move", "forks_turn", "clamp_bale", "bale_spikes", "pipe_grab", "jib", "hook", "broom", "plough")


def plan(big):
    def do(g) -> Plan:
        wb, W, r = g.wheelbase, g.width, g.r1
        k = r / .36
        under = .20 * k if not big else .22 * k
        floor = max(2 * r - .06, .68) if not big else 2 * r - .20
        waist = -wb / 2
        room = (1.22 * (wb / 1.468) ** .5, min(W - .06, 1.02)) if not big else (1.40, min(.62 * W, 1.20))
        seat = (waist + (-.03 - max(0, .36 - r) if not big else -.06) - room[0] / 2, 0.0)
        back = seat[0] - room[0] / 2
        deck = floor + .50 if not big else floor + .50 * (g.top - floor)
        mounts = {"back": Mount((g.rear + (.004 if not big else .02), 0.0, under + .30 * k), (-1, 0, 0), W * .16), "hood": Mount(((back + g.rear) / 2 + .04, 0.0, deck + .008), (0, 0, 1), W * .20)}
        return Plan(g.rear, r + .04, under, floor, deck, seat, room, (g.ax, 0.0, g.az), .26 * k ** .5 if not big else .22 * k, g.face, waist=waist, mounts=mounts, exhaust=(back - .16, -.26 * W, deck + (.30 if big else .10)),
                    solids=((-wb - r, r, W / 2, 0.0, 2 * r, False), (back, seat[0] + room[0] / 2, room[1] / 2, floor, g.top, False)))
    return do


HAS = {"drive": ("diesel", "electric"), "run": ("four_yard", "four_block"), "coupler": ("", "quick"), "tool": TOOLS}
MODULES = (
    Machine("yard_loader", "Yard loader", None, kind=("yard_loader", "Yard loader"), sizes=YARD, plan=plan(False), steers=("bent",), tyres=("air", "foam"), has={"body": ("yard",), "place": ("yard_roof", "yard_cab"), "arm": ("yard", "tele"), **HAS},
            usual={"size": "2"}, colour="RAL 3001", about="A small loader for farms, streets and gardens; it bends in the middle to steer.",
            starts={"yard_2t": ("Yard loader, 2.3 t", {}), "yard_2t_cab": ("Yard loader with a cab, 2.3 t", {"place": "yard_cab"}), "yard_1t": ("Yard loader, 1.3 t", {"size": "1"}), "yard_3t": ("Yard loader, 3.2 t", {"size": "3", "place": "yard_cab"}), "yard_3t_tele": ("Yard loader, its arm slides out, 3.2 t", {"size": "3", "arm": "tele"})}),
    Machine("tele_loader", "Wheel loader with an arm that slides out", None, kind=("tele_loader", "Wheel loader with an arm that slides out"), sizes=TELE, plan=plan(True), steers=("bent",), tyres=("air", "foam"), has={"body": ("tele",), "place": ("tele_cab",), "arm": ("tele",), **HAS},
            usual={"size": "7", "things": ("beacon",)}, colour="RAL 6018", about="Loads higher and further than a wheel loader of its size.",
            starts={"tele_loader_7t": ("Wheel loader, its arm slides out, 7 t", {}), "tele_loader_5t": ("Wheel loader, its arm slides out, 5 t", {"size": "5"})}))
