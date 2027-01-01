"""The big wheels of loaders and dumpers (task 0891f): air tyres with blocks or bars on a rim of three rings, the hub with its gears inside, the axle.

A wheel is drawn as the left one, its middle at 0, its outside at + y. ``Run.shapes`` of a machine's wheels names which of them it has.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, math, pick, rounded
from ..kit import Model, cross, prism, rbox, revolve, tube
from ._kit import SIDE, Run, Shape
from .runs import ROWS, four

BLOCK = [(-.04, .05), (.52, .03), (.60, .30), (.70, .44), (.78, .80), (.79, 1.0), (.13, 1.0), (.12, .80), (.02, .52)]          # a loader's: round the tread 0 … 1, across 0 … 1
BAR = [(-.05, -.06), (.26, -.06), (.62, .40), (.92, .80), (.96, 1.0), (.62, 1.0), (.58, .80), (.30, .42)]         # for soft ground: bars that meet in the middle


def rim_of(R) -> float:
    return min(.50 * R, .335 * (R / .67) ** (.5 if R < .9 else .75))


def tyre(R, w, q, style="block") -> list:
    """The tyre: a carcass with round walls, its blocks laid round it."""
    H, b = R - q, w / 2
    deep = {"block": .042, "bar": .062}[style] * (R / .67) ** .6
    r0 = R - deep
    fall = lambda v: .03 * b * (np.abs(v) / b) ** 2 + .34 * b * np.maximum(np.abs(v) / b - .74, 0) ** 1.7 / .26 ** .7      # noqa: E731    how the tread falls to its shoulder
    out = [(q - .004, .72), (q + .010, .83), (q + .040, .87), (q + .055, .93), (q + .30 * H, .985), (q + .48 * H, 1.0), (q + .62 * H, .992), (q + .64 * H, 1.006), (q + .67 * H, 1.006), (q + .69 * H, .985)]
    if not K.close():
        out = [out[0], out[5], out[-1]]
    top = [(r0 - fall(v * b), v) for v in pick((.95, .86, .74, .5, .2, 0), (.92, .70, 0), (.9, 0))]
    if not X.near():
        return [X.turned("TYRE", "rubber", [(q, -.85 * b), (R - .02, -.92 * b), (R - .02, .92 * b), (q, .85 * b)], 9, 45)]
    half = [(r, v) for r, v in out if r < top[0][0] - .004] + top
    P = [(r, v * b) for r, v in half]
    ps = [X.turned("TYRE", "rubber", [(r, -y) for r, y in P[:-1]] + P[::-1], pick(50, 22, 9), pick(50, 46, 45))]
    n = min(20, max(12, round(2 * math.pi * R / ({"block": .235, "bar": .245}[style] * (R / .67) ** .65))))
    step = 2 * math.pi * R / n
    o = np.array(BLOCK if style == "block" else BAR)
    if not K.close():
        o = o[[0, 1, 3, 5, 6, 8]] if style == "block" else o[[0, 1, 3, 4, 5, 7]]
    for s in BOTH:
        a = (o + [(.5 if s < 0 else 0), 0]) * [step, s * b * .985]
        p = K.slab("TYRE BLOCK", "rubber", K._ccw(a), K.FLAT, -.016, deep, pick(.006, 0, 0), seg=1, both=False, angle=35)
        p.T = p.T[(p.V[p.T][:, :, 2] > -.0155).any(1)]                # nobody sees its foot
        ps.append(K._around(K._wrapped(p, r0, fall), n))
    return ps


def rim(R, w, q, nuts=16, mat="rim_satin", drum="greypaint", hub=.34) -> list:
    """Seen from outside: the flange, the loose ring that locks it, the base running in to the disc, its nuts, the hub's gear case with its cover."""
    b = w / 2
    n = pick(44, 18, 9)
    d = .12 * w                                                       # the disc
    if not X.near():
        return [X.turned("RIM", mat, [(0, hub * w), (0, -.1 * w), (q, .70 * b)], n, 45)]
    flange = [(q - .010, -b * .70), (q + .026, -b * .86), (q + .034, -b * .90), (q + .020, -b * .93), (q - .024, -b * .80), (q - .032, d - .018), (q * .56, d - .018), (q * .56, d), (q - .040, d), (q - .030, d + .016), (q - .024, b * .78),
              (q + .012, b * .90), (q + .030, b * .935), (q + .037, b * .905), (q + .026, b * .86), (q - .010, b * .70)]
    if not K.close():
        flange = [flange[i] for i in (5, 6, 7, 8, 12, 15)]
    out = [X.turned("RIM", mat, flange, n, 38)]
    if K.close():                                                     # the ring in its groove
        out.append(X.turned("LOCK RING", "steel", [(q - .020, b * .800), (q - .006, b * .832), (q - .010, b * .852), (q - .026, b * .818)], n, 38))
    h, g = hub * w, .47 * q
    case = [(0, -.20 * w), (g * .96, -.20 * w), (g * .96, d + .012), (q * .60, d + .012), (q * .60, d + .026), (g * 1.02, d + .034), (g, d + .040), (g * .97, h - .022), (g * .90, h), (g * .66, h), (g * .64, h - .008), (g * .30, h - .008), (g * .28, h + .006), (0, h + .006)]
    if not K.close():
        case = [case[i] for i in (0, 3, 7, 8, 13)]
    out.append(X.turned("HUB", drum, case, pick(36, 14, 9), 14))
    ring = lambda k, r, y, dd, mat_="zinc": [p for i in range(k) for p in X.screw((r * math.cos(i * 2 * math.pi / k), y, r * math.sin(i * 2 * math.pi / k)), (0, 1, 0), dd, mat_, washer=False)]      # noqa: E731
    if K.close():
        out += ring(nuts, q * .535, d + .024, .022 * (R / .67) ** .5) + ring(9, g * .78, h, .014 * (R / .67) ** .5, "castiron")
        out += [X.turned("HUB PLUG", "zinc", [(0, 0), (.013, 0), (.013, .008), (0, .008)], 6).moved(t=(g * .45, h - .009, 0)), tube("VALVE", "brass", [(q - .07, d - .002, 0), (q - .055, d + .05, 0)], .005, 6)]
    return out


