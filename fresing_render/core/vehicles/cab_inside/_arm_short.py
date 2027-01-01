"""Short fixed pad with a cast elbow."""
from .driver_controls import box, rod


def draw(ps, mat):
    ps.append(rod("ARM ELBOW", "black", [(0, 0, 0), (50, 0, -12), (194, 0, -11)], 19))
    ps.append(box("ARM PAD", mat, (109, 0, 16), (260, 65, 41), 19, 4))
