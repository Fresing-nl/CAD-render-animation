"""Task 0796 prototype (never merged): the Live water in the app's own 3D view.

``add(scene, water_id, things)`` lays a patch over a river of ``maker_water``; from then on

* **playing** and **scrubbing**: the water at a frame is worked out from the things' path up to that frame (read once),
  kept per frame, so going back is instant and the same frame always looks the same;
* **dragging** a thing: the water moves by itself (a timer) until it has calmed down;
* **Ctrl+Z**, a changed path: the kept frames from the first changed one on are thrown away.

Nothing here makes a datablock after ``add`` (CLAUDE.md 8, task 0682): the meshes are rewritten in place."""
import math
import os
import sys
import time

import bpy
import numpy as np
from bpy.app.handlers import persistent

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flowpatch as FP          # noqa: E402
import fr                       # noqa: E402
import shapes                   # noqa: E402

F = np.float32
NAME = "FR moving water"
SPRAY = "FR moving water spray"
SLICE = 0.12                    # s a frame change may work before it shows what it has (films and measurements: 1e9)
FULL_EVERY = 12                 # a complete state every so many frames (the rest: what is drawn)
W = None                        # the one patch at work (prototype: one)


def gpu_patch():
    """The graphics card's solver when Blender has a card to use, else NumPy."""
    if os.environ.get("FR0796_CPU"):
        return FP.Patch
    try:
        import gpu
        if bpy.app.background:
            gpu.init()
        gpu.platform.renderer_get()
        import flow_gpu
        flow_gpu.shaders()
        return flow_gpu.GpuPatch
    except Exception as e:                    # noqa: BLE001
        print("0796: no compute shaders here, the processor works it out:", e)
        return FP.Patch


def _tri(Z, fx, fy, j, i):
    """The app's river mesh read between its points: the same two triangles per cell."""
    a, b, c, d = Z[j, i], Z[j, i + 1], Z[j + 1, i + 1], Z[j + 1, i]
    return np.where(fx >= fy, a + (b - a) * fx + (c - b) * fy, a + (d - a) * fy + (c - d) * fx)


def _under(d, wet, T, passes=5):
    """Inside a thing the water is not seen: its height there comes from round it (else water climbs up in a wheel)."""
    m = T > 0.02
    if not m.any():
        return d, wet
    J, I = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
    q = (slice(max(J[0] - 2, 0), J[-1] + 3), slice(max(I[0] - 2, 0), I[-1] + 3))
    a, k, m = d[q], (wet[q] & ~m[q]).astype(F), m[q]
    a = np.where(m, 0, a * k)
    for _ in range(passes):
        P, K = np.pad(a, 1), np.pad(k, 1)
        n = K[:-2, 1:-1] + K[2:, 1:-1] + K[1:-1, :-2] + K[1:-1, 2:]
        s = P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]
        new = m & (k == 0) & (n > 0)
        a = np.where(new, s / np.maximum(n, 1), a)
        k = np.where(new, F(1), k)
    d[q] = np.where(m, a, d[q])
    wet[q] = np.where(m, k > 0, wet[q])
    return d, wet


