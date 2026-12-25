"""Loads for small and farm trailers (task 0884i): bales, a small excavator. x = 0 the load's front, z = 0 the bed. More loads: 0884k."""
from __future__ import annotations

import math

import numpy as np

from ..chassis import _steel as S
from ..kit import revolve
from ..spec import Field, Number, Option
from ..trailer_bodies import _small as K, _tools as G
from ..trailer_chassis._kit import Bench
from ..trailer_frame import Load

_opt = lambda i, label, *o: Field(i, label, tuple(Option(*q) for q in o))                              # noqa: E731


# --------------------------------------------------------------------------------------------- bales
def _rows(v):
    """(how many along, layers, one bale's size (along, across, high), across)."""
    L = v.length or 8.4
    one = (1.25, 1.20, 1.25) if v.shape == "round" else (2.40, 1.20, .90)
    return max(1, int(L / one[0] + .02)), int(v.layers), one


def _bale_size(v):
    n, k, (a, w, h) = _rows(v)
    return round(n * a, 3), 2.45, round((h if k == 1 else h * (1.86 if v.shape == "round" else k)) + .02, 3)


def bales(v):
    s = Bench(v)
    n, k, (a, w, h) = _rows(v)
    g = G.draw(3, 10 * n, k)
    mat = "plate_white" if v.skin == "wrapped" else "wood"
    for i in range(n):
        for j in range(k):
            for q in (1, -1):
                d, y = (i + .5) * a, q * (w / 2 + .006)
                if v.shape == "round":                                # standing on their round side, side by side, the upper ones between two
                    if j and i == n - 1:
                        continue
                    z = h / 2 + .01 + j * h * .86
                    d += j * a / 2
                    r = h / 2 - .008 - .012 * float(g.random())
                    prof = [(0, -w / 2 + .03), (r * .72, -w / 2 + .012), (r * .95, -w / 2 + .03), (r, -w / 2 + .10), (r, w / 2 - .10), (r * .95, w / 2 - .03), (r * .72, w / 2 - .012), (0, w / 2 - .03)]
                    s.add(revolve("BALE", mat, prof, v.pick(40, 24, 10), "y", 50).moved(t=(s.x(d), y, z)))
                    if s.near and v.skin != "wrapped":                # net round it, rings of straw in its ends
                        for t in np.linspace(-w * .36, w * .36, 4):
                            s.add(revolve("BALE NET", "plate_white", [(r + .001, -.012), (r + .004, -.012), (r + .004, .012), (r + .001, .012)], v.pick(40, 24, 10), "y", closed=True).moved(t=(s.x(d), y + t, z)))
                else:
                    z = .01 + j * h
                    s.box("BALE", mat, (d - a / 2 + .012, d + a / 2 - .012), (y - w / 2 + .012, y + w / 2 - .012), (z + .004, z + h - .004), .045, 2 if s.v.close else 1)
                    if s.near and v.skin != "wrapped":                # six strings
                        for t in np.linspace(-w * .40, w * .40, 6 if s.v.close else 3):
                            s.box("BALE STRING", "mark_blue", (d - a / 2 + .008, d + a / 2 - .008), (y + t - .004, y + t + .004), (z + .0, z + h - .001), 0, 0)
    size = _bale_size(v)
    for d in np.arange(a / 2 if v.shape != "round" else a, size[0], a * (1 if v.shape != "round" else 2)) if s.near else ():
        s.tube("STRAP", G.STRAP, [(d, -size[1] / 2 - .012, .02), (d, -size[1] / 2 - .012, size[2] - .16), (d, -size[1] / 2 + .16, size[2] + .012), (d, size[1] / 2 - .16, size[2] + .012), (d, size[1] / 2 + .012, size[2] - .16), (d, size[1] / 2 + .012, .02)], .006, 4)
    return s.ready([(0, size[0], size[1] / 2 - .05, 0, size[2] - .05)])


