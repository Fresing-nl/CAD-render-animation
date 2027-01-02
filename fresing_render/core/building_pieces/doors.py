"""Doors and gates (task 1018c): the leaf by its ``panel`` word, frame, fanlight and side lights, steps, handle, bell."""

from __future__ import annotations

import math

from . import pieces
from . import around as A
from .mesh import rise, top_at
from .windows import FRAME, PANE, leads, pane

LEAF = ("door", "{door}")
METAL = ("frame", "steel grey")
STONE = ("sill", "stone grey")


def _shapes(op) -> tuple:
    """Where the leaf stands in its hole: (x0, x1, height). ``leaf`` in the words = what the drawing worked out when it made
    room for side lights and a fanlight."""
    x0, x1 = op.words.get("leaf_x", (0.0, op.w))
    h = op.words.get("leaf_h", 0.0)
    if not h:
        s = rise(op.w, op.h, op.head)
        if op.word("over") == "fanlight" and op.h > 2.3:
            h = max(2.05, min(op.h - 0.3, op.h - s if s > 0.3 else op.h * 0.82))
        elif s > 0.25:
            h = op.h - s
        else:
            h = op.h
    return x0, x1, h


def frame_and_lights(op, y) -> tuple:
    """The frame round everything, the posts between door and side lights, the glass above; gives the leaf's own hole."""
    m, f = op.shared, min(op.f, 0.08)
    x0, x1, h = _shapes(op)
    op.tag("frame")
    deep = y + .06 if op.full else y
    out, inn = op.shape(0.0, 0.0), op.shape(f, 0.0)
    m.ring(out, inn, y, deep, FRAME, open_=(0,))
    a, b = x0 + f, x1 - f
    face = y - .003 if op.full else y - .012
    whole = h > op.h - f - .02
    top = top_at(inn, op.w / 2) if whole else h
    if not whole:
        m.box(f - .01, op.w - f + .01, face, deep, h - f * .5, h + f * .5, FRAME, skip="blr")
        lights = [(f, op.w - f, h + f * .5, None)]
        top = h - f * .5
    else:
        lights = []
    if x0 > 0.05:
        m.box(x0, x0 + f, face + .001, deep, 0, top, FRAME, skip="bud")
        lights.append((f, x0, 0.0, top))
    else:
        a = f
    if x1 < op.w - 0.05:
        m.box(x1 - f, x1, face + .001, deep, 0, top, FRAME, skip="bud")
        lights.append((x1, op.w - f, 0.0, top))
    else:
        b = op.w - f
    leaded = op.word("glass", "clear") in ("leaded", "stained")
    for lx0, lx1, z0, z1 in lights:
        if lx1 - lx0 < 0.04:
            continue
        if z1 is None:                                                  # above: up to the head, whatever its form
            pts = [p for p in inn if p[1] > z0 + 1e-6]
            pts = [(lx0, z0), (lx1, z0), *pts]
        else:                                                           # beside: a solid foot, glass above it
            foot = 0.62
            op.tag("frame")
            m.box(lx0, lx1, y + .012, deep if op.full else y + .02, z0, z0 + foot, FRAME, skip="blrd")
            pts = [(lx0, z0 + foot), (lx1, z0 + foot), (lx1, z1), (lx0, z1)]
        g = y + (PANE if op.full else 0.002)
        if op.full:
            if leaded:
                leads(op, lx0, lx1, pts[0][1], max(p[1] for p in pts), g - .004, pts)
            elif z1 is None:
                op.tag("frame")
                n = max(1, round((lx1 - lx0) / 0.45))
                for k in range(1, n):
                    x = lx0 + (lx1 - lx0) * k / n
                    m.box(x - .011, x + .011, y + .012, g, pts[0][1], top_at(pts, x), FRAME, skip="bud")
        pane(op, pts, g, ("glass", "frosted") if leaded else None)
    return a, b, top


