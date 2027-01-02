"""The water behind a vessel: where she sailed, when, and what is left of it (task 0838a). No Blender.

``tasks/0838/WAKE-API.md`` is the hand-over note (names, units, the pictures' channels, an example).

**The track.** ``track(t, x, y, psi, u, v, current=)`` takes the vessel's middle as plain arrays; ``ahead(t, knots, …)``
makes one for a vessel that stands in the scene while the water passes ("Ahead"). Both give the way **through the
water**: in the water's own frame a trail lies still, whatever the current does.

**The trail point** is the middle of the transom – ahead and astern: there the propellers are. (Sailing astern the stern
leads; the water between it and the bow is hidden under the hull.) A hull that goes sideways through the water leaves
it from her middle, and the band is as wide as the hull is seen from the direction she takes through the water.

**The passages.** ``passages(track, hull)`` answers, for any place on the water: ``d`` the distance to the trail (port of
the way she went +), ``T`` when she passed, ``s`` the way sailed there (0 at the film's first frame), ``U`` her speed
there, ``beam`` half the trail's width at the start, ``lead`` how far the hull reached ahead of the trail point. Three
kinds: STILL (nothing), STRAIGHT (one course at one speed: a closed form, no picture, so a slider works live) and MAP
(the **passage map**: pictures of 2 m a point, 32-bit, one for the last and – only when she comes back over her own way
– one for the first passage). A vessel that sails at the first frame has sailed before it (``lead_in``).

**The fields** – one formula each on (d, age = t − T, U, xs = way now − s): ``foam`` (white, about half a minute),
``bubbles`` (turquoise, 1–3 minutes), ``slick`` (the calm lane, about 10 minutes), ``arms`` (the two foam lines of the V),
``kelvin`` (her waves, along the curve), ``churn`` (the propellers' streams), ``trough`` (the hollow and the rooster tail
of a planing boat). All "before the texture": lace, patches and streaks are the shader's. ``Hull.trail`` scales the
lifetimes, never the strength at the stern.

Sources: the turbulent wake's width ~ distance^(1/5) (Milgram et al. 1993); the wake angle ~ 1 / (2 sqrt(2 pi) Fr) of a
fast boat (Rabaud & Moisy 2013; Moisy & Rabaud 2014); bubbles found 10–30 min behind a ship (Ocean Science 17, 1285,
2021); the Kelvin pattern = ``core/vessel_work.kelvin``. "By eye" marks the rest (study 0597, tasks/0597/wake/NOTES.md).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import struct
import time as _time
import uuid
import zlib
from dataclasses import dataclass, field, replace
from typing import NamedTuple

import numpy as np

from . import vessel_work as VW, wake_release as release

G = VW.G
KNOT = VW.KNOT
KELVIN = VW.KELVIN
VERSION = 1              # of the pictures in the cache folder: raise it when the same track would give other numbers

# ---------------------------------------------------------------------------
# constants
# ---------------------------------------------------------------------------

REACH = 150.0            # m: the map holds the trail's neighbourhood this far out (more for a very wide trail:
REACH_BEAMS = 2.2        # … x the half width it starts with, and x the hull's length: her waves run out to the sides, over
REACH_LENGTHS = 1.9      # five lengths of a large ship behind her); every field is 0 beyond it
EDGE = 0.85              # the fields fade out between EDGE * reach and reach
SENTINEL = 2.0           # d of "she never passed here" = SENTINEL * reach
HYST = (1.0, 0.02)       # m, share of d: the distance must rise this much above its minimum to end a passage
TEXEL = 2.0              # m a point (automatic; coarser only when the picture would pass one of the next two)
MAX_SIDE = 8192          # points
MAX_TEXELS = 4_000_000   # points a layer (64 MB)
GUARD = 1.0              # points: where the smooth reading of d is further than this from the nearest point's own d,
                         # two passages meet between the points: the nearest point's numbers count, unmixed

START_KN = 0.5           # knots at the first frame: faster = she was already sailing (below it nothing shows anyway)
STILL_BELOW = START_KN * KNOT   # m/s: too slow to have a direction through the water: a vessel that holds her place shakes
SWING = 10.0             # s: her direction is the mean of this long, and the trail point goes from the stern to the middle
                         # (and the trail from narrow to broad) in no less (by eye)
ASIDE = (math.sin(math.radians(10.0)), math.sin(math.radians(45.0)))   # sine of the drift angle: the trail point goes
                         # from the stern to the middle between these (by eye)

WIDTH_C = 0.83           # half width = beam * max(1, WIDTH_C * (U age / beam) ** WIDTH_P): 1.1 beam at 4 beam (by eye)
WIDTH_P = 0.2            # Milgram 1993
FRONT = 0.5              # a hull that goes sideways starts a trail wider than she is: it grows in over this x the extra
ASIDE_FAINT = (2.0, 5.0)  # knots: a drifting hull's white and bubbles are spread thin below, her propellers' as ahead above
SPEED_ON = (0.5, 2.0)    # knots: nothing below, everything above (the app's wake: smoothstep(0, 2 kn))

FOAM_BAND = (0.55, 1.0)  # x half width: white inside, gone outside (the app's wake band)
FOAM_TAU = (23.33, 38.88, 2.0)   # s: e-fold at Foam fade 4 s = a + b / max(kn, c) = the app's (12 kn + 20 m) / U
FOAM_LATE = (1.5, 0.18)  # the lace's threshold rises by b over a x the e-fold (the app's "late")
FOAM_NEAR = (0.30, 6.0)  # the band's white right behind the stern (a) grows to full over b x beam: the propellers' two
                         # streams stand out there (by eye)

BUB_BAND = (0.30, 1.05)  # (by eye)
BUB_NEAR = (0.55, 22.0)  # strength, e-fold s: the milky water close behind the stern (by eye)
BUB_FAR = (0.45, 130.0)  # strength, e-fold s: the turquoise that stays 1–3 min (by eye, the owner's pick)

SLICK_BAND = (0.75, 1.35)   # (by eye)
SLICK_TAU = 400.0        # s: e-fold of the calm lane: 22 % after 10 min (by eye, the owner's pick) …
LIFE = (600.0, 900.0)    # s: … and its last rest goes between these, so a trail has an end (x Trail)
SLICK_FULL = 0.92        # the lane's strength right behind the stern (by eye)

WOBBLE = (0.45, 20.0)    # the band's edge wanders by up to a x beam, grown in over b s (the shader's noise; by eye)

ARM_FOAM = 0.22          # the app's ARMS
ARM_WIDTH = (1.5, 0.03)  # m + share of the distance behind the stern (the app's)

CHURN_LEN = (1.2, 3.5)   # x whole beam: e-fold behind the propellers = (a + b * load) (by eye, as all of CHURN_)
CHURN_RISE = 1.5         # x propeller diameter: the stream comes up over this distance behind the propeller
CHURN_WIDTH = (0.75, 0.12)   # half width = a * diameter + b * distance behind the propeller
CHURN_MERGE = (1.0, 4.0)     # x whole beam behind the propeller: two streams run into one between these

FAST = (0.45, 0.9)       # Froude number (hull length): from Kelvin's pattern to the narrow V between these
FAST_TRANSVERSE = 0.15   # share of the transverse waves left for a fast boat (by eye, as the next four)
FAST_SIGMA = (0.38, 0.50)   # the V's ridges lie within this share of its angle, inside … outside of their middle …
FAST_GAIN = 1.0          # their share of the height
FAST_WHITE = (0.9, 1.2)  # Froude number a … b: very fast – the V's two foam arms are
FAST_ARMS = 2.5          # … that much whiter (x (1 + this))
# --- how high her waves are (0838d, round 2): crest to trough ``wave_high`` / (m to the side of her way) ^ 1/3
HIGH_BOAT = (0.537, -0.346, 0.56, 0.355)   # a boat: a V^b L^c D^d (m, m/s), measured beside twelve of
#                          them: Bhowmik, Soong, Reichelt, Seddik 1991, as Frontiers in Marine Science 2023 (1220975)
#                          quotes it (y^-0.345)
DRAUGHT = 0.4            # D = this x half her beam
HIGH_SHIP = (0.1, 1.0, 6.0)   # a ship: V^2/g x B (Fr - a)^2 (L/y)^1/3, Kriebel & Seelig 2005, in deep water;
#                          B from b to c between hulls of ``BLUNT`` metres (from memory: 1 … 9, by how blunt the bow is)
BLUNT = (30.0, 120.0)
NEAR = (2.6, 1.5, 2.1)   # x that for a slow vessel, a quick ship, a fast boat: the measured ones are means, well off her
NEAR_FR = (0.18, 0.32)   #                          way (by eye); Froude number: from slow … to quick
HIGH_LEAST = 0.018       # … and never under this x V^2: a slow ship's waves would be a few cm, not to be seen (by eye)
WAVE_FADE = (400.0, 60.0)  # m, m a knot: e-fold on top of that along her way (80 + 30 kn: gone after a few lengths)
DIVERGENT = 0.6          # a slow vessel: the share of the waves that run out to the sides (by eye: it was 0.4)
SHARP = (0.08, 0.28)     # crests narrower than troughs: the share of the second harmonic, slow … fast (by eye)
FAST_FROM = 0.35         # x length: a fast boat's waves begin this far behind her bow, where her bottom meets the water
RIDGE_WIDE = (0.95, 0.75) # … and never wider than so many of their own lengths: a few ridges on each side, not a ploughed field
RIDGE = 1.5              # a fast boat's ridges are straight: they run at this x the V's angle off her way, as far as they are seen
BOW = (0.30, 0.09, 0.42, 0.10)   # a ship's bow wave: x V^2/2g high, highest x length behind the bow, x hb wide, how fast it leaves
#                          her side (m a m); by eye
BOW_WHITE = 0.62         # … how much of its crest is white at the most
RIM = 0.45               # the wedge's rim (``KELVIN_EDGE``) this much softer for a fast boat
STERN = (0.95, 0.6)      # a slow vessel's second train: x length behind the bow, share of the height (by eye)
ONSET = 0.12             # x length: over so much they grow in
# --- the white beside her (0838d, round 2): how much of the water it covers, 0 … 1; all by eye
LAND = 0.27              # x length behind the bow: there a fast boat's spray falls back on the water, on both sides
BAND = (0.95, 0.75, 4.0, 0.85)   # the band's middle off her way: x hb, + x hb grown in over x hb, + share of the V's angle
BAND_WIDE = (0.30, 0.45, 5.0, 0.12)   # its width, the same way
BAND_FADE = (3.0, 0.45, 0.55, 0.75)   # x length: the closed white tears; its share, the lace's, its e-fold x ``foam_tau``
MID = (0.30, 1.25)       # the propellers' own band between them: x hb, white inside, gone outside …
MID_FADE = (4.0, 0.5)     # x length: the closed white tears; how much is left of it
MID_WIDER = 0.012        # … m wider a m
MID_FORK = (0.32, 0.8, 5.0, 16.0)   # it forks: a gap x hb wide, how much of it, open between these x hb behind her
BENT = (-0.4, 0.4)       # the longest and shortest the way beside her counts in a bend
BEND = 3.0               # in a bend the band outside is that much thicker (x how much longer the way is there)
HULL_FORE = 0.18         # x length: the hull has its full beam from here on
ROWS = (0.80, 0.98, 0.70, 1.2)    # a ship's short rows of breaking waves: from … to this share of the wedge's rim, x length:
#                          their e-fold behind the bow, gone
ROWS_FROM = (0.10, 0.20)         # Froude number: none … all of them
THREAD = (0.08, 0.95, 0.6)       # a ship's threads of foam: as far off her side as x hb, + x hb grown in over x length
THREAD_FROM = (0.07, 0.17)       # Froude number: none … all of them
THREAD_FADE = (0.9, 1.0)         # x length behind the stern: gone; how much they cover at the most
PLANE = (0.6, 1.0)       # Froude number: the transom runs dry between these (trough, rooster tail)
TROUGH_LEN = (2.0, 4.0)  # x half beam: the trough's length = (a + b * Fr) * hb (by eye, as the next three)
TROUGH_DEPTH = 0.30      # x half beam
TROUGH_TAPER = 0.75      # the trough narrows to (1 - this) of the beam where it closes
ROOSTER = (0.55, 1.25, 0.30, 0.45)   # height x hb, centre x trough length, length sigma x trough length, width x hb
KELVIN_NOW = (0.5, 3.0)  # knots NOW: her waves calm down when she slows to a stop (by eye)
KELVIN_LEAD = 3.0        # e-folds of the waves' own fade a lead-in holds at least


class WakeError(ValueError):
    """A track nothing can be made of, in plain words."""


def smoothstep(a, b, x):
    x, a, b = np.asarray(x, float), np.asarray(a, float), np.asarray(b, float)
    span = np.where(b == a, 1.0, b - a)
    tt = np.where(b == a, (x >= a).astype(float), np.clip((x - a) / span, 0.0, 1.0))
    return tt * tt * (3.0 - 2.0 * tt)


# ---------------------------------------------------------------------------
# the vessel's numbers
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Hull:
    """What the wake needs of a vessel: ``length`` at the waterline, ``hb`` half her beam (m), ``props`` = (distance
    ahead of the transom, distance to port of the middle line, diameter) of every propeller that pushes ahead (m),
    ``foam_fade`` = the sea's Foam fade (s), ``trail`` = the slider Trail (0 … 2, 1 = 100 %)."""
    length: float = 120.0
    hb: float = 13.5
    props: tuple = ()
    foam_fade: float = 4.0
    trail: float = 1.0

    def froude(self, U):
        return np.asarray(U, float) / math.sqrt(G * self.length)

    def check(self):
        try:
            nums = [self.length, self.hb, self.foam_fade, self.trail, *(v for p in self.props for v in p)]
            good = all(math.isfinite(float(v) + 0.0 * v) for v in nums)
            three = all(len(p) == 3 for p in self.props)
        except (TypeError, ValueError):
            good, three = False, True
        if not good:
            raise WakeError("One of the vessel's sizes is not a number.")
        if not three:
            raise WakeError("A propeller needs three numbers: ahead of the transom, to port, diameter.")
        if self.length <= 0.0 or self.hb <= 0.0:
            raise WakeError("The vessel needs a length and a beam above 0.")
        if self.foam_fade <= 0.0 or self.trail < 0.0:
            raise WakeError("Foam fade must be above 0 and Trail not below 0.")


