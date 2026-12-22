"""0532e: Make the cable, take one deck roller out of the list with the window's own button, Update the cable."""
from common import *
from fresing_render.blender import lay_window as W, paths, flex
sc = fresh("test_lay.step"); W.forget(); paths.forget(); flex.forget()
p = W.plan(sc); p.rows = W.find(sc, 0.12).rows; print("length in the window before Make", round(W.check(sc, p).length, 3)); bpy.ops.fresing.lay_make()
def tell(t):
    p = W.plan(sc); c = sc.fresing.cables[0]; k = W.check(sc, p)
    print(t, "| list:", [r.name + ("" if r.kind != "ROLLER" else " " + r.part) for r in p.rows], "| cable's rollers:", [x.part.name for x in c.contacts if "DECK" in x.part.name], "| roller joints follow:", [(j.name, j.follows) for j in sc.fresing.joints if "DECK" in j.name], "| window length", round(k.length, 3))
tell("made"); p = W.plan(sc); p.picked = next(i for i, r in enumerate(p.rows) if r.kind == "ROLLER"); print("Remove", p.rows[p.picked].part, bpy.ops.fresing.lay_remove()); 
print("list now", [r.name for r in W.plan(sc).rows], "window length", round(W.check(sc, W.plan(sc)).length, 3)); print("Update", bpy.ops.fresing.lay_make()); tell("after Update")
