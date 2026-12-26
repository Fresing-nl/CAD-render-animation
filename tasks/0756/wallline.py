"""Study 0756 part B.7: the line where a wall meets the ground – close-ups of four ways and what each costs a picture.

    PYTHONPATH=. ~/venv/bin/python tasks/0756/wallline.py <out dir> [--samples 32]

gravel  = today (0630a: a 0.6 m gravel strip painted by the building's stamp, slot 1)
paving  = concrete slabs along the wall (the strip painted with slot 4)
grass   = the grass runs up to the plinth (no strip)
splash  = grass, a narrow (0.3 m) strip of mud and a band of splash dirt on the wall's lowest 40 cm (one extra
          see-through mesh round the building with a height fade – no change to the wall's own material)
Writes wall_<way>.png and wallline.json (render seconds, triangles added).
"""

import json
import os
import sys
import time

import bpy
import numpy as np

import fresing_render
from fresing_render.core import workshop as W
from fresing_render.core import workshop_site as S

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
SAMPLES = int(sys.argv[sys.argv.index("--samples") + 1]) if "--samples" in sys.argv else 32
fresing_render.register()
from fresing_render.blender import maker_terrain as MT, maker_workshop as MW, workspaces  # noqa: E402

MT.register()
WAYS = {"gravel": (1, S.GRAVEL), "paving": (4, 0.8), "grass": (-1, 0.0), "splash": (6, 0.3),
        "gravel_strip": (-1, 0.0), "paving_strip": (-1, 0.0)}      # *_strip: the proposed own mesh, crisp edge
WAY = [None]


def site_after(scene, ws, names):
    t = MT.current(scene)
    if t is not None and ws is not None:
        S.sync(t, ws)
        slot, width = WAYS[WAY[0]]
        for st in t.stamps:
            if st.KIND == "building":
                t.move_stamp(st.id, slot=slot, strip=0.06 + width)
        MT.update(scene)


MW.AFTER.append(site_after)


def splash_band(sc, b, height=0.4):
    """A see-through band round the outer faces: dark at the ground, gone at ``height`` (UV v = height share)."""
    verts, faces, uvs = [], [], []
    for poly in b.polys:
        k = len(poly)
        for i in range(k):
            (ax, ay), (bx, by) = poly[i], poly[(i + 1) % k]
            L = float(np.hypot(bx - ax, by - ay))
            nx, ny = (by - ay) / L * (b.wall_half + 0.012), -(bx - ax) / L * (b.wall_half + 0.012)
            n = len(verts)
            z0 = b.level - 0.05
            verts += [(ax + nx, ay + ny, z0), (bx + nx, by + ny, z0), (bx + nx, by + ny, z0 + height),
                      (ax + nx, ay + ny, z0 + height)]
            faces.append((n, n + 1, n + 2, n + 3))
            uvs += [(0, 0), (L, 0), (L, 1), (0, 1)]
    me = bpy.data.meshes.new("splash")
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for li, loop in enumerate(me.loops):
        uv.data[li].uv = uvs[loop.vertex_index]
    mat = bpy.data.materials.new("splash")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.13, 0.09, 0.05, 1)
    bsdf.inputs["Roughness"].default_value = 0.95
    tc = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 28.0
    noise.inputs["Detail"].default_value = 4.0
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.92, 0.92, 0.92, 1)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    mix = nodes.new("ShaderNodeMath")
    mix.operation = "MULTIPLY"
    links.new(tc.outputs["UV"], sep.inputs[0])
    links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    links.new(tc.outputs["UV"], noise.inputs["Vector"])
    links.new(ramp.outputs["Color"], mix.inputs[0])
    links.new(noise.outputs["Fac"], mix.inputs[1])
    links.new(mix.outputs[0], bsdf.inputs["Alpha"])
    me.materials.append(mat)
    ob = bpy.data.objects.new("FR splash", me)
    sc.collection.objects.link(ob)
    return len(faces) * 2


