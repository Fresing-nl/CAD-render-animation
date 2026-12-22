"""Delete the rock, Ctrl+Z: does the water know it again? And: is the river rebuilt over the patch when it is edited?"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t_live_util import *
say = lambda *a: print("T:", *a, flush=True); bed = lambda: round(float(live.W.p.T.sum() * live.W.p.dx ** 2 * 1e3))
try:
    sc, _, i = scenes.rock(0.15, live=False); bpy.ops.ed.undo_push(message="site"); x, y = i["at"]
    live.add(sc, "river 1", [(bpy.data.objects["Rock"], 0)], (x - 3, y - 4, x + 7, y + 4), .15); bpy.ops.ed.undo_push(message="add"); bpy.ops.ed.undo_push(message="add2")
    sc.frame_set(9); say("litres pushed by the rock", bed()); a = full()
    bpy.data.objects.remove(bpy.data.objects["Rock"]); bpy.context.view_layer.update(); bpy.ops.ed.undo_push(message="delete"); sc.frame_set(10); say("deleted", bed())
    bpy.ops.ed.undo(); sc = bpy.context.scene; say("undone: rock there", "Rock" in bpy.data.objects, "W", live.W is not None, "mode", live.W.mode, "frame", sc.frame_current, "bed", bed(), "place", [None if m is None else round(m[0, 3], 2) for m in live.W.mats()], "path", [None if m is None else 1 for m in live.W.path[sc.frame_current]])
    for f in (9, 10, 12, 9): sc.frame_set(f); say("frame", f, "bed", bed(), "as before:", (differ(a, full()) or "same") if f == 9 else "")
    MW, MT = scenes.fr.mod("blender.maker_water"), scenes.fr.mod("blender.maker_terrain"); CW = scenes.fr.mod("core.water"); r = bpy.data.objects[live.W.river].data; n = len(r.polygons)
    t = MT.current(sc); CW.move_body(t, "river 1", depth=1.0, width=5.0); MW._changed(sc, t); say("river edited: river faces", n, "->", len(bpy.data.objects[live.W.river].data.polygons), "(the hole is gone: two waters on top of each other); patch knows:", bool(abs(live.W.p.h0.max() - .8) > .15), round(float(live.W.p.h0.max()), 2))
except Exception: say("CRASH", traceback.format_exc()[-600:])
