"""33. Dual outlet plug seated in the accessory socket."""
from . import Thing
from ._draw import print_on


def draw(d):
    d.lathe("SOCKET", "steel", [(0, 1), (19, 1), (19, 25), (16, 27), (0, 27)], sides=16)
    d.lathe("CHARGER", "black", [(0, 26), (12, 26), (12, 34), (16, 40),
            (16, 54), (14, 57), (0, 57)], sides=16)
    d.lathe("BEZEL RING", d.tint, [(15, 49), (16.5, 49), (16.5, 51), (15, 51)], loop=True, sides=16)
    for x in (-5, 5):
        d.box("USB SOCKET", "steel", (6, 14, 1), (x, 0, 57), 0)
        d.box("RECESS", "dark", (5, 13, .2), (x, 0, 57.6), 0)
        d.box("CONTACT TONGUE", "blue_cap", (1, 10, .2), (x+1, 0, 57.8), 0)
    print_on(d, "5V", "paper", (-11, 0, 57), 9, 3, "top")


THING = Thing("Charging adapter", "console centre", (44, 44, 60), draw)
