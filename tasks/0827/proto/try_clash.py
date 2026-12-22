"""A gear pair turning in an animation, through the app's own Build and clash check: try_clash.py <out json>"""
import json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.abspath(os.path.join(HERE, "..", "..", "..")), HERE]
import bpy, addon_utils
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles", default_set=True)
import fresing_render; fresing_render.register()
from fresing_render.blender import animation, clash, tour, workspaces
import lib
sc = bpy.context.scene; workspaces.use_all(sc); R = {}
for text in ("m4 24:48", "m10 12:35"):
    s = lib.KINDS["gears"].read(text, lib.KINDS["gears"].start)[0]; r = lib.make(sc, "gears", s, joints=True); bpy.context.view_layer.update()
    j = next(x for x in sc.fresing.joints if x.name.endswith("gear 1"))
    a = sc.fresing.animations.add(); a.name, a.tail, a.fps = "Turn", 0.0, "25"
    tour._joint_step(a, j.name, 0.0, 1.0, math.radians(45)); sc.fresing.animations_index = len(sc.fresing.animations) - 1
    animation.bake(sc, a); t = time.perf_counter(); clash.check(sc)
    R[text] = dict(rows=[(x.kind, x.label_a, x.label_b, round(x.depth * 1000, 3)) for x in sc.fresing.clash.rows], s=round(time.perf_counter() - t, 2), frames=sc.frame_end)
    g2 = lib.objects(r)["Gear 2/Gear"]; e = []
    for f in (sc.frame_start, sc.frame_end): sc.frame_set(f); e.append(math.degrees(g2.matrix_world.to_euler().z))
    R[text]["gear 2 turned over the film (deg)"] = round(e[1] - e[0], 3)
    animation.clear_keys(sc)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    sc.fresing.joints.clear(); sc.fresing.animations.clear()
print("RESULT", json.dumps(R)); json.dump(R, open(sys.argv[1], "w"), indent=1)
