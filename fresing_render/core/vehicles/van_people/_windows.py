"""Real side windows for any van (task 0887g): a hole in the sheet and the lining, a bent pane in it, print, rubber, a sliding half.

``glaze(parts, windows, near)`` works on a finished van's parts, however they were drawn, so every van type can use it for the builds
"crew", "half" and "glazed": what lies in a window's outline is cut away, triangle by triangle, and nothing else changes. The pane's bend is
read from the sheet round the hole (0887b's rule 3: the pane stands behind the sheet, never level with it).

A window = ``Window(outline, side, kind)``: an outline (x, z) without hollows, seen from the side; ``side`` 1 left, -1 right.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from ..kit import Part, auto_smooth, bar, rounded
from ..spec import Field, Option

BACK = .007                             # the pane behind the sheet
PRINT = .038                            # the black border printed on it
DEEP = .16                              # how far behind the sheet something is still wall and lining
GAP = .10                               # a pillar between two panes
LONGEST = 1.55                          # one pane
STAYS = ("SEAT", "BULKHEAD", "PERSON", "WHEEL BOX", "LOAD FLOOR", "FLOOR", "MIRROR", "DASHBOARD", "STEERING")
TINTS = {"clear": "pane", "tinted": "glass", "dark": "smoke"}
FIELDS = (Field("glass", "Side windows", (Option("clear", "Clear", 5), Option("tinted", "Tinted", 3), Option("dark", "Dark", 2))),
          Field("vents", "Windows that open", (Option("fixed", "None", 5), Option("slide", "Sliding panes", 3))))


@dataclass(frozen=True)
class Window:
    outline: tuple                      # ((x, z), …), anticlockwise or not, without hollows
    side: int = 1
    kind: str = "fixed"                 # fixed | slide
    mat: str = "pane"


def pane_outline(x0, x1, z0, z1, r=.075, lean=0.0, near=True) -> tuple:
    """A pane from x0 back to x1; its front edge may lean (metres further back at the top)."""
    o = rounded([(x1, z0), (x0, z0), (x0 - lean, z1), (x1, z1)], r, 6 if near else 2)
    return tuple(map(tuple, np.round(o, 5).tolist()))


def row(x0, x1, longest=LONGEST) -> list:
    """The panes that fill a stretch: [(from x, to x)], equal ones with a pillar between them."""
    n = max(1, int(np.ceil((x0 - x1 + GAP) / (longest + GAP) - 1e-6)))
    w = (x0 - x1 - GAP * (n - 1)) / n
    return [(x0 - k * (w + GAP), x0 - k * (w + GAP) - w) for k in range(n)]


# --------------------------------------------------------------------------------------------- cutting
def _halves(P, d):
    """A flat polygon (rows: its points with all they carry) cut by the signed distances ``d`` -> (d >= 0, d < 0)."""
    a, b = [], []
    n = len(P)
    for i in range(n):
        j = (i + 1) % n
        (a if d[i] >= 0 else b).append(P[i])
        if (d[i] >= 0) != (d[j] >= 0):
            q = P[i] + (P[j] - P[i]) * (d[i] / (d[i] - d[j]))
            a.append(q), b.append(q)
    return a, b


def _lines(outline):
    """The outline's edges as (point, inward normal); its area is made positive."""
    o = np.asarray(outline, float)
    if np.sum(o[:, 0] * np.roll(o[:, 1], -1) - o[:, 1] * np.roll(o[:, 0], -1)) < 0:
        o = o[::-1]
    d = np.roll(o, -1, 0) - o
    keep = np.linalg.norm(d, axis=1) > 1e-9
    o, d = o[keep], d[keep]
    return o, np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]


