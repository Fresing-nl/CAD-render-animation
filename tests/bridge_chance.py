"""Maps by chance with a river and a road over it (task 1035e): the same number gives the same map."""

import random

import numpy as np

STRUCTURES = ("", "", "", "arch", "suspension", "cable-stayed", "truss", "beam", "cantilever", "humpback")
ROADS = ("primary", "secondary", "tertiary", "residential", "cycleway")


def draw(seed):
    """``draw(map)`` for one map: a river 25 to 150 m wide, a bridge over it at a slant, streets on, along and sometimes under it."""
    r = random.Random(seed)
    wide = r.uniform(25, 150)
    slant = r.uniform(-60, 60)
    y0 = r.uniform(-30, 30)
    over = r.uniform(8, 25) if seed % 3 else r.uniform(20, 32)             # m from the water's edge to the bridge's end

    def f(m):
        h = 0.5 * wide
        up = [(-1500, y0 - h - slant), (-60, y0 - h), (60, y0 - h + 6), (1500, y0 - h + slant)]
        down = [(x, y + wide) for x, y in reversed(up)]
        m.area(up + down, natural="water", water="river")
        m.way([(x, y + h) for x, y in up], waterway="river", name="Wide water")
        t = r.uniform(-0.25, 0.25)
        a, b = y0 - h - over, y0 + h + over
        x = lambda y: 40 * t + t * (y - y0)                                                       # noqa: E731
        cls = r.choice(ROADS)
        tags = {"bridge": "yes", "layer": 1}
        s = r.choice(STRUCTURES)
        if s:
            tags["bridge:structure"] = s
        if seed % 4 == 1:
            tags["bridge:movable"] = r.choice(("bascule", "swing", "lift", "drawbridge"))
        if r.random() < 0.6:
            tags["start_date"] = str(r.randint(1850, 2020))
        if r.random() < 0.3:
            tags["lanes"] = r.randint(1, 6)
        m.street([(x(-190), -190), (x(a), a)], cls, name="South")
        m.street([(x(a), a), (x(0.5 * (a + b)), 0.5 * (a + b)), (x(b), b)], cls, name="Great", **tags)
        m.street([(x(b), b), (x(190), 190)], cls, name="North")
        if seed % 2:
            e = y0 - h - 7
            m.street([(-185, e - 1), (185, e + 1)], "residential", name="Bank")
    return f


def ground(seed):
    r = random.Random(1000 + seed)
    p, q, w = r.uniform(0, 6), r.uniform(0, 6), r.uniform(0.3, 1.5)
    return lambda X, Y: 20 + w * (np.sin(X / 60 + p) + np.cos(Y / 70 + q)) + 0.00008 * (Y ** 2)
