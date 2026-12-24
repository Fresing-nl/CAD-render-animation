"""Find joints says what it left out, proposes sliding doors, and how far each joint goes (task 0852j): on the test mill in
its enclosure (report 0830a, rows 7 and 8) – and Find the limits for joints that exist."""

from __future__ import annotations

import math
import os

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.blender import auto_joints as A  # noqa: E402
from fresing_render.blender import build, free_way, joints  # noqa: E402
from fresing_render.core import find_joints as F  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


@pytest.fixture(scope="module", autouse=True)
def registered():
    import addon_utils
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def project(name: str):
    import addon_utils
    A.OPTIONS.update(limits=True, leave=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, f"test_{name}.step"), quality="draft") == {"FINISHED"}
    return bpy.context.scene


def row(part: str):
    f = A._S["finding"]
    p = next(p for p in f.proposals if any(f.parts[i].name == part for i in p.moving) and not p.rides_on)
    return next(r for r in A.rows() if r.id == p.id), {f.parts[i].name for i in p.moving}


def test_the_mill_in_its_enclosure():
    scene = project("mill_cabinet")
    A.look(scene)
    # the release button (1.7 mm off the spindle housing) goes along when the spindle moves: it stayed behind
    z, parts = row("SPINDLE HOUSING")
    assert "RELEASE BUTTON" in parts and z.ticked
    # both sliding doors, as a guess that is not ticked
    for name in ("SLIDING DOOR", "SLIDING DOOR RIGHT"):
        r, parts = row(name)
        assert parts == {name} and r.kind == "slide" and r.source == "guess" and not r.ticked and "a guess" in r.why
    # what touches nothing is listed, with the part it went with and how far off that is
    loose = {r.title(): r.about() for r in A.loose()}
    assert loose["RELEASE BUTTON"] == "moves along with SPINDLE HOUSING, 1.7 mm away"
    assert loose["CONTROL PANEL"].startswith("stands still, next to ENCLOSURE")
    assert F.loose_title(A.loose()) == "5 parts touch nothing"
    first = A.loose()[0]
    A.pick_loose(scene, first.id)
    assert A.picked() == first.id
    A.pick_loose(scene, first.id)
    assert A.picked() == ""
    # how far each one goes, with the part it would meet
    assert A.way(z.id).text() == "−92.0 mm (END MILL D10 BT40 meets TABLE) … +420.0 mm (the end of LINEAR RAIL Z)"
    door = A.way(row("SLIDING DOOR")[0].id)
    assert min(door.minus.way, door.plus.way) == pytest.approx(0, abs=1e-4)
    assert max(door.minus.way, door.plus.way) == pytest.approx(0.615, abs=1e-3)
    # Make sets them as limits, 5 mm left when that is ticked
    A.OPTIONS["leave"] = True
    res = A.make(scene)
    j = scene.fresing.joints[next(n for rid, _kind, n in res["made"] if rid == z.id)]
    assert j.use_limits and joints.limits(j) == pytest.approx((-0.087, 0.42), abs=2e-4)
    turning = [j for j in scene.fresing.joints if j.kind == "ROTATE"]
    assert turning and not any(j.use_limits for j in turning)                     # the spindle goes round and round
    assert "Now type" not in A.says(res) and "limits" in A.says(res)


def test_the_limits_of_a_joint_that_exists():
    scene = project("mill")
    A.look(scene)
    A.OPTIONS["limits"] = False
    A.make(scene)
    assert not any(j.use_limits for j in scene.fresing.joints)
    s = scene.fresing
    s.joints_index = next(k for k, j in enumerate(s.joints) if j.name.startswith("Z.ASM"))
    j = s.joints[s.joints_index]
    assert bpy.ops.fresing.free_way() == {"FINISHED"}
    assert j.use_limits and joints.limits(j) == pytest.approx((-0.06, 0.5), abs=2e-4)
    assert "SPINDLE meets STOCK" in s.last_message
    # from another place: the same limits
    joints.set_value(j, 0.2)
    bpy.context.view_layer.update()
    assert bpy.ops.fresing.free_way() == {"FINISHED"}
    assert joints.limits(j) == pytest.approx((-0.06, 0.5), abs=2e-4) and joints.get_value(j) == pytest.approx(0.2)
    # a spindle: nothing in the way, and limits typed by hand stay
    k = next(k for k, j in enumerate(s.joints) if j.kind == "ROTATE")
    joints.set_limits(s.joints[k], -1.0, 1.0)
    s.joints_index = k
    bpy.ops.fresing.free_way()
    assert s.joints[k].use_limits and joints.limits(s.joints[k]) == pytest.approx((-1.0, 1.0))
    # a follower asks for the joint it follows
    assert "follows" not in free_way.check(scene, j)
    other = next(x for x in s.joints if x.name.startswith("X.ASM"))
    joints.set_follows(scene, other, j.name)
    assert j.name in free_way.check(scene, other)


