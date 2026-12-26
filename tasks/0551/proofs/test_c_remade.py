import sys
sys.path.insert(0, "/home/user/CAD-render-animation/tests")
import pytest
bpy = pytest.importorskip("bpy")
from test_rebake_objects_gone import addon, _built, _stand_in  # noqa
from fresing_render.blender import rebake


def test_remade_hidden_object_is_shown_by_the_pass(tmp_path):
    sc = _built(tmp_path)
    _stand_in(sc, "Sea stand-in")
    gen = rebake.steps(sc, {"paths": True})
    for _ in range(5):
        next(gen)
    assert bpy.data.objects["Sea stand-in"].hide_viewport
    bpy.data.objects.remove(bpy.data.objects["Sea stand-in"])
    again = _stand_in(sc, "Sea stand-in")
    again.hide_viewport = True                     # made again hidden (not the pass's object)
    for _ in gen:
        pass
    print("\nremade object hide_viewport after the pass:", again.hide_viewport)
    assert again.hide_viewport, "the pass showed an object it never hid"
