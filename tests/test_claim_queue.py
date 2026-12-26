"""Task 0584b: the claim taken by itself – green tasks queue in tasks/QUEUE.md and take the version claim in order.

Pure parts (the queue file, who is still waiting) and the whole wait against a local 'GitHub' (a bare git repository as
origin, a fake API for the runs): two queued sessions take the claim in order, a red branch leaves the queue, a session
that stopped waiting is passed over, a plain --claim waits for the queue, two sessions queueing at once both get a line.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ci_status as S  # noqa: E402

T0 = datetime(2026, 12, 11, 13, 0, tzinfo=timezone.utc)          # 14:00 Amsterdam


def _e(task, minutes_ago=0, now=T0, queued_ago=None):
    seen = S._hm(now - timedelta(minutes=minutes_ago))
    return dict(task=task, branch=f"task/{task}-x", when=S._hm(now - timedelta(minutes=queued_ago or minutes_ago)),
                seen=seen)


# ------------------------------------------------------------------------------------------------- the queue file

def test_queue_lines_read_written_in_order_with_any_task_number():
    text = ""
    for no in ("0584b", "0585d3", "0600"):
        text = S.enqueue(text, _e(no))
    assert [e["task"] for e in S.read_queue(text)] == ["0584b", "0585d3", "0600"]
    assert text.startswith(S.QUEUE_HEAD)
    line = "task 0585d3 · task/0585d3-x · queued 11 Dec 14:00 · seen 11 Dec 14:00"
    assert line in text.splitlines()
    # a renewed line keeps its place and its queued time
    again = S.enqueue(text, dict(_e("0585d3"), when="11 Dec 15:00", seen="11 Dec 15:00"))
    e = S.read_queue(again)[1]
    assert e["task"] == "0585d3" and e["when"] == "11 Dec 14:00" and e["seen"] == "11 Dec 15:00"
    # dequeue writes the reason in the log; an empty reason writes none
    out = S.dequeue(again, {"0584b": "", "0600": "11 Dec 15:01 task 0600 passed over: its branch went red (run 7)"})
    assert [e["task"] for e in S.read_queue(out)] == ["0585d3"]
    assert S.queue_log(out) == ["- 11 Dec 15:01 task 0600 passed over: its branch went red (run 7)"]
    # the log keeps the newest QUEUE_LOG_KEEP lines
    for i in range(S.QUEUE_LOG_KEEP + 5):
        out = S.write_queue(out, S.read_queue(out), [f"line {i}"])
    log = S.queue_log(out)
    assert len(log) == S.QUEUE_LOG_KEEP and log[-1] == f"- line {S.QUEUE_LOG_KEEP + 4}"


def test_queue_ahead_and_a_session_that_stopped_waiting():
    q = [_e("0600", 5), _e("0601", S.QUEUE_STALE_MIN + 1), _e("0602", 1)]
    assert [e["task"] for e in S.queue_ahead(q, "0602")] == ["0600", "0601"]
    assert S.queue_ahead(q, "0600") == []
    assert [e["task"] for e in S.queue_ahead(q, "0999")] == ["0600", "0601", "0602"]     # not queued: waits for all
    assert S.entry_gone(q[0], T0) == ""
    assert "stopped waiting" in S.entry_gone(q[1], T0)
    assert "stopped waiting" in "\n".join(S.describe_queue(S.write_queue("", q), T0))


class _Api:
    """A fake GitHub: each branch's newest test run, its head and how it compares with main."""

    def __init__(self, states=None, merged=()):
        self.states, self.merged, self.calls = dict(states or {}), set(merged), 0

    def __call__(self, path, raw=False):
        self.calls += 1
        if "/actions/" in path:
            b = path.split("branch=")[1].split("&")[0]
            st = self.states.get(b)
            if not st:
                return {"workflow_runs": []}
            status, conclusion = {"green": ("completed", "success"), "red": ("completed", "failure"),
                                  "going": ("in_progress", None)}[st]
            return {"workflow_runs": [dict(id=7, head_branch=b, status=status, conclusion=conclusion,
                                           created_at="2026-12-11T12:00:00Z", updated_at="2026-12-11T12:30:00Z",
                                           head_sha="abc")]}
        if "/branches/" in path:
            b = path.split("/branches/")[1]
            return {"commit": {"sha": "sha-" + b, "commit": {"committer": {"date": "2026-12-11T12:00:00Z"}}}}
        if "/compare/" in path:
            sha = path.split("/compare/")[1].split("...")[0]
            return {"status": "ahead" if sha[4:] in self.merged else "diverged"}
        if "/releases" in path:
            return [{"tag_name": "v0.2.470"}]
        raise AssertionError(path)


