"""Task 0489: frame cost and window stop of the test drum (spiral and Lebus, built), the key counts, and (with a demo
file) the public demo. Run with FR_ROOT=<a checkout> to measure that checkout (before / after).
   ~/venv/bin/python tasks/0489/cost.py [demo.blend]"""
import os, sys, time, math
ROOT = os.environ.get("FR_ROOT") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")
os.environ.setdefault("FRESING_NO_USAGE", "1")
os.environ.setdefault("FRESING_NO_WELCOME", "1")
import bpy, addon_utils
import fresing_render
from fresing_render.blender import ops_import, spool, animation, cameras
WORK = os.environ.get("W489", "/tmp/claude-0/s/w489")
os.makedirs(WORK, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
ops_import.use_cache_root(os.path.join(WORK, "cache"))
print("root", ROOT, "version", fresing_render.bl_info.get("version") if hasattr(fresing_render, "bl_info") else "")


def fresh(step):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = os.path.join(WORK, "out")
    r = bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", step), quality="draft")
    assert r == {"FINISHED"}
    bpy.context.view_layer.update()
    return bpy.context.scene


def frame_cost(sc, frames=40, reps=3, f0=None):
    f0 = sc.frame_start if f0 is None else f0
    best = 1e9
    for _ in range(reps):
        t = time.perf_counter()
        for f in range(f0, f0 + frames):
            sc.frame_set(f)
        best = min(best, (time.perf_counter() - t) / frames * 1000)
    return best


def keys(sc):
    n = 0
    for ob in bpy.data.objects:
        ad = ob.animation_data
        if ad and ad.drivers:
            n = max([n] + [len(fc.keyframe_points) for fc in ad.drivers])
    return n


if len(sys.argv) > 1:
    bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
    sc = bpy.context.scene
    for sp in sc.fresing.spools:
        print("demo spool", sp.name, sp.kind, sp.groove, "keys", {k: len(v[0]) for k, v in spool.tables(sc, sp).items()})
    print("demo frame cost ms", [round(frame_cost(sc, 40, 3, f0), 2) for f0 in (sc.frame_start, (sc.frame_start + sc.frame_end) // 2)])
    sys.exit(0)

for groove in ("SPIRAL", "LEBUS"):
    sc = fresh("test_spool.step")
    made = spool.set_up_test_model(sc)
    sp = spool.find(sc, "Drum")
    if groove == "LEBUS":
        spool._STATE["path"].clear(); spool._STATE["poly"].clear()
        t = time.perf_counter(); sp.groove = "LEBUS"; bpy.context.view_layer.update()
        print("switch to Lebus (window stop) s", round(time.perf_counter() - t, 2))
    a = sc.fresing.animations[made["animation"]]
    sc.camera = cameras.add_camera(sc, "ISO", 35.0, "v")
    t = time.perf_counter(); animation.bake(sc, a); tb = time.perf_counter() - t
    path = spool.path_of(sc, sp)
    print("  drum table keys", {k: len(v[0]) for k, v in spool.tables(sc, sp).items()})
    from fresing_render.blender import joints
    print("  driver keys after thinning", {j.name: len(joints.table_of(j)[0]) for j in sc.fresing.joints
                                           if j.couple_table == "spool:Drum"})
    print(groove, "build s", round(tb, 2), "pieces", len(path.L0), "layers", path.layer_count, "max driver keys", keys(sc),
          "frame cost ms", [round(frame_cost(sc, 40, 3, f0), 2) for f0 in (1, 100, 150)])
    # a full drum: wind time of the core (the window stop's main part) for 8 layers
    from fresing_render.core import spool as S
    c = spool.core_spool(sc, sp)
    c.layers, c.r_max = 8, math.inf
    t = time.perf_counter(); p8 = S.wind(c); print("  wind 8 layers s", round(time.perf_counter() - t, 2), "pieces", len(p8.L0),
                                                 "total m", round(p8.total, 2))
