"""Task 0532d piece E (independent tests, from DESIGN.md section 6 and the Lead's review Q6 – 0550 row 22): a new
cable's speed joint sits on the cable's OWN model, at the cable's start, its arrow along the cable's first direction;
its arrow's label reads the metres paid out. Before: the joint went to the first model in the project, at that
model's origin (the lay line drawn beside a crane moved 9 m got its joint on the crane's base, 10 m from the cable).

Public test models only: `test_crane_a.step` (the first model, moved 9 m), `test_lay.step` (a drawn cable wound on
its carousel), `test_moving.step` (a CAD cable read from the model).
"""
import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
pytest.importorskip("OCP")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fresing_render  # noqa: E402
from fresing_render.blender import build, flex, joint_show, joints, paths  # noqa: E402

DATA = os.path.join(HERE, "data")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def fresh(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(folder)
    return sc


def import_step(sc, name, move=None):
    before = {o.name for o in build.model_roots(sc)}
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, name), quality="draft") == {"FINISHED"}
    update()
    root = next(o for o in build.model_roots(sc) if o.name not in before)
    if move is not None:
        root.location += Vector(move)
        update()
    return root


def lay_root(sc):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == "TEST.LAY")


def frame_of(sc, item):
    j = joints.find(sc, item.joint)
    assert j is not None and j.frame is not None
    return j, np.array(j.frame.matrix_world, dtype=float)


def first_direction(line):
    line = np.asarray(line, float)
    gone = np.linalg.norm(line - line[0], axis=1)
    k = int(np.argmax(gone > 0.01))
    d = line[k] - line[0]
    return d / np.linalg.norm(d)


def root_above(ob):
    while ob is not None and not ob.get(build.PROP_ROOT):
        ob = ob.parent
    return ob


# ---------------------------------------------------------------------------------------------------------------------
# a drawn cable on the second model
# ---------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def two(tmp_path_factory):
    """The crane first, moved 9 m; the lay line second, its cable drawn (on deck) and wound on the carousel."""
    sc = fresh(tmp_path_factory.mktemp("joint_place_two"))
    crane = import_step(sc, "test_crane_a.step", move=(9.0, 0.0, 0.0))
    lay = import_step(sc, "test_lay.step")
    assert build.model_roots(sc)[0] == crane                    # the crane is the "first model"
    made = paths.set_up_lay_line(sc, sea=False)
    update()
    return sc, made, crane.name, lay.name


def test_a_new_cables_joint_sits_on_the_cables_own_model(two):
    sc, made, crane, lay = two
    it = paths.find(sc, made["cable"])
    assert it.made_joint
    j, _m = frame_of(sc, it)
    assert j.frame.parent is not None and j.frame.parent.name == lay, (j.frame.parent, lay)
    assert root_above(j.frame).name == lay
    assert root_above(j.motion).name == lay
    assert not len(j.members)                                    # (it still moves nothing)


@pytest.mark.xfail(strict=True, reason="paths.place_joint places the joint by geo['line'] – the route as read before the "
                   "spool takes the cable's start (spool.after_read): on the lay line the arrow stands on the wound coil "
                   "0.8 m before where the cable leaves the carousel, its axis 29 degrees off the cable's first direction")
def test_its_arrow_stands_at_the_cables_start_along_its_first_direction(two):
    sc, made, _crane, _lay = two
    it = paths.find(sc, made["cable"])
    j, m = frame_of(sc, it)
    line = paths.shape_now(sc, it)
    assert len(line) > 2
    at = m[:3, 3]
    crane_root = sc.objects[two[2]]
    assert np.linalg.norm(at - np.array(crane_root.matrix_world.translation)) > 5.0   # not on the crane's base
    assert np.linalg.norm(at - line[0]) < 0.25, (at, line[0])
    axis = m[:3, 2] / np.linalg.norm(m[:3, 2])                   # a joint's axis: its frame's z (joints.axis_matrix)
    assert float(axis @ first_direction(line)) > math.cos(math.radians(10.0)), (axis, first_direction(line))
    # what the arrow draws from: the joint's frame
    assert np.allclose(np.array(j.frame.matrix_world.translation), at)


def test_the_joint_moves_with_its_own_model(two):
    sc, made, crane, lay = two
    it = paths.find(sc, made["cable"])
    _j, before = frame_of(sc, it)
    root = sc.objects[lay]
    root.location.y += 5.0
    update()
    try:
        _j, after = frame_of(sc, paths.find(sc, made["cable"]))
        assert np.allclose(after[:3, 3] - before[:3, 3], [0.0, 5.0, 0.0], atol=1e-4)
        sc.objects[crane].location.x += 3.0                    # the other model moved: the joint stays
        update()
        _j, after2 = frame_of(sc, paths.find(sc, made["cable"]))
        assert np.allclose(after2[:3, 3], after[:3, 3], atol=1e-5)
    finally:
        root.location.y -= 5.0
        sc.objects[crane].location.x -= 3.0
        update()


