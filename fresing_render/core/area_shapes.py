"""The shapes of the outdoor pieces (task 0860g): ``mesh(t, piece, detail)`` → ``Mesh`` – a paved surface with its drain
channels, edging or kerb, a quay wall with everything on it, a fence with posts and gates. No Blender.

A ``Mesh`` is ``workshop.Part``'s form (faces that share no points, corners counter-clockwise from outside, UVs in metres,
a surface kind per face) with this module's own ``KINDS``. Every face is flat. Sizes are the usual ones, not taken from a
standard, unless a line says so.
"""

from __future__ import annotations

import math

import numpy as np

from . import area_pieces as P
from . import terrain as T
from . import workshop as W

KINDS = (
    ("concrete", "concrete paving", (0.62, 0.61, 0.58)),
    ("asphalt", "asphalt paving", (0.33, 0.335, 0.34)),
    ("slab_edge", "the side of a slab", (0.50, 0.49, 0.47)),
    ("drain", "drain channel with its grating", (0.12, 0.12, 0.13)),
    ("kerb", "kerb stones and edging", (0.70, 0.69, 0.66)),
    ("quay_wall", "quay wall, concrete", (0.47, 0.46, 0.43)),
    ("sheet_pile", "sheet piling, steel", (0.32, 0.24, 0.19)),
    ("cope", "coping of a quay", (0.58, 0.57, 0.54)),
    ("quay_kerb", "kerb on a quay's edge", (0.85, 0.68, 0.10)),
    ("bollard", "bollard, cast steel", (0.10, 0.10, 0.11)),
    ("fender", "fender, rubber", (0.05, 0.05, 0.06)),
    ("ladder", "quay ladder", (0.88, 0.70, 0.08)),
    ("fence_wire", "fence mesh – see-through", (0.42, 0.50, 0.45)),
    ("fence_pales", "steel pales as one sheet – see-through", (0.36, 0.40, 0.42)),
    ("fence_steel", "fence posts, rails, pales and gate frames", (0.30, 0.36, 0.33)),
)
KIND_IDS = tuple(k[0] for k in KINDS)
SEE_THROUGH = ("fence_wire", "fence_pales")

SLAB = 0.15               # m: a slab's side goes this deep …
KERB_DEEP = 0.30          # … and a kerb's or an edging's
BEVEL = 0.02              # m: a kerb stone's upper edge
DROPPED = 0.02            # m: what is left of a kerb where one drives in
RAMP = 0.6                # m: over which it goes down
GRATE = 0.10              # m: half a drain channel's grating
MITRE = 3.0               # a corner's outer point lies at most this many widths away
RETURN_LENGTH = .48       # m past the end of a generated wall
RETURN_BACK = .35         # how much further into the bank the return goes, as a fraction of the wall thickness
COPE = 1.0                # m: the coping's front, over sheet piles
PILE = (0.60, 0.40)       # m: half a wave of the sheet piling, and how deep it goes in and out
BOLLARD_BACK = 0.55       # m from the quay's face to a bollard's middle
FENDER = (0.40, 2.0)      # m: across, long
RUNG = 0.28               # m between a ladder's rungs
LADDER_WET = 1.0          # m: a ladder goes this far under the water
RAKE = 0.6                # a fence follows the ground up to this slope; steeper: a level bay
DEVIATE = 0.15            # m: ground this far off a bay's straight line gets a post in between
BAY_LEAST = 0.6           # m
GAP = 0.05                # m: under a fence
GATE_GAP = 0.08           # m: under a gate's leaf
PALE = (0.15, 0.065, 0.02)  # m: from pale to pale, wide, thick
TWO_LEAVES = 3.0          # m: a swing gate wider than this has two leaves


class Mesh(W.Part):
    """``workshop.Part`` with the outdoor pieces' own kinds (``KINDS``)."""
    __slots__ = ()

    def arrays(self) -> dict:
        """As ``Part.arrays``: ``kind`` counts in this module's ``KIND_IDS``."""
        used = sorted(set(self.K), key=KIND_IDS.index)
        total = np.asarray(self.N, np.int32)
        start = np.zeros(len(self.N), np.int32)
        np.cumsum(total[:-1], out=start[1:])
        kind = np.asarray([KIND_IDS.index(k) for k in self.K], np.int32)
        return {"co": np.asarray(self.V, np.float32).reshape(-1, 3), "uv": np.asarray(self.UV, np.float32).reshape(-1, 2),
                "loop_total": total, "loop_start": start, "kind": kind,
                "slot": np.asarray([used.index(k) for k in self.K], np.int32), "slots": [(k, "") for k in used]}

    def quad(self, a, b, c, d, kind: str, uv=None) -> None:
        """Four corners as one face, or as two when they do not lie in one plane; nothing when it has no area."""
        n = _normal(a, b, c, d)
        if n is None:
            return
        uv = uv or _uvs(a, b, c, d, n)
        off = max(abs(sum(n[k] * (p[k] - a[k]) for k in range(3))) for p in (b, c, d))
        for ix in ((0, 1, 2, 3),) if off < 1e-6 else ((0, 1, 2), (0, 2, 3)):
            pts = [(a, b, c, d)[i] for i in ix]
            keep = [i for i, p in enumerate(pts) if math.dist(p, pts[i - 1]) > 1e-7]
            if len(keep) > 2 and _normal(*[pts[i] for i in keep]) is not None:
                self.poly([pts[i] for i in keep], [uv[ix[i]] for i in keep], kind)

    def strip(self, rows, kinds) -> None:
        """Faces between cross-sections: ``rows[i][j]`` = point j of section i; ``kinds[j]`` = the face from j to j + 1.
        Seen from outside, sections run to the right and points run up."""
        run = [0.0]
        for r0, r1 in zip(rows[:-1], rows[1:]):
            run.append(run[-1] + math.dist(r0[0], r1[0]))
        for i in range(len(rows) - 1):
            r0, r1, v = rows[i], rows[i + 1], 0.0
            for j, kind in enumerate(kinds):
                e = math.dist(r0[j], r0[j + 1])
                self.quad(r0[j], r1[j], r1[j + 1], r0[j + 1], kind,
                          ((run[i], v), (run[i + 1], v), (run[i + 1], v + e), (run[i], v + e)))
                v += e


