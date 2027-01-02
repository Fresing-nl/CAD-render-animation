"""Mirrors (task 0903b): two heads on one arm, both in one housing, a long steel arm for wide loads, a camera wing. They hang on the door. Drawn in the vehicle's own directions from the
slot's zero: x forward, y out, z up."""
from __future__ import annotations

import math

import numpy as np

from ..slots import Part
from ..spec import Field, Option
from ._draw import Draw, box, loft, rbox, rounded, tube

ASKS = ("outline", "bow", "lean")
CAPS = Field("caps", "Caps", (Option("black", "Black", 3), Option("body", "As the cab", 2), Option("chrome", "Chrome")))


def head(v, h, w, d, cap, panes=((0.0, 1.0),), taper=.0, name="MIRROR"):
    """A mirror's head round its middle: a full shell in front, a black rim, the glass behind. ``panes`` = (from, to) shares of its height; ``taper`` = how much slimmer it gets upwards."""
    n, m = v.pick(28, 18, 8), v.pick(9, 6, 3)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)

    def outline(k):                                                            # a rounded rectangle, (across, up)
        c, s = np.cos(a), np.sin(a)
        q = np.stack([np.sign(c) * np.abs(c) ** .42, np.sign(s) * np.abs(s) ** .30], 1) * [w / 2 * k, h / 2 * (k if k > .8 else k * .4 + .6 * k ** .5)]
        return q * np.stack([1 - taper * q[:, 1] / h, np.ones(n)], 1)
    t = np.linspace(0, 1, m)[:, None]
    xs, ks = d * (.30 + .70 * np.sin(t * math.pi / 2)), np.maximum(np.cos(t * math.pi / 2) ** .42, .06)
    shell = [np.column_stack([np.full(n, x), outline(float(k))]) for x, k in zip(xs[:, 0], ks[:, 0])]
    rim = [np.column_stack([np.full(n, x), outline(k)]) for x, k in ((0, .96), (.012, 1.0), (d * .29, 1.01))]
    out = [loft(name, cap, shell, angle=50), loft(name + " FRAME", "gloss" if cap != "chrome" else "black", rim, angle=40)]
    for lo, hi in panes:
        gap = .010
        z0, z1 = -h / 2 + lo * h + gap, -h / 2 + hi * h - gap
        o = np.asarray(rounded([(-w / 2 + .016, z0), (w / 2 - .016, z0), (w / 2 - .016, z1), (-w / 2 + .016, z1)], .022, v.pick(4, 3, 1)))
        from ._draw import cross, soft
        out += [p.moved(np.diag([-1.0, 1, 1]), (-.003, 0, 0)) for p in soft(name + " GLASS", "mirror", cross(o), .0, .003, .001 if v.near else 0)]
    return out


def at(parts, place, turn=0.0):
    a = math.radians(turn)
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    return [p.moved(R, place) for p in parts]


def foot(d, x, z):
    """Where the arm is bolted to the door."""
    y = d.at(x, z)[0]
    d.free(rbox("MIRROR FOOT", "black", (.10, .034, .085), (x, y + .010, z), .012, 2))
    if d.v.close:
        d.free(rbox("MIRROR GASKET", "rubber", (.109, .012, .094), (x, y, z), .005, 1),
               tube("HEATER CABLE", "rubber", [(x, y-.014, z), (x, y+.038, z-.026),
                                               (x+.014, y+.056, z-.016), (x+.02, y+.058, z)], .004, 6))
    if d.v.near:
        d.free([rbox("MIRROR FOOT BOLT", "steel", (.016, .010, .016), (x + k * .030, y + .029, z), .004, 1) for k in (1, -1)])
    return np.array([x, y + .02, z])


def two(v):
    """Two heads on one arm: the main mirror tall above, the wide-angle one under it."""
    d = Draw(v, "side")
    z1, z0 = d.b0 + .83 * d.high, d.b0 + .06 * d.high
    p, q = foot(d, .10, z1), foot(d, .08, z0)
    y = .215
    d.free(tube("MIRROR ARM", "black", [p, p + [.05, .10, .02], (.13, y, z1 + .012), (.12, y, z1 - .06)], .015, 10, spline=5), tube("MIRROR ARM", "black", [q, q + [.05, .10, -.01], (.12, y, z0 + .01), (.12, y, z0 + .10)], .013, 10, spline=5),
           tube("MIRROR ARM", "black", [(.12, y, z1 - .02), (.12, y, z0 + .06)], .012, 8))
    mid = z1 - .10 - .19
    d.free(at(head(v, .40, .235, .115, v.caps, taper=.10), (.055, y, mid + .02), -8), at(head(v, .205, .220, .105, v.caps), (.055, y, mid - .315), -8))
    return d.done()


