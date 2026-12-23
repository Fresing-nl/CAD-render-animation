"""The camera under water (task 0841, study 0597 piece U) – the numbers, without Blender.

What is physics: the bend of light at the surface (IOR 1.333: the bright window overhead, the mirror round it), a thing's
fading over distance (``core.sea.absorption``), the sun's height under water, and how much daylight is left at a depth
(diffuse light loses less than a straight look: ``LIGHT_SHARE`` x the absorption, tuned within what is measured at sea).
Tuned by eye: the water's colour from the ocean type, brighter up / darker down (``LOOK``), the net of dancing light,
the shafts, the specks.
"""

from __future__ import annotations

import math

import numpy as np

from . import sea

IOR = 1.333
LENS = 0.35                    # m: the ball of air round the lens (a dome port): no water nearer than this is drawn
MARGIN = 0.25                  # m: the water's look is switched on this far before the lens' ball touches it
LIGHT_SHARE = 0.22             # daylight on its way down loses this share of what a straight look loses
RED = (0.0, 0.25, 0.3)         # absorption colour of the daylight: red goes first
LOOK = (0.25, 0.8, 2.2)        # the water's brightness looking straight down / level / straight up
SEEN = 0.15                    # share of a thing's own light left when it can just be made out as a shape
WALL = 150.0                   # m round the camera: the water ends here in its own colour. Cycles (5.2.3) takes nothing off a look
                               # that ends far away or nowhere: the floor and the surface some 300 m off shone through at full light
LID = 8000.0                   # m: a flat rim goes on outwards from the wall's top, just under the troughs: a level look ended nowhere
NORTH_SEA_SCATTER = (0.016, 0.085, 0.075)

# the net of dancing light: cells (m), line width (m) and how soft its edge is, floor + gain, drift (m/s), change (1/s), warp (m)
NET = {"cell": 1.1, "cell2": 0.7, "line": 0.13, "soft": 1.7, "base": 0.5, "gain": 4.2, "drift": 0.8, "evolve": 0.35, "warp": 1.2}
SHAFT_BOX = (60.0, 60.0, 16.0)         # m, round the camera, from just under the surface down
SHAFT_CELL = 1.6
SHAFTS = 2.0                           # glow x the absorption
SPECKS = 900
SPECK_REACH = 5.0                      # m round the camera
SPECK_SIZE = (0.0012, 0.0045)          # m: their radius
SPECK_NEAR = 0.6                       # m: none nearer (a blot on the lens)
SPECK_DRIFT = (0.25, 0.08, -0.02)      # m/s


class Look:
    """One look under water: a style on top of the ocean type and Water clarity, which stay what they are."""

    def __init__(self, key, name, about, colour=None, clear=1.0, most=1e9, keep=RED, down=LOOK[0], up=LOOK[2], bright=1.0,
                 deep=1.0, dance=1.0, specks=1.0):
        self.key, self.name, self.about = key, name, about
        self.colour = colour               # the water's own colour (linear), None = the ocean type's
        self.clear, self.most = clear, most        # x Water clarity, and never clearer than ``most`` m
        self.keep = keep                   # the share of red, green, blue the daylight keeps on its way
        self.down, self.up = down, up      # the water's brightness looking straight down / up (level: LOOK[1])
        self.bright = bright               # x the water's own light
        self.deep = deep                   # x how fast it gets dark with depth
        self.dance = dance                 # x the net of dancing light
        self.specks = specks               # x how many bits float


