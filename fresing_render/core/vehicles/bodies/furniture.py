"""Furniture and high-volume box: tall, smooth, on wish over the cab too; double doors in its right side (task 0883g)."""
from __future__ import annotations

import math

import numpy as np

from ..kit import SIDE, plate
from . import _inside as I, _places as S
from ..truck_frame import Body, Field, Option
from ._closed import FLOOR, OPEN, REAR, SUB, W, Closed, base, bearing, front, height, roof, side_door, wall

USUAL, REACH, LEAST = 2.80, 1.25, .45                    # over the cab: how far, and how high it must be to make sense


def high(v):
    return v.height or USUAL


def nose(b, z0, reach=REACH):
    """The part over the cab: its front rounded from the roof down, its underside a hand above the cab."""
    h, t, r, REACH = b.h, b.top, min(.42, b.top - z0 - .12), reach
    arc = [(-REACH + r - r * math.cos(a), t - .02 - r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, b.v.pick(14, 9, 4))]
    o = [(.02, z0), (-REACH + .10, z0), (-REACH, z0 + .09), *arc, (.02, t - .02)]
    b.put(plate("NOSE PANEL", "body", [(-d, z) for d, z in o], SIDE, -h + .016, h - .016))
    edge = lambda k: [(-REACH - k + (r + k) - (r + k) * math.cos(a), t - .02 - r + (r + k) * math.sin(a)) for a in np.linspace(0, math.pi / 2, b.v.pick(14, 9, 4))]        # noqa: E731
    outer = [(.0, z0 - .012), (-REACH + .09, z0 - .012), (-REACH - .012, z0 + .085), *edge(.012), (.0, t - .008)]
    inner = [(.0, z0 + .055), (-REACH + .12, z0 + .055), (-REACH + .055, z0 + .12), *edge(-.055), (.0, t - .075)]
    b.across("NOSE EDGE", "alu", [*outer, *inner[::-1]], h - .040, h, both=True)
    if b.near:
        b.rivets([(-d, h + .001, z0 + .022) for d in np.arange(.08, REACH - .15, .15)], .006)


def make(v):
    b = Closed(v, high(v))
    behind, beside = v.open in ("rear", "all"), v.open in ("side", "all")
    over = v.over == "yes"
    z0 = v.cab_roof - v.frame_z + .08 if over else 0.0
    things, holes = S.Things(b, v), {}
    base(b)
    front(b, z1=z0 if over else None)
    S.cut_front(b, things)
    n = {"none": 0, "one": 1, "two": 2}[v.side_doors]
    for s in (1, -1):
        with b.only(s):
            hole = holes["left" if s > 0 else "right"] = things.holes("left" if s > 0 else "right") if v.places is not None else tuple(side_door(b, d, min(b.top - .22, FLOOR + 2.25), node=f"side_door{k + 1}_l", share=1.0 if beside else 0.0, wide=1.15) for k, d in enumerate((.55, b.L * .55)[:n])) if s < 0 else ()
            (wall if v.places is None else S.side_wall)(b, "plain", hole, d0=.0 if over else .07, inside="ply_wall")
            if b.near and v.look == "band":                                  # a pressed band with an edge above and below
                for z in (b.top * .46, b.top * .46 + .30):
                    for a, e in S.spans(.09, b.L - .11, hole, z - .014, z + .014):
                        b.box("PANEL BAND", "alu", (a, e), (b.h - .014, b.h - .002), (z - .014, z + .014), .005, both=True)
    boxes = [((0, b.L), (-b.h, b.h), (.04, b.top))]
    roof(b, "milk" if v.skin == "light" else "body")
    S.cut_roof(b, things)
    if over:
        nose(b, z0)
        boxes.append(((-REACH, 0), (-b.h, b.h), (z0, b.top)))
    fr = S.rear_of(b, v, things, behind, "alu" if v.frame == "usual" else v.frame, **({"hinges": 5} if v.rear == "double" else {}), **({"brow": (REACH + .002, z0 + .15)} if over else {}))
    if S.shows(v):
        I.inside(b, v, .047, .051, holes, fr[0], fr[2])
        if v.cargo != "none":
            household(b, I.split_at(v) if v.partition != "none" else 0, I.deck_at(v, high(v)) if v.deck != "none" else 9)
    things.draw()
    m = b.finish(boxes, logo=-.0115)
    if v.look == "band":
        m.logo = [(s, x, b.top * .46 + .15, w, .24, y) for s, x, z, w, _h, y in m.logo]
    if v.places is not None:
        things.sticker(m)
    return m


