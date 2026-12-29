"""Motorway interchanges on the terrain (task 0629e; design in ``tasks/0629-roads.md``). No Blender.

An interchange is one **stamp** of ``core/terrain.py`` (``@T.stamp_kind("interchange")``), put down before the roads (order
29.5). Stored are its choices only: which shape, where, which way, for which speed, how high. What it looks like is worked out
(``Layout``, kept while the choices stay):

- **strips** (``road_decks.Strip``): the motorways, the diamond's side road, the slip roads – lines of straights, easing-in and
  round pieces (``road_course``), heights over the interchange's own plane (``z``, ``gx``, ``gy``), edges that vary along them.
  A slip road beside the motorway starts at its outer lane line; the hard shoulder comes back past the nose.
- **decks**: where the upper road passes over the motorway; under a deck's ends the ground slopes 1 : 2 to the road below.
- the diamond's two **roundabouts** are ``road_junctions.Junction`` on a small list of their own (``Inner``), never saved.
- **ports**: where roads go on (``Road.joins`` holds the interchange's name, ``Road.dirs`` the direction).

Lengths of exits and entries: NOA (Rijkswaterstaat 2007) 3-5 and 3-9; steepest 6 %, smallest loop 75 m: DMRB CD 122.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass

import numpy as np

from . import roads as R
from . import road_course as K
from . import road_decks as D
from . import road_junctions as J
from . import road_look as L
from . import terrain as T

SHAPES = {"diamond": "Diamond", "trumpet": "Trumpet", "cloverleaf": "Cloverleaf"}
ABOUT = {"diamond": "an ordinary road over a motorway, with a roundabout on each side",
         "trumpet": "a road that ends on a motorway",
         "cloverleaf": "two motorways that cross"}
SPEEDS = {120: (100.0, 150.0, 250.0, 100.0), 100: (90.0, 110.0, 200.0, 90.0), 80: (70.0, 80.0, 155.0, 80.0)}
#         km/h: exit taper, exit lane, entry lane, entry taper (m)
UNDER = 1.0               # m: the ground's asphalt ends this far inside a ribbon's edge (else the 1 m ground shows teeth beside it)
ORDER = 29.5
AUX = D.LE + D.SLIP                    # 12.6: the middle of a slip road beside the motorway
R_LOOP, EASE = 75.0, 45.0
GRADE = 0.04                           # the start value of a slip road's steepness
GRADE_MAX = 0.06
TILT = 0.02                            # the plane's steepest slope (less where a road would get too steep: ``gentle``)
YR, RR, RING = 82.0, 20.0, 7.0         # the diamond's roundabouts: m from the motorway's middle, their size
LEVEL = 45.0                           # m each side of a bridge the upper road stays level
PAST = 20.0                            # m of plain motorway past the last slip road
SIDE_HALF = 3.5                        # half the diamond's side road
STEP = 1.0


def _smooth(a: float, b: float, x):
    return T.smoothstep(a, b, x)


class Inner:
    """What ``road_junctions`` asks of a terrain, for the roundabouts of a diamond: the roads and junctions on it."""

    def __init__(self, stamps, high):
        self.stamps, self.height_fine = stamps, high

    def stamp(self, sid):
        return next((s for s in self.stamps if s.id == sid), None)


@dataclass(frozen=True)
class Port:
    """Where a road goes on: ``at`` and ``out`` (the way out) in the world, what fits (``motorway`` or an ordinary road)."""
    at: tuple
    out: tuple
    motorway: bool
    name: str


class Layout:
    """The interchange worked out in the world; heights are over its plane."""

    def __init__(self, iv: "Interchange"):
        self.C = np.array(iv.at, float)
        a = math.radians(iv.turn)
        self.e = np.array([math.cos(a), math.sin(a)])
        self.n = np.array([-self.e[1], self.e[0]])
        self.hand = 1.0 if iv.drive == "right" else -1.0
        self.up = float(iv.up)
        self.lengths = SPEEDS[iv.speed]
        self.iv = iv
        self.strips: list = []
        self.mains: list = []
        self.slips: list = []
        self.ports: list = []
        self.rings: list = []                    # (x, y) of the roundabouts in the world
        self.inner: list = []
        getattr(self, "_" + iv.form)()
        for m in self.mains:
            self._edges(m)
        self.strips = self.mains + [q for s in self.slips for q in (s.part(s.span[0], 0.5 * sum(s.span)),
                                                                     s.part(0.5 * sum(s.span), s.span[1]))]
        self.ground = self.strips                # (the ground runs on under a roundabout's edge: ``settle`` cuts the ribbons)
        P = np.vstack([s.xy for s in self.mains + self.slips])
        r = AUX + D.SLIP + D.VERGE
        self.box = (P[:, 0].min() - r, P[:, 1].min() - r, P[:, 0].max() + r, P[:, 1].max() + r)
        self.radius = float(np.hypot(*(P - self.C).T).max())

    # ---- building ------------------------------------------------------------------------------------------------------
    def world(self, u, v, q: int = 0) -> np.ndarray:
        """A place in the interchange (along the motorway, to its left) after ``q`` quarter turns, in the world."""
        for _ in range(q % 4):
            u, v = -v, u
        return self.C + self.e * u + self.n * (v * self.hand)

    def way(self, u, v, q: int = 0) -> np.ndarray:
        return self.world(u, v, q) - self.C

    def course(self, pieces, u, v, du, dv, q: int = 0) -> K.Course:
        x, y = self.world(u, v, q)
        ux, uy = self.way(du, dv, q)
        return K.Course(K.data(pieces, x, y, ux, uy, self.hand), STEP)

    def main(self, name, a, b, q, h, half=None, kind="dual", decks=(), ends=(True, True), **marks):
        """A road straight through: from ``a`` to ``b`` m along its own axis (``q`` quarter turns from the motorway's).
        ``h`` and ``half`` ask a place along the axis."""
        ln = self.course(K.straight(b - a), a, 0.0, 1.0, 0.0, q)
        x = ln.s + a
        w = D.HALF if half is None else half(x)
        st = D.Strip(name, ln, h(x) if callable(h) else h, w, w, kind, self.hand, [(d[0] - a, d[1] - a) for d in decks],
                     ends=ends, **marks)
        st.a = a                                    # station 0 lies here on its axis
        self.mains.append(st)
        return st

    def slip(self, name, pieces, start, q=0, exit=None, entry=None, h0=0.0, h1=0.0, keep0=8.0, keep1=8.0, decks=(),
             weave=(0.0, 0.0), tapers=None):
        """A slip road from ``start`` (u, v, du, dv). ``exit`` / ``entry`` = the main road it leaves / joins; ``h0`` / ``h1`` its
        height at an end without one, kept for ``keep0`` / ``keep1`` m; ``weave``: m of lane beside a main road at its
        start / end that goes on into another slip road (no taper there)."""
        ln = self.course(pieces, *start, q=q)
        n, tot = len(ln.s), ln.length
        te, _la, _lb, tb = tapers or self.lengths
        right = np.full(n, D.SLIP)
        ls, lw = [0.0, tot], [D.SLIP_LANE, D.SLIP_LANE]
        less = D.SLIP - D.HARD                       # its outer edge where it starts: the hard shoulder's
        if exit is not None and not weave[0]:
            right = np.minimum(right, -less + (D.SLIP + less) * np.clip(ln.s / te, 0, 1))
            ls, lw = [0.0, te] + ls[1:], [0.0, D.SLIP_LANE] + lw[1:]
        if entry is not None and not weave[1]:
            right = np.minimum(right, -less + (D.SLIP + less) * np.clip((tot - ln.s) / tb, 0, 1))
            ls, lw = ls[:-1] + [tot - tb, tot], lw[:-1] + [D.SLIP_LANE, 0.0]
        st = D.Strip(name, ln, 0.0, D.SLIP, right, "slip", self.hand, decks)
        st.marks["lane"] = (ls, lw)
        st.on = (exit, entry)
        P = st.place(ln.s, st.left)                  # its inner edge against the main road beside it
        beside, h, slope, at = [], [h0, h1], [0.0, 0.0], [keep0, tot - keep1]
        for k, m in enumerate((exit, entry)):
            if m is None:
                continue
            u = (P - m.xy[0]) @ m.t[0]
            o = np.abs((P - m.xy[0]) @ np.array([-m.t[0, 1], m.t[0, 0]]))
            run = (o if k == 0 else o[::-1]) < D.LE + 0.5
            i = int(np.argmin(run)) if not run.all() else n - 1
            run2 = (o if k == 0 else o[::-1]) < D.HALF + 0.5
            i2 = max(int(np.argmin(run2)) if not run2.all() else n - 1, i)
            nose, free = (ln.s[i], ln.s[i2]) if k == 0 else (ln.s[n - 1 - i], ln.s[n - 1 - i2])
            on = ln.s <= free if k == 0 else ln.s >= free
            st.h[on] = m.of("h", u[on])
            uu = np.interp([free - 0.5, free + 0.5], ln.s, u)
            hh = m.of("h", uu)
            h[k], slope[k], at[k] = float(hh.mean()), float(hh[1] - hh[0]), float(free)
            t = 0.0 if weave[k] else (0.5 * te if k == 0 else 0.5 * tb)
            beside.append((-1.0, nose, t, nose) if k == 0 else (nose, tot + 1.0, nose, tot - t))
            m.side = getattr(m, "side", [])
            m.side.append((st, k, u, o, i if k == 0 else n - 1 - i))
        st.marks["beside"] = beside
        if exit is None:
            st.h[ln.s <= at[0]] = h0
        if entry is None:
            st.h[ln.s >= at[1]] = h1
        d = at[1] - at[0]
        f = np.clip((ln.s - at[0]) / d, 0, 1)
        mid = (ln.s > at[0]) & (ln.s < at[1])
        z = (h[0] * (1 + 2 * f) * (1 - f) ** 2 + slope[0] * d * f * (1 - f) ** 2 + h[1] * f * f * (3 - 2 * f)
             - slope[1] * d * f * f * (1 - f))
        st.h[mid] = z[mid]
        self.slips.append(st)
        return st

    def _edges(self, m) -> None:
        """Where slip roads run beside it the main road ends at its outer lane line; past the nose the hard shoulder comes
        back between the two."""
        for st, k, u, o, i in getattr(m, "side", ()):
            n = len(u)
            c = m.xy[0]
            nl = np.array([-m.t[0, 1], m.t[0, 0]]) * m.hand
            side = "left" if float((st.xy[0 if k == 0 else -1] - c) @ nl) > 0 else "right"
            idx = np.arange(n) if k == 0 else np.arange(n)[::-1]
            far = np.nonzero(o[idx] > D.HALF + 1.0)[0]
            idx = idx[:int(far[0]) + 1] if len(far) else idx
            uu, oo = u[idx], np.maximum(o[idx], D.LE)
            if uu[0] > uu[-1]:
                uu, oo = uu[::-1], oo[::-1]
            e = getattr(m, side)
            tip, step = float(u[0 if k == 0 else -1]), float(np.diff(m.s).max()) + 1e-6
            on = (m.s >= uu[0]) & (m.s <= uu[-1]) & (np.abs(m.s - tip) > step)       # (full width again just before the tip)
            e[on] = np.minimum(e[on], np.interp(m.s[on], uu, oo) + 0.005)            # (no hairline between the two)
            a, b = sorted((float(u[0 if k == 0 else -1]), float(u[i])))
            m.marks.setdefault("open_" + side, [])
            m.marks["open_" + side].append((a, b))

    def port(self, name, u, v, du, dv, motorway=True):
        self.ports.append(Port(tuple(float(x) for x in self.world(u, v)), tuple(float(x) for x in self.way(du, dv)),
                               motorway, name))

    # ---- the shapes -----------------------------------------------------------------------------------------------------
    def _diamond(self):
        te, la, lb, tb = self.lengths
        A, up = 0.30, self.up
        free = [K.bend(-A, 400.0, 70.0), None, K.bend(A, 300.0, 60.0), K.straight(75.0)]
        cut = K.connect([None, *free], (3000.0, -YR + AUX))
        off = [(te + la, 0.0, 0.0)] + cut[1:]
        reach = 3000.0 - cut[0][0]                             # from the bend's start to the roundabout's middle
        on = K.back(cut[1:]) + [(lb + tb, 0.0, 0.0)]
        end = max(reach + te + la, reach + lb + tb) + PAST
        M = self.main("Motorway", -end, end, 0, 0.0)
        drop = 1.5 * up / 0.05
        top, foot = YR + 50.0, YR + 50.0 + drop
        side = foot + 10.0
        dh = D.half_deck(D.HALF + D.VERGE, up=up)
        S = self.main("Side road", -side, side, 1, lambda x: up * _smooth(foot, top, np.abs(x)), lambda x: SIDE_HALF, "road",
                      [(-dh, dh)])
        S.lows = [(*self.C, *self.e, 0.0, D.RES)]
        rds = []
        for q in (0, 2):
            a = self.slip(f"Exit {1 + q // 2}", off, (-reach - te - la, -AUX, 1.0, 0.0), q, exit=M, h1=up, keep1=62.0)
            b = self.slip(f"Entry {1 + q // 2}", on, (0.0, -YR, 1.0, 0.0), q, entry=M, h0=up, keep0=62.0)
            c = self.world(0.0, -YR, q)
            self.rings.append(tuple(float(x) for x in c))
            for st, i in ((a, 1), (b, 0)):
                pts = [tuple(float(x) for x in st.xy[0]), tuple(float(x) for x in st.xy[-1])]
                pts[i] = self.rings[-1]
                rds.append(self._road(st.name, st.line, pts, 2 * D.SLIP, 1, (st.s / st.line.length, st.h)))
        far = [tuple(float(x) for x in self.world(-side, 0.0, 1)), self.rings[0], self.rings[1],
               tuple(float(x) for x in self.world(side, 0.0, 1))]
        rds.append(self._road("Side road", None, far, 2 * SIDE_HALF, 2, (S.s / S.line.length, S.h)))
        self.inner = rds
        self.port("west", -end, 0, -1, 0)
        self.port("east", end, 0, 1, 0)
        self.port("south", 0, -side, 0, -1, False)
        self.port("north", 0, side, 0, 1, False)

    def _road(self, name, line, pts, width, lanes, h) -> R.Road:
        """A road as the roundabouts know one (never on the terrain)."""
        r = R.Road(points=tuple(pts), id=name, **{**R.kind_settings("road"), "width": width, "lanes": lanes, "camber": 0.0,
                                                "shoulder": D.VERGE, "fill": D.BANK, "cut": D.BANK, "shoulder_slot": 0,
                                                "drive": self.iv.drive}, country=self.iv.country)
        if line is not None:
            r._line, r._key = line, tuple(tuple(float(v) for v in p) for p in r.points)
        r._over = h
        return r

    def _trumpet(self):
        te, la, lb, tb = self.lengths
        up = self.up
        side = SPEEDS[80]
        x1, dh = 0.8 + D.SLIP, D.half_deck(AUX + D.SLIP + D.VERGE, up=up)
        turn = K.bend(-0.5 * math.pi, 200.0, 60.0)
        far = K.place(turn)[0]                                 # its corner's length each way
        v1 = AUX + far
        foot = LEVEL + 1.5 * up / GRADE
        top = max(v1 + side[2] + side[3] + PAST, foot + 10.0)
        # the loop: down to under the bridge, beside the motorway
        B = K.bend(-1.5 * math.pi, R_LOOP, EASE)
        bx, by, _h = K.place(B)                                # m forward (south), to the left (east)
        go = AUX - dh - bx                                     # … of straight before it
        # round the loop, over the bridge
        A = 0.6
        out = [K.bend(-A, 300.0, 70.0), None, K.bend(0.5 * math.pi + A, 100.0, 50.0),
               K.straight(go + 0.5 * EASE - 25.0)]             # (its round part has the loop's middle)
        cut = K.connect([None, *out], (3000.0, -dh + AUX))
        r0 = 3000.0 - cut[0][0] - x1                           # the nose lies this far west of the middle
        west = max(r0 + te + la, v1 + lb + tb) + PAST
        east = max(v1 + te + la, -x1 + by + lb + tb) + PAST
        M = self.main("Motorway", -west, east, 0, 0.0)

        def wide(x, a, b):
            return a + (b - a) * _smooth(70.0, 190.0, x)
        S = self.main("Motorway that ends", -dh, top, 1, lambda x: up * _smooth(foot, LEVEL, x),
                      lambda x: wide(x, 0.8 + 2 * D.SLIP, D.HALF), "dual", [(-dh, dh)], ends=(False, True))
        x = np.arange(60.0, 205.0, 5.0)
        S.marks["reserve"] = (x + dh, wide(x, 0.8, D.RES))
        S.marks["lanes"] = (x + dh, _smooth(70.0, 190.0, x))
        S.lows = [(*self.C, *self.e, 0.0, D.RES)]
        self.slip("Loop", K.straight(go) + B + [(lb + tb, 0.0, 0.0)], (-x1, -dh, 0.0, -1.0), entry=M, h0=up, keep0=95.0)      # (level while the two lie side by side)
        self.slip("Round the loop", [(te + la, 0.0, 0.0)] + cut[1:], (-r0 - te - la, -AUX, 1.0, 0.0), exit=M, h1=up,
                  keep1=95.0)
        self.slip("Right turn 1", [(te + la, 0.0, 0.0)] + turn + [(side[2] + side[3], 0.0, 0.0)],
                  (v1 + te + la, AUX, -1.0, 0.0), exit=M, entry=S, tapers=(te, la, side[2], side[3]))
        self.slip("Right turn 2", [(side[0] + side[1], 0.0, 0.0)] + turn + [(lb + tb, 0.0, 0.0)],
                  (-AUX, v1 + side[0] + side[1], 0.0, -1.0), exit=S, entry=M, tapers=(side[0], side[1], lb, tb))
        self.port("west", -west, 0, -1, 0)
        self.port("east", east, 0, 1, 0)
        self.port("north", 0, top, 0, 1)

    def _cloverleaf(self):
        te, la, lb, tb = self.lengths
        up = self.up
        B = K.bend(-1.5 * math.pi, R_LOOP, EASE)
        bx, by, _h = K.place(B)
        go = AUX - bx                                          # from the crossing to the loop

        def turn(mid):
            return K.bend(-0.25 * math.pi, 200.0, 60.0) + K.straight(mid) + K.bend(-0.25 * math.pi, 200.0, 60.0)

        def off(mid):                                          # how far from the crossing the right turn's middle passes
            x, y, _h2 = K.place(turn(mid))
            px, py, _h3 = K.place(K.bend(-0.25 * math.pi, 200.0, 60.0) + K.straight(0.5 * mid))
            return math.hypot(-AUX - x + px, -AUX + py)
        cx, cy, _h4 = K.place(B[:1] + [(0.5 * B[1][0], B[1][1], B[1][2])])     # the loop's furthest point
        want = math.hypot(go + cx, -AUX + cy) + 2 * D.SLIP + 14.0
        a, b = off(100.0), off(200.0)
        mid = 100.0 + (want - a) * 100.0 / (b - a)
        T_ = turn(max(mid, 10.0))
        nose = AUX + K.place(T_)[0]
        end = nose + max(te + la, lb + tb) + PAST
        foot = LEVEL + 1.5 * up / GRADE
        dh = D.half_deck(AUX + D.SLIP + D.VERGE, up=up)
        M = self.main("Motorway", -end, end, 0, 0.0)
        N = self.main("Second motorway", -end, end, 1, lambda x: up * _smooth(foot, LEVEL, np.abs(x)), decks=[(-dh, dh)])
        N.lows = [(*self.C, *self.e, 0.0, D.RES)]
        loop = K.straight(go) + B + K.straight(go)
        total = sum(p[0] for p in loop)
        for q in range(4):
            m, n = (M, N) if q % 2 == 0 else (N, M)
            st = self.slip(f"Loop {q + 1}", loop, (0.0, -AUX, 1.0, 0.0), q, m, n, weave=(go, go),
                           decks=[(total - dh, total, True, False)] if n is N else [(0.0, dh, False, True)])
            st.lows = N.lows
            self.slip(f"Right turn {q + 1}", [(te + la, 0.0, 0.0)] + T_ + [(lb + tb, 0.0, 0.0)],
                      (-nose - te - la, -AUX, 1.0, 0.0), q, m, n)
        for q, name in enumerate(("east", "north", "west", "south")):
            u, v = [(end, 0), (0, end), (-end, 0), (0, -end)][q]
            self.port(name, u, v, u / end, v / end)

    # ---- the roundabouts -------------------------------------------------------------------------------------------------
    def settle(self, iv: "Interchange") -> None:
        """The diamond's roundabouts and the roads as they know them, at the interchange's plane."""
        key = (iv.z, iv.gx, iv.gy, iv.country)
        if not self.rings or getattr(self, "_settled", None) == key:
            return
        rds = self.inner
        inner = Inner([], lambda x, y: iv.surface(x, y))
        inner.stamps = list(rds)
        self.js = []
        for r in rds:
            r.country, r.nodes = iv.country, ()
            ln = r.line()
            q = np.linspace(0.0, ln.length, max(2, int(math.ceil(ln.length / R.LEVEL_STEP)) + 1))
            P = ln.at(q)[0]
            r.levels = tuple((iv.plane(P[:, 0], P[:, 1]) + np.interp(q / ln.length, *r._over)).tolist())
        for i, c in enumerate(self.rings):
            j = J.Junction(at=c, kind="roundabout", radius=RR, ring=RING, id=f"Roundabout {i + 1}",
                           z=float(iv.plane(np.array([c[0]]), np.array([c[1]]))[0] + iv.up), gx=iv.gx, gy=iv.gy,
                           reach=min(D.BANK * iv.up + 8.0, R.REACH_MAX), country=iv.country)
            if iv.country:
                for k, v in L.settings(iv.country, "roundabout", rds).items():
                    if k in ("splitters", "apron", "signs", "zebra", "planting"):
                        setattr(j, k, v)
                j.cycle = False
            j._t = inner
            j._guard = lambda g: self._guard
            inner.stamps.append(j)
            self.js.append(j)
        for r in rds:
            r.nodes = J.nodes_of(inner, r)
        cut = {}
        for j in self.js:                                       # the strips stop at the roundabouts' seams
            g = j.geo()
            for k, r in enumerate(g.roads):
                cut.setdefault(r.id, []).append((g.sc[k] - g.zone(k)[0], g.sc[k] + g.zone(k)[1]))
        out = []
        for s in self.mains + self.slips:
            a, b = s.span
            parts = [(a, b)]
            s.marks["fade"] = [v for p in cut.get(s.name, ()) for v in p]
            for x, y in cut.get(s.name, ()):
                parts = [p for u, v in parts for p in ((u, min(v, x)), (max(u, y), v)) if p[1] - p[0] > 0.01]
            if s.kind == "slip":
                m = 0.5 * (a + b)
                parts = [p for u, v in parts for p in ((u, min(v, m)), (max(u, m), v)) if p[1] - p[0] > 0.01]
            out += [s.part(*p) if p != (a, b) else s for p in parts]
        self.strips = out
        self._settled = key

    def _guard(self, x, y):
        """A roundabout's banks make way for the strips."""
        w = np.ones(x.shape)
        for s in self.strips:
            n, sc, o, a = s.locate(x, y, s.wide + D.VERGE + J.GUARD)
            d = np.sqrt(np.maximum(np.abs(o) - s.edge(sc, o) - D.VERGE, 0.0) ** 2 + a * a)
            w[n] = np.minimum(w[n], np.where(s.on_deck(sc) | (a > 0), 1.0, _smooth(0.0, J.GUARD, d)))
        return w

    # ---- asking ---------------------------------------------------------------------------------------------------------
    def field(self, x, y, far: float = 3.0, skip=None):
        """m outside the nearest pavement (< 0 inside, ``far`` at most) and that pavement's height over the plane; a deck
        counts as pavement too."""
        d, h = np.full(x.shape, float(far)), np.zeros(x.shape)
        for s in self.strips:
            if s is skip:
                continue
            n, sc, o, a = s.locate(x, y, s.wide + far)
            q = np.abs(o) - s.edge(sc, o)
            q = np.where(a > 0.02, np.sqrt(np.maximum(q, 0.0) ** 2 + a * a), q)
            m = q < d[n]
            d[n[m]], h[n[m]] = q[m], s.of("h", sc[m])
        for j in getattr(self, "js", ()):
            g = j._try()
            if g is None:
                continue
            m = np.nonzero((x - g.C[0]) ** 2 + (y - g.C[1]) ** 2 <= (g.core + far) ** 2)[0]
            if len(m):
                q, _el, _loc = g.field(x[m], y[m])
                q = np.where(np.isfinite(q), q, far)
                m2 = q < d[m]
                d[m[m2]], h[m[m2]] = q[m2], self.up
        return d, h

    def shapes(self) -> list:
        """[(left edge, right edge)] of every stretch of road, as many points on both (the Map)."""
        out = []
        for s in self.strips:
            q = np.linspace(*s.span, max(2, int((s.span[1] - s.span[0]) / 5.0) + 1))
            out.append((s.place(q, s.of("left", q)), s.place(q, -s.of("right", q))))
        return out

    def outline(self) -> list:
        """The edges of everything as lines (x, y): what is shown while it is put down or moved."""
        out = []
        for s in self.mains + self.slips:
            q = np.linspace(*s.span, max(2, int((s.span[1] - s.span[0]) / (30.0 if s.kind != "slip" else 8.0)) + 1))
            out += [s.place(q, s.of("left", q)), s.place(q, -s.of("right", q))]
        k = np.linspace(0, 2 * math.pi, 49)
        for c in self.rings:
            out.append(np.array(c) + RR * np.column_stack([np.cos(k), np.sin(k)]))
        return out


# --------------------------------------------------------------------------------------------------------------------
# the stamp
# --------------------------------------------------------------------------------------------------------------------

@T.stamp_kind("interchange")
@dataclass
class Interchange(T.Stamp):
    """A motorway interchange. Every field is a saved choice."""
    form: str = "diamond"            # one of ``SHAPES``
    at: tuple = (0.0, 0.0)
    turn: float = 0.0                # degrees: the motorway's direction, anticlockwise from east
    speed: int = 100                 # km/h: how long its exits and entries are
    up: float = D.UP                 # m from the motorway to the road over it
    z: float = 0.0                   # its plane: the motorway's height at the middle and the slope
    gx: float = 0.0
    gy: float = 0.0
    follow: bool = True              # its height follows the ground (off: the user's)
    reach: float = 24.0              # m its banks reach
    drive: str = "right"
    country: str = ""
    road: str = ""                   # the motorway it was put into, and where that ended when it ended inside: (end, m along
    tails: tuple = ()                # its line from the middle) – ``remove`` gives the motorway back
    id: str = "Interchange 1"

    order = ORDER
    keep_near = True

    def __post_init__(self):
        self._lay = None
        self._lay_key = None
        self._stale = False

    def check(self):
        if not (isinstance(self.id, str) and self.id.strip()):
            raise T.TerrainError("An interchange needs a name")
        if self.form not in SHAPES:
            raise T.TerrainError(f"An interchange is one of: {', '.join(v.lower() for v in SHAPES.values())}")
        if len(tuple(self.at)) != 2:
            raise T.TerrainError("An interchange's middle needs x and y")
        self.at = tuple(R._num(v, "An interchange's middle") for v in self.at)
        for name, what in (("turn", "An interchange's direction"), ("up", "A bridge's height"), ("z", "An interchange's height"),
                           ("gx", "An interchange's slope"), ("gy", "An interchange's slope"),
                           ("reach", "An interchange's banks")):
            setattr(self, name, R._num(getattr(self, name), what))
        self.turn = self.turn % 360.0
        if isinstance(self.speed, bool) or self.speed not in SPEEDS:
            raise T.TerrainError(f"An interchange is made for {', '.join(str(v) for v in sorted(SPEEDS))} km/h")
        self.speed = int(self.speed)
        if not D.HEAD + D.DECK <= self.up <= 9.0:
            raise T.TerrainError(f"The road over the motorway lies {D.HEAD + D.DECK:.1f} to 9 m above it")
        if max(abs(self.gx), abs(self.gy)) > 0.05:
            raise T.TerrainError("An interchange's slope is at most 5 %")
        if self.gx or self.gy:                               # (worked out, never typed: laid flatter, not refused)
            self.gx, self.gy = gentle(self, self.gx, self.gy)
        if not 0 <= self.reach <= R.REACH_MAX:
            raise T.TerrainError(f"An interchange's banks reach 0 to {R.REACH_MAX:g} m")
        if self.drive not in R.DRIVES:
            raise T.TerrainError("A road is driven on the right or on the left")
        if not isinstance(self.country, str) or (self.country and self.country not in L.COUNTRIES):
            raise T.TerrainError("An interchange's country is one of the list, or none")
        if not isinstance(self.follow, bool):
            raise T.TerrainError("An interchange's 'Follow the ground' is on or off")
        try:
            self.tails = tuple((str(n), R._num(u, "The end of an interchange's motorway")) for n, u in self.tails)
        except (TypeError, ValueError):
            raise T.TerrainError("The ends of an interchange's motorway are a name and a length") from None
        if not isinstance(self.road, str):
            raise T.TerrainError("An interchange's motorway is a name")

    # ---- the plane ----------------------------------------------------------------------------------------------------
    def plane(self, x, y):
        return self.z + self.gx * (np.asarray(x, float) - self.at[0]) + self.gy * (np.asarray(y, float) - self.at[1])

    def layout(self) -> Layout:
        k = (self.form, self.at, self.turn, self.speed, self.up, self.drive, self.country)
        if self._lay is None or self._lay_key != k:
            self._lay, self._lay_key = Layout(self), k
        self._lay.settle(self)
        return self._lay

    def key(self) -> tuple:
        return tuple(self.settings()) + tuple(getattr(self, k) for k in self.settings())

    def blocks(self, road: R.Road) -> str | None:
        """Why ``road`` cannot stand where it is beside this interchange, in words – or None."""
        lay, P = self.layout(), R._thin(road)
        b, w = lay.box, road.outer
        m = (P[:, 0] > b[0] - w) & (P[:, 0] < b[2] + w) & (P[:, 1] > b[1] - w) & (P[:, 1] < b[3] + w)
        for k, e in enumerate((road.points[0], road.points[-1])):
            if road.joins[k] == self.id:                         # (its own end: the first metres lie beside the port)
                p = lay.ports[int(road.dirs[k][2])]
                away = (P[:, 0] - p.at[0]) * p.out[0] + (P[:, 1] - p.at[1]) * p.out[1]
                near = np.hypot(P[:, 0] - e[0], P[:, 1] - e[1]) < 3.0 * w + 5.0
                m &= ~(near & (away > -0.5))
        P = P[m]
        if len(P) and (lay.field(P[:, 0], P[:, 1], w + 1.0)[0] < road.half + 0.3).any():
            return (f"'{road.id}' runs through '{self.id}': end it on one of the interchange's ends, or move one of them away")
        return None

    def ports(self) -> list:
        return self.layout().ports

    def port_z(self, p: Port) -> float:
        return float(self.plane(p.at[0], p.at[1]))

    # ---- the stamp protocol --------------------------------------------------------------------------------------------
    def bounds(self):
        b, r = self.layout().box, self.reach + 1.0
        return (b[0] - r, b[1] - r, b[2] + r, b[3] + r)

    def areas(self):
        lay, out = self.layout(), []
        for s in lay.strips:
            r = s.wide + D.VERGE + self.reach + 1.0
            out += [(q[0] - r, q[1] - r, q[2] + r, q[3] + r) for _a, _b, q in s.boxes()]
        return out + [j.bounds() for j in getattr(lay, "js", ())]

    def meets(self, rect) -> bool:
        return any(not (rect[2] < a[0] or rect[0] > a[2] or rect[3] < a[1] or rect[1] > a[3]) for a in self.areas())

    def base_changed(self, rect):
        if self.follow and self.meets(rect):
            self._stale = True
        return None

    def shape(self, X, Y, H):
        """The ground, from every strip at once: pavement, verge, banks 1 : 2, the slopes under the bridges' ends."""
        lay = self.layout()
        H = np.array(H, float)
        X, Y = np.broadcast_to(np.asarray(X, float), H.shape), np.broadcast_to(np.asarray(Y, float), H.shape)
        x, y = X.ravel(), Y.ravel()
        if not x.size:
            return H
        P = self.plane(x, y)
        low, high = np.full(x.shape, -np.inf), np.full(x.shape, np.inf)
        near, road = np.full(x.shape, np.inf), np.full(x.shape, np.nan)
        w, wz = np.zeros(x.shape), np.zeros(x.shape)
        for s in lay.ground:
            n, sc, o, a = s.locate(x, y, s.wide + D.VERGE + self.reach)
            if not len(n):
                continue
            past = a > 1e-6
            if past.any():                                       # past a port there is a bank; past a cut the other piece
                a0, b0 = s.span
                open_ = np.where(sc <= a0, s.ends[0], s.ends[1])
                m = ~past | open_
                n, sc, o, a, past = n[m], sc[m], o[m], a[m], past[m]
            d = np.abs(o) - s.edge(sc, o)
            z = s.of("h", sc)
            deck = s.on_deck(sc)
            m = (d <= 0) & ~past & ~deck
            road[n[m]] = z[m]
            for p0, p1, e0, e1 in s.decks:
                m = deck & (sc >= p0) & (sc <= p1)
                if m.any():
                    q0, q1 = sc[m] - p0 if e0 else np.inf, p1 - sc[m] if e1 else np.inf
                    into = np.minimum(q0, q1)
                    ze = np.where(q0 < q1, s.of("h", p0), s.of("h", p1))
                    low[n[m]] = np.maximum(low[n[m]], D.slope_under(ze, into, d[m], ~s.beside(sc[m], o[m])))
                    near[n[m]] = np.minimum(near[n[m]], np.maximum(d[m] - D.VERGE, 0.0))
            m = ~deck
            n, z = n[m], z[m]
            dd = np.sqrt(np.maximum(d[m], 0.0) ** 2 + a[m] ** 2)
            away = np.maximum(dd - D.VERGE, 0.0)
            z = z - R.SHOULDER_FALL * np.minimum(dd, D.VERGE)
            low[n], high[n] = np.maximum(low[n], z - away / D.BANK), np.minimum(high[n], z + away / D.BANK)
            near[n] = np.minimum(near[n], away)
            q = 1.0 / (dd + 1e-6)
            w[n] += q
            wz[n] += q * z
        on = np.isfinite(near)
        if on.any():
            h = H.ravel()
            z = np.minimum(np.maximum(h - P, low), high)
            z = np.where((low > high) & (w > 0), wz / np.maximum(w, 1e-9), z)
            z = np.where(np.isfinite(road), road, z)
            k = T._fall(self.reach, max(self.reach - 4.0, 0.0), np.where(on, near, 1e9))
            H = np.where(on, h + (z + P - h) * k, h).reshape(H.shape)
        for j in getattr(lay, "js", ()):
            H = j.shape(X, Y, H)
        return H

    def _d(self, X, Y, far):
        X, Y = np.broadcast_arrays(np.asarray(X, float), np.asarray(Y, float))
        return X, Y, self.layout().field(X.ravel(), Y.ravel(), far)[0].reshape(X.shape)

    def paint(self, X, Y, W):
        X, Y = np.broadcast_arrays(np.asarray(X, float), np.asarray(Y, float))
        x, y = X.ravel(), Y.ravel()
        carr, side = np.zeros(x.shape), np.zeros(x.shape)
        lay = self.layout()
        for s in lay.strips:
            n, sc, o, a = s.locate(x, y, s.wide + D.VERGE + 0.5)
            d = np.sqrt(np.maximum(np.abs(o) - s.edge(sc, o), 0.0) ** 2 + a * a)
            inner = np.abs(o) - s.edge(sc, o)
            q = np.where(s.on_deck(sc) | (a > 0.0), 0.0, _smooth(-UNDER, -UNDER - 0.5, inner))
            res = np.interp(sc, *s.marks["reserve"]) if "reserve" in s.marks else D.RES
            green = _smooth(res, res - 0.4, np.abs(o)) if s.kind == "dual" else 0.0
            carr[n] = np.maximum(carr[n], q * (1.0 - green))
            side[n] = np.maximum(side[n], np.where(s.on_deck(sc), 0.0, _smooth(D.VERGE + R.EDGE_SOFT, D.VERGE, d)))
        if side.any():
            W = T._give(W, 0, (side * (1.0 - carr)).reshape(X.shape))
            W = T._give(W, 3, carr.reshape(X.shape))
        for j in getattr(lay, "js", ()):
            q = j.paint(X, Y, W)
            W = W if q is None else q
        return W

    def keep(self, X, Y, reach: float = 0.0):
        X, Y, d = self._d(X, Y, D.VERGE + float(np.max(reach)) + 2.0)
        return _smooth(0.5 + reach, 1.5 + reach, d - D.VERGE)

    # ---- drawing ------------------------------------------------------------------------------------------------------
    def surface(self, x, y):
        """The road's own height at points on a pavement (the roundabouts' meshes read it)."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        return self.shape(x, y, self.plane(x, y) + self.up)

    def hides(self, X, Y, margin: float) -> tuple:
        """For a tile's grid: (``cover`` of its points, the cells with four covered corners that are open inside – the thin
        wedge where a slip road leaves the motorway)."""
        each = []
        cov = self.cover(X, Y, margin, each)

        def cells(m):
            return m[:-1, :-1] & m[1:, :-1] & m[:-1, 1:] & m[1:, 1:]
        two = cells(cov)
        for m in each:                                       # (under one and the same road: whole)
            two &= ~cells(m.reshape(cov.shape))
        r, c = np.nonzero(two)
        if len(r):
            f = np.array([1 / 6, 0.5, 5 / 6])
            u, v = [q.ravel() for q in np.meshgrid(f, f)]
            x = X[r, c][:, None] * (1 - u) + X[r, c + 1][:, None] * u
            y = Y[r, c][:, None] * (1 - v) + Y[r + 1, c][:, None] * v
            two[r, c] = ~self.cover(x, y, 0.004).all(1)
        return cov, two

    def cover(self, X, Y, margin: float = 0.0, each: list | None = None):
        """The points under its ribbon, ``margin`` m inside its edge (a bridge does not count: the ground is far below)."""
        X, Y = np.broadcast_arrays(np.asarray(X, float), np.asarray(Y, float))
        x, y = X.ravel(), Y.ravel()
        out = np.zeros(x.shape, bool)
        lay = self.layout()
        for s in lay.strips:
            n, sc, o, a = s.locate(x, y, s.wide + 0.5)
            e = s.edge(sc, o)
            m = (np.abs(o) - e <= np.where(s.beside(sc, o), -max(min(margin, 0.005), 0.004), -margin)) & (a <= 1e-6) & ~s.on_deck(sc)
            out[n[m]] = True
            if each is not None and m.any():
                one = np.zeros(x.shape, bool)
                one[n[m]] = True
                each.append(one)
        for j in getattr(lay, "js", ()):
            g = j._try()
            if g is not None:
                m = np.nonzero((x - g.C[0]) ** 2 + (y - g.C[1]) ** 2 <= (g.core + 1.0) ** 2)[0]
                if len(m):
                    out[m] |= g.cover(x[m], y[m], margin)
        return out.reshape(X.shape)

    def meshes(self) -> tuple:
        """(the ribbon: roads, lines, guard rails, roundabouts; the bridges), as ``roads.mesh`` gives them."""
        lay = self.layout()
        M, B = D.Mesh(), D.Mesh()

        def lift(s):
            return lambda sc, o, P: self.plane(P[:, 0], P[:, 1]) + s.of("h", sc) + R.LIFT

        def top(s):
            return lambda sc, o, P: self.plane(P[:, 0], P[:, 1]) + s.of("h", sc)
        for s in lay.strips:
            s.ribbon(M, lift(s))
        for s in lay.mains + lay.slips:
            self._rails(M, lay, s)
        for s in lay.mains + lay.slips:
            for a, b, *ends in s.decks:
                def beside(P, s=s):
                    d, h = lay.field(P[:, 0], P[:, 1], 1.0, skip=s) if s.kind != "slip" else self._beside(lay, s, P)
                    return (d < 0.3) & (h > 0.5 * self.up)
                D.deck(B, s, a, b, top(s), beside, [(x, y, dx, dy, self.plane(x, y) + h, room) for x, y, dx, dy, h, room
                                                    in s.lows], ends)
        out = [M.arrays()]
        for j in getattr(lay, "js", ()):
            got = J.mesh(j._t, j)
            if got is not None:
                out.append(got)
        return D.merged(out), B.arrays()

    @staticmethod
    def _beside(lay, s, P):
        """``Layout.field`` without the slip road's own two halves."""
        d, h = np.full(len(P), 1.0), np.zeros(len(P))
        for q in lay.strips:
            if q.name == s.name:
                continue
            n, sc, o, a = q.locate(P[:, 0], P[:, 1], q.wide + 1.0)
            e = np.where(a > 0.02, np.hypot(np.maximum(np.abs(o) - q.edge(sc, o), 0.0), a), np.abs(o) - q.edge(sc, o))
            m = e < d[n]
            d[n[m]], h[n[m]] = e[m], q.of("h", sc[m])
        return d, h

    def _rails(self, M: D.Mesh, lay: Layout, s) -> None:
        """Guard rails: in the motorway's middle, and beside every stretch that lies 2 m or more above the plane."""
        a, b = s.span
        q = np.arange(a, b + 1e-6, 4.0)
        lines = []
        if s.kind == "dual":
            res = np.interp(q, *s.marks["reserve"]) if "reserve" in s.marks else np.full(q.shape, D.RES)
            lines.append((np.zeros(q.shape), res > 0.5, True, 1.0))
        for sg, side in ((1.0, "left"), (-1.0, "right")):
            lines.append((sg * (s.of(side, q) + 0.7), (s.of("h", q) > 2.0) & ~s.on_deck(q), False, -sg))
        for o, on, both, face in lines:
            P = s.place(q, o)
            if not both:
                d, h = self._beside(lay, s, P)
                on = on & (d > 0.45)
                for c in lay.rings:
                    on &= np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]) > RR + 24.0
            z = self.plane(P[:, 0], P[:, 1]) + s.of("h", q) - (0.0 if both else R.SHOULDER_FALL * 0.7)
            for i, k in D._runs(on):
                D.rail(M, np.column_stack([P[i:k + 1], z[i:k + 1]]), both, face * s.hand)