def _normal(*pts):
    """The unit normal of a flat polygon (Newell), None when it has no area."""
    nx = ny = nz = 0.0
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        nx += (p[1] - q[1]) * (p[2] + q[2] - 2 * pts[0][2])
        ny += (p[2] - q[2]) * (p[0] + q[0] - 2 * pts[0][0])
        nz += (p[0] - q[0]) * (p[1] + q[1] - 2 * pts[0][1])
    n = math.sqrt(nx * nx + ny * ny + nz * nz)
    return (nx / n, ny / n, nz / n) if n > 1e-9 else None


def _uvs(a, b, c, d, n):
    L = math.dist(a, b)
    if L < 1e-9:
        return ((0.0, 0.0),) * 4
    u = tuple((b[k] - a[k]) / L for k in range(3))
    v = (n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0])
    return tuple((sum((p[k] - a[k]) * u[k] for k in range(3)), sum((p[k] - a[k]) * v[k] for k in range(3)))
                 for p in (a, b, c, d))


def mesh(t: T.Terrain, st, detail: str = "full") -> Mesh | None:
    """A piece's shape at its own place and height; None when there is nothing to draw (a pad, plain gravel)."""
    if isinstance(st, P.Surface):
        m = _surface(st)
    elif isinstance(st, P.Quay):
        m = _quay(st, detail)
    elif isinstance(st, P.Fence):
        m = _fence(t, st, detail)
    else:
        return None
    return m if m.N else None


# --------------------------------------------------------------------------------------------- lines and their corners

def _dir(a, b) -> tuple:
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.sqrt(dx * dx + dy * dy)
    return (dx / L, dy / L)


def _right(points, closed: bool) -> list:
    """Per corner the vector to the right of the line that, times a width, gives the mitred corner of a line that far
    beside it (at most ``MITRE`` widths long)."""
    n = len(points)
    out = []
    for i in range(n):
        d0 = _dir(points[i - 1], points[i]) if closed or i else None
        d1 = _dir(points[i], points[(i + 1) % n]) if closed or i < n - 1 else None
        d0, d1 = d0 or d1, d1 or d0
        ax, ay, bx, by = d0[1], -d0[0], d1[1], -d1[0]
        k = 1.0 + ax * bx + ay * by
        if k < 2.0 / (MITRE * MITRE):                        # a hairpin: a blunt corner
            m = math.sqrt((ax + bx) ** 2 + (ay + by) ** 2)
            out.append(((ax + bx) / m * MITRE, (ay + by) / m * MITRE) if m > 1e-6 else (ax, ay))
        else:
            out.append(((ax + bx) / k, (ay + by) / k))
    return out


class _Line:
    """A line with its corners, to be asked at any metre: the place, the direction and the mitred way to its right."""

    def __init__(self, points, closed: bool):
        self.closed = closed
        self.at = P.along(points, closed)
        self.right = _right(points, closed)
        self.pts = list(points) + ([points[0]] if closed else [])
        if closed:
            self.right.append(self.right[0])
        self.length = self.at[-1]

    def seg(self, s: float) -> int:
        return min(max(int(np.searchsorted(self.at, s + 1e-9, side="right")) - 1, 0), len(self.at) - 2)

    def dir(self, i: int) -> tuple:
        return _dir(self.pts[i], self.pts[i + 1])

    def place(self, s: float, side: float = 0.0) -> tuple:
        """(x, y) at ``s`` metres, ``side`` metres to the right of the line (at a corner on its mitre)."""
        i = self.seg(s)
        for k in (i, i + 1):
            if abs(s - self.at[k]) < 1e-6:
                x, y = self.pts[k]
                rx, ry = self.right[k]
                return (x + rx * side, y + ry * side)
        ux, uy = self.dir(i)
        a, f = self.pts[i], s - self.at[i]
        return (a[0] + ux * f + uy * side, a[1] + uy * f - ux * side)


# ------------------------------------------------------------------------------------------------------- the surface

