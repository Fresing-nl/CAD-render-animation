"""Motorway interchanges on the terrain (tasks 0629e, 0629f; design in ``tasks/0629-roads.md``). No Blender.

An interchange is one **stamp** of ``core/terrain.py`` (``@T.stamp_kind("interchange")``), put down before the roads (order
29.5). Stored are its choices only: which shape, where, which way, at which angle, for which speed, how many lanes, how large, how
high. What it looks like is worked out (``interchange_layout.Layout``, kept while the choices stay; the shapes:
``interchange_shapes``; the numbers behind them with their sources: ``interchange_rules``):

- **strips** (``road_decks.Strip``): the motorways, the side road, the slip roads – lines of straights, easing-in and round
  pieces (``road_course``), heights over the interchange's own plane (``z``, ``gx``, ``gy``), edges that vary along them.
- **decks**: wherever a bank would lie on a lower road; under a deck's ends the ground slopes 1 : 2 to the road below.
- a side road's **roundabouts** / crossings are ``road_junctions.Junction`` on a small list of their own (``Inner``), never saved.
- **ports**: where roads go on (``Road.joins`` holds the interchange's name, ``Road.dirs`` the direction).
"""

from __future__ import annotations

import dataclasses
import itertools
import math
from collections import OrderedDict
from contextlib import contextmanager
from dataclasses import dataclass

import numpy as np

from . import interchange_rules as Q
from . import roads as R
from . import road_decks as D
from . import road_junctions as J
from . import interchange_marks as marks
from . import interchange_tracks as TR
from . import road_look as L
from . import terrain as T
from .interchange_layout import (AUX, EASE, GRADE, GRADE_MAX, LEVEL, PAST, R_LOOP, RING, RR, SIDE_HALF, SPEEDS, STEP, YR,  # noqa: F401
                                 Inner, Layout, NoRoom, Port, _smooth, laid)
from .interchange_shapes import ABOUT, ALONE, SHAPES, SIDE_ROAD, THREE  # noqa: F401 - the names the app asks for

UNDER = 1.0               # m: the ground's asphalt ends this far inside a ribbon's edge (else the 1 m ground shows teeth beside it)
ORDER = 29.5
TILT = 0.02                            # the plane's steepest slope (less where a road would get too steep: ``gentle``)
LEVELS = {"auto": "As the ground asks", "up": "One road goes up", "down": "One road goes down", "half": "Half up, half down"}
LIFT = {"up": 1.0, "half": 0.5, "down": 0.0}
TOPS = {"second": "The other road", "motorway": "The motorway"}
AXES = (("west", "east"), ("south", "north"))
UP_MIN = 5.9                                     # m from road to road at a bridge at least (a lorry of 4.5 m passes under it)
NEAR = 60.0                            # m: put down this near to a place where two roads cross, it stands on both
_LAID: OrderedDict = OrderedDict()     # the last layouts worked out: a change tried and taken back costs nothing


