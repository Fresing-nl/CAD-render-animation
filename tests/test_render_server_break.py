"""Task 0878a, broken on purpose by someone who did not write it: the render server's worst moments, one test each.

Most of it drives ``farm.Farm`` in this process, step by step (the order of things is forced, never hoped for); its Blender is
a few lines of Python. Some go the whole way with ``render_farm``; the last ones ask the real app which files go along."""

import errno
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import types

import pytest

import render_farm as RF
from render_farm import frames, job, make_queue, png, send, status, until

sys.path.insert(0, RF.SERVER)
import client as CL  # noqa: E402
import farm as FM  # noqa: E402
import parts as P  # noqa: E402
import share as SH  # noqa: E402
import store as ST  # noqa: E402

ALL = list(range(1, RF.N + 1))
FULL = OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))
HEAD = f"""
import json, os, sys, time
sys.path.insert(0, {RF.SERVER!r})
import share as S
run, card = sys.argv[1], int(sys.argv[3])
m = json.load(open(os.path.join(run, "manifest.json"), encoding="utf-8"))
C = os.path.join(run, "claims")
note = {{"pid": os.getpid(), "made": 0, "failed": False, "quiet": 60, "jobs": {{}}}}
def write(): S.put_json(os.path.join(run, "card_%d.json" % card), note)
def there(n): return os.path.exists(os.path.join(run, n))
def mark(n): open(os.path.join(run, n), "a").write("x")
def done(j, words="ok"): S.put_json(os.path.join(C, "done_%s.json" % j),
    {{"status": "DONE", "progress": 100, "message": words, "output": "", "begun": True}})
"""


def the_farm(tmp, script="", cards=1, **kw):
    """A farm in this process; ``script``: what its Blender does after ``HEAD``."""
    fake = tmp / "blender.py"
    fake.write_text(HEAD + script, encoding="utf-8")
    F = FM.Farm(str(tmp / "server"), cards, {"1.0": {"package": "x", "blender": "5", "command": [sys.executable, str(fake)]}},
                **kw)
    F.starts = 0
    old = F.start_card

    def start(card, run):
        F.starts += 1
        old(card, run)
    F.start_card = start
    return F


def give(F, user="anna", jobs=("job1",), rid=None, app="1.0", more=(), kind="ANIMATION"):
    """A run as a PC starts it; ``more`` = {"to": bytes} of files that go along. Returns its number."""
    files = []
    for to, data in {"projects/0/p.blend": b"a project", **dict(more)}.items():
        h = hashlib.sha256(data).hexdigest()
        F.store(user).put(h, P.pack(data))
        files.append({"to": to, "parts": [h]})
    rid = rid or os.urandom(8).hex()
    F.add_run(user, {"protocol": P.PROTOCOL, "id": rid, "app": app, "blender": "5", "files": files,
                     "jobs": [{"id": j, "kind": kind, "blend": "projects/0/p.blend"} for j in jobs],
                     "outside": {"projects/0/p.blend": {"home": "/", "said": {}, "full": {}}}})
    return rid


def go(F, what, most=15.0, starts=10**9):
    """The server's loop until ``what()``; False when it does not come in ``most`` s or takes more than ``starts``."""
    end = time.time() + most
    while time.time() < end and F.starts <= starts:
        try:
            F.step()
        except Exception as exc:  # noqa: BLE001 - as Farm.loop
            print("the server's own fault:", type(exc).__name__, exc)
        if what():
            return True
        time.sleep(0.02)
    return False


def film_in(run, jid="job1", n=5, print_="same"):
    """``n`` finished frames of a film in a run's folder, looked at by a card."""
    d = run.path("out", jid, "film_" + jid)
    os.makedirs(d, exist_ok=True)
    for f in range(1, n + 1):
        with open(os.path.join(d, f"frame_{f:04d}.png"), "wb") as fh:
            fh.write(png(f))
    with open(os.path.join(d, P.FINGERPRINT), "w") as fh:
        fh.write(print_)
    SH.put_json(run.path("claims", f"frames_{jid}.json"), {"folder": "film_" + jid, "first": 1, "last": RF.N})


@pytest.fixture(autouse=True)
def own_kits():
    """``put_paths`` makes the sent brand kits this Blender's own for good: not for the tests after it."""
    old = os.environ.get("FRESING_BRAND_KITS_DIR")
    yield
    os.environ.pop("FRESING_BRAND_KITS_DIR", None)
    if old is not None:
        os.environ["FRESING_BRAND_KITS_DIR"] = old


@pytest.fixture
def farm(tmp_path):
    f = RF.Farm(tmp_path)
    yield f
    f.off()
    f.log.close()


@pytest.fixture
def state(farm, tmp_path):
    return farm.state_file(tmp_path)


# =====================================================================================================================
# a server that was switched off
# =====================================================================================================================


@pytest.mark.parametrize("tell", [{}, {"die": [5, 99]}], ids=["a whole film", "one frame stops Blender"])
def test_the_frames_of_an_ended_run_are_given_back_after_a_restart(farm, state, tmp_path, tell):
    """PC off, the server ends the film and is started again, PC on: the frames are still there."""
    q = make_queue(tmp_path, tell={"slow": 0.15, **tell})
    p = send(state, q)
    until(lambda: len(frames(tmp_path)) >= 2)
    p.kill()
    p.wait()
    had = frames(tmp_path)
    run = farm.runs()[0]
    until(lambda: os.path.exists(os.path.join(run, "over.json")))
    farm.off()
    farm.on()
    send(state, q, wait=True)
    want = [f for f in ALL if f != 5 or not tell]
    print(had, job(q), "still on the server:", farm.runs())
    assert frames(tmp_path) == want


