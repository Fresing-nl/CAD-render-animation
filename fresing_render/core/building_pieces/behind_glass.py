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


def _drape(m, x, w, y, z, h, cloth, side, tied, pitch, lean, gathered=False):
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
            if gathered:
                a += .72*math.sin(13*u+side) + .43*math.sin(23*u-side)
                pinch = 1 - .009*t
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
    choice = op.words.get("interior")
    if choice and op.use in ("home", "farm", "shop"):
        index, _, _, band, _ = choice
        drop = (.20, .50, .85)[band]
        if index >= 10 and h > .55 and w > .48:
            return _layered(m, index, x, w, y, z, top, cloth, drop, lean)
        kind = DRESSINGS[index % 10]
    if kind == "cafe":
        top = z + h * .48
    if choice and kind in DRESSINGS[:5]:
        _rod(m, x, x+w, y, top, .006 if kind == "cafe" else .0125)
    else:
        m.box(x, x+w, y-.024, y+.024, top, top+.024, IRON)
    if kind == "roller":
        m.tube([(x, y, top), (x+w, y, top)], .019, cloth, caps=(True, True))
    if kind in DRESSINGS[:5]:
        if kind in ("net", "cafe"):
            cloth = ("cloth", "white")
        if choice and kind != "cafe":
            for a in (x, x+w):
                m.tube([(a,y,top),(a,y+.065,top)],.005,IRON)
                ring = [(a,y+.022*math.cos(i*math.pi/6),top+.022*math.sin(i*math.pi/6)) for i in range(13)]
                m.tube(ring,.003,IRON,n=5)
            if w > 1.6:
                m.tube([(x+w/2,y,top),(x+w/2,y,top+.025)],.006,IRON)
        for side in (1, -1):
            if side < 0 and kind == "single":
                break
            width = drop if kind == "single" else .49 if kind == "net" else .18 + .032 * ((n + side) % 8)
            if choice and kind != "cafe":
                edge = x if side > 0 else x+w
                for i in range(max(1, int(width*w/.09))):
                    a = edge+side*(.04+i*.09)
                    m.box(a-.006,a+.006,y-.012,y+.012,top-.055,top,cloth)
                if kind == "tied":
                    t = z+.021+(.35+.024*side)*(top-z-.021)
                    m.tube([(edge,y+.035,t),(edge+.014*side,y+.035,t),(edge+.014*side,y,t)],.0035,IRON)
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
    group = op.words["interior"][1] if "interior" in op.words else n%3
    if group >= 3:
        return _setting(m, group, a, b, y, z, h)
    kitchen = group == 2
    m.box(a, b, y, y+.19, z, top, WOOD, buried="du")  # sits on the floor, under the worktop
    for i in range(2):
        c = a + i*(b-a)/2
        m.box(c+.005, c+(b-a)/2-.005, y-.018, y, z+.008, top-.008, MILK if kitchen else WOOD, buried="b")
        m.tube([(c+.25*(b-a), y-.018, top-.052), (c+.25*(b-a), y-.036, top-.052)],
               .011, IRON, caps=(False, True))
    if kitchen and "interior" in op.words and b-a >= 1.05:
        # Only the near edge of a sink fits in this shallow room.
        x = b-.52
        m.box(a-.012,x,y-.03,y+.19,top,top+.032,MILK)
        m.box(x+.46,b+.012,y-.03,y+.19,top,top+.032,MILK)
        for v in (y-.03,y+.165):
            m.box(x,x+.46,v,v+.025,top,top+.032,MILK)
        m.box(x,x+.46,y-.005,y+.165,top,top+.002,IRON)
        m.tube([(x+.48,y+.152,top+.032),(x+.48,y+.152,top+.221),
                (x+.448,y+.152,top+.252),(x+.36,y+.105,top+.252),(x+.36,y+.105,top+.211)],.01,IRON)
    else:
        m.box(a-.012, b+.012, y-.03, y+.19, top, top+.032, MILK if kitchen else WOOD)
    c, t = a+.69*(b-a), top+.032
    if kitchen:
        for i in range(3):
            m.lathe([(.04, t), (.04, t+.12+i*.02), (.027, t+.13+i*.02)], (MILK, CLAY, WOOD)[i],
                    (a+(b-a)*.22+i*min(.099, .5*(b-a)/2), y+.08))
    elif group == 0:
        m.lathe([(.068, t), (.068, t+.012), (.012, t+.035), (.008, t+.27)], IRON, (c, y+.083))
        m.lathe([(.123, t+.209), (.069, t+.38)], ("cloth", "cream"), (c, y+.083), caps=(True, True))


