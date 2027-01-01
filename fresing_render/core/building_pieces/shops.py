"""Shop windows (task 1018c, cut out of ``windows.py`` for 1018m)."""

from __future__ import annotations

import math

from .terrace import BLACK, CAPS, METAL, OAK, age
from .windows import FRAME, arched, around, glazing


FRONTS = ("centre", "lobby", "riser", "clerestory", "pilasters", "hatch")
STOCK = ("produce", "paper", "piles", "pastry", "clothes", "bread", "books")
WHITE = ("frame", "plastic white")
BRASS = ("frame", "steel #c5a15e")


def entry(words, floor):
    # The placement pass must take exactly the same route as the mesh.
    return words.get("opens") == "leaf" or words.get("head", "flat") != "flat" and floor < .35


def section(words, width, floor):
    front = words.get("shopfront", "plain")
    if words.get("head", "flat") != "flat" or width < 1.15:
        return "plain"
    if front in ("centre", "lobby") and (width < 1.7 or floor > .15):
        return "clerestory" if front == "lobby" else "riser"
    return front


def shop(op) -> None:
    """A shop window: a low solid foot, large panes, a rail for the upper lights; one that starts at the floor has doors in it."""
    if entry(op.words, op.floor):
        from .doors import door
        door(op)
        return
    around(op, flat_foot=op.floor < 0.35)
    front = section(op.words, op.w, op.floor)
    if front in FRONTS and op.h > 1.45:
        _front(op, front)
        if op.word("over") not in ("none", "fanlight"):
            op.draw("over", op.word("over"))
        return
    foot = max(0.0, 0.45 - op.floor) if op.full or op.floor < 0.3 else 0.0
    foot = min(foot, op.h * 0.2)
    if foot > 0.05:
        op.tag("frame")
        op.shared.box(0, op.w, op.depth - .03, op.depth + .05, 0, foot, FRAME, skip="blrd")
        if op.full:
            n = max(1, int(op.word("leaves", 1)))
            for k in range(n):
                a, b = op.w * k / n + .08, op.w * (k + 1) / n - .08
                if b - a > .1 and foot > .25:
                    op.shared.box(a, b, op.depth - .042, op.depth - .03, .08, foot - .08, FRAME, skip="b")
    if op.head == "flat":
        glazing(op, z0=foot)
    else:
        arched(op, z0=foot)
    if op.close and op.w > .75 and op.spring > foot+.75:
        _display(op, foot)
    if op.word("over") not in ("none", "fanlight"):
        op.draw("over", op.word("over"))


PIECES = {"kind/shop": shop}


def _books(m, x, end, y, z, seed):
    colours = ("green", "red", "oak", "blue", "cream", "yellow", "brown")
    for i in range(26):
        jitter = (seed*7 + i*13) % 17
        k = (seed+17*i)*31+jitter
        w = .032+.007*(k % 5) if k % 6 else .156
        if x+w > end:
            break
        cover = ("frame", "timber "+colours[(k+i*i+jitter) % len(colours)])
        h = .158+.024*(k % 7)
        m.box(x, x+w, y, y+(.175 if w < .1 else .043), z, z+h, cover)
        for t in (h-.04, .026):
            m.box(x+.004, x+w-.004, y-.003, y, z+t, z+t+.009, ("frame", "timber cream"))
        if w > .1:
            if k % 4:
                m.box(x+.021, x+w-.021, y-.006, y, z+.061, z+h-.056, ("frame", "timber cream"))
                m.box(x+.031, x+w-.031, y-.009, y-.006, z+.079, z+.097, ("frame", "timber red"))
            else:
                m.tube([(x+w/2, y, z+h*.56), (x+w/2, y-.004, z+h*.56)], .036,
                       ("frame", "timber yellow"), n=12, caps=CAPS)
            m.box(x-.006, x+w+.006, y-.016, y-.009, z, z+.022, OAK)
        x += w+.003


