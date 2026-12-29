"""Cables from the ground, over a driving machine, into the ground (task 0870a). No Blender; metres, radians, NumPy.

A machine drives over land. Each cable lies on the ground before it, comes up over the machine's wheels (quadrants,
rollers) and goes down with the others through one guide into the slot behind it. **The cable lies still in the world and
the machine moves along under it** – at sea (``catenary.py``) it is the other way round.

``lay(poses, cables, guide, ground, depth, …)`` works out the whole film at once and gives a ``Lay``; ``lay.cables[i]`` is a
``Laid``: ``at(f)`` = the whole cable at picture f, ``mark(metres)`` = one place on it through the film, ``turn`` = how far
each wheel has turned, ``drawn`` = what was drawn in, ``smallest`` = the tightest bend of every picture.
Hand-over note: ``tasks/0870/LAY-API.md``. It looks right; it is no calculation of forces.

**How it is put together.** A cable is three pieces:

* *Before the machine* a fixed line on the ground: under the way its own first wheel will go (or a line of the user's).
* *Behind it* a fixed line on the bottom of the slot: the way of the guide's mouth, at the depth of that moment.
* *The middle*, new for every picture, from where the cable leaves the ground to the guide's mouth: a hanging curve that
  leaves the ground along it and meets the first wheel along its rim, the wheels (``paths.solve_frames``), a bend at the top
  of the guide, straight down it, and an arc at its foot that ends along the laid line.

Metres along the cable are counted once and for all: what lies behind the mouth keeps its metres where it lies, so a mark
there stands still to the last digit. What the middle needs more or less than the ground gave is drawn in from the side
the user chooses, and said.

**A cable is stiff** (``stiff_line``): where the ground or the slot's bottom has a sharp corner the line is a beam lying on
it, made stiffer there until it bends no tighter than the cable may, and never below the bottom. Sideways it can give way
only as far as the guide leaves room; a bend that stays too tight is said, with where and when.

**It may turn on the spot** with its tool up: the way out swings aside, and the cables that lie open behind it follow in a bow
(``_bow``) of two bends no tighter than they take. The bow needs some metres of cable that lie open: ``bow_room``. Where it
drives on they stay as they lie.

**The machine may go back:** the cable that was laid is taken up again, from the same place. Going on along the same way
lays it in the same place; along another way a new line starts there (``Laid.versions``), what lies behind keeps still."""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import paths as P
from . import units_text as ut

BEND = 15.0                     # a cable's smallest bend radius when none is given: this many times its thickness
LEFT_AHEAD = 30.0               # m: a cable without a length of its own goes on this far past where the machine ends
ON_LINE = 0.02                  # m: a mouth this near the line it laid before is on it again
STEP = 1e-3                     # m: a mouth that moved less stands
FINE = 0.05                     # m: a way is kept in points this far apart, so a jitter makes no corners in it
SPAN = 32                       # points from the ground to the first wheel
CORNER = 9                      # … round the corner at the top of the guide
DOWN = 24                       # … down the guide
FLARE = 0.2                     # the cables' places are this much further apart at the top of the guide than at its foot
SETTLE = 24                     # … from a mouth beside its line to where the cable lies
BOW = 40                        # … along the bow of a machine that turned on the spot
SAG = 14                        # points between the last wheel and the guide, where a loose end hangs down …
STIFF = 1200.0                  # … as a beam of its own weight: its stiffness by its weight a metre is this x its thickness² (m³)
WIDER = 1.3                     # … that bow is this much wider than the tightest they take
FLAT = 0.6                      # … and begins so many bend radii past where the slot ends: until there a stiff cable still comes up
OPEN = 0.06                     # m: a mouth no deeper than this lays the cables on the open ground
EASE = 6                        # … where a straight eases into a groove (``paths.solve``)
MOST = 8                        # cables in one guide
_UP = np.array([0.0, 0.0, 1.0])


class LayError(ValueError):
    """What was asked for cannot be: the text is a sentence for the user."""


@dataclass
class Cable:
    """One cable: over which wheels it runs, and how it lies before the machine. Wheels in machine coordinates, in the order the
    cable meets them; a wheel's ``centre`` / ``axis`` may be (3,) or one row per picture (F, 3) (a wheel that moves)."""
    thickness: float                        # m, over everything
    wheels: list                            # [paths.Wheel]
    name: str = ""
    ahead: float | None = None              # m lying before the machine at the first picture (None: it never runs out)
    line: object = None                     # (n, 2) where it lies on the ground (None: under its first wheel's way)
    pickup: float | None = None             # m before the first wheel's middle where it leaves the ground
    bend: float | None = None               # m: the smallest bend radius it can take
    rims: list | None = None                # m: each wheel's radius where the cable runs on it, for its turning


@dataclass
class Guide:
    """The guide all cables go down through, in machine coordinates. ``mouth``: the middle of the slot's bottom where they
    come out; ``entry``: the middle of its top. Both (3,) or (F, 3)."""
    mouth: object
    width: float                            # m inside
    entry: object = None
    radius: float | None = None             # m: of the arc at its foot (None: the cables' own bend radius)
    arrange: str = "beside"                 # "beside": next to each other, in as few layers as fit · "over": all on a pile
    order: list | None = None               # the cables' numbers from 0: left to right, or bottom to top (None: as their
    #                                         last wheels lie, so that none has to cross another)
    gap: float = 0.01                       # m between two cables
    line: object = None                     # (k, 3) or (F, k, 3): the guide's own bottom from its top to its foot, as it is drawn
    #                                         (then ``entry`` and ``radius`` are not used; task 0870b)


def _name(cables, i: int) -> str:
    return cables[i].name or f"Cable {i + 1}"


# ---------------------------------------------------------------------------------------------------------
# the places in the guide
# ---------------------------------------------------------------------------------------------------------

def lanes(thickness, width: float, arrange: str = "beside", order=None, gap: float = 0.01):
    """Where each cable's middle runs in the guide: (n, 2) metres to the left of its middle and above its bottom, and the
    number of layers. Side by side, left to right in ``order``, in as few layers as fit; or all over each other, bottom to top.
    A cable lies on what is below it (circles that touch, ``gap`` apart), so none goes through another."""
    d = np.asarray(thickness, float).reshape(-1)
    n = len(d)
    order = list(range(n)) if order is None else list(order)
    if len(order) != n or any(i not in order for i in range(n)):
        raise LayError("The order in the guide must name every cable once.")
    order = [int(i) for i in order]
    if arrange not in ("beside", "over"):
        raise LayError("The cables lie beside each other or over each other in the guide.")
    for i in order:
        if d[i] > width + 1e-9:
            raise LayError(f"Cable {i + 1} is {ut.mm(d[i])} thick and the guide only {ut.mm(width)} wide inside.")
    # as few layers as fit; neighbours go into different layers, so left to right stays left to right and none has to cross
    for layers in range(n if arrange == "over" else 1, n + 1):
        rows = [order[k::layers] for k in range(layers)]
        if all(sum(d[i] for i in row) + gap * (len(row) - 1) <= width + 1e-9 for row in rows):
            break
    out, below = np.zeros((n, 2)), []
    for row in rows:
        y = 0.5 * (sum(d[i] for i in row) + gap * (len(row) - 1))
        for i in row:
            y -= 0.5 * d[i]
            z = 0.5 * d[i]
            for j in below:
                reach = 0.5 * (d[i] + d[j]) + gap
                side = abs(y - out[j, 0])
                if side < reach:
                    z = max(z, out[j, 1] + math.sqrt(reach * reach - side * side))
            out[i] = y, z
            y -= 0.5 * d[i] + gap
        below += row
    return out, len(rows)


# ---------------------------------------------------------------------------------------------------------
# a stiff line on a bottom
# ---------------------------------------------------------------------------------------------------------

def _beam(w, c, rhs):
    """x (n, k) of (diag(w) + D2' diag(c) D2) x = rhs, D2 = second differences: five bands, solved in plain Python (NumPy
    has no solver for bands)."""
    n = len(w)
    c = np.concatenate([[0.0, 0.0], c, [0.0, 0.0]])         # c of the difference round node i - 1, i, i + 1 = c[i], c[i+1], …
    a0 = (w + c[:n] + 4.0 * c[1:n + 1] + c[2:n + 2]).tolist()
    a1 = (-2.0 * (c[1:n + 1] + c[2:n + 2]))[:n - 1].tolist()
    a2 = c[2:n].tolist()
    D, L1, L2 = [0.0] * n, [0.0] * n, [0.0] * n             # L D L'
    for i in range(n):
        l2 = a2[i - 2] / D[i - 2] if i > 1 else 0.0
        l1 = (a1[i - 1] - (l2 * D[i - 2] * L1[i - 1] if i > 1 else 0.0)) / D[i - 1] if i else 0.0
        D[i] = a0[i] - (l1 * l1 * D[i - 1] if i else 0.0) - (l2 * l2 * D[i - 2] if i > 1 else 0.0)
        L1[i], L2[i] = l1, l2
    out = []
    for col in rhs.T:
        x = col.tolist()
        for i in range(1, n):
            x[i] -= L1[i] * x[i - 1] + (L2[i] * x[i - 2] if i > 1 else 0.0)
        for i in range(n):
            x[i] /= D[i]
        for i in range(n - 2, -1, -1):
            x[i] -= L1[i + 1] * x[i + 1] + (L2[i + 2] * x[i + 2] if i + 2 < n else 0.0)
        out.append(x)
    return np.array(out).T


def _spread(a, k: int):
    """The largest of a and its k neighbours on both sides."""
    if k < 1:
        return a
    p = np.pad(a, k, mode="edge")
    return np.lib.stride_tricks.sliding_window_view(p, 2 * k + 1).max(axis=1)


def stiff_line(raw, bend: float, play: float, keep=None):
    """A cable lying on the bottom ``raw`` (n, 3; points evenly apart): the same line where that bends gently, rounded where
    it has corners until it bends no tighter than ``bend`` – upwards as far as that takes, never below the bottom;
    sideways at most about ``play`` off it. ``keep`` (k, 3): the first k points lie there already."""
    raw = np.asarray(raw, float)
    n = len(raw)
    k = 0 if keep is None else len(keep)
    if n - k < 3:
        out = raw.copy()
        out[:k] = keep if k else out[:k]
        return out
    lo = max(k - 2, 0)                                      # two points that lie already hold the place and the direction
    q = raw[lo:].copy()
    w = np.ones(len(q))
    if k:
        q[:k - lo] = keep[lo:]
        w[:k - lo] = 1e9
    ds = max(float(np.median(np.linalg.norm(np.diff(q, axis=0), axis=1))), 1e-6)
    c0, most = (0.1 * bend / ds) ** 4, (1.5 * bend / ds) ** 4
    cp, cz = np.full(len(q) - 2, c0), np.full(len(q) - 2, c0)
    under, wz, was = np.zeros(len(q), bool), w, q[:, 2]
    near = max(int(round(0.35 * bend / ds)), 1)
    out = q
    for turn in range(240):
        flat = _beam(w, cp, q[:, :2] * w[:, None])
        wz = np.sqrt(wz * np.where(under, 3000.0 * w, w))   # (half way each time: else a point goes in and out for ever)
        z = _beam(wz, cz, (q[:, 2] * wz)[:, None])
        out = np.concatenate([flat, z], axis=1)
        now = out[:, 2] < q[:, 2] - 1e-9
        tight = bend / np.maximum(radii(out)[1:-1], 1e-9)
        go, d = flat[2:] - flat[:-2], (flat - q[:, :2])[1:-1]           # sideways: square to the way it runs
        off = np.abs(go[:, 0] * d[:, 1] - go[:, 1] * d[:, 0]) / np.maximum(np.linalg.norm(go, axis=1), 1e-9)
        grow = np.where(tight > 1.0, np.clip(tight, 1.03, 2.0) ** 3, 1.0)
        rest = turn >= 200 or not (grow > 1.0).any()
        if rest and turn > 6 and np.abs(out[:, 2] - was).max() < 1e-5:
            break
        under, was = now, out[:, 2]
        if not rest and turn % 3 == 2:                       # (what it rests on settles in between)
            cz = np.minimum(cz * _spread(grow, near), most)
            cp = np.minimum(cp * np.where(_spread(off, near) < play, _spread(grow, near), 1.0), most)
    full = raw.copy()
    if k:
        full[:k] = keep
    full[k:] = out[k - lo:]
    return full


