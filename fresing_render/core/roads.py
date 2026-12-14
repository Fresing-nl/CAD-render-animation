"""Roads on the terrain (prep 0629 prototype; design ``tasks/0629_prep/DESIGN.md``). No Blender.

A road is a **stamp** of ``core/terrain.py`` (``@T.stamp_kind("road")``, ``tasks/0627/TERRAIN-API.md`` §4): it owns
its corridor of ground and is applied on top of the user's work, so moving or removing it leaves no mark.

- **The line:** the clicked points through ``core/path_c2.Line`` – the C2 curve study 0598 settled for everything that
  drives, so a vehicle "along this road" follows exactly the road's line.
- **The levels:** the road's own height line, stored as heights every ~``LEVEL_STEP`` metres along it (``levels``).
  ``fit`` works them out from the ground under the line (smoothed, at most ``max_grade``, through the ``pins``); a
  brush beside or under the road never moves them by itself (the road is like the pad: its height is a setting) –
  with ``follow`` on the Blender side fits them again at the end of a stroke that met the road. So ``shape`` depends
  only on the road's settings and the heights so far at the point: exact at any points (the 5 cm fine tiles too).
- **The cross-section** (``section``): carriageway with a crown (``camber``), then either a kerb (an up-stand of
  ``kerb_h``) and a pavement of ``walk`` metres, or a shoulder of ``shoulder`` metres falling 4 %; then the **banks**:
  fill 1 : ``fill`` down to the ground, cut 1 : ``cut`` up to it – one clamp of the heights so far, so a bank follows
  every later brush stroke at once and ends where it meets the ground. ``reach`` caps how far a bank goes (bounds).
- **Paint:** the carriageway's slot (asphalt), the shoulder's (gravel), the pavement's (concrete) – the Map view, the
  Vehicles lane's grip and 0628's "what grows here" read them. ``surface`` "ribbon" = a mesh of its own on top (crisp
  edges, kerbs, markings – ``mesh``); "paint" = only painted ground (a gravel site track).
- **Keep:** no plants on the corridor nor within ``reach`` metres of it (0628's contract: ``keep(X, Y, reach)``).
- **Joins (T-junctions):** a road whose end lies on another road's edge (``join``) ends there at that road's surface
  (a pin) and is applied after it (``tier``): its carriageway wins over the other's kerb, its end bank stays inside the
  clamp band. The other road's kerb mesh and edge line have a gap there (``mesh(road, others)``) – derived, not saved.

Deterministic (CLAUDE.md 8, task 0184): only + - * / sqrt floor and comparisons in what ``shape`` / ``paint`` write.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import path_c2 as C
from . import terrain as T

LEVEL_STEP = 5.0          # m between stored levels (a 500 m road: 101 numbers)
DENSE = 0.25              # m between the centre line's dense points (chord error on a 15 m bend: 0.5 mm)
MESH_STEP = 1.0           # m between the ribbon's cross-sections (sagitta on a 15 m bend: 8 mm)
FIT_STEP = 1.0            # m between the ground samples of ``fit``
VERGE = 0.6               # m of level verge behind a pavement before its bank (> one 0.5 m cell)
LIFT = 0.005              # m the ribbon is drawn over the stamped ground (DESIGN §measured: the ground's quads)
SHOULDER_FALL = 0.04      # shoulders fall 4 % away from the road
WALK_FALL = 0.02          # a pavement falls 2 % towards the kerb
KERB_W = 0.15             # m: the kerb stone's top
REACH_MAX = 40.0          # m: the furthest a bank may go (a bank cut off there is a problem in words)
EDGE_SOFT = 0.15          # m: the paint's soft edge
JOIN_FADE = 10.0          # m: a joined end's crown fades out over this
COARSE = 16               # dense points per coarse segment in ``locate`` (4 m)
FINE_WINDOW = 6           # dense segments either side of the coarse chord's station (a 4 m chord's sagitta on a
#                           6 m bend is 0.33 m: 1.3 segments)
BATCH = 65536             # points per batch of ``locate``'s fine step
AREA_LEN = 24.0           # m of line per refresh rectangle (``areas``)
CHUNK = 4                 # coarse segments per search piece in ``locate``


@dataclass(frozen=True)
class RoadKind:
    id: str
    words: str
    width: float          # carriageway, m
    lanes: int
    camber: float         # crown fall each way (share)
    kerb_h: float         # 0 = no kerb
    walk: float           # pavement width behind the kerb (kerb_h > 0 only)
    shoulder: float       # shoulder width (no kerb)
    surface: str          # "ribbon" | "paint"
    markings: str         # "none" | "centre" | "edges" | "edges_centre"
    r_min: float          # tightest bend before a warning, m
    max_grade: float
    fill: float           # horizontal per vertical
    cut: float


KINDS = {k.id: k for k in (
    RoadKind("yard", "Yard road", 6.0, 2, 0.01, 0.0, 0.0, 0.5, "ribbon", "none", 9.0, 0.08, 2.0, 1.5),
    RoadKind("lane", "Country lane", 3.5, 1, 0.025, 0.0, 0.0, 0.75, "ribbon", "none", 12.0, 0.10, 2.0, 1.5),
    RoadKind("road", "Two-lane road", 7.0, 2, 0.025, 0.0, 0.0, 1.5, "ribbon", "edges_centre", 40.0, 0.06, 2.0, 1.5),
    RoadKind("street", "Street with kerbs", 6.5, 2, 0.025, 0.12, 1.8, 0.0, "ribbon", "centre", 15.0, 0.08, 2.0, 1.5),
    RoadKind("track", "Site track (gravel)", 5.0, 1, 0.03, 0.0, 0.0, 0.5, "paint", "none", 10.0, 0.12, 1.5, 1.0),
)}
SURFACES = ("ribbon", "paint")
MARKINGS = ("none", "centre", "edges", "edges_centre")


GRADE_PASSES = 6          # rounding + clipping of the levels (fit)


def _cr(levels: np.ndarray, u: np.ndarray) -> np.ndarray:
    """Catmull-Rom through uniform ``levels`` at fractional index ``u`` (clipped): arithmetic only."""
    n = len(levels)
    if n == 1:
        return np.full(np.shape(u), float(levels[0]))
    u = np.clip(u, 0.0, n - 1.0)
    i = np.minimum(np.floor(u).astype(np.int64), n - 2)
    f = u - i
    p1 = levels[i]
    p2 = levels[i + 1]
    p0 = np.where(i > 0, levels[np.maximum(i - 1, 0)], 2 * p1 - p2)
    p3 = np.where(i + 2 < n, levels[np.minimum(i + 2, n - 1)], 2 * p2 - p1)
    f2, f3 = f * f, f * f * f
    return 0.5 * (2 * p1 + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f2 + (-p0 + 3 * p1 - 3 * p2 + p3) * f3)


@T.stamp_kind("road")
@dataclass
class Road(T.Stamp):
    """One road. Every field is a saved setting (``to_data``); ``new(kind, points)`` fills them from a kind."""
    points: tuple = ((0.0, 0.0), (40.0, 0.0))
    kind: str = "yard"
    width: float = 6.0
    camber: float = 0.01
    kerb_h: float = 0.0
    walk: float = 0.0
    shoulder: float = 0.5
    surface: str = "ribbon"
    markings: str = "none"
    max_grade: float = 0.08
    fill: float = 2.0
    cut: float = 1.5
    levels: tuple = (0.0, 0.0)       # the height line, uniform along the road (``fit``)
    reach: float = 10.0              # m a bank may reach past the corridor (``fit`` sets it)
    pins: tuple = ()                 # ((point index, z), …): heights the user typed, a join's end
    follow: bool = True              # fit again after a brush stroke met it
    joins: tuple = ("", "")          # the road its start / end lies on ("" = none)
    ends: tuple = ((), ())           # per joined end: that road's surface there as a plane (x0, y0, z0, gx, gy)
    tier: int = 0                    # 1 + the tier of a road it joins: applied after it
    slot: int = 3                    # carriageway paint (asphalt)
    shoulder_slot: int = 1           # gravel
    walk_slot: int = 4               # concrete
    id: str = "road 1"

    # ---- derived (not saved: leading underscore) -------------------------------------------------------------------
    def __post_init__(self):
        self._key = None
        self._stale = False

    @property
    def order(self):                 # a property: not in vars(), so never saved
        return 30.0 + 0.1 * self.tier

    def line(self) -> C.Line:
        key = tuple(tuple(float(v) for v in p) for p in self.points)
        if self._key != key:
            self._line = C.Line(key, DENSE)
            self._key = key
        return self._line

    @property
    def half(self) -> float:
        return 0.5 * self.width

    @property
    def edge(self) -> float:
        """Where the ribbon ends: the carriageway's edge, or the pavement's outer edge behind a kerb."""
        return self.half + (self.walk if self.kerb_h > 0 else 0.0)

    @property
    def outer(self) -> float:
        """Half the corridor: carriageway + shoulder, or + kerb, pavement and a level verge (``VERGE``): the banks
        start at least one ground cell beyond the ribbon, so the ground's quads never rise over its edge."""
        return self.half + (self.walk + VERGE if self.kerb_h > 0 else self.shoulder)

    def check(self):
        if len(tuple(self.points)) < 2:
            raise T.TerrainError("A road needs two points or more")
        self.points = tuple(tuple(T._number(v, "A road's points") for v in p) for p in self.points)
        for p in self.points:
            if len(p) != 2:
                raise T.TerrainError("A road's points need x and y")
        if T._number(self.width, "A road's width") < 1.0:
            raise T.TerrainError("A road needs a width of 1 m or more")
        for v, what in ((self.camber, "camber"), (self.kerb_h, "kerb height"), (self.walk, "pavement"),
                        (self.shoulder, "shoulder"), (self.max_grade, "steepest grade")):
            if T._number(v, f"A road's {what}") < 0:
                raise T.TerrainError(f"A road's {what} cannot be below 0")
        if T._number(self.fill, "A road's fill slope") <= 0 or T._number(self.cut, "A road's cut slope") <= 0:
            raise T.TerrainError("A road's banks need a slope above 0 (metres across per metre up)")
        if not 0 <= T._number(self.reach, "A road's bank reach") <= REACH_MAX:
            raise T.TerrainError(f"A road's banks reach 0 to {REACH_MAX:g} m")
        if self.surface not in SURFACES:
            raise T.TerrainError(f"A road's surface is one of {', '.join(SURFACES)}")
        if self.markings not in MARKINGS:
            raise T.TerrainError(f"A road's markings are one of {', '.join(MARKINGS)}")
        self.levels = tuple(T._number(v, "A road's levels") for v in self.levels)
        if len(tuple(self.ends)) != 2:
            raise T.TerrainError("A road has two ends")
        self.ends = tuple(tuple(T._number(v, "A road's joined end") for v in e) for e in self.ends)
        if any(len(e) not in (0, 5) for e in self.ends):
            raise T.TerrainError("A road's joined end is a plane of five numbers")
        if not self.levels:
            raise T.TerrainError("A road needs its levels")
        for s in (self.slot, self.shoulder_slot, self.walk_slot):
            if not (isinstance(s, int) and -1 <= s < T.SLOTS):
                raise T.TerrainError(f"A road's ground slots are 0 to {T.SLOTS - 1}, or -1 for no paint")
        try:
            self.line()
        except ValueError as e:
            raise T.TerrainError(f"A road's line: {e}") from None

    # ---- geometry ----------------------------------------------------------------------------------------------------
    def bounds(self):
        xy = self.line().xy
        r = self.outer + self.reach + 1.0
        return (float(xy[:, 0].min()) - r, float(xy[:, 1].min()) - r,
                float(xy[:, 0].max()) + r, float(xy[:, 1].max()) + r)

    def areas(self):
        """One rectangle per ``AREA_LEN`` metres of line, each as wide as the corridor and its banks."""
        ln = self.line()
        r = self.outer + self.reach + 1.0
        n = max(1, int(math.ceil(ln.length / AREA_LEN)))
        cut = np.searchsorted(ln.s, np.linspace(0.0, ln.length, n + 1))
        out = []
        for i in range(n):
            xy = ln.xy[cut[i]:max(cut[i + 1] + 1, cut[i] + 2)]
            out.append((float(xy[:, 0].min()) - r, float(xy[:, 1].min()) - r,
                        float(xy[:, 0].max()) + r, float(xy[:, 1].max()) + r))
        return out

    def locate(self, X, Y, far: float | None = None):
        """For points X, Y (any shape): station ``s`` (clipped to the road), signed offset ``o`` (+ = left),
        overshoot ``a`` past an end (0 along the road), and ``near`` (False: further than ``far`` from the line –
        its s / o / a mean nothing). Two levels: the nearest piece of a coarse line (every ``COARSE`` dense points),
        then the nearest dense segment in it and its two neighbours."""
        X = np.asarray(X, float)
        Y = np.asarray(Y, float)
        shp = X.shape
        x, y = X.ravel(), Y.ravel()
        ln = self.line()
        P, S = ln.xy, ln.s
        far = (self.outer + self.reach + 1.0) if far is None else far
        nseg = len(P) - 1
        ci = np.r_[np.arange(0, nseg, COARSE), nseg]                  # coarse points = dense indices
        kc, dc, tc = _nearest_segment(P[ci], x, y, far + 1.0)           # coarse segment per point (-1: too far)
        bs = np.zeros(x.shape)
        bo = np.zeros(x.shape)
        best = np.full(x.shape, np.inf)
        idx = np.nonzero(kc >= 0)[0]
        W = 2 * FINE_WINDOW + 1
        Sc = S[ci]
        for b0 in range(0, len(idx), BATCH):
            q = idx[b0:b0 + BATCH]
            s_c = Sc[kc[q]] + tc[q] * (Sc[kc[q] + 1] - Sc[kc[q]])     # the station on the coarse chord
            first = np.clip(np.searchsorted(S, s_c) - 1 - FINE_WINDOW, 0, max(nseg - W, 0))
            seg = np.minimum(first[:, None] + np.arange(W)[None, :], nseg - 1)
            A, B = P[seg], P[seg + 1]
            dx, dy = B[..., 0] - A[..., 0], B[..., 1] - A[..., 1]
            L2 = dx * dx + dy * dy
            px, py = x[q][:, None], y[q][:, None]
            t = np.clip(((px - A[..., 0]) * dx + (py - A[..., 1]) * dy) / L2, 0.0, 1.0)
            qx, qy = A[..., 0] + t * dx - px, A[..., 1] + t * dy - py
            d2 = qx * qx + qy * qy
            k = d2.argmin(1)
            r = np.arange(len(q))
            sk = seg[r, k]
            tk = t[r, k]
            best[q] = d2[r, k]
            bs[q] = S[sk] + tk * (S[sk + 1] - S[sk])
            bo[q] = (dx[r, k] * (y[q] - P[sk, 1]) - dy[r, k] * (x[q] - P[sk, 0])) / np.sqrt(L2[r, k])
        # an end: the overshoot along the end's tangent, the offset across it
        L = ln.length
        bs = np.where(bs >= L - 1e-9, L, bs)
        a = np.zeros(x.shape)
        for end, s_end, sign in ((0, 0.0, -1.0), (-1, L, 1.0)):
            on = np.isfinite(best) & (bs == s_end)
            if on.any():
                tx, ty = ln.t[end]
                ex, ey = x[on] - P[end, 0], y[on] - P[end, 1]
                along = sign * (ex * tx + ey * ty)
                a[on] = np.maximum(along, 0.0)
                bo[on] = tx * ey - ty * ex
        near = np.isfinite(best) & (best <= far * far)
        return bs.reshape(shp), bo.reshape(shp), a.reshape(shp), near.reshape(shp)

    def z_centre(self, s):
        """The road's height line at stations ``s`` (m)."""
        L = self.line().length
        lv = np.asarray(self.levels, float)
        u = np.asarray(s, float) / (L if L > 0 else 1.0) * (len(lv) - 1)
        return _cr(lv, u)

    def section(self, s, o):
        """The road's own surface at station s, offset o (m): crown, kerb + pavement or shoulder; outside the
        corridor (|o| > outer) the corridor's outer edge height (the banks start there). Near a joined end the
        carriageway turns into the other road's surface there (``ends``: a plane taken at the join) – the mouth meets
        it without a step, whatever that road's grade and crown."""
        s = np.asarray(s, float)
        o = np.asarray(o, float)
        zc = self.z_centre(s)
        d = np.abs(o)
        h, w = self.half, self.outer
        oc = np.clip(o, -h, h)
        carr = zc - self.camber_at(s) * np.abs(oc)
        if any(self.ends):
            ln = self.line()
            L = ln.length
            cx, cy = np.interp(s, ln.s, ln.xy[:, 0]), np.interp(s, ln.s, ln.xy[:, 1])
            tx, ty = np.interp(s, ln.s, ln.t[:, 0]), np.interp(s, ln.s, ln.t[:, 1])
            tl = np.sqrt(tx * tx + ty * ty)
            px, py = cx - ty / tl * oc, cy + tx / tl * oc
            for k, pl in enumerate(self.ends):
                if not pl:
                    continue
                x0, y0, z0, gx, gy = pl
                wgt = T.smoothstep(JOIN_FADE, 0.0, s if k == 0 else L - s)
                carr = carr + (z0 + gx * (px - x0) + gy * (py - y0) - carr) * wgt
        beyond = np.minimum(np.maximum(d - h, 0.0), w - h)
        if self.kerb_h > 0:
            return np.where(d > h, carr + self.kerb_h + WALK_FALL * np.minimum(beyond, self.walk), carr)
        return np.where(d > h, carr - SHOULDER_FALL * beyond, carr)

    def camber_at(self, s):
        """The crown fades out over the last ``JOIN_FADE`` metres to a joined end (the mouth meets the other road's
        surface without a dip)."""
        c = np.full(np.shape(s), float(self.camber))
        L = self.line().length
        if self.joins[0]:
            c = c * T.smoothstep(0.0, JOIN_FADE, np.asarray(s, float))
        if self.joins[1]:
            c = c * T.smoothstep(L, L - JOIN_FADE, np.asarray(s, float))
        return c

    def outer_z(self, s):
        """The corridor's outer edge height (where the banks start)."""
        return self.section(s, np.full(np.shape(s), self.outer))

    # ---- the stamp protocol ------------------------------------------------------------------------------------------
    def shape(self, X, Y, H):
        s, o, a, near = self.locate(X, Y)
        if not near.any():
            return H
        H = np.asarray(H, float)
        out = H.copy()
        d = np.abs(o)
        inside = near & (a <= 0.0) & (d <= self.outer)
        road = self.section(s, o)
        # banks: distance outside the corridor (along an end too)
        D = np.sqrt(np.maximum(d - self.outer, 0.0) ** 2 + a * a)
        ze = self.section(s, np.clip(o, -self.outer, self.outer))
        low = ze - D / self.fill            # a fill bank falls this way
        high = ze + D / self.cut            # a cut bank rises this way
        banked = np.minimum(np.maximum(H, low), high)
        # past the reach: back to the ground over the last 2 m (a bank cut off there is a problem in words)
        k = T._fall(self.reach, max(self.reach - 2.0, 0.0), D)
        banked = H + (banked - H) * k
        out = np.where(near, banked, H)
        out = np.where(inside, road, out)
        return out

    def _weights(self, X, Y):
        s, o, a, near = self.locate(X, Y, far=self.outer + 1.0)
        d = np.abs(o)
        along = T.smoothstep(EDGE_SOFT, 0.0, a) * near
        carr = T.smoothstep(self.half + EDGE_SOFT, self.half, d) * along
        side_to = self.edge if self.kerb_h > 0 else self.outer
        side = T.smoothstep(side_to + EDGE_SOFT, side_to, d) * along * (1.0 - carr)
        return carr, side

    def paint(self, X, Y, W):
        carr, side = self._weights(X, Y)
        if not (carr.any() or side.any()):
            return None
        if self.slot >= 0:
            W = T._give(W, self.slot, carr)
        s2 = self.walk_slot if self.kerb_h > 0 else self.shoulder_slot
        if s2 >= 0:
            W = T._give(W, s2, side)
        return W

    def keep(self, X, Y, reach: float = 0.0):
        s, o, a, near = self.locate(X, Y, far=self.outer + reach + 2.0)
        D = np.sqrt(np.maximum(np.abs(o) - self.outer, 0.0) ** 2 + a * a)
        k = T.smoothstep(0.5 + reach, 1.5 + reach, D)
        return np.where(near, k, 1.0)

    def base_changed(self, rect):
        """A brush changed the ground: the banks follow at once (``_refresh`` of the brushed window runs ``shape``
        there); the levels only when ``follow`` is on, at the stroke's end (``fit_stale``) – never per dab."""
        if self.follow:
            x0, y0, x1, y1 = self.bounds()
            if not (rect[2] < x0 or rect[0] > x1 or rect[3] < y0 or rect[1] > y1):
                self._stale = True
        return None


