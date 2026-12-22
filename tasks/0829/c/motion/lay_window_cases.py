"""0532e: the Lay line window's list: the model moved / turned, a station excluded or deleted after Make, another project open, pressed twice."""
from common import *
from fresing_render.blender import lay_window as W, paths, flex
from fresing_render.core import lay_list as L
import traceback
def open_(T=None):
    sc = fresh("test_lay.step"); W.forget(); paths.forget(); flex.forget()
    if T is not None: r = build.model_roots(sc)[0]; r.matrix_basis = T; up()
    return sc
def tell(sc, tag):
    p = W.plan(sc); 
    try: c = W.check(sc, p, fresh=True); print(tag, "| rows", len(p.rows), "| length", c.length and round(c.length, 3), "| reel", c.reel and round(c.reel, 1), "| fault", c.fault and getattr(c.fault, "text", c.fault))
    except Exception as e: print(tag, "| ERROR", repr(e))
for tag, T in (("as is", None), ("moved 40 m", Matrix.Translation((40, 7, 0))), ("turned 37", Matrix.Rotation(math.radians(37), 4, "Z")), ("turned 180", Matrix.Rotation(math.pi, 4, "Z"))):
    sc = open_(T); p = W.plan(sc); f = W.find(sc, 0.12); p.rows = f.rows; tell(sc, tag)
sc = open_(); p = W.plan(sc); p.rows = W.find(sc, 0.12).rows
print("make", bpy.ops.fresing.lay_make(), [ (c.name, len(c.contacts)) for c in sc.fresing.cables]); n = len(sc.fresing.joints)
p = W.plan(sc); tell(sc, "after make")
print("hang the free end / cable's own length:", [(round(c2, 3)) for c2 in [paths.length_of(sc, sc.fresing.cables[0])]] if hasattr(paths, "length_of") else "")
p = W.plan(sc); keep = [r for r in p.rows]
import json
c = sc.fresing.cables[0]; ob = next(x.part for x in c.contacts if x.part and "CHUTE" in x.part.name); ob[build.PROP_EXCLUDED] = True; tell(sc, "chute excluded")
bpy.data.objects.remove(ob); up(); tell(sc, "chute deleted")
try: print("make with it gone", bpy.ops.fresing.lay_make(), [(c.name, len(c.contacts)) for c in sc.fresing.cables])
except Exception as e: print("make with it gone:", e)