def household(b, d0=0.0, under=9.0):
    """A removal on its way: wardrobes, a sofa on its end, cartons, a rolled carpet."""
    d, k = max(.35, d0 + .08), 0
    if not b.near:
        m = max(b.L * .55, d)
        if m - d > .1:
            b.box("CARTONS", "carton", (d, m), (-1.18, 1.18), (FLOOR, FLOOR + min(under - .15, 1.85)), 0, seg=0)
        return b.box("CARTONS", "carton", (m, b.L - 1.0), (-1.18, 1.18), (FLOOR, FLOOR + min(under - .15, 1.35)), 0, seg=0)
    y0 = 1.18
    while d < b.L - 1.0:
        deep = (.62, .95, .50, .80)[k % 4]
        for s in (1, -1):
            z = FLOOR
            for hi, mat, name in ((((1.95, "wood", "WARDROBE"),), ((.45, "carton", "CARTONS"), (.45, "carton", "CARTONS"), (.45, "carton", "CARTONS")), ((.80, "wood", "SIDEBOARD"), (.42, "carton", "CARTONS"), (.40, "carton", "CARTONS")),
                                   ((2.00, "trim", "SOFA"),))[(k + (s > 0) * 2) % 4]):
                if z + hi > FLOOR + under - .13:                              # (a second floor hangs there)
                    break
                b.box(name, mat, (d, d + deep - .03), (s * .04, s * y0) if s > 0 else (-y0, -.04), (z, z + hi - .002), .04 if name == "SOFA" else .006)
                if b.near and name == "WARDROBE":
                    b.box("WARDROBE JOINT", "dark", (d - .003, d + deep - .026), (s * .605 - .003, s * .605 + .003), (z + .08, z + hi - .05), 0, seg=0)
                    for q in (-.05, .05):
                        b.box("WARDROBE GRIP", "steel", (d + deep - .032, d + deep - .012), (s * .605 + q - .006, s * .605 + q + .006), (z + .95, z + 1.15), .003)
                z += hi
        d, k = d + deep, k + 1
    if under > 5 and not d0:
        b.rod("CARPET", "red_hose", [(d + .1, -.55, FLOOR), (d + .02, -.55, FLOOR + 2.0)], .11, 14)


def check(v, lay):
    yield from S.nothing_opens(v, "side_doors")
    yield from I.check(v, high(v))
    if v.over == "yes":
        room = lay.frame_z + SUB + high(v) - lay.seam.roof - lay.drop - .08
        if room < LEAST - 1e-6:
            yield f"Over this cab {max(0, room):.2f} m are left up to the roof; a box over the cab needs {LEAST:.2f} m", ("body_over", "cab", "body_height")
        elif lay.top > lay.seam.roof + lay.drop + .01:
            yield "Where the box stands over the cab nothing else fits on the cab's roof", ("roof", "body_over")


def walls(v, lay):
    return S.walls(v, lay, high(v), W, over=v.over == "yes")


def stands(v):
    tall = round(min(2.22, SUB + high(v) - .22 - S.BASE), 3)
    return [["door", {"wall": "right", "at": round(d, 3), "wide": 1.15, "high": tall}] for d in (.55, v.bed * .55)[:{"none": 0, "one": 1, "two": 2}[v.side_doors]]]


FIELDS = (Field("over", "Over the cab", (Option("no", "No", 2), Option("yes", "Yes", 3))),
          Field("look", "Walls", (Option("smooth", "Smooth", 3), Option("band", "Smooth with a band", 2))),
          Field("side_doors", "Doors in the right side", (Option("one", "One", 3), Option("two", "Two", 1.5), Option("none", "None", 1))),
          Field("rear", "Rear", (Option("double", "Two doors", 1), Option("roller", "Roller door", 0), S.CLOSED)),
          height(2.4, 3.05), OPEN(Option("side", "Side doors open", 0), Option("all", "Everything open", 0)),
          Field("cargo", "Inside", (Option("none", "Empty", 1), Option("household", "Furniture and cartons", 1))), S.PLACES, *I.fields())
MODULE = Body("furniture", "Furniture box", make, version=2, weight=2, fields=FIELDS, length=(4.8, 9.6, .05, 7.2), high=lambda v: SUB + high(v) + S.tops(v), width=lambda v: W, floor_at=FLOOR, bearing=bearing,
              gives=("floor", "closed"), mass=lambda v: .7 + .22 * v.bed + I.heavier(v), asks=("bed", "cab_roof", "frame_z", "tyres_up", "side_steps"), over_tyres=.10, usual=REAR, check=check,
              walls=walls, stands=stands, short=("side_doors",), says=lambda v: I.says(v, high(v)))
