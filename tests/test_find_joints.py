"""Find joints… (task 0754): the tick list, what is there already, and Make on the test models.

The core part (``core/find_joints.py``) runs without Blender; the rest with Blender as a module. The window, the arrows'
pixels and Ctrl+Z: ``tools/ui_test_find_joints.py``."""

import math
import os

import numpy as np
import pytest

from fresing_render.core import auto_joints as AJ
from fresing_render.core import find_joints as F

DATA = os.path.join(os.path.dirname(__file__), "data")


def _row(rid, alternatives=(), ticked=True, doubts=""):
    return F.Row(rid, AJ.TURN, rid, 1, "", doubts, alternatives=alternatives, ticked=ticked)


def test_one_tick_between_alternatives():
    rows = [_row("J1", ("J2",)), _row("J2", ticked=False), _row("J3", doubts="loose")]
    assert [r.state for r in rows] == [F.TICKED, F.OFF, F.DOUBT]
    assert F.tick(rows, "J2") and [r.ticked for r in rows] == [False, True, True]
    F.tick(rows, "J2")
    assert [r.ticked for r in rows] == [False, False, True]
    F.tick_all(rows, True)
    assert [r.ticked for r in rows] == [True, False, True]
    F.tick_all(rows, False)
    assert not any(r.ticked for r in rows) and not F.tick(rows, "J9")
    assert F.summary(rows) == "3 found, 0 ticked, 1 with a doubt"


def test_the_same_axis():
    z, x = (0, 0, 1), (1, 0, 0)
    assert F.same_axis(AJ.TURN, (0, 0, 0), z, (0, 0, 5), (0, 0, -1))              # one line, the other way round
    assert not F.same_axis(AJ.TURN, (0, 0, 0), z, (0.01, 0, 0), z)                # 10 mm beside it
    assert F.same_axis(AJ.SLIDE, (0, 0, 0), z, (0.5, 0, 0), z)                    # a slide has no line
    assert not F.same_axis(AJ.SLIDE, (0, 0, 0), z, (0, 0, 0), x)


def test_the_ring_turns_the_right_way():
    """The arrow head points the way a plus angle turns (right-hand rule); all of it near the axis' middle."""
    d = np.array([0.0, 0.0, 1.0])
    ln = F.turn_lines((1, 2, 3), d, 0.5)
    assert ln.shape[1] == 3 and len(ln) % 2 == 0 and np.abs(ln - (1, 2, 3)).max() <= 0.5
    a, b = ln[2] - (1, 2, 3), ln[3] - (1, 2, 3)                                   # the ring's first piece
    assert np.cross(a, b) @ d > 0
    assert len(F.slide_lines((0, 0, 0), d, 1.0)) % 2 == 0


# ------------------------------------------------------------------------------------------------ in Blender

bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module", autouse=True)
def addon():
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _model(name):
    import addon_utils

    from fresing_render.blender import workspaces
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, f"test_{name}.step"), quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    return scene


def _places(scene):
    bpy.context.view_layer.update()
    return {o.name: np.array(o.matrix_world) for o in scene.objects if o.type == "MESH"}


def _off(a, b):
    return max(np.abs(a[k] - b[k]).max() for k in a)


def _parts(scene, j):
    from fresing_render.blender import joints, own_chain
    return {o.name for o in own_chain.parts_below(joints.moved_objects(scene, j)) if o.type == "MESH"}


# model -> (kind of every row, what is made: joints, cylinders, mechanisms)
MODELS = {"crane_a": ("turn slide cylinder", 2, 1, 0), "mill": ("slide slide turn slide", 4, 0, 0),
          "gantry": ("slide slide slide turn", 4, 0, 0), "cylinder_a": ("turn cylinder cylinder cylinder", 1, 3, 0),
          "linkage_a": ("turn turn turn slide cylinder mechanism mechanism", 4, 1, 2)}