def _cuts(st) -> list:
    """The lines across the channels (metres from the first) where a surface's top bends, with the gratings' edges."""
    if st.drain == "side":
        return []
    q = [float(st.across(x, y)) for x, y in st.outline]
    lo, hi = min(q), max(q)
    valleys = [0.0]
    ridges = []
    if st.pitch > 0:
        a, b = math.floor(lo / st.pitch) - 1, math.ceil(hi / st.pitch) + 1
        valleys = [k * st.pitch for k in range(a, b + 1)]
        ridges = [(k + 0.5) * st.pitch for k in range(a, b + 1)]
    out = list(ridges) + valleys
    if st.drain == "channel":
        out += [v - GRATE for v in valleys] + [v + GRATE for v in valleys]
    return sorted(c for c in out if lo + 1e-6 < c < hi - 1e-6)


def _ears(outline) -> list:
    """An outline (counter-clockwise, never touching itself) cut into triangles. Stricter than ``workshop._triangles``, which
    lets a triangle run over a corner that lies ON its side (its bridges to holes need that): two corners of a gate's mouth
    on one line with a third gave a slab over the ground beside the mouth (task 0860h)."""
    pts = [tuple(map(float, p[:2])) for p in outline]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
        pts.reverse()
    out = []

    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(pts) > 3:
        best = None
        for k in range(len(pts)):
            a, b, c = pts[k - 1], pts[k], pts[(k + 1) % len(pts)]
            v = side(a, b, c)
            if abs(v) <= 1e-9:                           # on a straight side: nothing to cut off
                best = (math.inf, k, None)
                break
            if v < 0 or any(side(a, b, p) >= -1e-9 and side(b, c, p) >= -1e-9 and side(c, a, p) >= -1e-9
                            for p in pts if p not in (a, b, c)):
                continue
            long_ = max(math.dist(a, b), math.dist(b, c), math.dist(c, a))
            if best is None or v / long_ ** 2 > best[0]:   # the fattest ear: no slivers
                best = (v / long_ ** 2, k, (a, b, c))
        if best is None:
            return out + W._triangles(pts)
        if best[2] is not None:
            out.append(best[2])
        del pts[best[1]]
    if side(*pts) > 1e-9:
        out.append(tuple(pts))
    return out


def _surface(st) -> Mesh:
    m = Mesh(st.id, "surface")
    slab = st.surface in P.SLABS
    cuts = _cuts(st)

    def z(p):
        return float(st.z(p[0], p[1]))
    if slab:
        ax, ay = st.axis
        nx, ny = -ay, ax
        off = st.at[0] * nx + st.at[1] * ny
        limits = [-math.inf] + [c + off for c in cuts] + [math.inf]
        for tri in _ears(st.outline):
            q = [p[0] * nx + p[1] * ny for p in tri]
            for lo, hi in zip(limits[:-1], limits[1:]):
                if max(q) <= lo or min(q) >= hi:
                    continue
                f = W._clip(tri, nx, ny, lo, hi)
                if len(f) < 3:
                    continue
                kind = st.surface
                if st.drain == "channel":
                    mid = sum(p[0] * nx + p[1] * ny for p in f) / len(f) - off
                    if st.pitch > 0:
                        mid -= st.pitch * math.floor(mid / st.pitch + 0.5)
                    kind = "drain" if abs(mid) < GRATE else kind
                m.poly([(x, y, z((x, y))) for x, y in f], [(x * ax + y * ay, y * ax - x * ay) for x, y in f], kind)
    line = _Line(st.outline, True)
    stops = set(line.at)
    for i, (a, b) in enumerate(zip(line.pts[:-1], line.pts[1:])):       # where the edge crosses a bend of the top
        qa, qb = float(st.across(*a)), float(st.across(*b))
        for c in cuts:
            if min(qa, qb) + 1e-6 < c < max(qa, qb) - 1e-6:
                stops.add(line.at[i] + (c - qa) / (qb - qa) * (line.at[i + 1] - line.at[i]))
    if st.edge == "kerb":
        for s, w in st.gaps:
            for q in (s - w / 2 - RAMP, s - w / 2, s + w / 2, s + w / 2 + RAMP):
                stops.add(q % line.length)
    stops = _spaced(sorted(stops), line.at)
    if st.edge == "none":
        if slab:
            m.strip([[(*p, z(p) - SLAB), (*p, z(p))] for p in (line.place(s) for s in stops)], ["slab_edge"])
        return m
    wide = st.edge_wide
    rows = []
    for s in stops:
        h = _kerb_height(st, s, line.length)
        b = min(BEVEL, h / 2)
        p, q, o = line.place(s), line.place(s, b), line.place(s, wide)
        g = z(p)
        rows.append([(*o, g - KERB_DEEP), (*o, g + h), (*q, g + h), (*p, g + h - b), (*p, g)])
    m.strip(rows, ["kerb"] * 4)
    return m


def _spaced(stops, must) -> list:
    """The stops, none within a millimetre of the one before; the corners stay."""
    out = []
    for s in stops:
        if out and s - out[-1] < 1e-3:
            if s in must:
                out[-1] = s
            continue
        out.append(s)
    return out


def _kerb_height(st, s: float, L: float) -> float:
    if st.edge != "kerb":
        return 0.0
    k = 1.0
    for g, w in st.gaps:
        d = abs(s - g) % L
        d = min(d, L - d)
        k = min(k, max(0.0, (d - w / 2) / RAMP))
    return DROPPED + (st.kerb - DROPPED) * min(k, 1.0)


