"""Bare shaft casing with split clamp and pinch bolt."""
from .driver_controls import rod


def draw(ps, start, end, mat):
    ps.append(rod("COLUMN TUBE", mat, [start, end], 27.5, 28))
    for k in (.12, .87):
        p = start + (end - start) * k
        ps.append(rod("SHAFT CLAMP", "steel", [p, p + (end-start)*.045], 31, 24))
        ps.append(rod("PINCH BOLT", "alu", [p+[0, -36, 0], p+[0, 36, 0]], 5, 6))
