"""The server program (PROTOTYPE, study 0789): plain Python, no Blender in it, nothing to install beside Blender.

    python receiver.py --root <folder> --cards 2 --app <version>=<package>=<program ...>

    <root>/tokens.json                 {"<sha256 of a token>": "<user>"} – the token itself is never kept
    <root>/users/<user>/parts/ab/<sha> parts of files (per user: one user never learns what another has sent)
    <root>/users/<user>/runs/<id>/     manifest.json, projects/, files/, out/<job>/…, fin/<job>/…, claims/, card_<n>.json,
                                       log_<n>.txt, stop, stop_<job>, over.json

A run is on disk before the server says yes, so a server that is switched off goes on with it at its next start. Every
card has ONE Blender at a time; all cards work on the oldest run and share a film frame by frame (card.py)."""

from __future__ import annotations

import argparse
import hashlib
import hmac
import ipaddress
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

if __package__:
    from . import parts as P
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import parts as P

TRIES = 3                                # a card's Blender that dies on a run is started again this often in a row
MAX_JSON = 32 * 1024 * 1024
FRAME = re.compile(r"frame_\d{4,}\.png$")


def write_json(path: str, data) -> None:
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def read_json(path: str, other=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return other


class Run:
    def __init__(self, folder: str, user: str):
        self.dir, self.user = folder, user
        self.id = os.path.basename(folder)
        self.m = read_json(os.path.join(folder, "manifest.json"), {})
        self.created = self.m.get("created", 0)
        self.epoch = os.urandom(4).hex()          # the list of files starts again after a restart of the server
        self.files: list[str] = []                # names given out, in the order they were found
        self.known: set[str] = set()
        self.fails = 0
        self.lock = threading.Lock()

    def path(self, *names) -> str:
        return os.path.join(self.dir, *names)

    def over(self):
        return read_json(self.path("over.json"))

    def end(self, words: str = "") -> None:
        write_json(self.path("over.json"), {"at": time.time(), "words": words})

    def stopped(self) -> bool:
        return os.path.exists(self.path("stop"))

    def cards(self) -> dict:
        return {n: c for n in range(16) if (c := read_json(self.path(f"card_{n}.json")))}

    def job_state(self, job: dict) -> dict:
        """One job as the work PC's status.json has it, put together from the cards' notes."""
        jid = job["id"]
        done = read_json(self.path("claims", f"done_{jid}.json"))
        if done:
            return dict(done)
        rows = [c["jobs"][jid] for c in self.cards().values() if jid in c.get("jobs", {})]
        failed = [r for r in rows if r["status"] == "FAILED"]
        if failed:
            return failed[0]
        over = self.over()
        frames = read_json(self.path("claims", f"frames_{jid}.json"))
        n = 0
        if frames:
            have = set(os.listdir(self.path("out", jid, frames["folder"])))
            n = sum(f"frame_{f:04d}.png" in have for f in range(frames["first"], frames["last"] + 1))
        if self.stopped() or os.path.exists(self.path("stop_" + jid)) or over:
            return {"status": "STOPPED", "progress": 0.0, "output": "", "message":
                    (over or {}).get("words") or "Stopped (start the queue again to continue)"}
        live = [r for r in rows if r["status"] == "RUNNING"]
        if frames:
            total = frames["last"] - frames["first"] + 1
            per = [r["per"] for r in live if r.get("per")]
            words = f"Frame {n} of {total} on the server"
            if per and n < total:
                rate = sum(1.0 / p for p in per)
                words += f" ({len(live)} cards, about {(total - n) / rate:.0f} s left)" if len(live) > 1 else \
                    f" (about {(total - n) / rate:.0f} s left)"
            elif n >= total and live:
                words = max(live, key=lambda r: r["progress"])["message"]
            return {"status": "RUNNING", "progress": round(95.0 * n / total, 1), "message": words, "output": ""}
        if live:
            return dict(live[0])
        return {"status": "WAITING", "progress": 0.0, "message": "Waiting on the server", "output": ""}

    def ready(self) -> list[str]:
        """Names of the finished files, only ever growing: fingerprints before their frames."""
        with self.lock:
            new = []
            for top in ("out", "fin"):
                base = self.path(top)
                for d, dirs, names in os.walk(base):
                    dirs[:] = [x for x in dirs if x not in ("_video", "_labels")]
                    for name in names:
                        rel = os.path.relpath(os.path.join(d, name), self.dir).replace(os.sep, "/")
                        if rel in self.known or name.endswith((".tmp.png", ".part.png", ".tmp", ".lock")):
                            continue
                        if not FRAME.search(name) and name != "fingerprint.txt":
                            jid = rel.split("/")[1]        # a video, a still, a PDF: only once its job says it is done
                            if not os.path.exists(self.path("claims", f"done_{jid}.json")):
                                continue
                        new.append(rel)
            new.sort(key=lambda r: (not r.endswith("fingerprint.txt"), r))
            sent = {f["to"] for f in self.m.get("files", ())}
            self.known.update(new)
            self.files += [r for r in new if not (r in sent and FRAME.search(r))]    # not the frames the PC sent itself
            return self.files


class Farm:
    """The cards and who works on what."""

    def __init__(self, root: str, cards: int, apps: dict, threads: int = 0, wrap: list | None = None):
        self.root, self.n, self.apps, self.threads, self.wrap = root, cards, apps, threads, wrap or []
        self.procs: dict[int, tuple[Run, subprocess.Popen]] = {}
        self.runs: dict[tuple, Run] = {}
        self.idle: set = set()                    # (run, card): that card found nothing left to do in that run
        self.lock = threading.RLock()
        self.quit = threading.Event()
        users = os.path.join(root, "users")
        os.makedirs(users, exist_ok=True)
        for user in os.listdir(users):
            for rid in os.listdir(os.path.join(users, user, "runs")):
                run = Run(os.path.join(users, user, "runs", rid), user)
                if run.m:
                    self.runs[(user, rid)] = run
                    self.free_claims(run)         # nothing of the last start lives any more
                else:
                    shutil.rmtree(run.dir, ignore_errors=True)

    @staticmethod
    def free_claims(run: Run, card: int | None = None) -> None:
        folder = run.path("claims")
        for name in os.listdir(folder) if os.path.isdir(folder) else ():
            if name.endswith(".claim") and (card is None or read_json(os.path.join(folder, name)) == card):
                os.remove(os.path.join(folder, name))

    def start_card(self, card: int, run: Run) -> None:
        app = self.apps[run.m["app"]]
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "GH_", "GITHUB_"))}
        env.update(app.get("env") or {})
        env["CUDA_VISIBLE_DEVICES"] = str(card)   # NVIDIA: this Blender sees this one card only
        tmp = run.path(f"tmp_{card}")
        os.makedirs(tmp, exist_ok=True)
        env.update(TMPDIR=tmp, TEMP=tmp, TMP=tmp, FRESING_CARD_THREADS=str(self.threads))
        cmd = self.wrap + app["command"] + [run.dir, app["package"], str(card)]
        log = open(run.path(f"log_{card}.txt"), "a", encoding="utf-8")
        with log:
            kw = {"creationflags": 0x08000000} if os.name == "nt" else {"start_new_session": True}
            self.procs[card] = (run, subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env,
                                                      cwd=run.dir, **kw))

    def kill_card(self, card: int) -> None:
        run, p = self.procs[card]
        try:
            if os.name == "nt":
                p.kill()
            else:
                os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
        p.wait()

    def step(self) -> None:
        with self.lock:
            for card, (run, p) in list(self.procs.items()):
                code = p.poll()
                if code is None:
                    if os.path.exists(run.path("stop_now")):
                        self.kill_card(card)
                    else:
                        continue
                del self.procs[card]
                self.free_claims(run, card)
                if os.path.exists(run.path("stop_now")):
                    continue
                if code:                          # it died (out of memory, a driver fault): its frame is free again
                    run.fails += 1
                    print(f"card {card}: its Blender ended with {code} on run {run.id}", flush=True)
                    if run.fails >= TRIES * self.n:
                        run.end("The server's Blender stopped again and again on this project (see its log)")
                    self.idle = {i for i in self.idle if i[0] is not run}
                else:
                    self.idle.add((run, card))
            for run in sorted(self.runs.values(), key=lambda r: r.created):
                if run.over():
                    continue
                busy = [c for c, (r, _p) in self.procs.items() if r is run]
                if not busy and (run.stopped() or all((run, c) in self.idle for c in range(self.n))):
                    run.end("Stopped (start the queue again to continue)" if run.stopped() else "")
                    continue
                if run.stopped():
                    continue
                for card in range(self.n):
                    if card not in self.procs and (run, card) not in self.idle:
                        self.start_card(card, run)

    def loop(self) -> None:
        while not self.quit.wait(0.3):
            try:
                self.step()
            except Exception as exc:  # noqa: BLE001 - one bad run never stops the others
                print("the server's own fault:", repr(exc), flush=True)

    def close(self) -> None:
        self.quit.set()
        with self.lock:
            for card in list(self.procs):
                self.kill_card(card)

    # -- what the work PC asks -----------------------------------------------------------------------------------

    def part(self, user: str, sha: str) -> str:
        return os.path.join(self.root, "users", user, "parts", sha[:2], sha)

    def missing(self, user: str, shas) -> list[str]:
        return [h for h in shas if not os.path.isfile(self.part(user, h))]

    def put_part(self, user: str, sha: str, body: bytes) -> None:
        data = P.unpack(body)
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError("the part arrived damaged")
        path = self.part(user, sha)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.{threading.get_ident()}.tmp"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)

    def add_run(self, user: str, m: dict) -> str:
        why = P.check_manifest(m)
        if why:
            return why
        if m.get("app") not in self.apps:
            return (f"the server has no Fresing Render {m.get('app')} (it has {', '.join(sorted(self.apps))}): "
                    "a picture made by another version can look different")
        need = self.apps[m["app"]].get("blender")
        if need and m.get("blender") != need:
            return f"the server renders with Blender {need}, this PC has {m.get('blender')}"
        with self.lock:
            if (user, m["id"]) in self.runs:
                return ""                         # the answer to the first try was lost on the way
            gone = self.missing(user, {h for f in m["files"] for h in f["parts"]})
            if gone:
                return f"{len(gone)} parts are not on the server"
            base = os.path.join(self.root, "users", user, "runs")
            tmp = os.path.join(base, m["id"] + ".new")
            shutil.rmtree(tmp, ignore_errors=True)
            for f in m["files"]:
                to = os.path.join(tmp, *f["to"].split("/"))
                os.makedirs(os.path.dirname(to), exist_ok=True)
                with open(to, "wb") as out:
                    for h in f["parts"]:
                        with open(self.part(user, h), "rb") as fh:
                            shutil.copyfileobj(fh, out)
            for d in ("out", "fin", "claims"):
                os.makedirs(os.path.join(tmp, d), exist_ok=True)
            m["created"] = time.time()
            write_json(os.path.join(tmp, "manifest.json"), m)
            os.replace(tmp, os.path.join(base, m["id"]))
            self.runs[(user, m["id"])] = Run(os.path.join(base, m["id"]), user)
        return ""

    def drop_run(self, run: Run, parts_too: bool = False) -> None:
        with self.lock:
            for card, (r, _p) in list(self.procs.items()):
                if r is run:
                    self.kill_card(card)
                    del self.procs[card]
            self.runs.pop((run.user, run.id), None)
            shutil.rmtree(run.dir, ignore_errors=True)
            if parts_too:
                shutil.rmtree(os.path.join(self.root, "users", run.user, "parts"), ignore_errors=True)


