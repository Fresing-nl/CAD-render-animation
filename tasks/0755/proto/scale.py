"""Study 0755 prototype: thousands of buildings – build time, memory, project size, a render, and (``--view``) the 3D
view's redraw in the real Blender. One way and one size per process, so the memory peak is that run's own.

    ~/venv/bin/python scale.py 1000 tiles_mixed            # one run, prints one JSON line
    ~/venv/bin/python scale.py all                          # every size x way, each in its own process
    <blender> -b --python scale.py -- view <file.blend>     # (under xvfb, not -b) the 3D view's redraw

Ways:
  objects_full   one object per building, full detail (what "every building editable" costs if all are drawn full)
  objects_light  one object per building, light detail
  tiles_light    merged per 100 m tile, light detail
  tiles_block    merged per 100 m tile, block only
  tiles_mixed    by distance from the camera: full < 60 m, light < 400 m, block beyond; merged per tile and level
  instances      a pool of variants per kind (full), every building a linked copy (shared mesh) of one of them
"""

from __future__ import annotations

import json
import math
import os
import resource
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SIZES = (100, 1000, 10000)
WAYS = ("objects_full", "objects_light", "tiles_light", "tiles_block", "tiles_mixed", "instances")
MIX = {"row": 5, "semi": 3, "detached": 2, "flats": 1, "shop": 1, "office": 0.5}
TILE = 100.0
SCRATCH = os.environ.get("FR_SCALE_DIR", "/tmp/fr0755_scale")


def rss_mb():
    with open("/proc/self/status") as f:
        for ln in f:
            if ln.startswith("VmRSS"):
                return int(ln.split()[1]) / 1024
    return 0.0


def peak_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def district(n, seed=7):
    """n buildings along parallel roads 600 m long, 46 m apart, both sides."""
    import gen
    out = []
    j = 0
    while len(out) < n:
        y = j * 46.0
        road = [(0.0, y), (600.0, y)]
        out += gen.street(road, 1, "nl", MIX, seed=seed * 1000 + j)
        out += gen.street(road[::-1], 1, "nl", MIX, seed=seed * 1000 + j + 500)
        j += 1
    return out[:n], j


def merge(parts):
    import mesh as MS
    q = MS.Part("merged", "tile")
    for p in parts:
        q.V += p.V
        q.UV += p.UV
        q.N += p.N
        q.K += p.K
        q.M += p.M
        q.tags += p.tags
    return q


