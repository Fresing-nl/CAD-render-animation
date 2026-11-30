"""Task 0398: a project with no coolant liquid pays ~nothing for the coolant's frame handlers.

The liquid's handler walked every object of the file at every frame (``liquid.objects()``: 5.5-6.6 ms a frame on the
11,228-part stress model) to find sheets to empty, also when no liquid had ever been shown. The coolant's and the
liquid lab's handlers stop at a scene setting. A project WITH liquid keeps hiding its sheets when the tick goes off.
"""
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import coolant, liquid, liquid_lab  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_homefile(use_empty=True)
    liquid.forget()
    sc = bpy.context.scene
    for i in range(50):
        sc.collection.objects.link(bpy.data.objects.new(f"part {i}", None))
    return sc


def _count(monkeypatch, module, name):
    calls = []
    real = getattr(module, name)

    def counted(*a, **k):
        calls.append(1)
        return real(*a, **k)
    monkeypatch.setattr(module, name, counted)
    return calls


@pytest.mark.parametrize("coolant_on", [False, True])
def test_no_liquid_no_scene_walk(scene, monkeypatch, coolant_on):
    scene.fresing.coolant.enabled = coolant_on
    scene.fresing.coolant.liquid_on = False
    walks = _count(monkeypatch, liquid, "objects")
    for f in range(1, 6):
        scene.frame_current = f
        liquid._on_frame_pre(scene, None)
    assert not walks, "the liquid's frame handler walked every object with no liquid in the project"


def test_liquid_switched_off_still_empties_its_sheets(scene, monkeypatch):
    scene.fresing.coolant.liquid_on = False
    liquid.runtime(scene)["shown"] = (1, 10, 0)      # liquid was drawn this session
    monkeypatch.setattr(liquid, "objects", lambda: ["a sheet"])
    hid = []
    monkeypatch.setattr(liquid, "hide", lambda sc: hid.append(sc))
    liquid._on_frame_pre(scene, None)
    assert hid == [scene]


def test_coolant_and_lab_handlers_stop_early(scene, monkeypatch):
    scene.fresing.coolant.enabled = False
    for module, name in ((coolant, "root"), (coolant, "refresh"), (liquid_lab, "draw")):
        monkeypatch.setattr(module, name, lambda *a, **k: pytest.fail(f"{name} ran with no coolant / no lab"))
    coolant._on_frame_pre(scene, None)
    coolant._on_frame(scene, None)
    liquid_lab._on_frame_pre(scene, None)


def test_handlers_ms_is_small_with_no_liquid(scene):
    for i in range(2000):
        scene.collection.objects.link(bpy.data.objects.new(f"more {i}", None))
    ms = liquid.handlers_ms(scene, frames=10)
    assert 0.0 <= ms < 0.5, f"{ms:.3f} ms a frame for the coolant's handlers with no liquid"
    assert scene.frame_current == 1
