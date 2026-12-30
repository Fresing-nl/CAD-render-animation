"""Task 1022: a piece that runs out of time is no red – what is done counts, new pieces do the rest, only a test that
hangs is a fault, and it is named."""

SECS = 75      # until a run has recorded it (task 1022)
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ci_groups  # noqa: E402
import ci_layout  # noqa: E402
import ci_pytest_summary  # noqa: E402
import ci_rest  # noqa: E402
import merge_train as mt  # noqa: E402
import test_reach as tr  # noqa: E402

FILES = {"test_ok.py": "def test_a():\n    pass\n",
         "test_no.py": "def test_b():\n    assert 0, 'a real fault'\n",
         "test_slow.py": "import time\ndef test_quick():\n    pass\ndef test_s():\n    time.sleep(60)\n",
         "test_both.py": "import time\ndef test_wrong():\n    assert 0, 'before the time was over'\ndef test_s():\n    time.sleep(60)\n",
         "test_deaf.py": "import signal, subprocess, sys, time\ndef test_d():\n    signal.signal(signal.SIGINT, signal.SIG_IGN)\n"
                         "    subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(61.5)'])\n    time.sleep(60)\n",
         "test_catches.py": "import time\ndef test_c():\n    try:\n        time.sleep(60)\n    except KeyboardInterrupt:\n"
                            "        assert 0, 'its own words about the stop'\n"}


def a_piece(tmp_path, names, seconds, round_=1, **env):
    """tools/test_reach.py each, as tests.yml starts it, in a job whose tests must stop in ``seconds``."""
    (tmp_path / "tests").mkdir(exist_ok=True)
    for n in names:
        (tmp_path / "tests" / n).write_text(FILES[n])
    out = tmp_path / "github_output"
    code = ("import sys, os; sys.path.insert(0, %r); import test_reach as tr, ci_rest\n"
            "sys.exit(tr.each(%r, ['-p', 'ci_shard', '-q', '-rfE', '--disable-warnings'], 4, junit=%r, root=%r))" % (
                os.path.join(ROOT, "tools"), ["tests/" + n for n in names], str(tmp_path / "x.xml"), str(tmp_path)))
    e = {k: v for k, v in os.environ.items() if not k.startswith(("FR_", "JOB_", "GITHUB_", "PYTEST_"))}
    minutes = 19
    e.update(JOB_T0=str(time.time() + seconds - (minutes - ci_rest.STOP_BEFORE_MIN) * 60), FR_JOB_MIN=str(minutes),
             FR_LEFT_TO=str(tmp_path / "left"), FR_PIECE="7", FR_ROUND=str(round_), GITHUB_OUTPUT=str(out),
             PYTHONPATH=os.path.join(ROOT, "tools"), **env)
    r = subprocess.run([sys.executable, "-c", code.replace("import test_reach as tr, ci_rest\n", "import test_reach as tr, ci_rest\n"
                        "ci_rest.LAST_START_MIN = 0.02\n" + ("ci_rest.HANG_MIN = 0.03\n" if env.get("FR_HANG") else ""))],
                       env=e, capture_output=True, text=True, timeout=100)
    left = tmp_path / "left" / ci_rest.LEFT
    return r.returncode, r.stdout + r.stderr, json.loads(left.read_text()) if left.exists() else None, (
        out.read_text() if out.exists() else "")


def test_a_slow_piece_is_green_and_hands_over_what_it_did_not_finish(tmp_path):
    code, log, left, said = a_piece(tmp_path, ["test_ok.py", "test_slow.py", "test_catches.py"], 6)
    assert code == 0, log
    assert left["kind"] == "t" and left["piece"] == "7" and said == "left=7\n"
    assert [i["file"] for i in left["items"]] == ["tests/test_slow.py", "tests/test_catches.py"]
    slow = left["items"][0]
    assert slow["at"] == "tests/test_slow.py::test_s" and slow["secs"] > 2 and slow["at_secs"] > 1
    cases = [c.get("name") for c in ET.parse(tmp_path / "x.xml").getroot().iter("testcase")]
    assert cases == ["test_a"]                        # the stopped files' times are no times: nothing of them is recorded
    assert "1 of 3 test files green" in log and "FAILED" not in log and mt.failing_names(log) == set()
    assert ci_pytest_summary.main([str(tmp_path / "x.xml"), "--max-skipped", "0"]) == 0


