"""0865b: Split into its bodies used together with Use this set-up on, model update, copy, One part again, save + reopen."""
from common import *
import test_split_bodies as T, test_split_bodies_back as K
from fresing_render.blender import bodies, faces, same_setup, copy as CP, decals, ops_bodies
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles", default_set=True)
def lab(o): return o.get(build.PROP_NAME)
def jrows(sc): return [(j.name, sorted(lab(o) for o in joints.members(j)), [round(v, 3) for v in j.frame.matrix_world.translation], j.follows) for j in sc.fresing.joints]
def look(sc): return [K.look(u) for u in ([o for o in T.splits(sc)] or K.units(sc))]
sc = T.imported(); up(); was = look(sc)
K.split(sc); up(); sp = T.splits(sc); print("bodies", T.kids(sp[0]))
def body(sc, k, name): return next(b for b in bodies.body_parts(T.splits(sc)[k], logic.Tree(sc)) if lab(b) == name)
arm = body(sc, 0, "ARM"); c = arm.matrix_world @ Vector((0.17, 0.08, 0.22))
joints.create(sc, "ROTATE", [arm], c, Vector((0, 0, 1)), name="Arm"); up()
barrel, rod = body(sc, 0, "CYL BARREL"), body(sc, 0, "CYL ROD")
f = same_setup.find(sc, sp[0]); print("1. find on the split part:", [d["label"] for d in f["same"]], f["not_same"], f["busy"], f.get("why"))
r = same_setup.apply(sc, sp[0], [d["name"] for d in f["same"]]); print("   put on:", same_setup.summary(r)); up(); print("  ", jrows(sc))
K.assign(sc, [body(sc, 1, "ARM")], "My green", "#00FF00"); print("   groups", [b.get(build.PROP_GROUP) for b in (body(sc, 0, "ARM"), body(sc, 1, "ARM"))])
print("2. update to revision B"); T.updated(sc, D + "test_bodies_b.step"); up(); print("  ", jrows(sc)); print("   groups", [b.get(build.PROP_GROUP) for b in (body(sc, 0, "ARM"), body(sc, 1, "ARM"))])
for j in sc.fresing.joints: joints.set_value(j, math.radians(30))
up(); a = [np.array(body(sc, k, "ARM").matrix_world.translation) - np.array(T.splits(sc)[k].matrix_world.translation) for k in (0, 1)]; print("   both arms at 30 deg, seen from their unit:", [np.round(x, 4).tolist() for x in a])
for j in sc.fresing.joints: joints.set_value(j, 0)
up(); print("3. copy the model (Ctrl+C / V)"); root = build.model_roots(sc)[0]; p = CP.paste(sc, [root]); up(); print("   splits", len(T.splits(sc)), "joints", len(sc.fresing.joints), [b.get(build.PROP_GROUP) for s_ in T.splits(sc) for b in bodies.body_parts(s_, logic.Tree(sc)) if lab(b) == "ARM"])
P = tempfile.mkdtemp() + "/x.blend"; bpy.ops.wm.save_as_mainfile(filepath=P); bpy.ops.wm.open_mainfile(filepath=P); sc = bpy.context.scene; up()
print("4. saved, opened. window before One part again:"); [print("     ", x) for x in K.window(sc)]
bpy.ops.fresing.one_part_again("EXEC_DEFAULT", part=T.splits(sc)[0].name); up(); print("   message:", sc.fresing.last_message); print("   splits left", len(T.splits(sc)), "joints", jrows(sc)); u = [o for o in build.iter_parts(sc) if lab(o) == T.UNIT]; print("   units", len(u), "groups", [o.get(build.PROP_GROUP) for o in u], "report", [n.text for n in sc.fresing.report_notes])
