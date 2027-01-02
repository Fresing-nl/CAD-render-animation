"""Drive it yourself (task 0846d): a machine, a vehicle or a prop driven with the keys in the 3D view, kept as a take.

``Live`` is the whole of it without a window: ``tick(held, pressed, dt)`` at any timer drives, stands the thing on the ground and
moves it; ``back()`` = 5 s back, ``keep()`` = into the project (no undo step: the caller's), ``close()`` = everything as it was.
The operator (``ops_drive_live.py``) gives it the keys and, as ``Live.device``, the controllers (task 0846e, ``devices.py``).

**What moves.** Only the top object, for real, while the file is small. In a big file every move costs a pass over all its objects
(25,000 objects: 0.14 s), so there the thing itself is put out of sight once and a **stand-in** is drawn: its biggest parts, read
once, one matrix per picture – Blender has nothing to work out while it drives. ``close`` puts the thing back, selected as it was.

**Nothing of the project changes** before ``keep``. Before a save, an undo or another project the thing is back in its place
(``_before``); after a save it goes on.

**Lead motions** (a boom, forks): 1 … 9 picks one of the thing's own, R / F moves it. What it did goes into the take
(``Drive.extra["leads"]``) and Build keys its joints; afterwards every joint stands where it stood.
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import replace

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

from ..core import drive as D
from ..core import drive_edit as E
from ..core import drive_fit, drive_models
from ..core import drive_take as T
from ..core import vehicle_live as LV
from ..core.drive_controls import ControlsMap
from . import build, vehicle_live
from . import drive as DR

REAL_PARTS, REAL_FILE = 300, 3000     # the thing itself moves up to so many parts, in a file of so many objects
FACES, PARTS = 300_000, 3000          # a stand-in's triangles and parts at most
COARSE = 40_000                       # a part with more triangles is drawn coarser
AWAY = 5000.0                         # m down: out of sight
STEP = 0.05                           # s: a longer picture is worked out in steps
TRAIL = 400                           # places of the line behind it
RUN: dict = {"live": None}            # the drive that runs
MOVERS: dict = {}                     # kind -> (fn(scene, ob): what goes along, class(live): what moves in the view, fn(live): (state, the
#                                       ground's height) it starts from, fn(scene, ob, preset): the preset) – task 0843b: a vessel's rig
STATS: dict = {}


class Own:
    """A drive's own numbers on a copy: what ``drive.py`` asks of an ``FRDrive``, nothing written to the project."""

    def __init__(self, scene, ob, kind: str = "glide", preset: str = "", item=None):
        self.id_data = scene                                      # as an item of the scene's list answers
        self.name = item.name if item is not None else DR.shown_name(ob)
        self.thing, self.home = ob, ""
        self.data = item.data if item is not None else json.dumps({"format": D.FORMAT, "kind": kind, "preset": preset, "pieces": []})
        self.speed = float(item.speed) if item is not None else DR.speed_for(scene, ob, D.Drive(kind, preset, []))
        self.radius = float(item.radius) if item is not None else 1.0
        self.ride = item.ride if item is not None else DR.LEAN
        self.front = tuple(item.front) if item is not None else (0.0, 0.0, 0.0)
        self.measured = item.measured if item is not None else ""


# ------------------------------------------------------------------------------------------- what moves in the view

class Real:
    """The top object itself."""
    drawn = False

    def __init__(self, live):
        self.ob = live.ob

    def show(self, world: np.ndarray, basis: Matrix) -> None:
        self.ob.matrix_basis = basis
        self.ob.update_tag(refresh={"OBJECT"})

    def posed(self) -> None:
        pass

    def close(self) -> None:
        pass


def coarser(co: np.ndarray, tri: np.ndarray, cells: int = 60) -> tuple:
    """A mesh with its points put on a grid of ``cells`` along its longest side: far fewer triangles, the same outline."""
    lo, hi = co.min(0), co.max(0)
    cell = max(float((hi - lo).max()) / cells, 1e-9)
    g = np.floor((co - lo) / cell).astype(np.int64)
    key = (g[:, 0] * (cells + 2) + g[:, 1]) * (cells + 2) + g[:, 2]
    _u, first, back = np.unique(key, return_index=True, return_inverse=True)
    t = back.reshape(-1)[tri]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    if len(t):
        _v, keep = np.unique(np.sort(t, 1), axis=0, return_index=True)
        t = t[np.sort(keep)]
    return co[first], t


