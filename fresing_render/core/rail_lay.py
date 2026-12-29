"""A track while a train builds it (task 0907c; no Blender): how the rails run from where they lie ready beside the new sleepers to where they are held for good, and what is
there already at each place. ``u`` = metres ahead of the laying machine's crawler (its pivot), z = 0 the top of the finished rails, y to the left. Everything follows from ``u``
alone, never from time: 0907d moves the machine, the track behind it follows.

Read from photos and a drawing of real ones (``tasks/0907/REF-looks.md``): the rails lie on the ballast outside the crawler, are picked up in front of it, pass outside the unit that
sets the sleepers, then swing in and down onto them in one long bend. No bend is tighter than ``BEND``: beyond it a rail would stay bent."""
from __future__ import annotations

import numpy as np

GROUND = -.40                       # the levelled ballast the crawler stands on: a sleeper's underside
WIDE = 1.62                         # m from the middle to a rail that lies ready
SEAT = .7535                        # … and to one that is laid (1435 mm between the heads, 60E1): ``seat(gauge, head)`` for others
HIGH = .16                          # how high its top is lifted where it passes the crawler
FOOT = .172                         # a rail's height
AHEAD, UP = 12.9, 3.2              # from here back it comes off the ballast; from here back it is up
IN, OUT = -4.2, -19.4               # between these it swings in
DOWN, LAID = -13.0, -20.2           # between these it sinks onto the sleepers
SET = -2.55                         # here a sleeper is set down
CLIPS = -26.5                       # here the clips are pressed on
BEND = 40.0                         # m, the tightest radius: the steel at the edge of a foot is then stretched by 0.19 % (its limit is about 0.25 %)
BALLAST = -60.0                     # behind the train the ballast wagons fill it up


def _ease(t):
    """0 … 1 with no kink in its bend: a rail is a long spring."""
    t = np.clip(t, 0.0, 1.0)
    return t * t * t * (t * (6 * t - 15) + 10)


def rail(u, seat: float = SEAT) -> np.ndarray:
    """(n, 2): y and z of the top of the left rail's head at ``u``; the right one is the mirror image."""
    u = np.asarray(u, float)
    y = seat + (WIDE - seat) * (1 - _ease((IN - u) / (IN - OUT)))
    low = GROUND + FOOT
    z = low + (HIGH - low) * _ease((AHEAD - u) / (AHEAD - UP))
    z = np.where(u < IN, HIGH + (.085 - HIGH) * _ease((IN - u) / (IN - DOWN)), z)
    z = np.where(u < DOWN, .085 * (1 - _ease((DOWN - u) / (DOWN - LAID))), z)
    return np.stack([y, z], -1)


def sleeper(u) -> bool:
    """Does a sleeper lie at ``u``: only behind the place where they are set down."""
    return bool(u <= SET + 1e-9)


def clipped(u) -> bool:
    return bool(u <= CLIPS)


def places(front: float, first: float, last: float, pitch: float = .6) -> list:
    """The sleepers that lie between two places of the line when the crawler stands at ``front`` (metres along the line, the machine drives to +): their places never depend on
    where the machine is, only how many of them are there."""
    a, b = int(np.ceil(min(first, last) / pitch - 1e-9)), int(np.floor(min(max(first, last), front + SET) / pitch + 1e-9))
    return [k * pitch for k in range(a, b + 1)]