@T.stamp_kind("interchange")
@dataclass
class Interchange(T.Stamp):
    """A motorway interchange. Every field is a saved choice."""
    form: str = "diamond"            # one of ``SHAPES``
    at: tuple = (0.0, 0.0)
    turn: float = 0.0                # degrees: the motorway's direction, anticlockwise from east
    speed: int = 100                 # km/h: how long its exits and entries are
    angle: float = 90.0              # degrees from the motorway to the other road, anticlockwise
    size: float = 1.0                # its bends: 1 = as large as the rules ask for its speed
    lanes: int = 2                   # each way, on the motorway and on the second one
    lanes2: int = 2
    width2: float = 2 * SIDE_HALF    # m: an ordinary second road
    top: str = "second"              # which road passes over: ``TOPS``
    level: str = "auto"              # which one leaves the ground: ``LEVELS``
    lift: float = 1.0                # … worked out: the upper road's share of the height
    below: str = "road"              # what passes under its bridges: ``interchange_rules.BELOW``
    up: float = 0.0                  # m from road to road at a bridge; 0 = the country's rule
    z: float = 0.0                   # its plane: the motorway's height at the middle and the slope
    gx: float = 0.0
    gy: float = 0.0
    follow: bool = True              # its height follows the ground (off: the user's)
    reach: float = 24.0              # m its banks reach
    drive: str = "right"
    country: str = ""
    road: str = ""                   # the motorway it was put into, and where that ended when it ended inside: (end, m along
    tails: tuple = ()                # its line from the middle) – ``remove`` gives the motorway back
    road2: str = ""                  # … and the road that crossed it there
    inside: tuple = ()               # those two roads' points that lay inside it: (0 / 1, m along it from the middle, m beside it)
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
                           ("gx", "An interchange's slope"), ("gy", "An interchange's slope"), ("angle", "An interchange's angle"),
                           ("size", "An interchange's size"), ("width2", "The other road's width"), ("lift", "A bridge's height"),
                           ("reach", "An interchange's banks")):
            setattr(self, name, R._num(getattr(self, name), what))
        self.turn = self.turn % 360.0
        if isinstance(self.speed, bool) or self.speed not in SPEEDS:
            raise T.TerrainError(f"An interchange is made for {', '.join(str(v) for v in sorted(SPEEDS))} km/h")
        self.speed = int(self.speed)
        for name, words in (("top", TOPS), ("level", LEVELS), ("below", Q.BELOW)):
            if getattr(self, name) not in words:
                raise T.TerrainError(f"An interchange's choice is one of: {', '.join(v.lower() for v in words.values())}")
        for name in ("lanes", "lanes2"):
            v = getattr(self, name)
            if isinstance(v, bool) or v not in (2, 3, 4):
                raise T.TerrainError("A motorway has 2, 3 or 4 lanes each way")
            setattr(self, name, int(v))
        if not 30.0 <= self.angle <= 150.0:
            raise T.TerrainError("The two roads of an interchange cross at 30 to 150 degrees")
        if not 0.5 <= self.size <= 2.5:
            raise T.TerrainError("An interchange is 0.5 to 2.5 times as large as the rules ask")
        if not 5.0 <= self.width2 <= 20.0:
            raise T.TerrainError("The other road is 5 to 20 m wide")
        if not 0.0 <= self.lift <= 1.0:
            raise T.TerrainError("The upper road takes none to all of a bridge's height")
        if self.level != "auto":
            self.lift = LIFT[self.level]
        if self.up and not UP_MIN <= self.up <= Q.UP_MAX:
            raise T.TerrainError(f"A bridge's road lies 5.9 to {Q.UP_MAX:g} m above the road below, or as the country's rule asks")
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
        try:
            self.inside = tuple((int(q), R._num(u, "A point of a road"), R._num(v, "A point of a road")) for q, u, v in self.inside)
        except (TypeError, ValueError):
            raise T.TerrainError("The points inside an interchange are a road, a length and a distance") from None
        if not isinstance(self.road, str) or not isinstance(self.road2, str):
            raise T.TerrainError("An interchange's motorway is a name")

    # ---- the plane ----------------------------------------------------------------------------------------------------
    def plane(self, x, y):
        return self.z + self.gx * (np.asarray(x, float) - self.at[0]) + self.gy * (np.asarray(y, float) - self.at[1])

    @property
    def half2(self) -> float:
        return 0.5 * self.width2

    @property
    def free(self) -> float:
        """m free under its bridges."""
        if not self.up:
            return Q.clear(self.country, self.below)
        big = self.form not in SIDE_ROAD
        half = [D.lanes_edge(self.lanes) + D.HARD, D.lanes_edge(self.lanes2) + D.HARD if big else self.half2]
        half = half[1] if self.top == "motorway" and not big else max(half) if big and self.top == "motorway" else half[0]
        f = self.up - Q.JOINT - 1.2
        for _ in range(20):                                  # (the deck gets thicker with what it spans)
            f = self.up - Q.JOINT - Q.depth(Q.span(half, f, math.sin(math.radians(self.angle))))
        return round(f - Q.RAIL_UP.get(self.below, 0.0), 3)

    @property
    def rise(self) -> float:
        """m from road to road at a bridge."""
        return self.layout().up

    def layout(self) -> Layout:
        k = (self.form, self.at, self.turn, self.speed, self.up, self.drive, self.country, self.angle, self.size, self.lanes,
             self.lanes2, self.width2, self.top, self.lift, self.below)
        if self._lay is None or self._lay_key != k:
            lay = _LAID.pop(k, None)
            if lay is None:
                try:
                    lay = laid(self)
                except NoRoom as why:
                    raise self._no(why) from None
            _LAID[k] = lay
            while len(_LAID) > 20:
                _LAID.popitem(last=False)
            self._lay, self._lay_key = lay, k
        try:
            self._lay.settle(self)
        except NoRoom as why:
            raise self._no(why) from None
        return self._lay

    def _no(self, why) -> T.TerrainError:
        return T.TerrainError(f"The {SHAPES[self.form].lower()} does not fit here: {why} – turn one of them, pick another shape or "
                              "another size")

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
        lay, X_, Y_ = self.layout(), X, Y
        H = np.array(H, float)
        X, Y = np.broadcast_to(np.asarray(X, float), H.shape), np.broadcast_to(np.asarray(Y, float), H.shape)
        x, y = X.ravel(), Y.ravel()
        if not x.size:
            return H
        P = self.plane(x, y)
        low, high = np.full(x.shape, -np.inf), np.full(x.shape, np.inf)
        cap = np.full(x.shape, np.inf)                       # (no ground in a bridge, whatever bank reaches there)
        near, road = np.full(x.shape, np.inf), np.full(x.shape, np.nan)
        w, wz = np.zeros(x.shape), np.zeros(x.shape)
        found = {}
        self._found = X_, Y_, lay, found                     # (``paint`` asks for the same points next)
        for s in lay.ground:
            n, sc, o, a = found[id(s)] = s.locate(x, y, s.wide + D.VERGE + self.reach)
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
                    cap[n[m]] = np.minimum(cap[n[m]], np.where(d[m] < 0.3, z[m] - s.depth, np.inf))
                    low[n[m]] = np.maximum(low[n[m]], D.slope_under(ze, into, d[m], ~s.beside(sc[m], o[m]), s.depth))
                    near[n[m]] = np.minimum(near[n[m]], np.maximum(d[m] - D.VERGE, 0.0))
                    q = 1.0 / (into + np.maximum(d[m] - D.VERGE, 0.0) + 0.05)      # (the slope under its end counts among two banks)
                    q = np.where(np.isfinite(q), q, 0.0)
                    w[n[m]] += q
                    wz[n[m]] += q * (ze - s.depth)
            m = ~deck
            n, z = n[m], z[m]
            dd = np.sqrt(np.maximum(d[m], 0.0) ** 2 + a[m] ** 2)
            away = np.maximum(dd - D.VERGE, 0.0)
            z = z - R.SHOULDER_FALL * np.minimum(dd, D.VERGE)
            low[n], high[n] = np.maximum(low[n], z - away / D.BANK), np.minimum(high[n], z + away / D.BANK)
            near[n] = np.minimum(near[n], away)
            q = 1.0 / (away + 0.05)                          # (no room for two banks: a steep one between the verges)
            w[n] += q
            wz[n] += q * z
        on = np.isfinite(near)
        if on.any():
            h = H.ravel()
            z = np.minimum(np.maximum(h - P, low), high)
            z = np.where((low > high) & (w > 0), wz / np.maximum(w, 1e-9), z)
            z = np.where(np.isfinite(road), road, np.minimum(z, cap))
            k = T._fall(self.reach, max(self.reach - 4.0, 0.0), np.where(on, near, 1e9))
            H = np.where(on, h + (z + P - h) * k, h).reshape(H.shape)
        for j in getattr(lay, "js", ()):
            H = j.shape(X, Y, H)
        return H

    def _d(self, X, Y, far):
        X, Y = np.broadcast_arrays(np.asarray(X, float), np.asarray(Y, float))
        return X, Y, self.layout().field(X.ravel(), Y.ravel(), far)[0].reshape(X.shape)

    def paint(self, X, Y, W):
        lay = self.layout()
        seen = self.__dict__.pop("_found", (None,) * 4)
        found = seen[3] if seen[0] is X and seen[1] is Y and seen[2] is lay else {}
        X, Y = np.broadcast_arrays(np.asarray(X, float), np.asarray(Y, float))
        x, y = X.ravel(), Y.ravel()
        carr, side = np.zeros(x.shape), np.zeros(x.shape)
        for s in lay.strips:
            n, sc, o, a = found.get(id(s)) or s.locate(x, y, s.wide + D.VERGE + 0.5)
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
        return self.shape(x, y, self.plane(x, y) + self._lay.up)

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
            # a slit of a few cm between two roads that part: seen, not hidden – in the cells it only cuts a corner of, too
            E = (self._slits()[:, None] + 0.06 * np.array([(0, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)])).reshape(-1, 2)
            dx, dy = float(X[0, 1] - X[0, 0]), float(Y[1, 0] - Y[0, 0])
            i, k = np.floor((E[:, 1] - Y[0, 0]) / dy).astype(int), np.floor((E[:, 0] - X[0, 0]) / dx).astype(int)
            m = (i >= 0) & (k >= 0) & (i < two.shape[0]) & (k < two.shape[1])
            slit = np.zeros(two.shape, bool)
            slit[i[m], k[m]] = True
            two |= slit & cells(cov)
        return cov, two

    def _slits(self) -> np.ndarray:
        """Points 1 cm outside the roads' edges, where no other road lies (n x 2), near another road only."""
        lay = self.layout()
        if getattr(lay, "slits", None) is None:
            out = [np.zeros((0, 2))]
            for s in lay.strips:
                q = np.arange(s.span[0] + 0.1, s.span[1], 0.2)
                for side, sg in (("left", 1.0), ("right", -1.0)):
                    P = s.place(q, sg * (s.of(side, q) + 0.01))
                    near = np.zeros(len(q), bool)
                    for r in lay.strips:
                        if r is not s:
                            n, sc, o, a = r.locate(P[:, 0], P[:, 1], r.wide + 1.0)
                            near[n[(np.abs(o) - r.edge(sc, o) < 0.6) & (a <= 1e-6)]] = True
                    P = P[near]
                    out.append(P[~self.cover(P[:, 0], P[:, 1])])
            lay.slits = np.vstack(out)
        return lay.slits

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

    def meshes(self, t=None) -> tuple:
        """(the ribbon: roads, lines, guard rails, roundabouts; the bridges), as ``roads.mesh`` gives them; ``t``: the terrain whose railway
        tracks its piers keep clear of."""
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
        marks.draw(self, lay, M)
        for s in TR.with_piers(t, self, lay.mains + lay.slips):
            for a, b, *ends in s.decks:
                def beside(P, at, s=s):
                    return self._beside(lay, s, P, at) < 0.3
                D.deck(B, s, a, b, top(s), beside, [(x, y, dx, dy, self.plane(x, y) + h, room) for x, y, dx, dy, h, room
                                                    in s.lows], ends)
        out = [M.arrays()]
        for j in getattr(lay, "js", ()):
            got = J.mesh(j._t, j)
            if got is not None:
                out.append(got)
        return D.merged(out), B.arrays()

    @staticmethod
    def _beside(lay, s, P, at):
        """m from points at the edge of ``s`` (at its stations ``at``) to the nearest other pavement at the same height (1 at most)."""
        d = np.full(len(P), 1.0)
        z = s.of("h", at)                                    # (never looked up by place: a loop passes one twice)
        for q in lay.strips:
            if q.name == s.name:
                continue
            n, sc, o, a = q.locate(P[:, 0], P[:, 1], q.wide + 1.0)
            e = np.where(a > 0.02, np.hypot(np.maximum(np.abs(o) - q.edge(sc, o), 0.0), a), np.abs(o) - q.edge(sc, o))
            m = (e < d[n]) & (np.abs(q.of("h", sc) - z[n]) < 1.0)
            d[n[m]] = e[m]
        return d

    def _rails(self, M: D.Mesh, lay: Layout, s) -> None:
        """Guard rails: in the motorway's middle, and beside every stretch that lies 2 m or more above the plane."""
        a, b = s.span
        q = np.arange(a, b + 1e-6, 4.0)
        lines = []
        if s.kind == "dual":
            res = np.interp(q, *s.marks["reserve"]) if "reserve" in s.marks else np.full(q.shape, D.RES)
            lines.append((np.zeros(q.shape), res > 0.5, True, 1.0))
        for sg, side in ((1.0, "left"), (-1.0, "right")):
            lines.append((sg * (s.of(side, q) + D.RAIL_AT), (s.of("h", q) > 2.0) & ~s.on_deck(q), False, -sg))
        for o, on, both, face in lines:
            P = s.place(q, o)
            if not both:
                on = on & (self._beside(lay, s, P, q) > 0.45)
                for c in lay.rings:
                    on &= np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]) > lay.rr + 24.0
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
    return GRADE_MAX if s.kind in ("slip", "park") else R.KINDS[R.MOTORWAY if s.kind == "dual" else "road"].max_grade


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