def wheel(style, nuts=16, mat="rim_satin", drum="greypaint"):
    @drawn
    def make(v):
        R, w = v.tyre_r, v.tyre_w
        q = rim_of(R)
        return [tyre(R, w, q, style), rim(R, w, q, nuts, mat, drum if v.driven else "greypaint", .34 if v.driven else .26)]
    return make


@drawn
def axle(v):
    """A cast axle: the case with the gears in the middle, a tapered arm to each side, the seats it is bolted to the frame with, the brake's drum."""
    r, t, w = v.r, max(v.track, .12), v.wide
    k = r / .14
    if not X.near():
        return [tube("AXLE", "castiron", [(0, -t, 0), (0, t, 0)], r, 5)]
    n = pick(28, 12, 5)
    c = min(.55 * t, .30 * k)                                         # half the middle's width
    prof = [(0, -t), (r * 1.25, -t), (r * 1.25, -t + .035), (r * .80, -t + .06), (r * 1.02, -c), (r * 1.60, -c * .55), (r * 1.72, 0), (r * 1.60, c * .55), (r * 1.02, c), (r * .80, t - .06), (r * 1.25, t - .035), (r * 1.25, t), (0, t)]
    out = [X.turned("AXLE", "castiron", prof, n, 50)]
    if v.driven:
        out += [revolve("DIFFERENTIAL", "castiron", [(r * 1.35, -.02), (r * 1.35, r * 1.4), (r * 1.15, r * 1.55), (r * .55, r * 2.0), (r * .55, r * 2.25), (0, r * 2.25)], n, "x", 40).moved(np.diag([-1.0, -1.0, 1.0]))]
        if K.close():
            out += [p for i in range(12) for p in X.screw((-r * 1.4, r * 1.22 * math.cos(i * math.pi / 6), r * 1.22 * math.sin(i * math.pi / 6)), (-1, 0, 0), .014, "castiron", washer=False)]
    for s in BOTH:
        out.append(tube("HUB", "castiron", [(0, s * (t - .02), 0), (0, s * (t + w), 0)], r * (.55 if v.steered else .95), pick(20, 10, 5)))
        if c + .05 < t - .10:
            y = s * (c + min(.10 * k, (t - .06 - c) / 2))
            out.append(rbox("AXLE SEAT", "castiron", (r * 1.7, .16 * k, r * .55), (0, y, r * .85), .008 if K.close() else 0, 1))
            if K.close():
                for a in BOTH:
                    for e in BOTH:
                        out += X.screw((a * r * .62, y + e * .05 * k, r * 1.12), (0, 0, 1), .018)
    return out


WASKS = ("tyre_r", "tyre_w", "tyre", "driven")


def six(v):
    """Three axles, the last two close together: a dumper that bends."""
    a = round((v.width - v.tyre_w) / 2, 4)
    d = dict(v.n)["pair"]
    return [(0.0, a, True, False, True, False), (-v.wheelbase + d, a, False, False, True, False), (-v.wheelbase, a, False, False, True, False)]


MODULES = (
    Shape("block_wheel", "Wheel with blocks", wheel("block", 20, "body"), asks=WASKS), Shape("bar_wheel", "Wheel with bars", wheel("bar", 10, "body"), asks=WASKS), Shape("old_wheel", "Wheel with blocks, painted rim", wheel("block", 16, "body", "body"), asks=WASKS),
    Shape("earth_axle", "Axle", axle, asks=("track", "r", "driven", "steered", "wide")),
    Run("four_block", "Four, tyres with blocks", None, weight=5, asks=ROWS, wheels=four, shapes={"wheel": "block_wheel", "axle": "earth_axle"}),
    Run("four_old", "Four, painted rims", None, weight=1, asks=ROWS, wheels=four, shapes={"wheel": "old_wheel", "axle": "earth_axle"}),
    Run("four_bar", "Four, tyres with bars", None, weight=4, asks=ROWS, wheels=four, shapes={"wheel": "bar_wheel", "axle": "earth_axle"}),
    Shape("yard_wheel", "Wheel with bars, plain rim", wheel("bar", 8, "rim_satin", "rim_satin"), asks=WASKS),
    Run("four_yard", "Four, tyres with bars, plain rims", None, weight=5, asks=ROWS, wheels=four, shapes={"wheel": "yard_wheel", "axle": "earth_axle"}),
    Run("six_bent", "Six, the last four in pairs", None, weight=5, asks=(*ROWS, "n"), wheels=six, steers=("bent",), shapes={"wheel": "block_wheel", "axle": "earth_axle"}))

del cross, prism, rounded, SIDE
