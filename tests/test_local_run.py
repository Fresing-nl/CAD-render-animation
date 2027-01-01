"""Task 0770: tools/local_run.py (GitHub's pieces on one Linux machine, measured) and tools/local_sizing.py (what a
test machine needs). Plain Python: no Blender, no git worktree – the plan, the commands, the measuring, a run and its
resume with stand-in pieces, and the sizing model."""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import textwrap
import threading

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ci_layout  # noqa: E402
import local_run as LR  # noqa: E402
import local_sizing as LS  # noqa: E402

pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="reads /proc (Linux, WSL2)")


@pytest.fixture(scope="module")
def plan():
    return ci_layout.plan()


def test_the_pieces_are_githubs_own(plan):
    """Every Linux job of the full plan is one piece, with the same files / tests and the same name as on GitHub."""
    ps = LR.pieces_of(plan)
    linux = [j["name"] for j in plan["jobs"] if j["kind"] != "win"]
    assert sorted(x["github"] for x in ps) == sorted(linux)
    assert len({x["id"] for x in ps}) == len(ps)
    files = " ".join(x["spec"]["files"] for x in ps if x["kind"] in ("pytest", "demo")).split()
    assert sorted(set(files)) == sorted({f for g in plan["pytest"] + plan["demo"] for f in g["files"].split()})
    assert [x["planned"] for x in ps] == sorted((x["planned"] for x in ps), reverse=True)     # longest first
    assert len(LR.windows_of(plan)) == len(plan["windows"])
    assert LR.plan_hash(ps) == LR.plan_hash(LR.pieces_of(plan))


def test_pick_sample_and_only(plan):
    ps = LR.pieces_of(plan)
    sample = LR.pick(ps, sample=True)
    kinds = {LR.what_kind(x) for x in sample}
    assert {"pytest-plain", "pytest-selftest", "real", "r-pccheck", "r-tour"} <= kinds | {"real"}
    assert 4 <= len(sample) <= 8 and len({x["id"] for x in sample}) == len(sample)
    assert [x["id"] for x in LR.pick(ps, "1,r2")] == [x["id"] for x in ps if x["id"] in ("1", "r2")]
    assert all(x["kind"] == "real" for x in LR.pick(ps, "real")) and LR.pick(ps, "real")
    assert LR.pick(ps, "no-such-piece") == []


def test_the_commands_are_the_workflows(plan, tmp_path):
    """The pytest flags of tests.yml (several files at a time only where the plan says so, ci_shard, the junit file), the demo made first,
    the real-app pieces through ci_real_app.py with their --only / --pcc."""
    wf = open(os.path.join(ROOT, ".github", "workflows", "tests.yml"), encoding="utf-8").read()
    for flag in ("-p ci_shard", "--durations-min=20", '-n "$WORKERS"'):
        assert flag in wf
    assert "tools/test_reach.py each" in wf          # task 1022: GitHub starts each file by itself, the owner's PC keeps xdist
    opts = type("O", (), {"workers": 4, "real_timeout_min": 10, "gpu": False})()
    ps = LR.pieces_of(plan)
    xd = next(x for x in ps if x["kind"] == "pytest" and x["spec"]["workers"] == 4)
    duo = next(x for x in ps if x["kind"] == "pytest" and x["spec"]["workers"] == 2)       # task 1004: long files
    plain = next(x for x in ps if x["kind"] == "pytest" and not x["spec"]["xdist"])
    st = next(x for x in ps if x["kind"] == "pytest" and x["spec"]["selftest"])
    steps = LR.steps_of(xd, str(tmp_path), opts)
    cmd = " ".join(steps[0][1])
    assert "-n 4 --dist loadfile --no-loadscope-reorder" in cmd and "-p ci_shard" in cmd and "--junitxml=" in cmd
    assert "-n 2 --dist loadfile" in " ".join(LR.steps_of(duo, str(tmp_path), opts)[0][1])
    assert steps[0][2]["PYTHONPATH"] == "tools" and steps[0][2]["FR_SHARDS"] == xd["spec"]["shards"]
    assert steps[1][0] == "verdict" and str(xd["spec"]["skips"]) in steps[1][1]
    assert "-n" not in LR.steps_of(plain, str(tmp_path), opts)[0][1]
    assert [s[0] for s in LR.steps_of(st, str(tmp_path), opts)][-2:] == ["self-test", "self-test verdict"]
    demo = next((x for x in ps if x["kind"] == "demo"), None)
    if demo:
        d = LR.steps_of(demo, str(tmp_path), opts)
        assert d[0][1][1] == "tests/demo_made.py" and d[1][2]["FRESING_DEMO_MADE"] == d[0][1][2]
    real = next(x for x in ps if x["kind"] == "real" and x["spec"]["pcc"])
    r = LR.steps_of(real, str(tmp_path), opts)[0][1]
    assert r[1] == "tools/ci_real_app.py" and r[r.index("--pcc") + 1] == real["spec"]["pcc"]
    assert r[r.index("--timeout-min") + 1] == "10"


