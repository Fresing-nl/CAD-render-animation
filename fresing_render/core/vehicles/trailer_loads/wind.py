"""Parts of a wind turbine as loads (task 0884n): a blade, a piece of a tower, made from numbers (``core/vehicles/wind_loads.py``). x = 0 the round end, z = 0 its axis."""
from __future__ import annotations

import math

from dataclasses import replace

import numpy as np

from .. import wind_loads as W
from ..kit import part, revolve as turned
from ..spec import Field, Number, Option
from ..trailer_bodies import _wind as K
from ..trailer_chassis._kit import Bench, loft, revolve
from ..trailer_frame import Load
from ..wind_loads import carried

WHITE = "plate_white"


def _blade(v) -> W.Blade:
    return W.Blade(v.length or 62.0, v.root or 0.0, v.chord or 0.0, v.bend)


def _hold(b) -> float:
    return W.REST * b.long


def blade(v):
    """The skin with its thin trailing edge, the root's laminate with its bolts, a lid inside, the lightning tip, a dark comb at the trailing edge, covers."""
    s, b = Bench(v), _blade(v)
    hold = v.rest_at or _hold(b)
    n = v.pick(80, 48, 12)
    R = b.skin(b.places(v.pick(72, 40, 10)), n, hold) * [-1, 1, 1]
    s.add(loft("BLADE", WHITE, R, False, 30.0))
    tip = R[-1]
    s.add(loft("BLADE TIP", "alu", [R[-1], (R[-1] - tip.mean(0)) * .35 + tip.mean(0) - [.05, 0, 0]], True, 30.0))
    r = b.root / 2
    m = min(v.pick(80, 56, 14), 80)
    s.add(revolve("BLADE ROOT", "trim", [(r - .001, 0), (r - .001, .002), (r - .115, .002), (r - .115, -.45)], m, "x"))
    s.add(turned("ROOT LID", "grey", [(r - .114, -.44), (0, -.44)], m, "x"))
    if s.near:
        if v.cover != "root":
            K.nuts(s, "ROOT BOLT", "steel", int(round(2 * r * math.pi / .16)), r - .055, -.10, 0, 0, .015)
        s.add(revolve("ROOT BAND", "grey", [(r + .003, -.62), (r + .003, -.56)], m, "x"))                 # the mark that says which way is up
        for q in (.93, .97):                                          # what catches the lightning: a disc on each side
            P = b.skin([q * b.long], 48, hold)[0] * [-1, 1, 1]
            for k in (12, 36):
                c = P[k]
                side = 1 if c[1] > P[:, 1].mean() else -1
                s.add(revolve("LIGHTNING DISC", "steel", [(0, .004), (.035, .004), (.04, 0)] if side > 0 else [(0, -.004), (.035, -.004), (.04, 0)], 12).moved(t=c))
    if v.edge == "comb" and s.near:
        _comb(s, b, hold)
    if v.cover == "root":
        s.add(revolve("ROOT COVER", "tarp", [(0, .05), (r + .010, .05), (r + .012, -.38), (r + .002, -.40)], m, "x"))
        s.add(revolve("COVER BELT", "yellow_hose", [(r + .013, -.28), (r + .018, -.28), (r + .018, -.23), (r + .013, -.23)], m, "x", closed=True))
    _tip_mark(s, b, hold)
    parts = carried(s.m.parts, v.stands)
    if v.stands:
        M = W.along(v.stands)
        s.m.lamps = [replace(q, at=tuple((M[:3, :3] @ q.at + M[:3, 3]).tolist()), aim=tuple((M[:3, :3] @ q.aim).tolist())) for q in s.m.lamps]
    s.m.parts = parts
    far = b.skin([0, .05 * b.long, .21 * b.long, .5 * b.long, b.long * .998], 6, hold) * [-1, 1, 1]
    return s.ready((), carried([loft("w", WHITE, far, True, 60.0)], v.stands))


