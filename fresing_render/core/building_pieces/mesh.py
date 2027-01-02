"""The mesh a building's pieces are made of (task 1018c): faces with their look, UVs in metres and the numbers 1018b's
looks read. Pure Python and numpy, no Blender. How to write a piece: ``tasks/1018/DRAW-API.md``.

**A piece's own frame:** x along the wall, seen from outside from left to right, y INTO the building (0 = the wall's face,
what stands proud has y < 0), z up. For a window x = 0 … w and z = 0 … h are its opening. A face runs counter-clockwise
seen from outside.

A face's **look** is ``(field, look)``: the field is the place 1018b's looks know (roof ridge wall beam frame sill shutter
door glass gutter plinth, and ``cloth plant panel dark`` of ``blender/buildings.py``), the look the style's word
(``"brick red"``) – or a slot in ``{}`` that is filled in when the piece is put on a building: ``("frame", "{frame}")``.
"""

from __future__ import annotations

import math

import numpy as np

FAR = 99.0                       # "the height of its wall's top" of a face that is a piece (1018b)


class Mesh:
    """Faces, written one by one."""

    def __init__(self, tag: int = 0):
        self.buried = 0              # removed triangles still charged to the detail allowance
        self.V: list = []
        self.N: list = []            # corners per face
        self.UV: list = []
        self.look: list = []         # per face an index into looks
        self.looks: list = []
        self._at: dict = {}
        self.top: list = []          # per face: the second number of ``fr_house``
        self.own: list = []          # per face: the third one, 0 … 1
        self.smooth: list = []
        self.tags: list = []
        self.D: dict = {}            # face -> [(…)] per corner (fr_drip)
        self.P: dict = {}            # face -> [(x, y)] per corner (fr_pane)
        self.W: dict = {}            # face -> (w, h, number) (fr_window)
        self.tag = tag               # what the next faces belong to
        self.one = 0.0               # the number of the part the next faces belong to

    # ------------------------------------------------------------------------------------------------ one face
    def face(self, pts, look, uv=None, top: float = FAR, smooth: bool = False, drip=None, pane=None, window=None) -> int:
        k = self._at.get(look)
        if k is None:
            k = self._at[look] = len(self.looks)
            self.looks.append(look)
        f = len(self.N)
        self.V.extend(pts)
        self.N.append(len(pts))
        self.UV.extend(uv if uv is not None else _uv(pts))
        self.look.append(k)
        self.top.append(top)
        self.own.append(self.one)
        self.smooth.append(smooth)
        self.tags.append(self.tag)
        if drip:
            self.D[f] = drip
        if pane:
            self.P[f] = pane
        if window:
            self.W[f] = window
        return f

    # ------------------------------------------------------------------------------------------------ solids
    def box(self, x0, x1, y0, y1, z0, z1, look, skip: str = "", leaf=None, buried: str = "") -> None:
        """A box. ``skip``: sides nobody sees, of l r (x) f b (front, back) d u (down, up). u runs along its longest side.
        ``leaf`` = (width, height, number): the front and back are a door's or a shutter's leaf (``fr_pane``)."""
        if x1 - x0 < 1e-5 or y1 - y0 < 1e-5 or z1 - z0 < 1e-5:
            return
        self.buried += 2 * len(buried)
        skip += buried
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        axis = 0 if dx >= dy and dx >= dz else 2 if dz >= dy else 1
        for side, q in (("f", ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))),
                        ("b", ((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1))),
                        ("l", ((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1))),
                        ("r", ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1))),
                        ("d", ((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0))),
                        ("u", ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)))):
            if side in skip:
                continue
            a, c = [i for i in range(3) if i != axis]
            uv = [(p[axis], p[a] + p[c]) for p in q] if q[0][axis] != q[2][axis] else [(p[a], p[c]) for p in q]
            if leaf:
                self.face(q, look, uv, pane=[(p[0] - x0, p[2] - z0) for p in q], window=leaf)
            else:
                self.face(q, look, uv)

    def slab(self, pts, y0, y1, look, front=True, back=False, sides=True, open_=(), uv=None, smooth=False) -> None:
        """A flat shape in x and z (counter-clockwise seen from outside) from y0 (front) to y1 (back). ``open_`` = edges
        without a side."""
        n = len(pts)
        if front:
            self.face([(x, y0, z) for x, z in pts], look, uv)
        if back:
            self.face([(x, y1, z) for x, z in reversed(pts)], look)
        if sides:
            run = 0.0
            for i in range(n):
                a, b = pts[i], pts[(i + 1) % n]
                s = math.dist(a, b)
                if i not in open_ and s > 1e-6:
                    self.face([(a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1]), (a[0], y0, a[1])], look,
                              [(run, y1 - y0), (run + s, y1 - y0), (run + s, 0.0), (run, 0.0)], smooth=smooth)
                run += s

    def ring(self, outer, inner, y0, y1, look, y_in=None, out=False, open_=(), y_front_in=None) -> None:
        """What lies between two shapes with the same number of corners – a frame, a surround, a reveal: its front at y0, its
        inner sides from y0 to ``y_in`` (none = y1), its outer sides to y1 when ``out``. ``open_`` = edges without anything (a
        door frame's foot). ``y_front_in``: the front leans in to this y at its inner edge (a bevel)."""
        n = len(outer)
        yb = y1 if y_in is None else y_in
        yf = y0 if y_front_in is None else y_front_in
        run = 0.0
        for i in range(n):
            j = (i + 1) % n
            a, b, c, d = outer[i], outer[j], inner[j], inner[i]
            s = math.dist(a, b)
            if i not in open_:
                w, ud, uc = math.dist(a, d), 0.0, s
                if s > 1e-6:                                             # the mitres as they are, in metres
                    tx, tz = (b[0] - a[0]) / s, (b[1] - a[1]) / s
                    ud, uc = (d[0] - a[0]) * tx + (d[1] - a[1]) * tz, (c[0] - a[0]) * tx + (c[1] - a[1]) * tz
                    w = abs((d[0] - a[0]) * tz - (d[1] - a[1]) * tx)
                if s > 1e-6 or math.dist(c, d) > 1e-6:
                    self.face([(a[0], y0, a[1]), (b[0], y0, b[1]), (c[0], yf, c[1]), (d[0], yf, d[1])], look,
                              [(run, 0), (run + s, 0), (run + uc, w), (run + ud, w)])
                    if yb - yf > 1e-6 and math.dist(c, d) > 1e-6:
                        self.face([(d[0], yf, d[1]), (c[0], yf, c[1]), (c[0], yb, c[1]), (d[0], yb, d[1])], look,
                                  [(run + ud, w), (run + uc, w), (run + uc, w + yb - yf), (run + ud, w + yb - yf)])
                    if out and s > 1e-6:
                        self.face([(a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1]), (a[0], y0, a[1])], look,
                                  [(run, y1 - y0), (run + s, y1 - y0), (run + s, 0), (run, 0)])
            run += s

    def plank(self, p, q, t0, t1, z0, z1, look, skip: str = "") -> None:
        """An upright board along p -> q (x, y), from ``t0`` to ``t1`` metres to its left; ``skip`` as for a box (f = its right
        side, b = its left one)."""
        n = math.dist(p, q)
        if n < 1e-6 or z1 - z0 < 1e-6:
            return
        o = Mesh(self.tag)
        o.one = self.one
        o.box(0, n, t0, t1, z0, z1, look, skip)
        self.add(o, (p[0], p[1], 0.0), ((q[0] - p[0]) / n, (q[1] - p[1]) / n))

    def tube(self, path, r, look, n: int = 8, caps=(False, False), smooth: bool = True, arc=(0.0, 1.0)) -> None:
        """A round bar along points; ``r`` = its radius or one per point. n = 3 or 4 makes a square-ish one."""
        rad = list(r) if isinstance(r, (list, tuple)) else [r] * len(path)
        rows, along, run = [], None, 0.0
        way = [_unit(tuple(b - a for a, b in zip(p, q))) for p, q in zip(path, path[1:])]
        for k, p in enumerate(path):
            a, b = way[max(k - 1, 0)], way[min(k, len(way) - 1)]
            t = _unit(tuple(u + v for u, v in zip(a, b))) if _dot(a, b) > -.99 else b
            if k and _dot(a, t) > .4:                                    # the last ring pushed along the bar to the mitre: flat faces
                run += math.dist(path[k - 1], p)
                o, s = path[k - 1], rad[k] / max(rad[k - 1], 1e-9)
                row = []
                for c in rows[-1][0]:
                    c = tuple((u - v) * s for u, v in zip(c, o))
                    d = _dot(c, t) / _dot(a, t)
                    row.append(tuple(u + v - w * d for u, v, w in zip(p, c, a)))
                along = _unit(tuple(sum(math.cos(2 * math.pi * (i + 0.5) / n) * (row[i][x] - p[x]) for i in range(n)) for x in range(3))) if rad[k] > 1e-6 else along
                rows.append((row, run))
                continue
            side = _unit(_cross(t, (0.0, 0.0, 1.0) if abs(t[2]) < 0.9 else (0.0, 1.0, 0.0)))
            if along is not None and _dot(side, along) < 0:
                side = tuple(-v for v in side)
            along = side
            up = _cross(side, t)
            if k:
                run += math.dist(path[k - 1], p)
            row = []
            for i in range(n):
                w = 2 * math.pi * (i + 0.5) / n
                c, s = math.cos(w) * rad[k], math.sin(w) * rad[k]
                row.append((p[0] + side[0] * c + up[0] * s, p[1] + side[1] * c + up[1] * s, p[2] + side[2] * c + up[2] * s))
            rows.append((row, run))
        for (a, u0), (b, u1) in zip(rows, rows[1:]):
            for i in range(n):
                j = (i + 1) % n
                v0, v1 = 2 * math.pi * rad[0] * i / n, 2 * math.pi * rad[0] * (i + 1) / n
                self.face([a[j], a[i], b[i], b[j]], look, [(u0, v1), (u0, v0), (u1, v0), (u1, v1)], smooth=smooth and n > 4)
        if caps[0]:
            self.face(list(rows[0][0]), look)
        if caps[1]:
            self.face(list(reversed(rows[-1][0])), look)

    def lathe(self, profile, look, at=(0.0, 0.0), n: int = 10, smooth: bool = True, caps=(False, True)) -> None:
        """A turned shape round an upright axis: profile = [(radius, z)] from below to above."""
        rows = [[(at[0] + r * math.cos(2 * math.pi * (i + 0.5) / n), at[1] + r * math.sin(2 * math.pi * (i + 0.5) / n), z)
                 for i in range(n)] for r, z in profile]
        run = 0.0
        for k, (a, b) in enumerate(zip(rows, rows[1:])):
            s = math.dist(profile[k], profile[k + 1])
            r = max(profile[k][0], profile[k + 1][0])
            for i in range(n):
                j = (i + 1) % n
                u0, u1 = 2 * math.pi * r * i / n, 2 * math.pi * r * (i + 1) / n
                q, w = [a[i], a[j], b[j], b[i]], [(u0, run), (u1, run), (u1, run + s), (u0, run + s)]
                if profile[k + 1][0] < 1e-6:
                    q, w = q[:3], w[:3]
                elif profile[k][0] < 1e-6:
                    q, w = [q[0], q[2], q[3]], [w[0], w[2], w[3]]
                self.face(q, look, w, smooth=smooth)
            run += s
        if caps[0] and profile[0][0] > 1e-6:
            self.face(list(reversed(rows[0])), look)
        if caps[1] and profile[-1][0] > 1e-6:
            self.face(rows[-1], look)

    def add(self, o: "Mesh", at=(0.0, 0.0, 0.0), d=(1.0, 0.0)) -> None:
        """Another mesh put into this one, its x along ``d``."""
        self.buried += o.buried
        f0 = len(self.N)
        c = 0
        for f, n in enumerate(o.N):
            pts = [(at[0] + x * d[0] - y * d[1], at[1] + x * d[1] + y * d[0], at[2] + z) for x, y, z in o.V[c:c + n]]
            keep, one = self.tag, self.one
            self.tag, self.one = o.tags[f], o.own[f]
            self.face(pts, o.looks[o.look[f]], o.UV[c:c + n], o.top[f], o.smooth[f], o.D.get(f), o.P.get(f), o.W.get(f))
            self.tag, self.one = keep, one
            c += n
        assert len(self.N) - f0 == len(o.N)

    def pack(self) -> "Pack":
        return Pack.of(self)


