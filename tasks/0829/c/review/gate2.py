"""0777: a tried value that leaves the project past the gate: Copy made before the try; a second scene that shares the objects."""
from _env import *
from fresing_render.blender import clip_file, copy as cp
from fresing_render.core import clip_file as cc
clipdir = tempfile.mkdtemp(dir=TMP); cc.folder = lambda: clipdir
head("G1 Ctrl+C the model, then try a value, then open another project and Paste")
sc = make("crane", name="a"); root = logic.model_roots(sc)[0] if hasattr(logic,"model_roots") else next(o for o in sc.objects if o.get("fr_root") or (o.parent is None and o.type=="EMPTY" and o.get("fr_uid")))
print("  copy:", bpy.ops.fresing.copy(names=root.name))
while len(sc.fresing.schemes): sc.fresing.schemes.remove(0)      # (they stop every Paste into another project: bycatch.py)
j = sc.fresing.joints["Boom"]; old = j.rot_max; print("  Boom highest", round(math.degrees(old),1))
RT.open_try(sc, "joint", j, "rot_max", rad(80)); print("  try open:", RT.blocked(sc)[:120]); print("  Copy now:", bpy.ops.fresing.copy(names=root.name))
sc2 = None
bpy.ops.wm.read_homefile(use_empty=True, load_ui=False); sc2 = bpy.context.scene; workspaces.use_all(sc2)
print("  paste into a new project:", bpy.ops.fresing.paste(open_place=False))
for x in sc2.fresing.joints: print("  pasted", x.name, "highest", round(math.degrees(x.rot_max),1), "| a try open here:", repr(RT.blocked(sc2)))

head("G2 a try on an axis; a second scene (Linked Copy) shows the same objects")
sc = make("crane", name="b"); bpy.ops.scene.new(type="LINK_COPY"); B = bpy.context.scene
A = next(s for s in bpy.data.scenes if s != B); bpy.context.window.scene = A if bpy.context.window else A
j = A.fresing.joints["Trolley"]; print("  frame shared:", j.frame.name in B.objects)
old = [round(x, 4) for r in j.frame.matrix_world for x in r]
RT.open_try(A, "joint", j, "flip", True); bpy.context.view_layer.update()
print("  try in A:", RT.blocked(A)[:100]); print("  blocked(B):", repr(RT.blocked(B)), "| the shared frame turned round in B:", old != [round(x, 4) for r in B.objects[j.frame.name].matrix_world for x in r])
