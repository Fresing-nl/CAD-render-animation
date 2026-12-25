"""Frames that carry decks for cars, trucks and machines (task 0884h).

``car_low`` behind a tractor, ``car_bar`` behind a truck: two beams inside the wheels, every wheel on an arm of its own, so that the lower deck of
``car_decks`` lies low between them and rises over the wheels. The decks themselves are the body's (``trailer_bodies/cars.py``).
"""
from __future__ import annotations

import math

import numpy as np

from ..modular import values
from ..spec import Field, Option
from ..trailer_frame import Chassis, Deck, Lay
from ._kit import SIDE, Bench, bearers, deck, plate
from .frames import _front_axles

LOW = .62                                # the beams' upper edge


def lay_cars(q):
    a, rear = (q.neck if q.semi else q.front_d), q.whole - q.ahead
    return Lay((Deck(a, rear, LOW, "bogie"),), rear, q.group(rear), ((a + .15, rear - .9),))


def cars(v):
    s = Bench(v)
    f = "body"
    a, r, w = (v.neck - .02 if v.neck else -v.ahead), v.rear, v.wide / 2
    y0, y1, t, h = w - .655, w - .535, LOW, .20
    s.box("SIDE BEAM", f, (a, r - .12), (y0, y1), (t - h, t), .012, 2, both=True)
    free = lambda d: all(abs(d - q) > .75 for q in v.axles)            # noqa: E731
    for d in np.linspace(a + .1, r - .35, max(3, round((r - a) / (1.1 if s.near else 3)))):
        s.box("CROSS BEAM", f, (d - .035, d + .035), (-y0, y0), (t - h + .03, t - .05), .006)
        if s.near and free(d):                                        # out to the edge of the deck
            s.side_plate("DECK BRACKET", f, [(d - .035, t - .02), (d + .035, t - .02), (d + .035, t - .10), (d - .035, t - .10)], (y1 - .01, w - .03))
    s.box("REAR BEAM", f, (r - .16, r - .02), (-w + .03, w - .03), (t - h, t - .04), .012)
    if s.near:
        for y in (.20, -.20):                                         # air tanks and the hydraulic tank under the front
            s.tube("AIR TANK", "alu", [(a + 1.0, y, t - .22), (a + 1.8, y, t - .22)], .10, 16)
        s.box("PUMP BOX", "black", (a + 2.0, a + 2.6), (-.35, .35), (t - .40, t - .10), .02, 2)
    if not v.neck:
        s.box("FRONT BEAM", f, (a - .01, a + .16), (-w + .03, w - .03), (t - h - .02, t), .014, 2)
    far = [plate("w", f, [(-a, t - h), (-r, t - h), (-r, t), (-a, t)], SIDE, sg * y0 if sg > 0 else -y1, sg * y1 if sg > 0 else -y0) for sg in (1, -1)]
    return s.ready([], far)


_COMMON = dict(axle=("arm",), over=.0, girder=.49, flat=LOW, beams=LOW, out=.02, close=True, under=lambda q: .42, marks=lambda q, d: (q.pin + .10, .56) if q.semi and d < q.neck else (LOW - .08, 0.0))
_START = {"body": "car_decks", "axle": "arm", "tyre": "445/45R19.5", "guards": "none", "frame_paint": "body", "axles": 2}


# --------------------------------------------------------------------------------------------- two wheel troughs for trucks and buses
def lay_trough(q):
    a, rear = q.neck, q.whole - q.ahead + q.pull
    return Lay((Deck(q.front_d, a, q.neck_z, "neck"), Deck(a, rear, q.floor)), rear, q.group(rear), ((a + .15, rear - .35),), split=(round(a + .34 * (q.whole - q.ahead - a), 3),) if q.F.pull else ())


def _longer(q):
    """As far out as the bus on it asks, in steps."""
    n = q.L.size(values(q.L, q.own("load", q.L), {}))[0] if q.L.make and q.L.on == "bed" else 0.0
    short = n + .10 - (q.auto("length", q.F.numbers["length"][3]) - q.ahead - q.neck)
    return float(min(q.F.pull[0], math.ceil(short / q.F.pull[2] - 1e-6) * q.F.pull[2])) if short > 0 else 0.0


