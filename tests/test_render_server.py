"""Task 0878a: the render server's two halves in processes of their own, with a stand-in for Blender (render_farm.FAKE):
what 0789 tried (stop and go on, a killed Blender, a server that goes away, a PC that goes off) and what it left open (a
Blender that hangs, files once, deleting, who may ask). The real Blenders: test_render_server_app.py."""

import errno
import hashlib
import json
import os
import re
import signal
import socket
import subprocess
import sys
import threading
import time

import pytest
import render_farm as RF
from render_farm import frames, job, make_queue, png, send, status, until

sys.path.insert(0, RF.ROOT)
sys.path.insert(0, RF.SERVER)
import client as C  # noqa: E402
import farm as FM  # noqa: E402
import parts as P  # noqa: E402
import share as S  # noqa: E402
import store as ST  # noqa: E402

ALL = list(range(1, RF.N + 1))


@pytest.fixture()
def farm(tmp_path):
    f = RF.Farm(tmp_path)
    yield f
    f.off()


@pytest.fixture()
def state(farm, tmp_path):
    return farm.state_file(tmp_path)


# ---------------------------------------------------------------------------------------------------------------------
# a film there and back
# ---------------------------------------------------------------------------------------------------------------------

def test_a_film_comes_back_and_the_server_keeps_no_run(farm, state, tmp_path):
    q = make_queue(tmp_path)
    send(state, q, wait=True)
    j = job(q)
    assert (j["status"], j["message"], j["progress"]) == ("DONE", "Saved film_job1.mp4", 100.0)
    assert j["output"] == str(tmp_path / "out" / "film_job1.mp4") and os.path.isfile(j["output"])
    assert frames(tmp_path) == ALL
    assert (tmp_path / "out" / "film_job1" / "frame_0003.png").read_bytes() == png(3)
    assert json.load(open(os.path.join(q, "done_job1.json")))["output"] == j["output"]
    assert status(q)["running"] is False and farm.runs() == []
    assert not [p for p in (tmp_path / "out").rglob("*.coming")]


def test_both_cards_share_the_film_and_the_faster_does_more(farm, state, tmp_path):
    q = make_queue(tmp_path, tell={"slow": 0.15})
    p = send(state, q)
    rows = []
    while p.poll() is None:
        try:                                      # (looked up each time: a run's folder has another name until all of it has come)
            rows = open(os.path.join(farm.runs()[0], "made.txt")).read().split("\n")[:-1] or rows
        except (OSError, IndexError):
            pass
        time.sleep(0.02)
    rows = [r.split(" by ") for r in rows]
    assert len({f for f, _c in rows}) == len(rows)                   # no frame twice
    by = [c for _f, c in rows]
    assert by.count("1") > by.count("0") > 0
    assert job(q)["status"] == "DONE" and frames(tmp_path) == ALL


def test_a_card_more_needs_nothing_from_the_app(tmp_path):
    farm = RF.Farm(tmp_path, cards=4)
    try:
        q = make_queue(tmp_path)
        send(farm.state_file(tmp_path), q, wait=True)
        assert job(q)["status"] == "DONE" and frames(tmp_path) == ALL
    finally:
        farm.off()


def test_the_second_time_only_what_changed_is_sent(farm, state, tmp_path):
    old = os.urandom(20_000_000)
    q1 = make_queue(tmp_path, "q1", content=old)
    send(state, q1, wait=True)
    new = bytearray(old)
    new[9_000_000:9_000_010] = b"0123456789"
    q2 = make_queue(tmp_path, "q2", content=bytes(new), jobs=[{"id": "job2"}])
    send(state, q2, wait=True)
    notes = [json.load(open(os.path.join(q, "server_run.json"))) for q in (q1, q2)]
    assert notes[0]["new_bytes"] >= 20_000_000 and notes[1]["new_bytes"] <= P.BIG
    store = os.path.join(farm.root, "users", "anna")
    assert os.listdir(os.path.join(store, "parts")) == []           # files once on the disk: no parts beside them
    size = sum(os.path.getsize(os.path.join(store, "files", n)) for n in os.listdir(os.path.join(store, "files")))
    assert size < 21_000_000                                         # and the older state of the project is gone


def test_a_late_start_and_no_sleep_after_it(farm, state, tmp_path):
    q = make_queue(tmp_path, start_at=time.time() + 2.0, when_done="shutdown")
    send(state, q)
    until(lambda: "Waits for the start at" in job(q)["message"])
    assert farm.runs() == []
    until(lambda: not status(q).get("running", True))
    assert job(q)["status"] == "DONE"
    assert status(q)["ending"]["result"] == "kept on" and "server" in status(q)["ending"]["why"]


