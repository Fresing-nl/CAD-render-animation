"""0668 H: task 0517 – a Brochure button takes a built film's Build off without a word.
Run: ~/venv/bin/python -m pytest -q -s -p no:cacheprovider tasks/0668/H_outputs/test_h_0517_brochure.py"""
import os
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.blender import animation, lesson, workspaces  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
CRANE = os.path.join(ROOT, "tests", "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def test_brochure_takes_the_build_off():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    lesson.run(scene, "crane")
    animation.bake(scene, scene.fresing.animations[0])
    print("built before:", animation.has_keys(scene))
    assert bpy.ops.fresing.brochure.get_rna_type().properties.keys()
    bid = [p for p in bpy.ops.fresing.brochure.get_rna_type().properties.keys() if p != "rna_type"]
    print("brochure props:", bid)
    from fresing_render.core import sales as core
    first = next(iter(core.BROCHURES))
    res = bpy.ops.fresing.brochure(**{bid[0]: first})
    print("brochure:", res, "| built after:", animation.has_keys(scene), "| message:", scene.fresing.last_message)
    assert not animation.has_keys(scene)