# --------------------------------------------------------------------------------------------------------------------
# on a terrain: where it may stand, the roads on its ends, one change with the roads (``roads._change``)
# --------------------------------------------------------------------------------------------------------------------

def interchanges(t: T.Terrain) -> list:
    return [st for st in t.stamps if isinstance(st, Interchange)]


def interchange(t: T.Terrain, iid: str) -> Interchange:
    iv = t.stamp(iid)
    if not isinstance(iv, Interchange):
        raise T.TerrainError(f"There is no interchange '{iid}' on this terrain")
    return iv


def port_for(t: T.Terrain, iv: Interchange, road: R.Road, k: int, strict: bool, follow: bool = False):
    """Where end ``k`` of ``road`` goes on from ``iv``: (point, height, plane, direction + the port's number) – the port it is
    on already (``follow``), else the nearest free one that fits its kind. None (or refused in words, ``strict``) without."""
    ports, had = iv.ports(), road.dirs[k]
    big = road.kind == R.MOTORWAY
    fits = [i for i, p in enumerate(ports) if p.motorway == big]
    if follow and had and int(had[2]) in fits:
        i = int(had[2])
    else:
        taken = {int(r.dirs[q][2]) for r in R.roads(t) for q in (0, 1) if r.joins[q] == iv.id and r.dirs[q]
                 and (r.id, q) != (road.id, k)}
        free = [i for i in fits if i not in taken]
        end = np.array(road.points[0 if k == 0 else -1], float)
        if not free:
            if strict:
                raise T.TerrainError(f"'{iv.id}' has no free end for a motorway here" if big else
                                     f"'{iv.id}' has only motorway ends free: draw a motorway there" if any(
                                         p.motorway for p in ports) and not fits else
                                     f"'{iv.id}' has no free end for this road")
            return None
        far = [float(np.hypot(*(np.array(p.at) - end))) for p in ports]
        i = min(free, key=lambda i: far[i])
        if far[i] > min(far) + 1e-6:                         # the end meant is another one
            j = int(np.argmin(far))
            why = (f"is for {'a motorway' if ports[j].motorway else 'an ordinary road'}" if ports[j].motorway != big
                   else "has a road already")
            if strict:
                raise T.TerrainError(f"This end of '{iv.id}' {why}")
            return None
    p = ports[i]
    sg = 1.0 if k == 0 else -1.0
    z = iv.port_z(p)
    return p.at, z, (*p.at, z, iv.gx, iv.gy, 0.0), (sg * p.out[0], sg * p.out[1], float(i))


