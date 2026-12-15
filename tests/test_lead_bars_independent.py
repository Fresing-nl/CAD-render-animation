"""Task 0572c – independent tests of the lead motions window's strip of bars and its buttons, written from the brief
(``tasks/0572c-lead-bars.md``) and the prep's DESIGN.md by a tester who did not write the code.

Pure layout / hit / drag maths (``core/lead_strip``) and the buttons + ``Drag`` on the test crane (bpy as a module).
A failing test here is a finding: its docstring says what the brief or a sensible user expects.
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
QUARTERS = [0.0, 25.0, 50.0, 75.0, 100.0]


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
    lead_strip.STATE.update(refused="", warn_key=None, busy=None, after=())
    lead_strip.REC.update(on="", events=[], at={})
    return sc


def family(sc):
    """"Boom up" Boom 0 → 30° (6 s), "Trolley out" Trolley 0 → 1.5 m (4 s); "Set up" runs Boom up 0–60 %, Trolley
    out 40–100 % (the active one)."""
    boom = lead_motions.add(sc, "Boom up", [core.Row("Boom", 0.0, DEG(30))], seconds=6.0)
    trol = lead_motions.add(sc, "Trolley out", [core.Row("Trolley", 0.0, 1.5, easing="LINEAR")], seconds=4.0)
    comp = lead_motions.add(sc, "Set up")
    lead_motions.add_child_row(sc, comp, "Boom up", 0.0, 60.0)
    lead_motions.add_child_row(sc, comp, "Trolley out", 40.0, 100.0)
    return boom, trol, comp


def select(sc, name):
    sc.fresing.lead_index = [m.name for m in sc.fresing.lead_motions].index(name)


def joint_row(lm, joint, v0, v1, start, end):
    with lead_motions.quiet():
        r = lm.rows.add()
        r.joint = joint
        r["v0"], r["v1"] = v0, v1
        r.start, r.end = start, end
    return r


def wins(lm):
    return [(round(r.start, 3), round(r.end, 3)) for r in lm.rows]


def val(sc, name):
    return joints.get_value(joints.find(sc, name))


def lay_of(sc, lm, width=700, height=230, scale=1.0):
    return S.layout(lead_strip.bars_of(sc, lm), width, height, scale, [s.at for s in lm.stops])


# ---------------------------------------------------------------------------
# the drag maths (no Blender)
# ---------------------------------------------------------------------------

def test_end_of_a_zero_width_bar_at_100_stays_inside_the_strip():
    """A bar of 0 % at 100 % (a jump at the end, or a row typed 100–100) grabbed by its end (the only handle a short bar
    has) must stay inside 0–100 %: the strip is a 0–100 % strip and the row's End cannot be above 100 %."""
    s, e = S.dragged(100.0, 100.0, S.END, 5.0)
    assert 0.0 <= s <= e <= 100.0, (s, e)
    s, e = S.dragged(99.6, 100.0, S.END, 0.0)
    assert 0.0 <= s <= e <= 100.0, (s, e)


def test_start_of_a_zero_width_bar_at_0_stays_inside_the_strip():
    """The same at the other end: a 0 % bar at 0 % whose start is dragged left gives no negative start."""
    s, e = S.dragged(0.0, 0.0, S.START, -5.0)
    assert 0.0 <= s <= e <= 100.0, (s, e)


def test_a_reversed_row_dragged_by_its_body_stays_inside_the_strip():
    """Starts at / Ends at are two separate fields on the page, so a row can read 80 → 20 (the core reads it as the
    window 20–80). A drag of its body must still keep the bar inside 0–100 % ("kept inside 0–100 %")."""
    s, e = S.dragged(80.0, 20.0, S.BODY, 50.0)
    assert 0.0 <= min(s, e) and max(s, e) <= 100.0, (s, e)


def test_a_reversed_row_is_drawn_over_its_window():
    """A row typed 80 → 20 runs over 20–80 % of the slider (``core.window``); its bar should cover 20–80 %, not shrink
    to a 4 px sliver at 50 %."""
    lay = S.layout([S.Bar(0, 80.0, 20.0, "r")], 700, 230)
    p = lay.placed[0]
    assert abs(p.x0 - lay.x_of(20)) < 1 and abs(p.x1 - lay.x_of(80)) < 1, (p.x0, p.x1, lay.x_of(20), lay.x_of(80))