def test_the_customers_folder_a_copy_and_a_picture(farm, state, tmp_path):
    fin = tmp_path / "Bridge – for the customer"
    jobs = [{"finished_dir": str(fin), "also_dir": str(tmp_path / "also")},
            {"id": "job2", "kind": "STILL", "shot": "View"}]
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "view.png").write_bytes(b"an older picture")
    q = make_queue(tmp_path, jobs=jobs)
    send(state, q, wait=True)
    j = job(q)
    assert j["output"] == str(fin / "film_job1.mp4") and os.path.isfile(j["output"])
    assert "for the customer" in j["message"] and j["message"].endswith("(and a copy)")
    assert os.listdir(tmp_path / "also") == ["film_job1.mp4"]
    k = job(q, "job2")                                              # never over an earlier picture of that name
    assert (tmp_path / "out" / "view.png").read_bytes() == b"an older picture"
    assert k["output"] == str(tmp_path / "out" / "view_002.png") and k["message"] == "Saved view_002.png"


# ---------------------------------------------------------------------------------------------------------------------
# what goes wrong
# ---------------------------------------------------------------------------------------------------------------------

def test_stop_and_go_on(farm, state, tmp_path):
    q = make_queue(tmp_path, tell={"slow": 0.2}, jobs=[{}, {"id": "job2"}])
    send(state, q)
    until(lambda: len(frames(tmp_path)) >= 2)
    open(os.path.join(q, "stop"), "w").close()
    until(lambda: not status(q)["running"])
    assert job(q)["status"] == "STOPPED"
    assert (job(q, "job2")["status"], job(q, "job2")["message"]) == ("WAITING", "Waiting")    # Stop: only what renders
    n = len(frames(tmp_path))
    assert 2 <= n < RF.N
    q2 = make_queue(tmp_path, "q2")
    send(state, q2, wait=True)
    assert job(q2)["status"] == "DONE" and frames(tmp_path) == ALL
    assert (tmp_path / "out" / "film_job1" / "frame_0001.png").read_bytes() == png(1)


def test_stop_now_ends_it_at_once(farm, state, tmp_path):
    q = make_queue(tmp_path, tell={"slow": 20.0})
    send(state, q)
    until(lambda: farm.runs() and job(q)["status"] == "RUNNING")
    t0 = time.time()
    for n in ("stop_now", "stop"):
        open(os.path.join(q, n), "w").close()
    until(lambda: not status(q)["running"])
    assert time.time() - t0 < 8 and job(q)["status"] == "STOPPED"


def test_one_job_taken_out_the_others_go_on(farm, state, tmp_path):
    q = make_queue(tmp_path, tell={"slow": 0.2}, jobs=[{}, {"id": "job2"}])
    send(state, q)
    until(lambda: job(q)["status"] == "RUNNING")
    open(os.path.join(q, "skip_job2"), "w").close()
    until(lambda: not status(q)["running"])
    assert job(q)["status"] == "DONE"
    assert (job(q, "job2")["status"], job(q, "job2")["message"]) == ("STOPPED", "Removed from the queue")


def test_a_killed_blender_loses_at_most_its_frame(farm, state, tmp_path):
    q = make_queue(tmp_path, tell={"die": [5, 1]})
    send(state, q, wait=True)
    assert job(q)["status"] == "DONE" and frames(tmp_path) == ALL


def test_a_frame_that_always_stops_blender_is_named_the_rest_is_kept(farm, state, tmp_path):
    q = make_queue(tmp_path, tell={"die": [5, 99]})
    send(state, q, wait=True)
    j = job(q)
    # (4: the other card had taken it once more before the third stop was counted)
    assert j["status"] == "FAILED" and re.search("Picture 5 stopped the server's Blender [34] times", j["message"]), j
    assert frames(tmp_path) == [f for f in ALL if f != 5]


def test_a_blender_that_hangs_is_started_again(tmp_path):
    farm = RF.Farm(tmp_path, cards=1, extra=("--quiet", "3"))
    try:
        q = make_queue(tmp_path, tell={"hang": 4})
        t0 = time.time()
        send(farm.state_file(tmp_path), q, wait=True)
        assert job(q)["status"] == "DONE" and frames(tmp_path) == ALL and time.time() - t0 < 60
    finally:
        farm.off()


