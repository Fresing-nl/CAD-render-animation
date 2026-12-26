"""Mobile harbour cranes (task 0891e): the carriage on its many small wheel sets, the beams and pads it stands on, the house that turns, the tower with its
stairs and the cab half way up, the lattice boom with its cylinder and the ropes. A picture of one: there is no load chart here.

Two looks, one line of numbers each (``LOOKS``): a leaning round tower with the cylinder above the boom, and a slim box tower with the cylinder below it.
All places are said for the 124 t class, x from the middle of the ring, and carried over to the other classes (``Crane.X, Y, Z``).
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
from types import SimpleNamespace

import numpy as np

from .. import port_kit as X
from ..kit import FRONT, SIDE, TOP, Model, Part, cross, m3, rbox, revolve
from ..machine_arm import along
from ..port_kit import BOTH, K, drawn, math, near, pick, rounded, tube
from ._kit import Arm, Drive, Legs, Line, Move, Mount, Node, Number, Place, Put, Ram, Rig, Run, Shape, Weight, Body
from . import port_cabs

PAINT, STEEL, MAST, LATTICE, RAILS = "body", "greypaint", "grey", "galv", "galv"
ASKS = ("n", "ring", "wheelbase", "width", "top", "look")


@dataclass(frozen=True)
class Look:
    """What one sees of a make, in metres on the 124 t class."""
    tower: tuple = ((2.25, 6.5), (.20, 17.5), (.15, 29.8))         # the tower's middle line from its foot
    box: bool = False                                              # a welded box; else a round tube
    r: float = .68
    pin: float = 1.70                                              # the boom's pin
    wheel: tuple = (1.77, 31.55)                                   # the rope wheels on top
    ram: tuple = (1.25, 20.3, 10.65, .42)                          # the cylinder's pin on the tower; along the boom, and above its upper side
    knee: tuple = (9.4, 3.0)                                       # the boom's lower side bends here, so deep
    winch: tuple = (-1.7, 8.95)
    cab: tuple = (4.30, -2.66)
    pads: bool = True                                              # beams that swing about upright pins; False = they slide out sideways
    rope: float = 1.29                                             # how far out the ropes run beside the tower
    paint: str = LATTICE                                           # the boom's


TUBE = Look()
BOX = Look(tower=((.45, 5.7), (.60, 17.8), (.85, 29.8)), box=True, r=.80, pin=2.15, wheel=(1.30, 31.45), ram=(3.25, 9.75, 10.2, -.42), winch=(-3.7, 7.6), cab=(3.55, -2.62), pads=False, rope=1.06, paint=PAINT)
LOOKS = {"port_mhc_boom": TUBE, "port_mhc_boom_box": BOX}                                      # by the arm: its tower comes with it
REF = (4.0, 8.0, 17.8, 24.0, 32.8)                                  # the heights everything is said for: ring, house roof, boom's pin, eyes, top


class Crane:
    """Where everything is on this one."""
    def __init__(self, v):
        n = dict(v.n)
        self.n, self.look = n, LOOKS.get(v.look, TUBE)
        self.x0, self.k, self.ky = v.ring[0], n["k"], n["ky"]
        self.zs = (v.ring[2], v.ring[2] + (REF[1] - REF[0]) * n["kz"], n["pin"], n["eye"], v.top)
        self.boom = n["boom"]
        self.half = v.wheelbase / 2 + 1.0                           # half the carriage's length
        self.c = n["core"] / 2                                      # half its middle box

    def X(self, x):
        return self.x0 + x * self.k

    def Y(self, y):
        return y * self.ky

    def Z(self, z):
        i = max(0, min(3, int(np.searchsorted(REF, z)) - 1))
        a, b, p, q = REF[i], REF[i + 1], self.zs[i], self.zs[i + 1]
        return p + (z - a) * (q - p) / (b - a)

    def P(self, x, z):
        return np.array([self.X(x), self.Z(z)])

    @property
    def pin(self):
        return self.X(self.look.pin), self.zs[2]

    @property
    def wheel(self):                                                # x, z, radius
        return self.X(self.look.wheel[0]), self.Z(self.look.wheel[1]), .60 * self.k ** .5

    @property
    def head(self):                                                 # the boom's head wheels: along the boom, above its upper side, radius
        return self.boom, -.25 * self.k, .52 * self.k ** .5

    def raises(self):
        """(from, to) degrees: its largest and its smallest reach."""
        p, r = self.look.pin * self.k, self.head[2]
        return tuple(round(math.degrees(math.acos((self.n[q] - p - r) / self.boom)), 1) for q in ("far", "nigh"))

    def sides(self, s):
        """(half width, depth) of the boom ``s`` metres from its pin."""
        t, (a, d) = s / self.boom, (self.look.knee[0] / 48.0, self.look.knee[1] * self.k)
        w = float(np.interp(t, (0, a, .55, .955, 1), (1.42 * self.ky, 1.25 * self.k, .92 * self.k, .60 * self.k, .60 * self.k)))
        return w, float(np.interp(t, (0, a, .55, .955, 1), (0, d, d * .86, d * .27, d * .22)))


@lru_cache(None)
def _crane(key):
    return Crane(SimpleNamespace(**dict(key)))


def crane(v) -> Crane:
    return _crane(tuple((q, getattr(v, q)) for q in ASKS))


# --------------------------------------------------------------------------------------------- small pieces
def unit(a):
    a = np.asarray(a, float)
    return a / np.linalg.norm(a)


def rod(name, mat, a, b, r, close=10, near_=6, light=3):
    return tube(name, mat, [tuple(a), tuple(b)], r, pick(close, near_, light))


def bar(name, mat, a, b, w, h, up=(0, 1.0, 0), r=0.0):
    """A square bar between two points, ``w`` wide along ``up``."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.linalg.norm(b - a))
    return rbox(name, mat, (L, w, h), (0, 0, 0), r if K.close() else 0, 1 if r else 0).moved(along(b - a, up), (a + b) / 2)


def grate(name, x0, x1, y0, y1, z, t=.05, mat="galv", gap=.085) -> list:
    """A walkway's grating in its frame."""
    if not K.close():
        return [rbox(name, mat, (x1 - x0, y1 - y0, t), ((x0 + x1) / 2, (y0 + y1) / 2, z - t / 2), 0, 0)] if near() else []
    out = [rbox(name, mat, (x1 - x0, .012, t), ((x0 + x1) / 2, y, z - t / 2), 0, 0) for y in (y0 + .006, y1 - .006)] + [rbox(name, mat, (.012, y1 - y0, t), (x, (y0 + y1) / 2, z - t / 2), 0, 0) for x in (x0 + .006, x1 - .006)]
    long = x1 - x0 >= y1 - y0
    a, b, c, d = (y0, y1, x0, x1) if long else (x0, x1, y0, y1)
    for q in np.linspace(a, b, max(3, round((b - a) / gap)) + 1)[1:-1]:
        out.append(rbox(name, mat, (d - c, .008, t * .7) if long else (.008, d - c, t * .7), ((c + d) / 2, q, z - t * .36) if long else (q, (c + d) / 2, z - t * .36), 0, 0))
    out.append(rbox(name, "dark", (x1 - x0 - .02, y1 - y0 - .02, .002), ((x0 + x1) / 2, (y0 + y1) / 2, z - t), 0, 0))
    return out


def bent(name, mat, pts, r, n=8, closed=False, **more):
    """A thin tube along points: mitred where it turns sharply, and each straight run shines as a straight tube (one ring of directions for both runs
    of a corner leans the shine over the whole length of a rail); round a slow bend it runs through."""
    P = np.asarray(pts, float)
    P = P[np.concatenate([[True], np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6])]
    if K.light() or len(P) < 2 or more:
        return tube(name, mat, pts, r, n, closed=closed, **more)
    k, m = len(P), len(P) if closed else len(P) - 1
    d = np.array([unit(P[(i + 1) % k] - P[i]) for i in range(m)])
    a, j = 2 * np.pi * np.arange(n) / n, (np.arange(n) + 1) % n
    u = unit(np.cross((0, 0, 1.0) if abs(d[0][2]) < .9 else (1.0, 0, 0), d[0]))
    rings = []
    for i in range(m):                                                # the way round, carried along without a twist
        if i:
            c = d[i] + d[i - 1]
            u = unit(u - (u @ d[i]) / (1 + d[i] @ d[i - 1]) * c)
        rings.append(np.cos(a)[:, None] * u + np.sin(a)[:, None] * np.cross(d[i], u))
    V, N, T, q = [], [], [], np.arange(n)
    for i in range(m):
        for e, at in ((-1, i), (1, (i + 1) % k)):
            o = (i + e) % m if closed else i + e
            C, S = rings[i], rings[i]
            if 0 <= o < m:                                            # both runs end in the plane half way between them
                w = unit(d[i] + d[o])
                C = C - (C @ w)[:, None] / (d[i] @ w) * d[i]
                if d[i] @ d[o] > .98:
                    S = np.array([unit(x) for x in rings[i] - (rings[i] @ w)[:, None] * w])
            V.append(P[at] + r * C), N.append(S)
        b = 2 * i * n
        T += [np.stack([b + q, b + j, b + n + j], 1), np.stack([b + q, b + n + j, b + n + q], 1)]
    if not closed:
        fan = np.array([(0, x, x + 1) for x in range(1, n - 1)])
        for x, e in ((0, -1), (2 * m - 1, 1)):
            T.append(len(V) * n + (fan if e > 0 else fan[:, ::-1]))
            V.append(V[x]), N.append(np.tile(e * d[0 if e < 0 else -1], (n, 1)))
    return Part(name, mat, np.concatenate(V), np.concatenate(T), np.concatenate(N))


def railing(line, high=1.05, mat=RAILS, gap=1.6, closed=False, r=.021, toe=True) -> list:
    """A railing along points (x, y, z): posts never farther apart than ``gap``, a top and a middle rail, a kick plate at the foot."""
    P = [np.asarray(p, float) for p in line]
    if not near():
        return []
    up, n = np.array([0, 0, high]), pick(8, 5, 3)
    out = [bent("HAND RAIL", mat, [p + up for p in P], r, n, closed=closed), bent("HAND RAIL", mat, [p + up * .52 for p in P], r * .8, pick(6, 4, 3), closed=closed)]
    posts = []
    for a, b in zip(P, P[1:] + (P[:1] if closed else [])):
        m = max(1, math.ceil(float(np.linalg.norm(b - a)) / gap - .05))
        posts += [a + (b - a) * i / m for i in range(m)]
        if toe and K.close() and abs(a[2] - b[2]) < .01:
            out.append(bar("KICK PLATE", mat, a + (0, 0, .055), b + (0, 0, .055), .10, .006, (0, 0, 1.0)))
    for p in posts + ([] if closed else [P[-1]]):
        out.append(bent("HAND RAIL", mat, [p, p + up], r, pick(6, 4, 3)))
    return out


def steps(a, b, y, wide, mat=RAILS, rails=BOTH, gap=.24) -> list:
    """A straight stair in a plane x – z from ``a`` (x, z) down to ``b``, its middle at ``y``: cheeks, treads, hand rails."""
    if not near():
        return [bar("STAIR", mat, (a[0], y, a[1]), (b[0], y, b[1]), wide, .04)]
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = unit(b - a)
    out = [bar("STAIR CHEEK", mat, (a[0], y + s * wide / 2, a[1]), (b[0], y + s * wide / 2, b[1]), .014, .20) for s in BOTH]
    n = max(2, round((a[1] - b[1]) / gap))
    for i in range(1, n):
        p = a + (b - a) * i / n
        out.append(rbox("STAIR TREAD", mat, (.22, wide - .02, .03), (p[0], y, p[1]), 0, 0))
    for s in rails:
        q = lambda p, h: (p[0], y + s * (wide / 2 + .02), p[1] + h)              # noqa: E731
        A, B = a + d * .10, b - d * .10
        out += [rod("HAND RAIL", mat, q(A, h), q(B, h), .019, 8, 5) for h in ((.95, .5) if K.close() else (.95,))]
        out += [rod("HAND RAIL", mat, q(p, 0), q(p, .95), .017, 6, 4) for p in (A, (A + B) / 2, B)]
    return out


def cage_ladder(x, y, z0, z1, way, mat=RAILS, wide=.44, cage=True, off=.16) -> list:
    """A ladder that stands on a wall looking to ``way`` (x, y): two rails, rungs, and hoops with their straps from 2.3 m up."""
    w = np.array([*unit(way), 0.0])
    u = np.array([-w[1], w[0], 0.0])
    p = lambda a, b, z: tuple(np.array([x, y, z]) + u * a + w * b)       # noqa: E731
    if not near():
        return [bar("LADDER", mat, p(0, off, z0), p(0, off, z1), wide, .03, tuple(u))]
    out = [bar("LADDER", mat, p(s * wide / 2, off, z0), p(s * wide / 2, off, z1), .012, .06, tuple(u)) for s in BOTH]
    for z in np.arange(z0 + .15, z1, pick(.30, .60, 1)):
        out.append(rod("LADDER RUNG", mat, p(-wide / 2, off, z), p(wide / 2, off, z), .014, 6, 3))
    for z in np.arange(z0 + .4, z1, 2.4):
        out += [bar("LADDER", mat, p(s * wide / 2, 0, z), p(s * wide / 2, off, z), .012, .05, (0, 0, 1.0)) for s in BOTH]
    if cage:
        a = np.radians(np.linspace(0, 180, pick(9, 5, 3)))
        R = .36
        hoop = lambda t, z: p(R * math.cos(t), off + .05 + 1.95 * R * math.sin(t) ** .8, z)      # noqa: E731
        zs = np.linspace(z0 + 2.3, z1 - .05, max(2, round((z1 - z0 - 2.3) / pick(.9, 1.4, 3)) + 1))
        for z in zs:
            out.append(bent("LADDER CAGE", mat, [p(wide / 2, off, z), *(hoop(t, z) for t in a), p(-wide / 2, off, z)], .016, pick(5, 3, 3)))
        for t in np.radians(pick((20, 55, 90, 125, 160), (35, 90, 145), (90,))):
            out.append(rod("LADDER CAGE", mat, hoop(t, zs[0]), hoop(t, zs[-1]), .013, 4, 3))
    return out


def spiral(x, y, z0, z1, r=.80, start=0.0, end=None, rise=.21, turn=27.0, mat=RAILS, hole=.055) -> list:
    """A winding stair round a post, clockwise going up; ``end`` = the heading of its last step."""
    n = max(4, round((z1 - z0) / rise))
    if end is not None:                                                # so many turns that it comes out right
        full = round((n * turn - ((end - start) % 360)) / 360)
        turn = (full * 360 + (end - start) % 360) / n
    dz = (z1 - z0) / n
    out = [tube("STAIR POST", mat, [(x, y, z0 - .02), (x, y, z1 + .02)], hole, pick(14, 7, 4))]
    if not near():
        return out + [rbox("SPIRAL STAIR", mat, (1.2 * r, 1.2 * r, z1 - z0), (x, y, (z0 + z1) / 2), 0, 0)]
    at = lambda i, q, z=0.0: (x + q * math.cos(math.radians(start + turn * i)), y + q * math.sin(math.radians(start + turn * i)), z0 + dz * i + z)     # noqa: E731
    for i in range(1, n + 1):
        a, b, h = np.array(at(i - .55, r)), np.array(at(i + .55, r)), math.radians(start + turn * i)
        m = np.array([math.cos(h), math.sin(h)])
        t = np.array([-m[1], m[0]])
        c = np.array([x, y])
        o = np.array([c + m * hole + t * .05, a[:2], b[:2], c + m * hole - t * .05])
        z = z0 + dz * i
        if K.close():
            out.append(X.slab("STAIR TREAD", mat, o, TOP, z - .035, z, 0))
        else:
            out.append(X.sheet("STAIR TREAD", mat, o, z=z))
        if i % pick(2, 4, 1) == 0:
            out.append(rod("HAND RAIL", mat, at(i, r, 0), at(i, r, .95), .014, 5, 3))
    g = np.arange(0, n + .01, 1)
    out += [bent("HAND RAIL", mat, [at(i, r, h) for i in g], .019, pick(6, 3, 3)) for h in pick((.95, .50), (.95,), ())]
    return out


def flood(m, name, at, to, size=(.46, .36, .18), arm=None):
    """A floodlight on its ``arm`` (where that ends): a ribbed box with its reflector behind glass, on a bow. Plainer than ``K.work_lamp``: it hangs high up."""
    w, h, d = size
    if K.light():
        return K.work_lamp(m, name, at, to, size=size, kind="work", bow=False)
    with X.level("light"):                                            # (its light, and what glows)
        got = Model([])
        K.work_lamp(got, name, at, to, size=size, kind="work", bow=False)
    face = next(p for p in got.parts if p.lamp)
    t = unit(to)
    R = np.stack([t, unit(np.cross([0, 0, 1.0], t)), np.zeros(3)], 1)
    R[:, 2] = np.cross(R[:, 0], R[:, 1])
    out = [rbox("FLOODLIGHT", "blackpaint", (d, w * .92, h * .90), (-d / 2 - .004, 0, 0), .03, pick(1, 0, 0))]
    o = np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)])
    if K.close():
        out.append(X.slab("FLOODLIGHT", "blackpaint", rounded(o, .03, 2), FRONT, -.03, .02, .004, seg=1, holes=[o * .86]))
        out += [rbox("FLOODLIGHT", "blackpaint", (.05, .012, h * .8), (-d - .035, y, 0), 0, 0) for y in np.linspace(-.38, .38, 6) * w]
        out.append(bent("FLOODLIGHT BOW", "galv", [(-d * .5, -w * .54, 0), (-d * .5, -w * .54, h * .72), (-d * .5, w * .54, h * .72), (-d * .5, w * .54, 0)], .014, 5))
    m.parts += [p.moved(R, at) for p in out] + [face]
    if arm is not None:
        m.parts.append(rod("LAMP ARM", "galv", np.asarray(at) - t * d * .5, arm, .025, 7, 4))
    m.lamps += got.lamps


