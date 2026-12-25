"""The other parts of a wind turbine, each on the frame it travels on (task 0884n): nacelle, hub, generator, transformer, foundation ring, a piece of a
tower on saddles, and what comes with the crane: counterweight slabs, a piece of its lattice boom. x = 0 the load's front, z = 0 the bed.

Our own shapes, sizes of a 3 to 6 MW machine for land: a nacelle about 12.5 x 4.2 x 4.0 m and 70 t, a hub of 3.6 m and 32 t, a generator 9 t, a transformer
for the foot of the tower 9 t, a ring of 4.4 m to cast in 12 t.
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import circle, cross, revolve as turned, rounded
from ..spec import Field, Number, Option
from ..trailer_bodies import _wind as K
from ..trailer_chassis._kit import SIDE, Bench, loft, plate, revolve
from ..trailer_frame import Load
from .wind import WHITE, _DOOR, _ENDS, _T, _TM, lying

_TARP = Field("cover", "Cover", (Option("none", "None", 2), Option("tarp", "Wrapped", 1)))


def _frame(s, long, half, high, beams=(), mat="body", wide=.12):
    """A transport frame: two long beams, beams across, an eye at each corner."""
    s.box("TRANSPORT FRAME", mat, (0, long), (half - 2 * wide, half), (.002, high), .010, both=True)
    for d in (wide, long - wide, *beams):
        s.box("TRANSPORT BEAM", mat, (d - wide, d + wide), (-half + 2 * wide, half - 2 * wide), (.012, high - .012), .008)
    for d in (.35, long - .35) if s.near else ():
        s.box("FRAME EYE", "galv", (d - .07, d + .07), (half, half + .03), (high * .25, high * .85), .004, both=True)
        k = 1 if d < long / 2 else -1                                 # a chain from each corner to the bed's edge, with its tensioner
        a, b = np.array([d, half + .045, high * .55]), np.array([d + k * min(1.1, long * .4), max(half + .06, 1.16), .02])
        s.tube("LOAD CHAIN", "galv", [a, b], .013, 6, both=True)
        s.tube("CHAIN TENSIONER", "black", [a + (b - a) * .35, a + (b - a) * .62], .026, 8, both=True)


def _ring_of(w, h, z, r, n, y=0.0):
    """A round-cornered outline (y, z), n points."""
    P = rounded([(-w, z - h), (w, z - h), (w, z + h), (-w, z + h)], r, 10)
    P = np.asarray(P, float)
    q = np.concatenate([P, P[:1]])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    t = np.linspace(0, L[-1], n, endpoint=False)
    return np.stack([np.interp(t, L, q[:, 0]) + y, np.interp(t, L, q[:, 1])], 1)


def nacelle(v):
    """The machine house: a round-cornered shell of panels, the shaft's flange in front, hatches, the cooler on the roof at the rear, on its frame."""
    s = Bench(v)
    n = v.pick(88, 56, 20)
    _frame(s, 10.6, 1.18, .42, (3.2, 6.4, 8.2))
    s.add(revolve("NACELLE YAW RING", "steel", [(1.02, .42), (1.38, .42), (1.38, .72), (1.02, .72)], v.pick(72, 48, 14), "z", closed=True).moved(t=(-3.6, 0, 0)))
    s.add(turned("NACELLE FOOT", WHITE, [(1.44, .70), (1.62, .98)], v.pick(72, 48, 14), "z").moved(t=(-3.6, 0, 0)))
    for y in (.95, -.95):
        s.box("FRAME PAD", "wood", (7.9, 8.5), (y - .22, y + .22), (.42, .90), .01)
    at = [(.62, 1.30, 1.22, 2.42, .85), (.70, 1.62, 1.42, 2.44, .80), (1.10, 1.92, 1.52, 2.46, .62), (2.0, 2.06, 1.58, 2.48, .52), (4.2, 2.10, 1.60, 2.50, .50), (8.8, 2.10, 1.60, 2.50, .50), (10.8, 2.02, 1.52, 2.55, .50), (12.1, 1.86, 1.36, 2.66, .55), (12.34, 1.76, 1.26, 2.70, .55), (12.42, 1.62, 1.12, 2.74, .50)]
    R = [np.concatenate([np.full((n, 1), -d), _ring_of(w, h, z, r, n)], 1) for d, w, h, z, r in at]
    s.add(loft("NACELLE", WHITE, R, True, 32.0))
    if s.near:
        def seam(d, name="NACELLE SEAM", mat="grey", w=.012, out=.004):
            k = max(i for i, a in enumerate(at) if a[0] <= d)
            q = (d - at[k][0]) / (at[k + 1][0] - at[k][0])
            m = [a + (b - a) * q for a, b in zip(at[k], at[k + 1])]
            P = _ring_of(m[1] + out, m[2] + out, m[3], m[4], n)
            I = _ring_of(m[1] - .01, m[2] - .01, m[3], m[4], n)
            s.add(loft(name, mat, [np.concatenate([np.full((n, 1), -x), Q], 1) for x, Q in ((d - w, I), (d - w, P), (d + w, P), (d + w, I))], False, 30))
        for d in (3.0, 5.3, 7.6, 9.9):
            seam(d)
        s.box("NACELLE JOINT", "grey", (1.6, 11.6), (2.066, 2.106), (2.48, 2.50), 0, 0, both=True)
        for d, w, z0, z1 in ((4.0, .85, 2.75, 3.65), (8.9, .60, 2.65, 3.75)):          # side hatches with their hinges
            s.box("NACELLE HATCH", WHITE, (d, d + w), (2.09, 2.125), (z0, z1), .012, 2, both=True)
            for z in (z0 + .15, z1 - .15):
                s.box("HATCH HINGE", "steel", (d - .03, d + .05), (2.11, 2.145), (z - .05, z + .05), .004, both=True)
            s.box("HATCH LATCH", "black", (d + w - .14, d + w - .06), (2.12, 2.145), ((z0 + z1) / 2 - .06, (z0 + z1) / 2 + .06), .004, both=True)
        for d in (3.6, 6.2):
            s.box("ROOF HATCH", WHITE, (d, d + 1.2), (-.62, .62), (4.08, 4.135), .015, 2)
        for d in (2.4, 5.2, 8.0, 10.4):                                # eyes and a rail to clip on
            s.tube("ROOF EYE", "steel", [(d - .08, 1.35, 4.06), (d - .08, 1.35, 4.17), (d + .08, 1.35, 4.17), (d + .08, 1.35, 4.06)], .014, 6, both=True)
        for y in (.9, -.9):
            s.tube("ROOF RAIL", "galv", [(1.9, y, 4.02), (2.0, y, 4.22), (8.9, y, 4.22), (9.0, y, 4.06)], .016, 6)
    s.box("COOLER", WHITE, (10.0, 10.9), (-1.65, 1.65), (3.96, 4.30), .04, 2)                          # what cools it: a low box with a grille at both faces
    for d in (9.992, 10.90):
        s.box("COOLER GRILLE", "dark", (d, d + .008), (-1.5, 1.5), (4.09, 4.26), 0, 0)
        for y in np.linspace(-1.4, 1.4, 21) if s.near else ():
            s.box("COOLER SLAT", "alu", (d - .012 if d < 10.5 else d + .008, d if d < 10.5 else d + .020), (y - .012, y + .012), (4.09, 4.26), 0, 0)
    s.box("AIR OUTLET", "dark", (12.415, 12.43), (-1.0, 1.0), (2.2, 3.1), 0, 0)
    for z in np.linspace(2.25, 3.05, 9) if s.near else ():
        s.box("AIR SLAT", WHITE, (12.42, 12.46), (-1.0, 1.0), (z - .012, z + .022), 0, 0)
    m = v.pick(72, 48, 14)
    s.add(revolve("SHAFT", "steel", [(0, .10), (.35, .10), (.35, .02), (1.02, .02), (1.02, -.14), (.72, -.14), (.72, -.72), (0, -.72)], m, "x").moved(t=(-.12, 0, 2.44)))
    if s.near:
        K.nuts(s, "SHAFT HOLE", "dark", 36, .90, .098, .13, 2.44, .024)
        s.add(revolve("SHAFT LOCK", "red_hose", [(1.04, -.30), (1.22, -.30), (1.22, -.44), (1.04, -.44)], m, "x", closed=True).moved(t=(-.12, 0, 2.44)))
    if v.cover == "tarp":
        s.add(revolve("SHAFT COVER", "tarp", [(0, .17), (1.05, .17), (1.10, .10), (1.10, -.36), (.80, -.40)], m, "x").moved(t=(-.12, 0, 2.44)))
    return s.ready([(0, 10.6, 1.18, 0, .42), (.7, 12.4, 2.05, .92, 4.05)])


