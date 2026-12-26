"""What the square-ended craft share (task 0892d): their numbers, rails, tyres, spuds, a cabin on deck, a pipe that floats."""
import math

import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G, shared as S
from ..boat_kit import box, by, cyl, light
from ..harbour_kit import Drawn
from ..model import Move
from ...vehicles.kit import revolve, tube

E = np.array


class Box:
    """A pontoon. ``X(m)`` = metres from her stern on the one she is drawn from (``base`` long) → x now."""
    base, corner, rake, flare, bilge, area = 30.0, (.25, .25), ((3.0, .55), (3.0, .55)), (.05, .05), .18, (.1, .9)

    def __init__(self, L, B, D, T):
        self.L, self.B, self.D, self.T = L, B, D, T
        self.b = B / 2 - .16
        self.x0, self.x1 = -L / 2 + .16, L / 2 - .16
        self.l = self.x1 - self.x0
        self.k = self.l / (self.base - .32)
        self.main = D - T

    def X(self, m):
        return self.x0 + m * self.k

    def Y(self, m):
        return m * self.b

    def form(self):
        k = self.k
        q = tuple((m * k, up) for m, up in self.rake)
        return Drawn(G.block(self.b, self.T, self.D, self.x0, self.x1, self.corner, q, self.flare, self.bilge), self.D, self.T, ((-99, self.main),), (self.x0 + self.area[0] * self.l, self.x0 + self.area[1] * self.l), self.spots(), self.cut, self.heavy)
    heavy = 1.0

    def spots(self):
        return {}

    def cut(self, form, M, fine):
        return M


def rails(f, z, runs, h=1.0, step=1.8, off=-.10, wire=True):
    """Posts with two wires or tubes along her edge, over the shares ``runs`` = ((a, b), …) of her length, both sides."""
    out = []
    for a, b in runs:
        P = f.rim(z, a, b, 24, off)[0]
        keep = [0]
        for i in range(1, len(P) - 1):                                                      # corners only: rails are straight between them
            d0, d1 = P[i] - P[i - 1], P[i + 1] - P[i]
            if d0 @ d1 < .9995 * np.linalg.norm(d0) * np.linalg.norm(d1):
                keep.append(i)
        Q = P[[*keep, len(P) - 1]]
        out += G.both(K.rail([tuple(q) for q in Q], h, (.5,), step, .020 if wire else .026))
    return out


def tyres(f, z, step=3.0, r=.42, w=.26, up=.45, a=.04, b=.96, free=None):
    """Tyres on chains along both sides; ``free`` = (x from, x to): none there, her name stands in it."""
    P, N = f.rim(z, a, b, 160, .03)
    runs = [np.ones(len(P), bool)] if free is None else [P[:, 0] < free[0] - r, P[:, 0] > free[1] + r]
    return G.both([q for k in runs if k.sum() > 3 for q in G.tyres(P[k], N[k], step, r, w, up, .0)])


def lids(places, z, r=.32, mat="deck"):
    return [q for x, y in places for q in K.manhole((x, y, z), r, mat)]


def bollard(at, k=1.0, mat="gear"):
    """A single thick mooring post on its plate."""
    x, y, z = at
    return [box("BOLLARD PLATE", mat, (.62 * k, .62 * k, .04), (x, y, z + .02), .006), cyl("BOLLARD", mat, (x, y, z), (x, y, z + .56 * k), .15 * k, by(22, 12, 7)), cyl("BOLLARD HEAD", mat, (x, y, z + .50 * k), (x, y, z + .62 * k), .21 * k, by(22, 12, 7), bevel=.03 * k)]