# stored in projects by number (props.py): new ones only at the end, never a renumber
LOOKS = (
    Look("REAL", "As the ocean type", "What a diver sees in this sea: its own colour and clarity. For films that must be true to the place"),
    Look("CLEAR", "Clear", "The sea's colour, but you see three times as far and hardly anything floats. For product films "
         "and stills where the machine comes first", clear=3.0, keep=(0.45, 0.6, 0.65), bright=1.15, deep=0.8, dance=0.8,
         specks=0.25),
    Look("CINEMA", "Deep blue", "Dark blue below, bright above, strong dancing light and many floating bits. For a trailer, an "
         "opening shot or a slow ride past the hull", colour=(0.006, 0.055, 0.15), clear=2.0, keep=(0.05, 0.35, 0.65),
         down=0.12, up=3.4, dance=1.4, specks=1.6),
    Look("BRIGHT", "Bright turquoise", "Sunny shallow water over sand, whatever the ocean type. For cheerful company and "
         "website films", colour=(0.05, 0.30, 0.33), clear=2.4, keep=(0.35, 0.75, 0.8), down=0.6, up=1.9, bright=1.2,
         deep=0.6, dance=1.2, specks=0.4),
    Look("MURKY", "Murky green", "Green-brown harbour water full of floating bits; only what is near shows. For inspection and "
         "diving scenes: go close", colour=(0.075, 0.125, 0.055), most=11.0,
         keep=(0.3, 0.4, 0.1), down=0.35, up=1.8, dance=0.4, specks=4.0),
    Look("PLAIN", "Plain", "A calm, light grey-blue: far to see, true part colours, no floating bits and no dancing light, not darker "
         "with depth. For explaining how something works", colour=(0.22, 0.33, 0.40), clear=5.0, keep=(0.9, 0.95, 0.97),
         down=0.6, up=1.1, deep=0.0, dance=0.0, specks=0.0),
)


def clarity_of(key: str, clarity: float) -> float:
    """How clear (m) the water is for a camera in it: Water clarity as the look ``key`` takes it."""
    k = look(key)
    return min(float(clarity) * k.clear, k.most)


def look(key: str) -> Look:
    return next((k for k in LOOKS if k.key == key), LOOKS[0])


def colour(scatter=None) -> tuple:
    """The water's own colour from inside (linear) for an ocean type's ``scatter`` colour: a North Sea gives
    ``core.sea.UNDERWATER``."""
    sc = np.asarray(scatter if scatter is not None else NORTH_SEA_SCATTER, float)
    return tuple(float(c) for c in sc * np.asarray(sea.UNDERWATER) / np.asarray(NORTH_SEA_SCATTER))


def daylight(depth: float, clarity: float) -> float:
    """The share of the daylight left ``depth`` m down (1 at the surface)."""
    return math.exp(-LIGHT_SHARE * sea.absorption(clarity) * max(float(depth), 0.0))


def seen_to(clarity: float) -> float:
    """How far off (m) a hull can just be made out as a shape: ``SEEN`` of its light is left."""
    return -math.log(SEEN) / sea.absorption(clarity)


def sun_height(elevation: float) -> float:
    """The sun's height (rad) as light runs under water, from its height above it (rad)."""
    return math.acos(min(math.cos(max(float(elevation), 0.0)) / IOR, 1.0))


def water_height(x: float, y: float, t: float, rows, chop: float = 0.0) -> float:
    """The drawn water's height (m) over its still level at the lens."""
    if not rows:
        return 0.0
    return float(sea.as_drawn(rows, chop).height(float(x), float(y), float(t)))


def trough(rows) -> float:
    """How far (m) the drawn water's deepest troughs lie under its still level – never less than they do in a film
    (4.8 x the waves' standard deviation; the wall of ``WALL`` stays under them, or it showed from above)."""
    return 1.0 + 4.8 * math.sqrt(sum(float(r[0]) ** 2 for r in rows) / 2.0)


def is_under(x: float, y: float, z: float, t: float, rows, chop: float = 0.0) -> bool:
    """True when a lens at (x, y), ``z`` m over the still water, is under the drawn water or so near that its ball of
    air touches it. The waves are only worked out for a lens between the deepest trough and the highest crest."""
    near = LENS + MARGIN
    most = sum(abs(float(r[0])) for r in rows)
    if z >= most + near:
        return False
    if z <= near - most:
        return True
    return z < water_height(x, y, t, rows, chop) + near
