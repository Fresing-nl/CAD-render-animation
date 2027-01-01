"""Common fittings of the five Full driver modules. Local dimensions in mm, faces look towards -x."""
from functools import lru_cache, partial
import math

import numpy as np

from ...lamps import Lamp
from .. import kit
from ..bus_letters import lamps_of
from ..cab_room import Inner
from ..spec import Field, Option

# The top return of the hatch comes back to 155 mm from the dash in the
# shortest cab. The hood can overhang the shelf above the return.
SHELF_DEPTH = 145

STYLES = (("work", "Work truck", "grey"), ("comfort", "Comfort", "trim"), ("show", "Show truck", "box_brown"))
COLOURS = (("grey", "Graphite"), ("trim", "Stone"), ("box_brown", "Chestnut"), ("case_blue", "Midnight blue"))


def families(slot, draw, asks=(), original="", display=False):
    for style, label, colour in STYLES:
        family = f"{style}_{slot}"
        old = style == "work" and original
        options = sorted(COLOURS, key=lambda pair: pair[0] != colour)
        fields = (Field("finish", "Surround colour" if display else "Trim colour", tuple(Option(*pair) for pair in options)),)
        if display:
            fields += (Field("power", "Display power", (Option("on", "Ignition on"), Option("off", "Ignition off"))),)
        yield Inner(old or family, label, partial(draw, style=style), version=2 if old else 1,
                    slot="in_" + slot, family=family, asks=asks, fields=fields, weight=3 if style == "work" else 1)


def mm(xyz):
    return np.asarray(xyz, float) * .001


def tilt(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def box(name, mat, at, size, r=0, seg=1, node="body"):
    return kit.rbox(name, mat, mm(size), mm(at), r * .001, seg, node)


def rod(name, mat, path, r, n=12, node="body", closed=False):
    return kit.tube(name, mat, mm(path), mm(r), n, node, closed)


def disc(name, mat, at, r, depth, node="body", n=24):
    x, y, z = at
    return rod(name, mat, [(x-depth/2, y, z), (x+depth/2, y, z)], r, n, node)


@lru_cache(None)
def _pixels(text):
    rows = np.hstack([np.column_stack([lamps_of(c) if c != " " else np.zeros((7, 5)), np.zeros(7)]) for c in text])
    z, y = np.nonzero(rows)
    return np.column_stack([np.zeros(len(y)), (rows.shape[1]-2)/2-y, 3-z])


def legend(name, at, text, high, mat="plate_white", node="body"):
    """Individual solid pixels, batched into one mesh. Letter order stays the same on right drive."""
    pitch = high / 7
    p = box(name, mat, at, (.48, .91*pitch, .91*pitch), node=node)
    pos = mm(_pixels(text) * pitch)
    return kit.Part(name, mat, (p.V + pos[:, None, :]).reshape(-1, 3),
                    (p.T + len(p.V)*np.arange(len(pos))[:, None, None]).reshape(-1, 3),
                    np.tile(p.N, (len(pos), 1)), node)


def knob(parts, name, x, y, z, r, accent, doors, turn=145):
    """Fixed ferrule, rotating knurled cap and index mark."""
    node = name.lower().replace(" ", "_")
    doors[node] = kit.Door(tuple(mm((x, y, z))), "x", turn)
    parts.extend([disc(name + " FERRULE", accent, (x, y, z), r+2, 5),
                  disc(name, "black", (x-7, y, z), r, 12, node),
                  disc(name + " CAP", "bezel", (x-13, y, z), r-2, 2, node),
                  box(name + " MARK", "plate_white", (x-14, y, z+r-5), (1, 2, 6), node=node)])
    for a in np.arange(20)*math.pi/10:
        parts.append(box(name + " RIDGE", "grey", (x-7, y+r*math.cos(a), z+r*math.sin(a)), (8, 1.4, 1.4), node=node))


def backlight(parts, name, at, w, h):
    """Daylight markings with a backlight on the truck's dipped circuit at dusk."""
    for p in parts:
        p.lamp = name + ":source"
    return Lamp(name, "inside", tuple(mm(at)), (-1, 0, 0), w*.001, h*.001, function="low",
                colour=(.23, .36, .44), round=False)


def cluster(column):
    """Recess in short cabs to clear the upper rim. Sight line through the gap above the boss."""
    gap, top, _ = np.array(column)*1000
    x = max(-65 if top > 0 else 0, 225-gap, (-top-52)/.52-gap)
    z = max(-54, min(154, 102-.52*(gap+x)-top))
    return x, z
