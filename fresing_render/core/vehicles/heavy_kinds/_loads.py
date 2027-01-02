"""What hangs in the straddling machines (task 0889e): slings and the ropes over them, a spreader for containers, a yard hook – and plain loads of our own
to show them with: a motor boat, a sailing boat, a container, a concrete girder. Every load has its zero under its middle, at its lowest point.
"""
from __future__ import annotations

import math

import numpy as np

from .. import slings
from ..kit import Door
from ..trailer_walls import container
from ..trailer_parts import Semi, loft
from ._steel import BED, FRONT, GREY, SIDE, STEEL, TOP, Bench, bar, block_of_sheaves, circle, join, lettering, part, plate, rbox, revolve, ropes, rounded, slab, tube
from ._straddle import shape

FT = {20: 6.058, 30: 9.125, 40: 12.192}                          # ISO 668
CARRY = {20: 5.853, 30: 8.918, 40: 11.985}                       # corner casting to corner casting, middle to middle


# --------------------------------------------------------------------------------------------- ropes, blocks, slings
def _ropes(v, d):
    """``p`` = ((x, y at the top, x, y at the bottom), …); its zero at the top, ``long`` metres down."""
    b = Bench(v)
    if v.full and hasattr(d, "reeve"):
        from ._reeving import falls
        points = falls(d.reeve)
        ropes(b, [(x, y, 0.) for x, y in points], [(x, y, -d.long) for x, y in points], d.r)
        return b.done()
    ropes(b, [(x, y, 0) for x, y, _p, _q in d.p], [(p, q, -d.long) for _x, _y, p, q in d.p], d.r)
    return b.done()


def _block(v, d):
    b = Bench(v)
    block_of_sheaves(b, (0, 0, 0), d.r, d.n, d.wide, down=bool(d.down), axis=d.axis, mat=GREY if d.down else GREY)
    if d.down and v.near:                                        # the shackle pin and the bow the sling goes round
        z = -1.40 * d.r
        b.add(tube("SLING PIN", STEEL, [(-d.pin / 2, 0, z), (d.pin / 2, 0, z)], .055 if d.r > .16 else .035, v.pick(16, 8, 4)))
        for s in (1, -1):
            b.add(slab("PIN PLATE", GREY, circle(0, z, .11 if d.r > .16 else .075, v.pick(20, 10, 6)), SIDE, -.012, .012, .003 if v.close else 0).moved(np.array([[0., -1, 0], [1, 0, 0], [0, 0, 1]]), (s * d.pin / 2, 0, 0)))
    return b.done()


