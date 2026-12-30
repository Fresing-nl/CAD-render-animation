"""What is repeated on a ship (task 0890a): one shape each, however many there are. A unit looks along +x (a window, a door: outwards)."""
import numpy as np

from ...vehicles.kit import rbox, tube
from .. import fit as F
from ..model import Model
from ..ship_frame import Field, Number, Option, Unit
from ..ship_kit import light, slab

TONES = ("box", "red", "orange", "white", "band", "gear", "house")


def _rail(v):
    l, h = v.long, v.high
    if light():
        return Model([slab("RAIL", "rail", -l / 2, l / 2, -.02, .02, h - .05, h)])
    rows = [tube("RAIL", "rail", [(-l / 2, 0, h * k), (l / 2, 0, h * k)], .024 if k == 1 else .015, 6 if v.close else 4) for k in (1, .68, .36)]
    return Model(rows + [tube("RAIL POST", "rail", [(x, 0, 0), (x, 0, h)], .022, 6 if v.close else 4) for x in (-l / 4, l / 4)])


def _window(v):
    w, h = v.wide, v.high
    if v.kind == "round":
        n = v.pick(28, 16, 8)
        return Model([F.cyl("PANE", "glass", (-.05, 0, 0), (.015, 0, 0), h / 2, n), F.outward(F.revolve("WINDOW RIM", "house", [(h / 2, -.03), (h / 2 + .07, -.03), (h / 2 + .05, .06), (h / 2, .04)], n, "x", 35, closed=True))])
    out = [rbox("PANE", "glass", (.04, w, h), (0, 0, 0), 0, 0)]
    if not light():
        t = .06
        out += [rbox("WINDOW RIM", "house", (.10, w + 2 * t, t), (.02, 0, s * (h + t) / 2), 0, 0) for s in (-1, 1)] + [rbox("WINDOW RIM", "house", (.10, t, h), (.02, s * (w + t) / 2, 0), 0, 0) for s in (-1, 1)]
    return Model(out)


def _door(v):
    if light():
        return Model([rbox("DOOR LEAF", "house", (.08, .8, 1.9), (0, 0, 1.15), 0, 0)])
    return Model([rbox("DOOR LEAF", "house", (.07, .76, 1.86), (.02, 0, 1.16), .02, 1), *[rbox("DOOR FRAME", "house", (.10, .07, 2.04), (.02, s * .43, 1.17), 0, 0) for s in (-1, 1)],
                  *[rbox("DOOR FRAME", "house", (.10, .92, .07), (.02, 0, z), 0, 0) for z in (.18, 2.16)], F.cyl("PANE", "glass", (.05, 0, 1.65), (.065, 0, 1.65), .14, 12),
                  tube("DOOR HANDLE", "steel", [(.07, .25, 1.05), (.12, .25, 1.05), (.12, .25, 1.25), (.07, .25, 1.25)], .012, 5)])


def _landing(v):
    """The same recessed landing at every exposed door. Wall face at x = 0."""
    out = [slab("NOOK", "upper", -1.09, -1.05, -.79, .79, .01, 2.39, 0)]
    out += [slab("NOOK", "upper", -1.05, -.14, -.79, .79, z, z + .04, 0) for z in (.01, 2.35)]
    out += [slab("NOOK", "upper", -1.05, -.14, y, y + .04, .05, 2.35, 0) for y in (-.79, .75)]
    out += [tube("LANDING GUARD", "upper", [(-.06, -.77, z), (-.06, .77, z)], .025, 6)
            for z in (.60, 1.10)]
    return Model(out)


def _container(v):
    return Model(F.container((0, 0, 0), v.long, 2.44, 2.59, v.tone))


def _car(v):
    """A plain car: how it stands on a deck, seen from afar."""
    body = [(-2.15, .35), (-2.2, .75), (-1.6, .95), (-1.0, 1.42), (.5, 1.44), (1.1, .98), (2.1, .82), (2.2, .40), (2.1, .25), (-2.05, .25)]
    from ..ship_kit import side
    out = [side("CAR", v.tone, body, -.86, .86), side("CAR GLASS", "glass", [(-1.35, .98), (-.92, 1.37), (.46, 1.39), (.98, 1.0)], -.875, .875)]
    if not light():
        out += [F.cyl("CAR WHEEL", "rubber", (x, s * .70, .32), (x, s * .89, .32), .32, 14) for x in (-1.35, 1.35) for s in (-1, 1)]
    return Model(out)


