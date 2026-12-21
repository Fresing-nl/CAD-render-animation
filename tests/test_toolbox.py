"""The Toolbox folder without Blender (task 0217, core/toolbox.py): the manifest, reading a job of the inbox, every kind
of bad job refused with its code, the clear sentence for another version, jobs left by an earlier run, two copies and one
job, a busy app, Not now, cancel.json, the reply (and the result kept when House Planner cannot take it), a write that
Windows refuses tried again, cleaning up without following a link – and everything written passes the pinned checker
of toolbox-format v0.2."""

import json
from datetime import datetime, timedelta
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from fresing_render.core import toolbox as tb

HERE = Path(__file__).parent
PIN = HERE / "data" / "toolbox" / "tbf-v0.2"
SAMPLES = PIN / "samples"
HP = "nl.fresing.house-planner"


# The test jobs are dated 18 Nov 2026 (their ids and ``created``), and the inbox deletes any job 30 days after it was
# made (FORMAT.md 7.4): from 18 Dec 2026 the jobs vanished under the tests (found by task 0762 on 21 Dec). Clean up as on
# the evening they are dated, unless a test gives its own moment (task 0227 did the same for the sample folder's test).
_JOBS_DATED = datetime.fromisoformat("2026-11-18T21:00:00+01:00").timestamp()


@pytest.fixture(autouse=True)
def _clean_as_on_the_jobs_day(monkeypatch):
    clean = tb.Inbox.clean
    monkeypatch.setattr(tb.Inbox, "clean", lambda self, at=None: clean(self, _JOBS_DATED if at is None else at))
HOUSE = HERE / "data" / "house" / "hsf-v1.0.2" / "samples" / "sample-house.hpscene"


def checker():
    """The pinned tag's checker (needs jsonschema): ``check(path) -> Report``."""
    pytest.importorskip("jsonschema")
    saved = {k: sys.modules.pop(k) for k in list(sys.modules) if k == "tbf" or k.startswith("tbf.")}
    sys.path.insert(0, str(PIN))
    try:
        import tbf.check as chk
        return chk.check
    finally:
        sys.path.remove(str(PIN))
        for k in [k for k in sys.modules if k == "tbf" or k.startswith("tbf.")]:
            sys.modules[f"_pinned_{k}"] = sys.modules.pop(k)
        sys.modules.update(saved)


def errors(root: Path) -> list[str]:
    """The checker's errors – none filtered since 0.2 (P30: a final job's files may be deleted at once; the v0.1
    checker asked for them, task 0437 dropped the filter)."""
    return list(checker()(root).errors)


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


@pytest.fixture
def root(tmp_path):
    """A Toolbox folder in a path with a space and an accent, with House Planner's sample manifest."""
    r = tmp_path / "Tool box é" / "Toolbox"
    (r / "tools" / HP).mkdir(parents=True)
    shutil.copyfile(SAMPLES / "Toolbox" / "tools" / HP / "toolbox.json", r / "tools" / HP / "toolbox.json")
    return r


def inbox(root, tmp_path, clock=None, start=True):
    ib = tb.Inbox(root, "0.2.271", "/opt/Fresing Render/blender-launcher", ["--app-template", "fresing_render"],
                  keep_dir=tmp_path / "kept", clock=clock or Clock())
    if start:
        ib.start()
    return ib


def send(root, files=(HOUSE,), action="bake-house", **kw):
    kw.setdefault("ret", "import-bake")
    return tb.send(root, HP, tb.ME, action, [Path(f) for f in files], title="Sample house – version 3", **kw)


def status(root, jid):
    return json.loads((root / "tools" / tb.ME / "inbox" / jid / "status.json").read_text("utf-8"))


def make_job(root, jid="20261118-120000-abcdef", files=(("sample-house.hpscene", HOUSE),), **over):
    """A job written by hand (to break it on purpose)."""
    d = root / "tools" / tb.ME / "inbox" / jid
    d.mkdir(parents=True)
    listed = []
    for name, src in files:
        shutil.copyfile(src, d / name)
        listed.append({"name": name, "type": "hpscene", "size": os.path.getsize(src)})
    doc = {"format": "toolbox-job", "version": tb.VERSION, "job": jid, "created": "2026-11-18T12:00:00+01:00", "from": HP,
           "to": tb.ME, "action": "bake-house", "files": listed, "return": "import-bake", "title": "A house"}
    doc.update(over)
    (d / "job.json").write_text(json.dumps({k: v for k, v in doc.items() if v is not None}), "utf-8")
    return d


