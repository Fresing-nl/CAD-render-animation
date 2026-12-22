"""One part again after the user did as the split's window says ('pick one of its bodies again' as the workpiece); a body
moved by hand; a body hidden / left out; a joint not at 0 and a built animation on the way."""
from common import *
import test_split_bodies as T
from fresing_render.blender import bodies, ops_bodies, machining, gcode
fresh(T.A); sc = T.imported()
bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=T.named(sc, T.UNIT).name)
col = T.named(sc, "COLUMN"); machining.set_workpiece(sc, col)
arm = T.named(sc, "ARM"); arm.location.z += 0.05; up()
sen = T.named(sc, "CYL ROD"); logic.set_hidden(sen, True)
print("workpiece:", machining.workpiece(sc).name, "| arm lifted 50 mm by hand")
from fresing_render.blender import screens
base = T.named(sc, "BASE")
def scr(): return [it.name for me in bpy.data.meshes for it in me.fresing_screens] 
f = T.cad_face_at(base, (0.08, 0.03, 0.02), (0, 0, 1))
try: screens.add(base, f, (0.08, 0.03, 0.02), (0, 0, 1)); print("screen on BASE:", scr())
except ValueError as e: print("screen:", e)
a = T.splits(sc)[0]
print("window:", ops_bodies._join_lines(bpy.context, a)[-1])
bpy.ops.fresing.one_part_again("EXEC_DEFAULT", part=a.name)
print("screens after:", len(T.named(sc, T.UNIT).data.fresing_screens)); print("after: workpiece", machining.workpiece(sc), "| message:", sc.fresing.last_message, "| notes:", [t.text for t in sc.fresing.report_notes])
print("--- joint at 100 mm, animation built, then split")
sc = T.imported(); u = T.named(sc, T.UNIT)
joints.create(sc, "SLIDE", [u], Vector((0,0,0)), Vector((0,1,0)), name="S")
joints.set_value(joints.find(sc, "S"), 0.1); up()
y = u.matrix_world.translation.y
print("invoke lines mention build?", [l for l in ops_bodies._split_lines(bpy.context, u) if "anim" in l.lower() or "Build" in l])
an = sc.fresing.animations.add(); an.name="A"; b = an.blocks.add(); b.kind="JOINT"; sc.fresing.animations_index=0
try: b.joint="S"
except Exception as e: print(e)
b.value_to = 0.2 if hasattr(b,"value_to") else 0
print("build", bpy.ops.fresing.anim_build() if hasattr(bpy.ops.fresing,"anim_build") else [x for x in dir(bpy.ops.fresing) if "anim" in x][:20])
print("keys", animation.has_keys(sc))
bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=T.named(sc, T.UNIT).name); up()
s0 = T.splits(sc)[0]; print("y before", round(y,4), "after", round(s0.matrix_world.translation.y,4), "value", joints.get_value(joints.find(sc,"S")), "keys", animation.has_keys(sc), "steps", len(sc.fresing.animations[0].blocks))
print("message", sc.fresing.last_message, [t.text for t in sc.fresing.report_notes])
