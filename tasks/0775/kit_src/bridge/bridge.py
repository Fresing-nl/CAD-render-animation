"""Task 0775 – the M0 test bridge in Python: the FALLBACK when Claude Desktop's extensions are switched off (the
.mcpb's index.js is the main one; both speak the same). Throw-away, never app code. Standard library only. Started by
claude_desktop_config.json with Fresing Render's own Python (Blender's python.exe).

Made from study 0750's prototype bridge.py. Changed for Windows: os.kill(pid, 0) is NOT a test on Windows – Python's
os.kill there calls TerminateProcess and would CLOSE Fresing Render: the pid is tested with OpenProcess instead.
The link folder is the M0 add-on's (%APPDATA%\\Fresing Render\\m0_link); a card not answered in WAIT_S gives
"waiting for the user" and the card stays (detach); every step is logged in bridge-log.txt.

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
TOOLS = json.load(open(os.path.join(HERE, "tools.json"), encoding="utf-8"))
READ = "read"

VERSIONS = ["2026-07-28", "2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]
if os.environ.get("FRESING_M0_LINK_DIR"):
    LINK_DIR = os.environ["FRESING_M0_LINK_DIR"]
elif sys.platform == "win32":
    LINK_DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "Fresing Render", "m0_link")
else:
    LINK_DIR = os.path.join(os.path.expanduser("~"), ".config", "fresing_render", "m0_link")
ANSWER_S = float(os.environ.get("FRESING_M0_ANSWER_S", "20"))     # the app must answer (or put up a card) by then
CARD_S = float(os.environ.get("FRESING_M0_WAIT_S", "50"))         # how long a call waits on a card
NAME = "fresing-render-m0"
CLIENT = {"name": "unknown"}   # the AI app that started this bridge (its clientInfo): the card says "mcp:<name>"
T0 = time.time()

INSTRUCTIONS = ("You are connected to Fresing Render on the user's PC (a throw-away test link, task 0775). Read the "
                "project with the reading tools. A change is shown to the user as a card in Fresing Render; nothing "
                "changes until they click Accept. A skipped card means: do not try the same step again.")


def log(text):
    try:
        os.makedirs(LINK_DIR, exist_ok=True)
        with open(os.path.join(LINK_DIR, "bridge-log.txt"), "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} +{time.time() - T0:.1f}s pid {os.getpid()} (py) {text}\n")
    except OSError:
        pass

out_lock = threading.Lock()


def send(obj):
    with out_lock:
        sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
        sys.stdout.flush()


def tool_list(read_only=False):
    out = []
    for t in TOOLS:
        if read_only and t["kind"] != READ:
            continue
        out.append({"name": t["name"], "description": t["description"], "inputSchema": t["input_schema"],
                    "annotations": {"readOnlyHint": t["kind"] == READ, "destructiveHint": False,
                                    "openWorldHint": False}})
    return out


# ---- the running app -------------------------------------------------------------------------------------------
def _alive(pid):
    if sys.platform == "win32":                 # never os.kill on Windows: it would end the process
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, int(pid))          # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259               # STILL_ACTIVE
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
        if not (n.endswith(".json") and n[:-5].isdigit()):
            continue
        try:
            with open(os.path.join(LINK_DIR, n), encoding="utf-8") as fh:
                d = json.load(fh)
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
            return ("Fresing Render is not open, or its M0 test link is off. Ask the user to open it with the M0 kit's "
                    "start file and switch the link on (Fresing menu > M0 test link).")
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
        log(f"connected to the app (pid {d['pid']}, port {d['port']}, {len(apps)} open)")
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
            card, card_id = None, ""
            while True:
                if cancelled.get("yes"):
                    return None
                left = deadline - time.time()
                if left <= 0:
                    if card:
                        self.sock.sendall((json.dumps({"detach": mid}) + "\n").encode())
                        log(f"card {card_id} not answered in {CARD_S:.0f} s: 'waiting for the user'")
                        return {"result": {"card": card_id, "state": "waiting for the user", "title": card,
                                           "note": "The card is still up in Fresing Render. Tell the user to Accept "
                                                   "or Skip it there, then call card_state with this card id. Do "
                                                   "not ask for the same change again."}}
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
                        card, card_id = m.get("title", ""), m.get("card", "")
                        log(f"card {card_id} up")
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
    if name not in {t["name"] for t in TOOLS}:
        send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": f"Unknown tool: {name}"}})
        return
    log(f"call {name} {json.dumps(args)[:200]}")
    t0 = time.time()
    ans = APP.ask({"call": name, "args": args}, flag)
    CALLS.pop(rid, None)
    if ans is None or flag.get("yes"):
        log(f"call {name} cancelled by the AI app after {time.time() - t0:.1f} s")
        return                                  # cancelled: no answer is sent (MCP: the client ignores one anyway)
    if "error" in ans and "result" not in ans:
        body, is_err = {"error": ans["error"]}, True
    else:
        body, is_err = ans.get("result"), bool(ans.get("error"))
        if APP.others:
            body = {"app": APP.project, "note": f"{APP.others + 1} Fresing Render windows are open; this went to "
                                                "the one used last.", "result": body}
    log(f"answer {name} after {time.time() - t0:.2f} s{' (error)' if is_err else ''}: {json.dumps(body)[:160]}")
    result(rid, {"content": [{"type": "text", "text": json.dumps(body, ensure_ascii=False)}],
                 "structuredContent": body if isinstance(body, dict) else {"result": body},
                 "isError": is_err}, legacy)


def main():
    legacy = False
    log(f"start (M0 kit 1, Python {sys.version.split()[0]}, {sys.platform}, link folder {LINK_DIR})")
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
            CLIENT["name"] = str(ci["name"])[:60] + (" " + str(ci["version"])[:20] if ci.get("version") else "")
        info = {"name": NAME, "version": "0.0.1"}
        if method == "initialize":
            legacy = True
            want = params.get("protocolVersion", "")
            ver = want if want in VERSIONS[1:] else VERSIONS[1]
            log(f"initialize from {CLIENT['name']}: asked {want}, answered {ver}")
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
    log("stdin closed: the AI app stopped the bridge")