def room(op, x, w, y, z, top):
    """y is the front of the inner sill. The returns carry the blind even in a bay."""
    m, n = op.body, op.number
    op.tag("ledge")
    if "interior" in op.words:
        m.tube([(x,y+.264,z+.018),(x+w,y+.264,z+.018)],.006,MILK)
        m.box(x,x+w,y,y+.264,z,z+.024,MILK)
        m.box(x,x+w,y+.264,y+.27,z,z+.018,MILK,buried="fb")
    else:
        m.box(x, x+w, y, y+.27, z, z+.024, MILK, buried="b")
    op.tag("box")
    back = y+.58
    # The two boards meet. With a recessed sill the last 6 mm of the
    # floor edge can still be seen above the lower trim.
    m.box(x, x+w, y+.27, back, z, z+.024, WOOD, buried="" if "interior" in op.words else "f")
    for a in (x, x+w-.008):
        m.box(a, a+.008, y, back, z+.024, top, MILK, buried="u" if "interior" in op.words else "ud")
    m.box(x, x+w, y, back, top, top+.012, MILK)
    m.face([(x, back, z), (x+w, back, z), (x+w, back, top), (x, back, top)], ("glass", op.use),
           pane=[(0, 0), (w, 0), (w, top-z), (0, top-z)], window=(w, top-z, 0.))
    if w < .31 or top-z < .32 or op.use == "store":
        return
    if w > .62 and top-z > .91 and op.use in ("home", "farm"):
        furniture(op, x, w, y+.37, z+.024, top-z)
        op.tag("plants")
        if "interior" in op.words:
            _, _, kind, _, side = op.words["interior"]
            _ornament(m, kind, x+w*(.30 if side else .70), y+.114, z+.024, n)
            return dressing(op, x+.008, w-.016, y+.246, z+.024, top-.024)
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


def _rod(m, a, b, y, top, radius=0.006):
    m.tube([(a, y, top), (b, y, top)], radius, IRON, caps=(True, True))
    for x, sign in ((a, 1), (b, -1)):
        m.tube([(x, y, top), (x + 0.018 * sign, y, top)], radius + 0.004, MILK, caps=(False, True))