def sheave(name, x, y, z, r, w, mat="galv", holes=True) -> list:
    """A rope wheel about y with its groove, a bright rim, and round openings one sees as dark spots."""
    n = pick(28, 12, 6)
    g = [(r * .20, -w / 2), (r * .84, -w * .30), (r * .86, -w / 2), (r * 1.05, -w / 2), (r * .97, 0), (r * 1.05, w / 2), (r * .86, w / 2), (r * .84, w * .30), (r * .20, w / 2)] if K.close() else [(r * .20, -w / 2), (r * 1.05, -w / 2), (r * .97, 0), (r * 1.05, w / 2), (r * .20, w / 2)] if near() else [(0, -w / 2), (r, -w / 2), (r, w / 2), (0, w / 2)]
    out = [X.turned(name, mat, g, n).moved(t=(x, y, z))]
    if K.close() and holes:
        for a in np.radians(np.arange(6) * 60 + 15):
            for s in BOTH:
                out.append(X.turned(name + " HOLE", "dark", [(0, 0), (r * .15, 0), (r * .15, .003), (0, .003)], 8).moved(t=(x + r * .53 * math.cos(a), y + s * w * .385 - (.003 if s < 0 else 0), z + r * .53 * math.sin(a))))
    return out


def pack(name, x, y, z, r, d, s) -> list:
    """Rope wheels side by side on one axle: two that carry the ropes, close by a slimmer one at each side."""
    if not near():
        return []
    out = [q for e in BOTH for q in sheave(name, x, y + e * d, z, r, 1.7 * d, holes=False)]
    for e in BOTH if K.close() else ():
        out += sheave(name, x, y + e * d * 2.75, z, r, 1.5 * d, holes=e == s)
    return out


# --------------------------------------------------------------------------------------------- the carriage
SPLIT = 2.2 / 3.0                                                  # the wheel sets' middle as a share of half the width


def slots(v) -> list:
    """x of the wheel sets: evenly along the carriage; with fewer than it has places for, those under the beams' middles are empty."""
    n = dict(v.n)
    k, m = int(n["slots"]), int(n["sets"]) // 2
    leave = {0: (), 1: (3,), 2: (3, k - 4)}[k - m]
    return [-round(v.wheelbase * i / (k - 1), 3) for i in range(k) if i not in leave]


def track(v) -> float:
    return round(v.width / 2 - .735, 3)


def rows(v):
    return [(x, track(v), True, True, i in (1, len(slots(v)) - 2), False) for i, x in enumerate(slots(v))]


@drawn
def carriage(v):
    c = crane(v)
    m, out = Model([]), []
    H, C, S, x0 = c.half, c.c, c.n["spine"] / 2, c.x0
    zb, ze, zt = 1.72, c.n["end"], v.ring[2] - .16
    A = lambda x: x0 + x                                              # noqa: E731
    for s in BOTH:                                                    # the long box beam, to the front and to the rear
        top = [(A(s * (C - .3)), zt - .05), (A(s * (C + .35 * (H - C))), zt - .10 - (zt - ze) * .28), (A(s * H), ze)]
        low = [(A(s * (C - .3)), zb), (A(s * (H - .5)), zb), (A(s * H), zb + .16)]
        q = X.box("CARRIAGE", top if s > 0 else top[::-1], low if s > 0 else low[::-1], 2 * S, mat=STEEL, plate=.03, lip=.03, t=.02, ends=False)
        out += q
        e = A(s * (H - .02))
        out += [rbox("CARRIAGE END", STEEL, (.04, 2 * S - .06, ze - zb - .20), (e - s * .12, 0, (ze + zb) / 2 + .06), 0, 0)]
        if near():
            out += [rbox("CARRIAGE HOLE", "dark", (.01, S * .62, .42), (e - s * .095, q * S * .46, (ze + zb) / 2 + .10), 0, 0) for q in BOTH]
            out += [X.turned("TOW EYE", STEEL, [(.055, -.03), (.12, -.03), (.12, .03), (.055, .03)], pick(18, 8, 5)).moved(t=(A(s * (H + .03)), q * S * .70, zb + .30)) for q in BOTH]
            for f in (.42, .80):                                      # lifting eyes on top
                xx = C + f * (H - C)
                zz = float(np.interp(xx, [C, C + .35 * (H - C), H], [zt - .05, zt - .10 - (zt - ze) * .28, ze]))
                out += [X.turned("LIFTING EYE", STEEL, [(.045, -.02), (.10, -.02), (.10, .02), (.045, .02)], pick(12, 6, 5)).moved(t=(A(s * xx), q * S * .82, zz + .07)) for q in BOTH]
        if K.close():
            for f in (.28, .52, .76):                                 # the ribs' welds and inspection covers on its sides
                xx = A(s * (C + f * (H - C)))
                out += [rbox("WELD", STEEL, (.016, .008, ze - zb - .1), (xx, q * (S - .028), (ze + zb) / 2 - .02), 0, 0) for q in BOTH]
            out += [X.slab("COVER", STEEL, rounded([(-.22, -.16), (.22, -.16), (.22, .16), (-.22, .16)], .08, 6), SIDE, q * (S - .03) - .008, q * (S - .03) + .008, 0).moved(t=(A(s * (C + .64 * (H - C))), 0, (ze + zb) / 2)) for q in BOTH]
    o = [(-C, -C + .5), (-C + .5, -C), (C - .5, -C), (C, -C + .5), (C, C - .5), (C - .5, C), (-C + .5, C), (-C, C - .5)]
    o = [(A(a), b) for a, b in o]
    out += [X.slab("CENTRE BOX", STEEL, o, TOP, zb + .42, zt - .03, .02, seg=1), X.slab("CENTRE BOX PLATE", STEEL, [(x0 + (a - x0) * 1.02, b * 1.02) for a, b in o], TOP, zt - .03, zt + .02, .006 if K.close() else 0, seg=1),
            X.slab("CENTRE BOX PLATE", STEEL, [(x0 + (a - x0) * 1.02, b * 1.02) for a, b in o], TOP, zb + .38, zb + .42, 0), rbox("CENTRE BOX", STEEL, (C * 1.5, 2 * S + .3, .42), (x0, 0, zb + .21), 0, 0)]
    r = c.n["ringr"]                                                  # the ring's seat with its bolts
    n = pick(72, 28, 10)
    out.append(revolve("RING SEAT", "grey", [(0, zt), (r + .22, zt), (r + .06, zt + .10), (r + .06, zt + .14), (0, zt + .14)], n, "z").moved(t=(x0, 0, 0)))
    if K.close():
        for a in np.radians(np.arange(0, 360, 12)):
            q = np.array([x0 + (r + .15) * math.cos(a), (r + .15) * math.sin(a), zt + .035])
            out.append(tube("BOLT", "zinc", [q, q + (.012 * math.cos(a), .012 * math.sin(a), .045)], .030, 6))
    if not c.look.pads:
        out += cross_boxes(v, c)
    for sx in BOTH if c.look.pads else ():                            # what holds the beams' pins at the four corners
        for sy in BOTH:
            hx, hy = A(sx * C), sy * C
            for z in (zb + .47, zt - .08) if near() else ():
                e = [(hx - sx * .75, hy - sy * .15), (hx - sx * .15, hy - sy * .75), (hx + sx * .24, hy - sy * .16), (hx + sx * .24, hy + sy * .24), (hx - sx * .16, hy + sy * .24)]
                out.append(X.slab("BEAM EYE", STEEL, K._ccw(np.array(e)), TOP, z, z + .06, .008 if K.close() else 0, seg=1))
            out.append(tube("BEAM PIN", "castiron", [(hx, hy, zb + .42), (hx, hy, zt + .06)], .105, pick(18, 8, 4)))
    if near():
        out += pots(v, c, S, zb)
    out += front_end(m, v, c, S, zb, ze)
    m.parts += X.flat(out)
    m.boxes = [((2 * H, 2 * S, 1.2), (x0, 0, 2.35)), ((2 * H - 1.0, v.width, .85), (x0, 0, .43)), ((2 * C, 2 * C, 1.6), (x0, 0, 2.9))]
    return m


def pots(v, c, S, zb) -> list:
    """The arms beside the box beam that carry the wheel sets, each with its turntable's housing."""
    out, y = [], track(v)
    for x in slots(v):
        for s in BOTH:
            o = [(s * (S - .06), zb - .02), (s * (S - .06), zb + .44), (s * (S + .45), zb + .30), (s * (y + .20), zb + .10), (s * (y + .30), zb - .02)]
            out.append(X.slab("WHEEL ARM", STEEL, K._ccw(np.array(o)), FRONT, x - .17, x + .17, .012 if K.close() else 0, seg=1))
            out.append(X.slab("WHEEL ARM PLATE", STEEL, K._ccw(np.array([(x - .42, s * (S + .02)), (x + .42, s * (S + .02)), (x + .36, s * (y - .1)), (x + .30, s * (y + .34)), (x - .30, s * (y + .34)), (x - .36, s * (y - .1))])), TOP, zb - .045, zb - .015, .006 if K.close() else 0, seg=1))
            out.append(revolve("WHEEL HOUSING", STEEL, [(0, zb - .27), (.27, zb - .27), (.30, zb - .24), (.30, zb - .10), (.36, zb - .10), (.36, zb - .040), (0, zb - .040)] if K.close() else [(0, zb - .27), (.30, zb - .27), (.36, zb - .040), (0, zb - .040)], pick(14, 8, 6), "z").moved(t=(x, s * y, 0)))
            if K.close():
                for a in np.radians(np.arange(22.5, 360, 72)):
                    q = (x + .33 * math.cos(a), s * y + .33 * math.sin(a))
                    out.append(tube("BOLT", "zinc", [(*q, zb - .125), (*q, zb - .09)], .024, 5))
                out.append(tube("HOSE", "hose", [(x + .24, s * (S + .02), zb + .20), (x + .24, s * (S + .5), zb + .16), (x + .24, s * (y - .02), zb + .05), (x + .19, s * (y + .14), zb + .02), (x + .05, s * (y + .24), zb + .10)], .017, 6))
    n = dict(v.n)
    for x in {round(-v.wheelbase * i / (n["slots"] - 1), 3) for i in range(int(n["slots"]))} - {round(x, 3) for x in slots(v)}:
        for s in BOTH:                                                # where no wheels are: a cupboard with the valves, an oil tank
            out.append(rbox("VALVE CUPBOARD", "grey", (.95, .42, .62), (x, s * (S + .20), zb + .16), .02, pick(1, 0, 0)))
            out += [rbox("DOOR GAP", "dark", (.008, .006, .50), (x + .10, s * (S + .411), zb + .16), 0, 0), rbox("HANDLE", "zinc", (.03, .03, .11), (x + .20, s * (S + .42), zb + .18), 0, 0)]
    if K.close():                                                     # the pipes along the beam
        for s in BOTH:
            for k in range(3):
                out += X.pipe([(c.x0 - c.half + .5, s * (S + .04), zb + .55 + .05 * k), (c.x0 - c.c - .25, s * (S + .04), zb + .55 + .05 * k)], .016, .05, "galv", nuts=False)
                out += X.pipe([(c.x0 + c.c + .25, s * (S + .04), zb + .55 + .05 * k), (c.x0 + c.half - .5, s * (S + .04), zb + .55 + .05 * k)], .016, .05, "galv", nuts=False)
    return out


DRUM = 1.22                                                           # the shore cable's drum