@pytest.mark.parametrize("name", sorted(MODELS))
def test_make_what_is_found(name):
    from fresing_render.blender import auto_joints as A
    from fresing_render.blender import joints
    kinds, nj, nc, nm = MODELS[name]
    scene = _model(name)
    before = _places(scene)
    f = A.look(scene)
    assert " ".join(r.kind for r in A.rows()) == kinds, [r.title() for r in A.rows()]
    assert not len(scene.fresing.joints) and _off(before, _places(scene)) == 0         # looking changes nothing
    names = A._S["names"]
    want = {r.id: {names[i] for i in f.get(r.id).moving} for r in A.rows()}
    own = {names[i] for p in f.proposals for i in A._own_parts(p)}      # moved by a cylinder / mechanism itself
    rides = {r.id: r.rides_on for r in A.rows()}
    A.tick_all(True)                                                   # also what only a name speaks for (the trolley)
    res = A.make(scene)
    assert not res["failed"] and not res["notes"], res
    got = [k for _r, k, _n in res["made"]]
    assert [got.count(k) for k in ("joint", "cylinder", "mechanism")] == [nj, nc, nm]
    assert len(scene.fresing.cylinders) == nc and len(scene.fresing.mechanisms) == nm
    assert _off(before, _places(scene)) < 2e-5, "making joints moved parts"
    made = {r: n for r, _k, n in res["made"]}
    for rid, kind, jname in res["made"]:
        if kind != "joint":
            continue
        j = joints.find(scene, jname)
        assert _parts(scene, j) - own == want[rid] - own, rid
        if rides[rid] in made:                                         # the joint below takes it along
            low = joints.find(scene, made[rides[rid]])
            a = joints.axis_world(j)[0].copy()
            joints.set_value(low, 0.05)
            bpy.context.view_layer.update()
            assert (joints.axis_world(j)[0] - a).length > 1e-4 or low.kind == "ROTATE", rid
            joints.set_value(low, 0.0)
            bpy.context.view_layer.update()
    assert "Nothing" not in A.says(res)
    assert res["record"]                                               # never saved: no review folder, and it says so
    A.look(scene)
    assert not A.rows() and A.there(), "proposed again"
    A.forget()


def _crane_z(scene, j, degrees):
    from fresing_render.blender import joints
    joints.set_value(j, math.radians(degrees))
    bpy.context.view_layer.update()
    ob = next(o for o in scene.objects if o.get("fr_name") == "TROLLEY" and o.type == "MESH")
    return ob.matrix_world.translation.z


def test_plus_is_up_and_a_joint_that_is_there_is_never_changed():
    from fresing_render.blender import auto_joints as A
    from fresing_render.blender import cylinders, joints
    scene = _model("crane_a")
    A.look(scene)
    assert [(r.id, r.ticked) for r in A.rows()] == [("J1", True), ("J3", False), ("C1", True)]
    A.tick("C1")                                                       # only the boom
    res = A.make(scene, record=False)
    assert [m[0] for m in res["made"]] == ["J1"] and not len(scene.fresing.cylinders)
    j = scene.fresing.joints[0]
    assert "HYDRAULIC CYLINDER.ROD" in _parts(scene, j)                # not ticked: the rod stays with the boom
    assert _crane_z(scene, j, 20) > _crane_z(scene, j, 0) + 0.1
    A.look(scene)
    assert [r.id for r in A.rows()] == ["J3", "C1"] and A.there() == [j.name]
    res = A.make(scene, record=False)                                  # the rod is the boom's: a joint there is never changed
    assert not res["made"] and "remove it from that joint first" in res["failed"][0][1], res
    assert len(scene.fresing.joints) == 1 and not len(scene.fresing.cylinders)
    A.forget()


def test_a_posed_model_is_read_in_its_cad_pose_and_keeps_its_pose():
    from fresing_render.blender import auto_joints as A
    from fresing_render.blender import joints
    scene = _model("gantry")
    A.look(scene)
    A.tick("J3")
    A.tick("J4")
    assert len(A.make(scene, record=False)["made"]) == 2
    for j in scene.fresing.joints:
        joints.set_value(j, 0.2)
    bpy.context.view_layer.update()
    posed = _places(scene)
    A.look(scene)
    assert [r.kind for r in A.rows()] == ["slide", "turn"], [r.title() for r in A.rows()]
    res = A.make(scene, record=False)
    assert len(res["made"]) == 2 and not res["failed"] and not res["notes"], res
    assert [round(joints.get_value(j), 4) for j in scene.fresing.joints] == [0.2, 0.2, 0.0, 0.0]
    assert _off(posed, _places(scene)) < 2e-5
    A.forget()


@pytest.mark.parametrize("name", ["gantry", "crane_a"])
def test_looking_leaves_a_built_animation_alone(name):
    from fresing_render.blender import animation, joints, tour
    from fresing_render.blender import auto_joints as A
    scene = _model(name)
    A.look(scene)
    A.tick_all(True)
    assert not A.make(scene, record=False)["failed"]
    A.look(scene)
    there, places = A.there(), [p.matrix.copy() for p in A.finding().parts]
    j = scene.fresing.joints[0]
    a = scene.fresing.animations.add()
    a.name = "Test"
    tour._joint_step(a, j.name, 0.0, 1.0, 0.3)
    animation.bake(scene, a)
    scene.frame_set(scene.frame_end)
    assert scene.fresing.anim_baked and abs(joints.get_value(j)) > 0.01
    A.look(scene)
    assert scene.fresing.anim_baked and animation.has_keys(scene)          # not taken off by looking
    assert not A.rows() and A.there() == there, [r.title() for r in A.rows()]
    assert max(np.abs(p.matrix - q).max() for p, q in zip(A.finding().parts, places)) < 2e-5
    A.forget()


