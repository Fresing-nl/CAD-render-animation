"""0820b on 0639a's hall: every wall object cut from the camera's side, the looks and the crane after save + open, the
hall after another background; the crane hall merged with a saved one (0834d)."""
from common import *
from fresing_render.core import workshop as W, workshop_sets as WS, bg_workshop as core, workshop_presets as P
from fresing_render.blender import maker_workshop as MW, maker_cranes as MC, bg_workshop as BG, surroundings as SB, maker_looks as ML, maker_presets as MP
sc = fresh("test_mill.step"); s = sc.fresing; s.background = "WORKSHOP_CRANE"; up()
def cut(tag):
    up(); n = bad = 0; names = []
    for ob in BG._hall_objects(sc):
        for sl in ob.material_slots:
            m = sl.material
            if m is None: continue
            n += 1
            if m.node_tree.nodes.get(BG.GROUP) is None or not ob.get("fr_hall_r"): bad += 1; names.append((ob.name, m.name))
    print(f"{tag:26s} slots {n}, not cut {bad} {names[:4]}")
cut("as made")
for sid in ("logistics", "shipyard", "farm", "timber"):
    ML.put_set(sc, sid, 2); cut("set " + sid)
ML.shuffle_set(sc); cut("Shuffle")
def looks():
    up(); return {ob.name: tuple(sl.material.name if sl.material else "" for sl in ob.material_slots) for ob in MW.objects(sc).values()}
L0 = looks(); t0 = json.dumps(W.to_data(MW.get(sc)), sort_keys=True); j0 = {j.name: round(joints.get_value(j), 4) for j in s.joints}
p = "/tmp/claude-0/s/057026957399/scratchpad/b3.blend"; bpy.ops.wm.save_as_mainfile(filepath=p); bpy.ops.wm.open_mainfile(filepath=p)
sc = bpy.context.scene; s = sc.fresing
print("opened: text same", t0 == json.dumps(W.to_data(MW.get(sc)), sort_keys=True), " looks same", L0 == looks(), " joints same", j0 == {j.name: round(joints.get_value(j), 4) for j in s.joints}, " touched", core.touched(MW.get(sc)), " ours", BG.ours(sc)); cut("opened")
f = MP.save(sc, "Hall A", "/tmp/claude-0/s/057026957399/scratchpad")
print("add to it:", MP.use(sc, P.read(f), how="add", where="beside")[:160]); up()
ws = MW.get(sc); print("rooms", len(ws.rooms), "cranes", len(ws.cranes), "crane roots", len(MC.roots(sc)), "stops", [q.sentence()[:120] for q in W.check(ws) if q.stops])
s.background = "SKY"; print("Sky: hall stays", MW.has_workshop(sc), "cranes", len(MC.roots(sc)), "cut keys left", sum(1 for o in BG._hall_objects(sc) if "fr_hall_r" in o))
