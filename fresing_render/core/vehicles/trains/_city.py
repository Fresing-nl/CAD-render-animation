"""What metro cars and trams have inside (task 0905d2): benches along the walls or seats in fours, screens and posts at the doors, rails with straps under the ceiling, people who sit and
who stand. The shell, the panes and the doors are ``body_car``'s. x along the car, y to the left, z from the rail."""
from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np

from ..kit import SIDE, plate, rbox, rounded, tube
from . import _inside as I
from . import inside_city as Fit
from .body_car import WALL, Plan, zones

FULL = {"none": 0, "few": .20, "many": .66}


class Say:
    """A module's values with a few said otherwise: what the coach's drawing asks and this car does not offer."""
    def __init__(self, v, **own):
        self._v, self._own = v, own

    def __getattr__(self, name):
        own = self.__dict__["_own"]
        return own[name] if name in own else getattr(self.__dict__["_v"], name)


class City(Plan):
    """A car with many doors: one row of large panes, no classes, no steps of a coach. ``base(x)`` = the height seats stand on there (over a tram's wheels: a box)."""
    steps, classes = False, False
    glass = (.62, .16, .33, .33)
    style = "shell"                                                            # its seats and fittings: ``inside_city``
    sill, head = .82, 1.78                                                     # the panes' lower and upper edge over the floor

    flap = (.105, .042, 1.42)                                                  # the red one beside a door: between its joint and the window's

    def base(self, x):
        return self.floor_at(x)

    well = .52                                                                 # how far a step's well reaches in from the wall, where a door is lower than the floor

    def housings(self):
        """The boxes over wheels that reach higher than the floor, on both sides: [(x0, x1, y of the inner side, z of the lid)]."""
        return []

    def cuts(self):
        """x where what the seats stand on changes its height."""
        return ()

    def windows(self):
        self.panes, self.groups, self.upper = [], [], 0
        v, L = self.v, self.L
        ends = [-L + .30, *sorted(q for x, h in self.doors for q in (x - h - .17, x + h + .17)), L - .30]
        for a, b in zip(ends[::2], ends[1::2]):
            if b - a >= .55:
                self.row(a, b, self.bed, self.bed + self.sill, self.bed + self.head, 0)


def turned(parts, k):
    """Pieces that look to +x turned to look to the left (k = 1) or to the right."""
    R = np.array([[0, -k, 0], [k, 0, 0], [0, 0, 1.0]])
    return [p.moved(R) for p in parts]


def chair(v, wide=.45, cloth="rail_seat", style="shell"):
    """A city seat looking to +x, its back's foot at x = 0: a hard shell with a thin cushion on seat and back, a foot under it."""
    w = wide / 2 - .010
    if not v.close:
        return [plate("SEAT", cloth, [(.02, .38), (.46, .40), (.46, .46), (.10, .45), (-.03, .92), (-.08, .92), (.0, .40)], SIDE, -w, w)]
    return Fit.seat(style, w, cloth)


def rail(P):
    """(y, z) of the two rails with the straps, under the ceiling."""
    return min(.52, P.S.half(P.ceiling) - .30), min(P.bed + 1.96, P.ceiling - .06)


