"""What a motorway, a slip road and a bridge look like (task 0629e): the ribbon of a road whose edges vary along it, guard
rails, and a deck with its beams, railings, piers and abutments. No Blender, nothing saved: all of it follows from a line,
heights and edges (``core/road_interchange.py`` for an interchange, ``core/roads.py`` for a motorway and a bridge).

- ``Strip`` – a stretch of one-way or two-way road: a line, heights along it, the two edges along it, the lines painted on
  it, its stretches on a deck. ``locate`` finds points in it, ``ribbon`` draws it.
- ``deck`` – the bridge under a stretch: a slab ``DECK`` m deep with edge beams, a railing, an abutment at both ends, piers
  where a road below has room for them.
- ``rail`` – a guard rail along points. ``Mesh`` collects faces; colours for what is painted (steel, concrete is a look).

Offsets are ``+`` to the left of the line's direction and turned round where traffic drives on the left (``hand`` -1): a slip
road's inner edge is always beside the motorway."""

from __future__ import annotations

import math

import numpy as np

# (the sizes stand before the imports: ``roads`` brings ``road_interchange`` along, which reads them, whoever is asked first)
# half the motorway: reserve, inner strip, two lanes, hard shoulder
RES, STRIP, LANE, HARD = 2.0, 0.6, 3.6, 3.3
L1 = RES + STRIP                       # the inner lane's left edge
LE = L1 + 2 * LANE                     # the outer lane's outer edge: a slip road's lane starts here
HALF = LE + HARD                       # 13.1
SLIP = 2.8                             # from a slip road's line to its lane's inner edge; half of it where it meets a junction
SLIP_LANE = 3.6
VERGE = 1.5                            # m beside the pavement before a bank (> a 1 m ground cell's diagonal)
DECK = 1.2                             # m: a bridge's depth
HEAD = 5.5                             # m free under a bridge at least
UP = HEAD + DECK + 0.2                 # 6.9 m from road to road
BANK = 2.0                             # a bank's slope, also the one under a deck's ends: 1 : 2
MAT_WHITE = 3
MAT_CONCRETE = 9                       # a bridge's (the slot after a junction's own nine)
TRACK_AT = 2.0                         # the uv across a lane: this + m from its middle (the asphalt's look draws the wheels' tracks)
DASH = (3.0, 9.0)                      # m: a lane line's dash and gap
BLOCK = (3.0, 3.0)                     # … a slip lane's block line
BEAM, BEAM_UP, BEAM_DOWN = 0.75, 0.12, 0.45
RAIL_AT = 0.75                         # m from the asphalt's edge to a guard rail's posts: its face 0.62 off (``interchange_rules.ACROSS``)
RAILING_AT = 0.65                      # … to a bridge's railing: its bars 0.60 off
CONCRETE = (0.36, 0.355, 0.34)
PIER = 0.5                             # m: half a pier


def lanes_edge(n: int = 2) -> float:
    """The outer lane's outer edge of a motorway with ``n`` lanes each way (task 0629f; two: ``LE``)."""
    return L1 + n * LANE


def lanes_of(road) -> int:
    """A motorway's lanes each way: 2 to 4."""
    return min(max(int(road.lanes) // 2, 2), 4)


def motorway_width(n: int) -> float:
    return round(2.0 * (lanes_edge(n) + HARD), 3)

from . import roads as R  # noqa: E402
from . import road_look as L  # noqa: E402
from . import terrain as T  # noqa: E402


def dashes(s0: float, s1: float, on: float, off: float) -> np.ndarray:
    """(N x 2) stretches of a broken line, whole ones only, the same wherever the road starts being drawn."""
    n = int(math.floor((s1 - s0 + off) / (on + off) + 1e-9))
    if n <= 0:
        return np.zeros((0, 2))
    a = s0 + 0.5 * (s1 - s0 - n * (on + off) + off) + np.arange(n) * (on + off)
    return np.column_stack([a, a + on])


def _on(spans: np.ndarray, s: np.ndarray) -> np.ndarray:
    out = np.zeros(s.shape, bool)
    if len(spans):
        i = np.searchsorted(spans[:, 0], s, side="right") - 1
        out = (i >= 0) & (s < spans[np.maximum(i, 0), 1])
    return out


class Mesh:
    """Points and faces put together, as ``roads.mesh`` returns them."""

    def __init__(self):
        self.V, self.Q, self.QM, self.F, self.FM, self.UV, self.C, self.W = [], [], [], [], [], [], [], []
        self.n = 0

    def points(self, P, uv=None, colour=None, wear=0.0) -> int:
        P = np.asarray(P, float).reshape(-1, 3)
        base = self.n
        self.V.append(P)
        self.UV.append(P[:, :2] if uv is None else np.asarray(uv, float).reshape(-1, 2))
        self.C.append(np.zeros((len(P), 3)) if colour is None else np.broadcast_to(np.asarray(colour, float), (len(P), 3)))
        self.W.append(np.broadcast_to(np.asarray(wear, float), (len(P),)))
        self.n += len(P)
        return base

    def quads(self, F, mat):
        F = np.asarray(F, np.int64).reshape(-1, 4)
        self.Q.append(F)
        self.QM.append(np.broadcast_to(np.asarray(mat, np.int64), (len(F),)))

    def tris(self, F, mat):
        F = np.asarray(F, np.int64).reshape(-1, 3)
        self.F.append(F)
        self.FM.append(np.full(len(F), mat, np.int64))

    def sweep(self, rings: np.ndarray, mat, colour=None, caps: bool = True, uv=None):
        """``rings`` (n x m x 3): a closed cross-section of m points (clockwise seen along the way = faces out) swept on."""
        n, m = rings.shape[:2]
        b = self.points(rings, uv, colour)
        i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij")
        i, j = i.ravel(), j.ravel()
        k = (j + 1) % m
        self.quads(b + np.column_stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j]), mat)
        if caps:
            q = np.arange(1, m - 1)
            self.tris(b + np.column_stack([np.zeros_like(q), q + 1, q]), mat)
            self.tris(b + (n - 1) * m + np.column_stack([np.zeros_like(q), q, q + 1]), mat)

    def arrays(self) -> dict | None:
        if not self.n:
            return None

        def put(rows, w, kind):
            return np.concatenate(rows) if rows else np.zeros((0, w) if w else 0, kind)
        return {"co": np.vstack(self.V), "faces": put(self.Q, 4, np.int64), "mat": put(self.QM, 0, np.int64),
                "tris": put(self.F, 3, np.int64), "tri_mat": put(self.FM, 0, np.int64), "uv": np.vstack(self.UV),
                "mark": np.zeros(self.n), "colour": np.vstack(self.C), "wear": np.concatenate(self.W)}