@pytest.mark.parametrize("n", [9, 10, 11])
def test_lanes_squeezed_to_fit_show_every_bar(n):
    """DESIGN §1: more rows than fit → the lanes squeeze (down to 9 px) and only THEN "N more bars below". When the
    lanes were squeezed to exactly the room there is (still above 9 px), no bar may be hidden – at the default strip
    height of 230 px."""
    bars = [S.Bar(i, 0.0, 100.0, f"b{i}") for i in range(n)]
    lay = S.layout(bars, 700, 230, 1.0)
    assert lay.lane_h >= S.LANE_MIN
    assert lay.hidden == 0 and len(lay.placed) == n, (lay.lane_h, lay.hidden)


def test_many_bars_are_counted_as_hidden_and_never_cover_the_hint_line():
    """40 rows in a 230 px strip: lanes at their 9 px minimum, names left out, every bar either placed or counted as
    hidden, no placed lane under the hint line or over another lane."""
    bars = [S.Bar(i, 0.0, 100.0, f"b{i}") for i in range(40)]
    for scale in (1.0, 2.0):
        lay = S.layout(bars, 700 * scale, 230 * scale, scale)
        assert len(lay.placed) + lay.hidden == 40
        assert lay.hidden > 0 and not lay.names
        assert abs(lay.lane_h - S.LANE_MIN * scale) < 1e-9
        ys = sorted((p.y0, p.y1) for p in lay.placed)
        assert ys[0][0] >= S.HINT_H * scale - 1e-6
        assert all(a[1] <= b[0] + 1e-9 for a, b in zip(ys, ys[1:]))
        assert ys[-1][1] <= lay.ruler[0]


def test_hit_at_ui_scale_2_each_lane_its_own_bar_and_nothing_in_the_gaps():
    """At UI scale 2 every size doubles: a press in a lane hits that lane's bar (start / body / end at the right
    places), a press in the gap between lanes hits nothing, a press on the ruler is the ruler."""
    bars = [S.Bar(0, 20.0, 60.0, "a"), S.Bar(1, 20.0, 60.0, "b"), S.Bar(2, 10.0, 90.0, "c")]
    lay = S.layout(bars, 1400, 460, 2.0)
    for p in lay.placed:
        ym = (p.y0 + p.y1) / 2
        assert S.hit(lay, p.x0 + 2, ym) == (p, S.START)
        assert S.hit(lay, p.x1 - 2, ym) == (p, S.END)
        assert S.hit(lay, (p.x0 + p.x1) / 2, ym) == (p, S.BODY)
        assert S.hit(lay, (p.x0 + p.x1) / 2, p.y0 - S.LANE_GAP * 2.0 / 2) is None
    assert S.hit(lay, lay.x_of(50), lay.ruler[1] - 2) == (None, S.RULER)


def test_a_bar_of_0_percent_can_be_seen_grabbed_and_made_wider():
    """A jump recorded by a click may give a 0 % bar: it is drawn MIN_PX wide, its right half is its end, and dragging
    that end right gives a bar of at least 1 %."""
    lay = S.layout([S.Bar(0, 50.0, 50.0, "jump")], 700, 230)
    p = lay.placed[0]
    assert abs((p.x1 - p.x0) - S.MIN_PX) < 1e-6
    ym = (p.y0 + p.y1) / 2
    assert S.hit(lay, p.x1 - 0.5, ym) == (p, S.END)
    s, e = S.dragged(50.0, 50.0, S.END, 3.0)
    assert (s, e) == (50.0, 53.0)
    s, e = S.dragged(50.0, 50.0, S.END, 0.2)
    assert e - s >= S.MIN_W


def test_stop_ticks_at_0_and_100_percent_can_be_grabbed():
    """Stops at the very ends of the slider ("Start" 0 %, "End" 100 %, made by Stops at the bar ends) are ticks that
    can be dragged like any other."""
    lay = S.layout([S.Bar(0, 0.0, 100.0, "a")], 700, 230, 1.0, [0.0, 100.0])
    y = lay.ruler[0] + 2
    assert S.hit(lay, lay.x_of(0), y) == (0, S.STOP)
    assert S.hit(lay, lay.x_of(100), y) == (1, S.STOP)