def cut(p: Part, outline, pick) -> tuple:
    """(what is left of ``p``, what lay in the outline), either None. ``pick`` = which of its triangles may be cut."""
    o, n = _lines(outline)
    Q = p.V[:, [0, 2]]
    D = np.einsum("vek,ek->ve", Q[:, None] - o[None], n)                 # points x edges, + = inside
    T = p.T[pick]
    if not len(T):
        return p, None
    far = (D[T] < 1e-7).all(1).any(1)                                    # all three beyond one edge
    deep = (D[T] >= -1e-7).all(2).all(1)
    part = ~far & ~deep
    if far.all():
        return p, None
    row_ = np.concatenate([p.V, p.N, p.uv if p.uv is not None else np.zeros((len(p.V), 0))], 1)
    out, ins = [], []
    for t in T[part]:
        poly = row_[t]
        for e in range(len(o)):
            d = (poly[:, [0, 2]] - o[e]) @ n[e]
            if (d >= -1e-7).all():
                continue
            a, b = _halves(poly, d)
            if len(b) > 2:
                out.append(np.array(b))
            if len(a) < 3:
                poly = None
                break
            poly = np.array(a)
        if poly is not None and len(poly) > 2:
            ins.append(poly)

    def made(tris, polys):
        rows, faces, at = [row_], [tris], len(row_)
        for q in polys:
            rows.append(q)
            k = np.arange(1, len(q) - 1)
            faces.append(np.stack([np.full(len(k), at), at + k, at + k + 1], 1))
            at += len(q)
        R, F = np.concatenate(rows), np.concatenate(faces)
        if not len(F):
            return None
        ar = np.linalg.norm(np.cross(R[F[:, 1], :3] - R[F[:, 0], :3], R[F[:, 2], :3] - R[F[:, 0], :3]), axis=1)
        F = F[ar > 1e-10]
        if not len(F):
            return None
        u, inv = np.unique(F, return_inverse=True)
        R = R[u]
        N = R[:, 3:6] / np.maximum(np.linalg.norm(R[:, 3:6], axis=1, keepdims=True), 1e-9)
        return replace(p, V=R[:, :3], N=N, T=inv.reshape(-1, 3), uv=R[:, 6:] if p.uv is not None else None)
    return made(np.concatenate([p.T[~pick], T[far]]), out), made(T[deep], ins)


# --------------------------------------------------------------------------------------------- the sheet round the hole
def bend(parts, w: Window):
    """y = f(x, z) of the van's outside round a window: flat along the van, bent from sill to roof. None = there is no sheet."""
    o = np.asarray(w.outline)
    lo, hi = o.min(0) - .10, o.max(0) + .10
    P = []
    for p in parts:
        if p.mat != "body" or p.lamp:
            continue
        V = p.V
        on = (V[:, 1] * w.side > .3) & (V[:, 0] > lo[0]) & (V[:, 0] < hi[0]) & (V[:, 2] > lo[1]) & (V[:, 2] < hi[1]) & (p.N[:, 1] * w.side > .8)
        P.append(V[on])
        c = p.V[p.T]                                                     # (a big flat triangle may have no corner near the window)
        near = (c[:, :, 1] * w.side > .3).all(1) & (p.N[p.T][:, :, 1] * w.side > .8).all(1) & (c[:, :, 0].max(1) > lo[0]) & (c[:, :, 0].min(1) < hi[0]) & (c[:, :, 2].max(1) > lo[1]) & (c[:, :, 2].min(1) < hi[1])
        c = c[near]
        for s in np.linspace(0, 1, 5):
            for k in range(3):
                q = c[:, k] * (1 - s) + c[:, (k + 1) % 3] * s
                P.append(q[(q[:, 0] > lo[0]) & (q[:, 0] < hi[0]) & (q[:, 2] > lo[1]) & (q[:, 2] < hi[1])])
    P = np.concatenate(P) if P else np.zeros((0, 3))
    if len(P) < 6:
        return None
    mid, half = (lo + hi) / 2, (hi - lo) / 2

    def terms(x, z):
        x, z = (x - mid[0]) / half[0], (z - mid[1]) / half[1]
        return np.stack([np.ones_like(x), x, z, z * z, x * z], 1)
    A, y = terms(P[:, 0], P[:, 2]), P[:, 1] * w.side
    keep = np.ones(len(P), bool)
    for _ in range(4):                                                   # a fold or a rail in between does not bend the glass
        c = np.linalg.lstsq(A[keep], y[keep], rcond=None)[0]
        r = np.abs(A @ c - y)
        keep = r <= max(.004, 1.5 * np.median(r))
    return lambda x, z: w.side * (terms(np.asarray(x, float), np.asarray(z, float)) @ c)