# ---------------------------------------------------------------------------
# the track
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Track:
    """The way of the hull's middle THROUGH THE WATER. ``x`` ``y`` = metres in the water's frame, ``psi`` rad from +x (the
    bow's direction), ``u`` to the bow and ``v`` to port (m/s through the water). ``ox`` ``oy``: a place in the scene
    + (ox, oy) = the same place in the water's frame; ``wx`` ``wy``: how fast that shift grows (m/s)."""
    t: np.ndarray
    x: np.ndarray
    y: np.ndarray
    psi: np.ndarray
    u: np.ndarray
    v: np.ndarray
    ox: np.ndarray
    oy: np.ndarray
    wx: np.ndarray
    wy: np.ndarray
    seen_at: np.ndarray | None = None        # m/s the trail is drawn at, when that is less (``shown``)

    @property
    def speed(self):
        """m/s through the water (as the trail is drawn)."""
        return np.hypot(self.u, self.v) if self.seen_at is None else self.seen_at


def _numbers(**named):
    """The arrays as one length of floats; a word when one is not."""
    out = {}
    n = None
    for name, v in named.items():
        if v is None:
            if name not in ("u", "v"):
                raise WakeError(f"The track has no {name}.")
            out[name] = None
            continue
        try:
            a = np.atleast_1d(np.asarray(v, float)).astype(float)
        except (TypeError, ValueError):
            raise WakeError(f"The track's {name} is not a list of numbers.") from None
        if a.ndim != 1:
            raise WakeError(f"The track's {name} is not one plain list of numbers.")
        if n is None:
            n, first = len(a), name
        if len(a) == 1 and n != 1:
            a = np.full(n, a[0])
        if len(a) != n:
            raise WakeError(f"The track has {n} values of {first} but {len(a)} of {name}.")
        bad = ~np.isfinite(a)
        if bad.any():
            raise WakeError(f"The track's {name} is not a number at point {int(np.argmax(bad)) + 1} of {n}.")
        out[name] = a
    if not n:
        raise WakeError("The track has no points.")
    return out


def _pair(current):
    try:
        a, b = current
    except (TypeError, ValueError):
        raise WakeError("The current needs two values.") from None
    return a, b


def _in_order(t, *places, said="The track is at two places at once"):
    """The points to keep: a point given twice counts once; a word when the times do not go on."""
    dt = np.diff(t)
    if (dt < 0.0).any():
        k = int(np.argmax(dt < 0.0))
        raise WakeError(f"The track's times go back at point {k + 2} ({t[k]:g} s, then {t[k + 1]:g} s).")
    twice = dt == 0.0
    if twice.any():
        far = np.zeros(len(dt))
        for p in places:
            far = np.maximum(far, np.abs(np.diff(p)))
        if (far[twice] > 1e-3).any():
            k = int(np.argmax(twice & (far > 1e-3)))
            raise WakeError(f"{said}, at {t[k]:g} s.")
    return np.concatenate([[True], ~twice])


def _summed(rate, t):
    """The integral of a rate over time, 0 at the first point."""
    return np.concatenate([[0.0], np.cumsum((rate[1:] + rate[:-1]) / 2.0 * np.diff(t))])


def track(t, x, y, psi, u=None, v=None, current=(0.0, 0.0)) -> Track:
    """A vessel's way from plain arrays, one value a frame (uneven times are fine; one point is too): ``t`` s, ``x`` ``y`` m
    in the scene (over the ground), ``psi`` rad (the bow, from +x, turning to +y), ``u`` ``v`` m/s THROUGH THE WATER to
    the bow and to port. ``current`` = (x, y) m/s in the scene, one pair or two arrays. Without ``u`` and ``v`` they are
    worked out from the places."""
    cx, cy = _pair(current)
    a = _numbers(times=t, x=x, y=y, heading=psi, u=u, v=v, cur_x=cx, cur_y=cy)
    if (a["u"] is None) != (a["v"] is None):
        raise WakeError("The track has one of the two speeds only: give both (to the bow, to port) or none.")
    keep = _in_order(a["times"], a["x"], a["y"])
    a = {k: (None if w is None else w[keep]) for k, w in a.items()}
    t, psi, cx, cy = a["times"], np.unwrap(a["heading"]), a["cur_x"], a["cur_y"]
    ox, oy = -_summed(cx, t), -_summed(cy, t)
    x, y, u, v = a["x"] + ox, a["y"] + oy, a["u"], a["v"]
    c, s = np.cos(psi), np.sin(psi)
    if len(t) > 1:
        dt = np.diff(t)
        vx, vy = np.diff(x) / dt, np.diff(y) / dt
        if u is None:
            gx, gy = (np.gradient(p, t) if len(t) > 2 else np.full(2, q[0]) for p, q in ((x, vx), (y, vy)))
            u, v = gx * c + gy * s, -gx * s + gy * c
        else:
            hx, hy = u * c - v * s, u * s + v * c
            off = np.hypot(vx - (hx[1:] + hx[:-1]) / 2.0, vy - (hy[1:] + hy[:-1]) / 2.0)
            off = float(np.median(off))
            if off > 0.1 + 0.1 * float(np.median(np.hypot(u, v))):
                raise WakeError(f"The track's places and its speeds through the water are {off:.1f} m/s apart: "
                                "is the current missing, or are the speeds over the ground?")
    elif u is None:
        u, v = np.zeros(1), np.zeros(1)
    return Track(t, x, y, psi, u, v, ox, oy, -cx, -cy)


def ahead(t, knots, heading: float = 0.0, x: float = 0.0, y: float = 0.0, current=(0.0, 0.0), dt: float = 0.25) -> Track:
    """"Ahead": the vessel's middle stands at (``x``, ``y``) in the scene, bow to ``heading`` (rad from +x), and the water
    passes at the keyed ``knots`` (at the times ``t``, straight lines between; one of each = one speed). ``current`` =
    (to the bow, to port) m/s, the vessel's frame as in ``vessel_work.water_frame``."""
    cu, cv = _pair(current)
    a = _numbers(times=t, knots=knots, cur_u=cu, cur_v=cv)
    _numbers(heading=heading, x=x, y=y, step=dt)
    if dt <= 0.0:
        raise WakeError("The step between the keys must be above 0.")
    keep = _in_order(a["times"], a["knots"], a["cur_u"], a["cur_v"], said="The speed has two values at once")
    tk, kn, cu, cv = (a[k][keep] for k in ("times", "knots", "cur_u", "cur_v"))
    tt = tk
    if len(tk) > 1:                 # between the keys: fine steps (the way sailed bends while the speed changes)
        parts = [np.linspace(p, q, max(int(math.ceil((q - p) / dt)), 1), endpoint=False) for p, q in zip(tk, tk[1:])]
        tt = np.concatenate(parts + [tk[-1:]])
    u = np.interp(tt, tk, kn) * KNOT - np.interp(tt, tk, cu)
    v = -np.interp(tt, tk, cv)
    c, s = math.cos(heading), math.sin(heading)
    wx, wy = u * c - v * s, u * s + v * c
    ox, oy = _summed(wx, tt), _summed(wy, tt)
    return Track(tt, x + ox, y + oy, np.full(len(tt), float(heading)), u, v, ox, oy, wx, wy)


def shown_speed(speed, knots, trail: bool = False):
    """m/s the trail of a vessel in a current is drawn at (task 0838b): her ``speed`` through the water – but one that lies
    still (``knots`` over the ground, ahead) in a current weaker than "Trail from current" (``trail`` False) shows none."""
    speed, knots = np.asarray(speed, float), np.asarray(knots, float)
    if trail:
        return speed
    low = np.minimum(speed, np.maximum(knots, 0.0) * KNOT)
    return low + (speed - low) * smoothstep(SPEED_ON[0], SPEED_ON[1], knots)


def shown(tr: Track, knots) -> Track:
    """The track with its trail drawn at ``shown_speed`` (``knots``: ahead over the ground, one a point)."""
    return replace(tr, seen_at=shown_speed(np.hypot(tr.u, tr.v), knots))


# ---------------------------------------------------------------------------
# the trail point
# ---------------------------------------------------------------------------

class _Way(NamedTuple):
    t: np.ndarray
    x: np.ndarray            # the trail point, water's frame
    y: np.ndarray
    U: np.ndarray            # m/s through the water
    beam: np.ndarray         # half the trail's width where it starts
    lead: np.ndarray         # how far the hull reaches ahead of the trail point, the way she goes
    course: np.ndarray       # rad: the way she goes through the water


def seen(sin_d, cos_d, hull: Hull):
    """(g, beam, lead) of a hull that goes through the water at the drift angle δ off her bow (0 = ahead, 180° = astern):
    the trail point lies g x half her length behind her middle; ``beam`` = half her width as seen from that direction;
    ``lead`` = from the trail point to her leading end."""
    hl = hull.length / 2.0
    c, sn = np.asarray(cos_d, float), np.abs(np.asarray(sin_d, float))
    g = 1.0 - smoothstep(ASIDE[0], ASIDE[1], sn)
    return g, hull.hb * np.abs(c) + hl * sn, g * hl * c + hl * np.abs(c) + hull.hb * sn * (1.0 - g)


def _eased(t, a, rate: float):
    """``a`` changing by at most ``rate`` a second."""
    dt = np.diff(t)
    if not len(dt) or (np.abs(np.diff(a)) <= rate * dt * (1.0 + 1e-9)).all():
        return a
    out, now = [float(a[0])], float(a[0])
    for to, most in zip(a[1:].tolist(), (rate * dt).tolist()):
        now = min(max(to, now - most), now + most)
        out.append(now)
    return np.array(out)