def _sling(v, d):
    """A flat sling along ``line`` [(y, z)], ``wide``, its eyes round the pins at both ends; pads of sheepskin where the hull bends it (``pads``)."""
    b = Bench(v)
    L = np.array(d.line, float)
    L = slings.round_corners(L, .16) if v.near else slings.thinned(L, .06, 8)
    P = np.column_stack([np.zeros(len(L)), L])
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    up = np.cross(t, [1.0, 0, 0])
    h, w = d.thick / 2, d.wide / 2
    b.add(bar("SLING", d.mat, P, [(-h, -w), (h, -w), (h, w), (-h, w)], up=up, angle=40))
    if v.near:
        for s, at in ((1, 0), (-1, -1)):                          # the eye: it goes round the pin and is sewn on itself
            q, e = P[at], t[at] * s
            r = d.eye
            n = np.cross([1.0, 0, 0], e)
            a = np.linspace(0, 2 * math.pi, v.pick(17, 9, 5))
            ring = [q - e * r + (e * math.cos(k) + n * math.sin(k)) * r for k in a[:-1]]
            b.add(bar("SLING EYE", d.mat, ring, [(-h, -w * .9), (h, -w * .9), (h, w * .9), (-h, w * .9)], up=[(p - (q - e * r)) / r for p in ring], closed=True, angle=40))
            b.add(rbox("SLING SEAM", d.mat, (2 * w * .98, .9 * r + .25, d.thick * 2.4), (0, 0, 0), 0, 0).moved(np.stack([[1.0, 0, 0], e, np.cross([1.0, 0, 0], e)], 1), q + e * (r * .3 + .14)))
        if v.close:                                              # two woven lines along the web
            for s in (1, -1):
                k = .5 * w
                b.add(bar("SLING LINE", "white_lamp" if d.mat != "white_lamp" else "panel_grey", P, [(-h - .0015, s * k - .008), (h + .0015, s * k - .008), (h + .0015, s * k + .008), (-h - .0015, s * k + .008)], up=up, angle=40))
        for i, j in d.pads:                                      # (first, last share of its length) under the bends
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
            g = np.linspace(i * s[-1], j * s[-1], v.pick(9, 5, 3))
            Q = np.column_stack([np.interp(g, s, P[:, c]) for c in range(3)])
            T = np.gradient(Q, axis=0)
            b.add(bar("SLING PAD", "panel_grey", Q, [(-h - .008, -w - .05), (h + .008, -w - .05), (h + .008, w + .05), (-h - .008, w + .05)], up=np.cross(T, [1.0, 0, 0]), angle=40))
    lo = L[:, 1].min()
    b.boxes = [((d.wide, abs(L[0, 0] - L[-1, 0]), .06), (0, 0, lo))]
    return b.done()


