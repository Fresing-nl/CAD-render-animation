"""Task 0863b: fetching a real place – the yes, the servers' answers good and bad, Cancel, the proxy, the folder beside the
project. Every answer comes from a small server in this process (``place_server.py``): **no test reaches the network**
(``only_here`` fails one that tries)."""

import json
import os
import shutil
import socket
import threading
import time
from pathlib import Path

import bpy
import numpy as np
import place_server as SV
import pytest

import fresing_render
from fresing_render.blender import locations, place_fetch as F, travel_check
from fresing_render.core import place_store as P, travel_check as core_travel

SQ = P.Square.of(SV.LAT, SV.LON, 400)


@pytest.fixture(scope="module", autouse=True)
def app():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(autouse=True)
def only_here(monkeypatch):
    """No name is looked up and nothing but this PC is connected to."""
    real = socket.socket.connect

    def connect(self, to):
        assert to[0] == "127.0.0.1", f"a test went to the network: {to}"
        return real(self, to)
    monkeypatch.setattr(socket.socket, "connect", connect)
    look = socket.getaddrinfo

    def lookup(host, *a, **k):                         # (without a network a real server's name fails by itself: the test
        assert host in ("127.0.0.1", "localhost"), f"a test looked up a server of the network: {host}"     # would pass by luck)
        return look(host, *a, **k)
    monkeypatch.setattr(socket, "getaddrinfo", lookup)
    for n in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
        monkeypatch.delenv(n, raising=False)


@pytest.fixture
def srv(monkeypatch, tmp_path):
    s = SV.Server()
    monkeypatch.setenv(F.ENV, str(tmp_path / "config" / "yes.json"))
    monkeypatch.setattr(F, "policy", lambda: s.policy(s.use))
    monkeypatch.setattr(F, "_temp_root", lambda: str(tmp_path / "temp"))
    monkeypatch.setattr(F, "_off", lambda pol, real=F._off: "" if pol.use != "off" else real(pol))
    monkeypatch.setattr(F, "_online", lambda: True)
    monkeypatch.setattr(F, "WAITS", (0.05, 0.05))
    monkeypatch.setattr(F, "LOOK_S", 0.0)
    monkeypatch.setattr(F, "STEP_S", 0.05)
    s.use = "on"
    for d in (F._PARTS, F._LATER, F._AT, F._LOOKED, F._BEFORE, F._BAD, F._MINE):
        d.clear()
    F._JOB[0] = None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    yield s
    if F.job():
        F.job().cancel()
    s.close()


def scene():
    return bpy.context.scene


def fetch(want=P.KEYS, sq=SQ, **more):
    j = F.start(scene(), sq, want, **more)
    assert j.wait(60) != "running"
    return j


def nothing_kept(tmp_path) -> bool:
    return not scene().get(F.PROP) and not [p for p in (tmp_path / "temp").rglob("*")] if (tmp_path / "temp").exists() \
        else not scene().get(F.PROP)


# ------------------------------------------------------------------------------------------------------------- a good one

def test_a_square_becomes_a_place(srv, tmp_path):
    done = []
    j = fetch(on_done=done.append)
    assert (j.state, j.error, done) == ("done", "", [j]) and j.share == 1.0
    pl = j.kept.make()
    assert pl.counts and pl.terrain and j.kept.heights.max() > 20 and set(np.unique(j.kept.cover)) == {10, 30}
    assert srv.most == 1, "never two requests at once"
    assert P.look(j.folder, SQ, P.KEYS) and F.folder(scene()) == j.folder
    assert len(F.credits(scene())) == 3 and F.missing_words(scene()) == ""
    assert F.kept(scene()).make().counts == pl.counts
    big = [len(srv.files[p]) for p in srv.files if "N44" in p and p.startswith("/heights")]
    assert max(big) > 70000 and any(int(h["Range"][6:].split("-")[0]) > 0 for _, p, h, _ in srv.seen if "Range" in h)


def test_what_goes_out_and_nothing_else(srv, tmp_path):
    """Every request: an address of the table, the app's name and version, the square's corners – nothing of the project."""
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Secret Customer.blend"))
    j = fetch()
    assert j.state == "done" and set(srv.url + p for _, p, _, _ in srv.seen) == set(j.asked)
    for method, path, headers, body in srv.seen:
        assert P.in_table(srv.url + path, srv.policy()) in P.KEYS and "?" not in path
        assert set(headers) <= {"Host", "User-Agent", "Accept", "Connection", "Accept-Encoding", "Content-Type", "Content-Length",
                                "Range"}
        assert headers["User-Agent"] == (f"FresingRender/{fresing_render.__version__} (real place; "
                                         "+https://github.com/Fresing-nl/CAD-render-animation)")
        assert b"Secret" not in body and "Secret" not in path + str(headers)
        assert (method == "POST") == (path == "/api/interpreter")
    assert SV.query_of(next(s for s in srv.seen if s[0] == "POST")) == P.query(SQ)


def test_the_same_square_is_not_asked_again(srv, tmp_path):
    j = fetch()
    n = len(srv.seen)
    srv.use = "off"                                       # it may not even be asked: it is there
    again = fetch()
    assert again.state == "done" and len(srv.seen) == n and again.folder == j.folder and not again.asked
    srv.use = "on"
    assert fetch(sq=P.Square.of(SV.LAT, SV.LON, 300)).asked, "another square is asked"
    n = len(srv.seen)
    assert fetch(again=True, want=("map",)).state == "done" and len(srv.seen) == n + 1


def test_only_what_is_missing_is_asked(srv):
    j = fetch(("map",))
    assert j.asked == [srv.url + "/api/interpreter"] and j.kept.heights is None
    k = fetch()
    assert k.state == "done" and "/api/interpreter" not in "".join(k.asked) and k.kept.heights is not None
    m = fetch(("map",))
    assert not m.asked and m.kept.cover is not None, "what is there stays"


def test_open_sea_has_no_files(srv):
    for p in list(srv.files):
        if "W031" in p or "W033" in p:
            del srv.files[p]
    j = fetch()
    assert j.state == "done" and "50 %" in " ".join(j.kept.notes) and not j.kept.heights[:, 0].any()
    assert np.array_equal(F.kept(scene()).heights, j.kept.heights)


def test_an_own_server_without_any_of_the_files_is_a_wrong_address(srv, tmp_path):
    srv.files.clear()
    j = fetch()
    assert j.state == "failed" and "the address is wrong" in j.error and nothing_kept(tmp_path)


def test_the_public_stores_say_that_a_file_is_not_there(srv, monkeypatch):
    """Without own servers: 404 counts as open sea only in the store's own words, not a proxy's or a hotel's page."""
    from dataclasses import replace
    by = {k: replace(s, base=srv.servers()[k]) for k, s in P.BY_KEY.items() if k in P.KEYS}
    monkeypatch.setattr(P, "BY_KEY", by)
    monkeypatch.setattr(F, "policy", lambda: P.Policy("on"))
    srv.files.clear()
    j = fetch()
    assert j.state == "done" and not j.kept.heights.any() and "sea level" in j.kept.notes[0]
    srv.play["heights"] = [("code", 404)]
    F._PARTS.clear()
    j = fetch(again=True)
    assert j.state == "failed" and "a web page answered" in j.error