def test_a_fault_in_a_slow_piece_is_red_at_once(tmp_path):
    code, log, left, _ = a_piece(tmp_path, ["test_no.py", "test_both.py"], 6)
    assert code == 1 and [i["file"] for i in left["items"]] == ["tests/test_both.py"]
    names = [c.get("name") for c in ET.parse(tmp_path / "x.xml").getroot().iter("testcase")]
    assert sorted(names) == ["test_b", "test_wrong"]
    assert {"tests/test_no.py", "tests/test_both.py"} <= mt.failing_names(log)


def test_a_test_that_does_not_listen_is_ended_with_all_it_started(tmp_path):
    t0 = time.time()
    code, log, left, _ = a_piece(tmp_path, ["test_deaf.py"], 5)
    assert code == 0 and left["items"][0]["file"] == "tests/test_deaf.py" and time.time() - t0 < 50
    ps = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout.splitlines()
    assert not [x for x in ps if x.endswith("-c import time; time.sleep(61.5)")]


def test_no_time_left_begins_nothing(tmp_path):
    code, log, left, _ = a_piece(tmp_path, ["test_ok.py", "test_no.py"], 0.5)
    assert code == 0 and [(i["file"], i["secs"]) for i in left["items"]] == [("tests/test_ok.py", 0.0), ("tests/test_no.py", 0.0)]


def test_a_test_that_hangs_is_a_fault_with_its_name_in_the_new_piece(tmp_path):
    code, log, left, said = a_piece(tmp_path, ["test_ok.py", "test_slow.py"], 7, round_=2, FR_HANG="1")
    assert code == 1 and left is None and not said    # nothing is handed over a second time
    assert "FAILED tests/test_slow.py::test_s - did not end in" in log and ci_rest.out_of_time(log) == []
    assert mt.failing_names(log) == {"tests/test_slow.py"} and "in test_s" in log          # and where it stood
    names = [c.get("name") for c in ET.parse(tmp_path / "x.xml").getroot().iter("testcase")]
    assert sorted(names) == ["test_a", "test_s"]


def test_a_slow_machine_twice_is_no_fault_of_a_test(tmp_path):
    code, log, left, said = a_piece(tmp_path, ["test_ok.py", "test_slow.py"], 6, round_=2)
    assert code == 1 and left is None and ci_rest.out_of_time(log) == ["tests/test_slow.py"]
    assert mt.failing_names(log) == set()


def test_without_a_job_there_is_no_clock(monkeypatch):
    for env in ({}, {"JOB_T0": "1", "FR_JOB_MIN": "19"}, {"FR_LEFT_TO": "x"}, {"JOB_T0": "x", "FR_JOB_MIN": "19", "FR_LEFT_TO": "x"}):
        c = ci_rest.Clock(env)
        assert not c.on and c.may_start() and c.left() == float("inf")


def test_the_clock():
    now = [0.0]
    c = ci_rest.Clock({"JOB_T0": "0", "FR_JOB_MIN": "19", "FR_LEFT_TO": "x", "FR_AFTER_MIN": "4"}, now=lambda: now[0])
    assert c.stop == 11 * 60
    now[0] = 8 * 60.0
    assert not c.may_start() and c.may_start(30) and c.may_start(80) and not c.may_start(200)
    now[0] = 6 * 60.0
    assert c.may_start(500)                           # early: whatever it takes


# ------------------------------------------------------------------------------------------------ the rest's plan

def item(f, secs=0.0, shard=None):
    return {"file": f, "secs": secs, "shard": shard}


def test_the_rest_goes_to_two_new_pieces_or_more():
    t = {f"tests/test_x{n}.py": 30.0 for n in range(6)}
    got = ci_rest.plan_suite([item(f) for f in t], t)
    assert len(got) == 2 and sorted(" ".join(g["files"] for g in got).split()) == sorted(t)
    assert [g["name"] for g in got] == ["rest1", "rest2"] and all(g["workers"] == 2 and g["round"] == "2" for g in got)
    assert len(ci_rest.plan_suite([item("tests/test_x1.py")], t)) == 1                        # one file: one piece
    many = {f"tests/test_x{n}.py": 200.0 for n in range(12)}
    got = ci_rest.plan_suite([item(f) for f in many], many)
    assert len(got) > 3 and all(g["minutes"] <= ci_rest.REST_MIN + 1 for g in got)


