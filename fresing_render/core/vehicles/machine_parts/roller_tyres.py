"""The roller on rubber wheels (task 0891g): four smooth tyres in front that steer in two pairs, four or three behind that run in the gaps the front ones leave, a
body between them that is filled with ballast.

The numbers belong to the 27 t one; ``s`` = ``n["big"]`` = this one's size against that. ``tracks`` says where each tyre runs.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, m3, rbox
from ._kit import Bench, Body, Extra, Node, Put, Rig, Run, Shape
from .loader_bodies import rail
from .roller_parts import aim
from .roller_road import lamp
from .site_shell import grip, latch, letters, shell, tread, z_at

ASKS = ("rear", "nose", "under", "floor", "deck", "seat", "room", "width", "wheelbase", "tyre_r", "tyre_w", "rear_r", "rear_w", "lifts", "n", "exhaust")


def tracks(v, seven=False) -> tuple:
    """(y of the front tyres, y of the rear ones), from the right to the left."""
    half = v.width / 2 - v.tyre_w / 2
    n = 7 if seven else 8
    y = [round(-half + 2 * half * i / (n - 1), 4) for i in range(n)]
    return tuple(y[0::2]), tuple(y[1::2])


def places(v) -> dict:
    s, R = dict(v.n)["big"], v.tyre_r
    half = v.width / 2 - v.tyre_w / 2
    sweep = math.hypot(half * 2 / 7 + v.tyre_w / 2, R)                # what a pair of front tyres sweeps as it turns
    return {"s": s, "zc": R * .985, "zb": round(1.985 * R + .055, 4), "x1": -sweep - .045, "x0": -v.wheelbase + v.rear_r + .06, "low": .34 * s + .02, "w": v.width / 2 - .02}


@dataclass(frozen=True)
class Look:
    edge: float = .035
    nose: float = .16
    fall: float = .16
    old: bool = False


NOW, OLD = Look(), Look(.014, .03, .0, True)


def body(q):
    @drawn
    def make(v):
        b, p = Bench(v), places(v)
        s, zb, w, near = p["s"], p["zb"], p["w"], X.near()
        zf = v.floor - .015                                           # the deck the driver stands on
        xf, xr, xh = v.nose, v.rear, v.seat[0] - v.room[0] / 2 - .035
        hw = v.room[1] / 2
        e = q.edge * s
        # ---- the ballast box: over the wheels in front and behind, down between them
        P = [(xf, zb), (xf, zf - q.fall * s - .02), (xf - .42 * s, zf), (xh - .02, zf), (xh - .02, zb), (p["x0"], zb), (p["x0"], p["low"]), (p["x1"], p["low"]), (p["x1"], zb)] if q.fall else [(xf, zb), (xf, zf), (xh - .02, zf), (xh - .02, zb), (p["x0"], zb), (p["x0"], p["low"]), (p["x1"], p["low"]), (p["x1"], zb)]
        k = 1.2 * e
        rr = [k, max(q.nose * s, k), .40 * s, k, k, .02, .10 * s, .10 * s, .02] if q.fall else [k, k, k, k, .02, .05, .05, .02]
        xs1, xs0 = p["x1"] - .22 * s, p["x1"] - .22 * s - .44         # the steps let into its side
        cuts = [m3.Manifold.cube((xs1 - xs0, .30, zf - p["low"] + .2)).translate((xs0, y - .15, p["low"] - .1)) for y in (w - .05, -w + .05)] if near else []
        hatch = rounded([(p["x0"] + .16 * s, p["low"] + .16 * s), (xs0 - .14 * s, p["low"] + .16 * s), (xs0 - .14 * s, zb - .06 * s), (p["x0"] + .16 * s, zb - .06 * s)], .05, pick(5, 1, 1))
        b.add(*shell("BALLAST BOX", "body", P, rr, w, e, gaps=(hatch,), cuts=cuts))
        for y in BOTH if near else ():
            b.add(*latch(xs0 - .20 * s, y * w, (p["low"] + zb) / 2, y))
            for z in np.linspace(p["low"] + .10, zf - .30, 3):
                b.add(rbox("STEP", "blackpaint", (xs1 - xs0, .17, .020), ((xs0 + xs1) / 2, y * (w - .105), z), 0, 0))
                b.add(*few([rbox("STEP TREAD", "greypaint", (.020, .16, .010), (x, y * (w - .10), z + .014), 0, 0) for x in np.linspace(xs0 + .04, xs1 - .04, 6)]))
            # plugs where water goes in and out
            b.add(*few(X.turned("DRAIN PLUG", "zinc", [(0, 0), (.032, 0), (.032, .012), (.020, .014), (.020, .024), (0, .024)], 8, 50).moved(aim((0, y, 0)), (p["x0"] + .30 * s, y * w, p["low"] + .08 * s))))
        # ---- the deck: plates to walk on, rails round its front, a cap to fill it by
        xd = xf - (.46 if q.fall else .06) * s
        c1, c0 = v.seat[0] + v.room[0] / 2, v.seat[0] - v.room[0] / 2
        if near:
            b.add(*tread("WALKWAY", "blackpaint", c1 + .07, xd, -w + .10, w - .10, zf + .006))
            for y in BOTH:
                ya = hw + .05, w - .06
                if ya[1] - ya[0] > .09:
                    b.add(*tread("WALKWAY", "blackpaint", c0 + .05, c1 + .05, *sorted((y * ya[0], y * ya[1])), zf + .006))
                b.add(*rail([(xd - .02, y * (w - .045), zf - .02), (xd - .02, y * (w - .045), zf + .62 * s), (xs1 + .10, y * (w - .045), zf + .62 * s), (xs1 + .10, y * (w - .045), zf - .02)], .017, .10))
                b.add(*rail([(xs0 - .05, y * (w - .045), zf - .02), (xs0 - .05, y * (w - .045), zf + .62 * s), (c0 + .08, y * (w - .045), zf + .62 * s), (c0 + .08, y * (w - .045), zf - .02)], .017, .10)) if xs0 - c0 > .45 else None
            b.add(*[k_.moved(aim((0, 0, 1)), (xd - .20 * s, .42 * w, zf + .005)) for k_ in (X.turned("WATER CAP", "plastic", [(0, 0), (.085, 0), (.085, .022), (.070, .036), (0, .036)], pick(26, 10, 6)),)])
        b.add(rbox("CAB BED", "blackpaint", (c1 - c0, 2 * hw - .06, .05), ((c0 + c1) / 2, 0, zf + .004), 0, 0))
        # ---- the engine's hood behind the driver
        zd, half = v.deck, w - .10 * s
        P = [(xh, zb), (xh, zd), (xr + .42 * s, zd - .05 * s), (xr + .06 * s, zd - .30 * s), (xr, zb)] if q.fall else [(xh, zb), (xh, zd), (xr, zd), (xr, zb)]
        r2 = [k, k, .30 * s, .18 * s, k] if q.fall else k
        xa, xb = xr + .30 * s, xh - .10 * s
        o = rounded([(xa, zb + .09 * s), (xb, zb + .09 * s), (xb, zd - .12 * s), (xa, z_at(P, xa) - .13 * s)], .05, pick(5, 1, 1))
        h = zd - zb
        pk = [(xb - .60 * s, xb - .10 * s, zb + .16 * s, zb + .16 * s + .5 * h, 7)]
        b.add(*shell("HOOD", "body", P, r2, half, e, gaps=(o,), pockets=pk, back=(half * .66, zb + .13 * s, zd - .36 * s, 9), top=(xh - .22 * s,)))
        for y in BOTH:
            b.add(*letters(f"FR {v.lifts:.0f}", .145 * s, ((xa + pk[0][0]) / 2 - .02, y * (half + .0008), zb + .55 * h), (0, y, 0)))
            if near:
                b.add(*latch(xa + .10 * s, y * half, zb + .22 * s, y))
                lamp(b, xf - .012, y * (w - .20 * s), (zb + zf - q.fall * s) / 2, y, s)
                yl = y * half * .84
                b.add(rbox("REAR LAMP", "plastic", (.03, .11, .25), (xr + .012, yl, zb + .30 * s), .008 if K.close() else 0, 1 if K.close() else 0))
                for i, (nm, fn, mm) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
                    b.lamp("REAR LAMP", f"{nm}.{'L' if y > 0 else 'R'}", fn, (.012, .088, .066), (xr - .008, yl, zb + .30 * s - .078 + .078 * i), (-1, 0, 0), .006, mm, **({"function": "left" if y > 0 else "right"} if fn == "indicator" else {}))
                b.add(X.slab("TIE DOWN EYE", "body", rounded([(xf - .30 * s, zb + .02), (xf - .30 * s, zb - .07), (xf - .18 * s, zb - .07), (xf - .18 * s, zb + .02)], .03, pick(4, 1, 1)), SIDE, *sorted((y * (w - .05), y * (w - .03))), 0))
        if K.close() and q.fall:
            b.add(*grip((xr + .30 * s, .16, z_at(P, xr + .30 * s) - .004), (xr + .30 * s, -.16, z_at(P, xr + .30 * s) - .004), (-.4, 0, 1), .010, .045))
        b.boxes = [((xf - xh, 2 * w, zf - zb), ((xf + xh) / 2, 0, (zf + zb) / 2)), ((p["x1"] - p["x0"], 2 * w, zb - p["low"]), ((p["x1"] + p["x0"]) / 2, 0, (zb + p["low"]) / 2)), ((xh - xr, 2 * half, zd - zb), ((xh + xr) / 2, 0, (zd + zb) / 2))]
        return b.done()
    return make


@drawn
def slew(v):
    """The ring under the body that a steered pair turns in."""
    r = v.r
    return [X.turned("SLEW RING", "castiron", [(0, -.024), (r, -.024), (r, .012), (0, .012)], pick(40, 14, 5)).moved(aim((0, 0, 1))), *few([X.screw((.87 * r * math.cos(a), .87 * r * math.sin(a), -.024), (0, 0, -1), .014) for a in np.radians(range(0, 360, 30))])]


@drawn
def yoke(v):
    """What a steered pair hangs in: an upright between its tyres, the axle through both, a plate under the ring. Its middle is the axle's."""
    s, d, up = v.r / .53, v.track, v.high                             # ``track`` = from its middle to a tyre's
    out = [X.slab("STEERING POST", "blackpaint", rounded([(-.17 * s, up - .010), (-.15 * s, .30 * s), (-.085 * s, .04 * s), (-.085 * s, -.05 * s), (0, -.10 * s), (.085 * s, -.05 * s), (.085 * s, .04 * s), (.15 * s, .30 * s), (.17 * s, up - .010)], [0, .10 * s, .06 * s, .04 * s, .06 * s, .04 * s, .06 * s, .10 * s, 0], pick(4, 1, 1)), SIDE, -.052 * s, .052 * s, pick(.008, 0, 0), seg=1),
           X.turned("SLEW RING", "castiron", [(0, up - .024), (.155 * s, up - .024), (.155 * s, up), (0, up)], pick(40, 14, 7)).moved(aim((0, 0, 1)), (0, 0, 0))]
    out.append(tube("AXLE", "castiron", [(0, -d - .06 * s, 0), (0, d + .06 * s, 0)], .055 * s, pick(20, 9, 5)))
    for e in BOTH:                                                    # scrapers over the tyres, with the pipe that wets them
        if X.near():
            z, x = .86 * v.r + .030, -.55 * v.r - .02
            out.append(rbox("SCRAPER BRACKET", "blackpaint", (.05, d * 1.0, .010), (x + .04 * s, e * d / 2, z + .018), 0, 0))
            out.append(X.slab("SCRAPER", "rubber", [(x - .030, z + .012), (x + .030, z + .034), (x + .026, z + .044), (x - .034, z + .022)], SIDE, *sorted((e * (d - v.wide * .40), e * (d + v.wide * .40))), 0))
    out.append(rbox("SCRAPER ARM", "blackpaint", (.40 * s, .030, .020), (-.30 * s, 0, .86 * v.r + .042), 0, 0)) if X.near() else None
    return out


