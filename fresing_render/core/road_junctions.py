"""Crossings and roundabouts on the terrain's roads (task 0629d; design in ``tasks/0629-roads.md``, hand-over
``tasks/0629/ROADS-API.md`` §8). No Blender.

A junction is a **stamp** of ``core/terrain.py`` (``@T.stamp_kind("junction")``) applied after every road (order 35):

- **Who is on it:** a road one of whose clicked points lies exactly on the junction's middle (``at``). A point in the
  middle of the road = the road goes through (two arms), its first or last point = it ends there (one arm). Roads stay
  whole and keep their names. Moving the junction moves those points (``move``); nothing else is stored about them.
- **Its surface is one plane** (``z``, ``gx``, ``gy``), fitted to the ground – or to a road whose heights are the user's
  (``fit_plane``). Each road on it carries what it needs of it (``Road.nodes``: the plane, how far the junction reaches
  along it each way, how long it takes to turn into its own cross-section again), so at the seam both sides are the
  same numbers: no step.
- **Its shape is exact** (``Geo``): ``d`` = the distance outside the carriageway's outline (the roads' edges, the ring, a
  corner arc touching both edges), and outside it the kerb and pavement or the shoulder of the road that edge belongs
  to, one turning into the other along the corner; then the banks, as a road's.
- **A roundabout** has a ring ``ring`` m wide inside ``radius``, an island (kerb, a paved rim, a grass mound) and, on
  roads with two lanes and room for them, splitter islands; give-way blocks where traffic comes in. **A crossing** has
  stop lines. The side driven on is each road's ``drive``.
- **Refused in words** (``core/terrain.TerrainError``): arms closer than ``MIN_ANGLE``, an arm too short, two
  junctions that touch, a side road joined inside a junction, a road over a roundabout that does not end on it.

``Geo`` is derived (never saved): made again when a road on it, or the junction, changed. Deterministic as roads.py."""

from __future__ import annotations

import contextlib
import math
import operator
import re
from dataclasses import dataclass

import numpy as np

from . import road_look as L
from . import roads as R
from . import road_interchange as I  # noqa: F401 - (task 0629e)
from . import terrain as T

KINDS = ("crossing", "roundabout")
STOPS = ("all", "side", "none")
PLANTING = ("none", "shrubs")
CORNER = {"yard": 6.0, "lane": 5.0, "road": 10.0, "street": 6.0, "track": 5.0, "farm": 4.0}   # m: corner radius
MIN_ANGLE, MAX_ANGLE = 30.0, 155.0      # degrees between neighbouring arms (of two roads)
TILT = {"crossing": 0.04, "roundabout": 0.025}   # the plane's steepest slope
STEP_M = 0.25             # m: how far a junction reaches along a road is a whole number of these
SEAM = 0.5                # m of plain road between the corners' ends and the seam (the stop line lies there)
FADE, FADE_MIN = 10.0, 4.0   # m: a road turns from the junction's plane into its own cross-section over this
RADIUS_MIN, RADIUS_MAX = 8.0, 60.0
RING_MIN = 4.0
ISLAND_MIN = 2.0          # m: the island's radius at least
ISLAND_KERB = 0.15        # m high
GUARD = 3.0               # m beside another road's corridor over which a junction's bank comes back
RIM = 0.85                # m: the island's kerb and paving (> one 0.5 m ground cell's diagonal)
MOUND = 0.6               # m: the island's grass rises this much
FLAT = 0.8                # m: a ground cell's diagonal: nothing rises this near a ribbon's edge
WALK_END = 0.06           # m: … and where it has run out
WALK_MIN = 0.75           # m: a pavement that ends in a corner is drawn at least this wide (> a cell's diagonal)
SPLIT_H = 0.12            # m: a splitter island's height
SPLIT_FROM = 1.0          # m outside the ring a splitter island starts
SPLIT_LANE = 2.6          # m of lane each side of it at least
SPLIT_NOSE = 3.0          # m: its pointed end
SPLIT_MAX = 2.0           # m: half its width at most
SPLIT_END = 0.12          # m: half the width of its nose's tip
ARC_SAG = 0.006           # m: how far a drawn corner may lie from its arc
STOP_W, GIVE_L, GIVE_W, GIVE_GAP = 0.30, 0.50, 0.30, 0.25   # m: the white blocks
EDGE_IN, EDGE_W = 0.30, 0.15     # m: the edge line round a corner (as the ribbon's own: blender/maker_roads.py)
MAT_WHITE = 3             # after roads.MAT_ASPHALT / KERB / WALK
ORDER = 35.0              # after every road (30 … 33.2), before bumps (40), yards, buildings, water, the pad


# --------------------------------------------------------------------------------------------------------------------
# the edge's cross-section
# --------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Prof:
    """What lies beside a carriageway: a kerb and a pavement, or a shoulder."""
    kerb: float
    walk: float
    shoulder: float
    slot: int

    @property
    def outer(self) -> float:
        return self.walk + R.VERGE if self.kerb > 0 else self.shoulder

    @property
    def paint_to(self) -> float:
        return self.walk if self.kerb > 0 else self.shoulder

    @property
    def ribbon(self) -> float:
        """How wide it is drawn (0: no kerb, the ground itself)."""
        return self.walk if self.kerb > 0 else 0.0

    def z(self, d):
        d = np.minimum(np.maximum(d, 0.0), self.outer)
        if self.kerb > 0:
            return self.kerb + R.WALK_FALL * np.minimum(d, self.walk)
        return -R.SHOULDER_FALL * d


def _under(p: Prof) -> float:
    """How far the ground is painted beside a curved edge: a pavement's own ribbon lies over it, so its paint stops
    under it (the 0.5 m ground would show teeth of it past the curve)."""
    return max(p.walk - 0.6, 0.0) if p.kerb > 0 else p.shoulder


def _prof(road: R.Road) -> Prof:
    k = road.kerb_h > 0
    return Prof(road.kerb_h, road.walk if k else 0.0, road.shoulder, road.walk_slot if k else road.shoulder_slot)


class Arm:
    """One way out of a junction along a road: ``side`` +1 = the drawn direction, -1 = back."""

    def __init__(self, road, k, sc, side, u):
        self.road, self.k, self.sc, self.side, self.u = road, k, sc, side, u
        self.prof = _prof(road)
        self.half = road.half
        self.m = 0.0              # how far the junction reaches along it (from its middle, along the road)
        self.t = 0.0              # where its corners end
        self.near = 0.0           # a crossing: where the other roads' kerb lines cross its own
        self.strip = 0.0          # … and where a cycle path crosses it (its middle)
        self.slope = 0.0          # … how it slants there (m out per m to the left), and its two ends
        self.ends = ()
        self.split = None         # its splitter island: (e0, eT, e1, rho, half flare …)
        self.ang = 0.0

    def left(self) -> int:
        """The offset's sign on the anticlockwise side, looking out."""
        return self.side

    def place(self, e, o):
        """Points ``e`` m out along the arm, ``o`` m to its left (looking out)."""
        e = np.atleast_1d(np.asarray(e, float))
        return self.road.place(self.sc + self.side * e, np.broadcast_to(np.asarray(o, float) * self.side, e.shape))


class Fillet:
    """A corner: an arc of ``rho`` m round ``c``, from ``T1`` to ``T2`` (anticlockwise round the junction), touching the
    edges of ``a`` (on its left) and ``b`` (on its right); None = the ring."""

    def __init__(self, c, rho, T1, T2, a, b, p1, p2, corner, ea=0.0, eb=0.0):
        self.c, self.rho, self.T1, self.T2, self.a, self.b, self.p1, self.p2 = c, rho, T1, T2, a, b, p1, p2
        self.ea, self.eb = float(ea), float(eb)      # how far out along each arm it touches the edge
        self.v1, self.v2 = T1 - c, T2 - c
        self.sg = 1.0 if _cross(self.v1, self.v2) >= 0 else -1.0
        self.reach = float(np.hypot(*(corner - c))) + 0.01      # to where the two edges would meet
        k1, k2 = p1.kerb > 0, p2.kerb > 0
        # (1.8: beside where the arc touches the edge the nearest edge is the road's, whose ribbon ends there)
        run = min(1.8 * FLAT / max(float(np.hypot(*(T2 - T1))), 1e-9), 0.3)
        self.u0 = run if k2 and not k1 else 0.0                 # a kerb is gone this share before a road without one
        self.u1 = 1.0 - (run if k1 and not k2 else 0.0)

    def _along(self, x, y):
        """0 at ``T1`` … 1 at ``T2`` along the chord for the arc's point in the direction of (x, y)."""
        px, py = x - self.c[0], y - self.c[1]
        n = np.maximum(np.sqrt(px * px + py * py), 1e-9)
        qx, qy = px / n * self.rho - self.v1[0], py / n * self.rho - self.v1[1]
        wx, wy = self.v2[0] - self.v1[0], self.v2[1] - self.v1[1]
        return (qx * wx + qy * wy) / max(wx * wx + wy * wy, 1e-12)

    def share(self, x, y):
        """How much of ``b``'s side there is there: 0 at ``T1`` … 1 at ``T2``, rounded; a road without a kerb has all of it
        a cell before its end."""
        return T.smoothstep(self.u0, self.u1, self._along(x, y))

    def mix(self, w, name):
        v1, v2 = getattr(self.p1, name), getattr(self.p2, name)
        return v1 + (v2 - v1) * w

    def _open(self, x, y, a: float, b: float):
        """1 along the corner, 0 where it ends at a road without a kerb (only when the other one has a kerb); rising from
        ``a`` to ``b`` of the stretch before that end where the kerb is gone."""
        if self.u0 > 0.0:
            return T.smoothstep(a * self.u0, b * self.u0, self._along(x, y))
        if self.u1 < 1.0:
            return T.smoothstep(a * (1.0 - self.u1), b * (1.0 - self.u1), 1.0 - self._along(x, y))
        return np.ones(np.shape(x))

    def ribbon(self, x, y):
        """The drawn pavement's width along the corner (0 when neither side has a kerb): at least ``WALK_MIN`` while there
        is a kerb, then it runs out."""
        k1, k2 = self.p1.kerb > 0, self.p2.kerb > 0
        if not (k1 or k2):
            return np.zeros(np.shape(x))
        r1 = self.p1.walk if k1 else WALK_MIN
        r2 = self.p2.walk if k2 else WALK_MIN
        return np.maximum((r1 + (r2 - r1) * self.share(x, y)) * self._open(x, y, 0.4, 1.0), WALK_END)

    def outer(self, x, y):
        """How far the level part reaches: the two roads' own, but the drawn pavement and a verge behind it at least – no
        bank begins under it."""
        own = self.mix(self.share(x, y), "outer")
        if self.p1.kerb <= 0 and self.p2.kerb <= 0:
            return own
        return np.maximum(own, self.ribbon(x, y) + R.VERGE * self._open(x, y, 0.0, 0.6))

    def inside(self, x, y):
        px, py = x - self.c[0], y - self.c[1]
        return ((self.sg * (self.v1[0] * py - self.v1[1] * px) >= 0) &
                (self.sg * (px * self.v2[1] - py * self.v2[0]) >= 0) &
                (px * px + py * py <= self.reach * self.reach))


def _cross(a, b) -> float:
    return float(a[0] * b[1] - a[1] * b[0])


def _deg(rad: float) -> str:
    return f"{math.degrees(rad):.0f}°"


# --------------------------------------------------------------------------------------------------------------------
# the junction's exact shape
# --------------------------------------------------------------------------------------------------------------------