def trough(v):
    """Two sunk runways that a truck's or a bus's wheels stand in, a spine between them; it pulls out in the runways."""
    s = Bench(v, "body")
    f, t, w = "body", v.floor, v.wide / 2
    a, r = v.neck - .02, v.rear
    pieces = [(a, r)] if not v.pull else [(a, v.joint[0]), (v.joint[0] + v.pull, r)]
    deep, wheel = .10, 2 * v.tyre_r + .04
    for p, q in pieces:
        s.box("SPINE", f, (p, q), (-.30, .30), (max(wheel - .12, t - .34), t - .03), .012, 2)
        s.box("SPINE WALK", "alu", (p + .02, q - .02), (-.29, .29), (t - .03, t - .015), .002, 0)
        s.box("RUNWAY", "steel", (p, q), (.44, w - .02), (t - deep - .02, t - deep), .002, 0, both=True)
        for y0, y1 in ((.40, .44), (w - .022, w)):
            s.box("RUNWAY EDGE", f, (p, q), (y0, y1), (t - deep - .06, t + .02), .004, both=True)
        for d in np.arange(p + .15, q - .05, .45) if s.near else ():
            s.box("RUNWAY RIB", "steel", (d - .012, d + .012), (.45, w - .03), (t - deep, t - deep + .012), 0, 0, both=True)
        for d in np.arange(p + .3, q - .1, 1.2 if s.near else 4):
            s.box("CROSS BEAM", f, (d - .04, d + .04), (-w + .05, w - .05), (t - deep - .10, t - deep - .02), .005)
        if s.near:
            for d in np.arange(p + .5, q - .2, 1.0):
                s.tube("LASHING RING", "steel", [(d - .04, w + .001, t - .06), (d - .04, w + .035, t - .09), (d + .04, w + .035, t - .09), (d + .04, w + .001, t - .06)], .009, 6, both=True)
    if v.pull:
        c, e = v.joint[0], v.joint[0] + v.pull
        s.box("INNER SPINE", f, (c - .4, e + .4), (-.26, .26), (max(wheel - .10, t - .31), t - .05), .008)
        for y in (1, -1):
            y0, y1 = sorted((y * .52, y * (w - .12)))
            s.box("INNER RUNWAY", "steel", (c - .4, e + .4), (y0, y1), (t - deep - .06, t - deep - .025), .004)
    s.box("REAR BEAM", f, (r - .10, r), (-w, w), (t - .30, t - deep), .010)
    s.box("BED FRONT", f, (a, a + .08), (-w, w), (t - .34, t + .02), .010)
    return s.ready([(a, r, w, t - .20, t - .05)])


# --------------------------------------------------------------------------------------------- machines behind a truck
def lay_machine(q):
    a, rear = q.front_d, q.whole - q.ahead
    up = min(2.45, .34 * (rear - a)) if q.C.turns else 0.0
    main = Deck(a + up + (.45 if up else 0), rear, q.floor)
    decks = (Deck(a, a + up, round(q.floor + STEP, 3), "neck"), main) if up else (main,)
    return Lay(decks, rear, (*_front_axles(q), *q.group(rear)), ((a + .10, rear - .35),))


STEP = .16                               # the deck over the front axles stands so much higher


def machine(v):
    """A low bed of hardwood on two beams; over the axles that turn with the drawbar it stands higher, a short slope between them."""
    s = Bench(v, "body")
    f, a, r, w, t = "body", -v.ahead, v.rear, v.wide / 2, v.floor
    up = v.turns > 0
    n = a + min(2.45, .34 * (r - a)) if up else a
    m = n + .45 if up else a
    first = next((d for d in v.axles if d > m), r)
    thin = max(.05, min(.12, t - .045 - 2 * v.tyre_r + .012 - .035))
    b = t - .045
    if up:
        s.girder([(a + .05, b + STEP), (n, b + STEP), (m, b), (r - .05, b)], [(a + .05, b + STEP - .11), (n - .05, b + STEP - .11), (m + .1, b - .26), (max(m + .4, first - .85), b - .26), (max(m + .7, first - .55), b - thin), (r - .05, b - thin)], .55)
        deck(s, a, n, t + STEP, v.wide)
        s.side_plate("SLOPE", f, [(n, t + STEP - .13), (n, t + STEP), (m, t), (m, t - .13)], (w - .06, w))
        for y in (.32, .95, -.32, -.95):
            s.side_plate("SLOPE BOARD", "wood", [(n, t + STEP - .035), (n, t + STEP - .002), (m, t - .002), (m, t - .035)], (y - .28, y + .28), both=False, bevel=0)
    else:
        s.girder([(a + .05, b), (r - .05, b)], [(a + .05, b - .20), (max(a + .4, first - .85), b - .28), (max(a + .7, first - .55), b - thin), (r - .05, b - thin)], .55)
    bearers(s, m + .2, r - .2, b - .010, v.wide - .15, flat=(first - v.tyre_r - .05, v.axles[-1] + v.tyre_r + .05, max(.012, min(.07, b - .02 - 2 * v.tyre_r))))
    deck(s, m, r, t, v.wide)
    s.box("RUBBING STRIP", "rubber", (r - .02, r + .01), (.45, w - .1), (t - .14, t - .06), .01, both=True)
    return s.ready([(a, n, w, t + STEP - .14, t + STEP), (m, r, w, t - .14, t)] if up else [(a, r, w, t - .14, t)])


