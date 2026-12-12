"""Where a workshop floor is used (task 0637) – plain numbers, no Blender.

A used floor is worn where people and trucks go: along the lanes, round the machine's area, from the door to the
machine and most of all in the door itself. ``traffic`` gives that as a number 0 … 1 at a point of the floor;
``blender/floor_looks.py`` writes the same formula as shader nodes (a test compares the two), so the paint is worn
through, the tyre marks run and the lines are scuffed where this function says.

Metres, in the floor's own coordinates: the machine at the origin, the hall's long side along x.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

LANE = 1.3            # half the width of a lane: the yellow line lies 2.6 m outside the machine's area
EDGE = (0.35, 1.15)   # a lane is full to 0.35 x LANE from its middle and ends at 1.15 x LANE
PITCH = 7.0           # a floor without a hall round it: a lane every 7 m
JOINT = 6.0           # saw-cut joints of the concrete slab
TRACK = 1.05          # a lift truck's two tyres lie this far apart
AMOUNTS = {"ring": 0.8, "lanes": 0.7, "door": 0.75, "mouth": 1.0, "work": 0.45}

# the three used hall floors (new ids – the clean ones keep theirs) and the used painted lines
USED = {"floor_epoxy": "floor_worn", "floor_epoxy_green": "floor_worn_green", "floor_concrete": "floor_worn_concrete",
        "line_yellow": "line_yellow_worn"}
CLEAN = {v: k for k, v in USED.items()}
FLOOR_CHOICES = ("USED", "CLEAN")


@dataclass(frozen=True)
class Hall:
    """What the wear follows: the hall's half sizes, the machine's area (half sizes) and the door in the end wall
    at -x (its middle along y, its width)."""
    hx: float
    hy: float
    kx: float
    ky: float
    door_y: float = 2.0
    door_w: float = 6.0


def smooth(v: float, e0: float, e1: float) -> float:
    """0 below e0, 1 above e1, a smooth step between (e0 < e1)."""
    if e1 <= e0:
        return 1.0 if v >= e1 else 0.0
    t = min(1.0, max(0.0, (v - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _lane(d: float) -> float:
    return 1.0 - smooth(abs(d), EDGE[0] * LANE, EDGE[1] * LANE)


def parts(x: float, y: float, hall: Hall) -> dict:
    """The traffic of each kind at (x, y): ring (the way round the machine's area), lanes (the two lanes along the
    hall), door (from the door to that way), mouth (the door itself), work (round the machine)."""
    ax, ay = abs(x) - (hall.kx + LANE), abs(y) - (hall.ky + LANE)
    d_ring = math.hypot(max(ax, 0.0), max(ay, 0.0)) + min(max(ax, ay), 0.0)
    inside_hall = 1.0 if abs(x) <= hall.hx and abs(y) <= hall.hy else 0.0
    return {
        "ring": _lane(d_ring) * AMOUNTS["ring"],
        "lanes": _lane(ay) * AMOUNTS["lanes"],
        "door": (1.0 - smooth(abs(y - hall.door_y), 0.25 * hall.door_w, 0.6 * hall.door_w))
        * smooth(-x, hall.kx, hall.kx + LANE) * AMOUNTS["door"],
        "mouth": (1.0 - smooth(math.hypot(x + hall.hx, y - hall.door_y), 0.3 * hall.door_w, 1.2 * hall.door_w))
        * AMOUNTS["mouth"] * inside_hall,
        "work": (1.0 - smooth(max(abs(x) - hall.kx, abs(y) - hall.ky), -1.2, 0.2)) * AMOUNTS["work"],
    }


def traffic(x: float, y: float, hall: Hall | None = None, angle: float = 0.0, pitch: float = PITCH) -> float:
    """How much goes over the floor at (x, y): 0 = nothing, 1 = everything. With a ``hall`` the lanes follow it;
    without one there is a lane every ``pitch`` metres, running at ``angle`` (radians from x)."""
    if hall is not None:
        return max(parts(x, y, hall).values())
    across = -x * math.sin(angle) + y * math.cos(angle)
    d = (across / pitch - math.floor(across / pitch) - 0.5) * pitch
    return _lane(d) * AMOUNTS["lanes"]


def stains(x: float, y: float, hall: Hall | None = None) -> float:
    """How likely a stain is at (x, y), 0 … 1: most where machines and benches stand (along the long walls) and round
    the machine, little in the open floor. Without a hall: the same everywhere."""
    if hall is None:
        return 0.3
    wall = 1.0 - smooth(hall.hy - abs(y), 2.0, 5.0)
    work = 1.0 - smooth(max(abs(x) - hall.kx, abs(y) - hall.ky), -0.5, 1.0)
    return max(0.12, 0.85 * wall, 0.6 * work)


def hall_of(lay) -> Hall | None:
    """The hall of a layout (``core/surroundings.Layout``), or None when it is no hall."""
    if getattr(lay, "hall", None) is None:
        return None
    hx, hy, hh = lay.hall
    kx, ky, _ = lay.keepout
    return Hall(float(hx), float(hy), float(kx), float(ky), 2.0, float(min(6.0, hy)))
