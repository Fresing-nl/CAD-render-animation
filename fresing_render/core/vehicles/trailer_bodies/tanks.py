"""A tank for fuel, a silo for powder (task 0884a, from the twenty of 0836d1; in detail: 0884e, f). x = 0 the front of the frame, z = 0 its top (0.09 m lower behind the neck)."""
from __future__ import annotations

import numpy as np

from .. import trailer_walls as TW
from ..kit import solid
from ..spec import Field, Number, Option
from ..trailer_chassis._kit import Bench, loft, revolve
from ..trailer_frame import Body
from . import _tools as G


def _n(v, one):
    """How many of a thing ``one`` metres apart."""
    return max(2, round(v.long / one))


def fuel(v):
    """Low, with a flat-sided section, lids and a walkway on top, a rail that folds down."""
    s, n = Bench(v), v.pick(60, 44, 16)
    a, b, top, W = .16, v.long - .30, 2.02, 2.50
    e = {"flat": 3.4, "oval": 2.35}[v.section]
    line = lambda k=1.0, low=0.0, m=n: TW.suitcase(W * k, .010 + low, top - (1 - k), m, e)          # noqa: E731
    s.zone = 1
    TW.tank(s, [(a, line(.985)), (a + .05, line()), (3.0, line()), (3.2, line(1, -.07)), (b - .05, line(1, -.07)), (b, line(.985, -.07))], .16)
    if s.near:
        k = _n(v, 2.1)
        for d in [a + .06, *[a + (b - a) * j / k for j in range(1, k)], b - .06]:
            TW.ring_on(s, d, line(1, 0 if d < 3.05 else -.07, 48), .010, .07, "body")
    s.zone = 0
    for y in (.42, -.42):
        s.box("COAMING", "alu", (a + .25, b - .25), (y - .012, y + .012), (top - .06, top + .17), .004)
    for d in (a + .24, b - .27):
        s.box("COAMING", "alu", (d, d + .03), (-.42, .42), (top - .06, top + .17), .004)
    s.box("WALKWAY", "alu", (a + .3, b - .25), (-.98, -.46), (top + .02, top + .045), .004)
    rooms = int(v.rooms or min(6, _n(v, 2.2)))
    for d in np.linspace(a + 1.0, b - 1.0, rooms):
        TW.manhole(s, d, top)
        if v.close:                                                  # its bolts, the dip stick's cap, the vapour pipe
            G.bolts(s, "steel", [(d + .315 * np.cos(t), .315 * np.sin(t), top - .005) for t in np.arange(0, 6.2, .39)], .012, "z")
            s.tube("DIP CAP", "steel", [(d + .46, .12, top - .03), (d + .46, .12, top + .06)], .035, 14)
            s.tube("VAPOUR VALVE", "alu", [(d - .46, -.10, top - .03), (d - .46, -.10, top + .10)], .055, 16)
    if v.close:
        s.tube("VAPOUR PIPE", "alu", [(a + .5, .30, top + .05), (b - .4, .30, top + .05)], .032, 12)
        for d in np.arange(a + .45, b - .3, .12):
            s.box("WALKWAY GRIP", "galv", (d - .008, d + .008), (-.96, -.48), (top + .045, top + .050), 0, 0)
    for d in np.linspace(a + .4, b - .35, _n(v, 1.6)):
        s.tube("TOP RAIL POST", "alu", [(d, -1.02, top - .02), (d + .30, -1.03, top + .16)], .016, 6)
    s.tube("TOP RAIL", "alu", [(a + .5, -1.03, top + .16), (b, -1.03, top + .16)], .019, 8)
    TW.ladder(s, v.long - .08, .55, -.42, top + .10)
    for y in (.37, .73):
        s.tube("LADDER", "alu", [(v.long - .08, y, top + .10), (b - .20, y, top + .17)], .017, 6)
    TW.orange_plate(s, -.05, -.62, .36, 1)
    TW.orange_plate(s, v.long - .06, -.62, .14, -1)
    s.box("PLATE HOLDER", "chassis", (v.long - .16, v.long - .06), (-.66, -.58), (-.22, .14), .004)
    s.box("PLATE HOLDER", "chassis", (-.045, -.015), (-.66, -.58), (.12, .48), .004)
    s.tape(a + .3, b - .3, .73, 1.2535, (v.long - .055, .56, -.10))
    s.box("REAR PANEL", "body", (v.long - .10, v.long - .06), (-1.16, 1.16), (-.20, -.02), .010)
    far = [loft("w", "body", [np.column_stack([np.full(12, s.x(d)), TW.suitcase(W * k, -.03, top, 12, e)]) for d, k in ((a - .12, .9), (a + .05, 1), (b - .05, 1), (b + .12, .9))])]
    return s.ready((), far)


