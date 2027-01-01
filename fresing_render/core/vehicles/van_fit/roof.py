"""On a van's roof (task 0887f): racks, what lies on them, a cooling unit, a ventilator, a solar panel, aerials. x from the mount, z = 0 the roof (or the rack)."""
from __future__ import annotations

import numpy as np

from ..kit import revolve
from ..van_frame import Field, Number, Option, Thing
from ._fit import Fit, crown

LYING = "{} on the roof needs a roof rack or roof bars"
METAL = Field("metal", "Colour", (Option("alu", "Aluminium", 4), Option("black", "Black", 3)))
MAT = {"alu": "alu", "black": "bumper_black"}


def foot(b, x, y, top, mat):
    """A foot on the roof's edge: a clamp plate, an upright, a bolt."""
    s, z = (1 if y > 0 else -1), -crown(y)
    b.box("RACK FOOT", "black", (.10, .055, .012), (x, y, z + .008), .003, lod=1)
    b.box("RACK FOOT", mat, (.060, .010, top - z), (x, y + s * .016, (top + z) / 2), .002, lod=1)
    b.box("RACK FOOT", mat, (.050, .045, .008), (x, y - s * .006, top - .006), .002, lod=2)
    b.can("BOLT", "steel", .007, .008, (x + .034, y - s * .012, z + .014), 6, lod=2)


def rack(v):
    """Rails all round, cross bars, a wind board at the front, a roller at the rear."""
    b, L, w, mat = Fit(v), v.length, v.roof_half - .02, MAT[v.metal]
    x0, x1 = L / 2 - .04, -L / 2 + .04
    for s in (1, -1):
        b.pipe("ROOF RACK", mat, [(x0, s * w, .128), (x1, s * w, .128)], .017, 14, lod=0)
        b.pipe("ROOF RACK", mat, [(x0, s * w, .072), (x1, s * w, .072)], .013, 10)
    n = max(3, round(L / .42))
    xs = np.linspace(x0 - .06, x1 + .06, n)
    for k, x in enumerate(xs):
        b.box("ROOF BAR", mat, (.050, 2 * w - .02, .020), (float(x), 0, .076), .006, lod=0 if k % 2 == 0 else 1)
        if b.close:
            b.box("ROOF BAR", "black", (.012, 2 * w - .06, .004), (float(x), 0, .088), 0)
    for x in np.linspace(x0 - .14, x1 + .14, max(3, round(L / .85))):
        for s in (1, -1):
            foot(b, float(x), s * w, .070, mat)
            b.box("RACK POST", mat, (.030, .010, .052), (float(x), s * w, .100), .002, lod=1)
    b.pipe("ROOF RACK", mat, [(x0, -w, .128), (x0, w, .128)], .017, 14, lod=1)
    b.box("WIND BOARD", mat, (.006, 2 * w - .05, .095), (x0 + .018, 0, .075), .002, lod=1)
    if v.near:                                                     # a ladder rolls up over this
        b.add(revolve("RACK ROLLER", "black", [(0, -.52), (.022, -.52), (.022, .52), (0, .52)][::-1], v.pick(18, 8, 5), "y").moved(t=(x1 - .012, 0, .130)))
        for y in (-.56, .56):
            b.box("ROLLER ARM", mat, (.06, .012, .045), (x1 + .008, y, .118), .002)
    b.boxes = [((L - .1, 2 * w, .03), (0, 0, .100))]
    return b.done()


def bars(v):
    """Three or four single bars with end caps."""
    b, L, w, mat = Fit(v), v.length, v.roof_half, MAT[v.metal]
    for x in np.linspace(L / 2 - .30, -L / 2 + .25, 3 if L < 2.6 else 4):
        x = float(x)
        b.box("ROOF BAR", mat, (.075, 2 * w - .02, .030), (x, 0, .092), .010, 2, lod=0)
        for s in (1, -1):
            b.box("BAR END", "black", (.080, .018, .034), (x, s * (w - .004), .092), .006, lod=2)
            foot(b, x, s * (w - .07), .078, "black" if mat != "alu" else "galv")
            b.box("END STOP", "black", (.040, .014, .036), (x, s * (w - .13), .123), .003, lod=2)
    b.boxes = [((L - .6, 2 * w, .03), (0, 0, .09))]
    return b.done()