def spud(parts, moves, node, x, y, z0, T, L, r, down, title, water=6.0, guide="yellow", out=0.0):
    """A leg she stands on: a tube with a point through its guide, two rings and struts, the wire that lifts it over a sheave on the guide. ``down`` metres it stands
    into the ground of water ``water`` deep; up: its point is level with her bottom. It slides on ``node``."""
    tip = -T - .1 if not down else -water - down
    P = [cyl("SPUD", "gear", (x, y, tip + 1.0), (x, y, tip + L), r, by(32, 18, 8)), F.outward(revolve("SPUD POINT", "gear", [(0, 0), (r * .35, .12), (r, 1.0)], by(30, 18, 8), "z", 30)).moved(t=(x, y, tip)), cyl("SPUD HEAD", "signal", (x, y, tip + L - .5), (x, y, tip + L), r + .012, by(32, 18, 8))]
    if not light():
        for q in np.arange(tip + 1.8, tip + L - 1.0, 1.5):
            P.append(cyl("SPUD HOLE", "dark", (x, y - r - .004, q), (x, y + r + .004, q), .085, 12))
        P += [cyl("SPUD MARK", "mark", (x, y, q), (x, y, q + .06), r + .006, by(32, 18, 8)) for q in np.arange(tip + 2.5, tip + L - 1.0, 1.5)]
    parts += [q.moved(node=node) for q in P]
    moves[node] = Move((x, y, 0), (0, 0, 1), "slide", (-water - 1.5) - tip, (-T + .3) - tip, title=title)
    h = 2.3
    R = r + .10
    for q in (z0 + .22, z0 + h):
        parts.append(F.outward(revolve("SPUD GUIDE", guide, [(r + .025, -.16), (R + .09, -.16), (R + .09, .16), (r + .025, .16)], by(32, 18, 9), "z", 30, closed=True)).moved(t=(x, y, q)))
    a = math.atan2(-y if abs(y) > .1 else 0, -x)
    for t in (a - .9, a, a + .9) if not light() else (a,):
        c, s = math.cos(t), math.sin(t)
        parts.append(tube("SPUD STRUT", guide, [(x + c * (R + .02), y + s * (R + .02), z0 + h), (x + c * (R + .9), y + s * (R + .9), z0 + .02)], .065, by(12, 8, 5)))
        parts.append(tube("SPUD STRUT", guide, [(x + c * (R + .04), y + s * (R + .04), z0 + .1), (x + c * (R + .04), y + s * (R + .04), z0 + h)], .055, by(12, 8, 5)))
    # its winch beside it
    wx, wy = x + math.cos(a) * (R + 1.62), y + math.sin(a) * (R + 1.62)
    parts += [q for q in G.tow_winch((wx, wy, z0), .26, .20, 1, math.degrees(a) + 180, motor=0)]
    parts.append(tube("SPUD WIRE", "gear", [(wx - math.cos(a) * .2, wy - math.sin(a) * .2, z0 + .45), (x + math.cos(a) * (R + .05), y + math.sin(a) * (R + .05), z0 + h + .22)], .012, 4))


def cabin(x0, x1, y, w, z, h=2.55, windows=(1, 1, 1, 1), door="x-", mat="house", name="door_cabin", roof="house", stripes=None, helm=False):
    """A steel cabin as they stand on every site: ribs in its walls, a door, windows in frames. ``windows`` = how many forward, to port, aft, to starboard. -> (parts, moves)"""
    O = [(x1, y - w), (x1, y + w), (x0, y + w), (x0, y - w)]

    def work(k):
        for n, d in zip(windows, ((1, 0), (0, 1), (-1, 0), (0, -1))):
            i = G.facing(k, d)
            q = k.wall(0, i)
            has = {"x+": (1, 0), "x-": (-1, 0), "y+": (0, 1), "y-": (0, -1)}[door] == d
            if has:
                G.side_door(k, i, .75, .16, name, "Cabin door", (.60, .84), .76, 1.85)
            a = 1.45 if has else 0.0
            for m in range(n):
                G.square(k, i, a + (q.w - a) * (m + .5) / n, 1.55, min(1.0, (q.w - a) / n * .62), .80, .04)
            if not light():
                k.bits += K.boxed([box("RIB", mat, (.03, .03, h - .35), tuple(q.space(E([s, h / 2]), .012)), .004, seg=0) for s in np.arange(.12, q.w, .28) if not (has and .3 < s < 1.2) and not any(abs(s - (a + (q.w - a) * (m + .5) / n)) < min(1.0, (q.w - a) / n * .62) / 2 + .1 for m in range(n))])
    p, mv = G.deckhouse(O, z, z + h, work, mat=mat, edge=.03, roof=roof, rim=False)
    if not light():
        p += K.cooler((x0 + .5, y - w * .4, z + h), 180, .8, .6, .34) + K.mushroom((x1 - .4, y + w * .5, z + h), .09, .22)
    return p, mv


def lamps(parts, side, mast, stern, high, z, mat="house", work=True, away=1):
    """A post with her lights where there is no wheelhouse: masthead, anchor and the red - white - red of a craft at work, over all that stands on deck; its stay goes ``away`` from the cabin; ``side`` = (x, y, z), ``stern`` = (x, z)."""
    x, y = mast
    parts += [tube("LAMP MAST", mat, [(x, y, z), (x, y, z + high)], .055, by(14, 9, 5)), box("LAMP YARD", mat, (.06, 1.5, .06), (x, y, z + high - .20), .01)] + ([tube("LAMP STAY", "steel", [(x, y, z + high * .9), (x + d, y + e, z)], .008, 4) for d, e in ((away * .75, 0), (away * .2, 1.0), (away * .2, -1.0))] if not light() else [])
    L = S.lights(parts, side, (x + .10, y, z + high - .45), (stern[0], 0, stern[1]), (x, y, z + high + .05), (x + .04, y + .55, z + high - 1.42) if work else None)
    if work and not light():
        parts.append(tube("LAMP ROD", mat, [(x, y + .55, z + high - 1.55), (x, y + .55, z + high - .20)], .016, 6))
    return L


