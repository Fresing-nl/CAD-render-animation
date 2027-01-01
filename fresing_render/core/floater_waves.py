"""A passing ship's own waves, for what floats beside her (task 0840c). No Blender.

``ShipWaves(track, hull)`` is what ``floaters.Sea(more=…)`` takes: the waves ``core/wake.py`` draws behind a vessel, as
water that moves. Her waves are of two kinds – transverse ones that follow her, divergent ones that run out to the sides –,
from her bow and from her stern, and at every place each kind is a plain wave of its own (``wake.kelvin_parts``): its height as drawn, its length
2 pi U^2 / g / (1 + tan^2 a), and the way it runs, ``a`` off the way she had there. A wave in deep water of that length
moves the water at the surface with its height x sqrt(g k), along the way it runs. They are given one after the other
(``ship.parts``), as each fades with depth by its own length.

    waves = ShipWaves(wake.track(t, x, y, psi, u, v, current), wake.Hull(length, hb))
    water = floaters.Sea(drawn, wind, floor, more=waves.parts)

The sea as drawn bends with the same waves (``blender/wake_waves.py``, 0838d) where its mesh is fine enough for them."""

from __future__ import annotations

import math

import numpy as np

from . import wake

G = 9.81
KINDS = 5                # transverse and divergent waves of her bow, a fast boat's ridges, the two of her stern (``wake.trains``)
FADE_S = 2.0             # s: over so much of her new way her older waves give way to the new ones


class ShipWaves:
    def __init__(self, track: wake.Track, hull: wake.Hull, folder: str | None = None, flow=(0.0, 0.0)):
        """``track``, ``hull``, ``folder``: as ``wake.passages``. ``flow`` (x, y) m/s: how the water runs past a vessel that
        sails on the spot ("Ahead"); her current is in the track."""
        self.hull = hull
        self.p = wake.passages(track, hull, folder=folder)
        x, y = np.asarray(track.x, float) + track.ox, np.asarray(track.y, float) + track.oy
        t = np.asarray(track.t, float)
        # which way she went at every moment, through the water; standing still: as before
        dx, dy = (np.gradient(x, t), np.gradient(y, t)) if len(t) > 1 else (np.zeros(len(t)), np.zeros(len(t)))
        far = np.hypot(dx, dy)
        go = far > wake.STILL_BELOW
        if go.any():
            self._t, self._c, self._s = t[go], dx[go] / far[go], dy[go] / far[go]
        else:
            self._t, self._c, self._s = t[:1], np.ones(1), np.zeros(1)
        self.flow = np.array(flow, float)
        self._kept: dict = {}
        n = KINDS * (len(self.p.layers) if self.p.variable else 1)
        if self.p.groups is not None:
            n += 2 * wake.release.LIFE
        self.parts = () if self.p.kind == wake.STILL else tuple(_Part(self, i) for i in range(n))

    def _layer(self, r, t, way, now):
        h = self.hull
        travel, life = wake.propagation(t - r.T, way - r.s, r.U, self.p.variable)
        xb = travel + r.lead
        if self.p.variable:
            now = wake.kelvin_now(r.U / wake.KNOT) * life
            end = self.p.last_motion + wake.release.OLD[1]
            if np.isfinite(end):
                now *= 1. - wake.smoothstep(end-5., end, t)
        if not ((xb > 0.0) & (r.U > 0.05) & (np.abs(r.d) < self.p.reach)).any() or not np.any(now > 0.0):   # none here
            z = np.zeros(np.shape(xb))
            return [(z, z, z, z)] * KINDS, xb
        c, s = np.interp(r.T, self._t, self._c), np.interp(r.T, self._t, self._s)
        far = np.maximum(np.hypot(c, s), 1e-9)
        c, s, side = c / far, s / far, np.where(r.d < 0.0, -1.0, 1.0)      # d > 0: to port of her way
        k0 = G / np.maximum(r.U * r.U, 1e-4)
        out = []
        for n, (at, part) in enumerate(wake.trains(xb, r.U, h)):
            size, one, two, tt, td = wake.kelvin_parts(at, r.d, r.U, h)
            size = np.where((at > 0.0) & (r.U > 0.05), size * part * wake.edge(r.d, self.p.reach) * now, 0.0)
            for share, tan in ((one, tt), (two, td)) + ((wake.ridge(at, r.d, r.U, h),) if n == 0 else ()):
                tan = np.minimum(tan, 1e3)
                q = np.sqrt(1.0 + tan * tan)
                k = k0 * q * q
                z = size * share
                u = z * np.sqrt(G * k) / q
                out.append((z, u * (c - side * tan * s), u * (s + side * tan * c), k))
        return out, xb

    def _both(self, x, y, t):
        """The two kinds at places in the scene at time ``t`` (one, or one per place), each (height, vx, vy, k)."""
        t = np.asarray(t, float)
        key = (t.tobytes(), x.tobytes(), y.tobytes())
        if key in self._kept:
            return self._kept[key]
        p = self.p
        ox, oy = p.shift_at(t)
        if p.groups is not None:
            mix = p.released(t)
            def scale(parts, weight):
                return [(z*weight, u*weight, v*weight, k) for z, u, v, k in parts]
            got = scale(wake.release.packets(p.groups, x + ox, y + oy, t, self.hull.hb, fixed_slots=True), mix)
            if np.all(mix == 1.):
                zero = np.zeros(np.broadcast(x, y, t).shape)
                got.extend([(zero, zero, zero, zero)] * (len(self.parts)-len(got)))
            else:
                got.extend(scale(self._passages(x + ox, y + oy, t), 1.-mix))
        else:
            got = self._passages(x + ox, y + oy, t)
        if len(self._kept) > 15:
            self._kept.clear()
        self._kept[key] = got
        return got

    def _passages(self, x, y, t):
        p = self.p
        way, now = p.way_at(t), wake.kelvin_now(p.knots_at(t))
        r = p.read(x, y)
        got, xb = self._layer(r, t, way, now)
        if len(p.layers) > 1:                                        # she comes back over her own way: as ``wake.fields``
            r1 = p.read(x, y, "first")
            old, _ = self._layer(r1, t, way, now)
            if p.variable:
                return got + old
            # (the picture changes over at once; as a push on the water that would be a jolt: over FADE_S of her way)
            f = np.clip(xb / np.maximum(r.U * FADE_S, 1.0), 0.0, 1.0) * np.clip((p.reach - np.abs(r.d)) / (0.1 * p.reach), 0.0, 1.0)
            f = f * f * (3.0 - 2.0 * f)
            # (the waves' number is no height: that of the one that counts most)
            got = [(*(f * a + (1.0 - f) * b for a, b in zip(g[:3], o[:3])), np.where(f > 0.5, g[3], o[3]))
                   for g, o in zip(got, old)]
        return got

    def height(self, x, y, t):
        return sum(k[0] for k in self._both(np.asarray(x, float), np.asarray(y, float), t))


class _Part:
    """One kind of her waves as ``floaters.Sea`` asks for it."""

    many = True

    def __init__(self, ship: ShipWaves, which: int):
        self.ship, self.which, self.flow = ship, which, ship.flow

    def __call__(self, x, y, t):
        return self.ship._both(x, y, t)[self.which]