def guarded(v):
    """Split mirrors with a replaceable protective loop clamped to the upright."""
    m = two(v)
    d = Draw(v, "side")
    top = d.b0 + .83*d.high
    z = top-.29
    d.free(tube("MIRROR GUARD", "steel", [(.12, .215, top-.056), (.192, .223, top-.06),
                                            (.21, .316, top-.085), (.21, .352, top-.137),
                                            (.21, .352, z-.35), (.21, .316, z-.407),
                                            (.175, .226, z-.44), (.12, .215, z-.44)], .012, 10))
    if v.near:
        for h in (top-.056, z-.44):
            d.free(rbox("GUARD CLAMP", "black", (.052, .044, .044), (.13, .215, h), .008, 1),
                   tube("CLAMP PIN", "steel", [(.14, .19, h), (.14, .241, h)], .008, 6))
    m.parts.extend(d.parts)
    return m


def one(v):
    """One tall housing with both glasses in it, on a single broad foot; it narrows downwards."""
    d = Draw(v, "side")
    z = d.b0 + .50 * d.high
    p = foot(d, .10, z + .16)
    q = foot(d, .08, z - .20)
    y = .190
    d.free(at(head(v, .72, .262, .135, v.caps, ((.36, 1.0), (.0, .34)), taper=-.14), (.045, y, z), -8))
    for a, k in ((p, 1), (q, -1)):
        d.free(rbox("MIRROR ARM", "black", (.060, .16, .050), (a[0], a[1] + .065, a[2]), .018, 3))
    return d.done()


def long(v):
    """For wide loads: a frame of steel tube that carries the mirrors far out, braced from below; plain square heads."""
    d = Draw(v, "side")
    z1, z0 = d.b0 + .86 * d.high, d.b0 + .06 * d.high
    p, q = foot(d, .10, z1), foot(d, .08, z0)
    y = .400
    d.free(tube("MIRROR ARM", "stainless" if v.caps == "chrome" else "black", [p, p + [.02, .12, .0], (.12, y - .06, z1), (.12, y, z1 - .05), (.12, y, z0 + .05), (.12, y - .06, z0), q + [.02, .12, 0], q], .014, 10, spline=4),
           tube("MIRROR ARM", "steel", [(.12, .06, z1 - .02), (.12, y - .01, (z0 + z1) / 2 + .1)], .008, 6))
    mid = (z1 + z0) / 2
    d.free(at(head(v, .44, .215, .075, v.caps), (.105, y, mid + .125), -6), at(head(v, .20, .205, .075, v.caps), (.105, y, mid - .225), -6))
    if v.near:
        d.free([rbox("MIRROR CLAMP", "steel", (.040, .040, .030), (.12, y, mid + k), .006, 1) for k in (.30, -.06, -.135, -.32)])
    return d.done()


def camera(v):
    """Cameras in place of mirrors: a slim wing high over the door, its eye looking back."""
    d = Draw(v, "side")
    z = d.b0 + .90 * d.high
    y0 = d.at(.06, z)[0]
    n, m = v.pick(20, 12, 8), v.pick(9, 6, 3)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rows = []
    for t in np.linspace(0, 1, m):
        c, k = np.array([.08 - .085 * t ** 1.5, y0 - .012 + .33 * t, z + .030 * t]), 1 - .38 * t
        rows.append(np.stack([c[0] + .090 * k * np.cos(a), np.full(n, c[1]), c[2] + .022 * k * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .8], 1))
    tip = rows[-1].mean(0)
    d.free(loft("MIRROR ARM", v.caps if v.caps != "black" else "gloss", rows, angle=50))
    d.free(rbox("MIRROR", v.caps if v.caps != "black" else "black", (.150, .062, .070), tip + [-.010, .018, -.012], .024, 4))
    d.free(rbox("MIRROR GLASS", "gloss", (.008, .046, .050), tip + [-.086, .018, -.012], .004, 1), rbox("MIRROR FOOT", "black", (.21, .026, .058), (.08, y0 + .006, z), .010, 2))
    if v.near:
        from ._draw import revolve
        d.free([revolve("MIRROR CAMERA", "lens_glass", [(0, -.010), (.010, -.007), (.012, 0)], 12, "x").moved(t=tip + [-.089, .018, k]) for k in (-.022, .002)])
    return d.done()


MIRROR = dict(slot="mirrors", asks=ASKS, fits=("truck", "now"), fields=(CAPS,))
MODULES = (
    Part("mirror_guard", "With steel guards", guarded, **MIRROR, weight=0),
    Part("mirror_two", "Two heads", two, **MIRROR, weight=3),
    Part("mirror_one", "In one housing", one, **MIRROR, weight=2),
    Part("mirror_long", "On a long arm, for wide loads", long, **{**MIRROR, "fits": ("truck", "now", "long_arm")}, weight=.7),
    Part("mirror_camera", "Cameras", camera, **MIRROR, weight=1, ages=("now", "new")),
)
