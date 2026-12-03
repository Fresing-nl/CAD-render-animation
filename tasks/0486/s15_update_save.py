from h import *
from fresing_render.blender import spool, paths, joints, animation, cameras, build
from fresing_render.core import spool as S
sc = fresh("test_spool.step"); made = spool.set_up_test_model(sc)
sp = spool.find(sc, "Drum"); sp.groove = "LEBUS"; sp.wound = 120.0; upd()
a = sc.fresing.animations[made["animation"]]; sc.camera = cameras.add_camera(sc, "ISO", 35.0, "v")
animation.bake(sc, a)

def snap(tag):
    out = {}
    for f in (1, 90, 180):
        sc.frame_set(f); upd()
        for n in ("Drum", "Carousel"):
            sp_ = spool.find(sc, n); it = paths.find(sc, sp_.cable)
            P = np.asarray(paths.shape_now(sc, it), float)
            out[(f, n)] = (P, joints.get_value(joints.find(sc, sp_.joint)), sp_.groove, round(sp_.wound, 3), sp_.layer,
                           [fl.joint for fl in sp_.followers], sp_.problem)
    return out

def cmp(A, B, tag):
    worst = 0.0; diffs = []
    for k in A:
        pa, pb = A[k][0], B.get(k, (None,))[0]
        if pb is None or pa.shape != pb.shape:
            diffs.append(f"{k}: shape {None if pb is None else pb.shape} vs {pa.shape}"); continue
        worst = max(worst, float(np.abs(pa - pb).max()))
        if A[k][1:] != B[k][1:] and abs(A[k][1] - B[k][1]) > 1e-6 or A[k][2:] != B[k][2:]:
            diffs.append(f"{k}: {A[k][1:]} vs {B[k][1:]}")
    print(f"{tag}: cable shape worst {worst*1000:.4f} mm; other differences: {diffs[:4]}", flush=True)

A = snap("before")
print("frame cost before (ms):", round(frame_cost(sc), 2))
root = build.model_roots(sc)[0]
t = time.perf_counter()
r = bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_spool.step"), quality="draft", update_root=root.name)
print("model update (same file):", r, round(time.perf_counter() - t, 2), "s;", sc.fresing.last_message[:160])
upd()
print("built after the update? drum at frame 90:", (sc.frame_set(90), joints.get_value(joints.find(sc, spool.find(sc, "Drum").joint)))[1])
animation.bake(sc, sc.fresing.animations[made["animation"]])
B = snap("after update"); cmp(A, B, "after a model update to the same file + Build again")
print("frame cost after update (ms):", round(frame_cost(sc), 2))
fn = os.path.join(WORK, "drum saved é.blend")
bpy.ops.wm.save_as_mainfile(filepath=fn)
bpy.ops.wm.open_mainfile(filepath=fn); sc = bpy.context.scene
C = snap("reopened"); cmp(A, C, "after save and reopen")
print("frame cost after reopen (ms):", round(frame_cost(sc), 2))
print("status after reopen:", [spool.status(sc, s_)[0][:60] for s_ in sc.fresing.spools])
