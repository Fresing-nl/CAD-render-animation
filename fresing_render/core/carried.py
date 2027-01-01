"""Material in a bed, bucket, hopper, drum or tank, as numbers (task 0898a). NumPy only: no Blender, no graphics card.

It goes in, lies there heaped or level, is carried, runs out as a stream, and lands in the next container or as a heap on
the ground; a bucket takes from the live ground (``core/soil.py``) what its way cuts. **It looks right; it is no calculation
of weight, forces or flow.** The inside of a part: ``core/carried_shape.py``. Hand-over note: ``tasks/0898/MATERIAL-API.md``.

**The books** are kept in firm m3, as in ``soil.py`` (soil before it was dug; what is never dug counts as it lies). What the user
sees is loose: firm x ``Container.loose``. ``World.error()`` = what was lost or won so far: 0 but for rounding.

**In a container** the material is a height per column (``carried_shape.View``) that flows to the next column over whatever stands
between them. One rule for all kinds: gravity pulls along the surface, friction holds it, so sand comes to rest at its
slope and water level. Gravity is seen from the container, with its own push in a bend or when it brakes. When the
part has turned far, the same material is seen from another of its six sides.

**In the air** it is a list of parcels that fall freely. **The same film from the same input:** no clock, no random numbers,
arrays are never changed in place, and ``Film`` works every picture out from the first one.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

import numpy as np

from . import soil
from .carried_shape import HEAP, IN, NoInside, Shape, bed, drum_of, hopper, trough, turned  # noqa: F401 (the callers' names)

G = 9.81
LAYER = 0.35                 # m: so much of the top slides at once (not water)
MOST = 3.0                   # nothing is pulled harder than by a slope of this over its level
FAST = 3.0                   # m/s: no solid kind slides faster
TURN = 0.45                  # so much nearer to "up" another side must lie before the material is seen from there
JUMP = 1.5                   # m in one picture (or the container's own size): it was put somewhere else, not driven
STEPS = 40                   # rounds a picture at most
NOTHING = 1e-9               # m3
SKIN = 0.003                 # m: what is drawn ends so far inside the walls (two faces in one place flicker)


@dataclass(frozen=True)
class Material:
    name: str
    slope: float             # deg: how steep it lies
    starts: float            # deg: how steep it gets before it slides
    swell: float             # it takes this much more room than before it was dug
    settles: float           # share by which it shakes down when carried
    sticks: float            # m that stay on the floor when it runs out
    drag: float              # 1/s: how thick it runs
    lumps: float             # m: size of the lumps it breaks into
    dust: float              # 0 … 1
    liquid: bool = False

    def __post_init__(self):
        q = (self.slope, self.starts, self.swell, self.settles, self.sticks, self.drag, self.lumps, self.dust)
        if not (all(math.isfinite(float(x)) and x >= 0 for x in q) and self.slope < 85 and self.starts < 85
                and 0.1 <= self.swell <= 10 and self.settles < 0.9):
            raise ValueError(f"{self.name}: these numbers make no material")

    @property
    def runs(self):
        """It moves as deep as it is, not only its top."""
        return self.slope < 10

    @property
    def ground(self):
        """The same as a heap on the ground: a ``soil.Soil``."""
        if self.name in soil.SOILS:
            return soil.SOILS[self.name]
        return soil.Soil(self.name, max(self.slope, 1.0), min(self.starts + 4, 88.0), 0.0, self.swell, 0.3,
                         0.6 if self.drag > 2 else 0.9, self.lumps, self.dust)


def _of(name, starts, settles, sticks, drag):
    s = soil.SOILS[name]
    return Material(name, s.slope, starts, s.swell, settles, sticks, drag, s.lumps, s.dust)


KINDS = {m.name: m for m in (                 # in this order: 0 … 12 where a number is kept (the first five as in soil.py)
    _of("Dry sand", 36.0, 0.04, 0.0, 0.6),
    _of("Wet sand", 46.0, 0.05, 0.012, 1.0),
    _of("Clay", 48.0, 0.04, 0.025, 1.5),
    _of("Gravel", 41.0, 0.04, 0.0, 0.6),
    _of("Mud", 7.0, 0.0, 0.015, 3.0),
    Material("Rubble", 40.0, 45.0, 1.30, 0.05, 0.0, 0.8, 0.25, 0.5),
    Material("Grain", 26.0, 28.0, 1.0, 0.03, 0.0, 0.5, 0.0, 0.4),
    Material("Wood chips", 42.0, 47.0, 1.0, 0.08, 0.0, 0.9, 0.04, 0.2),
    Material("Snow", 42.0, 47.0, 1.0, 0.12, 0.010, 1.0, 0.10, 0.1),
    Material("Rubbish", 45.0, 48.0, 1.0, 0.15, 0.0, 1.5, 0.30, 0.1),
    Material("Asphalt", 36.0, 42.0, 1.0, 0.04, 0.004, 1.2, 0.04, 0.0),
    Material("Fresh concrete", 4.0, 5.0, 1.0, 0.0, 0.006, 3.0, 0.0, 0.0),
    Material("Water", 0.0, 0.0, 1.0, 0.0, 0.0, 0.15, 0.0, 0.0, True),
)}


def kind_of(kind) -> Material:
    if isinstance(kind, Material):
        return kind
    if isinstance(kind, (int, np.integer)) and 0 <= kind < len(KINDS):
        return list(KINDS.values())[kind]
    if kind not in KINDS:
        raise ValueError(f"No material is called {kind!r}: " + ", ".join(KINDS))
    return KINDS[kind]


def _number(x, what, low=-math.inf, high=math.inf):
    x = float(x)
    if not (math.isfinite(x) and low <= x <= high):
        raise ValueError(f"{what} is not a number that can be used")
    return x


def _place(M):
    """A 4 x 4 matrix, or None when it is none."""
    if M is None:
        return None
    M = np.array(M, np.float64)
    if M.shape != (4, 4) or not np.isfinite(M).all():
        return None
    return M if np.linalg.norm(M[:3, :3], axis=0).min() > 1e-6 and abs(np.linalg.det(M[:3, :3])) > 1e-9 else None


# ---- containers --------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Gate:
    """How a lid of the shape opens (0 … 1 per picture, ``Frame.gates``). ``opens``: "bottom" = from its lower edge up (a tailgate
    that hangs, a slide pulled up), "top" = from its upper edge down (a side board let down), "side" = all its height at
    once, that share of its width (doors). A lid in the floor always opens by its share. ``always``: a hole, never shut."""
    opens: str = "bottom"
    always: bool = False

    def __post_init__(self):
        if self.opens not in ("bottom", "top", "side"):
            raise ValueError(f"A gate opens from the bottom, the top or the side, not {self.opens!r}")


@dataclass(frozen=True)
class Drum:
    """A drum that turns, blades and all: ``axis`` towards its mouth and a point ``at`` on it, in the part's own axes (the ``Shape``
    is in the drum's: x = the axis from ``at`` on). ``out``: 1 = it empties when it turns right-handed about the axis, -1 = the
    other way. ``per_turn``: share of the drum's room that one turn brings out."""
    axis: tuple = (1.0, 0.0, 0.0)
    at: tuple = (0.0, 0.0, 0.0)
    out: int = 1
    per_turn: float = 0.02


