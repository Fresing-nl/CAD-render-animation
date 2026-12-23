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
NET = {"cell": 0.95, "cell2": 0.58, "line": 0.095, "soft": 2.6, "base": 0.62, "gain": 3.3, "drift": 0.8, "evolve": 0.35, "warp": 1.5}
# sunbeams: thin strips of glow that hang from the surface along the sunlight and turn their flat side to the camera
BEAMS = 170
BEAM_REACH = 26.0                      # m round the camera
BEAM_WIDTH = (0.4, 3.2)
BEAM_LENGTH = (9.0, 22.0)
BEAM_GLOW = 1.6
GLOW = 1.15                            # the glow round the sun's place: x the water's own light, on top of it
TINT = 0.5                             # how much further than red the water's own colour travels (0 = every colour alike)
SPECKS = 1800
SPECK_REACH = 5.0                      # m round the camera
SPECK_SIZE = (0.0012, 0.006)          # m: their radius
SPECK_NEAR = 0.6                       # m: none nearer (a blot on the lens)
SPECK_DRIFT = (0.25, 0.08, -0.02)      # m/s


class Slider:
    """One slider of a look, in % (100 = the sea as it is; Green - blue: -100 … 100)."""

    def __init__(self, key, name, about, usual=100.0, lo=0.0, hi=200.0):
        self.key, self.name, self.about = key, name, about
        self.usual, self.lo, self.hi = usual, lo, hi
        self.prop = "sea_uw_" + key


SLIDERS = (
    Slider("sight", "See further", "How far you see through the water: 100 is Water clarity as it stands, 200 twice as far",
           lo=25.0, hi=600.0),
    Slider("bright", "Brightness", "How light the water itself is", lo=10.0, hi=300.0),
    Slider("contrast", "Contrast", "How much brighter the water is above than below. 0 is the same light everywhere"),
    Slider("hue", "Green – blue", "Shifts the water's colour: to the left greener, to the right bluer, 0 is the look's own",
           usual=0.0, lo=-100.0, hi=100.0),
    Slider("strong", "Colour strength", "How strong the water's colour is. 0 is grey water"),
    Slider("deep", "Dark at depth", "How fast it gets dark as you go down. 0 is as light as at the surface"),
    Slider("glow", "Glow of the sun", "The bright place in the water towards the sun. 0 is none; an overcast sky has none", hi=300.0),
    Slider("beams", "Sunbeams", "Beams of sunlight that hang from the surface and stop where a hull keeps the sun off. 0 is none; "
           "an overcast sky has none", usual=0.0),
    Slider("dance", "Dancing light", "The moving net of light the waves throw on the sea floor and the hull. 0 is none"),
    Slider("bits", "Floating bits", "How many small bits float in the water near the camera. 0 is none", hi=400.0),
)
USUAL = {k.key: k.usual for k in SLIDERS}


class Look:
    """One look under water: a style on top of the ocean type and Water clarity, which stay what they are. ``values``: where
    it puts the sliders (%); the rest no slider has."""

    def __init__(self, key, name, about, colour=None, keep=RED, most=1e9, **values):
        self.key, self.name, self.about = key, name, about
        self.colour = colour               # the water's own colour (linear), None = the ocean type's
        self.keep = keep                   # the share of red, green, blue the daylight keeps on its way
        self.most = most                   # m: never clearer than this at 100 % sight
        self.values = {**USUAL, **values}


