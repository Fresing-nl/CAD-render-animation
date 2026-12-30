"""Outdoor pieces (task 0860g; hand-over note ``tasks/0860/AREA-API.md``): what stands on a yard's or a harbour's ground
besides buildings, roads and water. No Blender.

- **surface** – asphalt, concrete or gravel inside a drawn outline, on a plane with a fall for the rain (to one side, to
  drain channels, or off a ridge), with an edging or a kerb that is lowered where one drives in;
- **ground pad** – flat ground at any height, turned any way, under a building: banks of 1 : n up or down to the ground;
- **quay** – a quay wall along a line: coping, kerb, bollards, fenders, ladders; the water's bed is dug in front of it, and
  at its ends the ground slopes round the wall;
- **fence** – along a line, up and down slopes, with corners and gates.

Every piece is a **stamp** of the terrain (``core/terrain.py``): a few plain settings with an id, saved with the terrain,
moved or taken off without a mark. ``add`` / ``change`` / ``move`` / ``remove`` work out only the tiles a piece touches;
``sync`` gives the shapes (``core/area_shapes.py``) and makes again only those that changed. ``write`` / ``read`` = all
pieces as plain dicts: a generated yard (0860h) and a real place (0863) write the same ones.

Heights: a piece never draws a cliff in the ground but under a quay wall, whose body hides it. Banks are 1 : ``bank``
up to ``REACH_MAX``; a bank cut off there is said by ``problems``. ``shape`` / ``paint`` / ``keep`` use only + - * /
sqrt, floor and clip (the same numbers on any processor – TERRAIN-API §3); angles are turned into unit vectors when a
piece is made. Metres, z up.
"""

from __future__ import annotations

import json
import math
import weakref
from dataclasses import dataclass

import numpy as np

from . import terrain as T
from . import water as _WA
from . import workshop_site as S

SURFACES = S.SURFACES                      # concrete, asphalt, gravel -> the terrain's default slot of that kind
SLABS = S.SLAB_SURFACES                    # drawn as a slab; gravel is paint on the ground
DRAINS = ("side", "channel", "ridge")
EDGES = ("none", "flush", "kerb")
WALLS = ("concrete", "sheet")
FENCES = ("mesh", "palisade")
GATES = ("swing", "slide")

UNDER = 0.01              # m: the ground lies this far under a slab …
UNDER_FALL = 0.75         # … and this share of fall x grid step more where two falls meet (the grid cuts that corner)
RING = 1.5                # grid steps round a slab that stay on its plane: no ground of the next cell comes through
CUT_OFF = 1.0             # m: a bank's last stretch, where it ends in the ground whatever is left
REACH_MAX = 60.0          # m: the furthest a bank may go
FALL = 0.015              # 1.5 %: the rain runs off (usual for yards 1 – 2.5 %; not checked at a source)
FALL_MOST = 0.10
KERB = 0.12               # m: a kerb over its surface (usual 0.10 – 0.15)
KERB_WIDE = 0.15          # m
EDGING_WIDE = 0.10        # m: a flush edging
SEAT = 0.05               # m: the ground behind a quay wall lies 1 … 6 cm under its top: a slab there keeps its own fall
TOP_OVER = 1.0            # m: a quay's top over its water (recommended: 1.0 m over the port's highest water – 0635 SOURCES 9)
BODY_CELLS = 2.9          # grid steps the wall must be thick to hide the ground's step inside it
DEEP = S.DEEP
MOST_POINTS = 2000
MOST_SIZE = 100000.0      # m: a corner further out is a typing slip
SAME = 0.01               # m: two points closer than this are one


class AreaError(T.TerrainError):
    """A request for an outdoor piece that is refused, in a plain sentence."""


# ------------------------------------------------------------------------------------------------------- small helpers

def _points(raw, what: str, least: int, closed: bool) -> tuple:
    """Clean corners: numbers, no point twice in a row, at least ``least``; a closed line without its first point again."""
    try:
        pts = [(float(p[0]), float(p[1])) for p in raw if len(p) == 2 or _fail()]
    except (TypeError, ValueError, IndexError, KeyError):
        raise AreaError(f"{what} needs corners of two numbers each") from None
    if len(pts) > MOST_POINTS:
        raise AreaError(f"{what} has more than {MOST_POINTS} corners")
    out = []
    for p in pts:
        if not (math.isfinite(p[0]) and math.isfinite(p[1]) and max(abs(p[0]), abs(p[1])) <= MOST_SIZE):
            raise AreaError(f"{what} has a corner that is not a place on the ground")
        if not out or _far(p, out[-1]):
            out.append(p)
    while closed and len(out) > 1 and not _far(out[0], out[-1]):
        out.pop()
    if len(out) < least:
        raise AreaError(f"{what} needs at least {least} corners")
    return tuple(out)


def _fail():
    raise ValueError


def _far(p, q) -> bool:
    return (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > SAME * SAME


def _outline(raw, what: str) -> tuple:
    """A closed outline, counter-clockwise; one that crosses itself or has no area is refused."""
    pts = _points(raw, what, 3, True)
    if _WA._self_crossing(np.array(pts)):
        raise AreaError(f"{what}'s outline crosses itself")
    a = S._area(pts)
    if abs(a) < 0.25:
        raise AreaError(f"{what}'s outline is too thin")
    return pts if a > 0 else pts[::-1]


def _num(v, what: str, lo: float, hi: float) -> float:
    if isinstance(v, bool):
        raise AreaError(f"{what} must be a number")
    f = T._number(v, what)
    if not lo <= f <= hi:
        raise AreaError(f"{what} goes from {lo:g} to {hi:g}")
    return f


def _choice(v, what: str, allowed) -> str:
    if v not in allowed:
        raise AreaError(f"{what} is one of {', '.join(allowed)}")
    return v


def _slot(v, what: str) -> int:
    if isinstance(v, bool) or not isinstance(v, (int, np.integer)) or not -1 <= v < T.SLOTS:
        raise AreaError(f"{what}'s ground slot goes from 0 to {T.SLOTS - 1}, or -1 for no paint")
    return int(v)


def _plane(v, what: str) -> tuple:
    try:
        c, gx, gy = v
    except (TypeError, ValueError):
        raise AreaError(f"{what}'s plane is three numbers (height, slope along x, slope along y)") from None
    c = _num(c, f"{what}'s height", -T.HEIGHT_MAX, T.HEIGHT_MAX)
    return (c, _num(gx, f"{what}'s slope", -0.5, 0.5), _num(gy, f"{what}'s slope", -0.5, 0.5))


def unit(degrees: float) -> tuple:
    """A direction (degrees from +x, counter-clockwise) as the unit vector the pieces store."""
    a = math.radians(_num(degrees, "A direction", -1e6, 1e6))
    return (round(math.cos(a), 12), round(math.sin(a), 12))


def rectangle(at, length: float, width: float, turn: float = 0.0) -> tuple:
    """The four corners of a rectangle round ``at``, its length along ``turn`` degrees – an outline at any angle."""
    c, s = unit(turn)
    a, b = _num(length, "The length", 0.01, MOST_SIZE) / 2, _num(width, "The width", 0.01, MOST_SIZE) / 2
    x, y = at
    return tuple((round(x + u * c - v * s, 6), round(y + u * s + v * c, 6)) for u, v in ((-a, -b), (a, -b), (a, b), (-a, b)))


def hull(points) -> tuple:
    """The outline round points (their convex hull, counter-clockwise)."""
    pts = sorted({(float(x), float(y)) for x, y in points})
    if len(pts) < 3:
        raise AreaError("An outline needs at least 3 corners")

    def half(seq):
        out = []
        for p in seq:
            while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                    - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return tuple(half(pts) + half(pts[::-1]))


def along(points, closed: bool = False) -> list:
    """Metres along a line at each of its points (a closed one: + its whole length at the end)."""
    p = list(points) + ([points[0]] if closed else [])
    out = [0.0]
    for a, b in zip(p[:-1], p[1:]):
        out.append(out[-1] + math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2))
    return out