def front_end(m, v, c, S, zb, ze) -> list:
    """At the front the stair up from the quay with its landing, at the rear the cable's drum, amber lamps at both ends."""
    x1, out = c.x0 + c.half, []
    if not near():
        return steps((x1 + .15, ze + .28), (x1 + 1.35, .42), S * .30, .75) + [X.turned("CABLE DRUM", "castiron", [(0, -.25), (DRUM, -.25), (DRUM, .25), (0, .25)], 8).moved(t=(c.x0 - c.half + .1, -.10, ze + .85))]
    zp, yp, w = ze + .28, S * .30, .75
    xa = x1 - 2.4                                                     # the landing on top of the beam
    out += grate("LANDING", xa, x1 + .15, yp - w / 2, yp + w / 2, zp, mat=RAILS)
    out += [bar("LANDING FOOT", RAILS, (x, yp + s * (w / 2 - .04), ze - .06 + (x1 - x) * .06), (x, yp + s * (w / 2 - .04), zp - .04), .05, .05) for x in (xa + .1, x1 - .1) for s in BOTH]
    out += steps((x1 + .15, zp), (x1 + 1.35, .42), yp, w)
    out += railing([(xa, yp + w / 2, zp), (x1 + .12, yp + w / 2, zp)], toe=False) + railing([(xa, yp - w / 2, zp), (x1 + .12, yp - w / 2, zp)], toe=False)
    xr = c.x0 - c.half
    z, r = ze + .85, DRUM                                              # the drum of the shore cable stands on the rear end
    n = pick(36, 20, 6)
    y0 = -.10
    for s in BOTH:
        ring = [(xr + .1 + r * math.cos(a), y0 + s * .30, z + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
        out.append(bent("CABLE DRUM", RAILS, ring, .024, pick(8, 6, 3), closed=True))
        for a in np.linspace(0, 2 * math.pi, pick(20, 10, 4), endpoint=False):
            out.append(rod("CABLE DRUM", RAILS, (xr + .1 + .16 * math.cos(a), y0 + s * .12, z + .16 * math.sin(a)), (xr + .1 + r * math.cos(a), y0 + s * .30, z + r * math.sin(a)), .014, 6, 3))
    out += [X.turned("CABLE DRUM", "castiron", [(0, -.36), (.16, -.36), (.16, .36), (0, .36)], pick(20, 10, 6)).moved(t=(xr + .1, y0, z)), X.turned("SHORE CABLE", "hose", [(.50, -.17), (.86, -.23), (.86, .23), (.50, .17)], pick(40, 18, 6)).moved(t=(xr + .1, y0, z)),
            bar("DRUM FOOT", STEEL, (xr + .45, y0 + .42, ze - .05), (xr + .1, y0 + .42, z), .05, .16), bar("DRUM FOOT", STEEL, (xr + .45, y0 - .42, ze - .05), (xr + .1, y0 - .42, z), .05, .16),
            rod("CABLE DRUM", "castiron", (xr + .1, y0 - .46, z), (xr + .1, y0 + .46, z), .05)]
    for e, s in ((x1 - .16, -1), (xr + .7, 1)):                      # beacons on short posts
        out += [rod("LAMP POST", STEEL, (e, s * (S - .15), ze - .03), (e, s * (S - .15), ze + .22), .022), revolve("BEACON", "reflex_amber", [(0, .30), (.045, .29), (.055, .22), (.055, .20), (0, .20)], pick(14, 7, 4), "z").moved(t=(e, s * (S - .15), ze))]
    return out


# --------------------------------------------------------------------------------------------- the wheel sets
def _tyre(r, w, full):
    a = r * .58
    p = [(r * .60, -w * .41), (r * .82, -w * .5), (r, -w * .38)]
    ribs = [(r, -w * .16), (r - .018, -w * .12), (r, -w * .08)] if full else []
    q = p + ribs if K.close() else [(a, -w * .40), (r * .82, -w * .5), (r, -w * .38)] if near() else [(a, -w * .5), (r, -w * .45)]
    return q + [(x, -y) for x, y in q[::-1]]


def wheel_set(v):
    """Four tyres on one axle, two on each side of the fork; 0 = the axle's middle, the outer side is +y."""
    r, w, out = v.tyre_r, v.tyre_w, []
    n = pick(22, 12, 8)
    if not near():
        return [X.turned("TYRE", "rubber", [(0, -w * 1.12), (r, -w * 1.12), (r, w * 1.12), (0, w * 1.12)], n).moved(t=(0, s * w * 1.55, 0)) for s in BOTH]
    for s in BOTH:
        for y, outer in ((.95 * w, False), (2.12 * w, True)):
            out.append(X.turned("TYRE", "rubber", _tyre(r, w, outer) if outer else [(r * .58, -w * .40), (r * .84, -w * .5), (r, -w * .38), (r, w * .38), (r * .84, w * .5), (r * .58, w * .40)], n if outer else pick(12, 8, 8)).moved(t=(0, s * y, 0)))
        yo = s * 2.12 * w
        rim = [(.0, -.03), (r * .30, -.03), (r * .36, -.005), (r * .47, -.01), (r * .52, w * .36), (r * .59, w * .40)] if K.close() else [(0, -.015), (r * .46, -.015), (r * .52, w * .36), (r * .59, w * .40)]
        out.append(X.turned("RIM", "wheelpaint", [(a, b) for a, b in rim] if s > 0 else [(a, -b) for a, b in rim[::-1]], pick(20, 14, 6)).moved(t=(0, yo, 0)))
        e = [(0, -w * .3), (r * .60, -w * .3)] if s > 0 else [(r * .60, w * .3), (0, w * .3)]                   # the inner wheel's disc, looking at the fork
        out.append(X.turned("RIM", "wheelpaint", e, pick(14, 14, 6)).moved(t=(0, s * .95 * w, 0)))
        out.append(X.turned("HUB", "castiron", [(0, 0), (.062, 0), (.052, .07), (0, .08)] if s > 0 else [(0, -.08), (.052, -.07), (.062, 0), (0, 0)], pick(12, 6, 5)).moved(t=(0, yo - s * .03, 0)))
        if K.close():
            for a in np.radians(np.arange(6) * 60):
                out.append(tube("WHEEL NUT", "zinc", [(r * .22 * math.cos(a), yo - s * .035, r * .22 * math.sin(a)), (r * .22 * math.cos(a), yo + s * .005, r * .22 * math.sin(a))], .017, 5))
    return out


def fork(v):
    """What holds a wheel set and turns with it: the turntable, the swan neck, the arm that swings with the axle, its spring cylinder. 0 = the axle's middle."""
    h, r = v.high, v.r                                                # the turntable's upper side above the axle, the tyre's radius
    out, t = [], .10
    if not near():
        return [bar("WHEEL FORK", STEEL, (.2, 0, h - .1), (.4, 0, .1), .2, .16)]
    if not K.close():
        return [revolve("TURNTABLE", "castiron", [(0, h - .07), (.29, h - .07), (.29, h), (0, h)], 8, "z"), X.slab("SWAN NECK", STEEL, [(-.30, h - .20), (.24, h - .26), (.44, .10), (.62, .02), (.68, .20), (.46, h - .06), (-.30, h - .06)], SIDE, -t, t, 0),
                X.slab("AXLE ARM", STEEL, [(-.09, -.09), (.10, -.10), (.60, .02), (.58, .18), (.44, .20), (.10, .10), (-.09, .10)], SIDE, -t * .9, t * .9, 0, angle=10), tube("SPRING CYLINDER", "castiron", [(.06, 0, h - .22), (.05, 0, .05)], .055, 5)]
    neck = rounded([(-.30, h - .20), (.24, h - .28), (.44, .16), (.42, .02), (.62, .02), (.68, .20), (.50, h - .10), (.34, h - .06), (-.30, h - .06)], [.04, .10, .05, .08, .08, .06, .16, .1, .03], 2)
    arm = rounded([(-.09, -.09), (.10, -.10), (.44, -.02), (.60, .02), (.58, .18), (.44, .20), (.16, .10), (.04, .16), (-.09, .10)], [.05, 0, 0, .08, .06, .06, .05, .04, .05], 2)
    out += [revolve("TURNTABLE", "castiron", [(0, h - .07), (.29, h - .07), (.29, h - .01), (.24, h), (0, h)], pick(24, 10, 6), "z"),
            X.slab("SWAN NECK", STEEL, neck, SIDE, -t, t, .02, seg=1), X.slab("AXLE ARM", STEEL, arm, SIDE, -t * .9, t * .9, .02, seg=1),
            tube("AXLE ARM PIN", "castiron", [(.53, -t - .03, .09), (.53, t + .03, .09)], .075, pick(16, 8, 4)),
            tube("SPRING CYLINDER", "castiron", [(.06, 0, h - .22), (.05, 0, .36)], .062, pick(14, 7, 4)), tube("SPRING ROD", "chrome", [(.05, 0, .38), (.045, 0, .10)], .040, pick(12, 6, 3)),
            tube("STEERING CYLINDER", "castiron", [(-.36, .06, h - .13), (-.10, .20, h - .13)], .045, pick(12, 6, 3))]
    return out


def cross_pipe(v):
    """The oil's way across to one row of wheels, under the carriage's box beam."""
    y = min(v.track, .72)
    return Model([tube("CROSS TUBE", STEEL, [(0, -y, 1.265), (0, y, 1.265)], .05, v.pick(10, 6, 3))])


# --------------------------------------------------------------------------------------------- beams and pads
def feet(v):
    """(half the foot's square, the beam's length from pin to foot, degrees it swings in)."""
    n = dict(v.n)
    c, f = n["core"] / 2, n["foot"] / 2
    L = math.hypot(f - c, f - c)
    least = v.width / 2 + .14 + n["padw"] / 2
    return f, L, 45.0 - math.degrees(math.asin(min(.7, (least - c) / L)))


OUT, DOWN = Move("out", "Support beams swung out", 0.0, 100.0, "%", 5.0, 100.0), Move("legs", "Feet down", 0.0, 100.0, "%", 5.0, 100.0)
UP = .62                                                            # metres the pads hang clear


def leg_rig(v, base):
    c = crane(v)
    if not c.look.pads:
        return slide_rig(v, base, c)
    f, L, swing = feet(v)
    n, zt = c.n, v.ring[2] - .16
    nodes, puts = [], []
    ztip = zt - .75 * (L / 5.94) ** .5
    for a, sx in (("f", 1), ("r", -1)):
        for b, sy in (("l", 1), ("r", -1)):
            i, hx, hy = a + b, c.x0 + sx * c.c, sy * c.c
            tip = (c.x0 + sx * f, sy * f)
            back = lambda p, at, q=sx * sy: -q * (1 - p["out"] / 100) * swing              # noqa: E731
            nodes += [Node("beam_" + i, f"Support beam, {SIDES[a]} {SIDES[b]}", base, (hx, hy, zt), "z", back),
                      Node("foot_" + i, f"Foot kept straight, {SIDES[a]} {SIDES[b]}", "beam_" + i, (*tip, zt), "z", lambda p, at, back=back: -back(p, at)),
                      Node("pad_" + i, f"Foot, {SIDES[a]} {SIDES[b]}", "foot_" + i, (*tip, 0.0), "slide", lambda p, at: (1 - p["legs"] / 100) * UP, (0, 0, 1.0))]
            q = math.radians(45)
            R = np.array([[math.cos(q) * sx, -math.sin(q) * sx * 1, 0], [math.sin(q) * sy, math.cos(q) * sy, 0], [0, 0, 1.0]])
            R[:, 1] = np.cross(R[:, 2], R[:, 0])
            puts += [Put("port_mhc_beam", {"long": round(L, 3), "high": round(zt - 1.72, 3), "drop": round(zt - ztip, 3), "wide": round(1.08 * L / 5.94, 3)}, "beam_" + i, (hx, hy, zt), "leg", (1, 1), tuple(R.ravel().tolist())),
                     Put("port_mhc_pad", {"long": n["padl"], "wide": n["padw"], "high": round(ztip - .55, 3)}, "pad_" + i, (*tip, 0.0), "leg", (sx, sy))]
    return Rig([OUT, DOWN], nodes, puts + forks(v), marks=outermost(v, c, base))


def outermost(v, c, base) -> list:
    """What counts for the size over all: the pads' corners, the stair in front, the cable's drum behind."""
    f, n = c.n["foot"] / 2, c.n
    out = [(f"pad_{a}{b}", (c.x0 + sx * f + p * n["padl"] / 2, sy * f + q * n["padw"] / 2, 0.0)) for a, sx in (("f", 1), ("r", -1)) for b, sy in (("l", 1), ("r", -1)) for p in BOTH for q in BOTH]
    return out + [(base, (c.x0 + c.half + 1.5, 0.0, .4)), (base, (c.x0 - c.half + .1 - DRUM - .03, 0.0, n["end"] + .85))]


def forks(v) -> list:
    puts = []
    zf = round(1.72 - .27 - .985 * v.tyre_r, 3)                       # a wheel set's turntable above its axle
    xs = slots(v)
    for k, x in enumerate(xs):
        mark = "f" if k == 0 else "r" if k == len(xs) - 1 else str(k + 1)
        for s in BOTH:
            puts.append(Put("port_mhc_fork", {"high": zf, "r": v.tyre_r}, f"wheel_{mark}{'l' if s > 0 else 'r'}", (x, s * track(v), round(.985 * v.tyre_r, 4)), "axle", (1, s)))
    return puts


SIDES = {"f": "front", "r": "right", "l": "left"}


@drawn
def beam(v):
    """One support beam along x from its pin at 0 (z = 0: the carriage's upper side) to its foot's sleeve."""
    L, H, d, w = v.long, v.high, v.drop, v.wide
    r = .175
    low0, tip = -H + .52, -d - .72
    top = [(-.12, -.10), (L * .36, -.12), (L - r + .05, -d)]
    low = [(-.12, low0), (L * .36, low0 + .04), (L - r + .05, tip)]
    out = []
    ws = lambda x: float(np.interp(x, (-.12, L * .36, L), (w, w, w * .58)))      # noqa: E731
    # two halves: the wide root, then the part that gets narrower
    out += X.box("BEAM", top[:2], low[:2], w, mat=STEEL, plate=.03, lip=.025, t=.02)
    out += _taper(top[1:], low[1:], ws)
    if near():
        out += [X.slab("BEAM RIB", STEEL, [(L * .36 - .02, -w / 2 - .012), (L * .36 + .02, -w / 2 - .012), (L * .36 + .02, w / 2 + .012), (L * .36 - .02, w / 2 + .012)], TOP, low0 + .02, -.09, 0)]
        for z in (-.125, low0 + .045):                                # the eyes at the pin, between the carriage's
            out.append(X.slab("BEAM EYE", STEEL, rounded([(-.24, -.24), (.5, -w / 2 + .05), (.5, w / 2 - .05), (-.24, .24)], [.2, .02, .02, .2], pick(5, 2, 1)), TOP, z - .025, z + .03, 0))
    z0, z1 = tip - .22, -d + .20
    out.append(revolve("FOOT SLEEVE", STEEL, [(0, z0), (r, z0), (r, z0 + .12), (r - .02, z0 + .13), (r - .02, z1 - .05), (r - .05, z1), (0, z1)], pick(32, 14, 6), "z").moved(t=(L, 0, 0)))
    if K.close():
        out += X.pipe([(L * .45, ws(L * .45) / 2 + .03, -.30), (L * .9, ws(L * .9) / 2 + .03, -d - .05), (L * .97, r + .02, -d - .02), (L, r + .01, -d - .15)], .016, .08, "hose", nuts=False)
        out += [X.turned("LIFTING EYE", STEEL, [(.04, -.02), (.09, -.02), (.09, .02), (.04, .02)], 14).moved(t=(L * .6, q * .14, float(np.interp(L * .6, [L * .36, L - r], [-.12, -d])) + .06)) for q in BOTH]
        out += [X.stripes("STRIPES", [(-.10, -.24), (.10, -.24), (.10, .24), (-.10, .24)], K.plane((L + r * .93, 0, (z0 + z1) / 2 - .1), (0, 1.0, 0), (0, 0, 1.0)), .09, 1.0, ("signal", "black"), .002)]
    return Model(X.flat(out), boxes=[((L, w * .8, H * .5), (L / 2, 0, -.45 - d * .4))])


def _taper(top, low, ws) -> list:
    """A box that gets narrower towards its end, its four plates."""
    (a, za), (b, zb) = top
    (c, zc), (d, zd) = low
    V = np.array([(a, -ws(a) / 2, za), (b, -ws(b) / 2, zb), (b, ws(b) / 2, zb), (a, ws(a) / 2, za), (c, -ws(c) / 2, zc), (d, -ws(d) / 2, zd), (d, ws(d) / 2, zd), (c, ws(c) / 2, zc)])
    F = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (2, 6, 7, 3), (1, 5, 6, 2), (3, 7, 4, 0)]
    T = [t for f in F for t in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))]
    from ..kit import part
    out = [part("BEAM", STEEL, V, np.array(T), 20)]
    if K.close():
        for s in BOTH:                                                # the plates' edges stand over the sides
            for (p, zp), (q, zq), e in ((*top, .012), (*low, -.012)):
                out.append(bar("BEAM PLATE", STEEL, (p, s * (ws(p) / 2 + .004), zp - e), (q, s * (ws(q) / 2 + .004), zq - e), .03, .026))
    return out


@drawn
def pad(v):
    """A foot: the hipped plate on the ground, its middle at 0, the rod going up ``high`` into the sleeve."""
    L, W, h = v.long / 2, v.wide / 2, v.high
    t, e = .50 * min(1.0, W / .7), .07
    m = min(.62, L * .25)
    out = []
    V = [(-L, 0), (L, 0), (L, e), (m, t), (-m, t), (-L, e)]
    out.append(X.slab("FOOT PLATE", STEEL, np.array(V), SIDE, -W, W, .012 if K.close() else 0, seg=1))
    out.append(revolve("FOOT CUP", STEEL, [(0, t - .01), (.30, t - .01), (.30, t + .05), (.20, t + .10), (0, t + .10)], pick(24, 12, 6), "z"))
    out.append(tube("FOOT ROD", "chrome", [(0, 0, t + .05), (0, 0, h)], .115, pick(28, 12, 5)))
    if near():
        for x, y in ((-L * .55, W * .5), (-L * .55, -W * .5), (L * .55, W * .5), (L * .55, -W * .5)):
            z = e + (t - e) * (L - abs(x)) / (L - m)
            out.append(bent("LIFTING BOW", STEEL, [(x, y - .12, z - .03), (x, y - .12, z + .12), (x, y - .08, z + .16), (x, y + .08, z + .16), (x, y + .12, z + .12), (x, y + .12, z - .03)], .018, pick(8, 4, 3)))
        for s in BOTH:
            out.append(X.slab("FOOT EAR", STEEL, rounded([(-.16, t - .02), (.16, t - .02), (.08, t + .26), (-.08, t + .26)], [.01, .01, .07, .07], pick(4, 1, 1)), SIDE, *sorted((s * W * .62, s * (W * .62 + .04))), 0))
        if K.close():
            for s in BOTH:                                            # ribs under the sloping plate show as welds
                out += [bar("WELD", STEEL, (s * m, y, t + .002), (s * (L - .03), y, e + .004), .02, .012) for y in (-W * .8, 0, W * .8)]
    return Model(X.flat(out), boxes=[((2 * L, 2 * W, t * .8), (0, 0, t * .4))])


# --------------------------------------------------------------------------------------------- the house
@drawn
def house(v):
    """What turns on the ring: frame, deck, the two long covers with the machines in them, the roof with its walkways."""
    c = crane(v)
    m = Model([])
    m.parts += X.flat(box_house(m, v, c) if c.look.box else frame(v, c) + covers(m, v, c) + deck(m, v, c))
    Xc, Z = c.X, c.Z
    m.boxes = [((9.0 * c.k, 6.6 * c.ky, Z(8.0) - Z(4.6)), (Xc(-1.6), 0, (Z(8.0) + Z(4.6)) / 2))]
    return m


@drawn
def tower(v):
    """The tower with its top and what holds it back, 0 = as the house."""
    c = crane(v)
    m = Model([])
    m.parts += X.flat(tower_box(m, v, c) if c.look.box else tower_round(m, v, c) + head(m, v, c) + stays(v, c))
    m.boxes = [((1.4 * c.k, 1.4 * c.k, c.Z(32.2) - c.Z(7.0)), (c.X(.9), 0, (c.Z(32.2) + c.Z(7)) / 2))]
    return m


@drawn
def stairs(v):
    """The way up: the winding stair, the cab's platform, the ladder to the top."""
    c = crane(v)
    return X.flat(balcony(v, c) if c.look.box else climb(None, v, c))


def frame(v, c) -> list:
    Xc, Y, Z = c.X, c.Y, c.Z
    r = c.n["ringr"]
    out = [revolve("RING", "greased", [(0, v.ring[2] - .02), (r, v.ring[2] - .02), (r, v.ring[2] + .08), (r - .06, v.ring[2] + .10), (r - .06, v.ring[2] + .20), (0, v.ring[2] + .20)], pick(72, 28, 10), "z").moved(t=(c.x0, 0, 0)),
           revolve("RING NECK", "grey", [(0, v.ring[2] + .20), (r - .02, v.ring[2] + .20), (r - .12, v.ring[2] + .30), (r - .12, Z(4.95)), (0, Z(4.95))], pick(64, 24, 10), "z").moved(t=(c.x0, 0, 0))]
    P = lambda *q: [tuple(c.P(*p)) for p in q]                        # noqa: E731
    out += X.box("MACHINE FRAME", P((-6.6, 5.62), (4.1, 5.62)), P((-6.6, 5.0), (-4.7, 4.55), (2.2, 4.55), (4.1, 5.25)), Y(3.1), mat=STEEL, plate=.03, lip=.03, t=.02)
    for s in BOTH:                                                    # the deck's sloping underside to both sides
        yz = [(s * Y(1.5), Z(4.75)), (s * Y(3.28), Z(5.38)), (s * Y(3.28), Z(5.70)), (s * Y(1.5), Z(5.70))]
        out.append(X.prism_x("DECK EDGE", "white", yz if s > 0 else yz[::-1], Xc(-5.28), Xc(3.35)))
        yz = [(s * Y(1.52), Z(4.80)), (s * Y(3.24), Z(5.40)), (s * Y(3.24), Z(5.68)), (s * Y(1.52), Z(5.68))]
        out.append(X.prism_x("DECK EDGE", STEEL, yz if s > 0 else yz[::-1], Xc(3.35), Xc(3.75)))
        if near():
            out += [bar("DECK RIB", STEEL, (Xc(x), s * Y(1.6), Z(4.72)), (Xc(x), s * Y(3.2), Z(5.33)), .03, .10, (1.0, 0, 0)) for x in (-4.4, -3.0, -1.6, -.2, 1.2, 2.6)]
    out.append(rbox("DECK", "grey", (Xc(3.75) - Xc(-5.28), Y(6.5), .04), ((Xc(3.75) + Xc(-5.28)) / 2, 0, Z(5.70) + .01), 0, 0))
    return out


COVER = ((-5.24, -.62), (-5.24, 3.62))                               # from x, to x: right, left


def covers(m, v, c) -> list:
    """The long covers beside the tower: a rounded upper edge, doors, a small window, slats before the engine; the left one goes on to the front."""
    Xc, Y, Z, out = c.X, c.Y, c.Z, []
    z0, z1 = Z(5.74), Z(8.02)
    y0, y1 = Y(1.36), Y(3.30)
    H = z1 - z0
    zl = z0 + H * .36                                                 # the line where the white ends
    n = pick(9, 4, 1)
    for s, (a, b) in zip((-1, 1), COVER):
        rear = Xc(a), Xc(-.62)
        o = lambda g=0.0: [(s * (y0 - g), z0 - g), (s * (y1 + g), z0 - g), (s * (y1 + g), z1 - .34 * c.k), (s * (y1 - .5 * c.k), z1 + g), (s * (y0 - g), z1 + g)]      # noqa: E731
        R = [0, 0, .34 * c.k, .42 * c.k, .05]

        def shell(name, mat, zlo, zhi, x0, x1, g=0.0, r=.02):
            q = cross(K._ccw(np.asarray(rounded(o(g), R, n)))) ^ m3.CrossSection([[(-9, zlo), (9, zlo), (9, zhi), (-9, zhi)]])
            p = max(q.to_polygons(), key=len)
            return X.slab(name, mat, np.asarray(p), FRONT, x0, x1, r if K.close() else 0, seg=1)
        out += [shell("COVER", PAINT, zl + .05, 99, *rear), shell("COVER", "white", 0, zl - .05, *rear), shell("COVER LINE", STEEL, zl - .055, zl + .055, rear[0] + .015, rear[1] - .015, -.012)]
        out.append(shell("COVER END", "blackpaint", 0, 99, rear[1] - .005, rear[1] + .30, .012))
        ys = s * (y1 + .001)
        if near():
            if s < 0:                                                 # the small window
                w = K.plane(((rear[0] + rear[1]) / 2 - .5 * c.k, ys, z0 + H * .62), (1.0, 0, 0), (0, 0, 1.0))
                q = rounded([(-.42, -.17), (.42, -.17), (.42, .17), (-.42, .17)], .10, pick(5, 2, 1))
                out += [K.laid(X.slab("WINDOW FRAME", "seal", K.grown(np.asarray(q), .035), K.FLAT, -.012, .010, 0, holes=[q]), w), K.laid(X.slab("WINDOW", "pane", q, K.FLAT, -.012, -.006, 0), w), K.laid(X.slab("WINDOW", "interior", q, K.FLAT, -.05, -.045, 0), w)]
            else:
                for x in (-4.6, -3.0):
                    out += X.louvres("ENGINE SLATS", Xc(x), Xc(x + 1.2), zl + .16, z1 - .52 * c.k, pick(9, 5, 3), ys + .012, s, mat="blackpaint")
            for x in np.linspace(rear[0], rear[1], 5)[1:-1]:          # the doors' gaps, their hinges and handles
                out.append(rbox("DOOR GAP", "dark", (.014, .006, H * .80), (x, s * (y1 + .0005), z0 + H * .44), 0, 0))
                if K.close():
                    for f in (.18, .62):
                        out += X.hinge((x - .03, ys, z0 + H * f), (0, 0, 1.0), (0, s, 0), .16, .014, .05, "zinc")
                    out += [rbox("HANDLE", "blackpaint", (.05, .03, .22), (x + .14, ys + s * .012, z0 + H * .33), .01, 1)]
        if s > 0:                                                     # its front part, dark, with the round cover of the slewing gear's cooler
            x0, x1 = rear[1] + .30, Xc(b)
            out.append(shell("FRONT COVER", "blackpaint", 0, 99, x0, x1 - .30 * c.k, 0, .02))
            out.append(X.pressed("FRONT COVER", "blackpaint", o(0), [.25 * c.k, .25 * c.k, .34 * c.k, .42 * c.k, .23 * c.k], FRONT, x1 - .45 * c.k, x1, (0, .22 * c.k), pick(8, 5, 1), pick(7, 4, 1)))
            yy, zz, rr = s * (y0 + y1) / 2, (z0 + z1) / 2 + .02, .62 * c.k
            if near():
                out += [revolve("ROUND COVER", "blackpaint", [(0, 0), (rr, 0), (rr, .02), (rr - .03, .035), (0, .055)], pick(48, 20, 8), "x").moved(t=(x1 - .012, yy, zz)),
                        revolve("ROUND COVER", "dark", [(rr, .004), (rr + .02, .004), (rr + .02, .006), (rr, .006)], pick(48, 20, 8), "x", closed=True).moved(t=(x1 - .003, yy, zz))]
                for x in np.linspace(x0 + .6, x1 - 1.2, 3):
                    out.append(rbox("DOOR GAP", "dark", (.014, .006, H * .74), (x, s * (y1 + .0005), z0 + H * .42), 0, 0))
    out.append(rbox("HOUSE ROOF", "grey", (Xc(-.9) - Xc(-5.24), 2 * y0 + .06, .06), ((Xc(-.9) + Xc(-5.24)) / 2, 0, z1 - .10), 0, 0))
    if near():
        out += [rbox("HOUSE WALL", "dark", (.05, 2 * y0, H - .12), (Xc(-.95), 0, z0 + H / 2 - .06), 0, 0)]
        out += X.grille(Xc(-5.24) + .02, -y0 + .1, y0 - .1, z0 + .2, z1 - .3, -1, 12)
        out += [rbox("GRILLE FRAME", "blackpaint", (.12, .13, z1 - z0 - .16), (Xc(-5.24) + .07, q * (y0 - .04), (z0 + z1) / 2 - .06), 0, 0) for q in BOTH]
    return out


