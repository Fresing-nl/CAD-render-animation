"""Task 0945: the render server loses no picture and sends no other. What cannot be read is no broken run, "Saved" is only said
of a file that is here, a render that could not be deleted is said and tried again, and 100 films with a random fault each.

The faults come from ``FAULTS``: a module Python loads in every program of the test (server, its Blenders, sender), which
refuses to read, write or delete what a list on the disk names – the same for every user and on every system."""

import hashlib
import json
import os
import random
import re
import shutil
import signal
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

import render_farm as RF
from render_farm import frames, job, make_queue, png, send, status, until
from test_render_server_break import FM, P, SH, ST, film_in, give, lie, the_farm

sys.path.insert(0, RF.SERVER)
import sender as SE  # noqa: E402

SPLIT_FROM = "test_render_server"
ALL = list(range(1, RF.N + 1))
FAULTS = r'''
import builtins, errno, io, json, os
_open, _os = builtins.open, {n: getattr(os, n) for n in ("remove", "unlink", "rmdir", "replace")}
def _rows():
    try:
        with _open(os.environ["TEST_FAULTS"], encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return []
def _look(what, path):
    if not isinstance(path, (str, bytes, os.PathLike)):
        return
    path = os.fsdecode(path).replace(os.sep, "/")
    for op, part in _rows():
        if op == what and part in path:
            no = errno.ENOSPC if op == "write" else errno.EACCES
            raise OSError(no, os.strerror(no), path)
def _new(path, mode="r", *a, **k):
    _look("write" if set(mode) & set("wax+") else "read", path)
    return _open(path, mode, *a, **k)
builtins.open = io.open = _new
def _del(name):
    def do(path, *a, **k):
        _look("delete", path)
        return _os[name](path, *a, **k)
    return do
os.remove, os.unlink, os.rmdir = _del("remove"), _del("unlink"), _del("rmdir")
'''


class Place:
    """One server, one queue folder and what goes wrong there."""

    def __init__(self, tmp, cards=2, **env):
        self.tmp = tmp
        tmp.mkdir(exist_ok=True)
        (tmp / "py").mkdir()
        (tmp / "py" / "sitecustomize.py").write_text(FAULTS)
        self.list = tmp / "faults.json"
        self.env = {"PYTHONPATH": str(tmp / "py"), "TEST_FAULTS": str(self.list), "FRESING_SERVER_AGAIN": "0.3", **env}
        self.farm = Farm(tmp, self.env, cards)
        self.state = self.farm.state_file(tmp)

    def faults(self, *rows):
        tmp = str(self.list) + ".new"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(rows, fh)
        os.replace(tmp, self.list)

    def send(self, q, lack="20", **kw):
        return send(self.state, q, **{"FRESING_SENDER_LACK": lack, **self.env, **kw})

    def end(self):
        self.faults()
        self.farm.off()
        self.farm.log.close()


class Farm(RF.Farm):
    def __init__(self, tmp, env, cards):
        self.env = env
        super().__init__(tmp, cards=cards, users=("anna",))

    def on(self):
        import subprocess
        self.p = subprocess.Popen([sys.executable, "-u", os.path.join(RF.SERVER, "receiver.py"), "--root", self.root,
                                   "--cards", str(self.cards), "--apps", str(self.apps), "--port", str(self.port),
                                   "--keep-free", "0"], stdout=subprocess.PIPE, stderr=self.log, text=True,
                                  env=dict(os.environ, **self.env))
        line = self.p.stdout.readline()
        while line and not line.startswith("Fresing Render server"):          # (what it says about a run it cannot read)
            line = self.p.stdout.readline()
        self.port = int(line.split("port ")[1].split(",")[0])


@pytest.fixture
def place(tmp_path):
    p = Place(tmp_path)
    yield p
    p.end()


def whole(tmp, jid="job1"):
    """Every picture of the film is here, byte for byte."""
    d = tmp / "out" / f"film_{jid}"
    return frames(tmp, jid) == ALL and all((d / f"frame_{f:04d}.png").read_bytes() == png(f) for f in ALL)


def over(p, most=60):
    p.wait(most)


# =====================================================================================================================
# 5: a list that cannot be read now
# =====================================================================================================================