def grade_max(s: D.Strip) -> float:
    """The steepest a road of the interchange may lie, of its kind."""
    return GRADE_MAX if s.kind == "slip" else R.KINDS[R.MOTORWAY if s.kind == "dual" else "road"].max_grade


def gentle(iv: Interchange, gx: float, gy: float) -> tuple:
    """The slope (gx, gy) for its plane, or as near to it as every road carries: a road climbs its own way *and* with the
    plane, and the two together stay within what its kind allows. (A flat plane always does.)"""
    N, c = [], []
    for s in iv.layout().mains + iv.layout().slips:
        d = np.diff(s.s)
        up, way, most = np.diff(s.h) / d, np.diff(s.xy, axis=0) / d[:, None], grade_max(s) - 1e-4
        N += [way, -way]
        c += [np.maximum(most - up, 0.0), np.maximum(most + up, 0.0)]
    N, c = np.vstack(N), np.concatenate(c)
    g = np.array([gx, gy], float)
    for _ in range(50):                                      # back over the line of the road that is worst off
        v = N @ g - c
        i = int(np.argmax(v))
        if v[i] <= 0:
            break
        g -= N[i] * v[i] / (N[i] @ N[i])
    a = N @ g
    over = a > c
    if over.any():
        g *= float((c[over] / a[over]).min())
    return (float(gx), float(gy)) if np.array_equal(g, [gx, gy]) else tuple(float(v) for v in np.trunc(g * 1e6) / 1e6)