def deck(m, v, c) -> list:
    """The open deck in front on the right, the stairs up to the roof and down to the quay, the walkway along the roof, the winches, the hood behind the tower."""
    Xc, Y, Z, out = c.X, c.Y, c.Z, []
    zd, zr = Z(5.70) + .03, Z(8.02)
    y1, y0 = -Y(3.22), -Y(1.36)
    ks = c.k ** .5
    if near():
        x0, x1 = Xc(-.2), Xc(3.7)
        out += railing([(x0, y1, zd), (x1 - .95, y1, zd)]) + railing([(x1, y1 + 1.15, zd), (x1, Y(1.2), zd)])
        ys = y1 + .55                                                 # up to the roof, down over the ring's edge
        rise = zr - zd
        out += steps((Xc(-.30), zr), (Xc(-.30) + rise * .62, zd), y0 - .02 - .36, .62, gap=.23)
        for q in BOTH:                                                # the bent stair at the front, its cheeks cut from plate
            a = np.radians(np.linspace(90, 8, pick(12, 6, 2)))
            rx, rz = 1.55 * ks, zd - v.ring[2] + .10
            line = np.array([(x1 + rx * math.cos(t) * 1.0, zd - rz + rz * math.sin(t)) for t in a])
            inner = np.array([(x1 - .02 + (rx - .30) * math.cos(t), zd - rz + (rz - .30) * math.sin(t)) for t in a])
            out.append(X.slab("STAIR CHEEK", RAILS, K._ccw(np.concatenate([line, inner[::-1]])), SIDE, ys + q * .36 - .008, ys + q * .36 + .008, 0))
            L = np.array([(p[0], ys + q * .38, p[1]) for p in line[::pick(2, 2, 1)]])
            out.append(bent("HAND RAIL", RAILS, L + (0.10, 0, .92), .020, pick(8, 5, 3)))
            out += [rod("HAND RAIL", RAILS, p, p + (.10, 0, .92), .016, 6, 4) for p in L[::2]]
        for t in np.radians(np.linspace(80, 12, 6)):
            out.append(rbox("STAIR TREAD", RAILS, (.24, .70, .03), (x1 - .01 + (rx - .15) * math.cos(t), ys, zd - rz + (rz - .15) * math.sin(t)), 0, 0))
        for s, (a, b) in zip((-1, 1), COVER):                         # along both covers' tops
            w0, w1 = s * Y(1.42), s * Y(2.62)
            xa, xb = Xc(a) + .1, Xc(b) - .5
            out += grate("WALKWAY", xa, xb, min(w0, w1), max(w0, w1), zr + .10, mat=RAILS)
            if s < 0:
                out += railing([(Xc(-2.9), w1, zr + .10), (xb, w1, zr + .10)]) + railing([(xb, w1, zr + .10), (xb, w1 + .35, zr + .10)], toe=False)
            else:
                out += railing([(xa, w1, zr + .10), (xb, w1, zr + .10), (xb, w0, zr + .10)])
        out += pumps(c, zd)
    # the hood that keeps the ropes' way behind the tower
    x0, x1 = Xc(-1.12), Xc(-.02)
    zt, w = Z(11.1), .82 * c.ky
    t = np.radians(np.linspace(0, 90, pick(8, 4, 2)))
    back = [(x1 - (x1 - x0) * math.cos(a), zt - 1.5 * c.k + 1.5 * c.k * math.sin(a)) for a in t]
    o = [(x0, zr - .14), (x1 + .06, zr - .14), (x1 + .06, zt), *back[::-1]]
    out.append(X.slab("ROPE HOOD", "grey", K._ccw(np.asarray(o)), SIDE, -w, w, .015 if K.close() else 0, seg=1))
    if near():
        P = [(x0, zr), *back]                                         # its plates lie over each other like tiles
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array(P), axis=0), axis=1))])
        for q in np.arange(.45, d[-1], .50):
            x, z = (float(np.interp(q, d, [p[i] for p in P])) for i in (0, 1))
            n = unit(np.array([x - x1 + 1e-6, 0, max(z - (zt - 1.5 * c.k), 0) * 1.0]))
            out.append(bar("ROPE HOOD", "grey", (x + n[0] * .008, -w - .01, z + n[2] * .008), (x + n[0] * .008, w + .01, z + n[2] * .008), .035, .02, tuple(n)))
        out += [rbox("ROPE HOOD", "dark", (.7 * c.k, .006, .9 * c.k), ((x0 + x1) / 2 + .1, s * (w + .001), zr + .75 * c.k), 0, 0) for s in BOTH]
        for s in BOTH:
            out += X.louvres("HOOD SLATS", (x0 + x1) / 2 + .1 - .34 * c.k, (x0 + x1) / 2 + .1 + .34 * c.k, zr + .32 * c.k, zr + 1.18 * c.k, pick(8, 4, 2), s * (w + .02), s, .05, mat="grey")
    out += winches(v, c, zr)
    return out


def pumps(c, zd) -> list:
    """What stands on the open deck beside the tower's foot: tank, valves, pipes."""
    Xc, Y = c.X, c.Y
    y, out = -Y(1.32), []
    out.append(X.slab("OIL TANK", "grey", rounded([(Xc(-.25), zd), (Xc(1.0), zd), (Xc(1.0), zd + 1.35 * c.k), (Xc(-.25), zd + 1.35 * c.k)], .06, pick(4, 1, 1)), SIDE, y - .35, y + .45, .03 if K.close() else 0, seg=1))
    out.append(rbox("VALVE BLOCK", "castiron", (.55, .28, .34), (Xc(1.45), y, zd + .62), .012, 1))
    out.append(rbox("VALVE STAND", STEEL, (.60, .34, .45), (Xc(1.45), y, zd + .225), 0, 0))
    if K.close():
        for k in range(5):
            x = Xc(1.45) - .22 + .11 * k
            out += X.pipe([(x, y - .10, zd + .78), (x, y - .10, zd + 1.05 + .04 * k), (Xc(1.02) - .2, y - .10, zd + 1.05 + .04 * k)], .017, .07, "galv" if k % 2 else "hose")
        out += [revolve("FILTER", "white", [(0, 0), (.09, 0), (.09, .32), (.05, .36), (0, .36)], 24, "z").moved(t=(Xc(-.05) + q, y - .1, zd + 1.35 * c.k)) for q in (0, .28)]
    return out


def winches(v, c, zr) -> list:
    """Two rope drums in their stands on the roof, one on each side."""
    x, z = c.X(c.look.winch[0]), c.Z(c.look.winch[1])
    r, h, out = .42 * c.k ** .5, .40 * c.ky, []
    for s in BOTH:
        y = s * c.look.rope * c.ky
        n = pick(22, 14, 6)
        turns = pick(5, 0, 0)
        p = [(0, -h), (r * 1.32, -h), (r * 1.32, -h + .03), (r, -h + .03)]
        if turns:                                                     # the rope lying on it
            for i in range(turns):
                e = -h + .05 + (2 * h - .10) * (i + .5) / turns
                q = (2 * h - .10) / turns
                p += [(r * .965, e - q * .48), (r + q * .30, e - q * .2), (r + q * .30, e + q * .2)]
        p += [(r, h - .03), (r * 1.32, h - .03), (r * 1.32, h), (0, h)]
        out.append(X.turned("ROPE DRUM", "castiron", p, n, 20).moved(t=(x, y, z)))
        for q in BOTH:
            o = [(x - .62 * c.k, zr), (x + .62 * c.k, zr), (x + .20 * c.k, z + .26 * c.k), (x - .20 * c.k, z + .26 * c.k)]
            out.append(X.slab("WINCH STAND", STEEL, rounded(o, [.02, .02, .16 * c.k, .16 * c.k], pick(4, 1, 0)) if near() else o, SIDE, *sorted((y + q * (h - .002), y + q * (h + .045))), 0))
        out.append(X.turned("WINCH MOTOR", "castiron", [(0, 0), (.20 * c.k, 0), (.20 * c.k, .22), (.12 * c.k, .30), (0, .30)] if s > 0 else [(0, -.30), (.12 * c.k, -.30), (.20 * c.k, -.22), (.20 * c.k, 0), (0, 0)], pick(22, 10, 5)).moved(t=(x, y + s * (h + .045), z)) if near() else None)
    return out


# --------------------------------------------------------------------------------------------- the tower
def tower_round(m, v, c) -> list:
    """The leaning tube with its bend, its foot on a bearing tube, the large round ears at the boom's pin."""
    L, r, out = c.look, c.look.r * c.k ** .7, []
    P = [(*c.P(*q),) for q in L.tower]
    a, b, d = (np.array([p[0], 0, p[1]]) for p in P)
    e, f = unit(b - a) * 1.6 * c.k, unit(d - b) * 1.6 * c.k           # the bend: a piece of a parabola
    line = [tuple(a), *(tuple((1 - t) ** 2 * (b - e) + 2 * t * (1 - t) * b + t * t * (b + f)) for t in np.linspace(0, 1, pick(9, 5, 2))), tuple(d)]
    line[-1] = (line[-1][0], 0, c.Z(29.2))
    out.append(tube("TOWER", MAST, line, r, pick(40, 18, 7)))
    foot = c.P(*L.tower[0])
    out += X.boss("TOWER FOOT", (foot[0], 0, foot[1]), Y1(c, 1.34), .46 * c.k, 0, MAST, .02)
    for s in BOTH:
        o = rounded([(foot[0] - .95 * c.k, c.Z(5.70)), (foot[0] + .95 * c.k, c.Z(5.70)), (foot[0] + .42 * c.k, foot[1] + .42 * c.k), (foot[0] - .42 * c.k, foot[1] + .42 * c.k)], [.02, .02, .42 * c.k, .42 * c.k], pick(8, 3, 1))
        out.append(X.slab("TOWER EAR", MAST, o, SIDE, *sorted((s * Y1(c, .92), s * Y1(c, 1.10))), .01 if K.close() else 0, seg=1))
    x, z = c.pin
    y = Y1(c, 1.42) - .32                                             # (the boom's two feet stand outside them)
    out.append(X.turned("CROSS TUBE", MAST, [(0, -y), (.50 * c.k, -y), (.50 * c.k, y), (0, y)], pick(36, 16, 7)).moved(t=(x - .55 * c.k, 0, z)))
    for s in BOTH:                                                    # the round ears
        R = 1.04 * c.k
        e = [(0, 0), (R - .02, 0), (R, .02), (R, .11), (R - .02, .13), (0, .13)]
        out.append(X.turned("ROUND EAR", MAST, e if s > 0 else [(a, -b) for a, b in e[::-1]], pick(56, 24, 9)).moved(t=(x, s * y, z)))
        out += X.boss("ROUND EAR", (x, s * (y + .155), z), .03, .34 * c.k, 0, MAST)
    if K.close():                                                     # welds round the tube, where its pieces meet
        for t in (9.4, 12.6, 15.6, 21.0, 24.2, 27.3):
            z_ = c.Z(t)
            x_ = float(np.interp(z_, [p[2] for p in line], [p[0] for p in line]))
            out.append(revolve("WELD", MAST, [(r - .004, -.014), (r + .006, 0), (r - .004, .014)], 32, "z").moved(t=(x_, 0, z_)))
    tx, tz = c.P(*L.ram[:2])                                          # what the cylinder is pinned to
    for s in BOTH:
        o = rounded([(tx - .95 * c.k, tz - .75 * c.k), (tx + .06 * c.k, tz - .24 * c.k), (tx + .24 * c.k, tz), (tx + .06 * c.k, tz + .26 * c.k), (tx - .95 * c.k, tz + .60 * c.k)], [0, .2 * c.k, .2 * c.k, .2 * c.k, 0], pick(6, 2, 1))
        out.append(X.slab("CYLINDER EAR", MAST, K._ccw(np.asarray(o)), SIDE, *sorted((s * .34 * c.k, s * .41 * c.k)), .006 if K.close() else 0, seg=1))
    out.append(X.pin("CYLINDER PIN", (tx, 0, tz), .46 * c.k, .11 * c.k) if near() else None)
    front = lambda z_: float(np.interp(z_, [p[2] for p in line], [p[0] for p in line])) + r * .97      # noqa: E731
    if near():                                                        # rungs on the tube's front, up to the ears
        for s in BOTH:
            out.append(tube("LADDER", RAILS, [(front(z_) + .16, s * .22, z_) for z_ in (c.Z(7.6), c.Z(12), c.Z(16.0))], .022, pick(6, 4, 3)))
        for z_ in np.arange(c.Z(7.6) + .15, c.Z(16.0), pick(.30, .60, 1)):
            out.append(rod("LADDER RUNG", RAILS, (front(z_) + .16, -.22, z_), (front(z_) + .16, .22, z_), .015, 6, 3))
        for z_ in np.arange(c.Z(8.0), c.Z(15.9), 1.9):
            out += [bar("LADDER", RAILS, (front(z_) - .03, s * .22, z_), (front(z_) + .16, s * .22, z_), .05, .014) for s in BOTH]
        zp = c.Z(16.55)                                               # the small platform before the pin, its lamps looking down
        xa = front(zp) + .02
        out += grate("PLATFORM", xa, xa + .9, -Y1(c, .85), Y1(c, .85), zp, mat=RAILS)
        out += railing([(xa, -Y1(c, .85), zp), (xa + .9, -Y1(c, .85), zp), (xa + .9, Y1(c, .85), zp), (xa, Y1(c, .85), zp)], .95)
        out += [bar("PLATFORM ARM", RAILS, (xa - .05, s * .5, zp - .7), (xa + .75, s * .5, zp - .05), .05, .07) for s in BOTH]
        for s in BOTH:
            flood(m, f"tower_low_{'l' if s > 0 else 'r'}", (xa + 1.0, s * .45, zp - .22), (.75, s * .12, -1.0), arm=(xa + .85, s * .45, zp - .03))
    return out


def Y1(c, y):
    return y * c.ky


ROPE = .07                                                            # half the gap between two ropes


def head(m, v, c) -> list:
    """The tower's top: two horns with the rope wheels, the platform round it, the lamp for aircraft, the wind meter."""
    out, (wx, wz, r) = [], c.wheel
    w, g = Y1(c, c.look.rope), Y1(c, .29)
    k = c.k
    zt = c.Z(29.2)
    P = lambda *q: [tuple(c.P(*p)) for p in q]                        # noqa: E731
    o = rounded(P((-.75, 28.3), (.55, 28.3), (.95, 29.5), (1.75, 30.75), (2.02, 31.45), (1.72, 31.85), (1.35, 31.75), (.05, 30.9), (-.62, 29.7)), [.10 * k, .25 * k, .9 * k, .25 * k, .25 * k, .22 * k, .5 * k, 1.1 * k, .5 * k], pick(5, 2, 1))
    core = rounded(P((-.72, 28.33), (.53, 28.33), (.93, 29.5), (1.22, 30.35), (.75, 30.95), (.05, 30.7), (-.60, 29.65)), .2 * k, pick(3, 1, 1))
    for s in BOTH:
        for q in BOTH if near() else ():
            out.append(X.slab("TOWER HORN", MAST, K._ccw(np.asarray(o)), SIDE, *sorted((s * w + q * g, s * w + q * (g + .035))), .006 if K.close() else 0, seg=1))
        out.append(X.slab("TOWER HORN", MAST, K._ccw(np.asarray(core)), SIDE, s * w - g - .005, s * w + g + .005, 0))
        out += pack("ROPE WHEEL", wx, s * w, wz, r, Y1(c, ROPE), s)
        if not near():
            out += sheave("ROPE WHEEL", wx, s * w, wz, r, .11 * k ** .5 + 2 * Y1(c, ROPE))
        out.append(tube("WHEEL AXLE", "castiron", [(wx, s * w - g - .09, wz), (wx, s * w + g + .09, wz)], r * .205, pick(16, 8, 4)))
        ex, ez = c.P(-.50, 28.55)
        out += X.pin("STAY PIN", (ex, s * w, ez), g + .09, .08 * k) if near() else []
    out.append(X.turned("CROSS TUBE", MAST, [(0, -w), (.52 * k, -w), (.52 * k, w), (0, w)], pick(32, 14, 6)).moved(t=(c.X(.02), 0, c.Z(28.95))))
    out.append(revolve("TOWER CAP", MAST, [(0, zt - .1), (c.look.r * k ** .7, zt - .1), (c.look.r * k ** .7, zt), (0, zt + .10 * k)], pick(36, 16, 7), "z").moved(t=(c.X(.15), 0, 0)))
    if near():
        zp, x0, x1, y = c.Z(29.55), c.X(1.05), c.X(2.75), w + g + .75
        out += grate("TOP PLATFORM", x0, x1, -y, y, zp, mat=RAILS)
        for s in BOTH:
            out += grate("TOP PLATFORM", c.X(-1.0), x0, *sorted((s * (w + g + .06), s * y)), zp, mat=RAILS)
        line = [(c.X(-1.0), -(w + g + .08), zp), (c.X(-1.0), -y, zp), (x1, -y, zp), (x1, y, zp), (c.X(-1.0), y, zp), (c.X(-1.0), w + g + .08, zp)]
        out += railing(line)
        out += [bar("PLATFORM ARM", MAST, (c.X(.6), s * (w - g), c.Z(28.6)), (x1 - .15, s * (w - g), zp - .10), .07, .12) for s in BOTH]
        out += instruments(m, v, c, c.X(-.1), zt, (c.X(-.85), -y + .06, zp))
        for s in BOTH:
            flood(m, f"tower_top_{'l' if s > 0 else 'r'}", (x1 + .12, s * y * .8, zp - .25), (.9, s * .1, -1.0), arm=(x1 - .06, s * y * .8, zp - .03))
    return out


