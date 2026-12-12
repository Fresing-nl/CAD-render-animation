"""Task 0659b: the nights archive (pccheck/nights.py) and the history's units (core history format 2). No Blender."""
import importlib.util
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(os.path.dirname(HERE), "fresing_render", "pccheck")


def _load_alone(name):
    """nights.py as the box runs it: the file on its own, not as part of the package."""
    spec = importlib.util.spec_from_file_location("fr_" + name, os.path.join(PKG, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["fr_" + name] = mod
    spec.loader.exec_module(mod)
    return mod


nights = _load_alone("nights")
from fresing_render.pccheck import core  # noqa: E402


def put(d, day, key="full", lines=None, app="0.2.500", finished=True):
    rec = {"app": app, "mode": key.split("+")[0], "key": key, "date": day + " 03:10", "finished": finished,
           "lines": lines}
    with open(os.path.join(d, f"{day}_{key}.json"), "w", encoding="utf-8") as fh:
        json.dump(rec, fh)


def line(seconds=10.0, status="OK", metrics=None, units=None):
    out = {"status": status, "seconds": seconds, "metrics": metrics or {}}
    if units is not None:
        out["units"] = units
    return out


def base(d, n=5, **kw):
    for i in range(n):
        put(d, f"2027-01-0{i + 1}", lines={"a": line(10.0 + 0.1 * i, **kw)})


# --- the rules agree with the PC check's own --------------------------------------------------------------------

def test_the_numbers_are_the_cores():
    assert nights.SLOWER == core.SLOWER and nights.SLOWER_BY_MODE == core.SLOWER_BY_MODE
    assert nights.MIN_S == core.MIN_SLOWER_S and nights.MIN_METRIC_S == core.MIN_SLOWER_METRIC_S


def test_the_file_stands_alone():
    src = open(os.path.join(PKG, "nights.py"), encoding="utf-8").read()
    assert "from ." not in src and "import bpy" not in src


# --- history format 2 ------------------------------------------------------------------------------------------

def _run():
    run = core.Run("0.2.500", "full", "2027-01-01 03:00", finished=True)
    r = core.Result("x.y", "X", "0.2.1", status="OK", seconds=3.0)
    r.metrics = {"render": (4.5, "s"), "playback": (12.0, "ms/frame"), "parts": (300, ""), "text": ("a", "")}
    run.results.append(r)
    return run


def test_record_keeps_units_beside_the_values():
    rec = core.run_record(_run())
    ln = rec["lines"]["x.y"]
    assert ln["metrics"] == {"render": 4.5, "playback": 12.0, "parts": 300.0}      # as format 1: name -> number
    assert ln["units"] == {"render": "s", "playback": "ms/frame", "parts": ""}
    assert core.HISTORY_FORMAT == 2


def test_format1_history_still_loads_and_compares(tmp_path):
    p = tmp_path / "history.json"
    old = {"format": 1, "runs": [{"app": "0.2.1", "mode": "full", "key": "full", "date": "2026-12-01 03:00",
                                  "finished": True,
                                  "lines": {"x.y": {"status": "OK", "seconds": 3.0, "metrics": {"render": 4.0}}}}]}
    p.write_text(json.dumps(old))
    hist = core.load_history(str(p))
    run = _run()
    run.results[0].seconds = 9.0
    core.compare(run, hist)
    assert "slower" in run.results[0].flags and run.results[0].metric_refs["render"] == 4.0
    new = core.add_to_history(hist, core.run_record(run))          # old and new records side by side
    assert new["format"] == 2 and len(new["runs"]) == 2
    core.save_history(str(p), new)
    again = core.load_history(str(p))
    run2 = _run()
    core.compare(run2, again)
    assert run2.compared_with.startswith("the run of 2027-01-01")


def test_a_newer_format_file_is_still_read(tmp_path):
    p = tmp_path / "history.json"
    p.write_text(json.dumps({"format": 3, "runs": [{"key": "full", "lines": {}, "future": True}]}))
    assert len(core.load_history(str(p))["runs"]) == 1


# --- units ----------------------------------------------------------------------------------------------------

def test_kind_of_unit_and_name():
    k = nights.kind_of
    assert k("x", "s") == "s" and k("x", "s/frame") == "s" and k("x", "ms") == "ms" and k("x", "ms/frame") == "ms"
    assert k("x", "frames/s") == "rate" and k("x", "MB") is None and k("x", "") is None and k("x", "deg") is None
    assert k("render time", None) == "s" and k("playback ms", None) == "ms" and k("turning pictures/s", None) == "rate"
    assert k("peak memory MB", None) is None and k("parts", None) is None


def test_ms_and_s_metrics_use_their_own_floors(tmp_path):
    d = str(tmp_path)
    for i in range(5):
        put(d, f"2027-01-0{i + 1}", lines={"a": line(10.0, metrics={"t": 10.0, "u": 10.0}, units={"t": "ms", "u": "s"})})
    put(d, "2027-01-06", lines={"a": line(10.0, metrics={"t": 13.0, "u": 10.5}, units={"t": "ms", "u": "s"})})
    r = nights.compare(d, "full")
    why = r["slower"][0]["why"]
    assert "t: 13" in why and "u:" not in why           # +3 ms is slower; +0.5 s is under 1.25 x
    put(d, "2027-01-07", lines={"a": line(10.0, metrics={"t": 10.0, "u": 13.0}, units={"t": "ms", "u": "s"})})
    r = nights.compare(d, "full")
    assert "u: 13" in r["slower"][0]["why"]
    # the same numbers with no units (format 1): a name that says nothing is read as seconds
    d2 = str(tmp_path / "f1")
    os.mkdir(d2)
    for i in range(5):
        put(d2, f"2027-01-0{i + 1}", lines={"a": line(10.0, metrics={"render": 10.0})})
    put(d2, "2027-01-06", lines={"a": line(10.0, metrics={"render": 13.0})})
    assert "render: 13" in nights.compare(d2, "full")["slower"][0]["why"]


def test_a_count_is_never_a_slowdown(tmp_path):
    d = str(tmp_path)
    for i in range(5):
        put(d, f"2027-01-0{i + 1}", lines={"a": line(10.0, metrics={"n": 100.0}, units={"n": ""})})
    put(d, "2027-01-06", lines={"a": line(10.0, metrics={"n": 900.0}, units={"n": ""})})
    assert nights.compare(d, "full")["slower"] == []


def test_a_rate_is_slower_when_it_drops(tmp_path):
    d = str(tmp_path)
    for i in range(5):
        put(d, f"2027-01-0{i + 1}", lines={"a": line(10.0, metrics={"fps": 30.0}, units={"fps": "frames/s"})})
    put(d, "2027-01-06", lines={"a": line(10.0, metrics={"fps": 40.0}, units={"fps": "frames/s"})})
    assert nights.compare(d, "full")["slower"] == []                  # faster is fine
    put(d, "2027-01-07", lines={"a": line(10.0, metrics={"fps": 20.0}, units={"fps": "frames/s"})})
    r = nights.compare(d, "full")
    assert r["slower"] and "a rate" in r["slower"][0]["why"]


# --- the comparison ----------------------------------------------------------------------------------------------

def test_one_slow_night_warns_two_are_worth_a_task(tmp_path):
    d = str(tmp_path)
    base(d)
    put(d, "2027-01-06", lines={"a": line(14.0)})
    r = nights.compare(d, "full")
    assert [s["line"] for s in r["slower"]] == ["a"] and r["confirmed"] == [] and nights.verdict(r) == 0
    put(d, "2027-01-07", lines={"a": line(14.5)})
    r = nights.compare(d, "full")
    assert r["confirmed"] == ["a"] and nights.verdict(r) == 1


def test_under_a_second_is_not_slower(tmp_path):
    d = str(tmp_path)
    for i in range(5):
        put(d, f"2027-01-0{i + 1}", lines={"a": line(1.0)})
    put(d, "2027-01-06", lines={"a": line(1.9)})                      # 1.9 x but 0.9 s
    assert nights.compare(d, "full")["slower"] == []


def test_stress_uses_its_own_factor(tmp_path):
    d = str(tmp_path)
    for i in range(5):
        put(d, f"2027-01-0{i + 1}", key="stress", lines={"a": line(100.0)})
    put(d, "2027-01-06", key="stress", lines={"a": line(120.0)})        # 1.2 x: slower for Stress, not for Full
    assert nights.compare(d, "stress")["slower"]
    d2 = str(tmp_path / "f")
    os.mkdir(d2)
    for i in range(5):
        put(d2, f"2027-01-0{i + 1}", lines={"a": line(100.0)})
    put(d2, "2027-01-06", lines={"a": line(120.0)})
    assert not nights.compare(d2, "full")["slower"]


def test_newly_failing_fixed_new_and_gone(tmp_path):
    d = str(tmp_path)
    base(d)
    put(d, "2027-01-06", lines={"a": line(status="FAILED"), "gone": line()})
    put(d, "2027-01-07", lines={"a": line(status="FAILED"), "n": line()})
    r = nights.compare(d, "full")
    assert r["still_failing"] == ["a"] and r["newly_failing"] == [] and r["new_lines"] == ["n"]
    assert r["gone_lines"] == ["gone"]
    put(d, "2027-01-08", lines={"a": line(), "n": line(status="FAILED")})
    r = nights.compare(d, "full")
    assert r["fixed"] == ["a"] and r["newly_failing"] == ["n"] and nights.verdict(r) == 1


def test_failed_nights_do_not_count_as_reference(tmp_path):
    d = str(tmp_path)
    put(d, "2027-01-01", lines={"a": line(10.0)})
    put(d, "2027-01-02", lines={"a": line(99.0, status="FAILED")})
    put(d, "2027-01-03", lines={"a": line(10.5)})
    assert nights.compare(d, "full")["slower"] == []


def test_kinds_are_apart_and_unfinished_is_said(tmp_path):
    d = str(tmp_path)
    base(d)
    put(d, "2027-01-06", key="full+own-ab", lines={"a": line(99.0)})
    put(d, "2027-01-06", lines={"a": line(10.0)}, finished=False)
    assert nights.compare(d, "full+own-ab")["compared_with"] == 0
    r = nights.compare(d, "full")
    assert "did not finish" in nights.markdown(r)


def test_empty_archive_and_bad_input(tmp_path, capsys):
    d = str(tmp_path)
    assert nights.main(["--archive", d]) == 0 and "No nights" in capsys.readouterr().out
    (tmp_path / "2027-01-01_full.json").write_text("{not json")
    assert nights.main(["--archive", d]) == 2
    (tmp_path / "2027-01-01_full.json").write_text(json.dumps({"lines": 3}))
    assert nights.main(["--archive", d]) == 2
    with pytest.raises(SystemExit):
        nights.main([])                                               # --archive is needed


def test_take_copies_tonights_runs_and_exit_codes(tmp_path, capsys):
    arch = str(tmp_path / "arch")
    hist = tmp_path / "history.json"
    runs = []
    for day, s in (("2027-01-01", 10.0), ("2027-01-02", 10.0), ("2027-01-03", 10.0), ("2027-01-04", 30.0),
                   ("2027-01-05", 31.0)):
        rr = _run()
        rr.date = day + " 03:00"
        rr.results[0].seconds = s
        runs.append(core.run_record(rr))
    # one history.json only keeps recent runs: take night by night, as the box does after every run
    for rec in runs:
        hist.write_text(json.dumps({"format": 2, "runs": [rec]}))
        assert nights.main(["--archive", arch, "--take", str(hist), "--date", rec["date"][:10],
                            "--json", str(tmp_path / "o.json"), "--github"]) in (0, 1)
    out = capsys.readouterr().out
    assert "::warning title=Box full::x.y slower two nights in a row" in out
    res = json.loads((tmp_path / "o.json").read_text())
    assert res[0]["confirmed"] == ["x.y"]
    assert sorted(os.listdir(arch)) == [f"2027-01-0{i}_full.json" for i in range(1, 6)]
    # a record of another date in history.json is not taken as tonight's
    hist.write_text(json.dumps({"format": 2, "runs": [runs[0]]}))
    nights.take(str(hist), arch, "2027-02-01")
    assert not os.path.exists(os.path.join(arch, "2027-02-01_full.json"))


def test_runs_as_a_plain_script_with_isolated_python(tmp_path):
    """The way the box starts it: the file alone, `python -I`, no package."""
    d = str(tmp_path)
    base(d)
    put(d, "2027-01-06", lines={"a": line(30.0)})
    put(d, "2027-01-07", lines={"a": line(31.0)})
    p = subprocess.run([sys.executable, "-I", os.path.join(PKG, "nights.py"), "--archive", d],
                       capture_output=True, text=True, cwd=str(tmp_path))
    assert p.returncode == 1, p.stderr
    assert "worth a task" in p.stdout
    # started by Blender: options after "--"
    p = subprocess.run([sys.executable, "-I", os.path.join(PKG, "nights.py"), "blender-ish", "--", "--archive", d],
                       capture_output=True, text=True, cwd=str(tmp_path))
    assert p.returncode == 1, p.stderr
