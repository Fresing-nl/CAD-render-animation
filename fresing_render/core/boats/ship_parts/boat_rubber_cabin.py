"""Fast boats with a cabin and rubber all round (task 0892c): a RIB with a cabin, 9 to 12 m, and a daughter craft, 9.5 to 12.5 m – the boat a standby ship puts
down to carry technicians and to pick people up. Their pieces are those of ``boat_rubber.py``; sizes: ``tasks/0892/REF-boats.md``, part c.

A boat is drawn once with her stern at the left, afloat at z = 0; a house is drawn from its own zero: the middle of its foot, on the deck.
"""
from __future__ import annotations

import math

import numpy as np

from .. import boat_kit as K, fit as F, hull as H
from ..boat_kit import box, by, close, cyl, light
from ..cabin import Ring
from ..model import Model
from ..ship_forms import Area, Plan
from ..ship_frame import House, Hull, Number, form
from ...vehicles.kit import part, tube
from .boat_rubber import (CHAIR, E, PEOPLE, TUBE, TUBES, Hose, Tubed, _out, _round, arched, bench, bollard, crew, dome, fair, grab_line, grid, lettered, on_wheel, pick, pipe, rider, rubber, skin, slab, spray_rails, strap_handle,
                          tape, whip, roof as hard_top)


# --------------------------------------------------------------------------------------------- the cabin RIB's hull
WIDE, OVER, FLOOR, WELL, NOSE = 3.3, (.52, .17), .18, (-4.05, 2.05), 4.45
LINES = (
    H.Line(((-4.85, .0, -.66), (-1.8, .0, -.66), (1.2, .0, -.62), (3.0, .0, -.42), (4.1, .0, -.04), (4.7, .0, .38), (4.98, .0, .78)), 0, 4),
    H.Line(((-4.85, 1.12, -.13), (-1.8, 1.15, -.11), (1.2, 1.07, .0), (3.0, .77, .24), (4.1, .40, .50), (4.7, .17, .70), (5.0, .0, .86)), 0, 1),
    H.Line(((-4.85, 1.18, -.12), (-1.8, 1.21, -.10), (1.2, 1.13, .01), (3.0, .83, .25), (4.1, .46, .51), (4.7, .22, .71), (5.01, .0, .87)), 0, 2),
    H.Line(((-4.85, 1.24, .58), (-1.8, 1.27, .58), (1.2, 1.21, .62), (3.0, .96, .75), (4.1, .62, .90), (4.7, .36, 1.0), (5.05, .0, 1.06))),
)
RING = ((-5.27, 1.345, .62), (-2.6, 1.37, .62), (.0, 1.36, .645), (1.6, 1.28, .70), (3.0, 1.06, .82), (3.9, .80, .93), (4.5, .54, 1.02), (4.86, .27, 1.075), (4.96, 0, 1.09))


PLAN = Plan(LINES, .58, cut=lambda f, M: f.well(M, f.X(WELL[0]), f.X(WELL[1]), f.Z(FLOOR)), fine=(20, 46), main=(-4.0, 2.05), floor=FLOOR,
            spots={"engine": ((-4.83, .38, .62, .95, .58), (-4.83, -.38, .62, .95, .58)), "jet": ((-4.85, .46, -.20, .17, .1), (-4.85, -.46, -.20, .17, .1))})


def _form(v):
    return Tubed(PLAN, v.length, v.beam, v.depth, v.draught, WIDE, OVER)


def _pulpit(f, up, x0, x1, h=.62, mat="rail"):
    """The rail round a bow: from ``x0`` on both sides, following the deck's edge, posts and one lower line."""
    n = by(13, 9, 5)
    x = np.r_[np.linspace(x0, x1, n)]
    y = E([max(.12, f.side_wall(q) - .03) for q in x])
    half = [(a, b, up(a, b * .98) + h * min(1, .25 + (a - x0) / .5)) for a, b in zip(x, y)]
    P = [(x[0] - .12, y[0], up(x[0], y[0] * .98)), *half, (x1 + .10, y[-1] * .45, up(x1, 0) + h), (x1 + .10, -y[-1] * .45, up(x1, 0) + h), *[(a, -b, c) for a, b, c in half[::-1]], (x[0] - .12, -y[0], up(x[0], y[0] * .98))]
    out = [tube("BOW RAIL", mat, F._soft(P, .12) if not light() else P, .018, by(9, 6, 4))]
    if light():
        return out
    for i in range(2, n, by(2, 2, 3)):
        a, b, c = half[i]
        out += [cyl("BOW RAIL POST", mat, (a, s * b, up(a, b * .98) - .01), (a, s * b, c), .013) for s in (1, -1)]
    low = [(a, b, up(a, b * .98) + .5 * (c - up(a, b * .98))) for a, b, c in half[2:]]
    out.append(tube("BOW RAIL", mat, F._soft([*low, (x1 + .10, y[-1] * .45, up(x1, 0) + h * .5), (x1 + .10, -y[-1] * .45, up(x1, 0) + h * .5), *[(a, -b, c) for a, b, c in low[::-1]]], .10), .011, by(8, 5, 4)))
    return out