def _bitts(v):
    """Two posts on their foot, for mooring lines."""
    k = v.high / .38
    return Model(F.bitts((0, 0, 0), 0, v.high, .075 * k))


def _fan(v):
    """A ventilator house with its louvres."""
    a, h = v.wide, v.high
    out = [rbox("FAN HOUSE", "house", (a, a, h), (0, 0, h / 2), .04, 1), rbox("FAN HOOD", "house", (a * 1.18, a * 1.18, .12), (0, 0, h + .05), .03, 1)]
    if not light():
        for k in range(5):
            out += [rbox("FAN LOUVRE", "dark", (a + .03, a * .78, .06), (0, 0, h * (.35 + .11 * k)), 0, 0), rbox("FAN LOUVRE", "dark", (a * .78, a + .03, .06), (0, 0, h * (.35 + .11 * k)), 0, 0)]
    return Model(out)


def _lash(v):
    """An eye in the deck to lash cargo to."""
    return Model([F.cyl("LASHING EYE", "gear", (0, 0, 0), (0, 0, .03), .16, 10)] + ([] if light() else [tube("LASHING EYE", "gear", [(.10 * np.cos(t), 0, .02 + .12 * np.sin(t)) for t in np.linspace(0, np.pi, 7)], .02, 5)]))


def _rib(v):
    """A stiffener on a wall: a flat bar, standing."""
    return Model([rbox("RIB", v.tone, (.18, .03, v.high), (.09, 0, v.high / 2), 0, 0)])


def _hoop(v):
    """A cat ladder's piece of three metres."""
    if light():
        return Model([slab("LADDER", "rail", 0, .04, -.21, .21, 0, 3)])
    return Model([tube("LADDER SIDE", "rail", [(.12, s * .21, 0), (.12, s * .21, 3)], .02, 4) for s in (-1, 1)] + [tube("LADDER RUNG", "rail", [(.12, -.21, z), (.12, .21, z)], .014, 4) for z in np.arange(.15, 3, .3)])


def _person(v):
    """Somebody of the crew, standing, looking along +x."""
    from ..ship_bridge import person
    return Model([] if light() else person(v.pose, int(v.look)))


def _tone(first):
    return Field("tone", "Colour", tuple(Option(t, t) for t in (first, *(t for t in TONES if t != first))))


MODULES = (
    Unit("person", "Somebody of the crew", _person, fields=(Field("pose", "Pose", tuple(Option(p, p) for p in ("STANDING", "PANEL", "POINTING", "WALKING"))), Number("look", "Look", 0, 3, 1)), size=lambda v: (.6, .7, 1.8)),
    Unit("rail", "Rail", _rail, fields=(Number("long", "Length", .5, 4, .1), Number("high", "Height", .5, 1.5, .05)), size=lambda v: (v.long, .1, v.high)),
    Unit("window", "Window", _window, fields=(Number("wide", "Width", .2, 4, .05), Number("high", "Height", .2, 3, .05), Field("kind", "Shape", (Option("square", "Square"), Option("round", "Round")))), size=lambda v: (.2, v.wide, v.high)),
    Unit("door_landing", "Guarded landing", _landing, size=lambda v: (1.09, 1.58, 2.39)),
    Unit("door", "Door", _door, size=lambda v: (.2, 1, 2.2)),
    Unit("container", "Container", _container, fields=(Number("long", "Length", 5, 14, .01), _tone("box")), size=lambda v: (v.long, 2.44, 2.59)),
    Unit("car", "Car", _car, fields=(_tone("box"),), size=lambda v: (4.4, 1.8, 1.45)),
    Unit("bitts", "Bollards", _bitts, fields=(Number("high", "Height", .3, 1.5, .05),), size=lambda v: (1.6, .7, v.high)),
    Unit("fan", "Fan house", _fan, fields=(Number("wide", "Width", .5, 4, .1), Number("high", "Height", .5, 4, .1)), size=lambda v: (v.wide, v.wide, v.high)),
    Unit("lash", "Lashing eye", _lash, size=lambda v: (.3, .3, .15)),
    Unit("rib", "Stiffener", _rib, fields=(Number("high", "Height", .5, 40, .1), _tone("house")), size=lambda v: (.2, .05, v.high)),
    Unit("hoop", "Ladder", _hoop, size=lambda v: (.2, .5, 3)),
)
