"""What hangs behind a vehicle that is driven with the keys (task 0884c): ``drive_live.Live`` asks ``towed(live)`` at its start, gives it every
step and puts it back at its end.

The train is ``drive_trailer.Follower``, one step at a time; each trailer is shown as the driven thing is (the object itself, or drawn). ``Q`` / ``E`` (or
the controller's sideways stick) steer the rear axles of a trailer that can be steered by hand, both together straighten them. Backed under a
standing trailer's king pin it couples by itself; every wheel of a trailer turns and steers as it goes (``Behind``); ``U`` lets the last trailer go. All of it goes into the take
(``Drive.extra["combo"]``, see ``vehicle_combos.py``)."""

from __future__ import annotations

import math

import numpy as np
from mathutils import Matrix

from ..core import drive_trailer as T
from ..core import vehicle_combos as C
from ..core import vehicle_live as L
from ..core import vehicle_rig as V
from ..core.drive_controls import Axis, ControlsMap
from . import animation, drive, joints
from . import vehicle_combos as VC
from . import vehicle_drive as VD
from . import vehicle_live
from . import vehicle_ride as RD
from . import vehicle_rig as VR

RATE = math.radians(14.0)           # rad/s the rear axles turn while a key is down
ACTIVE = [None]                     # the train of the drive that runs: the trailers do not follow by hand meanwhile


class _Ground:
    """``drive_live``'s ground as ``core/vehicle_ground.rest`` asks for it."""

    def __init__(self, ground, climb: float):
        self.g, self.climb = ground, climb

    def height(self, x, y, z=None):
        x, y = np.asarray(x, float), np.asarray(y, float)
        start = np.broadcast_to(np.asarray(0.0 if z is None else z, float), x.shape).ravel() + self.climb
        got, _who = self.g.under(np.stack([x.ravel(), y.ravel()], -1), start)
        return np.asarray(got, float).reshape(x.shape)


class _Shown:
    """What ``drive_live.Real`` and ``StandIn`` read of a thing."""

    def __init__(self, scene, ob):
        from . import ground_drag as GD
        self.scene, self.ob = scene, ob
        self.members = GD.members(scene, [ob])
        self.basis = ob.matrix_basis.copy()
        self.parent = drive._parent_world(ob)
        self.home = np.linalg.inv(np.array(ob.matrix_world, float))


class Behind(vehicle_live.Wheels):
    """The wheels of a trailer that is pulled: what ``vehicle_live.Wheels`` shows, out of the train's sums instead of its own drive."""

    def __init__(self, live, rig, home):
        self.live, self.rig, self.sp = live, rig, VR.spec(rig)
        self.home = np.asarray(home, float)                        # the trailer's frame where its thing stood
        js = {k: j for k, j in VR.joints_of(live.scene, rig).items() if j.motion is not None}
        self.js = {k: j for k, j in js.items() if not j.follows}
        self.limit = {k: joints.limits(j) for k, j in self.js.items()}
        self.was = {k: joints.get_value(j) for k, j in js.items()}
        self.sign = {k: VR.roll_sign(j) if k.endswith(".roll") else 1.0 for k, j in js.items()}
        self.plan = VD._plan(rig)
        st = [(V.key(i, s, "roll"), V.radius(d)) for i, s, d in V.stations(self.sp) if V.key(i, s, "roll") in self.js]
        self.roll = L.LiveRoll(self.plan, [k for k, _r in st], [r for _k, r in st])
        self.first = np.array([self.was[k] * self.sign[k] for k, _r in st])
        self.vals = {k: v for k, v in self.was.items() if not k.endswith(".roll")}
        self.most = V.largest_steer(self.sp) if "steer" in self.was else 0.0
        self.over, self.at = None, None                            # ``at`` = the moment its wheels were turned to; None: not yet
        self.fps = float(animation.fps_of(animation.active(live.scene)) if animation.active(live.scene) is not None else 25)
        self.x = {V.key(i, s): (float(V.centre(d)[0]), float(V.centre(d)[1])) for i, s, d in V.stations(self.sp)}

    def to(self, t: float, frame, travel: dict, unit, stands, turn) -> None:
        """At ``t`` s it stands at ``frame``, its wheels at the heights ``travel``, its axles as ``stands`` says, its turning front at ``turn``."""
        for k, (x, y) in self.x.items():
            if f"{k}.travel" in self.was:
                self.vals[f"{k}.travel"] = float(travel[k][0]) if k in travel else _between(travel, self.x, x, y)
        if "steer" in self.was:
            steer, crab = C.steering(_Stands(unit.law, [stands]), self.sp, self.most) if stands is not None else ([0.0], [0.0])
            self.vals["steer"] = float(steer[0])
            if "crab" in self.was:
                self.vals["crab"] = float(crab[0])
        if turn is not None and "dolly" in self.was:
            most = float((self.sp.get("dolly") or {}).get("most") or 2.0)
            self.vals["dolly"] = float(np.clip(turn, -most, most))
        if self.at is None:
            self.roll.start(frame, self.vals)
        else:                                                      # (as ``Wheels._step``: it adds up at the film's pictures)
            gap = max(t - self.at, 1e-9)
            self.roll.go(frame, self.vals, [min(max((k / self.fps - self.at) / gap, 0.0), 1.0)
                                            for k in range(math.floor(self.at * self.fps + 1e-6) + 1, math.floor(t * self.fps + 1e-6) + 1)])
        self.at = t


