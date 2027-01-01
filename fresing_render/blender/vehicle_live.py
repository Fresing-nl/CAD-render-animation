"""The wheels of a vehicle move while somebody drives it (task 0916b): what ``drive_live.Live`` asks about the thing it drives when that is a
**vehicle on its wheels** (``vehicle_rig.py``). The sums: ``core/vehicle_live.py`` – those of Build (``vehicle_ride.ride``,
``vehicle_drive.turn_wheels``) carried on from picture to picture –, so the film shows what was seen.

``of(live)`` = its ``Wheels``, or None. ``go`` after every step of the drive, ``place`` = where the vehicle's thing stands on its springs (None: as
the drive itself has it), ``shown`` puts the joints' values into the model or, for a stand-in, a matrix per group of parts. Nothing is keyed and
nothing is made; ``put_back`` gives every joint the value it had.
"""

from __future__ import annotations

import math
import time

import numpy as np

from ..core import drive_car
from ..core import vehicle_ground as VG
from ..core import vehicle_live as L
from ..core import vehicle_ride as R
from ..core import vehicle_rig as V
from ..core import vehicle_tyres as VT
from . import animation, joints, logic
from . import vehicle_drive as VD
from . import vehicle_ride as RD
from . import vehicle_rig as VR

BEFORE = 20.0                       # s of the old drive it goes through again when a stretch of it is driven again
STATS: dict = {}


def of(live):
    """The wheels of what ``live`` drives, or None: no vehicle on its wheels, or several in one."""
    scene, ob = live.scene, live.ob
    if live.kind == "tracked":
        return Tracks.of(live)
    if len(RD.vehicles_of(scene, ob)) != 1 or live.kind not in VD.KINDS:
        return None
    rig = VD.vehicle_of(scene, ob)
    return Wheels(live, rig) if rig is not None else None


