"""Task 0750 prototype tests: the MCP bridge + the app's link, on the real crane in Blender (bpy module).

    ~/venv/bin/python -m pytest -q tasks/0750/proto/mcp/test_mcp.py

The main proof: a changing tool puts up a CARD in the app and the project does not change until Accept.
"""
from __future__ import annotations

import json
import os
import queue
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.expanduser("~/venv/bin/python")


class App:
    def __init__(self, link, name):
        self.ctl = os.path.join(link, f"ctl-{name}")
        self.p = subprocess.Popen([PY, os.path.join(HERE, "app_run.py"), "--link", link, "--ctl", self.ctl,
                                   "--project", name], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in self.p.stdout:
            if line.startswith("READY"):
                self.port = int(line.split()[1])
                break
        else:
            raise RuntimeError("app did not start")
        threading.Thread(target=lambda: [None for _ in self.p.stdout], daemon=True).start()

    def do(self, **msg):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(self.ctl)
        s.sendall((json.dumps(msg) + "\n").encode())
        out = json.loads(s.makefile("rb").readline())
        s.close()
        return out

    def state(self):
        return self.do(state=1)

    def wait_card(self, n=1, t=20):
        end = time.time() + t
        while time.time() < end:
            st = self.state()
            if len(st["cards"]) >= n:
                return st["cards"]
            time.sleep(0.1)
        raise AssertionError("no card")

    def stop(self):
        if self.p.poll() is None:
            try:
                self.do(quit=1)
            except OSError:
                pass
            try:
                self.p.wait(10)
            except subprocess.TimeoutExpired:
                self.p.kill()


class Client:
    """A plain MCP client over stdio (the same messages any MCP client sends)."""

    def __init__(self, link, answer_s=4, card_s=60):
        env = dict(os.environ, FRESING_LINK_DIR=link, FRESING_LINK_ANSWER_S=str(answer_s),
                   FRESING_LINK_CARD_S=str(card_s))
        self.p = subprocess.Popen([sys.executable, os.path.join(HERE, "bridge.py")], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True, env=env)
        self.q, self.n = queue.Queue(), 0
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.p.stdout:
            self.q.put(json.loads(line))

    def send(self, method, params=None, notify=False):
        msg = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        if not notify:
            self.n += 1
            msg["id"] = self.n
        self.p.stdin.write(json.dumps(msg) + "\n")
        self.p.stdin.flush()
        return msg.get("id")

    def get(self, rid, t=30):
        end = time.time() + t
        while time.time() < end:
            try:
                m = self.q.get(timeout=0.2)
            except queue.Empty:
                continue
            if m.get("id") == rid:
                return m
        return None

    def call(self, name, args=None):
        return self.send("tools/call", {"name": name, "arguments": args or {}})

    def body(self, m):
        r = m["result"]
        return json.loads(r["content"][0]["text"]), r["isError"]

    def stop(self):
        self.p.stdin.close()
        self.p.wait(5)


@pytest.fixture
def link():
    d = tempfile.mkdtemp(prefix="frlink")
    yield d
    shutil.rmtree(d, ignore_errors=True)


@pytest.fixture
def app(link):
    a = App(link, "crane-a")
    yield a
    a.stop()


def test_discover_and_old_handshake(link):
    c = Client(link)
    m = c.get(c.send("server/discover"))
    assert "2026-07-28" in m["result"]["supportedVersions"] and m["result"]["resultType"] == "complete"
    assert "card" in m["result"]["instructions"]
    c.stop()
    c = Client(link)
    m = c.get(c.send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                    "clientInfo": {"name": "t", "version": "1"}}))
    assert m["result"]["protocolVersion"] == "2025-06-18"
    lst = c.get(c.send("tools/list"))["result"]["tools"]
    assert len(lst) == 21 and "resultType" not in c.get(c.send("ping"))["result"]
    c.stop()


def test_app_closed(link):
    c = Client(link)
    lst = c.get(c.send("tools/list"))["result"]["tools"]
    assert len(lst) == 21                       # the list is known before the app is open
    body, err = c.body(c.get(c.call("model_summary")))
    assert err and "not open" in body["error"]
    c.stop()


def test_a_change_is_a_card_and_nothing_changes_before_accept(app, link):
    c = Client(link)
    before = app.state()
    rid = c.call("add_camera", {"view": "FRONT"})
    cards = app.wait_card()
    assert cards[0]["tool"] == "add_camera" and "Front" in cards[0]["title"].title()
    time.sleep(2.0)                              # the AI waits; the project stays as it was
    mid = app.state()
    assert mid["cameras"] == before["cameras"] and mid["objects"] == before["objects"]
    assert c.get(rid, t=0.5) is None             # no answer to the AI yet
    assert app.do(accept=cards[0]["id"])["ok"]
    body, err = c.body(c.get(rid))
    assert not err and "Camera" in body["did"]
    assert app.state()["cameras"] == before["cameras"] + 1
    c.stop()


def test_the_card_names_the_ai_app(app, link):
    """0749's run helper: a card from an MCP client says which one ("mcp:<its clientInfo name>")."""
    c = Client(link)
    c.get(c.send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                "clientInfo": {"name": "Test AI app", "version": "1"}}))
    rid = c.call("add_camera", {"view": "SIDE"})
    cards = app.wait_card()
    assert cards[0]["helper"] == "mcp:Test AI app"
    assert app.do(skip=cards[0]["id"])["ok"]
    c.get(rid)
    c.stop()