def _ground(t: T.Terrain, iv: Interchange, P) -> np.ndarray:
    """The ground under ``iv`` as it would be without it."""
    H = t._bilinear(t.base, P[:, 0], P[:, 1]).astype(np.float64)
    for st in sorted(t.stamps, key=lambda s: s.order):
        if st.order < iv.order and st is not iv:
            H = st.shape(P[:, 0], P[:, 1], H)
    return H


def fit_lift(t: T.Terrain, iv: Interchange) -> float:
    """The upper road's share of a bridge's height that moves the least earth: all of it, unless a cutting under the lower
    road, or half and half, saves more than a quarter."""
    if iv.level != "auto":
        return LIFT[iv.level]
    if iv.form in ALONE:
        return 1.0
    x = np.arange(-700.0, 701.0, 10.0)                       # (about as far as ``fit_plane`` looks: the two must agree)
    short = 350.0 if iv.form in SIDE_ROAD else 700.0
    wide = (D.lanes_edge(iv.lanes) + D.HARD, iv.half2 if iv.form in SIDE_ROAD else D.lanes_edge(iv.lanes2) + D.HARD)
    P, g, m = [], [], []
    for a, far in ((iv.turn, 700.0), (iv.turn + iv.angle, short)):
        u = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
        p = np.array(iv.at) + x[:, None] * u
        P.append(p)
        m.append((np.abs(x) <= far) & (p[:, 0] >= t.rect[0]) & (p[:, 0] <= t.rect[2]) & (p[:, 1] >= t.rect[1]) & (p[:, 1] <= t.rect[3]))
        g.append(_ground(t, iv, p))
    P, g, m, x2 = np.vstack(P), np.concatenate(g), np.concatenate(m), np.tile(np.abs(x), 2)
    far = m & (x2 > 150.0)
    if far.sum() < 10:
        return 1.0
    A = np.column_stack([np.ones(len(P)), P - np.array(iv.at)])
    c = np.linalg.lstsq(np.vstack([A[far], [[0, 10, 0], [0, 0, 10]]]), np.concatenate([g[far], [0, 0]]), rcond=None)[0]
    if not iv.follow:
        c = np.array([iv.z, iv.gx, iv.gy])
    up, cost = 7.0 if not iv.up else iv.up, {}
    for f in (1.0, 0.5, 0.0):
        lv = (-(1.0 - f) * up, f * up) if iv.top == "second" else (f * up, -(1.0 - f) * up)
        h = np.concatenate([z * _smooth(60.0 + 37.5 * abs(z), 60.0, np.abs(x)) for z in lv])
        d = np.abs(h + A @ c - g)
        w = np.repeat(wide, len(x))
        cost[f] = float((2.0 * w * d + 2.0 * d * d)[m].sum())
    best = min(cost, key=cost.get)
    return best if cost[best] < 0.75 * cost[1.0] else 1.0


