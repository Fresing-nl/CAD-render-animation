"""The link between the user's own AI app and the open project (task 0781, study 0750 section 4) – without Blender, the
standard library only. The app's side is ``Door``, the other side ``Client`` (the bridge of 0782, the tests).

**The door.** ``Door`` listens on 127.0.0.1 only, on a port the system picks, and writes one small file per running app::

    <folder>/<pid>.json   {"v", "pid", "port", "code", "answer", "used", "version"}     (only this user can read it)

Whoever wants in reads that file and sends the **code** first; it is good for one connection, then the file holds a new
one. The app answers with the file's **answer**, so a stranger on the port of an app that has ended is found out. The
project's name is not in the file: nothing of a project is said before its AI level was asked.

**Messages:** one JSON object per line, both ways. ``->`` to the app, ``<-`` from it::

    -> {"hello": "<code>", "client": "<the AI app's name>"}     <- {"ok": true, "answer": "<answer>", "v": 1}
    -> {"id": 7, "tools": true}              <- {"id": 7, "tools": [...], "instructions": "...", "why": "..."}
    -> {"id": 8, "call": "<tool>", "args": {...}}
           at once, for a change that waits:    <- {"id": 8, "waiting": "<card>", "up_to_s": 60}
           the one answer:                      <- {"id": 8, "content": [...], "error": bool, "card": "<card>", "note": "..."}
    -> {"cancel": 8}                         no answer comes any more; a card that waits for call 8 is taken down

``content`` = MCP's own blocks: ``{"type": "text", "text": …}`` and ``{"type": "image", "data": …, "mimeType": …}``. A
tool's answer (a dict) becomes one text block; every ``{"picture": <base64>, "type": "image/png"}`` in it, wherever it
stands, becomes an image block. **The link knows no tool by name**: what there is, what may be called and what a call does
is the app's (``App``).

``Door.poll`` does everything, on the caller's thread (Blender's own: a timer). Nothing in it waits: a program that sends
half a line, or never reads its answers, holds up nobody. While the app is busy with something long the messages lie in
the computer's own buffer; a call that was cancelled meanwhile is never begun.
"""

from __future__ import annotations

import hmac
import json
import os
import re
import secrets
import socket
import threading
import time

VERSION = 1
HOST = "127.0.0.1"
WAITING = "waiting for the user"          # a card's state (review_proposals.WAITING)
WAIT_S = 60.0                             # a change waits this long for Accept (owner's pick 5)
HELLO_S = 5.0                             # a connection that did not say the code by then is closed
STUCK_S = 30.0                            # answers nobody reads for this long: closed
MAX_CONNS = 8
MAX_LINES = 256                           # messages of one connection in one round
MAX_HELLO = 1024                          # bytes before the code was said
MAX_LINE = 1 << 20                        # bytes of one message
MAX_OUT = 64 << 20                        # bytes waiting to be read
MAX_CALLS = 32                            # calls of one connection that wait or lie ready
USED_EVERY_S = 5.0                        # the file says at most this often that the app is being used …
LOOK_S = 0.2                              # … but this soon when another app was used in between (so often is it looked at)
FILE = re.compile(r"[0-9]+\.json")

TOO_LATE = ("The user has not answered yet: the change waits on its card in Fresing Render (Review > Changes > Proposed) and nothing "
            "has changed. Tell the user so. Ask for the card's state later; do not propose the same change again.")
ACCEPTED = "The user accepted this change; it is done."
SKIPPED = "The user skipped this change; nothing changed. Ask what they want instead, do not propose it again."
OTHER = ("Another project was opened in Fresing Render before this was answered. A change that was not accepted by then was "
         "not made.")
NOT_PICTURE = "This project's AI level lets no picture of it out: Text only."


# ---------------------------------------------------------------------------------------------------------------- answers