# ----------------------------------------------------------------------------------------------------------------- the yes

def test_nothing_is_sent_before_a_yes(srv, tmp_path):
    srv.use = "ask"
    q = F.question(SQ)
    assert q["ask"] and len(q["rows"]) == 3 and q["never"] and q["expect"].words and not q["off"]
    with pytest.raises(F.Refused, match="before you agreed"):
        F.start(scene(), SQ)
    assert not srv.seen and not F.agreed()
    F.agree(("map",))
    assert not F.question(SQ, ("map",))["ask"] and F.question(SQ)["ask"]
    with pytest.raises(F.Refused):
        F.start(scene(), SQ)
    F.agree()
    assert not F.question(SQ)["ask"] and fetch().state == "done"
    F.take_back()
    assert F.question(SQ)["ask"] and not F.agreed()


def test_another_server_is_asked_about_again(srv, monkeypatch):
    srv.use = "ask"
    F.agree()
    monkeypatch.setattr(F, "policy", lambda: P.Policy("ask", {"heights": "https://files.example.org/"}))
    q = F.question(SQ)
    assert q["ask"] and "files.example.org" in q["rows"][1]["to"] and F.question(SQ, ("heights",))["ask"]


def test_a_yes_that_cannot_be_read_is_none(srv, tmp_path):
    srv.use = "ask"
    F.agree()
    p = Path(os.environ[F.ENV])
    for junk in ("", "{", "[]", '{"yes": [1]}', '{"yes": 5}', '{"yes": [{"key": "map"}]}'):
        p.write_text(junk)
        assert F.agreed() == set() and F.question(SQ)["ask"]


def test_a_yes_that_cannot_be_kept_is_none(srv, tmp_path, monkeypatch):
    srv.use = "ask"
    (tmp_path / "file").write_text("")
    monkeypatch.setenv(F.ENV, str(tmp_path / "file" / "yes.json"))
    with pytest.raises(F.Refused, match="could not be kept"):
        F.agree()


def test_the_company_and_the_online_switch(srv, monkeypatch):
    srv.use = "off"
    with pytest.raises(F.Refused, match="Test company"):
        F.start(scene(), SQ)
    monkeypatch.undo()
    with pytest.raises(F.Refused, match="Online access is off"):      # (Blender as a Python module: off)
        F.start(scene(), SQ)
    assert not srv.seen


def test_switched_off_line_while_it_runs(srv, monkeypatch, tmp_path):
    srv.play["map"] = ["hang"]
    j = F.start(scene(), SQ)
    SV.until(lambda: srv.seen)
    monkeypatch.setattr(F, "_online", lambda: False)
    F.tick()
    assert j.state == "cancelled" and "switched off" in j.error and nothing_kept(tmp_path)


# -------------------------------------------------------------------------------------------------------- answers gone wrong

BAD = {
    "html": ("html", "a web page answered"), "code 400": (("code", 400), "did not understand"),
    "code 403": (("code", 403), "refuses this app"), "code 406": (("code", 406), "refuses this app"),
    "code 407": (("code", 407), "Windows log-in is not tried"), "code 500": (("code", 500), "has a fault"),
    "cut": ("cut", "broke off"), "drop": ("drop", "broke off"), "elsewhere": (("send_on", "https://example.org/x"), "another address"),
    "inside": (("send_on", "/other/x"), "another address"), "ftp": (("send_on", "file:///etc/passwd"), "another address"),
    "too big": (("big", 10 ** 10), "far more than"), "busy long": (("busy", 7200), "asks to wait until")}


@pytest.mark.parametrize("key", ["map", "heights"])
@pytest.mark.parametrize("name", list(BAD))
def test_every_failure_is_one_sentence_and_keeps_nothing(srv, tmp_path, key, name):
    act, words = BAD[name]
    srv.play[key] = [act]
    j = fetch()
    assert j.state == "failed" and words in j.error, j.error
    assert "From files…" in j.error and "\n" not in j.error and len(j.error) < 330 and "Error" not in j.error
    assert nothing_kept(tmp_path)


@pytest.mark.parametrize("raw, words", [
    (b"", "cannot be used"), (b'{"elements": [', "cannot be used"), (b"\x1f\x8b\x08broken", "cannot be used"),
    (b"\0" * 5000, "cannot be used"),
    (SV.elements(remark='runtime error: Query timed out in "query" at line 3 after 61 seconds.'), "stopped before it was done"),
    (SV.elements({"type": "node", "id": 1, "lat": 44, "lon": -30}, remark="runtime error: Query run out of memory"),
     "stopped before it was done")])
def test_half_a_map_is_none(srv, tmp_path, raw, words):
    srv.play["map"] = [("raw", raw)]
    j = fetch()
    assert j.state == "failed" and words in j.error and nothing_kept(tmp_path)
    assert fetch().state == "done", "and the next try starts anew"


@pytest.mark.parametrize("act, words", [("whole", "only whole ones"), ("html", "a web page answered"), ("shifted", "another part")])
def test_a_store_that_gives_the_wrong_part(srv, tmp_path, act, words):
    srv.play["cover"] = [act]
    j = fetch()
    assert j.state == "failed" and words in j.error and nothing_kept(tmp_path)


def test_a_file_that_changes_while_it_is_read(srv):
    srv.play["heights"] = ["good"] * 5
    # the padded files (N44) need several parts: the second part of one comes from another edition
    n = {"seen": 0}
    real = srv._do

    def do(h, body):
        if "N44" in h.path and "heights" in h.path:
            n["seen"] += 1
            if n["seen"] == 2:
                srv.play["heights"] = ["changed"]
        return real(h, body)
    srv._do = do
    j = fetch()
    assert j.state == "failed" and "another part" in j.error


def test_an_answer_without_end_is_stopped(srv, monkeypatch, tmp_path):
    monkeypatch.setattr(F, "MAP_MOST", 2_000_000)
    srv.play["map"] = ["endless"]
    j = fetch()
    assert j.state == "failed" and "far more than" in j.error and nothing_kept(tmp_path)


def test_after_a_failure_only_the_rest_is_asked(srv):
    srv.play["heights"] = [("code", 500)]
    assert fetch().state == "failed"
    n = len(srv.paths("map"))
    j = fetch()
    assert j.state == "done" and len(srv.paths("map")) == n == 1


def test_a_server_that_is_not_there(srv, monkeypatch, tmp_path):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    monkeypatch.setattr(F, "policy", lambda: P.Policy("on", {**srv.servers(), "map": f"http://127.0.0.1:{port}/api/"}))
    assert "does not take the connection" in fetch().error
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: (_ for _ in ()).throw(socket.gaierror(11001, "no name")))
    assert "cannot be found" in fetch().error and nothing_kept(tmp_path)