def make_handler(farm: Farm, tokens: dict):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        timeout = 60

        def log_message(self, *_a):               # never project names in a log
            pass

        def say(self, code: int, data=None, body: bytes | None = None, extra=()):
            body = json.dumps(data).encode() if body is None else body
            self.send_response(code)
            self.send_header("Content-Length", str(len(body)))
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def user(self) -> str:
            key = self.headers.get("Authorization", "").removeprefix("Bearer ")
            mine = hashlib.sha256(key.encode()).hexdigest()
            found = ""
            for h, name in tokens.items():
                if hmac.compare_digest(h, mine):
                    found = name
            return found

        def body(self, most: int) -> bytes:
            n = int(self.headers.get("Content-Length") or 0)
            if not 0 <= n <= most:
                self.close_connection = True
                raise ValueError("too big")
            return self.rfile.read(n)

        def handle_any(self):
            user = self.user()
            if not user:
                self.close_connection = True
                return self.say(401, {"error": "the server does not know this PC's key"})
            os.makedirs(os.path.join(farm.root, "users", user, "runs"), exist_ok=True)
            path, _, query = self.path.partition("?")
            bits = path.strip("/").split("/")
            try:
                if self.command == "GET" and path == "/hello":
                    return self.say(200, {"protocol": P.PROTOCOL, "cards": farm.n, "apps": sorted(farm.apps),
                                          "free_gb": round(shutil.disk_usage(farm.root).free / 1e9, 1)})
                if self.command == "POST" and path == "/missing":
                    shas = json.loads(self.body(MAX_JSON))
                    return self.say(200, farm.missing(user, [h for h in shas if P.is_sha(h)]))
                if self.command == "PUT" and bits[0] == "part" and len(bits) == 2 and P.is_sha(bits[1]):
                    farm.put_part(user, bits[1], self.body(P.BIG + 1024))
                    return self.say(200, {})
                if self.command == "POST" and path == "/runs":
                    why = farm.add_run(user, json.loads(self.body(MAX_JSON)))
                    return self.say(409 if why else 200, {"error": why} if why else {})
                run = farm.runs.get((user, bits[1])) if bits[0] == "runs" and len(bits) >= 2 else None
                if run is None:
                    return self.say(404, {"error": "no such run"})
                rest = bits[2:]
                if self.command == "GET" and not rest:
                    since = int(query.removeprefix("since=") or 0) if query else 0
                    jobs = {j["id"]: run.job_state(j) for j in run.m["jobs"]}      # the state first, then its files
                    return self.say(200, {"jobs": jobs, "epoch": run.epoch, "files": run.ready()[since:],
                                          "over": bool(run.over())})
                if self.command == "GET" and rest[0] == "file":
                    from urllib.parse import unquote
                    rel = unquote("/".join(rest[1:]))
                    if rel not in run.known:      # only names the server gave out itself: no path of the asker
                        return self.say(404, {"error": "no such file"})
                    with open(run.path(*rel.split("/")), "rb") as fh:
                        data = fh.read()
                    return self.say(200, body=data, extra=[("X-Sha", hashlib.sha256(data).hexdigest())])
                if self.command == "GET" and rest == ["log"]:
                    text = "".join(open(run.path(n), encoding="utf-8", errors="replace").read()[-20000:]
                                   for n in sorted(os.listdir(run.dir)) if n.startswith("log_"))
                    return self.say(200, {"log": text})
                if self.command == "POST" and rest and rest[0] in ("stop", "stop_now"):
                    names = ["stop"] if rest[0] == "stop" else ["stop", "stop_now"]
                    if len(rest) == 2 and P.is_id(rest[1]):
                        names = ["stop_" + rest[1]]
                    for n in names:
                        open(run.path(n), "w").close()
                    return self.say(200, {})
                if self.command == "DELETE" and not rest:
                    farm.drop_run(run, parts_too=query == "all")
                    return self.say(200, {})
            except (ValueError, KeyError, TypeError) as exc:
                return self.say(400, {"error": str(exc)[:200]})
            except OSError as exc:
                return self.say(507 if exc.errno == 28 else 500, {"error": exc.strerror or "the server's disk"})
            return self.say(404, {"error": "?"})

        do_GET = do_POST = do_PUT = do_DELETE = handle_any

    return Handler


