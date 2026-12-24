"""A hull read from its mesh (task 0839c, study 0597): how deep she lies, what she weighs, how wide and how stiff she is.
No Blender. ``tasks/0839/KINDS-API.md`` is the note for those who use it.

    h = Hull(points, triangles)          # metres, x along the ship, z up; every part of the ship in one mesh is fine
    w = h.at_weight(7000.0)              # Water: she weighs 7 000 t -> her waterline, draught, breadth, GM's parts …
    w = h.at(z)                          # the water at this height -> her weight

**Signed rays.** Vertical rays on a grid cross the ship's faces; each crossing goes in or out (its face looks down or up).
Inside is where more were entered than left. An imported ship is many solids that touch or overlap – bottom paint, side,
deck, a crane on its pedestal –: pairing the sorted crossings one by one (study 0312) slipped there and drew the
waterline of the app's own ship 1.6 m too high; counted this way it lies within 2 cm.

**Hollow hulls.** Many models hold a hull of plates, or one skin without a deck. Its steel alone says nothing about the
water it pushes away: where the filled hull holds much more than the solids do, each ray counts from the hull's lowest
face up (``Water.hollow``).

**Body and what hangs below it.** ``Water.draught`` is the hull body's, ``Water.below`` how much further a keel, a skeg
or thrusters reach. A sailing yacht's body is 0.6 m deep, her keel 2 m.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

RHO = 1.025                      # t/m³, sea water
RAYS_LONG, RAYS_WIDE = 300, 120  # rays along and across the ship
CHUNK = 2_000_000                # ray tests at once
HOLLOW = 0.7                     # solids that fill less than this share of the closed hull: a hollow hull
BODY = 0.05                      # the body begins where a level cut holds this share of the waterplane


class HullError(ValueError):
    """A hull that cannot be read; the message is a sentence for the user."""


@dataclass(frozen=True)
class Water:
    """The ship in water that stands at ``z``. Metres and tonnes; ``kb``, ``bm`` as naval architects use them."""
    z: float
    weight: float                # t of sea water pushed away
    length: float                # of the waterline
    beam: float                  # of the waterline, over all hulls
    demi: float                  # breadth of one hull of a catamaran, 0 = one hull
    draught: float               # the body's
    below: float                 # how much deeper a keel, a skeg or thrusters reach
    area: float                  # of the waterplane, m²
    block: float                 # share of the box length x beam x draught that she fills
    kb: float                    # centre of the water pushed away, above the body's bottom
    bm: float                    # breadth's part of the roll stability
    middle: tuple                # (x, y) of the waterline's middle
    hollow: bool = False         # read as if filled up (see the top of this file)

    @property
    def hulls(self) -> int:
        return 2 if self.demi else 1

    @property
    def deepest(self) -> float:
        return self.draught + self.below


def _crossings(v, f, xs, ys):
    """(ray number, z, +1 in / -1 out) of every face a vertical ray crosses."""
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    nz = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    lo, hi = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
    i0, i1 = np.searchsorted(xs, lo[:, 0]), np.searchsorted(xs, hi[:, 0], side="right")
    j0, j1 = np.searchsorted(ys, lo[:, 1]), np.searchsorted(ys, hi[:, 1], side="right")
    n = (i1 - i0) * (j1 - j0)
    use = np.nonzero((n > 0) & (np.abs(nz) > 1e-12))[0]
    out = [[], [], []]
    if len(use):
        ends = np.cumsum(n[use])
        cuts = np.searchsorted(ends, np.arange(CHUNK, ends[-1] + CHUNK, CHUNK))
        for part in np.split(use, np.unique(cuts[cuts < len(use)])):
            if not len(part):
                continue
            t = np.repeat(part, n[part])
            k = np.arange(len(t)) - np.repeat(np.cumsum(n[part]) - n[part], n[part])
            wide = (j1 - j0)[t]
            i, j = i0[t] + k // wide, j0[t] + k % wide
            px, py = xs[i], ys[j]
            A, B, C = a[t], b[t], c[t]
            l2 = ((px - A[:, 0]) * (C[:, 1] - A[:, 1]) - (py - A[:, 1]) * (C[:, 0] - A[:, 0])) / nz[t]
            l3 = ((B[:, 0] - A[:, 0]) * (py - A[:, 1]) - (B[:, 1] - A[:, 1]) * (px - A[:, 0])) / nz[t]
            ok = (l2 >= 0) & (l3 >= 0) & (l2 + l3 <= 1)
            z = A[:, 2] + l2 * (B[:, 2] - A[:, 2]) + l3 * (C[:, 2] - A[:, 2])
            out[0].append((i * len(ys) + j)[ok])
            out[1].append(z[ok])
            out[2].append(np.where(nz[t] < 0, 1, -1)[ok])
    if not out[0]:
        raise HullError("This hull has no faces that look up or down.")
    return tuple(np.concatenate(o) for o in out)


def _inside(ray, z, sign):
    """(ray, bottom, top) of every stretch inside the solids; a stretch that is never left ends at infinity."""
    o = np.lexsort((-sign, z, ray))                  # at one height: in before out, so touching solids join
    ray, z, sign = ray[o], z[o], sign[o]
    total = np.cumsum(sign)
    first = np.r_[True, ray[1:] != ray[:-1]]
    before = np.r_[0, total[:-1]]
    base = before[np.nonzero(first)[0]][np.cumsum(first) - 1]
    w, was = total - base, before - base
    go_in, go_out = (was <= 0) & (w > 0), (was > 0) & (w <= 0)
    last = np.r_[ray[1:] != ray[:-1], True]
    never = last & (w > 0)
    ends = np.concatenate([z[go_out], np.full(int(never.sum()), math.inf)])
    where = np.concatenate([np.nonzero(go_out)[0], np.nonzero(never)[0] + 0.5])
    return ray[go_in], z[go_in], ends[np.argsort(where)]


class Hull:
    def __init__(self, points, triangles):
        v = np.asarray(points, float).reshape(-1, 3)
        f = np.asarray(triangles, int).reshape(-1, 3)
        if not len(v) or not len(f):
            raise HullError("There is no hull to read: no faces.")
        if not np.isfinite(v).all():
            raise HullError("This hull has a point that is not a number.")
        used = v[f.ravel()]
        lo, hi = used.min(axis=0), used.max(axis=0)
        if min(hi - lo) < 0.05:
            raise HullError("This is flat: a hull has a length, a breadth and a depth.")
        self.lo, self.hi = lo, hi
        self.dx, self.dy = (hi[0] - lo[0]) / RAYS_LONG, (hi[1] - lo[1]) / RAYS_WIDE
        # a hair beside the middle of each cell: rays seldom meet the edge of two faces, which would count twice
        self.xs = lo[0] + self.dx * (np.arange(RAYS_LONG) + 0.5 + 0.00317)
        self.ys = lo[1] + self.dy * (np.arange(RAYS_WIDE) + 0.5 + 0.00271)
        ray, z, sign = _crossings(v, f, self.xs, self.ys)
        self._solid = _inside(ray, z, sign)
        o = np.lexsort((z, ray))                         # the hull filled up: from each ray's lowest face
        first = np.r_[True, ray[o][1:] != ray[o][:-1]]
        self._filled = (ray[o][first], z[o][first], np.full(int(first.sum()), math.inf))

    # ---- the water ----

    def _volume(self, z: float, spans) -> float:
        _r, a, b = spans
        return float(np.maximum(np.minimum(b, z) - a, 0.0).sum()) * self.dx * self.dy

    def _hollow(self, z: float) -> bool:
        """Do her solids fill much less than the hull up to ``z``?"""
        return self._volume(z, self._solid) < HOLLOW * self._volume(z, self._filled)

    def _cut(self, z: float, spans):
        r, a, b = spans
        got = np.unique(r[(a < z) & (z < b)])
        return got // len(self.ys), got % len(self.ys)

    def at_weight(self, tonnes: float) -> Water:
        """The water she floats in at this weight."""
        if not (math.isfinite(tonnes) and tonnes > 0.0):
            raise HullError("Her weight must be more than nothing.")
        if self._volume(float(self.hi[2]), self._filled) * RHO < tonnes:
            raise HullError("She would sink: this hull cannot carry that weight.")
        z = self._level(tonnes, self._filled)
        if not self._hollow(z):
            z = self._level(tonnes, self._solid)
        return self.at(z)

    def _level(self, tonnes: float, spans) -> float:
        lo, hi = float(self.lo[2]), float(self.hi[2])
        if self._volume(hi, spans) * RHO < tonnes:
            raise HullError("She would sink: this hull cannot carry that weight.")
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if self._volume(mid, spans) * RHO < tonnes else (lo, mid)
        return 0.5 * (lo + hi)

    def at_draught(self, draught: float) -> Water:
        """The water at this draught of her body (the keel or thrusters under it do not count)."""
        lo, hi = float(self.lo[2]), float(self.hi[2])
        if not (math.isfinite(draught) and 0.0 < draught < hi - lo):
            raise HullError("This draught does not fit the hull.")
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            try:
                got = self.at(mid).draught
            except HullError:
                got = 0.0
            lo, hi = (mid, hi) if got < draught else (lo, mid)
        return self.at(0.5 * (lo + hi))

    def at(self, z: float) -> Water:
        """What the water at height ``z`` says about her."""
        if not self.lo[2] < z < self.hi[2]:
            raise HullError("The water does not reach the hull, or closes over it.")
        hollow = self._hollow(z)
        spans = self._filled if hollow else self._solid
        i, j = self._cut(z, spans)
        volume = self._volume(z, spans)
        if not len(i) or volume <= 0.0:
            raise HullError("The water does not reach the hull, or closes over it.")
        cell = self.dx * self.dy
        x, y = self.xs[i], self.ys[j]
        length, beam = (np.ptp(i) + 1) * self.dx, (np.ptp(j) + 1) * self.dy
        x0, y0 = 0.5 * (x.min() + x.max()), 0.5 * (y.min() + y.max())
        demi = self._demi(i, j)
        body = self._bottom(z, len(i), spans)
        _r, a, b = spans
        top = np.minimum(b, z)
        d = np.maximum(top - a, 0.0)
        kb = float((d * (top + a) * 0.5).sum() * cell / volume) - body
        breadth = float(((y - y.mean()) ** 2).sum() + len(y) * self.dy ** 2 / 12.0) * cell
        box = length * (2.0 * demi if demi else beam) * (z - body)
        return Water(float(z), float(volume * RHO), float(length), float(beam), demi, float(z - body),
                     float(max(0.0, body - a[a < z].min())), float(len(i) * cell), float(volume / box), kb, float(breadth / volume),
                     (float(x0), float(y0)), hollow)

    def _demi(self, i, j) -> float:
        """The breadth of one hull when water stands between two, else 0."""
        plane = np.zeros((len(self.xs), len(self.ys)), bool)
        plane[i, j] = True
        long = np.unique(i)
        mid = plane[long[len(long) // 5: max(len(long) * 4 // 5, len(long) // 5 + 1)]]
        steps = np.diff(np.pad(mid, ((0, 0), (1, 1))).astype(int), axis=1)
        if np.median((steps == 1).sum(axis=1)) != 2:
            return 0.0
        return float(np.median(mid.sum(axis=1)) / 2.0 * self.dy)

    def _bottom(self, z: float, plane: int, spans) -> float:
        """The lowest height at which a level cut holds ``BODY`` of the waterplane: the body's bottom."""
        _r, a, b = spans
        use = a < z
        a, b = np.sort(a[use]), np.sort(np.minimum(b[use], z))
        held = np.arange(1, len(a) + 1) - np.searchsorted(b, a, side="right")   # rays inside just above each start
        return float(a[int(np.argmax(held >= BODY * plane))])