def fit_plane(t: T.Terrain, iv: Interchange) -> dict:
    """The plane the interchange lies on, from the ground along its roads, and how far its banks must reach."""
    lay = iv.layout()

    def ground(P):
        H = t._bilinear(t.base, P[:, 0], P[:, 1]).astype(np.float64)
        for st in sorted(t.stamps, key=lambda s: s.order):
            if st.order < iv.order and st is not iv:
                H = st.shape(P[:, 0], P[:, 1], H)
        return H
    P, h, far = [], [], []
    for s in lay.mains + lay.slips:
        q = np.arange(s.span[0], s.span[1], 10.0)
        for d in (0.0, 8.0, 16.0, 26.0, 38.0):                   # … and beside them: where the banks meet the ground
            for sg in ((1.0, -1.0) if d else (0.0,)):
                P.append(s.place(q, sg * (s.of("left" if sg > 0 else "right", q) + D.VERGE + d)))
                h.append(s.of("h", q))
                far.append(np.full(len(q), d))
    P, h, far = np.vstack(P), np.concatenate(h), np.concatenate(far)
    x0, y0, x1, y1 = t.rect
    m = (P[:, 0] >= x0) & (P[:, 0] <= x1) & (P[:, 1] >= y0) & (P[:, 1] <= y1)
    if (m & (far == 0)).sum() < 10:
        raise T.TerrainError("The interchange lies outside the ground area")
    P, h, far = P[m], h[m], far[m]
    g = ground(P)
    out = {"z": iv.z, "gx": iv.gx, "gy": iv.gy}
    low = (h < 0.5) & (far == 0)
    if iv.follow and low.sum() > 5:
        A = np.column_stack([np.ones(low.sum()), P[low] - np.array(iv.at)])
        M = A.T @ A
        M[1, 1] += 1e-3 * M[0, 0]
        M[2, 2] += 1e-3 * M[0, 0]
        z, gx, gy = np.linalg.solve(M, A.T @ g[low])
        s = math.hypot(gx, gy)
        if s > TILT:
            gx, gy = gx * TILT / s, gy * TILT / s
        gx, gy = gentle(iv, round(float(gx), 6), round(float(gy), 6))
        z = float((g[low] - A[:, 1] * gx - A[:, 2] * gy).mean())
        out = {"z": round(z, 4), "gx": gx, "gy": gy}
    z = out["z"] + (P - np.array(iv.at)) @ np.array([out["gx"], out["gy"]]) + h
    need = D.BANK * np.abs(z - g)
    out["reach"] = round(float(min(R.REACH_MAX, max(D.BANK * iv.up + 2.0, need[need > far].max(initial=0.0) + 4.0))), 2)
    return out


