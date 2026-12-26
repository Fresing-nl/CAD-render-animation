"""Task 0572c: the lead motions window's bars – every button on the test crane (All at once, One after another by own
pace / equal, Add pause after, Put it after, Stops at the bar ends, Add with its refusals word for word, Backwards, Make
the way back, Record bars with a jump and a pause, Use the own pace, the stops' Add / Remove), the warning line's text,
a drag of a bar / its end / a stop / the ruler through the strip's own ``Drag`` (no mouse: Blender as a Python module
has no windows), Esc putting it back, and the strip's bars read from the rows.

Undo of a drag and the strip itself in the window: the real-app test ``tools/ui_test_lead_strip.py``.
"""

import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import joints, lead_motions, lead_strip, ops_lead_strip, tour  # noqa: E402
from fresing_render.blender import ui_lead_motions  # noqa: E402
from fresing_render.blender.lessons import crane  # noqa: E402
from fresing_render.core import lead_motions as core  # noqa: E402
from fresing_render.core import lead_strip as S  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
DEG = math.radians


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
    lead_strip.STATE.update(refused="", warn_key=None, busy=None)
    lead_strip.REC.update(on="", events=[], at={})
    return sc


def family(sc):
    """"Boom up" 0 → 30° (6 s), "Trolley out" 0 → 1.5 m (4 s); "Set up" runs Boom up 0–60 %, Trolley out 40–100 %."""
    boom = lead_motions.add(sc, "Boom up", [core.Row("Boom", 0.0, DEG(30))], seconds=6.0)
    trol = lead_motions.add(sc, "Trolley out", [core.Row("Trolley", 0.0, 1.5, easing="LINEAR")], seconds=4.0)
    comp = lead_motions.add(sc, "Set up")
    lead_motions.add_child_row(sc, comp, "Boom up", 0.0, 60.0)
    lead_motions.add_child_row(sc, comp, "Trolley out", 40.0, 100.0)
    return boom, trol, comp


def wins(lm):
    return [(round(r.start, 3), round(r.end, 3)) for r in lm.rows]


def val(sc, name):
    return joints.get_value(joints.find(sc, name))


def at_core(sc, lm):
    return core.values(lead_motions.to_core(lm), lm.position, lead_motions.lib_of(sc))


# ---------------------------------------------------------------------------
# the buttons
# ---------------------------------------------------------------------------

def test_all_at_once_and_one_after_another_by_own_pace_and_equal(scene):
    sc = scene
    _b, _t, comp = family(sc)
    assert bpy.ops.fresing.lead_bars(do="ALL") == {"FINISHED"}
    assert wins(comp) == [(0.0, 100.0), (0.0, 100.0)]
    sc.fresing.lead_overlap = 0.0
    assert bpy.ops.fresing.lead_bars(do="SEQ", pace=True) == {"FINISHED"}
    assert wins(comp) == [(0.0, 60.0), (60.0, 100.0)]                   # 6 s and 4 s at their own pace
    assert bpy.ops.fresing.lead_bars(do="SEQ", pace=False) == {"FINISHED"}
    assert wins(comp) == [(0.0, 50.0), (50.0, 100.0)]                   # equal bars
    sc.fresing.lead_overlap = 10.0
    assert bpy.ops.fresing.lead_bars(do="SEQ", pace=False) == {"FINISHED"}
    assert wins(comp) == [(0.0, 55.0), (45.0, 100.0)]                   # 10 % into the next one
    comp.position = 50.0
    want = at_core(sc, comp)
    assert all(abs(val(sc, j) - v) < 1e-5 for j, v in want.items())   # the model follows


def test_add_pause_after_the_picked_bar(scene):
    sc = scene
    _b, _t, comp = family(sc)
    sc.fresing.lead_overlap = 0.0
    bpy.ops.fresing.lead_bars(do="SEQ", pace=False)
    comp.rows_index = 0
    assert bpy.ops.fresing.lead_bars(do="PAUSE", size=10.0) == {"FINISHED"}
    assert wins(comp) == [(0.0, 45.0), (55.0, 100.0)]
    assert core.pauses(lead_motions.to_core(comp)) == [(45.0, 55.0)]


