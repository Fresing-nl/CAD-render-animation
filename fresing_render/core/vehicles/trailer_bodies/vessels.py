"""Round tanks for food, chemicals and gas, and a silo that tips (task 0884f). x = 0 the front of the frame, z = 0 its top."""
from __future__ import annotations

import numpy as np

from .. import trailer_walls as TW
from ..kit import solid
from ..spec import Field, Number, Option
from ..trailer_chassis._kit import Bench, Door, revolve
from ..trailer_frame import Body
from . import _tools as G
from .tipping import _TIP, _behind, _done, _high

KINDS = {                                # radius of the skin, its middle above the frame, dished ends (share of the radius)
    "food": (1.075, 1.155, .20), "chemical": (1.10, 1.165, .22), "gas": (1.15, 1.215, .52)}


def _cabinet(s, L, w, z0, z1, deep, pipes=2):
    """The box at the rear: two doors, the valves behind them."""
    a, y = L - deep, w / 2
    s.box("CABINET FLOOR", "stainless", (a, L - .02), (-y, y), (z0, z0 + .02), .002)
    s.box("CABINET ROOF", "stainless", (a - .02, L), (-y - .01, y + .01), (z1 - .02, z1), .006)
    s.box("CABINET SIDE", "stainless", (a, L - .02), (y - .015, y), (z0, z1), .004, both=True)
    s.box("CABINET BACK", "stainless", (a - .015, a), (-y, y), (z0, z1), 0, 0)
    for q, n in ((1, "cabinet_l"), (-1, "cabinet_r")):
        f = lambda u, v: tuple(sorted((q * u, q * v)))                    # noqa: E731
        s.box("CABINET DOOR", "stainless", (L - .02, L), f(.003, y - .004), (z0 + .004, z1 - .024), .005, node=n)
        s.box("CABINET LATCH", "steel", (L - .002, L + .014), f(.04, .09), ((z0 + z1) / 2 - .06, (z0 + z1) / 2 + .06), .005, node=n)
        s.m.doors[n] = Door((s.x(L), q * (y + .004), 0.0), "z", -q * 118.0)
    for d in (a + .06, L - .10):                                          # it stands on the frame
        s.side_plate("CABINET FOOT", "chassis", [(d - .04, -.12), (d + .04, -.12), (d + .04, z0 + .002), (d - .04, z0 + .002)], (.40, .46))
    if s.near:
        zc = z0 + (z1 - z0) * .42
        for k in range(pipes):
            y0 = (k - (pipes - 1) / 2) * .34
            s.tube("OUTLET", "stainless", [(a, y0, zc + .12), (a + .16, y0, zc + .06), (L - .14, y0, zc)], .040, s.v.pick(16, 10, 6))
            s.tube("OUTLET CAP", "stainless", [(L - .15, y0, zc), (L - .07, y0, zc)], .062, s.v.pick(20, 12, 6))
            s.tube("VALVE LEVER", "red_hose", [(a + .20, y0, zc + .05), (a + .20, y0 + .02, zc + .24)], .011, 6)
        s.tube("GAUGE", "white" if "white" in G.looks.PLAIN else "plate_white", [(a + .02, .42 * y, z1 - .17), (a + .05, .42 * y, z1 - .17)], .06, 14)


