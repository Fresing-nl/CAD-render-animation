"""A thick cable lifted from a rack and laid over a quadrant, without Blender (task 0870c). **It looks right; it is no
calculation of forces.** How to use it from the app: ``tasks/0870/LIFT-API.md``.

The cable is a chain of nodes joined by pieces that cannot stretch. It resists bending, its weight pulls it down, it
lies on **supports** (rack, rollers, groove, deck, ground, another cable) with friction, and one or more **lifts** hold
one of its metres each and carry it along a given way. ``Film`` works out the pictures one after the other from the
start shape, so the same input gives the same film to the last bit, whichever picture is asked for first.

Words and units: metres, world axes, z up; forces in weights of one metre of cable; pictures count from 0.

What decides the shape of the next picture (``_step``): the least of

    (l^3 / 2) * integral of (curvature - what is left of the start's)^2  +  height  +  a little drag

with every piece's length kept, solved by Newton on places and pulls together. What pushes back does so one-sided and stiff:

* **supports**: every piece is felt at several places on the smooth curve through the nodes. Each place keeps to the
  side of the plane between it (where it was) and the nearest point of the support, so nothing thin is ever jumped over;
* **friction**: a place that lies stays until it is pulled harder than the friction holds, then it slides;
* **the pace**: no node goes farther than ``PACE`` x what the fastest lifting point goes. When the lifting points stand
  still, nothing moves. A cable that would snap over takes its time instead;
* **the funnel** (with ``over``): every node may be no farther from its place on the quadrant's path than it can still go
  before the last lift lets go. Far from the end that says nothing; at the end the cable lies exactly on that path. Sideways
  the part for the quadrant stays with the hook sooner, before the hook's last stretch (``LAST``): it drops into the
  groove between the rims.

The start's bends stay in the cable while it lies and leave it as it moves (``FORGET``): it does not spring straight.
The length wins over everything: when lifting points are farther apart than the cable between them, the cable stays as
long as it is, leaves the hook, and ``notes`` says so.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

import numpy as np

from . import units_text as ut
from .flex_avoid import Ball, Body, Box  # noqa: F401  (Ball and Box: supports the callers and tests use)

PACE = 1.4               # a node goes at most this many times what the fastest lifting point goes in a step
SOONER = 0.6             # the funnel: a node nears its last place at this share of the hook's pace (more where it must)
LAST = 6.0               # … the hook's last stretch, in cable diameters (at least the quadrant's height; at most 0.3 of its way)
GIVE = 0.35              # … before it the cable for the quadrant is at most this far beside the hook's own way, per metre still to go
CLOSING = 0.15           # a lifting point beside the cable's metre (or its last place) is brought onto it at this pace
STEP = 0.10              # m: a lifting point goes at most this far in one step (a picture may have several)
FORGET = 1.0             # m: a moved cable loses its drawn bends over about this much of its own way
DRAG = 1.0               # weight per metre and metre moved: what a hanging cable feels (settles which way it moves)
MU = 0.6                 # friction of a support that does not say
SOLID = 2e4              # what a support pushes back with, weights of a metre of cable per metre, at every place that touches
HARD = 2e3               # … and the pace and the funnel, at every node: a support wins over both
STICK = 1e3              # … and how firmly friction holds before it slides
SKIN = 5e-4              # m: a support's push sets in over this depth
PULL = 40.0              # … but never with more than this at a node: they may hurry the cable, not force it
GUIDE = 10.0             # … and this is what guides it sideways into the groove
HOOK = 2e5               # what holds a lifting point …
CRANE = 500.0            # … with at most this
HOLD = 1e7               # … and a fixed end
MOST = 360               # nodes at most
_ITS = 14                # Newton steps at most
_MEND = 12               # … and this many more when a step that found no rest left a piece longer or shorter than
STRAIN = 4e-4            # … this share of itself: then the lengths come first, the hook, the pace and the funnel last
_DONE = 3e-5             # m: … or until nothing moves more than this
_EPS = 1e-12             # a trace of give in every length (keeps two held neighbours solvable)
OFF = 0.02               # m: a lifting point farther from the cable than this is said


# ---------------------------------------------------------------------------------------------------------------------
# what the caller gives
# ---------------------------------------------------------------------------------------------------------------------

@dataclass
class Support:
    """Something the cable lies on or must stay out of: a ``core/flex_avoid.Body`` (a box, a ball, ``Drum``, ``Rope``,
    ``Ground``, or a mesh of ``blender/flex_avoid.py``) at a place without a scale. It stands still during the film."""
    body: Body
    matrix: np.ndarray | None = None        # (4, 4); None: the body is drawn in the world
    name: str = ""
    friction: float = MU


@dataclass
class Lift:
    """One lifting point. ``way`` (F, 3): where the held point of the cable's middle line is at every picture (hook
    and gear are the caller's). ``take`` … ``let_go``: the first and the last picture it holds the cable.
    ``at``: the metre along the cable it takes; None: the one nearest to ``way[take]``."""
    way: np.ndarray
    take: int
    let_go: int
    at: float | None = None
    name: str = ""


class Ground(Body):
    """A deck, a floor or terrain: ``height`` is a number or a function (x, y arrays) -> z."""

    def __init__(self, height=0.0):
        self.flat = None if callable(height) else float(height)
        self.height = height if callable(height) else None
        self.lo = np.array([-np.inf, -np.inf, -np.inf])
        self.hi = np.array([np.inf, np.inf, np.inf if callable(height) else float(height)])

    def distance(self, pts):
        p = np.asarray(pts, dtype=float)
        n = np.zeros_like(p)
        n[:, 2] = 1.0
        if self.flat is not None:
            return p[:, 2] - self.flat, n
        e, x, y = 0.05, p[:, 0], p[:, 1]
        z = np.asarray(self.height(x, y), dtype=float)
        n[:, 0] = (self.height(x - e, y) - self.height(x + e, y)) / (2.0 * e)
        n[:, 1] = (self.height(x, y - e) - self.height(x, y + e)) / (2.0 * e)
        n /= np.sqrt((n * n).sum(axis=1))[:, None]
        return (p[:, 2] - z) * n[:, 2], n


class Drum(Body):
    """A round part about its own z: ``radius``, from ``lo`` to ``hi`` along z, all the way round or only from angle
    ``a0`` to ``a1`` (radians from its x, at most half a turn: a slice with its point on the axis)."""

    def __init__(self, radius: float, lo: float, hi: float, a0: float | None = None, a1: float | None = None):
        self.r, self.z0, self.z1 = float(radius), float(lo), float(hi)
        self.arc = None
        if a0 is not None and a1 is not None:
            if not 0.0 < a1 - a0 <= math.pi + 1e-9:
                raise ValueError("A part of a drum goes round by more than 0 and at most half a turn")
            self.arc = (0.5 * (a0 + a1), 0.5 * (a1 - a0))
        self.lo, self.hi = np.array([-self.r, -self.r, self.z0]), np.array([self.r, self.r, self.z1])

    def _round(self, q):
        """(signed distance, direction out) in the plane."""
        rho = np.hypot(q[:, 0], q[:, 1])
        n = np.where((rho > 1e-12)[:, None], q / np.maximum(rho, 1e-12)[:, None], np.array([1.0, 0.0]))
        d = rho - self.r
        if self.arc is None:
            return d, n
        mid, half = self.arc
        c, s = math.cos(mid), math.sin(mid)
        x, y = c * q[:, 0] + s * q[:, 1], c * q[:, 1] - s * q[:, 0]        # the slice about +x, folded onto y >= 0
        up = np.where(y < 0.0, -1.0, 1.0)
        y = np.abs(y)
        ex, ey = math.cos(half), math.sin(half)
        t = np.clip(x * ex + y * ey, 0.0, self.r)                          # the nearest place on the slice's flat side
        vx, vy = x - t * ex, y - t * ey
        far = np.hypot(vx, vy)
        inside = (y * ex - x * ey) <= 0.0                                  # within the slice's angle
        flat = np.maximum(far, 1e-12)
        sx, sy = np.where(far > 1e-12, vx / flat, -ey), np.where(far > 1e-12, vy / flat, ex)
        use_flat = ~inside | (inside & (d < 0.0) & (far < -d))
        ds = np.where(inside, np.where(use_flat, -far, d), far)
        nx = np.where(use_flat, np.where(inside, -sx, sx), 0.0)
        ny = np.where(use_flat, np.where(inside, -sy, sy), 0.0) * up
        out = np.stack([c * nx - s * ny, s * nx + c * ny], axis=1)
        return ds, np.where(use_flat[:, None], out, n)

    def distance(self, pts):
        p = np.asarray(pts, dtype=float)
        d, n2 = self._round(p[:, :2])
        mid, half = 0.5 * (self.z0 + self.z1), 0.5 * (self.z1 - self.z0)
        z = p[:, 2] - mid
        dz, sz = np.abs(z) - half, np.where(z < 0.0, -1.0, 1.0)
        a, b = np.maximum(d, 0.0), np.maximum(dz, 0.0)
        out = np.hypot(a, b)
        dist = np.where(out > 0.0, out, np.maximum(d, dz))
        n = np.zeros_like(p)
        o = np.maximum(out, 1e-300)
        side = d >= dz
        n[:, :2] = np.where((out > 0.0)[:, None], (a / o)[:, None] * n2, side[:, None] * n2)
        n[:, 2] = np.where(out > 0.0, b / o * sz, ~side * sz)
        return dist, n


class Rope(Body):
    """Another cable (or a hose, a rail): a line of points with a radius, standing still."""

    def __init__(self, points, radius: float):
        p = np.asarray(points, dtype=float).reshape(-1, 3)
        self.a, self.ab = p[:-1], p[1:] - p[:-1]
        self.ll = np.maximum((self.ab ** 2).sum(axis=1), 1e-18)
        self.r = float(radius)
        self.lo, self.hi = p.min(axis=0) - self.r, p.max(axis=0) + self.r

    def distance(self, pts):
        p = np.asarray(pts, dtype=float)
        best, at = np.full(len(p), np.inf), np.zeros_like(p)
        for k in range(0, len(self.a), 64):                    # (in pieces: many points x many pieces of cable)
            a, ab, ll = self.a[k:k + 64], self.ab[k:k + 64], self.ll[k:k + 64]
            v = p[:, None, :] - a[None]
            t = np.clip(np.einsum("mik,ik->mi", v, ab) / ll, 0.0, 1.0)
            w = v - t[..., None] * ab
            d2 = np.einsum("mik,mik->mi", w, w)
            j = d2.argmin(axis=1)
            m = np.arange(len(p))
            better = d2[m, j] < best
            best[better] = d2[m, j][better]
            at[better] = w[m, j][better]
        d = np.sqrt(best)
        n = np.where((d > 1e-12)[:, None], at / np.maximum(d, 1e-12)[:, None], np.array([0.0, 0.0, 1.0]))
        return d - self.r, n


def frame(centre, axis, x=None) -> np.ndarray:
    """The matrix that puts a ``Drum`` at ``centre`` with its z along ``axis`` (and its x along ``x``)."""
    z = np.asarray(axis, dtype=float)
    z = z / np.linalg.norm(z)
    x = np.eye(3)[int(np.abs(z).argmin())] if x is None else np.asarray(x, dtype=float)
    x = x - z * (x @ z)
    x = x / np.linalg.norm(x)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, np.asarray(centre, dtype=float)
    return m


def groove(wheel, cable_radius: float, width: float | None = None, rim: float | None = None, x=None,
           a0: float | None = None, a1: float | None = None, name: str = "Quadrant", friction: float = MU) -> list:
    """The supports of a quadrant, sheave or chute with a groove from a ``core/paths.Wheel`` (its ``radius`` goes to
    the cable's *middle*): the bottom and two rims. ``width`` between the rims (default 1.3 cables), ``rim`` = how far
    they stand above the bottom (default 1 cable; 0: none). ``x``, ``a0``, ``a1``: only a slice (``Drum``)."""
    r, d = float(wheel.radius) - cable_radius, 2.0 * cable_radius
    half = 0.5 * (1.3 * d if width is None else float(width))
    rim = d if rim is None else float(rim)
    m, thick = frame(wheel.centre, wheel.axis, x), 0.5 * d
    out = [Support(Drum(r, -half, half, a0, a1), m, name, friction)]
    if rim > 0.0:
        out += [Support(Drum(r + rim, half, half + thick, a0, a1), m, name, friction),
                Support(Drum(r + rim, -half - thick, -half, a0, a1), m, name, friction)]
    return out


def way(start, end, top: float, pictures: int) -> np.ndarray:
    """A crane's way for a held point (pictures, 3): up from ``start``, over at height ``top`` and down to ``end``,
    soft at both ends, the corners rounded (it already goes over while it still goes up). ``top`` is raised to the
    higher of the two."""
    a, b = np.asarray(start, dtype=float), np.asarray(end, dtype=float)
    top = max(float(top), a[2], b[2])
    up, over, down = top - a[2], float(np.hypot(*(b - a)[:2])), top - b[2]
    total = max(up + over + down, 1e-9)
    t = np.linspace(0.0, 1.0, max(int(pictures), 2))
    s = t * t * t * (t * (6.0 * t - 15.0) + 10.0) * total      # metres along the three legs

    def leg(lo, hi):
        x = np.clip((s - lo) / max(hi - lo, 1e-9), 0.0, 1.0) if hi > lo else (s >= hi).astype(float)
        return x * x * (3.0 - 2.0 * x)
    mix = 0.3 * min(up, over), 0.3 * min(over, down)
    rise, fall = leg(0.0, up + mix[0]), leg(up + over - mix[1], total)
    across = leg(up - mix[0], up + over + mix[1])
    out = a + across[:, None] * (b - a)
    out[:, 2] = a[2] + rise * up - fall * down
    return out


# ---------------------------------------------------------------------------------------------------------------------
# lines
# ---------------------------------------------------------------------------------------------------------------------

def metres(points) -> np.ndarray:
    """The metre along a line at each of its points."""
    p = np.asarray(points, dtype=float)
    return np.concatenate([[0.0], np.cumsum(np.sqrt(((p[1:] - p[:-1]) ** 2).sum(axis=1)))])


def _along(points, s, at) -> np.ndarray:
    return np.stack([np.interp(at, s, points[:, k]) for k in range(3)], axis=-1)


def _nearest(points, s, p) -> float:
    """The metre of the line's place nearest to p."""
    a, ab = points[:-1], points[1:] - points[:-1]
    t = np.clip(((p - a) * ab).sum(axis=1) / np.maximum((ab ** 2).sum(axis=1), 1e-18), 0.0, 1.0)
    j = int((((a + t[:, None] * ab) - p) ** 2).sum(axis=1).argmin())
    return float(s[j] + t[j] * (s[j + 1] - s[j]))


def bend_radii(points) -> np.ndarray:
    """(n - 2,) the radius of the circle through every three neighbours (inf: straight)."""
    p = np.asarray(points, dtype=float)
    a, b = p[1:-1] - p[:-2], p[2:] - p[1:-1]
    la, lb = np.sqrt((a * a).sum(axis=1)), np.sqrt((b * b).sum(axis=1))
    c = np.cross(a, b)
    area = np.sqrt((c * c).sum(axis=1))
    lc = np.sqrt(((a + b) ** 2).sum(axis=1))
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(area > 1e-12, la * lb * lc / (2.0 * area), np.inf)


# ---------------------------------------------------------------------------------------------------------------------
# the linear system: blocks of two nodes (three places each) and their two pulls, joined to their neighbours only
# ---------------------------------------------------------------------------------------------------------------------

def _chain_solve(A, B, r):
    """Solve a symmetric block-tridiagonal system (A (M, k, k), B[j] joins j and j + 1, r (M, k)): every second block
    is taken out at once, again and again (NumPy has no solver for a band)."""
    r = r[..., None]
    kept = []
    while len(A) > 1:
        M = len(A)
        inv = np.linalg.inv(A[1::2])
        Bl, Br = B[0::2], B[1::2]                                # odd block j: B[j - 1] to its left, B[j] to its right
        nr = len(Br)
        L = np.matmul(np.swapaxes(inv, 1, 2), np.swapaxes(Bl, 1, 2))     # inv.T @ Bl.T  (inv is symmetric)
        R = np.matmul(np.swapaxes(Br, 1, 2), inv[:nr])           # Br.T @ inv: the right neighbour's share
        kept.append((M, inv, Bl, Br, r))
        A2, r2 = A[0::2].copy(), r[0::2].copy()
        nl = len(Bl)
        Lt = np.swapaxes(L, 1, 2)                                 # Bl @ inv
        A2[:nl] -= np.matmul(Lt, np.swapaxes(Bl, 1, 2))
        r2[:nl] -= np.matmul(Lt, r[1::2])
        A2[1:1 + nr] -= np.matmul(R, Br)
        r2[1:1 + nr] -= np.matmul(R, r[1::2][:nr])
        B = -np.matmul(Lt[:nr], Br)
        A, r = A2, r2
    x = np.linalg.solve(A, r)
    for M, inv, Bl, Br, r0 in reversed(kept):
        out = np.empty((M,) + x.shape[1:])
        out[0::2] = x
        q = r0[1::2] - np.matmul(np.swapaxes(Bl, 1, 2), x[:len(Bl)])
        q[:len(Br)] -= np.matmul(Br, x[1:1 + len(Br)])
        out[1::2] = np.matmul(inv, q)
        x = out
    return x[..., 0]


# ---------------------------------------------------------------------------------------------------------------------
# the film
# ---------------------------------------------------------------------------------------------------------------------

@dataclass
class _State:
    x: np.ndarray            # (n, 3)
    e: np.ndarray            # (n - 1, S, 3) how far each place that lies has been pulled without sliding
    b: np.ndarray            # (n, 3) the drawn bend still in the cable
    lam: np.ndarray          # (n - 1,) the pull (only a start for the next step)
    on: np.ndarray           # (n - 1,) bool: the piece lies on something
    v: np.ndarray            # (n, 3) how far it went per metre of hook in the step before (where the next one starts looking)


class Film:
    """The cable at every picture.

    ``start`` (m, 3): its middle line at picture 0, as it lies there. ``radius``: the cable's own. ``supports``: list of
    ``Support``. ``lifts``: list of ``Lift``, their ways all of the same number of pictures.
    ``stiff``: the bending length (m, ``core/flex.stiff_length(diameter, slider)``), default 20 diameters.
    ``min_radius``: the smallest bend allowed (m); the cable stiffens there, and ``notes`` says where it still is tighter.
    ``ends``: "lying" or "fixed" for the start and the end of the line (fixed: place and direction stay).
    ``over``: the path the cable lies on in the end: a ``core/paths.Path`` or a line of points; ``over_at``: the metre
    of that path where the first lift's point comes to lie (default: the place nearest to where it lets go);
    ``turn``: the path runs against the cable (default: found out).

    ``points(k)``, ``work(k, budget)``, ``run()``; ``s`` = the metre of every node; ``fine(k)`` = drawn smoothly.
    Raises ``ValueError`` with a sentence for the user when the input makes no film."""

    def __init__(self, start, radius: float, supports, lifts, *, stiff: float | None = None, min_radius: float = 0.0,
                 ends=("lying", "lying"), over=None, over_at: float | None = None, turn: bool | None = None,
                 most: int = MOST):
        line = np.asarray(start, dtype=float).reshape(-1, 3)
        if len(line) < 2 or not np.isfinite(line).all():
            raise ValueError("The cable has no line to start from")
        keep = np.concatenate([[True], np.sqrt(((line[1:] - line[:-1]) ** 2).sum(axis=1)) > 1e-7])
        line = line[keep]
        self.radius = float(radius)
        if not (self.radius > 0.0 and math.isfinite(self.radius)) or len(line) < 2:
            raise ValueError("The cable needs a thickness and a length")
        sl = metres(line)
        self.length = float(sl[-1])
        self.stiff = 40.0 * self.radius if stiff is None else max(float(stiff), 4.0 * self.radius)
        self.min_radius = max(float(min_radius), 0.0)
        self.supports = list(supports)
        self.lifts = [Lift(np.asarray(lf.way, dtype=float).reshape(-1, 3), int(lf.take), int(lf.let_go), lf.at, lf.name)
                      for lf in lifts]
        if not self.lifts:
            raise ValueError("Nothing lifts the cable: give at least one lifting point")
        self.pictures = len(self.lifts[0].way)
        self.notes: list[str] = []
        for i, lf in enumerate(self.lifts):
            lf.name = lf.name or (f"Lifting point {i + 1}" if len(self.lifts) > 1 else "The lifting point")
            if len(lf.way) != self.pictures or not np.isfinite(lf.way).all():
                raise ValueError(f"{lf.name}: its way needs a place at every picture of the film")
            if not 0 <= lf.take <= lf.let_go < self.pictures:
                raise ValueError(f"{lf.name}: it takes the cable at picture {lf.take} and lets go at {lf.let_go}: that "
                                 f"does not lie in a film of {self.pictures} pictures")
            if lf.at is None:
                lf.at = _nearest(line, sl, lf.way[lf.take])
            elif not -1e-6 <= lf.at <= self.length + 1e-6:
                raise ValueError(f"{lf.name}: the cable has no metre {ut.m(lf.at, 2)}, it is {ut.m(self.length, 2)} long")
            lf.at = float(np.clip(lf.at, 0.0, self.length))
        self.fixed = tuple(e == "fixed" for e in ends)
        self._travel()
        path = self._path(over)
        self._nodes(line, sl, path, most)
        self._aim(path, over_at, turn)
        self._setup()
        self._funnel()
        zero = _State(self.x0.copy(), np.zeros((self.n - 1, self.S, 3)), self._curve(self.x0), np.zeros(self.n - 1),
                      np.zeros(self.n - 1, dtype=bool), np.zeros((self.n, 3)))
        self._done = [zero.x]
        self._state = zero
        self._gone = [np.zeros(3) for _ in self.lifts]             # what is left of each lifting point's offset
        self._first_words()

    # -- set-up -------------------------------------------------------------------------------------------------------

    def _travel(self):
        """``go`` (F,): what the fastest lifting point goes from the picture before; ``left`` (F,): until the last one
        lets go."""
        F = self.pictures
        first, self.last = min(lf.take for lf in self.lifts), max(lf.let_go for lf in self.lifts)
        self.go = np.zeros(F)
        for lf in self.lifts:                                     # a hook that comes empty moves nothing
            d = np.sqrt(((lf.way[1:] - lf.way[:-1]) ** 2).sum(axis=1))
            d[:lf.take] = 0.0
            self.go[1:] = np.maximum(self.go[1:], d)
        self.go[:first + 1] = 0.0
        total = np.cumsum(self.go)
        self.left = np.maximum(total[self.last] - total, 0.0)

    def _path(self, over):
        if over is None:
            return None
        if hasattr(over, "points"):
            if not getattr(over, "ok", True):
                raise ValueError(over.problem or "The path over the quadrant cannot be")
            over = over.points
        p = np.asarray(over, dtype=float).reshape(-1, 3)
        p = p[np.concatenate([[True], np.sqrt(((p[1:] - p[:-1]) ** 2).sum(axis=1)) > 1e-7])] if len(p) > 1 else p
        if len(p) < 2 or not np.isfinite(p).all():
            raise ValueError("The path over the quadrant has no line")
        return p

    def _nodes(self, line, sl, path, most):
        """Where along the cable the nodes lie: a node at every lifting point, evenly between them, close enough for
        the tightest bend there is."""
        tight = [r for r in (self.min_radius, 0.6 * self.stiff) if r > 0.0]
        for p in (line, path):
            if p is not None and len(p) > 2:
                r = bend_radii(_along(p, metres(p), np.linspace(0.0, metres(p)[-1], 200)))
                tight.append(max(float(r.min()), 6.0 * self.radius))
        h = max(0.1 * min(tight), 1.2 * self.radius, self.length / max(int(most) - 2 * len(self.lifts), 12))
        h = min(h, self.length / 12.0)
        marks = [0.0] + sorted(lf.at for lf in self.lifts) + [self.length]
        cuts = [marks[0]]
        for m in marks[1:-1]:
            if m - cuts[-1] > 0.3 * h and marks[-1] - m > 0.3 * h:
                cuts.append(m)
        cuts.append(marks[-1])
        self.s = np.concatenate([np.linspace(a, b, max(int(math.ceil((b - a) / h - 1e-9)), 1), endpoint=False)
                                 for a, b in zip(cuts[:-1], cuts[1:])] + [np.array([self.length])])
        self.n = len(self.s)
        for lf in self.lifts:                                     # (two lifts closer than a node: the nearest node)
            lf.node = int(np.abs(self.s - lf.at).argmin())
        self.x0 = _along(line, sl, self.s)
        self.h = np.diff(self.s)
        self.rest0 = np.sqrt(((self.x0[1:] - self.x0[:-1]) ** 2).sum(axis=1))      # (a chord is a hair under its arc)
        self.S = max(int(math.ceil(float(self.h.max()) / max(0.6 * self.radius, 0.012))), 2)
        self.S = min(self.S, 12)

    def _aim(self, path, over_at, turn):
        """Where every node lies in the end (nan: the path does not reach that far)."""
        self.goal = None
        if path is None:
            return
        lead = self.lifts[0]
        sp = metres(path)
        where = _nearest(path, sp, lead.way[lead.let_go]) if over_at is None else float(over_at)
        tries = []
        for back in ((False, True) if turn is None else (bool(turn),)):
            at = where + (self.s - lead.at) * (-1.0 if back else 1.0)
            y = _along(path, sp, at)
            y[(at < -1e-6) | (at > sp[-1] + 1e-6)] = np.nan
            ok = np.isfinite(y[:, 0])
            away = np.sqrt(((y - self.x0)[ok] ** 2).sum(axis=1)).max() if ok.any() else np.inf
            tries.append((away, back, y, ok))
        away, self.turned, self.goal, self.aimed = min(tries, key=lambda t: t[0])
        i, j = np.flatnonzero(self.aimed)[[0, -1]]
        self.over_metres = float(self.s[i]), float(self.s[j])     # the stretch of the cable that lies on the path
        self.path_short = sp[-1] - float(self.s[j] - self.s[i])

    def _funnel(self):
        """How the cable comes to its last place: ``slope`` (n,) = the share of the hook's pace a node needs, ``across``
        (n, 3) = sideways of the groove, ``early`` (n,) = how much sooner it is there that way (m of the hook's way)."""
        self.pace = PACE
        if self.goal is None:
            return
        near = np.zeros(self.n, dtype=bool)
        y = np.nan_to_num(self.goal)
        for i, sup in enumerate(self.supports):
            if not isinstance(sup.body, Ground):
                near |= self.aimed & (self._ask(i, y, 5.0 * self.radius)[0] < 5.0 * self.radius)
        total = float(self.left[0])
        self.need = np.where(self.aimed, np.sqrt(((y - self.x0) ** 2).sum(axis=1)), 0.0) / max(total, 1e-9)
        # a lifting point goes its own way: the cable round it must be allowed as far from its place as the hook is
        most = SOONER
        for lf in self.lifts:
            near[lf.node] |= self.aimed[lf.node]
            if self.aimed[lf.node]:
                k = np.arange(lf.take, lf.let_go + 1)
                k = k[self.left[k] > 1e-6]
                away = np.sqrt(((lf.way[k] - lf.way[lf.let_go]) ** 2).sum(axis=1))
                most = max(most, float((away / self.left[k]).max(initial=0.0)))
        self.slope = 1.08 * np.maximum(self.need, most)
        tall = float(np.ptp(y[near][:, 2])) if near.any() else 0.0
        last = min(max(2.0 * LAST * self.radius, tall), 0.3 * total)
        gap = np.abs(self.s[:, None] - self.s[near][None]).min(axis=1) if near.any() else np.full(self.n, np.inf)
        t = np.clip(1.0 - gap / max(2.0 * last, 8.0 * self.radius), 0.0, 1.0)
        self.with_hook = t * t * (3.0 - 2.0 * t)
        self.early = last * self.with_hook
        lead = self.lifts[0]
        k = max(int(np.searchsorted(-self.left, -last)), lead.take)
        down = lead.way[min(k, lead.let_go)] - lead.way[lead.let_go]
        down = down if float(down @ down) > 1e-12 else np.array([0.0, 0.0, 1.0])
        way = np.gradient(y, axis=0)
        a = np.cross(way, down / np.sqrt(down @ down))
        size = np.sqrt((a * a).sum(axis=1))
        ok = size > 0.2 * np.sqrt((way * way).sum(axis=1))       # (a cable that comes along itself has no sideways)
        self.across = np.where(ok[:, None], a / np.maximum(size, 1e-12)[:, None], 0.0)

    def _first_words(self):
        for a, la in enumerate(self.lifts):
            for lb in self.lifts[a + 1:]:
                k0, k1 = max(la.take, lb.take), min(la.let_go, lb.let_go)
                if k1 < k0:
                    continue
                d = np.sqrt(((la.way[k0:k1 + 1] - lb.way[k0:k1 + 1]) ** 2).sum(axis=1))
                k, room = int(d.argmax()), abs(self.s[la.node] - self.s[lb.node])
                if d[k] > room + 0.005:
                    self.notes.append(f"{la.name} and {lb.name} go {ut.m(d[k], 2)} apart at picture {k0 + k}, the cable "
                                      f"between them is {ut.m(room, 2)} long: keep them closer together")
        for i, sup in enumerate(self.supports):
            for lf in self.lifts:
                p = lf.way[lf.take:lf.let_go + 1]
                deep = np.maximum(self.radius - self._ask(i, p, self.radius)[0], 0.0)
                allowed = max(deep[0], deep[-1]) + 0.1 * self.radius
                if deep.max() > allowed:
                    self.notes.append(f"{lf.name} carries the cable {ut.mm(deep.max())} into {sup.name or 'a support'} at picture "
                                      f"{lf.take + int(deep.argmax())}: lift it higher before it goes over")
        if self.goal is None:
            return
        far = int(np.where(self.aimed, self.need, 0.0).argmax())
        if self.need[far] > 0.95 * PACE:
            self.pace = 1.15 * float(self.need[far])
            self.notes.append(f"Metre {ut.m(self.s[far], 1)} of the cable has {ut.m(self.need[far] * self.left[0], 1)} to go "
                              f"to its place over the quadrant and the hook goes only {ut.m(self.left[0], 1)}: the cable "
                              "goes faster than the hook. Lift higher, or lay the cable closer")
        for lf in self.lifts:
            y = self.goal[lf.node]
            d = float(np.sqrt(((y - lf.way[lf.let_go]) ** 2).sum()))
            if np.isfinite(d) and d > 0.25:
                self.notes.append(f"{lf.name} lets go {ut.m(d, 2)} from where its metre of the cable lies over the "
                                  "quadrant; it is brought there on the way")
        for i, word in ((0, "start"), (self.n - 1, "end")):
            if self.fixed[0 if i == 0 else 1] and self.aimed[i]:
                d = float(np.sqrt(((self.goal[i] - self.x0[i]) ** 2).sum()))
                if d > OFF:
                    self.notes.append(f"The cable is fixed at its {word}, but the path over the quadrant has that place "
                                      f"{ut.m(d, 2)} away: the two do not fit together")
        bad = max(self._probe(self.goal), default=0.0)
        if bad > 0.01:
            self.notes.append(f"The path over the quadrant runs {ut.mm(bad)} through a support: the cable stays outside it")

    def _probe(self, line) -> list:
        """How deep the cable would lie in each support (m, 0: outside) on this line."""
        p = line[np.isfinite(line[:, 0])]
        if len(p) < 2:
            return [0.0] * len(self.supports)
        t = (np.arange(self.S) + 0.5) / self.S
        p = self._smooth(p, t).reshape(-1, 3)
        return [max(0.0, float((self.radius - self._ask(i, p)[0]).max(initial=0.0))) for i in range(len(self.supports))]

    def deepest(self, k: int) -> list:
        """How deep the cable lies in each support at picture ``k`` (m; 0: outside)."""
        return self._probe(self.points(k))

    @staticmethod
    def _smooth(x, t):
        """The smooth curve through the nodes at shares ``t`` of every piece: (n - 1, S, 3)."""
        d2 = np.zeros_like(x)
        d2[1:-1] = x[2:] - 2.0 * x[1:-1] + x[:-2]
        bump = -0.25 * (d2[1:] + d2[:-1])[:, None, :] * (t * (1.0 - t))[None, :, None]
        return x[:-1, None, :] * (1.0 - t)[None, :, None] + x[1:, None, :] * t[None, :, None] + bump

    def _setup(self):
        n, h = self.n, self.h
        half = 0.5 * (h[1:] + h[:-1])
        self.cf = np.zeros((3, n - 2))                            # the bend at a node from it and its two neighbours
        self.cf[0], self.cf[2] = 1.0 / (h[:-1] * half), 1.0 / (h[1:] * half)
        self.cf[1] = -(self.cf[0] + self.cf[2])
        self.k_bend = self.stiff ** 3 * half
        self.lump = np.zeros(n)
        self.lump[:-1] += 0.5 * h
        self.lump[1:] += 0.5 * h
        self.t = (np.arange(self.S) + 0.5) / self.S
        self._places = []
        for sup in self.supports:
            m = None if sup.matrix is None else np.asarray(sup.matrix, dtype=float).reshape(4, 4)
            self._places.append(None if m is None else (m[:3, :3], m[:3, 3]))

    def _curve(self, x):
        b = np.zeros_like(x)
        b[1:-1] = self.cf[0][:, None] * x[:-2] + self.cf[1][:, None] * x[1:-1] + self.cf[2][:, None] * x[2:]
        return b

    def _ask(self, i, pts, within=None):
        """Support i at world points: (distance to its surface, direction out). ``within``: farther points say inf."""
        body, place = self.supports[i].body, self._places[i]
        q = pts if place is None else (pts - place[1]) @ place[0]
        if within is None:
            d, u = body.distance(q)
        else:
            near = np.flatnonzero(((q >= body.lo - within) & (q <= body.hi + within)).all(axis=1))
            d, u = np.full(len(q), np.inf), np.zeros_like(q)
            if len(near):
                d[near], u[near] = body.distance(q[near])
        return d, u if place is None else u @ place[0].T

    # -- pictures -----------------------------------------------------------------------------------------------------

    def work(self, k: int, budget: float | None = None) -> bool:
        """Work towards picture ``k``: True when it is there. ``budget`` (s): stop after that (at least one picture)."""
        k = min(max(int(k), 0), self.pictures - 1)
        t = time.perf_counter()
        while len(self._done) <= k:
            self._picture(len(self._done))
            if budget is not None and time.perf_counter() - t > budget:
                break
        return len(self._done) > k

    def run(self) -> "Film":
        self.work(self.pictures - 1)
        return self

    def points(self, k: int) -> np.ndarray:
        """(n, 3) the cable's nodes at picture ``k`` (metres along the cable: ``s``)."""
        k = min(max(int(k), 0), self.pictures - 1)
        self.work(k)
        return self._done[k]

    def all(self) -> np.ndarray:
        """(F, n, 3)."""
        self.run()
        return np.stack(self._done)

    def at(self, k: int, s) -> np.ndarray:
        """The place(s) of metre ``s`` at picture ``k`` (where a sling or a grip holds)."""
        return _along(self.points(k), self.s, s)

    def fine(self, k: int, per: int = 4) -> np.ndarray:
        """The smooth curve through the nodes, ``per`` points a piece ((n - 1) * per + 1, 3): what is drawn."""
        x = self.points(k)
        return np.concatenate([self._smooth(x, np.arange(per) / per).reshape(-1, 3), x[-1:]])

    def bend(self, k: int) -> tuple:
        """(the smallest bend radius at picture ``k``, the metre it is at)."""
        r = bend_radii(self.points(k))
        j = int(r.argmin())
        return float(r[j]), float(self.s[j + 1])

    def off(self, k: int) -> list:
        """How far the cable is from each lifting point that holds it at picture ``k`` (m; None: does not hold)."""
        return [float(np.sqrt(((self.points(k)[lf.node] - self._held(i, k)) ** 2).sum()))
                if lf.take <= k <= lf.let_go else None for i, lf in enumerate(self.lifts)]

    def words(self) -> list:
        """All that is to be said about this film, in sentences (works it out to the end)."""
        self.run()
        out = list(self.notes)
        worst = min(((*self.bend(k), k) for k in range(self.pictures)), key=lambda t: t[0])
        if self.min_radius > 0.0 and worst[0] < 0.98 * self.min_radius:
            out.append(f"The cable bends to a radius of {ut.m(worst[0], 2)} at metre {ut.m(worst[1], 1)}, picture {worst[2]}: the "
                       f"smallest allowed is {ut.m(self.min_radius, 2)}")
        for i, lf in enumerate(self.lifts):
            d = [self.off(k)[i] or 0.0 for k in range(lf.take, lf.let_go + 1)]
            j = int(np.argmax(d))
            if d[j] > OFF:
                out.append(f"{lf.name} pulls the cable tight: at picture {lf.take + j} the cable stays {ut.mm(d[j])} behind it. "
                           "Give the cable more length, or let its ends lie loose")
        return out

    def _held(self, i, k):
        """Where lifting point i wants the cable at picture k (its way + what is left of its offset)."""
        return self._holds[k][i] if getattr(self, "_holds", None) and k in self._holds else self.lifts[i].way[k]

    def _picture(self, k: int):
        st, go = self._state, float(self.go[k])
        if not hasattr(self, "_holds"):
            self._holds = {}
        done_with = self.goal is not None and k > self.last
        if go <= 0.0 or done_with:
            self._holds[k] = self._holds.get(k - 1, [lf.way[k] for lf in self.lifts])
            if self.goal is not None and k == self.last:
                self._land(st)
            self._done.append(st.x)
            return
        parts = max(int(math.ceil(go / STEP - 1e-9)), 1)
        for j in range(1, parts + 1):
            f = j / parts
            left = float(self.left[k] + (1.0 - f) * go)
            pins = []
            for i, lf in enumerate(self.lifts):
                # it takes the cable where the cable is; the offset is closed on the way
                here = lf.way[k - 1] + f * (lf.way[k] - lf.way[k - 1])
                before = lf.way[k - 1] + (j - 1) / parts * (lf.way[k] - lf.way[k - 1])
                if not lf.take < k <= lf.let_go:
                    continue
                if k == lf.take + 1 and j == 1:
                    self._gone[i] = st.x[lf.node] - before
                aim = np.zeros(3)
                if self.goal is not None and self.aimed[lf.node]:
                    aim = self.goal[lf.node] - lf.way[lf.let_go]
                gap = aim - self._gone[i]
                d, can = float(np.sqrt(gap @ gap)), CLOSING * go / parts
                if self.goal is not None and self.aimed[lf.node] and left < d / CLOSING:
                    can = max(can, d * go / parts / (left + go / parts))     # … in time for the end
                self._gone[i] = aim if d <= can else self._gone[i] + gap * (can / d)
                pins.append((lf.node, here + self._gone[i]))
            st = self._step(st, pins, go / parts, left)
        self._holds[k] = [lf.way[k] + self._gone[i] for i, lf in enumerate(self.lifts)]
        self._state = st
        if self.goal is not None and k == self.last:
            self._land(st)
        self._done.append(st.x)

    def _land(self, st):
        """The last hundredth: what lies on the path lies exactly on it."""
        gap = np.where(self.aimed[:, None], np.nan_to_num(self.goal) - st.x, 0.0)
        worst = float(np.sqrt((gap ** 2).sum(axis=1)).max())
        if worst > OFF:
            j = int((gap ** 2).sum(axis=1).argmax())
            self.notes.append(f"In the end the cable lies {ut.mm(worst)} from the path over the quadrant at metre "
                              f"{ut.m(self.s[j], 1)}: something held it on the way. Lift it higher, hold it at two places "
                              "wide apart, or give it more length")
            return
        st.x = st.x + gap

    # -- one step -----------------------------------------------------------------------------------------------------

    def _step(self, st: _State, pins, go: float, left: float) -> _State:
        n, S, t, r = self.n, self.S, self.t, self.radius
        x0, x, lam = st.x, st.x + st.v * go, st.lam
        cap = self.pace * go
        # the planes of the supports, from where every place of the cable was
        at0 = self._smooth(x0, t)
        bump = at0 - (x0[:-1, None, :] * (1.0 - t)[None, :, None] + x0[1:, None, :] * t[None, :, None])
        flat = at0.reshape(-1, 3)
        idx, nor, lim, mus = [], [], [], []
        for i, sup in enumerate(self.supports):
            d, u = self._ask(i, flat, r + 1.2 * cap)
            near = np.flatnonzero(d < r + 1.1 * cap)
            if len(near):
                idx.append(near)
                nor.append(u[near])
                lim.append((u[near] * flat[near]).sum(axis=1) - d[near] + r)       # n . place >= lim
                mus.append(np.full(len(near), sup.friction))
        some = bool(idx)
        if some:
            idx = np.concatenate(idx)
            order = np.argsort(idx, kind="stable")
            idx, nor = idx[order], np.concatenate(nor)[order]
            lim, mus = np.concatenate(lim)[order], np.concatenate(mus)[order]
            seg, ts = idx // S, t[idx % S]
            lim = lim - (nor * bump.reshape(-1, 3)[idx]).sum(axis=1)               # … for the chord's place
            w = np.stack([1.0 - ts, ts])
            base = (w[0][:, None] * x0[seg] + w[1][:, None] * x0[seg + 1])
            e = st.e.reshape(-1, 3)[idx]
            e = e - nor * (nor * e).sum(axis=1)[:, None]
            cuts = np.flatnonzero(np.concatenate([[True], seg[1:] != seg[:-1]]))
            segs = seg[cuts]
            nn = nor[:, :, None] * nor[:, None, :]
        rest, drawn = self.rest0, st.b
        aim = None
        if self.goal is not None:
            aim, y, room = self.aimed, np.nan_to_num(self.goal), self.slope * left
            shift = np.zeros(n)                                  # sideways: with the hook, not yet over the groove
            pinned = {i: p - y[i] for i, p in pins if aim[i]}
            marks = sorted({lf.node for lf in self.lifts if aim[lf.node]})
            if marks:
                hook = np.array([pinned.get(i, np.zeros(3)) for i in marks])
                shift = self.with_hook * (_along(hook, self.s[marks], self.s) * self.across).sum(axis=1)
            beside = GIVE * np.maximum(left - self.early, 0.0) + 0.3 * r
            off = np.sqrt(((x0 - y) ** 2).sum(axis=1))           # (the last bit, for what is all but there: exactly)
            firmly = HARD * (1.0 + 49.0 * max(1.0 - left / 0.2, 0.0) * np.clip(2.0 - off / OFF, 0.0, 1.0))
            both = aim[1:] & aim[:-1]
            share = min(max(1.0 - left / max(min(2.0, float(self.left[0])), 1e-9), 0.0), 1.0)
            if share > 0.0:
                last = np.sqrt(((y[1:] - y[:-1]) ** 2).sum(axis=1))
                rest = np.where(both, rest + share * (last - rest), rest)
                bent = np.zeros(n, dtype=bool)                   # … and its bends there are its own in the end
                bent[1:-1] = both[1:] & both[:-1]
                drawn = np.where(bent[:, None], drawn + share * (self._curve(y) - drawn), drawn)
                if some:                                         # a support a hair in its last place gives way to it
                    goal = w[0][:, None] * y[seg] + w[1][:, None] * y[seg + 1]
                    into = np.where(both[seg], lim - (nor * goal).sum(axis=1), 0.0)
                    lim = lim - share * np.where((into > 0.0) & (into < 0.01), into, 0.0)
        held = [(i, p, HOOK) for i, p in pins]
        if self.fixed[0]:
            held += [(0, self.x0[0], HOLD), (1, self.x0[1], HOLD)]
        if self.fixed[1]:
            held += [(n - 1, self.x0[-1], HOLD), (n - 2, self.x0[-2], HOLD)]
        eye = np.eye(3)
        cf, kap = self.cf, 1.0 / self.min_radius if self.min_radius > 0.0 else 0.0
        limit = 3.0 * cap + 0.02
        mend = None
        for it in range(_ITS + _MEND):
            if mend is None and it == _ITS:
                x = self._paced(x0, x, cap)
                mend = x
            if mend is not None:
                ln = np.sqrt(((x[1:] - x[:-1]) ** 2).sum(axis=1))
                if (np.abs(ln - rest) <= STRAIN * rest).all():
                    break
            g = np.zeros((n, 3))
            D = np.zeros((n, 3, 3))                              # node by node
            C = np.zeros((n - 1, 3, 3))                          # node and the next
            # bending
            c = cf[0][:, None] * x[:-2] + cf[1][:, None] * x[1:-1] + cf[2][:, None] * x[2:]
            kb = self.k_bend
            f = kb[:, None] * (c - drawn[1:-1])
            if kap:
                size = np.sqrt((c * c).sum(axis=1))
                more = 30.0 * kb * np.maximum(1.0 - kap / np.maximum(size, 1e-12), 0.0)
                f = f + more[:, None] * c
                kb = kb * np.where(more > 0.0, 31.0, 1.0)        # (never softer than it is: no overshoot)
            d0 = np.zeros(n)
            d0[:-2] += kb * cf[0] ** 2
            d0[1:-1] += kb * cf[1] ** 2
            d0[2:] += kb * cf[2] ** 2
            d1 = np.zeros(n - 1)
            d1[:-1] += kb * cf[0] * cf[1]
            d1[1:] += kb * cf[1] * cf[2]
            d2 = kb * cf[0] * cf[2]
            g[:-2] += cf[0][:, None] * f
            g[1:-1] += cf[1][:, None] * f
            g[2:] += cf[2][:, None] * f
            # weight and drag
            g[:, 2] += self.lump
            u = x - x0
            g += DRAG * self.lump[:, None] * u
            d0 += DRAG * self.lump
            # the pace
            un = np.sqrt((u * u).sum(axis=1))
            fast = np.flatnonzero(un > cap)
            if len(fast) and mend is None:
                self._ball(g, D, fast, u[fast], un[fast], np.full(len(fast), cap))
            # the funnel
            if aim is not None and mend is None:
                v = x - y
                side = (v * self.across).sum(axis=1) - shift
                wide = np.flatnonzero(aim & (self.with_hook > 0.0) & (np.abs(side) > beside))
                if len(wide):
                    a, gap = self.across[wide], np.abs(side[wide]) - beside[wide]
                    push = np.minimum(HARD * gap, GUIDE * self.with_hook[wide])
                    g[wide] += (np.sign(side[wide]) * push)[:, None] * a
                    D[wide] += (push / gap)[:, None, None] * (a[:, :, None] * a[:, None, :])
                vn = np.sqrt((v * v).sum(axis=1))
                out = np.flatnonzero(aim & (vn > room))
                if len(out):
                    self._ball(g, D, out, v[out], vn[out], room[out], firmly[out])
            # supports and friction
            if some:
                p = w[0][:, None] * x[seg] + w[1][:, None] * x[seg + 1]
                deep = lim - (nor * p).sum(axis=1)
                push, stiff = self._push(deep)
                q = p - base + e
                q = q - nor * (nor * q).sum(axis=1)[:, None]
                kt = self._rub(q, mus * push)
                force = kt[:, None] * q - push[:, None] * nor
                K = (stiff - kt)[:, None, None] * nn + kt[:, None, None] * eye
                a0, a1 = w[0][:, None], w[1][:, None]
                g[segs] += np.add.reduceat(a0 * force, cuts)
                g[segs + 1] += np.add.reduceat(a1 * force, cuts)
                a0, a1 = a0[..., None], a1[..., None]
                D[segs] += np.add.reduceat(a0 * a0 * K, cuts)
                D[segs + 1] += np.add.reduceat(a1 * a1 * K, cuts)
                C[segs] += np.add.reduceat(a0 * a1 * K, cuts)
            if mend is not None:
                g += SOLID * (x - mend)
                d0 += SOLID
            for i, at, firm in held:
                if firm != HOLD:                                 # a crane pulls, it does not tear
                    apart = float(np.sqrt(((x[i] - at) ** 2).sum()))
                    firm = 0.0 if mend is not None else min(firm, CRANE / max(apart, 1e-12))
                g[i] += firm * (x[i] - at)
                D[i] += firm * eye
            # lengths
            d = x[1:] - x[:-1]
            ln = np.sqrt((d * d).sum(axis=1))
            d = d / ln[:, None]
            tens = np.maximum(lam, 0.0) / ln
            G = tens[:, None, None] * (eye - d[:, :, None] * d[:, None, :])
            D[:-1] += G
            D[1:] += G
            C -= G
            dx, lam = self._solve(D, C, d0, d1, d2, d, g, rest - ln)
            big = float(np.sqrt((dx * dx).sum(axis=1).max()))
            if big > limit:
                dx = dx * (limit / big)
            x = x + dx
            if big < _DONE and mend is None:
                x = self._paced(x0, x, cap)
                break
        if mend is not None and np.sqrt(((x - x0) ** 2).sum(axis=1).max()) > 1.06 * cap:
            x = x0                                               # no way to go this step without a jump: it waits
        new = _State(x, np.zeros_like(st.e), st.b, lam, np.zeros(n - 1, dtype=bool), (x - x0) / max(go, 1e-3))
        if some:
            p = w[0][:, None] * x[seg] + w[1][:, None] * x[seg + 1]
            push = self._push(lim - (nor * p).sum(axis=1))[0]
            q = p - base + e
            q = q - nor * (nor * q).sum(axis=1)[:, None]
            keep = self._rub(q, mus * push) / STICK
            hit = push > 0.0
            new.e.reshape(-1, 3)[idx[hit]] = (q * keep[:, None])[hit]
            new.on[seg[hit]] = True
        gone = np.sqrt(((x - x0) ** 2).sum(axis=1))
        new.b = st.b * np.exp(-gone / FORGET)[:, None]
        return new

    @staticmethod
    def _paced(x0, x, cap):
        """The pace kept to the letter."""
        u = x - x0
        fast = float(np.sqrt((u * u).sum(axis=1).max()))
        return x0 + u * (1.03 * cap / fast) if fast > 1.03 * cap else x

    @staticmethod
    def _push(deep):
        """What a support pushes with at a depth, and how that grows (soft over the first ``SKIN``)."""
        a = np.clip(deep + SKIN, 0.0, 2.0 * SKIN)
        return SOLID * (a * a / (4.0 * SKIN) + np.maximum(deep - SKIN, 0.0)), SOLID * a / (2.0 * SKIN)

    @staticmethod
    def _rub(q, most):
        """Friction against a pull ``q`` (n, 3) that can hold ``most``: force = this * q. Taken as a spring of that
        strength (not its true change, which is less): slower, but every Newton step then goes downhill – with the true
        one the lying ends jumped to and fro between holding and sliding."""
        a = STICK / np.maximum(most, 1e-9)
        return STICK / np.sqrt(1.0 + a * a * (q * q).sum(axis=1))

    @staticmethod
    def _ball(g, D, i, v, size, room, hard=HARD):
        """Nodes ``i``, ``v`` from the middle of a ball of ``room``: pushed back into it."""
        q = v / size[:, None]
        over = np.minimum(hard * (size - room), PULL)
        hard = over / np.maximum(size - room, 1e-12)
        side = over / size
        g[i] += over[:, None] * q
        D[i] += side[:, None, None] * np.eye(3) + (hard - side)[:, None, None] * (q[:, :, None] * q[:, None, :])

    def _solve(self, D, C, d0, d1, d2, d, g, short):
        """The Newton step: (how far every node goes (n, 3), the new pulls (n - 1,))."""
        n = self.n
        M = (n + 1) // 2
        A, B, r = np.zeros((M, 8, 8)), np.zeros((M - 1, 8, 8)), np.zeros((M, 8))
        ax = np.arange(3)
        D[:, ax, ax] += d0[:, None]
        C[:, ax, ax] += d1[:, None]
        ne, no = len(D[0::2]), len(D[1::2])
        A[:ne, 0:3, 0:3] = D[0::2]
        A[:no, 3:6, 3:6] = D[1::2]
        r[:ne, 0:3] = -g[0::2]
        r[:no, 3:6] = -g[1::2]
        A[:, 6, 6] = A[:, 7, 7] = -_EPS
        inner, link = C[0::2], C[1::2]
        A[:len(inner), 0:3, 3:6] = inner
        A[:len(inner), 3:6, 0:3] = np.swapaxes(inner, 1, 2)
        de, dl = d[0::2], d[1::2]
        A[:len(de), 6, 0:3] = A[:len(de), 0:3, 6] = -de
        A[:len(de), 6, 3:6] = A[:len(de), 3:6, 6] = de
        A[:len(dl), 7, 3:6] = A[:len(dl), 3:6, 7] = -dl
        B[:, 3:6, 0:3] = link
        B[:, 7, 0:3] = dl
        B[:, ax, ax] += d2[0::2][:, None]
        d2o = d2[1::2]
        B[np.arange(len(d2o))[:, None], ax + 3, ax + 3] += d2o[:, None]
        r[:len(de), 6] = short[0::2]
        r[:len(dl), 7] = short[1::2]
        if n % 2:                                                # the empty half of the last block
            A[-1, ax + 3, ax + 3] = 1.0
        if n % 2:
            A[-1, 6, 6] = -1.0
        A[-1, 7, 7] = -1.0
        z = _chain_solve(A, B, r)
        dx = np.empty((2 * M, 3))
        dx[0::2], dx[1::2] = z[:, 0:3], z[:, 3:6]
        return dx[:n], z[:, 6:8].reshape(-1)[:n - 1]
