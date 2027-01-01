"""Task 0879b: a whole cable run in the app: one line, its sections from the ground, what is too tight, the film that digs, lays and opens the
pit, the changes afterwards."""

from __future__ import annotations

import math
import os

import numpy as np
import pytest

pytest.importorskip("bpy")

HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="module")
def app():
    import addon_utils
    import bpy

    import fresing_render
    fresing_render.register()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    from fresing_render.blender import cable_run_example as X
    assert "FINISHED" in bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", X.MODEL), quality="draft")
    scene = bpy.context.scene
    got = X.set_up(scene, spot=True)
    yield scene, got
    from fresing_render.blender import soil
    soil._RUNS.clear()
    fresing_render.unregister()


@pytest.fixture()
def run(app):
    """The run as the example made it, whatever a test did to it."""
    from fresing_render.blender import cable_run as R
    scene, got = app
    s = R.settings(scene)
    line, rows, own = s.line, R.rows_of(scene), s.own_sections
    yield scene, got
    s.line = line
    s["own_sections"] = own
    s["own_takes"] = False
    R.keep_rows(scene, rows)
    R.apply(scene, sections=False)


def test_the_ground_under_the_line_says_its_sections(run):
    from fresing_render.blender import cable_run as R
    from fresing_render.blender import maker_terrain as MT
    from fresing_render.blender import surroundings
    scene, _got = run
    assert [r.kind for r in R.settings(scene).sections] == ["WATER", "BEACH", "GAP", "INLAND"]
    q = R.read(scene)
    s, xy = R.way(q["points"], q["marks"])
    at = R.settings(scene).sections[1].start
    x, y = (np.interp(at, s, xy[:, k]) for k in (0, 1))
    assert abs(float(MT.current(scene).height(x, y)) - surroundings.waterline(scene)) < 0.15      # the beach starts at the water's edge
    x, y = (np.interp(R.settings(scene).sections[3].start + 4.0, s, xy[:, k]) for k in (0, 1))
    assert MT.current(scene).kind_at(np.array([x]), np.array([y]))[0] == "grass"


def test_the_whole_line_goes_through_and_ends_in_a_pit(run):
    from fresing_render.blender import cable_run as R
    scene, _got = run
    w = R.worked(scene)
    assert w.why == "" and 295.0 < w.run.length < 315.0
    assert not [f for f in w.run.findings if f.tight or f.fault]
    assert len(w.machine.cables) == 2
    assert w.inland == "END" and w.pit is not None and w.pit.deep == pytest.approx(2.2, abs=0.1)
    names = [q.name for q in w.route.sections]
    assert R.UP in names and names[-1] == R.OFF
    assert 7.0 < w.run.gaps[0].cable < 8.5                 # so much lies open that the bow at the turn is as wide as they take, no more
    up = next(q for q in w.route.sections if q.name == R.UP)
    assert up.eases and up.start < 189.4 - 15.0            # the tool comes up as it drives, before the corner
    assert not [f for f in w.run.findings if f.kind == "undug" and f.s > 100.0]        # … and in again: the guide has its slot


def test_the_example_goes_inland_in_one_wide_bend_with_the_tool_in_the_ground(run, monkeypatch):
    """The owner, 29 Dec 2026: a real one cannot turn sharply. No corner, no gap in the slot, nothing too tight; the bend has a piece from above."""
    from fresing_render.blender import cable_run as R
    from fresing_render.blender import cable_run_example as X
    scene, _got = run
    q = R.read(scene)
    P, marks = X.line(scene)
    R.settings(scene)["own_takes"] = False
    R.put(scene, P, None, marks, q["back"], q["z"])
    R.apply(scene, was=q)
    w = R.worked(scene)
    assert w.why == "" and not marks and not w.run.gaps and 280.0 < w.run.length < 300.0
    assert not [f for f in w.run.findings if f.tight or f.fault]
    assert "Everything goes through" in _drawn(scene, monkeypatch)[0]
    inland = (w.run.s > 100.0) & (w.run.s < w.ends)
    assert 1.0 / np.abs(np.asarray(w.run.bend)[inland]).max() > 70.0
    assert w.run.depth[(w.run.s > 40.0) & (w.run.s < w.ends)].min() > 2.0
    top = [t for t in R.takes(scene) if t.view == "TOP"]
    assert len(top) == 1 and 150.0 < top[0].s0 < top[0].s1 < 230.0