class Geo:
    """A junction's shape, worked out from its settings and the roads on it. Raises ``TerrainError`` in words when it
    cannot be made. ``roads`` = [(road, index of its point on the middle)]."""

    def __init__(self, j: "Junction", members: list):
        self.j = j
        self.C = np.array(j.at, float)
        self.round = j.kind == "roundabout"
        self.roads = [r for r, _i in members]
        self.paths = L.with_paths(j, self.roads)         # cycle paths: the outline lies outside them, the carriageway
        self.Rc, self.Ri = float(j.radius), float(j.radius) - float(j.ring)      # (``Rc``) inside it (``road_look``)
        self.Ro = self.Rc + L.extra(j, self.roads)
        self.Rin = self.Ri - (max(min(j.apron, self.Ri - ISLAND_MIN), 0.0) if j.country else 0.0)   # inside the apron
        self.sc = [R._pin_s(r, i) for r, i in members]
        for r in self.roads:
            if sum(q is r for q in self.roads) > 1:
                raise T.TerrainError(f"'{r.id}' comes to {_article(j)} twice: draw it as two roads")
        self.arms: list[Arm] = []
        self.runs: list = []                 # (arm a, arm b, fillets between them, anticlockwise)
        self.fillets: list[Fillet] = []
        self.names = " and ".join(f"'{r.id}'" for r in self.roads)
        for k, (r, i) in enumerate(members):
            for side in (-1, 1):
                if (side < 0 and i > 0) or (side > 0 and i < len(r.points) - 1):
                    _c, tg, _k = r.line().at(np.array([self.sc[k]]))
                    self.arms.append(Arm(r, k, self.sc[k], side, tg[0] * side))
        self.through = [k for k in range(len(self.roads)) if sum(a.k == k for a in self.arms) == 2]
        if self.round:
            self._ring()
        else:
            self._corners()
        self._reach()
        far = [float(np.hypot(*(a.place(a.m, s * (a.half + a.prof.outer))[0] - self.C))) for a in self.arms
               for s in (-1, 1)] + ([self.Ro + self.prof.outer] if self.round else [])
        far += [float(np.hypot(*(f.c - self.C))) for f in self.fillets]
        self.core = max(far, default=1.0)    # everything it owns lies within this of its middle
        self.radius = self.core + j.reach + 1.0
        self._look = None

    @property
    def look(self) -> "L.Look | None":
        """What a country draws inside the outline (None without one); its raised islands are part of the ground."""
        if self._look is None and self.j.country:
            self._look = L.build(self)
        return self._look

    # ---- corners ------------------------------------------------------------------------------------------------------
    def _rho(self, a: Arm, b: Arm | None, angle: float = 0.5 * math.pi) -> float:
        """A corner's radius: the setting, or the roads' kinds (smaller on a sharp corner); wide enough that the
        pavements fit inside it."""
        arms = [x for x in (a, b) if x is not None]
        low = max([x.prof.outer for x in arms] + ([self.prof.outer] if b is None else [])) + 0.2
        if self.j.corner > 0:
            return max(self.j.corner, low)
        rho = min(CORNER.get(x.road.kind, 6.0) for x in arms)
        rho = rho * 1.25 if b is None else rho * min(1.0, angle / (0.5 * math.pi))
        return max(rho, low)

    def _meet(self, a: Arm, b: Arm, rho: float):
        """Where the lines ``half + rho`` left of ``a`` and right of ``b`` cross: (e on a, e on b)."""
        oa, ob = a.half + rho, -(b.half + rho)
        la, lb = np.array([-a.u[1], a.u[0]]), np.array([-b.u[1], b.u[0]])
        w = lb * ob - la * oa
        den = _cross(a.u, b.u)
        ea, eb = _cross(w, b.u) / den, _cross(w, a.u) / den
        for _ in range(25):
            h = 1e-3
            Pa, Ap, Am = a.place([ea, ea + h, ea - h], oa)
            Pb, Bp, Bm = b.place([eb, eb + h, eb - h], ob)
            F = Pa - Pb
            Ja = (Ap - Am) / (2 * h)
            Jb = (Bp - Bm) / (2 * h)
            det = _cross(Ja, Jb)
            if abs(det) < 1e-6:
                return None
            da, db = _cross(F, Jb) / det, _cross(F, Ja) / det
            ea, eb = ea - da, eb - db
            if abs(da) + abs(db) < 1e-10:
                break
        else:
            if abs(da) + abs(db) > 1e-5:
                return None
        return ea, eb

    def _corners(self):
        """A crossing's corners, between neighbouring arms (none along a road's own edge)."""
        arms = self.arms
        for a in arms:
            a.ang = math.atan2(a.u[1], a.u[0])
        arms.sort(key=lambda a: a.ang)
        if len(self.roads) < 2 or not self.through:
            raise T.TerrainError("A crossing needs a road that goes on through it and one more road")
        for i, a in enumerate(arms):
            b = arms[(i + 1) % len(arms)]
            if a.k == b.k:
                self.runs.append((a, b, []))
                continue
            ang = (b.ang - a.ang) % (2 * math.pi)
            if ang < math.radians(MIN_ANGLE):
                raise T.TerrainError(f"'{a.road.id}' and '{b.road.id}' leave the crossing only {_deg(ang)} apart: "
                                     f"{MIN_ANGLE:.0f}° or more is needed – turn one of them, or make it a side road")
            if ang > math.radians(MAX_ANGLE):
                raise T.TerrainError(f"'{a.road.id}' and '{b.road.id}' leave the crossing almost straight on "
                                     f"({_deg(ang)} apart): draw them as one road")
            rho = self._rho(a, b, ang)
            if self.paths:
                if ang < math.radians(L.CYCLE_ANGLE):
                    raise T.TerrainError(f"'{a.road.id}' and '{b.road.id}' cross too sharply ({_deg(ang)}) for cycle "
                                         "paths round it: turn one of them, or untick Cycle paths")
                bend = L.CYCLE_TIGHT if 0 < self.j.corner <= L.TIGHT else L.CYCLE_BEND
                rho = max(rho, bend * min(1.0, ang / (0.5 * math.pi)))
            got, corner = self._meet(a, b, rho), self._meet(a, b, 0.0)
            if got is None or corner is None:
                raise T.TerrainError(f"'{a.road.id}' and '{b.road.id}' bend too much at the crossing for a corner "
                                     "between them – make the bend wider, or move it away from the crossing")
            for x, e in ((a, got[0]), (b, got[1])):
                if e < 0.2 and x.k not in self.through:
                    raise T.TerrainError(f"'{x.road.id}' meets the crossing too much along the other road: turn it")
                x.t = max(x.t, e)
            c = a.place(got[0], a.half + rho)[0]
            f = Fillet(c, rho, a.place(got[0], a.half)[0], b.place(got[1], -b.half)[0], a, b, a.prof, b.prof,
                       a.place(corner[0], a.half)[0], got[0], got[1])
            self.fillets.append(f)
            self.runs.append((a, b, [f]))
            for x, e in ((a, corner[0]), (b, corner[1])):
                x.near = max(x.near, e)
        if self.paths:
            L.cross_lines(self)
        for a in arms:                       # an ended road wider than the through road it ends on
            if a.k in self.through:
                continue
            cos = min(abs(float(a.u @ np.array([math.cos(b.ang), math.sin(b.ang)]))) for b in arms if b.k in self.through)
            ok = max(b.half for b in arms if b.k in self.through)
            if a.half * cos > ok - 0.1 and a.half * cos > 0.2:
                raise T.TerrainError(f"'{a.road.id}' is too wide for the slant it meets the crossing at: turn it, or "
                                     "make it narrower")

    # ---- the ring ------------------------------------------------------------------------------------------------------
    def _ring(self):
        kerbed = [a.prof for a in self.arms if a.prof.kerb > 0]
        if kerbed:
            self.prof = Prof(max(p.kerb for p in kerbed), max(p.walk for p in kerbed), 0.0, kerbed[0].slot)
        else:
            self.prof = Prof(0.0, 0.0, max([a.prof.shoulder for a in self.arms] + [0.5]),
                             self.arms[0].prof.slot if self.arms else 1)
        C, Ro = self.C, self.Ro

        def solve(a, o, r):
            """How far out along the arm its line ``o`` m to the left is ``r`` m from the middle."""
            lo, hi = 0.0, 3.0 * r + 20.0
            if np.hypot(*(a.place(lo, o)[0] - C)) > r:
                return None
            e = np.arange(0.0, hi, 0.5)
            q = np.hypot(*(a.place(e, np.full(e.shape, o)) - C).T)
            out = np.nonzero(q > r)[0]
            if not len(out):
                return None
            lo, hi = e[out[0] - 1], e[out[0]]
            for _ in range(60):
                mid = 0.5 * (lo + hi)
                if np.hypot(*(a.place(mid, o)[0] - C)) > r:
                    hi = mid
                else:
                    lo = mid
            return 0.5 * (lo + hi)

        def words(a):
            if self.paths:
                return T.TerrainError(f"'{a.road.id}' does not fit on a roundabout of {2 * self.Rc:.0f} m with cycle paths "
                                      f"round it ({2 * Ro:.0f} m in all): straighten the road there, or untick Cycle paths")
            return T.TerrainError(f"'{a.road.id}' does not fit on a roundabout of {2 * Ro:.0f} m: make the roundabout "
                                  "larger, or the road straighter there")

        for a in self.arms:
            if a.half > 0.75 * Ro:
                raise words(a)
            e = solve(a, 0.0, Ro)
            if e is None:
                raise words(a)
            p = a.place(e, 0.0)[0] - C
            a.ang = math.atan2(p[1], p[0])
            a.rim = e
            a.fil = {}
            rho = self._rho(a, None)
            for s in (1, -1):                # left, right (looking out)
                et = solve(a, s * (a.half + rho), Ro + rho)
                ek = solve(a, s * a.half, Ro)
                if et is None or ek is None:
                    raise words(a)
                c = a.place(et, s * (a.half + rho))[0]
                Tr = C + (c - C) / np.hypot(*(c - C)) * Ro
                Ta = a.place(et, s * a.half)[0]
                corner = a.place(ek, s * a.half)[0]
                f = (Fillet(c, rho, Ta, Tr, a, None, a.prof, self.prof, corner, ea=et) if s > 0 else
                     Fillet(c, rho, Tr, Ta, None, a, self.prof, a.prof, corner, eb=et))
                f.ring = math.atan2(Tr[1] - C[1], Tr[0] - C[0])
                a.fil[s] = f
                self.fillets.append(f)
                a.t = max(a.t, et)
        self.arms.sort(key=lambda a: a.ang)
        n = len(self.arms)
        for i, a in enumerate(self.arms):
            b = self.arms[(i + 1) % n]
            between = (b.ang - a.ang) % (2 * math.pi) if n > 1 else 2 * math.pi
            la, rb = (a.fil[1].ring - a.ang) % (2 * math.pi), (b.ang - b.fil[-1].ring) % (2 * math.pi)
            room = between - la - rb
            if la > math.pi or rb > math.pi or room * Ro < 0.2:
                need = Ro * (la + rb) / max(between, 1e-3)
                raise T.TerrainError(f"'{a.road.id}' and '{b.road.id}' come too close together on the roundabout: turn "
                                     f"one of them, or make the roundabout larger (about "
                                     f"{2 * (need - Ro + self.Rc) + 2:.0f} m across)"
                                     + (", or untick Cycle paths" if self.paths else ""))
            self.runs.append((a, b, [a.fil[1], b.fil[-1]]))
        for a in self.arms:                  # splitter islands: between the ways in and out
            rho = a.fil[1].rho
            e0, eT = a.rim + SPLIT_FROM, a.t
            base = a.half - max(SPLIT_LANE, a.half - 0.35)
            if self.j.splitters and not self.j.country and a.road.lanes >= 2 and a.half - SPLIT_LANE >= 0.25 and eT - e0 > 1.0:
                while eT - e0 > 1.0:         # (a road that comes in at a slant: clear of the ring and its white blocks)
                    a.split = (e0, eT, eT + SPLIT_NOSE, rho, min(base, 0.35))
                    q = _split_loop(a.split)
                    P = a.place(q[:, 0], q[:, 1]) - C
                    if np.hypot(P[:, 0], P[:, 1]).min() > Ro + 0.2 + GIVE_W + 0.1:
                        break
                    a.split = None
                    e0 += 0.25

    def _reach(self):
        """How far the junction reaches along each arm: past its corners (and splitter island), and past what the other
        roads' kerbs do to the ground beside them."""
        ps = [a.prof for a in self.arms]
        rise = max([p.kerb + R.WALK_FALL * p.walk for p in ps if p.kerb > 0] + [0.0]) + \
            max([R.SHOULDER_FALL * p.shoulder for p in ps if p.kerb <= 0] + [0.0])
        flat = max([max(a.road.fill, a.road.cut) for a in self.arms] + [2.0])
        margin = max(SEAM, rise * flat + 0.1)
        for a in self.arms:
            e = max(a.t, a.split[2] if a.split else 0.0) + margin
            if self.j.country:
                e = max(e, L.reach(self, a))
            if self.round:                           # past the ring's own pavement (wider than a narrow road's corners)
                e = max(e, a.rim + self.prof.outer + 0.1)
            for b in self.arms:                      # a road that ends here at a slant: its end's corners, on this one
                if self.round or b.k in self.through or b.k == a.k:
                    continue
                n = np.array([-b.u[1], b.u[0]]) * (b.half + b.prof.outer)
                for p in (n, -n):
                    if abs(_cross(a.u, p)) < a.half + a.prof.outer:
                        e = max(e, float(a.u @ p) + margin)
            a.m = math.ceil(e / STEP_M - 1e-9) * STEP_M

    def zone(self, k: int) -> tuple:
        """How far the junction reaches back and ahead along road ``k`` (m from its middle; 0 = the road ends)."""
        out = [0.0, 0.0]
        for a in self.arms:
            if a.k == k:
                out[0 if a.side < 0 else 1] = a.m
        return tuple(out)

    # ---- the plane ------------------------------------------------------------------------------------------------------
    def plane(self, x, y):
        j = self.j
        return j.z + j.gx * (x - self.C[0]) + j.gy * (y - self.C[1])

    # ---- splitter islands -------------------------------------------------------------------------------------------------
    @staticmethod
    def split_half(sp, e):
        """Half a splitter island's width ``e`` m out along its arm: what the mouth is wider than the road, both sides,
        then a nose."""
        e0, eT, e1, rho, base = sp
        q = np.maximum(eT - np.asarray(e, float), 0.0)
        flare = rho - np.sqrt(np.maximum(rho * rho - q * q, 0.0))
        w = np.minimum(base + 0.6 * flare, SPLIT_MAX)
        nose = np.clip((e1 - np.asarray(e, float)) / max(e1 - eT, 1e-6), 0.0, 1.0)
        return np.where(np.asarray(e) > eT, SPLIT_END + (base - SPLIT_END) * nose, w)

    # ---- the distance outside the carriageway ----------------------------------------------------------------------------
    def field(self, x, y, far: float = 0.0):
        """For points x, y (flat arrays): ``d`` (m outside the carriageway's outline, < 0 inside, inf: not the
        junction's), ``el`` (whose edge: road k, ``len(roads)`` = the ring, then the corners; -1 none) and per road
        (s, o, in its stretch, on its corridor beyond the junction)."""
        # During a tile refresh the banks, paint and adjacent house pads
        # sample overlapping subsets of the same regular grid. Cache only
        # exact grid positions. A brush or a fine mesh still gets its own query.
        t = self.j._t
        cache = getattr(t, "_grid_fields", None)
        if cache is not None and x.size and x.shape == y.shape and far <= self.j.reach:
            field = self._grid_field(x, y, t.step, cache)
            if field is not None:
                return field
        return self._field(x, y, far)

    def _grid_field(self, x, y, step, cache):
        size = int(math.ceil(2 * self.radius / step)) + 2
        if size > 90:
            return None
        i, j = x / step, y / step
        if not ((i == np.floor(i)).all() and (j == np.floor(j)).all()):
            return None
        x0, y0 = np.floor((self.C - self.radius) / step).astype(int)
        if i.min() < x0 or j.min() < y0 or i.max() >= x0 + size or j.max() >= y0 + size:
            return None
        if self not in cache:
            if len(cache) >= 24:
                cache.clear()
            axis = np.arange(size)
            X, Y = np.meshgrid((axis + x0) * step, (axis + y0) * step)
            cache[self] = self._field(X.ravel(), Y.ravel(), 0.)
        d, el, loc = cache[self]
        idx = (j.astype(int) - y0) * size + i.astype(int) - x0
        return d[idx], el[idx], [tuple(a[idx] for a in row) for row in loc]

    def _field(self, x, y, far):
        n = len(self.roads)
        d = np.full(x.shape, np.inf)
        el = np.full(x.shape, -1, np.int64)
        loc = []
        rho = max([f.reach for f in self.fillets], default=0.0)   # (a sharp corner's far end: further than its radius)
        for k, r in enumerate(self.roads):
            s, o, a, near = r.locate(x, y, far=max(r.half + rho, r.outer + max(self.j.reach, far)) + 1.0)
            back, ahead = self.zone(k)
            e = s - self.sc[k]
            on = near & (a <= 0.0)
            z = on & (e >= -back) & (e <= ahead)
            v = np.where(z, np.abs(o) - r.half, np.inf)
            m = v < d
            d = np.where(m, v, d)
            el = np.where(m, k, el)
            loc.append((s, o, near, z, on & ~z & (np.abs(o) <= r.outer)))
        if self.round:
            q = np.sqrt((x - self.C[0]) ** 2 + (y - self.C[1]) ** 2) - self.Ro
            m = q < d
            d = np.where(m, q, d)
            el = np.where(m, n, el)
        out = d > 0
        base = d
        for i, f in enumerate(self.fillets):
            m = out & f.inside(x, y)
            for arm, sg in ((f.a, 1), (f.b, -1)):
                if arm is not None:
                    _s, o, near, _z, _c = loc[arm.k]
                    m &= near & (o * arm.side * sg > 0)
            if not m.any():
                continue
            v = f.rho - np.sqrt((x - f.c[0]) ** 2 + (y - f.c[1]) ** 2)
            m &= v < base
            d = np.where(m, v, d)
            el = np.where(m, n + 1 + i, el)
        return d, el, loc

    def _edge_z(self, f: Fillet, w, d):
        z1, z2 = f.p1.z(d), f.p2.z(d)
        return z1 + (z2 - z1) * w

    def shape(self, x, y, H, guard=None):
        """The heights at points x, y (flat) given the heights so far. ``guard(x, y)``: how much of its banks may lie
        there (0 on another road)."""
        n = len(self.roads)
        d, el, loc = self.field(x, y)
        P = self.plane(x, y)
        out = H.copy()
        j = self.j
        fill = max([r.fill for r in self.roads] + [2.0])
        cut = max([r.cut for r in self.roads] + [1.5])
        other = np.zeros(x.shape, bool)               # a road's own corridor beyond the junction
        for _s, _o, _near, _z, c in loc:
            other |= c

        def banks(m, D, ze):
            """The ground outside the corridor, clamped between a fill and a cut slope."""
            b = np.minimum(np.maximum(out, ze - D / fill), ze + D / cut)
            k = T._fall(j.reach, max(j.reach - 2.0, 0.0), D)
            if guard is not None:
                k = np.array(k)
                k[m] *= guard(x[m], y[m])
            return np.where(m, out + (b - out) * k, out)

        for k, r in enumerate(self.roads):
            m = (el == k) & (d <= r.outer - r.half)
            if m.any():
                s, o = loc[k][0], loc[k][1]
                out[m] = r.section(s[m], o[m])
        if self.round:
            q = np.maximum(np.sqrt((x - self.C[0]) ** 2 + (y - self.C[1]) ** 2), 1e-9)   # m from the middle
            m = el == n
            ow = self.prof.outer
            out = np.where(m & (d <= ow), np.where(d > 0, P + self.prof.z(d), P), out)
            far = m & (d > ow) & ~other
            if far.any():
                k = (self.Ro + ow) / q
                ze = self.plane(self.C[0] + (x - self.C[0]) * k, self.C[1] + (y - self.C[1]) * k) + self.prof.z(ow)
                out = banks(far, d - ow, ze)
        for i, f in enumerate(self.fillets):
            m = el == n + 1 + i
            if not m.any():
                continue
            w = f.share(x, y)
            ow = f.outer(x, y)
            out = np.where(m & (d <= ow), np.where(d > 0, P + self._edge_z(f, w, d), P), out)
            far = m & (d > ow) & ~other
            if far.any():
                r = np.maximum(np.sqrt((x - f.c[0]) ** 2 + (y - f.c[1]) ** 2), 1e-9)
                k = (f.rho - ow) / r
                ze = self.plane(f.c[0] + (x - f.c[0]) * k, f.c[1] + (y - f.c[1]) * k) + self._edge_z(f, w, ow)
                out = banks(far, d - ow, ze)
        if self.round:
            out = np.where(d <= 0, P, out)            # (a road's own line runs on to the middle: the ring is flat)
            for a in self.arms:
                m = self.on_split(a, x, y, loc)
                if m is not None:
                    out = np.where(m, P + SPLIT_H, out)
            if self.Rin < self.Ri:
                k = (self.Ri - q) / (self.Ri - self.Rin)
                out = np.where(q <= self.Ri, P + L.APRON_H[0] + (L.APRON_H[1] - L.APRON_H[0]) * k, out)
            out = np.where(q <= self.Rin, P + self.island_z(q), out)
        if self.look is not None:
            for loop, h, _top in self.look.decks:
                out = np.where(L.inside(loop, x, y), P + h, out)
        return out

    def island_z(self, q):
        """The island over the plane, ``q`` m from its middle: a kerb and a paved rim, then a grass mound that starts a
        ground cell further in (else the 0.5 m ground cuts through the rim's edge)."""
        top = max(self.Rin - RIM - FLAT, 1e-6)
        k = np.maximum(1.0 - q / top, 0.0)
        return ISLAND_KERB + min(MOUND, 0.12 * top) * k * (2.0 - k)

    def on_split(self, a: Arm, x, y, loc):
        if a.split is None:
            return None
        s, o, near, _z, _c = loc[a.k]
        e = (s - a.sc) * a.side
        return near & (e >= a.split[0]) & (e <= a.split[2]) & (np.abs(o) <= self.split_half(a.split, e))

    def cover(self, x, y, margin: float = 0.0, *, field=None):
        """The points the junction's own ribbon covers, ``margin`` m inside its edge (flat arrays)."""
        n = len(self.roads)
        d, el, _loc = self.field(x, y) if field is None else field
        w = np.zeros(x.shape)
        for k, r in enumerate(self.roads):
            w = np.where(el == k, _prof(r).ribbon, w)
        if self.round:
            w = np.where(el == n, self.prof.ribbon, w)
        for i, f in enumerate(self.fillets):
            m = el == n + 1 + i
            if m.any():
                w = np.where(m, f.ribbon(x, y), w)
        out = d <= w - margin
        if self.round:
            q = np.sqrt((x - self.C[0]) ** 2 + (y - self.C[1]) ** 2)
            out &= q >= self.Rin - RIM + margin
        if self.look is not None:                        # (the ground itself inside the green islands)
            for loop in self.look.open:
                out &= ~L.inside(loop if abs(margin) < 1e-9 else L.nudge(loop, margin), x, y)
        return out

    def weights(self, x, y):
        """The paint: (carriageway, {slot: share beside it}, grass on the island, its paved rim and the splitters)."""
        n = len(self.roads)
        d, el, loc = self.field(x, y, far=1.0)
        soft = R.EDGE_SOFT
        fin = np.isfinite(d)
        dd = np.where(fin, d, 1e9)
        carr = T.smoothstep(soft, 0.0, dd)
        sides: dict = {}

        def side(m, to, slot):
            if slot >= 0 and m.any():
                w = T.smoothstep(to + soft, to, dd) * (1.0 - carr) * m
                sides[slot] = sides.get(slot, 0.0) + w

        for k, r in enumerate(self.roads):
            p = _prof(r)
            side(el == k, _under(p), p.slot)
        if self.round:
            side(el == n, _under(self.prof), self.prof.slot)
        for i, f in enumerate(self.fillets):
            m = el == n + 1 + i
            if m.any():
                w = f.share(x, y)
                to = _under(f.p1) + (_under(f.p2) - _under(f.p1)) * w
                side(m & (w < 0.5), to, f.p1.slot)
                side(m & (w >= 0.5), to, f.p2.slot)
        grass = paved = None
        if self.round:
            q = np.sqrt((x - self.C[0]) ** 2 + (y - self.C[1]) ** 2)
            edge = self.Rin - RIM + 0.4                      # under the rim's own ribbon (as _under)
            grass = T.smoothstep(edge + soft, edge, q)
            paved = T.smoothstep(self.Rin + soft, self.Rin, q) * (1.0 - grass)
            for a in self.arms:
                m = self.on_split(a, x, y, loc)
                if m is not None:
                    paved = np.maximum(paved, m.astype(float))
        if self.look is not None:                        # the green islands: grass under their own ribbon, so plants can
            for loop, _h, top in self.look.decks:        # grow on them
                if top == L.MAT_GRASS:
                    m = L.inside(loop, x, y).astype(float)
                    carr = carr * (1.0 - m)
                    grass = m if grass is None else np.maximum(grass, m)
        if grass is not None and paved is None:
            paved = np.zeros(x.shape)
        return carr, sides, grass, paved


