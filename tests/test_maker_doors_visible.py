"""Task 0622d: the doors' shared set-up and check (``maker_doors.set_up_test`` / ``check_places``) that the tour stop
"maker_doors" and the PC-check line maker.doors use, and the page's Open the doors button. Blender as a Python module."""

from __future__ import annotations

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _scene():
    from fresing_render.blender import maker_doors as MD, maker_workshop as MW, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    MD.set_up_test(sc)
    return sc


def test_the_shared_set_up_has_seven_doors_and_their_lead_motion():
    from fresing_render.blender import maker_doors as MD, maker_doors_motion
    sc = _scene()
    got = MD.check_places(sc)
    assert got["doors"] == 7 and got["joints"] == 8 and got["named"] == 8
    assert set(got["per"]) == set(MD.TEST_DOORS)
    assert got["worst"] < 1e-4
    lm = maker_doors_motion.find(sc)
    assert lm is not None and len(lm.rows) == 7


def test_the_check_follows_every_joint_and_finds_a_part_out_of_place():
    from fresing_render.blender import joints, maker_doors as MD
    sc = _scene()
    for oid in MD.TEST_DOORS:
        j = MD.joint(sc, oid)
        lo, hi = joints.limits(j)
        joints.set_value(j, lo + 0.6 * (hi - lo))
    got = MD.check_places(sc)
    assert got["worst"] < 1e-4, got["per"]
    lo, hi = got["top_panel"]
    assert hi - lo < 0.06                                                 # 60 % open: the top panel lies level
    leaf = MD.objects(sc, "o2")["leaf 1"]
    leaf.location.z += 0.01                                               # a leaf 10 mm off its hinge
    bad = MD.check_places(sc)
    assert bad["per"]["o2"] == pytest.approx(0.01, abs=1e-4)
    leaf.location.z -= 0.01
    j = MD.joint(sc, "o1")
    joints.set_value(j, 1.0)
    cur = MD.objects(sc, "o1")["curtain"]
    cur.modifiers[MD.MOD].show_viewport = False                          # the curtain no longer winds: caught
    assert MD.check_places(sc)["per"]["o1"] > 0.5


def test_the_camera_sees_the_front_doors():
    from mathutils import Vector

    from fresing_render.blender import maker_doors as MD
    from bpy_extras.object_utils import world_to_camera_view
    sc = _scene()
    cam = MD.test_camera(sc)
    bpy.context.view_layer.update()
    for oid in ("o1", "o2", "o3"):
        p = MD.objects(sc, oid)["door"].matrix_world.translation + Vector((0.0, 0.0, 1.0))
        u = world_to_camera_view(sc, cam, p)
        assert 0.0 < u.x < 1.0 and 0.0 < u.y < 1.0 and u.z > 0.0, oid


def test_open_the_doors_is_on_the_page_and_ready():
    from fresing_render.blender import ui_maker_workshop as U
    assert U.OPS["open_doors"][0] == "fresing.maker_open_doors"
    _scene()
    assert bpy.ops.fresing.maker_open_doors.poll()
