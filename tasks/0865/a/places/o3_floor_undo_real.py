"""Real Blender (background): detailed ocean floor – save, undo, reopen, undo: are the shapes there, does Blender live?
Run: blender -b --factory-startup --python o3_floor_undo_real.py"""
import os, sys, tempfile
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]
sys.path += [p for p in __import__("glob").glob(os.path.expanduser("~/venv/lib/python3.13/site-packages"))]
import bpy, addon_utils
import fresing_render
addon_utils.enable("cycles", default_set=True); fresing_render.register()
from fresing_render.blender import ocean_floor as OF, surroundings as SU
D = tempfile.mkdtemp(); F = D + "/floor.blend"
bpy.ops.wm.read_factory_settings(use_empty=True)
print("import", bpy.ops.fresing.import_step(filepath=R + "/tests/data/test_sea.step", quality="draft")); sc = bpy.context.scene; s = sc.fresing
def state(tag):
    bpy.context.view_layer.update(); ms = OF._shape_meshes(); live = {m.as_pointer() for m in bpy.data.meshes}
    bad = [o.name for c in bpy.data.collections if c.name.startswith(OF.SHAPES) for o in c.objects if o.data is None or o.data.as_pointer() not in live]
    n = sum(1 for i in bpy.context.evaluated_depsgraph_get().object_instances if i.is_instance and i.object.name.startswith("FR floor"))
    print(f"{tag}: kind {bpy.context.scene.fresing.sea_floor_kind} on {bpy.context.scene.fresing.sea_floor}; shapes {len(ms)}, empty {sum(1 for m in ms if not len(m.vertices))}, dangling {len(bad)}, sets {len([c for c in bpy.data.collections if c.name.startswith(OF.SHAPES)])}, instances drawn {n}", flush=True)
s.background = "SEA"; s.sea_depth = 12; s.sea_cutaway = True; s.sea_floor = True; s.sea_floor_kind = "BOULDERS"; push = lambda m: bpy.ops.ed.undo_push(message=m)
push("floor"); state("made"); s = bpy.context.scene.fresing
bpy.ops.wm.save_as_mainfile(filepath=F); state("saved")
bpy.context.scene.fresing.sea_floor_kind = "MUD"; push("mud"); state("mud")
bpy.ops.wm.save_mainfile(); state("saved again")
print("undo", bpy.ops.ed.undo()); state("undone"); print("redo", bpy.ops.ed.redo()); state("redone")
bpy.context.scene.fresing.sea_floor = False; push("off"); state("off"); bpy.ops.ed.undo(); state("undo of off"); bpy.ops.wm.save_mainfile(); state("saved"); bpy.ops.ed.redo(); state("redo: off again"); bpy.ops.ed.undo(); state("undo"); bpy.ops.wm.save_mainfile()
bpy.ops.wm.open_mainfile(filepath=F); state("opened"); push("a"); bpy.context.scene.fresing.sea_floor_shuffle = 3; push("shuffle"); state("shuffle"); bpy.ops.ed.undo(); state("undo"); bpy.ops.ed.redo(); state("redo")
bpy.ops.wm.save_mainfile(); state("saved"); bpy.ops.ed.undo(); state("undo after save")
print("DONE", os.path.getsize(F))
