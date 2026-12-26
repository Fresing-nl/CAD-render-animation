"""Time of Use this set-up on… and of its window's redraw on 500 units of 20 parts (10,500 objects)."""
from common import *
import time
from fresing_render.demo_model import geom as G
from fresing_render.blender import same_setup
r = G.Asm("BIG LINE"); u = G.Asm("UNIT.ASM"); C = (.5, .5, .5)
u.add(G.Part("BED", G.box(0, 0, 0, 400, 300, 40), C)); s = G.Asm("SLIDE.ASM")
for i in range(18): s.add(G.Part(f"PLATE {i+1}", G.box(10 + 20*i, 20, 41, 15 + i*0.1, 200, 30), C))
s.add(G.Part("TOP", G.box(0, 0, 72, 380, 260, 10), C)); u.add(s)
for k in range(500): r.add(u, G.T(600 * (k % 25), 500 * (k // 25), 0), instance=f"UNIT {k+1}")
p = os.path.join(TMP, "big.step"); G.write_step(r, p); sc = fresh(p); print("objects", len(sc.objects))
units = [o for o in sc.objects if str(o.get(build.PROP_NAME, "")).startswith("UNIT")]; src = units[0]
sl = next(o for o in src.children_recursive if str(o.get(build.PROP_NAME, "")).startswith("SLIDE.ASM"))
joints.create(sc, "SLIDE", [sl], Vector((0, 0, 0.05)), Vector((1, 0, 0)), name="Unit slide"); up()
t = time.time(); f = same_setup.find(sc, src); print("find s", round(time.time() - t, 2), type(f).__name__, len(f["same"]))
t = time.time(); w = same_setup.what(sc, src); print("what (every redraw of the window) ms", round((time.time() - t) * 1000, 1))
t = time.time(); res = same_setup.apply(sc, src, [d["name"] for d in f["same"]]); up(); print("apply s", round(time.time() - t, 1), "joints", len(sc.fresing.joints))
