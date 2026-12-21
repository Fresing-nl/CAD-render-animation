"""Study 0789, prototype: the render server's two halves with a stand-in for Blender (``FAKE``: it "renders" a frame by
writing a small file, sharing the film the way card.py does). The real Blenders: tasks/0789/disturb.py."""

import hashlib
import http.client
import json
import os
import signal
import subprocess
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(ROOT, "fresing_render", "server")
sys.path.insert(0, SERVER)
import parts as P  # noqa: E402

FAKE = r'''
import json, os, sys, time
run, _pkg, card = sys.argv[1], sys.argv[2], int(sys.argv[3])
m = json.load(open(os.path.join(run, "manifest.json")))
note = {"pid": os.getpid(), "jobs": {}}
def put(p, d):
    json.dump(d, open(p + ".t%d" % card, "w")); os.replace(p + ".t%d" % card, p)
for j in m["jobs"]:
    jid, folder = j["id"], os.path.join(run, "out", j["id"], "film_" + j["id"])
    os.makedirs(folder, exist_ok=True)
    note["jobs"][jid] = {"status": "RUNNING", "progress": 0, "message": "", "output": "", "per": 0.05}
    put(os.path.join(run, "card_%d.json" % card), note)
    open(os.path.join(folder, "fingerprint.txt"), "w").write("same\n")
    put(os.path.join(run, "claims", "frames_%s.json" % jid), {"folder": "film_" + jid, "first": 1, "last": 12})
    for f in range(1, 13):
        out = os.path.join(folder, "frame_%04d.png" % f)
        claim = os.path.join(run, "claims", "%s.%d.claim" % (jid, f))
        if os.path.exists(out) or os.path.exists(os.path.join(run, "stop")):
            continue
        try:
            os.close(os.open(claim, os.O_CREAT | os.O_EXCL)); open(claim, "w").write(str(card))
        except FileExistsError:
            continue
        time.sleep(0.2)
        open(out + ".tmp", "wb").write(b"frame %d" % f); os.replace(out + ".tmp", out)
        open(os.path.join(run, "made.txt"), "a").write("%d by %d\n" % (f, card))
        if os.path.exists(os.path.join(run, "files", "0", "die")) and not os.path.exists(os.path.join(run, "died")):
            open(os.path.join(run, "died"), "w").close(); os._exit(1)
    if all(os.path.exists(os.path.join(folder, "frame_%04d.png" % f)) for f in range(1, 13)):
        try:
            os.close(os.open(os.path.join(run, "claims", jid + ".video.claim"), os.O_CREAT | os.O_EXCL))
        except FileExistsError:
            continue
        open(os.path.join(run, "out", jid, "film.mp4"), "wb").write(b"video")
        put(os.path.join(run, "claims", "done_%s.json" % jid),
            {"status": "DONE", "progress": 100, "message": "Saved film.mp4", "output": "out/%s/film.mp4" % jid})
'''


class Farm:
    def __init__(self, tmp, cards=2):
        self.root = str(tmp / "store")
        os.makedirs(self.root)
        self.tokens = {"key-a": "anna", "key-b": "bert"}
        json.dump({hashlib.sha256(k.encode()).hexdigest(): u for k, u in self.tokens.items()},
                  open(os.path.join(self.root, "tokens.json"), "w"))
        (tmp / "fake.py").write_text(FAKE)
        json.dump({"1.0": {"package": "x", "blender": "5", "command": [sys.executable, str(tmp / "fake.py")]}},
                  open(tmp / "apps.json", "w"))
        self.apps, self.cards, self.port = str(tmp / "apps.json"), cards, 0
        self.on()

    def on(self):
        self.p = subprocess.Popen([sys.executable, "-u", os.path.join(SERVER, "receiver.py"), "--root", self.root,
                                   "--cards", str(self.cards), "--apps", self.apps, "--port", str(self.port)],
                                  stdout=subprocess.PIPE, text=True)
        line = self.p.stdout.readline()
        self.port = int(line.split(":")[2].split(",")[0])

    def off(self):
        self.p.send_signal(signal.SIGKILL)
        self.p.wait()

    def ask(self, method, path, body=b"", key="key-a"):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request(method, path, body, {"Authorization": "Bearer " + key} if key else {})
        r = c.getresponse()
        data = r.read()
        c.close()
        try:
            return r.status, json.loads(data)
        except ValueError:
            return r.status, data