def instruments(m, v, c, x, zt, rod_at) -> list:
    """The red lamp for aircraft and the wind meter on their posts, and the lightning rod."""
    out = [rod("LAMP POST", RAILS, (x, s * .35, zt), (x, s * .35, v.top - (.12 if s > 0 else .5)), .022) for s in BOTH]
    a = (x, .35, v.top - .12)
    out += [revolve("AIRCRAFT LAMP", "lens_red", [(0, .20), (.05, .19), (.07, .13), (.07, .04), (0, .04)], pick(16, 8, 5), "z").moved(t=a), revolve("AIRCRAFT LAMP", "castiron", [(0, 0), (.08, 0), (.08, .04), (0, .04)], pick(16, 8, 5), "z").moved(t=a)]
    b = np.array((x, -.35, v.top - .5))                               # three cups on their arms
    for t in np.radians((0, 120, 240)) if K.close() else ():
        e = b + (.18 * math.cos(t), .18 * math.sin(t), .10)
        out += [bar("WIND METER", "zinc", b + (0, 0, .10), e, .014, .014, (0, 0, 1.0)), revolve("WIND METER", "blackpaint", [(0, -.04), (.025, -.04), (.045, .03), (0, .03)], 12, "z").moved(t=tuple(e))]
    out.append(rod("LIGHTNING ROD", "zinc", rod_at, np.add(rod_at, (0, 0, 3.4 * c.k)), .014, 6, 4))
    return out


def stays(v, c) -> list:
    """The two square tubes from the counterweight up behind the tower to its top, and the props between them and the tower."""
    out, k = [], c.k
    y0, y1 = Y1(c, 1.62), Y1(c, c.look.rope)
    a, b, d = c.P(-5.95, 9.2), c.P(-5.95, 16.3), c.P(-.50, 28.55)
    h, w = .20 * k, .15 * k
    tx = float(np.interp(16.25, [q[1] for q in c.look.tower], [q[0] for q in c.look.tower]))
    for s in BOTH:
        A, B, D = (a[0], s * y0, a[1] - .5), (b[0], s * y0, b[1]), (d[0], s * y1, d[1])
        out += [bar("STAY", MAST, A, B, w, h, r=.01), bar("STAY", MAST, B, D, w, h, r=.01), rod("STAY PROP", MAST, (b[0], s * y0, b[1] - .12), (c.X(tx) - .3 * k, s * .50 * k, c.Z(16.15)), .075 * k, 14, 7)]
        if near():
            out += X.pin("STAY PIN", (b[0], s * y0, b[1]), w * .9, .07 * k)
            for f in (.33, .66):                                      # where its lengths are pinned together
                p = np.array(B) + (np.array(D) - B) * f
                out += [bar("STAY JOINT", MAST, p - unit(np.array(D) - B) * .22, p + unit(np.array(D) - B) * .22, w + .04, h + .03)]
    out.append(rod("STAY PROP", MAST, (b[0], -y0, b[1] - .12), (b[0], y0, b[1] - .12), .06 * k, 12, 7))
    return out


CAB_FLOOR = 1.55                                                      # the driver's eyes above the floor


def climb(m, v, c) -> list:
    """The winding stair from the roof to the cab's platform, that platform, and the caged ladder on to the top."""
    Xc, out = c.X, []
    zf = c.zs[3] - CAB_FLOOR
    zr = c.Z(8.02) + .10
    sx, sy, r = Xc(1.0), -(Y1(c, 1.62) + .95), .80
    x1 = Xc(c.look.cab[0]) + .95
    y0, y1 = c.look.cab[1] * c.ky - 1.02, c.look.cab[1] * c.ky + .92
    zp = zf - .06
    n0 = 90.0
    if near():
        out += spiral(sx, sy, zr, zp, r, n0, 0.0)
        z, k = zr + 2.4, 0
        while z < zp - 1.4:                                           # landings, tied to the tower
            tx = float(np.interp(z, [c.Z(q[1]) for q in c.look.tower], [Xc(q[0]) for q in c.look.tower]))
            for q in BOTH:
                out.append(rod("STAIR TIE", RAILS, (sx + q * .05, sy, z), (tx + q * .32, -.50 * c.k, z), .035, 10, 5))
            out += [rbox("STAIR TIE", RAILS, (.75, .06, .12), (sx, sy + .06, z), 0, 0)]
            z, k = z + 2.45, k + 1
    else:
        out += spiral(sx, sy, zr, zp, r)
    xh = sx + r + .10                                                 # the platform beside and behind the cab
    out += grate("CAB PLATFORM", xh, x1, y0, y1, zp, .08, RAILS)
    if near():
        out += grate("CAB PLATFORM", sx - .30, xh, sy + r + .04 if sy + r + .04 < y1 - .2 else y1 - .25, y1 + .28, zp, .08, RAILS)
        line = [(xh, sy - .02, zp), (xh, y0, zp), (x1, y0, zp), (x1, y1, zp)]
        out += railing(line, 1.1)
        t = np.radians(np.linspace(-40, -250, pick(13, 7, 3)))
        out += railing([(sx + (r + .02) * math.cos(a), sy + (r + .02) * math.sin(a), zp) for a in t], 1.1, toe=False, gap=.9)
        zt = zp - 1.9 * c.k ** .5                                     # what carries it, from the tower
        tx = float(np.interp(zp, [c.Z(q[1]) for q in c.look.tower], [Xc(q[0]) for q in c.look.tower]))
        for x in (xh + .05, x1 - .5):
            out.append(rbox("PLATFORM BEAM", STEEL, (.12, y1 - y0, .16), (x, (y0 + y1) / 2, zp - .16), 0, 0))
        for y in (y1 - .10,):
            out.append(rbox("PLATFORM BEAM", STEEL, (x1 - tx - .2, .14, .20), ((x1 + tx + .2) / 2, y, zp - .34), 0, 0))
            out.append(bar("PLATFORM ARM", STEEL, (tx + .1, -.45 * c.k, zt), (Xc(2.9), y, zp - .42), .14, .14))
            out.append(bar("PLATFORM ARM", STEEL, (tx, -.45 * c.k, zp - .34), (tx + .5, y, zp - .34), .14, .18, (0, 0, 1.0)))
        yk = -.42 * c.k - .10
        xl = tx + c.look.r * c.k ** .7 * .80
        out += cage_ladder(xl, yk, zp - .1, c.Z(29.55) + .9, (1.0, -.25))
    return out


# --------------------------------------------------------------------------------------------- counterweight, engine, cab
SAID = ("1", "2", "3", "4")                                          # painted on the blocks, from below


@drawn
def weight(v):
    c = crane(v)
    if c.look.box:
        return leaning_weight(v, c)
    Xc, Y, Z, out = c.X, c.Y, c.Z, []
    n = 4
    zs = np.linspace(Z(5.02), Z(9.25), n + 1)
    x0, x1, x2, y = Xc(-6.78), Xc(-5.92), Xc(-5.32), Y(3.30)
    for i, (a, b) in enumerate(zip(zs, zs[1:])):
        h = b - a
        out.append(rbox("COUNTERWEIGHT", "concrete", (x1 - x0, 2 * y, h - .025), ((x0 + x1) / 2, 0, (a + b) / 2), .04, pick(1, 0, 0)))
        if near():
            for s in BOTH:                                            # the pockets a crane's hooks take it by, at both ends
                q, zz = [c.k, h / 1.06], a + h * .5
                w = K.plane(((x0 + x1) / 2 + .10 * c.k, s * y, zz), (-s, 0, 0), (0, 0, 1.0))
                o = np.array([(-.17, -.34), (.06, -.34), (.27, -.12), (.27, .22), (.10, .36), (.10, .06), (-.17, -.10)]) * q
                out += [K.laid(X.slab("WEIGHT POCKET", "dark", o if s < 0 else o, K.FLAT, -.004, .003, 0), w)]
                if K.close():
                    out += X.written(f"{SAID[i]}", .10, ((x0 + x1) / 2 - .28 * c.k, s * y, zz + .30 * h), (0, s, 0), mat="ink")
    out.append(rbox("WEIGHT FRAME", "blackpaint", (x2 - x1, 2 * y - .20, zs[-1] - zs[0] - .1), ((x1 + x2) / 2, 0, (zs[0] + zs[-1]) / 2), .03, pick(1, 0, 0)))
    if near():
        for s in BOTH:
            out += X.ear("STAY EAR", rounded([(Xc(-5.95) - .2, zs[-1] - .12), (Xc(-5.95) + .2, zs[-1] - .12), (Xc(-5.95) + .13, zs[-1] + .32), (Xc(-5.95) - .13, zs[-1] + .32)], [0, 0, .12, .12], pick(4, 1, 1)), Y(1.62) + .08 * c.k, .03, mat=STEEL) if s > 0 else []
        out += railing([(x0 + .08, -y + .08, zs[-1] - .04), (x0 + .08, y - .08, zs[-1] - .04)], toe=False)
    return Model(X.flat(out), boxes=[((x2 - x0, 2 * y, zs[-1] - zs[0]), ((x0 + x2) / 2, 0, (zs[0] + zs[-1]) / 2))])


@drawn
def diesel(v):
    """What one sees of the engine: the cooler's house on the roof with its slats, a cabinet beside it, the exhausts."""
    c = crane(v)
    if c.look.box:
        return Model(X.flat(roof_things(v, c)))
    Xc, Y, Z, out, k = c.X, c.Y, c.Z, [], c.k
    z0, z1 = Z(8.02) - .06, Z(9.95)
    x0, x1, y0, y1 = Xc(-5.05), Xc(-3.10), -Y(2.05), Y(.55)
    H = z1 - z0
    out.append(X.slab("COOLER HOUSE", "blackpaint", rounded([(y0 + .02, z0), (y1, z0), (y1, z1), (y0 + .02, z1)], [0, 0, .10, .16], pick(5, 2, 1)), FRONT, x0 + .06, x1, .03 if K.close() else 0, seg=1))
    s = -1
    out.append(X.slab("COOLER FRAME", "galv", rounded([(x0, z0 + .05), (x0 + 1.55 * k, z0 + .05), (x0 + 1.55 * k, z1 - .10), (x0, z1 - .10)], .06, pick(3, 1, 1)), SIDE, y0 - .05, y0 + .02, 0, holes=[[(x0 + .07, z0 + .12), (x0 + 1.55 * k - .07, z0 + .12), (x0 + 1.55 * k - .07, z1 - .17), (x0 + .07, z1 - .17)]] if near() else ()))
    if near():
        out += X.louvres("COOLER SLATS", x0 + .07, x0 + 1.55 * k - .07, z0 + .12, z1 - .17, pick(20, 9, 3), y0 - .01, s, .08, mat="grey")
        out += X.grille(x0 + .055, y0 + .15, y1 - .12, z0 + .15, z1 - .15, -1, 14)
        out += [rbox("COOLER TOP", "galv", (.62 * k, .5 * k, .30 * k), (x0 + .9 * k, y0 + .75 * k, z1 + .14 * k), .02, 1), rbox("COOLER TOP", "dark", (.52 * k, .4 * k, .01), (x0 + .9 * k, y0 + .75 * k, z1 + .295 * k), 0, 0)]
    q = Xc(-2.75)
    out.append(rbox("CABINET", "white", (.80 * k, .60 * k, .82 * k), (Xc(-3.35), -Y(2.85), Z(8.02) + .10 + .30 * k), .02, pick(1, 0, 0)))
    if K.close():
        out += [rbox("CABINET DOOR", "white", (.66 * k, .012, .66 * k), (Xc(-3.35), -Y(2.85) - .30 * k - .004, Z(8.02) + .10 + .30 * k), .004, 1), rbox("HANDLE", "blackpaint", (.03, .03, .14), (Xc(-3.35) + .24 * k, -Y(2.85) - .30 * k - .02, Z(8.02) + .10 + .30 * k), .008, 1)]
    for y in (.95, 1.30) if near() else (1.1,):                       # two pipes with their silencer
        yy, z2 = Y(y), Z(10.55)
        out += [tube("EXHAUST", "galv", [(q, yy, z0), (q, yy, z2)], .085 * k, pick(20, 9, 4)), revolve("EXHAUST", "castiron", [(0, z2 - 1.6 * k), (.15 * k, z2 - 1.56 * k), (.15 * k, z2 - .55 * k), (0, z2 - .5 * k)], pick(20, 9, 4), "z").moved(t=(q, yy, 0)),
                revolve("EXHAUST", "dark", [(0, z2 + .001), (.07 * k, z2 + .001), (.07 * k, z2 + .004), (0, z2 + .004)], pick(16, 8, 3), "z").moved(t=(q, yy, 0))]
    return Model(X.flat(out))


GLASS_CAB = port_cabs.Look(front=((.225, -.02), (.0, .62), (.36, .97)), back=((.96, .90), (1.0, .60), (1.0, -.02)), round_=(.07, .10, .07, .07, .8, .07), panes=((0, 1), (1, 2)),
                           left=(("pane", .06, .30, .30), ("door", .36, .92, .03)), right=(("pane", .05, .47, .12), ("pane", .52, .95, .40)), rear=.40, posts=.062, frame="white", roof="white", over=(-.30, .02, .02), high=.075, pad=False, mirrors=0, lamps=0, seat=.62)
WHITE_CAB = port_cabs.Look(front=((.0, -.02), (.0, .60), (.07, .97)), back=((.98, .97), (1.0, .60), (1.0, -.02)), round_=(.07, .9, .07, .07, .8, .07), panes=((0, 1), (1, 2)),
                           left=(("pane", .05, .33, .34), ("door", .38, .94, .03)), right=(("pane", .05, .50, .10), ("pane", .55, .95, .34)), rear=.40, posts=.070, frame="white", roof="white", over=(.10, .05, .04), high=.08, pad=False, mirrors=0, lamps=0, seat=.60)
CAB_HIGH = 2.45


INSIDE = ("SEAT", "STEERING", "COLUMN", "CONSOLE", "LEVER", "PEDAL", "SCREEN", "WORK LAMP")


def tall_cab(look, bars=True):
    make_ = port_cabs.cab(look)

    def make(w):
        """What is inside is drawn plainer: it is looked at through glass, 24 m up; the frame's round edges run through only when drawn fine."""
        m = make_(w)
        if w.near and not w.close:
            fine, shell = make_(SimpleNamespace(**{**vars(w), "level": "close", "close": True})), ("CAB FRAME", "CAB DOOR")
            m.parts = [p for p in m.parts if p.name not in shell] + [p for p in fine.parts if p.name in shell]
        if w.close:
            plain = make_(SimpleNamespace(**{**vars(w), "level": "near", "close": False}))
            inner = lambda p: p.name.startswith(INSIDE)              # noqa: E731
            m.parts = [p for p in m.parts if not inner(p)] + [p for p in plain.parts if inner(p)]
        return m

    @drawn
    def cab(v):
        """The driver's cab half way up: ``port_cabs`` with bars before its glass, a cooler behind, its own lamps."""
        w = SimpleNamespace(**{q: getattr(v, q) for q in ("floor", "seat", "room", "doors", "level", "close", "near", "split", "pick")}, top=v.floor + CAB_HIGH)
        m = make(w)
        f = port_cabs.Cab(w, look)
        out = []
        if near():
            F = f.P(look.front)
            for i, j in look.panes if bars else ():                                   # bars before the glass
                A, B = F[i], F[j]
                d = unit(B - A)
                o = np.array([d[1], -d[0]]) * (.075 if K.close() else .07)
                for y in np.linspace(-1, 1, pick(9, 5, 2)) * (f.w - .08):
                    a, b = A + d * .06 + o, B - d * .04 + o
                    out.append(tube("CAB BARS", "white", [(a[0], f.c + y, a[1]), (b[0], f.c + y, b[1])], .012, pick(6, 4, 3)))
                for t in (.10, .5, .90):
                    p = A + (B - A) * t + o
                    out.append(tube("CAB BARS", "white", [(p[0], f.c - f.w + .06, p[1]), (p[0], f.c + f.w - .06, p[1])], .013, pick(6, 4, 3)))
            x = f.x1 - f.L
            out += [rbox("CAB COOLER", "white", (.42, .80, .62), (x - .23, f.c - .2, f.z0 + 1.45), .02, pick(1, 0, 0))]
            out += X.grille(x - .445, f.c - .5, f.c + .1, f.z0 + 1.22, f.z0 + 1.68, -1, 8)
            out += [bar("CAB FOOT", STEEL, (x + .1, f.c + s * (f.w - .15), f.z0 - .05), (f.x1 - .5, f.c + s * (f.w - .15), f.z0 - .05), .12, .10) for s in BOTH]
        m.parts += X.flat(out)
        m.boxes = [((f.L, 2 * f.w, CAB_HIGH), (f.x1 - f.L / 2, f.c, f.z0 + CAB_HIGH / 2))]
        m.far = []
        return m
    return cab