def panels(op, x0, x1, z0, z1, y, rows, cols=2, look=LEAF, stile=0.11, glazed_from=None) -> None:
    """A framed leaf: stiles and rails, fields that stand back with a raised middle; from the row ``glazed_from`` on glass."""
    m = op.shared
    w, h = x1 - x0, z1 - z0
    st = min(stile, w * 0.17)
    foot = min(0.2, h * .1)
    zs = [z0 + foot + (h - foot - st) * k / rows + (st if False else 0) for k in range(rows + 1)]
    ws = (w - 2 * st - (cols - 1) * st * .8) / cols
    window = (w, h, 0.0)

    def flat(a, b, c, d, yy=y):
        m.face([(a, yy, c), (b, yy, c), (b, yy, d), (a, yy, d)], look, [(c, a), (c, b), (d, b), (d, a)],
               pane=[(a - x0, c - z0), (b - x0, c - z0), (b - x0, d - z0), (a - x0, d - z0)], window=window)
    flat(x0, x0 + st, z0, z1)
    flat(x1 - st, x1, z0, z1)
    for c in range(1, cols):
        xc = x0 + st + c * ws + (c - 1) * st * .8
        for r in range(rows):
            flat(xc, xc + st * .8, zs[r], zs[r + 1] - st * .8 if r < rows - 1 else zs[r + 1])
    flat(x0 + st, x1 - st, z0, zs[0])
    for r in range(1, rows):
        flat(x0 + st, x1 - st, zs[r] - st * .8, zs[r])
    flat(x0 + st, x1 - st, zs[rows], z1)
    for r in range(rows):
        za, zb = zs[r], (zs[r + 1] - st * .8 if r < rows - 1 else zs[r + 1])
        for c in range(cols):
            a = x0 + st + c * (ws + st * .8)
            b = a + ws
            o, i = [(a, za), (b, za), (b, zb), (a, zb)], [(a + .012, za + .012), (b - .012, za + .012), (b - .012, zb - .012), (a + .012, zb - .012)]
            if glazed_from is not None and r >= glazed_from:
                m.ring(o, i, y, y + .022, look, y_front_in=y + .010)
                op.tag("glass")
                pts = [(i[0][0], i[0][1]), (i[1][0], i[1][1]), (i[2][0], i[2][1]), (i[3][0], i[3][1])]
                if op.word("glass", "clear") in ("leaded", "stained"):
                    leads(op, i[0][0], i[1][0], i[0][1], i[2][1], y + .018, None)
                if op.close and op.words.get("joinery")==5:
                    pane(op, pts, y+.014, ("panel","glass"))
                pane(op, pts, y + .022, ("glass", "frosted"))
                op.tag("door")
                continue
            if op.close:
                # A rolled edge, then the narrow shadow line around the field.
                last, depth = o, 0
                for inset, step in ((.003, .001), (.005, .004), (.006, .010), (.009, .013), (.012, .014)):
                    edge = [(a+inset, za+inset), (b-inset, za+inset), (b-inset, zb-inset), (a+inset, zb-inset)]
                    m.ring(last, edge, y+depth, y+step, look, y_front_in=y+step)
                    last, depth = edge, step
            else:
                m.ring(o, i, y, y + .014, look, y_front_in=y + .014)
            g = .035
            j = [(a + .012 + g, za + .012 + g), (b - .012 - g, za + .012 + g), (b - .012 - g, zb - .012 - g), (a + .012 + g, zb - .012 - g)]
            if j[1][0] - j[0][0] > .04 and j[2][1] - j[1][1] > .04:                # the raised middle
                m.ring(i, j, y + .014, y + .014, look, y_front_in=y + .005)
                m.face([(x, y + .005, z) for x, z in j], look)
            else:
                m.face([(x, y + .014, z) for x, z in i], look)


def layout(op, width, top):
    """Keep enough solid stile for the lock and rails above and below it."""
    return fitted(op.words.get("joinery"), width, top)