# --------------------------------------------------------------------------------------------------------------------
# making, fitting, joining
# --------------------------------------------------------------------------------------------------------------------

def new(kind: str, points, id: str = "road 1", **settings) -> Road:
    """A road of a kind (``KINDS``) through points; its levels are fitted when it is added (``add``)."""
    k = KINDS[kind]
    r = Road(points=tuple(tuple(map(float, p)) for p in points), kind=kind, width=k.width, camber=k.camber,
             kerb_h=k.kerb_h, walk=k.walk, shoulder=k.shoulder, surface=k.surface, markings=k.markings,
             max_grade=k.max_grade, fill=k.fill, cut=k.cut, id=id,
             slot=3 if k.surface == "ribbon" else 1, shoulder_slot=1, walk_slot=4)
    for name, v in settings.items():
        setattr(r, name, v)
    return r


def ground_under(t: T.Terrain, road: Road, x, y):
    """The ground a road sits on at points: the base + every stamp applied before it (not itself)."""
    X = np.asarray(x, float)
    Y = np.asarray(y, float)
    H = t._bilinear(t.base, X, Y).astype(np.float64)
    for st in sorted(t.stamps, key=lambda s: s.order):
        if st is road or st.order >= road.order:
            continue
        H = st.shape(X, Y, H)
    return H