# --------------------------------------------------------------------------------------------- the other look: box tower, box house, beams that slide
def mesh_door(name, x0, x1, z0, z1, y, s, n=(7, 12)) -> list:
    """A door of wire mesh in its frame before the dark, on a wall that looks along y to ``s``."""
    o = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    out = [rbox(name, "dark", (x1 - x0, .008, z1 - z0), ((x0 + x1) / 2, y + s * .004, (z0 + z1) / 2), 0, 0)]
    if not near():
        return out
    out.append(X.slab(name, "galv", o, SIDE, *sorted((y - s * .01, y + s * .045)), 0, holes=[K.grown(np.array(o), -.045)]))
    a, b = (n if K.close() else (3, 4))
    out += [rbox(name, "galv", (.012, .010, z1 - z0 - .06), (x, y + s * .028, (z0 + z1) / 2), 0, 0) for x in np.linspace(x0, x1, a + 2)[1:-1]]
    out += [rbox(name, "galv", (x1 - x0 - .06, .010, .012), ((x0 + x1) / 2, y + s * .034, z), 0, 0) for z in np.linspace(z0, z1, b + 2)[1:-1]]
    return out


WALL = ((-5.30, 6.05), (-4.30, 5.30), (2.45, 5.30), (2.45, 9.15), (-4.85, 9.15))      # the box house from the side


def box_house(m, v, c) -> list:
    """One big box round the machines: ribbed sheet above, mesh doors below, a platform with its stair in front, the roof with rails."""
    Xc, Y, Z, k = c.X, c.Y, c.Z, c.k
    r = c.n["ringr"]
    out = [revolve("RING", "greased", [(0, v.ring[2] - .02), (r, v.ring[2] - .02), (r, v.ring[2] + .08), (r - .06, v.ring[2] + .10), (r - .06, v.ring[2] + .20), (0, v.ring[2] + .20)], pick(72, 28, 10), "z").moved(t=(c.x0, 0, 0)),
           revolve("RING NECK", "grey", [(0, v.ring[2] + .20), (r - .02, v.ring[2] + .20), (r - .12, v.ring[2] + .30), (r - .12, Z(4.95)), (0, Z(4.95))], pick(64, 24, 10), "z").moved(t=(c.x0, 0, 0))]
    P = lambda *q: [tuple(c.P(*p)) for p in q]                        # noqa: E731
    out += X.box("MACHINE FRAME", P((-5.6, 5.40), (3.3, 5.40)), P((-5.6, 5.10), (-4.2, 4.62), (2.2, 4.62), (3.3, 5.05)), Y(3.3), mat=STEEL, plate=.03, lip=.03, t=.02)
    y1 = Y(3.10)
    out.append(X.slab("HOUSE", PAINT, P(*WALL), SIDE, -y1, y1, .03 if K.close() else 0, seg=1))
    zr, z0, zl = Z(9.15), Z(5.30), Z(7.35)
    rear = lambda z: float(np.interp(z, [Z(6.05), zr], [Xc(-5.30), Xc(-4.85)]))      # noqa: E731
    if not near():
        return out + [rbox("HOUSE", "dark", (Xc(1.9) - Xc(-1.6), 2 * y1 + .02, 1.3 * k), ((Xc(1.9) + Xc(-1.6)) / 2, 0, Z(6.4)), 0, 0)]
    for s in BOTH:
        y = s * y1
        for x in np.arange(Xc(-4.55), Xc(2.40), pick(.42, .9, 1) * k):   # the sheet's ribs
            out.append(rbox("HOUSE RIB", PAINT, (.10 * k, .024, zr - zl - .10), (x, y + s * .010, (zr + zl) / 2), 0, 0))
        out += [bar("HOUSE EDGE", "galv", (Xc(-4.88), y + s * .012, zr - .02), (Xc(2.46), y + s * .012, zr - .02), .035, .07, (0, 1.0, 0)), rbox("HOUSE EDGE", PAINT, (Xc(2.45) - rear(zl), .045, .06), ((Xc(2.45) + rear(zl)) / 2, y + s * .012, zl), 0, 0)]
        for a, b in ((1.35, 2.30), (.05, 1.25), (-1.25, -.05)):          # what one looks through at the machines
            out += mesh_door("MESH DOOR", Xc(a), Xc(b), Z(5.52), Z(7.22), y, s)
        for a in (-2.55, -4.35):
            out += X.louvres("HOUSE SLATS", Xc(a), Xc(a + .85), Z(6.05), Z(6.85), pick(9, 5, 3), y + s * .012, s, mat="blackpaint")
        out += [rbox("SIGN", "white", (.62 * k, .008, .62 * k), (Xc(-3.05) + .02, y + s * .006, Z(6.45)), 0, 0), rbox("DOOR GAP", "dark", (.012, .006, Z(7.22) - Z(5.52)), (Xc(-1.45), y + s * .002, Z(6.37)), 0, 0)]
        if K.close():
            for a in (1.35, .05, -1.25):
                out += [q for f in (.25, .75) for q in X.hinge((Xc(a) - .02, y + s * .02, Z(5.52) + (Z(7.22) - Z(5.52)) * f), (0, 0, 1.0), (0, s, 0), .16, .014, .05, "zinc")]
                out.append(rbox("HANDLE", "zinc", (.03, .05, .20), (Xc(a) + .87 * k, y + s * .06, Z(6.35)), .008, 1))
    for z in np.arange(zl + .3, zr - .1, .42 * k):                    # the front above the platform
        out.append(rbox("HOUSE RIB", PAINT, (.02, 2 * y1 - .1, .10 * k), (Xc(2.45) + .008, 0, z), 0, 0))
    out += [X.slab("HOUSE DOOR", PAINT, rounded([(q, Z(5.52)), (q + .80, Z(5.52)), (q + .80, Z(5.52) + 1.95), (q, Z(5.52) + 1.95)], .06, pick(4, 1, 1)), FRONT, Xc(2.45), Xc(2.45) + .035, .008 if K.close() else 0, seg=1) for q in (-Y(1.75),)]
    out.append(rbox("HANDLE", "zinc", (.06, .03, .20), (Xc(2.45) + .06, -Y(1.75) + .68, Z(5.52) + 1.0), .008, 1))
    out += [rbox("DOOR GAP", "dark", (.010, .84, 1.99), (Xc(2.45) + .002, -Y(1.75) + .40, Z(5.52) + .975), 0, 0), rbox("WINDOW", "pane", (.008, .40, .50), (Xc(2.45) + .035, -Y(1.75) + .40, Z(5.52) + 1.45), 0, 0)]
    q = rounded([(-.55, -.32), (.55, -.32), (.55, .32), (-.55, .32)], .08, pick(4, 1, 1))
    w = K.plane((Xc(2.45), Y(1.35), Z(6.75)), (0, 1.0, 0), (0, 0, 1.0))      # a window to the platform
    out += [K.laid(X.slab("WINDOW FRAME", "seal", K.grown(np.asarray(q), .04), K.FLAT, -.012, .028, 0, holes=[q]), w), K.laid(X.slab("WINDOW", "pane", q, K.FLAT, .004, .010, 0), w)]
    zp, xa, xb = Z(5.45), Xc(2.47), Xc(3.62)                          # the platform in front, its stair down to the carriage
    out += grate("FRONT PLATFORM", xa, xb, -y1, y1, zp, .06, RAILS)
    out += [bar("PLATFORM ARM", STEEL, (xa - .4, y, zp - .22), (xb - .05, y, zp - .10), .08, .10) for y in np.linspace(-y1 + .3, y1 - .3, 4)]
    ys = -y1 + .48
    out += railing([(xa + .03, -y1 + .02, zp), (xb - .02, -y1 + .02, zp)]) + railing([(xb - .02, ys + .42, zp), (xb - .02, y1 - .02, zp), (xa + .03, y1 - .02, zp)])
    out += steps((xb, zp), (xb + (zp - v.ring[2] - .12) * .85, v.ring[2] + .12), ys, .72)
    # the roof: rails round it, the slots the ropes come out of
    x0, x1 = Xc(-4.70), Xc(2.30)
    out += railing([(x1, -y1 + .10, zr), (x0, -y1 + .10, zr), (x0, y1 - .10, zr), (x1, y1 - .10, zr)], gap=1.9)
    for s in BOTH:
        out += [rbox("ROPE SLOT", "dark", (1.1 * k, .46 * k, .012), (Xc(-3.32), s * Y(c.look.rope), zr + .008), 0, 0), X.slab("ROPE SLOT", "galv", [(-.62 * k, -.30 * k), (.62 * k, -.30 * k), (.62 * k, .30 * k), (-.62 * k, .30 * k)], TOP, 0, .10, 0, holes=[[(-.54 * k, -.22 * k), (.54 * k, -.22 * k), (.54 * k, .22 * k), (-.54 * k, .22 * k)]]).moved(t=(Xc(-3.32), s * Y(c.look.rope), zr))]
    return out


def tower_side(c, grown=0.0):
    """The box tower from the side, a closed outline in x – z."""
    k = c.k
    P = [tuple(c.P(*q)) for q in ((-1.25, 5.42), (2.10, 5.42), (2.10, 9.2), (1.72, 17.0), (1.72, 30.2), (1.62, 31.55), (.95, 31.95), (.20, 31.2), (.02, 29.6), (-.55, 17.0), (-1.25, 9.2))]
    o = rounded(P, [0, 0, 2.0 * k, 2.0 * k, .5 * k, .35 * k, .5 * k, .8 * k, 1.5 * k, 3.0 * k, 2.0 * k], pick(6, 2, 1))
    return K.grown(np.asarray(o), grown) if grown else np.asarray(o)


def tower_box(m, v, c) -> list:
    """The welded box tower: its side plates stand over the front and the rear, slots near the top, the boom's pins in front, the cylinder's foot low in front."""
    Xc, Z, k, L = c.X, c.Z, c.k, c.look
    w = L.r * c.ky
    o = tower_side(c)
    out = [X.slab("TOWER", MAST, tower_side(c, -.035), SIDE, -w + .03, w - .03, 0)]
    for s in BOTH:
        out.append(X.slab("TOWER", MAST, o, SIDE, *sorted((s * (w - .03), s * w)), .006 if K.close() else 0, seg=1))
    front = lambda z: float(np.interp(z, [Z(5.4), Z(9.2), Z(17.0), Z(30.2)], [Xc(2.10), Xc(2.10), Xc(1.72), Xc(1.72)]))      # noqa: E731
    back = lambda z: float(np.interp(z, [Z(9.2), Z(17.0), Z(29.6)], [Xc(-1.25), Xc(-.55), Xc(.02)]))      # noqa: E731
    px, pz = c.pin
    y = Y1(c, 1.42) - .16
    out.append(X.turned("CROSS TUBE", MAST, [(0, -y), (.30 * k, -y), (.30 * k, y), (0, y)], pick(30, 14, 7)).moved(t=(px, 0, pz)))
    for s in BOTH:                                                    # the ears that carry the boom
        e = rounded([(px - 1.55 * k, pz - 1.7 * k), (px - .35 * k, pz - 1.15 * k), (px + .42 * k, pz - .30 * k), (px + .42 * k, pz + .30 * k), (px - .35 * k, pz + 1.0 * k), (px - 1.55 * k, pz + 1.6 * k)], [.05, .3 * k, .38 * k, .38 * k, .3 * k, .05], pick(6, 2, 1))
        out.append(X.slab("TOWER EAR", MAST, K._ccw(np.asarray(e)), SIDE, *sorted((s * (w - .005), s * (w + .06))), .008 if K.close() else 0, seg=1))
        out += X.boss("TOWER EAR", (px, s * (y - .05), pz), .05, .42 * k, 0, MAST)
    # the cylinder's foot: a bracket on the tower's front above the house, with a small platform round it
    tx, tz = Xc(L.ram[0]), Z(L.ram[1])
    for s in BOTH:
        e = rounded([(tx - 1.6 * k, tz - .95 * k), (tx - .2 * k, tz - .55 * k), (tx + .26 * k, tz - .1 * k), (tx + .20 * k, tz + .20 * k), (tx - .2 * k, tz + .30 * k), (tx - 1.6 * k, tz + .75 * k)], [0, .4 * k, .2 * k, .2 * k, .25 * k, 0], pick(6, 2, 1))
        out.append(X.slab("CYLINDER EAR", PAINT, K._ccw(np.asarray(e)), SIDE, *sorted((s * .34 * k, s * .42 * k)), .008 if K.close() else 0, seg=1))
    out.append(rbox("CYLINDER BRACKET", PAINT, (1.0 * k, .72 * k, .10), (tx - 1.0 * k, 0, tz - .72 * k), 0, 0))
    if near():
        out += X.pin("CYLINDER PIN", (tx, 0, tz), .47 * k, .11 * k)
        zp = tz - .80 * k
        xa, xb, yp = front(zp) + .01, tx + .75, 1.05 * k
        out += grate("FOOT PLATFORM", xa, xb, -yp, yp, zp, .05, RAILS)
        for s in BOTH:                                                # open in the middle, where the cylinder goes through
            out += railing([(xa + .03, s * (yp - .02), zp), (xb - .02, s * (yp - .02), zp), (xb - .02, s * (.34 * k + .10), zp)], toe=False)
        out += [bar("PLATFORM ARM", PAINT, (xa - .03, s * .75 * k, zp - .60), (xb - .2, s * .75 * k, zp - .06), .06, .08) for s in BOTH]
        for s in BOTH:                                                # welds, slots, covers, lifting eyes on its sides
            y = s * (w + .001)
            for z in (11.3, 13.9, 20.3, 23.0, 25.6):
                a, b = back(Z(z)), front(Z(z))
                out.append(rbox("WELD", MAST, (b - a - .02, .010, .018), ((a + b) / 2, y, Z(z)), 0, 0))
            for z in (26.6, 28.0, 29.4):
                q = rounded([(-.20 * k, -.48 * k), (.20 * k, -.48 * k), (.20 * k, .48 * k), (-.20 * k, .48 * k)], .19 * k, pick(6, 2, 1))
                at = (Xc(1.0), 0, Z(z))
                out += [X.slab("TOWER SLOT", MAST, K.grown(np.asarray(q), .05), SIDE, *sorted((y - s * .01, y + s * .022)), 0, holes=[q]).moved(t=at), X.slab("TOWER SLOT", "dark", q, SIDE, *sorted((y - s * .01, y + s * .003)), 0).moved(t=at)]
            q = rounded([(-.36, 0), (.36, 0), (.36, 1.75), (-.36, 1.75)], [.05, .05, .30, .30], pick(6, 2, 1))
            at = (Xc(.55), 0, Z(9.35))
            out += [X.slab("TOWER DOOR", MAST, q, SIDE, *sorted((y - s * .01, y + s * .03)), .008 if K.close() else 0, seg=1).moved(t=at), rbox("HANDLE", "zinc", (.05, .05, .16), (at[0] + .26, y + s * .05, at[2] + .9), .01, 1)]
            for z in np.arange(12.2, 25, 3.1):
                out.append(X.slab("COVER", MAST, rounded([(-.17, -.17), (.17, -.17), (.17, .17), (-.17, .17)], .06, pick(3, 1, 1)), SIDE, *sorted((y - s * .01, y + s * .014)), 0).moved(t=((back(Z(z)) + front(Z(z))) / 2 - .1, 0, Z(z))))
        for z in np.arange(Z(10.4), Z(16.3), .33):                    # rungs up its front
            out.append(bent("LADDER RUNG", RAILS, [(front(z) - .07, -.20, z), (front(z) + .15, -.20, z), (front(z) + .15, .20, z), (front(z) - .07, .20, z)], .014, pick(5, 3, 3)) if K.close() or round(z * 3) % 2 else None)
    return out + top_box(m, v, c, w)


def top_box(m, v, c, w) -> list:
    """The rope wheels beside the box tower's top, each before its own cheek plate, the platform behind them, the lamps."""
    out, (wx, wz, r), k = [], c.wheel, c.k
    y0, g = Y1(c, c.look.rope), .24 * c.ky
    for s in BOTH:
        out += pack("ROPE WHEEL", wx, s * y0, wz, r, Y1(c, ROPE), s)
        if not near():
            out += sheave("ROPE WHEEL", wx, s * y0, wz, r, .11 * k ** .5 + 2 * Y1(c, ROPE))
        e = rounded([(wx - .34 * k, wz - 1.05 * k), (wx + .34 * k, wz - 1.05 * k), (wx + .30 * k, wz + .24 * k), (wx - .30 * k, wz + .24 * k)], [.1 * k, .1 * k, .28 * k, .28 * k], pick(5, 1, 1))
        out.append(X.slab("TOWER HORN", MAST, e, SIDE, *sorted((s * (y0 + g), s * (y0 + g + .035))), .006 if K.close() else 0, seg=1))
        out.append(rbox("TOWER HORN", MAST, (.60 * k, y0 + g - w + .02, .12), (wx, s * (y0 + g + w) / 2, wz - r * 1.05 - .14), 0, 0))
    a = y0 + g + .08
    out.append(tube("WHEEL AXLE", "castiron", [(wx, -a, wz), (wx, a, wz)], r * .205, pick(16, 8, 4)))
    if near():
        zp, x0, x1, y = c.Z(29.4), c.X(.10), c.X(2.65), y0 + g + .85
        for s in BOTH:
            out += grate("TOP PLATFORM", c.X(1.05) + .38 * k, x1, *sorted((s * (w + .01), s * y)), zp, mat=RAILS)
            out += [bar("PLATFORM ARM", MAST, (c.X(1.6), s * (w - .02), zp - .75), (c.X(1.9), s * (y - .15), zp - .08), .07, .09)]
        out += grate("TOP PLATFORM", c.X(1.74), x1, -w - .01, w + .01, zp, mat=RAILS)
        xa = c.X(1.05) + .40 * k
        out += railing([(xa, -y + .02, zp), (x1 - .02, -y + .02, zp), (x1 - .02, y - .02, zp), (xa, y - .02, zp)])
        zt = float(c.Z(31.6))
        out += instruments(m, v, c, c.X(.72), zt - .10, (c.X(.35), -w + .12, c.Z(31.1)))
        for s in BOTH:
            flood(m, f"tower_top_{'l' if s > 0 else 'r'}", (x1 + .12, s * y * .8, zp - .25), (.9, s * .1, -1.0), arm=(x1 - .06, s * y * .8, zp - .03))
            flood(m, f"tower_low_{'l' if s > 0 else 'r'}", (c.X(2.1) + .32, s * w * .7, c.Z(13.2)), (.75, s * .12, -1.0), arm=(c.X(1.85), s * w * .7, c.Z(13.2) + .1))
    return out