def _bow_things(f, up, x, k=1.0):
    """On the closed foredeck: a hatch in its frame, rough patches, a bollard, cleats, an anchor on its roller."""
    parts = []
    g = lambda q, w, d=.22: _out(grid("FOREDECK GRIT", "grit", E([[(a, y, up(a, y) + .008) for y in np.linspace(-w, w, 9)] for a in np.linspace(q - d / 2, q + d / 2, 3)]), 3, 9, 60), (0, 0, 1))             # noqa: E731
    parts += [g(x + q, w * k) for q, w in ((.10, .62), (1.42, .42))]
    a, z = x + .76, up(x + .76, 0)
    parts += [slab("DECK HATCH", "house", [(a - .30, z - .03), (a + .30, z - .05), (a + .30, z + .035), (a - .30, z + .055)], -.30, .30, .02, .03), slab("HATCH GLASS", "glass", [(a - .23, z + .05), (a + .23, z + .035), (a + .23, z + .045), (a - .23, z + .060)], -.23, .23, .002, .002)]
    b = x + 1.86
    parts += bollard((b, 0, up(b, 0) - .01), .26, .042)
    for s in (1, -1):
        parts += F.cleat((x + 1.25, s * .74 * k * f.side_wall(x + 1.25), up(x + 1.25, .74 * k * f.side_wall(x + 1.25))), 16 * s)
    b = x + 2.18
    parts += [slab("ANCHOR ROLLER", "steel", [(b - .16, up(b, 0) - .02), (b + .52, up(b, 0) - .05), (b + .52, up(b, 0) + .02), (b - .16, up(b, 0) + .05)], -.055, .055, .006, .01)] + F.anchor((b + .10, 0, up(b, 0) + .06), 180, .72)
    return parts


def _cabin_rib(v):
    f = _form(v)
    k, X, z = f.k, f.X, f.deck(0)
    M = f.solid((v.pick(72, 40, 14), v.pick(160, 80, 24)))
    V, T = H.arrays(M)
    mats = TUBES[v.tube]
    parts = skin(f, M, mats[1], "lining", "grit")
    h, got = rubber(f, RING, .285 * k, mats, (.70, .14), panel=(.20, .36), seams=6)
    parts += got + spray_rails(f, f.stern + .02, 3.7)
    top, up = arched(f, X(WELL[1]) - .44, X(NOSE), .20, "white" if mats[0] != "white" else "house")
    parts += top
    if light():
        return Model(parts, (V, T))
    parts += _bow_things(f, up, X(WELL[1]) + .12, k) + _pulpit(f, up, X(2.75), X(4.05), .56)
    half = h.L / 2
    for g in (0, 1):
        m = lambda q, g=g: half * q if not g else h.L - half * q                                        # noqa: E731
        for q in (.17, .40, .79):
            parts += strap_handle(h, m(q), 96)
        a, b = sorted((m(.445), m(.945)))
        parts += grab_line(h, a, b, 78, .60, .08, "rope", mats[2]) + lettered(v.name, .16 * k, h.place(m(.68), 14, -1), mat="white" if v.tube in ("black", "own") else "mark", off=.007)
    # the cockpit aft: a bench over the engines' hatch, lockers along the sides, a towing post
    y = lambda q: f.side_wall(X(q))                                                                     # noqa: E731
    parts += [box("HATCH RIM", "alu", (.94, 1.24 * k, .008), (X(-3.30), 0, z + .004), .003), box("HATCH", "grit", (.88, 1.18 * k, .012), (X(-3.30), 0, z + .008), .003)]
    e = f.Z(.58)
    a = E([X(-4.36), 0, e])
    parts += [pipe("TOWING POST", "alu", [a + [-.02, -.20, 0], a + [0, -.20, .62], a + [0, .20, .62], a + [-.02, .20, 0]], .032, soft=.10), *[cyl("TOWING STAY", "alu", a + [0, s * .20, .46], a + [.34, s * .20, -.38], .021) for s in (1, -1)], cyl("TOWING BITT", "steel", a + [-.03, 0, .62], a + [-.15, 0, .62], .037)]
    for s in (1, -1):
        parts += [slab("SIDE LOCKER", "house", [(X(-3.95), z), (X(-2.55), z), (X(-2.55), z + .34), (X(-3.95), z + .34)], s * (y(-3.3) - .30), s * (y(-3.3) + .02), .03, .04), slab("LOCKER CUSHION", "seat", [(X(-3.93), z + .34), (X(-2.57), z + .34), (X(-2.57), z + .40), (X(-3.93), z + .40)], s * (y(-3.3) - .29), s * (y(-3.3) - .03), .025, .025)]
        parts += F.cleat((X(-4.55), s * .92 * k, e + .004)) + [box("STERN PAD", "grit", (.46, .50, .006), (X(-4.52), s * .58 * k, e + .003), .002)]
        P = [(X(-3.9), s * (y(-3.9) - .02), f.top(X(-3.9)) - .02), (X(-3.8), s * (y(-3.8) - .03), f.top(X(-3.8)) + .22), (X(-2.5), s * (y(-2.5) - .03), f.top(X(-2.5)) + .22), (X(-2.4), s * (y(-2.4) - .02), f.top(X(-2.4)) - .02)]
        parts.append(pipe("HAND RAIL", "rail", P, .016, soft=.10))
    if v.people != "none":
        spot = (X(-2.85), .28 * k)
        if not any(b[0] < spot[0] + .3 and b[1] > spot[0] - .3 and b[2] < spot[1] + .3 and b[3] > spot[1] - .3 for b in v.busy):
            parts += crew((*spot, z), -25, "STANDING", 3)
    return Model(parts, (V, T))