def test_an_unticked_support_is_said():
    from fresing_render.blender import auto_joints as A
    scene = _model("gantry")
    A.look(scene)
    A.tick("J1")
    res = A.make(scene, record=False)
    assert [m[0] for m in res["made"]] == ["J2", "J3", "J4"]
    assert len(res["notes"]) == 1 and "stands on the base: J1 was not made" in res["notes"][0], res["notes"]
    A.forget()


def test_a_name_alone_is_not_ticked_a_name_the_shapes_agree_with_is():
    from fresing_render.blender import auto_joints as A
    A.look(_model("sequence"))
    r = next(r for r in A.rows() if r.name == "SHAFT")
    assert r.source == "name" and F.SHAPES_TOO in r.why and r.ticked, r
    A.look(_model("crane_a"))
    r = next(r for r in A.rows() if r.name == "TROLLEY.ASM")
    assert r.source == "name" and F.SHAPES_TOO not in r.why and not r.ticked, r
    A.forget()


def test_only_the_selection_is_looked_at():
    from fresing_render.blender import auto_joints as A
    scene = _model("mill")
    x = next(o for o in scene.objects if o.get("fr_name") == "X.ASM")
    A.look(scene, [x])
    assert [(r.kind, r.name) for r in A.rows()] == [("slide", "X.ASM")]            # the selection moves, not its saddle
    assert "selection" in A.looked_at()
    res = A.make(scene, record=False)
    assert len(res["made"]) == 1 and not res["failed"], res
    assert "TABLE" in _parts(scene, scene.fresing.joints[0]) and "SADDLE" not in _parts(scene, scene.fresing.joints[0])
    A.forget()


def test_nothing_ticked_and_nothing_there_are_refused_in_words():
    from fresing_render.blender import auto_joints as A
    scene = _model("crane_a")
    with pytest.raises(RuntimeError, match="Look again"):
        A.make(scene)
    A.look(scene)
    A.tick_all(False)
    with pytest.raises(RuntimeError, match="Nothing is ticked"):
        A.make(scene)
    assert not len(scene.fresing.joints)
    A.forget()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with pytest.raises(RuntimeError, match="import a model first"):
        A.look(bpy.context.scene)
    A.forget()


def test_records_say_by_the_app(tmp_path):
    from fresing_render.blender import auto_joints as A
    from fresing_render.blender import review_things
    scene = _model("crane_a")
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "crane.blend"))
    A.look(scene)
    A.forget()
    assert not review_things.store(scene, make=False).exists()                      # looking saves nothing
    A.look(scene)
    res = A.make(scene)
    assert res["record"] == ""
    lines = review_things.store(scene).lines()
    runs = [x for x in lines if x["e"] == "run"]
    recs = [x for x in lines if x["e"] == "record"]
    assert len(runs) == 1 and runs[0]["helper"] == F.HELPER and len(recs) == 2
    assert all(r["run"] == runs[0]["id"] and r["op"] == "make" and r["state"] == "applied" for r in recs)
    assert "doubt" not in recs[0]["why"] and "but:" in recs[0]["why"]
    A.forget()


def test_the_job_runs_in_steps_and_can_be_stopped():
    from fresing_render.blender import auto_joints as A
    scene = _model("mill")
    A.start(scene)
    assert A.running() and "Reading" in A.text()
    A.stop()
    assert A.state() == "stopped" and not A.rows() and A._step() is None
    A.start(scene)
    import time
    t = time.time()
    while A.running() and time.time() - t < 60:
        A._step()
        time.sleep(0.01)
    assert A.state() == "done" and len(A.rows()) == 4, A.text()
    A.forget()
    if bpy.app.timers.is_registered(A._step):
        bpy.app.timers.unregister(A._step)


def test_the_tour_check():
    from fresing_render.blender.tour_sets import findjoints
    scene = _model("crane_a")
    assert "2 joints and 1 cylinder" in findjoints.check_crane(scene)
    assert not len(scene.fresing.joints) and not len(scene.fresing.cylinders)
