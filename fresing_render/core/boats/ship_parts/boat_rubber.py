"""Rubber boats with an open cockpit (task 0892c): a RIB with a console, 7 to 12 m, and a fast rescue boat, 6 to 8.5 m.

First what every rubber boat, lifeboat and davit of this task is drawn with: ``fair`` (one smooth line through a few points), ``Hose`` (a thick tube along such a
line, with places on its skin for strakes, patches and letters), ``slab`` (a moulded body from its outline seen from the side), ``jockey``, ``desk``, ``screen``, ``legs`` …
Every piece is a function of its place and its sizes and gives ``Part``s, so that it can move to ``boat_kit.py`` one day.

Metres; a boat is drawn once with her stern at the left, afloat at z = 0, and ``Lined`` makes the other lengths. Sizes: ``tasks/0892/REF-boats.md``, part c.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from .. import boat_kit as K, fit as F, hull as H
from ..boat_kit import box, by, close, cyl, light
from ..model import Model, Move
from ..ship_forms import Area, Lined, Plan
from ..ship_frame import Drive, Field, House, Hull, Number, Option, Thing, form, shifted
from ...vehicles import kit
from ...vehicles.kit import part, revolve, rounded, tube

E = np.array


# --------------------------------------------------------------------------------------------- the pieces
def fair(P, n=40, by_x=False):
    """``n`` points of one smooth line (a natural cubic spline over the way along it) through a few points."""
    P = E(P, float)
    if len(P) < 3:
        return P[0] + np.linspace(0, 1, n)[:, None] * (P[-1] - P[0])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    h = np.diff(s)
    m = len(P)
    A, b = np.eye(m), np.zeros_like(P)
    for i in range(1, m - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        b[i] = 6 * ((P[i + 1] - P[i]) / h[i] - (P[i] - P[i - 1]) / h[i - 1])
    M = np.linalg.solve(A, b)
    q = np.linspace(0, s[-1], n)
    k = np.clip(np.searchsorted(s, q, "right") - 1, 0, m - 2)
    a, c, d = (s[k + 1] - q)[:, None], (q - s[k])[:, None], h[k][:, None]
    return (M[k] * a ** 3 + M[k + 1] * c ** 3) / (6 * d) + (P[k] / d - M[k] * d / 6) * a + (P[k + 1] / d - M[k + 1] * d / 6) * c


def soft(P, r, seg):
    """A closed outline whose corners are round, always the same number of points for as many corners."""
    P, out = E(P, float), []
    for a, b, c in zip(np.roll(P, 1, 0), P, np.roll(P, -1, 0)):
        u, v = a - b, c - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        u, v = u / lu, v / lv
        half = math.acos(max(-1.0, min(1.0, float(u @ v)))) / 2
        d = min(r / max(math.tan(half), 1e-3), .49 * lu, .49 * lv)
        rr = d * math.tan(half)
        m = (u + v) / max(np.linalg.norm(u + v), 1e-9)
        o = b + m * rr / max(math.sin(half), 1e-3)
        p, q = b + u * d - o, b + v * d - o
        for t in np.linspace(0, 1, seg + 1):
            w = p * (1 - t) + q * t
            out.append(o + w / max(np.linalg.norm(w), 1e-9) * rr)
    return E(out)


def pick(i, label, options, group):
    return Field(i, label, tuple(Option(*q) for q in options), True, group)


def grid(name, mat, V, m, n, angle=40, wrap=False, node="body", caps=False):
    """``m`` rows of ``n`` points as a skin; ``wrap``: each row goes round; ``caps``: the first and the last row are closed."""
    V = E(V, float).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n if wrap else n - 1), indexing="ij")
    i, j = i.ravel(), j.ravel()
    k = (j + 1) % n
    T = [np.stack([i * n + j, i * n + k, (i + 1) * n + k], 1), np.stack([i * n + j, (i + 1) * n + k, (i + 1) * n + j], 1)]
    if caps:
        c = np.arange(1, n - 1)
        T += [np.stack([0 * c, c + 1, c], 1), np.stack([0 * c, c, c + 1], 1) + (m - 1) * n]
    return part(name, mat, V, np.concatenate(T), angle, node)


class Hose:
    """A thick round tube along a line that goes from the port stern round the bow to the starboard stern. ``at(s, a, off)`` = a place on its skin: ``s`` metres along it,
    ``a`` degrees round it (0 = out, 90 = up, 180 = in)."""

    def __init__(self, P, r):
        self.P = P = E(P, float)
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        self.L = self.s[-1]
        self.r = np.broadcast_to(E(r, float), len(P)).copy()
        t = np.gradient(P, axis=0)
        self.t = t / np.linalg.norm(t, axis=1, keepdims=True)
        o = np.cross((0, 0, 1.0), self.t)
        self.o = o / np.linalg.norm(o, axis=1, keepdims=True)
        self.u = np.cross(self.t, self.o)

    def _of(self, A, s):
        return np.stack([np.interp(s, self.s, A[:, k]) for k in range(3)], -1)

    def at(self, s, a, off=0.0):
        """-> (points, normals)"""
        s, a = np.broadcast_arrays(E(s, float), np.radians(E(a, float)))
        n = self._of(self.o, s) * np.cos(a)[..., None] + self._of(self.u, s) * np.sin(a)[..., None]
        return self._of(self.P, s) + n * (np.interp(s, self.s, self.r) + off)[..., None], n

    def skin(self, name, mat, s0, s1, m, n, off=0.0, a0=0.0, a1=360.0):
        """Its skin from ``s0`` to ``s1``, all the way round."""
        S = np.linspace(s0, s1, m)
        A = np.linspace(a0, a1, n, endpoint=False)
        V, N = self.at(S[:, None], A[None, :], off)
        p = grid(name, mat, V, m, n, 60, wrap=True)
        return p

    def patch(self, name, mat, s0, s1, a0, a1, off=.004, m=None, n=None):
        """A sheet glued on its skin, its edge going down to it."""
        n = n or max(2, int(abs(a1 - a0) / by(9, 16, 45)) + 1)
        ds, da = .006, 1.4 * np.sign(a1 - a0)
        S = np.r_[s0, s0 + ds, self.s[(self.s > s0 + 2 * ds) & (self.s < s1 - 2 * ds)] if m is None else [], s1 - ds, s1]
        A = np.r_[a0, np.linspace(a0 + da, a1 - da, n), a1]
        full = self.at(S[:, None], A[None, :], off)[0]
        full[[0, -1]] = self.at(S[[0, -1]][:, None], A[None, :], -.002)[0]
        full[:, [0, -1]] = self.at(S[:, None], A[[0, -1]][None, :], -.002)[0]
        return _out(grid(name, mat, full, len(S), len(A), 50), self.at((s0 + s1) / 2, (a0 + a1) / 2)[1])

    def ribbon(self, name, mat, s0, s1, a, section):
        """A profile along it at the angle ``a``: ``section`` = [(out of the skin, up along it)]."""
        S = np.r_[s0, self.s[(self.s > s0 + .02) & (self.s < s1 - .02)], s1]
        m = len(S)
        P, N = self.at(S, np.full(m, float(a)))
        T = self._of(self.t, S)
        U = np.cross(T, N)
        Q = E(section, float)
        V = P[:, None] + N[:, None] * Q[None, :, :1] + U[:, None] * Q[None, :, 1:]
        return F.outward(grid(name, mat, V, m, len(Q), 38, wrap=True, caps=True))

    def place(self, s, a, sign=1):
        """``place`` for letters about (s, a), read from outside."""
        r = float(np.interp(s, self.s, self.r))

        def of(q, t):
            p, n = self.at(s + sign * q, a + math.degrees(t / r))
            return p, n
        return of


def _out(p, way):
    """The same skin with its faces towards ``way``."""
    q = p.V[p.T]
    if (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) @ E(way, float)).sum() < 0:
        p.T = p.T[:, ::-1]
        p.N = -p.N
    return p


def slab(name, mat, outline, y0, y1, r=.03, corner=.04, seg=None, node="body", bend=None, angle=32):
    """A moulded body: its outline from the side [(x, z)], from ``y0`` to ``y1``, all its edges round. ``bend(V)`` may curve it."""
    k = by(5, 3, 1) if seg is None else seg
    if light():
        r = 0
        corner = 0 if corner <= .06 else corner
    C = rounded(outline, corner, k) if corner else outline
    C = E(C)[np.r_[True, np.linalg.norm(np.diff(C, axis=0), axis=1) > 1e-5]]
    if np.sum(C[:, 0] * np.roll(C[:, 1], -1) - np.roll(C[:, 0], -1) * C[:, 1]) < 0:
        C = C[::-1]
    a, b = C - np.roll(C, 1, 0), np.roll(C, -1, 0) - C
    a, b = a / np.linalg.norm(a, axis=1, keepdims=True), b / np.linalg.norm(b, axis=1, keepdims=True)
    N = np.stack([a[:, 1] + b[:, 1], -a[:, 0] - b[:, 0]], 1)
    N /= np.maximum(np.einsum("ij,ij->i", N, np.stack([a[:, 1], -a[:, 0]], 1)), .35)[:, None]
    r = min(r, .49 * abs(y1 - y0))
    q = np.linspace(0, math.pi / 2, by(4, 3, 2)) if r > .004 else [math.pi / 2]
    rows = [(C - N * r * (1 - math.sin(t)), min(y0, y1) + r * (1 - math.cos(t))) for t in q] + [(C - N * r * (1 - math.sin(t)), max(y0, y1) - r * (1 - math.cos(t))) for t in q[::-1]]
    n = len(C)
    V = np.concatenate([np.column_stack([c[:, 0], np.full(n, y), c[:, 1]]) for c, y in rows])
    i = np.arange(n)
    j = (i + 1) % n
    T = [t for w in range(len(rows) - 1) for t in (np.stack([w * n + i, (w + 1) * n + j, w * n + j], 1), np.stack([w * n + i, (w + 1) * n + i, (w + 1) * n + j], 1))]
    tt = E(H.m3.triangulate([rows[0][0]]), int)
    T += [tt, tt[:, ::-1] + (len(rows) - 1) * n]
    if bend is not None:
        V = bend(V)
    return F.outward(part(name, mat, V, np.concatenate(T), angle, node))


def pipe(name, mat, P, r=.02, n=None, soft=.10, node="body", closed=False):
    """A bent metal tube: straight runs, round corners, both its ends where they were asked for at every level."""
    P = F._soft(P, soft) if soft and len(P) > 2 and not light() else E(P, float)
    if light() and len(P) > 12:
        P = P[np.unique(np.r_[np.linspace(0, len(P) - 1, 12).round().astype(int)])]
    return tube(name, mat, P, r, n or by(10, 7, 4), node, closed)


def curve_pipe(name, mat, P, r=.02, m=None, n=None, node="body"):
    return tube(name, mat, fair(P, m or by(22, 12, 6)), r, n or by(10, 7, 4), node)


def both(f):
    return [p for s in (1, -1) for p in f(s)]


# --------------------------------------------------------------------------------------------- seats, desk, screen
def jockey(at, mat="seat", foot="white", l=.86, back=True, hoop=True, k=1.0):
    """A seat one sits astride on: a moulded pod, a soft saddle, a back rest that carries the next one's grab rail."""
    out = [slab("JOCKEY POD", foot, [(-l * .46, 0), (l * .34, 0), (l * .38, .30), (l * .42, .50), (-l * .50, .54), (-l * .50, .20)], -.15 * k, .15 * k, .05, .06),
           slab("JOCKEY SEAT", mat, [(-l * .53, .52), (l * .44, .48), (l * .46, .57), (l * .30, .63), (-l * .30, .66), (-l * .53, .70)], -.19 * k, .19 * k, .055, .05)]
    if back:
        out += [slab("JOCKEY BACK", mat, [(-l * .55, .66), (-l * .42, .66), (-l * .46, .90), (-l * .52, 1.10), (-l * .60, 1.10), (-l * .60, .88)], -.19 * k, .19 * k, .045, .04)]
        if hoop and not light():
            x = -l * .60
            out += [pipe("JOCKEY RAIL", "rail", [(x + .03, -.15, .72), (x - .05, -.15, .84), (x - .10, -.15, 1.17), (x - .10, .15, 1.17), (x - .05, .15, .84), (x + .03, .15, .72)], .014, soft=.06)]
    if close():
        out += [box("JOCKEY LATCH", "steel", (.05, .008, .03), (0, s * .153, .40), .003) for s in (1, -1)] + [slab("JOCKEY PIPING", "black", [(-l * .54, .655), (-l * .2, .655), (-l * .2, .663), (-l * .54, .663)], -.194, .194, .003, .002)]
        out += [box("JOCKEY FOOTREST", "grit", (.26, .07, .025), (l * .08, s * .19, .16), .008) for s in (1, -1)]
    return F.turned(out, t=at)


