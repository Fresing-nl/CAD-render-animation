"""The wet ground of a beach (task 0842c): what the last waves left. No Blender.

The water's edge goes up and down the beach as ``core/surf.drawn`` says: level = set-up + half the swash x (beat x gust +
tongue). So at a place it is known in closed form how long ago the water left it, and nothing has to be kept from one frame
to the next: any frame of a film can be worked out alone.

* ``values`` – per point of the ground four numbers that change only with the maps or the ground (``ATTR`` on the terrain's
  tiles): how high it lies over the set-up in **half swashes** (−1 … 1 = the reach of an even wave), the cosine and the
  sine of the swash's phase there, and 1 + how wet it is for another reason (a pond, the tide); 0 = no shore here, 0 … 1 at the
  rim of the maps, where the open sea takes over.
* ``wet`` – from those four and the time: ``damp`` (dark, 0 … 1) and ``film`` (the water still standing on it, which
  mirrors the sky, 0 … 1). Written once for NumPy (the tests) and for shader nodes (``blender/shore_sand.py``).
* ``KINDS`` – how each kind of ground takes it: sand goes dark and shines until the film has sunk in; gravel lets the water
  through at once, its stones stay dark and dry from their tops; rock keeps a film and pools in its hollows.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import surf as U

VERSION = 3              # raise it when the shader has to be made again
ATTR = "fr_sw"           # on the terrain's tiles: ``values``
HIGH = 6.0               # half swashes: further from the set-up nothing changes any more
REACH = 1.15             # half swashes: the ground is dark up to about here (an even wave reaches 1, a strong one 1.65) …
DRIES = 0.55             # … and dry this much higher
FULL = -0.35             # below this the ground never drains between two waves: it keeps a film
SOAKED = 0.55            # … of this strength
TURNS = 0.5              # rad: the swash turns at most this long before or after its crest


@dataclass(frozen=True)
class Kind:
    """``dark``: the colour x this where damp. ``drain``: s, the film is down to a third after this. ``film``: its
    strength right behind the water. ``flat``: how much of the ground's relief the film fills. ``rough``: how matt the damp
    ground is. ``glint``: how much it shines without a film. ``tops``: high spots (tops of stones) dry this many half
    swashes earlier. ``pools``: water stays in the hollows, 0 … 1."""
    dark: tuple
    drain: float
    film: float
    flat: float
    rough: float
    glint: float
    tops: float
    pools: float


KINDS = {
    "sand": Kind((0.50, 0.46, 0.42), 2.6, 1.0, 0.92, 0.45, 0.10, 0.15, 0.0),
    "gravel": Kind((0.34, 0.34, 0.35), 0.5, 0.60, 0.15, 0.28, 0.35, 0.9, 0.0),
    "rock": Kind((0.32, 0.32, 0.33), 5.0, 0.45, 0.20, 0.22, 0.20, 0.7, 0.9),
    "mud": Kind((0.62, 0.60, 0.58), 14.0, 1.0, 0.75, 0.25, 0.5, 0.3, 0.6),
    "grass": Kind((0.60, 0.62, 0.58), 1.0, 0.35, 0.1, 0.4, 0.25, 0.4, 0.0),
    "snow": Kind((0.72, 0.78, 0.84), 2.0, 0.5, 0.5, 0.35, 0.2, 0.2, 0.0),
    "asphalt": Kind((0.50, 0.50, 0.51), 9.0, 0.9, 0.7, 0.25, 0.4, 0.3, 0.4),
    "concrete": Kind((0.52, 0.51, 0.50), 7.0, 0.85, 0.7, 0.3, 0.3, 0.3, 0.3),
}


def of(kind: str) -> Kind:
    return KINDS.get(kind, KINDS["sand"])


def values(atlas: U.Atlas, x, y, high, other=0.0) -> np.ndarray:
    """[…, 4] float32 (``ATTR``) at the points (x, y) lying ``high`` m above the still level; ``other`` = how wet the ground is
    there without the sea's waves, 0 … 1."""
    x, y, high = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(high, float))
    a = U.Arrays(atlas)
    setup, half, c, s = a.tile(atlas.groups + 2, x, y)
    fade = np.clip(a.tile(atlas.groups, x, y)[0], 0.0, 1.0)
    there = half > 0.004                                  # (0 where the maps know no swash)
    b = np.clip((high - setup) / np.maximum(half, 0.004), -HIGH, HIGH)
    n = np.maximum(np.hypot(c, s), 1e-6)
    out = np.stack([b, c / n, s / n, fade * (1.0 + np.clip(other, 0.0, 1.0))], -1)
    return np.where(there[..., None], out, 0.0).astype(np.float32)


