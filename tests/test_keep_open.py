"""Task 0927: Keep open – the rules that need no screen. The mouse, the windows and the undo steps: ``tools/ui_test_keep_open.py``."""

SECS = 12      # until a run has recorded it (task 1022)
import types

import bpy
import pytest
from mathutils import Matrix

import fresing_render
from fresing_render.blender import asset_use, keep_open as K, lock, prefs, prop_hold, surroundings


@pytest.fixture(scope="module", autouse=True)
def app():
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def ticked(monkeypatch):
    p = types.SimpleNamespace(keep_placing=True)
    monkeypatch.setattr(prefs, "get", lambda *_a: p)
    monkeypatch.setitem(K.S, "run", None)
    K.Q.clear()
    yield p
    K.Q.clear()


VIEW = (100, 100, 1500, 900)


@pytest.mark.parametrize("win, want", [
    ((1600, 100, 2200, 800), (1600, 100, 2200, 800)),                    # beside it already (another screen)
    ((100, 100, 700, 800), (100, 100, 700, 800)),                        # more than half of the view is free
    ((200, 150, 1400, 850), (800, 150, 1500, 850)),                      # over it: to its right edge, half as wide
    ((400, 150, 1200, 850), (800, 150, 1500, 850)),
])
def test_the_window_stands_beside_the_view(win, want):
    assert K.beside(win, VIEW, 600) == want


def test_never_narrower_than_the_window_can_be():
    left, _t, right, _b = K.beside((200, 150, 1400, 850), VIEW, 900)
    assert (left, right) == (600, 1500)


def test_the_tick_counts_not_in_the_client_view(ticked, monkeypatch):
    assert K.on()
    monkeypatch.setitem(lock.ON, 0, True) if isinstance(lock.ON, dict) else monkeypatch.setattr(lock, "ON", [True])
    assert not K.on()


def test_the_bar_says_how_it_ends(ticked):
    assert "Esc" in K.words("Click") and K.WORDS in K.words("Click")
    ticked.keep_placing = False
    assert K.words("Click") == "Click · Esc stops"


def test_off_is_the_callers_own_way(ticked):
    ticked.keep_placing = False
    assert K.start("fresing.veh_place") is False
    assert K.S["next"] is None


def test_what_waits_is_taken_back_last_first(ticked):
    for i in range(3):
        K.Q.append({"label": str(i), "write": None, "draw": None, "at": (float(i * 5), 0.0), "r": 1.0, "scene": ""})
    assert K.near((5.5, .5)) and not K.near((2.5, 0))
    assert K.take_back() and [q["label"] for q in K.Q] == ["0", "1"]
    K.Q.clear()
    assert not K.take_back()


def test_a_prop_stands_where_it_was_clicked_and_the_camera_stays():
    sc = bpy.context.scene
    at = Matrix.Translation((7, -3, 1.2)) @ Matrix.Rotation(.5, 4, "Z")
    ob = surroundings.add_prop(sc, "PALLET", at)
    bpy.context.view_layer.update()
    assert (ob.matrix_world.translation - at.translation).length < 1e-5
    assert abs(ob.matrix_world.to_euler().z - .5) < 1e-5
    bpy.data.objects.remove(ob)


def test_every_built_in_prop_has_a_shape_for_the_mouse():
    from fresing_render.core import surroundings as env
    for kind in env.PROPS:
        pos, col = prop_hold.shape(kind)
        assert len(pos) and len(pos) == len(col) and len(pos) % 3 == 0, kind
        size = env.prop_size(kind)
        got = pos.max(axis=0) - pos.min(axis=0)
        assert abs(got[2] - size[2]) < .1 + .1 * size[2], (kind, got, size)


def test_ten_one_after_another_as_the_pc_check_does():
    before = set(bpy.data.objects.keys())
    assert "10 one after another" in K.test_check(bpy.context.scene)
    assert set(bpy.data.objects.keys()) == before


def test_each_next_one_is_another_one_and_a_lock_stays():
    from fresing_render.blender import ops_vehicles as O
    O.open_page()
    p = O.page()
    was, wm = dict(p.sp), bpy.context.window_manager
    wm.fr_v_next_random = False
    O.next_one()
    assert p.sp == was
    wm.fr_v_next_random = True
    bpy.ops.fresing.veh_lock(name="design")
    seen = []
    for _i in range(4):
        O.next_one()
        assert p.sp["design"] == was["design"]
        seen.append(str(sorted(p.sp.items(), key=str)))
    wm.fr_v_next_random = False
    assert len(set(seen)) == 4


def test_every_tool_exists_and_says_undo():
    for name in K.TOOLS:
        assert hasattr(bpy.types, name.replace("fresing.", "FRESING_OT_")), name
    assert asset_use.use_prop.__code__.co_varnames[:3] == ("context", "item", "at")


def test_prop_preview_draws_its_own_box(monkeypatch):
    """The same drawing callback gets vehicles and props. Only a vehicle has a spec and coupled parts."""
    import sys
    from unittest.mock import Mock
    from fresing_render.blender import vehicle_hold as VH

    h = object.__new__(prop_hold.Hold)
    h.area, h.frame, h.shape, h.lines = bpy.context.area, Matrix.Identity(4), None, [(0, 0, 0), (1, 0, 0)]
    monkeypatch.setitem(VH.RUNNING, "hold", h)
    gpu, batch = Mock(), Mock()
    monkeypatch.setitem(sys.modules, "gpu", gpu)
    monkeypatch.setitem(sys.modules, "gpu_extras.batch", batch)
    monkeypatch.setattr(VH.V, "_c", lambda: {"line": (1, 1, 1)})
    monkeypatch.setattr(VH.V, "_once", lambda _, exc: pytest.fail(str(exc)))
    VH._draw_view()
    assert batch.batch_for_shader.call_args.args[2]["pos"] is h.lines


def test_prop_rotates_from_its_heading():
    import math
    h = object.__new__(prop_hold.Hold)
    h.frame, h.heading, h.turn, h.turned = Matrix.Identity(4), .4, 0, False
    h.rotate(15)
    assert h.turned and h.turn == pytest.approx(.4 + math.radians(15))