def test_a_bad_card_sits_out_the_other_goes_on(farm, state, tmp_path):
    q = make_queue(tmp_path, tell={"die_card": 0})
    send(state, q, wait=True)
    assert job(q)["status"] == "DONE" and frames(tmp_path) == ALL
    q = make_queue(tmp_path, "q2", tell={"no_card": 1}, jobs=[{"id": "job2"}])
    send(state, q, wait=True)
    assert job(q, "job2")["status"] == "DONE" and frames(tmp_path, "job2") == ALL
    q = make_queue(tmp_path, "q3", tell={"no_card": "all"}, jobs=[{"id": "job3"}])
    send(state, q, wait=True)
    assert (job(q, "job3")["status"], job(q, "job3")["message"]) == ("FAILED", "Out of memory")


def test_the_server_goes_away_and_comes_back(farm, state, tmp_path):
    q = make_queue(tmp_path, tell={"slow": 0.2})
    p = send(state, q)
    until(lambda: len(frames(tmp_path)) >= 2)
    farm.off()
    until(lambda: "does not answer since" in job(q)["message"])
    assert p.poll() is None and status(q)["running"]
    farm.on()
    p.wait(60)
    assert job(q)["status"] == "DONE" and frames(tmp_path) == ALL


def test_stopped_while_the_server_is_away_it_hears_so_later(farm, state, tmp_path):
    q = make_queue(tmp_path, tell={"slow": 0.4})
    p = send(state, q)
    until(lambda: len(frames(tmp_path)) >= 1)
    farm.off()
    until(lambda: "does not answer" in job(q)["message"])
    open(os.path.join(q, "stop"), "w").close()
    p.wait(20)
    assert job(q)["status"] == "STOPPED"
    farm.on()                                                       # it goes on with the run: nobody told it
    q2 = make_queue(tmp_path, "q2", jobs=[{"id": "job2", "kind": "STILL"}])
    old = farm.runs()[0]
    send(state, q2, wait=True)
    assert job(q2, "job2")["status"] == "DONE" and os.path.exists(os.path.join(old, "stop_now"))


def test_the_pc_goes_off_and_the_server_goes_on(farm, state, tmp_path):
    q = make_queue(tmp_path, tell={"slow": 0.1})
    p = send(state, q)
    until(lambda: len(frames(tmp_path)) >= 2)
    p.kill()
    p.wait()
    run = farm.runs()[0]
    until(lambda: os.path.exists(os.path.join(run, "over.json")))
    assert len(frames(tmp_path)) < RF.N
    one = tmp_path / "out" / "film_job1" / f"frame_{frames(tmp_path)[0]:04d}.png"
    before = one.stat().st_mtime_ns
    send(state, q, wait=True)
    assert job(q)["status"] == "DONE" and frames(tmp_path) == ALL and farm.runs() == []
    assert one.stat().st_mtime_ns == before                          # not fetched twice


def test_a_new_start_takes_over_what_the_old_run_made(farm, state, tmp_path):
    """The PC's queue lost that run (the project was started again): its frames are not rendered twice."""
    q = make_queue(tmp_path, tell={"slow": 0.1})
    p = send(state, q)
    until(lambda: len(frames(tmp_path)) >= 3)
    p.kill()
    p.wait()
    run = farm.runs()[0]
    until(lambda: os.path.exists(os.path.join(run, "over.json")))
    q2 = make_queue(tmp_path, "q2", tell={"slow": 30.0})            # (it would take minutes to render one)
    send(state, q2, wait=True)
    assert job(q2)["status"] == "DONE" and frames(tmp_path) == ALL and farm.runs() == []


def test_the_pcs_own_frames_are_used_and_a_changed_film_starts_again(farm, state, tmp_path):
    d = tmp_path / "out" / "film_job1"
    d.mkdir(parents=True)
    (d / "fingerprint.txt").write_text("same")
    for f in range(1, 10):
        (d / f"frame_{f:04d}.png").write_bytes(png(100 + f))
    send(state, make_queue(tmp_path), wait=True)
    assert (d / "frame_0009.png").read_bytes() == png(109) and (d / "frame_0010.png").read_bytes() == png(10)
    q = make_queue(tmp_path, "q2", tell={"print": "another film"})
    send(state, q, wait=True)
    assert job(q)["status"] == "DONE" and (d / "frame_0009.png").read_bytes() == png(9)
    assert (d / "fingerprint.txt").read_text() == "another film"