# ------------------------------------------------------------------------------------------------------------ the quay

def spots(st, every: float, off: float = 1.0, need=None) -> list:
    """Places along a quay about ``every`` m apart, evenly on each straight stretch, ``off`` m clear of its corners; only
    those ``need(s)`` allows."""
    if every <= 0:
        return []
    at = P.along(st.points, st.closed)
    out = []
    for a, b in zip(at[:-1], at[1:]):
        L = b - a - 2 * off
        if L < 0:
            continue
        n = max(1, int(round(L / every)))
        out += [a + off + L * (i + 0.5) / n for i in range(n)]
    return [s for s in out if need is None or need(s)]


def fittings(st) -> dict:
    """Where a quay's bollards, fenders and ladders are (metres along it): fenders and ladders only where the bed is deep
    enough, a ladder never behind a fender, a bollard never on a ladder's way up."""
    def room(under):
        return lambda s: float(st.front(s)) < under - 0.2
    low = max(st.level - LADDER_WET, st.bed + 0.3)
    fenders = spots(st, st.fenders, 1.0, room(_fender_z(st)[0]))
    ladders = []
    for s in spots(st, st.ladders, 1.5, room(low)):
        for d in (0.0, 1.0, -1.0, 2.0, -2.0):
            q = s + d
            if all(abs(q - f) >= FENDER[0] / 2 + 0.5 for f in fenders) and room(low)(q) and _straight(st, q, 0.6):
                ladders.append(q)
                break
    bollards = []
    for s in spots(st, st.bollards, 1.0):
        near = [q for q in ladders if abs(q - s) < 1.0]
        s = near[0] + (1.0 if s >= near[0] else -1.0) if near else s
        if _straight(st, s, 0.4):
            bollards.append(s)
    return {"bollards": bollards, "fenders": fenders, "ladders": ladders}


def _straight(st, s: float, room: float) -> bool:
    at = P.along(st.points, st.closed)
    return any(a + room <= s <= b - room for a, b in zip(at[:-1], at[1:]))


def _fender_z(st) -> tuple:
    """A fender hangs from a little under the coping's edge, over the water's level when it can."""
    top = st.top - 0.25
    return (max(top - FENDER[1], st.bed + 0.3), top)


def _quay(st, detail: str, landings=(), neighbours=None) -> Mesh:
    m = Mesh(st.id, "quay")
    sg = 1.0 if st.water == "left" else -1.0
    pts = list(st.points)
    if sg > 0:                                    # so that the water is always on the right of the line that is drawn
        pts = pts[::-1]
    line = _Line(pts, st.closed)
    L = line.length
    if not st.closed and any(st.meets):            # mitred where another quay goes on
        m0, m1 = st.meets if sg < 0 else st.meets[::-1]
        r = _right([*([m0] if m0 else []), *pts, *([m1] if m1 else [])], False)
        line.right = r[bool(m0):bool(m0) + len(pts)]

    def flip(s):                                  # metres along the piece's own line -> along this one
        if sg < 0:
            return s
        return (P.along(st.points, True)[-2] - s) % L if st.closed else L - s
    foot, top, body = st.bed - 1.0, st.top, st.body
    fit = fittings(st)
    if landings:
        fit = {k: [s for s in v if all(abs(s - at) > half + .6 for at, half in landings)] for k, v in fit.items()}
    piles = st.wall == "sheet"
    skirt = max(top - COPE, st.bed + 0.2) if piles else foot
    # the coping (over a concrete wall: the whole wall), one section per corner
    stops = list(line.at)
    rows = []
    for s in stops:
        f, b, e = line.place(s), line.place(s, -body), line.place(s, -min(0.03, body / 4))
        back = top - max(COPE, 0.8)
        rows.append([(*f, skirt), (*f, top - 0.03), (*e, top), (*b, top), (*b, min(skirt, back))])
    face = "cope" if piles else "quay_wall"
    m.strip(rows, [face, "cope", "cope", face])
    if piles:
        m.strip([[(*line.place(s, -body), skirt), (*line.place(s), skirt)] for s in stops], ["cope"])
        _sheet(m, line, foot, skirt, detail)
    if not st.closed:
        for k in (0, 1):
            row = rows[-1][::-1] if k else rows[0]
            if neighbours is None:
                _cap(m, row, face)
                continue
            other = neighbours[k if sg < 0 else 1 - k]
            if other is not None:
                # The higher wall owns only the exposed riser. No pair of caps inside a mitre.
                if other < top:
                    p = row[1:4]
                    _cap(m, p + [(x, y, z - (top - other)) for x, y, z in reversed(p)], face)
                continue
            # A return along the open end. Turn the coping down into the bank past the heel.
            way = (1 if k else -1) * np.asarray(line.dir(-2 if k else 0))
            land = np.asarray(row[-1 if not k else 0][:2]) - row[0 if not k else -1][:2]
            back = np.asarray(row).copy()
            back[:, :2] += RETURN_LENGTH * way
            back[:, :2] += RETURN_BACK * land
            back[1:4, 2] -= .004
            m.strip([back.tolist(), row], [face, "cope", "cope", face])
            _cap(m, back.tolist(), face)
    if st.kerb > 0:
        _quay_kerb(m, st, line, [flip(s) for s in fit["ladders"]], top, [(flip(s), w) for s, w in landings],
                   neighbours if sg < 0 or neighbours is None else neighbours[::-1])
    for s in fit["bollards"]:
        _bollard(m, line, flip(s), top, detail)
    lo, hi = _fender_z(st)
    for s in fit["fenders"]:
        _fender(m, line, flip(s), lo, hi, detail)
    for s in fit["ladders"]:
        _ladder(m, line, flip(s), max(st.level - LADDER_WET, st.bed + 0.3), top, detail)
    return m