def nearest(points, x: float, y: float, closed: bool = False) -> float:
    """Metres along a line of its point nearest to (x, y) – where to put a gate, or a gap in a kerb."""
    _d, s, _n = _WA._seg_dist(np.array([float(x)]), np.array([float(y)]), np.array(points, float), closed)
    return float(s[0])


def _held(H, lo, hi, D, reach: float):
    """The ground between ``lo`` and ``hi`` where it is not already; beyond ``reach`` (measured by ``D``) the user's."""
    k = T._fall(reach, max(reach - CUT_OFF, 0.0), D)
    out = np.minimum(np.maximum(H, lo), hi)
    return np.where(out == H, H, H * (1.0 - k) + out * k)


# --------------------------------------------------------------------------------------------------------- the pieces

class Piece(T.Stamp):
    """What the pieces share: they know the terrain's grid step (what the drawn ground can follow) and how far their
    banks go (``reach``: worked out by ``add`` / ``change``, longer by itself when a brush raises the ground beside)."""
    WORDS = "piece"
    keep_near = True
    tight = True
    _cell = T.STEP
    _on = None

    @property
    def limit(self) -> float:
        """The furthest ``reach`` may go."""
        return REACH_MAX

    def on_ground(self, t):
        self._cell = float(t.step)
        self._on = weakref.ref(t)

    def __deepcopy__(self, memo):
        return T.stamp_from_data(self.to_data())

    def _far_from(self, X, Y):
        """How far a point is from the part of the piece that has its own height (what ``reach`` limits)."""
        raise NotImplementedError

    def _need(self, X, Y, H) -> float:
        """The reach these points need, the ground before this piece being ``H``."""
        had, self.reach = self.reach, REACH_MAX
        try:
            moved = np.abs(self.shape(X, Y, H) - H) > 1e-3
        finally:
            self.reach = had
        if not moved.any():
            return CUT_OFF
        return min(float(self._far_from(X, Y)[moved].max()) + CUT_OFF + self._cell, REACH_MAX)

    def base_changed(self, rect):
        t = self._on() if self._on is not None else None
        if t is None or not hasattr(self, "reach") or t.stamp(self.id) is not self:
            return None
        win = t.window(*rect)
        if win is None or self.reach >= self.limit:
            return None
        X, Y = t.grid(win)
        x0, y0, x1, y1 = self.bounds()
        g = self.limit - self.reach
        near = (X >= x0 - g) & (X <= x1 + g) & (Y >= y0 - g) & (Y <= y1 + g)
        if not near.any():
            return None
        X, Y = X[near], Y[near]
        need = self._need(X, Y, _under(t, self, X, Y))
        if need <= self.reach + 1e-6:
            return None
        self.reach = round(need, 3)
        return self.bounds()


def _under(t: T.Terrain, st: Piece, X, Y):
    """The ground at the points as ``st`` finds it: the user's and every stamp applied before it."""
    H = t._bilinear(t.base, X, Y).astype(np.float64)
    if not np.size(X):
        return H
    x0, y0, x1, y1 = float(X.min()), float(Y.min()), float(X.max()), float(Y.max())
    for s in sorted(t.stamps, key=lambda s: s.order):
        if s is st or s.id == st.id:
            break
        if s.order > st.order:
            break
        b = s.bounds()
        if b[2] >= x0 and b[0] <= x1 and b[3] >= y0 and b[1] <= y1:
            H = s.shape(X, Y, H)
    return H


@T.stamp_kind("ground_pad")
@dataclass
class GroundPad(Piece):
    """Flat ground at any height and angle: its outline (``rectangle(at, length, width, turn)`` for one that is turned) on
    the plane c + gx·x + gy·y, level ``margin`` m beyond it, then banks of 1 : ``bank`` to the ground."""
    outline: tuple = ()
    plane: tuple = (0.0, 0.0, 0.0)
    margin: float = 2.0
    bank: float = 2.0
    reach: float = 10.0
    slot: int = 1
    id: str = "ground pad 1"
    order = 60
    WORDS = "pad"

    @property
    def _flat(self) -> float:
        return max(self.margin, RING * self._cell)

    def z(self, X, Y):
        c, gx, gy = self.plane
        return c + gx * X + gy * Y

    def bounds(self):
        return S._bbox([self.outline], self._flat + self.reach)

    def _far_from(self, X, Y):
        return np.maximum(S.poly_dist(X, Y, [self.outline]) - self._flat, 0.0)

    def shape(self, X, Y, H):
        D, z = self._far_from(X, Y), self.z(X, Y)
        return _held(H, z - D / self.bank, z + D / self.bank, D, self.reach)

    def paint(self, X, Y, W):
        if self.slot < 0:
            return None
        d = S.poly_dist(X, Y, [self.outline])
        return T._give(W, self.slot, T.smoothstep(self.margin + 0.5, self.margin, d))

    def keep(self, X, Y, reach: float = 0.0):
        return T.smoothstep(self.margin + reach, self.margin + 1.0 + reach, S.poly_dist(X, Y, [self.outline]))

    def check(self):
        self.outline = _outline(self.outline, "A pad")
        self.plane = _plane(self.plane, "A pad")
        self.margin = _num(self.margin, "A pad's margin", 0.0, 50.0)
        self.bank = _num(self.bank, "A pad's bank", 0.5, 20.0)
        self.reach = _num(self.reach, "A pad's reach", 0.0, REACH_MAX)
        self.slot = _slot(self.slot, "A pad")