def _tube_far(v, f, ring, r, mat):
    h = Hose(f.ring(ring, 11), r * f.k)
    A = np.linspace(0, 360, 4, endpoint=False)
    return [F.outward(grid("TUBE", mat, h.at(h.s[:, None], A[None, :])[0], 11, 4, 60, wrap=True, caps=True))]


# --------------------------------------------------------------------------------------------- houses
def _seats(parts, xs, ys, z, people, first=0, office=True, wheel=None):
    """Sprung chairs on a foot with a step for one's feet, somebody in the first ``people`` of them; ``wheel`` = ((x, z), y, how far it leans back) of the helm the first one holds."""
    n, up = 0, .15
    for x in xs:
        for y in ys:
            parts += K.chair((x, y, z + up), 0, .92, base=False)
            parts += [box("CHAIR FOOT", "black", (.30, .28, up + .37), (x - .02, y, z + (up + .37) / 2), .03), box("CHAIR STEP", "alu", (.24, .36, .02), (x + .42, y, z + up + .045), .004), box("CHAIR STEP", "alu", (.40, .05, .03), (x + .22, y, z + up + .025), .004)]
            if n < people:
                q = (x + .03, y, z + up + .055)
                h = on_wheel(wheel[0], wheel[1], wheel[2], .165) if wheel and not n else tuple(((q[0] + .30, y + s * .125, q[2] + .60), (0, 1, 0)) for s in (1, -1))         # (else on their knees)
                parts += rider(q, CHAIR, first + n, 1.74 + .02 * (n % 4), h, False, "OFFICE" if office else "OFFSHORE", .85 if wheel and not n else .15)
            n += 1


def _helm_wheel(at, lean):
    """A wheel before the first seat, on its column out of the console."""
    (x, z), y = at
    t = math.radians(lean)
    n = E([-math.cos(t), 0, math.sin(t)])
    c = E([x, y, z])
    return [*F.turned([tube("STEERING WHEEL", "black", [(0, .165 * math.cos(a), .165 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, by(22, 12, 8), endpoint=False)], .015, by(8, 5, 4), closed=True),
                       *[tube("STEERING SPOKE", "steel", [(0, 0, 0), (0, .165 * math.cos(a), .165 * math.sin(a))], .009, 5) for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]], y=-lean, t=c), cyl("STEERING HUB", "steel", c - n * -.02, c - n * .24, .032)]


def wiper_on(wall, foot, tip, blade=.62):
    """A wiper that stands on a wall: its motor's cap, one arm in a double bar to the middle of its blade; nothing hangs under its foot. ``tip`` = the blade's middle (metres on the wall)."""
    s = lambda q, d: wall.space(E(q, float), d)                                                         # noqa: E731
    f, m = E(foot, float), E(tip, float)
    u = (m - f) / np.linalg.norm(m - f)
    side = E([u[1], -u[0]])
    v = u * .92 + E([0, 1]) * .08
    v = v / np.linalg.norm(v) * blade / 2
    out = [cyl("WIPER MOTOR", "black", s(f, .0), s(f, .050), .032), tube("WIPER ARM", "black", [s(f, .045), s(f * .5 + m * .5, .050), s(m, .036)], .009, by(6, 4, 4)), tube("WIPER BLADE", "rubber", [s(m - v, .020), s(m, .024), s(m + v, .020)], .009, by(6, 4, 4))]
    if close():
        out += [tube("WIPER ARM", "black", [s(f + side * .05, .040), s((f + m) / 2 + side * .035, .048), s(m + side * .015, .034)], .005, 5), cyl("WIPER PIVOT", "black", s(f + side * .05, .0), s(f + side * .05, .046), .016)]
    return out


def _gear_on(parts, lamps, moves, x, z, w, tall=.55, blue=False):
    """What a roof carries: an arch with the radar, mast light, aerials, floodlights all round, a search light, a horn, plus the side lights."""
    parts += [pipe("RADAR ARCH", "alu", [(x + .22, -w * .62, z - .03), (x, -w * .54, z + tall), (x, w * .54, z + tall), (x + .22, w * .62, z - .03)], .028, soft=.14), pipe("RADAR ARCH", "alu", [(x - .32, -w * .62, z - .03), (x - .02, -w * .55, z + tall * .82)], .020), pipe("RADAR ARCH", "alu", [(x - .32, w * .62, z - .03), (x - .02, w * .55, z + tall * .82)], .020),
              box("RADAR SHELF", "alu", (.44, .52, .018), (x, 0, z + tall + .034), .004)]
    parts += dome((x, 0, z + tall + .042), .27, .26)
    parts += [pipe("MAST", "alu", [(x - .18, 0, z + tall), (x - .28, 0, z + tall + .92)], .020), pipe("MAST BAR", "alu", [(x - .26, -.22, z + tall + .72), (x - .26, .22, z + tall + .72)], .013)]
    lamps.append(F.nav(parts, "around", "round_white", (x - .28, 0, z + tall + .94), function="mast", d=.075, h=.10))
    parts += whip((x - .05, w * .46, z + tall + .02), 2.2, -.16) + whip((x - .05, -w * .46, z + tall + .02), 1.7, -.16) + K.mushroom((x + .02, w * .34, z + tall + .02), .05, .10) + K.mushroom((x + .02, -w * .34, z + tall + .02), .05, .08)