def _cap(m: Mesh, pts, kind: str) -> None:
    n = _normal(*pts)
    if n is not None:
        m.auto(pts, kind)


def _sheet(m: Mesh, line: _Line, foot: float, head: float, detail: str) -> None:
    """Sheet piling under the coping: a folded steel face, or a flat one in the simple detail."""
    half, deep = PILE
    prof = []                                                # (metres, metres behind the coping's face)
    for a, b in zip(line.at[:-1], line.at[1:]):
        n = max(1, int(round((b - a) / (2 * half)))) if detail == "full" else 0
        prof.append((a, 0.10))
        for i in range(n):
            w = (b - a) / n
            for f, d in ((0.10, 0.10), (0.30, 0.10 + deep), (0.70, 0.10 + deep), (0.90, 0.10)):
                prof.append((a + (i + f) * w, d))
    prof.append((line.at[-1], 0.10))
    m.strip([[(*line.place(s, -d), foot), (*line.place(s, -d), head)] for s, d in _apart(prof)], ["sheet_pile"])


def _apart(prof) -> list:
    out = []
    for p in prof:
        if not out or abs(p[0] - out[-1][0]) > 1e-6:
            out.append(p)
    return out


def _quay_kerb(m: Mesh, st, line: _Line, ladders, top: float, landings=(), neighbours=None) -> None:
    """The kerb on the edge, open where a ladder comes up."""
    h, b = st.kerb, min(0.05, st.kerb / 3)
    a0, a1 = 0.0, line.length
    cuts = sorted([(q - .45, q + .45) for q in ladders] + [(q - w, q + w) for q, w in landings])
    runs, s = [], a0
    for a, end in cuts:
        if a > s:
            runs.append((s, a))
        s = max(s, end)
    runs.append((s, a1))
    if line.closed and cuts and len(runs) > 1:                                  # the last run goes on into the first
        runs[0] = (runs[-1][0], runs[0][1] + a1)
        runs.pop()
    for s0, s1 in runs:
        if s1 - s0 < 0.3:
            continue
        stops = [s0] + [q for q in line.at + [v + a1 for v in line.at[1:]] if s0 + 0.01 < q < s1 - 0.01] + [s1]
        rows = []
        for q in stops:
            q = q - a1 if q > a1 + 1e-9 else q
            f0, f1, r1, r0 = (line.place(q, -d) for d in (0.08, 0.08 + b, 0.28 - b, 0.28))
            rows.append([(*f0, top), (*f0, top + h - b), (*f1, top + h), (*r1, top + h), (*r0, top + h - b), (*r0, top)])
        m.strip(rows, ["quay_kerb"] * 5)
        if not (line.closed and not cuts):
            if s0 > 0 or not neighbours or neighbours[0] != top:
                _cap(m, rows[0], "quay_kerb")
            if s1 < a1 or not neighbours or neighbours[1] != top:
                _cap(m, rows[-1][::-1], "quay_kerb")


def _bollard(m: Mesh, line: _Line, s: float, top: float, detail: str) -> None:
    """A tee-head bollard on its base plate, its arms along the quay."""
    x, y = line.place(s, -BOLLARD_BACK)
    d = line.dir(line.seg(s))
    n = 14 if detail == "full" else 8
    m.box((x, y), d, 0.62, 0.62, top, top + 0.04, "bollard", bottom=None)
    prof = ((0.24, 0.04), (0.16, 0.12), (0.14, 0.34), (0.17, 0.46), (0.17, 0.52), (0.10, 0.57))
    for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
        m.tube((x, y, top + z0), (x, y, top + z1), r0, "bollard", n, caps=False, r1=r1)
    m.tube((x, y, top + 0.569), (x, y, top + 0.57), 0.10, "bollard", n)
    for k in (-1, 1):
        m.tube((x + k * 0.05 * d[0], y + k * 0.05 * d[1], top + 0.43), (x + k * 0.32 * d[0], y + k * 0.32 * d[1], top + 0.46), 0.09,
               "bollard", n, r1=0.07)


def _fender(m: Mesh, line: _Line, s: float, lo: float, hi: float, detail: str) -> None:
    """A D-shaped rubber fender hung upright on the wall's face."""
    d = line.dir(line.seg(s))
    out = (d[1], -d[0])
    x, y = line.place(s)
    r = FENDER[0] / 2
    n = 8 if detail == "full" else 3
    ring = [(-r, 0.0), (-r, 0.15)] + [(-r * math.cos(math.pi * i / n), 0.15 + r * math.sin(math.pi * i / n)) for i in range(1, n)] \
        + [(r, 0.15), (r, 0.0)]
    pts = [(x + a * d[0] + b * out[0], y + a * d[1] + b * out[1]) for a, b in ring]
    m.prism(pts if W._area(pts) > 0 else pts[::-1], lo, hi, "fender", "fender", "fender")


