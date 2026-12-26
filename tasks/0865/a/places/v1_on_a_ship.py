"""A vehicle set up while it stands on a ship's deck that moves / after Place: same joints, same places as on land?"""
from common import *
sc = fresh(); rig = car(sc)
def run(sc, rig, tag):
    js = VR.joints_of(sc, rig); joints.set_value(js["steer"], .3); joints.set_value(js["1L.travel"], .05); rig.forward = 3.0
    p = local(sc, rig); top = np.array(rig.top.matrix_basis, float); return p, top, {k: joints.get_value(j) for k, j in VR.joints_of(sc, rig).items()}
land = run(sc, rig, "land"); s0 = json.loads(rig.made)
def cmp(tag, r, rig):
    s1 = json.loads(rig.made)
    print(f"{tag}: worst part against the land set-up {off(land[0], r[0])*1000:.3f} mm, worst joint value {max(abs(r[2][k]-land[2][k]) for k in land[2]):.2e}; joints {len(r[2])}/{len(land[2])}; notes {[n.text for n in VR.notes(sc, rig)]}")
for tag, bg, frame, pl in (("deck, rough, frame 77", "DECK", 77, False), ("sea + turned 40 deg and moved", "SEA", 133, True)):
    sc = fresh(); s = sc.fresing; s.background = bg; s.sea_state = "ROUGH"; s.vessel.enabled = True; sc.frame_set(frame); up()
    root = build.model_roots(sc)[0]
    if pl:
        with VM.at_rest(sc): root.matrix_world = Matrix.Translation((4, 3, 0)) @ Matrix.Rotation(math.radians(40), 4, "Z") @ root.matrix_world
        up()
    print("ship moves the car:", np.round(np.array(VM.moved(root))[:3, 3], 3), "tilt", round(math.degrees(math.acos(min(1, VM.moved(root)[2][2]))), 2))
    rig = car(sc); r = run(sc, rig, tag); cmp(tag, r, rig)
    # does it stay on the deck while the ship moves (local places constant), at other frames
    ref = local(sc, rig); w = 0
    for f in (1, 50, 200): sc.frame_set(f); w = max(w, off(ref, local(sc, rig)))
    print("   other frames, seen from the car:", round(w * 1000, 4), "mm")
    VR.at_rest(sc, rig); sc.frame_set(frame); up()
    print("   back: top basis moved", np.abs(np.array(rig.top.matrix_basis.translation))[:3])
