import sys, time
import os; sys_ = __import__("sys"); sys_.path.insert(0, "/home/user/CAD-render-animation")
sys.path.insert(0, "/home/user/CAD-render-animation/tests")
import pytest
bpy = pytest.importorskip("bpy")
from fresing_render.blender import video, finish_view
from test_toolchange import manual
from test_gcode import addon, scene  # noqa
def test_cost(scene, tmp_path):
    a, b = manual(scene, tmp_path)
    b.gcode_tc_caption = True
    video.change_captions(a, scene)
    t = time.perf_counter()
    for _ in range(10):
        video.finishing_for_animation(scene, a)
    print("\nfinishing_for_animation with tc captions: %.1f ms per call" % ((time.perf_counter() - t) * 100))
    b.gcode_tc_caption = False
    t = time.perf_counter()
    for _ in range(10):
        video.finishing_for_animation(scene, a)
    print("without: %.1f ms per call" % ((time.perf_counter() - t) * 100))