def _ladder(m: Mesh, line: _Line, s: float, lo: float, top: float, detail: str) -> None:
    """A steel ladder on the wall's face, from under the water to the top, its stiles bent over as hand grips."""
    d = line.dir(line.seg(s))
    out = (d[1], -d[0])
    x, y = line.place(s)

    def at(a, b, z):
        return (x + a * d[0] + b * out[0], y + a * d[1] + b * out[1], z)
    n = 6 if detail == "full" else 4
    for k in (-0.22, 0.22):
        pts = [at(k, 0.15, lo), at(k, 0.15, top + 0.30), at(k, 0.05, top + 0.42), at(k, -0.35, top + 0.42), at(k, -0.45, top)]
        for a, b in zip(pts[:-1], pts[1:]):
            m.tube(a, b, 0.022, "ladder", n)
        for z in _heights(lo + 0.3, top - 0.3, 2.0):
            m.tube(at(k, 0.0, z), at(k, 0.15, z), 0.018, "ladder", 4, caps=False)
    for z in _heights(lo + 0.15, top - 0.02, RUNG):
        m.tube(at(-0.22, 0.15, z), at(0.22, 0.15, z), 0.014, "ladder", n, caps=False)


def _heights(lo: float, hi: float, step: float) -> list:
    if hi <= lo:
        return [lo]
    n = max(1, int(round((hi - lo) / step)))
    return [lo + (hi - lo) * i / n for i in range(n + 1)]


# ----------------------------------------------------------------------------------------------------------- the fence

def _ground(t: T.Terrain, line: _Line, s0: float, s1: float, side: float = 0.0):
    """The ground along a straight piece of a line, dense enough for the grid's own bends: (metres, heights)."""
    n = max(2, int(math.ceil((s1 - s0) / (t.step / 4))) + 1)
    s = np.linspace(s0, s1, n)
    i = line.seg((s0 + s1) / 2)
    ux, uy = line.dir(i)
    a = line.pts[i]
    # … and exactly where the line crosses the grid's lines: on a terrace the ground bends there by metres
    cross = [s]
    for p, d, o in ((a[0] + uy * side, ux, t.origin[0]), (a[1] - ux * side, uy, t.origin[1])):
        if abs(d) > 1e-9:
            f0, f1 = sorted((p + d * (v - line.at[i]) - o) / t.step for v in (s0, s1))
            cross.append(line.at[i] + (np.arange(math.ceil(f0), math.floor(f1) + 1) * t.step + o - p) / d)
    s = np.unique(np.clip(np.concatenate(cross), s0, s1))
    s = s[np.concatenate([[True], np.diff(s) > 1e-6])]
    s[-1] = s1
    f = s - line.at[i]
    return s, np.asarray(t.height(a[0] + ux * f + uy * side, a[1] + uy * f - ux * side), float)


def ground_key(t: T.Terrain, st) -> bytes:
    """The ground a fence stands on, as bytes: another key = the fence has to be drawn again."""
    line = _Line(st.points, st.closed)
    return b"".join(_ground(t, line, a, b, side)[1].astype(np.float32).tobytes()
                    for a, b in zip(line.at[:-1], line.at[1:]) for side in ((0.0, 0.12) if st.gates else (0.0,)))


def bays(t: T.Terrain, st) -> list:
    """The bays of a fence between its gates and corners: dicts with ``s0``, ``s1``, the heights of the top at both ends
    ``z0``, ``z1`` (at least ``height`` over the ground everywhere between) and ``low`` = the bottom edge [(s, z), …]
    that follows the ground ``GAP`` over it. Steeper than ``RAKE``, or where the ground steps: a level top."""
    line = _Line(st.points, st.closed)
    out = []
    for a, b in zip(line.at[:-1], line.at[1:]):
        s = a
        for g, w, _k, _o in st.gates:
            if a - 1e-6 <= g <= b + 1e-6 and g - w / 2 >= a - 1e-6 and g + w / 2 <= b + 1e-6:
                out += _run(t, st, line, s, g - w / 2)
                s = g + w / 2
        out += _run(t, st, line, s, b)
    return out


def _run(t, st, line, s0, s1) -> list:
    if s1 - s0 < 0.05:
        return []
    n = max(1, int(math.ceil((s1 - s0) / st.post - 1e-9)))
    cuts = [s0 + (s1 - s0) * i / n for i in range(n + 1)]
    out = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        out += _bay(t, st, line, a, b)
    return out


def _bay(t, st, line, a, b) -> list:
    s, G = _ground(t, line, a, b)
    chord = G[0] + (G[-1] - G[0]) * (s - a) / (b - a)
    off = G - chord
    i = int(np.argmax(np.abs(off)))
    if abs(off[i]) > DEVIATE and b - a >= 2 * BAY_LEAST:
        m = min(max(float(s[i]), a + BAY_LEAST), b - BAY_LEAST)
        return _bay(t, st, line, a, m) + _bay(t, st, line, m, b)
    if abs(off[i]) > DEVIATE or abs(G[-1] - G[0]) > RAKE * (b - a):
        z0 = z1 = float(G.max()) + st.height
    else:
        up = max(float(off.max()), 0.0)
        z0, z1 = float(G[0]) + st.height + up, float(G[-1]) + st.height + up
    return [{"s0": a, "s1": b, "z0": z0, "z1": z1, "low": _simple(s, G + GAP)}]


