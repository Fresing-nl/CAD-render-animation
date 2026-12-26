"""Are the surfaces of a drawn machine, truck, van or boat smooth? Numbers, pictures under striped lights, and a map (task 0891b, part 2).

    ~/venv/bin/python tools/smooth_check.py forklift_diesel                                  the numbers, worst first (~20 s)
    ~/venv/bin/python tools/smooth_check.py forklift_diesel --level near --only COUNTERWEIGHT
    ~/venv/bin/python tools/smooth_check.py forklift_diesel --pictures <folder>              + stripes from ten sides, close at the corners, the map
    ~/venv/bin/python tools/smooth_check.py package.module:function                          anything that gives ``Part``s, or an object with ``.parts``

How it looks: every piece is cut by planes 10 mm apart in five directions. Along each cut the way the surface faces **as the light sees it** (the shine's
direction ``N``) is one line over the length; its slope is the bend. What must not be there:

* ``steps``  the bend rises, falls and rises again on the way round one corner (flat - kink - flat)
* ``dent``   it swings in and out by a few degrees where nothing is meant to be
* ``light``  ``N`` says something else than the surface it lies on
* ``edge``   an edge or a crease that runs along in one curve wavers from side to side

How to use it, the limits and where they come from: ``tasks/0885/SMOOTH.md``."""
from __future__ import annotations

import argparse
import importlib
import math
import os
import sys
import time
from dataclasses import dataclass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import numpy as np  # noqa: E402

STEP = .010                                                    # metres between two cuts
DS = .002                                                      # along a cut
LIMIT = {"steps": 3.5, "dent": 2.5, "light": 6.0, "edge": 2.0}   # degrees, degrees, degrees, millimetres
ACROSS = .90                                                   # a cut counts only where it goes nearly straight across the surface (within 26°)
UNIT = {"steps": "°", "dent": "°", "light": "°", "edge": "mm"}
ROUND_ONE_CORNER = .20                                         # bends further apart than this are two corners
STRAIGHT = .96                                                 # and what a swing is worth only where it goes straighter still (16°): on the slope of a step it swings by itself
DRAWN = 7.0                                                    # a swing out and back of more is a step someone drew
FADES = .04                                                    # and as near as this to a drawn step or corner, a smaller one is that one running out
LONG = .008                                                    # shorter than this nobody sees what the light does
OWN_CORNER = 10.0                                              # a bend of more degrees than this, with the next one after a flat, is a corner of its own
# what is drawn so on purpose: word in the piece's name or material -> why
MEANT = {
    "TYRE": "tread blocks and raised letters", "LETTERS": "letters", "STICKER": "flat print", "PRINT": "flat print", "CHAIN": "links", "BOLT": "a bolt's head", "HOSE": "a hose hangs as it likes",
    "SEAT BELLOWS": "folds", "GRIP": "ribs to hold on to", "MAT RIB": "ribs", "ROLLER": "turned", "REFLECTOR": "ribs inside a lamp", "LENS": "ribs in a lamp's glass", "BADGE": "raised letters",
    "PERSON": "folds and thin bands of clothes", "LOAD GRAVEL": "a loose heap", "LOAD SAND": "a loose heap", "LOAD SOIL": "a loose heap", "SALT": "a loose heap", "DRUM CABLE": "turn beside turn",
    "CURTAIN": "a tarpaulin pulled in by its straps", "SHUTTER": "slats", " MESH": "a mesh", "NUT POINTER": "small plastic pointers",
    "WIPER": "thin arm", "SPRING": "a coil", "castiron": "a rough casting under the truck",
}


@dataclass
class Fault:
    kind: str
    piece: str
    at: tuple                                                   # metres
    size: float                                                 # how long the place is, metres
    much: float                                                 # degrees, or millimetres
    count: int                                                  # cuts it was seen in
    index: int = 0                                              # which piece of the list

    @property
    def score(self):
        return self.much / LIMIT[self.kind]

    def text(self):
        x, y, z = self.at
        return f"{self.kind:6} {self.much:6.1f} {UNIT[self.kind]:2}  {1000 * self.size:5.0f} mm  {self.piece:24} x {x:+.3f}  y {y:+.3f}  z {z:+.3f}   {self.count} cuts"