@T.stamp_kind("surface")
@dataclass
class Surface(Piece):
    """A paved or gravelled surface inside ``outline``. Its top: the plane, and with ``drain`` "channel" (or "ridge") up
    (down) by ``fall`` per metre away from the nearest channel line: through ``at`` along the unit vector ``axis``, one
    every ``pitch`` m (0 = one only). ``edge``: none, a flush edging, or a kerb ``kerb`` m high; ``gaps`` = ((metres along
    the outline, width), …) where the kerb is lowered."""
    outline: tuple = ()
    surface: str = "concrete"
    plane: tuple = (0.0, 0.0, 0.0)
    drain: str = "side"
    fall: float = FALL
    at: tuple = (0.0, 0.0)
    axis: tuple = (1.0, 0.0)
    pitch: float = 0.0
    edge: str = "none"
    kerb: float = KERB
    gaps: tuple = ()
    bank: float = 3.0
    reach: float = 10.0
    ragged: float = 0.4                    # m: gravel frays out this far where it has no edging
    slot: int | None = None                # None = its surface's own
    id: str = "surface 1"
    order = 65
    WORDS = "surface"

    @property
    def edge_wide(self) -> float:
        return {"none": 0.0, "flush": EDGING_WIDE, "kerb": KERB_WIDE}[self.edge]

    @property
    def _flat(self) -> float:
        return max(RING * self._cell, 0.3) + self.edge_wide

    @property
    def under(self) -> float:
        """How far the ground lies under the top."""
        if self.surface not in SLABS:
            return 0.0
        return UNDER + (self.fall * self._cell * UNDER_FALL if self.drain != "side" else 0.0)

    def across(self, X, Y):
        """Metres across the channels from the first one (+ to the left of ``axis``)."""
        return (Y - self.at[1]) * self.axis[0] - (X - self.at[0]) * self.axis[1]

    def z(self, X, Y):
        """The surface's top (its plane and falls go on beyond the outline)."""
        c, gx, gy = self.plane
        z = c + gx * X + gy * Y
        if self.drain == "side":
            return z
        q = self.across(X, Y)
        if self.pitch > 0:
            q = q - self.pitch * np.floor(q / self.pitch + 0.5)
        q = np.abs(q) * self.fall
        return z + q if self.drain == "channel" else z - q

    def bounds(self):
        return S._bbox([self.outline], self._flat + max(self.reach, 1.3 + self.ragged))

    def _far_from(self, X, Y):
        return np.maximum(S.poly_dist(X, Y, [self.outline]) - self._flat, 0.0)

    def shape(self, X, Y, H):
        D, z = self._far_from(X, Y), self.z(X, Y) - self.under
        return _held(H, z - D / self.bank, z + D / self.bank, D, self.reach)

    def paint(self, X, Y, W):
        slot = SURFACES[self.surface] if self.slot is None else self.slot
        if slot < 0:
            return None
        d = S.poly_dist(X, Y, [self.outline])
        if self.surface in SLABS or self.edge != "none" or self.ragged <= 0:
            return T._give(W, slot, T.smoothstep(0.5, 0.0, d))
        r = 0.15 + self.ragged * (0.5 + 0.5 * T.fbm(X, Y, 1.7, 3, 11))
        return T._give(W, slot, np.where(d <= 0, 1.0, T.smoothstep(1.0, 0.0, d / r)))

    def keep(self, X, Y, reach: float = 0.0):
        e = self.edge_wide + 0.2 + reach
        return T.smoothstep(e, e + 1.0, S.poly_dist(X, Y, [self.outline]))

    def check(self):
        what = "A surface"
        raw = self.outline
        self.outline = _outline(raw, what)
        self.surface = _choice(self.surface, what, SURFACES)
        self.plane = _plane(self.plane, what)
        self.drain = _choice(self.drain, "Where the rain runs", DRAINS)
        self.fall = _num(self.fall, "The fall", 0.0, FALL_MOST)
        self.at = _points([self.at], "The drain channel", 1, False)[0]
        ax, ay = (T._number(v, "The channel's direction") for v in self.axis)
        n = math.sqrt(ax * ax + ay * ay)
        if not 1e-6 < n < 1e6:
            raise AreaError("The channel needs a direction")
        self.axis = (ax, ay) if abs(n - 1.0) < 1e-9 else (ax / n, ay / n)
        self.pitch = _num(self.pitch, "The distance between channels", 0.0, 1000.0)
        if 0 < self.pitch < 2.0:
            raise AreaError("Drain channels lie at least 2 m apart")
        self.edge = _choice(self.edge, "The edge", EDGES)
        self.kerb = _num(self.kerb, "The kerb's height", 0.02, 0.5)
        self.bank = _num(self.bank, "The bank", 0.5, 20.0)
        self.reach = _num(self.reach, "The bank's reach", 0.0, REACH_MAX)
        self.ragged = _num(self.ragged, "The gravel's ragged edge", 0.0, 3.0)
        if self.slot is not None:
            self.slot = _slot(self.slot, what)
        L = along(self.outline, True)[-1]
        gaps = []
        for g in self.gaps:
            s, w = g
            gaps.append((_num(s, "A gap in the kerb", -1e-6, L + 1e-6), _num(w, "A gap's width", 0.3, 100.0)))
        self.gaps = tuple(sorted(gaps))


