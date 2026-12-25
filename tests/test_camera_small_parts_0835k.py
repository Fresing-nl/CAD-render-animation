"""Task 0835k (review 0829c): a part of 8 or 30 mm fills the picture like a big one (the camera no longer stops 10 cm
away)."""

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import cameras  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def box(size: float):
    half = size / 2.0
    return np.array([(x, y, z) for x in (-half, half) for y in (-half / 3, half / 3) for z in (-half / 3, half / 3)])


@pytest.mark.parametrize("size", [0.008, 0.03, 0.2, 8.0])
def test_a_small_part_fills_the_picture_like_a_big_one(size):
    scene = bpy.context.scene
    pts = box(size)
    cam = cameras.add_camera(scene, "ISO")
    cameras.fit(cam, scene, points=pts, margin=1.25)
    bpy.context.view_layer.update()
    share = cameras.reach(cam, cameras.aspect_of(scene), pts)
    assert 0.70 <= share <= 0.85, f"{size * 1000:.0f} mm fills {share:.0%}"
    bpy.data.objects.remove(cam)
