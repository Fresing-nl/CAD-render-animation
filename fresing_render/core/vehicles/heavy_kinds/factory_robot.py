"""A platform without a driver (task 0889b): 5 to 150 tonnes. A flat body that drives under a load on feet, looks round with scanners at its corners, shows
with strips of light where it goes, and lifts. Sizes: ``tasks/0889/REF-heavy.md`` part 2 ("without driver, flat").
"""
from __future__ import annotations

import math

import numpy as np

from . import _cargo, _table, _wheels                                                          # noqa: F401 – they bring the shapes
from ._carrier import LOOKS, WHEELS, Carrier, Number, machine, one, shape, steer_fields
from ._marks import lettering
from ._steel import BED, FRONT, GREY, TOP, Bench, badge, bar, bolts, louvres, revolve, slab
from ._straddle import between
from ._table import _rim
from .factory_platform import plate_                                                           # noqa: F401 – "platform_plate"

# tonnes: length, width, height, wheel's radius
ROWS = ((5, 2.6, 1.5, .42, .095), (20, 3.6, 2.0, .46, .110), (60, 5.2, 2.6, .56, .150), (150, 7.6, 3.2, .67, .185))
LIFT = .10


def _wall(b, name, mat, L, W, r, z0, z1, out=0.0, thick=.02, n=8, lean=0.0):
    """A wall that runs round the whole body from ``z0`` up to ``z1``; ``lean`` = how far its lower edge stands in."""
    P, N = _rim(L, W, r, b.v.pick(n, 4, 2))
    b.add(bar(name, mat, P, [(out - thick, z0), (out - lean, z0), (out, z1), (out - thick, z1)], up=N, closed=True, angle=32))