def test_a_bend_that_is_too_tight_is_said_and_rounded_or_lifted(run):
    import bpy

    from fresing_render.blender import cable_run as R
    from fresing_render.blender import ops_cable_run
    scene, _got = run
    q = R.read(scene)
    P = q["points"].copy()
    P[-2] += (-4.0, -22.0)
    for how in ("round", "lift"):
        R.put(scene, P, q["own"], q["marks"], q["back"], q["z"])
        R.apply(scene, was=q)
        f = ops_cable_run.tight(scene)
        assert f is not None and "GUIDE" in f.words and f.needs == pytest.approx(64.1, abs=0.5)
        for _ in range(6):
            if ops_cable_run.tight(scene) is None:
                break
            assert bpy.ops.fresing.run_mend(how=how) == {"FINISHED"}
        assert ops_cable_run.tight(scene) is None
        now = R.read(scene)
        assert len(now["marks"]) == 1 if how == "round" else len(now["marks"]) > 1


def test_deeper_needs_wider_bends_or_is_refused_in_words(run):
    from fresing_render.blender import cable_run as R
    scene, _got = run
    r = R.settings(scene).sections[1]
    R.worked(scene)
    assert "Smallest bend at this depth: 64 m" in R.smallest_words(scene, r)
    r.depth = 9.0                                          # the slide goes down 4.85 m
    w = R.worked(scene)
    assert w.run is None and "deep at most" in w.why and "Tool depth" in w.why
    r.depth = 4.0
    assert R.worked(scene).run is not None


def test_the_line_is_changed_in_the_view(run):
    from fresing_render.blender import cable_run as R
    from fresing_render.blender import run_dots as RD
    scene, _got = run
    RD._LINE.clear()
    ln = RD.line_of(scene)
    kinds = [d.id[0] for d in ln.dots]
    assert kinds.count("point") == 12 and kinds.count("section") == 4
    assert [d for d in ln.dots if d.kind == "stop"][0].id == ("point", 7)
    w = RD.RunWork(scene, ln)
    d = w.move(next(d for d in ln.dots if d.id == ("point", 9)), (52.0, -140.0, 0.0))
    assert d.id == ("point", 9)
    assert not w.rest(0.01) and w.rest(0.01)
    w.keep(type("C", (), {"scene": scene})())
    assert R.read(scene)["points"][9] == pytest.approx((52.0, -140.0))
    # a section's start slides along the line and stays there when the line changes elsewhere
    ln = RD.line_of(scene)
    w = RD.RunWork(scene, ln)
    w.slide(next(d for d in ln.dots if d.id == ("section", 2)), float(np.interp(110.0, ln.s, np.arange(len(ln.s)))))
    w.keep(None)
    assert R.settings(scene).own_sections and R.settings(scene).sections[2].start == pytest.approx(110.0, abs=0.6)
    w = RD.RunWork(scene, RD.line_of(scene))
    w.mark(next(d for d in w.line.dots if d.id == ("point", 7)), 0.0, False)
    assert w.q["marks"] == []
    with pytest.raises(ValueError, match="first and last"):
        w.mark(next(d for d in w.line.dots if d.id == ("point", 0)), 0.0, True)
    with pytest.raises(ValueError, match="first section"):
        w.delete(next(d for d in w.line.dots if d.id == ("section", 0)))


def test_rounding_keeps_the_user_s_points_and_a_drag_takes_the_added_ones_away(run):
    import bpy

    from fresing_render.blender import cable_run as R
    from fresing_render.blender import run_dots as RD
    scene, _got = run
    q = R.read(scene)
    P = q["points"].copy()
    P[-2] += (-4.0, -22.0)
    R.put(scene, P, q["own"], q["marks"], q["back"], q["z"])
    R.apply(scene, was=q)
    bpy.ops.fresing.run_mend(how="round", every=True)
    now = R.read(scene)
    n = len(now["own"])
    assert n > len(P) or not all(now["own"])
    first = next(k for k, v in enumerate(now["own"]) if not v)
    own = next(k for k in range(first, n) if now["own"][k])
    less, i = RD.without_added(now, own)
    assert less["own"][i] and sum(less["own"]) == sum(now["own"]) and len(less["own"]) < n


