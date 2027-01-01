"""Bumpers, lamps and grilles of the old working van (task 0887d). Its own: a dark painted steel bumper, round lamps, a black grille whose slats fall towards the middle."""
from __future__ import annotations

import numpy as np

from ..kit import FRONT, bar, circle, cross, prism, rbox, rounded, solid
from ..parts import dress, fr_badge, lamp_box, lamp_over, number_plate, round_lamp, tagged
from ..slots import Part
from ..truck_frame import Mount
from ..van_kit import grown, less
from ..vans_new import old as LV
from ._sheet import On

FITS = ("van_old",)
SIX = [(-.030, -.064), (.050, -.070), (.066, -.062), (.074, -.036), (.0755, 0), (.074, .030), (.066, .050), (.050, .056), (-.030, .050)]


def _number(d, out=.0755):
    x = float(d.s.front_x(0, .498)) + out
    d.out.extend(number_plate(np.array([x, 0, .470]), np.array([1.0, 0, 0])))


def chrome(v):
    """Bright all along, a rubber strip in it, two upright horns beside the number plate."""
    d = On("old", v, "bumper")
    LV.bumper_front(d.s, "chrome", SIX)
    d.s.girdle("BUMPER STRIP", "rubber", .512, (.18, 0), 52, [(.070, -.013), (.082, -.010), (.085, 0), (.082, .010), (.070, .013)], n=61, far=9)
    L = []
    x = float(d.s.front_x(.345, .498)) + .078
    L.append(rbox("BUMPER HORN", "rubber", (.040, .052, .150), (x, .345, .500), .014 if d.near else 0, 2 if d.near else 0))
    d.van.pair(L)
    _number(d, .087)
    return d.done()


def grey(v):
    """Light grey steel with thick black plastic caps round its ends."""
    d = On("old", v, "bumper")
    LV.bumper_front(d.s, "bumper", SIX)
    for k in (1, -1):
        a = np.radians(np.linspace(34, 54, 13 if d.near else 5)) * k
        way = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
        P, N = d.s.S.on_many([.18, 0, .498] + 4 * way, -way)
        N[:, 2] = 0
        q = [(a_, b * 1.10) if a_ < 0 else (a_ + .009, b * 1.10) for a_, b in SIX]
        d.out.append(bar("BUMPER CAP", "bumper_black", P if k > 0 else P[::-1], q, N if k > 0 else N[::-1], angle=34))
    _number(d)
    return d.done()


FIELD = rounded([(LV.SPLIT + .003, .7575), (.9165, .7555), (.924, 1.112), (.728, 1.112), (.728, 1.001), (LV.SPLIT + .003, .9985)], [.003, .030, .020, .012, .002, .002], 5)
PANE = rounded([(.592, .782), (.884, .782), (.886, .968), (.592, .970)], .014, 4)


def square(v):
    """Lamps with a flat pane, a wide lying field with two bowls behind one glass; over it an amber pane as wide as the frame."""
    d = On("old", v, "headlamps", pair=True)
    s = d.s
    c = d.left(s.by("pair", FIELD))
    s.cut("HEAD LAMP PANE", d.left(s.by("pair", PANE)), "clear", gap=.002, r=.002, depth=.008, lift=.010)
    s.sunk("HEAD LAMP", d.left(s.by("pair", PANE)), .070, "bezel", "reflector", (-1, 0, 0), .86, cut=False)
    s.cut("HEAD LAMP PANEL", c, "black", gap=.002, r=.003, depth=.016, lift=.004)
    L = d.out
    for y, r, nm, kind, x1 in ((.805, .072, "dipped.L", "dipped", .876), (.665, .064, "main.L", "main", .728)):
        P, _N = d.at(y, .876)
        q = P - [.026, 0, 0]
        if d.near:
            n = 32 if d.close else 18
            box = rounded([(max(y - r, .600), .876 - r), (min(y + r, x1), .876 - r), (min(y + r, x1), .876 + r), (max(y - r, .600), .876 + r)], .022, 4)
            L.append(solid("HEAD LAMP MASK", "chrome", prism(cross(grown(box, .006)) - cross(box), FRONT, q[0] - .020, q[0] + .010), 40))
            L.append(tagged(solid("HEAD LAMP REFLECTOR", "reflector", prism(cross(box) - cross(circle(y, .876, .020, n)), FRONT, q[0] - .024, q[0] - .018), 40), nm, "reflector"))
            L.append(tagged(rbox("HEAD LAMP SOURCE", "white_lamp", (.010, .030, .030), q - [.012, 0, 0], .004, 1), nm, "source"))
        else:
            L.append(tagged(rbox("HEAD LAMP FACE", "lens_white", (.006, 1.7 * r, 1.7 * r), P + [.008, 0, 0], 0, 0), nm, "face"))
        d.lamps.append(round_lamp(nm, kind, q, r * .85))
    P, _N = d.at(.735, .800)
    p, a = lamp_box("POSITION LAMP", "position.L", "front_position", (.008, .030, .012), P - [.014 if d.near else -.012, 0, 0], (1, 0, 0), .003 if d.near else 0, "white_lamp")
    L.append(p), d.lamps.append(a)
    P, N = d.at(.824, 1.056)
    n = N * [1, 1, 0]
    n /= np.linalg.norm(n)
    p = tagged(dress(s.S, "INDICATOR", "lens_amber", P + n * .010, n, (.172, .088, .014), .006), "turn_front.L", "face")
    L.append(p), d.lamps.append(lamp_over("turn_front.L", "indicator", [p], (1, 0, 0), function="left"))
    if d.near:
        q = LV.rib_lens(P + n * .0125, n, .164, .080, 10 if d.close else 0)
        L += [q] if q is not None else []
    return d.done()