# --------------------------------------------------------------------------------------------- cuts
def _mesh(p):
    """Points welded by place, and per edge of a triangle: its number, and if the light runs on over it."""
    V, T = np.asarray(p.V, float), np.asarray(p.T, int)
    _, at = np.unique(np.round(V, 6), axis=0, return_inverse=True)
    at = at.reshape(-1)
    W = at[T]
    ok = (W[:, 0] != W[:, 1]) & (W[:, 1] != W[:, 2]) & (W[:, 2] != W[:, 0])
    T, W = T[ok], W[ok]
    N = np.asarray(p.N, float)
    a, b = np.stack([W, np.roll(W, -1, 1)], 2).reshape(-1, 2).T                       # edges 01, 12, 20 of every triangle
    ia, ib = np.stack([T, np.roll(T, -1, 1)], 2).reshape(-1, 2).T
    turn = a > b
    lo, hi = np.where(turn, b, a), np.where(turn, a, b)
    nl, nh = N[np.where(turn, ib, ia)], N[np.where(turn, ia, ib)]
    _, e, n = np.unique(lo * (at.max() + 1) + hi, return_inverse=True, return_counts=True)
    e = e.reshape(-1)
    order = np.argsort(e, kind="stable")
    first = np.zeros(len(n), int)
    first[1:] = np.cumsum(n)[:-1]
    i, j = order[first], order[np.minimum(first + 1, len(order) - 1)]
    c = math.cos(math.radians(4))
    runs = (n == 2) & (np.einsum("ij,ij->i", nl[i], nl[j]) > c) & (np.einsum("ij,ij->i", nh[i], nh[j]) > c)
    return V, N, T, e.reshape(-1, 3), runs, _most(V, N, T)


def _most(V, N, T):
    """The strongest bend in each triangle, whatever the direction (degrees a metre), from how ``N`` turns along its edges."""
    P, M = V[T], N[T]
    e = P[:, [1, 2, 0]] - P
    d = M[:, [1, 2, 0]] - M
    n = np.cross(e[:, 0], e[:, 1])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
    u = e[:, 0] / np.maximum(np.linalg.norm(e[:, 0], axis=1, keepdims=True), 1e-12)
    v = np.cross(n, u)
    x, y = np.einsum("tij,tj->ti", e, u), np.einsum("tij,tj->ti", e, v)
    a, b = np.einsum("tij,tj->ti", d, u), np.einsum("tij,tj->ti", d, v)
    o = np.zeros_like(x)
    A = np.concatenate([np.stack([x, y, o], 2), np.stack([o, x, y], 2)], 1)       # II (x, y) = (a, b), II symmetric
    B = np.concatenate([a, b], 1)
    G = np.einsum("tki,tkj->tij", A, A) + np.eye(3) * 1e-10
    q = np.linalg.solve(G, np.einsum("tki,tk->ti", A, B)[:, :, None])[:, :, 0]
    h, g = (q[:, 0] + q[:, 2]) / 2, np.hypot((q[:, 0] - q[:, 2]) / 2, q[:, 1])
    return np.degrees(np.abs(h) + g)