def fit_plane(t: T.Terrain, j: "Junction", geo: Geo) -> dict:
    """The junction's plane from the ground along its arms – or, for a road whose heights are the user's (Follow off),
    from that road – and how far its banks must reach."""
    rows, z, w = [], [], []
    cx, cy = j.at
    grade = min([r.max_grade for r in geo.roads], default=0.08)

    below = sorted((s for s in t.stamps if s.order < 30 and type(s).shape is not T.Stamp.shape),
                   key=lambda s: s.order)

    def ground(P):
        H = t._bilinear(t.base, P[:, 0], P[:, 1]).astype(np.float64)
        for st in below:
            H = st.shape(P[:, 0], P[:, 1], H)
        return H

    def take(P, h, weight):
        rows.append(np.column_stack([np.ones(len(P)), P[:, 0] - cx, P[:, 1] - cy]))
        z.append(h)
        w.append(np.full(len(P), weight))

    for a in geo.arms:
        e = np.linspace(0.0, max(a.m, 12.0), 13)
        end = a.sc if a.side < 0 else a.road.line().length - a.sc
        e = e[e <= end + 1e-9]
        P = a.place(e, 0.0)
        if a.road.follow or len(a.road.levels) < 2:
            take(P, ground(P), 1.0)
        else:
            take(P, a.road.z_own(a.sc + a.side * e), 25.0)
    if geo.round:
        k = np.arange(24) * (2 * math.pi / 24)
        for r in (0.35 * geo.Ro, geo.Ro):
            P = np.column_stack([cx + r * np.cos(k), cy + r * np.sin(k)])
            take(P, ground(P), 0.5)
    A, b, ww = np.vstack(rows), np.concatenate(z), np.concatenate(w)
    M = (A * ww[:, None]).T @ A
    M[1, 1] += 1e-3 * M[0, 0]
    M[2, 2] += 1e-3 * M[0, 0]
    g = np.linalg.solve(M, (A * ww[:, None]).T @ b)
    gx, gy = float(g[1]), float(g[2])
    tilt = math.sqrt(gx * gx + gy * gy)
    cap = min(TILT[j.kind], 0.6 * grade)
    if tilt > cap:
        gx, gy = gx * cap / tilt, gy * cap / tilt
    zz = float((ww * (b - A[:, 1] * gx - A[:, 2] * gy)).sum() / ww.sum())
    if not j.follow:
        zz = j.z
    out = {"z": round(zz, 4), "gx": round(gx, 6), "gy": round(gy, 6)}
    # the banks: the ground round its corners and ring against the corridor's edge
    old = (j.z, j.gx, j.gy)
    j.z, j.gx, j.gy = out["z"], out["gx"], out["gy"]
    need = 0.0
    pts = []
    for f in geo.fillets:
        for u in np.linspace(0.0, 1.0, 7):
            v = f.v1 + (f.v2 - f.v1) * u
            n = -v / max(np.hypot(*v), 1e-9)
            pts.append((f.c - n * (f.rho - max(f.p1.outer, f.p2.outer)), n))
    if geo.round:
        for a in np.arange(24) * (2 * math.pi / 24):
            n = np.array([math.cos(a), math.sin(a)])
            pts.append((geo.C + n * (geo.Ro + geo.prof.outer), n))
    if pts:
        E = np.array([p for p, _n in pts])
        N = np.array([n for _p, n in pts])
        ze = geo.plane(E[:, 0], E[:, 1])
        fill = max([r.fill for r in geo.roads] + [2.0])
        cut = max([r.cut for r in geo.roads] + [1.5])
        for extra in (2.0, 8.0, 20.0):
            dz = ground(E + N * extra) - ze
            need = max(need, float(np.max(np.where(dz > 0, dz * cut, -dz * fill))))
    j.z, j.gx, j.gy = old
    out["reach"] = round(min(R.REACH_MAX, max(3.0, need + 2.0)), 2)
    return out


