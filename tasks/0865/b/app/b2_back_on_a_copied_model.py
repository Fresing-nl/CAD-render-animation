"""0865b: One part again when the model was copied (Ctrl+C / Ctrl+V): work on a body of the OTHER model. What the window says before OK against what is gone after."""
from common import *
import test_split_bodies as T, test_split_bodies_back as K
from fresing_render.blender import bodies, copy as CP
def lab(o): return o.get(build.PROP_NAME)
sc = T.imported(); K.split(sc); up(); CP.paste(sc, [build.model_roots(sc)[0]]); up()
sp = T.splits(sc); r0 = build.model_roots(sc)[0]; there = next(s for s in sp if build.model_root_of(s) != r0); here = next(s for s in sp if build.model_root_of(s) == r0)
b = {lab(x): x for x in bodies.body_parts(there, logic.Tree(sc))}
joints.create(sc, "ROTATE", [b["ARM"]], b["ARM"].matrix_world @ Vector((0.17, 0.08, 0.22)), Vector((0, 0, 1)), name="Arm of the copy"); up()
K.assign(sc, [b["COLUMN"]], "My red")
print("models:", [r.name for r in build.model_roots(sc)], "| split units:", len(T.splits(sc)), "| joints:", [j.name for j in sc.fresing.joints])
print("window on the first model's unit:"); [print("   ", x) for x in __import__("fresing_render.blender.ops_bodies", fromlist=["x"])._join_lines(bpy.context, here)]
print("losses():", bodies.losses(sc, here, False))
bpy.ops.fresing.one_part_again("EXEC_DEFAULT", part=here.name); up()
print("after: split units", len(T.splits(sc)), "| joints:", [j.name for j in sc.fresing.joints], "| group My red parts:", sum(o.get(build.PROP_GROUP) == "My red" for o in build.iter_parts(sc)))
print("message:", sc.fresing.last_message)
