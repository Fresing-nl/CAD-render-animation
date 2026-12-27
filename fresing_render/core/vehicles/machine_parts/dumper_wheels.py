"""The dumpers' wheels (task 0891f): wide air tyres with slanting lugs that lock into each other over the middle, on deep rims in the machine's own colour or
a light grey, and the rigid truck's rear pair as one wheel.

A wheel is drawn as the left one, its middle at 0, its outside at + y.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, math, pick
from ..kit import tube
from . import dumper_forms as D
from ._kit import Run, Shape
from .earth_wheels import WASKS
from .runs import ROWS

# a lug, half of the tread: how far round (one lug and its gap = 1), how far across (0 = the middle, 1 = the shoulder)
HAUL = [(-.02, .035), (.40, .035), (.80, .50), (.98, .80), (1.02, 1.0), (.50, 1.0), (.44, .80), (.26, .52)]
FARM = [(-.04, -.05), (.30, -.05), (.78, .48), (1.06, .84), (1.10, 1.0), (.72, 1.0), (.66, .84), (.36, .48)]
ROCK = [(.03, .05), (.60, .05), (.66, .40), (.80, .72), (.84, 1.0), (.26, 1.0), (.20, .72), (.06, .42)]
#          lugs, deep (m at R = 0.8), pitch (m at R = 0.8), how round the tread falls, the rim's radius by the tyre's
KINDS = {"haul": (HAUL, .046, .265, .42, .485), "farm": (FARM, .058, .300, .34, .50), "rock": (ROCK, .052, .300, .30, .455)}


def tyre(R, w, q, kind, inner=False, lean=False) -> list:
    H, b = R - q, w / 2
    O, deep, pitch, crown, _q = KINDS[kind]
    deep, pitch = deep * (R / .8) ** .7, pitch * (R / .8) ** .75
    r0 = R - deep
    fall = lambda v: .03 * b * (np.abs(v) / b) ** 2 + crown * b * np.maximum(np.abs(v) / b - .72, 0) ** 1.7 / .28 ** .7      # noqa: E731    how the tread falls to its shoulder
    if not X.near():
        return [D.turned("TYRE", "rubber", [(q, -.85 * b), (R - .02, -.92 * b), (R - .02, .92 * b), (q, .85 * b)], 9, 45)]
    wall = [(q - .004, .74), (q + .012, .85), (q + .040, .885), (q + .055, .94), (q + .26 * H, .985), (q + .44 * H, 1.0), (q + .58 * H, .995), (q + .60 * H, 1.006), (q + .63 * H, 1.006), (q + .65 * H, .988)]
    if inner or not K.close():                                        # (nobody comes near the inner one of a pair)
        wall = [wall[0], wall[4], wall[-1]]
        wall = [wall[0], wall[-1]] if not K.close() and (lean or inner) else wall
    elif lean:
        wall = [wall[i] for i in (0, 2, 4, 5, 7, 8, 9)]
    top = [(r0 - fall(v * b), v) for v in pick((.95, .82, .5, 0) if lean else (.95, .86, .74, .5, .2, 0), (.92, 0) if lean else (.92, .70, 0), (.9, 0))]
    P = [(r, v * b) for r, v in [p for p in wall if p[0] < top[0][0] - .004] + top]
    ps = [D.turned("TYRE", "rubber", [(r, -y) for r, y in P[:-1]] + P[::-1], pick(36 if inner else 44 if lean else 50, 12 if inner else 18 if lean else 22, 9), pick(50, 46, 45))]
    if inner and not K.close():
        return ps
    n = min(22, max(12, round(2 * math.pi * R / pitch)))
    go = 2 * math.pi * R / n
    o = np.array(O)
    if inner or not K.close():
        o = o[[0, 1, 2, 4, 5, 7]] if K.close() or not inner else o[[0, 1, 4, 5]]
    for s in BOTH:
        a = (o + [(.5 if s < 0 else 0), 0]) * [go, s * b * .985]
        p = K.slab("TYRE BLOCK", "rubber", K._ccw(a), K.FLAT, -.016, deep, pick(0 if inner else .006, 0, 0), seg=1, both=False, angle=35)
        p.T = p.T[(p.V[p.T][:, :, 2] > -.0155).any(1)]                # nobody sees its foot
        ps.append(K._around(K._wrapped(p, r0, fall), n))
    return ps


def rim(R, w, q, mat, drum, hub, bolts=12, dish=.10, lean=False) -> list:
    """From outside: the flange, the loose ring that locks it, the bed running in to the disc, the disc with its bolts, the hub with its cover and its screws."""
    b, n, d = w / 2, pick(40 if lean else 48, 14 if lean else 18, 9), dish * w                          # d = the disc
    if not X.near():
        return [D.turned("RIM", mat, [(0, hub * w), (0, -.1 * w), (q, .70 * b)], n, 45)]
    f = [(q - .010, -b * .70), (q + .028, -b * .88), (q + .036, -b * .92), (q + .020, -b * .95), (q - .024, -b * .80), (q - .036, d - .022), (q * .55, d - .022), (q * .55, d), (q * .80, d), (q - .060, d + .010), (q - .040, d + .030), (q - .028, b * .74),
         (q + .012, b * .91), (q + .030, b * .950), (q + .038, b * .920), (q + .026, b * .87), (q - .010, b * .70)]
    if lean and K.close():
        f = [f[i] for i in (5, 6, 7, 8, 10, 11, 12, 13, 14, 16)]
    if not K.close():
        f = [f[i] for i in (5, 6, 7, 10, 13, 16)]
    out = [D.turned("RIM", mat, f, n, 14)]
    if K.close() and not lean:
        out.append(D.turned("LOCK RING", mat, [(q - .022, b * .800), (q - .006, b * .835), (q - .010, b * .856), (q - .028, b * .820)], n, 38))
    h, g = hub * w, .44 * q
    case = [(0, -.20 * w), (g * .96, -.20 * w), (g * .96, d + .012), (q * .62, d + .012), (q * .62, d + .026), (g * 1.04, d + .034), (g, d + .042), (g * .97, h - .026), (g * .90, h), (g * .70, h), (g * .68, h - .010), (g * .34, h - .010), (g * .32, h + .010), (0, h + .010)]
    if not K.close():
        case = [case[i] for i in (0, 3, 7, 8, 13)]
    out.append(D.turned("HUB", drum, case, pick(36, 14, 9), 14))
    if K.close():
        k = (R / .8) ** .5
        ring = lambda c, r, y, dd, m: [p for i in range(c) for p in X.screw((r * math.cos(i * 2 * math.pi / c), y, r * math.sin(i * 2 * math.pi / c)), (0, 1, 0), dd, m, washer=False)]      # noqa: E731
        out += ring(bolts, q * .70, d, .026 * k, "zinc") + ring(9, g * .80, h, .014 * k, "castiron")
        out += [D.turned("HUB PLUG", "zinc", [(0, 0), (.013, 0), (.013, .008), (0, .008)], 6).moved(t=(g * .50, h - .011, 0)), tube("VALVE", "brass", [(q - .075, d - .002, 0), (q - .060, d + .06, 0)], .005, 6)]
    return out


def wheel(kind, mat="body", drum="body", bolts=12, hub=(.40, .30), dish=.10):
    @drawn
    def make(v):
        R, w = v.tyre_r, v.tyre_w
        q = KINDS[kind][4] * R
        return [tyre(R, w, q, kind), rim(R, w, q, mat, drum, hub[0 if v.driven else 1], bolts, dish)]
    return make


PAIR = .143                                                           # the gap between two rear tyres by the width of both


@drawn
def rock(v):
    """The rigid truck's wheel: one tyre in front; behind, where the row says ``driven``, two beside each other on one hub, ``tyre_w`` over both."""
    R = v.tyre_r
    q = KINDS["rock"][4] * R
    if not v.driven:
        return [tyre(R, v.tyre_w, q, "rock"), rim(R, v.tyre_w, q, "body", "body", .16, 20, -.06)]
    w = v.tyre_w * (1 - PAIR) / 2
    y = (v.tyre_w - w) / 2
    if not X.near():
        return [tyre(R, v.tyre_w, q, "rock"), rim(R, v.tyre_w, q, "body", "body", .10, 20, -.30)]
    own = X.flat([tyre(R, w, q, "rock", lean=True), rim(R, w, q, "body", "body", .10, 16, -.30, True)])
    inner = X.flat([tyre(R, w, q, "rock", True)])
    b = w / 2
    base = D.turned("RIM", "body", [(q - .03, -b * .9), (q + .034, -b * .94), (q + .034, -b * .88), (q, -b * .75), (q, 2 * y - b * .75), (q - .03, 2 * y - b * .75)], pick(40, 14, 9), 14)
    return [p.moved(t=(0, y, 0)) for p in own] + [p.moved(t=(0, -y, 0)) for p in [*inner, base]]


