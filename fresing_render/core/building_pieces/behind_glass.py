"""1018j. One shallow room per opening, including bays. All distances in metres.

The outside panes use the transparent balcony glass. A home glass shader on the
back wall keeps the distant, hour-dependent light behind the solid furniture.
"""
from __future__ import annotations

import math

from .mesh import Mesh

WOOD = ("frame", "timber oak")
MILK = ("frame", "paint #d6ccba")
IRON = ("frame", "steel dark")
LEAF = ("plant", "leaf")
CLAY = ("frame", "paint #a34f35")
DRESSINGS = ("tied", "pair", "single", "cafe", "net", "roller", "venetian", "roman", "vertical", "pleated")


def _drape(m, x, w, y, z, h, cloth, side, tied, pitch, lean):
    """Pleats narrow towards the tie. Each panel falls from a straight rod."""
    count = max(3, round(w / pitch)) * 6
    rows = []
    tie = .35 + .024*side
    waist = min(.56, .102/w)
    for t in ((0, .14, tie-.085, tie-.025, tie, tie+.025, tie+.1, .61, .81, 1)
              if tied else (0, .31, .68, 1)):
        pinch = 1 - .09*t
        if tied:
            # From the loop the cloth first falls nearly straight, then fans out.
            d = abs(t-tie)/(tie if t < tie else 1-tie)
            pinch = waist + ((.67 if t < tie else 1) - waist)*d**1.45
        row = []
        for k in range(count + 1):
            u, a = k / count, k * math.pi / 3
            wave = math.sin(a + .8*t + .42*math.sin(1.7*a + side))
            sag = .009*math.sin(math.pi*u) + .005*math.cos(a)
            row.append((x + side*w*u*pinch, y + .021*wave*pinch,
                        z + h*t + (1-t)*(lean*u - sag)))
        rows.append(row if side > 0 else row[::-1])
    for low, high in zip(rows, rows[1:]):
        for a, b, c, d in zip(low, low[1:], high[1:], high):
            m.face([a, b, c, d], cloth, smooth=True)
    if tied:
        x1 = x + side*w*waist
        m.box(min(x, x1), max(x, x1), y - .013, y + .013, z + tie*h - .013, z + tie*h + .013, cloth)


def bay_curtains(op, pts):
    """Short runs of net on the returns, hung from the underside of the bay lid."""
    if op.use != "home" or op.w < .95 or op.h < .48 or op.number % 3 != 1:
        return
    op.tag("blind")
    for p, q, side in ((pts[0], pts[1], 1), (pts[-2], pts[-1], -1)):
        length = math.dist(p, q)
        if length < .49:
            continue
        m = Mesh()
        m.tag = op.body.tag
        # Leave space for the handle on this side and for the next frame.
        a, b = .19, length-.19
        top = op.h-.027
        m.box(a, b, .176, .204, top, op.h-.003, MILK)
        _drape(m, a if side > 0 else b, (b-a)*(.89+.08*side), .19, .035, top-.035,
               ("cloth", "white"), side, False, .043, side*.004)
        op.body.add(m, (*p, 0), ((q[0]-p[0])/length, (q[1]-p[1])/length))