def _roof_lamps(parts, lamps, moves, x0, x1, w, z, arch=.0):
    """Floodlights at a roof's corners, side lights, a search light, a horn."""
    for s, n in ((1, "p"), (-1, "s")):
        lamps.append(K.flood(parts, f"flood.fore_{n}", (x1 - .16, s * w * .55, z + .05), (1, 0, -.3), .18, .11))
        lamps.append(K.flood(parts, f"flood.aft_{n}", (x0 + .10, s * w * .60, z + .05), (-1, 0, -.5), .18, .11))
    for s, n in ((1, "L"), (-1, "R")):
        lamps.append(F.nav(parts, "side." + n, "side_red" if s > 0 else "side_green", (x1 - .62, s * (w + .02), z - .02), d=.07, h=.09, board=True))
    p, mv = F.search(parts, "search", (x1 - .42, 0, z + arch), .09)
    lamps.append(p)
    moves.update(mv)
    parts += F.horn((x1 - .50, .32, z + arch - .01))


def _rib_cabin(v):
    """A moulded cabin between the tubes: raked front, a dark band of glass all round, a door aft, a hard top that stands out over the cockpit."""
    L, w = v.long, v.wide / 2
    a, b = -L / 2, L / 2
    parts, moves, lamps = [], {}, []
    m = lambda *q: tuple(K.mirrored(list(q)))                                                           # noqa: E731
    c = K.House([Ring(-.02, m((b, .54), (b - .30, w), (a, w))), Ring(1.02, m((b + .02, .60), (b - .34, w + .05), (a, w + .05))), Ring(1.97, m((b - .74, .52), (b - 1.02, w - .11), (a, w - .11)))], .07, .06, bands={1: "frame"})
    c.drop = .03
    kw = dict(rim=.040, r=.09, stand=.028, mat="rubber")
    c.panes(1, 5, 2, .10, .90, .06, .07, **kw)
    for i in (0, 4):
        c.panes(1, i, 1, .10, .90, .05, **kw)
    n = max(2, int(round(c.wall(1, 1).w / 1.0)))
    for i in (1, 3):
        c.panes(1, i, n, .14, .86, .07, .09, **kw)
    q = K.face((a, w - .10, -.02), (0, -1, 0), (0, 0, 1), 2 * w - .20, 1.95)
    d = q.w / 2 + .02
    c.leaf(q, None, d, .10, .66, 1.72, "door_cabin", title="Cabin door", window=(.50, .90))
    if w > .84:
        for s in (-1, 1):
            u = q.w / 2 + s * (.44 + (w - .54) / 2)
            c.pane(q, None, u - (w - .54) / 2 + .02, 1.14, u + (w - .54) / 2 - .04, 1.72, r=.06, rim=.03)
    if not light():
        for i, sgn in ((5, 1), (5, -1)):
            g = c.wall(1, i)
            u = g.w * (.5 + sgn * .10)
            c.bits += wiper_on(g, (u, .055), (u + sgn * .20, .52))
        for i in (1, 3):                                                                                # a rail to hold on to, under the windows
            g = c.wall(0, i)
            c.bits.append(tube("GRAB RAIL", "rail", F._soft([g.space(E([t, .88]), o) for t, o in ((.35, 0), (.35, .07), (g.w - .35, .07), (g.w - .35, 0))], .04), .015, by(8, 6, 4)))
    parts += c.parts()
    moves.update(c.moves)
    parts += hard_top(a - .62, b - .56, w + .03, 1.95, .085, .07, nose=.05)
    z = 1.95 + .085 + .05
    if not light():
        parts += [part(nn, mm, *H.arrays(H.prism(H.inset(c.rings[k].outline, .13), z0, z0 + .03)), 30) for nn, mm, k, z0 in (("CABIN FLOOR", "lining", 0, .02), ("CABIN CEILING", "ceiling", 2, 1.90))]
        x = b - .62
        parts += [q for q in K.console(x + .30, 0, .10, 2 * w - .34, .56, 4, .84) if "WHEEL" not in q.name]
        helm = ((x - .37, 1.02), .44, 42)
        parts += _helm_wheel(helm[:2], helm[2])
        rows = [x - .80 - .82 * k for k in range(int(v.seats)) if x - .80 - .82 * k > a + .42]
        _seats(parts, rows, (.44, -.44), .05, 0 if v.people == "none" else 2 * len(rows) - 1, 1, False, helm)
        for s in (1, -1):                                                                               # rails on the roof, posts under what stands out aft
            P = [(a + .1, s * (w - .16), z - .05), (a + .18, s * (w - .16), z + .07), (b - 1.30, s * (w - .16), z + .07), (b - 1.22, s * (w - .16), z - .05)]
            parts.append(pipe("ROOF RAIL", "rail", P, .014, soft=.06))
            parts += [cyl("ROOF POST", "rail", (t, s * (w - .16), z - .04), (t, s * (w - .16), z + .07), .010) for t in np.linspace(a + .7, b - 1.8, max(1, int((L - 2) / .8)))]
            parts.append(pipe("TOP LEG", "alu", [(a - .50, s * (w - .02), 1.97), (a - .44, s * (w - .06), 1.36), (a + .01, s * (w - .09), 1.02)], .020, soft=.22))
            parts.append(box("LEG FOOT", "alu", (.014, .09, .11), (a - .006, s * (w - .09), 1.02), .003))
        if v.raft == "yes":
            parts += F.turned(K.raft((0, 0, 0), 90, 1.10, .27, h=.09), t=(a + .16, 0, z - .045))
    _gear_on(parts, lamps, moves, a + .92, z, w, .50)
    _roof_lamps(parts, lamps, moves, a - .60, b - .56, w, 2.05, .06)
    return Model(parts, (), lamps, moves, [((.2, s * (w + .035), .74), (0, s, 0), .8, .18) for s in (1, -1)])