def test_a_mechanisms_drive_keeps_its_own_limits():
    scene = project("linkage_a")
    A.look(scene)
    A.make(scene)
    m = scene.fresing.mechanisms[0]
    j = next(j for j in scene.fresing.joints if j.motion is m.joint_motion)
    assert m.name in free_way.check(scene, j)
    with pytest.raises(RuntimeError):
        free_way.find(scene, j)


def test_a_cylinders_stroke_ends_the_way():
    """The boom could turn 197° by its shapes; its 730 mm luffing cylinder reaches 37.6°."""
    import math

    from fresing_render.blender import cylinders
    scene = project("crane_a")
    A.look(scene)
    A.make(scene)
    j = next(j for j in scene.fresing.joints if j.kind == "ROTATE")
    c = scene.fresing.cylinders[0]
    lo, hi = cylinders.drive(scene, c, j).values_for_range(c.closed_length, c.closed_length + c.full_stroke)
    assert joints.limits(j) == pytest.approx((lo, hi), abs=2e-3) and math.degrees(hi - lo) < 60      # Make
    for mode in ("FOLLOW", "DRIVE"):
        cylinders.set_mode(scene, c, mode)
        joints.set_limits(j, -1.0, 3.0)
        w = free_way.find(scene, j)
        assert w.minus.why == w.plus.why == "stroke" and c.name in w.text()
        free_way.apply(scene, j, 0.005)                                         # (no 5 mm at the end of a stroke)
        assert joints.limits(j) == pytest.approx((lo, hi), abs=2e-3)


@pytest.mark.parametrize("size", (2.0, 0.5))
def test_a_model_scaled_after_its_joints_were_made(size):
    """The limits are in the joint's own values, as before the scaling: they were wrong by the scale."""
    scene = project("mill")
    A.look(scene)
    A.OPTIONS["limits"] = False
    A.make(scene)
    j = next(j for j in scene.fresing.joints if j.name.startswith("Z.ASM"))
    was = free_way.find(scene, j).text()
    next(o for o in scene.objects if o.get(build.PROP_ROOT)).scale = (size,) * 3
    bpy.context.view_layer.update()
    w = free_way.find(scene, j)
    assert w.text() == was
    assert w.limits(0.005)[0] == pytest.approx(-0.06 + 0.005 / size, abs=2e-4)   # 5 mm in the room


def test_what_was_found_goes_with_its_joint():
    """The line under the button: not for another joint of that name, nor when the limits are others by now."""
    scene = project("mill")
    A.look(scene)
    A.OPTIONS["limits"] = False
    A.make(scene)
    j = next(j for j in scene.fresing.joints if j.name.startswith("Z.ASM"))
    free_way.find(scene, j)
    free_way.apply(scene, j)
    assert free_way.found(scene, j) is not None
    joints.set_limits(j, 0.0, 0.1)
    assert free_way.found(scene, j) is None
    # the job ends while another scene is shown: it is set on the joint it began with
    free_way.start(scene, j)
    free_way._S["job"]["thread"].join(60)
    other = bpy.data.scenes.new("Another")
    try:
        got, jj, wrong = free_way.take()
        assert got == scene and jj == j and wrong == "" and got != other
        assert "SPINDLE meets STOCK" in free_way.apply(got, jj)
    finally:
        bpy.data.scenes.remove(other)


