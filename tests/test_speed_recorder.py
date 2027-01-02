"""1054a. No project data crosses the recorder boundary."""

SECS = 4      # until a run has recorded it (task 1022)
import json
import subprocess
import sys
import zipfile

from fresing_render.core.speed import Recorder, archive, summary


def test_history_and_stop_are_separate():
    r = Recorder(0)
    r.beat(1)
    r.start(5)
    r.beat(5.01)
    r.beat(5.08)
    r.beat(305.3)
    d = r.report(306)
    assert d['seconds'] == 300 and d['waits'][0][1] == 70
    assert r.report(307, recent=True)['seconds'] == 30
    assert all(0 <= row[0] <= 30000 for row in r.report(307, recent=True)['waits'])


def test_nested_work_and_picture_are_charged_once():
    r = Recorder(0)
    r.start(0)
    r.work("panel 5 Scene & Render", .01, .08)
    r.work("button test", .0, .09, children=.07)
    r.beat(.1)
    r.work("handler update", .11, .19)
    r.beat(.2)
    r.work("timer test", .2, .28)
    r.beat(.29)
    r.frame(.42, 1, 120, 3050, 1820, "turn", "plain")
    r.beat(.43)
    d = r.report(.43)
    assert [w[2] for w in d["waits"]] == ["panel 5 Scene & Render", "handler update", "timer test", "3D picture"]
    assert d["waits"][0][3] == {"panel 5 Scene & Render": 70, "button test": 20, "Blender": 10}
    assert summary(d)["worst"][0][2] == "3D picture"


def test_two_views_and_readable_five_minutes(tmp_path):
    r = Recorder(0)
    r.start(0)
    for i in range(18000):
        for view in (1, 2):
            r.frame(i/60, view, 6, 3050, 1820, "turn", "plain")
        r.beat(i/60)
    d = r.report(300)
    assert len(d["frames"]) == 36000
    assert summary(d)["fps"]["turn"] == 60
    path = tmp_path / "test.zip"
    path.write_bytes(archive(d))
    assert path.stat().st_size < 2_000_000
    with zipfile.ZipFile(path) as z:
        assert json.loads(z.read("speed.json")) == dict(d, summary=summary(d))
    out = subprocess.check_output([sys.executable, "tools/read_speed.py", path, path], text=True)
    assert "60" in out and "Turning" in out and "Change" in out


def test_handler_then_heavy_picture_and_idle_between_turns():
    r = Recorder(0)
    r.start(0)
    r.work("handler", .01, .08)
    r.frame(.18, 1, 100, 800, 600, "turn", "plain")
    r.beat(.18)
    for t in (.20, 10.2, 10.22):
        r.frame(t, 1, 12, 800, 600, "turn", "plain")
    d = r.report(11)
    assert d['waits'][0][3] == {"handler": 70, "3D picture": 100, "Blender": 10}
    assert summary(d)["fps"]["turn"] == 50


def test_wait_across_a_cut_and_inside_draw():
    r = Recorder(0)
    r.start(0)
    r.beat(299.8)
    r.work("drawing", 299.8, 299.9)
    r.frame(299.96, 1, 160, 800, 600, "", "plain", inside_ms=100)
    r.beat(300.05)
    t, ms, _, parts = r.report(300.05)["waits"][-1]
    assert t == 300000 and ms == 200 and abs(sum(parts.values())-ms) < .1


def test_evaluated_instances_and_hidden_collections():
    import pytest
    bpy = pytest.importorskip("bpy")
    from fresing_render.blender.speed_stats import project
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        bpy.ops.mesh.primitive_cube_add()
        cube = bpy.context.object
        cube.name = "PRIVATE_NAME"
        group = bpy.data.collections.new("PRIVATE_GROUP")
        for c in list(cube.users_collection):
            c.objects.unlink(cube)
        group.objects.link(cube)
        for i in range(108):
            ob = bpy.data.objects.new("PRIVATE", None)
            ob.instance_type = "COLLECTION"
            ob.instance_collection = group
            bpy.context.scene.collection.objects.link(ob)
        counts = project(bpy.context)
        assert counts["shapes"] == 1
        assert counts["view_triangles"] == counts["base_render_triangles"] == 1296
        group.hide_render = True
        assert project(bpy.context)["base_render_triangles"] == 0
        assert "PRIVATE" not in json.dumps(counts)
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)


