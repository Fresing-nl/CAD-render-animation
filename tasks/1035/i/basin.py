"""The waters of task 1035i over one and the same bed: three basins side by side, 0.5, 2 and 6 m deep, with a white disc and
stones on the bed and a post banded every half metre. ``basin.py <out folder> KIND [KIND …] [--engine E] [--size 960x540]
[--samples 64] [--on duckweed=0.7] [--clear 1.2] [--grey] [--old]``; prints the seconds of each picture."""
import argparse
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
import fresing_render  # noqa: E402
from fresing_render.core import sea as S  # noqa: E402
from fresing_render.core import water as W  # noqa: E402
from fresing_render.core import water_kinds as K  # noqa: E402

DEPTHS, WIDE, LONG, WALL = (0.5, 2.0, 6.0), 3.4, 15.0, 0.3


def mat(name, colour, rough=0.85, noise=None, bump=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (*colour, 1), rough
    if noise:
        g = nt.nodes.new("ShaderNodeNewGeometry")
        t = nt.nodes.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = noise, 6
        r = nt.nodes.new("ShaderNodeMix")
        r.data_type = "RGBA"
        r.inputs[6].default_value = (*[c * 0.62 for c in colour], 1)
        r.inputs[7].default_value = (*[min(c * 1.35, 1) for c in colour], 1)
        nt.links.new(g.outputs["Position"], t.inputs["Vector"])
        nt.links.new(t.outputs[0], r.inputs[0])
        nt.links.new(r.outputs[2], p.inputs["Base Color"])
        if bump:
            b = nt.nodes.new("ShaderNodeBump")
            b.inputs["Distance"].default_value = bump
            nt.links.new(t.outputs[0], b.inputs["Height"])
            nt.links.new(b.outputs[0], p.inputs["Normal"])
    return m


def mesh(name, V, F, m, at=(0, 0, 0), smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in V], [], F)
    if m:
        me.materials.append(m)
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    ob.location = at
    bpy.context.scene.collection.objects.link(ob)
    return ob


def box(name, x0, y0, z0, x1, y1, z1, m):
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    return mesh(name, V, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], m)


def stones(m):
    import bmesh
    out = []
    r = np.random.default_rng(3)
    for k in range(7):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        s = r.uniform(0.6, 1.2, 3) * (1, 1, 0.55)
        w = r.normal(size=(5, 3)) * 1.7
        ph = r.uniform(0, 6.28, 5)
        for v in bm.verts:
            c = np.array(v.co)
            v.co = tuple(c * s * (1 + 0.075 * sum(math.sin(float(w[i] @ c) + ph[i]) for i in range(5))))
        me = bpy.data.meshes.new(f"stone {k}")
        bm.to_mesh(me)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.materials.append(m)
        out.append(me)
    return out


def text(s, at, size, m, rot=(0, 0, 0)):
    c = bpy.data.curves.new(s, "FONT")
    c.body, c.size, c.align_x, c.extrude = s, size, "CENTER", 0.002
    c.materials.append(m)
    o = bpy.data.objects.new(s, c)
    o.location, o.rotation_euler = at, rot
    bpy.context.scene.collection.objects.link(o)