def hub(v):
    """The casting the three blades are bolted to, flange down on its frame; with its cover it is a nose cone."""
    s = Bench(v)
    L, c, z0 = 3.9, 1.95, .44
    _frame(s, L, 1.18, .40, (c,))
    m = v.pick(80, 56, 14)
    at = (s.x(c), 0, 0)
    s.add(revolve("HUB FLANGE", "steel", [(0, z0), (1.05, z0), (1.05, z0 + .14), (0, z0 + .14)], m, "z").moved(t=at))
    s.add(revolve("HUB PAD", "wood", [(.60, .40), (1.15, .40), (1.15, z0 - .001), (.60, z0 - .001)], m, "z", closed=True).moved(t=at))
    mid = 1.95
    ball = [(1.02, z0 + .13), (1.18, .80), (1.44, 1.25), (1.52, 1.75), (1.50, 2.2), (1.30, 2.72), (.96, 3.08), (.62, 3.18), (.58, 3.12), (0, 3.12)]
    s.add(revolve("HUB", "castiron" if v.shell == "no" else WHITE, ball, m, "z", 50).moved(t=at))
    for k in range(3):
        q = math.radians(90 + 120 * k + 30)
        C, S = math.cos(q), math.sin(q)
        Rz = np.array([[C, -S, 0], [S, C, 0], [0, 0, 1]])
        r = 1.17
        neck = [(r - .06, .9), (r + .06, 1.50), (r + .10, 1.62), (r + .10, 1.76), (r - .16, 1.76), (r - .16, 1.60)]
        s.add(revolve("BLADE BEARING" if v.shell == "no" else "SPINNER NECK", "steel" if v.shell == "no" else WHITE, neck, m, "x", 35).moved(Rz, (at[0], 0, mid)))
        s.add(turned("BEARING INSIDE", "dark", [(r - .16, 1.60), (0, 1.60)], m, "x").moved(Rz, (at[0], 0, mid)))
        if s.near:
            from dataclasses import replace
            t = Bench(v)
            K.nuts(t, "BLADE HOLE", "dark", 54, r - .02, -1.7615, -1.70, 0, .020)
            s.add([replace(p.moved(Rz, (at[0], 0, mid))) for p in t.m.parts])
    if v.shell == "yes":                                              # the cover's cap
        s.add(revolve("SPINNER", WHITE, [(1.56, 1.9), (1.52, 2.4), (1.32, 2.86), (.92, 3.22), (.42, 3.40), (0, 3.44)], m, "z", 60).moved(t=at))
    elif s.near:
        a = np.linspace(0, 2 * math.pi, 24, endpoint=False)
        for q in a:
            s.add(revolve("HUB BOLT", "steel", [(0, .04), (.03, .04), (.03, 0)], 6, "z").moved(t=(at[0] + .80 * math.cos(q), .80 * math.sin(q), 3.0)))
    for d in (c - 1.1, c + 1.1):
        for y in (.95, -.95):
            s.tube("HUB CHAIN", "galv", [(d, y, .40), (c + (d - c) * .74, y * .74, .62)], .020, v.pick(10, 8, 4))
    return s.ready([(0, L, 1.18, 0, .4), (c - 1.3, c + 1.3, 1.3, .5, 3.1)])


