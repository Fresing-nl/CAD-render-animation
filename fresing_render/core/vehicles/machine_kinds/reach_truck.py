"""Reach trucks, 1.4 to 2.5 t (task 0891c). Sizes: ``tasks/0891/REF-machines.md`` c."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan


def n(wheelbase, out, r1, w1):
    return {"wheelbase": wheelbase, "width": 1.27, "top": 2.11, "l2": out, "r1": r1, "w1": w1, "r2": .180, "w2": .130}


SIZES = (Klass("1_4", "1.4 t", 1.4, n(1.36, 1.31, .1425, .100), 2), Klass("1_6", "1.6 t", 1.6, n(1.453, 1.293, .1425, .100), 5), Klass("2", "2 t", 2.0, n(1.48, 1.40, .1575, .106), 3), Klass("2_5", "2.5 t", 2.5, n(1.58, 1.473, .175, .110), 1))


def plan(g) -> Plan:
    W = g.width
    rear = -g.wheelbase - (.221 if g.id == "1_6" else .235)
    face = rear + g.l2 + (g.wheelbase - {k.id: k.n["wheelbase"] for k in SIZES}[g.id])
    s = .80 + .12 * (g.lifts - 1.4)
    x3 = face - .064 - .040 * s - .018 - (.115 + .015 * (g.lifts - 1.4)) - .115
    x2 = x3 - .244
    x1 = rear + .22
    return Plan(rear, x3, .06, .38, .99, ((x1 + x2) / 2, -.22), (x2 - x1, W - .1), (0.0, 0.0, .1), W - .37, face, carriage=.77, tool_wide=min(.80, W - .47),
                mounts={"back": Mount((rear - .002, 0.0, .86), (-1, 0, 0), .35), "side_l": Mount((x3 - .14, W / 2 - .002, .80), (0, 1, 0), .10)}, solids=((rear, x3, W / 2, .06, .98, False), (rear, x3, W / 2, .98, 2.11, False), (x3, g.r1 + .07, (W / 2 - .20, ), .0, 2 * g.r1 + .075, False)))


MODULE = Machine(
    "reach_truck", "Reach truck", None, full=True, kind=("forklift", "Forklift"), sizes=SIZES, plan=plan, steers=("rear",), tyres=("poly",),
    has={"body": ("reach",), "run": ("reach_wheels",), "place": ("reach_seat",), "arm": ("reach_mast",), "tool": ("forks",)},
    usual={"size": "1_6", "things": ("beacon",)}, colour="RAL 3020", about="Stacks pallets high in narrow aisles: its mast slides out between two legs, the driver sits sideways.", often=2.5,
    starts={"reach_1_6t": ("Reach truck, 1.6 t", dict(size="1_6", arm_height=7.0, tool_long=1.15, tool_spread=.36, tool_guard="yes")), "reach_2_5t": ("Reach truck, 2.5 t, high", dict(paint={"scheme": "one", "c1": "RAL 2003"}, size="2_5", arm_height=9.5, tool_long=1.15))})