def _comb(s, b, hold):
    """Teeth at the trailing edge of the outer third: they make it quieter."""
    d = np.arange(.66 * b.long, .945 * b.long, .22 if s.v.level != "close" else .16)
    V, T = [], []
    for a, e in zip(d[:-1], d[1:]):
        P = b.skin([a, (a + e) / 2, e], 48, hold) * [-1, 1, 1]
        out = P[1, 0] - P[1].mean(0)
        out = out / np.linalg.norm(out) * float(b.wide((a + e) / 2)) * .11
        k = len(V)
        t = np.array([0, .004, 0])
        q = [P[0, 0], P[2, 0], P[1, 0] + out]
        V += [q[0] + t, q[1] + t, q[2] + t, q[0] - t, q[1] - t, q[2] - t]
        T += [(k, k + 1, k + 2), (k + 3, k + 5, k + 4)]
    V, T = np.array(V), np.array(T)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])[:, 1]
    T[f * np.where(np.arange(len(T)) % 2 == 0, 1, -1) < 0] = T[f * np.where(np.arange(len(T)) % 2 == 0, 1, -1) < 0][:, ::-1]
    s.add(part("BLADE COMB", "grey", V, T, 20))


def _tip(b, hold):
    """Where the board hangs: under the blade, just before its tip."""
    d = .985 * b.long
    P = b.skin([d], 24, hold)[0]
    return d, float(P[:, 1].mean()), float(P[:, 2].min())


def _tip_mark(s, b, hold):
    """The board and the red lamp that hang on what reaches out behind."""
    d, y, z = _tip(b, hold)
    s.tube("TIP STRAP", "black", [(d, y, z + .02), (d, y, z - .16)], .010, 6)
    s.box("TIP BOARD", WHITE, (d - .006, d + .006), (y - .21, y + .21), (z - .58, z - .16), .003, 0)
    for k in (-1, 0, 1) if s.near else ():
        q = np.array([[-.21, z - .58], [.21, z - .16]])
        a = y + .15 * k
        cs = K.cs_of([(a - .06 - .10, q[0, 1]), (a + .01 - .10, q[0, 1]), (a + .06 + .10, q[1, 1]), (a - .01 + .10, q[1, 1])]) ^ K.cs_of([(y - .208, z - .578), (y + .208, z - .578), (y + .208, z - .162), (y - .208, z - .162)])
        K.across(s, "TIP BOARD STRIPE", "lens_red", cs, d - .008, d + .008)
    s.lamp("TIP LAMP", "load_end", "tail", (.03, .09, .05), (d + .02, y, z - .62), (-1, 0, 0), .008, "lens_red")


def _blade_reach(v):
    b = _blade(v)
    f, r, half, low, high = W.reach(b, v.stands, v.rest_at or _hold(b))
    d, y, z = _tip(b, v.rest_at or _hold(b))                          # the board at its tip goes along
    P = np.array([(-d + i * .06, y + j * .22, z - k) for i in (-1, 1) for j in (-1, 1) for k in (0, .68)])
    if v.stands:
        M = W.along(v.stands)
        P = P @ M[:3, :3].T + M[:3, 3]
    return min(f, -P[:, 0].max()), max(r, -P[:, 0].min()), max(half, np.abs(P[:, 1]).max()), min(low, P[:, 2].min()), max(high, P[:, 2].max())