def ladder(v):
    """Two parts one on the other, held by two clamps."""
    b, L = Fit(v), v.metres or 2.5
    for k, (y0, y1, z) in enumerate(((.075, .505, .030), (.115, .465, .078))):
        a, e = (L / 2, -L / 2) if k == 0 else (L / 2 - .24, -L / 2)
        for y in (y0, y1):
            b.box("LADDER", "alu", (a - e, .022, .060 if k == 0 else .046), ((a + e) / 2, y, z), .004, lod=0 if k == 0 else 1)
            for x_ in (a, e):
                b.box("LADDER FOOT", "bin_red" if k == 0 else "black", (.030, .028, .064 if k == 0 else .050), (x_ + (-.012 if x_ > 0 else .012), y, z), .004, lod=2)
        for x_ in np.linspace(a - .14, e + .14, max(3, round((a - e) / .28)) if v.near else 3):
            b.pipe("LADDER RUNG", "alu", [(float(x_), y0, z), (float(x_), y1, z)], .015, 10, lod=1)
    for x_ in (L * .28, -L * .30):
        b.box("LADDER CLAMP", "black", (.030, .52, .010), (x_, .29, .108), .003, lod=1)
        for y in (.045, .535):
            b.box("LADDER CLAMP", "black", (.030, .010, .108), (x_, y, .054), .002, lod=1)
        b.turned("CLAMP KNOB", "bin_red", [(0, .036), (.020, .034), (.026, .018), (.012, .0)], (x_, .29, .112), 14, lod=2)
    b.boxes = [((L, .45, .08), (0, .29, .05))]
    return b.done()


def pipe_tube(v):
    b, L, y, z, r = Fit(v), v.metres or 3.0, -.42, .092, .080
    b.pipe("PIPE TUBE", "grey", [(L / 2 - .03, y, z), (-L / 2 + .03, y, z)], r, 28, lod=0)
    for x, s in ((L / 2, 1), (-L / 2, -1)):
        b.turned("PIPE TUBE CAP", "black", [(0, 0), (.9 * r, -.002 * s), (r + .007, -.014 * s), (r + .007, -.085 * s), (r, -.085 * s)][::1 if s < 0 else 1], (x, y, z), 28, "x", lod=1)
    b.box("TUBE LOCK", "steel", (.03, .02, .05), (-L / 2 + .04, y, z + r + .012), .003, lod=2)
    for x in np.linspace(L / 2 - .35, -L / 2 + .35, 3 if L > 2.4 else 2):
        a = np.radians(np.linspace(-20, 200, 12))
        if b.close:
            b.pipe("TUBE STRAP", "galv", [(float(x), y + (r + .005) * np.cos(t), z + (r + .005) * np.sin(t)) for t in a], .006, 6)
        b.box("TUBE SADDLE", "black", (.05, .15, .030), (float(x), y, .015), .003, lod=1)
    b.boxes = [((L, .16, .16), (0, y, z))]
    return b.done()


def walkway(v):
    """Ribbed planks one can walk on."""
    b, L = Fit(v), v.metres or 2.0
    for y in (-.215, -.118, -.021):
        b.box("WALKWAY", "alu", (L, .088, .022), (0, y, .013), .003, lod=0 if y == -.118 else 1)
        if b.close:
            for q in (-.030, -.010, .010, .030):
                b.box("WALKWAY RIB", "grey", (L - .01, .006, .003), (0, y + q, .0255), 0)
    for x in np.linspace(L / 2 - .04, -L / 2 + .04, 4):
        b.box("WALKWAY EDGE", "black", (.035, .30, .012), (float(x), -.118, -.002), .002, lod=2)
    b.boxes = [((L, .29, .03), (0, -.118, .013))]
    return b.done()


