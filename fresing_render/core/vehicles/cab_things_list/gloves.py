"""Work gloves."""
from . import Thing


def draw(d):
    for s in (-1, 1):
        y = s*58
        d.box("LEATHER PALM", "cab_honey", (88, 82, 28), (-19, y, 15), 13, 3)
        d.box("KNIT CUFF", d.tint, (41, 79, 24), (-76, y, 13), 9)
        for j in range(4):
            length = (64, 77, 70, 53)[j]
            d.box("FINGER", "cab_honey", (length, 19, 21), (18+length/2, y+s*(j*20-30), 13), 9)
        d.pipe("THUMB", "cab_honey", [(-36, y-s*31, 14), (3, y-s*48, 14), (29, y-s*45, 17)], 9)


THING = Thing("Work gloves", "console bunk floor", (202, 216, 36), draw)
