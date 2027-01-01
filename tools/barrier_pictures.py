"""Pictures of the kinds of fences, walls and hedges (task 1015f): plain Blender as a Python module, no app.

    ~/venv/bin/python tools/barrier_pictures.py <out> [--only wood,brick] [--what eye,close,grey] [--px 960] [--samples 48]
    ~/venv/bin/python tools/barrier_pictures.py <out> --what street

``eye``: new on the left and neglected on the right with a gate, from 1.6 m, drawn at Normal (what the app draws); ``far``: the
same drawn Far; ``close``: 1 m away, drawn at Close-up, new beside neglected; ``grey``: ``eye`` in one grey; ``street``: six neighbours side by side."""

from __future__ import annotations

import argparse
import math
import sys
import time
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bpy  # noqa: E402

warnings.simplefilter("ignore", DeprecationWarning)

from fresing_render.blender import barrier_looks as BL  # noqa: E402,F401
from fresing_render.blender import maker_extras as MX  # noqa: E402
from fresing_render.core import barrier_kinds as BK  # noqa: E402
from fresing_render.core import extra_pieces as X  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402

GROUND = "picture ground"


def scene(px, py, samples, sun=(48, 215)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.use_adaptive_sampling = samples, True, True
    s.cycles.max_bounces, s.cycles.transparent_max_bounces = 6, 24
    s.render.resolution_x, s.render.resolution_y = px, py
    s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - Medium High Contrast"
    s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 90
    w = s.world = bpy.data.worlds.new("sky")
    w.use_nodes = True
    n = w.node_tree.nodes.new("ShaderNodeTexSky")
    n.sun_elevation, n.sun_rotation = math.radians(sun[0]), math.radians(sun[1])
    n.sun_disc = False
    w.node_tree.links.new(n.outputs[0], w.node_tree.nodes["Background"].inputs[0])
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.16
    la = bpy.data.lights.new("sun", "SUN")
    la.energy, la.angle, la.color = 4.2, math.radians(0.6), (1.0, 0.94, 0.85)
    ob = bpy.data.objects.new("sun", la)
    ob.rotation_euler = (math.radians(90 - sun[0]), 0, math.radians(sun[1] - 180))
    s.collection.objects.link(ob)
    return s


def camera(s, at, to, lens=35):
    from mathutils import Vector
    c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    c.data.lens = lens
    c.data.clip_start = 0.02
    c.location = at
    c.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(c)
    s.camera = c


def ground(s, t, box, grass=9000, bare=None):
    """The terrain as a mesh with short grass on it. ``bare(X, Y)`` True = no grass (a path)."""
    x0, y0, x1, y1 = box
    xs, ys = np.arange(x0, x1 + 0.1, 0.25), np.arange(y0, y1 + 0.1, 0.25)
    X_, Y_ = np.meshgrid(xs, ys)
    P = np.column_stack([X_.ravel(), Y_.ravel(), t.height(X_.ravel(), Y_.ravel())])
    n, m = len(xs), len(ys)
    i = (np.arange(n - 1)[None] + n * np.arange(m - 1)[:, None]).ravel()
    me = bpy.data.meshes.new(GROUND)
    me.from_pydata(P.tolist(), [], np.column_stack([i, i + 1, i + n + 1, i + n]).tolist())
    ob = bpy.data.objects.new(GROUND, me)
    s.collection.objects.link(ob)
    ma = bpy.data.materials.new(GROUND)
    ma.use_nodes = True
    N, L = ma.node_tree.nodes, ma.node_tree.links
    no = N.new("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 5.0, 8.0
    g = N.new("ShaderNodeNewGeometry")
    L.new(g.outputs["Position"], no.inputs["Vector"])
    r = N.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (0.030, 0.045, 0.012, 1), (0.105, 0.135, 0.040, 1)
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.3, 0.7
    L.new(no.outputs[0], r.inputs[0])
    b = N["Principled BSDF"]
    L.new(r.outputs[0], b.inputs[0])
    b.inputs["Roughness"].default_value = 0.95
    me.materials.append(ma)
    bpy.ops.mesh.primitive_plane_add(size=1500, location=(0, 0, -0.05))
    bpy.context.object.data.materials.append(ma)
    rng = np.random.default_rng(3)
    k = int(grass * (x1 - x0) * (y1 - y0) / 10)
    q = np.column_stack([rng.uniform(x0, x1, k), rng.uniform(y0, y1, k)])
    if bare is not None:
        q = q[~bare(q[:, 0], q[:, 1])]
    k = len(q)
    z = t.height(q[:, 0], q[:, 1])
    a, h = rng.uniform(0, 2 * np.pi, k), rng.uniform(0.02, 0.06, k)
    d = np.column_stack([np.cos(a), np.sin(a), np.zeros(k)])
    lean = np.column_stack([rng.normal(0, 0.35, k), rng.normal(0, 0.35, k), np.ones(k)]) * h[:, None]
    base = np.column_stack([q, z])
    V = np.stack([base - 0.0022 * d, base + 0.0022 * d, base + lean], 1).reshape(-1, 3)
    me = bpy.data.meshes.new("grass")
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(len(V))
    me.loops.foreach_set("vertex_index", np.arange(len(V)))
    me.polygons.add(k)
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * k, 3))
    me.update()
    s.collection.objects.link(bpy.data.objects.new("grass", me))
    ma = bpy.data.materials.new("grass")
    ma.use_nodes = True
    ma.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.085, 0.135, 0.030, 1)
    me.materials.append(ma)


