"""Vehicles and machines on a trailer (task 0884h): a truck of the library, a bus and an excavator that stand in for all others until 0884k and 0888 have more.

x = 0 the load's front, z = 0 the bed; in wheel troughs a vehicle stands ``DEEP`` lower."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from .. import spec as SP
from ..kit import revolve
from ..spec import Field, Number, Option
from ..trailer_chassis._kit import Bench
from ..trailer_frame import Load
from .boats import _glazed, _house

DEEP = .10
PAINT = {"white": "plate_white", "dark": "gloss", "grey": "grey", "trailer": "body"}
_COLOUR = Field("colour", "Paint", (Option("white", "White", 2), Option("grey", "Grey", 1), Option("dark", "Dark", 1), Option("trailer", "As the trailer", 1)))
_LOWER = {"close": "near", "near": "light", "light": "light"}
_KEPT = {}


def _spec(i):
    if i not in _KEPT:
        d = SP.design(i)
        sp = SP.new(d.kind, design=i)
        s = d.size(sp)
        _KEPT[i] = sp, round(s.front - s.rear, 3), s.width, s.height, s.front
    return _KEPT[i]


@lru_cache(8)
def _truck_parts(what, level):
    """Reuse the library mesh for repeat loads. Paint and placement apply to copies."""
    return SP.design(what).make(_spec(what)[0], level).parts


def truck(v):
    """A truck of the library, a level of detail lower than the trailer it stands on; its lamps are off."""
    s = Bench(v)
    _, n, w, h, front = _spec(v.what)
    for q in _truck_parts(v.what, _LOWER[v.level]):
        if v.level == "light" and q.mat in ("interior", "seat", "headliner", "trim", "mirror", "bezel"):
            continue
        p = q.moved(t=(-front, 0, -DEEP), node="body")
        p.lamp, p.zone = "", 0
        if p.mat == "body":
            p.mat = PAINT[v.colour]
        s.m.parts.append(p)
    if v.level == "light":                                             # from there only what is large counts
        n_, keep = 0, []
        for q in sorted(s.m.parts, key=lambda q: -float(np.sort(np.ptp(q.V, axis=0))[1:].prod()) / (60 + len(q.T))):
            if n_ + len(q.T) <= 1400:
                keep.append(q)
                n_ += len(q.T)
        s.m.parts = keep
    _straps(s, .9, n - .9)
    return s.ready([(0, 2.1, w / 2, .35, h - DEEP), (0, n, .5, .3, .95)])


def _straps(s, *ds):
    """A strap over each end's axle, down to the runway's edge."""
    for d in ds if s.near else ():
        for y in (1, -1):
            s.tube("WHEEL STRAP", "yellow_hose", [(d - .75, y * 1.20, -.08), (d - .30, y * 1.10, .55), (d + .30, y * 1.10, .55), (d + .75, y * 1.20, -.08)], .012, 5)


def bus(v):
    """A town bus of a long line of buses: body, glass all round, doors on the right."""
    s = Bench(v)
    L = v.length or 9.0
    mat, w, h, z = PAINT[v.colour], 1.25, 3.02 - DEEP, .30 - DEEP
    rows = [(0, w - .10, w - .16, z, h - .16), (.12, w, w - .04, z, h - .03), (.35, w, w - .02, z, h), (L - .30, w, w - .02, z, h), (L - .06, w, w - .06, z, h - .05), (L, w - .06, w - .12, z, h - .14)]
    n = max(4, round((L - 1.0) / 1.45))
    _glazed(s, _house(s, "BUS BODY", mat, rows, .16, 5), 1.02 - DEEP, h - .42, [.55 + (L - 1.1) * k / n for k in range(n + 1)])
    axles = (min(2.7, .28 * L), L - min(3.3, .30 * L))
    for d in axles:
        s.add(revolve("WHEEL ARCH", "dark", [(.0, -.012), (.56, -.012), (.56, .012), (0, .012)], s.v.pick(32, 20, 10), "y").moved(t=(s.x(d), w - .009, .47 - DEEP)), both=True)
        s.add(revolve("BUS TYRE", "rubber", [(.27, -.13), (.45, -.13), (.478, -.10), (.478, .10), (.45, .13), (.27, .13)], s.v.pick(40, 24, 10), "y", closed=True).moved(t=(s.x(d), w - .145, .478 - DEEP)), both=True)
        s.add(revolve("BUS RIM", "steel", [(0, .02), (.10, .05), (.13, .02), (.24, .04), (.275, .11), (.275, -.1), (0, -.1)], s.v.pick(32, 20, 8), "y").moved(t=(s.x(d), w - .125, .478 - DEEP)), both=True)
    s.box("BUS SKIRT", "dark", (.3, L - .3), (-w + .02, w - .02), (z - .04, z + .03), .01, 1)
    if s.near:
        for a in (.45, axles[1] - 2.2):
            for k in (0, 1):
                s.box("BUS DOOR", "frit", (a + .62 * k, a + .62 * k + .60), (-w - .006, -w + .01), (.36 - DEEP, 2.45 - DEEP), .02)
            s.box("DOOR GAP", "black", (a - .02, a + 1.24), (-w - .003, -w + .008), (.34 - DEEP, 2.47 - DEEP), .02)
        s.box("DESTINATION SIGN", "frit", (-.004, .02), (-.85, .85), (h - .40, h - .20), .02)
        for y in (1, -1):
            s.box("BUS LAMP", "alu", (-.006, .05), tuple(sorted((y * .70, y * 1.05))), (.62 - DEEP, .78 - DEEP), .03, 2)
            s.box("BUS REAR LAMP", "lens_red", (L - .02, L + .006), tuple(sorted((y * .98, y * 1.12))), (.80 - DEEP, 1.25 - DEEP), .02)
            s.tube("BUS MIRROR ARM", "black", [(.10, y * (w - .12), h - .35), (-.16, y * (w - .02), h - .38), (-.18, y * (w - .02), h - .62)], .016, 6)
            s.box("BUS MIRROR", "black", (-.24, -.13), tuple(sorted((y * (w - .12), y * (w + .06)))), (h - .92, h - .58), .03, 2)
        s.box("ROOF UNIT", mat, (.35 * L, .35 * L + 2.0), (-.80, .80), (h - .01, h + .20), .08, 3)
    _straps(s, *axles)
    return s.ready([(0, L, w, z, h)])


# --------------------------------------------------------------------------------------------- an excavator
def _by(v, *row):
    """A size of an excavator of so many tonnes, between machines of 6, 14, 22 and 32 t."""
    return float(np.interp(v.tonnes or 14.0, (6, 14, 22, 32), row))


def _dig_size(v):
    return _by(v, 5.9, 7.7, 9.5, 10.9), _by(v, 2.0, 2.50, 2.80, 3.19), _by(v, 2.60, 2.86, 3.02, 3.30)


def _tracks(v):
    """(how long its tracks are, from the middle of its turntable to its rear)."""
    return _by(v, 2.55, 3.65, 4.40, 4.95), max(_by(v, 2.55, 3.65, 4.40, 4.95) / 2, _by(v, 1.75, 2.20, 2.75, 3.25))


def excavator(v):
    """On tracks, its arm folded down in front of it, the bucket on the bed: a chain from each corner to the trailer."""
    s = Bench(v)
    n, wide, high = _dig_size(v)
    mat = PAINT[v.colour] if v.colour != "yellow" else "yellow_hose"
    (Lt, back), shoe, ht = _tracks(v), _by(v, .38, .50, .60, .60), _by(v, .62, .80, .95, 1.08)
    c = n - back                 # the middle of its turntable
    y1 = wide / 2
    e = np.linspace(-np.pi / 2, np.pi / 2, v.pick(12, 8, 4))
    ring = lambda r, dz=0: [(c + (Lt / 2 - ht / 2) + r * math.cos(q), ht / 2 + r * math.sin(q)) for q in e] + [(c - (Lt / 2 - ht / 2) - r * math.cos(q), ht / 2 - r * math.sin(q)) for q in e]     # noqa: E731
    s.side_plate("TRACK", "castiron", ring(ht / 2 - .02), (y1 - shoe, y1), bevel=.01 if s.near else 0)
    if s.near:
        s.side_plate("TRACK FRAME", mat, ring(ht / 2 - .16), (y1 - shoe - .012, y1 + .006))
        P = np.array(ring(ht / 2 - .012) + ring(ht / 2 - .012)[:1])
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        for q in np.arange(0, run[-1] - .1, .175 if v.close else .30):
            d, z = (float(np.interp(q, run, P[:, k])) for k in (0, 1))
            d1, z1 = (float(np.interp(q + .05, run, P[:, k])) for k in (0, 1))
            t = math.atan2(z1 - z, d1 - d)
            s.tube("TRACK BAR", "castiron", [(d + .012 * math.sin(t), y1 - shoe, z - .012 * math.cos(t)), (d + .012 * math.sin(t), y1, z - .012 * math.cos(t))], .020, 5, both=True)
        for sg in (1, -1):
            s.add(revolve("SPROCKET", "steel", [(0, -.03), (ht * .30, -.03), (ht * .33, 0), (ht * .30, .03), (0, .05)], 24, "y").moved(t=(s.x(c + sg * (Lt / 2 - ht / 2)), y1 + .01, ht / 2)), both=True)
    zd = ht + .10
    s.box("UNDERCARRIAGE", mat, (c - Lt * .28, c + Lt * .28), (-y1 + shoe, y1 - shoe), (ht * .42, ht * .92), .05, 2)
    s.add(revolve("TURNTABLE", "steel", [(0, 0), (_by(v, .42, .55, .68, .78), 0), (_by(v, .42, .55, .68, .78), .16), (0, .16)], v.pick(36, 24, 10), "z").moved(t=(s.x(c), 0, ht * .90)))
    b = min(y1, 1.27)
    rear = n
    s.box("PLATFORM", mat, (c - _by(v, .95, 1.2, 1.45, 1.7), rear - .35), (-b, b), (zd, zd + .22), .05, 2)
    zh = zd + _by(v, .95, 1.15, 1.30, 1.45)
    s.box("ENGINE HOOD", mat, (c + .25, rear - .30), (-b, b), (zd + .20, zh), .10, 3)
    s.box("COUNTERWEIGHT", "grey", (rear - .62, rear), (-b, b), (zd - .02, zh - .06), .20, 4)
    cab0, cab1, cw = c - _by(v, .95, 1.2, 1.45, 1.65), c + .20, _by(v, .90, .96, 1.0, 1.05)
    k0 = len(s.m.parts)
    _glazed(s, _house(s, "CAB", mat, [(cab0, cw / 2 - .04, cw / 2 - .10, zd + .2, zh + .1), (cab0 + .16, cw / 2, cw / 2 - .05, zd + .2, high - .04), (cab0 + .35, cw / 2, cw / 2 - .05, zd + .2, high), (cab1, cw / 2, cw / 2 - .05, zd + .2, high)], .10, 4), zd + .72, high - .13, (cab0 + .52, cab1 - .10))
    for i in range(k0, len(s.m.parts)):
        s.m.parts[i] = s.m.parts[i].moved(t=(0, b - cw / 2, 0))
    if s.near:
        for q in np.arange(c + .55, rear - .75, .11):
            s.box("HOOD LOUVRE", "dark", (q, q + .06), (-b - .003, -b + .002), (zd + .45, zh - .2), 0, 0)
        s.tube("EXHAUST", "black", [(c + .8, -.3, zh - .05), (c + .8, -.3, zh + .35)], .05, 14)
        rail = [(c + .35, b - .06, zh), (c + .35, b - .06, zh + .42), (rear - .75, b - .06, zh + .42), (rear - .75, b - .06, zh)]
        s.tube("HANDRAIL", "black", rail, .018, 8)
        s.tube("HANDRAIL", "black", [(d, -y, z) for d, y, z in rail], .018, 8)
    # the arm: up and over, the stick folded back, the bucket on the bed
    y = -.10
    foot = (c - _by(v, .55, .75, .85, 1.0), zd + .42)
    top = (max(1.0, foot[0] - .42 * (foot[0] - .5)), high - _by(v, .28, .30, .33, .36))
    nose = (_by(v, .30, .36, .42, .5), _by(v, 1.35, 1.6, 1.85, 2.1))
    t = _by(v, .20, .27, .33, .38)
    s.side_plate("BOOM", mat, [(foot[0] + .10, foot[1] - .14), (foot[0] + .12, foot[1] + .14), (top[0] + .2, top[1] + t * .55), (top[0] - .25, top[1] + t * .55), (nose[0] - .10, nose[1] + .16), (nose[0] - .10, nose[1] - .13), (top[0] - .1, top[1] - t * .75), (top[0] + .25, top[1] - t * .75)],
                 (y - t / 2, y + t / 2), both=False, bevel=.015 if s.near else 0)
    end = (min(foot[0] - .70, nose[0] + _by(v, 1.5, 2.1, 2.7, 3.0)), _by(v, .62, .70, .78, .85))
    s.side_plate("STICK", mat, [(nose[0] - .20, nose[1] + .22), (nose[0] + .14, nose[1] + .10), (end[0] + .10, end[1] + .09), (end[0] + .08, end[1] - .09), (nose[0] - .08, nose[1] - .24), (nose[0] - .24, nose[1] - .05)], (y - t * .36, y + t * .36), both=False, bevel=.012 if s.near else 0)
    bw = _by(v, .28, .42, .55, .62)
    B = [(end[0] + .10, end[1] + .12), (end[0] + .06, end[1] - .20), (end[0] - .15, .24), (end[0] - .50, .19), (end[0] - .92, .28), (end[0] - 1.02, .46), (end[0] - .62, .54), (end[0] - .25, end[1] + .04)]
    s.side_plate("BUCKET", "castiron", B, (y - bw, y + bw), both=False, bevel=.02 if s.near else 0)
    for p, q, r in (((foot[0] - .10, foot[1] - .30), (top[0] + .30, top[1] - t * .70), .055), ((top[0] - .15, top[1] + t * .70), (nose[0] - .12, nose[1] + .24), .045), ((nose[0] + .30, nose[1] + .16), (end[0] - .10, end[1] + .22), .04)):
        for yy in ((y - t * .9, y + t * .9) if r > .05 else (y,)):
            m = tuple(p[k] + (q[k] - p[k]) * .58 for k in (0, 1))
            s.tube("ARM RAM", "black" if r > .05 else mat, [(p[0], yy, p[1]), (m[0], yy, m[1])], r, v.pick(18, 10, 5))
            s.tube("ARM ROD", "chrome", [(m[0], yy, m[1]), (q[0], yy, q[1])], r * .55, v.pick(14, 8, 4))
    for d, q in ((c - Lt * .25, c - Lt / 2 - .5), (c + Lt * .25, c + Lt / 2 + .25)) if s.near else ():
        s.tube("CHAIN", "steel", [(d, y1 - shoe - .02, ht * .6), (min(max(q, .3), n + .1), y1 - .02, .02)], .014, 5, both=True)
    return s.ready([(c - Lt / 2, c + Lt / 2, y1, 0, ht), (c - 1.2, rear, b, zd, zh), (.2, c, .2, top[1] - .5, top[1])])


_WHAT = (Option("truck_town", "Town truck", 3), Option("truck_long_round", "Tractor", 2), Option("truck_site", "Site truck", 1))
_TROUGH = (("trough", "Trucks and buses ride on the trailer with two wheel troughs"),)
MODULES = (
    Load("truck", "Truck", truck, weight=1, fields=(Field("what", "What it is", _WHAT), _COLOUR), size=lambda v: (_spec(v.what)[1], _spec(v.what)[2], round(_spec(v.what)[3] - DEEP, 4)), mass=lambda v: {"truck_town": 5.5, "truck_long_round": 7.5}.get(v.what, 11.0),
         needs=_TROUGH),
    Load("bus", "Bus", bus, weight=1, fields=(Number("length", "Length of the bus", 7.0, 12.2, .1), _COLOUR), size=lambda v: (v.length or 9.0, 2.5, 3.02 - DEEP + .20), mass=lambda v: round(.95 * (v.length or 9.0) * 2) / 2, needs=_TROUGH),
    Load("excavator", "Excavator", excavator, weight=1, fields=(Number("tonnes", "Its weight", 6.0, 32.0, .5, "t"), Field("colour", "Paint", (Option("yellow", "Yellow", 3), Option("trailer", "As the trailer", 1), Option("white", "White", 1), Option("grey", "Grey", 1)))),
         size=_dig_size, reach=lambda v: _dig_size(v)[0] - _tracks(v)[1] - _tracks(v)[0] / 2 - .1, mass=lambda v: v.tonnes or 14.0, needs=(("open", "It needs an open bed"), ("low", "An excavator needs a low bed"))),
)
