"""Task 0694 (review 0667 lead #11): ``joints.rest_hints`` works out what the new joint moves ONCE per call – before,
``moved_objects(scene, j)`` ran again for every member of every other joint (a list comprehension called it per
object). Test crane (tests/data), Blender as a Python module."""

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import joints, tour  # noqa: E402

CRANE_A = os.path.join(os.path.dirname(__file__), "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def test_rest_hints_reads_the_new_joints_parts_once(monkeypatch):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    tour._boom_joint(sc)
    others = [o for o in sc.objects if o.get("fr_kind") == "assembly" and o.get("fr_name") in ("COVER.ASM",)]
    t = tour._ob(sc, "TROLLEY.ASM")
    j = joints.create(sc, "SLIDE", [t], t.matrix_world.translation.copy(), Vector((1, 0, 0)), name="Trolley")
    for k, o in enumerate(others):                      # (more joints to look at, if the crane has them)
        joints.create(sc, "ROTATE", [o], o.matrix_world.translation.copy(), Vector((0, 0, 1)), name=f"Other {k}")
    calls = []
    real = joints.moved_objects

    def counted(scene, x):
        calls.append(x.name)
        return real(scene, x)
    monkeypatch.setattr(joints, "moved_objects", counted)
    hints = joints.rest_hints(sc, j)
    assert [h["sitter"] for h in hints] == ["Trolley"], hints
    assert calls.count("Trolley") == 1, calls
    assert "first 4000" in open(joints.__file__, encoding="utf-8").read()     # the comment says what the code does
