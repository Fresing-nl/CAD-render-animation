"""0639a / 0834c x Save as environment: the hall made round the test mill has its floor at the mill's feet (-0.90 m).
Saved as environment and used in another project it is put with its origin at that machine's feet: where is its floor?"""
from common import *
from fresing_render.blender import maker_workshop as MW, maker_presets as MP, bg_workshop as BG, surroundings as SB, asset_use as AU
def top_of_floor(objs, M=Matrix()):
    z = [max((M @ o.matrix_world @ v.co).z for v in o.data.vertices) for o in objs if o.type == "MESH" and "floor" in o.name.lower() and "door" not in o.name.lower()]
    return z
sc = fresh("test_mill.step"); s = sc.fresing
s.background = "WORKSHOP_CRANE"; up()
from fresing_render.core import workshop as W
print("floor level of the hall in its project:", round(W.room_level(MW.get(sc), "r1"), 3), " machine's lowest point:", round(float(SB._model_box(sc)[0][2]), 3))
coll, made = MP.environment_copy(sc, "Hall"); up()
names = sorted({o.name.split(".")[0] for o in coll.objects})
print("objects in the environment:", len(coll.objects), " floor tops:", [round(z, 3) for z in top_of_floor(coll.objects)])
print("contents / yard of the background in it:", [n for n in names if "contents" in n or "yard" in n], " in the project:", [o.name for o in SB._objects(sc)])
import inspect; print("used in another project it stands at z =", "asset_use._floor(scene) =", round(AU._floor(sc), 3), "(here)")
f = top_of_floor(coll.objects)
print("-> its floor under this same machine:", [round(AU._floor(sc) + z, 3) for z in f], " machine's feet:", round(float(SB._model_box(sc)[0][2]), 3))
# the app's own way: the saved environment used in this project (the hall of the background goes by itself)
class Item:
    builtin = False; name = "Hall"; source = "own"; key = "own:Hall"; sha256 = ""; file = ""; code = ""; kind = "environment"
    def __getattr__(self, k): return ""
coll[AU.KEY] = Item.key; AU._found = lambda kind, item: coll; AU._stamp = lambda *a, **k: None
print(AU.use_environment(bpy.context, Item())); up()
e = next(o for o in bpy.data.objects if o.name.startswith(AU.ENV_EMPTY))
print("measured: floor of the used environment at", [round(z, 3) for z in top_of_floor(coll.objects, e.matrix_world)], " machine's feet at", round(float(SB._model_box(sc)[0][2]), 3))