def balcony(v, c) -> list:
    """The cab's platform beside the box tower with its white parapet; the way up is inside the tower."""
    Xc, out, k = c.X, [], c.k
    zp = c.zs[3] - CAB_FLOOR - .06
    w = c.look.r * c.ky
    x0, x1 = Xc(.15), Xc(c.look.cab[0]) + 1.0
    y0, y1 = c.look.cab[1] * c.ky - 1.05, c.look.cab[1] * c.ky + .92
    xt = Xc(1.70)
    out += grate("CAB PLATFORM", x0, x1, y0, y1, zp, .08, RAILS)
    if not near():
        return out + [rbox("CAB PLATFORM", "white", (x1 - x0, y1 - y0, .10), ((x0 + x1) / 2, (y0 + y1) / 2, zp - .05), 0, 0)]
    out += grate("CAB PLATFORM", x0, xt, y1, -w - .005, zp, .08, RAILS)
    e = .02
    for a, b in (((x0, y1 + .3), (x0, y0)), ((x0, y0), (x1, y0)), ((x1, y0), (x1, y1))):      # the parapet: sheet below, rails above it
        A, B = np.array([*a, zp + .28]), np.array([*b, zp + .28])
        out.append(bar("PARAPET", "white", A, B, .66, e, (0, 0, 1.0)))
    out += railing([(x0, y1 + .3, zp), (x0, y0, zp), (x1, y0, zp), (x1, y1, zp)], 1.1, "white", toe=False)
    for x in (x0 + .25, xt - .25):                                    # what carries it, from the tower's side
        out += [rbox("PLATFORM BEAM", "white", (.14, -w - y0, .20), (x, (-w + y0) / 2, zp - .19), 0, 0), bar("PLATFORM ARM", "white", (x, -w + .02, zp - 1.9 * k ** .5), (x, y0 + .7, zp - .26), .12, .12, (1.0, 0, 0))]
        zb = zp - 1.9 * k ** .5                                       # its foot: a plate welded to the tower, the strut between two gussets; one for the beam above
        out += [rbox("PLATFORM FOOT", "white", (.40, .035, h), (x, -w - .0125, z), 0, 0) for z, h in ((zb + .06, .62), (zp - .19, .40))]
        g = [(-w - .02, zb - .17), (-w - .02, zb + .32), (-w - .14, zb + .36), (-w - .30, zb + .26), (-w - .20, zb + .02)]
        out += [X.slab("PLATFORM FOOT", "white", K._ccw(np.array(g)), FRONT, *sorted((x + q * .062, x + q * .080)), 0) for q in BOTH]
    out += [rbox("PLATFORM BEAM", "white", (x1 - x0, .12, .16), ((x0 + x1) / 2, y, zp - .17), 0, 0) for y in (y0 + .08, y1 - .08)]
    q = rounded([(-.36, .02), (.36, .02), (.36, 1.95), (-.36, 1.95)], .08, pick(4, 1, 1))      # the door from the tower
    out += [X.slab("TOWER DOOR", "white", q, SIDE, -w - .035, -w + .005, .008 if K.close() else 0, seg=1).moved(t=(Xc(.95), 0, zp)), rbox("HANDLE", "zinc", (.05, .05, .16), (Xc(.95) + .27, -w - .055, zp + 1.0), .01, 1)]
    return out


def leaning_weight(v, c) -> Model:
    """Plates behind the box house that lean with its rear wall, striped at their low corners."""
    Z, y, out = c.Z, c.Y(3.30), []
    zs = (5.55, 6.75, 7.75, 8.75, 9.75)
    a = lambda z: float(np.interp(z, (5.55, 6.05, 9.75), (-4.95, -5.27, -4.78)))      # noqa: E731
    b = lambda z: float(np.interp(z, (5.55, 9.75), (-6.55, -5.75)))      # noqa: E731
    for i, (p, q) in enumerate(zip(zs, zs[1:])):
        o = [tuple(c.P(b(p), p)), *([tuple(c.P(a(p), p)), tuple(c.P(a(6.05), 6.05))] if i == 0 else [tuple(c.P(a(p), p))]), tuple(c.P(a(q), q - .012)), tuple(c.P(b(q), q - .012))]
        out.append(X.slab("COUNTERWEIGHT", MAST, K._ccw(np.array(o)), SIDE, -y, y, .03 if K.close() else 0, seg=1))
        if near():
            for s in BOTH:
                x = (a((p + q) / 2) + b((p + q) / 2)) / 2
                out.append(X.turned("LIFTING PIN", "castiron", [(0, 0), (.075, 0), (.075, .10), (.10, .10), (.10, .13), (0, .13)] if s > 0 else [(0, -.13), (.10, -.13), (.10, -.10), (.075, -.10), (.075, 0), (0, 0)], pick(16, 8, 4)).moved(t=(c.X(x), s * y, Z((p + q) / 2 + .1))))
    if near():
        for s in BOTH:                                                # the stripes
            o = np.array([c.P(b(5.6) + .05, 5.62), c.P(a(5.6) - .05, 5.62), c.P(a(6.6) - .05, 6.68), c.P(b(6.6) + .05, 6.68)])
            m = o.mean(0)
            w = K.plane((m[0], s * (y + .001), m[1]), (-s, 0, 0), (0, 0, 1.0))
            out.append(X.stripes("STRIPES", [(-s * (p[0] - m[0]), p[1] - m[1]) for p in o], w, .13, 1.0, ("signal", "black"), .002))
        out += [rbox("REFLECTOR", "lens_red", (.012, .30, .08), (c.X(b(6.2)) - .004, s * (y - .5), Z(6.2)), 0, 0) for s in BOTH]
    lo, hi = c.P(-6.55, 5.55), c.P(-4.86, 9.75)
    return Model(X.flat(out), boxes=[((hi[0] - lo[0], 2 * y, hi[1] - lo[1]), ((lo[0] + hi[0]) / 2, 0, (lo[1] + hi[1]) / 2))])


def roof_things(v, c) -> list:
    """The engine's coolers on the box house's roof, its exhausts, a cabinet."""
    Xc, Y, k, z = c.X, c.Y, c.k, c.Z(9.15) - .01
    out = []
    x0, x1, y0, y1, h = Xc(-1.9), Xc(1.4) - .6 * k, Y(1.62), Y(2.85), .72 * k
    out.append(rbox("COOLER HOUSE", "grey", (x1 - x0, y1 - y0, h), ((x0 + x1) / 2, (y0 + y1) / 2, z + h / 2), .03, pick(1, 0, 0)))
    if near():
        out += X.louvres("COOLER SLATS", x0 + .10, x1 - .10, z + .10, z + h - .12, pick(8, 4, 2), y1 + .012, 1, .06, mat="blackpaint")
        for f in (.27, .73):                                          # two fans that blow up
            x, y, r = x0 + (x1 - x0) * f, (y0 + y1) / 2, .46 * k
            out += [revolve("FAN RING", "galv", [(r - .03, z + h - .01), (r, z + h - .01), (r, z + h + .12), (r - .03, z + h + .12)], pick(28, 12, 6), "z", closed=True).moved(t=(x, y, 0)), revolve("FAN", "dark", [(0, z + h + .004), (r - .03, z + h + .004), (r - .03, z + h + .008), (0, z + h + .008)], pick(24, 10, 6), "z").moved(t=(x, y, 0))]
            if K.close():
                out += [bar("FAN GUARD", "galv", (x - r * math.cos(t), y - r * math.sin(t), z + h + .11), (x + r * math.cos(t), y + r * math.sin(t), z + h + .11), .010, .010, (0, 0, 1.0)) for t in np.radians((0, 30, 60, 90, 120, 150))]
    for x in (-1.75, -1.35) if near() else (-1.55,):
        q, yy, z2 = Xc(x), -Y(1.95), z + 1.75 * k
        out += [tube("EXHAUST", "galv", [(q, yy, z - .02), (q, yy, z2)], .085 * k, pick(20, 9, 4)), revolve("EXHAUST", "castiron", [(0, z + .25 * k), (.15 * k, z + .29 * k), (.15 * k, z2 - .45 * k), (0, z2 - .4 * k)], pick(20, 9, 4), "z").moved(t=(q, yy, 0)),
                revolve("EXHAUST", "dark", [(0, z2 + .001), (.07 * k, z2 + .001), (.07 * k, z2 + .004), (0, z2 + .004)], pick(16, 8, 3), "z").moved(t=(q, yy, 0))]
    out.append(rbox("CABINET", "white", (.9 * k, .55 * k, .75 * k), (Xc(.35), -Y(2.3), z + .375 * k), .02, pick(1, 0, 0)))
    if near():
        out += [rbox("DOOR GAP", "dark", (.010, .006, .62 * k), (Xc(.35), -Y(2.3) - .276 * k, z + .375 * k), 0, 0), rbox("HANDLE", "blackpaint", (.03, .03, .12), (Xc(.35) + .10, -Y(2.3) - .29 * k, z + .38 * k), .006, 1)]
    return out


# the beams that slide: a box right across each end of the carriage, a middle length in it, the last one with the foot's sleeve
def slides(v):
    """(foot from the middle along and across, how far it goes in, the box's end, the lengths' inner ends when they are in, scale, its middle's height)."""
    n = dict(v.n)
    f, W, S = n["foot"] / 2, v.width / 2 - .05, n["spine"] / 2
    q = min(1.0, n["k"] ** .5)
    return f, f - (v.width / 2 + .14 + n["padw"] / 2), W, S + .06, q, 1.72 + .43 + .52 * q


def hollow(name, mat, x0, x1, wide, high, t) -> list:
    """A box beam along x that is open at its ends."""
    if not near():
        return [rbox(name, mat, (x1 - x0, wide, high), ((x0 + x1) / 2, 0, 0), 0, 0)]
    L, x = x1 - x0, (x0 + x1) / 2
    return [rbox(name, mat, (L, wide, t), (x, 0, s * (high - t) / 2), .005 if K.close() else 0, 1) for s in BOTH] + [rbox(name, mat, (L - .01, t, high - 2 * t + .002), (x, s * (wide / 2 - t / 2 - .015), 0), 0, 0) for s in BOTH]


def cross_boxes(v, c) -> list:
    f, _t, W, _i, q, z = slides(v)
    out, S = [], c.n["spine"] / 2
    for s in BOTH:
        for e in BOTH:
            R = np.array([[0, e, 0], [-e, 0, 0], [0, 0, 1.0]]).T            # along x -> along e y
            at = (c.x0 + s * f, 0, z)
            out += [p.moved(R, at) for p in hollow("CROSS BOX", STEEL, S - .02, W, 1.04 * q, .98 * q, .035)]
            if near():
                out += [p.moved(R, at) for p in (rbox("CROSS BOX", STEEL, (.05, 1.10 * q, .06), (W - .025, 0, k * .49 * q + k * .01), 0, 0) for k in BOTH)]
                o = K.plane((c.x0 + s * (f + .515 * q), e * (S + W) / 2, z), (0, s, 0), (0, 0, 1.0))
                out.append(X.stripes("STRIPES", [(-(W - S) * .40, -.10 * q), ((W - S) * .40, -.10 * q), ((W - S) * .40, .10 * q), (-(W - S) * .40, .10 * q)], o, .10, 1.0, ("signal", "black"), .002) if s > 0 else None)
    return X.flat(out)


def slide_rig(v, base, c) -> Rig:
    f, t, W, i, q, z = slides(v)
    n, nodes, puts = c.n, [], []
    for a, sx in (("f", 1), ("r", -1)):
        for b, sy in (("l", 1), ("r", -1)):
            m, x = a + b, c.x0 + sx * f
            R = tuple(np.array([[0, sy, 0], [-sy, 0, 0], [0, 0, 1.0]]).T.ravel().tolist())
            come = lambda p, at: -(1 - p["out"] / 100) * t / 2        # noqa: E731
            nodes += [Node("beam_" + m, f"Support beam, {SIDES[a]} {SIDES[b]}", base, (x, sy * (i + t / 2), z), "slide", come, (0, float(sy), 0)),
                      Node("foot_" + m, f"Support beam's end, {SIDES[a]} {SIDES[b]}", "beam_" + m, (x, sy * f, z), "slide", come, (0, float(sy), 0)),
                      Node("pad_" + m, f"Foot, {SIDES[a]} {SIDES[b]}", "foot_" + m, (x, sy * f, 0.0), "slide", lambda p, at: (1 - p["legs"] / 100) * UP, (0, 0, 1.0))]
            puts += [Put("port_mhc_slide", {"long": round(W - i + .07, 3), "wide": round(1.04 * q - .115, 3), "high": round(.98 * q - .082, 3)}, "beam_" + m, (x, sy * (i + t / 2), z), "leg", (1, 1), R),
                     Put("port_mhc_sleeve", {"long": round(f - t - i - .04, 3), "wide": round(1.04 * q - .22, 3), "high": round(.98 * q - .154, 3), "drop": round(z, 3)}, "foot_" + m, (x, sy * f, z), "leg", (1, 1), R),
                     Put("port_mhc_pad", {"long": n["padl"], "wide": n["padw"], "high": 1.45}, "pad_" + m, (x, sy * f, 0.0), "leg", (sx, sy))]
    return Rig([OUT, DOWN], nodes, puts + forks(v), marks=outermost(v, c, base))


def slide(v):
    """A support beam's middle length, x outwards from its inner end."""
    out = hollow("BEAM", STEEL, 0, v.long, v.wide, v.high, .03)
    if near():
        out += [rbox("BEAM", STEEL, (.04, v.wide + .03, .045), (v.long - .02, 0, s * v.high / 2), 0, 0) for s in BOTH]
    return out


def sleeve(v):
    """The end of a support beam with its foot's square sleeve, 0 = the foot's middle at the beam's height, x outwards."""
    a, z0, z1 = .31, 1.02 - v.drop, 1.72 + .43 + 1.15 - v.drop
    out = [rbox("BEAM", STEEL, (v.long - a + .02, v.wide, v.high), (-(v.long + a) / 2, 0, 0), .012, pick(1, 0, 0)), rbox("FOOT SLEEVE", STEEL, (2 * a, 2 * a, z1 - z0), (0, 0, (z0 + z1) / 2), .02, pick(1, 0, 0))]
    if near():
        out += [rbox("FOOT SLEEVE", STEEL, (2 * a + .07, 2 * a + .07, .05), (0, 0, z), .008, pick(1, 0, 0)) for z in (z0 + .03, z1 - .03)]
        out += [X.turned("FOOT CAP", "castiron", [(0, 0), (.17, 0), (.17, .05), (.13, .10), (0, .10)], pick(20, 8, 5)).moved(np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]), (0, 0, z1))]
        h = (z1 - z0) * .40
        for u, w in (((1.0, 0, 0), (0, 1.0, 0)), ((0, 1.0, 0), (-1.0, 0, 0)), ((0, -1.0, 0), (1.0, 0, 0))):      # the stripes that say: mind the foot
            for q in BOTH:
                o = [(0, -h), (q * .27, -h), (q * .27, h), (0, h)]
                out.append(X.stripes("STRIPES", o if q > 0 else o[::-1], K.plane(tuple(np.array(u) * (a + .001) + (0, 0, (z0 + z1) / 2)), w, (0, 0, 1.0)), .14, float(q), ("signal", "black"), .002))
        if K.close():
            out.append(tube("HOSE", "hose", [(-v.long * .5, v.wide * .30, v.high / 2 + .02), (-a - .15, v.wide * .30, v.high / 2 + .03), (-a - .05, v.wide * .30, v.high / 2 + .20), (-a + .02, .12, z1 - .15)], .018, 7))
    return X.flat(out)


# --------------------------------------------------------------------------------------------- the boom
def stations(c) -> list:
    """Where the boom's bays end, metres from its pin, a list for each of its lengths; the first ends at the knee."""
    L, a = c.boom, c.look.knee[0] * c.boom / 48.0
    first_ = [0, .20 * a, .47 * a, .74 * a, a]
    n = 4
    e = np.linspace(a, L * .955, n + 1)
    return [first_] + [list(np.linspace(p, q, 5)) for p, q in zip(e, e[1:])]


def lattice(v):
    """One length of the boom: four tubes and what ties them. ``sizes`` = (station, half width, depth) x n, then its number and the scale."""
    q = np.array(v.sizes[:-2]).reshape(-1, 3)
    i, k = int(v.sizes[-2]), v.sizes[-1]
    out, x0 = [], q[0, 0]
    rc, rl = (.112 if i < 3 else .095) * k ** .7, (.048 if i < 3 else .042) * k ** .7
    T = {s: np.array([(x - x0, s * w, 0) for x, w, d in q]) for s in BOTH}
    B = {s: np.array([(x - x0, s * w * (.96 if i else 1), -d) for x, w, d in q]) for s in BOTH}
    rod_ = lambda name, a, b, r: tube(name, v.part, [tuple(a), tuple(b)], r, pick(7, 4, 3), caps=False) if K.light() else tube(name, v.part, [tuple(a), tuple(b)], r, pick(7, 4, 3))       # noqa: E731
    for s in BOTH:
        for P in (T[s], B[s]):
            if i == 0 and P is B[s]:
                P = P.copy()
                P[0] = (.05 * k, s * q[0, 1], -.04 * k)
            out.append(tube("BOOM CHORD", v.part, [tuple(p) for p in ((P[0], P[-1]) if not K.close() else P)], rc, pick(14, 7, 4)))
    if not near():
        for s in BOTH:
            out.append(rod_("BOOM LACING", T[s][0], B[s][-1], rl))
        return out
    m = len(q) - 1
    for j in range(m + 1):
        if i == 0 and j == 0:
            continue
        for s in BOTH:                                                # upright in the sides, across above and below
            out.append(rod_("BOOM LACING", T[s][j], B[s][j], rl))
        if j % 2 == 0 or K.close():
            out += [rod_("BOOM LACING", T[1][j], T[-1][j], rl), rod_("BOOM LACING", B[1][j], B[-1][j], rl)]
    for j in range(m):
        for s in BOTH:
            if i == 0 and j == 0:
                continue
            a, b = (T[s][j], B[s][j + 1]) if j % 2 else (B[s][j], T[s][j + 1])
            out.append(rod_("BOOM LACING", a, b, rl))
        z = 1 if j % 2 else -1
        if not (i == 0 and j == 0):
            out += [rod_("BOOM LACING", B[z][j], B[-z][j + 1], rl), rod_("BOOM LACING", T[-z][j], T[z][j + 1], rl)]
    if K.close():                                                     # the plates where the tubes meet, the flanges between two lengths
        for s in BOTH:
            for P in (T[s], B[s]):
                e = P[-1]
                out.append(tube("BOOM JOINT", v.part, [tuple(e - (.09 * k, 0, 0)), tuple(e + (.09 * k, 0, 0) if i < 4 else e)], rc * 1.45, 12))
    if i == 0:                                                        # the foot: plates to the pins
        w = q[0, 1]
        for s in BOTH:
            x1, d1 = q[1, 0] * 1.05, q[1, 2] * 1.05
            o = rounded([(-.26 * k, .20 * k), (.10 * k, .30 * k), (x1, .04 * k), (x1 * .80, -d1 * .62), (x1, -d1), (.05 * k, -.32 * k), (-.26 * k, -.22 * k)], [.2 * k, .1 * k, .02, .3 * k, .02, .15 * k, .2 * k], pick(6, 2, 1))
            y = s * (w + .02)
            out.append(X.slab("BOOM FOOT", v.part, K._ccw(np.asarray(o)), SIDE, y - .03, y + .03, .006 if K.close() else 0, seg=1))
            out += X.boss("BOOM EYE", (0, y, 0), .12, .27 * k, 0, v.part)
            out += X.pin("BOOM PIN", (0, y, 0), .17, .15 * k, side=(s,), keeper=s)
    return out