def fitted(k, width, top):
    if k and width >= (0.68 if k in (1, 4, 7) else 0.46) and top >= 1.79:
        return k


def _joinery(op, k, a, b, top, y, right):
    """Stiles, fields and rails tile the face, leaving actual holes for lights and mail."""
    m, c = op.shared, (a + b) / 2
    op.tag("door")

    def solid(x, u, z, t):
        if u - x < 0.0001 or t - z < 0.0001:
            return
        if op.full:
            m.box(x, u, y, y + 0.028, z, t, LEAF, skip="blrud")
        else:
            m.face([(x, y, z), (u, y, z), (u, y, t), (x, y, t)], LEAF)

    def field(x, u, z, t, glass=False):
        if not op.full and not glass:
            return solid(x, u, z, t)
        bevel = 0.016 if op.full else 0
        edge = [(x, z), (u, z), (u, t), (x, t)]
        inner = [(x + bevel, z + bevel), (u - bevel, z + bevel), (u - bevel, t - bevel), (x + bevel, t - bevel)]
        if op.full:
            m.ring(edge, inner, y, y + 0.019, LEAF, y_front_in=y + 0.009)
        if glass:
            if op.close:
                pane(op, inner, y + 0.012, ("panel", "glass"))
            pane(op, inner, y + 0.019, ("glass", "frosted"))
            op.tag("door")
        else:
            raised = [(x + 0.034, z + 0.034), (u - 0.034, z + 0.034), (u - 0.034, t - 0.034), (x + 0.034, t - 0.034)]
            m.ring(inner, raised, y + 0.019, y + 0.019, LEAF, y_front_in=y + 0.006)
            m.face([(xx, y + 0.006, zz) for xx, zz in raised], LEAF)

    def row(z, t, count, glass=False):
        dx = (r - l + 0.044) / count
        for i in range(count):
            x = l + i * dx
            if i:
                solid(x - 0.044, x, z, t)
            field(x, x + dx - 0.044, z, t, glass)

    l, r = a + 0.092, b - 0.092
    if k == 6:
        n = max(3, round((b - a) / 0.119))
        if not op.full:
            return solid(a, b, 0, top)
        for i in range(n):
            m.box(a + i * (b - a) / n + 0.001, a + (i + 1) * (b - a) / n - 0.001, y, y + 0.026, 0.01, top, LEAF)
        for z in (0.19, top - 0.33):
            m.box(a + 0.016, b - 0.016, y - 0.027, y, z, z + 0.14, LEAF)
        brace = [(a + 0.016, 0.33), (a + 0.136, 0.33), (b - 0.016, top - 0.33), (b - 0.136, top - 0.33)]
        if right:
            brace = [(a + b - x, z) for x, z in reversed(brace)]
        m.slab(brace, y - 0.027, y, LEAF)
        return
    if k == 5:
        for lo, hi in ((0.01, 1.097), (1.103, top)):
            panels(op, a, b, lo, hi, y, 1, 1, stile=0.082, glazed_from=0 if lo > 1 else None)
        m.box(a, b, y - 0.024, y, 1.089, 1.127, LEAF)
        return
    solid(a, l, 0.01, top)
    solid(r, b, 0.01, top)
    if k == 3:
        solid(l, r, 0.01, 0.41)
        edge = l if right else r - 0.175
        solid(l, edge, 0.41, top - 0.17)
        field(edge, edge + 0.175, 0.41, top - 0.17, True)
        solid(edge + 0.175, r, 0.41, top - 0.17)
        solid(l, r, top - 0.17, top)
    elif k == 7:
        dx = (r - l) / 3
        for i in range(3):
            x, z = l + i * dx, top - 0.57 + i * 0.095
            solid(x, x + dx, 0.01, z)
            field(x, x + 0.145, z, z + 0.145, True)
            solid(x + 0.145, x + dx, z, z + 0.145)
            solid(x, x + dx, z + 0.145, top)
    else:
        solid(l, r, 0.01, 0.18)
        solid(l, r, top - 0.105, top)
        if k == 2:
            row(0.18, 0.735, 1)
            row(0.925, top - 0.105, 2)
            if (
                not op.close
                or op.use in ("shop", "public", "work")
                or op.words.get("no_flap")
                or b - a <= 0.56
                or op.words.get("back")
                or op.word("leaves", 1) != 1
            ):
                return solid(l, r, 0.735, 0.925)
            solid(l, r, 0.735, 0.811)
            solid(l, r, 0.849, 0.925)
            solid(l, c - 0.1125, 0.811, 0.849)
            solid(c + 0.1125, r, 0.811, 0.849)
            m.box(c - 0.1125, c + 0.1125, y + 0.026, y + 0.029, 0.811, 0.849, ("dark", ""))
        else:
            z = top - (0.395 if k == 1 else 0.785)
            row(0.18, z - 0.095, 3)
            solid(l, r, z - 0.095, z)
            if k == 1:
                dx = min(0.255, (r - l) / 2)
                solid(l, c - dx, z, top - 0.105)
                solid(c + dx, r, z, top - 0.105)
                field(c - dx, c + dx, z, top - 0.105, True)
            else:
                row(z, top - 0.105, 2, True)


