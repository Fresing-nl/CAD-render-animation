import sys
sys.path.insert(0, "/home/user/CAD-render-animation/tests")
import pytest
bpy = pytest.importorskip("bpy")
from test_camera_path_curve import addon, scene, _anim, _path_step, _cam_at  # noqa
from fresing_render.blender import animation


def test_remove_to_one_point(scene):
    sc = scene
    a = _anim(sc)
    b = _path_step(sc, a)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    for n in (2, 1, 0):
        try:
            r = bpy.ops.fresing.path_remove_point()
            print(f"\nremove -> {len(b.path_points)} points: {r}, built={sc.fresing.anim_baked!r}, last={sc.fresing.last_message!r}")
        except Exception as exc:
            print(f"\nremove -> {n} points: EXCEPTION {type(exc).__name__}: {exc}")
        print("cam at 30:", tuple(round(v, 3) for v in _cam_at(sc, 30)))


def test_make_curve_on_full_orbit(scene):
    sc = scene
    a = _anim(sc)
    b = a.blocks.add()
    b.kind, b.camera_mode, b.start, b.duration = "CAMERA", "ORBIT", 0.0, 4.0
    import math
    b.orbit_angle = math.radians(360)
    a.blocks_index = len(a.blocks) - 1
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    r = bpy.ops.fresing.path_make_curve()
    print("\nfull orbit -> curve:", r, len(b.path_points), sc.fresing.last_message)