def denied(monkeypatch, *parts, exc=PermissionError):
    """This process may not read files whose path holds one of ``parts``."""
    import builtins
    real, on = builtins.open, [True]

    def look(path, *a, **k):
        if on[0] and isinstance(path, str) and any(x in path.replace(os.sep, "/") for x in parts):
            raise exc(13, "Permission denied", path)
        return real(path, *a, **k)
    monkeypatch.setattr(builtins, "open", look)
    return on


def test_a_run_whose_list_cannot_be_read_now_stays(tmp_path, monkeypatch):
    F = the_farm(tmp_path)
    rid = give(F)
    run = F.runs[("anna", rid)]
    film_in(run)
    run.end()
    on = denied(monkeypatch, "manifest.json")
    F2 = the_farm(tmp_path)
    assert ("anna", rid) not in F2.runs and ("anna", rid) in F2.unread
    F2.sweep()
    F2.tidy()
    assert len([n for n in os.listdir(run.path("out", "job1", "film_job1")) if n.endswith(".png")]) == 5
    on[0] = False
    F2.sweep()                                                 # tried again
    assert not F2.unread and len(F2.runs[("anna", rid)].ready()) == 6


def test_a_damaged_list_keeps_its_pictures_even_after_the_cache_expires(tmp_path):
    F = the_farm(tmp_path)
    rid = give(F)
    run = F.runs[("anna", rid)]
    film_in(run)
    with open(run.path("manifest.json"), "w") as fh:
        fh.write("{")
    F2 = the_farm(tmp_path)
    F2.tidy()
    assert os.path.exists(run.path("out", "job1", "film_job1", "frame_0001.png"))
    F2.unread[("anna", rid)] -= 8 * FM.DAY
    F2.tidy()
    assert os.path.exists(run.path("out", "job1", "film_job1", "frame_0001.png")) and F2.unread


def test_a_user_whose_folder_cannot_be_read_does_not_stop_the_server(tmp_path, monkeypatch):
    F = the_farm(tmp_path)
    a, b = give(F), give(F, user="bert")
    real, on = os.listdir, [True]

    def look(path="."):
        if on[0] and "anna" in str(path):
            raise PermissionError(13, "Permission denied")
        return real(path)
    monkeypatch.setattr(os, "listdir", look)
    F2 = the_farm(tmp_path)
    assert list(F2.runs) == [("bert", b)]
    on[0] = False
    F2.sweep()
    assert set(F2.runs) == {("anna", a), ("bert", b)}


def test_a_run_that_was_started_again_meanwhile_does_not_render_twice(tmp_path, monkeypatch):
    F = the_farm(tmp_path)
    old = give(F)
    on = denied(monkeypatch, old + "/manifest.json")
    F2 = the_farm(tmp_path)
    new = give(F2)
    on[0] = False
    F2.sweep()
    assert F2.runs[("anna", old)].asked() and not F2.runs[("anna", new)].asked()


def test_an_empty_note_after_a_power_cut_is_not_done(tmp_path):
    F = the_farm(tmp_path)
    run = F.runs[("anna", give(F))]
    open(run.path("claims", "done_job1.json"), "w").close()
    F2 = the_farm(tmp_path)
    assert next(iter(F2.runs.values())).undone()


def test_the_server_cannot_read_the_list_for_a_while_the_film_comes(place, tmp_path):
    q = make_queue(tmp_path, tell={"slow": 0.1})
    p = place.send(q)
    until(lambda: len(frames(tmp_path)) >= 3)
    place.farm.off()
    place.faults(["read", "manifest.json"])
    place.farm.on()
    time.sleep(1.0)
    assert len(place.farm.runs()) == 1
    place.faults()
    over(p)
    assert job(q)["status"] == "DONE" and whole(tmp_path) and place.farm.runs() == []


# =====================================================================================================================
# 6: "Saved" only when it is here
# =====================================================================================================================


def made_there(place, tmp_path, rows, **kw):
    """The reviewer's order: the sender ends after two frames, the server makes the rest, ``rows`` go wrong, it comes back."""
    q = make_queue(tmp_path, tell={"slow": 0.1}, **kw)
    p = place.send(q)
    until(lambda: len(frames(tmp_path)) >= 2)
    p.send_signal(signal.SIGKILL if os.name != "nt" else signal.SIGTERM)
    p.wait()
    run = place.farm.runs()[0]
    until(lambda: os.path.exists(os.path.join(run, "over.json")))
    place.faults(*rows)
    return q


