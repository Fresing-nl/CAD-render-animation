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


def parasol(m, diameter, h, which, shut=False, roof=None):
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
    elif roof is not None:
        _hip(m, diameter, h-.08, roof, cloth)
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


def terrace(op, width, which, old, plan=0, furniture=0, roof=0, closed=False):
    """One bay of paving, clear of the door. Keep the table clear of the parasol's base."""
    if not op.close:
        return
    op.tag("chairs")
    m = op.shared
    if plan:
        _layout(op, width, which, old, plan, furniture, roof, closed)
        return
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
    _cups(m, cx, y)


def _cups(m, cx, y, height=.732):
    if height != .732:
        q = Mesh(m.tag)
        _cups(q, 0, 0)
        m.add(q, (cx, y, height-.732))
        return
    for side in (-1, 1):
        x = cx+.157*side
        m.lathe([(.065, .732), (.079, .741), (.076, .746)], ("frame", "plastic white"), (x, y), 20)
        m.lathe([(.032, .746), (.045, .811), (.041, .811), (.039, .796)], ("frame", "plastic cream"), (x, y), 20)
        m.lathe([(.039, .797), (.039, .798)], BLACK, (x, y), 20)
        m.tube([(x+.04*side+.022*side*math.sin(math.pi*i/8), y, .781+.019*math.cos(math.pi*i/8)) for i in range(9)],
               .004, ("frame", "plastic white"), n=6)


def _hip(m, diameter, top, roof, cloth):
    """Square hip, two-ended ridge or six radial ribs. Fall to a free, piped edge."""
    r = min(diameter/2, (1.1, 1.4, .95)[roof])
    d = .9 if roof == 1 else r
    ridge = .45 if roof == 1 else 0
    tips = [(-r, -d), (r, -d), (r, d), (-r, d)]
    if roof == 2:
        tips = [(r*math.cos(i*math.pi/3), r*math.sin(i*math.pi/3)) for i in range(6)]
    runner = top-.59
    for z in (runner, top-.026):
        m.lathe([(.034, z-.048), (.06, z-.032), (.06, z+.012), (.033, z+.018)], BLACK, n=16)
    if ridge:
        m.tube([(-ridge, 0, top-.026), (ridge, 0, top-.026)], .028, METAL, caps=CAPS)
        for s in (-1, 1):
            m.tube([(0, 0, runner), (s*ridge, 0, top-.026)], .013, METAL)
    for i, (x, y) in enumerate(tips):
        u, v = tips[(i+1) % len(tips)]
        a, b = math.copysign(ridge, x), math.copysign(ridge, u)
        start = (a, 0, top-.026)
        end = (x, y, top-.39)
        m.tube([start, end], .015, METAL, n=6, caps=CAPS)
        m.tube([(0, 0, runner), ((x+a)/2, y/2, top-.208)], .012, METAL, n=6)
        dx, dy = (x-a)/math.hypot(x-a, y), y/math.hypot(x-a, y)
        for s in (-1, 1):
            m.tube([(a+.032*dx-s*.013*dy, .032*dy+s*.013*dx, top-.03),
                    (a+.083*dx-s*.013*dy, .083*dy+s*.013*dx, top-.05)], .01, BLACK, n=6)
        m.tube([(a+.064*dx-s*.026*dy, .064*dy+s*.026*dx, top-.044) for s in (-1, 1)],
               .006, METAL, n=8, caps=CAPS)
        # One strip per gore. Close the tiny apex separately to avoid zero-area quads.
        rows = []
        for j in range(9):
            f = j/8
            row = []
            for t in (.018, .25, .5, .75, .95, 1):
                z = top-.375*t-.043*4*f*(1-f)*t
                row.append(((a+(b-a)*f)*(1-t)+(x+(u-x)*f)*t, (y+(v-y)*f)*t, z))
            rows.append(row)
        shade = cloth if i % 2 == 0 or ridge else CREAM
        skin(m, rows, shade, sides=False)
        m.face([(a, 0, top), rows[0][0], rows[-1][0]]+([(b, 0, top)] if a != b else []), shade)
        m.tube([row[-1] for row in rows], .007, CREAM, n=6)
        m.tube(rows[0], .004, CREAM, n=5)
        m.tube([end, (x-.045*dx, y-.045*dy, top-.368)], .022, CREAM, n=8, caps=CAPS)
        m.face([(u, v, z+.003) for u, v, z in (rows[0][-2], rows[0][-1], rows[1][-1])], CREAM)