def generator(v):
    """A long drum with cooling ribs, its shaft in front, a cooler on top, boxes for the cables at its side."""
    s = Bench(v)
    m = v.pick(72, 48, 14)
    _frame(s, 3.3, .85, .20, (1.1, 2.2), wide=.08)
    z = 1.06
    s.add(revolve("GENERATOR", "grey", [(0, -.32), (.66, -.32), (.74, -.40), (.74, -2.86), (.66, -2.94), (0, -2.94)], m, "x").moved(t=(0, 0, z)))
    for d in np.arange(.55, 2.8, .09) if s.near else (.6, 2.7):
        s.add(revolve("GENERATOR RIB", "grey", [(.735, -d), (.79, -d), (.79, -d - .02), (.735, -d - .02)], m, "x", closed=True).moved(t=(0, 0, z)))
    s.add(revolve("GENERATOR SHAFT", "steel", [(0, -.02), (.10, -.02), (.10, -.12), (.26, -.12), (.26, -.20), (.12, -.20), (.12, -.34), (0, -.34)], m, "x").moved(t=(0, 0, z)))
    for y in (.60, -.60):
        s.box("GENERATOR FOOT", "grey", (.55, 2.75), (y - .16, y + .16), (.20, .62), .012)
    s.box("GENERATOR COOLER", "grey", (.62, 2.66), (-.60, .60), (z + .68, z + 1.16), .03, 2)
    for y in (.596, -.604):
        s.box("COOLER GRILLE", "dark", (.75, 2.53), (y, y + .008), (z + .80, z + 1.06), 0, 0)
    s.box("CABLE BOX", "grey", (1.0, 2.0), (.74, 1.0), (z - .25, z + .30), .02, 2)
    s.box("CABLE BOX LID", "grey", (1.04, 1.96), (1.0, 1.012), (z - .21, z + .26), .004)
    if v.cover == "tarp":
        s.box("LOAD COVER", "tarp", (.45, 2.95), (-1.06, 1.06), (z + .30, z + 1.24), .10, 3)
    return s.ready([(0, 3.3, .85, 0, .2), (.3, 2.9, .74, .3, 2.2)])


