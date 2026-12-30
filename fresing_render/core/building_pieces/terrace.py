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


def age(care):
    return 0 if care in ("new", "renovated") else 1 if care == "lived in" else 2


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
            d = radius * (1 + (.045 if .42 < t < .49 else .31)*math.cos(8*a + 2.7*t))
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
            return r*t*u, r*t*v, top - rise*t - .024
        m.tube([on_rib(.04/r), on_rib(1)], .015, pole, n=4, caps=CAPS)
        m.tube([(.049*u, .049*v, runner-.009), on_rib(.53)], .01, pole, n=6, caps=CAPS)
        x, y, z = on_rib(.53)
        m.tube([(x-v*s, y+u*s, z-.009) for s in (-.019, .019)], .014, BLACK, n=10, caps=CAPS)
        m.tube([on_rib(.965), (r*u, r*v, top-rise-.013)], .019, CREAM, n=8, caps=CAPS)
        m.tube([on_rib(.16), (.16*r*u, .16*r*v, top-.16*rise+.043)], .007, METAL)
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


@lru_cache(maxsize=12)
def _sprig(kind, variant):
    """0818's growth rules with fewer stems for a young plant in a pot."""
    from .. import plant_sets, plant_ways
    plant = plant_sets.plants()[kind]
    buf = plant_ways.grow(plant.way, dict(plant.grow, stems=9, points=70, twigs=115, per=8, leaf=.139, wide=.42), variant+1, "DETAILED")
    v = buf.verts()
    v /= max(abs(v[:, :2]).max(), .01)
    colours = {"bark": OAK, "flower_lavender": ("cloth", "blue"), "flower_pink": ("cloth", "red")}
    return v, [(f, colours.get(name, ("plant", "leaves"))) for f, name in zip(buf.f, buf.m)]


def plant(m, x, y, z, radius, seed):
    v, faces = _sprig(("azalea", "lavender")[seed % 2], seed % 5)
    pts = (v * (radius, radius, radius*1.35) + (x, y, z)).tolist()
    for f, look in faces:
        m.face([pts[i] for i in f], look)


def planter(m, w, seed, high=.42, depth=.32, feet=True):
    """The back edge lies on y=0."""
    rim = .022
    wood = OAK if seed % 2 else ("frame", "timber green")
    if feet:
        for x in (.035, w-.075):
            m.box(x, x+.04, -depth+.02, -.02, 0, .04, BLACK, skip="u")
    m.box(rim, w-rim, -depth+rim, -rim, .04, high-.055, ("frame", "timber dark"))
    n = max(2, round(high/.08))
    for j in range(n):
        low = .04 + j*(high-.04)/n
        z = low + (high-.04)/n-.004
        for y in (-depth, -rim):
            m.box(0, w, y, y+rim, low, z, wood)
        for x in (0, w-rim):
            m.box(x, x+rim, -depth+rim, -rim, low, z, wood)
    for i in range(3):
        plant(m, w*(i+.5)/3, -depth/2, high-.055, min(depth*.78, w*.27), seed+i)


def chair(m, x, y, turn, stack=1, old=False):
    """Stacking café chair. Each successive seat lies forward of the lower back."""
    q = Mesh(m.tag)
    for i in range(stack):
        h, a = .432 + i*.073, -.079*i
        for s in (-1, 1):
            u = s*.199
            for sign in (-1, 1):
                q.lathe([(.014, h-.432), (.014, h-.416)], BLACK, (u+s*.022, a+sign*.199), 8)
                q.tube([(u+s*.022, a+sign*.199, h-.424), (u, a+sign*.159, h-.013)],
                       .011, METAL, caps=CAPS)
            q.tube([(u, a-.185, h-.012), (u, a+.166, h-.012), (u, a+.222, h+.39)], .013, METAL, caps=CAPS)
            for offset in (-.086, .086):
                # Rubber stacking stops bear on the lower seat.
                q.box(s*.165-.014, s*.165+.014, a+offset-.012, a+offset+.012, h-.054, h-.012, BLACK)
                q.box(min(u, s*.15), max(u, s*.15), a+offset-.014, a+offset+.014, h-.012, h, METAL)
        for k in range(5):
            b = a-.195+.078*k
            q.box(-.187, .187, b, b+.072, h, h+.019, ("frame", "timber grey") if old and k == 1 else OAK)
        for k in range(3):
            b = a+.18+.009*k
            q.box(-.208, .208, b-.016, b, h+.19+k*.066, h+.25+k*.066, OAK)
            for u in (-.198, .198):
                q.tube([(u, b-.019, h+.22+k*.066), (u, b+.031, h+.22+k*.066)], .006, BLACK, caps=CAPS)
    m.add(q, (x, y, 0), (math.cos(turn), math.sin(turn)))


