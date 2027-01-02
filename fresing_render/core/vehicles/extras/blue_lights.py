"""Blue lights on the cab of a fire engine or a rescue truck (task 0894d): a light bar over the whole roof, two domes, flashers in the grille.

Only on a body that says ``gives=("emergency",)``: blue belongs to the fire service, the police and ambulances. They are never on by themselves: the lamps' own
state "Working" turns them."""
from __future__ import annotations

from ..chassis._kit import Bench
from . import _mounts as fix
from dataclasses import replace
from ..kit import TOP, plate, rbox, revolve, rounded
from ..spec import Field, Option
from ..parts import tagged
from ..truck_frame import Thing
from ...lamps import Lamp

ONLY = (("emergency", "Blue lights belong on emergency vehicles only: fire, rescue, police, ambulance"),)


def bar(v):
    """A flat bar: a blue lens at each end round the corner, coloured or black lids between them, its feet."""
    b, n = Bench(v), 4 if v.close else 2 if v.near else 1
    y0, y1, z0, z1, x = .36, (v.half or .80) - .006, .055, .165, .125
    o = rounded([(-x, y0), (x, y0), (x, y1 - .10), (x - .13, y1), (-x + .02, y1), (-x, y1 - .04)], .035, n)
    p = tagged(plate("BLUE LIGHT BAR", "lens_blue", o, TOP, z0, z1, .016 if v.near else 0), "bar_blue.L", "face")
    foot = rounded([(-x - .006, 0), (x + .006, 0), (x + .006, y1 - .10), (x - .13, y1 + .006), (-x + .02, y1 + .006), (-x - .006, y1 - .04)], .035, n)
    parts = [p, plate("BLUE LIGHT BAR BASE", "black", foot, TOP, z0 - .022, z0 + .004, 0)]
    if v.near:
        parts += [rbox("BLUE LIGHT BAR FOOT", "black", (.20, .07, .05), (0, .62, .022), .012, 1), rbox("BLUE LIGHT BAR JOINT", "black", (2 * x + .006, .035, z1 - z0 + .004), (0, y0 - .01, (z0 + z1) / 2), .014, 1)]
        parts += [rbox("BLUE LIGHT ROW", "reflector", (.006, y1 - y0 - .20, .045), (x - .028, (y0 + y1) / 2 - .06, (z0 + z1) / 2), 0, 0)] if v.close else []
    b.pair(parts, [Lamp("bar_blue.L", "beacon_blue", (x, (y0 + y1) / 2, (z0 + z1) / 2), (1.0, 0.0, 0.0), y1 - y0, z1 - z0)])
    mid = {"red": "red_hose", "white": "plate_white", "black": "black"}.get(v.lid, "red_hose")
    b.add(rbox("BLUE LIGHT BAR LID", mid, (2 * x - .01, 2 * y0 - .05, z1 - z0 - .008), (0, 0, (z0 + z1) / 2), .022, 2 if v.close else 1))
    # Carry the centre forward so the hatch can still lift.
    dx = v._got.get("advance", .14) + .043
    b.out = [p.moved(t=(dx, 0, .02)) for p in b.out]
    b.lamps = [replace(l, at=(l.at[0]+dx, *l.at[1:])) for l in b.lamps]
    for y in (-.62, .62):
        fix.shoe(b, y, .04)
        b.rail("BRIDGE", "black", [(0, y, .035), (dx, y, .035)], .016)
    return b.done()


def domes(v):
    b, y = Bench(v), .66
    n = 28 if v.close else 16 if v.near else 6
    parts = [revolve("BLUE BEACON", "black", [(0, 0), (.080, 0), (.080, .035), (0, .035)][::-1], n, "z").moved(t=(0, y, 0)),
             tagged(revolve("BLUE BEACON", "lens_blue", [(0, .185), (.050, .180), (.070, .150), (.074, .035)], n, "z").moved(t=(0, y, 0)), "blue.L", "lens" if v.near else "face")]
    if v.near:
        parts.append(tagged(revolve("BLUE BEACON", "white_lamp", [(0, .13), (.024, .13), (.024, .04)], 10, "z").moved(t=(0, y, 0)), "blue.L", "source"))
    for side in (-y, y):
        fix.shoe(b, side, .032)
    parts = [p.moved(t=(0, 0, .027)) for p in parts]
    b.pair(parts, [Lamp("blue.L", "beacon_blue", (0.0, y, .137), (1.0, 0.0, 0.0), .15, .15)])
    return b.done()


def flashers(v):
    """Two flat blue lamps in the grille."""
    b = Bench(v)
    b.pair([rbox("BLUE FLASHER CASE", "black", (.034, .17, .062), (.016, .34, 0), .010, 1)])
    b.lamp("BLUE FLASHER", "grille_blue.L", "beacon_blue", (.010, .145, .040), (.036, .34, 0), (1, 0, 0), .004 if v.near else 0, "lens_blue", both=True)
    for y in (-.34, .34):
        fix.plate(b, y, 0, .015, wire=True)
    return b.done()


O = Option
MODULES = (
    Thing("blue_bar", "Blue light bar", bar, version=2, weight=0, where="roof", mount="roof_front", gives=("blue",), needs=ONLY, high=lambda v: .19, area=lambda v: ((-(v.half or .8), v.half or .8, -(v.deep or .1), v.deep or .1),), asks=("half", "deep"),
          fields=(Field("lid", "Between the lamps", (O("red", "Red", 6), O("white", "White", 2), O("black", "Black", 2))),)),
    Thing("blue_beacons", "Blue beacons", domes, version=2, weight=0, where="roof", mount="roof_front", gives=("blue",), needs=ONLY, high=lambda v: .212, area=lambda v: ((-.74, -.58, -.08, .08), (.58, .74, -.08, .08))),
    Thing("blue_grille", "Blue lamps in the grille", flashers, version=2, weight=0, where="front", mount="grille", gives=("blue",), needs=ONLY, area=lambda v: ((-.44, -.24, -.05, .05), (.24, .44, -.05, .05)), room=lambda v: .045),
)