class StandIn:
    """The thing drawn from its biggest parts, a group per joint that moves some of them."""
    drawn = True

    def __init__(self, live):
        from . import ground_drag as GD
        t0 = time.perf_counter()
        self.scene, self.ob = live.scene, live.ob
        whose: list = []
        shapes = GD._shapes(live.scene, live.members.values(), whose)
        hard = [i for i, q in enumerate(shapes) if not GD._soft(q[0])]
        shapes, whose = [shapes[i] for i in hard], [whose[i] for i in hard]
        if not shapes:
            raise RuntimeError(f"'{DR.shown_name(live.ob)}' shows no part: show it first")
        size = [float(np.linalg.norm((np.asarray(s[3]) - s[2]) * np.linalg.norm(np.array(s[1])[:3, :3], axis=0))) for s in shapes]
        moves = [ob for ob in live.members.values() if ob.get(build.PROP_KIND) in build.JOINT_KINDS]
        self.above: dict = {}
        movers = {ob.name for ob in moves}
        self.start: dict = {}
        groups: dict = {}
        meshes: dict = {}
        faces = 0
        sun = np.array([0.35, -0.45, 0.82])
        sun /= np.linalg.norm(sun)
        for n, i in enumerate(np.argsort(size)[::-1].tolist()):
            ob, W, _lo, _hi, ev = shapes[i]
            if n >= PARTS or faces >= FACES:
                break
            uid = None if ev else ob.data.session_uid
            got = meshes.get(uid) if uid is not None else None
            if got is None:
                co, tri = GD._mesh_arrays(ob, ev)
                if len(tri) > COARSE:
                    co, tri = coarser(co, tri)
                got = meshes[uid] = (co, tri) if uid is not None else (co, tri)
            co, tri = got
            if not len(tri) or faces + len(tri) > FACES:
                continue
            M = np.array(W, float)
            p = (co @ M[:3, :3].T + M[:3, 3])[tri]
            nn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
            light = 0.4 + 0.35 * np.abs(nn @ sun) + 0.1 * np.maximum(nn[:, 2], 0.0)
            col = np.ones((len(tri), 4), np.float32)
            col[:, :3] = np.clip(light[:, None] * _colour(ob), 0.0, 1.0)
            who = self._mover(whose[i], movers)
            groups.setdefault(who, []).append((p.reshape(-1, 3), np.repeat(col, 3, axis=0)))
            faces += len(tri)
        self.origin = np.array(live.ob.matrix_world.translation, float)     # near numbers for the graphics card
        self.groups = {w: (np.concatenate([q[0] for q in g]) - self.origin, np.concatenate([q[1] for q in g]))
                       for w, g in groups.items()}
        for w in self.groups:
            if w:
                self.start[w] = np.linalg.inv(np.array(live.members[w].matrix_world, float))
        self.members = live.members
        self.turned = {w: np.eye(4) for w in self.groups}
        self.batches: dict = {}
        self.rolled: dict = {}                                    # 0916b: a vehicle's wheels, on top of ``turned``
        self.world = np.eye(4)
        self.faces = faces
        P = live.parent
        down = np.eye(4)
        down[2, 3] = -AWAY
        self.down = down
        self.away = Matrix(np.linalg.inv(P) @ down @ P) @ live.basis
        self.layer = bpy.context.view_layer if bpy.context.view_layer.id_data == live.scene else live.scene.view_layers[0]
        self.eyes, self.picked, self.active = [], [], None
        self.park()
        self.seconds = time.perf_counter() - t0

    def park(self) -> None:
        """The thing out of sight: far down, and the eye of every collection that holds nothing else shut – parts that are only
        far away still cost Blender 0.1 s per picture (25,000 parts), those of a shut collection nothing."""
        from . import handlers
        self.active = self.layer.objects.active
        self.picked = [o.name for o in self.layer.objects.selected]
        self.eyes = []
        todo = list(self.layer.layer_collection.children)
        while todo:
            c = todo.pop()
            names = [o.name for o in c.collection.all_objects]
            if c.exclude or c.hide_viewport or not names:
                continue
            if all(n in self.members for n in names):
                self.eyes.append(c)
            else:
                todo += c.children
        with handlers.pause_live():
            self.ob.matrix_basis = self.away
            self.ob.update_tag(refresh={"OBJECT"})
            for c in self.eyes:
                c.hide_viewport = True
            _update(self.scene)

    def unpark(self) -> None:
        """Eyes open and the selection as it was (the caller puts the thing back)."""
        if not self.eyes:
            return
        for c in self.eyes:
            c.hide_viewport = False
        self.eyes = []
        self.layer.update()
        for n in self.picked:
            o = self.layer.objects.get(n)
            if o is not None:
                o.select_set(True, view_layer=self.layer)
        self.layer.objects.active = self.active

    def _mover(self, ob, movers) -> str:
        """The nearest joint above a part."""
        way = []
        p = ob
        while p is not None and p.name not in self.above:
            if p.name in movers:
                self.above[p.name] = p.name
                break
            way.append(p.name)
            p = p.parent
        got = self.above[p.name] if p is not None else ""
        for n in way:
            self.above[n] = got
        return got

    def show(self, world: np.ndarray, basis: Matrix) -> None:
        self.world = world

    def posed(self) -> None:
        """A joint moved: its group goes along."""
        from . import handlers, linkages
        up = np.linalg.inv(self.down)
        with handlers.pause_live():
            if len(self.scene.fresing.mechanisms):
                linkages.refresh_all(self.scene)
            _update(self.scene)
        for w in self.start:
            self.turned[w] = up @ np.array(self.members[w].matrix_world, float) @ self.start[w]

    def draw(self) -> None:
        import gpu
        from gpu_extras.batch import batch_for_shader
        sh = gpu.shader.from_builtin("SMOOTH_COLOR")
        gpu.state.depth_test_set("LESS_EQUAL")
        gpu.state.depth_mask_set(True)
        gpu.state.blend_set("NONE")
        O = np.eye(4)
        O[:3, 3] = self.origin
        for w, (p, c) in self.groups.items():
            b = self.batches.get(w)
            if b is None:
                b = self.batches[w] = batch_for_shader(sh, "TRIS", {"pos": p.astype(np.float32), "color": c})
            with gpu.matrix.push_pop():
                gpu.matrix.multiply_matrix(Matrix(self.world @ self.placed(w) @ O))
                sh.bind()
                b.draw(sh)
        gpu.state.depth_mask_set(False)
        gpu.state.depth_test_set("NONE")

    def placed(self, w: str) -> np.ndarray:
        """How a group stands against where it was read."""
        return self.rolled[w] @ self.turned[w] if w in self.rolled else self.turned[w]

    def close(self) -> None:
        self.batches.clear()


