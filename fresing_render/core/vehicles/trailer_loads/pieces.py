"""Timber, steel coils, panes of glass and concrete walls (task 0884f). x = 0 the load's front, z = 0 what it stands on. (0893c makes finer piles; the ids stay.)"""
from __future__ import annotations

import math

import numpy as np

from ..kit import FRONT, SIDE, Part, plate, vertex_normals
from ..spec import Field, Number, Option
from ..trailer_bodies import _tools as G
from ..trailer_chassis._kit import Bench, loft, revolve
from ..trailer_frame import Load


def _log(s, d0, d1, y, z, r, g, bark="bark", top=.86, ends=True):
    """One log: a little thinner at one end, not quite straight, its cut ends light."""
    n, turn = s.v.pick(12, 8, 5), g.random() * 6
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + turn
    out = r * (1 + .05 * np.cos(2 * a + turn))
    flip = g.random() < .5
    ds = (d0, (d0 + d1) / 2, d1) if s.v.close or d1 - d0 > 7 else (d0, d1)
    bend = .012 * (g.random(2) - .5) * min(4, d1 - d0)
    rings = []
    for k, d in enumerate(ds):
        f = k / (len(ds) - 1)
        q = 1 - (1 - top) * (1 - f if flip else f)
        c = bend * math.sin(math.pi * f)
        rings.append(np.column_stack([np.full(n, s.x(d)), y + c[0] + out * q * np.cos(a), z + c[1] + out * q * np.sin(a)]))
    s.add(loft("LOG", G.BARK, rings, caps=False, angle=50))
    if not ends:
        return
    for R, k in ((rings[0], 1), (rings[-1], -1)):                         # the cut faces
        P = np.vstack([R.mean(0), R]) + [k * .001, 0, 0]
        i = np.arange(n)
        T = np.stack([np.zeros(n, int), 1 + i, 1 + (i + 1) % n], 1)
        if np.cross(P[T[0, 1]] - P[0], P[T[0, 2]] - P[0])[0] * k < 0:
            T = T[:, ::-1]
        s.add(Part("LOG END", G.LOG_END, P, T, vertex_normals(P, T)))


def logs(v):
    """Short wood, a pile between each two pairs of stakes."""
    s = Bench(v)
    n, k, h, r = _pile(v), max(1, int(v.bays)), (v.body_high or 2.0) - .10, {"thin": .10, "mid": .15, "thick": .23}[v.thick]
    half, whole = v.wide / 2 - .10, _span(v)
    pitch = whole / k
    far = []
    for b in range(k):
        g = G.draw(3, b, 100 * n, 1000 * r)
        a = pitch * b + (pitch - n) / 2
        rows = G.packed(half, h, r if s.near else max(r, .23), b)
        for y, z, q in rows:
            j = .10 * (g.random() - .5)
            _log(s, a + j, a + n + j, y, z, q, g)
        top = max(z + q for _y, z, q in rows)
        if s.near:                                                        # two straps over each pile
            for d in (a + n * .3, a + n * .7):
                s.tube("LOAD STRAP", G.STRAP, [(d, half - .02, .0), (d, half - .03, top - r), (d, half - r - .1, top + .01), (d, -half + r + .1, top + .01), (d, -half + .03, top - r), (d, -half + .02, .0)], .010, 5)
        far.append((a, a + n, half, .0, top))
    return s.ready(far)


def _span(v):
    return v.seat[1] - v.seat[0]


def _pile(v):
    want = {"3": 3.0, "4": 4.0, "5": 5.0, "6": 6.0}[v.cut]
    return min(want, _span(v) / max(1, int(v.bays)) - .10)


def stems(v):
    """Long stems: they carry themselves from the front bunk to the rear one."""
    s = Bench(v)
    n, h, half = v.length or 15.0, 1.75, 1.08
    g = G.draw(9, 10 * n)
    rows = G.packed(half, h, .19 if s.near else .28, 4)
    for y, z, q in rows:
        a = .9 * g.random() ** 2
        _log(s, a, n - 1.6 * g.random() ** 2, y, z + .02, q, g, top=.62)
    for d in (n * .12, n * .5, n * .88) if s.near else ():
        s.tube("LOAD STRAP", G.STRAP, [(d, half, .1), (d, half - .02, h - .3), (d, half - .35, h - .02), (d, -half + .35, h - .02), (d, -half + .02, h - .3), (d, -half, .1)], .012, 5)
    return s.ready([(0, n, half, 0, h)])


