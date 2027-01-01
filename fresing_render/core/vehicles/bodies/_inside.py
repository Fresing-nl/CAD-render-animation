"""What a closed body has inside, and the rarer choices that go with it (task 0893a; no Blender). Group "More of the body": nothing chosen = as it always was.

Only drawn when one can look in (``_places.shows``): put away behind closed doors it costs nothing and all such bodies stay one shape.
"""
from __future__ import annotations

import numpy as np

from .. import body_places as P
from .. import interior_cargo as gear
from .. import interior_fittings as fittings
from ..kit import FRONT, plate, rect
from ..truck_frame import Field, Number, Option
from . import _fittings as H
from ._closed import FLOOR, cages, pallets
from ._places import BASE, INSET, post_positions, spaced, spans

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


def lamp_sites(v):
    """Round lamps can move in both directions. A full-length strip can only move across."""
    half = v._module.width(v) / 2
    cuts = []
    for data in v.places or ():
        if data["wall"] == "roof":
            a, e, low, high = P.item_of(data).room()
            cuts.append((a, e, half - INSET - high, half - INSET - low))
    if v.lights == "strip":
        blocked = [(a - .046, e + .046) for _, _, a, e in cuts]
        return spaced((-.8, .8), .15 - half, half - .15, blocked, .091)
    sites = []
    for want in np.linspace(.7, v.length - .7, max(2, round(v.length / 2))):
        # The nearest free point is the target itself, a projection on an edge, or a corner.
        choices = []
        for d in [want, .25, v.length - .25, *[x for a, e, _, _ in cuts for x in (a - .076, e + .076)]]:
            if .25 <= d <= v.length - .25:
                blocked = [(lo - .076, hi + .076) for a, e, lo, hi in cuts if a - .076 < d < e + .076]
                for y in spaced((0,), .2 - half, half - .2, blocked, 0):
                    choices.append((d, y))
        if not choices:
            return []
        d, y = min(choices, key=lambda q: (q[0] - want)**2 + q[1]**2)
        sites.append((d, y))
        cuts.append((d - .075, d + .075, y - .075, y + .075))
    return sites


def check(v, high):
    """What does not go together inside: a sentence each."""
    if v.lights != "none" and not lamp_sites(v):
        yield "There is no room for the inside lamps beside the roof openings", ("body_lights", "body_places")
    if getattr(v, "look", "") == "posts":
        for side in ("left", "right"):
            if not len(post_positions(v, side)):
                yield f"There is no room for all the posts beside the work lamps on the {side}", ("body_posts", "body_places")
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


def load(b, v, d0, d1, holes, lining, inside=2.40):
    """Pallets, behind the partition and as high as a second floor leaves room."""
    if v.cargo != "none":
        d0 = max(d0, split_at(v) + .05) if v.partition != "none" else d0
        most = b.top - FLOOR - .45
        # Keep a transverse aisle at each low opening. Leave a full bearing for each bar.
        doors = [h for side in holes.values() for h in side if h[2] < FLOOR + .25]
        deck = deck_at(v, b.top - .10) if v.deck != "none" else b.top
        for a, e in spans(d0, d1, doors, FLOOR, FLOOR + .25):
            if v.cargo == "cages":
                if e - a >= .84:
                    cages(b, a, e, min(1.70, deck - .10), inside=inside, lining=lining)
            elif e - a >= .82:
                pallets(b, a, e, min(1.75, most, deck - .30), inside=inside)


def heavier(v) -> float:
    """Tonnes it brings."""
    return (.12 if v.partition != "none" else 0) + {"none": 0, "half": .013, "full": .025}[v.deck] * v.bed * 2.4 + (v.kick or 0) * v.bed * .016


