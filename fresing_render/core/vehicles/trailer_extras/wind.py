"""What a wide and long load carries to be seen (task 0884n): amber beacons at the rear and on the neck, orange flags at its corners. (The red and white boards come with "Wide or long load".)"""
from __future__ import annotations

import numpy as np

from ..kit import part, revolve
from ..parts import tagged
from ..trailer_chassis._kit import Bench
from ..trailer_frame import Thing
from ...lamps import Lamp


def _beacon(s, d, y, z, both=True):
    n = s.v.pick(20, 18, 8)
    at = (s.x(d), y, z)
    parts = [revolve("BEACON", "black", [(0, 0), (.070, 0), (.070, .030), (0, .030)][::-1], n, "z").moved(t=at),
             tagged(revolve("BEACON", "lens_amber", [(0, .145), (.05, .140), (.064, .115), (.067, .030)], n, "z").moved(t=at), "beacon.L", "lens" if s.near else "face")]
    if s.near:
        parts.append(tagged(revolve("BEACON", "white_lamp", [(0, .105), (.022, .105), (.022, .035)], 10, "z").moved(t=at), "beacon.L", "source"))
    s._lamp(parts, Lamp("beacon.L" if both else "beacon", "beacon", (at[0], y, z + .085), (1.0, 0.0, 0.0), .13, .11), both)


def rear(v):
    s, y = Bench(v), v.wide / 2 - .10
    s.tube("BEACON POST", "galv", [(.05, y, -.10), (.05, y, .62)], .018, v.pick(12, 10, 5), both=True)
    s.box("BEACON FOOT", "galv", (.001, .075), (y - .04, y + .04), (-.13, -.07), .004, both=True)
    _beacon(s, .05, y, .62)
    return s.ready()


def neck(v):
    s = Bench(v)
    for y in (.52, -.52):
        s.tube("BEACON POST", "galv", [(.10, y, 0), (.10, y, .30)], .018, v.pick(12, 10, 5))
    _beacon(s, .10, .52, .30)
    return s.ready()


def flag(v):
    """An orange flag on a short rod that leans out at the edge of the bed."""
    s, y = Bench(v), v.wide / 2
    if s.near:
        s.box("FLAG FOOT", "galv", (-.03, .03), (y - .05, y + .012), (.004, .05), .004, both=True)
    s.tube("FLAG ROD", "galv", [(0, y - .02, .03), (0, y + .04, .66)], .009, v.pick(6, 6, 3), both=True)
    n, m = v.pick(14, 10, 1), v.pick(3, 3, 1)
    V, T = [], []
    for i in range(n + 1):
        u = i / n
        for j in range(m + 1):
            q = j / m
            V.append((-(.012 + .40 * u), y + .038 - .022 * q * .4 + .022 * np.sin(u * 7.0) * u, .64 - .38 * q - .05 * u * u))
    k = m + 1
    for i in range(n):
        for j in range(m):
            a = i * k + j
            T += [(a, a + 1, a + k + 1), (a, a + k + 1, a + k)]
    V, T = np.array(V), np.array(T)
    W = V + [0, .003, 0]
    V2, T2 = np.concatenate([V, W]), np.concatenate([T, T[:, ::-1] + len(V)])
    f = np.cross(V[T[0, 1]] - V[T[0, 0]], V[T[0, 2]] - V[T[0, 0]])[1]
    T2 = T2 if f < 0 else T2[:, ::-1]
    p = part("FLAG", "orange_plate", V2, T2, 60)
    s.add(p, both=True)
    return s.ready()


MODULES = (
    Thing("beacons_rear", "Beacons at the rear", rear, weight=.5, where="rear", asks=("wide",), room=lambda v: .13, slots=("beacons",), high=lambda v: .77, needs=(("special", "Beacons are for a wide or long load"),), close=False),
    Thing("beacons_neck", "Beacons on the neck", neck, weight=.5, where="neck", room=lambda v: .20, high=lambda v: .45, needs=(("special", "Beacons are for a wide or long load"),), close=False),
    Thing("flags", "Orange flags", flag, weight=.5, where="edge", asks=("wide",), step=9.0, high=lambda v: .68, needs=(("special", "Flags are for a wide or long load"),), close=False),
)
