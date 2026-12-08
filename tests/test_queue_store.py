"""The PC's one render queue, its file (task 0515, core/queue_store.py – no Blender)."""

import builtins
import json
import os
import threading

import pytest

from fresing_render.core import queue_store as qs


def job(jid, project="/p/a.blend", status="WAITING", **kw):
    return dict({"id": jid, "project": project, "kind": "STILL", "status": status, "label": f"Image: {jid}"}, **kw)


def test_a_missing_file_is_an_empty_queue_a_broken_one_never_is(tmp_path):
    p = str(tmp_path / "q.json")
    assert qs.read(p) == qs.empty()
    open(p, "w").write(json.dumps({"jobs": [{"id": "a"}, "x", {"no": "id"}], "run": 3}))
    d = qs.read(p)
    assert [j["id"] for j in d["jobs"]] == ["a"] and d["run"] is None and d["moved"] == []
    open(p, "w").write("{not json")                      # task 0551a: damaged and no good copy – never "empty"
    with pytest.raises(qs.Busy):
        qs.read(p)
    qs.edit(p, lambda d: qs.add(d, job("b")))            # an edit keeps it aside and starts again, and says so
    assert open(p + ".damaged").read() == "{not json"
    assert [j["id"] for j in qs.read(p)["jobs"]] == ["b"] and qs.take_note(p) == qs.DAMAGED_WORDS


def three(p):
    for i in range(3):
        qs.edit(p, lambda d, i=i: qs.add(d, job(f"j{i}")))


def test_a_busy_file_is_never_written_back_empty(tmp_path, monkeypatch):
    """Review 0551, 0515 #3 (``wipe.py``): another program holds the file for longer than the reads try – the edit
    used to read an empty queue and write it back: every project's waiting jobs gone."""
    p = str(tmp_path / "q.json")
    three(p)
    real_open = builtins.open

    def held(path, *a, **k):                             # Windows: a scan or a sync holds the file
        if str(path) == p and (not a or "r" in a[0]):
            raise PermissionError(32, "in use")
        return real_open(path, *a, **k)

    monkeypatch.setattr(builtins, "open", held)
    with pytest.raises(qs.Busy) as err:
        qs.edit(p, lambda d: qs.add(d, job("new")), wait=0.3)
    assert str(err.value) == qs.BUSY_WORDS
    with pytest.raises(qs.Busy):
        qs.read(p, wait=0.1)
    monkeypatch.setattr(builtins, "open", real_open)
    assert [j["id"] for j in qs.read(p)["jobs"]] == ["j0", "j1", "j2"]
    assert not os.path.exists(p + ".lock")


def test_a_cut_off_file_reads_its_good_copy(tmp_path):
    """A power cut after the replace (before 0551a there was no fsync): the copy written after it has every job."""
    p = str(tmp_path / "q.json")
    three(p)
    open(p, "w").close()
    assert [j["id"] for j in qs.read(p)["jobs"]] == ["j0", "j1", "j2"]
    assert "last good copy" in qs.take_note(p) and qs.take_note(p) == ""
    qs.edit(p, lambda d: qs.add(d, job("x")))
    assert [j["id"] for j in qs.read(p)["jobs"]] == ["j0", "j1", "j2", "x"]
    os.remove(p)                                         # gone altogether: the copy too
    assert len(qs.read(p)["jobs"]) == 4


def test_every_write_is_on_disk_before_it_replaces_the_old_file(tmp_path, monkeypatch):
    p = str(tmp_path / "q.json")
    steps = []
    real_fsync, real_replace = os.fsync, os.replace
    monkeypatch.setattr(os, "fsync", lambda fd: (steps.append("fsync"), real_fsync(fd))[1])
    monkeypatch.setattr(os, "replace", lambda a, b: (steps.append("replace " + os.path.basename(b)),
                                                      real_replace(a, b))[1])
    qs.edit(p, lambda d: qs.add(d, job("a")))
    first = steps.index("replace q.json")
    assert "fsync" in steps[:first] and "replace q.json.bak" in steps
    if os.name != "nt":                                  # the folder too (the rename itself)
        assert steps[first + 1] == "fsync"