def _cuts(mesh, ax, step):
    """Every cut of the piece by planes across an axis -> a list of lines: (plane, points, N, does it go on at its start, at its end)."""
    V, N, T, E, runs, most = mesh
    x = V[:, ax][T]
    lo, hi = x.min(1), x.max(1)
    z0 = V[:, ax].min() + .37 * step + 1.3e-6
    k0, k1 = np.ceil((lo - z0) / step).astype(int), np.floor((hi - z0) / step).astype(int)
    n = np.maximum(k1 - k0 + 1, 0)
    if not n.sum():
        return []
    t = np.repeat(np.arange(len(T)), n)
    k = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + np.repeat(k0, n)
    c = z0 + k * step
    P, M, key, on = [], [], [], []
    for i in range(3):
        a, b = T[t, i], T[t, (i + 1) % 3]
        xa, xb = V[a, ax], V[b, ax]
        q = (xa < c) != (xb < c)
        s = np.where(q, (c - xa) / np.where(q, xb - xa, 1), 0)[:, None]
        P.append(V[a] + (V[b] - V[a]) * s), M.append(N[a] + (N[b] - N[a]) * s), on.append(q), key.append(E[t, i])
    on = np.stack(on, 1)
    keep = on.sum(1) == 2
    P, M, key = np.stack(P, 1)[keep], np.stack(M, 1)[keep], np.stack(key, 1)[keep]
    on, k, t = on[keep], k[keep], t[keep]
    i0 = np.argmax(on, 1)
    i1 = 2 - np.argmax(on[:, ::-1], 1)
    r = np.arange(len(k))
    A, B, NA, NB, ka, kb = P[r, i0], P[r, i1], M[r, i0], M[r, i1], key[r, i0], key[r, i1]
    span = int(k.max()) + 1
    K = np.concatenate([ka * span + k, kb * span + k])
    good = runs[np.concatenate([ka, kb])]
    # ends that meet: the same edge in the same plane, and the light runs on over it
    order = np.argsort(K, kind="stable")
    same = (K[order][1:] == K[order][:-1]) & good[order][1:]
    mate = np.full(2 * len(k), -1)
    i = np.flatnonzero(same)
    mate[order[i]], mate[order[i + 1]] = order[i + 1], order[i]
    n = len(k)
    mate = mate.tolist()
    seen = bytearray(n)
    out = []
    ends = [q for q in range(2 * n) if mate[q] < 0]
    X, Y, Z = np.concatenate([A, B]), np.concatenate([NA, NB]), most[np.concatenate([t, t])]
    for q in ends + list(range(n)):
        if seen[q % n]:
            continue
        line = []
        closed = mate[q] >= 0
        while q >= 0 and not seen[q % n]:
            seen[q % n] = 1
            o = q + n if q < n else q - n
            line += [q, o]
            q = mate[o]
        out.append((int(k[line[0] % n]), X[line], Y[line], Z[line], closed))
    return out


def _across(cuts, ax):
    """The cuts without the stretches where the plane runs along the surface more than across it."""
    for k, P, N, Z, closed in cuts:
        ok = np.hypot(N[:, (ax + 1) % 3], N[:, (ax + 2) % 3]) > ACROSS
        ok = ok[0::2] & ok[1::2]
        if ok.all():
            yield k, P, N, Z, closed
            continue
        e = np.flatnonzero(np.diff(np.concatenate([[0], ok.astype(int), [0]])))
        for i, j in zip(e[0::2], e[1::2]):
            yield k, P[2 * i:2 * j], N[2 * i:2 * j], Z[2 * i:2 * j], True         # its ends are no edge


def _lines(cuts, ax):
    """Per cut: s (along it) and the way it faces as an angle in the plane."""
    u, v = (ax + 1) % 3, (ax + 2) % 3
    for k, P, N, Z, closed in _across(cuts, ax):
        a, b = P[0::2], P[1::2]
        d = b[:, (u, v)] - a[:, (u, v)]
        L = np.hypot(*d.T)
        if L.sum() < .012:
            continue
        n = N[:, (u, v)]
        th = np.unwrap(np.arctan2(n[:, 1], n[:, 0]))
        flat = np.minimum(np.hypot(*n[0::2].T), np.hypot(*n[1::2].T)).repeat(2)
        s1 = np.cumsum(L)
        s0 = s1 - L
        yield k, P, s0, s1, th, np.where(flat > STRAIGHT, Z, 1e6), closed


def _bend(s0, s1, th, Z):
    """The bend along a cut, evenly stepped and taken over about 6 mm: (s, angle, bend, the strongest bend there in any direction)."""
    s = np.stack([s0, s1], 1).reshape(-1)
    n = max(int(s[-1] / DS), 6)
    x = np.linspace(0, s[-1], n + 1)
    s = s + np.arange(len(s)) * 1e-12
    a, z = np.interp(x, s, th), np.interp(x, s, Z)
    w = np.array([.06, .24, .40, .24, .06])
    b = np.convolve(np.pad(a, 2, mode="reflect", reflect_type="odd"), w, "valid")
    return x, np.degrees(b), np.degrees(np.gradient(b, x)), np.convolve(np.pad(z, 2, mode="edge"), w, "valid")