def test_a_piece_starts_like_a_fresh_runner(tmp_path, monkeypatch):
    for k, v in (("DISPLAY", ":7"), ("WAYLAND_DISPLAY", "wayland-0"), ("XDG_RUNTIME_DIR", "/mnt/wslg/runtime-dir")):
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("SOME_SECRET_OF_MINE", "x")
    off = type("O", (), {"gpu": False})()
    env = LR.piece_env(str(tmp_path / "p"), off)
    assert env["HOME"] == str(tmp_path / "p" / "home") and os.path.isdir(env["HOME"])
    assert env["TMPDIR"] == str(tmp_path / "p" / "tmp") and os.path.isdir(env["TMPDIR"])
    assert env["FRESING_SELFTEST_NO_GPU"] == "1" and "DISPLAY" not in env and "SOME_SECRET_OF_MINE" not in env
    assert env["PATH"].startswith(os.path.join(LR.VENV, "bin"))
    monkeypatch.delenv("SSL_CERT_FILE", raising=False)
    monkeypatch.setattr(LR, "CERTIFICATES", __file__)     # Blender's own Python finds no certificates by itself
    assert LR.piece_env(str(tmp_path / "c"), off)["SSL_CERT_FILE"] == __file__
    assert env["CUDA_VISIBLE_DEVICES"] == "-1"            # a card in the PC is hidden, as on GitHub
    on = LR.piece_env(str(tmp_path / "q"), type("O", (), {"gpu": True})())
    assert "FRESING_SELFTEST_NO_GPU" not in on and "CUDA_VISIBLE_DEVICES" not in on
    # never the PC's own screen: in WSL2 Blender opened on the Windows desktop beside its Xvfb and stopped
    assert not {"DISPLAY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR"} & (set(on) | set(env))


def test_a_render_on_the_card_is_seen_in_the_log():
    assert LR.CARD_USED.search("renders on GPU (CUDA): NVIDIA GeForce RTX 3090; driver 621.47")
    assert not LR.CARD_USED.search("renders on CPU; window drawn by llvmpipe") and not LR.CARD_USED.search("GPU lines")


@pytest.mark.skipif(not shutil.which("Xvfb"), reason="no Xvfb on this machine")
def test_screens_start_side_by_side(monkeypatch):
    """Several pieces start their own Xvfb in the same moment: each gets a number of its own – also where the socket
    file cannot be made (WSL2's /tmp/.X11-unix is read-only), read from the nameless socket."""
    import ci_update_test as U
    real = os.path.exists
    monkeypatch.setattr(U.os.path, "exists", lambda p: False if str(p).startswith("/tmp/.X11-unix/") else real(p))
    got, errors = [], []

    def one():
        try:
            got.append(U.start_xvfb("640x480x24"))
        except Exception as e:  # noqa: BLE001
            errors.append(e)
    ts = [threading.Thread(target=one) for _ in range(4)]
    try:
        [t.start() for t in ts]
        [t.join() for t in ts]
        assert not errors and len({d for _p, d in got}) == 4
        assert all(p.poll() is None and U.display_there(int(d[1:])) for p, d in got)
    finally:
        for p, _d in got:
            p.terminate()
            p.wait()