class Water:
    def __init__(self, scene, water_id, things, rect, dx, waves=True, cls=None):
        MT, MW = fr.mod("blender.maker_terrain"), fr.mod("blender.maker_water")
        t = MT.current(scene)
        st = t.stamp(water_id)
        s = t.step
        X0, Y0 = t.rect[0], t.rect[1]
        snap = lambda v, o: o + round((v - o) / s) * s          # noqa: E731 – the river's own grid lines
        x0, y0, x1, y1 = snap(rect[0], X0), snap(rect[1], Y0), snap(rect[2], X0), snap(rect[3], Y0)
        nx, ny = int(round((x1 - x0) / dx)), int(round((y1 - y0) / dx))
        body = MW.water(scene).body(water_id)
        GX, GY = t.grid((slice(0, t.h.shape[0]), slice(0, t.h.shape[1])))
        SZ = np.asarray(st.surface(GX, GY), np.float64)
        H = t.h.astype(np.float64)

        def at(Z, x, y):
            fx, fy = (x - X0) / s, (y - Y0) / s
            i = np.clip(np.floor(fx + 1e-9).astype(int), 0, Z.shape[1] - 2)
            j = np.clip(np.floor(fy + 1e-9).astype(int), 0, Z.shape[0] - 2)
            return _tri(Z, fx - i, fy - j, j, i)
        xc, yc = x0 + (np.arange(nx) + 0.5) * dx, y0 + (np.arange(ny) + 0.5) * dx
        xe, ye = x0 + np.arange(nx + 1) * dx, y0 + np.arange(ny + 1) * dx
        XC, YC = np.meshgrid(xc, yc)
        XE, YE = np.meshgrid(xe, ye)
        self.edge_app = at(SZ, XE, YE).astype(F)
        kw = {}
        if hasattr(st, "speed"):
            n = st._sn(XE, YE)[2]
            area = 2 / 3 * st.width * st.depth
            kw["psi"] = FP.psi_of(n, st.width, st.speed() * area)
        cls = cls or gpu_patch()
        self.p = cls(x0, y0, dx, at(H, XC, YC), at(SZ, XC, YC), fps=scene.render.fps / scene.render.fps_base,
                     manning=0.035, waves=waves, **kw)
        self.water_id, self.scene_name = water_id, scene.name
        self.rect = (x0, y0, x1, y1)
        self.things = []
        for ob, wheel in things:
            me = ob.data
            me.calc_loop_triangles()
            V = np.zeros(len(me.vertices) * 3, F)
            me.vertices.foreach_get("co", V)
            T = np.zeros(len(me.loop_triangles) * 3, np.int32)
            me.loop_triangles.foreach_get("vertices", T)
            sc = np.array(ob.matrix_world.to_scale())
            P = shapes.of_mesh(V.reshape(-1, 3) * sc, T.reshape(-1, 3), dx * 0.24) / sc
            self.things.append((ob.name, FP.Body(P, ob.name, wheel)))
        self.path = {}                 # frame -> [4x4 per thing]
        self.full, self.seen = {}, {}
        self.f = None                  # the frame the solver's state belongs to
        self.mode = "time"
        self.last = None
        self.calm = 0
        self.pre = 0                   # pictures of the settling before the first frame done so far
        self.times = {}
        self.mats_now = None
        self._mesh(scene, body, st)
        self.start = scene.frame_start
        self.zero = self.p.state()

    # ------------------------------------------------------------------------------------------------ the meshes

    def _mesh(self, scene, body, st):
        MW = fr.mod("blender.maker_water")
        p = self.p
        nx, ny = p.nx, p.ny
        river = MW.objects(scene)[self.water_id]
        self.river = river.name
        # the app's river without the patch's window (the build: the river writes its own mesh with the hole)
        me = river.data
        nv = len(me.vertices)
        V = np.zeros(nv * 3, F)
        me.vertices.foreach_get("co", V)
        V = V.reshape(-1, 3)
        T = np.zeros(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", T)
        T = T.reshape(-1, 3)
        c = V[T].mean(1)
        x0, y0, x1, y1 = self.rect
        inn = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1)
        A = {}
        for n in ("fr_depth", "fr_flow"):
            at = me.attributes.get(n)
            if at is not None:
                k = 1 if at.data_type == "FLOAT" else 2
                a = np.zeros(nv * k, F)
                at.data.foreach_get("value" if k == 1 else "vector", a)
                A[n] = a.reshape(-1, k) if k == 2 else a
        self.river_was = (V.copy(), T.copy(), {k: a.copy() for k, a in A.items()})
        MW._write_mesh(me, V, T[~inn], A)
        # the patch: a point on every cell corner
        X, Y = np.meshgrid(p.x0 + np.arange(nx + 1) * p.dx, p.y0 + np.arange(ny + 1) * p.dx)
        co = np.stack([X, Y, self.edge_app], -1).reshape(-1, 3).astype(F)
        k = np.arange((ny + 1) * (nx + 1)).reshape(ny + 1, nx + 1)
        near = np.zeros((ny, nx), bool)                      # only where water can come: 1.2 m round the river's water
        r = int(1.2 / p.dx)
        w = p.h0 > 0
        c = np.cumsum(np.cumsum(np.pad(w.astype(np.int32), ((1, 0), (1, 0))), 0), 1)
        j0, j1 = np.maximum(np.arange(ny) - r, 0), np.minimum(np.arange(ny) + r + 1, ny)
        i0, i1 = np.maximum(np.arange(nx) - r, 0), np.minimum(np.arange(nx) + r + 1, nx)
        near = (c[np.ix_(j1, i1)] - c[np.ix_(j0, i1)] - c[np.ix_(j1, i0)] + c[np.ix_(j0, i0)]) > 0
        q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1)[near]
        used = np.unique(q)
        self.used = used
        remap = np.full(k.size, -1)
        remap[used] = np.arange(len(used))
        q = remap[q]
        self.co = co[used]
        me = bpy.data.meshes.new(NAME)
        me.vertices.add(len(used))
        me.vertices.foreach_set("co", self.co.reshape(-1))
        me.loops.add(q.size)
        me.loops.foreach_set("vertex_index", q.reshape(-1).astype(np.int32))
        me.polygons.add(len(q))
        me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32))
        me.update(calc_edges=True)
        me.polygons.foreach_set("use_smooth", np.ones(len(q), bool))
        for n, ty in (("fr_depth", "FLOAT"), ("fr_foam", "FLOAT"), ("fr_stir", "FLOAT"), ("fr_mix", "FLOAT"),
                      ("fr_flow", "FLOAT2"), ("fr_c1", "FLOAT2"), ("fr_c2", "FLOAT2")):
            me.attributes.new(n, ty, "POINT")
        if hasattr(st, "flow"):
            s, n = st.flow(self.co[:, 0].astype(float), self.co[:, 1].astype(float))
            me.attributes["fr_flow"].data.foreach_set("vector", np.stack([s, n], -1).astype(F).reshape(-1))
        ob = bpy.data.objects.new(NAME, me)
        river.users_collection[0].objects.link(ob)
        ob.hide_select = True
        import looks
        me.materials.append(looks.water(river.data.materials[0]))
        sm = bpy.data.meshes.new(SPRAY)
        for n, ty in (("radius", "FLOAT"), ("speed", "FLOAT_VECTOR")):
            sm.attributes.new(n, ty, "POINT")
        so = bpy.data.objects.new(SPRAY, sm)
        river.users_collection[0].objects.link(so)
        so.hide_select = True
        looks.spray(so)

    def _corner(self, A):
        """A value per cell -> per corner (the mean of its four cells), only the points used."""
        a = np.pad(A, 1, mode="edge")
        c = F(0.25) * (a[:-1, :-1] + a[1:, :-1] + a[:-1, 1:] + a[1:, 1:])
        return c.reshape(-1)[self.used]

    def picture(self):
        """What is drawn, from the solver's state now."""
        p = self.p
        s = p.surface()
        d = s - p.app
        wet = p.h > 0.004
        d, wet = _under(d.copy(), wet.copy(), p.Tw)
        # a wet cell beside a dry one keeps its own height at their corner (else the water's rim dips on a bank)
        w = np.pad(wet.astype(F), 1, mode="edge")
        g = np.pad(np.where(wet, d, 0).astype(F), 1, mode="edge")
        n = w[:-1, :-1] + w[1:, :-1] + w[:-1, 1:] + w[1:, 1:]
        m = (g[:-1, :-1] + g[1:, :-1] + g[:-1, 1:] + g[1:, 1:]) / np.maximum(n, 1)
        dc = np.where(n > 0, m, 0)
        dc[0], dc[-1], dc[:, 0], dc[:, -1] = 0, 0, 0, 0          # the border IS the app's river
        z = (self.edge_app + dc).reshape(-1)[self.used]
        uc = getattr(p, "uc", None)
        if uc is None:
            stir = np.zeros_like(p.h)
        else:
            u0 = F(0.5) * (p.u0[:, 1:] + p.u0[:, :-1])
            v0 = F(0.5) * (p.v0[1:] + p.v0[:-1])
            stir = np.clip(np.hypot(uc - u0, p.vc - v0) / F(1.5), 0, 1) * p.show * wet
        D = p.drops
        return dict(z=z.astype(F), foam=self._corner(p.foam * p.show), stir=self._corner(stir), depth=self._corner(p.h),
                    c1=np.stack([self._corner(p.c[0][..., k]) for k in (0, 1)], -1),
                    c2=np.stack([self._corner(p.c[1][..., k]) for k in (0, 1)], -1), mix=float(getattr(p, "mix", 1.0)),
                    drops=(D.x.copy(), D.w.copy(), D.r.copy()))

    def show(self, pic):
        t0 = time.perf_counter()
        ob, so = bpy.data.objects.get(NAME), bpy.data.objects.get(SPRAY)
        if ob is None or so is None:
            return
        me = ob.data
        self.co[:, 2] = pic["z"]
        me.attributes["position"].data.foreach_set("vector", self.co.reshape(-1))
        A = me.attributes
        A["fr_foam"].data.foreach_set("value", pic["foam"])
        A["fr_stir"].data.foreach_set("value", pic["stir"])
        A["fr_depth"].data.foreach_set("value", pic["depth"])
        A["fr_mix"].data.foreach_set("value", np.full(len(self.co), pic["mix"], F))
        A["fr_c1"].data.foreach_set("vector", pic["c1"].reshape(-1))
        A["fr_c2"].data.foreach_set("vector", pic["c2"].reshape(-1))
        me.update()
        x, w, r = pic["drops"]
        sm = so.data
        if len(sm.vertices) != len(r):
            sm.clear_geometry()
            sm.vertices.add(len(r))
            for n, ty in (("radius", "FLOAT"), ("speed", "FLOAT_VECTOR")):
                if sm.attributes.get(n) is None:
                    sm.attributes.new(n, ty, "POINT")
        if len(r):
            sm.attributes["position"].data.foreach_set("vector", x.reshape(-1))
            sm.attributes["radius"].data.foreach_set("value", r)
            sm.attributes["speed"].data.foreach_set("vector", w.reshape(-1))
        sm.update()
        self.times["show"] = time.perf_counter() - t0

    # ------------------------------------------------------------------------------------------------ the path

    def mats(self, dg=None):
        """Where the things are. ``dg``: the handler's own depsgraph (a render works with a copy of the scene: the
        objects themselves stand still there)."""
        out = []
        for n, _b in self.things:
            ob = bpy.data.objects.get(n)
            if ob is not None and dg is not None:
                ob = ob.evaluated_get(dg)
            out.append(np.array(ob.matrix_world, dtype=np.float64) if ob is not None else None)
        return out

    def read_path(self, scene):
        """Every thing's place at every frame (the build: the app's ``flex.read_places``). Never inside a handler."""
        global BUSY
        BUSY += 1
        now = scene.frame_current
        try:
            new = {}
            moving = any(bpy.data.objects.get(n) is not None and self._animated(bpy.data.objects[n]) for n, _ in self.things)
            if moving:
                for f in range(scene.frame_start, scene.frame_end + 1):
                    scene.frame_set(f)
                    new[f] = self.mats()
                scene.frame_set(now)
            else:
                m = self.mats()
                new = {f: m for f in range(scene.frame_start, scene.frame_end + 1)}
        finally:
            BUSY -= 1
        if self.path and self.start != scene.frame_start:           # another start: everything afresh
            self.path = {}
            self.full, self.seen, self.f, self.pre = {}, {}, None, 0
        first = None
        for f in sorted(new):
            if f not in self.path or not _same(self.path[f], new[f]):
                first = f
                break
        self.start = scene.frame_start
        if first is not None:
            # a changed first place: the water has been flowing round it since before the start
            self.drop(first)
        self.path = new
        self.mats_now = self.mats()
        return first

    @staticmethod
    def _animated(ob):
        while ob is not None:
            if ob.animation_data is not None and (ob.animation_data.action or len(ob.animation_data.drivers) or
                                                  len(ob.animation_data.nla_tracks)):
                return True
            if len(ob.constraints):
                return True
            ob = ob.parent
        return False

    def drop(self, first):
        for d in (self.full, self.seen):
            for f in [f for f in d if f >= first]:
                del d[f]
        if self.f is not None and self.f >= first:
            self.f = None
        if first <= self.start:
            self.pre = 0

    # ------------------------------------------------------------------------------------------------ working it out

    def _bodies(self, now, before):
        out = []
        fps = self.p.fps
        for (n, b), M, L in zip(self.things, now, before):
            if M is None:
                continue
            v = (0.0, 0.0) if L is None else ((M[0, 3] - L[0, 3]) * fps, (M[1, 3] - L[1, 3]) * fps)
            if math.hypot(*v) > 30.0:            # a jump (a cut in the animation), not a movement
                v = (0.0, 0.0)
            w = 0.0
            if L is not None:
                w = abs(M[2, 3] - L[2, 3]) * fps
                if not b.wheel:                         # an arm that swings about its own origin
                    w = max(w, float(np.linalg.norm((M - L)[:3, :3], 2)) * b.reach * fps)
            out.append((b, M, (*v, min(w, 30.0))))
        return out

    def _settle(self, seconds=5.0, budget=1e9):
        """The state before the first frame: the river has flowed round what stands in it for a while."""
        t0 = time.perf_counter()
        if not self.pre:
            self.p.put(self.zero)
        m = self.path.get(self.start) or self.mats()
        while self.pre < int(seconds * self.p.fps):
            self.p.frame(self._bodies(m, m), spray=False)
            self.pre += 1
            if time.perf_counter() - t0 > budget:                   # goes on at the next call, from here
                self.f = None
                return False
        self.pre = 0
        self.f = self.start
        self.full[self.start] = self.p.state()
        self.seen[self.start] = self.picture()
        return True

    def to(self, f, budget=1e9):
        """The solver's state brought to frame ``f`` (as far as ``budget`` seconds allow). True = there."""
        t0 = time.perf_counter()
        f = int(f)
        if f < self.start:
            f = self.start
        if self.f != f:
            g = max((k for k in self.full if k <= f), default=None)
            if g is None:
                if not self._settle(budget=budget):
                    return False
                g = self.start
            if self.f is None or not (g <= self.f <= f):
                self.p.put(self.full[g])
                self.pre = 0                                       # a settling under way lost its water
                self.f = g
        while self.f < f:
            k = self.f + 1
            m = self.path.get(k) or self.mats()
            self.p.frame(self._bodies(m, self.path.get(k - 1) or m))
            self.f = k
            if (k - self.start) % FULL_EVERY == 0:
                self.full[k] = self.p.state()
            self.seen[k] = self.picture()
            if time.perf_counter() - t0 > budget and self.f < f:
                return False
        self.times["to"] = time.perf_counter() - t0
        return True

    def frame(self, scene):
        """The frame changed: draw it (kept, or worked out)."""
        self.mode = "time"
        if not self.path:
            return
        if scene.frame_start != self.start or scene.frame_end > max(self.path):
            _later(_reread, 0.2)                                    # another range: the path is read again
        f = max(min(scene.frame_current, scene.frame_end, max(self.path)), self.start)
        if not _same(self.path.get(f, self.mats_now), self.mats_now):    # keys, a driver … were changed
            self.drop(f)
            self.path[f] = self.mats_now
            _later(_reread, 0.2)
        if f in self.seen:
            self.show(self.seen[f])
            return
        done = self.to(f, 1e9 if bpy.app.background else SLICE)
        self.show(self.picture())
        if not done:
            _later(_catch_up)

    def moved(self, scene):
        """A thing was moved by hand: the water follows until it is calm."""
        m = self.mats()
        if self.mode == "undo" or self.mats_now is not None and _same(m, self.mats_now):
            return
        if self.mode != "drag":
            if self.f is None:
                self.to(scene.frame_current, 0.5)
            self.mode = "drag"
            self.last = self.mats_now or m
        self.calm = 0
        self.mats_now = m
        _later(_drag)

    def bytes(self):
        n = 0
        for d in self.full.values():
            n += sum(v.nbytes for v in d.values() if hasattr(v, "nbytes")) + sum(c.nbytes for c in d["c"])
        for d in self.seen.values():
            n += sum(v.nbytes for v in d.values() if hasattr(v, "nbytes"))
        return n


