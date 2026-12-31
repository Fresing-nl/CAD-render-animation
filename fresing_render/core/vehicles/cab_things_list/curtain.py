"""Short gathered curtain."""
from . import Thing


def draw(d):
    d.pipe("CURTAIN ROD", "cab_nickel", [(0, -109, 174), (0, 109, 174)], 4)
    for j in range(11):
        y = (j-5)*19
        path = [(0, y, 173), (9*(-1)**j, y, 131), (-4, y*.7, 67), (12*(-1)**j, y*.91, 10)]
        d.pipe("PLEAT", d.tint, path, 12, 10)
        d.pipe("GOLD HEM", "cab_honey", [(path[-1][0], y*.91, 8), (path[-1][0], y*.91, 15)], 12.5)
    d.box("TIE BACK", "cab_cream", (33, 161, 17), (-4, 0, 67), 7)


THING = Thing("Short gathered curtain", "pillar header visor", (56, 227, 180), draw)
