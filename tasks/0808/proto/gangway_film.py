"""Study 0808, prototype 2: a platform on six cylinders keeps a gangway still while the ship moves (the app's own vessel
motion). python gangway_film.py <out> [sea state]  -> gangway.blend + gangway_points.json
No solver runs here: the platform is marked "Still" (today's app), six cylinders with ball ends follow by themselves."""
import sys

from app import *  # noqa: F401,F403
from app import GEO, MODELS, Path, Vector, animation, ball_cylinder, ballfit, bpy, build, fresh, joints, json, math, np, ob, time, update
from fresing_render.blender import vessel_motion
from scene_look import light

out, sea = Path(sys.argv[1]), (sys.argv[2:] or ["CALM"])[0]
out.mkdir(parents=True, exist_ok=True)
sc = fresh(MODELS / "gangway_ship.step")
assert bpy.ops.fresing.import_step(filepath=str(MODELS / "landing.step"), quality="normal") == {"FINISHED"}
s, g = sc.fresing, GEO["gangway"]
parts = {o[build.PROP_NAME]: o for o in build.iter_parts(sc)}
t = time.perf_counter()
cyl = []
for k in range(1, 7):
    ba, ro = parts[f"LEG.{k}.BARREL"], parts[f"LEG.{k}.ROD"]
    others = [p for n, p in parts.items() if n in ("GANGWAY.BASE", "PLATFORM")]
    ea = [e for e in ballfit.ends(ba, others) if e[2] is not None][0]
    eb = [e for e in ballfit.ends(ro, others) if e[2] is not None][0]
    cyl.append(ball_cylinder(sc, f"Leg {k}", ba, ro, Vector(ea[0]), build.logical_parent(ea[2]), Vector(eb[0]), build.logical_parent(eb[2])))
print("six cylinders found and made: %.2f s" % (time.perf_counter() - t))
V = lambda o, p: [o.name, list(o.matrix_world.inverted() @ Vector([1e-3 * c for c in p]))]            # noqa: E731
pts = [[f"Leg {k + 1}", V(parts["GANGWAY.BASE"], g["A"][k]), V(parts["PLATFORM"], g["B"][k]), V(parts[f"LEG.{k + 1}.BARREL"], g["A"][k]),
        V(parts[f"LEG.{k + 1}.ROD"], g["B"][k])] for k in range(6)]
tip = V(parts["GANGWAY"], g["tip"])
tip0 = Vector([1e-3 * c for c in g["tip"]])
s.background, s.sea_state = "SEA", sea
s.vessel.heading = "BEAM"
s.vessel.strength = float((sys.argv[3:] or [100])[0])
s.vessel.enabled = True
update()
t = time.perf_counter()
vessel_motion.add_marks(sc, [ob(sc, "PLATFORM.ASM"), ob(sc, "LANDING")], "STILL")
print("marks: %.2f s" % (time.perf_counter() - t), vessel_motion.words(sc))
a = s.animations.add()
a.name, a.fps = "Gangway", "25"
joints.create(sc, "ROTATE", [ob(sc, "GANGWAY.ASM")], Vector((9.0, 0, 5.0)), Vector((0, 0, 1)), name="Gangway slew", base=ob(sc, "PLATFORM.ASM"))
for v0, start, dur in ((-60, 1.0, 2.5), (0, 7.0, 0.6)):           # swings out, then rests on the landing while the ship moves on
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.use_from, b.from_angle, b.to_angle = "JOINT", "Gangway slew", start, dur, True, math.radians(v0), 0.0
info = animation.bake(sc, a)
n = sc.frame_end
print("frames", n, info["warnings"])
LA = np.array([math.dist(p, q) for p, q in zip(g["A"], g["B"])])
t, ls, tips, hull = time.perf_counter(), [], [], []
at = lambda dg, p: bpy.data.objects[p[0]].evaluated_get(dg).matrix_world @ Vector(p[1])                # noqa: E731
for f in range(1, n + 1):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ls.append([(at(dg, p[1]) - at(dg, p[2])).length * 1e3 for p in pts])
    tips.append((at(dg, tip) - tip0).length * 1e3 if f >= 90 else 0.0)
    hull.append(list(parts["HULL"].evaluated_get(dg).matrix_world.to_euler())[:2] + [parts["GANGWAY.BASE"].evaluated_get(dg).matrix_world.translation.z])
ls = np.array(ls) - LA
print("ms a frame %.1f" % (1000 * (time.perf_counter() - t) / n))
print("tip moves at most %.4f mm; legs in/out mm:" % max(tips), ls.min(0).round(0), ls.max(0).round(0))
STROKE = 900.0                                                   # each leg: 900 mm in and 900 mm out from the drawing
late = np.argwhere(np.abs(ls) > STROKE)
if len(late):
    f, k = late[0]
    m = np.unravel_index(np.abs(ls).argmax(), ls.shape)
    print(f"REFUSED: 'Leg {k + 1}' runs out of stroke at {f / 25:.1f} s. The worst is 'Leg {m[1] + 1}' at {m[0] / 25:.1f} s: it needs "
          f"{abs(ls[m]):.0f} mm, it has {STROKE:.0f} mm. In this sea the platform cannot stay still.")
else:
    print("every leg stays inside its stroke; the nearest has %.0f mm left" % (STROKE - np.abs(ls).max()))
h = np.array(hull)
print("ship: roll %.2f..%.2f deg, pitch %.2f..%.2f, base height %.0f mm in all" % (*np.degrees([h[:, 0].min(), h[:, 0].max(), h[:, 1].min(), h[:, 1].max()]), 1000 * np.ptp(h[:, 2])))
# what a build would say: the whole motion against the stroke, from the ship's motion alone (no frames stepped)
for j in s.joints:
    j.frame.hide_viewport = True
light(sc, (31, 17.5, 11.5), (5.0, 3.6, 3.2), lens=34, look="SUN")
json.dump(dict(points=pts, frames=n, tip=tip, tip0=list(tip0)), open(out / "gangway_points.json", "w"))
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out / "gangway.blend"), compress=True)
sc.render.resolution_percentage = 60
sc.render.filepath = str(out / "try.png")
bpy.ops.render.render(write_still=True)