@T.stamp_kind("quay")
@dataclass
class Quay(Piece):
    """A quay wall along ``points`` (``closed``: a basin or a pier), the water on the ``water`` side ("left" / "right" of
    the way it is drawn). Its top is level at ``top``; in front the bed lies ``depth`` under it for ``berth`` m; ``level`` =
    the water. The first and last (top - bed) x ``bank`` metres of an open line the bed slopes up round the wall's end.
    ``meets`` = the next point of another quay that goes on at its start / its end, () = none: there it keeps its depth, and
    the ground past the corner is the other one's."""
    points: tuple = ()
    closed: bool = False
    water: str = "left"
    top: float = 0.0
    depth: float = 6.0
    level: float = -1.5
    wall: str = "concrete"
    width: float = 1.5
    apron: float = 3.0
    berth: float = 20.0
    bank: float = 2.0
    reach: float = 30.0
    kerb: float = 0.2                      # m high, 0 = none
    bollards: float = 20.0                 # m between them, 0 = none
    fenders: float = 10.0
    ladders: float = 30.0
    slot: int = 4
    bed_slot: int = 2
    meets: tuple = ((), ())
    id: str = "quay 1"
    order = 85
    WORDS = "quay"

    @property
    def limit(self) -> float:
        far = max(self.berth, self._level)
        if self.basin:                     # its whole inside is dug
            x0, y0, x1, y1 = S._bbox([self.points], 0.0)
            far = max(far, min(x1 - x0, y1 - y0) / 2)
        return far + REACH_MAX

    @property
    def basin(self) -> bool:
        """Is the water inside a closed line? Then its bed lies ``depth`` deep from wall to wall."""
        return self.closed and (S._area(self.points) > 0) == (self.water == "left")

    @property
    def _level(self) -> float:
        """Metres of level ground behind the wall's face: ``apron``, and never a bank against the wall's own back."""
        return max(self.apron, self.body + RING * self._cell)

    @property
    def body(self) -> float:
        """How thick the wall is drawn: at least so much that the ground's step stays inside it."""
        return max(self.width, BODY_CELLS * self._cell)

    @property
    def bed(self) -> float:
        return self.top - self.depth

    @property
    def run(self) -> float:
        """Metres the bed needs from an end of the wall to its full depth."""
        return self.depth * self.bank

    def _where(self, X, Y):
        """d = distance to the wall's face, s = metres along it, w = metres on the water's side of it (- on land), e =
        metres past an end (0 beside the wall)."""
        X, Y = np.asarray(X, float), np.asarray(Y, float)
        P = self.points
        segs = list(zip(P[:-1], P[1:])) + ([(P[-1], P[0])] if self.closed else [])
        d = np.full(X.shape, np.inf)
        s, n, e = np.zeros(X.shape), np.zeros(X.shape), np.zeros(X.shape)
        s0 = 0.0
        m0, m1 = (tuple(v) for v in self.meets) if not self.closed else ((), ())
        own, other = len(segs), np.zeros(X.shape, bool)
        segs += ([(m0, P[0])] if m0 else []) + ([(P[-1], m1)] if m1 else [])
        for i, (a, b) in enumerate(segs):
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.sqrt(dx * dx + dy * dy)
            dx, dy = dx / L, dy / L
            v = (X - a[0]) * dx + (Y - a[1]) * dy
            u = np.minimum(np.maximum(v, 0.0), L)
            side = (Y - a[1]) * dx - (X - a[0]) * dy
            q = v - u
            di = np.sqrt(q * q + side * side)
            # at a corner both walls are equally near: the one that sees the point more squarely knows its side
            take = (di < d - 1e-9) | ((di <= d + 1e-9) & (np.abs(side) > np.abs(n)))
            over = np.zeros(X.shape)
            if not self.closed and i == 0 and not m0:
                over = np.maximum(-v, 0.0)
            if not self.closed and i == own - 1 and not m1:
                over = np.maximum(over, v - L)
            other = np.where(take, i >= own, other)
            if i >= own:
                d, n = np.where(take, di, d), np.where(take, side, n)
                continue
            d, s, n, e = (np.where(take, new, old) for new, old in ((di, d), (s0 + u, s), (side, n), (over, e)))
            s0 += L
        sign = np.where(n >= 0, 1.0, -1.0) if self.water == "left" else np.where(n > 0, -1.0, 1.0)
        w = np.where(e > 0, np.abs(n), d) * sign
        if own < len(segs):                                    # nearer to the quay it meets: that one's
            d, w, e = np.where(other, np.inf, d), np.where(other, -np.inf, w), np.where(other, 0.0, e)
        return d, s, w, e, s0

    def _to_end(self, s, L):
        """Metres along the wall to its nearer open end (a closed one has none; one that meets another quay is not open)."""
        m0, m1 = self.meets
        inf = np.full(np.shape(s), np.inf)
        return inf if self.closed else np.minimum(inf if m0 else s, inf if m1 else L - s)

    def front(self, s):
        """The bed's height at the wall's foot, ``s`` metres along it."""
        L = along(self.points, self.closed)[-1]
        return self.bed + np.maximum(self.run - self._to_end(np.asarray(s, float), L), 0.0) / self.bank

    def _limits(self, X, Y):
        d, s, w, e, L = self._where(X, Y)
        n = self.bank
        over = e > 0
        wet = np.where(over, w > 0, w > -self.body / 2)
        end = self._to_end(s, L)
        out = np.maximum(w, 0.0)
        # on land: level behind the wall, then a bank
        dry_d = np.where(over, np.sqrt(e * e + np.maximum(np.abs(w) - self._level, 0.0) ** 2),
                         np.maximum(d - self._level, 0.0))
        lo = self.top - UNDER - SEAT - dry_d / n
        hi = self.top - UNDER + dry_d / n
        # in the water: a stone slope round the wall's end, the berth dug to the bed, its far side a bank
        cone = np.where(over, d, np.sqrt(np.minimum(end, 1e9) ** 2 + out * out))
        a = np.maximum(self.run - end, 0.0) + e
        dug = np.sqrt(a * a + (0.0 if self.basin else np.maximum(out - self.berth, 0.0)) ** 2)
        lo = np.where(wet, self.top - UNDER - SEAT - cone / n, lo)
        hi = np.where(wet, self.bed + dug / n, hi)
        return d, lo, hi, wet, dug

    def bounds(self):
        return S._bbox([self.points], max(self.reach, self.body + 1.0))

    def areas(self):
        r = max(self.reach, self.body + 1.0)
        P = list(self.points) + ([self.points[0]] if self.closed else [])
        return [S._bbox([(a, b)], r) for a, b in zip(P[:-1], P[1:])]

    def _far_from(self, X, Y):
        return self._where(X, Y)[0]

    def shape(self, X, Y, H):
        d, lo, hi, _wet, _dug = self._limits(X, Y)
        return _held(H, lo, hi, d, max(self.reach, self.body + CUT_OFF))

    def paint(self, X, Y, W):
        d, _lo, _hi, wet, dug = self._limits(X, Y)
        near = d <= max(self.reach, self.body)
        if self.slot >= 0:
            W = T._give(W, self.slot, np.where(wet, 0.0, T.smoothstep(self.apron + 0.5, self.apron, d)))
        if self.bed_slot >= 0:
            W = T._give(W, self.bed_slot, np.where(wet & near, T.smoothstep(self.run, 0.9 * self.run, dug), 0.0))
        return W

    def keep(self, X, Y, reach: float = 0.0):
        d, _lo, _hi, wet, dug = self._limits(X, Y)
        k = T.smoothstep(self.apron + reach, self.apron + 1.0 + reach, d)
        return np.where(wet, np.minimum(k, T.smoothstep(self.run - 0.5, self.run, dug - reach)), k)

    def check(self):
        what = "A quay"
        if not isinstance(self.closed, bool):
            raise AreaError("A quay is closed or not")
        self.points = _points(self.points, what, 3 if self.closed else 2, self.closed)
        if self.closed and _WA._self_crossing(np.array(self.points)) or not self.closed and _line_crosses(self.points):
            raise AreaError("A quay's line crosses itself")
        self.water = _choice(self.water, "The water's side", ("left", "right"))
        self.wall = _choice(self.wall, "A quay's wall", WALLS)
        self.top = _num(self.top, "A quay's top", -T.HEIGHT_MAX, T.HEIGHT_MAX)
        self.depth = _num(self.depth, "A quay's depth", 0.5, 40.0)
        self.level = _num(self.level, "The water's level", -T.HEIGHT_MAX, T.HEIGHT_MAX)
        if self.level >= self.top:
            raise AreaError("The water stands over the quay: its level must be under the quay's top")
        self.width = _num(self.width, "The wall's width", 0.5, 10.0)
        self.apron = _num(self.apron, "The level ground behind the wall", 0.0, 200.0)
        self.berth = _num(self.berth, "The berth's width", 1.0, 500.0)
        self.bank = _num(self.bank, "The bank", 0.5, 20.0)
        self.reach = _num(self.reach, "The bank's reach", 0.0, 1000.0)
        self.kerb = _num(self.kerb, "The quay's kerb", 0.0, 0.5)
        for k, words in (("bollards", "The bollards"), ("fenders", "The fenders"), ("ladders", "The ladders")):
            v = _num(getattr(self, k), f"{words}' distance", 0.0, 1000.0)
            if 0 < v < 2.0:
                raise AreaError(f"{words} stand at least 2 m apart (0 = none)")
            setattr(self, k, v)
        self.slot, self.bed_slot = _slot(self.slot, what), _slot(self.bed_slot, "The bed")
        if len(tuple(self.meets)) != 2 or any(len(tuple(v)) not in (0, 2) for v in self.meets):
            raise AreaError("A quay meets another one at its start and its end, or none")
        self.meets = tuple(tuple(_num(c, "Where it meets another quay", -1e6, 1e6) for c in v) for v in self.meets)

    def _need(self, X, Y, H):
        """A quay's own limit: its berth or its level ground, and a bank of ``REACH_MAX`` from there."""
        far = self.limit
        d, lo, hi, _wet, _dug = self._limits(X, Y)
        moved = (np.abs(np.minimum(np.maximum(H, lo), hi) - H) > 1e-3) & (d < far)
        least = self.body + CUT_OFF + self._cell
        return min(max(float(d[moved].max()) + CUT_OFF + self._cell, least), far) if moved.any() else least

    @property
    def cut_short(self) -> bool:
        return self.reach >= self.limit - 1e-6


