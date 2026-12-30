"""1018m. Street furniture in metres. The parasol stands at the origin with its finial at h."""
from __future__ import annotations

import math
from functools import lru_cache

from .mesh import Mesh

METAL = ("frame", "aluminium grey")
BLACK = ("frame", "steel black")
OAK = ("frame", "timber oak")
CREAM = ("cloth", "cream")
CAPS = (True, True)


def skin(m, rows, look, offset=(0, 0, -.003), uv=None, sides=True):
    """Sewn sheet with a reverse and bound edges. Rows advance in v, columns in u."""
    back = [[tuple(x + t for x, t in zip(p, offset)) for p in row] for row in rows]
    for j in range(len(rows) - 1):
        for i in range(len(rows[j]) - 1):
            ids = ((j, i), (j, i+1), (j+1, i+1), (j+1, i))
            coords = [uv[y][x] for y, x in ids] if uv else None
            m.face([rows[y][x] for y, x in ids], look, coords, smooth=True)
            m.face([back[y][x] for y, x in reversed(ids)], look, coords[::-1] if coords else None, smooth=True)
    for edge in (0, -1):
        pairs = [(rows[edge], back[edge])]
        if sides:
            pairs.append(([r[edge] for r in back], [r[edge] for r in rows]))
        for front, rear in pairs:
            for a, b, c, d in zip(front, front[1:], rear[1:], rear):
                m.face([a, b, c, d] if edge else [d, c, b, a], look)


def _foot(m, tank):
    if tank:
        m.lathe([(.245, 0), (.27, .018), (.265, .095), (.24, .12), (.085, .127), (.062, .16)],
                ("frame", "plastic dark"), n=32)
        m.lathe([(.032, .12), (.032, .137), (.028, .14)], BLACK, (.16, 0), 12, False)
    else:
        for i in (-1, 1):
            for j in (-1, 1):
                x, y = .158*i, .158*j
                m.box(x-.133, x+.133, y-.133, y+.133, 0, .052, ("sill", "stone grey"))
        for turn in ((1, 0), (0, 1)):
            bar = Mesh(m.tag)
            bar.box(-.3, .3, -.024, .024, 0, .053, BLACK)
            bar.box(-.3, .3, -.036, .036, .053, .061, METAL)
            m.add(bar, d=turn)
    m.lathe([(.065, .06 if not tank else .16), (.044, .19), (.036, .29), (.04, .30), (.04, .32)], BLACK, n=20)
    m.tube([(.033, 0, .26), (.065, 0, .26)], .006, METAL)
    m.tube([(.062, 0, .24), (.062, 0, .28)], .009, BLACK, caps=CAPS)


def _cover(m, r, h, cloth):
    # A loose hem below the tie and eight folds whose phase drifts towards the crown.
    low = h - 1.05*r - .13
    rings = []
    for t, radius in ((0, .14), (.03, .14), (.23, .114), (.43, .079), (.48, .078), (.6, .102), (.92, .076), (1, .035)):
        row = []
        for i in range(65):
            a = math.tau*i/64
            d = radius * (1 + (.045 if .42 < t < .49 else .18)*math.cos(8*a + 1.4*t))
            row.append((d*math.cos(a), d*math.sin(a), low + (h-.05-low)*t + .009*(1-t)*math.sin(5*a)))
        rings.append(row)
    for j, (a, b) in enumerate(zip(rings, rings[1:])):
        for i in range(64):
            m.face([a[i], a[i+1], b[i+1], b[i]], BLACK if j == 3 else cloth, smooth=True)
    m.face(rings[0][:-1][::-1], cloth)
    m.face(rings[-1][:-1], cloth)
    m.tube(rings[0], .005, CREAM, n=5)
    z = low + (h-.05-low)*.45
    m.box(-.018, .018, -.087, -.073, z-.02, z+.02, METAL)


def canopy(m, r, top, which, cloth, count=8):
    """Crown, ribs, braces and vented fabric. top is the peak of the large sheet."""
    rise = .30*r
    runner = top - rise - .18
    pole = METAL if which % 2 else OAK
    for z in (runner, top-.02):
        m.lathe([(.035, z-.073), (.039, z-.04), (.063, z-.023), (.064, z+.005), (.044, z+.015)], BLACK, n=24)
    for i in range(count):
        a = i * math.tau / count
        u, v = math.cos(a), math.sin(a)
        b = a + math.tau / count
        du, dv = math.cos(b)-u, math.sin(b)-v

        def on_rib(t):
            return r*t*u, r*t*v, top - rise*t - .016
        m.tube([on_rib(.04/r), on_rib(1)], .015, pole, n=4, caps=CAPS)
        m.tube([(.049*u, .049*v, runner-.009), on_rib(.53)], .01, pole, n=6, caps=CAPS)
        x, y, z = on_rib(.53)
        m.tube([(x-v*s, y+u*s, z) for s in (-.019, .019)], .017, BLACK, n=10, caps=CAPS)
        m.tube([on_rib(.965), on_rib(1.005)], .019, CREAM, n=8, caps=CAPS)
        m.tube([on_rib(.16), (.16*r*u, .16*r*v, top+.002)], .007, METAL)
        colour = CREAM if which % 3 and i % 2 else cloth
        for vent in (False, True):
            rows = []
            for j in range(11):
                s = j/10
                bow = 4*s*(1-s)
                row = []
                for k in range(5 if vent else 10):
                    t = .02 + .20*k/4 if vent else .146 + .854*k/9
                    sag = (.032 + which % 4*.005)*bow*math.sin(math.pi*t/2)
                    z = top - rise*t - sag + (.064 - .1*t if vent else 0)
                    row.append((r*t*(u+s*du), r*t*(v+s*dv), z))
                rows.append(row)
            skin(m, rows, colour, sides=False)
            edge = [row[-1] for row in rows]
            m.tube(edge, .004 if vent else .006, CREAM, n=6, caps=CAPS)
            m.tube(rows[0], .0035, colour, n=5, caps=CAPS)
            if not vent and which % 2:
                hem = [(x, y, z-.115-.006*math.cos(j*1.25)) for j, (x, y, z) in enumerate(edge)]
                skin(m, [hem, edge], colour, (-.003*u, -.003*v, 0))
                m.tube(hem, .005, CREAM, n=6, caps=CAPS)


def parasol(m, diameter, h, which, shut=False):
    """Pole model, including its foot and crank. No building or Blender state required."""
    _foot(m, which % 2)
    m.lathe([(.024, .32), (.024, h-.04), (.038, h-.04), (.038, h-.015), (.016, h)],
            METAL if which % 2 else OAK, n=20)
    m.lathe([(.026, .87), (.045, .896), (.045, .97), (.026, .99)], BLACK, n=16)
    m.tube([(0, -.037, .935), (0, -.071, .935), (.075, -.071, .891), (.075, -.148, .891)], .009, METAL, caps=CAPS)
    m.tube([(.075, -.087, .891), (.075, -.151, .891)], .017, BLACK, n=12, caps=CAPS)
    cloth = ("cloth", ("cream", "red", "green", "blue", "yellow")[which % 5])
    if shut:
        _cover(m, diameter/2, h, cloth)
    else:
        canopy(m, diameter/2, h-.105, which, cloth)


def _single(op, diameter, h, which, shut):
    if op.close:
        op.tag("chairs")
        parasol(op.shared, diameter, h, which, shut)


PIECES = {"life/parasol": _single}
