"""0820b x 0834d: a dressed workshop saved, then 'Add to it' beside another: are its looks and age the same?"""
from common import *
import copy, itertools
from fresing_render.core import workshop as W, workshop_presets as P, workshop_sets as WS, workshop_looks as WL, bg_workshop as BC
print("the age a room wears = its own (looks) or the workshop's weather")
def age(ws, r): return (r.more.get(WS.OWN) or {}).get("age") or ws.weather
for sid in [x.id for x in WS.SETS]:
    a = W.rectangle(20., 12., eaves=6., doors=True); b = W.rectangle(24., 14., eaves=6., doors=True)
    a.weather = "new"
    WS.apply(b, sid, 1)
    p = "/tmp/claude-0/s/057026957399/scratchpad/m1.frsurr"
    P.write(p, b, picture=False); b2 = P.read(p).workshop
    same = W.to_data(b2) == W.to_data(b)
    there = P.placed(b2, to=P.beside(a, b2), about=(0., 0.))
    m, ren = P.merge(a, there, tag="b")
    rid = ren["r1"]; r = m.room(rid)
    print(f"{sid:12s} file keeps it {same}   age before {age(b, b.rooms[0]):8s} after adding {age(m, r):8s}   'changed by hand' says {WS.changed(m, [rid])}")
# the other way: the old hall aged by a set, a new one added: fine for the old one; steel, doors of shared wall?
h = BC.plan((-2, -1.5, -0.9), (2, 1.5, 2.0), {"size": "HALL", "floor_gap": 0.0, "weather": "used"}).ws
print("background hall:", BC.touched(h)); WS.apply(h, "timber", 0); print("after a set:", BC.touched(h))
d = P._copy(h); print("copy same:", W.to_data(d) == W.to_data(h))
# all sets/numbers: changed() is False right after apply, on many shapes, whole and one building
import random; bad = 0; n = 0
from fresing_render.core import workshop_gen as G
print("\nthe whole workshop dressed with one set, nothing touched since; 'changed by hand' per building:")
for sid in [x.id for x in WS.SETS]:
    a, _ = P.merge(W.rectangle(20., 12., eaves=6., doors=True), P.placed(W.rectangle(24., 14., eaves=6., doors=True), to=(40., 0.), about=(0., 0.)), tag="b")
    WS.apply(a, sid, 1)
    print(f"  {sid:12s} whole: {WS.changed(a)}   per building: {[WS.changed(a, [r.id]) for r in a.rooms]}")