def test_a_server_ended_while_it_deleted_a_run_starts_again(tmp_path, monkeypatch):
    F = the_farm(tmp_path)
    rid = give(F)
    shutil.rmtree(F.runs[("anna", rid)].path("claims"))      # as far as rmtree came; manifest.json is still there
    F2 = the_farm(tmp_path)
    assert F2.n == 1


def test_a_server_with_a_full_disk_starts_again(tmp_path, monkeypatch):
    F = the_farm(tmp_path)
    run = F.runs[("anna", give(F))]
    SH.put_json(run.path("card_0.json"), {"pid": 1, "made": 3, "jobs": {}})

    def full(*_a):
        raise FULL
    monkeypatch.setattr(FM, "put_json", full)
    the_farm(tmp_path)


@pytest.mark.parametrize("at", ["file", "link", "take", "write_json", "replace"])
def test_a_server_killed_while_a_run_starts(tmp_path, monkeypatch, at):
    """At every step of ``add_run``: nothing half is rendered, and the PC's next try works."""
    class Killed(BaseException):
        pass

    def die(*_a, **_k):
        raise Killed
    frame = {"out/job1/film_job1/frame_0001.png": png(1), "out/job1/film_job1/fingerprint.txt": b"same"}
    F = the_farm(tmp_path, "done('job1')")
    with monkeypatch.context() as mp:
        mp.setattr(FM.shutil, "rmtree", lambda *_a, **_k: None)          # (killed: it tidies nothing)
        owner = {"file": ST.Store, "take": ST.Store}.get(at, FM.os if at == "replace" else FM)
        mp.setattr(owner, at, die)
        with pytest.raises(Killed):
            give(F, rid="run-1", more=frame)
    F = the_farm(tmp_path, "done('job1')")
    assert not F.runs
    give(F, rid="run-1", more=frame)
    assert go(F, F.runs[("anna", "run-1")].over)
    assert F.runs[("anna", "run-1")].job_state({"id": "job1"}, 1)["status"] == "DONE"


# =====================================================================================================================
# cards
# =====================================================================================================================


def test_a_version_that_cannot_be_started_stops_nobody_else(tmp_path):
    """The list of versions names a Blender that is not there: that run ends in words, the next user's is rendered."""
    F = the_farm(tmp_path, "done('job1')")
    F.apps["0.9"] = {"package": "x", "blender": "5", "command": [str(tmp_path / "blender that is not there")]}
    bad = F.runs[("anna", give(F, app="0.9"))]
    good = F.runs[("bert", give(F, user="bert"))]
    ok = go(F, good.over, 3.0)
    assert ok, "bert waits for ever for anna's run"
    assert bad.over()


def test_a_full_disk_does_not_start_blender_for_ever(tmp_path, monkeypatch):
    """The server's disk is full while a Blender dies: it is tried a few times, then the run ends."""
    F = the_farm(tmp_path, "os._exit(1)")
    run = F.runs[("anna", give(F))]

    def full(*_a):
        raise FULL
    monkeypatch.setattr(FM, "put_json", full)
    assert go(F, run.over, 20.0, starts=12), f"{F.starts} starts and no end"


def test_a_blender_that_can_no_longer_start_is_not_started_for_ever(tmp_path):
    """It made some pictures, then each new one dies before it can write its note (a driver fault, a broken app)."""
    F = the_farm(tmp_path, "if there('once'): os._exit(1)\nmark('once'); note['made'] = 3; write(); os._exit(1)")
    run = F.runs[("anna", give(F))]
    assert go(F, run.over, 20.0, starts=12), f"{F.starts} starts and no end"


def test_a_blender_that_dies_while_it_makes_the_video(tmp_path):
    """Once: the video is made by the next one. Always: the run ends."""
    body = """
note['jobs']['job1'] = {'status': 'RUNNING', 'progress': 96, 'message': 'Making the video', 'output': ''}; write()
sh = S.Share(C, 'job1', card)
if not sh.take('video'): os._exit(0)
%s: mark('died'); os._exit(1)
done('job1')"""
    for i, (when, status_) in enumerate((("if not there('died')", "DONE"), ("if 1", "FAILED"))):
        d = tmp_path / str(i)
        d.mkdir()
        F = the_farm(d, body % when)
        run = F.runs[("anna", give(F))]
        assert go(F, run.over, starts=12)
        assert run.job_state({"id": "job1"}, 1)["status"] == status_


def test_a_blender_that_dies_while_it_looks_frees_the_look(tmp_path):
    F = the_farm(tmp_path, """
sh = S.Share(C, 'job1', card)
with sh.look(os.path.join(run, 'out'), 1, 2, lambda: None):
    if not there('died'): mark('died'); os._exit(1)
done('job1')""")
    run = F.runs[("anna", give(F))]
    assert go(F, run.over, starts=5) and F.starts == 2