@drawn
def rack(v):
    """The rear axle: plates down from the body between the tyres ``ys``, the axle through them, a scraper for each tyre."""
    ys, r, up = v.points, v.r, v.high
    s = r / .53
    out = [tube("AXLE", "castiron", [(0, ys[0] - .06, 0), (0, ys[-1] + .06, 0)], .060 * s, pick(20, 9, 5))]
    gaps = [(a + b) / 2 for a, b in zip(ys, ys[1:])]
    if not X.near():
        gaps = [gaps[0], gaps[-1]]
    for y in gaps:
        o = [(-.26 * s, up), (0, -.11 * s), (.26 * s, up)] if not X.near() else rounded([(-.26 * s, up), (-.10 * s, -.06 * s), (0, -.11 * s), (.10 * s, -.06 * s), (.26 * s, up)], [0, .06 * s, .06 * s, .06 * s, 0], pick(5, 1, 1))
        out.append(X.slab("AXLE HANGER", "blackpaint", o, SIDE, y - .040 * s, y + .040 * s, pick(.008, 0, 0), seg=1))
        out += few([X.boss("AXLE EYE", (0, y, 0), .055 * s, .095 * s, mat="castiron")])
    if X.near():
        z, x = .86 * r + .030, .55 * r + .02
        out.append(tube("WATER PIPE", "zinc", [(x, ys[0] - .08, z + .040), (x, ys[-1] + .08, z + .040)], .012, pick(8, 4, 3)))
        out += [rbox("SCRAPER BRACKET", "blackpaint", (.05, .024, up - z - .01), (x, y, (up + z + .04) / 2), 0, 0) for y in gaps]
        out += [X.slab("SCRAPER", "rubber", [(x + .030, z + .012), (x - .030, z + .034), (x - .026, z + .046), (x + .034, z + .024)], SIDE, y - .42 * v.wide, y + .42 * v.wide, 0) for y in ys]
    return out