# --------------------------------------------------------------------------------------------- the small excavator
def digger(v):
    """A small excavator of about 1.7 t with its arm folded over the front, tracks and a blade."""
    s = Bench(v, "body", zone=1)
    big = {"17": 1.0, "8": .80, "27": 1.18}[v.size_]
    f = lambda *q: tuple(k * big for k in q)                          # noqa: E731
    half, tw, r = .49 * big, .23 * big, .175 * big                    # tracks
    d0, d1 = f(1.55, 3.05)
    for q in (1, -1):
        y = q * (half - tw / 2)
        n = v.pick(40, 24, 10)
        a = np.linspace(math.pi / 2, 3 * math.pi / 2, n // 2)
        out = [(d0 + r + r * math.cos(t), r + r * math.sin(t)) for t in a] + [(d1 - r - r * math.cos(t), r - r * math.sin(t)) for t in a]
        ring = [(d0 + r + (r - .03) * math.cos(t), r + (r - .03) * math.sin(t)) for t in a] + [(d1 - r - (r - .03) * math.cos(t), r - (r - .03) * math.sin(t)) for t in a]
        s.side_plate("DIGGER TRACK", "rubber", out, (y - tw / 2, y + tw / 2), both=False, holes=[ring] if s.near else ())
        if s.near:
            P = np.array(out + out[:1])
            m = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
            for t in np.arange(.0, m[-1] - .03, (.055 if s.v.close else .11) * big):
                c, e = (np.array([np.interp(t + o, m, P[:, 0]), np.interp(t + o, m, P[:, 1])]) for o in (0, .022 * big))
                mid = np.array([np.clip(c[0], d0 + r, d1 - r), r])
                if c[1] < .004:
                    continue
                i = (mid - c) / max(1e-6, np.linalg.norm(mid - c)) * .010
                s.side_plate("TRACK LUG", "rubber", [tuple(c - i), tuple(e - i), tuple(e + i), tuple(c + i)], (y - tw * .47, y + tw * .47), both=False)
            for d, k in ((d0 + r, .78), (d1 - r, .72), *((x, .34) for x in np.linspace(d0 + 2.1 * r, d1 - 2.1 * r, 3))):
                z = r if k > .5 else (r * .34 + .03)
                s.add(revolve("TRACK WHEEL", "steel" if k > .5 else "black", [(0, -tw * .36), (r * k, -tw * .36), (r * k, tw * .36), (0, tw * .36)], v.pick(28, 16, 8), "y").moved(t=(s.x(d), y, z)))
            s.box("TRACK FRAME", "body", (d0 + 1.6 * r, d1 - 1.6 * r), (y - tw * .30, y + tw * .30), (r * .85, r * 1.45), .01)
    s.box("DIGGER BASE", "body", f(1.95, 2.65), f(-.27, .27), f(.16, .42), .02)
    s.side_plate("BLADE", "body", [f(1.30, .02), f(1.36, .02), f(1.33, .16), f(1.36, .29), f(1.30, .30), f(1.27, .16)], f(-.49, .49), both=False)
    s.box("BLADE ARM", "body", f(1.35, 2.0), f(.17, .24), f(.13, .20), .008, both=True)
    s.add(revolve("SLEW RING", "steel", [(0, 0), (.27 * big, 0), (.27 * big, .06 * big), (0, .06 * big)], v.pick(40, 24, 8), "z").moved(t=(s.x(2.3 * big), 0, .42 * big)))
    top = K.curve((*f(1.95, .48), 0), (*f(1.95, .60), .03), (*f(2.30, .66), .06), (*f(2.42, 1.02), .10), (*f(2.86, 1.00), .14), (*f(2.92, .48), .06), (*f(2.6, .48), 0), seg=K._pick(s, 4))
    s.side_plate("DIGGER BODY", "body", top, f(-.47, .47), both=False, bevel=.015 if s.near else 0)
    if s.near:
        for z in np.arange(.60, .92, .06):
            s.box("LOUVRE", "black", f(2.50, 2.78), f(.468, .474), f(z - .012, z + .012), .002, 0, both=True)
    s.box("DIGGER SEAT", "seat", f(2.22, 2.60), f(-.22, .22), f(1.0, 1.10), .03, 2)
    s.box("DIGGER SEAT", "seat", f(2.56, 2.66), f(-.22, .22), f(1.06, 1.50), .03, 2)
    for y in (.13, -.13):                                             # levers
        s.tube("LEVER", "black", [f(2.05, y, .62), f(2.08, y, 1.02)], .012, 6)
        s.tube("LEVER", "black", [f(2.24, y * 2.2, 1.02), f(2.22, y * 2.2, 1.24)], .014, 6)
    for y in (.44, -.44):                                             # the roof on four posts
        s.tube("ROOF POST", "black", [f(2.02, y, .60), f(2.06, y, 2.18), f(2.62, y, 2.20), f(2.76, y, 1.0)], .022, 10, spline=0)
    s.box("DIGGER ROOF", "body", f(1.98, 2.76), f(-.48, .48), f(2.19, 2.25), .025, 2)
    s.side_plate("ARM FOOT", "body", [f(1.72, .47), f(2.0, .47), f(2.0, .76), f(1.86, .76)], (.078 * big, .098 * big))
    # boom up and over, stick down, bucket curled under: the bucket rests at the load's front
    foot, elbow, wrist = f(1.90, .62), f(.62, 1.62), f(.36, .52)
    for pts, w, node in (([(foot[0] + .07, foot[1] - .05), (foot[0] + .06, foot[1] + .10), f(1.30, 1.44), (elbow[0] + .02, elbow[1] + .08), (elbow[0] - .08, elbow[1]), f(1.18, 1.22)], .075, "body"), ([(elbow[0] - .10, elbow[1] + .16), (elbow[0] + .08, elbow[1] + .06), (wrist[0] + .08, wrist[1]), (wrist[0] - .05, wrist[1]), (elbow[0] - .16, elbow[1] + .02)], .060, "body")):
        s.side_plate("DIGGER ARM", "body", pts, (-w * big, w * big), both=False, bevel=.008 if s.near else 0)
    for a, b, r1 in ((f(1.80, .55), f(1.16, 1.20), .038), (f(1.25, 1.50), (elbow[0] - .10, elbow[1] + .16), .034), ((elbow[0] - .12, elbow[1] - .10), (wrist[0] - .06, wrist[1] + .06), .030)):
        m = tuple(a[i] + (b[i] - a[i]) * .58 for i in (0, 1))
        s.tube("DIGGER RAM", "black", [(a[0], 0, a[1]), (m[0], 0, m[1])], r1 * big, 14 if v.close else 8)
        s.tube("DIGGER ROD", "chrome", [(m[0], 0, m[1]), (b[0], 0, b[1])], r1 * big * .5, 10)
    if s.near:
        for y in (.05, -.05):
            s.tube("DIGGER HOSE", "black", [(foot[0] - .02, y, foot[1] + .14), (*f(1.28), y, f(1.50)[0]), (elbow[0] + .02, y, elbow[1] + .15), (elbow[0] - .10, y, elbow[1] + .20)], .010, 6, spline=4)
    bw = .22 * big
    cup = [f(.52, .50), f(.50, .16), f(.36, .012), f(.14, .02), f(.04, .20), f(.10, .22), f(.18, .06), f(.34, .05), f(.45, .18), f(.46, .50)]
    s.side_plate("DIGGER BUCKET", "body", cup, (-bw, bw), both=False)
    s.side_plate("BUCKET SIDE", "body", [f(.50, .50), f(.50, .16), f(.36, .012), f(.14, .02), f(.04, .20), f(.24, .42)], (bw - .012, bw + .002))
    for y in np.linspace(-bw + .03, bw - .03, 4) if s.near else ():
        s.box("BUCKET TOOTH", "steel", f(.0, .08), (y - .02, y + .02), f(.19, .24), .004)
    for d in (d0 + .1, d1 - .15):                                     # chains down to the bed
        for q in (1, -1):
            s.tube("LASHING CHAIN", "steel", [(d, q * half * .6, .30 * big), (d + (-.12 if d < 2.2 * big else .12), q * (half + .16), .03)], .010, 5)
    return s.ready([f(*q) for q in ((1.55, 3.05, .45, 0, .4), (1.95, 2.92, .45, .45, 1.0), (.05, .6, .15, 0, 1.6))])


_BIG = {"17": 1.0, "8": .80, "27": 1.18}
MODULES = (
    Load("bales", "Bales", bales, weight=2, on="bed", fields=(Number("length", "Length of the load", 1.2, 13.6, .05), _opt("shape", "Bales", ("square", "Square, 2.4 m", 1), ("round", "Round, 1.25 m", 1)), _opt("skin", "Outside", ("straw", "Straw", 2), ("wrapped", "Wrapped in film", 1)),
         _opt("layers", "On top of each other", ("2", "Two", 2), ("1", "One", 1))), needs=(("bales", "It wants the bed with a rack at each end"),), size=_bale_size, mass=lambda v: (.30 if v.shape == "round" else .40) * (2.2 if v.skin == "wrapped" else 1) * _rows(v)[0] * 2 * int(v.layers), close=True),
    Load("digger", "Small excavator", digger, weight=2, on="bed", fields=(_opt("size_", "Its size", ("17", "About 1.7 t", 2), ("8", "About 0.9 t", 1), ("27", "About 2.6 t", 1)),), needs=(("plant", "It wants the bed for a small excavator"),),
         size=lambda v: (round(3.06 * _BIG[v.size_], 3), round(1.02 * _BIG[v.size_], 3), round(2.26 * _BIG[v.size_], 3)), mass=lambda v: {"17": 1.7, "8": .9, "27": 2.6}[v.size_], close=True),
)