def test_a_job_has_not_failed_while_another_card_can_still_do_it(tmp_path):
    """Card 1 leaves (nothing free), then card 0 fails on the last picture: card 1 is asked again, and the PC must not
    hear "failed" before that – it ends the job and takes the run off the server."""
    F = the_farm(tmp_path, """
st = note['jobs']['job1'] = {'status': 'RUNNING', 'progress': 0, 'message': '', 'output': ''}; write()
if card == 1 and not there('left'):
    st['status'] = 'SHARED'; write(); mark('left'); sys.exit()
if card == 0:
    while not there('left'): time.sleep(.01)
    time.sleep(.3)
    st.update(status='FAILED', message='Out of memory'); note['failed'] = True; write(); sys.exit()
time.sleep(.3); done('job1')""", cards=2)
    run, said = F.runs[("anna", give(F))], []

    def look():
        said.append(run.job_state({"id": "job1"}, 2)["status"])
        return run.over()
    # (the PC may ask at any moment: also between a card's note and the server's next step)
    assert go(F, look)
    assert said[-1] == "DONE" and "FAILED" not in said, sorted(set(said))


def test_a_card_that_cannot_be_ended_does_not_keep_the_run_open(tmp_path):
    """The graphics driver of card 1 hangs for good; card 0 cannot do the job: the PC gets an answer."""
    F = the_farm(tmp_path, """
note['jobs']['job1'] = {'status': 'FAILED', 'progress': 0, 'message': 'Out of memory', 'output': ''}
note['failed'] = True; write()""", cards=2)
    F.stuck[1] = types.SimpleNamespace(poll=lambda: None)
    run = F.runs[("anna", give(F))]
    ended = go(F, run.over, 3.0)
    assert ended or run.job_state({"id": "job1"}, 2)["status"] == "FAILED", run.job_state({"id": "job1"}, 2)


def test_a_picture_that_stops_blender_does_not_take_the_next_project_along(tmp_path):
    F = the_farm(tmp_path, """
for j in m['jobs']:
    if there('claims/done_%s.json' % j['id']) or not S.Share(C, j['id'], card).take('job'): continue
    if j['id'] == 'job1': note['jobs']['job1'] = {'status': 'RUNNING'}; write(); os._exit(1)
    done(j['id'])""")
    run = F.runs[("anna", give(F, jobs=("job1", "job2"), kind="STILL"))]
    assert go(F, run.over, starts=12)
    assert run.job_state({"id": "job2"}, 1)["status"] == "DONE", run.job_state({"id": "job2"}, 1)


# =====================================================================================================================
# the claims, in the worst order of steps
# =====================================================================================================================


def test_two_cards_take_one_frame_in_the_worst_order(tmp_path):
    """The other card makes the frame between this one's look and its claim: it is not made twice."""
    a, b = SH.Share(str(tmp_path), "job1", 0), SH.Share(str(tmp_path), "job1", 1)
    made, take = [], SH.Share.take

    def path(f):
        return str(tmp_path / f"f{f}")

    def late(self, what):
        if self is b and what == 1 and not made:         # card 0 takes it, makes it, frees it
            assert take(a, 1)
            open(path(1), "w").close()
            made.append(1)
            a.give(1)
        return take(self, what)
    b.take = late.__get__(b)
    for f in b.film(1, 3, path):
        made.append(f)
        open(path(f), "w").close()
    assert made == [1, 2, 3]
    assert b.made == 2 and not [n for n in os.listdir(tmp_path) if n.endswith(".claim")]


def test_a_video_that_is_made_is_not_made_again(tmp_path):
    """Card 1 opens a big project for minutes; card 0 makes the last frames AND the video and lets go of it. Then card 1
    asks who makes the video: nobody – the PC may be fetching it."""
    a, b = SH.Share(str(tmp_path), "job1", 0), SH.Share(str(tmp_path), "job1", 1)

    def path(f):
        return str(tmp_path / f"f{f}")
    for f in a.film(1, 3, path):
        open(path(f), "w").close()
    assert a.last(1, 3, path)
    SH.put_json(str(tmp_path / "done_job1.json"), {"status": "DONE"})
    a.free()                                             # card.py: done, then free
    assert list(b.film(1, 3, path)) == []
    assert not b.last(1, 3, path), "the video is made a second time"


def test_a_picture_that_is_made_is_not_made_again(tmp_path, monkeypatch):
    """card.py looks whether the job is done, then claims it: the other card finishes just in between."""
    run = tmp_path / "run"
    (run / "claims").mkdir(parents=True)
    (run / "manifest.json").write_text(json.dumps({"jobs": [{"id": "job1", "kind": "STILL", "blend": "projects/0/p.blend"}],
                                                   "outside": {"projects/0/p.blend": {}}}))
    made, take = [], SH.Share.take

    def late(self, what):
        SH.put_json(str(run / "claims" / "done_job1.json"), {"status": "DONE"})       # the other one: made, let go
        return take(self, what)
    monkeypatch.setattr(SH.Share, "take", late)
    ns = types.SimpleNamespace
    bpy = types.ModuleType("bpy")
    bpy.context = ns(preferences=ns(addons={"cycles": 1}), scene=ns(render=ns()))
    bpy.types = ns(Scene=ns(fresing=1))
    bpy.ops = ns(wm=ns(open_mainfile=lambda **_k: None))
    mods = {"bpy": bpy, "addon_utils": ns(), "pk": ns(), "pk.server.share": SH,
            "pk.blender.queue": ns(run_job=lambda *_a: made.append(1) or str(run / "x.png"), Stopped=KeyError),
            "pk.core.queue_words": ns(OPENING="Opening project"),
            "pk.blender.server_link": ns(use_folders=lambda *_a: None, put_paths=lambda *_a: None),
            "pk.core.picture_file": ns(words=str)}
    import card
    monkeypatch.setattr(card.importlib, "import_module", mods.__getitem__)
    monkeypatch.setitem(sys.modules, "bpy", bpy)
    monkeypatch.setitem(sys.modules, "addon_utils", mods["addon_utils"])
    monkeypatch.setattr(sys, "argv", ["card.py", "--", str(run), "pk", "1"])
    monkeypatch.delenv("FRESING_CARD_PIPE", raising=False)
    card.main()
    assert not made, "the picture is made a second time while the PC may fetch it"