def _name(t: T.Terrain) -> str:
    n = 1
    while t.stamp(f"Interchange {n}") is not None:
        n += 1
    return f"Interchange {n}"


def under(t: T.Terrain, x: float, y: float, far: float = 0.0):
    """The motorway under a place: (the road, station) or None."""
    for r in R.roads(t):
        if r.kind != R.MOTORWAY:
            continue
        s, o, a, near = r.locate(np.array([float(x)]), np.array([float(y)]), far=r.half + far + 1.0)
        if near[0] and a[0] <= 0 and abs(float(o[0])) <= r.half + far:
            return r, float(s[0])
    return None


def _room(t: T.Terrain, iv: Interchange) -> None:
    b, (x0, y0, x1, y1) = iv.layout().box, t.rect
    if b[0] < x0 - 1e-6 or b[1] < y0 - 1e-6 or b[2] > x1 + 1e-6 or b[3] > y1 + 1e-6:
        raise T.TerrainError(f"The {SHAPES[iv.form].lower()} needs {b[2] - b[0]:.0f} x {b[3] - b[1]:.0f} m of ground here: make "
                             "the ground larger, or put it more in the middle")


def _checks(t: T.Terrain, iv: Interchange) -> None:
    _room(t, iv)
    _apart(t, iv)


def _apart(t: T.Terrain, iv: Interchange, but=None) -> None:
    for r in R.roads(t):
        why = iv.blocks(r) if r is not but else None
        if why:
            raise T.TerrainError(why)
    for o in interchanges(t):
        if o is iv:
            continue
        c, d = iv.layout(), o.layout()
        if c.box[0] < d.box[2] and c.box[2] > d.box[0] and c.box[1] < d.box[3] and c.box[3] > d.box[1]:
            for s in c.mains + c.slips:
                P = s.place(np.arange(*s.span, 5.0), 0.0)
                if (d.field(P[:, 0], P[:, 1], s.wide + 3.0)[0] < s.wide + 2.0).any():
                    raise T.TerrainError(f"'{iv.id}' and '{o.id}' lie on top of each other: move them further apart")


