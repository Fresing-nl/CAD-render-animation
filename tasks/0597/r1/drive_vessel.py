"""The vessel as a ``Model`` of study 0598's DRIVE-API (v1, section 6) – study 0597, piece R. No Blender.

``VesselModel(preset, reference="pivot")``: study 0312's three-way model (``tools/vessels_proto/drive.py``), set by a
preset's few numbers (``vessels_proto/presets.py``: top / cruise speed, time to cruise, crash-stop distance, tactical
diameter, spin rate, sideways speed, DP), rewritten behind the note's interface:

    du/dt = a (go * u_top^2 - u|u|)                 ahead;   astern: a (go * c_astern - u|u|)
    T_r dr/dt + r = steer * u / R  +  spin * w_spin * share(u)       R = half the tactical diameter
    T_v dv_m/dt + v_m = side * v_side - drift * r * L / 2            v_m = sideways speed at midship

* ``a`` from the time to 90 % of the cruise speed (tanh law, as 0312); ``c_astern`` so that a crash stop from cruise
  (go = -1 at once) stops in the preset's ``stop_lengths`` x L (0312's model did not use that number: its astern was
  60 % of ahead).
* **Reference point** (the note's section 3): the state's (x, y) is the reference point; ``reference="pivot"`` puts it
  ``drift * L / 2`` ahead of midship – the point whose sideways speed is zero in a steady turn (a ship's pivot point,
  0.375 L from the bow here), ``"midship"`` at the middle. ``v`` in the state = the sideways speed AT the reference
  point (v_m + r * x_ref).
* ``Space`` (controls.stop): a crash stop (full astern until the speed is under 0.2 m/s), then – when the kind has DP
  (``can_hold``) – hold that place and heading (a PID on place and heading through go / side / spin; no current read:
  the integral takes it out). Without DP the lever is 0 and the vessel lies still (drifts with the current).
* ``pilot`` = 0312's line-of-sight follower, but on the **course over the ground** (it is told the current in its
  ``Target``) so it keeps the path in a current with a crab angle; helm and thrusters share the yaw at low speed.
  With a heading channel (``heading_off``) it steers the heading and moves the vessel on its thrusters.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from drive_standin import Controls, Limits, State  # noqa: E402

KNOT = 0.514444
ASTERN_SHARE = 0.55     # round 2: top speed astern / ahead (my number; real ships 0.5-0.7)
HOLD_SURGE = 0.3        # round 2: DP's surge capacity as a share of top speed (my number)
STAND = 0.02            # m/s: below this, with the lever at 0 and no current work, the vessel stands still
LIN_SHARE = 0.1         # round 2: the hull's low-speed (linear) drag, b = LIN_SHARE * a * u_cruise (my number) – the
                        # same at every lever, so coasting ends in tens of minutes, not hours
SUB_STEP = 0.02         # s: the model's own largest step
HOLD_KP, HOLD_KI = 0.15, 0.01   # DP: m/s per m, m/s per m s (stable with the 4 s / 3 s speed lags)
DRIFT = 0.25            # 0312's drift: v_m = -DRIFT r L/2 in a steady turn
FULL_HELM_DEG = 35.0    # a rudder's usual full helm (for the report: share of full helm -> degrees)


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class VesselModel:
    kind = "vessel"
    speed_unit = "kn"
    follows = "piloted"

    def __init__(self, preset, reference: str = "pivot"):
        p = self.preset = preset
        if getattr(p, "towed_by", "") or p.speed_max <= 0:
            # round-2 fault 7: a barge has no engine – it is towed (FOR-0598 point 12), never a driven kind
            raise ValueError(f"{p.name} has no engine of its own (towed by {getattr(p, 'towed_by', '') or 'another vessel'}"
                             f"): it cannot be driven.")
        self.length = p.length
        self.u_top = max(p.speed_max, 0.5) * KNOT
        self.u_cruise = max(p.speed_cruise, 0.5) * KNOT
        self.a = math.atanh(0.9) / (self.u_cruise * max(p.accel_s, 1.0))
        d_stop = max(p.stop_lengths, 0.1) * p.length
        # crash stop from cruise with go = -1: distance = ln(1 + u0^2 / c) / (2 a)  ->  c
        self.b = LIN_SHARE * self.a * self.u_cruise
        # c_astern = the astern THRUST (in units of a * speed^2) – calibrated so a crash stop from cruise takes the
        # preset's stopping distance with the drag below (bisection; round 1 had a closed form without b)
        self._stop_u = np.linspace(0.0, self.u_top * 1.2, 241)
        lo, hi = 1e-6, 1e4
        for _ in range(80):
            mid = math.sqrt(lo * hi)
            if self._crash(mid, self.u_cruise) > d_stop:
                lo = mid
            else:
                hi = mid
        self.c_astern = math.sqrt(lo * hi)
        self._stop_d = np.array([self._crash(self.c_astern, u) for u in self._stop_u])
        # round-2 fault 2: the top speed astern is its own number, ASTERN_SHARE of ahead (my number, typical 0.5-0.6),
        # never more than the astern thrust gives with the ahead drag; the hull's drag astern a_rev >= a.
        self.u_reverse = min(ASTERN_SHARE * self.u_top, math.sqrt(self.c_astern))
        self.a_rev = max(self.a, (self.a * self.c_astern - self.b * self.u_reverse) / self.u_reverse ** 2)
        ar, b, ac = self.a_rev, self.b, self.a * self.c_astern       # the speed it really reaches astern
        self.u_reverse = (-b + math.sqrt(b * b + 4 * ar * ac)) / (2 * ar)
        self.R = max(p.turn_diameter, 0.1) * p.length / 2
        self.t_r = 0.15 * p.length / self.u_cruise + 1.5
        self.t_v = 3.0
        self.w_spin = math.radians(p.spin_deg_s)
        self.v_side = p.side_knots * KNOT
        self.dp = p.dp != "none"
        # round-2 fault 3: what DP can hold against (m/s through the water): beam = the side thrusters' speed, ahead /
        # astern HOLD_SURGE of top speed (my number). Above it the vessel says "cannot hold" and drifts.
        self.hold_surge = HOLD_SURGE * self.u_top if self.dp else 0.0
        self.hold_beam = self.v_side if self.dp else 0.0
        self.hold_limit_kn = (self.hold_surge / KNOT, self.hold_beam / KNOT)
        self.x_ref = DRIFT * p.length / 2 if reference == "pivot" else 0.0
        self.reference = (self.x_ref, 0.0, 0.0)          # in the vessel's frame from midship on the waterline
        self.axes = {"go": {"behaviour": "lever", "notch": 0.1, "held_rate": 0.4},
                     "steer": {"behaviour": "return", "rate": 2.0, "return_rate": 1.0}}
        if self.v_side > 0:
            self.axes["side"] = {"behaviour": "hold"}
        if self.w_spin > 0:
            self.axes["spin"] = {"behaviour": "hold"}

    # ------------------------------------------------------------------ protocol
    def start(self, x, y, heading, u=0.0) -> State:
        return State(x, y, heading, u, 0.0, 0.0, 0.0, {"vm": 0.0, "mode": "drive"})

    def _share(self, u):
        return 1.0 if self.w_spin <= 0 else max(0.25, 1.0 - abs(u) / self.u_cruise)

    def limits(self, u: float) -> Limits:
        u = abs(u)
        yaw = u / self.R + self.w_spin * self._share(u)
        return Limits(r_min=u / yaw if yaw > 0 else math.inf, yaw_max=yaw, steer_rate=2.0 / self.R,
                      acc=self.a * max(self.u_top ** 2 - u * u, 0.0) + self.b * max(self.u_top - u, 0.0),
                      dec=self.a * (self.c_astern + u * u) + self.b * u,
                      u_max=self.u_top, u_reverse=self.u_reverse,
                      v_side=self.v_side, can_spin=self.w_spin > 0, can_reverse=True, can_hold=self.dp)

    def _crash(self, c, u0, n=200):
        """Crash-stop distance from u0 with astern thrust c: integral of u du / (a c + a u^2 + b u) (Simpson)."""
        if u0 <= 0:
            return 0.0
        uu = np.linspace(0.0, u0, 2 * n + 1)
        f = uu / (self.a * c + self.a * uu * uu + self.b * uu)
        w = np.ones_like(uu); w[1:-1:2] = 4; w[2:-1:2] = 2
        return float((u0 / (2 * n)) / 3 * (w * f).sum())

    def stop_distance(self, u: float) -> float:
        """Crash-stop distance (m) from speed u (go = -1 at once)."""
        return float(np.interp(max(u, 0.0), self._stop_u, self._stop_d))

    def lookahead(self) -> float:
        return max(1.2 * self.length, 15.0)

    def step(self, s: State, c: Controls, dt: float) -> State:
        """Pure and deterministic. Round-2 fault 7: the axes are clamped to -1 … 1 (NaN = 0) and a long dt is cut into
        sub-steps <= SUB_STEP inside, so any caller's step is stable."""
        cl = lambda v: 0.0 if not math.isfinite(v) else max(-1.0, min(1.0, float(v)))   # noqa: E731
        c = Controls(cl(c.go), cl(c.steer), cl(c.side), cl(c.spin), stop=c.stop, fine=c.fine)
        n = max(1, math.ceil(dt / SUB_STEP - 1e-9))
        for _ in range(n):
            s = self._step1(s, c, dt / n)
        return s

    def _step1(self, s: State, c: Controls, dt: float) -> State:
        own = dict(s.own)
        go, steer, side, spin = c.go, c.steer, c.side, c.spin
        if c.stop:
            own["mode"] = "stopping"
        moved = abs(steer) > 0.05 or abs(side) > 0.05 or abs(spin) > 0.05
        if own.get("mode") == "stopping":
            # round-2 fault 4: full astern right down to standstill (the preset's crash stop), then stand
            if s.u > STAND:
                go, steer, side, spin = -1.0, 0.0, 0.0, 0.0
            elif s.u < -STAND:
                go, steer, side, spin = 1.0, 0.0, 0.0, 0.0
            else:
                own["mode"] = "hold" if self.dp else "idle"
                own["hold"] = (s.x, s.y, s.heading) if self.dp else None
                own["ix"] = own["iy"] = 0.0
                own["lever0"] = go
        if own.get("mode") in ("hold", "idle") and (abs(go - own.get("lever0", 0.0)) > 0.05 or moved):
            own["mode"], own["hold"] = "drive", None                  # the person takes over again
        cmd_u = cmd_v = cmd_r = None
        if own.get("mode") == "hold" and own.get("hold"):
            hx, hy, hp = own["hold"]
            ex, ey = hx - s.x, hy - s.y
            ch, sh = math.cos(s.heading), math.sin(s.heading)
            bx, by = ch * ex + sh * ey, -sh * ex + ch * ey                  # the place error in the vessel's frame
            kp, ki = HOLD_KP, HOLD_KI
            # the integral may grow up to what the thrusters can do (round-2 fault 3: it was capped at 0.12 m/s)
            ix_max, iy_max = self.hold_surge / ki, self.hold_beam / ki
            own["ix"] = max(-ix_max, min(ix_max, own["ix"] + bx * dt))
            own["iy"] = max(-iy_max, min(iy_max, own["iy"] + by * dt))
            raw_u, raw_v = kp * bx + ki * own["ix"], kp * by + ki * own["iy"]
            cmd_u = max(-self.hold_surge, min(self.hold_surge, raw_u))
            cmd_v = max(-self.hold_beam, min(self.hold_beam, raw_v))
            # cannot hold: the thrusters are at their limit and the place is more than 1/10 of a length off
            own["cannot_hold"] = (math.hypot(bx, by) > 0.1 * self.length
                                  and (abs(raw_u) > self.hold_surge or abs(raw_v) > self.hold_beam))
            cmd_r = max(-self.w_spin, min(self.w_spin, 0.3 * _wrap(hp - s.heading)))
        elif own.get("mode") == "idle":
            go = 0.0
        if cmd_u is not None:                                            # what DP asks of the thrusters, as axes
            own["applied"] = (max(-1.0, min(1.0, cmd_u / self.u_top)),
                              0.0, cmd_v / self.v_side if self.v_side else 0.0,
                              cmd_r / self.w_spin if self.w_spin else 0.0)
        else:
            own["applied"] = (go, steer, side, spin)
        # surge
        # round-2 faults 1 + 2: thrust (by the lever) minus the hull's drag (by the speed only, the same at every lever,
        # continuous through go = 0). Astern thrust = the crash stop's; drag astern a_rev sets the top speed astern.
        if cmd_u is not None:
            du = (cmd_u - s.u) / 4.0
        else:
            thrust = go * (self.a * self.u_top ** 2 + self.b * self.u_top) if go >= 0 else self.a * go * self.c_astern
            drag = (self.a if s.u >= 0 else self.a_rev) * s.u * abs(s.u) + self.b * s.u
            du = thrust - drag
        u = s.u + du * dt
        if cmd_u is None and own.get("mode") in ("idle", "stopping") and abs(u) <= STAND and go == 0.0:
            u = 0.0                                                    # stands (fault 4: no creep after Space)
        # yaw
        r_cmd = cmd_r if cmd_r is not None else steer * u / self.R + spin * self.w_spin * self._share(u)
        r = s.r + (r_cmd - s.r) * dt / self.t_r
        # sway at midship
        v_cmd = (cmd_v if cmd_v is not None else side * self.v_side) - DRIFT * r * self.length / 2
        vm = own.get("vm", 0.0)
        vm = vm + (v_cmd - vm) * dt / self.t_v
        own["vm"] = vm
        v = vm + r * self.x_ref                                          # at the reference point
        hd = s.heading + r * dt
        ch, sh = math.cos(hd), math.sin(hd)
        return State(s.x + (u * ch - v * sh) * dt, s.y + (u * sh + v * ch) * dt, hd, u, v, r, s.t + dt, own)

    def pilot(self, s: State, tgt) -> Controls:
        if s.own.get("mode") != "drive" or tgt.end or tgt.to_end <= self.stop_distance(s.u) + 0.01 * self.length:
            return Controls(0.0, 0.0, 0.0, 0.0, stop=s.own.get("mode") == "drive")
        fx, fy = tgt.flow
        ch, sh = math.cos(s.heading), math.sin(s.heading)
        gx, gy = s.u * ch - s.v * sh + fx, s.u * sh + s.v * ch + fy        # over the ground
        want = math.atan2(tgt.ahead[1] - s.y, tgt.ahead[0] - s.x)
        if tgt.heading_off:
            psi_d = tgt.path_heading + tgt.heading_off
            err = _wrap(psi_d - s.heading)
        else:
            # keep the course over the ground on the line of sight (crab into a current by itself)
            course = math.atan2(gy, gx) if math.hypot(gx, gy) > 0.3 else s.heading
            err = _wrap(want - course)
        ym = self.limits(s.u).yaw_max
        r_need = max(-ym, min(ym, 1.6 * err))                            # 0312: 1.6 rad/s per rad
        helm_rate = abs(s.u) / self.R
        steer = max(-1.0, min(1.0, r_need / helm_rate)) if helm_rate > 1e-4 else 0.0
        rest = r_need - steer * helm_rate
        spin = max(-1.0, min(1.0, rest / (self.w_spin * self._share(s.u)))) if self.w_spin > 0 else 0.0
        # speed: the planned speed over the ground on the path -> the speed through the water ahead
        # round-2 fault 5: the speed triangle. Wanted over the ground: tgt.speed along the line of sight; through the
        # water = that minus the flow; the vessel crabs (heading along it) and goes |that| through the water.
        wx, wy = tgt.speed * math.cos(want) - fx, tgt.speed * math.sin(want) - fy
        u_t = min(math.hypot(wx, wy), self.u_top)
        if wx * ch + wy * sh < 0 and tgt.speed < math.hypot(fx, fy):
            u_t = -min(math.hypot(wx, wy), self.u_reverse)             # the current is faster: back against it
        side = 0.0
        if tgt.heading_off and self.v_side > 0:
            vx, vy = tgt.speed * math.cos(want) - fx, tgt.speed * math.sin(want) - fy   # wanted through the water
            u_t = vx * ch + vy * sh
            side = max(-1.0, min(1.0, (-vx * sh + vy * ch) / self.v_side))
        if abs(err) > math.radians(60) and self.w_spin <= 0:
            u_t = min(u_t, 0.5 * tgt.speed)
        k = 3.0 / self.u_top                                             # 0312: 0.8 / u_top (too weak to slow)
        if u_t >= 0:
            go = (self.a * u_t * u_t + self.b * u_t) / (self.a * self.u_top ** 2 + self.b * self.u_top) + k * (u_t - s.u)
        else:
            go = -(self.a_rev * u_t * u_t - self.b * u_t) / (self.a * self.c_astern) + k * (u_t - s.u)
        return Controls(max(-1.0, min(1.0, go)), steer, side, spin)

    # ------------------------------------------------------------------ for the bake hook (not the core's)
    def allocate(self, go, steer, side, spin, thrusters):
        """The four axes as the model applied them -> a load (0 … 1) and a jet angle (rad, vessel frame, 0 = to the bow,
        as ``core/vessel_work``) per thruster [(kind, u share, v share)] – the commands the wake / jets draw. A sketch:
        azimuths take go + steer (and side / spin at low speed), shafts go (astern: jet ahead), tunnels side + spin."""
        out = []
        for kind, us, vs in thrusters:
            if kind in ("AZIMUTH", "JET"):
                fx = go                                       # thrust ahead
                fy = side * 0.5 + spin * (0.5 if us > 0 else -0.5)
                fy += -steer * abs(go) * 0.6 * (1 if us < 0 else -1)   # an aft azimuth steers the stern
                load = min(1.0, math.hypot(fx, fy))
                jet = math.atan2(-fy, -fx) if load > 1e-3 else math.pi
            elif kind == "SHAFT":
                load, jet = min(1.0, abs(go)), (math.pi if go >= 0 else 0.0)
            else:                                             # TUNNEL
                f = side + spin * (1 if us > 0 else -1)
                load, jet = min(1.0, abs(f)), (-math.pi / 2 if f >= 0 else math.pi / 2)
            out.append((load, jet))
        return out


    def stern(self, x, y, heading):
        """The stern's middle (the wake starts there) from a track row: L/2 + x_ref behind the reference point."""
        d = self.length / 2 + self.x_ref
        return x - d * math.cos(heading), y - d * math.sin(heading)