def _tops(k, least):
    """Hills and valleys of a line that differ by at least ``least`` (as one sees them, small ripples left out): places, a hill first or last."""
    out, up, lo, hi = [], None, 0, 0
    for i, q in enumerate(k):
        if q > k[hi]:
            hi = i
        if q < k[lo]:
            lo = i
        if up is not False and q < k[hi] - least(k[hi]):
            out.append((hi, 1))
            up, lo = False, i
            hi = i
        elif up is not True and q > k[lo] + least(q):
            out.append((lo, 0))
            up, hi = True, i
            lo = i
    if up is True:
        out.append((hi, 1))
    return out


def _faults_on(x, a, k, z):
    """What is wrong along one cut: [(kind, place on it, half length, degrees)]. Where the cut runs along a rounding and not across it, its swings mean nothing."""
    out = []
    along = z > 2 * np.abs(k) + 25
    # ---- in and out: runs of one sign
    sign = np.sign(np.where(np.abs(k) < 2.0, 0, k))              # less than 2° over a metre is flat
    e = np.flatnonzero(np.diff(sign)) + 1
    runs = [(i, j, a[min(j, len(a) - 1)] - a[i]) for i, j in zip(np.concatenate([[0], e]), np.concatenate([e, [len(a)]])) if sign[i]]
    runs = [r for r in runs if abs(r[2]) > .25]
    for (i, j, p), (m, n, q) in zip(runs[:-1], runs[1:]):
        if p * q < 0 and x[m] - x[j - 1] < .05 and x[n - 1] - x[i] < .30:
            much = min(abs(p), abs(q))
            if along[i + int(np.argmax(np.abs(k[i:j])))] or along[m + int(np.argmax(np.abs(k[m:n])))] or z[i:n].max() > 1e5:
                continue
            out.append(("dent" if much < DRAWN else "a drawn dent", (x[i] + x[n - 1]) / 2, (x[n - 1] - x[i]) / 2, much))
    # ---- flat - kink - flat, for each run of one sign
    for sg in (1, -1):
        q = np.maximum(sg * k, 0)
        if q.max() < 4:
            continue
        t = _tops(q, lambda v: max(.30 * v, 4.0))
        hills = [i for i, h in t if h]
        for i, j in zip(hills[:-1], hills[1:]):
            if x[j] - x[i] > ROUND_ONE_CORNER:
                continue
            if np.any(sg * k[i:j] < -2.0) or along[i] or along[j] or z[i:j].max() > 1e5:
                continue
            m = i + int(np.argmin(q[i:j + 1]))
            low = q[m] + .2 * (min(q[i], q[j]) - q[m])            # as far as it stays above this valley, it is the same bend
            l, r = i, j
            while l > 0 and q[l] > low:
                l -= 1
            while r < len(q) - 1 and q[r] > low:
                r += 1
            own = min(sg * (a[m] - a[l]), sg * (a[r] - a[m]))     # how far each of the two bends turns
            if own > OWN_CORNER or own < .4:
                if own > OWN_CORNER:
                    out.append(("a drawn steps", x[m], (x[j] - x[i]) / 2, own))
                continue
            line = a[i] + (a[j] - a[i]) * (x[i:j + 1] - x[i]) / (x[j] - x[i])
            much = min(np.abs(a[i:j + 1] - line).max(), own)
            out.append(("steps", x[m], (x[j] - x[i]) / 2, much))
    return out


def _creases(x, a, k):
    """Where a cut bends round something narrow: (place on it, degrees), for edges that run from cut to cut."""
    out = []
    big = np.abs(k) > max(120.0, .25 * np.abs(k).max())
    e = np.flatnonzero(np.diff(np.concatenate([[0], big.astype(int), [0]])))
    for i, j in zip(e[0::2], e[1::2] - 1):
        t = a[j] - a[i]
        if abs(t) > 8 and x[j] - x[i] < .06:
            h = a[i] + t / 2
            m = i + int(np.argmax((a[i:j + 1] - h) * np.sign(t) >= 0))
            f = (h - a[m - 1]) / (a[m] - a[m - 1]) if m > i and a[m] != a[m - 1] else 0
            out.append((x[max(m - 1, 0)] + f * (x[m] - x[max(m - 1, 0)]), t))
    return out


