"""0639a: a workshop of the user's own while the background is picked, changed and left again; and what a set (0820b)
does to the background's hall."""
from common import *
from fresing_render.core import workshop as W, workshop_sets as WS, bg_workshop as core
from fresing_render.blender import maker_workshop as MW, maker_cranes as MC, bg_workshop as BG, surroundings as SB, maker_looks as ML, handlers
sc = fresh("test_mill.step"); s = sc.fresing
MW.new_from(sc, W.rectangle(30.0, 18.0, eaves=9.0, doors=True)); up()
ws = MW.copy(sc); mid = MP = None
def state(tag):
    up(); ws = MW.get(sc)
    print(f"{tag:52s} {s.background:15s} hall {MW.has_workshop(sc)} cranes {len(ws.cranes) if ws else '-'} leads {len(s.lead_motions)}  line: {BG.line(sc)[:60]}")
# the hall round the machine
for k,(x,y) in list(ws.nodes.items()): ws.nodes[k] = (x - 15.0, y - 9.0)
MW.new_from(sc, ws); state("own workshop, no crane")
before = json.dumps(W.to_data(MW.get(sc)), sort_keys=True)
s.background = "WORKSHOP_CRANE"; state("background picked")
s.background = "SKY"; state("another background")
print("   own workshop as it was before:", before == json.dumps(W.to_data(MW.get(sc)), sort_keys=True))
s.background = "WORKSHOP_CRANE"; state("picked again")
for cid in list(MC.roots(sc)): MC.remove(sc, MW.get(sc).cranes[0]["id"])
state("the user removes the crane in the maker")
s.env_detail = "DETAILED" if s.env_detail != "DETAILED" else "SIMPLE"; state("Detail row changed")