def private(address: str) -> bool:
    """An address only a private network reaches: this PC itself, a home or company network, Tailscale (100.64/10)."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return False
    return not ip.is_unspecified and (ip.is_private or ip in ipaddress.ip_network("100.64.0.0/10"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--cards", type=int, default=1)
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--address", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8789)
    ap.add_argument("--apps", required=True, help="json: {version: {package, command: [...], env: {}, blender}}")
    ap.add_argument("--wrap", default="", help="put in front of every Blender (a memory limit)")
    a = ap.parse_args(argv)
    if not private(a.address):
        print("The server only listens on a private address (this PC, your own network, Tailscale), not on",
              a.address)
        return 2
    os.umask(0o077)                               # every file here: its owner only
    os.makedirs(a.root, exist_ok=True)
    os.chmod(a.root, 0o700)
    tokens = read_json(os.path.join(a.root, "tokens.json"), {})
    if not tokens:
        print("No tokens.json: nobody may send anything")
        return 2
    farm = Farm(a.root, a.cards, read_json(a.apps), a.threads, a.wrap.split())
    httpd = ThreadingHTTPServer((a.address, a.port), make_handler(farm, tokens))
    httpd.daemon_threads = True
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=httpd.shutdown).start())
    threading.Thread(target=farm.loop, daemon=True).start()
    print(f"Fresing render server: {a.address}:{httpd.server_port}, {a.cards} cards", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    farm.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
