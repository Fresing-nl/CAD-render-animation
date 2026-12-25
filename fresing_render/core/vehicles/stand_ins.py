"""Plain cars of our own that stand on a deck until real vehicles are put there: bare, or in the white cover new cars travel in (task 0894c).

``car(c, level, cover, paint)`` -> parts; ``c`` = ``car_decks.Car`` (its sizes, outline and wheels). Its zero: the front axle's middle on the ground, x forward, y left, z up –
as every vehicle of the app has it. No make, no badge: a body from the class's sizes, its glass, lamps, arches and door gaps.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from .kit import FRONT, SIDE, Part, Skin, box_cage, both, cutter, rbox, rect, revolve, rounded, smooth, smoothstep

YF = (0.0, .46, .84, 1.0)


def _shape(c):
    """The numbers the skin is made from: stations along, the top line, the belt."""
    L, H, a = c.length, c.height, c.axle
    u, z = np.array(c.line, float).T
    top = lambda s: np.interp(s, u, z)                                     # noqa: E731
    roof = u[z > .93 * z.max()]
    r0, r1 = float(roof[0]), float(roof[-1])                               # the roof from … to
    k = np.flatnonzero((u < r0) & (z < .74 * H))
    foot = float(u[k[-1]]) if len(k) else r0 - .15                         # where the windscreen begins
    back = np.flatnonzero((u > r1) & (z < .78 * H))
    tail = float(u[back[0]]) if len(back) else 1.0
    tail = min(tail, .985)
    belt = float(np.clip(top(foot) * .985, .60 * H, .72 * H))
    return L, H, a, top, r0, r1, foot, tail, belt


def _cage(c):
    L, H, a, top, r0, r1, foot, tail, belt = _shape(c)
    U = sorted({0.0, .02, .10, foot * .6, foot - .015, foot + .03, (foot + r0) / 2, r0, (r0 + r1) / 2, r1, (r1 + tail) / 2, tail, min(.985, tail + .03), 1.0})
    U = [q for k, q in enumerate(U) if k == 0 or q - U[k - 1] > .008][::-1]        # (from the tail: x grows)
    J = [-f for f in YF[::-1]][:-1] + list(YF)
    low = max(.17, c.under[1] + .03)
    rows = [low, low + .05, .42 * belt, .74 * belt, belt]
    ups = (.14, .55, .93, 1.0)
    ni, nk = len(U), len(rows) + len(ups)

    def half(s, z, zt):
        plan = np.interp(s, [0, .02, .10, .25, .5, .8, .95, 1.0], [.74, .82, .945, .995, 1.0, .99, .93, .84])
        side = np.interp(z / belt, [.25, .33, .62, .92, 1.0], [.92, .965, 1.0, .985, .955])
        if z > belt:
            side *= 1 - .235 * ((z - belt) / max(H - belt, .1)) ** 1.15
        return plan * side * c.width / 2

    def pos(i, j, k):
        s, f = U[i], J[j]
        zt = float(top(min(max(s, .012), .988)))
        if k < len(rows):
            z = rows[k] if zt > belt + .02 else rows[0] + (zt * .97 - rows[0]) * (rows[k] - rows[0]) / (belt - rows[0])
        else:
            z0 = belt if zt > belt + .02 else zt * .97
            z = z0 + (zt - z0) * ups[k - len(rows)]
        A = abs(f)
        y = f * half(s, z, zt)
        if k == nk - 1:
            z += .035 * (1 - A ** 2.2) * (1.0 if s > r0 else .6)
        z = min(z, H)
        x = a - s * L
        h = float(np.clip((z - .25) / (max(zt, .3) - .25), 0, 1))
        if i == ni - 1:
            x += -.02 - .16 * A ** 2.6 - .10 * h ** 2 + .04 * math.sin(h * math.pi)
        elif i == 0:
            x += .02 + .10 * A ** 2.6 + .05 * h ** 2
        elif s < .06:
            x -= .10 * A ** 2.4
        if k == nk - 1 and foot - .02 < s < r0 + .02:
            x += .10 * (1 - A ** 2)
        return x, y, z
    V, F = box_cage(ni, len(J), nk, pos)[:2]
    V = np.array(V, float)
    x = smooth(V, F, 2)[0][:, 0]                                           # made smooth it has shrunk a little: as long as it says again
    V[:, 0] = (V[:, 0] - x.min()) / np.ptp(x) * L + a - L
    # made smooth it is rounder than the outline a deck is worked out with: nothing of it may stand above or below that
    n0, n1, n2 = c.under
    at = (np.arange(121) + .5) / 121
    ground = lambda s: np.interp(s * L, [.02, a, a + c.base, L - .02], [n0, n1, n1, n2]) + .004        # noqa: E731
    for _ in range(6):
        P, G = smooth(V, F, 2)[:2]
        G = np.asarray(G)
        E = np.concatenate([P[G[:, k]] + (P[G[:, (k + 1) % G.shape[1]]] - P[G[:, k]]) * q for k in range(G.shape[1]) for q in (0, .25, .5, .75)])
        k = np.clip(((a - E[:, 0]) / L * 121).astype(int), 0, 120)
        hi, lo = np.full(121, -9.0), np.full(121, 9.0)
        np.maximum.at(hi, k, E[:, 2]), np.minimum.at(lo, k, E[:, 2])
        over, under = np.where(hi > 0, np.maximum(hi - top(at) + .004, 0), 0), np.where(lo < 5, np.maximum(ground(at) - lo, 0), 0)
        lack = np.where((at > r0) & (at < r1), np.clip(top(at) - .008 - hi, 0, .04), 0)        # (and the roof as high as it says)
        wide = lambda q: np.max([np.roll(q, r) for r in range(-3, 4)], 0)   # (a corner of the cage moves what lies beside it too)        # noqa: E731
        s, zt = (a - V[:, 0]) / L, np.maximum(top(np.clip((a - V[:, 0]) / L, 0, 1)), .3)
        up = np.clip((V[:, 2] - .55 * zt) / (.35 * zt), 0, 1)
        low_ = np.clip((.62 * belt - V[:, 2]) / (.35 * belt), 0, 1)
        V[:, 2] += np.interp(s, at, wide(under)) * low_ - (np.interp(s, at, wide(over)) * .8 - np.interp(s, at, lack) * .6) * up
    return V, F


def track(c) -> float:
    """Half the distance between its tyres' middles: a wide car's stand further in, so that they stay on a deck's tracks."""
    return min(c.width / 2 - .115, .935)