def radii(p):
    """The bend radius at every point of a polyline (…, n, 3); inf at its ends and where it is straight. Two points less
    than 1 mm apart count as one."""
    p = np.asarray(p, float)
    d = np.diff(p, axis=-2)
    ell = np.linalg.norm(d, axis=-1)
    out = np.full(p.shape[:-1], np.inf)
    if p.shape[-2] < 3:
        return out
    good = ell > 1e-3
    t = d / np.where(good, ell, 1.0)[..., None]
    if not good.all():                                      # a piece without length takes the direction before it
        idx = np.where(good, np.arange(ell.shape[-1]), 0)
        idx = np.maximum.accumulate(idx, axis=-1)
        t = np.take_along_axis(t, idx[..., None], axis=-2)
        ell = np.take_along_axis(ell, idx, axis=-1)
    a, b = t[..., :-1, :], t[..., 1:, :]
    # half the turn from the chord between the directions: exact for tiny turns too
    half = np.arcsin(np.clip(0.5 * np.linalg.norm(b - a, axis=-1), 0.0, 1.0))
    tan = np.tan(np.minimum(half, 1.5))
    # half the mean of the two pieces over the tangent (points on a circle, unevenly apart too); a long straight beside a
    # short piece counts as three times that piece, so it does not hide a corner
    p0, p1 = ell[..., :-1], ell[..., 1:]
    short = 0.5 * (np.minimum(p0, 3.0 * p1) + np.minimum(p1, 3.0 * p0))
    ok = good[..., 1:] & (tan > 1e-9)
    bent = np.where(ok, tan / np.where(ok, 0.5 * short, 1.0), 0.0)
    # … unless the long piece is a piece of a bend itself: its other end turns the same way. Then half of it has its own share of this turn
    # (0879b, task 0976a: a curve drawn every 27 cm that goes on every 3 cm said R 1.04 m where it bends to 1.5 m)
    capped = ok & ((p0 > 3.0 * p1) | (p1 > 3.0 * p0))
    if capped.any():
        whole = 0.5 * (p0 + p1)
        turn = 2.0 * tan[..., None] * P._unit(np.cross(a, b))
        lean = turn / np.maximum(whole, 1e-9)[..., None]                       # (as if every piece were a piece of a bend)
        none = np.zeros_like(lean[..., :1, :])
        own = np.zeros(tan.shape)
        for long, other in ((p0 > 3.0 * p1, np.concatenate([none, lean[..., :-1, :]], axis=-2)),
                            (p1 > 3.0 * p0, np.concatenate([lean[..., 1:, :], none], axis=-2))):
            half = 0.5 * np.maximum(p0, p1)[..., None]
            along = (other * half * turn).sum(-1) / np.maximum(np.linalg.norm(turn, axis=-1), 1e-12)
            own = np.where(long, np.maximum(along, 0.0), own)
        left = np.maximum(2.0 * tan - own, 0.0) / np.where(ok, short, 1.0)
        bent = np.where(capped, np.clip(left, np.minimum(2.0 * tan / np.maximum(whole, 1e-9), bent), bent), bent)
    out[..., 1:-1] = np.where(bent > 0.0, 1.0 / np.where(bent > 0.0, bent, 1.0), np.inf)
    return out


# ---------------------------------------------------------------------------------------------------------
# lines that lie still
# ---------------------------------------------------------------------------------------------------------

class Line:
    """A line that lies still: ``points`` (n, 3), ``s`` metres along it, ``tangent``, ``radius``. Past its ends it goes straight on."""

    def __init__(self, points, tangent=None):
        self.points = np.asarray(points, float)
        self.s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(self.points, axis=0), axis=1))])
        self.tangent = P._unit(np.gradient(self.points, axis=0)) if tangent is None else tangent
        self.radius = radii(self.points)

    def at(self, s):
        """The places s metres along it, on a smooth curve through its points."""
        s = np.asarray(s, float)
        i = np.clip(np.searchsorted(self.s, s, side="right") - 1, 0, len(self.s) - 2)
        ell = np.maximum(self.s[i + 1] - self.s[i], 1e-12)[..., None]
        w = (s - self.s[i])[..., None] / ell
        a, b = self.points[i], self.points[i + 1]
        x = np.clip(w, 0.0, 1.0)                            # (past the ends: straight on)
        bow = x * (1.0 - x) * (ell * (self.tangent[i] * (1.0 - x) - self.tangent[i + 1] * x) - (b - a) * (1.0 - 2.0 * x))
        return a + (b - a) * w + bow

    def way(self, s):
        """Its unit direction at s."""
        x = np.clip(np.interp(s, self.s, np.arange(len(self.s))), 0, len(self.s) - 1)
        i = np.minimum(x.astype(int), len(self.s) - 2)
        w = (x - i)[..., None]
        return P._unit(self.tangent[i] * (1.0 - w) + self.tangent[i + 1] * w)

    def between(self, a: float, b: float):
        """(points, s) from a to b (a < b), its own points between them."""
        s = self.s[(self.s > a + 1e-9) & (self.s < b - 1e-9)]
        s = np.concatenate([[a], s, [b]])
        return self.at(s), s


def _dense(ctrl, ds: float, start: float = 0.0):
    """A way given by points (n, 2 or 3: x, y, depth) as points ``ds`` apart (the first ``start`` along it), and the metres
    at each given point. Points far apart (a fast film) are joined by a curve unless the way has a corner there."""
    c = np.asarray(ctrl, float)
    d = np.diff(c, axis=0)
    ell = np.linalg.norm(d, axis=1)
    flat = np.linalg.norm(d[:, :2], axis=1)
    parts, at = [c[:1]], [0.0]
    u = d[:, :2] / np.maximum(flat, 1e-12)[:, None]
    soft = np.zeros(len(c), bool)
    soft[1:-1] = ((u[:-1] * u[1:]).sum(axis=1) > 0.7) & (flat[:-1] > 0.3 * ds) & (flat[1:] > 0.3 * ds)
    total = 0.0
    for i in range(len(d)):
        m = max(int(math.ceil(ell[i] / (0.5 * ds))), 1)
        w = np.arange(1, m + 1)[:, None] / m
        q = c[i] + d[i] * w
        if m > 2 and (soft[i] or soft[i + 1]):
            # the direction where two pieces meet: that of the circle through the three points
            def there(k):
                if not soft[k]:
                    return None
                a, b = flat[k - 1], flat[k]
                return P._unit(u[k - 1] * b + u[k] * a)
            t0, t1 = there(i), there(i + 1)
            t0 = t0 if t0 is not None else P._unit(2.0 * u[i] * (u[i] @ t1) - t1)
            t1 = t1 if t1 is not None else P._unit(2.0 * u[i] * (u[i] @ t0) - t0)
            q[:, :2] = (c[i, :2] * (1 + 2 * w) * (1 - w) ** 2 + c[i + 1, :2] * w * w * (3 - 2 * w)
                        + flat[i] * (t0 * w * (1 - w) ** 2 - t1 * w * w * (1 - w)))
        total += float(np.linalg.norm(np.diff(np.concatenate([parts[-1][-1:], q]), axis=0), axis=1).sum())
        parts.append(q)
        at.append(total)
    fine = np.concatenate(parts)
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
    even = start + np.arange(max(int((s[-1] - start) / ds + 1e-9), 3) + 1) * ds
    return np.stack([np.interp(even, s, fine[:, k]) for k in range(fine.shape[1])], axis=1), np.array(at)


def _follow(xy, s, q, start=None):
    """The metres along the line ``xy`` (n, 2) of the place nearest each of ``q`` (F, 2), going along with it: a line that
    crosses itself is not left for its other part."""
    out = np.empty(len(q))
    d = np.diff(xy, axis=0)
    ll = np.maximum((d * d).sum(axis=1), 1e-18)
    ds = float(np.median(np.diff(s)))
    i = int(np.argmin(((xy - q[0]) ** 2).sum(axis=1))) if start is None else int(np.searchsorted(s, start))
    was = q[0]
    for f in range(len(q)):
        r = int(math.ceil((2.0 * math.dist(q[f], was) + 0.5) / ds)) + 1
        a, b = max(i - r, 0), min(i + r, len(d))
        rel = q[f] - xy[a:b]
        w = (rel * d[a:b]).sum(axis=1) / ll[a:b]
        w = np.clip(w, 0.0, 1.0)
        off = ((rel - w[:, None] * d[a:b]) ** 2).sum(axis=1)
        k = int(np.argmin(off))
        i = a + k
        out[f] = s[i] + w[k] * (s[i + 1] - s[i])
        was = q[f]
    return out


# ---------------------------------------------------------------------------------------------------------
# the way of the guide's mouth
# ---------------------------------------------------------------------------------------------------------

class _Way:
    """The way of the mouth: x, y and depth, in versions. ``u`` (F,) = the metres along its version at every picture,
    ``version`` (F,). A version's own points start where the machine went on another way (``lists``, at the metres ``cums``);
    before ``cut`` it is the one before it. While the mouth is beside its line (it goes back another way, or up or down on
    the spot) ``u`` is where the cable leaves that line."""

    def __init__(self, q, h, back: float):
        F = len(q)
        moved = np.linalg.norm(q[:, :2] - q[0, :2], axis=1)
        k = int(np.argmax(moved > 0.2)) if (moved > 0.2).any() else F - 1
        d = q[k, :2] - q[0, :2]
        first = P._unit(d) if moved[k] > 1e-3 and d @ h[0] > 0.5 * moved[k] else h[0]
        self.pts = [np.array([*(q[0, :2] - back * first), q[0, 2]]), q[0].copy()]
        self.cum = [0.0, back]
        self.own, self.lists, self.cums, self.cut = 0, [], [], [0.0]
        self.head, self.heads = first, []                   # the way the machine looked at its last point
        self.u, self.version, self.off = np.empty(F), np.zeros(F, int), np.zeros(F, bool)
        u, was, self.beside = back, q[0], False
        for f in range(F):
            d = q[f] - was
            if f and float(d @ d) > 0.0:
                u = self._step(q[f], d, h[f], u)
            self.u[f], self.version[f], self.off[f] = u, len(self.lists), self.beside
            was = q[f]
        self._close()

    def _close(self):
        self.lists.append(np.array(self.pts[self.own:]))
        self.heads.append(self.head)
        self.cums.append(np.array(self.cum[self.own:]))

    def _place(self, u):
        i = min(max(int(np.searchsorted(self.cum, u, side="right")) - 1, 0), len(self.cum) - 2)
        w = (u - self.cum[i]) / max(self.cum[i + 1] - self.cum[i], 1e-12)
        return i, self.pts[i] + (self.pts[i + 1] - self.pts[i]) * w

    def _step(self, q, d, h, u):
        end = self.cum[-1]
        size = math.sqrt(float(d @ d))
        # on the line it knows? (looked for only as far as it can have gone)
        i, _ = self._place(u)
        lo = i
        while lo > 0 and self.cum[lo] > u - 2.0 * size - 0.05:
            lo -= 1
        hi = i + 1
        while hi < len(self.cum) - 1 and self.cum[hi] < u + 2.0 * size + 0.05:
            hi += 1
        a = np.array(self.pts[lo:hi])
        e = np.array(self.pts[lo + 1:hi + 1]) - a
        ll = np.maximum((e * e).sum(axis=1), 1e-18)
        w = np.clip(((q - a) * e).sum(axis=1) / ll, 0.0, 1.0)
        rest = q - a - w[:, None] * e
        off = np.sqrt((rest * rest).sum(axis=1))
        k = int(np.argmin(off))
        at = self.cum[lo + k] + float(w[k]) * (self.cum[lo + k + 1] - self.cum[lo + k])
        if off[k] < STEP or (off[k] < ON_LINE and at < end - 1e-9):
            self.beside = False
            return at
        if not self.beside and u < end - 1e-9 and at > end - 1e-9:              # past its end, over its end: on along the same line
            tip = self.pts[-1] - (q - d)
            if np.linalg.norm(tip - d * min(max(float(tip @ d) / size ** 2, 0.0), 1.0)) < ON_LINE:
                u = end
        plan = math.hypot(d[0], d[1])
        if plan < 0.3 * size:                               # up or down on the spot
            self.beside = True
            return u
        if (d[0] * h[0] + d[1] * h[1]) < 0.3 * plan:        # back or sideways, beside its line or at another depth
            self.beside = True
            near = min(at, u)                               # never farther back than beside the mouth: turned by 90 degrees on the spot all of
            i, p = self._place(u)                           # the line lies "before" it (task 0879b: 79 m of cable came loose)
            while (p[0] - q[0]) * h[0] + (p[1] - q[1]) * h[1] > 0.0 and i >= 0 and u > near:
                a, b = self.pts[i], p
                ra = (a[0] - q[0]) * h[0] + (a[1] - q[1]) * h[1]
                if ra <= 0.0:
                    rb = (b[0] - q[0]) * h[0] + (b[1] - q[1]) * h[1]
                    return max(self.cum[i] + (u - self.cum[i]) * (-ra / max(rb - ra, 1e-12)), near)
                u, p = self.cum[i], a
                i -= 1
            return max(u, near)
        if u < end - 1e-9 or self.beside:                   # on, but another way than before: a new line from here
            self._close()
            i, p = self._place(u)
            self.pts, self.cum = self.pts[:i + 1] + [p, q - d], self.cum[:i + 1] + [u, u]
            self.own, self.beside = i + 2, False
            self.cut.append(u)
        self.head = h
        if len(self.pts) - 1 > self.own and math.dist(self.pts[-1], self.pts[-2]) < FINE:
            self.pts.pop()                                  # (its last point goes along until it is far enough)
            self.cum.pop()
            size = math.dist(q, self.pts[-1])
        self.pts.append(np.array(q))
        self.cum.append(self.cum[-1] + size)
        return self.cum[-1]


