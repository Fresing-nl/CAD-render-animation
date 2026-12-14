"""0666 B – a workshop built before 0622a (0.2.464 … 0.2.484: every door a still leaf "opening oN leaf") opened in
today's app. Simulated in one process: the doors' hook taken out, the example built (still leaves, as 0620 built them),
the hook put back (as the newer app has it), then ONE ordinary change that touches one door (o2's width). What stands
after it? bpy module.
"""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
fresing_render.register()
from fresing_render.blender import maker_doors as MD, maker_doors_motion as MDM, maker_workshop as MW, workspaces  # noqa

bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
MW.forget()
MDM.unregister()
MD.unregister()                                  # the app before 0622a: no leaf hook
MW.new_from(sc, W.example())
leaves = sorted(n for n in MW.objects(sc) if n.endswith(" leaf"))
print("before (0620's still leaves):", leaves)
MD.register()
MDM.register()                                   # today's app opens the project
MW.set_opening(sc, "o2", width=1.1)              # one ordinary change on the page
leaves = sorted(n for n in MW.objects(sc) if n.endswith(" leaf"))
doors = sorted(ob[MD.DOOR_TAG] for ob in MD.doors(sc))
print("after one change of o2: still leaves", leaves, "| doors that open", doors)
print("doors with neither a still leaf nor a door:",
      sorted(set(["o1", "o2", "o3", "o4", "o10", "o14", "o15"]) - set(doors) - {n.split()[1] for n in leaves}))