def transformer(v):
    """A dry transformer for the foot of a tower: a core with three cast coils in an open steel frame; or in its tank with cooling fins."""
    s = Bench(v)
    _frame(s, 2.7, .72, .18, (.9, 1.8), wide=.07)
    m = v.pick(56, 36, 12)
    for z in (.20, 2.06):
        s.box("CORE", "dark", (.28, 2.42), (-.20, .20), (z, z + .30), .006)
        for y in (.21, -.29):
            s.box("CORE CLAMP", "body", (.20, 2.50), (y, y + .08), (z - .01, z + .22), .008)
    for d in (.62, 1.35, 2.08):
        s.box("CORE LEG", "dark", (d - .15, d + .15), (-.19, .19), (.50, 2.06), .004)
        P = [(.20, .58), (.42, .58), (.44, .62), (.44, 1.92), (.42, 1.96), (.20, 1.96)]
        s.add(revolve("COIL", "trim", P, m, "z", closed=True).moved(t=(s.x(d), 0, 0)))
        s.box("COIL TAP", "trim", (d - .07, d + .07), (.42, .50), (.95, 1.55), .01, 2)
        s.tube("COIL BAR", "castiron", [(d, .47, 1.75), (d, .56, 1.80), (d, .56, 2.38)], .018, v.pick(12, 8, 4))
    for y in (.62, -.62):
        for d in (.16, 2.54):
            s.tube("CAGE POST", "galv", [(d, y, .16), (d, y, 2.44)], .030, v.pick(12, 8, 4))
        s.tube("CAGE RAIL", "galv", [(.16, y, 2.44), (2.54, y, 2.44)], .030, v.pick(12, 8, 4))
    for d in (.16, 2.54):
        s.tube("CAGE RAIL", "galv", [(d, -.62, 2.44), (d, .62, 2.44)], .030, v.pick(12, 8, 4))
    if v.cover == "tarp":
        s.box("LOAD COVER", "tarp", (.08, 2.62), (-.70, .70), (.60, 2.52), .05, 2)
    return s.ready([(0, 2.7, .7, 0, .18), (.2, 2.5, .45, .2, 2.4)])


