"""Task 0878a: a render server for the tests – the real receiver.py and sender.py in processes of their own; its Blender is a
stand-in (``FAKE``, which shares a film with the real share.py and "renders" by writing small PNGs) or the real one."""

import http.client
import json
import os
import signal
import struct
import subprocess
import sys
import time
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(ROOT, "fresing_render", "server")
sys.path.insert(0, ROOT)

N = 12                                    # frames of the stand-in's film

# what it does wrong is asked by a file "tell.json" that the project says it reads: {"die": [frame, times], "hang": frame, …}
FAKE = r'''
import json, os, sys, time, zlib, struct
sys.path.insert(0, SERVER_DIR)
import share as S
import card, threading
threading.Thread(target=card._watch, daemon=True).start()     # as the real one: it ends with the server
run, _pkg, card = sys.argv[1], sys.argv[2], int(sys.argv[3])
m = json.load(open(os.path.join(run, "manifest.json"), encoding="utf-8"))
Q = float(os.environ["FRESING_CARD_QUIET"])
note = {"pid": os.getpid(), "made": 0, "failed": False, "quiet": Q, "jobs": {}}
def write(): S.put_json(os.path.join(run, "card_%d.json" % card), note)
def png(v):
    def ch(k, d): return struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    return b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 0)) + \
        ch(b"IDAT", zlib.compress((b"\0" + bytes([v]) * 12) * 4)) + ch(b"IEND", b"")
def once(name):
    try:
        os.close(os.open(os.path.join(run, name), os.O_CREAT | os.O_EXCL)); return True
    except FileExistsError:
        return False
for j in m["jobs"]:
    jid, out_dir = j["id"], os.path.join(run, "out", j["id"])
    tell = {}
    for v in m["outside"][j["blend"]]["said"].values():
        if v.endswith("tell.json"):
            tell = json.load(open(os.path.join(run, *v.split("/")), encoding="utf-8"))
    tell = tell.get(jid, tell)
    stop = lambda: os.path.exists(os.path.join(run, "stop")) or os.path.exists(os.path.join(run, "stop_" + jid))
    done = os.path.join(run, "claims", "done_%s.json" % jid)
    share = S.Share(os.path.join(run, "claims"), jid, card)
    if stop() or os.path.exists(done):
        continue
    if j["kind"] != "ANIMATION":
        if not share.take("job"):
            continue
        os.makedirs(out_dir, exist_ok=True)
        open(os.path.join(out_dir, "view.png"), "wb").write(png(7))
        S.put_json(done, {"status": "DONE", "progress": 100, "message": "Saved view.png",
                          "output": "out/%s/view.png" % jid, "begun": True})
        continue
    if share.over_for_others(out_dir):
        continue
    st = note["jobs"][jid] = {"status": "RUNNING", "progress": 0, "message": "Opening project", "output": ""}
    write()
    if tell.get("no_card") == card or tell.get("no_card") == "all":
        st.update(status="FAILED", message="Out of memory"); note["failed"] = True; write(); continue
    folder = os.path.join(out_dir, "film_" + jid)
    os.makedirs(folder, exist_ok=True)
    path = lambda f: os.path.join(folder, "frame_%04d.png" % f)
    with share.look(folder, 1, N, lambda: None) as first:
        fp = os.path.join(folder, "fingerprint.txt")
        new = tell.get("print", "same")
        if first and (not os.path.exists(fp) or open(fp).read() != new):
            for f in range(1, N + 1):
                if os.path.exists(path(f)): os.remove(path(f))
            open(fp, "w").write(new)
    stopped = False
    for f in share.film(1, N, path):
        if stop():
            stopped = True
            break
        die = tell.get("die")
        if die and f == die[0] and any(once("died_%d" % i) for i in range(die[1])):
            os._exit(1)
        if tell.get("hang") == f and once("hung"):
            time.sleep(600)
        if tell.get("die_card") == card:
            os._exit(1)
        time.sleep(tell.get("slow", 0.05) * (3 if card == 0 else 1))
        open(path(f) + ".tmp.png", "wb").write(png(f)); os.replace(path(f) + ".tmp.png", path(f))
        open(os.path.join(run, "made.txt"), "a").write("%d by %d\n" % (f, card))
        share.per = 0.05
        st.update(per=0.05, message="Frame %d" % f); note["made"] = share.made + 1; note["quiet"] = Q / 3; write()
    share.free()
    if stopped:
        st.update(status="STOPPED", message=""); write(); continue
    try:
        if not share.last(1, N, path):
            st.update(status="SHARED"); write(); continue
    except RuntimeError as exc:
        st.update(status="FAILED", message=str(exc)); note["failed"] = True; write(); continue
    name = "film_%s.mp4" % jid
    where = "fin" if j.get("customer") else "out"
    os.makedirs(os.path.join(run, where, jid), exist_ok=True)
    open(os.path.join(run, where, jid, name), "wb").write(b"video")
    S.put_json(done, {"status": "DONE", "progress": 100, "message": "Saved " + name,
                      "output": "%s/%s/%s" % (where, jid, name), "begun": True})
    share.free()
    write()
'''


def png(v, w=4, h=4):
    def ch(k, d):
        return struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    return b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + \
        ch(b"IDAT", zlib.compress((b"\0" + bytes([v]) * 3 * w) * h)) + ch(b"IEND", b"")