# =====================================================================================================================
# the same job once more
# =====================================================================================================================


def test_a_full_disk_while_a_run_takes_over_loses_no_frames(tmp_path, monkeypatch):
    """The older run's frames are moved into the new one, then its list cannot be written: they are still there."""
    F = the_farm(tmp_path)
    old = F.runs[("anna", give(F))]
    film_in(old)
    assert len(F.frames("anna", {"job1"})["job1"]) == 5

    def full(*_a):
        raise FULL
    with monkeypatch.context() as mp:
        mp.setattr(FM, "write_json", full)
        with pytest.raises(OSError):
            give(F, more={"out/job1/film_job1/fingerprint.txt": b"same"})
    assert len(F.frames("anna", {"job1"}).get("job1", {})) == 5, "the rendered frames are gone"


def test_taking_one_job_over_leaves_the_others_of_that_run(tmp_path):
    """A second start with one of the jobs: the first run's other job is still rendered."""
    F = the_farm(tmp_path, """
for j in m['jobs']:
    if there('stop') or there('claims/done_%s.json' % j['id']): continue
    while not there('../../go') and j['id'] == 'job1': time.sleep(.01)
    done(j['id'])""")
    old = F.runs[("anna", give(F, jobs=("job1", "job2")))]
    F.step()
    give(F, jobs=("job1",))
    open(os.path.join(F.root, "users", "anna", "go"), "w").close()
    assert go(F, old.over)
    assert old.job_state({"id": "job2"}, 1)["status"] == "DONE", old.job_state({"id": "job2"}, 1)


def test_an_older_films_frames_never_go_into_a_changed_one(tmp_path):
    F = the_farm(tmp_path)
    film_in(F.runs[("anna", give(F))], print_="old")
    rid = give(F, more={"out/job1/film_job1/fingerprint.txt": b"new"})
    assert os.listdir(F.runs[("anna", rid)].path("out", "job1", "film_job1")) == ["fingerprint.txt"]


def test_two_users_and_two_pcs_of_one_user_with_the_same_job_number(farm, tmp_path):
    """anna and bert: each their own film. anna's second PC: the newer start has it, the first says why."""
    qs, ps = [], []
    for i, user in enumerate(("anna", "bert", "anna")):
        d = tmp_path / f"pc{i}"
        d.mkdir()
        qs.append(make_queue(d, tell={"slow": 0.1}, content=user.encode() * 100000))
        ps.append(send(farm.state_file(d, user), qs[-1]))
        if user == "bert":
            until(lambda: len(farm.runs("anna")) == 1 and frames(tmp_path / "pc0"))
    for p in ps:
        p.wait(60)
    assert job(qs[0])["status"] == "FAILED" and "the newer one took over" in job(qs[0])["message"]
    for i in (1, 2):
        assert job(qs[i])["status"] == "DONE" and frames(tmp_path / f"pc{i}") == ALL, job(qs[i])
    assert farm.runs("anna") == farm.runs("bert") == []


# =====================================================================================================================
# what comes back
# =====================================================================================================================