def foundation(v):
    """The ring that is cast into the foundation, standing on three blocks: a short tube, a flange at both ends, holes round it."""
    s, r, h = Bench(v), (v.across or 4.4) / 2, 2.2
    B = .26                                                           # the blocks: higher than the beams beside a deep bed
    m = v.pick(120, 72, 20)
    c = r + .18
    prof = [(r + .16, B), (r + .16, B + .06), (r + .020, B + .06), (r + .020, B + h - .06), (r + .06, B + h - .06), (r + .06, B + h), (r - .18, B + h), (r - .18, B + h - .06), (r - .02, B + h - .06), (r - .02, B + .06), (r - .16, B + .06), (r - .16, B)]
    s.add(revolve("FOUNDATION", "castiron", prof, m, "z", closed=True).moved(t=(s.x(c), 0, 0)))
    a = np.linspace(0, 2 * math.pi, int(r * 11), endpoint=False)
    for q in a if s.near else ():
        s.add(revolve("RING HOLE", "dark", [(0, .001), (.024, .001)], 10, "z").moved(t=(s.x(c) + (r - .10) * math.cos(q), (r - .10) * math.sin(q), B + h)))
        if int(round(q / (a[1]))) % 3 == 0:                           # the holes the reinforcement goes through
            s.add(revolve("RING HOLE", "dark", [(0, r + .0215), (.045, r + .0212)], 12, "x").moved(np.array([[math.cos(q), -math.sin(q), 0], [math.sin(q), math.cos(q), 0], [0, 0, 1]]), (s.x(c), 0, 1.67)))
    w = min(1.15, r * .6)
    for d in (c - r * .80, c, c + r * .80):
        s.box("LOAD BLOCK", "wood", (d - .10, d + .10), (-w - (.0 if d != c else 0), w), (0, B - .002), .008)
    for k in (-1, 1):                                                 # chains inside, from the top flange down to the bed
        s.tube("LOAD CHAIN", "galv", [(c + k * .60 * r, .60 * r, B + h - .08), (c + k * .30 * r, min(1.1, .5 * r), .02)], .014, 6, both=True)
    return s.ready([(c - r, c + r, r * .7, B, B + h)])


def counterweights(v):
    """The crane's ballast: a base plate and slabs with their lifting posts, in stacks along the bed."""
    s, k = Bench(v), int(v.stacks or 2)
    for j in range(k):
        d = .05 + j * 2.35
        s.box("COUNTERWEIGHT", "castiron", (d, d + 2.1), (-1.2, 1.2), (.10, .36), .02, 2)
        for q in (d + .35, d + 1.75):
            s.box("LOAD BLOCK", "wood", (q - .08, q + .08), (-1.15, 1.15), (0, .098), .006)
        for i in range(3):
            z = .372 + i * .272
            s.box("COUNTERWEIGHT", "body", (d + .06, d + 2.04), (-1.16, 1.16), (z, z + .26), .024, 2)
            s.box("COUNTERWEIGHT NOTCH", "dark", (d + .058, d + .064), (-.28, .28), (z + .04, z + .22), 0, 0)
        for q in (d + .55, d + 1.55) if s.near else ():               # belts over each stack
            K.belt(s, "BELT", "yellow_hose", [(q, -1.215, .02), (q, -1.215, 1.185), (q, 1.215, 1.185), (q, 1.215, .02)], .05)
        for y in (.80, -.80):
            s.tube("COUNTERWEIGHT POST", "steel", [(d + 1.05, y, 1.18), (d + 1.05, y, 1.30)], .070, v.pick(20, 14, 6))
            s.box("COUNTERWEIGHT EYE", "galv", (d + 1.0, d + 1.10), (y - .015, y + .015), (1.28, 1.44), .006)
    return s.ready([(.05, 2.35 * k - .2, 1.2, .1, 1.18)])


