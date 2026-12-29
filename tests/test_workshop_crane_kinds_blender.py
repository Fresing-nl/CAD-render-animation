"""Task 0626a: jib and gantry cranes in Blender (``blender/workshop_crane.py``): the slew is a Rotate joint, the travel a
Slide joint, both stop at their limits; the hook hangs where the shape module says at every value with the rope at its
block; poses, the lead motion "Lift and move" and a built animation work as for the overhead crane; another size keeps
the joints, another kind makes them again; what a project keeps is the crane's choices.
"""

import json
import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, clash, joints, lead_motions, states  # noqa: E402
from fresing_render.blender import workshop_crane as wc  # noqa: E402
from fresing_render.core import workshop_crane as core  # noqa: E402
from fresing_render.core import workshop_crane_kinds as kinds  # noqa: E402

KEYS = ("bridge", "trolley", "hoist")
AT = Matrix.Translation((3.0, -2.0, 0.5)) @ Matrix.Rotation(math.radians(30.0), 4, "Z")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    return sc


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def put(sc, root, *values):
    for key, v in zip(KEYS, values):
        joints.set_value(wc.joint(sc, root, key), v)
    update()


def values(sc, root):
    return tuple(joints.get_value(wc.joint(sc, root, k)) for k in KEYS)


def drawn(ob):
    """The object's points as drawn, in the world."""
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    ev.to_mesh_clear()
    m = np.array(ob.matrix_world)
    return v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


def model(c, group, name, b, t, h):
    """The points of a moving piece from the shape module alone, brought to the joints' values."""
    s = core.sizes(c)
    v = next(p for p in core.parts(c)[group] if p.name == name).mesh.v.copy()
    if group == "hook":
        v[:, 2] -= h
    if c.kind in kinds.JIBS:
        if group != "bridge":
            v[:, 0] += t
        ca, sa = math.cos(b), math.sin(b)
        x, y = v[:, 0] - s.axis, v[:, 1].copy()
        v[:, 0], v[:, 1] = s.axis + ca * x - sa * y, sa * x + ca * y
    else:
        v[:, 0] += b
        if group != "bridge":
            v[:, 1] += t
    m = np.array(AT)
    return v @ m[:3, :3].T + m[:3, 3]


@pytest.mark.parametrize("kind", kinds.JIBS + kinds.GANTRIES)
def test_the_joints_reach_both_limits_and_the_parts_go_along(scene, kind):
    c = kinds.start(kind, control="RADIO")
    root = wc.make(scene, c, at=AT)
    update()
    assert root.name == kinds.NAMES[kind]
    j = wc.joint(scene, root, "bridge")
    assert j.kind == ("ROTATE" if kind in kinds.JIBS else "SLIDE")
    assert j.name == f"{root.name} {'slew' if kind in kinds.JIBS else 'travel'}"
    assert wc.joint(scene, root, "slew") == j == wc.joint(scene, root, "travel")
    names = {wc.objects(root)[k].name for k in ("runway", "bridge")}
    assert names == {kinds.GROUP_NAMES[kind][k] for k in ("runway", "bridge")}
    lim = core.sizes(c).limits
    something = {"bridge": next(p.name for p in core.parts(c)["bridge"]), "trolley": "Trolley frame", "hook": "Hook block"}
    for pick in (0, 1):
        want = tuple(lim[k][pick] for k in KEYS)
        put(scene, root, *(w + (5.0 if pick else -5.0) for w in want))       # further than it goes: it stops there
        assert values(scene, root) == pytest.approx(want, abs=1e-5)
        got = wc.hook_point(scene, root)
        assert (got - AT @ Vector(core.hook_point(c, *want))).length < 1e-4
        for group, name in something.items():
            assert np.abs(drawn(wc.objects(root)[f"{group}/{name}"]) - model(c, group, name, *want)).max() < 2e-4, name
        low, axis = wc.rope_reach(root)
        assert low == pytest.approx(axis, abs=2e-3)
        rope = drawn(wc.objects(root)["rope/Hoist rope"])
        assert np.hypot(*(rope[:, :2].mean(axis=0) - np.array(got[:2]))) < 1e-4       # plumb over the hook


