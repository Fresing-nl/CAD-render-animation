"""0778: motion checks that say a fault where there is none, and "fine" where the film asks too much."""
from _env import *
from fresing_render.blender import states
def fresh():
    sc = make("crane"); s = sc.fresing
    while len(s.animations): s.animations.remove(0)
    while len(s.lead_motions): s.lead_motions.remove(0)
    return sc
def anim(sc, name, *blocks):
    a = sc.fresing.animations.add(); a.name = name
    t = 0
    for kw in blocks:
        b = a.blocks.add(); b.start_rule = "FIXED" if "FIXED" in b.bl_rna.properties["start_rule"].enum_items else b.start_rule
        b.start = t; b.duration = 2; t += 2
        for k, v in kw.items(): setattr(b, k, v)
    return a
def run(sc, name="Boom", kind="joint", ids=None):
    RM.forget() if hasattr(RM, "forget") else None
    return [x for x in says(RM.checks(sc, {"kind": kind, "name": name})) if ids is None or any(i in x for i in ids)]
def boom_z(sc, deg):
    joints.set_value(sc.fresing.joints["Boom"], rad(deg)); bpy.context.view_layer.update()
    return round(max(o.matrix_world.translation.z for o in sc.objects if "TROLLEY" in o.name.upper()),3)

head("M1 'Boom goes down' after a Go to pose step (pose = 35 deg up). The film really lowers the boom")
sc = fresh(); print("trolley z at 0/10/35 deg", boom_z(sc,0), boom_z(sc,10), boom_z(sc,35))
states.save_pose(sc, "High"); joints.set_value(sc.fresing.joints["Boom"], 0.0); bpy.context.view_layer.update()
anim(sc, "Film", dict(kind="POSE", pose="High", name=""), dict(kind="JOINT", joint="Boom", name="Boom goes down", use_from=True, to_angle=rad(10)))
print(*run(sc, ids=["way_round"]), sep="\n")
w = animation.bake(sc, sc.fresing.animations[0])
for f in (1, 51, 101): sc.frame_set(f); print("  frame", f, "boom", round(math.degrees(joints.get_value(sc.fresing.joints["Boom"])),1))
animation.clear_keys(sc)

head("M1b the same with the joint standing at 35 deg now (no pose): first step 'Boom goes down' to 10")
sc = fresh(); joints.set_value(sc.fresing.joints["Boom"], rad(35)); bpy.context.view_layer.update()
anim(sc, "Film", dict(kind="JOINT", joint="Boom", name="Boom goes down", use_from=True, to_angle=rad(10)))
print(*run(sc, ids=["way_round"]), sep="\n")

head("M1c after a lead motion step")
sc = fresh(); lm = sc.fresing.lead_motions.add(); lm.name = "Lift"; r = lm.rows.add(); r.joint = "Boom"; r.v0 = 0; r.v1 = rad(35)
anim(sc, "Film", dict(kind="LEAD", lead="Lift", name="x", lead_to=100.0), dict(kind="JOINT", joint="Boom", name="Boom goes down", use_from=True, to_angle=rad(10)))
print(*run(sc, ids=["way_round"]), sep="\n")

head("M2 a pose step moves the boom while a Move joint step moves it too: is 'against each other' said?")
sc = fresh(); joints.set_value(sc.fresing.joints["Boom"], rad(35)); states.save_pose(sc, "High"); joints.set_value(sc.fresing.joints["Boom"], 0.0)
a = anim(sc, "Film", dict(kind="POSE", pose="High"), dict(kind="JOINT", joint="Boom", use_from=True, to_angle=rad(10)))
a.blocks[1].start = 0.0
print(*run(sc, ids=["against"]) or ["(nothing said about 'against')"], sep="\n")
print("step:", *says(RM.checks(sc, {"kind":"step","name":"x","anim":"Film","index":0})), sep="\n")

head("M3 a saved pose past the limits: asked 60 deg, limit now 20: Build clamps it")
sc = fresh(); j = sc.fresing.joints["Boom"]; joints.set_value(j, rad(35)); states.save_pose(sc, "High"); joints.set_value(j, 0.0); j.rot_max = rad(20)
anim(sc, "Film", dict(kind="POSE", pose="High", name=""))
print(*run(sc, ids=["limits"]), sep="\n"); print("step:", *says(RM.checks(sc, {"kind":"step","name":"x","anim":"Film","index":0})), sep="\n")
print("build warnings", animation.bake(sc, sc.fresing.animations[0])); animation.clear_keys(sc)