def test_a_video_the_server_cannot_read_is_not_saved(place, tmp_path):
    q = made_there(place, tmp_path, [["read", "film_job1.mp4"]])
    over(place.send(q, lack="1"))
    j = job(q)
    assert j["status"] == "FAILED" and "film_job1.mp4" in j["message"] and "Saved" not in j["message"], j
    assert whole(tmp_path) and len(place.farm.runs()) == 1                    # it stays there
    place.faults()
    shutil.move(q, q + " before")
    q = make_queue(tmp_path)                                                   # Render again
    over(place.send(q))
    assert job(q)["status"] == "DONE" and (tmp_path / "out" / "film_job1.mp4").read_bytes() == b"video"
    assert place.farm.runs() == []


def test_a_video_that_can_be_read_again_soon_is_waited_for(place, tmp_path):
    q = made_there(place, tmp_path, [["read", "film_job1.mp4"]])
    p = place.send(q)
    until(lambda: "cannot give film_job1.mp4 yet" in job(q)["message"])
    assert job(q)["status"] == "RUNNING"
    place.faults()
    over(p)
    assert job(q)["status"] == "DONE" and (tmp_path / "out" / "film_job1.mp4").read_bytes() == b"video"


def test_a_picture_the_server_cannot_read_is_named(place, tmp_path):
    q = made_there(place, tmp_path, [["read", f"frame_{n:04d}.png"] for n in (7, 8, 10)])
    here = frames(tmp_path)
    over(place.send(q, lack="1"))
    j = job(q)
    gone = [f for f in ALL if f not in frames(tmp_path)]
    assert set(gone) <= {7, 8, 10} and (gone or len(here) == RF.N)
    assert j["status"] == "FAILED" and f"pictures {SE.number_words(gone)}" in j["message"], j
    assert len(place.farm.runs()) == 1


def test_which_folder_is_the_films_cannot_be_read(place, tmp_path):
    """0990b: keep the old film private. The new film waits until the server can read its folder again."""
    old = tmp_path / "out" / "older_job1"
    old.mkdir(parents=True)
    (old / "fingerprint.txt").write_text("another film\n")
    for f in (1, 2):
        (old / f"frame_{f:04d}.png").write_bytes(png(90 + f))
    q = made_there(place, tmp_path, [["read", "frames_job1.json"]])
    assert not any(d.endswith("older_job1") for d, _s, _n in os.walk(place.farm.runs()[0]))
    (old / "frame_0001.png").write_bytes(b"mine")
    os.remove(old / "frame_0002.png")
    p = place.send(q)
    until(lambda: "cannot give" in job(q)["message"] and "picture" in job(q)["message"])
    assert job(q)["status"] == "RUNNING"
    assert sorted(x.name for x in old.iterdir()) == ["fingerprint.txt", "frame_0001.png"]
    place.faults()
    over(p)
    assert job(q)["status"] == "DONE" and whole(tmp_path) and place.farm.runs() == []
    assert sorted(x.name for x in old.iterdir()) == ["fingerprint.txt", "frame_0001.png"]
    assert (old / "frame_0001.png").read_bytes() == b"mine"


def test_how_it_ended_cannot_be_read(place, tmp_path):
    q = made_there(place, tmp_path, [["read", "done_job1.json"]])
    p = place.send(q)
    until(lambda: "cannot give" in job(q)["message"])
    place.faults()
    over(p)
    assert job(q)["status"] == "DONE" and whole(tmp_path)


def test_a_file_that_changed_here_before_the_end_is_fetched_again(place, tmp_path):
    """Two jobs' worth of time between a file's coming and "Saved": what is on the disk then counts, by its sum."""
    q = made_there(place, tmp_path, [])
    note = SE.read_json(os.path.join(q, SE.RUN), {})
    mp4 = tmp_path / "out" / "film_job1.mp4"
    mp4.write_bytes(b"VIDEO")                                                  # as large, not the same
    rel = "out/job1/film_job1.mp4"
    note["got"][rel] = [hashlib.sha256(b"video").hexdigest(), str(mp4)]
    SE.write_json(os.path.join(q, SE.RUN), note)
    over(place.send(q))
    assert job(q)["status"] == "DONE" and open(job(q)["output"], "rb").read() == b"video"


def test_a_server_that_says_done_without_a_file(tmp_path):
    q = lie(tmp_path, {"job1": {"status": "DONE", "progress": 100, "message": "Saved x.mp4", "output": "out/job1/x.mp4",
                                "begun": True}}, FRESING_SENDER_LACK="0.5")
    assert job(q)["status"] == "FAILED" and "x.mp4" in job(q)["message"] and "Saved" not in job(q)["message"]