def test_results_are_read(tmp_path):
    xml = tmp_path / "p.xml"
    xml.write_text(textwrap.dedent("""\
        <testsuites><testsuite>
          <testcase classname="tests.test_a" name="one"/>
          <testcase classname="tests.test_a" name="two"><failure message="no"/></testcase>
          <testcase classname="tests.test_b" name="three"><skipped message="EEVEE cannot start here (no GL context)"/>
          </testcase></testsuite></testsuites>"""), encoding="utf-8")
    j = LR.junit_counts(str(xml))
    assert (j["tests"], j["failed"], j["skipped"]) == (3, 1, 1) and "no GL context" in j["skips"][0]
    assert LR.junit_counts(str(tmp_path / "none.xml")) == {}
    rows = LR.real_rows("x\n== PC check – piece 3: 16 lines: PASS - 16/16 (212 s)\n== Tour: FAIL - 3/4 (90 s)\n")
    assert [(r["ok"], r["secs"]) for r in rows] == [(True, 212), (False, 90)]
    (tmp_path / "r").mkdir()
    (tmp_path / "r" / "last_run.txt").write_text("render.gpu  skipped: no graphics card\nscene.x  OK\n", encoding="utf-8")
    assert LR.gpu_skips_in(str(tmp_path)) == ["render.gpu  skipped: no graphics card"]


def test_the_sampler_counts_the_whole_process_tree(tmp_path):
    """A piece's child and grandchild: their processor time, memory and disk written are its own."""
    code = textwrap.dedent(f"""\
        import subprocess, sys
        child = subprocess.Popen([sys.executable, "-c", '''
        import os
        b = bytearray(160 * 2**20)
        for i in range(0, len(b), 4096): b[i] = 1
        n = 0
        for i in range(3_000_000): n += i * i
        with open({str(tmp_path / 'f.bin')!r}, "wb") as fh:
            fh.write(os.urandom(8 * 2**20)); fh.flush(); os.fsync(fh.fileno())
        import time                       # task 1022: until the sampler has looked once more (a short life ended between
        end = time.time() + 30            # two looks: "4 MB written", 10 branches red for it)
        while not os.path.exists({str(tmp_path / 'seen')!r}) and time.time() < end: time.sleep(0.02)
        '''])
        n = 0
        for i in range(2_000_000): n += i
        child.wait()
        """)
    s = LR.Sampler(str(tmp_path), gpu=False)
    proc = subprocess.Popen([sys.executable, "-c", code])
    s.add("p#step", proc.pid)
    done = threading.Event()

    def look():
        whole = 0
        while not done.wait(0.05):
            f = tmp_path / "f.bin"
            whole += f.exists() and f.stat().st_size == 8 * 2**20
            s.sample_once()
            if whole >= 3:
                (tmp_path / "seen").touch()
    t = threading.Thread(target=look)
    t.start()
    proc.wait()
    done.set()
    t.join()
    m = s.done("p#step")
    assert m["processes"] >= 2, m
    assert m["peak_rss_mb"] >= 150 and m["max_process_mb"] >= 150, m
    assert m["cpu_s"] > 0.1, m
    assert m["written_mb"] >= 7 or m["written_mb"] == 0, m      # 0: a file system that keeps no write count
    assert s.peak["mem_used"] > 0 and 0 <= s.machine_cpu() <= 1


def test_the_setup_installs_web_setups_packages(monkeypatch):
    sh = open(os.path.join(ROOT, "tools", "web_setup.sh"), encoding="utf-8").read()
    for p in ("xvfb", "imagemagick", "libgl1"):
        assert p in sh and p in LR.apt_packages()
    assert "xdotool" in LR.apt_packages()
    monkeypatch.setattr(LR.shutil, "which", lambda n: None)
    assert "nodejs" in LR.apt_packages()
    monkeypatch.setattr(LR.shutil, "which", lambda n: "/opt/node22/bin/" + n)
    assert "nodejs" not in LR.apt_packages()                    # any Node.js will do: Ubuntu's own is not put beside it
    for fn in ("do_blender", "do_venv", "do_wheels"):           # the parts --setup calls by name
        assert f"{fn}()" in sh
    assert 'if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then main; fi' in sh     # sourcing it runs nothing