def test_the_pcs_disk_is_full(farm, state, tmp_path):
    """The write of frame 6 is refused as a full disk does: the job stops with the reason, the server is told."""
    q = make_queue(tmp_path, tell={"slow": 0.1})
    code = ("import sys, errno, builtins, runpy\n"
            f"sys.path.insert(0, {RF.SERVER!r})\n"
            "import client\nreal = client.Server.fetch\nn = [0]\n"
            "def fetch(self, *a):\n"
            "    n[0] += 1\n"
            "    if n[0] > 5:\n        raise OSError(errno.ENOSPC, 'No space left on device')\n"
            "    return real(self, *a)\n"
            "client.Server.fetch = fetch\n"
            f"sys.argv = ['sender.py', {q!r}, {state!r}]\n"
            f"runpy.run_path({os.path.join(RF.SERVER, 'sender.py')!r}, run_name='__main__')\n")
    subprocess.run([sys.executable, "-c", code], env=dict(os.environ, FRESING_SENDER_LOOK="0.05"), timeout=60)
    j = job(q)
    assert j["status"] == "STOPPED" and "the disk is full" in j["message"] and "Render again" in j["message"], j
    assert len(frames(tmp_path)) == 4                          # (the first file is the film's stamp)


def test_a_copy_without_its_list_is_refused_in_words(farm, state, tmp_path):
    q = make_queue(tmp_path, jobs=[{}, {"id": "job2", "kind": "STILL"}])
    os.remove(os.path.join(q, "p é.blend.outside.json"))
    send(state, q, wait=True)
    assert "open the project and add the job again" in job(q)["message"] and farm.runs() == []
    q = make_queue(tmp_path, "q2")
    with open(os.path.join(q, "p é.blend.outside.json"), "w") as fh:
        json.dump({"home": q, "files": [], "cache": [], "refuse": "linked parts"}, fh)
    send(state, q, wait=True)
    assert (job(q)["status"], job(q)["message"]) == ("FAILED", "linked parts")


# ---------------------------------------------------------------------------------------------------------------------
# who may ask, and what
# ---------------------------------------------------------------------------------------------------------------------

def test_another_version_is_refused_before_anything_is_sent(farm, state, tmp_path):
    q = make_queue(tmp_path, app="2.0")
    send(state, q, wait=True)
    assert "does not have Fresing Render 2.0, only 1.0" in job(q)["message"]
    assert os.listdir(os.path.join(farm.root, "users")) in ([], ["anna"]) and farm.runs() == []
    store = os.path.join(farm.root, "users", "anna", "parts")
    assert not os.path.isdir(store) or os.listdir(store) == []
    q = make_queue(tmp_path, "q2", blender="4")
    send(state, q, wait=True)
    assert "renders with Blender 5, this PC has 4" in job(q)["message"]


def test_a_wrong_key_gets_nothing(farm, tmp_path):
    for key in ("", "wrong", "x" * 5000):
        for method, path, data in (("GET", "/hello", b""), ("POST", "/runs", {}), ("PUT", "/part/" + "0" * 64, b"r1"),
                                   ("GET", "/etc/passwd", b"")):
            code, d = farm.ask(method, path, data, key=key)
            assert (code, d) == (401, {"error": "it does not know this PC's key"})
    q = make_queue(tmp_path)
    send(farm.state_file(tmp_path, key="wrong"), q, wait=True)
    assert job(q)["status"] == "FAILED" and "does not know this PC's key" in job(q)["message"]


def test_the_key_is_kept_nowhere_on_the_server(farm):
    for d, _dirs, names in os.walk(farm.root):
        for n in names:
            data = open(os.path.join(d, n), "rb").read()
            assert not [k for k in farm.keys.values() if k.encode() in data], n
    old = farm.keys["anna"]
    new = farm.new_key("anna")                                      # a new key: the old one stops working at once
    assert farm.ask("GET", "/hello", key=old)[0] == 401 and farm.ask("GET", "/hello", key=new)[1]["user"] == "anna"
    assert farm.ask("GET", "/hello", user="bert")[1]["user"] == "bert"


def test_one_user_does_not_see_anothers_run(farm, state, tmp_path):
    q = make_queue(tmp_path, tell={"slow": 0.3})
    p = send(state, q)
    until(lambda: len(frames(tmp_path)) >= 1)
    rid = os.path.basename(farm.runs()[0])
    name = f"out/job1/film_job1/frame_{frames(tmp_path)[0]:04d}.png"
    assert farm.ask("GET", f"/runs/{rid}/file/{name}")[0] == 200
    for method, path in (("GET", f"/runs/{rid}"), ("GET", f"/runs/{rid}/file/{name}"), ("GET", f"/runs/{rid}/log"),
                         ("POST", f"/runs/{rid}/stop_now"), ("DELETE", f"/runs/{rid}")):
        assert farm.ask(method, path, user="bert")[0] == 404
    assert farm.ask("POST", "/frames", ["job1"], user="bert") == (200, {})
    sha = P.parts(os.path.join(q, "p é.blend"))[0][0]               # nor whether another has the same file
    assert farm.ask("POST", "/missing", [sha], user="bert")[1] == [sha]
    assert farm.ask("POST", "/missing", [sha])[1] == []
    p.wait(60)
    assert job(q)["status"] == "DONE"