def fit_plane(t: T.Terrain, iv: Interchange) -> dict:
    """The plane the interchange lies on, from the ground along its roads, and how far its banks must reach (and which of its
    roads leaves the ground: ``lift`` is set on ``iv``, for the rest hangs on it)."""
    iv.lift = fit_lift(t, iv)
    lay = iv.layout()

    def ground(P):
        return _ground(t, iv, P)
    P, h, far = [], [], []
    for s in lay.mains + lay.slips:
        q = np.arange(s.span[0], s.span[1], 10.0)
        q = q[~s.on_deck(q)]                                     # (a bridge has no banks)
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
    out = {"z": iv.z, "gx": iv.gx, "gy": iv.gy, "lift": iv.lift}
    low = (np.abs(h) < 0.5) & (far == 0)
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
        out.update(z=round(z, 4), gx=gx, gy=gy)
    z = out["z"] + (P - np.array(iv.at)) @ np.array([out["gx"], out["gy"]]) + h
    need = D.BANK * np.abs(z - g)
    out["reach"] = round(float(min(R.REACH_MAX, max(D.BANK * lay.up + 2.0, need[need > far].max(initial=0.0) + 4.0))), 2)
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


def _apart(t: T.Terrain, iv: Interchange, but=()) -> None:
    for r in R.roads(t):
        why = iv.blocks(r) if r.id not in but else None
        if why:
            raise T.TerrainError(why)
    for o in interchanges(t):
        if o is iv or o.id == iv.id:
            continue
        c, d = iv.layout(), o.layout()
        if c.box[0] < d.box[2] and c.box[2] > d.box[0] and c.box[1] < d.box[3] and c.box[3] > d.box[1]:
            for s in c.mains + c.slips:
                P = s.place(np.arange(*s.span, 5.0), 0.0)
                if (d.field(P[:, 0], P[:, 1], s.wide + 3.0)[0] < s.wide + 2.0).any():
                    raise T.TerrainError(f"'{iv.id}' and '{o.id}' lie on top of each other: move them further apart")


def across(t: T.Terrain, x: float, y: float, far: float = NEAR):
    """The place near (x, y) where another road passes over a motorway, or under it: (the motorway, station, the other road,
    station, the place) or None."""
    best = None
    big = [r for r in R.roads(t) if r.kind == R.MOTORWAY]
    for r in big:
        for o in R.roads(t):
            if o is r or not (r.id in o.over or o.id in r.over) or (o in big and o.id < r.id):
                continue
            for p in R._segments_cross(R._thin(o), R._thin(r)):
                d = math.hypot(p[0] - x, p[1] - y)
                if d <= far and (best is None or d < best[0]):
                    at = [float(q.locate(p[None, 0], p[None, 1], far=1e9)[0][0]) for q in (r, o)]
                    best = d, r, at[0], o, at[1], (float(p[0]), float(p[1]))
    return best and best[1:]


def _near(r: R.Road, end: int) -> str:
    return (f"'{r.joins[end]}' is too near: leave 30 m of {'motorway' if r.kind == R.MOTORWAY else 'road'} between the two")