def _along(marks, ax, step):
    """Edges followed from cut to cut -> [(place, millimetres it leaves its own even curve)]."""
    by = {}
    for k, p, t in marks:
        by.setdefault(k, []).append((p, t))
    out, live = [], []
    for k in range(min(by, default=0), max(by, default=-1) + 2):
        now = by.get(k, [])
        used, nxt = set(), []
        for line in live:
            q, t = line[-1]
            g = q + (q - line[-2][0]) if len(line) > 1 else q
            c = [(np.linalg.norm(p - g) if len(line) > 1 else np.linalg.norm(p - q), i) for i, (p, w) in enumerate(now) if i not in used and w * t > 0 and abs(w - t) < .5 * abs(t) + 6]
            if c and min(c)[0] < (1.0 if len(line) > 1 else 2.2) * step:
                i = min(c)[1]
                used.add(i)
                line.append(now[i])
                nxt.append(line)
            else:
                out.append(line)
        live = nxt + [[q] for i, q in enumerate(now) if i not in used]
    out += live
    C = np.linalg.pinv(np.vander(np.arange(-4, 5), 4))[-1]       # the middle of nine from an even curve through them
    res = []
    for line in out:
        if len(line) < 9:
            continue
        P = np.array([p for p, _t in line])
        for i in range(4, len(P) - 4):
            W = P[i - 4:i + 5]
            d0, d1 = W[3] - W[0], W[8] - W[5]
            if d0 @ d1 < math.cos(math.radians(16)) * np.linalg.norm(d0) * np.linalg.norm(d1) or np.linalg.norm(W[8] - W[0]) > 14 * step:
                continue                                         # it goes round a corner of its own
            r = np.linalg.norm(C @ W - W[4])
            res.append((W[4], 1000 * r))
    return res


# --------------------------------------------------------------------------------------------- all together
def why(p):
    """The reason a piece is left out, or nothing."""
    for w, r in MEANT.items():
        if w in p.name or w == p.mat:
            return r
    return "too small to see" if np.linalg.norm(np.ptp(p.V, 0)) < .07 else ""


def _light(mesh):
    """Edges whose two ends say another way out than the line between them has: [(place, degrees, half length)]."""
    V, N, T, E, runs, _m = mesh
    e, i = np.unique(E.reshape(-1), return_index=True)
    i = i[runs[e]]
    a, b = T.reshape(-1)[i], np.roll(T, -1, 1).reshape(-1)[i]
    d, n = V[b] - V[a], N[a] + N[b]
    L = np.linalg.norm(d, axis=1)
    off = np.degrees(np.arcsin(np.clip(np.abs(np.einsum("ij,ij->i", d, n)) / np.maximum(L * np.linalg.norm(n, axis=1), 1e-12), 0, 1)))
    return [((V[a[q]] + V[b[q]]) / 2, off[q], L[q] / 2) for q in np.flatnonzero((L > LONG) & (off > LIMIT["light"]))]


def _dark(p, index):
    """Points that say no way out at all (a black speck): [one fault for the piece]."""
    T, L = np.unique(p.T), np.linalg.norm(p.N, axis=1)
    bad = T[~(np.abs(L[T] - 1) < .01)]
    if not len(bad):
        return []
    q = p.V[bad]
    return [Fault("light", p.name, tuple(np.round(q[0], 4)), float(np.linalg.norm(np.ptp(q, 0))), 90.0, len(bad), index)]


def area(p):
    P = np.asarray(p.V)[np.asarray(p.T, int)]
    return float(np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1).sum() / 2)


