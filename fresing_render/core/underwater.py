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