def _layered(m, kind, x, w, y, z, top, cloth, drop, lean):
    """The first runner faces the glass. Allow room for the second behind it."""
    end, h = x + w, top - z
    if kind in (10, 12, 19):
        if kind == 10:
            # Leave both gathered stacks visible through the opening even
            # when the cloth material has no transmission.
            inset = min(0.16, w * 0.19)
            _rod(m, x, end, y, top)
            _drape(m, x + inset, w - 2 * inset, y, z + 0.022, h - 0.022, ("cloth", "white"), 1, False, 0.043, lean, True)
            y += 0.088
        if kind == 12:
            m.box(x, end, y - 0.048, y - 0.03, top - 0.14, top + 0.024, WOOD)
            for a in (x, end - 0.014):
                m.box(a, a + 0.014, y - 0.03, y + 0.06, top - 0.14, top + 0.024, WOOD)
        _rod(m, x, end, y, top, 0.0125)
        for a, side in ((x, 1), (end, -1)):
            _drape(m, a + 0.018 * side, min(0.25, w * 0.28), y, z + 0.024, h - 0.024, cloth, side, False, 0.053, lean, True)
        if kind == 19:

            def fold(a, i, j):
                u, v = i / 18, j / 8
                belly = math.sin(math.pi * u)
                return (a + 0.5 * w * u, y - 0.049 - 0.014 * math.sin(j * 2.35) * belly, top - 0.044 * v - belly * (0.055 + 0.133 * v))

            for a in (x, x + w / 2):
                for i in range(18):
                    for j in range(8):
                        m.face([fold(a, i, j + 1), fold(a, i + 1, j + 1), fold(a, i + 1, j), fold(a, i, j)], cloth, smooth=True)
            for a in (x + 0.014, x + w / 2, end - 0.014):
                m.tube([(a, y - 0.049, top - 0.026), (a, y - 0.049, top), (a, y, top)], 0.005, IRON)
                m.lathe([(0.018, top - 0.057), (0.03, top - 0.026), (0.019, top)], cloth, (a, y - 0.049), n=10, caps=(True, True))
    elif kind in (11, 16):
        for lo, hi in [(z + 0.03, z + h * 0.5 - 0.12), (z + h * 0.5 + 0.12, top)] if kind == 11 else [(z + 0.08, z + 0.57 * h)]:
            _rod(m, x, end, y, hi)
            if kind == 11:
                _drape(m, x, w, y, lo, hi - lo, cloth, 1, False, 0.049 if hi == top else 0.054, lean, True)
            else:
                n = max(2, round(w / 0.24))
                for i in range(n * 8):
                    m.face(
                        [
                            (
                                x + w * j / (n * 8),
                                y - 0.009 * math.sin(j * math.pi / 2),
                                hi if high else lo - 0.065 * abs(math.sin(j * math.pi / 8)),
                            )
                            for j, high in ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1))
                        ],
                        cloth,
                    )
    elif kind == 13:
        c = x + w / 2
        m.box(c - 0.014, c + 0.014, y - 0.02, y + 0.02, top - 0.02, top + 0.024, IRON)
        for a, b, ratio in ((x, c - 0.014, drop), (c + 0.014, end, 0.85 if drop < 0.5 else 0.2)):
            _rod(m, a, b, y, top, 0.015)
            low = top - ratio * h
            m.face([(a, y, low), (b, y, low), (b, y, top), (a, y, top)], cloth)
            m.box(a, b, y - 0.008, y + 0.008, low - 0.02, low, MILK)
    elif kind == 14:
        high = z + min(0.65, h * 0.53)
        for a in (x, x + w / 2 + 0.002):
            b = a + w / 2 - 0.002
            m.ring(
                [(a, z), (b, z), (b, high), (a, high)],
                [(a + 0.048, z + 0.048), (b - 0.048, z + 0.048), (b - 0.048, high - 0.048), (a + 0.048, high - 0.048)],
                y - 0.02,
                y + 0.012,
                MILK,
                out=True,
            )
            m.box(a + 0.048, b - 0.048, y - 0.006, y + 0.002, z + 0.048, high - 0.048, WOOD)
        for a in (x, end):
            for t in (z + 0.07, high - 0.07):
                m.lathe([(0.006, t - 0.028), (0.006, t + 0.028)], IRON, (a, y - 0.02), n=6)
    elif kind == 15:
        lo, hi = z + h * 0.12, z + h * (0.38 + 0.58 * drop)
        for a in (x + 0.015, end - 0.015):
            m.tube([(a, y, z), (a, y, top + 0.024)], 0.0015, IRON, n=4)
        for t in (lo, hi):
            m.box(x, end, y - 0.016, y + 0.016, t - 0.015, t + 0.015, MILK)
        n = max(2, round((hi - lo) / 0.023))
        for i in range(n):
            m.face(
                [(a, y + 0.012 * (-1) ** k, lo + (hi - lo) * k / n) for a, k in ((x, i), (end, i), (end, i + 1), (x, i + 1))], cloth
            )
    elif kind == 17:
        length = (w + 0.13) / 3
        for i in range(3):
            a, v = x + i * (length - 0.065), y + 0.014 * i
            m.box(x, end, v - 0.004, v + 0.004, top, top + 0.024, IRON)
            m.box(a, a + length, v - 0.001, v + 0.001, z + 0.025, top, cloth)
            m.box(a, a + length, v - 0.003, v + 0.003, z + 0.01, z + 0.025, WOOD)
    elif kind == 18:
        _rod(m, x, end, y, top, 0.012)
        low = top - drop * h
        count = max(3, round((top - low) / 0.018))
        for i in range(count):
            t = low + i * (top - low) / count
            m.box(x, end, y - 0.004, y + 0.004, t, t + (top - low) / count - 0.001, WOOD)
        m.tube([(x, y, low), (end, y, low)], 0.0375, WOOD, n=12, caps=(True, True))
        for a in (x + w * 0.15, end - w * 0.15):
            m.tube(
                [
                    (a, y - 0.018, top + 0.024),
                    (a, y - 0.04, low),
                    (a, y, low - 0.042),
                    (a, y + 0.04, low),
                    (a, y + 0.018, top + 0.024),
                ],
                0.003,
                IRON,
                n=5,
            )


def _leaves(m, x, y, z, n, length):
    for i in range(n):
        a = i * 2.4
        dx, dy = math.cos(a), math.sin(a) * 0.62
        tip = (x + dx * length, y + dy * length, z + length * (0.6 + 0.3 * (i % 3)))
        ridge = (x + dx * length * 0.6, y + dy * length * 0.6, tip[2] - 0.008)
        for side in (-1, 1):
            m.face([(x, y, z), (ridge[0] - dy * 0.018 * side, ridge[1] + dx * 0.018 * side, ridge[2] - 0.014), tip, ridge], LEAF)


