"""Tyres that squash (task 0847e, studies 0300 E and 0598 V9) – no Blender.

A tyre that carries something stands on a **flat** and its walls **bulge** beside it. Three things, all plain sums:

* how far a tyre is pressed in standing still (``Body.sink`` of ``core/vehicle_ride.py``: the weight on it over its own stiffness) and, per
  picture, where the ground lies against its hub (``contact``): the ride already lifts and lowers every hub by what its tyre gives, so the
  tyre is only drawn as deep as its hub really stands – it can neither float nor sink in;
* the shape (``shaped``): a point of the tyre is drawn towards the hub along its own spoke, just as far as the ground makes the spoke shorter.
  What lies on the tread lies flat on the ground then, whatever the wheel's turn; the rim stays round; the walls go outwards by how much
  shorter they became. ``blender/vehicle_tyres.py`` has the same sums as nodes; the tests hold the two together;
* what a wheel looks like (``look``): how far in the rim reaches, one tyre or twins, how wide – from the shapes alone.

Lengths in metres. ``reach`` = from the hub to the ground, square to the ground; ``normal`` = the ground's, in the world.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

ROUND, HARD, NORMAL, SOFT = "ROUND", "HARD", "NORMAL", "SOFT"
TITLES = {ROUND: "Round", HARD: "Hard", NORMAL: "Normal", SOFT: "Soft"}
STIFF = {HARD: 1.6, NORMAL: 1.0, SOFT: 0.55}      # a tyre's stiffness, times a usual one's
SHARE = {HARD: 0.15, NORMAL: 0.28, SOFT: 0.42}    # standing still it gives at most this share of its wall
DEEPEST = 0.62                    # … and in the worst bump this: the rim never touches the ground
SOFTLY = 0.35                     # below the tread it gives way over this much more depth: grooves get shallow, never closed
BULGE = 0.6                       # a wall goes out by this share of what it got shorter
WIDE = 1.5                        # the bulge reaches this much further round than the flat
RIM = 0.68                        # a wheel of one piece: the rim's radius, share of the tyre's
TREAD = 0.9                       # a part that reaches this share of the radius belongs to the tyre
GAP = 0.4                         # twin tyres: each fills at most this share of the gap between them


def pressure_of(spec: dict) -> str:
    """The tyre pressure in a vehicle's text (``ride.tyres``); ``ROUND`` = the tyres stay as they are drawn."""
    r = spec.get("ride")
    said = r.get("tyres") if isinstance(r, dict) else None
    return said if isinstance(said, str) and said in STIFF else ROUND


# ----------------------------------------------------------------------------------------------- what a wheel looks like

@dataclass(frozen=True)
class Look:
    """One wheel's tyre in its own round: ``rim`` = where the wall begins, ``mid`` ± ``apart`` = the middles of its tyre(s) along the axle
    from the hub, ``half`` = half a tyre's width, ``tyre`` = which of the parts are drawn as tyre."""
    r: float
    rim: float
    mid: float
    apart: float
    half: float
    tyre: tuple

    @property
    def wall(self) -> float:
        return self.r - self.rim

    @property
    def gap(self) -> float:
        """Between twin tyres (m); a single one has all the room it wants."""
        return 2.0 * (self.apart - self.half) if self.apart > 0.0 else math.inf


def round_of(P: np.ndarray, hub, axle) -> tuple:
    """(along the axle, from the axle) of points (n, 3)."""
    d = np.asarray(P, float) - np.asarray(hub, float)
    a = d @ np.asarray(axle, float)
    return a, np.linalg.norm(d - a[:, None] * np.asarray(axle, float), axis=1)


def look(rounds: list, r: float) -> Look | None:
    """``rounds`` = per part of a wheel (its ``round_of`` twice, its triangles); None = nothing of it reaches the tyre's radius."""
    tyre = [i for i, (_a, q, _t) in enumerate(rounds) if len(q) and q.max() > TREAD * r]
    if not tyre:
        return None
    inner = min(float(rounds[i][1].min()) for i in tyre)
    rim = min(inner, 0.88 * r) if inner > 0.45 * r else RIM * r         # (a wheel of one piece has points down to its hub)
    # what the tyre's outer half covers along the axle: one stretch, or two with a gap = twins
    from_to = [np.stack([a[t].min(1), a[t].max(1)], -1)[(q[t] > (rim + r) / 2).all(1)] for a, q, t in (rounds[i] for i in tyre)]
    cover = np.concatenate(from_to)
    if not len(cover):
        a = np.concatenate([rounds[i][0] for i in tyre])
        cover = np.array([[a.min(), a.max()]])
    cover = cover[np.argsort(cover[:, 0])]
    so_far = np.maximum.accumulate(cover[:, 1])
    lo, hi = float(cover[0, 0]), float(so_far[-1])
    gaps = cover[1:, 0] - so_far[:-1]
    i = int(np.argmax(gaps)) if len(gaps) else 0
    if len(gaps) and gaps[i] > 0.01 * r:
        one, two = (lo, float(so_far[i])), (float(cover[i + 1, 0]), hi)
        w1, w2 = one[1] - one[0], two[1] - two[0]
        if min(w1, w2) > 0.2 * r and abs(w1 - w2) < 0.15 * max(w1, w2):
            c1, c2 = sum(one) / 2, sum(two) / 2
            return Look(r, rim, (c1 + c2) / 2, (c2 - c1) / 2, (w1 + w2) / 4, tuple(tyre))
    return Look(r, rim, (lo + hi) / 2, 0.0, max((hi - lo) / 2, 1e-4), tuple(tyre))


def bulge_of(lk: Look, deepest: float) -> float:
    """The share the walls go out: less where twin tyres would touch."""
    return min(BULGE, GAP * lk.gap / max(deepest, 1e-6)) if lk.apart > 0.0 else BULGE