class Strip:
    """A stretch of road. ``line`` answers as ``path_c2.Line`` (``s``, ``xy``, ``t``, ``k``, ``at``); ``h`` heights at ``line.s``
    (m over the plane it lies on), ``left`` / ``right`` its edges there (m from the line, in driving terms: see ``hand``);
    ``kind`` "dual" (two carriageways), "slip" (one lane, one way) or "road"; ``decks`` = [(s0, s1, does it end at s0, at s1)]
    (else the bridge goes on under the next strip); ``span`` = the piece of the
    line that is this strip's; ``ends`` = is there bank past its start / end (else something goes on there)."""

    def __init__(self, name, line, h, left, right, kind="slip", hand=1.0, decks=(), span=None, ends=(False, False), **marks):
        n = len(line.s)
        self.name, self.line, self.kind, self.hand = name, line, kind, float(hand)
        self.decks = [tuple(d) if len(d) == 4 else (*d, True, True) for d in decks]
        self.s, self.xy, self.t = line.s, line.xy, line.t
        self.k = np.asarray(line.k, float)
        self.h = np.broadcast_to(np.asarray(h, float), (n,)).copy()
        self.left = np.broadcast_to(np.asarray(left, float), (n,)).copy()
        self.right = np.broadcast_to(np.asarray(right, float), (n,)).copy()
        self.span = (0.0, float(line.length)) if span is None else (float(span[0]), float(span[1]))
        self.ends = ends
        self.marks = marks
        self.lows = []                 # what its decks pass over: (x, y, dir x, dir y, height, room in the middle)
        self.depth = DECK              # m from its road to a deck's underside
        self.piers = None              # [(station, columns N x 2, foot, way (dx, dy))] worked out already (``foot`` over its plane), instead of ``lows``
        self._boxes = None

    # ---- reading ------------------------------------------------------------------------------------------------------
    def part(self, a: float, b: float) -> "Strip":
        """The same strip between two stations; past a cut the other part goes on."""
        q = object.__new__(Strip)
        q.__dict__.update(self.__dict__)
        q.span, q._boxes = (a, b), None
        q.ends = (self.ends[0] and a <= self.span[0], self.ends[1] and b >= self.span[1])
        q.decks = [(max(x, a), min(y, b), e and x >= a, f and y <= b) for x, y, e, f in self.decks if min(y, b) > max(x, a)]
        q.lows = self.lows if q.decks else []
        return q

    def of(self, what: str, s):
        return np.interp(s, self.s, getattr(self, what))

    def edge(self, s, o):
        """The pavement's edge on the side of ``o`` (m from the line, > 0)."""
        l, r = self.of("left", s), self.of("right", s)
        e = np.where(o >= 0, l, r)
        if (np.minimum(l, r) < 0).any():                     # it starts beside its own line (a slip road out of a slip road):
            e = np.where(np.minimum(l, r) < 0, np.abs(o) - np.maximum(o - l, -o - r), e)      # |o| - e stays the way outside it
        return e

    def on_deck(self, s) -> np.ndarray:
        out = np.zeros(np.shape(s), bool)
        for a, b, e, f in self.decks:
            out |= (s > a if e else s >= a - 1e-6) & (s < b if f else s <= b + 1e-6)
        return out

    def beside(self, s, o) -> np.ndarray:
        """Does another pavement go on past this edge there (a slip road beside the motorway)?"""
        s, left = np.asarray(s, float), np.asarray(o) >= 0
        out = np.zeros(s.shape, bool)
        for a, b, *_ in self.marks.get("beside", ()):
            out |= left & (s >= a) & (s <= b)
        for side, m in (("open_left", left), ("open_right", ~left)):
            for a, b in self.marks.get(side, ()):
                out |= m & (s >= a) & (s <= b)
        return out

    def place(self, s, o) -> np.ndarray:
        """(N x 2) points at stations and offsets (in driving terms); past an end straight on."""
        s = np.asarray(s, float)
        o = np.broadcast_to(np.asarray(o, float), s.shape) * self.hand
        c, t, _k = self.line.at(s)
        ex = s - np.clip(s, 0.0, self.line.length)
        return np.column_stack([c[:, 0] + t[:, 0] * ex - t[:, 1] * o, c[:, 1] + t[:, 1] * ex + t[:, 0] * o])

    @property
    def wide(self) -> float:
        return float(max(self.left.max(), self.right.max()))

    def boxes(self) -> list:
        """[(first point, last point, box)] of pieces of about 32 m."""
        if self._boxes is None:
            i0 = max(int(np.searchsorted(self.s, self.span[0], side="right")) - 1, 0)
            i1 = min(int(np.searchsorted(self.s, self.span[1], side="left")), len(self.s) - 1)
            out, a = [], i0
            while a < i1:
                b = a + 1
                while b < i1 and self.s[b] - self.s[a] < 32.0:
                    b += 1
                P = self.xy[a:b + 1]
                out.append((a, b, (*P.min(0), *P.max(0))))
                a = b
            self._boxes = out
        return self._boxes

    def locate(self, x, y, far: float):
        """(the points within ``far`` m as indices, station, offset in driving terms, m past an end) for flat arrays."""
        best = np.full(x.shape, far * far)
        s = np.full(x.shape, np.nan)
        if not x.size:
            return np.zeros(0, np.int64), *(np.zeros(0),) * 3
        x0, x1, y0, y1 = x.min(), x.max(), y.min(), y.max()
        mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        near = [w for w in self.boxes() if not (w[2][0] - far > x1 or w[2][2] + far < x0 or w[2][1] - far > y1 or w[2][3] + far < y0)]
        near.sort(key=lambda w: max(w[2][0] - mx, mx - w[2][2], 0.0) ** 2 + max(w[2][1] - my, my - w[2][3], 0.0) ** 2)
        for a, b, q in near:                              # (the nearest first: a box further off than what a point has is not asked)
            ox, oy = np.abs(x - 0.5 * (q[0] + q[2])) - 0.5 * (q[2] - q[0]), np.abs(y - 0.5 * (q[1] + q[3])) - 0.5 * (q[3] - q[1])
            np.maximum(ox, 0.0, out=ox)
            np.maximum(oy, 0.0, out=oy)
            n = np.nonzero(ox * ox + oy * oy <= best)[0]
            if not len(n):
                continue
            c = np.arange(a, b, max(1, (b - a) // 8))          # (chords of about 4 m: onto the bend itself below)
            e = np.append(c[1:], b)
            P, D = self.xy[c], self.xy[e] - self.xy[c]
            px, py = x[n][:, None] - P[None, :, 0], y[n][:, None] - P[None, :, 1]
            u = np.minimum(np.maximum((px * D[:, 0] + py * D[:, 1]) / (D * D).sum(1), 0.0), 1.0)
            px, py = px - u * D[:, 0], py - u * D[:, 1]
            d2 = px * px + py * py
            j = d2.argmin(1)
            i = np.arange(len(n))
            d2, u = d2[i, j], u[i, j]
            m = d2 < best[n]
            j = j[m]
            best[n[m]], s[n[m]] = d2[m], self.s[c[j]] + u[m] * (self.s[e[j]] - self.s[c[j]])
        n = np.nonzero(np.isfinite(s))[0]
        s = s[n]
        X, Y = x[n], y[n]
        go = np.arange(len(n))
        for _ in range(3):                                # onto the bend itself: the points that still move
            q = s[go]
            c, t, k = self.line.at(q)
            vx, vy = X[go] - c[:, 0], Y[go] - c[:, 1]
            o = t[:, 0] * vy - t[:, 1] * vx
            ds = (vx * t[:, 0] + vy * t[:, 1]) / np.maximum(1.0 - k * o, 0.2) * ((q >= 0) & (q <= self.line.length))
            s[go] = q + ds
            go = go[np.abs(ds) >= 1e-4]
            if not len(go):
                break
        a, b = self.span
        sc = np.clip(s, a, b)
        c, t, _k = self.line.at(sc)
        vx, vy = X - c[:, 0], Y - c[:, 1]
        o = t[:, 0] * vy - t[:, 1] * vx
        over = np.maximum(np.where(sc <= a, -1.0, np.where(sc >= b, 1.0, 0.0)) * (vx * t[:, 0] + vy * t[:, 1]), 0.0)
        return n, sc, o * self.hand, over

    # ---- drawing ------------------------------------------------------------------------------------------------------
    def rows(self, more=(), fine: float | None = None) -> np.ndarray:
        """Stations of the ribbon's rows: closer where it bends."""
        a, b = self.span
        out, s = [a], a
        while s < b - 1e-6:
            k = float(np.abs(np.interp([s, s + 4.0], self.s, self.k)).max())
            s = min(s + (fine or (2.0 if k > 1 / 400.0 else 4.0)), b)
            out.append(s)
        ends = [v for d in self.decks for v in d[:2]]
        for side in ("left", "right"):                       # where the edge itself has a corner (a slip road leaves)
            w = np.broadcast_to(np.asarray(self.of(side, self.s), float), self.s.shape)
            slope = np.diff(w) / np.maximum(np.diff(self.s), 1e-9)
            ends += list(self.s[1:-1][np.abs(np.diff(slope)) > 0.02])
        r = np.unique(np.concatenate([np.array(out), np.asarray(ends, float), *[np.asarray(m, float).ravel() for m in more]]))
        r = r[(r >= a) & (r <= b)]
        return r[np.concatenate([[True], np.diff(r) > 1e-3])]

    def columns(self) -> list:
        """[(the offset at stations s, what lies left of it)]: a look, or (look, where it is painted white)."""
        A, f = R.MAT_ASPHALT, self.of
        lo, hi = self.span
        every = np.array([[lo - 1.0, hi + 1.0]])
        mk = self.marks

        def cap(v, s, side):
            return np.minimum(v, f(side, s))
        if self.kind == "slip":
            par = mk.get("beside", ())                      # beside the motorway: a broken line, else a solid one
            solid = every
            for p in par:
                solid = np.array([q for u, v in solid for q in ((u, min(v, p[0])), (max(u, p[1]), v)) if q[1] > q[0]]).reshape(-1, 2)
            left = np.vstack([solid, *(dashes(p[2], p[3], *BLOCK) for p in par)]) if len(par) else solid
            left = left[np.argsort(left[:, 0])] if len(left) else left

            def lane(s):                                    # the outer line: one lane from the inner edge, less in a taper
                w = np.interp(s, *mk["lane"]) if "lane" in mk else np.full(np.shape(s), SLIP_LANE)
                return np.full(np.shape(s), SLIP) - w
            right = every
            for a, b in mk.get("open_right", ()):           # (where another slip road leaves or joins)
                right = np.array([q for u, v in right for q in ((u, min(v, a)), (max(u, b), v)) if q[1] > q[0]]).reshape(-1, 2)
            return [(lambda s: -f("right", s), A), (lambda s: np.maximum(lane(s) - 0.15, -f("right", s)), (A, right)),
                    (lambda s: np.maximum(lane(s), -f("right", s)), A), (lambda s: np.full(np.shape(s), SLIP - SLIP_LANE / 2), A),
                    (lambda s: np.full(np.shape(s), SLIP - 0.3), (A, left)), (lambda s: np.full(np.shape(s), SLIP), A),
                    (lambda s: f("left", s), None)]
        if self.kind == "ring":                              # one way, two lanes (a large roundabout)
            right = every
            for a, b in mk.get("open_right", ()):
                right = np.array([q for u, v in right for q in ((u, min(v, a)), (max(u, b), v)) if q[1] > q[0]]).reshape(-1, 2)
            gap = np.vstack([dashes(max(a, lo), min(b, hi), 1.0, 1.0) for a, b in mk.get("open_right", ())
                             if min(b, hi) > max(a, lo)] or [np.zeros((0, 2))])
            line = np.vstack([right, gap])
            line = line[np.argsort(line[:, 0])]
            return [(lambda s: -f("right", s), A), (lambda s: -f("right", s) + 0.30, (A, line)), (lambda s: -f("right", s) + 0.45, A),
                    (lambda s: -0.5 * f("right", s), A), (lambda s: np.full(np.shape(s), -0.06), (A, dashes(lo, hi, 3.0, 3.0))),
                    (lambda s: np.full(np.shape(s), 0.06), A), (lambda s: 0.5 * f("left", s), A),
                    (lambda s: f("left", s) - 0.45, (A, every)), (lambda s: f("left", s) - 0.30, A), (lambda s: f("left", s), None)]
        if self.kind == "park":                              # a service area's car park: plain asphalt, its bays are laid on it
            return [(lambda s: -f("right", s), A), (lambda s: np.zeros(np.shape(s)), A), (lambda s: f("left", s), None)]
        if self.kind == "road":
            mid = dashes(lo, hi, *DASH)
            return [(lambda s: -f("right", s), A), (lambda s: -f("right", s) + 0.15, (A, every)),
                    (lambda s: -f("right", s) + 0.30, A), (lambda s: -0.5 * f("right", s), A), (lambda s: np.full(np.shape(s), -0.06), (A, mid)),
                    (lambda s: np.full(np.shape(s), 0.06), A), (lambda s: 0.5 * f("left", s), A), (lambda s: f("left", s) - 0.30, (A, every)),
                    (lambda s: f("left", s) - 0.15, A), (lambda s: f("left", s), None)]

        def res(s):
            return np.interp(s, *mk["reserve"]) if "reserve" in mk else np.full(np.shape(s), RES)

        def second(s):                                       # how much of the second lane there is
            return np.interp(s, *mk["lanes"]) if "lanes" in mk else np.ones(np.shape(s))

        more = int(mk.get("n", 2)) - 1                       # the lanes beside the fast one

        def lane1(s):
            return res(s) + STRIP + LANE

        def outer(s):
            return lane1(s) + more * LANE * second(s)

        def lane(s, i, side, sg, d=0.0):                      # the line after lane ``i``
            return sg * cap(lane1(s) + (i - 1) * LANE * second(s) + d, s, side)
        ds = dashes(lo, hi, *DASH)
        ds = ds[second(0.5 * (ds[:, 0] + ds[:, 1])) > 0.98] if len(ds) else ds
        line = {}
        for side in ("left", "right"):                       # its outer line makes way where a slip road runs beside it
            v = every
            for a, b in mk.get("open_" + side, ()):
                v = np.array([q for u, w in v for q in ((u, min(w, a)), (max(u, b), w)) if q[1] > q[0]]).reshape(-1, 2)
            line[side] = v
        G = L.MAT_GRASS if mk.get("green", True) else R.MAT_WALK

        def half(side, sg):
            mid = []
            for i in range(1, more + 1):
                mid += [(lambda s, i=i: lane(s, i, side, sg, -0.075), (A, ds)), (lambda s, i=i: lane(s, i, side, sg, 0.075), A),
                        (lambda s, i=i: 0.5 * (lane(s, i, side, sg) + lane(s, i + 1, side, sg)), A)]
            return [(lambda s: sg * res(s), A), (lambda s: sg * (res(s) + STRIP - 0.2), (A, every)),
                    (lambda s: sg * (res(s) + STRIP), A), (lambda s: sg * (lane1(s) - 0.5 * LANE), A), *mid,
                    (lambda s: sg * cap(outer(s), s, side), (A, line[side])),
                    (lambda s: sg * cap(outer(s) + 0.2, s, side), A), (lambda s: sg * f(side, s), None)]
        left, right = half("left", 1.0), half("right", -1.0)
        back = [(right[i][0], right[i - 1][1]) for i in range(len(right) - 1, 0, -1)] + [(right[0][0], G)]
        return back + left

    def _middles(self, s) -> list:
        """The offsets of its lanes' middles at stations ``s``."""
        f, mk = self.of, self.marks
        if self.kind == "slip":
            return [np.full(np.shape(s), SLIP - SLIP_LANE / 2)]
        if self.kind in ("road", "ring"):
            return [0.5 * f("left", s), -0.5 * f("right", s)]
        if self.kind == "park":
            return [np.zeros(np.shape(s))]
        res = np.interp(s, *mk["reserve"]) if "reserve" in mk else np.full(np.shape(s), RES)
        two = np.interp(s, *mk["lanes"]) if "lanes" in mk else np.ones(np.shape(s))
        a = res + STRIP + 0.5 * LANE
        out = [a, -a]
        for i in range(1, int(mk.get("n", 2))):
            b = np.where(two > 0.5, res + STRIP + LANE * (0.5 + (i - 0.5) * two + 0.5), a)
            out += [b, -b]
        return out

    def ribbon(self, M: Mesh, z) -> None:
        """Its faces into ``M``; ``z(s, o, P)`` = the height drawn at stations, offsets and points."""
        cols = self.columns()
        spans = [c[1][1] for c in cols if isinstance(c[1], tuple)]
        far = [np.clip(v, *self.span) for v in spans if len(v)]
        s = self.rows([*far, *[np.asarray(v[0]) for v in self.marks.values() if isinstance(v, tuple) and len(v) == 2
                               and np.ndim(v[0]) == 1]])
        n, m = len(s), len(cols)
        O = np.column_stack([np.asarray(c[0](s), float) for c in cols])
        O = np.maximum.accumulate(O, axis=1)
        P = np.stack([self.place(s, O[:, j]) for j in range(m)], 1)
        Z = np.stack([z(s, O[:, j], P[:, j]) for j in range(m)], 1)
        off = np.min([np.abs(O - c[:, None]) for c in self._middles(s)], axis=0)
        wear = np.ones(n)
        for v in self.marks.get("fade", ()):                 # (no wheel tracks into a roundabout or a crossing)
            wear = np.minimum(wear, T.smoothstep(0.0, 9.0, np.abs(s - v)))
        b = M.points(np.concatenate([P, Z[..., None]], -1),
                     np.stack([TRACK_AT + off, np.broadcast_to(s[:, None], O.shape)], -1), None, np.repeat(wear, m))
        i = np.arange(n - 1)
        mid = 0.5 * (s[1:] + s[:-1])
        deck = self.on_deck(mid)
        for j in range(m - 1):
            what = cols[j][1]
            mat = np.full(n - 1, what[0] if isinstance(what, tuple) else what)
            if isinstance(what, tuple):
                mat = np.where(_on(what[1], mid), MAT_WHITE, mat)
            elif what == L.MAT_GRASS:                        # no grass on a bridge
                mat = np.where(deck, R.MAT_WALK, mat)
            keep = (O[1:, j + 1] - O[1:, j] > 1e-6) | (O[:-1, j + 1] - O[:-1, j] > 1e-6)
            q = b + np.column_stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j])[keep]
            M.quads(q[:, ::-1] if self.hand > 0 else q, mat[keep])