def test_two_pcs_at_once(farm, tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    rows = []
    for user, d in (("anna", tmp_path / "a"), ("bert", tmp_path / "b")):
        q = make_queue(d, tell={"slow": 0.02}, content=os.urandom(3_000_000))
        rows.append((d, q, send(farm.state_file(d, user), q)))
    for d, q, p in rows:
        p.wait(90)
        assert job(q)["status"] == "DONE" and frames(d) == ALL
    assert farm.runs("anna") == farm.runs("bert") == []


def manifest(**more):
    sha = hashlib.sha256(b"x").hexdigest()
    m = {"protocol": P.PROTOCOL, "id": "abcd1234", "app": "1.0", "blender": "5",
         "files": [{"to": "projects/0/p.blend", "parts": [sha]}],
         "jobs": [{"id": "job1", "kind": "STILL", "blend": "projects/0/p.blend"}], "outside": {}}
    m.update(more)
    return m


@pytest.mark.parametrize("to", ["../evil", "projects/../../evil.blend", "/etc/passwd", "projects/0/..", "files/1/a\0b",
                                "files/1/con.txt", "files/1/a:b", "files/1/..\\x", "manifest.json", "claims/a/b",
                                "files//x", "out/job1/film/frame_0001.exe", "out/other/film/frame_0001.png",
                                "files/1/" + "x" * 300, "files/1/x.", "files/1/x ", 7, None, "files/1/\ud800"])
def test_evil_names_from_a_pc(farm, to):
    assert P.check_manifest(manifest()) == ""
    m = manifest()
    m["files"].append({"to": to, "parts": []})
    assert "file name" in P.check_manifest(m)
    farm.ask("PUT", "/part/" + hashlib.sha256(b"x").hexdigest(), b"rx")
    code, d = farm.ask("POST", "/runs", m)
    assert code == 409 and "file name" in d["error"], d
    assert farm.runs() == []


@pytest.mark.parametrize("more", [
    {"id": "../../x"}, {"id": 5}, {"jobs": []}, {"jobs": [{"id": "job1", "kind": "STILL", "blend": "projects/1/no.blend"}]},
    {"jobs": [{"id": "../x", "kind": "STILL", "blend": "projects/0/p.blend"}]},
    {"jobs": [{"id": "job1", "kind": "RUN", "blend": "projects/0/p.blend"}]},
    {"jobs": [{"id": "job1", "kind": "STILL", "blend": "projects/0/p.blend", "scale": "9" * 99}]},
    {"outside": {"projects/0/p.blend": {"home": "/x", "said": {"a": "../../etc/passwd"}, "full": {}}}},
    {"outside": {"projects/0/p.blend": {"home": "/x", "said": {"a": "projects/0/../../../x"}, "full": {}}}},
    {"outside": 3}, {"files": {}}, {"protocol": 99}])
def test_evil_lists_from_a_pc(farm, more):
    farm.ask("PUT", "/part/" + hashlib.sha256(b"x").hexdigest(), b"rx")
    code, d = farm.ask("POST", "/runs", manifest(**more))
    assert code == 409 and d["error"] and farm.runs() == []
    assert farm.ask("GET", "/hello")[0] == 200


def test_half_and_damaged_parts(farm):
    data = b"abc" * 1000
    sha = hashlib.sha256(data).hexdigest()
    assert farm.ask("PUT", "/part/" + sha, P.pack(data)[:-9])[0] == 422
    assert farm.ask("PUT", "/part/" + sha, b"r" + data[:-1])[0] == 422
    bomb = b"z" + __import__("zlib").compress(b"\0" * (P.BIG * 20))
    assert farm.ask("PUT", "/part/" + sha, bomb)[0] == 422
    s = socket.create_connection(("127.0.0.1", farm.port))           # a line that breaks off in the middle
    s.sendall(f"PUT /part/{sha} HTTP/1.1\r\nAuthorization: Bearer {farm.keys['anna']}\r\nContent-Length: 3001\r\n\r\nrabc"
              .encode())
    s.close()
    time.sleep(0.2)
    assert farm.ask("POST", "/missing", [sha])[1] == [sha]
    assert farm.ask("PUT", "/part/" + sha, P.pack(data))[0] == 200 and farm.ask("POST", "/missing", [sha])[1] == []
    assert farm.ask("POST", "/runs", manifest())[1] == {"error": "parts of the project are not on the server",
                                                        "missing": True}


@pytest.mark.parametrize("path", ["../../../keys.json", "..%2f..%2f..%2f..%2fkeys.json", "manifest.json",
                                  "projects/0/p%20%C3%A9.blend", "%2fetc%2fpasswd", "claims/done_job1.json"])
def test_only_results_are_given_out(farm, state, tmp_path, path):
    q = make_queue(tmp_path, tell={"slow": 0.2})
    p = send(state, q)
    until(lambda: len(frames(tmp_path)) >= 1)
    rid = os.path.basename(farm.runs()[0])
    assert farm.ask("GET", f"/runs/{rid}/file/{path}")[0] == 404
    open(os.path.join(q, "stop_now"), "w").close()
    p.wait(30)


def test_the_servers_disk_is_full(tmp_path):
    farm = RF.Farm(tmp_path, extra=("--keep-free", "1000000"))      # (as if: it wants more free than there is)
    try:
        q = make_queue(tmp_path)
        send(farm.state_file(tmp_path), q, wait=True)
        assert job(q)["status"] == "FAILED" and "its disk is full" in job(q)["message"], job(q)
    finally:
        farm.off()


def test_unconfirmed_pictures_outlive_the_project_cache(tmp_path):
    farm = RF.Farm(tmp_path, extra=("--keep-days", str(2.0 / 86400)))
    try:
        q = make_queue(tmp_path)
        p = send(farm.state_file(tmp_path), q)
        until(lambda: os.path.exists(os.path.join(q, "server_run.json"))
              and json.load(open(os.path.join(q, "server_run.json")))["started"])
        p.kill()
        p.wait()
        run = farm.runs()[0]
        until(lambda: os.path.exists(os.path.join(run, "over.json")))
        time.sleep(3)
        assert farm.runs() == [run]
        send(farm.state_file(tmp_path), q, wait=True)
        assert job(q)["status"] == "DONE" and frames(tmp_path) == ALL and not farm.runs()
    finally:
        farm.off()


def test_only_on_a_private_address(tmp_path):
    for a in ("127.0.0.1", "10.1.2.3", "172.16.0.1", "192.168.1.9", "100.64.0.1", "169.254.3.4", "fd7a:115c::1", "::1",
              "fe80::1%eth0", "::ffff:10.0.0.1"):
        assert P.private(a), a
    for a in ("8.8.8.8", "0.0.0.0", "::", "172.32.0.1", "100.128.0.1", "2001:db8::1", "192.0.2.1", "::ffff:8.8.8.8", "",
              "localhost", "192.168.1"):
        assert not P.private(a), a
    run = subprocess.run([sys.executable, os.path.join(RF.SERVER, "receiver.py"), "--root", str(tmp_path / "r"),
                          "--address", "0.0.0.0"], capture_output=True, text=True, timeout=30)
    assert run.returncode == 2 and "only listens on a private address" in run.stdout


def test_the_pc_never_sends_to_a_public_address(monkeypatch):
    tried = []
    monkeypatch.setattr(socket.socket, "connect", lambda self, where: tried.append(where))
    with pytest.raises(C.Refused, match="public one"):
        C.Server({"address": "8.8.8.8", "key": "secret"}).ask("GET", "/hello")
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(2, 1, 6, "", ("93.184.216.34", 8789))])
    with pytest.raises(C.Refused, match="public one"):
        C.Server({"address": "http://render.example.com", "key": "secret"}).ask("GET", "/hello")
    assert tried == []


