"""Task 0437: Fresing Render's Toolbox inbox on toolbox-format v0.2 – the points of task 0418's list, each with a test:
a file another program holds is never a verdict (a held .hpscene is not wrong-type; a held manifest at reply time
sends the bake later, once), the folder's marker (ok / made / moved / newer, and a newer folder left alone), jobs left
behind taken up after 5 minutes by one copy, a held job's status rewritten every 2 minutes and never over a final one,
the Client view leaving new jobs alone, P20 / P21 / P5, job.json deleted first, and everything written passes the
pinned 0.2 checker. Plain Python (the bake file's name: with bpy when it is there)."""

from __future__ import annotations

import builtins
import json
import os
import shutil
import sys
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from fresing_render.core import toolbox as tb
from fresing_render.core.tbf import detect as tdetect

HERE = Path(__file__).parent
PIN = HERE / "data" / "toolbox" / "tbf-v0.2"
SAMPLES = PIN / "samples"
HOUSE = SAMPLES / "files" / "sample-house.hpscene"
HP = tb.HOUSE_PLANNER


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "Tool box é" / "Toolbox"
    (r / "tools" / HP / "inbox").mkdir(parents=True)
    shutil.copyfile(SAMPLES / "Toolbox" / "tools" / HP / "toolbox.json", r / "tools" / HP / "toolbox.json")
    return r


def inbox(root, tmp_path, clock=None):
    ib = tb.Inbox(root, "0.2.300", keep_dir=tmp_path / "kept", clock=clock or Clock())
    assert ib.start(), ib.problem
    return ib


def send(root, files=(HOUSE,), **kw):
    kw.setdefault("ret", "import-bake")
    return tb.send(root, HP, tb.ME, "bake-house", [Path(f) for f in files], title="Sample house", **kw)


def folder(root, jid, tool=tb.ME):
    return root / "tools" / tool / "inbox" / jid


def status(root, jid):
    p = folder(root, jid) / "status.json"
    return json.loads(p.read_text("utf-8")) if p.is_file() else None


def checker_errors(root):
    pytest.importorskip("jsonschema")
    saved = {k: sys.modules.pop(k) for k in list(sys.modules) if k == "tbf" or k.startswith("tbf.")}
    sys.path.insert(0, str(PIN))
    try:
        import tbf.check as chk
        return list(chk.check(root).errors)
    finally:
        sys.path.remove(str(PIN))
        for k in [k for k in sys.modules if k == "tbf" or k.startswith("tbf.")]:
            sys.modules[f"_pinned02_{k}"] = sys.modules.pop(k)
        sys.modules.update(saved)


def age(root, jid, minutes=6.0):
    """Make a job's status ``minutes`` old (as if its holder stopped writing it)."""
    p = folder(root, jid) / "status.json"
    doc = json.loads(p.read_text("utf-8"))
    doc["updated"] = (datetime.now().astimezone() - timedelta(minutes=minutes)).isoformat(timespec="seconds")
    tb.write_json(p, doc)


def held(monkeypatch, module, ends: str):
    """Every ``open`` of a path ending in ``ends`` in ``module`` fails as Windows fails it for a file another program
    holds (PermissionError). Returns a function that lets go."""
    real = builtins.open
    on = [True]

    def fake(path, *a, **kw):
        if on[0] and str(path).replace("\\", "/").endswith(ends):
            raise PermissionError(13, "The process cannot access the file because it is being used", str(path))
        return real(path, *a, **kw)
    monkeypatch.setattr(module, "open", fake, raising=False)
    return lambda: on.__setitem__(0, False)


# ---------------------------------------------------------------------------- point 1: the pinned 0.2 copy
def test_the_app_reads_0_2_and_its_manifest_passes_the_0_2_checker(root, tmp_path):
    assert tb.VERSION == "0.2" and tb.manifest("1")["version"] == "0.2"
    ib = inbox(root, tmp_path)
    jid = send(root)
    ib.look()
    assert status(root, jid)["state"] == "waiting"
    assert checker_errors(root) == []


