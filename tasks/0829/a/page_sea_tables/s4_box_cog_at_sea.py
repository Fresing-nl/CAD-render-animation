"""0829a: Load > Box made while the ship moves: where is its centre of gravity? Run: ~/venv/bin/python s4_box_cog_at_sea.py"""
import os, sys, tempfile
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
import numpy as np, bpy, fresing_render
fresing_render.register()
import test_lifting_rigging as T, test_lifting_at_sea as A
T.OUT = tempfile.mkdtemp()
from fresing_render.blender import lifting as BL, lifting_rig as RG
from mathutils import Vector
SIZE = (4.0, 2.0, 1.0)
def go(on, frame=37, rough=True):
    sc = T._new(step=None); c = T._crane(sc, "AT-100", (1.0, 12.0, 0.0))
    if on:
        A.sea_on(sc, "SEA"); sc.fresing.sea_state = "ROUGH" if rough else "CALM"; A.update(); sc.frame_set(frame); A.update()
    A.update(); sc.cursor.location = ((A.ship(sc) if on else np.eye(4)) @ np.array([6.0, 0, 0, 1]))[:3]
    print("  button:", bpy.ops.fresing.lifting_box("EXEC_DEFAULT", size=SIZE, mass=10.0))
    ld = BL.active_load(sc)
    sc.frame_set(1); A.update(); sc.frame_set(frame); A.update()
    b = ld.box; bb = np.array(b.bound_box); mid = (bb.min(0) + bb.max(0)) / 2
    cog = np.array(b.matrix_world.inverted() @ Vector(tuple(BL.cog_world(ld))))
    print(("  at sea" if on else "  still"), "frame", frame, "box", np.round(np.ptp(bb, axis=0), 2), "CoG from the box's middle (its own axes, mm):", np.round((cog - mid) * 1000, 1), "shown as set by hand:", BL.cog_by_hand(ld))
    top = bb.max(0)[2]; x, y = np.ptp(bb, axis=0)[:2] / 2
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)): RG.add_point(sc, ld, b, np.array(b.matrix_world @ Vector((mid[0] + sx * x, mid[1] + sy * y, top))))
    ld.leg_length = 6.0 if SIZE[0] < 10 else 9.0
    print("  ", bpy.ops.fresing.lifting_hook_above("EXEC_DEFAULT"), bpy.ops.fresing.lifting_hang("EXEC_DEFAULT"))
    r = RG.result(ld)
    print("   hung: tilt", round(r["tilt"], 2), "deg; legs t:", [round(l["force"] / 9.80665 / 1000, 2) for l in r["legs"]], "checks:", [(k["check"], k.get("status")) for k in r["checks"]])
for a in ((False,), (True, 37), (True, 90), (True, 37, False)): print(a); go(*a)
print("a 12 m x 2 m x 4 m box, frame 37:"); SIZE = (12.0, 2.0, 4.0); go(True, 37)
