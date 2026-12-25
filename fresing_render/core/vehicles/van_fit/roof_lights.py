"""Lamps on a van's roof (task 0887f): beacons, long amber bars, light bars, marker lamps. x from the roof's front or rear end."""
from __future__ import annotations

from ..kit import rbox
from ..parts import tagged
from ..van_frame import Field, Option, Thing
from ._fit import Fit, crown, dome, lamp
from ...lamps import Lamp

BEHIND = (-.22, -.05)                   # behind the marker lamps
ON_ROAD = "A light bar gives more main beam than a van may have switched on: at most four lamps in all (UN R48 6.1). It stays off on the road"


def beacon(v):
    b = Fit(v)
    ys = (0.0,) if v.count == "one" else (.50, -.50)
    for y in ys:
        name = "beacon" if y == 0 else "beacon.L" if y > 0 else "beacon.R"
        if v.style == "low":
            flat(b, name, (-.13, y, -crown(y)))
        else:
            dome(b, name, (-.13, y, -crown(y)))
    return b.done()


def flat(b, name, at):
    """A flat LED beacon."""
    n = b.v.pick(28, 14, 8)
    from ..kit import revolve
    from ._fit import put
    L = [revolve("BEACON", "black", [(.060, .018), (.076, .014), (.078, -.02)], n, "z"),
         tagged(revolve("BEACON", "lens_amber", [(0, .062), (.045, .060), (.062, .052), (.067, .038), (.066, .016)], n, "z", 40), name, "lens" if b.near else "face")]
    if b.near:
        L.append(tagged(revolve("BEACON", "white_lamp", [(0, .040), (.040, .040), (.044, .020)], 12, "z"), name, "source"))
    b.add(*put(L, at))
    b.lamps.append(Lamp(name, "beacon", (at[0], at[1], at[2] + .04), (1.0, 0.0, 0.0), .13, .045))


def amber(front):
    """A flat bar as wide as the roof: black in the middle, amber modules, a clear lens at the ends."""
    def draw(v):
        b, w = Fit(v), .62
        x, s = (-.135, 1) if front else (.135, -1)
        for y in (.44, -.44):
            b.box("BAR FOOT", "black", (.07, .06, .055 + crown(y)), (x, y, .012 - crown(y) / 2), .005)
        b.box("LIGHT BAR", "black", (.20, 2 * w - .16, .016), (x, 0, .044), .006, 2, lod=0)
        b.box("LIGHT BAR", "gloss", (.18, .30, .040), (x, 0, .070), .012, 2, lod=1)
        for q in (1, -1):
            n = 3 if v.near else 1
            for k in range(n):                                     # modules that look ahead and back
                name = f"bar_{k + 1}.{'L' if q > 0 else 'R'}"
                y = q * (.20 + .13 * k) if n > 1 else q * .36
                ww = .125 if n > 1 else .40
                b.add(tagged(rbox("LIGHT BAR LENS", "lens_amber", (.185, ww - .006, .042), (x, y, .072), .008 if b.close else 0, 2 if b.close else 0), name, "lens" if v.near else "face"))
                if v.near:
                    b.add(tagged(rbox("LIGHT BAR SOURCE", "white_lamp", (.120, ww - .030, .018), (x, y, .066), 0, 0), name, "source"))
                b.lamps.append(Lamp(name, "beacon", (x, y, .072), (float(s), 0.0, 0.0), ww, .042))
            b.box("LIGHT BAR END", "black", (.18, .035, .044), (x, q * (w - .015), .070), .012, 2)
        return b.done()
    return draw