def test_number_words():
    assert SE.number_words([3, 5, 6, 7]) == "3, 5–7" and SE.number_words([]) == ""
    assert SE.number_words(range(1, 40, 2)) == "1, 3, 5, 7, 9, 11 and 14 more"


# =====================================================================================================================
# 13 and the disk
# =====================================================================================================================


def test_a_render_that_cannot_be_deleted_is_said_and_tried_again(place, tmp_path):
    q = make_queue(tmp_path)
    place.faults(["delete", "frame_0004.png"])
    over(place.send(q))
    assert job(q)["status"] == "DONE" and "could not delete its own copy" in job(q)["message"], job(q)
    base = os.path.join(place.farm.root, "users", "anna", "runs")
    left = [f for _d, _s, fs in os.walk(base) for f in fs]
    assert "frame_0004.png" in left and "frame_0005.png" not in left
    place.farm.off()
    place.farm.on()                                                            # also a new start goes on with it
    assert os.listdir(base)
    place.faults()
    until(lambda: not os.listdir(base))


def release(farm, run, forget=False):
    """0990b: cleanup tests start with a completed transfer and a receipt for all the pictures."""
    run.end()
    return farm.receive(run, {f["name"]: f["sha"] for f in run.ready()}, forget)["deleted"]


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="rights that hold for this user")
def test_a_folder_nobody_may_write_to_is_deleted(tmp_path):
    F = the_farm(tmp_path)
    run = F.runs[("anna", give(F))]
    film_in(run)
    os.chmod(run.path("out", "job1", "film_job1"), 0o500)
    assert release(F, run) and not os.path.exists(run.dir + ".old")


def test_only_the_projects_own_files_are_deleted_at_once(tmp_path):
    F = the_farm(tmp_path)
    a = give(F, more={"files/1/a.png": b"of A"}.items())
    release(F, F.runs[("anna", a)])
    st = F.store("anna")
    kept = set(st.made)
    data = b"another project"
    h = hashlib.sha256(data).hexdigest()
    st.put(h, P.pack(data))
    F.add_run("anna", {"protocol": P.PROTOCOL, "id": "beta1", "app": "1.0", "blender": "5",
                       "files": [{"to": "projects/0/b.blend", "parts": [h]}],
                       "jobs": [{"id": "jobB", "kind": "STILL", "blend": "projects/0/b.blend"}], "outside": {}})
    assert len(st.made) == len(kept) + 1
    assert release(F, F.runs[("anna", "beta1")], forget=True)
    assert set(st.made) == kept and len(kept) == 2                             # A's stay, B's are gone


def test_a_projects_files_go_later_when_its_render_could_not_be_deleted(tmp_path, monkeypatch):
    F = the_farm(tmp_path)
    run = F.runs[("anna", give(F))]
    film_in(run)
    real, on = os.unlink, [True]

    def unlink(path, *a, **k):
        if on[0] and os.path.basename(str(path)) in ("frame_0001.png", "p.blend"):
            raise PermissionError(13, "Permission denied")
        return real(path, *a, **k)
    monkeypatch.setattr(os, "unlink", unlink)
    assert not release(F, run, forget=True) and F.store("anna").made
    on[0] = False
    F2 = the_farm(tmp_path)                                                    # (also after a new start)
    F2.sweep()
    assert not F2.store("anna").made and not F2.trash


@pytest.mark.parametrize("what", ["sweep", "delete"])
def test_a_project_that_comes_in_and_one_that_goes_never_wait_for_each_other(tmp_path, what):
    """A run that comes in holds the store and then wants the server; what deletes must not do it the other way round."""
    F = the_farm(tmp_path)
    old = F.runs[("anna", give(F))]
    st, there, done = F.store("anna"), threading.Event(), threading.Event()

    def comes_in():
        with st.lock:
            there.set()
            time.sleep(1.5)
            with F.lock:
                done.set()
    threading.Thread(target=comes_in, daemon=True).start()
    there.wait(5)
    t = time.time()
    other = threading.Thread(target=F.sweep if what == "sweep" else lambda: release(F, old, forget=True), daemon=True)
    other.start()
    other.join(1.2 if what == "sweep" else 6)
    assert not other.is_alive() and done.wait(5), f"both wait ({time.time() - t:.1f} s)"