def INDOORS(v):
    """[(x, y, z, watt)]: a lamp under her ceiling, for a picture at dusk."""
    return [(0.0, 0.0, 1.55, 22), (v.long * .28, 0.0, 1.55, 10)]


# --------------------------------------------------------------------------------------------- the daughter craft
D_WIDE, D_OVER, D_FLOOR, D_WELL, D_NOSE = 3.6, (.13, .21), .40, (-4.95, 2.30), 4.72
D_LINES = (
    H.Line(((-5.35, .0, -.78), (-2.0, .0, -.78), (1.2, .0, -.74), (3.2, .0, -.50), (4.4, .0, -.04), (4.95, .0, .43), (5.20, .0, .93)), 0, 4),
    H.Line(((-5.35, 1.28, -.17), (-2.0, 1.32, -.15), (1.2, 1.24, -.02), (3.2, .90, .26), (4.4, .47, .58), (4.95, .20, .82), (5.23, .0, 1.01)), 0, 1),
    H.Line(((-5.35, 1.35, -.16), (-2.0, 1.39, -.14), (1.2, 1.31, -.01), (3.2, .97, .27), (4.4, .54, .59), (4.95, .26, .83), (5.24, .0, 1.02)), 0, 2),
    H.Line(((-5.35, 1.52, .95), (-2.0, 1.58, .95), (1.2, 1.54, 1.0), (3.2, 1.31, 1.14), (4.4, .92, 1.28), (4.95, .56, 1.36), (5.30, .0, 1.40))),
)
D_RING = ((-5.38, 1.545, .82), (-2.0, 1.605, .82), (1.2, 1.565, .87), (3.2, 1.335, 1.01), (4.4, .945, 1.15), (4.97, .56, 1.23), (5.24, .25, 1.265), (5.31, 0, 1.27))


def _d_cut(f, M):
    """The cockpit aft as wide as she is; before it only what the cabin stands in, the side decks stay."""
    X, z = f.X, f.Z(D_FLOOR)
    return f.well(f.well(M, X(D_WELL[0]), X(-2.55), z), X(-2.6), X(D_WELL[1]), z, 1.12 * f.k, 9)


D_PLAN = Plan(D_LINES, .95, cut=_d_cut, fine=(22, 48), main=(-4.90, 2.28), floor=D_FLOOR, spots={"jet": ((-5.35, .58, -.22, .19, .15), (-5.35, -.58, -.22, .19, .15)), "engine": ((-5.33, .40, 1.02, .95, .9), (-5.33, -.40, 1.02, .95, .9))})


class Daughter(Tubed):
    """Her deck one can stand on is the cockpit; the cabin's hole is narrower than she is."""
    wall = .185

    def deck(self, x) -> float:
        return self.Z(D_FLOOR)


def _d_form(v):
    return Daughter(D_PLAN, v.length, v.beam, v.depth, v.draught, D_WIDE, D_OVER)


