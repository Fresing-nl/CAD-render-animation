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


MODULES = (Machine(
    "truck_heavy", "Heavy forklift", None, kind=("forklift", "Forklift"), sizes=HEAVY, plan=heavy, steers=("rear",),
    has={"body": ("big_heavy",), "run": ("big_twin",), "place": ("heavy_cab",), "arm": ("heavy_mast",), "tool": ("forks_move", "forks", "coil_ram", "clamp_bale", "container_frame", "hook")},
    usual={"size": "16", "things": ("beacon", "work_front", "work_rear")}, colour="RAL 2011", about="Lifts 10 to 18 tonnes: twin tyres in front, the driver's cab in the middle, the engine behind it.", often=1.5,
    starts={"b_heavy_16t": ("Heavy, 16 t, forks that move apart", dict(paint={"scheme": "one", "c1": "RAL 2011"}, size="16", arm_height=4.0, tool_long=2.4, things=["beacon", "work_front", "work_rear"]))}),)