def test_a_part_that_stands_twice_in_a_file_counts_twice(tmp_path, monkeypatch):
    st = ST.Store(str(tmp_path / "anna"), 10_000)
    block = os.urandom(4096)
    h = hashlib.sha256(block).hexdigest()
    st.put(h, P.pack(block))
    free = shutil.disk_usage(tmp_path)._replace(free=16_000)
    monkeypatch.setattr(ST.shutil, "disk_usage", lambda _p: free)
    with pytest.raises(OSError):
        st.file([h, h])
    assert not st.made and os.listdir(st.files) == []
    assert open(st.file([h]), "rb").read() == block


# =====================================================================================================================
# 100 films, a random fault each
# =====================================================================================================================

FILES = ["manifest.json", "claims/done_job1.json", "claims/frames_job1.json", "fingerprint.txt", "film_job1.mp4", "over.json"]


def one_film(tmp, seed):
    """'' or what is wrong with how the film of this number ended."""
    rnd = random.Random(seed)
    place = Place(tmp)
    try:
        q = make_queue(tmp, tell={"slow": 0.05})
        p = place.send(q, lack="3")
        what = rnd.choice(["read", "read for good", "server", "server and read", "sender", "worker", "disk there", "disk here"])
        n = rnd.randint(0, 9)
        until(lambda: len(frames(tmp)) >= n or p.poll() is not None)
        time.sleep(rnd.random() * 0.2)
        name = rnd.choice([*FILES, *(f"frame_{f:04d}.png" for f in rnd.sample(ALL, 6))])
        run = place.farm.runs()[0] if place.farm.runs() else ""
        if what == "read":
            place.faults(["read", f"/runs/{os.path.basename(run)}/" if rnd.random() < 0.2 else name])
            time.sleep(rnd.random() * 1.5)
        elif what == "read for good":
            place.faults(["read", rnd.choice(["film_job1.mp4", f"frame_{rnd.choice(ALL):04d}.png"])])
        elif what.startswith("server"):
            place.farm.off()
            if what != "server":
                place.faults(["read", name])
            place.farm.on()
            time.sleep(rnd.random())
        elif what == "sender":
            p.kill()
            p.wait()
            time.sleep(rnd.random())
            p = place.send(q, lack="3")
        elif what == "worker" and run:
            note = SH.read_json(os.path.join(run, f"card_{rnd.randint(0, 1)}.json"), {}) or {}
            if note.get("pid"):
                try:
                    os.kill(note["pid"], signal.SIGTERM)
                except OSError:
                    pass
        elif what.startswith("disk"):
            place.faults(["write", "/server é/" if what == "disk there" else "/out/film_job1"])
            time.sleep(rnd.random() * 1.5)
        if what != "read for good":
            place.faults()
        p.wait(90)
        j, gone = job(q), [f for f in ALL if f not in frames(tmp)]
        say = f"film {seed}, {what}, {name}, after {n}: {j['status']} {j['message']!r}, not here: {gone}"
        mp4 = tmp / "out" / "film_job1.mp4"
        good = all((tmp / "out" / "film_job1" / f"frame_{f:04d}.png").read_bytes() == png(f) for f in ALL if f not in gone)
        if not good:
            return "a wrong picture: " + say
        if j["status"] == "DONE":
            return "" if not gone and mp4.exists() and mp4.read_bytes() == b"video" else "said to be here: " + say
        if j["status"] not in ("FAILED", "STOPPED") or status(q)["running"]:
            return "no end: " + say
        if gone and f"picture{'s' if len(gone) > 1 else ''} {SE.number_words(gone)}" not in j["message"]:
            return "not said which: " + say
        place.faults()                                                         # and Render again brings the rest
        os.rename(q, q + " before")
        q = make_queue(tmp)
        place.send(q, lack="3").wait(60)
        return "" if job(q)["status"] == "DONE" and whole(tmp) else f"not after Render again ({job(q)}): " + say
    except Exception as exc:  # noqa: BLE001 - the film's number is what helps
        return f"film {seed}: {type(exc).__name__} {exc}"
    finally:
        place.end()


@pytest.mark.parametrize("part", range(4))
def test_a_hundred_films_with_a_random_fault_each(tmp_path, part):
    with ThreadPoolExecutor(4) as pool:
        bad = [b for b in pool.map(lambda i: one_film(tmp_path / str(i), 94500 + i), range(part * 25, part * 25 + 25)) if b]
    assert not bad, "\n".join(bad)


