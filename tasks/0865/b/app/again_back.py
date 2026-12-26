"""0865b, repeated by the reviewer: split, copy, a joint only on the FIRST model's body, One part again pressed on the COPY."""
from common import *
import test_split_bodies as T, test_split_bodies_back as K
from fresing_render.blender import bodies, copy as CP, ops_bodies as OB
sc = T.imported(); K.split(sc); up(); CP.paste(sc, [build.model_roots(sc)[0]]); up()
sp = T.splits(sc); r0 = build.model_roots(sc)[0]; first = next(s for s in sp if build.model_root_of(s) == r0); copy_ = next(s for s in sp if build.model_root_of(s) != r0)
b = {x.get(build.PROP_NAME): x for x in bodies.body_parts(first, logic.Tree(sc))}
joints.create(sc, "ROTATE", [b["ARM"]], b["ARM"].matrix_world @ Vector((0.17, 0.08, 0.22)), Vector((0, 0, 1)), name="Work on the first"); up()
print("window on the first model:", OB._join_lines(bpy.context, first)[-1]); print("window on the copy     :", OB._join_lines(bpy.context, copy_)[-1])
bpy.ops.fresing.one_part_again("EXEC_DEFAULT", part=copy_.name); up()
print("after: joints", [j.name for j in sc.fresing.joints], "| message:", sc.fresing.last_message)
