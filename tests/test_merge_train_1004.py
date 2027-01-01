"""Task 1004: the train works out how many jobs its run would have and takes fewer tasks when they are too many (29 Dec
2026: six tasks came to 180 jobs, two over the limit; the train found out from its red run, an hour later)."""
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import merge_train as mt  # noqa: E402
from test_merge_train import FakeEnv, main_file, queued, repo, three_tasks  # noqa: E402,F401

WORDS = "a full run has 180 jobs, too many: beside two others …"


class SizedEnv(FakeEnv):
    """Too many jobs with more than ``most`` tasks: counted by the files the three tasks bring."""
    most, old = 9, 0.0

    def too_many_jobs(self, cwd):
        self.asked = getattr(self, "asked", 0) + 1
        here = [os.path.exists(os.path.join(cwd, "fresing_render", x)) for x in ("b.py", "c.py")]
        with open(os.path.join(cwd, "fresing_render", "core", "functions", "motion.py"), encoding="utf-8") as fh:
            here.append("joints.a" in fh.read())
        return WORDS if sum(here) > self.most else ""

    def age(self):
        return self.old


def start(repo, most, old=0.0):
    env, out = SizedEnv(repo), []
    env.most, env.old = most, old
    three_tasks(repo)
    queued(env, "0601", "0602", "0603")
    assert mt.step(env, log=out.append) == 0
    return env, mt.read_train(main_file(env, mt.TRAIN)), out


def test_a_train_that_fits_takes_everyone(repo):
    env, st, _ = start(repo, 3)
    assert st["train"]["tasks"] == ["0601", "0602", "0603"] and env.asked == 1
    assert not any("tasks taken" in x for x in st["log"])


def test_too_many_jobs_means_fewer_tasks_and_the_others_keep_their_places(repo):
    env, st, out = start(repo, 1)
    assert st["train"]["tasks"] == ["0601"]
    assert [e["task"] for e in st["waiting"]] == ["0602", "0603"]                     # in front, not sent back
    line = next(x for x in st["log"] if "tasks taken" in x)
    assert "1 of 3 tasks taken" in line and "180 jobs" in line and "sent back" not in "".join(st["log"])
    assert not mt.limit_unwritten(st["log"]) and st["hold"] is None                   # no limit for the next train
    assert any("built again with 0601" in x for x in out)


def test_one_task_rides_whatever_the_size_and_an_old_step_builds_nothing_again(repo):
    env, st, out = start(repo, 0, old=mt.FEWER_S + 1)
    assert st["train"]["tasks"] == ["0601", "0602", "0603"] and any("no time left" in x for x in out)


def test_a_single_task_is_never_asked_about(repo):
    env, st, _ = start(repo, 0)
    assert st["train"]["tasks"] == ["0601"] and env.asked == 1


def test_a_tree_without_a_planner_rides_as_before(tmp_path):
    assert mt.Env(ROOT).too_many_jobs(str(tmp_path)) == ""


@pytest.mark.parametrize("n, code", [(100, 0), (900, 3)])
def test_the_planner_says_whether_a_tree_fits(monkeypatch, capsys, n, code):
    import ci_layout as L
    monkeypatch.setattr(L, "plan", lambda *a, **k: {})
    monkeypatch.setattr(L, "summary", lambda p: {"jobs": n})
    assert L.main(["--fits"]) == code
    assert f"{n} jobs" in capsys.readouterr().out


def test_the_real_tree_fits_and_says_so():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "ci_layout.py"), "--fits"], cwd=ROOT,
                       capture_output=True, text=True, timeout=180)
    assert r.returncode == 0 and "room for" in r.stdout, r.stdout + r.stderr
    assert mt.Env(ROOT).too_many_jobs(ROOT) == ""
