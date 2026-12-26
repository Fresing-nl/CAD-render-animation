"""Task 0628c: the Outdoor tab's "Plants and rocks" step (blender/ops_maker_scatter.py, ui_maker_outdoor.draw_plants) –
add / pick / remove through the buttons, the picked layer's settings (density, size, shuffle, show in the view, Grows
like, the view's two ticks), the Plants brush's stroke (paint, erase, strength, the path cut into more points gives
the same plants, only the picked layer written), a prop from the picker as a layer, the Map's dots (thinned evenly, at
most 2,000 a layer) and the page drawn with and without layers.

    ~/venv/bin/python -m pytest -q tests/test_plants_tab.py
"""

from __future__ import annotations

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import scatter as S  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def MT():
    from fresing_render.blender import maker_terrain
    return maker_terrain


def MS():
    from fresing_render.blender import maker_scatter
    return maker_scatter


def P():
    from fresing_render.blender import ops_maker_scatter
    return ops_maker_scatter


def _scene(size=120.0):
    from fresing_render.blender import panel_cache, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MT().forget()
    MS().forget()
    P()._PICKED.clear()
    P()._DOTS.clear()
    panel_cache.drop()
    sc = bpy.context.scene
    MT().make(sc, size, size, 0.5)
    return sc


def _line(x0, x1, y, n):
    return [(x0 + (x1 - x0) * k / (n - 1), y) for k in range(n)]


def test_add_picks_the_new_layer_and_remove_takes_the_picked_one():
    sc = _scene()
    assert P().picked(sc) is None
    assert bpy.ops.fresing.plants_add(kind="bush") == {"FINISHED"}
    assert bpy.ops.fresing.plants_add(kind="boulder") == {"FINISHED"}
    ids = [ly.id for ly in MS().layers(sc)]
    assert P().picked(sc) == ids[1]                       # the one just added
    assert bpy.ops.fresing.plants_pick(layer=ids[0]) == {"FINISHED"}
    assert P().picked(sc) == ids[0]
    assert bpy.ops.fresing.plants_pick(layer="nothing") == {"CANCELLED"} and P().picked(sc) == ids[0]
    assert bpy.ops.fresing.plants_remove() == {"FINISHED"}      # no layer named: the picked one
    assert [ly.id for ly in MS().layers(sc)] == [ids[1]]
    assert P().picked(sc) == ids[1]                       # the first that is left


def test_the_brush_paints_only_the_picked_layer_and_erase_takes_it_away():
    sc = _scene()
    a = MS().add_layer(sc, "bush").id
    b = MS().add_layer(sc, "boulder").id
    P().plants_stroke(sc, b, _line(-30.0, 30.0, 20.0, 20), radius=8.0, strength=1.0)
    bx = MS().layer_points(sc, b)["x"].copy()
    assert len(bx) > 20
    n = P().plants_stroke(sc, a, _line(-30.0, 30.0, -20.0, 20), radius=6.0, strength=1.0)
    assert n > 10 and MS().count(sc, a) > 30
    assert np.array_equal(MS().layer_points(sc, b)["x"], bx)            # the other layer did not move
    full = MS().count(sc, a)
    P().plants_stroke(sc, a, _line(-30.0, 0.0, -20.0, 10), radius=7.0, erase=True)
    left = MS().layer_points(sc, a)
    assert 0 < len(left["x"]) < full
    assert not np.any((left["x"] < -8.0) & (np.abs(left["y"] + 20.0) < 2.0))    # nothing left where it was erased


def test_strength_is_how_thickly_they_grow_and_never_lowers_the_paint():
    sc = _scene()
    lid = MS().add_layer(sc, "stones").id
    P().plants_stroke(sc, lid, _line(-20.0, 20.0, 0.0, 9), radius=10.0, strength=0.3)
    low = MS().count(sc, lid)
    P().plants_stroke(sc, lid, _line(-20.0, 20.0, 0.0, 9), radius=10.0, strength=1.0)
    high = MS().count(sc, lid)
    assert high > 2 * low > 0
    P().plants_stroke(sc, lid, _line(-20.0, 20.0, 0.0, 9), radius=10.0, strength=0.3)
    assert MS().count(sc, lid) == high                    # a weaker stroke over it never thins it


