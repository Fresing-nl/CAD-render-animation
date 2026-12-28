"""Task 0909: the precheck reached its 10 minutes and stopped the merge train. Tested here: what a run is sized by is
counted within a budget, side by side and with few questions; every question to GitHub has a time limit; the merge path does
not count; the log says how far it came; the tests of a changed file are found without searching every text."""

import os
import re
import stat
import sys
import threading
import time
from datetime import datetime, timedelta, timezone

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ci_groups as G  # noqa: E402
import ci_precheck as P  # noqa: E402

NOW = datetime(2026, 12, 25, 22, 10, tzinfo=timezone.utc)


def evening(n_runs=12, n_jobs=180, wait=0.0, silent=()):
    """GitHub on the evening of 25 Dec: ``n_runs`` open runs of ``n_jobs`` jobs (100 running, the rest queued 5 min:
    held back by the run's own width). ``silent``: runs whose job pages take 30 s."""
    old = (NOW - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    jobs = [{"name": f"Linux - test suite {i}", "status": "in_progress" if i < 100 else "queued", "created_at": old}
            for i in range(n_jobs)]
    asked, at_once, most, lock = [], [0], [0], threading.Lock()

    def ask(path, limit):
        with lock:
            asked.append(path)
            at_once[0] += 1
            most[0] = max(most[0], at_once[0])
        try:
            m = re.search(r"/runs/(\d+)/jobs\?per_page=(\d+)&page=(\d+)", path)
            took = 30.0 if m and int(m.group(1)) in silent else wait
            time.sleep(min(took, limit))
            if took > limit:
                raise RuntimeError(f"no answer in {limit:.0f} s")
            if m:
                per, page = int(m.group(2)), int(m.group(3))
                return {"total_count": n_jobs, "jobs": jobs[(page - 1) * per:page * per]}
            runs = [{"id": i, "head_branch": f"claude/t{i}", "event": "push"} for i in range(1, n_runs + 1)]
            return {"workflow_runs": runs if "in_progress" in path else []}
        finally:
            with lock:
                at_once[0] -= 1
    return ask, asked, most


def test_twelve_full_runs_are_counted_with_few_questions_side_by_side():
    ask, asked, most = evening(wait=0.02)
    c = P.job_census("99", P.Asker(45, ask), now=NOW, repos=[P.REPO])
    assert (c["running"], c["held"], c["waiting"], c["busy"]) == (1200, 960, 0, 1200)
    assert len(asked) == 2 + 12 * 4 and len(set(asked)) == len(asked)          # two lists, four pages a run, none twice
    assert 6 <= most[0] <= P.AT_ONCE                                           # side by side, never a flood


def test_the_count_stops_at_its_budget_and_says_so():
    ask, _asked, _most = evening(n_runs=4, silent=(2, 3))
    t0 = time.monotonic()
    c = P.job_census("99", P.Asker(1.0, ask), now=NOW, repos=[P.REPO])
    assert time.monotonic() - t0 < 5
    assert c["busy"] == 200                                                    # the two runs that answered are used
    assert "2 of 4 open runs read" in c["seen"]


def test_a_question_that_gets_no_answer_ends(tmp_path, monkeypatch):
    gh = tmp_path / "gh"
    gh.write_text("#!/bin/sh\nexec sleep 30\n")
    gh.chmod(gh.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    t0 = time.monotonic()
    with pytest.raises(RuntimeError, match="no answer in"):
        P.gh_api("repos/x", 0.3)
    api = P.Asker(0.5)
    with pytest.raises(RuntimeError, match="no answer in"):
        P.run_jobs(api, 5)                                                     # and no time left: not asked again
    assert len(api.calls) == 1 and not api.calls[0][2]
    assert time.monotonic() - t0 < 10


def test_nothing_is_asked_twice_but_after_a_wait():
    ask, asked, _most = evening()
    api = P.Asker(45, ask)
    P.run_jobs(api, 1)
    P.run_jobs(api.part(45), 1, latest=True)                                   # GitHub's default: the same answer
    assert len(asked) == 4
    left = api.left()
    api.again(30)
    P.run_jobs(api, 1)
    assert len(asked) == 8 and api.left() > left + 25                          # the wait is not the questions' time


def test_an_answer_from_before_the_wait_is_not_taken_for_a_new_one():
    """Found by the independent test, now and then: a page nobody waited for any more answered after ``again``."""
    go, told = threading.Event(), []

    def ask(path, limit):
        told.append(path)
        if len(told) == 1:
            go.wait(5)
            return "before"
        return "after"
    api = P.Asker(45, ask)
    late = threading.Thread(target=api, args=("runs/1",))
    late.start()
    while not told:
        time.sleep(0.001)
    api.again(30)
    go.set()
    late.join()
    assert api("runs/1") == "after" and api.part(45)("runs/1") == "after"


def _quiet_checks(monkeypatch, tmp_path, merge):
    for name in ("check_pin", "check_counts", "check_groups", "check_functions", "check_compat", "check_tasks",
                 "check_release_kinds", "list_releases", "full_run_warnings"):
        monkeypatch.setattr(P, name, lambda *a, **k: [])
    for name in ("check_versions", "check_tour_versions", "check_next"):
        monkeypatch.setattr(P, name, lambda *a, **k: ([], []))
    monkeypatch.setattr(P, "current_claim", lambda *a, **k: None)
    monkeypatch.setattr(P, "on_merge_path", lambda *a: (merge, "main" if merge else "work in progress"))
    monkeypatch.setattr(P, "decide_plan", lambda *a, **k: ("full", "9", "test", None))
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "out.txt"))
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)