def body(v, d):
    """The hull: a wall all round, a roof, a frame inside, light, scanners in two cut corners, stop buttons, charging plates. Its zero: the roof's top, the front end."""
    b = Bench(v)
    L, W, H, w = d.long, d.wide, d.high, d.wide / 2
    smooth = d.look == "smooth"
    r = min(.34, w * .36) if smooth else .10
    lo = -H + .055                                                  # so far above the floor the wall ends
    b.boxes = [((L, W, H - .1), (-L / 2, 0, -(H - .1) / 2))]
    P, _n = _rim(L, W, r, v.pick(8, 4, 2))
    ring = [(x, y) for x, y, _z in P]
    if not v.near:
        b.add(slab("HULL", BED, ring, TOP, lo, 0))
        b.lamp("LIGHT STRIP", "strip_f", "daytime", (.02, W * .6, .04), (.005, 0, -H * .30), (1, 0, 0), .005, "white_lamp")
        return b.done()
    b.add(slab("ROOF", BED, ring, TOP, -.024, 0, .010 if v.close else 0))
    z1, z2 = -H * .30, -H * .30 - .045                                 # the groove of light
    zs = -H * .56                                                   # the scanners' slot
    _wall(b, "HULL", BED, L, W, r, z1, -.022)
    _wall(b, "LIGHT GROOVE", "dark", L, W, r, z2, z1, -.022)
    _wall(b, "HULL", BED, L, W, r, zs, z2)
    if smooth:
        _wall(b, "HULL LOWER", "panel_grey", L, W, r, lo + .05, zs, 0, .02, lean=.035)
    else:
        _wall(b, "HULL LOWER", GREY, L, W, r, lo + .05, zs)
    _wall(b, "STOP EDGE", "rubber", L, W, r, lo, lo + .052, .012 if not smooth else -.022, .05)
    # light: white ahead, red behind, a band on both sides that shows the way
    for x, s, lamp, kind, mat in ((0, 1, "strip_f", "daytime", "white_lamp"), (-L, -1, "strip_r", "tail", "lens_red")):
        b.lamp("LIGHT STRIP", lamp, kind, (.012, W - 2 * r - .04, .030), (x - s * .012, 0, (z1 + z2) / 2), (s, 0, 0), .004, mat)
    for s in (1, -1):
        b.block("LIGHT STRIP", "white_lamp", (L - 2 * r - .04, .012, .028), (-L / 2, s * (w - .012), (z1 + z2) / 2), .004, 1)
    # scanners in two opposite corners: a cut in the hull, a drum with a dark window
    n = v.pick(32, 16, 8)
    for x, y, q in ((-.075, w - .075, 45), (-L + .075, -w + .075, 225)):
        k = r * .30 if smooth else 0
        x, y = x - math.copysign(k, math.cos(math.radians(q))), y - math.copysign(k, math.sin(math.radians(q)))
        h = min(.15, H * .30)
        b.add(revolve("SCANNER WELL", "dark", [(0, h / 2 + .02), (.115, h / 2 + .02), (.115, -h / 2 - .02), (0, -h / 2 - .02)], n, "z").moved(t=(x, y, zs - h * .1)))
        b.add(revolve("SCANNER", "yellow_hose", [(0, h / 2 + .024), (.122, h / 2 + .024), (.122, h * .20), (0, h * .20)], n, "z").moved(t=(x, y, zs - h * .1)), revolve("SCANNER", "black", [(.119, h * .20), (.125, h * .10), (.125, -h * .20), (.119, -h * .30)], n, "z").moved(t=(x, y, zs - h * .1)),
              revolve("SCANNER", "yellow_hose", [(0, -h * .30), (.122, -h * .30), (.122, -h / 2 - .024), (0, -h / 2 - .024)], n, "z").moved(t=(x, y, zs - h * .1)))
    for s in (1, -1):                                              # a stop button near each corner, in a yellow bowl
        for x in (-r - .16, -L + r + .16):
            b.add(revolve("STOP BUTTON", "yellow_hose", [(0, .004), (.052, .004), (.052, -.01), (0, -.01)], v.pick(24, 12, 6)).moved(np.diag([1., s, 1]), (x, s * w, -H * .16)),
                  revolve("STOP BUTTON", "red_hose", [(0, .034), (.026, .034), (.032, .026), (.030, .018), (.014, .016), (.014, 0), (0, 0)], v.pick(24, 12, 6)).moved(np.diag([1., s, 1]), (x, s * w, -H * .16)))
        k = min(.13, H * .24)
        lettering(b, d.text, (-L / 2 + .40, s * (w + .001), -H * .155), (0, s, 0), k * .9, "black")
        badge(b, (-L / 2 - .28, s * (w + .002), -H * .155), (0, s, 0), k * .9)
        m = max(2, round(L / 1.3))
        for j in range(1, m):                                       # joints between the panels, with screws
            x = -L * j / m
            b.block("PANEL GAP", "dark", (.006, .004, z2 - zs - .004), (x, s * (w - .001), (z2 + zs) / 2), 0, 0)
            if v.close:
                b.add(bolts("PANEL SCREWS", [(x + e, s * w, z) for e in (-.03, .03) for z in (z2 - .025, zs + .025)], "y" if s > 0 else "-y", .007, .004))
        louvres(b, (-L * .74, s * (w - .012), (lo + .05 + zs) / 2), .40, (zs - lo - .05) * .7, (0, s, 0)) if not smooth else None
    b.block("CHARGING PLATE", "castiron", (.012, .22, .10), (-L - .004, 0, (lo + zs) / 2 + .02), .003, 1)
    if not smooth:                                                 # stripes at the corners
        for x, s in ((0, 1), (-L, -1)):
            for y in (1, -1):
                for k in range(4):
                    y0 = y * (w - r - .02 - k * .10)
                    b.add(slab("STRIPES", "yellow_hose" if k % 2 == 0 else "black", [(y0, lo + .06), (y0 - y * .10, lo + .06), (y0 - y * .10, zs - .01), (y0, zs - .01)], FRONT, x, x + s * .002))
    b.block("FLOOR FRAME", GREY, (L - .30, W * .30, .08), (-L / 2, 0, -.10), 0, 0)
    for x in np.linspace(-.12, -L + .12, max(3, round(L / .9))):
        b.block("FLOOR FRAME", GREY, (.06, W - .06, .09), (x, 0, -.07), 0, 0)
    b.lamp("BEACON", "beacon_l", "beacon", (.07, .07, .05), (-.12 - r * .4, -w + .14 + r * .3, .02), (1, 0, 0), .02, "lens_amber")
    return b.done()