def dressing(op, x, w, y, z, top):
    m, n = op.body, op.number
    kind = DRESSINGS[n % len(DRESSINGS)]
    if op.use in ("work", "public"):
        kind = ("vertical", "venetian", "roller")[n % 3]
    cloth = ("cloth", ("cream", "white", "blue", "cream", "green", "red")[n // 3 % 6])
    h = top - z
    drop = .26 + .055 * (n % 9)
    lean = 0 if op.care == "new" else .003 * (n % 5 - 2)
    op.tag("blind")
    if kind == "cafe":
        top = z + h * .48
    m.box(x, x+w, y-.024, y+.024, top, top+.024, IRON)
    if kind == "roller":
        m.tube([(x, y, top), (x+w, y, top)], .019, cloth, caps=(True, True))
    if kind in DRESSINGS[:5]:
        if kind in ("net", "cafe"):
            cloth = ("cloth", "white")
        for side in (1, -1):
            if side < 0 and kind == "single":
                break
            width = drop if kind == "single" else .49 if kind == "net" else .18 + .032 * ((n + side) % 8)
            _drape(m, x if side > 0 else x+w, width*w, y, z+.021, top-z-.021, cloth,
                   side, kind == "tied", .038 if kind == "net" else .072, side*lean)
        return
    low = top - h*drop
    if kind == "vertical":
        count = max(2, round(w/.095))
        for i in range(count):
            a = x + i*w/count
            m.plank((a, y-.021), (a+.92*w/count, y+.021), -.001, .001, z+.015+i%3*.002, top, cloth)
    elif kind == "venetian":
        count = max(2, round((top-low)/.041))
        for i in range(count):
            a = low + i*(top-low)/count
            m.face([(x, y-.022, a), (x+w, y-.022, a), (x+w, y+.022, a+.024), (x, y+.022, a+.024)], WOOD)
        for a in (x+w*.15, x+w*.85):
            m.box(a-.006, a+.006, y-.024, y-.022, low, top, cloth)
        m.box(x, x+w, y-.024, y+.024, low-.021, low, WOOD)
    else:
        roman = kind == "roman"
        count = 1 if kind == "roller" else max(2, round((top-low)/(.16 if roman else .024)))
        prev = None
        for i in range(2*count+1):
            t = i/(2*count)
            yy = y if not i%2 or count == 1 else y-(.025 if roman else .012)
            row = [(x+w*u, yy, low+(top-low)*t + (1-t)*(lean*u - (.013 if roman else .003)*math.sin(math.pi*u)))
                   for u in (0, .25, .5, .75, 1)]
            if prev:
                for a, b, c, d in zip(prev, prev[1:], row[1:], row):
                    m.face([a, b, c, d], cloth, smooth=roman)
            else:
                m.tube(row, .009, MILK, n=6, caps=(True, True))
            prev = row


def plant(m, x, y, z, n):
    m.lathe([(.045, z), (.067, z+.108), (.073, z+.108), (.073, z+.12), (.062, z+.12), (.062, z+.11)],
            CLAY if n%3 == 0 else MILK, (x, y), caps=(False, False))
    m.lathe([(.062, z+.105), (.062, z+.11)], ("dark", ""), (x, y))
    for k in range(11):
        a = n + k * 2.4
        dx, dy = math.cos(a), .61 * math.sin(a)
        h = z + .19 + .025*((k*3+n)%7)
        base = (x+.024*dx, y+.024*dy, z+.11)
        tip = (x+.072*dx, y+.072*dy, h)
        m.tube([base, tip], .0024, LEAF, n=4)
        for side in (-1, 1):
            edge = (x+.109*dx-.033*dy*side, y+.109*dy+.033*dx*side, h+.036)
            mid = (x+.112*dx, y+.112*dy, h+.048)
            m.face([tip, edge, (x+.158*dx, y+.158*dy, h+.017), mid], LEAF)


def furniture(op, x, w, y, z, h):
    """Use a shelf as the base of a lamp, cupboard or a short kitchen run."""
    m, n = op.body, op.number
    op.tag("box")
    a, b = x + .08*w, x + .92*w
    top = z + min(.34, h*.29)
    kitchen = n%3 == 2
    m.box(a, b, y, y+.19, z, top, WOOD)
    for i in range(2):
        c = a + i*(b-a)/2
        m.box(c+.005, c+(b-a)/2-.005, y-.018, y, z+.008, top-.008, MILK if kitchen else WOOD)
        m.tube([(c+.25*(b-a), y-.018, top-.052), (c+.25*(b-a), y-.036, top-.052)],
               .011, IRON, caps=(False, True))
    m.box(a-.012, b+.012, y-.03, y+.19, top, top+.032, MILK if kitchen else WOOD)
    c, t = a+.69*(b-a), top+.032
    if kitchen:
        for i in range(3):
            m.lathe([(.04, t), (.04, t+.12+i*.02), (.027, t+.13+i*.02)], (MILK, CLAY, WOOD)[i],
                    (a+(b-a)*.22+i*min(.099, .5*(b-a)/2), y+.08))
    elif n%3 == 0:
        m.lathe([(.068, t), (.068, t+.012), (.012, t+.035), (.008, t+.27)], IRON, (c, y+.083))
        m.lathe([(.123, t+.209), (.069, t+.38)], ("cloth", "cream"), (c, y+.083), caps=(True, True))


def room(op, x, w, y, z, top):
    """y is the front of the inner sill. The returns carry the blind even in a bay."""
    m, n = op.body, op.number
    op.tag("ledge")
    m.box(x, x+w, y, y+.27, z, z+.024, MILK)
    op.tag("box")
    back = y+.58
    m.box(x, x+w, y+.27, back, z, z+.024, WOOD)
    for a in (x, x+w-.008):
        m.box(a, a+.008, y, back, z+.024, top, MILK)
    m.box(x, x+w, y, back, top, top+.012, MILK)
    m.face([(x, back, z), (x+w, back, z), (x+w, back, top), (x, back, top)], ("glass", op.use),
           pane=[(0, 0), (w, 0), (w, top-z), (0, top-z)], window=(w, top-z, 0.))
    if w < .31 or top-z < .32 or op.use == "store":
        return
    if w > .62 and top-z > .91 and op.use in ("home", "farm"):
        furniture(op, x, w, y+.37, z+.024, top-z)
        op.tag("plants")
        centre = None
        if n%4 != 3:
            # Centre the pot under a light, away from the mullion.
            count = max(1, int(op.word("leaves", 1)))
            centre = (.5 if count%2 else .25 if n%2 else .75)
            plant(m, x+w*centre, y+.114, z+.024, n)
        op.tag("ledge")
        a = x+w*(.72 if n%2 else .22)
        if centre is not None and abs(a-x-w*centre) < .24:
            a = x+.113 if centre >= .5 else x+w-.113
        if n%3 == 2:
            m.lathe([(.046, z+.024), (.068, z+.117), (.029, z+.172), (.029, z+.216)], CLAY, (a, y+.10))
        elif n%3 == 0:
            for i, look in enumerate((WOOD, MILK, ("frame", "paint blue"))):
                m.box(a-.106, a+.1-i*.006, y+.031+i*.005, y+.18, z+.024+i*.029, z+.053+i*.029, look)
    dressing(op, x+.008, w-.016, y+.246, z+.024, top-.024)