@pytest.mark.parametrize("merge", [True, False])
def test_the_merge_path_does_not_count(monkeypatch, tmp_path, capsys, merge):
    _quiet_checks(monkeypatch, tmp_path, merge)
    counted = []
    real = P.census_of
    monkeypatch.setattr(P, "job_census", lambda *a, **k: counted.append(1) or real([], "9", NOW))
    assert P.main(["--github", "--event", "push", "--ref", "refs/heads/x", "--sha", "HEAD", "--run", "9"]) == 0
    text = capsys.readouterr().out
    assert bool(counted) is not merge
    assert ("not counted – the merge path takes every job" in text) is merge
    lines = text.splitlines()
    first = next(i for i, x in enumerate(lines) if x.startswith("### Precheck"))
    timed = [x.split("  ", 1)[-1] for x in lines[:first] if x.startswith("time ")]    # said as they are done
    assert any("check_functions" in x for x in timed) and any("mode" in x for x in timed)
    assert "**Time:**" in text


def test_only_texts_with_the_word_are_searched(monkeypatch):
    texts = [f"x = {i}\nfrom a import other{i}\n" for i in range(500)] + ["from a import crane_rope\n"]
    searched = []

    class Re:
        escape = staticmethod(re.escape)

        @staticmethod
        def search(pat, text):
            searched.append(text)
            return re.search(pat, text)
    monkeypatch.setattr(G, "re", Re)
    keys = G._keys("fresing_render/core/crane_rope.py")
    assert [t for t in texts if G._strict(t, keys)] == texts[-1:]
    assert [t for t in texts if G._names(t, keys)] == texts[-1:]
    assert set(searched) == {texts[-1]}


@pytest.mark.parametrize("text,key,strict,names", [
    ("import measure", "measure", True, True),
    ("a.measure.x", "measure", False, True),
    ("mod('blender.measure')", "measure", True, True),
    ("measured = 1", "measure", False, False),
    ("é" "measure.x", "measure", True, True),                    # a letter outside a–z beside it: as before 0909
    ("read('SEARCH-WORDS.md')", "SEARCH-WORDS.md", True, True),
    ("docs/SEARCH-WORDS", "SEARCH-WORDS", False, True),
    ("open('dump.json.gz')", "dump.json", True, True),
])
def test_the_rules_are_the_old_ones(text, key, strict, names):
    assert (G._strict(text, {key}), G._names(text, {key})) == (strict, names)
