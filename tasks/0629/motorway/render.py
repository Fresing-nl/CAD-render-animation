"""Task 0629e, findings: pictures of the five shapes (``layouts.py``) with the app's own asphalt, paint and trees.
Run: ~/venv/bin/python tasks/0629/motorway/render.py <shape|section> <out.jpg> [width] [samples]"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2]), str(HERE)]
import bpy                                                            # noqa: E402
import numpy as np                                                    # noqa: E402
from mathutils import Vector                                          # noqa: E402

import layouts as L                                                   # noqa: E402
from fresing_render.blender import maker_roads as MR                  # noqa: E402
from fresing_render.core import plant_shapes as PS                    # noqa: E402

shape, out = sys.argv[1], sys.argv[2]
W = int(sys.argv[3]) if len(sys.argv) > 3 else 1200
SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 24
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
S, rounds, ext = L.SHAPES["diamond" if shape == "section" else shape]()


def mat(name, colour, rough=0.8, metal=0.0, vary=0.12, scale=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, 6
    g = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(g.outputs["Position"], n.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.3, 0.7
    r.color_ramp.elements[0].color = tuple(c * (1 - vary) for c in colour) + (1,)
    r.color_ramp.elements[1].color = tuple(c * (1 + vary) for c in colour) + (1,)
    nt.links.new(n.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    return m


def grass():
    m = mat("grass", (0.085, 0.13, 0.035), 0.95, vary=0.45, scale=0.02)
    nt = m.node_tree
    r = next(n for n in nt.nodes if n.type == "VALTORGB")
    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value = 0.7, 10
    nt.links.new(next(n for n in nt.nodes if n.type == "NEW_GEOMETRY").outputs["Position"], fine.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "OVERLAY"
    mix.inputs["Factor"].default_value = 0.75
    nt.links.new(r.outputs[0], mix.inputs[6])
    nt.links.new(fine.outputs[0], mix.inputs[7])
    nt.links.new(mix.outputs[2], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


ASPH, WHITE, GRASS = MR.materials()[0], MR.white_material(), grass()
CONC, STEEL = mat("concrete", (0.42, 0.405, 0.375), 0.85), mat("rail", (0.45, 0.46, 0.47), 0.45, 0.8, 0.05)


class Buf:
    def __init__(self):
        self.v, self.f, self.uv, self.n = [], [], [], 0

    def grid(self, cols, uv=None, close=False):
        """Rows of points: ``cols`` = list of (n, 3) lines side by side."""
        A = np.stack(cols, 1)
        n, k = A.shape[:2]
        if n < 2:
            return
        i = np.arange(n - 1)[:, None] * k + np.arange(k - 1)[None]
        self.f.append(np.stack([i, i + 1, i + k + 1, i + k], -1).reshape(-1, 4)[:, ::-1] + self.n)
        self.v.append(A.reshape(-1, 3))
        self.uv.append(np.zeros((n * k, 2)) if uv is None else np.stack(uv, 1).reshape(-1, 2))
        self.n += n * k

    def make(self, name, m):
        if not self.v:
            return None
        V, F, U = np.vstack(self.v), np.vstack(self.f), np.vstack(self.uv)
        me = bpy.data.meshes.new(name)
        me.from_pydata(V, [], F.tolist())
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", U[F.ravel()].astype(np.float32).ravel())
        for n in (MR.MARK, MR.WEAR):
            me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", np.ones(len(V), np.float32))
        me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        sc.collection.objects.link(ob)
        return ob


def runs(mask):
    i = np.flatnonzero(np.diff(np.r_[0, mask.astype(int), 0]))
    return [slice(a, b) for a, b in zip(i[::2], i[1::2]) if b - a > 1]


road, paint, conc, steel = Buf(), Buf(), Buf(), Buf()
UPZ = np.array([0, 0, 1.0])
LIFT = {"motorway": 0.0, "ramp": 0.015, "road": 0.0}
OWN = {id(st): LIFT[st.kind] + 0.004 * i for i, st in enumerate(S)}    # (two loops share a lane: never on one plane)


def line(st, o, w=0.2, dash=None, where=None, lift=0.02):
    """A painted line at offset ``o``; dash = (on, every)."""
    m = np.ones(len(st.s), bool) if where is None else where.copy()
    o = np.broadcast_to(o, st.s.shape)
    z = UPZ * (OWN[id(st)] + lift + 0.03 * (st.kind == 'ramp'))
    a, b = st.at(o - w / 2) + z, st.at(o + w / 2) + z
    if dash:
        m &= (st.s % dash[1]) < dash[0]
    for r in runs(m):
        paint.grid([b[r], a[r]][::-1])


for st in S:
    lf = UPZ * OWN[id(st)]
    ofs = [-st.right + (st.left + st.right) * f for f in np.linspace(0, 1, 9)]
    road.grid([st.at(o) + lf for o in ofs][::-1], [np.column_stack([o, st.s]) for o in ofs][::-1])
    road.grid([st.at(st.left) + lf - UPZ * 0.7, st.at(st.left) + lf])
    road.grid([st.at(-st.right) + lf, st.at(-st.right) + lf - UPZ * 0.7])
    if st.kind == "motorway":
        f = (st.left - 1.0) / (L.HALF - 1.0)
        for sg in (1, -1):
            line(st, sg * L.L1 * f - 0.1 * sg, 0.2)
            line(st, sg * (L.L1 + L.LANE) * f, 0.15, (3, 12), st.left > 9)
            line(st, sg * (L.LE + 0.15) * f, 0.2)
        if shape != "x":                                   # the reserve: grass strip and a rail each side
            keep = ~st.deck
            for sg in (1, -1):
                for a_, b_, z_ in ((1.0, 1.0, (0.55, 0.85)),):
                    steel.grid([st.at(sg * a_ * f) + UPZ * z_[0], st.at(sg * b_ * f) + UPZ * z_[1]])
    elif st.kind == "ramp":
        free = st.left > L.RAMP_L - 0.02
        join = ~free
        line(st, -L.RAMP_L + 0.05 + 0.0, 0.2)
        line(st, L.RAMP_L - 0.2, 0.2, None, free)
        line(st, np.where(join, st.left - 0.05, 0), 0.3, (3, 6), join & (st.left > -1.2))
    else:
        line(st, 0, 0.15, (3, 9))
        line(st, 3.4, 0.15)
        line(st, -3.4, 0.15)
    for r in runs(st.deck):                                # a deck: slab, girder, parapets
        th = 1.1 if st.kind != "ramp" or st.deck.sum() < 100 else 1.9
        l, q = st.left[r], st.right[r]
        at = lambda o, z: (st.at(np.where(st.deck, o(st), 0))[r] + UPZ * z)
        E = 0.55
        el, er = (lambda s: s.left + E), (lambda s: -s.right - E)
        gl, gr = (lambda s: s.left - 0.9), (lambda s: -s.right + 0.9)
        conc.grid([at(el, 0.9), at(el, -0.45), at(gl, -0.55), at(gl, -th), at(gr, -th), at(gr, -0.55), at(er, -0.45), at(er, 0.9),
                   at(lambda s: -s.right - 0.15, 0.9), at(lambda s: -s.right - 0.15, -0.1)])
        conc.grid([at(lambda s: s.left + 0.15, -0.1), at(lambda s: s.left + 0.15, 0.9), at(el, 0.9)])
    if st.kind != "motorway" and st.z.max() > 2:           # rails on the banks
        hi = (st.z > 1.6) & ~st.deck & (st.left > (L.RAMP_L - .02 if st.kind == "ramp" else 0))
        for sg in (1, -1):
            o = np.where(sg > 0, st.left + 0.5, -st.right - 0.5)
            for r in runs(hi):
                steel.grid([st.at(o)[r] + UPZ * 0.5, st.at(o)[r] + UPZ * 0.85])


def post(x, y, z0, z1, r=0.55, n=14):
    a = np.linspace(0, 2 * np.pi, n + 1)
    c = np.column_stack([x + r * np.cos(a), y + r * np.sin(a), np.zeros(n + 1)])
    conc.grid([c + UPZ * z1, c + UPZ * z0])


def free_place(x, y, z, me):
    """No other road under this place within 2 m of a pier."""
    for o in S:
        if o is me:
            continue
        d = np.hypot(o.xy[:, 0] - x, o.xy[:, 1] - y)
        i = int(np.argmin(d))
        if d[i] < max(o.left[i], o.right[i]) + 1.6 and o.z[i] < z - 3:
            if o.kind == "motorway" and d[i] < 0.9:
                continue                                   # the reserve
            return False
    return True


for st in S:                                               # piers
    for r in runs(st.deck):
        i = np.arange(r.start, r.stop)
        if len(i) < 100:
            mid = i[np.argmin(np.hypot(*(st.xy[i].T)))]
            xs = np.array([mid])
            for o in ((-8, -2.7, 2.7, 8) if st.kind == "motorway" else (-2.2, 2.2) if st.kind == "road" else ()):
                p = st.at(o)[mid]
                post(p[0], p[1], -1.5, st.z[mid] - 1.0, 0.45)
            continue
        want = np.arange(18, len(i) - 12, 34)
        for w in want:
            for off in sorted(range(-14, 15, 2), key=abs):
                j = i[min(max(w + off, 0), len(i) - 1)]
                if free_place(*st.xy[j], st.z[j], st):
                    p = st.at((st.left - st.right) / 2)[j]
                    post(p[0], p[1], -1.5, st.z[j] - 1.8, 1.0, 20)
                    break
for x, y, z, r in rounds:
    n = 73
    a = np.linspace(0, 2 * np.pi, n)
    ring = lambda q, dz=0.0: np.column_stack([x + q * np.cos(a), y + q * np.sin(a), np.full(n, z + 0.03 + dz)])
    qs = np.linspace(r, r - 7.5, 5)
    road.grid([ring(q) for q in qs], [np.column_stack([np.full(n, 0.0), a * r]) for q in qs])
    paint.grid([ring(r - 0.25, 0.01), ring(r - 0.45, 0.01)])
    conc.grid([ring(r - 7.5), ring(r - 7.5, 0.15), ring(r - 7.9, 0.15)])
    g = Buf()
    g.grid([ring(r - 7.9, 0.12), ring(r - 10, 0.5), ring(0.01, 1.0)])
    g.make("island", GRASS)

road.make("roads", ASPH)
paint.make("paint", WHITE)
conc.make("decks", CONC)
steel.make("rails", STEEL)

# the ground
far = 700
step = 1.0 if max(ext) < 700 else 1.6
xs, ys = np.arange(-ext[0], ext[0] + step, step), np.arange(-ext[1], ext[1] + step, step)
X, Y = np.meshgrid(xs, ys)
H = L.ground(S, rounds, X, Y)
g = Buf()
g.grid([np.column_stack([X[:, i], Y[:, i], H[:, i]]) for i in range(len(xs))][::-1])
g.make("ground", GRASS)
me = bpy.data.meshes.new("beyond")
me.from_pydata([(-6000, -6000, -0.6), (6000, -6000, -0.6), (6000, 6000, -0.6), (-6000, 6000, -0.6)], [], [(0, 1, 2, 3)])
me.materials.append(GRASS)
sc.collection.objects.link(bpy.data.objects.new("beyond", me))

# trees (the app's own shapes), off the roads
rng = np.random.default_rng(4)
from fresing_render.blender import maker_scatter as MS                # noqa: E402

trees = [MS.mesh_from(f"tree {k}", PS.tree(seed=k + 1, height=9 + 1.6 * k, lod="LIGHT", kind=k % 3)) for k in range(4)]
trees += [MS.mesh_from(f"bush {k}", PS.bush(seed=k + 1, size=2.2, lod="LIGHT")) for k in range(2)]
near = np.vstack([st.xy[::4] for st in S])


def plant(x, y, k, scale):
    if np.hypot(near[:, 0] - x, near[:, 1] - y).min() < (27 if k < 4 else 21):
        return
    i, j = int((x + ext[0]) / step), int((y + ext[1]) / step)
    z = H[j, i] if 0 <= i < len(xs) and 0 <= j < len(ys) else -1.0
    ob = bpy.data.objects.new("t", trees[k])
    ob.location, ob.rotation_euler, ob.scale = (x, y, z - 0.1), (0, 0, rng.uniform(0, 6.28)), [scale] * 3
    sc.collection.objects.link(ob)


R0 = max(ext) + 250
for _ in range(34):                                        # groups of trees
    cx, cy = rng.uniform(-R0, R0, 2)
    for _i in range(rng.integers(8, 34)):
        plant(cx + rng.normal(0, 26), cy + rng.normal(0, 17), int(rng.integers(0, 6)), rng.uniform(0.8, 1.25))
for a_, b_ in (((-R0, 330), (R0, 390)), ((-R0, -380), (R0, -300)), ((390, -R0), (430, R0))):     # rows
    for f in np.linspace(0, 1, 90):
        plant(a_[0] + (b_[0] - a_[0]) * f, a_[1] + (b_[1] - a_[1]) * f, int(rng.integers(0, 4)), rng.uniform(0.85, 1.1))

# traffic: plain shapes, for the size
PAINTS = [mat(f"car {i}", c, 0.3, 0.0, 0.02) for i, c in enumerate(((.55, .55, .56), (.03, .03, .035), (.32, .02, .02),
                                                                  (.03, .07, .2), (.6, .6, .58), (.12, .13, .14)))]
GLASS, TYRE = mat("glass", (.02, .025, .03), 0.1), mat("tyre", (.015, .015, .015), 0.9)


def box(parts, x0, x1, w, z0, z1, m, top=1.0, dx=0.0):
    v = [(x, y, z0) for x in (x0, x1) for y in (-w / 2, w / 2)]
    v += [(x + (dx if x == x0 else -dx), y * top, z1) for x in (x0, x1) for y in (-w / 2, w / 2)]
    parts.append((v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m))


def vehicle(kind, m):
    P_ = []
    if kind == "car":
        box(P_, -2.2, 2.2, 1.8, 0.3, 0.85, m)
        box(P_, -1.9, 1.0, 1.6, 0.85, 1.45, GLASS, 0.85, 0.5)
        box(P_, -1.3, 0.45, 1.36, 1.44, 1.48, m)
        wheels = (-1.35, 1.35)
        half, rw = 0.82, 0.33
    else:
        box(P_, -8.2, 5.3, 2.5, 1.1, 4.0, m)
        box(P_, 5.9, 8.1, 2.45, 0.7, 3.7, PAINTS[(PAINTS.index(m) + 3) % 6], 0.95)
        box(P_, 7.95, 8.13, 2.2, 1.9, 3.0, GLASS)
        wheels = (-6.8, -5.5, -4.2, 4.0, 7.0)
        half, rw = 1.1, 0.5
    for x in wheels:
        for y in (-half, half):
            n = 12
            a = np.linspace(0, 2 * np.pi, n, endpoint=False)
            v = [(x + rw * np.cos(q), y + e, rw + rw * np.sin(q)) for e in (-0.14, 0.14) for q in a]
            P_.append((v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n)
                                                                              for i in range(n)], TYRE))
    me = bpy.data.meshes.new(kind)
    V, F, I, ms = [], [], [], []
    for v, f, mm in P_:
        if mm not in ms:
            ms.append(mm)
        F += [tuple(i + len(V) for i in q) for q in f]
        I += [ms.index(mm)] * len(f)
        V += v
    me.from_pydata(V, [], F)
    for mm in ms:
        me.materials.append(mm)
    me.polygons.foreach_set("material_index", I)
    return me


CARS = [vehicle("car", m) for m in PAINTS]
TRUCKS = [vehicle("truck", m) for m in PAINTS[:1] + PAINTS[3:5]]


def drive(st, i, o, back, truck):
    p, t = st.at(o)[i], st.t[i] * (-1 if back else 1)
    ob = bpy.data.objects.new("v", (TRUCKS if truck else CARS)[int(rng.integers(0, 3 if truck else 6))])
    ob.location = (p[0], p[1], p[2] + 0.03)
    g_ = (st.z[min(i + 3, len(st.z) - 1)] - st.z[max(i - 3, 0)]) / 6 * (-1 if back else 1)
    ob.rotation_euler = (0, -math.atan(g_), math.atan2(t[1], t[0]))
    sc.collection.objects.link(ob)


for st in S:
    for side in ((1, -1) if st.kind != "ramp" else (0,)):
        for ln in ((L.L1 + 1.8, L.L1 + 5.4) if st.kind == "motorway" else (1.8,) if st.kind == "road" else (0,)):
            s = rng.uniform(10, 60)
            while s < st.s[-1] - 12:
                i = int(np.searchsorted(st.s, s))
                ok = st.kind != "motorway" or st.left[i] > 12
                if st.kind == "road" and any(np.hypot(st.xy[i, 0] - r[0], st.xy[i, 1] - r[1]) < r[3] + 10 for r in rounds):
                    ok = False
                if ok:
                    drive(st, i, side * ln, side > 0, rng.uniform() < (0.35 if ln > 5 or st.kind == "ramp" else 0.04))
                s += rng.uniform(28, 120 if st.kind == "motorway" else 230)

# light
w = bpy.data.worlds.new("sky")
sc.world = w
w.use_nodes = True
sky = w.node_tree.nodes.new("ShaderNodeTexSky")
sky.sun_elevation, sky.sun_rotation = math.radians(38), math.radians(215)
sky.sun_intensity = 0.6
w.node_tree.links.new(sky.outputs[0], w.node_tree.nodes["Background"].inputs[0])
w.node_tree.nodes["Background"].inputs[1].default_value = 0.12
VIEWS = {"diamond": ((-235, -300, 165), (5, -25, 0), 31), "half_clover": ((-290, -460, 260), (25, -48, 0), 31),
         "trumpet": ((-350, -470, 285), (-20, -20, 0), 32), "clover": ((-400, -510, 365), (0, -65, 0), 33),
         "clover_flyovers": ((-500, -500, 310), (0, -80, 0), 33), "section": ((-118, -13, 9), (30, 9, 0), 30)}
eye, aim, lens = VIEWS[shape]
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
cam.location = eye
cam.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
cam.data.lens, cam.data.clip_end = lens, 12000
sc.camera = cam
sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.use_denoising = SPP, True
sc.cycles.max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = W, int(W * 0.5625)
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 88
sc.render.filepath = str(Path(out).resolve())
print("faces", sum(len(o.data.polygons) for o in sc.objects if o.type == "MESH" and o.name in ("roads", "paint", "decks", "ground")))
bpy.ops.render.render(write_still=True)