def test_the_film_runs_in_pieces_and_time_jumps_between_them(run):
    from fresing_render.blender import cable_run as R
    scene, got = run
    f = R.film_of(scene, R.item_of(scene), 25)
    assert got["step"].duration == pytest.approx(f.track.seconds)
    assert 45.0 < f.track.seconds < 75.0 and f.w.run.speeds().t[-1] > 5400.0           # an hour and a half in about a minute
    step = np.hypot(np.diff(f.rows[:, 0]), np.diff(f.rows[:, 1]))
    assert step.max() < 1.05                                                           # the ground is dug everywhere, also between the pieces
    assert np.all(np.diff(f.rows[:, 4]) >= -1e-9)
    # with its line drawn the other way it starts in the pit
    q = R.read(scene)
    n = len(q["points"])
    R.put(scene, q["points"][::-1], q["own"][::-1], [n - 1 - m for m in q["marks"]], False, None)
    R.apply(scene, was=q)
    w = R.worked(scene)
    assert w.inland == "START" and w.pit is not None and [r.kind for r in R.settings(scene).sections][-1] == "WATER"
    assert R.film_of(scene, R.item_of(scene), 25).pit_opens() > 0


def test_the_run_goes_away_and_leaves_the_machine(run):
    import bpy

    from fresing_render.blender import cable_run as R
    from fresing_render.blender import drive as DR
    scene, got = run
    n = len(DR.items(scene))
    assert n == 1 and R.owns(DR.items(scene)[0])
    keep = R.settings(scene).line
    top = got["machine"]
    assert bpy.ops.fresing.run_remove() == {"FINISHED"}
    assert not R.there(scene) and not len(DR.items(scene)) and top.name in scene.objects
    assert len(R.digging(scene, top)) == 1
    R.settings(scene).line = keep
    R.start_with(scene, top)
    a, b = R.set_up_film(scene)
    got["animation"], got["step"], got["drive"] = a, b, R.item_of(scene)


def test_what_is_missing_is_said_in_words(run):
    from fresing_render.blender import cable_run as R
    scene, got = run
    row = R.digging(scene, got["machine"])[0]
    row.slot = False
    assert "Nothing digs yet" in R.worked(scene).why
    row.slot = True
    assert R.worked(scene).why == ""
    j = scene.fresing.joints[got["joint"]]
    assert math.isclose(R.worked(scene).machine.tool.most, 4.4, abs_tol=0.3), j.name


def _drawn(scene, monkeypatch):
    import bpy
    from test_flex_panel import Layout

    from fresing_render.blender import ui as _ui
    from fresing_render.blender import ui_cable_run as U
    monkeypatch.setattr(_ui, "_OPEN_FOLDS", True)
    errors, texts, head = [], [], []
    cls = U.FRESING_PT_cable_run
    cls.draw(_panel(cls, Layout(errors, texts)), bpy.context)
    cls.draw_header_preset(_panel(cls, Layout(errors, head)), bpy.context)
    s = scene.fresing.cable_run
    for ul, rows in ((U.FRESING_UL_run_sections, s.sections), (U.FRESING_UL_run_takes, s.takes)):
        for i, it in enumerate(rows):
            ul.draw_item(None, bpy.context, Layout(errors, texts), s, it, 0, s, "", i)
    assert not errors, errors
    return texts, head


def _panel(cls, layout):
    names = [n for n in vars(cls) if n.startswith("_") and not n.startswith("__")]
    return type("P", (), {"layout": layout, **{n: vars(cls)[n] for n in names}})()


def test_the_panel_draws_and_no_row_comes_or_goes(run, monkeypatch):
    from fresing_render.blender import cable_run as R
    scene, _got = run
    R.worked(scene)
    good, head = _drawn(scene, monkeypatch)
    assert head and "m" in head[0]
    assert "Everything goes through" not in good and any("uncut from" in text for text in good), good
    assert "Beach" in good and "2.4 m deep" in good
    q = R.read(scene)
    P = q["points"].copy()
    P[-2] += (-4.0, -22.0)
    R.put(scene, P, q["own"], q["marks"], q["back"], q["z"])
    R.apply(scene, was=q)
    R.worked(scene)
    bad, head = _drawn(scene, monkeypatch)
    assert any(x.startswith("At ") and "needs 64 m" in x for x in bad), bad
    assert "too tight" in head[0]
    i, j = (x.index("Sections") for x in (good, bad))
    assert i == j, "a warning moved the rows"
    was = R.settings(scene).line
    R.settings(scene).line = ""
    none, head = _drawn(scene, monkeypatch)
    R.settings(scene).line = was
    assert head == ["none"] and "Draw the line…" in none