@T.stamp_kind("fence")
@dataclass
class Fence(Piece):
    """A fence along ``points``: ``height`` over the ground everywhere, posts at most ``post`` m apart. ``gates`` = ((metres
    along the line of its middle, width, "swing" or "slide", how far open 0 … 1), …). It never changes the ground."""
    points: tuple = ()
    closed: bool = False
    style: str = "mesh"
    height: float = 2.0
    post: float = 2.5
    gates: tuple = ()
    id: str = "fence 1"
    order = 96
    WORDS = "fence"

    def bounds(self):
        return S._bbox([self.points], 0.5)

    def areas(self):
        P = list(self.points) + ([self.points[0]] if self.closed else [])
        return [S._bbox([(a, b)], 0.5) for a, b in zip(P[:-1], P[1:])]

    def keep(self, X, Y, reach: float = 0.0):
        d, _s, _n = _WA._seg_dist(X, Y, np.array(self.points), self.closed, 2.0 + max(reach, 0.0))
        return T.smoothstep(0.2 + reach, 0.5 + reach, d)

    def base_changed(self, rect):
        return None

    def check(self):
        what = "A fence"
        if not isinstance(self.closed, bool):
            raise AreaError("A fence is closed or not")
        self.points = _points(self.points, what, 3 if self.closed else 2, self.closed)
        self.style = _choice(self.style, what, FENCES)
        self.height = _num(self.height, "A fence's height", 0.5, 10.0)
        self.post = _num(self.post, "The distance between posts", 0.5, 20.0)
        at = along(self.points, self.closed)
        gates = []
        for g in self.gates:
            s, w, kind, wide = g
            s, w = _num(s, "A gate's place", 0.0, at[-1]), _num(w, "A gate's width", 0.6, 30.0)
            gates.append((s, w, _choice(kind, "A gate", GATES), _num(wide, "How far a gate is open", 0.0, 1.0)))
            i = min(max(int(np.searchsorted(at, s, side="right")) - 1, 0), len(at) - 2)
            if s - w / 2 < at[i] - 1e-6 or s + w / 2 > at[i + 1] + 1e-6:
                raise AreaError(f"The gate at {s:.1f} m does not fit between two corners of the fence: move it along, or "
                                "make it narrower")
        gates.sort()
        for a, b in zip(gates[:-1], gates[1:]):
            if a[0] + a[1] / 2 > b[0] - b[1] / 2 + 1e-6:
                raise AreaError(f"The gates at {a[0]:.1f} m and {b[0]:.1f} m stand in each other")
        self.gates = tuple(gates)


def _line_crosses(P) -> bool:
    """Does an open line cross itself?"""
    return any(_WA._cross(P[i], P[i + 1], P[j], P[j + 1]) for i in range(len(P) - 1) for j in range(i + 2, len(P) - 1))


KINDS = {c.KIND: c for c in (GroundPad, Surface, Quay, Fence)}


# ----------------------------------------------------------------------------------------- making and changing pieces

def new_id(t: T.Terrain, kind: str) -> str:
    """The next free name: "surface 2" …"""
    if kind not in KINDS:
        raise AreaError(f"There is no outdoor piece '{kind}'")
    word, have, i = kind.replace("_", " "), {s.id for s in t.stamps}, 1
    while f"{word} {i}" in have:
        i += 1
    return f"{word} {i}"


def pieces(t: T.Terrain) -> list:
    """The outdoor pieces of a terrain, in their order."""
    return [s for s in t.stamps if isinstance(s, Piece)]


def _piece(t: T.Terrain, pid: str) -> Piece:
    st = t.stamp(pid)
    if not isinstance(st, Piece):
        raise AreaError(f"There is no outdoor piece '{pid}'")
    return st


def _windows(t: T.Terrain, rects):
    """The points of the terrain in the rectangles, tile by tile, each once."""
    tiles = set()
    for r in rects:
        win = t.window(*r)
        if win is not None:
            tiles |= t._tiles_of(win)
    for k in sorted(tiles):
        yield t.grid(t.tile_window(*k))


def _settle(t: T.Terrain, st: Piece) -> float:
    """How far the piece's banks must go on this ground."""
    st.on_ground(t)
    if not hasattr(st, "reach"):
        return 0.0
    had, need = st.reach, 0.0
    st.reach = st.limit
    try:
        for X, Y in _windows(t, st.areas()):
            need = max(need, st._need(X, Y, _under(t, st, X, Y)))
    finally:
        st.reach = had
    return round(max(need, CUT_OFF), 3)