def _same(a, b):
    return len(a) == len(b) and all((x is None and y is None) or (x is not None and y is not None and
                                                                  np.abs(x - y).max() < 1e-6) for x, y in zip(a, b))


# ---------------------------------------------------------------------------------------------------- Blender's events

BUSY = 0
UNDOING = False


def _later(fn, s=0.0):
    if not bpy.app.background and not bpy.app.timers.is_registered(fn):
        bpy.app.timers.register(fn, first_interval=s)


def _redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == "VIEW_3D":
                a.tag_redraw()


def _scene():
    return bpy.data.scenes.get(W.scene_name) if W is not None else None


def _catch_up():
    sc = _scene()
    if sc is None or UNDOING or W.mode != "time":
        return None
    f = max(min(sc.frame_current, sc.frame_end, max(W.path, default=W.start)), W.start)
    done = W.to(f, 0.08)
    W.show(W.picture())
    _redraw()
    return None if done else 0.0


def _drag():
    """One picture of moving water while a thing is dragged, until calm."""
    sc = _scene()
    if sc is None or W.mode != "drag" or UNDOING:
        return None
    t0 = time.perf_counter()
    m = W.mats()
    W.pre = 0                                              # a settling under way starts afresh afterwards
    W.p.frame(W._bodies(m, W.last or m))
    still = _same(m, W.last or m)
    W.last = m
    W.f = None                                             # this state belongs to no frame
    W.show(W.picture())
    _redraw()
    W.calm = W.calm + 1 if still else 0                    # (a wake behind a rock never comes to rest: count the time)
    W.times["drag"] = time.perf_counter() - t0
    if W.calm > 4 * W.p.fps:
        _later(_reread, 0.1)
        return None
    return max(1.0 / W.p.fps - (time.perf_counter() - t0), 0.001)


