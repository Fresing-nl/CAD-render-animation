"""0865b: Find joints on the same model standing upright, mirrored, scaled unevenly, scaled and turned; what Make then makes."""
from common import *
from mathutils import Matrix
from fresing_render.blender import auto_joints as A
def rows(): return [(r.kind if hasattr(r, "kind") else "", r.name if hasattr(r, "name") else str(r)[:60]) for r in A.rows()]
S = lambda x, y, z: Matrix.Diagonal((x, y, z, 1))
WAYS = {"upright": Matrix(), "mirrored in X": S(-1, 1, 1), "scale 0.5, turned 33": Matrix.Rotation(0.576, 4, (1, 2, 3)) @ S(.5, .5, .5),
        "scale 10": S(10, 10, 10), "stretched 1/1/2": S(1, 1, 2), "5 km off, mirrored, turned": Matrix.Translation((5000, 0, 0)) @ Matrix.Rotation(0.576, 4, (1, 2, 3)) @ S(-1, 1, 1)}
for model in ("test_moving", "test_gantry", "test_linkage_a", "test_cylinder_a"):
    first = None
    for how, M in WAYS.items():
        sc = fresh(model + ".step"); root = build.model_roots(sc)[0]; root.matrix_world = M @ root.matrix_world; up()
        try:
            f = A.look(sc); got = sorted(rows()); first = first or got
            lines = A._S["lines"]; n = len(A.rows())
            made = "-"
            try:
                for r in A.rows():
                    pass
                made = A.make(sc) ; up()
            except Exception as e: made = "Make refused: " + str(e)[:150]
            worst, lead = 0.0, ""
            rest = {o.name: o.matrix_world.copy() for o in sc.objects}
            for j in sc.fresing.joints:
                if joints.is_follower(j) if hasattr(joints, "is_follower") else j.follows: continue
                r0 = rest
            print(f"{model:16} {how:27} {n} rows {'same' if got == first else 'DIFFERENT ' + str(set(got) ^ set(first))[:200]} | joints made {len(sc.fresing.joints)} | {str(made)[:160]}")
        except Exception as e: print(f"{model:16} {how:27} {type(e).__name__}: {str(e)[:200]}")