def _mean(t, a, over: float):
    """``a`` averaged over ``over`` s round every moment (what there is of them at the film's ends)."""
    if len(t) < 3:
        return a
    q0, q1 = np.maximum(t - over / 2.0, t[0]), np.minimum(t + over / 2.0, t[-1])
    total = _summed(a, t)
    return (np.interp(q1, t, total) - np.interp(q0, t, total)) / np.maximum(q1 - q0, 1e-9)


def _trail_way(tr: Track, hull: Hull) -> _Way:
    u, v = _mean(tr.t, tr.u, SWING), _mean(tr.t, tr.v, SWING)      # (not each shake of a vessel that holds her place)
    U = np.hypot(u, v)
    moves = np.nonzero(U > STILL_BELOW)[0]
    if len(moves):              # lying still she keeps the direction she had (before the first move: the first one)
        k = moves[np.clip(np.searchsorted(moves, np.arange(len(U)), side="right") - 1, 0, None)]
        c, s = u[k] / U[k], v[k] / U[k]
    else:
        c, s = np.ones(len(U)), np.zeros(len(U))
    g, beam, lead = seen(s, c, hull)
    if len(moves) and len(moves) < len(U):       # … and swings over to the next one while she lies still
        g, beam, lead = (np.interp(tr.t, tr.t[moves], a[moves]) for a in (g, beam, lead))
    g = _eased(tr.t, g, 1.0 / SWING)
    beam, lead = (_eased(tr.t, a, hull.length / SWING) for a in (beam, lead))
    back = g * hull.length / 2.0
    return _Way(tr.t, tr.x - back * np.cos(tr.psi), tr.y - back * np.sin(tr.psi), tr.speed, beam, lead,
                tr.psi + np.arctan2(s, c))


def _steps(w: _Way):
    """The way sailed at every point of the track (0 at the first). Lying still, a hair's shake adds nothing."""
    seg = np.hypot(np.diff(w.x), np.diff(w.y))
    slow = np.maximum(w.U[1:], w.U[:-1]) < 0.01
    seg = np.where((seg < 1e-9) | (slow & (seg < 2e-3)), 0.0, seg)
    return seg, np.concatenate([[0.0], np.cumsum(seg)])


def lead_in(U: float, hull: Hull) -> float:
    """Seconds a vessel that sails ``U`` m/s at the first frame has sailed before it: as long as the calm lane stays, and
    never less than her waves reach."""
    if U <= START_KN * KNOT:
        return 0.0
    waves = KELVIN_LEAD * (WAVE_FADE[0] + WAVE_FADE[1] * U / KNOT) / U
    return max(LIFE[1] * hull.trail, waves)


# ---------------------------------------------------------------------------
# the passages
# ---------------------------------------------------------------------------

class Reading(NamedTuple):
    """What ``Passages.read`` gives: arrays, one value a place."""
    d: np.ndarray
    T: np.ndarray
    s: np.ndarray
    U: np.ndarray
    beam: np.ndarray
    lead: np.ndarray
    bend: np.ndarray | float = 0.0    # how much longer the way is there than hers: outside of a bend > 0 (``BENT``)


@dataclass
class PassageMap:
    """The pictures. Point (i, j) of row j, column i has its middle at ``x0 + (i + ½) texel``, ``y0 + (j + ½) texel`` in
    the water's frame TURNED by ``angle`` (rad): (x cos + y sin, −x sin + y cos) – so a long straight way lies along the
    picture whatever her heading."""
    x0: float
    y0: float
    texel: float
    reach: float
    angle: float
    last: np.ndarray                  # (H, W, 4) float32: d, T, s, U of the youngest passage
    first: np.ndarray | None          # … of the oldest; None: she never comes back near her own way
    wide: np.ndarray | None           # (H, W, 4) float32: beam, lead of the last and of the first; None: one number
    beam: float
    lead: float
    line: dict = field(default_factory=dict)      # the thinned way it was made from (tests); not in the cache folder
    files: dict = field(default_factory=dict)     # "last" / "first" / "wide" -> path, when it is in the cache folder
    seconds: float = 0.0

    @property
    def shape(self):
        return self.last.shape[:2]

    def pictures(self) -> dict:
        return {k: a for k, a in (("last", self.last), ("first", self.first), ("wide", self.wide)) if a is not None}

    def megabytes(self) -> float:
        return sum(a.nbytes for a in self.pictures().values()) / 1e6

    def uv(self, x, y):
        """Picture coordinates (0 … 1, v up from row 0) of places in the water's frame."""
        h, w = self.shape
        x, y = np.asarray(x, float), np.asarray(y, float)
        c, s = math.cos(self.angle), math.sin(self.angle)
        return (x * c + y * s - self.x0) / (w * self.texel), (y * c - x * s - self.y0) / (h * self.texel)

    def read(self, x, y, layer: str = "last") -> Reading:
        """As the shader reads it: Linear + Extend, and the nearest point's own numbers where two passages meet
        (``GUARD``)."""
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        img = self.last if layer == "last" else self.first
        if img is None:
            return _nowhere(x.shape, self.reach, self.beam, self.lead)
        h, w = self.shape
        u, v = self.uv(x, y)
        fx, fy = np.clip(u * w - 0.5, -1.0, w), np.clip(v * h - 0.5, -1.0, h)
        ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int)
        ax, ay = (fx - ix)[..., None], (fy - iy)[..., None]
        cx0, cx1 = np.clip(ix, 0, w - 1), np.clip(ix + 1, 0, w - 1)
        cy0, cy1 = np.clip(iy, 0, h - 1), np.clip(iy + 1, 0, h - 1)
        nx, ny = np.clip(np.floor(fx + 0.5).astype(int), 0, w - 1), np.clip(np.floor(fy + 0.5).astype(int), 0, h - 1)

        # Fetch each corner only once. The same four distances give the bend.
        corners = (cy0*w+cx0, cy0*w+cx1, cy1*w+cx0, cy1*w+cx1)

        def square(a):
            flat = a.reshape(-1, 4)
            return [flat.take(i, axis=0) for i in corners]

        def smooth(q):
            a, b, c, d = q
            return ((a * (1 - ax) + b * ax) * (1 - ay) + (c * (1 - ax) + d * ax) * ay)

        q = square(img)
        val, near = smooth(q), img.reshape(-1, 4).take(ny*w+nx, axis=0)
        meet = (np.abs(val[..., 0] - near[..., 0]) > GUARD * self.texel)[..., None]
        val = np.where(meet, near, val)
        if self.wide is None:
            beam, lead = np.broadcast_to(self.beam, x.shape), np.broadcast_to(self.lead, x.shape)
        else:
            k = slice(0, 2) if layer == "last" else slice(2, 4)
            two = np.where(meet, self.wide[ny, nx][..., k], smooth(square(self.wide))[..., k])
            beam, lead = two[..., 0], two[..., 1]
        a, b, c, d = [v[..., 2] for v in q]
        gx = (b-a) * (1 - ay[..., 0]) + (d-c) * ay[..., 0]
        gy = (c-a) * (1 - ax[..., 0]) + (d-b) * ax[..., 0]
        bend = np.clip(self.texel / np.maximum(np.hypot(gx, gy), 0.1 * self.texel) - 1.0, *BENT)
        return Reading(val[..., 0], val[..., 1], val[..., 2], val[..., 3], beam, lead, np.where(meet[..., 0], 0.0, bend))


def _nowhere(shape, reach, beam, lead) -> Reading:
    z = np.zeros(shape)
    return Reading(z + SENTINEL * reach, z, z, z, z + beam, z + lead)


STILL, STRAIGHT, MAP = "STILL", "STRAIGHT", "MAP"


@dataclass
class Passages:
    """Where she passed and when (module docstring). ``kind`` STILL / STRAIGHT / MAP; the numbers that hold for the whole
    water: ``reach``, ``beam``, ``lead`` (MAP with ``map.wide``: per place), and for STRAIGHT ``x0`` ``y0`` (the trail point
    at ``t0``, water's frame), ``course`` (rad), ``U`` (m/s)."""
    kind: str
    reach: float
    beam: float
    lead: float
    t0: float = 0.0
    x0: float = 0.0
    y0: float = 0.0
    course: float = 0.0
    U: float = 0.0
    map: PassageMap | None = None
    lead_s: float = 0.0                          # seconds she had sailed before the first frame
    _t: np.ndarray | None = None                 # tables: time -> way, speed, shift
    _s: np.ndarray | None = None
    _U: np.ndarray | None = None
    _o: tuple = ()
    _w: tuple = ()
    variable: bool = False
    groups: tuple | None = None
    onset: float = 0.
    last_motion: float = math.inf
    straight: Passages | None = None  # closed form also for a driven boat forced to make pictures

    @property
    def layers(self) -> tuple:
        return ("last", "first") if self.map is not None and self.map.first is not None else ("last",)

    def released(self, t):
        return smoothstep(self.onset, self.onset + release.CHANGE, t) if self.groups is not None else 0.

    def way_at(self, t):
        """The way sailed at time ``t`` (m; 0 at the first frame): the ONE new keyed number."""
        if self.kind == STRAIGHT:
            return self.U * (np.asarray(t, float) - self.t0)
        return np.interp(t, self._t, self._s)

    def knots_at(self, t):
        """The speed through the water at time ``t``, knots."""
        return np.interp(t, self._t, self._U) / KNOT

    def shift_at(self, t):
        """(x, y) m: a place in the scene + this = the place in the water's frame at time ``t``. (0, 0) without a current
        for a vessel that sails; the way she sailed for one that stands ("Ahead"). Outside the film it goes on evenly."""
        t = np.asarray(t, float)
        over = np.where(t < self._t[0], t - self._t[0], np.where(t > self._t[-1], t - self._t[-1], 0.0))
        if self.kind == MAP:                     # (a map ends with the film)
            over = over * 0.0
        side = np.where(t < self._t[0], 0, -1)
        return tuple(np.interp(t, self._t, o) + over * np.asarray(w)[side] for o, w in zip(self._o, self._w))

    def read(self, x, y, layer: str = "last") -> Reading:
        """(d, T, s, U, beam, lead) at places in the water's frame."""
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        if self.kind == MAP:
            return self.map.read(x, y, layer)
        if self.kind == STILL or layer != "last":
            return _nowhere(x.shape, self.reach, self.beam, self.lead)
        c, s = math.cos(self.course), math.sin(self.course)
        rx, ry = x - self.x0, y - self.y0
        way = rx * c + ry * s
        one = np.ones(x.shape)
        return Reading(ry * c - rx * s, self.t0 + way / self.U, way, one * self.U, one * self.beam, one * self.lead)


def passages(tr: Track, hull: Hull, folder: str | None = None, always_map: bool = False,
             texel: float = TEXEL) -> Passages:
    """Where the vessel of ``tr`` passed and when. ``folder``: the cache folder for the pictures of a MAP – read when they
    were made from the same track, hull and Trail, else made and written there. ``always_map``: a map for a straight
    course too (the tests; the closed form gives the same water)."""
    hull.check()
    w = _trail_way(tr, hull)
    seg, way = _steps(w)
    reach = reach_of(float(w.beam.max()), hull)
    tables = dict(_t=w.t, _s=way, _U=w.U, _o=(tr.ox, tr.oy), _w=(tr.wx, tr.wy))
    shown = w.U > START_KN * KNOT
    if not shown.any():
        return Passages(STILL, reach, float(w.beam[0]), float(w.lead[0]), float(w.t[0]), **tables)
    U0 = float(w.U[0])
    course = _first_course(w, way)
    before = lead_in(U0, hull)
    Um = float(np.median(w.U))
    e, n = math.cos(course), math.sin(course)
    rx, ry = w.x - w.x[0], w.y - w.y[0]
    one_speed = float(np.abs(w.U - Um).max()) <= 0.001 + 0.002 * Um
    straight = None
    if before > 0.0 and one_speed and np.ptp(w.beam) < 0.01 * hull.hb and np.ptp(w.lead) < 0.01 * hull.hb \
            and np.abs(ry * e - rx * n).max() < 0.01 and np.abs(rx * e + ry * n - Um * (w.t - w.t[0])).max() < 0.01:
        p = Passages(STRAIGHT, reach, float(np.median(w.beam)), float(np.median(w.lead)), float(w.t[0]),
                     float(w.x[0]), float(w.y[0]), course, Um, None, before, **tables)
        if not always_map:
            return p
        if np.ptp(w.U) < 1e-8 and np.ptp(w.lead) < 1e-8 and np.ptp(w.beam) < 1e-8 and np.abs(ry*e-rx*n).max() < 1e-8:
            straight = p
    m = None
    key = fingerprint(tr, hull, texel)
    if folder:
        m = read_map(folder, key)
    if m is None:
        m = _make_map(w, seg, way, hull, reach, before, course, texel)
        if folder:
            write_map(m, folder, key)
    last = float(w.t[min(np.flatnonzero(shown)[-1]+1, len(w.t)-1)])
    return Passages(MAP, reach, m.beam, m.lead, float(w.t[0]), map=m, lead_s=before,
                    variable=not one_speed, onset=release.onset(tr), groups=release.table(tr, hull) if not one_speed else None,
                    last_motion=last if not shown[-1] else math.inf, straight=straight, **tables)


