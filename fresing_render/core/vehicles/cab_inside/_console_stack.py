from .driver_controls import box, mm, tilt
from ..cab_room import loft


def build(ps, doors, mat):
    outline = [(-140, 0), (140, 0), (140, 460), (-45, 460)]
    ps.append(loft("SLOPING STACK", mat, [mm([(x, y, z) for x, z in outline]) for y in (-260, 260)]))
    for k in range(4):
        z = 68+k*106
        x = -140+.2065*z
        ps.append(box("CASSETTE", "bezel", (0, 0, 0), (14, 483, 93), 6, 2).moved(tilt(11.66), mm((x, 0, z))))
        ps.append(box("CASSETTE GRIP", "grey", (x-15, 0, z), (19, 175, 21), 9, 2))