def _cut(t: T.Terrain, iv: Interchange, r: R.Road, s: float) -> list:
    """The motorway ``r`` makes room for ``iv`` put on it at station ``s``: what is left before and after it, as settings with
    the end that goes on from the interchange: [(settings, end)]."""
    ln = r.line()
    west, east = (next(p for p in iv.ports() if p.name == n) for n in ("west", "east"))
    a, b = (abs((p.at[0] - iv.at[0]) * p.out[0] + (p.at[1] - iv.at[1]) * p.out[1]) for p in (west, east))
    tg = ln.at(np.array([s]))[1][0]
    if tg[0] * east.out[0] + tg[1] * east.out[1] < 0:
        a, b, west, east = b, a, east, west
    q = np.linspace(max(s - a, 0.0), min(s + b, ln.length), 40)
    P = ln.at(q)[0] - np.array(iv.at)
    off = np.abs(P[:, 0] * -tg[1] + P[:, 1] * tg[0]).max()
    if off > 0.3:
        raise T.TerrainError(f"'{r.id}' bends here: this interchange needs {a + b:.0f} m of straight motorway")
    for k, z in r.pins:
        if s - a < ln.knot_s[k] < s + b:
            raise T.TerrainError(f"A height of '{r.id}' is pinned where the interchange would lie: let go of it first")
    if any(d[0] < s + b and d[1] > s - a for d in r.decks):
        raise T.TerrainError(f"'{r.id}' is on a bridge where the interchange would lie: put it further away")
    for o in R.roads(t):
        if r.id in o.over and any(abs(float(r.locate(h[None, 0], h[None, 1], far=1e9)[0][0]) - s) < max(a, b)
                                  for h in R._segments_cross(R._thin(o), R._thin(r))):
            raise T.TerrainError(f"'{o.id}' passes over '{r.id}' where the interchange would lie: move or remove '{o.id}' first")
    for end, d in ((0, s - a), (1, ln.length - s - b)):
        if d <= 30.0 and r.joins[end]:
            raise T.TerrainError(f"'{r.joins[end]}' is too near: leave 30 m of motorway between the two")
    base, out = R._settings(r), []
    base.update(nodes=(), decks=(), own=())
    way = 1.0 if east.name == "east" else -1.0
    iv.road, iv.tails = r.id, (*(((west.name, -way * s),) if s - a <= 30.0 else ()),
                               *(((east.name, way * (ln.length - s)),) if s + b >= ln.length - 30.0 else ()))
    ks = ln.knot_s
    if s - a > 30.0:
        keep = [i for i in range(len(r.points)) if ks[i] < s - a - 10.0]
        out.append(({**base, "points": (*(r.points[i] for i in keep), west.at), "joins": (r.joins[0], iv.id),
                     "ends": (r.ends[0], ()), "dirs": (r.dirs[0], ()), "pins": tuple(p for p in r.pins if p[0] in keep)}, 1))
    if s + b < ln.length - 30.0:
        keep = [i for i in range(len(r.points)) if ks[i] > s + b + 10.0]
        out.append(({**base, "points": (east.at, *(r.points[i] for i in keep)), "joins": (iv.id, r.joins[1]),
                     "ends": ((), r.ends[1]), "dirs": ((), r.dirs[1]),
                     "pins": tuple((i - keep[0] + 1, z) for i, z in r.pins if i in keep)}, 0))
    return out