# ---------------------------------------------------------------------------------------------------------
# a bow on the open ground
# ---------------------------------------------------------------------------------------------------------

def _bow(p0, h0, p1, h1, r: float, side, n: int):
    """(points (F, n, 2), heading (F, n), where it can be (F,)) from the place p0 (2,), heading h0, to p1 (F, 2), heading h1 (F,): an arc
    away from the turn (``side`` 1 = the machine turned left), a straight and an arc back, both of radius r."""
    def left(a):
        return np.stack([-np.sin(a), np.cos(a)], axis=-1)
    h1 = np.asarray(h1, float)
    c1, c2 = p0 - side * r * left(np.asarray(h0)), p1 + side * r * left(h1)
    c = c2 - c1
    d = np.linalg.norm(c, axis=-1)
    ok = d >= 2.0 * r - 1e-9
    s = np.sqrt(np.maximum(d * d - 4.0 * r * r, 0.0))
    way = np.arctan2(c[:, 1], c[:, 0]) - side * np.arctan2(2.0 * r, s)
    a = side * (h0 - way)                                   # how far each arc turns
    a = (a + math.pi) % (2.0 * math.pi) - math.pi
    b = side * (h1 - h0) + a
    ok &= (a > -1e-6) & (b > -1e-6)
    a, b = np.maximum(a, 0.0), np.maximum(b, 0.0)
    way = h0 - side * a
    m = np.linspace(0.0, 1.0, n)[None, :] * (r * (a + b) + s)[:, None]
    u, v = np.minimum(m, r * a[:, None]) / r, np.maximum(m - r * a[:, None] - s[:, None], 0.0) / r
    head = h0 - side * u + side * v
    x = np.clip(m - r * a[:, None], 0.0, s[:, None])
    go = np.stack([np.cos(way), np.sin(way)], axis=-1)
    p = (c1 + side * r * left(h0 - side * u)) + x[..., None] * go[:, None] + side * r * (left(way)[:, None] - left(way[:, None] + side * v))
    return p, head, ok


def _swings(way: _Way, depth, h, bend: float) -> list:
    """[(first, last picture, metres of cable that lie open behind the mouth then)] of every turn on the spot with the tool up."""
    off = way.off & (depth < OPEN)
    cut = np.flatnonzero(np.diff(np.r_[False, off, False].astype(int)))
    out = []
    for a, b in zip(cut[::2], cut[1::2]):
        a = max(int(a), 1)
        if b - a < 2 or float(np.arccos(np.clip((h[a:b] @ h[a - 1]), -1.0, 1.0)).max()) < math.radians(3.0):
            continue
        deep = np.flatnonzero((depth[:a] >= OPEN) & (way.version[:a] <= way.version[a]))
        lies = float(way.u[a - 1] - (way.u[deep[-1]] if len(deep) else 0.0))
        out.append((a, int(b) - 1, max(lies - FLAT * bend, 0.0)))
    return out


def _bridged(z, m, r: float):
    """Heights ``z`` (k, n) at the metres ``m`` of lines that lie on them: carried over the creases of the ground with bends of ``r`` and wider,
    never lower than they were. (Wheel ruts in the open bow bent a cable to 1.5 m.)"""
    arch = (m[:, :, None] - m[:, None, :]) ** 2 / (2.0 * r)
    up = (((z[:, None] - arch).max(axis=2))[:, None] - arch).max(axis=2)            # round over what stands out, then …
    return (up[:, None] + arch).min(axis=2)                                         # … through what lies low


def _bows(base, s, t, s0: float, room: float, to, heads, r: float):
    """The bows from the line ``base`` (metres ``s``, directions ``t``), which was laid as far as s0 and lies open over the last ``room`` metres, to
    the mouth's places ``to`` (k, 2) and headings: (the metres where they leave it, points (k, BOW + 1, 2), headings). As wide as r when there is room for
    that, else as wide as there is; None: no room at all."""
    def tried(r, far):
        s1 = s0 - far
        i = np.array([np.interp(s1, s, base[:, k]) for k in (0, 1)])
        d = np.array([np.interp(s1, s, t[:, k]) for k in (0, 1)])
        h0 = math.atan2(d[1], d[0])
        h0 = heads[0] + (h0 - heads[0] + math.pi) % (2.0 * math.pi) - math.pi
        p, head, ok = _bow(i, h0, to, heads, r, 1.0 if heads[-1] >= h0 else -1.0, BOW + 1)
        return (s1, p, head) if ok.all() else None
    for k in range(40):
        for far in np.arange(0.5, min(room, 12.0 * r) + 1e-9, 0.25):
            got = tried(r, far)
            if got is not None:
                return got
        r *= 0.93
        if r < 0.3:
            break
    return None


def bow_room(turn: float, back: float, r: float) -> float:
    """The metres of cable that must lie open behind a mouth ``back`` m behind the point the machine turns about, before it turns by ``turn``
    rad on the spot: then they follow in a bow no tighter than r, at every angle until there."""
    h = np.linspace(0.0, abs(float(turn)), 181)
    x, y = back * (1.0 - np.cos(h)) - r * np.sin(h), r * (1.0 + np.cos(h)) - back * np.sin(h)
    return max(float((np.sqrt(np.maximum(4.0 * r * r - y * y, 0.0)) - x).max()), 0.0)


# ---------------------------------------------------------------------------------------------------------
# up from the ground
# ---------------------------------------------------------------------------------------------------------

def _hang(p, way, C, axis, h, R: float, side: int, theta, k):
    """At the slope ``theta`` (in the wheel's plane) where the cable meets the first wheel: the place, the direction, the
    metres over the ground from p and how much higher the hanging curve comes than the wheel is."""
    u = np.stack([axis[..., 1], -axis[..., 0], np.zeros(axis.shape[:-1])], axis=-1)
    u = P._unit(u) * np.where(P._dot(u[..., :2], h) < 0.0, -1.0, 1.0)[..., None]
    v = P._cross(axis, u)
    v = v * np.where(v[..., 2] < 0.0, -1.0, 1.0)[..., None]
    over = np.where(P._dot(P._cross(axis, u), v) * side > 0.0, 1.0, -1.0)
    c, s = np.cos(theta)[..., None], np.sin(theta)[..., None]
    T = C + (R * over)[..., None] * (u * s + v * c)
    t = -u * c + v * s
    W = np.linalg.norm(T[..., :2] - p[..., :2], axis=-1) * k
    t1 = t[..., 2] / np.maximum(np.linalg.norm(t[..., :2], axis=-1), 1e-9)
    t0 = way[..., 2] / np.maximum(np.linalg.norm(way[..., :2], axis=-1), 1e-9)
    c0 = np.arcsinh(t0)
    x = np.arcsinh(t1) - c0
    flat = np.abs(x) < 1e-7
    rise = np.where(flat, t0 + 0.5 * (t1 - t0), (np.sqrt(1 + t1 * t1) - np.sqrt(1 + t0 * t0)) / np.where(flat, 1.0, x))
    return T, t, W, W * rise - (T[..., 2] - p[..., 2]), c0, x, t0


def _span(p, way, C, axis, h, R, side):
    """The cable from p on the ground (its direction there ``way``) up to its first wheel: a hanging curve that leaves the
    ground along it and meets the rim along it. (points (…, SPAN, 3), where it meets the wheel, the slope there)."""
    k = np.ones(p.shape[:-1])
    w = np.linspace(0.0, 1.0, SPAN)
    for _ in range(3):
        lo, hi = np.full(k.shape, math.radians(-75.0)), np.full(k.shape, math.radians(88.0))
        for _ in range(44):
            mid = 0.5 * (lo + hi)
            high = _hang(p, way, C, axis, h, R, side, mid, k)[3] > 0.0
            lo, hi = np.where(high, lo, mid), np.where(high, mid, hi)
        T, t, _, _, c0, x, t0 = _hang(p, way, C, axis, h, R, side, 0.5 * (lo + hi), k)
        chord = np.linalg.norm(T[..., :2] - p[..., :2], axis=-1)
        d0, d1 = P._unit(way[..., :2]) * chord[..., None], P._unit(t[..., :2]) * chord[..., None]
        W1 = w[:, None]
        flat = (p[..., None, :2] * (1 + 2 * W1) * (1 - W1) ** 2 + T[..., None, :2] * W1 * W1 * (3 - 2 * W1)
                + d0[..., None, :] * W1 * (1 - W1) ** 2 - d1[..., None, :] * W1 * W1 * (1 - W1))
        run = np.concatenate([np.zeros(k.shape + (1,)), np.cumsum(np.linalg.norm(np.diff(flat, axis=-2), axis=-1), axis=-1)], axis=-1)
        k = run[..., -1] / np.maximum(chord, 1e-9)
    share = run / np.maximum(run[..., -1:], 1e-12)
    bow = np.abs(x) > 1e-7
    X = np.where(bow, x, 1.0)[..., None]
    z = np.where(bow[..., None], (np.cosh(share * X + c0[..., None]) - np.cosh(c0)[..., None]) / X, t0[..., None] * share)
    z = p[..., None, 2] + z * run[..., -1:]
    z += (T[..., None, 2] - z[..., -1:]) * share
    return np.concatenate([flat, z[..., None]], axis=-1), T, 0.5 * (lo + hi)


def _over_humps(pts, floor):
    """The hanging piece held up where the ground stands higher than it: raised there, and a little to both sides."""
    low = np.maximum(floor - pts[..., 2], 0.0)
    rows = np.flatnonzero(low.max(axis=1) > 1e-3)
    if not len(rows):
        return
    c, k = low[rows], 3
    c = np.lib.stride_tricks.sliding_window_view(np.pad(c, ((0, 0), (k, k))), 2 * k + 1, axis=1).max(axis=-1)
    c = np.lib.stride_tricks.sliding_window_view(np.pad(c, ((0, 0), (k, k))), 2 * k + 1, axis=1).mean(axis=-1)
    c[:, 0] = c[:, -1] = 0.0
    pts[rows, :, 2] += c


# ---------------------------------------------------------------------------------------------------------
# down the guide
# ---------------------------------------------------------------------------------------------------------

def _reach(off, bend: float):
    """The metres a cable takes to come ``off`` metres aside: no tighter than it may bend, and gently for a little."""
    return np.maximum(np.sqrt(6.6 * off * bend * (1.0 + 2.0 / (1.0 + 10.0 * off / bend))), 0.5)


def _gently(line, s, pull, settle, bend: float, pictures):
    """The metres over which cables come from the guide's foot to where they lie (``settle`` at least): longer where the lying line bends
    there itself and both together would be tighter than they may (task 0976a: a machine that tips over a crest). Grows and shrinks over
    about half a second of ``pictures``."""
    x = np.linspace(1.0, 0.0, SETTLE + 1)

    def tightest(many, at):
        p = line.at(s[at, None] - (settle[at] * many)[:, None] * (1.0 - x)) + pull[at, None] * _smooth(x)[:, None]
        return radii(np.concatenate([p, line.at(s[at, None] - (settle[at] * many)[:, None] - [[0.1, 0.2]])], axis=1)).min(axis=1)
    more = np.ones(len(s))
    at = every = np.arange(len(s))
    best = tightest(more, at)
    for many in (1.4, 2.0, 2.8, 4.0):
        at = np.flatnonzero(best < 0.99 * bend)
        if not len(at):
            break
        got = tightest(np.full(len(at), many), at)
        up = got > best[at] * 1.005
        more[at[up]], best[at[up]] = many, got[up]
    if more.max() == 1.0:
        return settle
    f = np.arange(pictures[0] - 24, pictures[-1] + 25)

    def eased(many):
        full = np.ones(len(f))
        full[pictures - f[0]] = many
        full = np.lib.stride_tricks.sliding_window_view(np.pad(full, 12, mode="edge"), 25).max(axis=1)
        return np.convolve(np.pad(full, 6, mode="edge"), np.ones(13) / 13.0, "valid")[pictures - f[0]]
    out = eased(more)
    for _ in range(4):                                      # (a picture on the way from one length to the other may be tighter than both)
        at = np.flatnonzero(tightest(out, every) < 0.99 * bend)
        better = 0
        for many in (1.4, 2.0, 2.8, 4.0):
            k = at[(more[at] < many) & (out[at] < many)]
            ok = k[tightest(np.full(len(k), many), k) >= 0.99 * bend] if len(k) else k
            more[ok], at, better = many, np.setdiff1d(at, ok), better + len(ok)
        if not better:
            break
        out = eased(more)
    return settle * out


