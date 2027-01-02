"""Containers as a ship really carries them (task 0890d): not a paint box but lots. Whoever loads a ship puts what leaves her in the same port together, so a bay is made of blocks a few rows wide, each
block mostly one line's boxes, its height its own; two short ones stand under a long one, never on it; cold ones low, with their machines aft where the plugs are; a tank in its frame or a box with a
canvas on top, where nothing presses on it; a bay that waits for the next port stays empty. The same choices give the same ship on every machine."""
import math
from functools import lru_cache

import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ...vehicles.kit import part, triangles
from ..model import Model
from ..ship_frame import BUDGET, Field, Load, Number, Option, Unit
from ..ship_goods import BELOW, Cargo, bottom
from .loads import _ceiling, _pick

E = np.array
G = "Load"
LINES = (("box_brown", 5), ("box_blue", 5), ("box_grey", 3), ("box_red", 3), ("box_sky", 2.5), ("box_green", 2.5), ("box_sand", 2), ("orange", 1.6), ("box_white", 1.2))
ROW, FEET, TALL, LOW = 2.5, 6.058, 2.896, 2.591                          # a row's breadth; a short one's length; the two heights
WORDS = ("TRAVIX", "MERROW", "QUELDA", "SOVANE", "HALDIN", "ORVIK", "BRENNA", "CALDOR", "NEVARO")        # invented


def _line(q) -> str:
    """One of the lines by their share."""
    q *= sum(w for _t, w in LINES)
    for t, w in LINES:
        q -= w
        if q <= 0:
            return t
    return LINES[0][0]


