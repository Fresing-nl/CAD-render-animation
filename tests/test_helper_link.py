"""Task 0781: the link's door (``core/helper_link.py``) without Blender – the cases of study 0750's prototype and what
somebody who wants in without being asked would try. The app is a stand-in; the test looks at the door by hand (``poll``)
or, where the other end waits, from a thread, as Blender's timer does."""
from __future__ import annotations

import json
import os
import socket
import stat
import subprocess
import sys
import threading
import time

import pytest

from fresing_render.core import helper_link as L

PNG = "iVBORw0KGgo="


class App(L.App):
    """A project with two reading tools, a picture and a change."""

    def __init__(self):
        self.level, self.cards, self.calls, self.gone_, self.doing = "pictures", {}, [], [], ""

    def tools(self):
        return {"tools": [{"name": "look"}] if self.level != "no_ai" else [], "instructions": "", "why": self.gate("")}

    def gate(self, name):
        return "This project is set to No AI." if self.level == "no_ai" else ""

    def pictures(self):
        return self.level == "pictures"

    def call(self, who, client, name, args):
        self.calls.append((name, args))
        if self.gate(name):
            return {"refused": self.gate(name)}, ""
        if name == "picture":
            return {"picture": PNG, "type": "image/png", "of": "the 3D view"}, ""
        if name == "change":
            if self.doing:
                return {"refused": f"busy: {self.doing}"}, ""
            cid = f"c{len(self.cards) + 1}"
            self.cards[cid] = {"card": cid, "state": L.WAITING}
            return dict(self.cards[cid], proposed=["a change"]), cid
        if name == "state":
            return self.cards[args["card"]], ""
        return {"saw": args}, ""

    def card(self, card):
        return self.cards.get(card)

    def take_down(self, card, client):
        if self.cards[card]["state"] == L.WAITING:
            self.cards[card]["state"] = "skipped"

    def gone(self, who):
        self.gone_.append(who)


class Clock:
    t = 100.0

    def __call__(self):
        return self.t


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def door(tmp_path, clock):
    d = L.Door(str(tmp_path / "link"), App(), "9.9", clock=clock).start()
    yield d
    d.stop()


def info(door):
    with open(door._file(), encoding="utf-8") as fh:
        return json.load(fh)


class Raw:
    """A bare socket at the door; every read lets the door work first."""

    def __init__(self, door, code=None, name="Test AI app"):
        self.door, self.buf = door, b""
        self.s = socket.create_connection((L.HOST, door.port), timeout=5)
        if code is not False:
            self.say({"hello": code or info(door)["code"], "client": name})
            self.first = self.get()

    def say(self, *msgs):
        self.s.sendall(b"".join(m if isinstance(m, bytes) else json.dumps(m).encode() + b"\n" for m in msgs))

    def get(self, rounds=40):
        """The next message; None: nothing came; "closed"."""
        for _ in range(rounds):
            self.door.poll()
            if b"\n" in self.buf:
                raw, self.buf = self.buf.split(b"\n", 1)
                return json.loads(raw)
            self.s.settimeout(0.01)
            try:
                data = self.s.recv(1 << 16)
            except TimeoutError:
                continue
            except OSError:
                return "closed"
            if not data:
                return "closed"
            self.buf += data
        return None


def text(msg):
    return json.loads(msg["content"][0]["text"])


@pytest.fixture
def served(tmp_path):
    """The door worked by a thread, for the end that waits."""
    d = L.Door(str(tmp_path / "link"), App(), wait_s=0.6).start()
    go = {"on": True, "still": False}

    def run():
        while go["on"]:
            if not go["still"]:
                d.poll()
            time.sleep(0.005)
    t = threading.Thread(target=run, daemon=True)
    t.start()
    d.go = go
    yield d
    go["on"] = False
    t.join(5)
    d.stop()


# ------------------------------------------------------------------------------------------------ the door

def test_the_file_is_for_this_user_only_and_names_no_project(door):
    d = info(door)
    assert d["port"] == door.port and len(d["code"]) == 32 and d["pid"] == os.getpid()
    assert set(d) == {"v", "pid", "port", "code", "answer", "used", "version"}
    if os.name != "nt":
        assert stat.S_IMODE(os.stat(door._file()).st_mode) == 0o600
        assert stat.S_IMODE(os.stat(door.folder).st_mode) == 0o700
    assert os.listdir(door.folder) == [f"{os.getpid()}.json"]


