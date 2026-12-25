"""Decks for cars on a trailer or a semi-trailer (task 0884h), open or closed: the deck kit of the car transporter (``car_decks``, ``car_deck_parts``, 0894c), worked
out for this trailer's length, its wheels and its neck. x = 0 the front edge of the trailer, z = 0 the beams' upper edge."""
from __future__ import annotations

import math

import numpy as np

from .. import car_decks as C
from ..bodies import car_transporter as T
from ..car_deck_parts import Works
from ..spec import Field, Option
from ..trailer_chassis._kit import Bench, Door, opened
from ..trailer_chassis.frames_cars import LOW
from ..trailer_frame import Body

_ASK = ("ahead", "neck", "rear", "axles", "tyre_r", "floor", "pin", "wide")
HARD = .07                               # what a roof takes


class Deck:
    """The trailer as the car transporter's drawing knows a truck."""
    def __init__(self, v):
        self.v, self.shift = v, round(v.neck + v.ahead, 4) if v.neck else 0.0
        self.length, self.frame_z = round(v.rear + v.ahead - self.shift, 4), v.floor
        self._got, self._module = {"length": self.length}, v._module
        self.pose, self.decks, self.over = ("loading" if v.loading == "yes" else "road"), v.decks if hasattr_(v, "decks") else "two", "yes"
        self.top = "cover" if v._module.id == "car_box" else "open"
        self.carries, self.places, self.cars, self.load, self.look = v.carries, v.places, v.cars, v.load, v.look
        self.lift, self.steel = "arm" if self.top == "cover" else v.lift, "painted" if self.top == "cover" else v.steel
        self.hitch = "none"

    def __getattr__(self, n):
        return getattr(self.v, n)


def hasattr_(v, n):
    return n in v._got


def carrier(t: Deck) -> C.Carrier:
    v, closed = t.v, t.top == "cover"
    f0 = -v.ahead + t.shift
    wheels = tuple((round(a - f0, 3), v.tyre_r) for a in v.axles)
    cab = (-t.shift + .02, -.02, round(v.pin + .32, 3)) if v.neck else None
    front = -t.shift + .06 if v.neck else (.06 if closed else -.55)
    rear = t.length - (.10 if closed else 0)
    return C.Carrier(t.length, t.frame_z, wheels, cab if t.decks == "two" else None, front if t.decks == "two" else max(front, .06), round(rear, 3), top=C.TOP - (HARD if closed else 0), decks=2 if t.decks == "two" else 1, room=T.ROOM)


def load_of(t: Deck) -> C.Load:
    c = carrier(t)
    if t.frame_z != LOW or t.length < 3.5:
        return C.Load(c, (), (), c.floor())                            # (tried on a frame that is not for cars: that is said by ``needs``, no need to work it out)
    return C.arrange(c, T.cars(t))


def works(b, t) -> Works:
    load, down = load_of(t), t.pose == "loading"
    return Works(b, load, t.frame_z, flat=1.0 if down or t.carries == "none" else 0.0, down=1.0 if down and load.upper else 0.0, out=down, metal="body" if t.steel == "painted" else T.METAL, empty=t.carries == "none")


def make(v):
    t = Deck(v)
    b = T._Shop(t)
    w = works(b, t)
    load, two, L = w.load, bool(w.load.upper), t.length
    w.lower()
    if two:
        w.posts()
        w.upper(ropes=t.top != "cover")
        w.arms(t.lift)
        if t.top != "cover":
            w.ladder(w.rig.a[0], load.floor[0][1] + .12, w.rig.a[1] - .10)
        w.cable_chain()
    elif t.top != "cover":
        T.board(w)
    if t.top != "cover":
        w.ramps(two)
    at = min(w.c.tail() + .10, L - .55)
    if t.top != "cover":
        w.levers(at)
        w.spare_chocks(at)
    for k in T.shown(t, load):
        w.car(k, v.look == "covers", T.PAINTS[k % len(T.PAINTS)], bare=v.look == "yours")
    b.boxes = T.boxes(w, t) if t.top != "cover" else []
    m = b.done(1)
    m.parts = [q.moved(t=(-t.shift, 0, 0)) for q in m.parts]
    m.far = [q.moved(t=(-t.shift, 0, 0)) for q in m.far]
    m.lamps = [_lamp(q, t.shift) for q in m.lamps]
    if t.top == "cover":
        shell(v, t, m)
    return m


def _lamp(q, by):
    from dataclasses import replace
    return replace(q, at=(q.at[0] - by, *q.at[1:])) if by else q