# --------------------------------------------------------------------------------------------- steel coils in the well
def _coil(v):
    """[(outer radius, width)] of the coils, front to rear, and the gap between them. They sit in a trough with sides at 45 degrees."""
    k = int(v.number or 2)
    r, w = {"mid": .72, "big": .92, "small": .55}[v.across], {"mid": 1.25, "big": 1.50, "small": 1.0}[v.across]
    return [(r, w)] * k, .55


def coils(v):
    """Rolls of sheet, their hole looking along the road; straps, a chain, wedges."""
    s = Bench(v)
    row, gap = _coil(v)
    d, far = 0.0, []
    for k, (r, w) in enumerate(row):
        # the trough: 45 degrees from (.22, -.42) up to (.64, 0): a circle touches it where its middle stands r * sqrt 2 above the lines' crossing
        zc = -.64 + r * math.sqrt(2)
        i, m = .254 if r > .5 else .20, d + w / 2
        n = s.v.pick(64, 40, 14)
        prof = [(i, -w / 2), (r - .006, -w / 2), (r, -w / 2 + .006), (r, w / 2 - .006), (r - .006, w / 2), (i, w / 2)]
        s.add(revolve("COIL", "steel", prof, n, "x", closed=True, angle=30).moved(t=(s.x(m), 0, zc)))
        for q in np.linspace(i + .03, r - .02, 9 if s.v.close else 0):    # the sheet's edge, turn on turn
            for e in (-1, 1):
                s.add(revolve("COIL TURN", "castiron", [(q - .004, e * w / 2), (q, e * (w / 2 + .004)), (q + .004, e * w / 2)], n, "x").moved(t=(s.x(m), 0, zc)))
        if s.near:
            for q in (-.32, .32):
                s.add(revolve("COIL BAND", "dark", [(r, q * w - .016), (r + .002, q * w - .016), (r + .002, q * w + .016), (r, q * w + .016)], n, "x").moved(t=(s.x(m), 0, zc)))
            for q in (-.25, .25):
                c = m + q * w
                a = np.linspace(math.pi * .95, math.pi * .05, 9)
                s.tube("LOAD STRAP", G.STRAP, [(c, -1.20, .01), *((c, (r + .006) * math.cos(t), zc + (r + .006) * math.sin(t)) for t in a), (c, 1.20, .01)], .014, 6)
            for e in (-1, 1):                                               # posts fore and aft
                for y in (-.70, .70):
                    s.box("COIL POST", "galv", (m + e * (w / 2 + .10) - .035, m + e * (w / 2 + .10) + .035), (y - .035, y + .035), (0, .95), .005)
                s.tube("COIL CHAIN", "steel", [(m + e * (w / 2 + .055), -.70, .85), (m + e * (w / 2 + .055), .70, .85)], .011, 6)
        far.append((d, d + w, r * .9, 0, zc + r))
        d += w + gap
    return s.ready(far)


def _coil_size(v):
    row, gap = _coil(v)
    r = row[0][0]
    return sum(w for _r, w in row) + gap * (len(row) - 1), max(2.42, 2 * r), -.64 + r * math.sqrt(2) + r + .02