class Wheels:
    def __init__(self, live, rig):
        t0 = time.perf_counter()
        self.live, self.rig = live, rig
        scene = live.scene
        sp = self.sp = VR.spec(rig)
        js = {k: j for k, j in VR.joints_of(scene, rig).items() if j.motion is not None}
        W = np.linalg.inv(live.home)
        self.home = np.array(logic.world(rig.top), float) @ np.array(VR.frame(rig), float)      # the vehicle's frame where the thing stood
        self.C = live.home @ self.home                                 # ... as the thing carries it
        self.inv = np.linalg.inv(self.C)
        self.size = VD._size(rig)
        self.hand = -1.0 if np.linalg.det(self.home[:3, :3]) < 0.0 else 1.0
        # ---- its joints: those somebody else leads are left alone
        self.js = {k: j for k, j in js.items() if not j.follows}
        self.limit = {k: joints.limits(j) for k, j in self.js.items()}
        self.was = {k: joints.get_value(j) for k, j in js.items()}      # all values as it stood, wheels turned forward counted +
        self.sign = {k: VR.roll_sign(j) if k.endswith(".roll") else 1.0 for k, j in js.items()}
        plan = self.plan = VD._plan(rig)
        st = [(V.key(i, s, "roll"), V.radius(d)) for i, s, d in V.stations(sp) if V.key(i, s, "roll") in self.js]
        self.roll = L.LiveRoll(plan, [k for k, _r in st], [r for _k, r in st])
        self.first = np.array([self.was[k] * self.sign[k] for k, _r in st])
        self.steers = "steer" in self.js and V.steer_base(sp) >= 1e-6
        self.crabs = "crab" in self.js
        self.base, self.most, self.crab_most = V.steer_base(sp), V.largest_steer(sp), V.crab_most(sp)
        m = live.model
        self.slips = not isinstance(m, drive_car.Wheeled)
        if self.steers and self.slips:       # (as Build does it: its own axles all the same)
            from ..core import drive_models
            try:
                m = VD._own(sp, rig.name, drive_models.make(VD.kind_of(rig) or "car", ""), live.numbers, self.size)
            except ValueError:
                self.steers = False
        self.model = m
        # ---- its springs
        self.ride = None
        G = W @ self.C
        size = np.linalg.norm(G[:3, :3], axis=0)
        if (live.own.ride == "LEAN" and live.kind in RD.KINDS and not R.why_not(sp) and np.abs(size - 1.0).max() <= 2e-3
                and self.hand > 0.0):
            climb = live.climb
            shapes: dict = {}
            ground = VG.Growing(lambda ways, reach, up, cells: RD.fine(live.ground, ways, reach, up, cells, shapes), climb)
            self.ride = L.LiveRide(sp, ground, RD.feel(rig), live.kind, RD.limits(js), walls=self._walls())
            if self.ride.squash:                                       # (as ``vehicle_tyres.rolling``: its flat does not slip)
                self.roll.r = np.array([VT.rolling(float(r), self.ride.squash) for r in self.roll.r])
        self.fps = float(animation.fps_of(animation.active(scene)) if animation.active(scene) is not None else 25)
        self.rows: list = []                                           # (s, speed, bend, crab) of every moment, for the stops
        self.marks: list = []
        self.bend = self.crab = 0.0
        self.at = None
        self.over = None                                               # a stand-in's groups: which rig joint carries each
        self._begin()
        STATS.update(start_s=time.perf_counter() - t0, wheels=len(st), rides=self.ride is not None)

    def _walls(self) -> dict | None:
        """How high its tyres' walls are when they squash (task 0847e). While it is driven they are drawn round and go that far into the ground:
        the flat and the bulge are Build's."""
        from . import vehicle_tyres
        return None if VT.pressure_of(self.sp) == VT.ROUND else vehicle_tyres.Wheels(self.live.scene, self.rig, self.sp).walls()

    # ------------------------------------------------------------------------------------------------ the drive

    def _begin(self) -> None:
        """How it stands where the drive starts: at rest, or – a stretch driven again – as it came there."""
        live, s = self.live, self.live.rec.state
        self.t = live.t0
        self.turn = None                                               # the thing's front -> the vehicle's
        track = getattr(live, "old_track", None)
        if track is not None and live.t0 > 0.0:
            self._came(track, live.t0)
        else:
            self._steer(s)
            self._start(s.x, s.y, s.heading)
        self._note(s)
        self._mark(True)

    def _came(self, track, t0: float) -> None:
        """Through the old drive up to ``t0`` s."""
        t = np.asarray(track.t, float) - float(track.t[0])
        end = max(int(np.searchsorted(t, t0 + 1e-6, side="right")), 1)
        W = drive_car.wheels(self.model, track, self.live.old.as_driven) if isinstance(self.model, drive_car.Wheeled) else None
        bend, crab = (W.bend, W.crab) if W is not None else (np.zeros(len(t)), np.zeros(len(t)))
        if W is not None and self.slips and self.live.old.as_driven:
            bend, crab = L.chased(track, self.model)
        if W is not None:
            bend, crab = L.stood(self.live.old.extra, t, np.hypot(track.u, track.v), bend, crab, self.model.kmax)
        i = max(end - 1 - int(BEFORE / max(t[1] - t[0], 1e-3)), 0) if len(t) > 1 else 0
        self.t, self.bend, self.crab = float(t[i]), float(bend[i]), float(crab[i])
        G = self.live.old_places
        self._start(track.x[i], track.y[i], track.heading[i], G[i])
        if i:                                                          # (what it rolled before that: over the drive's own places)
            P = G[:i + 1] @ self.live.N @ self.C
            vals = self._values(bend[:i + 1], crab[:i + 1])
            B = self.roll.moving.places(vals, i + 1)[self.roll.base]
            self.roll.turned = self.roll.last = L.VL.turned(P[None], B, self.roll.at, self.roll.axis, self.roll.r).sum(1) \
                if len(self.roll.keys) else self.roll.turned
        a = np.gradient(track.u, t) if len(t) > 1 else np.zeros(1)
        b = np.gradient(track.v, t) if len(t) > 1 else np.zeros(1)
        for k in range(i + 1, end):
            self.bend, self.crab = float(bend[k]), float(crab[k])
            self._on(float(t[k]), track.x[k], track.y[k], track.heading[k], track.u[k], track.v[k], track.r[k], a[k], b[k], G[k])
        s = self.live.rec.state
        self._steer(s)
        if t0 > self.t + 1e-6:                                         # (it starts between two of the old drive's rows)
            self._on(t0, s.x, s.y, s.heading, s.u, s.v, s.r, a[end - 1], b[end - 1])

    def _frame(self, x: float, y: float, h: float, G=None) -> np.ndarray:
        """The vehicle's frame as the drive itself stands it."""
        return (self.live.G if G is None else G) @ self.live.N @ self.C

    def _start(self, x, y, h, G=None) -> None:
        F = self._frame(x, y, h, G)
        self.turn = math.atan2(F[1, 0], F[0, 0]) - h
        self.F = F
        if self.ride is not None:
            on = np.linalg.inv(F) @ np.array([x, y, F[2, 3], 1.0])     # the point that follows the way (as in ``vehicle_ride.ride``)
            self.ride.at = float(on[0]) if abs(on[0]) < 50.0 else 0.0
            self.ride.far = float(np.hypot(self.ride.wx - self.ride.at, self.ride.wy).max())
            self.point = np.array([self.ride.at, 0.0, 0.0, 1.0])
            p = F @ self.point
            self.ride.start(self.t, p[0], p[1], h + self.turn, p[2], self.bend * self.size, lean=(F[2, 0], F[2, 1]))
            self.F = self.ride.place
        self.vals = self._values(self.bend, self.crab)
        self.roll.start(self.F, self.vals)

    def _values(self, bend, crab) -> dict:
        """Steer, crab and every wheel's height as Build has them, numbers or a row each."""
        out = {k: self.was[k] for k in self.was if k.endswith(".travel")}
        if self.ride is not None and np.ndim(bend) == 0:
            for w, v in zip(self.ride.wheels, self.ride.travel):
                if f"{w.key}.travel" in self.js:
                    out[f"{w.key}.travel"] = float(v)
        for k in ("steer", "crab"):
            if k in self.was:
                out[k] = self.was[k]
        if self.steers:
            v = np.arctan(np.asarray(bend, float) * self.hand * self.size * self.base)
            out.update(steer=np.clip(v, -self.most, self.most))
            if self.crabs:
                out.update(crab=np.clip(np.asarray(crab, float) * self.hand, -self.crab_most, self.crab_most))
        if np.ndim(bend):
            return {k: np.broadcast_to(np.asarray(v, float), np.shape(bend)) for k, v in out.items()}
        return {k: float(v) for k, v in out.items()}

    def _steer(self, s) -> None:
        """How its wheels stand: as the model turned them, or – a thing that knows no wheels – as its way bends."""
        own = s.own or {}
        if "bend" in own and not self.slips:
            self.bend, self.crab = float(own["bend"]), float(own.get("crab", 0.0))
            return
        self.bend, self.crab = L.chase(self.bend, self.crab, s.u, s.v, s.r, max(self.live.t0 + self.live.rec.seconds - self.t, 0.0), self.model)

    def go(self, a, b, dt: float) -> None:
        """The drive went from the state ``a`` to ``b`` in ``dt`` s."""
        t = self.live.t0 + self.live.rec.seconds
        self._steer(b)
        self._on(t, b.x, b.y, b.heading, b.u, b.v, b.r, (b.u - a.u) / dt, (b.v - a.v) / dt)
        self._note(b)
        self._mark()

    def _on(self, t, x, y, h, u, v, r, du, dv, G=None) -> None:
        """On to the moment ``t``. Over edges it stops at the film's pictures on the way: a wheel is not on the straight line between."""
        F, old, end = self._frame(x, y, h, G), self.t, (float(x), float(y), float(h), float(self.bend), float(self.crab))
        if self.ride is not None and self.ride.rough and self.at is not None:
            (x0, y0, h0, b0, c0), F0 = self.at
            for k in range(math.floor(old * self.fps + 1e-6) + 1, math.ceil(t * self.fps - 1e-6)):
                e = (k / self.fps - old) / (t - old)
                late = (t - old) * (1.0 - e)
                self.bend, self.crab = b0 + (end[3] - b0) * e, c0 + (end[4] - c0) * e
                self._step(k / self.fps, x0 + (x - x0) * e, y0 + (y - y0) * e, h0 + (h - h0) * e, u - du * late, v - dv * late, r, du, dv,
                           F0 + (F - F0) * e)
        self.bend, self.crab = end[3:]
        self._step(t, x, y, h, u, v, r, du, dv, F)
        self.at = end, self._frame(x, y, h, G)
        self.film = math.floor(t * self.fps + 1e-6) > math.floor(old * self.fps + 1e-6)

    at = None                                                          # where it was at the last moment: (x, y, heading, bend, crab), its frame

    def _step(self, t, x, y, h, u, v, r, du, dv, F) -> None:
        if self.ride is not None:
            c, s = math.cos(self.turn), math.sin(self.turn)            # (a thing may look another way than its path's front)
            along, across = du - r * v, dv + r * u
            p = F @ self.point
            self.ride.go(t, p[0], p[1], h + self.turn, u * c + v * s, v * c - u * s, r, self.bend * self.size, along * c + across * s,
                         across * c - along * s)
            F = self.ride.place
        old, self.t = self.t, float(t)
        i, j = math.floor(old * self.fps + 1e-6), math.floor(t * self.fps + 1e-6)
        self.F, self.vals = F, self._values(self.bend, self.crab)
        gap = max(t - old, 1e-9)
        self.roll.go(F, self.vals, [min(max((k / self.fps - old) / gap, 0.0), 1.0) for k in range(i + 1, j + 1)])

    film = True

    def _note(self, s) -> None:
        self.rows.append((self.live.rec.seconds, math.hypot(s.u, s.v), self.bend, self.crab))

    def _mark(self, first: bool = False) -> None:
        if first or self.film:
            self.marks.append((self.live.rec.seconds, self.t, self.bend, self.crab, self.F, dict(self.vals), self.roll.mark(),
                               self.ride.mark() if self.ride is not None else None))

    def back(self) -> None:
        """The last seconds never happened: ``live.rec`` is at an earlier moment already."""
        t = self.live.rec.seconds
        while len(self.marks) > 1 and self.marks[-1][0] > t + 1e-6:
            self.marks.pop()
        was, self.t, self.bend, self.crab, self.F, vals, roll, ride = self.marks[-1]
        self.vals, self.at = dict(vals), None
        self.roll.back_to(roll)
        if ride is not None:
            self.ride.back_to(ride)
        while len(self.rows) > 1 and self.rows[-1][0] > was + 1e-6:
            self.rows.pop()
        s = self.live.rec.state
        if t > was + 1e-6:
            self._steer(s)
            self._on(self.live.t0 + t, s.x, s.y, s.heading, s.u, s.v, s.r, 0.0, 0.0)
            self._note(s)

    def stands(self) -> list:
        return L.stands(self.rows)

    @property
    def last(self) -> float:
        """s of the take at which its wheels were turned over for the last time while it stood."""
        q = self.stands()
        return q[-1][-1][0] if q else 0.0

    # ------------------------------------------------------------------------------------------------ what is seen

    def place(self):
        """Where the driven thing stands (4, 4), or None: as the drive has it."""
        return self.F @ self.inv if self.ride is not None else None

    def now(self) -> dict:
        """The value of every joint of its own that moves, as the joint counts."""
        out = {k: self.vals[k] for k in self.vals if k in self.js}
        out.update({k: float(f + q) * self.sign[k] for k, f, q in zip(self.roll.keys, self.first, self.roll.turned)})
        return out

    def show(self, move) -> None:
        if move.drawn:
            move.rolled = self._groups(move)
            return
        for k, v in self.now().items():
            j, (lo, hi) = self.js[k].motion, self.limit[k]
            v = min(max(v, lo), hi)                                    # (``joints.set_value`` without asking anew who leads it)
            if j.get(joints.VALUE) != v:
                j[joints.VALUE] = v
                joints.tag_moved(j)

    def again(self, scene, ob) -> None:
        """Its vehicle and joints looked up once more: something made the project's lists longer (a trailer coupled on the way, task 0884c)."""
        rig = VD.vehicle_of(scene, ob)
        if rig is not None:
            js = VR.joints_of(scene, rig)
            self.rig, self.js = rig, {k: js[k] for k in self.js if k in js}

    def _groups(self, move) -> dict:
        """A stand-in's groups: how each stands against where it was read, in the world of then."""
        if self.over is None:
            self.moving = L.VL.Moving(self.plan)
            names = {j.motion.name: k for k, j in VR.joints_of(self.live.scene, self.rig).items() if j.motion is not None and k in self.moving.index}
            self.over = {}
            for w in move.groups:
                ob = move.members.get(w) if w else None
                while ob is not None and ob.name not in names:
                    ob = ob.parent
                if ob is not None:
                    self.over[w] = self.moving.index[names[ob.name]]
            self.rest = np.linalg.inv(self.moving.places(self._plain(self.was), 1)[:, 0])
        T = self.moving.places(self._plain(self.now()), 1)[:, 0]
        out, back = {}, np.linalg.inv(self.home)
        for w, i in self.over.items():
            out[w] = self.home @ T[i] @ self.rest[i] @ back
        return out

    def _plain(self, values: dict) -> dict:
        """As the plan counts: a wheel's own joint of the user's may turn the other way."""
        return {k: v * self.sign.get(k, 1.0) for k, v in values.items()}

    def put_back(self) -> None:
        for k, j in self.js.items():
            if j.motion is not None and joints.get_value(j) != self.was[k]:
                j.motion[joints.VALUE] = self.was[k]                   # (exactly as it stood, also outside its limits)
                joints.tag_moved(j.motion)


