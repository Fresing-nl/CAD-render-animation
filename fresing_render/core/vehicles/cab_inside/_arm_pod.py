"""Wide wrist rest with thumb switches."""
from .driver_controls import box, rod


def draw(ps, mat):
    ps.append(box("ARM POD", "black", (128, 0, 4), (310, 125, 62), 25, 4))
    ps.append(box("ARM PAD", mat, (69, 0, 32), (185, 119, 42), 18, 3))
    for k in (-1, 0, 1):
        ps.append(box("ARM SWITCH", "bezel", (207, k*29, 38), (52, 23, 12), 5, 2))
        ps.append(rod("ARM INDEX", "plate_white", [(219, k*29-6, 44), (219, k*29+6, 44)], 1))
