"""0666 B – the guide (docs/guide/100-scene/070-workshop-doors.md) says: "Changing the Kind (a roller door into a
sectional door), the hinges or the gate makes the door again; its joint keeps its name". Does it? bpy module.
"""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
fresing_render.register()
from fresing_render.blender import maker_doors as MD, maker_workshop as MW, maker_doors_motion as MDM, workspaces  # noqa

bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
MW.forget()
MW.new_from(sc, W.example())
MDM.open_doors(sc)
mk = sc.fresing.maker
for oid, change in (("o14", dict(kind="sectional")), ("o2", dict(hand="right")), ("o15", dict(kind="gate"))):
    before = MD.joint(sc, oid).name
    mk.pick = f"opening {oid}"
    if "kind" in change:
        mk.opening_type = change["kind"].upper()                 # the page's Kind field (0622b's _op_kind_set)
    else:
        mk.door_hand = change["hand"].upper()            # the page's Hinges field
    after = MD.joint(sc, oid).name
    rows = [r.joint for r in MDM.find(sc).rows]
    print(f"{oid} {change}: joint '{before}' -> '{after}'  (same name: {before == after}); "
          f"'Open the doors' row follows: {after in rows}")

# an animation step "Move joint" on the sectional door o3, then its Kind -> roller door (the page's field)
an = sc.fresing.animations.add()
an.name = "doors"
b = an.blocks.add()
b.kind = "JOINT"
b.joint = MD.joint(sc, "o3").name
mk.pick = "opening o3"
mk.opening_type = "ROLLER"
from fresing_render.blender import joints  # noqa: E402
print(f"o3 sectional -> roller: the animation step 'Move joint' names '{b.joint}'; that joint exists: "
      f"{joints.find(sc, b.joint) is not None}; the door's joint is now '{MD.joint(sc, 'o3').name}'")
