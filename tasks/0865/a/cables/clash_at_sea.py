"""0865a: the clash check of the second end's film on a still and on a rough sea: the same rows? (the drawn cable stands in
the world, everything else rides). Run: ~/venv/bin/python clash_at_sea.py <base.blend> <still|sea>"""
from se import *
from fresing_render.blender import clash
sc = opened()
if sys.argv[2] == "sea": v_sea(sc)
animation.clear_keys(sc); animation.bake(sc, sc.fresing.animations[0]); t = time.time()
rows = clash.check(sc, store=False).rows
print(sys.argv[2], f"{time.time()-t:.0f} s, rows {len(rows)}")
for r in rows[:20]: print("  ", str(r)[:300])
sys.stdout.flush(); os._exit(0)