def _uv(pts):
    """Flat on the face: u along its longer way, v across."""
    a = pts[0]
    e = max(range(len(pts)), key=lambda i: math.dist(pts[i], pts[(i + 1) % len(pts)]))
    p, q = pts[e], pts[(e + 1) % len(pts)]
    u = _unit((q[0] - p[0], q[1] - p[1], q[2] - p[2]))
    n = normal(pts)
    v = _cross(n, u)
    return [((x - a[0]) * u[0] + (y - a[1]) * u[1] + (z - a[2]) * u[2], (x - a[0]) * v[0] + (y - a[1]) * v[1] + (z - a[2]) * v[2])
            for x, y, z in pts]


def _unit(v):
    n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return v[0] / n, v[1] / n, v[2] / n


def _cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def normal(pts):
    x = y = z = 0.0
    a = pts[-1]
    for b in pts:
        x += (a[1] - b[1]) * (a[2] + b[2])
        y += (a[2] - b[2]) * (a[0] + b[0])
        z += (a[0] - b[0]) * (a[1] + b[1])
        a = b
    return _unit((x, y, z))


class Pack:
    """The same as numbers in rows: what is kept, turned, put together and handed to Blender."""
    KEYS = ("V", "N", "UV", "look", "top", "own", "smooth", "tag", "D", "P", "W")

    def __init__(self, looks, buried=0, **rows):
        self.buried = buried
        self.looks = looks
        for k in self.KEYS:
            setattr(self, k, rows[k])

    @staticmethod
    def of(m: Mesh) -> "Pack":
        f, c = len(m.N), len(m.V)
        N = np.asarray(m.N, np.int32)
        D = P = W = None
        if m.D or m.P or m.W:
            at = np.concatenate([[0], np.cumsum(N)]) if f else np.zeros(1, np.int64)
        if m.D:
            D = np.zeros((c, 3), np.float32)
            for k, v in m.D.items():
                D[at[k]:at[k + 1]] = v
        if m.P:
            P = np.zeros((c, 2), np.float32)
            for k, v in m.P.items():
                P[at[k]:at[k + 1]] = v
        if m.W:
            W = np.zeros((f, 3), np.float32)
            for k, v in m.W.items():
                W[k] = v
        return Pack(list(m.looks), buried=m.buried, V=np.asarray(m.V, np.float64).reshape(c, 3), N=N, UV=np.asarray(m.UV, np.float32).reshape(c, 2),
                    look=np.asarray(m.look, np.int32), top=np.asarray(m.top, np.float32), own=np.asarray(m.own, np.float32),
                    smooth=np.asarray(m.smooth, bool), tag=np.asarray(m.tags, np.int32), D=D, P=P, W=W).cleaned()

    def cleaned(self) -> "Pack":
        """Without the faces that are only a line (a board that ends where the next one starts)."""
        if not len(self.N):
            return self
        first = np.concatenate([[0], np.cumsum(self.N)[:-1]])
        face = np.repeat(np.arange(len(self.N)), self.N)
        a = self.V - self.V[first][face]
        b = np.roll(a, -1, axis=0)
        b[first + self.N - 1] = 0.0
        area = np.linalg.norm(np.add.reduceat(np.cross(a, b), first), axis=1) / 2
        good = area > 1e-7
        if good.all():
            return self
        c = good[face]
        rows = {k: getattr(self, k) for k in self.KEYS}
        for k in rows:
            if rows[k] is not None:
                rows[k] = rows[k][c if k in ("V", "UV", "D", "P") else good]
        return Pack(self.looks, buried=self.buried, **rows)

    @staticmethod
    def join(parts, placements=()) -> "Pack":
        """Size from the originals. Only hold one transformed copy at a time, even on a tower."""
        parts = [p for p in parts if len(p.N)]
        placements = [w for w in placements if len(w.pack.N)]
        sources = parts + [w.pack for w in placements]
        if not sources:
            return Pack.of(Mesh())
        faces = sum(len(p.N) for p in sources)
        corners = sum(len(p.V) for p in sources)
        rows = {}
        for k in Pack.KEYS:
            a = next((getattr(p, k) for p in sources if getattr(p, k) is not None), None)
            n = corners if k in ("V", "UV", "D", "P") else faces
            rows[k] = None if a is None else np.zeros((n, *a.shape[1:]), dtype=a.dtype)

        def placed():
            yield from parts
            for w in placements:
                yield w.placed()

        looks: dict = {}
        f = c = 0
        for p in placed():
            to = np.asarray([looks.setdefault(k, len(looks)) for k in p.looks] or [0], np.int32)
            for k, out in rows.items():
                a = getattr(p, k)
                if a is not None:
                    start = c if k in ("V", "UV", "D", "P") else f
                    out[start:start + len(a)] = to[a] if k == "look" else a
            f += len(p.N)
            c += len(p.V)
        return Pack(list(looks), buried=sum(p.buried for p in sources), **rows)

    def moved(self, at, d=(1.0, 0.0), scale=(1.0, 1.0, 1.0), looks=None, tag=None, own=None, number=None) -> "Pack":
        """Put somewhere: x along ``d``, y to its left, at a place. ``number``: the number of the window its panes belong to;
        ``tag`` is added to every face's (which place of the building it is)."""
        V = self.V * scale if scale != (1.0, 1.0, 1.0) else self.V
        W = np.empty_like(V)
        W[:, 0] = at[0] + V[:, 0] * d[0] - V[:, 1] * d[1]
        W[:, 1] = at[1] + V[:, 0] * d[1] + V[:, 1] * d[0]
        W[:, 2] = at[2] + V[:, 2]
        win = self.W
        if win is not None and number is not None:
            win = win.copy()
            win[:, 2] = (win[:, 2] + number) % 1.0
        return Pack(looks if looks is not None else self.looks, buried=self.buried, V=W, N=self.N, UV=self.UV, look=self.look, top=self.top,
                    own=self.own if own is None else np.float32((self.own + own) % 1.0), smooth=self.smooth,
                    tag=self.tag if not tag else self.tag + tag, D=self.D, P=self.P, W=win)

    def allowance(self) -> int:
        """Charge buried faces too so the same windows keep their close detail."""
        return self.triangles() + self.buried

    def triangles(self) -> int:
        return int((self.N - 2).sum())

    def fan(self) -> np.ndarray:
        """Corner numbers of a cut into triangles, (n, 3) – right for the faces the pieces make (convex, or star-shaped from
        their first corner)."""
        out, at = [], np.concatenate([[0], np.cumsum(self.N)[:-1]]) if len(self.N) else np.zeros(0, int)
        for n in np.unique(self.N):
            s = at[self.N == n]
            for k in range(1, n - 1):
                out.append(np.stack([s, s + k, s + k + 1], 1))
        return np.concatenate(out) if out else np.zeros((0, 3), int)


