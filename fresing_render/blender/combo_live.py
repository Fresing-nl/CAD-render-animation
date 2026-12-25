"""What hangs behind a vehicle that is driven with the keys (task 0884c): ``drive_live.Live`` asks ``towed(live)`` at its start, gives it every
step and puts it back at its end.

The train is ``drive_trailer.Follower``, one step at a time; each trailer is shown as the driven thing is (the object itself, or drawn). ``Q`` / ``E`` (or
the controller's sideways stick) steer the rear axles of a trailer that can be steered by hand, both together straighten them. Backed under a
standing trailer's king pin it couples by itself; ``U`` lets the last trailer go. All of it goes into the take
(``Drive.extra["combo"]``, see ``vehicle_combos.py``)."""

from __future__ import annotations

import math

import numpy as np
from mathutils import Matrix

from ..core import drive_trailer as T
from ..core import vehicle_combos as C
from ..core import vehicle_rig as V
from ..core.drive_controls import Axis, ControlsMap
from . import drive
from . import vehicle_combos as VC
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
        self.pairs = VC.chain(live.scene, live.ob, VC.coupled_at(live.scene, item) if item is not None else None)
        self.names = [c.name for c in self.pairs]
        self.shown: dict = {}
        self.events: list = []
        self.rows: dict = {}                                       # trailer -> [[s, degrees]]
        self.steer = 0.0
        self.keys = ControlsMap({"side": Axis("hold")})
        self.free = "side" not in live.model.axes                  # Q and E are the truck's own otherwise
        self.said = ""
        self.lost = False
        self.near: dict = {}
        st, angles = live.rec.state, None
        if self.pairs:
            angles = self._angles(item)
        self.start = angles
        self.f = None
        self._train(st, angles)
        self.waits = [(ob, F, h) for ob, F, h in VC.hitches(live.scene) if not C.meets(VC.coupling(rig), h, "", "")]
        self.history = [(0.0, self._state())]
        ACTIVE[0] = self

    # ---- the train
    def _angles(self, item) -> list:
        if item is not None and self.again:
            got = VC.train(self.scene, item, 50.0)
            if got is not None:
                return got[1].angles[min(int(round(self.live.t0 * 50.0)), len(got[1].angles) - 1)].tolist()
        got = VC.start_angles(self.scene, item) if item is not None else None
        return got if got is not None else [v for c in self.pairs for v in C.read(c.data)["angles"]]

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
                sh.inv = np.linalg.inv(np.array(VR.frame(sh.rig), float))
                self.shown[c.name] = sh

    @property
    def steerable(self) -> int:
        """Which trailer Q and E steer: the last one that can be; -1 = none."""
        return max((i for i, q in enumerate(self.qs) if q.steering is not None and q.steering.handed), default=-1) if self.free else -1

    def _state(self) -> tuple:
        return (self.f.state() if self.f is not None else None, tuple(self.names), self.steer, len(self.events),
                {k: len(v) for k, v in self.rows.items()})

    def step(self, held, pressed, device, dt: float) -> None:
        st = self.live.rec.state
        i = self.steerable
        hand = None
        t = self.live.rec.seconds
        if i >= 0:
            c = self.keys.tick(held, pressed, device, dt)
            if "Q" in held and "E" in held:
                self.steer -= math.copysign(min(RATE * dt, abs(self.steer)), self.steer)
            else:
                most = max(a.steer for a in self.qs[i].axles)
                self.steer = max(-most, min(most, self.steer + float(c.side or 0.0) * RATE * dt * (0.4 if "SHIFT" in held else 1.0)))
            hand = [C.rear(self.qs[i], self.steer) if k == i else None for k in range(len(self.qs))]
            rows = self.rows.setdefault(self.names[i], [])
            if self.steer or rows:
                if not rows:
                    rows.append([max(t - dt, 0.0), 0.0])
                rows.append([t, math.degrees(self.steer)])
        if self.f is not None:
            self.f.step(st.x, st.y, st.heading, math.hypot(st.u, st.v), hand)
            self.lost = bool(self.f.lost and st.u < -0.05)
        elif st.u < 0.0 or abs(st.u) < 0.05:
            self._catch(t)
        self.history.append((t, self._state()))

    def _pin(self) -> np.ndarray:
        """Where its coupling is in the world now."""
        W = self.live.G @ self.live.N @ np.array(VR.frame(self.rig), float)
        return (W @ np.r_[np.array(VC.coupling(self.rig)["at"], float), 1.0])[:3]

    def _catch(self, t: float) -> None:
        p = self._pin()
        h0 = self.live.rec.state.heading
        for ob, F, h in self.waits:
            q = (F @ np.r_[np.array(h["at"], float), 1.0])[:3]
            a = C.wrap(math.atan2(F[1, 0], F[0, 0]) - h0)
            d = math.hypot(*(p - q)[:2])
            was, self.near[ob.name] = self.near.get(ob.name, math.inf), d
            if d < C.CATCH and (d < 0.01 or d > was - 1e-5) and abs(a) < math.radians(80.0) and abs(p[2] - q[2]) < C.HIGH:      # as near as it comes
                c = VC.pair_for(self.scene, self.live.ob, VC.ready(self.scene, ob).top)
                self.rig = VC.rig_of(self.scene, self.live.ob)      # (a set-up moved the list)
                self.pairs = [c]
                self.names = [c.name]
                self.events.append([round(t, 3), C.PICK, c.name])
                self._train(self.live.rec.state, [a, 0.0])
                self.said = f"{c.name} is coupled"
                return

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
        self.waits = []                                            # (it does not catch what it just let go)
        self.history.append((self.live.rec.seconds, self._state()))
        return f"{c.name} stands by itself"

    # ---- where they stand
    def show(self) -> None:
        if self.f is None:
            return
        W, rig = self.live.G @ self.live.N, self.rig
        A = W @ np.array(VR.frame(rig), float)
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
            world = A @ sh.inv
            sh.move.show(world @ sh.home, Matrix((np.linalg.inv(sh.parent) @ world).tolist()))
            sh.world = world

    def back(self, t: float) -> None:
        while len(self.history) > 1 and self.history[-1][0] > t + 1e-6:
            self.history.pop()
        f, names, self.steer, n, rows = self.history[-1][1]
        self.events = self.events[:n]
        self.rows = {k: v[:rows.get(k, 0)] for k, v in self.rows.items()}
        if list(names) != self.names:
            gone = [c for c in self.pairs if c.name not in names]
            self.names = list(names)
            self.pairs = [VC.get(self.scene, x) for x in names]
            for c in gone:
                self._home(self.shown[c.name])
            self._train(self.live.rec.state, None)
        if self.f is not None and f is not None:
            self.f.restore(f)

    def _home(self, sh) -> None:
        sh.ob.matrix_basis = sh.basis
        sh.ob.update_tag(refresh={"OBJECT"})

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
    def take(self, d, old: dict) -> None:
        """What the trailers did, into the drive's own text."""
        t0 = self.live.t0 if self.again else 0.0
        x = dict(old) if self.again else {}
        x.pop("lands", None)
        hands = {k: [q for q in C.points(v) if q[0] < t0] for k, v in (x.get("hand") or {}).items()}
        for name, rows in self.rows.items():
            more = [[t0 + t, a] for t, a in C.fewer(rows)]
            hands[name] = hands.get(name, []) + more
        hands = {k: v for k, v in hands.items() if v}
        ev = [q for q in x.get("events") or () if q[0] != "END" and q[0] < t0] + [[t0 + t, w, n] for t, w, n in self.events]
        x.pop("events", None)
        x.pop("hand", None)
        if not self.again and self.start:
            x["angles"] = [float(a) for a in self.start]
        if hands:
            x["hand"] = hands
        if ev:
            x["events"] = ev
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
        if not kept:                                               # pairs only this drive made
            names = {n for it in drive.items(self.scene) for _t, _w, n in VC.events(it)}
            for name in {n for _t, w, n in self.events if w == C.PICK} - names:
                c = VC.get(self.scene, name)
                if c is not None and not c.on:
                    VC.remove(self.scene, c, legs=False)


def _few(ws: list) -> list:
    """The first and the last axle's wheels: enough to stand on while it is driven."""
    x = sorted({round(w.x, 3) for w in ws})
    return [w for w in ws if round(w.x, 3) in (x[0], x[-1]) or w.front]
