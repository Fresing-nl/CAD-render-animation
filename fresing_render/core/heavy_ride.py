"""A modular transporter along the whole film (task 0889c; no Blender): where the bed goes -> what every wheel pair does.

``ride`` puts ``heavy_drive.steer`` (which way the pairs point, how far the wheels roll) and ``heavy_bed.level`` (the ground, the bed, the arms) together.
``Afloat`` = a barge and the ramp to it, which move under the lines. Metres, radians; frames one after the other. Note: ``tasks/0889/DRIVE-API.md``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import drive as D
from . import heavy_bed as B
from . import heavy_drive as H
from .vehicles import spmt

STEP = 0.05                             # m between two looks at the ground
CLIMB = 0.45                            # m over the last height a look starts: it goes up a ramp and stays under a deck
SEES = 0.25                             # m between two looks for something too high to climb
BLOCK = 0.35                            # m gone before a look starts from the new height


@dataclass
class Machine:
    """What of a transporter counts here: from ``spmt_frame.Layout`` (``of``)."""
    t: spmt.Type
    places: np.ndarray                  # (pairs, 2) the turntables from the middle of the lines
    sides: np.ndarray
    numbers: list                       # the line of every pair, from the front
    drawn: float                        # the bed height its shapes were drawn at
    pivots: dict                        # "up", "lo", "hinge" of a pair's cylinder and arm (``heavy_bed.linkage``)
    close: bool = False
    middle: tuple = (0.0, 0.0)          # the middle of the lines in the transporter's own coordinates
    wheel: float = 0.0                  # a wheel's middle beside its pair's

    @classmethod
    def of(cls, lay, pivots) -> "Machine":
        mx, my = lay.middle
        t = lay.t
        tyre = 2 * t.tw + .035 if t.twin else t.tw
        return cls(t, np.array([(q.x - mx, q.y - my) for q in lay.lines]), np.array([q.side for q in lay.lines]), [q.number for q in lay.lines], lay.height, pivots,
                   lay.many > 1 and lay.gap < 1.2, (mx, my), t.over / 2 - tyre / 2)

    def model(self, **more) -> H.Transporter:
        return H.Transporter(self.places, self.sides, self.t.id, more.pop("height", self.drawn), self.close, **more)


@dataclass
class Ride:
    turn: np.ndarray                    # (frames, pairs) … all angles in radians
    arm: np.ndarray
    barrel: np.ndarray
    rod: np.ndarray
    lean: np.ndarray
    left: np.ndarray                    # (how far the wheels have rolled, seen from the arm they hang on)
    right: np.ndarray
    bed: B.Bed
    ground: np.ndarray                  # (frames, pairs) the ground under every pair
    who: np.ndarray                     # (frames, pairs) what it stands on
    slide: float = 0.0                  # degrees, the most an axle's middle slid
    quick: float = 0.0                  # rad/s, the fastest a pair turned while it stood
    said: list = field(default_factory=list)


class Afloat:
    """A barge under a part of the way. ``barge`` = ``heavy_bed.Barge``, ``at`` = its middle (x, y, heading), ``on`` = the numbers ``who`` gives its
    deck, ``ramp`` = (numbers, (x, y) of its end on land, (x, y) of its end on the deck) or None. After ``move``: ``down``, ``long``, ``side`` = how the barge
    stands at every frame (from its middle), ``tilt`` = the ramp's far end up or down."""

    def __init__(self, barge: B.Barge, at, on, ramp=None):
        self.barge, self.at, self.on, self.ramp = barge, at, list(on), ramp
        self.down = self.long = self.side = self.tilt = None

    def _own(self, xy):
        x, y, h = self.at
        d = np.asarray(xy, float) - (x, y)
        c, s = math.cos(h), math.sin(h)
        return d[..., 0] * c + d[..., 1] * s, -d[..., 0] * s + d[..., 1] * c

    def _deck(self, xy):
        """The deck's own movement at places (frames, k, 2)."""
        u, v = self._own(xy)
        return self.down[:, None] + self.long[:, None] * u + self.side[:, None] * v

    def move(self, xy, who, fps: float) -> np.ndarray:
        """(frames, pairs) how far the ground under every pair goes up or down with the barge."""
        n, m = who.shape
        on = np.isin(who, self.on)
        share = on.sum(1) / m
        # (a pair's weight comes on softly, not from one picture to the next)
        share = B.soft(share, int(fps))
        c = np.where(on.any(1)[:, None], (np.where(on[..., None], xy, 0.0).sum(1) / np.maximum(on.sum(1), 1)[:, None]), np.array(self.at[:2]))
        u, v = self._own(c)
        self.down, self.long, self.side = self.barge.settle(share, np.stack([u, v], -1), fps)
        out = np.where(on, self._deck(xy), 0.0)
        self.tilt = np.zeros(n)
        if self.ramp is not None:
            who_r, a, b = self.ramp
            a, b = np.asarray(a, float), np.asarray(b, float)
            self.tilt = self._deck(np.broadcast_to(b, (n, 1, 2)))[:, 0]
            f = np.clip(((xy - a) @ (b - a)) / max(float((b - a) @ (b - a)), 1e-9), 0.0, 1.0)
            out = np.where(np.isin(who, list(who_r)), f * self.tilt[:, None], out)
        return out


