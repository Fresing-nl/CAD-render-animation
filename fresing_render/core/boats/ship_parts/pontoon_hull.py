"""A working pontoon's hull (task 0890e3): floats bolted together, an opening at the bow for what works through it, a slot for a spud, tyres along its sides, hatches, vents, rails round all of
its deck. Where the openings lie: ``ship_pontoon.Plan``."""
import math

import manifold3d as m3
import numpy as np

from .. import cutter_gear as G, fit as F, plain as PL, ship_kit as K, steel_house as S
from ..hull import arrays
from ..model import Model
from ..mooring import Lead
from ..ship_form import painted
from ..ship_frame import Hull, Number, form
from ..ship_pontoon import CARRY, Barge, real
from . import heavy_hull as H

E = np.array
RAIL = .16                                                              # its rail stands so far inside its edge


def _edges(f) -> list:
    """The edges of her deck as pieces (from, to, outwards), that of the opening at the bow too (round the spud's slot its carriage has a rail of its own)."""
    P = [E(p, float) for p in f.outline()]
    out = []
    for a, b in zip(P, P[1:] + P[:1]):
        d = (b - a) / np.linalg.norm(b - a)
        out.append((a, b, E([-d[1], d[0]])))                            # (the outline runs with the clock: outside is to its left)
    return out


def _runs(a, b, busy, z, wide=.10) -> list:
    """The parts of the line from a to b where nothing stands on or beside it."""
    L = float(np.linalg.norm(b - a))
    u = (b - a) / L
    runs = [(0.0, L)]
    for q in busy:
        if q[4] > z + 1.0 or q[5] < z + .06:
            continue
        lo, hi = 0.0, L
        for k in (0, 1):                                               # where the line crosses the box, a little larger
            p0, p1 = q[2 * k] - wide, q[2 * k + 1] + wide
            if abs(u[k]) < 1e-9:
                lo, hi = (lo, hi) if p0 < a[k] < p1 else (1.0, 0.0)
                if hi < lo:
                    break
            else:
                s = sorted(((p0 - a[k]) / u[k], (p1 - a[k]) / u[k]))
                lo, hi = max(lo, s[0]), min(hi, s[1])
        if hi > lo:
            runs = [w for r0, r1 in runs for w in ((r0, min(r1, lo)), (max(r0, hi), r1)) if w[1] - w[0] > .6]
    return [(a + u * r0, a + u * r1) for r0, r1 in runs]


def _rails(f, v, z) -> list:
    """Round every edge, a hand's breadth inside it, open where something stands."""
    out = []
    for a, b, n in _edges(f):
        u = (b - a) / np.linalg.norm(b - a)
        if np.linalg.norm(b - a) < 1.3:
            continue
        for p, q in _runs(a - n * RAIL + u * RAIL, b - n * RAIL - u * RAIL, v.busy, z):
            x = _gate_at(f, v)
            if abs(n[1]) > .9 and abs(a[1]) > f.beam / 2 - .01 and min(p[0], q[0]) + .5 < x < max(p[0], q[0]) - .5:
                g = u * GATE / 2 * np.sign(u[0])
                c = E([x, p[1]])
                lo, hi = (c - g, c + g) if u[0] > 0 else (c + g, c - g)
                out += G.rail([(*p, z), (*lo, z)]) + G.rail([(*hi, z), (*q, z)]) + _gate(c, n[1], f, z)
                continue
            out += G.rail([(*p, z), (*q, z)])
    return out


GATE = .84                                                              # how wide the opening in her rail is where one comes aboard


def _gate_at(f, v) -> float:
    """x of the place on each side where one steps aboard from a boat: clear of her name."""
    at, long = _name_at(f, v)
    return at - long / 2 - 1.3


