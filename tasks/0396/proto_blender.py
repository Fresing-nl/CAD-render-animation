"""Study 0396: the sea of round 2 drawn in Blender 5.2.3 (bpy module) – throw-away prototype, not app code.

Three ways of making the same sea (``--mode``):
  sines  – today's way: N travelling sine waves in Geometry Nodes (height) and the shader (normals to the horizon);
  fft    – an FFT ocean: 3 square tiles (cascades), each baked frame by frame to an EXR image sequence
           (R, G = sideways push, B = height, A = Jacobian for the foam) for a seamless loop; GN and the shader read them;
  mix    – sines for the long waves (up to 2.2 x the peak frequency: no repeat, exact everywhere, cheap for vessel
           motion), FFT tiles only for the short waves (detail and sparkle near the camera, short loop).

The mesh: polar rings round the camera's ground point (snapped to 0.5 m), fine near the camera, 20 km to the horizon,
the far rings bent down by the earth's curvature (z -= r^2 / 2R) instead of today's rising rim.

    ~/venv/bin/python tasks/0396/proto_blender.py still NORTH_SEA --mode mix [--out name] [--set hs=3 tp=9 …]
    ~/venv/bin/python tasks/0396/proto_blender.py clip NORTH_SEA --mode mix --seconds 6
    ~/venv/bin/python tasks/0396/proto_blender.py measure --mode mix|fft|sines [--type NORTH_SEA]
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import math
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402
import hulls  # noqa: E402
import presets as P  # noqa: E402
import sea2 as S  # noqa: E402

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

FPS = 24
EARTH = 6_371_000.0
NEAR = 320.0                     # m round the camera: real geometry (waves); beyond: the shader's normals only
BAKES = os.path.join(os.environ.get("SEA2_BAKES", "/tmp/sea2_bakes"))
CAM_EYE, CAM_AT = Vector((-120.0, -135.0, 14.0)), Vector((0.0, 10.0, 1.0))


# ---------------------------------------------------------------------------
# what is drawn how
# ---------------------------------------------------------------------------

@dataclasses.dataclass
class Plan:
    spec: S.Spec
    mode: str
    rows: list                   # sines (amp, dx, dy, k, ph, omega)
    sizes: tuple                 # FFT tiles (m), () = none
    n: int
    loop: float
    k_from: float
    lam: float = 0.0             # crest push of the sines (Gerstner), m per m of amplitude

def plan(spec: S.Spec, mode: str, budget: str = "MEDIUM") -> Plan:
    b = S.BUDGETS[budget]
    if mode == "sines":
        rows = S.sines(spec, 28)
        return Plan(spec, mode, rows, (), 0, 0.0, 0.0, spec.chop * S.sines_chop_limit(rows))
    if mode == "fft":
        return Plan(spec, mode, S.focused_group(spec) if spec.rogue else [], S.sizes_for(spec), b["n"], b["loop"], 0.0)
    # mix: sines to 2.2 x each system's peak; FFT above the wind sea's 2.2 x peak
    rows = S.sines(spec, 28, hi=2.2)
    wp = 2 * math.pi / (spec.tp if spec.hs > 0 else min(sw.tp for sw in spec.swells))
    k_from = float(S.k_of(2.2 * wp, spec.depth))
    lam = 2 * math.pi / k_from
    big = max(8.0 * lam, 6.0)
    loop = {"LOW": 20.0, "MEDIUM": 30.0, "HIGH": 60.0}[budget]
    return Plan(spec, mode, rows, (round(big, 2), round(big / 5.75, 2)), b["n"], loop, k_from,
                spec.chop * S.sines_chop_limit(rows))


def bake(pl: Plan, folder: str, codec: str = "ZIP", frames: int | None = None) -> dict:
    """Every frame of the loop, per cascade one RGBA half-float EXR (dx, dy, dz, Jacobian). Returns the times / sizes."""
    if not pl.sizes:
        return dict(frames=0)
    os.makedirs(folder, exist_ok=True)
    t0 = time.perf_counter()
    C = S.Cascades(pl.spec, n=pl.n, sizes=pl.sizes, loop=pl.loop, k_from=pl.k_from)
    t_init = time.perf_counter() - t0
    nf = int(round(pl.loop * FPS)) if frames is None else frames
    sc = bpy.context.scene
    st = sc.render.image_settings
    st.file_format, st.color_depth, st.exr_codec, st.color_mode = "OPEN_EXR", "16", codec, "RGBA"
    imgs = [bpy.data.images.new(f"sea2 bake {i}", pl.n, pl.n, alpha=True, float_buffer=True) for i in range(len(pl.sizes))]
    t_fft = t_write = 0.0
    for f in range(nf):
        ta = time.perf_counter()
        fr = C.frame(f / FPS, want=("disp", "jac"))
        js = C.jacobian(fr)
        tb = time.perf_counter()
        for i, (d, j) in enumerate(zip(fr, js)):
            px = np.stack([d["dx"], d["dy"], d["dz"], j.astype(np.float32)], axis=-1)
            imgs[i].pixels.foreach_set(px.ravel())
            imgs[i].save_render(os.path.join(folder, f"c{i}_{f + 1:04d}.exr"), scene=sc)
        t_fft += tb - ta
        t_write += time.perf_counter() - tb
    for im in imgs:
        bpy.data.images.remove(im)
    size = sum(os.path.getsize(os.path.join(folder, x)) for x in os.listdir(folder))
    info = dict(frames=nf, cascades=len(pl.sizes), n=pl.n, sizes=list(pl.sizes), loop=pl.loop, lam=round(C.lam, 3),
                init_s=round(t_init, 2), fft_s=round(t_fft, 1), write_s=round(t_write, 1),
                per_frame_ms=round((t_fft + t_write) / nf * 1000, 1), mb=round(size / 1e6, 1), codec=codec,
                hs_modes=round(C.hs_realised(), 3))
    with open(os.path.join(folder, "bake.json"), "w") as fh:
        json.dump(info, fh)
    return info


# ---------------------------------------------------------------------------
# nodes
# ---------------------------------------------------------------------------

class NB:
    def __init__(self, nt):
        self.nt, self.i = nt, 0

    def new(self, kind, **props):
        n = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        n.location = (200 * (self.i // 30), -40 * (self.i % 30))
        self.i += 1
        return n

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif v is not None:
            sock.default_value = v

    def m(self, op, a, b=None, c=None):
        n = self.new("ShaderNodeMath", operation=op)
        for i, v in enumerate((a, b, c)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def v(self, op, a, b=None, c=None):
        n = self.new("ShaderNodeVectorMath", operation=op)
        for i, x in enumerate((a, b, c)):
            self.put(n.inputs[i], x)
        return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs["Vector"]

    def comb(self, x, y, z):
        n = self.new("ShaderNodeCombineXYZ")
        for i, a in enumerate((x, y, z)):
            self.put(n.inputs[i], a)
        return n.outputs[0]

    def sep(self, v):
        n = self.new("ShaderNodeSeparateXYZ")
        self.put(n.inputs[0], v)
        return n.outputs

    def ramp(self, x, a, b, lo=0.0, hi=1.0, smooth=False):
        n = self.new("ShaderNodeMapRange", clamp=True)
        if smooth:
            n.interpolation_type = "SMOOTHSTEP"
        for k, val in (("Value", x), ("From Min", a), ("From Max", b), ("To Min", lo), ("To Max", hi)):
            self.put(n.inputs[k], val)
        return n.outputs["Result"]

    def acc(self, tot, v, f=1.0):
        return self.m("MULTIPLY", v, f) if tot is None else self.m("MULTIPLY_ADD", v, f, tot)


def sines_nodes(b: NB, x, y, t, rows, dist=None, slopes=False, push=0.0):
    """Height (and slope x, y) of the sines at (x, y, t); a wave shorter than the rings resolve fades out with
    ``dist`` (5 … 8 wavelengths, as today); in the shader by the camera distance (150 … 400 x the wavelength, as
    today)."""
    P_ = b.comb(x, y, t)
    h = sx = sy = None
    px = py = None
    for a, dx, dy, k, ph, om in rows:
        lam = 2 * math.pi / k
        p = b.m("ADD", b.v("DOT_PRODUCT", P_, (k * dx, k * dy, -om)), ph)
        f = None
        if dist is not None:
            f = b.ramp(dist[0], dist[1] * lam, dist[2] * lam, 1.0, 0.0)
        s = b.m("SINE", p)
        if f is not None:
            s = b.m("MULTIPLY", s, f)
        h = b.acc(h, s, a)
        if push:
            c = b.m("COSINE", p)
            if f is not None:
                c = b.m("MULTIPLY", c, f)
            px = b.acc(px, c, -push * a * dx)
            py = b.acc(py, c, -push * a * dy)
        if slopes:
            c = b.m("COSINE", p)
            if f is not None:
                c = b.m("MULTIPLY", c, f)
            sx = b.acc(sx, c, a * k * dx)
            sy = b.acc(sy, c, a * k * dy)
    if push:
        return h, px, py
    return h, sx, sy


def load_seq(folder, i, nf):
    path = os.path.join(folder, f"c{i}_0001.exr")
    img = bpy.data.images.load(path, check_existing=True)
    img.source = "SEQUENCE"
    img.colorspace_settings.name = "Non-Color"
    img["nf"] = nf
    return img


def gn_tree(pl: Plan, folder: str, cam) -> bpy.types.NodeTree:
    ng = bpy.data.node_groups.new("sea2 waves", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    b = NB(ng)
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    st = b.new("GeometryNodeInputSceneTime")
    oi = b.new("GeometryNodeObjectInfo")
    oi.inputs["Object"].default_value = cam
    camxy = b.sep(oi.outputs["Location"])
    snap = lambda v: b.m("SNAP", v, 0.5)
    cx, cy = snap(camxy["X"]), snap(camxy["Y"])
    p = b.sep(b.new("GeometryNodeInputPosition").outputs[0])
    x, y = b.m("ADD", p["X"], cx), b.m("ADD", p["Y"], cy)           # world xy of this vertex (the mesh follows the camera)
    r = b.v("LENGTH", b.comb(p["X"], p["Y"], 0.0))
    t = st.outputs["Seconds"]
    h, dx, dy = sines_nodes(b, x, y, t, pl.rows, dist=(r, 5.0, 8.0), push=pl.lam)
    if pl.sizes:
        nf = int(round(pl.loop * FPS))
        fr = b.m("ADD", b.m("FLOORED_MODULO", b.m("SUBTRACT", st.outputs["Frame"], 1.0), float(nf)), 1.0)
        fade = b.ramp(r, 0.35 * NEAR, NEAR, 1.0, 0.0)
        for i, L in enumerate(pl.sizes):
            if not pl.rows and i == len(pl.sizes) - 1 and i > 0:
                continue                 # FFT only: the smallest tile is finer than the mesh – the shader's bump draws it
            tex = b.new("GeometryNodeImageTexture")
            tex.interpolation = "Linear"
            tex.extension = "REPEAT"
            tex.inputs["Image"].default_value = load_seq(folder, i, nf)
            b.put(tex.inputs["Vector"], b.comb(b.m("DIVIDE", x, L), b.m("DIVIDE", y, L), 0.0))
            b.put(tex.inputs["Frame"], fr)
            c = b.sep(tex.outputs["Color"])
            fi = fade if i == 0 else b.ramp(r, 4 * L, 8 * L, 1.0, 0.0)
            h = b.acc(h, b.m("MULTIPLY", c["Z"], fi))
            dx = b.acc(dx, b.m("MULTIPLY", c["X"], fi))
            dy = b.acc(dy, b.m("MULTIPLY", c["Y"], fi))
    # far away: no waves; the earth's curvature takes the far sea down to the real horizon
    hfar = b.m("MULTIPLY", b.m("MULTIPLY", r, r), -1.0 / (2 * EARTH))
    hz = b.m("ADD", b.m("MULTIPLY", h if h is not None else 0.0, b.ramp(r, NEAR, 1.6 * NEAR, 1.0, 0.0, True)), hfar)
    store = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT_VECTOR", domain="POINT")
    store.inputs["Name"].default_value = "fr_rest"
    b.put(store.inputs["Geometry"], gin.outputs[0])
    b.put(store.inputs["Value"], b.comb(x, y, 0.0))
    sp = b.new("GeometryNodeSetPosition")
    b.put(sp.inputs["Geometry"], store.outputs[0])
    b.put(sp.inputs["Offset"], b.comb(b.m("ADD", cx, dx if dx is not None else 0.0),
                                      b.m("ADD", cy, dy if dy is not None else 0.0), hz))
    b.put(gout.inputs[0], sp.outputs[0])
    return ng


def water_material(pl: Plan, folder: str, look: dict, foam_th: float) -> bpy.types.Material:
    mat = bpy.data.materials.new("sea2 water")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    b = NB(nt)
    rest = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY")
    rest.attribute_name = "fr_rest"
    xyz = b.sep(rest.outputs["Vector"])
    x, y = xyz["X"], xyz["Y"]
    tv = b.new("ShaderNodeValue")
    tv.name = "fr_time"
    t = tv.outputs[0]
    dist = b.new("ShaderNodeCameraData").outputs["View Distance"]
    h, sx, sy = sines_nodes(b, x, y, t, pl.rows, dist=(dist, 150.0, 400.0), slopes=True)
    # the sines' slope as the normal; FFT only: no sines – the mesh's own normal (the bump below adds to it)
    normal = b.v("NORMALIZE", b.comb(b.m("MULTIPLY", sx, -1.0), b.m("MULTIPLY", sy, -1.0), 1.0)) if pl.rows else None
    jac = None
    if pl.sizes:
        nf = int(round(pl.loop * FPS))
        hd = hc = None
        for i, L in enumerate(pl.sizes):
            tex = b.new("ShaderNodeTexImage", interpolation="Linear", extension="REPEAT")
            img = load_seq(folder, i, nf)
            tex.image = img
            tex.image_user.frame_duration = nf
            tex.image_user.frame_start = 1
            tex.image_user.use_cyclic = True
            tex.image_user.use_auto_refresh = True
            b.put(tex.inputs["Vector"], b.comb(b.m("DIVIDE", x, L), b.m("DIVIDE", y, L), 0.0))
            c = b.sep(tex.outputs["Color"])
            fi = b.ramp(dist, 60.0 * L / 8, 400.0 * L / 8, 1.0, 0.0)
            # where Geometry Nodes already moved the mesh by this tile (its own fade, as in gn_tree), the mesh's
            # normal carries its slope: the bump only takes over where the geometry stops (no slope counted twice)
            # (mix: the sines' analytic normal replaces the mesh's, so the bump carries every tile everywhere)
            hc = b.acc(hc, b.m("MULTIPLY", c["Z"], fi))          # the tiles' height (crests, foam)
            if pl.rows:
                hd = b.acc(hd, b.m("MULTIPLY", c["Z"], fi))
            else:
                geo = (b.ramp(dist, 0.35 * NEAR, NEAR, 1.0, 0.0) if i == 0 else
                       0.0 if i == len(pl.sizes) - 1 else b.ramp(dist, 4 * L, 8 * L, 1.0, 0.0))
                hd = b.acc(hd, b.m("MULTIPLY", c["Z"], b.m("MULTIPLY", fi, b.m("SUBTRACT", 1.0, geo))))
            j = b.m("SUBTRACT", 1.0, tex.outputs["Alpha"])          # 1 - J: high where the surface is squeezed
            jac = j if jac is None else b.m("MAXIMUM", jac, b.m("MULTIPLY", j, fi))
        bump = b.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 1.0
        b.put(bump.inputs["Height"], hd)
        if normal is not None:
            b.put(bump.inputs["Normal"], normal)
        normal = bump.outputs["Normal"]
    else:                                                        # today's look: a noise bump near the camera
        rip = b.new("ShaderNodeTexNoise", noise_dimensions="4D")
        rip.inputs["Scale"].default_value = 1.3
        rip.inputs["Detail"].default_value = 4.0
        b.put(rip.inputs["Vector"], rest.outputs["Vector"])
        b.put(rip.inputs["W"], b.m("MULTIPLY", t, 0.45))
        bump = b.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.06
        b.put(bump.inputs["Strength"], b.ramp(dist, 25.0, 250.0, 0.18, 0.0))
        b.put(bump.inputs["Height"], rip.outputs["Fac"])
        b.put(bump.inputs["Normal"], normal)
        normal = bump.outputs["Normal"]
    sig = max(math.sqrt(sum(r[0] ** 2 for r in pl.rows) / 2.0), 1e-3)
    if h is None and pl.sizes:                                   # FFT only: crests and foam from the tiles' height
        h, sig = hc, max(S.hs_total(pl.spec) / 4.0, 1e-3)
    crest = b.ramp(h, 1.0 * sig, 3.0 * sig, 0.0, 0.55, True) if h is not None else 0.0
    mix = b.new("ShaderNodeMix", data_type="RGBA")
    b.put(mix.inputs["Factor"], crest)
    mix.inputs[6].default_value = (*look["deep"], 1.0)
    mix.inputs[7].default_value = (*[d + s for d, s in zip(look["deep"], look["scatter"])], 1.0)
    col = mix.outputs[2]
    rough = b.ramp(dist, 20.0, 3000.0, 0.02, 0.09)
    if foam_th < 8.0 and h is not None:
        # white caps: high crests + squeezed surface (Jacobian) in patches; threshold set by the wind (Monahan)
        f = b.m("ADD", b.m("MULTIPLY", h, 0.8 / sig), b.m("MULTIPLY", jac, 3.0) if jac is not None else 0.0)
        noise = b.new("ShaderNodeTexNoise", noise_dimensions="4D")
        noise.inputs["Scale"].default_value = 0.035
        noise.inputs["Detail"].default_value = 3.0
        b.put(noise.inputs["Vector"], rest.outputs["Vector"])
        b.put(noise.inputs["W"], b.m("MULTIPLY", t, 0.05))
        f = b.m("ADD", f, b.m("MULTIPLY", b.m("SUBTRACT", noise.outputs["Fac"], 0.5), 3.0))
        th = 0.8 * foam_th + 0.2        # Monahan's share of the sea for the wind (sea2.monahan_threshold)
        lace = b.new("ShaderNodeTexNoise", noise_dimensions="4D")
        lace.inputs["Scale"].default_value = 0.45
        lace.inputs["Detail"].default_value = 6.0
        b.put(lace.inputs["Vector"], rest.outputs["Vector"])
        b.put(lace.inputs["W"], b.m("MULTIPLY", t, 0.25))
        foam = b.m("MULTIPLY", b.ramp(f, th, th + 0.35, 0.0, 1.0, True), b.ramp(lace.outputs["Fac"], 0.32, 0.68, 0.45, 1.0))
        m2 = b.new("ShaderNodeMix", data_type="RGBA")
        b.put(m2.inputs["Factor"], foam)
        b.put(m2.inputs[6], col)
        m2.inputs[7].default_value = (0.80, 0.83, 0.85, 1.0)
        col = m2.outputs[2]
        rough = b.ramp(foam, 0.0, 1.0, rough, 0.6)
    bsdf = b.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["IOR"].default_value = 1.333
    b.put(bsdf.inputs["Base Color"], col)
    b.put(bsdf.inputs["Roughness"], rough)
    b.put(bsdf.inputs["Normal"], normal)
    out = b.new("ShaderNodeOutputMaterial")
    b.put(out.inputs["Surface"], bsdf.outputs[0])
    # the shader's time: a simple-expression driver (scripts off), as the app's
    fc = tv.outputs[0].driver_add("default_value")
    d = fc.driver
    d.type = "SCRIPTED"
    d.expression = f"frame / {FPS}"
    return mat


# ---------------------------------------------------------------------------
# the scene
# ---------------------------------------------------------------------------

def rings(near: float = NEAR, n: int = 256):
    rs, r = [], 0.4
    step = 1 + 2 * math.pi / n
    while r < near * 1.6:
        rs.append(r)
        r *= step
    while r < 20_000.0:
        r = min(20_000.0, r * 1.45)
        rs.append(r)
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    R = np.array(rs)
    verts = np.concatenate([np.zeros((1, 3))] + [np.stack([q * np.cos(ang), q * np.sin(ang), np.zeros(n)], 1) for q in R])
    i = np.arange(n)
    tris = np.stack([np.zeros(n, int), 1 + i, 1 + (i + 1) % n], 1)
    quads = np.concatenate([np.stack([1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + (i + 1) % n, 1 + j * n + (i + 1) % n], 1)
                            for j in range(len(rs) - 1)])
    me = bpy.data.meshes.new("sea2")
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    nl = np.concatenate([np.full(len(tris), 3), np.full(len(quads), 4)])
    loops = np.concatenate([tris.ravel(), quads.ravel()])
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", loops.astype(np.int32))
    me.polygons.add(len(nl))
    starts = np.concatenate([[0], np.cumsum(nl)[:-1]])
    me.polygons.foreach_set("loop_start", starts.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(nl), bool))
    me.update()
    return me


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import addon_utils
    addon_utils.enable("cycles", default_set=True)


def scene(pl: Plan, folder: str, look: dict, foam_th: float, light: str = "day"):
    sc = bpy.context.scene
    sc.render.fps = FPS
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    cam.location = CAM_EYE
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (CAM_AT - CAM_EYE).to_track_quat("-Z", "Y")
    cam.data.lens = 32
    cam.data.clip_end = 30_000
    sc.camera = cam
    # world: a sky, a sun (the same in every picture)
    w = bpy.data.worlds.new("sea2 sky")
    sc.world = w
    w.use_nodes = True
    sky = w.node_tree.nodes.new("ShaderNodeTexSky")
    for attr, val in (("sun_elevation", math.radians(28.0)), ("sun_rotation", math.radians(200.0)), ("air_density", 1.0),
                      ("aerosol_density", 1.5)):
        try:
            setattr(sky, attr, val)
        except Exception:
            pass
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Strength"].default_value = 0.12
    w.node_tree.links.new(sky.outputs[0], bg.inputs[0])
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.data.angle = math.radians(0.6)
    sun.rotation_euler = (math.radians(62.0), 0.0, math.radians(200.0 + 90.0))
    sc.collection.objects.link(sun)
    # an invented 124 m hull (the public demo ship's class) with a deckhouse
    v, f = hulls.monohull(124.0, 26.0, 11.0, 6.0)
    hm = bpy.data.meshes.new("hull")
    hm.from_pydata([tuple(p) for p in v], [], [tuple(q) for q in f])
    hull = bpy.data.objects.new("Invented vessel 124 m", hm)
    sc.collection.objects.link(hull)
    hmat = bpy.data.materials.new("hull")
    hmat.use_nodes = True
    hmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.022, 0.018, 1)
    hm.materials.append(hmat)
    bv, bf = hulls.box(22, 20, 14, 5.0)
    bm = bpy.data.meshes.new("house")
    bm.from_pydata([tuple(p) for p in bv], [], [tuple(q) for q in bf])
    house = bpy.data.objects.new("deckhouse", bm)
    house.location = (38, 0, 0)
    sc.collection.objects.link(house)
    wmat = bpy.data.materials.new("white")
    wmat.use_nodes = True
    wmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.75, 0.75, 0.72, 1)
    bm.materials.append(wmat)
    # the sea
    me = rings()
    sea = bpy.data.objects.new("sea2", me)
    sc.collection.objects.link(sea)
    mod = sea.modifiers.new("waves", "NODES")
    mod.node_group = gn_tree(pl, folder, cam)
    me.materials.append(water_material(pl, folder, look, foam_th))
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.view_settings.view_transform = "AgX"
    return sc, cam, sea


def folder_for(tid: str, mode: str, spec: S.Spec, budget: str) -> str:
    import hashlib
    key = hashlib.md5(repr((dataclasses.asdict(spec), mode, budget)).encode()).hexdigest()[:8]
    return os.path.join(BAKES, f"{tid.lower()}_{mode}_{budget.lower()}_{key}")


def ensure_bake(pl: Plan, folder: str, frames: int | None = None) -> dict:
    j = os.path.join(folder, "bake.json")
    if pl.sizes and os.path.isfile(j):
        return json.load(open(j))
    if os.path.isdir(folder):
        shutil.rmtree(folder)
    return bake(pl, folder, frames=frames)


def parse_set(items, spec: S.Spec) -> S.Spec:
    kw = {}
    for it in items or []:
        k, v = it.split("=", 1)
        if k == "swell_toward":
            kw["swells"] = tuple(dataclasses.replace(sw, toward=float(v)) for sw in spec.swells)
        elif k == "rogue":
            kw["rogue"] = dict(height=float(v), x=-30.0, y=-50.0, t=73 / FPS)
        else:
            kw[k] = type(getattr(spec, k))(float(v)) if not isinstance(getattr(spec, k), int) else int(float(v))
    return dataclasses.replace(spec, **kw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("still", "clip", "measure", "bake"))
    ap.add_argument("type", nargs="?", default="NORTH_SEA")
    ap.add_argument("--mode", default="mix")
    ap.add_argument("--budget", default="MEDIUM")
    ap.add_argument("--set", nargs="*")
    ap.add_argument("--out")
    ap.add_argument("--frame", type=int, default=73)
    ap.add_argument("--seconds", type=float, default=5.0)
    ap.add_argument("--res", default="960x540")
    ap.add_argument("--samples", type=int, default=48)
    a = ap.parse_args()
    reset()
    spec = parse_set(a.set, P.spec_of(a.type))
    look = P.LOOKS[P.TYPES[a.type][8]]
    pl = plan(spec, a.mode, a.budget)
    folder = folder_for(a.type, a.mode, spec, a.budget)
    t0 = time.perf_counter()
    binfo = ensure_bake(pl, folder)
    bake_s = time.perf_counter() - t0
    th = S.monahan_threshold(spec.wind_bft, spec.foam) if spec.wind_bft else 9.0
    sc, cam, sea = scene(pl, folder, look, th)
    w, h = (int(v) for v in a.res.split("x"))
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.cycles.samples = a.samples
    name = a.out or f"{a.type.lower()}_{a.mode}"
    rec = dict(type=a.type, mode=a.mode, budget=a.budget, set=a.set or [], spec=dataclasses.asdict(spec),
               rows=len(pl.rows), sizes=list(pl.sizes), bake=binfo, bake_wall_s=round(bake_s, 1), lam_sines=round(pl.lam, 3))
    if a.what == "bake":
        print(json.dumps(rec))
        return
    if a.what == "measure":
        rec.update(measure(sc, sea))
        common.save(f"proto_measure_{a.mode}_{a.type.lower()}", rec)
        return
    os.makedirs(common.IMG, exist_ok=True)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 88
    if a.what == "still":
        sc.frame_set(a.frame)
        sc.render.filepath = os.path.join(common.IMG, name + ".jpg")
        t1 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        rec["render_s"] = round(time.perf_counter() - t1, 1)
    else:
        frames_dir = os.path.join(BAKES, "frames_" + name)
        shutil.rmtree(frames_dir, ignore_errors=True)
        os.makedirs(frames_dir)
        sc.render.image_settings.file_format = "PNG"
        sc.frame_start, sc.frame_end = 1, int(a.seconds * FPS)
        t1 = time.perf_counter()
        for f in range(sc.frame_start, sc.frame_end + 1, 2):        # 12 pictures a second
            sc.frame_set(f)
            sc.render.filepath = os.path.join(frames_dir, f"{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        rec["render_s"] = round(time.perf_counter() - t1, 1)
        out = os.path.join(common.IMG, name + ".mp4")
        os.system(f"ffmpeg -y -loglevel error -framerate 12 -pattern_type glob -i '{frames_dir}/*.png' -c:v libx264 "
                  f"-pix_fmt yuv420p -crf 26 -movflags +faststart '{out}'")
        rec["mp4_kb"] = round(os.path.getsize(out) / 1024) if os.path.isfile(out) else None
    common.save("render_" + name, rec)


def measure(sc, sea) -> dict:
    """GN cost per frame (the sea alone: frame_set of a scene that has only the sea + camera + hull)."""
    out = {}
    dg = bpy.context.evaluated_depsgraph_get()
    me = sea.evaluated_get(dg).to_mesh()
    out["sea_vertices"] = len(me.vertices)
    sea.evaluated_get(dg).to_mesh_clear()
    out["gn_nodes"] = len(sea.modifiers[0].node_group.nodes)
    out["material_nodes"] = len(sea.active_material.node_tree.nodes)
    best = 1e9
    for _ in range(2):
        sc.frame_set(1)
        t0 = time.perf_counter()
        for f in range(2, 42):
            sc.frame_set(f)
        best = min(best, (time.perf_counter() - t0) / 40 * 1000)
    out["frame_ms"] = round(best, 2)
    sea.modifiers[0].show_viewport = False
    sc.frame_set(1)
    t0 = time.perf_counter()
    for f in range(2, 42):
        sc.frame_set(f)
    out["frame_ms_without_waves"] = round((time.perf_counter() - t0) / 40 * 1000, 2)
    sea.modifiers[0].show_viewport = True
    import resource
    out["peak_memory_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    return out


if __name__ == "__main__":
    main()
