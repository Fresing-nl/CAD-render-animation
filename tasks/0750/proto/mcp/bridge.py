"""Task 0750 prototype – the MCP server an AI app starts (stdio). Never app code. Standard library only.

    python bridge.py            (the AI app starts it; FRESING_LINK_DIR = the link folder, default as the app's)

It speaks MCP over stdio (one JSON-RPC message per line): the 2026-07-28 version (``server/discover``, no handshake,
``resultType``) and the older ``initialize`` handshake (2025-11-25 / 2025-06-18) for clients that still use it. Every
tool call goes to the running Fresing Render on this PC (``app_link.py``): it reads the app's link file, sends the
one-time code, and passes the call on. A changing tool waits for the user's Accept or Skip on the card in the app.

The tool list is the bridge's own copy (the AI app asks for it before Fresing Render may be open); the app checks
every call again (its lock, its tools), so a stale list can never change more than the app allows.
"""
from __future__ import annotations

import json
import os
import socket
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import tools_v1 as T   # noqa: E402  (the prototype's tool list; the real one would ship with the bridge)

VERSIONS = ["2026-07-28", "2025-11-25", "2025-06-18"]
LINK_DIR = os.environ.get("FRESING_LINK_DIR", os.path.expanduser("~/.config/fresing_render/link"))
ANSWER_S = float(os.environ.get("FRESING_LINK_ANSWER_S", "20"))     # the app must answer (or put up a card) by then
CARD_S = float(os.environ.get("FRESING_LINK_CARD_S", "600"))        # how long a card may wait for the user
NAME = "fresing-render"
CLIENT = {"name": "unknown"}   # the AI app that started this bridge (its clientInfo): the card says "mcp:<name>"

INSTRUCTIONS = T.SYSTEM + ("\nEvery change you make is shown to the user as a card in Fresing Render; nothing changes "
                           "until they click Accept. A skipped card means: do not try the same step again.")

out_lock = threading.Lock()


def send(obj):
    with out_lock:
        sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
        sys.stdout.flush()


def tool_list(read_only=False):
    out = []
    for t in T.TOOLS:
        if read_only and t["kind"] != T.READ:
            continue
        out.append({"name": t["name"], "description": t["description"], "inputSchema": t["input_schema"],
                    "annotations": {"readOnlyHint": t["kind"] == T.READ, "destructiveHint": False,
                                    "openWorldHint": False}})
    return out


# ---- the running app -------------------------------------------------------------------------------------------
def _alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def open_apps():
    """The apps that are running now, newest-used first."""
    apps = []
    try:
        names = os.listdir(LINK_DIR)
    except OSError:
        return []
    for n in names:
        if not n.endswith(".json"):
            continue
        try:
            d = json.load(open(os.path.join(LINK_DIR, n)))
        except (OSError, ValueError):
            continue
        if _alive(int(d.get("pid", 0))):
            apps.append(d)
    return sorted(apps, key=lambda d: -float(d.get("active", 0)))


class AppConn:
    """One connection to one app; replies are matched to calls by id (a call may wait minutes for its card)."""

    def __init__(self):
        self.sock, self.pid, self.project = None, None, ""
        self.waiting: dict = {}
        self.lock = threading.Lock()
        self.next_id = 1

    def ensure(self):
        if self.sock and self.pid and _alive(self.pid):
            return None
        self.close()
        apps = open_apps()
        if not apps:
            return "Fresing Render is not open. Ask the user to open it (and the project), then try again."
        d = apps[0]
        try:
            s = socket.create_connection(("127.0.0.1", int(d["port"])), timeout=5)
            s.sendall((json.dumps({"hello": d["code"], "client": "mcp:" + CLIENT["name"]}) + "\n").encode())
            f = s.makefile("rb")
            first = json.loads(f.readline() or b"{}")
        except (OSError, ValueError):
            return "Fresing Render did not answer. Ask the user to check that it is open and not frozen."
        if not first.get("ok"):
            return "Fresing Render refused the connection."
        s.settimeout(None)
        self.sock, self.file, self.pid, self.project = s, f, int(d["pid"]), first.get("project", "")
        self.others = len(apps) - 1
        threading.Thread(target=self._reader, daemon=True).start()
        return None

    def close(self):
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
        self.sock = None
        with self.lock:
            for ev in self.waiting.values():
                ev["msgs"].append({"gone": True})
                ev["event"].set()

    def _reader(self):
        sock = self.sock
        while True:
            try:
                line = self.file.readline()
            except (OSError, ValueError):
                line = b""
            if not line:
                if self.sock is sock:
                    self.close()
                return
            msg = json.loads(line)
            with self.lock:
                ev = self.waiting.get(msg.get("id"))
            if ev:
                ev["msgs"].append(msg)
                ev["event"].set()

    def ask(self, payload, cancelled):
        """Send one message; return the app's final answer (after the card, if any) or an error sentence."""
        err = self.ensure()
        if err:
            return {"error": err}
        with self.lock:
            mid = self.next_id
            self.next_id += 1
            ev = {"event": threading.Event(), "msgs": []}
            self.waiting[mid] = ev
        cancelled["app_id"] = mid
        try:
            self.sock.sendall((json.dumps(dict(payload, id=mid)) + "\n").encode())
            deadline = time.time() + ANSWER_S
            card = None
            while True:
                if cancelled.get("yes"):
                    return None
                left = deadline - time.time()
                if left <= 0:
                    if card:
                        self.sock.sendall((json.dumps({"cancel": mid}) + "\n").encode())
                        return {"error": f"The user did not answer the card '{card}' in time; it was taken down "
                                         "and nothing changed. Ask them if they still want it."}
                    self.sock.sendall((json.dumps({"cancel": mid}) + "\n").encode())   # no late card
                    return {"error": "Fresing Render does not answer: it may be busy (a long job, a dialog open). "
                                     "Nothing changed. Try again in a moment."}
                ev["event"].wait(min(left, 0.5))
                ev["event"].clear()
                while ev["msgs"]:
                    m = ev["msgs"].pop(0)
                    if m.get("gone"):
                        return {"error": "Fresing Render was closed while this ran. Nothing more will happen."}
                    if "card" in m:
                        card = m.get("title", "")
                        deadline = time.time() + CARD_S
                        continue
                    return m
        except OSError:
            self.close()
            return {"error": "The connection to Fresing Render broke. Nothing changed after that."}
        finally:
            with self.lock:
                self.waiting.pop(mid, None)

    def cancel(self, mid):
        if self.sock:
            try:
                self.sock.sendall((json.dumps({"cancel": mid}) + "\n").encode())
            except OSError:
                pass