def boom(v):
    """A piece of a lattice boom on two timbers: four chords, the zigzag between them, forks at both ends."""
    s, L = Bench(v), v.length or 11.8
    w, h = 1.10, 2.0
    z0 = .16
    n = max(4, round(L / 1.55))
    r, q = .062, .032
    seg, thin = v.pick(16, 10, 4), v.pick(10, 6, 3)
    for y in (w, -w):
        for z in (z0 + r, z0 + h):
            s.tube("BOOM CHORD", "body", [(.12, y, z), (L - .12, y, z)], r, seg)
            for d, look in ((.10, -1), (L - .10, 1)):
                s.box("BOOM FORK", "body", (d - .12, d + .12), (y - .05, y + .05), (z - .10, z + .10), .012, 2)
    ds = np.linspace(.30, L - .30, n + 1)
    for i, (a, b) in enumerate(zip(ds[:-1], ds[1:])):
        lo, hi = z0 + r, z0 + h
        p, t = (lo, hi) if i % 2 == 0 else (hi, lo)
        for y in (w, -w):
            s.tube("BOOM LACING", "body", [(a, y, p), (b, y, t)], q, thin)
        for z in (lo, hi):
            s.tube("BOOM LACING", "body", [(a, -w if i % 2 == 0 else w, z), (b, w if i % 2 == 0 else -w, z)], q, thin)
    for d in (ds[0], ds[-1]):
        for z in (z0 + r, z0 + h):
            s.tube("BOOM BRACE", "body", [(d, -w, z), (d, w, z)], q * 1.2, thin)
        for y in (w, -w):
            s.tube("BOOM BRACE", "body", [(d, y, z0 + r), (d, y, z0 + h)], q * 1.2, thin)
    for d in (L * .2, L * .8):
        s.box("LOAD BLOCK", "wood", (d - .10, d + .10), (-1.2, 1.2), (0, z0 - .002), .008)
        if s.near:
            K.belt(s, "BELT", "yellow_hose", [(d + .2, -1.21, .02), (d + .2, -w - .07, z0 + h + .075), (d + .2, w + .07, z0 + h + .075), (d + .2, 1.21, .02)], .05)
    return s.ready([(.1, L - .1, w, z0, z0 + h)][:0], [plate("w", "body", [(-.1, z0), (-L + .1, z0), (-L + .1, z0 + .2), (-.1, z0 + .2)], SIDE, -w, w), plate("w", "body", [(-.1, z0 + h - .2), (-L + .1, z0 + h - .2), (-L + .1, z0 + h), (-.1, z0 + h)], SIDE, -w, w)])


_ACROSS = Number("across", "Across", 3.0, 5.2, .1)
_NEEDS = (("open", "It needs an open bed"), ("-beam", "It needs a bed: this frame has two beams that turn"))
MODULES = (
    Load("wind_tower_low", "Piece of a tower, on two saddles", lying, weight=.1, asks=("stands",), fields=(*_T, _DOOR, _ENDS), needs=_NEEDS, **{**_TM, "held": lambda v: (), "size": lambda v: (_TM["size"](v)[0], _TM["size"](v)[1], _TM["size"](v)[1] + .10)}),
    Load("nacelle", "Machine house of a wind turbine", nacelle, weight=.1, fields=(_TARP,), size=lambda v: (12.47, 4.29, 4.32), mass=70.0, middle=lambda v: 5.4, needs=_NEEDS, close=False),
    Load("hub", "Hub of a wind turbine", hub, weight=.1, fields=(Field("shell", "Cover", (Option("no", "Bare casting", 1), Option("yes", "With its cover", 1))),), size=lambda v: (3.93, 4.32, 3.46 if v.shell == "yes" else 3.20), mass=32.0, needs=_NEEDS, close=False),
    Load("generator", "Generator", generator, weight=.1, fields=(_TARP,), size=lambda v: (3.3, 2.14, 2.32), mass=9.0, needs=_NEEDS, close=False),
    Load("transformer", "Transformer for the tower's foot", transformer, weight=.1, fields=(_TARP,), size=lambda v: (2.7, 1.50, 2.53), mass=9.0, needs=_NEEDS, close=False),
    Load("foundation_ring", "Ring for the foundation", foundation, weight=.1, fields=(_ACROSS,), size=lambda v: ((v.across or 4.4) + .36, (v.across or 4.4) + .36, 2.47), mass=lambda v: round(2.75 * (v.across or 4.4), 1), needs=_NEEDS, close=False),
    Load("counterweights", "A crane's counterweights", counterweights, weight=.1, fields=(Field("stacks", "Stacks", (Option("2", "Two", 2), Option("1", "One", 1), Option("3", "Three", 1))),), size=lambda v: (2.35 * int(v.stacks or 2) - .15, 2.4, 1.44), mass=lambda v: 25.0 * int(v.stacks or 2), needs=_NEEDS, close=False),
    Load("boom_part", "Piece of a crane's lattice boom", boom, weight=.1, fields=(Number("length", "Length", 5.5, 13.5, .1),), size=lambda v: (v.length or 11.8, 2.4, 2.28), mass=lambda v: round(.42 * (v.length or 11.8), 1), needs=_NEEDS, close=False),
)