# --------------------------------------------------------------------------------------------- the spreader and the hook
def _spreader(v, d):
    """A telescopic spreader for ``ft`` containers, its zero in the middle of the twist locks' plane (= a container's top). ``reeve`` = (half length, half
    width) of its sheaves. Its two ends slide out of the middle (``end_f``, ``end_r``)."""
    b = Bench(v)
    c = .006 if v.close else 0
    half, w = CARRY[d.ft] / 2, 1.13
    m = 2.55                                                    # half the middle part
    z = .42
    for y in (.42, -.42):                                       # the middle: two hollow girders the ends slide in
        if v.full:
            from ..kit import rect
            opening = rect(y-.121, z-.144, y+.121, z+.144, .012, 4)
            for x in np.linspace(-m+.06, m-.06, 6):
                b.add(slab("SPREADER COLLAR", BED, rect(y-.18, z-.21, y+.18, z+.21, .02, 4),
                           FRONT, x-.025, x+.025, .004, (opening,), 2))
            b.add(slab("SPREADER GIRDER", BED, rect(y-.15, z-.18, y+.15, z+.18, .016, 4),
                       FRONT, -m, m, .004, (opening,), 2))
            continue
        b.block("SPREADER GIRDER", BED, (2 * m, .30, .36), (0, y, z), .012 if v.close else 0, 1)
        if v.close:
            for x in np.linspace(-m + .06, m - .06, 6):
                b.block("SPREADER COLLAR", BED, (.05, .36, .42), (x, y, z), .006, 1)
    for x in (-m + .12, 0, m - .12):
        b.block("SPREADER CROSS", BED, (.22, .60, .26), (x, 0, z), .01 if v.close else 0, 1)
    b.block("SPREADER HYDRAULICS", "panel_grey", (.95, .40, .34), (.72, 0, z + .28), .03 if v.close else 0, 1)
    b.block("SPREADER CABLE BASKET", "galv", (.70, .52, .30), (-.80, 0, z + .26), .02 if v.close else 0, 1)
    if v.full:
        from ._pantograph import inlet
        inlet(b)
        for s in (-1, 1):
            b.block("YOKE", BED, (.19, 3.32, .15), (s*2.85, 0, .83))
            for side in (-1, 1):
                b.block("YOKE FOOT", BED, (.54, .20, .22), (s*2.62, side*.42, .69))
                b.block("GUIDE SHOE", GREY, (.21, .12, .29), (s*2.85, side*1.703, .84))
                b.block("WEAR PAD", "rubber", (.142, .012, .18), (s*2.85, side*1.769, .84))
    rx, ry = d.reeve
    for x in (rx, -rx):
        b.block("HEAD BEAM", BED, (.26, 2 * ry + .3, .22), (x, 0, z + .32), .01 if v.close else 0, 1)
        for y in (ry, -ry):
            block_of_sheaves(b, (x, y, z + .75), .21, 2, .20, down=True, axis="y")
            if v.full:
                from ._reeving import wrap
                wrap(b, x, y, z+.75)
            b.block("SHEAVE FOOT", GREY, (.18, .24, .16), (x, y, z + .46), 0, 0)
    b.boxes = [((2 * half + .2, 1.2, .40), (0, 0, z)), ((.25, 2 * w + .15, .30), (half, 0, .25)), ((.25, 2 * w + .15, .30), (-half, 0, .25))]
    b.doors = {}
    for s, node in ((1, "end_f"), (-1, "end_r")):
        n = len(b.out)
        for y in (.42, -.42):                                   # what slides: thinner, seen from the middle part's end on
            b.block("SPREADER ARM", GREY, (half - .6 - .05, .22, .26), (s * (half + .6 - .05) / 2, y, z), .008 if v.close else 0, 1)
        b.block("END BEAM", BED, (.30, 2 * w + .22, .30), (s * half, 0, .27), .02 if v.close else 0, 1)
        for y in (.42, -.42):
            b.block("END KNEE", BED, (.40, .24, .42), (s * (half - .12), y, .36), .012 if v.close else 0, 1)
        for y in (w, -w):
            b.block("LOCK HOUSING", GREY, (.24, .24, .30), (s * half, y, .18), .015 if v.close else 0, 1)
            if v.near:
                b.add(revolve("TWIST LOCK CONE", STEEL, [(0, -.10), (.02, -.10), (.045, -.06), (.045, -.035), (.03, -.03), (.03, .04), (0, .04)], v.pick(16, 8, 5), "z").moved(np.diag([1.25, .8, 1]), (s * half, y, 0)))
                f = np.sign(y)                                  # flippers that find the box's corner
                b.add(slab("FLIPPER", "yellow_hose", rounded([(-.13, .24), (.13, .24), (.17, .02), (.11, -.34), (-.11, -.34), (-.17, .02)], .04 if v.close else 0, 3), SIDE, -.012, .012, .004 if v.close else 0, sides=2).moved(t=(s * half, y + f * .17, 0)))
                b.add(tube("FLIPPER SHAFT", STEEL, [(s * half - .10, y + f * .155, .20), (s * half + .10, y + f * .155, .20)], .035, v.pick(12, 6, 4)))
        for p in b.out[n:]:
            p.node = node
        b.doors[node] = Door((s * half, 0, z), "slide", (s * (CARRY[40] / 2 - half) if d.ft < 40 else s * (CARRY[20] / 2 - half), 0.0, 0.0))
    return b.done()


def _yard_hook(v, d):
    """A lower block with a double hook under it, ``tonnes``; its zero = where a sling lies in the hook."""
    b = Bench(v)
    k = (d.tonnes / 40.0) ** .35
    r = .30 * k
    z = 1.05 * k
    block_of_sheaves(b, (0, 0, z + .35 * k), r, 4, .55 * k, down=True, axis=d.axis)
    if v.near:
        b.add(revolve("HOOK SHANK", STEEL, [(0, z), (.075 * k, z), (.075 * k, .30 * k), (.10 * k, .20 * k), (0, .20 * k)], v.pick(18, 8, 5), "z"))
        b.block("HOOK CROSSHEAD", GREY, (.40 * k, .40 * k, .16 * k), (0, 0, z - .06 * k), .03 if v.close else 0, 1)
        n = v.pick(13, 7, 4)
        for s in (1, -1):                                       # one prong of the double hook
            c = np.array([s * .16 * k, .06 * k])
            P = [(0, 0, .26 * k)] + [(c[0] + s * .15 * k * math.cos(math.radians(q)), 0, c[1] + .15 * k * math.sin(math.radians(q)) - .02) for q in np.linspace(-150, 25, n)]
            R = np.interp(np.linspace(0, 1, len(P)), [0, .35, .8, 1], [.10 * k, .075 * k, .055 * k, .02 * k])
            b.add(tube("HOOK", STEEL, P, R, v.pick(14, 8, 5)))
    else:
        b.block("HOOK", STEEL, (.6 * k, .2 * k, .9 * k), (0, 0, .4 * k), 0, 0)
    b.boxes = [((.7 * k, .7 * k, 1.8 * k), (0, 0, .9 * k))]
    return b.done()


