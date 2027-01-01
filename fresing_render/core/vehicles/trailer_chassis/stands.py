"""What a trailer stands on alone (task 0884a; piece by piece: 0884d). x = 0 the middle of the leg, z = 0 the road. What slides or folds has the
node "legs"; the choice "legs" says how it stands."""
from __future__ import annotations

from ..chassis import _steel as S
from ..kit import tube
from ..trailer_frame import Stand
from . import _under as U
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


def _foot(s, y, wide, long, parts):
    """A round foot plate on a ball."""
    n = 24 if s.close else 10
    parts += [S.turned("LEG FOOT", "chassis", [(0, .002), (wide, .002), (wide + .004, .010), (wide - .02, .022), (.075, .034), (.060, .062), (.045, .078), (0, .080)], (0, y, 0), (0, y, 9), n, 35, "legs")]


def ram(v):
    """Two rams under a goose neck."""
    s, parts = Bench(v), []
    for y in (v.leg_y, -v.leg_y):
        if not v.near:
            parts += [rbox("LEG INNER", "steel", (.10, .10, 1.02), (0, y, .53), .008, 1, "legs"), rbox("LEG FOOT", "chassis", (.26, .34, .02), (0, y, .01), .004, 0, "legs")]
            continue
        n = 20 if s.close else 10
        parts.append(S.turned("LEG INNER", "chrome", [(0, .07), (.046, .07), (.046, 1.04), (0, 1.04)], (0, y, 0), (0, y, 9), n, 35, "legs"))
        _foot(s, y, .135, .0, parts)
        s.add(S.turned("LEG", s.frame, [(.047, .60), (.070, .60), (.074, .606), (.074, .64), (.066, .646), (.066, 1.02), (0, 1.02)], (0, y, 0), (0, y, 9), n, 35))
        s.box("LEG HOLDER", s.frame, (-.09, .09), (y - .09, y + .09), (.93, .96), .006)
        if s.close:
            for q in (-.03, .03):
                U.hose(s, "OIL HOSE", "black", [(.066, y + q, .68), (.13, y + q, .72), (.12, y + q, .86), (.05, y + q, 1.0)], .008)
    _slides(s, v, parts, .42)
    return s.ready()


def prop(v):
    """Two props under the neck of heavy modules; on the road they are taken off."""
    s, parts = Bench(v), []
    if v.legs == "down":
        for y in (v.leg_y, -v.leg_y):
            if not v.near:
                parts += [rbox("LEG INNER", "steel", (.10, .10, v.top - .02), (0, y, (v.top + .02) / 2), .008, 1, "legs"), rbox("LEG FOOT", "chassis", (.34, .34, .02), (0, y, .01), .004, 0, "legs")]
                continue
            n, h = 20 if s.close else 10, v.top - .006
            _foot(s, y, .165, 0, parts)                               # a screw in a tube, two handles to turn it
            parts += [S.turned("LEG INNER", "steel", [(0, .07), (.032, .07), (.032, h * .62), (0, h * .62)], (0, y, 0), (0, y, 9), n, 35, "legs"),
                      S.turned("LEG", "chassis", [(.034, h * .40), (.060, h * .40), (.060, h * .46), (.050, h * .47), (.050, h - .02), (.078, h - .018), (.078, h), (0, h)], (0, y, 0), (0, y, 9), n, 35, "legs"),
                      tube("LEG HANDLE", "steel", [(-.17, y, h * .43), (.17, y, h * .43)], .010, 8 if s.close else 5, "legs")]
    s.add(parts)
    return s.ready()


def support(v):
    """One leg on a drawbar."""
    s = Bench(v)
    z = v.pin
    s.box("LEG", s.frame, (-.045, .045), (-.045, .045), (.34, z + .22), .008)
    s.box("LEG HOLDER", s.frame, (-.06, .06), (-.25, .25), (z - .05, z + .05), .008)
    _slides(s, v, [rbox("LEG INNER", "steel", (.07, .07, .50), (0, 0, .27), .006, 1, "legs"), rbox("LEG FOOT", "chassis", (.22, .22, .02), (0, 0, .01), .004, 0, "legs")], .28)
    s.tube("LEG CRANK", "steel", [(0, 0, z + .22), (0, 0, z + .27), (.14, 0, z + .27), (.14, 0, z + .33)], .010, 8 if s.close else 6)
    if s.close:
        s.box("LEG COLLAR", s.frame, (-.053, .053), (-.053, .053), (.335, .375), .006)
        s.box("LEG LID", s.frame, (-.052, .052), (-.052, .052), (z + .205, z + .226), .005)
        s.add(S.turned("LEG CRANK", "black", [(0, 0), (.015, 0), (.016, .07), (.012, .076), (0, .076)], (-.14, 0, z + .27), (-.14, 0, 9), 10))
        U.bolts(s, "LEG BOLT", [(d, y, z + .05) for d in (-.040, .040) for y in (-.18, .18)], (0, 0, 1), .022, .014)
    return s.ready()