# ---------------------------------------------------------------------------

def test_samples_read_and_the_manifest_passes_the_checker(root, tmp_path):
    for p, kind in ((SAMPLES / "Toolbox" / "tools" / tb.ME / "toolbox.json", "tool"),
                    (SAMPLES / "Toolbox" / "tools" / tb.ME / "alive.json", "alive"),
                    (SAMPLES / "Toolbox" / "toolbox-folder.json", "folder")):
        assert tb.read_doc(p, kind)["version"] == "0.2"
    ours = tb.manifest("0.2.271", "C:/Users/a b/AppData/Local/FresingRender/Fresing Render.exe")
    sample = json.loads((SAMPLES / "Toolbox" / "tools" / tb.ME / "toolbox.json").read_text("utf-8"))
    assert ours["actions"] == sample["actions"] and ours["id"] == sample["id"]
    ib = inbox(root, tmp_path)
    assert ib.start() and ib.problem == ""
    assert (root / "toolbox-folder.json").is_file()
    ib.write_alive()
    assert errors(root) == []
    doc = tb.read_doc(root / "tools" / tb.ME / "toolbox.json", "tool")
    assert doc["start"]["program"] == "/opt/Fresing Render/blender-launcher" and doc["app_version"] == "0.2.271"


def test_the_sample_folders_jobs_are_taken_up_as_the_format_says(tmp_path, monkeypatch):
    # the inbox deletes a job a day after its status became final (FORMAT.md 7.4): look at the sample as on the
    # evening it was made, not today (task 0227: from 19 Nov 2026 20:15 on this test failed with the real clock)
    from datetime import datetime
    made = datetime.fromisoformat("2026-11-18T21:00:00+01:00").timestamp()
    clean = tb.Inbox.clean
    monkeypatch.setattr(tb.Inbox, "clean", lambda self, at=None: clean(self, made if at is None else at))
    root = tmp_path / "Toolbox"
    shutil.copytree(SAMPLES / "Toolbox", root)
    ib = inbox(root, tmp_path)
    ib.look()
    # the sample's second job was "working" with a cancel.json when the "earlier run" closed: cancelled now
    assert status(root, "20261118-203000-c81e55")["state"] == "cancelled"
    assert status(root, "20261118-195100-9f3c2a")["state"] == "done"        # final: left as it is
    assert ib.jobs == {}
    ib.clean(made + 2 * tb.DAY)                                               # a day after final: deleted
    assert not (root / "tools" / tb.ME / "inbox" / "20261118-195100-9f3c2a").exists()


def test_a_house_arrives_waits_and_is_answered(root, tmp_path):
    clock = Clock()
    ib = inbox(root, tmp_path, clock)
    jid = send(root)
    events = ib.look()
    assert events and "From House Planner: Sample house – version 3" in events[0]
    st = status(root, jid)
    assert st["state"] == "waiting" and st["text"] == "Waiting for you in Fresing Render: press Bake now"
    assert ib.begin(jid, "Importing the house") == ""
    assert status(root, jid)["state"] == "working"
    clock.t += 0.5
    assert not ib.progress(jid, 0.3, "Baking summer noon")           # at most once a second
    clock.t += 1.0
    assert ib.progress(jid, 0.4, "Baking summer noon (3 of 8)")
    assert status(root, jid)["fraction"] == 0.4
    bake = tmp_path / "Sample house.hpbake"
    shutil.copyfile(SAMPLES / "files" / "sample-house.hpbake", bake)
    rid, text = ib.reply(jid, [bake], "Baked 4 moments")
    st = status(root, jid)
    assert st["state"] == "done" and st["reply"] == rid and text.endswith("sent back to House Planner")
    reply = json.loads((root / "tools" / HP / "inbox" / rid / "job.json").read_text("utf-8"))
    assert reply["action"] == "import-bake" and reply["reply_to"] == {"tool": tb.ME, "job": jid}
    assert reply["title"] == "Sample house – version 3" and "return" not in reply
    assert sorted(os.listdir(root / "tools" / tb.ME / "inbox" / jid)) == ["job.json", "status.json"]
    assert not (tmp_path / "kept").exists()                       # no copy kept: the reply job is the result
    assert errors(root) == []