def test_a_path_cut_into_more_points_gives_the_same_plants():
    got = []
    for n in (3, 40):
        sc = _scene()
        lid = MS().add_layer(sc, "bush").id
        P().plants_stroke(sc, lid, _line(-25.0, 25.0, 5.0, n), radius=5.0, strength=1.0)
        p = MS().layer_points(sc, lid)
        got.append((p["x"].copy(), p["y"].copy()))
    assert np.array_equal(got[0][0], got[1][0]) and np.array_equal(got[0][1], got[1][1])


def test_the_stroke_refuses_in_words():
    sc = _scene()
    with pytest.raises(S.ScatterError, match="no such plant layer"):
        P().plants_stroke(sc, "l9", [(0.0, 0.0)])
    lid = MS().add_layer(sc, "bush").id
    with pytest.raises(S.ScatterError, match="one pressure per point"):
        P().plants_stroke(sc, lid, [(0.0, 0.0), (1.0, 0.0)], pressures=[1.0])
    assert P().plants_stroke(sc, lid, []) == 0


def test_density_size_shuffle_and_show_through_the_pages_fields():
    sc = _scene()
    o = sc.fresing.maker.outdoor
    lid = MS().add_layer(sc, "bush").id
    P().pick(sc, lid)
    P().plants_stroke(sc, lid, _line(-30.0, 30.0, 0.0, 12), radius=10.0, strength=1.0)
    full = MS().count(sc, lid)
    assert o.plants_density == pytest.approx(1.0) and o.plants_size == pytest.approx(1.0) and o.plants_show
    o.plants_density = 0.5
    assert MS().live(sc).layer(lid).density == pytest.approx(0.5)
    assert 0 < MS().count(sc, lid) < full
    o.plants_size = 2.0
    lo, hi = S.KINDS["bush"].size
    assert MS().live(sc).layer(lid).sizes == pytest.approx((2 * lo, 2 * hi))
    assert o.plants_size == pytest.approx(2.0)
    o.plants_size = 1.0
    assert MS().live(sc).layer(lid).size is None
    before = MS().layer_points(sc, lid)["x"].copy()
    assert bpy.ops.fresing.plants_shuffle() == {"FINISHED"}
    after = MS().layer_points(sc, lid)["x"]
    assert MS().live(sc).layer(lid).seed == 2 and not np.array_equal(before, after)
    o.plants_show = False
    assert not o.plants_show and not MS().layer_object(sc, lid).modifiers[MS().MOD].show_viewport
    assert bpy.ops.fresing.plants_view(layer=lid) == {"FINISHED"} and o.plants_show


def test_the_views_two_ticks_reach_every_layer():
    sc = _scene()
    o = sc.fresing.maker.outdoor
    a = MS().add_layer(sc, "bush").id
    b = MS().add_layer(sc, "conifer").id
    o.plants_full_view = True
    o.plants_cull_view = True
    for lid in (a, b):
        mod = MS().layer_object(sc, lid).modifiers[MS().MOD]
        assert MS().get_input(mod, "Full in view") and MS().get_input(mod, "Cull in view")
    o.plants_full_view = False
    assert not o.plants_full_view and o.plants_cull_view


def test_settings_with_no_layer_are_quiet_defaults():
    sc = _scene()
    o = sc.fresing.maker.outdoor
    assert o.plants_density == 1.0 and o.plants_size == 1.0 and o.plants_show
    o.plants_density = 0.2                                # nothing to change: no error
    assert bpy.ops.fresing.plants_shuffle.poll() is False
    assert bpy.ops.fresing.plants_remove.poll() is False


def test_grows_like_changes_a_props_spacing_and_leaves_an_app_kind_alone(tmp_path):
    from test_maker_scatter import _prop_item
    sc = _scene()
    o = sc.fresing.maker.outdoor
    item = _prop_item(tmp_path)
    assert P().guess_kind(item) == "boulder"
    ly = MS().add_prop_layer(sc, item, kind=P().guess_kind(item))
    P().pick(sc, ly.id)
    o.plants_grows = "conifer"
    assert MS().live(sc).layer(ly.id).kind == "conifer"
    assert MS().source_collection(sc, ly.id) is not None                # still the prop
    assert P().colour(MS().live(sc).layer(ly.id)) == P().PROP_COLOUR