def put(s, t, st, level, grey=False):
    sh = X.shape(t, st, level)
    MX.looks([sh])
    ob = MX.new_object(s.collection, t, st, sh)
    if grey:
        ma = bpy.data.materials.get("one grey") or bpy.data.materials.new("one grey")
        ma.use_nodes = True
        ma.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.45, 0.45, 0.45, 1)
        for k, m in enumerate(ob.data.materials):
            if not m.name.startswith("FR bw_net") and "net_" not in m.name:
                ob.data.materials[k] = ma
    return ob


def land():
    t = T.Terrain.new(80, 80, 0.5)
    t.refresh_all()
    return t


def one(kind, what, out, a):
    k = BK.kinds()[kind]
    level = {"far": BK.FAR, "close": BK.CLOSE}.get(what, BK.NORMAL)
    px, py = (a.px, a.px // 2) if what != "close" else (a.px // 2, a.px // 2)
    season = a.season
    shots = (0, 1) if what == "close" else (None,)
    for old in shots:
        s = scene(px, py, a.samples)
        t = land()
        for side, age in ((-1, 0.0), (1, 1.0)):
            if old is not None and old != (side > 0):
                continue
            if what == "close":
                pts = ((-3.0, 0.0), (3.0, 0.0))
                gates = ()
            else:                      # a corner towards the back at the outer end, a gate in the middle of each half
                pts = ((-5.5, 5.0), (-4.8, 0.0), (-0.35, 0.0)) if side < 0 else ((0.35, 0.0), (4.8, 0.0), (5.5, 5.0))
                gates = ((5.049 + 2.9, 1.1, "swing", 0.0),) if side < 0 else ((1.55, 1.1, "swing", 0.35),)
            if k.ground:
                gates = ()
            t.add_stamp(X.Barrier(points=pts, style=kind, height=k.high, age=age, gates=gates, season=season, number=3 + side, id=f"b{side}"))
        for st in list(X.pieces(t)):
            put(s, t, st, level, what == "grey")
        h = k.high
        if what == "close":
            y = -1.15
            camera(s, (-0.35, y, min(h * 0.8, 1.25) + (0.35 if h < 0.7 else 0.0)), (0.12, 0.0, h * 0.55), 28)
            ground(s, t, (-3, -1.6, 3, 3), 26000)
        else:
            camera(s, (0.0, -7.4 - 1.5 * max(0.0, h - 1.9), 1.6), (0.0, 0.0, min(1.35, 0.35 + 0.5 * h)), 24)
            ground(s, t, (-12, -7.5, 12, 20))
        _shoot(s, out / f"{kind}-{what}{'' if old is None else '-old' if old else '-new'}.jpg")


def _shoot(s, path):
    s.render.filepath = str(path)
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"{path.name}  {time.perf_counter() - t0:.1f} s", flush=True)


STREET = (("beech", 0.05, 1.3), ("picket", 0.45, 1.0), ("brick", 0.65, 1.5), ("iron_low_wall", 0.25, 1.5), ("wood", 0.9, 1.7), ("rendered", 0.55, 1.6))
SIDES = ("wood", "weld_mesh", "hedge", "boards_lying", "ivy", "chain_link", "conifer")


