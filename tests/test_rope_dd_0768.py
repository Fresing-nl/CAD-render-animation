"""Task 0768 (0757 gap 9): a wire rope's bend is judged by D/d – the drum or sheave diameter over the rope's – not by a
cable's MBR of 10 x Ø: at least 20 on a sheave (the same 10 x Ø), 18 on the drum it comes off (ISO 4308-1 / FEM 1.001,
group M5; ISO 16625 replaced it). A typed Min. bend still wins. On the spooling model (tests/data/test_spool.step): the
wire "Wire" (steel wire rope look) off the drum "Drum" (barrel R 150 mm) over the FAIRLEAD SHEAVE."""
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import flex, kinds, lay_stations, paths, paths_sea, spool, ui_paths  # noqa: E402
from fresing_render.core import flex_kinds as K  # noqa: E402
from fresing_render.core import lay_line as L  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
STEP = os.path.join(HERE, "data", "test_spool.step")


@pytest.fixture(scope="module")
def sc(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    flex.forget()
    paths.forget()
    s = bpy.context.scene
    s.fresing.out_folder = str(tmp_path_factory.mktemp("rope"))
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    spool.set_up_test_model(s)
    yield s
    fresing_render.unregister()


def wire(sc, diameter: float, mbr: float = 0.0):
    it = sc.fresing.cables["Wire"]
    it.diameter, it.mbr = diameter, mbr
    bpy.context.view_layer.update()
    paths.changed(sc, sc.fresing.cables["Wire"])
    return sc.fresing.cables["Wire"]


def drum_and_sheave(sc, it):
    rows = lay_stations.now(sc, it)["stations"]
    drum = next(r for r in rows if r["kind"] == "SPOOL")
    sheave = next(r for r in rows if r["name"] == "FAIRLEAD SHEAVE")
    return drum, sheave


def test_the_rule_in_numbers():
    assert K.rope_min_radius(0.02) == pytest.approx(0.2)                 # sheave: D/d 20 -> R 10 d
    assert K.rope_min_radius(0.02, drum=True) == pytest.approx(0.18)     # drum: D/d 18 -> R 9 d
    st = L.Station("Drum", L.SPOOL, radius=0.185, limit=0.18)
    assert L.limit_of(st, 0.2) == pytest.approx(0.18) and L.too_tight([st], 0.2) == []
    assert L.too_tight([L.Station("S", "SHEAVE", radius=0.185)], 0.2)      # the same bend on a sheave: too tight


def test_a_drum_at_d_over_d_19_passes_and_its_sheave_is_said_in_d_over_d(sc):
    """D/d 19 on the drum: within a wire rope's 18 (before 0768 it was checked against 10 x Ø, D/d 20, and warned);
    the fairlead sheave far under its 20 – said as D/d, with the rule's source."""
    d = 0.3 / 18.0                                      # (R 150 mm barrel: D/d to the rope's middle = 0.3 / d + 1)
    it = wire(sc, d)
    assert paths_sea.wire_rope(it) and paths_sea.mbr_default(it)
    drum, sheave = drum_and_sheave(sc, it)
    assert 2.0 * drum["r"] / d == pytest.approx(19.0, abs=0.2)
    assert drum["checked"] and not drum["low"]
    assert sheave["low"]
    assert "Drum" not in it.problem
    assert "sheave D/d" in it.problem and "a wire rope asks at least D/d 20" in it.problem, it.problem
    assert K.ROPE_RULE in it.problem and paths_sea.default_mbr_note(it.problem)
    assert "MBR" not in it.problem.split(" – ")[0]


def test_a_drum_at_d_over_d_17_is_too_tight(sc):
    d = 0.3 / 16.0                                      # D/d 17
    it = wire(sc, d)
    drum, _sheave = drum_and_sheave(sc, it)
    assert drum["low"]
    info = lay_stations.along_info(it)
    assert any(x["name"] == "Drum" for x in info["low"])


def test_a_typed_min_bend_still_wins(sc):
    it = wire(sc, 0.3 / 18.0, mbr=0.05)
    drum, sheave = drum_and_sheave(sc, it)
    assert not drum["low"] and not sheave["low"]
    assert paths_sea.min_bend(it) == paths_sea.min_bend(it, drum=True) == pytest.approx(0.05)
    assert not paths_sea.mbr_default(it) and paths_sea.mbr_source(it) == ""


def test_a_cable_keeps_its_mbr_words(sc):
    """A power cable (not a wire rope) keeps 10 x Ø and the word MBR; the panel's words for both."""
    it = wire(sc, 0.02)
    assert ui_paths.mbr_default_text(it) == "(D/d 20, drum 18)"
    b = {"mbr": 0.2, "default": True, "rope": True}
    assert "sheave D/d 20" in ui_paths.bend_lines(b)[2][0]
    it.look = "POWER"
    bpy.context.view_layer.update()
    it = sc.fresing.cables["Wire"]
    assert not paths_sea.wire_rope(it)
    assert paths_sea.min_bend(it, drum=True) == pytest.approx(0.2)
    assert ui_paths.mbr_default_text(it) == "(default)"
    assert "10 × Ø" in paths_sea.mbr_source(it)
    assert not kinds.mbr_by_rule(it)
    it.look = "ROPE"
