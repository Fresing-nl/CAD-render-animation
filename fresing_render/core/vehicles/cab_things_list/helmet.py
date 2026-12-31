"""Safety helmet."""
from . import Thing


def draw(d):
    d.oval("BRIM", "cab_saffron", (140, 113, 9), (4, 0, 10))
    d.lathe("HARD HAT", "cab_saffron", [(0, 10), (107, 10), (104, 60), (96, 95), (81, 118), (55, 136), (0, 147)], (-9, 0, 0))
    for y in (-24, 0, 24):
        d.pipe("CROWN RIDGE", "cab_honey", [(-101, y, 83), (-80, y, 119), (-40, y, 142), (-9, y, 146), (32, y, 140), (70, y, 118), (88, y, 77)], 6, 10)
    d.box("LAMP CLIP", d.tint, (13, 35, 38), (91, 0, 48), 3)


THING = Thing("Safety helmet", "console bunk", (295, 233, 163), draw)