def test_addresses_as_people_type_them():
    for text, want in (("192.168.1.20", ("192.168.1.20", 8789)), (" http://box:9000/ ", ("box", 9000)),
                       ("[fd7a::1]:80", ("fd7a::1", 80)), ("fd7a::1", ("fd7a::1", 8789))):
        assert C.split_address(text) == want
    for text in ("", None, "https://box", "http://user@box", "box:99999", "a b", "box/path", "box:x"):
        with pytest.raises(C.Refused):
            C.split_address(text)


class Liar(threading.Thread):
    """A "server" that answers what the test wants."""

    def __init__(self, answer):
        super().__init__(daemon=True)
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def any(self):
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                data = answer(self.command, self.path)
                data = data if isinstance(data, bytes) else json.dumps(data).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            do_GET = do_POST = do_PUT = do_DELETE = any

            def log_message(self, *a):
                pass
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.port = self.httpd.server_port
        self.start()

    def run(self):
        self.httpd.serve_forever()


def lied(tmp_path, name, data, sha=None, size=None):
    """How the job ends when the server offers ``name`` with ``data``."""
    asked = []

    def answer(do, path):
        asked.append(path)
        if path == "/hello":
            return {"user": "anna"}
        if path == "/missing":
            return []
        if path == "/frames":
            return {}
        if "/file/" in path:
            return data
        if do == "GET":
            return {"over": False, "epoch": "e", "jobs": {}, "files": [
                {"name": name, "size": len(data) if size is None else size,
                 "sha": sha or hashlib.sha256(data).hexdigest()}] if path.endswith("since=0") else []}
        return {}
    liar = Liar(answer)
    q = make_queue(tmp_path)
    conf = tmp_path / "s" / "fresing_server.json"
    conf.parent.mkdir()
    conf.write_text(json.dumps({"address": f"127.0.0.1:{liar.port}", "key": "k"}))
    send(str(conf), q, wait=True)
    liar.httpd.shutdown()
    return job(q), asked