@pytest.fixture()
def farm(tmp_path):
    f = Farm(tmp_path)
    yield f
    f.off()


def make_queue(tmp, name="q", app="1.0", die=False, content=b"project " * 100000):
    q = tmp / name
    q.mkdir()
    (q / "p é.blend").write_bytes(content)
    outside = []
    if die:
        (tmp / "die").write_text("x")
        outside = [{"as": "//die", "full": str(tmp / "die"), "with": []}]
    (q / "p é.blend.outside.json").write_text(json.dumps(outside))
    job = {"id": "job1", "kind": "ANIMATION", "animation": "A", "blend": str(q / "p é.blend"), "name": "p",
           "out_dir": str(tmp / "out"), "finished_dir": "", "also_dir": ""}
    (q / "queue.json").write_text(json.dumps({"jobs": [job], "app": app, "blender": "5", "server": True}))
    return str(q)


def send(farm, q, key="key-a"):
    conf = os.path.join(os.path.dirname(q), "server.json")
    json.dump({"address": f"http://127.0.0.1:{farm.port}", "key": key}, open(conf, "w"))
    return subprocess.Popen([sys.executable, os.path.join(SERVER, "sender.py"), q, conf],
                            env=dict(os.environ, FRESING_SENDER_LOOK="0.05"), stdout=subprocess.DEVNULL)


def job(q):
    return json.load(open(os.path.join(q, "status.json")))["jobs"]["job1"]


def frames(tmp):
    d = tmp / "out" / "film_job1"
    return sorted(p.name for p in d.glob("frame_*.png")) if d.is_dir() else []


def until(what, most=20):
    end = time.time() + most
    while not what():
        assert time.time() < end, "waited too long"
        time.sleep(0.01)


def test_a_film_comes_back_and_the_server_keeps_no_run(farm, tmp_path):
    q = make_queue(tmp_path)
    assert send(farm, q).wait(30) == 0
    assert job(q)["status"] == "DONE" and job(q)["output"] == str(tmp_path / "out" / "film.mp4")
    assert len(frames(tmp_path)) == 12
    assert os.listdir(os.path.join(farm.root, "users", "anna", "runs")) == []


def test_stop_then_start_again_renders_only_the_rest(farm, tmp_path):
    q = make_queue(tmp_path)
    p = send(farm, q)
    until(lambda: len(frames(tmp_path)) >= 3)
    open(os.path.join(q, "stop"), "w").close()
    p.wait(20)
    k = len(frames(tmp_path))
    assert job(q)["status"] == "STOPPED" and 3 <= k < 12
    before = {n: (tmp_path / "out" / "film_job1" / n).stat().st_mtime_ns for n in frames(tmp_path)}
    q2 = make_queue(tmp_path, "q2")
    assert send(farm, q2).wait(30) == 0
    assert job(q2)["status"] == "DONE" and len(frames(tmp_path)) == 12
    assert all((tmp_path / "out" / "film_job1" / n).stat().st_mtime_ns == t for n, t in before.items())


def test_server_killed_half_way_goes_on_by_itself(farm, tmp_path):
    q = make_queue(tmp_path)
    p = send(farm, q)
    until(lambda: len(frames(tmp_path)) >= 3)
    farm.off()
    until(lambda: "does not answer" in job(q)["message"])
    farm.on()
    assert p.wait(30) == 0
    assert job(q)["status"] == "DONE" and len(frames(tmp_path)) == 12


def test_a_card_that_dies_gives_its_frame_back(farm, tmp_path):
    q = make_queue(tmp_path, die=True)
    assert send(farm, q).wait(30) == 0
    assert job(q)["status"] == "DONE" and len(frames(tmp_path)) == 12


def test_the_pc_goes_off_and_fetches_later(farm, tmp_path):
    q = make_queue(tmp_path)
    p = send(farm, q)
    until(lambda: os.path.exists(os.path.join(q, "server_run.json")))
    p.kill()
    p.wait()
    until(lambda: any(os.path.exists(os.path.join(farm.root, "users", "anna", "runs", r, "over.json"))
                      for r in os.listdir(os.path.join(farm.root, "users", "anna", "runs"))))
    assert send(farm, q).wait(30) == 0
    assert job(q)["status"] == "DONE" and len(frames(tmp_path)) == 12


def test_another_version_is_refused_in_words(farm, tmp_path):
    q = make_queue(tmp_path, app="2.0")
    send(farm, q).wait(20)
    assert job(q)["status"] == "FAILED" and "no Fresing Render 2.0" in job(q)["message"]