def add(t: T.Terrain, st: Piece) -> Piece:
    """Put a piece on the terrain; its banks reach as far as this ground needs. Only its tiles are worked out again."""
    if not isinstance(st, Piece):
        raise AreaError("That is not an outdoor piece")
    if t.stamp(st.id) is not None:
        raise AreaError(f"There is already a '{st.id}' on this terrain")
    T._checked(st)
    if hasattr(st, "reach"):
        st.reach = _settle(t, st)
    t.add_stamp(st)
    _neighbours(t, st, st.areas())
    return st


def _neighbours(t: T.Terrain, st: Piece, rects) -> None:
    """The ground under the pieces applied after ``st`` changed in ``rects``: their banks may have to go further."""
    for o in sorted(pieces(t), key=lambda s: s.order):
        if o is st or o.order < st.order or not hasattr(o, "reach"):
            continue
        for r in rects:
            more = o.base_changed(r)
            if more is not None:
                t.refresh_rect(more)


def change(t: T.Terrain, pid: str, **settings) -> Piece:
    """Change a piece's settings: all or none (a refused one keeps the old). Its banks are measured again; only the tiles
    it leaves and the tiles it takes are worked out."""
    st = _piece(t, pid)
    if hasattr(st, "reach") and "reach" not in settings:
        trial = T.stamp_from_data(st.to_data())
        for k, v in settings.items():
            if k not in st.settings():
                raise AreaError(f"A {st.WORDS} has no setting '{k}'" + (" (its id stays)" if k == "id" else ""))
            setattr(trial, k, v)
        T._checked(trial)
        settings = {**settings, "reach": _settle(t, trial)}
    was = st.areas()
    t.move_stamp(pid, **settings)
    _neighbours(t, st, was + st.areas())
    return st


def remove(t: T.Terrain, pid: str) -> None:
    """Take a piece off: the ground under it is the user's again, bit for bit."""
    st = _piece(t, pid)
    was = st.areas()
    t.remove_stamp(pid)
    _neighbours(t, st, was)


def move(t: T.Terrain, pid: str, dx: float, dy: float, turn: float = 0.0, fit: bool = True) -> Piece:
    """Move a piece by (dx, dy) and turn it ``turn`` degrees about its middle. ``fit``: a surface or pad takes the height of
    the ground where it now lies (else it keeps the height it had at its middle)."""
    st = _piece(t, pid)
    line = "outline" if hasattr(st, "outline") else "points"
    P = getattr(st, line)
    mx, my = _middle(P)
    c, s = unit(turn)
    dx, dy = _num(dx, "A move", -MOST_SIZE, MOST_SIZE), _num(dy, "A move", -MOST_SIZE, MOST_SIZE)

    def at(p):
        x, y = p[0] - mx, p[1] - my
        return (round(mx + dx + x * c - y * s, 6), round(my + dy + x * s + y * c, 6))
    new = {line: tuple(at(p) for p in P)}
    if isinstance(st, Surface):
        ax, ay = st.axis
        new.update(at=at(st.at), axis=(ax * c - ay * s, ax * s + ay * c))
    if hasattr(st, "plane"):
        z0, gx, gy = st.plane
        gx1, gy1 = gx * c - gy * s, gx * s + gy * c
        new["plane"] = (z0 + gx * mx + gy * my - gx1 * (mx + dx) - gy1 * (my + dy), gx1, gy1)
    change(t, pid, **new)
    return refit(t, pid) if fit else st


def refit(t: T.Terrain, pid: str) -> Piece:
    """A surface or pad put at the height of the ground under it again, with the slope it has."""
    st = _piece(t, pid)
    if hasattr(st, "plane"):
        c, gx, gy = st.plane
        X, Y = S._samples([st.outline], t.step, 0.0)
        lift = float(np.mean(_under(t, st, X, Y) - st.z(X, Y)))
        change(t, pid, plane=(round(c + lift, 6), gx, gy))
    return st


def _middle(P) -> tuple:
    xs, ys = [p[0] for p in P], [p[1] for p in P]
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)


# ------------------------------------------------------------------------------------------- pieces fitted to the ground

def pad(t: T.Terrain, outline, z: float | None = None, slope: float = 0.0, down: float = 0.0, pid: str | None = None,
        **settings) -> GroundPad:
    """A pad for this outline, not yet on the terrain. ``z``: its height in the middle (None = as much cut as fill);
    ``slope``: a share it falls towards ``down`` degrees."""
    ol = _outline(outline, "A pad")
    ux, uy = unit(down)
    g = _num(slope, "A pad's slope", 0.0, 0.5)
    mx, my = _middle(ol)
    st = GroundPad(outline=ol, plane=(0.0, -g * ux, -g * uy), id=pid or new_id(t, "ground_pad"), **settings)
    st.on_ground(t)
    if z is None:
        X, Y = S._samples([ol], t.step, max(float(st.margin), 0.0))
        z = float(np.mean(_under(t, st, X, Y) - (st.z(X, Y) - st.z(mx, my))))
    z = _num(z, "A pad's height", -T.HEIGHT_MAX, T.HEIGHT_MAX)
    st.plane = (round(z + g * ux * mx + g * uy * my, 6), -g * ux, -g * uy)
    T._checked(st)
    return st


def pad_under(t: T.Terrain, building: S.Building, pid: str | None = None, **settings) -> GroundPad:
    """The pad for one of the workshop's buildings: round all its rooms, at the height its own ground wants, so the
    building's short 4 m slope and its doors' aprons lie on level ground and the banks are the pad's."""
    m = settings.setdefault("margin", building.wall_half + max(S.MARGIN, 2 * t.step) + S.SLOPE)
    pts = [p for poly in building.polys for p in poly]
    for a in S.aprons(building):                           # a lorry door's apron goes further out than the margin
        (ox, oy), (ux, uy), hw = a.origin, a.out, a.half_w
        k = max(a.depth + S.APRON_SKIRT + 0.3 + t.step - m, 0.0)
        pts += [(ox + ux * k - uy * v, oy + uy * k + ux * v) for v in (-hw, hw)]
    return pad(t, hull(pts), z=building.level - S.STEP_DOWN, pid=pid, **settings)