def _look(ground, Q, z0) -> tuple:
    """Heights and what lies there under points (rows, k, 2) of a way walked in rows, every point from its own last height."""
    n, k = Q.shape[:2]
    z, who = np.empty((n, k)), np.empty((n, k), int)
    last = np.broadcast_to(np.asarray(z0, float), (k,)).copy()
    gone = np.r_[0.0, np.cumsum(np.hypot(*np.moveaxis(np.diff(Q, axis=0), -1, 0)).max(1))] if n > 1 else np.zeros(1)
    i = 0
    while i < n:
        j = max(i + 1, int(np.searchsorted(gone, gone[i] + BLOCK)))
        got, w = ground(Q[i:j].reshape(-1, 2), np.tile(last + CLIMB, j - i))
        z[i:j], who[i:j] = got.reshape(-1, k), w.reshape(-1, k)
        nothing = who[i:j] == -2                                  # beside ground that lies lower the bare floor is no step up
        z[i:j] = np.where(nothing & (z[i:j] > last + .3), last, z[i:j])
        last = z[j - 1].copy()
        i = j
    return z, who


def flat(z: float = 0.0):
    """A floor at one height, for ``ride``."""
    return lambda xy, start: (np.full(len(xy), float(z)), np.full(len(xy), -2))


def _grounded(m: Machine, C, h, turn, ground, z0, afloat, fps) -> tuple:
    """((frames, pairs) the ground under every pair, how its axle leans, what it stands on, (frame, pair, metres high) of the first thing in the way
    that is too high to climb or None) for axles whose middles stand at ``C``."""
    n, k = C.shape[:2]
    t = m.t
    side = np.stack([-np.sin(h[:, None] + turn), np.cos(h[:, None] + turn)], -1) * m.wheel
    Q = np.concatenate([C + side, C - side], 1)                 # left wheels, right wheels
    d = np.hypot(*np.moveaxis(np.diff(Q, axis=0), -1, 0)) if n > 1 else np.zeros((0, 2 * k))
    gone = np.r_[0.0, np.cumsum(d.max(1))]
    rows = np.unique(np.r_[0, np.nonzero(np.diff(np.floor(gone / STEP)))[0] + 1, n - 1])
    zq, who = _look(ground, Q[rows], z0)
    few = np.unique(np.r_[0, np.nonzero(np.diff(np.floor(gone[rows] / SEES)))[0] + 1, len(rows) - 1])
    under = np.maximum(zq[few, :k], zq[few, k:])
    top, what = ground(C[rows[few]].reshape(-1, 2), (under + t.low - .05).ravel())
    high = np.where(what.reshape(-1, k) >= 0, top.reshape(-1, k) - under, 0.0)
    blocked = None
    if high.max() > CLIMB + .02:
        f = int(np.argmax(high.max(1) > CLIMB + .02))
        blocked = (int(rows[few[f]]), int(np.argmax(high[f])), float(high[f].max()))
    # along the ground a wheel goes with its own turning: forwards +, backwards -
    way = np.sign(np.sum(np.diff(C, axis=0) * np.stack([np.cos(h[1:, None] + turn[1:]), np.sin(h[1:, None] + turn[1:])], -1), -1)) if n > 1 else np.zeros((0, k))
    along = np.concatenate([np.zeros((1, 2 * k)), np.cumsum(d * np.concatenate([way, way], 1), 0)])
    zq = B.dilated(zq, along[rows], t.r)
    near = rows[np.clip(np.searchsorted(rows, np.arange(n), side="right") - 1, 0, len(rows) - 1)]
    z = np.stack([np.interp(gone, gone[rows], zq[:, i]) for i in range(2 * k)], 1) if gone[-1] > 0 else np.repeat(zq[:1], n, 0)
    stands = who[np.searchsorted(rows, near)][:, :k]
    if afloat is not None:
        z = z + np.tile(afloat.move(C, stands, fps), 2)
    zl, zr = z[:, :k], z[:, k:]
    tip = np.clip(np.arctan2(zl - zr, 2 * m.wheel), -math.radians(t.lean), math.radians(t.lean))
    return np.maximum(zl - m.wheel * np.tan(tip), zr + m.wheel * np.tan(tip)), tip, stands, blocked