def test_the_setup_asks_xdotool_on_a_screen(monkeypatch):
    """0876a: even "xdotool version" wants a screen; without one --setup said "NOT ready" on every machine without a monitor."""
    asked = []
    real = LR.subprocess.run

    def run(cmd, *a, **k):
        if "xdotool" in cmd and "version" in cmd:
            asked.append(cmd)
        return real([sys.executable, "-c", ""], capture_output=True, text=True)
    monkeypatch.setattr(LR.subprocess, "run", run)
    monkeypatch.setattr(LR.shutil, "which", lambda n: "/usr/bin/" + n)
    monkeypatch.setattr(LR, "yardstick", lambda py: 1.0)
    LR.setup()
    assert asked == [["xvfb-run", "-a", "xdotool", "version"]], asked


def _fake_plan():
    def g(n, m, xd=True, st=False):
        return {"name": str(n), "label": str(n), "files": f"tests/test_{n}.py", "shards": "", "xdist": xd,
                "selftest": st, "skips": 1, "minutes": m}
    return {"target": 5.0, "pytest": [g(1, 4.0), g(2, 3.0, xd=False), g(3, 2.0, st=True)], "demo": [],
            "realapp": [{"name": "r1", "tests": "ui1", "pcc": "", "what": "ui1", "checks": 3, "minutes": 3.5},
                        {"name": "r2", "tests": "", "what": "tour (4 lines)", "checks": 5, "minutes": 2.5,
                         "pcc": json.dumps([{"pcc": "tour", "ids": ["a"], "with": ["tour.build"], "sets": ["s"]}])}],
            "windows": [{"name": "u", "what": "the in-app update", "minutes": 1.6}],
            "jobs": []}


def test_a_run_and_its_resume(tmp_path, monkeypatch):
    """Stand-in pieces (a short Python each) through the whole run: the result file after every piece, a stop, and
    --resume running only what did not finish."""
    p = _fake_plan()
    monkeypatch.setattr(ci_layout, "plan", lambda *a, **k: p)
    monkeypatch.setattr(ci_layout, "summary", lambda _p: {"jobs": 5})
    monkeypatch.setattr(LR, "slot_ready", lambda path, commit: (os.makedirs(path, exist_ok=True), path)[1])
    monkeypatch.setattr(LR, "yardstick", lambda py: 1.0)
    venv = tmp_path / "venv"
    (venv / "bin").mkdir(parents=True)
    os.symlink(sys.executable, venv / "bin" / "python")
    monkeypatch.setattr(LR, "VENV", str(venv))                 # GitHub's pytest pieces have no Blender of their own
    monkeypatch.setattr(LR, "BLENDER", sys.executable)
    monkeypatch.setattr(LR, "WHEELS", str(tmp_path))
    ran = []

    def steps(x, piece_dir, opts):
        ran.append(x["id"])
        return [("work", [sys.executable, "-c", "print('== Tour: PASS - 1/1 (2 s)')"], {})]
    monkeypatch.setattr(LR, "steps_of", steps)
    out = tmp_path / "out"
    assert LR.main(["--out-root", str(out), "--max-parallel", "2"]) == 0
    (path,) = list(out.glob("*/result.json"))
    d = json.loads(path.read_text(encoding="utf-8"))
    assert d["finished"] and sorted(ran) == ["1", "2", "3", "r1", "r2"]
    assert {r["status"] for r in d["pieces"].values()} == {"passed"}
    r = d["pieces"]["1"]
    for k in ("wall_s", "cpu_s", "peak_pss_mb", "written_mb", "kept_mb", "cores_busy", "steps"):
        assert k in r
    assert d["plan"]["windows"][0]["id"] == "wu" and d["machine"]["cpu"]["threads"] >= 1
    # a stop after two pieces: --resume runs the other three, and only those
    d["finished"] = False
    for i in ("3", "r1", "r2"):
        del d["pieces"][i]
    path.write_text(json.dumps(d), encoding="utf-8")
    ran.clear()
    assert LR.main(["--out-root", str(out), "--resume"]) == 0
    assert sorted(ran) == ["3", "r1", "r2"]
    assert json.loads(path.read_text(encoding="utf-8"))["finished"]
    assert len(json.loads(path.read_text(encoding="utf-8"))["sessions"]) == 2
    # the sizing reads it
    ps, rates = LS.pieces(LS.load(str(path)))
    assert len(ps) == 5 and all(x["measured"] for x in ps)


