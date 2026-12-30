"""Shop windows (task 1018c, cut out of ``windows.py`` for 1018m)."""

from __future__ import annotations

import math

from .terrace import BLACK, CAPS, METAL, OAK, age
from .windows import FRAME, arched, around, glazing


def shop(op) -> None:
    """A shop window: a low solid foot, large panes, a rail for the upper lights; one that starts at the floor has doors in it."""
    if op.word("opens") == "leaf" or op.word("head", "flat") != "flat" and op.floor < 0.35:
        from .doors import door
        door(op)
        return
    around(op, flat_foot=op.floor < 0.35)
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