def _reread():
    sc = _scene()
    if sc is None or UNDOING:
        return None
    if bpy.context.screen is not None and bpy.context.screen.is_animation_playing:
        return 0.5
    W.f = None if W.mode == "drag" else W.f
    W.read_path(sc)
    W.frame(sc)
    _redraw()
    return None


@persistent
def on_frame(scene, _dg=None):
    if W is None or BUSY or scene.name != W.scene_name or UNDOING:
        return
    t0 = time.perf_counter()
    if W.mode == "undo":
        return
    W.mats_now = W.mats(_dg)
    W.frame(scene)
    W.times["frame"] = time.perf_counter() - t0


@persistent
def on_change(scene, dg):
    if W is None or BUSY or UNDOING or scene.name != W.scene_name:
        return
    if dg.id_type_updated("ACTION"):
        _later(_reread, 0.3)
        return
    if dg.id_type_updated("SCENE") and W.path and (scene.frame_start != W.start or scene.frame_end > max(W.path)):
        _later(_reread, 0.2)
    if dg.id_type_updated("OBJECT"):
        playing = bpy.context.screen is not None and bpy.context.screen.is_animation_playing
        if not playing:
            W.moved(scene)


@persistent
def undo_pre(*_):
    global UNDOING
    UNDOING = True


