"""The PC's one render queue, its file (task 0515, core/queue_store.py – no Blender)."""

import json
import os
import threading

from fresing_render.core import queue_store as qs


def job(jid, project="/p/a.blend", status="WAITING", **kw):
    return dict({"id": jid, "project": project, "kind": "STILL", "status": status, "label": f"Image: {jid}"}, **kw)


def test_a_missing_or_broken_file_is_an_empty_queue(tmp_path):
    p = str(tmp_path / "q.json")
    assert qs.read(p) == qs.empty()
    open(p, "w").write("{not json")
    assert qs.read(p)["jobs"] == []
    open(p, "w").write(json.dumps({"jobs": [{"id": "a"}, "x", {"no": "id"}], "run": 3}))
    d = qs.read(p)
    assert [j["id"] for j in d["jobs"]] == ["a"] and d["run"] is None and d["moved"] == []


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