def add(t: T.Terrain, form: str, at, id: str | None = None, **settings) -> Interchange:
    """Put an interchange down with its middle ``at``. On a motorway it takes that road's direction and stands in its line:
    the motorway goes on from its two ends (a second road when it goes on both ways). Refused in words: a shape there is not,
    too little ground, a road in its way, a bend in the motorway."""
    if id is not None and t.stamp(id) is not None:
        raise T.TerrainError(f"There is already a '{id}' on this terrain")
    iv, on = planned(t, form, at, id, **settings)
    _room(t, iv)
    with R._change(t):
        parts = []
        if on is not None:
            parts = _cut(t, iv, *on)
            t.stamps.remove(on[0])
            for n, (s, _end) in enumerate(parts):
                if n:
                    m = 2
                    while t.stamp(f"{on[0].id} ({m})") is not None:
                        m += 1
                    s["id"] = f"{on[0].id} ({m})"
            above = [(o, R._thin(o)) for o in R.roads(t) if on[0].id in o.over]
            for o, _P in above:
                o.over = tuple(v for v in o.over if v != on[0].id)
        for k, v in fit_plane(t, iv).items():
            setattr(iv, k, v)
        t.stamps.append(iv)
        for s, _end in parts:                                # a bridge over the old road stands over the part it crosses
            new = R.Road(**s)
            for o, P in above:
                if len(R._segments_cross(P, R._thin(new))):
                    o.over = (*o.over, new.id)
            R._commit(t, None, R._settings(new), refit=True, obj=new)
        _checks(t, iv)
        J.settle(t)
    return iv


def planned(t: T.Terrain, form: str, at, id: str | None = None, **settings) -> tuple:
    """What ``add`` would put down: (the interchange, the (motorway, station) it stands on or None). Refused as ``add``
    refuses it, but for the ground it needs (``Layout.box``), so that one can make room first."""
    iv = Interchange(form=form, at=R._xy(at), id=id or _name(t))
    cid = J.country_of(t)
    if cid:
        iv.country, iv.drive = cid, L.COUNTRIES[cid].drive
    _set(iv, settings)
    T._checked(iv)
    on = under(t, *iv.at)
    if on is not None:
        r, s = on
        c, tg, _k = r.line().at(np.array([s]))
        iv.at = (float(c[0, 0]), float(c[0, 1]))
        a = math.degrees(math.atan2(tg[0, 1], tg[0, 0]))
        iv.turn = (a if math.cos(math.radians(a - iv.turn)) >= 0 else a + 180.0) % 360.0
        iv.drive, iv.country = r.drive, r.country or iv.country
        _cut(t, iv, r, s)
    _apart(t, iv, on[0] if on is not None else None)
    return iv, on


