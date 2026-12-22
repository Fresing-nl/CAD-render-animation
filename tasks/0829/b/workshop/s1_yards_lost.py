"""Yards: Use a saved workshop (round the machine / Add to it)"""
from _c import *
from fresing_render.core import workshop as W, workshop_presets as P, workshop_site as S
ws = P.builtin("FACTORY", size=(20,12,6))
S.add_yard(ws, [(10,-6),(20,-6),(20,6),(10,6)], "asphalt")
print("saved: hall", P.bounds(ws), "yard", ws.yards[0]["points"])
d = tempfile.mkdtemp(); f = P.write(os.path.join(d,"Hall.frsurr"), ws); back = P.read(f).workshop
print("read back the same:", W.to_data(back)==W.to_data(ws))
pl = P.placed(back, to=(50,0))
print("placed at a machine at x=50: hall", [round(v,2) for v in P.bounds(pl)], "yard still", pl.yards[0]["points"])
here = P.builtin("FACTORY", size=(20,12,6))
m,_ = P.merge(here, P.placed(back, to=P.beside(here, back), about=(0,0)), tag="b")
print("Add to it: rooms", len(m.rooms), "yards", len(m.yards), "stops", [p.code for p in W.check(m) if p.stops])
# the same through the app's own button code
sc = app()
from fresing_render.blender import maker_workshop as MW, maker_presets as MS
MW.new_from(sc, here)
print(MS.use(sc, P.read(f), how="add", where="beside"))
print("in the scene: yards", len(MW.get(sc).yards), "yard parts", [n for n in MW.objects(sc) if n.startswith("yard")])
MS.models_middle = lambda s: (50.0, 0.0)          # a machine standing at x = 50 m
print(MS.use(sc, P.read(f), how="replace", where="model"))
o = MW.objects(sc)
bb = lambda ob: [round(min(v.co.x for v in ob.data.vertices),2), round(max(v.co.x for v in ob.data.vertices),2)]
print("floor x", bb(o["floor r1"]), "yard slab x", bb(o["yard y1"]))