def inside(b, v, wall, front, holes, y1, z1, cold=False):
    """``wall`` = how thick the side walls are with their lining, ``front`` the front one; ``holes`` = {side: its openings}; ``y1``, ``z1`` = half the rear
    opening and its upper edge. ``cold`` = a refrigerated body: a foot strip along its walls, drains instead of boards."""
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
            f = H.Face(b)
            lining(b, y, front, e, holes[name], z1)
            if cold and f.close and not v.kick:
                for a, c in spans(front + .01, e, holes[name], FLOOR, FLOOR + .22, .0):
                    f.along("KICK PLATE", "alu", [(y + .001, FLOOR + .001), (y - .022, FLOOR + .001), (y - .022, FLOOR + .005), (y - .010, FLOOR + .010), (y - .005, FLOOR + .022), (y - .004, FLOOR + .215), (y + .001, FLOOR + .222)], a, c)
            if v.kick:
                top = FLOOR + v.kick
                for a, c in spans(front + .01, e, holes[name], FLOOR, top, .0):
                    f.flat("KICK PLATE", "alu" if v.kick > .5 else "galv", rect(a, FLOOR + .002, c, top, 0, 1), y - .006, y - .001)
                    if f.close:
                        f.along("KICK PLATE", "alu", [(y - .0005, top - .003), (y - .010, top - .003), (y - .010, top + .002), (y - .0005, top + .012)], a, c)
                        f.heads([(u, y - .006, z) for u in np.arange(a + .06, c - .03, .20) for z in (FLOOR + .04, top - .03)], .0055, out="in")
            for z in {"none": (), "one": (FLOOR + 1.0,), "two": (FLOOR + .75, FLOOR + 1.45)}[v.rails]:
                for a, c in spans(front + .05, e, holes[name], z - .06, z + .06, .02):
                    if c - a > .25:
                        rail(f, a, c, y, z)
    n = int(v.rings or 0) // 2
    H.lashing(H.Face(b), [(d, y - .205) for d in (np.linspace(front + .35, L - .40, n) if n > 1 else [L / 2] * n)], FLOOR)
    if b.v.close:                                                            # the floor's boards: a joint every 1.25 m, rows of sunk screws
        for d in np.arange(1.25, L - .3, 1.25) if not cold else ():
            b.box("FLOOR JOINT", "dark", (d - .0015, d + .0015), (-y + .01, y - .01), (FLOOR - .001, FLOOR + .0006), 0, seg=0)
        P = [] if cold else [(-d + o, w, FLOOR - .0008) for d in np.arange(1.25, L - .3, 1.25) for o in (-.03, .03) for w in np.arange(-y + .10, y - .05, .30)]
        if P:
            b.put(H.heads("SCREW HEADS", "steel", P, (0, 0, 1), .0055))
        if cold:                                                             # drains at the corners
            b.put(H.heads("FLOOR DRAIN", "dark", [(-d, s * (y - .10), FLOOR + .0005) for d in (front + .12, L - .22) for s in (1, -1)], (0, 0, 1), .021, "dot"))
        b.box("FLOOR SEAL", "plate_white", (front, e), (y - .012, y + .002), (FLOOR - .001, FLOOR + .010), .004, both=True)
    if v.lights == "round":                                                  # they go on with the cab light
        for k, (d, offset) in enumerate(lamp_sites(v)):
            b.box("INSIDE LAMP", "plate_white", (d - .075, d + .075), (offset - .075, offset + .075), (b.top - .110, b.top - .085), .008)
            if b.v.close:
                b.put(H.heads("SCREW HEADS", "stainless", [(-d + p * .066, offset + q * .066, b.top - .110) for p in (-1, 1) for q in (-1, 1)], (0, 0, -1), .005))
            b.lamp("INSIDE LAMP", f"inside_{k + 1}", "cab", (.11, .11, .010), (-d, offset, b.top - .113), (0, 0, -1), .004, "lens_white")
    elif v.lights == "strip":
        for offset, q in zip(lamp_sites(v), ("R", "L")):
            b.box("INSIDE LAMP", "plate_white", (front + .15, L - .25), (offset - .04, offset + .04), (b.top - .110, b.top - .085), .004)
            for d in (front + .15, L - .25):
                b.box("INSIDE LAMP", "black", (d - .020, d + .020), (offset - .045, offset + .045), (b.top - .116, b.top - .084), .005)
            fittings.lamp(b, front + .17, L - .27, offset, b.top - .09, False, .04)
            b.lamp("INSIDE LAMP", f"inside.{q}", "cab", (L - .44 - front, .05, .010), (-(front + L - .10) / 2, offset, b.top - .113), (0, 0, -1), .003, "lens_white")


