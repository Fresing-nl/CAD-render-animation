"""What people see from close by on a work ship (task 0890e1; no Blender): a lifeboat with everything on it, its davits with falls and winch, the inside of a
bridge, a crane's cab, sheaves, hook blocks, ropes that hang, a beam with its flanges, people. Metres; what is drawn for the port side is mirrored by who asks.

Normal is drawn plainly by the same calls (``plain.py``); at Light only what makes the outline.
"""
from __future__ import annotations

import math

import manifold3d as m3
import numpy as np

from ..vehicles import kit
from ..vehicles.kit import Part, join, part, revolve
from . import fit as F, plain as PL, ship_kit as K
from .cabin import ccw
from .hull import arrays
from .model import Move

E = np.array


def merged(parts) -> list:
    """Pieces of one material on one node as one part."""
    out = {}
    for p in parts:
        out.setdefault((p.name, p.mat, p.node, p.lamp), []).append(p)
    return [join(ps) if len(ps) > 1 else ps[0] for ps in out.values()]


def lofted(name, mat, rings, angle=40, node="body", closed=True) -> Part:
    """A skin over rings of equally many points, its ends shut."""
    R = [E(q, float) for q in rings]
    n, m = len(R[0]), len(R)
    V, i = np.concatenate(R), np.arange(n)
    j = (i + 1) % n
    T = [x for k in range(m - 1) for x in (np.stack([k * n + i, k * n + j, (k + 1) * n + j], 1), np.stack([k * n + i, (k + 1) * n + j, (k + 1) * n + i], 1))]
    if closed:
        e = (m - 1) * n
        T += [np.stack([np.zeros(n - 2, int), j[1:-1], i[1:-1]], 1), np.stack([np.full(n - 2, e), e + i[1:-1], e + j[1:-1]], 1)]
    return F.outward(part(name, mat, V, np.concatenate(T), angle, node))