# ---------------------------------------------------------------------------- point 2: the folder's marker
def test_ensure_folder_says_ok_made_moved_newer(tmp_path):
    r = tmp_path / "Toolbox"
    assert tb.ensure_folder(r) == "made"
    assert tb.ensure_folder(r) == "ok"
    mark = r / tb.FOLDER_FILE
    mark.write_text('{"format": "toolbox-folder", "version": "0.1"}')
    assert tb.ensure_folder(r) == "moved" and json.loads(mark.read_text())["version"] == "0.2"
    mark.write_text("not json")
    assert tb.ensure_folder(r) == "made"
    newer = b'{"format": "toolbox-folder", "version": "0.3"}'
    mark.write_bytes(newer)
    assert tb.ensure_folder(r) == "newer" and mark.read_bytes() == newer      # never written back
    mark.write_bytes(b'{"format": "toolbox-folder", "version": "1.0"}')
    assert tb.ensure_folder(r) == "newer"


def test_a_held_marker_is_try_again_and_never_written_over(tmp_path, monkeypatch):
    r = tmp_path / "Toolbox"
    tb.ensure_folder(r)
    before = (r / tb.FOLDER_FILE).read_bytes()

    def refuse(self):
        if self.name == tb.FOLDER_FILE:
            raise PermissionError(13, "held")
        return Path.read_bytes.__wrapped__(self)
    real = Path.read_bytes
    refuse.__wrapped__ = real
    monkeypatch.setattr(Path, "read_bytes", refuse)
    with pytest.raises(OSError):
        tb.ensure_folder(r)
    monkeypatch.undo()
    assert (r / tb.FOLDER_FILE).read_bytes() == before


def test_a_folder_of_newer_tools_is_left_alone_with_one_line(root, tmp_path):
    inbox(root, tmp_path)                             # an earlier start wrote the manifest
    jid = send(root)                                  # (a 0.3 House Planner would write 0.3 jobs; here any job)
    (root / "tools" / tb.ME / "toolbox.json").unlink()
    mark = root / tb.FOLDER_FILE
    mark.write_bytes(b'{"format": "toolbox-folder", "version": "0.3"}')
    clock = Clock()
    ib = tb.Inbox(root, "0.2.300", keep_dir=tmp_path / "kept", clock=clock)
    assert not ib.start()
    assert ib.newer and not ib.started and ib.problem == tb.NEWER_TEXT
    assert "update Fresing Render" in tb.NEWER_TEXT and "House Planner" in tb.NEWER_TEXT
    assert not (root / "tools" / tb.ME / "toolbox.json").exists()          # no manifest written
    assert ib.look() == [tb.NEWER_TEXT]                                    # said once (the status bar)
    clock.t += 2
    assert ib.look() == []
    clock.t += 120
    assert ib.look() == []                                                 # asked again: still newer, said no more
    assert status(root, jid) is None and not ib.jobs                       # the job is not touched
    assert mark.read_bytes() == b'{"format": "toolbox-folder", "version": "0.3"}'
    with pytest.raises(tb.NewerFolder):
        tb.install(root, "0.2.300")
    mark.write_bytes(b'{"format": "toolbox-folder", "version": "0.2"}')  # the other tools went back
    clock.t += 61
    ib.look()
    assert ib.started and not ib.newer and ib.problem == "" and jid in ib.jobs


# ---------------------------------------------------------------------------- point 3: a read error is no verdict
def test_detect_passes_a_read_error_on(tmp_path, monkeypatch):
    p = tmp_path / "house.hpscene"
    shutil.copyfile(HOUSE, p)
    held(monkeypatch, tdetect, "house.hpscene")
    with pytest.raises(OSError):
        tdetect.detect(p, tdetect.load_types())


def test_a_held_hpscene_is_not_wrong_type_and_is_taken_at_the_next_look(root, tmp_path, monkeypatch):
    ib = inbox(root, tmp_path)
    jid = send(root)
    let_go = held(monkeypatch, tdetect, "sample-house.hpscene")             # a virus scan holds the fresh house
    ib.look()
    assert status(root, jid) is None and jid not in ib.jobs                # no wrong-type, no status at all
    let_go()
    ib.look()
    assert status(root, jid)["state"] == "waiting" and jid in ib.jobs


def test_a_held_manifest_is_try_again_for_read_tool_all_types_and_send(root, tmp_path, monkeypatch):
    ib = inbox(root, tmp_path)
    jid = send(root)
    held(monkeypatch, tb, f"{HP}/toolbox.json")
    with pytest.raises(OSError):
        tb.read_tool(root, HP)
    with pytest.raises(OSError):
        tb.all_types(root)
    with pytest.raises(OSError):
        tb.send(root, tb.ME, HP, "import-bake", [SAMPLES / "files" / "sample-house.hpbake"])
    assert not any((root / "tools" / HP / "inbox").iterdir())              # nothing written
    assert tb.tool_name(root, HP) == "House Planner"                        # a name to show all the same
    ib.look()
    assert status(root, jid) is None                                        # the types need every manifest: later