@pytest.mark.parametrize("kind", kinds.JIBS + kinds.GANTRIES)
def test_lift_and_move_poses_and_a_built_animation(scene, kind):
    c = kinds.start(kind, control="RADIO")
    root = wc.make(scene, c)
    if kind in kinds.JIBS:
        pick, place = Vector((2.0, -2.4, 0.9)), Vector((2.1, 2.2, 1.1))
    else:
        pick, place = Vector((4.0, -1.5, 0.9)), Vector((12.0, 1.5, 1.2))
    update()
    states.save_pose(scene, "Parked")
    lm = wc.lift_and_move(scene, root, pick, place, seconds=2.0)
    for at, want in ((0.0, pick), (100.0, place)):
        lm.position = at
        update()
        assert (wc.hook_point(scene, root) - want).length < 1e-3, (kind, at)
    lm.position = 50.0
    update()
    mid = wc.hook_point(scene, root)
    assert mid.z > core.sizes(c).hook_high - 0.6
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = "Lift", "25", 0.0
    lead_motions.add_step(scene, a, lm, 0.0, 100.0, start=0.0, seconds=2.0)
    animation.bake(scene, a)
    scene.frame_set(scene.frame_end)
    update()
    assert (wc.hook_point(scene, root) - place).length < 2e-3
    animation.clear_keys(scene)
    states.apply_pose(scene, "Parked")
    update()
    assert values(scene, root) == pytest.approx((0.0, 0.0, 0.0), abs=1e-6)


def test_the_arm_goes_the_short_way_and_a_gantrys_hook_over_its_sill(scene):
    c = kinds.start("JIB_PILLAR", slew_from=-360.0, slew_to=360.0)
    root = wc.make(scene, c)
    a, b = (Vector((2.0 * math.cos(math.radians(d)), 2.0 * math.sin(math.radians(d)), 1.0)) for d in (170.0, -170.0))
    row = wc.lift_rows(scene, root, a, b)[1]
    assert abs(row.v1 - row.v0) == pytest.approx(math.radians(20.0), abs=1e-4)
    g = kinds.start("GANTRY", capacity_t=5.0, span=12.0, height=6.0, cant_low=3.5, cant_high=3.5)
    assert g.cant_low == 3.5
    root = wc.make(scene, g)
    rows = wc.lift_rows(scene, root, Vector((5.0, -9.0, 0.9)), Vector((9.0, 0.0, 0.9)), clear=5.0)
    assert core.sizes(g).hook_high - rows[0].v1 >= core.hook_clear(g) - 1e-6 > 0.5
    rows = wc.lift_rows(scene, root, Vector((5.0, -1.0, 0.9)), Vector((9.0, 1.0, 0.9)), clear=2.0)
    assert rows[0].v1 == pytest.approx(2.0)                              # (between the legs nothing is in its way)


