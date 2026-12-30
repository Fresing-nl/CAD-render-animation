"""What the bodies of working trucks are built from (task 0894b): drums rolled from plate, welded box beams, plates full of holes, chutes, dried concrete, gauges.

``Works`` = ``_special.Shop`` with these added; places are the same ``(d, y, z)``: d metres back from the body's front, z from the frame's upper edge. How to
build a body with it: ``tasks/0894/BODY-WAY.md``. The rule behind every tool: what is a step on the real thing is a step here – a weld seam stands proud, a
flange reaches past its web, a hole goes through, a dial lies behind its rim; nothing is a line on paint.

A **grid** is an array (rows, columns, 3) of points in metres (x forward, as ``kit``): ``turned`` makes one round an axis, ``trough`` one of a chute.
"""
from __future__ import annotations

import contextlib
import re

from ..chassis._steel import fewer
from ..kit import LEVEL, Part, auto_smooth
from ..parts import piece
from ._special import AXES, FRONT, FRAMES, SIDE, TOP, Door, Shop, circle, cross, loft, math, np, onto, plate, prism, rbox, rect, replace, revolve, rounded, solid, tube, turn

DOWN = math.pi                                                     # the angle of a turned thing's lowest line (0 = its top)


def noise(u, v, seed=1, octaves=3):
    """Smooth patches 0 … 1 over two arrays; the same for the same seed on every computer."""
    out, much = np.zeros(np.broadcast(u, v).shape), 0.0
    for k in range(octaves):
        a, c, w = u * 2 ** k, v * 2 ** k, .55 ** k
        i, j = np.floor(a).astype(int), np.floor(c).astype(int)
        f, g = a - i, c - j
        f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
        at = lambda p, q: (((p * 73856093) ^ (q * 19349663) ^ ((seed + 17 * k) * 83492791)) & 0xFFFF) * 40503 % 65536 / 65535.0           # noqa: E731, B023
        out += w * ((at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - g) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * g)
        much += w
    return out / much


def finer(G, m, n):
    """A grid with other numbers of rows and columns."""
    G = np.asarray(G, float)
    for k, c in ((0, m), (1, n)):
        t = np.linspace(0, G.shape[k] - 1, c)
        i = np.minimum(t.astype(int), G.shape[k] - 2)
        f = (t - i).reshape((-1, 1, 1) if k == 0 else (1, -1, 1))
        G = np.take(G, i, k) * (1 - f) + np.take(G, i + 1, k) * f
    return G


def normals(G, away=None):
    """The normals of a grid's points; ``away`` = they look away from this point, or from each row's own middle."""
    a, c = np.gradient(G, axis=0), np.gradient(G, axis=1)
    N = np.cross(a, c)
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)
    mid = G.mean(1, keepdims=True) if away is None else np.asarray(away, float)
    return -N if (N * (G - mid)).sum() < 0 else N


def faces(m, n, keep=None):
    """The triangles of a grid of points; ``keep`` = (m−1, n−1) which cells."""
    i = (np.arange(m - 1)[:, None] * n + np.arange(n - 1)[None])
    i = i.ravel() if keep is None else i[keep]
    return np.concatenate([np.stack([i, i + 1, i + n + 1], 1), np.stack([i, i + n + 1, i + n], 1)])


def facing(V, T, N):
    """The triangles turned so that they look where the normals do."""
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    return T[:, ::-1] if np.einsum("ij,ij->", c, N[T].mean(1)) < 0 else T


def skin(name, mat, G, N, node="body", angle=None):
    m, n = G.shape[:2]
    V, M = G.reshape(-1, 3), N.reshape(-1, 3)
    T = facing(V, faces(m, n), M)
    return Part(name, mat, V, T, M, node) if angle is None else Part(name, mat, *auto_smooth(V, T, angle), node)