def _inside(iv: Interchange, axis: int) -> tuple:
    """(a point, the way along it, the way to its left) of the interchange's motorway (0) or the road across (1)."""
    lay = iv.layout()
    c, e = (np.array(lay.world(*lay.frame(axis, u, 0.0)[:2])) for u in (0.0, 1.0))
    e = e - c
    return c, e, np.array([-e[1], e[0]])


def _cut(t: T.Terrain, iv: Interchange, r: R.Road, s: float, axis: int = 0, other: str = "") -> list:
    """The road ``r`` makes room for ``iv`` put on it at station ``s`` (``axis`` 0: as its motorway, 1: as the road across; then
    ``other`` = the road the two cross): what is left before and after it, as settings with the end that goes on from the
    interchange: [(settings, end)]."""
    names = AXES[axis]
    ln = r.line()
    west, east = (next(p for p in iv.ports() if p.name == n) for n in names)
    a, b = (abs((p.at[0] - iv.at[0]) * p.out[0] + (p.at[1] - iv.at[1]) * p.out[1]) for p in (west, east))
    tg = ln.at(np.array([s]))[1][0]
    if tg[0] * east.out[0] + tg[1] * east.out[1] < 0:
        a, b, west, east = b, a, east, west
    q = np.linspace(max(s - a, 0.0), min(s + b, ln.length), 40)
    P = ln.at(q)[0] - np.array(iv.at)
    off = np.abs(P[:, 0] * -tg[1] + P[:, 1] * tg[0]).max()
    if off > (0.3 if axis == 0 or r.kind == R.MOTORWAY else 30.0):       # (an ordinary road is laid straight inside it)
        raise T.TerrainError(f"'{r.id}' bends here: this interchange needs {a + b:.0f} m of straight "
                             f"{'motorway' if r.kind == R.MOTORWAY else 'road'}")
    for k, z in r.pins:
        end = {0: 0, len(r.points) - 1: 1}.get(k)
        if end is not None and r.joins[end] and s - a < ln.knot_s[k] < s + b:        # (pinned by what it ends on)
            raise T.TerrainError(_near(r, end))
        if s - a < ln.knot_s[k] < s + b:
            raise T.TerrainError(f"A height of '{r.id}' is pinned where the interchange would lie: let go of it first")
    if any(d[0] < s + b and d[1] > s - a for d in r.decks) and set(r.over) - {other}:
        raise T.TerrainError(f"'{r.id}' is on a bridge where the interchange would lie: put it further away")
    for o in R.roads(t):
        if r.id in o.over and o.id != other and any(abs(float(r.locate(h[None, 0], h[None, 1], far=1e9)[0][0]) - s) < max(a, b)
                                  for h in R._segments_cross(R._thin(o), R._thin(r))):
            raise T.TerrainError(f"'{o.id}' passes over '{r.id}' where the interchange would lie: move or remove '{o.id}' first")
    for end, d in ((0, s - a), (1, ln.length - s - b)):
        if d <= 30.0 and r.joins[end]:
            raise T.TerrainError(_near(r, end))
    gone = [m.id for m in R.roads(t) for k in (0, 1) if m.joins[k] == r.id and
            s - a < float(r.locate(*(np.array([v]) for v in m.points[0 if k == 0 else -1]), far=1e9)[0][0]) < s + b]
    for j in J.junctions(t):
        q, o, _a, near = r.locate(np.array([j.at[0]]), np.array([j.at[1]]), far=r.half)
        if near[0] and abs(float(o[0])) < 1.0 and s - a < float(q[0]) < s + b:
            gone.append(j.id)
    if gone:
        raise T.TerrainError(f"'{gone[0]}' is on '{r.id}' where the interchange would lie: move it away first")
    base, out = R._settings(r), []
    base.update(nodes=(), decks=(), own=(), over=tuple(v for v in r.over if v != other))
    way = 1.0 if east.name == names[1] else -1.0
    setattr(iv, "road2" if axis else "road", r.id)
    iv.tails = (*(v for v in iv.tails if v[0] not in names), *(((west.name, -way * s),) if s - a <= 30.0 else ()),
                               *(((east.name, way * (ln.length - s)),) if s + b >= ln.length - 30.0 else ()))
    ks = ln.knot_s
    c, e, n = _inside(iv, axis)
    left = [i for i in range(len(r.points)) if not (s - a > 30.0 and ks[i] < s - a - 10.0) and
            not (s + b < ln.length - 30.0 and ks[i] > s + b + 10.0) and 0 < i < len(r.points) - 1]
    iv.inside = (*(v for v in iv.inside if v[0] != axis), *sorted(
        (axis, round(float((np.array(r.points[i]) - c) @ e), 6), round(float((np.array(r.points[i]) - c) @ n), 6)) for i in left))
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
        cut = [(r, _cut(t, iv, r, s, q, on[1 - q][0].id if len(on) > 1 else "")) for q, (r, s) in enumerate(on)]
        ids, above, order = {r.id for r, _p in cut}, [], list(t.stamps)
        side = [(m, k, r, float(r.locate(*(np.array([v]) for v in m.points[0 if k == 0 else -1]), far=1e9)[0][0]) > on[q][1])
                for q, (r, _p) in enumerate(cut) for m in R.roads(t) for k in (0, 1) if m.joins[k] == r.id]
        for r, _p in cut:
            t.stamps.remove(r)
        for r, parts in cut:
            for n, (s, _end) in enumerate(parts):
                if n:
                    m = 2
                    while t.stamp(f"{r.id} ({m})") is not None:
                        m += 1
                    s["id"] = f"{r.id} ({m})"
        for m, k, r, after in side:                          # a side road stays on the piece it is on
            parts = next(p for v, p in cut if v is r)
            if after and len(parts) > 1:
                m.joins = tuple(parts[-1][0]["id"] if q == k else v for q, v in enumerate(m.joins))
        for o in R.roads(t):
            if ids & set(o.over):
                above.append((o, R._thin(o)))
                o.over = tuple(v for v in o.over if v not in ids)
        for k, v in fit_plane(t, iv).items():
            setattr(iv, k, v)
        t.stamps.append(iv)
        made: dict = {}
        with _wait(t):
            for r, s in ((r, p[0]) for r, parts in cut for p in parts):  # a bridge over the old road stands over the part it crosses
                new = R.Road(**s)
                for o, P in above:
                    if len(R._segments_cross(P, R._thin(new))):
                        o.over = (*o.over, new.id)
                R._commit(t, None, R._settings(new), refit=True, obj=new)
                made.setdefault(r.id, []).append(new)
        if cut:                                              # in the order they had: where two banks meet it counts
            first = min(i for i, st in enumerate(order) if any(st is r for r, _p in cut))
            t.stamps[:] = [q for i, st in enumerate(order) for q in (*((iv,) if i == first else ()),
                                                                     *(made.get(st.id, ()) if st.id in ids else (st,)))]
        _checks(t, iv)
        J.settle(t)
    return iv