def _breads(m, x, end, y, z, seed):
    m.box(x, end, y-.018, y+.235, z, z+.018, BLACK)
    m.box(x, end, y-.022, y-.015, z+.018, z+.04, OAK)
    if seed % 2:
        for j in range(3):
            u = x+.046+j*.078
            start = y+.014*((j+seed) % 3)
            m.tube([(u, start+t, z+.053) for t in (0, .026, .18, .208)], [.013, .036, .036, .013],
                   ("frame", "timber yellow"), n=10, caps=CAPS)
            for k in range(4):
                t = start+.038+k*.041
                m.tube([(u-.022, t, z+.08), (u, t+.006, z+.086), (u+.022, t+.012, z+.08)], .006,
                       ("frame", "timber brown"), n=5)
        x += .245
    for k in range(min(6, int((end-x)/.226))):
        n = k+seed
        u, v = x+.113+.226*k, y+.077+.008*(n % 3)
        scale = .83+.045*(n % 5)
        height = .93+.081*(n % 4)
        profile = [(r*scale, z+.018+h*height) for r, h in ((.066, 0), (.09, .024), (.085, .06), (.061, .08), (.022, .092))]
        m.lathe(profile, ("frame", "timber yellow" if n % 3 else "timber oak"), (u, v), 12)
        a = n*1.17
        for s in (-.024, .024):
            m.tube([(u+scale*(t*math.cos(a)-s*math.sin(a)), v+scale*(t*math.sin(a)+s*math.cos(a)),
                     z+.018+height*(.09-.017*(t/.06)**2)) for t in (-.06, -.03, 0, .03, .06)], .005,
                   ("frame", "timber brown"), n=5, caps=CAPS)
        if k % 2:
            m.lathe([(.034, z+.018), (.044, z+.041), (.029, z+.066), (.014, z+.069)],
                    ("frame", "timber oak"), (u-.105, y+.187), 8)


def _display(op, foot):
    # A real display needs the transparent windscreen material in front of it.
    # The usual glass shader already paints a room and would hide the stock.
    m, y, w = op.shared, op.depth+.093, op.w
    for i, look in enumerate(op.body.looks):
        if look == ("glass", "shop"):
            op.body.looks[i] = ("panel", "glass")
    seed, wear = op.number, age(op.care)
    op.tag("frame")
    bottom = foot+.035
    top = op.spring-.08
    if "stock" in op.words:
        _case(op, .035, w-.035, foot, op.spring)
        _security(op)
        return
    m.box(.035, w-.035, y+.37, y+.39, bottom, top, ("frame", "timber cream"))
    n = min(6, max(1, round(w/1.05)))
    span = (w-.1)/n
    stock = _books if seed % 2 else _breads
    for j in range(n+1):
        x = .05+j*span
        m.box(x-.015, x+.015, y+.03, y+.37, bottom, top, OAK)
        if j == n:
            break
        for k in range(min(4, int((top-bottom)/.39))):
            z = bottom+.06+.39*k
            m.box(x+.015, x+span-.015, y+.032, y+.37, z, z+.027, ("frame", "timber cream"))
            stock(m, x+.036, x+span-.036, y+.068+.008*((seed+j+k) % 5), z+.027, seed+19*j+7*k)
            m.box(x+.04, x+.11, y+.026, y+.032, z-.008, z+.025, ("frame", "plastic white"))
    # A card and round payment stickers, on the pane, away from the bead.
    op.tag("sign")
    px, py = w-op.f-.19, op.depth+.041
    z = min(top-.21, bottom+1.14)
    m.box(px-.077, px+.077, py, py+.004, z, z+.17, ("frame", "timber cream"))
    for j in range(4):
        m.box(px-.056, px+.028+.008*j, py-.003, py, z+.04+.028*j, z+.046+.028*j, BLACK)
    for j, paint in enumerate(("red", "blue")):
        x = px-.045+.09*j
        m.tube([(x, py, z-.055), (x, py+.004, z-.055)], .034, ("frame", "steel "+paint), n=20, caps=CAPS)
    if wear:
        # A second, smaller notice taped to the inside of a used shop.
        m.box(px-.21, px-.094, py, py+.003, z+.01, z+.103, ("frame", "plastic white"))
        for x in (px-.203, px-.118):
            m.box(x, x+.017, py-.002, py, z+.089, z+.111, OAK)
    if op.head == "flat" and (wear == 2 or seed % 3 == 1):
        op.tag("shutter")
        for x in (.023, w-.023):
            m.box(x-.019, x+.019, -.048, 0, 0, op.h, BLACK)
        down = .89 if seed == 6 else .17 if wear == 2 else .06
        for j in range(min(64, round(op.h*down/.052))):
            h = op.h-.052*j
            m.box(.032, w-.032, -.036, -.015, h-.051, h, METAL)
            m.tube([(.032, -.037, h-.05), (w-.032, -.037, h-.05)], .004, BLACK, n=5)