def _smaller(o, d):
    """An outline without hollows, ``d`` further in."""
    o, n = _lines(o)
    a, b = np.roll(n, 1, 0), n
    m = a + b
    return o + m * (d / np.maximum(np.einsum("ij,ij->i", m, b), .2))[:, None]


def ring(name, mat, a, b, fa, fb, side) -> Part:
    """A strip between two outlines of as many points, each on its own surface."""
    k = len(a)
    V = np.concatenate([np.stack([a[:, 0], fa(a[:, 0], a[:, 1]), a[:, 1]], 1), np.stack([b[:, 0], fb(b[:, 0], b[:, 1]), b[:, 1]], 1)])
    i, j = np.arange(k), (np.arange(k) + 1) % k
    return Part(name, mat, *auto_smooth(V, np.concatenate([np.stack([i, j, k + j], 1), np.stack([i, k + j, k + i], 1)])[:, ::-1 if side < 0 else 1], 50))


def glass(name, mat, o, f, side, near) -> Part:
    """The pane: rows from sill to top on the bend, across the outline."""
    o, _n = _lines(o)
    zs = np.unique(np.concatenate([o[:, 1], np.linspace(o[:, 1].min(), o[:, 1].max(), 9 if near else 2)]))
    zs = zs[np.concatenate([[True], np.diff(zs) > 1e-4])]
    left, right = [], []
    for z in zs:
        a, b = o, np.roll(o, -1, 0)
        q = (np.minimum(a[:, 1], b[:, 1]) <= z + 1e-9) & (np.maximum(a[:, 1], b[:, 1]) >= z - 1e-9)
        a, b = a[q], b[q]
        d = b[:, 1] - a[:, 1]
        s = np.where(np.abs(d) < 1e-9, 0, (z - a[:, 1]) / np.where(np.abs(d) < 1e-9, 1, d)).clip(0, 1)
        x = np.concatenate([a[:, 0] + s * (b[:, 0] - a[:, 0]), b[np.abs(d) < 1e-9, 0]])
        left.append(x.min()), right.append(x.max())
    u = np.linspace(0, 1, 5 if near else 2)
    X = np.array(left)[:, None] * (1 - u) + np.array(right)[:, None] * u
    Z = np.repeat(zs[:, None], len(u), 1)
    V = np.stack([X.ravel(), f(X.ravel(), Z.ravel()), Z.ravel()], 1)
    m, n = X.shape
    q = np.arange(m * n).reshape(m, n)
    a, b, c, d = q[:-1, :-1].ravel(), q[:-1, 1:].ravel(), q[1:, 1:].ravel(), q[1:, :-1].ravel()
    T = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])         # (x forward, z up: seen from the right side, -y)
    ar = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    T = T[ar > 1e-10]
    return Part(name, mat, *auto_smooth(V, T if side < 0 else T[:, ::-1], 60))


def dots(o, r, apart, f, side) -> Part:
    """A row of small six-cornered dots along an outline."""
    d = np.roll(o, -1, 0) - o
    L = np.linalg.norm(d, axis=1)
    c = np.concatenate([o[i] + d[i] * np.arange(0, 1, apart / max(L[i], apart))[:, None] for i in range(len(o)) if L[i] > 1e-6])
    a = np.arange(6) * np.pi / 3
    X, Z = c[:, :1] + r * np.cos(a), c[:, 1:] + r * np.sin(a)
    V = np.stack([X.ravel(), f(X.ravel(), Z.ravel()), Z.ravel()], 1)
    at = np.arange(len(c))[:, None] * 6
    T = np.concatenate([np.stack([at, at + k, at + k + 1], -1).reshape(-1, 3) for k in range(1, 5)])
    return Part("SIDE GLASS PRINT", "frit", V, T if side < 0 else T[:, ::-1], np.tile([0, float(side), 0], (len(V), 1)))