def _runs(m: np.ndarray) -> list:
    """[(first, last)] of the stretches of ``m`` that are True (two or more in a row)."""
    e = np.diff(np.concatenate([[0], m.astype(int), [0]]))
    return [(a, b - 1) for a, b in zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0]) if b - a >= 2]


def _frames(P: np.ndarray) -> tuple:
    """Unit directions along the points (level) and to their left."""
    d = np.gradient(P[:, :2], axis=0)
    d = d / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    return d, np.column_stack([-d[:, 1], d[:, 0]])


def _tube(M: Mesh, P: np.ndarray, prof, colour) -> None:
    """A profile [(to the left, up)] swept along points."""
    _d, n = _frames(P)
    pr = np.asarray(prof, float)
    ring = np.empty((len(P), len(pr), 3))
    ring[..., :2] = P[:, None, :2] + n[:, None, :] * pr[None, :, 0, None]
    ring[..., 2] = P[:, None, 2] + pr[None, :, 1]
    M.sweep(ring, L.MAT_PAINT, colour)


def _box(cx, cz, w, h):
    return [(cx - w / 2, cz - h / 2), (cx - w / 2, cz + h / 2), (cx + w / 2, cz + h / 2), (cx + w / 2, cz - h / 2)]


def _posts(M: Mesh, P: np.ndarray, every: float, w: float, d: float, h: float, down: float, colour) -> None:
    """Square posts ``every`` m along points."""
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))])
    n = max(int(run[-1] / every), 1)
    at = (np.arange(n + 1)) * run[-1] / n
    C = np.column_stack([np.interp(at, run, P[:, i]) for i in range(3)])
    dv, nv = _frames(P)
    i = np.minimum(np.searchsorted(run, at), len(P) - 1)
    a, b = dv[i] * d / 2, nv[i] * w / 2
    c = np.stack([-a - b, -a + b, a + b, a - b], 1)
    base = np.concatenate([C[:, None, :2] + c, np.repeat(C[:, None, 2:] - down, 4, 1)], -1)
    top = base.copy()
    top[..., 2] += down + h
    k = M.points(np.concatenate([base, top], 1), None, colour)
    q = np.array([(1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4), (5, 4, 7, 6)])
    M.quads((k + np.arange(len(C))[:, None, None] * 8 + q[None]).reshape(-1, 4), L.MAT_PAINT)


