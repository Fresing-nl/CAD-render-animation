"""Task 0786 (0764's gaps 1, 2, 3, 6): the lead motions window.

1. The crash at +: every change of the list's length (and of a lead motion's rows and stops) draws the windows that
   show lead motions again at once (``lead_motions.settle_windows``) – the real-app proof is ``ui_test_lead_plus.py``.
2. The strip with a stop draws its ruler numbers and bar names (the stops' loop took the palette's name).
3. The window's words: a lead motion of lead motions is not counted in "joints", the own-pace line says what it is,
   Add's list never offers the lead motion itself (nor one that runs it); Return / Space in the window.
6. Clean-up's header follows Restore all.
"""

import math
import os
import sys
import types

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (build, form_window, lead_motions, lead_strip, logic, ops_lead_motions,  # noqa: E402
                                    tour, ui, ui_lead_motions)
from fresing_render.blender.lessons import crane  # noqa: E402
from fresing_render.core import lead_motions as core  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    tour._boom_joint(sc)
    crane._trolley(sc)
    lead_strip.STATE.update(refused="", warn_key=None, busy=None, hover=None, part=None, said="")
    return sc


def family(sc):
    boom = lead_motions.add(sc, "Boom up", [core.Row("Boom", 0.0, math.radians(30))], seconds=6.0)
    trol = lead_motions.add(sc, "Trolley out", [core.Row("Trolley", 0.0, 1.5, easing="LINEAR")], seconds=4.0)
    comp = lead_motions.add(sc, "Set up")
    lead_motions.add_child_row(sc, comp, "Boom up", 0.0, 60.0)
    lead_motions.add_child_row(sc, comp, "Trolley out", 40.0, 100.0)
    return boom, trol, comp


# ---- 1 -------------------------------------------------------------------------------------------------------------

def test_every_change_of_the_list_draws_the_windows_again_at_once(scene, monkeypatch):
    calls = []
    monkeypatch.setattr(lead_motions, "settle_windows", lambda: calls.append(1))
    sc = scene
    a = lead_motions.add(sc, "A")
    assert len(calls) == 1, "a new lead motion (+)"
    lead_motions.add_row(sc, a, "Boom")
    assert len(calls) == 2, "a joint's row"
    b = lead_motions.add(sc, "B")
    lead_motions.add_child_row(sc, b, "A")
    assert len(calls) == 4, "a lead motion's row"
    lead_motions.set_rows(a, [core.Row("Trolley", 0.0, 1.0)])
    assert len(calls) == 5, "rows replaced"
    lead_motions.set_stops(a, [core.Stop("Half", 50.0)])
    assert len(calls) == 6, "stops replaced"
    lead_motions.remove(sc, 0)
    assert len(calls) == 7, "a lead motion deleted"
    # rows made inside a new lead motion: one drawing, not one per row
    n = len(calls)
    lead_motions.add(sc, "C", [core.Row("Boom", 0.0, 0.3), core.Row("Trolley", 0.0, 0.5)])
    assert len(calls) == n + 1


def test_settling_needs_no_window(scene):
    n = lead_motions.SETTLED["count"]
    lead_motions.settle_windows()                        # Blender as a Python module: no window, nothing happens
    assert lead_motions.SETTLED["count"] == n


# ---- 2 -------------------------------------------------------------------------------------------------------------

def _drawn(monkeypatch, sc):
    texts, boxes = [], []
    gpu = types.SimpleNamespace(state=types.SimpleNamespace(blend_set=lambda *_a: None))
    monkeypatch.setitem(sys.modules, "gpu", gpu)
    monkeypatch.setattr(lead_strip, "_text", lambda x, y, t, *a, **k: texts.append(t))
    monkeypatch.setattr(lead_strip, "_boxes", lambda b: boxes.extend(b))
    monkeypatch.setattr(lead_strip, "_lines", lambda *a: None)
    region = types.SimpleNamespace(width=700, height=230)
    lead_strip._draw_strip(region, sc)
    return texts


def test_the_strip_with_a_stop_draws_its_ruler_and_bar_names(scene, monkeypatch):
    sc = scene
    _b, _t, comp = family(sc)
    without = _drawn(monkeypatch, sc)
    assert "50 %" in without and "Boom up" in " ".join(without)
    lead_motions.set_stops(comp, [core.Stop("Half", 50.0)])
    texts = _drawn(monkeypatch, sc)                      # raised "'int' object is not subscriptable" before 0786
    ruler = ["0 %", "25 %", "50 %", "75 %", "100 %"]
    assert [t for t in texts if t in ruler] == ruler
    assert any("Boom up" in t for t in texts) and any("Trolley out" in t for t in texts)


# ---- 3 -------------------------------------------------------------------------------------------------------------

def test_the_list_counts_joints_and_lead_motions_apart(scene):
    sc = scene
    boom, _t, comp = family(sc)
    assert lead_motions.rows_words(boom) == "1 joint"
    assert lead_motions.rows_words(comp) == "2 lead motions"
    lead_motions.add_row(sc, comp, "Trolley")
    assert lead_motions.rows_words(comp) == "1 joint, 2 lead motions"
    assert lead_motions.rows_words(lead_motions.add(sc, "Empty")) == "0 joints"


def test_the_own_pace_line_says_what_it_is(scene):
    sc = scene
    boom, _t, comp = family(sc)
    t = ui_lead_motions.pace_text(sc, comp)
    assert t.startswith("With each lead motion it runs at its own pace: ") and t.endswith(" s")
    assert "it runs none" in ui_lead_motions.PACE_NONE
    assert "pace" in bpy.ops.fresing.lead_use_pace.get_rna_type().description


def test_add_offers_neither_itself_nor_one_that_runs_it(scene):
    sc = scene
    boom, trol, comp = family(sc)
    other = lead_motions.add(sc, "Other")
    assert "Set up" not in lead_motions.child_choices(sc, comp)
    assert lead_motions.child_choices(sc, boom) == ["Trolley out", "Other"]      # not itself, not "Set up" (runs it)
    sc.fresing.lead_index = 0                                                      # Boom up picked in the window
    assert "Boom up" not in ops_lead_motions._child_search(None, bpy.context, "")
    sc.fresing.lead_index = list(sc.fresing.lead_motions).index(other)
    assert ops_lead_motions._child_search(None, bpy.context, "troll") == ["Trolley out"]
    assert "Other" not in ops_lead_motions._child_search(None, bpy.context, "")


def test_return_and_space_in_the_lead_windows(scene):
    assert form_window.is_page("fresing.lead_edit") and form_window.is_page("fresing.lead_keep_open")
    assert not form_window.is_page("fresing.about")
    keys = {(name, key) for name, key in form_window.PAGE_KEYS}
    assert ("Frames", "SPACE") in keys


# ---- 6 -------------------------------------------------------------------------------------------------------------

def test_cleanup_header_follows_restore_all(scene):
    sc = scene
    parts = [ob for ob in build.iter_parts(sc)][:3]
    assert ui._removed_count(sc) == 0
    logic.exclude(parts, True)
    n = ui._removed_count(sc)
    assert n >= 3
    assert bpy.ops.fresing.restore_excluded() == {"FINISHED"}
    assert ui._removed_count(sc) == 0                    # kept its old count before 0786
