"""1054a. No project data crosses the recorder boundary."""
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