def _box(z: np.ndarray, n: int) -> np.ndarray:
    """A moving mean over 2n + 1 samples, ends held (cumulative sums: arithmetic only)."""
    if n <= 0 or len(z) < 3:
        return z
    p = np.concatenate([np.full(n, z[0]), z, np.full(n, z[-1])])
    c = np.concatenate([[0.0], np.cumsum(p)])
    return (c[2 * n + 1:] - c[:-2 * n - 1]) / (2 * n + 1)


def profile(t: T.Terrain, road: Road, smooth_m: float = 15.0):
    """The fitted height line: stations s (every ``FIT_STEP``), the ground under the centre, the road's z."""
    ln = road.line()
    m = max(2, int(math.ceil(ln.length / FIT_STEP)) + 1)
    s = np.linspace(0.0, ln.length, m)
    xy = np.column_stack([np.interp(s, ln.s, ln.xy[:, 0]), np.interp(s, ln.s, ln.xy[:, 1])])
    g = ground_under(t, road, xy[:, 0], xy[:, 1])
    ds = s[1] - s[0]
    n = max(1, int(round(smooth_m / ds / 2)))
    z = g.copy()
    for _ in range(3):                                  # three box passes ≈ a Gaussian of ~smooth_m
        z = _box(z, n)
    pins = [(int(i), float(v)) for i, v in road.pins]
    g_max = road.max_grade
    if pins:
        ks = ln.knot_s
        lo = np.full(m, -np.inf)
        hi = np.full(m, np.inf)
        for i, v in pins:
            sp = ks[min(max(i, 0), len(ks) - 1)]
            lo = np.maximum(lo, v - g_max * np.abs(s - sp))
            hi = np.minimum(hi, v + g_max * np.abs(s - sp))
        z = np.minimum(np.maximum(z, lo), hi)
    for _ in range(2):                                  # the grade both ways
        for i in range(1, m):
            z[i] = min(max(z[i], z[i - 1] - g_max * ds), z[i - 1] + g_max * ds)
        for i in range(m - 2, -1, -1):
            z[i] = min(max(z[i], z[i + 1] - g_max * ds), z[i + 1] + g_max * ds)
        z = _box(z, 2)                                  # round the kinks (vertical curves)
    if pins:                                            # pins exact again
        for i, v in pins:
            sp = ks[min(max(i, 0), len(ks) - 1)]
            w = T.smoothstep(12.0, 0.0, np.abs(s - sp))
            z = z + (v - z[int(np.argmin(np.abs(s - sp)))]) * w
    return s, xy, g, z


