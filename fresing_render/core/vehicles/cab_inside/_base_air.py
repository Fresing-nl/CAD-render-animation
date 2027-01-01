"""The existing spring, slide, shock, gaiters and adjuster travel."""
from . import seats


def draw(v, width, hand, out, doors, clearance):
    travel = seats._suspension(v, width, hand, out, doors, clearance)
    for p in out:
        if p.mat == "bellows":
            p.mat = v.frame
    return travel