def leaf_of(op, x0, x1, z1, y, right=False) -> None:
    """One leaf by its ``panel`` word, its foot 1 cm above the step."""
    m, word = op.shared, op.word("panel", "flush")
    z0 = 0.01
    op.tag("door")
    joinery = layout(op, x1-x0, z1)
    if joinery:
        return _joinery(op, joinery, x0, x1, z1, y, right)
    own = pieces().get(f"leaf/{word}")
    if own:                                                              # a leaf a style brought with it
        own(op, x0, x1, z1, y)
        return
    if not op.full:
        half = word == "half_glazed"
        y += .003                                                        # behind the frame's face
        if word in ("glazed", "grille"):
            m.box(x0, x1, y, y + .004, 0, .22, LEAF, skip="blrd")
            pane(op, [(x0, .22), (x1, .22), (x1, z1), (x0, z1)], y + .002)
            return
        top = z1 * .5 if half else z1
        look = {"boarded": ("door", "boards {door}"), "sheet": ("door", "ribs {door}"), "panelled": ("door", "panels {door}")}.get(word, LEAF)
        m.face([(x0, y, 0), (x1, y, 0), (x1, y, top), (x0, y, top)], look, [(0, 0), (x1 - x0, 0), (x1 - x0, top), (0, top)],
               pane=[(0, 0), (x1 - x0, 0), (x1 - x0, top), (0, top)], window=(x1 - x0, top, 0.0))
        if half:
            s = min(.09, (x1 - x0) * .15)
            o, i = [(x0, top), (x1, top), (x1, z1), (x0, z1)], [(x0 + s, top + .02), (x1 - s, top + .02), (x1 - s, z1 - s), (x0 + s, z1 - s)]
            m.ring(o, i, y, y, LEAF)
            pane(op, i, y, ("glass", "frosted"))
        return
    m.face([(x0, y + .001, 0), (x1, y + .001, 0), (x1, y + .001, z0), (x0, y + .001, z0)], ("dark", ""))
    w = x1 - x0
    if word == "panelled":
        panels(op, x0, x1, z0, z1, y, 3 if z1 < 2.35 else 4, 2 if w > .55 else 1)
    elif word == "half_glazed":
        panels(op, x0, x1, z0, z1, y, 2, 1 if w < 1.15 else 2, glazed_from=1)
    elif word == "glazed":
        panels(op, x0, x1, z0, z1, y, 1, 1, stile=.085, glazed_from=0)
        n = int(op.word("bars_across", 0))
        for k in range(1, n + 1):
            z = z0 + .2 + (z1 - z0 - .3) * k / (n + 1)
            m.box(x0 + .09, x1 - .09, y + .006, y + .021, z - .011, z + .011, LEAF, skip="blr")
    elif word == "boarded":
        n = max(2, round(w / 0.14))
        for k in range(n):
            a, b = x0 + w * k / n + .002, x0 + w * (k + 1) / n - .002
            m.box(a, b, y, y + .012, z0, z1, LEAF, skip="bu")
        m.face([(x0, y + .012, z0), (x1, y + .012, z0), (x1, y + .012, z1), (x0, y + .012, z1)], ("dark", ""))
        op.tag("hinge")
        for z in (z0 + .28, z1 - .3):
            m.box(x0 + .02, x0 + w * .7, y - .006, y, z - .02, z + .02, ("frame", "iron black"), skip="b")
    elif word == "grille":
        for k in range(max(2, round(w / .12)) + 1):
            x = x0 + .02 + (w - .04) * k / max(2, round(w / .12))
            m.box(x - .009, x + .009, y, y + .018, z0, z1, LEAF, skip="bu")
        for z in (z0 + .1, z0 + 1.0, z1 - .1):
            m.box(x0, x1, y + .002, y + .016, z - .015, z + .015, LEAF, skip="blr")
        m.face([(x0, y + .12, 0), (x1, y + .12, 0), (x1, y + .12, z1), (x0, y + .12, z1)], ("dark", ""))
    else:                                                               # flush, sheet
        look = ("door", "ribs {door}") if word == "sheet" else LEAF
        m.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], look, [(0, z0), (w, z0), (w, z1), (0, z1)],
               pane=[(0, z0), (w, z0), (w, z1), (0, z1)], window=(w, z1, 0.0))