def test_guess_kind_from_a_props_name_and_tags():
    class It:
        def __init__(self, name, tags=()):
            self.name, self.tags = name, tags
    assert P().guess_kind(It("Scots pine")) == "conifer"
    assert P().guess_kind(It("Old oak")) == "broadleaf"
    assert P().guess_kind(It("Scan 12", ("shrub",))) == "bush"
    assert P().guess_kind(It("River pebbles")) == "stones"
    assert P().guess_kind(It("Granite scan")) == "boulder"


def test_the_maps_dots_are_thinned_evenly_and_follow_the_plants():
    sc = _scene(200.0)
    a = MS().add_layer(sc, "stones").id             # dense stones: many thousands
    g = MS().add_layer(sc, "grass").id
    MS().paint(sc, a, 0.0, 0.0, 80.0)
    MS().paint(sc, g, 0.0, 0.0, 30.0)
    n = MS().count(sc, a)
    assert n > P().DOTS
    got = P().dots(sc)
    assert [d[0] for d in got] == [a]                     # grass gives no dots
    xy = got[0][2]
    assert len(xy) <= P().DOTS and len(xy) > P().DOTS // 2
    assert got[0][1] == P().COLOURS["stones"]
    # evenly: each quarter of the painted disc keeps about a quarter of the dots
    for sx in (True, False):
        for sy in (True, False):
            share = np.mean(((xy[:, 0] >= 0) == sx) & ((xy[:, 1] >= 0) == sy))
            assert 0.18 < share < 0.32
    assert P().dots(sc) is got                            # kept while the plants stand
    P().plants_stroke(sc, a, [(0.0, 0.0)], radius=20.0, erase=True)
    assert P().dots(sc) is not got
    P().set_shown(sc, a, False)
    assert P().dots(sc) == []                             # a layer hidden in the view has no dots


def test_the_page_draws_with_and_without_layers():
    from fresing_render.blender import ui_maker_outdoor as U

    class Lay:
        """A stand-in layout that records what is drawn (the page's code runs as in the window)."""
        def __init__(self, log):
            self.log, self.active, self.enabled, self.alert, self.scale_y, self.alignment = log, True, True, False, 1, ""

        def __getattr__(self, name):
            def call(*a, **kw):
                self.log.append((name, a, kw))
                if name in ("row", "column", "box", "grid_flow", "split"):
                    return Lay(self.log)
                return _Op()
            return call

    class _Op:
        def __setattr__(self, k, v):
            object.__setattr__(self, k, v)

    class Ctx:
        def __init__(self, scene):
            self.scene, self.region = scene, None

    sc = _scene()
    log = []
    U.draw_plants(Lay(log), Ctx(sc), MT().current(sc), True)
    labels = [kw.get("text", a[0] if a else "") for n, a, kw in log if n == "label"]
    assert any("Plants and rocks" in str(t) for t in labels)
    ops_before = [a[0] for n, a, kw in log if n == "operator"]
    lid = MS().add_layer(sc, "bush").id
    P().plants_stroke(sc, lid, _line(-10.0, 10.0, 0.0, 5), radius=6.0, strength=1.0)
    log.clear()
    U.draw_plants(Lay(log), Ctx(sc), MT().current(sc), True)
    ops = [a[0] for n, a, kw in log if n == "operator"]
    assert "fresing.plants_pick" in ops and "fresing.plants_view" in ops and "fresing.plants_brush" in ops
    # the rows under the list are the same with and without a layer (the panel stays still)
    assert [o for o in ops if o not in ("fresing.plants_pick", "fresing.plants_view")] == ops_before
    texts = [kw.get("text") for n, a, kw in log if n == "operator" and a[0] == "fresing.plants_pick"]
    assert texts == [f"Bushes · {MS().count(sc, lid):,}"]