def test_a_file_that_ran_long_is_a_piece_of_its_own_and_parts_come_together():
    t = {"tests/test_a.py": 50.0, "tests/test_b.py": 50.0, "tests/test_c.py": 900.0}
    part = lambda *i: {"i": list(i), "k": 5, "alone": []}  # noqa: E731
    got = ci_rest.plan_suite([item("tests/test_a.py", 800.0), item("tests/test_b.py"), item("tests/test_c.py", 0, part(1)),
                              item("tests/test_c.py", 3, part(4))], t)
    a = next(g for g in got if "test_a.py" in g["files"])
    assert a["files"] == "tests/test_a.py" and a["workers"] == 1 and not a["shards"]
    c = next(g for g in got if "test_c.py" in g["files"])
    assert json.loads(c["shards"])["tests/test_c.py"] == part(1, 4)


def test_the_rest_of_the_real_app():
    full = ci_layout.lines("F")
    stops = [i for i, _ in ci_layout.tour_stops()][:9]
    req = ci_layout.requires()
    needy = next(i for i in full if req.get(i))
    items = [{"key": "ui1", "secs": 500.0}, {"key": "start", "secs": 0.0}, {"key": "panel", "secs": 0.0},
             {"pcc": "full", "ids": [*full[:7], needy]}, {"pcc": "tour", "ids": stops}]
    got = ci_rest.plan_real(items)
    assert sorted(k for g in got for k in g["tests"].split(",") if k) == ["panel", "start", "ui1"]
    assert next(g for g in got if "ui1" in g["tests"])["tests"] == "ui1"
    pcs = [p for g in got for p in json.loads(g["pcc"] or "[]")]
    assert sorted(i for p in pcs if p["pcc"] == "full" for i in p["ids"]) == sorted({*full[:7], needy})
    assert sorted(i for p in pcs if p["pcc"] == "tour" for i in p["ids"]) == sorted(stops)
    assert sum(p["pcc"] == "full" for p in pcs) == 2 and all(p["sets"] and p["with"] == ["tour.build"] for p in pcs if p["pcc"] == "tour")
    assert all(set(req[needy]) <= set(p["ids"] + p["with"]) for p in pcs if needy in p["ids"])
    assert len({g["name"] for g in got}) == len(got)


def test_only_the_newest_attempt_of_a_piece_counts():
    names = ["left-t-7-1", "left-t-7-2", "left-t-17-1", "left-r-r7-1", "left-t-7-10", "linux-test-suite-7", "left-t-7"]
    assert sorted(ci_rest.newest(names).values()) == ["left-r-r7-1", "left-t-17-1", "left-t-7-10"]


def test_the_job_writes_the_new_pieces_and_what_it_took(monkeypatch, tmp_path, capsys):
    parts = {1: {"kind": "t", "piece": "3", "items": [item("tests/test_ci_tools.py", 300.0), item("tests/test_stamps.py")]},
             2: {"kind": "r", "piece": "r2", "items": [{"key": "start", "secs": 0.0}]}}
    monkeypatch.setattr(ci_rest, "_artifacts", lambda run: [{"name": "left-t-3-1", "id": 1}, {"name": "left-r-r2-1", "id": 2},
                                                            {"name": "windows-installer", "id": 3}])
    monkeypatch.setattr(tr, "download", lambda i: {ci_rest.LEFT: json.dumps(parts[i]).encode()})
    env = {"GITHUB_OUTPUT": str(tmp_path / "o")}
    assert ci_rest.cmd_plan("5", env) == 0
    out = dict(ln.split("=", 1) for ln in (tmp_path / "o").read_text().splitlines())
    assert out["taken"] == "left-r-r2-1 left-t-3-1"
    files = {f for g in json.loads(out["suite"]) for f in g["files"].split()}
    assert files == {"tests/test_ci_tools.py", "tests/test_stamps.py"} and json.loads(out["realapp"])[0]["tests"] == "start"


# ------------------------------------------------------------------------------------------------ the real app