def handle(op, x, y, side=1) -> None:
    m = op.shared
    op.tag("handle")
    m.box(x - .02, x + .02, y - .006, y, .93, 1.13, METAL, skip="b")
    m.box(x - .009, x + .009, y - .045, y - .006, 1.04, 1.058, METAL, skip="b")
    a, b = (x - .009, x + .11) if side > 0 else (x - .11, x + .009)
    m.box(a, b, y - .055, y - .040, 1.04, 1.058, METAL)


def steps(op, w0=0.0, w1=None) -> None:
    """From the ground up to the floor: a stone step for every 18 cm, each with a nosing."""
    w1 = op.w if w1 is None else w1
    rise_ = op.floor
    if rise_ < 0.03 or rise_ > 1.6:
        return
    m = op.shared
    op.tag("step")
    n = max(1, round(rise_ / 0.18))
    left, right = min(.14, max(0.0, op.left - .02)), min(.14, max(0.0, op.right - .02))
    for k in range(n):                                                  # k = 0 the uppermost
        top = -rise_ * k / n
        d = .30 * (k + 1) + .04
        z0 = -rise_ * (k + 1) / n if k < n - 1 else -rise_ - .1
        if op.full:
            seat = top - A.TREAD_CAP if op.close and op.kind in ("door", "shop") else top
            m.box(w0 - left, w1 + right, -d, 0.0, top - .05, seat, STONE, skip="b")
            m.box(w0 - left + .015, w1 + right - .015, -d + .02, 0.0, z0, top - .05, STONE, skip="bdu")
        else:
            m.box(w0 - left, w1 + right, -d, 0.0, z0, top, STONE, skip="bd")


def _screw(m, x, y, z, look=METAL):
    m.tube([(x, y, z), (x, y-.0025, z)], .0045, look, n=8, caps=(False, True))
    m.box(x-.003, x+.003, y-.0029, y-.0025, z-.0006, z+.0006, ("dark", ""), skip="b")