def two(v):
    """Two axles: tyres of one size in front, pairs of them behind."""
    n = dict(v.n)
    return [(0.0, round((n["over1"] - v.tyre_w) / 2, 4), True, True, False, False), (-v.wheelbase, round((n["over2"] - v.rear_w) / 2, 4), False, False, True, False)]


def fits(v) -> list:
    """Between its axles hang the tank, the air bottles and the lifting cylinders; over its cab reaches the bed."""
    n, out = dict(v.n), []
    short, high = round(n["wheelbase"] - .06 * v.rear_r, 2), round(n["top"] + .06 * v.rear_r, 2)
    if v.wheelbase < short - 1e-6:
        out.append((f"On a shorter wheelbase the rear tyres would touch the tank and the lifting cylinders: this one has at least {short:.2f} m", ("wheelbase",)))
    if v.wheelbase > (far := round(1.05 * n["wheelbase"], 2)) + 1e-6:
        out.append((f"On a longer wheelbase the rear tyres would stand behind the frame: this one has at most {far:.2f} m", ("wheelbase",)))
    if v.top > high + 1e-6:
        out.append((f"A higher cab would touch the bed that reaches over it: this one is at most {high:.2f} m", ("top",)))
    return out


MODULES = (
    Shape("haul_wheel", "Wheel with slanting lugs", wheel("haul"), asks=WASKS), Shape("site_wheel", "Wheel with bars, light rim", wheel("farm", "alu_paint", "alu_paint", 8, (.30, .22), .02), asks=WASKS), Shape("rock_wheel", "Wheel for rock", rock, asks=WASKS),
    Run("four_rock", "Two in front, twice two behind", None, weight=5, fits=fits, asks=(*ROWS, "n", "top"), wheels=two, steers=("front",), angle={"front": 39.0}, shapes={"wheel": "rock_wheel", "axle": "earth_axle"}))