def _set(iv: Interchange, settings: dict) -> None:
    for k, v in settings.items():
        if k in ("gx", "gy", "reach") or k not in iv.settings():
            raise T.TerrainError(f"An interchange has no setting '{k}'")
        setattr(iv, k, v)


def move(t: T.Terrain, iid: str, **settings) -> Interchange:
    """Change an interchange's settings (its middle, direction, shape …): the roads on its ends follow, the ground is worked
    out once. A typed height (``z``) lets go of the ground. All or nothing."""
    iv = interchange(t, iid)
    if "z" in settings:
        settings.setdefault("follow", False)
    if "at" in settings:
        settings["at"] = R._xy(settings["at"])
    with R._change(t):
        ports, side = iv.ports(), iv.drive
        _set(iv, settings)
        if iv.drive != side and iv.form == "trumpet" and "turn" not in settings:
            iv.turn = iv.turn + 180.0                        # (mirrored the other way: its road stays on the side it lies on)
        T._checked(iv)
        had = {p.name: i for i, p in enumerate(ports)}
        if iv.drive != side:                                 # mirrored: a road stays on the end that lies there now
            new = iv.ports()
            best = min(itertools.permutations(range(len(new))), key=lambda o: sum(
                (new[q].motorway != p.motorway) * 1e6 + math.dist(new[q].at, p.at) for q, p in zip(o, ports)))
            had = {new[q].name: i for i, q in enumerate(best)}
        now = {p.name: (i, p.motorway) for i, p in enumerate(iv.ports())}
        for r in R.roads(t):                                 # another shape: a road stays on the same side, or lets go
            for k in (0, 1):
                if r.joins[k] == iid and r.dirs[k]:
                    name = next(n for n, i in had.items() if i == int(r.dirs[k][2]))
                    i, big = now.get(name, (None, None))
                    if i is None or big != (r.kind == R.MOTORWAY):
                        R._unjoin(t, r, [k])
                    elif i != int(r.dirs[k][2]):
                        d = list(r.dirs)
                        d[k] = (*r.dirs[k][:2], float(i))
                        r.dirs = tuple(d)
        for k, v in fit_plane(t, iv).items():
            setattr(iv, k, v)
        R._follow(t, iid)
        _checks(t, iv)
        J.settle(t)
    iv._stale = False
    return iv


def remove(t: T.Terrain, iid: str) -> None:
    """Take an interchange off. A motorway that went on through it is one road again; other roads let go and stay."""
    iv = t.stamp(iid)
    if not isinstance(iv, Interchange):
        return
    with R._change(t):
        ports = iv.ports()
        on = {ports[int(r.dirs[k][2])].name: (r, k) for r in R.roads(t) for k in (0, 1) if r.joins[k] == iid and r.dirs[k]}
        t.stamps.remove(iv)
        through = [on[n] for n in ("west", "east") if n in on]
        for r, k in on.values():
            R._unjoin(t, r, [k])
        if len(through) == 2 and through[0][0] is not through[1][0] and through[0][1] != through[1][1]:
            (a, ka), (b, _kb) = through if through[0][1] == 1 else through[::-1]
            pts = (*a.points[:-1], *b.points[1:])
            if len(pts) >= 2:
                n = len(a.points) - 2
                pins = (*(p for p in a.pins if p[0] <= n), *((i + n, z) for i, z in b.pins if i > 0))
                t.stamps.remove(b)
                for o in R.roads(t):
                    if b.id in o.over:
                        o.over = tuple(dict.fromkeys(a.id if v == b.id else v for v in o.over))
                R.move(t, a.id, points=pts, pins=pins, joins=(a.joins[0], b.joins[1]), ends=(a.ends[0], b.ends[1]),
                       dirs=(a.dirs[0], b.dirs[1]), over=tuple(dict.fromkeys((*a.over, *b.over))), refit=True)
        ends = {n: tuple(float(v) for v in iv.layout().world(u, 0.0)) for n, u in iv.tails if n not in on}      # it ended inside
        if len(through) == 1 and len(ends) == 1:
            r, k = through[0]
            p = next(iter(ends.values()))
            R.move(t, r.id, points=(*r.points[:-1], p) if k else (p, *r.points[1:]), refit=True)
        elif not through and len(ends) == 2 and math.dist(*ends.values()) >= 20.0:
            R._commit(t, None, R._settings(old := R.new(R.MOTORWAY, list(ends.values()), drive=iv.drive, country=iv.country,
                                                        id=iv.road if iv.road and t.stamp(iv.road) is None else _road_name(t))),
                      refit=True, obj=old)
        J.settle(t)


def _road_name(t: T.Terrain) -> str:
    n = 1
    while t.stamp(f"Motorway {n}") is not None:
        n += 1
    return f"Motorway {n}"


def fit_stale(t: T.Terrain) -> list:
    """After a brush stroke: an interchange that follows the ground is laid on it again when that moves it (their names)."""
    out = []
    for iv in interchanges(t):
        if not iv._stale:
            continue
        iv._stale = False
        new = fit_plane(t, iv)
        r = iv.layout().radius
        if abs(new["z"] - iv.z) + r * (abs(new["gx"] - iv.gx) + abs(new["gy"] - iv.gy)) > 0.1 or new["reach"] > iv.reach + 1.0:
            move(t, iv.id)
            out.append(iv.id)
    return out


def over(t: T.Terrain, x: float, y: float) -> Interchange | None:
    """The interchange with a pavement, a verge or a reserve under (x, y)."""
    for iv in interchanges(t):
        b = iv.layout().box
        if b[0] <= x <= b[2] and b[1] <= y <= b[3]:
            if iv.layout().field(np.array([float(x)]), np.array([float(y)]))[0][0] <= 1.0:
                return iv
    return None


def dress(t: T.Terrain, cid: str, ids=None) -> None:
    """A country's side of the road and its roundabouts (``road_junctions.dress``)."""
    drive = L.COUNTRIES[cid].drive if cid else "right"
    for iv in interchanges(t):
        if (ids is None or iv.id in ids) and (iv.country, iv.drive) != (cid, drive):
            turn = (iv.turn + 180.0) % 360.0 if drive != iv.drive and iv.form == "trumpet" else iv.turn
            move(t, iv.id, country=cid, drive=drive, turn=turn)


def port_near(t: T.Terrain, x: float, y: float, far: float = 25.0):
    """(interchange, port number) of the end a click near it means, or None."""
    got = [(math.hypot(p.at[0] - x, p.at[1] - y), iv, i) for iv in interchanges(t) for i, p in enumerate(iv.ports())]
    d, iv, i = min(got, key=lambda g: g[0], default=(math.inf, None, 0))
    return (iv, i) if d <= far else None


def needs(form: str, speed: int = 100, turn: float = 0.0, drive: str = "right") -> tuple:
    """The ground a shape needs round its middle: (x0, y0, x1, y1)."""
    b = Interchange(form=form, speed=speed, turn=turn, drive=drive).layout().box
    return tuple(float(v) for v in b)


def problems(t: T.Terrain, iv: Interchange) -> list:
    """What is wrong with it, in plain words (nothing is refused)."""
    out = []
    if iv.reach >= R.REACH_MAX - 1e-6:
        out.append(f"The ground is too uneven here: a bank would reach further than {R.REACH_MAX:g} m and ends in a steep step – "
                   "level the ground, or move it")
    if t.step > 1.01:
        out.append(f"The ground's detail is {t.step:g} m: banks look coarse, 1 m or finer is better")
    lay = iv.layout()
    P = np.vstack([s.place(np.arange(*s.span, 5.0), 0.0) for s in lay.strips])
    for pd in R._pads(t):
        x0, y0, x1, y1 = pd.rect
        g = pd.margin + pd.slope + D.HALF
        if ((P[:, 0] > x0 - g) & (P[:, 0] < x1 + g) & (P[:, 1] > y0 - g) & (P[:, 1] < y1 + g)).any():
            out.append("It crosses the machine's pad: the pad stays flat, so the road disappears there – move it away")
            break
    return out
