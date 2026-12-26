"""0865b, repeated by the reviewer: (1) a set's age after 'Add to it', another set and size, the other way round; (2) an
environment saved from the hall round a machine whose feet lie below 0, its floor against its origin."""
from common import *
from fresing_render.core import workshop as W, workshop_presets as P, workshop_sets as WS
def age(ws, r): return (r.more.get(WS.OWN) or {}).get("age") or ws.weather
b = W.rectangle(30., 18., eaves=8., doors=True); WS.apply(b, "concrete70", 1); a = W.rectangle(20., 12., eaves=6., doors=True); WS.apply(a, "assembly", 2)
for x, y, n in ((a, b, "concrete70 added to assembly"), (b, a, "assembly added to concrete70")):
    m, ren = P.merge(x, P.placed(y, to=P.beside(x, y), about=(0., 0.)), tag="b")
    print(n, "| age before:", age(y, y.rooms[0]), "| after:", age(m, m.room(ren["r1"])))
from fresing_render.blender import maker_presets as MP, asset_use as AU, surroundings as SB
sc = fresh("test_mill.step"); sc.fresing.background = "WORKSHOP_CRANE"; up()
coll, made = MP.environment_copy(sc, "Hall"); up()
top = [max((o.matrix_world @ v.co).z for v in o.data.vertices) for o in coll.objects if o.type == "MESH" and "floor" in o.name.lower() and "door" not in o.name.lower()]
feet = float(SB._model_box(sc)[0][2])
print("feet", round(feet, 3), "| floor in the saved environment", [round(z, 3) for z in top], "| placed at", round(AU._floor(sc), 3), "-> floor", [round(z + AU._floor(sc), 3) for z in top])
