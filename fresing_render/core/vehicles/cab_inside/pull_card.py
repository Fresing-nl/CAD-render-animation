from ._door_card import card, pocket, switches
from .driver_controls import rod


def build(ps, v):
    pocket(ps, v.panel)
    switches(ps, 80)
    ps.append(rod("MOULDED PULL", v.panel, [(-135, -1, 88), (-121, -59, 86), (44, -59, 86), (72, -1, 88)], 15, 16))


MODULE = card("pull_card", "Moulded pull and pocket", build)