class Bands:
    """A drum's second colour: ``lanes`` = [(from, to)] in shares of a turn that wind ``turns`` of a turn a metre, or ``rings`` = [(from, to)] metres along it."""

    def __init__(self, lanes=(), turns=0.0, rings=()):
        self.lanes, self.turns, self.rings = [(a % 1, a % 1 + b - a) for a, b in lanes], turns, list(rings)

    def on(self, a, s):
        q = (a / (2 * math.pi) - self.turns * s) % 1
        return any(b <= s <= c for b, c in self.rings) or any(b <= q + k <= c for b, c in self.lanes for k in (0, 1))

    def cut(self, a0, a1, s0, s1):
        """One flat of the drum cut along its bands: [(second colour?, corners (angle, along))]."""
        w, whole = 2 * math.pi * self.turns, [(a0, s0), (a1, s0), (a1, s1), (a0, s1)]
        if self.rings:
            z = sorted({s0, s1, *(q for r in self.rings for q in r if s0 < q < s1)})
            return [(self.on((a0 + a1) / 2, (p + q) / 2), [(a0, p), (a1, p), (a1, q), (a0, q)]) for p, q in zip(z, z[1:])]
        side = lambda p: p[0] - w * p[1]                                       # noqa: E731
        lo, hi = min(map(side, whole)), max(map(side, whole))
        edge = sorted({lo - 1, hi + 1, *(2 * math.pi * (q + k) for r in self.lanes for q in r for k in range(-4, 5) if lo < 2 * math.pi * (q + k) < hi)})
        out = []
        for p, q in zip(edge, edge[1:]):
            poly = clipped(clipped(whole, lambda c: side(c) - p), lambda c: q - side(c))                    # noqa: B023
            if len(poly) > 2:
                m = np.mean(poly, 0)
                out.append((self.on(*m), poly))
        return out


def clipped(poly, f):
    """What is left of a convex outline where ``f`` (straight across it) is not negative."""
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        u, v = f(a), f(b)
        if u >= -1e-12:
            out.append(a)
        if (u > 1e-12 and v < -1e-12) or (u < -1e-12 and v > 1e-12):
            t = u / (u - v)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


