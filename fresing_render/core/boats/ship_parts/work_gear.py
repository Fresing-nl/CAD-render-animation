"""Gear on a work ship's decks (task 0890e1): the anchor winches under a helicopter deck, what the crew has standing at the deck's edge, a folding deck crane."""
import math

import numpy as np

from .. import fit as F, outfit as O, plain as PL, ship_kit as K
from ..model import Model
from ..ship_frame import Field, Number, Option, Thing
from .cranes import X as CX, _stand
from .deck_things import SIDE, X
from .heavy_gear import _foredeck
from .heavy_house import _crane, _Like

E = np.array
GONE = ("FOREMAST", "MAST", "BELL", "LAMP")


# ------------------------------------------------------------------------------------------------- the foredeck
def _winches(v):
    """The winches, chains, stoppers and bollards of the heavy transport ship's foredeck without its mast: a helicopter deck is over them."""
    k = v.scale
    m = _foredeck(_Like(scale=k, high=8.0, close=v.close, near=v.near, pick=v.pick))
    parts = [p for p in m.parts if not p.name.startswith(GONE) and not p.lamp]
    many = [q for q in m.many if q[0] != "hoop"]
    lamps = []
    if not K.light():
        for s in (-1, 1):
            y = s * 6.2 * k
            parts.append(PL.tube("LAMP POST", "upper", [(-3.4 * k, y, 0), (-3.4 * k, y, 3.0)], .06, 7))
            lamps.append(F.flood(parts, f"flood.fore.{s}", (-3.4 * k + .1, y, 3.0), (.7, -s * .4, -.7), .4, .3))
    return PL.trimmed(Model(parts, lamps=lamps, many=many))


def _winch_rooms(v):
    k = v.scale
    return ((-4.9 * k, 5.0 * k, -8.1 * k, 8.1 * k, 0, max(1.95 * k, 1.75)), (-4.7 * k, -1.6 * k, 4.0 * k, 9.8 * k, 0, 4.9 * k), (-.1, 2.0, -6.1 * k, -5.2 * k, 0, 3.8), *((-3.5 * k - .2, -3.4 * k + .5, *sorted((s * 6.0 * k, s * 6.5 * k)), 0, 3.4) for s in (1, -1)))


WINCHES = Thing("work_winches", "Anchor winches", _winches, normal=2.8, where="fore", ships=(50, 260), weight=0, size=lambda v: (9.4 * v.scale, 17.0 * v.scale, 3.6), mass=lambda v: 34 * v.scale ** 3, far="winch", rooms=_winch_rooms,
                fields=(Number("scale", "Size", .4, 1.6, .05, "", True, "Bow and stern"),), auto={"scale": lambda f: float(np.clip((f["length"] / 217) ** .8, .42, 1.1))})


# ------------------------------------------------------------------------------------------------- the crew's things
def tugger(at, turn=0.0, tone="yellow") -> list:
    """A small winch in its frame: pulls loads along the deck."""
    o = [PL.slab("TUGGER BED", "gear", -.9, .9, -.7, .7, 0, .12, .01), PL.cyl("TUGGER ROPE", "steel", (0, -.42, .62), (0, .42, .62), .30, 20), *[PL.cyl("TUGGER FLANGE", tone, (0, s * .42, .62), (0, s * .47, .62), .46, 20) for s in (-1, 1)],
         *[K.side("TUGGER CHEEK", tone, [(-.6, .1), (.6, .1), (.18, .85), (-.18, .85)], s * .56 - .03, s * .56 + .03) for s in (-1, 1)], PL.cyl("TUGGER MOTOR", "gear", (0, .60, .62), (0, 1.0, .62), .20, 14), PL.tube("TUGGER ROOF", tone, [(-.8, -.6, .1), (-.8, -.6, 1.3), (.8, -.6, 1.3), (.8, -.6, .1)], .04, 6),
         PL.tube("TUGGER ROOF", tone, [(-.8, .6, .1), (-.8, .6, 1.3), (.8, .6, 1.3), (.8, .6, .1)], .04, 6)]
    return F.turned(o, z=turn, t=at)


def bottles(at, turn=0.0) -> list:
    """A rack with twelve gas bottles."""
    o = [PL.slab("RACK", "yellow", -1.0, 1.0, -.55, .55, 0, .14, .01)] + [PL.cyl("BOTTLE", ("red", "white", "winch")[i % 3], (-.75 + .5 * i, y, .14), (-.75 + .5 * i, y, 1.62), .115, 12, bevel=.05) for i in range(4) for y in (-.32, 0, .32)]
    o += [PL.tube("RACK", "yellow", [(-1.0, -.5, z), (1.0, -.5, z), (1.0, .5, z), (-1.0, .5, z)], .03, 5, closed=True) for z in (.6, 1.2, 1.85)] + [PL.tube("RACK", "yellow", [(x, y, .1), (x, y, 1.85)], .04, 5) for x in (-1.0, 1.0) for y in (-.5, .5)]
    return F.turned(o, z=turn, t=at)


