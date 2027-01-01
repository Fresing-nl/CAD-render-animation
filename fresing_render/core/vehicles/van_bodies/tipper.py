"""Tipper (task 0887e): to the rear or three ways, the truck's (``bodies/tipper_three.py``) lower and narrower; a cage on it for branches
and leaves."""
from __future__ import annotations

import numpy as np

from ..bodies import tipper_three as T
from ..modular import Values
from ..van_full import travel
from . import hoist
from ._kit import SIDES, WIDE, body, one

FLOOR = .36                                # above the frame
CAGE = .95                                 # how much higher the cage is than the sides


def of(v):
    return Values(v._module, {**v._got, "height": side(v)}, v.level, v.split)


def side(v):
    return v.side_height or .40


def wide(v):
    return v.width or 2.10


def caged(v, s, w, h):
    """Mesh in frames above the sides, open at the rear; it goes with the bed."""
    y, z0, z1 = w / 2 - .03, FLOOR + h + .02, FLOOR + h + CAGE
    a, e = .12, v.length - .08
    posts = np.linspace(a, e, max(2, round((e - a) / .85)) + 1)
    for d in posts:
        s.box("CAGE POST", "body", (d - .020, d + .020), (y - .040, y), (z0 - .16, z1), .004, both=True, node="tip")
    for z in (z0, z1 - .04):
        s.box("CAGE RAIL", "body", (a, e), (y - .036, y - .004), (z, z + .04), .004, both=True, node="tip")
        s.box("CAGE RAIL", "body", (a - .02, a + .02), (-y + .04, y - .04), (z, z + .04), .004, node="tip")
    s.box("CAGE BOW", "body", (e - .02, e + .02), (-y + .04, y - .04), (z1 - .04, z1), .004, node="tip")
    if not s.near:
        return
    step = .075 if s.close else .24
    for d in np.arange(a + step, e, step):
        s.tube("CAGE WIRE", "galv", [(float(d), y - .020, z0 + .03), (float(d), y - .020, z1 - .03)], .003 if s.close else .005, 4 if s.close else 3, both=True, node="tip")
    for z in np.arange(z0 + step, z1 - .05, step):
        s.tube("CAGE WIRE", "galv", [(a, y - .020, float(z)), (e, y - .020, float(z))], .003 if s.close else .005, 4 if s.close else 3, both=True, node="tip")
        s.tube("CAGE WIRE", "galv", [(a, -y + .03, float(z)), (a, y - .03, float(z))], .003 if s.close else .005, 4 if s.close else 3, node="tip")


def make(v):
    w, h = wide(v), side(v)
    cage = v.cage == "yes"
    press = hoist if v.full and v.ways == "rear" else None
    return T.make(of(v), w, h, FLOOR, (lambda s: caged(v, s, w, h)) if cage else None, press)


def high(v):
    w, h = wide(v), side(v)
    got = T.high(of(v), w / 2, h, FLOOR, FLOOR + h + CAGE if v.cage == "yes" else 0.0)
    if v.ways == "rear":
        return T.high(of(v), w / 2, h, FLOOR, max(FLOOR + 1.26, FLOOR + h + CAGE if v.cage == "yes" else 0.))
    return got


def check(v, lay):
    if v.ways == "rear" and v.pose in ("left", "right"):
        yield "This tipper tips only to the rear", ("body_pose", "body_ways")
    if v.cage == "yes" and v.pose in ("left", "right"):
        yield "With the cage on it this tipper tips only to the rear", ("body_pose", "body_cage")


MODULE = body("tipper", "Tipper", make, weight=3, full=True, asks=("bed", "wheelbase", "rear", "tyre_r", "axle_z", "frame_z", "load"), length=(2.0, 3.9, .05, 3.2), gives=("open", "tips"),
              fields=(one("ways", "Tips", ("three", "Three ways", 3), ("rear", "To the rear", 3)), one("look", "Look", ("steel", "Steel", 3), ("alu", "Aluminium sides", 2)), SIDES, WIDE,
                      one("cage", "Cage for green waste", ("no", "None", 4), ("yes", "On the sides", 1)),
                      one("pose", "Position", ("rest", "Down", 1), ("rear", "Tipped to the rear", 0), ("left", "Tipped to the left", 0), ("right", "Tipped to the right", 0)),
                      travel("raise_by", "Lift when tipping"), travel("tail", "Tailboard"), travel("drop_l", "Left board"), travel("drop_r", "Right board"),
                      one("prop", "Safety prop at full lift", ("down", "Stowed", 1), ("up", "Supporting", 0)),
                      one("cargo", "On it", ("empty", "Empty", 2), ("sand", "Sand", 1), ("gravel", "Gravel", 1), ("soil", "Soil", 1))),
              high=high, width=lambda v: wide(v) if v.pose in ("rest", "rear") else 3.6, mass=lambda v: .501 * v.bed / 3.45 if v.ways == "rear" else .25 + .13 * v.bed, least=lambda v: .5, standing=lambda v: v.pose != "rest",
              reach=lambda v: .10 if v.pose != "rear" else .55, check=check)
