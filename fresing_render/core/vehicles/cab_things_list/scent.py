"""Pine air freshener."""
from . import Thing


def draw(d):
    d.swing(133)
    d.pipe("ELASTIC", "black", [(0, -6, 78), (0, 0, 133), (0, 6, 78)], 1)
    d.panel("SCENTED CARD", "mark_green", [(-7, 6), (7, 6), (7, 17), (32, 17), (17, 37), (25, 37), (11, 57), (18, 57), (0, 88), (-18, 57), (-11, 57), (-25, 37), (-17, 37), (-32, 17), (-7, 17)], -2, 2)
    d.box("SCENT LABEL", d.tint, (6, 36, 9), (0, 0, 27))


THING = Thing("Pine air freshener", "pillar header visor", (22, 100, 136), draw, swings=True)