def light_bar(v):
    """Lamps for the way ahead over the screen: one long LED bar, or round ones on a tube."""
    b = Fit(v)
    if v.style == "led":
        w, z, x = 1.08, .070, -.07
        lamp(b, "roof_bar", "main", (x, 0, z), w, .058, cells=(24 if b.close else 8, 2 if b.close else 1), foot=0, stem="LIGHT BAR", mat="reflector" if not v.near else "white_lamp", power=1.2)
        for s in (1, -1):
            b.box("LIGHT BAR END", "black", (.075, .022, .082), (x - .030, s * (w / 2 + .018), z), .006, 2)
            b.box("LIGHT BAR FOOT", "black", (.055, .008, .075 + crown(.55)), (x - .030, s * (w / 2 + .032), (z - crown(.55)) / 2 - .002), .002)
            b.box("LIGHT BAR FOOT", "black", (.085, .050, .010), (x - .030, s * (w / 2 + .045), -crown(.6) + .003), .003)
    else:
        z, x = .118, -.085
        b.pipe("LAMP TUBE", "stainless", [(x - .04, .60, -crown(.6)), (x - .04, .585, .012), (x - .04, .55, .026), (x - .04, -.55, .026), (x - .04, -.585, .012), (x - .04, -.60, -crown(.6))], .015, 12, 3)
        for k, y in enumerate((.45, .155, -.155, -.45)):
            lamp(b, f"roof_{k + 1}", "main", (x, y, z), .165, .165, mat="reflector" if not v.near else "white_lamp", round_=True, foot=.028, stem="ROOF LAMP")
    return b.done()


def markers(v):
    """Small lamps on the roof's front edge: two white end-outline lamps, or five amber ones."""
    b = Fit(v)
    white = v.style == "white"
    ys = (.60, -.60) if white else (.58, .16, 0, -.16, -.58)
    for k, y in enumerate(ys):
        name = f"outline.{'L' if y > 0 else 'R'}" if white else f"roof_marker_{k + 1}"
        at = (-.022, y, -crown(y) + .012)
        b.box("MARKER LAMP", "black", (.050, .100, .010), (at[0], y, at[2] - .010), .003, 2)
        b.add(tagged(rbox("MARKER LAMP", "lens_white" if white else "reflex_amber", (.038, .086, .024), (at[0], y, at[2] + .006), .010 if b.close else 0, 3 if b.close else 0), name, "face"))
        b.lamps.append(Lamp(name, "outline_front" if white else "side_marker", at, (1.0, 0.0, 0.0), .086, .024))
    return b.done()


def _markers_road(v):
    return "" if v.style == "white" else "Amber lamps along the roof's front are the way of another continent: to the front a van here has white marker lamps, two of them (UN R48 6.13)"


ROW = lambda *y: tuple((a, e, *BEHIND) for a, e in y)                                       # noqa: E731
MODULES = (
    Thing("beacon", "Beacon", beacon, weight=2, where="roof", mount="front", area=lambda v: ROW((-.10, .10)) if v.count == "one" else ROW((.40, .60), (-.60, -.40)), gives=("beacon",), high=lambda v: .15 if v.style != "low" else .07,
          fields=(Field("style", "Style", (Option("dome", "Dome", 4), Option("low", "Flat, LED", 3))), Field("count", "How many", (Option("one", "One", 4), Option("two", "Two", 2)))), mass=.002,
          road=lambda v: "A beacon may be on only at work, and only on vehicles that are allowed one"),
    Thing("amber_bar", "Long amber bar", amber(True), weight=1, where="roof", mount="front", area=lambda v: ROW((-.62, .62)), gives=("beacon",), high=lambda v: .10, mass=.006,
          road=lambda v: "A beacon may be on only at work, and only on vehicles that are allowed one"),
    Thing("amber_bar_rear", "Long amber bar at the rear", amber(False), weight=.7, where="roof", mount="rear", area=lambda v: ((-.62, .62, .02, .24),), gives=("beacon",), high=lambda v: .10, mass=.006,
          road=lambda v: "A beacon may be on only at work, and only on vehicles that are allowed one"),
    Thing("light_bar", "Light bar", light_bar, weight=1, where="roof", mount="front", area=lambda v: ROW((-.62, .62)), high=lambda v: .21 if v.style == "round" else .11,
          fields=(Field("style", "Style", (Option("led", "One long LED bar", 3), Option("round", "Four round lamps", 2))),), mass=.006, road=lambda v: ON_ROAD),
    Thing("markers", "Marker lamps at the front of the roof", markers, weight=1, where="roof", mount="front", area=lambda v: ((-.65, .65, -.045, 0.0),), high=lambda v: .03,
          fields=(Field("style", "Style", (Option("white", "Two white", 3), Option("amber", "Five amber", 1))),), mass=.001, road=_markers_road),
)
