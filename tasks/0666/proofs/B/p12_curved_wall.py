"""0666 B – a door that opens, in a wall the user then curves (Wall bulge on the page). opening_spec refuses a curved
wall ("An opening cannot sit in a curved wall yet"), and maker_workshop._hooks_after swallows a hook's error. Where is
the door afterwards? bpy module.
"""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
fresing_render.register()
from fresing_render.blender import maker_doors as MD, maker_workshop as MW, workspaces  # noqa: E402

bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
MW.forget()
MW.new_from(sc, W.example())
bpy.context.view_layer.update()
door = MD.objects(sc, "o4")["door"]
before = door.matrix_world.translation.copy()
try:
    MW.set_wall(sc, "wBC", bulge=0.3)
    print("set_wall bulge 0.3 on wBC: accepted")
except Exception as e:  # noqa: BLE001
    print("set_wall refused:", e)
bpy.context.view_layer.update()
print("problems line:", MW.problem_line(sc))
door = MD.objects(sc, "o4").get("door")
print("door o4 still there:", door is not None, "| moved:", door is not None and (door.matrix_world.translation - before).length > 1e-6)
leaf = [n for n in MW.objects(sc) if n in ("opening o4 leaf", "opening o4 frame")]
print("workshop parts for o4:", leaf)
