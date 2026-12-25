"""What a trailer stands on alone (task 0884a; the legs in detail: 0884d). x = 0 the middle of the leg, z = 0 the road. What slides or folds has the
node "legs"; the choice "legs" says how it stands."""
from __future__ import annotations

from ..trailer_frame import Stand
from ._kit import Bench, Door, opened, rbox, revolve


def _legs(style):
    def make(v):
        s = Bench(v)
        s.legs(0.0, v.top, v.leg_y, v.legs == "up", style, v.girder, v.under if v.girder < .35 else None)
        if not v.near:
            s.m.parts = [q for q in s.m.parts if q.name not in ("LEG BRACE", "LEG CRANK", "LEG SHAFT")]
        return s.ready()
    return make


def _slides(s, v, parts, up):
    s.m.doors["legs"] = Door((0.0, 0.0, .5), "slide", (0.0, 0.0, up))
    s.add(opened(parts, s.m.doors, {"legs": 1.0}) if v.legs == "up" else parts)


def ram(v):
    """Two rams under a goose neck."""
    s, parts = Bench(v), []
    for y in (v.leg_y, -v.leg_y):
        parts += [rbox("LEG INNER", "steel", (.10, .10, 1.02), (0, y, .53), .008, 1, "legs"), rbox("LEG FOOT", "chassis", (.26, .34, .02), (0, y, .01), .004, 0, "legs")]
    _slides(s, v, parts, .42)
    return s.ready()


def prop(v):
    """Two props under the neck of heavy modules; on the road they are taken off."""
    s, parts = Bench(v), []
    if v.legs == "down":
        for y in (v.leg_y, -v.leg_y):
            parts += [rbox("LEG INNER", "steel", (.10, .10, v.top - .02), (0, y, (v.top + .02) / 2), .008, 1, "legs"), rbox("LEG FOOT", "chassis", (.34, .34, .02), (0, y, .01), .004, 0, "legs")]
    s.add(parts)
    return s.ready()


def support(v):
    """One leg on a drawbar."""
    s = Bench(v)
    z = v.pin
    s.box("LEG", s.frame, (-.045, .045), (-.045, .045), (.34, z + .22), .008)
    s.box("LEG HOLDER", s.frame, (-.06, .06), (-.25, .25), (z - .05, z + .05), .008)
    _slides(s, v, [rbox("LEG INNER", "steel", (.07, .07, .50), (0, 0, .27), .006, 1, "legs"), rbox("LEG FOOT", "chassis", (.22, .22, .02), (0, 0, .01), .004, 0, "legs")], .28)
    s.tube("LEG CRANK", "steel", [(0, 0, z + .22), (0, 0, z + .27), (.14, 0, z + .27), (.14, 0, z + .33)], .010, 6)
    return s.ready()


def jockey(v):
    """A jockey wheel on the drawbar of a trailer behind a car."""
    s = Bench(v, "galv")
    z = v.pin
    s.tube("LEG", "galv", [(0, .11, z - .12), (0, .11, z + .30)], .030, 12)
    s.box("LEG HOLDER", "galv", (-.035, .035), (.0, .14), (z - .03, z + .03), .006)
    wheel = revolve("LEG WHEEL", "rubber", [(0, -.03), (.10, -.03), (.10, .03), (0, .03)], 20, node="legs").moved(t=(-.0, .11, .10))
    fork = rbox("LEG INNER", "steel", (.045, .09, .06), (0, .11, .22), .006, 1, "legs")
    tube = rbox("LEG INNER", "steel", (.04, .04, max(.05, z - .27)), (0, .11, (z + .13) / 2 - .02), .006, 1, "legs")
    _slides(s, v, [wheel, fork, tube], .20)
    s.tube("LEG CRANK", "steel", [(0, .11, z + .30), (0, .11, z + .34), (.12, .11, z + .34), (.12, .11, z + .39)], .009, 6)
    return s.ready()


_MOVES = {"legs": "Landing legs"}
MODULES = (
    Stand("square", "Landing legs with foot plates", _legs("square"), weight=9, asks=("top", "leg_y", "legs", "paint", "girder", "under"), at=(1.55, 3.6, 2.50), y=.74, moving=_MOVES, close=False),
    Stand("wheel", "Landing legs on small rollers", _legs("wheel"), weight=1, asks=("top", "leg_y", "legs", "paint", "girder", "under"), at=(1.55, 3.6, 2.35), y=.76, half=.15, moving=_MOVES, close=False),
    Stand("ram", "Two rams under the neck", ram, weight=.3, asks=("leg_y", "legs"), at=(1.10, 2.7, 1.68), y=.62, half=.13, moving=_MOVES, close=False),
    Stand("prop", "Two props under the neck", prop, weight=.2, asks=("top", "leg_y", "legs"), at=(2.3, 3.9, 3.0), y=.35, half=.17, loose=True, close=False),
    Stand("support", "A leg on the drawbar", support, weight=1, asks=("pin", "legs", "paint"), at=(.8, .8, .80), y=0.0, high=lambda q: q.pin + .34, couples=("bar", "yard_bar"), moving={"legs": "The leg on the drawbar"}, close=False),
    Stand("jockey", "A jockey wheel", jockey, weight=1, asks=("pin", "legs"), at=(.3, .9, .45), y=.11, high=lambda q: q.pin + .40, couples=("ball",), moving={"legs": "Jockey wheel"}, close=False),
    Stand("none", "Nothing: its front axle carries it", None, weight=2, couples=("drawbar",)),
)