def test_put_it_after_from_the_warning_line(scene):
    sc = scene
    _b, _t, comp = family(sc)
    with lead_motions.quiet():                       # a joint row beside the children: Boom moved twice at once
        r = comp.rows.add()
        r.joint = "Boom"
        r["v0"], r["v1"] = DEG(30), DEG(10)
        r.start, r.end = 50.0, 100.0
    text, red, tip, after = ui_lead_motions.warning_line(sc, comp)
    assert red and text.startswith("“Boom up” and “Boom” both move Boom between 50 % and 60 %")
    assert text.endswith("from 50 % the later bar (“Boom”) has it.")
    assert after == (0, 2) and text in tip
    assert bpy.ops.fresing.lead_bars(do="AFTER", i=after[0], j=after[1]) == {"FINISHED"}
    assert wins(comp)[2] == (60.0, 100.0)                                # starts where Boom up ends, same width cut
    text, red, _tip, after = ui_lead_motions.warning_line(sc, comp)
    assert "both move Boom" not in text and after == ()


def test_no_warnings_line(scene):
    sc = scene
    _b, _t, comp = family(sc)
    assert ui_lead_motions.warning_line(sc, comp)[:2] == (ui_lead_motions.NO_WARNINGS, False)
    assert ui_lead_motions.NO_WARNINGS == "No warnings: no joint is moved by two bars at once, nothing jumps."


def test_stops_at_the_bar_ends_add_at_now_and_remove(scene):
    sc = scene
    _b, _t, comp = family(sc)
    assert bpy.ops.fresing.lead_bars(do="STOPS") == {"FINISHED"}
    assert [(s.name, s.at) for s in comp.stops] == [("Start", 0.0), ("After Boom up", 60.0), ("End", 100.0)]
    comp.position = 33.0
    assert bpy.ops.fresing.lead_stop_add() == {"FINISHED"}
    assert [(s.name, s.at) for s in comp.stops][1] == ("Stop", 33.0)
    comp.position = 80.0
    bpy.ops.fresing.lead_stop_add()
    assert "Stop 2" in [s.name for s in comp.stops]
    assert bpy.ops.fresing.lead_stop_remove(index=1) == {"FINISHED"}
    assert [s.name for s in comp.stops] == ["Start", "After Boom up", "Stop 2", "End"]


def test_add_and_its_refusals_word_for_word(scene):
    sc = scene
    boom, _t, comp = family(sc)
    deep = lead_motions.add(sc, "Deep")
    assert bpy.ops.fresing.lead_add_child(child="Set up") == {"FINISHED"}      # (Deep, the active one, runs Set up)
    assert [r.child for r in deep.rows] == ["Set up"]
    sc.fresing.lead_index = [m.name for m in sc.fresing.lead_motions].index("Set up")
    assert bpy.ops.fresing.lead_add_child(child="Set up") == {"CANCELLED"}
    assert lead_strip.STATE["refused"] == "“Set up” cannot run itself."
    assert ui_lead_motions.warning_line(sc, comp)[:2] == ("“Set up” cannot run itself.", True)
    assert bpy.ops.fresing.lead_add_child(child="Deep") == {"CANCELLED"}
    assert lead_strip.STATE["refused"] == ("“Deep” already runs “Set up” (Deep › Set up): a lead motion cannot end up "
                                           "running itself.")
    assert bpy.ops.fresing.lead_add_child(child="") == {"CANCELLED"}
    assert lead_strip.STATE["refused"] == "Pick the lead motion to add first (the field left of Add)."
    chain = [lead_motions.add(sc, f"L{k}") for k in range(4)]
    for k in range(3):
        lead_motions.add_child_row(sc, chain[k], f"L{k + 1}")             # L0 › L1 › L2 › L3
    sc.fresing.lead_index = [m.name for m in sc.fresing.lead_motions].index("Boom up")
    assert bpy.ops.fresing.lead_add_child(child="L0") == {"CANCELLED"}
    assert lead_strip.STATE["refused"].startswith("Too deep: “L0” would make ")
    assert lead_strip.STATE["refused"].endswith(" lead motions inside each other – at most 4.")
    boom = next(m for m in sc.fresing.lead_motions if m.name == "Boom up")      # (looked up again: the collection grew)
    assert len(boom.rows) == 1                                          # nothing was added
    # a change of the rows clears what was said
    sc.fresing.lead_index = [m.name for m in sc.fresing.lead_motions].index("Set up")
    bpy.ops.fresing.lead_add_child(child="Set up")
    comp = next(m for m in sc.fresing.lead_motions if m.name == "Set up")      # (looked up again: the collection grew)
    comp.rows[0].end = 70.0
    assert ui_lead_motions.warning_line(sc, comp)[0] != "“Set up” cannot run itself."


def test_backwards_swaps_from_and_to(scene):
    sc = scene
    _b, _t, comp = family(sc)
    comp.rows_index = 1
    comp.position = 100.0
    assert abs(val(sc, "Trolley") - 1.5) < 1e-5
    assert bpy.ops.fresing.lead_backwards() == {"FINISHED"}
    r = comp.rows[1]
    assert (r.child_from, r.child_to) == (100.0, 0.0)
    assert abs(val(sc, "Trolley")) < 1e-5                               # the model follows at once