def _first_course(w: _Way, way) -> float:
    """The direction the trail point sets out in (rad)."""
    if way[-1] > 1e-3 and w.U[0] > STILL_BELOW:
        k = max(int(np.searchsorted(way, min(0.5, way[-1]), side="left")), 1)
        return math.atan2(w.y[k] - w.y[0], w.x[k] - w.x[0])
    return float(w.course[0])


# ---------------------------------------------------------------------------
# making the map
# ---------------------------------------------------------------------------

X, Y, TIME, SPEED, BEAM, LEAD = range(6)
_TOL = np.array([0.02, 0.02, 0.02, 0.02, 0.10, 0.10])
_TOL_WAY = 0.01       # rad: … and her direction: else the lean at a bend's end spreads over the whole straight leg


def _turning_points(cols, s_full):
    """The way sailed at the points where she turns back, or where her speed is at its lowest below SPEED_ON[1]; at most one
    every half metre."""
    ex, ey, U = np.diff(cols[X]), np.diff(cols[Y]), cols[SPEED]
    if len(ex) < 2:
        return np.empty(0)
    back = ex[1:] * ex[:-1] + ey[1:] * ey[:-1] < 0.0
    low = (U[1:-1] < SPEED_ON[1] * KNOT) & (U[1:-1] <= U[:-2]) & (U[1:-1] < U[2:])
    at = s_full[1:-1][back | low]
    if not len(at):
        return at
    _half_metres, k = np.unique(np.floor(at * 2.0), return_index=True)
    return at[k]