def _colour(ob) -> np.ndarray:
    m = next((s.material for s in ob.material_slots if s.material is not None), None)
    c = np.array(m.diffuse_color[:3] if m is not None else (0.6, 0.6, 0.6), float)
    return np.clip(c, 0.0, 1.0) ** (1.0 / 2.2)


def _update(scene) -> None:
    layer = bpy.context.view_layer
    if layer is not None and layer.id_data == scene:
        layer.update()


# ---------------------------------------------------------------------------------------------------- the drive

class Live:
    """One drive that runs. ``again`` = (piece, place) of the drive ``item``: from there on it is driven again."""

    def __init__(self, scene, ob=None, item=None, kind: str = "", preset: str = "", again: tuple | None = None,
                 real: bool | None = None, name: str = ""):
        from . import ground_drag as GD, vessel_motion
        t0 = time.perf_counter()
        ob = ob if ob is not None else DR.thing_of(scene, item)
        if ob is None:
            raise RuntimeError("Select a machine, a vehicle or a prop first")
        why = DR.check_thing(scene, ob)
        if why:
            raise RuntimeError(why)
        why = DR.refused(scene, ob)
        if why:
            raise RuntimeError(f"'{DR.shown_name(ob)}' cannot drive: {why}")
        self.scene, self.ob = scene, ob
        self.item_name = item.name if item is not None else ""
        self.again, self.take_name = again, name
        self.ended = False
        if item is None and not kind:
            kind = DR.says_kind(scene, ob)
        self.old = DR.read(item) if item is not None else None
        carried = MOVERS.get(kind or (self.old.kind if self.old is not None else ""))
        if carried is not None and kind:
            preset = carried[3](scene, ob, preset)
        self.own = Own(scene, ob, kind or "glide", preset, item)
        self.members = GD.members(scene, [ob]) if carried is None else carried[0](scene, ob)
        self.kind = kind or (self.old.kind if self.old is not None else "glide")
        self.preset = preset if kind else (self.old.preset if self.old is not None else preset)
        with vessel_motion.at_rest(scene):
            self.ground = GD.Ground(scene, DR.moving(scene) | set(self.members))
            if item is None:
                DR.look(scene, self.own, ground=self.ground)
            else:
                DR.measure(scene, self.own, ground=self.ground)
            self.parent = DR._parent_world(ob)
            self.basis = ob.matrix_basis.copy()
            W = np.array(ob.matrix_world, float)
        self.numbers = DR.measured(self.own)
        base = self.old if again is not None else D.Drive(self.kind, self.preset, [])
        self.model = DR.model_of(self.own, base)
        self.N = DR.standing(self.own, W)
        self.home = np.linalg.inv(W)
        self.climb = DR._climb(self.numbers["size"][2])
        self.t0 = 0.0                                             # s of the old drive before this take
        c = None
        if again is not None:
            state, c, z = self._from(item, again)
        elif carried is not None:
            state, z = carried[2](self)
        else:
            x, y, foot, h = DR.home_place(scene, self.own, ob)
            state, z = self.model.start(x, y, h), foot - self.numbers["gap"]
        self.z0 = float(z)
        self.level = z + self.numbers["gap"]                      # what keeps its height goes here
        surface = DR.SURFACES[self.kind](scene, self.own) if self.kind in DR.SURFACES else None
        self.surface = surface
        self.rec = D.Recorder(self.model, state, surface)
        self.keys = ControlsMap(self.model.axes)
        self.device = None                                        # 0846e: ``devices.for_drive()``; None = the keys only
        if c is not None:
            self.keys.set(c)
        self.controls = c
        self.waiting = True                                       # nothing is recorded before the first key
        self._leads()
        self.trail: list = []
        self.soft = None
        self._stand(0.0)
        self.trail.append(self._row())
        self.wheels = vehicle_live.of(self)                       # 0916b: a vehicle on its wheels rolls, steers and rides
        self._later = None
        if real is None:
            n = scene.fresing
            real = len(self.members) <= REAL_PARTS and len(scene.objects) <= REAL_FILE and not (len(n.flex) or len(n.cables))
        self.move = carried[1](self) if carried is not None else Real(self) if real else StandIn(self)
        from . import combo_live
        self.towed = combo_live.towed(self)                       # task 0884c: what hangs behind it
        self.show()
        STATS.update(start_s=time.perf_counter() - t0, parts=len(self.members), real=real,
                     faces=getattr(self.move, "faces", 0))

    # ---- where it starts
    def _from(self, item, again) -> tuple:
        """The state at a place of the old drive, the controls then, the ground's height there."""
        i, at = again
        fps = 50.0
        track = DR.track_of(self.scene, item, fps)
        state, c = drive_fit.state_at(self.old, self.model, i, at, track)
        rows = np.nonzero(track.piece == i)[0]
        k = int(rows[int(np.argmin(np.hypot(track.x[rows] - state.x, track.y[rows] - state.y)))]) if len(rows) else 0
        self.t0 = float(track.t[k] - track.t[0])
        for j in (k - 1, k):                                      # (between two rows: a truck at speed goes 0.2 m from one to the next)
            if len(rows) and rows[0] <= j < rows[-1]:
                d = np.array([track.x[j + 1] - track.x[j], track.y[j + 1] - track.y[j]])
                f = float(np.array([state.x - track.x[j], state.y - track.y[j]]) @ d) / max(float(d @ d), 1e-12)
                if 0.0 < f < 1.0:
                    self.t0 = float(track.t[j] + f * (track.t[j + 1] - track.t[j]) - track.t[0])
                    break
        self.old_s = float(track.seconds)
        surface = DR.surface_of(self.scene, self.own, self.ground, self.old)
        G, _said = DR.places(self.own, track, surface)
        self.old_track, self.old_places = track, G
        return state, c, float(G[k, 2, 3]) - (self.numbers["gap"] if abs(self.numbers["gap"]) < DR.FLOATS else 0.0)

    # ---- standing on the ground
    def _stand(self, way: float) -> None:
        """How it stands where it is now; ``way`` m driven since the last look."""
        s, m = self.rec.state, self.numbers
        gap = float(m["gap"]) if abs(m["gap"]) < DR.FLOATS else 0.0
        G = np.eye(4)
        zero = np.zeros(1)
        up = left = zero
        if self.surface is not None and not hasattr(self.surface, "walk"):
            z = float(np.ravel(self.surface.height(np.array([s.x]), np.array([s.y])))[0]) + gap
            self.soft = np.full(4, z)
        elif self.own.ride == DR.LEVEL:
            z = self.level
            self.soft = np.full(4, z)
        else:
            ahead, side = (max(float(v), 0.02) for v in m["foot"])
            ca, sa = math.cos(s.heading), math.sin(s.heading)
            P = [(s.x + a * ca - b * sa, s.y + a * sa + b * ca) for a, b in ((ahead, 0), (-ahead, 0), (0, side), (0, -side))]
            if self.soft is None:                                      # (as ``drive.Underfoot`` walks it)
                z4 = DR.feet_from(self.ground, (s.x, s.y), P, self.z0, self.climb)
            else:
                own = self.feet
                z4, who = self.ground.under(P, np.maximum(float(self.soft.mean()), own) + self.climb)
                z4 = np.where((who == -2) & (self.ground.floor > own + DR.KERB), own, z4)
            self.feet = z4
            f = 1.0 if self.soft is None else 1.0 - math.exp(-way / max(0.25 * ahead, 0.15))
            self.soft = z4 if self.soft is None else self.soft + (z4 - self.soft) * f
            mid, up, left = E.lie(self.soft[None], ahead, side)
            if self.own.ride == DR.UPRIGHT:
                mid, up, left = self.soft.max(keepdims=True), zero, zero
            z = float(mid[0]) + gap
        G[:3, :3] = E.turns(np.array([s.heading]), up, left)[0]
        G[:3, 3] = s.x, s.y, z
        self.G = G

    def _row(self) -> tuple:
        s = self.rec.state
        far = self.trail[-1][5] + math.hypot(s.x - self.trail[-1][1], s.y - self.trail[-1][2]) if self.trail else 0.0
        return self.rec.seconds, s.x, s.y, float(self.G[2, 3]), self.soft.copy(), far

    def show(self) -> None:
        """The thing where the drive has it."""
        W = self.wheels.place() if self.wheels is not None else None
        W = self.G @ self.N if W is None else W
        if self.wheels is not None:
            self.wheels.show(self.move)
        self.move.show(W @ self.home, Matrix(np.linalg.inv(self.parent) @ W))
        if self.towed is not None:
            self.towed.show()

    def shown(self) -> list:
        """Everything that is drawn or moved: the thing and its trailers."""
        return [self.move, *(sh.move for sh in (self.towed.shown.values() if self.towed is not None else ()))]

    # ---- lead motions
    def _leads(self) -> None:
        """The thing's own lead motions, the first nine."""
        from . import lead_motions as LM
        self.leads: list = []
        lib = LM.lib_of(self.scene)
        for lm in self.scene.fresing.lead_motions:
            js = LM.usable(self.scene, lm, lib)
            if js and lm.in_menu and all(j.motion.name in self.members for j in js):
                self.leads.append(lm.name)
        self.leads = self.leads[:9]
        self.lead = 0
        self.rows = T.LeadRows()
        self.pose = None
        if self.leads:
            from .review_marks import Move
            self.pose = Move(self.scene, {"lead": self.leads[0], "lo": 0.0, "hi": 100.0})
            if self.again is not None:                            # each slider where the drive had it at that place
                rows = T.rows_of(self.old.extra)
                for n in self.leads:
                    if n in rows:
                        self._set_lead(n, T.at(rows[n], self.t0))

    def _set_lead(self, name: str, pct: float) -> None:
        from . import lead_motions as LM
        lm = LM.find(self.scene, name)
        if lm is not None:
            LM.set_position(lm, pct)

    def lead_at(self, name: str) -> float:
        from . import lead_motions as LM
        lm = LM.find(self.scene, name)
        return float(lm.position) if lm is not None else 0.0

    def pick_lead(self, i: int) -> bool:
        if not 0 <= i < len(self.leads):
            return False
        self.lead = i
        return True

    def _move_lead(self, held, dt: float) -> bool:
        way = ("R" in held) - ("F" in held)
        if not way or not self.leads:
            return False
        from . import lead_motions as LM
        name = self.leads[self.lead]
        lm = LM.find(self.scene, name)
        if lm is None:
            return False
        was = float(lm.position)
        now = min(max(was + way * dt * 100.0 / max(float(lm.seconds), 0.5) * (0.5 if "SHIFT" in held else 1.0), 0.0), 100.0)
        if now != was:
            self._set_lead(name, now)
            self.rows.note(name, self.rec.seconds, was, now, dt)
        return now != was

    # ---- driving
    def tick(self, held, pressed=(), dt: float = 1.0 / 60.0) -> bool:
        """One timer tick with the keys that are down. False = nothing moved."""
        if self.ended:
            return False
        held, pressed = set(held), list(pressed)
        if self.waiting:
            keys = T.DRIVING | (set(T.LEAD_KEYS) if self.leads else set()) | ({"SPACE"} if self.again is not None else set())
            if not (held | set(pressed)) & keys and not self.keys.touched(self.device, self.again is not None):
                return False
            self.waiting = False
        dt = min(max(float(dt), 0.0), D.HITCH)
        n = max(int(math.ceil(dt / STEP - 1e-6)), 1)              # a slow picture: the ground is still felt every few cm
        leads = False
        for i in range(n):
            a = self.rec.state
            self.controls = self.keys.tick(held, pressed if i == 0 else (), self.device, dt / n)
            b = self.rec.tick(self.controls, dt / n)
            self._stand(math.hypot(b.x - a.x, b.y - a.y) + abs(b.heading - a.heading) * math.hypot(*self.numbers["foot"]))
            if self.wheels is not None:
                self.wheels.go(a, b, dt / n)
            leads = self._move_lead(held, dt / n) or leads
            if self.towed is not None:
                self.towed.step(held, pressed if i == 0 else (), self.device, dt / n)
            self.trail.append(self._row())
        if leads:
            self.move.posed()
        self.show()
        return True

    def back(self, seconds: float = T.BACK_S) -> None:
        """The last seconds never happened."""
        _s, c = self.rec.back(seconds)
        self.keys.set(c)
        self.controls = c
        t = self.rec.seconds
        while len(self.trail) > 1 and self.trail[-1][0] > t + 1e-6:
            self.trail.pop()
        self.soft = self.feet = self.trail[-1][4].copy()
        self._stand(0.0)
        if self.wheels is not None:
            self.wheels.back()
        if self.towed is not None:
            self.towed.back(t)
        moved = self.rows.back(t)
        for name, v in moved.items():
            self._set_lead(name, v)
        if moved:
            self.move.posed()
        self.show()

    # ---- what the screen says
    @property
    def seconds(self) -> float:
        return self.rec.seconds

    @property
    def metres(self) -> float:
        return self.trail[-1][5]

    @property
    def speed(self) -> float:
        s = self.rec.state
        return math.copysign(math.hypot(s.u, s.v), s.u)

    def line(self) -> np.ndarray:
        """(n, 3): the way so far, over the ground."""
        n = len(self.trail)
        k = np.unique(np.linspace(0, n - 1, min(n, TRAIL)).astype(int))
        return np.array([self.trail[i][1:4] for i in k]) + (0.0, 0.0, 0.03)

    def head(self) -> list:
        """The big words: speed, then time and way."""
        one, unit = DR.unit_for(self.model)
        v = self.speed / one
        gear = "  backwards" if v < -0.05 else ""
        return [f"{abs(v):.{0 if abs(v) >= 20 else 1}f} {unit}{gear}",
                f"{self.seconds:.1f} s · {D.length_text(self.metres)}"]

    def said(self) -> str:
        if self.waiting:
            what = "goes on from here" if self.again is not None else "starts"
            first = "The lever's arrow keys" if self.keys.stop_is_press else "An arrow key"
            if getattr(self.device, "name", ""):
                first += f" or {self.device.name}"
            return f"{first}: it {what}"
        return ""

    def lead_words(self) -> list:
        """[(number, name, %, picked)]."""
        return [(i + 1, n, self.lead_at(n), i == self.lead) for i, n in enumerate(self.leads)]

    # ---- the end
    def take(self) -> tuple:
        """(the ``Drive`` it becomes, what to say about it). ValueError when it never moved."""
        a = T.trimmed(self.rec.array(), self.model, max(self.rows.last, self.wheels.last if self.wheels is not None else 0.0))
        if not T.moved(a, self.model):
            raise ValueError("It did not move: there is nothing to keep")
        leads = self.rows.data()
        stands = self.wheels.stands() if self.wheels is not None else []
        if self.again is None:
            d, _rep = drive_fit.fit(a, self.model)
            d = replace(d, kind=self.kind, preset=self.preset, extra={"z": round(self.z0, 4)})
            if leads:
                d.extra["leads"] = leads
            if stands:
                d.extra["stands"] = stands
            said = ""
        else:
            d, info = drive_fit.redrive(self.old, self.model, *self.again, a)
            said = info["why"]
            if not info["changed"]:
                raise ValueError(said)
            d = replace(d, extra=dict(d.extra))
            taken = float(a[-1, 0] - a[0, 0])
            shift = None
            if info["rejoined"]:
                job = DR.planner(self.scene, self.own, 50.0, d, self.ground)
                while not job.step(1.0):
                    pass
                shift = float(job.track.seconds) - self.old_s
            both = T.spliced(self.old.extra.get("leads") or {}, leads, self.t0, taken, shift)
            d.extra.pop("leads", None)
            if both:
                d.extra["leads"] = both
            both = LV.stands_spliced(self.old.extra.get("stands"), stands, self.t0, taken, shift)
            d.extra.pop("stands", None)
            if both:
                d.extra["stands"] = both
        if self.towed is not None:
            self.towed.take(d, (self.old.extra.get("combo") or {}) if self.again is not None else {}, *((taken, shift) if self.again is not None else ()))
        D.check(d, self.model)
        return d, said

    def keep(self) -> tuple:
        """The take goes into the project and the thing back to its place -> (its drive's item, words). ValueError in words:
        then it goes on driving."""
        d, said = self.take()
        self.close(kept=True)
        item = DR.get(self.scene, self.item_name) if self.item_name else None
        if item is None:
            item = DR.add_driven(self.scene, self.ob, d, self.own)
            name = item.takes[0].name
        else:
            name = DR.add_take(self.scene, item, d, self.take_name)
            self.scene.fresing.drives_index = self.scene.fresing.drives.find(item.name)
        if self.towed is not None:
            self.towed.kept()
        return item, f"{item.name}, {name}: {DR.summary(self.scene, item)}" + (f". {said}" if said else "")

    def put_back(self) -> None:
        """The thing and its joints where they stood (the drive can go on: ``again_now``)."""
        from . import handlers
        with handlers.pause_live():
            if self.pose is not None:
                self._later = {n: self.lead_at(n) for n in self.leads}
                self.pose.back()
            if self.wheels is not None:
                self.wheels.put_back()
            if hasattr(self.move, "home"):                        # (a vessel: her rig, her own place never changed)
                self.move.home()
            else:
                self.ob.matrix_basis = self.basis
                self.ob.update_tag(refresh={"OBJECT"})
            if self.towed is not None:
                self.towed.put_back()
            if self.move.drawn:
                self.move.unpark()
            _update(self.scene)

    def again_now(self) -> None:
        """Goes on after a save."""
        for n, v in (self._later or {}).items():
            if v != self.lead_at(n):
                self._set_lead(n, v)
        if self.move.drawn:
            self.move.park()
        if self.towed is not None:
            self.towed.again_now()
        self.show()

    def close(self, kept: bool = False) -> None:
        """Everything as it was."""
        if self.ended:
            return
        self.ended = True
        self.put_back()
        self.move.close()
        if self.towed is not None:
            self.towed.close(kept)
        if RUN["live"] is self:
            RUN["live"] = None


