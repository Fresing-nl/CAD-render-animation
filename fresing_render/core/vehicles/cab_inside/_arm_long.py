"""Folding rail with piped top."""
from .driver_controls import box


def draw(ps, mat):
    ps.append(box("ARM RAIL", "black", (142, 0, -9), (324, 62, 38), 15, 3))
    ps.append(box("ARM WELT", "grey", (145, 0, 12), (348, 73, 6), 3))
    ps.append(box("ARM PAD", mat, (145, 0, 29), (355, 75, 35), 16, 4))
