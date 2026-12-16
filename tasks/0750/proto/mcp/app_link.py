"""Task 0750 prototype – the APP side of the AI link (would live in the app; here it runs inside Blender as a module).

Never app code. Standard library only. The app listens on 127.0.0.1 only (never another address), on a port the
system picks, and writes one small file per running app into the link folder:

    <link folder>/<pid>.json   {"pid", "port", "code", "project", "active", "version"}   (only the user can read it)

A program that wants to talk to the app (the bridge an AI app starts) must read that file and send the code first.
The code is good for ONE connection: once used, the app writes a new one. A web page cannot read the file, and a
connection that starts like a web request (GET / POST / …) is closed at once.

Messages: one JSON object per line, both ways.
  -> {"hello": "<code>", "client": "<name>"}         <- {"ok": true, "project": ..., "locked": bool}
  -> {"id": 7, "tools": true}                         <- {"id": 7, "instructions": ..., "tools": [...]} (lock on: read tools only)
  -> {"id": 8, "call": "<tool>", "args": {...}}
       a READ tool:  answered at once                 <- {"id": 8, "result": {...}}
       a STEP tool:  a CARD is put up in the app       <- {"id": 8, "card": "<card id>", "title": "..."} (at once)
                     nothing changes until the user clicks Accept on the card; then the tool runs:
                                                      <- {"id": 8, "result": {...}}
                     Skip:                            <- {"id": 8, "result": {"skipped": "..."}, "error": true}
  -> {"cancel": 8}                                    the card of call 8 is taken down, nothing changes
Busy (a long job runs): STEP calls are refused with a plain sentence, READ calls are answered.
"""
from __future__ import annotations

import json
import os
import secrets
import select
import socket
import time

READ, STEP = "read", "step"
HTTP_START = (b"GET ", b"POST", b"PUT ", b"HEAD", b"OPTI", b"DELE", b"PATC", b"CONN", b"TRAC")
MAX_LINE = 1 << 20
HELLO_WITHIN_S = 5.0


class Card:
    def __init__(self, cid, conn_id, call_id, tool, args, title):
        self.id, self.conn_id, self.call_id = cid, conn_id, call_id
        self.tool, self.args, self.title = tool, args, title
        self.made = time.time()