def a_real_piece(monkeypatch, tmp_path, capsys, plays, only="", pcc=(), round_=1, minutes=19.0):
    """ci_real_app.py with its tests played: ``plays`` = {key or first line id: (seconds or None = never ends, what it
    prints, the PC check's rows)}. The clock is played too. -> (exit code, what it printed, what it handed over)"""
    import ci_real_app as R
    now = [60.0]
    monkeypatch.setattr(ci_rest.Clock.__init__, "__defaults__", (os.environ, lambda: now[0]))
    asked = []

    def run(cmd, env, log, limit, ask=None):
        ids = env.get("FRESING_PCCHECK_ONLY", "").split(",")
        secs, text, rows = plays[ids[0] if ids != [""] else os.path.basename(env["UITEST_OUT"])]
        if ask:
            asked.append(ask)
        if rows is not None:
            os.makedirs(env["FRESING_PCCHECK_DIR"], exist_ok=True)
            with open(os.path.join(env["FRESING_PCCHECK_DIR"], "last_run.txt"), "w", encoding="utf-8") as fh:
                fh.write("Fresing Render PC check 0.2.0\n" + rows)
        took = limit if secs is None or secs > limit else secs
        now[0] += took
        return None if secs is None or secs > limit else 0, took, text
    monkeypatch.setattr(R, "run", run)
    monkeypatch.setattr(R, "install", lambda *a, **k: None)
    for k in ("GITHUB_OUTPUT", "GITHUB_STEP_SUMMARY", "FR_REACH_PARTS"):
        monkeypatch.delenv(k, raising=False)
    for k, v in {"JOB_T0": "0", "FR_JOB_MIN": str(minutes), "FR_LEFT_TO": str(tmp_path / "left"), "FR_PIECE": "r1",
                 "FR_ROUND": str(round_)}.items():
        monkeypatch.setenv(k, v)
    capsys.readouterr()
    code = R.main(["--blender", "/bin/true", "--wheels", str(tmp_path), "--out", str(tmp_path / "out"), "--only", only,
                   "--pcc", json.dumps(list(pcc)), "--timeout-min", "10"])
    f = tmp_path / "left" / ci_rest.LEFT
    return code, capsys.readouterr().out, json.loads(f.read_text())["items"] if f.exists() else None


OK_ = lambda key: (60.0, "RESULT 999/999\n", None)  # noqa: E731


def test_a_real_app_piece_hands_over_the_test_it_was_in_and_those_not_begun(monkeypatch, tmp_path, capsys):
    plays = {"start": OK_("start"), "ui1": (None, "[UITEST] ok 1\n", None), "panel": OK_("panel")}
    code, log, left = a_real_piece(monkeypatch, tmp_path, capsys, plays, "start,ui1,panel", minutes=12.0)
    assert code == 0 and left == [{"key": "ui1", "secs": 360.0}, {"key": "panel", "secs": 0.0}], log
    assert mt.failing_names(log) == set() and '"start"' in log and '"ui1": ' not in log.split("REALAPP_SECS")[1]


def test_a_real_app_test_that_had_failed_is_red_at_once(monkeypatch, tmp_path, capsys):
    plays = {"ui1": (None, "[UITEST] FAIL the button is gone\n", None)}
    code, log, left = a_real_piece(monkeypatch, tmp_path, capsys, plays, "ui1")
    assert code == 1 and left is None and any(x.startswith("realapp:") for x in mt.failing_names(log))


@pytest.mark.parametrize("key, minutes, fault", [("start", 19.0, True), ("start", 12.0, False)])
def test_a_real_app_test_without_an_end_in_the_new_piece(monkeypatch, tmp_path, capsys, key, minutes, fault):
    code, log, left = a_real_piece(monkeypatch, tmp_path, capsys, {key: (None, "", None)}, key, round_=2, minutes=minutes)
    assert code == 1 and left is None
    assert bool(mt.failing_names(log)) == fault and ci_rest.out_of_time(log) == ([] if fault else [key])


ROWS = "[ OK ] a.one 100.0 s\n[ OK ] a.two 90.0 s\n[SKIP] a.three {secs} s | cancelled by you\n"
PIECE = {"pcc": "full", "ids": ["a.one", "a.two", "a.three", "a.four"], "with": []}


def test_a_pc_check_piece_keeps_the_lines_it_did(monkeypatch, tmp_path, capsys):
    plays = {"a.one": (500.0, "RESULT 3/3\n", ROWS.format(secs="30.0"))}
    code, log, left = a_real_piece(monkeypatch, tmp_path, capsys, plays, pcc=[PIECE])
    assert code == 0 and left == [{"pcc": "full", "ids": ["a.three", "a.four"]}], log
    assert "2 of 4 lines done" in log and '"a.two": 90.0' in log and mt.failing_names(log) == set()