def test_the_joints_label_reads_metres_paid_out(two, monkeypatch):
    sc, made, _crane, _lay = two
    it = paths.find(sc, made["cable"])
    j = joints.find(sc, it.joint)
    was = joints.get_value(j)
    try:
        joints.set_value(j, 2.0)
        update()
        monkeypatch.setattr(joint_show, "shown_joint", lambda: joints.find(sc, it.joint))
        text = joint_show.label()
        assert text.startswith(j.name) and text.endswith("paid out"), text
        assert "2.00 m" in text and "mm" not in text, text
        joints.set_value(j, 12.5)
        assert "12.50 m paid out" in joint_show.label()
        # a joint that moves parts keeps its own value text
        arm = joints.find(sc, made["arm"])
        monkeypatch.setattr(joint_show, "shown_joint", lambda: arm)
        assert "paid out" not in joint_show.label()
    finally:
        joints.set_value(joints.find(sc, it.joint), was)
        update()


def test_a_cable_read_again_keeps_its_joint(two):
    """Read from the CAD again (``read_cad(update=True)``): the joint is placed only when the cable is made."""
    sc, made, _crane, _lay = two
    it = paths.find(sc, made["cable"])
    j, m0 = frame_of(sc, it)
    root = sc.objects[two[3]]
    with joints._batch(sc, objs=[root]):
        # the user moved the joint's arrow by hand (a slide joint's place is the user's)
        joints._set_world(j.frame, j.frame.matrix_world @ Matrix.Translation((0.0, 0.0, 0.3)),
                          joints.world_of(sc, root))
    update()
    _j, m1 = frame_of(sc, paths.find(sc, made["cable"]))
    paths.read_cad(sc, paths.find(sc, made["cable"]), paths.find(sc, made["cable"]).part, update=True)
    update()
    _j, m2 = frame_of(sc, paths.find(sc, made["cable"]))
    assert np.allclose(m2, m1, atol=1e-5)


# ---------------------------------------------------------------------------------------------------------------------
# a CAD cable read on the second model
# ---------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def cad_second(tmp_path_factory):
    """The lay line first (nothing drawn), the moving-part model second: its CAD cable 'Cable end' read and hung into
    the sea, the lift wire read too."""
    sc = fresh(tmp_path_factory.mktemp("joint_place_cad"))
    lay = import_step(sc, "test_lay.step")
    moving = import_step(sc, "test_moving.step", move=(0.0, 30.0, 0.0))
    assert build.model_roots(sc)[0] == lay
    made = paths.set_up_moving_model(sc, with_let_go=False)
    update()
    return sc, made, lay.name, moving.name


def test_a_cad_cables_joint_sits_on_its_own_model_at_its_start(cad_second):
    sc, _made, lay, moving = cad_second
    for name in (paths.MOVING_CABLE, paths.MOVING_WIRE):
        it = paths.find(sc, name)
        j, m = frame_of(sc, it)
        assert root_above(j.frame).name == moving, (name, root_above(j.frame).name)
        line = paths.shape_now(sc, it)
        assert np.linalg.norm(m[:3, 3] - line[0]) < 0.25, (name, m[:3, 3], line[0])
        axis = m[:3, 2] / np.linalg.norm(m[:3, 2])
        assert float(axis @ first_direction(line)) > math.cos(math.radians(10.0)), name
        assert np.linalg.norm(m[:3, 3] - np.array(sc.objects[lay].matrix_world.translation)) > 10.0


# ---------------------------------------------------------------------------------------------------------------------
# a cable given an existing joint keeps it where it is
# ---------------------------------------------------------------------------------------------------------------------

def test_a_cable_drawn_with_an_existing_joint_keeps_it_where_it_was(tmp_path):
    sc = fresh(tmp_path)
    crane = import_step(sc, "test_crane_a.step", move=(9.0, 0.0, 0.0))
    import_step(sc, "test_lay.step")
    w = crane.matrix_world
    with joints._batch(sc, objs=[crane]):
        j = joints.create(sc, "SLIDE", [], w @ Vector((1.0, 2.0, 0.5)), (w.to_3x3() @ Vector((0.0, 1.0, 0.0))),
                          name="Payout", base=crane, allow_empty=True)
    update()
    j = joints.find(sc, "Payout")
    parent0 = j.frame.parent
    m0 = np.array(j.frame.matrix_world, dtype=float)
    start, wheels = paths.lay_clicks(sc, lay_root(sc))
    item, _notes = paths.draw_cable(sc, start, wheels, None, name="Lay cable", look="POWER", diameter=0.12,
                                    wind=True, joint="Payout")
    update()
    it = paths.find(sc, item.name)
    assert it.joint == "Payout" and not it.made_joint
    j = joints.find(sc, "Payout")
    assert j.frame.parent == parent0
    assert np.allclose(np.array(j.frame.matrix_world, dtype=float), m0, atol=1e-6)
