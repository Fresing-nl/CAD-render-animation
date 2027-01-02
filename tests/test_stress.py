"""PC check "Stress" (task 0315): the made-up 10,000-part model's maker (small version: seconds), the comparison
with the previous Stress run, the table, the lines and where the mode can be started.

The whole Stress run (about an hour on a 4-core machine) never runs here: by hand on GitHub (.github/workflows/
stress.yml, tools/ci_stress.py) and on the owner's PC.
"""

import json
import os
import shutil
import subprocess
import sys
import time

import pytest

from fresing_render.pccheck import core
from fresing_render.pccheck.core import FAILED, OK, SKIPPED, Result, Run

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCENE = os.path.join(ROOT, "fresing_render", "pccheck", "stress_scene.py")
sys.path.insert(0, os.path.join(ROOT, "tools"))


def _run(results, mode="stress"):
    r = Run("0.2.300", mode, "2026-11-24 10:00", pc={"cpu": "Test", "cores": 4})
    r.results = results
    r.finished = True
    return r


def _res(id, status=OK, seconds=1.0, **kw):
    return Result(id, id.replace(".", " "), "0.2.233", status=status, seconds=seconds, **kw)


def _history(*runs):
    h = {"format": 1, "runs": []}
    for r in runs:
        h = core.add_to_history(h, core.run_record(r))
    return h


# ---------------------------------------------------------------------------
# the maker (small version)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def small_models(tmp_path_factory):
    pytest.importorskip("OCP")
    out = tmp_path_factory.mktemp("stress")
    infos = {}
    for rev in ("A", "B"):
        step = out / f"rev_{rev}.step"
        info = out / f"rev_{rev}.json"
        subprocess.run([sys.executable, SCENE, str(step), "--small", "--revision", rev, "--json", str(info)],
                       check=True, stdout=subprocess.DEVNULL, timeout=300)
        infos[rev] = (step, json.loads(info.read_text(encoding="utf-8")))
    return infos


def test_the_small_model_is_like_a_real_assembly(small_models):
    step, info = small_models["A"]
    assert step.stat().st_size > 1_000_000 and info["mb"] > 1
    assert 1000 <= info["placed"] <= 4000 and 150 <= info["unique"] <= 1000
    assert 0.3 <= info["fastener_share"] <= 0.6                       # about 40 % bolts, nuts and washers
    assert info["levels"] >= 5                                        # 5–7 subassembly levels
    assert info["bspline_faces"] > 50 and info["nurbs_converted"] > 5  # lofts, sweeps, converted castings
    assert info["nameless"] >= 1                                      # a few parts without a useful name
    text = step.read_bytes()
    assert b"ISO 4017 M" in text and b"ISO 4032 M" in text and b"ISO 7089" in text
    assert b"OSS-TOPSIDE-M01" in text and b"PEDESTAL CRANE PC-40:1" in text       # Inventor's occurrence names


def test_the_joint_sheet_names_the_crane_davit_and_doors(small_models):
    step, _info = small_models["A"]
    sheet = json.loads((step.parent / (step.stem + ".joints.json")).read_text(encoding="utf-8"))
    names = [j["name"] for j in sheet["joints"]]
    for end in (": Slew", ": Boom luff", ": Hoist", ": Davit slew", ": Swing"):
        assert any(n.endswith(end) for n in names), end
    by_name = {j["name"]: j for j in sheet["joints"]}
    for j in sheet["joints"]:
        assert j["parts"] and all(p.startswith("OSS-TOPSIDE-M01#1/") for p in j["parts"])
        if j.get("rides_on"):
            assert j["rides_on"] in by_name                           # the boom rides on the slew, the hook on the boom
    hoist = next(j for j in sheet["joints"] if j["name"].endswith(": Hoist"))
    assert hoist["type"] == "slide" and hoist["axis"]["direction"][2] < -0.99   # the hook goes straight down


def test_revision_b_changes_a_few_parts_and_keeps_the_names(small_models):
    _step, a = small_models["A"]
    _step, b = small_models["B"]
    assert a["placed"] == b["placed"] and a["unique"] == b["unique"]
    assert b["changed_placed"] > 0 and b["changed_placed"] < 0.05 * b["placed"]
    assert a["changed_placed"] == 0