# ------------------------------------------------------------------------------------------ the view that follows

class View:
    """The 3D view while somebody drives, and as it was before."""
    KEPT = ("view_perspective", "view_rotation", "view_location", "view_distance")

    def __init__(self, area, live: Live):
        self.area = area
        sp = self.space = area.spaces.active
        r = sp.region_3d
        self.was = {k: getattr(r, k) if isinstance(getattr(r, k), (str, float)) else getattr(r, k).copy() for k in self.KEPT}
        self.lock = (sp.lock_object, sp.lock_cursor)
        self.shading = sp.shading.type
        self.clip = sp.clip_end
        s = live.rec.state
        self.follow = T.Follow(live.numbers["size"], (s.x, s.y, live.G[2, 3]), s.heading)
        sp.lock_object, sp.lock_cursor = None, False
        if sp.shading.type == "RENDERED":                        # (a render would start anew at every picture)
            sp.shading.type = "SOLID"
        r.view_perspective = "PERSP"
        self.tick(live, 0.0)

    def tick(self, live: Live, dt: float) -> None:
        s = live.rec.state
        at, far, steep, look = self.follow.tick((s.x, s.y, live.G[2, 3]), s.heading, dt)
        if self.follow.mode == T.BEHIND:
            x, y, z = T.eye(at, far, steep, look)
            g, _who = live.ground.under([[x, y]], z + 3.0)
            steep = T.lifted(at, far, steep, float(g[0]))
        r = self.space.region_3d
        r.view_rotation = Euler((math.pi / 2 - steep, 0.0, look - math.pi / 2)).to_quaternion()
        r.view_location = Vector(at)
        r.view_distance = far
        if self.space.clip_end < far * 20.0:
            self.space.clip_end = far * 20.0

    def close(self) -> None:
        try:
            sp = self.space
            r = sp.region_3d
            r.view_rotation, r.view_location = self.was["view_rotation"], self.was["view_location"]
            r.view_distance = self.was["view_distance"]
            r.view_perspective = self.was["view_perspective"]
            sp.lock_object, sp.lock_cursor = self.lock
            sp.clip_end = self.clip
            if sp.shading.type != self.shading:
                sp.shading.type = self.shading
        except (ReferenceError, AttributeError, TypeError):      # the view was closed meanwhile
            pass