def _bake(tmp_path) -> Path:
    temp = tmp_path / "temp"
    temp.mkdir(exist_ok=True)
    out = temp / "Sample house.hpbake"
    shutil.copyfile(SAMPLES / "files" / "sample-house.hpbake", out)
    return out


def test_a_held_manifest_at_reply_time_sends_the_bake_later_once(root, tmp_path, monkeypatch):
    clock = Clock()
    ib = inbox(root, tmp_path, clock)
    jid = send(root)
    ib.look()
    assert ib.begin(jid, "Baking") == ""
    result = _bake(tmp_path)
    let_go = held(monkeypatch, tb, f"{HP}/toolbox.json")
    rid, text = ib.reply(jid, [result], "Baked 2 moments")
    assert rid is None and text.startswith("Sending the bake back to House Planner")
    st = status(root, jid)
    assert st["state"] == "working" and st["text"].startswith("Sending the bake back")
    kept = ib.pending_dir / jid / result.name
    assert kept.is_file()                                                   # out of the temp folder
    shutil.rmtree(result.parent)                                            # (toolbox_inbox.tidy_bake deletes it)
    assert not (tmp_path / "kept").exists() or not any(p.suffix == ".hpbake" for p in (tmp_path / "kept").iterdir())
    clock.t += 2
    assert ib.look() == [] and status(root, jid)["state"] == "working"     # still held: waits
    clock.t += 121
    before = status(root, jid)["updated"]
    import time
    time.sleep(1.05)
    ib.look()
    assert status(root, jid)["updated"] != before                           # held: rewritten every 2 minutes
    let_go()
    clock.t += 2
    events = ib.look()
    st = status(root, jid)
    assert st["state"] == "done" and st.get("reply") and "sent back to House Planner" in st["text"], st
    assert events and ib.sent_late and ib.sent_late[0][0] == jid
    replies = [d for d in (root / "tools" / HP / "inbox").iterdir()]
    assert [d.name for d in replies] == [st["reply"]]                       # sent once
    assert not (ib.pending_dir / jid).exists() and jid not in ib.jobs
    clock.t += 2
    ib.look()
    assert len(list((root / "tools" / HP / "inbox").iterdir())) == 1
    assert checker_errors(root) == []


def test_a_bake_house_planner_does_not_take_is_kept_in_documents(root, tmp_path):
    """Only a ValueError (House Planner does not take it) keeps the bake in Documents."""
    ib = inbox(root, tmp_path)
    jid = send(root)
    ib.look()
    ib.begin(jid, "Baking")
    m = json.loads((root / "tools" / HP / "toolbox.json").read_text("utf-8"))
    m["actions"] = [a for a in m["actions"] if a["id"] != "import-bake"] or [
        {"id": "other", "label": "Other", "accepts": ["hpbake"]}]
    tb.write_json(root / "tools" / HP / "toolbox.json", m)
    rid, text = ib.reply(jid, [_bake(tmp_path)], "Baked")
    assert rid is None and "kept as" in text and status(root, jid)["state"] == "done"
    assert any(p.suffix == ".hpbake" for p in (tmp_path / "kept").iterdir())


def test_a_reply_held_for_half_an_hour_is_kept_in_documents(root, tmp_path, monkeypatch):
    clock = Clock()
    ib = inbox(root, tmp_path, clock)
    jid = send(root)
    ib.look()
    ib.begin(jid, "Baking")
    held(monkeypatch, tb, f"{HP}/toolbox.json")
    ib.reply(jid, [_bake(tmp_path)], "Baked")
    clock.t += tb.REPLY_GIVE_UP + 1
    ib.look()
    st = status(root, jid)
    assert st["state"] == "done" and "kept as" in st["text"] and not (ib.pending_dir / jid).exists()


# ---------------------------------------------------------------------------- point 4: left jobs, the Client view
def test_the_client_view_leaves_new_jobs_alone(root, tmp_path):
    ib = inbox(root, tmp_path)
    jid = send(root)
    events = ib.look(hold=True)
    assert status(root, jid) is None and ib.unclaimed == [jid] and not ib.jobs
    assert events == ["A house from House Planner waits: leave the Client view to bake it"]
    assert ib.look(hold=True) == []                                       # said once
    ib.look(hold=False)
    assert status(root, jid)["state"] == "waiting" and ib.unclaimed == [] and jid in ib.jobs