# --------------------------------------------------------------------------------------------- upright in a well
def _rack(s, n, w, h, back=.16):
    """An A-frame: a foot to each side, posts leaning together, rubber the panes stand on. -> the lean, a share."""
    lean = .07
    for q in (1, -1):
        s.box("RACK FOOT", "body", (0, n), (.52, w / 2), (.0, .10), .008) if q > 0 else s.box("RACK FOOT", "body", (0, n), (-w / 2, -.52), (.0, .10), .008)
    m = max(3, round(n / 1.1))
    for d in np.linspace(.05, n - .05, m):
        s.box("RACK BEAM", "body", (d - .04, d + .04), (-w / 2 + .02, w / 2 - .02), (.02, .12), .005)
        for q in (1, -1):
            s.tube("RACK POST", "body", [(d, q * back, .10), (d, q * (back - lean * (h - .3)), h - .15)], .032, 8)
        if s.near:
            s.tube("RACK TIE", "body", [(d, -back * .7, h * .55), (d, back * .7, h * .55)], .020, 6)
    for z in (h * .30, h * .62, h - .18):
        y = back - lean * (z - .1)
        s.tube("RACK RAIL", "body", [(0, y, z), (n, y, z)], .025, 8, both=True)
    s.box("RACK RUBBER", "rubber", (.05, n - .05), (back + .02, .50), (.12, .145), .003, both=True)
    return lean


def glass(v):
    """Panes on both sides of a rack, with cork between them; bars hold them from outside."""
    s = Bench(v)
    n, w, h = _stand(v)
    lean = _rack(s, n, w, h)
    g, k = G.draw(2, 100 * n, 100 * h), int(v.number or 6)
    side = lambda q, y, z: q * (y - lean * (z - .15))                       # noqa: E731
    thick, y0 = .024, .20
    for q in (1, -1):
        y = y0
        for j in range(k if s.near else 1):
            t = thick if s.near else thick * k
            a, b = .10 + .25 * g.random() * (j > 0), n - .10 - (.9 * g.random() * (j > 1))
            top = h - .06 - (.7 * g.random() if j > 1 else 0)
            sec = [(side(q, y, .15), .15), (side(q, y + t, .15), .15), (side(q, y + t, top), top), (side(q, y, top), top)]
            s.add(plate("PANE", "pane" if j < k - 1 and s.near else "glass", sec, FRONT, s.x(b), s.x(a)))
            for d in (a + .12, b - .12) if s.v.close else ():
                for z in (.5, top - .3):
                    s.box("CORK", "wood", (d - .02, d + .02), tuple(sorted((side(q, y + t, z), side(q, y + t + .003, z)))), (z - .02, z + .02), 0, 0)
            y += t + .004
        for d in (n * .2, n * .5, n * .8):                                  # what presses on them
            s.tube("PANE HOLDER", "alu", [(d, side(q, y + .035, .25), .25), (d, side(q, y + .035, h - .3), h - .3)], .026, 8)
            for z in (.6, h * .62) if s.near else ():
                s.box("HOLDER PAD", "rubber", (d - .05, d + .05), tuple(sorted((side(q, y + .001, z), side(q, y + .012, z)))), (z - .06, z + .06), .002)
    return s.ready([(0, n, .45, .1, h - .1)])