def test_the_full_model_is_sized_for_about_ten_thousand_parts():
    """Counted without making a single shape (the full maker takes about a minute: by hand, see the report)."""
    sys.path.insert(0, os.path.dirname(SCENE))
    try:
        import stress_scene as S
    finally:
        sys.path.remove(os.path.dirname(SCENE))
    full, small = S.FULL, S.SMALL
    assert full["bays_x"] * full["bay_x"] == 36000 and full["decks"] == 3
    assert set(full) == set(small)


# ---------------------------------------------------------------------------
# compared with the previous Stress run, the table
# ---------------------------------------------------------------------------

def test_stress_compares_with_the_previous_run_and_flags_15_percent():
    h = _history(_run([_res("s.a", seconds=10)]), _run([_res("s.a", seconds=10)]), _run([_res("s.a", seconds=20)]),
                 _run([_res("s.a", seconds=10)], mode="heavy"), _run([_res("s.a", seconds=10)], mode="heavy"),
                 _run([_res("s.a", seconds=20)], mode="heavy"))
    assert core.reference_time(h, "stress", "s.a") == 20.0       # the previous Stress run only
    assert core.reference_time(h, "heavy", "s.a") == 10.0        # Heavy: the median of the last three
    run = _run([_res("s.a", seconds=23.5)])
    core.compare(run, h)
    assert "slower" in run.results[0].flags                      # +17.5 %: more than 15 %
    run = _run([_res("s.a", seconds=22.5)])
    core.compare(run, h)
    assert "slower" not in run.results[0].flags                  # +12.5 %
    run = _run([_res("s.a", seconds=23.5)], mode="heavy")
    core.compare(run, _history(_run([_res("s.a", seconds=20)], mode="heavy")))
    assert "slower" not in run.results[0].flags                  # Heavy keeps its 25 %


def test_a_line_over_its_limit_is_slow_and_the_table_says_so():
    h = _history(_run([_res("s.a", seconds=10), _res("s.b", seconds=5), _res("s.c", seconds=2)]))
    run = _run([_res("s.a", seconds=10.5, limit=60, metrics={"peak memory": (1500, "MB"), "import": (9.9, "s")}),
                _res("s.b", seconds=7.0, limit=6),
                _res("s.c", status=FAILED, seconds=1.0, limit=60, reason="it broke, badly"),
                _res("s.d", status=SKIPPED, reason="no graphics card")])
    core.compare(run, h)
    rows = {r["line"]: r for r in core.stress_rows(run)}
    assert rows["s.a"]["mark"] == "pass" and rows["s.a"]["peak memory MB"] == 1500
    assert rows["s.a"]["previous s"] == 10.0 and rows["s.a"]["change"] == "+5 %"
    assert rows["s.b"]["mark"] == "slow" and rows["s.b"]["slower than before"] == "yes"
    assert rows["s.c"]["mark"] == "failed" and rows["s.d"]["mark"] == "skipped"
    csv = core.stress_csv(run).splitlines()
    assert csv[0] == ",".join(core.TABLE_COLUMNS) and len(csv) == 5
    assert '"it broke, badly"' in csv[3]                         # a comma in a cell is quoted
    assert "s.b" in core.stress_text(run) and "slow" in core.stress_text(run)
    assert "over limit" in core.text_block(run)


def test_the_table_has_its_own_column_for_the_memory_with_the_helper_programs():
    """Task 0379: the app's own peak stays in its column (it is compared with earlier runs); the peak of the sum of the
    app and its helper programs has another one and its split goes into the numbers."""
    run = _run([_res("s.a", seconds=3, limit=60, metrics={
        "peak memory": (1500, "MB"), "peak memory with helper programs": (4100, "MB"),
        "  at that moment: the app": (1400, "MB"), "  at that moment: helper programs": (2700, "MB"),
        "helper programs, most at once": (11, ""), "import": (9.9, "s")}),
                _res("s.b", seconds=1, limit=60, metrics={"peak memory": (900, "MB")})])
    rows = {r["line"]: r for r in core.stress_rows(run)}
    assert rows["s.a"]["peak memory MB"] == 1500 and rows["s.a"]["with helpers MB"] == 4100
    assert rows["s.a"]["numbers"] == "import 9.9 s; at the memory peak the helper programs held 2700 MB (11 at most at once)"
    assert rows["s.b"]["with helpers MB"] == "" and rows["s.b"]["numbers"] == ""
    assert "with helpers MB" in core.stress_csv(run).splitlines()[0]
    assert "+helpers" in core.stress_text(run) and "4100" in core.stress_text(run)