# --------------------------------------------------------------------------------------------------------------------
# the stamp
# --------------------------------------------------------------------------------------------------------------------

@T.stamp_kind("junction")
@dataclass
class Junction(T.Stamp):
    """A crossing or a roundabout. Every field is a saved setting; which roads are on it follows from their points."""
    at: tuple = (0.0, 0.0)
    kind: str = "crossing"
    radius: float = 14.0             # roundabout: the ring's outer edge, m from the middle
    ring: float = 6.5                # roundabout: the ring's width
    corner: float = 0.0              # the corners' radius; 0 = by the roads' kinds
    splitters: bool = True           # roundabout: islands between the ways in and out
    stops: str = "all"               # crossing: stop lines on every arm, on the side roads' only, or none
    z: float = 0.0                   # its plane: the height at the middle and the slope
    gx: float = 0.0
    gy: float = 0.0
    country: str = ""                # whose marks, signs and islands it has (``road_look.COUNTRIES``; "" = plain)
    cycle: bool = False              # red cycle paths (when every road on it has kerbs)
    zebra: bool = False              # zebras on the arms with pavements
    apron: float = 0.0               # roundabout: the lorry strip round the island, m
    signs: bool = False              # signs, bollards and lamps
    planting: str = "none"           # roundabout: what grows on the island: none | shrubs
    follow: bool = True              # its height follows the ground (off: the user's height)
    reach: float = 5.0               # m its banks reach
    roads: tuple = ()                # the roads its plane was fitted for (``settle``)
    id: str = "Crossing 1"

    order = ORDER
    tight = True
    keep_near = True

    def __post_init__(self):
        self._t = None
        self._geo = None
        self._geo_key = None
        self._stale = False

    def on_ground(self, t):
        self._t = t

    def check(self):
        if not (isinstance(self.id, str) and self.id.strip()):
            raise T.TerrainError("A junction needs a name")
        if self.kind not in KINDS:
            raise T.TerrainError("A junction is a crossing or a roundabout")
        if len(tuple(self.at)) != 2:
            raise T.TerrainError("A junction's middle needs x and y")
        self.at = tuple(R._num(v, "A junction's middle") for v in self.at)
        for name, what in (("radius", "A roundabout's size"), ("ring", "A ring's width"), ("corner", "A corner's radius"),
                           ("z", "A junction's height"), ("gx", "A junction's slope"), ("gy", "A junction's slope"),
                           ("reach", "A junction's banks")):
            setattr(self, name, R._num(getattr(self, name), what))
        if self.stops not in STOPS:
            raise T.TerrainError("A crossing's stop lines are on all roads, on the side roads or on none")
        if not isinstance(self.splitters, bool) or not isinstance(self.follow, bool):
            raise T.TerrainError("A junction's 'Splitter islands' and 'Follow the ground' are on or off")
        if not isinstance(self.country, str):
            raise T.TerrainError("A junction's country is one of the list, or none")
        if self.country and self.country not in L.COUNTRIES:
            raise T.TerrainError(f"There is no look for the country '{self.country}' (one of {', '.join(L.COUNTRIES)})")
        if not all(isinstance(v, bool) for v in (self.cycle, self.zebra, self.signs)):
            raise T.TerrainError("A junction's 'Cycle paths', 'Zebras' and 'Signs' are on or off")
        if self.planting not in PLANTING:
            raise T.TerrainError("A roundabout's island has shrubs or none")
        self.apron = R._num(self.apron, "A roundabout's lorry strip")
        if not 0.0 <= self.apron <= 5.0:
            raise T.TerrainError("A roundabout's lorry strip is 0 to 5 m wide")
        if self.corner < 0 or self.corner > 40:
            raise T.TerrainError("A corner's radius is 0 (by the roads) to 40 m")
        if not 0 <= self.reach <= R.REACH_MAX:
            raise T.TerrainError(f"A junction's banks reach 0 to {R.REACH_MAX:g} m")
        if max(abs(self.gx), abs(self.gy)) > 0.2:
            raise T.TerrainError("A junction's slope is at most 20 %")
        if self.kind == "roundabout":
            if not RADIUS_MIN <= self.radius <= RADIUS_MAX:
                raise T.TerrainError(f"A roundabout is {2 * RADIUS_MIN:.0f} to {2 * RADIUS_MAX:.0f} m across")
            if self.ring < RING_MIN:
                raise T.TerrainError(f"A roundabout's ring is {RING_MIN:g} m wide or more")
            if self.radius - self.ring < ISLAND_MIN:
                raise T.TerrainError("The ring leaves no room for the island: make the roundabout larger, or its ring "
                                     f"narrower ({self.radius - ISLAND_MIN:.1f} m at most)")
        self.roads = tuple(str(r) for r in self.roads)

    # ---- the shape, made again when it must be --------------------------------------------------------------------------
    def key(self) -> tuple:
        ms = members(self._t, self) if self._t is not None else []
        return (self.at, self.kind, self.radius, self.ring, self.corner, self.splitters, self.reach,
                self.country, self.cycle, self.zebra, self.apron, self.signs, self.planting, self.stops,
                tuple((r.id, i, r.points, r.width, r.lanes, r.kerb_h, r.walk, r.shoulder, r.kind, r.fill, r.cut,
                       r.walk_slot, r.shoulder_slot, r.camber, r.cycle, r.surface) for r, i in ms))

    def geo(self) -> Geo:
        """The shape (raises ``TerrainError`` when it cannot be made)."""
        still = getattr(self._t, "_still", None)
        if still is not None and self._geo is not None and getattr(self, "_geo_still", None) is still:
            return self._geo
        k = self.key()
        if self._geo is None or self._geo_key != k:
            self._geo = None
            self._geo = Geo(self, members(self._t, self) if self._t is not None else [])
            self._geo_key = k
        self._geo_still = still
        return self._geo

    def _try(self) -> Geo | None:
        try:
            return self.geo()
        except T.TerrainError:
            return None

    def bounds(self):
        g = self._try()
        r = g.radius if g is not None else self.radius
        x, y = self.at
        return (x - r, y - r, x + r, y + r)

    def meets(self, rect) -> bool:
        a = self.bounds()
        return not (rect[2] < a[0] or rect[0] > a[2] or rect[3] < a[1] or rect[1] > a[3])

    def _near(self, X, Y, r: float):
        X, Y = np.asarray(X, float), np.asarray(Y, float)
        m = (X - self.at[0]) ** 2 + (Y - self.at[1]) ** 2 <= r * r
        return X, Y, m

    def shape(self, X, Y, H):
        g = self._try()
        if g is None:
            return H
        X, Y, m = self._near(X, Y, g.radius)
        if not m.any():
            return H
        H = np.array(H, float)
        X, Y = np.broadcast_to(X, H.shape), np.broadcast_to(Y, H.shape)
        m = np.broadcast_to(m, H.shape)
        H[m] = g.shape(X[m], Y[m], H[m], self._guard(g))
        return H

    def _guard(self, g: Geo):
        """Its banks make way for what is not on it: the roads beside it (their corridors, coming back over
        ``GUARD`` m) and the other junctions. None = nothing near."""
        if getattr(self._t, "_still", None) is not None:
            if getattr(self._t, "_guards", None) is None:
                self._t._guards = {}
            guards = self._t._guards
            if self.id not in guards:
                guards[self.id] = self._make_guard(g)
            return guards[self.id]
        return self._make_guard(g)

    def _make_guard(self, g: Geo):
        a, on = self.bounds(), {r.id for r in g.roads}
        near = []
        for st in self._t.stamps if self._t is not None else ():
            if st is self or not isinstance(st, (R.Road, Junction)) or st.id in on:
                continue
            b = st.bounds()
            if b[0] <= a[2] and b[2] >= a[0] and b[1] <= a[3] and b[3] >= a[1]:
                near.append(st)
        if not near:
            return None

        def guard(x, y):
            w = np.ones(x.shape)
            for st in near:
                if isinstance(st, Junction):
                    w = np.minimum(w, st.keep(x, y))
                    continue
                _s, o, over, hit = st.locate(x, y, far=st.outer + GUARD)
                q = np.maximum(np.abs(o) - st.outer, 0.0)
                w = np.where(hit, np.minimum(w, T.smoothstep(0.0, GUARD, np.sqrt(q * q + over * over))), w)
            return w
        return guard

    def paint(self, X, Y, W):
        g = self._try()
        if g is None:
            return None
        X, Y, m = self._near(X, Y, g.core + 2.0)
        if not m.any():
            return None
        carr, sides, grass, paved = g.weights(X[m], Y[m])
        slot = next((r.slot for r in g.roads if r.surface == "ribbon"), g.roads[0].slot if g.roads else 3)

        def give(W, s, w):
            if s < 0:
                return W
            full = np.zeros(X.shape)
            full[m] = w
            return T._give(W, s, full)

        for s, w in sides.items():
            W = give(W, s, w)
        W = give(W, slot, carr)
        if grass is not None:
            W = give(W, 4, paved)
            W = give(W, 0, grass)
        return W

    def keep(self, X, Y, reach: float = 0.0):
        g = self._try()
        if g is None:
            return None
        X, Y, m = self._near(X, Y, g.core + reach + 3.0)
        out = np.ones(X.shape)
        if not m.any():
            return out
        x, y = X[m], Y[m]
        n = len(g.roads)
        d, el, _loc = g.field(x, y, far=reach + 2.0)
        ow = np.zeros(x.shape)
        for k, r in enumerate(g.roads):
            ow = np.where(el == k, r.outer - r.half, ow)
        if g.round:
            ow = np.where(el == n, g.prof.outer, ow)
        for i, f in enumerate(g.fillets):
            mi = el == n + 1 + i
            if mi.any():
                ow = np.where(mi, f.outer(x, y), ow)
        k = T.smoothstep(0.5 + reach, 1.5 + reach, np.where(np.isfinite(d), d, 1e9) - ow)
        if g.round:
            q = np.sqrt((x - g.C[0]) ** 2 + (y - g.C[1]) ** 2)
            k = np.maximum(k, T.smoothstep(0.5 + reach, 1.5 + reach, g.Ri - RIM - q))
        if g.look is not None:                           # … and low plants on its green islands
            for loop in g.look.open:
                for P in L.loops(L._grow(L._cs(loop - g.C), -reach)):
                    k = np.where(L.inside(P + g.C, x, y), 1.0, k)
        out[m] = k
        return out

    def base_changed(self, rect):
        if self.follow and self.meets(rect):
            self._stale = True
        return None

    @property
    def ribbon(self) -> bool:
        """Is it drawn as a ribbon (a road on it is; a roundabout without roads too)?"""
        rs = [r for r, _i in members(self._t, self)] if self._t is not None else []
        return any(r.surface == "ribbon" for r in rs) or not rs


# --------------------------------------------------------------------------------------------------------------------
# who is on it, and what it asks of the roads
# --------------------------------------------------------------------------------------------------------------------

def junctions(t: T.Terrain) -> list:
    return [st for st in t.stamps if isinstance(st, Junction)]


def junction(t: T.Terrain, jid: str) -> Junction:
    j = t.stamp(jid)
    if not isinstance(j, Junction):
        raise T.TerrainError(f"There is no crossing or roundabout '{jid}' on this terrain")
    return j


def _on_points(t: T.Terrain) -> dict:
    """{a road's point: [(road, its number)]}, kept while the stamps and the roads' points are the same objects (task 0863c:
    a town's 72 junctions asked this 49,000 times for one change of the ground, 18 s)."""
    kept = getattr(t, "_road_points", None)
    still = getattr(t, "_still", None)
    if kept is not None:
        stamps, rds, was, on, asked = kept
        if still is not None and asked[0] is still:
            return on
        if len(stamps) == len(t.stamps) and all(map(operator.is_, stamps, t.stamps)) \
                and all(r.points is p for r, p in zip(rds, was)):
            asked[0] = still
            return on
    rds = R.roads(t)
    on: dict = {}
    for r in rds:
        for i, p in enumerate(r.points):
            on.setdefault(tuple(p), []).append((r, i))
    t._road_points = (list(t.stamps), rds, [r.points for r in rds], on, [still])
    return on


