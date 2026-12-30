"""Task 0850b: the drops of a river on the Water step (blender/ops_maker_falls.py, ui_maker_falls.py, maker_falls_view.py) –
what is listed and picked, Nothing · Rapid · Waterfall · Weir, the settings as a few buttons each, Make a drop with
made-up clicks (one undo step each), the page in Simple and More, and the falls on the 3D web page as a still. The real
app's clicks: ``tools/ui_test_maker_water.py``. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_falls_step.py
"""

from __future__ import annotations

import os
from types import SimpleNamespace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import water as W  # noqa: E402
from test_maker_water_step import _Ev, _draw  # noqa: E402

SPLIT_FROM = "test_maker_water_step"


def _m(name):
    import importlib
    return importlib.import_module("fresing_render.blender." + name)


OF, OW, MF, MT, MW = (lambda: _m("ops_maker_falls")), (lambda: _m("ops_maker_water")), (lambda: _m("maker_falls")), \
    (lambda: _m("maker_terrain")), (lambda: _m("maker_water"))


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    for m in (MT(), MW(), MF()):
        m.register()
    yield
    for m in (MF(), MW(), MT()):
        m.unregister()
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def stream(kinds=()):
    """The test stream; without ``kinds`` its two drops are made and nothing stands there."""
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    _m("workspaces").use_all(sc)
    for m in (MT(), MW(), MF()):
        m.forget()
    _m("panel_cache").drop()
    OW().say("")
    OF().set_up_test(sc, kinds or ("NOTHING", "NOTHING"))
    return sc


def test_a_drop_is_proposed_and_never_filled_by_itself():
    sc = stream()
    assert not MF().choices(sc) and not MF().objects(sc)
    ps = OF().places(sc)
    assert [OF().label(p, n + 1) for n, p in enumerate(ps)] == \
        ["Drop 1 · 2.00 m · nothing (a waterfall fits)", "Drop 2 · 1.00 m · nothing (a waterfall fits)"]


def test_every_kind_by_its_button_and_back_to_nothing():
    sc = stream()
    assert bpy.ops.fresing.fall_pick(n=0) == {"FINISHED"}
    for kind in ("WATERFALL", "WEIR", "RAPID"):
        assert bpy.ops.fresing.fall_kind(kind=kind) == {"FINISHED"}
        assert [c.kind for c in MF().choices(sc)] == [kind.lower()] and kind.lower() in OW().SAID["text"]
        assert OF().picked(sc).fall.height == pytest.approx(2.0, abs=2e-3)
    assert bpy.ops.fresing.fall_kind(kind="NOTHING") == {"FINISHED"}
    assert not MF().choices(sc) and not MF().objects(sc) and len(OF().places(sc)) == 2      # the drop itself stays


def test_the_settings_are_the_picked_drops_own():
    sc = stream(("WATERFALL", "WEIR"))
    mk = sc.fresing.maker
    bpy.ops.fresing.fall_pick(n=1)
    mk.fall_water, mk.fall_detail, mk.fall_stones, mk.fall_mist, mk.fall_gate = "MUCH", "SIMPLE", "FEW", "NONE", "HALF"
    a, b = (p.choice for p in OF().places(sc))
    assert (b.water, b.detail, b.stones, b.mist, b.gate) == (1.5, "simple", 0.5, 0.0, 0.5)
    assert (a.water, a.detail, a.stones, a.mist, a.gate) == (1.0, "full", 1.0, 1.0, -1.0)
    bpy.ops.fresing.fall_pick(n=0)
    assert (mk.fall_water, mk.fall_detail, mk.fall_gate) == ("NORMAL", "FULL", "NONE")
    seed = a.seed
    assert bpy.ops.fresing.fall_shuffle() == {"FINISHED"} and OF().picked(sc).choice.seed == seed + 1
    bpy.ops.fresing.fall_kind(kind="RAPID")                                   # another kind keeps the rest
    assert OF().picked(sc).choice.seed == seed + 1


def test_a_value_between_the_buttons_shows_the_nearest_and_stays():
    sc = stream(("WATERFALL", "NOTHING"))
    MF().change(sc, OF().places(sc)[0].choice.id, water=0.9)
    bpy.ops.fresing.fall_pick(n=0)
    assert sc.fresing.maker.fall_water == "NORMAL" and OF().picked(sc).choice.water == 0.9


def test_a_drop_made_up_the_river_leaves_the_others_and_the_pick():
    sc = stream(("WATERFALL", "NOTHING"))
    bpy.ops.fresing.fall_pick(n=1)
    at = OF().picked(sc).fall
    cx, cy = MT()._middle(MT().current(sc))
    OF().make_drop(sc, "river 1", cx - 28.0, cy + 20.0, 0.5)
    ps = OF().places(sc)
    assert [round(p.fall.height, 1) for p in ps] == [0.5, 2.0, 1.0]
    assert [p.choice.kind if p.choice else None for p in ps] == [None, "waterfall", None]
    assert OF().picked(sc).fall.height == pytest.approx(0.5, abs=2e-3)        # the new one is picked …
    OF().pick(sc, ps[2])
    assert OF().picked(sc).fall.x == pytest.approx(at.x, abs=1e-3)