# ----------------------------------------------------------------------------------------------------------------------
# shapes of an opening
# ----------------------------------------------------------------------------------------------------------------------

def rise(w: float, h: float, head: str) -> float:
    """How high the arch of an opening goes above the straight sides."""
    most = max(.04, h - .2)                                              # a low one keeps upright sides for its frame
    if head == "round":
        return min(w / 2, h * 0.8, most)
    if head == "segment":
        return min(w * 0.14, h * 0.4, most)
    if head == "pointed":
        return min(w * 0.80, h * 0.6, most)
    return 0.0


def outline(w: float, h: float, head: str = "flat", inset: float = 0.0, foot: float | None = None, n: int = 10) -> list:
    """The shape of an opening, ``inset`` metres smaller all round (less than 0 = larger; ``foot`` = at the foot):
    counter-clockwise from the left foot. The same ``n`` always gives the same number of corners, so two of them make a ring."""
    i = inset
    f = i if foot is None else foot
    s = rise(w, h, head)
    if s <= 1e-6:
        return [(i, f), (w - i, f), (w - i, h - i), (i, h - i)]
    out = [(i, f), (w - i, f)]
    if head == "pointed" and s >= w / 2:                                 # a lower one is a flat arch
        r = (w * w / 4 + s * s) / w
        cz = h - s
        for left in (False, True):
            a1 = math.acos(max(-1.0, min(1.0, (r - w / 2) / max(1e-6, r - i))))
            m = max(1, n // 2)
            arc = [(w - r + (r - i) * math.cos(a1 * k / m), cz + (r - i) * math.sin(a1 * k / m)) for k in range(m + 1)]
            out += arc if not left else [(w - x, z) for x, z in reversed(arc)][1:]
        return out
    r = (w * w / 4 + s * s) / (2 * s)
    a = math.asin(max(-1.0, min(1.0, (w / 2 - i) / max(1e-6, r - i)))) if r - i > w / 2 - i else math.pi / 2
    return out + [(w / 2 + (r - i) * math.sin(a * (1 - 2 * k / n)), h - r + (r - i) * math.cos(a * (1 - 2 * k / n))) for k in range(n + 1)]


def top_at(pts, x: float) -> float:
    """The height of a shape's upper edge at x."""
    best = 0.0
    for i in range(1, len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        lo, hi = min(a[0], b[0]), max(a[0], b[0])
        if lo - 1e-9 <= x <= hi + 1e-9 and hi - lo > 1e-9:
            best = max(best, a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]))
    return best