class Farm:
    """A render server on this machine. ``apps``: {version: …} as receiver.py reads it (None: the stand-in, version 1.0)."""

    def __init__(self, tmp, cards=2, apps=None, users=("anna", "bert"), extra=()):
        self.root, self.cards, self.port, self.extra = str(tmp / "server é"), cards, 0, list(extra)
        os.makedirs(self.root)
        if apps is None:
            (tmp / "fake.py").write_text(f"SERVER_DIR, N = {SERVER!r}, {N}\n" + FAKE, encoding="utf-8")
            apps = {"1.0": {"package": "x", "blender": "5", "command": [sys.executable, str(tmp / "fake.py")]}}
        self.apps = tmp / "apps.json"
        self.apps.write_text(json.dumps(apps), encoding="utf-8")
        self.keys = {u: self.new_key(u) for u in users}
        self.log = open(tmp / "server.log", "ab")
        self.on()

    def new_key(self, user):
        return subprocess.run([sys.executable, os.path.join(SERVER, "receiver.py"), "--root", self.root, "--new-key", user],
                              capture_output=True, text=True, check=True).stdout.strip()

    def on(self):
        self.p = subprocess.Popen([sys.executable, "-u", os.path.join(SERVER, "receiver.py"), "--root", self.root,
                                   "--cards", str(self.cards), "--apps", str(self.apps), "--port", str(self.port),
                                   "--keep-free", "0", *self.extra], stdout=subprocess.PIPE, stderr=self.log, text=True)
        line = self.p.stdout.readline()
        assert line.startswith("Fresing Render server"), line
        self.port = int(line.split("port ")[1].split(",")[0])

    def off(self, hard=True):
        if self.p.poll() is None:
            self.p.send_signal(signal.SIGKILL if hard and os.name != "nt" else signal.SIGTERM)
        self.p.wait(30)
        self.p.stdout.close()

    def ask(self, method, path, data=b"", user="anna", key=None, port=None):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        c = http.client.HTTPConnection("127.0.0.1", port or self.port, timeout=20)
        c.request(method, path, body, {"Authorization": "Bearer " + (self.keys[user] if key is None else key)})
        r = c.getresponse()
        text = r.read()
        c.close()
        try:
            return r.status, json.loads(text)
        except ValueError:
            return r.status, text

    def runs(self, user="anna"):
        d = os.path.join(self.root, "users", user, "runs")
        return [os.path.join(d, n) for n in sorted(os.listdir(d))] if os.path.isdir(d) else []

    def state_file(self, tmp, user="anna", key=None):
        path = os.path.join(str(tmp), "settings", "fresing_server.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"address": f"127.0.0.1:{self.port}", "key": key or self.keys[user], "on": True}, fh)
        return path


def make_queue(tmp, name="q", app="1.0", tell=None, content=b"project " * 100000, jobs=None, files=(), **more):
    """A queue folder as queue.py writes it; ``tell`` = what the stand-in does wrong."""
    q = tmp / name
    q.mkdir()
    blend = q / "p é.blend"
    blend.write_bytes(content)
    rows = [{"said": f"//{os.path.basename(f)}", "full": str(f), "files": [str(f)]} for f in files]
    if tell:
        (q / "tell.json").write_text(json.dumps(tell))
        rows.append({"said": "//tell.json", "full": str(q / "tell.json"), "files": [str(q / "tell.json")]})
    for row in rows:
        row["uses"] = ["*"]
    inputs = {"starts": {}, "frames": {}, "baked": "", "seas": []}
    (q / "p é.blend.outside.json").write_text(json.dumps({"home": str(q), "files": rows, "cache": [], "refuse": "",
                                                         "inputs": inputs}), encoding="utf-8")
    base = {"id": "job1", "kind": "ANIMATION", "animation": "A", "shot": "", "camera": "", "quality": "draft",
            "blend": str(blend), "name": "p", "label": "A", "out_dir": str(tmp / "out"), "finished_dir": "",
            "also_dir": "", "watermark": False, "scheme": "", "piece": [], "pace": None, "instructions": None}
    out = [{**base, **j} for j in (jobs or [{}])]
    (q / "queue.json").write_text(json.dumps({"blend": str(blend), "jobs": out, "app": app, "blender": "5",
                                              "server": True, **more}), encoding="utf-8")
    return str(q)


def send(state, q, wait=False, **env):
    with open(os.path.join(q, "log.txt"), "ab") as log:
        p = subprocess.Popen([sys.executable, os.path.join(SERVER, "sender.py"), q, state], stdout=log,
                             stderr=subprocess.STDOUT, env=dict(os.environ, FRESING_SENDER_LOOK="0.05", **env))
    if wait:
        p.wait(60)
    return p


def status(q):
    try:
        with open(os.path.join(q, "status.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {"jobs": {}}


def job(q, jid="job1"):
    return status(q)["jobs"].get(jid, {"status": "", "message": "", "output": "", "progress": 0})


def frames(tmp, jid="job1"):
    d = tmp / "out" / f"film_{jid}"
    return sorted(int(p.name[6:-4]) for p in d.glob("frame_????.png")) if d.is_dir() else []


def until(what, most=60.0):
    end = time.time() + most
    while not (got := what()):
        assert time.time() < end, "waited too long"
        time.sleep(0.02)
    return got