def lie(tmp_path, answers, files=None, jobs=None, key="k", **more):
    """The sender against a server that says ``answers`` = {"files": […], "jobs": {…}}; ``files``: {name: bytes}."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import threading
    from urllib.parse import unquote
    files = files or {}

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def any(self):
            self.rfile.read(int(self.headers.get("Content-Length") or 0))
            path, out = self.path, {}
            if path == "/hello":
                out = {"user": "anna"}
            elif path == "/missing":
                out = []
            elif "/file/" in path:
                out = files[unquote(path.split("/file/")[1].split("?")[0])]
            elif self.command == "GET" and not path.endswith("/log"):
                rows = [{"name": n, "size": len(d), "sha": hashlib.sha256(d).hexdigest()} for n, d in files.items()]
                films = {n.split("/")[1]: {"folder": n.split("/")[2], "first": 1, "last": RF.N}
                         for n in files if n.endswith("/fingerprint.txt")}
                out = {"over": True, "epoch": "e", "jobs": answers, "films": films,
                       "files": rows if path.endswith("since=0") else []}
                for jid, film in films.items():
                    if answers[jid].get("output") == f"out/{jid}/{film['folder']}":
                        film["last"] = 1
            data = out if isinstance(out, bytes) else json.dumps(out).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        do_GET = do_POST = do_PUT = do_DELETE = any

        def log_message(self, *_a):
            pass
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    q = make_queue(tmp_path, jobs=jobs)
    conf = tmp_path / "s" / "fresing_server.json"
    conf.parent.mkdir()
    conf.write_text(json.dumps({"address": f"127.0.0.1:{httpd.server_port}", "key": key}))
    send(str(conf), q, wait=True, **more)
    httpd.shutdown()
    httpd.server_close()
    return q


def ended(output, words="Saved it"):
    return {"job1": {"status": "DONE", "progress": 100, "message": words, "output": output, "begun": True}}


@pytest.mark.parametrize("folder", ["Crane_v1.2_Boom_up_job1", "Crane_" + "x" * 200 + "_job1"], ids=["a dot", "long"])
def test_a_film_of_pictures_with_an_ordinary_name(tmp_path, folder):
    """PNG frames as the result (no video): its folder is named after the project – "Crane v1.2" has a dot in it, a long
    one is longer than 200 letters (this PC and the server both write it)."""
    assert len(folder.encode()) < 255
    q = lie(tmp_path, ended(f"out/job1/{folder}"), {f"out/job1/{folder}/frame_0001.png": png(1),
                                                    f"out/job1/{folder}/fingerprint.txt": b"p"})
    assert job(q)["status"] == "DONE", job(q)


def test_old_frames_without_a_stamp_are_not_mixed_with_new_ones(tmp_path):
    """The film's folder here has frames and no fingerprint.txt (this PC would drop them: ``queue.keep_frames``). The
    server's first new frames come, then it is stopped: "goes on where it stopped" must not take the old ones."""
    d = tmp_path / "out" / "film_job1"
    d.mkdir(parents=True)
    for f in (1, 2, 3):
        (d / f"frame_{f:04d}.png").write_bytes(png(200))
    lie(tmp_path, {"job1": {"status": "STOPPED", "message": "", "output": ""}},
        {"out/job1/film_job1/fingerprint.txt": b"new", "out/job1/film_job1/frame_0001.png": png(1)})
    assert (d / "fingerprint.txt").read_text() == "new"
    assert frames(tmp_path) == [1], "old frames stand under the new film's stamp"


def test_a_server_cannot_touch_another_jobs_film(tmp_path):
    d = tmp_path / "out" / "film_job2"
    d.mkdir(parents=True)
    (d / "frame_0001.png").write_bytes(png(9))
    (d / "fingerprint.txt").write_text("mine")
    lie(tmp_path, ended(""), {"out/job1/film_job2/fingerprint.txt": b"evil"})
    assert (d / "frame_0001.png").exists() and (d / "fingerprint.txt").read_text() == "mine"


def test_a_name_already_there_is_never_written_over(tmp_path):
    d = tmp_path / "out"
    d.mkdir()
    (d / "view.png").write_bytes(b"the user's own")
    q = lie(tmp_path, ended("out/job1/view.png", "Saved view.png"), {"out/job1/view.png": png(3)}, jobs=[{"kind": "STILL"}])
    assert (d / "view.png").read_bytes() == b"the user's own"
    assert os.path.basename(job(q)["output"]) == "view_002.png" and "view_002.png" in job(q)["message"]


def test_a_key_that_is_none_is_never_shown(tmp_path):
    """A line break in the middle of a pasted key: words, and never the key itself in the list and its log."""
    q = lie(tmp_path, {}, key="half-of-the-key\nother-half")
    seen = job(q)["message"] + open(os.path.join(q, "log.txt")).read()
    assert job(q)["status"] == "FAILED" and "half-of-the-key" not in seen, job(q)