def test_a_pc_check_line_that_failed_before_is_red(monkeypatch, tmp_path, capsys):
    rows = ROWS.format(secs="30.0").replace("[ OK ] a.two 90.0 s", "[FAIL] a.two 90.0 s | the number is wrong")
    plays = {"a.one": (500.0, "FAIL a.two: the number is wrong\nRESULT 2/3\n", rows)}
    code, log, left = a_real_piece(monkeypatch, tmp_path, capsys, plays, pcc=[PIECE])
    assert code == 1 and left[0]["ids"] == ["a.three", "a.four"] and "realapp:PC check" in " ".join(mt.failing_names(log))


def test_a_pc_check_that_does_not_stop_is_ended_and_handed_over_whole(monkeypatch, tmp_path, capsys):
    code, log, left = a_real_piece(monkeypatch, tmp_path, capsys, {"a.one": (None, "[1/4] One …\n", None)}, pcc=[PIECE])
    assert code == 0 and left == [{"pcc": "full", "ids": PIECE["ids"]}]


def test_a_pc_check_line_that_hangs_is_named_in_the_new_piece(monkeypatch, tmp_path, capsys):
    plays = {"a.one": (500.0, "RESULT 3/3\n", ROWS.format(secs="500.0"))}
    code, log, left = a_real_piece(monkeypatch, tmp_path, capsys, plays, pcc=[PIECE], round_=2)
    assert code == 1 and left is None and "a.three: did not end in 8 min" in log and mt.failing_names(log)


def test_the_pc_check_is_asked_to_stop_before_it_is_ended(tmp_path):
    import ci_real_app as R
    flag = str(tmp_path / "cancel.flag")
    wait = "import os, time\nwhile not os.path.exists(%r): time.sleep(0.05)\nprint('stopped by itself')" % flag
    code, secs, text = R.run([sys.executable, "-c", wait], dict(os.environ), str(tmp_path / "log"), 30,
                             (0.5, lambda: open(flag, "w").close()))
    assert code == 0 and "stopped by itself" in text and secs < 20


# ------------------------------------------------------------------- the recorded times: the machine taken out (goal 2)

def test_a_slow_machine_does_not_make_a_file_long():
    import ci_status as S
    log = ("ok  tests/test_a.py 150.0 s, 120.0 s of processor\nok  tests/test_b.py 33.0 s, 30.0 s of processor\n"
           "RED tests/test_c.py 9.0 s, 6.0 s of processor\nPYTEST_FILE_SECS {\"tests/test_a.py\": 140.0}\n")
    wall, cpu = S.file_rows(log)
    assert wall == {"tests/test_a.py": 150.0, "tests/test_b.py": 33.0, "tests/test_c.py": 9.0} and cpu["tests/test_a.py"] == 120.0
    assert S.file_rows('PYTEST_FILE_SECS {"tests/test_a.py": 140.0}\n') == ({"tests/test_a.py": 140.0}, {})
    known = {"tests/test_a.py": 80.0, "tests/test_b.py": 20.0, "tests/test_c.py": 2.0}
    assert S.machine_speed(cpu, known) == 1.5
    # a file that really became twice as long moves nothing while the others say how fast the machine is
    assert S.machine_speed({"a": 200.0, "b": 100.0, "c": 50.0}, {"a": 100.0, "b": 100.0, "c": 50.0}) == 1.0
    assert S.machine_speed({"a": 200.0}, {"a": 10.0}) == 1.0 and S.machine_speed({}, {}) == 1.0      # too little to compare


def test_a_new_file_without_a_time_is_named(tmp_path, monkeypatch):
    import ci_groups as G
    import ci_layout as L
    import ci_precheck as P
    (tmp_path / "tests").mkdir()
    for n, text in (("a", ""), ("b", "SECS = 197\n"), ("c", "")):
        (tmp_path / "tests" / f"test_{n}.py").write_text(text)
    times = tmp_path / "times.json"
    times.write_text('{"pytest_files": {"tests/test_a.py": 12.0}}')
    got = G.load_times(str(times), str(tmp_path))
    assert got["pytest_files"] == {"tests/test_a.py": 12.0, "tests/test_b.py": 197.0}
    assert G.without_time(got, str(tmp_path)) == ["tests/test_c.py"]
    monkeypatch.setattr(G, "load_times", lambda root="": got)
    monkeypatch.setattr(L, "load", lambda: {"real_app": __import__("collections").defaultdict(float, {
        k: 1.0 for k in __import__("ci_real_app").TESTS})})
    ask = lambda ref, msg, new, mode="full": P.untimed("push", ref, "x", mode, msg, new, str(tmp_path))  # noqa: E731
    faults, words = ask("refs/heads/task/1", "done [full run]", ["tests/test_c.py"])
    assert "no time known for tests/test_c.py" in faults[0] and "--time tests/test_c.py" in faults[0] and not words
    for ref, msg, new in (("refs/heads/task/1", "done [full run]", []), ("refs/heads/task/1", "more", ["tests/test_c.py"]),
                          ("refs/heads/train/0.2.9", "Train [full run]", ["tests/test_c.py"]), ("refs/heads/main", "x", [])):
        faults, words = ask(ref, msg, new)
        assert not faults and "tests/test_c.py" in words[0], (ref, msg)
    assert ask("refs/heads/task/1", "done [full run]", ["tests/test_c.py"], "lane") == ([], [])


