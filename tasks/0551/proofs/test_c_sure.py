import sys, json
sys.path.insert(0, "/home/user/CAD-render-animation/tests")
import pytest
bpy = pytest.importorskip("bpy")
from test_camera_path_curve import addon, scene, _anim, _path_step  # noqa
from fresing_render.blender import animation, joints


def test_record_after_path_edit(scene):
    sc = scene
    a = _anim(sc)
    b = _path_step(sc, a)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    print("\nafter Build: sure =", json.loads(sc["fr_anim_built"]).get("sure"))
    b.path_points[1].co = (b.path_points[1].co[0] + 0.5, b.path_points[1].co[1], b.path_points[1].co[2])
    from fresing_render.blender import camera_path
    camera_path.changed(sc, b)                          # what a drag step does
    print("after a path drag step: sure =", json.loads(sc["fr_anim_built"]).get("sure"))
    animation.clear_keys(sc)
    print("Stop: CLEAR_STATS =", animation.CLEAR_STATS)


def test_record_after_hand_key(scene):
    sc = scene
    a = _anim(sc)
    j2 = joints.create(sc, "SLIDE", [next(o for o in sc.objects if o.get("fr_name") == "TROLLEY.ASM")] if any(o.get("fr_name") == "TROLLEY.ASM" for o in sc.objects) else [sc.fresing.joints[0].members[0].obj], (0, 0, 0), (1, 0, 0)) if False else None
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    print("\nafter Build: sure =", json.loads(sc["fr_anim_built"]).get("sure"))
    j = sc.fresing.joints[0]
    sc.frame_set(20)
    ok, msg = animation.set_hand_key(sc, j)
    print("hand key on a joint a step moves:", ok, "sure =", json.loads(sc["fr_anim_built"]).get("sure"))
