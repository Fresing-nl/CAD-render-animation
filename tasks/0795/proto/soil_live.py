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
GR_W = 100
TAG = "fr_soil"
LIVE: dict = {}                     # scene name -> Live
LOG = {"ms": [], "sim": [], "draw": []}


def _faces(n):
    i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1))
    a = (j * n + i).reshape(-1)
    return np.stack([a, a + 1, a + n + 1, a + n], 1).astype(np.int32)


def _skirt():
    """The rim of a tile hangs down a little behind the ground beside it: no hairline of light between two sheets."""
    a = np.arange(N)
    rim = np.concatenate([a, a[1:] * N + N - 1, (N * N - 1) - a[1:], (N * N - N) - a[1:-1] * N])
    k = len(rim)
    b = N * N + np.arange(k)
    n = np.roll(np.arange(k), -1)
    return rim, np.stack([rim, b, b[n], rim[n]], 1).astype(np.int32)


RIM, RIM_FACES = _skirt()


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


def _int(me, name, a, domain="POINT"):
    at = me.attributes.get(name) or me.attributes.new(name, "INT", domain)
    at.data.foreach_set("value", np.ascontiguousarray(a, np.int32))


def _picture(name, w, h):
    im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(np.full(w * h * 4, 0.0 if "dug" in name or "grains" in name else -9.0, np.float32))
    return im


def _paint(name, a):
    im = bpy.data.images.get(name)
    if im is not None and im.size[0] * im.size[1] * 4 == a.size:
        im.pixels.foreach_set(np.ascontiguousarray(a, np.float32).reshape(-1))


class _Tree:
    """A node tree with the pixel of ``im`` that belongs to each point (attribute ``fr_px``) already read."""

    def __init__(self, name, im):
        g = self.g = bpy.data.node_groups.new(name, "GeometryNodeTree")
        g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        self.n, self.l = g.nodes, g.links
        self.inp, self.out = self.n.new("NodeGroupInput").outputs[0], self.n.new("NodeGroupOutput").inputs[0]
        w, h = im.size
        px = self.attr("fr_px", "INT")
        u = self.math("DIVIDE", self.math("ADD", self.math("MODULO", px, w), 0.5), w)
        v = self.math("DIVIDE", self.math("ADD", self.math("FLOOR", self.math("DIVIDE", px, w)), 0.5), h)
        t = self.n.new("GeometryNodeImageTexture")
        t.interpolation = "Closest"
        t.inputs["Image"].default_value = im
        self.l.new(self.xyz(u, v), t.inputs["Vector"])
        sep = self.n.new("FunctionNodeSeparateColor")
        self.l.new(t.outputs["Color"], sep.inputs[0])
        ck = self.n.new("GeometryNodeObjectInfo")
        self.l.new(self.n.new("GeometryNodeSelfObject").outputs[0], ck.inputs[0])
        z = self.n.new("ShaderNodeSeparateXYZ")
        self.l.new(ck.outputs["Location"], z.inputs[0])
        nothing = self.math("MULTIPLY", z.outputs[2], 0.0)
        self.r, self.gg, self.b, self.a = (self.math("ADD", sep.outputs[0], nothing), sep.outputs[1], sep.outputs[2],
                                           t.outputs["Alpha"])

    def attr(self, name, kind="FLOAT"):
        a = self.n.new("GeometryNodeInputNamedAttribute")
        a.data_type = kind
        a.inputs["Name"].default_value = name
        return a.outputs["Attribute"]

    def _put(self, v, sock):
        if hasattr(v, "is_output"):
            self.l.new(v, sock)
        elif v is not None:
            sock.default_value = v

    def math(self, op, x, y=None):
        m = self.n.new("ShaderNodeMath")
        m.operation = op
        self._put(x, m.inputs[0])
        self._put(y, m.inputs[1])
        return m.outputs[0]

    def xyz(self, x=None, y=None, z=None):
        c = self.n.new("ShaderNodeCombineXYZ")
        for v, sock in zip((x, y, z), c.inputs):
            self._put(v, sock)
        return c.outputs[0]

    def node(self, kind, geo, out=0, **inputs):
        m = self.n.new(kind)
        self.l.new(geo, next(s for s in m.inputs if s.type == "GEOMETRY"))
        for k, v in inputs.items():
            self._put(v, m.inputs[k.replace("_", " ")])
        return m, m.outputs[out]