def test_a_slow_server_ends_in_time(srv, monkeypatch, tmp_path):
    monkeypatch.setattr(F, "MAP_FIRST_S", 0.3)
    srv.play["map"] = ["hang"]
    assert "does not answer" in fetch().error
    monkeypatch.setattr(F, "MAP_TOTAL_S", 0.4)            # a byte now and then never runs into the first limit
    monkeypatch.setattr(F, "MAP_FIRST_S", 20)
    srv.play["map"] = ["drip"]
    j = fetch()
    assert "takes too long" in j.error and nothing_kept(tmp_path)


# ---------------------------------------------------------------------------------------------------------- a busy server

def test_a_busy_server_is_asked_three_times_in_all(srv):
    srv.play["map"] = [("busy", 1), "busy"]
    t = time.monotonic()
    j = fetch(("map",))
    assert j.state == "done" and len(srv.paths("map")) == 3 and time.monotonic() - t >= 1.9
    assert len(srv.paths("status")) == 1, "it did not say how long: its own page was asked"
    F._PARTS.clear(), F._LATER.clear()
    srv.seen.clear()
    srv.play["map"] = [("code", 504)] * 5
    j = fetch(("map",), again=True)
    assert j.state == "failed" and "too busy" in j.error and len(srv.paths("map")) == 3


def test_a_long_wait_is_kept_to(srv):
    srv.play["heights"] = [("busy", 3600)]
    j = fetch()
    assert "asks to wait until" in j.error and len(srv.paths("heights")) == 1
    n = len(srv.seen)
    assert "asks to wait until" in fetch().error and len(srv.seen) == n, "and it is not asked before"


def test_a_date_as_the_time_to_wait():
    import email.utils
    ahead = email.utils.formatdate(time.time() + 90, usegmt=True)
    assert 85 < F._said_wait({"retry-after": ahead}) < 95 and F._said_wait({"retry-after": "7"}) == 7
    assert F._said_wait({}) is None and F._said_wait({"retry-after": "soon"}) is None and F._said_wait({"retry-after": "-5"}) is None


# ----------------------------------------------------------------------------------------------------------------- cancel

@pytest.mark.parametrize("key, act", [("map", "hang"), ("map", "drip"), ("heights", "hang"), ("map", ("busy", 100)),
                                      ("map", "endless")])
def test_cancel_at_any_moment(srv, tmp_path, key, act):
    srv.play[key] = [act]
    j = F.start(scene(), SQ)
    SV.until(lambda: srv.paths(key) and (act != ("busy", 100) or "asked again" in j.words))
    t = time.monotonic()
    assert F.cancel() and j.state == "cancelled" and time.monotonic() - t < 0.2
    j._thread.join(5)
    assert not j._thread.is_alive(), "the connection was closed"
    F.tick()
    assert j.state == "cancelled" and nothing_kept(tmp_path) and not F.busy() and not F.cancel()
    F._LATER.clear()                                      # (a wait the server asked for outlives a Cancel)
    assert fetch().state == "done"


def test_cancel_while_the_answers_are_read(srv, monkeypatch, tmp_path):
    go, there = threading.Event(), threading.Event()
    real = P.assemble

    def slow(*a, **k):
        there.set()
        go.wait(20)
        return real(*a, **k)
    monkeypatch.setattr(P, "assemble", slow)
    j = F.start(scene(), SQ)
    assert there.wait(20) and F.cancel()
    go.set()
    j._thread.join(20)
    F.tick()
    assert j.state == "cancelled" and nothing_kept(tmp_path)


def test_two_at_once_are_refused(srv):
    srv.play["map"] = ["hang"]
    F.start(scene(), SQ)
    with pytest.raises(F.Refused, match="already"):
        F.start(scene(), SQ)
    with pytest.raises(F.Refused, match="already"):
        F.from_files(scene(), SQ, "x.osm")


def test_a_fault_in_the_app_ends_in_words(srv, monkeypatch, tmp_path):
    monkeypatch.setattr(P, "assemble", lambda *a, **k: 1 / 0)
    j = fetch()
    assert j.state == "failed" and "could not be fetched" in j.error and nothing_kept(tmp_path)


# ------------------------------------------------------------------------------------------------------------------- proxy

def test_through_the_pcs_proxy(srv, monkeypatch):
    """The test server as the proxy: it gets the whole address, and the log-in Windows' setting holds."""
    got = []
    real = srv._do

    def do(h, body):
        got.append((h.path, h.headers.get("Proxy-Authorization")))
        h.path = "/" + h.path.split("/", 3)[3] if h.path.startswith("http://maps.example.org/") else h.path
        return real(h, body)
    srv._do = do
    monkeypatch.setattr(F, "policy", lambda: P.Policy("on", {k: v.replace(srv.url, "http://maps.example.org")
                                                             for k, v in srv.servers().items()}))
    monkeypatch.setattr(F.urllib.request, "getproxies", lambda: {"http": f"http://me:p%40ss@127.0.0.1:{srv.port}"})
    monkeypatch.setattr(F.urllib.request, "proxy_bypass", lambda host: False)
    j = fetch()
    assert j.state == "done", j.error
    assert all(p.startswith("http://maps.example.org/") and a == "Basic bWU6cEBzcw==" for p, a in got)
    monkeypatch.setattr(F.urllib.request, "getproxies", lambda: {"http": "socks://127.0.0.1:1"})
    assert "of a kind the app cannot use" in fetch(again=True).error