def beam(name, mat, a, b, w0, h0, w1=None, h1=None, node="body"):
    """A box beam from a to b, any way it runs: ``w`` = its breadth, level; ``h`` = its depth across that; its long edges cut off a little."""
    a, b = E(a, float), E(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    s = np.cross([0, 0, 1.0], d) if abs(d[2]) < .96 else np.cross(d, [1.0, 0, 0])
    s /= np.linalg.norm(s)
    v = np.cross(d, s)

    def sec(w, h):
        c = 0 if K.light() else .12 * min(w, h)
        P = [(-w / 2 + c, -h / 2), (w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c), (w / 2 - c, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c)]
        return P if c else [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    return lofted(name, mat, [[p + s * x + v * z for x, z in sec(w, h)] for p, w, h in ((a, w0, h0), (b, w1 or w0, h1 or h0))], 25, node)


def rope(name, a, b, r=.03, sag=0.0, node="body", mat="rope", n=12) -> Part:
    """A line from a to b that hangs ``sag`` metres low in its middle."""
    a, b = E(a, float), E(b, float)
    if sag <= 0 or K.light():
        return PL.tube(name, mat, [a, b], r, 6, node)
    t = np.linspace(0, 1, 7 if PL.plain() else n)[:, None]
    return PL.tube(name, mat, a + (b - a) * t - E([0, 0, 1.0]) * 4 * sag * t * (1 - t), r, 6, node)


def railing(path, h=1.1, step=1.5, node="body", mat="rail", rows=(.55, 1.0), foot=True) -> list:
    """A rail that moves with what it stands on (a unit cannot): posts, hand rail, knee rail, foot plate."""
    if K.light():
        return []
    P = [E(p, float) for p in path]
    e = 4 if PL.plain() else 5
    out = [K.tube("RAILING", mat, [p + E([0, 0, h * q]) for p in P], .024, e, node) for q in rows]
    Q, _ = F.along(P, step * (2 if PL.plain() else 1))
    out += [K.tube("RAILING", mat, [q, q + E([0, 0, h])], .024, 4, node, caps=False) for q in Q]
    if foot and not PL.plain():
        out += [K.tube("RAILING", mat, [p + E([0, 0, .08]) for p in P], .05, 4, node)]
    return [join(out)]


def cage_ladder(foot, top, out, node="body", mat="rail") -> list:
    """A ladder from foot to top with its hoops; ``out`` = the way one falls (a unit vector)."""
    if K.light():
        return []
    a, b, o = E(foot, float), E(top, float), E(out, float)
    d = (b - a) / np.linalg.norm(b - a)
    s = np.cross(d, o)
    L = float(np.linalg.norm(b - a))
    parts = [K.tube("LADDER", mat, [a + s * q, b + s * q], .028, 4, node) for q in (-.22, .22)]
    parts += [K.tube("LADDER", mat, [a + d * z - s * .22, a + d * z + s * .22], .014, 3, node, caps=False) for z in np.arange(.3, L, .9 if PL.plain() else .30)]
    ring = [s * (.36 * math.sin(q)) + o * (.36 - .36 * math.cos(q) + .02) for q in np.linspace(.6, 2 * math.pi - .6, 5 if PL.plain() else 8)]
    zs = np.arange(2.4, L, 2.0 if PL.plain() else 1.0)
    parts += [K.tube("LADDER CAGE", mat, [a + d * z + q for q in ring], .018, 3, node, caps=False) for z in zs]
    if len(zs) > 1:
        parts += [K.tube("LADDER CAGE", mat, [a + d * zs[0] + q, a + d * zs[-1] + q], .014, 3, node, caps=False) for q in ring[1:-1:2]]
    return merged(parts)


def sheave(name, at, axis, r, w=.12, node="body", mat="gear") -> Part:
    """A wheel with its groove, turning about ``axis``."""
    n = 8 if K.light() else 14 if PL.plain() else 28
    prof = [(0, -w / 2), (r, -w / 2), (r * .90, 0), (r, w / 2), (0, w / 2)] if not K.light() else [(0, -w / 2), (r, -w / 2), (r, w / 2), (0, w / 2)]
    p = F.outward(revolve(name, mat, prof, n, "z", 40, node))
    z = E(axis, float) / np.linalg.norm(axis)
    x = np.cross([0, 0, 1.0], z) if abs(z[2]) < .9 else np.cross([1.0, 0, 0], z)
    x /= np.linalg.norm(x)
    return p.moved(np.stack([x, np.cross(z, x), z], 1), at)


def lattice(name, mat, a, b, w0, w1, bays, r=.12, node="body", up=(0, 0, 1), rung=True) -> list:
    """A lattice beam of tubes: four chords and in each side a zigzag with rungs; ``w0`` / ``w1`` = (broad, high) at its ends. ``mat`` may be two colours in turn."""
    a, b = E(a, float), E(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    s = np.cross(E(up, float), d)
    s /= np.linalg.norm(s)
    v = np.cross(d, s)
    tones = (mat,) if isinstance(mat, str) else tuple(mat)
    bays = max(1, int(bays))
    if K.light():
        bays = max(2, bays // 4)
    t = np.linspace(0, 1, bays + 1)

    def at(q, i, k):
        w, h = (w0[j] * (1 - q) + w1[j] * q for j in (0, 1))
        return a + (b - a) * q + s * i * w / 2 + v * k * h / 2
    out = []
    long = max(1, int(round(bays / max(1, len(tones))))) if len(tones) > 1 else bays
    c, e = (5, 4) if K.light() else (6, 4) if PL.plain() else (12, 6)
    for k0 in range(0, bays, long):
        k1, tone = min(bays, k0 + long), tones[(k0 // long) % len(tones)]
        out += [K.tube(name, tone, [at(t[k0], i, k), at(t[k1], i, k)], r, c, node) for i in (-1, 1) for k in (-1, 1)]
        for j in range(k0, k1):
            p, q, f = t[j], t[j + 1], 1 if j % 2 else -1
            for i in (-1, 1):
                out.append(K.tube(name, tone, [at(p, i, -f), at(q, i, f)], r * .52, e, node))
                out.append(K.tube(name, tone, [at(p, -f, i), at(q, f, i)], r * .52, e, node))
            if rung and not K.light() and not PL.plain():
                for A, B in (((-1, -1), (-1, 1)), ((1, -1), (1, 1)), ((-1, -1), (1, -1)), ((-1, 1), (1, 1))):
                    out.append(K.tube(name, tone, [at(q, *A), at(q, *B)], r * .42, e, node))
    return [join(ps) for ps in _by_tone(out)]


def _by_tone(parts):
    out = {}
    for p in parts:
        out.setdefault((p.name, p.mat, p.node), []).append(p)
    return out.values()


# ------------------------------------------------------------------------------------------------- a hook on its block
def hook_block(at, k=1.0, falls=4, node="body", tone="yellow") -> list:
    """Cheeks with sheaves between them, a pin, a ramshorn hook; ``at`` = the middle of the sheaves. 3.4 m high at k = 1."""
    at = E(at, float)
    n = max(1, falls // 2)
    w = (.34 * n + .16) * k
    side = [(-.80, .15), (-.55, .75), (.55, .75), (.80, .15), (.50, -1.05), (-.50, -1.05)]
    out = []
    for q in ([-w / 2, w / 2] if n < 3 else [-w / 2, 0, w / 2]):
        p = K.side("HOOK BLOCK", tone, [(x * k, z * k) for x, z in side], q - .05 * k, q + .05 * k, node)
        p.V = p.V + at
        out.append(p)
    out += [sheave("HOOK SHEAVE", at + [0, (j - (n - 1) / 2) * .34 * k, 0], (0, 1, 0), .60 * k, .20 * k, node) for j in range(n)]
    out += [PL.cyl("HOOK PIN", "steel", at - [0, w / 2 + .09 * k, 0], at + [0, w / 2 + .09 * k, 0], .13 * k, 14, node), PL.rbox("HOOK CROSSHEAD", "gear", (.62 * k, w + .16 * k, .42 * k), at - [0, 0, 1.02 * k], .05 * k, 1, node)]
    s = at - [0, 0, 1.2 * k]
    out.append(PL.cyl("HOOK SHANK", "gear", s, s - [0, 0, .62 * k], .19 * k, 14, node))
    c = s - E([0, 0, .62 * k])
    for q in (-1, 1):                                                   # its two horns
        P = [(0, .06), (.05, -.30), (.24, -.62), (.52, -.78), (.80, -.62), (.90, -.32), (.80, -.06)]
        r = E([.20, .22, .22, .20, .16, .11, .05]) * k
        Q = [c + E([q * x * k, 0, z * k]) for x, z in P]
        if K.light():
            Q, r = Q[::3], r[::3]
        out.append(K.tube("HOOK", "gear", Q, r, 5 if K.light() else 7 if PL.plain() else 12, node))
    return out


def falls(top, block, n=4, wide=1.0, r=.035, node="body", mat="steel") -> list:
    """The ropes between the sheaves above and the block below: ``n`` of them, side by side in pairs. Both ends = the middle of the sheaves."""
    top, block = E(top, float), E(block, float)
    out = []
    m = max(1, n // 2)
    for j in range(m):
        y = (j - (m - 1) / 2) * wide / max(1, m)
        for q in (-1, 1):
            out.append(PL.tube("HOIST ROPE", mat, [top + E([q * .55 * wide / m if m < 2 else q * .42 * wide / m * 1.6, y, 0]), block + E([q * .55 * wide / m if m < 2 else q * .42 * wide / m * 1.6, y, 0])], r, 5, node))
    return [join(out)] if not K.light() else [PL.tube("HOIST ROPE", mat, [top, block], r * 2.5, 4, node)]


# ------------------------------------------------------------------------------------------------- where the crane's driver sits
def crane_cab(at, turn=0.0, node="body", tone="crane") -> list:
    """A cab that looks to +x: panes in frames all round and in its floor, a seat with its levers, a lamp, a wiper, a rail round its roof. 2.5 x 1.9 x 2.7 m; ``at`` = its floor."""
    l, w, h, o = 1.25, .95, 2.6, []
    if K.light():
        o = [K.slab("CRANE CAB", tone, -l, l, -w, w, 0, .9, 0), K.slab("CRANE CAB GLASS", "glass", -l, l, -w, w, .9, 2.2, 0), K.slab("CRANE CAB", tone, -l, l, -w, w, 2.2, h, 0)]
        return F.turned(o, z=turn, t=at, node=node)
    front = lambda z: l + .22 - .22 * abs(z - 1.4) / 1.2                 # noqa: E731  (the front bulges a little)
    side = [(-l, 0), (l - .1, 0), (front(.5), .5), (front(1.4), 1.4), (front(2.3), 2.3), (l - .05, h), (-l, h)]
    body = m3.CrossSection([ccw(side)]).extrude(2 * w).rotate([90, 0, 0]).translate([0, w, 0])
    inner = m3.CrossSection([ccw([(x * .96 - .0, .06 + z * .96) for x, z in side])]).extrude(2 * w - .12).rotate([90, 0, 0]).translate([0, w - .06, 0])
    cuts = [m3.Manifold.cube([1.35, 4, 1.35]).translate([-.30, -2, .82]), m3.Manifold.cube([.75, 4, 1.15]).translate([-1.12, -2, 1.02]), m3.Manifold.cube([1.2, 2 * w - .22, .78]).translate([.7, -w + .11, .12]),
            m3.Manifold.cube([1.2, 2 * w - .22, 1.30]).translate([.7, -w + .11, 1.0]), m3.Manifold.cube([.8, 1.2, 1.1]).translate([-1.7, -.6, 1.05]), m3.Manifold.cube([.75, 1.3, .5]).translate([.35, -.65, -.2])]
    V, T = arrays((body - inner) - m3.Manifold.batch_boolean(cuts, m3.OpType.Add))
    o.append(part("CRANE CAB", tone, V, T, 30))
    pane = m3.CrossSection([ccw([(x * .985, .03 + z * .98) for x, z in side])]).extrude(2 * w - .05).rotate([90, 0, 0]).translate([0, w - .025, 0]) - m3.CrossSection([ccw([(x * .975, .05 + z * .97) for x, z in side])]).extrude(2 * w - .09).rotate([90, 0, 0]).translate([0, w - .045, 0])
    V, T = arrays(pane)
    o.append(part("CRANE CAB GLASS", "glass", V, T, 30))
    o += [PL.rbox("CRANE SEAT", "seat", (.52, .52, .14), (-.15, 0, .72), .05, 2), PL.rbox("CRANE SEAT", "seat", (.13, .50, .72), (-.44, 0, 1.10), .05, 2), PL.cyl("CRANE SEAT FOOT", "gear", (-.15, 0, .08), (-.15, 0, .66), .10, 10),
          PL.rbox("CRANE SCREEN", "screen", (.04, .42, .30), (.86, -.58, 1.30), .01, 1), PL.slab("CRANE CAB ROOF", tone, -l - .06, l + .02, -w - .06, w + .06, h, h + .05, .01)]
    o += [PL.rbox("CRANE LEVERS", "dark", (.42, .18, .55), (.02, s * .42, .62), .03, 1) for s in (-1, 1)] + [PL.tube("CRANE LEVER", "steel", [(.14, s * .42, .88), (.18, s * .42, 1.06)], .018, 5) for s in (-1, 1)]
    o += person((-.12, 0, .08), 0, "crew", sits=True)
    o += [PL.tube("CRANE WIPER", "black", [(front(1.1) + .02, .1, 1.05), (front(1.7) + .02, .42, 1.75)], .015, 4), PL.tube("CRANE CAB RAIL", "rail", [(-l, -w, h), (-l, -w, h + .9), (l - .2, -w, h + .9), (l - .2, w, h + .9), (-l, w, h + .9), (-l, w, h)], .02, 5)]
    o += [PL.rbox("CRANE CAB LAMP", "white", (.12, .26, .18), (l - .1, s * .7, h + .16), .02, 1) for s in (-1, 1)] + [PL.rbox("CRANE CAB COOLER", "white", (.8, .7, .32), (-.7, 0, h + .22), .04, 1)]
    return F.turned(o, z=turn, t=at, node=node)


# ------------------------------------------------------------------------------------------------- people
def person(at, turn=0.0, what="crew", sits=False, node="body") -> list:
    """Somebody 1.78 m tall: for behind a pane or far below on deck. ``crew`` = dark jersey, ``deck`` = orange suit and helmet, ``mate`` = white shirt."""
    if K.light():
        return []
    top, low = {"crew": ("canvas", "dark"), "deck": ("orange", "orange"), "mate": ("white", "canvas")}[what]
    n = 7 if PL.plain() else 10
    t = lambda name, mat, P, r: K.tube(name, mat, P, r, n)               # noqa: E731
    hip = .56 if sits else .92
    o = []
    for s in (-1, 1):
        if sits:
            o += [t("PERSON", low, [(0, s * .10, hip + .02), (.42, s * .12, hip + .04), (.46, s * .12, .08)], [.085, .07, .05]), t("PERSON", "dark", [(.44, s * .12, .05), (.60, s * .13, .04)], [.05, .04])]
        else:
            o += [t("PERSON", low, [(0, s * .10, hip), (.02, s * .11, .48), (-.01, s * .12, .08)], [.09, .072, .055]), t("PERSON", "dark", [(-.05, s * .12, .045), (.16, s * .14, .04)], [.05, .042])]
        reach = [(0, s * .20, hip + .50), (.08, s * .27, hip + .26), (.36, s * .17, hip + .24)] if sits or what == "mate" else [(0, s * .20, hip + .50), (.0, s * .27, hip + .24), (.12, s * .25, hip - .02)]
        o += [t("PERSON", top, reach, [.065, .052, .040]), t("PERSON HAND", "skin", [E(reach[-1]), E(reach[-1]) + (E(reach[-1]) - E(reach[-2])) * .32], [.040, .030])]
    o += [t("PERSON", top, [(0, 0, hip - .02), (0, 0, hip + .24), (.01, 0, hip + .46), (0, 0, hip + .57)], [.145, .150, .165, .07]), t("PERSON HAND", "skin", [(0, 0, hip + .55), (.01, 0, hip + .66)], .055)]
    c = E([.02, 0, hip + .75])
    z = np.linspace(-1, 1, 7)
    head = [(0, -.115), *[(.082 * math.sqrt(max(0, 1 - q * q)) + .001, .115 * q) for q in z[1:-1]], (0, .115)]
    h = revolve("PERSON HAND", "skin", head, n, "z", 60)
    h.V = h.V + c
    o.append(F.outward(h))
    cap = revolve("PERSON HAT", "white" if what == "deck" else "timber", [(0, .02), (.10, .02), (.092, .08), (.05, .135), (0, .145)], n, "z", 60)
    cap.V = cap.V + c - E([.012 if what != "deck" else 0, 0, 0])
    o.append(F.outward(cap))
    return merged(F.turned(o, z=turn, t=at, node=node))


# ------------------------------------------------------------------------------------------------- the lifeboat
def lifeboat(l=8.5, node="lifeboat", tone="orange") -> list:
    """A closed boat, bow to +x, the middle of its gunwale at the origin: hull and canopy, a steering place with panes all round, hatches, rails, lines, skates, hooks, keel, rudder, propeller."""
    w, d, h = .155 * l, .165 * l, .155 * l                             # half its breadth, its depth, the canopy's height
    m = 7 if K.light() else 11 if PL.plain() else 25
    ts = np.linspace(0, 1, m)
    broad = lambda t: max(.035 if t > .5 else .10, 1 - abs(2 * t - 1.04) ** (2.6 if t > .5 else 4.2)) ** .62           # noqa: E731
    keel = lambda t: -d * (1 - .62 * max(0, 2 * t - 1) ** 3 - .22 * max(0, 1 - 2 * t) ** 3)        # noqa: E731
    sheer = lambda t: .055 * l * max(0, 2 * t - 1) ** 2.4                                          # noqa: E731
    x = lambda t: (t - .5) * l                                                                     # noqa: E731

    def low(t):
        b, z, g = w * broad(t), keel(t), sheer(t)
        P = [(.02, z), (.55 * b, z * .80), (.86 * b, z * .42), (.97 * b, z * .12), (b, g)]
        return [(x(t), y, q) for y, q in P] + [(x(t), -y, q) for y, q in P[::-1]]

    def high(t):
        b, g, e = w * broad(t), sheer(t), h * (.42 + .58 * min(1, 1.7 * broad(t) - .55 if broad(t) > .56 else .3))
        P = [(.95 * b, g - .01), (.93 * b, g + .22 * e), (.76 * b, g + .74 * e), (.44 * b, g + .97 * e), (.02, g + 1.03 * e)]
        return [(x(t), y, q) for y, q in P] + [(x(t), -y, q) for y, q in P[::-1]]
    out = [lofted("LIFEBOAT", tone, [low(t) for t in ts], 34), lofted("LIFEBOAT CANOPY", tone, [high(t) for t in ts], 34)]
    out.append(PL.slab("LIFEBOAT CONNING", tone, -.36 * l, -.19 * l, -.50 * w, .50 * w, .75 * h, 1.62 * h, .05, seg=2))
    if K.light():
        return [p.moved(node=node) for p in out]
    side = lambda t, z: (w * broad(t) * (.95 - .02 * z / .22 if z < .22 else .93 - .17 * (z - .22) / .52))      # noqa: E731  (half breadth of the canopy at a share z of its height)
    zc = 1.33 * h
    out += [PL.slab("LIFEBOAT PANE", "glass", -.195 * l, -.187 * l, y - .20 * w, y + .20 * w, zc - .17 * h, zc + .17 * h, .02) for y in (-.24 * w, .24 * w)] + [PL.slab("LIFEBOAT PANE", "glass", -.363 * l, -.355 * l, -.22 * w, .22 * w, zc - .15 * h, zc + .15 * h, .02)]
    out += [PL.slab("LIFEBOAT PANE", "glass", (q - .028) * l, (q + .028) * l, *sorted((s * .495 * w, s * .515 * w)), zc - .16 * h, zc + .16 * h, .02) for q in (-.315, -.235) for s in (-1, 1)]
    gun = [(x(t), w * broad(t) * 1.005, sheer(t)) for t in np.linspace(.02, .985, 12 if PL.plain() else 30)]
    out += F.both([PL.tube("LIFEBOAT FENDER", "rubber", gun, .020 * l * .55, 8)])
    for s in (-1, 1):
        for t, hw in ((.44, .055), (.66, .050)):                       # side hatches with their hinges and handles
            b = side(t, .5)
            P = [side(t, .24) + .012, side(t, .72) + .012]
            V = E([[x(t) + a * hw * l, s * (q + g), sheer(t) + z * h] for g in (0, .035) for a, q, z in ((-1, P[0], .24), (1, P[0], .24), (1, P[1], .72), (-1, P[1], .72))])
            T = E([(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2), (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0)])
            out.append(F.outward(part("LIFEBOAT HATCH", tone, V, T, 20)))
            out.append(PL.tube("LIFEBOAT HANDLE", "steel", [(x(t) + .6 * hw * l, s * (b + .05), sheer(t) + .42 * h), (x(t) + .6 * hw * l, s * (b + .07), sheer(t) + .56 * h)], .014, 5))
        for t in (.22, .32, .55, .76):                                 # round panes
            b = side(t, .50)
            n = E([0, s * .94, .34])
            c = E([x(t), s * (b + .012), sheer(t) + .50 * h])
            out += [PL.cyl("LIFEBOAT PANE RIM", "black", c - n * .02, c + n * .012, .125, 16), PL.cyl("LIFEBOAT PANE", "glass", c, c + n * .018, .095, 16)]
        for t in (.12, .38, .50, .60, .84):                            # reflecting tape
            b = w * broad(t)
            zt = .20 * keel(t)
            out.append(PL.slab("LIFEBOAT TAPE", "white", x(t) - .15, x(t) + .15, *sorted((s * (b * .955), s * (b * .955 + .02))), zt - .10, zt - .02, 0))
        loop = []                                                      # a grab line in bights round the gunwale
        for i, t in enumerate(np.linspace(.08, .94, 25 if not PL.plain() else 13)):
            loop.append((x(t), s * (w * broad(t) * 1.03 + .03), sheer(t) - (.05 if i % 2 == 0 else .24)))
        out.append(PL.tube("LIFEBOAT LINE", "white", loop, .014, 5))
        rail = [(x(t), s * w * broad(t) * .52, sheer(t) + 1.10 * h * (.42 + .58 * min(1, 1.7 * broad(t) - .55))) for t in np.linspace(.40, .84, 6)]
        out += [PL.tube("LIFEBOAT RAIL", "steel", rail, .016, 5)] + [PL.tube("LIFEBOAT RAIL", "steel", [q, (q[0], q[1], q[2] - .16 * h)], .013, 4) for q in rail]
    for t in (.14, .87):                                               # hooks under their hoods
        z0 = sheer(t) + h * (.42 + .58 * min(1, 1.7 * broad(t) - .55 if broad(t) > .56 else .3))
        out += [PL.slab("LIFEBOAT HOOK POST", "gear", x(t) - .10, x(t) + .10, -.09, .09, z0 - .25, z0 + .20, .02), PL.tube("LIFEBOAT HOOK", "steel", [(x(t) + .10 * math.cos(q), 0, z0 + .30 + .10 * math.sin(q)) for q in np.linspace(-1.4, 3.4, 9)], .028, 7)]
    out += [PL.slab("LIFEBOAT HATCH", tone, (q - .045) * l, (q + .045) * l, -.24 * w, .24 * w, z0 * 0 + 1.00 * h, 1.09 * h, .03) for q in (.10,)] + [PL.slab("LIFEBOAT HATCH", tone, -.305 * l, -.245 * l, -.24 * w, .24 * w, 1.62 * h, 1.68 * h, .02)]
    out += [PL.tube("LIFEBOAT RAIL", "steel", [(-.20 * l, s * .40 * w, 1.62 * h), (-.20 * l, s * .40 * w, 1.80 * h), (-.35 * l, s * .40 * w, 1.80 * h), (-.35 * l, s * .40 * w, 1.62 * h)], .014, 5) for s in (-1, 1)]
    out += [PL.tube("LIFEBOAT AERIAL", "white", [(-.34 * l, -.3 * w, 1.6 * h), (-.34 * l, -.3 * w, 2.5 * h)], .012, 5), PL.cyl("LIFEBOAT LIGHT", "white", (-.30 * l, .3 * w, 1.62 * h), (-.30 * l, .3 * w, 1.86 * h), .05, 10), PL.cyl("LIFEBOAT SEARCH LIGHT", "white", (-.215 * l, 0, 1.74 * h), (-.185 * l, 0, 1.74 * h), .09, 12)]
    k0, k1 = keel(.10), keel(.5)
    out += [K.side("LIFEBOAT KEEL", tone, [(-.42 * l, k0 + .10), (-.40 * l, k1 - .09), (.22 * l, k1 - .09), (.36 * l, keel(.86) + .05), (.2 * l, k1 + .2), (-.3 * l, k1 + .2)], -.04, .04)]
    a = np.linspace(0, 2 * math.pi, 16 if not PL.plain() else 8, endpoint=False)
    xp, zp, rp = -.475 * l, -.62 * d, .32 * d
    out += [PL.tube("LIFEBOAT NOZZLE", "gear", [(xp, rp * math.cos(q), zp + rp * math.sin(q)) for q in a], .035, 6, closed=True), PL.tube("LIFEBOAT SHAFT", "steel", [(-.36 * l, 0, zp), (xp, 0, zp)], .03, 6), PL.slab("LIFEBOAT RUDDER", "gear", xp - .30, xp - .08, -.02, .02, zp - rp, zp + rp, .005)]
    out += [PL.slab("LIFEBOAT BLADE", "bronze", xp - .02, xp + .02, -.05, .05, zp + .02, zp + rp * .9, 0).moved(E([[1, 0, 0], [0, math.cos(q), -math.sin(q)], [0, math.sin(q), math.cos(q)]]), (0, -math.sin(q) * -zp - 0 + 0, zp - math.cos(q) * zp)) for q in (0, 2.094, 4.189)]
    for t in (.30, .70):                                               # skates on the ship's side
        P = [(x(t), -w * broad(t) * q, sheer(t) + z) for q, z in ((.95, .55 * h), (1.05, 0.0), (1.04, -.35 * d), (.72, -.82 * d))]
        out.append(PL.tube("LIFEBOAT SKATE", "steel", P, .035, 7))
    return merged([p.moved(node=node) for p in out])


def davits(l=8.5, node="lifeboat", deck=0.0, tone="upper", title="Lifeboat", falls_=True) -> tuple:
    """The boat to port of its frames, bow to +x: foot plates at y = 0 … 1.2 on the deck z = 0, the boat's middle at y = 2.3, its gunwale 2.7 m up; ropes from the winch over the sheaves to
    its hooks, a stage to step in from. -> (parts, moves)"""
    y, z = 2.35 + .02 * l, 2.75
    out = F.turned(lifeboat(l, node), t=(0, y, z))
    xs = (-.36 * l, .37 * l)
    top = z + .155 * l * 1.9 + 1.0
    if K.light():
        out += [K.tube("DAVIT", tone, [(x, .6, 0), (x, .6, top - .8), (x, y, top)], .20, 4) for x in xs]
        return out, {node: Move((0, y, z), (0, 0, -1), "slide", 0, 34, title=title)}
    for x in xs:
        C = [(.10, 0), (.95, 0), (.80, 1.3), (.72, z + .3), (.86, top - 1.2), (1.35, top - .52), (y + .25, top - .26), (y + .25, top + .10), (1.05, top + .02), (.36, top - .85), (.18, z + .2)]
        hole = [(.42, .5), (.62, .5), (.55, z), (.42, z)]
        for g in (-.17, .17):                                          # two plates with their web between them
            c = m3.CrossSection([ccw(C)]) - m3.CrossSection([ccw(hole)])
            V, T = arrays(c.extrude(.05).rotate([90, 0, 90]).translate([x + g - .025, 0, 0]))
            out.append(part("DAVIT", tone, V, T, 25))
        out += [beam("DAVIT", tone, (x, .30, .1), (x, .30, z + .3), .30, .12), beam("DAVIT", tone, (x, 1.10, top - .70), (x, y + .1, top - .12), .30, .10)]
        out += [PL.slab("DAVIT FOOT", tone, x - .42, x + .42, -.05, 1.25, 0, .06, .01), *[PL.cyl("DAVIT BOLT", "steel", (x + p, q, .06), (x + p, q, .12), .035, 6) for p in (-.34, .34) for q in (.08, .45, .82, 1.15)]]
        out += [PL.cyl("DAVIT RAM", "gear", (x + .30, 1.05, .35), (x + .30, .98, 1.9), .10, 14), PL.cyl("DAVIT ROD", "chrome", (x + .30, .98, 1.9), (x + .30, .92, 3.0), .055, 12), PL.cyl("DAVIT PIN", "steel", (x + .1, .92, 3.05), (x + .42, .92, 3.05), .07, 12)]
        out += [sheave("DAVIT SHEAVE", (x, y, top - .02), (1, 0, 0), .21, .10), sheave("DAVIT SHEAVE", (x, .78, top - .55), (1, 0, 0), .19, .10), PL.tube("DAVIT HOSE", "rubber", [(x + .24, .2, .1), (x + .24, .25, 1.0), (x + .30, .95, 1.2)], .02, 5)]
        out += [PL.slab("DAVIT CRADLE", tone, x - .10, x + .10, .85, y - .55, z - .22 * l * .5 - .30, z - .22 * l * .5 - .16, .02), PL.slab("DAVIT PAD", "rubber", x - .12, x + .12, y - .95, y - .50, z - .22 * l * .5 - .16, z - .22 * l * .5 - .06, .01)]
        if falls_:                                                     # from the drum up the frame, over both sheaves, down to the block and the boat's hook
            hook = E([x * .985, y, z + .155 * l * .95 + .42])
            out += [PL.tube("BOAT FALL", "steel", [(x * .12, .62, .92), (x * .97, .60, top - .55), (x, .76, top - .36), (x, y - .10, top + .17), (x, y + .02, top + .19)], .013, 5), PL.tube("BOAT FALL", "steel", [(x, y - .19, top - .02), hook + E([0, -.10, .3])], .013, 5), PL.tube("BOAT FALL", "steel", [(x, y + .19, top - .02), hook + E([0, .10, .3])], .013, 5)]
            out += [sheave("BOAT BLOCK", hook + E([0, 0, .30]), (1, 0, 0), .13, .10, mat="yellow"), PL.tube("BOAT RING", "steel", [hook + E([.0, .07 * math.cos(q), .08 + .09 * math.sin(q)]) for q in np.linspace(0, 6.28, 9)[:-1]], .016, 5, closed=True)]
    out += [PL.tube("BOAT STAGE", tone, [(xs[0], .55, 2.2), (xs[1], .55, 2.2)], .07, 8), PL.slab("BOAT STAGE", "gear", -.18 * l, .20 * l, .15, .95, 2.24, 2.30, 0)]
    out += [PL.tube("BOAT STAGE RAIL", "rail", [(-.18 * l, .16, 2.3), (-.18 * l, .16, 3.35), (.20 * l, .16, 3.35), (.20 * l, .16, 2.3)], .022, 6), PL.tube("BOAT STAGE RAIL", "rail", [(-.18 * l, .16, 2.85), (.20 * l, .16, 2.85)], .018, 5)]
    out += F.ladder((-.18 * l - .02, .5, 0), (-.18 * l - .02, .5, 2.3), .45, "rail", .3)
    # the winch between the frames: bed, gear case, motor, drum with its rope, brake lever, crank
    out += [PL.slab("DAVIT WINCH BED", "gear", -1.05, 1.05, .25, 1.15, 0, .10, .01), PL.rbox("DAVIT WINCH", "gear", (.55, .62, .78), (0, .70, .55), .05, 1), PL.cyl("DAVIT MOTOR", "gear", (.30, .82, .72), (.86, .82, .72), .17, 16),
            *[PL.cyl("DAVIT DRUM", "steel", (s * .30, .64, .60), (s * .82, .64, .60), .17, 18) for s in (-1, 1)], *[PL.cyl("DAVIT DRUM FLANGE", "gear", (s * q, .64, .60), (s * (q + .04), .64, .60), .27, 18) for s in (-1, 1) for q in (.30, .80)],
            PL.tube("DAVIT BRAKE", "red", [(-.1, .40, .8), (-.1, .30, 1.30)], .022, 6), PL.rbox("DAVIT PANEL", "white", (.40, .16, .55), (1.35, .30, 1.35), .03, 1), PL.tube("DAVIT PANEL POST", "gear", [(1.35, .30, 0), (1.35, .30, 1.1)], .035, 6)]
    return merged(out), {node: Move((0, y, z), (0, 0, -1), "slide", 0, 34, title=title)}


def davit_room(l) -> tuple:
    """(half its length, how far it reaches out, how high) with its frames."""
    return .5 * l + .3, 2.35 + .02 * l + .175 * l, 2.75 + .155 * l * 1.9 + 1.35


# ------------------------------------------------------------------------------------------------- the inside of a bridge
def wheelhouse(x0, x1, half, z0, z1, wing=None, back=None, people=2) -> list:
    """What stands in a bridge whose front panes are at x1: a broad console with lit screens and levers, two chairs, a stand with the wheel, a chart table under its lamp, lockers, lamps under the
    ceiling, blinds rolled up over the panes, people. ``wing`` = y of the outer consoles; ``back`` = x of the wall behind."""
    if K.light():
        return []
    back = x0 + .5 if back is None else back
    o, zf = [], z0
    w = min(half - .6, 4.6)
    o += [PL.slab("BRIDGE FLOOR", "interior", x0 + .1, x1 - .15, -half + .1, half - .1, zf - .03, zf + .02, 0), PL.slab("BRIDGE CEILING", "white", x0 + .1, x1 - .15, -half + .1, half - .1, z1 - .06, z1 - .01, 0), PL.slab("BRIDGE BACK", "interior", back - .08, back, -half + .1, half - .1, zf, z1, 0)]
    xc = x1 - 1.55                                                     # the desk's middle: a walk before it along the panes
    for s in (-1, 1):
        o += [K.side("BRIDGE DESK", "gear", [(xc + .35, zf), (xc + .35, zf + 1.02), (xc + .12, zf + 1.05), (xc - .42, zf + .78), (xc - .42, zf + .70), (xc - .18, zf + .62), (xc - .18, zf)], *sorted((s * .55, s * w)))]
        n = max(2, int((w - .7) / .72))
        for i in range(n):
            y = s * (.95 + i * (w - 1.25) / max(1, n - 1))
            o += F.turned([PL.rbox("SCREEN FRAME", "black", (.05, .60, .42), (0, 0, 0), .015, 1), PL.slab("SCREEN", ("screen_blue", "screen_green")[i % 2], -.034, -.026, -.27, .27, -.18, .18, 0)], y=14, t=(xc + .10, y, zf + 1.33))
            o += [PL.slab("DESK KEYS", "dark", xc - .30, xc - .14, y - .2, y + .2, zf + .885, zf + .905, 0)]
        o += [PL.rbox("DESK LEVER", "steel", (.05, .05, .20), (xc - .22, s * .75, zf + 1.02), .015, 1), PL.cyl("DESK KNOB", "red", (xc - .22, s * .75, zf + 1.12), (xc - .22, s * .75, zf + 1.17), .035, 10)]
        yc = s * min(1.75, w * .5)                                      # a chair on its rail: foot, seat, back, arms, head rest
        a = xc - 1.15
        o += [PL.cyl("CHAIR FOOT", "steel", (a, yc, zf), (a, yc, zf + .62), .07, 12), PL.slab("CHAIR RAIL", "steel", a - .5, a + .4, yc - .16, yc + .16, zf, zf + .05, .01), PL.rbox("CHAIR", "seat", (.55, .56, .15), (a, yc, zf + .70), .06, 2), PL.rbox("CHAIR BACK", "seat", (.15, .54, .78), (a - .30, yc, zf + 1.13), .06, 2),
              PL.rbox("CHAIR HEAD", "seat", (.12, .32, .20), (a - .34, yc, zf + 1.64), .05, 2), *[PL.rbox("CHAIR ARM", "seat", (.42, .08, .07), (a, yc + g, zf + .98), .02, 1) for g in (-.33, .33)]]
    if people:
        o += person((xc - 1.13, min(1.75, w * .5), zf + .18), 0, "mate", sits=True)
    if people > 1:
        o += person((xc - .85, -min(3.0, w * .82), zf + .02), 24, "mate")
    a = np.linspace(0, 2 * math.pi, 14, endpoint=False)
    xs = xc - .95                                                      # the wheel on its stand
    o += [PL.rbox("WHEEL STAND", "gear", (.34, .44, .95), (xs + .22, 0, zf + .50), .05, 1), PL.tube("WHEEL", "black", [(xs - .02, .20 * math.cos(q), zf + 1.02 + .20 * math.sin(q)) for q in a], .018, 6, closed=True), *[PL.tube("WHEEL", "black", [(xs - .02, 0, zf + 1.02), (xs - .02, .20 * math.cos(q), zf + 1.02 + .20 * math.sin(q))], .012, 4) for q in (.5, 2.6, 4.7)],
          PL.tube("WHEEL", "steel", [(xs - .03, 0, zf + 1.02), (xs + .15, 0, zf + 1.02)], .025, 6)]
    if x1 - back > 5.2:                                                # a chart table with its lamp, books and a pair of screens over it
        yt = -half + 1.9
        o += [PL.slab("CHART TABLE", "timber", back + .5, back + 1.5, yt - 1.1, yt + 1.1, zf + .10, zf + .95, .02), PL.slab("CHART", "white", back + .6, back + 1.38, yt - .6, yt + .55, zf + .952, zf + .958, 0), PL.tube("CHART LAMP", "steel", [(back + .55, yt + .9, zf + .95), (back + .55, yt + .9, zf + 1.4), (back + .85, yt + .55, zf + 1.45)], .014, 5),
              PL.cyl("CHART LAMP", "lamp_warm", (back + .85, yt + .55, zf + 1.36), (back + .85, yt + .55, zf + 1.46), .07, 12), PL.slab("BOOK SHELF", "timber", back + .02, back + .32, yt - 1.0, yt + 1.0, zf + 1.35, zf + 1.40, 0)]
        o += [PL.slab("BOOK", m, back + .05, back + .27, yt - .9 + .11 * i, yt - .9 + .11 * i + .08, zf + 1.40, zf + 1.66 + .03 * (i % 3), 0) for i, m in enumerate(("red", "canvas", "white", "box", "yellow", "red", "canvas", "white"))]
        o += [PL.slab("SOFA", "canvas", back + .1, back + .85, half - 3.2, half - 1.2, zf + .05, zf + .48, .06), PL.slab("SOFA", "canvas", back + .05, back + .28, half - 3.2, half - 1.2, zf + .40, zf + .95, .06)]
    for y in np.linspace(-half + 1.0, half - 1.0, max(2, int(half / 1.3))):          # lamps let into the ceiling, blinds over the panes
        for x in (x1 - 3.0, back + 1.2):
            if x > back + .5:
                o.append(PL.slab("CEILING LAMP", "lamp_warm", x - .30, x + .30, y - .14, y + .14, z1 - .09, z1 - .055, 0))
        o.append(PL.cyl("BLIND", "canvas", (x1 - .32, y - .55, z1 - .16), (x1 - .32, y + .55, z1 - .16), .055, 10))
    o += [PL.slab("OVERHEAD PANEL", "black", x1 - .95, x1 - .70, y - .75, y + .75, z1 - .42, z1 - .12, .02) for y in (-1.7, 0, 1.7)] + [PL.slab("SCREEN", "screen_blue", x1 - .965, x1 - .955, y - .6 + .42 * i, y - .28 + .42 * i, z1 - .37, z1 - .17, 0) for y in (-1.7, 0, 1.7) for i in range(3)]
    for y in wing or ():                                               # a desk in each wing with its own lit screen
        s = 1 if y > 0 else -1
        o += [PL.rbox("WING DESK", "gear", (.6, .55, 1.0), (x1 - 1.1, y - s * .55, zf + .5), .04, 1), PL.slab("SCREEN", "screen_green", x1 - 1.35, x1 - .87, y - s * .55 - .18, y - s * .55 + .18, zf + 1.005, zf + 1.015, 0), PL.rbox("DESK LEVER", "steel", (.05, .05, .18), (x1 - 1.0, y - s * .75, zf + 1.09), .015, 1)]
    return merged(o)


# ------------------------------------------------------------------------------------------------- at Normal
def disc(name, mat, at, out, r, n=8, node="body"):
    """A flat round patch at ``at`` that looks along ``out``: a hole seen from far away."""
    at, d = E(at, float), E(out, float) / np.linalg.norm(out)
    u = np.cross([0, 0, 1.0], d) if abs(d[2]) < .9 else E([1.0, 0, 0])
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return part(name, mat, at + r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w), E([(0, i, i + 1) for i in range(1, n - 1)]), 30, node)


AWAY = ("LIFEBUOY", "CRANE BOLT", "CRANE GRILLE", "CRANE HOSE", "SLINGS", "HOSE", "ROPE BIGHT", "ROPE COIL", "LEG PIN CYLINDER", "LAMP SHELF", "AERIAL FOOT", "TOWER DOOR", "TOWER STAND FOOT", "PILE SEAM", "NACELLE BLADE ROOT", "BLADE ROOT", "SCREEN", "RAFT CRADLE", "LADDER STEP",
        "LAMP BRACKET", "CRANE PIN", "DECK PIPE", "MOORING LINE")
FEWER = {"LAMP": .42, "VENT": .6, "RADAR": .5, "DOME": .6, "LEG HEAD": .5, "CRANE SHEAVE": .4, "HOOK": .5, "CRANE DRUM": .5, "CHOCK": .5, "TOWER FLANGE": .4, "TOWER COVER": .5, "NACELLE HUB": .4, "MAST CROWN": .5, "MAST": .6, "LIFEBOAT": .6, "BASKET": .5, "RACK": .4, "BOTTLE": .5,
         "CHAIN": .5, "DRAUGHT MARKS": .6, "CRANE BOOM ROPE": .5, "HOIST ROPE": .6, "CRANE STAY": .6, "LADDER": .5, "TRANSITION": .7, "BOAT LANDING": .6, "RAILING": .7}


def lean(m):
    """A finished model as Normal wants it (``plain.trimmed``), its small things coarser still: a work ship is full of them."""
    if not PL.plain():
        return m
    out = []
    for p in m.parts:
        if p.name in AWAY and not p.lamp:
            continue
        f = next((q for n, q in FEWER.items() if p.name.startswith(n)), 1.0)
        out.append(kit.thinned(p, f) if f < 1 and len(p.T) > 60 else p)
    m.parts = out
    return PL.trimmed(m)
