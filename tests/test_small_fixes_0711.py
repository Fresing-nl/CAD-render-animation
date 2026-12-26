"""Task 0711 (0668 fix 11): small fixes – the pick's undo step and header cost, the held parts of a shown row, the
selection count, the Web 3D panel's grey line."""

from __future__ import annotations

import types

import pytest

bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def addon():
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _parts(n):
    from fresing_render.blender import build
    sc = bpy.context.scene
    out = []
    for i in range(n):
        me = bpy.data.meshes.new(f"m{i}")
        me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
        ob = bpy.data.objects.new(f"P{i}", me)
        ob[build.PROP_KIND] = "part"
        sc.collection.objects.link(ob)
        out.append(ob)
    bpy.context.view_layer.update()
    return out


def test_a_click_in_the_client_view_pushes_no_undo_step(addon, monkeypatch):
    """D 5: the Client view's click only tells Measure; FINISHED + the UNDO flag made an empty undo step."""
    from fresing_render.blender import hover, lock, pick
    part = _parts(1)[0]
    monkeypatch.setattr(hover, "pick", lambda ctx, ev: (part, None))
    monkeypatch.setattr(pick, "_client", lambda scene: True)
    ctx = types.SimpleNamespace(scene=bpy.context.scene)
    res = pick.FRESING_OT_click_pick.invoke(types.SimpleNamespace(extend=False), ctx, types.SimpleNamespace())
    assert res == {"CANCELLED"} and lock.LAST_PICK[0] == part.name


def test_the_header_reuses_the_kept_tree_without_counting_the_scene(addon):
    """D 4: ``trust`` gives the kept Tree; a dropped one is built again."""
    from fresing_render.blender import logic
    sc = bpy.context.scene
    _parts(2)
    logic.drop_tree_cache()
    t = logic.cached_tree(sc)
    assert logic.cached_tree(sc, trust=True) is t
    _parts(1)                                             # a script adds an object and asks at once: the count notices
    assert logic.cached_tree(sc) is not t
    logic.drop_tree_cache()
    assert logic.cached_tree(sc, trust=True) is not None   # nothing kept: built as always


def test_a_freed_part_between_the_three_looked_at_does_not_break_the_show(addon):
    """BC 10: the held list kept a freed part (not first, middle or last): every draw raised."""
    from fresing_render.blender import part_show as PS
    sc = bpy.context.scene
    obs = _parts(7)
    PS.show(sc, obs, kind="groups", label="test", look="TINT")
    try:
        bpy.data.objects.remove(obs[1])                  # not the first, the middle (3) or the last
        _parts(1)                                        # the count stays what it was
        assert PS.settle() in (True, False)
        names = PS.active()["main"]
        assert "P1" not in names and len(names) == 6
    finally:
        PS.clear()


def test_the_selection_count_is_kept_until_the_scene_updates(addon):
    """BC 11: a draw does not list every selected object."""
    from fresing_render.blender import part_show as PS
    sc = bpy.context.scene
    obs = _parts(4)
    PS.show(sc, obs, kind="groups", label="test", look="TINT")
    try:
        PS._SEL["n"] = None
        for o in obs:
            o.select_set(True)
        n = PS._sel_sig(bpy.context)[1]
        assert n == len([o for o in bpy.context.selected_objects])
        assert PS._SEL["n"] == n
        obs[0].select_set(False)
        bpy.context.view_layer.update()
        PS._on_update(sc, bpy.context.evaluated_depsgraph_get())
        assert PS._SEL["n"] is None and PS._sel_sig(bpy.context)[1] == n - 1
    finally:
        PS.clear()


def test_the_web_3d_grey_line_does_not_walk_the_objects(addon):
    """FG 8: at 2048 px it walked every object's material slots at every redraw."""
    from fresing_render.blender import web3d_env
    sc = bpy.context.scene

    walked = []

    class Watched:
        def __getattr__(self, k):
            if k == "objects":
                walked.append(k)
            return getattr(sc, k)
    _parts(3)
    web3d_env.caps_line(Watched(), {"quality": "BALANCED"}, 2048)
    assert not walked, "caps_line walked scene.objects"