def test_a_proxy_that_wants_a_log_in(srv, monkeypatch):
    """https goes through the proxy's CONNECT: its 407 is said in words."""
    monkeypatch.setattr(F, "policy", lambda: P.Policy("on", {"map": "https://maps.example.org/api/"}))
    monkeypatch.setattr(F.urllib.request, "getproxies", lambda: {"https": f"http://127.0.0.1:{srv.port}"})
    monkeypatch.setattr(F.urllib.request, "proxy_bypass", lambda host: False)
    seen = []

    class No(SV.http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_CONNECT(self):
            seen.append(self.path)
            self.send_response(407)
            self.end_headers()
    srv.http.RequestHandlerClass = No
    j = fetch(("map",))
    assert seen == ["maps.example.org:443"] and "Windows log-in is not tried" in j.error


# ------------------------------------------------------------------------------------------------------------- the folder

def test_beside_the_project_and_along_with_it(srv, tmp_path):
    j = fetch()
    assert F._in_temp(j.folder) and json.loads(scene()[F.PROP])["folder"] == ""
    one = tmp_path / "one é" / "Yard.blend"
    one.parent.mkdir()
    bpy.ops.wm.save_as_mainfile(filepath=str(one))
    here = str(one.with_name("Yard_place"))
    assert F.folder(scene()) == here and P.look(here, SQ, P.KEYS) and not os.path.exists(j.folder), "moved out of temp"
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "backup.blend"), copy=True)
    assert not (tmp_path / "backup_place").exists(), "a copy saved aside takes nothing along"
    two = tmp_path / "two" / "Harbour.blend"
    two.parent.mkdir()
    bpy.ops.wm.save_as_mainfile(filepath=str(two))
    assert P.look(str(two.with_name("Harbour_place")), SQ, P.KEYS) and P.look(here, SQ), "the first keeps its own"
    bpy.ops.wm.save_mainfile()

    # opened on a machine without a network
    n = len(srv.seen)
    F._AT.clear()
    bpy.ops.wm.open_mainfile(filepath=str(two))
    assert F.folder(scene()) == str(two.with_name("Harbour_place")) and F.kept(scene()).make().counts and len(srv.seen) == n
    # the first save already found it again (the name in the file is the one before that save)
    # renamed outside the app: found under the name it had
    two.rename(two.with_name("Harbour 2.blend"))
    bpy.ops.wm.open_mainfile(filepath=str(two.with_name("Harbour 2.blend")))
    assert F.folder(scene()) == str(two.with_name("Harbour_place"))
    bpy.ops.wm.save_mainfile()
    # sent without it: named
    alone = tmp_path / "alone.blend"
    shutil.copy(two.with_name("Harbour 2.blend"), alone)
    bpy.ops.wm.open_mainfile(filepath=str(alone))
    assert F.folder(scene()) == "" and "_place" in F.missing_words(scene()) and "44 N 30 W" in F.missing_words(scene())
    assert F.credits(scene()) == ["© OpenStreetMap contributors (openstreetmap.org/copyright)"]
    with pytest.raises(F.Refused, match="not beside this project"):
        F.kept(scene())


def test_a_fetch_into_a_saved_project(srv, tmp_path):
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Yard.blend"))
    j = fetch()
    assert j.folder == str(tmp_path / "Yard_place") == F.folder(scene()) and not (tmp_path / "temp").exists()


def test_saved_under_another_name_while_it_is_fetched(srv, tmp_path):
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Yard.blend"))
    srv.play["heights"] = ["hang"]
    j = F.start(scene(), SQ)
    SV.until(lambda: srv.paths("heights"))
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "New.blend"))
    srv.open.set()
    assert j.wait(30) in ("done", "failed")
    if j.state == "failed":                               # the hanging answer ended empty
        j = fetch()
    assert F.folder(scene()) == str(tmp_path / "New_place") and P.look(str(tmp_path / "New_place"), SQ, P.KEYS)


def test_two_scenes_with_two_places(srv, tmp_path):
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Yard.blend"))
    a = scene()
    fetch(("map",))
    b = bpy.data.scenes.new("B")
    other = P.Square.of(SV.LAT, SV.LON, 300)
    F.start(b, other, ("map",)).wait()
    assert F.folder(a).endswith("Yard_place") and F.folder(b).endswith("Yard_place_2")
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "New.blend"))
    assert F.folder(a).endswith("New_place") and F.folder(b).endswith("New_place_2")
    assert P.look(F.folder(a), SQ) and P.look(F.folder(b), other)


def test_a_folder_that_cannot_be_written(srv, tmp_path, monkeypatch):
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Yard.blend"))
    (tmp_path / "Yard_place").write_text("a file is in the way")
    j = fetch()
    assert j.state == "done" and "temp folder" in j.note and F._in_temp(j.folder) and F.folder(scene()) == j.folder


def test_another_project_ends_the_fetch(srv, tmp_path):
    srv.play["map"] = ["hang"]
    j = F.start(scene(), SQ)
    SV.until(lambda: srv.seen)
    bpy.ops.wm.read_homefile(app_template="")
    assert j.state == "cancelled" and "Another project" in j.error and not scene().get(F.PROP)


def test_a_scene_deleted_meanwhile(srv):
    s = bpy.data.scenes.new("gone")
    j = F.start(s, SQ)
    bpy.data.scenes.remove(s)
    assert j.wait(30) == "done" and not scene().get(F.PROP)


def test_the_library_and_own_files(srv, tmp_path, monkeypatch):
    lib = tmp_path / "Places"
    lib.mkdir()
    monkeypatch.setattr(locations, "save_folder", lambda kind: str(lib) if kind == "places" else "")
    monkeypatch.setattr(locations, "paths", lambda kind: [str(lib)] if kind == "places" else [])
    fetch()
    saved = F.save_to_library(scene())
    assert os.path.dirname(saved) == str(lib) and P.look(saved, SQ, P.KEYS)
    shutil.rmtree(tmp_path / "temp")
    F._AT.clear(), F._PARTS.clear()
    n = len(srv.seen)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Yard.blend"))
    j = fetch()
    assert len(srv.seen) == n and j.folder == str(tmp_path / "Yard_place") and P.look(saved, SQ), "copied, not moved"

    osm = tmp_path / "mine.json"
    osm.write_bytes(SV.MAP)
    srv.use = "off"                                       # own files are never a question of the network
    k = F.from_files(scene(), P.Square.of(SV.LAT, SV.LON, 300), str(osm))
    assert k.wait(30) == "done" and k.kept.make().counts and len(srv.seen) == n and F.folder(scene()) == k.folder
    k = F.from_files(scene(), SQ, str(tmp_path / "nothing.osm"))
    assert k.wait(30) == "failed" and k.error and not k.ask_metres and not k.asked


def test_the_travel_check_names_it(srv, tmp_path):
    assert F.travel_item(scene()) is None
    fetch()
    for target in core_travel.TARGETS:
        rows = [r for r in travel_check.check(scene(), target).info if r.item.kind == "place"]
        assert len(rows) == 1 and "OpenStreetMap" in rows[0].why
    assert not [r for r in travel_check.check(scene(), "page").listed if r.item.kind == "place"]


def test_a_project_from_a_newer_app_is_left_alone(srv, monkeypatch):
    from fresing_render.blender import compat
    monkeypatch.setattr(compat, "blocked", lambda scene=None: "Made by a newer app")
    with pytest.raises(F.Refused, match="newer app"):
        F.start(scene(), SQ)
    assert not srv.seen


def test_junk_in_the_project(srv):
    for junk in ("{", "[]", "5", '{"lat": 1}', '{"lat": 900, "lon": 0, "width": 100, "depth": 100}', '"x"'):
        scene()[F.PROP] = junk
        assert F.said(scene()) == {} and F.folder(scene()) == "" and F.missing_words(scene()) == "" and F.kept(scene()) is None
    for name in ("../../x_place", "/etc", "..", "a\\b", 5, None):
        scene()[F.PROP] = json.dumps({**SQ.to_data(), "folder": name})
        assert F.folder(scene()) == "" and F.missing_words(scene())


# ------------------------------------------------------------------------------------ what the independent reader found