def rail(M: Mesh, P: np.ndarray, both: bool = False, side: float = 1.0) -> None:
    """A steel guard rail along points on the ground; its beam on the ``side`` (+ = left) facing the road, or on both."""
    if len(P) < 2:
        return
    _posts(M, P, 4.0, 0.10, 0.06, 0.72, 0.3, L.STEEL)
    for sg in ((1.0, -1.0) if both else (side,)):
        x = sg * 0.05
        prof = [(x, 0.44), (x + sg * 0.08, 0.50), (x + sg * 0.02, 0.60), (x + sg * 0.08, 0.70), (x, 0.76)]
        _tube(M, P, prof if sg < 0 else prof[::-1], L.STEEL)


def railing(M: Mesh, P: np.ndarray) -> None:
    """A bridge's railing: posts and three bars."""
    if len(P) < 2:
        return
    _posts(M, P, 2.0, 0.08, 0.08, 1.1, 0.0, L.STEEL)
    for z, w in ((0.40, 0.05), (0.72, 0.05), (1.08, 0.10)):
        _tube(M, P, _box(0.0, z, w, w)[::-1], L.STEEL)


def half_deck(low_half: float, sin: float = 1.0, wide: float = 0.0, up: float = UP) -> float:
    """How far a bridge reaches each side of the middle of a road below: past that road (its half with the verge) and the
    slopes under the deck's ends; longer where they cross at a slant (``sin``), for a road ``wide`` m to its edge."""
    cos = math.sqrt(max(1.0 - sin * sin, 0.0))
    return (low_half + BANK * (up - DECK) + 0.3 + wide * cos) / max(sin, 0.2)