def bench(at, w, mat="seat", foot="white", l=.52, back=True):
    out = [slab("BENCH BOX", foot, [(-l / 2, 0), (l / 2 - .06, 0), (l / 2, .40), (-l / 2, .40)], -w / 2, w / 2, .04, .05), slab("BENCH SEAT", mat, [(-l / 2, .40), (l / 2 + .02, .40), (l / 2 + .02, .49), (-l / 2, .51)], -w / 2 + .01, w / 2 - .01, .04, .035)]
    if back:
        out.append(slab("BENCH BACK", mat, [(-l / 2, .50), (-l / 2 + .11, .50), (-l / 2 + .03, .92), (-l / 2 - .06, .92)], -w / 2 + .01, w / 2 - .01, .04, .035))
    return F.turned(out, t=at)


def dash(A, B, w, screens=2, wheel_y=0.0, y=0.0):
    """What lies on a sloping desk between its lower edge ``A`` and its upper one ``B`` (x, z): screens in frames, gauges, switches, a compass, wheel and throttles."""
    a, b = E(A, float), E(B, float)
    u = (b - a) / np.linalg.norm(b - a)
    n = E([-u[1], u[0]]) if u[0] > 0 else E([u[1], -u[0]])
    turn = math.degrees(math.atan2(u[1], u[0]))
    L = np.linalg.norm(b - a)
    out = []

    def lay(name, mat, sx, sy, sz, along, across, r=.008):
        p = box(name, mat, (sx, sy, sz), (0, 0, 0), r)
        q = a + u * along + n * sz / 2
        return F.turned([p], y=-turn, t=(q[0], y + across, q[1]))[0]
    if light():
        return [lay("SCREEN", "screen", L * .5, w * .7, .02, L * .62, 0)]
    c = w / screens
    for k in range(screens):
        v = -w / 2 + c * (k + .5)
        g = min(.34, c * .86)
        out += [lay("SCREEN FRAME", "frame", g * .68, g, .035, L * .66, v, .012), lay("SCREEN", "screen", g * .58, g * .88, .039, L * .66, v, .002)]
    if close():
        for k in range(7):
            out.append(lay("SWITCH", ("steel", "red", "white")[k % 3], .016, .010, .022, L * .22, -w * .44 + k * .030 + (w * .60 if k > 3 else 0), .002))
        out += [lay("GAUGE", "white", .052, .052, .012, L * .20, w * v, .02) for v in (.30, -.02)]
    c0 = a + u * L * .16
    out += F.turned(_wheel(.17), y=-(90 - turn) * .75, t=(c0[0] + n[0] * .13, y + wheel_y, c0[1] + n[1] * .13))
    s = -1 if wheel_y >= 0 else 1
    q = a + u * L * .24
    out += [box("THROTTLE BOX", "black", (.13, .10, .07), (q[0], y + wheel_y + s * .27, q[1] + .05), .015)]
    out += [cyl("THROTTLE", "chrome", (q[0], y + wheel_y + s * .27 + d, q[1] + .07), (q[0] + .06, y + wheel_y + s * .27 + d, q[1] + .22), .009) for d in (-.022, .022)]
    out += [box("THROTTLE GRIP", "black", (.03, .036, .05), (q[0] + .062, y + wheel_y + s * .27 + d, q[1] + .23), .01) for d in (-.022, .022)]
    return out


def _wheel(r):
    a = np.linspace(0, 2 * math.pi, by(24, 14, 8), endpoint=False)
    out = [tube("STEERING WHEEL", "black", np.stack([0 * a, r * np.cos(a), r * np.sin(a)], 1), .016, by(8, 6, 4), closed=True), cyl("STEERING HUB", "steel", (-.02, 0, 0), (.13, 0, 0), .035)]
    return out + [tube("STEERING SPOKE", "steel", [(0, 0, 0), (0, r * math.cos(t), r * math.sin(t))], .008, 5) for t in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]


def screen(low, high, t=.008, frame="alu", r=.014, mat="clear", posts=()):
    """A bent wind screen between two lines (from port aft round the front to starboard aft), with a tube along its upper edge."""
    m = by(28, 16, 7)
    A, B = fair(low, m), fair(high, m)
    n = np.cross(np.gradient(A, axis=0), B - A)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    out = [K.sheet("WIND SCREEN", mat, A, B, t, n)]
    out.append(tube("SCREEN FRAME", frame, B, r, by(8, 6, 4)))
    if not light():
        out.append(tube("SCREEN FOOT", "frame", A, .012, by(6, 5, 4)))
        for q in posts:
            i = int(round(q * (m - 1)))
            out.append(tube("SCREEN POST", frame, [A[i], B[i]], r * .8, by(8, 6, 4)))
    return out


def roof(x0, x1, half, z, t=.07, arch=.09, mat="house", nose=.10, r=.03):
    """A thin arched hard top: its middle ``arch`` higher than its sides, its front edge drooping a little, rounded corners."""
    m, n = by(13, 9, 4), by(15, 9, 5)
    U = np.linspace(-1, 1, n)
    X = np.linspace(0, 1, m)
    L = x1 - x0

    def level(d, zz):
        c = .16 + d
        rows = []
        for u in X:
            x = x0 + d + (L - 2 * d) * u
            far = max(0.0, c - min(x - x0 - d, x1 - d - x))
            w = half - d - (c - math.sqrt(max(0, c * c - far * far)))
            y = w * U
            rows.append(np.stack([np.full(n, x), y, zz + arch * (1 - (y / half) ** 2) - nose * max(0, u - .6) ** 2 / .16], 1))
        return E(rows)
    a, b, c, d = level(.02, z), level(0, z + t * .35), level(0, z + t * .65), level(.03, z + t)
    # top and bottom as skins, the edge between them round
    edge = lambda G: np.concatenate([G[0, ::-1], G[1:-1, 0], G[-1], G[-2:0:-1, -1]])                   # noqa: E731
    R = np.concatenate([edge(q) for q in (a, b, c, d)])
    return [_out(grid("HARD TOP", mat, d, m, n, 50), (0, 0, 1)), _out(grid("HARD TOP UNDER", "ceiling", a, m, n, 50), (0, 0, -1)), F.outward(grid("HARD TOP EDGE", mat, R, 4, len(edge(a)), 70, wrap=True))]


def dome(at, r=.23, h=.24, mat="white"):
    """A closed radar: a flat drum with a soft edge on a foot."""
    q = np.linspace(0, math.pi / 2, by(6, 4, 2))
    prof = [(0, .02), (r * .90, .02), (r, .07), (r, h * .45)] + [(r * (.62 + .38 * math.cos(t)), h * (.45 + .55 * math.sin(t))) for t in q[1:]] + [(0, h)]
    return [F.outward(revolve("RADAR DOME", mat, prof, by(32, 18, 8), "z", 40)).moved(t=at), cyl("DOME FOOT", mat, at, E(at) + [0, 0, .04], r * .55)]


def whip(at, h=2.2, lean=0.0, side=0.0):
    a = E(at, float)
    P = a + np.linspace(0, 1, by(6, 4, 3))[:, None] ** 1 * [lean * h, side * h, h]
    P[:, 0] += lean * h * .25 * np.linspace(0, 1, len(P)) ** 3
    return [cyl("AERIAL FOOT", "black", a, a + [0, 0, .09], .022), tube("AERIAL", "white", P, np.linspace(.011, .005, len(P)), by(6, 4, 3))]


