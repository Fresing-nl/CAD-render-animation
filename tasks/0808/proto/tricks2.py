"""Study 0808 step 2, trick 6: six of TODAY'S cylinders (parallel pins) under a platform that moves in 3D: how far the rod eye
and the barrel's line miss. Today's cylinder needs a pin's axis (a click on a hole / shaft), a ball gives 'some' axis."""
import sys

import app
from app import GEO, MODELS, Vector, build, cylinders, fresh, joints, json, math, np, ob, update

sc = fresh(MODELS / "gangway_ship.step")
g = GEO["gangway"]
parts = {o[build.PROP_NAME]: o for o in build.iter_parts(sc)}
V = lambda p: Vector([1e-3 * c for c in p])                                # noqa: E731
P = ob(sc, "PLATFORM.ASM")
c = V(g["centre"])
for n, k, ax in (("Up", "SLIDE", (0, 0, 1)), ("Tilt X", "ROTATE", (1, 0, 0)), ("Tilt Y", "ROTATE", (0, 1, 0))):
    joints.create(sc, k, [P], c, Vector(ax), name=n, **({"base": ob(sc, "BOAT.ASM")} if n == "Up" else {}))
res = {}
for free in (False, True):
    for i in range(len(sc.fresing.cylinders) - 1, -1, -1):
        cylinders.remove(sc, sc.fresing.cylinders[i])
    for j in sc.fresing.joints:
        joints.set_value(j, 0)
    update()
    for k in range(6):
        a, b = V(g["A"][k]), V(g["B"][k])
        ba, ro = parts[f"LEG.{k + 1}.BARREL"], parts[f"LEG.{k + 1}.ROD"]
        if free:
            app.ball_cylinder(sc, f"L{k}", ba, ro, a, ob(sc, "BOAT.ASM"), b, P)
        else:
            cylinders.create(sc, [ba], [ro], (a, Vector((b - a)).orthogonal(), parts["GANGWAY.BASE"]), (b, Vector((b - a)).orthogonal(), parts["PLATFORM"]), name=f"L{k}")
    update()
    inv = [(parts[f"LEG.{k + 1}.BARREL"].matrix_world.inverted() @ V(g["A"][k]), parts[f"LEG.{k + 1}.BARREL"].matrix_world.inverted() @ V(g["B"][k]),
            parts[f"LEG.{k + 1}.ROD"].matrix_world.inverted() @ V(g["B"][k]), parts[f"LEG.{k + 1}.ROD"].matrix_world.inverted() @ V(g["A"][k]), P.matrix_world.inverted() @ V(g["B"][k])) for k in range(6)]
    ang = eye = 0
    for up, tx, ty in ((0, 0, 0), (.4, 0, 0), (0, 8, 0), (0, 0, 8), (.3, 6, -6), (-.3, -6, 6)):
        for n, v in (("Up", up), ("Tilt X", math.radians(tx)), ("Tilt Y", math.radians(ty))):
            joints.set_value(joints.find(sc, n), v, use_limits=False)
        update()
        update()
        for k, (a0, a1, b0, b1, q) in enumerate(inv):
            B, R = parts[f"LEG.{k + 1}.BARREL"].matrix_world, parts[f"LEG.{k + 1}.ROD"].matrix_world
            eye = max(eye, 1e3 * (R @ b0 - P.matrix_world @ q).length)
            ang = max(ang, math.degrees((B @ a1 - B @ a0).angle(P.matrix_world @ q - B @ a0)))
    res["ball ends" if free else "today"] = dict(barrel_points_past_the_rod_deg=ang, rod_eye_off_mm=eye)
json.dump(res, open(sys.argv[1], "w"), indent=1)
print(json.dumps(res))