def slope_under(ze, into, d, free=1.0, depth=DECK):
    """The ground under a bridge ``into`` m past its end, ``d`` m outside the road's edge (< 0: under the deck): 1 : 2 down from
    the deck's underside; beside it the approach's bank rounds off (where nothing else goes on there: ``free``)."""
    side = T.smoothstep(BEAM, 2.6, d) * np.maximum(1.0 - into / 6.0, 0.0) * free
    return ze - depth * (1.0 - side) - (into + np.maximum(d - VERGE, 0.0)) / BANK


def deck(M: Mesh, st: Strip, s0: float, s1: float, z, beside=None, lows=(), ends=(True, True)) -> None:
    """The bridge under ``st`` from ``s0`` to ``s1``: ``z(s, o, P)`` = the road's surface; ``beside(P, s)`` = points (at stations ``s``) where another
    pavement goes on (no beam, no railing there); ``lows`` = [(x, y, dir x, dir y, height, half the room in the middle)] roads
    below; ``ends``: does the bridge end there, on an abutment."""
    deep = st.depth
    n = max(3, int(math.ceil((s1 - s0) / 4.0)) + 1)
    s = np.linspace(s0, s1, n)
    E = {sg: st.of("left" if sg > 0 else "right", s) for sg in (1.0, -1.0)}
    free = {}
    for sg in (1.0, -1.0):
        P = st.place(s, sg * (E[sg] + 0.8))
        free[sg] = np.ones(n, bool) if beside is None else ~beside(P, s)
    w = {sg: np.where(free[sg], BEAM, 0.0) for sg in E}
    u = {sg: np.where(free[sg], BEAM_UP, -0.02) for sg in E}
    d = {sg: np.where(free[sg], BEAM_DOWN, deep) for sg in E}
    inn = {sg: np.where(free[sg], 1.2, 0.0) for sg in E}

    def ring(rows):                                          # (offset, over the road) round the cross-section
        return [(-E[-1.0] - w[-1.0], u[-1.0]), (-E[-1.0] - w[-1.0], -d[-1.0]), (-E[-1.0] + inn[-1.0], np.full(n, -deep)),
                (E[1.0] - inn[1.0], np.full(n, -deep)), (E[1.0] + w[1.0], -d[1.0]), (E[1.0] + w[1.0], u[1.0]),
                (E[1.0], u[1.0]), (E[1.0], np.full(n, -0.02)), (-E[-1.0], np.full(n, -0.02)), (-E[-1.0], u[-1.0])]
    pts = ring(s)
    rings = np.empty((n, len(pts), 3))
    for j, (o, up) in enumerate(pts):
        P = st.place(s, o)
        rings[:, j, :2] = P
        rings[:, j, 2] = z(s, np.clip(o, -E[-1.0], E[1.0]), P) + up
    along = np.concatenate([[0.0], np.cumsum([math.hypot(pts[j + 1][0][0] - pts[j][0][0], pts[j + 1][1][0] - pts[j][1][0])
                                             for j in range(len(pts) - 1)])])
    uv = np.stack([np.broadcast_to(along[None], (n, len(pts))), np.broadcast_to(s[:, None], (n, len(pts)))], -1)
    M.sweep(rings if st.hand > 0 else rings[:, ::-1], MAT_CONCRETE, CONCRETE, uv=uv if st.hand > 0 else uv[:, ::-1])
    for sg in (1.0, -1.0):
        for a, b in _runs(free[sg]):
            o = sg * (E[sg][a:b + 1] + RAILING_AT)
            P = st.place(s[a:b + 1], o)
            railing(M, np.column_stack([P, z(s[a:b + 1], np.clip(o, -E[-1.0][a:b + 1], E[1.0][a:b + 1]), P) + BEAM_UP]))
    for at, way, on in ((s0, -1.0, ends[0]), (s1, 1.0, ends[1])):   # an abutment, its side walls beside the road
        if not on:
            continue
        i = 0 if way < 0 else -1
        o0, o1 = -(E[-1.0][i] + w[-1.0][i]), E[1.0][i] + w[1.0][i]
        ss = np.array([at - way * 0.9, at + way * 1.4])
        zt = float(z(np.array([at]), np.zeros(1), st.place(np.array([at]), 0.0))[0])
        q = np.array([[st.place(ss[k:k + 1], o)[0] for o in (o0, o1)] for k in (0, 1)])
        corners = [q[0, 0], q[0, 1], q[1, 1], q[1, 0]]
        low = zt - deep - 2.2
        _block(M, corners, low, [zt - deep + 0.05, zt - deep + 0.05, zt - 0.03, zt - 0.03])
    if st.piers is not None:                                 # worked out for the whole layout: they stand on no road
        for at, C, foot, way in st.piers:
            if s0 < at < s1:
                _nq, cs, co, _a = st.locate(C[:, 0], C[:, 1], 60.0)
                if len(cs) == len(C):
                    top = z(np.full(len(C), at), co, C)     # (``foot``: over the plane the road lies on)
                    _pier(M, C, top - deep, top - st.of("h", at) + foot, way)
        return
    for x, y, dx, dy, zl, room in lows:                      # piers beside or between the carriageways below
        if room < 0.9:
            continue
        nn, sc, o, over = st.locate(np.array([x]), np.array([y]), 60.0)
        if not len(nn) or over[0] > 0 or not s0 + 3.0 < sc[0] < s1 - 3.0:
            continue
        _c, t, _k = st.line.at(sc)
        sin = max(abs(float(t[0, 0] * dy - t[0, 1] * dx)), 0.2)
        sg = 1.0 if float(t[0, 0] * dy - t[0, 1] * dx) * st.hand > 0 else -1.0     # along the road below = to the left?
        lo, hi = -st.of("right", sc)[0] + 0.9, st.of("left", sc)[0] - 0.9
        m = max(1, int(round((hi - lo) / 7.0)))
        os = np.linspace(lo, hi, m + 1) if m > 1 else np.array([lo + 0.2 * (hi - lo), hi - 0.2 * (hi - lo)])
        C = np.array([(x + dx * (v - o[0]) / sin * sg, y + dy * (v - o[0]) / sin * sg) for v in os])
        nq, cs, co, _a = st.locate(C[:, 0], C[:, 1], 60.0)
        if len(nq) < len(C):
            continue
        zt = z(cs, co, C) - deep
        _pier(M, C, zt, np.full(len(C), zl - 0.5), np.array([dx, dy]) * sg)