def members(t: T.Terrain, j: Junction) -> list:
    """[(road, index of its point on the middle)]."""
    return list(_on_points(t).get(tuple(j.at), ()))


def at_point(t: T.Terrain, xy) -> Junction | None:
    """The junction whose middle is exactly at ``xy``."""
    xy = tuple(xy)
    return next((j for j in junctions(t) if tuple(j.at) == xy), None)


def over(t: T.Terrain, x: float, y: float) -> Junction | None:
    """The junction whose carriageway, island or corners lie under (x, y)."""
    for j in junctions(t):
        g = j._try()
        if g is None or (x - j.at[0]) ** 2 + (y - j.at[1]) ** 2 > g.core ** 2:
            continue
        d, _el, _l = g.field(np.array([float(x)]), np.array([float(y)]))
        if d[0] <= 0.5:
            return j
    return None


def _word(j: Junction) -> str:
    return "roundabout" if j.kind == "roundabout" else "crossing"


def nodes_of(t: T.Terrain, road: R.Road) -> tuple:
    """``Road.nodes``: per junction on the road (along it) the point's index, the plane (z at the point, its slope), how
    far the junction reaches back and ahead, and over how many metres the road turns into its own cross-section on each
    side. Refused in words when an arm is too short or something else is in the way."""
    js = junctions(t)
    if not js:
        return ()
    zones = []
    for i, p in enumerate(road.points):
        j = next((j for j in js if tuple(j.at) == tuple(p)), None)
        if j is None:
            continue
        if road.kind == R.MOTORWAY:
            raise T.TerrainError(f"'{road.id}' is a motorway: it has no {_word(j)}s – put an interchange on it")
        g = j.geo()
        k = next(k for k, r in enumerate(g.roads) if r is road or r.id == road.id)
        back, ahead = g.zone(k)
        zones.append((R._pin_s(road, i), back, ahead, i, j))
    if not zones:
        return ()
    zones.sort(key=lambda z: z[0])
    L = road.line().length

    def side(q, sign):
        """The room past this junction's end on one side, in metres (inf: a free end after enough road)."""
        sc, back, ahead, _i, j = zones[q]
        m = ahead if sign > 0 else back
        if m <= 0:
            return math.inf
        nb = q + sign
        if 0 <= nb < len(zones):
            sc2, b2, a2, _i2, j2 = zones[nb]
            gap = abs(sc2 - sc) - m - (b2 if sign > 0 else a2)
            if gap < 2 * FADE_MIN:
                no = T.TerrainError(f"'{j.id}' and '{j2.id}' are too close together on '{road.id}': they need "
                                    f"{abs(sc2 - sc) - gap + 2 * FADE_MIN:.0f} m from middle to middle, and have "
                                    f"{abs(sc2 - sc):.0f} m")
                no.near = (j.id, j2.id)              # (``make_room``)
                raise no
            return 0.5 * gap
        room = (L - sc) if sign > 0 else sc
        end = 1 if sign > 0 else 0
        main = R._main_of(t, road, end)
        if main is not None:
            need = m + main.outer - main.half + R.BAND_RAMP + FADE_MIN
            if room < need:
                raise T.TerrainError(f"'{road.id}' is too short between '{j.id}' and '{main.id}': {room:.0f} m, and it "
                                     f"needs {need:.0f} m")
            return room - m - (main.outer - main.half) - R.BAND_RAMP
        if room < m + 0.5:
            raise T.TerrainError(f"'{road.id}' is too short for {_article(j)}: it goes on for {room:.0f} m from its "
                                 f"middle and needs {m + 0.5:.0f} m – draw it further, or end it on the other road")
        return math.inf

    out = []
    for q, (sc, back, ahead, i, j) in enumerate(zones):
        fb, fa = min(FADE, side(q, -1)), min(FADE, side(q, 1))
        for sd in R.roads(t):                        # side roads joined inside it
            for k, name in enumerate(sd.joins):
                if name != road.id or sd is road:
                    continue
                p = sd.points[0] if k == 0 else sd.points[-1]
                s, _o, _a, _n = road.locate(np.array([p[0]]), np.array([p[1]]), far=1e9)
                w = 1.5 * sd.outer + 1.0
                if sc - back - w < float(s[0]) < sc + ahead + w:
                    raise T.TerrainError(f"'{sd.id}' joins '{road.id}' inside {_article(j)}: move its end "
                                         f"{max(back, ahead) + w:.0f} m or more from the middle, or end it on the "
                                         f"{_word(j)}")
        x, y = road.points[i]
        z = j.z + j.gx * (x - j.at[0]) + j.gy * (y - j.at[1])
        out.append((float(i), z, j.gx, j.gy, back, ahead, fb, fa))
    return tuple(out)


def _article(j: Junction) -> str:
    return f"the {_word(j)} '{j.id}'"


def check(t: T.Terrain) -> None:
    """Every junction can stand as it is, or ``TerrainError`` in words: its shape, no other junction touching it, no
    road running over it that is not on it."""
    js = junctions(t)
    for j in js:
        j.geo()
    for i, a in enumerate(js):
        for b in js[i + 1:]:
            if _touch(a.geo(), b.geo()):
                raise T.TerrainError(f"'{a.id}' and '{b.id}' touch: move them further apart, or make them smaller")
    for j in js:
        g = j.geo()
        for iv in I.interchanges(t):                      # task 0629e
            d, _h = iv.layout().field(np.array([j.at[0]]), np.array([j.at[1]]), g.core + 2.0)
            if d[0] < g.core + 1.0:
                raise T.TerrainError(f"'{j.id}' lies on '{iv.id}': move it further away")
        on = {r.id: k for k, r in enumerate(g.roads)}
        for r in R.roads(t):
            xy, ss = r.line().xy, r.line().s
            m = (xy[:, 0] - j.at[0]) ** 2 + (xy[:, 1] - j.at[1]) ** 2 <= (g.core + r.half + 0.5) ** 2
            if r.id in on:
                back, ahead = g.zone(on[r.id])
                sc = g.sc[on[r.id]]
                m &= (ss < sc - back - 0.5) | (ss > sc + ahead + 0.5)
            if not m.any():
                continue
            d, _el, _l = g.field(xy[m, 0], xy[m, 1])
            if (d < (0.5 * r.half if r.id in on else r.half + 0.3)).any():
                if r.id in on:
                    raise T.TerrainError(f"'{r.id}' comes back over {_article(j)}: make its bend wider")
                raise T.TerrainError(f"'{r.id}' runs over {_article(j)}: end it on the {_word(j)}'s middle to put it "
                                     "on it, or move it away")


def _rim(g: Geo) -> np.ndarray:
    """Points round what a junction owns (its corridor's outer edge)."""
    out = []
    for a in g.arms:
        e = np.linspace(0.0, a.m, max(4, int(a.m) + 1))
        for s in (-1, 1):
            out.append(a.place(e, s * (a.half + a.prof.outer)))
    if g.round:
        k = np.arange(96) * (2 * math.pi / 96)
        r = g.Ro + g.prof.outer
        out.append(np.column_stack([g.C[0] + r * np.cos(k), g.C[1] + r * np.sin(k)]))
    return np.vstack(out) if out else g.C[None, :]


def _touch(a: Geo, b: Geo) -> bool:
    if np.hypot(*(a.C - b.C)) > a.core + b.core + 1.0:
        return False
    if np.hypot(*(a.C - b.C)) < 1e-6:
        return True
    for g, h in ((a, b), (b, a)):
        P = _rim(g)
        d, _el, _l = h.field(P[:, 0], P[:, 1])
        ow = max([x.prof.outer for x in h.arms] + ([h.prof.outer] if h.round else []))
        if (d < ow + 0.5).any():
            return True
    return False


# --------------------------------------------------------------------------------------------------------------------
# making, moving, taking away – inside roads.py's one change
# --------------------------------------------------------------------------------------------------------------------

def _refit(t: T.Terrain) -> None:
    """The planes that must be fitted again: a new or moved junction, other roads on it, a brush stroke that met it."""
    for j in junctions(t):
        ids = tuple(r.id for r, _i in members(t, j))
        if j._stale or j.roads != ids or getattr(j, "_moved", False):
            g = j.geo()
            for k, v in fit_plane(t, j, g).items():
                setattr(j, k, v)
            j.roads = ids
            j._stale = j._moved = False


def tidy(t: T.Terrain) -> None:
    """A crossing that lost its roads goes: with fewer than two on it, or none that goes on through it. Roads that
    ended on it end just before one another's ends."""
    for j in junctions(t):
        at = tuple(j.at)
        for r in {id(r): r for r, _i in members(t, j)}.values():     # a point clicked twice on one spot is one point
            left = [k for k, p in enumerate(r.points) if not (k and tuple(p) == at and tuple(r.points[k - 1]) == at)]
            if len(left) < len(r.points):
                pins = dict(r.pins)
                r.pins = tuple((n, pins[k]) for n, k in enumerate(left) if k in pins)
                r.points = tuple(r.points[k] for k in left)
        if j.kind != "crossing":
            continue
        ms = members(t, j)
        through = [r for r, i in ms if 0 < i < len(r.points) - 1]
        if len(ms) >= 2 and through:
            continue
        t.stamps.remove(j)
        if through:
            continue
        for r, i in ms[1:]:
            _shorten(r, i, r.half + ms[0][0].half)


def _shorten(r: R.Road, i: int, by: float) -> None:
    """The road's end ``i`` (0 or the last point) pulled back ``by`` m along its line."""
    ln = r.line()
    by = min(by, 0.5 * ln.length)
    s = by if i == 0 else ln.length - by
    p = tuple(float(v) for v in ln.at(np.array([s]))[0][0])
    ks = ln.knot_s
    keep = [(q, k) for k, q in enumerate(r.points) if (ks[k] > s + 0.5 if i == 0 else ks[k] < s - 0.5)]
    new = [q for q, _k in keep]
    at = {k: n + (1 if i == 0 else 0) for n, (_q, k) in enumerate(keep)}
    r.points = tuple([p] + new if i == 0 else new + [p])
    r.pins = tuple(sorted((at[k], z) for k, z in r.pins if k in at))


def settle(t: T.Terrain) -> None:
    """After any change of a road or a junction: planes, what each road must know of them, its heights, the side roads
    on it – until nothing changes – then the checks. Called inside ``roads._change``."""
    if getattr(t, "_road_wait", False) or not junctions(t) and not any(r.nodes for r in R.roads(t)):
        return                                       # (``_road_wait``: a road is in pieces for a moment, more changes follow)
    for _ in range(12):
        tidy(t)
        _refit(t)
        moved = False
        for r in sorted(R.roads(t), key=lambda r: r.tier):
            nodes = nodes_of(t, r)
            if nodes != r.nodes:
                R._settle_road(t, r, r.follow)
                R._follow(t, r.id)
                moved = True
        if not moved:
            break
    with t.still():
        check(t)


def _name(t: T.Terrain, kind: str) -> str:
    base = "Roundabout" if kind == "roundabout" else "Crossing"
    n = 1
    used = {st.id for st in t.stamps}
    while f"{base} {n}" in used:
        n += 1
    return f"{base} {n}"


def roundabout_size(rds) -> dict:
    """A roundabout's size for the roads on it: the ring a little wider than the widest, an island of 6 m radius or
    more."""
    w = max([r.width for r in rds], default=6.5)
    ring = float(min(max(math.ceil(2 * (w * 0.95)) / 2, 5.5), 9.0))
    return {"ring": ring, "radius": ring + (7.5 if w >= 5.0 else 5.0)}


def make_crossings(t: T.Terrain, road: R.Road) -> list:
    """A crossing where ``road`` crosses another one (away from a join or a junction they share): a point is put into
    both lines there. Returns the new crossings' names. Inside ``roads._change``."""
    out = []
    for _ in range(40):
        hit = next(iter(R._hits(t, road, touch=True)), None)
        if hit is None:
            break
        other, xy = hit
        if R.MOTORWAY in (road.kind, other.kind):      # task 0629e: a motorway is crossed on a bridge
            up = other if road.kind == R.MOTORWAY != other.kind else road
            down = road if up is other else other
            bridge(t, up, down)
            continue
        out.append(_cross_at(t, road, other, xy))
    return out


def bridge(t: T.Terrain, up: R.Road, down: R.Road) -> None:
    """Task 0629e: ``up`` passes over ``down`` from now on (inside ``roads._change``; the heights follow in ``roads._commit``)."""
    up.over = (*up.over, down.id)
    R.bridges(t, up)                                 # (refused in words where it is too short for one)


def to_bridge(t: T.Terrain, jid: str, top: str | None = None) -> tuple:
    """Task 0629e: a crossing of two roads becomes a bridge: ``top`` (None: the crossing's second road) passes over the other
    one. Returns (the road above, the road below)."""
    j = junction(t, jid)
    ms = members(t, j)
    if len(ms) != 2 or any(not 0 < i < len(r.points) - 1 for r, i in ms):
        raise T.TerrainError(f"A bridge needs two roads that go on past '{jid}': one of them ends here, or there are more")
    names = [r.id for r, _i in ms]
    up = top or names[1]
    if up not in names:
        raise T.TerrainError(f"'{up}' does not cross at '{jid}'")
    down = names[1 - names.index(up)]
    with R._change(t):
        t.stamps.remove(j)
        a, b = t.stamp(up), t.stamp(down)
        a.nodes = b.nodes = ()
        a.over = (*a.over, down)
        for r in (b, a):
            R._settle_road(t, r, r.follow, nodes=False)
            R._follow(t, r.id)
        settle(t)
    return up, down


