"""Study 0571 prototype: from a plan to the maker's walls (would be ``core/workshop_trace.py``), no Blender.

* ``walls_from_lines`` – "Walls from a DXF layer": an architect draws a wall as its two faces. Pairs of parallel lines
  that face each other 8–60 cm apart become a centre-line with that thickness; pieces on one line with gaps up to 6 m
  (the openings) are joined into one wall and the gaps are offered as openings; the ends are snapped into corners
  where two centre-lines meet (L, T and X joints).
* ``snap`` – clicking over a DXF: the nearest end point, mid point, crossing or point on a line within a few pixels.
* ``Scale`` – two clicks on a picture + a typed distance -> metres per pixel and the turn of the picture.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


def _segs(segments):
    S = np.array([s[1:5] for s in segments], float)
    d = S[:, 2:4] - S[:, 0:2]
    L = np.hypot(d[:, 0], d[:, 1])
    keep = L > 0.05
    return S[keep], d[keep] / L[keep, None], L[keep]


def walls_from_lines(segments, tmin=0.08, tmax=0.6, gap=6.0, angle_deg=1.0):
    """Wall centre-lines from wall-face lines: [(p0, p1, thickness)], plus the gaps between pieces (openings)."""
    S, D, L = _segs(segments)
    n = len(S)
    cos_t = math.cos(math.radians(angle_deg))
    found = []                         # (axis angle, offset of centre, s0, s1, thickness)
    used = set()
    for i in range(n):
        for j in range(i + 1, n):
            c = abs(D[i] @ D[j])
            if c < cos_t:
                continue
            ang = math.atan2(D[i][1], D[i][0]) % math.pi
            if ang > math.pi - math.radians(angle_deg):
                ang -= math.pi                      # one direction per line: near-horizontal lines all near 0
            u = np.array([math.cos(ang), math.sin(ang)])
            nrm = np.array([-u[1], u[0]])
            off_i = S[i, 0:2] @ nrm
            off_j = S[j, 0:2] @ nrm
            t = abs(off_i - off_j)
            if not (tmin <= t <= tmax):
                continue
            si = sorted([S[i, 0:2] @ u, S[i, 2:4] @ u])
            sj = sorted([S[j, 0:2] @ u, S[j, 2:4] @ u])
            s0, s1 = max(si[0], sj[0]), min(si[1], sj[1])
            if s1 - s0 < max(0.5, 1.5 * t):        # two door jambs facing each other are not a wall
                continue
            found.append((ang, (off_i + off_j) / 2, s0, s1, t, i, j))
            used |= {i, j}
    # one line per (angle, offset, thickness) – keep pieces, join along the line across gaps
    walls, gaps = [], []
    found.sort(key=lambda r: (round(r[0], 3), round(r[1], 2), r[2]))
    groups: list = []
    for r in found:
        for g in groups:
            if abs(g[0][0] - r[0]) < math.radians(angle_deg) and abs(g[0][1] - r[1]) < 0.02 and abs(g[0][4] - r[4]) < 0.02:
                g.append(r)
                break
        else:
            groups.append([r])
    for g in groups:
        ang, off, t = g[0][0], float(np.mean([r[1] for r in g])), float(np.mean([r[4] for r in g]))
        u = np.array([math.cos(ang), math.sin(ang)])
        nrm = np.array([-u[1], u[0]])
        iv = sorted((r[2], r[3]) for r in g)
        runs = [list(iv[0])]
        for a, b in iv[1:]:
            if a - runs[-1][1] <= gap:
                if a > runs[-1][1] + 0.05:
                    gaps.append((u * runs[-1][1] + nrm * off, u * a + nrm * off))
                runs[-1][1] = max(runs[-1][1], b)
            else:
                runs.append([a, b])
        for a, b in runs:
            walls.append((u * a + nrm * off, u * b + nrm * off, t))
    return walls, gaps


def corners(walls, reach=0.8):
    """Snap the walls' ends into corners: an end within ``reach`` (+ half the other wall) of another centre-line moves
    to the crossing of the two lines. Returns nodes (list of points) and walls as (node i, node j, thickness)."""
    W = [[np.array(a, float), np.array(b, float), t] for a, b, t in walls]
    for k, w in enumerate(W):
        for e in (0, 1):
            p = w[e]
            other = w[1 - e]
            u = (p - other) / np.linalg.norm(p - other)
            best = None
            for m, v in enumerate(W):
                if m == k:
                    continue
                a, b = v[0], v[1]
                dv = b - a
                Lv = np.linalg.norm(dv)
                if Lv < 1e-9:
                    continue
                dv = dv / Lv
                den = u[0] * (-dv[1]) + u[1] * dv[0]
                if abs(den) < 1e-6:
                    continue
                # p + u s = a + dv r
                A = np.column_stack([u, -dv])
                s, r = np.linalg.solve(A, a - p)
                if -(reach + v[2] / 2) <= s <= reach + v[2] and -reach <= r <= Lv + reach:
                    if best is None or abs(s) < abs(best[0]):
                        best = (s, p + u * s)
            if best is not None:
                w[e] = best[1]
    nodes: list = []

    def node(p):
        for i, q in enumerate(nodes):
            if np.linalg.norm(q - p) < 0.05:
                return i
        nodes.append(p)
        return len(nodes) - 1
    out = []
    for a, b, t in W:
        i, j = node(a), node(b)
        if i != j:
            out.append((i, j, t))
    # a wall that runs THROUGH a corner of another (a T joint) is split there
    split = []
    for i, j, t in out:
        a, b = nodes[i], nodes[j]
        d = b - a
        L = np.linalg.norm(d)
        cuts = []
        for k, q in enumerate(nodes):
            if k in (i, j):
                continue
            s = (q - a) @ d / L
            if 0.05 < s < L - 0.05 and abs((q - a) @ np.array([-d[1], d[0]]) / L) < 0.03:
                cuts.append((s, k))
        seq = [i] + [k for _s, k in sorted(cuts)] + [j]
        split += [(seq[m], seq[m + 1], t) for m in range(len(seq) - 1)]
    return nodes, split


def snap(segments, p, radius):
    """The nearest snap point to p: end points first, then mid points, then the nearest point on a line."""
    S, D, L = _segs(segments)
    p = np.asarray(p, float)
    best = None
    for kind, pts in (("end", np.vstack([S[:, 0:2], S[:, 2:4]])), ("mid", (S[:, 0:2] + S[:, 2:4]) / 2)):
        dd = np.hypot(*(pts - p).T)
        k = int(np.argmin(dd))
        if dd[k] <= radius:
            return kind, pts[k]
    t = np.clip(np.einsum("ij,ij->i", p - S[:, 0:2], D), 0, L)
    q = S[:, 0:2] + D * t[:, None]
    dd = np.hypot(*(q - p).T)
    k = int(np.argmin(dd))
    if dd[k] <= radius:
        best = ("on line", q[k])
    return best or ("none", p)


@dataclass
class Scale:
    """Two clicks on a picture (pixels, y down) and the distance typed between them."""
    a: tuple
    b: tuple
    metres: float

    @property
    def m_per_px(self) -> float:
        return self.metres / math.hypot(self.b[0] - self.a[0], self.b[1] - self.a[1])

    @property
    def turn_deg(self) -> float:
        """The picture's turn if the clicked line is meant to run along x."""
        return math.degrees(math.atan2(-(self.b[1] - self.a[1]), self.b[0] - self.a[0]))

    def to_floor(self, px, align=True, origin_px=None, origin_m=(0.0, 0.0)):
        """Picture pixel -> floor metres (x right, y up), turned straight when ``align``."""
        o = np.asarray(origin_px if origin_px is not None else self.a, float)
        v = np.array([px[0] - o[0], -(px[1] - o[1])]) * self.m_per_px
        if align:
            a = math.radians(-self.turn_deg)
            v = np.array([v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)])
        return v + np.asarray(origin_m, float)