# --------------------------------------------------------------------------------------------------------------------
# the tool, with made-up events (no window: the ground under the "mouse" is handed in)

def test_make_a_drop_clicks_one_undo_step_each(monkeypatch):
    sc = stream()
    steps = []
    monkeypatch.setattr(_m("ops_panels"), "undo_step", lambda m: steps.append(m))
    ground = [None]
    cls, op = OF().FRESING_OT_fall_drop, SimpleNamespace(_made=0, _end_asked=False)
    for n in ("modal", "click", "finish"):
        setattr(op, n, getattr(cls, n).__get__(op))
    op.gone, op.ground, op.near = (lambda: False), (lambda ev: ground[0]), (lambda g: 1.0)
    op._beside = 1.0
    ctx = SimpleNamespace(scene=sc)
    cx, cy = MT()._middle(MT().current(sc))
    assert op.modal(ctx, _Ev("LEFTMOUSE")) == {"PASS_THROUGH"}                # on the page: the height can be typed
    ground[0] = (cx, cy - 10.0, 0.0)                                          # beside the river
    op.modal(ctx, _Ev("LEFTMOUSE"))
    assert steps == [] and OW().SAID["bad"] and "river's water" in OW().SAID["text"]
    old = OF().places(sc)[0].fall
    ground[0] = (old.x + 0.4, old.y, 0.0)                                     # on a drop that is there: picked, not doubled
    op.modal(ctx, _Ev("LEFTMOUSE"))
    assert steps == ["Pick drop"] and len(OF().places(sc)) == 2 and OF().picked(sc).fall.s == old.s
    sc.fresing.maker.fall_height = 0.7
    ground[0] = (cx + 28.0, cy + 20.6, 0.0)
    op.modal(ctx, _Ev("MOUSEMOVE", "NOTHING"))
    assert len(OW()._TOOL["dots"]) == 1 and len(OF().places(sc)) == 2         # moving only shows where
    op.modal(ctx, _Ev("LEFTMOUSE"))
    op.modal(ctx, _Ev("LEFTMOUSE", "RELEASE"))
    assert steps == ["Pick drop", "Make a drop"] and [round(p.fall.height, 1) for p in OF().places(sc)] == [2.0, 1.0, 0.7]
    assert not MF().choices(sc)
    assert op.modal(ctx, _Ev("Z", ctrl=True)) == {"PASS_THROUGH"}
    assert op.modal(ctx, _Ev("ESC")) == {"FINISHED"}


def test_a_drop_near_the_rivers_end_is_refused_and_nothing_changes():
    sc = stream()
    r = MT().current(sc).stamp("river 1")
    before = (r.points, r.levels)
    with pytest.raises(W.WaterError, match="too near"):
        OF().make_drop(sc, "river 1", *r.points[0], 1.0)
    assert (r.points, r.levels) == before


# --------------------------------------------------------------------------------------------------------------------
# the page

@pytest.mark.parametrize("mode", ["SIMPLE", "MORE"])
def test_the_page_shows_the_drops_and_stays_still(mode):
    sc = stream()
    sc.fresing.maker.mode = mode
    out = _draw(sc)
    text = " | ".join(out)
    assert "The river has 2 drops" in text and "op:fall_drop" in out and out.count("op:fall_pick") == 2
    assert all(k in out for k in ("Nothing", "Rapid", "Waterfall", "Weir", "prop:fall_water", "prop:fall_detail"))
    assert ("prop:fall_gate" in out) == ("op:fall_shuffle" in out) == (mode == "MORE")
    bpy.ops.fresing.fall_kind(kind="WATERFALL")
    assert len(_draw(sc)) == len(out)                                         # no row moves with a kind picked


def test_a_river_without_a_drop_offers_to_make_one():
    sc = stream()
    cx, cy = MT()._middle(MT().current(sc))
    OW().draw_river(sc, ((cx - 30.0, cy - 25.0), (cx + 30.0, cy - 25.0)), width=3.0)
    out = _draw(sc)
    assert any(t.startswith("The river has no drop") for t in out) and "op:fall_drop" in out and "op:fall_kind" not in out


def test_a_low_waterfall_says_it_is_a_rapid_on_the_message_row():
    sc = stream()
    cx, cy = MT()._middle(MT().current(sc))
    OF().set_kind(sc, OF().make_drop(sc, "river 1", cx + 28.0, cy + 20.6, 0.5), "WATERFALL")
    OW().say("")
    text, bad = _m("ui_maker_water").message(sc, OW().picked(sc))
    assert bad or "drawn as a rapid" in text
    assert any("drawn as a rapid" in w for w in OF().picked(sc).words)