def test_a_place_that_shrinks_after_the_look_is_not_filled_up_without_a_yes(srv, monkeypatch):
    fetch()
    n, real = len(srv.seen), P.files
    srv.use = "ask"
    F._PARTS.clear()                                  # (this session's answers would fill it up without asking)

    def less(folder):
        d = real(folder)
        return dict(d, sources=d["sources"][1:])
    monkeypatch.setattr(P, "files", less)
    j = fetch()
    assert j.state == "failed" and "get it again" in j.error and len(srv.seen) == n


def test_a_damaged_place_is_fetched_again(srv, tmp_path):
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Yard.blend"))
    j = fetch()
    m = next(Path(j.folder).glob("map-*"))
    m.write_bytes(m.read_bytes()[:-1] + b"x")
    F._PARTS.clear()
    n = len(srv.seen)
    assert fetch().state == "done" and len(srv.seen) > n and P.load(j.folder).map.things
    m.write_bytes(m.read_bytes()[:-1] + b"x")
    with pytest.raises(F.Refused, match="damaged"):
        F.kept(scene())
    assert "is damaged" in F.missing_words(scene())
    srv.use = "ask"
    with pytest.raises(F.Refused, match="agreed"):
        F.start(scene(), SQ)
    srv.use = "on"
    assert fetch().state == "done" and F.missing_words(scene()) == ""


def test_another_square_leaves_the_saved_projects_place(srv, tmp_path):
    yard = tmp_path / "Yard.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(yard))
    fetch(("map",))
    bpy.ops.wm.save_mainfile()
    other = P.Square.of(SV.LAT, SV.LON, 300)
    fetch(("map",), other)
    assert F.folder(scene()) == str(tmp_path / "Yard_place_2")
    bpy.ops.wm.open_mainfile(filepath=str(yard))                    # closed without saving
    assert F.folder(scene()) == str(tmp_path / "Yard_place") and F.said(scene())["square"] == SQ
    fetch(("map",), other)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "aside.blend"), copy=True)
    assert P.look(str(tmp_path / "Yard_place"), SQ)
    bpy.ops.wm.save_mainfile()
    assert not (tmp_path / "Yard_place").exists() and F.folder(scene()) == str(tmp_path / "Yard_place_2")


def test_one_save_is_enough_to_find_two_places_again(srv, tmp_path):
    fetch(("map",))
    other = P.Square.of(SV.LAT, SV.LON, 300)
    F.start(bpy.data.scenes.new("B"), other, ("map",)).wait()
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Two.blend"))
    shutil.rmtree(tmp_path / "temp", ignore_errors=True)
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "Two.blend"))
    assert {F.missing_words(s) for s in bpy.data.scenes} == {""} and len({F.folder(s) for s in bpy.data.scenes}) == 2


def test_two_sources_on_one_company_server(srv, monkeypatch):
    srv.files = {p.replace("/cover/", "/heights/") if "/cover/" in p else p: d for p, d in srv.files.items()}
    one = {**srv.servers(), "cover": srv.url + "/heights/"}
    monkeypatch.setattr(F, "policy", lambda: P.Policy("on", one))
    assert fetch().state == "done"


def test_a_job_that_ended_as_another_project_was_opened(srv):
    j = F.start(scene(), SQ)
    j._thread.join(30)                                    # over, but not taken over yet
    bpy.ops.wm.read_homefile(app_template="")
    assert j.state == "cancelled" and not F.busy() and not scene().get(F.PROP)
    assert fetch().state == "done"


def test_the_map_again_leaves_the_rest(srv):
    fetch()
    n = len(srv.paths("heights"))
    j = fetch(("map",), again=True)
    assert len(srv.paths("map")) == 2 and len(srv.paths("heights")) == n and P.look(j.folder, SQ, P.KEYS)


def test_a_place_left_in_the_temp_folder_is_said(srv, tmp_path):
    fetch()
    (tmp_path / "Yard_place").write_text("in the way")
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Yard.blend"))
    assert "temp folder" in F.missing_words(scene())


def test_a_set_up_that_cannot_be_read_counts_as_off(monkeypatch):
    monkeypatch.setattr(locations, "setups", lambda: [])
    monkeypatch.setattr(locations, "state", lambda: {"setups": [{"id": "x", "label": "Acme"}]})
    assert F.policy().use == "off" and "Acme" in F._off(F.policy()) and "cannot be read" in F._off(F.policy())


@pytest.mark.parametrize("how", ["tls", "proxy"])
def test_a_server_that_goes_silent_while_connecting(srv, monkeypatch, how):
    """A log-on that never ends (TLS, the proxy's CONNECT): Cancel ends the thread, the next fetch does not wait for it."""
    quiet = socket.create_server(("127.0.0.1", 0))
    port = quiet.getsockname()[1]
    monkeypatch.setattr(F, "policy", lambda: P.Policy("on", {**srv.servers(), "map": f"https://127.0.0.1:{port}/api/"
                                                             if how == "tls" else "https://maps.example.org/api/"}))
    if how == "proxy":
        monkeypatch.setattr(F.urllib.request, "getproxies", lambda: {"https": f"http://127.0.0.1:{port}"})
        monkeypatch.setattr(F.urllib.request, "proxy_bypass", lambda host: False)
    j = F.start(scene(), SQ)
    peer = quiet.accept()[0]
    peer.recv(4096)
    assert F.cancel()
    j._thread.join(3)
    assert not j._thread.is_alive() and not F._BIG.locked()
    monkeypatch.setattr(F, "MAP_TOTAL_S", 0.4)            # and without Cancel it ends in time
    j = F.start(scene(), SQ)
    peer2 = quiet.accept()[0]
    assert j.wait(5) == "failed" and "takes too long" in j.error
    for s in (peer, peer2, quiet):
        s.close()


def test_a_wait_ends_without_the_sockets_help(srv, monkeypatch):
    """Windows may not wake a waiting read when another thread shuts the socket: the short steps end it."""
    monkeypatch.setattr(F, "_shut", lambda sock: None)
    srv.play["map"] = ["hang"]
    j = F.start(scene(), SQ)
    SV.until(lambda: srv.seen)
    F.cancel()
    j._thread.join(2)
    assert not j._thread.is_alive()


def test_old_temp_folders_go(srv, tmp_path):
    old, new, other = (tmp_path / "temp" / n for n in ("0123456789ab-01234567", "0123456789ab-89abcdef", "something else"))
    for f in (old, new, other):
        f.mkdir(parents=True)
    for f in (old, other):
        os.utime(f, (time.time() - 40 * 86400,) * 2)
    fetch(("map",))
    assert not old.exists() and new.exists() and other.exists()


# ------------------------------------------------------------------------------------------------ the Dutch shore (0863c)

SHORE = P.KEYS + P.COAST
NLG = ("nl_land", "nl_roofs")