# --------------------------------------------------------------------------------------------- loads to show it with
def hull_rings(long, wide, deep, kind="motor", n=25, m=13):
    """A plain hull of our own: rings of points from the stern to the bow, open on top. ``deep`` = keel to deck in the middle. Its zero: the keel, the
    middle of its length."""
    X = (1 - np.cos(np.linspace(0, math.pi, n))) / 2
    X = .55 * X + .45 * np.linspace(0, 1, n)
    out = []
    for s in X:
        f = max(0.0, (s - .45) / .55)                             # towards the bow
        if kind == "sail":
            half = wide / 2 * (1 - f ** 2.0) ** .75 * (1 - .40 * max(0, (.45 - s) / .45) ** 2.0)
            keel = deep * (.02 + .60 * f ** 3.2 + .30 * max(0, (.35 - s) / .35) ** 1.6)
            e = 2.1
            sheer = deep * (1 + .10 * f ** 2 + .02 * (1 - s))
            t = np.linspace(0, math.pi / 2, m)
            y = half * np.sin(t) ** (2 / e)
            z = sheer - (sheer - keel) * np.cos(t) ** (2 / e)
        else:
            half = wide / 2 * (1 - f ** 2.6) ** .70
            keel = deep * .90 * f ** 3.6
            sheer = deep * (1 + .22 * f ** 1.6)
            chine_y, chine_z = half * (.90 - .35 * f ** 1.5), keel + (sheer - keel) * (.30 + .16 * f)
            a = m // 2
            u = np.linspace(0, 1, a + 1)
            y = np.concatenate([chine_y * u, chine_y + (half - chine_y) * np.linspace(0, 1, m - a)[1:] ** .7])
            z = np.concatenate([keel + (chine_z - keel) * (u ** 1.15), chine_z + (sheer - chine_z) * np.linspace(0, 1, m - a)[1:]])
        x = (s - .5) * long + (.045 * long * f ** 3 * (z - keel) / max(sheer - keel, 1e-6) if f else 0)
        out.append(np.column_stack([np.broadcast_to(x, y.shape), y, z]))
    return out


def hull_mesh(long, wide, deep, kind="motor"):
    """The hull as (points, triangles), both sides and its deck, for ``slings.fit``. A sailing boat's keel is not in it: slings go before and behind it."""
    R = [np.concatenate([r[::-1] * [1, -1, 1], r[1:]]) for r in hull_rings(long, wide, deep, kind)]
    p = loft("HULL", "body", R, True, 40)
    return p.V, p.T


def strip(A):
    """Rows of points (k, n, 3) as one skin."""
    k, n = A.shape[:2]
    a = (np.arange(k - 1)[:, None] * n + np.arange(n - 1)).ravel()
    return A.reshape(-1, 3), np.concatenate([np.stack([a, a + 1, a + n + 1], 1), np.stack([a, a + n + 1, a + n], 1)])