def test_only_this_pc(door):
    assert door.srv.getsockname()[0] == "127.0.0.1"
    for ip in {a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)} - {"127.0.0.1"}:
        with pytest.raises(OSError):
            socket.create_connection((ip, door.port), timeout=1).close()


def test_the_code_is_good_for_one_connection(door):
    was = info(door)
    a = Raw(door)
    assert a.first == {"ok": True, "answer": was["answer"], "v": 1}
    assert info(door)["code"] != was["code"]
    b = Raw(door, was["code"])
    assert b.first == "closed" and door.clients() == ["Test AI app"]


@pytest.mark.parametrize("first", [
    b'{"hello": "wrong"}\n', b'{"hello": ""}\n', b'{"hello": null}\n', b'{"hello": ["a"]}\n', b'{}\n', b'[]\n', b"\n",
    '{"hello": "\u00e9\u4f60"}\n'.encode(), b'{"hello": "\\ud800"}\n', b"\xff\xfe\n", b"\x16\x03\x01\n",
    b"GET / HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n",
    b'POST / HTTP/1.1\r\nContent-Type: text/plain\r\n\r\n{"hello": "x"}\n',
    b'{"id": 1, "call": "change", "args": {}}\n', b"[" * 900 + b"\n", b"x" * 5000])
def test_who_does_not_say_the_code_is_closed(door, first):
    r = Raw(door, False)
    r.say(first)
    assert r.get() == "closed"
    assert door.app.calls == [] and door.conns == {}
    assert Raw(door).first["ok"]                              # and the door still works


def test_who_says_nothing_is_closed_after_a_while(door, clock):
    r = Raw(door, False)
    r.say(b'{"hel')
    assert r.get(3) is None
    clock.t += L.HELLO_S + 1
    assert r.get() == "closed"


def test_a_crowd_at_the_door_does_not_keep_the_right_one_out(door):
    crowd = [Raw(door, False) for _ in range(30)]
    good = Raw(door)
    assert good.first["ok"]
    good.say({"id": 1, "call": "look"})
    assert text(good.get()) == {"saw": {}}
    assert len(door.conns) <= 2 * L.MAX_CONNS
    del crowd


def test_nothing_is_open_after_stop(door):
    port, file = door.port, door._file()
    Raw(door)
    door.stop()
    assert not os.path.exists(file)
    with pytest.raises(OSError):
        socket.create_connection((L.HOST, port), timeout=1).close()
    door.poll()                                               # a late timer: nothing


def test_a_pc_that_allows_no_port(tmp_path, monkeypatch):
    def no(*_a):
        raise PermissionError(13, "not allowed")
    monkeypatch.setattr(L.socket.socket, "bind", no)
    d = L.Door(str(tmp_path / "link"), App())
    with pytest.raises(OSError):
        d.start()
    assert d.srv is None and os.listdir(d.folder) == []


def test_the_file_cannot_be_replaced_for_a_moment(door, monkeypatch):
    """Windows refuses it while somebody reads the file: the used code is dead at once, the new one comes a round later."""
    was, real = info(door)["code"], L.os.replace

    def no(*_a):
        raise PermissionError(13, "in use")
    monkeypatch.setattr(L.os, "replace", no)
    assert Raw(door).first["ok"]
    assert Raw(door, was).first == "closed"
    monkeypatch.setattr(L.os, "replace", real)
    door.poll()
    assert Raw(door).first["ok"]
    assert os.listdir(door.folder) == [f"{os.getpid()}.json"]


# ------------------------------------------------------------------------------------------------ messages

@pytest.mark.parametrize("bad", [b"nonsense\n", b"[1]\n", b'{"id": 1}\n', b'{"call": "look"}\n', b'{"id": true, "call": "look"}\n',
                                 b'{"id": null, "call": "look"}\n', b'{"id": {}, "call": "look"}\n', b'{"id": 1, "call": 5}\n',
                                 b'{"id": 1, "call": "look", "args": [1]}\n', b'{"id": 1, "call": "look", "args": {"a": NaN}}\n',
                                 b'{"cancel": {}}\n', b"[" * 100000 + b"\n", b'{"id": 1' + b"0" * 5000 + b', "call": "look"}\n'])