def vessel(kind):
    r, zc, dish = KINDS[kind]

    def make(v):
        s = Bench(v)
        L, n = v.long, v.pick(72, 40, 14)
        a, b = .10 + r * dish, L - (.62 if kind != "gas" else .50) - r * dish
        skin = {"bare": "stainless", "painted": "body"}[v.skin] if kind != "gas" else "body"
        s.zone = 1
        G.shell(s, "TANK SHELL", skin, a, b, zc, r, n, dish)
        trim = "alu" if skin == "body" and kind != "gas" else skin
        for k, d in enumerate(np.linspace(a, b, max(3, round((b - a) / (1.75 if kind != "gas" else 4.0)) + 1))) if s.near else ():
            G.hoop(s, d, zc, r, .055, .006, trim)
            if v.close and kind != "gas":
                s.box("HOOP CLIP", "steel", (d - .03, d + .03), (r * .70 - .02, r * .70 + .02), (zc - r * .74, zc - r * .70), .003, both=True)
        s.zone = 0
        top = zc + r
        rooms = int(getattr(v, "rooms", None) or 1) if kind != "gas" else 1
        if kind == "chemical" and v.ribs == "outside":                      # rings that stiffen it, no skin over them
            for d in np.linspace(a + .4, b - .4, max(5, round((b - a) / 1.0))):
                G.hoop(s, d, zc, r, .05, .055, skin)
        # what carries it: a saddle over the neck, feet along the beams
        s.side_plate("SADDLE", "chassis", [(.25, -.03), (2.35, -.03), (2.2, .62), (1.95, .72), (.75, .72), (.35, .55)], (.53, .56))
        for d in np.linspace(3.5, L - 1.4, max(2, round((L - 4) / 2.4))):
            G.saddle(s, d, zc, r, y=.50, low=-.08)
        if kind != "gas":
            G.catwalk(s, a + .1, b + .1, top - .06, -.72, -.32, feet=top - .16)
            for d in np.linspace(a, b, rooms * 2 + 1)[1::2]:
                TW.manhole(s, d, top - .02, .27)
                s.tube("VENT", "stainless", [(d + .50, .0, top - .06), (d + .50, .0, top + .10)], .055, v.pick(16, 10, 6))
                if v.close:
                    G.bolts(s, "steel", [(d + .33 * np.cos(t), .33 * np.sin(t), top - .01) for t in np.arange(0, 6.2, .52)], look="z")
                s.box("SPILL EDGE", "stainless", (d - .48, d + .72), (.36, .38), (top - .14, top + .06), .003)
            for d0 in (a + .12, b - .14):
                s.box("SPILL EDGE", "stainless", (d0, d0 + .02), (-.30, .36), (top - .12, top + .06), .003)
            s.tube("HANDRAIL", "alu", [(a + .3, .44, top - .10), (a + .3, .46, top + .08), (b - .3, .46, top + .08), (b - .3, .44, top - .10)], .016, 8)
        else:                                                               # one lid, under a hood; a shade over the upper third
            s.tube("GAS LID", "body", [(L * .5, 0, top - .05), (L * .5, 0, top + .06)], .28, v.pick(32, 20, 8))
            if v.shade == "on":
                t = np.linspace(.34, np.pi - .34, 17 if s.near else 7)
                P = np.stack([np.stack([np.full(len(t), s.x(d)), (r + .045) * np.cos(t), zc + (r + .045) * np.sin(t)], 1) for d in np.linspace(a + .2, b - .2, 2)])
                s.add(G.sheet("SUN SHADE", "body", P.reshape(-1, 3), 2, len(t), up=True))
            for q, col in ((-.10, "red_hose"), (.10, "yellow_hose")):
                s.tube("GAS PIPE", col, [(v.long * .30, .40 + q, -.12), (L - 1.6, .40 + q, -.12), (L - .5, .30 + q, .10)], .030, 8)
        w = {"food": 1.50, "chemical": 1.70, "gas": 1.60}[kind]
        _cabinet(s, L, w, .16 if kind != "gas" else .02, 1.02 if kind != "gas" else .92, .52, rooms if rooms > 1 else 2)
        TW.ladder(s, L + .012, -.98, .02, top + .02, .34)
        for y in (-1.15, -.81):
            s.tube("LADDER", "alu", [(L + .012, y, top + .02), (b + .1, y * .62, top + .08)], .017, 6)
        s.side_plate("HOSE TUBE HOLDER", "chassis", [(L * .45, -.26), (L * .45 + .05, -.26), (L * .45 + .05, .05), (L * .45, .05)], (.62, .86)) if kind == "food" else None
        if kind != "food":
            for d, look in ((-.05, 1), (L + .02, -1)):
                TW.orange_plate(s, d, .98 if look < 0 else -.62, .30, look)
            s.box("PLATE HOLDER", "chassis", (L - .04, L + .012), (.86, 1.06), (.02, .40), .004)
            s.box("PLATE HOLDER", "chassis", (-.044, .30), (-.64, -.60), (.26, .34), .004)
        s.tape(a + .3, b - .3, zc, r + .012, (L + .004, .55, .80)) if kind != "gas" else None
        ring = lambda d, q: np.column_stack([np.full(12, s.x(d)), G.ring(q, zc)])               # noqa: E731
        far = [G.loft("w", skin, [ring(a - r * dish, .3), ring(a, r), ring(b, r), ring(b + r * dish, .3)])]
        return s.ready((), far)
    return make


