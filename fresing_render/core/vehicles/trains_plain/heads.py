"""What a body ends in, as plain shapes (task 0905a): cabs, gangways, noses. x = 0 where it meets the body, out to +x."""
from __future__ import annotations

import numpy as np

from ..kit import part
from ..train_frame import Head
from ..trailer_parts import loft
from ..trains._kit import Bench, shell


def nose(long, drop, narrow, slope, low=.55, glass=(.45, .85), metal="body", lamps=(1.6, .85)):
    """A cab: the body's section carried forward, narrower, lower and leaning back. ``slope`` = how far the roof stops before the front."""
    def make(v):
        s = Bench(v, 0)
        out = np.array(shell(v.wide, max(low, .5) if v.floor > low else v.floor, v.high))
        z0, z1 = out[:, 1].min(), out[:, 1].max()
        rings = []
        steps = np.linspace(0, 1, 7 if v.near else 3)
        for t in steps:
            k = t * t
            y = out[:, 0] * (1 - narrow * k)
            z = z0 + (out[:, 1] - z0) * (1 - drop * k)
            up = (out[:, 1] - z0) / (z1 - z0)
            x = t * (long - slope * np.clip((up - .35) / .65, 0, 1))
            rings.append(np.stack([x, y, z], 1))
        s.add(loft("CAB SHELL", metal, rings))
        r = np.array(rings[-1])
        top = r[:, 2].max()
        a, b = z0 + (top - z0) * glass[0], z0 + (top - z0) * glass[1]

        def front(z):                                                  # x of the front at a height
            up = ((z - z0) / (1 - drop)) / (z1 - z0)
            return long - slope * float(np.clip((up - .35) / .65, 0, 1))
        half = r[:, 1].max() * .8
        pane = [(front(a) + .012, -half, a), (front(a) + .012, half, a), (front(b) + .012, half * .85, b), (front(b) + .012, -half * .85, b)]
        s.add(part("CAB SCREEN GLASS", "gloss", np.array(pane), np.array([[0, 1, 2], [0, 2, 3]]), 20))
        if v.near:
            for k in (1, -1):
                y = k * (v.wide / 2 + .008)
                q = [(.25, y, a), (min(.95, long * .5), y, a), (min(.95, long * .5), y, b), (.25, y, b)]
                s.add(part("CAB SIDE GLASS", "gloss", np.array(q), np.array([[0, 1, 2], [0, 2, 3]])[:, ::-k], 20))
        if lamps:
            low_z, y = lamps
            s.lamps_three(lambda z: front(z) + .01, low_z, z0 + (top - z0) * .93, min(y, half * .9))
        L = long - slope * .5
        s.boxes.append(((L, v.wide * (1 - narrow * .5), (z1 - z0) * (1 - drop * .4)), (L / 2, 0, z0 + (z1 - z0) * (1 - drop * .4) / 2)))
        return s.ready()
    return make


def gangway(v):
    """Rubber bellows half way to the next car: it reaches out over the coupling's room."""
    s, n = Bench(v), 5 if v.near else 1
    w, a, b = min(.75, v.wide * .3), v.floor - .05, min(v.floor + 2.15, v.high - .25)
    d = max(.1, v.reach - .02)
    for k in range(n):
        x0 = d * k / n
        s.box("BELLOWS", "rubber", (x0, x0 + d / n * .8), (-w, w), (a, b), .03, 1)
    return s.ready()


def balcony(v):
    """A walkway with a rail at the end of a hood."""
    s, z = Bench(v), v.floor
    s.box("WALKWAY", "chassis", (0, .9), (-v.wide / 2, v.wide / 2), (z - .15, z), .01, 1)
    for y in (v.wide / 2 - .05, .45, -.45, .05 - v.wide / 2):
        s.rail("HAND RAIL", "yellow_hose", [(.86, y, z), (.86, y, z + 1.05), (.45, y, z + 1.05), (.45, y, z)], .018, 8)
    s.lamps_three(.9, 1.5, max(2.6, z + 1.0), .8)
    return s.ready()


CAB = dict(asks=("wide", "floor", "high", "end"), close=False)
MODULES = (
    Head("wall", "Flat end", None, weight=5, kinds=("rail_loco", "rail_wagon", "rail_coach", "rail_metro", "rail_tram")),
    Head("loco_cab", "Cab, upright", nose(1.9, .02, .06, .55), weight=5, kinds=("rail_loco",), long=lambda v: 1.9, mass=1.6, needs=(("box", "This cab needs a locomotive with one long box"),), **CAB),
    Head("loco_flat", "Cab, flat front", nose(1.6, .0, .02, .12), weight=2, kinds=("rail_loco",), long=lambda v: 1.6, mass=1.5, needs=(("box", "This cab needs a locomotive with one long box"),), **CAB),
    Head("balcony", "Walkway with rails", balcony, weight=4, kinds=("rail_loco",), long=lambda v: .9, mass=.3, needs=(("hood", "A walkway goes with a locomotive with a hood"),), **CAB),
    Head("gangway", "Gangway to the next car", gangway, weight=5, kinds=("rail_coach", "rail_metro", "rail_tram"), asks=("wide", "floor", "high", "reach"), close=False, mass=.2),
    Head("cab", "Cab, regional train", nose(2.1, .04, .08, .9, .45), weight=5, kinds=("rail_coach",), long=lambda v: 2.1, mass=1.4, **CAB),
    Head("cab_flat", "Cab, flat front", nose(1.2, .0, .02, .15, .5), weight=1, kinds=("rail_coach", "rail_metro"), long=lambda v: 1.2, mass=1.0, **CAB),
    Head("cab_slope", "Cab, sloping front", nose(3.2, .06, .12, 1.7, .4), weight=3, kinds=("rail_coach",), long=lambda v: 3.2, mass=1.9, **CAB),
    Head("cab_fast", "Nose for high speed", nose(5.2, .30, .30, 3.6, .35, (.50, .80), lamps=(1.55, .7)), weight=2, kinds=("rail_coach",), long=lambda v: 5.2, mass=2.6, **CAB),
    Head("cab_metro", "Cab, metro", nose(1.5, .02, .05, .45, .6), weight=5, kinds=("rail_metro",), long=lambda v: 1.5, mass=1.0, **CAB),
    Head("cab_tram", "Cab, tram", nose(1.7, .04, .18, .8, .3, (.32, .85), lamps=(.8, .8)), weight=5, kinds=("rail_tram",), long=lambda v: 1.7, mass=.7, **CAB),
    Head("cab_round", "Round end, old tram", nose(1.4, .12, .35, .55, .45, (.45, .82), lamps=(1.0, .6)), weight=1, kinds=("rail_tram",), long=lambda v: 1.4, mass=.6, **CAB),
)
