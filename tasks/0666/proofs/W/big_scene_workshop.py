"""0666 W: a workshop (with its doors) edited while the scene holds N other objects (a big ship stands in for them:
N plain one-triangle objects, as test_maker_workshop.test_a_change_on_a_big_scene does at 25,000).

    ~/venv/bin/python tasks/0666/proofs/W/big_scene_workshop.py 25000
    ~/venv/bin/python tasks/0666/proofs/W/big_scene_workshop.py 100000

Times each kind of change the Workshop page does, each followed by one view-layer update (what a click costs before
the view can draw). Blender as a Python module, 4-core web machine."""
import json, sys, time
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
import bpy
import fresing_render
from fresing_render.core import workshop as W

N = int(sys.argv[1]) if len(sys.argv) > 1 else 25000
fresing_render.register()
from fresing_render.blender import maker_workshop as MW, maker_doors as MD, maker_doors_motion as MDM, workspaces
from fresing_render.blender import lead_motions as LM

bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
MW.forget()
me = bpy.data.meshes.new("tri")
me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
coll = bpy.data.collections.new("ship")
root = bpy.data.objects.new("SHIP", None)
coll.objects.link(root)
t = time.perf_counter()
for i in range(N):
    ob = bpy.data.objects.new(f"p{i}", me)
    ob.parent = root
    coll.objects.link(ob)
sc.collection.children.link(coll)
bpy.context.view_layer.update()
print(f"{N} objects made in {time.perf_counter() - t:.1f} s")
R = {}

def timed(key, fn, n=3):
    out = []
    for k in range(n):
        t0 = time.perf_counter()
        fn(k)
        bpy.context.view_layer.update()
        out.append(round(time.perf_counter() - t0, 3))
    R[key] = out
    print(f"{key:34s} {out}")

t0 = time.perf_counter(); MW.new_from(sc, W.example()); bpy.context.view_layer.update()
R["make_workshop_with_doors"] = [round(time.perf_counter() - t0, 3)]
print("make (new_from) with doors", R["make_workshop_with_doors"], "doors:", len(MD.doors(sc)))
mk = sc.fresing.maker
timed("move_corner", lambda k: MW.move_corner(sc, "B", 26.5 + 0.5 * k, 0.0))
mk.pick = "room hall"
timed("room_eaves (page field)", lambda k: setattr(mk, "room_eaves", 9.5 + k))
timed("move a corner of a wall with a door", lambda k: MW.move_corner(sc, "A", 0.2 * (k + 1), 0.0))
cols = []
timed("add_column", lambda k: cols.append(MW.add_column(sc, 5.0 + k, 5.0)))
timed("remove_column", lambda k: MW.remove_column(sc, cols[k]))
ops = []
timed("add_opening door (new door+joint)", lambda k: ops.append(MW.add_opening(sc, "wCD", 3.0 + 1.5 * k, kind="door")))
timed("remove_opening door", lambda k: MW.remove_opening(sc, ops[k]))
timed("open_doors lead motion (refresh)", lambda k: MDM.open_doors(sc), n=2)
lm = MDM.find(sc)
idx = next(i for i, x in enumerate(sc.fresing.lead_motions) if x == lm)
def slide(k):
    sc.fresing.lead_index = idx
    sc.fresing.lead_motions[idx].position = 20.0 * (k + 1)
timed("lead slider step (doors open)", slide, n=4)
timed("detail SHELL/FULL", lambda k: MW.set_detail(sc, ("SHELL", "FULL", "SHELL")[k]))
json.dump(R, open(f"/tmp/claude-0/s/464344452214/scratchpad/big_{N}.json", "w"), indent=1)