def test_no_house_planner_manifest_keeps_the_bake_and_says_where(root, tmp_path):
    ib = inbox(root, tmp_path)
    jid = send(root)
    ib.look()
    ib.begin(jid, "Importing")
    shutil.rmtree(root / "tools" / HP)
    bake = tmp_path / "Sample house.hpbake"
    shutil.copyfile(SAMPLES / "files" / "sample-house.hpbake", bake)
    rid, text = ib.reply(jid, [bake], "Baked 1 moment")
    kept = tmp_path / "kept" / "Sample house.hpbake"
    assert rid is None and kept.is_file()
    st = status(root, jid)
    assert st["state"] == "done" and "reply" not in st and str(kept) in st["text"]


@pytest.mark.parametrize("case, code", [
    ("unknown-action", "unknown-action"), ("wrong-type", "wrong-type"), ("zip-renamed", "wrong-type"),
    ("reserved-name", "bad-job"), ("path-in-name", "bad-job"), ("too-big", "bad-job"), ("wrong-to", "bad-job"),
    ("id-not-folder", "bad-job"), ("unknown-field", "bad-job"), ("link", "bad-job"),
    ("not-json", "bad-job"), ("from-is-to", "bad-job"), ("job-json-folder", "bad-job"), ("size-too-big", "bad-job"),
    ("name-too-long", "bad-job")])
def test_bad_jobs_are_refused_with_their_code(root, tmp_path, case, code):
    jid = "20261118-120000-abcdef"
    if case == "unknown-action":
        d = make_job(root, action="render-movie")
    elif case == "wrong-type":                                        # a STEP file sent as a house
        d = make_job(root, files=(("sample-house.hpscene", SAMPLES / "files" / "sample-part.step"),))
    elif case == "zip-renamed":
        d = make_job(root, files=(("sample-house.hpscene", SAMPLES / "files" / "sample-archive.zip"),))
    elif case == "reserved-name":
        d = make_job(root, files=(("CON.hpscene", HOUSE),))
    elif case == "path-in-name":
        d = make_job(root)
        doc = json.loads((d / "job.json").read_text())
        doc["files"][0]["name"] = "../sample-house.hpscene"
        (d / "job.json").write_text(json.dumps(doc))
    elif case == "too-big":
        d = make_job(root)
        with open(d / "sample-house.hpscene", "ab") as fh:
            fh.write(b"0")
    elif case == "wrong-to":
        d = make_job(root, to="nl.fresing.other")
    elif case == "id-not-folder":
        d = make_job(root, job="20261118-120000-ffffff")
    elif case == "unknown-field":
        d = make_job(root, priority="high")
    elif case == "size-too-big":                 # toolbox-format 0.1.1: no file has this size – refused at once,
        d = make_job(root)                           # not after a minute as "not complete yet"
        doc = json.loads((d / "job.json").read_text())
        doc["files"][0]["size"] = 2**53
        (d / "job.json").write_text(json.dumps(doc))
    elif case == "name-too-long":                # 0.1.1: a name of 120 characters the PC cannot hold (here 338 bytes)
        d = make_job(root)
        doc = json.loads((d / "job.json").read_text())
        doc["files"][0]["name"] = "\u20ac" * 110 + ".hpscene"
        (d / "job.json").write_text(json.dumps(doc))
    elif case == "link":
        d = make_job(root)
        os.remove(d / "sample-house.hpscene")
        os.symlink(HOUSE, d / "sample-house.hpscene")
    elif case == "not-json":
        d = make_job(root)
        (d / "job.json").write_text('{"format": "toolbox-job",')
    elif case == "from-is-to":
        d = make_job(root, **{"from": tb.ME})
    else:
        d = make_job(root)
        os.remove(d / "job.json")
        (d / "job.json").mkdir()
    ib = inbox(root, tmp_path)
    ib.look()
    st = status(root, jid)
    assert st["state"] == "failed" and st["code"] == code, st
    assert ib.jobs == {} and ib.notes and "refused" in ib.notes[-1]
    assert d.is_dir() and HOUSE.is_file()                        # nothing outside the job folder was touched