R = 1.255


def silo(v):
    """A tall lying vessel with funnels, blown empty through a pipe below."""
    s = Bench(v, zone=1)
    L, top = v.long, 2.50
    zc, a, b = top - R, .55, L - .85
    M = TW.cylinder(a, zc, R, b, zc, R, s)
    dome = ((0, 1.0), (.10, .975), (.20, .90), (.30, .77), (.38, .58), (.44, .32), (.46, .02))
    for (o0, k0), (o1, k1) in zip(dome, dome[1:]):
        M += TW.cylinder(a - o1, zc, R * k1, a - o0 + 1e-4, zc, R * k0, s) + TW.cylinder(b + o0 - 1e-4, zc, R * k0, b + o1, zc, R * k1, s)
    fun = funnels(v)
    for d, low in fun:
        M += TW.cylinder(d, zc - .10, 1.18, d, low, .14, s)
    skin = "alu" if v.skin == "bare" else "body"
    s.add(solid("SILO SHELL", skin, M, 34))
    for d in np.linspace(a, b, _n(v, 2.7)):
        s.add(revolve("SILO HOOP", skin, [(R - .02, -.035), (R + .012, -.035), (R + .012, .035), (R - .02, .035)], v.pick(56, 40, 16), "x", closed=True).moved(t=(s.x(d), 0, zc)))
    s.zone = 0
    s.side_plate("SADDLE", "chassis", [(.1, -.02), (2.15, -.02), (2.15, .38), (1.75, .53), (.95, .53), (.1, .14)], (.53, .56))
    for d in np.linspace(4.15, L - 1.15, _n(v, 2.7)):
        s.side_plate("SADDLE", "chassis", [(d - .12, -.05), (d + .12, -.05), (d + .06, .48), (d - .06, .48)], (.86, .89))
        s.box("SADDLE FOOT", "chassis", (d - .10, d + .10), (.54, .90), (-.08, -.03), .006, both=True)
    ends = [(d, low - .12) for d, low in fun if d > v.ahead + OVER]     # (what lies over the truck runs down to the first valve)
    z1 = ends[-1][1]
    # The compressor connection on the front saddle feeds the discharge tee.
    s.tube("AIR INLET", "steel", [(.75, .55, .07), (.75, .72, .07), (.75, 1.06, .07)], [.038, .06, .06], 12)
    s.tube("INLET FLANGE", "stainless", [(.75, 1.04, .07), (.75, 1.07, .07)], .085, 12)
    z = min(-.44, z1)
    s.tube("AIR PIPE", "stainless", [(.75, .97, .07), (L - .52, .97, .065), (L - .46, .88, -.08),
                                       (L - .46, .74, z), (L - .46, .05, z + .04)], .045, 10)
    s.tube("POWDER PIPE", "stainless", [(ends[0][0] - .15, 0, ends[0][1]), *((d + .2, 0, z) for d, z in ends), (L - .75, 0, z), (L + .02, 0, -.38)], .062, 12)
    for d, z in ends:
        s.tube("FUNNEL VALVE", "steel", [(d, 0, z + .16), (d, 0, z - .06)], .10, 14)
        s.tube("VALVE LEVER", "red_hose", [(d, .08, z + .06), (d, .32, z + .08)], .012, 6)
        if v.close:
            for q in (.13, -.02):
                s.tube("VALVE FLANGE", "steel", [(d, 0, z + q), (d, 0, z + q + .014)], .145, 24)
            G.bolts(s, "steel", [(d + .125 * np.cos(t), .125 * np.sin(t), z + .144) for t in np.arange(0, 6.2, .785)], .010, "z")
    s.tube("PIPE FLANGE", "stainless", [(L, 0, -.38), (L + .04, 0, -.38)], .095, 16)
    s.box("CATWALK", "alu", (a + .15, b + .2), (-.72, -.28), (top + .04, top + .065), .004)
    for d in np.linspace(a + .3, b, _n(v, 1.8)):
        s.box("CATWALK FOOT", "alu", (d - .02, d + .02), (-.70, -.10), (top - .16, top + .045), .003)
        s.tube("TOP RAIL POST", "alu", [(d, -.74, top + .05), (d + .08, -.80, top + .225)], .015, 6)
    s.tube("TOP RAIL", "alu", [(a + .3, -.80, top + .225), (b + .1, -.80, top + .225)], .019, 8)
    for d in np.linspace(a + .75, b - .75, _n(v, 3.5)):
        TW.manhole(s, d, top + .02, .24)
        if v.close:
            G.bolts(s, "steel", [(d + .29 * np.cos(t), .29 * np.sin(t), top - .01) for t in np.arange(0, 6.2, .52)], .012, "z")
    TW.ladder(s, L - .12, -.50, -.37, top + .12)
    for y in (-.68, -.32):
        s.tube("LADDER", "alu", [(L - .12, y, top + .12), (b, y, top + .08)], .017, 6)
    ring = lambda d, r: np.column_stack([np.full(12, s.x(d)), _ring(r, zc)])                        # noqa: E731
    return s.ready([(2.0, 3.6, .55, -.48, .2)], [loft("w", "body", [ring(a - .44, .4), ring(a, R), ring(b, R), ring(b + .44, .4)])])