def test_one_missing_file_fails_its_own_job_only(farm, state, tmp_path):
    """Two projects in the queue; a picture of the second went away since it was put there."""
    q = make_queue(tmp_path, jobs=[{}, {"id": "job2"}])
    two = os.path.join(q, "two.blend")
    shutil.copy(os.path.join(q, "p é.blend"), two)
    gone = str(tmp_path / "gone.png")
    with open(two + ".outside.json", "w") as fh:
        json.dump({"home": q, "files": [{"said": gone, "full": gone, "files": [gone], "uses": ["*"]}],
                   "cache": [], "refuse": "", "inputs": {"starts": {}, "frames": {}, "baked": "", "seas": []}}, fh)
    with open(os.path.join(q, "queue.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    data["jobs"][1]["blend"] = two
    with open(os.path.join(q, "queue.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    send(state, q, wait=True)
    assert job(q)["status"] == "DONE", job(q)


def test_the_program_here_is_killed_after_it_kept_a_picture(tmp_path, monkeypatch):
    """Between the picture and the note of it: at the next start it is not brought a second time."""
    import sender
    q = make_queue(tmp_path, jobs=[{"kind": "STILL"}])
    conf = tmp_path / "c.json"
    conf.write_text(json.dumps({"address": "127.0.0.1:9", "key": "k"}))
    row = {"name": "out/job1/view.png", "size": len(png(1)), "sha": hashlib.sha256(png(1)).hexdigest()}

    def one(kill):
        s = sender.Sender(q, str(conf))
        s.note.setdefault("id", "run-1")
        s.save_note()
        s.server.fetch = lambda _p, to, _s, _h: open(to, "wb").write(png(1))
        if kill:
            s.save_note = lambda: (_ for _ in ()).throw(KeyboardInterrupt)
        s.fetch(row)
    with pytest.raises(KeyboardInterrupt):
        one(True)
    one(False)
    assert sorted(os.listdir(tmp_path / "out")) == ["view.png"]


def test_the_program_here_is_killed_again_and_again(farm, state, tmp_path):
    """Killed while it asks, sends, waits and fetches: the film is whole, once, and nothing stays behind."""
    q = make_queue(tmp_path, tell={"slow": 0.3}, content=os.urandom(30_000_000))
    for word in ("Asking", "Reading", "Sending", "puts", 2, 7):
        p = send(state, q)
        end = time.time() + 5
        while p.poll() is None and time.time() < end and (
                len(frames(tmp_path)) < word if isinstance(word, int) else word not in job(q)["message"]):
            time.sleep(0.002)
        print(word, "->", frames(tmp_path), job(q))                        # (what it was doing when it was killed)
        p.kill()
        p.wait()
    send(state, q, wait=True)
    assert job(q)["status"] == "DONE" and frames(tmp_path) == ALL, job(q)
    for f in ALL:
        assert (tmp_path / "out" / "film_job1" / f"frame_{f:04d}.png").read_bytes() == png(f)
    assert sorted(n for n in os.listdir(tmp_path / "out")) == ["film_job1", "film_job1.mp4"]
    until(lambda: farm.runs() == [], 5)
    left = [n for n in os.listdir(tmp_path / "out" / "film_job1") if "coming" in n]
    assert not left, "half a file stays in the user's folder"


# =====================================================================================================================
# who may see what, and what is kept
# =====================================================================================================================


def test_a_key_that_is_taken_away_while_it_renders(farm, state, tmp_path):
    q = make_queue(tmp_path, tell={"slow": 0.2})
    p = send(state, q)
    until(lambda: frames(tmp_path))
    new = farm.new_key("anna")                           # a new key: the old one is worth nothing
    p.wait(20)
    assert job(q)["status"] == "FAILED" and "does not know this PC's key" in job(q)["message"]
    assert farm.ask("GET", "/hello")[0] == 401 and farm.ask("GET", "/hello", key="")[0] == 401
    send(farm.state_file(tmp_path, key=new), q, wait=True)
    assert farm.ask("GET", "/hello", key=new)[0] == 200


def test_a_link_in_the_results_is_not_followed(tmp_path):
    """A link among the results that points at another user's file: it is not given out."""
    F = the_farm(tmp_path)
    run = F.runs[("anna", give(F))]
    secret = tmp_path / "server" / "users" / "bert.txt"
    secret.write_text("bert's")
    os.makedirs(run.path("out", "job1"))
    os.symlink(secret, run.path("out", "job1", "words.txt"))
    os.symlink(tmp_path / "server" / "users", run.path("out", "job1", "all"))
    SH.put_json(run.path("claims", "done_job1.json"), {"status": "DONE"})
    assert run.ready() == []


def test_a_file_the_disk_damaged_is_not_rendered(tmp_path):
    """A stored project with a wrong byte: the next run asks for the part again (store.py: "every piece is checked against
    its sha256 when it is used again")."""
    s = ST.Store(str(tmp_path / "anna"))
    a, b = b"a" * 5000, b"b" * 5000
    shas = [hashlib.sha256(x).hexdigest() for x in (a, b)]
    for h, x in zip(shas, (a, b)):
        s.put(h, P.pack(x))
    path = s.file(shas)
    os.chmod(path, 0o600)
    with open(path, "r+b") as fh:
        fh.seek(7000)
        fh.write(b"X")
    try:
        again = s.file(shas)
    except ST.Missing:
        return
    with open(again, "rb") as fh:
        assert fh.read() == a + b, "the damaged project is rendered"


def test_a_run_that_is_being_fetched_is_not_tidied_away(tmp_path):
    """Ended eight days ago (the PC was off): the PC is back and fetches it while the hourly tidying comes."""
    F = the_farm(tmp_path)
    rid = give(F)
    run = F.runs[("anna", rid)]
    film_in(run)
    run._over = {"at": time.time() - 8 * FM.DAY, "words": ""}
    import receiver
    import threading
    httpd = receiver.Server("127.0.0.1", 0, receiver.make_handler(F))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    key = receiver.new_key(F.root, "anna")
    s = CL.Server({"address": f"127.0.0.1:{httpd.server_port}", "key": key})
    try:
        rows = s.ask("GET", f"/runs/{rid}?since=0")["files"]
        assert len(rows) == 6
        s.fetch(f"/runs/{rid}/file/{rows[0]['name']}", str(tmp_path / "f"), rows[0]["size"], rows[0]["sha"])
        F.tidy()
        s.fetch(f"/runs/{rid}/file/{rows[1]['name']}", str(tmp_path / "f"), rows[1]["size"], rows[1]["sha"])
    finally:
        s.close()
        httpd.shutdown()
        httpd.server_close()


def test_what_a_run_uses_is_never_tidied_away(tmp_path):
    F = the_farm(tmp_path)
    run = F.runs[("anna", give(F))]
    F.keep = -FM.DAY                                     # everything is old
    F.tidy()
    assert os.path.isfile(run.path("projects", "0", "p.blend")) and F.stores["anna"].made


def test_lines_that_break_leave_nothing_open(farm, state, tmp_path):
    """40 half questions: afterwards no thread, no handle and no half part is left, and a film still goes."""
    pid, key = farm.p.pid, farm.keys["anna"]

    def open_():
        return len(os.listdir(f"/proc/{pid}/fd")), len(os.listdir(f"/proc/{pid}/task"))
    farm.ask("GET", "/hello")
    time.sleep(0.2)
    before, h = open_(), hashlib.sha256(b"x" * 1000).hexdigest()
    for i in range(40):
        c = socket.create_connection(("127.0.0.1", farm.port))
        head = f"PUT /part/{h} HTTP/1.1\r\nAuthorization: Bearer {key}\r\nContent-Length: 1001\r\n\r\n"
        c.sendall((head[:i] if i % 2 else head + "r" + "x" * (i * 20)).encode())
        c.close()
    until(lambda: open_() == before, 10)
    assert farm.ask("POST", "/missing", [h]) == (200, [h])
    q = make_queue(tmp_path)
    send(state, q, wait=True)
    assert job(q)["status"] == "DONE" and frames(tmp_path) == ALL


def test_a_file_goes_on_where_the_line_broke(tmp_path):
    """Every answer breaks off after a third: put together from the pieces, never a byte twice."""
    from http.server import BaseHTTPRequestHandler, HTTPServer
    import threading
    data, asked = os.urandom(300_000), []

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            at = int(self.path.split("from=")[1])
            asked.append(at)
            self.send_response(200)
            self.send_header("Content-Length", str(len(data) - at))
            self.end_headers()
            self.wfile.write(data[at:at + 110_000])

        def log_message(self, *_a):
            pass
    httpd = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    s = CL.Server({"address": f"127.0.0.1:{httpd.server_port}", "key": "k"})
    s.fetch("/x", str(tmp_path / "f"), len(data), hashlib.sha256(data).hexdigest())
    httpd.shutdown()
    httpd.server_close()
    assert (tmp_path / "f").read_bytes() == data and len(asked) >= 3 and asked == sorted(set(asked))


@pytest.mark.parametrize("name", ["stop", "stop_now", "stop_job1"])
@pytest.mark.parametrize("when", ["sending", "opening", "rendering"])
def test_stop_at_each_stage(farm, state, tmp_path, name, when):
    """The PC's program ends by itself, the server's Blenders too, and the job says stopped."""
    q = make_queue(tmp_path, tell={"slow": 0.3}, content=os.urandom(20_000_000))
    p = send(state, q)
    until({"sending": lambda: "Sending" in job(q)["message"], "opening": lambda: farm.runs(),
           "rendering": lambda: frames(tmp_path)}[when])
    open(os.path.join(q, name), "w").close()
    if name == "stop_now":
        open(os.path.join(q, "stop"), "w").close()       # as queue.kill does
    p.wait(20)
    st = status(q)
    assert job(q)["status"] == "STOPPED" and not st["running"], st
    until(lambda: farm.runs() == [], 5)


# =====================================================================================================================
# the picture is the same as on the PC (the real app)
# =====================================================================================================================


@pytest.fixture
def app():
    bpy = pytest.importorskip("bpy")
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    from fresing_render.blender import queue, server_link
    yield types.SimpleNamespace(bpy=bpy, link=server_link, queue=queue)
    queue.PATHS_BACK.clear()
    fresing_render.unregister()


def there(app, tmp_path, blend):
    """The copy ``blend`` as the server opens it: what ``Sender.gather`` sends, in a run's folder of its own. Returns the
    folder. Whatever the PC had is out of reach (``files`` are moved, not copied)."""
    rows = app.link.outside(blend)
    run, said, full, k = tmp_path / "run", {}, {}, 0
    for row in rows["files"]:
        k += 1
        named, names = P.safe_row(row["full"], row["files"])
        for one, name in zip(row["files"], names):
            to = run / "files" / str(k) / name
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(one, to)
        said[row["said"]] = f"files/{k}/{named}"
        full.setdefault(P.pc_path(row["full"], rows["home"]), said[row["said"]])
    (run / "projects").mkdir(parents=True)
    shutil.copy(blend, run / "projects" / "p.blend")
    return str(run), {"home": rows["home"], "said": said, "full": full}


def picture(app, path, value, name):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png(value))
    im = app.bpy.data.images.load(str(path))
    im.name, im.use_fake_user = name, True
    return im


def test_two_pictures_with_one_relative_name(app, tmp_path):
    """The queue's copy lies three folders below the project, and Blender writes its "//…" anew from there: A is
    //../../../tex/logo.png in the project, B is called just that in the copy."""
    home = tmp_path / "a" / "b" / "c"
    a = picture(app, tmp_path / "tex" / "logo.png", 10, "A")
    b = picture(app, home / "tex" / "logo.png", 200, "B")
    app.bpy.ops.wm.save_as_mainfile(filepath=str(home / "crane.blend"))
    a.filepath, b.filepath = "//../../../tex/logo.png", "//tex/logo.png"
    copy = home / "renders" / "_queue" / "1" / "crane.blend"
    copy.parent.mkdir(parents=True)
    app.bpy.ops.wm.save_as_mainfile(filepath=str(copy), copy=True, relative_remap=True)
    run, rows = there(app, tmp_path, str(copy))
    app.bpy.ops.wm.open_mainfile(filepath=os.path.join(run, "projects", "p.blend"), load_ui=False, use_scripts=False)
    app.link.put_paths(rows, run)
    got = {n: open(app.bpy.path.abspath(app.bpy.data.images[n].filepath), "rb").read() for n in "AB"}
    assert got["A"] == png(10)
    assert got["B"] == png(200), "B shows A's picture"


def test_a_still_and_a_row_of_pictures_from_one_file(app, tmp_path):
    """The same first file used as one picture and as a row of pictures: the whole row goes along."""
    for f in (1, 2, 3):
        (tmp_path / f"no_{f:03d}.png").write_bytes(png(f))
    for name, source in (("a still", "FILE"), ("b row", "SEQUENCE")):
        im = app.bpy.data.images.load(str(tmp_path / "no_001.png"), check_existing=False)
        im.name, im.source, im.use_fake_user = name, source, True
    rows = app.link.outside(str(tmp_path / "c.blend"))["files"]
    assert sorted(os.path.basename(f) for r in rows for f in r["files"])[-1] == "no_003.png", rows


def test_a_row_of_jp2_pictures(app, tmp_path):
    for f in (1, 2, 3):
        (tmp_path / f"no_{f:03d}.jp2").write_bytes(b"x")
    im = app.bpy.data.images.new("row", 4, 4)
    im.source, im.filepath_raw, im.use_fake_user = "SEQUENCE", str(tmp_path / "no_001.jp2"), True
    rows = app.link.outside(str(tmp_path / "c.blend"))["files"]
    assert [len(r["files"]) for r in rows] == [3], rows


def test_a_baked_folder_goes_along_or_is_refused(app, tmp_path):
    """An ocean / liquid / smoke baked into a folder: the PC draws it, the server has none of it."""
    bpy = app.bpy
    bpy.ops.mesh.primitive_plane_add()
    (tmp_path / "bake").mkdir()
    (tmp_path / "bake" / "disp_0001.exr").write_bytes(b"x")
    m = bpy.context.object.modifiers.new("o", "OCEAN")
    m.filepath = str(tmp_path / "bake")
    rows = app.link.outside(str(tmp_path / "c.blend"))
    assert rows["files"] or rows["cache"] or rows["refuse"], "it is left out without a word"


def test_letters_in_the_users_own_font(app, tmp_path):
    """A 3D text in a font file of the PC: the server must draw the same letters."""
    bpy = app.bpy
    font = next((p for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
                             "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf") if os.path.isfile(p)), None)
    if font is None:
        pytest.skip("no font file on this machine")
    pc = tmp_path / "pc"
    pc.mkdir()
    shutil.copy(font, pc / "own.ttf")

    def points():
        bpy.context.scene.frame_set(2)
        ob = bpy.data.objects["T"].evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ob.to_mesh()
        n = len(me.vertices)
        ob.to_mesh_clear()
        return n
    bpy.ops.object.text_add()
    bpy.context.object.name, bpy.context.object.data.body = "T", "Mill 400"
    bpy.context.object.data.font = bpy.data.fonts.load(str(pc / "own.ttf"))
    want = points()
    copy = str(pc / "copy.blend")
    bpy.ops.wm.save_as_mainfile(filepath=copy, copy=True)
    run, rows = there(app, tmp_path, copy)
    os.rename(pc, tmp_path / "another machine")
    bpy.ops.wm.open_mainfile(filepath=os.path.join(run, "projects", "p.blend"), load_ui=False, use_scripts=False)
    app.link.put_paths(rows, run)
    got = points()
    print(want, got, [f.filepath for f in bpy.data.fonts])
    assert got == want, "other letters than on the PC"


def test_a_scenes_brand_kit_goes_along(app, tmp_path, monkeypatch):
    """A saved scene "Exhibition stand" with a customer's kit from the user's Brand kits folder; the open project shows
    another background. The server knows no such folder: it would build the stand with Fresing's name and logo."""
    from fresing_render.blender import showroom_looks
    from fresing_render.core import brand
    kits = tmp_path / "kits"
    kits.mkdir()
    monkeypatch.setenv("FRESING_BRAND_KITS_DIR", str(kits))
    brand.save_kit(str(kits), brand.BrandKit(name="Acme", color1="#112233", color2="#445566"))
    s = app.bpy.context.scene.fresing
    s["env_stand_kit"] = "Acme"
    assert showroom_looks.kit(app.bpy.context.scene).name == "Acme"
    shot = s.shots.add()
    shot.name, shot.world = "Stand", json.dumps({"background": "SHOWROOM", "env_stand_kit": "Acme"})
    app.bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "c.blend"), copy=True)
    run, rows = there(app, tmp_path, str(tmp_path / "c.blend"))
    monkeypatch.setenv("FRESING_BRAND_KITS_DIR", str(tmp_path / "none on the server"))
    refuse = app.link.outside(str(tmp_path / "c.blend"))["refuse"]
    app.link.put_paths(rows, run)
    assert refuse or showroom_looks.kit(app.bpy.context.scene).name == "Acme", "the stand gets another brand"


def test_python_drivers_the_pc_runs(app, tmp_path):
    """This user lets projects run Python (Preferences > Save & Load > Auto Run): his driver moves a part in the PC's
    renderer. The server opens every project with scripts off: it must say so, or the part stands still there."""
    bpy = app.bpy
    fp = bpy.context.preferences.filepaths
    old = fp.use_scripts_auto_execute
    fp.use_scripts_auto_execute = True
    try:
        bpy.ops.object.empty_add()
        d = bpy.context.object.driver_add("location", 0).driver
        d.type, d.expression = "SCRIPTED", "len(bpy.data.objects) + frame"
        assert not d.is_simple_expression
        rows = app.link.outside(str(tmp_path / "c.blend"))
    finally:
        fp.use_scripts_auto_execute = old
    assert rows["refuse"] or [k for k in rows if k not in ("home", "files", "cache", "refuse")], "nobody is told"