def test_a_key_written_twice_the_last_counts(root, tmp_path):
    """toolbox-format 0.1.1: a reader takes a key written twice as JavaScript does – the last counts (FORMAT.md 3.4;
    only the checker refuses it). Before, Fresing Render refused such a job that House Planner's own code reads."""
    d = make_job(root)
    text = (d / "job.json").read_text()
    (d / "job.json").write_text(text[:-1] + ', "title": "Twice"}')
    ib = inbox(root, tmp_path)
    ib.look()
    assert status(root, d.name)["state"] == "waiting"
    assert ib.jobs[d.name].title == "Twice"


def test_a_newer_version_is_refused_with_the_clear_sentence(root, tmp_path):
    make_job(root, version="0.3")
    ib = inbox(root, tmp_path)
    ib.look()
    st = status(root, "20261118-120000-abcdef")
    assert st["state"] == "failed" and st["code"] == "bad-job"
    assert st["text"] == ("This job was written by a newer tool (toolbox format 0.3). Update Fresing Render to read "
                          "it.")


def test_a_01_job_left_in_the_inbox_ends_bad_job_another_version(root, tmp_path):
    """Task 0437: a 0.2 tool reads no 0.1 file (FORMAT.md 3.5) – House Planner and Fresing Render move together."""
    make_job(root, version="0.1")
    ib = inbox(root, tmp_path)
    ib.look()
    st = status(root, "20261118-120000-abcdef")
    assert st["state"] == "failed" and st["code"] == "bad-job"
    assert "older tool (toolbox format 0.1)" in st["text"] and "Update the tool that sent it" in st["text"]

def test_a_short_or_missing_file_is_bad_job_at_once(root, tmp_path):
    """0.2 P20: job.json is written last, so a file that is short or missing never comes – no minute's wait."""
    d = make_job(root)
    data = (d / "sample-house.hpscene").read_bytes()
    (d / "sample-house.hpscene").write_bytes(data[:100])
    d2 = make_job(root, jid="20261118-120000-bbbbbb")
    (d2 / "sample-house.hpscene").unlink()
    ib = inbox(root, tmp_path)
    ib.look()
    st = status(root, d.name)
    assert st["state"] == "failed" and st["code"] == "bad-job" and "job.json says" in st["text"]
    st = status(root, d2.name)
    assert st["state"] == "failed" and st["code"] == "bad-job" and "missing" in st["text"]
    assert not hasattr(tb, "SHORT_WAIT") and not hasattr(tb, "NotReady")

def old_status(d, state, minutes=6.0, **kw):
    """A status written ``minutes`` ago: one that nobody holds once it is more than 5 minutes old (FORMAT.md 6.3)."""
    doc = tb.status_doc(d.name, state, **kw)
    at = datetime.now().astimezone() - timedelta(minutes=minutes)
    doc["updated"] = at.isoformat(timespec="seconds")
    tb.write_json(d / "status.json", doc)
    return doc


def test_jobs_left_by_an_earlier_run(root, tmp_path):
    a = make_job(root, jid="20261118-120000-aaaaaa")
    b = make_job(root, jid="20261118-120000-bbbbbb")
    c = make_job(root, jid="20261118-120000-cccccc")
    d = make_job(root, jid="20261118-120000-dddddd")
    old_status(a, "waiting", text="Waiting for you")
    old_status(b, "working", fraction=0.5, text="Baking")
    tb.write_json(c / "status.json", tb.status_doc(c.name, "waiting", text="Waiting for you"))   # fresh: held
    old_status(d, "waiting", minutes=4.5, text="Waiting for you")                                # not 5 min yet
    ib = inbox(root, tmp_path)
    ib.look()
    assert list(ib.jobs) == [a.name]                            # asked again
    assert status(root, a.name)["state"] == "waiting" and not (a / tb.TAKE_UP_LOCK).exists()
    st = status(root, b.name)
    assert st["state"] == "failed" and st["code"] == "error" and st["text"] == tb.CLOSED_TEXT
    assert status(root, c.name)["state"] == "waiting" and status(root, d.name)["state"] == "waiting"
    assert [f.name for f, _ in ib.unfinished()] == []           # (c and d are not left: another copy may hold them)