@contextmanager
def _wait(t: T.Terrain):
    """Inside: the junctions are not looked at – a road they lie on is in pieces, and more of it follows."""
    was, t._road_wait = getattr(t, "_road_wait", False), True
    try:
        yield
    finally:
        t._road_wait = was


def planned(t: T.Terrain, form: str, at, id: str | None = None, **settings) -> tuple:
    """What ``add`` would put down: (the interchange, the roads it stands on [(road, station)]: none, a motorway, or a motorway and
    the road that crosses it there – then it takes their angle, their widths and which of them is on top). Refused as ``add``
    refuses it, but for the ground it needs (``Layout.box``), so that one can make room first."""
    iv = Interchange(form=form, at=R._xy(at), id=id or _name(t))
    cid = J.country_of(t)
    if cid:
        iv.country, iv.drive = cid, L.COUNTRIES[cid].drive
    _set(iv, settings)
    T._checked(iv)
    both, on = (across(t, *iv.at) if form not in (*THREE, *ALONE) else None), []
    if both is not None:
        r, s, o, so, p = both
        if (o.kind == R.MOTORWAY) != (form not in SIDE_ROAD):
            four = [SHAPES[k].lower() for k in SHAPES if k not in (*THREE, *ALONE) and (k in SIDE_ROAD) == (o.kind != R.MOTORWAY)]
            raise T.TerrainError(f"'{o.id}' crosses '{r.id}' here: "
                                 f"{'two motorways' if o.kind == R.MOTORWAY else 'a motorway and an ordinary road'} take one of: "
                                 + ", ".join(four))
        iv.at, on = p, [(r, s), (o, so)]
    else:
        one = under(t, *iv.at)
        if one is not None:
            on = [one]
            iv.at = tuple(float(v) for v in one[0].line().at(np.array([one[1]]))[0][0])
    if on:
        r, s = on[0]
        tg = r.line().at(np.array([s]))[1][0]
        a = math.degrees(math.atan2(tg[1], tg[0]))
        iv.turn = (a if math.cos(math.radians(a - iv.turn)) >= 0 else a + 180.0) % 360.0
        iv.drive, iv.country, iv.lanes = r.drive, r.country or iv.country, D.lanes_of(r)
        if both is not None:
            t2 = o.line().at(np.array([so]))[1][0]
            iv.angle = (math.degrees(math.atan2(t2[1], t2[0])) - iv.turn) % 180.0
            iv.top = "second" if r.id in o.over else "motorway"
            if o.kind == R.MOTORWAY:
                iv.lanes2 = D.lanes_of(o)
            else:
                iv.width2 = float(o.width)
            if not 30.0 <= iv.angle <= 150.0:
                raise T.TerrainError(f"'{o.id}' and '{r.id}' cross at {min(iv.angle, 180.0 - iv.angle):.0f} degrees: an interchange "
                                     "needs 30 or more")
            iv.angle = round(iv.angle, 6)
        T._checked(iv)
        for q, (v, w) in enumerate(on):
            _cut(t, iv, v, w, q, on[1 - q][0].id if len(on) > 1 else "")
    _apart(t, iv, {v.id for v, _s in on})
    return iv, on


def fits(t: T.Terrain, at, speed: int = 100, turn: float = 0.0, **more) -> list:
    """What can stand at a place, smallest first: [{form, long, wide (m), height (m from its lowest road to its highest),
    bridge (m of it), why (None, or why not)}]; what cannot, last. A shape for other roads than cross here is left out."""
    out = []
    both = across(t, *at)
    for form in SHAPES:
        if both is not None and form not in (*THREE, *ALONE) and (form in SIDE_ROAD) == (both[2].kind == R.MOTORWAY):
            continue
        if both is not None and form in (*THREE, *ALONE):
            continue
        d = {"form": form, "long": 0.0, "wide": 0.0, "height": 0.0, "bridge": 0.0, "why": None}
        try:
            iv, _on = planned(t, form, at, speed=speed, turn=turn, **more)
            d.update(_numbers(iv))
        except T.TerrainError as why:
            d["why"] = str(why)
        out.append(d)
    return sorted(out, key=lambda d: (d["why"] is not None, d["long"] * d["wide"]))


def trial(iv: Interchange, **settings) -> Interchange:
    """A copy with other settings, checked, standing on no terrain."""
    d = {f.name: getattr(iv, f.name) for f in dataclasses.fields(iv)}
    new = Interchange(**{**d, **settings})
    T._checked(new)
    return new


def _numbers(iv: Interchange) -> dict:
    lay = iv.layout()
    P = np.vstack([s.xy for s in lay.mains + lay.slips]) - lay.C
    return {"long": float(np.ptp(P @ lay.e)), "wide": float(np.ptp(P @ lay.n)) + 2 * lay.half[0] * (iv.form in ALONE),
            "height": lay.tall(), "bridge": lay.bridge()}