def test_the_client_view_takes_up_no_left_job(root, tmp_path):
    other = inbox(root, tmp_path)
    jid = send(root)
    other.look()
    age(root, jid)
    ib = inbox(root, tmp_path)
    ib.look(hold=True)
    assert jid not in ib.jobs and status(root, jid)["state"] == "waiting"
    ib.hold = True
    assert not ib.mine({}) and not ib.take_up(jid, "waiting", text="x")
    ib.look(hold=False)
    assert jid in ib.jobs


def test_left_jobs_are_taken_up_once_a_minute_not_at_every_look(root, tmp_path):
    clock = Clock()
    ib = inbox(root, tmp_path, clock)
    other = inbox(root, tmp_path)
    jid = send(root)
    other.look()                                    # another copy holds it ...
    ib.look()                                       # (this copy's first look: nothing left yet)
    assert jid not in ib.jobs
    age(root, jid)                                  # ... and is closed
    clock.t += 2
    ib.look()
    assert jid not in ib.jobs                       # (the minute is not over)
    clock.t += 60
    ib.look()
    assert jid in ib.jobs


# ---------------------------------------------------------------------------- point 5: held jobs keep their status
def test_a_waiting_job_is_rewritten_every_two_minutes(root, tmp_path):
    clock = Clock()
    ib = inbox(root, tmp_path, clock)
    jid = send(root)
    ib.look()
    first = status(root, jid)["updated"]
    import time
    time.sleep(1.05)
    clock.t += 60
    ib.look()
    assert status(root, jid)["updated"] == first
    clock.t += 61
    ib.look()
    assert status(root, jid)["updated"] != first and status(root, jid)["state"] == "waiting"


def test_a_working_job_is_rewritten_every_two_minutes_and_never_over_a_final_one(root, tmp_path):
    clock = Clock()
    ib = inbox(root, tmp_path, clock)
    jid = send(root)
    ib.look()
    ib.begin(jid, "Baking")
    ib.progress(jid, 0.4, "Baking moment 2")
    before = status(root, jid)
    import time
    time.sleep(1.05)
    clock.t += 121
    ib.look()
    now = status(root, jid)
    assert now["state"] == "working" and now["updated"] != before["updated"] and now["fraction"] == 0.4
    # another copy ended it (it took it up as left): never written over
    tb.write_json(folder(root, jid) / "status.json", tb.status_doc(jid, "failed", text="Taken up", code="error"))
    clock.t += 121
    ib.look()
    assert status(root, jid)["state"] == "failed"
    assert not ib._write(jid, "working", fraction=0.5, text="Baking")
    ib.finish(jid, "done", "Baked")
    assert status(root, jid)["state"] == "failed" and status(root, jid)["text"] == "Taken up"


def test_a_status_that_cannot_be_read_is_not_written_over_now(root, tmp_path, monkeypatch):
    ib = inbox(root, tmp_path)
    jid = send(root)
    ib.look()
    real = Path.read_bytes

    def refuse(self):
        if self.name == "status.json":
            raise PermissionError(13, "held")
        return real(self)
    monkeypatch.setattr(Path, "read_bytes", refuse)
    assert not ib._write(jid, "cancelled", text="x")               # it might be final: not now, kept for later
    assert status(root, jid)["state"] == "waiting"
    monkeypatch.undo()
    ib._flush()
    assert status(root, jid)["state"] == "cancelled"


# ---------------------------------------------------------------------------- point 6: P20, P21, P5, names
def test_cancel_json_before_taking_ends_cancelled(root, tmp_path):
    ib = inbox(root, tmp_path)
    jid = send(root)
    tb.write_json(folder(root, jid) / "cancel.json",
                  {"format": "toolbox-cancel", "version": tb.VERSION, "job": jid, "asked": tb.now()})
    ib.look()
    st = status(root, jid)
    assert st["state"] == "cancelled" and "code" not in st and jid not in ib.jobs
    assert "cancelled by its sender" in ib.notes[-1]
    assert checker_errors(root) == []


def test_an_empty_job_json_is_not_there_yet(root, tmp_path):
    ib = inbox(root, tmp_path)
    jid = send(root)
    (folder(root, jid) / "job.json").write_bytes(b"")
    ib.look()
    assert status(root, jid) is None