def cooling(v):
    """A flat cooling unit behind the front edge: a sloping nose, slits, two fans in the lid."""
    b = Fit(v)
    x0, x1, w, h = -.24, -1.20, .56, .20
    from ..kit import plate, SIDE
    side = [(x0, -.02), (x0 + .005, .035), (x0 - .20, h - .02), (x0 - .27, h), (x1 + .05, h), (x1, h - .05), (x1, -.02)]
    b.add(plate("COOLING UNIT", "white_panel", side, SIDE, -w, w, .014 if b.close else 0))
    b.box("COOLING BASE", "black", (x0 - x1 + .02, 2 * w + .02, .020), ((x0 + x1) / 2, 0, -.012), .003, lod=1)
    if v.near:
        t = np.array([-.20, 0, .145])                             # the nose's slope
        t = t / np.linalg.norm(t)
        for k in range(v.pick(9, 5, 1)):
            q = np.array([x0 - .012, 0, .048]) + t * (.020 + .21 * k / v.pick(9, 5, 1))
            b.box("COOLING SLIT", "dark", (.012, 2 * w - .16, .006 if b.close else .012), q, 0)
        for y in (-.27, .27):
            b.can("COOLING FAN", "dark", .185, .010, (x0 - .60, y, h - .003), 32)
            if b.close:
                for r in (.05, .085, .12, .155, .185):
                    b.pipe("FAN GUARD", "black", [(x0 - .60 + r * np.cos(a), y + r * np.sin(a), h + .014) for a in np.linspace(0, 2 * np.pi, 25)[:-1]], .0035, 5, closed=True)
                for a in np.linspace(0, np.pi, 5)[:-1]:
                    c, s = .19 * np.cos(a), .19 * np.sin(a)
                    b.pipe("FAN GUARD", "black", [(x0 - .60 - c, y - s, h + .010), (x0 - .60, y, h + .022), (x0 - .60 + c, y + s, h + .010)], .004, 5)
            b.can("FAN HUB", "black", .045, .016, (x0 - .60, y, h + .004), 16)
        for s in (1, -1):
            b.box("COOLING VENT", "dark", (.40, .006, .07), (x0 - .62, s * (w + .000), .095), 0)
            for k in range(5 if b.close else 0):
                b.box("COOLING VENT", "white_panel", (.40, .012, .005), (x0 - .62, s * (w + .002), .068 + k * .0135), 0)
            b.box("COOLING LATCH", "black", (.05, .010, .022), (x0 - .25, s * (w + .004), .05), .002, lod=2)
    b.boxes = [((x0 - x1, 2 * w, h), ((x0 + x1) / 2, 0, h / 2))]
    return b.done()


def vent(v):
    """A ventilator the wind turns."""
    b, X = Fit(v), .19
    b.turned("ROOF VENT", "black", [(0, .035), (.115, .035), (.150, .012), (.155, -.012)], (X, 0, 0), 28, lod=1)
    b.can("ROOF VENT", "black", .070, .05, (X, 0, .03), 20)
    b.turned("ROOF VENT", "alu", [(0, .150), (.06, .146), (.115, .125), (.140, .095), (.142, .070), (.130, .066)], (X, 0, 0), 28, lod=0)
    if b.close:
        for a in np.linspace(0, 2 * np.pi, 15)[:-1]:
            c, s = np.cos(a), np.sin(a)
            b.pipe("VENT BLADE", "alu", [(X + .075 * c, .075 * s, .148), (X + .118 * np.cos(a + .10), .118 * np.sin(a + .10), .128), (X + .146 * np.cos(a + .22), .146 * np.sin(a + .22), .092)], .004, 4)
    return b.done()


def solar(v):
    """A flat panel in an aluminium frame, its cells and leads."""
    b, L, w = Fit(v), 1.35, .43
    x = .72
    b.box("SOLAR PANEL", "alu", (L, 2 * w, .030), (x, 0, .055), .004, lod=0)
    b.box("SOLAR PANEL", "gloss", (L - .035, 2 * w - .035, .003), (x, 0, .0708), 0, lod=1)
    n, m = 9, 6
    for i in range(n if b.close else 3 if v.near else 1):
        for j in range(m if b.close else 2 if v.near else 1):
            p, q = (n, m) if b.close else (3, 2) if v.near else (1, 1)
            cw, ch, g = (L - .06) / p, (2 * w - .06) / q, .006
            b.box("SOLAR CELL", "solar", (cw - g, ch - g, .002), (x + (i - (p - 1) / 2) * cw, (j - (q - 1) / 2) * ch, .0735), 0, lod=0)
    for x_ in (x - L / 2 + .12, x + L / 2 - .12):
        for s in (1, -1):
            b.box("PANEL FOOT", "black", (.12, .06, .055), (x_, s * (w - .01), .018 - crown(w) / 2), .008, 2)
    b.pipe("SOLAR LEAD", "black", [(.10, .10, .045), (.055, .12, .02), (.040, .10, .004), (.030, .06, .004)], .005, 6, 4, lod=2)
    b.boxes = [((L, 2 * w, .04), (x, 0, .055))]
    return b.done()