def basket(at, turn=0.0, tone="yellow") -> list:
    """An open lifting basket with slings laid in it."""
    o = [PL.slab("BASKET", tone, -1.6, 1.6, -.75, .75, .10, .20, .01)] + [PL.tube("BASKET", tone, [(-1.6, -.75, z), (1.6, -.75, z), (1.6, .75, z), (-1.6, .75, z)], .035, 6, closed=True) for z in (.55, .85, 1.15)] + [PL.tube("BASKET", tone, [(x, y, 0), (x, y, 1.15)], .045, 6) for x in (-1.6, 0, 1.6) for y in (-.75, .75)]
    o += [PL.tube("SLINGS", "yellow" if tone != "yellow" else "orange", [(1.2 * math.cos(a) * (1 - .012 * i), .5 * math.sin(a), .24 + .012 * i) for i, a in enumerate(np.linspace(0, 15, 34))], .05, 5)]
    return F.turned(o, z=turn, t=at)


def _kit(v):
    parts, many, lamps = [], [], []
    if K.light():
        return Model([PL.slab("CONTAINERS", "white", -6.3, .1, -1.3, 1.3, 0, 2.7, 0), PL.slab("STORES", "yellow", 1.0, 6.3, -1.1, 1.1, 0, 1.4, 0)])
    a, b, c = (("white", "box", "orange"), ("box", "white", "yellow"), ("orange", "white", "white"))[int(v.mix) - 1]
    many.append(("container", {"long": 6.06, "tone": a}, [(-3.3, 0, .16, 0.0)]))
    parts += [PL.slab("SKID", "gear", -6.2, -.4, g - .1, g + .1, 0, .16, .01) for g in (-1.0, 1.0)]
    if v.mix != 3:                                                      # a second one on top, stairs up to it
        many.append(("container", {"long": 6.06, "tone": b}, [(-3.3, 0, 2.76, 0.0)]))
    else:
        parts += O.railing([(-6.2, -1.1, 2.76), (-.4, -1.1, 2.76), (-.4, 1.1, 2.76), (-6.2, 1.1, 2.76), (-6.2, -1.1, 2.76)], 1.1, 1.5)
    many.append(("container", {"long": 2.99, "tone": c}, [(1.55, 0, .12, 0.0)]))
    parts += [PL.slab("SKID", "gear", .2, 2.9, g - .1, g + .1, 0, .12, .01) for g in (-1.0, 1.0)]
    parts += (bottles((4.35, .55, 0)) + tugger((4.5, -.95, 0), 0, "orange") + basket((6.7, .4, 0), 0)) if v.mix != 2 else (tugger((4.4, .4, 0)) + basket((6.7, .55, 0), 0, "red") + bottles((6.6, -.95, 0)))
    parts += [PL.rbox("TOOL BOX", "red", (1.1, .6, .8), (3.6 if v.mix != 2 else 4.2, -1.05 if v.mix == 2 else -1.0, .4), .03, 1)] if v.mix == 2 else []
    parts += [PL.tube("HOSE", "rubber", [(8.0 + .1 * math.sin(3 * t), -.9 + .5 * math.sin(t), .05 + .008 * t) for t in np.linspace(0, 12, 26)], .045, 5)]
    parts += [PL.tube("LAMP POST", "yellow", [(-.12, -1.05, 0), (-.12, -1.05, 6.0)], .07, 8), PL.slab("LAMP POST FOOT", "yellow", -.32, .08, -1.25, -.85, 0, .05, 0)]
    lamps += [F.flood(parts, "flood.kit", (-.12, -1.0, 6.0), (0, -.7, -.7), .5, .38)]
    return PL.trimmed(Model(O.merged(parts), lamps=lamps, many=K.gather(many)))


KIT = Thing("work_kit", "Containers and gear of the crew", _kit, normal=2.6, where="edge", likes=.55, most=4, ships=(50, 260), weight=0, size=lambda v: (17.2, 2.9, 6.4), rooms=lambda v: ((-6.5, 8.6, -1.5, 1.5, 0, 6.6),), mass=lambda v: 22, far="white",
            fields=(SIDE, X, Field("mix", "What stands there", (Option("1", "Two containers and a hut"), Option("2", "Stacked boxes, a winch"), Option("3", "A hut with a roof to stand on")), True, "On deck")))


# ------------------------------------------------------------------------------------------------- a folding crane
def _folding(v):
    q = _Like(long=(v.reach - 1.0) / .62, wide=10.0, beam=40.0, floors=5)
    parts, moves = [], {}
    _crane(q, parts, moves)
    at = E([-q.long / 2 + 1.9, min(q.wide / 2 - 1.8 + 3.0, q.beam / 2 - .15 - 5.4), 0])
    from dataclasses import replace
    return PL.trimmed(Model([p.moved(t=-at, node=p.node) for p in O.merged(parts)], moves={n: replace(m, at=tuple(E(m.at) - at)) for n, m in moves.items()}))


FOLDING = Thing("knuckle_crane", "Folding deck crane", _folding, normal=2.2, where="crane", most=3, ships=(50, 260), weight=0, size=lambda v: (3.4, 3.4, 11.0), rooms=lambda v: ((-1.25, 1.25, -1.25, 1.25, 0, 6.3), (-2.4, 2.6, -2.1, 2.1, 6.2, 11.6), (1.5, v.reach + 1.9, -1.0, 1.0, 5.2, 11.4)), mass=lambda v: 22, high=lambda v: 7.5, far="crane", over=True,
                fields=(_stand("starboard"), CX, Number("reach", "Boom", 8, 22, .5, "m", True, "Cranes")), auto={"reach": lambda f: float(np.clip(.10 * f["length"], 9, 15))})
MODULES = (WINCHES, KIT, FOLDING)