def _arch(x, z, r, n=30):
    t = np.radians(np.linspace(0, 180, n))
    return np.concatenate([np.stack([x + r * np.cos(t), z + r * np.sin(t)], 1), [(x - r, -.1), (x + r, -.1)]])


def _far(c, skin) -> list:
    """From far off: six sections with flat sides between them, the front one of the roof's slopes is glass."""
    L, H, a, top, r0, r1, foot, tail, belt = _shape(c)
    low, W = max(.17, c.under[1] + .03), c.width / 2
    rows = []
    for s in (0.0, foot, r0, r1, tail, 1.0):
        z = min(H, float(top(min(max(s, .015), .985))))
        w = W * (.86 if s in (0.0, 1.0) else 1.0)
        zb = min(belt, z * .94)
        rows.append([(a - s * L, y, q) for y, q in ((w, low), (w, zb), (w * (.76 if z > belt + .05 else .9), z), (-w * (.76 if z > belt + .05 else .9), z), (-w, zb), (-w, low))])
    faces = {"skin": [], "glass": []}
    for k, (p, q) in enumerate(zip(rows, rows[1:])):
        for i in range(5):
            faces["glass" if k == 1 and i == 2 else "skin"].append([p[i], q[i], q[i + 1], p[i + 1]])
    for r, turn in ((rows[0], 1), (rows[-1], -1)):
        for i in ((0, 1, 4, 5), (1, 2, 3, 4)):
            faces["skin"].append([r[k] for k in i][::turn])
    out = []
    for name, mat, Q in (("CAR BODY", skin, faces["skin"]), ("CAR WINDSCREEN", "frit", faces["glass"])):
        Q = np.array(Q, float)
        n = np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        T = np.concatenate([np.array([(0, 1, 2), (0, 2, 3)]) + 4 * k for k in range(len(Q))])
        out.append(Part(name, mat, Q.reshape(-1, 3), T, np.repeat(n, 4, 0)))
    return out