# ------------------------------------------------------------------------------------- a save, an undo, another project

TEST_KEYS = ((2.0, ("UP",)), (1.2, ("UP", "LEFT")), (1.5, ("UP",)), (1.5, ("SPACE",)))      # s, the keys that are down
SHIP_KEYS = ((10.0, ("UP",)), (4.0, ("UP", "LEFT")), (2.0, ()), (12.0, ("SPACE",)))      # … a ship: she gathers way slowly


def drive_with(live: Live, keys=TEST_KEYS, dt: float = 1.0 / 60.0) -> list:
    """Made keys (the test tour, the PC check, the pictures) -> what each tick took, s."""
    out = []
    for seconds, held in keys:
        for i in range(int(round(seconds / dt))):
            t = time.perf_counter()
            live.tick(held, held if i == 0 else (), dt)
            out.append(time.perf_counter() - t)
    return out


def test_check(scene, item, keys=TEST_KEYS) -> dict:
    """The drive's thing driven with made keys and thrown away: nothing of the project changes. s, m, how far it turned (degrees), as
    driven?, how far the take is from the drive (m), ms a tick, the thing back in its place?"""
    was = np.array(item.thing.matrix_basis)
    live = Live(scene, item=item)
    try:
        ticks = drive_with(live, keys)
        d, _said = live.take()
        way = np.array([r[:3] for r in live.trail])
        tr = DR.planner(scene, live.own, 50.0, d, live.ground)
        while not tr.step(1.0):
            pass
        tr = tr.track
        off = max(float(np.abs(np.interp(tr.t - tr.t[0], way[:, 0], way[:, k]) - (tr.x, tr.y)[k - 1]).max()) for k in (1, 2))
        got = {"seconds": live.seconds, "metres": live.metres, "turn": math.degrees(abs(tr.heading[-1] - tr.heading[0])),
               "as_driven": d.as_driven, "off": off, "ms": 1000.0 * float(np.median(ticks)), "head": live.head()}
    finally:
        live.close()
    got["back"] = float(np.abs(np.array(item.thing.matrix_basis) - was).max())
    return got