def test_shift_with_nothing_near_still_moves_in_whole_percent():
    """Brief: "whole per cent, Shift snaps to other bars' ends, stops and quarters". With Shift held but nothing within
    reach the bar should still land on a whole per cent – not 17.3 %."""
    pts = QUARTERS
    assert S.dragged(10.0, 30.0, S.START, 7.3, True, pts, 10.0) == (17.0, 30.0)
    assert S.dragged(10.0, 30.0, S.END, 7.3, True, pts, 10.0) == (10.0, 37.0)
    assert S.dragged(10.0, 30.0, S.BODY, 7.3, True, pts, 10.0) == (17.0, 37.0)
    assert S.stop_dragged(50.0, 7.3, True, pts, 10.0) == 57.0


def test_shift_snaps_to_the_nearest_of_several_points():
    """Several snap points within reach: the nearest wins."""
    pts = [0.0, 48.0, 50.0, 51.0, 100.0]
    assert S.dragged(10.0, 30.0, S.END, 20.6, True, pts, 10.0) == (10.0, 51.0)     # 50.6: 51 is 4 px, 50 is 6 px
    assert S.dragged(10.0, 30.0, S.END, 18.4, True, pts, 10.0) == (10.0, 48.0)     # 48.4: 48 is 4 px


def test_one_after_another_with_a_large_overlap_stays_in_order_inside_the_strip():
    """Overlap goes up to 50 % (the field's max): four bars one after another still start in order, inside 0–100 %,
    the first at 0 %, the last ending at 100 %, each wider than nothing."""
    lm = core.LeadMotion("x", [core.Row(f"J{k}", 0.0, 1.0) for k in range(4)])
    w = core.one_after_another(lm, by_time=False, overlap=50.0)
    assert w[0][0] == 0.0 and w[-1][1] == 100.0
    assert all(0.0 <= a < b <= 100.0 for a, b in w)
    assert [a for a, _ in w] == sorted(a for a, _ in w)


# ---------------------------------------------------------------------------
# the buttons on the test crane
# ---------------------------------------------------------------------------

def test_put_it_after_never_leaves_a_bar_narrower_than_1_percent(scene):
    """A lead motion over the whole slider (Boom up 0–100 %) and a Boom row in the middle (40–60 %): the warning line
    offers Put it after. Pressing it must give a usable bar – at least MIN_W (1 %) wide, inside 0–100 % – not a 0 %
    bar parked at 100 % (a jump)."""
    sc = scene
    family(sc)
    comp = lead_motions.add(sc, "Whole")
    lead_motions.add_child_row(sc, comp, "Boom up", 0.0, 100.0)
    joint_row(comp, "Boom", DEG(30), DEG(10), 40.0, 60.0)
    text, red, _tip, after = ui_lead_motions.warning_line(sc, comp)
    assert red and after == (0, 1), text
    assert bpy.ops.fresing.lead_bars(do="AFTER", i=after[0], j=after[1]) == {"FINISHED"}
    a, b = wins(comp)[1]
    assert b - a >= S.MIN_W, wins(comp)


def test_put_it_after_three_overlapping_bars_leaves_no_empty_bar(scene):
    """Three bars that all move Boom (0–60, 40–100, 50–100): following Put it after on the warning line until it has
    nothing more to offer leaves no overlap and no bar under 1 % wide."""
    sc = scene
    family(sc)
    comp = lead_motions.add(sc, "Three")
    lead_motions.add_child_row(sc, comp, "Boom up", 0.0, 60.0)
    joint_row(comp, "Boom", DEG(30), DEG(20), 40.0, 100.0)
    joint_row(comp, "Boom", DEG(20), DEG(10), 50.0, 100.0)
    for _ in range(6):
        _t, _r, _tip, after = ui_lead_motions.warning_line(sc, comp)
        if not after:
            break
        assert bpy.ops.fresing.lead_bars(do="AFTER", i=after[0], j=after[1]) == {"FINISHED"}
    assert not core.overlaps(lead_motions.to_core(comp), lead_motions.all_core(sc))
    assert all(b - a >= S.MIN_W for a, b in wins(comp)), wins(comp)


