"""1055b. Count trips through the whole CAD pose and check the rebuilt crane."""
import math

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import cylinders, joints, reimport  # noqa: E402
from fresing_render.pccheck import checks  # noqa: E402
from fresing_render.pccheck.long_day import Day  # noqa: E402


@pytest.fixture
def crane(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    try:
        day = Day(tmp_path)
        for action in ("import", "joint", "steps"):
            day.action(action)
        yield day
    finally:
        fresing_render.unregister()


def test_take_apart_once(crane, monkeypatch):
    sc = bpy.context.scene
    tip = checks._tip(sc)
    length = cylinders.length_now(sc.fresing.cylinders[0])
    original, pose = reimport._take_apart, joints._whole_cad_pose
    calls = []

    def count(scene):
        calls.append(scene.name)
        return pose(scene)

    def measured(scene, root):
        with monkeypatch.context() as m:
            m.setattr(joints, "_whole_cad_pose", count)
            return original(scene, root)

    monkeypatch.setattr(reimport, "_take_apart", measured)
    crane.action("update")
    assert len(sc.fresing.cylinders) == 1
    assert cylinders.is_valid(sc.fresing.cylinders[0])
    assert abs(cylinders.length_now(sc.fresing.cylinders[0]) - length) < 1e-5
    assert (checks._tip(sc) - tip).length < 1e-5
    assert abs(joints.get_value(sc.fresing.joints["Boom"]) - math.radians(20)) < 1e-5
    assert len(calls) == 1