def _thin(t, cols, s_full, step: float):
    """The trail point's way with as few corners as it needs: taken every ``step`` m, then corners dropped while place,
    time, speed (0.02 each), width (0.1 m) and direction stay within straight lines. A stop keeps one corner with two times.
    Returns (s, at arrival (N, 6), time left, direction in, direction out)."""
    total = float(s_full[-1])
    n = max(int(math.ceil(total / step)), 1)
    sg = np.linspace(0.0, total, n + 1)
    stops = np.unique(s_full[1:][np.diff(s_full) == 0.0])
    turns = _turning_points(cols, s_full)        # (where she turns back or is slowest: a corner exactly there)
    if len(turns) and len(stops):
        k = np.searchsorted(stops, turns)
        turns = turns[np.minimum(np.abs(turns - stops[np.clip(k, 0, len(stops) - 1)]),
                                 np.abs(turns - stops[np.clip(k - 1, 0, len(stops) - 1)])) > 0.01]
    stops = np.unique(np.concatenate([stops, turns]))
    if len(stops):
        k = np.searchsorted(stops, sg)
        near = np.minimum(np.abs(sg - stops[np.clip(k, 0, len(stops) - 1)]),
                          np.abs(sg - stops[np.clip(k - 1, 0, len(stops) - 1)]))
        near[[0, -1]] = np.where(np.isin(sg[[0, -1]], stops), 0.0, np.inf)
        sg = np.unique(np.concatenate([sg[near > 0.01], stops]))
        n = len(sg) - 1
    lo = np.clip(np.searchsorted(s_full, sg, side="left"), 1, len(s_full) - 1)       # arriving …
    hi = np.clip(np.searchsorted(s_full, sg, side="right") - 1, 0, len(s_full) - 2)  # … and leaving
    ds = s_full[lo] - s_full[lo - 1]
    f = np.clip(np.where(ds > 0.0, (sg - s_full[lo - 1]) / np.where(ds > 0.0, ds, 1.0), 1.0), 0.0, 1.0)
    q = np.stack([c[lo - 1] + (c[lo] - c[lo - 1]) * f for c in cols], axis=1)
    ds = s_full[hi + 1] - s_full[hi]
    f = np.clip(np.where(ds > 0.0, (sg - s_full[hi]) / np.where(ds > 0.0, ds, 1.0), 1.0), 0.0, 1.0)
    out = np.maximum(t[hi] + (t[hi + 1] - t[hi]) * f, q[:, TIME])
    out[0] = max(out[0], t[0])
    chord = np.arctan2(np.diff(q[:, Y]), np.diff(q[:, X]))
    if n > 1:
        pa = np.arctan2(np.gradient(q[:, Y], sg), np.gradient(q[:, X], sg))
        turn = np.abs(_wrap(np.diff(chord))) > math.radians(45.0)        # a corner (she turned back): each side its own
        a_in, a_out = pa.copy(), pa.copy()
        a_in[1:-1] = np.where(turn, chord[:-1], pa[1:-1])
        a_out[1:-1] = np.where(turn, chord[1:], pa[1:-1])
    else:
        a_in = a_out = np.full(2, chord[0])
    stop = (out - q[:, TIME]) > 1e-6
    mid = np.unwrap(a_out)
    from_in = mid + _wrap(a_in - a_out)
    keep, i = [0], 0
    while i < n:
        best, j = i + 1, min(i + 2, n)
        while j > best:
            k = slice(i + 1, j)
            if stop[k].any():
                break
            g = ((sg[k] - sg[i]) / (sg[j] - sg[i]))[:, None]
            from_ = q[i].copy()
            from_[TIME] = out[i]
            if (np.abs(from_ + (q[j] - from_) * g - q[k]) > _TOL).any() \
                    or (np.abs(mid[i] + (from_in[j] - mid[i]) * g[:, 0] - mid[k]) > _TOL_WAY).any():
                break
            best, j = j, min(j + max(1, (j - i) // 2), n)      # (grows: a straight leg is one piece in ~log steps)
        keep.append(best)
        i = best
    return sg[keep], q[keep], out[keep], a_in[keep], a_out[keep]


def _wrap(a):
    return (np.asarray(a) + np.pi) % (2.0 * np.pi) - np.pi


def _comes_back(s, q, reach: float) -> bool:
    """She comes back near her own way (a crossing, a circle, a turn back): then two layers are needed."""
    chord = np.arctan2(np.diff(q[:, Y]), np.diff(q[:, X]))
    long = np.diff(s) > 1e-6
    if (np.abs(_wrap(np.diff(chord[long]))) > math.radians(100.0)).any():
        return True
    total = float(s[-1] - s[0])
    n = min(max(int(total / (reach / 6.0)), 2), 2000)
    sg = np.linspace(s[0], s[-1], n + 1)
    x, y = np.interp(sg, s, q[:, X]), np.interp(sg, s, q[:, Y])
    far = np.hypot(x[:, None] - x[None, :], y[:, None] - y[None, :])
    along = np.abs(sg[:, None] - sg[None, :])
    return bool(((far < 2.0 * reach) & (along > 1.3 * far + 2.0 * total / n)).any())


PAST = 1.0            # a point past a piece's end (between the lines square to the way at its ends) belongs to the next
                      # piece, also where this one is a hair nearer: metres past count as distance


def _tilts(px, py, a_in, a_out):
    """Per piece (tan a, tan b): how far the lines SQUARE TO THE WAY at its two ends lean from square to the piece."""
    ca = np.arctan2(np.diff(py), np.diff(px))
    a, b = _wrap(ca - a_out[:-1]), _wrap(a_in[1:] - ca)
    return np.tan(np.clip(a, -1.3, 1.3)), np.tan(np.clip(b, -1.3, 1.3))


def _along(u, v, L, ta, tb):
    """Where along a piece (0 … 1, not clipped) a place belongs: between the lines square to the way at the piece's ends
    (u along it, v to port, m). Straight: the foot of the perpendicular; round a bend the place on the arc, so time and
    way do not jump from piece to piece (1.3 m at 100 m beside a 300 m turn on the foot alone)."""
    return (u - v * ta) / np.maximum(L - v * (ta + tb), 0.05 * L)


def _near(k, px, py, tas, tbs, xs, ys, reach_c):
    """Piece ``k`` seen from the picture's points round it: (their box, the distance to its start, the distance to it,
    port +, the distance the search goes by, where along it); None: no point near."""
    ax, ay, bx, by = px[k], py[k], px[k + 1], py[k + 1]
    ex, ey = bx - ax, by - ay
    L = math.hypot(ex, ey)
    i0, i1 = np.searchsorted(xs, (min(ax, bx) - reach_c, max(ax, bx) + reach_c))
    j0, j1 = np.searchsorted(ys, (min(ay, by) - reach_c, max(ay, by) + reach_c))
    if L < 1e-6 or i1 <= i0 or j1 <= j0:
        return None
    rx, ry = (xs[i0:i1] - ax)[None, :], (ys[j0:j1] - ay)[:, None]
    u, v = (rx * ex + ry * ey) / L, (ex * ry - ey * rx) / L
    past = np.maximum(np.maximum(-u, u - L), 0.0)
    dist = np.sqrt(v * v + past * past).astype(np.float32)
    f = _along(u, v, L, tas[k], tbs[k])
    key = dist + (PAST * L * np.maximum(np.maximum(f - 1.0, -f), 0.0)).astype(np.float32)
    return (slice(j0, j1), slice(i0, i1)), (rx, ry), dist, np.where(v >= 0.0, dist, -dist), key, np.clip(f, 0.0, 1.0)


def _scan(px, py, tas, tbs, xs, ys, reach_c):
    """She never comes back: per point the piece (−1: none), where along it, and the signed distance, of the nearest."""
    grid = (len(ys), len(xs))
    best = np.full(grid, np.inf, np.float32)
    piece, where, d = np.full(grid, -1, np.int32), np.zeros(grid, np.float32), np.zeros(grid, np.float32)
    for k in range(len(px) - 1):
        n = _near(k, px, py, tas, tbs, xs, ys, reach_c)
        if n is None:
            continue
        box, _r, dist, side, key, f = n
        b = best[box]
        take = (dist <= reach_c) & (key < b)
        b[take] = key[take]
        piece[box][take] = k
        where[box][take] = f[take]
        d[box][take] = side[take]
    return piece, where, d


def _over(d, core):
    """How far a passage at distance ``d`` is from having gone OVER a place (0: it did)."""
    return np.maximum(np.abs(d) - core, 0.0)


def _scan_two(px, py, tas, tbs, core, xs, ys, reach_c):
    """She comes back: every passage of every point in the order of time (one ends when the distance has risen by HYST,
    the next begins when it falls by as much again), and of them two: (the younger, the older), each as ``_scan`` gives it.
    Which two: those that went over the place – the first and the last of them –, else the nearest. ``core``: per piece
    the half width that counts as "over"."""
    size = len(ys) * len(xs)
    grid = np.arange(size, dtype=np.int64).reshape(len(ys), len(xs))
    i4, f4 = (lambda v: np.full(size, v, np.int32)), (lambda v: np.full(size, v, np.float32))
    piece, where, d, best, low = i4(-1), f4(0), f4(0), f4(np.inf), f4(np.inf)       # the passage going on
    high = f4(-1)                                # < 0: she comes nearer or is nearest; else the furthest since
    met = i4(-10)
    new = [i4(-1), f4(0), f4(0), f4(np.inf)]     # the two kept: piece, where, d, how far from over the place
    old = [i4(-1), f4(0), f4(0), f4(np.inf)]

    def ended(at):
        """The passages going on at the points ``at`` are complete."""
        at = at[piece[at] >= 0]
        if not len(at):
            return
        e = _over(d[at], core[piece[at]]) + np.where(piece[at] == len(px) - 2, 1e-3, 0.0)     # (the piece past the film
        eo, en = old[3][at], new[3][at]                                                      # never drives out a real one)
        shift = (old[0][at] < 0) | ((eo > en) & (eo > e))                    # the older goes, the younger takes its place
        put = shift | (new[0][at] < 0) | ((en >= eo) & (en >= e))            # (else this one is the furthest: not kept)
        a = at[shift & (new[0][at] >= 0)]
        for o, n in zip(old, new):
            o[a] = n[a]
        a = at[put]
        for n, v in zip(new, (piece[a], where[a], d[a], e[put])):
            n[a] = v

    n = 0
    for k in range(len(px) - 1):
        got = _near(k, px, py, tas, tbs, xs, ys, reach_c)
        n += 1
        if got is None:
            continue
        box, (rx, ry), dist, side, key, f = got
        inside = dist <= reach_c
        at = grid[box][inside]
        start = np.sqrt(rx * rx + ry * ry)[inside].astype(np.float32)
        dist, side, key, f = dist[inside], side[inside], key[inside], f[inside].astype(np.float32)
        lo, hi = low[at], high[at]
        risen = (hi >= 0.0) | (start > lo + HYST[0] + HYST[1] * lo)
        hi = np.where(met[at] < n - 1, np.float32(np.inf), np.where(risen, np.maximum(hi, start), np.float32(-1)))
        begins = (hi >= 0.0) & (dist < hi - HYST[0] - HYST[1] * dist)
        met[at] = n
        ended(at[begins])
        high[at] = np.where(begins, np.float32(-1), hi)
        take = begins | ((hi < 0.0) & (key < best[at]))
        a = at[take]
        piece[a], where[a], d[a], best[a], low[a] = k, f[take], side[take], key[take], dist[take]
    ended(np.arange(size))
    return tuple(tuple(a.reshape(grid.shape) for a in p[:3]) for p in (new, old))


def _cores(q):
    """Per piece the half width within which she went over a place; the piece past the last frame: none."""
    core = np.maximum(q[1:, BEAM], q[:-1, BEAM])
    core[-1] = 0.0
    return core


def _picture(piece, where, d, s, q, out, sentinel, widths: bool):
    """(d, T, s, U) and, with ``widths``, (beam, lead) of the points from the piece each belongs to."""
    has = piece >= 0
    k = piece[has]
    f = where[has].astype(float)

    def fill(columns, a):
        for c, (from_, to) in enumerate(columns):
            v = np.zeros(piece.shape, np.float32)
            v[has] = from_[k] + (to[1:] - from_[:-1])[k] * f
            a[..., c] = v
        return a
    four = np.empty((*piece.shape, 4), np.float32)
    four[..., 0] = np.where(has, d, np.float32(sentinel))
    fill(((out, q[:, TIME]), (s, s), (q[:, SPEED], q[:, SPEED])), four[..., 1:])
    if not widths:
        return four, None
    return four, fill(((q[:, BEAM], q[:, BEAM]), (q[:, LEAD], q[:, LEAD])), np.empty((*piece.shape, 2), np.float32))


def _turned(x, y, a):
    c, s = math.cos(a), math.sin(a)
    return x * c + y * s, y * c - x * s


def _best_angle(x, y, pad: float) -> float:
    """The turn that makes the picture smallest (0 unless it saves a tenth)."""
    def area(a):
        p, r = _turned(x, y, a)
        return (np.ptp(p) + 2 * pad) * (np.ptp(r) + 2 * pad)
    tries = [math.atan2(y[-1] - y[0], x[-1] - x[0])] + [math.radians(v) for v in range(5, 90, 5)]
    best = min(tries, key=area)
    return best if area(best) < 0.9 * area(0.0) else 0.0


def _make_map(w: _Way, seg, way, hull: Hull, reach, before, course, texel) -> PassageMap:
    clock = _time.perf_counter()
    cols = [w.x, w.y, w.t, w.U, w.beam, w.lead]
    t, s_full = w.t, way
    if way[-1] > 0.0:
        s, q, out, a_in, a_out = _thin(t, cols, s_full, max(2.0 * texel, 1.0))
    else:                                        # (one frame)
        s, q, out = np.zeros(1), np.array([[c[0] for c in cols]]), t[-1:].copy()
        a_in = a_out = np.array([course])
    a_in, a_out = a_in.copy(), a_out.copy()
    if before > 0.0:                             # she was already sailing: straight, at the first frame's speed
        U0 = float(w.U[0])
        m = U0 * before
        p = q[0].copy()
        p[[X, Y, TIME]] = q[0, X] - m * math.cos(course), q[0, Y] - m * math.sin(course), q[0, TIME] - before
        s, q, out = np.concatenate([[s[0] - m], s]), np.vstack([p, q]), np.concatenate([p[TIME:TIME + 1], out])
        a_in, a_out = np.concatenate([[course], a_in]), np.concatenate([[course], a_out])
        a_in[1] = course
    ahead_m = hull.length + 10.0                 # the water beside the hull at the last frame: her bow's waves
    U1, a1 = float(q[-1, SPEED]), float(a_in[-1])
    p = q[-1].copy()
    p[[X, Y, TIME]] = (q[-1, X] + ahead_m * math.cos(a1), q[-1, Y] + ahead_m * math.sin(a1),
                       out[-1] + ahead_m / max(U1, 0.05))
    s, q, out = np.append(s, s[-1] + ahead_m), np.vstack([q, p]), np.append(out, p[TIME])
    a_out[-1] = a1
    a_in, a_out = np.append(a_in, a1), np.append(a_out, a1)
    # the picture
    pad = reach + 4.0 * texel                    # worked out a little further than the fields reach + a border
    angle = _best_angle(q[:, X], q[:, Y], pad)
    px, py = _turned(q[:, X], q[:, Y], angle)
    while True:
        pad = reach + 4.0 * texel
        W, H = (int(math.ceil((np.ptp(v) + 2 * pad) / texel)) for v in (px, py))
        if max(W, H) <= MAX_SIDE and W * H <= MAX_TEXELS:
            break
        texel *= max(max(W, H) / MAX_SIDE, math.sqrt(W * H / MAX_TEXELS), 1.02)
    x0, y0 = float(px.min() - pad), float(py.min() - pad)
    way_ = px, py, *_tilts(px, py, a_in - angle, a_out - angle)
    points = x0 + (np.arange(W) + 0.5) * texel, y0 + (np.arange(H) + 0.5) * texel, reach + 2.0 * texel
    sentinel = SENTINEL * reach
    vis = q[:, SPEED] > START_KN * KNOT          # one width for all of it, or a picture of the widths
    beam, lead = float(np.median(q[vis, BEAM])), float(np.median(q[vis, LEAD]))
    one = np.abs(q[vis, BEAM] - beam).max() < 0.02 * hull.hb and np.abs(q[vis, LEAD] - lead).max() < 0.02 * hull.length
    wide1 = first = None
    if _comes_back(s, q, reach + 2.0 * texel):
        a, b = _scan_two(*way_, _cores(q), *points)
        last, wide0 = _picture(*a, s, q, out, sentinel, not one)
        if (b[0] >= 0).any():
            first, wide1 = _picture(*b, s, q, out, sentinel, not one)
    else:
        last, wide0 = _picture(*_scan(*way_, *points), s, q, out, sentinel, not one)
    if one:
        wide = None
    else:                                        # (where she never passed: the usual width, never 0)
        wide = np.concatenate([wide0, np.zeros_like(wide0) if wide1 is None else wide1], axis=2)
        for k, usual in enumerate((beam, lead, beam, lead)):
            nobody = wide[..., 0 if k < 2 else 2] <= 0.0 if k % 2 == 0 else nobody
            wide[..., k][nobody] = usual
    m = PassageMap(x0, y0, float(texel), float(reach), float(angle), last, first, wide, beam, lead,
                   {"s": s, "q": q, "out": out, "a_in": a_in, "a_out": a_out})
    m.seconds = _time.perf_counter() - clock
    return m


def exact(m: PassageMap, x, y):
    """Brute force for the tests: at places (x, y) of the water's frame every piece of the way is looked at, all passages
    are listed and two chosen as ``_scan_two`` does (``_scan`` when the map has one layer). Returns (first, last): arrays
    (N, 6) d, T, s, U, beam, lead; NaN where there is none."""
    s, q, out = m.line["s"], m.line["q"], m.line["out"]
    px, py, core = q[:, X], q[:, Y], _cores(q)
    tas, tbs = _tilts(px, py, m.line["a_in"], m.line["a_out"])
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    first, last = np.full((len(x), 6), np.nan), np.full((len(x), 6), np.nan)
    ex, ey = np.diff(px), np.diff(py)
    L = np.maximum(np.hypot(ex, ey), 1e-9)
    reach = m.reach + 2.0 * m.texel
    for i, (cx, cy) in enumerate(zip(x, y)):
        u, v = ((cx - px[:-1]) * ex + (cy - py[:-1]) * ey) / L, (ex * (cy - py[:-1]) - ey * (cx - px[:-1])) / L
        dist = np.hypot(v, np.maximum(np.maximum(-u, u - L), 0.0))
        f = _along(u, v, L, tas, tbs)
        key = dist + PAST * L * np.maximum(np.maximum(f - 1.0, -f), 0.0)
        near = np.nonzero(dist <= reach)[0]
        if not len(near):
            continue
        if m.first is None:
            found = [int(near[np.argmin(key[near])])]
        else:
            found, high, at_start = [], math.inf, np.hypot(cx - px, cy - py)
            for n, k in enumerate(near):
                if n and near[n - 1] != k - 1:
                    high = math.inf
                elif high >= 0.0 or at_start[k] > dist[found[-1]] * (1.0 + HYST[1]) + HYST[0]:
                    high = max(high, at_start[k])
                if high >= 0.0:
                    if dist[k] < high - HYST[0] - HYST[1] * dist[k]:
                        found.append(int(k))
                        high = -1.0
                elif key[k] < key[found[-1]]:
                    found[-1] = int(k)
        if len(found) > 2:
            far = [float(_over(dist[k], core[k])) + (1e-3 if k == len(L) - 1 else 0.0) for k in found]
            over = [k for k, e in zip(found, far) if e == 0.0]
            found = [over[0], over[-1]] if len(over) > 1 else sorted(sorted(found, key=lambda k: far[found.index(k)])[:2])
        for rows, k in ((last, found[-1]), (first, found[0] if len(found) > 1 else None)):
            if k is not None:
                g = min(max(float(f[k]), 0.0), 1.0)
                mix = q[k] + (q[k + 1] - q[k]) * g
                rows[i] = (math.copysign(dist[k], v[k]), out[k] + (q[k + 1, TIME] - out[k]) * g,
                           s[k] + (s[k + 1] - s[k]) * g, mix[SPEED], mix[BEAM], mix[LEAD])
    return first, last


# ---------------------------------------------------------------------------
# the pictures in the cache folder
# ---------------------------------------------------------------------------

def fingerprint(tr: Track, hull: Hull, texel: float = TEXEL) -> str:
    """What a map was made from, as text: the way through the water (to 0.1 mm), the hull's size, Trail, the version."""
    h = hashlib.sha256(json.dumps([VERSION, round(hull.length, 4), round(hull.hb, 4), round(hull.trail, 4),
                                   round(texel, 4), len(tr.t)]).encode())
    for a in (tr.t, tr.x, tr.y, tr.psi, tr.u, tr.v) + ((tr.seen_at,) if tr.seen_at is not None else ()):
        h.update((np.round(np.asarray(a, np.float64), 4 if a is not tr.psi else 6) + 0.0).astype("<f8").tobytes())
    return h.hexdigest()


def _paths(folder, key):
    base = os.path.join(folder, f"wake_{key[:20]}")
    return base + ".json", {k: f"{base}_{k}.exr" for k in ("last", "first", "wide")}


def write_map(m: PassageMap, folder: str, key: str) -> bool:
    """The map's pictures as 32-bit EXR files (R G B A = the four channels, row 0 at the bottom as Blender loads them) and,
    last, the .json that says they are whole. False when the folder cannot be written: the map in memory still serves."""
    info, paths = _paths(folder, key)
    done = {}
    try:
        os.makedirs(folder, exist_ok=True)
        for name, a in m.pictures().items():
            _swap_in(paths[name], exr_bytes(a))
            done[name] = os.path.getsize(paths[name])
        h, w = m.shape
        head = {"version": VERSION, "fingerprint": key, "x0": m.x0, "y0": m.y0, "texel": m.texel, "reach": m.reach,
                "angle": m.angle, "beam": m.beam, "lead": m.lead, "width": w, "height": h, "files": done}
        _swap_in(info, json.dumps(head, indent=1).encode())
    except OSError:
        return False
    m.files = {name: paths[name] for name in done}
    return True


def _swap_in(path: str, data: bytes):
    tmp = f"{path}.{os.getpid()}.{uuid.uuid4().hex[:8]}.part"
    try:
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def read_map(folder: str, key: str) -> PassageMap | None:
    """The map of this fingerprint from the cache folder; None when it is missing, damaged or of another version."""
    info, paths = _paths(folder, key)
    try:
        with open(info, "rb") as f:
            h = json.loads(f.read())
        if h["version"] != VERSION or h["fingerprint"] != key or "last" not in h["files"]:
            return None
        pics = {}
        for name, size in h["files"].items():
            if os.path.getsize(paths[name]) != size:
                return None
            with open(paths[name], "rb") as f:
                pics[name] = exr_array(f.read())
            if pics[name].shape != (h["height"], h["width"], 4):
                return None
        if not (all(math.isfinite(h[k]) for k in ("x0", "y0", "angle", "beam", "lead"))
                and 0.0 < h["texel"] < math.inf and 0.0 < h["reach"] < math.inf):
            return None
        m = PassageMap(*(float(h[k]) for k in ("x0", "y0", "texel", "reach", "angle")), pics["last"], pics.get("first"),
                       pics.get("wide"), float(h["beam"]), float(h["lead"]))
        m.files = {name: paths[name] for name in pics}
        return m
    except (OSError, ValueError, KeyError, TypeError, AttributeError, struct.error, zlib.error, RecursionError,
            OverflowError):
        return None


def tidy(folder: str, keep: int = 20) -> int:
    """Takes the oldest maps out of the cache folder, all but ``keep`` (made again when needed). Returns how many."""
    try:
        old = [n[:-5] for n in os.listdir(folder) if n.startswith("wake_") and n.endswith(".json")]
        old.sort(key=lambda n: os.path.getmtime(os.path.join(folder, n + ".json")), reverse=True)
    except OSError:
        return 0
    whole = set(old)
    for n in os.listdir(folder):                 # what a stopped write left: older than a day, and no .json beside it
        path = os.path.join(folder, n)
        if n.startswith("wake_") and (n.endswith(".part") or (n.endswith(".exr") and n.rsplit("_", 1)[0] not in whole)):
            try:
                if _time.time() - os.path.getmtime(path) > 86400.0:
                    os.remove(path)
            except OSError:
                pass
    gone = 0
    for n in old[max(int(keep), 0):]:
        for end in (".json", "_last.exr", "_first.exr", "_wide.exr", "_following.exr"):     # (the .json first: never half a map)
            try:
                os.remove(os.path.join(folder, n + end))
            except OSError:
                pass
        gone += 1
    return gone


_EXR_MAGIC = struct.pack("<II", 20000630, 2)
_ROWS = 16                                       # rows a block (EXR's ZIP)


def exr_bytes(a: np.ndarray) -> bytes:
    """(H, W, 4) float32 -> an OpenEXR file (32-bit, ZIP); row 0 is the bottom row, as in Blender's pixels."""
    a = np.ascontiguousarray(a, "<f4")
    H, W, _four = a.shape
    chan = b"".join(c + b"\0" + struct.pack("<iB3xii", 2, 0, 1, 1) for c in (b"A", b"B", b"G", b"R")) + b"\0"
    box = struct.pack("<iiii", 0, 0, W - 1, H - 1)
    head = _EXR_MAGIC
    for name, kind, val in ((b"channels", b"chlist", chan), (b"compression", b"compression", b"\x03"),
                            (b"dataWindow", b"box2i", box), (b"displayWindow", b"box2i", box),
                            (b"lineOrder", b"lineOrder", b"\0"), (b"pixelAspectRatio", b"float", struct.pack("<f", 1.0)),
                            (b"screenWindowCenter", b"v2f", struct.pack("<ff", 0.0, 0.0)),
                            (b"screenWindowWidth", b"float", struct.pack("<f", 1.0))):
        head += name + b"\0" + kind + b"\0" + struct.pack("<i", len(val)) + val
    head += b"\0"
    rows = np.moveaxis(a[::-1, :, ::-1], 2, 1)   # top row first, channels A B G R one after the other
    blocks, at, pos = [], [], len(head) + 8 * ((H + _ROWS - 1) // _ROWS)
    for y in range(0, H, _ROWS):
        raw = np.ascontiguousarray(rows[y:y + _ROWS]).view(np.uint8).ravel()
        b = np.concatenate([raw[0::2], raw[1::2]])
        b[1:] = b[1:] - b[:-1] + np.uint8(128)
        z = zlib.compress(b.tobytes(), 1)
        if len(z) >= len(raw):
            z = raw.tobytes()
        at.append(pos)
        blocks.append(struct.pack("<ii", y, len(z)) + z)
        pos += len(blocks[-1])
    return b"".join([head, struct.pack(f"<{len(at)}Q", *at), *blocks])


def exr_array(data: bytes) -> np.ndarray:
    """What ``exr_bytes`` wrote (only its own form); ValueError when it is not that."""
    if data[:8] != _EXR_MAGIC:
        raise ValueError("not a picture of ours")
    pos, box = 8, None
    while data[pos:pos + 1] != b"\0":
        end = data.index(b"\0", pos)
        kind = data.index(b"\0", end + 1)
        (n,) = struct.unpack_from("<i", data, kind + 1)
        if data[pos:end] == b"dataWindow":
            box = struct.unpack_from("<iiii", data, kind + 5)
        if n < 0:
            raise ValueError("damaged")
        pos = kind + 5 + n
    if box is None or box[:2] != (0, 0) or not (0 <= box[2] < 1 << 16 and 0 <= box[3] < 1 << 16):
        raise ValueError("damaged")
    W, H = box[2] + 1, box[3] + 1
    count = (H + _ROWS - 1) // _ROWS
    at = struct.unpack_from(f"<{count}Q", data, pos + 1)
    if (H * W) > 4 * len(data) * 1100:           # (more points than ZIP could ever have packed into it)
        raise ValueError("damaged")
    out = np.empty((H, W, 4), np.float32)
    for i, p in enumerate(at):
        y, n = struct.unpack_from("<ii", data, p)
        k = min(_ROWS, H - i * _ROWS)
        size = k * W * 16
        z = data[p + 8:p + 8 + max(n, 0)]
        if y != i * _ROWS or len(z) != n:
            raise ValueError("damaged")
        if n == size:
            raw = np.frombuffer(z, np.uint8)
        else:
            b = np.frombuffer(zlib.decompress(z), np.uint8)
            if len(b) != size:
                raise ValueError("damaged")
            b = b.copy()
            b[1:] -= np.uint8(128)
            b = np.cumsum(b, dtype=np.uint8)
            raw = np.empty(size, np.uint8)
            half = (size + 1) // 2
            raw[0::2], raw[1::2] = b[:half], b[half:]
        rows = np.frombuffer(raw.tobytes(), "<f4").reshape(k, 4, W)
        out[H - y - k:H - y] = np.moveaxis(rows, 1, 2)[::-1, :, ::-1]
    return out


# ---------------------------------------------------------------------------
# the fields (each "before the texture"); d, T, s, U, beam, lead as read; age = t - T, xs = way now - s
# ---------------------------------------------------------------------------

def wake_angle(fr):
    """Half angle (rad) of the V of the largest waves at hull-length Froude number ``fr``: Kelvin's 19.47° up to
    Fr ~ 0.59, then 1 / (2 sqrt(2 pi) Fr) (Moisy & Rabaud 2014)."""
    fr = np.maximum(np.asarray(fr, float), 1e-6)
    return np.minimum(KELVIN, 1.0 / (2.0 * math.sqrt(2.0 * math.pi) * fr))


def reach_of(beam: float, hull: Hull) -> float:
    """How far to the sides of her way anything of the wake is drawn (m), ``beam`` = half its width at the start."""
    return max(REACH, REACH_BEAMS * float(beam), REACH_LENGTHS * hull.length)


def edge(d, reach: float = REACH):
    return 1.0 - smoothstep(EDGE * reach, reach, np.abs(d))


def speed_on(U):
    return smoothstep(SPEED_ON[0], SPEED_ON[1], np.asarray(U, float) / KNOT)


def _beam(hull: Hull, beam):
    return hull.hb if beam is None else np.asarray(beam, float)


def half_width(age, U, hull: Hull, beam=None):
    """Half width (m) of the turbulent wake ``age`` s after she passed at ``U`` m/s; ``beam`` = half of it at the start
    (None: the hull's half beam)."""
    b = _beam(hull, beam)
    xe = np.maximum(np.asarray(U, float) * np.maximum(age, 0.0), 1e-3)
    return b * np.maximum(1.0, WIDTH_C * (xe / b) ** WIDTH_P)


def foam_tau(U, hull: Hull):
    """The white's e-fold (s): the app's wake, x the sea's Foam fade, x Trail."""
    kn = np.maximum(np.asarray(U, float) / KNOT, FOAM_TAU[2])
    return (FOAM_TAU[0] + FOAM_TAU[1] / kn) * hull.foam_fade / 4.0 * max(hull.trail, 1e-6)


def _fades(age, tau: float, hull: Hull):
    """exp(-age / (tau x Trail))."""
    return np.exp(-np.maximum(age, 0.0) / (tau * max(hull.trail, 1e-6)))


def front(age, U, hull: Hull, beam=None):
    """The trail's start: at once behind a hull as wide as it (ahead); where it is wider – she goes sideways, or swings
    to it – it grows in along the way, or it would begin with a straight cut in the open water beside her (0838b)."""
    wider = np.maximum(_beam(hull, beam) - hull.hb, 0.0)
    return np.where(np.asarray(age) > 0.0, smoothstep(0.0, FRONT * wider + 1e-6, np.asarray(U, float) * np.maximum(age, 0.0)),
                    0.0)


def thin(U, hull: Hull, beam=None):
    """The white and the bubbles of a hull that goes sideways, spread over a trail as wide as she is long: fainter by as much
    as it is wider (a vessel that lies still in a current: a faint trail). Sailing with a current from the side her propellers
    make it: as ahead."""
    share = hull.hb / np.maximum(_beam(hull, beam), hull.hb)
    return share + (1.0 - share) * smoothstep(ASIDE_FAINT[0], ASIDE_FAINT[1], np.asarray(U, float) / KNOT)


def _gate(d, age, U, reach, hull, beam):
    return front(age, U, hull, beam) * edge(d, reach) * speed_on(U)


def band_distance(d, age, wob=0.0):
    """|d| as the bands see it: the edge wanders by ``wob`` metres (the shader's noise; 0 in the middle of its
    range), grown in over WOBBLE[1] s."""
    return np.maximum(np.abs(d) + np.asarray(wob, float) * np.clip(np.maximum(age, 0.0) / WOBBLE[1], 0.0, 1.0), 0.0)


def _band(d, age, U, hull, wob, beam, share):
    w = half_width(age, U, hull, beam)
    return 1.0 - smoothstep(share[0] * w, share[1] * w, band_distance(d, age, wob))


def foam(d, age, U, hull: Hull, wob=0.0, beam=None, reach: float = REACH):
    """White foam (0 … 1): the band of the turbulent wake, fading in tens of seconds."""
    xe = np.asarray(U, float) * np.maximum(age, 0.0)
    near = FOAM_NEAR[0] + (1.0 - FOAM_NEAR[0]) * smoothstep(0.0, FOAM_NEAR[1] * hull.hb, xe)
    return _band(d, age, U, hull, wob, beam, FOAM_BAND) * thin(U, hull, beam) * near * np.exp(-np.maximum(age, 0.0) / foam_tau(U, hull)) \
        * _gate(d, age, U, reach, hull, beam)


def foam_late(age, U, hull: Hull):
    """How much the lace's threshold has risen (the foam breaks into patches with age)."""
    return np.clip(np.maximum(age, 0.0) / (FOAM_LATE[0] * foam_tau(U, hull)), 0.0, 1.0) * FOAM_LATE[1]


def bubbles(d, age, U, hull: Hull, wob=0.0, beam=None, reach: float = REACH):
    """The lighter turquoise (0 … 1): fine bubbles under the surface, strongest in the middle of the trail."""
    life = BUB_NEAR[0] * _fades(age, BUB_NEAR[1], hull) + BUB_FAR[0] * _fades(age, BUB_FAR[1], hull)
    return _band(d, age, U, hull, wob, beam, BUB_BAND) * thin(U, hull, beam) * life \
        * _gate(d, age, U, reach, hull, beam)


def slick(d, age, U, hull: Hull, wob=0.0, beam=None, reach: float = REACH):
    """The calm lane (0 … 1): short waves damped, for minutes; nothing after LIFE[1] x Trail."""
    k = max(hull.trail, 1e-6)
    end = 1.0 - smoothstep(LIFE[0] * k, LIFE[1] * k, age)
    return SLICK_FULL * _band(d, age, U, hull, wob, beam, SLICK_BAND) * _fades(age, SLICK_TAU, hull) * end \
        * _gate(d, age, U, reach, hull, beam)


def arms(d, xs, age, U, hull: Hull, beam=None, reach: float = REACH):
    """The thin foam arms of the V (0 … ARM_FOAM), ``xs`` metres behind the trail point along the way."""
    xp = np.maximum(xs, 0.0)
    ta = np.tan(wake_angle(hull.froude(U)))
    arm_d = np.abs(np.abs(d) - (_beam(hull, beam) + xp * ta))
    core = 1.0 - smoothstep(0.0, ARM_WIDTH[0] + ARM_WIDTH[1] * xp, arm_d)
    return ARM_FOAM * core * thin(U, hull, beam) * np.exp(-np.maximum(age, 0.0) / (0.7 * foam_tau(U, hull))) \
        * _gate(d, age, U, reach, hull, beam) \
        * np.where(np.asarray(xs) > 0.0, 1.0, 0.0)


def narrow(U, hull: Hull):
    """0: Kelvin's pattern … 1: a fast boat's narrow V."""
    return smoothstep(FAST[0], FAST[1], hull.froude(U))


def outer(d, xs, lead, age, U, hull: Hull, bend=0.0):
    """How much of the water a fast boat's outer bands cover (0 … 1): white from where her spray lands, torn after some lengths,
    drifting apart. ``bend``: how much longer the way is there than hers (outside of a bend > 0)."""
    x = np.maximum(np.asarray(xs, float) + lead - LAND * hull.length, 0.0)
    old = np.maximum(age, 0.0)
    b, tp = hull.hb, np.tan(wake_angle(hull.froude(U)))
    mid = b * (BAND[0] + BAND[1] * (1.0 - np.exp(-x / (BAND[2] * b)))) + BAND[3] * tp * x
    more = np.clip(1.0 + BEND * np.asarray(bend, float), 0.5, 1.8)
    wide = (b * (BAND_WIDE[0] + BAND_WIDE[1] * (1.0 - np.exp(-x / (BAND_WIDE[2] * b)))) + BAND_WIDE[3] * tp * x) * more
    q = np.minimum(np.abs(np.abs(d) - mid) / wide, 9.0)
    life = BAND_FADE[1] * np.exp(-x / (BAND_FADE[0] * hull.length)) \
        + BAND_FADE[2] * np.exp(-old / (2.0 * BAND_FADE[3] * foam_tau(U, hull)))
    return np.exp(-q * q) * life * np.exp(-old / (2.0 * BAND_FADE[3] * foam_tau(U, hull))) * np.clip(x / (0.5 * b), 0.0, 1.0) \
        * np.minimum(more, 1.2) * narrow(U, hull)


def middle(d, xs, hull: Hull):
    """The share of the trail's white a fast boat's propellers have for themselves (0 … 1)."""
    more = MID_WIDER * np.maximum(xs, 0.0)
    gap = np.exp(-np.minimum((np.asarray(d, float) / (MID_FORK[0] * hull.hb + more)) ** 2, 60.0))
    gap = gap * MID_FORK[1] * smoothstep(MID_FORK[2] * hull.hb, MID_FORK[3] * hull.hb, xs)
    return (1.0 - smoothstep(MID[0] * hull.hb + more, MID[1] * hull.hb + more, np.abs(d))) * (1.0 - gap) \
        * (MID_FADE[1] + (1.0 - MID_FADE[1]) * np.exp(-np.maximum(xs, 0.0) / (MID_FADE[0] * hull.length)))


def rows(d, xs, lead, U, hull: Hull):
    """Where the first of a ship's bow waves break (0 … 1): along the rim of their wedge, from the bow on."""
    x = np.maximum(np.asarray(xs, float) + lead, 1e-3)
    q, L = np.abs(d) / (x * math.tan(KELVIN)), hull.length
    return smoothstep(ROWS[0] - 0.14, ROWS[0], q) * (1.0 - smoothstep(ROWS[1], ROWS[1] + 0.05, q)) * np.exp(-x / (ROWS[2] * L)) \
        * smoothstep(0.02 * L, 0.12 * L, x) * (1.0 - smoothstep(0.8 * ROWS[3] * L, 2.0 * ROWS[3] * L, x)) \
        * smoothstep(*ROWS_FROM, hull.froude(U)) * (1.0 - narrow(U, hull))


def threads(d, xs, lead, U, hull: Hull):
    """Where a slow ship's thin threads of foam lie (0 … 1): from the bow along her side, a little further out the further
    aft, to a length behind her."""
    xb, L = np.asarray(xs, float) + lead, hull.length
    x = np.maximum(xb, 0.0)
    fore = 1.0 - np.clip(x / (HULL_FORE * L), 0.0, 1.0)
    off = np.abs(d) - hull.hb * (1.0 - fore * fore)
    wide = hull.hb * (THREAD[0] + THREAD[1] * (1.0 - np.exp(-x / (THREAD[2] * L))))
    return smoothstep(-0.3 * wide, 0.1 * wide, off) * (1.0 - smoothstep(0.35 * wide, 1.6 * wide, off)) \
        * (1.0 - smoothstep(0.9 * L, (1.0 + THREAD_FADE[0]) * L, x)) * THREAD_FADE[1] * (x > 0.0) \
        * smoothstep(*THREAD_FROM, hull.froude(U)) * (1.0 - narrow(U, hull))


def wave_high(U, hull: Hull):
    """How high her waves are, crest to trough, 1 m to the side of her way (m); it falls with the cube root of that distance.
    The lower of the measured heights beside boats and beside ships (the ships' formula runs away at a boat's speeds)."""
    U = np.maximum(np.asarray(U, float), 0.05)
    a, b, c, d = HIGH_BOAT
    boat = a * U ** b * hull.length ** c * (DRAUGHT * hull.hb) ** d
    fr0, lo, hi = HIGH_SHIP
    blunt = lo + (hi - lo) * float(smoothstep(*BLUNT, hull.length))
    ship = blunt * np.maximum(hull.froude(U) - fr0, 0.0) ** 2 * hull.length ** (1.0 / 3.0) / G
    near = NEAR[0] + (NEAR[1] - NEAR[0]) * smoothstep(*NEAR_FR, hull.froude(U))
    return np.minimum(U * U * np.maximum(ship, HIGH_LEAST), boat) * (near + (NEAR[2] - near) * narrow(U, hull))


def kelvin_now(knots_now):
    """The strength at emission, or now for water still attached to the hull."""
    return smoothstep(KELVIN_NOW[0], KELVIN_NOW[1], knots_now)


def trains(xb, U, hull: Hull) -> list:
    """Where her waves start: [(m behind it, share of the height)] of her bow's train and – a slow vessel – her stern's."""
    n = narrow(U, hull)
    return [(np.asarray(xb, float) - n * FAST_FROM * hull.length, np.ones(np.shape(n))),
            (np.asarray(xb, float) - STERN[0] * hull.length, STERN[1] * (1.0 - n))]


def kelvin(xb, y, U, hull: Hull):
    """Height (m) of the vessel's waves ``xb`` m behind her leading end along the way and ``y`` off it: Kelvin's pattern;
    above Froude number FAST[0] the transverse waves fade and the divergent ones give way to the straight ridges of the
    narrow V (``ridge``)."""
    xb, y, U = np.broadcast_arrays(xb, y, U)
    out = np.zeros(xb.shape)
    # The discriminant of the two Kelvin roots is negative outside this wedge.
    # The second source lies further aft. Neither train can reach those points.
    use = (xb > np.sqrt(8.) * np.abs(y)) & (U > .05)
    if not use.any():
        return out
    xb, y, U = xb[use], y[use], U[use]
    z = 0.
    for k, (at, share) in enumerate(trains(xb, U, hull)):
        if k and not np.any(share):
            break
        size, one, two, _tt, _td = kelvin_parts(at, y, U, hull)
        more = ridge(at, y, U, hull)[0] if k == 0 else 0.0
        z = z + share * size * (one + two + more)
    out[use] = z
    return out


def ridge(xb, y, U, hull: Hull):
    """The waves of a fast boat's V, ``xb`` m behind the start of her bow's train: (share of ``kelvin_parts``' size, with its
    crest; tan of the angle between her way and the way they run). Plain waves with straight crests at ``RIDGE`` x the V's
    angle, so long that they keep up with her (k = g / U^2 (1 + tan^2)): the first and the ones next to it."""
    xp, y, U = np.maximum(np.asarray(xb, float), 1e-6), np.abs(np.asarray(y, float)), np.asarray(U, float)
    n, tp = narrow(U, hull), np.tan(wake_angle(hull.froude(U)))
    tv, k0 = 1.0 / (RIDGE * tp), G / np.maximum(U * U, 1e-4)
    lam = 2.0 * math.pi / (k0 * (1.0 + tv * tv))
    mid = np.maximum(RIDGE * tp * xp - 0.5 * lam, tp * xp)
    wide = np.minimum(np.where(y < mid, *FAST_SIGMA) * tp * xp, np.where(y < mid, *RIDGE_WIDE) * lam)
    z = np.minimum(np.abs(y - mid) / wide, 9.0)
    p = k0 * np.sqrt(1.0 + tv * tv) * (xp - y * tv)
    return FAST_GAIN * np.exp(-z * z) * n * crest(p, SHARP[0] + (SHARP[1] - SHARP[0]) * n), tv


def bow(xb, d, U, hull: Hull):
    """(height (m), its shape 0 … 1) of the wave a ship's bow throws up: it rises along her fore body and leaves her side
    slowly, one on each side; none before a fast boat (``wake_fast``)."""
    xb, U = np.asarray(xb, float), np.asarray(U, float)
    x, a = np.maximum(xb, 0.0), BOW[1] * hull.length
    fore = 1.0 - np.minimum(x / (HULL_FORE * hull.length), 1.0)
    q = np.minimum(np.abs(np.abs(np.asarray(d, float)) - hull.hb * (1.0 - fore * fore) - BOW[3] * x) / (BOW[2] * hull.hb), 5.0)
    shape = x / a * np.exp(1.0 - x / a - q * q)
    return BOW[0] * (0.4 + 0.6 * smoothstep(*BLUNT, hull.length)) * U * U / (2.0 * G) * (1.0 - narrow(U, hull)) * shape, shape


def crest(phase, sharp):
    """A wave with its crests a little narrower than its troughs."""
    return np.cos(phase) + sharp * np.cos(2.0 * phase)


def kelvin_parts(xb, y, U, hull: Hull):
    """One of her ``trains`` taken apart (task 0840c: what floats has to know which way each kind of wave runs), ``xb`` m
    behind its start: (size (m), the transverse waves, the divergent ones (shares of it, with their crests), tan of the
    angle between her way and the way each kind runs). A wave of either kind has k = g / U^2 (1 + tan^2)."""
    xb, y, U = np.asarray(xb, float), np.abs(np.asarray(y, float)), np.asarray(U, float)
    kn = U / KNOT
    k0 = G / np.maximum(U * U, 1e-4)
    xp = np.maximum(xb, 1e-6)
    ta = y / xp
    n = narrow(U, hull)
    inside = smoothstep(0.0, VW.KELVIN_EDGE + RIM * n, 1.0 - 8.0 * ta * ta)
    tt, td = VW.kelvin_roots(ta)
    pt = k0 * np.sqrt(1.0 + tt * tt) * (xp - y * tt)
    pd = k0 * np.sqrt(1.0 + td * td) * (xp - y * td)
    tp = np.tan(wake_angle(hull.froude(U)))              # (the V's own waves: ``ridge``)
    size = 0.5 * wave_high(U, hull) * (hull.hb + tp * xp) ** (-1.0 / 3.0) * smoothstep(0.0, ONSET * hull.length, xb) \
        * np.exp(-xp / (WAVE_FADE[0] + WAVE_FADE[1] * kn))
    wt = (1.0 - DIVERGENT) * (1.0 - (1.0 - FAST_TRANSVERSE) * n)
    wd = DIVERGENT * smoothstep(VW.DIVERGENT_FROM[0], VW.DIVERGENT_FROM[1], ta * math.sqrt(8.0)) * (1.0 - n)
    sharp = SHARP[0] + (SHARP[1] - SHARP[0]) * n
    return size * inside, wt * crest(pt, sharp), wd * crest(pd, sharp), tt, td


def churn(d, xs, load, hull: Hull):
    """The propellers' boiling water (0 … 1) ``xs`` m behind the stern along the way, ``d`` off it; ``load`` 0 … 1
    (the propellers' load sailing ahead). Two streams run into one a few beams aft."""
    d, xs = np.asarray(d, float), np.asarray(xs, float)
    load = np.clip(load, 0.0, 1.0)
    whole = 2.0 * hull.hb
    out = np.zeros(np.broadcast(d, xs).shape)
    for (fore, port, dia) in hull.props:
        xp = xs + fore                             # metres behind the propeller
        xq = np.maximum(xp, 0.0)
        merge = 1.0 - smoothstep(CHURN_MERGE[0] * whole, CHURN_MERGE[1] * whole, xq)
        q = np.abs(d - port * merge)
        w = CHURN_WIDTH[0] * dia + CHURN_WIDTH[1] * xq
        rise = smoothstep(0.0, CHURN_RISE * dia, xp)
        along = np.exp(-xq / ((CHURN_LEN[0] + CHURN_LEN[1] * load) * whole))
        out = np.maximum(out, rise * along * (1.0 - smoothstep(0.45 * w, w, q)))
    return load * out * np.where(xs > 0.0, 1.0, 0.0)


def fast_arms(U, hull: Hull):
    """How much whiter the V's two foam arms are behind a very fast boat (1 … 1 + FAST_ARMS)."""
    return 1.0 + FAST_ARMS * smoothstep(FAST_WHITE[0], FAST_WHITE[1], hull.froude(U))


def planing(U, hull: Hull):
    return smoothstep(PLANE[0], PLANE[1], hull.froude(U))


def trough(d, xs, U, hull: Hull):
    """Height (m, <= 0 in the hollow, > 0 in the rooster tail) of the water behind a planing boat's transom, and the
    white of the rooster tail (0 … 1): (height, white)."""
    d, xs, U = np.abs(np.asarray(d, float)), np.asarray(xs, float), np.asarray(U, float)
    long = (TROUGH_LEN[0] + TROUGH_LEN[1] * hull.froude(U)) * hull.hb
    xp = np.maximum(xs, 0.0)
    f = np.clip(xp / long, 0.0, 1.0)
    wt = hull.hb * (1.0 - TROUGH_TAPER * f)
    hollow = -TROUGH_DEPTH * hull.hb * (1.0 - f) * (1.0 - smoothstep(0.55 * wt, 1.05 * wt, d))
    zr = np.minimum(np.abs(xp - ROOSTER[1] * long) / (ROOSTER[2] * long), 1e3)
    zd = np.minimum(d / (ROOSTER[3] * hull.hb), 1e3)
    tail = np.exp(-zr * zr - zd * zd)
    on = np.where(xs > 0.0, 1.0, 0.0) * planing(U, hull)
    return (hollow + ROOSTER[0] * hull.hb * tail) * on, tail * on


def goes_ahead(lead, hull: Hull):
    """1 where she went bow first, 0 sideways and astern: churn, trough and rooster tail are for sailing ahead."""
    return np.clip(2.0 * np.asarray(lead, float) / hull.length - 1.0, 0.0, 1.0)


FIELDS = ("foam", "late", "bubbles", "slick", "arms", "outer", "rows", "threads", "kelvin", "bow", "churn", "trough", "rooster")


def propagation(age, xs, speed, variable):
    """Travel of a crest from the local passage. Only a source at the hull uses today's speed."""
    if not variable:
        return xs, 1.
    # The map ahead can already contain the *later*, slower passage.
    # Until the stern passes, measure from the live bow. Back-extrapolating
    # a future speed creates a false crest out in front before the stop.
    share = smoothstep(0., release.DETACH, age)
    return xs + share * (age*speed - xs), 1. - smoothstep(*release.OLD, age)


def of_reading(r: Reading, t: float, way: float, knots_now: float, hull: Hull, load=0.0, wob=0.0,
               reach: float = REACH, variable=False, groups=False) -> dict:
    """Every field from one layer's numbers at time ``t``, the way sailed and the speed being ``way`` and ``knots_now``."""
    age, xs = t - r.T, way - r.s
    near, fore, sail = edge(r.d, reach), np.where(age > 0.0, 1.0, 0.0), goes_ahead(r.lead, hull)
    travel, life = propagation(age, xs, r.U, variable)
    strength = kelvin_now(r.U / KNOT if variable else knots_now)
    live = knots_now * KNOT if variable else r.U
    high, white = trough(r.d, xs, live, hull)
    tail = smoothstep(0., 1.6*hull.hb, xs) if variable else 1.
    return {"age": age, "xs": xs,
            "foam": tail * foam(r.d, age, r.U, hull, wob, r.beam, reach), "late": foam_late(age, r.U, hull),
            "bubbles": tail * bubbles(r.d, age, r.U, hull, wob, r.beam, reach),
            "slick": slick(r.d, age, r.U, hull, wob, r.beam, reach),
            "arms": arms(r.d, xs, age, r.U, hull, r.beam, reach) * fast_arms(r.U, hull),
            "outer": outer(r.d, xs, r.lead, age, r.U, hull, r.bend) * near * sail,
            "rows": rows(r.d, xs, r.lead, r.U, hull) * near * sail * kelvin_now(knots_now),
            "threads": threads(r.d, xs, r.lead, r.U, hull) * near * sail * kelvin_now(knots_now),
            "kelvin": 0. if groups else kelvin(travel + r.lead, r.d, r.U, hull) * near * strength * life,
            "bow": bow(xs + r.lead, r.d, live, hull)[0] * near * sail * kelvin_now(knots_now),
            "churn": churn(r.d, xs, load, hull) * near * fore * sail * speed_on(r.U),
            "trough": high * near * sail, "rooster": white * near * sail}


def _patch(r, t, way, kn, h, load, wob, reach, variable, groups):
    """Cull clear water before doing the expensive trigonometry and foam bands.
    Keep the passage numbers and the lace threshold even where the water is clear.
    The bell-shaped outer bands and bow are below exp(-25) beyond these margins.
    """
    if r.d.size < 512 or np.ndim(t) or np.ndim(load) or h.props:
        return of_reading(r, t, way, kn, h, load, wob, reach, variable, groups)
    age, xs, b = t - r.T, way - r.s, h.hb
    d = np.abs(r.d)
    xb = np.maximum(xs+r.lead, 0.)
    xp = np.maximum(xs, 0.)
    tp = np.tan(wake_angle(h.froude(r.U)))
    fan = np.maximum(r.beam+ARM_WIDTH[0]+(tp+ARM_WIDTH[1])*xp, 3.2*b+BOW[3]*xb)
    fan = np.maximum(fan, 1.8*half_width(age, r.U, h, r.beam) + np.abs(wob))
    # A bent outside band grows to 1.8 times its normal width.
    fan = np.maximum(fan, (1.7 + 5*.75*1.8)*b + (.85 + 5*.12*1.8)*tp*xb)
    wave = (age*r.U + r.lead if variable else xb) * np.tan(KELVIN)
    active = (d < reach) & (((xb > 0.) & (d < fan)) | (d < wave))
    if active.sum() > .7 * d.size:
        return of_reading(r, t, way, kn, h, load, wob, reach, variable, groups)
    out = {k: np.zeros(d.shape) for k in FIELDS}
    out.update(age=age, xs=xs, late=foam_late(age, r.U, h))
    if active.any():
        def pick(v):
            return np.broadcast_to(v, d.shape)[active] if np.ndim(v) else v
        small = Reading(*(pick(v) for v in r))
        part = of_reading(small, t, way, kn, h, load, pick(wob), reach, variable, groups)
        for k in FIELDS:
            out[k][active] = part[k]
    return out


def fields(p: Passages, x, y, t: float, hull: Hull, load=0.0, wob=0.0, water: bool = False) -> dict:
    """Every field at places in the scene (``water``: in the water's frame) at time ``t``. Two passages over one place: the
    larger of the two for foam, bubbles, calm lane and arms; waves, churn and trough of the last one her leading end has
    reached."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if not water:
        ox, oy = p.shift_at(t)
        x, y = x + ox, y + oy
    if p.kind == STILL or np.all(np.asarray(t) > p.last_motion + max(LIFE[1]*hull.trail, release.OLD[1], 12*BUB_FAR[1]*hull.trail)):
        return {k: np.zeros(np.broadcast(x, y, t).shape) for k in (*FIELDS, "age", "xs")}
    if p.straight is not None:
        p = p.straight
    way, kn = p.way_at(t), p.knots_at(t)
    end = p.last_motion + release.OLD[1]
    strength = 1. - smoothstep(end-5., end, t) if np.isfinite(end) else 1.
    mix = p.released(t)
    detached = bool(np.all(mix == 1.))
    strength = strength * (1. - mix)
    extra = mix * release.height(p.groups, x, y, t, hull.hb) if np.any(mix) else 0.
    r = p.read(x, y)
    a = _patch(r, t, way, kn, hull, load, wob, p.reach, p.variable, detached)
    if len(p.layers) == 1:
        a["kelvin"] = a["kelvin"] * strength + extra
        return a
    r1 = p.read(x, y, "first")
    b = _patch(r1, t, way, kn, hull, load, wob, p.reach, p.variable, detached)
    older = b["foam"] > a["foam"]
    late = np.where(older, b["late"], a["late"])
    there = (a["xs"] + r.lead > 0.0) & (np.abs(r.d) < p.reach)
    out = {k: np.maximum(a[k], b[k]) for k in ("foam", "bubbles", "slick", "arms", "outer", "rows", "threads")}
    out.update({k: np.where(there, a[k], b[k]) for k in ("age", "xs", "kelvin", "bow", "churn", "trough", "rooster")})
    if p.variable:
        # A return over the old lane cannot erase the earlier travelling waves.
        out["kelvin"] = (a["kelvin"] + b["kelvin"]) * strength + extra
    out["late"] = late
    return out
