"""Task 0680 prototype: a hanging load that swings – a small own model, plain Python (no Blender, no engine).

The load is a point mass on an inextensible rope from a moving suspension point (the trolley's sheave), the rope's
length set by the winch. Each frame is split into ``substeps``; per substep (position-based, as game engines do it):

    v += g·h;  p += v·h;  if |p − s| > L: p = s + L·(p − s)/|p − s|  (the rope pulls; slack allowed)
    v = (p − p_before) / h,  then a little air / sheave damping

The rope's pull (tension) is read from the correction: T = m·|Δp| / h² along the rope – what the hoist's load cell
would show (static m·g, more while it swings or the winch brakes). ``Pendulum.angle`` is the rope's angle from vertical.

``Pendulum.step(s, L, dt)`` costs a few microseconds in CPython (measured in ``sim_bpy.py`` and ``measure_cores.py``).
A two-crane lift (one beam on two ropes) is a rigid body with two such constraints – the same scheme with the beam's
turn added (not built here; report §5).
"""
from __future__ import annotations

import math

G = 9.81


class Pendulum:
    def __init__(self, s, L, mass=2000.0, substeps=8, damping=0.02):
        self.p = [s[0], s[1], s[2] - L]
        self.v = [0.0, 0.0, 0.0]
        self.m, self.n, self.c = mass, substeps, damping
        self.tension = mass * G
        self.slack = False

    def step(self, s, L, dt):
        """Advance one frame of ``dt`` s; ``s`` = the suspension point now (x, y, z, m), ``L`` = the rope length (m).
        The suspension point is taken as moving linearly through the frame from where it was."""
        h = dt / self.n
        s0 = getattr(self, "_s", s)
        L0 = getattr(self, "_L", L)          # the rope's length moves through the frame too (the winch)
        p, v = self.p, self.v
        tension = 0.0
        k = 1.0 - self.c * h
        for i in range(1, self.n + 1):
            f = i / self.n
            sx, sy, sz = (s0[0] + (s[0] - s0[0]) * f, s0[1] + (s[1] - s0[1]) * f, s0[2] + (s[2] - s0[2]) * f)
            Lf = L0 + (L - L0) * f
            bx, by, bz = p
            vx, vy, vz = v[0] * k, v[1] * k, (v[2] - G * h) * k
            px, py, pz = bx + vx * h, by + vy * h, bz + vz * h
            dx, dy, dz = px - sx, py - sy, pz - sz
            d = math.sqrt(dx * dx + dy * dy + dz * dz)
            self.slack = d < Lf
            if d > Lf:
                r = Lf / d
                nx, ny, nz = sx + dx * r, sy + dy * r, sz + dz * r
                tension += self.m * (d - Lf) / (h * h)
                px, py, pz = nx, ny, nz
            v = [(px - bx) / h, (py - by) / h, (pz - bz) / h]
            p = [px, py, pz]
        self.p, self.v, self._s, self._L = p, v, tuple(s), L
        self.tension = tension / self.n
        return p

    def angle(self, s):
        dx, dy, dz = self.p[0] - s[0], self.p[1] - s[1], self.p[2] - s[2]
        return math.degrees(math.atan2(math.hypot(dx, dy), -dz))


if __name__ == "__main__":          # a quick check: a trolley moving 1 m/s that stops at once; period vs 2π√(L/g)
    pen = Pendulum((0, 0, 10), 5.0, substeps=8)
    x, t, dt, out = 0.0, 0.0, 1 / 60, []
    for f in range(60 * 20):
        t = f * dt
        x = min(t, 2.0) * 1.0
        pen.step((x, 0, 10), 5.0, dt)
        out.append((t, pen.p[0] - x))
    cross = [out[i][0] for i in range(1, len(out)) if out[i - 1][1] < 0 <= out[i][1] and out[i][0] > 2.5]
    per = (cross[-1] - cross[0]) / (len(cross) - 1)
    print(f"period {per:.3f} s, expected {2 * math.pi * math.sqrt(5 / G):.3f} s, swing after stop "
          f"{max(abs(o[1]) for o in out if o[0] > 2):.3f} m, tension now {pen.tension / 1000:.1f} kN")
