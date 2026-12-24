"""The test models of closed rings set up as a user would (task 0857f): tests, the test tour, the PC check. The models:
``tools/make_test_loops.py`` (``test_ring_lift.step``, ``test_swashplate.step``)."""

from __future__ import annotations

import math

from mathutils import Matrix, Vector

from . import ball_pick, build, joints, logic
from .loops import add, add_rod, click_end, meet

LIFT = {"a": (-.6, 0, .25), "b": (.6, 0, .25), "c": (.6, 0, .95), "d": (-.6, 0, .95), "m": (0, 0, .6),
        "lever": (-.9, .7, .78), "length": math.hypot(1.2, .7)}                                # m (make_test_loops.lift_numbers)


def _named(scene, name: str, root=None):
    ob = next((o for o in scene.objects if o.get(build.PROP_NAME) == name and (root is None or joints._root(o) == root)), None)
    if ob is None:
        raise RuntimeError(f"the test model has no part '{name}'")
    return ob


def _face_click(scene, name: str, at, normal=None, radius: float = 0.0) -> dict:
    """``click_end`` on the face of the part ``name`` nearest to the point ``at`` (m, as shown), one that looks along
    ``normal`` (a flat face) or a round one of ``radius``."""
    ob = _named(scene, name)
    M = logic.world(ob)
    me, best = ob.data, None
    turn = M.to_3x3()
    for p in me.polygons:
        k = ball_pick._round_face(me, p.index)
        if (normal is None) != (k >= 0) or (normal is not None and (turn @ p.normal).normalized().dot(Vector(normal)) < 0.999):
            continue
        e = click_end(ob, p.index, M @ p.center, turn @ p.normal) if normal is None else None
        if radius and abs(e["size"] - radius) > 1e-4:
            continue
        d = (Vector(at) - (M @ e["point"] if e else M @ p.center)).length
        if best is None or d < best[0]:
            best = d, p.index, M @ p.center, turn @ p.normal
        if radius and d < 1e-6:
            break
    if best is None:
        raise RuntimeError(f"no such face on '{name}'")
    return click_end(ob, *best[1:])


def set_up_test_lift(scene) -> dict:
    """``test_ring_lift.step``: the lever is the user's, arm A, arm B and the platform are worked out."""
    from . import cylinders
    N = lambda n: _named(scene, n)                            # noqa: E731
    Y, X = Vector((0, -1, 0)), Vector((-1, 0, 0))
    joints.create(scene, "ROTATE", [N("LEVER.ASM")], Vector(LIFT["lever"]), X, name="Lever")
    joints.create(scene, "ROTATE", [N("ARM A.ASM")], Vector(LIFT["a"]), Y, name="Arm A")
    joints.create(scene, "ROTATE", [N("ARM B.ASM")], Vector(LIFT["m"]), Y, name="Arm B", base=N("ARM A.ASM"))
    joints.create(scene, "ROTATE", [N("PLATFORM.ASM")], Vector(LIFT["d"]), Y, name="Platform", base=N("ARM B.ASM"))
    objs, found = ball_pick.rod_ends(scene, N("PUSH ROD"))
    if objs is None:
        raise RuntimeError(found)
    c, _notes = cylinders.create_rod(scene, objs, *[(p, on) for p, _r, on in found], name="Push rod")
    foot = meet(_face_click(scene, "ARM B", LIFT["b"], radius=.022), _face_click(scene, "BASE", (.6, -.18, .228), (0, 0, 1)))
    head = meet(_face_click(scene, "ARM A", LIFT["c"], radius=.022), _face_click(scene, "PLATFORM", (.6, -.275, .928), (0, 0, 1)))
    said = [add(scene, foot, "Foot in its slot")[1], add(scene, head, "Head in its slot")[1], add_rod(scene, c)[1]]
    j = joints.find(scene, "Lever")
    j.rot_min, j.rot_max, j.use_limits = math.radians(-20), math.radians(20), True
    joints.apply_limits(j, joints._model_size(scene))
    return {"said": said}


def test_lift_errors(scene, root=None) -> dict:
    """The pose shown, read from the parts' own places (mm, degrees): how far arm B's foot and arm A's head are from their
    slots' middle, the push rod from its length, the platform from level and from right above the base."""
    N = lambda n: logic.world(_named(scene, n, root))               # noqa: E731
    P = {n: N(n) for n in ("BASE", "ARM A", "ARM B", "PLATFORM", "LEVER")}
    v = {k: Vector(LIFT[k]) for k in "abcd"}
    horn, ball = Vector((-.9, .34, .25)), Vector((-.9, .43, .78))
    t = math.asin(max(-1.0, min(1.0, ((P["BASE"].inverted() @ (P["ARM A"] @ v["c"])).z - v["a"].z) / LIFT["length"])))
    head = P["PLATFORM"].inverted() @ (P["ARM A"] @ v["c"])
    want = v["a"] + Vector((0, 0, LIFT["length"] * math.sin(t)))
    out = {"foot": abs((P["BASE"].inverted() @ (P["ARM B"] @ v["b"])).z - v["b"].z) * 1000, "head": abs(head.z - v["c"].z) * 1000,
           "rod": abs(((P["LEVER"] @ ball) - (P["ARM A"] @ horn)).length - (ball - horn).length) * 1000,
           "above": ((P["PLATFORM"] @ v["d"]) - P["BASE"] @ want).length * 1000}
    return {"worst": max(out.values()), **out,
            "level": math.degrees(((P["BASE"].inverted() @ P["PLATFORM"]).to_3x3() @ Vector((0, 0, 1))).angle(Vector((0, 0, 1)), 0.0)),
            "height": (P["PLATFORM"] @ v["d"]).z * 1000}