def bollard(at, h=.30, r=.045, mat="steel"):
    a = E(at, float)
    return [cyl("BOLLARD", mat, a, a + [0, 0, h], r), cyl("BOLLARD CAP", mat, a + [0, 0, h], a + [0, 0, h + .02], r * 1.25), cyl("BOLLARD BAR", mat, a + [0, -r * 2.6, h * .7], a + [0, r * 2.6, h * .7], r * .3)] \
        + ([box("BOLLARD FOOT", mat, (.22, .18, .012), a + [0, 0, .006], .003)] if not light() else [])


def strap_handle(hose, s, a, l=.34, mat="black", up=.055):
    """A webbing handle on the tube: two glued patches and the strap between them."""
    out = [hose.patch("HANDLE PATCH", "rubber", s + q - .06, s + q + .06, a - 13, a + 13) for q in (-l / 2, l / 2)]
    if light():
        return []
    q = np.linspace(-l / 2, l / 2, by(9, 5, 3))
    P, _n = hose.at(s + q, np.full(len(q), a), .006 + up * (1 - (2 * q / l) ** 4))
    t = hose.at(s, a)[1]
    U = np.cross(hose._of(hose.t, s), t)
    V = np.concatenate([[p - U * .02, p + U * .02, p + U * .02 + t * .005, p - U * .02 + t * .005] for p in P])
    return out + [F.outward(grid("HANDLE", mat, V, len(P), 4, 30, wrap=True, caps=True))]


def grab_line(hose, s0, s1, a, step=.62, sag=.05, mat="rope"):
    """A line laced through patches along the tube, hanging in bights."""
    n = max(2, int(round(abs(s1 - s0) / step)))
    S = np.linspace(s0, s1, n + 1)
    if light():
        return []
    q = by(6, 3, 2)
    way = []
    for i in range(n):
        u = np.linspace(0, 1, q + 1)[:-1]
        way.append(hose.at(S[i] + (S[i + 1] - S[i]) * u, a - math.degrees(sag / .25) * np.sin(math.pi * u), .014 + .012 * np.sin(math.pi * u))[0])
    way.append(hose.at(S[-1:], a, .014)[0])
    return [tube("GRAB LINE", mat, np.concatenate(way), .008, by(6, 4, 3))] + [hose.patch("LINE PATCH", "rubber", s - .045, s + .045, a - 10, a + 10) for s in S]


def crew(at, turn=0.0, pose="STANDING", look=0, height=1.78, helmet=True):
    return K.person(at, turn, pose, "OFFSHORE", height, look, helmet=helmet)


class Pose(dict):
    """Angles of a body's joints that ``boat_crew.figure`` can keep: it remembers its figures by what it was asked for."""
    def __hash__(self):
        return hash(tuple(sorted(self.items())))


#: how somebody sits astride a jockey seat, hands forward
ASTRIDE = Pose({"l_thigh": (70, 22, 0), "r_thigh": (70, 22, 0), "l_shin": 66, "r_shin": 66, "l_arm": (48, 6, 0), "r_arm": (48, 6, 0), "l_forearm": 38, "r_forearm": 38, "l_fingers": .6, "r_fingers": .6, "spine": (4, 0, 0), "head": (0, 0, 0)})


# --------------------------------------------------------------------------------------------- the hull of a rubber boat
class Tubed(Lined):
    """A V hull with a tube round it: ``length`` and ``beam`` are over the tubes, everything across her grows alike."""
    over = (0.0, 0.0)

    def __init__(self, plan, length, beam, depth, draught, wide, over):
        k, L = beam / wide, length - over[0] - over[1]
        # ``Lined`` takes what she is shorter out of her middle fifth: more than she has there, and her lines fold over one another. A much shorter one is drawn smaller first.
        q = min(1.0, L / (.93 * plan.size[0]))
        self.q = 1.0
        if q < 1:
            plan = replace(plan, lines=tuple(replace(n, pts=tuple((x * q, y, z) for x, y, z in n.pts)) for n in plan.lines), main=tuple(x * q for x in plan.main),
                           spots={n: tuple((x * q, *r) for x, *r in w) for n, w in (plan.spots or {}).items()})
        super().__init__(plan, L, plan.size[1] * k, depth, draught)
        self.q = q
        self.k, self.family, self.out, self.whole = k, "tube", over, beam

    def X(self, x) -> float:
        return self.plan.moved(x * self.q, self.length)

    def areas(self) -> tuple:
        a, b = (self.plan.moved(x, self.length) for x in self.plan.main)
        return (Area("main", a, b, self.Z(self.plan.floor), min(self.edge(x) for x in np.linspace(a + .01, b - .01, 7))),)

    def side_wall(self, x):
        """Half the cockpit's breadth at x."""
        return max(.05, self.edge(x) - .13 * self.k)

    def well(self, M, a, b, z, half=None, n=11):
        """Her body with a well from ``a`` to ``b`` cut out of it down to ``z``, as wide as she is there, but never through her side."""
        x = np.linspace(a, b, n)
        y = E([max(.04, min(self.side_wall(q) if half is None else half, self.side(max(q, self.stern + .01), z) - .05)) for q in x])
        return M - H.prism(np.concatenate([np.column_stack([x, y]), np.column_stack([x, -y])[::-1]]), z, 4)

    def spots(self, what, n) -> tuple:
        q, self.q = self.q, 1.0                                       # (the plan's own places are drawn smaller already)
        got = super().spots(what, n)
        self.q = q
        return tuple((x, 0.0, z, r, top) for x, _y, z, r, top in got[:1]) if what == "jet" and n == 1 else got

    def ring(self, P, n):
        """The tube's middle: a smooth line through ``P`` as drawn (one side, from the stern to the bow's middle)."""
        Q = [(self.X(x), y * self.k, self.top(min(self.X(x), self.bow)) + (z - self.top0(min(x * self.q, self.plan.ends[1]))) * self.k) for x, y, z in P]
        return fair([*Q, *[(x, -y, z) for x, y, z in Q[-2::-1]]], n)


STERN, BOW, FLOOR, WIDE = -4.15, 4.40, .16, 3.0
OVER = (.40, .15)
LINES = (
    H.Line(((STERN, .0, -.50), (-1.5, .0, -.50), (1.0, .0, -.47), (2.5, .0, -.32), (3.5, .0, -.02), (4.05, .0, .32), (4.34, .0, .66)), 0, 4),
    H.Line(((STERN, .98, -.09), (-1.5, 1.00, -.08), (1.0, .93, .0), (2.5, .67, .18), (3.5, .33, .40), (4.05, .12, .58), (4.36, .0, .72)), 0, 1),
    H.Line(((STERN, 1.04, -.08), (-1.5, 1.06, -.07), (1.0, .99, .01), (2.5, .73, .19), (3.5, .39, .41), (4.05, .16, .59), (4.37, .0, .73)), 0, 2),
    H.Line(((STERN, 1.10, .42), (-1.5, 1.12, .42), (1.0, 1.06, .45), (2.5, .84, .57), (3.5, .52, .71), (4.05, .28, .80), (BOW, .0, .86))),
)
RING = ((-4.28, 1.225, .46), (-2.4, 1.235, .46), (-.4, 1.232, .475), (1.2, 1.17, .53), (2.4, 1.02, .635), (3.2, .82, .74), (3.8, .57, .835), (4.16, .27, .895), (4.27, 0, .91))
WELL = (-3.45, 2.75)


def _cut(f, M):
    X, (a, b) = f.X, WELL
    return f.well(f.well(M, X(a), X(b), f.Z(FLOOR), n=15), X(b) - .02, X(3.72), f.Z(.47))


PLAN = Plan(LINES, .42, cut=_cut, fine=(20, 48), main=(-3.40, 2.70), floor=FLOOR, spots={"engine": ((STERN + .02, .36, .52, .95, .42), (STERN + .02, -.36, .52, .95, .42)), "jet": ((STERN, .42, -.16, .15, .1), (STERN, -.42, -.16, .15, .1))})
TUBES = {"black": ("rubber", "tube", "console"), "grey": ("lining", "tube", "rubber"), "own": ("tube", "white", "lining"), "orange": ("orange", "lining", "rubber"), "white": ("white", "tube", "crate")}
TUBE = pick("tube", "Colour of the tube", (("black", "Black, the hull in her colour"), ("grey", "Grey, the hull in her colour"), ("own", "Her colour, a white hull"), ("orange", "Orange, a grey hull"), ("white", "White, the hull in her colour")), "Hull")


def skin(f, M, paint, inner="lining", deck="grit", low="railing", rim=None):
    """Her body in its colours: ``low`` under the chine, ``paint`` above it, the cockpit's sides and floor in their own, ``rim`` = what lies level at her deck's height."""
    chine, z0 = f._yz[-2], f.deck(0)

    def sort(c, n):
        k = np.full(len(c), paint, object)
        k[(c[:, 2] < np.interp(c[:, 0], f._x, chine[1]) + .004) & (n[:, 2] < .1)] = low
        up = (n[:, 2] > .7) & (c[:, 2] > z0 - .05)
        k[up] = deck
        if rim is not None:
            k[up & (c[:, 2] > z0 + .1)] = rim
        k[(np.abs(n[:, 2]) < .05) & (n[:, 1] * np.sign(c[:, 1]) < .03) & (c[:, 2] > z0 - .02) & (c[:, 0] > f.stern + .02)] = inner
        return k
    return H.faces(M, "HULL", sort, 26)


def spray_rails(f, x0, x1, shares=(.36, .70), mat="railing", w=.05, h=.035):
    """The strakes under her that throw the water down: at shares of the way from the keel to the chine."""
    if light():
        return []
    out = []
    for q in shares:
        x = np.linspace(x0, f.X(x1) if x1 < 90 else f.bow, by(26, 18, 5))
        ych = np.interp(x, f._x, f._yz[1, 0]) * q
        z = E([f.under(a, y) for a, y in zip(x, ych)])
        for s in (1, -1):
            taper = np.minimum(1, (x[-1] - x) / .7 + .05)[:, None]
            P = np.stack([x, s * ych, z], 1)
            V = np.stack([P + [0, -s * .010, .012], P + E([0, s * w, 0]) * taper + [0, 0, .010], P + E([0, s * w, -.004]) * taper, P + E([0, s * .01, -h]) * taper], 1)
            V[:, 1, 2] = E([f.under(a, abs(y)) for a, y in V[:, 1, :2]]) + .012
            V[:, 2, 2] = V[:, 1, 2] - .012 - h * .5 * taper[:, 0]
            out.append(F.outward(grid("SPRAY RAIL", mat, V, len(x), 4, 30, wrap=True, caps=True)))
    return [kit.join(out)]


