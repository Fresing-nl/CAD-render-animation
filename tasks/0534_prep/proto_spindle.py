"""Prep 0534 prototype: assembly instructions of the spindle unit (test_sequence.step) from its Realistic take-apart.

Run with the venv's Python (Blender as a module):  ~/venv/bin/python tasks/0534_prep/proto_spindle.py <out folder>
Writes steps.json, a picture per step (Cycles, CPU, small) and instructions.pdf. Timing printed per part.
"""
import json
import os
import sys
import tempfile
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import freeways, import_settings as IS, ops_import, xviews, cameras  # noqa: E402
from fresing_render.core import instructions as I, instructions_sheet as S  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
os.makedirs(OUT, exist_ok=True)
SEQ = os.path.join(ROOT, "tests", "data", "test_sequence.step")
W, H = int(os.environ.get("W", 800)), int(os.environ.get("H", 560))
T = {}

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
ops_import.use_cache_root(tempfile.mkdtemp())
IS.PENDING.clear()
xviews._on_load()
sc = bpy.context.scene
assert bpy.ops.fresing.import_step(filepath=SEQ, quality="draft") == {"FINISHED"}
unit = next(o for o in sc.objects if o.get("fr_name") == "SPINDLE.UNIT")
v = sc.fresing.exploded_views.add()
v.name, v.target, v.kind, v.spread = "Take apart", unit["fr_uid"], "REALISTIC", 1.0
xviews._S["quiet"] = True
sc.fresing.exploded_views_index = len(sc.fresing.exploded_views) - 1
xviews._S["quiet"] = False
t = time.perf_counter()
assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
T["explode"] = time.perf_counter() - t

# --- the pieces -------------------------------------------------------------------------------------------------------
t = time.perf_counter()
res = freeways.result(sc, v)
meta = freeways._C["meta"]
mdl = xviews.model(sc)
fp = {p.uid: p for p in meta.pieces}
xviews.show(sc, 0.0)                     # read the boxes at the CAD places
bpy.context.view_layer.update()
pieces = []
for a in res.answers:
    f = fp[a.uid]
    ob = mdl.by_uid.get(a.uid)
    objs = [o for mu in meta.members.get(a.uid, [a.uid]) for o in [mdl.by_uid.get(mu)] if o is not None]
    objs += [d for o in list(objs) for d in mdl.tree.descendants(o)]
    wp = np.array([tuple(o.matrix_world @ Vector(c)) for o in objs if o.type == "MESH" for c in o.bound_box])
    lo, hi = wp.min(axis=0), wp.max(axis=0)
    axis = None
    if ob is not None and xviews.axis_of(ob) is not None:
        ap, ad = xviews.axis_of(ob)
        mw = ob.matrix_world
        axis = (np.array(mw @ Vector(ap.tolist())), np.array((mw.to_3x3() @ Vector(ad.tolist())).normalized()))
    parts = []
    if ob is not None and ob.get("fr_kind") == "assembly":
        parts = [(m.get("fr_name", m.name), "") for m in mdl.tree.descendants(ob) if m.get("fr_kind") == "part"]
    pieces.append(I.Piece(a.uid, meta.names.get(a.uid, a.uid), "", bool(f.fastener), tuple(lo), tuple(hi),
                          axis, tuple(a.window), "base" if a.status in ("base", "keep") else a.status, parts))
steps = I.plan(pieces)
bill = I.bill(steps)
T["steps"] = time.perf_counter() - t
json.dump([{"n": s.number, "title": s.title, "pieces": [meta.names.get(u, u) for u in s.uids],
            "fasteners": [meta.names.get(u, u) for u in s.fasteners],
            "lines": [f"{ln.count} x {ln.name}" for ln in s.lines]} for s in steps],
          open(os.path.join(OUT, "steps.json"), "w"), indent=1)
for s in steps:
    print(s.number, s.title, [f"{ln.count} x {ln.name}" for ln in s.lines])

# --- pictures ---------------------------------------------------------------------------------------------------------
plan = xviews.plan(sc, v)
v.trail = True
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = int(os.environ.get("SAMPLES", 16))
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"
if sc.world is None:
    sc.world = bpy.data.worlds.new("W")
sc.world.color = (1, 1, 1)


def set_state(state: dict):
    for pu, word in state.items():
        for mu in meta.members.get(pu, [pu]):
            ob = mdl.by_uid.get(mu)
            if ob is None:
                continue
            off = plan.get(mu, (Vector((0, 0, 0)), ""))[0]
            ob.matrix_basis = xviews.basis_at(ob, off, 1.0 if word == "new" else 0.0)
            for o in [ob] + mdl.tree.descendants(ob):
                o.hide_render = word == "hidden"
    bpy.context.view_layer.update()


# one camera for every step, framed on the whole take-apart at 100 %
set_state({p.uid: "new" for p in pieces})
pts = []
tgt = {o.name for o in [unit] + mdl.tree.descendants(unit)}
for o in sc.objects:                     # only the assembly the instructions are about is drawn
    if o.type == "MESH" and o.name not in tgt:
        o.hide_render = True
for o in sc.objects:
    if o.type == "MESH" and not o.hide_render:
        pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
cam_data = bpy.data.cameras.new("Instructions")
cam = bpy.data.objects.new("Instructions", cam_data)
sc.collection.objects.link(cam)
c = (lo + hi) / 2
r = (hi - lo).length / 2
d = Vector((1.0, -1.3, 0.9)).normalized()
cam.location = c + d * r * 2.6
cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
cam_data.lens = 40
sc.camera = cam
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.0
sun.rotation_euler = (0.7, 0.2, 0.6)
sc.collection.objects.link(sun)


def render(path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[::-1, :, :3]
    bpy.data.images.remove(img)
    return (np.clip(px, 0, 1) * 255).astype(np.uint8).tobytes(), w, h


info = S.Info(project="Spindle test", assembly="SPINDLE.UNIT", date=time.strftime("%Y-%m-%d"),
              version=fresing_render.bl_info["version"].__str__() if hasattr(fresing_render, "bl_info") else "")
t = time.perf_counter()
set_state({p.uid: "placed" for p in pieces})
info.cover = render(os.path.join(OUT, "cover.png"))
for s in steps:
    set_state(I.state_at(steps, s.number))
    info.pictures[s.number] = render(os.path.join(OUT, f"step_{s.number:02d}.png"))
T["render"] = time.perf_counter() - t
t = time.perf_counter()
S.write(os.path.join(OUT, "instructions.pdf"), steps, bill, info)
T["pdf"] = time.perf_counter() - t
T["steps_n"] = len(steps)
T["pieces"] = len(pieces)
json.dump(T, open(os.path.join(OUT, "times.json"), "w"), indent=1)
print(T)
if os.environ.get("DEBUG"):
    print("frame", lo, hi)
    for o in sc.objects:
        if o.type == "MESH":
            b = [o.matrix_world @ Vector(c) for c in o.bound_box]
            print(o.name, o.get("fr_kind"), round((b[6] - b[0]).length, 3))
    for p in pieces:
        print(p.name, p.fastener, np.round(p.lo, 3), np.round(p.hi, 3), p.window, None if p.axis is None else np.round(p.axis[0], 3), None if p.axis is None else np.round(p.axis[1], 2))