def tiles():
    m = bpy.data.materials.get("tiles")
    if m is None:
        m = mat("tiles", (0.45, 0.62, 0.66), 0.35)
        nt = m.node_tree
        at, br = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeTexBrick")
        br.offset, br.inputs["Scale"].default_value = 0.0, 1.0
        br.inputs["Brick Width"].default_value = br.inputs["Row Height"].default_value = 0.30
        br.inputs["Mortar Size"].default_value = 0.012
        br.inputs["Color1"].default_value, br.inputs["Color2"].default_value = (0.42, 0.60, 0.65, 1), (0.50, 0.66, 0.70, 1)
        br.inputs["Mortar"].default_value = (0.16, 0.30, 0.34, 1)
        nt.links.new(at.outputs["Position"], br.inputs["Vector"])
        nt.links.new(br.outputs["Color"], next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled").inputs["Base Color"])
    return m


def stage():
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sand = mat("sand", (0.46, 0.41, 0.31), 0.9, 2.2, 0.02)
    wall = mat("wall", (0.33, 0.32, 0.30), 0.8, 3.0, 0.01)
    walk = mat("walk", (0.42, 0.41, 0.38), 0.8, 5.0, 0.004)
    white, black, red = mat("white", (0.8, 0.8, 0.78)), mat("black", (0.02, 0.02, 0.02)), mat("red", (0.55, 0.03, 0.02))
    rock = [mat(f"rock{i}", c, 0.7, 9.0) for i, c in enumerate(((0.20, 0.19, 0.17), (0.11, 0.105, 0.10), (0.28, 0.22, 0.16)))]
    shapes = stones(rock[0])
    r = np.random.default_rng(11)
    total = 3 * WIDE + 2 * WALL
    for i, d in enumerate(DEPTHS):
        x0 = -total / 2 + i * (WIDE + WALL)
        x1 = x0 + WIDE * (3 if i == 2 else 1)                      # the deep one is wide, so that its bed is seen and not its wall
        n = 24
        xs, ys = np.linspace(x0, x1, n), np.linspace(0, LONG, 4 * n)
        V = [(x, y, -d + 0.05 * math.sin(3.1 * x + 1.3 * math.sin(2 * y)) * math.sin(1.9 * y)) for y in ys for x in xs]
        F = [(j * n + k, j * n + k + 1, (j + 1) * n + k + 1, (j + 1) * n + k) for j in range(4 * n - 1) for k in range(n - 1)]
        mesh("bed", V, F, sand, smooth=True)
        for k in range(150 if i < 2 else 420):
            ob = bpy.data.objects.new("stone", shapes[int(r.integers(7))])
            s = float(np.exp(r.normal(-2.75, 0.55)))
            ob.scale = (s, s, s)
            ob.location = (r.uniform(x0, x1), r.uniform(0, LONG), -d + 0.2 * s)
            ob.rotation_euler = (0, 0, r.uniform(0, 6.28))
            sc.collection.objects.link(ob)
            ob.material_slots[0].link = "OBJECT"
            ob.material_slots[0].material = rock[int(r.integers(3))]
        box("wall", x1, -0.1, -6.4, x1 + WALL, LONG, 0.12, wall)
        # the disc (30 cm, black and white quarters x 2 so that it shows in the picture) and the post
        cx, cy = x0 + 0.42 * WIDE, 3.1
        for q in range(4):
            a = [q * math.pi / 2 + t * math.pi / 16 for t in range(9)]
            mesh("disc", [(cx, cy, -d + 0.09)] + [(cx + 0.30 * math.cos(t), cy + 0.30 * math.sin(t), -d + 0.09) for t in a],
                 [(0, t + 1, t + 2) for t in range(8)], white if q % 2 == 0 else black)
        px, py = x0 + 0.80 * WIDE, 4.6
        z = 0.5
        while z > -d - 0.01:
            b = [(px + 0.055 * math.cos(t * math.pi / 8), py + 0.055 * math.sin(t * math.pi / 8)) for t in range(16)]
            lo = max(z - 0.5, -d)
            mesh("post", [(*q, z) for q in b] + [(*q, lo) for q in b],
                 [(t, (t + 16), (t + 1) % 16 + 16, (t + 1) % 16) for t in range(16)] + [tuple(range(16))],
                 white if round(z * 2) % 2 else red)
            z -= 0.5
        text(f"{d:g} m", (x0 + WIDE / 2, -0.55, 0.13), 0.42, black)
    box("wall", -total / 2 - WALL, -0.1, -6.4, -total / 2, LONG, 0.12, wall)
    box("front", -12, -6, -6.4, 12, 0, 0.12, walk)
    box("back", -12, LONG, -6.4, 12, LONG + 30, 0.12, walk)
    box("under", -total / 2, 0, -6.6, total / 2 + 2 * WIDE, LONG, -6.5, sand)
    for s in (-1, 1):
        box("side", *sorted((s * (total / 2 + WALL + (2 * WIDE if s > 0 else 0)), s * 30))[:1], -6, -6.4, sorted((s * (total / 2 + WALL + (2 * WIDE if s > 0 else 0)), s * 30))[1], LONG + 30, 0.10, walk)
    hs, tp, g = S.wind_sea(1.0, 40.0)
    spec = S.Spec(hs=hs, tp=tp, gamma=g, toward=25.0, depth=0.0, colours=W.FRESH, foam=0.0, wind_bft=1.4)
    for ob in sc.collection.objects:                               # the walls throw no shadow: the bed at 6 m gets the sun a lake's bed gets
        if ob.name.split(".")[0] in ("wall", "front", "back", "side"):
            ob.visible_shadow = False
    # one mesh, its depth per basin
    V, F, D = [], [], []
    for i, d in enumerate(DEPTHS):
        x0 = -total / 2 + i * (WIDE + WALL)
        k = len(V)
        xe, m = x0 + WIDE * (3 if i == 2 else 1), WALL / 2           # (it goes on under the walls: the sun comes through them)
        V += [(x0 - m, -5, 0), (xe + m, -5, 0), (xe + m, LONG + 9, 0), (x0 - m, LONG + 9, 0)]
        F.append((k, k + 1, k + 2, k + 3))
        D += [d] * 4
    w = mesh("water", V, F, None)
    a = w.data.attributes.new("fr_depth", "FLOAT", "POINT")
    a.data.foreach_set("value", np.array(D, np.float32))
    sky(sc)
    cam = bpy.data.cameras.new("cam")
    c = bpy.data.objects.new("cam", cam)
    c.location, c.rotation_euler, cam.lens = (0, -2.6, 3.1), (math.radians(58), 0, 0), 24
    sc.collection.objects.link(c)
    sc.camera = c
    return sc, w, spec


def sky(sc, high=46.0, strong=0.11, turn=160.0, sun=3.6):
    wd = bpy.data.worlds.new("sky")
    sc.world = wd
    wd.use_nodes = True
    s = wd.node_tree.nodes.new("ShaderNodeTexSky")
    s.sun_disc = False
    s.sun_elevation = math.radians(high)
    bg = wd.node_tree.nodes["Background"]
    wd.node_tree.links.new(s.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strong
    li = bpy.data.lights.new("sun", "SUN")
    li.energy, li.angle, li.color = sun, 0.0093, (1.0, 0.95, 0.88)
    o = bpy.data.objects.new("sun", li)
    o.rotation_euler = (math.radians(90 - high), 0, math.radians(turn))
    sc.collection.objects.link(o)


def engine(sc, a):
    x, y = (int(v) for v in a.size.split("x"))
    r = sc.render
    sc.view_settings.exposure = 0.0
    r.resolution_x, r.resolution_y, r.engine = x, y, ("CYCLES" if a.engine == "C" else "BLENDER_EEVEE")
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = a.samples, True, "CPU"
    if a.engine != "C":
        sc.eevee.taa_render_samples = a.samples
    sc.view_settings.view_transform = "AgX"
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 90


def main():
    q = argparse.ArgumentParser()
    q.add_argument("out")
    q.add_argument("kinds", nargs="+")
    q.add_argument("--engine", default="C")
    q.add_argument("--size", default="960x540")
    q.add_argument("--samples", type=int, default=64)
    q.add_argument("--on", default="")
    q.add_argument("--clear", type=float, default=0.0)
    q.add_argument("--grey", action="store_true")
    q.add_argument("--tag", default="")
    a = q.parse_args()
    fresing_render.register()
    from fresing_render.blender import maker_water as MW
    from fresing_render.blender import surroundings as SU
    from fresing_render.blender import water_look as L
    sc, w, spec = stage()
    engine(sc, a)
    for kind in a.kinds:
        m = SU._water_material(sc, "WIND", False, True, (1.4, 25.0), own=S.sines(spec, 16), spec_key="page", spec=spec).copy()
        if kind == "OLD":
            MW._depth_layer(m)
        else:
            on = K.Cover(**{k: float(v) for k, v in (s.split("=") for s in a.on.split(",") if s)}) if a.on else None
            L.dress(m, K.pick(kind, a.clear, on))
        w.data.materials.clear()
        w.data.materials.append(m)
        for ob in bpy.data.objects:                                # a pool has its own tiles; everything else the same sand
            if ob.name.split(".")[0] == "stone":
                ob.hide_render = kind == "POOL"
            if ob.name.split(".")[0] in ("bed", "wall"):
                ob.material_slots[0].link = "OBJECT"
                ob.material_slots[0].material = tiles() if kind == "POOL" else ob.data.materials[0]
        if a.grey:
            g = mat("grey", (0.4, 0.4, 0.4))
            bpy.context.view_layer.material_override = g
        sc.render.filepath = os.path.join(a.out, f"{kind.lower()}{a.tag}.jpg")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print("TIME", kind, a.engine, round(time.time() - t, 2), len(m.node_tree.nodes), flush=True)


if __name__ == "__main__":
    main()
