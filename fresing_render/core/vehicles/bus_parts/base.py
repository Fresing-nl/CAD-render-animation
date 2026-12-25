"""What every bus has (task 0888a, plain): roof and floor in equal sections, axles, wheels."""
from __future__ import annotations

import numpy as np

from ..bus_frame import Shape
from ..chassis.base import wheel as truck_wheel_of
from ._kit import Bench, bar, flat, rbox, revolve, tube


def roof(v):
    """The roof's shell from one side's upper edge to the other's, its lining and the lights in it."""
    b, L, h = Bench(v), v.length, v.half
    t = np.radians(np.linspace(0, 90, v.pick(7, 4, 2)))
    rise = v.roof_z - v.edge - .015
    arc = [(h - .22 + .22 * np.cos(a), v.edge + rise * np.sin(a)) for a in t]
    outer = [*arc, (0, v.roof_z), *((-y, z) for y, z in arc[::-1])]
    inner = [(-h + .05, v.edge), (h - .05, v.edge)]
    b.add(bar("ROOF PANEL", "body", [(0, 0, 0), (-L, 0, 0)], [*outer, *inner], [0, 1.0, 0], caps=False))
    if b.near:
        z = v.edge - .004
        b.add(flat("CEILING", "headliner", [(0, h - .06, z), (0, -h + .06, z), (-L, -h + .06, z), (-L, h - .06, z)][::-1]))
    return b.done()


def floor(v):
    """The middle of the floor and the box below it, between the wheels."""
    b, L, z = Bench(v), v.length, v.floor_z
    b.add(rbox("FLOOR", "trim", (L, 1.20, .035), (-L / 2, 0, z - .0175), 0, 0) if b.near else flat("FLOOR", "trim", [(0, -.6, z), (0, .6, z), (-L, .6, z), (-L, -.6, z)]))
    if z - .04 - v.skirt > .06:
        b.add(rbox("UNDERBODY", "chassis", (L, 1.10, z - .04 - v.skirt - .02), (-L / 2, 0, (z - .04 + v.skirt + .02) / 2), 0, 0))
    return b.done()


def deck(v):
    """The upper deck's floor and the ceiling under it."""
    b, L, z = Bench(v), v.length, v.upper_z
    b.add(rbox("FLOOR", "trim", (L, 2 * v.half - .10, .06), (-L / 2, 0, z - .03), 0, 0) if b.near else flat("FLOOR", "trim", [(0, -1.2, z), (0, 1.2, z), (-L, 1.2, z), (-L, -1.2, z)]))
    return b.done()


def axle(v):
    b, z = Bench(v), v.axle_z
    if v.twin or v.driven:                                             # a portal axle: its beam lies below the wheels' middle
        b.add(tube("REAR AXLE", "castiron", [(0, -.62, z), (0, -.50, z - .20), (0, .50, z - .20), (0, .62, z)], .06, 14 if v.near else 6))
        if v.driven:
            b.add(revolve("DIFFERENTIAL", "castiron", [(0, -.09), (.10, -.085), (.17, -.04), (.17, .04), (.12, .085), (0, .09)], 12 if v.near else 6).moved(t=(0, -.52, z - .15)))
    else:
        b.add(tube("FRONT AXLE", "castiron", [(0, -v.track + .2, z), (0, -.6, z - .20), (0, .6, z - .20), (0, v.track - .2, z)], .055, 10))
    return b.done()


def wheel(v):
    return truck_wheel_of(v)


MODULES = (
    Shape("roof", "Roof", roof, asks=("length", "half", "edge", "roof_z")), Shape("floor", "Floor", floor, asks=("length", "floor_z", "skirt")), Shape("deck", "Upper deck", deck, asks=("length", "half", "upper_z")),
    Shape("axle", "Axle", axle, asks=("axle_z", "driven", "twin", "track")), Shape("wheel", "Wheel", wheel, asks=("tyre_r", "tyre_w", "rim_r", "rim", "tread", "twin")),
)