def _pier(M: Mesh, C, tops, foot, way) -> None:
    """Round columns on ``C`` (N x 2) from ``foot`` up to a crossbeam under the deck's underside (``tops``); ``way`` = the
    crossbeam's direction. One column alone carries a hammer head."""
    a = np.arange(16) * (2 * math.pi / 16)
    rr = PIER if len(C) > 1 else 0.8
    for (cx, cy), top, low in zip(C, tops, foot):
        ring_ = np.array([[[cx + rr * math.cos(-v), cy + rr * math.sin(-v), h] for v in a] for h in (low, top - 0.7)])
        M.sweep(ring_, MAT_CONCRETE, CONCRETE, caps=False,
                uv=np.array([[[v * rr, h] for v in a] for h in (0.0, top - low)]))
    e = np.asarray(way, float)
    A, B = C[0] - e * (0.8 if len(C) > 1 else 1.9), C[-1] + e * (0.8 if len(C) > 1 else 1.9)
    nv = np.array([-e[1], e[0]]) * (0.6 if len(C) > 1 else 0.9)
    top = float(tops.min())
    _block(M, [A - nv, B - nv, B + nv, A + nv], top - 0.8, [float(tops[0]) + 0.03, float(tops[-1]) + 0.03,
                                                          float(tops[-1]) + 0.03, float(tops[0]) + 0.03])


