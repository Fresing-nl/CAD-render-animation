"""The room a vehicle and its trailers need on the way: the strip they sweep, and how far a tail swings out (task 0884b).

No Blender. ``swept(model, track, train)`` -> ``Swept``; ``train`` = what ``drive_trailer.behind`` gave (None: the vehicle alone).
``tasks/0846/CORE-API.md``, "Trailers that steer".

The way is cut where it changes from ahead to back (a ``Leg``). Along a leg the strip is measured square to the way of the vehicle's
own point (``model.reference``): for every ``CELL`` metres how far left and right the bodies come, and the wheels apart from them. The
*tail swing* is how far a trailer's rear – all behind the line it turns about – comes out of the strip that everything
ahead of it has already swept there: what somebody beside the road does not expect.

A picture's help, not an approval of a route.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import drive as D

CELL = 0.25                       # m along the way
SIDE = 0.40                       # m between the points taken along a body's sides
TYRE, TWIN = 0.15, 0.30           # half the width of a single and a twin tyre
REACH = 8                         # cells looked at to either side while a place on a body is followed along the way
SLACK = 0.02                      # m: a tail swinging less than this does not swing


@dataclass
class Leg:
    """One stretch in one direction. ``s`` = metres along the way of the vehicle's own point (before 0 and past ``length``: straight on
    from its ends), ``left`` / ``right`` = how far the bodies come there (m, + = left; nan: nothing came), ``wheel_left`` /
    ``wheel_right`` = the wheels. ``line(v)`` = such a row as points on the ground."""
    back: bool
    t0: float
    t1: float
    length: float
    s: np.ndarray
    xy: np.ndarray
    dir: np.ndarray
    left: np.ndarray
    right: np.ndarray
    wheel_left: np.ndarray
    wheel_right: np.ndarray

    def line(self, v) -> np.ndarray:
        return self.xy + np.asarray(v)[:, None] * np.stack([-np.sin(self.dir), np.cos(self.dir)], -1)

    @property
    def on(self) -> np.ndarray:
        """The rows on the way itself, where something came."""
        return (self.s >= -1e-9) & (self.s <= self.length + 1e-9) & np.isfinite(self.left)


@dataclass
class Swept:
    """``width`` = the widest the strip gets on the way (m), ``at`` = there: (which leg, metres along it), ``wheels`` = the widest over the
    wheels alone. ``tails`` = per trailer (m, seconds) of its largest tail swing going ahead. ``notes`` = sentences for the panel."""
    legs: list
    width: float = 0.0
    at: tuple = (0, 0.0)
    wheels: float = 0.0
    tails: list = field(default_factory=list)
    notes: list = field(default_factory=list)


def _body(ends, width) -> np.ndarray:
    a, b, w = ends[0], -ends[1], width / 2
    x = np.linspace(b, a, max(int(math.ceil((a - b) / SIDE)), 1) + 1)
    y = np.linspace(-w, w, 5)
    return np.concatenate([np.stack([x, x * 0 + w], -1), np.stack([x, x * 0 - w], -1), np.stack([y * 0 + a, y], -1), np.stack([y * 0 + b, y], -1)])


def _wheels(thing) -> np.ndarray:
    ch = getattr(thing, "chassis", None)
    if ch is None:
        if hasattr(thing, "gauge"):                               # two tracks
            w = (thing.gauge + thing.spec.shoe) / 2
            return _body(thing.ends, 2 * w)
        return np.zeros((0, 2))
    out = []
    for a in ch.axles:
        w = a.track / 2 + (TWIN if a.twin else TYRE)
        out += [(a.x - ch.line + e, f) for e in (-a.r, 0.0, a.r) for f in (w, -w)]
    return np.array(out)


def _legs(track) -> list:
    """[(first frame, last frame, backwards)]: standing still belongs to the stretch before it."""
    d = np.hypot(np.diff(track.x), np.diff(track.y))
    h = 0.5 * (track.heading[1:] + track.heading[:-1])
    along = np.diff(track.x) * np.cos(h) + np.diff(track.y) * np.sin(h)
    out, now, i0 = [], None, 0
    for i in np.nonzero(d > 1e-5)[0].tolist():
        back = along[i] < 0.0
        if now is None:
            now = back
        elif back != now:
            out.append((i0, i, now))
            now, i0 = back, i
    out.append((i0, len(track) - 1, bool(now)))
    return out


def swept(model, track, train=None) -> Swept:
    """The strip ``model`` and its trailers sweep along ``track``."""
    n = len(track)
    if n == 0:
        return Swept([])
    things = [(model, track, -1)]
    if train is not None:
        if not hasattr(train, "tracks") or any(len(t) != n for t in train.tracks):
            raise ValueError("These trailers were worked out for another drive: work out the train again.")
        things += [(u, t, i) for u, t, i in zip(train.units, train.tracks, train.of)]
    far = 5.0 + sum(getattr(u, "length", 0.0) for u, _t, _i in things)
    trailers = sorted({i for _u, _t, i in things if i >= 0})
    out, tails = [], {i: (0.0, 0.0) for i in trailers}
    for i0, i1, back in _legs(track):
        out.append(_leg(things, track, i0, i1, back, far, tails))
    s = Swept(out, tails=[tails[i] for i in trailers])
    for k, leg in enumerate(out):
        on = leg.on
        if on.any():
            w = np.where(on, leg.left - leg.right, 0.0)
            j = int(np.argmax(w))
            if w[j] > s.width:
                s.width, s.at = float(w[j]), (k, float(leg.s[j]))
            q = on & np.isfinite(leg.wheel_left)
            s.wheels = max(s.wheels, float((leg.wheel_left - leg.wheel_right)[q].max(initial=0.0)))
    own = max(getattr(u, "width", 0.0) for u, _t, _i in things)
    s.notes.append(f"It needs {D.length_text(s.width)} of room at the widest place, {D.length_text(s.wheels)} under the wheels (it is "
                   f"{D.length_text(own)} wide).")
    for k, (m, t) in enumerate(s.tails):
        if m > 0.10:
            who = "the trailer" if len(s.tails) == 1 else f"trailer {k + 1}"
            s.notes.append(f"At {t:.1f} s the tail of {who} swings {D.length_text(round(m, 2))} out of the way it came.")
    return s


def _leg(things, track, i0, i1, back, far, tails) -> Leg:
    x, y, h = track.x[i0:i1 + 1], track.y[i0:i1 + 1], track.heading[i0:i1 + 1]
    way = np.r_[0.0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    keep = np.r_[True, np.diff(way) > 1e-9]
    L = float(way[-1])
    turn = math.pi if back else 0.0
    grid = np.arange(-math.ceil(far / CELL), math.ceil((L + far) / CELL) + 1) * CELL
    g = np.clip(grid, 0.0, L)
    px, py, ph = (np.interp(g, way[keep], q[keep]) for q in (x, y, h))
    over = grid - g                                               # straight on from both ends
    ph = ph + turn
    if L > CELL:                                                  # square to the way itself (crabbing, it is not the heading's)
        a = np.unwrap(np.arctan2(np.interp(np.minimum(g + 0.1, L), way[keep], y[keep]) - np.interp(np.maximum(g - 0.1, 0.0), way[keep], y[keep]),
                                 np.interp(np.minimum(g + 0.1, L), way[keep], x[keep]) - np.interp(np.maximum(g - 0.1, 0.0), way[keep], x[keep])))
        ph = np.where((over < 0.0), a[np.searchsorted(grid, 0.0)], np.where(over > 0.0, a[np.searchsorted(grid, L) - 1], a))
    px, py = px + over * np.cos(ph), py + over * np.sin(ph)
    # the frames looked at: every ~0.1 m of the way, the ends, and while it only turns
    move = way + np.r_[0.0, np.cumsum(np.abs(np.diff(h)))] * 3.0
    pick = np.unique(np.r_[np.searchsorted(move, np.arange(0.0, move[-1] + 0.05, 0.1)).clip(0, len(way) - 1), len(way) - 1])
    n = len(grid)
    lo, hi = np.full(n, np.inf), np.full(n, -np.inf)              # the bodies so far, from the front of the train to its rear
    wlo, whi = lo.copy(), hi.copy()
    P = (px, py, ph)
    for thing, trk, i in things:
        X, Y, H = trk.x[i0:i1 + 1][pick], trk.y[i0:i1 + 1][pick], trk.heading[i0:i1 + 1][pick]
        ref = way[pick]
        if hasattr(thing, "outline") and getattr(thing, "on", "chain") == "chain":
            pts = _body(thing.ends, thing.width)
            tail = pts[:, 0] < -1e-9 if i >= 0 and not back else None
            if tail is not None and not (tail.any() and not tail.all()):
                tail = None
            q = _lateral(P, grid, pts, X, Y, H, ref, track, i0, pick, back)
            if tail is None:
                _spread(*q, lo, hi)
            else:
                _spread(q[0][~tail], q[1][~tail], lo, hi)
                _spread(q[0][tail][:, :1], q[1][tail][:, :1], lo, hi)             # and where it stood at first
                _swing(q[0][tail], q[1][tail], lo, hi, tails, i, track.t[i0:i1 + 1][pick])
                _spread(q[0][tail], q[1][tail], lo, hi)
        w = _wheels(thing)
        if len(w):
            _spread(*_lateral(P, grid, w, X, Y, H, ref, track, i0, pick, back), wlo, whi)
    for a, b in ((lo, hi), (wlo, whi)):
        none = ~np.isfinite(a)
        if none.any() and not none.all():                         # a cell no point fell in, between two that have
            j = np.nonzero(~none)[0]
            inside = none & (np.arange(n) > j[0]) & (np.arange(n) < j[-1])
            a[inside], b[inside] = np.interp(grid[inside], grid[j], a[j]), np.interp(grid[inside], grid[j], b[j])
            a[none & ~inside], b[none & ~inside] = np.nan, np.nan
        elif none.all():
            a[:], b[:] = np.nan, np.nan
    return Leg(back, float(track.t[i0]), float(track.t[i1]), L, grid, np.stack([px, py], -1), ph, hi, lo, whi, wlo)


def _lateral(P, grid, pts, X, Y, H, ref, track, i0, pick, back) -> tuple:
    """(cell, metres to the left of the way) of every point of a body at every frame looked at (points x frames)."""
    px, py, ph = P
    c, s = np.cos(H), np.sin(H)
    lx, ly = track.x[i0:][pick], track.y[i0:][pick]
    gx, gy = X + pts[:, :1] * c - pts[:, 1:] * s, Y + pts[:, :1] * s + pts[:, 1:] * c
    cell = np.zeros(gx.shape, int)
    lh = track.heading[i0:][pick] + (math.pi if back else 0.0)
    for j, (x, y) in enumerate(zip(gx, gy)):
        dx, dy = x - lx, y - ly
        d = np.hypot(dx, dy)
        ahead = dx * np.cos(lh) + dy * np.sin(lh)
        # round a bend a point d away (as the crow flies) lies up to half a circle along the way
        a, b = np.where(ahead < 0.0, -1.65 * d - 1.0, -0.6 * d - 1.0), np.where(ahead < 0.0, 0.6 * d + 1.0, 1.65 * d + 1.0)
        k0 = np.clip(((ref + a - grid[0]) / CELL).astype(int), 0, len(grid) - 2)
        k1 = np.clip(((ref + b - grid[0]) / CELL).astype(int) + 1, 1, len(grid) - 1)
        m = int((k1 - k0).max()) + 1
        K = np.minimum(k0[:, None] + np.arange(m)[None, :], k1[:, None])
        q = (x[:, None] - px[K]) ** 2 + (y[:, None] - py[K]) ** 2
        cell[j] = _foot(np.take_along_axis(K, np.argmin(q, 1)[:, None], 1)[:, 0], x, y, px, py)
    _follow(cell, gx, gy, px, py)
    return cell, -(gx - px[cell]) * np.sin(ph[cell]) + (gy - py[cell]) * np.cos(ph[cell])


def _foot(k, x, y, px, py):
    """On from the cells ``k`` to where the way comes nearest to the places (x, y)."""
    k, last, reach, todo = k.copy(), len(px) - 1, np.arange(-REACH, REACH + 1), np.arange(len(k))
    for _ in range(200):
        K = np.clip(k[todo][:, None] + reach, 0, last)
        q = (x[todo][:, None] - px[K]) ** 2 + (y[todo][:, None] - py[K]) ** 2
        i = np.argmin(q, 1)[:, None]
        less = np.take_along_axis(q, i, 1)[:, 0] < q[:, REACH] - 1e-12
        if not less.any():
            break
        todo, new = todo[less], np.take_along_axis(K, i, 1)[less, 0]
        k[todo] = new
    return k


def _follow(cell, gx, gy, px, py) -> None:
    """A place on a body is beside a place of the way that moves on with it. Across a ring two places of the way are equally near, and the
    nearest one jumps over: from there on it is followed step by step, until both agree again."""
    n = cell.shape[1]
    jump = np.abs(np.diff(cell, axis=1)) > REACH
    lost = np.zeros(len(cell), bool)
    f = 1
    while f < n:
        if not lost.any():
            on = np.nonzero(jump[:, f - 1:].any(0))[0]
            if not len(on):
                return
            f += int(on[0])
        lost |= np.abs(cell[:, f] - cell[:, f - 1]) > REACH
        j = np.nonzero(lost)[0]
        k = _foot(cell[j, f - 1], gx[j, f], gy[j, f], px, py)
        lost[j] = np.abs(k - cell[j, f]) > 1
        cell[j, f] = k
        f += 1


def _spread(cell, lat, lo, hi) -> None:
    np.minimum.at(lo, cell.ravel(), lat.ravel())
    np.maximum.at(hi, cell.ravel(), lat.ravel())


def _swing(cell, lat, lo, hi, tails, i, t) -> None:
    """How far the rear comes out of what has been swept in and beside each cell."""
    h = np.maximum(np.maximum(hi, np.r_[hi[1:], -np.inf]), np.r_[-np.inf, hi[:-1]])
    m = np.minimum(np.minimum(lo, np.r_[lo[1:], np.inf]), np.r_[np.inf, lo[:-1]])
    out = np.where(np.isfinite(h[cell]) & np.isfinite(m[cell]), np.maximum(lat - h[cell], m[cell] - lat), 0.0)
    k = np.unravel_index(int(np.argmax(out)), out.shape)
    if out[k] > max(tails[i][0], SLACK):
        tails[i] = (float(out[k]), float(t[k[1]]))
