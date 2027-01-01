from .. import kit
from ._door_card import card, pocket, switches
from .driver_controls import box


def build(ps, v):
    switches(ps, 115)
    pocket(ps, v.panel)
    ps.append(box("ELBOW PAD", v.panel, (-64, -58, 42), (253, 103, 37), 16, 3))
    ps.append(box("RING BRACKET", "black", (150, -9, -114), (56, 22, 92), 6, 2))
    ps.append(kit.revolve("BOTTLE RING", "rubber", [(.045, 0), (.052, 0), (.052, .03), (.045, .03)],
                          40, "z", closed=True).moved(t=(.15, -.055, -.099)))


MODULE = card("shelf_card", "Arm shelf and bottle ring", build)