SWASH = {"centre": (0, 0, .4), "hub": (0, 0, .9), "ring_z": .45, "horn": .15, "lead": .24, "pin": (-.352, 0, .4)}      # m


def _polar(r, deg, z) -> Vector:
    a = math.radians(deg)
    return Vector((r * math.cos(a), r * math.sin(a), z))


SC_RING, SC_ELBOW, SC_HUB, SC_AXIS = _polar(.205, 135, .45), _polar(.33, 135, .64), _polar(.12, 135, .8), _polar(1, 225, 0)


def feather(k: int) -> Vector:
    """The direction of blade ``k`` (1 … 4), about which it turns."""
    return _polar(1, 90 * (k - 1), 0)


def set_up_test_swashplate(scene) -> dict:
    """``test_swashplate.step``: Height, Tilt X, Tilt Y and Rotor (a motor) are the user's; what keeps the first ring from
    turning, the second ring, the scissor's two halves and the four blades are worked out."""
    from . import cylinders
    N = lambda n: _named(scene, n + ".ASM")                   # noqa: E731
    Z, c, hub = Vector((0, 0, 1)), Vector(SWASH["centre"]), Vector(SWASH["hub"])

    def turn(name, part, o, d, on=None, kind="ROTATE"):
        joints.create(scene, kind, [N(part)], o, d, name=name, base=N(on) if on else None)
    turn("Height", "SWASH.BALL", c, Z, "HOUSING", "SLIDE")
    turn("Tilt X", "SWASH.FIXED RING", c, Vector((1, 0, 0)), "SWASH.BALL")
    turn("Tilt Y", "SWASH.FIXED RING", c, Vector((0, 1, 0)))
    turn("Ring twist", "SWASH.FIXED RING", c, Z)
    turn("Ring turn", "SWASH.TURNING RING", c, Z, "SWASH.FIXED RING")
    turn("Rotor", "ROTOR.HUB", hub, Z, "HOUSING")
    joints.set_motor(scene, joints.find(scene, "Rotor"), True)
    turn("Scissor upper", "SCISSOR.UPPER", SC_HUB, SC_AXIS, "ROTOR.HUB")
    turn("Scissor lower", "SCISSOR.LOWER", SC_ELBOW, SC_AXIS, "SCISSOR.UPPER")
    for k in range(1, 5):
        turn(f"Blade {k}", f"BLADE.{k}", hub, feather(k), "ROTOR.HUB")
    said = []
    for k in range(1, 5):
        objs, found = ball_pick.rod_ends(scene, _named(scene, f"PITCH LINK.{k}"))
        if objs is None:
            raise RuntimeError(found)
        cylinders.create_rod(scene, objs, *[(p, on) for p, _r, on in found], name=f"Pitch link {k}")
    for k in range(1, 4):
        a, b = _polar(.25, 120 * (k - 1) + 20, .075), _polar(.232, 120 * (k - 1) + 20, .4)
        cylinders.create(scene, [_named(scene, f"ACTUATOR.{k}.BARREL")], [_named(scene, f"ACTUATOR.{k}.ROD")],
                         (a, Z, _named(scene, "HOUSING")), (b, Z, _named(scene, "SWASH.FIXED RING")), name=f"Actuator {k}",
                         ends="BALLS")
    said.append(add(scene, meet(_face_click(scene, "SWASH.FIXED RING", SWASH["pin"], radius=.008),
                                _face_click(scene, "HOUSING", (-.352, .00802, .4), (0, -1, 0))), "Pin in its slot")[1])
    said.append(add(scene, meet(_face_click(scene, "SCISSOR.LOWER", SC_RING, radius=.015),
                                _face_click(scene, "SWASH.TURNING RING", SC_RING, radius=.015)), "Scissor ball")[1])
    for k in range(1, 5):
        said.append(add_rod(scene, scene.fresing.cylinders[f"Pitch link {k}"])[1])
    return {"said": said}


def test_swash_errors(scene, root=None) -> dict:
    """The pose shown, read from the parts' own places (mm): the worst pitch link's length, the scissor's ball, the pin beside
    its slot's middle; and each blade's angle (degrees)."""
    N = lambda n: logic.world(_named(scene, n, root))               # noqa: E731
    ring, base = N("SWASH.TURNING RING"), N("HOUSING")
    out, blades = {}, []
    for k in range(1, 5):
        R = Matrix.Rotation(math.radians(90 * (k - 1)), 4, "Z")
        lo, hi = (R @ Vector((SWASH["lead"], SWASH["horn"], z)) for z in (SWASH["ring_z"], SWASH["hub"][2]))
        M = N(f"BLADE.{k}")
        out[f"link {k}"] = abs((ring @ lo - M @ hi).length - (hi - lo).length) * 1000
        x = (N("ROTOR.HUB").inverted() @ M).to_3x3() @ feather(k).cross(Vector((0, 0, 1)))
        blades.append(math.degrees(math.asin(max(-1.0, min(1.0, x.z)))))
    out["ball"] = (N("SCISSOR.LOWER") @ SC_RING - ring @ SC_RING).length * 1000
    out["pin"] = abs((base.inverted() @ (N("SWASH.FIXED RING") @ Vector(SWASH["pin"]))).y) * 1000
    return {"worst": max(out.values()), "blades": blades, **out}