def fit(t: T.Terrain, road: Road) -> dict:
    """Work the road's levels and bank reach out from the ground (it must be on ``t`` or about to be)."""
    s, xy, g, z = profile(t, road)
    ln = road.line()
    n = max(2, int(math.ceil(ln.length / LEVEL_STEP)) + 1)
    st = np.linspace(0.0, ln.length, n)
    lv = np.interp(st, s, z)
    g = 0.95 * road.max_grade * (st[1] - st[0])             # the levels' own grade, a little inside the limit;
    for k in range(GRADE_PASSES):                           # a sharp change of grade is rounded (a vertical curve)
        if k:                                               # and clipped again: Catmull-Rom through a V of clipped
            lv[1:-1] = 0.25 * lv[:-2] + 0.5 * lv[1:-1] + 0.25 * lv[2:]   # levels overshoots by 4/3
        for _ in range(2):
            for i in range(1, n):
                lv[i] = min(max(lv[i], lv[i - 1] - g), lv[i - 1] + g)
            for i in range(n - 2, -1, -1):
                lv[i] = min(max(lv[i], lv[i + 1] - g), lv[i + 1] + g)
    ks = ln.knot_s
    for _ in range(3):                                      # the pins exact (a smooth bump round each)
        for i, v in road.pins:
            sp = ks[min(max(int(i), 0), len(ks) - 1)]
            now = float(_cr(lv, np.array([sp / ln.length * (n - 1)]))[0])
            lv = lv + (float(v) - now) * T.smoothstep(12.0, 0.0, np.abs(st - sp))
    levels = tuple(float(v) for v in lv)
    # how far the banks must reach: the ground just outside both corridor edges against the edge's height
    nrm = np.column_stack([-np.interp(s, ln.s, ln.t[:, 1]), np.interp(s, ln.s, ln.t[:, 0])])
    need = 0.0
    for side in (1.0, -1.0):
        for extra in (2.0, 8.0, 20.0):
            p = xy + nrm * side * (road.outer + extra)
            gg = ground_under(t, road, p[:, 0], p[:, 1])
            ze = z - road.camber * road.half - (SHOULDER_FALL * road.shoulder if road.kerb_h <= 0 else -road.kerb_h)
            dz = gg - ze
            need = max(need, float(np.max(np.where(dz > 0, dz * road.cut, -dz * road.fill))))
    reach = min(REACH_MAX, max(3.0, need + 2.0))
    return {"levels": levels, "reach": round(reach, 2)}


