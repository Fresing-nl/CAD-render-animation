"""Undo / redo / save + reopen in the real Blender in the background.  blender -b --factory-startup --python t_undo.py -- <case>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t_live_util import *
case = sys.argv[-1]; push = lambda m: bpy.ops.ed.undo_push(message=m)
def say(*a): print("T:", *a, flush=True)
def river(): 
    o = [o for o in bpy.data.objects if o.type == "MESH" and "iver" in o.name]; return [(x.name, len(x.data.polygons)) for x in o]
def alive(): return dict(W=live.W is not None, water=[o.name for o in bpy.data.objects if "moving" in o.name], river=river(), handlers=live.on_frame in bpy.app.handlers.frame_change_post)
def body():
    sc, _, i = scenes.rock(0.15, live=False); push("site"); bpy.data.objects["Rock"].location.x += .01; bpy.context.view_layer.update(); push("one more step")
    say("before adding", alive()); x, y = i["at"]
    def add():
        s = bpy.context.scene; return live.add(s, "river 1", [(bpy.data.objects["Rock"], 0)], (x - 3, y - 4, x + 7, y + 4), .15)
    add(); say("added", alive())
    if case == "rightaway":
        bpy.ops.ed.undo(); say("Ctrl+Z right after adding (no step of its own)", alive()); bpy.context.scene.frame_set(3); say("next frame fine")
        bpy.ops.ed.redo(); say("redo", alive()); bpy.context.scene.frame_set(4)
    if case == "step":
        push("Moves the water"); bpy.ops.ed.undo(); say("Ctrl+Z after adding with its own step", alive()); bpy.context.scene.frame_set(3)
        bpy.ops.ed.redo(); say("Ctrl+Shift+Z", alive()); a = Zs(); bpy.data.objects["Rock"].location.x += 1.5; bpy.context.view_layer.update(); bpy.context.scene.frame_set(5); say(" after redo: moving the rock changes the water:", bool(np.abs(Zs() - a).max() > .01))
    if case == "many":
        push("Moves the water"); z0 = Zs(); bpy.context.scene.frame_set(1); ref = full()
        for k in range(14):
            bpy.data.objects["Rock"].location.x += .1; bpy.context.view_layer.update(); live._drag(); live._drag()
            if k % 3 == 0: bpy.context.scene.frame_set(2 + k)
            push(f"move {k}")
        n = 0
        for k in range(14): bpy.ops.ed.undo(); n += 1
        bpy.context.scene.frame_set(1); say("14 moves with drags and frames, 14 x undo: alive", alive()["W"], "| frame 1 as at first:", differ(full(), ref) or "same")
        for k in range(14): bpy.ops.ed.redo()
        for k in range(5): bpy.ops.ed.undo(); bpy.ops.ed.redo(); bpy.ops.ed.undo()
        say("redo + undo mixed: alive", alive()["W"])
        bpy.data.objects.remove(bpy.data.objects["Rock"]); bpy.context.view_layer.update(); push("delete"); bpy.context.scene.frame_set(9); bpy.ops.ed.undo(); bpy.context.scene.frame_set(8); say("deleted + undo: bed raised", round(float(live.W.p.T.sum()), 2))
    if case == "save":
        s = bpy.context.scene; r = bpy.data.objects["Rock"]; a0 = r.location.x
        for f, dx in ((1, 0), (40, 4)): r.location.x = a0 + dx; r.keyframe_insert("location", frame=f)
        live.W.read_path(s); s.frame_set(30); a = Zs(); p = os.path.join(os.environ.get("TMPDIR", "/tmp"), "fr0796_t.blend"); bpy.ops.wm.save_as_mainfile(filepath=p); bpy.ops.wm.open_mainfile(filepath=p); say("saved + opened", alive()); z = Zs(); bpy.context.scene.frame_set(5); say("frame 5 after opening: water moved:", not np.array_equal(z, Zs())); os.remove(p)
try: body()
except Exception: say("CRASH", traceback.format_exc()[-600:])
say("end")