def test_entry_gone_red_merged_and_still_waiting():
    api = _Api({"task/0600-x": "red", "task/0601-x": "green", "task/0602-x": "going", "task/0603-x": "green"},
               merged={"task/0603-x"})
    assert "went red (run 7)" in S.entry_gone(_e("0600"), T0, api)
    assert S.entry_gone(_e("0601"), T0, api) == ""
    assert S.entry_gone(_e("0602"), T0, api) == ""                    # a run still going keeps its place
    assert "main has its branch's head" in S.entry_gone(_e("0603"), T0, api)
    assert S.branch_state("task/0602-x", api)[0] == "going"
    assert S.branch_state("task/none", api) == ("?", None)
    assert S.branch_state("task/0601-x", lambda p, raw=False: (_ for _ in ()).throw(RuntimeError("502")))[0] == "?"


# ------------------------------------------------------------------------------------- against a local 'GitHub'

@pytest.fixture
def gh_repo(tmp_path, monkeypatch):
    origin, work = tmp_path / "origin.git", tmp_path / "work"

    def run(*a, cwd=work):
        return subprocess.run(a, cwd=cwd, check=True, capture_output=True, text=True).stdout
    run("git", "init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("git", "clone", "-q", str(origin), str(work), cwd=tmp_path)
    run("git", "config", "user.email", "t@example.com")
    run("git", "config", "user.name", "t")
    (work / "tasks").mkdir()
    (work / "tasks" / "MERGING.md").write_text("# Version claim\n\nOne line below.\n", encoding="utf-8")
    (work / "fresing_render").mkdir()
    (work / "fresing_render" / "blender_manifest.toml").write_text('version = "0.2.470"\n', encoding="utf-8")
    run("git", "add", "-A")
    run("git", "commit", "-q", "-m", "m0")
    run("git", "push", "-q", "origin", "HEAD:main")
    monkeypatch.chdir(work)
    monkeypatch.setattr(S, "_released", lambda: {"0.2.470"})
    monkeypatch.setattr(S, "_branch_moved", lambda b: "?")
    api = _Api()
    monkeypatch.setattr(S, "gh", api)

    def main_file(path):
        run("git", "fetch", "-q", "origin", "main:refs/remotes/origin/main")
        r = subprocess.run(["git", "show", f"origin/main:{path}"], cwd=work, capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else ""
    run.main_file, run.api = main_file, api
    return run


def _args(task, **kw):
    base = dict(claim=True, unclaim=False, claimed=False, no_version=True, task=task, claim_branch=f"task/{task}-x",
                force=False, check=False, trailer=["Co-Authored-By: x"], when_free=True, wait_min=3, why=None)
    base.update(kw)
    return argparse.Namespace(**base)


class _Time:
    """A clock that a sleep moves on (wall time and monotonic together)."""

    def __init__(self, at=T0):
        self.at, self.mono, self.sleeps = at, 0.0, 0

    def now(self):
        return self.at

    def clock(self):
        return self.mono

    def sleep(self, s):
        self.sleeps += 1
        self.at += timedelta(seconds=s)
        self.mono += s

    def later(self, minutes):
        self.sleep(minutes * 60)


def _wait(task, tm, **kw):
    return S.claim_when_free(_args(task, **kw), now_fn=tm.now, sleep=tm.sleep, clock=tm.clock)


def test_two_queued_sessions_take_the_claim_in_order(gh_repo, capsys):
    """A queues first, B second, the claim is held by C: both wait; C gives it back; B (behind A) still waits; A takes
    it – its queue line goes out in the same commit as its claim line –; A merges and gives it back; then B takes it."""
    api, tm = gh_repo.api, _Time()
    api.states = {"task/0600-x": "green", "task/0601-x": "green", "task/0599-x": "green"}
    assert S.claim(_args("0599", when_free=False), now=tm.now()) == 0            # C holds the claim
    assert _wait("0600", tm) == 2                                                 # A queues, waits
    assert "Queued: task 0600" in capsys.readouterr().out
    assert _wait("0601", tm) == 2                                                 # B queues behind A
    out = capsys.readouterr().out
    assert "Still waiting" in out and "start `--claim --when-free` again" in out.lower()
    assert [e["task"] for e in S.read_queue(gh_repo.main_file(S.QUEUE))] == ["0600", "0601"]
    assert S.claim(_args("0599", claim=False, unclaim=True), now=tm.now()) == 0   # C merged and gave it back
    assert _wait("0601", tm) == 2                                                 # free – but not B's turn
    assert "waiting for task 0600 first" in capsys.readouterr().out
    assert S.claim(_args("0601", when_free=False), now=tm.now()) == 1             # a plain --claim waits too
    assert "go first" in capsys.readouterr().out
    assert _wait("0600", tm) == 0                                                 # A takes it
    assert S.read_claim(gh_repo.main_file(S.MERGING))["task"] == "0600"
    assert [e["task"] for e in S.read_queue(gh_repo.main_file(S.QUEUE))] == ["0601"]
    log = gh_repo("git", "log", "-1", "--format=%B", "--name-only", "origin/main")
    assert "tasks/MERGING.md" in log and "tasks/QUEUE.md" in log                  # one commit, both files
    assert _wait("0601", tm) == 2                                                 # B's turn, claim held by A
    assert "held by task 0600" in capsys.readouterr().out
    assert S.claim(_args("0600", claim=False, unclaim=True), now=tm.now()) == 0
    assert _wait("0601", tm) == 0
    assert S.read_claim(gh_repo.main_file(S.MERGING))["task"] == "0601"
    assert S.read_queue(gh_repo.main_file(S.QUEUE)) == []


def test_only_a_green_branch_queues_and_a_red_one_leaves_the_queue(gh_repo, capsys):
    api, tm = gh_repo.api, _Time()
    api.states = {"task/0600-x": "going"}
    assert _wait("0600", tm) == 1 and "no green run yet" in capsys.readouterr().out
    assert S.read_queue(gh_repo.main_file(S.QUEUE)) == []
    api.states["task/0600-x"] = "green"
    api.states["task/0599-x"] = "green"
    assert S.claim(_args("0599", when_free=False), now=tm.now()) == 0            # held, so 0600 waits
    assert _wait("0600", tm) == 2
    api.states["task/0600-x"] = "red"                                             # a new red run while queued
    tm.later(S.QUEUE_API_MIN)
    assert _wait("0600", tm) == 1
    assert "out of the merge queue" in capsys.readouterr().out
    text = gh_repo.main_file(S.QUEUE)
    assert S.read_queue(text) == [] and "task 0600 left: its branch went red" in S.queue_log(text)[-1]


def test_a_task_ahead_that_stopped_waiting_or_went_red_is_passed_over(gh_repo, capsys):
    api, tm = gh_repo.api, _Time()
    api.states = {"task/0600-x": "green", "task/0601-x": "green", "task/0602-x": "green"}
    assert _wait("0600", tm, wait_min=0) == 0                                     # free: 0600 takes it at once
    assert S.claim(_args("0600", claim=False, unclaim=True), now=tm.now()) == 0
    S.push_claim(None, "two queued", {S.QUEUE: S.write_queue("", [_e("0601", 0, tm.now()), _e("0602", 0, tm.now())])})
    S.push_claim(None, "x", {S.QUEUE: S.enqueue(gh_repo.main_file(S.QUEUE), _e("0603", 0, tm.now()))})
    api.states["task/0603-x"] = "green"
    # 0601's session stops renewing; 0602 goes red; 0603 keeps calling
    tm.later(S.QUEUE_STALE_MIN + 2)
    S.push_claim(None, "0602 renews", {S.QUEUE: S.enqueue(gh_repo.main_file(S.QUEUE), _e("0602", 0, tm.now()))})
    api.states["task/0602-x"] = "red"
    assert _wait("0603", tm) == 0
    text = gh_repo.main_file(S.QUEUE)
    assert S.read_queue(text) == []
    log = "\n".join(S.queue_log(text))
    assert "task 0601 passed over: its session stopped waiting" in log and "task 0602 passed over: its branch went red" in log
    assert S.read_claim(gh_repo.main_file(S.MERGING))["task"] == "0603"


def test_a_waiting_session_renews_its_line_and_keeps_its_place(gh_repo, capsys):
    api, tm = gh_repo.api, _Time()
    api.states = {"task/0599-x": "green", "task/0600-x": "green", "task/0601-x": "green"}
    assert S.claim(_args("0599", when_free=False), now=tm.now()) == 0
    assert _wait("0600", tm) == 2
    assert _wait("0601", tm) == 2
    for _ in range(4):                                                            # an hour of calls, 9 min each
        assert _wait("0600", tm, wait_min=9) == 2
        assert _wait("0601", tm, wait_min=9) == 2
    q = S.read_queue(gh_repo.main_file(S.QUEUE))
    assert [e["task"] for e in q] == ["0600", "0601"] and q[0]["when"] == "11 Dec 14:00"
    assert not any(S.entry_gone(e, tm.now()) for e in q)
    # the API is asked at most every QUEUE_API_MIN minutes: per 9-minute call about once, never per poll
    api.calls = 0
    assert _wait("0601", tm, wait_min=9) == 2
    assert api.calls <= 4 and tm.sleeps > 30


def test_two_sessions_queueing_at_once_both_get_a_line(gh_repo, monkeypatch, capsys):
    """A's queue push is refused because B pushed first from the same main: A reads the queue again and queues behind B."""
    api, tm = gh_repo.api, _Time()
    api.states = {"task/0600-x": "green", "task/0601-x": "green", "task/0599-x": "green"}
    assert S.claim(_args("0599", when_free=False), now=tm.now()) == 0
    work = os.getcwd()
    other = os.path.join(os.path.dirname(work), "work2")                     # B's session has a clone of its own
    subprocess.run(["git", "clone", "-q", os.path.join(os.path.dirname(work), "origin.git"), other], check=True)
    for k, v in (("user.email", "t@example.com"), ("user.name", "t")):
        subprocess.run(["git", "-C", other, "config", k, v], check=True)
    real_push, fired = S.push_claim, []

    def push(new, msg, extra=None):
        if "task 0600 queued" in msg and not fired:
            fired.append(1)
            os.chdir(other)
            try:
                assert _wait("0601", tm, wait_min=0) == 2                        # B's whole call runs first
            finally:
                os.chdir(work)
        return real_push(new, msg, extra)
    monkeypatch.setattr(S, "push_claim", push)
    assert _wait("0600", tm) == 2
    assert [e["task"] for e in S.read_queue(gh_repo.main_file(S.QUEUE))] == ["0601", "0600"]


def test_claimed_shows_the_queue_and_unclaim_why_goes_in_the_log(gh_repo, capsys):
    api, tm = gh_repo.api, _Time()
    api.states = {"task/0600-x": "green", "task/0599-x": "green"}
    assert S.claim(_args("0599", when_free=False), now=tm.now()) == 0
    assert _wait("0600", tm) == 2
    capsys.readouterr()
    assert S.claim(_args("0600", claim=False, claimed=True), now=tm.now()) == 0
    out = capsys.readouterr().out
    assert "Merge queue (1):" in out and "1. task 0600" in out
    assert S.claim(_args("0599", claim=False, unclaim=True, why="catch-up red twice"), now=tm.now()) == 0
    assert "gave the claim back (no version): catch-up red twice" in S.queue_log(gh_repo.main_file(S.QUEUE))[-1]
    assert [e["task"] for e in S.read_queue(gh_repo.main_file(S.QUEUE))] == ["0600"]


def test_the_claim_path_says_one_way_to_wait():
    """Task 0880a: its steps stand in docs/dev/merge-train.md."""
    text = open(os.path.join(ROOT, "docs", "dev", "merge-train.md"), encoding="utf-8").read()
    assert "--claim --when-free" in text and "tasks/QUEUE.md" in text
