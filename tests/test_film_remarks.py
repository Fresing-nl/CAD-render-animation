"""Look through my film (1040d)."""
import pytest

from fresing_render.core import review_remarks as R


def test_stretches_rank_ignore_and_other_places():
    report = R.Report({"dark": None, "small": 10})
    for i in range(50):
        report.test("edge", i / 2, 20, "Boom", subject="boom", gap=.5)
        report.test("small", i / 2, 12)
        report.test("dark", i / 2, 100)
    report.test("edge", 30, 20, "Boom", subject="boom")
    report.test("edge", 1, 20, "Hook", subject="hook")
    top = report.top([])
    assert [(r.start, r.end) for r in top] == [(0, 24.5), (1, 1), (30, 30)]
    ignored = dict(source="app:edge", subject="boom", state="ignored", start=0, end=24.5)
    assert report.top([ignored]) == top[1:]
    for i in range(50):
        report.test("pause", i * 10, 5)
    report.test("limit", 501, 10)
    assert len(report.top([])) == 12 and report.top([])[0].rule == "limit"


def test_time_and_label():
    report = R.Report()
    report.timing([(2, 4), (0, 3), (8, 10)], 10)
    report.label(0, .4, "A long sentence that no one can read in time")
    assert {r.rule for r in report.top([])} == {"pause", "end", "short"}
    report = R.Report({"pause": 5})
    report.timing([(0, 5), (9, 10)], 11)
    assert not report.top([])


def test_real_film_scan(tmp_path):
    import math
    import numpy as np
    bpy = pytest.importorskip("bpy")
    import addon_utils
    import fresing_render
    from test_review_things import _make
    from fresing_render.blender import animation, review_notes as notes, review_remarks as rv, review_try
    from fresing_render.core.quick_look import png_bytes

    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    try:
        from fresing_render.blender import prefs
        if prefs.get() is None:
            bpy.context.preferences.addons.new().module = prefs.ADDON_ID
        sc = _make("crane", tmp_path)
        animation.clear_keys(sc)
        a = sc.fresing.animations.add()
        a.name, a.fps = "Test lift", "25"
        sc.fresing.animations_index = len(sc.fresing.animations) - 1
        b = a.blocks.add()
        b.name, b.kind, b.joint = "Up", "JOINT", "Boom"
        b.start_rule, b.length_rule = "AT", "OWN"
        b.start, b.duration = 5, .5
        b.to_angle = math.radians(25)
        b.easing = "LINEAR"
        a.fin_title = "FictionalName"
        a.quality = "draft"
        animation.bake(sc, a)
        bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "film.blend"))
        sc.frame_set(9, subframe=.25)
        stream = rv.scan(sc)
        for _ in range(6):
            next(stream)
        stream.close()
        assert (sc.frame_current, sc.frame_subframe) == (9, .25)
        assert not notes.read(sc)
        pictures = tmp_path / "frames"
        pictures.mkdir()
        for f, colour in [(1, 0), (13, 255)]:
            pixels = np.full((90, 160, 4), colour, np.uint8)
            pixels[:, :, 3] = 255
            (pictures / f"frame_{f:04d}.png").write_bytes(png_bytes(pixels))
        list(rv.scan(sc, {"draft": None}, "fictionalname", str(pictures)))
        rows = {r["source"]: r for r in notes.read(sc)}
        assert "app:draft" not in rows
        assert {"app:client", "app:dark", "app:burnt", "app:missing", "app:pause", "app:jerk"} <= rows.keys()
        assert "FictionalName" not in rows["app:client"]["text"]
        assert rows["app:pause"]["end"] == 5
        assert b.easing == "LINEAR"
        notes.change(sc, rows["app:pause"]["id"], "ignore", reason="Intentional")
        animation.clear_keys(sc)
        rv.show_fix(sc, rows["app:jerk"]["id"])
        assert b.easing == "SMOOTH"
        review_try.reset_try(sc)
        assert b.easing == "LINEAR"
        b.start = 7
        animation.bake(sc, a)
        sc.frame_end = 178
        assert bpy.ops.fresing.film_silence(rule="draft") == {"FINISHED"}
        assert not prefs.get().remark_on_draft
        assert bpy.ops.fresing.film_remarks() == {"FINISHED"}
        after = notes.read(sc)
        assert not any(r["source"] == "app:draft" for r in after)
        assert sum(r["source"] == "app:pause" for r in after) == 1
        assert sum(r["source"] == "app:jerk" for r in after) == 1
        assert any(r["source"] == "app:end" and r["start"] == 177 / 25 for r in after)
    finally:
        fresing_render.unregister()