def on_tracks(seven):
    def more(v, rig):
        """The tyres put where their tracks are: the front ones in two pairs that turn about their middles."""
        p, (f, r) = places(v), tracks(v, seven)
        z, R = round(p["zc"], 4), v.tyre_r
        for i, pair, name in (("wheel_fl", f[2:], "Front pair, left"), ("wheel_fr", f[:2], "Front pair, right"), ("wheel_rl", r[len(r) // 2:], "Rear wheels, left"), ("wheel_rr", r[:len(r) // 2], "Rear wheels, right")):
            n = rig.nodes[i]
            mid = round(sum(pair) / len(pair), 4)
            n.at, n.name = (n.at[0], mid, z), name
        old = next(q for q in rig.puts if q.kind == "wheel")
        rig.puts = []
        for x, ys, front in ((0.0, f, True), (-v.wheelbase, r, False)):
            m = len(ys) // 2
            for k, y in enumerate(ys):
                left = k >= m
                out_ = 1 if (k % 2 if front or len(ys) == 4 else left) else -1        # its dish looks away from what holds it
                rig.puts.append(Put(old.shape, old.v if front else {**old.v, "driven": True}, f"wheel_{'f' if front else 'r'}{'l' if left else 'r'}", (x, y, z), "wheel", (1, out_)))
        high = round(p["zb"] - .026 - z, 4)
        for i, pair in (("wheel_fl", f[2:]), ("wheel_fr", f[:2])):
            rig.puts.append(Put("pair_ring", {"r": round(.150 * p["s"], 3)}, "body", (0.0, round(sum(pair) / 2, 4), p["zb"]), "axle"))
            rig.puts.append(Put("pair_yoke", {"r": R, "wide": v.tyre_w, "track": round((pair[1] - pair[0]) / 2, 4), "high": high}, i, (0.0, round(sum(pair) / 2, 4), z), "axle"))
        rig.puts.append(Put("tyre_rack", {"r": v.rear_r, "wide": v.rear_w, "points": r, "high": round(p["zb"] + .01 - z, 4)}, "body", (-v.wheelbase, 0.0, z), "axle"))
        return rig
    return more


def rows(v):
    y = round(v.width / 2 - v.tyre_w / 2, 4)
    return [(0.0, y, True, v.steer == "front", False, True), (-v.wheelbase, y, False, False, True, True)]


def run(i, label, seven, shape, weight):
    return Run(i, label, None, weight=weight, asks=(*ASKS, "steer"), wheels=rows, steers=("front",), angle={"front": 28.0}, shapes={"wheel": shape, "axle": "axle"}, more=on_tracks(seven))


def skirts(v, base) -> Rig:
    return Rig([], [], [Put("tyre_skirts", {i: getattr(v, i) for i in ASKS}, "body", (0, 0, 0), "thing")])


@drawn
def skirt(v):
    """Mats round the rear wheels and before the front ones: they keep the rubber warm, so that asphalt does not stick to it."""
    p = places(v)
    zb, w, z0 = p["zb"] + .01, p["w"], .13
    t = .012
    out = [rbox("SKIRT", "rubber", (t, 2 * w - .06, zb - z0), (v.rear + .05, 0, (zb + z0) / 2), 0, 0), rbox("SKIRT", "rubber", (t, 2 * w - .06, zb - z0), (v.nose - .025, 0, (zb + z0) / 2), 0, 0)]
    a, c = v.rear + .05, p["x0"] - .03
    for e in BOTH:
        out.append(rbox("SKIRT", "rubber", (c - a, t, zb - z0), ((a + c) / 2, e * (w + .024), (zb + z0) / 2), 0, 0))
        if X.near():
            out.append(rbox("SKIRT RAIL", "zinc", (c - a, .030, .035), ((a + c) / 2, e * (w + .012), zb + .02), 0, 0))
            y0 = w - .10 * p["s"] - .02                                # (the hood is narrower than the wheels: arms reach out to the rail)
            out += [rbox("SKIRT RAIL", "zinc", (.035, w + .012 - y0, .012), (x, e * (w + .012 + y0) / 2, zb + .02), 0, 0) for x in (a + .10, (a + c) / 2, c - .10)]
    if X.near():
        out += [rbox("SKIRT RAIL", "zinc", (.020, 2 * w - .06, .045), (x, 0, zb + .008), 0, 0) for x in (v.rear + .062, v.nose - .038)]
    return out


MODULES = (
    Body("tyre_roller", "Today's", body(NOW), weight=5, asks=ASKS), Body("tyre_roller_old", "Of the eighties", body(OLD), weight=1, asks=ASKS), Shape("pair_yoke", "Steered pair's yoke", yoke, asks=("r", "wide", "track", "high")), Shape("pair_ring", "Ring a pair turns in", slew, asks=("r",)), Shape("tyre_rack", "Rear axle", rack, asks=("r", "wide", "points", "high")),
    run("eight_tyres", "Four smooth tyres in front, four behind", False, "slick_tyre", 5), run("seven_tyres", "Four smooth tyres in front, three behind", True, "slick_tyre", 2), run("eight_old", "Eight smooth tyres, grey rims", False, "slick_old", 1),
    Extra("tyre_skirts", "Mats that keep the tyres warm", None, weight=1, asks=ASKS, rig=skirts), Shape("tyre_skirts", "Mats round the tyres", skirt, asks=ASKS))
del FRONT, TOP, Node
