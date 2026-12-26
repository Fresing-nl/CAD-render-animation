"""Prep 0627: the terrain's Blender side measured (web machine, 4 cores, no graphics card).

    ~/venv/bin/python tasks/0627_prep/measure_blender.py build  <out dir>     # bpy module: build, dabs, save, read back
    blender -b --factory-startup --python tasks/0627_prep/measure_blender.py -- undo <out dir>   # real Blender: undo
    ~/venv/bin/python tasks/0627_prep/measure_blender.py render <out dir>     # Cycles CPU: the 8-slot mix's cost

Writes <out dir>/<part>.json (numbers) and pictures. Uses fresing_render/core/terrain.py + blender/maker_terrain.py of
the prep branch.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from fresing_render.blender import maker_terrain as M  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
PART, OUT = argv[0], argv[1]
os.makedirs(OUT, exist_ok=True)
R: dict = {}


def clock(fn, n=1):
    ts = []
    for _ in range(n):
        a = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - a)
    return float(np.median(ts))


def site(size=260.0, step=0.5):
    t = T.Terrain.new(size, size, step=step)
    t.add_stamp(T.Pad(rect=(-4.0, -3.0, 4.0, 3.0)))
    t.hills(amp=6.0, scale=70.0, keep_flat=25.0)
    rng = np.random.default_rng(7)
    for k, slot in enumerate((1, 2, 3, 5, 6, 7, 4)):     # a patch of every slot
        cx, cy = 30.0 * np.cos(k * 0.9) + 10, 30.0 * np.sin(k * 0.9)
        s = T.Stroke(lambda x, y, p, slot=slot: t.paint_dab(slot, x, y, 5.0), 5.0)
        for j in range(6):
            s.to(cx + j * 3.0, cy + rng.uniform(-2, 2))
    s = T.Stroke(lambda x, y, p: t.dab("raise", x, y, 8.0, 0.15), 8.0)
    for x in range(-60, 61, 10):
        s.to(float(x), 55.0 + 8 * np.sin(x / 15))
    return t


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)


if PART == "build":
    for size, step in ((260.0, 0.5), (512.0, 0.5), (1000.0, 1.0)):
        fresh()
        a = time.perf_counter()
        t = site(size, step)
        R[f"core site {size:g} m @ {step} m s"] = time.perf_counter() - a
        R[f"points {size:g}"] = t.points
        R[f"tiles {size:g}"] = len(t.tile_ids())
        a = time.perf_counter()
        M.build(bpy.context.scene, t)
        bpy.context.view_layer.update()
        R[f"build objects {size:g} m s"] = time.perf_counter() - a
        if size == 260.0:
            path = os.path.join(OUT, "terrain_260.blend")
            # dabs: core + dirty tiles written + one scene update (what the modal does per mouse move)
            for r in (3.0, 8.0, 25.0):
                def one(r=r):
                    t.dab("raise", 40.0, 40.0, r, 0.05)
                    M.update(t)
                    bpy.context.view_layer.update()
                R[f"dab raise r{r:g} + tiles + update ms"] = clock(one, 15) * 1e3

                def one_p(r=r):
                    t.paint_dab(2, -40.0, 30.0, r)
                    M.update(t)
                    bpy.context.view_layer.update()
                R[f"dab paint r{r:g} + tiles + update ms"] = clock(one_p, 15) * 1e3
            t.dab("raise", 32.0, 32.0, 6.0, 0.05)
            R["tiles of a dab on a 4-tile corner"] = len(t.dirty)
            M.update(t)
            ob = bpy.data.objects[M.tile_name(0, 0)]
            R["one tile write ms"] = clock(lambda: M.write_tile(ob.data, t.tile_arrays(0, 0)), 30) * 1e3
            R["tile_arrays ms"] = clock(lambda: t.tile_arrays(0, 0), 30) * 1e3
            R["map picture ms"] = clock(lambda: T.map_picture(t), 3) * 1e3
            m = T.map_picture(t)
            img = bpy.data.images.new("map", m.shape[1], m.shape[0], alpha=True)
            img.pixels.foreach_set((m.astype(np.float32) / 255.0).reshape(-1))
            img.filepath_raw = os.path.join(OUT, "map_260.png")
            img.file_format = "PNG"
            img.save()
            bpy.data.images.remove(img)
            # one mesh for all (0311's way): the whole site rewritten per dab
            V = np.concatenate([t.tile_arrays(*k)["co"] for k in t.tile_ids()[:1]])
            allco = np.stack(list(np.meshgrid(*[np.arange(t.shape[1]), np.arange(t.shape[0])])) +
                             [t.h.astype(np.float64)], -1).reshape(-1, 3).astype(np.float32)
            me = bpy.data.meshes.new("one")
            me.vertices.add(len(allco))
            R["one-mesh points"] = len(allco)
            R["one-mesh position write ms"] = clock(
                lambda: (me.attributes["position"].data.foreach_set("vector", allco.reshape(-1)), me.update()), 5) * 1e3
            bpy.data.meshes.remove(me)
            del V
            # save, size, read back
            bpy.ops.wm.save_as_mainfile(filepath=path, compress=False)
            R["blend size 260 m (uncompressed) MB"] = os.path.getsize(path) / 1e6
            bpy.ops.wm.save_as_mainfile(filepath=path.replace(".blend", "_z.blend"), compress=True)
            R["blend size 260 m (compressed) MB"] = os.path.getsize(path.replace(".blend", "_z.blend")) / 1e6
            meta, arrays = t.to_data()
            np.savez_compressed(os.path.join(OUT, "preset_260.npz"), **arrays)
            R["preset npz (base + paint, compressed) MB"] = os.path.getsize(os.path.join(OUT, "preset_260.npz")) / 1e6
            ref_base, ref_paint, ref_h = t.base.copy(), t.paint.copy(), t.h.copy()
            bpy.ops.wm.open_mainfile(filepath=path)
            a = time.perf_counter()
            u = M.read()
            R["read back from the tiles s"] = time.perf_counter() - a
            R["read back: base equal"] = bool(np.array_equal(u.base, ref_base))
            R["read back: paint equal"] = bool(np.array_equal(u.paint, ref_paint))
            R["read back: h equal"] = bool(np.array_equal(u.h, ref_h))
            # seams: normals at a shared border from the two tiles' meshes
            n = T.TILE + 1
            A = np.empty(n * n * 3, np.float32)
            B = np.empty(n * n * 3, np.float32)
            bpy.data.objects[M.tile_name(0, 0)].data.attributes["custom_normal"].data.foreach_get("vector", A)
            bpy.data.objects[M.tile_name(1, 0)].data.attributes["custom_normal"].data.foreach_get("vector", B)
            R["border normals equal in the saved meshes"] = bool(np.array_equal(A.reshape(n, n, 3)[:, -1],
                                                                                B.reshape(n, n, 3)[:, 0]))
elif PART == "undo":
    fresh()
    t = site()
    M.build(bpy.context.scene, t)
    bpy.ops.ed.undo_push(message="terrain")
    bpy.ops.ed.undo_push(message="terrain 2")
    ob = bpy.data.objects[M.tile_name(1, 1)]
    z0 = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.attributes["position"].data.foreach_get("vector", z0)
    s = T.Stroke(lambda x, y, p: t.dab("raise", x, y, 8.0, 0.3), 8.0)
    for x in (34.0, 40.0, 46.0, 52.0):
        s.to(x, 40.0)
    M.update(t)
    a = time.perf_counter()
    bpy.ops.ed.undo_push(message="Raise")
    R["undo push after a stroke s"] = time.perf_counter() - a
    a = time.perf_counter()
    bpy.ops.ed.undo()
    R["undo s"] = time.perf_counter() - a
    ob = bpy.data.objects[M.tile_name(1, 1)]
    z1 = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.attributes["position"].data.foreach_get("vector", z1)
    R["undo puts the tile back"] = bool(np.array_equal(z0, z1))
    u = M.read()
    R["after undo the core reads the old terrain"] = bool(np.allclose(u.base[(slice(None), slice(None))],
                                                                      site().base))
elif PART == "render":
    def scene_for(t, slots_used):
        fresh()
        sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = int(os.environ.get("SAMPLES", "32"))
        sc.render.resolution_x, sc.render.resolution_y = 960, 540
        sc.render.resolution_percentage = 100
        mat = M.ground_material(t, slots_used)
        M.build(sc, t, material=mat)
        world = bpy.data.worlds.new("w")
        world.use_nodes = True
        world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.65, 0.8, 1)
        world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
        sc.world = world
        sun = bpy.data.lights.new("sun", "SUN")
        sun.energy = 3.0
        so = bpy.data.objects.new("sun", sun)
        so.rotation_euler = (0.8, 0.2, 0.6)
        sc.collection.objects.link(so)
        cam = bpy.data.cameras.new("cam")
        cam.lens = 30
        co = bpy.data.objects.new("cam", cam)
        sc.collection.objects.link(co)
        sc.camera = co
        from mathutils import Vector
        eye, at = Vector((-38.0, -44.0, 16.0)), Vector((14.0, 10.0, 0.0))
        co.location = eye
        co.rotation_euler = (at - eye).to_track_quat("-Z", "Y").to_euler()
        # a stand-in machine on the pad
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 1.5))
        box = bpy.context.active_object
        box.scale = (7.0, 5.0, 3.0)
        return sc

    def render(sc, name):
        sc.render.filepath = os.path.join(OUT, name + ".png")
        a = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        return time.perf_counter() - a

    t = site()
    R["8 slots, painted site s"] = render(scene_for(t, 8), "render_8slots")
    flat = site()
    flat.paint[:] = 0
    flat.paint[0] = 1
    flat.stamps.clear()
    flat._refresh(flat._all())
    R["8 slots in the tree, all grass s"] = render(scene_for(flat, 8), "render_8slots_grass")
    R["1 slot only (grass), no mix s"] = render(scene_for(flat, 1), "render_1slot")
    R["samples"] = int(os.environ.get("SAMPLES", "32"))
    R["size"] = "960 x 540, Cycles CPU, 4 cores"

with open(os.path.join(OUT, PART + ".json"), "w") as f:
    json.dump(R, f, indent=1)
print(json.dumps(R, indent=1))
