"""The surf as it is drawn (task 0842b): what the waves of ``core/shore.py``'s maps look like once they feel the beach.
No Blender.

``shore.Maps.height`` is a sum of sines: right where the water is deep, too smooth where a wave stands up. Here every
wave (the sum of the long rows, read as one height, one phase: ``E`` = sum a K sin, ``C`` = sum a K cos)

1. gets a **sharp crest and a flat trough**, then **leans forward** as the water gets shallower (Abreu et al. 2010's
   wave form with Ruessink et al. 2012's two numbers, both from the Ursell number);
2. **breaks** when it is as high as the depth allows (``GAMMA``): it is no higher than that any more, its front becomes a
   steep step that rolls in, and its top is pushed forward over it;
3. leaves **white water**: the roller on its front (``roller``) and the foam that stays behind and thins out (``trail``);
4. **runs up the beach** as a thin sheet and back (``water_on_the_beach``).

One text of the formulas for both sides: ``drawn(F, …)`` is written with an ``F`` that does the sums – ``Arrays`` (NumPy:
the tests, the reference) or ``blender/shore.Nodes`` (the same as nodes). So the picture and the test never part.

``pack`` puts the maps into one picture of tiles (``Atlas``) that the nodes read. Metres, seconds, radians.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import shore as Q

VERSION = 2              # raise it when the pictures hold something else (part of their file name)
GAMMA = 0.78             # a wave's height is never more than this x the water's depth
LEAN = 0.75              # m the top of a breaking wave is pushed forward per metre of its height
FRONT = 1.5              # a breaking wave's front is this x its height long
FRONT_SHARE = (0.35, 1.5)  # … and between these many radians of the wave
TROUGH = 0.42            # a breaking wave's trough: this share of its amplitude under the middle
STAYS = 3.6              # s: the foam behind a breaker thins out over this time
SHEET = 0.22             # m: the water that runs up the beach is about this thick at most
UNDER = 15.0             # m: how far under the ground the water is drawn at most (task 0879b)
EDGE = 0.25              # m of water: from here the swash's phase is carried up the beach …
EVEN = 8.0               # … evened out over this many metres along the shore
ROUGH = 0.16             # the roller's lumps, x the wave's height
EXTRA = ("water", "way", "edge")      # the tiles after the groups'


class Arrays:
    """``F`` for NumPy arrays."""
    sin, cos, sqrt, exp = np.sin, np.cos, np.sqrt, np.exp
    atan2, least, most, log, tanh = np.arctan2, np.minimum, np.maximum, np.log, np.tanh

    @staticmethod
    def smooth(v, a, b):
        u = np.clip((v - a) / (b - a), 0.0, 1.0)
        return u * u * (3.0 - 2.0 * u)

    @staticmethod
    def mod(v, m):
        return np.mod(v, m)

    @staticmethod
    def noise(_x, _y, _z, _w, _scale, _detail=2.0):
        return 0.0                                  # -1 … 1 in the picture; the reference has none

    def __init__(self, atlas: "Atlas"):
        self.atlas = atlas

    def tile(self, i, x, y):
        a = self.atlas
        return [Q.Maps.read(a, a.tiles[i][..., c], x, y) for c in range(4)]

    def rows(self, x, y, t, maps):
        """(E, C) of the long rows: ``maps`` = per group (dphi, K, tau, turn) at the points."""
        E = C = 0.0
        for g, rows in self.atlas.long:
            d, K, tau, turn = maps[g]
            e = c = 0.0
            for a, kx, ky, om, ph, dw, da in rows:
                p = kx * x + ky * y - om * t + ph + d + dw * tau + da * turn
                e, c = e + a * np.sin(p), c + a * np.cos(p)
            E, C = E + K * e, C + K * c
        return E, C


@dataclass
class Atlas:
    """The maps as the picture holds them: ``tiles`` [tile, y, x, 4] float32 – per group (dphi, K, tau, turn), then
    ``EXTRA``: water (fade, share left after breaking, white water, depth), way (the main waves' direction x and y,
    their wave number, the share of the short waves), edge (set-up, half the swash, cos and sin of the swash's phase)."""
    x0: float
    y0: float
    step: float
    tiles: np.ndarray
    long: list                 # [(group, [(amp, kx, ky, omega, phase, dw, da), …]), …]
    short: list                # the numbers of the sea's rows that are too short for a phase of their own
    omega: float               # the main waves' frequency as seen from the beach

    @property
    def shape(self):
        return self.tiles.shape[1:3]

    @property
    def groups(self) -> int:
        return len(self.tiles) - len(EXTRA)


def _wave_number(omega: float, h):
    k = omega * omega / Q.G / np.sqrt(np.tanh(np.maximum(omega * omega * h / Q.G, 1e-6)))
    for _ in range(6):
        th = np.tanh(k * h)
        k = k - (Q.G * k * th - omega * omega) / (Q.G * th + Q.G * k * h * (1.0 - th * th))
    return k


def _beat(m: Q.Maps, depth) -> tuple:
    """(cos, sin) of the swash's phase on the map. The maps carry the phase of the last wet point straight up the beach: on a
    grid those points lie in steps along the waterline, some a few cm deeper than others, and the slower a wave the more its
    phase differs – the edge of the water had teeth (task 0842c). Here it is the phase where the water is ``EDGE`` deep, worked
    out between the grid's points, evened out along the shore and carried up from there."""
    ph = m.peak_phase
    slope = np.maximum(np.hypot(*np.gradient(depth, m.step)), 1e-3)
    near = (depth > EDGE) & (depth < EDGE + 1.6 * m.step * slope) & m.near
    if not near.any():
        return np.cos(ph), np.sin(ph)
    k = _wave_number(m.peak_omega, np.maximum(0.5 * (depth + EDGE), EDGE))
    on = ph + np.where(near, k * (depth - EDGE) / slope, 0.0)
    b = max(1, int(round(EVEN / m.step)))
    c, s = Q._box(np.cos(on) * near, b), Q._box(np.sin(on) * near, b)
    n = np.hypot(c, s)
    ok = near & (n > 1e-6)
    v, have = Q._grow(np.stack([c, s]) / np.maximum(n, 1e-9) * ok, ok, int(math.ceil((Q.BEACH_REACH + 20.0) / m.step)))
    c, s = (Q._box(a, max(1, b // 2)) for a in v)
    n = np.hypot(c, s)
    ok = have & (n > 1e-6) & (depth < 2.0)
    n = np.maximum(n, 1e-9)
    return np.where(ok, c / n, np.cos(ph)), np.where(ok, s / n, np.sin(ph))


def pack(m: Q.Maps) -> Atlas:
    r = m.rows
    long = []
    for g in range(len(m.groups)):
        rows = [(float(r.amp[n]), float(r.k[n] * r.dx[n]), float(r.k[n] * r.dy[n]), float(r.omega[n]),
                 float(r.phase[n]), float(m.row_dw[n]), float(m.row_da[n]))
                for n in np.nonzero((m.row_group == g) & ~m.row_short)[0] if r.amp[n] > 0]
        long.append((g, rows))
    short = [int(n) for n in range(len(r)) if m.row_short[n] or m.row_group[n] < 0]
    # the way the main waves go here, with what every group brings
    gx = gy = 0.0
    for g, grp in enumerate(m.groups):
        w = float(sum(a[0] ** 2 for a in long[g][1])) * m.K[g].astype(float) ** 2
        dy, dx = np.gradient(m.dphi[g].astype(float), m.step)
        big = 3.0 * grp.k + 1.5                       # (where two wave trains meet the phase jumps: no direction there)
        ok = np.hypot(dx, dy) < big
        kx, ky = grp.k * math.cos(grp.angle) + dx * ok, grp.k * math.sin(grp.angle) + dy * ok
        n = np.maximum(np.hypot(kx, ky), 1e-9)
        gx, gy = gx + w * kx / n, gy + w * ky / n
    b = max(1, int(round(6.0 / m.step)))
    gx, gy = Q._box(gx, b), Q._box(gy, b)
    p = m.groups[m.peak]
    n = np.hypot(gx, gy)
    none = n < 1e-9
    gx = np.where(none, math.cos(p.angle), gx / np.maximum(n, 1e-9))
    gy = np.where(none, math.sin(p.angle), gy / np.maximum(n, 1e-9))
    depth = np.maximum(m.depth.astype(float), -1.0)
    k = _wave_number(p.wave, np.maximum(depth, 0.25))
    e = np.zeros(m.fade.shape)
    tot = 0.0
    for i in short:
        g, a2 = int(m.row_group[i]), float(r.amp[i]) ** 2
        e += a2 * (np.minimum(m.K[g], 1.0) if g >= 0 else 1.0)
        tot += a2
    ks = (e / tot if tot else np.ones_like(e)) * np.sqrt(np.clip(m.sat, 0.0, 1.0))
    beat = _beat(m, depth)
    soft = np.clip(2.0 * Q._box(m.near.astype(float), 2 * b) - 1.0, 0.0, 1.0)      # (the run-up's maps end at 60 m)
    tiles = [np.stack([m.dphi[g], m.K[g], m.tau[g], m.turn[g]], -1) for g in range(len(m.groups))]
    tiles += [np.stack([m.fade, m.sat, m.white, depth], -1), np.stack([gx, gy, k, ks], -1),
              np.stack([m.setup * soft, 0.5 * m.swash * soft, *beat], -1)]
    return Atlas(m.x0, m.y0, m.step, np.stack(tiles).astype(np.float32), long, short, m.peak_omega)


def gusts(F, x, y, t):
    """(how strong, how far ahead) the swash is here and now: no two waves run up the beach alike. The wet sand
    (``core/wet_sand.py``) asks the same, so its edge is the water's."""
    return (F.noise(x, y, t * 0.09, 0.0, 0.045, 1.0) * 0.35 + 1.0, F.noise(x, y, t * 0.12, 7.0, 0.11, 2.0) * 0.30)


def drawn(F, atlas: Atlas, x, y, t, bed) -> dict:
    """The water at the points (x, y) and time t. ``bed``: the ground there, m above the sea's still level.

    ``z``: the long waves' water, m above the still level; ``dx``, ``dy``: how far the point is pushed sideways; ``deep``:
    the water's depth there (under 0: the ground is dry); ``roller`` / ``trail``: white water 0 … 1; ``ahead``: metres
    ahead of (−: behind) the crest; ``fade``, ``short``: ``Atlas``."""
    G = atlas.groups
    fade, sat, white, h0 = F.tile(G, x, y)
    ux, uy, k, short = F.tile(G + 1, x, y)
    setup, swash, cph, sph = F.tile(G + 2, x, y)
    E, C = F.rows(x, y, t, {g: F.tile(g, x, y) for g, rows in atlas.long if rows})
    A0 = F.sqrt(E * E + C * C + 1e-8)
    sinp, cosp = E / A0, C / A0

    # the edge of the water goes up and down the beach
    gust, tongue = gusts(F, x, y, t)
    beat = sph * F.cos(atlas.omega * t) - cph * F.sin(atlas.omega * t)
    level = setup + swash * (beat * gust + tongue)
    on = F.smooth(bed, -0.9, 0.05)                     # 0 in the surf … 1 on the beach
    mean = setup + (level - setup) * on
    h = F.most(h0 + mean, 0.02)                      # the water's depth as the waves feel it

    # how high, and does it break
    A1 = A0 * F.sqrt(F.most(sat, 0.0))
    R = 2.0 * A1 / (GAMMA * h)
    A = A1 / F.sqrt(F.sqrt(1.0 + (R * R) * (R * R)))
    brk = F.smooth(R, 0.55, 0.95) * F.smooth(white, 0.12, 0.45)

    # 1. sharp crests, leaning forward
    kh = F.most(k * h, 0.05)
    ur = F.least(0.75 * A * k / (kh * kh * kh), 60.0) + 1e-4
    B = 0.857 / (1.0 + F.exp((-0.471 - F.log(ur) / math.log(10.0)) / 0.297))
    psi = (F.tanh(0.815 / F.exp(0.672 * F.log(ur))) - 1.0) * (math.pi / 2.0)
    b2 = math.sqrt(2.0) * B / F.sqrt(2.0 * B * B + 9.0)
    r = 2.0 * b2 / F.sqrt(b2 * b2 + 1.0)
    f = F.sqrt(1.0 - r * r)
    cF, sF = -1.0 * F.sin(psi), -1.0 * F.cos(psi)       # of the angle -psi - pi/2
    S1 = f * (sinp + r * sF / (1.0 + f)) / (1.0 + r * (cosp * cF + sinp * sF))

    # 2. a breaking wave: s = 0 at its crest, growing seaward to the next front
    s = F.mod(math.pi / 2.0 - F.atan2(sinp, cosp), 2.0 * math.pi)
    wide = F.least(F.most(FRONT * 2.0 * A * k, FRONT_SHARE[0]), FRONT_SHARE[1])
    back = F.most(1.0 - s / (2.0 * math.pi - wide), 0.0)
    front = F.smooth(s, 2.0 * math.pi - wide, 2.0 * math.pi)
    S2 = (back * F.sqrt(back) + front) * (1.0 + TROUGH) - TROUGH
    S = S1 + (S2 - S1) * brk
    wave = A * S
    top = F.smooth(S, 0.1, 1.0) * brk
    push = LEAN * 2.0 * A * top

    # 3. white water
    age = s / atlas.omega
    dense = F.most(front, 1.0 - F.smooth(age, 0.25, 1.1))
    roller = brk * dense * (1.0 - on * 0.9)            # (up the beach only the water's rim is white)
    behind = F.exp(-1.0 * age / STAYS)
    trail = F.most(F.most(brk * 0.92, F.smooth(white, 0.55, 1.0) * F.smooth(h, 0.05, 0.6) * 0.75) * behind, white * 0.22)
    ahead = (F.mod(s + math.pi, 2.0 * math.pi) - math.pi) * -1.0 / k
    lumps = F.noise(ahead, x * uy - y * ux, t * 1.6, 3.0, 0.9, 3.0)
    wave = wave + lumps * roller * ROUGH * 2.0 * A

    # 4. up the beach: never a wall of water, a sheet
    deep = mean + wave - bed
    thin = SHEET * (1.0 - F.exp(-1.0 * F.most(deep, 0.0) / SHEET)) + F.least(deep, 0.0)
    deep = deep + (thin - deep) * on
    # under dry ground it lies level, as far down as the sea is: 0.4 m under the ground everywhere it looked out of hollows and of what is dug
    z = bed + F.most(deep, -UNDER)
    deep = F.most(deep, -0.4)
    return {"z": z, "dx": push * ux, "dy": push * uy, "deep": deep, "roller": roller, "trail": trail,
            "ahead": ahead, "along": x * uy - y * ux, "fade": fade, "short": short, "on": on, "level": level,
            "brk": brk, "A": A, "k": k}