def fits_instead(t: T.Terrain, iv: Interchange) -> list:
    """What can stand where ``iv`` stands, as ``fits``: with its speed, angle, lanes and size, clear of everything but the roads
    on its own ends."""
    mine = {r.id for q in (0, 1) for r, _k in _on(t, iv, q)}
    two = any(r.kind == R.MOTORWAY for r, _k in _on(t, iv, 1))
    side = any(r.kind != R.MOTORWAY for r, _k in _on(t, iv, 1))
    out = []
    for form in SHAPES:
        if (two and form in SIDE_ROAD) or (side and form not in SIDE_ROAD) or ((two or side) and form in ALONE):
            continue
        d = {"form": form, "long": 0.0, "wide": 0.0, "height": 0.0, "bridge": 0.0, "why": None}
        try:
            new = trial(iv, form=form)
            _apart(t, new, mine)
            d.update(_numbers(new))
        except T.TerrainError as why:
            d["why"] = str(why)
        out.append(d)
    return sorted(out, key=lambda d: (d["why"] is not None, d["long"] * d["wide"]))


def _set(iv: Interchange, settings: dict) -> None:
    for k, v in settings.items():
        if k in ("gx", "gy", "reach", "lift", "road", "road2", "tails") or k not in iv.settings():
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
        ports, side, was = iv.ports(), iv.drive, (iv.lanes, iv.lanes2, iv.width2)
        _set(iv, settings)
        if iv.drive != side and iv.form in THREE and "turn" not in settings:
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
        for q, n in enumerate((iv.lanes, iv.lanes2)):
            if n != was[q]:
                _spread(t, iv, q, n, {(iid, q)})
        if iv.width2 != was[2]:
            for r, _k in _on(t, iv, 1):
                if r.kind != R.MOTORWAY:
                    R._set(r, {"width": iv.width2})
        for k, v in fit_plane(t, iv).items():
            setattr(iv, k, v)
        R._follow(t, iid)
        _checks(t, iv)
        J.settle(t)
    iv._stale = False
    return iv


def _on(t: T.Terrain, iv: Interchange, axis: int) -> list:
    """The roads on its ends west and east (``axis`` 0) or south and north: [(road, its end)]."""
    names = [p.name for p in iv.ports()]
    return [(r, k) for r in R.roads(t) for k in (0, 1)
            if r.joins[k] == iv.id and r.dirs[k] and names[int(r.dirs[k][2])] in AXES[axis]]


def _spread(t: T.Terrain, iv: Interchange, axis: int, n: int, seen: set) -> None:
    """A motorway has as many lanes on both sides of an interchange: ``n`` each way on the roads that go on from it, and on
    the interchanges at their other ends."""
    for r, k in _on(t, iv, axis):
        if r.kind != R.MOTORWAY or r.lanes == 2 * n:
            continue
        R._set(r, {"lanes": 2 * n, "width": D.motorway_width(n)})
        o = t.stamp(r.joins[1 - k])
        if isinstance(o, Interchange):
            q = 0 if o.ports()[int(r.dirs[1 - k][2])].name in AXES[0] else 1
            if (o.id, q) not in seen:
                seen.add((o.id, q))
                setattr(o, "lanes2" if q else "lanes", n)
                T._checked(o)
                _spread(t, o, q, n, seen)
                for a, v in fit_plane(t, o).items():
                    setattr(o, a, v)
                R._follow(t, o.id)
                _checks(t, o)


def lanes(t: T.Terrain, rid: str, n: int) -> None:
    """``n`` lanes each way on the motorway ``rid``, through every interchange it goes on from."""
    r = t.stamp(rid)
    if not isinstance(r, R.Road) or r.kind != R.MOTORWAY:
        raise T.TerrainError(f"'{rid}' is not a motorway")
    if isinstance(n, bool) or n not in (2, 3, 4):
        raise T.TerrainError("A motorway has 2, 3 or 4 lanes each way")
    for k in (0, 1):
        iv = t.stamp(r.joins[k])
        if isinstance(iv, Interchange) and r.dirs[k]:
            move(t, iv.id, **{"lanes2" if iv.ports()[int(r.dirs[k][2])].name in AXES[1] else "lanes": n})
            return
    R.move(t, rid, lanes=2 * n, width=D.motorway_width(n), refit=True)


def remove(t: T.Terrain, iid: str) -> None:
    """Take an interchange off. A motorway that went on through it is one road again; other roads let go and stay."""
    iv = t.stamp(iid)
    if not isinstance(iv, Interchange):
        return
    with R._change(t):
        ports, at = iv.ports(), next(i for i, st in enumerate(t.stamps) if st is iv)
        on = {ports[int(r.dirs[k][2])].name: (r, k) for r in R.roads(t) for k in (0, 1) if r.joins[k] == iid and r.dirs[k]}
        t.stamps.remove(iv)
        with _wait(t):
            for r, k in on.values():
                R._unjoin(t, r, [k])
        ends = {n: tuple(float(v) for v in iv.layout().world(*iv.layout().frame(int(n in AXES[1]), u, 0.0)[:2]))
                for n, u in iv.tails if n not in on}                             # it ended inside
        whole = {}
        with _wait(t):
            for q in (0, 1) if iv.top == "second" else (1, 0):   # (the lower road first: the other one passes over it again)
                n = len(t.stamps)
                whole[q] = _whole(t, iv, [on[n] for n in AXES[q] if n in on], [ends[n] for n in AXES[q] if n in ends],
                                  iv.road2 if q else iv.road, whole.get(1 - q) if iv.road2 else None, _kept(iv, q, on))
                if len(t.stamps) > n:                            # (made again: where it was among the others)
                    t.stamps.insert(at, t.stamps.pop())
                    at += 1
        J.settle(t)