def test_make_the_way_back_is_the_core_way_back(scene):
    sc = scene
    _b, _t, comp = family(sc)
    bpy.ops.fresing.lead_bars(do="STOPS")
    comp.in_menu = False
    want = core.way_back(lead_motions.to_core(comp))
    assert bpy.ops.fresing.lead_way_back() == {"FINISHED"}
    back = sc.fresing.lead_motions.get("Set up – back")
    got = lead_motions.to_core(back)
    assert [(r.child, r.start, r.end, r.child_from, r.child_to) for r in got.rows] \
        == [(r.child, r.start, r.end, r.child_from, r.child_to) for r in want.rows]
    assert [(s.name, s.at) for s in back.stops] == [(s.name, s.at) for s in want.stops]
    assert back.in_menu is False and sc.fresing.lead_motions[sc.fresing.lead_index] == back
    for p in (0.0, 30.0, 70.0, 100.0):                                  # the same way, reversed
        a = core.values(lead_motions.to_core(comp), 100.0 - p, lead_motions.lib_of(sc))
        b = core.values(got, p, lead_motions.lib_of(sc))
        assert all(abs(a[j] - b[j]) < 1e-6 for j in a)


def test_use_the_own_pace(scene):
    sc = scene
    _b, _t, comp = family(sc)
    assert abs(comp.seconds - 4.0) < 1e-6
    assert bpy.ops.fresing.lead_use_pace() == {"FINISHED"}
    assert abs(comp.seconds - 10.0) < 1e-6                              # 6 s over 60 %, 4 s over 60 %: 10 s


def test_record_bars_with_a_jump_and_a_pause(scene, monkeypatch):
    sc = scene
    _b, _t, comp = family(sc)
    clock = [100.0]
    monkeypatch.setattr(lead_strip.time, "monotonic", lambda: clock[0])
    sc.fresing.lead_index = [m.name for m in sc.fresing.lead_motions].index("Set up")
    assert bpy.ops.fresing.lead_record_bars() == {"CANCELLED"}   # (no question here; task 0695: no undo step)
    assert lead_strip.recording() == "Set up"
    trol = sc.fresing.lead_motions["Trolley out"]
    for k in range(1, 11):                                              # 0–2 s: Trolley out dragged 0 → 100 %
        clock[0] = 100.0 + 0.2 * k
        trol.position = 10.0 * k
    clock[0] = 104.0                                                    # 2 s nothing: a pause
    sc.fresing.lead_motions["Boom up"].position = 100.0                # a click: the slider jumps
    clock[0] = 110.0
    sc.fresing.lead_index = [m.name for m in sc.fresing.lead_motions].index("Set up")
    assert bpy.ops.fresing.lead_record_bars(stop=True) == {"FINISHED"}
    assert lead_strip.recording() == ""
    got = [(r.child, round(r.start, 3), round(r.end, 3), r.child_from, r.child_to) for r in comp.rows]
    assert got[0][:3] == ("Trolley out", 0.0, 20.0)                     # (0.2 s in: a short wait is no pause)
    assert got[0][3:] == (0.0, 100.0)                                   # from where it stood at Start
    assert got[1][:3] == ("Boom up", 40.0, 41.0)                        # the jump: a bar of 1 %, after the pause
    assert got[1][3:] == (0.0, 100.0)
    assert abs(comp.seconds - 10.0) < 1e-6 and abs(comp.position - 100.0) < 1e-6


def test_record_bars_with_nothing_dragged_says_so(scene):
    sc = scene
    _b, _t, comp = family(sc)
    bpy.ops.fresing.lead_record_bars()
    assert bpy.ops.fresing.lead_record_bars(stop=True) == {"CANCELLED"}
    assert lead_strip.STATE["refused"] == "No slider was dragged while recording: nothing to make bars of."
    assert wins(comp) == [(0.0, 60.0), (40.0, 100.0)]                   # the rows stay


def test_record_bars_leaves_out_a_loop_with_its_sentence(scene):
    sc = scene
    _b, _t, comp = family(sc)
    deep = lead_motions.add(sc, "Deep")
    lead_motions.add_child_row(sc, deep, "Set up")
    sc.fresing.lead_index = [m.name for m in sc.fresing.lead_motions].index("Set up")
    bpy.ops.fresing.lead_record_bars()
    sc.fresing.lead_motions["Deep"].position = 50.0
    sc.fresing.lead_motions["Boom up"].position = 50.0
    sc.fresing.lead_index = [m.name for m in sc.fresing.lead_motions].index("Set up")
    assert bpy.ops.fresing.lead_record_bars(stop=True) == {"FINISHED"}
    assert [r.child for r in comp.rows] == ["Boom up"]
    assert lead_strip.STATE["refused"].startswith("Left out: “Deep” already runs “Set up”")