def _block(M: Mesh, corners, low: float, tops) -> None:
    """A concrete block on four corners (either way round)."""
    c = [np.asarray(p, float) for p in corners]
    tops = list(tops)
    if sum(c[i][0] * c[(i + 1) % 4][1] - c[(i + 1) % 4][0] * c[i][1] for i in range(4)) < 0:
        c, tops = c[::-1], tops[::-1]
    for i in range(4):                                       # (each side its own points: sharp corners, a look along it)
        k = (i + 1) % 4
        w = float(np.hypot(*(c[k] - c[i])))
        b = M.points([(*c[i], low), (*c[k], low), (*c[k], tops[k]), (*c[i], tops[i])],
                     [(0, low), (w, low), (w, tops[k]), (0, tops[i])], CONCRETE)
        M.quads([(b, b + 1, b + 2, b + 3)], MAT_CONCRETE)
    b = M.points([(*c[i], tops[i]) for i in range(4)], None, CONCRETE)
    M.quads([(b, b + 1, b + 2, b + 3)], MAT_CONCRETE)
    b = M.points([(*c[i], low) for i in range(4)], None, CONCRETE)
    M.quads([(b + 3, b + 2, b + 1, b)], MAT_CONCRETE)


# --------------------------------------------------------------------------------------------------------------------
# roads of the terrain: a motorway's ribbon, any road's bridges
# --------------------------------------------------------------------------------------------------------------------