def ride(m: Machine, x, y, h, height, lean=(0.0, 0.0), most=0.0, ground=None, z0: float = 0.0, fps: float = 25.0, start=None, afloat=None, metres=None,
         plane=None) -> Ride:
    """The bed's middle at ``x``, ``y`` looking to ``h`` at every frame; ``height``, ``lean``, ``most`` as for ``heavy_bed.level``. ``ground(points, from) ->
    (heights, what)``. ``start`` = how the pairs stand at first (radians), ``plane`` = (z, a, b) a frame: the bed is held there (``heavy_pair.plane``)."""
    x, y, h = (np.asarray(v, float) for v in (x, y, h))
    n, k = len(x), len(m.places)
    ground = ground or flat(z0)
    t = m.t
    asked = np.broadcast_to(np.clip(np.asarray(height, float), t.low, t.high), (n,))
    T = H.turntables(x, y, h, m.places)
    off = np.repeat(B.linkage(t, asked, m.drawn, m.pivots)["x"][:, None], k, 1)
    for again in range(3):                                      # (an arm that moves takes its axle elsewhere: there the ground is asked again)
        w = H.steer(x, y, h, m.places, off, m.sides, start, m.close, fps=fps)
        turn = H.late(w.turn, w.stretches, fps)
        C = H.axles(T, h, turn, off)
        g, tip, stands, blocked = _grounded(m, C, h, turn, ground, z0, afloat, fps)
        bed = B.on_plane(g, m.places, t.low, t.high, *plane) if plane is not None else \
            B.level(g, m.places, t.low, t.high, asked, lean, most, fps, m.numbers, metres, say=False)
        pose = B.linkage(t, bed.pairs, m.drawn, m.pivots)
        was, off = off, pose["x"]
        if np.abs(off - was).max() < 1e-3:
            break
    if np.abs(off - was).max() > 1e-6:
        w = H.steer(x, y, h, m.places, off, m.sides, start, m.close, fps=fps)
        turn = H.late(w.turn, w.stretches, fps)
    if plane is None and bed.hangs.max() > .004:
        bed = B.level(g, m.places, t.low, t.high, asked, lean, most, fps, m.numbers, metres)
    lay = bed.a[:, None] * -np.sin(turn) + bed.b[:, None] * np.cos(turn)
    # (the shapes hang on the arm: what the arm turns the wheels do not roll)
    left, right = (v - (pose["arm"] - pose["arm"][:1]) for v in H.rolls(T, h, turn, off, m.wheel, t.r))
    out = Ride(turn, pose["arm"], pose["barrel"], pose["rod"], tip - np.arctan(lay), left, right, bed, g, stands, 0.0, w.quick, list(bed.said))
    if blocked is not None:
        f, i, high = blocked
        at = f" at {D.length_text(float(metres[f]))}" if metres is not None and n > 1 else ""
        out.said.append(f"line {m.numbers[i]} runs into something {high:.2f} m high{at}: its wheels climb {CLIMB:.2f} m at most, so put a ramp there")
    if n > 1:
        out.slide = float(H.slide(T, h, turn, off).max(initial=0.0))
    return out