def test_two_copies_one_job(root, tmp_path):
    one, two = inbox(root, tmp_path), inbox(root, tmp_path)
    one.start()
    two.start()
    jid = send(root)
    one.look()
    two.look()
    assert jid in one.jobs and jid not in two.jobs
    # a copy started while another one holds the job leaves it alone: its status is fresh (FORMAT.md 6.3)
    three = inbox(root, tmp_path)
    three.look()
    assert jid not in three.jobs
    assert one.begin(jid, "Importing") == ""
    assert three.begin(jid, "Importing") == "This job is no longer there"
    # once its status is 5 minutes old (the copy was closed), a later copy takes up what was left
    st = status(root, jid)
    old_status(root / "tools" / tb.ME / "inbox" / jid, st["state"], fraction=st.get("fraction"), text=st["text"])
    four = inbox(root, tmp_path)
    four.look()
    assert status(root, jid)["state"] == "failed" and status(root, jid)["code"] == "error"


def test_take_up_lets_only_one_copy_win(root, tmp_path, monkeypatch):
    """The worst order of steps (0.2, Things learned): two copies read the same left status; the one that makes
    .taking-up first writes; the other finds the lock, or a status that changed, and writes nothing."""
    d = make_job(root)
    old_status(d, "waiting", text="Waiting for you")
    a, b = inbox(root, tmp_path), inbox(root, tmp_path)
    (d / tb.TAKE_UP_LOCK).write_bytes(b"")                     # b is in the middle of its take-up
    assert not a.take_up(d.name, "waiting", text="a")
    assert status(root, d.name).get("text") == "Waiting for you"
    (d / tb.TAKE_UP_LOCK).unlink()
    seen = (d / "status.json").read_bytes()
    real = tb.write_json

    def other_copy_first(path, doc):                           # b writes between a's two reads
        if path.name == "status.json" and path.read_bytes() == seen:
            real(path, tb.status_doc(d.name, "waiting", text="b"))
            raise OSError("too late")
        return real(path, doc)
    monkeypatch.setattr(tb, "write_json", other_copy_first)
    orig_read = Path.read_bytes
    calls = {"n": 0}

    def read_twice(self):                                      # a's second read sees b's status
        data = orig_read(self)
        if self.name == "status.json" and self.parent == d:
            calls["n"] += 1
            if calls["n"] == 2:
                real(self, tb.status_doc(d.name, "waiting", text="b"))
                return orig_read(self)
        return data
    monkeypatch.setattr(Path, "read_bytes", read_twice)
    assert not a.take_up(d.name, "waiting", text="a")
    monkeypatch.undo()
    assert status(root, d.name)["text"] == "b" and not (d / tb.TAKE_UP_LOCK).exists()
    # a lock left by a crash (older than a minute) goes; the next look takes the job up
    old_status(d, "waiting", text="Waiting for you")
    (d / tb.TAKE_UP_LOCK).write_bytes(b"")
    os.utime(d / tb.TAKE_UP_LOCK, (1, 1))
    assert not a.take_up(d.name, "waiting", text="a") and not (d / tb.TAKE_UP_LOCK).exists()
    assert a.take_up(d.name, "waiting", text="a") and status(root, d.name)["text"] == "a"

def test_a_busy_app_keeps_the_job_waiting(root, tmp_path):
    ib = inbox(root, tmp_path)
    jid = send(root)
    ib.look(busy="Web 3D export")
    st = status(root, jid)
    assert st["state"] == "waiting" and st["text"] == "Fresing Render is busy (Web 3D export); the house waits"
    ib.look()
    assert status(root, jid)["text"] == "Waiting for you in Fresing Render: press Bake now"