def test_every_button_and_setting_has_a_tooltip():
    for op in ("fall_pick", "fall_kind", "fall_shuffle", "fall_drop"):
        rna = getattr(bpy.ops.fresing, op).get_rna_type()
        assert len(rna.description) > 30, op
    props = type(bpy.context.scene.fresing.maker).bl_rna.properties
    for k in ("fall_height", "fall_water", "fall_detail", "fall_stones", "fall_mist", "fall_gate"):
        assert len(props[k].description) > 30, k
        for item in getattr(props[k], "enum_items", ()):
            assert item.description, (k, item.identifier)


def test_the_marks_are_only_on_the_outdoor_tab(monkeypatch):
    sc = stream(("WATERFALL", "NOTHING"))
    V = _m("maker_falls_view")
    monkeypatch.setattr(V.maker_window, "is_view", lambda c: True)
    monkeypatch.setattr(V._site(), "_pixel", lambda area, p: SimpleNamespace(x=p[0], y=p[2]))
    ctx = SimpleNamespace(scene=sc, area=None)
    sc.fresing.maker.tab = "OUTDOOR"
    got = V.marks(ctx)
    assert [round(p.fall.height) for p, _x, _y in got] == [2, 1]
    assert all(y == pytest.approx(p.fall.top + V.OVER) for p, _x, y in got)
    sc.fresing.maker.tab = "WORKSHOP"
    assert V.marks(ctx) == []


# --------------------------------------------------------------------------------------------------------------------
# the 3D web page

def test_the_3d_page_takes_a_still_of_the_water():
    sc = stream(("WATERFALL", "WEIR"))
    A = _m("web3d_around")
    src = A.sources(sc)["ground"]
    parts = {str(ob["fr_fall"]).split("/")[1] for ob in src["falls"]}
    assert parts >= {"rock", "water", "concrete"} and not parts & {"drops", "mist"}
    around = A.Around.__new__(A.Around)
    around.scene, around.ids = sc, []
    before = [len(ob.data.vertices) for ob in src["falls"]]
    got = around._falls(src["falls"])
    assert len(got) == len(src["falls"]) and [len(ob.data.vertices) for ob in src["falls"]] == before
    river = MW().objects(sc)["river 1"].data.materials[0]
    waters = [g for ob, g in zip(src["falls"], got) if str(ob["fr_fall"]).endswith("/water")]
    assert len(waters) == 2
    for w in waters:
        slot = np.zeros(len(w.data.polygons), np.int32)
        w.data.polygons.foreach_get("material_index", slot)
        assert w.data.materials[0] == river and set(np.unique(slot)) == {0, 1, 2, 3}    # river, a little air, much, foam
        assert not any(A.reads_shape(m) for m in w.data.materials[1:])
    assert all(A._tris(g.data) <= 1.05 * A.FALL_TRIS["water"] for g in got)          # light enough for the page's limit
    around.close()
    w = sc.fresing.web3d
    w.env_mode, w.env_ground = "PROJECT", True
    assert any("stands still" in t for t in A.left_out(sc))


def test_a_whole_3d_page_carries_the_falls(tmp_path, monkeypatch):
    """The export itself, not only its falls: a sound file under the page's limit, nothing of it left in the project."""
    from fresing_render.core import web3d as core
    from fresing_render.core import web3d_around as CA
    monkeypatch.setenv("FRESING_WEB3D_TIMES", str(tmp_path))
    sc = stream(("WATERFALL", "WEIR"))
    web3d, env = _m("web3d"), _m("web3d_env")
    assert bpy.ops.fresing.import_step(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "test_crane_a.step"),
                                       quality="draft") == {"FINISHED"}
    w = sc.fresing.web3d
    w.env_mode, w.env_ground = "PROJECT", True
    before = {k: len(getattr(bpy.data, k)) for k in ("objects", "meshes", "materials", "images")}
    out = web3d.export(sc, str(tmp_path / "m.glb"), size=256, surroundings=env.choice(sc), light="LIVE")
    assert {k: len(getattr(bpy.data, k)) for k in before} == before
    data = (tmp_path / "m.glb").read_bytes()
    assert core.problems(data) == [] and out["triangles"] < CA.LIMIT_TRIANGLES
    colours = [m["pbrMetallicRoughness"].get("baseColorFactor", [1, 1, 1, 1])[:3] for m in core.read_glb(data)[0]["materials"]]
    print("page:", out["triangles"], "triangles", round(os.path.getsize(out["html"]) / 1e6, 1), "MB")
    assert any(np.allclose(c, (0.78, 0.81, 0.82), atol=0.02) for c in colours), colours             # the falls' foam