def add(t: T.Terrain, road: Road) -> Road:
    """Fit the road's levels to the ground, then put it on the terrain."""
    road.__dict__.update(fit(t, road))
    road._stale = False
    return t.add_stamp(road)


def move(t: T.Terrain, rid: str, refit: bool | None = None, **settings) -> None:
    """Change a road's settings (points, width …); with ``refit`` (default: its ``follow``) its levels are fitted
    again in the same change – one ``move_stamp``, so the ground is worked out once."""
    road = t.stamp(rid)
    if road is None:
        raise T.TerrainError(f"There is no '{rid}' on this terrain")
    if refit is None:
        refit = road.follow
    if refit:
        trial = Road(**{**{k: v for k, v in vars(road).items() if not k.startswith("_")}, **settings})
        settings = {**settings, **fit(t, trial)}
    t.move_stamp(rid, **settings)
    road._stale = False


def fit_stale(t: T.Terrain) -> list:
    """After a brush stroke: fit every road with ``follow`` that the stroke met again (their ids)."""
    done = []
    for st in list(t.stamps):
        if isinstance(st, Road) and st._stale:
            move(t, st.id, refit=True)
            done.append(st.id)
    return done


def roads(t: T.Terrain) -> list:
    return [st for st in t.stamps if isinstance(st, Road)]