MODULES = (
    Chassis("car_low", "Low beams for car decks", cars, weight=.5, asks=("ahead", "rear", "wide", "neck", "axles"), lay=lay_cars, numbers={"length": (10.5, 13.7, .01, 13.6)}, fronts=("boat_neck",), tyres=("445/45R19.5",), lines=(1, 2), over_pin=-9.0,
            legs=lambda q: q.pin + .03, nose=lambda q: {"head_z": q.pin + .10, "lamp_z": q.pin + .10, "lamp_y": 1.06, "bar": False}, top=lambda q: q.pin + .27, gives=("cars", "well", "spine", "narrow_nose"),
            usual={**_START, "front": "boat_neck", "ahead": 1.0, "coupling_z": 1.10, "neck": 3.0, "legs_at": 2.45, "overhang": 2.9, "spacing": 1.31, "steering": "self"}, **_COMMON),
    Chassis("car_bar", "Low beams for car decks, behind a truck", cars, weight=.5, asks=("ahead", "rear", "wide", "neck", "axles"), lay=lay_cars, numbers={"length": (6.0, 11.0, .01, 8.4)}, fronts=("level",), tyres=("445/45R19.5",), lines=(1, 2), over_pin=-9.0,
            legs=lambda q: .5, nose=lambda q: {"head_z": .52, "lamp_z": .52, "lamp_y": 1.05, "bar": False}, gives=("cars", "well", "spine"),
            usual={**_START, "front": "level", "coupling": "bar", "stand": "support", "ahead": 1.70, "coupling_z": .46, "overhang": 3.0, "spacing": 1.31}, **_COMMON),
    Chassis("machine", "Low bed for machines, behind a truck", machine, weight=1, asks=("ahead", "rear", "floor", "wide", "axles", "tyre_r", "turns"), lay=lay_machine, numbers={"length": (6.0, 13.0, .01, 10.2), "floor": (.78, 1.10, .005, .86)},
            fronts=("level",), tyres=("235/75R17.5x2",), lines=(1, 3), over=.09, legs=lambda q: .7, girder=.55, out=.02, nose=lambda q: {"lamp_y": 1.05, "bar": False}, gives=("floor", "low"),
            usual={"body": "open", "guards": "none", "lamps": "small", "frame_paint": "body", "front": "level", "stand": "none"}, close=True),
    Chassis("trough", "Two wheel troughs, for trucks and buses", trough, weight=.5, asks=("neck", "rear", "floor", "wide", "pull", "joint", "tyre_r"), fields=(Field("tubes", "How often it pulls out", (Option("1", "Once", 1),)),), lay=lay_trough,
            numbers={"length": (11.0, 14.5, .01, 13.2), "floor": (.90, 1.30, .01, .96)}, fronts=("step",), tyres=("235/75R17.5x2",), lines=(2, 3), over=.17, pull=(5.0, 0.0, .5), pulls=_longer, legs=lambda q: q.neck_z - .24, girder=.55, out=.02,
            nose=lambda q: {"head_z": q.neck_z - .06, "lamp_z": q.neck_z + .02, "lamp_y": 1.12}, gives=("floor", "low", "pulls", "trough"),
            usual={"body": "open", "guards": "none", "lamps": "small", "frame_paint": "body"}, close=True),
)