# --------------------------------------------------------------------------------------------- how deep, which way

def still(sink: float, walls, pressure: str) -> float:
    """How far (m) a vehicle's tyres give standing still: one number for all, so it stands level as before."""
    return max(min([sink, *(SHARE[pressure] * w for w in walls)]), 0.0)


def rolling(r: float, d: float) -> float:
    """The radius a tyre rolls with that is pressed in by ``d``: its flat is as long as the way it takes over it, so on the whole nothing slips."""
    if not 0.0 < d < r:
        return r
    a = math.acos((r - d) / r)
    return (r - d) * math.tan(a) / a


def contact(ground, hub: np.ndarray, gap: np.ndarray, heading, bank, z, r: float, width: float, d: float, wall: float) -> tuple:
    """(reach (n,), normal (n, 3)) of the ground under a wheel at every picture.

    ``hub`` (n, 3) its middle in the world, ``gap`` = how far its round stands above (+) or in (-) the ground straight up, ``bank`` how much it
    leans (up per metre to the left), ``z`` the way's height, ``d`` = how far it is pressed in standing still."""
    from . import vehicle_ground as VG
    x, y = hub[:, 0], hub[:, 1]
    c, s = np.cos(heading), np.sin(heading)
    half = min(max(0.8 * math.sqrt(2.0 * r * max(d, 0.0)), 0.04), 0.4 * r)                                    # of the flat's length
    ahead = [VG.rest(ground, x + k * half * c, y + k * half * s, heading, z, r, width, bank) for k in (1.0, -1.0)]
    along = np.clip((ahead[0] - ahead[1]) / (2.0 * half), -1.2, 1.2)
    w = 0.4 * width
    side = [ground.height(x - k * w * s, y + k * w * c, z) for k in (1.0, -1.0)]
    left = np.clip((side[0] - side[1]) / (2.0 * w), bank - 0.12, bank + 0.12) if w > 0.0 else np.zeros(len(x))
    n = np.stack([-along * c + left * s, -along * s - left * c, np.ones(len(x))], -1)
    n /= np.linalg.norm(n, axis=1)[:, None]
    # (a leaning tyre stands on its edge: its hub is that much further from the ground)
    reach = r + (gap + 0.45 * width * np.abs(left - bank)) * n[:, 2]
    return np.clip(reach, r - DEEPEST * wall, r * 1.05), n


# --------------------------------------------------------------------------------------------------- the shape

def shaped(P: np.ndarray, hub, axle, lk: Look, reach: float, normal, bulge: float = BULGE) -> np.ndarray:
    """The points of a tyre pressed on the ground, all in one place's coordinates: the nodes' sums."""
    P, hub, axle, n = (np.asarray(v, float) for v in (P, hub, axle, normal))
    d = P - hub
    a = d @ axle
    v = d - a[:, None] * axle
    q = np.linalg.norm(v, axis=1)
    e = v / np.maximum(q, 1e-9)[:, None]
    down = -(e @ n)                                                    # the cosine between a point's spoke and straight down
    high = reach + a * float(axle @ n)                                 # the axle's height above the ground beside it
    most = DEEPEST * lk.wall

    def shorter(cosine):
        return np.clip(np.where(cosine > 0.05, lk.r - high / np.maximum(cosine, 0.05), 0.0), 0.0, most)
    by = shorter(down)
    soft = SOFTLY * by
    start = lk.r - by - soft
    new = np.where((q > start) & (by > 0.0), start + (q - start) * SOFTLY / (1.0 + SOFTLY), q)
    wide = shorter(np.cos(np.arccos(np.clip(down, -1.0, 1.0)) / WIDE))
    u = np.clip((q - lk.rim) / lk.wall, 0.0, 1.0)
    off = a - lk.mid
    s = np.clip((off - np.where(off < 0.0, -1.0, 1.0) * lk.apart) / lk.half, -1.0, 1.0)
    a2 = a + bulge * wide * 4.0 * u * (1.0 - u) * s
    return hub + a2[:, None] * axle + e * new[:, None]


def clipped(P: np.ndarray, hub, axle, r: float) -> np.ndarray:
    """A tyre no bigger than ``r``: what the clash check looks at."""
    d = np.asarray(P, float) - hub
    a = d @ axle
    v = d - a[:, None] * axle
    q = np.linalg.norm(v, axis=1)
    return hub + a[:, None] * axle + v * np.minimum(1.0, r / np.maximum(q, 1e-9))[:, None]


def level(P: np.ndarray, tri: np.ndarray, hub, axle, lk: Look, most: int = 60_000) -> int:
    """How often its triangles are halved so that the flat and the bulge show (0 … 3): the walls of a CAD tyre are one strip high."""
    a, q = round_of(P, hub, axle)
    on = tri[(q[tri] > lk.rim + 0.02 * lk.wall).any(1)]
    if not len(on):
        return 0
    v = np.asarray(P, float) - hub - a[:, None] * axle                 # (how long an edge is seen along the axle: length across says nothing)
    edge = max(float(np.linalg.norm(v[on[:, i]] - v[on[:, (i + 1) % 3]], axis=1).max()) for i in range(3))
    n = max(math.ceil(math.log2(max(edge / (0.3 * lk.wall), 1e-6))), 0)
    while n and len(tri) * 4 ** n > most:
        n -= 1
    return min(n, 3)


# ----------------------------------------------------------------------------------------------------- the blur

def backwards_from(r: float, fps: float, spokes: int = 5) -> float:
    """The speed (m/s) from which a rim with ``spokes`` seems to turn backwards: more than half a spoke's step from picture to picture."""
    return math.pi / spokes * r * fps