def _simple(s, z, tol: float = 0.01) -> list:
    """The points a line through (s, z) needs to stay within ``tol`` of all of them."""
    keep = {0, len(s) - 1}
    todo = [(0, len(s) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        c = z[a] + (z[b] - z[a]) * (s[a:b + 1] - s[a]) / (s[b] - s[a])
        k = a + int(np.argmax(np.abs(z[a:b + 1] - c)))
        if abs(z[k] - c[k - a]) > tol:
            keep.add(k)
            todo += [(a, k), (k, b)]
    return [(float(s[i]), float(z[i])) for i in sorted(keep)]


def _fence(t: T.Terrain, st, detail: str) -> Mesh:
    m = Mesh(st.id, "fence")
    line = _Line(st.points, st.closed)
    posts = {}                                                # metres along -> [top, thick]

    def post(s, z, thick):
        s = 0.0 if st.closed and abs(s - line.length) < 1e-6 else s
        k = round(s, 4)
        p = posts.setdefault(k, [z, thick, s])
        p[0], p[1] = max(p[0], z), max(p[1], thick)
    for b in bays(t, st):
        for s, z in ((b["s0"], b["z0"]), (b["s1"], b["z1"])):
            post(s, z, 0.06)
        _panel(m, st, line, b, detail)
    for s in line.at:
        if round(s, 4) in posts:
            posts[round(s, 4)][1] = 0.08
    for g in st.gates:
        gt = gate(t, st, g)
        for s in (g[0] - g[1] / 2, g[0] + g[1] / 2):
            post(s, gt["top"], 0.12)
        _gate(m, st, line, gt, detail)
    for z, thick, s in posts.values():
        x, y = line.place(s)
        foot = float(t.height(x, y)) - 0.10
        if thick > 0.1:
            m.box((x, y), line.dir(line.seg(s)), thick, thick, foot, z + 0.08, "fence_steel", bottom=None)
        else:
            m.tube((x, y, foot), (x, y, z + 0.04), thick / 2, "fence_steel", 8 if detail == "full" else 5)
    return m


def _panel(m: Mesh, st, line: _Line, b: dict, detail: str) -> None:
    s0, s1, low = b["s0"], b["s1"], b["low"]

    def top(s):
        return b["z0"] + (b["z1"] - b["z0"]) * (s - s0) / (s1 - s0)

    def p(s, z, side=0.0):
        return (*line.place(s, side), z)
    if st.style == "palisade" and detail == "full":
        n = max(1, int(round((s1 - s0) / PALE[0])))
        d = line.dir(line.seg((s0 + s1) / 2))
        ls, lz = [q[0] for q in low], [q[1] for q in low]
        for i in range(n):
            s = s0 + (s1 - s0) * (i + 0.5) / n
            _pale(m, line.place(s, 0.035), d, max(float(np.interp(s + k * PALE[1] / 2, ls, lz)) for k in (-1, 0, 1)), top(s))
    else:
        kind = "fence_wire" if st.style == "mesh" else "fence_pales"
        for (a, za), (c, zc) in zip(low[:-1], low[1:]):
            m.quad(p(a, za), p(c, zc), p(c, top(c)), p(a, top(a)), kind, ((a, 0.0), (c, 0.0), (c, top(c) - zc), (a, top(a) - za)))
    drop = 0.02 if st.style == "mesh" else 0.25
    m.beam(p(s0, top(s0) - drop), p(s1, top(s1) - drop), 0.04, 0.04, "fence_steel", ends=False)
    under = min(top(s) - z for s, z in low) - 0.10             # the lower rail: over the highest ground of the bay
    if under > 0.5:
        m.beam(p(s0, top(s0) - under), p(s1, top(s1) - under), 0.04, 0.04, "fence_steel", ends=False)


def _pale(m: Mesh, at, d, lo: float, hi: float) -> None:
    """One flat steel pale with a pointed head."""
    w, th = PALE[1] / 2, PALE[2] / 2
    o = (-d[1] * th, d[0] * th)
    front = [(-w, lo), (w, lo), (w, hi - 0.06), (0.0, hi), (-w, hi - 0.06)]
    ring = [[(at[0] + a * d[0] + k * o[0], at[1] + a * d[1] + k * o[1], z) for a, z in front] for k in (-1, 1)]
    m.auto(ring[0], "fence_steel")
    m.auto(ring[1][::-1], "fence_steel")
    for i in range(1, 5):
        j = (i + 1) % 5
        m.auto((ring[0][j], ring[0][i], ring[1][i], ring[1][j]), "fence_steel")


def gate(t: T.Terrain, st, g) -> dict:
    """A gate worked out: ``low`` / ``top`` of its leaves (over the highest ground in its opening) and ``leaves`` = [(the
    leaf's first point, its unit direction, its length)] as far open as it says. A swing gate opens to the left of the
    line; a sliding one runs along the fence, 12 cm to its right, to where there is room."""
    line = _Line(st.points, st.closed)
    s, w, kind, wide = g
    a, b = s - w / 2, s + w / 2
    i = line.seg(s)
    d = line.dir(i)
    G = _ground(t, line, a, b)[1]
    low = float(G.max()) + GATE_GAP
    clear = 0.10
    if kind == "slide":
        after, before = line.at[i + 1] - b, a - line.at[i]
        way = 1.0 if after >= before else -1.0
        low = max(low, float(_ground(t, line, *sorted((a + way * wide * w, b + way * wide * w)), 0.12)[1].max()) + GATE_GAP) \
            if wide > 0 and max(after, before) >= w else low
        x, y = line.place(max(a - 0.05, line.at[i]), 0.12)
        leaves = [((x + way * wide * w * d[0], y + way * wide * w * d[1]), d, min(b + 0.05, line.at[i + 1]) - max(a - 0.05, line.at[i]))]
        room = max(after, before)
    else:
        n = 2 if w > TWO_LEAVES else 1
        c, q = P.unit(90.0 * wide)
        L = (w - 2 * clear - (0.02 if n == 2 else 0.0)) / n
        leaves = [(line.place(a + clear), (d[0] * c - d[1] * q, d[1] * c + d[0] * q), L)]
        if n == 2:
            leaves.append((line.place(b - clear), (-d[0] * c - d[1] * q, -d[1] * c + d[0] * q), L))
        room = w
    return {"s": s, "width": w, "kind": kind, "low": low, "top": max(float(G.max()) + st.height, low + 0.4), "leaves": leaves,
            "dip": float(G.max() - G.min()), "room": room}


def _gate(m: Mesh, st, line: _Line, g: dict, detail: str) -> None:
    lo, hi = g["low"], g["top"]
    for (x, y), d, L in g["leaves"]:
        def p(a, z):
            return (x + a * d[0], y + a * d[1], z)
        e = 0.03
        for a, b in ((p(0, lo + e), p(L, lo + e)), (p(0, hi - e), p(L, hi - e)), (p(e, lo), p(e, hi)), (p(L - e, lo), p(L - e, hi))):
            m.beam(a, b, 0.06, 0.06, "fence_steel")
        if L > 2.5:
            m.beam(p(e, lo + e), p(L - e, hi - e), 0.04, 0.04, "fence_steel", ends=False)
        if st.style == "palisade" and detail == "full":
            n = max(1, int(round(L / PALE[0])))
            for i in range(n):
                q = p(L * (i + 0.5) / n, 0)
                _pale(m, q[:2], d, lo + 0.06, hi - 0.06)
        else:
            m.quad(p(0, lo), p(L, lo), p(L, hi), p(0, hi), "fence_wire" if st.style == "mesh" else "fence_pales",
                   ((0.0, 0.0), (L, 0.0), (L, hi - lo), (0.0, hi - lo)))


def fence_problems(t: T.Terrain, st) -> list:
    """Gates that cannot open, a road without a gate."""
    out = []
    line = _Line(st.points, st.closed)
    for g in st.gates:
        w = gate(t, st, g)
        if w["dip"] > 0.3:
            out.append(f"The ground under the gate at {g[0]:.0f} m is not level ({w['dip']:.1f} m): there is a gap under it")
        if g[2] == "slide" and w["room"] < g[1] - 1e-6:
            out.append(f"The gate at {g[0]:.0f} m has no room to slide open: the fence is straight for {w['room']:.1f} m beside it")
        if g[2] == "swing" and _hits(t, st, g, w["low"]):
            out.append(f"The gate at {g[0]:.0f} m hits the ground when it opens: level the ground there, or make it slide")
    from . import roads as R
    for r in R.roads(t):
        q = r.line().xy
        for a, b in zip(line.pts[:-1], line.pts[1:]):
            for u, v in _crossings(np.array(a), np.array(b), q):
                s = line.at[line.pts.index(a)] + u
                if not any(abs(s - g[0]) <= g[1] / 2 for g in st.gates):
                    out.append(f"It crosses '{r.id}' at {s:.0f} m without a gate")
    return out


def _hits(t, st, g, low) -> bool:
    for f in (0.25, 0.5, 0.75, 1.0):
        for (x, y), d, L in gate(t, st, (g[0], g[1], "swing", f))["leaves"]:
            a = np.linspace(0.0, L, max(3, int(L / 0.25)))
            if float(np.max(t.height(x + a * d[0], y + a * d[1]))) > low:
                return True
    return False


def _crossings(a, b, q) -> list:
    """Where the segment a-b crosses the line q: (metres along a-b, index)."""
    d = b - a
    L = float(np.sqrt(d @ d))
    n = np.array([-d[1], d[0]]) / L
    f = (q - a) @ n
    i = np.nonzero((f[:-1] > 0) != (f[1:] > 0))[0]
    p = q[i] + (q[i + 1] - q[i]) * (f[i] / (f[i] - f[i + 1]))[:, None]
    u = (p - a) @ d / L
    return [(float(x), int(k)) for x, k in zip(u, i) if 0.0 <= x <= L]
