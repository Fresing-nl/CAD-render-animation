"""0865b: a split part + looks from words + a paint scheme, model update, One part again, save + reopen."""
from common import *
import test_split_bodies as T, test_split_bodies_back as K
from fresing_render.blender import bodies, ops_looks_words as OW, review_marks as RM, review_things as RV, copy as CP
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles", default_set=True)
def lab(o): return o.get(build.PROP_NAME)
def col(o):
    g = logic.group_by_name(bpy.context.scene, o.get(build.PROP_GROUP, "")) if hasattr(logic, "group_by_name") else next((g for g in bpy.context.scene.fresing.groups if g.name == o.get(build.PROP_GROUP)), None)
    return (o.get(build.PROP_GROUP), g and str(g.color))
def show(sc, t): up(); print(t); [print("    unit", k, {lab(b): col(b) for b in bodies.body_parts(u, logic.Tree(sc))}) for k, u in enumerate(T.splits(sc))]; [print("    whole", lab(u), col(u)) for u in K.units(sc) if not T.splits(sc)]
sc = T.imported(); up(); K.split(sc); show(sc, "split")
r = OW.apply_words(sc, "arm red, cylinder barrel blue"); print("words:", r["lines"], r["problems"], r["notes"]); show(sc, "after the words")
T.updated(sc, D + "test_bodies_b.step"); show(sc, "after the update to B")
print("window:", K.window(sc))
bpy.ops.fresing.one_part_again("EXEC_DEFAULT", part=T.splits(sc)[0].name); show(sc, "One part again"); print("   message", sc.fresing.last_message)
K.split(sc); show(sc, "split again")
P = tempfile.mkdtemp() + "/x.blend"; bpy.ops.wm.save_as_mainfile(filepath=P); bpy.ops.wm.open_mainfile(filepath=P); sc = bpy.context.scene; show(sc, "saved + opened")