def surface_z(road: Road, x: float, y: float) -> float:
    s, o, a, near = road.locate(np.array([x]), np.array([y]))
    return float(road.section(s, o)[0])


def join(t: T.Terrain, rid: str, end: int, main_id: str) -> None:
    """Put a road's start (end 0) or end (end -1) on another road's carriageway edge (a T-junction): the point moves
    to the edge, its height is pinned to the other road's surface there, and it is applied after the other road."""
    road, main = t.stamp(rid), t.stamp(main_id)
    if road is None or main is None or road is main:
        raise T.TerrainError("A road joins another road")
    pts = [tuple(p) for p in road.points]
    i = 0 if end == 0 else len(pts) - 1
    nb = pts[1] if i == 0 else pts[-2]
    s, o, a, near = main.locate(np.array([pts[i][0]]), np.array([pts[i][1]]), far=1e9)
    s, o = float(s[0]), float(o[0])
    side = 1.0 if o != 0 else 1.0
    # which side: the side the neighbour point is on
    _, o_nb, _, _ = main.locate(np.array([nb[0]]), np.array([nb[1]]), far=1e9)
    side = 1.0 if float(o_nb[0]) >= 0 else -1.0
    ln = main.line()
    px = float(np.interp(s, ln.s, ln.xy[:, 0]))
    py = float(np.interp(s, ln.s, ln.xy[:, 1]))
    tx = float(np.interp(s, ln.s, ln.t[:, 0]))
    ty = float(np.interp(s, ln.s, ln.t[:, 1]))
    nl = math.sqrt(tx * tx + ty * ty)
    tx, ty = tx / nl, ty / nl
    o_edge = side * (main.half - 0.05)
    pts[i] = (px - ty * o_edge, py + tx * o_edge)
    z = float(main.section(np.array([s]), np.array([o_edge]))[0])
    x0, y0 = pts[i]
    probe = np.array([[x0, y0], [x0 + 1.0, y0], [x0, y0 + 1.0]])
    ps, po, _a, _n = main.locate(probe[:, 0], probe[:, 1], far=1e9)
    pz = main.section(ps, np.clip(po, -main.half, main.half))      # the carriageway's surface, carried on
    plane = (float(x0), float(y0), float(pz[0]), float(pz[1] - pz[0]), float(pz[2] - pz[0]))
    ends = list(road.ends)
    ends[0 if i == 0 else 1] = plane
    pins = tuple(p for p in road.pins if int(p[0]) != i) + ((i, z),)
    joins = list(road.joins)
    joins[0 if i == 0 else 1] = main_id
    move(t, rid, refit=True, points=tuple(pts), pins=pins, joins=tuple(joins), ends=tuple(ends),
         tier=main.tier + 1)