class _Stands:
    """What ``core/vehicle_combos.steering`` reads of a unit."""

    def __init__(self, law, stands):
        self.law, self.stands = law, stands


def _between(travel: dict, at: dict, x: float, y: float) -> float:
    """The height of a wheel that is not looked up on the ground: between the first and the last axle's on its side."""
    side = sorted((at[k][0], float(v[0])) for k, v in travel.items() if (at[k][1] > 0.0) == (y > 0.0))
    return float(np.interp(x, [q[0] for q in side], [q[1] for q in side])) if side else 0.0


def towed(live):
    """The trailers of a drive that starts; None when what drives has nothing to pull with."""
    rig = VC.rig_of(live.scene, live.ob)
    if rig is None or VC.coupling(rig) is None or not hasattr(live.model, "hitch"):
        return None
    return Towed(live, rig)


class Towed:
    def __init__(self, live, rig):
        self.live, self.scene, self.rig = live, live.scene, rig
        item = drive.get(live.scene, live.item_name) if live.item_name else None
        self.item, self.again = item, live.again is not None
        self.pairs, there = self._now(item)
        self.names = [c.name for c in self.pairs]
        self.shown: dict = {}
        self.events: list = []
        self.rows: dict = {}                                       # trailer -> [[s, degrees]]
        self.steer = 0.0
        self.keys = ControlsMap({"side": Axis("hold")})
        self.free = "side" not in live.model.axes                  # Q and E are the truck's own otherwise
        self.said = ""
        self.lost = False
        self.alone = False                                         # it let one go: it does not catch that one again
        self.made: list = []                                       # the pairs this drive coupled on the way, taken back or not
        self.wheeled: list = []                                    # the trailers it put on their wheels for that (``VR`` uids)
        self.near: dict = {}
        st, angles = live.rec.state, None
        if self.pairs:
            angles = there if there is not None else [v for c in self.pairs for v in C.read(c.data)["angles"]]
        self.start = angles
        self.f = None
        self._train(st, angles)
        i = self.steerable
        if i >= 0 and item is not None and self.again:
            self.steer = math.radians(C.points_at(VC.hand_rows(item, self.pairs[i]), live.t0)[0])
        behind = {c.trailer.name for c in self.pairs}
        on = VC.coupled_at(live.scene, item) if item is not None else {c.name: c.on for c in VC.living(live.scene)}
        self.waits = [(ob, F, h) for ob, F, h in VC.hitches(live.scene) if ob.name not in behind and not C.meets(VC.coupling(rig), h, "", "")
                      and not VC._elsewhere(live.scene, ob, live.ob, on)]
        self._no_ground()
        self.history = [(0.0, self._state())]
        self.marks: list = []                                      # (s, {pair: how far its wheels have turned}) of every picture
        ACTIVE[0] = self

    # ---- the train
    def _now(self, item) -> tuple:
        """(the pairs behind it where this drive starts, their angles or None)."""
        if item is None:
            return VC.chain(self.scene, self.live.ob), None
        if self.again:
            t0, got = self.live.t0, VC.stretches(self.scene, item, 50.0)
            if got:
                a, _b, cs, B = next((q for q in got if q[1] >= t0 * 50.0), got[-1])
                return cs, B.angles[min(max(int(round(t0 * 50.0)) - a, 0), len(B.angles) - 1)].tolist() if B is not None else None
        return VC.chain(self.scene, self.live.ob, VC.coupled_at(self.scene, item)), VC.start_angles(self.scene, item)

    def _train(self, st, angles) -> None:
        if not self.pairs:
            self.f, self.qs = None, []
            return
        self.qs = VC.trailers(self.scene, self.pairs)
        self.f = T.Follower(self.live.model, self.qs, st.x, st.y, st.heading, VC._fit(self.qs, angles or []))
        for c in self.pairs:
            if c.name not in self.shown:
                from . import drive_live
                sh = _Shown(self.scene, c.trailer)
                real = not getattr(self.live, "move", None) or not self.live.move.drawn
                sh.move = drive_live.Real(sh) if real else drive_live.StandIn(sh)
                sh.rig, sh.limits = VC.rig_of(self.scene, c.trailer), RD.limits(VR.joints_of(self.scene, VC.rig_of(self.scene, c.trailer)))
                sh.wheels = _few(C.wheels_of(VR.spec(sh.rig), sh.limits))
                F = np.array(VR.frame(sh.rig), float)
                sh.inv = np.linalg.inv(F)
                sh.rolls = Behind(self.live, sh.rig, np.linalg.inv(sh.home) @ F)
                self.shown[c.name] = sh

    @property
    def steerable(self) -> int:
        """Which trailer Q and E steer: the last one that can be; -1 = none."""
        return max((i for i, q in enumerate(self.qs) if q.steering is not None and q.steering.handed), default=-1) if self.free else -1

    def _state(self) -> tuple:
        return (self.f.state() if self.f is not None else None, tuple(self.names), self.steer, len(self.events),
                {k: len(v) for k, v in self.rows.items()}, self.alone)

    def step(self, held, pressed, device, dt: float) -> None:
        st = self.live.rec.state
        i = self.steerable
        hand = None
        t = self.live.rec.seconds
        if i >= 0:
            c, was = self.keys.tick(held, pressed, device, dt), self.steer
            if "Q" in held and "E" in held:
                self.steer -= math.copysign(min(RATE * dt, abs(self.steer)), self.steer)
            else:
                most = max(a.steer for a in self.qs[i].axles)
                self.steer = max(-most, min(most, self.steer + float(c.side or 0.0) * RATE * dt * (0.4 if "SHIFT" in held else 1.0)))
            hand = [C.rear(self.qs[i], self.steer) if k == i else None for k in range(len(self.qs))]
            rows = self.rows.setdefault(self.names[i], [])
            if self.steer or rows:
                if not rows:
                    rows.append([max(t - dt, 0.0), math.degrees(was)])
                rows.append([t, math.degrees(self.steer)])
        if self.f is not None:
            self.f.step(st.x, st.y, st.heading, math.hypot(st.u, st.v), hand)
            self.lost = bool(self.f.lost and st.u < -0.05)
        elif st.u < 0.0 or abs(st.u) < 0.05:
            self._catch(t)
        self.history.append((t, self._state()))

    def _puller(self) -> np.ndarray:
        """The frame of what drives, in the world: as it stands on its springs."""
        W = self.live.wheels.place() if getattr(self.live, "wheels", None) is not None else None
        return (self.live.G @ self.live.N if W is None else W) @ np.array(VR.frame(self.rig), float)

    def _pin(self) -> np.ndarray:
        """Where its coupling is in the world now."""
        W = self._puller()
        return (W @ np.r_[np.array(VC.coupling(self.rig)["at"], float), 1.0])[:3]

    def _catch(self, t: float) -> None:
        p = self._pin()
        h0 = self.live.rec.state.heading
        for i, (ob, F, h) in enumerate(self.waits if not self.alone else ()):
            q = (F @ np.r_[np.array(h["at"], float), 1.0])[:3]
            a = C.wrap(math.atan2(F[1, 0], F[0, 0]) - h0)
            d = math.hypot(*(p - q)[:2])
            was, self.near[ob.name] = self.near.get(ob.name, math.inf), d
            if d < C.CATCH and (d < 0.01 or d > was - 1e-5) and abs(a) < math.radians(80.0) and abs(p[2] - q[2]) < C.HIGH:      # as near as it comes
                had = VC.rig_of(self.scene, ob) is not None
                try:
                    rig = VC._both(self.scene, self.live.ob, ob)[1]
                except RuntimeError as exc:                        # (it cannot be coupled: said, and the drive goes on)
                    self.waits.pop(i)
                    self._found()
                    self.said = str(exc)
                    return
                if not had:
                    self.wheeled.append(rig.uid)
                self.waits[i] = (rig.top, F, h)                    # (one mesh before: it is another object on its wheels, task 0938)
                c = VC.pair_for(self.scene, self.live.ob, rig.top)
                self.made.append(c.name)
                self._found()                                      # (a set-up moved the lists)
                self.pairs = [c]
                self.names = [c.name]
                self.events.append([round(t, 3), C.PICK, c.name])
                self._train(self.live.rec.state, [a, 0.0])
                self.said = f"{c.name} is coupled"
                return

    def _found(self) -> None:
        """The vehicles and joints of what is driven looked up again: a trailer that was put on its wheels made the lists longer, and what was
        read out of them before is dead."""
        self.rig = VC.rig_of(self.scene, self.live.ob)
        w = getattr(self.live, "wheels", None)
        if w is not None:
            w.again(self.scene, self.live.ob)
        for sh in self.shown.values():
            sh.rig = VC.rig_of(self.scene, sh.ob) or sh.rig
            sh.rolls.again(self.scene, sh.ob)

    def _no_ground(self) -> None:
        """A trailer it can couple is no ground: it backs under it, not up onto it, and has it behind after that."""
        from . import ground_drag as GD
        from . import vessel_motion
        if self.waits:
            with vessel_motion.at_rest(self.scene):
                self.live.ground = GD.Ground(self.scene, drive.moving(self.scene) | set(self.live.members)
                                             | set(GD.members(self.scene, [ob for ob, _F, _h in self.waits])))

    def let_go(self) -> str:
        """The last trailer stays where it stands. -> what to say."""
        if not self.pairs:
            return "Nothing hangs behind it"
        if abs(self.live.speed) > 0.05:
            return "Stop first, then let the trailer go"
        c = self.pairs[-1]
        self.events.append([round(self.live.rec.seconds, 3), C.PUT, c.name])
        angles = self.f.angles
        self.pairs = self.pairs[:-1]
        self.names = self.names[:-1]
        self._train(self.live.rec.state, angles)
        self.alone = True
        self.history.append((self.live.rec.seconds, self._state()))
        return f"{c.name} stands by itself"

    # ---- where they stand
    def show(self) -> None:
        if self.f is None:
            return
        A, rig = self._puller(), self.rig
        ground = _Ground(self.live.ground, self.live.climb)
        B = type("Now", (), {"of": self.f.of, "units": self.f.units})
        for i, (c, q) in enumerate(zip(self.pairs, self.qs)):
            sh = self.shown[c.name]
            body, front = VC._body(q, B, i)
            pin = (A @ np.r_[np.array(VC.coupling(rig)["at"], float), 1.0])[:3]
            at = np.array(VC.hitch(sh.rig)["at"], float)
            h = np.array([self.f.places[body][2]])
            turn = np.array([self.f.places[front][2] - h[0]]) if front is not None else None
            r = C.ride(pin[None], at, h, sh.wheels, ground, 60.0, turn, VC._pivot(q, at), springs=False)
            A, rig = r.place[0], sh.rig
            sh.rolls.to(self.live.t0 + self.live.rec.seconds, A, r.travel, self.f.units[body], self.f.stands[body], None if turn is None else turn[0])
            sh.rolls.show(sh.move)
            world = A @ sh.inv
            sh.move.show(world @ sh.home, Matrix((np.linalg.inv(sh.parent) @ world).tolist()))
            sh.world = world
        self.marks.append((self.live.rec.seconds, {c.name: self.shown[c.name].rolls.roll.mark() for c in self.pairs}))

    def back(self, t: float) -> None:
        while len(self.history) > 1 and self.history[-1][0] > t + 1e-6:
            self.history.pop()
        while self.marks and self.marks[-1][0] > t + 1e-6:
            self.marks.pop()
        for name, sh in self.shown.items():                        # its wheels as they were turned then
            m = self.marks[-1][1].get(name) if self.marks else None
            sh.rolls.at = self.live.t0 + self.marks[-1][0] if m is not None else None
            if m is not None:
                sh.rolls.roll.back_to(m)
        f, names, self.steer, n, rows, self.alone = self.history[-1][1]
        self.near = {}                                             # (how near it came is measured anew: it couples again)
        self.events = self.events[:n]
        self.rows = {k: v[:rows.get(k, 0)] for k, v in self.rows.items()}
        if list(names) != self.names:
            gone = [c for c in self.pairs if c.name not in names]
            self.names = list(names)
            self.pairs = [VC.get(self.scene, x) for x in names]
            for c in gone:
                sh = self.shown[c.name]
                if sh.move.drawn:                                  # (the trailer itself stays out of sight: its picture stands there again)
                    sh.rolls.put_back()
                    sh.move.rolled = {}
                    sh.move.show(np.eye(4), sh.basis)
                else:
                    self._home(sh)
            self._train(self.live.rec.state, None)
        if self.f is not None and f is not None:
            self.f.restore(f)

    def _home(self, sh) -> None:
        sh.ob.matrix_basis = sh.basis
        sh.ob.update_tag(refresh={"OBJECT"})
        sh.rolls.put_back()

    def words(self) -> list:
        """[(cap, what it does, pressed now)] for the screen."""
        out = []
        i = self.steerable
        if i >= 0:
            out += [("Q", "trailer's wheels left", "Q"), ("E", "right", "E"), ("Q + E", f"straight ({math.degrees(self.steer):.0f}°)", "")]
        if self.pairs:
            out.append(("U", "let the trailer go", ""))
        return out

    def told(self) -> tuple:
        """(what to say in the view, is it a warning)."""
        if self.lost:
            return "The trailer folds up: drive ahead to straighten it", True
        said, self.said = self.said, ""
        return said, False

    # ---- the end
    def take(self, d, old: dict, taken: float = 0.0, shift: float | None = None) -> None:
        """What the trailers did, into the drive's own text. Driven again: ``taken`` s of it are new, the rest of the old path comes ``shift`` s later."""
        hands = {name: C.fewer(rows) for name, rows in self.rows.items()}
        if self.again:
            x = C.spliced(old, hands, self.events, self.live.t0, taken, shift)
        else:
            x = C.path_text({"angles": self.start, "hand": hands, "events": self.events})
        d.extra.pop("combo", None)
        if x:
            d.extra["combo"] = x

    def put_back(self) -> None:
        for sh in self.shown.values():
            self._home(sh)
            if sh.move.drawn:
                sh.move.unpark()

    def again_now(self) -> None:
        for sh in self.shown.values():
            if sh.move.drawn:
                sh.move.park()

    def kept(self) -> None:
        """The take is in the project: its hoses are there for the film."""
        from . import combo_hoses
        for _t, _w, name in self.events:
            c = VC.get(self.scene, name)
            if c is not None and combo_hoses.of(self.scene, c) is None:
                combo_hoses.make(self.scene, c)

    def close(self, kept: bool = False) -> None:
        ACTIVE[0] = None
        for sh in self.shown.values():
            sh.move.close()
        if not self.made:
            return
        used = {n for it in drive.items(self.scene) for _t, _w, n in VC.events(it)} | ({n for _t, _w, n in self.events} if kept else set())
        for name in dict.fromkeys(self.made):                      # what only this drive made – also what Backspace took back – goes with it
            c = VC.get(self.scene, name)
            if name not in used and c is not None and not c.on:
                VC.remove(self.scene, c, legs=False)
        for uid in self.wheeled:
            rig = VR.by_uid(self.scene, uid)
            if rig is not None and rig.top is not None and VC.of_trailer(self.scene, rig.top) is None and VC.behind(self.scene, rig.top) is None:
                VR.take_off(self.scene, rig)
        if not kept:
            from .ops_panels import undo_step
            undo_step("Drive it yourself")                         # (the trailer is in parts now: Blender's undo has to know)


def _few(ws: list) -> list:
    """The first and the last axle's wheels: enough to stand on while it is driven."""
    x = sorted({round(w.x, 3) for w in ws})
    return [w for w in ws if round(w.x, 3) in (x[0], x[-1]) or w.front]