def standing(k, close, reach=.50):
    """Somebody standing, looking to +x, one hand up at a post or a strap when ``reach``."""
    top, low = ("wear_dark", "wear_blue", "wear_light", "wear_red")[k % 4], ("wear_dark", "wear_blue")[(k // 2) % 2]
    hair, g = ("wear_dark", "rail_wood", "wear_light")[(k // 3) % 3], .94 + .10 * ((k * 5) % 7) / 6
    n, s = 14 if close else 6, 1 if close else 0
    body = rounded([(-.10, .80), (.10, .80), (.12, 1.15), (.09, 1.40), (.02, 1.47), (-.06, 1.44), (-.13, 1.25)], .05, 3 if close else 1)
    out = [plate("PERSON", top, body, SIDE, -.20, .20, .05 if close else 0), *[rbox("PERSON", low, (.15, .15, .86), (.01 + .05 * q, .095 * q, .43), .04, s) for q in (1, -1)],
           I.ball("PERSON HEAD", "skin", [(0, -.122), (.040, -.112), (.064, -.075), (.076, -.020), (.080, .030), (.066, .085), (0, .118)], n, (1.14, .94), (.03, 0, 1.60)),
           I.ball("PERSON HAIR", hair, [(.070, -.045), (.084, -.005), (.087, .045), (.074, .088), (.046, .116), (0, .127)], n, (1.10, 1.0), (.015, 0, 1.602))]
    if close:
        out += [I.ball("PERSON", "skin", [(.052, -.07), (.048, .07)], 9, (1.0, 1.0), (.01, 0, 1.485)), *[rbox("PERSON", "wear_dark", (.26, .09, .08), (.06 + .05 * q, .095 * q, .04), .025, 1) for q in (1, -1)],
                tube("PERSON", top, [(-.02, -.22, 1.38), (.0, -.27, 1.10), (.14, -.22, .95)], .045, 7, spline=3), rbox("PERSON", "skin", (.08, .06, .09), (.17, -.21, .93), .02, 1)]
        up = [(-.02, .22, 1.38), (.10, .27, 1.36), (.24, .20, 1.50)] if reach else [(-.02, .22, 1.38), (.0, .27, 1.10), (.12, .20, .98)]
        out += [tube("PERSON", top, up, .045, 7, spline=3), rbox("PERSON", "skin", (.07, .06, .09), (up[-1][0] + .02, up[-1][1], up[-1][2] + .04), .02, 1)]
        if k % 3 == 0:                                                         # a bag on the back
            out.append(rbox("PERSON", ("wear_red", "wear_dark")[k % 2], (.16, .28, .40), (-.20, 0, 1.18), .05, 1))
    return [p.moved(t=(0, 0, 0)) if g == 1 else _tall(p, g) for p in out]


def _tall(p, g):
    p.V = p.V * [1, 1, g]
    return p


class Placed(NamedTuple):
    """Where a car's seats stand. ``seats``, ``legs``: (x, y, z, looking to +x or −x); ``benches`` {1 left, -1 right: the same, their backs to the wall}; ``boxes`` under them (x0, x1, y of the
    wall, z); ``grabs`` (x, y) of the posts at the seats in fours."""
    seats: list
    benches: dict
    legs: list
    boxes: list
    grabs: list


def placed(P, v, wide=.45) -> Placed:
    kind, wall = v.inside, P.S.half(P.bed + .7) - WALL - .015
    seats, benches, legs, boxes, grabs = [], {1: [], -1: []}, [], [], []
    rows = []
    for x0, x1, _f, _d in zones(P):
        stops = [x0, *[c for c in P.cuts() if x0 + .4 < c < x1 - .4], x1]
        rows += list(zip(stops[:-1], stops[1:]))
    for i, (x0, x1) in enumerate(rows):
        a, b = x0 + .06, x1 - .06
        z = P.base((a + b) / 2)
        if kind == "rows":                                                     # one behind the other, one on each side
            if b - a < .75:                                                    # too short for a seat and its knees
                continue
            n = max(1, int((b - a - .5) / .72))
            for k in range(n):
                x = a + (b - a - .5) * (k + .5) / n + .02
                seats += [(x, sgn * (wall - .30), z, 1) for sgn in (1, -1)]
            continue
        if kind == "along" or (kind == "mixed" and i % 2) or b - a < 1.35:
            n = int((b - a) / wide)
            for k in range(n):
                x = (a + b) / 2 + (k - (n - 1) / 2) * wide
                for sgn in (1, -1):
                    benches[sgn].append((x, sgn * (wall - .075), z, 1))
            for sgn in (1, -1):
                boxes.append(((a + b - n * wide) / 2, (a + b + n * wide) / 2, sgn * wall, z))
        else:
            n = max(1, int((b - a) / 1.50 + .1))                               # room for two pairs of knees; what is left over takes a row behind the last four
            w = (b - a) / n
            behind = w - 1.50 > .80 / n
            w = min(1.66, (b - a - .80) / n) if behind else w
            back = .15 if P.style == "back" else .11                           # a tram's seats have a grip behind them
            two = 2 if P.S.w > 1.28 else 1
            for k in range(n):
                p, q = a + k * w, a + (k + 1) * w
                for y in [*[wall - (j + .5) * wide for j in range(2)], *[-wall + (j + .5) * wide for j in range(two)]]:
                    seats += [(p + back, y, z, 1), (q - back, y, z, -1)]
                for sgn, m in ((1, 2), (-1, two)):
                    y = sgn * (wall - m * wide)
                    legs += [(p + back + .17, y + sgn * .20, z, 1), (q - back - .17, y + sgn * .20, z, 1)]
                    grabs.append((p + .02, y))
            for sgn, m in ((1, 2), (-1, two)) if behind else ():
                seats += [(b - back, sgn * (wall - (j + .5) * wide), z, -1) for j in range(m)]
                legs.append((b - back - .17, sgn * (wall - m * wide + .20), z, 1))
                grabs.append((a + n * w + .02, sgn * (wall - m * wide)))
    return Placed(seats, benches, legs, boxes, grabs)


def seating(P, v, out):
    """Benches along the walls, seats in fours across, or one stretch so and the next so."""
    close, wide = v.close, .45
    if v.inside == "empty":
        return
    got = placed(P, v, wide)
    seats, benches, legs = got.seats, got.benches, got.legs
    rng = np.random.default_rng(int(P.L * 200) + 11)
    full = FULL[v.people]
    for x0, x1, y, z in got.boxes:
        out.append(rbox("BENCH BOX", "rail_shell", (x1 - x0, .30, .10), ((x0 + x1) / 2, y - math.copysign(.22, y), z + .32), 0, 0))
        out.append(rbox("BENCH FOOT", "rail_shell", (x1 - x0 - .1, .06, .30), ((x0 + x1) / 2, y - math.copysign(.10, y), z + .16), 0, 0))
    for x, y in got.grabs if v.near else ():                                   # a post on the aisle's corner, behind the seat's back
        out.append(tube("GRAB POST", Fit.POSTS[P.style], [(x, y, P.floor_at(x)), (x, y, P.ceiling + .01)], .016, v.pick(8, 4, 3)))
    one = chair(v, wide, style=P.style)
    limit = 20000 if close else 0
    out += I.many(one, seats, limit)
    for sgn in (1, -1):
        out += I.many(turned(one, -sgn), benches[sgn], limit // 2)
    if close:
        out += I.many([rbox("SEAT FOOT", "rail_shell", (.05, .30, .36), (0, 0, .18), .01, 0)], legs)
        Fit.dress(P, v, out, benches, seats)
    if full:
        kinds = v.pick(6, 3, 1)
        got = [[] for _ in range(kinds)]
        for at in seats:
            if rng.random() < full:
                got[int(rng.integers(kinds))].append((at[0] + .02 * at[3], *at[1:3], at[3]))
        for k, at in enumerate(got):
            out += I.many(I.person(k * 5 + 1, close), at)
        for sgn in (1, -1):
            got = [[] for _ in range(kinds)]
            for x, y, z, _w in benches[sgn]:
                if rng.random() < full:
                    got[int(rng.integers(kinds))].append((x, y - sgn * .02, z, 1))
            for k, at in enumerate(got):
                out += I.many(turned(I.person(k * 5 + 2 + sgn, close), -sgn), at)
        # ---- who stands: near the doors, a few along the aisle
        got = [[] for _ in range(kinds)]
        for x, h in P.doors:
            for k in range({"few": 1, "many": 3}[v.people]):
                got[int(rng.integers(kinds))].append((max(-P.L + .62, min(P.L - .62, x + float(rng.uniform(-.8, .8)) * h)), float(rng.uniform(-.55, .55)), P.floor_at(x), 1 if rng.random() < .5 else -1))
        for k, at in enumerate(got):
            out += I.many(standing(k * 5 + 1, close, k % 2), at)


def screens(P, v, out):
    """At every door: a glass screen by the seats, a bent post before it; one post in the middle; two rails along the ceiling with straps."""
    wall = P.S.half(P.bed + .7) - WALL - .015
    top = P.ceiling - .01
    n = v.pick(8, 5, 3)
    yellow = Fit.POSTS[P.style]
    for x, h in P.doors:
        f = P.floor_at(x)
        for sgn in (1, -1):
            q = x + sgn * (h + .14)
            if abs(q) > P.L - .2:
                continue
            for side in (1, -1):
                y = side * (wall - .55)
                out += [rbox("SCREEN WALL", "rail_wall", (.030, .50, .50), (q, side * (wall - .27), f + .50), .01, 1), rbox("SCREEN GLASS", "clear", (.008, .50, .80), (q, side * (wall - .27), f + 1.15), 0, 0),
                        tube("GRAB POST", yellow, [(q, y, f), (q, y, f + 1.50), (q, y + side * .02, f + 1.75), (q, side * min(abs(y) + .10, P.S.half(top) - WALL), top + .02)], .017, n, spline=v.pick(4, 0, 0))]
        if P.L - abs(x) < 1.1 and P.style in ("back", "old"):                  # by the cab's door, by the passage: nothing in the way
            continue
        out += Fit.split_post(x, f, top, yellow) if P.style == "shell" and v.close else [tube("GRAB POST", yellow, [(x, 0, f), (x, 0, top + .02)], .019, n)]
        if v.close:
            out += [rbox("POST RING", "stainless", (.05, .05, .03), (x, 0, z), .008, 0) for z in (f + .015, top)]
    y, z = rail(P)
    for sgn in (1, -1):
        out.append(tube("CEILING RAIL", yellow, [(-P.L + .3, sgn * y, z), (P.L - .3, sgn * y, z)], .016, n))
        if v.close:
            for x in np.arange(-P.L + .6, P.L - .5, 1.15):
                out.append(tube("RAIL HANGER", yellow, [(x, sgn * y, z), (x, sgn * y, top + .03)], .010, 5))
                for d in (q for q in (.30, .72) if x + q < P.L - .36):                       # (the rail ends .3 before the wall)
                    out += [rbox("STRAP", "black", (.022, .006, .15), (x + d, sgn * y, z - .075), 0, 0), tube("STRAP LOOP", "rail_shell", [(x + d + .045 * math.cos(t), sgn * y, z - .185 + .045 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]], .008, 5, closed=True)]