def test_a_frame_that_comes_back_damaged(tmp_path):
    good = png(1)
    j, asked = lied(tmp_path, "out/job1/film_job1/frame_0001.png", good[:-3] + b"abc", sha=hashlib.sha256(good).hexdigest())
    assert j["status"] == "FAILED" and "arrived damaged 3 times" in j["message"]
    assert len([p for p in asked if "/file/" in p]) == 3 and frames(tmp_path) == []
    assert not list((tmp_path / "out").rglob("*.coming"))


def test_a_frame_that_is_no_whole_picture(tmp_path):
    j, _asked = lied(tmp_path, "out/job1/film_job1/frame_0001.png", png(1)[:-20])       # whole on the way, broken there
    assert j["status"] == "FAILED" and frames(tmp_path) == [], j


@pytest.mark.parametrize("name", ["out/job1/../../evil.png", "../evil.png", "out/job1/evil.exe", "out/job1/a.bat", "/evil.png",
                                  "out/job1/con.png", "out/other/x.png", "out/job1/a\\..\\b.png", "out/job1", 5,
                                  "out/job1/x.png:s.png", "fin/job1/x.lnk"])
def test_evil_names_from_a_server(tmp_path, name):
    j, _asked = lied(tmp_path, name, png(1))
    assert j["status"] == "FAILED" and "does not take" in j["message"], j
    assert not [p for p in tmp_path.rglob("*evil*")] and not (tmp_path / "out" / "job1").exists()


def test_hello_for_the_settings(farm, state, tmp_path):
    def ask(path):
        run = subprocess.run([sys.executable, os.path.join(RF.SERVER, "sender.py"), "--hello", path], capture_output=True,
                             text=True, timeout=60)
        return json.loads(run.stdout)
    d = ask(state)
    assert d["cards"] == 2 and d["apps"] == {"1.0": "5"} and d["user"] == "anna"
    farm.off()
    assert "does not answer" in ask(state)["error"]


# ---------------------------------------------------------------------------------------------------------------------
# the pieces
# ---------------------------------------------------------------------------------------------------------------------

def test_cuts_follow_the_blocks_of_a_blend(tmp_path):
    import struct

    def blend(sizes):
        out = b"BLENDER17-01v0502"
        for i, n in enumerate(sizes):
            out += b"DATA" + struct.pack("<iq", i, 0) + struct.pack("<q", n) + struct.pack("<q", 1) + bytes([i % 251]) * n
        return out + b"ENDB" + b"\0" * 28
    a, b = tmp_path / "a.blend", tmp_path / "b.blend"
    a.write_bytes(blend([100, 3_000_000, 50, 60, 9_000_000, 10, 2_000_000]))
    b.write_bytes(blend([5000, 3_000_000, 50, 60, 9_000_000, 10, 2_000_000]))      # the file grew at its start
    pa, pb = P.parts(str(a)), P.parts(str(b))
    assert sum(n for _h, _at, n in pa) == a.stat().st_size and [r[1] for r in pa] == sorted(r[1] for r in pa)
    new = {h for h, _at, _n in pb} - {h for h, _at, _n in pa}
    assert sum(n for h, _at, n in pb if h in new) < 20_000
    for text in (b"", b"BLENDER17-01v0502", b"BLENDER17-01v0502" + b"\xff" * 5000, b"x" * (P.BIG + 5)):
        a.write_bytes(text)
        assert sum(n for _h, _at, n in P.parts(str(a))) == len(text)


