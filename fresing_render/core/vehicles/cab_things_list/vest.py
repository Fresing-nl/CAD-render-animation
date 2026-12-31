"""Folded hi-vis vest."""
from . import Thing


def draw(d):
    d.box("FOLDED VEST", "cab_saffron", (202, 219, 40), (0, 0, 21), 17)
    for y in (-68, 68):
        d.box("REFLECTIVE TAPE", "reflector", (180, 34, 3), (0, y, 41))
    d.pipe("ZIP", "dark", [(-92, 0, 40), (91, 0, 40)], 2)
    d.box("ZIP PULL", d.tint, (19, 9, 4), (75, 0, 43))
    for x in (-65, -45):
        d.box("WAIST BAND", "cab_cream", (12, 206, 3), (x, 0, 44))


THING = Thing("Folded hi-vis vest", "console bunk", (210, 225, 57), draw)