def _daughter(v):
    f = _d_form(v)
    k, X, z = f.k, f.X, f.deck(0)
    M = f.solid((v.pick(72, 40, 14), v.pick(170, 80, 24)))
    V, T = H.arrays(M)
    parts = skin(f, M, "tube", "tube", "grit", "tube", "grit")
    r = .195 * k
    h = Hose(f.ring(D_RING, by(170, 90, 27)), r)
    parts.append(_round(h, "COLLAR", "fender", by(26, 16, 7)))
    parts += spray_rails(f, f.stern + .02, 3.9, (.34, .62, .88), "tube", .06, .045)
    top, up = arched(f, X(D_WELL[1]) - .48, X(D_NOSE), .13, "tube", None, 4)
    parts += top
    if light():
        return Model(parts, (V, T))
    L = h.L
    for a in (18, -18):
        parts.append(h.ribbon("COLLAR RIB", "fender", .10, L - .10, a, [(-.01, -.034), (.026, -.020), (.026, .020), (-.01, .034)]))
    # the bow pushes against ladders: a thicker nose with ribs across it
    parts.append(h.patch("BOW NOSE", "rubber", L / 2 - 1.0 * k, L / 2 + 1.0 * k, -72, 82, .045))
    parts += [h.patch("BOW NOSE RIB", "rubber", q - .035, q + .035, -66, 76, .068, 2) for q in np.linspace(L / 2 - .86 * k, L / 2 + .86 * k, by(12, 9, 3))]
    parts += [h.skin("COLLAR JOINT", "black", q - .008, q + .008, 2, by(26, 16, 7), .003) for q in np.linspace(1.4, L - 1.4, 2 * int(L / 4))]
    parts += _bow_things(f, up, X(D_WELL[1]) + .22, .95)
    parts += _pulpit(f, up, X(2.75), X(4.35), .74, "railing")
    side = lambda x, zz, s: (x, s * (f.side(x, zz) + .004), zz)                                         # noqa: E731
    for s in (1, -1):
        for x0, x1 in ((-5.0, -4.2), (-1.0, .2), (2.2, 3.0)):
            x = np.linspace(X(x0), X(x1), by(10, 6, 2))
            zz = f.Z(.48)
            parts.append(_out(grid("TAPE", "reflex", E([[side(q, zz - .03, s), side(q, zz + .03, s)] for q in x]), len(x), 2, 60), (0, s, 0)))
        P = lambda a, b, s=s: (E(side(X(1.15) - s * a, f.Z(.36) + b, s)), E((0, s, 0)))                 # noqa: E731
        parts += lettered(v.name, .20 * k, P, "white")
        # where people are taken from the water: a lower rail with a net rolled up at the cockpit's side
        a, b = X(-4.35), X(-3.05)
        e = lambda q: f.side_wall(q) + .13                                                              # noqa: E731
        q = np.linspace(a, b, 5)
        parts += [tube("RESCUE NET", "orange", [(x, s * (e(x) + .02), f.top(x) + .075) for x in q], .062, by(12, 8, 5)), *[tube("NET STRAP", "black", [(x + d, s * (e(x) + .02), f.top(x) + .075) for d in (-.015, .015)], .066, by(12, 8, 5)) for x in q[1:4]]]
        P = [(X(-2.7), s * e(X(-2.7)), f.top(X(-2.7)) - .01), (X(-2.62), s * e(X(-2.62)), f.top(X(-2.62)) + .82), (X(2.5), s * e(X(2.5)) * .985, f.top(X(2.5)) + .82), (X(2.72), s * e(X(2.72)) * .97, f.top(X(2.72)) + .72)]
        mid = [(x, s * e(x) * .985, f.top(x) + .82) for x in np.linspace(X(-1.6), X(1.9), 6)]
        parts.append(tube("SIDE RAIL", "railing", F._soft([P[0], P[1], *mid, P[2], P[3]], .12), .018, by(9, 6, 4)))
        for x in np.linspace(X(-1.7), X(2.3), by(6, 6, 2) if f.length > 9 else 5):
            parts.append(cyl("SIDE RAIL POST", "railing", (x, s * e(x) * .985, f.top(x) - .01), (x, s * e(x) * .985, f.top(x) + .82), .014))
        parts.append(tube("SIDE RAIL", "railing", [(x, s * e(x) * .985, f.top(x) + .42) for x in np.linspace(X(-2.62), X(2.3), 8)], .011, by(8, 5, 4)))
        parts += F.cleat((X(-4.8), s * (f.side_wall(X(-4.8)) + .05), f.top(X(-4.8)) + .003))
        parts += grab_line(h, *sorted((h.L / 2 + s * q * h.L / 2 for q in (.30, .90))), 48, .80, .20, "orange", "rubber")
        parts += [cyl("DRAIN", "steel", (f.stern + .01, s * y * k, z + .03), (f.stern - .014, s * y * k, z + .03), .04) for y in (.86, 1.02)]
        parts += [box("STEP", "grit", (.34, .20, .02), (X(-2.80), s * (f.side_wall(X(-2.8)) - .10), z + .27), .006)]
        a = E([X(-5.12), s * .62 * k, f.Z(.95)])                                                        # what she hangs on aft
        parts += [slab("LIFTING PLATE", "steel", [(a[0] - .09, a[2]), (a[0] + .09, a[2]), (a[0] + .06, a[2] + .16), (a[0] - .06, a[2] + .16)], a[1] - .012, a[1] + .012, .003, .03), cyl("LIFTING PIN", "alu", a + [0, -.03, .11], a + [0, .03, .11], .028)]
    parts += [box("HATCH RIM", "alu", (1.24, 1.60 * k, .010), (X(-3.95), 0, z + .005), .003), box("HATCH", "grit", (1.18, 1.54 * k, .016), (X(-3.95), 0, z + .009), .003)] + [box("HATCH GRIP", "steel", (.12, .02, .02), (X(-3.95) + dx, dy * k, z + .02), .006) for dx in (-.45, .45) for dy in (.6, -.6)]
    a = E([X(4.05), 0, up(X(4.05), 0)])                                                                 # and forward
    parts += [slab("LIFTING PLATE", "steel", [(a[0] - .10, a[2] - .02), (a[0] + .10, a[2] - .02), (a[0] + .06, a[2] + .24), (a[0] - .06, a[2] + .24)], -.014, .014, .003, .03), cyl("LIFTING PIN", "alu", a + [0, -.035, .18], a + [0, .035, .18], .030)]
    a = E([X(-5.12), 0, f.Z(.95)])
    parts += [pipe("TOWING POST", "steel", [a + [0, -.22, 0], a + [0, -.22, .42], a + [0, .22, .42], a + [0, .22, 0]], .040, soft=.10), cyl("TOWING BITT", "steel", a + [-.03, 0, .42], a + [-.15, 0, .42], .040), box("STERN PAD", "grit", (.26, 2.3 * k, .006), a + [.16, 0, .003], .002)]
    if v.people != "none":
        for (x, y), turn, look in (((-3.35, .55), 70, 2), ((-4.35, -.50), 15, 4)):
            q = (X(x), y * k)
            if not any(b[0] < q[0] + .3 and b[1] > q[0] - .3 and b[2] < q[1] + .3 and b[3] > q[1] - .3 for b in v.busy):
                parts += crew((*q, z + .015), turn, "STANDING", look)
    return Model(parts, (V, T))