def _base_at(points, i: float):
    """The place at the (broken) index i of evenly spaced points."""
    k = min(int(i), len(points) - 2)
    return points[k] + (points[k + 1] - points[k]) * (i - k)


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


class _Down:
    """The way down the guide, from its top E to its mouth Q where the cable comes out along the laid line (t forward, b left,
    n up): straight, then an arc of radius ``R`` at its foot. Cables on top of each other run on arcs round one centre."""

    def __init__(self, E, Q, t, b, n, bm, R: float, top: float):
        d = E - Q
        x, self.side, z = P._dot(d, t), P._dot(d, b), P._dot(d, n)
        self.d = np.stack([x, z], axis=1)
        flat = z < 0.02                                     # the top is no higher than the mouth: just a curve
        z, x = np.where(flat, 1.0, z), np.where(flat, 1.0, x)
        self.R = np.minimum(R + top, 0.95 * (x * x + z * z) / (2.0 * z))
        Y = z - self.R
        self.L = np.sqrt(np.maximum(x * x + Y * Y - self.R ** 2, 0.0))
        self.a = np.arctan2(Y, x) + np.arctan2(self.R, self.L)
        self.bent = flat | (self.a > math.radians(170.0)) | (self.a < 0.0)      # … nor when it lies behind the mouth
        self.Q, self.E, self.t, self.b, self.n, self.bm = Q, E, t, b, n, bm

    def length(self, up: float):
        r = np.maximum(self.R - up, 0.0)
        return np.where(self.bent, np.linalg.norm(self.E - self.Q, axis=-1), self.L + r * self.a)

    def at(self, s, left: float, up: float):
        """(F, k, 3): the places s (F, k) metres down from the top, for the cable ``left`` and ``up`` in the guide."""
        full = self.length(up)[:, None]
        w = _smooth(1.0 - s / np.maximum(full, 1e-9))
        r = np.maximum(self.R - up, 0.0)[:, None]
        a = np.clip((full - s) / np.maximum(r, 1e-9), 0.0, self.a[:, None])
        rest = np.maximum(self.L[:, None] - s, 0.0)         # (s below 0: above the top)
        up = up * (1.0 + FLARE * w)
        r = np.maximum(self.R[:, None] - up, 0.0)
        x = r * np.sin(a) + rest * np.cos(a)
        z = self.R[:, None] - r * np.cos(a) + rest * np.sin(a)
        if self.bent.any():
            m = np.clip(1.0 - s / np.maximum(full, 1e-9), 0.0, 1.0)[..., None]
            d, size = self.d[:, None], np.linalg.norm(self.d, axis=1)[:, None, None]
            on = size * P._unit(P._unit(d) + [0.0, 1.0])
            xz = d * m * m * (3 - 2 * m) + size * [1.0, 0.0] * m * (1 - m) ** 2 - on * m * m * (1 - m)
            x = np.where(self.bent[:, None], xz[..., 0], x)
            z = np.where(self.bent[:, None], up + xz[..., 1], z)
        lane = P._unit(self.bm[:, None] * w[..., None] + self.b[:, None] * (1.0 - w)[..., None])
        return (self.Q[:, None] + x[..., None] * self.t[:, None] + z[..., None] * self.n[:, None]
                + (w * self.side[:, None])[..., None] * self.b[:, None] + (left * (1.0 + FLARE * w))[..., None] * lane)