def content(result, pictures: bool) -> tuple:
    """(MCP content blocks, is it a refusal) of a tool's answer. ``pictures`` False: an answer that holds a picture is
    refused as a whole – the last look before something leaves, whatever the tool said it needs."""
    images: list = []

    def walk(v):
        if isinstance(v, dict):
            if isinstance(v.get("picture"), str) and str(v.get("type", "")).startswith("image/"):
                images.append({"type": "image", "data": v["picture"], "mimeType": v["type"]})
                rest = {k: walk(x) for k, x in v.items() if k not in ("picture", "type")}
                return dict(rest, picture=f"picture {len(images)} below")
            return {str(k): walk(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [walk(x) for x in v]
        return v

    plain = walk(result)
    if images and not pictures:
        return content({"refused": NOT_PICTURE}, False)
    try:
        text = json.dumps(plain, ensure_ascii=False, allow_nan=False, default=str)
    except ValueError:                                      # not a number, or a circle
        return content({"refused": "The answer holds something that cannot be written down."}, False)
    error = isinstance(result, dict) and "refused" in result
    return [{"type": "text", "text": text}, *images], error


def clean(name, most: int = 60) -> str:
    """An AI app's name as it says it: one short line."""
    return " ".join(re.sub(r"[^\w .()+-]", " ", str(name or "")).split())[:most].strip() or "unknown"


class App:
    """What the door asks of the app (``blender/helper_link.py`` gives the real one, the tests a stand-in). ``who`` = a
    number per connection, ``client`` = the AI app's name."""

    def tools(self) -> dict:
        """{"tools": [MCP tool entries offered now], "instructions": str, "why": "" or why there are none}."""

    def call(self, who: int, client: str, name: str, args: dict) -> tuple:
        """(the tool's answer, the card this call made and that waits for the user – "" when it made none)."""

    def card(self, card: str) -> dict | None:
        """The card as it stands now ({"state", …}); None: it is gone (another project was opened)."""

    def take_down(self, card: str, client: str) -> None:
        """Nobody waits for this card any more: it goes, nothing changes."""

    def gate(self, name: str) -> str:
        """Why nothing about ``name`` may be answered now ("" = it may): the project's AI level."""

    def pictures(self) -> bool:
        """May a picture of the open project leave the PC?"""

    def project(self) -> str:
        """A word for the project that is open now: another one after another project was opened. No name in it."""
        return ""

    def knows(self, who: int, client: str, project: str) -> None:
        """This connection's AI app was last answered about ``project`` (maybe through another connection or window)."""

    def gone(self, who: int) -> None:
        """This connection has ended."""


# ------------------------------------------------------------------------------------------------------- the link's folder

def _alive(pid: int) -> bool:
    from ..update_helper import pid_alive
    try:
        return pid_alive(pid)
    except OverflowError:                                   # no number of a program
        return False


def open_apps(folder: str, alive=_alive) -> list:
    """What the files of the running apps say, the one used last first."""
    out = []
    try:
        names = os.listdir(folder)
    except OSError:
        return []
    for name in names:
        if not FILE.fullmatch(name):
            continue
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as fh:
                d = json.load(fh)
            row = {"pid": int(d["pid"]), "port": int(d["port"]), "code": str(d["code"]), "answer": str(d["answer"]),
                   "used": float(d["used"]), "v": int(d["v"])}
        except (OSError, ValueError, KeyError, TypeError, RecursionError, OverflowError):
            continue
        if name == f"{row['pid']}.json" and 0 < row["port"] < 65536 and alive(row["pid"]):
            out.append(row)
    return sorted(out, key=lambda r: -r["used"])


def sweep(folder: str, alive=_alive) -> None:
    """The files of apps that ended without tidying up go."""
    try:
        names = os.listdir(folder)
    except OSError:
        return
    for name in names:
        m = re.fullmatch(r"([0-9]{1,10})\.json(\.[0-9a-f]+\.tmp)?", name)
        if m and not alive(int(m[1])):
            try:
                os.remove(os.path.join(folder, name))
            except OSError:
                pass


def _strict(text: bytes) -> dict:
    """One message; ``ValueError`` when it is none."""
    def no(_word):
        raise ValueError("not a number")
    try:
        msg = json.loads(text.decode("utf-8"), parse_constant=no)
    except RecursionError:
        raise ValueError("too deep") from None
    if not isinstance(msg, dict):
        raise ValueError("not an object")
    return msg


def _is_id(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and abs(v) < 1 << 53 or isinstance(v, str) and len(v) <= 200


# ---------------------------------------------------------------------------------------------------------- the app's side

class _Conn:
    def __init__(self, who: int, sock, now: float):
        self.who, self.sock, self.since = who, sock, now
        self.ok, self.client, self.full = False, "", False
        self.buf, self.out = b"", bytearray()
        self.moved = now                                    # when something of ``out`` was read last
        self.todo: list = []                                # messages not begun yet
        self.waits: dict = {}                               # call id -> {"card", "name", "until"}


class Door:
    """The app's side of the link. ``start`` opens it, ``poll`` (often, from one thread) does the work, ``stop`` closes."""

    def __init__(self, folder: str, app: App, version: str = "", clock=time.monotonic, wall=time.time, wait_s=WAIT_S,
                 alive=_alive):
        self.folder, self.app, self.version = folder, app, version
        self.clock, self.wall, self.wait_s, self.alive = clock, wall, wait_s, alive
        self.srv, self.port, self._said = None, 0, 0.0
        self.conns: dict = {}
        self._n = 0
        self._used, self._wrote = 0.0, -1.0e9
        self._fresh, self._looked = False, -1.0e9           # used since the file was written; when that was looked at last
        self._dirty, self._apps = False, None
        self.since = ""                                     # when the link was opened, on the clock: names this window

    # ------------------------------------------------------------------------------------------------ open and close
    def start(self) -> "Door":
        """Opens the port and writes the file. ``OSError`` when the PC does not allow it: then nothing is open."""
        os.makedirs(self.folder, mode=0o700, exist_ok=True)
        if os.name != "nt":
            os.chmod(self.folder, 0o700)
        sweep(self.folder, self.alive)
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):      # Windows: no other program may share this port
                srv.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            srv.bind((HOST, 0))
            srv.listen(64)
            srv.setblocking(False)
            self.srv, self.port = srv, srv.getsockname()[1]
            self._used = self.wall()
            self.since = time.strftime("%H:%M")
            self._new_code()
            self._write()
        except OSError:
            srv.close()
            self.srv, self.port = None, 0
            self._remove()
            raise
        return self

    def stop(self) -> None:
        """Everything closed, the file gone. Cards that wait stay for the user."""
        for c in list(self.conns.values()):
            c.waits.clear()
            self._drop(c)
        if self.srv is not None:
            self.srv.close()
        self.srv, self.port = None, 0
        self._remove()

    def _file(self) -> str:
        return os.path.join(self.folder, f"{os.getpid()}.json")

    def _remove(self) -> None:
        try:
            os.remove(self._file())
        except OSError:
            pass

    def _new_code(self) -> None:
        self.code, self.answer = secrets.token_hex(16), secrets.token_hex(16)
        self._dirty = True

    def _write(self) -> None:
        """The file, whole or not at all. Windows refuses to replace a file somebody reads just then: tried again at the
        next poll (``_dirty`` stays)."""
        os.makedirs(self.folder, mode=0o700, exist_ok=True)     # (tidied away by somebody while the app runs)
        tmp = f"{self._file()}.{secrets.token_hex(4)}.tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump({"v": VERSION, "pid": os.getpid(), "port": self.port, "code": self.code, "answer": self.answer,
                           "used": self._used, "version": self.version}, fh)
            os.replace(tmp, self._file())
            self._said = self._used
        except OSError:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise
        self._dirty, self._fresh, self._wrote = False, False, self.clock()

    def used(self) -> None:
        """The user is at this app: of two open apps the one used last is asked. Cheap: called at every mouse move."""
        if self.srv is None:
            return
        self._used, self._fresh = max(self._used, self.wall()), True
        if self.clock() - self._looked >= LOOK_S:
            self._tell(True)

    def _tell(self, now: bool = False) -> None:
        """The file says that this app was used: at once when another one was used since the file was written, else now and
        then. What is not written yet is kept (``_fresh``) and looked at again at the next round. ``now``: the user is at
        this app this moment."""
        self._looked = self.clock()
        newest = max((a["used"] for a in open_apps(self.folder, self.alive) if a["pid"] != os.getpid()), default=0.0)
        if newest > self._used:
            if not now:                                     # the user went on in the other one: nothing to tell
                self._fresh = False
                return
            self._used = newest + 0.001                     # the PC's clock was put back
        if newest >= self._said or self.clock() - self._wrote >= USED_EVERY_S:
            try:
                self._write()
            except OSError:
                pass                                        # (at the next round)

    def _last_used(self) -> bool:
        """Is this the app the user used last?"""
        apps = self._now_open()
        mine = max([self._used, *(a["used"] for a in apps if a["pid"] == os.getpid())])
        return all(a["used"] <= mine for a in apps if a["pid"] != os.getpid())

    def _now_open(self) -> list:
        """What the files say, read once a round at most."""
        if self._apps is None:
            self._apps = open_apps(self.folder, self.alive)
        return self._apps

    def forget(self) -> None:
        """The project may show less than a moment ago: a connection with an answer that is not read yet is closed."""
        for c in list(self.conns.values()):
            if c.out:
                self._drop(c)

    def clients(self) -> list:
        """The names of the AI apps connected now."""
        return [c.client for c in self.conns.values() if c.ok]

    # ------------------------------------------------------------------------------------------------ one round
    def poll(self) -> None:
        if self.srv is None:
            return
        if self._dirty:
            try:
                self._write()
            except OSError:
                pass
        elif self._fresh and self.clock() - self._looked >= LOOK_S:
            self._tell()
        self._apps = None
        self._accept()
        for c in list(self.conns.values()):
            self._read(c)
        for c in list(self.conns.values()):
            if c.who in self.conns and c.todo:
                self._do(c, c.todo.pop(0))                  # one a round: the app stays usable
        for c in list(self.conns.values()):
            if c.who in self.conns:
                self._look_at_cards(c)
            if c.who in self.conns:
                self._send(c)

    def _accept(self) -> None:
        for _ in range(MAX_CONNS):
            try:
                sock, addr = self.srv.accept()
            except OSError:                                 # nobody (BlockingIOError), or one that left already
                return
            if addr[0] != HOST:
                sock.close()
                continue
            idle = [c for c in self.conns.values() if not c.ok]
            if len(idle) >= MAX_CONNS:                      # a crowd: the oldest that never said the code makes room
                self._drop(idle[0])
            sock.setblocking(False)
            self._n += 1
            self.conns[self._n] = _Conn(self._n, sock, self.clock())

    def _drop(self, c: _Conn) -> None:
        """Closes a connection. The cards its calls still wait for go; nothing changes."""
        if self.conns.pop(c.who, None) is None:
            return
        c.sock.close()
        c.todo.clear()
        c.out.clear()
        waits, c.waits = list(c.waits.values()), {}
        for w in waits:
            self._take_down(w["card"], c.client)
        self.app.gone(c.who)

    def _take_down(self, card: str, client: str) -> None:
        try:
            self.app.take_down(card, client)
        except Exception as exc:  # noqa: BLE001 - one card that cannot go never keeps the others, or the connection
            print(f"Fresing Render (AI link): a card was not taken down: {exc!r}")

    def _read(self, c: _Conn) -> None:
        got = 0
        while got <= MAX_LINE:
            try:
                data = c.sock.recv(1 << 16)
            except BlockingIOError:
                break
            except OSError:
                data = b""
            if not data:                                    # it left: what it asked last is not begun any more
                self._drop(c)
                return
            got += len(data)
            c.buf += data
        *lines, c.buf = c.buf.split(b"\n")
        if len(lines) > MAX_LINES:                          # nobody means so many at once: the app would stand still
            self._drop(c)
            return
        for raw in lines:
            if c.full:
                return
            if not c.ok:
                if not self._hello(c, raw):
                    return
                continue
            if len(raw) > MAX_LINE or not self._take(c, raw):
                self._drop(c)
                return
        if len(c.buf) > (MAX_LINE if c.ok else MAX_HELLO) or not c.ok and self.clock() - c.since > HELLO_S:
            self._drop(c)

    def _hello(self, c: _Conn, raw: bytes) -> bool:
        try:
            msg = _strict(raw) if len(raw) <= MAX_HELLO else {}
        except ValueError:                                  # a web page, or anything else that is not for us
            msg = {}
        code = msg.get("hello")
        if not isinstance(code, str) or not hmac.compare_digest(code.encode("utf-8", "replace"), self.code.encode()):
            self._drop(c)
            return False
        if sum(x.ok for x in self.conns.values()) >= MAX_CONNS:
            c.full = True                                   # (it goes when it has heard so: ``_send``)
            self._say(c, {"ok": False, "full": True})
            return True
        answer = self.answer
        self._new_code()                                    # one time: the next connection needs the new code
        try:
            self._write()
        except OSError:
            pass                                            # (at the next round)
        c.ok, c.client = True, clean(msg.get("client"))
        if isinstance(msg.get("knows"), str):
            self.app.knows(c.who, c.client, msg["knows"][:80])
        self._say(c, {"ok": True, "answer": answer, "v": VERSION})
        return True

    def _take(self, c: _Conn, raw: bytes) -> bool:
        """One message put in its place. False: it is not one of ours."""
        try:
            msg = _strict(raw)
        except ValueError:
            return False
        if "cancel" in msg:
            if not _is_id(msg["cancel"]):
                return False
            c.todo = [m for m in c.todo if m["id"] != msg["cancel"]]
            w = c.waits.pop(msg["cancel"], None)
            if w is not None:
                self._take_down(w["card"], c.client)
            return True
        mid, args = msg.get("id"), msg.get("args")
        if not _is_id(mid) or "tools" not in msg and not isinstance(msg.get("call"), str) \
                or args is not None and not isinstance(args, dict):
            return False
        if mid in c.waits or any(m["id"] == mid for m in c.todo):
            return False                                    # two calls with one number: which one a cancel means is not known
        if len(c.todo) + len(c.waits) >= MAX_CALLS:
            self._answer(c, mid, {"refused": f"{MAX_CALLS} calls wait already: wait for their answers first."})
            return True
        c.todo.append(msg)
        return True

    # ------------------------------------------------------------------------------------------------ calls and cards
    def _do(self, c: _Conn, msg: dict) -> None:
        mid = msg["id"]
        if msg.get("anyway") is not True and not self._last_used():
            self._say(c, {"id": mid, "elsewhere": True})    # the user went on in another window: it is asked there
            return
        if "tools" in msg:
            self._say(c, dict(self.app.tools(), id=mid))
            return
        name = msg["call"]
        out, card = self.app.call(c.who, c.client, name, msg.get("args") or {})
        if card:
            c.waits[mid] = {"card": card, "name": name, "until": self.clock() + self.wait_s, "out": out}
            self._say(c, {"id": mid, "waiting": card, "up_to_s": self.wait_s})
        else:
            self._answer(c, mid, out)

    def _look_at_cards(self, c: _Conn) -> None:
        for mid, w in list(c.waits.items()):
            no = self.app.gate(w["name"])
            now = None if no else self.app.card(w["card"])
            if no:                                          # the level was lowered while it waited
                out = {"refused": no}
            elif now is None:
                out = {"refused": OTHER}
            elif now.get("state") != WAITING:
                done = now.get("state") == "accepted"
                out = dict(now, text=ACCEPTED) if done else {"card": w["card"], "state": now.get("state"),
                                                             "refused": now.get("why") or SKIPPED}
            elif self.clock() >= w["until"]:
                out = dict(w["out"], **now, text=TOO_LATE)
            else:
                continue
            del c.waits[mid]
            self._answer(c, mid, out, "" if no else w["card"])

    def _answer(self, c: _Conn, mid, out: dict, card: str = "") -> None:
        blocks, error = content(out, self.app.pictures())
        msg = {"id": mid, "content": blocks, "error": error, "project": self.app.project()}
        if card:
            msg["card"] = card
        n = len(self._now_open())
        if n > 1:
            msg["note"] = (f"{n} Fresing Render windows are open. This is the answer of the one whose link is open since "
                           f"{self.since}, " + ("the one the user used last." if self._last_used() else
                                                "which is NOT the one the user used last: tell the user so."))
            blocks.append({"type": "text", "text": msg["note"]})
        self._say(c, msg)

    # ------------------------------------------------------------------------------------------------ out
    def _say(self, c: _Conn, msg: dict) -> None:
        if not c.out:
            c.moved = self.clock()
        c.out += json.dumps(msg).encode("ascii") + b"\n"

    def _send(self, c: _Conn) -> None:
        while c.out:
            try:
                n = c.sock.send(c.out[:1 << 18])
            except BlockingIOError:
                break
            except OSError:
                self._drop(c)
                return
            del c.out[:n]
            c.moved = self.clock()
        if c.full or len(c.out) > MAX_OUT or c.out and self.clock() - c.moved > STUCK_S:
            self._drop(c)