# ---------------------------------------------------------------------------
# the lines and where Stress starts
# ---------------------------------------------------------------------------

def _checks():
    from fresing_render.pccheck import checks
    return checks


def test_the_stress_lines_are_registered_complete_and_only_in_stress():
    lines = [ln for ln in _checks().LINES if "stress" in ln.modes]
    ids = [ln.id for ln in lines]
    assert len(ids) >= 15 and ids[0] == "stress.model" and ids[-1] == "stress.update"    # the update changes the model
    for need in ("stress.import_draft", "stress.import_normal", "stress.lists", "stress.select", "stress.hover", "stress.panel", "stress.panel_lists", "stress.hide",
                 "stress.solid",
                 "stress.orbit", "stress.live", "stress.build", "stress.build_again", "stress.sea", "stress.drag", "stress.drag_hidden", "stress.joint_show", "stress.clash", "stress.save", "stress.backup",
                 "stress.undo", "stress.render", "stress.web3d"):
        assert need in ids, need
    for ln in lines:
        assert ln.modes == ("stress",) and ln.limit > 0 and ln.expected > 0, ln.id
        assert ln.what and ln.shows and ln.not_shown, ln.id
    assert {ln.id for ln in core.lines_for(_checks().LINES, "stress", False)} == set(ids)
    for mode in ("quick", "full", "heavy", "tour"):
        assert not set(ids) & {ln.id for ln in core.lines_for(_checks().LINES, mode, False)}, mode
    from fresing_render.pccheck import stress
    assert 5 <= stress.minutes_expected() <= 30
    import ci_stress
    assert ci_stress.stress_line_count() == len(ids)


def test_stress_is_a_mode_with_a_shortcut_text():
    assert "stress" in core.MODES and core.MODE_TITLES["stress"] == "Stress"
    assert core.parse_args(["stress"])["mode"] == "stress"
    assert "10 to 20 minutes" in core.SHORTCUT_TEXT["stress"] and "Cancel" in core.SHORTCUT_TEXT["stress"]
    with open(os.path.join(ROOT, "installer", "Install-FresingRender.ps1"), encoding="ascii") as fh:
        ps = fh.read()
    assert '"PC check (stress).lnk"' in ps and core.SHORTCUT_TEXT["stress"] in ps
    with open(os.path.join(ROOT, ".github", "workflows", "stress.yml"), encoding="utf-8") as fh:
        wf = fh.read()
    assert "workflow_dispatch" in wf and "push" not in wf.split("jobs:")[0].replace("on a push", "")
    assert "tools/ci_stress.py" in wf


def test_the_memory_watch_sees_a_peak_in_between():
    from fresing_render.pccheck import stress
    if not stress.current_memory_mb():
        pytest.skip("no memory reading on this system")
    import mmap
    import time
    size = 200 * 2 ** 20
    with stress.MemoryWatch(every=0.02) as w:
        # 200 MB of fresh pages for a moment, every page touched (resident). Task 0322: not a Python bytes object – its
        # allocator may hand out memory this process already holds after earlier tests, so the peak never showed
        # (failed twice on GitHub once another test file moved the order of this job)
        blob = mmap.mmap(-1, size)
        for i in range(0, size, mmap.PAGESIZE):
            blob[i] = 1
        time.sleep(0.2)
        blob.close()
    assert w.peak >= stress.current_memory_mb() + 100


