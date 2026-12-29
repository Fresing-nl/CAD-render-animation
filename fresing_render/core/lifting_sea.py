"""The winch of a crane at sea, as the film needs it (task 0858d) – NumPy only, no Blender.

``lifting_ship.py`` has the sums of a winch (``active``, ``passive``); here they are asked for one crane that moves in a film on a
ship that moves in the sea, and answered as the rope to pay out at each moment. How to use it: ``tasks/0858/RIDE-API.md``.

* ``Ride``: a ship's motion and where she was put: a place on her as she lies still -> where it is.
* ``rise``: how much higher the rope's top stands than on a still sea, over what the hook holds still against.
* ``hold``: what the winch leaves of that, in the chosen mode.
* ``pay_out``: the rope the picture needs so that its hook shows just that.

m, s, radians; the world's z is up; paid out = down is plus.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import lifting_ship as K, units_text as ut, vessel_motion as VM

COARSE = 0.04              # s: the sums' step at most (``lifting_ship.active`` halves it)
LEAD = K.LEAD
TOL = 0.0005               # m: how far the thinned keys may lie from the sums
MODE_KEYS = {"OFF": K.OFF, "PASSIVE": K.PASSIVE, "ACTIVE": K.ACTIVE, "TENSION": K.TENSION}
FLAT = 0.5                 # a hoist that runs flatter than 30 degrees holds no height


@dataclass
class Ride:
    """``deck``: her motion; ``turn0`` (3, 3) and ``origin``: her frame where she was put, so that a place as she lies still
    (the world the user sees with the sea off) is ``turn0`` @ p + ``origin`` for a place p of her own."""
    deck: K.Deck
    turn0: np.ndarray
    origin: np.ndarray

    def place(self, rest) -> np.ndarray:
        """(n, 3): where the places ``rest`` ((3,) or one per moment) are."""
        p = (np.atleast_2d(np.asarray(rest, float)) - self.origin) @ self.turn0
        return self.deck.o + np.einsum("nij,nj->ni", self.deck.R, np.broadcast_to(p, self.deck.o.shape))

    def turned(self, d) -> np.ndarray:
        """(n, 3): the directions ``d`` as she lies still, turned with her."""
        q = np.atleast_2d(np.asarray(d, float)) @ self.turn0
        return np.einsum("nij,nj->ni", self.deck.R, np.broadcast_to(q, self.deck.o.shape))

    def lifted(self, world) -> np.ndarray:
        """(n,): how much higher her deck is now **straight under** the places ``world`` (n, 3) than it lay there. Taken at the
        height of the point she turns about: a deck 5 m higher differs by 2 cm at 5 degrees."""
        d, up = np.asarray(world, float) - self.deck.o, self.deck.R[:, :, 2]
        return self.deck.o[:, 2] - self.origin[2] - (up[:, 0] * d[:, 0] + up[:, 1] * d[:, 1]) / up[:, 2]

    def level(self) -> "Ride":
        """The same without her roll and pitch: a part of her that stays level."""
        psi = np.arctan2(self.deck.R[:, 1, 0], self.deck.R[:, 0, 0])
        d = self.deck
        return Ride(_Few(d.t, d.o, K._about_up(psi), d.start, d.moves), self.turn0, self.origin)

    def part(self, rows) -> "Ride":
        """Only the moments ``rows``."""
        d = _few(self.deck, rows)
        return Ride(d, self.turn0, self.origin)


class _Few:
    """A deck's places at a few moments that need not be evenly apart (the film's frames)."""

    def __init__(self, t, o, R, start=0, moves=True):
        self.t, self.o, self.R, self.start, self.moves = t, o, R, start, moves


def _few(d, rows) -> _Few:
    return _Few(d.t[rows], d.o[rows], d.R[rows], 0, d.moves)


def ride_at(t, x, y, z, roll, pitch, turn, turn_put: float, origin) -> Ride:
    """A vessel of a list (``blender/vessel_sail``): where her pivot is, roll, pitch and turn at the times ``t``; ``turn_put``:
    her turn where she was put, ``origin``: the pivot there."""
    R = K._about_up(np.asarray(turn, float)) @ K.turn(roll, pitch)
    return Ride(_Few(np.asarray(t, float), np.c_[x, y, z], R), K._about_up(turn_put), np.asarray(origin, float))


def lying(motion: VM.Motion, t, origin, turn_put: float | None = None) -> Ride:
    """A ship lying in the sea at the scene's seconds ``t``. ``turn_put``: None = the scene's one vessel, which rolls about the
    world's axes; else a vessel of a list, which rolls about her own."""
    t = np.asarray(t, float)
    s = motion.sample(t)                        # (the curves of the drawn ship take their T0 out again themselves)
    up = s["heave"] - (motion.heave.base if turn_put is None else 0.0)       # (the scene's one vessel is drawn without the set-
    o = np.asarray(origin, float) + np.c_[np.zeros(len(t)), np.zeros(len(t)), up]                 # down of a long sea)
    T = K.turn(s["roll"], s["pitch"])
    R0 = np.eye(3) if turn_put is None else K._about_up(turn_put)
    return Ride(_Few(t, o, T if turn_put is None else R0 @ T), R0, np.asarray(origin, float))