def swap_bridge(t: T.Terrain, up: str, down: str) -> None:
    """The road below passes over from now on."""
    a, b = R._road(t, up), R._road(t, down)
    if down not in a.over:
        raise T.TerrainError(f"'{up}' has no bridge over '{down}'")
    with R._change(t):
        a.over = tuple(v for v in a.over if v != down)
        b.over = (*b.over, up)
        for r in (a, b):
            R._settle_road(t, r, r.follow)
            R._follow(t, r.id)
        settle(t)


def to_crossing(t: T.Terrain, up: str, down: str) -> list:
    """The bridge away: the two roads cross on the ground. Returns the new crossings' names."""
    a, b = R._road(t, up), R._road(t, down)
    if down not in a.over:
        raise T.TerrainError(f"'{up}' has no bridge over '{down}'")
    if R.MOTORWAY in (a.kind, b.kind):
        raise T.TerrainError("A motorway is only crossed on a bridge: remove one of the roads, or put an interchange here")
    with R._change(t):
        a.over = tuple(v for v in a.over if v != down)
        R._settle_road(t, a, a.follow)
        out = make_crossings(t, a)
        for r in (a, b):
            R._settle_road(t, r, r.follow)
            R._follow(t, r.id)
        settle(t)
    return out


NEAR_POINT = 2.5          # m: a crossing this near one of the standing road's points takes that point …
NEAR_DROP = 8.0           # m: … and the new road's own points this near it make way (else it wiggles there)
MOVE_DROP = 12.0          # m: a crossing moved: its roads' own points this near its new middle make way


def _meet_at(a: R.Road, b: R.Road, xy) -> tuple:
    """The point where the two roads' lines cross, near ``xy`` (the check's 1 m chords are some mm off)."""
    p = np.array(xy, float)
    for _ in range(12):
        q = []
        for r in (a, b):
            s, _o, _a, _n = r.locate(p[None, 0], p[None, 1], far=1e9)
            c, tg, _k = r.line().at(s)
            q.append((c[0], tg[0]))
        den = _cross(q[0][1], q[1][1])
        if abs(den) < 0.05:
            break
        new = q[0][0] + q[0][1] * (_cross(q[1][0] - q[0][0], q[1][1]) / den)
        if np.hypot(*(new - np.array(xy))) > 2.0:
            break
        step = float(np.hypot(*(new - p)))
        p = new
        if step < 1e-9:
            break
    return float(p[0]), float(p[1])


def _put_point(r: R.Road, at: tuple) -> None:
    """A point ``at`` into the road's points, where it lies along the line (its pins move with their points)."""
    s, _o, _a, _n = r.locate(np.array([at[0]]), np.array([at[1]]), far=1e9)
    i = min(max(int(np.searchsorted(r.line().knot_s, float(s[0]))), 1), len(r.points) - 1)
    r.points = tuple(r.points[:i]) + (at,) + tuple(r.points[i:])
    r.pins = tuple((k + 1 if k >= i else k, z) for k, z in r.pins)


def _take_point(t: T.Terrain, r: R.Road, at: tuple, near: float) -> None:
    """``_put_point``, and the road's own unpinned points between its ends less than ``near`` m from it make way."""
    _put_point(r, at)
    _make_way(t, r, at, near)


def _make_way(t: T.Terrain, r: R.Road, at: tuple, near: float) -> None:
    pinned = {i for i, _z in r.pins}
    drop = {i for i in range(1, len(r.points) - 1) if i not in pinned and r.points[i] != at
            and at_point(t, r.points[i]) is None
            and math.hypot(r.points[i][0] - at[0], r.points[i][1] - at[1]) < near}
    if not drop:
        return
    left = [i for i in range(len(r.points)) if i not in drop]
    r.pins = tuple((left.index(i), z) for i, z in r.pins)
    r.points = tuple(r.points[i] for i in left)


def _pass_points(t: T.Terrain, r: R.Road, i: int, at: tuple) -> int:
    """Point ``i`` is about to move along the road to ``at``: the road's own unpinned points it passes make way (else the
    line would turn back on itself). Returns the point's new number."""
    ks = r.line().knot_s
    s, o, _a, _n = r.locate(np.array([at[0]]), np.array([at[1]]), far=1e9)
    if abs(float(o[0])) > MOVE_DROP:                 # (moved off the road, not along it)
        return i
    lo, hi = sorted((float(ks[i]), float(s[0])))
    pinned = {k for k, _z in r.pins}
    left = [k for k in range(len(r.points)) if k in (0, i, len(r.points) - 1) or k in pinned or not lo < ks[k] < hi
            or at_point(t, r.points[k]) is not None]
    r.pins = tuple((left.index(k), z) for k, z in r.pins)
    r.points = tuple(r.points[k] for k in left)
    return left.index(i)


def _cross_at(t: T.Terrain, road: R.Road, other: R.Road, xy) -> str:
    """Put one crossing where ``road`` (the new or moved one) crosses ``other``, on both lines."""
    at = _meet_at(other, road, xy)
    near = [p for p in other.points[1:-1] if math.hypot(p[0] - at[0], p[1] - at[1]) < NEAR_POINT
            and at_point(t, p) is None]
    if near:
        at = min(near, key=lambda p: math.hypot(p[0] - at[0], p[1] - at[1]))
    else:
        _put_point(other, at)
    if at not in road.points:                        # (not moved: a point of its own beside it would make it wiggle)
        _take_point(t, road, at, NEAR_DROP if near else NEAR_POINT)
    j = Junction(at=at, kind="crossing", id=_name(t, "crossing"))
    j.on_ground(t)
    t.stamps.append(j)
    return j.id


def add(t: T.Terrain, kind: str, at, id: str | None = None, **settings) -> Junction:
    """Put a junction down with its middle ``at`` (x, y). A **roundabout** may stand alone (roads end on its middle
    later) and takes a crossing's place when it is put on one, or a road's when it is put on one's line; a **crossing**
    needs two roads that meet there. Side roads joined to its road under the ring end on its middle instead."""
    at = R._xy(at)
    if kind not in KINDS:
        raise T.TerrainError("A junction is a crossing or a roundabout")
    old = at_point(t, at)
    if old is not None:
        if kind == old.kind:
            raise T.TerrainError(f"There is already a {_word(old)} here")
        return move(t, old.id, kind=kind, **settings)
    if id is not None and t.stamp(id) is not None:
        raise T.TerrainError(f"There is already a '{id}' on this terrain")
    with R._change(t):
        j = Junction(at=at, kind=kind, id=id or _name(t, kind))
        j.on_ground(t)
        for r in R.roads(t):                         # on a road's own line: that road goes through it
            if at in r.points:
                continue
            s, o, a, near = r.locate(np.array([at[0]]), np.array([at[1]]), far=0.05)
            if near[0] and a[0] <= 0 and abs(float(o[0])) < 0.05:
                _put_point(r, at)
        if kind == "roundabout":
            for k, v in roundabout_size([r for r, _i in members(t, j)]).items():
                setattr(j, k, v)
        _set(j, settings)
        T._checked(j)
        if kind == "roundabout":
            _take_joined(t, j)
        if kind == "crossing":
            ms = members(t, j)
            if len(ms) < 2 or not any(0 < i < len(r.points) - 1 for r, i in ms):
                raise T.TerrainError("A crossing needs a road that goes on through it and one more road")
        t.stamps.append(j)
        settle(t)
        _still_apart(t, [r for r, _i in members(t, j)])
    return j


def _take_joined(t: T.Terrain, j: Junction) -> None:
    """The T-junctions under a new roundabout: side roads joined to a road on it, their mouths under the ring, end on its
    middle."""
    on = {r.id for r, _i in members(t, j)}
    for sd in R.roads(t):
        for k, name in enumerate(sd.joins):
            i = 0 if k == 0 else len(sd.points) - 1
            p = sd.points[i]
            if name not in on or sd.id in on or math.hypot(p[0] - j.at[0], p[1] - j.at[1]) > j.radius + sd.outer:
                continue
            pts, joins, ends = list(sd.points), list(sd.joins), list(sd.ends)
            pts[i], joins[k], ends[k] = tuple(j.at), "", ()
            sd.points, sd.joins, sd.ends = tuple(pts), tuple(joins), tuple(ends)
            sd.pins = tuple((q, z) for q, z in sd.pins if q != i)
            on.add(sd.id)


def _set(j: Junction, settings: dict) -> None:
    for k, v in settings.items():
        if k in ("roads", "gx", "gy", "reach") or k not in j.settings():
            raise T.TerrainError(f"A junction has no setting '{k}'")
        setattr(j, k, v)


def _still_apart(t: T.Terrain, rds) -> None:
    for r in rds:
        why = R.crossing(t, r)
        if why:
            raise T.TerrainError(why)


def move(t: T.Terrain, jid: str, **settings) -> Junction:
    """Change a junction (``at`` moves it with the roads' points on it; ``kind`` makes a crossing a roundabout and back –
    a name the app gave goes along: "Crossing 2" → "Roundabout 1" –; ``z`` pins its height – ``follow`` goes off). All
    or nothing. Returns it. A junction with a country's look that is moved where a road is short takes tighter corners by
    itself, and its own again where there is room (a corner radius typed by hand stays)."""
    j = junction(t, jid)
    if j.country and "at" in settings and "corner" not in settings:
        want = L.settings(j.country, settings.get("kind", j.kind), [r for r, _i in members(t, j)]).get("corner", 0.0)
        own = list(dict.fromkeys((want, 0.0, L.TIGHT)))
        if any(abs(j.corner - c) < 1e-6 for c in own):
            _fit(t, j, settings, [{"corner": c} for c in own])
            return j
    return _move(t, j, settings)


def _move(t: T.Terrain, j: Junction, settings: dict) -> Junction:
    with R._change(t):
        ms = members(t, j)
        new_kind = settings.get("kind", j.kind)
        if new_kind != j.kind and new_kind == "roundabout":
            for k, v in roundabout_size([r for r, _i in ms]).items():
                settings.setdefault(k, v)
        if new_kind != j.kind and j.country:         # (its country's look comes back when there is room for it: ``dress``)
            for k, v in (("cycle", False), ("zebra", False), ("corner", 0.0)):
                settings.setdefault(k, v)
        if new_kind != j.kind and new_kind == "crossing" and (
                len(ms) < 2 or not any(0 < i < len(r.points) - 1 for r, i in ms)):
            raise T.TerrainError("A crossing needs a road that goes on through it and one more road – remove the "
                                 "roundabout instead")
        if "z" in settings:
            settings.setdefault("follow", False)
        if settings.get("follow") and not j.follow:
            j._moved = True
        if "at" in settings and R._xy(settings["at"]) == tuple(j.at):
            settings.pop("at")
        if "at" in settings:
            at = settings["at"] = R._xy(settings["at"])
            if any(at in r.points and tuple(j.at) != at for r in R.roads(t)):
                raise T.TerrainError("There is already a road's point here")
            for r, i in ms:                          # (points of their own under its new place make way)
                i = _pass_points(t, r, i, at)
                pts = list(r.points)
                pts[i] = at
                r.points = tuple(pts)
                _make_way(t, r, at, max(MOVE_DROP, j.radius if j.kind == "roundabout" else 0.0))
                T._checked(r)
            j._moved = True
        if new_kind != j.kind:
            j._moved = True
            if re.fullmatch(r"(Crossing|Roundabout) \d+", j.id):
                j.id = _name(t, new_kind)
        if any(settings.get(k, getattr(j, k)) != getattr(j, k) for k in ("z", "radius", "ring", "corner", "cycle",
                                                                            "zebra", "country")):
            j._moved = True                           # its plane and how far its banks must reach
        _set(j, settings)
        T._checked(j)
        for r, _i in ms:                              # the roads whose lines moved: heights, then their side roads
            R._settle_road(t, r, r.follow, nodes=False)
            R._follow(t, r.id)
        settle(t)
        _still_apart(t, [r for r, _i in ms])
    return j


def remove(t: T.Terrain, jid: str) -> None:
    """Take a roundabout away: it is a crossing again when its roads can make one, else the roads that ended on it end
    just before its middle. A crossing goes with its roads, never by itself."""
    j = junction(t, jid)
    ms = members(t, j)
    if j.kind == "crossing":
        names = " or ".join(f"'{r.id}'" for r, _i in ms)
        raise T.TerrainError(f"The roads still cross here: move or remove {names}, and the crossing goes with it")
    if len(ms) >= 2 and any(0 < i < len(r.points) - 1 for r, i in ms):
        move(t, jid, kind="crossing")
        return
    with R._change(t):
        t.stamps.remove(j)
        for r, i in ms[1:]:
            _shorten(r, i, r.half + ms[0][0].half)
        for r, _i in ms:
            R._settle_road(t, r, r.follow, nodes=False)
            R._follow(t, r.id)
        settle(t)