def tower(v):
    """The shell of rings welded together, a flange at each end with its holes, the ladder and a cable tray inside, a door in a lowest piece, covers."""
    s, t = Bench(v), _tower(v)
    n = v.pick(96, 56, 14)
    k = max(2, round(t.long / 2.9)) if v.level != "light" else 1
    prof = [(float(t.wide(d)) / 2, -d) for d in np.linspace(0, t.long, k + 1)]
    s.add(revolve("TOWER SHELL", WHITE, prof, n, "x", 60))
    if v.level != "light":
        s.add(turned("TOWER INSIDE", "trim", [(q - t.wall, d) for q, d in prof][::-1], n, "x", 60))
    else:                                                             # from afar: dark ends
        s.add(revolve("TOWER INSIDE", "dark", [(t.low / 2 - .15, -.12), (0, -.12)][::-1], n, "x"))
        s.add(turned("TOWER INSIDE", "dark", [(t.high / 2 - .15, -t.long + .12), (0, -t.long + .12)][::-1], n, "x"))
    for (r, d), look in ((prof[0], 1), (prof[-1], -1)):
        w = .20
        s.add(revolve("TOWER FLANGE", "steel", [(r + .002, d), (r - w, d), (r - w, d - look * .10), (r + .002, d - look * .10)], n, "x", 30, closed=True))
        if s.near:
            K.nuts(s, "FLANGE HOLE", "dark", int(round(2 * r * math.pi / .19)), r - w * .55, *((-d - .0015, -d + .02) if look > 0 else (-d - .02, -d + .0015)), 0, .021)
    if s.near:
        for r, d in prof[1:-1]:                                       # the weld between two rings
            s.add(revolve("TOWER WELD", "grey", [(r + .0005, d - .012), (r + .003, d - .004), (r + .003, d + .004), (r + .0005, d + .012)], n, "x", 60))
        r = min(t.low, t.high) / 2 - t.wall - .20
        for y in (.20, -.20):
            s.box("TOWER LADDER", "alu", (.25, t.long - .25), (y - .012, y + .012), (-r - .02, -r + .04), 0, 0)
        d = np.arange(.4, t.long - .3, .28 if v.level == "close" else .56)
        for q in d[:90]:
            s.box("LADDER RUNG", "alu", (q - .012, q + .012), (-.19, .19), (-r, -r + .024), 0, 0)
        s.box("CABLE TRAY", "galv", (.3, t.long - .3), (r * .55, r * .55 + .30), (-r * .80, -r * .80 + .04), 0, 0)
    if v.door == "yes":
        _door(s, t)
    for look, d, r in ((1, 0.0, t.low / 2), (-1, t.long, t.high / 2)) if v._got.get("cover") == "ends" else ():
        P = [(0, -d + look * .03), (r + .008, -d + look * .03), (r + .012, -d - look * .55), (r + .002, -d - look * .56)]
        s.add(revolve("TOWER COVER", "tarp", P, n, "x"))
        s.add(revolve("COVER BELT", "yellow_hose", [(r + .013, -d - look * .40), (r + .018, -d - look * .40), (r + .018, -d - look * .35), (r + .013, -d - look * .35)], n, "x", closed=True))
    s.m.parts = carried(s.m.parts, v.stands)
    far = carried([revolve("w", WHITE, [(0, 0), (t.low / 2, 0), (t.high / 2, -t.long), (0, -t.long)], 10, "x")], v.stands)
    return s.ready((), far)


def _door(s, t):
    """An oval door in its thick frame, on the left side, 2.6 m from the foot."""
    d, a, b = 3.3, 1.15, .42                                          # its middle, half its height (it lies: along the trailer), half its width
    r = float(t.wide(d)) / 2
    q = np.linspace(0, 2 * math.pi, 33)[:-1]
    x = np.sign(np.cos(q)) * np.abs(np.cos(q)) ** .8 * a
    u = np.sin(q) * b

    def on(k, out):
        zz = u * k
        return np.stack([-(d + x * (k if k > 1 else k)), np.sqrt((r + out) ** 2 - zz ** 2), zz], 1)
    s.add(loft("DOOR FRAME", WHITE, [on(1.16, -.02), on(1.16, .045), on(1.0, .045), on(1.0, -.01)], False, 40))
    s.add(loft("TOWER DOOR", "grey", [on(1.0, -.02), on(.98, .018), on(.4, .018)], True, 40))
    s.box("DOOR HANDLE", "steel", (d - .55, d - .35), (r + .02, r + .05), (.16, .19), .004)


def _tower(v) -> W.Tower:
    return W.Tower(v.length or 26.0, v.low or 0.0, v.high or 0.0)


def _tower_size(v):
    t = _tower(v)
    return t.long, max(t.low, t.high), max(t.low, t.high) / 2


