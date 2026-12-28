"""Bogies, single axles, wheelsets, beams, stands as plain shapes (task 0905a). Sizes: ``tasks/0905/REF-trains.md``, "Under it and between"."""
from __future__ import annotations

from ..train_frame import Field, Gear, Number, Option, Shape
from ..trains._kit import Bench

WIDE = (1.435, 1.52, 1.668)
NARROW = (1.0, 1.067)
YES = Field("motor", "Motors", (Option("no", "No"), Option("yes", "Yes")))


def wheelset(v):
    """Turns as one: x = z = 0 is its axle. Rim 135 mm wide, flange 28 mm high; backs of the flanges 1,360 mm apart on 1,435 mm track."""
    s, r, back = Bench(v), v.wheel_r, (v.gauge - .075) / 2
    n = (64, 32, 12)
    flange = r + .028
    for side in (1, -1):
        prof = [(.09, 0), (r - .07, 0), (flange, .004), (flange, .022), (r + .004, .034), (r - .003, .135), (r - .07, .135), (.09, .11)]
        s.drum("WHEEL", "castiron", [(a, side * (back + b)) for a, b in (prof if side > 0 else prof[::-1])], (0, 0, 0), "y", n)
        if v.near:
            s.drum("WHEEL TREAD", "steel", [(q, side * (back + b)) for q, b in ((r + .0045, .036), (r - .0025, .134))][::side], (0, 0, 0), "y", n)
    s.drum("AXLE", "castiron", [(.0, -back - .3), (.075, -back - .3), (.085, 0), (.075, back + .3), (.0, back + .3)], (0, 0, 0), "y", (24, 12, 6))
    if v.driven and v.near:
        s.drum("GEAR CASE", "chassis", [(0, .16), (r * .62, .16), (r * .62, .36), (0, .36)], (0, 0, 0), "y", (32, 18, 8))
    if v.close:                                                       # (marks that show it turn)
        for k in range(3):
            s.box("WHEEL MARK", "plate_white", (-.02, .02), (back + .134, back + .137), (r - .06, r - .01), 0, 0)
    return s.ready()


def beam(v):
    """A bridge over two bogies: it carries the body in its middle."""
    s, L = Bench(v), v.spread
    top = v.gear_high + .28
    s.box("BRIDGE BEAM", "chassis", (-L / 2 - .35, L / 2 + .35), (-.42, .42), (v.gear_high + .02, top), .03)
    for k in (-1, 1):
        s.box("BRIDGE PIVOT", "steel", (k * L / 2 - .2, k * L / 2 + .2), (-.25, .25), (v.gear_high - .04, v.gear_high + .03), .01, 1)
    return s.ready()


def stand(v):
    """The stand for a trailer's king pin; z = 0 the wagon's floor."""
    s, h = Bench(v), max(.2, v.stand_z)
    for y in (.45, -.45):
        s.side("PIN STAND", "yellow_hose", [(-.32, 0), (.32, 0), (.12, h - .06), (-.12, h - .06)], y - .03, y + .03)
    s.box("PIN PLATE", "steel", (-.3, .3), (-.5, .5), (h - .06, h), .01, 1)
    return s.ready()


def bogie(outside=True, bolster=True, springs=True):
    """A bogie drawn from its axles: side frames outside (or inside) the wheels, a cross beam, axle boxes."""
    def make(v):
        s, r = Bench(v), v.wheel_r
        xs, top = v.axles_x, v.gear_high
        a, b = xs[-1] - .42, xs[0] + .42
        y = v.gauge / 2 + (.27 if outside else -.21)
        mid = (xs[0] + xs[-1]) / 2
        low, high = r + .08, min(top, r + .42)
        s.side("BOGIE SIDE", "chassis", [(a, r - .02), (a + .5, r - .02), (mid - .5, low - .22), (mid + .5, low - .22), (b - .5, r - .02), (b, r - .02), (b, high - .1), (mid + .7, high - .12), (mid + .5, high - .24),
                                         (mid - .5, high - .24), (mid - .7, high - .12), (a, high - .1)] if len(xs) > 1 else [(a, r), (b, r), (b - .1, high), (a + .1, high)], y - .06, y + .06, .008, both=True)
        s.boxes += [((b - a, .12, high - r + .1), ((a + b) / 2, k * y, (r + high) / 2)) for k in (1, -1)][:1 if len(xs) > 3 else 2]
        for x in xs:
            s.box("AXLE BOX", "castiron", (x - .15, x + .15), (y - .09, y + .11), (r - .15, r + .15), .03, both=True)
            if springs and v.near and len(xs) < 4:
                for d in (-.24, .24):
                    s.box("COIL SPRING", "steel", (x + d - .06, x + d + .06), (y - .06, y + .06), (r + .0, r + .2), .05, both=True)
        if bolster:
            s.box("BOLSTER", "chassis", (mid - .3, mid + .3), (-y, y), (high - .3, top - .03), .02)
            s.drum("PIVOT", "steel", [(0, 0), (.24, 0), (.24, .05), (0, .05)], (mid, 0, top - .05), "z", (32, 20, 8))
        if len(xs) > 1:
            for x in (a + .05, b - .05):
                s.box("BOGIE HEAD BEAM", "chassis", (x - .05, x + .05), (-y, y), (high - .24, high - .12), .01, 1)
        return s.ready()
    return make