def floating_pipe(a, bends, r=.20, mat="crate_blue", floats="orange", seed=2):
    """A pipe laid on the water: lengths of steel in floats, joined by rubber; ``a`` = where it leaves her, then the points it goes by."""
    P = F._soft([a, *bends], 1.4)
    P = E(P, float)
    out = [tube("PIPE", mat, P, r, by(18, 11, 6))]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    at = lambda q: np.stack([np.interp(q, s, P[:, j]) for j in range(3)], -1)                           # noqa: E731
    for q in np.arange(3.0, s[-1] - 1.0, 4.2):
        t = E([q, q + .12, q + 2.3, q + 2.42])
        out.append(tube("FLOAT", floats, at(t), [r * 1.35, r * 2.25, r * 2.25, r * 1.35], by(24, 14, 7)))
    return K.boxed(out)


def pipe(P, r=.12, mat="red", flange=2.4, bend=.35):
    """A pipe on deck with flanges every few metres."""
    Q = E(F._soft([tuple(p) for p in P], bend) if len(P) > 2 else P, float)
    out = [tube("PIPE", mat, Q, r, by(18, 10, 6))]
    if not light():
        for q in ([E(P[0], float), E(P[-1], float)] + [E(a, float) + (E(b, float) - E(a, float)) * t for a, b in zip(P, P[1:]) for t in np.arange(flange, np.linalg.norm(E(b, float) - E(a, float)) - .6, flange) / max(.01, np.linalg.norm(E(b, float) - E(a, float)))]):
            i = int(np.argmin(np.linalg.norm(Q - q, axis=1)))
            d = Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]
            for a, b in zip(P, P[1:]):
                a, b = E(a, float), E(b, float)
                if abs(np.linalg.norm(q - a) + np.linalg.norm(b - q) - np.linalg.norm(b - a)) < 1e-6:
                    d = b - a
            d = d / np.linalg.norm(d)
            out.append(cyl("FLANGE", mat, q - d * .03, q + d * .03, r * 1.55, by(20, 11, 6)))
    return K.boxed(out)


def valve(at, turn=0.0, k=1.0, mat="red"):
    """A gate valve with its hand wheel."""
    if light():
        return []
    out = [box("VALVE", mat, (.30, .26, .30), (0, 0, 0), .05), cyl("VALVE NECK", mat, (0, 0, .1), (0, 0, .46), .05, 10), tube("VALVE WHEEL", "yellow", [(.16 * math.cos(q), .16 * math.sin(q), .48) for q in np.linspace(0, 2 * math.pi, by(18, 12, 6), endpoint=False)], .014, by(7, 5, 4), closed=True), tube("VALVE WHEEL", "yellow", [(-.16, 0, .48), (.16, 0, .48)], .010, 5)]
    return K.boxed(F.turned([p.moved(E(np.eye(3)) * k) for p in out], z=turn, t=at))


def hose(points, r=.09, mat="rubber"):
    """A thick hose hanging in curves."""
    return [tube("HOSE", mat, F._soft([tuple(p) for p in points], .8), r, by(16, 10, 6))]


def stakes(x, y, z, L, half, h, mat="yellow"):
    """What keeps a stack in its place: two posts each side, a chain with its tensioner over it."""
    out = []
    for d in (-1, 1):
        u = x + d * L * .30
        for s in (1, -1):
            out += [box("STAKE", mat, (.12, .10, h + .22), (u, y + s * (half + .06), z + (h + .22) / 2), .01), box("STAKE FOOT", "gear", (.26, .22, .02), (u, y + s * (half + .06), z + .01), .004)]
        if not light():
            P = [(u + .10, y - half - .06, z + .12), (u + .10, y - half + .04, z + h + .03), (u + .10, y + half - .04, z + h + .03), (u + .10, y + half + .06, z + .12)]
            out += [G.chain(a, b, .014, "steel") for a, b in zip(P, P[1:])] + [box("TENSIONER", "signal", (.05, .05, .36), (u + .10, y - half + .0, z + h * .55), .01)]
    return out