# --------------------------------------------------------------------------------------------------------------------
# the ribbon mesh, the drive lines, problems
# --------------------------------------------------------------------------------------------------------------------

MAT_ASPHALT, MAT_KERB, MAT_WALK = 0, 1, 2


def _nearest_segment(P, x, y, far):
    """Index of the nearest segment of the polyline P for every point (-1 when none is within ``far``) and its
    squared distance; searched ``CHUNK`` segments at a time, only for points in the chunk's box."""
    best = np.full(x.shape, np.inf)
    kk = np.full(x.shape, -1, np.int64)
    tt = np.zeros(x.shape)
    nseg = len(P) - 1
    for a0 in range(0, nseg, CHUNK):
        a1 = min(nseg, a0 + CHUNK)
        A, B = P[a0:a1], P[a0 + 1:a1 + 1]
        lo = np.minimum(A.min(0), B.min(0)) - far
        hi = np.maximum(A.max(0), B.max(0)) + far
        sel = np.nonzero((x >= lo[0]) & (x <= hi[0]) & (y >= lo[1]) & (y <= hi[1]))[0]
        if not len(sel):
            continue
        px, py = x[sel][:, None], y[sel][:, None]
        dx, dy = (B - A)[:, 0][None, :], (B - A)[:, 1][None, :]
        L2 = dx * dx + dy * dy
        t = np.clip(((px - A[:, 0][None, :]) * dx + (py - A[:, 1][None, :]) * dy) / L2, 0.0, 1.0)
        qx, qy = A[:, 0][None, :] + t * dx - px, A[:, 1][None, :] + t * dy - py
        d2 = qx * qx + qy * qy
        k = d2.argmin(1)
        dk = d2[np.arange(len(sel)), k]
        better = dk < best[sel]
        best[sel[better]] = dk[better]
        kk[sel[better]] = a0 + k[better]
        tt[sel[better]] = t[np.arange(len(sel)), k][better]
    kk[best > far * far] = -1
    return kk, best, tt


def _gaps(road: Road, others) -> list:
    """Stretches (s0, s1, side) of ``road`` where another road joins it: no kerb, no edge line there."""
    out = []
    for o in others:
        if o is road:
            continue
        for k, j in enumerate(o.joins):
            if j != road.id:
                continue
            p = o.points[0] if k == 0 else o.points[-1]
            s, off, a, near = road.locate(np.array([p[0]]), np.array([p[1]]), far=1e9)
            half = o.outer + 0.5
            out.append((float(s[0]) - half, float(s[0]) + half, 1.0 if float(off[0]) >= 0 else -1.0))
    return out


def mesh(road: Road, others=(), t: T.Terrain | None = None) -> dict:
    """The ribbon: ``co`` (V x 3, world), ``faces`` (F x 4), ``mat`` (F) 0 asphalt / 1 kerb / 2 pavement, ``uv``
    (V x 2: u = offset m, v = station m), ``mark`` (V: 1 = an edge line may be drawn here). None for a painted road.
    With the terrain ``t`` the ribbon lies on the ground as drawn (``height_fine`` + ``LIFT``) – the pad, a bump or
    another road's mouth included, the very surface the wheels read; without, on the road's own surface."""
    if road.surface != "ribbon":
        return None
    ln = road.line()
    n = max(2, int(math.ceil(ln.length / MESH_STEP)) + 1)
    s = np.linspace(0.0, ln.length, n)
    xy = np.column_stack([np.interp(s, ln.s, ln.xy[:, 0]), np.interp(s, ln.s, ln.xy[:, 1])])
    tx, ty = np.interp(s, ln.s, ln.t[:, 0]), np.interp(s, ln.s, ln.t[:, 1])
    tl = np.sqrt(tx * tx + ty * ty)
    nx, ny = -ty / tl, tx / tl
    h, w = road.half, road.edge
    eps = 1e-4
    if road.kerb_h > 0:
        # (offset, which side of the kerb face, material of the strip that follows)
        cols = [(-w, MAT_WALK), (-(h + KERB_W), MAT_KERB), (-(h + eps), MAT_KERB), (-h, MAT_ASPHALT),
                (-h / 2, MAT_ASPHALT), (0.0, MAT_ASPHALT), (h / 2, MAT_ASPHALT), (h, MAT_KERB),
                (h + eps, MAT_KERB), (h + KERB_W, MAT_WALK), (w, None)]
    else:
        cols = [(-h, MAT_ASPHALT), (-h / 2, MAT_ASPHALT), (0.0, MAT_ASPHALT), (h / 2, MAT_ASPHALT), (h, None)]
    m = len(cols)
    V = np.zeros((n, m, 3))
    UV = np.zeros((n, m, 2))
    for j, (o, _mat) in enumerate(cols):
        oo = np.full(n, o)
        z = road.section(s, oo)
        if road.kerb_h > 0 and abs(abs(o) - h) < 1e-9:      # the kerb face's foot: the gutter
            z = road.section(s, np.full(n, np.sign(o) * h))
        V[:, j, 0] = xy[:, 0] + nx * o
        V[:, j, 1] = xy[:, 1] + ny * o
        if t is not None:
            z = t.height_fine(V[:, j, 0], V[:, j, 1])
        V[:, j, 2] = z + LIFT
        UV[:, j, 0] = o
        UV[:, j, 1] = s
    gaps = _gaps(road, others)
    faces, mats = [], []
    for i in range(n - 1):
        sm = 0.5 * (s[i] + s[i + 1])
        for j in range(m - 1):
            mat = cols[j][1]
            o_mid = 0.5 * (cols[j][0] + cols[j + 1][0])
            if mat != MAT_ASPHALT and any(a <= sm <= b and o_mid * side > 0 for a, b, side in gaps):
                continue                                  # a join: no kerb or pavement here
            faces.append((i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j))
            mats.append(mat)
    mark = np.ones((n, m))
    for a, b, side in gaps:
        inside = (s >= a) & (s <= b)
        for j, (o, _mat) in enumerate(cols):
            if o * side > 0:
                mark[inside, j] = 0.0
    return {"co": V.reshape(-1, 3), "faces": np.array(faces, np.int64), "mat": np.array(mats, np.int64),
            "uv": UV.reshape(-1, 2), "mark": mark.ravel()}


