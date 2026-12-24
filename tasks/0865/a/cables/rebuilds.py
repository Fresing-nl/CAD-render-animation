"""0865a: is the second end's film the same however it was built? A fresh Build against: built again from a project saved
at a late frame (what the render queue does), and the sea switched on / changed / off AFTER Build (0845a's re-bake).
Run: ~/venv/bin/python rebuilds.py <base.blend> <tmp folder> <part: queue | sea | type>"""
import sys
from se import *
def pts():
    r = GOT["r"]; return np.array(r["points"]) * r["scale"]
def fresh(sc):
    animation.clear_keys(sc, forget=True); GOT.clear(); animation.bake(sc, sc.fresing.animations[0]); return pts()
def differ(name, A, B, sc=None):
    if A.shape != B.shape:
        n = min(len(A), len(B)); d = [far(A[f], B[f]) for f in range(0, n, 10)]
        print(f"{name}: shapes {A.shape} {B.shape}; line apart {max(d):.4f} m at frame {int(np.argmax(d))*10+1}")
    else:
        d = np.linalg.norm(A - B, axis=2).max(axis=1); print(f"{name}: points apart at most {d.max():.5f} m (frame {int(d.argmax())+1})")
W, part = sys.argv[2], sys.argv[3]
def sample(sc):
    out = {}
    for f in range(1, sc.frame_end + 1, 50):
        sc.frame_set(f); bpy.context.view_layer.update()
        out[f] = (drawn_line(sc), {j.name: joints.get_value(j) for j in sc.fresing.joints})
    return out
def cmp(name, a, b):
    w = max((far(a[f][0], b[f][0]), f) for f in a)
    j = max((abs(a[f][1][k] - b[f][1][k]), k, f) for f in a for k in a[f][1])
    print(f"{name}: drawn line apart {w[0]:.4f} m (frame {w[1]}); worst joint {j}")
if part == "queue":
    sc = opened(); v_sea(sc); A = fresh(sc); a = sample(sc)
    sc.frame_set(620); p = os.path.join(W, "late.blend"); bpy.ops.wm.save_as_mainfile(filepath=p, copy=True)
    bpy.ops.wm.open_mainfile(filepath=p); sc = bpy.context.scene; sc.frame_set(620)
    b = sample(sc); cmp("saved at frame 620, opened, played", a, b)
    sc.frame_set(620); GOT.clear(); animation.bake(sc, sc.fresing.animations[0]); differ("… built again at frame 620 without Stop", A, pts()); cmp("   sampled", a, sample(sc))
    animation.clear_keys(sc); differ("… Stop, Build", A, fresh(sc)); cmp("   sampled", a, sample(sc))
if part == "sea":
    sc = opened(); v_sea(sc); bpy.context.view_layer.update(); fresh(sc); want = sample(sc)
    sc = opened(); fresh(sc); still = sample(sc); sc.frame_set(560)
    sc.fresing.vessel.strength = 100.0; sc.fresing.vessel.enabled = True; bpy.context.view_layer.update()
    print("re-bake asked:", paths.needs_motion(sc)); cmp("sea switched on after Build against built at sea", want, sample(sc))
    sc.frame_set(300); sc.fresing.vessel.enabled = False; bpy.context.view_layer.update(); cmp("… and off again against the still Build", still, sample(sc))
if part == "type":
    f = lambda sc: setattr(sc.fresing.sea, "kind" if hasattr(sc.fresing.sea, "kind") else "type", sys.argv[4])
    print([p.identifier for p in bpy.context.scene.fresing.sea.bl_rna.properties][:12])
    sc = opened(); v_sea(sc); f(sc); bpy.context.view_layer.update(); fresh(sc); want = sample(sc)
    sc = opened(); v_sea(sc); fresh(sc); sc.frame_set(560); f(sc); bpy.context.view_layer.update()
    cmp("ocean type changed after Build against built with it", want, sample(sc))
sys.stdout.flush(); os._exit(0)