def _result(tmp_path, measured: dict, threads=4, cores=4, mem=16, sessions=None):
    pieces = [
        {"id": "1", "kind": "pytest", "planned": 5.0, "spec": {"files": "a", "shards": "", "xdist": True,
                                                                "selftest": False, "skips": 1}},
        {"id": "2", "kind": "pytest", "planned": 4.0, "spec": {"files": "b", "shards": "", "xdist": True,
                                                                "selftest": False, "skips": 1}},
        {"id": "3", "kind": "pytest", "planned": 5.0, "spec": {"files": "c", "shards": "", "xdist": False,
                                                                "selftest": False, "skips": 1}},
        {"id": "r1", "kind": "real", "planned": 5.0, "spec": {"tests": "ui1", "pcc": "", "what": "", "checks": 1}},
        {"id": "r2", "kind": "real", "planned": 4.0, "spec": {"tests": "ui2", "pcc": "", "what": "", "checks": 1}},
    ]
    d = {"format": 1, "commit": "x", "finished": True, "options": {"max_parallel": 1},
         "machine": {"cpu": {"model": "test", "cores": cores, "threads": threads}, "memory_gb": mem, "gpus": [],
                     "yardstick": 1.0},
         "plan": {"pieces": pieces, "picked": [x["id"] for x in pieces], "windows": []},
         "pieces": measured, "sessions": sessions or []}
    p = tmp_path / "result.json"
    p.write_text(json.dumps(d), encoding="utf-8")
    return LS.load(str(p))


def _m(wall, cpu, mem_mb, kept=100, written=500):
    return {"status": "passed", "wall_s": wall, "cpu_s": cpu, "peak_pss_mb": mem_mb, "kept_mb": kept,
            "written_mb": written}


def test_sizing_fills_the_pieces_that_did_not_run(tmp_path):
    d = _result(tmp_path, {"1": _m(300, 900, 4000), "r1": _m(300, 300, 3000)})
    ps, rates = LS.pieces(d)
    by = {x["id"]: x for x in ps}
    assert by["1"]["measured"] and not by["2"]["measured"]
    assert by["2"]["cpu_s"] == pytest.approx(900 / 5 * 4)                   # the kind's seconds per planned minute
    assert by["3"]["cpu_s"] == pytest.approx(900 / 5 * 5)                   # plain pytest: nearest kind (pytest)
    assert by["r2"]["busy"] == pytest.approx(1.0) and by["r2"]["mem_gb"] == pytest.approx(3000 / 1024)


def test_a_piece_that_stopped_at_its_first_check_is_not_a_measure(tmp_path):
    """A piece whose Blender could not open its window ended after a minute (the owner's --gpu run, 22 Dec 2026): filled
    from its kind. One that failed after its whole work (a time limit missed by a little) is a good measure."""
    early, late = dict(_m(60, 60, 900), status="failed"), dict(_m(290, 280, 900), status="failed")
    ok = _m(300, 300, 3000)
    assert not next(x for x in LS.pieces(_result(tmp_path, {"r1": early, "r2": ok}))[0] if x["id"] == "r1")["measured"]
    assert next(x for x in LS.pieces(_result(tmp_path, {"r1": late, "r2": ok}))[0] if x["id"] == "r1")["measured"]