def boom_ladder(v):
    """The ladder that lies in the boom, for one of its lengths: between its lower tubes and its upper ones, on the left."""
    a, b = np.array(v.sizes[:3]), np.array(v.sizes[3:6])
    if v.level == "light":
        return []
    d, out = b - a, []
    L = float(np.linalg.norm(d))
    for s in BOTH:
        out.append(bar("BOOM LADDER", RAILS, a + (0, s * .20, 0), b + (0, s * .20, 0), .012, .05))
    for t in np.arange(.15, L, pick(.30, .75, 1)):
        p = a + d * t / L
        out.append(rod("BOOM LADDER", RAILS, p - (0, .20, 0), p + (0, .20, 0), .012, 5, 3))
    return out


def boom_plate(v):
    """The box between the boom's upper tubes where the cylinder holds it. 0 = the cylinder's pin."""
    w, up, k = v.wide, v.high, v.sizes[0]
    out = [rbox("BOOM BOX", v.part, (1.7 * k, 2 * w - .10, .80 * k), (0, 0, -up + .12 * k - .40 * k), .015, pick(1, 0, 0))]
    for s in BOTH:
        out.append(X.slab("CYLINDER EAR", v.part, rounded([(-.42 * k, -up + .10 * k), (.42 * k, -up + .10 * k), (.17 * k, .17 * k), (-.17 * k, .17 * k)], [.02, .02, .17 * k, .17 * k], pick(6, 2, 1)), SIDE, *sorted((s * .34 * k, s * .41 * k)), .006 if K.close() else 0, seg=1))
    if near():
        out += X.pin("CYLINDER PIN", (0, 0, 0), .46 * k, .11 * k)
        out += [bar("BOOM RIB", v.part, (x, -w + .1, -up + .13 * k), (x, w - .1, -up + .13 * k), .02, .05, (1.0, 0, 0)) for x in (-.78 * k, 0, .78 * k)]
    if v.sizes[1] < 0:                                                # held from below: the same turned over
        out = [p.moved(np.diag([1.0, -1.0, -1.0])) for p in X.flat(out)]
    return out


def boom_head(v):
    """The boom's end: the box with the rope wheels, a railing, the lamp for aircraft. 0 = the wheels' middle, x on along the boom."""
    w, d, r, k = v.wide, v.high, v.r, v.sizes[0]
    back, up = v.sizes[1], v.sizes[2]                                 # how far behind it begins, how far the upper tubes lie below the wheels' middle
    out = []
    g = .25 * k ** .5                                                 # each pair of cheeks stands so far to both sides of its wheels
    zl = -up - d - .04
    o = rounded([(-back - .35 * k, zl), (-back - .35 * k, -up + .08 * k), (-.95 * k, -up + .12 * k), (-.24 * k, r * .66), (.22 * k, r * .66), (.36 * k, -.05 * k), (.20 * k, zl + .30 * d), (-.35 * k, zl)], [.02, .02, .3 * k, .2 * k, .2 * k, .3 * k, .15 * k, .15 * k], pick(4, 1, 1))
    y0 = v.sizes[3]                                                   # the ropes' distance from the middle
    for s in BOTH:
        for y in (y0 - g, y0 + g) if near() else (y0 + g,):
            out.append(X.slab("BOOM HEAD", v.part, K._ccw(np.asarray(o)), SIDE, *sorted((s * y, s * (y + .025))), .005 if K.close() else 0, seg=1))
        out.append(rbox("BOOM HEAD", v.part, (back * .55, 2 * g, .02), (-back * .95, s * y0, -up + .08 * k), 0, 0))
        out.append(X.slab("BOOM HEAD", v.part, [(-back - .30 * k, zl + .02), (-.36 * k, zl + .02), (-.95 * k, -up - .02), (-back - .30 * k, -up - .02)], SIDE, s * y0 - g, s * y0 + g, 0))
        for q in BOTH if near() else ():
            out += sheave("HEAD WHEEL", 0, s * y0 + q * v.sizes[4], 0, r, .10 * k ** .5, holes=q == s)
        if not near():
            out += sheave("HEAD WHEEL", 0, s * y0, 0, r, .10 * k ** .5 + 2 * v.sizes[4])
        out.append(tube("HEAD AXLE", "castiron", [(0, s * y0 - .32 * k ** .5, 0), (0, s * y0 + .32 * k ** .5, 0)], r * .205, pick(14, 7, 4)))
    out.append(X.slab("BOOM HEAD", v.part, [(-back - .3 * k, zl + .06), (-.5 * k, zl + .06), (-.75 * k, -up), (-back - .3 * k, -up)], SIDE, -(y0 - g), y0 - g, 0))
    if near():
        y1 = y0 + .25 * k ** .5 + .05
        for s in BOTH:
            out += railing([(-back - .3 * k, s * (y1 - .02), -up - .05), (-.95 * k, s * (y1 - .02), -up - .05)], .9, toe=False)
        p = np.array((-back * .9, 0, -up - .06))
        out += [rod("LAMP POST", RAILS, p, p + (0, 0, 1.5 * k), .02), revolve("AIRCRAFT LAMP", "lens_red", [(0, .18), (.05, .17), (.07, .12), (.07, -.02), (0, -.02)], pick(14, 7, 4), "z").moved(t=p + (0, 0, 1.5 * k))]
    return out


def boom_lamp(v):
    m = Model([])
    flood(m, v.part, (0, 0, 0), tuple(v.points[0]))
    if near():
        m.parts.append(rod("LAMP ARM", RAILS, (0, 0, .05), tuple(v.points[1]), .025, 7, 4))
    return m


def shaped(make):
    """A shape drawn with the kit."""
    return drawn(lambda v: make(v))


# --------------------------------------------------------------------------------------------- ropes
def tangent(c1, r1, c2, r2, upper=1):
    """Where a rope touches two wheels it runs over from the first to the second (x, z): both on its left (``upper`` 1) or its right."""
    c1, c2 = np.asarray(c1, float), np.asarray(c2, float)
    d = c2 - c1
    D = float(np.linalg.norm(d))
    u = d / D
    n = np.array([-u[1], u[0]]) * upper
    s = (r1 - r2) / D
    q = n * math.sqrt(max(1 - s * s, 0)) + u * s
    return c1 + q * r1, c2 + q * r2, math.degrees(math.atan2(q[1], q[0]))


def wrapped(c, r, a, b, n=7):
    """Round a wheel from the heading ``a`` to ``b`` degrees."""
    t = np.radians(np.linspace(a, b, n))
    return [(c[0] + r * math.cos(q), c[1] + r * math.sin(q)) for q in t]


MOVES = (Move("raise", "Boom at", 12.0, 84.0, "°", .5, 58.0), Move("drop", "Hook down", 0.0, 75.0, "m", .1, 8.0))
FALL = .72                                                            # half the distance between the ropes to the hook's two ends


def boom_rig(v, base) -> Rig:
    c = crane(v)
    (px, pz), k, L = c.pin, c.k, c.boom
    hx, hz, hr = c.head
    wx, wz, wr = c.wheel
    hy, dy = FALL * k ** .5, .085 * k ** .5
    H = (px + hx, 0.0, pz + hz)
    top = 2.5 * k ** .5                                               # the hook's rockers below the wheels' middle when it is all the way up
    B, E = (px, 0.0, pz), (px + hx + hr, 0.0, pz + hz - top)
    nodes = [Node("boom", "Boom", base, B, "y", lambda p, at: p["raise"]), Node("head_rope", "Head wheels' ropes", "boom", H, "y", lambda p, at: -p["raise"]),
             Node("hook", "Hook", "head_rope", E, "slide", lambda p, at: p["drop"], (0.0, 0.0, -1.0))]
    tall = {q: getattr(v, q) for q in ASKS}
    puts = [Put("port_mhc_tower", tall, base, kind="body"), Put("port_mhc_stairs", tall, base, kind="cab")]
    for i, st in enumerate(stations(c)):
        q = []
        for s in st:
            q += [round(s, 3), *(round(a, 3) for a in c.sides(s))]
        puts.append(Put("port_mhc_lattice", {"sizes": (*q, i, k), "part": c.look.paint}, "boom", (px + st[0], 0, pz), "arm"))
        if not (i == 0):
            (w0, d0), (w1, d1) = c.sides(st[0]), c.sides(st[-1])
            puts.append(Put("port_mhc_boom_ladder", {"sizes": tuple(round(a, 3) for a in (0, w0 * .45, -d0 + .16, st[-1] - st[0], w1 * .45, -d1 + .16))}, "boom", (px + st[0], 0, pz), "arm"))
    s, up = c.look.ram[2] * L / 48.0, c.look.ram[3] * k               # below the boom: so far under its lower tubes
    down = 0 if up > 0 else c.sides(s)[1]
    R = ((px + s, 0.0, pz + up - down), (c.X(c.look.ram[0]), 0.0, c.Z(c.look.ram[1])))
    puts.append(Put("port_mhc_boom_plate", {"wide": round(c.sides(s)[0], 3), "high": round(abs(up), 3), "sizes": (k, 1.0 if up > 0 else -1.0), "part": c.look.paint}, "boom", R[0], "arm"))
    w, d = c.sides(L * .955)
    puts.append(Put("port_mhc_boom_head", {"wide": round(w, 3), "high": round(d, 3), "r": round(hr, 3), "sizes": (k, round(L * .045, 3), round(hz, 3), round(hy, 3), round(dy, 3)), "part": c.look.paint}, "boom", H, "arm"))
    for j, f in enumerate((.40, .74)):
        for q in BOTH:
            w, d = c.sides(L * f)
            y = q * (w + .55)
            puts.append(Put("port_mhc_boom_lamp", {"part": f"boom_{j}_{'l' if q > 0 else 'r'}", "points": ((.35, 0.0, -1.0), (0.0, -q * .60, .30))}, "boom", (px + L * f, y, pz - .30), "arm"))
    rams = [Ram("luff", "Boom cylinder", (base, R[1]), ("boom", R[0]), round(.235 * k, 3))]
    dx, dz = c.X(c.look.winch[0]), c.Z(c.look.winch[1])
    dr, y0 = .42 * k ** .5, Y1(c, c.look.rope)
    rr = round(.016 * k ** .5, 4)
    lines = []

    def main(at, p, s, q):
        """From the drum over the tower's wheel to the boom's head and down over its wheel."""
        h = at("boom", H, base)
        h = (float(h[0]), float(h[2]))
        a0, a1, _ = tangent((dx, dz), dr * 1.03, (wx, wz), wr)
        b0, b1, e = tangent((wx, wz), wr, h, hr)
        ya, yb = s * y0 + q * Y1(c, ROPE), s * hy + q * dy
        out = [(a0[0], ya, a0[1]), (a1[0], ya, a1[1])]
        g = math.degrees(math.atan2(a1[1] - wz, a1[0] - wx))
        out += [(x, ya, z) for x, z in wrapped((wx, wz), wr, g, e, 6)[1:]]
        out += [(x, yb, z) for x, z in wrapped(h, hr, e, 0.0, 7)]
        return out

    def back(at, p, s, q):
        """The part that goes back from the head to the tower, below the first one."""
        h = at("boom", H, base)
        a, b, _ = tangent((wx, wz), wr * .97, (float(h[0]), float(h[2])), hr * .97, -1)
        return [(a[0], s * y0 + q * Y1(c, ROPE), a[1]), (b[0], s * hy + q * dy, b[1])]
    for s in BOTH:
        for j, q in enumerate(BOTH):
            t = f"{'l' if s > 0 else 'r'}{j + 1}"
            lines += [Line(f"hoist_{t}", "Hoist rope", base, lambda at, p, s=s, q=q: main(at, p, s, q), "rope", {"r": rr}, False),
                      Line(f"back_{t}", "Hoist rope, back to the tower", base, lambda at, p, s=s, q=q: back(at, p, s, q), "rope", {"r": rr}, False),
                      Line(f"fall_{t}_rope", "Hoist rope to the hook", "head_rope", lambda at, p, s=s, q=q: [(H[0] + hr, s * hy + q * dy, H[2]), tuple(np.add(at("hook", E, "head_rope"), (0, s * hy + q * dy, 0)))], "rope", {"r": rr}, False)]
    lo, hi = c.raises()
    high = pz + (hx) * math.sin(math.radians(lo)) - top - 2.6
    moves = [replace(MOVES[0], lo=lo, hi=hi, rest=58.0), Move("drop", "Hook down", 0.0, round(high + 4.0, 1), "m", .1, 8.0)]
    marks = [("boom", (px + L * f, q * c.sides(L * f)[0], pz - c.sides(L * f)[1])) for f in (.2, .6, .95) for q in BOTH]
    marks += [("boom", (H[0] + hr * 1.06 * math.cos(q), y, H[2] + hr * 1.06 * math.sin(q))) for q in np.radians((0, 45, 90, 180, 270)) for y in (-hy - .3 * k, hy + .3 * k)]
    marks += [(base, (c.X(-.1), 0.0, v.top + .1)), (base, (c.X(0), 0.0, c.Z(31.1) + 3.4 * k)), *((base, (c.X(-6.78), q * c.Y(3.3), c.Z(9.0))) for q in BOTH)]
    return Rig(moves, nodes, puts, rams, lines, ("hook", E), marks, [])


def boom_work(v):
    return {}, []


RIG_ASKS = (*ASKS, "tyre_r", "tyre_w")
CHASSIS = (*ASKS, "tyre_r", "tyre_w")
MODULES = (
    Body("port_mhc", "House with long covers", house, asks=ASKS, base="port_mhc_carriage", weight=5),
    Shape("port_mhc_tower", "Tower", tower, asks=ASKS), Shape("port_mhc_stairs", "Stairs and platforms", stairs, asks=ASKS),
    Shape("port_mhc_carriage", "Carriage", carriage, asks=CHASSIS),
    Weight("port_mhc_weight", "Counterweight in blocks", weight, asks=ASKS),
    Drive("port_mhc_diesel", "Diesel", diesel, asks=ASKS),
    Place("port_mhc_cab", "Cab half way up the tower", tall_cab(GLASS_CAB), asks=("floor", "seat", "room", "doors"), roof=False, high=lambda v: v.floor + CAB_HIGH, gives=("roof", "door"), weight=5),
    Place("port_mhc_cab_box", "White cab on a balcony", tall_cab(WHITE_CAB, False), asks=("floor", "seat", "room", "doors"), roof=False, high=lambda v: v.floor + CAB_HIGH, gives=("roof", "door"), weight=2),
    Run("port_mhc_sets", "Wheel sets with four tyres, all steered", None, asks=("n", "wheelbase", "width", "tyre_r", "tyre_w", "rear_r", "rear_w", "steer"), wheels=rows, steers=("all",), angle={"all": 45.0}, shapes={"wheel": "port_mhc_wheels", "axle": "port_mhc_cross"}),
    Shape("port_mhc_wheels", "Wheel set", shaped(wheel_set), asks=("tyre_r", "tyre_w", "tyre", "driven")),
    Shape("port_mhc_fork", "Wheel set's fork", shaped(fork), asks=("high", "r")),
    Shape("port_mhc_cross", "Cross tube", cross_pipe, asks=("track",)),
    Legs("port_mhc_feet", "Four beams that swing out", None, asks=RIG_ASKS, room=lambda v: 0.0, pairs=0, rig=leg_rig, moves=(OUT, DOWN), gives=("legs",)),
    Shape("port_mhc_beam", "Support beam", beam, asks=("long", "high", "drop", "wide")), Shape("port_mhc_pad", "Foot", pad, asks=("long", "wide", "high")),
    Arm("port_mhc_boom", "Lattice boom", None, asks=ASKS, work=boom_work, rig=boom_rig, moves=MOVES, head="hook", gives=("on_ropes",), stands={"half": {"raise": .5, "drop": .3}, "up": {"raise": 1.0, "drop": .1}, "out": {"raise": .05, "drop": .3}}),
    Arm("port_mhc_boom_box", "Lattice boom on a box tower, cylinder below", None, asks=ASKS, work=boom_work, rig=boom_rig, moves=MOVES, head="hook", gives=("on_ropes",), stands={"half": {"raise": .5, "drop": .3}, "up": {"raise": 1.0, "drop": .1}, "out": {"raise": .05, "drop": .3}}),
    Shape("port_mhc_slide", "Support beam's middle length", shaped(slide), asks=("long", "wide", "high")), Shape("port_mhc_sleeve", "Support beam's end", shaped(sleeve), asks=("long", "wide", "high", "drop")),
    Shape("port_mhc_lattice", "A length of the boom", shaped(lattice), asks=("sizes", "part")), Shape("port_mhc_boom_ladder", "Ladder in the boom", shaped(boom_ladder), asks=("sizes",)),
    Shape("port_mhc_boom_plate", "Boom's box", shaped(boom_plate), asks=("wide", "high", "sizes", "part")), Shape("port_mhc_boom_head", "Boom's head", shaped(boom_head), asks=("wide", "high", "r", "sizes", "part")),
    Shape("port_mhc_boom_lamp", "Floodlight on the boom", drawn(boom_lamp), asks=("part", "points")))
