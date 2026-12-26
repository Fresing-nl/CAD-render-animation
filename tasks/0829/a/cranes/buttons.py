"""Real Blender in the background: undo after each crane button, save + reopen, Remove of the first of two, delete the
workshop, the room taken away, names. Run: blender -b --factory-startup --python buttons.py"""
import os, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4)); sys.path.insert(0, ROOT)
import bpy, fresing_render
fresing_render.register()
from fresing_render.core import workshop as W
from fresing_render.blender import maker_workshop as MW, maker_cranes as MC, ops_maker_cranes as K, workshop_crane as WC, workspaces

def fresh():
    bpy.ops.wm.read_homefile(use_empty=True); MW.forget(); sc = bpy.context.scene; workspaces.use_all(sc)
    MW.new_from(sc, W.rectangle(30.0, 18.0, eaves=8.0, doors=True)); sc.fresing.maker.mode = "MORE"; return sc
def state():
    sc = bpy.context.scene; bpy.context.view_layer.update()
    if MW.get(sc) is None: return {"none": True, "left": sorted(o.name for o in bpy.data.objects), "joints": [j.name for j in sc.fresing.joints], "leads": [l.name for l in sc.fresing.lead_motions]}
    return {"cranes": [(e["id"], [c.get("name") for c in e["cranes"]]) for e in MW.get(sc).cranes],
            "models": {k: (r.name, tuple(round(v, 2) for v in WC.hook_point(sc, r))) for k, r in sorted(MC.roots(sc).items())},
            "joints": sorted(j.name for j in sc.fresing.joints if "rane" in j.name),
            "leads": [l.name for l in sc.fresing.lead_motions], "lamp": MW.get(sc).rooms[0].lamp_drop if MW.get(sc).rooms else None}
def step(name, f):
    before = state(); print("  ", name, f(), end=" "); after = state(); bpy.ops.ed.undo_push(message=name)
    bpy.ops.ed.undo(); back = state(); print("| undo puts it back:", back == before, end=" ")
    if back != before: print("\n      before", before, "\n      back  ", back)
    bpy.ops.ed.redo(); print("| redo:", state() == after); return after
sc = fresh(); bpy.ops.ed.undo_push(message="a"); bpy.ops.ed.undo_push(message="b")
step("Add crane", lambda: bpy.ops.fresing.ws_crane_add())
step("Second crane", lambda: bpy.ops.fresing.ws_crane_second())
def pick(k): MW.state(bpy.context.scene).pick = k
pick("crane k1")
step("Lift and move", lambda: bpy.ops.fresing.ws_crane_lead())
print("   state", state())
d = tempfile.mkdtemp(); f = os.path.join(d, "a.blend"); a = state(); bpy.ops.wm.save_as_mainfile(filepath=f)
bpy.ops.wm.open_mainfile(filepath=f); print("   save + reopen the same:", state() == a)
for _ in "ab": bpy.ops.ed.undo_push(message=_)
pick("crane k1"); step("Remove first", lambda: bpy.ops.fresing.ws_crane_remove()); print("   state", state())
bpy.ops.fresing.ws_crane_lead(); [bpy.ops.ed.undo_push(message=m) for m in "cd"]; print("   lead again", state()["leads"])
for op in ("ws_delete", "ws_remove", "ws_clear"):
    if hasattr(bpy.types, "FRESING_OT_" + op): step("Delete workshop", lambda: getattr(bpy.ops.fresing, op)("EXEC_DEFAULT")); break
print("   after", state())