def _gate(c, s, f, z) -> list:
    """An opening in the rail with two chains across it, a ladder that hangs down her side to below the water, two handholds, a life ring with its line on the rail beside it."""
    if K.light():
        return []
    x, y, h = float(c[0]), float(c[1]), GATE / 2
    out = [PL.tube("GATE CHAIN", "steel", [(x + t * h, y, z + e - .07 * (1 - t * t)) for t in np.linspace(-1, 1, 9)], .009, 5) for e in (.55, 1.03)]
    ye, low = s * (f.beam / 2 + .10), -.75
    out += [PL.tube("SIDE LADDER", "steel", [(x + e * .19, s * (f.beam / 2 - .16), z + .015), (x + e * .19, ye, z + .06), (x + e * .19, ye, low)], .018, 7) for e in (-1, 1)]
    out += [PL.tube("SIDE LADDER", "steel", [(x - .19, ye, q), (x + .19, ye, q)], .013, 6) for q in np.arange(low + .12, z - .05, .28)]
    out += [PL.slab("SIDE LADDER", "steel", x + e * .19 - .012, x + e * .19 + .012, *sorted((s * f.beam / 2, ye)), q - .02, q + .02, 0) for e in (-1, 1) for q in ((.35 * z, .02) if z > .7 else (.4 * z,))]
    return out + F.lifebuoy((x + h + .42, y + s * .02, z + .74), (0, s, 0), .24)


def _leads(f, v) -> list:
    """x of the bollards along each side with their chocks on the edge: near both ends, on a long one also in the middle."""
    a, b = f.stern + f.plan.step, f.bow
    want = [a + 1.5, b - 1.6] + ([(a + b) / 2] if b - a > 30 else [])
    out = []
    for x in want:
        for d in (0, .6, -.6, 1.2, -1.2, 1.8, -1.8, 2.6, -2.6, 3.4, -3.4, 4.4, -4.4):
            q = x + d
            if a + .8 < q < b - .7 and not any(k[0] - .75 < q < k[1] + .75 and max(abs(k[2]), abs(k[3])) > f.beam / 2 - 1.0 and k[4] < f.deck(0) + .8 for k in v.busy):
                out.append(q)
                break
    return out


def fairleads(v) -> list:
    f, z = form(v), form(v).deck(0)
    y = f.beam / 2
    return [Lead((x, y - .10, z + .24), (1.0, 0, 0), (0, 1.0, 0), .50, .26, tuple((x + g, y - .62, z, .46, .09) for g in (-.24, .24))) for x in _leads(f, v)]


def _bollards(f, v, z) -> list:
    out = []
    y = f.beam / 2
    for x in _leads(f, v):
        body = m3.CrossSection([[(-.44, 0), (.44, 0), (.36, .44), (-.36, .44)]]) - m3.CrossSection([[(-.25, .11), (.25, .11), (.25, .37), (-.25, .37)]])
        V, T = arrays(body.extrude(.13).rotate([90, 0, 0]).translate([x, y - .035, z]))
        out += [K.part("DECK CHOCK", "workgear", V, T, 40), PL.slab("BOLLARD FOOT", "black", x - .46, x + .46, y - .80, y - .44, z, z + .04, 0)]
        out += [PL.cyl("BOLLARD", "black", (x + g, y - .62, z), (x + g, y - .62, z + .46), .09, 14) for g in (-.24, .24)] + [PL.cyl("BOLLARD", "black", (x + g, y - .62, z + .42), (x + g, y - .62, z + .48), .125, 14) for g in (-.24, .24)]
    return F.both(out)


def _letters(z) -> float:
    return float(np.clip(.62 * z, .42, .72))


def _name_at(f, v) -> tuple:
    """x of her name on her side, and how long it is."""
    return .14 * f.length, F.strokes(v.name, _letters(f.deck(0)))[1]


