"""From a floor plan's lines to the workshop maker's walls, no Blender (task 0618; study 0571's prototype made proper).

Plan lines come in as ``core/dxf_read.py`` (task 0619) gives them: ``(layer, x0, y0, x1, y1)`` in metres, arcs as
chords. Nothing here reads a file or knows about a picture's scale.

* ``walls_from_layer`` – an architect draws a wall as its two faces. Pairs of parallel lines that face each other
  0.08–0.6 m apart become a wall on their centre line with that thickness; pieces on one line with gaps up to 6 m are
  one wall and each gap is an opening; a "gap" where another wall joins (a T-joint) is not an opening, nor is the
  space between two walls that both turn a corner there (a recess, an alley: an opening has a jamb – both faces
  ending together – on at least one side); a piece of wall from 0.1 m long counts next to a longer piece of the same
  wall (a door near a corner); the walls' ends are brought together into corners (L, T and X joints, a wall running
  through a corner or crossing another is split there). A face drawn as several lines that touch or overlap on one
  line is one face. A wall's two faces drawn parallel (within 0.05 degrees) keep
  their own direction; looser pairs (up to ``angle``) are tried with what is left.
  ``Traced.to_workshop`` makes the workshop from it. A curved wall drawn as two arcs comes out as short straight
  walls when its chords are long enough to pair, else its lines are counted in ``Traced.unused``.
* ``Snapper`` – where a click lands while drawing: a corner of the workshop, a line's end, a crossing, a line's
  middle, a point along a wall or line – and "square": the new wall at a right angle to the last one.
* ``centre_points`` – the wall's side: the clicked points are the wall's inside face, its centre line or its outside
  face; gives the centre line the wall is built on.

Units: metres on the floor (x, y).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import words
from . import workshop as W

TMIN, TMAX = 0.08, 0.6       # how far apart a wall's two faces are drawn
GAP = 6.0                    # pieces on one line with a gap up to this are one wall (the gap: an opening)
ANGLE = 1.0                  # degrees: lines this close in direction are parallel
SHORT = 0.05                 # a shorter line is not looked at
REACH = 0.8                  # a wall's end this close to another wall's line meets it in a corner
MERGE = 0.05                 # corners this close are one corner
SQUARE = 4.0                 # degrees: a new wall this close to a right angle snaps to it


# ----------------------------------------------------------------------------------------------------------------------
# walls from a layer
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class Traced:
    """What ``walls_from_layer`` found. ``nodes`` [(x, y)], ``walls`` [(node i, node j, thickness)], ``openings``
    [(wall index, middle – metres from the wall's node i –, width)], and how many of the layer's ``lines`` became
    part of no wall (``unused``: door swings, jambs, notes, curves too tight to pair)."""
    nodes: list = field(default_factory=list)
    walls: list = field(default_factory=list)
    openings: list = field(default_factory=list)
    lines: int = 0
    unused: int = 0

    def words(self) -> str:
        """One plain line for the window."""
        if not self.walls:
            return ("No walls found on this layer: a wall is two parallel lines 8 to 60 cm apart. "
                    "Pick the layer the walls are drawn on, or trace them by hand.")
        text = f"{words.plural(len(self.walls), 'wall')} and {words.plural(len(self.openings), 'opening')} found."
        if self.unused:
            text += f" {words.plural(self.unused, 'other line')} on the layer left out (door jambs and the like)."
        return text

    def to_workshop(self, eaves: float = 6.0, roof: str = "flat", name: str = "") -> W.Workshop:
        """A workshop from the traced walls: every closed room gets these eaves and this roof, every gap an opening
        by its width (a door up to 1.3 m, a double door up to 2.6 m, else a roller door)."""
        ws = W.Workshop(name=name)
        for k, (x, y) in enumerate(self.nodes):
            ws.nodes[f"n{k + 1}"] = (float(x), float(y))
        for k, (i, j, t) in enumerate(self.walls):
            ws.walls.append(W.Wall(f"w{k + 1}", f"n{i + 1}", f"n{j + 1}", round(float(t), 4)))
        for r in ws.sync_rooms():
            r.eaves, r.roof = float(eaves), roof
        for k, (wi, at, width) in enumerate(self.openings):
            kind = "door" if width <= 1.3 else "double" if width <= 2.6 else "roller"
            ws.openings.append(W.Opening(f"o{k + 1}", f"w{wi + 1}", float(at), float(width),
                                         min(W.OPENINGS[kind].height, max(1.0, eaves - 0.5)), 0.0, kind))
        return ws


def _lines(segments, layer=None, least: float = SHORT):
    try:
        rows = [s[1:5] for s in segments if layer is None or s[0] == layer]
        S = np.asarray(rows, float).reshape(-1, 4)
    except (TypeError, ValueError, IndexError, KeyError):     # a row that is no line: left out, the others stay
        rows = []
        for s in segments:
            try:
                if layer is None or s[0] == layer:
                    rows.append([float(v) for v in (s[1], s[2], s[3], s[4])])
            except (TypeError, ValueError, IndexError, KeyError):
                continue
        S = np.asarray(rows, float).reshape(-1, 4)
    if len(S):
        S = S[np.isfinite(S).all(axis=1)]
    d = S[:, 2:4] - S[:, 0:2]
    L = np.hypot(d[:, 0], d[:, 1])
    keep = L > least
    S, d, L = S[keep], d[keep], L[keep]
    return S, d / L[:, None], L, int(len(rows))


def _covered(spans, a: float, b: float) -> float:
    """The share of [a, b] that the spans [(s0, s1)] cover."""
    if b - a < 1e-9:
        return 1.0
    got, at = 0.0, a
    for s0, s1 in sorted(spans):
        s0, s1 = max(s0, at), min(s1, b)
        if s1 > s0:
            got += s1 - s0
            at = s1
    return got / (b - a)


TIGHT = 0.05                 # degrees: the two faces of one wall are drawn this parallel (a looser pair: second pass)
PIER = 0.1                   # a piece of wall this short still counts next to a longer piece of the same wall
JOIN = 0.003                 # lines this close to one line, touching or overlapping along it, are one face line
JAMB = 0.03                  # a wall's two faces that end this close together end square (a jamb), else in a corner


def _clusters(ang, idx, tol):
    """The lines ``idx`` grouped by direction ``ang`` (0 … pi): [(their indices, the group's direction)]. Directions
    wrap (179.9 degrees is next to 0.1), and a group is no wider than ``tol``."""
    if not len(idx):
        return []
    order = idx[np.argsort(ang[idx], kind="stable")]
    a = ang[order]
    if len(a) > 1:
        step = np.diff(np.concatenate([a, [a[0] + math.pi]]))
        k = int(np.argmax(step)) + 1                          # start after the widest gap, so no group is cut at 0
        if k < len(a):
            order = np.concatenate([order[k:], order[:k]])
            a = np.concatenate([a[k:], a[:k] + math.pi])
    out, start = [], 0
    for k in range(1, len(a) + 1):
        if k == len(a) or a[k] - a[start] > tol:
            out.append((order[start:k], float(np.mean(a[start:k]))))
            start = k
    out.sort(key=lambda c: (c[1] + 1e-6) % math.pi)
    return out


def centre_lines(segments, layer=None, tmin: float = TMIN, tmax: float = TMAX, gap: float = GAP,
                 angle: float = ANGLE):
    """The first half of ``walls_from_layer``: wall centre lines ``[(p0, p1, thickness)]`` (points as (x, y)) and the
    gaps on them ``[(line index, p0, p1)]`` that are openings – before the ends are brought into corners. Also
    returns how many lines were looked at and how many became part of no wall."""
    S, D, L, total = _lines(segments, layer, 1e-4)           # also the shortest: a piece of a face in pieces
    n = len(S)
    if n == 0:
        return [], [], total, total
    ang = np.arctan2(D[:, 1], D[:, 0]) % math.pi
    used = np.zeros(n, bool)
    lines, gaps = [], []

    def walls_of(idx, a):
        u = np.array([math.cos(a), math.sin(a)])
        if u[0] < -1e-9 or (abs(u[0]) <= 1e-9 and u[1] < 0):     # walls run left to right, or bottom to top
            u = -u
        nr = np.array([-u[1], u[0]])
        mid = (S[idx, 0:2] + S[idx, 2:4]) / 2
        off = mid @ nr
        sa, sb = S[idx, 0:2] @ u, S[idx, 2:4] @ u
        s0, s1 = np.minimum(sa, sb), np.maximum(sa, sb)
        by = np.argsort(off, kind="stable")
        off, s0, s1, ids = off[by], s0[by], s1[by], idx[by]
        # a face drawn as several lines that touch or overlap on one line (a line broken at a dimension point, a
        # line drawn twice) is one face: join them before the faces are paired
        band = np.concatenate([[0], np.cumsum(np.diff(off) > JOIN)])
        by = np.lexsort((s0, band))
        off, s0, s1, ids, band = off[by], s0[by], s1[by], ids[by], band[by]
        far = (s1 - s0.min()) + band * (float(s1.max() - s0.min()) + 1.0)      # so a running maximum stays in its band
        reach = np.maximum.accumulate(far) - band * (float(s1.max() - s0.min()) + 1.0) + s0.min()
        first = np.ones(len(off), bool)
        first[1:] = (band[1:] != band[:-1]) | (s0[1:] > reach[:-1] + JOIN)
        at = np.nonzero(first)[0]
        run = np.cumsum(first) - 1                           # which joined face each line is part of
        length = np.maximum(s1 - s0, 1e-9)
        off = np.add.reduceat(off * length, at) / np.add.reduceat(length, at)
        s0, s1 = s0[at], np.maximum.reduceat(s1, at)
        members = np.split(ids, at[1:])
        by = np.argsort(off, kind="stable")
        off, s0, s1 = off[by], s0[by], s1[by]
        ids = np.arange(len(off))[by]                        # a joined face's number: its lines are members[number]
        lo = np.searchsorted(off, off + tmin - 1e-9, "left")
        hi = np.searchsorted(off, off + tmax + 1e-9, "right")
        # a piece: (centre offset, thickness, s0, s1, its ends square, long enough to be a wall by itself, its lines)
        pieces = []
        for i in range(len(off)):
            if hi[i] <= lo[i]:
                continue
            j = np.arange(lo[i], hi[i])
            t = off[j] - off[i]
            a0, a1 = np.maximum(s0[i], s0[j]), np.minimum(s1[i], s1[j])
            own = (a1 - a0) >= np.maximum(0.5, 1.5 * t) - 1e-6   # two door jambs facing each other are not a wall
            for k in np.nonzero((a1 - a0) >= PIER - 1e-6)[0]:
                pieces.append(((off[i] + off[j[k]]) / 2, float(t[k]), float(a0[k]), float(a1[k]),
                               abs(s0[i] - s0[j[k]]) < JAMB, abs(s1[i] - s1[j[k]]) < JAMB, bool(own[k]),
                               (int(ids[i]), int(ids[j[k]]))))
        if not any(pc[6] for pc in pieces):
            return
        pieces.sort(key=lambda pc: (not pc[6], pc[0], pc[1], pc[2]))      # the walls first, then the short pieces
        groups = []
        for pc in pieces:
            for g in groups:
                if abs(g[0][0] - pc[0]) < 0.02 and abs(g[0][1] - pc[1]) < 0.02:
                    g.append(pc)
                    break
            else:
                if pc[6]:
                    groups.append([pc])
        spans = {}                                           # face lines by offset, to see whether a gap is drawn shut

        def face(o):
            key = round(o, 2)
            if key not in spans:
                m = np.abs(off - o) < 0.015
                spans[key] = list(zip(s0[m].tolist(), s1[m].tolist()))
            return spans[key]

        for g in groups:
            o = float(np.mean([pc[0] for pc in g if pc[6]]))
            t = float(np.mean([pc[1] for pc in g if pc[6]]))
            g.sort(key=lambda pc: (pc[2], pc[3]))
            # runs: [s0, s1, the end at s1 is square, a wall by itself, lines], and the gaps inside each run
            runs, holes = [], []
            for pc in g:
                r = runs[-1] if runs else None
                if r is not None and pc[2] <= r[1] + SHORT:
                    if pc[3] > r[1]:
                        r[1], r[2] = pc[3], pc[5]
                    r[3] = r[3] or pc[6]
                    r[4] += pc[7]
                    continue
                if r is not None and pc[2] - r[1] <= gap + 1e-6:
                    h0, h1 = r[1], pc[2]
                    # a gap one of the wall's faces is drawn across: another wall joins there (a T-joint), no opening
                    shut = max(_covered(face(o - t / 2), h0, h1), _covered(face(o + t / 2), h0, h1)) > 0.5
                    # a gap whose two sides both turn a corner (the faces go on as other walls) is the space between
                    # two walls – a recess, an alley –, not an opening: an opening has a jamb on at least one side
                    if shut or r[2] or pc[4]:
                        if not shut:
                            holes[-1].append((h0, h1))
                        r[1], r[2] = pc[3], pc[5]
                        r[3] = r[3] or pc[6]
                        r[4] += pc[7]
                        continue
                runs.append([pc[2], pc[3], pc[5], pc[6], list(pc[7])])
                holes.append([])
            for (r0, r1, _sq, own, mine), hs in zip(runs, holes):
                if not own:                                      # short pieces with no wall near them: jambs, notes
                    continue
                used[np.concatenate([members[m] for m in set(mine)])] = True
                li = len(lines)
                lines.append((tuple(u * r0 + nr * o), tuple(u * r1 + nr * o), t))
                gaps.extend((li, tuple(u * h0 + nr * o), tuple(u * h1 + nr * o)) for h0, h1 in hs)

    # the two faces of a wall are drawn parallel: first the lines that are (so a wall a little out of square keeps its
    # own direction), then what is left with the wider tolerance (a plan drawn by hand)
    for tol in sorted({min(TIGHT, angle), angle}):
        for idx, a in _clusters(ang, np.nonzero(~used)[0], math.radians(tol)):
            if len(idx) >= 2:
                walls_of(idx, a)
    return lines, gaps, total, int(total - used.sum())


def _meet(p, u, a, b):
    """Where the line through p along u meets the line a-b: (s along u, r along a-b from a, length of a-b)."""
    dv = (b[0] - a[0], b[1] - a[1])
    Lv = math.hypot(*dv)
    if Lv < 1e-9:
        return None
    dv = (dv[0] / Lv, dv[1] / Lv)
    den = u[0] * dv[1] - u[1] * dv[0]
    if abs(den) < 1e-6:
        return None
    wx, wy = a[0] - p[0], a[1] - p[1]
    s = (wx * dv[1] - wy * dv[0]) / den
    r = (wx * u[1] - wy * u[0]) / den
    return s, r, Lv


def corners(lines, reach: float = REACH, merge: float = MERGE):
    """Bring the centre lines' ends together into corners: an end within ``reach`` (plus half the other wall) of
    another centre line moves to where the two lines cross. Returns ``nodes`` [(x, y)] and ``walls``
    [(node i, node j, thickness, index of the line it came from)]; a wall that runs through a corner is split."""
    Wl = [[tuple(map(float, a)), tuple(map(float, b)), float(t)] for a, b, t in lines]
    moved = []
    for k, w in enumerate(Wl):
        ends = []
        for e in (0, 1):
            p, other = w[e], w[1 - e]
            Lw = math.hypot(p[0] - other[0], p[1] - other[1])
            if Lw < 1e-9:
                ends.append(p)
                continue
            u = ((p[0] - other[0]) / Lw, (p[1] - other[1]) / Lw)
            best = None
            for m, v in enumerate(Wl):
                if m == k:
                    continue
                hit = _meet(p, u, v[0], v[1])
                if hit is None:
                    continue
                s, r, Lv = hit
                if -(reach + v[2] / 2) <= s <= reach + v[2] and -reach <= r <= Lv + reach and s > -Lw + 0.1:
                    if best is None or abs(s) < abs(best[0]):
                        best = (s, (p[0] + u[0] * s, p[1] + u[1] * s))
            ends.append(best[1] if best is not None else p)
        moved.append(ends)
    nodes = []

    def node(p):
        for i, q in enumerate(nodes):
            if math.hypot(q[0] - p[0], q[1] - p[1]) < merge:
                return i
        nodes.append(p)
        return len(nodes) - 1
    out = []
    for k, (a, b) in enumerate(moved):
        i, j = node(a), node(b)
        if i != j:
            out.append((i, j, Wl[k][2], k))
    if len(moved) > 1:                                        # where two walls run through each other: a corner too
        M = np.asarray([(a[0], a[1], b[0], b[1]) for a, b in moved], float)
        d = M[:, 2:4] - M[:, 0:2]
        for k in range(len(M) - 1):
            w = M[k + 1:, 0:2] - M[k, 0:2]
            den = d[k, 0] * d[k + 1:, 1] - d[k, 1] * d[k + 1:, 0]
            ok = np.abs(den) > 1e-9
            den = np.where(ok, den, 1.0)
            s = (w[:, 0] * d[k + 1:, 1] - w[:, 1] * d[k + 1:, 0]) / den
            r = (w[:, 0] * d[k, 1] - w[:, 1] * d[k, 0]) / den
            for m in np.nonzero(ok & (s > 0) & (s < 1) & (r > 0) & (r < 1))[0]:
                node((float(M[k, 0] + d[k, 0] * s[m]), float(M[k, 1] + d[k, 1] * s[m])))
    split = []
    for i, j, t, k in out:
        a, b = nodes[i], nodes[j]
        dx, dy = b[0] - a[0], b[1] - a[1]
        Lw = math.hypot(dx, dy)
        cuts = []
        for m, q in enumerate(nodes):
            if m in (i, j):
                continue
            s = ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / Lw
            if merge < s < Lw - merge and abs((q[1] - a[1]) * dx - (q[0] - a[0]) * dy) / Lw < 0.03:
                cuts.append((s, m))
        seq = [i] + [m for _s, m in sorted(cuts)] + [j]
        split += [(seq[m], seq[m + 1], t, k) for m in range(len(seq) - 1)]
    seen, walls = set(), []
    for i, j, t, k in split:                                  # two lines that became the same wall: once
        key = (min(i, j), max(i, j))
        if key not in seen:
            seen.add(key)
            walls.append((i, j, t, k))
    return nodes, walls


def walls_from_layer(segments, layer=None, tmin: float = TMIN, tmax: float = TMAX, gap: float = GAP,
                     angle: float = ANGLE, reach: float = REACH) -> Traced:
    """Walls from the plan lines of one layer (``layer=None``: of all lines given): see the top of this file."""
    lines, gaps, total, unused = centre_lines(segments, layer, tmin, tmax, gap, angle)
    nodes, walls = corners(lines, reach)
    out = Traced([(round(float(x), 6), round(float(y), 6)) for x, y in nodes],
                 [(i, j, round(float(t), 4)) for i, j, t, _k in walls], [], total, unused)
    for li, p0, p1 in gaps:
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        width = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        best = None
        for wi, (i, j, t, k) in enumerate(walls):
            if k != li:
                continue
            a, b = nodes[i], nodes[j]
            Lw = math.hypot(b[0] - a[0], b[1] - a[1])
            s = ((mx - a[0]) * (b[0] - a[0]) + (my - a[1]) * (b[1] - a[1])) / Lw
            if -1e-6 <= s <= Lw + 1e-6:
                best = (wi, s, Lw, t)
                break
        if best is None:
            continue
        wi, s, Lw, t = best
        # a gap right where another wall joins this one and no wider than that wall: a joint, not an opening
        joint = False
        for end in (0, 1):
            v = walls[wi][end]
            if abs(s - (0.0 if end == 0 else Lw)) <= width / 2 + 1e-6:
                for i2, j2, t2, k2 in walls:
                    if k2 != li and v in (i2, j2) and width <= t2 + 0.1:
                        joint = True
        if not joint:
            out.openings.append((wi, round(float(s), 6), round(float(width), 6)))
    return out


# ----------------------------------------------------------------------------------------------------------------------
# snapping a click
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class Snap:
    """Where a click lands. ``kind``: "corner" (a corner of the workshop), "end" (a plan line's end), "crossing",
    "middle", "wall" (along a wall of the workshop), "line" (along a plan line), "square" (at a right angle from the
    last point; "square+line" / "square+wall" where that direction meets a line), or "none" (the point as clicked).
    ``ref``: the corner's id, the wall's id, or the plan line's index."""
    kind: str
    point: tuple
    ref: object = None


SNAP_WORDS = {"corner": "Corner", "end": "End of a line", "crossing": "Crossing", "middle": "Middle of a line",
              "wall": "On a wall", "line": "On a line", "square": "Right angle", "square+line": "Right angle, on a line",
              "square+wall": "Right angle, on a wall", "none": ""}


class Snapper:
    """Snaps clicks to plan lines and to the workshop's own corners and walls. Make it once per plan (and again when
    the workshop's corners moved); ``snap`` costs about a millisecond per 100,000 plan lines."""

    def __init__(self, segments=(), workshop: W.Workshop | None = None, layer=None):
        self.S, self.D, self.L, _n = _lines(segments, layer)
        self.ends = np.vstack([self.S[:, 0:2], self.S[:, 2:4]]) if len(self.S) else np.zeros((0, 2))
        self.mids = (self.S[:, 0:2] + self.S[:, 2:4]) / 2 if len(self.S) else np.zeros((0, 2))
        self.corner_ids, self.corner_pts, self.wall_ids = [], np.zeros((0, 2)), []
        self.WS = np.zeros((0, 4))
        if workshop is not None:
            self.corner_ids = list(workshop.nodes)
            self.corner_pts = np.asarray([workshop.nodes[k] for k in self.corner_ids], float).reshape(-1, 2)
            rows = []
            for w in workshop.walls:
                if w.a in workshop.nodes and w.b in workshop.nodes and w.a != w.b:
                    pts = W._arc_points(workshop.nodes[w.a], workshop.nodes[w.b], w.bulge)
                    for p, q in zip(pts[:-1], pts[1:]):
                        rows.append((*p, *q))
                        self.wall_ids.append(w.id)
            self.WS = np.asarray(rows, float).reshape(-1, 4)

    @staticmethod
    def _nearest(pts, p, radius):
        if not len(pts):
            return None
        d = np.hypot(pts[:, 0] - p[0], pts[:, 1] - p[1])
        k = int(np.argmin(d))
        return (k, float(d[k])) if d[k] <= radius else None

    @staticmethod
    def _on(S, p):
        """The nearest point on each segment, and its distance."""
        d = S[:, 2:4] - S[:, 0:2]
        L2 = np.maximum((d * d).sum(axis=1), 1e-18)
        t = np.clip(((p[0] - S[:, 0]) * d[:, 0] + (p[1] - S[:, 1]) * d[:, 1]) / L2, 0.0, 1.0)
        q = S[:, 0:2] + d * t[:, None]
        return q, np.hypot(q[:, 0] - p[0], q[:, 1] - p[1])

    def _crossing(self, p, radius):
        """The nearest crossing of two lines (plan lines, walls) near p."""
        both = np.vstack([self.S, self.WS]) if len(self.WS) else self.S
        if len(both) < 2:
            return None
        _q, d = self._on(both, p)
        near = np.nonzero(d <= radius)[0][:40]
        best, n = None, len(self.S)
        for a in range(len(near)):
            x1, y1, x2, y2 = both[near[a]]
            for b in range(a + 1, len(near)):
                if near[a] >= n and self.wall_ids[near[a] - n] == self.wall_ids[near[b] - n]:
                    continue                                  # two pieces of one curved wall do not cross
                x3, y3, x4, y4 = both[near[b]]
                den = (x2 - x1) * (y4 - y3) - (y2 - y1) * (x4 - x3)
                if abs(den) < 1e-9:
                    continue
                t = ((x3 - x1) * (y4 - y3) - (y3 - y1) * (x4 - x3)) / den
                r = ((x3 - x1) * (y2 - y1) - (y3 - y1) * (x2 - x1)) / den
                if -1e-9 <= t <= 1 + 1e-9 and -1e-9 <= r <= 1 + 1e-9:
                    c = (x1 + (x2 - x1) * t, y1 + (y2 - y1) * t)
                    dd = math.hypot(c[0] - p[0], c[1] - p[1])
                    if dd <= radius and (best is None or dd < best[0]):
                        best = (dd, c)
        return best[1] if best else None

    def snap(self, p, radius: float, last=None, along=None, kinds=None) -> Snap:
        """The snap for a click at ``p`` within ``radius`` metres (a few pixels, turned into metres by the caller).
        The first that fits wins: corner, end, crossing, middle; then – with ``last`` (the point the new wall starts
        from) – a right angle: the direction from ``last`` within a few degrees of x, y, or ``along`` (the last
        wall's direction, or a list of directions) and square to it; then a point along a wall or a line.
        ``kinds`` (a set) limits what may be snapped to."""
        p = (float(p[0]), float(p[1]))

        def may(k):
            return kinds is None or k in kinds
        if may("corner"):
            hit = self._nearest(self.corner_pts, p, radius)
            if hit:
                return Snap("corner", tuple(self.corner_pts[hit[0]].tolist()), self.corner_ids[hit[0]])
        if may("end"):
            hit = self._nearest(self.ends, p, radius)
            if hit:
                return Snap("end", tuple(self.ends[hit[0]].tolist()), hit[0] % max(len(self.S), 1))
        if may("crossing"):
            c = self._crossing(p, radius)
            if c is not None:
                return Snap("crossing", (float(c[0]), float(c[1])))
        if may("middle"):
            hit = self._nearest(self.mids, p, radius)
            if hit:
                return Snap("middle", tuple(self.mids[hit[0]].tolist()), hit[0])
        sq = square(p, last, along) if last is not None and may("square") else None
        if sq is not None:
            q, u = sq
            for kind, S, ids in (("wall", self.WS, self.wall_ids), ("line", self.S, None)):
                if not may(kind) or not len(S):
                    continue
                best = None
                for k in np.nonzero(self._on(S, q)[1] <= radius)[0][:40]:
                    hit = _meet(last, u, S[k, 0:2], S[k, 2:4])
                    if hit is None:
                        continue
                    s, r, Lv = hit
                    c = (last[0] + u[0] * s, last[1] + u[1] * s)
                    d = math.hypot(c[0] - p[0], c[1] - p[1])
                    if s > 1e-6 and -1e-9 <= r <= Lv + 1e-9 and d <= 2 * radius and (best is None or d < best[0]):
                        best = (d, c, ids[k] if ids else int(k))
                if best:
                    return Snap(f"square+{kind}", best[1], best[2])
            return Snap("square", q)
        for kind, S, ids in (("wall", self.WS, self.wall_ids), ("line", self.S, None)):
            if not may(kind) or not len(S):
                continue
            q, d = self._on(S, p)
            k = int(np.argmin(d))
            if d[k] <= radius:
                return Snap(kind, (float(q[k, 0]), float(q[k, 1])), ids[k] if ids else k)
        return Snap("none", p)


def square(p, last, along=None, tol: float = SQUARE):
    """A new wall from ``last`` towards ``p`` that runs within ``tol`` degrees of a right angle: the point p put on
    that direction, and the direction. The directions tried: x and y, and ``along`` (one direction (dx, dy) or a
    list of them: the last wall, a plan line) with the direction square to it. None when no direction fits."""
    vx, vy = p[0] - last[0], p[1] - last[1]
    Lv = math.hypot(vx, vy)
    if Lv < 1e-9:
        return None
    dirs = [(1.0, 0.0)]
    if along is not None:
        many = along if len(along) and isinstance(along[0], (tuple, list, np.ndarray)) else [along] if len(along) else []
        for dx, dy in many:
            n = math.hypot(dx, dy)
            if n > 1e-9:
                dirs.insert(0, (dx / n, dy / n))
    best = None
    for dx, dy in dirs:
        for ux, uy in ((dx, dy), (-dy, dx), (-dx, -dy), (dy, -dx)):
            c = (vx * ux + vy * uy) / Lv
            if c > math.cos(math.radians(tol)) and (best is None or c > best[0] + 1e-12):
                best = (c, (ux, uy))
    if best is None:
        return None
    ux, uy = best[1]
    s = vx * ux + vy * uy
    return (last[0] + ux * s, last[1] + uy * s), (ux, uy)


# ----------------------------------------------------------------------------------------------------------------------
# the wall's side
# ----------------------------------------------------------------------------------------------------------------------

SIDES = ("inside", "centre", "outside")


def centre_points(points, thickness: float, side: str = "centre", closed: bool = False, inside: str = "auto") -> list:
    """The wall's centre line from clicked points. ``side`` says what the clicked line is: the wall's "inside" face
    (the room's side), its "centre" line, or its "outside" face. ``inside`` says where the room is seen along the
    clicked direction: "left", "right", or "auto" – the side the points turn towards (a closed outline: its inner
    side; a straight line: the left). Corners are mitred, so a clicked rectangle stays a rectangle."""
    if side not in SIDES:
        raise W.WorkshopError(f"A wall's side is inside, centre or outside, not \"{side}\".")
    pts = [(float(x), float(y)) for x, y in points]
    if closed and len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-9:
        pts.pop()
    if side == "centre" or len(pts) < 2:
        return pts
    if inside == "auto":
        if closed and len(pts) > 2:
            turn = W._area(pts)
        else:
            turn = sum((pts[i][0] - pts[i - 1][0]) * (pts[i + 1][1] - pts[i][1])
                       - (pts[i][1] - pts[i - 1][1]) * (pts[i + 1][0] - pts[i][0]) for i in range(1, len(pts) - 1))
        inside = "right" if turn < -1e-12 else "left"
    # the centre line lies half a thickness towards the outside of an inside face, towards the inside of an outside face
    to_left = thickness / 2 * (1.0 if (side == "outside") == (inside == "left") else -1.0)
    n = len(pts)
    dirs = []
    for i in range(n if closed else n - 1):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
        L = math.hypot(bx - ax, by - ay)
        dirs.append(((bx - ax) / L, (by - ay) / L) if L > 1e-12 else (1.0, 0.0))
    out = []
    for i in range(n):
        d0 = dirs[i - 1] if (closed or i > 0) else None
        d1 = dirs[i] if (closed or i < n - 1) else None
        px, py = pts[i]
        if d0 is None or d1 is None:
            dx, dy = d1 or d0
            out.append((px - dy * to_left, py + dx * to_left))
            continue
        p1 = (px - d0[1] * to_left, py + d0[0] * to_left)
        p2 = (px - d1[1] * to_left, py + d1[0] * to_left)
        cr = d0[0] * d1[1] - d0[1] * d1[0]
        if abs(cr) < 1e-9:
            out.append(p1)
            continue
        t = ((p2[0] - p1[0]) * d1[1] - (p2[1] - p1[1]) * d1[0]) / cr
        c = (p1[0] + d0[0] * t, p1[1] + d0[1] * t)
        if math.hypot(c[0] - px, c[1] - py) > 8 * abs(to_left):          # a very sharp corner: no spike
            c = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
        out.append(c)
    return out


def lines_of(ws: W.Workshop, layer: str = "A-WALL") -> list:
    """The workshop's walls drawn as an architect would: each wall piece's two faces and the jambs of its floor-level
    openings, as plan lines ``(layer, x0, y0, x1, y1)`` – for tests and to show a workshop as a plan."""
    T = W._Topo(ws)
    out = []
    for wid, mine in T.of_wall.items():
        w = T.walls[wid]
        for j in mine:
            s = T.segs[j]
            la, ra, lb, rb = W._ends(s)
            holes = sorted((h[0], h[1]) for h in W._wall_holes(T, w, T.H[wid]) if h[2] <= 1e-6) if len(mine) == 1 else []
            for lo0, hi0, pa, pb in ((la, lb, s.LA, s.LB), (ra, rb, s.RA, s.RB)):
                cuts = [lo0] + [c for h in holes for c in h] + [hi0]
                for k in range(0, len(cuts), 2):
                    a, b = cuts[k], cuts[k + 1]
                    if b - a > 1e-6:
                        t0, t1 = (a - lo0) / (hi0 - lo0), (b - lo0) / (hi0 - lo0)
                        out.append((layer, pa[0] + (pb[0] - pa[0]) * t0, pa[1] + (pb[1] - pa[1]) * t0,
                                    pa[0] + (pb[0] - pa[0]) * t1, pa[1] + (pb[1] - pa[1]) * t1))
            for h in holes:
                for c in h:
                    x, y = s.ax + s.dx * c, s.ay + s.dy * c
                    out.append((layer, x - s.dy * s.h, y + s.dx * s.h, x + s.dy * s.h, y - s.dx * s.h))
    return out
