"""From each checkout run this file by absolute path in the Blender test venv."""
import resource
import runpy
import sys
import time
from pathlib import Path

import bpy
import pictures
from fresing_render.core import area_gen, place_forecourt as fc


def now():
    return time.perf_counter(), time.process_time()


def log(name, start):
    wall, cpu = now()
    mib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print(name, "wall %.2f CPU %.2f peak MiB %.1f" % (wall-start[0], cpu-start[1], mib), flush=True)


def main(key):
    pictures.fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    sys.argv = sys.argv[:1]
    ctx = runpy.run_path("tasks/1035/f/render.py")
    ctx["mesh"].__globals__.update(scene=scene, mats={}, grey=False)
    lots = []
    build = fc.build

    def remember(row, **kw):
        plan = build(row, **kw)
        lots.append(plan)
        return plan

    # Same 720 normal plots as 1035f, plus three large layout calculations.
    town = runpy.run_path("tasks/1035/f/measure.py")["town"]
    start = now()
    fc.build = remember
    town()
    fc.build = build
    work = [area_gen.make(k, "L", 5, fixed={"use_"+k: u}).data
            for k, u in (("yard", "tanks"), ("quay", "ferry"), ("field", "solar"))]
    print("Goods", [len(p["goods"]) for p in work])
    log("plans", start)
    # One object per block of ten houses. Keep all the actual meshes.
    for i in range(0, len(lots), 10):
        verts, faces, mats = [], [], []
        for lot in lots[i:i+10]:
            for p in lot["pieces"]:
                m = p["mesh"]
                offset = len(verts)
                faces.extend([v+offset for v in face] for face in m["faces"])
                mats.extend(m["materials"])
                verts.extend(m["verts"])
        ctx["mesh"]("block", verts, faces, mats)
    ctx["box"](0, 0, -.12, 1000, 1000, .11, "lawn")
    for j in range(-4, 5):
        ctx["box"](0, j*105, -.07, 1000, 6, .069, "asphalt")
        for i in range(-20, 20):
            for side in (-1, 1):
                ctx["box"](i*24+12, j*105+side*19, 0, 14, 10, 5, "brick")
    # Repeat two normal boundary meshes on all parcels.
    t = pictures.pic.land()
    for side, kind in ((-1, "wood"), (1, "beech")):
        barrier = pictures.X.Barrier(points=((0, 0), (0, side*10)), style=kind, height=1.2, id=kind)
        template = pictures.pic.put(scene, t, barrier, pictures.BK.NORMAL)
        for j in range(-4, 5):
            for i in range(-20, 20):
                ob = template.copy()
                scene.collection.objects.link(ob)
                ob.location = (i*24+.5, j*105+side*3.5, 0)
        scene.collection.objects.unlink(template)
    pictures.pic.camera(scene, (80, -400, 1140), (0, 0, 0), 24)
    scene.camera.data.clip_end = 4000
    log("built", start)
    render = now()
    pictures.finish(scene, key, width=720)
    log("picture", render)


if __name__ == "__main__":
    main(sys.argv[1])