class Container:
    """What carries material. ``kind`` with ``full`` (0 … 1 of what goes in, heaped; water: level) or ``m3`` (loose) = what lies in
    it at the start. ``digs``: the numbers of the tools (``World.ground``) that fill it: a bucket itself, a grab's two shells.
    ``leftovers`` 0 … 1: how much of what sticks stays in it."""

    def __init__(self, shape: Shape, kind="Dry sand", full=0.0, m3=None, gates=None, digs=(), drum=None, leftovers=1.0,
                 name=None):
        self.shape, self.name = shape, name or shape.name
        self.first = kind_of(kind)
        self.full = _number(full, f"{self.name}: how full", 0, 1)
        self.m3 = None if m3 is None else _number(m3, f"{self.name}: how much is in it", 0)
        self.gates = tuple(gates) if gates is not None else tuple(
            Gate(always=drum is not None and i == 0) for i in range(len(shape.lids)))
        if len(self.gates) != len(shape.lids):
            raise ValueError(f"{self.name} has {len(shape.lids)} lids, but {len(self.gates)} gates")
        self.digs = tuple(int(q) for q in digs)
        self.drum = drum
        self.leftovers = _number(leftovers, f"{self.name}: leftovers", 0, 1)
        if drum is not None:
            a = np.asarray(drum.axis, float)
            if a.shape != (3,) or not np.linalg.norm(a) > 1e-9:
                raise ValueError(f"{self.name} needs an axis to turn about")
            if not shape.lids:
                raise ValueError(f"{self.name} needs an opening to turn it out of")
            self._axis = a / np.linalg.norm(a)
            e = np.eye(3)[int(np.argmin(np.abs(self._axis)))]
            self._arm = np.cross(self._axis, e) / np.linalg.norm(np.cross(self._axis, e))
        self._clear()

    def _clear(self):
        self.kind = self.first
        self.side = (2, 1)                  # which view
        V = self.view
        self.M = np.zeros((V.ny, V.nx))     # firm m3 per column that can move …
        self.coats: dict = {}               # … and that sticks, per view
        self.vx = self.vy = None            # m/s between the columns (None: at rest)
        self.loose = self.kind.swell
        self.place = None                   # where it stands (4 x 4): of the shape's axes
        self._before = None                 # … and one picture ago
        self._speed = None                  # m/s (None: not known yet)
        self.push = np.zeros(3)             # m/s2: its own, smoothed
        self._up = None                     # "up" seen from its grid, one picture ago
        self._angle = None
        self.turning = 0.0                  # turns this picture (a drum)
        self.gate = tuple(1.0 if g.always else 0.0 for g in self.gates)
        self._still = False
        self.calm = False                   # by hand (task 0898b): it lies still although a flap is open; what moves or falls in wakes it
        self._shake = 0.0
        self.shown = False                  # hidden: it catches nothing and nothing in it moves

    @property
    def view(self):
        return self.shape.view(*self.side)

    def firm(self):
        """Firm m3 in it, with what sticks."""
        return float(self.M.sum()) + sum(float(c.sum()) for c in self.coats.values())

    @property
    def volume(self):
        """m3 in it, as it lies there."""
        return self.firm() * self.loose

    @property
    def holds(self):
        """m3 that go in: heaped with sides 1 : 2, or as its material lies; water level."""
        return self.shape.volume(min(self.kind.slope, HEAP) if not self.kind.liquid else 0.0)

    def keep(self):
        return (self.kind, self.side, self.M, dict(self.coats), self.vx, self.vy, self.loose, self.place, self._before,
                self._speed, self.push, self._up, self._angle, self.turning, self.gate, self._still, self._shake, self.shown)

    def back(self, s):
        (self.kind, self.side, self.M, coats, self.vx, self.vy, self.loose, self.place, self._before, self._speed,
         self.push, self._up, self._angle, self.turning, self.gate, self._still, self._shake, self.shown) = s
        self.calm = False
        self.coats = dict(coats)

    # ---- where it stands
    def _go(self, M, dt):
        """To its place in this picture. Material goes with it; how it was pushed is felt in ``_flow``."""
        self._before = self.place if self.shown else None
        self.turning, self.shown = 0.0, M is not None
        if M is None:
            return                                                      # hidden: it stays where it was, with all in it
        if self.drum is not None:
            M = self._unturned(M)
        self.place = M
        c = self.shape.middle
        old = self._before
        if old is not None and dt > 0:
            way = (M - old)[:3, :3] @ c + (M - old)[:3, 3]
            if np.linalg.norm(way) > max(JUMP, self.shape.size):
                old = None
        if old is None or dt <= 0:
            self._before, self._speed, self.push = M, None, np.zeros(3)
            return
        v = way / dt
        a = np.zeros(3) if self._speed is None else (v - self._speed) / dt      # (a film may begin at full speed)
        self._shake = min(float(np.linalg.norm(v)) / 3, 1.0) + min(float(np.linalg.norm(a)) / 2, 1.0)
        a = a * min(1.0, 8.0 / max(float(np.linalg.norm(a)), 1e-9))
        self._speed = v
        self.push = self.push + (a - self.push) * min(1.0, dt / 0.15)
        if np.abs(self.push).max() < 1e-4:
            self.push = np.zeros(3)

    def _unturned(self, M):
        """The drum's own place without its turning: x along the axis, z as far up as can be."""
        R = M[:3, :3]
        x = R @ self._axis
        x = x / np.linalg.norm(x)
        z = np.array((0.0, 0.0, 1.0)) - x[2] * x
        if np.linalg.norm(z) < 0.02:                                    # it stands on end
            z = R @ self._arm
        z = z / np.linalg.norm(z)
        y = np.cross(z, x)
        w = R @ self._arm
        angle = math.atan2(w @ z, w @ y)
        if self._angle is not None:
            d = (angle - self._angle + math.pi) % (2 * math.pi) - math.pi
            self.turning = d / (2 * math.pi)
        self._angle = angle
        P = np.eye(4)
        P[:3, 0], P[:3, 1], P[:3, 2] = x, y, z
        P[:3, 3] = R @ np.asarray(self.drum.at, float) + M[:3, 3]
        return P

    def _seen(self):
        """"Up" for the material, seen from the shape's grid, and how hard it is pulled (m/s2)."""
        up = self.push + (0, 0, G)
        up[2] = max(up[2], 0.3 * G)
        g = float(np.linalg.norm(up))
        u = self.shape.B @ (self.place[:3, :3].T @ (up / g))
        if self.turning:                                                # the turning wall takes it along
            lean = math.radians(3 if self.kind.liquid else 14) * math.tanh(self.turning * 40)
            w = self.shape.B.T @ u
            c, s = math.cos(lean), math.sin(lean)
            w = np.array((w[0], w[1] * c - w[2] * s, w[1] * s + w[2] * c))
            u = self.shape.B @ w
        return u / max(float(np.linalg.norm(u)), 1e-12), g

    # ---- in
    def _mix(self, kind, firm):
        """Another kind comes in: from now on it counts as the one there is most of."""
        have = self.firm()
        if have <= 1e-7:
            self.kind, self.loose = kind, kind.swell
        else:
            if kind is not self.kind and firm > have:
                self.kind = kind
            self.loose = float((self.loose * have + kind.swell * firm) / (have + firm))
        self._still = False

    def _coat(self):
        c = self.coats.get(self.side)
        return 0.0 if c is None else c

    def _tops(self, slope):
        """The highest it may lie in every column, as it stands now."""
        V = self.view
        u = (0.0, 0.0, 1.0) if self.place is None else self._in_view(self._seen()[0])
        return V.most(u, slope)

    def _in_view(self, u):
        V = self.view
        return np.array((u[V.a0], u[V.a1], V.sign * u[V.ax]))

    def _hatch(self):
        """The columns under an open lid in the roof, or None."""
        o = [q[5] for a, q in zip(self.gate, self.view.lids) if a > 0.05 and len(q[5])]
        return np.unique(np.concatenate(o)) if o else None

    def room(self):
        """Firm m3 that still go in as it stands now."""
        V, m = self.view, ~self.view.void
        h = self._tops(0.0 if self.kind.liquid else self.kind.slope)[m] - V.floor[m]
        return float(h[np.isfinite(h)].sum() * V.area / self.loose) - self.firm()

    def lay(self, firm, kind=None):
        """Put firm m3 in, heaped as it lies by itself (water level); what is too much lies on top and runs over. Returns what
        does not go in: a closed tank is full."""
        if firm <= 0:
            return 0.0
        kind = self.kind if kind is None else kind
        if not (self.view.what == IN).any():                            # on its head: it falls out of there in this picture
            firm, self.side, self.vx, self.vy = firm + float(self.M.sum()), (2, 1), None, None
            self.M = np.zeros((self.view.ny, self.view.nx))
        V, rest = self.view, 0.0
        inside = V.what == IN
        if self._hatch() is None and not np.isinf(V.roof[inside]).any():        # closed: no more than there is room for
            most = max(float((V.roof - V.floor)[inside].sum()) * V.area - self.volume, 0.0) / kind.swell
            firm, rest = min(firm, most), max(firm - most, 0.0)
        if firm > 0:
            self._mix(kind, firm)
            rest += self._put(firm)
            self._fit()
        return rest

    def _put(self, firm):
        """Firm m3 of what lies in it already, laid as it lies by itself. Returns what finds no room."""
        V, k = self.view, self.loose
        u = (0.0, 0.0, 1.0) if self.place is None else self._in_view(self._seen()[0])
        inside = V.what == IN
        Z = V.most(u, 0.0 if self.kind.liquid else self.kind.slope)
        F = np.where(inside, V.floor, 0.0)
        top = F + (self.M + self._coat()) * k / V.area
        if self.kind.liquid:                                            # a level surface through the whole of it
            X, Y = np.meshgrid(V.x, V.y)
            q = max(float(u[2]), 0.2)
            plane = -(X * u[0] + Y * u[1]) / q
        else:
            plane = np.where(np.isfinite(Z), Z, 0.0)
            if not np.isfinite(Z[inside]).all():
                plane = np.zeros(Z.shape)
        room = np.where(inside, np.maximum(np.where(np.isfinite(Z), Z, 1e6) - top, 0), 0)
        need, rest = firm * k / V.area, 0.0
        if room.sum() <= need:
            sky, hatch = inside & np.isinf(V.roof), self._hatch()
            if hatch is not None:
                sky = np.zeros(sky.shape, bool)
                sky.reshape(-1)[hatch] = True
            add = room
            if sky.any():
                add = room + (need - room.sum()) * sky / sky.sum()
            else:
                rest, firm = firm - room.sum() * V.area / k, room.sum() * V.area / k
        else:
            lo = float((F - plane)[inside].min()) - 1.0
            hi = float((np.where(np.isfinite(Z), Z, top + need) - plane)[inside].max()) + 1.0
            for _ in range(48):
                d = (lo + hi) / 2
                if np.minimum(np.maximum(plane + d - top, 0), room).sum() < need:
                    lo = d
                else:
                    hi = d
            add = np.minimum(np.maximum(plane + hi - top, 0), room)
        if add.any():
            self.M = self.M + add * (firm / add.sum())
        return max(rest, 0.0)

    def _drop(self, i, j, firm, kind, wide):
        """Firm m3 land in columns (i, j), as a soft patch ``wide`` m across; no wall is crossed."""
        self._mix(kind, float(firm.sum()))
        V = self.view
        E = np.bincount(j * V.nx + i, firm, V.nx * V.ny).reshape(V.ny, V.nx)
        a, b = max(int(j.min()) - 9, 0), max(int(i.min()) - 9, 0)
        o = (slice(a, int(j.max()) + 10), slice(b, int(i.max()) + 10))
        E, top = E[o], np.where(V.void, -np.inf, V.floor + (self.M + self._coat()) * self.loose / V.area)[o] + 0.05
        ny, nx = E.shape
        sx, sy = V.sx[a:a + ny, b:b + nx - 1], V.sy[a:a + ny - 1, b:b + nx]
        gx = ((top[:, :-1] > sx) & (top[:, 1:] > sx) & ~np.isinf(sx)) * 0.2
        gy = ((top[:-1] > sy) & (top[1:] > sy) & ~np.isinf(sy)) * 0.2
        for _ in range(min(max(math.ceil((wide / min(V.dx, V.dy) / 2) ** 2), 2), 14)):
            fx, fy = (E[:, 1:] - E[:, :-1]) * gx, (E[1:] - E[:-1]) * gy
            E = E.copy()
            E[:, :-1] += fx
            E[:, 1:] -= fx
            E[:-1] += fy
            E[1:] -= fy
        M, top = self.M[o] + E, top - 0.05 + E * self.loose / V.area
        steep, lift = 2.5 * min(V.dx, V.dy), self.loose / V.area
        gx, gy = gx > 0, gy > 0
        for _ in range(12):                                             # it does not stand up like a post: that topples at once
            fx, fy = np.diff(np.where(np.isfinite(top), top, 0), axis=1), np.diff(np.where(np.isfinite(top), top, 0), axis=0)
            fx = np.sign(fx) * np.maximum(np.abs(fx) - steep, 0) * gx * (0.2 / lift)
            fy = np.sign(fy) * np.maximum(np.abs(fy) - steep, 0) * gy * (0.2 / lift)
            if not fx.any() and not fy.any():
                break
            fx, fy = np.clip(fx, -M[:, :-1] / 4, M[:, 1:] / 4), np.clip(fy, -M[:-1] / 4, M[1:] / 4)
            go = np.zeros(E.shape)
            go[:, :-1] += fx
            go[:, 1:] -= fx
            go[:-1] += fy
            go[1:] -= fy
            M, top = M + go, top + go * lift
        self.M = self.M.copy()
        self.M[o] = M
        self._fit()

    def _fit(self):
        """Nothing lies over a roof: what does goes where there is room."""
        V = self.view
        if not np.isfinite(V.roof).any():
            return
        most = np.maximum((V.roof - np.where(V.void, 0, V.floor)) * V.area / self.loose - self._coat(), 0)
        hatch = self._hatch()
        if hatch is not None:
            most = np.array(most)
            most.reshape(-1)[hatch] = np.inf
        over = np.maximum(self.M - most, 0)
        much = float(over.sum())
        if much > NOTHING:
            self.M = self.M - over
            rest = self._put(much)
            if rest > 0:                                                # (packed as full as can be: a hair over)
                inside = V.what == IN
                self.M = self.M + rest * inside / inside.sum()

    # ---- it moves
    def _look(self, u):
        """Seen from the side that is up. Returns what has nothing under it there: (places, firm m3) or None."""
        s = {(ax, sign): sign * float(u[ax]) for ax in range(3) for sign in (1, -1)}
        best = max(s, key=lambda k: (round(s[k], 9), k == self.side))
        if s[best] - s[self.side] <= TURN:
            return None
        V, M = self.view, self.M
        base = V.floor + self._coat() * self.loose / V.area
        self.side = best
        W = self.view
        self.vx = self.vy = None
        self.M = np.zeros((W.ny, W.nx))
        j, i = np.nonzero(M)
        if not len(j):
            return None
        v = M[j, i]
        h = v * self.loose / V.area
        n = np.clip(np.ceil(h / V.dz), 1, 400).astype(np.int64)
        r = np.repeat(np.arange(len(j)), n)
        q = np.arange(len(r)) - np.repeat(np.cumsum(n) - n, n)
        p = np.empty((len(r), 3))
        p[:, V.a0], p[:, V.a1] = V.x[i[r]], V.y[j[r]]
        p[:, V.ax] = V.sign * (base[j[r], i[r]] + (q + 0.5) * (h / n)[r])
        v = (v / n)[r]
        a = np.floor((p[:, W.a0] - W.x0) / W.dx + 1e-6).astype(np.int64)
        b = np.floor((p[:, W.a1] - W.y0) / W.dy + 1e-6).astype(np.int64)
        ok = (a >= 0) & (b >= 0) & (a < W.nx) & (b < W.ny)
        near = W.near[b[ok], a[ok]]                                     # (a curved wall lies between two columns)
        a[ok], b[ok] = np.where(near < 0, a[ok], near % W.nx), np.where(near < 0, b[ok], near // W.nx)
        ok[ok] = (near >= 0) & ~W.hole[b[ok], a[ok]]
        self.M = np.bincount(b[ok] * W.nx + a[ok], v[ok], W.nx * W.ny).reshape(W.ny, W.nx)
        self._fit()
        if ok.all():
            return None
        p, v, a, b = p[~ok], v[~ok], a[~ok], b[~ok]
        a, b = a // max(1, round(0.15 / W.dx)), b // max(1, round(0.15 / W.dy))         # in lumps, not column by column
        z = np.floor(p[:, W.ax] / max(3 * W.dz, 0.15)).astype(np.int64)
        _u, k = np.unique(np.stack([a, b, z]), axis=1, return_inverse=True)
        k = k.reshape(-1)
        w = np.bincount(k, v)
        at = np.stack([np.bincount(k, v * p[:, c]) for c in range(3)], 1) / w[:, None]
        return at @ self.shape.B, w

    def _flow(self, dt, dam):
        """One picture. ``dam(points)`` = the ground's height at world places, or None. Returns what goes out: a list of
        (places, speeds, firm m3, width, which way) in its own axes."""
        out = []
        if self.place is None or dt <= 0 or not self.shown:
            return out
        u, g = self._seen()
        was = u if self._up is None else self._up
        turned_ = not np.allclose(u, was, atol=1e-9)
        self._up = u
        fell = self._look(u)
        if fell is not None:
            out.append((fell[0], np.zeros((len(fell[1]), 3)), fell[1], max(self.shape.cell * 2, 0.15), 0))
        V, kind = self.view, self.kind
        total = float(self.M.sum())
        if total <= NOTHING:
            self.vx = self.vy = None
            return out
        if self._shake > 0.02 and kind.settles:
            to = kind.swell * (1 - kind.settles)
            if abs(self.loose - to) > 1e-4:
                self.loose += (to - self.loose) * min(1.0, dt * self._shake / 12)
                self._still = False
        if self.drum is not None and self.turning * self.drum.out > 0:
            out += self._screw(total)
        ways, holes, open_ = self._ways(dam)
        if self.calm and self._still and not turned_:
            return out
        self.calm = False
        if self._still and not turned_ and not open_ and self.vx is None:
            return out
        if kind.sticks and self.leftovers:
            self._stick()
        coat = self._coat()
        a, b = self._in_view(was), self._in_view(u)
        if b[2] < 0.2 or a[2] < 0.2 or a @ b < 0.5:
            a = b
        h = float((self.M * self.loose / V.area).max())
        vx = np.zeros((V.ny, V.nx - 1)) if self.vx is None else self.vx
        vy = np.zeros((V.ny - 1, V.nx)) if self.vy is None else self.vy
        d = min(V.dx, V.dy)
        fast = math.sqrt(g * (h if kind.runs else min(h, LAYER))) + max(float(np.abs(vx).max()), float(np.abs(vy).max()))
        n = max(1, math.ceil(dt * fast / (0.5 * d)))
        if n > STEPS:                                                   # a very small one: a little slower than it should be
            g, n = g * (STEPS / n) ** 2, STEPS
        got = [np.zeros((len(w[1]), 3)) for w in ways]
        fell = np.zeros(len(holes[0]))
        s = _Flow(V, kind, self.loose, coat, ways, holes, self._uneven())
        M = self.M
        for q in range(n):
            f = (q + 1) / n
            w = a * (1 - f) + b * f
            M, vx, vy = s.step(M, vx, vy, w / np.linalg.norm(w), g, dt / n, got, fell)
        if max(float(np.abs(vx).max()), float(np.abs(vy).max())) < 0.12 * dt and not turned_ and not open_ and (
                float(np.abs(M - self.M).max()) * self.loose < 2.5e-5 * dt * V.area):
            M, vx, vy = self.M, vx * 0, vy * 0                          # less than a thousandth of a mm: it lies still
        self._still = M is self.M
        self.M = M
        hatch = self._hatch()
        if hatch is not None:                                           # full to the brim: it runs over the roof
            c = hatch
            over = M.reshape(-1)[c] - np.maximum((V.roof - V.floor).reshape(-1)[c] * V.area / self.loose - (
                coat.reshape(-1)[c] if np.ndim(coat) else 0), 0)
            if self.kind.liquid:                                        # or it stands higher elsewhere and is pressed out
                w = self._in_view(u)
                rise = V.x * w[0] + (V.y * w[1])[:, None]
                have = M * self.loose / V.area
                top, wet = V.floor + have, (V.what == IN) & (have > 1e-4)
                open_top = wet & (top < V.roof - 0.01)
                if wet.any():
                    high = rise + np.where(wet, np.minimum(top, V.roof), 0) * w[2]
                    level = float(high[open_top].mean() if open_top.any() else high[wet].max())
                    head = level - (rise + np.where(wet, V.roof, 0) * w[2]).reshape(-1)[c]
                    head = np.where(have.reshape(-1)[c] > 0.02, head, 0)
                    share_ = max(a for a, q in zip(self.gate, V.lids) if len(q[5]))
                    press = 0.6 * np.sqrt(2 * G * np.where(head > 0.01, np.maximum(head, 0.1), 0)) * share_ * dt * V.area / self.loose
                    over = np.maximum(over, np.minimum(press, M.reshape(-1)[c] / 2))
            c, over = c[over > NOTHING], over[over > NOTHING]
            if len(c):
                self.M = M.copy()
                self.M.reshape(-1)[c] -= over
                p, v = np.zeros((len(c), 3)), np.zeros((len(c), 3))
                p[:, V.a0], p[:, V.a1] = V.x[c % V.nx], V.y[c // V.nx]
                p[:, V.ax] = V.sign * (V.roof.reshape(-1)[c] + 0.06)
                out.append((p @ self.shape.B, v, over, V.dx, 9))
        self.vx, self.vy = (None, None) if not vx.any() and not vy.any() else (vx, vy)
        for (ax, at, way, sill, *_r), w in zip(ways, got):
            k = np.flatnonzero(w[:, 0] > 0)
            if len(k):
                much = w[k, 0]
                nx = V.nx - 1 if ax == 1 else V.nx
                i, j = at[k] % nx, at[k] // nx
                p, v = np.zeros((len(k), 3)), np.zeros((len(k), 3))
                p[:, V.a0] = V.x0 + (i + (1 if ax == 1 else 0.5)) * V.dx
                p[:, V.a1] = V.y0 + (j + (0.5 if ax == 1 else 1)) * V.dy
                p[:, V.ax] = V.sign * w[k, 2] / much
                v[:, V.a0 if ax == 1 else V.a1] = w[k, 1] / much
                wide = V.dy if ax == 1 else V.dx
                g = round((0.08 if kind.lumps else 0.16) / wide)
                if g > 1 and len(k) > 1:                                # narrow columns: neighbours leave together
                    _u, q = np.unique(j // g * nx + i if ax == 1 else i // g * V.ny + j, return_inverse=True)
                    m = np.bincount(q, much)
                    p, v = (np.stack([np.bincount(q, much * a[:, c]) for c in range(3)], 1) / m[:, None] for a in (p, v))
                    much, wide = m, wide * g
                # A continuous run of concrete over a narrow open gutter lip
                # contracts as it leaves. Never gather across an empty column.
                if (kind.name == "Fresh concrete" and any(gate.always for gate in self.gates)
                        and len(p) > 1 and len(p) * wide <= 1.0 and np.all(np.diff(k) == 1)
                        and np.all(np.linalg.norm(np.diff(p, axis=0), axis=1) < 1.2 * wide)):
                    p, v = (np.average(a, axis=0, weights=much)[None] for a in (p, v))
                    much = np.array([much.sum()])
                out.append((p @ self.shape.B, v @ self.shape.B, much, wide,
                            1 + 2 * (V.a0 if ax == 1 else V.a1) + (way > 0)))
        k = np.flatnonzero(fell > 0)
        if len(k):
            c = holes[0][k]
            p, v = np.zeros((len(k), 3)), np.zeros((len(k), 3))
            p[:, V.a0], p[:, V.a1] = V.x[c % V.nx], V.y[c // V.nx]
            p[:, V.ax] = V.sign * V.floor.reshape(-1)[c]
            v[:, V.ax] = -V.sign * holes[2][k]
            out.append((p @ self.shape.B, v @ self.shape.B, fell[k], V.dx, 7))
        return out

    def _uneven(self):
        """It does not break off everywhere at once: patches as big as its lumps hold a little longer."""
        if self.kind.lumps <= 0:
            return None
        V = self.view
        k = (self.side, self.kind.name)
        kept = self.shape.__dict__.setdefault("_patches", {})
        if k not in kept:
            i, j = np.meshgrid(np.arange(V.nx), np.arange(V.ny))
            size = max(2.0, 2.5 * self.kind.lumps / min(V.dx, V.dy))
            kept[k] = soil.smooth_noise(i, j, size, 5).astype(np.float64)
        return kept[k]

    def _stick(self):
        V, kind = self.view, self.kind
        kept = self.shape.__dict__.setdefault("_stuck", {})
        if self.side not in kept:
            i, j = np.meshgrid(np.arange(V.nx), np.arange(V.ny))
            kept[self.side] = 0.2 + 1.6 * soil.smooth_noise(i, j, 3.0, 9).astype(np.float64)
        most = kind.sticks * self.leftovers * V.area / self.loose * kept[self.side] * (V.what == IN)
        c = self._coat()
        add = np.minimum(np.maximum(most - c, 0), self.M)
        if add.any():
            self.coats[self.side] = c + add
            self.M = self.M - add

    def _screw(self, total):
        """The blades bring it to the mouth."""
        S = self.shape
        much = min(self.drum.per_turn * abs(self.turning) * S.volume(90.0) / self.loose, total)
        if much <= NOTHING:
            return []
        self.M = self.M * (1 - much / total)
        self._still = False
        lo, hi = S.lids[0]
        # Viscous mix comes off the lowest part of the drum lip in one run.
        across = np.zeros(1) if self.kind.name == "Fresh concrete" else np.linspace(-0.35, 0.35, 5)
        n = len(across)
        p = np.zeros((n, 3))
        p[:, 0] = max(lo[0], hi[0])
        p[:, 1] = across * (hi[1] - lo[1]) + (hi[1] + lo[1]) / 2
        p[:, 2] = lo[2] + (hi[2] - lo[2]) * (0.5 - np.sqrt(0.25 - across ** 2)) + 0.03
        return [(p @ S.B, np.tile((0.7, 0.0, 0.0), (n, 1)), np.full(n, much / n), (hi[1] - lo[1]) / n, 8)]

    def _ways(self, dam):
        """Where it can go out now: per side (axis, faces, way, how high the edge, how high the opening, share of the width,
        whether another column lies behind it); the holes in the floor (columns, share, speed); is a gate open?"""
        V, open_ = self.view, any(o > 0 and not g.always for o, g in zip(self.gate, self.gates))
        got: dict = {}
        cells, share = [], []
        for o, gate, (sides, under, z0, z1, _size, _over) in zip(self.gate, self.gates, V.lids):
            if o <= 0:
                continue
            upright = V.ax == 2 and V.sign > 0
            for ax, way, at in sides:
                if not len(at):
                    continue
                f = V.floor.reshape(-1)[self._from(V, ax, way, at)]
                edge, high, wide = np.maximum(f, z0), np.full(len(at), np.inf), 1.0
                if not upright or gate.opens == "side":
                    wide = o
                elif gate.opens == "bottom":
                    high = o * (z1 - edge) if o < 1 else high
                else:
                    edge = np.maximum(f, z1 - o * (z1 - z0))
                got.setdefault((ax, way), []).append((at, edge, edge + high, np.full(len(at), wide)))
            if len(under):
                cells.append(under)
                share.append(np.full(len(under), o))
        ways = []
        for ax, way, at in V.outs:
            mine = got.get((ax, way), ())
            if mine:
                at = at[~np.isin(at, np.concatenate([q[0] for q in mine]))]
            if len(at):
                e = (V.sx if ax == 1 else V.sy).reshape(-1)[at]
                mine = [*mine, (at, e, np.full(len(at), np.inf), np.ones(len(at)))]
            if mine:                                                    # every face once, whatever lids meet there
                at, edge, top, wide = (np.concatenate(q) for q in zip(*mine))
                if len(mine) > 1:
                    at, k = np.unique(at, return_inverse=True)
                    e, t, w = np.full(len(at), np.inf), np.full(len(at), -np.inf), np.zeros(len(at))
                    np.minimum.at(e, k, edge)
                    np.maximum.at(t, k, top)
                    np.maximum.at(w, k, wide)
                    edge, top, wide = e, t, w
                ways.append((ax, at, way, edge, top - edge, wide))
        cells = np.concatenate(cells) if cells else np.zeros(0, np.int64)
        share = np.concatenate(share) if share else np.zeros(0)
        if len(cells):
            cells, k = np.unique(cells, return_inverse=True)
            share = np.minimum(np.bincount(k, share), 1.0)
        speed = np.zeros(len(cells))
        if len(cells):
            size = max(q[4] for q in V.lids if len(q[1]))
            h = (self.M * self.loose / V.area).reshape(-1)[cells]
            speed = 0.6 * np.sqrt(2 * G * np.maximum(h, 0)) if self.kind.liquid else np.full(len(cells), 0.6 * math.sqrt(G * size))
            speed = speed / (1 + self.kind.drag / 4)
        if dam is not None and self.place is not None:                  # the ground outside stands in its way
            R, up = self.place[:3, :3] @ self.shape.B.T, V.sign * (self.place[:3, :3] @ self.shape.B[V.ax])[2]
            new = []
            for ax, at, way, edge, high, wide in ways:
                nx = V.nx - 1 if ax == 1 else V.nx
                p = np.zeros((len(at), 3))
                p[:, V.a0] = V.x0 + (at % nx + (1 + 0.6 * way if ax == 1 else 0.5)) * V.dx
                p[:, V.a1] = V.y0 + (at // nx + (0.5 if ax == 1 else 1 + 0.6 * way)) * V.dy
                p[:, V.ax] = V.sign * edge
                p = p @ R.T + self.place[:3, 3]
                over = dam(p) - p[:, 2]
                if (over > 0).any():
                    lift = np.maximum(over, 0) / max(up, 0.3)
                    edge, high = edge + lift, np.maximum(high - lift, 0)
                    open_ = True
                new.append((ax, at, way, edge, high, wide))
            ways = new
            if len(cells):
                p = np.zeros((len(cells), 3))
                p[:, V.a0], p[:, V.a1] = V.x[cells % V.nx], V.y[cells // V.nx]
                p[:, V.ax] = V.sign * V.floor.reshape(-1)[cells]
                p = p @ R.T + self.place[:3, 3]
                share = np.where(dam(p) > p[:, 2] - 0.02, 0.0, share)
        return ways, (cells, share, speed), open_

    @staticmethod
    def _from(V, ax, way, at):
        """The column a face lets out."""
        if ax == 1:
            return at // (V.nx - 1) * V.nx + at % (V.nx - 1) + (way < 0)
        return at + (way < 0) * V.nx

    # ---- for drawing
    def surface(self, closed=False, thin=0.004):
        """What to draw: (points in its own axes – ``place`` puts them in the world –, faces of 4 corners, how high it lies on the
        floor per point), or None when it is empty. It ends at the walls, not in them. ``closed``: with its underside, as one
        body (water, a render through glass)."""
        got = self.grid(thin)
        if got is None:
            return None
        XX, YY, Z, low, W, set_ = got
        V, (ny, nx) = self.view, W.shape
        q = set_[:-1, :-1] & set_[:-1, 1:] & set_[1:, 1:] & set_[1:, :-1]
        q &= W[:-1, :-1] | W[:-1, 1:] | W[1:, 1:] | W[1:, :-1]
        k = np.arange(nx * ny).reshape(ny, nx)
        f = np.stack([k[:-1, :-1][q], k[:-1, 1:][q], k[1:, 1:][q], k[1:, :-1][q]], 1)
        if self.flipped:
            f = f[:, ::-1]
        used, f = np.unique(f, return_inverse=True)
        f = f.reshape(-1, 4)
        z, lo = np.maximum(Z, low).reshape(-1)[used], low.reshape(-1)[used]
        p = np.empty((len(used), 3))
        p[:, V.a0], p[:, V.a1], p[:, V.ax] = XX.reshape(-1)[used], YY.reshape(-1)[used], V.sign * z
        high = z - lo
        if closed:
            n = len(used)
            e = np.concatenate([f[:, (0, 1)], f[:, (1, 2)], f[:, (2, 3)], f[:, (3, 0)]])
            key, back = e[:, 0] * n + e[:, 1], e[:, 1] * n + e[:, 0]
            e = e[~np.isin(key, back)]
            under = p.copy()
            under[:, V.ax] = V.sign * np.minimum(lo + SKIN, z)
            f = np.concatenate([f, f[:, ::-1] + n, np.stack([e[:, 1], e[:, 0], e[:, 0] + n, e[:, 1] + n], 1)])
            p, high = np.concatenate([p, under]), np.concatenate([high, np.zeros(n)])
        return p @ self.shape.B, f, high

    @property
    def flipped(self):
        """Do the grid's faces look into the material as it is seen now?"""
        V = self.view
        return (V.sign < 0) ^ (V.ax == 1)

    def picture(self, rows, cols, thin=0.004):
        """The same as one block of numbers of a size that never changes, for a grid that is drawn from a picture (0898b): (rows,
        cols, 4) = place in its own axes, and 0 = nothing there, 100 + clearance from floor and roof = the edge, 200 + … = material.
        A face of the grid counts when its four corners are there and one of them is material. None when it is empty."""
        got = self.grid(thin)
        if got is None:
            return None
        XX, YY, Z, low, W, set_ = got
        V = self.view
        z = np.maximum(Z, low)
        p = np.empty((*W.shape, 3))
        p[..., V.a0], p[..., V.a1], p[..., V.ax] = XX, YY, V.sign * z
        out = np.zeros((rows, cols, 4), np.float32)
        ny, nx = min(rows, W.shape[0]), min(cols, W.shape[1])
        # A tipped bucket can have steel above a full column. Limit the surface
        # clods by the space on both sides, without moving or losing material.
        room = z - low
        room[1:-1, 1:-1] = np.minimum(room[1:-1, 1:-1], V.roof - z[1:-1, 1:-1])
        what = np.where(set_, 100.0 + 100.0 * W + np.clip(room, 0, 99), 0)
        whole = np.concatenate([np.where(set_[..., None], p @ self.shape.B, 0), what[..., None]], -1)
        out[:ny, :nx] = (whole[:, ::-1] if self.flipped else whole)[:ny, :nx]
        return out

    def grid(self, thin=0.004):
        """Per column with one more all round: its place across, its top, its floor, where material is, where a point is (the
        points without material are its edge, at the wall). None when it is empty."""
        V = self.view
        h = (self.M + self._coat()) * self.loose / V.area
        wet = (h > thin) & ~V.void
        if not wet.any():
            return None
        F = np.where(V.void, 0.0, V.floor)
        top = np.minimum(F + h, V.roof)
        pad = [np.pad(a, 1) for a in (wet, top, F, V.what == IN)]
        W, Z, F, inside = pad
        ny, nx = W.shape
        X = np.tile(V.x0 + (np.arange(nx) - 0.5) * V.dx, (ny, 1))
        Y = np.tile((V.y0 + (np.arange(ny) - 0.5) * V.dy)[:, None], (1, nx))
        XX, YY, low = X.copy(), Y.copy(), F.copy()
        Z = np.where(W, Z, 0.0)
        much, set_ = np.zeros(W.shape), W.copy()
        lev = np.clip(np.floor((np.where(wet, top, 0) - 1e-4 - V.z0) / V.dz), 0, V.nz - 1).astype(np.int64)[..., None]
        walls = [np.pad(np.take_along_axis(a, lev, 2)[..., 0], 1) for a in V.walls]
        zsum, fsum = np.zeros(W.shape), np.zeros(W.shape)
        for (dj, di), at, A, step in (((0, 1), walls[0], XX, V.dx), ((0, -1), walls[1], XX, -V.dx),
                                      ((1, 0), walls[2], YY, V.dy), ((-1, 0), walls[3], YY, -V.dy)):
            o = (slice(max(dj, 0), ny + min(dj, 0)), slice(max(di, 0), nx + min(di, 0)))        # the column beside …
            s = (slice(max(-dj, 0), ny + min(-dj, 0)), slice(max(-di, 0), nx + min(-di, 0)))    # … and the full one
            m = W[s] & ~W[o]
            mid = (X if di else Y)[s]
            near = np.abs(at[s] - mid) < abs(step) * 1.02
            free = inside[o] & ~near                                    # its floor goes on there: it runs out thin, a hair under …
            rise = F[o] - F[s]
            meet = free & (F[o] > Z[s]) & (rise > 1e-6)                 # … or up to where a sloping wall meets it
            part = np.clip((Z[s] - F[s]) / np.where(meet, rise, 1), 0, 1)
            wall = np.where(near, at[s] - math.copysign(SKIN, step), mid + step / 2)
            A[o] = np.where(m & ~free, wall, np.where(m & meet, mid + part * step, A[o]))
            zsum[o] += np.where(m, np.where(free & ~meet, F[o] - 0.004, Z[s]), 0)
            fsum[o] += np.where(m, np.where(meet, Z[s], np.where(free, F[o] - 0.004, F[s])), 0)
            much[o] += m
            set_[o] |= m
        ghost = ~W & (much > 0)
        Z = np.where(ghost, zsum / np.maximum(much, 1), Z)
        low = np.where(ghost, fsum / np.maximum(much, 1), low)
        for dj in (1, -1):                                              # the corners: from the two beside them
            for di in (1, -1):
                o = (slice(max(dj, 0), ny + min(dj, 0)), slice(max(di, 0), nx + min(di, 0)))
                s = (slice(max(-dj, 0), ny + min(-dj, 0)), slice(max(-di, 0), nx + min(-di, 0)))
                a = (o[0], s[1])                                        # beside it along x: same row
                b = (s[0], o[1])
                m = W[s] & ~set_[o] & ghost[a] & ghost[b]
                XX[o], YY[o] = np.where(m, XX[b], XX[o]), np.where(m, YY[a], YY[o])
                Z[o] = np.where(m, (Z[a] + Z[b]) / 2, Z[o])
                low[o] = np.where(m, (low[a] + low[b]) / 2, low[o])
                set_[o] |= m
        return XX, YY, Z, low, W, set_


class _Flow:
    """The columns of one container for the rounds of one picture."""

    def __init__(self, V, kind, loose, coat, ways, holes, uneven):
        self.V, self.kind, self.k, self.coat, self.ways, self.holes = V, kind, loose, coat, ways, holes
        self.floor = np.where(V.void, 0.0, V.floor)
        self.roof = V.roof if np.isfinite(V.roof).any() else None
        self.sill = [V.sy.copy(), V.sx.copy()]
        for ax, at, _w, edge, _h, _s in ways:
            self.sill[ax].reshape(-1)[at] = edge
        self.slides = math.tan(math.radians(kind.slope + (0 if kind.runs else 2.5)))    # (it ends a little under this)
        hold = math.radians(kind.starts)
        self.holds = [math.tan(hold)] * 2
        if uneven is not None:                                          # up to its slope less, up to 4 deg more
            t = np.tan(hold + math.radians(4) * (2 * uneven - 1))
            self.holds = [(t[:-1] + t[1:]) / 2, (t[:, :-1] + t[:, 1:]) / 2]

    def step(self, M, vx, vy, u, g, dt, got, fell):
        V, kind, k, area = self.V, self.kind, self.k, self.V.area
        free = M * (k / area)
        top = self.floor + free + (self.coat * (k / area) if self.coat is not None else 0)
        lean = 1.0 / u[2]
        E, D, on = [], [], []
        for ax, d, s in ((0, V.dy, u[1]), (1, V.dx, u[0])):
            p, q = (top[:-1], top[1:]) if ax == 0 else (top[:, :-1], top[:, 1:])
            a, b = (free[:-1], free[1:]) if ax == 0 else (free[:, :-1], free[:, 1:])
            sill = self.sill[ax]
            dp, dq = np.minimum(p - sill, a), np.minimum(q - sill, b)
            e = np.clip((q - p) / d + s * lean, -MOST, MOST)            # how much steeper than level
            for ax2, at, way, _e, high, wide in self.ways:
                if ax2 == ax:
                    e.reshape(-1)[at] = -way * MOST
                    mine, other = (dp, dq) if way > 0 else (dq, dp)
                    other.reshape(-1)[at] = 0.0
                    mine.reshape(-1)[at] = np.minimum(mine.reshape(-1)[at], high)
            open_ = (dp > 1e-6) | (dq > 1e-6)
            E.append(np.where(open_, e, 0.0))
            D.append((dp, dq))
            on.append(open_)
        v = [vy, vx]
        w = [v[0] - (dt * g * u[2]) * E[0], v[1] - (dt * g * u[2]) * E[1]]
        if kind.liquid:
            w = [_calm(a, 0.04) for a in w]
        else:
            free_ = max(math.hypot(u[0], u[1]) * lean - self.slides, 0.0) * 2           # (its floor alone is steep enough)
            across = [_beside(w[1], 0), _beside(w[0], 1)]
            lying = [_beside(E[1], 0), _beside(E[0], 1)]
            for ax in (0, 1):
                n = lean - (u[1] * E[ax] + u[0] * lying[ax] if ax == 0 else u[0] * E[ax] + u[1] * lying[ax])
                hold = np.where(v[ax] == 0, self.holds[ax], self.slides) * np.maximum(n, 0.0) * (g * dt)
                fast = np.sqrt(w[ax] ** 2 + across[ax] ** 2)
                w[ax] = w[ax] * np.maximum(1 - hold / np.maximum(fast, 1e-12), 0.0)
        slow = 1 / (1 + dt * kind.drag)
        F = []
        for ax, d, wide in ((0, V.dy, V.dx), (1, V.dx, V.dy)):
            dp, dq = D[ax]
            most = 0.35 * d / dt if kind.liquid else min(FAST, 0.35 * d / dt)
            a = np.clip(w[ax] * slow, -most, most)
            deep = np.where(a > 0, dp, dq)
            if not kind.runs:
                deep = np.minimum(deep, LAYER)
            goes = (deep > 1e-6) & on[ax]
            a, deep = np.where(goes, a, 0.0), np.where(goes, deep, 0.0)
            if kind.liquid:
                a = np.where(np.abs(a) < min(2e-4, 0.01 * dt), 0.0, a)
            f = a * deep * (wide * dt / k)
            if not kind.runs:                                           # never past the point where it lies still
                most = (np.abs(E[ax]) * 0.22 + free_) * (d * area / k)
                f = np.clip(f, -most, most)
            for ax2, at, _w, _e, _h, share in self.ways:
                if ax2 == ax:
                    f.reshape(-1)[at] *= share
            v[ax] = a
            F.append(f)
        out = np.zeros(M.shape)
        P = [(np.maximum(f, 0), np.maximum(-f, 0)) for f in F]
        out[:-1] += P[0][0]
        out[1:] += P[0][1]
        out[:, :-1] += P[1][0]
        out[:, 1:] += P[1][1]
        cells, share, speed = self.holes
        if len(cells):
            down = np.minimum(M.reshape(-1)[cells], speed * share * (area * dt / k))
            out.reshape(-1)[cells] += down
        much = np.where(out > M, M / np.maximum(out, 1e-300), 1.0)
        P[0] = [P[0][0] * much[:-1], P[0][1] * much[1:]]
        P[1] = [P[1][0] * much[:, :-1], P[1][1] * much[:, 1:]]
        new = M
        if len(cells):
            down = down * much.reshape(-1)[cells]
            fell += down
            new = M.copy()
            new.reshape(-1)[cells] -= down
        gone = [None] * len(self.ways)
        for n, (ax, at, way, edge, _h, _s) in enumerate(self.ways):
            f = P[ax][0 if way > 0 else 1]
            gone[n] = f.reshape(-1)[at].copy()
        if self.roof is not None:                                       # no more than there is room for
            room = np.maximum((self.roof - top) * area / k, 0.0)
            into = np.zeros(M.shape)
            into[1:] += P[0][0]
            into[:-1] += P[0][1]
            into[:, 1:] += P[1][0]
            into[:, :-1] += P[1][1]
            for n, (ax, at, way, *_r) in enumerate(self.ways):          # (what goes out is no concern of the next column)
                nx = V.nx - 1 if ax == 1 else V.nx
                j, i = at // nx, at % nx
                into[j + (way > 0) * (ax == 0), i + (way > 0) * (ax == 1)] -= gone[n]
            much = np.where(into > room, room / np.maximum(into, 1e-300), 1.0)
            P[0] = [P[0][0] * much[1:], P[0][1] * much[:-1]]
            P[1] = [P[1][0] * much[:, 1:], P[1][1] * much[:, :-1]]
            for n, (ax, at, way, *_r) in enumerate(self.ways):
                P[ax][0 if way > 0 else 1].reshape(-1)[at] = gone[n]
        f0, f1 = P[0][0] - P[0][1], P[1][0] - P[1][1]
        new = new.copy() if new is M else new
        new[:-1] -= f0
        new[1:] += f0
        new[:, :-1] -= f1
        new[:, 1:] += f1
        for n, (ax, at, way, edge, _h, _s) in enumerate(self.ways):
            m = gone[n]
            if m.any():
                nx = V.nx - 1 if ax == 1 else V.nx
                j, i = at // nx, at % nx
                np.subtract.at(new, (j + (way > 0) * (ax == 0), i + (way > 0) * (ax == 1)), m)
                a = v[ax].reshape(-1)[at]
                deep = np.minimum(D[ax][0 if way > 0 else 1].reshape(-1)[at], np.inf if kind.runs else LAYER)
                got[n] += np.stack([m, m * a, m * (edge + np.maximum(deep, 0) / 2)], 1)
        return np.where(np.abs(new) < 1e-15, 0.0, new), v[1], v[0]


def _calm(a, much):
    """Speeds a little evened out with their neighbours: ripples as short as a column die down."""
    b = a.copy()
    d = (a[1:] - a[:-1]) * much
    b[:-1] += d
    b[1:] -= d
    d = (a[:, 1:] - a[:, :-1]) * much
    b[:, :-1] += d
    b[:, 1:] -= d
    return b


def _beside(a, ax):
    """Values between columns along one axis, brought to the places between columns along the other one (``ax``)."""
    if ax == 0:                                                         # (ny, nx - 1) -> (ny - 1, nx)
        b = np.zeros((a.shape[0], a.shape[1] + 1))
        b[:, :-1] += a
        b[:, 1:] += a
        return (b[:-1] + b[1:]) * 0.25
    b = np.zeros((a.shape[0] + 1, a.shape[1]))
    b[:-1] += a
    b[1:] += a
    return (b[:, :-1] + b[:, 1:]) * 0.25


# ---- the ground --------------------------------------------------------------------------------------------------------------


class Ground(soil.Sim):
    """The live ground of 0861 that also gives and takes: ``took`` = firm m3 each tool lifted out in the last step, ``pour`` puts
    some on it. Everything else is ``soil.Sim``."""

    def __init__(self, field_, tools=(), crumbs=True):
        super().__init__(field_, tools, crumbs)
        self.took = [0.0] * len(self.tools)

    def step(self, places, dt):
        self.took = [0.0] * len(self.tools)
        return super().step(places, dt)

    def _cut(self, tool, P0, P1):
        before = self.taken
        super()._cut(tool, P0, P1)
        if self.taken != before:
            self.took[self.tools.index(tool)] += self.taken - before

    def height(self, x, y):
        return self.f.at(x, y).astype(np.float64) + self.f.z0

    def pour(self, x, y, firm, width):
        """Firm m3 land at world places, spread over ``width`` metres."""
        c, sw = self.f.cell, self.f.soil.swell
        r = np.clip(np.round(width / 2 / c), 1, 12).astype(np.int64)
        near = np.stack([np.floor(x / 8), np.floor(y / 8)]).astype(np.int64)
        _u, group = np.unique(near, axis=1, return_inverse=True)
        group = group.reshape(-1)
        for g in range(int(group.max()) + 1):
            m = group == g
            i, j, q = np.floor(x[m] / c).astype(np.int64), np.floor(y[m] / c).astype(np.int64), int(r[m].max())
            i0, j0 = int(i.min()) - 2 * q, int(j.min()) - 2 * q
            nx, ny = int(i.max()) + 2 * q + 1 - i0, int(j.max()) + 2 * q + 1 - j0
            E = np.bincount((j - j0) * nx + i - i0, firm[m], nx * ny).reshape(ny, nx)
            whole = E.sum()
            for ax in (0, 1, 0, 1):                                     # twice an even patch: soft at its rim
                E = _even(E, q, ax)
            E = E * (whole / E.sum() / (c * c))
            S, L = self.f.read(i0, j0, nx, ny)
            ch = E > 0
            old = {k: self.f.tile(*k)[0] for k in self.f.slots
                   if i0 - soil.TILE < k[0] * soil.TILE < i0 + nx and j0 - soil.TILE < k[1] * soil.TILE < j0 + ny}
            keys = self.f.write(i0, j0, (S + E * sw).astype(soil.F), (L + E * sw).astype(soil.F), ch)
            if old:
                self._came_in({k: a for k, a in old.items() if k in keys})
            self._stir(keys, i0, j0, ch)


def _even(E, r, ax):
    """The mean over r places (r uneven: middle), nothing lost as long as the rim is 0."""
    if r < 2:
        return E
    k = np.ones(r if r % 2 else r + 1)
    k = k / k.sum()
    return np.apply_along_axis(lambda a: np.convolve(a, k, "same"), ax, E)


# ---- everything together -------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Source:
    """Material that comes from outside: a belt, a hose, a silo. It leaves at the origin of its place (``Frame.sources``), thrown along
    the place's x at ``speed`` m/s, ``width`` m wide. ``into``: the number of a container it goes into without falling (a hose
    in a tank); with a rate under 0 it sucks that one empty."""
    kind: str = "Dry sand"
    width: float = 0.3
    speed: float = 0.0
    into: int | None = None


@dataclass
class Frame:
    """One picture. ``bodies``: a 4 x 4 world matrix without a scale per container (None = hidden: it stays as it was); ``gates``: per
    container how far each of its lids is open (0 … 1; None = shut); ``tools``: the matrices of the ground's tools; ``sources``:
    per source (matrix or a point, loose m3 a second), None = off."""
    bodies: list = field(default_factory=list)
    gates: list | None = None
    tools: list = field(default_factory=list)
    sources: list = field(default_factory=list)


# a parcel in the air (EXIT: which way it went out, so each has a stream of its own)
X, Y, Z, VX, VY, VZ, MUCH, WIDE, BORN, KIND, FROM, NOT, FALLS, EXIT = range(14)


@dataclass(frozen=True)
class Stream:
    """What runs out of one container (over one of its sides) or source and is in the air, from the edge down. Per picture it left in: ``at`` its middle,
    ``wide`` m along ``across``, ``thick`` m, ``speed`` m/s, ``much`` m3 (loose). A gap in ``born`` (s) = it stopped for a moment."""
    source: int              # the container's number, or -1 - the source's
    kind: Material
    at: np.ndarray
    across: np.ndarray
    wide: np.ndarray
    thick: np.ndarray
    speed: np.ndarray
    much: np.ndarray
    born: np.ndarray


class World:
    """All containers, sources, what is in the air, and the ground. ``ground``: a ``Ground`` (the live ground of 0861), or None: then it
    lands on ``floor`` (a height, or a function of world x, y arrays) as heaps of its own, ``heaps[name of the kind]``,
    each a ``Ground`` in cells of ``cell`` m. Water does not heap up: it runs off (``away``, ``wet``)."""

    def __init__(self, containers=(), sources=(), ground=None, floor=0.0, cell=0.1):
        self.containers, self.sources = list(containers), list(sources)
        if len(self.containers) > 50:
            raise ValueError("More than 50 containers in one go: make several worlds of them")
        self._names = list(KINDS.values())  # (a material of the caller's own gets a number too)
        for q in [c.first for c in self.containers] + [kind_of(s.kind) for s in self.sources]:
            self._number(q)
        for s in self.sources:
            if s.into is not None and not 0 <= s.into < len(self.containers):
                raise ValueError(f"A source fills container {s.into}, but there are {len(self.containers)}")
        if len({id(c) for c in self.containers}) < len(self.containers):
            raise ValueError("The same container twice: make one for each (they may share the shape)")
        digs = [d for c in self.containers for d in c.digs]
        if len(set(digs)) < len(digs):
            raise ValueError("A tool of the ground fills one container, and once")
        for c in self.containers:
            c._clear()
            for d in c.digs:
                if ground is None or not 0 <= d < len(ground.tools):
                    raise ValueError(f"{c.name} digs with a tool that the ground does not have")
        self.ground, self.floor = ground, floor
        self.cell = min(soil.CELLS, key=lambda q: abs(q - cell))
        self.heaps: dict = {}
        self._new: dict = {}                # a heap before anything lies on it
        self.air = np.zeros((0, 14))
        self.t = 0.0
        self.given = 0.0                    # firm m3 that were there at the start or came from outside
        self.away = 0.0                     # firm m3 that ran off or were sucked out
        self.lifted = 0.0                   # firm m3 the ground gave to containers
        self.wet: tuple = ()                # where water landed: arrays (x, y, z, m3, when), the last 5 s
        self._begun = False
        self._zero = 0.0 if ground is None else ground.amount()

    # ---- books
    def parts(self):
        """Where it all is, firm m3."""
        out = {"containers": sum(c.firm() for c in self.containers), "air": float(self.air[:, MUCH].sum()),
               "heaps": sum(h.f.volume() for h in self.heaps.values()), "away": self.away}
        if self.ground is not None:
            out["ground"] = self.ground.amount() - self.lifted - self._zero
        return out

    def error(self):
        """Firm m3 lost (less than 0) or won."""
        return sum(self.parts().values()) - self.given

    # ---- keeping a state
    def keep(self):
        return ([c.keep() for c in self.containers], None if self.ground is None else self.ground.keep(),
                {k: h.keep() for k, h in self.heaps.items()}, self.air, self.t, self.given, self.away, self.lifted, self.wet,
                self._begun)

    def back(self, s):
        for c, mine in zip(self.containers, s[0]):
            c.back(mine)
        if self.ground is not None:
            self.ground.back(s[1])
        for k in list(self.heaps):
            if k in s[2]:
                self.heaps[k].back(s[2][k])
            else:
                self.heaps.pop(k).back(self._new[k][1])
        for k, state in s[2].items():
            if k not in self.heaps:
                self.heaps[k] = self._new[k][0]
                self.heaps[k].back(state)
        self.air, self.t, self.given, self.away, self.lifted, self.wet, self._begun = s[3:]

    def heap(self, kind):
        """The heaps of one kind on the floor."""
        h = self.heaps.get(kind.name)
        if h is None:
            if kind.name not in self._new:
                f = self.floor
                z0 = round(float(self._undug(np.zeros(1), np.zeros(1))[0]), 1)             # (heights are kept from there: as exact at 3000 m)
                h = Ground(soil.Field(kind.ground, base=f if callable(f) else None, hard=f, cell=self.cell, z0=z0), crumbs=False)
                self._new[kind.name] = (h, h.keep())
            h = self.heaps[kind.name] = self._new[kind.name][0]
        return h

    def height(self, x, y):
        """The ground's height at world places, with what lies on it."""
        x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
        if self.ground is not None:
            return self.ground.height(x, y)
        z = self._undug(x, y)
        for h in self.heaps.values():
            if h.f.tiles:
                z = np.maximum(z, h.height(x, y))
        return z

    def _undug(self, x, y):
        z = np.array(np.broadcast_to(np.asarray(self.floor(x, y) if callable(self.floor) else self.floor, float), x.shape))
        return np.nan_to_num(z, nan=-1e6, posinf=1e6, neginf=-1e6)

    # ---- a picture
    def step(self, frame: Frame, dt):
        """Everything to its place in ``dt`` seconds. Returns the tiles of the live ground that changed."""
        dt = min(max(float(np.nan_to_num(dt)), 0.0), 1.0)
        bodies = list(frame.bodies) + [None] * len(self.containers)
        gates = list(frame.gates or []) + [None] * len(self.containers)
        for c, M, g in zip(self.containers, bodies, gates):
            c._go(_place(M), dt)
            g = list(g or ()) + [0.0] * len(c.gates)
            g = tuple(1.0 if q.always else min(max(float(np.nan_to_num(o or 0.0)), 0.0), 1.0) for q, o in zip(c.gates, g))
            if g != c.gate:
                c.gate, c._still = g, False
        if not self._begun:
            self._fill()
        changed = self._dig(frame.tools, dt)
        self.t += dt
        lowest = None if self.ground is None and not self.heaps and not callable(self.floor) else self._dam
        new = []
        for n, c in enumerate(self.containers):
            for p, v, much, wide, way in c._flow(dt, lowest):
                new.append(self._parcels(c, n, p, v, much, wide, way, dt))
        new += self._pour(frame.sources, dt)
        if dt > 0:
            self._fly(new, dt)
            for h in self.heaps.values():
                if h.awake:
                    h.step((), dt)
        return changed

    def _dam(self, p):
        return self.height(p[:, 0], p[:, 1])

    def _fill(self):
        """What lies in the containers at the start: put in as they stand upright, or as they stand."""
        self._begun = True
        for c in self.containers:
            much = (c.full * c.holds if c.m3 is None else c.m3) / c.kind.swell
            if much > 0:
                c._look(c._seen()[0]) if c.place is not None else None
                self.given += much - c.lay(much)

    def _dig(self, tools, dt):
        if self.ground is None:
            return set()
        for c in self.containers:
            for d in c.digs:
                self.ground.tools[d].takes = self._share(c)
        changed = self.ground.step(tools, dt)
        kind = KINDS.get(self.ground.f.soil.name)
        for c in self.containers:
            much = sum(self.ground.took[d] for d in c.digs)
            if much > 0:
                if c.place is not None:
                    c._look(c._seen()[0]) if c.firm() <= NOTHING else None
                most = max(c.room(), 0.0) + 0.05 * c.shape.heaped / c.loose
                rest = c.lay(min(much, most), kind) + max(much - most, 0.0)
                self.lifted += much - rest
                self.ground.taken -= rest
                if rest > 0:                                            # one deep cut brought more than goes in: it falls back
                    at = c.shape.mouth_at if c.place is None else c.place[:3, :3] @ c.shape.mouth_at + c.place[:3, 3]
                    n = 4
                    x, y = (q.reshape(-1) for q in np.meshgrid(np.arange(n) - 1.5, np.arange(n) - 1.5))
                    wide = c.shape.size / 2
                    self.ground.pour(at[0] + x * wide / n, at[1] + y * wide / n, np.full(n * n, rest / n / n), np.full(n * n, wide))
        return changed

    @staticmethod
    def _share(c):
        """How much of what is in its way goes into a bucket now: only when it goes mouth first and has room; a grab while
        it is open."""
        if c.place is None or c._before is None:
            return 0.0
        room = min(max(c.room() / (0.1 * max(c.shape.heaped, 1e-6) / c.loose), 0.0), 1.0)
        if any(len(q[1]) for q in c.shape.view().lids):
            go = any(o > 0.02 for o in c.gate)
        else:
            S = c.shape
            way = (c.place - c._before)[:3, :3] @ S.mouth_at + (c.place - c._before)[:3, 3]
            go = way @ (c.place[:3, :3] @ S.mouth) > 0.15 * float(np.linalg.norm(way)) + 1e-6
        return 0.95 * room if go else 0.0

    # ---- in the air
    def _parcels(self, c, n, p, v, much, wide, way, dt):
        P, old = c.place, c._before if c._before is not None else c.place
        a = np.zeros((len(much), 14))
        a[:, X:VX] = p @ P[:3, :3].T + P[:3, 3]
        go = p @ (P - old)[:3, :3].T + (P - old)[:3, 3]
        a[:, VX:MUCH] = v @ P[:3, :3].T + (go / dt if dt > 0 else 0)
        a[:, MUCH], a[:, WIDE], a[:, KIND], a[:, FROM] = much, wide, self._number(c.kind), n
        a[:, NOT], a[:, EXIT] = 1 << n, way                             # it does not fall back into the same one
        return a

    def _number(self, kind):
        if kind not in self._names:
            if kind.name in [q.name for q in self._names]:
                raise ValueError(f"Two materials are called {kind.name}")
            self._names.append(kind)
        return self._names.index(kind)

    def _pour(self, places, dt):
        out = []
        for n, (s, q) in enumerate(zip(self.sources, list(places) + [None] * len(self.sources))):
            if q is None or q[0] is None or dt <= 0:
                continue
            at, rate = q
            rate = float(np.nan_to_num(rate, nan=0.0, posinf=0.0, neginf=0.0))
            kind = kind_of(s.kind)
            much = rate * dt / kind.swell
            if rate == 0:
                continue
            if s.into is not None:
                c = self.containers[s.into]
                if much > 0:
                    self.given += much - c.lay(much, kind)
                else:
                    have = float(c.M.sum())
                    much = min(-much, have)
                    if much > 0:
                        c.M = c.M * (1 - much / have)
                        c._still = False
                        self.away += much
                continue
            if much < 0:
                continue
            at = np.asarray(at, float)
            M = np.eye(4)
            if at.shape == (4, 4):
                M = at
            else:
                M[:3, 3] = at.reshape(-1)[:3]
            if not np.isfinite(M).all():
                continue
            m = max(1, min(9, round(s.width / 0.1)))
            a = np.zeros((m, 14))
            y = (np.arange(m) + 0.5) / m - 0.5
            a[:, X:VX] = M[:3, 3] + np.outer(y * s.width, M[:3, 1])
            a[:, VX:MUCH] = M[:3, 0] * s.speed
            a[:, MUCH], a[:, WIDE], a[:, KIND], a[:, FROM] = much / m, s.width / m, self._number(kind), -1 - n
            self.given += much
            out.append(a)
        return out

    def _fly(self, new, dt):
        air = self.air
        if new:
            new = np.concatenate(new)
            i = np.floor(new[:, X:VX] * 1000).astype(np.int64)
            late = soil.noise(i[:, 0] + 31 * i[:, 2], i[:, 1] + round(self.t * 1000), 3).astype(np.float64)
            new[:, BORN], new[:, FALLS] = self.t, late * dt             # it left during the picture, not all at its end
            air = np.concatenate([air, new])
        if not len(air):
            self.air = air
            return
        air = air.copy()
        old = air[:, FALLS]
        dts = np.where(air[:, BORN] == self.t, old, dt) if len(air) else old
        a, v = air[:, X:VX].copy(), air[:, VX:MUCH].copy()
        gone = np.zeros(len(air), bool)
        kinds = air[:, KIND].astype(np.int64)
        fall = float(np.abs(v[:, 2]).max() + G * dt + np.hypot(v[:, 0], v[:, 1]).max()) * dt
        n = min(max(2, math.ceil(fall / 0.25)), 8)
        q = (np.arange(n + 1) / n)[:, None, None] * dts[:, None]
        P = a + v * q
        P[..., 2] -= G / 2 * q[..., 0] ** 2                             # (n + 1, parcels, 3)
        lo, hi = P.min((0, 1)), P.max((0, 1))
        when, who = np.full(len(air), np.inf), np.full(len(air), -1)    # what each one meets first, and where in it
        col, place, speed = np.full(len(air), -1), a.copy(), v.copy()
        share = 1 - dts / dt * (1 - np.arange(n + 1)[:, None] / n)      # how much of the picture has gone by
        for m, c in enumerate(self.containers):
            if c.place is None or not c.shown:
                continue
            mid, r = c.place[:3, :3] @ c.shape.middle + c.place[:3, 3], c.shape.size
            if (mid + r < lo).any() or (mid - r > hi).any():
                continue
            self._meet(m, c, P, share, dt, air, (when, who, col, place, speed))
        for m in np.unique(who):
            if m < 0:
                continue
            c = self.containers[m]
            for k in np.unique(kinds[(who == m) & (col >= 0)]):
                hit = np.flatnonzero((who == m) & (col >= 0) & (kinds == k))
                q = place[hit]
                wide = min(max(float(air[hit, WIDE].max()), 0.2, float(np.ptp(q[:, :2], 0).max()) / 2), 1.0)
                c._drop(col[hit] % c.view.nx, col[hit] // c.view.nx, air[hit, MUCH], self._names[k], wide)
                gone[hit] = True
        off = (who >= 0) & (col < 0)                                    # it hit something from outside: on from there
        # the ground
        end = np.where(off[:, None], place, P[-1])
        rolling = None
        left = np.flatnonzero(~gone)
        if len(left):
            z = self.height(end[left, 0], end[left, 1])
            hit = left[end[left, 2] <= z]
            if len(hit):
                p0, p1 = P[0][hit], end[hit]
                z0, z1 = self.height(p0[:, 0], p0[:, 1]), z[end[left, 2] <= z]
                f = np.clip((p0[:, 2] - z0) / np.maximum((p0[:, 2] - z0) - (p1[:, 2] - z1), 1e-9), 0, 1)
                x, y = (p0 + (p1 - p0) * f[:, None])[:, :2].T
                landed = air[hit]
                rolling = self._break_off(x, y, landed)
                self._land(x, y, z1, landed, kinds[hit])
                gone[hit] = True
            lost = left[(end[left, 2] < -1e5) & ~gone[left]]            # over the edge of the world: no ground there
            if len(lost):
                self.away += float(air[lost, MUCH].sum())
                gone[lost] = True
        air[:, X:VX] = end
        air[:, VZ] -= G * dts
        if off.any():
            air[off, VX:MUCH] = speed[off]
            fresh = off & (air[:, EXIT] < 16)
            air[fresh, EXIT] += 16                                      # (a stream of its own from now on)
            count = np.where(air[off, BORN] == self.t, 0, air[off, FALLS]) + 1
            air[off, FALLS] = count                                     # caught in a corner for good: let it through
            air[off, NOT] += np.where(count > 150, 2.0 ** who[off], 0)
        air[air[:, BORN] == self.t, FALLS] *= off[air[:, BORN] == self.t]
        self.air = air[~gone]
        if rolling is not None:
            self.air = np.concatenate((self.air, rolling))
        if self.wet:
            self.wet = tuple(w for w in self.wet if self.t - w[4, 0] < 5.0)

    def _break_off(self, x, y, landed):
        """A clod hitting a flank gives up part of its volume to a short downhill hop.
        Mark that part in EXIT above the wall deflection codes so it lands only once more.
        The field handles sliding and the final angle of repose."""
        granular = np.array([not k.runs and k.lumps > 0 for k in self._names])
        ids = np.flatnonzero(granular[landed[:, KIND].astype(int)] & (landed[:, EXIT] < 32)
                             & (landed[:, VZ] < -0.5) & (landed[:, MUCH] > 1e-5))
        if not len(ids):
            return None
        x, y = x[ids], y[ids]
        d = self.ground.f.cell if self.ground is not None else self.cell
        left, right, back, front = self.height(np.stack([x - d, x + d, x, x]), np.stack([y, y, y - d, y + d]))
        down = np.stack([left - right, back - front], 1) / (2 * d)
        slope = np.linalg.norm(down, axis=1)
        use = slope > 0.12
        if not use.any():
            return None
        ids, x, y = ids[use], x[use], y[use]
        roll = landed[ids]
        speed = np.minimum(-roll[:, VZ] * 0.24, 1.15)
        roll[:, MUCH] *= np.minimum(0.35, 0.15 + 0.25 * slope[use])
        landed[ids, MUCH] -= roll[:, MUCH]
        roll[:, X], roll[:, Y], roll[:, Z] = x, y, self.height(x, y) + 0.015
        roll[:, VX:VZ] = down[use] * (speed / slope[use])[:, None]
        roll[:, VZ] = 0.45 * speed
        roll[:, WIDE] *= 0.6
        roll[:, EXIT] += 32
        roll[:, BORN] = self.t
        return roll

    def _land(self, x, y, z, air, kinds):
        for k in np.unique(kinds):
            m = kinds == k
            kind, much = self._names[k], air[m, MUCH]
            if kind.liquid:
                self.away += float(much.sum())
                self.wet += (np.stack([x[m], y[m], z[m], much, np.full(len(much), self.t)]),)
            else:
                to = self.ground if self.ground is not None else self.heap(kind)
                to.pour(x[m], y[m], much, np.maximum(air[m, WIDE] * 2, 0.3))

    def _meet(self, m, c, P, share, dt, air, first):
        """The way of the parcels through one container's grid, from cell to cell: down onto what lies in it, or against a wall
        – from inside it drops there, from outside it falls off. Writes into ``first`` what comes before what it holds."""
        when, who, col, place, speed = first
        V, S, g = c.view, c.shape, c.shape.grid
        T, old = c.place[:3, :3] @ S.B.T, c._before
        u = ((P - c.place[:3, 3]) @ T - g.o) / g.d
        if old is not None and not np.array_equal(old, c.place):        # it moves meanwhile: seen from it
            w = ((P - old[:3, 3]) @ (old[:3, :3] @ S.B.T) - g.o) / g.d
            u = w + (u - w) * share[..., None]
        size = np.array(g.n)
        near = np.flatnonzero((u.min(0) < size).all(1) & (u.max(0) > 0).all(1) & (air[:, NOT].astype(np.int64) >> m & 1 == 0))
        if not len(near):
            return
        u = u[:, near]
        n = len(u) - 1
        sub = min(max(1, math.ceil(float(np.abs(np.diff(u, axis=0)).max()) * 1.001)), 200)
        f = (np.arange(sub) / sub)[None, :, None, None]
        U = np.concatenate([(u[:-1, None] * (1 - f) + u[1:, None] * f).reshape(n * sub, len(near), 3), u[-1:]])
        K = np.floor(U).astype(np.int64)
        A, B = K[:-1], K[1:]
        shut, axis = np.zeros(A.shape[:2], bool), np.zeros(A.shape[:2], np.int8)
        now = A.copy()
        n1, n2 = g.n[1:]
        for ax, face in enumerate(self._faces(c)):                      # one axis after the other: no corner to slip through
            low = now.copy()
            low[..., ax] = np.minimum(A[..., ax], B[..., ax])
            go = (A[..., ax] != B[..., ax]) & ((low >= 0) & (low < size)).all(-1) & ~shut
            at = low[go]
            hit = np.zeros(shut.shape, bool)
            hit[go] = face[(at[:, 0] * n1 + at[:, 1]) * n2 + at[:, 2]]
            shut |= hit
            axis[hit] = ax
            now[..., ax] = B[..., ax]
        i, j = B[..., V.a0], B[..., V.a1]
        on = (i >= 0) & (j >= 0) & (i < V.nx) & (j < V.ny)
        flat = np.where(on, j * V.nx + i, 0)
        on &= ~V.void.reshape(-1)[flat]
        floor = np.where(V.void, 0.0, V.floor).reshape(-1)
        top = floor + ((c.M + c._coat()) * c.loose / V.area).reshape(-1)
        z = V.sign * (U[..., V.ax] * g.d[V.ax] + g.o[V.ax])
        down = on & (z[1:] <= top[flat]) & (z[1:] >= floor[flat] - 1e-9)
        met = shut | down
        some = met.any(0)
        if not some.any():
            return
        k = np.argmax(met, 0)
        q = np.arange(len(near))
        t = (k + 1) / sub
        some &= (t < when[near] - 1e-9) | ((np.abs(t - when[near]) <= 1e-9) & np.array(
            [w >= 0 and S.size < self.containers[w].shape.size for w in who[near]]))
        if not some.any():
            return
        k, q, near, t = k[some], q[some], near[some], t[some]
        land, spot = down[k, q], np.where(down[k, q], flat[k, q], 0)
        # against a wall: is it inside there?
        a = A[k, q]
        ok = (a[:, V.a0] >= 0) & (a[:, V.a1] >= 0) & (a[:, V.a0] < V.nx) & (a[:, V.a1] < V.ny)
        mine = np.where(ok, a[:, V.a1] * V.nx + a[:, V.a0], 0)
        ok &= ~V.void.reshape(-1)[mine]
        h, ax = z[k, q], axis[k, q]
        up = (ax == V.ax) & ((B[k, q, V.ax] - a[:, V.ax]) * V.sign > 0)
        low = (a >= 0).all(1) & (a < size).all(1)
        held = np.zeros(len(a), bool)
        held[low] = S.K[tuple(a[low].T)]
        sky = np.isinf(V.roof.reshape(-1)[mine])
        ok &= held | (sky & ~up & (h >= floor[mine] - 0.55 * V.dz))
        spot, land = np.where(land, spot, mine), land | ok
        when[near], who[near], col[near] = t, m, np.where(land, spot, -1)
        s0 = np.minimum((k + (land * 1)) / sub, n)                      # the last place where it was free
        e = np.minimum(s0.astype(np.int64), n - 1)
        x = P[e, near] + (P[e + 1, near] - P[e, near]) * (s0 - e)[:, None]
        go = np.zeros((len(near), 3))
        if old is not None and dt > 0:                                  # as fast as the wall there …
            go = ((x - c.place[:3, 3]) @ c.place[:3, :3] @ (c.place - old)[:3, :3].T + (c.place - old)[:3, 3]) / dt
        n_ = T[:, ax].T * -np.sign(B[k, q, ax] - a[np.arange(len(k)), ax])[:, None]     # … and a little back from it
        lies = n_[:, 2] > 0.3                                           # on a roof: off it, over its nearer side
        flatway = T.T * (1, 1, 0)
        long_ = np.linalg.norm(flatway, axis=1) * (S.hi - S.lo) + (np.linalg.norm(flatway, axis=1) < 0.5) * 1e6
        side = flatway[int(np.argmin(long_))]
        side = side / max(np.linalg.norm(side), 1e-9)
        mid = c.place[:3, :3] @ S.middle + c.place[:3, 3]
        way = np.where((x - mid) @ side >= 0, 1.0, -1.0)[:, None] * side
        fall = np.minimum(air[near, VZ], 0)
        back = go + n_ * 0.3
        back[:, 2] = np.where(np.abs(n_[:, 2]) > 0.3, go[:, 2], fall)
        half = float(np.sort(S.hi - S.lo)[1]) / 2
        speed[near] = np.where(lies[:, None], go + way * (1.5 + 0.3 * half), back)
        free = (U[k, q] * g.d + g.o) @ T.T + c.place[:3, 3]             # (beside the wall as it stands at the picture's end)
        place[near] = np.where(land[:, None], x, free + n_ * np.where(lies, 0.03, 0.005)[:, None])

    @staticmethod
    def _faces(c):
        """What the container's mesh shuts now, per axis, flat: without the lids that are open."""
        S, open_ = c.shape, tuple(o > 0.05 for o in c.gate)
        kept = S.__dict__.setdefault("_faces", {})
        if open_ not in kept:
            out = []
            for ax, b in enumerate(S.grid.block):
                pad = [(0, 0)] * 3
                pad[ax] = (0, 1)
                f = np.pad(b, pad).reshape(-1)
                for o, q in zip(open_, S.lid_faces):
                    if o:
                        f[q[ax]] = False
                out.append(f)
            kept[open_] = out
        return kept[open_]

    # ---- for drawing
    def streams(self):
        """Statistics by birth time, not connected surfaces: a list of ``Stream``."""
        out = []
        A = self.air
        for src, way in np.unique(A[:, (FROM, EXIT)], axis=0) if len(A) else ():
            a = A[(A[:, FROM] == src) & (A[:, EXIT] == way)]
            born, k = np.unique(a[:, BORN], return_inverse=True)
            k, n = k.reshape(-1), len(born)
            w = np.bincount(k, a[:, MUCH], n)
            at = np.stack([np.bincount(k, a[:, MUCH] * a[:, q], n) for q in (X, Y, Z)], 1) / w[:, None]
            v = np.stack([np.bincount(k, a[:, MUCH] * a[:, q], n) for q in (VX, VY, VZ)], 1) / w[:, None]
            d = a[:, X:VX] - at[k]
            go = v[k] / np.maximum(np.linalg.norm(v[k], axis=1), 1e-9)[:, None]
            d = d - (d * go).sum(1)[:, None] * go                       # square to the way it goes
            C = np.stack([np.bincount(k, a[:, MUCH] * d[:, p] * d[:, q], n) for p in range(3) for q in range(3)], 1) / w[:, None]
            _e, vec = np.linalg.eigh(C.reshape(n, 3, 3))
            across = vec[:, :, 2]
            across = across * np.where(across @ across[0] < 0, -1, 1)[:, None]
            t = (d * across[k]).sum(1)
            hi, lo = np.full(n, -np.inf), np.full(n, np.inf)
            np.maximum.at(hi, k, t + a[:, WIDE] / 2)
            np.minimum.at(lo, k, t - a[:, WIDE] / 2)
            wide, speed = hi - lo, np.linalg.norm(v, axis=1)
            kind = self._names[int(a[-1, KIND])]
            much = w * kind.swell
            gap = np.diff(born, prepend=np.nan)
            step = np.nanmin(gap) if n > 1 else 0.04
            thick = np.minimum(much / np.maximum(wide * speed * step, 1e-9), wide / 2)
            o = np.argsort(-born)
            out.append(Stream(int(src), kind, at[o], across[o], wide[o], thick[o], speed[o], much[o], born[o]))
        return out


class Film:
    """A ``World`` along an animation: ``path[k]`` = the ``Frame`` of picture k. Played, jumped to or gone back to: the same, to the last
    bit. States are kept every ``every`` pictures; past ``limit_mb`` every second one of them goes."""

    def __init__(self, world: World, path, fps=25.0, every=5, limit_mb=150):
        self.world, self.fps, self.every, self.limit = world, max(float(fps), 0.01), max(int(every), 1), limit_mb
        self.path = [self._copy(p) for p in path]
        self.zero = world.keep()
        self.k = None
        self.marks: dict = {}

    @staticmethod
    def _copy(p):
        return Frame([_place(m) for m in p.bodies], [None if g is None else tuple(g) for g in p.gates or []],
                     [_place(m) for m in p.tools],
                     [None if s is None or s[0] is None else (np.array(s[0], float), float(s[1]))
                      for s in p.sources])

    @staticmethod
    def _same(p, q):
        def mats(a, b):
            return len(a) == len(b) and all((x is None) == (y is None) and (x is None or np.array_equal(x, y))
                                            for x, y in zip(a, b))
        return (mats(p.bodies, q.bodies) and mats(p.tools, q.tools) and p.gates == q.gates
                and mats([s and s[0] for s in p.sources], [s and s[0] for s in q.sources])
                and [s and s[1] for s in p.sources] == [s and s[1] for s in q.sources])

    def change(self, path):
        """Another movement: what comes before the first changed picture stays. Returns that picture's number."""
        new = [self._copy(p) for p in path]
        k = next((k for k, (p, q) in enumerate(zip(self.path, new)) if not self._same(p, q)), min(len(self.path), len(new)))
        self.path = new
        self.marks = {m: s for m, s in self.marks.items() if m < k}
        if self.k is not None and self.k >= k:
            self.k = None
        if not new:
            self.world.back(self.zero)
        return k

    def work(self, k, budget=None):
        """Bring everything to picture ``k``. With a ``budget`` (seconds) it stops after that and returns False: call it
        again. True = there."""
        k = min(max(int(k), 0), len(self.path) - 1)
        if k < 0:
            return True
        end = None if budget is None else time.perf_counter() + budget
        near = max((m for m in self.marks if m <= k), default=None)
        if self.k is None or self.k > k or (near is not None and near > self.k):
            if near is None:
                self.world.back(self.zero)
                self.world.step(self.path[0], 0.0)
                self.k = 0
                self._mark()
            else:
                self.world.back(self.marks[near])
                self.k = near
        first = True
        while self.k < k:
            if end is not None and not first and time.perf_counter() > end:
                return False
            first = False
            self.world.step(self.path[self.k + 1], 1.0 / self.fps)
            self.k += 1
            if self.k % self.every == 0:
                self._mark()
        return True

    def _mark(self):
        if self.k in self.marks:
            return
        self.marks[self.k] = self.world.keep()
        if len(self.marks) % 10 == 0:
            while len(self.marks) > 8 and self.memory_mb() > self.limit:
                last = max(self.marks)
                self.marks = {m: s for n, (m, s) in enumerate(sorted(self.marks.items())) if n % 2 == 0 or m == last}

    def memory_mb(self):
        """What the kept states take together (what they share counted once)."""
        seen = {}

        def add(a):
            if isinstance(a, np.ndarray):
                seen[id(a)] = a.nbytes
            elif isinstance(a, dict):
                for q in a.values():
                    add(q)
            elif isinstance(a, (tuple, list)):
                for q in a:
                    add(q)

        for s in self.marks.values():
            add(s)
        return sum(seen.values()) / 1e6
