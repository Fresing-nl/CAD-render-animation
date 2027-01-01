"""0860h – Saved places, refused changes and Outdoor page states."""

SECS = 126      # until a run has recorded it (task 1022)

import pytest
bpy = pytest.importorskip("bpy")

from test_maker_area import G, MA, MC, OA, addon, area, fresh  # noqa: F401 – autouse fixture

SPLIT_FROM = "test_maker_area"


def test_a_refused_one_changes_nothing():
    sc = fresh()
    area(sc, "field", 2)
    was = MA._marks(sc)
    OA.FORM["text"] = "not a number"
    with pytest.raises(OA.ERRORS):
        OA.generate(sc)
    assert MA._marks(sc) == was
    assert bpy.ops.fresing.area_kind(kind="yard") == {"FINISHED"} and OA.FORM["kind"] == "yard"


def test_saved_and_opened_again(tmp_path):
    sc = fresh()
    area(sc, "quay", 3)
    marks, tris = MA._marks(sc), {k: len(o.data.polygons) for k, o in MA.objects(sc).items()}
    path = str(tmp_path / "area.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert MA.record(sc)["number"] == 3 and MA._marks(sc) == marks and MA.by_hand(sc) == []
    assert {k: len(o.data.polygons) for k, o in MA.objects(sc).items()} == tris
    assert len(MC.beyond_object(sc).data.vertices) > 100
    assert OA.number_now(sc) == "3" and (OA._fill(sc) or OA.FORM["kind"] == "quay")
    OA.again(sc)
    assert MA.record(sc)["number"] == 4



# ---- the pages

def _draw(sc, more=True):
    from fresing_render.blender import ui_maker_outdoor as UO
    from test_blender import FakeLayout
    errors = []
    lay = FakeLayout(errors)
    sc.fresing.maker.tab, sc.fresing.maker.mode = "OUTDOOR", "MORE" if more else "SIMPLE"
    UO.draw(lay, bpy.context)
    assert errors == []
    return lay


def test_the_pages_draw_in_every_state():
    from fresing_render.blender import ui_maker_area as UA
    sc = fresh()
    for on in (False, True):
        OA.OPEN["on"] = on
        _draw(sc)
        _draw(sc, False)
    area(sc, "yard", 2)
    for st in OA.rows(sc):
        sc.fresing.maker.area_pick = st.id
        _draw(sc)
        _draw(sc, False)
    OA.OPEN["on"] = False
    mk = sc.fresing.maker
    for w in G.WISHES:
        assert getattr(mk, "area_w_" + w.key) == "ANY"
    mk.area_w_store = "NO"
    mk.area_w_containers = "N3"
    assert OA.fixed() == {"store": False, "containers": 3} and "2 wishes" in OA.held_words()
    mk.area_w_containers = "ANY"
    mk.area_w_store = "ANY"
    assert OA.fixed() == {}
    assert mk.area_busy == 50
    mk.area_busy = 80
    assert OA.fixed() == {"busy": 80} and OA.held_words() == "all as they come", "the slider is no wish"
    assert all(__import__("os").path.isfile(UA.picture_file(k)) for k in G.KINDS)


def test_all_uses_reach_the_generator_through_the_panel():
    sc = fresh()
    OA._fill(sc)
    for kind in G.KINDS:
        OA.FORM.update(kind=kind, fixed={})
        for use in G.uses_for(kind):
            key = "use_" + kind
            setattr(sc.fresing.maker, "area_w_" + key, use)
            assert OA.fixed() == {key: use}
            assert getattr(sc.fresing.maker, "area_w_" + key) == use
    OA.FORM.update(kind="yard", size="S", fixed={"use_yard": "steel", "busy": 80})
    old = dict(kind="yard", size="S", rules=1, fixed={"use_yard": "steel"}, number=4)
    assert OA._rules(old, 4) == 1
    assert OA._rules(old, 5) == G.RULES
    sc.fresing.maker.area_w_use_yard = "dealer"
    assert OA._rules(old, 4) == G.RULES


def test_outdoor_draws_the_three_steps_in_order(monkeypatch):
    from fresing_render.blender import maker_terrain
    from test_blender import FakeLayout

    sc = fresh(step=None)
    maker_terrain.make(sc, 100, 100, 2.0)
    labels = []
    monkeypatch.setattr(FakeLayout, "label", lambda self, text="", **kw: labels.append(text))
    expected = ["10  Railway tracks", "11  Bumps and ruts", "12  Surfaces, quays, fences"]
    for more in (False, True):
        labels.clear()
        _draw(sc, more)
        assert [label for label in labels if label in expected] == expected