def country_of(t: T.Terrain) -> str | None:
    """The country the terrain's roads look like ("" = plain, as before there were countries; None = no roads yet)."""
    sts = [st for st in t.stamps if isinstance(st, (R.Road, Junction, R.I.Interchange))]
    return next((st.country for st in sts if st.country), "") if sts else None


# what a junction without room for all of its country's look does without, one after the other
LEAST = {"cycle": False, "corner": 0.0, "zebra": False}
LESS = ({}, {"corner": 0.0}, {"corner": L.TIGHT}, {"cycle": False}, {"cycle": False, "corner": 0.0}, LEAST)


@contextlib.contextmanager
def _attempt(t: T.Terrain):
    """A part of a change that may be refused: every road and junction is then as it was before it (also inside another
    change, which goes on)."""
    was = [(st, {k: v for k, v in vars(st).items() if k != "_t"}) for st in t.stamps if isinstance(st, (R.Road, Junction))]
    order = list(t.stamps)
    try:
        with R._change(t):
            yield
    except T.TerrainError:
        t.stamps[:] = order
        for st, d in was:
            vars(st).update(d)
        raise


def _fit(t: T.Terrain, j: "Junction", want: dict, tiers=LESS) -> bool:
    """The first of ``tiers`` there is room for (its words when there is none); True = all of ``want``."""
    why = None
    for less in tiers:
        try:
            with _attempt(t):
                _move(t, j, {**want, **{k: v for k, v in less.items() if k in want or k == "corner"}})
            return why is None
        except T.TerrainError as e:
            why = why or e
    raise why


def make_room(t: T.Terrain, call):
    """``call()`` – a change that is refused because junctions of a country's look take too much room is tried once more
    with those on it made plain in size (no cycle paths, no zebras), which then get back what fits. Returns
    (its answer, the names of those that lost something)."""
    try:
        with _attempt(t):
            return call(), []
    except T.TerrainError as e:
        big = [j for j in junctions(t) if j.id in getattr(e, "near", ()) and j.country and (j.cycle or j.zebra)]
        if not big:
            raise
        why = e
    was = [(j, {k: getattr(j, k) for k in LEAST}) for j in big]
    try:
        with _attempt(t):
            for j in big:
                _move(t, j, dict(LEAST))
            out = call()
            short = [j.id for j, want in was if any(j is x for x in t.stamps) and not _fit(t, j, want)]
        return out, short
    except T.TerrainError:
        raise why from None


def redress(t: T.Terrain, rid: str) -> None:
    """A road's kind or kerbs changed: its country's lines and cycle lanes, and – where there is room – the cycle paths of
    the junctions it is on (a country with cycle paths)."""
    with R._change(t):
        road = R._road(t, rid)
        if not road.country:
            return
        for k, v in L.road_settings(road.country, road).items():
            setattr(road, k, v)
        for jid in leave(t, road):
            j = junction(t, jid)
            if L.COUNTRIES.get(j.country) and L.COUNTRIES[j.country].cycle and not j.cycle:
                keep = j.corner
                try:
                    move(t, jid, cycle=True)
                except T.TerrainError:
                    move(t, jid, cycle=False, corner=keep)


def dress(t: T.Terrain, cid: str, ids=None) -> list:
    """Give the roads and junctions ``ids`` (None: all) the look of a country (``road_look``). Where a junction has no room
    for all of it – cycle paths, wide mouths – it gets what fits; returns the names of those."""
    if cid and cid not in L.COUNTRIES:
        raise T.TerrainError(f"There is no look for the country '{cid}' (one of {', '.join(L.COUNTRIES)})")
    with R._change(t):
        for r in R.roads(t):
            if ids is None or r.id in ids:
                for k, v in L.road_settings(cid, r).items():
                    setattr(r, k, v)
        R.I.dress(t, cid, ids)
        todo = [(j, L.settings(cid, j.kind, [r for r, _i in members(t, j)])) for j in junctions(t)
                if ids is None or j.id in ids]
        try:
            with _attempt(t):
                return [j.id for j, want in todo if not _fit(t, j, want)]
        except T.TerrainError:                       # the first one left no room for the next: all small, then what fits
            around = {id(m) for j, _w in todo for r, _i in members(t, j) for m in junctions(t)
                      if any(r is q for q, _k in members(t, m))}
            for j in junctions(t):
                if id(j) in around and not any(j is k for k, _w in todo) and j.country:
                    todo.append((j, {k: getattr(j, k) for k in LEAST}))
            for j, want in todo:
                _move(t, j, {**want, **LEAST})
            return [j.id for j, want in todo if not _fit(t, j, want)]


def fit_stale(t: T.Terrain) -> list:
    """After a brush stroke: the junctions with ``follow`` that it met take the new ground's height (their ids)."""
    ids = [j.id for j in junctions(t) if j._stale]
    if ids:
        with R._change(t):
            settle(t)
    return ids


def leave(t: T.Terrain, road: R.Road) -> list:
    """The junctions a road is on (their ids)."""
    return [j.id for j in junctions(t) if any(r is road for r, _i in members(t, j))]


# --------------------------------------------------------------------------------------------------------------------
# the ribbon
# --------------------------------------------------------------------------------------------------------------------

class _Edge:
    """A stretch of the carriageway's outline, anticlockwise: ``at(d)`` = its points ``d`` m outside it (a number or one
    per point); ``kerb``: a kerb and pavement ``walk`` m wide (per point) are drawn along it."""

    def __init__(self, at, n: int, kerb: bool, walk):
        self.at, self.n, self.kerb = at, n, kerb
        self.walk = np.broadcast_to(np.asarray(walk, float), (n,))


def _arm_edge(a: Arm, e0: float, e1: float, side: int) -> _Edge:
    n = max(2, int(math.ceil(abs(e1 - e0) / R.MESH_STEP)) + 1)
    e = np.linspace(e0, e1, n)
    return _Edge(lambda d: a.place(e, side * (a.half + np.asarray(d, float))), n, a.prof.kerb > 0, a.prof.walk)


def _arc_n(r: float, ang: float) -> int:
    return max(2, int(math.ceil(abs(ang) / (2.0 * math.acos(1.0 - min(ARC_SAG / max(r, 0.1), 0.5))))) + 1)


def _arc(c, r0: float, sign: float, a0: float, a1: float, kerb: bool, walk) -> _Edge:
    n = _arc_n(r0, a1 - a0)
    th = np.linspace(a0, a1, n)
    u = np.column_stack([np.cos(th), np.sin(th)])
    w = walk(c[0] + u[:, 0] * r0, c[1] + u[:, 1] * r0) if callable(walk) else walk
    return _Edge(lambda d: c + u * (r0 + sign * np.broadcast_to(np.asarray(d, float), (n,)))[:, None], n, kerb, w)


