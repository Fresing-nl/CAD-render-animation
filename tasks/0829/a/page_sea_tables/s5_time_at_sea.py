"""0829a: what the live check rows cost while the ship moves (each frame a new place) against a still ship. Run: ~/venv/bin/python s5_time_at_sea.py"""
import os, sys, tempfile, time
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
import bpy, fresing_render; fresing_render.register()
import test_lifting_rigging as T, test_lifting_at_sea as A; T.OUT = tempfile.mkdtemp()
from fresing_render.blender import lifting_rig as RG, lifting_path as LP
sc = T._new(); c = T._crane(sc); ld = T._skid(sc); T._above(sc, c, ld); RG.hang(sc, c, ld); A.update()
def run(tag):
    t = []
    for f in range(1, 21):
        sc.frame_set(f); A.update(); a = time.thread_time(); LP.live_rows(sc, c, ld); t.append((time.thread_time() - a) * 1000)
    t.sort(); print(f"{tag}: rows of the panel per frame, median {t[10]:.1f} ms, worst {t[-1]:.1f} ms (this thread's processor time, {len(sc.objects)} objects)")
run("still ship"); A.sea_on(sc, "SEA"); sc.fresing.sea_state = "ROUGH"; A.update(); run("rough sea")