@persistent
def undo_post(scene, *_):
    global UNDOING
    UNDOING = False
    if W is None:
        return
    if bpy.data.objects.get(NAME) is None:                    # undone past its making
        remove()
        return
    W.mode = "undo"                                          # places are worked out later: until then nothing "moved"
    _later(_after_undo, 0.0)
    if bpy.app.background:
        _after_undo()


def _after_undo():
    sc = _scene()
    if sc is None or UNDOING:
        return None
    sc.view_layers[0].update()
    W.f = None
    W.read_path(sc)
    W.frame(sc)
    _redraw()
    return None


@persistent
def load_pre(*_):
    remove()


HANDLERS = (("frame_change_post", on_frame), ("depsgraph_update_post", on_change), ("undo_pre", undo_pre),
            ("undo_post", undo_post), ("redo_pre", undo_pre), ("redo_post", undo_post), ("load_pre", load_pre))


def add(scene, water_id, things, rect, dx=0.05, **kw):
    """``things``: [(object, wheel radius or 0)]; ``rect`` = (x0, y0, x1, y1) of the patch."""
    global W
    remove(clean=True)
    W = Water(scene, water_id, things, rect, dx, **kw)
    W.read_path(scene)
    for n, fn in HANDLERS:
        L = getattr(bpy.app.handlers, n)
        if fn not in L:
            L.append(fn)
    W.frame(scene)
    return W


def remove(clean=False):
    """``clean``: also takes the two water objects away and gives the river its middle back."""
    global W, UNDOING
    if clean and W is not None:
        r = bpy.data.objects.get(W.river)
        if r is not None:
            fr.mod("blender.maker_water")._write_mesh(r.data, *W.river_was)
        for n in (NAME, SPRAY):
            o = bpy.data.objects.get(n)
            if o is not None:
                bpy.data.objects.remove(o)
    W = None
    UNDOING = False
    for n, fn in HANDLERS:
        L = getattr(bpy.app.handlers, n)
        while fn in L:
            L.remove(fn)