class Stow:
    """The plan: ``bays`` = [(x, rows, tiers allowed)], ``boxes`` = [(x, y, z, long, tall, kind, tone, mark, bay, row, tier)]."""

    def __init__(self, bed, wide, tiers, eye, tall, length, up, fill, cold, pitch, seed):
        self.boxes, self.bays, self.heaps = [], [], []
        n, rows = int((bed + pitch - 12.2 + .01) / pitch), int((wide + .062) / ROW)
        v = type("V", (), {"eye": eye, "tall": tall, "length": length})
        for b in range(n):
            x = (b + .5) * pitch - n * pitch / 2
            most = min(tiers * TALL, _ceiling(v, x + 6.1), up) if up else min(tiers * TALL, _ceiling(v, x + 6.1))
            if most < LOW:
                continue
            self.bays.append((x, rows, most))
            self._bay(b, x, rows, most, n, fill, cold, seed)

    def _bay(self, b, x, rows, most, n, fill, cold, seed):
        p = lambda *k: _pick(seed, b, *k)                                 # noqa: E731
        if n > 4 and p(1) > .90 + .10 * fill and p(1) < .995:             # waits for the next port
            return
        r, block, inner = 0, 0, []
        plugs = cold == "many" and b % 3 != 1 or cold == "few" and b % 5 == 2
        while r < rows:
            w = min(rows - r, 2 + int(p(block, 2) * 4.2))
            if rows - r - w == 1:
                w += 1
            home, full = _line(p(block, 3)), fill + (1 - fill) * .75 * p(block, 4)
            if p(block, 5) < .55 * (1 - fill):
                full *= .45
            high = most * min(1.0, full)
            if r + w >= rows and inner:                                  # the outermost never stand higher than what stands inside them
                high = min(high, inner[-1])
            elif r == 0 and rows - w > 2:
                high = min(high, most * .5 * (1 + fill))
            inner.append(high)
            for q in range(r, r + w):
                self._row(b, x, q, rows, high - (LOW if p(q, 6) < .20 else 0), most, home, plugs, p)
            r, block = r + w, block + 1

    def _row(self, b, x, q, rows, high, most, home, plugs, p):
        y, z, t = (q - (rows - 1) / 2) * ROW, 0.0, 0
        high = min(max(high, LOW), most)
        short = p(q, 7) < .17                                             # this row begins with pairs of short ones
        twos = 1 + int(p(q, 8) * 3) if short else 0
        while True:
            tall = TALL if p(q, t, 9) < .62 and not t < twos else LOW
            if z + tall > high + .01:
                break
            tone = home if p(q, t, 10) < .66 else _line(p(q, t, 11))
            mark = int(p(q, t, 12) * 3)
            top = z + tall + LOW > high
            if t < twos:
                for s in (-1, 1):
                    kind = "tank" if top and p(q, t, s, 13) < .35 else "dry"
                    self.boxes.append((x + s * (FEET / 2 + .038), y, z, 6.06, LOW, kind, "box_white" if kind == "tank" else tone if s > 0 or p(q, t, 14) < .6 else _line(p(q, t, 15)), 0, b, q, t))
            elif plugs and t < 2 and p(q // 3, 16) < .8:
                self.boxes.append((x, y, z, 12.19, tall, "cold", "box_white", 0, b, q, t))
            else:
                self.boxes.append((x, y, z, 12.19, tall, "canvas" if top and p(q, t, 17) < .05 else "dry", tone, mark, b, q, t))
            z += tall + .012
            t += 1
        if t:
            self.heaps.append((x, q, y, z, t))


@lru_cache(64)
def _plan(*k) -> Stow:
    return Stow(*k)


def plan(v, pitch) -> Stow:
    return _plan(round(v.bed, 2), round(v.wide, 2), int(v.tiers), tuple(v.eye or ()), round(v.tall, 2), v.length, round(v.up, 1), v.fill, v.cold, pitch, int(v.deal))


def _stowed(v, pitch, lash):
    P = plan(v, pitch)
    got, seen = {}, {}
    if K.light():
        for x, q, y, z, t in P.heaps:
            seen[round(x, 1), q] = z
    for x, y, z, l, h, kind, tone, mark, b, q, t in P.boxes:
        if K.light() and min(seen.get((round(b_x, 1), q + s), 0) for b_x in (_bay_x(P, x),) for s in (-1, 1)) > z + h and 0 < b < len(P.bays) - 1:
            continue                                                      # hidden in the stack
        got.setdefault((l, h, kind, tone, mark), []).append((x, y, round(z, 3), 0.0 if kind != "cold" else 0.0))
    many = [("cargo_box", {"long": l, "tall": h, "kind": kind, "tone": tone, "mark": f"m{mark}"}, Q) for (l, h, kind, tone, mark), Q in sorted(got.items())]
    if lash and not K.light():                                            # crossed rods from the deck or the bridge to the second box's foot, at both ends
        rods = [(x + s * 6.14, y, 0.0, 0.0 if s > 0 else math.pi) for x, _q, y, z, t in P.heaps if t > 1 for s in (-1, 1)]
        if rods:
            many.append(("lash_rods", {}, rods))
    return Model([], many=many)


def _bay_x(P, x):
    return min((abs(q[0] - x), q[0]) for q in P.bays)[1]


def _size(v, pitch):
    P = plan(v, pitch)
    if not P.heaps:
        return 0.0, 0.0, 0.0
    e = max(abs(x) for x, *_ in P.bays) + 6.2
    return 2 * e, P.bays[0][1] * ROW - .06, max(z for *_a, z, _t in P.heaps)


def _rooms(v, pitch):
    P = plan(v, pitch)
    out = []
    for x, rows, _m in P.bays:
        z = max((h[3] for h in P.heaps if h[0] == x), default=0)
        if z:
            out.append((x - 6.12, x + 6.12, .03 - rows * ROW / 2, rows * ROW / 2 - .03, 0, z))
    return tuple(out)


def _tonnes(v, pitch) -> float:
    return sum(9.5 if l > 7 else 8.0 for _x, _y, _z, l, *_ in plan(v, pitch).boxes)


def _high(v, pitch) -> float:
    """Their middle of weight over what they stand on."""
    B = [((9.5 if l > 7 else 8.0), z + h / 2) for _x, _y, z, l, h, *_ in plan(v, pitch).boxes]
    return sum(t * z for t, z in B) / max(1e-6, sum(t for t, _z in B))


def _below(v, pitch):
    """The containers in the holds under these: nobody sees them, but she would not stand upright without."""
    foot = -(v.tall + v.draught)                                          # her bottom, from where the containers on deck stand
    z, rows, tiers = foot + bottom(v.depth), int(.84 * v.beam / ROW), int((v.depth - bottom(v.depth) + .3) / 2.7)
    P = plan(v, pitch)
    return tuple(Cargo(BELOW * rows * tiers * (.55 + .45 * v.fill), (x, 0.0, z + 1.35 * tiers), z) for x in sorted({h[0] for h in P.heaps}))


def _load(id, label, pitch, tiers, lash, ships, **kw):
    return Load(id, label, lambda v: _stowed(v, pitch, lash), asks=("bed", "wide", "eye", "tall", "length", "up", "beam", "depth", "draught"), size=lambda v: _size(v, pitch), rooms=lambda v: _rooms(v, pitch), mass=lambda v: _tonnes(v, pitch), high=lambda v: _high(v, pitch) - (0 if lash else v.tall + v.draught - .55 * min(1.3, v.beam / 11.4)), cargo=(lambda v: _below(v, pitch)) if lash else (lambda v: ()), far="band", ships=ships, weight=0,
                fields=(Number("tiers", "Containers on top of each other", 1, 13, 1, "", True, G), Number("fill", "How full", .3, 1, .05, "", True, G), Field("cold", "Refrigerated ones", (Option("few", "A few"), Option("many", "Many"), Option("none", "None")), True, G),
                        Number("deal", "Another way to stow them", 1, 99, 1, "", True, G)), auto={"tiers": tiers, "fill": lambda f: .85, "deal": lambda f: 1}, **kw)


# --------------------------------------------------------------------------------------------- one container
def _ribbed(name, mat, x0, x1, y, z0, z1, n, deep=.036):
    """A side of pressed steel, seen from outside (+y)."""
    p = (x1 - x0) / n
    X, Y = [x0], [0.0]
    for i in range(n):
        a = x0 + i * p
        X += [a + .10 * p, a + .30 * p, a + .60 * p, a + .80 * p]
        Y += [0.0, -deep, -deep, 0.0]
    X, Y = E(X + [x1]), E(Y + [0.0]) + y
    m = len(X)
    V = np.concatenate([np.column_stack([X, Y, np.full(m, z)]) for z in (z0, z1)])
    i = np.arange(m - 1)
    return part(name, mat, V, np.concatenate([np.stack([i + 1, i, m + i], 1), np.stack([i + 1, m + i, m + i + 1], 1)]), 20)


def _box(v):
    l, w, h, t = v.long / 2, 1.219, v.tall, v.tone
    if K.light():
        return Model([PL.slab("CONTAINER", t, -l, l, -w, w, 0, h - .01, 0)])
    out = []
    if v.kind == "tank":                                                  # a frame, a round tank with its walkway, valve box and ladder
        r = 1.13
        out.append(F.outward(_barrel(l - .22, r, h / 2 + .02)))
        out += [PL.slab("CONTAINER POST", "box_blue", a * l - (.12 if a > 0 else 0), a * l + (0 if a > 0 else .12), *sorted((s * w, s * (w - .12))), 0, h - .01, 0) for a in (-1, 1) for s in (-1, 1)]
        out += [PL.slab("CONTAINER RAIL", "box_blue", -l, l, *sorted((s * w, s * (w - .10))), z, z + .12, 0) for s in (-1, 1) for z in (0, h - .13)] + [PL.slab("CONTAINER BEAM", "box_blue", *sorted((a * l, a * (l - .12))), -w, w, z, z + .12, 0) for a in (-1, 1) for z in (0, h - .13)]
        out += [PL.tube("CONTAINER BRACE", "box_blue", [(a * (l - .06), s * (w - .08), .1 if s > 0 else h - .1), (a * (l - .06), 0, h / 2)], .04, 5) for a in (-1, 1) for s in (-1, 1)] + [PL.slab("TANK WALK", "alu", -l + .2, l - .2, -.25, .25, h - .12, h - .06, 0), PL.cyl("TANK DOME", "steel", (0, .55, h - .35), (0, .55, h - .08), .25, 12)]
        return Model(out)
    n = (18 if l > 4 else 9) if v.near and not v.close else (38 if l > 4 else 19)
    zt = h - .13
    side = _ribbed("CONTAINER SIDE", t, -l + .14, l - .14, w - .025, .13, zt, n if v.kind != "cold" else max(4, n // 3), .036 if v.kind != "cold" else .012)
    out += [side, side.mirrored(), PL.slab("CONTAINER ROOF" if v.kind != "canvas" else "CONTAINER CANVAS", t if v.kind != "canvas" else "canvas", -l + .05, l - .05, -w + .05, w - .05, h - .10, h - .035, 0)]
    out += [PL.slab("CONTAINER POST", t, *sorted((a * l, a * (l - .15))), *sorted((s * w, s * (w - .10))), .10, h - .10, 0) for a in (-1, 1) for s in (-1, 1)]
    out += [PL.slab("CONTAINER RAIL", t, -l + .15, l - .15, *sorted((s * (w - .01), s * (w - .09))), z0, z1, 0) for s in (-1, 1) for z0, z1 in ((.02, .15), (zt - .02, h - .03))]
    out += [PL.slab("CONTAINER BEAM", t, *sorted((a * (l - .01), a * (l - .12))), -w + .1, w - .1, z0, z1, 0) for a in (-1, 1) for z0, z1 in ((.02, .15), (zt - .02, h - .03))]
    out += [PL.slab("CONTAINER CASTING", t, *sorted((a * l, a * (l - .178))), *sorted((s * w, s * (w - .162))), z, z + .118, 0) for a in (-1, 1) for s in (-1, 1) for z in (0, h - .118)]
    out.append(PL.slab("CONTAINER FRONT", t, l - .09, l - .05, -w + .08, w - .08, .12, zt, 0))
    if v.kind == "cold":                                                  # its machine: grille, two fans, a box with its switches
        out += [PL.slab("COLD MACHINE", "white", -l + .03, -l + .10, -w + .10, w - .10, .12, zt, 0), PL.slab("COLD GRILLE", "dark", -l + .015, -l + .035, -.95, .95, .25, .95, 0), PL.slab("COLD SWITCH", "gear", -l + .005, -l + .035, -.95, -.25, 1.1, 1.6, 0)]
        out += [PL.cyl("COLD FAN", "dark", (-l + .035, y, 2.0), (-l + .015, y, 2.0), .30, 16) for y in (.45,)] + [PL.slab("COLD PANEL", "box_grey", -l + .015, -l + .035, -.90, -.10, 1.75, 2.30, 0)]
    else:                                                                 # two doors with their bars
        out += [PL.slab("CONTAINER DOOR", t, -l + .04, -l + .08, *sorted((s * .015, s * (w - .10))), .14, zt - .02, 0) for s in (-1, 1)]
        out += [PL.cyl("CONTAINER BAR", "steel", (-l + .03, s * y, .10), (-l + .03, s * y, zt), .018, 6) for s in (-1, 1) for y in (.28, .82)]
        if v.close:
            out += [PL.slab("CONTAINER HANDLE", "steel", -l + .005, -l + .025, *sorted((s * .28, s * .62)), 1.05, 1.09, 0) for s in (-1, 1)] + [PL.slab("CONTAINER PLATE", "white", -l + .03, -l + .038, .92, 1.08, 1.4, 1.7, 0)]
    if v.kind == "dry" and v.mark != "m0" and l > 4:                       # the line's name, large, on its sides; its number on doors and side
        word = WORDS[[q for q, _w in LINES].index(t)] if t in dict(LINES) else "BRENNA"
        tone = "white" if t not in ("box_white", "box_grey", "box_sand") else "box_blue"
        i = WORDS.index(word)
        high, along, up = ((.95, -1.2, .85), (1.25, .2, .66), (.80, 2.4, 1.25), (1.05, 0, .80), (.72, -2.6, 1.40), (1.15, -.6, .72), (.88, 1.8, .55), (1.0, -2.2, .85), (.78, 0, 1.0))[i] if v.mark == "m1" else (.55, (3.2, 1.0, 3.8)[i % 3], 1.55)
        for s in (1, -1):
            out += _letters(word, high, (s * along, w - .018, up), s, tone)
    if v.close and v.kind != "tank":                                       # its own number high at the right-hand end of each side and on the door, with lines of small print
        t9 = "box_blue" if t in ("box_white", "box_grey", "box_sand") else "white"
        i = [q for q, _w in LINES].index(t) if t in dict(LINES) else 0
        code = f"{WORDS[i][:3]}U {204817 + 73019 * i + 4177 * int(v.mark[1]) + int(v.tall * 100) % 97}"
        for s in (1, -1):
            out += _letters(code, .15, (-s * (l - 1.25), w - .018, h - .44), s, t9)
            out += [PL.slab("CONTAINER PRINT", t9, *sorted((-s * (l - .45), -s * (l - .45 - q))), *sorted((s * (w - .024), s * (w - .016))), h - .60 - .10 * j, h - .57 - .10 * j, 0) for j, q in enumerate((.9, .6))]
        out += [PL.slab("CONTAINER PRINT", t9, -l + .03, -l + .037, -.95, -.95 + q, h - .42 - .09 * j, h - .38 - .09 * j, 0) for j, q in enumerate((.62, .5, .36, .6, .44, .55, .3))]
    # Do this only for an unthinned unit. Changing the count before slim()
    # could change how it draws the sign, or move a joint out of its socket.
    limit = BUDGET["unit"][0] * BOX.fine if v.close else BUDGET["unit"][1] * BOX.normal
    if triangles(out) <= limit:
        for p in out:
            _buried_ends(p)
    return Model(S._joined(out))


# The posts finish inside the eight corner castings. The rails and beams
# meet those castings and posts, the front ends inside the posts, and the
# door bars end inside the beams. The tank frame is built differently.
_BURIED = {"CONTAINER POST": 2, "CONTAINER RAIL": 0, "CONTAINER BEAM": 1,
           "CONTAINER FRONT": 1, "CONTAINER BAR": 2}


def _buried_ends(p):
    axis = _BURIED.get(p.name)
    if axis is None:
        return
    keep = np.ptp(p.V[p.T, axis], axis=1) > 0
    used, index = np.unique(p.T[keep], return_inverse=True)
    p.V, p.N, p.T = p.V[used], p.N[used], index.reshape(-1, 3)


def _letters(text, h, at, s, mat):
    """Painted on a side (s = 1: port)."""
    shape, _w = _lettered(text, h)
    P = shape.to_polygons()
    import manifold3d as m3
    T = np.asarray(m3.triangulate([np.asarray(p) for p in P]), int)
    Q = np.concatenate([np.asarray(p) for p in P])
    x, y, z = at
    V = np.column_stack([x - s * Q[:, 0], np.full(len(Q), s * y), z + Q[:, 1]])
    p = part("CONTAINER NAME", mat, V, T, 30)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])[:, 1].sum()
    if f * s < 0:
        p.T = p.T[:, ::-1]
        p.N = -p.N
    return [p]


@lru_cache(32)
def _lettered(text, h):
    from .heavy_hull import lettering, word
    return lettering(text, h, .18) if PL.plain() else word(text, h, .18)


def _barrel(l, r, z):
    from ...vehicles.kit import revolve
    q = revolve("TANK", "box_white", [(0, -l), (.55 * r, -l + .06), (.9 * r, -l + .24), (r, -l + .45), (r, l - .45), (.9 * r, l - .24), (.55 * r, l - .06), (0, l)], 14 if PL.plain() else 28, "x", 40)
    return q.moved(t=(0, 0, z))


def _rods(v):
    """Two crossed rods at the end of a stack, their turnbuckles at the foot: x out of the end."""
    if K.light():
        return Model([])
    out = []
    for s in (-1, 1):
        a, b = E([.02 + .03 * s, s * 1.0, .08]), E([.02 + .03 * s, -s * 1.05, 2.72])
        out += [PL.tube("LASHING ROD", "steel", [a + .3 * (b - a), b], .016, 4), PL.tube("TURNBUCKLE FRAME", "gear", [a, a + .3 * (b - a)], .032, 4)]
    return Model(out)


BOX = Unit("cargo_box", "Container", _box, version=2, fine=2.0, normal=1.5, fields=(Number("long", "Length", 5, 14, .01), Number("tall", "Height", 2, 3, .001), Field("kind", "Kind", tuple(Option(i, i) for i in ("dry", "cold", "tank", "canvas"))), Field("tone", "Colour", tuple(Option(t, t) for t, _w in LINES)),
                                                                       Field("mark", "Name on it", tuple(Option(m, m) for m in ("m0", "m1", "m2")))), size=lambda v: (v.long, 2.44, v.tall))
RODS = Unit("lash_rods", "Lashing rods", _rods, size=lambda v: (.2, 2.2, 2.8))
RIVER = _load("river_boxes", "Containers in the hold", 12.42, lambda f: 3, False, (38, 140))
STOWED = _load("stowed", "Containers, stowed by port", 14.4, lambda f: float(np.clip(round(f["beam"] / 5.8), 2, 10)), True, (80, 500))
MODULES = (RIVER, STOWED, BOX, RODS)
