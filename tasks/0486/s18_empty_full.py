from h import *
from fresing_render.blender import spool, paths, joints, animation, cameras
from fresing_render.core import spool as S
sc = fresh("test_spool.step"); made = spool.set_up_test_model(sc)
a = sc.fresing.animations[made["animation"]]; sc.camera = cameras.add_camera(sc, "ISO", 35.0, "v")
def look(tag):
    info = animation.bake(sc, a)
    rows = []
    for f in (1, 100, 201):
        sc.frame_set(f); upd()
        sp = spool.find(sc, "Drum"); it = paths.find(sc, sp.cable)
        P = np.asarray(paths.shape_now(sc, it), float)
        F = np.asarray(spool.frame_cad(sc, sp, {}), float)
        loc = np.linalg.inv(F) @ np.r_[P[0], 1]
        rows.append((f, round(spool.payout(sc, sp), 2), round(math.hypot(loc[0], loc[1]) * 1000, 1), round(loc[2] * 1000, 1),
                     spool.status(sc, sp, write=False)[0][:60]))
    print(tag, "| Build warnings:", info["warnings"][:2])
    for r in rows: print("    frame, payout, cable start r mm, a mm, status:", r)
sp = spool.find(sc, "Drum"); sp.wound = 2.0; upd(); look("wound 2 m, pays out 6 m")
sp = spool.find(sc, "Drum"); sp.wound = 0.0; upd(); look("wound 0 m, pays out 6 m")
cap = spool.path_of(sc, spool.find(sc, "Drum")).total
sp = spool.find(sc, "Drum"); sp.wound = cap; upd()
for blk in a.blocks:
    if blk.kind == "MOTOR" and blk.joint == paths.find(sc, sp.cable).joint:
        blk.speed_mmin = -abs(blk.speed_mmin)
look(f"full ({cap:.1f} m), hauls in 6 m")