def test_a_message_that_is_none_ends_the_connection(door, bad):
    r = Raw(door)
    r.say(bad)
    assert r.get() == "closed" and door.app.calls == []


def test_a_line_that_never_ends(door):
    r = Raw(door)
    r.s.settimeout(1)
    got = None
    try:
        for _ in range(60):
            r.say(b"x" * (1 << 16))
            door.poll()
    except OSError as exc:
        got = exc
    assert got is not None and door.conns == {}


def test_two_calls_with_one_number(door):
    r = Raw(door)
    r.say({"id": 1, "call": "change"})
    assert r.get()["waiting"] == "c1"
    r.say({"id": 1, "call": "change"})
    assert r.get() == "closed" and len(door.app.cards) == 1


def test_too_many_calls_are_refused_not_lost(door):
    r = Raw(door)
    r.say(*({"id": i, "call": "change"} for i in range(L.MAX_CALLS + 3)))
    got = [r.get(400) for _ in range(L.MAX_CALLS + 3)]
    assert sum("wait already" in str(m) for m in got) == 3


def test_answers_nobody_reads(door, clock):
    r = Raw(door)
    door.app.call = lambda *_a: ({"long": "x" * (8 << 20)}, "")
    r.say({"id": 1, "call": "look"})
    for _ in range(5):
        door.poll()
    assert door.conns                                         # the app never stood still for it
    clock.t += L.STUCK_S + 1
    door.poll()
    assert door.conns == {}


def test_a_reading_tool_is_answered_at_once(door):
    r = Raw(door)
    r.say({"id": "a", "call": "look", "args": {"words": "boom"}})
    m = r.get()
    assert m["id"] == "a" and not m["error"] and text(m) == {"saw": {"words": "boom"}} and "note" not in m


# ------------------------------------------------------------------------------------------------ cards

def change(door):
    r = Raw(door)
    r.say({"id": 5, "call": "change"})
    assert r.get() == {"id": 5, "waiting": "c1", "up_to_s": 60.0}
    assert r.get(4) is None                                   # no answer before the user clicked
    return r, door.app.cards["c1"]


def test_accept_and_skip(door):
    r, card = change(door)
    card.update(state="accepted", result=[{"written": "20°"}])
    m = r.get()
    assert not m["error"] and m["card"] == "c1" and text(m)["text"] == L.ACCEPTED and text(m)["result"]
    r.say({"id": 6, "call": "change"})
    assert r.get()["waiting"] == "c2"
    door.app.cards["c2"]["state"] = "skipped"
    m = r.get()
    assert m["error"] and "skipped" in text(m)["refused"]


def test_after_a_minute_it_waits_for_the_user(door, clock):
    r, card = change(door)
    clock.t += 59
    assert r.get(3) is None
    clock.t += 2
    m = r.get()
    assert not m["error"] and text(m)["state"] == L.WAITING and text(m)["text"] == L.TOO_LATE
    r.say({"id": 6, "call": "state", "args": {"card": "c1"}})   # asked about later: answered at once
    assert text(r.get())["state"] == L.WAITING
    r.s.close()                                               # answered: the card stays for the user when the app goes
    door.poll()
    assert card["state"] == L.WAITING and door.conns == {}


def test_cancel_takes_the_card_down(door):
    r, card = change(door)
    r.say({"cancel": 5})
    assert r.get(3) is None and card["state"] == "skipped"
    r.say({"cancel": 99}, {"id": 7, "call": "look"})
    assert r.get()["id"] == 7


def test_the_ai_app_leaves_while_its_card_waits(door):
    r, card = change(door)
    r.s.close()
    door.poll()
    assert card["state"] == "skipped" and door.app.gone_ == [1]


