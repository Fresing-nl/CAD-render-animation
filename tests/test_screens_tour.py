"""Task 0579b4: the test model's screen (the tour stop "screen", the PC-check line scene.screens) – the screen sits on
the control panel's recess, the shipped test video is the one in tests/data, its frame code reads back."""

import filecmp
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import ops_import, screens  # noqa: E402
from fresing_render.core import screens as core  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CABINET = os.path.join(HERE, "data", "test_mill_cabinet.step")


def test_the_shipped_video_is_the_test_data_one():
    a, b = os.path.join(HERE, "data", core.TEST_VIDEO), screens.test_video()
    assert os.path.isfile(b) and filecmp.cmp(a, b, shallow=False)


def test_frame_code_reads_what_the_maker_writes():
    import sys
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from make_test_video import read_code
    rng = np.random.default_rng(3)
    for n in (0, 1, 25, 299, 2047, 4095):
        px = rng.random((180, 320, 3)) * 0.1
        bw, y0 = 320 // 16, 180 - max(8, 180 // 30)
        for i in range(12):
            if n >> i & 1:
                px[y0:178, (i + 2) * bw:(i + 3) * bw - 2] = 1.0
        assert core.frame_code(px) == read_code(px) == n


def test_a_screen_on_the_control_panel_reads_back():
    ops_import._ROOT_OVERRIDE[:] = []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    try:
        assert bpy.ops.fresing.import_step(filepath=CABINET, quality="draft") == {"FINISHED"}
        sc = bpy.context.scene
        it = screens.set_up_test_model(sc)
        x0, y0, x1, y1 = it.rect
        assert (x1 - x0) / (y1 - y0) == pytest.approx(16 / 9, rel=1e-6)
        assert 0.25 < x1 - x0 < 0.34                                     # on the 340 x 270 mm recess, clear of its edge
        (ob,) = [o for o in bpy.data.objects if screens.is_screen(o)]
        zs = [(ob.matrix_world @ v.co).z for v in ob.data.vertices]
        assert min(zs) > 1.43 and max(zs) < 1.70                         # the upper recess, not the key field's
        assert "frame 26 shows video frame" in screens.check_test_model(sc)
        sc.render.fps, sc.render.fps_base = 25, 1.0                      # at 25 fps frame 26 = video frame 25 exactly
        assert screens.shows(sc, it, 26).video_frame == 25
        assert "video frame 25" in screens.check_test_model(sc)
    finally:
        fresing_render.unregister()