def _tyres(f, v, z) -> list:
    """Tyres on chains along her sides: what comes alongside lies against them."""
    out, a, b = [], f.stern + f.plan.step + (1.2 * f.plan.k + .5 if f.plan.step else 0), f.bow
    r = float(np.clip(.34 * z + .18, .36, .62))
    y = f.beam / 2
    at, long = _name_at(f, v)
    xs, x, i = [], a + .9, 0
    while x < a + .70 * (b - a):                                        # by twos and threes, some way apart, on the sides' aft two thirds; one more at the bow's corner
        for _ in range((2, 3, 1, 2)[i % 4]):
            xs.append(x)
            x += 2.25 * r
        x += (2.6, 1.7, 3.4, 2.2)[i % 4] * r + .5
        i += 1
    for i, x in enumerate([x for x in xs if x < b - 2.5] + [b - 1.5]):
        if (abs(x - at) < long / 2 + r + .15 or abs(x - _gate_at(f, v)) < r + .42) and not K.light():
            continue                                                    # (none over her name)
        h = z - .22 - r * (.9 + .16 * ((i * 7) % 3 - 1))
        out += F.tyre((x, y + .13, h), (0, 1, 0), r, .25)
        if not PL.plain():
            out += [PL.tube("TYRE CHAIN", "rusty", [(x + g * .24, y - .02, z + .03), (x + g * .24, y + .05, z - .02), (x + g * .10, y + .12, h + r * .7)], .022, 5) for g in (-1, 1)]
    return F.both(out)


def _joints(f, v) -> list:
    """Where her floats are bolted together: a dark gap, a strap over it with its bolts, along her sides and across her deck."""
    p, z, out = f.plan, f.deck(0), []
    xs = [p.back - .02, *([f.stern + p.step + .02] if p.step else [])]
    n = max(1, round((p.back - f.stern - p.step) / 9.5))
    xs += list(np.linspace(f.stern + p.step, p.back, n + 1)[1:-1])
    at, wide = _name_at(f, v)
    for x in xs:
        if abs(x - at) < wide / 2 + .3:                                 # (her name stands on whole plates)
            x = at + math.copysign(wide / 2 + .35, x - at)
        for s in (-1, 1):
            y = s * f.beam / 2
            out.append(PL.slab("FLOAT JOINT", "dark", x - .025, x + .025, min(y, y + s * .006), max(y, y + s * .006), -f.draught + .1, z - .02, 0))
            if PL.plain():
                continue
            out += [PL.slab("JOINT STRAP", "topside", x - .26, x + .26, min(y - s * .01, y + s * .035), max(y - s * .01, y + s * .035), h - .10, h + .10, .01) for h in ((z - .30,) if z < 1.0 else (z - .34, .45))]
            out += [PL.cyl("JOINT BOLT", "steel", (x + g, y, h), (x + g, y + s * .06, h), .028, 6) for g in (-.17, .17) for h in ((z - .30,) if z < 1.0 else (z - .34, .45))]
    return out


def _deck(f, v, z, many) -> list:
    """Manholes on their coamings, vents, a line of pipes, lashing eyes: where nothing else stands."""
    out, p = [], f.plan
    b = f.beam / 2

    def free(x, y, r):
        return not any(q[0] - r < x < q[1] + r and q[2] - r < y < q[3] + r and q[4] < z + 1.0 for q in v.busy) and abs(y) < f.edge(x) - .35
    step = max(3.0, .085 * f.length)
    xs = np.arange(f.stern + 1.4, f.bow - 1.0, step)
    for i, x in enumerate(xs):
        for s in (-1, 1):
            y = s * (b - .5 * min(1.9, p.arm))
            if free(x, y, .46):
                out += F.hatch((x, y, z), .56, .56, "workgear" if (i + (s > 0)) % 4 == 0 else "gear")
            if i % 2 == (s > 0) and free(x + .5 * step, s * (b - .52), .3):
                out += F.vent((x + .5 * step, s * (b - .52), z), .62, .06, 90 * s, "casing")
    if not PL.plain():
        out += [q for x in np.arange(f.stern + .7, f.bow, 2.6) for s in (-1, 1) if free(x, s * (b - .36), .15) for q in (PL.cyl("LASHING EYE", "gear", (x, s * (b - .36), z), (x, s * (b - .36), z + .03), .09, 8),)]
    return out