def test_a_file_states_its_time(tmp_path):
    import ci_groups as G
    import ci_real_app as A
    import ci_status as S
    f = tmp_path / "test_x.py"
    f.write_text('"""Words.\n\nMore."""\n\nfrom __future__ import annotations\n\nimport os\n')
    S.state_time(str(f), 41.2)
    S.state_time(str(f), 50.0)
    text = f.read_text()
    assert G.SECS_MARK.search(text)[1] == "50" and text.count("SECS") == 1 and text.index("annotations") < text.index("SECS") < text.index("import os")
    compile(text, "x", "exec")
    (tmp_path / "test_y.py").write_text("import os\n")
    S.state_time(str(tmp_path / "test_y.py"), 3)
    assert (tmp_path / "test_y.py").read_text().startswith("SECS = 3 ")
    r = tmp_path / "ui_test_z.py"
    r.write_text('META = {\n    "key": "z",\n    "checks": 3, "run": "app", "about": "Real app: z",\n}\n')
    S.state_time(str(r), 70.5)
    S.state_time(str(r), 80)
    meta = A.read_meta(str(r))
    assert meta["secs"] == 80 and meta["key"] == "z" and not A.meta_problems("ui_test_z.py", meta)
    assert A.stated_secs(["z", "pccheck"], {"z": ("", "ui_test_z.py", ""), "pccheck": ("", "", "")}, str(tmp_path)) == {"z": 80.0}


def test_a_waiting_file_needs_no_machine_of_its_own():
    import ci_timed as T
    kinds = lambda text: [k for _f, _l, k, _w in T.limits("import time, steady\n" + text)]  # noqa: E731
    assert kinds("def test_a():\n    t = time.time()\n    while time.time() - t < 300:\n        go()\n    assert done()\n") == []
    assert kinds("def test_a():\n    t = time.perf_counter()\n    go()\n    took = time.perf_counter() - t\n    assert took < 2\n") == ["clock"]
    assert kinds("def test_a():\n    m = steady.start(time.thread_time)\n    go()\n    assert steady.since(m) < 2\n") == ["steady"]
    assert kinds("def test_a():\n    assert steady.steps(go)[0] < 9\n") == ["count"]
    helper = "def ms(f):\n    t = time.process_time()\n    f()\n    return time.process_time() - t\n"
    assert kinds(helper + "def test_a():\n    got = {'a': ms(go)}\n    for k, v in got.items():\n        assert v < 5, k\n") == ["cpu"]
    assert kinds("def test_a():\n    all_ = []\n    for _ in range(3):\n        t = time.monotonic()\n        go()\n"
                 "        all_.append(time.monotonic() - t)\n    assert min(all_) <= 5\n") == ["clock"]


def test_steps_count_the_same_work_every_time():
    """Twice the work is twice the count: a limit at 1.5 x today's turns red for it, on every machine."""
    import steady
    from fresing_render.core import words
    one = lambda n: steady.steps(lambda: [words.plural(k, "part") for k in range(n)])[0]  # noqa: E731
    a = one(100)
    assert a == one(100) >= 100 and one(200) == pytest.approx(2 * a, rel=0.02)


def test_no_one_line_value_in_the_workflow_holds_a_colon_and_a_space():
    """GitHub refuses the whole file for one (``run: awk -F': ' ...``, seen before the first push of task 1022)."""
    import re
    text = open(os.path.join(ROOT, ".github", "workflows", "tests.yml"), encoding="utf-8").read()
    bad = [ln.strip() for ln in text.splitlines() if (m := re.match(r"\s*(?:- )?(?:run|name|if|needs): (?![|>\"'\[{&])(.*)", ln))
           and re.search(r":\s", re.sub(r"\s#.*", "", m[1]))]
    assert not bad