def lying(v):
    """A piece of a tower on two saddles: low on a deep bed."""
    s, t = Bench(v), _tower(v)
    up = max(t.low, t.high) / 2 + .10
    inner = tower(v)
    s.m.parts += [p.moved(t=(0, 0, up)) for p in inner.parts]
    s.m.lamps = inner.lamps
    n = v.pick(64, 40, 16)
    for d in (t.long * .16, t.long * .84):
        r = float(t.wide(d)) / 2
        z = up
        hole = K.cs_of(K.disc(0, z, r + .035, n))
        w, top, b = r * .80, z - r * .60, min(1.16, r * .80)          # narrow at its foot: it stands between the beams of a deep bed
        block = K.cs_of([(-b, 0), (b, 0), (b, .28), (w, .28 + (w - b) * .6), (w, top), (-w, top), (-w, .28 + (w - b) * .6), (-b, .28)])
        for q in (d - .22, d + .17):
            K.across(s, "TOWER SADDLE", "body", block - hole, q, q + .05)
        pad = (K.cs_of(K.disc(0, z, r + .034, n)) - K.cs_of(K.disc(0, z, r + .004, n))) ^ block
        K.across(s, "SADDLE PAD", "rubber", pad, d - .24, d + .24)
        s.box("SADDLE FLOOR", "body", (d - .17, d + .17), (-b, b), (0, .03), 0, 0)
        a = np.radians(np.linspace(-128, 128, 25))
        P = [(d, (r + .012) * math.sin(q), z + (r + .012) * math.cos(q)) for q in a]
        K.belt(s, "BELT", "yellow_hose", [(d, -w - .02, .34 + (w - b) * .6), *P, (d, w + .02, .34 + (w - b) * .6)], .08)
    return s.ready((), [p.moved(t=(0, 0, up)) for p in inner.far])


def nothing(v):
    """The room for the user's own part: ``wind_loads.find`` says how it goes there."""
    return Bench(v).ready()


_WHAT = lambda k: (lambda v: ("blade", _blade(v).long, _blade(v).root, _blade(v).chord, _blade(v).bend) if k == "blade" else ("tower", _tower(v).long, _tower(v).low, _tower(v).high))        # noqa: E731
_B = (Number("length", "Length of the blade", 20.0, 115.0, .1), Number("root", "Root, across", .8, 5.5, .05), Number("chord", "Widest place", .8, 6.5, .05), Number("bend", "Bent at the tip, to the left (minus: to the right)", -6.0, 6.0, .1))
_T = (Number("length", "Length of the tower's piece", 5.0, 45.0, .1), Number("low", "Lower flange, across", 1.8, 5.8, .05), Number("high", "Upper flange, across", 1.8, 5.8, .05))
_COVER = Field("cover", "Cover", (Option("none", "None", 1), Option("root", "Over the root", 1)))
_EDGE = Field("edge", "Trailing edge", (Option("comb", "With a comb, for less noise", 2), Option("plain", "Plain", 1)))
_ENDS = Field("cover", "Covers", (Option("none", "None", 1), Option("ends", "At both ends", 2)))
_DOOR = Field("door", "Door", (Option("no", "None", 2), Option("yes", "With the door: the lowest piece", 1)))
_ROOT, _RINGS = (("root", "A blade is held by its root: it needs a carrier made for blades"),), (("rings", "The tower's piece is held by its flanges: it needs two adapters"),)
_BM = {"mass": lambda v: _blade(v).tonnes, "middle": lambda v: _blade(v).middle, "extent": _blade_reach, "size": lambda v: (_blade(v).long, _blade(v).root, _blade(v).chord), "held": _WHAT("blade"), "on": "held", "close": False}
_TM = {"mass": lambda v: _tower(v).tonnes, "middle": lambda v: _tower(v).middle, "size": _tower_size, "held": _WHAT("tower"), "close": False}
MODULES = (
    Load("wind_blade", "Rotor blade", blade, weight=.1, asks=("stands", "rest_at"), fields=(*_B, _EDGE, _COVER), needs=_ROOT, **_BM),
    Load("wind_own_blade", "My own blade", nothing, weight=0, asks=("stands", "rest_at"), fields=(*_B, Field("edge", "Trailing edge", (Option("plain", "As it is", 1),))), needs=_ROOT, **_BM),
    Load("wind_tower", "Piece of a tower, between two adapters", tower, weight=.1, asks=("stands",), fields=(*_T, _DOOR), needs=_RINGS, on="held", **_TM),
    Load("wind_own_tower", "My own piece of a tower", nothing, weight=0, asks=("stands",), fields=_T, needs=_RINGS, on="held", **_TM),
)
