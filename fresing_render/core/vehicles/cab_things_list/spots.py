"""46. Twin roof spots under a common fixing strip."""
from . import Thing
from ._draw import screw


def draw(d):
    d.box("ROOF FLANGE", d.tint, (62, 187, 6), (0, 0, 26), 3)
    lenses = []
    for y in (-54, 54):
        d.lathe("TRIM RING", "steel", [(21, 5), (26, 5), (28, 8), (28, 23), (20, 23)], (0,y,0), loop=True)
        d.lathe("CONE", "reflector", [(0, 19), (21, 6), (22, 6), (22, 22), (0, 22)], (0,y,0))
        lenses.append(d.pipe("LENS", "lens_white", [(0,y,9), (0,y,18)], 16, 16))
        screw(d, (0, y*1.6, 23), (0, 0, -1))
    d.lamp("cab_spots", lenses, aim=(0, 0, -1))


THING = Thing("Twin roof spots", "roof header", (67, 194, 31), draw, powered=True)