class Works(Shop):
    keep = ()

    @contextlib.contextmanager
    def move(self, node, pivot, axis, far, now=0.0):
        """As in ``Shop``; what turns on something that is drawn turned gets its own axis turned too, and says what it goes along with."""
        had = dict(self.doors)
        n0 = len(self.out)
        with super().move(node, pivot, axis, far, now):
            yield
        inside = {p.node for p in self.out[n0:]} - {node}
        if axis != "slide":
            R = turn(axis, now)
            for k in inside:
                h = self.doors.get(k)
                if h is not None and h is not had.get(k):
                    how = h.how if h.how == "slide" or abs(now) < 1e-9 else tuple(float(c) for c in R @ np.asarray(AXES[h.how] if isinstance(h.how, str) else h.how, float))
                    far2 = tuple(float(c) for c in R @ np.asarray(h.far, float)) if h.how == "slide" else h.far
                    self.doors[k] = replace(h, how=how, far=far2, on=h.on or node)

    def done(self, zone=0):
        """The model; from further off whole kinds of small pieces go, those with the most triangles for their size first, until it is light enough;
        ``self.keep`` = the kinds that stay whatever they cost."""
        most, size = {"near": (8580, .75), "light": (850, 1.0)}.get(self.v.level, (0, 0))
        self.out = [p for p in self.out if len(p.T)]
        kinds = {}
        for p in self.out if most else ():
            kinds.setdefault(re.sub(" (WEB|INSIDE|EDGE)$", "", p.name), []).append(p)         # what makes one thing goes or stays as one
        n = sum(len(p.T) for p in self.out)
        span = {k: max(float(np.ptp(p.V, axis=0).max()) for p in ps) for k, ps in kinds.items() if not any(p.lamp for p in ps) and k not in self.keep}
        worth = {k: sum(float((np.ptp(p.V, axis=0) ** 2).sum()) for p in kinds[k]) / sum(len(p.T) for p in kinds[k]) for k in span}
        for k in sorted(span, key=worth.get):
            if n > most and span[k] <= size:
                n -= sum(len(p.T) for p in kinds.pop(k))
        if most:
            self.out = [p for ps in kinds.values() for p in ps]
        return super().done(zone)

    def pipe(self, name, mat, pts, r, n=10, both=False, bend=0.0, **kw):
        """As in ``Shop``; from 5 m a thin pipe has corners, not bends."""
        super().pipe(name, mat, pts, r, n, both, bend if self.close or r >= .03 else 0.0, **kw)

    # ------------------------------------------------------------------ rolled from plate
    def lathe(self, name, mat, prof, at, axis="x", n=24, both=False, angle=35):
        """As in ``Shop``; from 5 m the small steps of its outline go."""
        super().lathe(name, mat, prof if self.close else fewer(prof, .012 if self.near else .03), at, axis, n, both, angle)

    def drum(self, name, prof, at, axis, mat="body", n=48, node="body", inside=False, second=None):
        """Cones one behind the other round an axis, as they are rolled: ``prof`` = [(along, radius)]. Straight between two of them, a crisp edge where they meet.
        ``second`` = where it has the second colour (parts called ``name`` + " STRIPE"): ``Bands``, cut into the plate itself, so nothing lies on it."""
        n = 2 * n if self.close else n if self.near else max(8, n // 4)
        Q, o = onto(axis), np.array([-at[0], at[1], at[2]], float)
        step = 2 * math.pi / n
        for (s0, r0), (s1, r1) in zip(prof, prof[1:]):
            L = math.hypot(s1 - s0, r1 - r0)
            got = {"": ([], [], []), " STRIPE": ([], [], [])}
            for j in range(n):
                for on, poly in second.cut(j * step, (j + 1) * step, s0, s1) if second else ((False, [(j * step, s0), ((j + 1) * step, s0), ((j + 1) * step, s1), (j * step, s1)]),):
                    V, T, M = got[" STRIPE" if on else ""]
                    k = len(V)
                    for a, s in poly:                                                      # on the flat facet between two corners, its shine that of the round one
                        r, f = r0 + (r1 - r0) * (s - s0) / (s1 - s0), (a - j * step) / step
                        V.append((s, r * ((1 - f) * math.sin(j * step) + f * math.sin((j + 1) * step)), r * ((1 - f) * math.cos(j * step) + f * math.cos((j + 1) * step))))
                        M.append((-(r1 - r0) / L, (s1 - s0) / L * math.sin(a), (s1 - s0) / L * math.cos(a)))
                    T += [(k, k + i, k + i + 1) for i in range(1, len(poly) - 1)]
            for tail, (V, T, M) in got.items():
                if T:
                    V, M = np.array(V) @ Q.T + o, np.array(M) @ Q.T * (-1 if inside else 1)
                    self.add(Part(name + tail, mat, V, facing(V, np.array(T), M), M, node))

    def in_two_colours(self, n0, name, second, at, axis):
        """What lies on a drum (its welds) takes the colour under it: the pieces since ``n0`` called ``name`` are split."""
        Q, o, out = onto(axis), np.array([-at[0], at[1], at[2]], float), []
        for p in self.out[n0:]:
            if p.name != name:
                out.append(p)
                continue
            c = (p.V[p.T].mean(1) - o) @ Q
            on = np.array([second.on(math.atan2(y, z), s) for s, y, z in c])
            out += [piece(replace(p, name=p.name + tail), p.T[w], p.node) for tail, w in (("", ~on), (" STRIPE", on)) if w.any()]
        self.out[n0:] = out

    def round_seams(self, name, places, at, axis, mat="body", n=36, wide=.013, high=.0035):
        """The weld beads round a drum: ``places`` = [(along, radius)]. From a few metres only."""
        if self.close:
            for s, r in places:
                self.lathe(name, mat, [(r - .004, s - wide / 2), (r + high * .8, s - wide * .28), (r + high, s), (r + high * .8, s + wide * .28), (r - .004, s + wide / 2)], at, tuple(axis), n, angle=60)

    def long_seams(self, name, lines, at, axis, mat="body", wide=.013, high=.0035, cuts=1):
        """The weld along a course of plate: ``lines`` = [((along, radius), (along, radius), angle)]; ``cuts`` = pieces, when it changes colour on its way."""
        if not self.close:
            return
        Q, o = onto(axis), np.array([-at[0], at[1], at[2]], float)
        for (s0, r0), (s1, r1), a in lines:
            up, side = np.array([0, math.sin(a), math.cos(a)]), np.array([0, math.cos(a), -math.sin(a)])
            row = lambda s, r: [np.array([s, 0, 0]) + up * (r + h) + side * w for w, h in ((-wide / 2, -.004), (-wide * .28, high * .8), (wide * .28, high * .8), (wide / 2, -.004))]        # noqa: E731, B023
            self.add(loft(name, mat, np.array([row(s0 + (s1 - s0) * t, r0 + (r1 - r0) * t) for t in np.linspace(0, 1, cuts + 1)]) @ Q.T + o, True, 50))

    def turned(self, prof, at, axis, a0, a1, n):
        """The grid of a piece of something round: ``prof`` = [(along, radius)], from angle a0 to a1 (0 = its top)."""
        Q, o = onto(axis), np.array([-at[0], at[1], at[2]], float)
        a = np.linspace(a0, a1, n)
        return np.array([[(s, r * math.sin(t), r * math.cos(t)) for t in a] for s, r in prof]) @ Q.T + o

    def hose(self, pts, r=.012, mat="rubber", n=4, both=False, k=5):
        """A hose hanging through points; the thin ones from a few metres only."""
        if self.close or r >= .022:
            super().hose(pts, r, mat, n, both, k)

    # ------------------------------------------------------------------ bent plate
    def bent_plate(self, name, G, t=.005, mat="body", inner=None, away=None, angle=None, node="body"):
        """A plate bent to a grid, ``t`` thick, with another look inside (``inner``): both faces and the edge all round. Returns the inner face (grid, normals looking in)."""
        G = np.asarray(G, float)
        if not self.near and max(G.shape[:2]) > 8:
            G = finer(G, min(G.shape[0], 4), min(G.shape[1], 9))
        N = normals(G, away)
        I = G - N * t
        self.add(skin(name, mat, G, N, node, angle))
        self.add(skin(name + " INSIDE", inner or mat, I, -N, node, angle))
        if self.near:
            loop = lambda A: np.concatenate([A[0], A[1:, -1], A[-1, ::-1][1:], A[1:-1, 0][::-1]])                  # noqa: E731
            a, c = loop(G), loop(I)
            k = len(a)
            i, j = np.arange(k), (np.arange(k) + 1) % k
            V = np.concatenate([a, c])
            T = np.concatenate([np.stack([i, j, j + k], 1), np.stack([i, j + k, i + k], 1)])
            f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
            self.add(Part(name + " EDGE", mat, *auto_smooth(V, T[:, ::-1] if np.einsum("ij,ij->", f, V[T].mean(1) - G.reshape(-1, 3).mean(0)) < 0 else T, 40), node))
        return I, -N

    def trough(self, stations, n=None, p=2.0):
        """The grid of a chute along −x from 0: ``stations`` = [(along, half width, depth, z of its edges)]; ``p`` 2 = a half ellipse, more = flatter."""
        n = n or self.v.pick(17, 9, 5)
        a = np.linspace(math.pi, 2 * math.pi, n)
        c, s = np.cos(a), np.sin(a)
        return np.array([[(-l, w * math.copysign(abs(q) ** (2 / p), q), z + h * -(abs(u) ** (2 / p))) for q, u in zip(c, s)] for l, w, h, z in stations])

    def rolled_edges(self, name, mat, G, r=.010, columns=(0, -1)):
        """The edge of a plate rolled round a wire: a bead along the first and the last column of a grid."""
        for k in columns if self.near else ():
            self.add(tube(name, mat, G[:, k], r, 8 if self.close else 5))

    # ------------------------------------------------------------------ welded beams and plates
    def box_beam(self, name, mat, outline, y0, y1, web=.012, flange=.008, both=False, bolts=()):
        """A box beam welded from plate, seen from the side: its flanges follow the outline (d, z) and reach ``web`` metres past the webs."""
        o = [(-a, c) for a, c in outline]
        parts = []
        if self.close:
            full = cross(o)
            inner = full.offset(-flange, m3_join(), 2.0)
            parts.append(solid(name, mat, prism(full - inner, SIDE, y0, y1), 35))
            parts.append(solid(name + " WEB", mat, prism(inner.offset(.001, m3_join(), 2.0), SIDE, y0 + web, y1 - web), 35))
        else:
            parts.append(plate(name, mat, fewer(np.array([*o, o[0]], float), .014 if self.near else .05)[:-1], SIDE, y0, y1))
        self.pair(parts) if both else self.add(*parts)
        if bolts:
            self.bolts([(d, y1 - web, z) for d, z in bolts], both=both)

    def full_of_holes(self, name, mat, outline, face, w0, w1, r=.022, pitch=.056, margin=.018, both=False, n=None):
        """A guard plate one can look through: round holes in rows, each second row between the first one's."""
        o = np.asarray(outline, float)
        holes = []
        if self.near:
            pitch, r = (pitch, r) if self.close else (pitch * 2.4, r * 2.2)
            lo, hi = o.min(0), o.max(0)
            room = [np.asarray(q) for q in cross(o).offset(-(r + margin), m3_join(), 2.0).to_polygons()]
            for k, z in enumerate(np.arange(lo[1] + r + margin, hi[1], pitch * .866)):
                for d in np.arange(lo[0] + r + margin + (pitch / 2 if k % 2 else 0), hi[0], pitch):
                    if any(within_line(q, d, z) for q in room):
                        holes.append(circle(d, z, r, (n or 10) if self.close else 5))
        self.sheet(name, mat, outline, face, w0, w1, both=both, holes=holes)

    def chequer(self, d, y, z, mat="alu", pitch=.034, both=False):
        """The raised lenses of chequer plate on a floor, seen from a hand's distance only."""
        if not self.close:
            return
        q = pitch / math.sqrt(2)
        V, T, k = [], [], 0
        for i, a in enumerate(np.arange(d[0] + q, d[1] - q * .6, q)):
            for j, c in enumerate(np.arange(y[0] + q, y[1] - q * .6, q)):
                u = np.array([1, 1.0]) if (i + j) % 2 else np.array([1, -1.0])
                u = u / math.sqrt(2) * pitch * .40
                w = np.array([-u[1], u[0]]) * .28
                V += [(-(a + e[0]), c + e[1], z + .0004) for e in (u, w, -u, -w)] + [(-a, c, z + .0025)]      # (a hair above the plate: undersides in its plane come out black)
                T += [(k + b, k + (b + 1) % 4, k + 4) for b in range(4)]
                k += 5
        if V:
            V, T = np.array(V), np.array(T)
            p = Part("CHEQUER PLATE", mat, *auto_smooth(V, facing(V, T, np.tile([0, 0, 1.0], (len(V), 1))), 5))
            self.pair([p]) if both else self.add(p)

    def u_bolts(self, d, y, z0, z1, wide=.075, both=True):
        """A foot held to the truck's rail: two U-bolts under it, a plate and nuts on top."""
        self.box("FOOT PLATE", "galv", (d - wide, d + wide), (y - .075, y + .075), (z1, z1 + .018), .004, both=both)
        for a in (-wide * .62, wide * .62) if self.near else ():
            for q in (-.052, .052) if self.close else ():
                self.pipe("U-BOLT", "steel", [(d + a, y + q, z0), (d + a, y + q, z1 + .058)], .009, 6, both)
                if self.close:
                    self.sheet("U-BOLT NUT", "steel", [(d + a + .016 * math.cos(t), y + q + .016 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 7)[:-1]], "top", z1 + .018, z1 + .036, both=both)
            if self.close:
                self.pipe("U-BOLT", "steel", [(d + a, y - .052, z0), (d + a, y + .052, z0)], .009, 6, both)

    # ------------------------------------------------------------------ what work leaves behind
    def crust(self, G, N, amount=.35, thick=.009, seed=1, size=.12, where=None, mat="dried", node="body", name="DRIED CONCRETE", near=False, run=1.0):
        """Dried concrete (or mud) on a surface: patches of uneven thickness that run out to nothing. ``amount`` 0 … 1 = how much of it is covered, ``size`` = metres
        of a patch, ``where(u, v)`` 0 … 1 = where it collects (u along the rows, v along the columns), ``run`` = how many times longer than wide its streaks
        are, along the rows."""
        if not self.near or not self.close and not near:
            return
        G, N = np.asarray(G, float), np.asarray(N, float)
        a, c = np.linalg.norm(np.diff(G, axis=0), axis=2).sum(0).max(), np.linalg.norm(np.diff(G, axis=1), axis=2).sum(1).max()
        step = size / (4.0 if self.close else 1.5)
        m, n = max(4, min(60, round(a / step / run ** .6))), max(4, min(90, round(c / step)))
        P, M = finer(G, m, n), finer(N, m, n)
        u, v = np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, n), indexing="ij")
        f = noise(u * a / size / run, v * c / size, seed)
        w = np.ones_like(u) if where is None else np.clip(where(u, v), 0, 1)
        h = f - (1 - amount * w) * .85 - .05
        h = np.where(w <= .01, -1, h)
        keep = np.maximum.reduce([h[:-1, :-1], h[1:, :-1], h[:-1, 1:], h[1:, 1:]]) > 0
        if not keep.any():
            return
        lumps = .30 + 1.4 * noise(u * a / size * 4, v * c / size * 4, seed + 5, 2)
        H = np.where(h > 0, np.clip(h / .16, 0, 1) ** .6 * thick * lumps, np.maximum(-.004, h * .05))
        V = (P + M * H[..., None]).reshape(-1, 3)
        T = facing(V, faces(m, n, keep), M.reshape(-1, 3))
        self.add(Part(name, mat, *auto_smooth(V, T, 70), node))

    # ------------------------------------------------------------------ small things one reads
    def dial(self, at, look=(0, 1, 0), r=.045, needle=.7):
        """A gauge: its black case, the white face behind the rim, a needle."""
        if not self.near:
            return
        n0 = len(self.out)
        with self.set_at(at, onto(look)):
            self.add(up_lathe("GAUGE CASE", "black", [(0, -.03), (r * .92, -.03), (r, -.02), (r, .012), (r * .86, .012), (r * .86, .002), (0, .002)], 24 if self.close else 10))
            self.add(up_lathe("GAUGE FACE", "plate_white", [(0, .003), (r * .86, .003), (r * .86, .001), (0, .001)], 20 if self.close else 10))
            if self.close:
                for k in range(9):
                    t = math.radians(-130 + 32.5 * k)
                    self.add(rbox("GAUGE MARK", "black", (.0012, .003, r * .16), (0, 0, 0), 0, 0).moved(turn("x", -math.degrees(t)), (.0036, math.sin(t) * r * .70, math.cos(t) * r * .70)))
                t = math.radians(-130 + 260 * needle)
                self.add(rbox("GAUGE NEEDLE", "red_hose", (.0012, .004, r * .62), (0, 0, 0), 0, 0).moved(turn("x", -math.degrees(t)), (.005, math.sin(t) * r * .28, math.cos(t) * r * .28)))
        return self.out[n0:]

    def warning(self, d, y, z, face="side", size=.05, out=1):
        """A small yellow warning triangle with its black edge, on a face at ``y`` (side) or ``d`` (front: ``y`` across)."""
        if self.close:
            s = size
            tri = lambda k, m: rounded([(m + -s * k, z - s * .58 * k), (m + s * k, z - s * .58 * k), (m, z + s * 1.15 * k)], .006 * k, 2)               # noqa: E731
            w, m = (y, d) if face == "side" else (d, y)
            lay = lambda q0, q1: tuple(sorted((w + out * q0, w + out * q1)))                              # noqa: E731
            self.sheet("SIGN", "black", tri(1, m), face, *lay(-.001, .0010))
            self.sheet("SIGN", "yellow_hose", tri(.80, m), face, *lay(-.001, .0016))
            self.sheet("SIGN", "black", rect(m - .003, z - s * .16, m + .003, z + s * .45, .002, 1), face, *lay(-.001, .0021))
            self.sheet("SIGN", "black", rect(m - .003, z - s * .32, m + .003, z - s * .22, .002, 1), face, *lay(-.001, .0021))

    def push_buttons(self, d, y, z, look="y", rows=3, columns=2, mat="yellow_hose", step=.042, box="black"):
        """A control box with its lid's edge, round buttons on collars, the red stop button on yellow, its cable gland below."""
        n0 = len(self.out)
        w, h = columns * step + .05, (rows + 1.4) * step + .05
        self.block("CONTROL BOX", box, (.09, w, h), (-.045, 0, 0), .010, 2)
        self.block("CONTROL FACE", mat, (.004, w - .024, h - .024), (.002, 0, 0), .006, 1)
        for i in range(rows) if self.near else ():
            for j in range(columns):
                p = (.004, (j - (columns - 1) / 2) * step, h / 2 - .045 - i * step)
                self.add(up_lathe("BUTTON COLLAR", "black", [(0, .006), (.014, .006), (.015, 0), (0, 0)], 14 if self.close else 6).moved(t=p))
                if self.close:
                    self.add(up_lathe("BUTTON", ("mark_green", "plate_white", "mark_blue", "black")[(i * columns + j) % 4], [(0, .012), (.0085, .0115), (.010, .010), (.010, .004), (0, .004)], 12).moved(t=p))
        if self.near:
            self.add(up_lathe("STOP BUTTON", "red_hose", [(0, .036), (.018, .034), (.023, .028), (.023, .022), (.012, .018), (.012, 0), (0, 0)], 16 if self.close else 8).moved(t=(.004, 0, -h / 2 + .05)))
            self.add(tube("CABLE GLAND", "black", [(-.045, 0, -h / 2 + .004), (-.045, 0, -h / 2 - .03)], .011, 8))
        R = {"y": turn("z", 90), "-y": turn("z", -90), "-x": turn("z", 180), "x": np.eye(3)}[look]
        self.out[n0:] = [s.moved(R, (-d, y, z)) for s in self.out[n0:]]

    def tap(self, at, look=(0, 1, 0), r=.022, lever="mark_blue"):
        """A ball valve: its body, the hexagon each side, the lever over it."""
        if not self.near:
            return
        with self.set_at(at, onto(look)):
            self.add(up_lathe("TAP", "steel", [(0, .05), (r * .9, .05), (r * .9, .03), (r * 1.25, .022), (r * 1.25, -.022), (r * .9, -.03), (r * .9, -.05), (0, -.05)], 12 if self.close else 6))
            self.add(rbox("TAP LEVER", lever, (.11, .016, .007), (.035, 0, r * 1.25 + .018), .003, 1), tube("TAP STEM", "steel", [(0, 0, r), (0, 0, r * 1.25 + .02)], .006, 6))