def look(p, step=STEP, index=0, cuts=True):
    """One piece -> its faults, each place once. ``cuts=False``: only how the light turns (all of it, in no time), for what is too large to cut every 20 mm."""
    dark = _dark(p, index)
    if dark:
        return dark
    size = np.ptp(p.V, 0)
    step = min(step, max(np.linalg.norm(size) / 14, .004))
    mesh = _mesh(p)
    raw = [("light", *q) for q in _light(mesh)]
    H = math.sqrt(.5)
    R = np.array([[H, -H, 0], [H, H, 0], [0, 0, 1]])             # the same turned 45° about the upright: cuts on the slant
    turned = (mesh[0] @ R, mesh[1] @ R, *mesh[2:])
    for ax, mesh, back in ((0, mesh, None), (1, mesh, None), (2, mesh, None), (0, turned, R.T), (1, turned, R.T)) if cuts else ():
        size = np.ptp(mesh[0], 0)
        st = step if size[ax] > 5 * step else max(size[ax] / 6, .0012)
        marks = []
        for k, P, s0, s1, th, Z, closed in _lines(_cuts(mesh, ax, st), ax):
            x, a, b, z = _bend(s0, s1, th, Z)
            Q = P if back is None else P @ back
            s = np.stack([s0, s1], 1).reshape(-1) + np.arange(2 * len(s0)) * 1e-12
            at = lambda q: np.array([np.interp(q, s, Q[:, c]) for c in range(3)])                    # noqa: E731
            for kind, q, half, much in _faults_on(x, a, b, z):
                if kind.startswith("a drawn") or much > LIMIT[kind]:
                    raw.append((kind, at(q), much, half))
            marks += [(k, at(q), t) for q, t in _creases(x, a, b)]
            if not closed:
                marks += [(k, Q[0], 1e3), (k, Q[-1], -1e3)]
        raw += [("edge", q, r, st / 2) for q, r in _along(marks, ax, st) if r > LIMIT["edge"]]
    for kind in ("dent", "steps"):
        D = np.array([r[1] for r in raw if r[0] == "a drawn " + kind])
        if len(D):
            raw = [r for r in raw if r[0] != kind or np.linalg.norm(D - r[1], axis=1).min() > FADES]
    out = []
    for kind in LIMIT:                                           # places near each other are one
        R = sorted((r for r in raw if r[0] == kind), key=lambda r: -r[2])
        while R:
            c = R[0]
            near = [r for r in R if np.linalg.norm(r[1] - c[1]) < .06]
            R = [r for r in R if np.linalg.norm(r[1] - c[1]) >= .06]
            if len(near) >= (5 if kind != "light" else 3):       # what only a few cuts show is no longer than a thumb
                Q = np.array([r[1] for r in near])
                out.append(Fault(kind, p.name, tuple(np.round(c[1], 4)), float(np.linalg.norm(np.ptp(Q, 0)) + 2 * c[3]), float(np.sort([r[2] for r in near])[-max(1, len(near) // 5)]), len(near), index))
    return out


def check(parts, step=STEP, only=""):
    """Every piece -> (faults, worst first; what was left out: {name: why}). A piece and its mirror image are looked at once."""
    faults, out, seen, todo = [], {}, set(), []
    for i, p in enumerate(parts):
        if only and only not in p.name:
            continue
        r = why(p)
        if r:
            out[p.name] = r
            continue
        c = p.V.mean(0)
        key = (p.name, len(p.V), len(p.T), round(c[0], 4), round(abs(c[1]), 4), round(c[2], 4))
        if key in seen:
            continue
        seen.add(key)
        todo.append((p, step, i))
    if len(todo) > 8 and sys.platform == "linux":                # pieces side by side: each is a sum of its own
        import multiprocessing
        with multiprocessing.get_context("fork").Pool(min(4, os.cpu_count() or 1)) as pool:
            for q in pool.starmap(look, sorted(todo, key=lambda t: -len(t[0].T)), chunksize=1):
                faults += q
    else:
        for t in todo:
            faults += look(*t)
    hid = _hidden(parts, faults)
    if any(hid):
        out[f"{sum(hid)} places"] = "nobody can see there"
    return sorted((f for f, h in zip(faults, hid) if not h), key=lambda f: -f.score), out


def _hidden(parts, faults):
    """For each fault: is it behind other pieces from every side? (The covered back of a casting, a pipe's end in its socket.)"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    if not faults:
        return []
    ps = [p for p in parts if "GLASS" not in p.name and "PANE" not in p.name and "glass" not in p.mat]
    k = np.cumsum([0] + [len(p.V) for p in ps[:-1]])
    tree = BVHTree.FromPolygons(np.concatenate([p.V for p in ps]).tolist(), np.concatenate([p.T + j for p, j in zip(ps, k)]).tolist())
    g = np.arange(60) + .5                                       # ways evenly all round
    u, q = 1 - 2 * g / 60, math.pi * (1 + 5 ** .5) * g
    D = np.stack([np.sqrt(1 - u * u) * np.cos(q), np.sqrt(1 - u * u) * np.sin(q), u], 1)
    out = []
    for f in faults:
        p = parts[f.index]
        n = np.linalg.norm(p.V - np.array(f.at), axis=1)
        near = np.argsort(n)[:3]
        free = 0
        for i in near:
            for d in D[D @ p.N[i] > .12]:
                free += tree.ray_cast(Vector(p.V[i] + p.N[i] * .0015), Vector(d), 6.0)[0] is None
        out.append(free < 3)
    return out


def parts_of(what, level="close", pose=None):
    """A machine's id, ``frame:<start>`` = one put together from the frame's pieces (``frame:diesel_3_5t``), a vehicle design's id, or ``package.module:function``."""
    import bpy  # noqa: F401 - brings mathutils
    if what.startswith("frame:"):
        from fresing_render.core.vehicles import machine_frame
        return machine_frame.make({**machine_frame.starts()[what[6:]][1], **(pose or {})}, level).parts
    if ":" in what:
        m, f = what.split(":")
        got = getattr(importlib.import_module(m), f)()
        return list(getattr(got, "parts", got))
    from fresing_render.core.vehicles import machine_kit
    if what in machine_kit.looks():
        return machine_kit.machine(what, level, **(pose or {})).parts
    from fresing_render.core import vehicles as V
    sp = V.new(V.design(what).kind, design=what, dirt=0.0, seed=3)
    return V.design_of(sp).make(sp, level).parts


# --------------------------------------------------------------------------------------------- pictures
VIEWS = {"front": (1, 0, .12), "front_left": (1, 1, .30), "left": (0, 1, .12), "rear_left": (-1, 1, .30), "rear": (-1, 0, .12), "rear_right": (-1, -1, .30), "right": (0, -1, .12),
         "front_right": (1, -1, .30), "above": (-.35, .2, 1), "low": (-1, .8, -.10)}


def pictures(parts, faults, folder, views=None, close=(), width=720, samples=10, kinds=("stripes", "map")):
    """``stripes_<view>.jpg`` = the painted and plastic pieces as dark gloss under long striped lights: on a good surface the stripes run in even curves.
    ``map_<view>.jpg`` = all grey, the faults red. ``close`` = [(name, place, the way one looks from, how wide)]. -> the files."""
    import bpy
    from mathutils import Vector
    os.makedirs(folder, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import addon_utils
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    r = sc.render
    r.engine, sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = "CYCLES", samples, False, 3
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
    sc.view_settings.view_transform = "Standard"
    w = sc.world = bpy.data.worlds.new("w")
    w.use_nodes = True
    n, link = w.node_tree.nodes, w.node_tree.links
    bg = next(q for q in n if q.bl_idname == "ShaderNodeBackground")
    co, dot, mul, sin, ramp = (n.new(q) for q in ("ShaderNodeTexCoord", "ShaderNodeVectorMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange"))
    dot.operation, mul.operation, sin.operation = "DOT_PRODUCT", "MULTIPLY", "SINE"
    link.new(co.outputs["Generated"], dot.inputs[0]), link.new(dot.outputs["Value"], mul.inputs[0]), link.new(mul.outputs[0], sin.inputs[0]), link.new(sin.outputs[0], ramp.inputs[0])
    ramp.inputs[1].default_value, ramp.inputs[2].default_value = -.15, .15
    mul.inputs[1].default_value = 34.0
    lines = link.new(ramp.outputs[0], bg.inputs[0])

    def material(name, base, rough, spec):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = next(q for q in m.node_tree.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = (*base, 1), rough, spec
        return m, b
    gloss, _b = material("gloss", (.004, .004, .005), .02, 1.0)
    dull, _b = material("dull", (.05, .05, .05), .9, 0.0)
    grey, b = material("grey", (.45, .45, .45), .8, .1)
    at = grey.node_tree.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "fault"
    grey.node_tree.links.new(at.outputs["Color"], b.inputs["Base Color"])
    bad = {}
    for f in faults:
        bad.setdefault(f.index, []).append(f)
    glass = ("GLASS",)
    ps = [(i, p) for i, p in enumerate(parts) if not any(q in p.name for q in glass)]
    V = np.concatenate([p.V for _i, p in ps])
    k = np.cumsum([0] + [len(p.V) for _i, p in ps[:-1]])
    T = np.concatenate([p.T + j for (_i, p), j in zip(ps, k)])
    me = bpy.data.meshes.new("m")
    me.from_pydata(V.tolist(), [], T.tolist())
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    me.normals_split_custom_set_from_vertices(np.concatenate([p.N for _i, p in ps]).tolist())
    c = []
    for i, p in ps:
        q = np.tile([.45, .45, .45, 1.0], (len(p.V), 1))
        for f in bad.get(i, ()):
            d = np.linalg.norm(p.V - np.array(f.at), axis=1)
            h = np.clip(1.3 - d / max(f.size / 2, .02), 0, 1)[:, None] * min(1, .45 + .2 * f.score)
            q[:, :3] = np.minimum(q[:, :3], q[:, :3] * (1 - h) + np.array([.9, .02, .01]) * h) * [0, 1, 1] + np.maximum(q[:, :1], .9 * h) * [1, 0, 0]
        c.append(q)
    me.color_attributes.new("fault", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate(c).ravel())
    for m in (gloss, dull, grey):
        me.materials.append(m)
    painted = np.concatenate([np.full(len(p.T), 0 if why(p) in ("", "too small to see") and p.mat not in ("chrome", "zinc", "dark") else 1) for _i, p in ps])
    ob = bpy.data.objects.new("m", me)
    sc.collection.objects.link(ob)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 2.6
    for q in (cam, sun):
        sc.collection.objects.link(q)
    sc.camera = cam
    cam.data.lens = 70
    lo, hi = V.min(0), V.max(0)
    mid, wide = (lo + hi) / 2, float(np.linalg.norm(hi - lo))
    shots = [(v, mid, VIEWS[v], wide * .92) for v in (VIEWS if views is None else views)] + list(close)
    out = []
    for kind in kinds:
        me.polygons.foreach_set("material_index", painted if kind == "stripes" else np.full(len(T), 2))
        me.update()
        if kind == "map":
            w.node_tree.links.remove(lines)
            bg.inputs[0].default_value = (.75, .8, .9, 1)
        for name, to, way, span in shots:
            way, to = Vector(way).normalized(), Vector(to)
            cam.location = to + way * span * 70 / 36
            cam.rotation_mode = "QUATERNION"
            cam.rotation_quaternion = way.to_track_quat("Z", "Y")
            right = way.cross(Vector((0, 0, 1))).normalized()
            dot.inputs[1].default_value = Vector((0, 0, .8)) + right * .6
            sun.rotation_mode = "QUATERNION"
            sun.rotation_quaternion = (way + right * .9 + Vector((0, 0, .7))).to_track_quat("Z", "Y")
            sun.hide_render = kind == "stripes"
            r.resolution_x, r.resolution_y = width, round(width * .75)
            r.filepath = os.path.join(folder, f"{kind}_{name}.jpg")
            bpy.ops.render.render(write_still=True)
            out.append(r.filepath)
    return out


def corners(faults, most=4):
    """Close views at the worst places, no two near each other."""
    out = []
    for f in faults:
        if len(out) < most and all(np.linalg.norm(np.array(f.at) - q[1]) > .35 for q in out):
            x, y, z = f.at
            out.append((f"close_{len(out) + 1}", np.array(f.at), (np.sign(x + .8) * .8, np.sign(y) or 1, .35), .7))
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what")
    p.add_argument("--level", default="close")
    p.add_argument("--only", default="", help="pieces with this word in their name")
    p.add_argument("--most", type=int, default=20)
    p.add_argument("--pictures", default="", help="a folder: stripes from all sides, the corners close, the map")
    p.add_argument("--views", default="", help="only these, of " + ", ".join(VIEWS))
    a = p.parse_args(argv)
    t = time.time()
    parts = parts_of(a.what, a.level)
    t1 = time.time()
    faults, out = check(parts, only=a.only)
    print(f"{a.what}, {a.level}: {len(parts)} pieces, made in {t1 - t:.0f} s, looked at in {time.time() - t1:.0f} s: {len(faults)} places not smooth")
    for f in faults[:a.most]:
        print(f.text())
    if a.pictures:
        t1 = time.time()
        n = pictures(parts, faults, a.pictures, views=[v for v in a.views.split(",") if v] or None, close=corners(faults))
        print(f"{len(n)} pictures in {time.time() - t1:.0f} s: {a.pictures}")
    print("left out:", "; ".join(f"{k} ({v})" for k, v in sorted(out.items()) if v != "too small to see"))
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main())
