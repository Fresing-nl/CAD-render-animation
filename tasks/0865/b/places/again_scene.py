"""0865b, repeated by the reviewer: a saved scene in the background hall, another scene with a plain colour, back; test_crane, other values. And the crane removed, then the size of the hall changed."""
from common import *
from fresing_render.blender import maker_cranes as MC, bg_workshop as BG, maker_workshop as MW
from fresing_render.core import web3d_size as S, workshop_sets as WS
sc = fresh("test_crane_a.step"); s = sc.fresing; s.background = "WORKSHOP_CRANE"; up()
js = [j.name for j in s.joints]; print("joints:", js)
def vals(): return {j.name: round(joints.get_value(j), 3) for j in s.joints if "crane" in j.name and "Workshop" in j.name}
s.lead_motions[-1].position = 35.0; up(); print("set      ", vals())
states.save_shot(sc, "Inside"); s.background = "COLOR"; states.save_shot(sc, "Plain"); up()
print("messages ", states.apply_shot(sc, "Inside")); up(); print("back once ", vals())
print("messages ", states.apply_shot(sc, "Inside")); up(); print("back twice", vals())