def test_real_python_events_slow_callbacks_and_exception(monkeypatch):
    import pytest
    from types import ModuleType
    bpy = pytest.importorskip("bpy")
    from time import perf_counter, sleep
    from fresing_render.blender.speed_hooks import Hooks

    class Probe:
        bl_label = "Test section"

        def draw(self, nested=False):
            if nested:
                timer()
            else:
                sleep(.06)

    def register():
        bpy.app.timers.register(timer, first_interval=99)

    def timer():
        sleep(.06)

    def handler():
        sleep(.06)
        raise ValueError("PRIVATE")

    probe = ModuleType(Hooks.__module__.rpartition(".")[0] + ".probe")
    for obj in (Probe, timer, handler, register):
        obj.__module__ = probe.__name__
        setattr(probe, obj.__name__, obj)
    monkeypatch.setitem(sys.modules, probe.__name__, probe)
    r = Recorder(perf_counter())
    h = Hooks(r, lambda a: 1)
    bpy.app.handlers.frame_change_post.append(handler)
    try:
        h.install()
        register()
        r.start(perf_counter())
        Probe().draw()
        r.beat(perf_counter())
        with pytest.raises(ValueError):
            handler()
        r.beat(perf_counter())
        timer()
        r.beat(perf_counter())
        Probe().draw(nested=True)
        r.beat(perf_counter())
        assert h.active is None and not h.stack
        d = r.report(perf_counter())
        assert [w[2] for w in d["waits"]] == [
            "panel Test section", "handler probe.handler", "timer probe.timer", "timer probe.timer"]
        assert "PRIVATE" not in json.dumps(d)
    finally:
        h.remove()
        bpy.app.handlers.frame_change_post.remove(handler)
        if bpy.app.timers.is_registered(timer):
            bpy.app.timers.unregister(timer)


def test_both_pc_checks_measure_the_same_actions(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from fresing_render.pccheck import checks, stress
    from fresing_render.pccheck.lines.speed import speed_check

    def child(cmd, *args, **kwargs):
        assert cmd[1:6] == ["-p", "0", "0", "3840", "2160"]
        assert cmd[9].endswith("speed_child.py")
        row = dict(turn=30, zoom=40, panels=5, hover=.6, pictures=17,
                   **{"five panels": 100, "longest wait": 60, "view triangles": 40000})
        return dict(width=3840, height=2160, machine=row, place=row)

    lines = {row.id: row for row in checks.LINES}
    assert lines["app.speed"].modes == ("full",)
    assert lines["stress.speed"].modes == ("stress",)
    assert lines["app.speed"].since == lines["stress.speed"].since
    monkeypatch.setattr(stress, "orbit_program", lambda: "blender")
    monkeypatch.setattr(stress, "run_orbit_child", child)
    rows = {}
    ctx = SimpleNamespace(work=str(tmp_path), metric=lambda k, v, unit: rows.update({k: (v, unit)}))
    assert "3840 x 2160" in speed_check(ctx)
    assert rows["place turn"] == (30, "pictures/s") and rows["machine zoom"] == (40, "pictures/s")
    assert len(rows) == 14


def test_slow_software_view_with_time_after_each_draw():
    r = Recorder(0)
    r.start(0)
    for i in range(4):
        r.frame(i*2+.8, 1, 650, 3100, 1800, "zoom", "plain")
        r.beat(i*2+2)
    assert summary(r.report(8))["fps"]["zoom"] == .5


def test_anonymous_export_and_existing_file_is_untouched(monkeypatch, tmp_path):
    import pytest
    from types import SimpleNamespace
    from time import perf_counter
    bpy = pytest.importorskip("bpy")
    from fresing_render.blender import speed_recorder as sr

    private = "PRIVATE_JOB_1054"
    r = Recorder(perf_counter())
    monkeypatch.setattr(sr, "_log", r)
    monkeypatch.setattr(sr, "_result", None)
    monkeypatch.setattr(sr, "_refresh", lambda: None)
    scene = bpy.context.scene
    original = scene.name, scene.render.filepath
    try:
        scene.name = private
        scene.render.filepath = str(tmp_path / private)
        r.start(perf_counter())
        sr._finish(bpy.context)
        path = tmp_path / (private + ".zip")
        op = SimpleNamespace(filepath=str(path), report=lambda *args: None)
        save = sr.FRESING_OT_speed_save.execute
        assert save(op, bpy.context) == {"FINISHED"}
        with zipfile.ZipFile(path) as z:
            assert z.namelist() == ["speed.json"]
            raw = z.read("speed.json")
            assert private.encode() not in raw and str(tmp_path).encode() not in raw
        before = path.read_bytes()
        assert save(op, bpy.context) == {"CANCELLED"} and path.read_bytes() == before
    finally:
        scene.name, scene.render.filepath = original


def test_history_drops_stale_data_even_without_an_explicit_recording():
    r = Recorder(0)
    for i in range(35):
        r.frame(i, 1, 5, 800, 600, "move", "plain")
        r.beat(i)
    assert len(r.frames) == 31
    d = r.report(34, recent=True)
    assert d["frames"][0][0] == 0 and d["frames"][-1][0] == 30000
    r.beat(65)
    assert not r.frames