def test_add_pause_after_the_last_bar(scene):
    """Add pause after on the last bar: a pause where nothing moves after it – the bars squeezed into the rest, the
    pause at the end of the slider."""
    sc = scene
    _b, _t, comp = family(sc)
    sc.fresing.lead_overlap = 0.0
    bpy.ops.fresing.lead_bars(do="SEQ", pace=False)
    comp.rows_index = 1
    assert bpy.ops.fresing.lead_bars(do="PAUSE", size=10.0) == {"FINISHED"}
    assert wins(comp) == [(0.0, 45.0), (45.0, 90.0)]
    assert core.pauses(lead_motions.to_core(comp)) == [(90.0, 100.0)]


def test_add_pause_after_a_bar_of_all_at_once(scene):
    """All at once, then a pause after one bar: every bar ends at 100 %, so the pause comes at the end; nothing gets
    pushed past 100 %."""
    sc = scene
    _b, _t, comp = family(sc)
    bpy.ops.fresing.lead_bars(do="ALL")
    comp.rows_index = 0
    assert bpy.ops.fresing.lead_bars(do="PAUSE", size=20.0) == {"FINISHED"}
    assert wins(comp) == [(0.0, 80.0), (0.0, 80.0)]


def test_one_after_another_by_own_pace_gives_a_still_child_a_usable_bar(scene):
    """(Doubtful expectation.) A child that runs none of its range (From = To = 50 %: it holds the trolley at 50 %)
    takes 0 s at its own pace. One after another still has to give it a bar of at least 1 % – a bar under 1 % cannot
    be grabbed by its start and the strip's own minimum is 1 %."""
    sc = scene
    _b, _t, comp = family(sc)
    comp.rows[1].child_from = 50.0
    comp.rows[1].child_to = 50.0
    sc.fresing.lead_overlap = 0.0
    assert bpy.ops.fresing.lead_bars(do="SEQ", pace=True) == {"FINISHED"}
    assert all(b - a >= S.MIN_W for a, b in wins(comp)), wins(comp)


def test_stops_at_the_bar_ends_keep_the_users_own_named_stops(scene):
    """(Doubtful expectation.) A stop is "the user's mark: it stays where it is when bars move" (0572a). Pressing
    Stops at the bar ends should add the suggested stops, not silently delete a stop the user named ("Transport" at
    40 %, which a Lead motion step may go to)."""
    sc = scene
    _b, _t, comp = family(sc)
    lead_motions.set_stops(comp, [core.Stop("Transport", 40.0)])
    assert bpy.ops.fresing.lead_bars(do="STOPS") == {"FINISHED"}
    assert ("Transport", 40.0) in [(s.name, s.at) for s in comp.stops], [(s.name, s.at) for s in comp.stops]


def test_a_refusal_is_said_only_on_its_own_lead_motions_line(scene):
    """Add refused on "Set up" says why on its warning line. Picking another lead motion in the window's list shows
    THAT lead motion's line – not "“Set up” cannot run itself." under Boom up."""
    sc = scene
    boom, _t, comp = family(sc)
    select(sc, "Set up")
    assert bpy.ops.fresing.lead_add_child(child="Set up") == {"CANCELLED"}
    assert ui_lead_motions.warning_line(sc, comp)[0] == "“Set up” cannot run itself."
    select(sc, "Boom up")
    text, red, _tip, _after = ui_lead_motions.warning_line(sc, boom)
    assert "Set up" not in text and not red, text


def test_the_warning_line_with_no_rows(scene):
    """A new lead motion with no rows: the line is there and says "No warnings …", not red, no Put it after; the
    layout buttons are not offered (they need rows)."""
    sc = scene
    lm = lead_motions.add(sc, "Empty")
    text, red, tip, after = ui_lead_motions.warning_line(sc, lm)
    assert (text, red, after) == (ui_lead_motions.NO_WARNINGS, False, ())
    assert not bpy.ops.fresing.lead_bars.poll()
    assert lead_strip.bars_of(sc, lm) == []
    lay = S.layout([], 700, 230)
    assert lay.placed == [] and lay.hidden == 0 and S.hit(lay, 300, 100) is None