def test_another_size_keeps_the_joints_another_kind_makes_them_again(scene):
    c = kinds.start("JIB_PILLAR")
    root = wc.make(scene, c, at=AT)
    put(scene, root, 1.0, 1.0, 0.5)
    old = {k: wc.joint(scene, root, k).name for k in KEYS}
    motion = wc.joint(scene, root, "bridge").motion
    wc.remake(scene, root, kinds.replace(c, reach=6.0, height=4.0))
    update()
    assert wc.joint(scene, root, "bridge").motion is motion
    assert values(scene, root) == pytest.approx((1.0, 1.0, 0.5), abs=1e-5)
    c = wc.crane_of(root)
    assert (wc.hook_point(scene, root) - AT @ Vector(core.hook_point(c, 1.0, 1.0, 0.5))).length < 1e-4
    # a sector smaller than where the arm stands
    c = wc.crane_of(wc.remake(scene, root, kinds.replace(c, slew_from=-20.0, slew_to=30.0)))
    assert values(scene, root)[0] == pytest.approx(math.radians(30.0), abs=1e-5)
    # pillar → wall: still a slew; its axis moves; the names and the values stay
    wc.remake(scene, root, kinds.replace(c, kind="JIB_WALL"))
    update()
    c = wc.crane_of(root)
    assert c.kind == "JIB_WALL" and {k: wc.joint(scene, root, k).name for k in KEYS} == old
    v = values(scene, root)
    assert v[0] == pytest.approx(math.radians(30.0), abs=1e-5)
    assert (wc.hook_point(scene, root) - AT @ Vector(core.hook_point(c, *v))).length < 1e-4
    assert np.abs(drawn(wc.objects(root)["hook/Hook block"]) - model(c, "hook", "Hook block", *v)).max() < 2e-4
    # a jib → a gantry: a travel is no slew
    n = len(scene.fresing.joints)
    for kind, first in (("GANTRY", "travel"), ("BRIDGE", "bridge"), ("SEMI_GANTRY", "travel"), ("JIB_PILLAR", "slew")):
        c = wc.crane_of(root)
        root = wc.remake(scene, root, kinds.replace(c, kind=kind, capacity_t=2.0))
        update()
        c = wc.crane_of(root)
        assert c.kind == kind and len(scene.fresing.joints) == n == 3
        j = wc.joint(scene, root, "bridge")
        assert j.kind == ("ROTATE" if first == "slew" else "SLIDE")
        assert wc.objects(root)["bridge"].name == core.group_names(c)["bridge"]
        assert {k.split("/", 1)[1] for k in wc.objects(root) if "/" in k} == \
            {p.name for ps in core.parts(c).values() for p in ps}
        lim = core.sizes(c).limits
        put(scene, root, *(lim[k][1] for k in KEYS))
        want = tuple(lim[k][1] for k in KEYS)
        assert np.abs(drawn(wc.objects(root)["hook/Hook block"]) - (
            model(c, "hook", "Hook block", *want))).max() < 2e-4, kind
        low, axis = wc.rope_reach(root)
        assert low == pytest.approx(axis, abs=2e-3)
    wc.remove(scene, root)
    assert not wc.cranes(scene) and not scene.fresing.joints


def test_a_project_keeps_the_choices(scene, tmp_path):
    for i, kind in enumerate(kinds.JIBS + kinds.GANTRIES):
        wc.make(scene, kinds.start(kind), at=(0.0, 30.0 * i, 0.0))
    want = {r.name: wc.crane_of(r) for r in wc.cranes(scene)}
    assert len(want) == 4 and len(scene.fresing.joints) == 12
    path = str(tmp_path / "cranes.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert {r.name: wc.crane_of(r) for r in wc.cranes(sc)} == want
    for r in wc.cranes(sc):
        data = json.loads(r[wc.TAG])
        assert data["kind"] == want[r.name].kind
        lim = core.sizes(want[r.name]).limits
        put(sc, r, *(lim[k][1] for k in KEYS))
        low, axis = wc.rope_reach(r)
        assert low == pytest.approx(axis, abs=2e-3)


def test_the_clash_check_finds_nothing_along_a_jibs_whole_way(scene):
    """The app's own clash check over a slew from limit to limit with the trolley running out and the hook going down."""
    from fresing_render.core import lead_motions as lm_core
    c = kinds.start("JIB_WALL")
    root = wc.make(scene, c)
    lim = core.sizes(c).limits
    n = {k: wc.joint(scene, root, k).name for k in KEYS}
    lm = lead_motions.add(scene, "Round", [lm_core.Row(n["bridge"], *lim["bridge"], 0.0, 100.0, "LINEAR", 1),
                                           lm_core.Row(n["trolley"], *lim["trolley"], 0.0, 100.0, "LINEAR", 1),
                                           lm_core.Row(n["hoist"], *lim["hoist"], 0.0, 60.0, "LINEAR", 1)], seconds=2.0)
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = "Round", "25", 0.0
    lead_motions.add_step(scene, a, lm, 0.0, 100.0, start=0.0, seconds=2.0)
    animation.bake(scene, a)
    rows = clash.check(scene, store=False).rows
    assert not rows, [(x.a, x.b, round(x.depth * 1000, 2)) for x in rows][:5]


def test_build_parts_know_their_crane(scene):
    root = wc.make(scene, kinds.start("GANTRY"))
    parts = [ob for ob in build.iter_parts(scene) if wc.PART in ob]
    assert {ob[wc.PART] for ob in parts} == {k for k in wc.objects(root) if "/" in k}