# --------------------------------------------------------------------------------------------- a silo that tips
SILO = 1.245


def tipping_silo(v):
    """60 m3, one funnel at the rear: tipped, plastic grains or flour run out of it by themselves."""
    s = Bench(v, zone=1)
    r, L = SILO, v.long
    zc, a, b = .06 + r, .80, L - 1.55
    M = TW.cylinder(a, zc, r, b, zc, r, s)
    dome = ((0, 1.0), (.10, .975), (.20, .90), (.30, .77), (.38, .58), (.44, .32), (.46, .02))
    for (o0, k0), (o1, k1) in zip(dome, dome[1:]):
        M += TW.cylinder(a - o1, zc, r * k1, a - o0 + 1e-4, zc, r * k0, s)
    skin = "alu" if v.skin == "bare" else "body"
    s.add(solid("SILO SHELL", skin, M, 34, "tip"))
    ring = lambda d, q, c=0.0, n=v.pick(56, 40, 14): np.column_stack([np.full(n, s.x(d)), G.ring(q, zc + c, n)])       # noqa: E731
    low = lambda f: ring(b + (L - .32 - b) * f, r + (.17 - r) * f, (.30 - r) * f)                    # noqa: E731
    s.add(G.loft("SILO CONE", skin, [low(f) for f in (0, .5, 1.0)], node="tip"))    # it hangs low: nothing stays behind in it
    for d in np.linspace(a, b, max(4, round((b - a) / 1.5))) if s.near else (a, b):
        G.hoop(s, d, zc, r, .07, .012, "alu" if v.skin == "bare" else "body", "tip")
    s.zone = 0
    for y in (.44, -.44):
        s.box("BODY RUNNER", "body", (a + .2, L - .40), (y - .05, y + .05), (.004, .15), .008, node="tip")
    for d in np.linspace(a + .5, b, max(3, round((b - a) / 2.2))):
        s.side_plate("SADDLE", "body", [(d - .10, .10), (d + .10, .10), (d + .05, .42), (d - .05, .42)], (.46, .49), node="tip")
        s.side_plate("SADDLE", "body", [(d - .05, .10), (d + .05, .10), (d + .05, .46), (d - .05, .46)], (.80, .83), node="tip")
        s.box("SADDLE FOOT", "body", (d - .05, d + .05), (.50, .83), (.09, .145), .004, both=True, node="tip")
    z = zc - r + .30
    s.tube("POWDER VALVE", "steel", [(L - .34, 0, z), (L - .12, 0, z)], .20, v.pick(28, 18, 8), node="tip")
    s.tube("OUTLET CAP", "stainless", [(L - .12, 0, z), (L - .02, 0, z)], .13, v.pick(24, 14, 8), node="tip")
    s.tube("AIR PIPE", "stainless", [(a + .4, .98, zc - .80), (b, .98, zc - .80), (b + .5, .74, zc - .82), (L - .35, .22, z + .05)], .045, 10, node="tip")
    for d in np.linspace(a + .9, b - .9, 4):
        _lid(s, d, zc + r)
    G.catwalk(s, a + .2, b, zc + r + .03, -.72, -.34, node="tip", feet=zc + r - .16)
    s.box("RAM BRACKET", "body", (a - .52, a - .28), (-.20, .20), (1.50, 2.10), .02, node="tip")
    s.side_plate("RAM BRACKET", "body", [(a - .42, 1.45), (a - .02, 1.35), (a + .02, 2.20), (a - .42, 2.10)], (.20, .23), node="tip")
    far = [G.loft("w", skin, [ring(a - .44, .4, 0, 12), ring(a, r, 0, 12), ring(b, r, 0, 12), ring(L - .3, .2, .30 - r, 12)], node="tip")]
    return _done(s, v, (a - .42, 1.72), (a - .30, .09), 7, far)


