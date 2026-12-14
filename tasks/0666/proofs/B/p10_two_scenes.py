"""0666 B – maker_doors finds its collection by NAME in bpy.data ("FR workshop doors"), while the workshop itself keeps
its own collection per scene (maker_workshop.collection: the scene's state). A project with two Blender scenes that
each get a workshop (the demo has sea + quay scenes): where do the second scene's doors go? bpy module.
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
s1 = bpy.context.scene
workspaces.use_all(s1)
MW.forget()
MW.new_from(s1, W.example())
s2 = bpy.data.scenes.new("Second")
bpy.context.window.scene = s2
MW.forget()
MW.new_from(s2, W.example())
bpy.context.view_layer.update()
col = bpy.data.collections.get(MD.COLLECTION)
for sc in (s1, s2):
    in_scene = {ob.name for ob in sc.objects}
    doors = [ob for ob in col.objects if MD.DOOR_TAG in ob]
    shown = [ob for ob in doors if ob.name in in_scene]
    print(f"{sc.name}: workshop parts {len(MW.objects(sc))}, joints {len(sc.fresing.joints)}, "
          f"door sub-assemblies in this scene {len(shown)} of {len(doors)} in '{MD.COLLECTION}'")
print("door collection linked to:", [sc.name for sc in bpy.data.scenes if col.name in sc.collection.children])