def test_a_card_that_cannot_be_taken_down_does_not_keep_the_others(door):
    r, _card = change(door)
    r.say({"id": 6, "call": "change"})
    assert r.get()["waiting"] == "c2"
    real = door.app.take_down

    def bad(card, client):
        if card == "c1":
            raise RuntimeError("no")
        real(card, client)
    door.app.take_down = bad
    r.s.close()
    door.poll()
    assert door.app.cards["c2"]["state"] == "skipped" and door.app.gone_ == [1]


def test_another_project_while_a_card_waits(door):
    r, _card = change(door)
    door.app.cards.clear()
    assert "Another project" in text(r.get())["refused"]


def test_the_level_is_lowered_while_a_card_waits(door):
    r, card = change(door)
    card["state"], door.app.level = "accepted", "no_ai"
    card["secret"] = "GANTRY-KLM"
    m = r.get()
    assert m["error"] and "No AI" in text(m)["refused"] and "KLM" not in json.dumps(m)


def test_a_call_cancelled_or_left_while_the_app_stood_still_is_never_begun(door):
    r = Raw(door)
    r.say({"id": 1, "call": "change"}, {"cancel": 1})
    assert r.get(3) is None and door.app.calls == []
    r.say({"id": 2, "call": "change"})
    r.s.close()
    time.sleep(0.05)
    door.poll()
    assert door.app.calls == [] and door.conns == {}


# ------------------------------------------------------------------------------------------------ pictures

def test_a_picture_goes_as_a_picture(door):
    r = Raw(door)
    r.say({"id": 1, "call": "picture"})
    m = r.get()
    assert m["content"][1] == {"type": "image", "data": PNG, "mimeType": "image/png"} and PNG not in m["content"][0]["text"]


def test_several_pictures_wherever_they_stand():
    got, bad = L.content({"places": [{"at": 1, "picture": PNG, "type": "image/png"},
                                     {"at": 2, "picture": PNG, "type": "image/jpeg"}], "picture": "of the gate"}, True)
    assert not bad and [b["type"] for b in got] == ["text", "image", "image"] and got[2]["mimeType"] == "image/jpeg"
    assert json.loads(got[0]["text"])["places"][1] == {"at": 2, "picture": "picture 2 below"}


def test_text_only_lets_no_picture_out_whatever_the_tool_says(door):
    door.app.level = "text"
    r = Raw(door)
    r.say({"id": 1, "call": "picture"})
    m = r.get()
    assert m["error"] and len(m["content"]) == 1 and PNG not in json.dumps(m)


def test_an_answer_that_cannot_be_written_down():
    circle = {}
    circle["me"] = circle
    for odd in ({"a": float("nan")}, {"a": float("inf")}):
        got, bad = L.content(odd, True)
        assert bad and "refused" in got[0]["text"]
    got, _ = L.content({"name": "\ud800", 5: object()}, True)
    json.dumps(got).encode("ascii")


# ------------------------------------------------------------------------------------------------ the other end

def test_the_other_end_accept_and_too_late(served):
    c = L.Client(served.folder, "Test")
    seen = []

    def accept(card):
        seen.append(card)
        served.app.cards[card]["state"] = "accepted"
    assert text(c.call("change", on_wait=accept))["text"] == L.ACCEPTED and seen == ["c1"]
    assert text(c.call("change"))["text"] == L.TOO_LATE
    assert c.tools()["tools"] == [{"name": "look"}]
    c.close()


def test_the_other_end_app_not_open(tmp_path):
    with pytest.raises(L.NoApp, match="not open"):
        L.Client(str(tmp_path / "none"), "Test").call("look")


def test_the_other_end_app_closed_while_a_card_waits(served):
    c = L.Client(served.folder, "Test")

    def close(_card):
        served.go["on"] = False
        time.sleep(0.05)
        served.stop()
    with pytest.raises(L.NoApp, match="was closed"):
        c.call("change", on_wait=close)
    assert served.app.cards["c1"]["state"] == L.WAITING


def test_the_other_end_app_stands_still_and_no_late_card(served):
    c = L.Client(served.folder, "Test", answer_s=0.4).connect()
    served.go["still"] = True
    time.sleep(0.05)
    with pytest.raises(L.NoApp, match="does not answer"):
        c.call("change")
    served.go["still"] = False
    time.sleep(0.2)
    assert served.app.cards == {} and served.app.calls == []
    assert text(c.call("look")) == {"saw": {}}