def _kept(iv: Interchange, axis: int, on: dict) -> list:
    """The points of the road along ``axis`` that lay inside, in the order of the road that goes on there."""
    c, e, n = _inside(iv, axis)
    at = {p.name: float((np.array(p.at) - c) @ e) for p in iv.ports()}
    lo, hi = (at.get(v, 0.0) for v in AXES[axis])
    P = [tuple(float(x) for x in c + u * e + v * n) for q, u, v in sorted(iv.inside) if q == axis and lo + 5.0 < u < hi - 5.0]
    first, last = (on.get(v) for v in AXES[axis])            # (it comes in from the first side, unless it was drawn the other way)
    return P[::-1] if (first is not None and first[1] == 0) or (first is None and last is not None and last[1] == 1) else P


def _whole(t: T.Terrain, iv: Interchange, through: list, ends: list, name: str, under_: str | None, kept=()):
    """The road that went on through ``iv`` is one again (``under_`` = the road it passes over there); its name, or None."""
    over_ = (under_,) if under_ else ()
    if len(through) == 2 and through[0][0] is not through[1][0] and through[0][1] != through[1][1]:
        (a, ka), (b, _kb) = through if through[0][1] == 1 else through[::-1]
        pts = (*a.points[:-1], *kept, *b.points[1:])
        if len(pts) >= 2:
            n = len(a.points) - 2 + len(kept)
            pins = (*(p for p in a.pins if p[0] <= len(a.points) - 2), *((i + n, z) for i, z in b.pins if i > 0))
            t.stamps.remove(b)
            for o in R.roads(t):
                if b.id in o.over:
                    o.over = tuple(dict.fromkeys(a.id if v == b.id else v for v in o.over))
                if b.id in o.joins:
                    o.joins = tuple(a.id if v == b.id else v for v in o.joins)
            R.move(t, a.id, points=pts, pins=pins, joins=(a.joins[0], b.joins[1]), ends=(a.ends[0], b.ends[1]),
                   dirs=(a.dirs[0], b.dirs[1]), over=tuple(dict.fromkeys((*a.over, *b.over, *over_))), refit=True)
            return a.id
    if len(through) == 1 and len(ends) == 1:
        r, k = through[0]
        R.move(t, r.id, points=(*r.points[:-1], *kept, ends[0]) if k else (ends[0], *kept, *r.points[1:]), over=(*r.over, *over_), refit=True)
        return r.id
    if not through and len(ends) == 2 and math.dist(*ends) >= 20.0:
        big = name == iv.road or iv.form not in SIDE_ROAD
        n = iv.lanes if name == iv.road else iv.lanes2
        old = R.new(R.MOTORWAY if big else "road", (ends[0], *kept, ends[1]), drive=iv.drive, country=iv.country, over=over_,
                    id=name if name and t.stamp(name) is None else _road_name(t),
                    **({"lanes": 2 * n, "width": D.motorway_width(n)} if big else {"width": iv.width2}))
        R._commit(t, None, R._settings(old), refit=True, obj=old)
        return old.id
    return None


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
        was = iv.lift
        new = fit_plane(t, iv)
        r = iv.layout().radius
        if new["lift"] != was or abs(new["z"] - iv.z) + r * (abs(new["gx"] - iv.gx) + abs(new["gy"] - iv.gy)) > 0.1 or new["reach"] > iv.reach + 1.0:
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
            turn = (iv.turn + 180.0) % 360.0 if drive != iv.drive and iv.form in THREE else iv.turn
            move(t, iv.id, country=cid, drive=drive, turn=turn)


def port_near(t: T.Terrain, x: float, y: float, far: float = 25.0):
    """(interchange, port number) of the end a click near it means, or None."""
    got = [(math.hypot(p.at[0] - x, p.at[1] - y), iv, i) for iv in interchanges(t) for i, p in enumerate(iv.ports())]
    d, iv, i = min(got, key=lambda g: g[0], default=(math.inf, None, 0))
    return (iv, i) if d <= far else None


def needs(form: str, speed: int = 100, turn: float = 0.0, drive: str = "right", **more) -> tuple:
    """The ground a shape needs round its middle: (x0, y0, x1, y1)."""
    b = Interchange(form=form, speed=speed, turn=turn, drive=drive, **more).layout().box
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
    g = max(float(np.abs(np.diff(s.h) / np.diff(s.s) + np.diff(s.xy, axis=0) @ [iv.gx, iv.gy] / np.diff(s.s)).max())
            for s in lay.slips)
    if g > GRADE_MAX + 5e-4:
        out.append(f"A slip road climbs {100 * g:.1f} %: {100 * GRADE_MAX:.0f} % is the most – make it larger")
    if lay.tight() < R_LOOP - 0.5:
        out.append(f"Its tightest bend is {lay.tight():.0f} m: {R_LOOP:g} m is the least on a motorway's slip road – make it larger")
    elif iv.size < 0.995:
        out.append(f"Its bends are {100 * (1 - iv.size):.0f} % tighter than {iv.speed} km/h asks for (size 1)")
    least, over = Q.clear(iv.country, iv.below), " over the rails" if iv.below == "rail" else ""
    if iv.form not in ALONE and lay.free < least - 0.05:
        out.append(f"Only {lay.free:.1f} m is free under its bridges{over}: {least:.1f} m is needed – set the height back to 0")
    out += [w[-1] for w in TR.problems(t, iv)]
    P = np.vstack([s.place(np.arange(*s.span, 5.0), 0.0) for s in lay.strips])
    for pd in R._pads(t):
        x0, y0, x1, y1 = pd.rect
        g = pd.margin + pd.slope + D.HALF
        if ((P[:, 0] > x0 - g) & (P[:, 0] < x1 + g) & (P[:, 1] > y0 - g) & (P[:, 1] < y1 + g)).any():
            out.append("It crosses the machine's pad: the pad stays flat, so the road disappears there – move it away")
            break
    return out
