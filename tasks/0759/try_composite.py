"""Task 0759 step 5: the supplier test file through the app's functions that may get hurt (bpy as a module, CPU).

    ~/venv/bin/python tasks/0759/try_composite.py <out folder>

Imports tests/data/test_composite.step (draft) and tries: a section cut through the whole model, the clash check with
a patch box moved through a solid, "Leave out parts hidden inside others", the round faces for a joint, the web 3D
page, and a model update of a project whose parts were read before this task (their colours lost). Prints one line per
try and writes small Cycles pictures (invented models only) into the out folder.
"""
from __future__ import annotations

import json
import os
import shutil
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("FRESING_SELFTEST_NO_GPU", "1")
os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402

OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "/tmp/0759_try")
STEP = os.path.join(ROOT, "tests", "data", "test_composite.step")
os.makedirs(OUT, exist_ok=True)
CACHE = os.path.join(OUT, "cache")
fresing_render.register()

from fresing_render.blender import build, ops_import  # noqa: E402
ops_import._ROOT_OVERRIDE[:] = [CACHE]

LINES = []


def say(*a):
    s = " ".join(str(x) for x in a)
    LINES.append(s)
    print("TRY:", s, flush=True)


def fresh(**pending):
    bpy.ops.wm.read_homefile(use_empty=True)
    from fresing_render.blender import import_settings, workspaces
    workspaces.use_all(bpy.context.scene)
    import_settings.PENDING.clear()
    if pending:
        import_settings.PENDING[import_settings.path_key(STEP)] = pending
    res = bpy.ops.fresing.import_step(filepath=STEP, quality="draft")
    assert res == {"FINISHED"}, (res, bpy.context.scene.fresing.last_message)
    return bpy.context.scene


def parts(scene):
    return {o.get(build.PROP_NAME, o.name): o for o in build.iter_parts(scene)}


def render(scene, name, eye=(0.35, -0.75, 0.75), dist=0.95, size=(640, 400), only=None):
    cam = bpy.data.objects.get("FR try cam")
    if cam is None:
        cam = bpy.data.objects.new("FR try cam", bpy.data.cameras.new("FR try cam"))
        scene.collection.objects.link(cam)
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in only or build.iter_parts(scene):
        if not o.visible_get():
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    centre = (lo + hi) / 2
    r = (hi - lo).length * dist
    cam.location = centre + Vector(eye).normalized() * r * 1.4
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    if scene.world is None:
        scene.world = bpy.data.worlds.new("FR try world")
    scene.world.color = (0.6, 0.62, 0.65)
    if not any(o.type == "LIGHT" for o in scene.objects):
        sun = bpy.data.objects.new("FR try sun", bpy.data.lights.new("FR try sun", "SUN"))
        sun.data.energy = 3.0
        sun.rotation_euler = (0.7, 0.2, 0.6)
        scene.collection.objects.link(sun)
    r_ = scene.render
    r_.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False
    r_.resolution_x, r_.resolution_y = size
    r_.resolution_percentage = 100
    r_.filepath = os.path.join(OUT, name + ".png")
    r_.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    return r_.filepath


def outward(ob, axis=None):
    """Share of triangles whose normal points away from the part's middle (along ``axis`` only, if given)."""
    me = ob.data
    me.calc_loop_triangles()
    n = len(me.polygons)
    c = np.empty(n * 3, np.float32)
    me.polygons.foreach_get("center", c)
    nn = np.empty(n * 3, np.float32)
    me.polygons.foreach_get("normal", nn)
    c, nn = c.reshape(-1, 3), nn.reshape(-1, 3)
    v = c - c.mean(axis=0)
    if axis is not None:
        v[:, axis] = 0
    return float(((v * nn).sum(axis=1) > 0).mean())


# --- 1. import + overview
scene = fresh()
P = parts(scene)
say("import:", len(P), "parts:", ", ".join(sorted(P)), "|", scene.fresing.last_message)
say("hood outward share:", round(outward(P["PATCHES INSIDE OUT"], axis=0), 3),
    "box of patches:", round(outward(P["BOX OF PATCHES"]), 3))
render(scene, "0759_overview")