def aerials(v):
    """A flat one like a fin, a whip, a puck."""
    b = Fit(v)
    b.turned("AERIAL", "gloss", [(0, .055), (.035, .053), (.060, .040), (.066, .012), (.066, -.004)], (.14, -.20, 0), 22, lod=0)
    b.turned("AERIAL", "black", [(0, .034), (.016, .034), (.022, .010), (.030, .0), (.030, -.010)], (.14, .22, -.004), 16)
    b.pipe("AERIAL", "black", [(.14, .22, .03), (.125, .22, .16), (.085, .22, .42)], np.array([.0055, .004, .0025]) if v.near else .004, 7)
    b.pipe("AERIAL", "black", [(.14, .22, .045 + .0055 * k) if k % 2 == 0 else (.139, .2275, .045 + .0055 * k) for k in range(18)], .0025, 4, lod=2)
    b.box("AERIAL", "gloss", (.13, .055, .012), (.14, 0, .006), .005, lod=1)
    if v.near:
        t = np.linspace(0, 1, v.pick(9, 4, 2))
        b.pipe("AERIAL", "gloss", [(.195 - .115 * q, 0, .010 + .055 * q ** 1.6) for q in t], .004 + .014 * np.sin(np.pi * np.minimum(t, .85) ** .7), 10)
    return b.done()


def _long(v, d):
    return -(v.metres or d) / 2, (v.metres or d) / 2


MODULES = (
    Thing("rack", "Roof rack", rack, weight=4, where="roof", mount="middle", fills=True, area=lambda v: ((-v.roof_half, v.roof_half, -v.length / 2, v.length / 2),), high=lambda v: .15, gives=("rack",), asks=("length", "roof_half"),
          fields=(METAL,), mass=lambda v: .012 * v.length),
    Thing("roof_bars", "Roof bars", bars, weight=3, where="roof", mount="middle", fills=True, area=lambda v: ((-v.roof_half, v.roof_half, -v.length / 2, v.length / 2),), high=lambda v: .108, gives=("rack",), asks=("length", "roof_half"),
          fields=(METAL,), mass=.014),
    Thing("ladder", "Ladder on the rack", ladder, weight=2, where="roof", mount="middle", on="rack", fields=(Number("metres", "Length", 2.0, 5.0, .25),), high=lambda v: .15,
          area=lambda v: ((.06, .52, *_long(v, 2.5)),), mass=lambda v: .005 * (v.metres or 2.5), needs=(("rack", LYING.format("A ladder")),)),
    Thing("pipe_tube", "Tube for pipes", pipe_tube, weight=1.5, where="roof", mount="middle", on="rack", fields=(Number("metres", "Length", 2.0, 4.0, .5),), high=lambda v: .21, area=lambda v: ((-.52, -.32, *_long(v, 3.0)),),
          mass=.012, needs=(("rack", LYING.format("A tube for pipes")),)),
    Thing("walkway", "Walkway", walkway, weight=.8, where="roof", mount="middle", on="rack", fields=(Number("metres", "Length", 1.0, 4.0, .5),), high=lambda v: .03, area=lambda v: ((-.28, .04, *_long(v, 2.0)),),
          mass=lambda v: .006 * (v.metres or 2.0), needs=(("rack", LYING.format("A walkway")),)),
    Thing("cooling", "Cooling unit", cooling, weight=1, where="roof", mount="front", area=lambda v: ((-.58, .58, -1.22, -.23),), high=lambda v: .22, mass=.055),
    Thing("vent", "Roof ventilator", vent, weight=1, where="roof", mount="rear", area=lambda v: ((-.17, .17, .02, .36),), high=lambda v: .15, mass=.003),
    Thing("solar", "Solar panel", solar, weight=.8, where="roof", mount="rear", area=lambda v: ((-.45, .45, .02, 1.42),), high=lambda v: .075, mass=.016),
    Thing("aerials", "Aerials", aerials, weight=1, where="roof", mount="rear", area=lambda v: ((-.28, .28, .06, .24),), high=lambda v: .42, mass=.002),
)