def test_a_dutch_shore_comes_in_by_itself(srv):
    sq = srv.shore()
    want = P.wants(sq, F.policy())
    assert want == SHORE and [r["key"] for r in F.question(sq, want)["rows"]] == list(want)
    j = fetch(want, sq)
    assert j.state == "done" and not j.note, j.error
    asked = {p.split("?")[0].split("/")[1] for p in srv.paths("coast")}
    assert asked == set(P.COAST) and "bbox=" in "".join(srv.paths("coast_land"))
    low, high = j.kept.make("low"), j.kept.make("high")
    assert low.coast is not None and high.coast.level - low.coast.level > 1.0 and high.coast.sea.sum() > low.coast.sea.sum()
    assert low.coast.words().startswith("This ground: ") and low.coast.share(1) > 0.2 and low.coast.share(2, 3) > 0.2
    credits = j.kept.credits()
    assert any("AHN" in c for c in credits) and any("Rijkswaterstaat" in c for c in credits)
    assert not any("Copernicus WorldDEM" in c for c in credits)              # (those heights are not in this ground)
    n = len(srv.seen)
    again = P.load(j.kept.folder)                                            # from the folder, without a network
    assert np.array_equal(again.make("low").coast.z, low.coast.z) and len(srv.seen) == n


def test_no_shore_in_the_square_asks_the_dutch_servers_nothing(srv):
    sq = srv.shore()
    d = json.loads(srv.map)
    d["elements"] = [e for e in d["elements"] if e.get("tags", {}).get("natural") != "coastline"]
    srv.map = json.dumps(d).encode()
    j = fetch(SHORE, sq)
    assert j.state == "done" and not srv.paths("coast") and j.kept.coast is None and j.kept.heights is not None
    assert not any("AHN" in c for c in j.kept.credits())
    n = len(srv.seen)
    assert fetch(SHORE, sq).state == "done" and len(srv.seen) == n       # that it was looked at is kept


def test_a_dutch_server_that_is_down_does_not_stop_the_place(srv):
    sq = srv.shore()
    srv.play["coast_bed"] = [("code", 500)]
    j = fetch(SHORE, sq)
    assert j.state == "done" and "sea bed" in j.note and "without it" in j.note
    assert j.kept.coast is not None and j.kept.coast[1] is None and j.kept.make().coast.share(1) > 0.2
    j = fetch(SHORE, sq)                                                # the next time only that one is asked for
    assert j.state == "done" and not j.note and j.kept.coast[1] is not None


def test_only_near_the_shore_and_never_past_the_organisations_own_servers():
    near, inland = P.Square.of(52.10, 4.26, 800), P.Square.of(52.09, 5.12, 800)
    assert P.wants(near) == SHORE + NLG and P.wants(inland) == P.KEYS + NLG and P.wants(SQ) == P.KEYS
    own = {k: "https://maps.example/" for k in P.KEYS}
    assert P.wants(near, P.Policy("on", own)) == P.KEYS
    assert P.wants(near, P.Policy("on", {**own, **{k: "https://maps.example/" for k in P.COAST}})) == SHORE
    assert P.allowed(P.coast_plan(near).land_addresses()[0], "coast_land") and P.allowed(
        P.place_nl.BED_SOURCE.address, "coast_bed")


# ------------------------------------------------------------------------------------------------ the Dutch railways (0906c)

RAILS = P.KEYS + (P.RAIL_NL,)


def test_the_dutch_railways_come_in_when_they_are_wanted(srv, monkeypatch):
    sq = srv.railway()
    assert P.wants(sq, F.policy()) == P.KEYS                                 # not without the tick
    want = P.wants(sq, F.policy(), rails=True)
    assert want == RAILS
    real, now, most = F._once, [], []

    def once(*args):
        now.append(1)
        most.append(len(now))
        try:
            return real(*args)
        finally:
            now.pop()
    monkeypatch.setattr(F, "_once", once)
    row = F.question(sq, want)["rows"][-1]
    assert row["key"] == "rail_nl" and "corners of the square" in row["sends"]
    j = fetch(want, sq)
    assert j.state == "done" and not j.note, j.error
    asked = srv.paths("rail_nl")
    assert {p.split("?")[0].split("/", 2)[2] for p in asked} == {a.path + "/query" for a in SV.PR.LAYERS}
    more = [p for p in asked if "resultOffset=" in p]                        # a long list comes in several answers
    assert more and len(srv.rail["height"]["features"]) > 80
    assert max(most) == 1 and len(most) == len(srv.seen)                     # one question at a time (counted at the app's side)
    box = SV.PR.box_of(sq.lat, sq.lon, sq.width, sq.depth)                   # what goes out: the square, nothing else
    for p in asked:
        d = dict(SV.urllib.parse.parse_qsl(p.partition("?")[2]))
        assert d["geometry"] == ",".join(f"{v:.0f}" for v in box) and d["where"] == "1=1"
    pl = j.kept.make(rails=True)
    assert len(pl.rails.given) == 7 and any("where ProRail has them" in n for n in pl.notes) and "ProRail, CC BY 4.0" in pl.credit
    assert any(c.startswith("Railways: ProRail, CC BY 4.0") for c in j.kept.credits())
    assert "ProRail" in Path(j.kept.folder, P.CREDITS_TXT).read_text(encoding="utf-8-sig")
    assert j.kept.make().rails is None                                       # (without the tick: the gravel bed only)
    assert not any("ProRail" in c for c in j.kept.credits(rails=False)) and len(j.kept.credits(rails=False)) == 3
    n = len(srv.seen)
    again = P.load(j.kept.folder)                                            # from the folder, without a network
    assert len(again.prorail.tracks) == len(j.kept.prorail.tracks) and len(srv.seen) == n
    assert P.look(j.kept.folder, sq, RAILS) and fetch(want, sq).state == "done" and len(srv.seen) == n


def test_a_square_without_a_railway_asks_prorail_nothing(srv):
    sq = srv.railway()
    d = json.loads(srv.map)
    d["elements"] = [e for e in d["elements"] if e.get("tags", {}).get("railway") != "rail"]
    srv.map = json.dumps(d).encode()
    j = fetch(RAILS, sq)
    assert j.state == "done" and not j.note and not srv.paths("rail_nl") and j.kept.prorail is None
    assert not any("ProRail" in c for c in j.kept.credits())
    n = len(srv.seen)
    assert fetch(RAILS, sq).state == "done" and len(srv.seen) == n


@pytest.mark.parametrize("bad", [("code", 500), "html", ("raw", b'{"error":{"code":400,"message":"Invalid query"}}'), ("raw", b"[1,2"),
                                 ("raw", b'{"features":[{"attributes":{"OTHER":1}}]}'), "drop", "cut"])
def test_prorail_down_or_changed_leaves_the_maps_railway(srv, bad):
    sq = srv.railway()
    srv.play["rail_nl"] = [bad]
    j = fetch(RAILS, sq)
    assert j.state == "done" and "railways" in j.note and "The railway is the map's" in j.note, (j.error, j.note)
    pl = j.kept.make(rails=True)
    assert j.kept.prorail is None and pl.rails.worked.tracks and not pl.rails.given and "ProRail" not in pl.credit
    j = fetch(RAILS, sq)                                                     # the next time only that one is asked for
    assert j.state == "done" and not j.note and j.kept.prorail.tracks