def _fittings(op, a, b, top, y, n):
    m = op.shared
    black = ("frame", "iron black")
    old = op.care in ("old", "run down")
    finish = ("frame", "steel #a1834a") if old else METAL
    op.tag("step")
    m.box(a, b, y-.045, y+.055, 0, .006, METAL, skip="d")
    m.box(a, b, y-.012, y+.051, .006, .009, black, skip="d")
    for d in (.02, .029, .038):
        m.box(a, b, y-d-.003, y-d, .006, .008, finish, skip="d")
    if op.word("opens") in ("slide", "roll"):
        return
    op.tag("hinge")
    joinery = layout(op, (b-a)/n-.003, top)
    heights = (.21, .94, 1.26, top-.18) if joinery == 5 else (.21, top*.56, top-.18)
    for x, sign in ((a, 1), (b, -1))[:min(2, n)]:
        for i, z in enumerate(heights):
            metal = METAL if i == 2 and old else finish
            for side in (-1, 1):
                d = side*.019
                # One leaf returns to the deeper door face, the other rests on the jamb.
                back = y if side == sign else y-.015
                m.box(x+d-.011, x+d+.011, y-.021, back, z-.044, z+.044, metal, skip="b")
                for t in (z-.027, z+.027):
                    _screw(m, x+d, y-.021, t, black)
            m.lathe([(.008, z-.049), (.009, z-.046), (.009, z-.002), (.007, z),
                     (.009, z+.002), (.009, z+.046), (.007, z+.049)], metal, (x, y-.023), caps=(True, True))
    if op.kind == "gate":
        return
    busy = op.use in ("public", "work", "shop") or op.kind == "shop"
    w = (b-a)/n
    if busy and w > .49:
        # Pivot on the head, shoe on the leaf. The arms meet at the outside elbow.
        x = a+.17
        if joinery:
            for cx in (a+.365,a+.407):
                _screw(m,cx,y-.045,top+.016,black)
            m.lathe([(.008,top+.001),(.008,top+.003)],finish,(x+.11,y-.19),caps=(True,True))
        m.box(a+.052, a+.287, y-.058, y, top-.077, top-.017, METAL, skip="b")
        m.box(a+.063, a+.276, y-.061, y-.058, top-.068, top-.026, ("frame", "steel dark"), skip="b")
        m.box(a+.356, a+.416, y-.045, y-.018, top+.003, top+.031, METAL, skip="b")
        m.plank((x, y-.039), (x+.11, y-.19), -.01, .01, top-.007, top+.001, METAL)
        m.plank((x+.11, y-.19), (a+.386, y-.036), -.009, .009, top+.003, top+.011, METAL)
        for cx, cy, low, high in ((x, y-.039, -.017, .002), (x+.11, y-.19, -.011, .015)):
            m.lathe([(.012, top+low), (.012, top+high)], black, (cx, cy), caps=(True, True))
    op.tag("handle")
    if busy and op.word("panel") != "grille":
        for i in range(n):
            l, r = a+i*w+.018, a+(i+1)*w-.018
            m.box(l, r, y-.003, y, .026, .176, METAL, skip="b")
            for x in (l+.012, r-.012):
                for z in (.039, .163):
                    _screw(m, x, y-.003, z)
    x, sign = (b-.065, -1) if n == 1 else (a+w*(n//2)+.05, 1)
    # The lower latch plate must clear the weather lip on the stable door.
    plate_top = 1.078 if joinery == 5 else 1.112
    m.box(x-.02, x+.02, y-.007, y, .91, plate_top, finish, skip="b")
    for z in (.925, 1.062 if joinery == 5 else 1.096):
        _screw(m, x, y-.007, z, black)
    m.tube([(x, y-.007, 1.048), (x, y-.047, 1.048), (x+sign*.012, y-.061, 1.048),
            (x+sign*.114, y-.061, 1.048), (x+sign*.121, y-.055, 1.048)], .010, finish, n=10, caps=(False, True))
    m.tube([(x, y-.007, .96), (x, y-.014, .96)], .012, black, n=12, caps=(False, True))
    if joinery:
        # Recessed slot in the plug, with a proud rim around the escutcheon.
        m.tube([(x,y-.014,.96),(x,y-.021,.96)],.0085,METAL,n=16)
        rim = [(x+.0085*math.cos(t*math.pi/8),.96+.0085*math.sin(t*math.pi/8)) for t in range(16)]
        slot = [(x+.0014*math.cos(t*math.pi/8),.96+.006*math.sin(t*math.pi/8)) for t in range(16)]
        m.ring(rim,slot,y-.021,y-.016,METAL)
        m.face([(u,y-.016,v) for u,v in slot],("dark",""))
    else:
        m.tube([(x, y-.014, .96), (x, y-.016, .96)], .0085, METAL, n=12, caps=(False, True))
        m.box(x-.0013, x+.0013, y-.017, y-.016, .954, .966, ("dark", ""), skip="b")
    if joinery and joinery != 2:
        return
    if n == 1 and w > .56 and op.kind == "door" and not op.words.get("back") and not busy and not op.words.get("no_flap"):
        panel = op.word("panel", "flush")
        if joinery == 2:
            c = (a+b)/2
            m.ring([(c-.15,.791),(c+.15,.791),(c+.15,.869),(c-.15,.869)],
                   [(c-.1125,.811),(c+.1125,.811),(c+.1125,.849),(c-.1125,.849)],
                   y-.009,y+.026,finish,out=True)
            m.box(c-.116,c+.116,y-.016,y-.009,.806,.854,finish)
            m.tube([(c-.12,y-.016,.854),(c+.12,y-.016,.854)],.004,finish,caps=(True,True))
            m.tube([(c-.106,y-.009,.8),(c-.098,y-.041,.78),(c,y-.045,.772),
                    (c+.098,y-.041,.78),(c+.106,y-.009,.8)],.0065,finish)
            for x in (c-.137,c+.137):
                _screw(m,x,y-.009,.83,black)
        elif panel in ("panelled", "boarded", "flush", "half_glazed", "sunburst"):
            z = .83
            if panel in ("half_glazed", "panelled"):
                rows = 2 if panel == "half_glazed" else 3 if top < 2.35 else 4
                z = .21+(top-.32)/rows-.044
            elif panel == "sunburst":
                z = top*.5-.16
            c = (a+b)/2
            m.box(c-.15, c+.15, y-.009, y, z-.039, z+.039, finish, skip="b")
            m.box(c-.13, c+.13, y-.011, y-.009, z-.029, z+.029, ("dark", ""), skip="b")
            m.box(c-.127, c+.127, y-.015, y-.011, z-.023, z+.025, finish, skip="b")
            m.tube([(c-.13, y-.014, z+.026), (c+.13, y-.014, z+.026)], .004, finish, caps=(True, True))
            for x in (c-.14, c+.14):
                _screw(m, x, y-.009, z, black)


def door(op) -> None:
    A.around_door(op)
    y = op.depth
    a, b, top = frame_and_lights(op, y)
    n = max(1, int(op.word("leaves", 1)))
    if op.kind == "shop":
        n = max(1, min(n, 2))
    elif (b - a) / n < .4:
        n = max(1, int((b - a) / .4))
    ly = y + (.018 if op.full else .0)
    w = (b - a) / n
    for k in range(n):
        gap = .0015 if op.full else 0.0
        leaf_of(op, a + w * k + gap, a + w * (k + 1) - gap, top, ly, right=k > 0)
    if op.full:
        op.tag("door")
        op.shared.face([(a, ly + .03, 0), (b, ly + .03, 0), (b, ly + .03, top), (a, ly + .03, top)], ("dark", ""))
        if op.close:
            _fittings(op, a, b, top, ly, n)
        elif op.kind != "gate":
            if n == 1:
                handle(op, b - .065, ly, -1)
            else:
                m = n // 2
                handle(op, a + w * m + .05, ly, 1)
        if op.kind == "door" and op.word("panel") in ("panelled", "half_glazed", "flush", "boarded") and not op.words.get("back"):
            op.tag("bell")
            if op.right > .2 and not op.words.get("dated"):
                op.shared.box(op.w + .10, op.w + .16, -.022, 0, 1.22, 1.34, METAL, skip="b")
                op.shared.box(op.w + .12, op.w + .14, -.028, -.022, 1.27, 1.29, ("frame", "plastic white"), skip="b")
            op.tag("handle")                                            # the letter box's flap
            c = a + w * .5
            if not op.close and layout(op, w-.003, top) in (None, 2) and not op.words.get("no_flap") and op.word("panel") != "half_glazed" and n == 1:
                op.shared.box(c - .13, c + .13, ly - .008, ly + .004, .80, .86, METAL, skip="b")
    if op.kind != "gate" or op.floor > .12:
        steps(op, *(op.words.get("leaf_x", (0.0, op.w)) if op.words.get("leaf_x") else (0.0, op.w)))
    if op.word("over") not in ("none", "fanlight"):
        op.draw("over", op.word("over"))


def gate(op) -> None:
    """A garage door, a gate, a hall's door: leaves of boards, or one of ribbed sections that goes up."""
    if op.word("opens") in ("leaf", "fold") and op.word("panel") not in ("sheet", "none"):
        door(op)
        return
    A.around_door(op)
    y = op.depth
    a, b, top = frame_and_lights(op, y)
    m = op.shared
    op.tag("gate")
    ly = y + (.03 if op.full else .0)
    if not op.full:
        m.face([(a, ly, 0), (b, ly, 0), (b, ly, top), (a, ly, top)], ("door", "ribs {door}"), [(0, 0), (b - a, 0), (b - a, top), (0, top)],
               pane=[(0, 0), (b - a, 0), (b - a, top), (0, top)], window=(b - a, top, 0.0))
        return
    n = max(3, round(top / .5))
    for k in range(n):
        z0, z1 = top * k / n + .004, top * (k + 1) / n - .004
        m.box(a, b, ly, ly + .02, z0, z1, LEAF, skip="blr", leaf=(b - a, z1 - z0, 0.0))
    m.face([(a, ly + .02, 0), (b, ly + .02, 0), (b, ly + .02, top), (a, ly + .02, top)], ("dark", ""))
    op.tag("handle")
    m.box((a + b) / 2 - .08, (a + b) / 2 + .08, ly - .03, ly - .012, .86, .885, METAL)
    m.box((a + b) / 2 - .06, (a + b) / 2 - .045, ly - .012, ly, .865, .88, METAL, skip="b")
    m.box((a + b) / 2 + .045, (a + b) / 2 + .06, ly - .012, ly, .865, .88, METAL, skip="b")


def balcony(op) -> None:
    """A balcony's door is a window that reaches the floor, or a leaf; then the balcony itself."""
    b = op.words.get("balcony")
    if b and b.get("form") == "loggia":
        from .balconies import loggia
        A.around_door(op)
        loggia(op)
        return
    if op.word("panel") in ("half_glazed", "panelled", "flush", "boarded") or op.word("opens") == "leaf":
        op.floor = 0.0
        door(op)
    else:
        from .windows import arched, glazing
        A.around_door(op)
        if op.head == "flat":
            glazing(op)
        else:
            arched(op)
    if b and not op.words.get("no_balcony"):
        op.draw("balcony", b.get("form", "slab"))
    elif op.word("rail") != "none":
        from .balconies import railing
        op.tag("rail")
        railing(op.shared, op.word("rail"), [(0.02, -0.02), (op.w - 0.02, -0.02)], 0.05, 1.0, op.level, op.said)


PIECES = {"kind/door": door, "kind/gate": gate, "kind/balcony": balcony}