# --------------------------------------------------------------------------------------------- closed
def shell(v, t, m):
    """Hard walls and a roof round the decks, over the neck too; the rear wall is a gate that folds down as the way in, a small door in the left side."""
    s = Bench(v, zone=1)
    a, r, w, z1 = 0.0, v.rear + v.ahead, v.wide / 2, C.TOP - v.floor
    n, zn, z0 = t.shift, v.pin + .30 - v.floor, -.12
    out = [(a, zn), (n, zn), (n, z0), (r - .06, z0), (r - .06, z1 - .05), (a, z1 - .05)] if n else [(a, z0), (r - .06, z0), (r - .06, z1 - .05), (a, z1 - .05)]
    door = (n + .55, n + 1.35)
    s.side_plate("SIDE WALL", "body", out, (w - .030, w), holes=[[(door[0], .32), (door[1], .32), (door[1], 2.22), (door[0], 2.22)]], bevel=0, both=False)
    s.side_plate("SIDE WALL", "body", out, (-w, -w + .030), bevel=0, both=False)
    s.zone = 1
    s.box("ROOF", "body", (a, r - .06), (-w + .03, w - .03), (z1 - .035, z1 - .005), .004, 0)
    s.box("ROOF RAIL", "alu", (a, r - .05), (w - .055, w + .004), (z1 - .09, z1), .014, 2, both=True)
    s.box("FRONT WALL", "body", (a, a + .035), (-w + .03, w - .03), (zn if n else z0, z1 - .03), .004, 0)
    for y in (w - .05, -w + .01):
        s.box("FRONT POST", "alu", (a - .004, a + .07), (y - .004, y + .044), (zn if n else z0, z1 - .005), .016, 2)
        s.box("REAR POST", "alu", (r - .12, r - .055), (y - .004, y + .044), (z0, z1 - .005), .010)
    s.box("SILL", "alu", (n, r - .05), (w - .04, w + .006), (z0 - .06, z0 + .10), .010, both=True)
    if n:
        s.box("NECK FLOOR", "alu", (a + .03, n), (-w + .03, w - .03), (zn, zn + .03), .003, 0)
        s.box("NECK SILL", "alu", (a, n), (w - .04, w + .006), (zn - .04, zn + .09), .010, both=True)
        s.box("NECK WALL", "alu", (n - .02, n), (-w + .03, w - .03), (z0, zn), .003, 0)
    if s.near:
        for d in np.arange(1.25, r - .3, 1.25):
            if not door[0] - .1 < d < door[1] + .1:
                s.box("PANEL JOINT", "alu", (d - .02, d + .02), (w - .001, w + .003), ((zn if d < n else z0) + .10, z1 - .09), 0, 0)
            s.box("PANEL JOINT", "alu", (d - .02, d + .02), (-w - .003, -w + .001), ((zn if d < n else z0) + .10, z1 - .09), 0, 0)
        for d in (*np.arange(.6, r - .4, 1.8),):
            s.box("ROOF LAMP", "alu", (d, d + .6), (-.06, .06), (z1 - .055, z1 - .036), .004)
        for d, z in ((door[0] - .16, 1.2), (r - .6, z1 - .5)):          # louvres
            for k in range(5):
                s.box("LOUVRE", "alu", (d - .09, d + .09), (-w - .010, -w), (z + .035 * k, z + .035 * k + .022), .002, 0)
    # the small door: hinged at its front edge
    leaf = Bench(v, zone=1)
    leaf.box("SIDE DOOR", "body", (door[0] + .008, door[1] - .008), (w - .026, w + .002), (.328, 2.212), .004, 1, node="side_door")
    if s.near:
        leaf.box("SIDE DOOR HANDLE", "black", (door[1] - .17, door[1] - .06), (w + .002, w + .020), (1.18, 1.30), .006, 1, node="side_door")
        for z in (.55, 1.95):
            leaf.box("SIDE DOOR HINGE", "steel", (door[0] - .04, door[0] + .07), (w + .001, w + .013), (z, z + .06), .004, 1, node="side_door")
    s.m.doors["side_door"] = Door((-door[0], w, 1.2), "z", 100.0)
    # the gate: the whole rear wall, hinged at its foot
    zf = float(np.interp(t.length, *np.array(load_of(t).floor).T)) - v.floor - .02
    leaf.box("REAR GATE", "body", (r - .052, r - .004), (-w + .045, w - .045), (zf, z1 - .10), .006, 1, node="gate")
    if s.near:
        for y in np.linspace(-w + .2, w - .2, 6):
            leaf.box("GATE RIB", "alu", (r - .085, r - .052), (y - .02, y + .02), (zf + .05, z1 - .2), .003, 1, node="gate")
        for y in (.62, -.62):
            leaf.box("GATE TRACK", "steel", (r - .092, r - .085), (y - .28, y + .28), (zf + .05, z1 - .2), .002, 0, node="gate")
            leaf.tube("GATE LOCK ROD", "steel", [(r + .012, y, zf + .1), (r + .012, y, z1 - .2)], .012, 8, node="gate")
        for y in (w - .09, -w + .09):
            leaf.tube("GATE RAM", "chrome", [(r - .16, y, zf + .9), (r - .08, y, zf + 1.7)], .020, 10)
        leaf.tube("GATE HINGE", "steel", [(r - .03, -w + .1, zf - .01), (r - .03, w - .1, zf - .01)], .022, 10)
    long, high = z1 - .10 - zf, zf + v.floor
    s.m.doors["gate"] = Door((-(r - .03), 0.0, zf), "y", round(90 + math.degrees(math.asin(min(.8, (high - .03) / long))), 2))
    share = {**({"gate": 1.0} if v.car_doors != "shut" else {}), **({"side_door": 1.0} if v.car_doors == "open" else {})}
    k = len(leaf.m.parts)
    parts = opened(leaf.m.parts, s.m.doors, share) if share else leaf.m.parts
    assert len(parts) == k
    top = s.ready([(a, n, w, zn, z1), (n, r - .06, w, z0, z1)] if n else [(a, r, w, z0, z1)])
    m.parts += top.parts + parts
    m.far = top.far
    m.doors.update(s.m.doors)


