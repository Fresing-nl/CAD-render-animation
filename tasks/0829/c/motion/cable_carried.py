"""Cable rollers by hand calculation (0768): the carriage drags the cable +3 m along +X, the cable pays 1 m out of the clamp
(towards -X), both, and all of it on a model turned 30 deg / tilted 20 deg. Rim travel of a deck roller's top along +X of the
model = turn about +Y x 0.15 m, read from the part's own matrix per frame (unwrapped)."""
from common import *
import numpy as np
from fresing_render.blender import paths, paths_rollers
import test_cable_carried_0768 as C
fresh("test_carried.step")
def run(drag, pay, T):
    sc = C.load(TMP)
    it, _ = C.carried(sc)
    an = sc.fresing.animations[0]
    if not drag: an.blocks[0].to_dist = 0.0
    if pay:
        b = an.blocks.add(); b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", it.joint, 0.0, 2.0, "LINEAR"; b.use_from, b.to_dist = True, pay
    root = build.model_roots(sc)[0]; root.matrix_basis = T @ root.matrix_basis; up()
    r = animation.bake(sc, an)
    sc.frame_set(sc.frame_end); up()
    print("   steps", [(b.joint, round(b.start, 2), round(b.duration, 2), round(b.to_dist, 2)) for b in an.blocks], "end: carriage", round(joints.get_value(joints.find(sc, "Travel")), 3), "paid", round(joints.get_value(joints.find(sc, paths.find(sc, "Carried").joint)), 3), "roller joints", [round(joints.get_value(j) * 0.15, 3) for j in C.roller_joints(sc)], "axis", [r3(axis(j)[1]) for j in C.roller_joints(sc)], "keyed", [paths_rollers.STILL in j.motion for j in C.roller_joints(sc)])
    c = paths.find(sc, "Carried"); print("   a", c.a_kind, "b", c.b_kind, "reverse", c.reverse)
    out = []
    for k in (0, 1):
        ro = C.named(sc, "DECK ROLLER", k); ang = 0.0; last = None
        inv = root.matrix_world.inverted()
        for f in range(sc.frame_start, sc.frame_end + 1):
            sc.frame_set(f); M = (inv @ ro.matrix_world).to_3x3()
            if last is not None:
                q = (M @ last.inverted()).to_quaternion(); q = q if q.w > 0 else -q
                ang += 2 * math.atan2(q.y, q.w)
            last = M.copy()
        out.append(round(ang * 0.15, 3))
    return out, r.get("warnings")
I = Matrix.Identity(4); W = Matrix.Translation((3, 2, 1)) @ Matrix.Rotation(math.radians(30), 4, "Z") @ Matrix.Rotation(math.radians(20), 4, "X")
for lab, d, p, T, want in (("drag 3 m", 1, 0, I, 3), ("pay 1 m", 0, 1, I, -1), ("both", 1, 1, I, 2), ("both, model turned + tilted", 1, 1, W, 2), ("pay -1 m", 0, -1, I, 1)):
    print(lab, "-> rim travel m:", *run(d, p, T), "| by hand", want)
