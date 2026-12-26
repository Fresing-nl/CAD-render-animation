"""Prep P0639: the background "Workshop with overhead crane" on the test mill, rendered (Cycles on the processor).
Run on the prep branch:  PYTHONPATH=. ~/venv/bin/python tasks/0639_prep/picture.py <samples> <out folder> [views]"""
import json
import os
import sys
import time

import bpy
from mathutils import Vector

import fresing_render
fresing_render.register()
from fresing_render.blender import bg_workshop, build, logic, maker_workshop as MW, workspaces, world  # noqa: E402
from fresing_render.blender import surroundings as SB, workshop_crane as WC, lead_motions  # noqa: E402

samples, out = int(sys.argv[1]), sys.argv[2]
views = sys.argv[3].split(",") if len(sys.argv) > 3 else ["inside", "back", "door", "outside", "dollhouse"]
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
MW.forget()
sc.fresing.out_folder = "/tmp/p0639"
bpy.ops.fresing.import_step(filepath=os.path.abspath("fresing_render/data/test_mill.step"), quality="draft")
bpy.context.view_layer.update()
mn, _ = logic.cached_bounds(sc)
for r in build.model_roots(sc):
    r.location.z -= float(mn[2])                     # (finding F2: the workshop's floor is z = 0)
sc.fresing.bounds_valid = False
bpy.context.view_layer.update()
sc.fresing.lighting = "SKY"
t = time.time()
sc.fresing.background = "WORKSHOP_CRANE"
world.apply(sc, sc.fresing)
made = time.time() - t
lm = next(m for m in sc.fresing.lead_motions if m.name == WC.LIFT_AND_MOVE)
lm.position = 55.0                                   # the crane at work: the hook on its way to the machine
bpy.context.view_layer.update()
ox, oy = bg_workshop.TIMES and MW.get(sc).nodes["A"]
L, Wd, eaves = bg_workshop.TIMES["hall"]
mmn, mmx = SB._model_box(sc)
mid = Vector(((mmn[0] + mmx[0]) / 2, (mmn[1] + mmx[1]) / 2, 1.4))
CAMS = {   # eye, look at, lens
    "inside": (Vector((ox + 2.5, oy + 1.6, 1.8)), Vector((ox + L * 0.75, oy + Wd * 0.55, eaves * 0.45)), 16),
    "back": (Vector((ox + L - 9.0, oy + Wd - 2.0, 2.2)), Vector((ox + 6.0, oy + Wd * 0.35, 2.5)), 18),
    "door": (Vector((ox - 14.0, oy + Wd / 2 - 3.0, 1.7)), mid + Vector((0, 0, 0.8)), 28),
    "outside": (Vector((mid.x + 2.0, oy - 16.0, 5.0)), mid, 24),       # outside the front wall: the wall cut away
    "dollhouse": (Vector((mid.x + 2.0, oy - 16.0, 5.0)), mid, 24),     # the same, the camera-side wall left out
}


def dollhouse(on: bool) -> None:
    """Option B of Q2 (a mock for the picture): the front wall and what stands in it are not seen by the camera."""
    for name, ob in MW.objects(sc).items():
        front = name == "wall wAB" or any(name.startswith(f"opening {o.id}") for o in MW.get(sc).openings
                                         if o.wall == "wAB")
        if front:
            ob.visible_camera = not on
        if on and "fr_cut_r" in ob:
            ob["fr_cut_r_was"] = ob["fr_cut_r"]
            ob["fr_cut_r"] = 0.0
        elif not on and "fr_cut_r_was" in ob:
            ob["fr_cut_r"] = ob["fr_cut_r_was"]
    from fresing_render.blender import maker_doors as MD
    col = MD.collection(sc, make=False)
    for ob in (col.all_objects if col else []):
        key = ob.get(MD.KEY_TAG, "")
        if any(key.startswith(o.id + "/") for o in MW.get(sc).openings if o.wall == "wAB"):
            ob.visible_camera = not on
cam = bpy.data.objects.new("P0639 camera", bpy.data.cameras.new("P0639 camera"))
sc.collection.objects.link(cam)
sc.camera = cam
sc.render.engine = "CYCLES"
sc.cycles.samples = samples
sc.cycles.device = "CPU"
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
times = {"background_s": round(made, 2)}
for v in views:
    eye, at, lens = CAMS[v]
    cam.location = eye
    cam.rotation_euler = (at - eye).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    dollhouse(v == "dollhouse")
    sc.render.filepath = os.path.join(out, f"{v}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    times[v + "_s"] = round(time.time() - t, 1)
    print(v, times[v + "_s"], flush=True)
print(json.dumps(times))
with open(os.path.join(out, "times.json"), "w") as f:
    json.dump(times, f, indent=1)
