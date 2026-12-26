"""0865a: where the let-go end comes down: the drawn line at a few frames, still sea / rough sea.
Run: ~/venv/bin/python landing.py <base.blend> [variant]"""
import sys
from se import *
sc = opened(); v = sys.argv[2] if len(sys.argv) > 2 else "same"
globals()["v_" + v](sc); bpy.context.view_layer.update()
animation.clear_keys(sc); animation.bake(sc, sc.fresing.animations[0])
print("==", v, "sea_dir", np.array(L.cable(sc).sea_dir), "sea_start", np.array(L.cable(sc).sea_start))
for f in (300, 509, 510, 511, 512, 515, 520, 530, 560, 600, 651):
    sc.frame_set(f); bpy.context.view_layer.update()
    l = drawn_line(sc); q = L.part(sc, "QUADRANT").matrix_world.translation
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))]
    at = [np.array([np.interp(m, s, l[:, i]) for i in range(3)]) for m in (0, 2, 5, 10, 20, 40)]
    print(f, "quadrant", np.array(q), "| line at 0,2,5,10,20,40 m:", *[a.round(2) for a in at])
sys.stdout.flush(); os._exit(0)