def strip_of(road) -> Strip:
    """A road of ``core/roads.py`` as a strip."""
    ln = road.line()
    big = road.kind == R.MOTORWAY
    return Strip(road.id, ln, 0.0, road.edge, road.edge, "dual" if big else "road", 1.0 if road.drive == "right" else -1.0,
                 [d[:2] for d in road.decks], ends=(True, True), **({"n": lanes_of(road)} if big else {}))


def _high(road, t, q, o) -> np.ndarray:
    """Where the road's edge lies 2 m or more over the ground beside its bank."""
    P = road.place(q, np.full(q.shape, o + math.copysign(12.0, o)))
    x0, y0, x1, y1 = t.rect
    ground = t.height(np.clip(P[:, 0], x0, x1), np.clip(P[:, 1], y0, y1))
    return road.section(q, np.full(q.shape, o)) - ground > 2.0


def motorway(road, t=None) -> dict:
    """The motorway's ribbon with its reserve and guard rails, as ``roads.mesh`` gives it."""
    st, M = strip_of(road), Mesh()

    def z(s, o, P):
        own = road.section(s, o * st.hand)
        if t is None:
            return own + R.LIFT
        return np.where(road.on_deck(s), own, t.height_fine(P[:, 0], P[:, 1])) + R.LIFT
    st.ribbon(M, z)
    q = np.arange(0.0, road.line().length + 1e-6, 4.0)
    if len(q) > 1:
        P = st.place(q, 0.0)
        rail(M, np.column_stack([P, z(q, np.zeros(q.shape), P)]), both=True)
        if t is not None:
            _bank_rails(M, road, t, q)
    return M.arrays()


def _bank_rails(M: Mesh, road, t, q) -> None:
    for sg in (1.0, -1.0):
        o = sg * (road.edge + RAIL_AT)
        on = _high(road, t, q, o) & ~road.on_deck(q)
        P = road.place(q, np.full(q.shape, o))
        for a, b in _runs(on):
            rail(M, np.column_stack([P[a:b + 1], road.section(q[a:b + 1], np.full(b + 1 - a, o))]), side=-sg)


def bridges_of(road, t) -> dict | None:
    """A road's bridges with the guard rails before and after them."""
    if not road.decks or road.surface != "ribbon":
        return None
    st, M = strip_of(road), Mesh()
    lows = []
    for name in road.over:
        o = t.stamp(name)
        if not isinstance(o, R.Road):
            continue
        for h in R._segments_cross(R._thin(road), R._thin(o)):
            so, *_ = o.locate(h[None, 0], h[None, 1], far=1e9)
            c, d, _k = o.line().at(so)
            lows.append((c[0, 0], c[0, 1], d[0, 0], d[0, 1], float(o.z_centre(so)[0]), RES if o.kind == R.MOTORWAY else 0.0))
    for a, b, _z in road.decks:
        deck(M, st, a, b, lambda s, o, P: road.section(s, o * st.hand), lows=lows)
    if road.kind != R.MOTORWAY:
        near = np.arange(0.0, road.line().length, 4.0)
        near = near[np.min([np.minimum(np.abs(near - a), np.abs(near - b)) for a, b, _z in road.decks], axis=0) < 80.0]
        for q in np.split(near, np.nonzero(np.diff(near) > 4.5)[0] + 1):
            if len(q) > 1:
                _bank_rails(M, road, t, q)
    return M.arrays()


def drawn(t, st, rds=None) -> dict | None:
    """All that is drawn of a road or an interchange: its ribbon, with its bridges."""
    if isinstance(st, R.Road):
        m = R.mesh(st, rds if rds is not None else R.roads(t), t)
        if st.decks and m is not None:
            n = len(m["co"])
            m = merged([m, bridges_of(st, t)])
            m["ribbon"] = n                                  # (its points stand first)
        return m
    return merged(st.meshes(t))


def merged(parts: list) -> dict | None:
    """Several of ``roads.mesh``'s answers as one."""
    parts = [p for p in parts if p is not None]
    if len(parts) < 2:
        return parts[0] if parts else None
    at = np.cumsum([0] + [len(p["co"]) for p in parts])
    out = {"co": np.vstack([p["co"] for p in parts]), "uv": np.vstack([p["uv"] for p in parts]),
           "mark": np.concatenate([p["mark"] for p in parts]),
           "wear": np.concatenate([p.get("wear", np.zeros(len(p["co"]))) for p in parts]),
           "colour": np.vstack([p.get("colour", np.zeros((len(p["co"]), 3))) for p in parts])}
    for f, m, w in (("faces", "mat", 4), ("tris", "tri_mat", 3)):
        out[f] = np.vstack([p[f] + at[i] if f in p else np.zeros((0, w), np.int64) for i, p in enumerate(parts)])
        out[m] = np.concatenate([p[m] if m in p else np.zeros(0, np.int64) for p in parts])
    return out
