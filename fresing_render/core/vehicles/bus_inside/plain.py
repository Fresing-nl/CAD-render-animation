"""The plain inside (task 0888a): two kinds of seats, the driver's place, stairs, rails, what stands on the floor. e makes it in detail."""
from __future__ import annotations

from ..bus_frame import Seat, Shape, Thing
from ..bus_parts._kit import Bench, flat, plate, rbox, tube
from ..kit import SIDE
from ..parts import Lamp, seat as chair, steering, tagged


def bench(high):
    """Two seats on a plinth of their own."""
    def make(v):
        b, back = Bench(v), .86 if high else .62
        if v.close:
            for y in (.525, .975):
                b.add(*(p.moved(t=(-.38, y, .148 if v.stand < 0 else .045)) for p in chair("SEAT", .43, True)[:3 if high else 2]))
        else:
            b.add(rbox("BENCH", "seat", (.44, .88, .10), (-.36, .75, .42), .02 if b.near else 0, 1 if b.near else 0), rbox("BENCH", "seat", (.09, .88, back), (-.62, .75, .42 + back / 2), .02 if b.near else 0, 1 if b.near else 0))
        if b.near and v.stand >= 0:                                    # one leg at the aisle, the other end hangs on the side
            b.add(rbox("SEAT LEG", "dark", (.10, .06, .24 + v.stand), (-.38, .42, .12 - v.stand / 2), 0, 0), rbox("SEAT HOLDER", "dark", (.10, v.half - .05 - 1.05, .06), (-.38, (v.half - .05 + 1.05) / 2, .335), 0, 0))
        if v.close:
            b.rail("GRAB BAR", "alu", [(-.60, .36, .50), (-.60, .36, .42 + back + .10), (-.60, .60, .42 + back + .10)], .015, 8)
        return b.done()
    return make


def driver(v):
    """x = 0 where the sides begin: the dash stands there, the driver sits behind it, on the left. The dash, the wheel, the wall behind."""
    b, z = Bench(v), v.driver_z
    if z - v.floor_z > .05:
        b.block("DRIVER FLOOR", "grey", (1.75, .95, .05), (-.60, .72, z - .025), 0, 0)
    seat = [rbox("BENCH", "seat", (.46, .50, .40), (-.95, .72, z + .22), 0, 0), rbox("BENCH", "seat", (.10, .50, .75), (-1.21, .72, z + .72), 0, 0)] if not v.near else [p.moved(t=(-.95, .72, z)) for p in chair("SEAT", .50, v.close)]
    b.add(*seat)
    b.block("DASH", "dark", (.40, 1.05, .34), (.04, .68, z + .72), .05 if b.near else 0, v.pick(3, 2, 0))
    b.block("DRIVER WALL", "dark", (.04, .95, 1.62), (-1.50, .74, z + .86), .01 if b.near else 0, 1 if b.near else 0)
    if v.close:
        b.block("INSTRUMENTS", "gloss", (.03, .40, .18), (-.14, .72, z + .92), .01, 1)
        b.block("TICKET MACHINE", "black", (.18, .22, .30), (-.55, .15, z + .95), .02, 2)
    m = None
    if v.near:
        b.add(*(p.moved(t=(-.26, .72, z + .88)) for p in steering(.23, v.close)))
        m = ((-.26, .72, z + .88), (1.0, 0.0, 0.0))
    out = b.done()
    out.steer = m or ()
    return out


def aisle(v):
    """Grab rails and the lights along the ceiling."""
    b, L, z = Bench(v), v.length, v.floor_z + v.ceiling
    bar = min(z - .20, v.floor_z + 1.95)
    for s in (1, -1):
        b.add(rbox("CEILING LIGHT", "white_lamp", (L, .13, .02), (-L / 2, s * .62, z - .012), 0, 0) if b.near else flat("CEILING LIGHT", "white_lamp", [(0, s * .62 - .05, z - .02), (-L, s * .62 - .05, z - .02), (-L, s * .62 + .05, z - .02), (0, s * .62 + .05, z - .02)]))
        tagged(b.out[-1], "inside", "face")
        if v.floor_z > .9:                                             # a coach (its driver sits at .91): nobody stands there; a rack for bags over the seats
            b.add(rbox("LUGGAGE RACK", "grey", (L, .46, .035), (-L / 2, s * .96, z - .13), 0, 0)) if b.near and v.floor_z > 1.2 else None
        elif b.near:
            b.rail("GRAB BAR", "alu", [(0, s * .40, bar), (-L, s * .40, bar)], .016, 10)
            x = -L * (.30 if s > 0 else .80)                           # a pole from the floor up to the rail, on each side in turn
            b.rail("GRAB POLE", "yellow_hose", [(x, s * .288, v.floor_z), (x, s * .288, bar - .30), (x, s * .305, bar - .20), (x, s * .385, bar - .05), (x, s * .40, bar)], .0155, v.pick(12, 8, 5))
    b.lamps.append(Lamp("inside", "cab", (-L / 2, 0.0, z - .03), (0.0, 0.0, -1.0), 1.3, .3, "pos", round=False, power=150.0))
    return b.done()