def test_the_model_more_cores_is_never_slower_and_memory_stops_it(tmp_path):
    d = _result(tmp_path, {i: _m(300, 900, 4000) for i in ("1", "2", "3")} | {i: _m(300, 300, 3000) for i in ("r1", "r2")})
    ps, _ = LS.pieces(d)
    t = [LS.simulate(ps, LS.capacity(c, c), 64)["minutes"] for c in (3, 6, 12, 24)]
    assert t == sorted(t, reverse=True) and t[0] > t[-1]
    alone = LS.simulate(ps, 1000, 1000)
    assert alone["minutes"] == pytest.approx(5.0, rel=0.05)               # everything at once: the longest piece
    assert alone["most_at_once"] == 5
    serial = LS.simulate(ps, LS.capacity(3, 3), 64)
    # 3 cores: the pytest pieces (3 cores busy each) one after the other, then the two real-app pieces side by side
    assert serial["minutes"] == pytest.approx((3 * 300 + 300) / 60, rel=0.02)
    assert serial["minutes"] >= (3 * 900 + 2 * 300) / 3 / 60                          # never quicker than work / cores
    small = LS.simulate(ps, 24, 6)                                           # 6 GB less the system's 3 GB
    assert sorted(small["too_big"]) == ["1", "2", "3"]
    tight = LS.simulate(ps, 24, 3 + 8)                                       # room for two 4 GB pieces at a time
    assert tight["peak_mem_gb"] <= 11.01 and tight["minutes"] > alone["minutes"]
    quick = LS.simulate(ps, LS.capacity(3, 3), 64, speed=2.0)
    assert quick["minutes"] == pytest.approx(serial["minutes"] / 2, rel=0.05)
    assert LS.capacity(12, 24) == pytest.approx(12 + 12 * LS.SMT_GAIN)


def test_calibration_compares_the_session_with_the_model(tmp_path):
    measured = {"1": _m(300, 900, 4000), "r1": _m(300, 300, 3000)}
    d = _result(tmp_path, measured, sessions=[{"wall_s": 600 * 1.2, "pieces": 2}])
    ps, _ = LS.pieces(d)
    assert LS.calibration(d, ps) == pytest.approx(1.2, rel=0.05)      # one at a time: 600 s modelled, 720 s measured
    rep = LS.report(d, threads=(8,), memory=(32,), out=open(os.devnull, "w"))
    assert rep["calibration"] == pytest.approx(1.2, rel=0.05) and 0 < rep["measured_share"] < 1
    assert rep["rows"][32][8]["minutes"] > 0


def test_the_gpu_comparison():
    out = io.StringIO()
    ok = {"kind": "real", "status": "passed"}
    a = {"machine": {"gpus": [{"name": "a card"}]}, "options": {"card_hidden": True}, "pieces": {
        "r1": dict(ok, wall_s=600, skips=["tests.test_fade::t – EEVEE cannot start", "tests.test_web::t – no node"],
                   gpu_skips=["render.gpu  skipped: no graphics card"]), "r2": dict(ok, wall_s=600)}}
    b = {"pieces": {"r1": dict(ok, wall_s=300, skips=[], gpu_mem_mb=2100, gpu_util_pct=40),
                    "r2": {"kind": "real", "status": "failed", "wall_s": 50}}}
    r = LS.gpu_compare(a, b, out=out)
    assert r["fair"] and "NOT A COMPARISON" not in out.getvalue()
    assert r["cpu_min"] == 10 and r["gpu_min"] == 5                       # r2 stopped early with the card: not counted
    assert r["more_checks"] == ["render.gpu  skipped: no graphics card", "tests.test_fade::t"]     # not the Node.js one
    # the owner's first run (21 Dec 2026): the card was not hidden, so both runs rendered on it
    del a["options"]["card_hidden"]
    assert not LS.gpu_compare(a, b, out=out)["fair"] and "NOT A COMPARISON" in out.getvalue()


def test_gpu_list_names_the_eevee_skips():
    rows = LR.gpu_list()
    files = {f for f, _n, _t in rows}
    assert "tests/test_fade.py" in files and "fresing_render/selftest.py" in files