def _screen(m, x, y):
    for v in (y, y-1.4):
        m.box(x-.065, x+.065, v-.065, v+.065, 0, .032, BLACK)
        m.box(x-.025, x+.025, v-.023, v+.023, .032, 1.32, METAL)
        m.box(x-.01, x+.01, v-.032, v+.032, .15, 1.27, BLACK)
    for z in (.12, 1.27):
        m.box(x-.015, x+.015, y-1.377, y-.023, z, z+.03, BLACK)
    m.face([(x, v, h) for v, h in ((y-1.37, .15), (y-.03, .15), (y-.03, 1.27), (y-1.37, 1.27))], ("panel", "glass"))


def _top(m, x, y, kind, cups):
    if kind == 2:
        for t in (-.22, .22):
            for s in (-1, 1):
                m.lathe([(.018, 0), (.018, .016)], BLACK, (x+t+s*.015, y+s*.269), 8)
                m.tube([(x+t+s*.015, y+s*.269, .016), (x+t+s*.015, y-s*.269, .71)], .015, OAK, n=4, caps=CAPS)
            m.tube([(x+t-.04, y, .361), (x+t+.04, y, .361)], .009, BLACK, caps=CAPS)
    elif kind == 3:
        m.lathe([(.249, 0), (.244, .032), (.078, .08), (.043, .16), (.05, .574), (.119, .702)], BLACK, (x, y), 18)
    else:
        n = 3 if kind else 4
        for i in range(n):
            angle = i*math.tau/n+math.pi/4
            a, b = x+.26*math.cos(angle), y+.26*math.sin(angle)
            m.tube([(a, b, .018), (x, y, .17 if kind else .044)], .018, BLACK, n=6, caps=CAPS)
            m.lathe([(.021, 0), (.021, .018)], BLACK, (a, b), 8)
        m.lathe([(.038, .024), (.032, .651), (.11, .702)], BLACK, (x, y), 14)
    if kind in (0, 2):
        r = .35 if kind else .31
        for j in range(6):
            a = x-r+2*r*j/6
            m.box(a, a+2*r/6-.003, y-r, y+r, .702, .732, OAK)
        for v in (y-.19, y+.19):
            m.box(x-r+.03, x+r-.03, v-.018, v+.018, .67, .702, BLACK)
        m.box(x-.044, x+.044, y-.21, y+.21, .654, .702, BLACK)
    else:
        r = .29 if kind == 1 else .325
        m.lathe([(r-.01, .702), (r, .706), (r, .728), (r-.006, .732)], METAL, (x, y), 28, caps=CAPS)
        m.lathe([(r-.012, .731), (r-.012, .7325)], ("sill", "stone cream") if kind == 3 else OAK, (x, y), 28)
    if cups:
        _cups(m, x, y)