APP = AppConn()
CALLS: dict = {}          # JSON-RPC request id -> {"yes": bool, "app_id": int}


def result(rid, res, legacy):
    if not legacy:
        res = dict(res, resultType="complete")
    send({"jsonrpc": "2.0", "id": rid, "result": res})


def do_call(rid, params, legacy):
    flag = CALLS[rid]
    name, args = params.get("name", ""), params.get("arguments") or {}
    if name not in {t["name"] for t in T.TOOLS}:
        send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": f"Unknown tool: {name}"}})
        return
    ans = APP.ask({"call": name, "args": args}, flag)
    CALLS.pop(rid, None)
    if ans is None or flag.get("yes"):
        return                                  # cancelled: no answer is sent (MCP: the client ignores one anyway)
    if "error" in ans and "result" not in ans:
        body, is_err = {"error": ans["error"]}, True
    else:
        body, is_err = ans.get("result"), bool(ans.get("error"))
        if APP.others:
            body = {"app": APP.project, "note": f"{APP.others + 1} Fresing Render windows are open; this went to "
                                                "the one used last.", "result": body}
    result(rid, {"content": [{"type": "text", "text": json.dumps(body, ensure_ascii=False)}],
                 "structuredContent": body if isinstance(body, dict) else {"result": body},
                 "isError": is_err}, legacy)


def main():
    legacy = False
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            continue
        method, rid, params = msg.get("method"), msg.get("id"), msg.get("params") or {}
        ci = params.get("clientInfo") or (params.get("_meta") or {}).get("io.modelcontextprotocol/clientInfo") or {}
        if isinstance(ci, dict) and ci.get("name"):
            CLIENT["name"] = str(ci["name"])[:60]
        info = {"name": NAME, "version": "0.0.1-proto"}
        if method == "initialize":
            legacy = True
            want = params.get("protocolVersion", "")
            ver = want if want in VERSIONS[1:] else VERSIONS[1]
            send({"jsonrpc": "2.0", "id": rid, "result": {
                "protocolVersion": ver, "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": info, "instructions": INSTRUCTIONS}})
        elif method == "server/discover":
            result(rid, {"supportedVersions": VERSIONS, "capabilities": {"tools": {}},
                         "_meta": {"io.modelcontextprotocol/serverInfo": info}, "instructions": INSTRUCTIONS},
                   legacy)
        elif method == "ping":
            result(rid, {}, legacy)
        elif method == "tools/list":
            locked = False
            if not APP.ensure():
                ans = APP.ask({"tools": True}, {})
                locked = bool(ans.get("locked"))
            result(rid, {"tools": tool_list(read_only=locked)}, legacy)
        elif method == "tools/call":
            CALLS[rid] = {"yes": False}
            threading.Thread(target=do_call, args=(rid, params, legacy), daemon=True).start()
        elif method == "notifications/cancelled":
            flag = CALLS.get(params.get("requestId"))
            if flag:
                flag["yes"] = True
                if flag.get("app_id"):
                    APP.cancel(flag["app_id"])
        elif method and method.startswith("notifications/"):
            pass
        elif rid is not None:
            send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Method not found: {method}"}})


if __name__ == "__main__":
    main()