shape("robot_body", "Hull", body)


class Layout(Carrier):
    rest = {"lift": 0.0}

    def work(self, got):
        T = got["tonnes"] = got["tonnes"] if got["tonnes"] is not None else 30
        L, W, H, r = between(T, ROWS)
        L, W, H, r = self.auto("long", round(L, 1)), self.auto("wide", round(W, 1)), round(H, 2), round(r, 3)
        up = got["lift"] = got["lift"] if got["lift"] is not None else (.05 if got["load"] != "none" else 0.0)
        w_, gap = round(r * .85, 3), round(r * 1.7, 3)
        ring = round(2 * r + .22, 3)
        reach = math.hypot(r, (gap + w_) / 2) + .02
        n = 2 if T <= 40 else 3 if T <= 100 else 4
        span = L - 2 * (reach + .26)
        if span / (n - 1) < 2 * reach + .05 or W / 2 < 2 * reach + .05:
            self.clash(f"{W:g} x {L:g} m is too small for its wheels at {T:g} t", "long", "wide", "tonnes")
            span = max(span, .5)
        self.tonnes, self.own = T, round(1.5 + .18 * T, 1)
        y = W / 2 - reach - .06
        self.sets([(k + 1, 1, s, -span * k / (n - 1), s * y) for k in range(n) for s in (1, -1)], got, r, w_, gap, ring)
        x0 = reach + .26
        self.height = H
        self.put("robot_body", "table", (x0, 0, H), long=L, wide=W, high=H, look=got["look"], text=f"{T:g}t")
        xm = x0 - L / 2
        self.slides("lift", (xm, 0, H), "z", up, LIFT)
        self.put("platform_plate", "small", (xm, 0, H + up), node="lift", long=round(L - .70, 3), wide=round(W - .44, 3), thick=.03, up=LIFT)
        top = H + up + .042
        self.takes(x0 - L, x0, W / 2, top + .04)
        self.top, self.load_at = top, (round(xm, 3), 0.0, round(top, 4))
        if got["load"] == "press":
            a, c, h = round(min(L * .78, 1.3 + T * .045), 2), round(min(W * .84, 1.0 + T * .020), 2), round(min(2.9, 1.4 + T * .018), 2)
            self.put("load_press", "load", self.load_at, node="lift", long=a, wide=c, high=h)
        elif got["load"] == "coils":
            q = round(min(.95, .45 + T * .009, W * .30), 2)
            k = max(1, min(3, int((L - .8) / (2 * q + .22))))
            a, c, h = k * (2 * q + .22), min(1.7, W * .7), 2 * q
            self.put("load_coils", "load", self.load_at, node="lift", n=k, r=q, wide=round(c, 2))
        if got["load"] != "none":
            self.takes(xm - a / 2, xm + a / 2, c / 2, top + h * 1.12 + .1)


_F = (Number("tonnes", "Carries", 5, 150, 5, "t", True, "Size"), Number("long", "Length", 2.0, 9.0, .2, "m", True, "Size"), Number("wide", "Width", 1.4, 3.6, .2, "m", True, "Size"), LOOKS,
      Number("lift", "The table has risen", 0.0, LIFT, .01, "m", True, "How it stands"),
      one("load", "It carries", "Load", ("none", "Nothing", 2), ("press", "A press", 3), ("coils", "Coils", 2)))


def fields(sp):
    return (*_F, WHEELS, *steer_fields(sp))


KIND, DESIGN_, FRAME = machine("factory_robot", "Platform without driver", "A flat platform that finds its way through a hall by itself, with scanners and strips of light: 5 to 150 t", Layout, fields,
                               lambda lay: f"Platform without driver, {lay.tonnes:g} t", "RAL 9003", order=("look", "crab", "radius", "load", "lift", "wheels", "wide", "long", "tonnes"), lead=("tonnes", "load"),
                               lucky={"tonnes": [(5, 2), (15, 2), (30, 4), (60, 2), (150, 1)]})
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
