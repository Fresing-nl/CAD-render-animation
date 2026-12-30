"""The server program (task 0878a): plain Python (Blender's own will do), nothing to install beside Blender.

    python receiver.py --root <folder> --new-key <user>         makes a key for one user and shows it ONCE
    python receiver.py --root <folder> --apps <apps.json> --cards 2 --address <private address> [--port 8789]

    apps.json       {"0.2.670": {"blender": "5.2.3 LTS", "package": "bl_ext.user_default.fresing_render", "env": {…},
                                 "command": ["…/blender", "--background", "--disable-autoexec", "--python", "…/card.py", "--"]}}
    <root>/keys.json                   {"<sha256 of a key>": "<user>"} – the key itself is kept nowhere
    <root>/users/<user>/…              store.py, farm.py

Every question carries the user's key; without one nothing is answered but "no". It listens on a private address only
and answers only private ones. It writes no project's name into its own log or a command line. The line itself is not
encrypted: Tailscale (or the company's VPN) does that."""

from __future__ import annotations

import argparse
import errno
import hashlib
import hmac
import json
import os
import secrets
import shutil
import signal
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote

if __package__:
    from . import parts as P
    from .farm import Farm, direct, read_json, write_json
    from .store import Missing
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import parts as P
    from farm import Farm, direct, read_json, write_json
    from store import Missing

MAX_JSON = 64 * 1024 * 1024
KEYS = "keys.json"


class No(Exception):
    def __init__(self, code: int, words: str, **more):
        super().__init__(words)
        self.code, self.data = code, {"error": words, **more}