class Tracks:
    """The tracks of a machine on track sets (``track_ride.py``) run while it is driven: the way of every track's own foot along itself, as
    ``core/track_ride.runs`` counts it. Its sets stay as they stood: how they tilt is worked out over the whole way (bumps smoothed ahead and
    behind), so that is Build's. A stand-in shows no tracks running."""
    last = 0.0

    @staticmethod
    def of(live):
        from . import track_ride as TR
        rig = TR.rig_of_thing(live.scene, live.ob)
        got = Tracks(live, rig) if rig is not None else None
        return got if got is not None and got.js else None

    def __init__(self, live, rig):
        from ..core import track_ride as T
        from ..core import track_sets as S
        from . import track_ride as TR
        self.live, self.T, self.m = live, T, S.machine(TR.spec(rig))
        js = TR.joints_of(live.scene, rig)
        keys = [(n, t, f"s{n}.t{t}.run") for n, s in enumerate(self.m.sets) for t in range(len(s.tracks))]
        self.js = [(n, t, js[k]) for n, t, k in keys if k in js and not js[k].follows and js[k].motion is not None]
        self.was = [joints.get_value(j) for _n, _t, j in self.js]
        self.C = live.home @ TR.place_now(live.scene, rig)
        self.run = np.zeros(len(self.js))
        track = getattr(live, "old_track", None)
        if track is not None and live.t0 > 0.0:                        # a stretch driven again: as far as they ran up to there
            n = max(int(np.searchsorted(np.asarray(track.t, float) - float(track.t[0]), live.t0, side="right")), 1)
            self.run = self._runs(np.concatenate([live.old_places[:n], live.G[None]]))
        self.G = live.G.copy()
        self.marks = [(0.0, self.G, self.run)]

    def again(self, scene, ob) -> None:
        """(as ``Wheels.again``: no trailer hangs behind a machine on tracks)"""

    def _runs(self, G) -> np.ndarray:
        P, no = np.asarray(G, float) @ self.live.N @ self.C, np.zeros((len(G), len(self.m.sets)))
        got = self.T.runs(self.m, P, no, no, no)
        return np.array([got[n][-1, t] for n, t, _j in self.js])

    def go(self, _a, _b, _dt: float) -> None:
        self.run = self.run + self._runs(np.stack([self.G, self.live.G]))
        self.G = self.live.G.copy()
        self.marks.append((self.live.rec.seconds, self.G, self.run))

    def back(self) -> None:
        while len(self.marks) > 1 and self.marks[-1][0] > self.live.rec.seconds + 1e-6:
            self.marks.pop()
        _s, self.G, self.run = self.marks[-1]

    def place(self):
        return None

    def stands(self) -> list:
        return []

    def show(self, move) -> None:
        if move.drawn:
            return
        for (_n, _t, j), v0, v in zip(self.js, self.was, self.run):
            j.motion[joints.VALUE] = float(v0 + v)
            joints.tag_moved(j.motion)

    def put_back(self) -> None:
        for (_n, _t, j), v in zip(self.js, self.was):
            if j.motion is not None and joints.get_value(j) != v:
                j.motion[joints.VALUE] = v
                joints.tag_moved(j.motion)
