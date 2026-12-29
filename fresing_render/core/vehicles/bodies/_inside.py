"""What a closed body has inside, and the rarer choices that go with it (task 0893a; no Blender). Group "More of the body": nothing chosen = as it always was.

Only drawn when one can look in (``_places.shows``): put away behind closed doors it costs nothing and all such bodies stay one shape.
"""
from __future__ import annotations

import numpy as np

from .. import body_places as P
from ..kit import FRONT, plate, rect
from ..truck_frame import Field, Number, Option
from ._closed import FLOOR, pallets
from ._places import BASE, spans

MORE = "More of the body"


def fields(*first) -> tuple:
    """The choices of a closed body for its inside; ``first`` = its own rare ones before them."""
    return (*first, Field("frame", "Rear frame", (Option("usual", "As usual", 1), Option("alu", "Aluminium", 0), Option("stainless", "Stainless steel", 0), Option("galv", "Galvanised steel", 0)), group=MORE),
            Field("skin", "Roof", (Option("closed", "Closed", 1), Option("light", "Lets light in", 0)), group=MORE),
            Field("rails", "Lashing rails inside", (Option("none", "None", 1), Option("one", "One row", 0), Option("two", "Two rows", 0)), group=MORE),
            Number("rings", "Lashing points in the floor", 0, 24, 2, "", True, MORE),
            Number("kick", "Kick plate inside", 0, 1.2, .05, "m", True, MORE),
            Field("lights", "Lamps inside", (Option("none", "None", 1), Option("round", "Round lamps", 0), Option("strip", "Light strips", 0)), group=MORE),
            Field("partition", "Partition wall", (Option("none", "None", 1), Option("wall", "Closed", 0), Option("door", "With a door", 0)), group=MORE),
            Number("partition_at", "Partition from the front", .6, 9.0, .05, "m", True, MORE),
            Field("deck", "Second floor", (Option("none", "None", 1), Option("half", "Over the front half", 0), Option("full", "Over the whole length", 0)), group=MORE),
            Number("deck_up", "Second floor above the floor", .6, 2.2, .05, "m", True, MORE))


def split_at(v) -> float:
    """Where the partition stands, metres behind the front wall: where it was put, else about 0.4 of the length where no opening is."""
    if v.partition_at:
        return v.partition_at
    want = round(.4 * v.bed / .05) * .05
    for k in range(60):
        for d in (want + .05 * k, want - .05 * k):
            if .6 <= d <= v.bed - .6 and not in_way(v, d):
                return round(d, 3)
    return want


def in_way(v, d):
    """The opening a wall at ``d`` would cross."""
    return next((i for i in v.places or () if i["wall"] in ("left", "right", "roof") and P.sort_of(i["sort"]).hole and i["at"] - .03 < d < i["at"] + i["wide"] + .03), None)


def deck_at(v, high) -> float:
    return v.deck_up or round(round(min(1.2, .48 * high) / .05) * .05, 3)


def check(v, high):
    """What does not go together inside: a sentence each."""
    if v.partition != "none" and not v.partition_at and in_way(v, split_at(v)):
        yield "There is no place for a partition wall: openings all along", ("body_partition",)
    if v.partition != "none" and v.partition_at:
        if v.partition_at > v.bed - .6 + 1e-6:
            yield f"The partition stands {v.partition_at:.2f} m from the front; in a body of {v.bed:.2f} m it can be up to {v.bed - .6:.2f} m", ("body_partition_at",)
        else:
            i = in_way(v, v.partition_at)
            if i:
                yield f"The partition at {v.partition_at:.2f} m stands in an opening: {P.named(P.item_of(i))[:1].lower()}{P.named(P.item_of(i))[1:]}", ("body_partition_at",)
    if v.deck != "none" and v.deck_up and v.deck_up > high - .55:
        yield f"A second floor {v.deck_up:.2f} m up leaves {max(0, high - .15 - v.deck_up):.2f} m above it; it can be up to {high - .55:.2f} m", ("body_deck_up",)


def says(v, high) -> dict:
    """What the numbers that are not said come to."""
    return {"rings": 0, "kick": 0.0, **({"partition_at": split_at(v)} if v.partition != "none" else {}), **({"deck_up": deck_at(v, high)} if v.deck != "none" else {})}


def load(b, v, d0, d1, inside=2.40):
    """Pallets, behind the partition and as high as a second floor leaves room."""
    if v.cargo != "none":
        d0 = max(d0, split_at(v) + .05) if v.partition != "none" else d0
        most = b.top - FLOOR - .45
        pallets(b, d0, d1, min(1.75, most, deck_at(v, b.top - .10) - .30 if v.deck != "none" else most), inside=inside)


def heavier(v) -> float:
    """Tonnes it brings."""
    return (.12 if v.partition != "none" else 0) + {"none": 0, "half": .013, "full": .025}[v.deck] * v.bed * 2.4 + (v.kick or 0) * v.bed * .016