@lru_cache(64)
def _car(c, level, cover, paint) -> tuple:
    close, near = level == "close", level != "light"
    L, H, a, top, r0, r1, foot, tail, belt = _shape(c)
    X = lambda s: a - s * L                                                # noqa: E731
    V, F = _cage(c)
    R, W = c.tyre, c.width
    skin = "plate_white" if cover else paint
    if not near:
        return tuple(_far(c, skin))

    def folds(P):
        """A cover hangs in shallow folds between its hem and the car's edges."""
        q = np.sin(P[:, 0] * 9.1 + 3.1 * np.sin(P[:, 2] * 5.3)) * np.sin(P[:, 0] * 23.0 + P[:, 2] * 6.0)
        return .006 * q * smoothstep((belt + .15 - P[:, 2]) / .5) + .003 * np.sin(P[:, 2] * 31 + 2.6 * np.sin(P[:, 0] * 3.7)) * smoothstep((np.abs(P[:, 1]) - .5) / .2)

    S = Skin(V, F, solid=3 if close else 2, master=3, tol=.004 if close else .012, height=folds if cover and close else None, keep=.36 if close else .24, lips=close)
    out = S.parts
    for x in (0.0, -c.base):
        S.cut("CAR ARCH", both(_arch(x, R, R + (.075 if cover else .055)), SIDE, W * .24, W), "black", gap=0, keep=False, lip=False)
    pane = "smoke"
    ys = float(np.interp(belt / H, [.6, .75], [.79, .76])) * W / 2
    z0, z1, yr = belt + .035, H * .955, W / 2 * .60
    xf, xb = X(foot - .02), X(r0) - .02
    screen = rounded([(-ys, z0), (ys, z0), (yr, z1), (-yr, z1)], .06, 5 if close else 2)
    ends = (min(xb - .10, xf - .3), xf + .35)
    if cover:                                                                # the driver looks out of it: a window left free
        S.cut("CAR WINDSCREEN", cutter(rounded([(-.10, z0 + .04), (ys * .93, z0 + .04), (yr * .95, z1 - .09), (-.10, z1 - .09)], .05, 3), FRONT, *ends), pane, gap=.004, lip=False, lift=-.012)
    else:
        S.cut("CAR WINDSCREEN", cutter(screen, FRONT, *ends), pane, gap=.003, lip=False, lift=-.004)
    # the side windows: from the pillar in front to the one behind, a post between them
    fa, fb = X(foot + (r0 - foot) * .22) - .03, X(r0 + .02)
    van = c.id == "van" or c.height > 1.9
    e = X(r1 - (.01 if tail - r1 > .06 else .05)) if not van else X(r0 + .22)
    zt = H * (.905 if not van else .88)
    mid = X((foot + r1) / 2 + .065) if not van else e
    front = rounded([(fa, z0), (mid + .035, z0), (mid + .035, zt), (fb, zt - .01)], [.02, .03, .03, .06], 4 if close else 2)
    side = (W * .24, W)
    if near and cover:
        S.cut("CAR WINDOW", cutter(rounded([(fa - .10, z0 + .03), (mid + .10, z0 + .03), (mid + .10, zt - .04), (fb - .04, zt - .05)], .04, 3), SIDE, *side), pane, gap=.004, lip=False, lift=-.010)
    elif near:
        S.cut("CAR WINDOW", both(front, SIDE, *side), pane, gap=.004, lip=False, lift=-.004)
        if not van:
            S.cut("CAR WINDOW", both(rounded([(mid - .035, z0), (e - .12, z0 + .02), (e + .02, zt - .04), (mid - .035, zt)], [.03, .08, .06, .03], 4 if close else 2), SIDE, *side), pane, gap=.004, lip=False, lift=-.004)
    if near and not cover:
        if not van:
            S.cut("CAR REAR WINDOW", cutter(rounded([(-yr * 1.08, max(z0 + .03, H * .70)), (yr * 1.08, max(z0 + .03, H * .70)), (yr * .92, H * .93), (-yr * .92, H * .93)], .06, 4 if close else 2), FRONT, X(1.0) - .3, X(r1 - .015)), pane, gap=.003, lip=False, lift=-.004)
        else:
            S.cut("CAR REAR WINDOW", both(rounded([(.05, z0 + .02), (yr, z0 + .02), (yr * .95, zt), (.05, zt)], .05, 3), FRONT, X(1.0) - .3, X(.93)), pane, gap=.003, lip=False, lift=-.004)
        zl = float(top(.03))
        S.cut("CAR LAMP", both(rounded([(W * .27, zl * .84), (W * .47, zl * .92), (W * .49, zl * 1.10), (W * .30, zl * 1.02)], .035, 3), FRONT, X(.13), X(-.2)), "lens_glass", gap=.004, lip=False, lift=-.002)
        zr = min(belt * .97, float(top(.985)) * .93)
        S.cut("CAR TAIL LAMP", both(rounded([(W * .28, zr - .10), (W * .5, zr - .12), (W * .5, zr + .02), (W * .28, zr)], .025, 3), FRONT, X(1.05), X(.945)), "lens_red", gap=.004, lip=False, lift=-.002)
        S.cut("CAR GRILLE", cutter(rounded([(-W * .26, .27), (W * .26, .27), (W * .30, .40), (-W * .30, .40)], .04, 3), FRONT, X(.06), X(-.2)), "black", gap=.003, lip=False, lift=-.014)
        e = c.under[2] + .06
        S.cut("CAR BUMPER", cutter(rounded([(-W * .40, e), (W * .40, e), (W * .43, e + .15), (-W * .43, e + .15)], .04, 3), FRONT, X(1.05), X(.945)), "black", gap=.004, lip=False, lift=-.004)
        if close:                                                           # the tailgate's gap
            g = min(zr - .12, e + .42)
            S.cut("CAR TAILGATE", cutter(rounded([(-W * .30, g - .10), (W * .30, g - .10), (W * .27, zr + .01), (-W * .27, zr + .01)], .05, 4), FRONT, X(1.05), X(.945)), skin, gap=.006, r=.003, depth=.010)
        S.cut("CAR SILL", both(rect(-c.base + R + .12, .05, -R - .12, .285, 0), SIDE, W * .3, W), "black", gap=.003, lip=False, lift=-.008)
    if close and not cover:                                                # the doors' gaps
        zd = .30
        S.cut("CAR DOOR", both(rounded([(fa + .02, zd), (mid - .01, zd), (mid - .01, zt + .035), (fb + .04, zt + .035), (fa + .05, z0 - .02)], [.05, .05, .03, .04, .03], 3), SIDE, W * .22, W), skin, gap=.006, r=.003, depth=.012)
        if not van:
            S.cut("CAR DOOR", both(rounded([(mid - .018, zd), (-c.base + R + .20, zd), (e - .13, z0 - .03), (e + .02, zt + .03), (mid - .018, zt + .035)], [.05, .10, .10, .05, .03], 3), SIDE, W * .22, W), skin, gap=.006, r=.003, depth=.012)
    S.rest("CAR BODY", skin, lip=False)
    rest = []
    if near:
        n = 18 if close else 7
        for x in (0.0, -c.base):
            for s in (1, -1):
                y = s * track(c)
                flip = np.diag([float(s), float(s), 1.0])
                rest.append(revolve("CAR TYRE", "rubber", [(R * .64, -.10), (R * .93, -.105), (R, -.085), (R, .085), (R * .93, .105), (R * .64, .10)] if close else [(R, -.10), (R, .10), (R * .64, .10)], 20 if close else n).moved(flip, (x, y, R)))
                rest.append(revolve("CAR RIM", "rim", [(0, .035), (R * .16, .04), (R * .20, .02), (R * .54, .055), (R * .60, .09), (R * .655, .098), (R * .655, -.02)] if close else [(0, .03), (R * .50, .05), (R * .65, .098)], n, angle=40).moved(flip, (x, y, R)))
                if close:
                    t = np.linspace(0, 2 * math.pi, 9)[:-1]
                    for q in t:                                            # the dark between the spokes
                        rest.append(rbox("CAR RIM GAP", "dark", (R * .10, .004, R * .24), (0, 0, 0), .0, 0).moved([[math.cos(q), 0, math.sin(q)], [0, 1, 0], [-math.sin(q), 0, math.cos(q)]], (x + math.sin(q) * R * .37, y + s * .052, R + math.cos(q) * R * .37)))
        rest.append(rbox("CAR UNDERSIDE", "black", (c.base + c.axle * .5 + .15, W * .74, .16), ((c.axle * .5 - c.base - .15) / 2, 0, max(c.under[1], (c.under[0] + c.under[1]) / 2) + .085), 0, 0))
        for x, e in ((0.0, c.under[0]), (-c.base, c.under[2])):
            rest.append(rbox("CAR ARCH INSIDE", "dark", (2 * R + .12, W * .62, 1.5 * R + .11 - e), (x, 0, (1.5 * R + .11 + e) / 2 + .005), 0, 0))
    if near and not cover:
        for s in (1, -1):                                                  # the mirrors
            rest.append(rbox("CAR MIRROR", skin, (.11, .17, .12), (fa - .10, s * (W / 2 + .045), z0 + .06), .035, 1 if close else 0))
    if cover and close:                                                    # held by a band under the sills
        for x in (-c.base * .30, -c.base * .70):
            rest.append(rbox("CAR COVER BAND", "black", (.035, W * .985, .006), (x, 0, max(.17, c.under[1] + .03) + .006), 0, 0))
    return tuple(out + rest)


def car(c, level="near", cover=False, paint="plate_white") -> list:
    got = _car(c, level, cover, paint)
    return [Part(p.name, p.mat, p.V.copy(), p.T.copy(), p.N.copy()) for p in got]
