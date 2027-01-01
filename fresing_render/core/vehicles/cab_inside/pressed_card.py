from ._door_card import card
from .driver_controls import box


def build(ps, v):
    ps.append(box("PRESSING", v.panel, (0, -10, -69), (462, 21, 368), 10, 3))
    for k in range(4):
        ps.append(box("PRESSED FLUTE", v.panel, (0, -21, -68-38*k), (385, 8, 19), 4, 2))
    ps.append(box("INSET GRIP", "dark", (0, -21, 31), (198, 7, 48), 3, 2))


MODULE = card("pressed_card", "Pressed flat", build)