# --------------------------------------------------------------------------------------------- what it says of itself
def _high(v):
    t = Deck(v)
    if t.top == "cover":
        return C.TOP - v.floor
    return T._ends(load_of(t), t.frame_z, 1.0 if t.carries == "none" else 0.0, t.look, t.carries, t.top, t.length)[0]


def _refuses(v):
    t = Deck(v)
    out = ()
    if t.top == "cover" and v.loading == "yes" and v.car_doors == "shut":
        out = (("Cars drive in over the rear gate: it is shut", "body_loading", "car_doors"),)
    return (*out, *((w, "body_places", "body_load", "body_cars", "body_decks", "length", "body") for w in (() if not v.cars and v.places == "auto" else load_of(t).words)))


def tonnes_on(v) -> float:
    t = Deck(v)
    load = load_of(t)
    return round(sum(load.stands[k].car.weight for k in T.shown(t, load)) / 1000, 2)


def site(v, x0=0.0, name="Car transporter"):
    """Its places for the planner (``core/park_slots``); ``x0`` = x of the trailer's front edge."""
    t = Deck(v)
    return C.places(load_of(t), x0 - t.shift, name)


_KEPT = {f.id: f for f in T.FIELDS}
_CARS = tuple(_KEPT[i] for i in ("carries", "load", "places", "cars", "look"))
_LOADING = Field("loading", "Decks", (Option("no", "On the road", 1), Option("yes", "Rear down, ramps out", 0)))
_WHY = (("cars", "Decks for cars are for a frame that is made for them"),)
MODULES = (
    Body("car_decks", "Decks for cars", make, weight=1, version=1, asks=_ASK, fields=(*_CARS, _KEPT["decks"], _KEPT["lift"], _KEPT["steel"], _LOADING), high=_high, closed=False, dense=.9, mass=lambda v: .42 * (v.rear + v.ahead), needs=_WHY,
         special=lambda v: v.loading == "yes", refuses=_refuses, carries=tonnes_on),
    Body("car_box", "Closed, for cars", make, weight=.6, version=1, asks=_ASK, fields=(*_CARS, _KEPT["decks"], _LOADING), states=(Field("car_doors", "Gate and door", (Option("shut", "Shut", 1), Option("rear", "Gate down", 0), Option("open", "Gate down, side door open", 0))),),
         away={("car_doors", "rear"): {"gate": 1.0}, ("car_doors", "open"): {"gate": 1.0, "side_door": 1.0}}, moving={"gate": "Rear gate", "side_door": "Side door"}, high=_high, closed=False, dense=.9, mass=lambda v: .62 * (v.rear + v.ahead),
         needs=_WHY, special=lambda v: v.loading == "yes" or v.car_doors != "shut", back=lambda v: 0.0 if v.car_doors == "shut" else 3.1, refuses=_refuses, carries=tonnes_on),
)
