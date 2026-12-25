"""Bodies people sit in, as plain shapes (task 0905a): coach, double deck, metro, tram, power box. ``tasks/0905/REF-trains.md``, family 3."""
from __future__ import annotations

from ..train_frame import Body, Field, Number, Option
from ..trains._kit import Bench, shell, sized

ASKS = ("wide", "floor", "high", "length", "front_x", "rear_x", "low")


def places(v):
    """x of the doors on a side, by how many and where."""
    n, L = int(v.doors), v.length
    if not n:
        return ()
    if v.doors_at == "ends":
        a = L / 2 - .5 - v.door_wide / 2
        return (0.0,) if n == 1 else tuple(a - 2 * a * k / (n - 1) for k in range(n))
    return tuple(L / 2 - L * (k + .5) / n for k in range(n))


def doors(v):
    return tuple((x, v.door_wide, v.entry or v.bed) for x in places(v))


def bands(v):
    """The rows of windows: (from, to) in height."""
    if v.decks == "two":
        mid = v.bed + (v.top - v.bed) * .5
        return ((v.bed + .75, mid - .25), (mid + .45, v.top - .75))
    return ((v.bed + .85, min(v.top - .75, v.bed + 1.85)),)


def car(v):
    s, L, w = Bench(v, 0), v.length, v.wide / 2
    low = min(v.floor, v.entry or v.floor) - .15 if v.low > 2 else v.floor - .15
    s.section("BODY SHELL", "body", shell(v.wide, v.floor - .15, v.high, .55), -L / 2, L / 2)
    if low < v.floor - .2:
        x = (v.front_x + v.rear_x) / 2
        s.box("LOW BODY SHELL", "body", (x - v.low / 2, x + v.low / 2), (-w + .02, w - .02), (low, v.floor), .02, 1)
    s.boxes.append(((L, v.wide, v.high - v.floor + .15), (0, 0, (v.high + v.floor - .15) / 2)))
    at = places(v)
    z = v.entry or v.bed
    for x in at:
        s.box("CAR DOOR", "grey", (x - v.door_wide / 2, x + v.door_wide / 2), (w - .03, w + .012), (z, z + 2.0), .02, 1, both=True)
        if v.near:
            for k in (-1, 1):
                s.box("DOOR GLASS", "gloss", (x + k * v.door_wide / 4 - v.door_wide * .17, x + k * v.door_wide / 4 + v.door_wide * .17), (w, w + .018), (z + .7, z + 1.8), .02, 1, both=True)
    for z0, z1 in bands(v):
        edges = [-L / 2 + .3, *sorted(q for x in at for q in (x - v.door_wide / 2 - .15, x + v.door_wide / 2 + .15)), L / 2 - .3]
        for a, b in zip(edges[::2], edges[1::2]):
            if b - a < .5:
                continue
            n = max(1, round((b - a) / 1.75)) if v.near else 1
            for k in range(n):
                p, q = a + (b - a) * k / n + .06, a + (b - a) * (k + 1) / n - .06
                s.box("WINDOW GLASS", "gloss", (p, q), (w - .03, w + .010), (z0, z1), .03, 1, both=True)
    if v.low > 3 and v.floor > .8 and low > .6:
        x, n = (v.front_x + v.rear_x) / 2, 3
        for k in range(n):
            c = x + (k - 1) * v.low / n
            s.box("UNDERFLOOR BOX", "chassis", (c - v.low / n / 2 + .15, c + v.low / n / 2 - .15), (-1.2, 1.2), (.40, v.floor - .15), .04, 1)
    return s.ready()


def power(v):
    """The short engine room some regional trains have in the middle: the other bodies rest on it."""
    s, L, w = Bench(v, 0), v.length, v.wide / 2
    s.section("BODY SHELL", "body", shell(v.wide, v.floor - .2, v.high, .5), -L / 2, L / 2)
    s.boxes.append(((L, v.wide, v.high - v.floor + .2), (0, 0, (v.high + v.floor - .2) / 2)))
    for z in (v.floor + .6, v.high - 1.3):
        s.box("SIDE GRILLE", "dark", (-L / 2 + .25, L / 2 - .25), (w - .02, w + .012), (z, z + .7), .01, 1, both=True)
    return s.ready()


def carriage(kinds, **own):
    lengths, over, usual, ranges = own["length"], own["over"], own["usual"], own.get("ranges", {})
    return dict(kinds=kinds, length=lengths, over=over, doors=doors, waist=lambda v: v.bed + .75, gives=("car",), usual={"body_door_wide": 1.3, "body_entry": None, **usual},
                roof=lambda v: ((v.length / 2 - .2, -v.length / 2 + .2),), belly=lambda v: 0.0, room=lambda v: 3.0 if v.decks == "two" else 2.1,
                **sized((*ASKS,), **ranges, fields=(
                    Field("doors", "Doors on each side", tuple(Option(str(n), str(n)) for n in (2, 1, 3, 4, 6, 0))), Field("doors_at", "Where the doors are", (Option("even", "Evenly"), Option("ends", "At the ends"))),
                    Number("door_wide", "Doors' width", .7, 2.0, .05), Number("entry", "Floor at the doors", .25, 1.4, .01), Field("decks", "Decks", (Option("one", "One"), Option("two", "Two"))))))


COACH, METRO, TRAM = ("rail_coach",), ("rail_metro",), ("rail_tram",)
IN = {"head": "gangway", "tail": "gangway", "front": "bar", "rear": "bar"}
MODULES = (
    Body("car", "Passenger car", car, weight=6, mass=lambda v: 1.15 * v.length, **carriage(COACH, length=(6.0, 30.0, .01, 26.4), over=3.7, usual={"body_across": 2.83, "body_bed": 1.25, "body_top": 4.05, "gear": "coach", **IN})),
    Body("car_double", "Passenger car, two decks", car, weight=4, mass=lambda v: 1.4 * v.length,
         **carriage(COACH, length=(12.0, 30.0, .01, 26.8), over=3.9, usual={"body_across": 2.95, "body_bed": 1.15, "body_top": 4.65, "body_decks": "two", "body_entry": .6, "gear": "coach", **IN})),
    Body("metro_car", "Metro car", car, weight=5, mass=lambda v: .85 * v.length,
         **carriage(METRO, length=(8.0, 24.0, .01, 18.89), over=3.1, ranges={"top": (2.4, 4.2), "bed": (.4, 1.4)}, usual={"body_across": 3.0, "body_bed": 1.1, "body_top": 3.77, "body_doors": "4", "gear": "metro", **IN})),
    Body("tram_car", "Tram body", car, weight=5, mass=lambda v: .75 * v.length,
         **carriage(TRAM, length=(2.4, 20.0, .01, 7.0), over=2.2, ranges={"bed": (.28, 1.1), "top": (2.8, 4.0), "across": (1.9, 2.8)},
                    usual={"body_across": 2.4, "body_bed": .36, "body_top": 3.55, "gear": "tram", "head": "gangway", "tail": "gangway", "front": "rests", "rear": "rests"})),
    Body("power_box", "Short engine room", power, weight=.5, kinds=COACH, length=(3.5, 9.0, .01, 5.6), over=2.8, waist=lambda v: v.bed + .75, mass=lambda v: 3.0 * v.length, clear=lambda v: v.bed - .2,
         usual={"body_across": 2.95, "body_bed": 1.2, "body_top": 3.95, "gear": "regional", "gear_motor": "yes", "under": "middle", "head": "gangway", "tail": "gangway", "front": "carries", "rear": "carries"},
         roof=lambda v: ((v.length / 2 - .2, -v.length / 2 + .2),), **sized(ASKS)),
)