def key_sha(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8", "replace")).hexdigest()


def new_key(root: str, user: str) -> str:
    """A key nobody can guess (256 bits, so its sha256 cannot be turned back); an older one of that user stops working."""
    if not P.is_user(user):
        raise ValueError("a user's name here is small letters, numbers, - and _")
    path = os.path.join(root, KEYS)
    keys = {h: u for h, u in (read_json(path, {}) or {}).items() if u != user}
    key = secrets.token_urlsafe(32)
    keys[key_sha(key)] = user
    write_json(path, keys)
    return key


def make_handler(farm: Farm):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version, sys_version = "FresingRender", ""
        timeout = 60

        def log_message(self, *_a):               # never a project's name in a log
            pass

        def say(self, code: int, data=None):
            body = json.dumps(data if data is not None else {}).encode()
            self.send_response(code)
            self.send_header("Content-Length", str(len(body)))
            if self.unread:                       # what the PC still sends is read first, or it never sees the answer
                left = min(self.unread, P.BIG + 1024)
                while left > 0 and (data := self.rfile.read(min(left, 65536))):
                    left -= len(data)
                self.send_header("Connection", "close")
                self.close_connection = True
            self.end_headers()
            self.wfile.write(body)

        def user(self) -> str:
            mine, found = key_sha(self.headers.get("Authorization", "").removeprefix("Bearer ")), ""
            for h, name in (read_json(os.path.join(farm.root, KEYS), {}) or {}).items():
                if hmac.compare_digest(h, mine) and P.is_user(name):
                    found = name
            return found

        def body(self, most: int) -> bytes:
            text = self.headers.get("Content-Length") or ""
            if not text.isdigit() or int(text) > most:
                raise No(413, "that is too much at once")
            self.unread = 0
            data = self.rfile.read(int(text))
            if len(data) != int(text):
                raise No(400, "the line broke off")
            return data

        def json_body(self):
            try:
                return json.loads(self.body(MAX_JSON))
            except (ValueError, RecursionError):
                raise No(400, "not a list") from None

        def any(self):
            if not P.private(self.client_address[0]):
                self.close_connection = True
                return                            # not even an answer
            text = self.headers.get("Content-Length") or "0"
            self.unread = int(text) if text.isdigit() else 0
            try:
                user = self.user()
                if not user:
                    raise No(401, "it does not know this PC's key")
                self.answer(user)
            except No as exc:
                self.say(exc.code, exc.data)
            except Missing:
                self.say(409, {"error": "parts of the project are not on the server", "missing": True})
            except (ConnectionError, TimeoutError):
                self.close_connection = True
            except OSError as exc:
                full = exc.errno in (errno.ENOSPC, getattr(errno, "EDQUOT", -1))
                self.say(507 if full else 500, {"error": "its disk is full" if full else "its disk does not answer"})
            except Exception as exc:  # noqa: BLE001 - a question it cannot take never ends the server
                print("a question the server could not answer:", type(exc).__name__, flush=True)
                self.say(400, {"error": "a question it does not understand"})

        def answer(self, user: str):
            path, _, query = self.path.partition("?")
            bits, do = path.strip("/").split("/"), self.command
            if (do, path) == ("GET", "/hello"):
                return self.say(200, {"protocol": P.PROTOCOL, "user": user, "cards": farm.n,
                                      "apps": {v: a["blender"] for v, a in farm.apps.items()},
                                      "free_gb": round(shutil.disk_usage(farm.root).free / 1e9, 1)})
            if (do, path) == ("POST", "/missing"):
                shas = self.json_body()
                if not isinstance(shas, list) or not all(P.is_sha(h) for h in shas):
                    raise No(400, "not a list of parts")
                return self.say(200, farm.store(user).missing(shas))
            if (do, path) == ("POST", "/may"):    # asked before anything is sent
                m = self.json_body()
                why = farm.other_version(m) if isinstance(m, dict) else "not a question"
                if why:
                    raise No(409, why)
                return self.say(200)
            if (do, path) == ("POST", "/frames"):
                ids = self.json_body()
                if not isinstance(ids, list) or not all(P.is_id(i) for i in ids):
                    raise No(400, "not a list of jobs")
                return self.say(200, farm.frames(user, set(ids)))
            if do == "PUT" and bits[0] == "part" and len(bits) == 2 and P.is_sha(bits[1]):
                data = self.body(P.BIG + 1024)
                try:
                    farm.store(user).put(bits[1], data)
                except ValueError as exc:
                    raise No(422, str(exc)) from None
                return self.say(200)
            if (do, path) == ("POST", "/runs"):
                try:
                    farm.add_run(user, self.json_body())
                except ValueError as exc:
                    raise No(409, str(exc)) from None
                return self.say(200)
            rid = bits[1] if bits[0] == "runs" and len(bits) >= 2 else ""
            run, rest = farm.runs.get((user, rid)), bits[2:]
            if run is None and (user, rid) in farm.unread:
                if do == "POST" and rest in (["stop"], ["stop_now"]):         # it hears so when it can be read again
                    open(os.path.join(farm.root, "users", user, "runs", rid, rest[0]), "w").close()
                    return self.say(200)
                raise No(500, "it cannot read this render on its disk now")
            if run is None or (user, rid) in farm.gone:
                if (user, rid) in farm.gone:
                    raise No(410, "this render was started again: the newer one took over")
                raise No(404, "there is no such run")
            run.heard = time.time()
            if do == "GET" and not rest:
                since = query.removeprefix("since=")
                since = int(since) if since.isdigit() else 0
                over = bool(run.over())           # first whether, then how, then what: what is said is always there
                jobs = {j["id"]: run.job_state(j, farm.n) for j in run.m["jobs"]}
                return self.say(200, {"over": over, "jobs": jobs, "epoch": run.epoch,
                                      **run.delivery(since), "wants": run.wants()})
            if do == "GET" and rest[0] == "file":
                return self.file(run, unquote("/".join(rest[1:])), query.removeprefix("from="))
            if do == "GET" and rest == ["log"]:
                return self.say(200, {"log": run.log()})
            if do == "POST" and rest and rest[0] in ("stop", "stop_now"):
                names = ["stop", "stop_now"][:1 + (rest[0] == "stop_now")]
                if len(rest) == 2:
                    if rest[1] not in {j["id"] for j in run.m["jobs"]}:
                        raise No(404, "there is no such job")
                    names = ["stop_" + rest[1]]
                for n in names:
                    open(run.path(n), "w").close()
                return self.say(200)
            if do == "POST" and rest == ["received"]:
                return self.say(200, farm.receive(run, self.json_body(), forget=query == "all"))
            if do == "POST" and len(rest) == 2 and rest[0] == "reuse":
                return self.reuse(run, rest[1], self.json_body())
            raise No(404, "a question it does not know")

        def reuse(self, run, jid, data):
            """An offered picture goes to a private staging folder. Only the waiting card can accept it."""
            want = run.wants().get(jid)
            if not want or want["token"] != data.get("token"):
                return self.say(200, {"expired": True})
            stage = run.path("claims", want["token"])
            if not P.is_id(want["token"]) or not direct(stage):
                raise No(409, "the folder for the earlier pictures is not safe")
            if data.get("end"):
                open(os.path.join(stage, "ready"), "a").close()
            else:
                n, parts = data.get("number"), data.get("parts")
                if type(n) is not int or n not in want["missing"] or not isinstance(parts, list) or not parts \
                        or not all(P.is_sha(h) for h in parts) or not P.is_sha(data.get("sha")):
                    raise No(400, "not a picture this film needs")
                path = os.path.join(stage, f"frame_{n:04d}.png")
                if not os.path.lexists(path):
                    tmp = path + "." + secrets.token_hex(8)
                    farm.store(run.user).take(parts, tmp)
                    if P.file_sha(tmp) != data["sha"]:
                        raise No(422, "the earlier picture did not arrive whole")
                    os.replace(tmp, path)
            return self.say(200)

        def file(self, run, rel: str, start: str):
            if rel not in run.known or not direct(run.path(*rel.split("/"))):              # only names the server gave out itself: never a path of the asker
                raise No(404, "there is no such file")
            try:
                fh = open(run.path(*rel.split("/")), "rb")
            except FileNotFoundError:
                raise No(404, "there is no such file") from None
            except OSError:
                run.not_given(rel)
                raise No(423, "it cannot read this file on its disk now") from None
            with fh:
                size = os.fstat(fh.fileno()).st_size
                at = min(int(start), size) if start.isdigit() else 0
                fh.seek(at)
                self.send_response(200)
                self.send_header("Content-Length", str(size - at))
                self.end_headers()
                left = size - at
                while left > 0:
                    try:
                        data = fh.read(min(left, 1 << 20))
                    except OSError:               # (never an answer in the middle of a picture)
                        run.not_given(rel)
                        break
                    if not data:
                        break
                    self.wfile.write(data)
                    left -= len(data)
                if left:
                    self.close_connection = True

        do_GET = do_POST = do_PUT = do_DELETE = any

    return Handler


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 32

    def __init__(self, address: str, port: int, handler):
        self.address_family = socket.AF_INET6 if ":" in address else socket.AF_INET
        super().__init__((address, port), handler)

    def handle_error(self, _request, _client):    # a line that broke off is no news
        pass


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Fresing Render: the render server")
    ap.add_argument("--root", required=True, help="the server's own folder")
    ap.add_argument("--new-key", metavar="USER", help="make a key for this user, show it once and end")
    ap.add_argument("--apps", help="json: which Fresing Render and Blender versions are here and how to start them")
    ap.add_argument("--cards", type=int, default=1, help="graphics cards; one Blender each")
    ap.add_argument("--address", default="127.0.0.1", help="a private address of this machine")
    ap.add_argument("--port", type=int, default=8789)
    ap.add_argument("--threads", type=int, default=0, help="processor threads per card (0 = Blender decides)")
    ap.add_argument("--quiet", type=float, default=1800, help="s a Blender may show no sign of life")
    ap.add_argument("--keep-days", type=float, default=7)
    ap.add_argument("--keep-free", type=float, default=5, help="GB that stay free on the disk")
    ap.add_argument("--wrap", default="", help="put in front of every Blender (a memory limit)")
    a = ap.parse_args(argv)
    if os.name != "nt":
        os.umask(0o077)                           # every file here: its owner only
    os.makedirs(a.root, exist_ok=True)
    if os.name != "nt":
        os.chmod(a.root, 0o700)
    if a.new_key:
        try:
            print(new_key(a.root, a.new_key))
        except ValueError as exc:
            print(exc)
            return 2
        return 0
    if not P.private(a.address):
        print("The server only listens on a private address (this machine, your own network, Tailscale), not on",
              a.address)
        return 2
    apps = read_json(a.apps, {}) if a.apps else {}
    if not apps or not all(isinstance(v, dict) and v.get("blender") and v.get("package") and v.get("command")
                           for v in apps.values()):
        print("No list of Fresing Render versions (--apps): there is nothing to render with")
        return 2
    if not read_json(os.path.join(a.root, KEYS), {}):
        print("There is no key yet (--new-key): nobody may send anything")
        return 2
    farm = Farm(os.path.abspath(a.root), max(1, a.cards), apps, a.threads, a.wrap.split(), a.quiet, a.keep_days,
                int(a.keep_free * 1e9))
    httpd = Server(a.address, a.port, make_handler(farm))
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=httpd.shutdown).start())
    threading.Thread(target=farm.loop, daemon=True).start()
    print(f"Fresing Render server: {a.address} port {httpd.server_port}, {farm.n} cards", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    farm.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