def _seat(m, x, y, turn, kind, old):
    if kind == 0:
        chair(m, x, y, turn, old=old)
        return
    q = Mesh(m.tag)
    wood = OAK if kind == 3 else METAL
    for s in (-1, 1):
        for t in (-1, 1):
            u, v = s*.176, t*.161
            q.lathe([(.016, 0), (.016, .01)], BLACK, (u, v), 8)
            q.tube([(u, v, .009), (s*.14, t*(-.14 if kind == 2 else .14), .44)], .014, wood, caps=CAPS)
    q.lathe([(.18, .423), (.199, .434), (.192, .46)], OAK, n=20, caps=CAPS)
    path = [(-.146, .123, .427)]+[(.185*math.cos(i*math.pi/12), .18, .634+.20*math.sin(i*math.pi/12))
                                 for i in range(12, -1, -1)]+[(.146, .123, .427)]
    q.tube(path, .014, wood, caps=CAPS)
    if kind == 1:
        for i in range(-4, 5):
            u = .029*i
            q.tube([(u, .18, .62), (u, .18, .83-3*u*u)], .009, OAK, n=5)
        q.tube([(-.18, .18, .62), (.18, .18, .62)], .013, METAL)
        for i in range(9):
            a = 1.31+i*.064
            q.tube([((.185+.016*math.cos(t))*math.cos(a), .18+.016*math.sin(t),
                     .634+(.2+.016*math.cos(t))*math.sin(a)) for t in (j*math.pi/4 for j in range(9))], .002, OAK, n=4)
    elif kind == 3:
        q.tube([(.18*math.cos(i*math.pi/10), .18, .63-.136*math.sin(i*math.pi/10)) for i in range(11)], .011, OAK)
    else:
        q.box(-.18, .18, .154, .182, .66, .737, OAK)
    m.add(q, (x, y, 0), (math.cos(turn), math.sin(turn)))


def _layout(op, w, seed, old, plan, furniture, roof, closed):
    """Keep a passage at the street edge. No seat shares the footprint of a canopy foot."""
    m, c = op.shared, w/2
    y = (-1.12, -.36, -1.69, -1.02, -1.76, -1.68)[plan-1]
    if plan == 1:
        for j in range(6):
            v = -.26-j*.075
            m.box(.24, w-.24, v-.068, v, .41, .445, OAK)
        for x in (.31, w-.31):
            m.box(x-.025, x+.025, -.67, -.26, 0, .41, BLACK)
            m.box(x-.026, x+.026, -.283, -.25, .41, .94, BLACK)
        for z in (.55, .68, .81):
            m.box(.24, w-.24, -.302, -.281, z, z+.104, OAK)
    if plan == 2:
        m.box(.16, w-.16, -.51, -.19, 1.008, 1.05, OAK)
        for x in (.25, w-.25):
            m.box(x-.024, x+.024, -.48, -.22, 0, 1.008, BLACK)
        for x in (c-.65, c, c+.65):
            m.lathe([(.178, 0), (.177, .018), (.025, .076), (.025, .73)], BLACK, (x, -.89), 16)
            m.lathe([(.167, .73), (.173, .768)], OAK, (x, -.89), 18, caps=CAPS)
            m.tube([(x-.14, -1.02, .29), (x, -.89, .29), (x+.14, -1.02, .29)], .014, METAL)
        if not closed:
            _cups(m, c, y, 1.05)
    else:
        if plan == 5:
            for x in (.09, w-.09):
                _screen(m, x, -1.05)
        # Allow for the spread of a turned chair beside the foot slabs.
        gap = .57 if plan in (3, 5, 6) else .51
        for i, x in enumerate((c-gap, c+gap)):
            kind = (1, 3)[furniture % 2] if plan == 3 else furniture
            _top(m, x, y, kind, not closed and (i == seed % 2 or seed % 3 == 1))
            if closed:
                if i == 0:
                    chair(m, x, y-.69, math.pi, 2+seed%3, old)
            else:
                pull = .03*((seed+3*i)%4)
                angle = .082+.042*((seed+i)%4)
                _seat(m, x, y-.62-pull, math.pi+angle*(-1)**i, kind, old)
                if plan != 1:
                    _seat(m, x, y+.61+pull*.6, -angle*(-1)**i, kind, old)
    if plan in (3, 5, 6):
        q = Mesh(m.tag)
        parasol(q, min(w-.18, 2.8), 2.58, seed, closed, roof)
        m.add(q, (c, -2.93, 0))
    if plan in (1, 4):
        q = Mesh(m.tag)
        board(q, 0, 0)
        m.add(q, (.42 if seed % 2 else w-.42, -2.52, -min(p[2] for p in q.V)))
    if plan == 6:
        op.tag("plants")
        for a in (c-.912, c+.012):
            q = Mesh(m.tag)
            planter(q, .9, seed)
            m.add(q, (a, -3.55, 0))
        m.box(c-.04, c+.04, -3.67, -3.62, .12, .17, BLACK)