# -------------------------------------------------------------------------------------------------------- the other side

class NoApp(Exception):
    """Why there is no answer, in words for the AI app (and the user who reads it there)."""


NOT_OPEN = ("Fresing Render is not open on this PC, or it does not let AI apps in: open it and switch on Settings > General > "
            "AI apps > Let AI apps on this PC use Fresing Render.")
CLOSED = ("Fresing Render was closed, or no longer lets AI apps in. A change that was not accepted by then was not made.")
MOVED = "The user is changing between Fresing Render windows this moment. Nothing was asked or changed: try again."
FULL = "Fresing Render has too many connections from AI apps: close one of them, then try again."
STOPPED = "This was stopped. A change that was not accepted by then was not made."
FROZEN = "Fresing Render does not answer: it is busy with something long. Nothing was changed by this; try again later."


def knock(port: int, data: bytes, within: float = 10.0) -> bytes | None:
    """What the port of this PC says to ``data`` (the PC check: a stranger at the door); None: nothing listens there."""
    try:
        s = socket.create_connection((HOST, port), timeout=within if data else 1.0)
    except OSError:
        return None
    with s:
        try:
            s.sendall(data)
            return s.recv(1000) if data else b""
        except ConnectionError:
            return b""


class _Stopped(Exception):
    """The call was cancelled from another thread."""


