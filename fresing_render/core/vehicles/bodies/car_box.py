"""Closed car box (task 0893b): one, two or three cars out of sight and out of the weather, on one floor or on two decks; the rear wall is the ramp, or a lift that takes a
whole car. Its places for the planner: ``places(v, x0)`` (``core/park_slots``). Sizes: ``tasks/0893/REF-closed-more.md``."""
from __future__ import annotations

from dataclasses import replace

from ..truck_frame import Body, Field, Number, Option
from . import _car_way as C, _places as S, _rooms as R
from ._closed import FLOOR, SUB, W, Closed, bearing, height
from ._inside import MORE

LAMPS = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}
AT = .30                                 # where the first car's nose stands (the winch is before it)


def two(v) -> bool:
    return v.decks == "two" or v.decks == "auto" and v.cars == "3"


def high(v) -> float:
    return v.height or R.tall(v, 2.95 if two(v) else 2.40)


def least(cars, decks) -> float:
    """The shortest box for so many cars."""
    n = int(cars)
    m = (n + 1) // 2 if decks == "two" or decks == "auto" and n == 3 else n
    return round(AT + .24 + m * 4.10 + .10 * (m - 1), 2)


def rows(v, L=None) -> list:
    """Who stands where: (deck 0 floor / 1 above, front, length); the upper deck is filled first."""
    n, L = int(v.cars), v.length if L is None else L
    up = (n + 1) // 2 if two(v) else 0
    return [(k, d, long) for k, m in ((1, up), (0, n - up)) for d, long in C.lay(AT, L - .24, m)]


def make(v):
    b = Closed(v, high(v))
    behind, down = v.open in ("rear", "deck", "all"), v.open == "deck" and two(v) and (v.way == "ramp" or v.lift_at == "ramp")
    things, holes, _ = R.shell(b, v, look="plain", rear=False, floor="grey" if v.floor == "smooth" else "alu")
    top, zu = b.top, C.deck_at(b.top)
    C.rear(b, v, behind, v.lift_at if v.open != "deck" or v.lift_at == "ramp" else "deck", zu - FLOOR - C.SILL if two(v) else 0)
    if behind or S.shows(v):
        R.lamps(b, 2, .95)
        R.track(b, .22, b.L - .12, FLOOR + .002)
        if v.winch == "yes":
            R.winch(b, .172, 0, FLOOR, hook=not (two(v) and down))
        if two(v):
            C.inner_deck(b, .33, b.L - .22, zu, 1.0 if down else 0.0)
        elif b.near:                                                         # a rail in each wall for the straps
            f = R.H.Face(b)
            for a, e in S.spans(.10, b.L - .16, holes["left"] + holes["right"], FLOOR + .60, FLOOR + .74):
                R.I.rail(f, a, e, b.h - R.IN, FLOOR + .67)
        if b.v.close and not two(v):
            R.H.lashing(R.H.Face(b), [(d, y) for d in (.75, b.L * .5, b.L - .55) for y in (1.08, )], FLOOR)
        if v.cargo == "cars":
            most = C.clear(top, 2 if two(v) else 1)
            for k, (deck, d, long) in enumerate(rows(v)):
                if deck or not down:
                    R.car(b, d, zu + .012 if deck else FLOOR + .012, long=long, high=min(R.CAR[2], most), cover=("plate_white", "grey", "red_hose")[k % 3], node="inner_deck" if deck else "body", hold=v.hold)
    return R.finish(b, v, things)