def _front(op, form):
    w, h, y, m = op.w, op.h, op.depth, op.shared
    op.tag("frame")
    if form in ("centre", "lobby"):
        _vestibule(op, form == "centre")
    else:
        a, b = (.14, w-.14) if form == "pilasters" else (0, w)
        foot = max(.14, .95-op.floor) if form == "hatch" else max(.12, .55-op.floor) if form == "riser" else .19
        m.box(a, b, y-.018, y+.06, 0, foot, FRAME)
        if form == "riser":
            n = max(1, round(w/.72))
            for j in range(n+1):
                m.box(max(0, j*w/n-.04), min(w, j*w/n+.04), y-.03, y-.018, .04, foot, OAK)
            m.box(0, w, y-.034, y-.018, 0, .04, BRASS)
            m.box(0, w, y-.035, y-.018, foot-.04, foot, OAK)
        if form == "clerestory":
            z = h-.32
            glazing(op, a, b, foot, z-.0475)
            op.tag("frame")
            m.box(a, b, y-.017, y+.06, z-.0475, z+.0475, FRAME)
            n = min(16, max(2, round(w/.285)))
            for j in range(n):
                glazing(op, w*j/n, w*(j+1)/n, z+.0475, h)
        else:
            glazing(op, a, b, foot)
        op.tag("frame")
        if form == "pilasters":
            for x in (0, b):
                m.box(x, x+.14, -.04, y+.05, 0, h, FRAME)
                m.box(x+.018, x+.122, -.062, -.04, .16, h-.25, OAK)
                m.box(x, x+.14, -.084, -.04, 0, .16, OAK)
                for j in range(4):
                    m.box(x, x+.14, -.08-j*.032, -.04, h-.24+j*.06, h-.18+j*.06, FRAME)
        if form == "hatch":
            m.box(a, b, -.35, y, foot-.037, foot, OAK)
            for x in (.12, w-.12):
                m.tube([(x, y-.02, foot-.132), (x, -.26, foot-.044)], .017, BLACK, n=4, caps=CAPS)
        if op.close:
            _case(op, a, b, foot, h)
    for i, look in enumerate(op.body.looks):
        if op.close and look == ("glass", "shop"):
            op.body.looks[i] = ("panel", "glass")
    if op.close:
        _security(op)


def _vestibule(op, centre):
    """Two splayed lights or one straight return. Keep the whole approach free behind the jambs."""
    from .doors import steps
    m, w, h, y = op.shared, op.w, op.h, op.depth
    back = y+(.85 if centre else 1.)
    a = w/2-.49 if centre else .035
    b = a+.98
    s = min(.19, a*.46) if centre else 0
    lo, hi = a-s, b+s
    op.tag("frame")
    m.box(0, w, y, back+.07, h-.075, h, FRAME)
    for u, v, p, q in ((0, lo, lo, a), (hi, w, hi, b)):
        if v-u > .2:
            m.box(u, v, y, y+.065, 0, .29, FRAME)
            glazing(op, u, v, .29, h-.075)
            if op.close:
                _case(op, u, v, .29, h-.075)
        elif u == 0:
            m.box(0, lo, y, back, 0, h-.075, FRAME)
            continue
        op.tag("frame")
        for z, top in ((0, .29), (h-.15, h-.075)):
            m.plank((p, y), (q, back), -.024, .024, z, top, OAK)
        for x, depth in ((p, y), (q, back)):
            m.box(x-.028, x+.028, depth-.02, depth+.04, .29, h-.15, OAK)
        m.plank((p, y), (q, back), -.004, .004, .29, h-.15, ("panel", "glass"), skip="b")
        if op.close:
            # Glazed tile returns, with real joints at both ends.
            for j in range(6):
                def edge(k):
                    return p+(q-p)*k/6, y+(back-y)*k/6
                m.plank(edge(j+.01), edge(j+.99), -.031, .031, .04, .262, WHITE)
            m.box(p-.035, p+.035, y-.024, y+.026, 0, .29, BRASS)
    op.tag("door")
    m.box(lo, hi, y, back+.06, -.06, 0, ("sill", "stone grey"))
    m.box(a, b, back, back+.07, 0, h-.075, OAK)
    for x in (a+.07, b-.07):
        m.box(x-.032, x+.032, back-.041, back, .04, h-.12, FRAME)
    m.box(a+.102, b-.102, back-.012, back, .24, min(2.06, h-.18), ("glass", "shop"))
    m.tube([(b-.14, back, .86), (b-.14, back-.09, .86),
            (b-.14, back-.09, 1.19), (b-.14, back, 1.19)], .016, BRASS, caps=CAPS)
    m.box(a, b, back-.055, back, 0, .009, BRASS)
    if op.close:
        for i in range(5):
            x = a+.05+i*.22
            m.lathe([(.0035, .009), (.003, .01)], BLACK, (x, back-.028), 8)
    steps(op, lo, hi)