def stairs(v):
    """Steps with a light edge between two walls, rails on both sides (task 0888d: one sees them through the glass)."""
    b, L, up = Bench(v), v.length, v.upper_z - v.floor_z
    n = v.pick(8, 8, 4)
    for k in range(n):
        h, x = up * (k + 1) / n, -L * k / n
        if not b.near:
            b.block("STAIR", "trim", (L / n, .72, up / n), (x - L / n / 2, .84, v.floor_z + h - up / n / 2), 0, 0)
            continue
        lip = .03 if k else 0.0                                        # (the first step stays inside the stairs' own place)
        b.block("STAIR", "grey", (L / n + lip, .72, .035), (x - (L / n - lip) / 2, .84, v.floor_z + h - .0175), 0, 0)
        b.block("STEP EDGE", "reflex_amber", (.035, .70, .004), (x + lip - .018, .84, v.floor_z + h + .001), 0, 0)
        b.block("STAIR RISER", "trim", (.016, .72, up / n - .035), (x - .008, .84, v.floor_z + h - .035 - (up / n - .035) / 2), 0, 0)
    if b.near:
        z = v.floor_z
        rail = lambda y, a, c: b.rail("GRAB BAR", "yellow_hose", [(-.05, y, z + a), (-L + .06, y, v.upper_z + c)], .017, v.pick(12, 8, 5))                                    # noqa: E731
        rail(.500, .90, .62), rail(1.165, .90, .62)
        b.rail("GRAB POLE", "yellow_hose", [(-.05, .500, z), (-.05, .500, z + 1.70)], .017, v.pick(12, 8, 5))
        b.add(plate("STAIR WALL", "interior", [(-.10, z), (-.10, z + .42), (-L, v.upper_z + .16), (-L, v.upper_z - .30), (-.62, z)], SIDE, .462, .478))
    return b.done()


def place(v):
    """An empty place with a back rest against the wall: a wheelchair, a pram."""
    b, z = Bench(v), v.floor_z
    b.block("WHEELCHAIR PLATE", "grey", (v.length - .06, .75, .006), (-v.length / 2, .80, z + .004), 0, 0)
    b.block("WHEELCHAIR REST", "seat", (.08, .50, .90), (-.06, .85, z + .85), .02 if b.near else 0, 2 if b.near else 0)
    return b.done()


def shelves(v):
    b, z = Bench(v), v.floor_z
    for h in (.35, .85, 1.35):
        b.block("LUGGAGE SHELF", "alu", (v.length - .04, .75, .03), (-v.length / 2, .82, z + h), 0, 0)
    for x in (-.03, -v.length + .03):
        b.block("LUGGAGE POST", "alu", (.04, .75, 1.5), (x, .82, z + .75), 0, 0)
    return b.done()


def cabin(v):
    b, z = Bench(v), v.floor_z
    b.block("TOILET CABIN", "interior", (v.length - .02, .80, 1.75), (-v.length / 2, .80, z + .875), .03 if b.near else 0, 2 if b.near else 0)
    if v.close:
        b.block("CABIN DOOR", "headliner", (.62, .012, 1.7), (-v.length / 2, .394, z + .88), .004, 1)
    return b.done()


def kitchen(v):
    b, z = Bench(v), v.floor_z
    b.block("KITCHEN", "interior", (v.length - .02, .60, 1.05), (-v.length / 2, .88, z + .53), .02 if b.near else 0, 1 if b.near else 0)
    b.block("KITCHEN TOP", "stainless", (v.length - .02, .60, .02), (-v.length / 2, .88, z + 1.07), 0, 0)
    return b.done()


IN = ("length", "floor_z")
MODULES = (
    Seat("city", "City seats", bench(False), asks=("half", "stand"), fits=("service", "old_city"), weight=3), Seat("travel", "Coach seats", bench(True), asks=("half", "stand"), weight=2),
    Shape("driver", "Driver's place", driver, asks=("driver_z", "floor_z")), Shape("aisle", "Aisle", aisle, asks=("length", "floor_z", "ceiling")), Shape("stairs", "Stairs", stairs, asks=("length", "floor_z", "upper_z")),
    Thing("wheelchair", "Wheelchair place", place, where="inside", mount="door", asks=IN, room=lambda v: 1.35, high=lambda v: 1.4, most=2, gives=("wheelchair",), needs=(("-old", "This bus has steps at every door"),), weight=4),
    Thing("luggage", "Luggage rack", shelves, where="inside", mount="front", asks=IN, room=lambda v: .85, high=lambda v: 1.5, most=2, mass=.03),
    Thing("toilet", "Toilet", cabin, where="inside", mount="door", asks=IN, room=lambda v: .95, high=lambda v: 1.75, mass=.12, fits=("coach",), weight=2, needs=(("middle_door", "The toilet stands beside the second door"),)),
    Thing("kitchen", "Small kitchen", kitchen, where="inside", mount="door", asks=IN, room=lambda v: .75, high=lambda v: 1.1, mass=.06, fits=("coach",)),
)