def street(out, a):
    """Six neighbours, 5 m each, along a pavement; plain houses behind them."""
    s = scene(a.px, a.px // 2, a.samples, sun=(40, 235))
    t = land()
    for n, (k, age, h) in enumerate(STREET):
        x = -15 + 5 * n
        t.add_stamp(X.Barrier(points=((x + 0.45, 0), (x + 4.75, 0)), style=k, height=h, age=age, gates=((3.1, 1.0, "swing", 0.5 * (n % 2)),), number=n, id=f"f{n}"))
    for n, k in enumerate(SIDES):
        t.add_stamp(X.Barrier(points=((-14.8 + 5 * n, 0.6), (-14.8 + 5 * n, 14)), style=k, height=min(1.8, BK.kinds()[k].high), age=0.2 + 0.1 * n, number=n, id=f"s{n}"))
    for st in list(X.pieces(t)):
        put(s, t, st, BK.NORMAL)
    ground(s, t, (-20, -0.4, 22, 16), 2500)
    for name, c, y, wide, z in (("slabs", (0.30, 0.29, 0.27), -1.6, 2.4, 0.02), ("asphalt", (0.055, 0.055, 0.058), -6.0, 6.4, -0.02)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, y, z - 0.05), scale=(90, wide, 0.1))
        plain(name, c)
    for n in range(6):
        x, c = -12.5 + 5 * n, ((0.42, 0.40, 0.36), (0.30, 0.15, 0.10), (0.50, 0.46, 0.38), (0.36, 0.36, 0.35), (0.33, 0.18, 0.12), (0.52, 0.50, 0.46))[n]
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 11, 2.7), scale=(4.98, 8, 5.4))
        plain(f"house {n}", c)
        v = [(-2.5, -4.4, 5.3), (2.5, -4.4, 5.3), (2.5, 4.4, 5.3), (-2.5, 4.4, 5.3), (-2.5, 0, 8.4), (2.5, 0, 8.4)]
        me = bpy.data.meshes.new("roof")
        me.from_pydata(v, [], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (0, 3, 2, 1)])
        ob = bpy.data.objects.new("roof", me)
        ob.location = (x, 11, 0)
        s.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        plain(f"roof {n}", (0.09, 0.06, 0.05) if n % 2 else (0.07, 0.07, 0.075))
        for wx in (-1.4, 0.2, 1.5):
            for wz in (1.5, 4.0):
                bpy.ops.mesh.primitive_cube_add(size=1, location=(x + wx, 7.0, wz), scale=(0.85, 0.06, 1.3))
                plain("glass", (0.02, 0.025, 0.03), 0.1)
    camera(s, (-7.5, -14.0, 1.65), (-1.6, 0.0, 2.3), 21)
    _shoot(s, out / "street.jpg")


def slope(out, a):
    """A bank of 1 in 10: some follow it, some step down it."""
    s = scene(a.px, a.px // 2, a.samples)
    t = land()
    y, x = np.mgrid[0:t.h.shape[0], 0:t.h.shape[1]]
    t.base += (0.1 * t.step * (x - t.h.shape[1] / 2)).astype(t.base.dtype)
    t.refresh_all()
    for n, k in enumerate(("ranch", "woven", "brick", "hedge")):
        t.add_stamp(X.Barrier(points=((-7.0 + 0.6 * n, 2.6 * n), (9.0, 2.6 * n)), style=k, height=min(1.5 + 0.1 * n, BK.kinds()[k].high), age=0.3, number=n, id=f"h{n}"))
    for st in list(X.pieces(t)):
        put(s, t, st, BK.NORMAL)
    ground(s, t, (-32, -9, 32, 30), 900)
    bpy.data.objects.remove(next(o for o in s.collection.objects if o.name.startswith("Plane")))
    camera(s, (-1.0, -11.5, 2.2), (0.6, 0.0, 1.5), 26)
    _shoot(s, out / "slope.jpg")


def plain(name, colour, rough=0.85):
    ma = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    ma.use_nodes = True
    b = ma.node_tree.nodes["Principled BSDF"]
    b.inputs[0].default_value, b.inputs["Roughness"].default_value = (*colour, 1), rough
    bpy.context.object.data.materials.append(ma)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("--only", default="")
    p.add_argument("--what", default="eye")
    p.add_argument("--px", type=int, default=960)
    p.add_argument("--samples", type=int, default=48)
    p.add_argument("--season", default="summer")
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for what in a.what.split(","):
        if what in ("street", "slope"):
            {"street": street, "slope": slope}[what](out, a)
            continue
        for kind in (a.only.split(",") if a.only else BK.kinds()):
            one(kind, what, out, a)


if __name__ == "__main__":
    main()
