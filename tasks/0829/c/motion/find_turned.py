"""Find joints: the same model turned / with joints moved / looked at with a built animation / part of it hidden gives the same list?"""
from common import *
def sig(sc, inv):
    f = auto_joints._S["finding"]; out = []
    for r in auto_joints.rows():
        p = f.get(r.id); o = inv @ Vector(p.origin.tolist()); d = inv.to_3x3() @ Vector(auto_joints._S["dirs"][r.id].tolist())
        out.append((r.kind, r.name, r.count, r.ticked, r3(d), r3(o - d*o.dot(d)) if r.kind == "turn" else None))
    return sorted(out, key=str)
for model in ("test_mill.step", "test_crane_a.step", "test_atc.step", "test_linkage_a.step", "test_cylinder_a.step", "test_gantry.step", "test_4axis.step"):
    sc = fresh(model); auto_joints.look(sc); a = sig(sc, Matrix.Identity(4)); root = build.model_roots(sc)[0]
    for lab, T in (("turned", Matrix.Translation((5, -3, 1)) @ Matrix.Rotation(math.radians(33), 4, "Z") @ Matrix.Rotation(math.radians(20), 4, "X")), ("30 m off", Matrix.Translation((30, 20, 5)))):
        root.matrix_basis = T; up(); auto_joints.look(sc); b = sig(sc, T.inverted())
        A = {(x[0], x[1], x[2], x[3]) for x in a}; B = {(x[0], x[1], x[2], x[3]) for x in b}
        flips = 0
        for x in a:
            for y in b:
                if x[:3] == y[:3] and sum(abs(p-q) for p, q in zip(x[4], y[4])) > 0.01: flips += 1
        print(model, lab, "rows", len(a), len(b), "only upright:", sorted(A-B), "only", lab, sorted(B-A), "other direction", flips)
