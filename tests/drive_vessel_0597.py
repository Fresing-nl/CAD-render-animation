"""Study 0597's ship (``tasks/0597/r1/drive_vessel.py``) behind the app's drive core (task 0846a). Its file is used as it is: it
imports ``drive_standin``, the study's small stand-in of a core – here a module of that name gives it the real one. What had to
change for it stands in this file and nowhere else:

1. ``step`` takes ``env`` (18.3) – the ship does nothing with it yet (wind is the Sea lane's, 0843a).
2. ``pilot`` follows ``Target.astern`` and a heading off the path in a slide (17, rule 8): the study's knew only ahead.
3. ``resume``: her sideways speed at midship is worked out from ``v`` and ``r`` when a re-drive starts.
"""

from __future__ import annotations

import math
import os
import sys
import types

import numpy as np

from fresing_render.core import drive as D, drive_plan as PL

R1 = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tasks", "0597", "r1")
KNOT = 0.514444


class Flow(D.Surface):
    """The stand-in's ``Surface((x, y))``: one current everywhere."""

    def __init__(self, flow=(0.0, 0.0)):
        self._flow = flow

    def flow(self, x, y, t):
        f = self._flow
        return f(x, y, t) if callable(f) else (float(f[0]), float(f[1]))


def _record(model, events, seconds, start=None, surface=None, ticks=None, map_=None):
    return D.play(model, events, seconds, start, surface, ticks)


def _plan(points, model, fps=30.0, cruise=None, surface=None, max_t=None, **_):
    drive = D.drawn(model.kind, points)
    trk = PL.plan(drive, model, fps, surface, cruise if cruise is not None else 0.85 * model.limits(0.0).u_max, max_seconds=max_t)
    return trk


def _module():
    m = types.ModuleType("drive_standin")
    m.Controls, m.State, m.Limits, m.Target = D.Controls, D.State, D.Limits, D.Target
    m.COLUMNS, m.record, m.plan, m.Surface = D.COLUMNS, _record, _plan, Flow
    m.Curve = lambda pts, kind="spline": D.Curve(pts)
    m.FLAG_REVERSE, m.FLAG_HOLD, m.FLAG_FINE, m.FLAG_CANNOT_HOLD = D.REVERSE, D.HOLD, D.FINE, D.CANNOT_HOLD
    return m


def load():
    """(the ship's class, the presets, the study's test module)."""
    was = {k: sys.modules.get(k) for k in ("drive_standin", "drive_vessel", "vessels_proto", "test_drive_vessel")}
    path = list(sys.path)
    try:
        sys.path.insert(0, R1)
        sys.modules["drive_standin"] = _module()
        for k in ("drive_vessel", "test_drive_vessel"):
            sys.modules.pop(k, None)
        import drive_vessel
        from vessels_proto import presets

        class Ship(drive_vessel.VesselModel):
            name = "Ship"

            def __init__(self, preset, reference="pivot"):
                super().__init__(preset, reference)
                self.name = preset.name

            def step(self, s, c, dt, env=D.CALM):
                return super().step(s, c, dt)

            def resume(self, s, c):
                b = self.start(s.x, s.y, s.heading, s.u)
                b.v, b.r, b.t = s.v, s.r, s.t
                b.own["vm"] = s.v - s.r * self.x_ref
                return b

            def pilot(self, s, tgt):
                if not (tgt.astern or tgt.heading_off):
                    return super().pilot(s, tgt)
                if s.own.get("mode") != "drive":
                    return D.Controls()
                still = math.hypot(s.u, s.v) < 0.05
                if tgt.end:
                    return D.Controls(stop=True) if still or abs(s.u) > 0.5 else self._slide(s, tgt, 0.0)
                return self._slide(s, tgt, min(tgt.speed, math.sqrt(2 * 0.02 * max(tgt.to_end, 0.0)) + 0.05))

            def _slide(self, s, tgt, speed):
                """Goes along the path with her bow where it is wanted: astern, sideways, at an angle."""
                way = math.atan2(tgt.ahead[1] - s.y, tgt.ahead[0] - s.x)
                if tgt.to_end < 0.3 * self.length:
                    way = tgt.path_heading
                nose = tgt.path_heading + tgt.heading_off + (math.pi if tgt.astern else 0.0)
                if tgt.astern and not tgt.heading_off:            # steers with her stern
                    nose = way + math.pi
                err = D.wrap(nose - s.heading)
                ym = max(self.limits(s.u).yaw_max, 1e-6)
                r = max(-ym, min(ym, 0.15 * err - 1.0 * s.r))
                spin = max(-1.0, min(1.0, r / (self.w_spin * self._share(s.u)))) if self.w_spin > 0 else 0.0
                steer = 0.0 if abs(s.u) < 0.3 else max(-1.0, min(1.0, r * self.R / s.u))
                wx, wy = speed * math.cos(way) - tgt.flow[0], speed * math.sin(way) - tgt.flow[1]
                ch, sh = math.cos(s.heading), math.sin(s.heading)
                u, v = wx * ch + wy * sh, -wx * sh + wy * ch
                side = max(-1.0, min(1.0, v / self.v_side)) if self.v_side > 0 else 0.0
                k = 3.0 / self.u_top
                if u >= 0:
                    go = (self.a * u * u + self.b * u) / (self.a * self.u_top ** 2 + self.b * self.u_top) + k * (u - s.u)
                else:
                    go = -(self.a_rev * u * u - self.b * u) / (self.a * self.c_astern) + k * (u - s.u)
                return D.Controls(max(-1.0, min(1.0, go)), steer, side, spin)

        drive_vessel.VesselModel = Ship
        import test_drive_vessel
        return Ship, presets, test_drive_vessel
    finally:
        sys.path[:] = path
        for k, v in was.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v


def ship(key):
    cls, presets, _t = load()
    return cls(presets.BY_KEY[key])