def test_the_warning_line_names_a_missing_child_in_red(scene):
    """A bar whose lead motion is gone: red, with 0572a's sentence."""
    sc = scene
    _b, _t, comp = family(sc)
    with lead_motions.quiet():
        r = comp.rows.add()
        r.kind = "LEAD"
        r.child = "Gone"
    text, red, _tip, _after = ui_lead_motions.warning_line(sc, comp)
    assert red and text == "“Gone” is no longer there – pick another lead motion or remove the bar."


def test_warnings_are_worked_out_only_when_the_rows_change(scene, monkeypatch):
    """Brief: the warning line is "worked out only when the rows change (≈ 14 ms), never per redraw" – the slider
    moving is no change of the rows."""
    sc = scene
    _b, _t, comp = family(sc)
    calls = [0]
    real = core.warnings

    def counted(*a, **k):
        calls[0] += 1
        return real(*a, **k)
    monkeypatch.setattr(core, "warnings", counted)
    for _ in range(5):
        ui_lead_motions.warning_line(sc, comp)
    comp.position = 35.0
    ui_lead_motions.warning_line(sc, comp)
    assert calls[0] == 1
    comp.rows[0].end = 70.0
    ui_lead_motions.warning_line(sc, comp)
    assert calls[0] == 2


def test_a_bar_turns_from_red_to_fine_when_its_missing_lead_motion_appears_by_rename(scene):
    """A bar runs "Gone" (no such lead motion: red). The user renames another lead motion ("Spare") to "Gone": that bar
    now runs it and must no longer be drawn red with "no longer there" (the strip's cache of the bars must notice)."""
    sc = scene
    _b, _t, comp = family(sc)
    lead_motions.add(sc, "Spare", [core.Row("Boom", 0.0, DEG(5))])
    with lead_motions.quiet():
        r = comp.rows.add()
        r.kind = "LEAD"
        r.child = "Gone"
    assert lead_strip.bars_of(sc, comp)[2].bad
    sc.fresing.lead_motions["Spare"].name = "Gone"
    assert lead_motions.row_problem(sc, comp.rows[2], comp) == ""          # (the row is fine now)
    assert lead_strip.bars_of(sc, comp)[2].bad == "", lead_strip.bars_of(sc, comp)[2].bad


def test_make_the_way_back_of_joint_rows_with_stops(scene):
    """Make the way back: a NEW lead motion, the same way reversed – windows mirrored, values swapped, the stops at
    100 − their place in slider order; the model does not move; a second way back gets a name of its own."""
    sc = scene
    lm = lead_motions.add(sc, "Arm", [core.Row("Boom", 0.0, DEG(30), 0.0, 50.0, "EASE_IN"),
                                      core.Row("Trolley", 0.0, 1.5, 50.0, 100.0, "LINEAR")], seconds=5.0)
    lead_motions.set_stops(lm, [core.Stop("A", 20.0), core.Stop("B", 70.0)])
    lm.position = 30.0
    before = (val(sc, "Boom"), val(sc, "Trolley"))
    select(sc, "Arm")
    assert bpy.ops.fresing.lead_way_back() == {"FINISHED"}
    back = sc.fresing.lead_motions.get("Arm – back")
    assert back is not None
    assert [(s.name, round(s.at, 3)) for s in back.stops] == [("B", 30.0), ("A", 80.0)]
    rows = [(r.joint, round(r.v0, 6), round(r.v1, 6), r.start, r.end, r.easing) for r in back.rows]
    assert rows == [("Boom", round(DEG(30), 6), 0.0, 50.0, 100.0, "EASE_OUT"),
                    ("Trolley", 1.5, 0.0, 0.0, 50.0, "LINEAR")]
    assert abs(back.seconds - 5.0) < 1e-6
    assert (val(sc, "Boom"), val(sc, "Trolley")) == before
    select(sc, "Arm")
    bpy.ops.fresing.lead_way_back()
    assert len([m for m in sc.fresing.lead_motions if m.name.startswith("Arm – back")]) == 2