def test_a_list_that_does_not_come_is_said_and_the_tracks_are_there(srv, monkeypatch):
    sq = srv.railway()
    real = SV.Server.rows

    def rows(self, path, ask):
        return b"<html>" if "Energie" in path else real(self, path, ask)
    monkeypatch.setattr(SV.Server, "rows", rows)
    j = fetch(RAILS, sq)
    assert j.state == "done" and len(j.kept.prorail.tracks) == 14
    said = next(n for n in j.kept.notes if n.startswith("ProRail gave no list of"))
    assert "posts" in said and "platforms" in said                           # (two in a row: the rest is not asked for)
    assert len([p for p in srv.paths("rail_nl") if "Energie" in p]) == 2


def test_cancel_while_prorail_answers(srv):
    sq = srv.railway()
    srv.play["rail_nl"] = ["hang"]
    j = F.start(scene(), sq, RAILS)
    SV.until(lambda: srv.paths("rail_nl"))
    assert F.cancel() and j.wait(5) == "cancelled" and not os.path.exists(j.folder)


def test_a_busy_prorail_server_is_asked_again(srv):
    sq = srv.railway()
    srv.play["rail_nl"] = [("busy", 1)]
    j = fetch(RAILS, sq)
    assert j.state == "done" and not j.note and j.kept.prorail.tracks


def test_prorail_is_asked_in_the_netherlands_only_and_never_past_the_organisations_own_servers():
    utrecht, atlantic, cologne = P.Square.of(52.09, 5.12, 800), SQ, P.Square.of(50.94, 6.96, 800)
    assert P.wants(utrecht, rails=True) == P.KEYS + NLG + (P.RAIL_NL,) and P.wants(utrecht) == P.KEYS + NLG
    assert P.wants(atlantic, rails=True) == P.wants(cologne, rails=True) == P.KEYS
    own = {k: "https://maps.example/" for k in P.KEYS}
    assert P.wants(utrecht, P.Policy("on", own), rails=True) == P.KEYS
    assert P.wants(utrecht, P.Policy("on", {**own, "rail_nl": "https://maps.example/r/"}), rails=True) == RAILS
    url = P.BY_KEY["rail_nl"].base + SV.PR.question("line", SV.PR.box_of(52.09, 5.12, 800, 800))
    assert P.allowed(url, "rail_nl") and P.in_table(url) == "rail_nl"


def test_the_railways_beside_the_far_land_the_photo_and_the_fine_ground():
    """What tasks 0863d, 0863f and 0906c each ask for is asked for together, once, in the order it is fetched in."""
    utrecht = P.Square.of(52.09, 5.12, 800)
    every = P.wants(utrecht, rails=True, far=True, photo=True, air=True)
    assert every == P.KEYS + P.NL + (P.RAIL_NL,) + P.FAR == tuple(k for k in P.EVERY if k in every)
    assert "rail_nl" not in P.wants(utrecht, far=True, photo=True, air=True)
    assert [r["key"] for r in F.question(utrecht, P.wants(utrecht, rails=True))["rows"]] == list(P.wants(utrecht, rails=True))
    assert P.expect(utrecht, P.wants(utrecht, rails=True)).mb > P.expect(utrecht, P.wants(utrecht)).mb


def test_a_square_across_the_border_has_prorails_tracks_and_not_the_fine_ground():
    x, y = P.place_nl._border()[1][100]
    sq = P.Square.of(*[float(v) for v in P.place_nl.from_rd(x, y)], 800.0)
    want = P.wants(sq, rails=True, air=True)
    assert "rail_nl" in want and not set(P.NL) & set(want) and P.expect(sq, want).mb > 0


def test_the_railway_on_the_netherlands_own_fine_ground(srv):
    """Tasks 0863f and 0906c in one place: the ground stands true to the dyke, the tracks lie where ProRail has them, and the
    streets still meet them."""
    sq = srv.railway()
    k = fetch(RAILS, sq).kept
    plain = k.make(rails=True)
    k.fine, k.surface = True, False
    fine = k.make(rails=True)
    assert len(fine.rails.given) == len(plain.rails.given) == 7 and fine.counts["roads"] == plain.counts["roads"]
    assert "ProRail, CC BY 4.0" in fine.credit and fine.counts["buildings"] == plain.counts["buildings"]


def test_prorail_down_the_second_time_leaves_what_was_there(srv):
    sq = srv.railway()
    assert fetch(RAILS, sq).state == "done"
    srv.play["rail_nl"] = [("code", 500)]
    j = fetch(RAILS, sq, again=("rail_nl",))
    assert j.state == "done" and "What was there of it stays" in j.note and j.kept.prorail.tracks, (j.error, j.note)


# ---------------------------------------------------------------------------------------- the Netherlands in detail (0863f)

def test_the_fine_ground_and_the_photo_come_in(srv):
    sq = srv.polder()
    want = P.wants(sq, F.policy(), air=True)
    assert want == P.KEYS + P.NL and "nl_photo" not in P.wants(sq, F.policy())
    j = fetch(want, sq)
    assert j.state == "done" and not j.note, j.error or j.note
    assert j.kept.fine and j.kept.photo is not None and not any("WorldDEM" in c for c in j.kept.credits())
    assert float(j.kept.heights.max()) < 8.0                                  # (the 30 m heights say 40 m here)
    assert srv.most == 1 and len(srv.paths("nl_photo")) == len(j.kept.photo.pieces)
    n = len(srv.seen)
    again = P.load(j.kept.folder)
    assert np.array_equal(again.heights, j.kept.heights) and fetch(want, sq).state == "done" and len(srv.seen) == n


def test_the_photo_ticked_later_asks_for_the_photo_alone(srv):
    sq = srv.polder()
    assert fetch(P.wants(sq, F.policy()), sq).state == "done" and not srv.paths("nl_photo")
    n = len(srv.seen)
    j = fetch(P.wants(sq, F.policy(), air=True), sq)
    assert j.state == "done" and j.kept.photo is not None
    assert len(srv.seen) - n == len(srv.paths("nl_photo"))


def test_a_new_row_wants_a_new_yes(srv):
    """A user who agreed before these rows were there is asked again – and not for the photo until it is ticked."""
    sq = srv.polder()
    srv.use = "ask"
    F.agree(P.KEYS + P.COAST)
    want = P.wants(sq, F.policy())
    assert F.question(sq, want)["ask"] and not F.question(sq, P.KEYS)["ask"]
    with pytest.raises(F.Refused, match="Nothing is sent"):
        F.start(scene(), sq, want)
    assert not srv.seen
    F.agree(want)
    assert not F.question(sq, want)["ask"] and F.question(sq, P.wants(sq, F.policy(), air=True))["ask"]


XML = b"<?xml version='1.0'?><ServiceExceptionReport><ServiceException>Layer not defined</ServiceException></ServiceExceptionReport>"


