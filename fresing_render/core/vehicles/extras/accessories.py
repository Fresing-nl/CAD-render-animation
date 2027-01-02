"""1017f. Cab fittings. The front rail bridges the roof hatch from two
outboard feet. The smaller rear fittings leave the centre of the roof free.
"""
from functools import partial

import numpy as np

from ..chassis._kit import Bench
from ..kit import revolve
from ..parts import bowl, round_lamp
from ..truck_frame import Thing
from . import _mounts as fix


def spot(b, name, x, y, z, radius):
    c = (x+.045, float(y), z)
    b.add(*bowl("DRIVING LIGHT", name, c, radius-.009, .052))
    b.lamps.append(round_lamp(name, "main", c, radius))
    if b.v.near:
        shell = [(0, -.076), (.046, -.072), (radius-.008, -.048), (radius, -.019), (radius, 0), (radius-.006, 0)]
        b.add(revolve("SPOT SHELL", "black", shell, b.v.pick(28, 12, 8), "x").moved(t=c))
        rim = [(radius-.007, -.018), (radius+.002, -.016), (radius+.002, .004), (radius-.008, .006)]
        b.add(revolve("SPOT BEZEL", "chrome", rim, b.v.pick(32, 12, 8), "x").moved(t=c))


def rack(v, style):
    b = Bench(v)
    x = fix.crossbar(b)
    if style in ("sign", "show"):
        for y in (-.43, .43):
            fix.saddle(b, x, y, .177)
        b.block("SIGN CASE", "black", (.088, 1.14, .152), (x, 0, .185), .017)
        b.block("SIGN RIM", "chrome", (.012, 1.122, .138), (x+.043, 0, .185), .006)
        b.lamp("SIGN PANEL", "header_panel", "front_position", (.009, 1.096, .115),
               (x+.050, 0, .185), (1, 0, 0), .004, "white_lamp")
        # A stock pinstripe. No copied name or lettering.
        for sign in (-1, 1):
            for i in range(3):
                b.block("SIGN STRIPE", "body", (.002, .42-i*.065, .011),
                        (x+.055, sign*(.316+i*.0325), .211-i*.026), 0)
    if style in ("show", "round"):
        high = style == "show"
        for k, y in enumerate(np.linspace(-.48, .48, 5 if high else 4)):
            z = .354 if high else .227
            fix.saddle(b, x, float(y), z, .256 if high else .094)
            spot(b, f"driving_{k}", x, y, z, .078 if high else .089)
    if style == "oval":
        for k, y in enumerate((-.475, -.16, .16, .475)):
            fix.saddle(b, x, y, .197)
            b.block("FLOOD SHELL", "black", (.095, .211, .124), (x, y, .197), .043, 3)
            b.block("FLOOD RIM", "chrome", (.04, .20, .11), (x+.032, y, .197), .018, 2)
            b.lamp("FLOOD LENS", f"flood_{k}", "work", (.025, .181, .088),
                   (x+.046, y, .197), (1, 0, 0), .012, "lens_white")
    if style == "strip":
        for y in (-.45, .45):
            fix.saddle(b, x, y, .166)
        b.block("LED HOUSING", "black", (.087, 1.08, .069), (x, 0, .166), .012)
        b.lamp("LED STRIP", "led_row", "main", (.012, 1.035, .047),
               (x+.044, 0, .166), (1, 0, 0), .005, "lens_white")
        if v.close:
            for y in np.linspace(-.49, .49, 35):
                b.block("LED DIVIDER", "black", (.008, .003, .047), (x+.049, float(y), .166), 0)
            for i in range(5):
                b.block("HEAT SINK", "black", (.012, .98, .003), (x-.046, 0, .142+i*.012), 0)
            for s in (-1, 1):
                b.block("END BOOT", "rubber", (.091, .022, .071), (x, .535*s, .166), .005)
    if style == "brow":
        for k, y in enumerate(np.linspace(-.55, .55, 7)):
            b.block("MARKER SOCKET", "black", (.02, .087, .035), (x+.023, float(y), .094), .009)
            b.lamp("BROW LAMP", f"brow_{k}", "front_position", (.012, .071, .024),
                   (x+.033, float(y), .094), (1, 0, 0), .005, "lens_white")
    return b.done()