def table(m, x, y):
    m.lathe([(.245, 0), (.245, .012), (.23, .024), (.055, .045), (.035, .08), (.035, .65), (.12, .694)],
            BLACK, (x, y), 24)
    m.lathe([(.30, .694), (.314, .70), (.315, .726), (.309, .732)], OAK, (x, y), 36)


def board(m, x, y):
    for sign in (-1, 1):
        for u in (x-.218, x+.218):
            m.tube([(u, y+sign*.20, .006), (u, y, .87)], .025, OAK, n=4, caps=CAPS)
        for z, r in ((.17, .16), (.822, .01)):
            m.tube([(x-.22, y+sign*r, z), (x+.22, y+sign*r, z)], .024, OAK, n=4, caps=CAPS)
        edge = [(y+sign*r, z) for z, r in ((.17, .16), (.822, .01))]
        skin(m, [[(u, v, z) for u in (x-.208, x+.208)] for v, z in edge], BLACK, (0, .01, 0))
    # Chalk strokes and a small cup motif, no shop name.
    for i, length in enumerate((.27, .19, .23, .25, .16)):
        z = .29+.057*i
        v = y-.20+.23*z-.007
        m.tube([(x-.145, v, z), (x-.145+length, v, z)], .0045, CREAM, n=5)
    m.tube([(x+u, y-.21+.23*z, z) for u, z in ((-.08, .705), (-.046, .61), (.046, .61), (.08, .705), (-.08, .705))], .007, CREAM)
    m.tube([(x-.245, y, .86), (x+.245, y, .86)], .008, METAL, caps=CAPS)
    m.tube([(x-.22, y-.14, .26), (x-.22, y+.14, .26)], .006, BLACK)


def terrace(op, width, which, old):
    """One bay of paving, clear of the door. Keep the table clear of the parasol's base."""
    if not op.close:
        return
    op.tag("chairs")
    m = op.shared
    cx = width/2
    shut = which % 5 == 0
    q = Mesh(m.tag)
    parasol(q, min(width-.24, 2.45), 2.58, which, shut)
    m.add(q, (cx, -2.80, 0))
    places = [cx] if shut or width < 4.12 else [cx-.94, cx+.94]
    for j, centre in enumerate(places):
        _setting(m, centre, -2.08-.12*j, shut, old)
    board(m, width-.39, -3.55)
    # Glazed windbreak, held by two shoes and channels on the left.
    for y in (-1.68, -3.68):
        m.box(.02, .14, y-.065, y+.065, 0, .025, BLACK)
        m.box(.06, .1, y-.02, y+.02, .025, 1.29, BLACK)
    for h in (.145, 1.24):
        m.box(.065, .095, -3.66, -1.70, h, h+.032, METAL)
    # A single optical surface like the balcony screens. Two opposing back
    # faces give total internal reflection at a grazing angle.
    m.face([(.08, -3.66, .177), (.08, -1.70, .177), (.08, -1.70, 1.24), (.08, -3.66, 1.24)], ("panel", "glass"))
    op.tag("plants")
    q = Mesh(m.tag)
    planter(q, min(.94, cx-.24), which)
    m.add(q, (.19, -3.39, 0))


PIECES["life/terrace"] = terrace


def _setting(m, cx, y, shut, old):
    table(m, cx, y)
    chair(m, cx-.64, y-.04, 1.79 if shut else 1.53, 4 if shut else 1, old)
    if shut:
        return
    chair(m, cx+.64, y+.035, -1.42, 1, old)
    for side in (-1, 1):
        x = cx+.157*side
        m.lathe([(.065, .732), (.079, .741), (.076, .746)], ("frame", "plastic white"), (x, y), 20)
        m.lathe([(.032, .746), (.045, .811), (.041, .811), (.039, .796)], ("frame", "plastic cream"), (x, y), 20)
        m.lathe([(.039, .797), (.039, .798)], BLACK, (x, y), 20)
        m.tube([(x+.04*side+.022*side*math.sin(math.pi*i/8), y, .781+.019*math.cos(math.pi*i/8)) for i in range(9)],
               .004, ("frame", "plastic white"), n=6)