# stored in projects by number (props.py): new ones only at the end, never a renumber
LOOKS = (
    Look("REAL", "As the ocean type", "What a diver sees in this sea: its own colour and clarity. For films that must be true to the place"),
    Look("CLEAR", "Clear", "The sea's colour, but you see three times as far and hardly anything floats. For product films "
         "and stills where the machine comes first", keep=(0.45, 0.6, 0.65), sight=300.0, bright=115.0, contrast=115.0,
         deep=80.0, glow=130.0, dance=100.0, bits=30.0),
    Look("CINEMA", "Deep blue", "Dark blue below, bright above, sunbeams, strong dancing light and many floating bits. For a trailer, an "
         "opening shot or a slow ride past the hull", colour=(0.004, 0.045, 0.15), keep=(0.05, 0.35, 0.65), sight=220.0,
         contrast=140.0, glow=220.0, beams=100.0, dance=120.0, bits=200.0),
    Look("BRIGHT", "Bright turquoise", "Sunny shallow water over sand, whatever the ocean type. For cheerful company and "
         "website films", colour=(0.035, 0.29, 0.34), keep=(0.35, 0.75, 0.8), sight=300.0, bright=110.0, contrast=70.0,
         deep=60.0, glow=110.0, beams=50.0, dance=120.0, bits=40.0),
    Look("MURKY", "Murky green", "Green-brown harbour water full of floating bits; only what is near shows. For inspection and "
         "diving scenes: go close", colour=(0.065, 0.10, 0.035), keep=(0.3, 0.4, 0.1), most=11.0, bright=125.0, contrast=110.0,
         deep=130.0, glow=70.0, dance=40.0, bits=400.0),
    Look("PLAIN", "Plain", "A calm, light grey-blue: far to see, true part colours, no floating bits and no dancing light, not darker "
         "with depth. For explaining how something works", colour=(0.20, 0.33, 0.42), keep=(0.9, 0.95, 0.97), sight=500.0,
         contrast=40.0, deep=0.0, glow=0.0, dance=0.0, bits=0.0),
)


def look(key: str) -> Look:
    return next((k for k in LOOKS if k.key == key), LOOKS[0])


def clarity_of(key: str, clarity: float, sight: float) -> float:
    """How clear (m) the water is for a camera in it: Water clarity as the look ``key`` with this ``sight`` (%) takes it."""
    return min(float(clarity), look(key).most) * max(float(sight), 1.0) / 100.0


def changed(key: str, values: dict) -> bool:
    """The sliders stand elsewhere than the look puts them."""
    own = look(key).values
    return any(abs(float(values[k]) - own[k]) > 0.05 for k in own)


def tuned(colour, hue: float, strong: float) -> tuple:
    """``colour`` moved to green (hue < 0) or blue (> 0) and made weaker or stronger (%); as light as it was."""
    c = np.asarray(colour, float)
    weight = np.array((0.2126, 0.7152, 0.0722))
    light = float(c @ weight)
    t = max(min(float(hue) / 100.0, 1.0), -1.0)
    c = c * ((1.0 - 0.4 * abs(t), 1.0 - 0.5 * t, 1.0 + 0.9 * t) if t >= 0.0 else (1.0, 1.0 - 0.3 * t, 1.0 + 0.75 * t))
    c = np.maximum(light + (c - float(c @ weight)) * max(float(strong), 0.0) / 100.0, 0.0)
    return tuple(float(v) for v in c * light / max(float(c @ weight), 1e-9))


def tint(colour) -> tuple:
    """What a look through the water keeps of red, green and blue beyond the clarity's fading: the water's own colour
    travels furthest, so a thing turns blue-green before it is gone."""
    c = np.asarray(colour, float)
    return tuple(float(v) for v in TINT * (c - c.min()) / max(float(c.max()), 1e-9))


def beam_colour(colour) -> tuple:
    """Sunlight with a breath of the water's colour – as light in dark water as in pale, or no beam showed in it."""
    c = np.asarray(colour, float)
    return tuple(float(v) for v in 0.16 + 0.24 * c / max(float(c.max()), 1e-9))


def slope(contrast: float) -> tuple:
    """The water's brightness (looking straight down, straight up) at this contrast (%); level it is LOOK[1]."""
    k = max(float(contrast), 0.0) / 100.0
    return max(LOOK[1] + (LOOK[0] - LOOK[1]) * k, 0.02), LOOK[1] + (LOOK[2] - LOOK[1]) * k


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