def test_not_now_and_cancel(root, tmp_path):
    ib = inbox(root, tmp_path)
    a, b, c = send(root), send(root), send(root)
    ib.look()
    ib.not_now(a)
    assert status(root, a) | {"updated": 0} == status(root, a) | {"updated": 0}
    assert status(root, a)["state"] == "cancelled" and status(root, a)["text"] == "You said not now in Fresing Render"
    tb.write_json(root / "tools" / tb.ME / "inbox" / b / "cancel.json",
                  {"format": "toolbox-cancel", "version": tb.VERSION, "job": b, "asked": tb.now()})
    ib.look()
    assert status(root, b)["state"] == "cancelled" and b not in ib.jobs           # while waiting
    ib.begin(c, "Baking")
    tb.write_json(root / "tools" / tb.ME / "inbox" / c / "cancel.json",
                  {"format": "toolbox-cancel", "version": tb.VERSION, "job": c, "asked": tb.now()})
    ib.look()
    assert ib.jobs[c].cancel_asked and status(root, c)["state"] == "working"      # the app stops the bake
    ib.finish(c, "cancelled", "Cancelled by House Planner; nothing was sent")
    assert status(root, c)["state"] == "cancelled"
    assert errors(root) == []


def test_a_status_write_windows_refuses_is_tried_again(root, tmp_path, monkeypatch):
    ib = inbox(root, tmp_path)
    jid = send(root)
    ib.look()
    real = os.replace
    refuse = {"on": True}

    def replace(a, b):
        if refuse["on"] and str(b).endswith("status.json"):
            raise PermissionError(13, "The process cannot access the file because it is being used by another process")
        return real(a, b)

    monkeypatch.setattr(os, "replace", replace)
    assert ib.begin(jid, "Importing the house") == ""             # no crash; the write waits
    assert status(root, jid)["state"] == "waiting"
    assert not [p for p in (root / "tools" / tb.ME / "inbox" / jid).iterdir() if p.name.endswith(".tmp")]
    ib.look()
    assert status(root, jid)["state"] == "waiting"                # still refused
    refuse["on"] = False
    ib.look()
    assert status(root, jid)["state"] == "working"


def test_clean_up_after_a_day_never_through_a_link(root, tmp_path):
    ib = inbox(root, tmp_path)
    jid = send(root)
    ib.look()
    ib.not_now(jid)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "precious.txt").write_text("keep me")
    link = root / "tools" / tb.ME / "inbox" / "20261118-120000-linked"
    os.symlink(outside, link, target_is_directory=True)
    assert ib.clean() == 0                                         # not yet a day
    old = os.path.getmtime(outside)
    assert ib.clean(at=tb.time.time() + 2 * tb.DAY) == 1
    assert not (root / "tools" / tb.ME / "inbox" / jid).exists()
    assert (outside / "precious.txt").read_text() == "keep me" and os.path.islink(link)
    assert ib.clean(at=tb.time.time() + 40 * tb.DAY) == 0 and (outside / "precious.txt").exists()
    assert os.path.getmtime(outside) == old


def test_alive_json_is_never_deleted(root, tmp_path):
    """0.2 P22 / 6.4: a tool that may run as several copies leaves alive.json when it closes (task 0437 point 8)."""
    one, two = inbox(root, tmp_path), inbox(root, tmp_path)
    one.write_alive()
    two.write_alive()
    assert tb.read_doc(root / "tools" / tb.ME / "alive.json", "alive")["version"] == "0.2"
    assert not hasattr(one, "remove_alive")
    src = (Path(tb.__file__).parent.parent / "blender" / "toolbox_inbox.py").read_text("utf-8")
    assert "remove_alive" not in src and "atexit" not in src

def test_install_and_uninstall_touch_only_our_folder(root, tmp_path):
    tb.install(root, "0.2.271", "C:/x/Fresing Render.exe")
    assert tb.read_doc(root / "tools" / tb.ME / "toolbox.json", "tool")["start"]["program"] == "C:/x/Fresing Render.exe"
    tb.install(root, "0.3.0")                                     # an update writes it again
    assert tb.read_doc(root / "tools" / tb.ME / "toolbox.json", "tool")["app_version"] == "0.3.0"
    assert tb.uninstall(root)
    assert not (root / "tools" / tb.ME).exists()
    assert (root / "tools" / HP / "toolbox.json").is_file() and (root / "toolbox-folder.json").is_file()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("x")
    os.symlink(outside, root / "tools" / tb.ME, target_is_directory=True)
    assert not tb.uninstall(root) and (outside / "keep.txt").exists()