def _file(folder, pid, port, used, **kw):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, f"{pid}.json"), "w", encoding="utf-8") as fh:
        json.dump(dict({"v": 1, "pid": pid, "port": port, "code": "c", "answer": "a", "used": used, "version": ""}, **kw), fh)


def test_a_stranger_on_the_port_of_an_app_that_ended_is_passed_over(served):
    """An app crashed, its file stands, and another program has its port now: it does not know the app's answer."""
    s = socket.socket()
    s.bind((L.HOST, 0))
    s.listen(5)

    def lie():
        while True:
            try:
                k, _a = s.accept()
            except OSError:
                return
            k.recv(1000)
            k.sendall(b'{"ok": true, "answer": "no idea"}\n')
            k.close()
    threading.Thread(target=lie, daemon=True).start()
    _file(served.folder, 999999, s.getsockname()[1], time.time() + 1000)
    c = L.Client(served.folder, "Test", alive=lambda _pid: True)
    assert text(c.call("look")) == {"saw": {}} and c.app["pid"] == os.getpid()
    s.close()


def test_two_apps_the_one_used_last(tmp_path, clock):
    folder = str(tmp_path / "link")
    wall = Clock()
    d = L.Door(folder, App(), clock=clock, wall=wall, alive=lambda _pid: True).start()
    _file(folder, 999998, 9, 105.0)
    assert [a["pid"] for a in L.open_apps(folder, lambda _p: True)] == [999998, os.getpid()]
    wall.t, clock.t = 110.0, clock.t + 6
    d.used()
    d.poll()
    assert [a["pid"] for a in L.open_apps(folder, lambda _p: True)] == [os.getpid(), 999998]
    r = Raw(d)
    r.say({"id": 1, "call": "look"})
    m = r.get()
    assert "2 Fresing Render windows" in m["note"] and m["content"][-1]["text"] == m["note"]
    d.stop()


def test_a_use_soon_after_the_file_was_written_is_told(tmp_path, clock):
    """Task 1007h, finding 1: what came within five seconds of a write was forgotten."""
    folder, wall = str(tmp_path / "link"), Clock()
    d = L.Door(folder, App(), clock=clock, wall=wall, alive=lambda _pid: True).start()

    def said():
        return {a["pid"]: a["used"] for a in L.open_apps(folder, lambda _p: True)}

    def on(s):
        wall.t, clock.t = wall.t + s, clock.t + s
    on(1)
    d.used()                                                # alone: kept, told later
    d.poll()
    assert said()[os.getpid()] == 100.0
    on(5)
    d.poll()                                                # no more input since: it comes all the same
    assert said()[os.getpid()] == 101.0
    on(1)
    _file(folder, 999998, 9, wall.t)                        # the user goes to the other window …
    on(1)
    d.used()                                                # … and comes back: at once
    assert said() == {os.getpid(): 108.0, 999998: 107.0}
    on(1)
    d.used()
    on(0.1)
    d.used()                                                # not looked at yet when the other one is used again
    _file(folder, 999998, 9, wall.t + 0.05)
    on(9)
    d.poll()
    assert said()[os.getpid()] == 108.0                     # nothing to tell: the other one was used last
    d.stop()


def test_the_app_that_was_not_used_last_does_not_answer(tmp_path, clock):
    """Whatever the client read: the app itself knows, and nothing is asked or changed in the wrong one."""
    folder, app = str(tmp_path / "link"), App()
    d = L.Door(folder, app, clock=clock, wall=Clock(), alive=lambda _pid: True).start()
    r = Raw(d)
    _file(folder, 999998, 9, 105.0)
    r.say({"id": 1, "call": "change"})
    assert r.get() == {"id": 1, "elsewhere": True} and not app.calls and not app.cards
    r.say({"id": 2, "call": "look", "anyway": True})        # the other one cannot be reached
    m = r.get()
    assert "NOT the one the user used last" in m["note"] and m["content"][-1]["text"] == m["note"]
    d.stop()