def run(n, way, render=True):
    import mesh as MS
    import bl_build as BB
    import bpy
    import gen
    BB.reset()
    base = rss_mb()
    t0 = time.perf_counter()
    ds, roads = district(n)
    t_gen = time.perf_counter() - t0
    xs = [d["at"][0] for d in ds]
    ys = [d["at"][1] for d in ds]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    eye = (300.0, 21.0, 1.7)            # a person in the second street
    tris = 0
    objects = 0
    meshes = 0
    t0 = time.perf_counter()
    t_py = 0.0
    if way in ("objects_full", "objects_light"):
        lv = way.split("_")[1]
        for k, d in enumerate(ds):
            a = time.perf_counter()
            p = MS.place(MS.build(d, lv), d)
            t_py += time.perf_counter() - a
            tris += MS.triangles(p)
            BB.add(p, f"b{k:05d}")
        objects = meshes = len(ds)
    elif way.startswith("tiles"):
        groups = {}
        for d in ds:
            x, y = d["at"]
            if way == "tiles_mixed":
                dist = math.hypot(x - eye[0], y - eye[1])
                lv = "full" if dist < 60 else "light" if dist < 400 else "block"
            else:
                lv = way.split("_")[1]
            a = time.perf_counter()
            p = MS.place(MS.build(d, lv), d)
            t_py += time.perf_counter() - a
            tris += MS.triangles(p)
            groups.setdefault((int(x // TILE), int(y // TILE), lv), []).append(p)
        for key, ps in groups.items():
            a = time.perf_counter()
            q = merge(ps)
            t_py += time.perf_counter() - a
            BB.add(q, f"tile {key}")
        objects = meshes = len(groups)
    elif way == "instances":
        # a pool: 12 variants per kind and width class; each building takes the variant of its kind nearest in size
        import mathutils
        pool = {}
        for d in ds:
            key = (d["kind"], round(gen.G.bbox(d["outline"])[2] / 2.0))
            pool.setdefault(key, [])
            if len(pool[key]) < 12:
                pool[key].append(d)
        meshes_of = {}
        for key, vs in pool.items():
            for i, d in enumerate(vs):
                a = time.perf_counter()
                p = MS.build(d, "full")
                t_py += time.perf_counter() - a
                meshes_of[(key, i)] = (BB.mesh_of(p, f"v {key} {i}"), MS.triangles(p))
        col = bpy.context.scene.collection
        for k, d in enumerate(ds):
            key = (d["kind"], round(gen.G.bbox(d["outline"])[2] / 2.0))
            me, tr = meshes_of[(key, k % len(pool[key]))]
            ob = bpy.data.objects.new(f"b{k:05d}", me)
            ob.matrix_world = mathutils.Matrix.Translation((d["at"][0], d["at"][1], 0)) @ \
                mathutils.Matrix.Rotation(math.radians(d["turn"]), 4, "Z")
            col.objects.link(ob)
            tris += tr
        objects, meshes = len(ds), len(meshes_of)
    bpy.context.view_layer.update()
    t_build = time.perf_counter() - t0
    mem = rss_mb() - base
    BB.ground(max(700.0, roads * 46.0 + 200), at=(300.0, roads * 23.0), z=-0.01)
    os.makedirs(SCRATCH, exist_ok=True)
    path = os.path.join(SCRATCH, f"{way}_{n}.blend")
    t0 = time.perf_counter()
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=False)
    t_save = time.perf_counter() - t0
    size = os.path.getsize(path) / 1e6
    res = {"n": len(ds), "way": way, "objects": objects, "meshes": meshes, "triangles": tris,
           "gen_s": round(t_gen, 3), "python_mesh_s": round(t_py, 2), "build_s": round(t_build, 2),
           "mem_mb": round(mem), "peak_mb": round(peak_mb()), "blend_mb": round(size, 1), "save_s": round(t_save, 2),
           "file": path}
    if render:
        BB.setup(960, 540, 16)
        BB.cam(eye, (330.0, 26.0, 3.0), 28)
        res["render_street_s"] = round(BB.render(os.path.join(SCRATCH, f"{way}_{n}_street.png")), 1)
        BB.cam((cx - 450, cy - 520, 380), (cx, cy, 0), 32, name="cam2")
        res["render_aerial_s"] = round(BB.render(os.path.join(SCRATCH, f"{way}_{n}_aerial.png")), 1)
        res["peak_mb"] = round(peak_mb())
    return res


def view(path, frames=20):
    """Inside the real Blender (under xvfb): open the file, a 3D view in solid mode, time redraws."""
    import bpy
    bpy.ops.wm.open_mainfile(filepath=path)
    out = {}
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                reg = next(r for r in area.regions if r.type == "WINDOW")
                sp = area.spaces[0]
                sp.shading.type = "SOLID"
                with bpy.context.temp_override(window=win, area=area, region=reg):
                    bpy.ops.view3d.view_all()
                    reg.tag_redraw()
                    bpy.ops.wm.redraw_timer(type="DRAW", iterations=2)     # warm up (first draw builds GPU batches)
                    t = time.perf_counter()
                    for _ in range(frames):
                        reg.tag_redraw()
                        bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
                    out["redraw_ms"] = round((time.perf_counter() - t) / frames * 1000, 1)
                    t = time.perf_counter()
                    for _ in range(frames):
                        sp.region_3d.view_rotation.rotate(__import__("mathutils").Euler((0, 0, 0.05)))
                        reg.tag_redraw()
                        bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
                    out["orbit_ms"] = round((time.perf_counter() - t) / frames * 1000, 1)
                break
    out["file"] = path
    print("VIEW " + json.dumps(out), flush=True)
    bpy.ops.wm.quit_blender()


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if argv[0] == "view":
        view(argv[1])
    elif argv[0] == "all":
        for n in SIZES:
            for way in WAYS:
                r = subprocess.run([sys.executable, __file__, str(n), way], capture_output=True, text=True)
                line = [ln for ln in r.stdout.splitlines() if ln.startswith("{")]
                print(line[-1] if line else json.dumps({"n": n, "way": way, "error": r.stderr[-400:]}), flush=True)
    else:
        print(json.dumps(run(int(argv[0]), argv[1], render=len(argv) < 3)), flush=True)