def cut_level(V, T, z):
    """The same skin with every triangle that crosses the level ``z`` cut there."""
    V, T, out, new = list(map(tuple, V)), np.asarray(T), [], {}

    def on(i, j):
        k = (min(i, j), max(i, j))
        if k not in new:
            p, q = np.array(V[i]), np.array(V[j])
            new[k] = len(V)
            V.append(tuple(p + (q - p) * (z - p[2]) / (q[2] - p[2])))
        return new[k]
    for t in T.tolist():
        up = [V[i][2] > z + 1e-6 for i in t]
        low = [V[i][2] < z - 1e-6 for i in t]
        if not (any(up) and any(low)):
            out.append(t)
            continue
        if sum(up) == 1 or sum(low) == 1 and not (sum(up) == 1):
            k = (up if sum(up) == 1 else low).index(True)
            a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
            p = on(a, b) if abs(V[b][2] - z) > 1e-6 else b
            q = on(a, c) if abs(V[c][2] - z) > 1e-6 else c
            out.append([a, p, q])
            out += [[p, b, c], [p, c, q]] if p != b and q != c else [[p, b, c]] if p != b else [[b, c, q]] if q != c else []
    return np.array(V), np.array(out)


def _boat(v, d):
    b = Bench(v)
    L, W, D = d.long, d.wide, d.deep
    near = v.near
    R = hull_rings(L, W, D, d.kind, v.pick(41, 21, 9), v.pick(21, 11, 5))
    full = [np.concatenate([r[::-1] * [1, -1, 1], r[1:]]) for r in R]
    n = len(full[0])
    wl = D * (.42 if d.kind == "motor" else .50)                 # the water line
    A = np.array(full)
    V, T = strip(A)
    N = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if (N * (V[T].mean(1) - [0, 0, D])).sum() < 0:
        T = T[:, ::-1]
    V, T = cut_level(V, T, wl)                                    # what lies under water has another paint
    V, T = cut_level(V, T, wl + .05 * D)
    z = V[T].mean(1)[:, 2]
    for mat, keep in ((d.under, z < wl), ("black", (z >= wl) & (z < wl + .05 * D)), ("white_lamp", z >= wl + .05 * D)):
        b.add(part("HULL", mat, V, T[keep], 60))
    # transom and deck
    o = A[0]
    b.add(part("TRANSOM", "white_lamp", np.concatenate([o, [o.mean(0)]]), np.array([(j, n, j + 1) for j in range(n - 1)] + [(n - 1, n, 0)]), 20))
    deck_z = lambda i: A[i, 0, 2] - .05 * D          # noqa: E731
    dv = np.array([(A[i, 0, 0], s * A[i, 0, 1] * .985, deck_z(i)) for i in range(len(A)) for s in (1, -1)])
    dt = np.array([t for i in range(len(A) - 1) for t in ((2 * i, 2 * i + 2, 2 * i + 1), (2 * i + 1, 2 * i + 2, 2 * i + 3))])
    dn = np.cross(dv[dt[:, 1]] - dv[dt[:, 0]], dv[dt[:, 2]] - dv[dt[:, 0]])[:, 2].sum()
    b.add(part("DECK", "wood" if d.kind == "sail" else "panel_grey", dv, dt if dn > 0 else dt[:, ::-1], 30))
    edge = [np.array([A[i, s, 0], A[i, s, 1], A[i, s, 2]]) for s in (0, -1) for i in range(len(A))]
    k = len(A)
    for s in (0, 1):
        b.add(tube("RUB RAIL", "black", edge[s * k:(s + 1) * k], .012 * D + .012, v.pick(10, 6, 4)))
    dz = lambda x: float(np.interp(x, A[:, 0, 0], A[:, 0, 2])) - .05 * D          # noqa: E731
    hw = lambda x: float(np.interp(x, A[:, 0, 0], np.abs(A[:, 0, 1])))           # noqa: E731

    def house(x0, x1, w, z0, h, lean0, lean1, tumble, mat, windows=0, r=.12):
        """A deck house: leaning front and back, sides that lean in, windows as dark panes proud of it."""
        s = min(1.0, L / 12)

        def taper(P):
            u = (P[:, 2] / h + .5).clip(0, 1)
            f = (P[:, 0] / (x1 - x0) + .5).clip(0, 1)
            P[:, 0] += -u * lean1 * f + u * lean0 * (1 - f)
            P[:, 1] *= 1 - tumble * u
            return P
        b.add(rbox("DECK HOUSE", mat, (x1 - x0, w, h), ((x0 + x1) / 2, 0, z0 + h / 2), r * s if near else 0, v.pick(4, 2, 0), taper=taper))
        if windows and near:
            for side in (1, -1):
                a0, a1 = x0 + lean0 * .45 + .10 * (x1 - x0), x1 - lean1 * .55 - .04 * (x1 - x0)
                for k in range(windows):
                    p, q = a0 + (a1 - a0) * (k + .04) / windows, a0 + (a1 - a0) * (k + .96) / windows
                    last = k == windows - 1
                    g = [(p, .42 * h), (q + (lean1 * .16 if last else 0), .42 * h), (q - (lean1 * .20 if last else 0), .82 * h), (p + (lean0 * .3 if k == 0 else 0), .82 * h)]
                    y = lambda z: side * (w / 2 * (1 - tumble * z / h))          # noqa: E731
                    pp = slab("CABIN WINDOW", "gloss", rounded(g, .05 * s, 3) if v.close else g, SIDE, -.006, .006, .003 if v.close else 0, sides=2)
                    pp.V[:, 1] += y(pp.V[:, 2]) + side * .002
                    b.add(pp.moved(t=(0, 0, z0)))
            zl, zh = .42 * h, .84 * h                              # the windscreen, in two panes
            for s2 in (1, -1):
                xs = lambda z: x1 - lean1 * z / h + .004                # noqa: E731
                P = np.array([(xs(zl), s2 * .03, zl), (xs(zl), s2 * w * .42, zl), (xs(zh), s2 * w * .39, zh), (xs(zh), s2 * .03, zh)]) + [0, 0, z0]
                P = np.concatenate([P, P - [.02, 0, 0]])
                T_ = np.array([(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 5, 1), (0, 4, 5), (1, 5, 6), (1, 6, 2), (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0)])
                b.add(part("CABIN WINDOW", "gloss", P, T_ if s2 > 0 else T_[:, ::-1], 20))
    rail = v.pick(8, 5, 3)
    if d.kind == "motor":
        x0, x1 = -.22 * L, .20 * L
        z0 = min(dz(x0), dz(x1)) - .02
        h = max(1.25, .52 * D)
        wh = 1.62 * hw(0)
        house(x0, x1, wh, z0, h, .02 * L, .075 * L, .12, "white_lamp", 3, .22)
        house(.10 * L, .33 * L, 1.25 * hw(.30 * L), dz(.2 * L) - .05, .34 * h, 0, .06 * L, .18, "white_lamp", 0, .2)
        b.add(rbox("FLY BRIDGE", "white_lamp", (.30 * L, wh * .84, .10 * h), (-.04 * L, 0, z0 + h + .02 * h), .04 if near else 0, v.pick(3, 1, 0)))
        if near:
            z1 = z0 + h * 1.06
            b.add(rbox("FLY SEAT", "trim", (.45, wh * .5, .42), (-.07 * L, 0, z1 + .2), .06, 2))
            b.add(rbox("FLY CONSOLE", "white_lamp", (.45, wh * .45, .62), (.045 * L, 0, z1 + .3), .08, 2), rbox("FLY SCREEN", "gloss", (.03, wh * .55, .32), (.075 * L, 0, z1 + .72), .01, 1))
            arch = [(-.15 * L, y, z1 + z) for y, z in ((wh * .40, 0), (wh * .36, .9), (wh * .26, 1.12), (-wh * .26, 1.12), (-wh * .36, .9), (-wh * .40, 0))]
            b.add(tube("RADAR ARCH", "white_lamp", arch, .07, v.pick(14, 8, 4), spline=v.pick(4, 2, 0)), revolve("RADAR", "white_lamp", [(0, .22), (.24, .20), (.29, .10), (.27, 0), (0, 0)], v.pick(24, 12, 6), "z").moved(t=(-.15 * L, 0, z1 + 1.18)))
        for s in (1, -1):                                         # bow rail
            X = np.linspace(-.02 * L, .455 * L, v.pick(9, 7, 4))
            P = [(x, s * hw(x) * .90, dz(x) + .62) for x in X]
            b.add(tube("BOW RAIL", "chrome", P, .016, rail))
            if near:
                for x, y, z in P:
                    b.add(tube("BOW RAIL", "chrome", [(x, y, dz(x)), (x, y, z)], .012, rail))
        if near:
            for s in (1, -1):                                     # shafts, screws, rudders, trim
                y = .22 * W
                b.add(tube("SHAFT", STEEL, [(-.18 * L, s * y, .16 * D), (-.40 * L, s * y, .035 * D)], .028, 8))
                b.add(plate("SHAFT STRUT", "castiron", [(-.385 * L, .02 * D), (-.375 * L, .02 * D), (-.355 * L, .20 * D), (-.375 * L, .20 * D)], SIDE, s * y - .012, s * y + .012))
                hub = np.array([-.405 * L, s * y, .035 * D])
                rp = .085 * D + .05
                b.add(revolve("SCREW HUB", "castiron", [(0, .10), (.05, .06), (.055, -.06), (0, -.10)], 12, "x").moved(t=hub))
                for k in range(4):
                    a = k * math.pi / 2 + .4
                    q = slab("SCREW BLADE", "castiron", rounded([(.0, -.05), (rp * .5, -.10), (rp, -.05), (rp, .06), (rp * .5, .11), (.0, .05)], .04, 2), TOP, -.006, .006, 0)
                    Rb = np.array([[0, math.sin(.6), math.cos(.6)], [math.cos(a), -math.sin(a) * math.cos(.6), math.sin(a) * math.sin(.6)], [math.sin(a), math.cos(a) * math.cos(.6), -math.cos(a) * math.sin(.6)]])
                    b.add(q.moved(Rb, hub))
                b.add(plate("RUDDER", d.under, rounded([(-.485 * L, -.02 * D), (-.44 * L, -.02 * D), (-.435 * L, .22 * D), (-.475 * L, .22 * D)], .05, 3), SIDE, s * y - .02, s * y + .02, .008))
    else:
        z0 = dz(0) - .03
        house(-.12 * L, .20 * L, 1.10 * hw(0), z0, .30 * D, .02 * L, .10 * L, .16, "white_lamp", 3, .16)
        if near:                                                  # cockpit, keel, rudder, stanchions; the mast lies on deck
            b.block("COCKPIT", "trim", (.20 * L, .95 * hw(-.3 * L), .05), (-.25 * L, 0, dz(-.25 * L) + .03), 0, 0)
            b.add(revolve("WHEEL PEDESTAL", "white_lamp", [(0, .9), (.08, .88), (.10, 0), (0, 0)], 12, "z").moved(t=(-.30 * L, 0, dz(-.3 * L))),
                  tube("STEERING", "chrome", [(-.30 * L - .1, .42 * math.cos(a), dz(-.3 * L) + .85 + .42 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)], .014, 7, closed=True))
        for s in (1, -1):
            X = np.linspace(-.44 * L, .42 * L, v.pick(10, 8, 4))
            for h in (.60, .32) if near else (.60,):
                b.add(tube("LIFE LINE", "chrome", [(x, s * hw(x) * .93, dz(x) + h) for x in X], .007 if h < .6 else .009, rail))
            if near:
                b.add(join([tube("STANCHION", "chrome", [(x, s * hw(x) * .93, dz(x)), (x, s * hw(x) * .93, dz(x) + .62)], .013, rail) for x in X], "STANCHION"))
        zk = -d.keel
        o_ = [(-.075 * L, .06 * D), (.065 * L, .06 * D), (.035 * L, zk + .25), (-.060 * L, zk + .25)]
        b.add(plate("KEEL FIN", d.under, o_, SIDE, -.055, .055, .02 if v.close else 0))
        b.add(rbox("KEEL BULB", d.under, (.16 * L, .34, .28), (-.01 * L, 0, zk + .14), .13 if near else 0, v.pick(3, 2, 0)))
        b.add(plate("RUDDER", d.under, rounded([(-.455 * L, zk + .5), (-.415 * L, zk + .5), (-.40 * L, .36 * D), (-.45 * L, .36 * D)], .04, 3), SIDE, -.03, .03, .01 if v.close else 0))
    b.boxes = [((L * .80, W * .9, D * .7), (-.08 * L, 0, D * .55)), ((L * .2, W * .45, D * .4), (.42 * L, 0, D * .9)), ((.36 * L, W * .7, D * .4), (0, 0, D * 1.2))]
    return b.done()