@pytest.mark.parametrize("key", ["nl_land", "nl_roofs", "nl_photo"])
@pytest.mark.parametrize("how", [("code", 500), ("code", 404), "html", "half", ("raw", b""), ("raw", XML), "drop", ("big", 10 ** 12)],
                         ids=str)
def test_an_answer_that_cannot_be_used_leaves_the_place_as_it_was_before(srv, key, how):
    sq = srv.polder()
    srv.play[key] = [how]
    j = fetch(P.wants(sq, F.policy(), air=True), sq)
    assert j.state == "done", j.error
    said = {"nl_land": "30 m heights", "nl_roofs": "roofs are a guess", "nl_photo": "without the photo"}[key]
    assert said in j.note and "Get what is missing" in j.note and j.kept.missing([key]) == (key,)    # (that button is there then)
    assert not P.look(j.kept.folder, sq, (key,)) and "127.0.0.1" not in json.dumps(P.read(j.kept.folder)["sources"])
    if key == "nl_land":
        assert not j.kept.fine and float(j.kept.heights.min()) == 40.0
        assert any("WorldDEM" in c for c in j.kept.credits()) and not any("AHN" in c for c in j.kept.credits())
    else:
        assert j.kept.fine and (j.kept.photo is None) == (key == "nl_photo") and (j.kept.roofs is None) == (key == "nl_roofs")
    assert j.kept.make().counts["buildings"] > 3
    j = fetch(P.wants(sq, F.policy(), air=True), sq)                       # the next time only that one is asked for
    assert j.state == "done" and not j.note and not j.kept.missing([key])


@pytest.mark.parametrize("key", ["nl_land", "nl_roofs", "nl_photo"])
def test_cancel_while_the_dutch_servers_answer(srv, key):
    sq = srv.polder()
    srv.play[key] = ["hang"]
    j = F.start(scene(), sq, P.wants(sq, F.policy(), air=True))
    SV.until(lambda: srv.paths(key))
    assert F.cancel()
    j._thread.join(3)
    assert not j._thread.is_alive() and j.state == "cancelled" and not F.folder(scene())


def test_the_shores_heights_are_not_fetched_twice(srv):
    sq = srv.shore()
    srv.dutch = "dyke village"
    j = fetch(SHORE + NLG, sq)
    assert j.state == "done" and j.kept.coast is not None and srv.paths("coast_land") and not srv.paths("nl_land")
    assert sum("AHN" in c for c in j.kept.credits()) == 1


def test_half_in_belgium_asks_nothing_more(srv):
    srv.dutch = "dyke village"
    a = P.place_nl._border()[1]
    for x, y in (a[100], a[len(a) // 2], a[-3]):                              # (on the border with Belgium, Germany, at Baarle)
        at = [float(v) for v in P.place_nl.from_rd(x, y)]
        sq = P.Square.of(*at, 800.0)
        assert not set(P.NL) & set(P.wants(sq, F.policy(), air=True)), at
        assert not set(P.NL) & {r["key"] for r in F.question(sq, P.wants(sq, F.policy(), air=True))["rows"]}


def test_the_true_roofs_come_page_after_page(srv, monkeypatch):
    monkeypatch.setattr(F.place_nl_houses, "PAGE", 3)
    sq = srv.polder()
    j = fetch(P.wants(sq, F.policy()), sq)
    assert j.state == "done" and not j.note, j.error or j.note
    asked = srv.paths("nl_roofs")
    assert len(asked) >= 3 and all("bbox=" in a and "limit=3" in a for a in asked) and "offset=6" in asked[2]
    pl = j.kept.make()
    assert pl.counts["roofs"] == pl.counts["buildings"] > 5 and any("roofs from data" in n for n in pl.notes)
    assert any("3DBAG" in c for c in j.kept.credits())
    assert P.load(j.kept.folder).make().counts == pl.counts


def test_a_list_of_roofs_without_an_end_is_left(srv, monkeypatch):
    """The same page for ever; pages that never end; a list that stops half way: never a hang, never half the roofs."""
    sq = srv.polder()
    page = json.loads(SV.polder_answer("nl_roofs", "dyke village", "/x?bbox=0,0,999999,999999&limit=5"))
    page["numberMatched"] = 500
    srv.play["nl_roofs"] = [("raw", json.dumps(page).encode())] * 50
    j = fetch(P.wants(sq, F.policy()), sq)
    assert j.state == "done" and "stopped before it was done" in j.note and "The roofs are a guess" in j.note
    assert len(srv.paths("nl_roofs")) == 2 and not any("3DBAG" in c for c in j.kept.credits())


def test_interactive_map(srv, monkeypatch, tmp_path):
    from fresing_render.core.web3d import png
    real = srv.servers
    srv.servers = lambda: {**real(), **{k: f"{srv.url}/{k}/" for k in P.VIEW}}
    F.agree()
    pol, keys, off, ask = F.map_access()
    assert ask and not off
    with pytest.raises(F.Refused):
        F.MapReader(scene(), pol, keys)
    assert not srv.seen
    F.agree(keys)
    reader = F.MapReader(scene(), pol, keys)
    tile = png(np.zeros((256, 256, 3), np.uint8))

    def reply(h, body):
        if h.path.startswith("/search/"):
            answer = dict(properties=dict(name="Harbour", country="Norway", osm_value="town"),
                          geometry=dict(coordinates=[8, 58]))
            srv.send(h, 200, json.dumps(dict(features=[answer] * 10)).encode())
        elif "If-None-Match" in h.headers:
            srv.send(h, 304, headers={"Cache-Control": "max-age=120"})
        elif h.path.endswith("/0.png"):
            srv.send(h, 200, b"damaged")
        else:
            srv.send(h, 200, tile, {"Cache-Control": "max-age=0", "ETag": "test"})

    srv._do = reply

    def request(key):
        assert reader.start(key)
        reader.thread.join(3)
        return reader.poll()[1]
    result = request("Båten & pier")
    assert len(result) == 8 and result[0] == ("Harbour · Norway · town", 58, 8)
    assert "B%C3%A5ten+%26+pier" in srv.seen[0][1]
    assert request((3, 1, 0)) is None
    for _ in range(3):
        assert request((3, 1, 2)).shape == (256, 256, 4)
    assert len(srv.seen) == 4 and srv.seen[-1][2]["If-None-Match"] == "test"
    assert all("FresingRender/" in h["User-Agent"] and "Referer" not in h for _, _, h, _ in srv.seen)
    monkeypatch.setattr(F, "MAP_LIMIT", len(tile) + 150)
    assert request((3, 1, 3)) is not None
    assert len(list(Path(reader.folder).glob("*.tile"))) == 1
    srv.use = "off"
    assert F.map_access()[2]
    with pytest.raises(F.Refused):
        F.MapReader(scene(), pol, keys)
    srv.servers = real
    srv.use = "on"
    assert F.map_access()[2]
