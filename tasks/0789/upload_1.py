"""How much of a big project is sent again after a change? Part 1: import, save; change, save. Part 2 (another start of
Blender): open, save; change, save. The copies are the queue's own (queue.save_copy).
    blender --background --python upload_1.py -- <folder> <model.step | "">"""
import importlib, os, sys, time
import bpy
folder, step = sys.argv[sys.argv.index("--") + 1:][:2]
PKG = "bl_ext.user_default.fresing_render"
hasattr(bpy.types.Scene, "fresing") or importlib.import_module(PKG).register()
mod = lambda n: importlib.import_module(f"{PKG}.{n}")
queue = mod("blender.queue")
proj = os.path.join(folder, "Big.blend")


def copy(name):
    os.makedirs(os.path.join(folder, name), exist_ok=True)
    t = time.time()
    queue.save_copy(bpy.context.scene, os.path.join(folder, name, "Big.blend"))
    print("COPY", name, f"{time.time() - t:.1f} s", flush=True)


def change(k):
    s = bpy.context.scene.fresing
    s.groups[k].color = ("#E00000", "#0030E0")[k % 2]
    cam = mod("blender.cameras").add_camera(bpy.context.scene, "ISO", 50.0, f"New view {k}")
    cam.location.x += 0.5


if step:
    bpy.ops.wm.save_as_mainfile(filepath=proj, compress=False)
    t = time.time()
    bpy.ops.fresing.import_step(filepath=step, quality="draft")
    print(f"IMPORT {time.time() - t:.0f} s, {len(bpy.data.objects)} objects", flush=True)
    copy("a_first")
    change(0)
    copy("b_changed")
    bpy.ops.wm.save_as_mainfile(filepath=proj, compress=False)
else:
    bpy.ops.wm.open_mainfile(filepath=proj)
    copy("c_opened_again")
    change(1)
    copy("d_opened_changed")