def test_helper_programs_are_the_pids_below_this_one():
    from fresing_render.pccheck import stress
    pairs = [(1, 0), (10, 1), (11, 10), (12, 10), (13, 12), (20, 1), (21, 20), (30, 30), (31, 32), (32, 31)]
    assert sorted(stress.descendants(pairs, 10)) == [11, 12, 13]
    assert stress.descendants(pairs, 20) == [21]
    assert stress.descendants(pairs, 99) == []
    assert stress.descendants([(5, 5), (6, 5)], 5) == [6]          # a process that is its own parent is no loop
    assert sorted(stress.descendants([(31, 32), (32, 31)], 31)) == [32]   # a cycle (a reused pid) ends


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the family is read from /proc here; Windows: CI")
def test_the_memory_watch_adds_the_helper_programs_below_it():
    """Task 0379: a helper process holding 200 MB shows in the sum, not in the app's own peak; both parts and the
    count are kept. The helper is a plain child (the STEP reader and its meshing helpers are children too)."""
    from fresing_render.pccheck import stress
    code = ("import mmap,time\n"
            "m=mmap.mmap(-1,200*2**20)\n"
            "for i in range(0,len(m),mmap.PAGESIZE): m[i]=1\n"
            "print('up',flush=True)\n"
            "time.sleep(60)\n")
    own0, helpers0, count0 = stress.family_memory_mb()
    assert own0 > 10                                                # (other tests may leave children: count0)
    child = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
    try:
        assert child.stdout.readline().strip() == "up"
        with stress.MemoryWatch(every=0.02) as w:
            time.sleep(0.2)
        own, helpers, count = stress.family_memory_mb()
        assert helpers >= 150 and count >= count0 + 1 and own > 10
        assert w.helpers_seen and w.most_helpers >= 1
        assert w.peak_total >= w.peak + 150 and w.at_peak[1] >= 150
        names = [m[0] for m in w.metrics()]
        assert names[:2] == ["peak memory", "peak memory with helper programs"] and len(names) == 5
        got = {m[0]: m[1] for m in w.metrics()}
        assert abs(got["  at that moment: the app"] + got["  at that moment: helper programs"]
                   - got["peak memory with helper programs"]) <= 1
    finally:
        child.kill()
        child.wait()
    time.sleep(0.1)
    assert stress.family_memory_mb()[1] < 100                      # the child has gone: nothing of it counts


def test_a_line_without_helpers_reports_only_its_own_peak():
    from fresing_render.pccheck import stress
    w = stress.MemoryWatch()
    w.helpers_seen, w.peak, w.peak_total = False, 800.0, 800.0
    assert w.metrics() == [("peak memory", 800, "MB")]


# ---------------------------------------------------------------------------
# stress.orbit: the 3D view turned in a Blender with a window (task 0435, study 0415 V1)
# ---------------------------------------------------------------------------

def test_the_orbit_line_follows_the_solid_line_and_the_solid_line_says_it_times_renders():
    lines = [ln for ln in _checks().LINES if "stress" in ln.modes]
    ids = [ln.id for ln in lines]
    assert ids.index("stress.orbit") == ids.index("stress.solid") + 1
    orbit = lines[ids.index("stress.orbit")]
    assert orbit.requires == ("stress.import_normal",) and orbit.title == "Stress model: turning the 3D view"
    assert "60 times by 3°" in orbit.what and "15 pictures a second" in orbit.shows and "F12" in orbit.not_shown
    solid = lines[ids.index("stress.solid")]
    assert "F12" in solid.title and "renders" in solid.what and "not the 3D view" in solid.what
    src = open(os.path.join(ROOT, "fresing_render", "pccheck", "stress.py"), encoding="utf-8").read()
    assert '"F12 pictures/s (Workbench render)"' in src and 'ctx.metric("turning", fps' not in src


def test_the_orbit_child_is_started_with_a_window_and_quietly():
    from fresing_render.pccheck import stress
    cmd = stress.orbit_command("/x/blender", "/w/p é.blend", "/w/a.json", 60)
    assert cmd[:6] == ["/x/blender", "-p", "0", "0", "1920", "1080"]
    assert "--background" not in cmd and cmd[cmd.index("--app-template") + 1] == "fresing_render"
    assert cmd[cmd.index("--python") + 1].endswith(os.path.join("pccheck", "orbit_child.py"))
    assert os.path.isfile(cmd[cmd.index("--python") + 1])
    assert cmd.index("/w/p é.blend") < cmd.index("--python") and cmd[-3:] == ["--", "/w/a.json", "60"]
    env = stress.orbit_env({"PATH": "p", "PYTHONPATH": "x", "BLENDER_USER_RESOURCES": "u"})
    assert env["FRESING_NO_WELCOME"] == "1" and env["FRESING_NO_USAGE"] == "1"
    assert "PYTHONPATH" not in env and env["BLENDER_USER_RESOURCES"] == "u"    # the same settings folder
    src = open(os.path.join(ROOT, "fresing_render", "pccheck", "orbit_child.py"), encoding="utf-8").read()
    assert '"DRAW"' in src and "DRAW_SWAP\"" not in src.replace("never DRAW_SWAP", "")     # never waits for the screen
    assert "read_color" in src and "POST_PIXEL" in src