G = less(LV.BAND, [(-2, 0), (-LV.SPLIT + .003, 0), (-LV.SPLIT + .003, 2), (-2, 2)], [(2, 0), (LV.SPLIT - .003, 0), (LV.SPLIT - .003, 2), (2, 2)], r=.004)


def _badge(d):
    P, N = d.at(0, .882)
    d.out.extend(fr_badge(P + N * .012, N, .105, d.near))


def bars(v):
    """Four broad bright bars in a bright frame."""
    d = On("old", v, "grille")
    d.s.sunk("GRILLE", d.s.by("front", G), .034, "black", "dark", gap=.002, r=.003)
    zs = [.790, .834, .878, .922, .966]
    d.s.across("GRILLE BAR", "alu", G, zs if d.near else zs, [(-.012, -.013), (.000, -.014), (.005, -.008), (.005, .008), (.000, .014), (-.012, .013)], .004, short=.004)
    if d.near:
        P, N = LV.along(d.s, grown(G, -.004), "front", .06 if d.close else .15)
        d.out.append(bar("GRILLE FRAME", "chrome", P, [(-.012, -.006), (.004, -.006), (.007, -.002), (.007, .003), (.004, .007), (-.012, .007)], N, closed=True))
    _badge(d)
    return d.done()


def painted(v):
    """A panel in the van's colour with five lying slots each side of the badge."""
    d = On("old", v, "grille")
    s = d.s
    for z in (.795, .840, .885, .930, .970)[::1 if d.near else 2]:
        for k in (1, -1):
            o = rounded([(.095, z - .0125), (.510, z - .0125), (.510, z + .0125), (.095, z + .0125)], .012, 4 if d.near else 1)
            s.sunk("GRILLE SLOT", s.by("front", o if k > 0 else o[::-1] * [-1, 1]), .026, "body", "dark", gap=.0005, r=.003 if d.near else 0)
    s.cut("GRILLE PANEL", s.by("front", G), "body", gap=.003, r=.004, depth=.018, lift=.003)
    _badge(d)
    return d.done()


KIT = dict(fits=FITS)
STAND = lambda v: {"bumper": Mount((.085, 0.0, .005), (1.0, 0.0, 0.0), .92, .20)}                             # noqa: E731
MODULES = (
    Part("old_bumper_chrome", "Chrome, with horns", chrome, slot="bumper", **KIT, weight=5, ahead=lambda v: .03, mounts=lambda v: {"bumper": Mount((.105, 0.0, .005), (1.0, 0.0, 0.0), .92, .20)}),
    Part("old_bumper_grey", "Light grey, with black caps", grey, slot="bumper", **KIT, weight=6, mounts=STAND, beside=lambda v: .03),
    Part("old_lamps_square", "Square lamps", square, slot="headlamps", forms=("van_old",), **KIT, weight=6),
    Part("old_grille_bars", "Bright bars", bars, slot="grille", forms=("van_old",), **KIT, weight=4),
    Part("old_grille_painted", "Painted, with slots", painted, slot="grille", forms=("van_old",), **KIT, weight=4),
)