def step_for(dt: float) -> tuple[float, int]:
    """(the sums' step, how many of them make one film frame of ``dt`` s)."""
    k = max(1, math.ceil(dt / COARSE - 1e-9))
    return dt / k, k


def rise(ride: Ride, other: Ride | None, point, over=None) -> np.ndarray:
    """(n,): how much higher ``point`` (as she lies still) stands than on a still sea – over ``other``'s deck below it, which
    rises itself (``over``: the place whose deck counts, the point itself when None)."""
    p = np.atleast_2d(np.asarray(point, float))
    w = ride.place(p)
    up = w[:, 2] - np.broadcast_to(p[:, 2], (len(w),))
    return up - other.lifted(w if over is None else ride.place(over)) if other is not None else up


def hold(mode: str, u, dt: float, winch: K.Winch, unit: K.Unit, start: int = 0, own=None) -> tuple[np.ndarray, float]:
    """(how far the hook is off its height at each moment, share of the time the winch is at its limit). ``own``: the rise in
    the world when ``u`` counts from a moving deck (a passive unit hangs from the boom, whatever is below)."""
    u = np.asarray(u, float)
    if mode == K.PASSIVE:
        w = u if own is None else np.asarray(own, float)
        h = K.passive(w, dt, unit, start)
        return u - h.paid, h.at_limit
    if mode in (K.ACTIVE, K.TENSION):
        h = K.active(u, dt, winch, start)
        # At its limit: at full rope speed, or speeding up as hard as it can. (K's own share counts the rope speed only: a
        # slow winch in a rough sea is held back by its acceleration nearly all the time.)
        full = np.abs(h.accel[start:]) >= winch.accel / winch.falls * (1.0 - 1e-6)
        fast = np.abs(h.speed[start:]) >= winch.speed / winch.falls * (1.0 - 1e-9)
        return h.left, max(h.at_limit, float(np.mean(full | fast)))
    return u, 0.0


def pay_out(ride: Ride, other: Ride | None, tip, hook, left, plumb: bool) -> np.ndarray:
    """(n,): the rope (m at the hook, down is plus) the winch gives so that the drawn hook stands ``left`` off its height.
    ``tip``, ``hook``: where the rope leaves the boom and the hook, as she lies still ((3,) or one per moment). ``plumb``: the
    load's swing is worked out, the rope hangs from the tip; else the rope leans with the ship as she is drawn."""
    tip, hook = np.atleast_2d(np.asarray(tip, float)), np.atleast_2d(np.asarray(hook, float))
    if plumb:
        return rise(ride, other, tip, hook) - left
    d = hook - tip
    n = np.linalg.norm(d, axis=1)
    d = np.where(n[:, None] > 1e-6, d / np.maximum(n, 1e-6)[:, None], [0.0, 0.0, -1.0])
    down = -ride.turned(d)[:, 2]
    return (rise(ride, other, hook) - left) / np.maximum(down, FLAT)


