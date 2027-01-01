"""Small things on a machine (task 0891a): lamps, beacon, mirrors, camera, extinguisher, fire guard, marks.

A thing is drawn standing on its edge: its foot at 0, z = out, x = forward (on an upright edge: down).
"""
from __future__ import annotations

from ..kit import Model
from ..machines import beacon, lamp
from ..parts import mirror as mirror_of
from . import forklift_35 as F35, telehandler_17 as T17
from ._kit import FRONT, Bench, Field, Option, Thing, math, np, plate, rbox, revolve, tube  # noqa: F401


def the_beacon(v):
    if v.look in T17.WEARS:
        return T17.beacon(v)
    m = Model([])
    if v.look == F35.LOOK:
        beacon(m, (.030, 0, .009), .050, .092)
        return m
    beacon(m, (0, 0, 0), .055, .11)
    return m


def work(v, look=1, name="work"):
    if v.look == F35.LOOK:
        return F35.lamp(v, look, name)
    if v.look in T17.WEARS:
        return T17.lamp(v, look, name)
    m = Model([])
    lamp(m, name, "work", (0, 0, .070), .055, look, "square", (0, 0, 0), 12)
    return m


def spot(v):
    """The blue spot on the floor behind (or before) it."""
    m = Model([])
    lamp(m, "spot", "work", (0, 0, .060), .035, -1, "round", (0, 0, 0), 25)
    return m


def tail(v):
    b = Bench(v)
    b.add(rbox("REAR LAMP", "black", (.05, .09, .10), (0, 0, .05), .010, 1))
    b.lamp("REAR LAMP", "tail.L", "tail", (.012, .075, .035), (-.026, 0, .075), (-1, 0, 0), .004)
    b.lamp("REAR LAMP", "stop.L", "stop", (.012, .075, .035), (-.026, 0, .032), (-1, 0, 0), .004)
    return b.done()


def mirror(v):
    """On the front post: the glass looks back. (x = down, z = out.)"""
    b = Bench(v)
    b.add(tube("MIRROR ARM", "black", [(0, 0, 0), (-.02, .06, .10), (-.05, .07, .16)], .009, 8), rbox("MIRROR", "black", (.24, .04, .15), (-.05, .07, .22), .02, 2), rbox("MIRROR GLASS", "mirror", (.21, .004, .125), (-.05, .049, .22), .002, 1))
    return b.done()


def camera(v):
    b = Bench(v)
    b.add(rbox("CAMERA", "black", (.05, .07, .05), (-.02, 0, .045), .010, 2), rbox("CAMERA FOOT", "black", (.03, .04, .02), (0, 0, .010), .003, 1), revolve("CAMERA LENS", "gloss", [(0, -.004), (.012, -.004), (.012, .004), (0, .004)], 14, "x").moved(t=(-.047, 0, .045)))
    return b.done()


def extinguisher(v):
    """In its holder on the rear post (x = down)."""
    b = Bench(v)
    b.add(revolve("EXTINGUISHER", "red_hose", [(0, -.17), (.050, -.17), (.055, -.15), (.055, .12), (.030, .16), (0, .16)], v.pick(24, 16, 6), "x").moved(t=(.02, 0, .075)), rbox("EXTINGUISHER HEAD", "black", (.05, .03, .05), (-.17, 0, .075), .008, 1),
          rbox("EXTINGUISHER HOLDER", "steel", (.03, .10, .016), (.02, 0, .010), .003, 1), rbox("EXTINGUISHER HOLDER", "steel", (.03, .012, .12), (.06, .058, .065), .003, 1))
    return b.done()


def fire_guard(v):
    """A grille over the hood's rear: what falls on it does not reach the engine."""
    b, w = Bench(v), v.half * .8
    b.add(*(tube("FIRE GUARD", "black", [(-.16, y, 0), (-.16, y, .10), (.16, y, .10), (.16, y, 0)], .010, 6) for y in np.linspace(-w, w, v.pick(7, 7, 3))))
    b.add(*(tube("FIRE GUARD", "black", [(x, -w, .10), (x, w, .10)], .008, 6) for x in np.linspace(-.16, .16, v.pick(7, 5, 2))))
    return b.done()


def marks(v):
    """Striped plates at the back's corners."""
    b = Bench(v)
    b.add(rbox("MARK PLATE", "lens_white", (.28, .14, .006), (0, 0, .004), .002, 1))
    for k in range(3):
        x = -.093 + .093 * k
        b.add(plate("MARK STRIPE", "lens_red", np.array([(x - .035, -.069), (x + .005, -.069), (x + .035, .069), (x - .005, .069)]), np.eye(3), .0075, .009, 0))
    return b.done()


def number(v):
    """A big plate with the fleet's number, blank: the owner's own number is a decal."""
    b = Bench(v)
    b.add(rbox("LETTERS PLATE", "plate_white", (.20, .34, .005), (0, 0, .004), .003, 1))
    return b.done()


MODULES = (
    Thing("beacon", "Beacon", the_beacon, version=3, asks=("look",), weight=4, mount=("roof_rear", "roof_front", "hood"), wide=lambda v: .13, at=lambda v: -.5 if v.look == F35.LOOK else .06 if v.look in T17.WEARS else .6, high=lambda v: .15), Thing("work_front", "Work lamps in front", work, version=2, asks=("half", "look"), budget=F35.MOST["lamp"], weight=5, mount=("roof_front",), wide=lambda v: .14, both=True, high=lambda v: .13),
    Thing("work_rear", "Work lamps at the back", lambda v: work(v, -1, "work_rear"), version=2, asks=("half", "look"), budget=F35.MOST["lamp"], weight=3, mount=("roof_rear", "hood"), wide=lambda v: .14, both=True, high=lambda v: .13), Thing("spot", "Blue spot behind it", spot, weight=1, mount=("roof_rear",), wide=lambda v: .10, at=-.6, high=lambda v: .10),
    Thing("tail", "Rear lamps", tail, weight=3, mount=("hood", "roof_rear"), wide=lambda v: .10, both=True, high=lambda v: .10), Thing("mirror_l", "Mirror on the left", mirror, weight=3, mount=("post_l",), wide=lambda v: .16), Thing("camera", "Camera at the back", camera, weight=1, mount=("roof_rear", "hood"), wide=lambda v: .08, high=lambda v: .07),
    Thing("extinguisher", "Fire extinguisher", extinguisher, weight=2, mount=("post_rear",), wide=lambda v: .13), Thing("fire_guard", "Fire guard over the engine", fire_guard, weight=.4, asks=("half",), mount=("hood",), wide=lambda v: 1.7 * v.half * .8, needs=(("engine", "A fire guard goes over an engine: this one has a battery"),)),
    Thing("marks", "Striped plates at the back", marks, weight=1, mount=("back",), wide=lambda v: .16, both=True), Thing("number", "Fleet number", number, weight=1, mount=("side_l", "back"), wide=lambda v: .36))