def test_a_failed_read_is_not_kept(tmp_path, monkeypatch):
    p = str(tmp_path / "q.json")
    three(p)
    real_open = builtins.open
    monkeypatch.setattr(builtins, "open", lambda path, *a, **k: (_ for _ in ()).throw(PermissionError(32, "x"))
                        if str(path) == p else real_open(path, *a, **k))
    qs._CACHE.clear()
    with pytest.raises(qs.Busy):
        qs.view(p, wait=0.05)
    assert p not in qs._CACHE
    monkeypatch.setattr(builtins, "open", real_open)
    qs._LOOKED.clear()
    assert len(qs.view(p)["jobs"]) == 3


def test_an_older_file_reads_unchanged(tmp_path):
    """A queue.json of 0.2.378 – 0.2.403 (no ``starting``, no copy beside it) opens as it was."""
    p = str(tmp_path / "q.json")
    old = {"format": 1, "jobs": [job("a", blend="", size=[1920, 1080], piece=[])], "moved": ["z"],
           "run": {"dir": "/r/1", "pid": 0, "host": "pc", "started": 1.0}}
    open(p, "w").write(json.dumps(old))
    assert qs.read(p) == old
    qs.edit(p, lambda d: None)
    assert json.loads(open(p).read()) == old


def test_the_view_is_read_only_and_not_copied(tmp_path):
    """Review 0551, 0515 #8: the panel read a deep copy of the whole store, twice per row."""
    p = str(tmp_path / "q.json")
    three(p)
    v = qs.view(p)
    assert qs.view(p) is v and qs.lookup(p, "j1")["id"] == "j1" and qs.lookup(p, "zz") is None
    with pytest.raises(TypeError):
        v["jobs"][0]["status"] = "DONE"
    with pytest.raises((TypeError, AttributeError)):
        v["jobs"].append({})
    qs.edit(p, lambda d: qs.update(d, "j1", status="DONE"))
    assert qs.lookup(p, "j1")["status"] == "DONE"        # this program's own edit shows at once


def test_edit_writes_and_reads_back(tmp_path):
    p = str(tmp_path / "sub" / "q.json")
    qs.edit(p, lambda d: qs.add(d, job("a")))
    qs.edit(p, lambda d: qs.add(d, job("b", project="/p/b.blend")))
    d = qs.read(p)
    assert [j["id"] for j in d["jobs"]] == ["a", "b"]
    assert d["jobs"][0]["message"] == "Waiting" and d["jobs"][0]["added"] > 0
    assert not os.path.exists(p + ".lock")
    d["jobs"].clear()                                    # a copy: the cache is not changed through it
    assert len(qs.read(p)["jobs"]) == 2


def test_a_stale_lock_is_taken_over(tmp_path):
    p = str(tmp_path / "q.json")
    open(p + ".lock", "w").close()
    old = os.path.getmtime(p + ".lock") - qs.STALE_LOCK - 5
    os.utime(p + ".lock", (old, old))
    qs.edit(p, lambda d: qs.add(d, job("a")))
    assert [j["id"] for j in qs.read(p)["jobs"]] == ["a"]


