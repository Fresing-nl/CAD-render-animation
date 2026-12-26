"""Task 0775 – the M0 kit on Linux: an MCP client (the same messages as 0750's test client) starts the kit's bridge
(the Node one Claude Desktop runs from the .mcpb, and the Python fallback), which reaches m0_link.py running in Blender
(5.2.3 as a module) on the Learning hub's crane.

    ~/venv/bin/python -m pytest -q tasks/0775/kit_src/test_m0.py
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
BRIDGES = {"node": ["node", os.path.join(HERE, "bridge", "index.js")],
           "python": [sys.executable, os.path.join(HERE, "bridge", "bridge.py")]}


class App:
    def __init__(self, link):
        self.ctl = os.path.join(os.path.dirname(link), "ctl")
        self.p = subprocess.Popen([PY, os.path.join(HERE, "test_app.py"), "--link", link, "--ctl", self.ctl],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        lines = []
        for line in self.p.stdout:
            lines.append(line)
            if line.startswith("READY"):
                self.port = int(line.split()[1])
                break
        else:
            raise RuntimeError("app did not start:\n" + "".join(lines[-30:]))
        threading.Thread(target=lambda: [None for _ in self.p.stdout], daemon=True).start()

    def do(self, **msg):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(self.ctl)
        s.sendall((json.dumps(msg) + "\n").encode())
        out = json.loads(s.makefile("rb").readline())
        s.close()
        return out

    def wait_card(self, t=20):
        end = time.time() + t
        while time.time() < end:
            st = self.do(state=1)
            if st["cards"]:
                return st["cards"][0]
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
    def __init__(self, link, kind, wait_s=50):
        env = dict(os.environ, FRESING_M0_LINK_DIR=link, FRESING_M0_ANSWER_S="5", FRESING_M0_WAIT_S=str(wait_s))
        self.p = subprocess.Popen(BRIDGES[kind], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env)
        self.q, self.n = queue.Queue(), 0
        threading.Thread(target=self._read, daemon=True).start()
        m = self.get(self.send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                              "clientInfo": {"name": "claude-ai", "version": "0.0-test"}}))
        assert m["result"]["serverInfo"]["name"] == "fresing-render-m0"
        self.send("notifications/initialized", notify=True)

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

    def ask(self, name, args=None, t=30):
        m = self.get(self.call(name, args), t)
        r = m["result"]
        return json.loads(r["content"][0]["text"]), r["isError"]

    def stop(self):
        self.p.stdin.close()
        self.p.wait(5)


@pytest.fixture(scope="module")
def world():
    d = tempfile.mkdtemp(prefix="frm0 ")
    link = os.path.join(d, "m0_link ü")
    app = App(link)
    yield app, link
    app.stop()
    shutil.rmtree(d, ignore_errors=True)


@pytest.fixture(params=["node", "python"])
def kind(request):
    return request.param


def _boom(app):
    return next(n for n in app.do(state=1)["joints"] if "boom" in n.lower())


def test_tools_and_reading(world, kind):
    app, link = world
    c = Client(link, kind)
    tl = c.get(c.send("tools/list"))["result"]["tools"]
    assert sorted(t["name"] for t in tl) == ["card_state", "describe_project", "list_joints", "list_parts",
                                             "set_joint_limit"]
    assert [t["annotations"]["readOnlyHint"] for t in tl if t["name"] == "set_joint_limit"] == [False]
    d, err = c.ask("describe_project")
    assert not err and d["project"] == "m0 test crané.blend" and d["parts"] > 10 and d["joints"] >= 1
    p, err = c.ask("list_parts", {"limit": 5})
    assert not err and p["listed"] == 5 and p["total"] == d["parts"]
    js, err = c.ask("list_joints")
    assert not err and any("boom" in j["name"].lower() for j in js["joints"])
    c.stop()


def test_change_waits_for_accept(world, kind):
    app, link = world
    boom = _boom(app)
    before = app.do(joint=boom)["joint"]
    c = Client(link, kind)
    lo, hi = (-3, 41) if kind == "node" else (-4, 42)
    rid = c.call("set_joint_limit", {"joint": boom, "lower": lo, "upper": hi})
    card = app.wait_card()
    assert card["client"] == "mcp:claude-ai 0.0-test" and f"{lo} … {hi}" in card["title"]
    time.sleep(1.0)
    assert app.do(joint=boom)["joint"] == before, "the project changed before Accept"
    assert c.get(rid, 0.5) is None, "the call answered before Accept"
    assert app.do(accept=card["id"])["ok"]
    m = c.get(rid)
    body = json.loads(m["result"]["content"][0]["text"])
    assert not m["result"]["isError"] and "accepted" in body["card"] and body["after"].startswith(f"{float(lo)}")
    after = app.do(joint=boom)["joint"]
    assert after["use"] and abs(after["rot"][0] - __import__("math").radians(lo)) < 1e-4
    c.stop()


def test_skip_changes_nothing(world, kind):
    app, link = world
    boom = _boom(app)
    before = app.do(joint=boom)["joint"]
    c = Client(link, kind)
    rid = c.call("set_joint_limit", {"joint": boom, "lower": -10, "upper": 10})
    card = app.wait_card()
    app.do(skip=card["id"])
    m = c.get(rid)
    assert m["result"]["isError"] and "skipped" in m["result"]["content"][0]["text"]
    assert app.do(joint=boom)["joint"] == before
    c.stop()


def test_bad_request_gets_no_card(world, kind):
    app, link = world
    c = Client(link, kind)
    body, err = c.ask("set_joint_limit", {"joint": "no such joint", "lower": 0, "upper": 1})
    assert err and "No joint" in body["error"]
    body, err = c.ask("set_joint_limit", {"joint": _boom(app), "lower": 5, "upper": 1})
    assert err and "below" in body["error"]
    assert app.do(state=1)["cards"] == []
    c.stop()


def test_card_not_answered_in_time_then_card_state(world, kind):
    app, link = world
    boom = _boom(app)
    c = Client(link, kind, wait_s=2)
    t0 = time.time()
    body, err = c.ask("set_joint_limit", {"joint": boom, "lower": -1, "upper": 30})
    assert not err and body["state"] == "waiting for the user" and 1.5 < time.time() - t0 < 6
    st, _ = c.ask("card_state", {"card": body["card"]})
    assert st["state"] == "waiting for the user"
    assert app.do(state=1)["cards"], "the card must stay up"
    app.do(accept=body["card"])
    st, err = c.ask("card_state", {"card": body["card"]})
    assert not err and st["state"] == "accepted" and st["result"]["after"].startswith("-1.0")
    c.stop()


def test_cancel_takes_the_card_down(world, kind):
    app, link = world
    c = Client(link, kind)
    rid = c.call("set_joint_limit", {"joint": _boom(app), "lower": -7, "upper": 7})
    app.wait_card()
    c.send("notifications/cancelled", {"requestId": rid, "reason": "user stopped"}, notify=True)
    end = time.time() + 5
    while app.do(state=1)["cards"] and time.time() < end:
        time.sleep(0.1)
    assert app.do(state=1)["cards"] == []
    c.stop()


def test_client_view_reading_only(world, kind):
    app, link = world
    assert app.do(lock=True)["locked"]
    try:
        c = Client(link, kind)
        tl = c.get(c.send("tools/list"))["result"]["tools"]
        assert "set_joint_limit" not in [t["name"] for t in tl] and len(tl) == 4
        body, err = c.ask("set_joint_limit", {"joint": _boom(app), "lower": 0, "upper": 1})
        assert err and "lock" in body["error"] and app.do(state=1)["cards"] == []
        c.stop()
    finally:
        app.do(lock=False)


def test_the_door(world):
    app, link = world
    code = json.load(open(os.path.join(link, [n for n in os.listdir(link) if n[:-5].isdigit()][0])))["code"]
    for first in (b"GET / HTTP/1.1\r\nHost: x\r\n\r\n", b'{"hello": "wrong"}\n'):
        s = socket.create_connection(("127.0.0.1", app.port))
        s.sendall(first)
        s.settimeout(5)
        assert s.recv(100) == b""
        s.close()
    st = app.do(state=1)
    assert any("web request" in x for x in st["log"]) and any("wrong code" in x for x in st["log"])
    assert oct(os.stat(os.path.join(link, [n for n in os.listdir(link) if n[:-5].isdigit()][0])).st_mode)[-3:] == "600"
    assert code   # a code was written


def test_report_has_both_sides(world):
    app, link = world
    text = app.do(report=1)["text"]
    assert text.startswith("M0 REPORT") and "AI apps seen: mcp:claude-ai 0.0-test" in text
    assert "-- bridge log" in text and "initialize from claude-ai" in text and "card accepted after" in text


def test_link_off_says_so(world, kind):
    app, link = world
    app.do(off=1)
    try:
        c = Client(link, kind)
        body, err = c.ask("list_joints")
        assert err and "M0 test link is off" in body["error"]
        tl = c.get(c.send("tools/list"))["result"]["tools"]
        assert len(tl) == 5            # the list comes from the bridge's own copy
        c.stop()
    finally:
        import importlib  # noqa: F401
        app.do(lock=False)