def test_unicode_names_through_add_warnings_bars_and_way_back(scene):
    """Names with accents, quotes, arrows and an emoji go through Add, the bars' words, the warning line and the way
    back without an error."""
    sc = scene
    name = "Kraan «Ø» ↑ é 🚢"
    lead_motions.add(sc, name, [core.Row("Boom", 0.0, DEG(30))], seconds=3.0)
    comp = lead_motions.add(sc, "Opbouw “ü”")
    assert bpy.ops.fresing.lead_add_child(child=name) == {"FINISHED"}
    joint_row(comp, "Boom", DEG(30), DEG(10), 50.0, 100.0)
    bars = lead_strip.bars_of(sc, comp)
    assert bars[0].label == f"{name} · 0 → 100 %"
    text, red, _tip, _after = ui_lead_motions.warning_line(sc, comp)
    assert red and name in text
    assert bpy.ops.fresing.lead_way_back() == {"FINISHED"}
    assert sc.fresing.lead_motions.get("Opbouw “ü” – back") is not None


# ---------------------------------------------------------------------------
# Record bars
# ---------------------------------------------------------------------------

def test_record_ignores_the_slider_of_the_lead_motion_being_recorded(scene, monkeypatch):
    """While Record bars runs for "Set up", moving Set up's own slider (its children follow) is no stroke: only the
    sliders of the lead motions it should run make bars, and nothing is "Left out"."""
    sc = scene
    _b, _t, comp = family(sc)
    clock = [10.0]
    monkeypatch.setattr(lead_strip.time, "monotonic", lambda: clock[0])
    select(sc, "Set up")
    assert bpy.ops.fresing.lead_record_bars() == {"CANCELLED"}   # task 0695: starting pushes no undo step
    clock[0] = 11.0
    comp.position = 50.0
    clock[0] = 12.0
    comp.position = 80.0
    boom = sc.fresing.lead_motions["Boom up"]
    boom.position = 0.0
    for k in range(1, 6):
        clock[0] = 13.0 + 0.2 * k
        boom.position = 20.0 * k
    clock[0] = 15.0
    select(sc, "Set up")
    assert bpy.ops.fresing.lead_record_bars(stop=True) == {"FINISHED"}
    assert [r.child for r in comp.rows] == ["Boom up"]
    assert lead_strip.STATE["refused"] == ""


def test_record_with_its_only_lead_motion_deleted_meanwhile_keeps_the_rows(scene, monkeypatch):
    """The only slider dragged while recording belongs to a lead motion deleted before Stop: nothing to make bars of –
    Stop is refused with a sentence and the old rows stay."""
    sc = scene
    _b, _t, comp = family(sc)
    clock = [10.0]
    monkeypatch.setattr(lead_strip.time, "monotonic", lambda: clock[0])
    select(sc, "Set up")
    bpy.ops.fresing.lead_record_bars()
    trol = sc.fresing.lead_motions["Trolley out"]
    for k in range(1, 4):
        clock[0] = 10.0 + 0.3 * k
        trol.position = 30.0 * k
    lead_motions.remove(sc, [m.name for m in sc.fresing.lead_motions].index("Trolley out"))
    clock[0] = 12.0
    select(sc, "Set up")
    before = wins(comp)
    assert bpy.ops.fresing.lead_record_bars(stop=True) == {"CANCELLED"}
    assert "Trolley out" in lead_strip.STATE["refused"]
    assert wins(comp) == before


# ---------------------------------------------------------------------------
# the drag through ``Drag`` (Esc, Undo-safety, UI scale)
# ---------------------------------------------------------------------------

def test_shift_snap_reach_grows_with_the_ui_scale(scene):
    """core/lead_strip: "All sizes are in pixels at UI scale 1 and multiplied by scale". At UI scale 2 a Shift drag
    snaps to another bar's end within 16 screen px (8 px at scale 1): Trolley out's start dragged to 1.1 % (≈15 px)
    short of Boom up's end (60 %) goes to 60 %."""
    sc = scene
    _b, _t, comp = family(sc)
    lay = lay_of(sc, comp, 1400, 460, 2.0)
    ppp = lay.px_per_pct()
    assert 1.1 * ppp < S.SNAP_PX * 2.0
    p = lay.placed[1]
    d = ops_lead_strip.Drag(sc, comp, lay, p.x0 + 2, S.START, 1)
    d.start()
    d.move(p.x0 + 2 + 18.9 * ppp, shift=True)
    assert wins(comp)[1] == (60.0, 100.0), wins(comp)