HIDE_IN = 0.05            # m: a ground face is hidden when all its corners lie this far inside a ribbon


def hidden_faces(t: T.Terrain, rds, tx: int, ty: int) -> np.ndarray:
    """(TILE x TILE) bool: the tile's ground faces that lie wholly under a ribbon (all four corners inside it) – the
    Blender side hides them (a face attribute + one Geometry Nodes Delete on the tiles), so the 0.5 m ground never
    shows through the road (at a kerb its ramp would rise 12 cm into the carriageway). Row = y, column = x."""
    win = t.tile_window(tx, ty)
    X, Y = t.grid(win)
    inside = np.zeros(X.shape, bool)
    for r in rds:
        if r.surface != "ribbon":
            continue
        x0, y0, x1, y1 = r.bounds()
        if x1 < X[0, 0] or x0 > X[0, -1] or y1 < Y[0, 0] or y0 > Y[-1, 0]:
            continue
        s, o, a, near = r.locate(X, Y, far=r.edge + 1.0)
        lim = np.full(X.shape, r.edge - HIDE_IN)
        for g0, g1, side in _gaps(r, rds):                # a mouth: no pavement there, the side road covers it
            lim = np.where((s >= g0) & (s <= g1) & (o * side > 0), r.half - HIDE_IN, lim)
        inside |= near & (a <= 0.0) & (np.abs(o) <= lim)
    return inside[:-1, :-1] & inside[1:, :-1] & inside[:-1, 1:] & inside[1:, 1:]


def lane_line(road: Road, lane: int = 1) -> np.ndarray:
    """A lane's middle as a dense line (x, y) for the drive core (0598 ``reduce_path`` makes its points; driving on
    the right: lane 1 = the right-hand lane in the line's direction, -1 the other way, as drawn back to front)."""
    k = KINDS.get(road.kind)
    lanes = k.lanes if k else 2
    lw = road.width / max(lanes, 1)
    off = 0.0 if lanes == 1 else -(lw / 2.0) * (1 if lane > 0 else -1)
    xy = road.line().offset(off)
    return xy if lane > 0 or lanes == 1 else xy[::-1]


def problems(t: T.Terrain, road: Road) -> list:
    """What is wrong with a road, in plain words (the page shows them; nothing is refused)."""
    out = []
    ln = road.line()
    k = KINDS.get(road.kind)
    r = ln.tightest()
    if k and r < k.r_min:
        i = int(np.argmax(np.abs(ln.k)))
        out.append(f"A bend {ln.s[i]:.0f} m along is tighter than a {k.words.lower()} should be "
                   f"({r:.1f} m; {k.r_min:g} m or more)")
    if r < road.outer:
        out.append("A bend is tighter than the road is wide: its inside edge folds over")
    zs = road.z_centre(ln.s)
    gr = np.abs(np.diff(zs)) / np.maximum(np.diff(ln.s), 1e-9)
    if gr.size and float(gr.max()) > road.max_grade * 1.05:
        out.append(f"The road is steeper than {road.max_grade * 100:.0f} % in places ({gr.max() * 100:.1f} %): "
                   "the heights you typed need it")
    if road.reach >= REACH_MAX - 1e-6:
        out.append(f"A bank would reach further than {REACH_MAX:g} m: it ends in a steep step there")
    x0, y0, x1, y1 = t.rect
    xy = ln.xy
    if (xy[:, 0] < x0).any() or (xy[:, 0] > x1).any() or (xy[:, 1] < y0).any() or (xy[:, 1] > y1).any():
        out.append("Part of the road is outside the ground area – grow the area or move the road")
    return out