def _hand_job(root, names, jid="20261130-120000-abcdef"):
    d = folder(root, jid)
    d.mkdir(parents=True)
    listed = []
    for n in names:
        shutil.copyfile(HOUSE, d / n)
        listed.append({"name": n, "type": "hpscene", "size": HOUSE.stat().st_size})
    tb.write_json(d / "job.json", {"format": "toolbox-job", "version": tb.VERSION, "job": jid,
                                   "created": tb.now(), "from": HP, "to": tb.ME, "action": "bake-house",
                                   "files": listed, "return": "import-bake"})
    return d


@pytest.mark.parametrize("names, why", [
    (["CON.hpscene"], "device"),
    (["COM¹.hpscene"], "device"),
    (["CLOCK$.hpscene"], "device"),
    (["con .hpscene"], "device"),
    (["Café.hpscene"], "NFC"),
    (["ſample.hpscene", "sample.hpscene"], "twice"),          # ſ and s are the same name (P5)
    (["x" * 81 + ".hpscene"], "longer"),
])
def test_names_0_2_refuses(root, tmp_path, names, why):
    d = _hand_job(root, names)
    ib = inbox(root, tmp_path)
    ib.look()
    st = status(root, d.name)
    assert st["state"] == "failed" and st["code"] == "bad-job" and why in st["text"], st


def test_send_writes_nfc_names(root, tmp_path):
    inbox(root, tmp_path)
    src = tmp_path / unicodedata.normalize("NFD", "Café.hpscene")
    shutil.copyfile(HOUSE, src)
    jid = tb.send(root, HP, tb.ME, "bake-house", [src], ret="import-bake")
    doc = json.loads((folder(root, jid) / "job.json").read_text("utf-8"))
    assert doc["files"][0]["name"] == "Café.hpscene" == unicodedata.normalize("NFC", doc["files"][0]["name"])
    assert (folder(root, jid) / "Café.hpscene").is_file()
    with pytest.raises(ValueError):
        tb.send(root, HP, tb.ME, "bake-house", [HOUSE, tmp_path / "x" / "SAMPLE-HOUSE.hpscene"], ret="import-bake")


def test_one_line_cleans_control_characters_and_lone_surrogates():
    assert tb.one_line("a\nb\tc\x01d\x7fe") == "a b c d e"
    assert tb.one_line("x\ud800y") == "x�y"
    assert len(tb.one_line("x" * 500)) == 200


def test_the_bake_file_name_avoids_device_names():
    pytest.importorskip("bpy")
    from fresing_render.blender import toolbox_inbox as ti
    from fresing_render.core.tbf import names
    for stem in ("CON", "com1", "LPT²", "CLOCK$", "Sample house", "x" * 80):
        n = ti.bake_name(stem)
        assert names.name_problem(n) is None and n.endswith(".hpbake"), (stem, n)
    assert ti.bake_name("Sample house") == "Sample house.hpbake"


# ---------------------------------------------------------------------------- point 7: deletes, job.json first
def test_delete_job_takes_job_json_first_and_nothing_when_it_cannot_go(tmp_path, monkeypatch):
    d = tmp_path / "20261130-120000-abcdef"
    d.mkdir()
    for n in ("a.hpscene", "job.json", "status.json"):
        (d / n).write_bytes(b"x")
    order = []
    real = os.unlink

    def record(p, *a, **kw):
        order.append(Path(p).name)
        return real(p, *a, **kw)
    monkeypatch.setattr(tb.os, "unlink", record)
    assert tb.delete_job(d) and not d.exists() and order[0] == "job.json"
    d.mkdir()
    for n in ("a.hpscene", "job.json"):
        (d / n).write_bytes(b"x")

    def refuse(p, *a, **kw):
        if Path(p).name == "job.json":
            raise PermissionError(13, "held")
        return real(p, *a, **kw)
    monkeypatch.setattr(tb.os, "unlink", refuse)
    assert not tb.delete_job(d) and (d / "a.hpscene").exists() and (d / "job.json").exists()