def inside(b, v, wall, front, holes, y1, z1):
    """``wall`` = how thick the side walls are with their lining, ``front`` the front one; ``holes`` = {side: its openings}; ``y1``, ``z1`` = half the rear
    opening and its upper edge."""
    if not b.near:                                                           # (traffic: nobody sees it)
        return
    y, L = b.h - wall, b.L
    e = L - .13
    if v.partition != "none":
        partition(b, split_at(v), y, v.partition == "door")
    if v.deck != "none":
        deck(b, deck_at(v, b.top - .10), front + .02, L * .5 if v.deck == "half" else L - .16, y, v)
    for s, name in ((1, "left"), (-1, "right")):
        with b.only(s):
            if v.kick:
                for a, c in spans(front + .01, e, holes[name], FLOOR, FLOOR + v.kick, .0):
                    b.across("KICK PLATE", "alu" if v.kick > .5 else "galv", rect(a, FLOOR + .002, c, FLOOR + v.kick, 0, 1), y - .006, y - .001, both=True)
            for z in {"none": (), "one": (FLOOR + 1.0,), "two": (FLOOR + .75, FLOOR + 1.45)}[v.rails]:
                for a, c in spans(front + .05, e, holes[name], z - .06, z + .06, .02):
                    if c - a > .25:
                        slots = [rect(q - .022, z - .020, q + .022, z + .020, .010, 1) for q in np.arange(a + .08, c - .05, .10)] if b.v.close else []
                        b.across("LASHING RAIL", "galv", rect(a, z - .055, c, z + .055, 0, 1), y - .018, y - .003, both=True, holes=slots)
                        if not b.v.close:
                            b.box("LASHING SLOT", "dark", (a + .04, c - .04), (y - .0205, y - .0175), (z - .018, z + .018), 0, both=True, seg=0)
    n = int(v.rings or 0) // 2
    for d in np.linspace(front + .35, L - .40, n) if n > 1 else [L / 2] * n:
        b.box("LASHING POINT", "galv", (d - .055, d + .055), (y - .26, y - .15), (FLOOR + .001, FLOOR + .007), .002, both=True)
        b.box("LASHING POINT", "dark", (d - .038, d + .038), (y - .243, y - .167), (FLOOR + .006, FLOOR + .009), 0, both=True, seg=0)
        b.rod("LASHING RING", "steel", [(d - .028, y - .205, FLOOR + .014), (d - .020, y - .180, FLOOR + .020), (d + .020, y - .180, FLOOR + .020), (d + .028, y - .205, FLOOR + .014)], .006, 6, both=True)
    if v.lights == "round":                                                  # they go on with the cab light
        for k, d in enumerate(np.linspace(.7, L - .7, max(2, round(L / 2.0)))):
            b.box("INSIDE LAMP", "plate_white", (d - .075, d + .075), (-.075, .075), (b.top - .110, b.top - .085), .008)
            b.lamp("INSIDE LAMP", f"inside_{k + 1}", "cab", (.11, .11, .010), (-d, 0, b.top - .113), (0, 0, -1), .004, "lens_white")
    elif v.lights == "strip":
        b.box("INSIDE LAMP", "plate_white", (front + .15, L - .25), (.76, .84), (b.top - .110, b.top - .085), .004, both=True)
        for s, q in ((1, "L"), (-1, "R")):
            b.lamp("INSIDE LAMP", f"inside.{q}", "cab", (L - .44 - front, .05, .010), (-(front + L - .10) / 2, s * .80, b.top - .113), (0, 0, -1), .003, "lens_white")


def partition(b, d, y, has_door):
    z1 = b.top - .09
    way = rect(-.42, BASE, .42, BASE + min(1.95, z1 - BASE - .12), .01, 1)
    b.put(plate("PARTITION", "plate_white", rect(-y + .003, FLOOR, y - .003, z1, 0, 1), FRONT, -d - .018, -d + .018, 0, "body", (way,) if has_door else ()))
    b.box("PARTITION EDGE", "alu", (d - .026, d + .026), (-y + .002, y - .002), (FLOOR, FLOOR + .06), .004)
    if has_door:
        o = [(q * 1.0, z) for q, z in way]
        rim = rect(-.47, BASE - .02, .47, max(z for _q, z in o) + .05, .01, 1)
        b.put(plate("PARTITION EDGE", "alu", rim, FRONT, -d - .026, -d + .026, 0, "body", (way,)))
        b.put(plate("PARTITION DOOR", "plate_white", rect(-.412, BASE + .008, .412, max(z for _q, z in o) - .008, .01, 1), FRONT, -d - .014, -d + .014))
        for x in (-.030, .030):
            b.box("PARTITION GRIP", "black", (d + x - .008, d + x + .008), (.30, .36), (BASE + .95, BASE + 1.09), .004)


def deck(b, up, d0, d1, y, v):
    """Boards on beams that hang between rails in the walls."""
    z = FLOOR + up
    b.box("SECOND FLOOR", "plywood", (d0, d1), (-y + .02, y - .02), (z - .020, z), 0, seg=0)
    b.box("DECK EDGE", "alu", (d1 - .012, d1 + .012), (-y + .02, y - .02), (z - .115, z + .012), .004)
    b.box("DECK RAIL", "alu", (d0, d1), (y - .045, y - .003), (z - .115, z - .020), .004, both=True)
    for d in np.linspace(d0 + .20, d1 - .30, max(2, round((d1 - d0) / .8))):
        b.box("DECK BEAM", "alu", (d - .025, d + .025), (-y + .045, y - .045), (z - .110, z - .020), .003)
