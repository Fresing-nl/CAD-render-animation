"""King pin, drawbars and the ball of a trailer behind a car: plain ones (task 0884a; in detail: 0884d, i)."""
from __future__ import annotations

from ..trailer_frame import Coupling
from ._kit import Bench, Door, rbox, revolve


def king_pin(v):
    s = Bench(v)
    s.king_pin(v.pin, -v.ahead + min(.15, v.ahead * .1), .95)
    return s.ready()


def _eye(s, z, node="body", r=.045):
    s.add(revolve("DRAWBAR EYE", "steel", [(.025, -.022), (.055, -.022), (.055, .022), (.025, .022)], 20, "z", closed=True, node=node).moved(t=(0, 0, z)))
    s.tube("DRAWBAR", s.frame, [(.045, 0, z), (.34, 0, z)], r, 10, node=node)


def drawbar(v):
    """An A of two beams that turns with the front axle: node "dolly", about the middle of its axles."""
    s = Bench(v)
    t, z = v.turns, v.pin
    _eye(s, z, "dolly")
    top = v.floor - .30
    h = min(z, top - .10)
    for y in (.34, -.34):
        s.tube("DRAWBAR", s.frame, [(.30, y * .12, z), (t - .55, y * 1.5, h), (t + .2, y * 1.5, h)], .055, 8, node="dolly")
    s.add(rbox("TURNTABLE FRAME", s.frame, (1.10, 1.24, .10), (-t, 0, top - .07), .01, 1, "dolly"))
    s.add(revolve("TURNTABLE", "steel", [(.40, 0), (.55, 0), (.55, .05), (.40, .05)], v.pick(32, 32, 10), "z", closed=True, node="dolly").moved(t=(-t, 0, top - .02)))
    if v.near:
        s.add(revolve("TURNTABLE RING", s.frame, [(.38, 0), (.57, 0), (.57, .05), (.38, .05)], 32, "z", closed=True).moved(t=(-t, 0, top + .032)))
    s.m.doors["dolly"] = Door((-t, 0.0, 0.0), "z", 90.0)
    return s.ready()


def stiff(v):
    """A drawbar that is one with the frame: the axles stand in the middle."""
    s = Bench(v)
    z, L = v.pin, v.bar_long
    _eye(s, z)
    h = v.floor - .22
    for y in (1, -1):
        s.tube("DRAWBAR", s.frame, [(.30, y * .05, z), (L * .55, y * .34, min(z, h)), (L + .35, y * .52, h - .04)], .060, 8)
    s.tube("DRAWBAR BRACE", s.frame, [(L * .55, -.34, min(z, h)), (L * .55, .34, min(z, h))], .04, 8)
    return s.ready()


def ball(v):
    s = Bench(v)
    z, L = v.pin, v.bar_long
    s.add(revolve("BALL HEAD", "steel", [(0, .055), (.032, .045), (.044, .015), (.044, -.03), (0, -.03)], 16, "z").moved(t=(0, 0, z)))
    s.box("BALL COUPLING", "steel", (.02, .26), (-.035, .035), (z - .02, z + .045), .012, 2)
    s.box("BALL HANDLE", "black", (.08, .24), (-.018, .018), (z + .05, z + .085), .010, 2)
    h = v.floor - .10
    for y in (1, -1):
        s.tube("DRAWBAR", "galv", [(.20, y * .03, z), (L, y * (v.wide * .30), h), (L + .6, y * (v.wide * .30), h)], .032, 8)
    return s.ready()


MODULES = (
    Coupling("king_pin", "King pin, on a fifth wheel", king_pin, weight=9, asks=("pin", "ahead", "paint"), how="fifth_wheel", height=(.95, 1.35, 1.15), ahead=(.50, 2.00, 1.60), fold=90.0, close=False),
    Coupling("drawbar", "Drawbar that turns the front axle", drawbar, weight=2, asks=("pin", "turns", "floor", "paint"), how="drawbar", height=(.40, 1.05, .82), ahead=(1.00, 4.00, 1.75), turns=True, fold=70.0, needs=(("-light", "A front axle that turns needs a heavier frame than this light bed"),),
             close=False),
    Coupling("bar", "Stiff drawbar, axles in the middle", stiff, weight=2, asks=("pin", "bar_long", "floor", "paint"), how="drawbar", height=(.35, 1.05, .82), ahead=(1.20, 5.00, 2.20), fold=60.0, close=False),
    Coupling("ball", "Ball coupling, behind a car", ball, weight=.5, asks=("pin", "bar_long", "floor", "wide"), how="ball", wide=(1.2, 2.55), needs=(("light", "Behind a car goes a light bed"),), height=(.35, .50, .42), ahead=(.80, 2.50, 1.30), fold=70.0, close=False),
)