def test_clean_by_job_age_and_job_json_first(root, tmp_path, monkeypatch):
    ib = inbox(root, tmp_path)
    old_final = send(root)
    fresh_final = send(root)
    old_open = send(root)
    young = send(root)
    for jid in (old_final, fresh_final):
        tb.write_json(folder(root, jid) / "status.json", tb.status_doc(jid, "done", text="Baked"))
    at = datetime.now().astimezone()
    p = folder(root, old_final) / "status.json"
    doc = json.loads(p.read_text())
    doc["updated"] = (at - timedelta(days=2)).isoformat(timespec="seconds")
    tb.write_json(p, doc)
    p = folder(root, old_open) / "job.json"
    doc = json.loads(p.read_text())
    doc["created"] = (at - timedelta(days=31)).isoformat(timespec="seconds")
    tb.write_json(p, doc)
    empty = folder(root, "20261130-120000-emptyy")
    empty.mkdir()                                       # no files at all: perhaps a sender writing it now
    os.utime(folder(root, young), (1, 1))               # the folder's own date says nothing (P25)
    order = []
    real = os.unlink
    monkeypatch.setattr(tb.os, "unlink", lambda q, *a, **k: (order.append(Path(q)), real(q, *a, **k))[1])
    assert ib.clean() == 2
    assert not folder(root, old_final).exists() and not folder(root, old_open).exists()
    assert folder(root, fresh_final).exists() and folder(root, young).exists() and empty.exists()
    for jid in (old_final, old_open):                # in each job folder job.json went first
        mine = [q.name for q in order if q.parent.name == jid]
        assert mine and mine[0] == "job.json" and len(mine) >= 2, (jid, mine)


def test_uninstall_deletes_each_job_json_first(root, tmp_path, monkeypatch):
    ib = inbox(root, tmp_path)
    jid = send(root)
    ib.look()
    order = []
    real = os.unlink
    monkeypatch.setattr(tb.os, "unlink", lambda q, *a, **k: (order.append(str(q)), real(q, *a, **k))[1])
    assert tb.uninstall(root)
    in_job = [o for o in order if jid in o]
    assert Path(in_job[0]).name == "job.json"
    assert not (root / "tools" / tb.ME).exists() and (root / "tools" / HP / "toolbox.json").exists()


def test_uninstall_stops_when_a_job_json_is_held(root, tmp_path, monkeypatch):
    ib = inbox(root, tmp_path)
    jid = send(root)
    ib.look()
    real = os.unlink

    def refuse(p, *a, **kw):
        if Path(p).name == "job.json":
            raise PermissionError(13, "held")
        return real(p, *a, **kw)
    monkeypatch.setattr(tb.os, "unlink", refuse)
    assert not tb.uninstall(root)
    assert (folder(root, jid) / "sample-house.hpscene").exists()       # the job is still whole


# ---------------------------------------------------------------------------- point 8: alive.json stays
def test_no_copy_deletes_alive_json(root, tmp_path):
    ib = inbox(root, tmp_path)
    ib.look()
    assert (root / "tools" / tb.ME / "alive.json").is_file()
    assert not hasattr(tb.Inbox, "remove_alive")


# ---------------------------------------------------------------------------- the app's lines (bpy)
def test_the_house_panel_lines_for_the_client_view_and_a_newer_folder(root, tmp_path, monkeypatch):
    pytest.importorskip("bpy")
    from fresing_render.blender import lock
    from fresing_render.blender import toolbox_inbox as ti
    saved = dict(ti._S)
    try:
        ib = ti.use_folder(root, keep=tmp_path / "kept", timer=False)
        jid = send(root)
        was = lock.ON[0]
        lock.ON[0] = True
        assert ti.client_view()
        ti.look()
        assert status(root, jid) is None and ti.held_back() == "Leave the Client view to bake the house waiting"
        assert ti.to_show() and not ti.newer()
        lock.ON[0] = was
        ti.look()
        assert status(root, jid)["state"] == "waiting" and ti.held_back() == ""
        (root / tb.FOLDER_FILE).write_bytes(b'{"format": "toolbox-folder", "version": "0.3"}')
        ib2 = ti.use_folder(root, keep=tmp_path / "kept", timer=False)
        assert ib2 is not ib and ti.newer() == tb.NEWER_TEXT and ti.to_show()
        assert ti.look() == [tb.NEWER_TEXT]
    finally:
        lock.ON[0] = False
        ti._S.clear()
        ti._S.update(saved)


def test_uninstall_leaves_the_jobs_when_the_inbox_cannot_be_listed(root, tmp_path, monkeypatch):
    ib = inbox(root, tmp_path)
    jid = send(root)
    ib.look()
    real = os.scandir

    def refuse(p):
        if Path(p).name == "inbox":
            raise PermissionError(13, "held")
        return real(p)
    monkeypatch.setattr(tb.os, "scandir", refuse)
    assert not tb.uninstall(root)
    assert (folder(root, jid) / "job.json").exists() and (folder(root, jid) / "sample-house.hpscene").exists()