def _lid(s, d, top):
    s.add(revolve("MANHOLE", "alu", [(0, .15), (.20, .145), (.255, .12), (.265, .09), (.265, -.06)], 24, "z", node="tip").moved(t=(s.x(d), 0, top)))
    for q in range(4) if s.v.close else ():
        t = .8 + q * np.pi / 2
        s.box("MANHOLE CLAMP", "steel", (d + .265 * np.cos(t) - .02, d + .265 * np.cos(t) + .02), (.265 * np.sin(t) - .02, .265 * np.sin(t) + .02), (top + .05, top + .16), .006, node="tip")


_CAB = {("cabinet", "open"): {"cabinet_l": 1.0, "cabinet_r": 1.0}}
_STATE = Field("cabinet", "Valve cabinet", (Option("closed", "Closed", 1), Option("open", "Open", 0)))
_NEEDS = (("saddles", "A tank needs the narrow frame made for it"),)
_USUAL = {"left": ("valves", "side_guard"), "right": ("side_guard",), "under": ("air_tanks",)}
_SKIN = Field("skin", "Its skin", (Option("bare", "Bare metal", 2), Option("painted", "Painted", 1)))


def _tank(i, kind, label, fields, **kw):
    r, zc, _dish = KINDS[kind]
    high = zc + r + .20
    return Body(i, label, G.opens(_CAB)(vessel(kind)), asks=("long",), fields=fields, high=lambda v: high, width=2.50, gives=("liquid",), needs=_NEEDS, usual=_USUAL, states=(_STATE,), away=_CAB,
                special=lambda v: v.cabinet == "open", back=lambda v: .76 if v.cabinet == "open" else .04, moving={"cabinet_l": "Valve cabinet, left door", "cabinet_r": "Valve cabinet, right door"}, close=True, **kw)


MODULES = (
    _tank("tank_food", "food", "Tank for milk, juice and other food", (_SKIN, Number("rooms", "Rooms inside", 1, 4, 1, "")), weight=2, dense=2.6, mass=1.8),
    _tank("tank_chemical", "chemical", "Tank for chemicals", (_SKIN, Number("rooms", "Rooms inside", 1, 3, 1, ""), Field("ribs", "Rings that stiffen it", (Option("inside", "Under a smooth skin", 2), Option("outside", "Seen from outside", 1)))), weight=2, dense=2.7, mass=1.8),
    _tank("tank_gas", "gas", "Tank for gas under pressure", (Field("shade", "Sun shade", (Option("on", "Over the upper third", 1), Option("off", "None", 1))),), weight=1, dense=1.8, mass=5.5),
    Body("tipper_silo", "Silo that tips", tipping_silo, weight=1, asks=("long", "tip"), fields=(_SKIN,), high=lambda v: _high(v, .80 - .46, .06 + 2 * SILO + .10) + (.12 if v.tip != "up" else .30), back=lambda v: max(_behind(v, v.long, .30), _behind(v, v.long - 1.45, .06 + 2 * SILO + .02)),
         width=2.55, dense=2.3, mass=3.0, needs=(("tips", "A tipping body needs the frame made for it"),), states=(_TIP,), special=lambda v: v.tip == "up", moving={"tip": "The tipping silo"},
         usual={"left": ("side_guard",), "right": ("side_guard",), "under": (("air_tanks", {"number": "1"}),)}, close=True),
)