def two(d):
    return lambda v: (d / 2, -d / 2)


def three(d):
    return lambda v: (d / 2, 0.0, -d / 2)


def even(n, step):
    return lambda v: tuple(step * ((n - 1) / 2 - k) for k in range(n))


def moved(v):
    return tuple(range(9)) if v.motor == "yes" else ()


def every(v):
    return tuple(range(9))


def at_axles(v):
    """The axles of a stiff frame: evenly between the outer two."""
    n, w = int(v.axles), v.base or 1.65 * (int(v.axles) - 1)
    return tuple(round(w / 2 - w * k / (n - 1), 4) for k in range(n))


ASKS = ("axles_x", "wheel_r", "gauge", "gear_high")
G = dict(asks=ASKS, close=False)
WAGON = ("rail_wagon",)
SEATS = ("rail_coach", "rail_metro")

MODULES = (
    Shape("wheelset", "Wheelset", wheelset, asks=("wheel_r", "gauge", "driven")),
    Shape("beam", "Bridge beam", beam, asks=("spread", "gear_high"), mass=2.6, close=False),
    Shape("stand", "Stand for a king pin", stand, asks=("stand_z",), mass=.4, close=False),
    # ---- goods wagons
    Gear("goods", "Bogie, two axles", bogie(), weight=9, kinds=WAGON, axles=two(1.8), wheel=lambda v: .46, half=lambda v: 1.625, high=.925, load=22.5, speed=120, mass=4.7, **G),
    Gear("goods_low", "Bogie, two axles, small wheels", bogie(), weight=1, kinds=WAGON, axles=two(1.8), wheel=lambda v: .365, half=lambda v: 1.55, high=.72, load=16, speed=120, mass=4.1, **G),
    Gear("goods_three", "Bogie, three axles", bogie(), weight=1, kinds=WAGON, axles=three(3.4), wheel=lambda v: .46, half=lambda v: 2.4, high=.96, load=22.5, speed=100, mass=7.6, bend=80, **G),
    Gear("goods_four", "Bogie, four axles", bogie(), weight=.1, kinds=WAGON, axles=even(4, 1.4), wheel=lambda v: .46, half=lambda v: 2.7, high=.98, load=22.5, speed=100, mass=11.0, bend=120, **G),
    Gear("goods_five", "Bogie, five axles", bogie(), weight=.1, kinds=WAGON, axles=even(5, 1.35), wheel=lambda v: .46, half=lambda v: 3.3, high=.98, load=22.5, speed=100, mass=13.8, bend=120, **G),
    Gear("single", "One axle in guides", bogie(bolster=False), weight=3, kinds=WAGON, axles=lambda v: (0.0,), wheel=lambda v: .46, half=lambda v: .65, high=.95, load=22.5, speed=120, mass=1.9, bend=75, **G),
    Gear("us_goods", "Bogie, two axles, for 32.5 t", bogie(springs=False), weight=.5, kinds=WAGON, axles=two(1.778), wheel=lambda v: .457, half=lambda v: 1.5, high=.95, load=32.5, speed=112, mass=4.4, gauges=(1.435,), **G),
    Gear("narrow_goods", "Bogie for narrow track", bogie(), weight=.2, kinds=WAGON, axles=two(1.5), wheel=lambda v: .375, half=lambda v: 1.3, high=.78, load=16, speed=80, mass=3.0, bend=50, gauges=(*NARROW, .75), **G),
    Gear("tipcart", "Two axles close together", bogie(bolster=False, springs=False), weight=.1, kinds=("rail_wagon", "rail_loco"), axles=two(.9), wheel=lambda v: .2, half=lambda v: .8, high=.46, load=5, speed=25, mass=.4, bend=8,
         gauges=(.6, .75), driven=moved, fields=(YES,), **G),
    # ---- locomotives
    Gear("electric", "Bogie, two axles, large wheels", bogie(), weight=6, kinds=("rail_loco",), axles=two(3.0), wheel=lambda v: .625, half=lambda v: 2.25, high=1.12, load=22.5, speed=230, mass=16.5, driven=every, bend=100, **G),
    Gear("diesel", "Bogie, two axles", bogie(), weight=5, kinds=("rail_loco",), axles=two(2.4), wheel=lambda v: .5, half=lambda v: 1.85, high=1.02, load=22.5, speed=140, mass=12.0, driven=every, bend=60, **G),
    Gear("six", "Bogie, three axles", bogie(), weight=3, kinds=("rail_loco",), axles=three(4.15), wheel=lambda v: .533, half=lambda v: 2.7, high=1.08, load=22.5, speed=160, mass=21.0, driven=every, bend=90, **G),
    Gear("us_six", "Bogie, three axles, for 32.5 t", bogie(springs=False), weight=1, kinds=("rail_loco",), axles=three(4.14), wheel=lambda v: .533, half=lambda v: 2.7, high=1.1, load=32.5, speed=121, mass=24.0, driven=every, bend=85,
         gauges=(1.435,), **G),
    Gear("us_four", "Bogie, two axles, for 32.5 t", bogie(springs=False), weight=1, kinds=("rail_loco",), axles=two(2.74), wheel=lambda v: .508, half=lambda v: 2.0, high=1.1, load=32.5, speed=121, mass=17.0, driven=every, bend=60,
         gauges=(1.435,), **G),
    Gear("stiff", "Axles in one stiff frame", bogie(bolster=False), weight=1, kinds=("rail_loco",), axles=at_axles, wheel=lambda v: (v.wheel or 1.25) / 2, half=lambda v: at_axles(v)[0] + (v.wheel or 1.25) / 2 + .15, high=1.05, load=22.5,
         speed=80, mass=lambda v: 2.6 * int(v.axles), driven=every, bend=50, gauges=tuple(sorted((1.0, 1.067, .75, *WIDE))),
         fields=(Field("axles", "Axles", tuple(Option(str(n), str(n)) for n in (2, 3, 4, 5, 6))), Number("wheel", "Wheels across", .6, 2.1, .01), Number("base", "First to last axle", 1.4, 9.0, .01)), **G),
    # ---- what people sit in
    Gear("coach", "Bogie, for 200 km/h", bogie(), weight=4, kinds=("rail_coach",), axles=two(2.5), wheel=lambda v: .46, half=lambda v: 1.75, high=.98, load=18, speed=200, mass=6.4, bend=100, driven=moved, fields=(YES,), **G),
    Gear("fast", "Bogie, for high speed", bogie(), weight=2, kinds=("rail_coach",), axles=two(2.5), wheel=lambda v: .46, half=lambda v: 1.75, high=.98, load=18, speed=330, mass=7.6, bend=125, driven=moved, fields=(YES,), **G),
    Gear("regional", "Bogie, regional", bogie(), weight=5, kinds=("rail_coach",), axles=two(2.3), wheel=lambda v: .425, half=lambda v: 1.6, high=.9, load=18, speed=160, mass=6.0, bend=90, driven=moved, fields=(YES,), **G),
    Gear("shared", "Bogie, long, to be shared", bogie(), weight=2, kinds=("rail_coach",), axles=two(2.7), wheel=lambda v: .425, half=lambda v: 1.8, high=.9, load=20, speed=330, mass=6.6, bend=90, driven=moved, fields=(YES,), **G),
    Gear("metro", "Bogie, metro", bogie(), weight=5, kinds=("rail_metro",), axles=two(2.08), wheel=lambda v: .42, half=lambda v: 1.5, high=.88, load=15, speed=100, mass=5.4, bend=60, driven=moved, fields=(YES,), **G),
    Gear("tram", "Bogie, tram", bogie(outside=False, springs=False), weight=5, kinds=("rail_tram",), axles=two(1.85), wheel=lambda v: .3, half=lambda v: 1.25, high=.6, load=12, speed=80, mass=3.6, bend=18, driven=moved, fields=(YES,),
         gauges=(*NARROW, *WIDE), **G),
    Gear("old_tram", "Bogie, old tram", bogie(outside=False, springs=False), weight=1, kinds=("rail_tram",), axles=two(1.8), wheel=lambda v: .33, half=lambda v: 1.3, high=.66, load=9, speed=70, mass=3.0, bend=15, driven=moved,
         fields=(YES,), gauges=(*NARROW, *WIDE), **G),
)