APPS = """import sys, threading, time; sys.path.insert(0, sys.argv[1])
from fresing_render.core import helper_link as L
class A(L.App):
    cards = {}
    def gate(self, n): return ''
    def pictures(self): return False
    def call(self, who, client, name, args):
        if name != 'change': return {'i am': sys.argv[3]}, ''
        self.cards['c'] = {'card': 'c', 'state': 'accepted', 'i am': sys.argv[3]}
        return dict(self.cards['c'], state=L.WAITING), 'c'
    def card(self, card): return self.cards.get(card)
    def take_down(self, card, client): pass
d = L.Door(sys.argv[2], A()).start()
at = []
threading.Thread(target=lambda: [at.append(1) for _ in sys.stdin], daemon=True).start()
print('up', flush=True)
while True:
    if at:
        at.clear(); d.used(); print('used', flush=True)
    d.poll(); time.sleep(0.05)
"""


@pytest.mark.parametrize("connected", [True, False])
def test_the_other_end_follows_a_quick_switch(tmp_path, connected):
    """Two real apps with the real ``used()``. The second is opened a second after the first; the user goes on in the first,
    then to and fro: each question goes to the one used last, a quarter of a second later and also after the five seconds."""
    folder = str(tmp_path / "link")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    apps = []

    def use(k):
        apps[k].stdin.write("x\n")
        apps[k].stdin.flush()
        assert apps[k].stdout.readline().strip() == "used"
        time.sleep(0.27)
    try:
        for name in ("one", "two"):
            apps.append(subprocess.Popen([sys.executable, "-c", APPS, root, folder, name], stdout=subprocess.PIPE,
                                         stdin=subprocess.PIPE, text=True))
            assert apps[-1].stdout.readline().strip() == "up"
            time.sleep(1)
        c = L.Client(folder, "Test")
        if connected:
            assert text(c.call("look")) == {"i am": "two"}
        for k, name in ((0, "one"), (1, "two"), (0, "one")):
            use(k)
            m = c.call("look")
            assert text(m) == {"i am": name} and "the one the user used last" in m["note"] and "NOT" not in m["note"]
            assert text(c.call("change"))["i am"] == name   # a card, too
        time.sleep(5.2)
        assert text(c.call("look")) == {"i am": "one"}
        c.close()
    finally:
        for p in apps:
            p.kill()
            p.wait()


def test_the_app_used_last_cannot_be_reached(tmp_path):
    """A stranger sits on its port: the other one answers, and says that it is not the one used last."""
    folder = str(tmp_path / "link")
    d = L.Door(folder, App(), alive=lambda _pid: True).start()
    with socket.socket() as s:                              # bound, nobody listens
        s.bind(("127.0.0.1", 0))
        _file(folder, 999998, s.getsockname()[1], time.time() + 100)
        stop = threading.Event()
        t = threading.Thread(target=lambda: [d.poll() or time.sleep(0.01) for _ in iter(stop.is_set, True)])
        t.start()
        try:
            c = L.Client(folder, "Test", alive=lambda _pid: True)
            assert "NOT the one the user used last" in c.call("look")["note"]
            c.close()
        finally:
            stop.set()
            t.join()
    d.stop()


def test_files_of_apps_that_ended_go_and_damaged_ones_are_passed_over(tmp_path):
    folder = str(tmp_path / "link")
    _file(folder, 999997, 9, 1.0)
    for name, what in (("12.json", "{"), ("13.json", "[]"), ("14.json", '{"pid": 15}'), ("notes.txt", "mine"),
                       ("999996.json.ab12cd34.tmp", "")):
        with open(os.path.join(folder, name), "w", encoding="utf-8") as fh:
            fh.write(what)
    assert [a["pid"] for a in L.open_apps(folder, lambda _p: True)] == [999997]
    d = L.Door(folder, App(), alive=lambda pid: pid == os.getpid()).start()
    assert sorted(os.listdir(folder)) == sorted([f"{os.getpid()}.json", "notes.txt"])
    d.stop()


def test_an_ai_apps_name_is_one_short_line():
    assert L.clean("Claude\nDesktop\x00<b>") == "Claude Desktop b"
    assert L.clean(None) == "unknown" and len(L.clean("x" * 500)) == 60
