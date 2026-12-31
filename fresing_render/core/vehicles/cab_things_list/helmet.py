"""Safety helmet."""
from .. import kit
from . import Thing
from ._draw import print_on, screw


def draw(d):
    brim = kit.circle(.004, 0, .14, 48)
    brim[:, 1] *= 113/140
    d.parts.append(kit.plate("BRIM", "cab_saffron", brim, kit.TOP, .0019, .005,
                             holes=(kit.circle(-.009, 0, .095),)))
    d.lathe("SWEATBAND", "black", [(91, 5), (97, 5), (97, 26), (91, 26)], (-9, 0, 0), loop=True)
    for x, y in ((-9, 93), (-9, -93), (84, 0), (-102, 0)):
        d.pipe("SUSPENSION", "grey", [(x, y, 19), (x, y, 42), (-9, 0, 109)], 5)
    d.lathe("HARD HAT", "cab_saffron", [(104, 4), (107, 4), (104, 60), (96, 95), (81, 118), (55, 136), (0, 147), (0, 144), (54, 133), (79, 116), (93, 94), (101, 59)], (-9, 0, 0), loop=True)
    for y in (-24, 0, 24):
        d.pipe("CROWN RIDGE", "cab_honey", [(-101, y, 83), (-80, y, 119), (-40, y, 142), (-9, y, 146), (32, y, 140), (70, y, 118), (88, y, 77)], 4, 10)
    d.box("LAMP CLIP", d.tint, (13, 35, 38), (91, 0, 48), 3)
    for s in (-1, 1):
        d.box("HARNESS ANCHOR", "black", (48, 9, 13), (-29, 103*s, 31), 2)
        for x in (-44, -15):
            screw(d, (x, 107*s, 31), (0, s, 0))
        for x in range(-48, 24, 14):
            d.box("VENT", "case_black", (9, 4, 4), (x, s*(99-(x+9)**2/197), 75), 1.8)
    d.box("INSPECTION LABEL", "sign_white", (2, 53, 24), (-115, 0, 41), 1)
    print_on(d, "06 / 28", "black", (-116, 0, 41), 40, 10)


THING = Thing("Safety helmet", "console bunk", (295, 233, 163), draw)