# =====================================================================================================================
# 12: only the pictures the film uses
# =====================================================================================================================


@pytest.fixture
def app():
    bpy = pytest.importorskip("bpy")
    import types

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    from fresing_render.blender import film_stamp, queue, server_link
    yield types.SimpleNamespace(bpy=bpy, link=server_link, queue=queue, stamp=film_stamp)
    fresing_render.unregister()


def row(app, tmp, numbers, first=1, name="img"):
    for n in numbers:
        (tmp / f"{name}{n:04d}.png").write_bytes(png(n % 250))
    im = app.bpy.data.images.load(str(tmp / f"{name}{first:04d}.png"), check_existing=False)
    im.source = "SEQUENCE"
    return im


def shown(app, im, start=1, length=1000, offset=0, cyclic=False):
    mat = app.bpy.data.materials.new("m")
    if mat.node_tree is None:
        mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image, u = im, tex.image_user
    u.frame_start, u.frame_duration, u.frame_offset, u.use_cyclic, u.use_auto_refresh = start, length, offset, cyclic, True
    return tex


def sent(app, tmp):
    return sorted({int(re.findall(r"\d+", os.path.basename(f))[-1])
                   for r in app.link.outside(str(tmp / "copy" / "c.blend"))["files"] for f in r["files"]})


def film(app, last):
    sc = app.bpy.context.scene
    sc.frame_start, sc.frame_end = 1, last
    sc.frame_set(1)
    return sc


def test_a_two_frame_project_sends_two_pictures(app, tmp_path):
    film(app, 2)
    shown(app, row(app, tmp_path, (1, 2, 3, 9999)))
    assert sent(app, tmp_path) == [1, 2]


@pytest.mark.parametrize("how, want", [
    (dict(start=3, length=4, offset=2), [1, 2, 3, 4, 5]), (dict(length=3, cyclic=True), [1, 2, 3]),
    (dict(length=3), [1, 2, 3]), (dict(offset=5), [1, 6, 7, 8, 9, 10]), (dict(length=0), [0, 1])])
def test_the_rows_settings_count(app, tmp_path, how, want):
    film(app, 5)
    shown(app, row(app, tmp_path, range(0, 15)), **how)
    assert sent(app, tmp_path) == want


def test_a_longer_film_a_saved_picture_and_two_users_of_a_row(app, tmp_path):
    sc = film(app, 2)
    a = sc.fresing.animations.add()
    a.name = "A"
    from fresing_render.blender import animation
    last = animation.frame_of(a, animation.length_seconds(a))
    sc.fresing.shots.add()[app.queue.SHOT_FRAME] = 190
    im = row(app, tmp_path, range(1, 200))
    shown(app, im)
    assert last > 2 and sent(app, tmp_path) == [*range(1, last + 1), 190]
    shown(app, row(app, tmp_path, ()), offset=100, length=3)                   # (another datablock of the same files)
    assert sent(app, tmp_path) == [*range(1, last + 1), 101, 102, 103, 190]
    rows = app.link.outside(str(tmp_path / "copy" / "c.blend"))["files"]
    assert len(rows) == 1


def test_what_is_not_known_goes_along_whole(app, tmp_path):
    film(app, 2)
    im = row(app, tmp_path, range(1, 9))
    tex = shown(app, im)
    assert sent(app, tmp_path) == [1, 2]
    tex.image_user.keyframe_insert("frame_offset", frame=1)                    # which one it shows is animated
    assert sent(app, tmp_path) == list(range(1, 9))
    tex.id_data.animation_data_clear()
    assert sent(app, tmp_path) == [1, 2]
    tree = app.bpy.data.node_groups.new("g", "GeometryNodeTree")
    tree.nodes.new("GeometryNodeImageTexture").inputs["Image"].default_value = im
    assert sent(app, tmp_path) == list(range(1, 9))


def test_a_film_only_build_knows_the_end_of(app, tmp_path):
    sc = film(app, 2)
    shown(app, row(app, tmp_path, range(1, 60)), offset=1)
    from fresing_render.core import hand_keys
    before = sent(app, tmp_path)
    sc[hand_keys.KEY] = '{"A": {}}'
    assert before == [1, 2, 3] and sent(app, tmp_path) == list(range(1, 60))