def _daughter_house(v):
    """A long cabin for a dozen people, the wheelhouse before it with a higher roof and glass all round."""
    L, w = v.long, v.wide / 2
    a, b = -L / 2, L / 2
    parts, moves, lamps = [], {}, []
    m = lambda *q: tuple(K.mirrored(list(q)))                                                           # noqa: E731
    e = b - 1.95                                                                                        # where the wheelhouse begins
    kw = dict(rim=.045, r=.085, stand=.028, mat="rubber")
    c = K.House([Ring(-.02, m((e + .3, w), (a, w))), Ring(.98, m((e + .3, w), (a, w))), Ring(1.78, m((e + .3, w - .10), (a + .10, w - .10)))], .08, .06)
    c.drop = .03
    n = max(2, int(round((e - a) / .92)))
    for i in (0, 2):
        g = c.wall(1, i)
        u0, u1 = (.36, g.w - .16) if i == 0 else (.16, g.w - .36)
        s = (u1 - u0 - .16 * (n - 1)) / n
        for q in range(n):
            c.pane(1, i, u0 + q * (s + .16), .13, u0 + q * (s + .16) + s, .62, bolts=True, **kw)
    q = K.face((a, w, -.02), (0, -1, 0), (0, 0, 1), 2 * w, 1.80)
    c.extra.append(H.prism([(a - .0, -.46), (a + .3, -.46), (a + .3, .46), (a - .0, .46)], .0, 1.84))
    c.leaf(q, None, w, .12, .68, 1.62, "door_cabin", title="Cabin door", window=(.56, .88))
    h = K.House([Ring(-.02, m((b, .66), (b - .34, w), (e, w))), Ring(1.06, m((b + .02, .70), (b - .36, w + .01), (e, w + .01))), Ring(2.02, m((b - .50, .62), (b - .80, w - .10), (e + .08, w - .10)))], .07, .06, bands={1: "frame"})
    h.drop = .03
    h.panes(1, 5, 2, .11, .90, .07, .08, **{**kw, "rim": .036})
    for i in (0, 4):
        h.panes(1, i, 1, .11, .90, .055, **{**kw, "rim": .036})
    for i in (1, 3):
        h.panes(1, i, 2, .11, .90, .09, .10, **{**kw, "rim": .036})
    if not light():
        for sgn in (1, -1):
            g = h.wall(1, 5)
            u = g.w * (.5 + sgn * .09)
            h.bits += wiper_on(g, (u, .055), (u + sgn * .22, .52))
        for i in (0, 2):
            g = c.wall(0, i)
            c.bits.append(tube("GRAB RAIL", "railing", F._soft([g.space(E([t, .90]), o) for t, o in ((.45, 0), (.45, .07), (g.w - .35, .07), (g.w - .35, 0))], .04), .015, by(8, 6, 4)))
    for q_ in (c, h):
        parts += q_.parts()
        moves.update(q_.moves)
    # the roofs: the low one rounded off, the high one a thick top that stands out
    crown = K.House([Ring(1.76, tuple(K.ring_out(c.rings[2].outline, .035))), Ring(1.80, tuple(K.ring_out(c.rings[2].outline, .035))), Ring(1.87, tuple(K.ring_out(c.rings[2].outline, -.12)))], .10)
    parts.append(part("ROOF", "house", *H.arrays(crown._solid()), 40))
    parts += hard_top(e - .16, b - .34, w + .03, 2.00, .09, .06, nose=.05)
    z, z2 = 1.87, 2.00 + .09 + .045
    if not light():
        parts += [part(nn, mm, *H.arrays(H.prism(H.inset(r_.outline, .13), z0, z0 + .03)), 30) for nn, mm, r_, z0 in (("CABIN FLOOR", "lining", h.rings[0], .02), ("CABIN CEILING", "ceiling", h.rings[2], 1.95), ("CABIN FLOOR", "lining", c.rings[0], .02), ("CABIN CEILING", "ceiling", c.rings[2], 1.70))]
        x = b - .48
        parts += [q for q in K.console(x + .20, 0, .10, 2 * w - .40, .56, 5, .86) if "WHEEL" not in q.name]
        helm = ((x - .47, 1.03), .50, 42)
        parts += _helm_wheel(helm[:2], helm[2])
        crewed = v.people != "none"
        _seats(parts, (x - .90,), (.50, -.50), .05, 2 if crewed else 0, 1, True, helm)
        _seats(parts, [e - .30 - .80 * i for i in range(n) if e - .30 - .80 * i > a + .45], (w - .32, -w + .32), .05, min(4, 2 * n) if crewed else 0, 3, False)
        parts += [_out(grid("ROOF GRIT", "grit", E([[(q0, y, z + .004) for y in (-w * .62, w * .62)] for q0 in (a + .45, e - .25)]), 2, 2, 30), (0, 0, 1))]
        for s in (1, -1):
            P = [(a + .28, s * (w - .26), z - .04), (a + .30, s * (w - .26), z + .12), (e - .30, s * (w - .26), z + .12), (e - .28, s * (w - .26), z - .04)]
            parts.append(pipe("ROOF RAIL", "railing", P, .016, soft=.05))
            P = [(e + .15, s * (w - .14), z2 - .06), (e + .22, s * (w - .14), z2 + .06), (b - 1.0, s * (w - .14), z2 + .06), (b - .93, s * (w - .14), z2 - .06)]
            parts.append(pipe("ROOF RAIL", "railing", P, .015, soft=.05))
        if v.raft == "yes":
            parts += F.turned(K.raft((0, 0, 0), 90, 1.22, .29, h=.09), t=(a + .98, 0, z))
        w_ = K.face((a - .002, w - .02, 0), (0, -1, 0), (0, 0, 1), .5, 1.7)
        parts += K.extinguisher(w_, .16, .62) if close() else []
        parts += F.lifebuoy((a - .06, -w + .36, 1.12), (-1, 0, 0), .27)
        parts.append(box("ROOF STEP", "alu", (.05, .30, .025), (a - .05, w - .30, .62), .006))
    _gear_on(parts, lamps, moves, e + .36, z2, w * .94, .52)
    _roof_lamps(parts, lamps, moves, e - .16, b - .34, w, 2.11, .05)
    return Model(parts, (), lamps, moves, [((a + (e - a) / 2, s * (w + .012), .74), (0, s, 0), .9, .16) for s in (1, -1)])