class Link:
    """``tools``: the tool list (dicts with name, kind, description, input_schema); ``run(tool, args)`` runs one;
    ``locked()``: the Client view's lock; ``busy()``: "" or what the app is busy with; ``project()``: its name."""

    def __init__(self, folder, tools, instructions, run, locked, busy=lambda: "", project=lambda: "", version="0"):
        self.folder, self.tools, self.instructions = folder, tools, instructions
        self.run, self.locked, self.busy, self.project, self.version = run, locked, busy, project, version
        self.by_name = {t["name"]: t for t in tools}
        self.cards: dict[str, Card] = {}
        self.conns: dict[int, dict] = {}
        self.log: list = []
        self.active = time.time()
        self.srv = None

    # ---- start / stop -------------------------------------------------------------------------------------------
    def start(self):
        os.makedirs(self.folder, exist_ok=True)
        self.srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.srv.bind(("127.0.0.1", 0))          # this PC only
        self.srv.listen(4)
        self.srv.setblocking(False)
        self.port = self.srv.getsockname()[1]
        self._new_code()
        return self

    def _file(self):
        return os.path.join(self.folder, f"{os.getpid()}.json")

    def _new_code(self):
        self.code = secrets.token_hex(16)
        self._write()

    def _write(self):
        tmp = self._file() + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump({"pid": os.getpid(), "port": self.port, "code": self.code, "project": self.project(),
                       "active": self.active, "version": self.version}, f)
        os.replace(tmp, self._file())

    def focus(self):
        """The app's window got the focus: the bridge picks the app used last when two are open."""
        self.active = time.time()
        self._write()

    def stop(self):
        for c in list(self.conns.values()):
            c["sock"].close()
        self.conns.clear()
        if self.srv:
            self.srv.close()
        try:
            os.remove(self._file())
        except OSError:
            pass

    # ---- the cards (what the app's panel would draw) ------------------------------------------------------------
    def accept(self, cid):
        card = self.cards.pop(cid, None)
        if not card:
            return False
        try:
            res = self.run(card.tool, card.args)
            err = bool(isinstance(res, dict) and res.get("error"))
        except Exception as e:                      # the tool failed: say so, the AI sees it
            res, err = {"error": f"{type(e).__name__}: {e}"}, True
        if isinstance(res, dict) and not err:
            res = dict(res, card="The user accepted this step; it is done.")
        self._reply(card.conn_id, {"id": card.call_id, "result": res, "error": err})
        self.log.append(("accepted", card.tool))
        return True

    def skip(self, cid, why="The user skipped this step. Nothing changed."):
        card = self.cards.pop(cid, None)
        if not card:
            return False
        self._reply(card.conn_id, {"id": card.call_id, "result": {"skipped": why}, "error": True})
        self.log.append(("skipped", card.tool))
        return True

    def accept_all(self):
        for cid in sorted(self.cards, key=lambda c: self.cards[c].made):
            self.accept(cid)

    # ---- one poll (the app calls this from a timer, ~20 times a second while a connection is open) --------------
    def poll(self, timeout=0.0):
        socks = [self.srv] + [c["sock"] for c in self.conns.values()]
        r, _, _ = select.select(socks, [], [], timeout)
        for s in r:
            if s is self.srv:
                try:
                    sock, addr = self.srv.accept()
                except OSError:
                    continue
                if addr[0] != "127.0.0.1":
                    sock.close()
                    continue
                sock.setblocking(False)
                self.conns[id(sock)] = {"sock": sock, "buf": b"", "ok": False, "since": time.time()}
            else:
                self._read(self.conns.get(id(s)))
        now = time.time()
        for k, c in list(self.conns.items()):
            if not c["ok"] and now - c["since"] > HELLO_WITHIN_S:
                self._drop(k)

    def _drop(self, k):
        c = self.conns.pop(k, None)
        if c:
            c["sock"].close()
            for cid in [cid for cid, card in self.cards.items() if card.conn_id == k]:
                self.cards.pop(cid)                 # the AI app went away: its cards go, nothing changes

    def _read(self, c):
        if c is None:
            return
        k = id(c["sock"])
        try:
            data = c["sock"].recv(65536)
        except BlockingIOError:
            return
        except OSError:
            data = b""
        if not data:
            self._drop(k)
            return
        c["buf"] += data
        if not c["ok"] and c["buf"][:4] in HTTP_START:
            self._drop(k)                            # a browser or web page: never
            return
        if len(c["buf"]) > MAX_LINE:
            self._drop(k)
            return
        while b"\n" in c["buf"]:
            line, c["buf"] = c["buf"].split(b"\n", 1)
            try:
                msg = json.loads(line.decode("utf-8"))
            except ValueError:
                self._drop(k)
                return
            if not c["ok"]:
                if isinstance(msg, dict) and secrets.compare_digest(str(msg.get("hello", "")), self.code):
                    c["ok"] = True
                    c["client"] = str(msg.get("client", "unknown"))[:80]   # 0749's run helper: "mcp:<client name>"
                    self._new_code()                 # one time: the next connection needs the new code
                    self._reply(k, {"ok": True, "project": self.project(), "locked": bool(self.locked())})
                    continue
                self._drop(k)
                return
            self._handle(k, msg)

    def _reply(self, k, obj):
        c = self.conns.get(k)
        if not c:
            return
        c["sock"].setblocking(True)
        try:
            c["sock"].sendall((json.dumps(obj, default=str) + "\n").encode("utf-8"))
        except OSError:
            self._drop(k)
            return
        c["sock"].setblocking(False)

    def tool_list(self):
        lock = bool(self.locked())
        return [{"name": t["name"], "description": t["description"], "input_schema": t["input_schema"],
                 "read_only": t["kind"] == READ}
                for t in self.tools if not (lock and t["kind"] != READ)]

    def _handle(self, k, msg):
        mid = msg.get("id")
        if "cancel" in msg:
            for cid in [cid for cid, card in self.cards.items()
                        if card.conn_id == k and card.call_id == msg["cancel"]]:
                self.cards.pop(cid)
                self.log.append(("cancelled", cid))
            return
        if msg.get("tools"):
            self._reply(k, {"id": mid, "instructions": self.instructions, "tools": self.tool_list(),
                            "project": self.project(), "locked": bool(self.locked())})
            return
        name, args = str(msg.get("call", "")), msg.get("args") or {}
        t = self.by_name.get(name)
        if t is None:
            self._reply(k, {"id": mid, "result": {"error": f"No tool '{name}'."}, "error": True})
            return
        if t["kind"] == READ:
            try:
                res = self.run(name, args)
            except Exception as e:
                res = {"error": f"{type(e).__name__}: {e}"}
            self._reply(k, {"id": mid, "result": res, "error": bool(isinstance(res, dict) and res.get("error"))})
            return
        if self.locked():
            self._reply(k, {"id": mid, "result": {"error": "The Client view's lock is on: I can only look and "
                                                            "point, not change the project."}, "error": True})
            return
        b = self.busy()
        if b:
            self._reply(k, {"id": mid, "result": {"error": f"The app is busy ({b}). Nothing changed; try this step "
                                                            "again when it is done."}, "error": True})
            return
        cid = secrets.token_hex(4)
        title = card_title(name, args)
        self.cards[cid] = Card(cid, k, mid, name, args, title)
        self.cards[cid].helper = self.conns.get(k, {}).get("client", "unknown")
        self.log.append(("card", name))
        self._reply(k, {"id": mid, "card": cid, "title": title})


def card_title(name, args):
    """What the card says, in the user's words (the prototype's short form)."""
    words = name.replace("_", " ").capitalize()
    main = args.get("name") or args.get("joint") or args.get("animation") or args.get("look") or args.get("view") \
        or args.get("part") or args.get("where") or ""
    return f"{words}: {main}" if main else words