def _box(v, d):
    """A container, its zero under its middle; the doors look back. ``mat`` = its paint."""
    L = FT[d.ft]
    s = Semi(L / 2, v.near)
    container(s, 0.0, L, 0.0, d.high)
    b = Bench(v)
    for p in s.m.parts:
        p.mat = d.mat if p.mat == "body" else p.mat
        p.zone = 0
        b.add(p)
    b.boxes = [((L, 2.438, d.high), (0, 0, d.high / 2))]
    if v.near:                                                  # its number on both sides
        for y, look in ((1.226, (0, 1, 0)), (-1.226, (0, -1, 0))):
            lettering(b, "889205", (-look[1] * (L / 2 - 1.3), y, d.high - .42), look, .16)
    return b.done()


def _girder(v, d):
    """A concrete bridge girder, ``long`` metres: a wide lower flange, a thin web, an upper flange with bars sticking out; two wooden blocks on it."""
    b = Bench(v)
    H, L = d.high, d.long
    o = [(-.45, 0), (.45, 0), (.45, .20), (.12, .38), (.10, H - .22), (.40, H - .10), (.40, H), (-.40, H), (-.40, H - .10), (-.10, H - .22), (-.12, .38), (-.45, .20)]
    b.add(slab("CONCRETE GIRDER", "trim", [(y, z) for y, z in o], FRONT, -L / 2, L / 2, .015 if v.close else 0, sides=2))
    if v.close:
        n = round(L / .30)
        P = [tube("STIRRUP", "castiron", [(-L / 2 + L * (k + .5) / n, -.18, H - .02), (-L / 2 + L * (k + .5) / n, -.18, H + .14), (-L / 2 + L * (k + .5) / n, .18, H + .14), (-L / 2 + L * (k + .5) / n, .18, H - .02)], .008, 4) for k in range(n)]
        b.add(join(P, "STIRRUP"))
    b.boxes = [((L, .8, H), (0, 0, H / 2))]
    return b.done()


def _legs(v, d):
    """Rope slings from one hook at the zero down to ``p`` = ((x, y, z), …), and round the load there when ``under``."""
    b = Bench(v)
    b.add(join([tube("SLING LEG", STEEL, [(0, 0, 0), p], .016, v.pick(8, 5, 3)) for p in d.p], "SLING LEG"))
    return b.done()


for _i, _l, _m in (("ropes", "Hoist ropes", _ropes), ("block", "Rope block", _block), ("sling", "Sling", _sling), ("spreader", "Spreader", _spreader), ("yard_hook", "Hook", _yard_hook), ("boat", "Boat", _boat),
                   ("box", "Container", _box), ("girder", "Concrete girder", _girder), ("legs", "Slings", _legs)):
    shape(_i, _l, _m, full=_i in ("spreader", "ropes"))