def jockey(v):
    """A jockey wheel on the drawbar of a trailer behind a car."""
    s = Bench(v, "galv")
    z = v.pin
    s.tube("LEG", "galv", [(0, .11, z - .12), (0, .11, z + .30)], .030, 12)
    s.box("LEG HOLDER", "galv", (-.035, .035), (.0, .14), (z - .03, z + .03), .006)
    c = s.close
    wheel = revolve("LEG WHEEL", "rubber", [(.055, -.026), (.085, -.030), (.098, -.022), (.10, -.010), (.10, .010), (.098, .022), (.085, .030), (.055, .026)] if v.near else [(0, -.03), (.10, -.03), (.10, .03), (0, .03)], 28 if c else 14, node="legs").moved(t=(-.0, .11, .10))
    if v.near:
        wheel = [wheel, revolve("LEG RIM", "galv", [(0, -.022), (.022, -.022), (.030, -.006), (.052, -.010), (.056, -.024), (.056, .024), (.052, .010), (.030, .006), (.022, .022), (0, .022)], 20 if c else 10, node="legs").moved(t=(0, .11, .10))]
        wheel += [rbox("LEG FORK", "steel", (.030, .005, .14), (0, .11 + q, .160), .001, 1 if c else 0, "legs") for q in (-.036, .036)]
        s.tube("LEG CLAMP", "steel", [(-.030, .11, z), (-.10, .11, z), (-.10, .11, z + .07)], .007, 6 if c else 4)
        s.add(S.turned("LEG COLLAR", "galv", [(.0305, 0), (.038, 0), (.038, .05), (.0305, .05)], (0, .11, z - .025), (0, .11, 9), 16 if c else 8))
    wheel = wheel if isinstance(wheel, list) else [wheel]
    fork = rbox("LEG INNER", "steel", (.045, .09, .06), (0, .11, .22), .006, 1, "legs")
    stem = rbox("LEG INNER", "steel", (.04, .04, max(.05, z - .27)), (0, .11, (z + .13) / 2 - .02), .006, 1, "legs")
    _slides(s, v, [*wheel, fork, stem], min(.20, z - .26))
    s.tube("LEG CRANK", "steel", [(0, .11, z + .30), (0, .11, z + .34), (.12, .11, z + .34), (.12, .11, z + .39)], .009, 6)
    return s.ready()


_MOVES = {"legs": "Landing legs"}
MODULES = (
    Stand("square", "Landing legs with foot plates", _legs("square"), weight=9, asks=("top", "leg_y", "legs", "paint", "girder", "under"), at=(1.55, 3.6, 2.50), y=.74, moving=_MOVES),
    Stand("wheel", "Landing legs on small rollers", _legs("wheel"), weight=1, asks=("top", "leg_y", "legs", "paint", "girder", "under"), at=(1.55, 3.6, 2.35), y=.76, half=.15, moving=_MOVES),
    Stand("ram", "Two rams under the neck", ram, weight=.3, asks=("leg_y", "legs"), at=(1.10, 2.7, 1.68), y=.62, half=.13, moving=_MOVES),
    Stand("prop", "Two props under the neck", prop, weight=.2, asks=("top", "leg_y", "legs", "paint"), at=(2.3, 3.9, 3.0), y=.35, half=.17, loose=True),
    Stand("support", "A leg on the drawbar", support, weight=1, asks=("pin", "legs", "paint"), at=(.8, .8, .80), y=0.0, high=lambda q: q.pin + .34, couples=("bar", "yard_bar"), moving={"legs": "The leg on the drawbar"}),
    Stand("jockey", "A jockey wheel", jockey, weight=1, asks=("pin", "legs"), at=(.3, .9, .45), y=.11, high=lambda q: q.pin + .40, couples=("ball",), moving={"legs": "Jockey wheel"}),
    Stand("none", "Nothing: its front axle carries it", None, weight=2, couples=("drawbar",)),
)