def _case(op, a, b, foot, h):
    y = op.depth+.093
    op.tag("frame")
    op.shared.box(a, b, y+.37, y+.39, foot, h, ("frame", "timber #fff7da"))
    # Light from the street reaches past the shallow shelves. Two hanging rails
    # are anchored in the header, clear of the tracks on the street face.
    op.shared.box(a, b, y-.033, y+.37, h-.04, h, WHITE)
    if b-a > .32:
        for x in (a+.105, b-.105):
            op.shared.box(x-.0225, x+.0225, y+.102, y+.147, h-.087, h-.04, METAL)
        op.shared.box(a+.052, b-.052, y+.102, y+.147, h-.103, h-.086, WHITE)
    op.shared.box(a, b, y-.033, y+.37, foot, foot+.035, OAK)
    for x in (a, b-.026):
        op.shared.box(x, x+.026, y-.033, y+.37, foot+.035, h, OAK)
    _wares(op, a+.026, b-.026, foot+.035, h-.08, y)


def _wares(op, a, b, base, top, y):
    m, seed = op.shared, op.number
    kind = op.word("stock", "books")
    if b-a < .49 or top-base < .51 or kind == "paper":
        paper = ("frame", "timber cream")
        n = max(1, round((b-a)/.68))
        for j in range(n):
            x = a+j*(b-a)/n
            v = y+.017-.006*(j % 2)
            m.box(x, min(b, x+(b-a)/n+.016), v, v+.005, base, top, paper)
            if j:
                for t in (.23, .53, .84):
                    z = base+t*(top-base)
                    m.box(x-.043, x+.065, y+.008, y+.011, z, z+.036, WHITE)
        return
    if kind == "clothes" and top-base > 1.05:
        z = min(top-.09, max(base+.96, 1.6-op.floor))
        for x in (a+.035, b-.035):
            m.box(x-.0225, x+.0225, y+.08, y+.37, z, z+.045, BLACK)
        m.tube([(a, y+.13, z), (b, y+.13, z)], .016, METAL, caps=CAPS)
        for j in range(min(9, int((b-a)/.45))):
            x, v = a+.225+.45*j, y+.13
            m.tube([(x-.21, v, z-.19), (x, v, z-.092), (x+.21, v, z-.19), (x-.21, v, z-.19)], .009, OAK)
            m.tube([(x, v, z-.092), (x, v-.028, z), (x, v, z+.024), (x, v+.026, z)], .005, BLACK)
            c = ("cloth", ("red", "cream", "blue", "green")[(seed+j) % 4])
            rows = [[(x+u*r, v-.035+.024*sag*math.cos(u*9), z-t-abs(u)*s) for u in (-1, -.7, -.4, 0, .4, .7, 1)]
                    for r, t, s, sag in ((.19, .79+.036*((j+seed)%4), .018, 1), (.157, .48, .008, .8),
                                          (.208, .28, .006, .65), (.218, .086, .093, 0))]
            from .terrace import skin
            skin(m, rows, c, (0, .066, 0))
        return
    n = min(6, max(1, int((b-a)/.54)))
    # Cantilever brackets pick up the rear panel. A tall central group breaks
    # up the reflection, with a lower shelf near the ends.
    def selection(j, k):
        return (seed*7+j*j+3*j+5*k) % 11
    span = (b-a)/n
    for j in range(n):
        x = a+span*j
        levels = min(2 + (selection(j, 0) % 3 != 0), int((top-base)/.45))
        for k in range(levels):
            slot = selection(j, k)
            z = base+.06+.025*(selection(j, 0)%4)+.417*k
            m.box(x+.002, x+span-.002, y+.018, y+.37, z-.022, z, WHITE)
            m.box(x+.01, x+span-.01, y+.012, y+.018, z-.025, z+.003, BRASS)
            for u in (x+.052, x+span-.052):
                m.box(u-.011, u+.011, y+.055, y+.37, z-.043, z-.022, BLACK)
            u, v = x+span/2+.011*(slot%5-2), y+.168
            if slot % 3:
                m.box(u-.042, u+.042, y+.009, y+.012, z-.032, z+.015, WHITE)
            if kind == "produce":
                # A shallow tray tilted toward the street. Fruit follows the tray plane.
                for side in (-1, 1):
                    t = u+side*.19
                    m.tube([(t, v-.145, z+.01), (t, v+.145, z+.088)], .014, OAK, n=4, caps=CAPS)
                for i in range(6):
                    t = v-.13+i*.05
                    m.box(u-.2, u+.2, t, t+.047, z+.013*i, z+.015+.013*i, OAK)
                m.box(u-.2, u+.2, v-.15, v-.13, z, z+.062, OAK)
                for i in range(4):
                    for row in range(3):
                        h = z+.017+.023*row
                        m.lathe([(.02, h), (.045, h+.033), (.033, h+.066), (.008, h+.071)],
                                ("frame", "plastic "+("#ff4932", "#ffd336", "#94cf2a")[(k+j)%3]),
                                (u-.144+.096*i, v-.09+.09*row), 6)
            elif kind == "piles":
                high = (.06, .12, .19, .25)[slot%4]
                m.box(u-.125, u+.125, v-.112, v+.138, z, z+high, WHITE)
                for i in range(2+slot%3):
                    t = u+.008*((i*7+j)%5)
                    h = z+high+.028*i
                    m.box(t-.1, t+.1, v-.12, v+.01, h, h+.028, (OAK, BLACK, BRASS)[(i+j)%3])
                    m.box(t-.096, t+.096, v-.122, v+.008, h+.004, h+.024, WHITE)
            elif kind == "pastry":
                m.box(u-.225, u+.225, v-.145, v+.145, z, z+.018, WHITE)
                if slot%3:
                    m.lathe([(.16, z+.018), (.158, z+.106), (.117, z+.164), (.036, z+.188)],
                            ("panel", "glass"), (u, v), 16)
                    m.lathe([(.12, z+.018), (.12, z+.081), (.109, z+.097)], ("frame", "timber #ffca66"), (u, v), 16)
                    m.lathe([(.013, z+.188), (.024, z+.214)], BRASS, (u, v), 10)
                    for i in range(6):
                        t = math.pi*i/3
                        m.lathe([(.013, z+.097), (.017, z+.109), (.006, z+.121)], ("frame", "plastic red"),
                                (u+.074*math.cos(t), v+.074*math.sin(t)), 8)
                else:
                    for side in (-1, 1):
                        for i in range(3):
                            m.lathe([(.054, z+.018), (.057, z+.048), (.043, z+.072), (.015, z+.082)],
                                    ("frame", "timber #ffcc70"), (u+.13*(i-1), v+side*.066), 10)
            elif kind == "bread":
                _breads(m, x+.025, x+span-.025, y+.06, z, seed+j+k)
            else:
                _books(m, x+.025, min(x+span-.025, x+.72), y+.065, z, seed+j+k)


def _security(op):
    if not op.word("security", False):
        return
    op.tag("shutter")
    m, w, h = op.shared, op.w, op.h
    for x in (.018, w-.018):
        m.box(x-.018, x+.018, -.097, 0, 0, h, BLACK)
    m.box(0, w, -.104, 0, h-.117, h, METAL)
    low = .012 if op.word("closed", False) else h-.267
    n = min(75, max(1, round((h-.117-low)/.055)))
    pitch = (h-.117-low)/n
    for j in range(n):
        z = low+j*pitch
        m.box(.034, w-.034, -.084, -.061, z, z+pitch-.001, METAL)
        m.box(.034, w-.034, -.088, -.084, z, z+.007, BLACK)
    m.box(w/2-.063, w/2+.063, -.098, -.084, low+.006, low+.047, BLACK)