def test_skip_changes_nothing(app, link):
    c = Client(link)
    before = app.state()
    rid = c.call("add_joint", {"name": "Boom luff", "kind": "ROTATE", "parts": ["BOOM.ASM"],
                               "axis": "pin:BOOM.PIN", "plus": "up"})
    cid = app.wait_card()[0]["id"]
    app.do(skip=cid)
    body, err = c.body(c.get(rid))
    assert err and "skipped" in body
    assert app.state()["joints"] == before["joints"] == []
    c.stop()


def test_read_tools_need_no_card(app, link):
    c = Client(link)
    body, err = c.body(c.get(c.call("find_parts", {"words": "boom"})))
    assert not err and app.state()["cards"] == []
    c.stop()


def test_client_view_read_tools_only(app, link):
    app.do(lock=True)
    c = Client(link)
    lst = c.get(c.send("tools/list"))["result"]["tools"]
    assert lst and all(t["annotations"]["readOnlyHint"] for t in lst) and len(lst) == 6
    body, err = c.body(c.get(c.call("add_camera", {"view": "FRONT"})))   # a stale list: the app still refuses
    assert err and "lock" in body["error"] and app.state()["cards"] == []
    body, err = c.body(c.get(c.call("model_summary")))
    assert not err
    c.stop()


def test_busy_app_answers_reads_refuses_changes(app, link):
    app.do(busy="Rendering 12 of 120 frames")
    c = Client(link)
    body, err = c.body(c.get(c.call("add_camera", {"view": "FRONT"})))
    assert err and "busy" in body["error"] and app.state()["cards"] == []
    body, err = c.body(c.get(c.call("model_summary")))
    assert not err
    c.stop()


def test_frozen_app_times_out_and_no_late_card(app, link):
    c = Client(link, answer_s=2)
    c.get(c.call("model_summary"))                # connected
    before = app.state()
    app.do(freeze=5)                              # the app's main thread is blocked (a long dialog, an import)
    t0 = time.time()
    body, err = c.body(c.get(c.call("add_camera", {"view": "FRONT"})))
    assert err and "does not answer" in body["error"] and time.time() - t0 < 4
    time.sleep(4)                                 # the app wakes up and reads the call, then its cancel
    st = app.state()
    assert st["cards"] == [] and st["cameras"] == before["cameras"]
    c.stop()


def test_cancel_takes_the_card_down(app, link):
    c = Client(link)
    before = app.state()
    rid = c.call("add_camera", {"view": "FRONT"})
    app.wait_card()
    c.send("notifications/cancelled", {"requestId": rid, "reason": "user stopped"}, notify=True)
    for _ in range(50):
        if not app.state()["cards"]:
            break
        time.sleep(0.1)
    st = app.state()
    assert st["cards"] == [] and st["cameras"] == before["cameras"] and c.get(rid, t=1) is None
    c.stop()


def test_app_closed_while_a_card_waits(app, link):
    c = Client(link)
    rid = c.call("add_camera", {"view": "FRONT"})
    app.wait_card()
    app.stop()
    body, err = c.body(c.get(rid))
    assert err and "closed" in body["error"]
    c.stop()


def test_two_apps_the_one_used_last_gets_the_card(link):
    a, b = App(link, "crane-a"), App(link, "crane-b")
    try:
        b.do(focus=1)
        c = Client(link)
        rid = c.call("add_camera", {"view": "FRONT"})
        cid = b.wait_card()[0]["id"]
        assert a.state()["cards"] == []
        b.do(accept=cid)
        body, err = c.body(c.get(rid))
        assert not err and body["app"] == "crane-b.blend" and "2 Fresing Render windows" in body["note"]
        assert a.state()["cameras"] < b.state()["cameras"]
        c.stop()
    finally:
        a.stop()
        b.stop()


def _raw(port, first):
    s = socket.create_connection(("127.0.0.1", port), timeout=3)
    s.sendall(first)
    try:
        return s.recv(1000)
    except OSError:
        return b""
    finally:
        s.close()


def test_the_door_is_locked(app, link):
    info = json.load(open(os.path.join(link, f"{app.p.pid}.json")))
    assert oct(os.stat(os.path.join(link, f"{app.p.pid}.json")).st_mode & 0o777) == "0o600"
    assert _raw(app.port, b'{"hello": "wrong"}\n{"id": 1, "tools": true}\n') == b""          # wrong code
    assert _raw(app.port, b"GET / HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n") == b""                # a web page
    assert _raw(app.port, b'{"id": 1, "call": "add_camera", "args": {}}\n') == b""             # no hello
    ok = _raw(app.port, (json.dumps({"hello": info["code"]}) + "\n").encode())
    assert b'"ok": true' in ok
    assert _raw(app.port, (json.dumps({"hello": info["code"]}) + "\n").encode()) == b""        # used once
    # this PC only: the port is not open on the machine's other addresses
    host_ips = {ai[4][0] for ai in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)} - {"127.0.0.1"}
    for ip in host_ips:
        with pytest.raises(OSError):
            socket.create_connection((ip, app.port), timeout=2).close()
    assert app.state()["cards"] == []