def test_what_sits_on_the_joints_parts_goes_along():
    """A trolley made to sit on the boom's sub-assembly (not on its joint) stood in the boom's way: 0°."""
    from mathutils import Vector
    scene = project("crane_a")
    f = A.look(scene)
    p = next(p for p in f.proposals if p.kind == "turn")
    M = A.Reading(scene).frame
    origin, direction = Vector(M[:3, :3] @ p.origin + M[:3, 3]), Vector((0, 1, 0))
    ob = {str(o.get("fr_name") or o.name): o for o in scene.objects}
    boom = joints.create(scene, "ROTATE", [ob["BOOM.ASM"]], origin, direction, ref=ob["BOOM.PIN"], name="Boom")
    bpy.context.view_layer.update()
    before = free_way.find(scene, boom).text()
    joints.create(scene, "SLIDE", [ob["TROLLEY.ASM"]], Vector((3.5, 1.5, 2.65)), Vector((1, 0, 0)), name="Trolley",
                  base=ob["BOOM.ASM"])
    bpy.context.view_layer.update()
    boom = next(j for j in scene.fresing.joints if j.kind == "ROTATE")
    r = free_way.Reading(scene, boom)
    assert "TROLLEY" in r.names[0] and "TROLLEY" not in r.names[1]
    assert free_way.find(scene, boom).text() == before


def test_the_free_way_agrees_with_the_clash_check():
    """Along the way nothing is a clash by the clash check's own measure; just past its end something is."""
    import numpy as np

    from fresing_render.core import clash as C
    from fresing_render.core import clash_pairs as CP
    from fresing_render.core import free_way as FW
    scene = project("crane_a")
    f = A.look(scene)
    r = A.Reading(scene)
    while not r.step(1):
        pass
    st, looked = CP.MeshStore(), 0
    P = [FW.add(st, ob.data.name, r.shapes[ob.data.name].points, r.shapes[ob.data.name].tris, M)
         for ob, M in zip(r.objs, r.world)]

    def clashes(p, mv, sl, s, base):
        F_, G = FW._frame(p.origin, p.direction), np.eye(4)
        if p.kind == "slide":
            G[2, 3] = s
        else:
            G[:2, :2] = [[math.cos(s), -math.sin(s)], [math.sin(s), math.cos(s)]]
        D = np.linalg.inv(F_) @ G @ F_
        box = [C.world_boxes(np.array([m for _n, m in side]), np.array([st.lo[n] for n, _m in side]),
                             np.array([st.hi[n] for n, _m in side])) for side in ([(n, D @ m) for n, m in mv], sl)]
        for i, j in C.box_pairs(*box[0], *box[1]):
            a, b, rest = st[mv[i][0]], st[sl[j][0]], np.linalg.inv(mv[i][1]) @ sl[j][1]
            deep = CP.narrow(a, b, np.linalg.inv(D @ mv[i][1]) @ sl[j][1])[0]
            if deep > C.DEPTH:
                if (i, j) not in base:
                    base[(i, j)] = CP.narrow(a, b, rest, fine=True)[0]
                if C.is_clash(deep, base[(i, j)]):
                    return True
        return False
    for p in f.proposals:
        if p.kind not in ("slide", "turn"):
            continue
        mv, sl = [P[i] for i in p.moving], [P[i] for i in range(len(P)) if i not in set(p.moving)]
        w, base = FW.free_way(p.kind, p.origin, p.direction, mv, sl, st), {}
        for e, sign in ((w.minus, -1), (w.plus, 1)):
            top = min(e.way, 2 * math.pi if p.kind == "turn" else 1.5)
            assert not any(clashes(p, mv, sl, sign * top * q, base) for q in (0.3, 0.7, 0.95, 0.999)), (p.id, sign)
            if not e.open:
                per = 1.0 if p.kind == "slide" else max(e.radius, 0.001)
                assert any(clashes(p, mv, sl, sign * (e.way + x / per), base) for x in (0.0015, 0.006, 0.02)), (p.id, sign)
                looked += 1
    assert looked >= 2
