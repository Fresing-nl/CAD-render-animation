"""The big forklifts and the one for rough ground (task 0891c, group B). Sizes: ``tasks/0891/REF-trucks-big.md``."""
from __future__ import annotations

from types import SimpleNamespace as NS

from ..machine_frame import Klass, Machine, Mount, Plan
from ..machine_parts import truck_big_mast as M


def k(i, tonnes, often, **n):
    return Klass(i, f"{tonnes:g} t", tonnes, n, often)


def arm_room(g, twin, gap=.05) -> float:
    return g.width - 2 * (2 * g.w1 + .03 if twin else g.w1) - gap


def nose_of(g, wide) -> float:
    """The chassis ends behind the lifting cylinders, the mast tilted back."""
    return M.clear(NS(lifts=g.lifts, face=g.face, arm_wide=wide)) - .045


def standard(sizes):
    was = {q.id: q.n["wheelbase"] for q in sizes}
    return lambda g: g.wheelbase - was[g.id]


# --------------------------------------------------------------------------------------------- 10 – 18 t
def h(i, t, often, wb, l2, face, top, r1, w1, r2, w2):
    return k(i, t, often, wheelbase=wb, width=2.545, top=top, face=face, back=l2 - face, r1=r1, w1=w1, r2=r2, w2=w2, tx=-.56, tz=r1 + .46, mz=r1 + .92)


HEAVY = (h("10", 10, 2, 2.96, 4.55, .80, 3.01, .525, .278, .525, .278), h("12", 12, 3, 2.96, 4.62, .83, 3.01, .525, .278, .525, .278), h("14", 14, 1, 2.96, 4.719, .87, 3.035, .562, .305, .562, .305),
         h("16", 16, 3, 3.30, 5.059, .90, 3.035, .562, .305, .562, .305), h("18", 18, 1, 3.30, 5.10, .93, 3.035, .562, .305, .562, .305))
longer = standard(HEAVY)


def heavy(g) -> Plan:
    d = longer(g)
    wide = arm_room(g, True)
    floor = 2 * g.r1 + .30
    x1 = -.10 - .10 * (g.r1 - .525) / .037 * .5
    seat, long = (x1 - .87, 0.0), 1.74
    rear = -g.back - d
    return Plan(rear, nose_of(g, wide), .30, floor, floor + .30, seat, (long, 1.48), (0.0, 0.0, g.r1), wide, g.face,
                mounts={"hood": Mount((rear + .75, 0.0, floor + .27), (0, 0, 1), .6), "back": Mount((rear - .002, 0.0, floor - .05), (-1, 0, 0), .5), "side_l": Mount((-g.r1 - 1.3, g.width / 2, .8), (0, 1, 0), .2)},
                solids=((rear, -g.r1, g.width / 2, .30, floor + .30, False), (seat[0] - long / 2, seat[0] + long / 2 - .2, .74, floor, g.top, False)))


# --------------------------------------------------------------------------------------------- 25 – 45 t
def st(i, t, often, wb, width, top, face, r1, w1):
    deck = 2 * r1 + .07
    return k(i, t, often, wheelbase=wb, width=width, top=top, face=face, back=wb + r1 + .36, r1=r1, w1=w1, r2=r1, w2=w1, tx=-.86, tz=deck - .24, mz=deck + .16)


STEEL = (st("25", 25, 3, 4.25, 3.36, 3.48, 1.13, .685, .365), st("28", 28, 2, 4.50, 3.46, 3.48, 1.15, .685, .365), st("32", 32, 3, 4.75, 3.86, 3.60, 1.24, .745, .420), st("37", 37, 1, 5.00, 4.16, 3.66, 1.27, .745, .420), st("45", 45, 2, 5.50, 4.30, 3.78, 1.40, .810, .480))
long_ = standard(STEEL)


def steel(g) -> Plan:
    wide = arm_room(g, True)
    ship = g.place == "ship_cab"
    deck = 2 * g.r1 + .07
    floor = deck + .36 if not ship else deck - .02
    x1 = -.02
    long = 1.62
    rear = -g.back - long_(g)
    hood = deck + (.40 if ship else .62)
    return Plan(rear, nose_of(g, wide), .34, floor, hood, (x1 - long / 2, 0.0), (long, 1.56), (0.0, 0.0, g.r1), wide, g.face,
                mounts={"hood": Mount((-g.wheelbase + .9, 0.0, hood), (0, 0, 1), .6), "back": Mount((rear - .002, 0.0, deck - .05), (-1, 0, 0), .8), "side_l": Mount((-g.r1 - 1.5, g.width / 2 - .1, .9), (0, 1, 0), .3)},
                solids=((rear, -g.r1, g.width / 2, .34, deck, False), (x1 - long, x1 - .2, .76, floor, floor + 1.5, False)))


MODULES = (Machine(
    "truck_heavy", "Heavy forklift", None, kind=("forklift", "Forklift"), sizes=HEAVY, plan=heavy, steers=("rear",),
    has={"body": ("big_heavy",), "weight": ("heavy_weight",), "drive": ("heavy_diesel",), "run": ("big_twin",), "place": ("heavy_cab",), "arm": ("heavy_mast",), "tool": ("forks_move", "forks", "coil_ram", "clamp_bale", "container_frame", "hook")},
    usual={"size": "16", "things": ("beacon", "work_front", "work_rear")}, colour="RAL 2011", about="Lifts 10 to 18 tonnes: twin tyres in front, the driver's cab in the middle, the engine behind it.", often=1.5,
    starts={"b_heavy_16t": ("Heavy, 16 t, forks that move apart", dict(paint={"scheme": "one", "c1": "RAL 2011"}, size="16", arm_height=4.0, tool_long=2.4, things=["beacon", "work_front", "work_rear"]))}), Machine(
    "truck_steel", "Forklift for steel and stone", None, kind=("forklift", "Forklift"), sizes=STEEL, plan=steel, steers=("rear",),
    has={"body": ("steel_deck",), "weight": ("steel_tail", "steel_flat"), "drive": ("steel_diesel",), "run": ("big_twin",), "place": ("steel_cab", "ship_cab"), "arm": ("steel_mast", "ship_mast"),
         "tool": ("forks_move", "forks", "coil_ram", "clamp_bale", "container_frame", "hook")},
    usual={"size": "32", "things": ("beacon", "work_front", "work_rear")}, colour="RAL 1003", about="Lifts 25 to 45 tonnes: steel, stone blocks, machines. Huge twin tyres, a thick short mast; a low cab for work in ships.", often=1.0,
    starts={"b_steel_32t": ("Steel and stone, 32 t", dict(paint={"scheme": "one", "c1": "RAL 1003"}, size="32", tool_long=2.4, things=["beacon", "work_front", "work_rear"])),
            "b_ship_25t": ("Low one for ships, 25 t", dict(paint={"scheme": "one", "c1": "RAL 5010"}, size="25", place="ship_cab", arm="ship_mast", arm_height=2.0, weight="steel_flat", tool_long=2.4, things=["beacon"]))}),)