def concrete(v):
    """Walls as they come from the factory: a hole for a window, wires that show, eyes to lift them by."""
    s = Bench(v)
    n, w, h = _stand(v)
    lean = _rack(s, n, w, h)
    g, k = G.draw(8, 100 * n, 100 * h), int(v.number or 2)
    for q in (1, -1):
        y = .22
        for j in range(max(1, k // 2 + (k % 2 if q > 0 else 0)) if k > 1 or q > 0 else 0):
            t, sh = .16, lean
            a, b = .05 + .3 * g.random() * (j > 0), n - .05 - .8 * g.random() * (j > 0)
            top = h - .02 - (.35 * g.random() if j else 0)
            holes = []
            if b - a > 3 and top > 2:
                c = a + (b - a) * (.30 + .15 * j)
                holes.append([(-c, 1.05), (-c - 1.2, 1.05), (-c - 1.2, top - .45), (-c, top - .45)])
                if b - a > 6:
                    c = a + (b - a) * .68
                    holes.append([(-c, .15), (-c - .95, .15), (-c - .95, 2.15), (-c, 2.15)] if top > 2.4 else [(-c, 1.05), (-c - .9, 1.05), (-c - .9, top - .45), (-c, top - .45)])
            m = plate("CONCRETE WALL", G.CONCRETE, [(-a, .15), (-b, .15), (-b, top), (-a, top)], SIDE, q * y if q > 0 else q * (y + t), q * (y + t) if q > 0 else q * y, .006 if s.near else 0, holes=holes if s.near else ())
            m.V = m.V - np.column_stack([np.zeros(len(m.V)), q * sh * (m.V[:, 2] - .15), np.zeros(len(m.V))])
            s.add(m)
            for d in (a + (b - a) * .2, b - (b - a) * .2) if s.near else ():
                yy = q * (y + t / 2 - sh * (top - .15))
                s.tube("LIFTING EYE", "steel", [(d - .05, yy, top - .02), (d - .04, yy, top + .010), (d + .04, yy, top + .010), (d + .05, yy, top - .02)], .008, 6)
            y += t + .03
        for d in (n * .18, n * .82) if k > 1 or q > 0 else ():
            s.tube("WALL HOLDER", "galv", [(d, q * (y + .03 - lean * .1), .22), (d, q * (y + .03 - lean * (h - .4)), h - .3)], .030, 8)
    return s.ready([(0, n, .45, .1, h)])


def _stand(v):
    long, high = (5.6, 2.95) if v._module.id == "glass" else (6.8, 2.90)
    room = _span(v) - .10
    return v.length or (long if room <= 0 else round(min(long, room), 2)), 1.36, v.height or high


_BUNKS = (("bunk_beams", "Logs lie between stakes"),)
_UPRIGHT = (("upright", "It stands upright in the open well of an inloader"),)
MODULES = (
    Load("logs", "Logs, cut to length", logs, weight=2, on="seat", asks=("bays", "body_high", "seat", "wide"), fields=(Field("cut", "Cut to", (Option("4", "4 m", 2), Option("3", "3 m", 1), Option("5", "5 m", 1), Option("6", "6 m", .5))),
         Field("thick", "How thick", (Option("mid", "About 0.30 m", 2), Option("thin", "About 0.20 m", 1), Option("thick", "About 0.45 m", 1)))), size=lambda v: (round(_span(v), 3), 2.36, max(.5, (v.body_high or 2.0) - .05)),
         needs=_BUNKS, mass=lambda v: min(26.0, .62 * .55 * 2.3 * max(.5, v.body_high or 2.0) * int(v.bays) * _pile(v)), close=True),
    Load("stems", "Long stems", stems, weight=1, on="ends", fields=(Number("length", "Length of the load", 8.0, 22.0, .5),), size=lambda v: (v.length or 15.0, 2.20, 1.80), needs=(("beam", "Long stems lie on two turning beams"),),
         mass=lambda v: 1.5 * (v.length or 15.0), close=True),
    Load("coils", "Steel coils in the well", coils, weight=2, on="seat", fields=(Number("number", "How many", 1, 4, 1, ""), Field("across", "Size", (Option("mid", "1.44 m across, 11 t", 2), Option("big", "1.84 m across, 28 t", 1), Option("small", "1.10 m across, 6 t", 1)))),
         size=_coil_size, needs=(("coil_well", "Coils with their hole along the road need the well made for them"),), mass=lambda v: sum(7.2 * math.pi * (r * r - .064) * w * .97 for r, w in _coil(v)[0]), close=True),
    Load("glass", "Panes of glass on a rack", glass, weight=2, on="seat", asks=("seat",), fields=(Number("length", "Length of the load", 2.0, 9.6, .1), Number("height", "Height of the load", 1.5, 3.3, .05), Number("number", "Panes a side", 1, 8, 1, "")), size=_stand,
         needs=_UPRIGHT, mass=lambda v: .9 + 2.5 * .012 * 2 * 2 * int(v.number or 6) * _stand(v)[0] * _stand(v)[2] * .8, close=True),
    Load("concrete", "Concrete walls on a rack", concrete, weight=2, on="seat", asks=("seat",), fields=(Number("length", "Length of the load", 2.0, 9.6, .1), Number("height", "Height of the load", 1.5, 3.6, .05), Number("number", "Walls", 1, 2, 1, "")), size=_stand,
         needs=_UPRIGHT, mass=lambda v: 1.2 + 2.4 * .16 * int(v.number or 2) * _stand(v)[0] * _stand(v)[2] * .85, close=True),
)