def framed(w: Window, f, near, close=False) -> list:
    """What stands in one hole."""
    s, o = w.side, _lines(w.outline)[0]

    def at(d):
        return lambda x, z: f(x, z) - s * d
    out = [glass("SIDE GLASS", w.mat, _smaller(o, .004), at(BACK), s, near)]
    if not near:
        return out
    a, b = _smaller(o, .004), _smaller(o, PRINT)
    out += [ring("SIDE GLASS PRINT", "frit", a, b, at(BACK - .0008), at(BACK - .0008), s), ring("SIDE GLASS PRINT", "frit", a, b, at(BACK + .0008), at(BACK + .0008), -s),
            ring("SIDE GLASS SEAL", "rubber", o, a, at(.0015), at(BACK - .001), s),
            ring("SIDE GLASS REVEAL", "van_trim", o, _smaller(o, .012), at(BACK + .002), at(.075), s)]
    if close:                                                            # the print ends in two rows of dots
        for d, r in ((PRINT + .0045, .0016), (PRINT + .0085, .0010)):
            out.append(dots(_smaller(o, d), r, .0065, at(BACK - .0008), s))
    if w.kind == "slide":                                                # two halves in an alu guide, the front one behind the other
        x0, x1 = b[:, 0].max(), b[:, 0].min()
        z0, z1 = b[:, 1].min(), b[:, 1].max()
        h = z0 + .42 * (z1 - z0) if z1 - z0 > .5 else z0 + .002
        m = (x0 + x1) / 2

        def line(pts, d, r):
            P = np.array(pts, float)
            q = np.linspace(0, 1, 9)[:, None]
            P = P[0] + (P[1] - P[0]) * q
            V = np.stack([P[:, 0], at(d)(P[:, 0], P[:, 1]), P[:, 1]], 1)
            return bar("SIDE GLASS GUIDE", "black", V, [(-r, -.006), (r, -.006), (r, .006), (-r, .006)], [0, float(s), 0])
        top = z1 - .004
        out += [line(((x1, h), (x0, h)), BACK - .004, .009), line(((m + .012, h), (m + .012, top)), BACK - .005, .010), line(((m - .016, h), (m - .016, top)), BACK + .010, .008),
                line(((x1, top), (x0, top)), BACK - .004, .007)]
        out.append(line(((m + .045, (h + top) / 2 - .045), (m + .045, (h + top) / 2 + .045)), BACK - .012, .008))                 # its catch
    return out


def glaze(parts: list, windows, near=True, close=False) -> list:
    """The van's parts with these windows. A window for which there is no sheet is left out."""
    for w in windows:
        f = bend(parts, w)
        if f is None:
            continue
        lo, hi = np.min(w.outline, 0), np.max(w.outline, 0)
        out = []
        for p in parts:
            if p.lamp or p.name.startswith(STAYS) or p.name.startswith("SIDE GLASS"):
                out.append(p)
                continue
            c = p.V[p.T]
            box = (c[:, :, 0].max(1) > lo[0]) & (c[:, :, 0].min(1) < hi[0]) & (c[:, :, 2].max(1) > lo[1]) & (c[:, :, 2].min(1) < hi[1]) & (c[:, :, 1] * w.side > .25).all(1)
            if box.any():
                m = c[box].mean(1)
                on = m[:, 1] * w.side > f(m[:, 0], m[:, 2]) * w.side - DEEP
                box[np.flatnonzero(box)[~on]] = False
            if not box.any():
                out.append(p)
                continue
            rest, _in = cut(p, w.outline, box)
            if rest is not None:
                out.append(rest)
        parts = out + framed(w, f, near, close)
    return parts