def surface(t: T.Terrain, outline, surface: str = "concrete", drain: str = "side", fall: float = FALL, down=None,
            grade: float = S.YARD_GRADE, at=None, pid: str | None = None, **settings) -> Surface:
    """A surface for this outline on the best plane through the ground under it, not yet on the terrain. The plane follows
    the ground at most ``grade``; draining to one side it falls at least ``fall`` (towards ``down`` degrees when the ground
    is level; None = across its shorter side). ``at`` = (x, y, z): a point its top must meet (a door's apron, a road's end).
    Channels and ridges run along the outline's longer side through its middle unless ``settings`` give ``at_line`` (x, y) /
    ``axis``."""
    ol = _outline(outline, "A surface")
    fall = _num(fall, "The fall", 0.0, FALL_MOST)
    long = _long_side(ol)
    line = settings.pop("at_line", _middle(ol))
    st = Surface(outline=ol, surface=surface, drain=drain, fall=fall, at=tuple(line), axis=settings.pop("axis", long),
                 id=pid or new_id(t, "surface"), **settings)
    T._checked(st)
    st.on_ground(t)
    X, Y = S._samples([ol], t.step, 0.0)
    G = _under(t, st, X, Y)
    mx, my = float(X.mean()), float(Y.mean())
    c, gx, gy = np.linalg.lstsq(np.stack([np.ones_like(X), X - mx, Y - my], 1), G, rcond=None)[0]
    g = math.sqrt(gx * gx + gy * gy)
    grade = _num(grade, "How steep a surface may follow the ground", 0.0, 0.5)
    if g > grade:
        gx, gy, g = gx * grade / g, gy * grade / g, grade
    if drain == "side" and g < fall:
        ux, uy = unit(down) if down is not None else (gx / -g, gy / -g) if g > 0.002 else (long[1], -long[0])
        gx, gy = -ux * fall, -uy * fall
    gx, gy = round(float(gx), 7), round(float(gy), 7)
    st.plane = (0.0, gx, gy)
    c = float(np.mean(G - st.z(X, Y)))
    if at is not None:
        x, y, z = (T._number(v, "The meeting point") for v in at)
        c = z - float(st.z(np.float64(x), np.float64(y)))
    st.plane = (round(c, 6), gx, gy)
    T._checked(st)
    return st


def _long_side(ol) -> tuple:
    """The direction of the smallest rectangle round an outline, along its longer side."""
    h = hull(ol)
    best = None
    for a, b in zip(h, h[1:] + h[:1]):
        L = math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        u = [p[0] * ux + p[1] * uy for p in h]
        v = [p[1] * ux - p[0] * uy for p in h]
        lu, lv = max(u) - min(u), max(v) - min(v)
        if best is None or lu * lv < best[0] - 1e-6:
            best = (lu * lv, (ux, uy) if lu >= lv else (-uy, ux))
    x, y = best[1]
    if x < -1e-9 or abs(x) <= 1e-9 and y < 0:
        x, y = -x, -y
    return (round(x, 12), round(y, 12))


def quay(t: T.Terrain, points, toward, level: float | None = None, top: float | None = None, pid: str | None = None,
         **settings) -> Quay:
    """A quay along ``points`` with the water on the side of ``toward`` (x, y), not yet on the terrain. ``top`` None: the
    ground's height along the line, at least ``TOP_OVER`` over the water; ``level`` None: 1.5 m under the top."""
    closed = bool(settings.get("closed", False))
    P = _points(points, "A quay", 3 if closed else 2, closed)
    if top is None:
        X, Y = np.array(P).T
        n = max(2, int(along(P, closed)[-1] / t.step))
        q = np.linspace(0.0, along(P, closed)[-1], n)
        loop = np.array(P + P[:1]) if closed else np.array(P)
        X, Y = (np.interp(q, along(P, closed), loop[:, k]) for k in (0, 1))
        top = round(float(np.median(t.height(X, Y))), 2)
        if level is not None:
            top = max(top, round(_num(level, "The water's level", -T.HEIGHT_MAX, T.HEIGHT_MAX) + TOP_OVER, 2))
    st = Quay(points=P, top=top, level=top - 1.5 if level is None else level, water="left",
              id=pid or new_id(t, "quay"), **settings)
    T._checked(st)
    st.on_ground(t)
    if float(st._where(np.array([float(toward[0])]), np.array([float(toward[1])]))[2][0]) < 0:
        st.water = "right"
    return st


def berth_point(q: Quay) -> tuple:
    """A point in the water in front of the wall, where it is deepest – the seed of a lake that fills it
    (``water.add_body(t, water.Lake(seed=berth_point(q), level=q.level))``)."""
    at = along(q.points, q.closed)
    P = list(q.points) + ([q.points[0]] if q.closed else [])
    sg = 1.0 if q.water == "left" else -1.0
    best = None
    for i in range(len(P) - 1):
        L = at[i + 1] - at[i]
        ux, uy = (P[i + 1][0] - P[i][0]) / L, (P[i + 1][1] - P[i][1]) / L
        for f in (0.5, 0.25, 0.75):
            for off in (min(q.berth / 2, 5.0), 1.0):
                x, y = P[i][0] + f * L * ux - sg * off * uy, P[i][1] + f * L * uy + sg * off * ux
                _d, _lo, hi, wet, _g = q._limits(np.array([x]), np.array([y]))
                key = (float(hi[0]) if wet[0] else math.inf, abs(at[i] + f * L - at[-1] / 2), -off)
                if best is None or key < best[0]:
                    best = (key, (round(x, 3), round(y, 3)))
    return best[1]


# ------------------------------------------------------------------------------------------------- all of them as data

def read(t: T.Terrain) -> list:
    """The pieces as plain dicts, ready for a file (``kind``, ``id`` and their settings)."""
    return [json.loads(json.dumps(p.to_data(), default=T._plain)) for p in pieces(t)]


def write(t: T.Terrain, data) -> list:
    """Put the pieces of plain dicts on the terrain, all or none: what ``read`` gave, or a list written by rules – any
    setting may be left out (its default), an id too. Each is told by its ``kind``."""
    if not isinstance(data, (list, tuple)):
        raise AreaError("The outdoor pieces are a list")
    new, have = [], {s.id for s in t.stamps}
    for d in data:
        if not isinstance(d, dict) or d.get("kind") not in KINDS:
            raise AreaError(f"There is no outdoor piece '{d.get('kind') if isinstance(d, dict) else d}'")
        d = dict(d)
        if "id" not in d:
            word, i = d["kind"].replace("_", " "), 1
            while f"{word} {i}" in have:
                i += 1
            d["id"] = f"{word} {i}"
        if not isinstance(d["id"], str) or not d["id"] or d["id"] in have:
            raise AreaError(f"Two things on this terrain are called '{d['id']}'")
        have.add(d["id"])
        new.append(T.stamp_from_data(d))
    was = list(t.stamps)
    try:
        for st in sorted(new, key=lambda s: s.order):          # a pad first: what lies on it is measured on it
            if hasattr(st, "reach"):
                st.reach = _settle(t, st)
            t.stamps.append(st)
    except Exception:
        t.stamps[:] = was
        raise
    for st in new:
        st.on_ground(t)
    t.refresh_areas([a for st in new for a in st.areas()])
    return new


# --------------------------------------------------------------------------------------------- what to say about them

@dataclass
class Work:
    cut: float               # m³ dug away
    fill: float              # m³ brought in
    deepest: float           # m: the deepest cut or fill
    words: str               # one line for the page


