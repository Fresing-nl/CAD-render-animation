"""Stand-in kinds for the drive core's tests (task 0846a): the study's car, truck, rear-steer truck, crab-steering crane and
crawler (``tasks/0598/proto/drivecore.py``), with true body speeds and ``resume``. The app's own are 0846b's."""

from __future__ import annotations

import math

import numpy as np

from fresing_render.core.drive import CALM, Limits, Model, State
from fresing_render.core.drive_controls import Axis


class Wheeled(Model):
    def __init__(self, kind="car", wheelbase=2.85, track=1.62, max_steer=0.62, a_lat=3.0, a_acc=2.0, a_brake=3.5, v_max=25.0,
                 rear_steer=False, crab_max=0.0, tol=0.05, length=4.6):
        self.kind, self.name = kind, f"Test {kind}"
        self.L, self.rear, self.crab_max, self.tol, self.length = wheelbase, rear_steer, crab_max, tol, length
        self.a_lat, self.a_acc, self.a_brake, self.v_max = a_lat, a_acc, a_brake, v_max
        self.reference = (0.0 if rear_steer else -wheelbase, 0.0, 0.0)
        self.axes = {"go": Axis("pedal", 3.0, 5.0), "steer": Axis("return", 1 / 1.3, 1 / 0.8)}
        if crab_max:
            self.axes["side"] = Axis("hold", 1.5, 1.5)
        self.lock = math.atan(self.L / (self.L / math.tan(max_steer) + track / 2))

    def start(self, x, y, heading, u=0.0):
        return State(x, y, heading, u, own={"steer": 0.0, "reverse": u < 0, "still": 0.0, "crab": 0.0})

    def resume(self, s, c):
        v = math.hypot(s.u, s.v)
        crab = c.side * self.crab_max if v < 0.05 else math.atan2(s.v, s.u) if s.u >= 0 else math.atan2(-s.v, -s.u)
        speed = math.copysign(v, s.u)
        b = self.start(s.x, s.y, s.heading, s.u)
        b.v, b.r, b.t = s.v, s.r, s.t
        b.own.update(crab=crab, steer=math.atan(self.L * s.r / speed) if v > 0.05 else c.steer * self.lock)
        return b

    def limits(self, u=0.0):
        t = math.tan(self.lock)
        return Limits(r_min=self.L / t, yaw_max=abs(u) * t / self.L, steer_rate=(self.lock / 1.3) / self.L, acc=self.a_acc,
                      dec=self.a_brake, a_lat=self.a_lat, u_max=self.v_max, u_reverse=2.5)

    def step(self, s, c, dt, env=CALM):
        o = dict(s.own)
        speed = math.copysign(math.hypot(s.u, s.v), -1.0 if o["reverse"] else 1.0)
        thr, brk = max(c.go, 0.0), max(-c.go, 0.0)
        if c.stop:
            thr, brk = (0.0, 1.0) if not o["reverse"] else (1.0, 0.0)
        acc = (-self.a_acc * 0.6 * brk + self.a_brake * thr) if o["reverse"] else (self.a_acc * thr - self.a_brake * brk)
        u = speed + (acc - (0.03 * speed + 0.0004 * speed * abs(speed))) * dt
        if (not o["reverse"] and speed >= 0 > u) or (o["reverse"] and speed <= 0 < u):
            u = 0.0
        u = min(max(u, -2.5), self.v_max)
        if abs(u) < 0.05:
            o["still"] += dt
            if o["still"] > 0.35 and not c.stop:
                if not o["reverse"] and brk > 0.5 and thr < 0.1:
                    o["reverse"] = True
                elif o["reverse"] and thr > 0.5 and brk < 0.1:
                    o["reverse"] = False
        else:
            o["still"] = 0.0
        lim = self.lock / (1.0 + (abs(u) / 9.0) ** 2)
        if c.analog:
            o["steer"] += (c.steer * lim - o["steer"]) * (1.0 - math.exp(-dt / 0.08))
        else:
            o["steer"] = c.steer * self.lock
        o["steer"] = min(max(o["steer"], -lim), lim)
        o["crab"] = c.side * self.crab_max
        r = u * math.tan(o["steer"]) / self.L
        h = s.heading + r * dt
        d = h + o["crab"]
        return State(s.x + u * math.cos(d) * dt, s.y + u * math.sin(d) * dt, h, u * math.cos(o["crab"]),
                     u * math.sin(o["crab"]), r, s.t + dt, o)