def check(v, lay):
    if v.lift_at == "deck" and v.way == "lift" and not two(v):
        yield "There is no inner deck the lift could stand at: choose two decks", ("body_lift_at", "body_decks")
    n, need = int(v.cars), least(v.cars, v.decks)
    m = (n + 1) // 2 if two(v) else n
    if lay.bed < need - 1e-6:
        yield f"{m} cars one behind the other need a box of {need:.2f} m, this one is {lay.bed:.2f} m long" + ("" if two(v) else "; with two decks inside half of them stand above"), ("axles", "body_length", "body_decks", "body_cars", "wheelbase")
    if two(v) and C.clear(SUB + high(v), 2) < C.LEAST:
        yield f"Over and under the inner deck {C.clear(SUB + high(v), 2):.2f} m are left for a car; {C.LEAST:.2f} m are the least: a higher box or a lower truck", ("body_decks", "body_height", "height", "tyre")
    if v.open == "deck" and not two(v):
        yield "There is no inner deck to stand at: choose two decks", ("body_open", "body_decks")


def walls(v, lay):
    out = S.walls(v, lay, high(v), W)
    out["rear"] = replace(out["rear"], closed="The rear wall is the way in for the cars: nothing can be set in it")
    return out


def stands(v):
    first = rows(v, v.bed)[-1]
    room = SUB + high(v) - .22 - S.BASE
    return [["door", {"wall": "right", "at": .62 if two(v) else .38, "high": round(min(1.99, room), 3)}], ["hatch", {"wall": "left", "at": round(first[1] + first[2] * .36, 2), "up": .35, "wide": 1.30, "high": 1.10, "hinge": "front"}]]


def places(v, x0=0.0, name="Car box"):
    """Its places for cars in the truck's own frame (x ahead, z = 0 the road); ``x0`` = x of the body's front wall."""
    return C.places(v, SUB + high(v), rows(v), 2 if two(v) else 1, x0, name)


FIELDS = (Field("cars", "Room for cars", (Option("1", "One", 3), Option("2", "Two", 2), Option("3", "Three", 1))), Field("decks", "Decks inside", (Option("auto", "As the cars need", 3), Option("one", "One floor", 1), Option("two", "Two, one over the other", 2))),
          Field("way", "Way in", (Option("ramp", "The rear wall is a ramp", 3), Option("lift", "Lift as wide as the body", 2))),
          Field("open", "Stands", (Option("closed", "Closed", 12), Option("rear", "Open at the rear", 0), Option("deck", "Inner deck being loaded", 0), Option("side", "Side doors open", 0), Option("all", "Everything open", 0))),
          Field("cargo", "Inside", (Option("cars", "Cars under covers", 3), Option("none", "Empty", 1))), height(2.2, 2.95), S.PLACES,
          Field("lift_at", "The lift stands", (Option("floor", "At the floor", 1), Option("road", "On the road", 0), Option("deck", "At the inner deck", 0), Option("ramp", "Tilted down as a ramp", 0)), group=MORE),
          Field("hold", "Cars held by", (Option("straps", "Straps over the wheels", 3), Option("nets", "Wheel nets", 1), Option("none", "Nothing", 0)), group=MORE),
          Number("way_long", "Ramp to the road, length", 3.0, 7.5, .1, "m", True, MORE), Field("winch", "Winch", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE),
          Field("floor", "Floor", (Option("alu", "Aluminium planks", 1), Option("smooth", "Smooth, grey", 0)), group=MORE))
MODULE = Body("car_box", "Closed car box", make, version=1, weight=0, fields=FIELDS, length=(4.8, 9.6, .05, 5.6), wants=lambda own: max(5.6, least(own["cars"], own["decks"]) + .35), high=lambda v: SUB + high(v) + S.tops(v), width=lambda v: W, floor_at=FLOOR, bearing=bearing,
              gives=("floor", "closed"), mass=lambda v: 1.1 + .27 * v.bed + (.6 if two(v) else 0) + (.5 if v.way == "lift" else 0), asks=("bed", "frame_z"), usual=LAMPS, standing=lambda v: v.open in ("rear", "deck", "all"),
              reach=lambda v: C.reach(v, SUB + high(v)) if v.open in ("rear", "deck", "all") else C.BEHIND + .05 if v.way == "lift" else 0.0, check=check, walls=walls, stands=stands, fitted=True,
              says=lambda v: {"way_long": C.whole(v, SUB + high(v))})