def test_esc_after_a_body_drag_puts_the_model_back(scene):
    """Esc puts it back: the row's window AND the model (it followed live while dragging)."""
    sc = scene
    _b, _t, comp = family(sc)
    comp.position = 50.0
    before = (val(sc, "Boom"), val(sc, "Trolley"))
    lay = lay_of(sc, comp)
    ppp = lay.px_per_pct()
    p = lay.placed[0]
    x = (p.x0 + p.x1) / 2
    d = ops_lead_strip.Drag(sc, comp, lay, x, S.BODY, 0)
    d.start()
    d.move(x + 25 * ppp)
    assert abs(val(sc, "Boom") - before[0]) > 1e-4                    # it followed
    d.cancel()
    assert wins(comp)[0] == (0.0, 60.0)
    assert abs(val(sc, "Boom") - before[0]) < 1e-6 and abs(val(sc, "Trolley") - before[1]) < 1e-6


def test_esc_after_a_ruler_drag_puts_the_slider_the_model_and_the_children_back(scene):
    """A drag on the ruler moves the slider (the model and the children's sliders follow); Esc puts all of it back."""
    sc = scene
    _b, _t, comp = family(sc)
    comp.position = 30.0
    kids = {n: sc.fresing.lead_motions[n].position for n in ("Boom up", "Trolley out")}
    before = (val(sc, "Boom"), val(sc, "Trolley"))
    lay = lay_of(sc, comp)
    d = ops_lead_strip.Drag(sc, comp, lay, lay.x_of(80), S.RULER, -1)
    d.start()
    d.move(lay.x_of(95))
    assert abs(comp.position - 95.0) < 0.06
    d.cancel()
    assert abs(comp.position - 30.0) < 1e-6
    assert {n: sc.fresing.lead_motions[n].position for n in kids} == pytest.approx(kids)
    assert abs(val(sc, "Boom") - before[0]) < 1e-6 and abs(val(sc, "Trolley") - before[1]) < 1e-6


def test_a_drag_survives_its_rows_or_its_lead_motion_going_away(scene):
    """Undo-safety: the rows deleted (an undo, Record replacing them) or the lead motion deleted while a drag runs –
    the next mouse move and Esc must not fail."""
    sc = scene
    _b, _t, comp = family(sc)
    lay = lay_of(sc, comp)
    ppp = lay.px_per_pct()
    p = lay.placed[1]
    d = ops_lead_strip.Drag(sc, comp, lay, p.x1 - 2, S.END, 1)
    d.start()
    d.move(p.x1 - 2 - 10 * ppp)
    comp.rows.clear()
    d.move(p.x1 - 2 - 20 * ppp)
    d.cancel()
    assert len(comp.rows) == 0
    _b2, _t2, comp2 = family(sc)
    lead_motions.set_stops(comp2, [core.Stop("Half", 50.0)])
    lay = lay_of(sc, comp2)
    d1 = ops_lead_strip.Drag(sc, comp2, lay, lay.x_of(50), S.STOP, 0)
    d2 = ops_lead_strip.Drag(sc, comp2, lay, lay.x_of(20), S.RULER, -1)
    d2.start()
    comp2.stops.clear()
    d1.move(lay.x_of(60))
    d1.cancel()
    lead_motions.remove(sc, [m.name for m in sc.fresing.lead_motions].index(comp2.name))
    assert d2.move(lay.x_of(70)) == ""
    d2.cancel()


def test_two_stops_at_one_place_a_drag_moves_only_the_one_grabbed(scene):
    """Two stops at 50 %: a press on their tick grabs one of them; dragging moves only that one, the other stays."""
    sc = scene
    _b, _t, comp = family(sc)
    lead_motions.set_stops(comp, [core.Stop("A", 50.0), core.Stop("B", 50.0)])
    lay = lay_of(sc, comp)
    k, part = S.hit(lay, lay.x_of(50), lay.ruler[0] + 2)
    assert part == S.STOP and k in (0, 1)
    d = ops_lead_strip.Drag(sc, comp, lay, lay.x_of(50), S.STOP, k)
    d.move(lay.x_of(50) + 10 * lay.px_per_pct())
    ats = sorted(round(s.at, 3) for s in comp.stops)
    assert ats == [50.0, 60.0]