# ---------------------------------------------------------------------------
# the strip: bars from the rows, a drag through ``Drag``
# ---------------------------------------------------------------------------

def test_bars_of_every_row_with_its_words(scene):
    sc = scene
    _b, _t, comp = family(sc)
    with lead_motions.quiet():
        r = comp.rows.add()
        r.joint = "Boom"
        r["v0"], r["v1"] = DEG(20), DEG(10)
        r.start, r.end = 50.0, 100.0
        r2 = comp.rows.add()
        r2.kind = "LEAD"
        r2.child = "Gone"
    comp.rows_index = 1
    bars = lead_strip.bars_of(sc, comp)
    assert [b.label for b in bars][:2] == ["Boom up · 0 → 100 %", "Trolley out · 0 → 100 %"]
    assert bars[2].label.startswith("Boom · 20") and not bars[2].child
    assert [b.selected for b in bars] == [False, True, False, False]
    assert bars[3].bad == "“Gone” is no longer there – pick another lead motion or remove the bar."
    assert lead_strip.bars_of(sc, comp) is bars                          # cached while the rows stay


def _lay(sc, lm):
    return S.layout(lead_strip.bars_of(sc, lm), 700, 230, 1.0, [s.at for s in lm.stops])


def test_a_drag_of_a_body_an_end_a_stop_and_the_ruler(scene):
    sc = scene
    _b, _t, comp = family(sc)
    lead_motions.set_stops(comp, [core.Stop("Half", 50.0)])
    lay = _lay(sc, comp)
    ppp = lay.px_per_pct()
    p = lay.placed[1]
    d = ops_lead_strip.Drag(sc, comp, lay, p.x1 - 2, S.END, 1)
    d.start()
    assert comp.rows_index == 1
    assert d.move(p.x1 - 2 - 20.2 * ppp) == "40–80 % of the slider"
    assert wins(comp)[1] == (40.0, 80.0)
    d.cancel()                                                           # Esc: back
    assert wins(comp)[1] == (40.0, 100.0)
    p = lay.placed[0]
    d = ops_lead_strip.Drag(sc, comp, lay, (p.x0 + p.x1) / 2, S.BODY, 0)
    d.start()
    d.move((p.x0 + p.x1) / 2 + 10 * ppp)
    assert wins(comp)[0] == (10.0, 70.0) and comp.rows_index == 0
    comp.position = 50.0
    want = at_core(sc, comp)
    assert all(abs(val(sc, j) - v) < 1e-5 for j, v in want.items())   # the model followed the drag
    d = ops_lead_strip.Drag(sc, comp, lay, lay.x_of(50), S.STOP, 0)
    assert d.move(lay.x_of(50) + 12.3 * ppp) == "Stop “Half” at 62 %"
    assert comp.stops[0].at == 62.0
    d.move(lay.x_of(50) + 19.0 * ppp, shift=True)                        # Shift: the nearest bar end (70 %)
    assert comp.stops[0].at == 70.0
    d.cancel()
    assert comp.stops[0].at == 50.0
    d = ops_lead_strip.Drag(sc, comp, lay, lay.x_of(25), S.RULER, -1)
    d.start()
    assert abs(comp.position - 25.0) < 0.06
    d.move(lay.x_of(90))
    assert abs(comp.position - 90.0) < 0.06
    want = at_core(sc, comp)
    assert all(abs(val(sc, j) - v) < 1e-5 for j, v in want.items())
    d.cancel()
    assert abs(comp.position - 50.0) < 1e-6


def test_shift_snaps_a_bar_to_the_other_bars_end(scene):
    sc = scene
    _b, _t, comp = family(sc)
    lay = _lay(sc, comp)
    ppp = lay.px_per_pct()
    p = lay.placed[1]
    d = ops_lead_strip.Drag(sc, comp, lay, p.x0 + 2, S.START, 1)
    d.move(p.x0 + 2 + 19.2 * ppp, shift=True)                           # 59.2 % → Boom up's end, 60 %
    assert wins(comp)[1] == (60.0, 100.0)


def test_the_strip_redraws_from_apply_and_never_fails_without_a_window(scene):
    sc = scene
    _b, _t, comp = family(sc)
    lead_strip.redraw()                                                  # no window: nothing, no error
    assert lead_strip.window() is None
    assert lead_strip.shown_key(sc, comp) == lead_strip._key(sc, comp)
    assert lead_strip.shown_key(sc, None) is None