def work(t: T.Terrain, pid: str) -> Work:
    """How much ground a piece moves (a quay's berth included)."""
    st = _piece(t, pid)
    cut = fill = deepest = 0.0
    x1, y1 = t.rect[2:]
    for X, Y in _windows(t, st.areas()):
        # a tile's last row and column belong to its neighbour, but at the ground's edge
        own = ((X < X.max()) | (X >= x1 - 1e-6)) & ((Y < Y.max()) | (Y >= y1 - 1e-6))
        H = _under(t, st, X, Y)
        dz = (st.shape(X, Y, H) - H)[own]
        cut -= float(dz[dz < 0].sum())
        fill += float(dz[dz > 0].sum())
        deepest = max(deepest, float(np.abs(dz).max()) if dz.size else 0.0)
    cut, fill = cut * t.step ** 2, fill * t.step ** 2
    words = f"{cut:.0f} m³ dug away, {fill:.0f} m³ filled in."
    if deepest > DEEP and not isinstance(st, Quay):
        words += f" Up to {deepest:.1f} m deep: a retaining wall would be needed."
    return Work(cut, fill, deepest, words)


def problems(t: T.Terrain, pid: str) -> list:
    """What is wrong with a piece where it lies, in plain words (nothing is refused)."""
    from . import area_shapes as A
    st = _piece(t, pid)
    out = []
    x0, y0, x1, y1 = t.rect
    P = getattr(st, "outline", None) or st.points
    if not isinstance(st, Quay) and any(not (x0 <= x <= x1 and y0 <= y <= y1) for x, y in P):
        out.append("Part of it lies outside the ground area – grow the area or move it")
    if isinstance(st, Quay):
        if st.cut_short:
            out.append("The ground beside it is too high for its bank: it ends in a steep step there")
        L = along(st.points, st.closed)[-1]
        if not st.closed and L < sum(not v for v in st.meets) * st.run:
            out.append(f"It is too short to reach its depth: the bed needs {st.run:.0f} m from each end, the quay is {L:.0f} m "
                       "long – make it longer, less deep, or its bank steeper")
        if st.level <= st.bed:
            out.append("The water lies under the bed: there is no water in front of the quay")
        if st.level > st.top - TOP_OVER + 1e-6:
            out.append(f"Its top is less than {TOP_OVER:g} m over the water")
        q = [s for s in t.stamps if getattr(s, "KIND", "") == "pad"]
        for m in q:
            d = st._where(*(np.array(v) for v in zip(*_rim(m.rect))))[0]
            if float(d.min()) < m.margin + m.slope:
                out.append("The machine's pad reaches over the quay's edge: the pad wins, so the ground comes through the wall – "
                           "move the quay or the machine")
                break
        if any(b - a < st.body for a, b in zip(along(st.points, st.closed)[:-1], along(st.points, st.closed)[1:])) \
                and _bends(st):
            out.append("A stretch between two sharp corners is shorter than the wall is thick: its back folds over")
    elif hasattr(st, "reach"):
        if st.reach >= REACH_MAX - 1e-6:
            out.append(f"Its bank would reach further than {REACH_MAX:g} m: it ends in a steep step there")
        w = work(t, pid)
        if w.deepest > DEEP:
            out.append(f"It lies up to {w.deepest:.1f} m in or over the ground: a retaining wall would be needed")
    if isinstance(st, Surface):
        c, gx, gy = st.plane
        if st.drain == "side" and math.sqrt(gx * gx + gy * gy) < 0.005:
            out.append("It lies level: rain stays on it – give it a fall")
        for o in pieces(t):
            if isinstance(o, Surface) and o.id != st.id and _overlap(st.outline, o.outline):
                out.append(f"It lies on '{o.id}': only one of the two can have its height")
    if isinstance(st, Fence):
        out += A.fence_problems(t, st)
    return out


def _rim(rect) -> list:
    """Points round a rectangle, 5 a side."""
    x0, y0, x1, y1 = rect
    f = [i / 4 for i in range(5)]
    return [(x0 + a * (x1 - x0), y0 + b * (y1 - y0)) for a in f for b in f if a in (0, 1) or b in (0, 1)]


def _bends(q: Quay) -> bool:
    """Has the line a corner of more than 45 degrees?"""
    P = list(q.points)
    n = len(P)
    for i in range(n) if q.closed else range(1, n - 1):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        ux, uy, vx, vy = b[0] - a[0], b[1] - a[1], c[0] - b[0], c[1] - b[1]
        if ux * vx + uy * vy < 0.7 * math.sqrt((ux * ux + uy * uy) * (vx * vx + vy * vy)):
            return True
    return False


def _overlap(p, q) -> bool:
    """Do two outlines share ground (touching edges do not count)?"""
    def shrunk(poly):
        cx, cy = _middle(poly)
        return [(x + (cx - x) * 1e-3, y + (cy - y) * 1e-3) for x, y in poly]
    a, b = shrunk(p), shrunk(q)
    if any(_WA._cross(a[i - 1], a[i], b[j - 1], b[j]) for i in range(len(a)) for j in range(len(b))):
        return True
    return bool(S._inside(np.array([a[0][0]]), np.array([a[0][1]]), b)[0]
                or S._inside(np.array([b[0][0]]), np.array([b[0][1]]), a)[0])


# --------------------------------------------------------------------------------------------------------- the shapes

@dataclass
class Drawn:
    parts: dict              # piece id -> its mesh (``area_shapes.Mesh``); gravel without an edging and pads have none
    changed: list            # ids whose mesh is new since the last call
    removed: list            # ids that had one and have none now


def sync(t: T.Terrain, cache: dict, detail: str = "full") -> Drawn:
    """Every piece's mesh, made again only for the pieces that changed (a fence also when the ground under it did). ``cache``
    = a dict the caller keeps per terrain. ``detail``: "full" or "simple" (a palisade as one see-through sheet, plain rails)."""
    from . import area_shapes as A
    if detail not in ("full", "simple"):
        raise AreaError("The detail is full or simple")
    parts, changed, new = {}, [], {}
    for st in pieces(t):
        if isinstance(st, GroundPad):
            continue
        key = (json.dumps(st.to_data(), sort_keys=True, default=T._plain), st._cell, detail)
        if isinstance(st, Fence):
            key += (A.ground_key(t, st),)
        had = cache.get(st.id)
        if had is not None and had[0] == key:
            new[st.id] = had
        else:
            new[st.id] = (key, A.mesh(t, st, detail))
            if new[st.id][1] is not None:
                changed.append(st.id)
        if new[st.id][1] is not None:
            parts[st.id] = new[st.id][1]
    removed = [k for k, v in cache.items() if v[1] is not None and k not in parts]
    cache.clear()
    cache.update(new)
    return Drawn(parts, changed, removed)