def _fake_child(tmp_path, body: str) -> list:
    script = tmp_path / "child.py"
    script.write_text("import json, os, sys, time\nout = sys.argv[1]\n" + body, encoding="utf-8")
    return [sys.executable, str(script)]


def test_the_orbit_child_answers(tmp_path):
    from fresing_render.pccheck import stress
    ans = str(tmp_path / "a é.json")
    cmd = _fake_child(tmp_path, "json.dump({'turning': {'n': 60, 'pictures_per_s': 31.5, 'median_ms': 31.7}}, "
                                "open(out + '.part', 'w'))\nos.replace(out + '.part', out)\ntime.sleep(0.5)\n") + [ans]
    got = stress.run_orbit_child(cmd, ans, str(tmp_path / "log.txt"), timeout=60, env=dict(os.environ))
    assert got["turning"]["pictures_per_s"] == 31.5 and 0 < got["seconds"] < 30


def test_a_hung_orbit_child_is_closed(tmp_path):
    from fresing_render.pccheck import stress
    ans = str(tmp_path / "a.json")
    pid_file = tmp_path / "pid"
    cmd = _fake_child(tmp_path, f"open({str(pid_file)!r}, 'w').write(str(os.getpid()))\n"
                                "print('still drawing', flush=True)\ntime.sleep(120)\n") + [ans]
    t0 = time.time()
    with pytest.raises(RuntimeError, match="no answer in .* and was closed: still drawing"):
        stress.run_orbit_child(cmd, ans, str(tmp_path / "log.txt"), timeout=3, env=dict(os.environ))
    assert time.time() - t0 < 30
    pid = int(pid_file.read_text())
    time.sleep(0.3)
    if sys.platform != "win32":
        with pytest.raises(OSError):
            os.kill(pid, 0)                     # gone


def test_an_orbit_child_that_stops_without_an_answer_says_so(tmp_path):
    from fresing_render.pccheck import stress
    ans = str(tmp_path / "a.json")
    cmd = _fake_child(tmp_path, "print('Error: no window', flush=True)\nsys.exit(3)\n") + [ans]
    with pytest.raises(RuntimeError, match="exit code 3.*Error: no window"):
        stress.run_orbit_child(cmd, ans, str(tmp_path / "log.txt"), timeout=60, env=dict(os.environ))


def test_the_orbit_numbers_and_their_mark():
    from fresing_render.pccheck import stress
    ans = {"turning": {"n": 60, "pictures_per_s": 9.5, "median_ms": 105.3, "slowest10_ms": 140.0},
           "overlays_off": {"n": 20, "pictures_per_s": 10.0}, "still_ms": 90.0, "first_picture_s": 4.2,
           "seconds": 25.0, "objects": 11229, "triangles": 4_140_000, "renderer": "NVIDIA GeForce RTX 3090/PCIe/SSE2",
           "backend": "OPENGL"}
    with_gpu = {n: (v, u) for n, v, u in stress.orbit_metrics(ans, True)}
    without = {n: (v, u) for n, v, u in stress.orbit_metrics(ans, False)}
    assert with_gpu["turning"] == (9.5, "pictures/s") and with_gpu["triangles"] == (4.14, "M")
    assert with_gpu["slow below"] == (stress.ORBIT_SLOW_BELOW, "pictures/s") and "slow below" not in without
    slow = _res("stress.orbit", limit=120, metrics=with_gpu)
    fine = _res("stress.orbit", limit=120, metrics=dict(with_gpu, turning=(31.0, "pictures/s")))
    no_card = _res("stress.orbit", limit=120, metrics=without)
    run = _run([slow, fine, no_card])
    core.compare(run, _history())
    assert [core.mark_of(r) for r in run.results] == ["slow", "pass", "pass"]
    text = core.text_block(run)
    assert "turning 9.50 pictures/s" in text and "renderer NVIDIA GeForce RTX 3090/PCIe/SSE2" in text
    assert "backend OPENGL" in text and "over limit" in text


