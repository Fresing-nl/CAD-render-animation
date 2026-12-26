from h import *
from fresing_render.blender import spool
start()
for fn, setup in (("/tmp/claude-0/s/demo/made/Demo é/9.9.9/Vessel in a wind park 9.9.9.blend", None), ("test_spool.step", "spool"), ("test_spool.step", "lebus")):
    if setup is None:
        bpy.ops.wm.open_mainfile(filepath=fn); sc = bpy.context.scene
    else:
        sc = fresh(fn); spool.set_up_test_model(sc)
        if setup == "lebus":
            spool.find(sc, "Drum").groove = "LEBUS"; upd()
    rows = []
    for ob in list(bpy.data.objects):
        ad = ob.animation_data
        if ad and ad.drivers:
            for fc in ad.drivers:
                if len(fc.keyframe_points) > 50:
                    rows.append((ob.name[:40], fc.data_path, len(fc.keyframe_points)))
    print(os.path.basename(fn), setup, "driver F-curves with >50 keys:", rows)
