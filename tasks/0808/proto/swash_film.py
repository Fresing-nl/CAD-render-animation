"""Study 0808, prototype 1: the swashplate as a film. python swash_film.py <out folder> -> swash.blend + swash_check.json"""
import sys

from app import *  # noqa: F401,F403
from app import GEO, Path, animation, bpy, json, joints, math, np, ob, swashplate, time, update
from scene_look import light

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
sc, w, links = swashplate()
s = sc.fresing
a = s.animations.add()
a.name = "Swashplate"
if hasattr(a, "fps"):
    a.fps = 24 if isinstance(a.fps, int) else a.fps


def step(kind, start, dur, **k):
    b = a.blocks.add()
    b.kind, b.start, b.duration = kind, start, dur
    for n, v in k.items():
        setattr(b, n, v)


step("MOTOR", 0.0, 7.5, joint="Rotor", speed_rpm=32.0)
step("JOINT", 0.8, 1.4, joint="Height", to_dist=0.036)
step("JOINT", 2.5, 1.2, joint="Height", to_dist=0.008)
step("JOINT", 4.0, 1.0, joint="Tilt X", to_angle=math.radians(10))
step("JOINT", 6.2, 1.0, joint="Tilt X", to_angle=0.0)
info = animation.bake(sc, a)
f_end = sc.frame_end
t = time.perf_counter()
stuck = w.keys(f_end)
ms = 1000 * (time.perf_counter() - t) / f_end
print("frames", f_end, "fps", sc.render.fps, "warnings", info["warnings"], "stuck", stuck, "ms a frame", round(ms, 2))
g = GEO["swash"]
sc.frame_set(1)
update()
# the points to measure in plain Blender: (object, point in its own coordinates) at the CAD places
pts, V = [], lambda o, p: [o.name, list(o.matrix_world.inverted() @ joints.Vector([1e-3 * c for c in p]))]
animation.clear_keys(sc)
for j in s.joints:
    joints.set_value(j, 0.0, use_limits=False)
update()
update()
for k in range(4):
    pts.append(["Pitch link %d" % (k + 1), V(ob(sc, "SWASH.TURNING RING"), g["link_a"][k]), V(ob(sc, "BLADE.%d" % (k + 1)), g["link_b"][k]),
                V(ob(sc, "PITCH LINK.%d" % (k + 1)), g["link_a"][k]), V(ob(sc, "PITCH LINK.%d" % (k + 1)), g["link_b"][k])])
for k in range(3):
    pts.append(["Actuator %d" % (k + 1), V(ob(sc, "HOUSING"), g["act_a"][k]), V(ob(sc, "SWASH.FIXED RING"), g["act_b"][k]),
                V(ob(sc, "ACTUATOR.%d.BARREL" % (k + 1)), g["act_a"][k]), V(ob(sc, "ACTUATOR.%d.ROD" % (k + 1)), g["act_b"][k])])
pts.append(["Scissor", V(ob(sc, "SWASH.TURNING RING"), g["sc_ring"]), V(ob(sc, "SCISSOR.LOWER"), g["sc_ring"]), None, None])
w.lp.v = {n: 0.0 for n in w.lp.order}
info = animation.bake(sc, a)
w.keys(f_end)
for j in s.joints:                                               # no arrows in the pictures
    j.frame.hide_viewport = True
light(sc, (1.75, -2.3, 1.75), (0, 0, 0.62), lens=46, floor=(0.0, 30))
sc.frame_set(1)
json.dump(dict(points=pts, frames=f_end, keys_ms_a_frame=ms, times=w.times), open(out / "swash_points.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=str(out / "swash.blend"), compress=True)
