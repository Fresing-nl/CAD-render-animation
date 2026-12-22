"""The Live level in Blender's 3D view (task 0795, prototype – not app code): ``soil.py`` behind a joint that is dragged
or an animation that plays.

``start(scene, tools, …)`` makes "FR soil": the undug ground (one flat or hilly sheet with a hole per dug tile), a fixed
number of tile objects made once (a live update never makes a new datablock: task 0682) and one object of loose grains.

Three states:
* **playing / scrubbing** with a read path: the soil at frame f is worked out from the path alone, always in the same
  steps, with a kept state every ``MARK`` frames – the same frame always looks the same, whatever way it was reached;
* **no path read yet:** from the frame before to this one, with a straight line between;
* **dragging** (the frame stands still, a tool moves): on top of the frame's soil, in real time, until the frame changes.
Ctrl+Z puts the tools back: the soil goes back to the state kept when they stood there.

Nothing here waits: a jump over many frames is worked out in pieces of ``BUDGET`` s, the view shows how far it is.
"""

from __future__ import annotations

import math
import time

import bpy
import numpy as np
from bpy.app.handlers import persistent

import soil

T = soil.TILE
N = T + 1
SLOTS = 128
MARK = 5
BUDGET = 0.03
GRAINS = 6000
TAG = "fr_soil"
LIVE: dict = {}                     # scene name -> Live
LOG = {"ms": [], "sim": [], "draw": []}


def _faces(n):
    i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1))
    a = (j * n + i).reshape(-1)
    return np.stack([a, a + 1, a + n + 1, a + n], 1).astype(np.int32)


def _mesh(name, co, faces):
    me = bpy.data.meshes.new(name)
    _fill(me, co, faces)
    return me


def _fill(me, co, faces):
    me.clear_geometry()
    me.vertices.add(len(co))
    if len(co):
        me.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(co, np.float32).reshape(-1))
    me.loops.add(len(faces) * 4)
    me.polygons.add(len(faces))
    if len(faces):
        me.attributes[".corner_vert"].data.foreach_set("value", np.ascontiguousarray(faces, np.int32).reshape(-1))
        me.polygons.foreach_set("loop_start", np.arange(0, len(faces) * 4, 4, dtype=np.int32))
    me.update(calc_edges=True)


def _set(me, name, kind, key, a):
    at = me.attributes.get(name) or me.attributes.new(name, kind, "POINT")
    at.data.foreach_set(key, np.ascontiguousarray(a, np.float32).reshape(-1))