class _Drawn:
    """``_Down`` for a guide whose own line is known (``Guide.line``, here in the world: (F, k, 3) from its top to its foot): the
    cables follow it wherever the slot goes, and turn into the way they lie (Q, t, b, n) only near its foot, over the shortest
    stretch their bend radius ``bend`` allows. Where the slot goes down the cable lies on the guide's bottom until it lifts off it
    towards the foot, so it never goes through that bottom: ``lift`` (F,) = how far Q has to come up along n for that."""

    ROOM = 0.15                                             # m: a cable may lie this far over the guide's bottom at its foot

    def __init__(self, P3, Q, t, b, n, left, bend: float, top: float = 0.0):
        P3 = P3[:, ::-1]                                    # from the foot up
        size = np.linalg.norm(np.diff(P3[0], axis=0), axis=1)
        self.u = np.concatenate([[0.0], np.cumsum(size)])
        self.P, self.left = P3, left
        T = P._unit(np.gradient(P3, self.u, axis=1))
        self.N = P._unit(P._cross(T, np.broadcast_to(left[:, None], T.shape)))
        self.T = T
        self.t, self.b, self.n = t, b, n
        turn = np.linalg.norm(np.diff(T[0], axis=0), axis=1) / np.maximum(size, 1e-9)
        tight = float(np.quantile(turn[: max(len(turn) // 3, 1)], 0.9))     # (its own bend near the foot; 8 % is left for steering)
        spare = 0.7 * max(0.92 / bend - tight / max(1.0 - tight * top, 0.2), 0.15 / bend)
        T0, N0 = T[:, 0], self.N[:, 0]
        falls = -P._dot(t, N0)                              # the slot goes down against the guide's foot (> 0)
        lifts = np.maximum(np.maximum(falls, 0.0) / spare, 0.6)
        want = np.minimum(0.5 * np.maximum(falls, 0.0) * lifts, self.ROOM)
        off = P._dot(Q - P3[:, 0], N0)
        self.lift = (np.clip(off, want, want + self.ROOM) - off) / np.maximum(P._dot(n, N0), 0.5)
        self.Q = Q + self.lift[:, None] * n
        off = self.Q - P3[:, 0]
        rest = np.maximum(np.abs(P._dot(off, N0) - want) - 1e-3, 0.0)
        self.gap = np.stack([P._dot(off, N0), P._dot(off, left), P._dot(off, T0)], axis=1)
        self.slope = np.stack([-falls, P._dot(t, left), P._dot(t, T0) - 1.0], axis=1)
        most = 0.9 * self.u[-1]
        high = np.where(falls > 0.0, lifts, -4.0 * falls * bend) + np.sqrt(6.0 * rest / spare)
        side = 4.0 * np.abs(self.slope[:, 1]) / (0.25 / bend) + np.sqrt(6.0 * np.abs(self.gap[:, 1]) * bend)
        self.over = np.clip(np.stack([high, side, np.maximum(high, side)], axis=1), 0.6, most)

    def length(self, up: float):
        return np.full(len(self.Q), self.u[-1])

    def at(self, s, left: float, up: float):
        """(F, k, 3): the places s (F, k) metres down from the top, for the cable ``left`` and ``up`` in the guide."""
        full, F = self.u[-1], np.arange(len(self.Q))[:, None]
        s = np.asarray(s, float)
        u = np.clip(full - s, 0.0, full)
        i = np.clip(np.searchsorted(self.u, u, side="right") - 1, 0, len(self.u) - 2)
        x = ((u - self.u[i]) / (self.u[i + 1] - self.u[i]))[..., None]
        p, T, N = (a[F, i] * (1.0 - x) + a[F, i + 1] * x for a in (self.P, self.T, self.N))
        flare = 1.0 + FLARE * _smooth(1.0 - np.clip(s, 0.0, full) / full)[..., None]
        p = p + np.maximum(-s, 0.0)[..., None] * T + flare * (left * self.left[:, None] + up * N)
        # from the guide's own foot to where and how the cable lies: up, sideways, along
        N0, T0 = self.N[:, 0], self.T[:, 0]
        for k, axis in enumerate((N0, self.left, T0)):
            turned = P._dot(left * (self.b - self.left) + up * (self.n - N0), axis)
            over = self.over[:, k:k + 1]
            v = np.clip(u / over, 0.0, 1.0)
            p = p + (((self.gap[:, k] + turned)[:, None] * (1.0 + 2.0 * v) + self.slope[:, k:k + 1] * over * v)
                     * (1.0 - v) ** 2)[..., None] * axis[:, None]
        return p


def _corner(a, da, b, db, left, m: int):
    """m points between a and b (F, 3) of a curve that leaves a along da and comes into b along db: seen from the side
    (square to ``left``) a true arc when it can be."""
    def side(v):
        return v - P._dot(v, left)[:, None] * left
    half = 0.5 * np.arccos(np.clip(P._dot(P._unit(side(da)), P._unit(side(db))), -1.0, 1.0))
    size = np.linalg.norm(side(b - a), axis=-1)
    h = 2.0 * size * np.where(half < 1e-4, 0.5, np.tan(0.5 * half) / np.maximum(np.sin(half), 1e-9))
    h = np.minimum(h, 2.5 * size)[:, None, None]
    w = (np.arange(1, m + 1) / (m + 1))[None, :, None]
    return (a[:, None] * (1 + 2 * w) * (1 - w) ** 2 + b[:, None] * w * w * (3 - 2 * w)
            + h * (da[:, None] * w * (1 - w) ** 2 - db[:, None] * w * w * (1 - w)))


# ---------------------------------------------------------------------------------------------------------
# what comes out
# ---------------------------------------------------------------------------------------------------------

@dataclass
class Laid:
    """One cable through the film. Metres along it are counted from its end before the machine (``metres`` 0) to the end that
    was laid first (``length``). Three pieces; ``at(f)`` puts them together:

    * ``ahead`` (a ``Line`` that lies still, going forwards), shown from ``ahead_from[f]`` (where the cable leaves the ground) to
      ``ahead_to[f]`` (its end); nothing when to <= from,
    * ``middle`` (F, n, 3), from the ground to the guide's mouth, ``middle_s`` metres along it. Its last points go on to where the
      cable lies, when the mouth stands beside its line (else they all are the mouth),
    * ``versions[version[f]]`` (a ``Line``, going forwards), shown from ``laid_from[f]`` (its end) to ``laid_to[f]``."""
    name: str
    thickness: float
    bend: float
    length: float
    left: float                             # its place in the guide: left of the middle, above the bottom
    up: float
    pickup: float
    ahead: Line
    ahead_from: np.ndarray
    ahead_to: np.ndarray
    middle: np.ndarray
    middle_s: np.ndarray
    versions: list
    version: np.ndarray
    laid_from: np.ndarray
    laid_to: np.ndarray
    lies: np.ndarray                        # metres that lie behind the machine (below 0: its end is still in the guide)
    drawn: np.ndarray                       # metres drawn in since the first picture (below 0: given back)
    turn: np.ndarray                        # (F, wheels) rad each wheel has turned about +its axis
    ok: np.ndarray                          # (F,) False: no way over the wheels there, the last good one is shown
    where: list = field(default_factory=list)          # [(first point, words)] of the middle's pieces
    smallest: np.ndarray = None             # (F,) the tightest bend of the picture
    tightest: tuple = ()                    # (radius, picture, metres, place, words)

    def at(self, f: int):
        """The whole cable at picture f: points (n, 3) from its end before the machine to the end laid first, and the metres of
        each."""
        parts, metres = [], []
        L, back = self.length, float(self.lies[f])
        if self.ahead_to[f] > self.ahead_from[f] + 1e-9:
            p, s = self.ahead.between(self.ahead_from[f], self.ahead_to[f])
            parts.append(p[::-1])
            metres.append((self.ahead_to[f] - s)[::-1])
        m = L - back - (self.middle_s[f, -1] - self.middle_s[f])
        a, b = max(0.0, float(m[0])), min(L, float(m[-1]))
        if b > a:
            inner = (m > a + 1e-9) & (m < b - 1e-9)
            keep = np.concatenate([[a], m[inner], [b]])
            parts.append(np.stack([np.interp(keep, m, self.middle[f, :, k]) for k in range(3)], axis=1))
            metres.append(keep)
        if back > 1e-9:
            p, s = self.versions[self.version[f]].between(self.laid_from[f], self.laid_to[f])
            parts.append(p[::-1])
            metres.append((L - (s - self.laid_from[f]))[::-1])
        for k in range(len(parts) - 1):                     # where two pieces meet: one point
            parts[k], metres[k] = parts[k][:-1], metres[k][:-1]
        return np.concatenate(parts), np.concatenate(metres)

    def mark(self, metres: float):
        """(F, 3): the place of one mark on the cable at every picture."""
        m = float(metres)
        if not 0.0 <= m <= self.length:
            raise LayError(f"{self.name} is {ut.m(self.length)} long: no place at {ut.m(m)}.")
        F = len(self.middle)
        mouth = self.length - self.lies                     # the metres where it lies again, and where it leaves the ground
        lift = mouth - self.middle_s[:, -1]
        out = np.empty((F, 3))
        rows = np.arange(F)
        x = np.clip(m - lift, 0.0, self.middle_s[:, -1])
        i = np.clip((self.middle_s <= x[:, None]).sum(axis=1) - 1, 0, self.middle.shape[1] - 2)
        a, b = self.middle_s[rows, i], self.middle_s[rows, i + 1]
        w = ((x - a) / np.maximum(b - a, 1e-12))[:, None]
        out[:] = self.middle[rows, i] * (1.0 - w) + self.middle[rows, i + 1] * w
        g = m < lift
        out[g] = self.ahead.at(self.ahead_to[g] - m)
        for v, line in enumerate(self.versions):
            g = np.flatnonzero((m > mouth) & (self.version == v))
            out[g] = line.at(self.laid_from[g] + self.length - m)
        return out


@dataclass
class Lay:
    cables: list                            # [Laid]
    mouth: np.ndarray                       # (F, 3) the middle of the slot's bottom at the guide's mouth, as given
    depth: np.ndarray                       # (F,) below the ground as it was
    layers: int                             # how many layers the cables lie in
    notes: list                             # sentences for the user

    def gaps(self, every: int = 10):
        """How near two cables come, over each other's surfaces: [(gap, i, j, picture, place)], the nearest place of every pair,
        looked at in one picture out of ``every`` (the last one too). Below 0: one goes through the other."""
        out = []
        F = len(self.depth)
        frames = sorted({*range(0, F, max(int(every), 1)), F - 1})
        for j in range(len(self.cables)):
            for i in range(j):
                a, b = self.cables[i], self.cables[j]
                r = 0.5 * (a.thickness + b.thickness)
                best = (math.inf, 0, None)
                for f in frames:
                    gap, spot = _near(_part(a, f), _part(b, f))
                    if gap < best[0]:
                        best = gap, f, spot
                out.append((best[0] - r, i, j, best[1], best[2]))
        return out


def _part(c: Laid, f: int):
    """The cable round the machine at picture f: the middle and 2 m on both sides."""
    p, m = c.at(f)
    lift = c.length - c.lies[f] - c.middle_s[f, -1]
    keep = (m > lift - 2.0) & (m < c.length - c.lies[f] + 2.0)
    return p[keep] if keep.sum() > 1 else p


def _near(p, q):
    """The shortest way between two polylines (points of each against the pieces of the other), and where."""
    best = (math.inf, None)
    (mp, hp), (mq, hq) = (((c[1:] + c[:-1]) / 2, 0.5 * np.linalg.norm(np.diff(c, axis=0), axis=1)) for c in (p, q))
    apart = np.sqrt(np.maximum((mp ** 2).sum(1)[:, None] + (mq ** 2).sum(1)[None] - 2.0 * mp @ mq.T, 0.0)) if len(mp) and len(mq) else None
    for a, b, ha, hb, far in ((p, q, hp, hq, apart), (q, p, hq, hp, None if apart is None else apart.T)):
        if far is None:
            continue
        # task 0879b: each piece only against those of the other that can be the nearest to a place on it, and only where the two can be nearest
        near = far - hb[None] <= far.min(axis=1)[:, None] + 2.0 * ha[:, None] + 1e-6
        near &= far - ha[:, None] - hb[None] <= far.min() + 0.06
        i, j = np.nonzero(near)
        d, start = np.diff(b, axis=0)[j], b[j]
        ll = np.maximum((d * d).sum(axis=1), 1e-18)
        cut = np.maximum(np.ceil(2.0 * ha[i] / 0.1 - 1e-9), 1).astype(int) + 1
        pair = np.repeat(np.arange(len(i)), cut)
        w = (np.arange(len(pair)) - np.repeat(np.cumsum(cut) - cut, cut)) / np.repeat(cut - 1, cut)
        x = a[i[pair]] + (a[i[pair] + 1] - a[i[pair]]) * w[:, None]
        rel = x - start[pair]
        s = np.clip((rel * d[pair]).sum(axis=1) / ll[pair], 0.0, 1.0)
        dist = np.linalg.norm(rel - s[:, None] * d[pair], axis=1)
        k = int(np.argmin(dist))
        if dist[k] < best[0]:
            best = float(dist[k]), x[k]
    return best


# ---------------------------------------------------------------------------------------------------------
# the film
# ---------------------------------------------------------------------------------------------------------

def _numbers(a, shape, what: str):
    try:
        a = np.array(np.broadcast_to(np.asarray(a, float), shape))
    except (TypeError, ValueError):
        raise LayError(f"{what}: these numbers do not fit here, or not the film's pictures.") from None
    if not np.isfinite(a).all():
        raise LayError(f"{what}: there is something in it that is no number.")
    return a


def _number(v, what: str, more: bool = True) -> float:
    """v as a number that is more than nothing (``more`` False: not less than nothing)."""
    try:
        v = float("no" if isinstance(v, str) else v)
    except (TypeError, ValueError):
        raise LayError(f"{what} must be a number.") from None
    if not math.isfinite(v) or v < 0.0 or (more and v == 0.0):
        raise LayError(f"{what} must be more than nothing." if more else f"{what} cannot be less than nothing.")
    return v


def _checked(cables) -> list:
    """The cables with every number read and looked at."""
    try:
        cables = list(cables)
    except TypeError:
        cables = []
    if not 1 <= len(cables) <= MOST:
        raise LayError(f"One guide takes 1 to {MOST} cables.")
    out = []
    for i, c in enumerate(cables):
        if not isinstance(c, Cable):
            raise LayError(f"Cable {i + 1} is no cable.")
        name = _name(cables, i)
        try:
            wheels = list(c.wheels)
        except TypeError:
            wheels = []
        if not wheels:
            raise LayError(f"{name} runs over no wheel of the machine.")
        for k, w in enumerate(wheels):
            if not isinstance(w, P.Wheel):
                raise LayError(f"{name}, wheel {k + 1} is no wheel.")
            side = 1 if w.side == 1 else -1 if w.side == -1 else None
            if side is None:
                raise LayError(f"{name}, wheel {k + 1}: its side must be 1 or -1.")
            wheels[k] = P.Wheel(w.centre, w.axis, _number(w.radius, f"{name}: the radius of wheel {k + 1}"), side)
        rims = c.rims
        if rims is not None:
            if not isinstance(rims, (list, tuple, np.ndarray)) or len(rims) != len(wheels):
                raise LayError(f"{name}: one radius per wheel says where the cable runs on it.")
            rims = [_number(x, f"{name}: the radius where it runs on wheel {k + 1}") for k, x in enumerate(rims)]
        out.append(replace(
            c, wheels=wheels, rims=rims, thickness=_number(c.thickness, f"{name}: its thickness"),
            bend=None if c.bend is None else _number(c.bend, f"{name}: its bend radius"),
            pickup=None if c.pickup is None else _number(c.pickup, f"{name}: the distance where it is picked up"),
            ahead=None if c.ahead is None else _number(c.ahead, f"{name}: the metres before the machine", False)))
    return out


def _heights(ground):
    if ground is None:
        ground = 0.0
    if callable(ground):
        def read(x, y):
            try:
                z = np.array(np.broadcast_to(np.asarray(ground(x, y), float), np.shape(x)))
            except (TypeError, ValueError):
                raise LayError("The ground must give one height for every place it is asked.") from None
            if not np.isfinite(z).all():
                raise LayError("The ground has a hole where the cable lies.")
            return z
        return read
    try:
        level = float(ground)
    except (TypeError, ValueError):
        level = math.nan
    if not math.isfinite(level):
        raise LayError("The ground must be a height or heights.")
    return lambda x, y: np.full(np.shape(x), level)


def _turned(M, p):
    return np.einsum("fij,fj->fi", M[:, :3, :3], p)


def lay(poses, cables, guide: Guide, ground=None, depth=None, *, forward=(1.0, 0.0, 0.0), behind: float = 20.0,
        draw_from: str = "ahead", runs_out: int | None = None) -> Lay:
    """The film: ``poses`` (F, 4, 4) = where the machine stands at every picture (its coordinates → the world).

    ``ground``: heights as they were before the machine came, ``f(x, y)`` for arrays, a number, or None (0).
    ``depth``: metres from that ground down to the slot's bottom at the mouth, one or per picture; None: the guide's mouth
    itself lies on the bottom. ``forward``: the way the machine drives, in its own coordinates. ``behind``: metres of cable
    that lie behind the mouth already at the first picture (0: its end is just there). ``draw_from``: "ahead" or "behind" – which
    end moves when the middle needs more or less cable. ``runs_out``: from this picture on no cable is in the guide any more: whatever it does
    then, what lies behind it keeps lying.

    Raises ``LayError`` with a sentence when it cannot be; what goes but is worth knowing is in ``Lay.notes``."""
    try:
        M = np.asarray(poses, float)
    except (TypeError, ValueError):
        M = np.zeros(0)
    if M.ndim != 3 or M.shape[1:] != (4, 4) or not len(M) or not np.isfinite(M).all():
        raise LayError("The machine's places must be one 4 x 4 matrix per picture.")
    if (np.abs(M[:, :3, :3] @ M[:, :3, :3].transpose(0, 2, 1) - np.eye(3)) > 1e-3).any():
        raise LayError("The machine's places must move and turn it, not make it larger or smaller.")
    F = len(M)
    cables = _checked(cables)
    if not isinstance(guide, Guide):
        raise LayError("The cables need a guide to go down through.")
    if draw_from not in ("ahead", "behind"):
        raise LayError("Cable is drawn in from the end before the machine or from the end behind it.")
    behind = _number(behind, "The metres that lie behind the machine already", False)
    width = _number(guide.width, "The guide's width")
    foot = None if guide.radius is None else _number(guide.radius, "The guide's radius")
    read = _heights(ground)
    notes: list[str] = []
    thick = np.array([c.thickness for c in cables])
    bends = np.array([c.bend if c.bend is not None else BEND * c.thickness for c in cables])
    order = guide.order
    if order is None:                                       # left to right as their last wheels; or the flattest one lowest
        ends = [np.asarray(c.wheels[-1].centre, float).reshape(-1, 3)[0] for c in cables]
        order = sorted(range(len(cables)), key=(lambda i: -ends[i][1]) if guide.arrange == "beside" else
                       (lambda i: ends[i][2] + float(cables[i].wheels[-1].radius)))
    place, layers = lanes(thick, width, guide.arrange, order, guide.gap)
    if layers > 1 and guide.arrange == "beside":
        notes.append(f"The cables do not fit beside each other in a guide {ut.mm(width)} wide: they lie in {layers} layers.")
    bend = float(bends.max())
    foot = foot or bend
    top = float(place[:, 1].max())
    reach = float((np.abs(place[:, 0]) + 0.5 * thick).max())
    play = max(0.5 * width - reach, ON_LINE)

    fw = _numbers(forward, (3,), "The machine's forward direction")
    h = P._unit((M[:, :3, :3] @ fw)[:, :2])
    if (np.linalg.norm((M[:, :3, :3] @ fw)[:, :2], axis=1) < 1e-6).any():
        raise LayError("The machine's forward direction points straight up or down.")
    bm = np.stack([-h[:, 1], h[:, 0], np.zeros(F)], axis=1)                     # the machine's left
    mouth_m = _numbers(guide.mouth, (F, 3), "The guide's mouth")
    mouth = _turned(M, mouth_m) + M[:, :3, 3]
    level = read(mouth[:, 0], mouth[:, 1])
    depth = np.array(level - mouth[:, 2]) if depth is None else _numbers(depth, (F,), "The depth")
    out_at = F if runs_out is None else min(max(int(runs_out), 0), F - 1)
    depth[out_at:] = depth[min(out_at, F - 1)]
    mouth = np.concatenate([mouth[:, :2], (level - depth)[:, None]], axis=1)

    # ---- the laid lines: the way of the mouth, its bottom, a stiff line on it, and each cable's own beside it
    ds = min(max(float(bends.min()) / 12.0, 0.05), 0.25)
    step = np.diff(mouth[:, :2], axis=0)
    backs = float(np.linalg.norm(step, axis=1)[(step * h[1:]).sum(axis=1) < 0.0].sum()) if F > 1 else 0.0
    way = _Way(np.concatenate([mouth[:, :2], depth[:, None]], axis=1), h, behind + backs + 5.0)
    bows, wants = _swings(way, depth, h, bend), max(b + abs(y) for b, y in zip(bends, place[:, 0])) * WIDER
    bow = {}                                                                    # picture -> (points (BOW, 3) from the mouth back, headings)
    node = np.empty(F)                                                          # the mouth's place, in points of its line
    pull, settle = np.zeros((F, 3)), np.zeros(F)
    Q, tQ, bQ, nQ = (np.empty((F, 3)) for _ in range(4))
    lines = [[] for _ in cables]
    base = b = nn = t = marks = None                        # marks: (the way's metres, the line's points) of one version
    off_bottom = (0.0, 0)
    for v, (pts, cum) in enumerate(zip(way.lists, way.cums)):
        g = np.flatnonzero(way.version == v)
        d = pts[-1, :2] - pts[:, :2]                        # it ends straight on: as its last 0.3 m went
        size = np.linalg.norm(d, axis=1)
        d, size = d[np.flatnonzero(size >= min(0.3, size.max()))[-1]], min(0.3, size.max())
        out = P._unit(d) if size > 0.1 and d @ way.heads[v] > 0.5 * np.linalg.norm(d) else way.heads[v]
        ctrl = np.concatenate([pts, [[*(pts[-1, :2] + out * bend), pts[-1, 2]]]])      # a bit further than it gets
        start, k, stays, keep = 0.0, 0, 0, None
        if v:
            # what lay before stays as it is, the last metres as the mouth beside them pulled them
            f = g[0] - 1
            start = float(node[f])
            k = min(int(start) + 1, len(base))
            s_ = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(base[:k], axis=0), axis=1))])
            here = s_[-1] + (start - (k - 1)) * ds
            x = _smooth(1.0 - (here - s_) / settle[f]) if settle[f] > 0.0 else np.zeros(k)
            keep = base[:k] + x[:, None] * pull[f]
            stays = max(int(np.argmax(x > 0.0)) if (x > 0.0).any() else k, 1) - 1
            if f in bow:                                    # it turned on the spot: the bow stays where it lies
                more, _head = bow[f]
                more = Line(more[::-1])
                keep = np.concatenate([keep, more.at(np.arange((k - start) * ds, more.s[-1] + 1e-9, ds))])
                start += more.s[-1] / ds
                k = len(keep)
        flat, at = _dense(ctrl, ds, (k - start) * ds)
        fresh = np.stack([np.append(cum, cum[-1] + bend), start + at / ds])
        marks = fresh if marks is None else np.concatenate([marks[:, marks[0] < cum[0]], fresh], axis=1)
        node[g] = np.interp(way.u[g], *marks)
        raw = np.concatenate([flat[:, :2], (read(flat[:, 0], flat[:, 1]) - flat[:, 2])[:, None]], axis=1)
        if keep is not None:                                # from where the cable is in the guide onto its bottom
            q0 = np.array([*pts[0, :2], float(read(pts[:1, 0], pts[:1, 1])[0]) - pts[0, 2]])
            gap = _base_at(base, start) + pull[f] - q0 if f not in bow else np.zeros(3)
            size = float(np.linalg.norm(gap))
            if size > 1e-4:
                raw += gap * (1.0 - _smooth((np.arange(len(raw)) + k - start) * ds / _reach(size, bend)))[:, None]
        old = base, b, nn, t
        base = stiff_line(raw if keep is None else np.concatenate([keep, raw]), bend, play, keep)
        t = P._unit(np.gradient(base, axis=0))
        size = np.linalg.norm(t[:, :2], axis=1)
        good = size > 0.2
        if not good.any():
            good[:] = True
        n_ = np.arange(len(t))
        plan = np.stack([np.interp(n_, n_[good], (t[:, k] / np.maximum(size, 1e-9))[good]) for k in (0, 1)], axis=1)
        plan = P._unit(plan)
        b = np.stack([-plan[:, 1], plan[:, 0], np.zeros(len(t))], axis=1)
        nn = P._unit(P._cross(t, b))
        if stays:                                           # … to the last digit, each cable beside it too
            b[:stays], nn[:stays], t[:stays] = (x[:stays] for x in old[1:])
        for i in range(len(cables)):
            lines[i].append(Line(base + place[i, 0] * b + place[i, 1] * nn, t))
        if len(g):
            i0 = np.minimum(node[g].astype(int), len(base) - 2)
            w = (node[g] - i0)[:, None]
            e = mouth[g] - (base[i0] * (1 - w) + base[i0 + 1] * w)
            bb = P._unit(b[i0] * (1 - w) + b[i0 + 1] * w)
            side = P._dot(e, bb)
            rest = e - side[:, None] * bb
            up = np.linalg.norm(rest, axis=1)
            room = 0.1 * bend                               # the cables lie loose in the guide: so far off counts as in it
            x = (np.sign(side) * np.maximum(np.abs(side) - play, 0.0))[:, None] * bb \
                + (np.maximum(up - room, 0.0) / np.maximum(up, 1e-12))[:, None] * rest
            size = np.linalg.norm(x, axis=1)
            x[size <= 1e-4] = 0.0
            pull[g] = x
            tQ[g] = P._unit(t[i0] * (1 - w) + t[i0 + 1] * w)
            bQ[g] = bb
            nQ[g] = P._unit(nn[i0] * (1 - w) + nn[i0 + 1] * w)
            Q[g] = base[i0] * (1 - w) + base[i0 + 1] * w + x
            settle[g] = np.where(size > 1e-4, _reach(size, bend), 0.0)
            for f0, f1, open_ in bows:
                if way.version[f0] != v:
                    continue
                f = np.arange(f0, f1 + 1)
                a = np.arctan2(h[f0 - 1:f1 + 1, 1], h[f0 - 1:f1 + 1, 0])
                a = np.unwrap(a)
                s_ = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(base, axis=0), axis=1))])
                s0 = float(np.interp(node[f0 - 1], n_, s_))
                got = _bows(base, s_, t, s0, open_, mouth[f, :2], a[1:], wants)
                if got is None:
                    continue
                s1, p, head = got
                z = read(p[..., 0], p[..., 1])
                m = np.concatenate([np.zeros((len(f), 1)), np.cumsum(np.linalg.norm(np.diff(p, axis=1), axis=2), axis=1)], axis=1)
                z += (_base_at(base, float(np.interp(s1, s_, n_)))[2] - z[:, :1]) * (1.0 - _smooth(m / (0.5 * m[:, -1:])))     # (it may still come
                #                                                                                                       up out of the slot there)
                z += (_bridged(z, m, 3.0 * bend) - z) * _smooth(m / 0.6)
                for i, j in enumerate(f):
                    bow[int(j)] = np.concatenate([p[i], z[i][:, None]], axis=1)[::-1], head[i][::-1]
                node[f], pull[f], settle[f] = np.interp(s1, s_, n_), 0.0, 0.0
                Q[f] = np.concatenate([p[:, -1], z[:, -1:]], axis=1)
                go = np.concatenate([np.stack([np.cos(a[1:]), np.sin(a[1:])], axis=1), np.zeros((len(f), 1))], axis=1)
                run = np.maximum(np.linalg.norm(p[:, -1] - p[:, -4], axis=1), 1e-6)
                tQ[f] = P._unit(go + _UP * ((z[:, -1] - z[:, -4]) / run)[:, None])
                bQ[f] = np.stack([-go[:, 1], go[:, 0], go[:, 2]], axis=1)
                nQ[f] = P._unit(P._cross(tQ[f], bQ[f]))
            hi = int(math.ceil(node[g].max())) + 1
            lift = (base[k:, 2] - raw[:, 2])[:max(hi - k, 0)]
            if len(lift) and lift.max() > off_bottom[0]:
                off_bottom = float(lift.max()), int(g[np.argmin(np.abs(node[g] - k - np.argmax(lift)))])
    # (seen from its line: the mouth went up or down beside it)
    f = int(np.argmax(settle))
    if settle[f] > 1.0:
        word = "beside" if abs(pull[f, 2]) < 0.7 * np.linalg.norm(pull[f]) else "above" if pull[f, 2] > 0.0 else "below"
        notes.append(f"The guide's mouth stands {ut.m(float(np.linalg.norm(pull[f])), 2)} {word} the cables' line in picture {f + 1}: "
                     f"they are pulled along with it, over {ut.m(settle[f])} behind it.")
    if off_bottom[0] > 0.05:
        notes.append(f"The slot's bottom has a corner the cables cannot follow: they lie up to {ut.m(off_bottom[0], 2)} above it "
                     f"(picture {off_bottom[1] + 1}).")

    # ---- the top of the guide
    own = None if guide.line is None else _guide_line(guide.line, F)
    if own is not None:
        entry_m = own[:, 0]
    elif guide.entry is not None:
        entry_m = _numbers(guide.entry, (F, 3), "The guide's top")
    else:
        # over its foot, half as high above the ground as the lowest last wheel
        last = min(float(np.min(np.asarray(c.wheels[-1].centre, float).reshape(-1, 3)[:, 2])) for c in cables)
        entry_m = mouth_m + fw / np.linalg.norm(fw) * (foot + top)
        entry_m[:, 2] = 0.5 * last
    entry = _turned(M, entry_m) + M[:, :3, 3]
    if own is None:
        down = _Down(entry, Q, tQ, bQ, nQ, bm, foot, top)
    else:
        side = P._unit(M[:, :3, :3] @ P._unit(P._cross(_UP, fw)))
        down = _Drawn(np.einsum("fij,fkj->fki", M[:, :3, :3], own) + M[:, None, :3, 3], Q, tQ, bQ, nQ, side, bend, top)
        Q = down.Q
        pull = pull + down.lift[:, None] * nQ
        size = np.linalg.norm(pull, axis=1)
        settle = np.where(size > 1e-4, np.maximum(settle, _reach(size, 2.5 * bend)), settle)     # (the slot bends there itself)
        if out_at < F:                                      # empty from there on: it lets them down
            # (over 0.8 m, or what is left of its way: a guide that ends higher over the bottom left them in the air at the last picture)
            gone = _smooth((way.u[out_at:] - way.u[out_at]) / min(0.8, max(0.9 * float(way.u[-1] - way.u[out_at]), 0.1)))
            pull[out_at:], settle[out_at:] = pull[out_at] * (1.0 - gone)[:, None], settle[out_at]
        for v, line in enumerate(lines[0]):
            g = np.flatnonzero((way.version == v) & (settle > 0.0) & ~np.isin(np.arange(F), list(bow)))
            if len(g):
                k = np.minimum(node[g].astype(int), len(line.s) - 2)
                settle[g] = _gently(line, line.s[k] + (line.s[k + 1] - line.s[k]) * (node[g] - k), pull[g], settle[g], bend, g)
        f = int(np.argmax(np.abs(down.lift[:out_at + 1])))
        if abs(down.lift[f]) > 0.3:
            word = "above" if down.lift[f] > 0.0 else "below"
            notes.append(f"The guide's foot stands {ut.m(abs(float(down.lift[f])), 2)} {word} where the cables lie in picture {f + 1}: "
                         f"they come to it over {ut.m(float(settle[f]))} behind the guide.")
    # the corner there, the same for all: how the cables come to it on the whole, and the sharpest of them
    zero = np.zeros((F, 1))
    go = P._unit(down.at(zero + 1e-4, 0.0, 0.0)[:, 0] - down.at(zero, 0.0, 0.0)[:, 0])
    come = [_arrives(cables, i, M, entry, go) for i in range(len(cables))]
    sharp = np.max([np.arccos(np.clip(P._dot(d, go), -1.0, 1.0)) for d in come], axis=0)
    mean = np.sum(come, axis=0) + 1e-9 * go
    mean = P._unit(mean - P._dot(mean, bm)[:, None] * bm)
    outer = np.sign(P._dot(down.at(zero, 0.0, 1.0)[:, 0] - down.at(zero, 0.0, 0.0)[:, 0], mean))
    corner = (np.tan(np.minimum(0.5 * sharp, 1.2)), np.tan(np.minimum(0.5 * np.arccos(np.clip(P._dot(mean, go), -1.0, 1.0)), 1.2)),
              outer, bend if own is None else 1.08 * bend, top)              # (a guide's own line goes on bending below its top)

    out = []
    for i, c in enumerate(cables):
        out.append(_one(cables, i, M, h, bm, read, float(bends[i]), place[i], lines[i], way.version, node,
                        down, corner, pull, settle, bow, behind, draw_from, notes))
    laid = Lay(out, mouth, depth, layers, notes)
    for gap, i, j, f, _ in laid.gaps(max(F // 10, 1)) if len(cables) > 1 else ():
        if gap < -1e-3:
            notes.append(f"{_name(cables, i)} and {_name(cables, j)} go through each other (picture {f + 1}): give their wheels "
                         "more room, or another order in the guide.")
    return laid


def _guide_line(line, F: int):
    """``Guide.line`` checked: (F, k, 3)."""
    try:
        q = np.asarray(line, float)
    except (TypeError, ValueError):
        q = np.zeros(0)
    if q.ndim == 2:
        q = np.broadcast_to(q, (F,) + q.shape)
    if q.ndim != 3 or q.shape[0] != F or q.shape[1] < 3 or q.shape[2] != 3 or not np.isfinite(q).all() \
            or (np.linalg.norm(np.diff(q[0], axis=0), axis=1) < 1e-4).any():
        raise LayError("The guide's own line needs three points or more from its top to its foot.")
    return q


def _arrives(cables, i, M, entry, go):
    """(F, 3): the direction a cable comes from its last wheel to the top of the guide."""
    w, F = cables[i].wheels[-1], len(M)
    c = _numbers(w.centre, (F, 3), f"{_name(cables, i)}, its last wheel")
    a = P._unit(_numbers(w.axis, (F, 3), f"{_name(cables, i)}, its last wheel"))
    top = P._unit(_UP - a * a[:, 2:3] + 1e-9)
    E = np.einsum("fji,fj->fi", M[:, :3, :3], entry - M[:, :3, 3])
    p = P.solve_frames(c + top * float(w.radius), c[:, None], a[:, None], [float(w.radius)], [1 if w.side >= 0 else -1], E,
                       start_on_wheel=True, held=True)
    d = P._unit(_turned(M, p["points"][:, -1] - p["points"][:, -2]))
    return np.where((p["ok"] & (np.abs(d).sum(axis=1) > 0.5))[:, None], d, go)


def _one(cables, i, M, h, bm, read, bend, place, lines, version, node, down, corner, pull, settle, bow, behind, draw_from,
         notes) -> Laid:
    """One cable through the film (see ``lay``)."""
    c, name, F = cables[i], _name(cables, i), len(M)
    left, up, r = float(place[0]), float(place[1]), 0.5 * c.thickness
    R3, t3 = M[:, :3, :3], M[:, :3, 3]
    W = len(c.wheels)
    centres = np.stack([_numbers(w.centre, (F, 3), f"{name}, wheel {k + 1}") for k, w in enumerate(c.wheels)], axis=1)
    axes = P._unit(np.stack([_numbers(w.axis, (F, 3), f"{name}, wheel {k + 1}") for k, w in enumerate(c.wheels)], axis=1))
    rad = np.array([float(w.radius) for w in c.wheels])
    sides = np.array([1 if w.side >= 0 else -1 for w in c.wheels])
    C1 = np.einsum("fij,fj->fi", R3, centres[:, 0]) + t3
    A1 = np.einsum("fij,fj->fi", R3, axes[:, 0])
    if (np.linalg.norm(A1[:, :2], axis=1) < 0.2).any():
        raise LayError(f"{name}: its first wheel lies flat, so the cable cannot come up to it from the ground.")

    # ---- the line before the machine
    ds = min(max(bend / 12.0, 0.05), 0.25)
    high = C1[:, 2] + np.where(_over(A1, sides[0], h), rad[0], -rad[0]) - (read(C1[:, 0], C1[:, 1]) + r)
    tall = max(float(np.median(high)), 0.1)
    reach = float(c.pickup) if c.pickup else rad[0] + max(math.sqrt(6.0 * tall * bend), 2.0 * tall)
    least = rad[0] + max(float(high.max()), 0.0) / 4.0
    if reach < least:
        notes.append(f"{name}: picked up {ut.m(reach)} before its first wheel is too steep for a wheel this high: {ut.m(least)} is used.")
        reach = least
    q = C1[:, :2]
    step = np.diff(q, axis=0)
    back = float(np.linalg.norm(step, axis=1)[(step * h[1:]).sum(axis=1) < 0.0].sum()) if F > 1 else 0.0
    if c.line is None:
        pts = _under(q, h, bend, bow)
    else:
        try:
            pts = np.asarray(c.line, float)[:, :2]
        except (TypeError, ValueError, IndexError):
            pts = np.zeros((0, 2))
        if len(pts) < 2 or not np.isfinite(pts).all():
            raise LayError(f"{name}: the line it lies on needs two points or more.")
        pts = pts[np.concatenate([[True], np.linalg.norm(np.diff(pts, axis=0), axis=1) > STEP])]
        if len(pts) < 2:
            raise LayError(f"{name}: the line it lies on needs two points or more.")
        if (pts[-1] - pts[0]) @ (q[-1] - q[0] + 1e-3 * h[0]) < 0.0:
            pts = pts[::-1]                                 # it goes the way the machine goes
    first, last = h[0], h[-1]
    if len(pts) > 1:
        cum = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        k0, k1 = min(int(np.searchsorted(cum, 0.2)), len(pts) - 1), max(int(np.searchsorted(cum, cum[-1] - 0.2)) - 1, 0)
        first, last = P._unit(pts[k0] - pts[0]), P._unit(pts[-1] - pts[k1])
    room = back + reach + 10.0
    far = reach + LEFT_AHEAD + 10.0 + (c.ahead or 0.0)
    pts = np.concatenate([[pts[0] - first * room], pts, [pts[-1] + last * far]])
    flat, at = _dense(pts, ds)
    ahead = Line(stiff_line(np.concatenate([flat, (read(flat[:, 0], flat[:, 1]) + r)[:, None]], axis=1), bend, max(0.3, 0.3 * bend)))
    under = _follow(ahead.points[:, :2], ahead.s, q, float(at[1]) if c.line is None else None)      # beside the first wheel

    aside = np.linalg.norm(q - ahead.at(under)[:, :2], axis=1)
    f = int(np.argmax(aside))
    if aside[f] > 1.0:
        notes.append(f"{name} lies {ut.m(aside[f])} beside the way of its first wheel in picture {f + 1}: it is picked up from there.")

    # ---- the mouth, the way down to it, and what lies between the mouth and where the cable lies again
    s_mouth, end = np.empty(F), np.empty((F, 3))
    tail = np.zeros((F, 0, 3))
    if settle.any() or bow:
        n = BOW if bow else SETTLE                          # (without a bow the rest of its points lie at the end: close ones read as tight bends)
        back = np.maximum(1.0 - np.arange(1, n + 1) / SETTLE, 0.0)
        tail = np.empty((F, len(back), 3))
    for v, line in enumerate(lines):
        g = np.flatnonzero(version == v)
        k = np.minimum(node[g].astype(int), len(line.s) - 2)
        s_mouth[g] = line.s[k] + (line.s[k + 1] - line.s[k]) * (node[g] - k)
        end[g] = line.at(s_mouth[g]) + pull[g]
        if tail.shape[1] and len(g):
            tail[g] = line.at(s_mouth[g, None] - settle[g, None] * (1.0 - back)) + pull[g, None] * _smooth(back)[:, None]
    s_lies = s_mouth - settle
    for f, (p, head) in bow.items():                        # it turns on the spot: they lie in a bow behind the mouth
        m = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        p = p + left * np.stack([-np.sin(head), np.cos(head), 0.0 * head], axis=1) + [0.0, 0.0, up]
        if settle[f] > 0.0:
            p = p + pull[f] * _smooth(1.0 - m / min(settle[f], m[-1]))[:, None]
        end[f], tail[f] = p[0], p[1:]
        s_lies[f] = s_mouth[f]
    sharp, bent, outer, widest, top = corner
    shift = -up * outer * bent                              # its corner lies where its two straights meet
    full = down.length(up)
    shift = np.minimum(shift, 0.3 * full)
    wide = (widest + np.where(outer > 0, up, top - up)) * sharp + 0.02
    top_at = down.at(shift[:, None], left, up)[:, 0]

    counts = None
    loose_n = SAG if c.ahead is not None else 0             # (only a cable with an end can hang loose there)

    def over_machine(T):
        E_m = np.einsum("fji,fj->fi", R3, top_at - t3)
        T_m = np.einsum("fji,fj->fi", R3, T - t3)
        return P.solve_frames(T_m, centres, axes, rad, sides, E_m, start_on_wheel=True, counts=counts, held=True,
                              ease=EASE)

    def middle(dist):
        lam = under + dist
        p, way = ahead.at(lam), -ahead.way(lam)
        span, T, slope = _span(p, way, C1, A1, h, float(rad[0]), int(sides[0]))
        _over_humps(span, read(span[..., 0], span[..., 1]) + r)
        res = over_machine(T)
        run = np.einsum("fij,fnj->fni", R3, res["points"]) + t3[:, None]
        # the corner at the top of the guide
        low = run[:, -2]
        d = run[:, -1] - low
        far = np.linalg.norm(d, axis=1)
        d = d / np.maximum(far, 1e-9)[:, None]
        cut = np.minimum(np.minimum(wide, 0.8 * far), 0.45 * (full - shift))
        # (measured without what goes to the left or right: cables from different sides then turn the corner alike)
        flat = 1.0 / np.sqrt(np.maximum(1.0 - P._dot(d, bm) ** 2, 0.1))[:, None]
        cut = np.minimum(cut, 0.9 * far / flat[:, 0])
        a = run[:, -1] - d * flat * cut[:, None]
        cut = cut + shift
        s = cut[:, None] + (full - cut)[:, None] * np.linspace(0.0, 1.0, DOWN)
        rest = down.at(s, left, up)
        rest += _smooth(np.linspace(0.0, 1.0, DOWN))[:, None] * (end - rest[:, -1])[:, None]
        way = P._unit(down.at((cut + 1e-4)[:, None], left, up)[:, 0] - rest[:, 0])
        free = low[:, None] + (a - low)[:, None] * np.linspace(0.0, 1.0, loose_n + 2)[1:-1, None]
        pts = np.concatenate([span[:, :-1], run[:, :-1], free, a[:, None], _corner(a, d * flat, rest[:, 0], way, bm, CORNER), rest, tail], axis=1)
        ms = np.concatenate([np.zeros((F, 1)), np.cumsum(np.linalg.norm(np.diff(pts, axis=1), axis=2), axis=1)], axis=1)
        return pts, ms, res, slope

    dist = np.full(F, reach)
    pts, ms, res, slope = middle(dist)
    if not res["ok"].any():
        raise LayError(f"{name}: no way over the machine. {next(iter(res['problems'].values()))}")
    if c.ahead is not None:                                 # room on the first wheel for the end that is drawn up to it
        counts = res["counts"] + np.where(np.arange(W) == 0, 24, 0)
        pts, ms, res, slope = middle(dist)
    size = ms[:, -1]

    # ---- the metres
    if c.ahead is not None:
        length = behind + s_lies[0] - s_mouth[0] + size[0] + float(c.ahead)
    else:
        most = under + reach
        length = behind + float((size + s_lies - s_mouth[0] + most.max() - most).max()) + LEFT_AHEAD
    back_m = np.empty(F)                                    # metres that lie behind it
    if draw_from == "ahead":
        back_m[:] = behind + s_lies - s_mouth[0]
    else:
        back_m[0] = behind + s_lies[0] - s_mouth[0]
        for f in range(1, F):
            lies = back_m[f - 1] + size[f - 1] < length     # the end before the machine still lies on the ground
            back_m[f] = back_m[f - 1] + (under[f] - under[f - 1] + size[f - 1] - size[f] if lies else s_lies[f] - s_lies[f - 1])
    loose = back_m + size > length + 1e-9                   # its end has come up: it is drawn in towards the wheel
    if loose.any():
        g = np.flatnonzero(loose)
        a = 1.1 * bend                                      # (no steeper up from the ground than a hanging line this wide at its foot)
        least = min(max(least, rad[0] + a * math.acosh(1.0 + max(float(high.max()), 0.0) / a)), reach)
        tries = np.linspace(least, reach, 40)
        lam = under[g, None] + tries
        p, way = ahead.at(lam), -ahead.way(lam)
        shape = lam.shape + (3,)
        sp, _, sl = _span(p, way, np.broadcast_to(C1[g, None], shape), np.broadcast_to(A1[g, None], shape),
                          np.broadcast_to(h[g, None], lam.shape + (2,)), float(rad[0]), int(sides[0]))
        ell = np.linalg.norm(np.diff(sp, axis=-2), axis=-1).sum(axis=-1)
        turned = rad[0] * (sl - slope[g, None]) * (1.0 if _over(A1, sides[0], h)[0] else -1.0)
        sizes = ell + turned
        sizes += (size[g] - sizes[:, -1])[:, None]
        want = length - back_m[g]
        for a, f in enumerate(g):
            dist[f] = np.interp(want[a], sizes[a], tries)
        gain = np.maximum(np.gradient(sizes, tries, axis=1), 0.3)
        for _ in range(4):
            pts, ms, res, slope = middle(dist)
            size = ms[:, -1]
            miss = np.where((dist[g] > least + 1e-9) | (want > size[g]), want - size[g], 0.0)
            if np.abs(miss).max() < 1e-3:
                break
            for a, f in enumerate(g):
                dist[f] += miss[a] / np.interp(dist[f], tries, gain[a])
            dist = np.clip(dist, least, reach)
    a_from = under + dist
    a_to = np.where(loose, a_from, a_from + (length - back_m - size))
    a_from = np.maximum(a_from, a_to - length)              # (gone back past its laid end: it lies before the machine)
    past = np.flatnonzero(back_m + size < -1e-3)
    if len(past):
        notes.append(f"The machine has gone back past the end of {name} in picture {past[0] + 1}: it lies before the machine.")
    drawn = np.empty(F)
    if draw_from == "ahead":
        drawn[:] = np.where(loose, np.nan, a_to[0] - a_to)
    else:
        drawn[:] = np.where(loose, np.nan, (s_lies - back_m) - (s_lies[0] - back_m[0]))
    if loose[0]:
        drawn[0] = 0.0
    keep = np.maximum.accumulate(np.where(np.isfinite(drawn), np.arange(F), 0))
    drawn = drawn[keep]

    # ---- the wheels
    first = res["first"] + SPAN - 1
    counts = res["counts"]
    rows = np.arange(W)
    mid = first + counts // 2
    run = back_m[:, None] + size[:, None] - ms[:, mid]      # the metres (from the laid end) on each wheel
    on = (run > 0.0) & (run < length)
    step = np.diff(np.clip(run, 0.0, length), axis=0, prepend=np.clip(run[:1], 0.0, length))
    # … at one angle of the wheel: the place it is read at goes round it when the machine nods
    u = res["points"][:, res["first"] + counts // 2] - centres
    zero = np.where(np.abs(axes[..., 2:3]) < 0.9, _UP, [1.0, 0.0, 0.0])
    zero = P._unit(zero - axes * P._dot(zero, axes)[..., None])
    angle = np.unwrap(np.arctan2(P._dot(u, P._cross(axes, zero)), P._dot(u, zero)), axis=0)
    step[1:] += np.where(on[1:] & on[:-1], sides * rad * np.diff(angle, axis=0), 0.0)
    held = res["lifted"] | np.roll(res["lifted"], 1, axis=0)
    held[0] = res["lifted"][0]
    rims = np.array([float(x) for x in c.rims]) if c.rims else rad
    turn = sides * np.cumsum(np.where(held, 0.0, step), axis=0) / rims[rows]

    where = [(0, "where it comes up from the ground")]
    for k in range(W):
        where += [(int(first[k]), f"on wheel {k + 1}")]
        where += [(int(first[k] + counts[k]), f"between wheel {k + 1} and {k + 2}" if k + 1 < W else f"after wheel {k + 1}")]
    n0 = SPAN - 1 + res["points"].shape[1] - 1 + loose_n
    if loose_n:
        _hangs(pts, ms, n0 - loose_n - 1, n0, size + back_m - length, c.thickness, bend)
        _dangles(pts, ms, size + back_m - length, bend, read, r)
    where += [(n0, "at the top of the guide"), (n0 + CORNER + 1, "in the guide")]
    if tail.shape[1]:
        where += [(n0 + CORNER + 1 + DOWN, "just behind the guide")]
    bad = np.flatnonzero(~res["ok"])
    if len(bad):
        notes.append(f"{name}: no way over the machine in {len(bad)} pictures (the first: {bad[0] + 1}). {res['problems'][int(bad[0])]}")
    gone = np.flatnonzero(res["lifted"].any(axis=1) & res["ok"])
    if len(gone):
        k = int(np.argmax(res["lifted"][gone[0]]))
        notes.append(f"{name} leaves wheel {k + 1} in picture {gone[0] + 1}.")
    got = Laid(name, c.thickness, bend, length, left, up, reach, ahead, a_from, a_to, pts, ms, lines, version,
               s_lies - back_m, np.minimum(s_lies, s_lies - back_m + length), back_m, drawn, turn, res["ok"], where)
    _bends(got)
    most = int(np.argmax(np.abs(drawn)))
    if abs(drawn[most]) > 0.01:
        end = "before the machine" if draw_from == "ahead" else "behind the machine"
        word = "drawn in from" if drawn[most] > 0 else "given back to"
        notes.append(f"{name}: up to {ut.m(abs(drawn[most]), 2)} {word} the end {end} (picture {most + 1}).")
    if got.tightest[0] < 0.98 * bend:
        notes.append(f"{name} bends to a radius of {ut.m(got.tightest[0], 2)} {got.tightest[4]} (picture {got.tightest[1] + 1}): "
                     f"tighter than the {ut.m(bend, 2)} it can take.")
    return got


def _hangs(pts, ms, off: int, top: int, end, thick: float, bend: float) -> None:
    """Once a cable's end (``end`` (F,), metres along ``ms``) is off the last wheel (point ``off``) it hangs down from the guide's top (point ``top``):
    a beam held there that carries itself. As long as before; ``pts`` is changed."""
    g = np.flatnonzero((end > ms[:, off]) & (end < ms[:, top]))
    if not len(g):
        return
    root, long = ms[g, top], (ms[g, top] - end[g])
    kappa = 0.5 * long * long / (STIFF * thick * thick)     # its curve at the guide: no tighter than it takes
    less = np.minimum(1.0, 1.0 / np.maximum(kappa * 1.1 * bend, 1e-9)) * _smooth((end[g] - ms[g, off]) / 0.5)
    v = np.diff(pts[g, off:top + 1][:, ::-1], axis=1)       # from the guide out to the wheel
    x = root[:, None] - 0.5 * (ms[g, off:top] + ms[g, off + 1:top + 1])[:, ::-1]
    x = np.minimum(np.maximum(x, 0.0), long[:, None])
    turn = (long[:, None] ** 3 - (long[:, None] - x) ** 3) / (6.0 * STIFF * thick * thick) * less[:, None]
    flat = np.linalg.norm(v[..., :2], axis=-1)
    size, was = np.hypot(flat, v[..., 2]), np.arctan2(v[..., 2], flat)
    now = np.minimum(np.maximum(was - turn, -1.4), was)
    e = v[..., :2] / np.maximum(flat, 1e-9)[..., None]
    v = np.concatenate([e * (size * np.cos(now))[..., None], (size * np.sin(now))[..., None]], axis=-1)
    pts[g, off:top] = (pts[g, top][:, None] + np.cumsum(v, axis=1))[:, ::-1]


def _dangles(pts, ms, end, bend: float, read, r: float) -> None:
    """A cable's end that has left the ground before the first wheel hangs straight down from it, as far as the ground lets it."""
    top = SPAN - 1
    g = np.flatnonzero((end > 0.0) & (end < ms[:, top]))
    if not len(g):
        return
    v = np.diff(pts[g, :top + 1][:, ::-1], axis=1)          # from the wheel down to the end
    x = ms[g, top][:, None] - 0.5 * (ms[g, :top] + ms[g, 1:top + 1])[:, ::-1]
    flat = np.linalg.norm(v[..., :2], axis=-1)
    size, was = np.hypot(flat, v[..., 2]), np.unwrap(np.arctan2(v[..., 2], flat), axis=1)
    e = v[..., :2] / np.maximum(flat, 1e-9)[..., None]
    turns = np.minimum(-1.5 - was, 0.0) * _smooth(x / (2.0 * bend))
    past = ms[g, :top + 1][:, ::-1] <= end[g][:, None]      # points past its end; the first of them still draws its last bit
    past[:, 1:] &= past[:, :-1].copy()

    def shape(share):
        a = was + turns * share[:, None]
        w = np.concatenate([e * (size * np.cos(a))[..., None], (size * np.sin(a))[..., None]], axis=-1)
        return pts[g, top][:, None] + np.concatenate([np.zeros((len(g), 1, 3)), np.cumsum(w, axis=1)], axis=1)
    lo, hi = np.zeros(len(g)), _smooth(end[g] / 1.5)
    most = hi
    for _ in range(14):
        p = shape(hi)
        ok = np.where(past, np.inf, p[..., 2] - read(p[..., 0], p[..., 1]) - r).min(axis=1) > 0.0
        lo = np.where(ok, hi, lo)
        most = np.where(ok, most, hi)
        hi = np.where(lo >= most - 1e-9, lo, 0.5 * (lo + most))
    pts[g, :top + 1] = shape(lo)[:, ::-1]


def _under(q, h, bend: float, still=()):
    """The line on the ground under the way ``q`` (F, 2) a first wheel goes. Where the machine goes back and on along another
    way, the line is the later one: the wheel goes beside it the first time. ``still`` = the pictures in which it turns on the spot: the wheel swings
    over the ground then and lays nothing."""
    pts, cum = [q[0]], [0.0]
    u, turned = 0.0, False                                  # how far along it the wheel is
    for f in range(1, len(q)):
        d = q[f] - q[f - 1]
        size = math.hypot(d[0], d[1])
        if size == 0.0:
            continue
        lo = max(int(np.searchsorted(cum, u - 2.0 * size - 0.5)) - 1, 0)
        hi = min(int(np.searchsorted(cum, u + 2.0 * size + 0.5)) + 1, len(pts))
        off, at = math.dist(q[f], pts[-1]), cum[-1]
        if hi - lo > 1:
            a = np.array(pts[lo:hi])
            e = np.diff(a, axis=0)
            w = np.clip(((q[f] - a[:-1]) * e).sum(axis=1) / (e * e).sum(axis=1), 0.0, 1.0)
            far = np.linalg.norm(q[f] - a[:-1] - w[:, None] * e, axis=1)
            k = int(np.argmin(far))
            off, at = float(far[k]), cum[lo + k] + float(w[k]) * (cum[lo + k + 1] - cum[lo + k])
        u = at
        if d @ h[f] < 0.3 * size or f in still:
            continue
        if f - 1 in still or turned:                        # it turned on the spot: round the corner where the two ways cross
            turned = size < 1e-3
            got = None if turned else _crossing(pts, q[f], d / size)
            if got is not None:
                k, x = got
                a = P._unit(pts[k] - pts[k - 1])
                turn = math.acos(min(max(float(a @ d) / size, -1.0), 1.0))
                far = min(WIDER * bend * math.tan(0.5 * min(turn, 2.8)), 0.9 * math.dist(x, q[f]), 0.9 * (cum[k - 1] + math.dist(pts[k - 1], x)))
                k = max(int(np.searchsorted(cum, cum[k - 1] + math.dist(pts[k - 1], x) - far)), 1)
                del pts[k:], cum[k:]
                for w in np.linspace(0.0, 1.0, 13):         # (an arc, as near as a curve of three points comes to it)
                    o = 1.0 / (1.0 + 2.0 * math.cos(0.5 * turn) * w * (1.0 - w) / ((1.0 - w) ** 2 + w * w))
                    p = x + o * (w * w * d / size - (1.0 - w) ** 2 * a) * far / ((1.0 - w) ** 2 + w * w)
                    if math.dist(p, pts[-1]) > FINE:
                        cum.append(cum[-1] + math.dist(p, pts[-1]))
                        pts.append(p)
                u = cum[-1]
        elif at < cum[-1] - 1e-9:
            if off < 0.1:
                continue
            k = max(int(np.searchsorted(cum, at - _reach(off, bend))), 1)        # it leaves its line a little before
            del pts[k:], cum[k:]
        d = q[f] - pts[-1]
        size = math.hypot(d[0], d[1])
        if size > FINE and d @ h[f] > 0.3 * size:
            pts.append(q[f])
            cum.append(cum[-1] + size)
            u = cum[-1]
    return np.array(pts)


def _crossing(pts, q, d):
    """(number of the first point past it, the place) where the way back from q against d crosses the line ``pts``, or None."""
    a = np.array(pts)
    if len(a) < 2:
        return None
    e, c = np.diff(a, axis=0), q - a[:-1]
    det = e[:, 0] * d[1] - e[:, 1] * d[0]
    ok = np.abs(det) > 1e-9
    w = np.where(ok, (c[:, 0] * d[1] - c[:, 1] * d[0]) / np.where(ok, det, 1.0), -1.0)      # along the piece
    k = [i for i in np.flatnonzero((w >= 0.0) & (w <= 1.0)) if (q - (a[i] + w[i] * e[i])) @ d > 0.0]
    return None if not k else (int(k[-1]) + 1, a[k[-1]] + w[k[-1]] * e[k[-1]])


def _over(axis, side, h):
    """(F,) does the cable run over the top of the wheel (it comes from the front and goes to the back)?"""
    x = P._cross(axis, np.broadcast_to(_UP, axis.shape)) * side
    return (x[:, 0] * h[:, 0] + x[:, 1] * h[:, 1]) < 0.0


def _bends(c: Laid) -> None:
    """The tightest bend of every picture, and of them all where it is."""
    F = len(c.middle)
    rows = np.arange(F)
    rad = radii(c.middle)
    m = c.length - c.lies[:, None] - (c.middle_s[:, -1:] - c.middle_s)      # the metres of its points
    rad = np.where((m > 0.0) & (m < c.length), rad, np.inf)
    k = np.argmin(rad, axis=1)
    small = rad[rows, k]
    metres = m[rows, k]
    piece = k.copy()
    # before the machine: from where it comes up to its end
    lo = np.searchsorted(c.ahead.s, c.ahead_from)
    hi = np.searchsorted(c.ahead.s, c.ahead_to)
    for f in range(F):
        for line, a, b, key in ((c.ahead, lo[f], hi[f], -1),
                                (c.versions[c.version[f]], *np.searchsorted(c.versions[c.version[f]].s, (c.laid_from[f], c.laid_to[f])), -2)):
            if b > a:
                x = a + int(np.argmin(line.radius[a:b]))
                if line.radius[x] < small[f]:
                    small[f], piece[f] = line.radius[x], key
                    metres[f] = c.ahead_to[f] - line.s[x] if key == -1 else c.length - (line.s[x] - c.laid_from[f])
    c.smallest = small
    f = int(np.argmin(small))
    if piece[f] < 0:
        words = "on the ground before the machine" if piece[f] == -1 else "behind the machine"
    else:
        words = [w for a, w in c.where if a <= piece[f]][-1]
    at = float(np.clip(metres[f], 0.0, c.length))
    c.tightest = (float(small[f]), f, at, tuple(float(x) for x in c.mark(at)[f]), words)