def test_no_key_nothing_and_users_do_not_see_each_other(farm, tmp_path):
    assert farm.ask("GET", "/hello", key="")[0] == 401
    assert farm.ask("GET", "/hello", key="key-x")[0] == 401
    data = b"secret" * 1000
    sha = hashlib.sha256(data).hexdigest()
    assert farm.ask("PUT", "/part/" + sha, P.pack(data))[0] == 200
    assert farm.ask("POST", "/missing", json.dumps([sha]))[1] == []
    assert farm.ask("POST", "/missing", json.dumps([sha]), key="key-b")[1] == [sha]     # bert never learns anna has it
    q = make_queue(tmp_path)
    p = send(farm, q)
    until(lambda: os.path.exists(os.path.join(q, "server_run.json")))
    rid = json.load(open(os.path.join(q, "server_run.json")))["id"]
    for method, path in (("GET", f"/runs/{rid}"), ("POST", f"/runs/{rid}/stop"), ("DELETE", f"/runs/{rid}"),
                         ("GET", f"/runs/{rid}/file/manifest.json")):
        assert farm.ask(method, path, key="key-b")[0] == 404
    assert farm.ask("GET", f"/runs/{rid}/file/manifest.json")[0] == 404                 # only files it gave out
    assert farm.ask("GET", f"/runs/{rid}/file/..%2F..%2Ftokens.json")[0] == 404
    p.wait(30)
    assert job(q)["status"] == "DONE"


@pytest.mark.parametrize("to", ["../x", "/etc/passwd", "projects/../../x", "claims/done_job1.json", "projects/0/a:b",
                                "projects/0/..", "manifest.json", "projects//a", "files\\0\\a", "projects/0/a\n"])
def test_file_names_that_leave_the_run_are_refused(to):
    sha = "0" * 64
    m = {"protocol": 1, "id": "run-1", "files": [{"to": to, "parts": [sha]}],
         "jobs": [{"id": "job1", "kind": "STILL", "blend": to}]}
    assert P.check_manifest(m) != ""


def test_a_damaged_or_swollen_part_is_refused(farm):
    import zlib
    assert farm.ask("PUT", "/part/" + "0" * 64, P.pack(b"abc"))[0] == 400
    bomb = zlib.compress(b"\0" * 50_000_000)
    with pytest.raises(ValueError):
        P.unpack(b"z" + bomb)


def test_the_server_never_listens_to_the_internet(tmp_path):
    for address in ("0.0.0.0", "8.8.8.8", "::"):
        r = subprocess.run([sys.executable, os.path.join(SERVER, "receiver.py"), "--root", str(tmp_path / "s"), "--apps",
                            "x", "--address", address], capture_output=True, text=True, timeout=20)
        assert r.returncode == 2 and "private address" in r.stdout


def _blend(blocks):
    import struct
    out = b"BLENDER17-01v0502"
    for code, data in blocks:
        out += code + struct.pack("<iqqq", 0, 1, len(data), 1) + data
    return out + b"ENDB" + struct.pack("<iqqq", 0, 0, 0, 0)


def test_parts_are_the_file_and_a_change_touches_only_its_own(tmp_path):
    big = [os.urandom(700_000) for _ in range(6)]
    small = [os.urandom(3000) for _ in range(40)]
    a = _blend([(b"DATA", s) for s in small] + [(b"DATA", b) for b in big])
    b = _blend([(b"DATA", s) for s in small] + [(b"DATA", b"new block" * 50)] + [(b"DATA", x) for x in big])
    pa, pb = tmp_path / "a", tmp_path / "b"
    pa.write_bytes(a), pb.write_bytes(b)
    for path, whole in ((pa, a), (pb, b)):
        ps = P.parts(str(path))
        assert b"".join(whole[at:at + n] for _h, at, n in ps) == whole
        assert max(n for _h, _a, n in ps) <= P.BIG
    old = {h for h, _a, _n in P.parts(str(pa))}
    new = sum(n for h, _a, n in P.parts(str(pb)) if h not in old)
    assert new < 200_000 < len(b)
    (tmp_path / "c").write_bytes(b"")
    assert P.parts(str(tmp_path / "c")) == [(hashlib.sha256(b"").hexdigest(), 0, 0)] or P.parts(str(tmp_path / "c")) == []