def aerials(v):
    b = Bench(v)
    for y in (-.64, .64):
        fix.shoe(b, y, .043)
        b.add(revolve("AERIAL BOOT", "rubber", [(0, .096), (.012, .096), (.03, .043), (.03, .037)],
                      12 if v.near else 5, "z").moved(t=(0, y, 0)))
        if v.close:
            for z in np.linspace(.09, .125, 6):
                b.rail("SPRING", "stainless", [(0, y, z), (0, y, z+.004)], .010, 10)
        b.rail("WHIP", "black", [(0, y, .083), (0, y, .128), (-.087, y, .355)], .004)
        b.rail("WHIP TIP", "rubber", [(-.085, y, .35), (-.09, y, .363)], .007)
    return b.done()


def rear_lights(v):
    b = Bench(v)
    for y, side in ((.51, "L"), (-.51, "R")):
        fix.shoe(b, y, .11)
        b.block("WORK LIGHT", "black", (.088, .132, .114), (0, y, .128), .014)
        b.lamp("REAR WORK LIGHT", "rear_flood."+side, "work", (.013, .113, .095),
               (-.046, y, .128), (-1, 0, -.25), .005, "lens_white")
        if v.close:
            b.rail("PIVOT", "steel", [(0, y-.074, .11), (0, y+.074, .11)], .011)
    return b.done()


def front_beacons(v):
    from .on_cab import beacons
    return beacons(v, .64)


def driving(v):
    b = Bench(v)
    z = round(-.062 + v._got.get("lift_bar", 0.), 3)
    if v._got.get("twin"):
        rails = ((-.625, -.30), (.30, .625))
        lamps = (-.55, -.375, .375, .55)
    else:
        rails = ((-.46, .46),)
        lamps = (-.30, -.10, .10, .30)
    for y in (-.40, .40):
        fix.plate(b, y, z, .117, wire=True)
    for left, right in rails:
        b.rail("BUMPER RAIL", "stainless", [(.11, left, z), (.11, right, z)], .021)
    for k, y in enumerate(lamps):
        fix.saddle(b, .11, y, z+.102, z)
        spot(b, f"low_{k}", .11, y, z+.102, .073)
    return b.done()


def pins(v):
    b = Bench(v)
    for k, y in enumerate((-.36, -.18, .18, .36)):
        fix.plate(b, y, .025, .018, wire=True)
        b.block("PIN LAMP HOUSING", "black", (.026, .112, .049), (.019, y, .025), .01)
        b.lamp("PIN LAMP", f"pin_{k}", "front_position", (.012, .09, .03),
               (.033, y, .025), (1, 0, 0), .005, "lens_white")
    return b.done()


def ends(y, w):
    return ((-y-w, -y+w, -.08, .08), (y-w, y+w, -.08, .08))


MODULES = (
    *(Thing(key, label, partial(rack, style=style), weight=0, where="roof", mount="roof_front",
            high=lambda v, h=h: h, area=lambda v: ((-.755, .755, -.08, .08),))
      for key, label, style, h in (
          ("round_spots", "Four round driving lights", "round", .318),
          ("oval_floods", "Oval work lights", "oval", .259),
          ("led_rail", "LED driving strip", "strip", .202),
          ("roof_sign", "Light box", "sign", .261),
          ("show_sign", "Light box with five spots", "show", .434),
          ("brow_rail", "Marker rail", "brow", .123))),
    Thing("cb_whips", "Twin radio aerials", aerials, weight=0, where="roof", mount="roof_rear",
          high=lambda v: .363, area=lambda v: ends(.64, .045)),
    Thing("rear_floods", "Rear work lights", rear_lights, weight=0, where="roof", mount="roof_rear",
          high=lambda v: .185, area=lambda v: ends(.51, .08)),
    Thing("front_beacons", "Front roof beacons", front_beacons, weight=0, where="roof", mount="roof_front",
          gives=("beacon",), high=lambda v: .177, area=lambda v: ends(.64, .08)),
    Thing("low_spots", "Bumper driving lights", driving, weight=0, where="front", mount="bumper",
          room=lambda v: .17, area=lambda v: ((-.635, .635, -.11, .12),)),
    Thing("pin_lights", "Grille markers", pins, weight=0, where="front", mount="grille",
          room=lambda v: .04, area=lambda v: ((-.42, .42, -.055, .065),)),
)