@pytest.mark.parametrize("kind", ["GCODE", "DRIVE", "BED", "CABLE_LIFT", "SHIP", "TRAIN", "RAIL_WORK", "TRUCK_CRANE"])
def test_a_step_that_can_run_on_leaves_the_end_open(app, tmp_path, kind):
    sc = film(app, 2)
    shown(app, row(app, tmp_path, [*range(1, 60), 999]), offset=1)
    anim = sc.fresing.animations[0] if len(sc.fresing.animations) else sc.fresing.animations.add()
    step = anim.blocks.add()
    step.kind = "HIDE"
    before = sent(app, tmp_path)
    step.kind = kind
    assert max(before) < 59 and sent(app, tmp_path) == [*range(1, 60), 999]


def test_the_steps_that_make_a_film_longer_are_known():
    """A new place that moves the film's end after its length was said: its step belongs into ``server_link.LONGER``."""
    base, found = os.path.join(RF.ROOT, "fresing_render", "blender"), set()
    for d, _dirs, names in os.walk(base):
        for n in names:
            if n.endswith(".py"):
                with open(os.path.join(d, n), encoding="utf-8") as fh:
                    if "k.last_key = " in fh.read():
                        found.add(os.path.relpath(os.path.join(d, n), base).replace(os.sep, "/"))
    assert found == {"cable_lift.py", "drive.py", "loader_crane.py", "rail_drive.py", "rail_work.py", "ship_moves.py", "transporter.py", "vehicle_combos.py", "steps/gcode.py"}


def test_a_clip_and_a_volume(app, tmp_path):
    film(app, 3)
    app.bpy.data.images.remove(row(app, tmp_path, range(1, 9)))
    clip = app.bpy.data.movieclips.load(str(tmp_path / "img0002.png"))
    clip.frame_start = 2
    assert sent(app, tmp_path) == [1, 2, 3]
    app.bpy.data.movieclips.remove(clip)
    for n in range(1, 9):
        (tmp_path / f"fog{n:04d}.vdb").write_bytes(b"x")
    vol = app.bpy.data.volumes.new("v")
    vol.filepath, vol.is_sequence, vol.frame_duration, vol.frame_offset = str(tmp_path / "fog0003.vdb"), True, 8, 2
    assert sent(app, tmp_path) == [3, 4, 5, 6]


def test_the_numbers_are_blenders_own(app, tmp_path):
    """Rendered by Cycles: the picture of every frame is one of ``row_numbers``."""
    import addon_utils
    bpy = app.bpy
    addon_utils.enable("cycles")
    sc = film(app, 9)
    for n in range(0, 13):
        im = bpy.data.images.new("w", 4, 4)
        im.pixels = [n / 20, 0, 0, 1] * 16
        im.filepath_raw, im.file_format = str(tmp_path / f"r{n:04d}.png"), "PNG"
        im.save()
    sc.render.engine, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", 1, False
    sc.render.resolution_x = sc.render.resolution_y = 4
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    sc.camera, sc.world = cam, bpy.data.worlds.new("w")
    if sc.world.node_tree is None:
        sc.world.use_nodes = True
    nt = sc.world.node_tree
    nt.nodes.clear()
    out, bg, tex = (nt.nodes.new("ShaderNode" + n) for n in ("OutputWorld", "Background", "TexEnvironment"))
    nt.links.new(bg.outputs[0], out.inputs[0])
    nt.links.new(tex.outputs[0], bg.inputs[0])
    im = bpy.data.images.load(str(tmp_path / "r0003.png"))
    im.source, im.colorspace_settings.is_data, tex.image = "SEQUENCE", True, im
    sc.render.image_settings.file_format, sc.render.filepath = "OPEN_EXR", str(tmp_path / "o.exr")
    u = tex.image_user
    u.use_auto_refresh = True
    for start, length, offset, cyclic in ((3, 4, 2, False), (3, 4, 0, True), (1, 0, 3, False)):
        u.frame_start, u.frame_duration, u.frame_offset, u.use_cyclic = start, length, offset, cyclic
        for f in (1, 3, 7):
            sc.frame_set(f)
            bpy.ops.render.render(write_still=True)
            got = bpy.data.images.load(sc.render.filepath, check_existing=False)
            n = round(got.pixels[0] * 20)
            bpy.data.images.remove(got)
            assert app.link.row_numbers([(f, f)], start, length, offset, "REPEAT" if cyclic else "IMAGE") == {n}, (start, f)
