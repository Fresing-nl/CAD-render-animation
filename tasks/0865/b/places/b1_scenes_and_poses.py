"""0639a: what the user made with the crane of the background's hall - does it come back when a saved scene goes to
another background and back (a saved scene stores the background, the pose, the camera)?"""
from common import *
from fresing_render.blender import maker_workshop as MW, maker_cranes as MC, bg_workshop as BG, surroundings as SB, lead_motions as LM, maker_doors as MD, workshop_crane as WC
sc = fresh("test_mill.step"); s = sc.fresing
s.background = "WORKSHOP_CRANE"; up()
def state(tag):
    up()
    cr = MC.roots(sc)
    vals = {}
    for cid, r in cr.items():
        for k in ("bridge", "trolley", "hoist"):
            j = WC.joint(sc, r, k); vals[k] = round(joints.get_value(j), 3) if j is not None else None
    print(f"{tag:34s} background {s.background:15s} hall {MW.has_workshop(sc)}  crane {vals}  lead {[(l.name, round(l.position,1), len(l.rows)) for l in s.lead_motions]}")
state("picked")
s.lead_motions[-1].position = 60.0; state("Lift and move at 60 %")
states.save_pose(sc, "At work")
states.save_shot(sc, "Hall", pose="At work")
s.background = "SKY"
states.save_shot(sc, "Outside"); state("Sky, saved as Outside")
print("  messages:", states.apply_shot(sc, "Hall")); state("scene Hall used again")
print("  the saved pose holds:", {v.joint: round(v.value, 3) for v in s.poses["At work"].joints})
print("  messages:", states.apply_shot(sc, "Hall")); state("scene Hall used a second time")
# the same without a second scene: Background to Sky and back
s.background = "SKY"; s.background = "WORKSHOP_CRANE"; state("Sky and back by hand")
states.apply_pose(sc, "At work"); state("pose At work by hand")
