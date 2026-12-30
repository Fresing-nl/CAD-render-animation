"""A ship behind the drive tool (task 0843a, study 0597 C): how each kind of vessel answers her lever, helm and thrusters, how
she stops and holds her place, how she is steered along a line in a current and in wind, and what each of her propellers
then does. No Blender. ``tasks/0843/VESSEL-API.md`` is the note for those who use it.

    model = Vessel(vessel_kinds.BY_KEY["TUG"])          # a drive.Model: Recorder, fit, plan, redrive work with it
    loads, jets = propellers(model, track)              # per frame and thruster, for the wash and the turning parts
    sailed(model, track)                                # core/vessel_track.Track: her middle, for the wake and the waves

All numbers come from the kind (``core/vessel_kinds.py``). SI, radians; ``u`` ahead, ``v`` to port, **through the water**; the core
adds the current to her place. The state's point is her **pivot**, 3/8 of her length from the bow (as ``core/vessel_track.py``):
in a steady turn it does not slip sideways, her middle and stern swing out.

    du/dt = thrust(lever) - a u|u| - b u + wind          a: her time to get going · astern thrust: her stopping way
    T dr/dt = helm x u / R + spin x turn on the spot - r  R: half her turning circle, wider where the pull gets too hard
    Tv dvm/dt = side x sideways speed + leeway - r L / 8 - vm           vm: at her middle

**Keys.** The lever stays where it is put (a share of her full thrust: half the lever is about 0.7 of her top speed), the helm goes
back by itself, sideways and spin work while they are held; both lose strength with speed. **Space** = full astern until she stands,
then a vessel with DP holds that place and heading; one without lies still and drifts with current and wind. Any control takes
over again.

**Wind** pushes her along and to leeward (less when she sails) and turns her across it. Sizes of her house are a guess from her beam.

**Holding** (``_keep``): the speed through the water that takes her back to the place, minus the current, by her real thrust; what
current and wind ask beyond ``hold_surge`` / ``hold_side`` she cannot do: ``cannot_hold``, and she drifts.

**The pilot** steers the way over the ground: along the path, back to it, turned into current and wind by as much as they carry her
off. Slow, a vessel with side thrusters keeps her heading and pushes sideways instead of swinging into the current. She brakes
for the end with one steady pull, by her speed over the ground.
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from . import drive as D, vessel_kinds as VK, vessel_track as VT
from .drive import CALM, Limits, Model, State, Target
from .drive_controls import Axis, Controls

KNOT = VT.KNOT
KIND = "vessel"                  # ``Drive.kind``
LINEAR = 0.1                     # the drag's part that goes with the speed itself, as a share of a x cruise: she does stop in the end
ASTERN = 0.55                    # top speed astern / ahead (own number; ships reach 0.5 – 0.7)
SUB = 0.02                       # s: her own longest step
SWAY_T = 3.0                     # s
SWAY_LAG = SWAY_T / 1.5           # s: her sideways way comes this much after what is wanted, with ``_axes_for``
STAND = 0.02                     # m/s: slower than this she stands
LOST = 0.25                      # what is left of her side and spin thrusters at cruise speed and above
TOUCHED = 0.05                   # a control moved this far takes over from holding
HELM = math.radians(35.0)        # what turns with the helm: an azimuth, a jet, an outboard

# holding her place
HOLD_SURGE = 0.3                 # x top speed: the current from ahead or astern she can hold against (own number)
HOLD_POWER = 0.5                 # of her thrust, to get back to her place
HOLD_KP = 0.12                   # 1/s

# wind
AIR = math.sqrt(1.225 / 1025.0)
HOUSE = (0.25, 0.6)              # her house: share of her length, height in beams (a guess: no kind says it)
SIDE_DRAG = 1.4                  # sideways drag in air / in water
KEEL = 0.5                       # sailing, her hull holds her against the wind: v² + KEEL u v = (her drift lying still)²

# what her propellers show
LOAD_S = 3.0                     # s from nothing to full
SWING = math.radians(18.0)       # rad/s: an azimuth turns round (3 turns a minute)
IDLE = 1e-3


def _unit(v) -> float:
    return 0.0 if not math.isfinite(v) else max(-1.0, min(1.0, float(v)))


def _clip(v: float, most: float) -> float:
    return max(-most, min(most, v))


class Vessel(Model):
    """One vessel. ``kind``: a ``vessel_kinds.Kind``, the app's or the user's own."""

    kind = KIND
    speed_unit = "kn"
    follows = "piloted"

    def __init__(self, kind: VK.Kind):
        if kind.towed_by or min(kind.accel_s, kind.stop_lengths, kind.turn_lengths) <= 0.0:
            raise ValueError(f"{kind.name}: she has no engine of her own, so she cannot be driven. Let another vessel tow her.")
        wrong = VK.problems(kind)
        if wrong:
            raise ValueError(f"{kind.name}: {wrong[0]}")
        k = self.vessel = kind
        self.name, self.length = kind.name, kind.length
        self.u_top, self.cruise_speed = k.top * KNOT, k.cruise * KNOT
        uc = self.cruise_speed
        # from still to CRUISE_SHARE of cruise in accel_s, the lever where she keeps cruise: du/dt = a (uc² - u² + LINEAR uc (uc - u))
        q, c = VK.CRUISE_SHARE, 1.0 + LINEAR
        self.a = math.log((c + q) / ((1.0 - q) * c)) / ((1.0 + c) * uc * k.accel_s)
        self.b = LINEAR * self.a * uc
        self.ahead = self.a * self.u_top ** 2 + self.b * self.u_top            # m/s²: her full thrust
        self.astern = self._astern(k.stop_lengths * k.length)
        self._stop_u = np.linspace(0.0, 1.2 * self.u_top, 241)
        self._stop_d = np.array([self._way(self.astern, u) for u in self._stop_u])
        self.u_back = min(ASTERN * self.u_top, self._steady(self.astern, self.a))
        self.a_back = max(self.a, (self.astern - self.b * self.u_back) / self.u_back ** 2)
        self.radius = k.turn_lengths * k.length / 2.0
        self.pull = VK._hardest(k)[0]                                         # m/s² sideways: a tighter turn is wider at speed
        self.yaw_t = 0.15 * k.length / uc + 1.5
        self.spin_rate = math.radians(k.spin) / 60.0
        self.side_speed = k.side * KNOT
        self.dp = k.dp != "none" and self.side_speed > 0.0 and self.spin_rate > 0.0
        self.hold_surge = HOLD_SURGE * self.u_top if self.dp else 0.0
        self.hold_side = self.side_speed if self.dp else 0.0
        self.x_ref = (0.5 - VT.PIVOT) * k.length
        self.reference = (self.x_ref, 0.0, 0.0)                               # from her middle
        self.axes = {"go": Axis("lever"), "steer": Axis("return")}
        if self.side_speed > 0.0:
            self.axes["side"] = Axis("hold")
        if self.spin_rate > 0.0:
            self.axes["spin"] = Axis("hold")
        self.omega = min(0.5, 1.2 / self.yaw_t)                               # rad/s: how briskly her pilot turns her
        free = max(k.depth - k.draught, 0.0)
        self.leeway = AIR * math.sqrt(SIDE_DRAG * (free + HOUSE[0] * HOUSE[1] * k.beam) / k.draught)

    # ---- her numbers

    def _way(self, thrust: float, u0: float, n: int = 100) -> float:
        """Metres to a standstill from ``u0`` against ``thrust``: the integral of u / (thrust + a u² + b u)."""
        u = np.linspace(0.0, u0, 2 * n + 1)
        f = u / (thrust + self.a * u * u + self.b * u)
        return float(u0 / (6 * n) * (f[0] + f[-1] + 4.0 * f[1::2].sum() + 2.0 * f[2:-1:2].sum()))

    def _astern(self, stop: float) -> float:
        """The astern thrust (m/s²) that stops her from cruise in ``stop`` metres. A stopping way longer than she coasts is none."""
        lo, hi = 1e-7, 100.0
        for _ in range(70):
            mid = math.sqrt(lo * hi)
            lo, hi = (mid, hi) if self._way(mid, self.cruise_speed) > stop else (lo, mid)
        return math.sqrt(lo * hi)

    def _steady(self, thrust: float, a: float) -> float:
        """The speed at which her drag equals ``thrust``."""
        return (-self.b + math.sqrt(self.b * self.b + 4.0 * a * thrust)) / (2.0 * a)

    def _share(self, u: float) -> float:
        return max(LOST, 1.0 - abs(u) / self.cruise_speed)

    def _helm(self, u: float) -> float:
        """rad/s at full helm."""
        w = abs(u)
        return min(w / self.radius, self.pull / w) if w > 0.0 else 0.0

    def limits(self, u: float = 0.0) -> Limits:
        w = abs(u)
        yaw = self._helm(w) + self.spin_rate * self._share(w)
        drag = self.a * w * w + self.b * w
        return Limits(r_min=w / yaw if yaw > 0.0 else 0.0 if self.spin_rate > 0.0 else self.radius, yaw_max=yaw,
                      steer_rate=2.0 / self.radius, acc=max(self.ahead - drag, 0.0), dec=self.astern + drag, u_max=self.u_top,
                      u_reverse=self.u_back, v_side=self.side_speed * self._share(w), can_spin=self.spin_rate > 0.0,
                      can_reverse=True, can_hold=self.dp)

    def stop_distance(self, u: float) -> float:
        """Metres of a crash stop from ``u`` m/s, in still water."""
        return float(np.interp(max(u, 0.0), self._stop_u, self._stop_d))

    # ---- wind

    def _wind(self, heading: float, u: float, v: float, env) -> tuple:
        """(m/s² ahead, m/s of leeway to port, rad/s) of the wind she feels."""
        wx, wy = env.wind
        if wx == 0.0 and wy == 0.0:
            return 0.0, 0.0, 0.0
        c, s = math.cos(heading), math.sin(heading)
        gx, gy = wx - env.flow[0], wy - env.flow[1]
        ahead, port = gx * c + gy * s - u, -gx * s + gy * c - v
        still = self.leeway * abs(port)
        keel = KEEL * abs(u)
        lee = 0.5 * (math.sqrt(keel * keel + 4.0 * still * still) - keel)
        w = math.hypot(ahead, port)
        # it turns her across the wind, more weakly the more way she has
        turn = -ahead * port / max(w, 1e-9) * self.leeway / self.length / (1.0 + abs(u) / max(self.leeway * w, 1e-9)) \
            if w > 1e-9 else 0.0
        return self._drag(self.leeway * ahead), math.copysign(lee, port), turn

    # ---- one step

    def start(self, x, y, heading, u=0.0) -> State:
        return State(x, y, heading, u, 0.0, 0.0, 0.0, {"vm": 0.0, "mode": "drive", "new": True, "lever": 0.0})

    def resume(self, state: State, controls: Controls) -> State:
        s = self.start(state.x, state.y, state.heading, state.u)
        s.v, s.r, s.t = state.v, state.r, state.t
        s.own.update(vm=state.v - state.r * self.x_ref, new=bool(state.own.get("new")), lever=_unit(controls.go))
        for k in ("flow", "wind"):
            if k in state.own:
                s.own[k] = state.own[k]
        return s

    def step(self, s: State, c: Controls, dt: float, env=CALM) -> State:
        c = replace(c, go=_unit(c.go), steer=_unit(c.steer), side=_unit(c.side) if self.side_speed > 0.0 else 0.0,
                    spin=_unit(c.spin) if self.spin_rate > 0.0 else 0.0)
        n = max(1, math.ceil(dt / SUB - 1e-9))
        for i in range(n):
            s = self._step(s, c, dt / n, env)
            if i == 0 and c.stop:
                c = replace(c, stop=False)
        return s

    def _step(self, s: State, c: Controls, dt: float, env) -> State:
        own = dict(s.own)
        u, r, h = s.u, s.r, s.heading
        vm = own.get("vm", s.v - r * self.x_ref)
        mode = own.get("mode", "drive")
        go, steer, side, spin = c.go, c.steer, c.side, c.spin
        ch, sh = math.cos(h), math.sin(h)
        fu, fv = env.flow[0] * ch + env.flow[1] * sh, -env.flow[0] * sh + env.flow[1] * ch
        lies = own.get("new") and u == 0.0
        if lies:
            s = self._lying(s, fu, fv)
            u, vm = s.u, s.v
        push, lee, turned = self._wind(h, u, s.v, env)
        if c.stop and mode != "hold":
            mode, own["lever0"] = "stopping", go
            if self.dp and lies:
                mode, own["hold"] = "hold", (s.x, s.y, h)
        elif mode != "drive" and (abs(go - own.get("lever0", 0.0)) > TOUCHED or max(abs(steer), abs(side), abs(spin)) > TOUCHED):
            mode = "drive"
        if mode == "stopping":
            way = u + fu if self.dp else u                        # DP: until she stands over the ground
            across = s.v + fv if self.dp else s.v
            if own.get("braked") is None:
                own["braked"] = way >= 0.0
            if own["braked"] != "ahead" and (abs(way) <= STAND or (way > 0.0) != own["braked"]):
                own["braked"] = "ahead"                           # that way is off; now what is left sideways
            go = 0.0 if own["braked"] == "ahead" else -1.0 if way > 0.0 else 1.0
            steer = side = spin = 0.0
            if self.side_speed > 0.0:
                steer, side, spin = self._axes_for(u, s.v, s.v - across, 0.0, 0.0, lee, turned)
            if own["braked"] == "ahead" and (self.dp or self.side_speed <= 0.0 or abs(across) <= STAND):
                mode = "settling" if self.dp else "idle"
        if mode != "stopping":
            own.pop("braked", None)
        if mode == "settling":                                    # she stands ahead; the last of her sideways way and turn
            need = max(abs(fu) - self.hold_surge, abs(fv + lee) - self.hold_side)
            own["settled"] = own.get("settled", 0.0) + dt
            if need > 0.0 or own["settled"] > 30.0 or (abs(u + fu) < 0.004 and abs(s.v + fv) < 0.004 and abs(r) < 1e-4):
                mode, own["hold"] = "hold", (s.x, s.y, h)
        if mode in ("settling", "hold"):
            x, y, to = own["hold"] if mode == "hold" else (s.x, s.y, h)
            (go, steer, side, spin), weak = self._keep(s, u, vm + r * self.x_ref, x, y, to if mode == "hold" else None, 0.0, fu, fv,
                                                       push, lee, turned)
            own["cannot_hold"] = weak
        elif mode == "idle":
            go = steer = side = spin = 0.0
        if mode not in ("settling", "hold"):
            own["cannot_hold"] = False
        if mode != "hold":
            own["hold"] = None
        if mode != "settling":
            own.pop("settled", None)
        own.update(mode=mode, lever=c.go, applied=(go, steer, side, spin), new=False, flow=env.flow, wind=env.wind,
                   reverse=mode == "drive" and u < -0.05)
        # ahead, turning, sideways at her middle
        left = self._share(u)
        u1 = u + (self._thrust(go) - self._drag(u) + push) * dt
        if mode == "idle" and abs(u1) <= STAND and push == 0.0:
            u1 = 0.0
        turn = steer * math.copysign(self._helm(u), u) + spin * self.spin_rate * left + turned
        r1 = r + (turn - r) * dt / self.yaw_t
        vm += (side * self.side_speed * left + lee - r1 * self.x_ref - vm) * dt / SWAY_T
        v = vm + r1 * self.x_ref
        own["vm"] = vm
        h1 = h + r1 * dt
        m = h + 0.5 * r1 * dt
        cm, sm = math.cos(m), math.sin(m)
        return State(s.x + (u1 * cm - v * sm) * dt, s.y + (u1 * sm + v * cm) * dt, h1, u1, v, r1, s.t + dt, own)

    def _lying(self, s: State, fu: float, fv: float) -> State:
        """A film that begins with her on her place: she is still over the ground, whatever the current."""
        return replace(s, u=max(-self.u_back, min(self.u_top, -fu)), v=-fv)

    def _thrust(self, go: float) -> float:
        return go * (self.ahead if go >= 0.0 else self.astern)

    def _drag(self, u: float) -> float:
        return (self.a if u >= 0.0 else self.a_back) * u * abs(u) + self.b * u

    # ---- which controls make her do it

    def _lever_for(self, u: float, faster: float, push: float) -> float:
        """The lever that changes her speed by ``faster`` m/s² now."""
        t = faster + self._drag(u) - push
        return _unit(t / (self.ahead if t >= 0.0 else self.astern))

    def _axes_for(self, u, v, want_v, want_r, turn_acc, lee, turned, helm_too=True) -> tuple:
        """(helm, side, spin) for the speed ``want_v`` to port at her pivot and the turn ``want_r`` + ``turn_acc``: what she
        will do is known, so her slowness is taken off."""
        left = self._share(u)
        side = 0.0
        if self.side_speed > 0.0:
            side = _unit((v + 1.5 * (want_v - v) - lee) / (self.side_speed * left))
        turn = want_r + self.yaw_t * turn_acc - turned
        helm, thr = self._helm(u) if helm_too else 0.0, self.spin_rate * left
        spin = _unit(turn / (helm + thr)) * self._slow(u) if thr > 0.0 else 0.0        # slow: both together; under way her helm first
        steer = _unit((turn - spin * thr) / max(helm, 0.02 * self.cruise_speed / self.radius)) if helm_too else 0.0
        if thr > 0.0:
            spin = _unit((turn - steer * helm) / thr)
        return -steer if u < 0.0 else steer, side, spin

    def _keep(self, s: State, u, v, x, y, to, rate, fu, fv, push, lee, turned) -> tuple:
        """((lever, helm, side, spin), too weak?) that bring her to (x, y) and the heading ``to`` (None: she only stops)."""
        ch, sh = math.cos(s.heading), math.sin(s.heading)
        ex, ey = x - s.x, y - s.y
        bx, by = ch * ex + sh * ey, -sh * ex + ch * ey
        near = math.sqrt(0.4 * HOLD_POWER * min(self.ahead, self.astern))
        cu = math.copysign(min(HOLD_KP * abs(bx), near * math.sqrt(abs(bx))), bx) - fu
        cv = HOLD_KP * by - fv
        surge, across = _clip(cu, self.hold_surge or self.u_back), _clip(cv, self.side_speed)
        go = _clip(self._lever_for(u, (surge - u) / 2.0 + s.r * across, push), HOLD_POWER)    # her bow turns, the place does not
        err = D.wrap(to - s.heading) if to is not None else 0.0
        acc = self.omega ** 2 * err + 1.6 * self.omega * (rate - s.r)
        _helm, side, spin = self._axes_for(u, v, across - SWAY_LAG * s.r * surge, s.r, acc, lee, turned, helm_too=False)
        off = math.hypot(bx, by)
        weak = abs(fu) > self.hold_surge or abs(fv + lee) > self.hold_side or \
            (off > 0.1 * self.length and (abs(cu) > self.hold_surge or abs(cv - lee) > self.hold_side))
        return (go, 0.0, side, spin), weak

    # ---- steered by the core

    def turn(self, s: State, heading: float, rate: float, place) -> Controls:
        """A turn on the spot; ``place``: pushes herself back to it meanwhile, None: she only turns, and drifts."""
        flow, wind = s.own.get("flow", (0.0, 0.0)), s.own.get("wind", (0.0, 0.0))
        ch, sh = math.cos(s.heading), math.sin(s.heading)
        push, lee, turned = self._wind(s.heading, s.u, s.v, D.Env(flow, wind))
        to = s.heading + (heading - s.heading)
        fu, fv = flow[0] * ch + flow[1] * sh, -flow[0] * sh + flow[1] * ch
        x, y = place if place is not None else (s.x, s.y)
        (go, steer, side, spin), _weak = self._keep(s, s.u, s.v, x, y, to, rate, fu, fv, push, lee, turned)
        err = heading - s.heading                                             # more than half a turn: the way it was asked
        if abs(err) > math.pi:
            spin = math.copysign(1.0, err)
        return Controls(go, steer, side, spin) if place is not None else Controls(spin=spin)

    def lookahead(self) -> float:
        return max(1.2 * self.length, 15.0)

    def preview(self, s: State) -> float:
        """m ahead at which her pilot wants to know how the path bends: her turn comes that much later."""
        return math.hypot(s.u, s.v) * self.yaw_t

    def _nose(self, ahead: float, across: float, fx: float, fy: float) -> float:
        """How far off the path she must point to go (``ahead``, ``across``) m/s over the ground, seen along the path, while
        (fx, fy) carries her. Never more than about 80°: a current that takes her on faster than she wants to go is met with
        her engine astern."""
        a, b = ahead - fx, across - fy
        off = math.atan2(b, max(a, 0.2 * math.hypot(fx, fy), 1e-3))
        if self.side_speed > 0.0:                                 # what her side thrusters can do she need not turn for
            w = math.hypot(a, b)
            push = 0.7 * self.side_speed * self._slow(w)
            off = math.copysign(max(abs(off) - math.asin(min(push / max(w, 1e-6), 1.0)), 0.0), off)
        return off

    def _yielding(self, nose: float, now: float, a: float, b: float, share: float) -> float:
        """Her bow where it was asked, or as near to it as her side thrusters allow: (a, b) m/s through the water it must be,
        seen along the path. What they cannot do her main propellers do, ahead or astern – whichever her bow (``now``) is nearer to."""
        w, most = math.hypot(a, b), 0.95 * self.side_speed * share
        way = math.atan2(b, a)
        diff = D.wrap(nose - way)
        if w * abs(math.sin(diff)) <= most:
            return nose
        room = math.asin(min(most / w, 1.0))
        return way + math.copysign(room if abs(D.wrap(now - way)) <= math.pi / 2.0 else math.pi - room, diff)

    def _slow(self, u: float) -> float:
        """1 … 0: how much her side thrusters steer her; from 0.4 x cruise speed on her helm does."""
        return max(0.0, 1.0 - abs(u) / (0.4 * self.cruise_speed))

    def pilot(self, s: State, tgt: Target) -> Controls:
        if s.own.get("mode", "drive") != "drive":
            return Controls()
        ch, sh = math.cos(s.heading), math.sin(s.heading)
        fx, fy = tgt.flow
        fu, fv = fx * ch + fy * sh, -fx * sh + fy * ch
        if s.own.get("new") and s.u == 0.0:
            s = self._lying(s, fu, fv)
        gu, gv = s.u + fu, s.v + fv                                           # over the ground
        cp, sp = math.cos(tgt.path_heading), math.sin(tgt.path_heading)
        cd, sd = cp * ch + sp * sh, sh * cp - ch * sp                         # her bow in the path's directions
        along = gu * cd - gv * sd
        past = 0.0
        if tgt.end:
            past = (s.x - tgt.nearest[0]) * cp + (s.y - tgt.nearest[1]) * sp if tgt.to_end <= 0.02 else 0.0
            near = along <= 0.05 or (along * along < 0.014 * self.length * self.astern if self.dp else tgt.to_end <= 0.02)
            if near and past < max(0.02 * self.length, 0.5):
                return Controls(stop=True)
        push, lee, turned = self._wind(s.heading, s.u, s.v, D.Env(tgt.flow, tgt.wind))
        slides = self.side_speed > 0.0
        given = slides and bool(tgt.heading_off)
        # how fast along the path: she brakes with one steady pull
        speed, left, soft, slowing, braking = tgt.speed, math.inf, 0.5 * min(self.astern, 1.5 * self.ahead), 0.0, 0.0
        soft = max(soft - 0.7 * max(push * cd, 0.0), 0.3 * soft)              # the wind pushes on
        if math.isfinite(tgt.to_end):
            left = max(tgt.to_end, 0.02)
            speed = min(speed, math.sqrt(2.0 * soft * left) + 0.03)
            if along > 0.03:                                                  # what brings her to a stop just there
                need = (along - 0.03) ** 2 / (2.0 * left)
                braking = max(0.0, min(1.0, (need / soft - 0.6) / 0.3))
                slowing = braking * min(need, 0.9 * (self.astern + self._drag(max(s.u, 0.0))))
            if past > 0.0:                                                    # too far, with a current behind her: back she goes
                speed, braking, slowing = -min(math.sqrt(soft * past), 0.2 * self.cruise_speed), 0.0, 0.0
        # and across it, back to the path
        off = -(s.x - tgt.nearest[0]) * sp + (s.y - tgt.nearest[1]) * cp
        reach = max(0.8 * self.length, 2.5 * self.yaw_t * abs(along), 4.0)
        across = -min(max(along, 0.0), abs(speed)) * _clip(off / reach, 1.5)
        if slides:
            beside = -_clip(0.05 * off, 0.4 * self.side_speed) * (self._slow(s.u) if not given else self._share(s.u))
            across = beside if abs(beside) > abs(across) else across
        # what carries her, along and across the path
        px, py = fx * cp + fy * sp - sd * lee, -fx * sp + fy * cp + cd * lee
        turn, stopping = tgt.bend * max(along, 0.0), 0.0
        if given:
            nose = tgt.heading_off
            cn, sn = math.cos(nose), math.sin(nose)                           # no faster than her side thrusters take her
            if abs(sn) > 1e-6:
                if past <= 0.0 and left < math.inf:
                    easy = min(soft, 0.1 * self.side_speed / abs(sn))
                    if speed >= math.sqrt(2.0 * easy * left) + 0.03:
                        speed, stopping = math.sqrt(2.0 * easy * left) + 0.03, easy
                speed = min(speed, max((0.8 * self.side_speed * self._share(s.u) + math.copysign(1.0, sn)
                                         * (px * sn - py * cn)) / abs(sn),
                                       min(0.3 * tgt.speed, 0.5 * self.side_speed)))
            nose, rate = self._yielding(nose, D.wrap(s.heading - tgt.path_heading - (math.pi if tgt.astern else 0.0)), speed - px, across - py,
                                       self._share(s.u)), turn
        else:
            going = max(along, 0.5 * speed, 0.0)
            nose = self._nose(going, across, px, py)
            rate = turn
            if px or py:                                                      # the bend turns the current too
                d, e = 0.02, 0.02 * self.cruise_speed
                rate += turn * (self._nose(going, across, px + d * py, py - d * px) - self._nose(going, across, px - d * py,
                                                                                               py + d * px)) / (2.0 * d)
                rate -= slowing * (self._nose(going + e, across, px, py) - self._nose(going, across, px, py)) / e
        back = math.pi if tgt.astern else 0.0
        err = D.wrap(tgt.path_heading + nose + back - s.heading)
        rate = _clip(rate, self.limits(s.u).yaw_max)
        acc = self.omega ** 2 * err + 1.6 * self.omega * (rate - s.r)
        # through the water, in her own directions
        wx, wy = speed - (fx * cp + fy * sp), across - (-fx * sp + fy * cp)
        want_u, want_v = wx * cd + wy * sd, -wx * sd + wy * cd
        if given:
            if abs(cd) > 0.5:                                                 # sideways no sooner than ahead: she keeps to the path
                want_v += (speed - max(min(speed, (gu - across * sd) / cd), 0.0)) * sd
            want_v += SWAY_LAG * stopping * sd
        if not given and past <= 0.0:                                         # turning round she does not set off the wrong way
            want_u = min(want_u, max(-fu, 0.0)) if tgt.astern else max(want_u, min(-fu, 0.0))
            if not self.spin_rate and abs(err) > math.radians(60.0):          # she needs way on her to turn
                want_u = math.copysign(max(abs(want_u), 0.3 * min(tgt.speed, self.cruise_speed)), -1.0 if tgt.astern else 1.0)
        want_u = max(-self.u_back, min(self.u_top, want_u))
        brisk = max(3.0 * self.ahead / self.u_top, 0.12)
        faster = (1.0 - braking) * brisk * (want_u - s.u) + braking * brisk * (across - gu * sd - gv * cd) * sd - slowing * cd
        steer, side, spin = self._axes_for(s.u, s.v, want_v, s.r, acc, lee, turned)
        use = 1.0 if given else min(2.0 * self._slow(s.u), 1.0) if slides else 0.0
        return Controls(self._lever_for(s.u, faster, push), steer, _clip(side, use), spin)


# =====================================================================================================================
# what her propellers do
# =====================================================================================================================

def places(kind: VK.Kind) -> list:
    """(kind, m ahead of her middle, m to port, m diameter) of every propeller."""
    return [(t.kind, t.ahead * kind.length / 2.0, t.port * kind.beam / 2.0, t.diameter) for t in kind.thrusters]


def _signed_square(a):
    return a * np.abs(a)


def pushes(kind: VK.Kind, go, steer, side, spin) -> np.ndarray:
    """The controls as applied (numbers or arrays) -> how hard each propeller pushes her, n x thrusters x 2 (ahead, to port),
    as shares of its own full thrust. ``go`` is a share of thrust; ``side`` and ``spin`` are shares of a speed, and that takes
    the square of it."""
    go, steer, side, spin = (np.atleast_1d(np.asarray(a, float)) for a in np.broadcast_arrays(go, steer, side, spin))
    side, spin = _signed_square(side), _signed_square(spin)
    T = kind.thrusters
    out = np.zeros((len(go), len(T), 2))
    main = [t.kind != "TUNNEL" and (t.ahead < 0.0 or not any(q.kind != "TUNNEL" and q.ahead < 0.0 for q in T)) for t in T]
    across = [t.kind in ("TUNNEL", "AZIMUTH") for t in T]                 # these can push her sideways
    bow = sum(t.kw * t.ahead for t, a in zip(T, across) if a and t.ahead > 0.0)
    stern = sum(-t.kw * t.ahead for t, a in zip(T, across) if a and t.ahead < 0.0)
    pair = [t.port != 0.0 and t.kind != "TUNNEL" for t in T]                # these can work against each other
    lever = sum(t.kw * abs(t.port) for t, p in zip(T, pair) if p) * kind.beam
    for i, t in enumerate(T):
        f = out[:, i]
        if main[i]:
            swing = HELM * steer if t.kind != "SHAFT" else 0.0            # a propeller on a shaft has a rudder behind it
            f[:, 0], f[:, 1] = go * np.cos(swing), -go * np.sin(swing)
        if bow > 0.0 and stern > 0.0:                                     # both ends push alike: sideways alone does not turn her
            if across[i]:
                f[:, 1] += side * min(1.0, (stern / bow) if t.ahead > 0.0 else (bow / stern)) + spin * math.copysign(1.0, t.ahead)
            continue
        inner = -1.0 if t.port > 0.0 else 1.0                             # to turn her to port: starboard ahead, port astern
        if bow > 0.0:                                                     # only at the bow: the pair at the stern keeps her straight
            if across[i]:
                f[:, 1] += side + spin
            elif pair[i]:
                f[:, 0] += inner * (spin - side * min(1.0, bow * kind.length / lever))
        elif t.kind != "SHAFT":                                           # only at the stern: they push together past her middle
            if pair[i]:
                walk = math.atan2(abs(t.port) * kind.beam, abs(t.ahead) * kind.length)
                f[:, 0] += inner * side * math.cos(walk)
                f[:, 1] += side * math.sin(walk)
            if t.kind == "AZIMUTH":
                f[:, 1] -= spin
            elif pair[i]:
                f[:, 0] += inner * spin
        elif pair[i]:
            f[:, 0] += inner * spin
    size = np.linalg.norm(out, axis=2, keepdims=True)
    return out / np.maximum(size, 1.0)


def propellers(model: Vessel, track, start=None) -> tuple:
    """``track``: a ``drive_plan.Track`` (or anything with ``ap_go`` … ``ap_spin`` and ``fps``) -> (loads, jets), frames x
    thrusters, in the order of ``kind.thrusters``: 0 … 1 and the way the **water** goes, rad in her own frame (0 = to the bow), as
    ``vessel_work.Command``. A load comes and goes in 3 s, an azimuth swings round; a tunnel, a shaft or a jet turns its push
    round through nothing. ``start``: the (loads, jets) of the frame before (None: she has been doing this for long)."""
    f = pushes(model.vessel, track.ap_go, track.ap_steer, track.ap_side, track.ap_spin)
    want = np.sqrt(np.linalg.norm(f, axis=2))                                      # turns a minute go with the root of the thrust
    way = np.arctan2(-f[..., 1], -f[..., 0])
    n, k = want.shape
    loads, jets = np.zeros((n, k)), np.zeros((n, k))
    dt = 1.0 / track.fps
    for i, t in enumerate(model.vessel.thrusters):
        rest = math.pi / 2.0 if t.kind == "TUNNEL" else math.pi
        W, A = want[:, i].tolist(), way[:, i].tolist()
        idle = [w < IDLE for w in W]
        if t.kind == "AZIMUTH":
            first = next((a for a, q in zip(A, idle) if not q), rest)
            load, jet = (W[0], first if not idle[0] else rest) if start is None else (float(start[0][i]), float(start[1][i]))
            for j in range(n):
                if j or start is not None:
                    turn = 0.0 if idle[j] else D.wrap(A[j] - jet)
                    jet += _clip(turn, SWING * dt)
                    aim = W[j] * max(0.0, math.cos(D.wrap(A[j] - jet))) if not idle[j] else 0.0      # no push the wrong way
                    load += _clip(aim - load, dt / LOAD_S)
                loads[j, i], jets[j, i] = load, D.wrap(jet)
            continue
        # one line it pushes along (a jet and an outboard swing with the helm): a load with a sign
        sign = [1.0 if math.cos(a - rest) >= 0.0 else -1.0 for a in A]
        lean = [0.0 if q or t.kind in ("TUNNEL", "SHAFT") else _clip(D.wrap(a - rest - (0.0 if g > 0.0 else math.pi)), HELM)
                for a, g, q in zip(A, sign, idle)]
        if start is None:
            load, tilt = W[0] * sign[0], lean[0]
        else:
            back = math.cos(start[1][i] - rest) < 0.0
            load = float(start[0][i]) * (-1.0 if back else 1.0)
            tilt = _clip(D.wrap(float(start[1][i]) - rest - (math.pi if back else 0.0)), HELM)
        for j in range(n):
            if j or start is not None:
                load += _clip(W[j] * sign[j] - load, dt / LOAD_S)
                tilt += _clip(lean[j] - tilt, 2.0 * SWING * dt)
            loads[j, i] = abs(load)
            jets[j, i] = D.wrap(rest + tilt + (0.0 if load >= 0.0 else math.pi))
    return loads, jets


def commands(model: Vessel, track) -> list:
    """``propellers`` as one ``vessel_work.Command`` per frame."""
    from . import vessel_work as VW
    loads, jets = propellers(model, track)
    return [VW.Command(max(float(u), 0.0) / KNOT, a, b) for u, a, b in zip(track.u, loads.tolist(), jets.tolist())]


# =====================================================================================================================
# to and from her middle, and which vessels can be driven
# =====================================================================================================================

def middle(model: Vessel, x, y, heading) -> tuple:
    """Her middle from her pivot (numbers or arrays)."""
    return x - model.x_ref * np.cos(heading), y - model.x_ref * np.sin(heading)


def pivot(model: Vessel, x, y, heading) -> tuple:
    """Her pivot – the drive's place – from her middle."""
    return x + model.x_ref * np.cos(heading), y + model.x_ref * np.sin(heading)


def sailed(model: Vessel, track) -> VT.Track:
    """A planned drive as ``vessel_track.Track`` – her middle, her way through the water –, for the wake (``core/wake.py``) and
    the waves she meets (``vessel_motion.ride_trip``)."""
    x, y = middle(model, track.x, track.y, track.heading)
    out = VT.from_places(track.t, x, y, track.heading)
    out.u, out.v, out.r = track.u.copy(), track.v - model.x_ref * track.r, track.r.copy()
    out.px, out.py, out.off = track.x.copy(), track.y.copy(), track.off.copy()
    return out


def drivable(kinds=VK.KINDS) -> list:
    """The kinds with an engine of their own."""
    return [k for k in kinds if not k.towed_by and k.accel_s > 0.0]


def register(own=()) -> None:
    """Puts the vessels in the list of what can be driven (``core/drive_models.py``), a preset per kind's name; ``own``: the user's
    kinds. **Not done when this file is read**: the drive panel would offer ships on land before the sea is their ground
    (0843b calls it when it is)."""
    from . import drive_models
    by_name = {k.name: k for k in [*drivable(), *drivable(own)]}
    drive_models.register(KIND, lambda preset: Vessel(by_name[preset]), "Vessel", tuple(by_name))