def _corner_edge(f: Fillet) -> _Edge:
    a0, a1 = math.atan2(f.v1[1], f.v1[0]), math.atan2(f.v2[1], f.v2[0])
    a1 = a0 + (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    return _arc(f.c, f.rho, -1.0, a0, a1, f.p1.kerb > 0 or f.p2.kerb > 0, f.ribbon)


def _outline(g: Geo) -> list:
    """The carriageway's outline as one list of ``_Edge`` per run between two arms (one closed ring without arms),
    ``inset`` applies at the seams: [(arm it comes from, arm it goes to, edges(inset) )]."""
    if not g.arms:
        return [(None, None, lambda inset: [_arc(g.C, g.Ro, 1.0, 0.0, 2 * math.pi, g.prof.kerb > 0, g.prof.walk)])]
    out = []

    def run(a, b, fs):
        def edges(inset):
            if not fs:                               # along the through road's own edge
                e = _arm_edge(a, a.m - inset, 0.0, 1), _arm_edge(b, 0.0, b.m - inset, -1)
                return list(e)
            es = [_arm_edge(a, a.m - inset, fs[0].ea, 1), _corner_edge(fs[0])]
            if len(fs) == 2:
                a0 = fs[0].ring
                a1 = a0 + (fs[1].ring - a0) % (2 * math.pi)
                es += [_arc(g.C, g.Ro, 1.0, a0, a1, g.prof.kerb > 0, g.prof.walk), _corner_edge(fs[1])]
            es.append(_arm_edge(b, fs[-1].eb, b.m - inset, -1))
            return es
        return edges

    for a, b, fs in g.runs:
        out.append((a, b, run(a, b, fs)))
    return out


def outline(j: Junction) -> np.ndarray | None:
    """The carriageway's outline of a junction, anticlockwise (N x 2) – what the Map draws; None when it has none."""
    g = j._try()
    if g is None:
        return None
    return outline_of(g)


def outline_of(g: Geo) -> np.ndarray:
    parts = [x.at(0.0) for _a, _b, edges in _outline(g) for x in edges(0.0)]
    keep, P = _joined(parts)
    return P[keep]


def _joined(parts: list) -> np.ndarray:
    """Point lists one after the other, a repeated point once."""
    P = np.vstack(parts)
    keep = np.concatenate([[True], np.hypot(*(P[1:] - P[:-1]).T) > 1e-6])
    return keep, P


def _split_loop(sp, d: float = 0.0) -> np.ndarray:
    """A splitter island's outline ``d`` m outside it, as (e, o) – anticlockwise in the arm's own (out, left)."""
    e0, eT, e1 = sp[0], sp[1], sp[2]
    e = np.unique(np.concatenate([np.arange(e0, e1, 0.35), [eT, e1]]))
    w = Geo.split_half(sp, e) + d
    ee = e.copy()
    ee[0] -= d
    ee[-1] += d
    return np.column_stack([np.concatenate([ee, ee[::-1]]), np.concatenate([-w, w[::-1]])])


def _edged(a: Arm) -> bool:
    return a.road.markings in ("edges", "edges_centre")


def _whites(g: Geo, j: Junction) -> list:
    """The white blocks, each a closed anticlockwise loop of points: stop lines, give-way blocks, edge lines round the
    corners. One that would leave the carriageway is left out."""
    out = []
    main = g.through[0] if g.through else -1
    lined = any(a.road.markings != "none" for a in g.arms)     # one road with lines here: every paved one gets its stop line
    for a in g.arms:
        if not lined or j.country or a.road.surface != "ribbon":
            continue
        inn = a.half - (EDGE_IN + EDGE_W / 2 + 0.08 if _edged(a) else 0.15)
        way = 1.0 if a.road.drive == "right" else -1.0         # traffic towards the middle drives on this side
        if not g.round:
            if j.stops == "none" or (j.stops == "side" and a.k == main):
                continue
            lo, hi = (-inn, inn) if a.road.lanes == 1 else ((0.12, inn) if way > 0 else (-inn, -0.12))
            e = a.t + 0.1
            loop = [(e, lo), (e + STOP_W, lo), (e + STOP_W, hi), (e, hi)]
            out.append(np.vstack([a.place(q[0], q[1]) for q in loop]))
            continue
        r0, r1 = g.Ro + 0.2, g.Ro + 0.2 + GIVE_W
        step, half = (GIVE_L + GIVE_GAP) / g.Ro, 0.5 * GIVE_L / g.Ro
        for n in range(60):
            th = a.ang + way * (0.15 / g.Ro + half + n * step)
            q = [(r0, th - half), (r1, th - half), (r1, th + half), (r0, th + half)]
            P = np.array([[g.C[0] + r * math.cos(k), g.C[1] + r * math.sin(k)] for r, k in q])
            d, _el, _l = g.field(P[:, 0], P[:, 1])
            if (d > -(a.half - inn) + 0.05).any():
                break
            out.append(P)
    for a, b, edges in _outline(g):
        if a is None or not (_edged(a) and _edged(b)):
            continue
        es = edges(0.02)
        keep, P1 = _joined([x.at(-(EDGE_IN - EDGE_W / 2)) for x in es])
        _k, P0 = _joined([x.at(-(EDGE_IN + EDGE_W / 2)) for x in es])
        out.append(np.vstack([P1[keep], P0[keep][::-1]]))
    return out


def _refined(co: list, tris: np.ndarray, longest: float) -> tuple:
    """Triangles cut until no side is longer than ``longest`` (their shared sides at the same points)."""
    P = [tuple(p) for p in co]
    for _ in range(12):
        mid: dict = {}

        def cut(i, k):
            key = (min(i, k), max(i, k))
            if key in mid:
                return mid[key]
            a, b = P[i], P[k]
            if math.hypot(a[0] - b[0], a[1] - b[1]) <= longest:
                mid[key] = None
            else:
                P.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
                mid[key] = len(P) - 1
            return mid[key]

        new, again = [], False
        Q, tris = np.array(P), np.asarray(tris, np.int64).reshape(-1, 3)      # (a triangle whose sides are all short stays)
        side = Q[tris] - Q[np.roll(tris, -1, 1)]
        todo = (np.hypot(side[..., 0], side[..., 1]) > longest * (1.0 - 1e-9)).any(1).tolist()
        for (a, b, c), look in zip(tris.tolist(), todo):
            if not look:
                new.append((a, b, c))
                continue
            m = [cut(a, b), cut(b, c), cut(c, a)]
            n = sum(x is not None for x in m)
            if n == 0:
                new.append((a, b, c))
                continue
            again = True
            if n == 3:
                new += [(a, m[0], m[2]), (m[0], b, m[1]), (m[2], m[1], c), (m[0], m[1], m[2])]
                continue
            while m[0] is None or (n == 2 and m[1] is None):       # turned so that the first side is cut
                a, b, c = b, c, a
                m = m[1:] + m[:1]
            if n == 1:
                new += [(a, m[0], c), (m[0], b, c)]
            else:
                new += [(a, m[0], c), (m[0], b, m[1]), (m[0], m[1], c)]
        tris = np.array(new, np.int64)
        if not again:
            break
    return np.array(P), tris


def _tri(loops: list) -> np.ndarray:
    import manifold3d
    return np.asarray(manifold3d.triangulate([np.array(p, np.float64) for p in loops]), np.int64).reshape(-1, 3)


def mesh(t: T.Terrain, j: Junction) -> dict | None:
    """The junction's ribbon, as ``roads.mesh`` gives a road's: ``co`` (V x 3, world), ``faces`` (F x 4) with ``mat``,
    ``tris`` (T x 3) with ``tri_mat`` (0 asphalt, 1 kerb, 2 pavement, 3 white), ``uv`` (V x 2: metres from the middle),
    ``mark`` (V, 0). It lies on the ground as drawn (``height_fine`` + ``LIFT``); its rows at the seams are the roads'
    own. None when only painted tracks meet, or it cannot be made."""
    g = j._try()
    if g is None or not j.ribbon:
        return None
    XY, RD, quads, qmat, tris, tmat = [], [], [], [], [], []

    def points(P, read=None) -> int:
        """Vertices at P; ``read``: where their height is read (a hair to one side of a kerb's step)."""
        base = sum(len(p) for p in XY)
        XY.append(np.asarray(P, float))
        RD.append(np.asarray(P if read is None else read, float))
        return base

    def strip(cols, mats, closed=False, inward=False):
        """Columns of points (each (N x 2 points, where read)) joined to faces that look up / at the carriageway."""
        n = len(cols[0][0])
        base = [points(P, rd) for P, rd in cols]
        for c, mat in enumerate(mats):
            for i in range(n if closed else n - 1):
                k = (i + 1) % n
                q = (base[c] + i, base[c + 1] + i, base[c + 1] + k, base[c] + k)
                quads.append(q[::-1] if inward else q)
                qmat.append(mat)

    # the outline: every run's edge, and across each arm the road's own row
    loop, read = [], []
    runs = _outline(g)
    for a, b, edges in runs:
        es = edges(0.0)
        keep, P = _joined([x.at(0.0) for x in es])
        loop.append(P[keep])
        read.append(np.vstack([x.at(-0.002) for x in es])[keep])
        if b is not None:                            # across arm b, from its right edge to its left
            o = np.array([-b.half / 2, 0.0, b.half / 2])
            loop.append(b.place(np.full(3, b.m), o))
            read.append(b.place(np.full(3, b.m), o))
        for x in es:
            if not x.kerb:
                continue
            w = x.walk
            kw = np.minimum(R.KERB_W, np.maximum(w, 0.02))
            strip([(x.at(0.0), x.at(-0.002)), (x.at(1e-4), x.at(0.002)), (x.at(R.KERB_LIP), None), (x.at(kw), None),
                   (x.at(w), x.at(np.maximum(w - 0.001, 0.002)))],
                  (R.MAT_KERB, R.MAT_KERB, R.MAT_KERB, R.MAT_WALK))
    outline, oread = np.vstack(loop), np.vstack(read)
    if not g.arms:
        outline, oread = outline[:-1], oread[:-1]
    holes, hread = [], []
    if g.round:
        n = _arc_n(g.Ri, 2 * math.pi) - 1
        th = np.arange(n) * (2 * math.pi / n)
        u = np.column_stack([np.cos(th), np.sin(th)])

        def ring(r):
            return g.C + u * r

        Rin = g.Rin
        if Rin < g.Ri:                               # the lorry strip: a low kerb, then its paving up to the island's
            look = {"setts": L.MAT_SETTS, "red": L.MAT_BRICK, "plain": R.MAT_WALK}[L.COUNTRIES[j.country].apron_look]
            strip([(ring(g.Ri), ring(g.Ri + 0.002)), (ring(g.Ri - 1e-4), ring(g.Ri - 0.002)),
                   (ring(g.Ri - R.KERB_W), None), (ring(Rin), ring(Rin + 0.002))],
                  (R.MAT_KERB, R.MAT_KERB, look), closed=True, inward=True)
        strip([(ring(Rin), ring(Rin + 0.002)), (ring(Rin - 1e-4), ring(Rin - 0.002)),
               (ring(Rin - R.KERB_W), None), (ring(Rin - RIM), ring(Rin - RIM + 0.001))],
              (R.MAT_KERB, R.MAT_KERB, R.MAT_WALK), closed=True, inward=True)
        holes.append(ring(g.Ri)[::-1])
        hread.append(ring(g.Ri + 0.002)[::-1])
        for a in g.arms:
            if a.split is None:
                continue
            Q, Qo, Qi = (_split_loop(a.split, d) for d in (0.0, 0.02, -0.02))   # (clear of the line's chords)
            P, Po, Pi = (a.place(q[:, 0], q[:, 1]) for q in (Q, Qo, Qi))
            strip([(P, Po), (P, Pi)], (R.MAT_KERB,), closed=True, inward=True)
            holes.append(P[::-1])
            hread.append(Po[::-1])
            base = points(P, Pi)
            for q in _tri([P]):
                tris.append(tuple(base + int(v) for v in q))
                tmat.append(R.MAT_WALK)
    whites = _whites(g, j)
    rough = _rough(t, j, g)
    up, col = [], []                                 # (first vertex, how much higher), (first vertex, colours)

    def lay(ps, mat, lift):
        """Triangles over what lies there: paint, coloured asphalt, an island's top."""
        for part in _parts(ps):
            F1, P1 = _tri(part), np.vstack(part)
            if rough:
                P1, F1 = _refined(list(P1), F1, 1.2)
            b0 = points(P1)
            tris.extend(tuple(b0 + int(v) for v in q) for q in F1)
            tmat.extend([mat] * len(F1))
            up.append((b0, len(P1), lift))

    if g.look is not None:
        for P, _h, top in g.look.decks:
            Po, Pi = L.nudge(P, 0.01), L.nudge(P, -0.01)
            strip([(P, Po), (P, Pi)], (R.MAT_KERB,), closed=True, inward=True)
            holes.append(P[::-1])
            hread.append(Po[::-1])
            inner = L.loops(L._grow(L._cs(P - g.C), -R.KERB_W))
            rim = [P] + [q[::-1] + g.C for q in inner]
            b0 = points(np.vstack(rim), np.vstack([Pi] + rim[1:]))
            tris.extend(tuple(b0 + int(v) for v in q) for q in _tri(rim))
            tmat.extend([R.MAT_KERB] * (len(tris) - len(tmat)))
            gap = [q[::-1] for q in g.look.open if L.inside(P, q[:1, 0], q[:1, 1])[0]] if top == L.MAT_GRASS else []
            lay([q + g.C for q in inner] + gap, top, 0.0)
        for ps, mat, lift in g.look.flats:
            lay(ps, mat, lift)
    for P in whites:
        holes.append(P[::-1])
        hread.append(P[::-1])
        base = points(P)
        for q in _tri([P]):
            tris.append(tuple(base + int(v) for v in q))
            tmat.append(MAT_WHITE)
    F = _tri([outline] + holes)
    P, rd = np.vstack([outline] + holes), np.vstack([oread] + hread)
    if rough:
        Q, F = _refined(list(P), F, 1.2)
        rd = np.vstack([rd, Q[len(P):]])
        P = Q
    base = points(P, rd)
    tris += [tuple(base + int(v) for v in q) for q in F]
    tmat += [R.MAT_ASPHALT] * len(F)
    XY, RD = np.vstack(XY), np.vstack(RD)
    z = t.height_fine(RD[:, 0], RD[:, 1]) + R.LIFT
    for b0, n, lift in up:
        z[b0:b0 + n] += lift
    colour, more = np.zeros((len(XY), 3)), np.zeros((0, 3), np.int64)
    got = g.look.things.arrays() if g.look is not None else None
    if got is not None:                              # signs, lamps, shrubs: straight up from the ground at their foot
        TV, TF, TC, _foot = got
        z = np.concatenate([z, g.look.things.on(t.height_fine) + TV[:, 2]])
        more = TF + len(XY)
        XY = np.vstack([XY, TV[:, :2]])
        colour = np.vstack([colour, TC])
    return {"colour": colour, "co": np.column_stack([XY, z]), "faces": np.array(quads, np.int64).reshape(-1, 4),
            "mat": np.array(qmat, np.int64), "tris": np.vstack([np.array(tris, np.int64).reshape(-1, 3), more]),
            "tri_mat": np.concatenate([np.array(tmat, np.int64), np.full(len(more), L.MAT_PAINT, np.int64)]), "uv": XY - g.C, "mark": np.zeros(len(XY))}


def _parts(ps: list) -> list:
    """Loops sorted into pieces: each anticlockwise loop with the clockwise ones (its holes) inside it."""
    areas = [L._area(p) for p in ps]
    outer = [[p] for p, area in zip(ps, areas) if area > 0]
    holes = [p for p, area in zip(ps, areas) if area <= 0]
    if holes:
        # A hole belongs to the smallest enclosing loop. Test all the first
        # points together, leaving the output in the original loop order.
        x, y = np.array([h[0] for h in holes]).T
        left = np.ones(len(holes), bool)
        for o in sorted(outer, key=lambda o: L._area(o[0])):
            hit = left & L.inside(o[0], x, y)
            o.extend(holes[i] for i in np.flatnonzero(hit))
            left &= ~hit
            if not left.any():
                break
    return outer


def _shapes_in(t, rect, above):
    """Local height stamps above a junction, with their actual bounds."""
    # Interchange layouts also supply a stamp list, without a terrain grid.
    if getattr(t, "_still", None) is None:
        for st in t.stamps:
            if st.order > above and type(st).shape is not T.Stamp.shape:
                yield st, st.bounds()
        return
    _, stamps, (left, bottom, right, top), _ = t._fine_index()
    x0, y0, x1, y1 = rect
    hit = (left <= x1) & (right >= x0) & (bottom <= y1) & (top >= y0)
    for i in np.flatnonzero(hit):
        st = stamps[i]
        if st.order > above:
            yield st, st.bounds()


def _rough(t: T.Terrain, j: Junction, g: Geo) -> bool:
    """Does something put on top of the roads (the machine's pad, a yard, water, a bump) meet the junction? Its flat
    faces are then cut smaller, to follow it."""
    a = (g.C[0] - g.core, g.C[1] - g.core, g.C[0] + g.core, g.C[1] + g.core)
    # A busy corner can have a dozen small house pads. Ask which samples
    # are on the ribbon together, then give each pad only its own points.

    def changed(batch):
        x, y = (np.concatenate([p[k] for p in batch]) for k in (1, 2))
        on = g.cover(x, y, -0.5)
        start = 0
        for st, X, Y in batch:
            mask = on[start:start + len(X)]
            start += len(X)
            if mask.any():
                H = g.plane(X[mask], Y[mask])
                if np.abs(st.shape(X[mask], Y[mask], H.copy()) - H).max() > 1e-4:
                    return True
        return False

    batch = []
    count = 0
    for st, b in _shapes_in(t, a, above=j.order):
        if b[0] <= a[2] and b[2] >= a[0] and b[1] <= a[3] and b[3] >= a[1]:
            x = np.arange(max(a[0], b[0]), min(a[2], b[2]) + 0.5, 0.5)
            y = np.arange(max(a[1], b[1]), min(a[3], b[3]) + 0.5, 0.5)
            X, Y = (v.ravel() for v in np.meshgrid(x, y))
            batch.append((st, X, Y))
            count += len(X)
            if count >= 4096:
                if changed(batch):
                    return True
                batch, count = [], 0
    return bool(batch) and changed(batch)


def problems(t: T.Terrain, j: Junction) -> list:
    """What is wrong with a junction, in plain words (nothing is refused)."""
    try:
        g = j.geo()
    except T.TerrainError as e:
        return [str(e)]
    out = []
    x0, y0, x1, y1 = t.rect
    if g.C[0] - g.core < x0 or g.C[1] - g.core < y0 or g.C[0] + g.core > x1 or g.C[1] + g.core > y1:
        out.append("Part of it is outside the ground area – grow the area or move it")
    for pd in R._pads(t):
        px0, py0, px1, py1 = pd.rect
        m = pd.margin + pd.slope + g.core
        if px0 - m < g.C[0] < px1 + m and py0 - m < g.C[1] < py1 + m:
            x, y = _rim(g).T                         # how much of the ground there is the pad's: a little does not show
            if (pd.shape(x, y, np.ones(len(x))) - pd.shape(x, y, np.zeros(len(x)))).min() < 0.85:
                out.append("It lies on the machine's pad: the pad stays flat, so its kerbs disappear there – move it away "
                           "from the machine")
                break
    if j.reach >= R.REACH_MAX - 1e-6:
        out.append(f"A bank would reach further than {R.REACH_MAX:g} m: it ends in a steep step there")
    return out