def _signs(f, v, whole, z) -> list:
    if K.light():
        return []
    out, tree, T = [], F.tree_of(*whole), f.draught
    h = _letters(z)
    for s in (1, -1):
        out += H._name(v.name, [(h * g, F.on_side(tree, x, .52 * z - .5 * h * g, s)) for g in (1, .85, .7) for x in (.14 * f.length, .11 * f.length)], lay=H.word)
        for x in (f.bow - .7, f.stern + f.plan.step + .7):
            out += H.metres(tree, lambda q, x=x: x, -T + .6, z - .12, s, .17, T)
        out += H.decal(F.on_side(tree, .02 * f.length, .02, s), (m3.CrossSection.circle(.15, 28) - m3.CrossSection.circle(.12, 28)) + H._box2(-.25, -.015, .25, .015), name="LOAD LINE")
    y = p_y = f.plan.pipe_at[0]                                          # on her stern beside the pipe; where that goes over the middle of it there is no room for a name
    if y:
        lo, hi = p_y + f.plan.pipe * 1.5, f.plan.narrow
        out += H._name(v.name, [(.8 * h * g, F.on_stern(tree, (lo + hi) / 2, .36 * z)) for g in (1.0, .8, .6) if F.strokes(v.name, .8 * h * g)[1] < hi - lo - .5], lay=H.word)
    return out


def _make(v):
    f = form(v)
    z = f.deck(0)
    M = f.solid(())
    whole = arrays(M)
    for b in v.holes:
        M = M - m3.Manifold.cube([b[1] - b[0], b[3] - b[2], b[5] - b[4]]).translate([b[0], b[2], b[4]])
    parts, many = [], []
    line = .10 + .02 * f.depth

    def keys(c, n, K_):
        K_[(np.abs(c[:, 2] - line) < 1e-4) & (np.abs(n[:, 2]) > .999)] = "cut"
        K_[K_ == "house"] = "hull"
        K_[K_ == "deck"] = "laydeck"
    hi, lo = M.split_by_plane([0, 0, 1], line)
    for m, tone in ((lo, "belly"), (hi, "topside")):
        for p in painted(f, m, 28.0, keys):
            if p.mat != "cut":
                p.mat = tone if p.mat == "hull" else p.mat
                parts.append(p)
    # a heavy bar round the edge of her deck
    if not K.light():
        for a, b, n in _edges(f)[:11]:
            if n[0] > .5 and abs(a[1]) <= f.plan.gap + .01 and abs(b[1]) <= f.plan.gap + .01:
                continue
            q = a + n * .02, b + n * .02
            parts.append(PL.tube("DECK EDGE BAR", "topside", [(*q[0], z - .10), (*q[1], z - .10)], .075, 8))
        parts += _joints(f, v) + _tyres(f, v, z) + _bollards(f, v, z) + _deck(f, v, z, many) + _signs(f, v, whole, z)
    parts += _rails(f, v, z)
    lamps = [F.nav(parts, "stern", "stern", (f.stern + .10, f.plan.narrow - .5, z + 1.28), (-1, 0, 0), d=.13, h=.17)]
    parts.append(PL.tube("LAMP POST", "workgear", [(f.stern + .16, f.plan.narrow - .5, z), (f.stern + .16, f.plan.narrow - .5, z + 1.2)], .035, 6))
    logo = [((-.12 * f.length, s * f.beam / 2, .5 * z), (0, s, 0), .10 * f.length, .6 * z) for s in (1, -1)]
    return PL.trimmed(Model(S._joined(parts), whole, lamps, {}, logo, (), K.gather(many)))


def _carry(f) -> float:
    return real(max(f["length"], 33), 6) if f["length"] >= CARRY else 0.0


MODULE = Hull("pontoon", "Pontoon with an opening at the bow", _make, fairleads=fairleads, family="barge", weight=.0, gives=("cuts",), form=lambda v: Barge(v.length, v.beam, v.depth, v.draught, v.dig, v.stroke), ships=(14, 75),
              size=lambda v: (v.length, v.beam, v.depth), fields=(Number("dig", "Digs at most, below the water", 6, 32, .5, "m", True, "Hull"), Number("stroke", "Spud carriage moves (0 = spuds behind the stern)", 0, 9, .25, "m", True, "Hull")),
              auto={"dig": lambda f: round(2 * real(f["length"], 1)) / 2, "stroke": lambda f: round(4 * _carry(f)) / 4})