class Crawler(Model):
    kind, name, tol, length = "tracked", "Test crawler", 0.10, 6.0

    def __init__(self, gauge=4.2, top=0.4, acc=0.15, spin=math.radians(6.0)):
        self.gauge, self.top, self.acc, self.spin = gauge, top, acc, spin
        self.axes = {"go": Axis("lever"), "steer": Axis("return", 1.0, 1.5), "spin": Axis("hold", 2.0, 3.0)}

    def limits(self, u=0.0):
        return Limits(r_min=0.0, yaw_max=self.spin, acc=self.acc, dec=2 * self.acc, a_lat=0.5, u_max=self.top,
                      u_reverse=self.top, can_spin=True)

    def step(self, s, c, dt, env=CALM):
        goal = 0.0 if c.stop else c.go * self.top
        up = self.acc * dt if goal * s.u >= 0 else 2 * self.acc * dt
        u = s.u + min(max(goal - s.u, -2 * self.acc * dt), up)
        want = c.steer * min(self.spin, 2 * abs(u) / self.gauge) + c.spin * self.spin
        r = s.r + (want - s.r) * min(dt / 0.4, 1.0)
        h = s.heading + r * dt
        return State(s.x + u * math.cos(h) * dt, s.y + u * math.sin(h) * dt, h, u, 0.0, r, s.t + dt, {})


def car():
    return Wheeled()


def truck(**k):
    k = {"kind": "truck", "tol": 0.10, "length": 9.0, **k}
    return Wheeled(wheelbase=4.8, track=2.05, max_steer=0.70, a_lat=1.8, a_acc=0.8, a_brake=2.5, v_max=22.0, **k)


def forklift():
    return Wheeled("forklift", rear_steer=True)


def crane():
    return truck(kind="crane", crab_max=math.radians(20.0))


def hold(key, a, b):
    return [(a, "press", key), (b, "release", key)]


def tap(key, *times):
    return [e for t in times for e in ((t, "press", key), (t + 0.05, "release", key))]


def ticks(seconds, seed=11, hz=60.0):
    """A timer as Blender's: uneven, now and then a hitch of 40 … 120 ms."""
    rng = np.random.default_rng(seed)
    t, out = 0.0, []
    while t < seconds:
        out.append(max(1.0 / hz + rng.normal(0, 0.003) + (rng.uniform(0.04, 0.12) if rng.random() < 0.01 else 0.0), 0.004))
        t += out[-1]
    return out


def study_drives():
    """The study's five scripted drives on land (DRIVE-API 11): (name, model, seconds, keys)."""
    n = [e for k in range(10) for e in tap("UP", 1.0 + 0.5 * k)]
    return [
        ("car", car(), 34.0, hold("UP", 0.3, 6.0) + hold("LEFT", 3.0, 5.2) + hold("UP", 7.0, 12.0) + hold("RIGHT", 8.0, 10.5)
         + hold("LEFT", 12.5, 14.0) + hold("DOWN", 14.5, 22.0) + hold("RIGHT", 18.5, 21.0) + hold("UP", 22.5, 29.0)
         + hold("LEFT", 24.0, 26.5) + hold("DOWN", 30.0, 33.0)),
        ("truck", truck(), 46.0, hold("UP", 0.3, 9.0) + hold("RIGHT", 4.0, 8.0) + hold("UP", 11.0, 18.0) + hold("LEFT", 12.0, 16.5)
         + hold("DOWN", 19.0, 30.0) + hold("LEFT", 25.0, 29.0) + hold("UP", 31.0, 40.0) + hold("RIGHT", 33.0, 37.0)
         + hold("DOWN", 41.0, 45.0)),
        ("forklift", forklift(), 30.0, hold("UP", 0.3, 3.0) + hold("LEFT", 1.5, 4.0) + hold("DOWN", 4.5, 11.0)
         + hold("RIGHT", 7.5, 10.0) + hold("UP", 11.5, 15.0) + hold("RIGHT", 12.0, 14.5) + hold("DOWN", 15.5, 22.0)
         + hold("LEFT", 18.0, 21.0) + hold("UP", 22.5, 25.0) + hold("DOWN", 26.0, 29.0)),
        ("crane (crab)", crane(), 44.0, hold("UP", 0.3, 5.0) + hold("Q", 6.0, 16.0) + hold("UP", 7.0, 14.0) + hold("UP", 18.0, 24.0)
         + hold("LEFT", 19.0, 23.0) + hold("E", 26.0, 36.0) + hold("UP", 27.0, 33.0) + hold("DOWN", 37.0, 43.0)),
        ("tracked", Crawler(), 150.0, n + hold("LEFT", 30.0, 50.0) + hold("SPACE", 70.0, 76.0) + hold("A", 78.0, 93.0)
         + tap("UP", 96.0, 96.5, 97.0, 97.5, 98.0) + hold("RIGHT", 110.0, 125.0) + hold("SPACE", 140.0, 149.0)),
    ]
