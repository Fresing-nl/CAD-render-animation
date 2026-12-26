"""Study 0597 piece T: a vessel's track per frame (shared by T, W, F, R). No Blender.

A track holds arrays over the frames: ``t`` (s), ``x``, ``y`` (m: the hull's middle on the water, sea coordinates),
``psi`` (heading, rad from +x: the direction the bow points), ``u`` (speed along the heading, m/s), ``v`` (sideways,
m/s, to port = +90° from the bow), ``r`` (turn rate, rad/s, anticlockwise seen from above).

Makers: ``straight``, ``turn`` (a straight, a constant-rate turn, a straight), ``stop`` (run, slow down to 0, lie
still) and ``from_controls`` (any u, v, r per frame, integrated in 8 steps per frame – the shape 0598's drive tool
hands over: t, x, y, heading, u, v, r)."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

KNOT = 1852.0 / 3600.0


@dataclass
class Track:
    t: np.ndarray
    x: np.ndarray
    y: np.ndarray
    psi: np.ndarray
    u: np.ndarray
    v: np.ndarray
    r: np.ndarray

    @property
    def fps(self) -> float:
        return 1.0 / float(self.t[1] - self.t[0]) if len(self.t) > 1 else 0.0

    def __len__(self):
        return len(self.t)

    def s(self) -> np.ndarray:
        """Arc length sailed (m) at every frame (speed over ground integrated, trapezoid)."""
        sp = np.hypot(self.u, self.v)
        ds = 0.5 * (sp[1:] + sp[:-1]) * np.diff(self.t)
        return np.concatenate([[0.0], np.cumsum(ds)])

    def velocity(self) -> tuple[np.ndarray, np.ndarray]:
        """World velocity (vx, vy) per frame."""
        c, s = np.cos(self.psi), np.sin(self.psi)
        return self.u * c - self.v * s, self.u * s + self.v * c

    def stern(self, length: float) -> tuple[np.ndarray, np.ndarray]:
        """The stern's place (the middle of the transom) for a hull of ``length``."""
        return self.x - 0.5 * length * np.cos(self.psi), self.y - 0.5 * length * np.sin(self.psi)

    def bow(self, length: float) -> tuple[np.ndarray, np.ndarray]:
        return self.x + 0.5 * length * np.cos(self.psi), self.y + 0.5 * length * np.sin(self.psi)


def _times(seconds: float, fps: float, t0: float = 0.0) -> np.ndarray:
    n = int(round(seconds * fps)) + 1
    return t0 + np.arange(n) / float(fps)


def from_controls(t, u, v, r, x0: float = 0.0, y0: float = 0.0, psi0: float = 0.0, sub: int = 8) -> Track:
    """Integrate u, v, r (per frame, linear between frames) into places and headings."""
    t, u, v, r = (np.asarray(a, float) for a in (t, u, v, r))
    n = len(t)
    x, y, psi = np.empty(n), np.empty(n), np.empty(n)
    x[0], y[0], psi[0] = x0, y0, psi0
    if n > 1:
        dt = np.diff(t)
        f = (np.arange(sub) + 0.5) / sub                       # midpoints of the sub-steps
        uu = u[:-1, None] + (u[1:] - u[:-1])[:, None] * f
        vv = v[:-1, None] + (v[1:] - v[:-1])[:, None] * f
        rr = r[:-1, None] + (r[1:] - r[:-1])[:, None] * f
        h = (dt / sub)[:, None]
        dpsi = rr * h                                          # heading change per sub-step
        ps = psi0 + np.concatenate([[0.0], np.cumsum(dpsi.ravel())])
        pm = 0.5 * (ps[:-1] + ps[1:]).reshape(-1, sub)          # heading at each sub-step's middle
        dx = (uu * np.cos(pm) - vv * np.sin(pm)) * h
        dy = (uu * np.sin(pm) + vv * np.cos(pm)) * h
        x[1:] = x0 + np.cumsum(dx.sum(1))
        y[1:] = y0 + np.cumsum(dy.sum(1))
        psi[1:] = ps[sub::sub]
    return Track(t, x, y, psi, u, v, r)