def m3_join():
    import manifold3d as m3
    return m3.JoinType.Miter


def within_line(poly, x, y):
    """Is a point inside an outline?"""
    a, c = poly, np.roll(poly, -1, 0)
    on = (a[:, 1] > y) != (c[:, 1] > y)
    return bool(on.any()) and np.count_nonzero(x < a[on, 0] + (y - a[on, 1]) / (c[on, 1] - a[on, 1]) * (c[on, 0] - a[on, 0])) % 2 == 1


def up_lathe(name, mat, prof, n, angle=40):
    """``prof`` = [(radius, along +x)] turned round x, always facing out."""
    prof = prof if LEVEL[0] == "close" else fewer(prof, .012 if LEVEL[0] == "near" else .03)
    s = revolve(name, mat, prof, n, "x", angle)
    if np.einsum("ij,ij->i", s.V[s.T[:, 0]] - s.V.mean(0), np.cross(s.V[s.T[:, 1]] - s.V[s.T[:, 0]], s.V[s.T[:, 2]] - s.V[s.T[:, 0]])).sum() < 0:
        s = replace(s, T=s.T[:, ::-1], N=-s.N)
    return s


__all__ = ["Works", "Bands", "Door", "DOWN", "noise", "finer", "normals", "up_lathe", "within_line", "onto", "turn", "math", "np", "loft", "rounded", "rect", "circle", "tube", "plate", "rbox", "replace", "FRONT", "SIDE", "TOP", "FRAMES"]