def _ornament(m, kind, x, y, z, n):
    if kind < 0:
        return
    if kind in (0, 6):
        for i in range(3 if kind == 0 else 2):
            m.box(x - 0.106, x + 0.104 - i * 0.006, y - 0.063, y + 0.064, z + i * 0.029, z + (i + 1) * 0.029, (WOOD, MILK, IRON)[i])
        if kind == 6:
            for side in (-1, 1):
                m.slab(
                    [(x, z + 0.058), (x + 0.09 * side, z + 0.1), (x + 0.09 * side, z + 0.111), (x, z + 0.069)][::side],
                    y - 0.061,
                    y + 0.061,
                    MILK,
                    back=True,
                )
    elif kind == 1:
        m.lathe([(0.068, z), (0.078, z + 0.016), (0.072, z + 0.016), (0.067, z + 0.007)], CLAY, (x, y))
        plant(m, x, y, z + 0.007, n)
    elif kind == 2:
        m.lathe([(0.046, z), (0.068, z + 0.093), (0.029, z + 0.148), (0.029, z + 0.192), (0.024, z + 0.192)], CLAY, (x, y))
        m.tube(
            [(x + 0.046, y, z + 0.067), (x + 0.093, y, z + 0.083), (x + 0.078, y, z + 0.15), (x + 0.026, y, z + 0.158)], 0.006, CLAY
        )
        m.face([(x - 0.02, y - 0.02, z + 0.19), (x - 0.051, y, z + 0.208), (x - 0.02, y + 0.02, z + 0.19)], CLAY)
    elif kind == 3:
        m.lathe([(0.04, z), (0.067, z + 0.05), (0.068, z + 0.059), (0.06, z + 0.059)], MILK, (x, y))
        _leaves(m, x, y, z + 0.059, 6, 0.067)
    elif kind == 4:
        m.lathe([(0.04, z), (0.04, z + 0.121), (0.012, z + 0.156), (0.012, z + 0.209)], CLAY, (x, y))
        for dx in (-0.052, 0, 0.052):
            m.tube([(x, y, z + 0.209), (x + dx, y, z + 0.374 - abs(dx))], 0.002, LEAF, n=4)
            _leaves(m, x + dx, y, z + 0.374 - abs(dx), 4, 0.028)
    else:
        m.box(x - 0.145, x + 0.145, y - 0.0525, y + 0.0525, z, z + 0.09, WOOD)
        m.box(x - 0.005, x + 0.005, y - 0.0525, y + 0.0525, z + 0.09, z + 0.105, WOOD)
        for side in (-1, 1):
            _leaves(m, x + side * 0.073, y, z + 0.09, 8 + side, 0.066 + 0.012 * side)


def _setting(m, group, a, b, y, z, h):
    """Shallow silhouettes on the raised floor behind the cloth (310 mm available)."""
    if group == 3:
        t = z + min(0.82, h * 0.77)
        for x in (a, b - 0.02):
            m.box(x, x + 0.02, y, y + 0.20, z, t, WOOD)
        for k in range(4):
            low = z + (t - z) * k / 4
            m.box(a + 0.02, b - 0.02, y, y + 0.20, low, low + 0.02, WOOD)
            for i in range(5):
                x = a + 0.03 + k * min(0.061, (b - a - 0.24) / 3) + i * 0.032
                m.box(x, x + 0.028, y + 0.007, y + 0.15, low + 0.02, low + 0.11 + 0.011 * ((i + k) % 5), (CLAY, MILK, IRON)[i % 3])
    elif group == 4:
        for x in (a + 0.07, b - 0.07):
            m.box(x - 0.017, x + 0.017, y + 0.10, y + 0.21, z + 0.083, z + 0.43, IRON)
        m.box(a, b, y + 0.026, y + 0.1, z + 0.037, z + 0.507, MILK)
        for i in range(int((b - a) / 0.043)):
            x = a + i * 0.043
            m.box(x, x + 0.032, y, y + 0.026, z + 0.043, z + 0.5, MILK)
    else:
        c = (a + b) / 2
        for x in (a, b - 0.055):
            for v in (y, y + 0.105):
                m.box(x, x + 0.055, v, v + 0.055, z, z + 0.25, WOOD)
        m.box(a - 0.01, b + 0.01, y - 0.012, y + 0.17, z + 0.25, z + 0.285, WOOD)
        for x in (c - 0.21, c + 0.18):
            m.box(x, x + 0.03, y + 0.174, y + 0.204, z, z + 0.568, WOOD)
        for t in (0.39, 0.522):
            m.box(c - 0.18, c + 0.18, y + 0.175, y + 0.2, z + t, z + t + 0.04, WOOD)