def lining(b, y, front, e, holes, z1):
    """Where the lining's sheets meet: a flat strip with its screws, as far as no opening is in the way."""
    if not b.v.close:
        return
    f = H.Face(b)
    for d in np.arange(front + 1.22, e - .30, 1.22):
        if not any(q[0] - .08 < d < q[1] + .08 for q in holes):
            f.upright("LINING JOINT", "plate_white", [(d - .024, y - .0008), (d - .020, y - .004), (d + .020, y - .004), (d + .024, y - .0008)], FLOOR + .012, z1 - .01)
            f.heads([(d, y - .004, z) for z in np.arange(FLOOR + .10, z1 - .05, .25)], .0045, "alu", out="in")


def rail(f, a, c, y, z):
    """A lashing rail: a sheet standing off the wall between two folds, a hole and a slot by turns for the hooks."""
    us = np.arange(a + .07, c - .05, .055 if f.close else .11)
    if not f.close:
        f.flat("LASHING RAIL", "galv", rect(a, z - .055, c, z + .055, 0, 1), y - .016, y - .001)
        return f.heads([(u, y - .016, z) for u in us], .016, "dark", "dot", "LASHING SLOT", "in")
    gear.rail(f, a, c, y, z)
    for s in (1, -1):
        f.along("LASHING RAIL", "galv", [(y - .001, z + s * .064), (y - .0055, z + s * .064), (y - .006, z + s * .046), (y - .0155, z + s * .040), (y - .001, z + s * .040)], a, c)
    f.heads([(u, y - .0055, z + s * .055) for u in np.arange(a + .06, c - .03, .25) for s in (1, -1)], .0055, "steel", out="in")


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
        for x in (-1, 1):
            b.box("PARTITION GRIP", "stainless", tuple(sorted((d + x * .013, d + x * .018))), (.305, .355), (BASE + .92, BASE + 1.10), .002)
            b.rod("PARTITION GRIP", "stainless", [(d + x * .014, .332, BASE + 1.03), (d + x * .055, .332, BASE + 1.03), (d + x * .060, .322, BASE + 1.03), (d + x * .060, .215, BASE + 1.03)] if b.v.close else [(d + x * .014, .332, BASE + 1.03), (d + x * .055, .215, BASE + 1.03)], .009, 8)
        if b.v.close:
            for z in (BASE + .20, BASE + 1.0, max(z for _q, z in o) - .20):
                b.rod("PARTITION HINGE", "stainless", [(d + .030, -.418, z - .045), (d + .030, -.418, z + .045)], .010, 10)
                b.box("PARTITION HINGE", "stainless", (d + .013, d + .017), (-.412, -.36), (z - .040, z + .040), .001)


def deck(b, up, d0, d1, y, v):
    """Boards on beams that hang between rails in the walls."""
    z = FLOOR + up
    b.box("SECOND FLOOR", "plywood", (d0, d1), (-y + .02, y - .02), (z - .020, z), 0, seg=0)
    b.box("DECK EDGE", "alu", (d1 - .012, d1 + .012), (-y + .02, y - .02), (z - .115, z + .012), .004)
    b.box("DECK RAIL", "alu", (d0, d1), (y - .045, y - .003), (z - .115, z - .020), .004, both=True)
    for d in np.linspace(d0 + .20, d1 - .30, max(2, round((d1 - d0) / .8))):
        b.box("DECK BEAM", "alu", (d - .025, d + .025), (-y + .045, y - .045), (z - .110, z - .020), .003)