SHIPS = (9, 13)
RAFT = pick("raft", "Life raft on the roof", (("yes", "Yes"), ("no", "No", .5)), "House")


def _far_house(v, h0=1.95, back=.0):
    L, w = v.long, v.wide / 2
    return [box("HOUSE", "house", (L - .5, 2 * w - .1, h0), (-.25, 0, h0 / 2), 0), box("GLASS BAND", "frame", (L - .7, 2 * w + .02, .6), (-.2, 0, h0 - .5), 0)]


def _rooms(v, top, back):
    L, w = v.long, v.wide / 2
    a = -L / 2 + (.92 if back else L - 1.95 + .36)
    return ((-L / 2, L / 2, -w - .08, w + .08, 0, top), *(((-L / 2 - .62, -L / 2, -w - .05, w + .05, 1.02, top),) if back else ()), (-L / 2 - .16, -L / 2, -.6, .6, 0, 1.9),
            (-L / 2 - .12, -L / 2 + 1.75, -w, w, 1.6, 3.05), (a - .55, a + .35, -w, w, top, top + 2.75), (L / 2 - 1.1, L / 2 - .7, -.2, .5, top, top + .4))


MODULES = (
    Hull("rib_decked", "Rubber boat with a closed foredeck", _cabin_rib, form=_form, family="tube", ships=SHIPS, weight=0, asks=("length", "beam", "depth", "draught", "name", "port", "busy"), size=lambda v: (v.length, v.beam, v.depth),
         extent=lambda v: (lambda f: (f.stern - OVER[0] - .06, f.bow + OVER[1] + .02, f.whole / 2 + .02, f.top(f.bow) + .75, f.draught + .02))(_form(v)), distant=lambda v: _tube_far(v, _form(v), RING, .285, TUBES[v.tube][0]), fields=(TUBE, PEOPLE("Hull"))),
    House("rib_cabin_house", "Moulded cabin with a dark band of glass", _rib_cabin, ships=SHIPS, weight=0, share=0, places=("middle",), size=lambda v: (v.long, v.wide, 2.2), rooms=lambda v: _rooms(v, 2.2, True), roof=lambda v: (0.0, 0.0, 0.0, 2.2), eye=lambda v: (v.long / 2 - 1.4, 1.5),
          mass=lambda v: .28 * v.long + .1 * v.seats, high=lambda v: .95, distant=_far_house,
          fields=(Number("long", "Length", 2.6, 4.8, .05, "m", True, "House"), Number("wide", "Breadth", 1.6, 2.3, .02, "m", True, "House"), Number("seats", "Rows of seats", 1, 4, 1, "", True, "House"), RAFT, PEOPLE("House")),
          auto={"long": lambda f: .38 * f["length"] - .50, "wide": lambda f: 1.92 * f["beam"] / WIDE, "seats": lambda f: max(1, min(4, int((.38 * f["length"] - 2.35) / .82) + 1))}),
    Hull("daughter_hull", "Deep hull with a thick collar, a rescue place at each side", _daughter, form=_d_form, family="tube", ships=SHIPS, weight=0, asks=("length", "beam", "depth", "draught", "name", "port", "busy"), size=lambda v: (v.length, v.beam, v.depth),
         extent=lambda v: (lambda f: (f.stern - D_OVER[0] - .02, f.bow + D_OVER[1] + .10, f.whole / 2 + .05, f.top(f.bow) + .85, f.draught + .03))(_d_form(v)), distant=lambda v: _tube_far(v, _d_form(v), D_RING, .195, "fender"), fields=(PEOPLE("Hull"),)),
    House("daughter_cabin", "Long cabin with the wheelhouse before it", _daughter_house, ships=SHIPS, weight=0, share=0, places=("middle",), size=lambda v: (v.long, v.wide, 2.22), rooms=lambda v: _rooms(v, 2.25, False), roof=lambda v: (0.0, 0.0, 0.0, 2.2),
          eye=lambda v: (v.long / 2 - 1.35, 1.55), mass=lambda v: .36 * v.long, high=lambda v: .95, distant=_far_house,
          fields=(Number("long", "Length", 3.8, 6.4, .05, "m", True, "House"), Number("wide", "Breadth", 1.8, 2.4, .02, "m", True, "House"), RAFT, PEOPLE("House")), auto={"long": lambda f: .42 * f["length"] + .22, "wide": lambda f: 2.16 * f["beam"] / D_WIDE}),
)