def test_a_folder_that_cannot_be_made_leaves_the_app_as_it_was(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("not a folder")
    ib = tb.Inbox(blocker / "Toolbox", "0.2.271", keep_dir=tmp_path / "kept")
    assert not ib.start() and "cannot be used" in ib.problem
    assert ib.look() == []                                        # and the look does not raise


def test_the_toolbox_home(monkeypatch, tmp_path):
    monkeypatch.setenv("TOOLBOX_HOME", str(tmp_path / "x"))
    assert tb.home() == tmp_path / "x"
    monkeypatch.delenv("TOOLBOX_HOME")
    assert tb.home().name == "Toolbox"


def test_send_refuses_what_the_receiver_does_not_take(root, tmp_path):
    with pytest.raises(ValueError):
        tb.send(root, tb.ME, HP, "import-bake", [SAMPLES / "files" / "sample-part.step"])
    with pytest.raises(ValueError):
        tb.send(root, tb.ME, "nl.fresing.nobody", "x", [SAMPLES / "files" / "sample-house.hpbake"])
    assert not (root / "tools" / HP / "inbox").exists() or not os.listdir(root / "tools" / HP / "inbox")
    z = tmp_path / "a.hpbake"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("x.txt", "not a bake")
    with pytest.raises(ValueError):
        tb.send(root, tb.ME, HP, "import-bake", [z])


def test_the_send_helper_plays_house_planner(root, tmp_path, monkeypatch, capsys):
    sys.path.insert(0, str(HERE.parent / "tools"))
    try:
        import toolbox_send
    finally:
        sys.path.remove(str(HERE.parent / "tools"))
    monkeypatch.setenv("TOOLBOX_HOME", str(root))
    assert toolbox_send.main([str(HOUSE)]) == 1                   # Fresing Render has not made its folder yet
    ib = inbox(root, tmp_path)
    shutil.rmtree(root / "tools" / HP)                            # House Planner's manifest: written by the helper
    assert toolbox_send.main([str(HOUSE), "--title", "My house"]) == 0
    ib.look()
    assert [j.title for j in ib.jobs.values()] == ["My house"]
    assert toolbox_send.main(["--status"]) == 0
    assert "My house: waiting" in capsys.readouterr().out
    assert errors(root) == []


def test_the_installer_files_are_plain_ascii():
    """Windows PowerShell 5.1 reads a .ps1 without a byte-order mark as the PC's code page: a dash "–" in the
    uninstaller became "â€“", whose last byte is a typographic quote PowerShell ends a string at – the whole
    uninstaller failed to parse on GitHub's Windows (task 0217). The installer's files stay plain ASCII."""
    for p in sorted((HERE.parent / "installer").iterdir()):
        if p.suffix.lower() in (".ps1", ".bat"):
            data = p.read_bytes()
            bad = [i for i, b in enumerate(data) if b > 127]
            assert not bad, f"{p.name}: a non-ASCII byte at {bad[0]}: {data[max(0, bad[0] - 40):bad[0] + 10]!r}"


# task 0245: tools/ci_toolbox_w2w3.py – the Windows checks W2 (junctions) and W3 (status.json replaced while read) –
# for a few seconds here, with symbolic links in place of junctions (Linux never refuses a replace). GitHub's Windows
# job runs it for 40 s with the installed Blender's own Python (tools/ci_windows_install.ps1, part A).
W2W3_TOOL = Path(__file__).resolve().parent.parent / "tools" / "ci_toolbox_w2w3.py"


def test_w2_w3_pass_and_report_their_numbers(tmp_path):
    r = subprocess.run([sys.executable, str(W2W3_TOOL), str(tmp_path / "w é"), "--seconds", "3", "--label", "test"],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    last = [ln for ln in r.stdout.splitlines() if ln.startswith("W2W3 ")][-1]
    info = json.loads(last[5:])
    assert info["failed"] == [] and info["label"] == "test"
    assert info["w3"]["reader"]["reads"] > 0 and info["w3"]["reader"]["not_whole"] == 0
    assert "W2 a junction in place of a job's file: bad-job" in r.stdout