class Live:
    def __init__(self, scene, tools, kind="Dry sand", base=None, rect=(-4.0, -4.0, 12.0, 4.0), press=(), cell=soil.CELL,
                 material=None, tile_step=20):
        """``tools``: objects (meshes) that move the ground; ``press``: those that roll (wheels, tracks)."""
        self.scene = scene.name
        self.field = soil.Field(base, cell, kind)
        self.names = [ob.name for ob in tools]
        dg = bpy.context.evaluated_depsgraph_get()
        made = []
        for ob in tools:
            me = ob.evaluated_get(dg).to_mesh()
            me.calc_loop_triangles()
            v = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", v)
            t = np.empty(len(me.loop_triangles) * 3, np.int32)
            me.loop_triangles.foreach_get("vertices", t)
            sc = np.array(ob.matrix_world.to_scale())
            made.append(soil.Tool(v.reshape(-1, 3) * sc, t.reshape(-1, 3), press=ob.name in {p.name for p in press},
                                  cell=cell))
            ob.evaluated_get(dg).to_mesh_clear()
        self.sim = soil.Sim(self.field, made)
        self.sim.want_grains = True
        self.fps = scene.render.fps / scene.render.fps_base
        self.rect = rect
        self.tile_step = tile_step
        self.path = None                    # {frame: [4 x 4 …]} read along the animation
        self.marks: dict = {}
        self.frame = None                   # the frame the sim stands at (None = nothing done yet)
        self.exact = True
        self.want = None                    # the frame asked for (still catching up)
        self.drag = None                    # last drag step's time, or None
        self.history = []                   # [(tool places, state)] for Ctrl+Z
        self.shown: dict = {}               # tile -> slot
        self.drawn = [None] * SLOTS         # what each slot shows: the tile's arrays (identity)
        self.gr = np.zeros((GRAINS, 7), np.float32)     # x y z vx vy vz age(s); age < 0 = unused
        self.gr[:, 6] = -1
        self.gnext = 0
        self.holes = None
        self._objects(scene, material)
        self.reset(scene)

    # ---- objects, made once ---------------------------------------------------------------------------------------------
    def _objects(self, scene, material):
        coll = bpy.data.collections.new("FR soil")
        coll[TAG] = 1
        f = _faces(N)
        self.tiles = []
        for k in range(SLOTS):
            me = bpy.data.meshes.new(f"FR soil {k}")
            if material:
                me.materials.append(material)
            ob = bpy.data.objects.new(f"FR soil {k}", me)
            ob.hide_select = True
            coll.objects.link(ob)
            self.tiles.append(ob.name)
        self.faces = f
        me = bpy.data.meshes.new("FR soil ground")
        if material:
            me.materials.append(material)
        g = bpy.data.objects.new("FR soil ground", me)
        g.hide_select = True
        coll.objects.link(g)
        self.ground = g.name
        me = bpy.data.meshes.new("FR soil grains")
        me.vertices.add(GRAINS)
        ob = bpy.data.objects.new("FR soil grains", me)
        ob.hide_select = True
        coll.objects.link(ob)
        self.grain_ob = ob.name
        ng = bpy.data.node_groups.new("FR soil grains", "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        n = ng.nodes
        gi, go = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
        mp = n.new("GeometryNodeMeshToPoints")
        ra = n.new("GeometryNodeInputNamedAttribute")
        ra.data_type = "FLOAT"
        ra.inputs["Name"].default_value = "fr_r"
        inst = n.new("GeometryNodeInstanceOnPoints")
        ico = n.new("GeometryNodeMeshIcoSphere")
        ico.inputs["Radius"].default_value = 1.0
        ico.inputs["Subdivisions"].default_value = 1
        sm = n.new("GeometryNodeSetMaterial")
        sm.inputs["Material"].default_value = material
        cmp_ = n.new("FunctionNodeCompare")
        cmp_.data_type = "FLOAT"
        lk = ng.links
        lk.new(gi.outputs[0], mp.inputs["Mesh"])
        lk.new(ra.outputs["Attribute"], cmp_.inputs[0])
        cmp_.inputs[1].default_value = 1e-5
        lk.new(cmp_.outputs["Result"], mp.inputs["Selection"])
        lk.new(mp.outputs["Points"], inst.inputs["Points"])
        lk.new(ico.outputs["Mesh"], inst.inputs["Instance"])
        lk.new(ra.outputs["Attribute"], inst.inputs["Scale"])
        lk.new(inst.outputs["Instances"], sm.inputs["Geometry"])
        lk.new(sm.outputs["Geometry"], go.inputs[0])
        ob.modifiers.new("FR soil grains", "NODES").node_group = ng
        scene.collection.children.link(coll)
        self.coll = coll.name

    # ---- drawing ----------------------------------------------------------------------------------------------------------
    def _tile_arrays(self, tx, ty):
        c = self.field.cell
        S, L = self.field.read(tx * T - 1, ty * T - 1, (tx + 1) * T + 2, (ty + 1) * T + 2)
        gx = (S[1:-1, :-2] - S[1:-1, 2:]) / (2 * c)
        gy = (S[:-2, 1:-1] - S[2:, 1:-1]) / (2 * c)
        nrm = np.stack([gx, gy, np.ones_like(gx)], -1)
        nrm /= np.sqrt((nrm ** 2).sum(-1, keepdims=True))
        x, y = np.meshgrid(np.arange(N) * c, np.arange(N) * c)
        return (np.stack([x, y, S[1:-1, 1:-1]], -1).reshape(-1, 3), nrm.reshape(-1, 3),
                np.minimum(L[1:-1, 1:-1] / 0.03, 1.0).reshape(-1))

    def draw(self, all_=False):
        t0 = time.perf_counter()
        f = self.field
        # a tile's rim and normals use its neighbours' first cells: a changed tile redraws those beside it that show it
        have = f.tiles
        if all_:
            self.drawn = [None] * SLOTS
        lost = [k for k in self.shown if k not in have]
        for k in lost:
            slot = self.shown.pop(k)
            ob = bpy.data.objects.get(self.tiles[slot])
            if ob is not None and len(ob.data.vertices):
                ob.data.clear_geometry()
                ob.data.update()
            self.drawn[slot] = None
        used = set(self.shown.values())
        free = [s for s in range(SLOTS) if s not in used]
        wrote = 0
        for key in sorted(have):
            slot = self.shown.get(key)
            if slot is None:
                if not free:
                    continue
                slot = free.pop(0)
                self.shown[key] = slot
                self.drawn[slot] = None
            near = tuple(id(have.get((key[0] + a, key[1] + b))) for a in (-1, 0, 1) for b in (-1, 0, 1))
            if self.drawn[slot] is not None and self.drawn[slot][0] == near:
                continue
            ob = bpy.data.objects.get(self.tiles[slot])
            if ob is None:
                continue
            co, nrm, loose = self._tile_arrays(*key)
            me = ob.data
            if len(me.vertices) != N * N:
                _fill(me, co, self.faces)
                c = f.cell
                ob.location = ((key[0] * T + 0.5) * c, (key[1] * T + 0.5) * c, 0.0)
            else:
                me.attributes["position"].data.foreach_set("vector", co.astype(np.float32).reshape(-1))
            _set(me, "custom_normal", "FLOAT_VECTOR", "vector", nrm)
            _set(me, "fr_loose", "FLOAT", "value", loose)
            me.update()
            self.drawn[slot] = (near, tuple(have.get((key[0] + a, key[1] + b)) for a in (-1, 0, 1) for b in (-1, 0, 1)))
            wrote += 1
        holes = frozenset(self.shown)
        if holes != self.holes or all_:
            self._ground(holes)
            self.holes = holes
        LOG["draw"].append((time.perf_counter() - t0) * 1000)
        return wrote

    def _ground(self, holes):
        """The undug ground: a sheet of 0.5 m squares (as the app's terrain) without the dug tiles."""
        ob = bpy.data.objects.get(self.ground)
        if ob is None:
            return
        c = self.field.cell
        st = self.tile_step
        n = T // st
        x0, y0, x1, y1 = (math.floor(v / (T * c)) for v in self.rect)
        i = np.arange(x0 * n, (x1 + 1) * n + 1)
        j = np.arange(y0 * n, (y1 + 1) * n + 1)
        X, Y = np.meshgrid((i * st + 0.5) * c, (j * st + 0.5) * c)
        co = np.stack([X, Y, np.asarray(self.field.base(X, Y))], -1).reshape(-1, 3)
        w = len(i)
        ii, jj = np.meshgrid(np.arange(w - 1), np.arange(len(j) - 1))
        keep = np.array([((a + x0 * n) // n, (b + y0 * n) // n) not in holes for a, b in zip(ii.ravel(), jj.ravel())])
        a = (jj * w + ii).ravel()[keep]
        _fill(ob.data, co, np.stack([a, a + 1, a + w + 1, a + w], 1))
        ob.data.shade_smooth()

    # ---- loose grains (looks only) ---------------------------------------------------------------------------------------
    def _grains(self, dt):
        g = self.gr
        soilk = self.field.soil
        for rows in self.sim.grains:
            n = min(len(rows), int(1200 * dt * 10))
            if n < 1:
                continue
            r = rows[:n]
            k = (self.gnext + np.arange(n)) % GRAINS
            self.gnext = (self.gnext + n) % GRAINS
            h1 = soil.noise(k, k * 7 + int(self.sim.t * 997))
            h2 = soil.noise(k * 3, k + int(self.sim.t * 991))
            g[k, 0] = r[:, 0] + (h1 - 0.5) * 0.03
            g[k, 1] = r[:, 1] + (h2 - 0.5) * 0.03
            g[k, 2] = r[:, 2] + 0.01
            g[k, 3] = np.clip(r[:, 3], -1, 1) * 0.6 + (h1 - 0.5) * 0.4
            g[k, 4] = np.clip(r[:, 4], -1, 1) * 0.6 + (h2 - 0.5) * 0.4
            g[k, 5] = 0.25 + 0.5 * h1
            g[k, 6] = 0.0
        on = g[:, 6] >= 0
        if on.any():
            g[on, 5] -= 9.81 * dt
            g[on, :3] += g[on, 3:6] * dt
            c = self.field.cell
            i, j = np.floor(g[on, 0] / c).astype(int), np.floor(g[on, 1] / c).astype(int)
            z = np.empty(len(i), np.float32)
            for t in {(a, b) for a, b in zip(i // T, j // T)}:
                m = (i // T == t[0]) & (j // T == t[1])
                z[m] = self.field.tile(*t)[0][j[m] - t[1] * T, i[m] - t[0] * T]
            low = g[on, 2] < z + 0.004
            q = g[on]
            q[low, 2] = z[low] + 0.004
            q[low, 3:5] *= 0.7
            q[low, 5] = 0
            q[:, 6] += dt
            q[q[:, 6] > 4.0, 6] = -1
            g[on] = q
        ob = bpy.data.objects.get(self.grain_ob)
        if ob is None or len(ob.data.vertices) != GRAINS:
            return
        size = 0.004 + soilk.lumps * 0.12
        r = np.where(g[:, 6] >= 0, size * (0.5 + 1.2 * soil.noise(np.arange(GRAINS), 3) ** 2), 0).astype(np.float32)
        r *= np.clip((4.0 - g[:, 6]) / 0.8, 0, 1)
        ob.data.attributes["position"].data.foreach_set("vector", g[:, :3].astype(np.float32).reshape(-1))
        _set(ob.data, "fr_r", "FLOAT", "value", r)
        _set(ob.data, "fr_loose", "FLOAT", "value", np.ones(GRAINS))
        ob.data.update()

    # ---- the tools ---------------------------------------------------------------------------------------------------------
    def places(self):
        out = []
        for n in self.names:
            ob = bpy.data.objects.get(n)
            if ob is None:
                out.append(None)
                continue
            M = np.array(ob.matrix_world, dtype=np.float64)
            s = np.sqrt((M[:3, :3] ** 2).sum(0))
            M[:3, :3] /= np.where(s > 1e-9, s, 1.0)
            out.append(M)
        return out

    @staticmethod
    def same(A, B, eps=2e-5):
        return len(A) == len(B) and all((a is None) == (b is None) and (a is None or np.abs(a - b).max() < eps)
                                        for a, b in zip(A, B))

    def read_path(self, scene):
        """Read every tool's place along the animation once (as Build does for hoses and cables)."""
        keep = scene.frame_current
        self.busy = True
        path = {}
        try:
            for f in range(scene.frame_start, scene.frame_end + 1):
                scene.frame_set(f)
                path[f] = self.places()
        finally:
            scene.frame_set(keep)
            self.busy = False
        old = self.path or self.old
        self.path = path
        self.old = None
        self.rough = {}
        # everything before the first changed frame stays good
        first = scene.frame_start
        if old:
            for f in sorted(path):
                if f not in old or not self.same(old[f], path[f], 1e-7):
                    break
                first = f + 1
        self.marks = {f: s for f, s in self.marks.items() if f < first}
        self.frame = None
        self.exact = True
        return first

    busy = False

    def reset(self, scene):
        self.sim.back(({}, {}, 0.0, [None] * len(self.sim.tools), 0.0, 0.0, 0.0, 0.0))
        self.start = self.sim.keep()
        self.marks = {}                     # kept states of the exact run
        self.rough = {}                     # … and of a run without a read path
        self.frame = None
        self.exact = True
        self.drag = None
        self.history = []
        self.gr[:, 6] = -1
        self.last = self.places()
        self.sim.step(self.last, 0.0)
        self.frame = scene.frame_current
        self.draw(all_=True)

    # ---- frames ------------------------------------------------------------------------------------------------------------
    def _to(self, f, budget):
        """The soil at frame f from the read path, in the same steps whatever way it is reached. True = there."""
        f0 = min(self.path)
        f = min(max(f, f0), max(self.path))
        t0 = time.perf_counter()
        if self.frame is None or self.frame > f or self.frame < f0:
            good = [m for m in self.marks if m <= f]
            if good:
                m = max(good)
                self.sim.back(self.marks[m])
                self.frame = m
            else:
                self.sim.back(self.start)
                self.sim.step(self.path[f0], 0.0)
                self.frame = f0
                self.marks[f0] = self.sim.keep()
            self.gr[:, 6] = -1
        else:                                                   # a kept state nearer than where the sim stands
            good = [m for m in self.marks if self.frame < m <= f]
            if good and max(good) > self.frame:
                m = max(good)
                self.sim.back(self.marks[m])
                self.frame = m
        while self.frame < f:
            self.sim.step(self.path[self.frame + 1], 1.0 / self.fps)
            self.frame += 1
            if (self.frame - f0) % MARK == 0 and self.frame not in self.marks:
                self.marks[self.frame] = self.sim.keep()
            if budget and time.perf_counter() - t0 > budget and self.frame < f:
                return False
        return True

    def on_frame(self, scene, wait=False):
        if self.busy:
            return
        t0 = time.perf_counter()
        f = scene.frame_current
        now = self.places()
        if self.drag is not None:                               # what was tried by hand goes when the frame changes
            self.drag = None
            if self.base is not None:
                self.sim.back(self.base[1])
                self.frame = self.base[0]
        if self.path is not None and f in self.path and not self.same(self.path[f], now):
            self.old, self.path = self.path, None               # the motion was changed: read it again when it is quiet
            self.exact = False
            self.stale = time.perf_counter()
        if self.path is not None and f in self.path:
            old = self.frame
            there = self._to(f, 0 if wait else BUDGET)
            self.want = None if there else f
            if not there:
                _tick_on()
            step = 1.0 / self.fps if old is not None and 0 < (self.frame - old) <= 3 else 0.0
        else:
            d = f - (self.frame if self.frame is not None else f)
            good = [m for m in self.rough if m <= f]
            if d < 0:
                if good:
                    self.sim.back(self.rough[max(good)])
                    d = f - max(good)
                else:
                    self.sim.back(self.start)
                    self.sim.step(now, 0.0)
                    d = 0
            if d > 0:
                self.sim.step(now, d / self.fps)
                self.exact = False
            if f % MARK == 0:
                self.rough[f] = self.sim.keep()
            self.frame = f
            step = d / self.fps if d <= 3 else 0.0
        LOG["sim"].append((time.perf_counter() - t0) * 1000)
        if step:
            self._grains(step)
        self.draw()
        self.last = now
        LOG["ms"].append((time.perf_counter() - t0) * 1000)

    stale = None
    base = None
    old = None                              # the path before the motion was changed

    # ---- dragging -----------------------------------------------------------------------------------------------------------
    def on_move(self, scene):
        if self.busy:
            return
        now = self.places()
        if self.same(now, self.last, 1e-6):
            return
        t0 = time.perf_counter()
        if self.drag is None:
            self.base = (self.frame, self.sim.keep())
            self.history.append(([None if p is None else p.copy() for p in self.last], self.sim.keep()))
            dt = 1 / 25
        else:
            dt = min(max(t0 - self.drag, 0.0), 0.1)
            if t0 - self.drag > 0.4:                            # a new drag: a place Ctrl+Z may come back to
                self.history.append(([None if p is None else p.copy() for p in self.last], self.sim.keep()))
        self.history = self.history[-60:]
        self.sim.step(now, dt)
        LOG["sim"].append((time.perf_counter() - t0) * 1000)
        self._grains(dt)
        self.draw()
        self.drag = time.perf_counter()
        self.last = now
        LOG["ms"].append((time.perf_counter() - t0) * 1000)
        _tick_on()

    def on_undo(self, scene):
        now = self.places()
        best = None
        for k in range(len(self.history) - 1, -1, -1):
            if self.same(self.history[k][0], now, 1e-4):
                best = k
                break
        if best is not None:
            if not (self.history and self.same(self.last, now)):
                self.history.append(([None if p is None else p.copy() for p in self.last], self.sim.keep()))   # redo
                self.sim.back(self.history[best][1])
        self.last = now
        self.gr[:, 6] = -1
        self.draw(all_=True)

    def tick(self, scene):
        """Between events: go on sliding after a drag, catch up with a jump, read a changed motion again."""
        if self.busy:
            return False
        if self.want is not None and self.path is not None:
            if scene.frame_current != self.want:
                self.want = None
                return True
            there = self._to(self.want, BUDGET)
            self.draw()
            if there:
                self.want = None
            return True
        if self.stale is not None and time.perf_counter() - self.stale > 0.3 and not _playing():
            self.stale = None
            self.read_path(scene)
            self.on_frame(scene)
            return True
        if self.drag is not None and self.sim.awake:
            if time.perf_counter() - self.drag < 6.0:
                self.sim.step(self.last, 0.04)
                self._grains(0.04)
                self.draw()
                return True
        on = self.gr[:, 6] >= 0
        if self.drag is not None and on.any():
            self._grains(0.04)
            return True
        return self.stale is not None

    def summary(self):
        return f"{len(self.field.tiles)} tiles, {len(self.marks)} kept states, " + ("exact" if self.exact else "by hand")


def _playing():
    wm = bpy.context.window_manager
    return bool(wm) and any(w.screen.is_animation_playing for w in wm.windows)


def _tick():
    again = False
    for name, lv in list(LIVE.items()):
        sc = bpy.data.scenes.get(name)
        if sc is not None:
            again = lv.tick(sc) or again
    if again:
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                if a.type == "VIEW_3D":
                    a.tag_redraw()
        return 0.04
    return None


def _tick_on():
    if not bpy.app.background and not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=0.02)


_IN = {"n": 0}


@persistent
def on_frame(scene, _dg=None):
    lv = LIVE.get(scene.name)
    if lv is None or _IN["n"]:
        return
    _IN["n"] += 1
    try:
        lv.on_frame(scene, wait=bpy.app.background)
    finally:
        _IN["n"] -= 1


@persistent
def on_deps(scene, _dg=None):
    lv = LIVE.get(scene.name)
    if lv is None or _IN["n"] or _playing():
        return
    _IN["n"] += 1
    try:
        if scene.frame_current == lv.frame or lv.drag is not None or lv.want is not None:
            lv.on_move(scene)
    finally:
        _IN["n"] -= 1


@persistent
def undo_pre(*_a):
    _IN["n"] += 1


@persistent
def undo_post(scene, *_a):
    _IN["n"] = 0
    lv = LIVE.get(scene.name)
    if lv is not None:
        _IN["n"] += 1
        try:
            lv.on_undo(scene)
        finally:
            _IN["n"] = 0


def start(scene, tools, **kw):
    stop(scene)
    lv = LIVE[scene.name] = Live(scene, tools, **kw)
    h = bpy.app.handlers
    for lst, fn in ((h.frame_change_post, on_frame), (h.depsgraph_update_post, on_deps), (h.undo_pre, undo_pre),
                    (h.redo_pre, undo_pre), (h.undo_post, undo_post), (h.redo_post, undo_post)):
        if fn not in lst:
            lst.append(fn)
    return lv


def stop(scene):
    LIVE.pop(scene.name, None)
    for c in [c for c in bpy.data.collections if c.get(TAG)]:
        for ob in list(c.objects):
            me = ob.data
            bpy.data.objects.remove(ob)
            if me.users == 0:
                bpy.data.meshes.remove(me)
        bpy.data.collections.remove(c)


def sand_material(kind="Dry sand"):
    """Shader nodes only. ``fr_loose`` 0 … 1: dug soil is darker (damp) or lighter, and rougher."""
    col = {"Dry sand": ((0.56, 0.42, 0.26), (0.42, 0.29, 0.165)), "Wet sand": ((0.25, 0.17, 0.095), (0.16, 0.105, 0.06)),
           "Clay": ((0.26, 0.17, 0.10), (0.19, 0.12, 0.075)), "Gravel": ((0.33, 0.31, 0.28), (0.27, 0.25, 0.22)),
           "Mud": ((0.12, 0.085, 0.055), (0.085, 0.06, 0.04))}[kind]
    m = bpy.data.materials.new("FR soil " + kind)
    m.diffuse_color = (*col[0], 1)
    m.use_nodes = True
    nt = m.node_tree
    n, lk = nt.nodes, nt.links
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.95 if kind != "Mud" else 0.35
    b.inputs["Specular IOR Level"].default_value = 0.2 if kind != "Mud" else 0.5
    geo = n.new("ShaderNodeNewGeometry")
    at = n.new("ShaderNodeAttribute")
    at.attribute_name = "fr_loose"
    big = n.new("ShaderNodeTexNoise")
    big.inputs["Scale"].default_value = 1.7
    big.inputs["Detail"].default_value = 5
    fine = n.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 420.0
    fine.inputs["Detail"].default_value = 3
    mid = n.new("ShaderNodeTexNoise")
    mid.inputs["Scale"].default_value = 38.0
    mid.inputs["Detail"].default_value = 6
    for t in (big, fine, mid):
        lk.new(geo.outputs["Position"], t.inputs["Vector"])
    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*col[0], 1)
    mix.inputs["B"].default_value = (*col[1], 1)
    lk.new(at.outputs["Fac"], mix.inputs["Factor"])
    hsv = n.new("ShaderNodeHueSaturation")
    add = n.new("ShaderNodeMath")
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.9
    add.inputs[2].default_value = 0.55
    lk.new(fine.outputs["Fac"], add.inputs[0])
    mul = n.new("ShaderNodeMath")
    mul.operation = "MULTIPLY_ADD"
    mul.inputs[1].default_value = 0.5
    lk.new(big.outputs["Fac"], mul.inputs[0])
    sub = n.new("ShaderNodeMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = 0.25
    lk.new(add.outputs[0], sub.inputs[0])
    lk.new(sub.outputs[0], mul.inputs[2])
    lk.new(mul.outputs[0], hsv.inputs["Value"])
    lk.new(mix.outputs["Result"], hsv.inputs["Color"])
    lk.new(hsv.outputs["Color"], b.inputs["Base Color"])
    b1 = n.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.6
    b1.inputs["Distance"].default_value = 0.0025
    b2 = n.new("ShaderNodeBump")
    b2.inputs["Distance"].default_value = 0.03
    st = n.new("ShaderNodeMath")
    st.operation = "MULTIPLY_ADD"
    st.inputs[1].default_value = 0.55
    st.inputs[2].default_value = 0.12
    lk.new(at.outputs["Fac"], st.inputs[0])
    lk.new(st.outputs[0], b2.inputs["Strength"])
    lk.new(mid.outputs["Fac"], b2.inputs["Height"])
    lk.new(fine.outputs["Fac"], b1.inputs["Height"])
    lk.new(b2.outputs["Normal"], b1.inputs["Normal"])
    lk.new(b1.outputs["Normal"], b.inputs["Normal"])
    return m