def test_paths_as_the_pc_reads_them():
    f = P.pc_path
    assert f("//..\\tex\\A.png", r"C:\Proj\copy") == f("C:/proj/tex/a.PNG", r"C:\Proj\copy") == "c:\\proj\\tex\\a.png"
    assert f("//../a.png", "/home/x/copy") == "/home/x/a.png" != f("/home/x/A.png", "/home/x/copy")
    assert f(r"\\nas\share\a.png", r"\\nas\share\copy") == f("//a.png", r"\\nas\share")


def test_a_store_that_lost_something_asks_again(tmp_path):
    st = ST.Store(str(tmp_path / "u"))
    data = [os.urandom(1000), os.urandom(2000)]
    shas = [hashlib.sha256(d).hexdigest() for d in data]
    for h, d in zip(shas, data):
        st.put(h, P.pack(d))
    path = st.file(shas)
    assert open(path, "rb").read() == b"".join(data) and st.missing(shas) == []
    os.chmod(path, 0o600)
    with open(path, "r+b") as fh:                                   # the disk lost a byte of the second piece
        fh.seek(1500)
        fh.write(b"??")
    with pytest.raises(ST.Missing):
        st.file([shas[1]])
    assert shas[1] in st.missing(shas)
    again = ST.Store(str(tmp_path / "u"))                           # and after a start of the server
    assert set(again.missing(shas)) == set(st.missing(shas))


def test_a_full_disk_leaves_nothing_half(tmp_path, monkeypatch):
    st = ST.Store(str(tmp_path / "u"))
    d = os.urandom(5000)
    h = hashlib.sha256(d).hexdigest()
    st.put(h, P.pack(d))

    def full(*_a):
        raise OSError(errno.ENOSPC, "No space left on device")
    monkeypatch.setattr(ST.os, "fsync", full)
    with pytest.raises(OSError):
        st.file([h])
    monkeypatch.undo()
    assert os.listdir(st.files) == [] and st.missing([h]) == []
    assert open(st.file([h]), "rb").read() == d


def test_a_claim_is_one_cards_only(tmp_path):
    a, b = S.Share(str(tmp_path), "j", 0), S.Share(str(tmp_path), "j", 1)
    assert a.take(3) and not b.take(3) and b.taken(3)
    a.free()
    assert b.take(3)
    gen = a.film(1, 4, lambda f: str(tmp_path / f"f{f}"))
    got = []
    for f in gen:
        got.append(f)
        (tmp_path / f"f{f}").write_text("x")
    assert got == [1, 2, 4] and not a.last(1, 4, lambda f: str(tmp_path / f"f{f}"))     # 3 is the other's
    S.put_json(str(tmp_path / "deaths_j.json"), {"3": 3})
    b.free()
    with pytest.raises(RuntimeError, match="Picture 3 stopped"):
        a.last(1, 4, lambda f: str(tmp_path / f"f{f}"))


def test_no_project_name_in_a_command_line(farm, state, tmp_path):
    if not os.path.isdir("/proc"):
        pytest.skip("needs /proc")
    q = make_queue(tmp_path, tell={"slow": 0.3})
    p = send(state, q)
    until(lambda: len(frames(tmp_path)) >= 1)
    seen = [open(f"/proc/{pid}/cmdline", "rb").read() for pid in os.listdir("/proc") if pid.isdigit()
            and os.path.exists(f"/proc/{pid}/cmdline")]
    mine = [c for c in seen if b"fake.py" in c]
    assert mine and not [c for c in mine if "p é".encode() in c]
    open(os.path.join(q, "stop_now"), "w").close()
    p.wait(30)


@pytest.mark.skipif(os.name == "nt", reason="kill -9")
def test_the_servers_blenders_end_with_it(farm, state, tmp_path):
    """card.py's watch: the line from the server program breaks when it is killed."""
    code = "import sys, time; sys.path.insert(0, sys.argv[1]); import card; print('up', flush=True); card._watch()"
    p = subprocess.Popen([sys.executable, "-c", code, RF.SERVER], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    assert p.stdout.readline() == b"up\n"
    time.sleep(0.2)
    assert p.poll() is None
    p.stdin.close()
    assert p.wait(5) == 9
    assert signal.SIGKILL and FM.STOPPED