@dataclass
class Numbers:
    """What the panel's line says of a stretch of sea."""
    tip: float                    # ± m
    hook: float | None            # ± m (None: not worked out)
    taken: float | None           # share of the tip's motion that does not reach the hook
    at_limit: float = 0.0         # share of the time
    film: bool = False            # of the built film, else of ten minutes of this sea
    bare: float | None = None     # ± m: how far the hook would move with the winch Off, over what it holds against
    notes: list = field(default_factory=list)
    works: float = 1.0            # task 0936: the share of the time the winch gives rope; 0 = it waits for its load to hang
    steady: float | None = None   # ± m: what the winch alone leaves at the hooks it works for (None: ``hook``)


def numbers(u, left, at_limit: float, start: int, film: bool = False) -> Numbers:
    a, b = np.asarray(u, float)[start:], np.asarray(left, float)[start:]
    return Numbers(K.swing_through(a), K.swing_through(b), K.taken_out(a, b), float(at_limit), film)


def words(n: Numbers, mode: str, against: str = "") -> str:
    """The panel's line. It says what moves, never whether that is good enough."""
    where = " in this film" if n.film else ""
    if mode != K.OFF and n.hook is not None and n.works <= 0.0:
        return (f"The hook moves ±{ut.dist(n.hook, 2)} with the ship{where}: the load does not hang yet, and the winch waits for that")
    if n.works < 1.0:
        where += " while the load hangs"
    if mode == K.OFF or n.hook is None:
        return f"The hook moves ±{ut.dist(n.tip, 2)} with the boom's tip{where}"
    text = f"The hook still moves ±{ut.dist(n.hook, 2)}{where} (the boom's tip ±{ut.dist(n.tip, 2)})"
    if n.at_limit > 0.0005:
        what = "the unit is on its end stops" if mode == K.PASSIVE else "the winch is at its limit"
        text += f"; {what} {share(n.at_limit)} of the time"
    elif mode == K.PASSIVE:
        text += "; the unit stays off its end stops"
    else:
        text += "; the winch keeps below its limit"
    bare = n.tip if n.bare is None else n.bare
    left = n.hook if n.steady is None else n.steady
    if mode != K.PASSIVE and left >= 0.9 * bare > 0.0:
        text += ". It is too slow for this sea: with the winch Off the hook moves about as much, or less"
    elif mode == K.PASSIVE and left >= 0.9 * bare > 0.0:
        text += ". It does not hold this sea: with the winch Off the hook moves about as much, or less"
    return text


def share(v: float) -> str:
    return "under 1 %" if v < 0.01 else f"{v * 100.0:.0f} %"


def missing(mode: str, winch: K.Winch, unit: K.Unit) -> list[str]:
    """The numbers the mode needs and nobody entered, in words."""
    return unit.missing() if mode == K.PASSIVE else winch.missing() if mode in (K.ACTIVE, K.TENSION) else []


def outside(unit: K.Unit, load: float | None) -> str:
    """'' or that the load on the hook (kg) is not one the passive unit is made for."""
    if load is None or not load > 0.0:
        return ""
    lo, hi = unit.load_min, unit.load_max
    if (lo is None or load >= lo - 1e-6) and (hi is None or load <= hi + 1e-6):
        return ""
    made = (f"{ut.t(lo / 1000.0)} to {ut.t(hi / 1000.0)}" if lo is not None and hi is not None else
            f"at least {ut.t(lo / 1000.0)}" if lo is not None else f"at most {ut.t(hi / 1000.0)}")
    return f"The passive unit is made for {made}; {ut.t(load / 1000.0)} hang on the hook"