def test_many_writers_lose_nothing(tmp_path):
    p = str(tmp_path / "q.json")

    def writer(n):
        for k in range(15):
            qs.edit(p, lambda d, n=n, k=k: qs.add(d, job(f"{n}-{k}")))

    threads = [threading.Thread(target=writer, args=(n,)) for n in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(qs.read(p)["jobs"]) == 60


def test_move_remove_update_pending():
    d = qs.empty()
    for jid in "abc":
        qs.add(d, job(jid))
    assert qs.move(d, "c", -1) and [j["id"] for j in d["jobs"]] == ["a", "c", "b"]
    assert not qs.move(d, "a", -1) and not qs.move(d, "b", 1) and not qs.move(d, "zz", 1)
    qs.update(d, "a", status="DONE")
    assert [j["id"] for j in qs.pending(d)] == ["c", "b"]
    assert [j["id"] for j in qs.pending(d, only={"b"})] == ["b"]
    assert qs.move_among(d, "b", -1, {"a", "b"}) and [j["id"] for j in d["jobs"]] == ["b", "c", "a"]
    assert not qs.move_among(d, "b", -1, {"a", "b"}) and qs.move_among(d, "b", 1, {"a", "b"})
    assert [j["id"] for j in d["jobs"]] == ["a", "c", "b"]
    gone = qs.remove(d, {"c", "zz"})
    assert [j["id"] for j in gone] == ["c"] and [j["id"] for j in d["jobs"]] == ["a", "b"]


def test_an_older_projects_queue_moves_in_once():
    d = qs.empty()
    rows = [job("a", project="", status="DONE"), job("b", project="", status="RUNNING")]
    assert qs.move_in(d, rows, "/p/old.blend", "old") == 2
    assert {j["project"] for j in d["jobs"]} == {"/p/old.blend"}
    assert qs.find(d, "b")["status"] == "STOPPED"          # its renderer is gone
    qs.remove(d, {"a", "b"})                                 # rendered and cleared: opening it again brings nothing
    assert qs.move_in(d, rows, "/p/old.blend", "old") == 0 and d["jobs"] == []


def test_projects_names_and_first_save():
    d = qs.empty()
    unsaved = qs.UNSAVED + "x1>"
    qs.add(d, job("a", project=unsaved))
    qs.add(d, job("b", project="/p/Crane.blend"))
    qs.add(d, job("c", project="/p/Crane.blend"))
    assert qs.projects(d) == [unsaved, "/p/Crane.blend"]
    assert qs.project_name("/p/Crane.blend") == "Crane" and qs.project_name(unsaved, "crane_a") == "crane_a"
    assert qs.rekey(d, unsaved, "/p/new.blend", "new") == 1 and qs.find(d, "a")["name"] == "new"
    assert [j["id"] for j in qs.of_project(d, "/p/new.blend")] == ["a"]
    assert qs.same_project("/p/x/../Crane.blend", "/p/Crane.blend")


def test_copies_follow_the_newest_and_old_ones_can_go():
    d = qs.empty()
    qs.add(d, job("a", blend="/r/_queue/copies/1/a.blend"))
    qs.add(d, job("b", status="DONE", blend="/r/_queue/copies/0/a.blend"))
    qs.add(d, job("c", project="/p/b.blend", blend="/r/_queue/copies/9/b.blend"))
    unused = qs.point_at(d, "/p/a.blend", "/r/_queue/copies/2/a.blend")
    assert qs.find(d, "a")["blend"].endswith("2/a.blend") and qs.find(d, "b")["blend"].endswith("0/a.blend")
    assert unused == {"/r/_queue/copies/1/a.blend"}
    assert qs.unused_copies(d, {j["blend"] for j in d["jobs"]}) == {"/r/_queue/copies/0/a.blend"}


def test_the_words():
    assert qs.keep_start_words(3, "22:00") == "3 jobs wait for 22:00 – keep the start?"
    assert qs.keep_start_words(1, "22:00").startswith("1 job waits")
    assert "moved or deleted before its turn" in qs.missing_project_words("Crane", "/p/Crane.blend")
    assert qs.moved_in_words(1).startswith("1 render job of this project moved")


def test_only_one_app_starts_the_renderer():
    """Review 0551, 0515 #5: two app windows at the same clock both started a renderer. The claim is made under the
    store's lock: the second app is told why."""
    d = qs.empty()
    live = {111, 222}
    alive = lambda pid, _dir: pid in live                                 # noqa: E731
    assert qs.claim_start(d, 111, "pc", 100.0, alive) == "" and d["starting"]["pid"] == 111
    assert "starting the render queue" in qs.claim_start(d, 222, "pc", 101.0, alive)
    live.discard(111)                                                     # that app died while it started
    assert qs.claim_start(d, 222, "pc", 102.0, alive) == ""
    qs.end_start(d, 111)
    assert d["starting"]["pid"] == 222
    qs.end_start(d, 222)
    assert "starting" not in d
    d["run"] = {"dir": "/r", "pid": 333}
    live.add(333)
    assert qs.claim_start(d, 111, "pc", 103.0, alive) == "The queue is already running"