class Client:
    """The other end, for the bridge (0782) and the tests: one connection to the app that was used last. Waits, so never
    on Blender's own thread."""

    def __init__(self, folder: str, name: str, answer_s: float = 20.0, alive=_alive):
        self.folder, self.name, self.answer_s, self.alive = folder, name, answer_s, alive
        self.sock, self.buf, self.n, self.app = None, b"", 0, None
        self.anyway = False                                 # not the app used last: that one cannot be reached
        self.project = ""                                   # what the last answer was about: said at the next hello
        self._off: set = set()                              # calls cancelled
        self._out = threading.Lock()                        # ``cancel`` comes from another thread

    def connect(self) -> "Client":
        """To the app used last. The code may have been used up a moment ago: the files are read three times. Only when it
        cannot be reached at all (it does not know its own answer: a stranger on its port) another one is asked, and
        told so (``anyway``)."""
        frozen = full = False
        for go in range(4):
            apps = open_apps(self.folder, self.alive)
            for app in apps if go == 3 else apps[:1]:
                try:
                    self.sock = socket.create_connection((HOST, app["port"]), timeout=self.answer_s)
                    self.buf, self.app = b"", app
                    self._send({"hello": app["code"], "client": self.name, "knows": self.project})
                    said = self._line(self.answer_s)
                    if hmac.compare_digest(str(said.get("answer")).encode("utf-8", "replace"), app["answer"].encode()):
                        self.anyway = app is not apps[0]
                        return self
                    full = said.get("full") is True
                except TimeoutError:
                    frozen = True
                except (OSError, NoApp, ValueError):
                    pass
                self.close()
                if frozen or full:
                    break
            if frozen or full:                              # the app used last is busy: never the other one instead
                break
            time.sleep(0.2)
        raise NoApp(FROZEN if frozen else FULL if full else NOT_OPEN)

    def close(self) -> None:
        sock, self.sock = self.sock, None
        if sock is not None:
            sock.close()

    def _send(self, msg: dict) -> None:
        with self._out:
            if self.sock is None:
                raise NoApp(CLOSED)
            self.sock.sendall(json.dumps(msg).encode("ascii") + b"\n")

    def _line(self, within: float, mid=None) -> dict:
        """The next message. Looks up every quarter of a second: cancelled, or closed, from another thread?"""
        end = time.monotonic() + within
        while b"\n" not in self.buf:
            sock, left = self.sock, end - time.monotonic()
            if mid in self._off:
                raise _Stopped
            if sock is None:
                raise NoApp(CLOSED)
            if left <= 0:
                raise TimeoutError
            try:
                sock.settimeout(min(left, 0.25))
                data = sock.recv(1 << 16)
            except TimeoutError:
                continue
            if not data:
                raise NoApp(CLOSED)
            self.buf += data
        raw, self.buf = self.buf.split(b"\n", 1)
        return _strict(raw)

    def ask(self, msg: dict, on_wait=None) -> dict:
        """Sends one message with a number of its own and returns its answer. ``on_wait(card)`` is told when it waits for
        the user."""
        self.n += 1
        for _ in range(3):
            if self.sock is not None:
                apps = open_apps(self.folder, self.alive)
                if apps and apps[0]["pid"] != self.app["pid"]:  # the user went on in another window: there from now on
                    self.close()
            if self.sock is None:
                self.connect()
            got = self._ask(self.n, msg, on_wait)
            if not got.get("elsewhere"):
                return got
            self.close()                                    # it knew before its file said so: the files are read again
            time.sleep(0.1)
        raise NoApp(MOVED)

    def _ask(self, mid: int, msg: dict, on_wait) -> dict:
        within = self.answer_s
        try:
            self._send(dict(msg, id=mid, anyway=self.anyway))
            while True:
                got = self._line(within, mid)
                if got.get("id") != mid:
                    continue                                # the late answer of a call given up
                if "waiting" not in got:
                    self.project = str(got.get("project") or self.project)
                    return got
                within = float(got["up_to_s"]) + self.answer_s
                if on_wait is not None:
                    on_wait(got["waiting"])
        except _Stopped:
            return {"id": mid, "content": [{"type": "text", "text": json.dumps({"refused": STOPPED})}], "error": True}
        except TimeoutError:
            self.cancel(mid)
            raise NoApp(FROZEN) from None
        except OSError:
            self.close()
            raise NoApp(CLOSED) from None
        except NoApp:
            self.close()
            raise

    def tools(self) -> dict:
        return self.ask({"tools": True})

    def call(self, name: str, args: dict | None = None, on_wait=None) -> dict:
        return self.ask({"call": name, "args": args or {}}, on_wait)

    def cancel(self, mid) -> None:
        """The user stopped call ``mid`` in the AI app: its card goes, and the thread that waits for it hears so."""
        self._off.add(mid)
        try:
            self._send({"cancel": mid})
        except (OSError, NoApp):
            self.close()