# --- 2. section cut through the whole model
from fresing_render.blender import section  # noqa: E402
section.VIEW["dir"] = Vector((0.55, -0.75, 0.5))
try:
    cut = section.add(scene, [("MODEL", r, "") for r in build.model_roots(scene)], "PLANE")
finally:
    section.VIEW.clear()
say("cut:", cut.name, "parts cut:", len(section.cut_parts(scene, cut)))
render(scene, "0759_cut")
section.remove(scene, cut)
for name in ("PATCHES INSIDE OUT", "SOLID AND SURFACES", "MACHINE AS ONE PART"):
    ob = parts(scene)[name]
    section.VIEW["dir"] = Vector((0.2, -1.0, 0.35))
    try:
        c = section.add(scene, [("PART", ob, "")], "PLANE")
    finally:
        section.VIEW.clear()
    render(scene, "0759_cut_" + name.split()[0].lower(), eye=(0.25, -1.0, 0.45), dist=1.1, size=(400, 280), only=[ob])

# --- 3. round faces for a joint: the motor (several bodies in one part) and the hood
for name in ("MACHINE AS ONE PART", "TWO BODIES COLOURS", "PATCHES INSIDE OUT"):
    ob = P[name]
    axes = ob.data.get("fr_axes")
    say("round faces:", name, "axes:", 0 if axes is None else len(axes) // 6 if len(axes) % 6 == 0 else len(axes))

# --- 4. clash check: the patch box moved through the solid block and back
from fresing_render.blender import clash  # noqa: E402
box, block = P["BOX OF PATCHES"], P["SOLID AND SURFACES"]
to = block.matrix_world @ Vector(np.mean([tuple(c) for c in block.bound_box], axis=0))
d = to - (box.matrix_world @ Vector(np.mean([tuple(c) for c in box.bound_box], axis=0)))
if box.parent is not None:
    d = box.parent.matrix_world.inverted().to_3x3() @ d
start = box.location.copy()
scene.frame_start, scene.frame_end = 1, 20
for f, k in ((1, 0.0), (10, 1.0), (20, 0.0)):
    box.location = start + d * k
    box.keyframe_insert("location", frame=f)
scene.fresing.anim_baked = "Test"
scene.frame_set(1)
try:
    chk = clash.check(scene, store=False)
    rows = list(getattr(chk, "rows", []) or [])
    say("clash:", len(rows), "rows;", "; ".join(f"{getattr(r, 'a', '')} x {getattr(r, 'b', '')} "
                                                   f"{getattr(r, 'depth', 0) * 1000:.1f} mm" for r in rows[:4]))
except Exception as exc:                                    # noqa: BLE001
    say("clash: FAILED", type(exc).__name__, exc)

# --- 5. web 3D page
from fresing_render.blender import web3d  # noqa: E402
scene = fresh()
try:
    out = web3d.export(scene, os.path.join(OUT, "web", "model.glb"))
    say("web3d:", {k: out[k] for k in list(out)[:6]})
except Exception as exc:                                    # noqa: BLE001
    say("web3d: FAILED", type(exc).__name__, exc)

# --- 6. leave out parts hidden inside others
scene = fresh(hidden=True)
say("hidden inside:", len(parts(scene)), "parts |", scene.fresing.last_message)

# --- 7. model update: a project read before this task (colours lost) keeps its look; Update brings the colours
old = os.environ.get("FRESING_TRY_OLD_PROJECT")
if old and os.path.exists(old):
    bpy.ops.wm.open_mainfile(filepath=old)
    scene = bpy.context.scene
    from fresing_render.blender import workspaces
    workspaces.use_all(scene)

    def colours(sc):
        return {n: [s.material.name if s.material else "" for s in o.material_slots] for n, o in parts(sc).items()}

    before = colours(scene)
    say("old project opens:", len(before), "parts; TWO BODIES COLOURS slots:", before.get("TWO BODIES COLOURS"))
    root = build.model_roots(scene)[0]
    res = bpy.ops.fresing.import_step(filepath=STEP, quality="draft", update_root=root.name)
    after = colours(bpy.context.scene)
    changed = sorted(n for n in after if after[n] != before.get(n))
    say("update:", res, "| parts whose materials changed:", changed, "|", bpy.context.scene.fresing.last_message)
    render(bpy.context.scene, "0759_updated")

json.dump(LINES, open(os.path.join(OUT, "try.json"), "w"), indent=1)