LUMPS = {"Dry sand": (2600, 0.0012, 0.0045), "Wet sand": (1500, 0.0025, 0.014), "Clay": (420, 0.008, 0.045),
         "Gravel": (2600, 0.004, 0.016), "Mud": (60, 0.003, 0.012)}          # per m2 of dug soil, radius from … to (m)


def _stone(t, material):
    """One lump: a ball pushed out of shape."""
    ball = t.n.new("GeometryNodeMeshIcoSphere")
    ball.inputs["Radius"].default_value = 1.0
    ball.inputs["Subdivisions"].default_value = 2
    no = t.n.new("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value = 1.1
    k = t.math("ADD", t.math("MULTIPLY", no.outputs[0], 1.1), 0.35)
    pos = t.n.new("GeometryNodeInputPosition").outputs[0]
    sc = t.n.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    t.l.new(pos, sc.inputs[0])
    t.l.new(k, sc.inputs["Scale"])
    _m, geo = t.node("GeometryNodeSetPosition", ball.outputs["Mesh"], Position=sc.outputs[0])
    st = t.n.new("GeometryNodeStoreNamedAttribute")
    st.data_type, st.domain = "FLOAT", "POINT"
    st.inputs["Name"].default_value = "fr_loose"
    st.inputs["Value"].default_value = 1.0
    t.l.new(geo, st.inputs[0])
    m = t.n.new("GeometryNodeSetMaterial")
    m.inputs["Material"].default_value = material
    t.l.new(st.outputs[0], m.inputs["Geometry"])
    return m.outputs["Geometry"]


def _tile_tree(im, material, soilk):
    t = _Tree("FR soil tile", im)

    def store(geo, name, v):
        s = t.n.new("GeometryNodeStoreNamedAttribute")
        s.data_type, s.domain = "FLOAT", "POINT"
        s.inputs["Name"].default_value = name
        t.l.new(geo, s.inputs[0])
        t.l.new(v, s.inputs["Value"])
        return s.outputs[0]

    m, geo = t.node("GeometryNodeDeleteGeometry", t.inp, Selection=t.math("LESS_THAN", t.r, -8.0))
    geo = flat = store(geo, "fr_loose", t.a)
    _m, geo = t.node("GeometryNodeSetPosition", geo, Offset=t.xyz(None, None, t.r))
    m, geo = t.node("GeometryNodeSetMeshNormal", geo)
    m.mode = "FREE"
    m.domain = "POINT"
    t.l.new(t.xyz(t.gg, t.b, 1.0), m.inputs["Custom Normal"])
    # lumps on dug soil, in renders only: put on the flat grid, which never changes, so they do not flicker
    dens, lo, hi = LUMPS[soilk.name]
    flat = store(flat, "fr_h", t.r)
    loose = t.math("MULTIPLY", t.math("GREATER_THAN", t.attr("fr_loose"), 0.55), dens)
    d = t.n.new("GeometryNodeDistributePointsOnFaces")
    t.l.new(flat, d.inputs["Mesh"])
    t.l.new(loose, d.inputs["Density"])
    _m, pts = t.node("GeometryNodeSetPosition", d.outputs["Points"], Offset=t.xyz(None, None, t.attr("fr_h")))
    rnd = t.n.new("FunctionNodeRandomValue")
    rnd.data_type = "FLOAT"
    size = t.math("ADD", t.math("MULTIPLY", t.math("POWER", rnd.outputs["Value"] if rnd.outputs["Value"].enabled
                                                  else next(o for o in rnd.outputs if o.enabled), 4.0), hi - lo), lo)
    turn = t.n.new("FunctionNodeRandomValue")
    turn.data_type = "FLOAT_VECTOR"
    next(i_ for i_ in turn.inputs if i_.name == "Max" and i_.enabled).default_value = (6.28, 6.28, 6.28)
    i = t.n.new("GeometryNodeInstanceOnPoints")
    t.l.new(pts, i.inputs["Points"])
    t.l.new(_stone(t, material), i.inputs["Instance"])
    t.l.new(size, i.inputs["Scale"])
    t.l.new(next(o for o in turn.outputs if o.enabled), i.inputs["Rotation"])
    j = t.n.new("GeometryNodeJoinGeometry")
    t.l.new(i.outputs["Instances"], j.inputs[0])
    t.l.new(geo, j.inputs[0])
    sw = t.n.new("GeometryNodeSwitch")
    sw.input_type = "GEOMETRY"
    t.l.new(t.n.new("GeometryNodeIsViewport").outputs[0], sw.inputs["Switch"])
    t.l.new(j.outputs[0], sw.inputs["False"])
    t.l.new(geo, sw.inputs["True"])
    t.l.new(sw.outputs[0], t.out)
    return t.g


def _ground_tree(im):
    t = _Tree("FR soil ground", im)
    m, geo = t.node("GeometryNodeDeleteGeometry", t.inp, Selection=t.math("GREATER_THAN", t.r, 0.5))
    m.domain = "FACE"
    t.l.new(geo, t.out)
    return t.g


def _grain_tree(im, material):
    t = _Tree("FR soil grains", im)
    mp, geo = t.node("GeometryNodeMeshToPoints", t.inp, Selection=t.math("GREATER_THAN", t.a, 1e-5))
    t.l.new(t.xyz(t.r, t.gg, t.b), mp.inputs["Position"])
    s = t.n.new("GeometryNodeStoreNamedAttribute")
    s.data_type, s.domain = "FLOAT", "POINT"
    s.inputs["Name"].default_value = "fr_r"
    t.l.new(geo, s.inputs[0])
    t.l.new(t.a, s.inputs["Value"])
    ball = t.n.new("GeometryNodeMeshIcoSphere")
    ball.inputs["Radius"].default_value = 1.0
    ball.inputs["Subdivisions"].default_value = 1
    one = t.n.new("GeometryNodeStoreNamedAttribute")
    one.data_type, one.domain = "FLOAT", "POINT"
    one.inputs["Name"].default_value = "fr_loose"
    one.inputs["Value"].default_value = 1.0
    t.l.new(ball.outputs["Mesh"], one.inputs[0])
    i = t.n.new("GeometryNodeInstanceOnPoints")
    t.l.new(s.outputs[0], i.inputs["Points"])
    t.l.new(one.outputs[0], i.inputs["Instance"])
    t.l.new(t.attr("fr_r"), i.inputs["Scale"])
    m = t.n.new("GeometryNodeSetMaterial")
    m.inputs["Material"].default_value = material
    t.l.new(i.outputs["Instances"], m.inputs["Geometry"])
    t.l.new(m.outputs["Geometry"], t.out)
    return t.g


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
            A = np.array(ob.matrix_world, dtype=np.float64)[:3, :3]
            sc = np.sqrt((A ** 2).sum(0)) * (-1.0 if np.linalg.det(A) < 0 else 1.0, 1.0, 1.0)     # a mirrored part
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
        self.history = []                   # [(tool places, state)] for Ctrl+Z, in the order they were made
        self.at = None                      # where in it an undo stands (None = at the end)
        self.shown: dict = {}               # tile -> slot
        self.drawn = [None] * SLOTS         # what each slot shows: the tile's arrays (identity)
        self.gr = np.zeros((GRAINS, 7), np.float32)     # x y z vx vy vz age(s); age < 0 = unused
        self.gr[:, 6] = -1
        self.gnext = 0
        self.holes = None
        self.was_used = set()
        self._objects(scene, material)
        self.reset(scene)

    # ---- objects, made once ---------------------------------------------------------------------------------------------
    # Any change of a mesh's own numbers makes Blender 5.2.3 go over every object of the scene again (+65 ms with
    # 11,500 objects, however small the mesh). So no mesh is ever changed here: the numbers go into small pictures that
    # a node tree reads, and the object is nudged, which tells Blender to work out that one tree (it reads its place).
    def _objects(self, scene, material):
        coll = bpy.data.collections.new("FR soil")
        coll[TAG] = scene.name

        def add(name, data, tree=None):
            ob = bpy.data.objects.new(name, data)
            ob.hide_select = True
            coll.objects.link(ob)
            if data is not None and material:
                data.materials.append(material)
            if tree:
                ob.modifiers.new("FR soil", "NODES").node_group = tree
            return ob.name

        self.ticks = 0
        # one grid for every tile: N x N points and the rim that hangs down
        c = self.field.cell
        x, y = np.meshgrid(np.arange(N) * c, np.arange(N) * c)
        co = np.stack([x, y, 0 * x], -1).reshape(-1, 3)
        co = np.concatenate([co, co[RIM] - (0, 0, 0.04)])
        src = np.concatenate([np.arange(N * N), RIM])
        self.tiles, self.pics = [], []
        for k in range(SLOTS):
            me = bpy.data.meshes.new(f"FR soil {k}")
            _fill(me, co, np.concatenate([_faces(N), RIM_FACES]))
            _int(me, "fr_px", src)
            im = _picture(f"FR soil {k}", N, N)
            self.pics.append(im.name)
            self.tiles.append(add(f"FR soil {k}", me, _tile_tree(im, material, self.field.soil)))
        # the undug ground: one sheet; a small picture says which 2 m squares are dug (drawn by a tile instead)
        st = self.tile_step
        n = T // st
        x0, y0, x1, y1 = (math.floor(v / (T * c)) for v in self.rect)
        i = np.arange(x0 * n, (x1 + 1) * n + 1)
        j = np.arange(y0 * n, (y1 + 1) * n + 1)
        X, Y = np.meshgrid((i * st + 0.5) * c, (j * st + 0.5) * c)
        co = np.stack([X, Y, np.asarray(self.field.base(X, Y))], -1).reshape(-1, 3)
        w = len(i)
        ii, jj = (a.ravel() for a in np.meshgrid(np.arange(w - 1), np.arange(len(j) - 1)))
        a = jj * w + ii
        me = bpy.data.meshes.new("FR soil ground")
        _fill(me, co, np.stack([a, a + 1, a + w + 1, a + w], 1))
        me.shade_smooth()
        self.grid = (x0, y0, x1 - x0 + 1, y1 - y0 + 1)
        _int(me, "fr_px", (jj // n) * self.grid[2] + ii // n, "FACE")
        im = _picture("FR soil dug", self.grid[2], self.grid[3])
        self.dug_pic = im.name
        self.ground = add("FR soil ground", me, _ground_tree(im))
        me = bpy.data.meshes.new("FR soil grains")
        me.vertices.add(GRAINS)
        _int(me, "fr_px", np.arange(GRAINS))
        im = _picture("FR soil grains", GR_W, GRAINS // GR_W)
        self.grain_pic = im.name
        self.grain_ob = add("FR soil grains", me, _grain_tree(im, material))
        scene.collection.children.link(coll)
        self.coll = coll.name

    def _show(self, name):
        """Its picture was written: a nudge of a thousandth of a mm makes Blender work out this one tree again."""
        ob = bpy.data.objects.get(name)
        if ob is not None:
            self.ticks += 1
            ob.location.z = 1e-6 * (1 + self.ticks % 2)

    # ---- drawing ----------------------------------------------------------------------------------------------------------
    def _tile_arrays(self, tx, ty):
        c = self.field.cell
        S, L = self.field.read(tx * T - 1, ty * T - 1, (tx + 1) * T + 2, (ty + 1) * T + 2)
        gx = (S[1:-1, :-2] - S[1:-1, 2:]) / (2 * c)
        gy = (S[:-2, 1:-1] - S[2:, 1:-1]) / (2 * c)
        return np.stack([S[1:-1, 1:-1], gx, gy, np.minimum(L[1:-1, 1:-1] / 0.03, 1.0)], -1).reshape(-1, 4)

    def draw(self, all_=False):
        t0 = time.perf_counter()
        f = self.field
        # a tile's rim and normals use its neighbours' first cells: a changed tile redraws those beside it that show it
        have = f.tiles
        if all_:
            self.drawn = [None] * SLOTS
        wrote = 0
        blank = np.full((N * N, 4), -9.0, np.float32)
        for k in [k for k in self.shown if k not in have]:
            slot = self.shown.pop(k)
            _paint(self.pics[slot], blank)
            self._show(self.tiles[slot])
            self.drawn[slot] = None
            wrote += 1
        used = set(self.shown.values())
        if all_:
            for s_ in range(SLOTS):
                if s_ not in used and s_ in self.was_used:
                    _paint(self.pics[s_], blank)
                    self._show(self.tiles[s_])
        free = [s_ for s_ in range(SLOTS) if s_ not in used]
        c = f.cell
        for key in sorted(have):
            slot = self.shown.get(key)
            if slot is None:
                if not free:
                    continue
                slot = free.pop(0)
                self.shown[key] = slot
                self.was_used.add(slot)
                self.drawn[slot] = None
            near = tuple(have.get((key[0] + a, key[1] + b)) for a in (-1, 0, 1) for b in (-1, 0, 1))
            old = self.drawn[slot]
            if old is not None and all(p is q for p, q in zip(old, near)):
                continue
            ob = bpy.data.objects.get(self.tiles[slot])
            if ob is None:
                continue
            at = ((key[0] * T + 0.5) * c, (key[1] * T + 0.5) * c, 0.0)
            if max(abs(p - q) for p, q in zip(ob.location, at)) > 1e-5:
                ob.location = at
            _paint(self.pics[slot], self._tile_arrays(*key))
            self._show(self.tiles[slot])
            self.drawn[slot] = near
            wrote += 1
        holes = frozenset(self.shown)
        if holes != self.holes or all_:
            x0, y0, w, h = self.grid
            a = np.zeros((w * h, 4), np.float32)
            for tx, ty in holes:
                if 0 <= tx - x0 < w and 0 <= ty - y0 < h:
                    a[(ty - y0) * w + tx - x0] = 1.0
            _paint(self.dug_pic, a)
            self._show(self.ground)
            self.holes = holes
            wrote += 1
        if self.grains_new:
            self.grains_new = False
            self._show(self.grain_ob)
        LOG["draw"].append((time.perf_counter() - t0) * 1000)
        return wrote

    grains_new = False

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
        size = 0.004 + soilk.lumps * 0.12
        r = np.where(g[:, 6] >= 0, size * (0.5 + 1.2 * soil.noise(np.arange(GRAINS), 3) ** 2), 0).astype(np.float32)
        r *= np.clip((4.0 - g[:, 6]) / 0.8, 0, 1)
        _paint(self.grain_pic, np.concatenate([g[:, :3], r[:, None]], 1))
        self.grains_new = True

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
            s = np.where(s > 1e-9, s, 1.0) * (-1.0 if np.linalg.det(M[:3, :3]) < 0 else 1.0, 1.0, 1.0)
            M[:3, :3] /= s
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
        if old and min(old) == min(path):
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
        self.at = None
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

    ahead = None                            # the frame ``before_frame`` already drew

    def before_frame(self, scene, wait=False):
        """With a read path the soil is known before Blender works the frame out: drawn in the same go, not in a second
        one (a second update costs 25-50 ms in an 11,500-object project)."""
        f = scene.frame_current
        self.ahead = None
        if self.busy or self.path is None or self.drag is not None or scene.frame_subframe or f not in self.path:
            return
        t0 = time.perf_counter()
        old = self.frame
        there = self._to(f, 0 if wait else BUDGET)
        self.want = None if there else f
        if not there:
            _tick_on()
        LOG["sim"].append((time.perf_counter() - t0) * 1000)
        if old is not None and 0 < self.frame - old <= 3:
            self._grains((self.frame - old) / self.fps)
        self.draw()
        self.ahead = f
        LOG["ms"].append((time.perf_counter() - t0) * 1000)

    def on_frame(self, scene, wait=False):
        if self.busy:
            return
        t0 = time.perf_counter()
        f = scene.frame_current
        if scene.frame_subframe:
            return
        now = self.places()
        if self.ahead == f and self.path is not None and f in self.path and self.same(self.path[f], now):
            self.ahead = None
            self.last = now
            return
        self.ahead = None
        if self.drag is not None:                               # what was tried by hand goes when the frame changes
            self.drag = None
            if self.base is not None:
                self.sim.back(self.base[1])
                self.frame = self.base[0]
        if self.path is not None and f in self.path and not self.same(self.path[f], now):
            self.old, self.path = self.path, None               # the motion was changed: read it again when it is quiet
            self.exact = False
            self.stale = time.perf_counter()
            _tick_on()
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
                self.sim.step(now, min(d / self.fps, 0.4))     # a jump: not seconds of sliding in one go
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
    undone = None
    redo = False
    put_back = None                         # what the last undo found (for the tests)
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
            self._mark()
            dt = 1 / 25
        else:
            dt = min(max(t0 - self.drag, 0.0), 0.1)
            if t0 - self.drag > 0.15:                           # a new drag: a place Ctrl+Z may come back to
                self._mark()
        self.sim.step(now, dt)
        LOG["sim"].append((time.perf_counter() - t0) * 1000)
        self._grains(dt)
        self.draw()
        self.drag = time.perf_counter()
        self.last = now
        LOG["ms"].append((time.perf_counter() - t0) * 1000)
        _tick_on()

    def _mark(self):
        if self.at is not None:                                 # new work after an undo: what was undone is gone
            self.history = self.history[:self.at]
            self.at = None
        self.history.append(([None if p is None else p.copy() for p in self.last], self.sim.keep()))
        self.history = self.history[-300:]                      # a state is a small dict: its tiles are shared

    def on_undo(self, scene, redo=False):
        now = self.places()
        self.put_back = None
        if not self.same(self.last, now):
            if self.at is None:                                 # the end, so a redo finds it
                self.at = len(self.history)
                self.history.append(([None if p is None else p.copy() for p in self.last], self.sim.keep()))
            way = range(self.at + 1, len(self.history)) if redo else range(self.at - 1, -1, -1)
            for k in way:
                if self.same(self.history[k][0], now, 1e-4):
                    self.at = k
                    self.sim.back(self.history[k][1])
                    self.put_back = ("found", self.history[k][1][0])
                    break
            else:
                self.sim.step([None] * len(now), 0.0)           # an unknown place: put down there, nothing swept
                self.sim.step(now, 0.0)
        self.last = now
        self.gr[:, 6] = -1
        self.grains_new = True
        self.draw(all_=True)

    def tick(self, scene):
        """Between events: go on sliding after a drag, catch up with a jump, read a changed motion again."""
        if self.busy:
            return False
        if self.undone is not None:         # an undo that moved nothing: no update came
            if time.perf_counter() - self.undone < 0.1:
                return True
            self.undone = None
            self.on_undo(scene, self.redo)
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
def before_frame(scene, _dg=None):
    lv = LIVE.get(scene.name)
    if lv is None or _IN["n"]:
        return
    _IN["n"] += 1
    try:
        lv.before_frame(scene, wait=bpy.app.background)
    finally:
        _IN["n"] -= 1


@persistent
def on_deps(scene, _dg=None):
    lv = LIVE.get(scene.name)
    if lv is None or _IN["n"] or _playing():
        return
    _IN["n"] += 1
    try:
        if lv.undone is not None:
            lv.undone = None
            lv.on_undo(scene, lv.redo)
            return
        if scene.frame_current == lv.frame or lv.drag is not None or lv.want is not None:
            lv.on_move(scene)
    finally:
        _IN["n"] -= 1


@persistent
def undo_pre(*_a):
    _IN["n"] += 1


@persistent
def redo_post(scene, *_a):
    undo_post(scene, redo=True)


@persistent
def undo_post(scene, *_a, redo=False):
    _IN["n"] = 0
    lv = LIVE.get(scene.name)
    if lv is not None:
        lv.redo = redo
        lv.undone = time.perf_counter()     # the parts' places are the old ones until Blender's next update: on_deps
        _tick_on()


def start(scene, tools, **kw):
    stop(scene)
    lv = LIVE[scene.name] = Live(scene, tools, **kw)
    h = bpy.app.handlers
    for lst, fn in ((h.frame_change_pre, before_frame), (h.frame_change_post, on_frame), (h.depsgraph_update_post, on_deps), (h.undo_pre, undo_pre),
                    (h.redo_pre, undo_pre), (h.undo_post, undo_post), (h.redo_post, redo_post)):
        if fn not in lst:
            lst.append(fn)
    return lv


def stop(scene):
    LIVE.pop(scene.name, None)
    for c in [c for c in bpy.data.collections if c.get(TAG) == scene.name]:
        for ob in list(c.objects):
            me = ob.data
            bpy.data.objects.remove(ob)
            if me.users == 0:
                bpy.data.meshes.remove(me)
        bpy.data.collections.remove(c)
    for kind in (bpy.data.images, bpy.data.node_groups):
        for x in [x for x in kind if x.name.startswith("FR soil") and x.users == 0]:
            kind.remove(x)
    if not LIVE:
        h = bpy.app.handlers
        for lst in (h.frame_change_pre, h.frame_change_post, h.depsgraph_update_post, h.undo_pre, h.redo_pre,
                    h.undo_post, h.redo_post):
            for fn in [fn for fn in lst if getattr(fn, "__module__", "") == __name__]:
                lst.remove(fn)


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