def strip_mesh(sc, t, b, width, kind):
    """The strip as a mesh: a band ``width`` wide round the outer faces, 2 cm over the ground as drawn, mitred at the
    corners; gravel gets a 4 cm edge board on its outer side."""
    import math
    rings = []
    for poly in b.polys:
        k = len(poly)
        inner, outer = [], []
        for i in range(k):
            p0, p1, p2 = np.array(poly[i - 1]), np.array(poly[i]), np.array(poly[(i + 1) % k])
            d0 = (p1 - p0) / np.linalg.norm(p1 - p0)
            d1 = (p2 - p1) / np.linalg.norm(p2 - p1)
            n0 = np.array([d0[1], -d0[0]])
            n1 = np.array([d1[1], -d1[0]])
            m = n0 + n1
            m = m / np.dot(m, n1)                       # mitre: one unit out from both faces
            inner.append(p1 + m * b.wall_half)
            outer.append(p1 + m * (b.wall_half + width))
        rings.append((inner, outer))
    verts, faces = [], []
    for inner, outer in rings:
        k = len(inner)
        for i in range(k):
            # each side cut into 0.5 m pieces so the strip follows the ground
            a0, a1 = inner[i], inner[(i + 1) % k]
            c0, c1 = outer[i], outer[(i + 1) % k]
            L = float(np.linalg.norm(a1 - a0))
            n = max(1, int(math.ceil(L / 0.5)))
            base = len(verts)
            for j in range(n + 1):
                s = j / n
                pa = a0 + (a1 - a0) * s
                pc = c0 + (c1 - c0) * s
                for p in (pa, pc):
                    verts.append((p[0], p[1], float(t.height(p[0], p[1])) + 0.02))
            for j in range(n):
                q = base + 2 * j
                faces.append((q, q + 2, q + 3, q + 1))
            if kind == "gravel":                        # the edge board: a 4 cm face down the outer edge
                bb = len(verts)
                for j in range(n + 1):
                    p = c0 + (c1 - c0) * (j / n)
                    z = float(t.height(p[0], p[1]))
                    verts += [(p[0], p[1], z + 0.04), (p[0], p[1], z - 0.03)]
                for j in range(n):
                    q = bb + 2 * j
                    faces.append((q, q + 2, q + 3, q + 1))
    me = bpy.data.meshes.new("strip")
    me.from_pydata(verts, [], faces)
    mat = bpy.data.materials.new("strip")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexNoise" if kind == "gravel" else "ShaderNodeTexBrick")
    if kind == "gravel":
        tex.inputs["Scale"].default_value = 90.0
        tex.inputs["Detail"].default_value = 6.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (0.30, 0.29, 0.27, 1)
        ramp.color_ramp.elements[1].color = (0.62, 0.60, 0.56, 1)
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.9
    else:
        tex.inputs["Scale"].default_value = 3.3
        tex.inputs["Color1"].default_value = (0.50, 0.49, 0.46, 1)
        tex.inputs["Color2"].default_value = (0.56, 0.55, 0.52, 1)
        tex.inputs["Mortar"].default_value = (0.25, 0.25, 0.24, 1)
        tex.inputs["Mortar Size"].default_value = 0.008
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.8
    me.materials.append(mat)
    ob = bpy.data.objects.new("FR strip", me)
    sc.collection.objects.link(ob)
    return len(faces) * 2


def view(sc, b):
    from mathutils import Vector
    x0 = min(p[0] for p in b.polys[0])
    y0 = min(p[1] for p in b.polys[0])
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.lens = 35
    eye = Vector((x0 - 2.2, y0 - 3.4, b.level + 1.3))
    cam.location = eye
    cam.rotation_euler = (Vector((x0 + 1.2, y0 + 0.2, b.level + 0.2)) - eye).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (0.85, 0, -0.6)
    sc.collection.objects.link(sun)
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.85, 1)
    sc.world = world
    sc.render.engine = "CYCLES"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.seed = 1
    sc.render.resolution_x, sc.render.resolution_y = 560, 340


N = {"machine": "web machine, 4 cores, Cycles CPU", "samples": SAMPLES, "size": "560 x 340"}
for way in WAYS:
    WAY[0] = way
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MT.forget()
    t = MT.make(sc, 40, 40, 0.25, centre=(0.0, 0.0))
    if t.stamp("pad") is not None:
        t.remove_stamp("pad")
    t.hills(amp=0.15, scale=6.0, seed=3)
    ws = W.rectangle(10, 8, 3.0, "pitched", 30, name="House")
    S.move_building(ws, S.buildings(ws)[0], -5, -4)
    b = S.buildings(ws)[0]
    S.set_level(ws, b, S.fit_level(t, b).level)
    b = S.buildings(ws)[0]
    sc.fresing.maker.detail = "FULL"
    MW.new_from(sc, ws)
    tris = splash_band(sc, b) if way == "splash" else 0
    if way.endswith("_strip"):
        tris = strip_mesh(sc, MT.current(sc), b, S.GRAVEL if way == "gravel_strip" else 0.8, way.split("_")[0])
    view(sc, b)
    sc.render.filepath = os.path.join(out, f"wall_{way}.png")
    best = None
    for _ in range(2):                          # the best of two: the first pays for loading the scene
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        dt = time.perf_counter() - t0
        best = dt if best is None else min(best, dt)
    N[way] = {"render_s": round(best, 2), "triangles_added": tris}
with open(os.path.join(out, "wallline.json"), "w") as f:
    json.dump(N, f, indent=1)
print(json.dumps(N))
