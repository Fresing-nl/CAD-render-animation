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
    instant = R.Report()
    instant.test("limit", 1.015, 10)
    stored = dict(source="app:limit", subject="", start=1., end=1.)
    assert not instant.top([stored], fps=25)
    assert instant.top([stored], fps=60)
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
    report.timing([(0, 3)], 3.00000004)
    assert "hold 0 s" in report.rows[0].text
    report.test("jerk", 0, 40800, unit="mm/s")
    assert "40800 mm/s" in report.rows[-1].text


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


def test_every_rule_has_an_independent_limit_and_switch():
    for key, rule in R.RULES.items():
        check = R.Report()
        check.test(key, 1, rule.limit * (.5 if rule.below else 2))
        assert check.rows and check.rows[0].rule == key
        for limit in [None, rule.limit * (.25 if rule.below else 3)]:
            check = R.Report({key: limit})
            check.test(key, 1, rule.limit * (.5 if rule.below else 2))
            assert not check.rows


def test_only_use_live_clash_rows(monkeypatch):
    from types import SimpleNamespace as Obj
    pytest.importorskip("bpy")
    from fresing_render.blender import review_remarks as rv
    scene = Obj(fresing=Obj(cables=[Obj(part=Obj(name="Cord"))]))
    a = Obj(name="Example", fps="25")
    rows = [Obj(part_a=name, part_b="Shelf", label_a=name, label_b="Shelf", depth=.006, kind=kind,
                frame_from=26, frame_to=51) for name, kind in
            [("Cord", "CLASH"), ("Arm", "CLASH"), ("Hook", "NEAR"), ("Bolt", "MODEL")]]
    monkeypatch.setattr(rv.film_check, "is_current", lambda sc, name: True)
    saved = Obj(anim="Another film", rows=rows)
    monkeypatch.setattr(rv.clash, "settings", lambda sc: saved)
    monkeypatch.setattr(rv.clash, "state", lambda sc: {"checked": False})
    report = R.Report()
    assert not rv._clashes(scene, a, report) and not report.rows
    monkeypatch.setattr(rv.clash, "state", lambda sc: {"checked": True})
    assert not rv._clashes(scene, a, report) and not report.rows
    saved.anim = a.name
    assert rv._clashes(scene, a, report)
    assert [(r.rule, r.start, r.end) for r in report.rows] == [("cable", 1., 2.), ("clash", 1., 2.)]


def test_wheel_and_load_on_a_raised_surface(monkeypatch):
    from types import SimpleNamespace as Obj
    pytest.importorskip("bpy")
    from mathutils import Vector
    from fresing_render.blender import joints, lifting, lifting_rig, place, review_remarks as rv
    report, last = R.Report(), {}
    load = Obj(name="Box", rig_state="DOWN")
    motion = Obj(matrix_world=Obj(translation=Vector((0, 0, 2.5))))
    wheel = Obj(name="Wheel", motion=motion, roll=0)
    monkeypatch.setattr(joints, "get_value", lambda j: j.roll)
    monkeypatch.setattr(place, "floor_z", lambda s: 0.)
    monkeypatch.setattr(lifting_rig, "surface_at", lambda s, xy, z, **kw: (2, "deck"))
    monkeypatch.setattr(lifting, "plan", lambda s: Obj(loads=[load]))
    monkeypatch.setattr(lifting_rig, "ground_gap", lambda s, ld: {"gap": 0.})
    wheel_data = rv.Wheel(wheel, .5, set())
    for i in range(2):
        wheel.roll = 2 * i
        motion.matrix_world.translation = Vector((i, 0, 2.5))
        rv._contact(None, report, [wheel_data], last, i, 1)
    assert not report.rows
    # The centre is above a rut, but the tyre still rests on its shoulders.
    from mathutils import Matrix
    wheel_data.top, wheel_data.width = Obj(matrix_world=Matrix.Identity(4)), .3
    monkeypatch.setattr(lifting_rig, "surface_at", lambda s, xy, z, **kw: (2 if abs(xy[1]) > .1 else 1.8, "deck"))
    rv._contact(None, report, [wheel_data], last, 1.5, .5)
    assert not report.rows
    motion.matrix_world.translation = Vector((2, 0, 2.8))
    monkeypatch.setattr(lifting_rig, "ground_gap", lambda s, ld: {"gap": .3})
    rv._contact(None, report, [wheel_data], last, 2, 1)
    assert {r.rule for r in report.rows} == {"load", "wheel", "hang"}


def test_one_sibling_stays_behind():
    from types import SimpleNamespace as Obj
    import numpy as np
    pytest.importorskip("bpy")
    from fresing_render.blender import review_remarks as rv
    group = [Obj(name=name, matrix_world=Obj(translation=(x, 0, 0)))
             for name, x in [("A", 0), ("B", 1.1), ("C", 1.2)]]
    report = R.Report()
    rv._left_behind([(group, np.array([[0, 0, 0], [.1, 0, 0], [.2, 0, 0]]))], 1, .5, report)
    assert [(r.rule, r.subject) for r in report.rows] == [("behind", "A")]