def test_rate_too_low_only_with_a_floor_of_the_same_unit():
    assert not core.rate_too_low({"turning": (3.0, "pictures/s")})
    assert core.rate_too_low({"turning": (3.0, "pictures/s"), "slow below": (15.0, "pictures/s")})
    assert not core.rate_too_low({"turning": (15.0, "pictures/s"), "slow below": (15.0, "pictures/s")})
    assert not core.rate_too_low({"per picture": (300.0, "ms"), "slow below": (15.0, "pictures/s")})
    assert core.metric_text({"a": (1.5, "s"), "renderer": ("x, y | z", ""), "empty": ("", "")}) == \
        "a 1.50 s, renderer x  y / z"


BLENDER = os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender")


def test_the_orbit_child_turns_a_real_3d_view(tmp_path):
    """The child in the real Blender with a window (xvfb, software drawing): 10 turned pictures, read back.

    GitHub's pytest jobs have no real Blender: there it checks the command the PC check starts instead of being
    skipped (each pytest group allows one skipped test, task 0449 found two in one group)."""
    from fresing_render.pccheck import stress
    if not (sys.platform.startswith("linux") and os.path.isfile(BLENDER) and shutil.which("xvfb-run")):
        cmd = stress.orbit_command("blender", "a.blend", "answer.json", 10)
        assert cmd[0] == "blender" and "a.blend" in cmd and any("orbit_child" in str(c) for c in cmd), cmd
        return
    blend = str(tmp_path / "orbit é.blend")
    subprocess.run([BLENDER, "--background", "--factory-startup", "--python-expr",
                    "import bpy\n[bpy.ops.mesh.primitive_cube_add(location=(i % 10, i // 10, 0), size=0.5) "
                    f"for i in range(60)]\nbpy.ops.wm.save_as_mainfile(filepath={blend!r})"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    ans_path = str(tmp_path / "answer.json")
    cmd = ["xvfb-run", "-a", "-s", "-screen 0 1920x1080x24"] + stress.orbit_command(BLENDER, blend, ans_path, 10)
    ans = stress.run_orbit_child(cmd, ans_path, str(tmp_path / "log.txt"), timeout=170,
                                 env=stress.orbit_env(dict(os.environ, BLENDER_USER_RESOURCES=str(tmp_path / "u"))))
    assert not ans.get("error"), ans
    assert ans["turning"]["n"] == 10 and ans["turning"]["pictures_per_s"] > 0 and ans["overlays_off"]["n"] == 10
    assert ans["objects"] >= 60 and ans["triangles"] >= 60 * 12 and ans["read_back"]
    assert ans["backend"] and ans["renderer"] and ans["first_picture_s"] > 0


def test_1000i_memory_on_project_switch(tmp_path, monkeypatch):
    from types import SimpleNamespace
    bpy = pytest.importorskip("bpy")
    from fresing_render.pccheck import stress

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add()
    readings = {}
    ctx = SimpleNamespace(work=str(tmp_path), scene_of=lambda _: None,
                          metric=lambda key, value, unit: readings.update({key: (value, unit)}))
    monkeypatch.setattr(stress, "_joint", lambda *_: True)
    monkeypatch.setattr(stress, "current_memory_mb", lambda: 100 + len(bpy.context.scene.objects))
    stress.stress_save.__wrapped__(ctx)
    assert readings["memory before switch"] == (101, "MB")
    assert readings["memory on small project"] == (100, "MB")
    assert len(bpy.context.scene.objects) == 1


def test_overlay_check_runs_only_the_public_model_and_two_views():
    from fresing_render.pccheck import overlays
    assert core.parse_args(["overlays"])["mode"] == "overlays"
    lines = overlays.lines(_checks().LINES)
    assert [ln.id for ln in core.lines_for(lines, "overlays", False)] == [
        "stress.model", "stress.import_normal", "overlays.small", "overlays.large"]
    assert all(ln.modes == ("overlays",) for ln in lines)
    assert not any("overlays" in ln.modes for ln in _checks().LINES)
    assert overlays.WINDOWS[0] == (1920, 1080) and overlays.WINDOWS[1][0] >= 3800


def test_overlay_switches_are_isolated_and_restored_even_on_failure():
    from types import SimpleNamespace
    from fresing_render.pccheck import overlays as O
    settings = {name: name != "show_stats" for group in O.SWITCHES.values() for name in group}
    space = SimpleNamespace(overlay=SimpleNamespace(**settings), show_gizmo=True)
    for name in O.SWITCHES:
        with pytest.raises(RuntimeError):
            with O.switched(space, name) as label:
                for key, old in settings.items():
                    assert getattr(space.overlay, key) == (not old if key in O.SWITCHES[name] else old)
                if name == "statistics":
                    assert "on" in label
                raise RuntimeError
        assert vars(space.overlay) == settings
    with O.switched(space, "handles"):
        assert not space.show_gizmo
    assert space.show_gizmo


def test_overlay_check_measures_the_switch_off_and_the_drawing_callback(monkeypatch):
    from types import SimpleNamespace
    bpy = pytest.importorskip("bpy")
    from fresing_render.pccheck import overlays as O
    calls = []
    monkeypatch.setattr(bpy.types.SpaceView3D, "draw_handler_add", staticmethod(lambda fn, *_: calls.append(fn)))
    O.listen()
    ran = []

    def fixture():
        ran.append(1)
    fixture.__module__ = "fresing_render.blender.example"
    bpy.types.SpaceView3D.draw_handler_add(fixture, (), "WINDOW", "POST_PIXEL")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for i in range(4):
        bpy.ops.mesh.primitive_cube_add(location=(3*i, 0, 0))
    space = next(a.spaces.active for a in bpy.context.screen.areas if a.type == "VIEW_3D")
    space.overlay.show_extras = True

    def turn(n):
        ran.clear()
        calls[0]()
        return 10 + 3 * bool(ran) + 7 * space.overlay.show_extras

    cases = O.cases((None, SimpleNamespace(spaces=SimpleNamespace(active=space)), None), turn)
    assert [c["objects"] for c in cases] == [4, 2]
    assert cases[0]["selected"] == 4
    assert all(c["pictures"] == 9 for c in cases)
    for case in cases:
        assert case["normal"] == case["repeat"] == 20
        assert case["saved"]["extras off"] == 7
        assert case["saved"]["example.fixture off"] == case["saved"]["all Fresing off"] == 3


def test_saving_more_time_is_not_a_slowdown():
    old, new = [_run([_res("overlays.small", metrics={"outline off": (v, "ms saved")})], "overlays")
                for v in (4., 14.)]
    core.compare(new, _history(old))
    assert "slower" not in new.results[0].flags


def test_draft_clock_splits_the_original_call_and_restores_it_on_failure(monkeypatch):
    from types import SimpleNamespace
    from fresing_render.pccheck import stress

    def write(scene):
        assert scene == "test"

    def render_still(scene, settings, quality, filepath):
        assert (settings, quality, filepath) == ("settings", "draft", "out")
        render.write_frame(scene)
        return {"seconds": 5}

    render = SimpleNamespace(write_frame=write, render_still=render_still)
    monkeypatch.setattr(stress, "_during_render", lambda fn, scene: fn(scene) or .1)
    ticks = iter([1., 3., 7., 8., 10., 11.])
    monkeypatch.setattr(stress, "time", SimpleNamespace(perf_counter=lambda: next(ticks)))
    assert stress._draft_times(render, "test", "settings", "out") == ({"seconds": 5}, 2., 4., 1., .1)
    assert render.write_frame is write
    with pytest.raises(AssertionError):
        stress._draft_times(render, "wrong", "settings", "out")
    assert render.write_frame is write


def test_draft_check_gives_the_monitor_back_even_if_render_fails():
    bpy = pytest.importorskip("bpy")
    from fresing_render.pccheck import stress
    monitor = getattr(sys, "monitoring", None)
    if not monitor or all(monitor.get_tool(i) for i in (3, 4)):
        pytest.skip("No free local monitoring tool")
    tools = [monitor.get_tool(i) for i in (3, 4)]

    def callback(*_):
        time.sleep(.002)

    def fail():
        callback()
        raise RuntimeError("no picture")

    callback.__module__ = "fresing_render.blender.test"
    group = bpy.app.handlers.render_pre
    group.append(callback)
    try:
        assert stress._during_render(callback) >= .001
        with pytest.raises(RuntimeError, match="no picture"):
            stress._during_render(fail)
        assert tools == [monitor.get_tool(i) for i in (3, 4)]
    finally:
        group.remove(callback)