def wet(F, v, x, y, t, omega: float, drain=2.6, tops=0.0, order=0.5) -> tuple:
    """(damp, film, since) at the time ``t``: 0 … 1, 0 … 1, and the seconds since the water was here. ``v`` = the four of
    ``values``; ``order`` = how high the spot stands in the ground's own relief, 0 … 1 (``tops``: ``Kind``).

    No two waves run up alike (``surf.gusts``), so the film asks how far the **last** wave came, at the moment it stood
    highest, and the one before it – never how strong the waves are now: then the shine crept up the beach ahead of the
    water (the clip's review, 28 Dec 2026)."""
    b, c, s, _on = v
    turn = 2.0 * math.pi
    # the last crest at the top of the beach: ``past`` s ago (a little under 0: it is almost there)
    past = (F.mod(omega * t - F.atan2(s, c) + 0.5 * math.pi + TURNS, turn) - TURNS) * (1.0 / omega)
    ago = F.most(past, 0.0)
    gust, tongue = U.gusts(F, x, y, t)
    level = F.cos(omega * past) * gust + tongue           # the water's edge now, as ``surf.drawn`` has it
    under = F.smooth(level - b, 0.0, 0.02)                # 1 = the water is here
    g1, t1 = U.gusts(F, x, y, t - ago)

    def angle(u):                                         # how long after the crest the water stays, as an angle
        u = F.most(F.least(u, 1.0), -1.0)
        return F.atan2(F.sqrt(F.most(1.0 - u * u, 0.0)), u)
    # when it left: the swash's strength at that moment, not at the crest
    d = F.least(F.most(angle((b - t1) / g1) * (1.0 / omega), 0.4), ago)
    g2, t2 = U.gusts(F, x, y, t - ago + d)
    since = F.most(past - angle((b - t2) / g2) * (1.0 / omega), 0.0)
    # how high it came: while the swash grew or fell it stood highest a moment after or before the crest
    rise = ((g2 + t2) - (g1 + t1)) / F.most(d, 0.05)
    most = TURNS / omega
    off = F.most(F.least(F.least(rise / (g1 * (omega * omega)), most), ago), -1.0 * most)
    top = F.cos(omega * F.least(past, 0.0)) * g1 + t1 + rise * off - g1 * (0.5 * omega * omega) * off * off
    # the wave before
    g0, t0 = U.gusts(F, x, y, t - past - turn / omega)
    before = past + (turn - angle((b - t0) / g0)) * (1.0 / omega)
    lift = (order - 0.5) * tops
    # fine edges: the film breaks up where the wave turned (never above it), the damp ground dries in patches
    fray = F.noise(x, y, 0.0, 3.0, 0.9, 3.0)
    ragged = (F.most(F.least(fray, 1.0), -1.0) + 1.0) * 0.03

    def reach(high):
        return F.smooth(high - b - ragged, 0.0, 0.06)
    film = F.most(F.exp(-1.0 * since / drain) * reach(top), F.exp(-1.0 * before / drain) * reach(g0 + t0))
    low = 1.0 - F.smooth(b + fray * 0.12, FULL - 0.5, FULL)
    film = F.most(F.most(film, under), low * SOAKED)
    old = b + lift + fray * 0.16 + F.noise(x, y, 0.0, 11.0, 0.13, 2.0) * 0.22        # where the strong waves of before came
    damp = 1.0 - F.smooth(old, REACH, REACH + DRIES)
    came = F.smooth(top - b, 0.0, 0.001)
    return F.most(damp, film), film, (before + (since - before) * came) * (1.0 - F.smooth(level - b, -0.0005, 0.0005))