def rubber(f, P, r, mats, ends=(.62, .13), rows=None, strakes=(-14,), panel=(.30, .56), seams=5):
    """The tube with all that is glued on it. ``P`` = its line as drawn, ``r`` its radius, ``ends`` = (length, last radius) of its cones."""
    tone, _hull, other = mats
    m = by(64, 34, 14)
    line = f.ring(P, 241)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    L = s[-1]
    # stations closer at the cones and round the bow
    c = min(1.5 * f.k, .3 * L)
    S = np.unique(np.r_[np.linspace(0, ends[0], by(8, 5, 3)), np.linspace(ends[0], L / 2 - c, m // 2), np.linspace(L / 2 - c, L / 2 + c, by(61, 33, 11)), np.linspace(L / 2 + c, L - ends[0], m // 2), np.linspace(L - ends[0], L, by(8, 5, 3))])
    e = np.minimum(S, L - S) / ends[0]
    R = np.where(e < 1, ends[1] + (r - ends[1]) * (1 - (1 - np.clip(e, 0, 1)) ** 2.0), r)
    h = Hose(np.stack([np.interp(S, s, line[:, k]) for k in range(3)], 1), R)
    n = by(36, 20, 9)
    out = [_round(h, "TUBE", tone, n)]
    a, b = ends[0] + .12, h.L - ends[0] - .12
    sec = lambda w, d: [(-.01, -w / 2), (d * .55, -w / 2), (d, -w * .30), (d * .80, 0), (d, w * .30), (d * .55, w / 2), (-.01, w / 2)]                         # noqa: E731
    for q in strakes:
        out.append(h.ribbon("RUBBING STRAKE", "rubber", a, b, q, sec(.13 * r / .27, .036) if not light() else [(-.01, -.06), (.034, -.05), (.034, .05), (-.01, .06)]))
        if not light():
            out.append(h.ribbon("STRAKE LINE", "reflex", a + .05, b - .05, q, [(.028, -.009), (.0325, -.007), (.0325, .007), (.028, .009)]))
    if light():
        return h, out
    # chambers: where one ends a band goes round it
    for q in np.linspace(a + .1, b - .1, 2 * seams + 1):
        out.append(h.skin("TUBE SEAM", tone, q - .024, q + .024, 3, n, .0035))
    for q in (ends[0] + .03, h.L - ends[0] - .03):
        out.append(h.skin("TUBE SEAM", other, q - .03, q + .03, 3, n, .004))
    # wearing patches where one steps over and where ropes chafe
    for s0, s1 in (panel,):
        half = h.L / 2
        for g in (0, 1):
            u0, u1 = (half * s0, half * s1) if not g else (h.L - half * s1, h.L - half * s0)
            out.append(h.patch("WEAR PATCH", other, u0, u1, 28, 128, .004))
            if close():
                for d in np.linspace(u0 + .06, u1 - .06, int((u1 - u0) / .11)):
                    out.append(h.patch("WEAR RIB", other, d - .012, d + .012, 34, 122, .0085, 2, 9))
    out.append(h.patch("BOW PATCH", other, h.L / 2 - .62, h.L / 2 + .62, 18, 118, .0042))
    if close():
        for q in np.linspace(a + .5, b - .5, 2 * seams):                                                # valves
            p, nn = h.at(q, 140, 0)
            out.append(cyl("VALVE", "black", p, p + nn * .012, .028))
    return h, out


def _round(h, name, mat, n):
    """The whole tube with its ends closed by small domes."""
    rows, k = [], by(3, 2, 1)
    A = np.linspace(0, 360, n, endpoint=False)
    for end, way in ((0, -1), (-1, 1)):
        c, t, r = h.P[end], h.t[end] * way, h.r[end]
        q = [(r * math.cos(a), r * .55 * math.sin(a)) for a in np.linspace(0, math.pi / 2, k + 2)[1:-1]] + [(.001, r * .55)]
        ring = [c + t * d + (h.o[end][None] * np.cos(np.radians(A))[:, None] + h.u[end][None] * np.sin(np.radians(A))[:, None]) * rr for rr, d in q]
        rows.append(ring[::-1] if end == 0 else ring)
    V = h.at(h.s[:, None], A[None, :])[0]
    V = np.concatenate([E(rows[0]), V, E(rows[1])])
    return F.outward(grid(name, mat, V, len(V), n, 62, wrap=True, caps=True))


def cockpit(f, t, parts, step=2.75, rails=True, tow=True):
    """What every open rubber boat has fixed inside: hatches, lashing rails, a bow locker, bollards, hand rails, cleats, a boarding ladder."""
    z, X, k = f.deck(0), f.X, f.k
    if light():
        return
    y = lambda x: f.side_wall(X(x))                                                                     # noqa: E731
    parts += [box("HATCH RIM", "alu", (.62, .50, .008), (X(2.05), 0, z + .004), .003), box("HATCH", "grit", (.56, .44, .012), (X(2.05), 0, z + .008), .003)]
    parts += [box("HATCH RIM", "alu", (.90, 1.10 * k, .008), (X(-2.72), 0, z + .004), .003), box("HATCH", "grit", (.84, 1.04 * k, .012), (X(-2.72), 0, z + .008), .003)]
    if rails:
        for s in (1, -1):
            n = by(8, 1, 1)
            x = np.linspace(X(-3.2), X(1.6), n + 1)
            parts += [box("LASHING RAIL", "alu", (b - a, .045, .012), ((a + b) / 2, s * .74 * k, z + .006), .002) for a, b in zip(x[:-1], x[1:])]
    zb = f.Z(.47)
    parts += [slab("BOW LOCKER", "house", [(X(step) - .02, z), (X(step) + .03, z), (X(step) + .03, zb + .004), (X(step) - .02, zb + .004)], -y(step) * .98, y(step) * .98, .01, .01), box("LOCKER LID", "house", (.02, .52, .22), (X(step) - .026, 0, (z + zb) / 2), .01),
              box("LOCKER LATCH", "steel", (.014, .06, .03), (X(step) - .04, 0, (z + zb) / 2 + .06), .004), box("HATCH", "grit", (.50, .40, .014), (X(3.12), 0, zb + .007), .004)]
    parts += bollard((X(3.52), 0, zb), .26, .04)
    for s in (1, -1):
        parts += F.cleat((X(-3.78), s * .80 * k, f.Z(.42) + .004))
        P = [(X(-1.0), s * (y(-1.0) - .02), f.top(X(-1.0)) + .02)] + [(X(q), s * (y(q) - .03), f.top(X(q)) + .15) for q in (-.9, .2, 1.3, 2.2)] + [(X(2.3), s * (y(2.3) - .02), f.top(X(2.3)) + .02)]
        parts.append(tube("HAND RAIL", "rail", F._soft(P, .10), .016, by(8, 6, 4)))
        for q in (-.3, .8, 1.7):
            parts.append(cyl("RAIL POST", "rail", (X(q), s * (y(q) - .03), f.top(X(q)) + .15), (X(q), s * (y(q) - .015), f.top(X(q)) - .06), .011))
        # lifting eyes, scuppers
        for q in (-3.62, 2.55):
            a = E([X(q), s * (y(max(q, WELL[0] + .05)) - .10), f.Z(.42) if q < 0 else zb])
            parts += [cyl("LIFTING EYE", "steel", a + [-.012, 0, .055], a + [.012, 0, .055], .038), box("LIFTING EYE", "steel", (.10, .07, .01), a + [0, 0, .005], .002)]
    # an anchor on the bow deck, a paddle under the hand rail, a boat hook
    parts += F.anchor((X(2.95), .34 * k, zb + .012), 180, .8)
    x = np.linspace(X(-1.0), X(.9), 8)
    for s, d in ((1, .05), (-1, .05)):
        parts.append(tube("PADDLE", "orange" if s > 0 else "alu", [(q, s * (y(a) - d), z + .30) for q, a in zip(x, np.linspace(-1.0, .9, 8))], .015, 6))
    parts.append(slab("PADDLE", "orange", [(X(.9), z + .22), (X(.9) + .42, z + .20), (X(.9) + .46, z + .30), (X(.9) + .42, z + .40), (X(.9), z + .38)], y(1.1) - .07, y(1.1) - .05, .008, .03))
    q = f.stern - .004
    parts += [cyl("DRAIN", "steel", (q + .01, s * a * k, z - .05), (q - .016, s * a * k, z - .05), .030) for a in (.66, .80) for s in (1, -1)]
    if tow:
        a = E([X(-3.62), 0, f.Z(.42)])
        parts += [pipe("TOWING POST", "alu", [a + [-.02, -.17, 0], a + [0, -.17, .56], a + [0, .17, .56], a + [-.02, .17, 0]], .030, soft=.09), *[cyl("TOWING STAY", "alu", a + [0, s * .17, .42], a + [.30, s * .17, -.24], .020) for s in (1, -1)],
                  cyl("TOWING BITT", "steel", a + [-.03, 0, .56], a + [-.14, 0, .56], .035)]
    parts += [box("STERN PAD", "grit", (.42, .46, .006), (X(-3.86), s * .55 * k, f.Z(.42) + .003), .002) for s in (1, -1)]


# --------------------------------------------------------------------------------------------- the RIB
def _form(v):
    return Tubed(PLAN, v.length, v.beam, v.depth, v.draught, WIDE, OVER)


def _rib(v):
    f = form(v)
    t = E((0, 0, 0))
    M = f.solid((v.pick(72, 40, 14), v.pick(160, 80, 24)))
    V, T = H.arrays(M)
    mats = TUBES[v.tube]
    parts, moves = skin(f, M, mats[1]), {}
    r = .268 * f.k
    h, got = rubber(f, RING, r, mats)
    parts += got + spray_rails(f, f.stern + .02, 3.3)
    cockpit(f, t, parts)
    if not light():
        half = h.L / 2
        for g in (0, 1):
            m = lambda q: q if not g else h.L - q                                                       # noqa: E731
            for q in (.24, .62, .76):
                parts += strap_handle(h, m(half * q), 96)
            a, b = sorted((m(half * .24), m(half * .93)))
            parts += grab_line(h, a, b, 150)
            parts += K.letters(v.name, .15 * f.k, h.place(m(half * .70), 22, -1), mat="mark", off=.012)
        parts += people(v, f)
        # a mooring rope over the bow and one in the cockpit
        parts += K.coil((f.X(2.35), -.42 * f.k, f.deck(0)), .19, 4, .020, seed=3)
    return Model(parts, (V, T), [], moves, [])


def people(v, f):
    """Somebody at the bow with the rope, one aft: only where nothing else stands."""
    if v.people == "none":
        return []
    z, out = f.deck(0), []
    todo = [((f.X(2.0), .30 * f.k), 165, "STANDING", 2), ((f.X(-2.45), -.40 * f.k), 20, "POINTING", 4)]
    for (x, y), turn, pose, look in todo:
        if any(b[0] < x + .32 and b[1] > x - .32 and b[2] < y + .3 and b[3] > y - .3 for b in v.busy):
            continue
        out += crew((x, y, z), turn, pose, look)
    return out


def _rib_extent(v):
    f = form(v)
    return f.stern - OVER[0] - .05, f.bow + OVER[1] + .02, f.whole / 2 + .02, f.top(f.bow) + .55, f.draught + .02


def _rib_far(v):
    f = form(v)
    c = TUBES[v.tube][0]
    P = f.ring(RING, 13)
    h = Hose(P, .268 * f.k)
    A = np.linspace(0, 360, 5, endpoint=False)
    return [F.outward(grid("TUBE", c, h.at(h.s[:, None], A[None, :])[0], 13, 5, 60, wrap=True, caps=True))]


# --------------------------------------------------------------------------------------------- her console
def _long(v):
    """How far the console with its seats reaches: (aft, fore) from its own zero, the desk's aft edge at x = 0."""
    return -.34 - 1.00 * v.seats - .10, 1.32


CONSOLE = [(.10, 0), (.86, 0), (.74, .82), (.60, 1.10), (.30, 1.17), (.02, .92), (.06, .74), (.16, .62)]


def _console(v):
    d = -(_long(v)[0] + _long(v)[1]) / 2
    parts, moves, lamps = [], {}, []
    w = .52
    parts += [slab("CONSOLE BODY", "house", CONSOLE, -w, w, .06, .06), slab("CONSOLE DESK", "console", [(.045, .93), (.305, 1.155), (.315, 1.175), (.02, .935)], -w + .05, w - .05, .004, .004)]
    parts += dash((.03, .945), (.30, 1.18), .92, 2, .22)
    # in front: a box with a cushion one sits on, looking forward
    parts += [slab("CONSOLE SEAT", "house", [(.78, 0), (1.26, 0), (1.30, .38), (.80, .38)], -.44, .44, .05, .06), slab("CONSOLE CUSHION", "seat", [(.80, .38), (1.31, .38), (1.31, .47), (.80, .49)], -.42, .42, .04, .04),
              slab("CONSOLE CUSHION", "seat", [(.80, .52), (.86, .52), (.775, .88), (.73, .88)], -.36, .36, .028, .028)]
    lo = [(.12, .50, 1.05), (.42, .485, 1.15), (.60, .36, 1.115), (.655, 0, 1.10), (.60, -.36, 1.115), (.42, -.485, 1.15), (.12, -.50, 1.05)]
    hi = [(.03, .46, 1.40), (.22, .45, 1.62), (.36, .34, 1.70), (.41, 0, 1.72), (.36, -.34, 1.70), (.22, -.45, 1.62), (.03, -.46, 1.40)]
    parts += screen(lo, hi)
    if not light():
        parts += [pipe("CONSOLE RAIL", "rail", [(.10, s * (w + .005), .55), (.10, s * (w + .05), .62), (.42, s * (w + .05), .86), (.70, s * (w + .05), .80), (.70, s * (w + .005), .74)], .014, soft=.05) for s in (1, -1)]
        parts += [box("CONSOLE DOOR", "house", (.36, .012, .46), (.46, w + .005, .36), .02), box("CONSOLE LATCH", "black", (.04, .016, .07), (.32, w + .012, .38), .006)]
        W = K.face((.78, -w, .1), (-1, 0, 0), (0, 0, 1), .6, .6)
        parts += K.extinguisher(W, .28, .30) if close() else []
    for k in range(int(v.seats)):
        for y in (.31, -.31):
            parts += jockey((-.40 - 1.00 * k, y, 0), foot="house")
    if v.people != "none" and not light():
        spots = [(0, .31), (0, -.31), (1, .31), (1, -.31), (2, .31), (3, -.31)][:min(2 * int(v.seats), 4)]
        for i, (k, y) in enumerate(spots):
            parts += crew((-.44 - 1.00 * k, y, -.085), 0, ASTRIDE, i + 1, 1.74 + .03 * i, helmet=True)
    if v.cover == "top":
        _top(parts, lamps, moves, w)
    else:
        for s, n in ((1, "L"), (-1, "R")):
            lamps.append(F.nav(parts, "side." + n, "side_red" if s > 0 else "side_green", (.26, s * .47, 1.70), d=.055, h=.065))
    return shifted(Model(parts, (), lamps, moves, [((.45, s * (w + .02), .42), (0, s, 0), .44, .22) for s in (-1,)]), (d, 0, 0))


def _top(parts, lamps, moves, w):
    """A hard top on four raked legs, with everything that looks and sends on it."""
    z = 2.12
    for s in (1, -1):
        parts += [pipe("TOP LEG", "alu", [(.80, s * (w + .05), 0), (.60, s * (w + .06), 1.05), (.24, s * (w + .05), z)], .024, soft=.30), pipe("TOP LEG", "alu", [(-.04, s * (w + .07), 0), (-.10, s * (w + .07), 1.0), (-.42, s * (w + .05), z)], .024, soft=.30),
                  pipe("TOP BRACE", "alu", [(.67, s * (w + .055), .70), (-.075, s * (w + .07), .92)], .016), pipe("TOP BRACE", "alu", [(.46, s * (w + .06), 1.46), (-.20, s * (w + .066), 1.46)], .016), pipe("TOP RAIL", "alu", [(-.95, s * (w + .03), z + .005), (.62, s * (w + .03), z + .005)], .020)]
        parts += [box("LEG FOOT", "alu", (.12, .10, .012), (x, s * y, .006), .003) for x, y in ((.80, w + .05), (-.04, w + .07))]
    parts += [pipe("TOP BRACE", "alu", [(x, -w - .04, z), (x, w + .04, z)], .018) for x in (.40, -.62)]
    parts += roof(-1.12, .78, .74, z + .01, .075, .075, nose=.05)
    t = z + .165
    parts += [pipe("RADAR ARCH", "alu", [(-.55, -.42, t - .05), (-.60, -.38, t + .22), (-.60, .38, t + .22), (-.55, .42, t - .05)], .022, soft=.10), box("RADAR SHELF", "alu", (.36, .40, .014), (-.58, 0, t + .245), .004)]
    parts += dome((-.58, 0, t + .25), .235, .235)
    parts += [pipe("MAST", "alu", [(-.80, 0, t - .03), (-.86, 0, t + .82)], .018), pipe("MAST BAR", "alu", [(-.85, -.17, t + .66), (-.85, .17, t + .66)], .012)]
    lamps.append(F.nav(parts, "around", "round_white", (-.86, 0, t + .84), function="mast", d=.065, h=.085))
    parts += whip((-.98, .60, z + .08), 2.3, -.16) + whip((-.98, -.60, z + .08), 1.7, -.16)
    parts += F.horn((.42, .30, t - .02)) + K.mushroom((-.20, -.42, t - .03), .045, .10) + K.mushroom((-.05, .40, t - .03), .045, .07)
    for k, y in enumerate((.52, -.52)):
        lamps.append(K.flood(parts, f"flood.fore{k + 1}", (.80, y, z + .085), (1, 0, -.35), .17, .10))
        lamps.append(K.flood(parts, f"flood.aft{k + 1}", (-1.13, y * .8, z + .085), (-1, 0, -.55), .15, .10))
    p, mv = F.search(parts, "search", (.38, -.22, t - .02), .075)
    lamps.append(p)
    moves.update(mv)
    for s, n in ((1, "L"), (-1, "R")):
        lamps.append(F.nav(parts, "side." + n, "side_red" if s > 0 else "side_green", (.30, s * .755, z + .06), d=.055, h=.07))


def _console_rooms(v):
    a, b = _long(v)
    d = -(a + b) / 2
    top = v.cover == "top"
    out = [(a + d, d + .1, -.68, .68, 0, 1.70), (d, b + d, -.68, .68, 0, 1.80)]
    return tuple(out + ([(d - 1.20, d + .92, -.80, .80, 1.95, 2.45), (d - 1.45, d + .5, -.72, .72, 2.45, 5.20)] if top else []))


# --------------------------------------------------------------------------------------------- the arch over her stern
def _arch(v):
    """A leaning arch over the seats aft: radar, lamps, aerials."""
    parts, moves, lamps = [], {}, []
    y, z = v.wide / 2, 1.92
    parts += [pipe("ARCH", "alu", [(.28, -y, .02), (.02, -y + .05, z - .30), (-.10, -y + .26, z), (-.10, y - .26, z), (.02, y - .05, z - .30), (.28, y, .02)], .034, soft=.24)]
    parts += [pipe("ARCH", "alu", [(-.42, -y, .02), (.05, -y + .045, z - .44)], .026, soft=0), pipe("ARCH", "alu", [(-.42, y, .02), (.05, y - .045, z - .44)], .026, soft=0), pipe("ARCH BAR", "alu", [(-.02, -y + .06, z - .52), (-.02, y - .06, z - .52)], .022)]
    parts += [box("ARCH FOOT", "alu", (.14, .10, .014), (x, s * y, .007), .003) for x in (.28, -.42) for s in (1, -1)]
    parts += [box("RADAR SHELF", "alu", (.40, .44, .016), (-.12, 0, z + .042), .004), box("RADAR SHELF", "alu", (.30, .05, .06), (-.12, 0, z + .01), .004)] + dome((-.12, 0, z + .05), .235, .235)
    parts += [pipe("MAST", "alu", [(-.24, 0, z + .04), (-.32, 0, z + .70)], .016)]
    lamps.append(F.nav(parts, "around", "round_white", (-.32, 0, z + .72), function="mast", d=.065, h=.085))
    parts += whip((-.10, y - .30, z + .03), 2.1, -.16) + whip((-.10, -y + .30, z + .03), 1.6, -.16)
    for k, q in enumerate((y - .42, -y + .42)):
        lamps.append(K.flood(parts, f"flood.aft{k + 1}", (-.16, q, z + .10), (-1, 0, -.6), .16, .10))
    lamps.append(K.flood(parts, "flood.fore", (-.04, y - .55, z + .10), (1, 0, -.4), .16, .10))
    if not light():
        parts += F.lifebuoy((.02, 0, z - .62), (1, 0, .12), .27)
    return Model(parts, (), lamps, moves)


# --------------------------------------------------------------------------------------------- engines and jets
def outboard(at, node, k=1.0, mat="engine", band="lining"):
    """A big four-stroke on its bracket: the cowl's soft shape, a lighter band round its foot, the leg, plate, skeg and propeller. It steers, its propeller turns."""
    a = E(at, float)
    c = a + [-.36 * k, 0, 0]
    # the cowl from rings: (height, aft, fore, half breadth, corner)
    R = [(-.02, -.30, .27, .165, .08), (.05, -.345, .30, .205, .09), (.14, -.36, .315, .225, .10), (.34, -.385, .325, .238, .11), (.52, -.40, .31, .236, .12), (.64, -.405, .27, .220, .12), (.72, -.395, .20, .188, .11), (.765, -.36, .10, .130, .10), (.775, -.32, .02, .08, .06)]
    if light():
        R = R[1::2]
    seg = by(6, 4, 1)
    rows = []
    for z, x0, x1, y, r in R:
        q = soft([(x0, -y * .82), (x1 - .06, -y), (x1, -y * .55), (x1, y * .55), (x1 - .06, y), (x0, y * .82)], min(r, .8 * y), seg)
        rows.append(np.column_stack([E(q) * k, np.full(len(q), z * k)]))
    n = len(rows[0])
    parts = [F.outward(grid("ENGINE COWL", mat, np.concatenate(rows), len(rows), n, 48, wrap=True, caps=True))]
    if not light():
        q = [np.column_stack([E(soft([(x0 - .004, -y * .82 - .004), (x1 - .056, -y - .004), (x1 + .004, -y * .55), (x1 + .004, y * .55), (x1 - .056, y + .004), (x0 - .004, y * .82 + .004)], r, seg)) * k, np.full(n, z * k)]) for z, x0, x1, y, r in
             ((.105, -.355, .310, .216, .096), (.150, -.361, .3155, .226, .10))]
        parts.append(F.outward(grid("ENGINE BAND", band, np.concatenate(q), 2, n, 50, wrap=True)))
        parts.append(slab("ENGINE VENT", "black", [(-.41 * k, .56 * k), (-.36 * k, .56 * k), (-.33 * k, .69 * k), (-.39 * k, .69 * k)], -.13 * k, .13 * k, .01, .01))
    parts += [slab("ENGINE LEG", mat, [(-.24 * k, .0), (.16 * k, .0), (.10 * k, -.30 * k), (.10 * k, -.62 * k), (-.20 * k, -.62 * k), (-.20 * k, -.30 * k)], -.075 * k, .075 * k, .05 * k, .05 * k),
              slab("ENGINE PLATE", mat, [(-.46 * k, -.62 * k), (.16 * k, -.62 * k), (.16 * k, -.605 * k), (-.46 * k, -.605 * k)], -.13 * k, .13 * k, .007, .004), slab("ENGINE FOOT", mat, [(-.20 * k, -.60 * k), (.13 * k, -.60 * k), (.10 * k, -.90 * k), (-.18 * k, -.90 * k)], -.045 * k, .045 * k, .04 * k, .03 * k),
              slab("ENGINE SKEG", mat, [(-.16 * k, -.88 * k), (.09 * k, -.88 * k), (-.02 * k, -1.11 * k), (-.13 * k, -1.11 * k)], -.010 * k, .010 * k, .008 * k, .02 * k),
              F.outward(revolve("ENGINE BULLET", mat, [(0, .30), (.045, .24), (.068, .10), (.068, -.16), (.058, -.24), (0, -.24)], by(18, 12, 6), "x", 40)).moved(np.eye(3) * k, (-.02 * k, 0, -.84 * k))]
    pr, _m = F.propeller((-.32 * k, 0, -.84 * k), .19 * k, 3, node + "_prop", "steel")
    fix = [slab("ENGINE BRACKET", "black", [(-.06, -.42 * k), (.02, -.42 * k), (.02, .10 * k), (-.16 * k, .10 * k), (-.18 * k, -.10 * k)], -.12 * k, .12 * k, .02, .02), cyl("ENGINE SWIVEL", "black", (-.16 * k, 0, -.34 * k), (-.16 * k, 0, .06 * k), .055 * k), cyl("ENGINE RAM", "chrome", (-.10 * k, -.22 * k, .02 * k), (-.10 * k, .22 * k, .02 * k), .022 * k)]
    fix = F.turned(fix, t=a)
    if not light():
        fix += [tube("ENGINE CABLES", "black", fair([a + [.02, s * .03, .06], a + [.16, s * .10, .14], a + [.34, s * .16, -.02]], 8), .020, 6) for s in (1, -1)]
    return fix + F.turned(parts, t=c, node=node) + F.turned(pr, t=c), {node: Move(tuple(c + E([.20 * k, 0, 0])), (0, 0, 1), "turn", -30, 30, title="Engine"),
                                                                    node + "_prop": Move(tuple(c + E([-.32 * k, 0, -.84 * k])), (1, 0, 0), on=node, free=True, title="Propeller")}


def _outboards(v):
    parts, moves = [], {}
    for n, (x, y, z, _r, _t) in zip(["m"] if len(v.spots) == 1 else ["p", "s"] if len(v.spots) == 2 else ["p", "m", "s"], v.spots):
        got, mv = outboard((x, y, z), "engine_" + n)
        parts += got
        moves.update(mv)
    return Model(parts, moves=moves)


def _jets(v):
    parts, moves = [], {}
    for n, (x, y, z, r, _t) in zip(["m"] if len(v.spots) == 1 else ["p", "s"], v.spots):
        got, mv = F.jet((x, y, z), r, "jet_" + n, .52)
        parts += got
        moves.update(mv)
    return Model(parts, moves=moves)


# --------------------------------------------------------------------------------------------- the fast rescue boat
R_WIDE, R_OVER, R_FLOOR, R_AFT, R_WELL, R_NOSE = 2.7, (.10, .17), .20, .54, (-2.42, 1.02), 3.0
R_LINES = (
    H.Line(((-3.48, .0, -.50), (-1.2, .0, -.51), (.8, .0, -.48), (2.0, .0, -.32), (2.8, .0, .0), (3.22, .0, .38), (3.38, .0, .74)), 0, 4),
    H.Line(((-3.48, .96, -.10), (-1.2, .99, -.08), (.8, .93, .0), (2.0, .70, .19), (2.8, .39, .44), (3.22, .17, .64), (3.40, .0, .80)), 0, 1),
    H.Line(((-3.48, 1.02, -.09), (-1.2, 1.05, -.07), (.8, .99, .01), (2.0, .76, .20), (2.8, .45, .45), (3.22, .22, .65), (3.41, .0, .81)), 0, 2),
    H.Line(((-3.48, 1.14, .72), (-1.2, 1.19, .72), (.8, 1.16, .76), (2.0, 1.00, .85), (2.8, .74, .94), (3.22, .46, .99), (3.46, .0, 1.02))),
)
R_RING = ((-3.50, 1.17, .62), (-1.2, 1.215, .62), (.8, 1.185, .66), (2.0, 1.03, .75), (2.8, .77, .84), (3.24, .46, .895), (3.42, .20, .915), (3.47, 0, .92))


def _cut_rescue(f, M):
    """The cockpit, and the engine's box aft of it, open to the stern."""
    X, (a, b) = f.X, R_WELL
    return f.well(f.well(M, X(a), X(b), f.Z(R_FLOOR)), f.stern - 1, X(a) + .02, f.Z(R_AFT))


R_PLAN = Plan(R_LINES, .74, cut=_cut_rescue, fine=(20, 44), main=(-2.36, .98), floor=R_FLOOR, spots={"engine": ((-3.46, .36, .64, .95, .54), (-3.46, -.36, .64, .95, .54)), "jet": ((-3.48, .40, -.15, .15, .1), (-3.48, -.40, -.15, .15, .1))})
COLLARS = {"black": "rubber", "orange": "orange", "grey": "lining"}


class Rescue(Tubed):
    """The same with a second deck aft, over the engine."""
    def areas(self) -> tuple:
        a, b = self.stern + .06, self.X(R_WELL[0]) - .04
        return (*super().areas(), Area("aft", a, b, self.Z(R_AFT), self.side_wall(a)))

    def deck(self, x) -> float:
        return self.Z(R_AFT if x < self.X(R_WELL[0]) else R_FLOOR)


def _rescue_form(v):
    return Rescue(R_PLAN, v.length, v.beam, v.depth, v.draught, R_WIDE, R_OVER)


def arched(f, x0, x1, rise, mat="tube", foot=None, sharp=3.2):
    """A closed foredeck from ``x0`` to ``x1``: arched over, ``rise`` high aft and falling to the bow; its aft end a wall down to ``foot``. -> (parts, its height at (x, y))"""
    m, n = by(20, 13, 5), by(19, 11, 5)
    rows = []
    for u in np.linspace(0, 1, m):
        x = x0 + (x1 - x0) * u
        half = f.side_wall(x) + .02
        t = np.linspace(-1, 1, n)
        up = rise * (1 - np.abs(t) ** sharp) * (1 - u ** 2.2)
        rows.append(np.stack([np.full(n, x), half * t, np.full(n, f.top(x) - .012) + up], 1))
    skin_ = _out(grid("FOREDECK", mat, E(rows), m, n, 50), (0, 0, 1))
    out = [skin_]
    if foot is not None:
        a = E(rows[0])
        out.append(_out(grid("FOREDECK WALL", mat, E([a, a * [1, 1, 0] + [0, 0, foot]]), 2, n, 30), (-1, 0, 0)))
    return out, (lambda x, y: _up(rows, x, y))


def _up(rows, x, y):
    X = E([q[0, 0] for q in rows])
    i = int(np.clip(np.searchsorted(X, x) - 1, 0, len(X) - 2))
    w = (x - X[i]) / (X[i + 1] - X[i])
    return float((1 - w) * np.interp(y, rows[i][:, 1], rows[i][:, 2]) + w * np.interp(y, rows[i + 1][:, 1], rows[i + 1][:, 2]))


def tape(up, P, w=.05, mat="reflex", off=.004):
    """A tape stuck on a surface ``up(x, y)`` along a line of (x, y)."""
    P = fair(P, max(2, by(12, 7, 2)))
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    n = np.stack([-d[:, 1], d[:, 0]], 1) * w / 2
    V = [[(*q, up(*q) + off) for q in (p + k, p - k)] for p, k in zip(P, n)]
    return _out(grid("TAPE", mat, E(V), len(P), 2, 60), (0, 0, 1))


def _rescue(v):
    f = _rescue_form(v)
    k, X, z = f.k, f.X, f.deck(0)
    M = f.solid((v.pick(72, 40, 14), v.pick(150, 72, 24)))
    V, T = H.arrays(M)
    parts = skin(f, M, "tube", "tube", "grit", "tube", "tube")
    collar = COLLARS[v.collar]
    line = f.ring(R_RING, by(150, 80, 27))
    h = Hose(line, .165 * k)
    parts.append(_round(h, "COLLAR", collar, by(26, 16, 7)))
    parts += spray_rails(f, f.stern + .02, 2.7, (.34, .66, .97), "tube", .06, .04)
    top, up = arched(f, X(R_WELL[1]) - .02, X(R_NOSE), .24, foot=z - .01)
    parts += top
    if light():
        return Model(parts, (V, T))
    L = h.L
    # the collar is built of lengths: a joint every metre and a half, and two ribs that take the knocks
    for q in np.linspace(.75, L - .75, 2 * int(L / 3.0)):
        parts.append(h.skin("COLLAR JOINT", "black" if collar != "rubber" else "railing", q - .008, q + .008, 2, by(26, 16, 7), .003))
    for a in (14, -20):
        parts.append(h.ribbon("COLLAR RIB", "rubber" if collar == "rubber" else collar, .12, L - .12, a, [(-.01, -.03), (.022, -.018), (.022, .018), (-.01, .03)]))
    parts += grab_line(h, .30, L / 2 - .9, 44, .70, .05, "orange" if collar == "rubber" else "rope") + grab_line(h, L / 2 + .9, L - .30, 44, .70, .05, "orange" if collar == "rubber" else "rope")
    # tapes that light up in a search light: across the foredeck, along the sides
    c, b = X(1.55), X(2.55)
    y1, y2 = f.side_wall(c) * .92, f.side_wall(b) * .85
    parts += [tape(up, [(c, y1), ((c + b) / 2, 0), (b, -y2)]), tape(up, [(c, -y1), ((c + b) / 2, 0), (b, y2)], off=.006), tape(up, [(c - .22, -y1), (c - .22, y1)])]
    out = lambda x, zz, s: (x, s * (f.side(x, zz) + .004), zz)                                          # noqa: E731
    for s in (1, -1):
        for x0, x1 in ((-3.2, -2.6), (-.95, .2), (1.0, 1.6)):
            x = np.linspace(X(x0), X(x1), by(10, 6, 2))
            zz = f.Z(.30)
            parts.append(_out(grid("TAPE", "reflex", E([[out(q, zz - .028, s), out(q, zz + .028, s)] for q in x]), len(x), 2, 60), (0, s, 0)))
        P = lambda a, b, s=s: (E(out(X(-1.75) - s * a, f.Z(.17) + b, s)), E((0, s, 0)))                                 # noqa: E731
        parts += K.letters("RESCUE", .22 * k, P, "white", off=.012)
        # hand rails on the gunwale, cleats, lifting points
        w = lambda q: f.side_wall(X(q)) + .10                                                           # noqa: E731
        zt = lambda q: f.top(X(q))                                                                      # noqa: E731
        parts.append(tube("HAND RAIL", "rail", F._soft([(X(-2.2), s * w(-2.2), zt(-2.2) - .02), (X(-2.12), s * w(-2.1), zt(-2.1) + .20), (X(-1.0), s * w(-1.0), zt(-1.0) + .20), (X(-.92), s * w(-.92), zt(-.92) - .02)], .08), .016, by(9, 6, 4)))
        parts.append(tube("HAND RAIL", "rail", F._soft([(X(1.2), s * .50 * k, up(X(1.2), .5 * k) - .02), (X(1.24), s * .50 * k, up(X(1.24), .5 * k) + .09), (X(1.9), s * .44 * k, up(X(1.9), .44 * k) + .09), (X(1.94), s * .44 * k, up(X(1.94), .44 * k) - .02)], .05), .014, by(9, 6, 4)))
        parts += F.cleat((X(-3.2), s * (f.side_wall(X(-3.2)) + .06), zt(-3.2) + .003)) + F.cleat((X(2.35), s * .36 * k, up(X(2.35), .36 * k)), 20 * s)
        parts += [cyl("DRAIN", "steel", (f.stern + .01, s * y * k, f.Z(R_FLOOR) + .02), (f.stern - .014, s * y * k, f.Z(R_FLOOR) + .02), .035) for y in (.62, .76)]
    parts += bollard((X(2.72), 0, up(X(2.72), 0) - .01), .24, .038)
    for q, w in ((1.62, .52), (1.98, .42), (2.32, .30)):                                               # rough patches to step on
        parts.append(_out(grid("FOREDECK GRIT", "grit", E([[(x, y, up(x, y) + .003) for y in np.linspace(-w * k * .5, w * k * .5, 7)] for x in np.linspace(X(q) - .11, X(q) + .11, 3)]), 3, 7, 60), (0, 0, 1)))
    a = X(R_WELL[1]) - .025
    parts += [slab("LOCKER DOOR", "tube", [(a - .02, z + .12), (a, z + .12), (a, z + .60), (a - .02, z + .60)], -.34, .34, .008, .004), slab("LOCKER SEAL", "black", [(a - .006, z + .10), (a, z + .10), (a, z + .62), (a - .006, z + .62)], -.36, .36, .002, .002),
              box("LOCKER LATCH", "steel", (.02, .05, .09), (a - .028, .26, z + .36), .006)]
    # aft: the engine's hatch with its grips, the towing bitt, steps
    e = f.Z(R_AFT)
    parts += [slab("ENGINE HATCH", "tube", [(X(-3.22), e), (X(-2.50), e), (X(-2.50), e + .06), (X(-3.22), e + .06)], -.62 * k, .62 * k, .025, .02), box("HATCH GRIT", "grit", (X(-2.58) - X(-3.14), 1.04 * k, .006), ((X(-2.58) + X(-3.14)) / 2, 0, e + .062), .002)]
    parts += [box("HATCH GRIP", "steel", (.12, .02, .03), (X(-2.62), s * .5 * k, e + .075), .008) for s in (1, -1)]
    parts += [box("STEP PAD", "grit", (.40, .26, .006), (X(-3.30), s * .82 * k, e + .003), .002) for s in (1, -1)]
    n = 1 if v.people == "none" else 0
    if not n and not any(q[0] < X(.72) + .3 and q[1] > X(.72) - .3 and q[2] < -.1 and q[3] > -.7 for q in v.busy):
        parts += crew((X(.72), -.42 * k, z), 60, "STANDING", 5)
    parts += K.coil((X(.70), .58 * k, z), .17, 4, .018, seed=5)
    return Model(parts, (V, T))


def _rescue_far(v):
    f = _rescue_form(v)
    h = Hose(f.ring(R_RING, 11), .165 * f.k)
    A = np.linspace(0, 360, 4, endpoint=False)
    return [F.outward(grid("COLLAR", COLLARS[v.collar], h.at(h.s[:, None], A[None, :])[0], 11, 4, 60, wrap=True, caps=True))]


def _rescue_console(v):
    """A low console with a small raked screen, the hook she hangs on before it, seats astride behind it."""
    d = -(.70 - .95 * v.seats) / 2
    parts, lamps = [], []
    parts += [slab("CONSOLE BODY", "tube", [(.10, 0), (.74, 0), (.70, .66), (.50, .95), (.28, 1.02), (.02, .80), (.06, .60), (.14, .5)], -.44, .44, .07, .06), slab("CONSOLE DESK", "console", [(.045, .81), (.285, 1.005), (.295, 1.025), (.02, .815)], -.39, .39, .004, .004)]
    parts += dash((.03, .825), (.28, 1.03), .74, 2, .14)
    parts += screen([(.16, .42, .92), (.40, .40, 1.00), (.545, .28, .955), (.585, 0, .94), (.545, -.28, .955), (.40, -.40, 1.00), (.16, -.42, .92)],
                    [(.02, .40, 1.14), (.20, .385, 1.30), (.33, .27, 1.36), (.36, 0, 1.38), (.33, -.27, 1.36), (.20, -.385, 1.30), (.02, -.40, 1.14)], posts=(.5,))
    # what lifts her: a stout post with a ring, stayed to the deck
    parts += [cyl("LIFTING POST", "steel", (.80, 0, 0), (.80, 0, 1.32), .045), *[cyl("LIFTING STAY", "steel", (.80, 0, 1.10), (x, y, .02), .020) for x, y in ((.92, .32), (.92, -.32))], slab("LIFTING HOOK", "orange", [(.74, 1.28), (.86, 1.28), (.87, 1.44), (.73, 1.44)], -.055, .055, .02, .03)]
    n = by(20, 12, 7)
    q = np.linspace(0, 2 * math.pi, n, endpoint=False)
    parts += [tube("LIFTING RING", "steel", np.stack([.80 + 0 * q, .075 * np.cos(q), 1.52 + .10 * np.sin(q)], 1), .017, by(9, 6, 4), closed=True), slab("LIFTING FOOT", "steel", [(.72, 0), (.95, 0), (.95, .016), (.72, .016)], -.36, .36, .004, .004)]
    for k in range(int(v.seats)):
        for y in (.30, -.30):
            parts += jockey((-.32 - .95 * k, y, 0), foot="tube", l=.78)
    if v.people != "none" and not light():
        for i, (k, y) in enumerate([(0, .30), (0, -.30), (1, .30)][:min(3, 2 * int(v.seats))]):
            parts += crew((-.36 - .95 * k, y, -.085), 0, ASTRIDE, i + 2, 1.75 + .03 * i)
    for s, n in ((1, "L"), (-1, "R")):
        lamps.append(F.nav(parts, "side." + n, "side_red" if s > 0 else "side_green", (.20, s * .405, 1.345), d=.05, h=.06))
    return shifted(Model(parts, (), lamps), (d, 0, 0))


def _frame(v):
    """The frame aft that turns her upright again: two leaning legs a side and a box of foam, or a bag that blows up, on top; radar and lamps."""
    parts, lamps = [], []
    y, z = v.wide / 2, 1.62
    for s in (1, -1):
        parts += [pipe("FRAME LEG", "tube", [(.33, s * y, 0), (.02, s * (y - .06), z - .22), (-.10, s * (y - .16), z)], .038, soft=.16), pipe("FRAME LEG", "tube", [(-.33, s * y, 0), (-.16, s * (y - .07), z - .34), (-.12, s * (y - .16), z)], .032, soft=.12),
                  pipe("FRAME BAR", "tube", [(.17, s * (y - .035), z * .55), (-.27, s * (y - .035), z * .55)], .020)]
        parts += [box("FRAME FOOT", "tube", (.14, .11, .014), (x, s * y, .007), .003) for x in (.33, -.33)]
    parts += [pipe("FRAME BAR", "tube", [(-.10, -y + .15, z), (-.10, y - .15, z)], .034), pipe("FRAME BAR", "tube", [(-.02, -y + .06, z - .34), (-.02, y - .06, z - .34)], .022)]
    w = y - .10
    if v.upright == "box":
        parts += [slab("FOAM BOX", "tube", [(-.52, z + .04), (.30, z + .04), (.36, z + .22), (.24, z + .40), (-.42, z + .42), (-.55, z + .26)], -w, w, .10, .10)]
        parts += [slab("BOX STRAP", "black", [(-.53, z + .03), (.305, z + .03), (.366, z + .22), (.243, z + .406), (-.424, z + .426), (-.556, z + .26)], s * w * .55 - .025, s * w * .55 + .025, .004, .10) for s in (1, -1)] if not light() else []
        t = z + .42
    else:
        parts += [box("BAG TRAY", "alu", (.40, 2 * w, .02), (-.10, 0, z + .045), .006), F.outward(revolve("BAG", "canvas", [(0, -w * .92), (.10, -w * .90), (.145, -w * .72), (.15, 0), (.145, w * .72), (.10, w * .90), (0, w * .92)], by(20, 12, 7), "y", 40)).moved(t=(-.10, 0, z + .19))]
        parts += [cyl("BAG STRAP", "black", (-.10, q - .02, z + .19), (-.10, q + .02, z + .19), .154, by(20, 12, 7)) for q in np.linspace(-w * .7, w * .7, 4)] if not light() else []
        t = z + .33
    parts += [cyl("RADAR FOOT", "tube", (-.10, 0, t - .02), (-.10, 0, t + .10), .10)] + dome((-.10, 0, t + .08), .22, .22)
    parts += [pipe("MAST", "alu", [(-.38, 0, t - .05), (-.44, 0, t + .62)], .016)] + whip((-.30, w * .72, t - .03), 1.7, -.18) + whip((-.30, -w * .72, t - .03), 1.3, -.18)
    lamps.append(F.nav(parts, "around", "round_white", (-.44, 0, t + .64), function="mast", d=.06, h=.08))
    lamps += [K.flood(parts, "flood.fore", (.02, .30, z - .10), (1, 0, -.35), .15, .10), K.flood(parts, "flood.aft", (-.20, -.30, z - .10), (-1, 0, -.6), .15, .10)]
    if not light():
        parts += F.lifebuoy((-.07, .0, z - .34 - .27), (-1, 0, 0), .27)
    return Model(parts, (), lamps)


SHIPS = (6, 13)
PEOPLE = lambda g: pick("people", "People", (("crew", "On board"), ("none", "Nobody", .5)), g)                                                                      # noqa: E731
MODULES = (
    Hull("rescue_open_hull", "Rescue boat's hull with a thick collar and a closed foredeck", _rescue, form=_rescue_form, family="tube", ships=SHIPS, weight=0, asks=("length", "beam", "depth", "draught", "name", "port", "busy"), size=lambda v: (v.length, v.beam, v.depth),
         extent=lambda v: (lambda f: (f.stern - R_OVER[0], f.bow + R_OVER[1], f.whole / 2 + .02, f.top(f.bow) + .5, f.draught + .03))(_rescue_form(v)), distant=_rescue_far,
         fields=(pick("collar", "Colour of the collar", (("black", "Black"), ("orange", "Orange"), ("grey", "Grey", .5)), "Hull"), PEOPLE("Hull"))),
    House("rescue_console", "Low console with a lifting post and seats astride", _rescue_console, ships=SHIPS, weight=0, share=0, places=("middle",), size=lambda v: (1.20 + .95 * v.seats, 1.10, 1.65),
          rooms=lambda v: (lambda d: ((-.25 - .95 * v.seats + d, d + .1, -.66, .66, 0, 1.65), (d, d + .95, -.46, .46, 0, 1.65)))(-(.70 - .95 * v.seats) / 2),
          roof=lambda v: (0.0, 0.0, 0.0, 1.65), eye=lambda v: (-.4 - (.70 - .95 * v.seats) / 2, 1.45), mass=lambda v: .20 + .05 * v.seats + (.17 * v.seats if v.people != "none" else 0), high=lambda v: .65,
          fields=(Number("seats", "Rows of seats", 1, 3, 1, "", True, "House"), PEOPLE("House")), auto={"seats": lambda f: max(1, min(3, int((f["length"] - 5.02) / .95)))}),
    Thing("rescue_frame", "Frame aft that turns her upright", _frame, where="aft", ships=SHIPS, weight=0, fields=(Number("wide", "Breadth", 1.2, 2.6, .02, "m", True, "Ends"), pick("upright", "What turns her upright", (("box", "A box of foam"), ("bag", "A bag that blows up")), "Ends")),
          auto={"wide": lambda f: min(2.6, max(1.2, f["wide"] - .16))}, mass=.09, size=lambda v: (.98, v.wide + .1, 3.7), rooms=lambda v: ((-.40, .40, -v.wide / 2 - .05, v.wide / 2 + .05, 0, 1.5), (-.58, .40, -v.wide / 2, v.wide / 2, 1.5, 3.7))),
    Hull("rib_open", "Rubber boat with an open cockpit", _rib, form=_form, family="tube", ships=SHIPS, weight=0, asks=("length", "beam", "depth", "draught", "name", "port", "busy"), size=lambda v: (v.length, v.beam, v.depth), extent=_rib_extent, distant=_rib_far,
         fields=(TUBE, PEOPLE("Hull"))),
    House("rib_console_seats", "Console with a screen and seats astride", _console, ships=SHIPS, weight=0, share=0, places=("middle",), size=lambda v: (_long(v)[1] - _long(v)[0], 1.30, 3.3 if v.cover == "top" else 1.8), rooms=_console_rooms,
          roof=lambda v: (0.0, 0.0, 0.0, 1.8), eye=lambda v: (-.5 - (_long(v)[0] + _long(v)[1]) / 2, 1.55), mass=lambda v: .22 + .05 * v.seats + (.08 if v.cover == "top" else 0) + (.17 * v.seats if v.people != "none" else 0), high=lambda v: .7,
          fields=(Number("seats", "Rows of seats", 1, 4, 1, "", True, "House"), pick("cover", "Over the console", (("top", "A hard top"), ("open", "Nothing")), "House"), PEOPLE("House")),
          auto={"seats": lambda f: max(1, min(4, int((f["length"] - 5.6) / 1.35)))}),
    Thing("rib_arch", "Arch aft with radar and lamps", _arch, where="aft", ships=SHIPS, weight=0, fields=(Number("wide", "Breadth", 1.4, 2.6, .02, "m", True, "Ends"),), auto={"wide": lambda f: min(2.6, max(1.4, f["wide"] - .36))}, mass=.07, size=lambda v: (.86, v.wide + .1, 4.1),
          rooms=lambda v: ((-.50, .36, -v.wide / 2 - .05, v.wide / 2 + .05, 0, 2.0), (-.50, .15, -v.wide / 2, v.wide / 2, 2.0, 4.1))),
    Drive("rib_outboards", "Outboard engines", _outboards, weight=0, fields=(Number("count", "How many", 1, 3, 1, "", True, "Drive"),), asks=("spots",), what="engine", count=lambda v: int(v.count), auto={"count": lambda f: 1 if f["length"] < 7.6 else 2},
          rooms=lambda v: tuple((x - .80, x + .40, y - .25, y + .25, z - 1.15, z + .80) for x, y, z, _k, _t in v.spots), mass=lambda v: .27 * len(v.spots), ships=SHIPS, high=lambda v: .3),
    Drive("rib_jets", "Water jets", _jets, weight=0, fields=(Number("count", "How many", 1, 2, 1, "", True, "Drive"),), asks=("spots",), what="jet", count=lambda v: int(v.count), auto={"count": lambda f: 1 if f["length"] < 9.6 else 2}, rooms=lambda v: tuple((x - .75, x + .02, y - .24, y + .24, z - .24, z + .24) for x, y, z, _r, _t in v.spots), mass=lambda v: .16 * len(v.spots), ships=SHIPS, high=lambda v: .3),
)