OVER = 2.9                               # metres behind the king pin that a funnel stays clear of: the truck's rear end swings there


def funnels(v):
    """[(place, lower end)]: one every 2.4 m; those over the wheels end higher."""
    a, b = .55, v.long - .85
    n = int(v.funnels or max(2, round((b - a) / 3.0)))
    ds = [round(a + (b - a) * (k + .5) / n, 3) for k in range(n)]
    ax = [q + v.ahead for q in v.axles]
    return [(d, .02 if d < v.ahead + OVER or ax and ax[0] - v.tyre_r - .15 < d < ax[-1] + v.tyre_r + .15 else -.48) for d in ds]


def _ring(r, z, n=12):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([r * np.cos(t), z + r * np.sin(t)], 1)


_NEEDS = (("saddles", "A tank needs the narrow frame made for it"),)
MODULES = (
    Body("tank_fuel", "Tank for fuel", fuel, weight=2, asks=("long",), high=lambda v: 2.02 + .19, width=2.51, dense=2.6, gives=("liquid",), needs=_NEEDS,
         usual={"left": ("valves", "side_guard"), "right": ("valves", "side_guard"), "under": ("air_tanks",)}, mass=1.6, close=True,
         fields=(Number("rooms", "Rooms inside", 3, 6, 1, ""), Field("section", "Cut across", (Option("flat", "Flat sides, low", 3), Option("oval", "Oval, older", 1))))),
    Body("tank_silo", "Silo for powder", silo, weight=1.5, asks=("long", "axles", "ahead", "tyre_r"), high=lambda v: 2.50 + .25, back=lambda v: .04, dense=2.9, gives=("funnels",), needs=_NEEDS,
         usual={"left": ("side_guard",), "right": ("side_guard",)}, mass=1.8, close=True,
         fields=(Number("funnels", "Funnels", 2, 4, 1, ""), Field("skin", "Its skin", (Option("painted", "Painted", 2), Option("bare", "Bare aluminium", 2))))),
)