def straight(speed: float, heading: float, seconds: float, fps: float = 25.0, x0: float = 0.0, y0: float = 0.0,
             t0: float = 0.0) -> Track:
    """A straight run at a constant ``speed`` (m/s) and ``heading`` (rad from +x). Exact (no integration)."""
    t = _times(seconds, fps, t0)
    tt = t - t0
    n = len(t)
    return Track(t, x0 + speed * math.cos(heading) * tt, y0 + speed * math.sin(heading) * tt,
                 np.full(n, float(heading)), np.full(n, float(speed)), np.zeros(n), np.zeros(n))


def turn(speed: float, heading0: float, heading1: float, rate: float, before: float, after: float,
         fps: float = 25.0, x0: float = 0.0, y0: float = 0.0, ease: float = 2.0) -> Track:
    """A straight of ``before`` s, a turn at ``rate`` (rad/s, > 0) from ``heading0`` to ``heading1`` (the short way),
    a straight of ``after`` s. The rate builds up and dies away over ``ease`` s (a rudder is not put over in one
    frame), so the heading has no corner; the total turn is exact."""
    dpsi = (heading1 - heading0 + math.pi) % (2 * math.pi) - math.pi
    sgn = 1.0 if dpsi >= 0 else -1.0
    ang = abs(dpsi)
    ease = min(ease, ang / rate) if rate > 0 else 0.0
    t_turn = ang / rate + ease                                  # the ramps lose ease/2 each … made up by a longer hold
    seconds = before + t_turn + after
    t = _times(seconds, fps)
    a = np.clip((t - before) / max(ease, 1e-9), 0.0, 1.0) if ease > 0 else (t >= before).astype(float)
    b = np.clip((before + t_turn - t) / max(ease, 1e-9), 0.0, 1.0) if ease > 0 else (t <= before + t_turn).astype(float)
    shape = np.minimum(a, b)
    shape = 0.5 - 0.5 * np.cos(math.pi * shape)                 # smooth ramps
    r = sgn * rate * shape
    # scale so the integrated turn is exactly the asked one (trapezoid over frames = what from_controls integrates)
    got = float(np.sum(0.5 * (r[1:] + r[:-1]) * np.diff(t)))
    if abs(got) > 0:
        r *= dpsi / got
    n = len(t)
    return from_controls(t, np.full(n, float(speed)), np.zeros(n), r, x0, y0, heading0)


def stop(speed: float, heading: float, run: float, decel: float, hold: float, fps: float = 25.0,
         x0: float = 0.0, y0: float = 0.0) -> Track:
    """Run at ``speed`` for ``run`` s, slow down at ``decel`` (m/s²; eased at both ends) to 0, lie still ``hold`` s."""
    t_slow = speed / decel if decel > 0 else 0.0
    seconds = run + 1.5 * t_slow + hold
    t = _times(seconds, fps)
    f = np.clip((t - run) / max(1.5 * t_slow, 1e-9), 0.0, 1.0)
    u = speed * (0.5 + 0.5 * np.cos(math.pi * f))               # cosine ease: peak deceleration ~1.05 x decel
    n = len(t)
    return from_controls(t, u, np.zeros(n), np.zeros(n), x0, y0, heading)


def concat(*tracks: Track) -> Track:
    """Join tracks whose times follow on (the next one's first frame dropped where it repeats the last)."""
    out = tracks[0]
    for tr in tracks[1:]:
        k = 1 if abs(tr.t[0] - out.t[-1]) < 1e-9 else 0
        out = Track(*(np.concatenate([getattr(out, f), getattr(tr, f)[k:]]) for f in ("t", "x", "y", "psi", "u", "v",
                                                                                       "r")))
    return out