def two_takes(scene, item) -> None:
    """Two short takes of made keys beside its drawn path (the guide's picture)."""
    for way in ("LEFT", "RIGHT"):
        live = Live(scene, item=item)
        drive_with(live, ((2.0, ("UP",)), (1.0, ("UP", way)), (2.0, ("UP",)), (1.5, ("SPACE",))), 1.0 / 30.0)
        live.keep()


def stop() -> None:
    """The drive that runs is thrown away."""
    live, RUN["live"] = RUN["live"], None
    if live is not None:
        try:
            live.close()
        except (ReferenceError, RuntimeError) as exc:
            print("Fresing Render (drive it yourself):", exc)


@bpy.app.handlers.persistent
def _before(_d=None, _e=None):
    stop()


@bpy.app.handlers.persistent
def _before_save(_d=None, _e=None):
    live = RUN["live"]
    if live is not None:
        live.put_back()


@bpy.app.handlers.persistent
def _after_save(_d=None, _e=None):
    live = RUN["live"]
    if live is not None:
        live.again_now()


_HANDLERS = (("undo_pre", _before), ("redo_pre", _before), ("load_pre", _before), ("save_pre", _before_save),
             ("save_post", _after_save), ("save_post_fail", _after_save))


def register():
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name, None)
        if lst is not None and fn not in lst:
            lst.insert(0, fn) if name.endswith("_pre") else lst.append(fn)


def unregister():
    stop()
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name, None)
        if lst is not None and fn in lst:
            lst.remove(fn)


def kinds(scene=None) -> list:
    """[(kind, preset, title)] that can be driven, for the menus. ``scene``: vessels only where there is a sea."""
    from . import drive_sea
    return [(k, p, p or drive_models.title(k)) for k in drive_models.kinds() if scene is None or k != drive_sea.KIND or drive_sea.at_sea(scene)
            for p in drive_models.presets(k)]
