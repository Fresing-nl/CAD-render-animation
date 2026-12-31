"""Task 0791: what a red run says when a piece stops, and the real-app tests' wait for the thing itself."""

import os
import subprocess
import sys
import time

import pytest
import queue_wait

TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
sys.path.insert(0, TOOLS)

import ci_shard  # noqa: E402
import ui_wait  # noqa: E402


@pytest.mark.skipif(sys.platform == "win32", reason="the pieces that load ci_shard run on Linux")
@pytest.mark.parametrize("workers", [[], ["-n", "1"]], ids=["alone", "xdist"])
def test_a_stopped_piece_says_where_it_stands(tmp_path, workers):
    """90 s before the job's limit every test process prints its threads – also after a failed test (pytest takes the
    timer off there), also from a worker – and nothing is stopped: the slow test still passes."""
    # the limit is far off until the first test runs (a worker's start may take long); then the dump is due in 5 s
    (tmp_path / "test_slow.py").write_text(
        "import time\nimport ci_shard\n\ndef test_a_fails():\n    ci_shard._DUMP['at'] = time.time() + 5\n    assert 0\n\n"
        "def test_b_stands_still():\n    time.sleep(max(ci_shard._DUMP['at'] - time.time(), 0) + 2)\n")
    env = dict(os.environ, JOB_T0=str(time.time()), FR_JOB_MIN="15", PYTHONPATH=TOOLS)
    env.pop("FR_DUMP_TO", None)
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "ci_shard", "-p", "no:cacheprovider", *workers,
                        f"--rootdir={tmp_path}", str(tmp_path / "test_slow.py")], capture_output=True, text=True,
                       timeout=120, env=env, cwd=tmp_path)
    assert "1 failed, 1 passed" in r.stdout, r.stdout + r.stderr
    assert "in test_b_stands_still" in r.stderr, r.stderr[-3000:]


def test_outside_a_job_nothing_is_printed():
    assert ci_shard.dump_at({}) == 0.0 and ci_shard.dump_at({"JOB_T0": "x", "FR_JOB_MIN": "15"}) == 0.0
    assert ci_shard.dump_at({"JOB_T0": "1000", "FR_JOB_MIN": "15"}) == 1000 + 900 - ci_shard.DUMP_BEFORE_S


def test_a_step_waits_for_the_thing_and_a_fault_still_ends(capsys):
    now = [100.0]
    there = [False]

    def more():
        return ui_wait.more("the pill", lambda: there[0], clock=lambda: now[0])
    assert more()
    now[0] += 3.0
    assert more()
    there[0] = True
    assert not more() and "waited 3.0 s for: the pill" in capsys.readouterr().out
    there[0] = False                                      # a second wait starts its own time
    now[0] += 100.0
    assert more()
    now[0] += ui_wait.END
    assert not more()                                     # it never came: the step goes on and its check fails
    assert "it never came" in capsys.readouterr().out


@pytest.mark.skipif(sys.platform == "win32", reason="the signal that makes Python write its threads is Linux")
def test_a_renderer_that_stands_still_says_where_in_its_log(tmp_path):
    """The queue is stood in for by a program that never ends: it is ended at the limit, its threads are in the log."""
    log = tmp_path / "log.txt"

    class Queue:
        _PROCS = {}

        def start(self, _context):
            with open(log, "w") as fh:
                p = subprocess.Popen([sys.executable, "-c", "import time\nprint('up', flush=True)\ntime.sleep(600)"],
                                     stdout=fh, stderr=subprocess.STDOUT)
            self._PROCS[p.pid] = p
            while "up" not in log.read_text():
                time.sleep(0.1)
            return str(tmp_path)

        def current(self, _scene):
            return next(iter(self._PROCS)), str(tmp_path)

        def is_running(self, _scene):
            return next(iter(self._PROCS.values())).poll() is None

    q = Queue()
    queue_wait.start(q, None)
    assert "PYTHONFAULTHANDLER" not in os.environ
    assert not queue_wait.until_done(q, None, limit=1.0)
    text = log.read_text()
    assert "Fatal Python error: Aborted" in text and '"<string>", line 3' in text and not q.is_running(None)


def test_a_renderer_that_goes_on_writing_is_waited_for(tmp_path):
    """Task 0888d: a slow one beside heavy tests was ended while it was still drawing. It writes for 3 s, twice the limit, and ends by itself."""
    code = "import sys, time\nfor i in range(12):\n    open(sys.argv[1], 'w').write(str(i))\n    time.sleep(.25)"
    p = subprocess.Popen([sys.executable, "-c", code, str(tmp_path / "status.json")])

    class Queue:
        def current(self, _scene):
            return p.pid, str(tmp_path)

        def is_running(self, _scene):
            return p.poll() is None
    assert queue_wait.until_done(Queue(), None, limit=1.5) and p.returncode == 0

def test_a_wait_that_runs_out_fails_a_real_app_test_with_every_check_passed(capsys):
    """Found by breaking the app: a slide that never came to rest cost 20 s and passed (task 0791)."""
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
    import ci_real_app
    import ui_wait
    clock = iter([0.0, 1.0, 2.0, 30.0, 40.0, 41.5]).__next__
    assert ui_wait.more("the slide over", lambda: False, clock=clock)
    assert not ui_wait.more("the slide over", lambda: False, clock=clock)
    late = capsys.readouterr().out
    assert not ui_wait.more("the bar drawn", lambda: True, clock=clock)
    in_time = capsys.readouterr().out
    n = ci_real_app.MIN_CHECKS["switch"]
    ok, detail, fails = ci_real_app.judge("switch", 0, late + f"RESULT {n}/{n} passed\n", 10)
    assert not ok and "never came" in detail and "the slide over" in fails[0]
    assert in_time and ci_real_app.judge("switch", 0, in_time + f"RESULT {n}/{n} passed\n", 10)[0]


def test_the_app_sets_the_render_engine_only_when_it_changes():
    """Task 0791: ``scene.render.engine = "CYCLES"`` on a Cycles scene froze the app at a second import (5 of 25 busy
    GitHub machines): Blender waits for the material preview, whose thread waits for the script's Python lock. In the
    window it goes through ``render._set``, or stands under an ``if`` that asks for the engine first."""
    import ast
    import glob
    no_window = {"material_sheet.py", "queue.py", "compat.py"}      # background Blenders and the tests' own pictures
    new_scene = {"web3d.py"}                                        # a scene made on the line above, never shown
    bad = []
    for path in glob.glob(os.path.join(os.path.dirname(__file__), "..", "fresing_render", "blender", "**", "*.py"),
                          recursive=True):
        if os.path.basename(path) in no_window | new_scene:
            continue
        with open(path, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        asked = {id(n) for i in ast.walk(tree) if isinstance(i, ast.If) and ".engine" in ast.unparse(i.test)
                 for b in i.body for n in ast.walk(b)}
        bad += [f"{os.path.basename(path)}:{n.lineno}" for n in ast.walk(tree) if isinstance(n, ast.Assign)
                and id(n) not in asked and any(isinstance(t, ast.Attribute) and t.attr == "engine" for t in n.targets)]
    assert not bad, f"set the engine with render._set: {bad}"