def test_what_several_cables_have_in_common_is_said_once():
    from fresing_render.blender.paths_ground import grouped
    bend = "Cable 'Cable {}' bends to R {} m behind the machine at frame 5; it may take R 1.50 m (its smallest bend)"
    side = "Cable 'Cable {}' lies {} m beside the way of its first wheel at frame 9: it is picked up from there."
    notes = [bend.format(k, r) for k, r in ((1, 0.61), (2, 0.42), (3, 0.70))] + ["Something else"] + [side.format(k, d) for k, d in ((1, 2.6), (2, 3.1))]
    got = grouped(notes)
    assert len(got) == 4 and got[0].startswith("Cable 'Cable 2' bends to R 0.42") and "2 more cables bend" in got[0]
    assert got[1:] == notes[3:]                                                 # (two alone are said as they are)


def test_round_it_goes_through_the_user_s_points_or_says_how_many_gave_way(run):
    from fresing_render.blender import cable_run as R
    from fresing_render.blender import ops_cable_run
    scene, _got = run
    for d, stays in (((-1.0, -7.0), None), ((-4.0, -22.0), None)):
        q = R.read(scene)
        line = R.settings(scene).line
        P = q["points"].copy()
        P[-2] += d
        R.put(scene, P, q["own"], q["marks"], q["back"], q["z"])
        R.apply(scene, was=q)
        assert ops_cable_run.tight(scene) is not None
        n = sum(R.read(scene)["own"])
        got = R.mend(scene, "round")
        now = R.read(scene)
        left = sum(now["own"])
        assert (left < n) == any("gave way" in w for w in got.done), (n, left, got.done)
        if left == n:
            for p, o in zip(P, q["own"]):
                if o:
                    assert np.hypot(*(now["points"] - p).T).min() < 0.01
        R.settings(scene).line = line
        R.apply(scene, was=now)


def test_its_tracks_stand_in_the_live_ground_and_on_it_when_nothing_presses(run, monkeypatch):
    from fresing_render.blender import cable_run as R
    from fresing_render.blender import drive as DR
    scene, _got = run
    item = R.item_of(scene)
    track, surface = DR.track_of(scene, item), DR.surface_of(scene, item)
    sunk = DR.places(item, track, surface)[0]
    monkeypatch.setattr(R, "SINKS", 0.0)
    on = DR.places(item, track, surface)[0]
    assert np.allclose(on[:, 2, 3] - sunk[:, 2, 3], 0.03, atol=1e-6) and np.allclose(on[:, :2], sunk[:, :2])
    assert DR.PLACES[0] is R._places


def test_end_wheel_cannot_replace_the_digging_arm(run):
    import bpy
    from fresing_render.blender import cable_run as R
    scene, got = run
    wheel = scene.fresing.tracks[0].wheels[-1].part
    bpy.ops.object.select_all(action="DESELECT")
    wheel.select_set(True)
    bpy.context.view_layer.objects.active = wheel
    assert bpy.ops.fresing.run_digs() == {"CANCELLED"}
    assert R.tool_joint(scene).name == got["joint"]
    assert R.worked(scene).why == ""


def test_check_before_build_marks_the_uncut_stretch(run, monkeypatch):
    import time
    import bpy
    from fresing_render.blender import cable_run as R, run_dots
    scene, _ = run
    R._WORK.pop(scene.session_uid, None)
    with monkeypatch.context() as patch:
        patch.setattr(R, "film_of", lambda *args: pytest.fail("checking a bend built a film"))
        start = time.perf_counter()
        assert bpy.ops.fresing.run_check() == {"FINISHED"}
        assert time.perf_counter() - start < 30
        w = R.known(scene)
        assert w.run.gaps and not w.run.faults
        line = run_dots.line_of(scene)
        assert line.tight and any("uncut" in text for _, text in line.notes)


def test_drive_check_keeps_the_plan_until_the_ground_changes(run, monkeypatch):
    from fresing_render.blender import cable_run as R, drive as DR, maker_terrain
    from fresing_render.core import drive_plan
    scene, got = run
    item = R.item_of(scene)
    first = R.film_of(scene, item, 25, DR._ground(scene))
    with monkeypatch.context() as patch:
        patch.setattr(drive_plan, "Planner", lambda *args: pytest.fail("the same drive was planned twice"))
        assert R.film_of(scene, item, 25, DR._ground(scene)) is first
    t = maker_terrain.current(scene)
    t.refresh_all()
    assert R.film_of(scene, item, 25, DR._ground(scene)) is not first
