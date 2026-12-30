"""Task 0878b: the render server in the app – Settings > Render server, "Render on" in 7 Render queue, refusals with their way
out – against a real receiver on this machine (tests/render_farm.py; its Blender is a stand-in)."""

import json
import os
import time

import pytest

bpy = pytest.importorskip("bpy")
import render_farm as RF  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import ops_server, queue, server_link, ui_server  # noqa: E402
from fresing_render.core import server_words as SW  # noqa: E402
from fresing_render.server import parts as P  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(autouse=True)
def clean(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESING_SERVER_FILE", str(tmp_path / "settings" / "fresing_server.json"))
    monkeypatch.setenv("FRESING_SENDER_LOOK", "0.05")
    monkeypatch.setattr(server_link, "_online", lambda: True)
    for d, new in ((ops_server._TYPED, {"address": None, "key": ""}),
                   (ops_server._TEST, {"busy": False, "ok": None, "lines": []}),
                   (ops_server._SIZE, {"key": None, "at": 0.0, "busy": False, "bytes": None}),
                   (ops_server._CARDS, {"dir": "", "at": 0.0, "busy": False, "seen": {}})):
        d.update(new)
    ops_server._DONE.clear()
    yield


@pytest.fixture
def farm(tmp_path):
    f = RF.Farm(tmp_path, apps=None)
    yield f
    f.off()


@pytest.fixture
def scene(tmp_path):
    """A small project with a film in the PC's queue."""
    queue.use_store(str(tmp_path / "pc" / "queue.json"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path / "out")
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Alpha.blend"))
    queue.on_load(sc)
    a = sc.fresing.animations.add()
    a.name = "A"
    a.fin_logo = "BR"  # the external logo in the size and slow-server checks must actually be used
    yield bpy.context.scene
    queue.cancel_delay()
    queue.use_store("", pc=None)


class Layout:
    """Takes down what a panel draws: texts, properties, buttons."""

    def __init__(self, rows=None):
        self.__dict__["rows"] = [] if rows is None else rows

    def __setattr__(self, name, value):
        pass

    def _sub(self, *_a, **_k):
        return Layout(self.rows)
    row = column = box = split = _sub

    def label(self, text="", **_k):
        self.rows.append(text)

    def prop(self, data, name, **_k):
        self.rows.append("prop:" + name)

    def progress(self, factor=0.0, text="", **_k):
        self.rows.append(text)

    def separator(self, **_k):
        pass

    def operator(self, idname, **_k):
        self.rows.append("op:" + idname)
        return type("Op", (), {})()


def drawn(fn, *args):
    out = Layout()
    fn(out, bpy.context, *args)
    return " ".join(out.rows)


def answers(until):
    RF.until(lambda: (ops_server._take(), until())[1], 40)


def v():
    return ops_server.fields()


def set_up(farm, key=None):
    v().address, v().key = f"127.0.0.1:{farm.port}", key or farm.keys["anna"]
    assert bpy.ops.fresing.server_test() == {"FINISHED"}
    answers(lambda: not ops_server._TEST["busy"])


def test_nothing_is_drawn_without_a_server(scene):
    queue.add_job(scene, "ANIMATION", animation="A", quality="draft")
    job = scene.fresing.queue[0]
    job.status, job.message = "FAILED", "The server refused: no"
    assert drawn(ui_server.draw_render_on, scene, False) == "" == drawn(ui_server.draw_job, scene, job)
    assert not ui_server.ready_words(scene, False) and not ui_server.going_words(scene)
    assert not os.path.exists(server_link.state_path())
    from fresing_render.blender import render_pace
    assert SW.NO_SLEEP not in drawn(render_pace.draw_settings)


def test_set_up_test_and_remove(scene, farm):
    v().address = " 127.0.0.1:%d " % farm.port
    assert not server_link.is_set_up()                         # typed is not saved
    assert bpy.ops.fresing.server_test() == {"CANCELLED"}
    assert "Paste your key first" in ops_server.test_result()[1][0]
    set_up(farm)
    ok, lines = ops_server.test_result()
    assert ok is False and lines[0].startswith("It answers: 2 graphics cards, ") and "only: 1.0" in lines[1]
    assert server_link.state()["address"] == f"127.0.0.1:{farm.port}" and not server_link.is_on()
    assert "prop:render_on" in drawn(ui_server.draw_render_on, scene, False)
    from fresing_render.blender import render_pace
    assert SW.NO_SLEEP in drawn(render_pace.draw_settings)
    assert bpy.ops.fresing.server_remove() == {"FINISHED"}
    assert not os.path.exists(server_link.state_path()) and drawn(ui_server.draw_render_on, scene, False) == ""


def test_the_key_is_never_given_back(scene, farm, tmp_path):
    key = farm.keys["anna"]
    v().key = key
    assert v().key == ops_server.DOTS                          # typed, not saved: dots, also for a copy or a tooltip
    v().key = ops_server.DOTS                                  # the field left as it was
    v().address = f"127.0.0.1:{farm.port}"
    bpy.ops.fresing.server_test()
    answers(lambda: not ops_server._TEST["busy"])
    assert server_link.state()["key"] == key and v().key == ""
    assert key not in drawn(ui_server.draw_settings, None) + repr(ops_server._TYPED) + repr(ops_server._TEST)
    path = tmp_path / "saved.blend"
    v().key = key
    bpy.ops.wm.save_as_mainfile(filepath=str(path), copy=True, compress=False)
    assert key.encode() not in path.read_bytes()


def test_a_wrong_key_and_an_address_that_is_none_in_words(scene, farm):
    set_up(farm, key="wrong")
    assert ops_server.test_result() == (False, ["The server refused: it does not know this PC's key"])
    v().address = "not an address"
    assert bpy.ops.fresing.server_test() == {"CANCELLED"}
    assert "The server's address is not one" in ops_server.test_result()[1][0]
    v().address = "8.8.8.8"                                    # a public one: refused before anything is sent
    bpy.ops.fresing.server_test()
    answers(lambda: not ops_server._TEST["busy"])
    assert "public" in ops_server.test_result()[1][0]


def test_a_server_that_is_off(scene, farm):
    farm.off()
    t0 = time.time()
    v().address, v().key = f"127.0.0.1:{farm.port}", farm.keys["anna"]
    bpy.ops.fresing.server_test()
    assert time.time() - t0 < 1.0 and ops_server.test_result() == (None, ["Asking the server…"])     # the window goes on
    answers(lambda: not ops_server._TEST["busy"])
    assert ops_server.test_result()[1] == ["The server does not answer: is it on, and is this PC in the same network?"]


def test_what_goes_there_and_the_tick(scene, farm, tmp_path):
    set_up(farm)
    v().render_on = "SERVER"
    assert server_link.is_on() and server_link.queue_keys().get("server_forget") is None
    v().forget = True
    assert server_link.queue_keys()["server_forget"] is True and v().forget
    extra = tmp_path / "photo.bin"
    extra.write_bytes(b"x" * 7_000_000)
    scene.fresing.brand_logo = str(extra)
    queue.add_job(scene, "ANIMATION", animation="A", quality="draft")
    assert "The project and its files go to the server" in drawn(ui_server.draw_render_on, scene, False)
    queue.snapshot(scene)
    drawn(ui_server.draw_render_on, scene, False)
    answers(lambda: not ops_server._SIZE["busy"])
    n = ops_server.goes_bytes(scene)
    blend = queue.store_job(scene.fresing.queue[0].job_id)["blend"]
    assert n == os.path.getsize(blend) + 7_000_000             # the copy and the file outside it
    text = drawn(ui_server.draw_render_on, scene, False)
    assert f"Up to {n / 1e6:.0f} MB go to the server" in text.replace("  ", " ") and "prop:forget" in text
    assert ui_server.ready_words(scene, False).startswith("Ready at")


def run_farm_version(farm, monkeypatch):
    """The stand-in says it is this app and this Blender."""
    monkeypatch.setattr(server_link, "queue_keys", lambda ending=False, old=server_link.queue_keys: (
        {**k, "app": "1.0", "blender": "5"} if (k := old(ending)) else k))


def follow(scene, until, most=60):
    def look():
        ops_server._take()
        queue.refresh(scene)
        return until()
    return RF.until(look, most)


def test_a_film_goes_there_is_stopped_and_goes_on(scene, farm, tmp_path, monkeypatch):
    run_farm_version(farm, monkeypatch)
    tell = tmp_path / "tell.json"
    tell.write_text(json.dumps({"slow": 0.3}))
    scene.fresing.brand_logo = str(tell)
    set_up(farm)
    v().render_on = "SERVER"
    jid = queue.add_job(scene, "ANIMATION", animation="A", quality="draft").job_id
    queue.start(bpy.context)
    job = lambda: scene.fresing.queue[0]                       # noqa: E731
    follow(scene, lambda: job().status == "RUNNING" and "Frame" in job().message)
    assert ops_server.server_runs(scene) and "The server goes on" in ui_server.going_words(scene)
    assert "Frames per card: not known yet" in drawn(ui_server.draw_job, scene, job())      # (the stand-in logs none)
    from fresing_render.blender.ops_motion import FRESING_OT_queue_stop as Stop
    from types import SimpleNamespace as NS
    assert "graphics cards are making now are lost" in Stop.description(bpy.context, NS(now=True))
    assert "finishes the frame" in Stop.description(bpy.context, NS(now=False))
    assert bpy.ops.fresing.server_remove() == {"CANCELLED"} and server_link.is_set_up()
    bpy.ops.fresing.queue_stop(now=True)
    assert "The server stops this job now" in scene.fresing.last_message
    follow(scene, lambda: not queue.is_running(scene))
    assert job().status == "STOPPED"
    bpy.ops.fresing.queue_again(job_id=jid)
    follow(scene, lambda: job().status == "DONE")
    assert RF.frames(tmp_path, jid) == list(range(1, RF.N + 1))


def test_a_refusal_has_its_way_out(scene, farm, monkeypatch):
    set_up(farm)                                               # this app's version is not the stand-in's: refused
    v().render_on = "SERVER"
    queue.add_job(scene, "ANIMATION", animation="A", quality="draft")
    queue.start(bpy.context)
    job = lambda: scene.fresing.queue[0]                       # noqa: E731
    follow(scene, lambda: job().status == "FAILED" and not queue.is_running(scene))
    assert "The server refused" in job().message and "op:fresing.server_here" in drawn(ui_server.draw_job, scene, job())
    went = []
    monkeypatch.setattr(queue, "_spawn", lambda qdir, exe=None: went.append(qdir) or type("P", (), {"pid": 0})())
    assert bpy.ops.fresing.server_here(job_id=job().job_id) == {"FINISHED"}
    assert went and not server_link.goes_there(went[0]) and server_link.is_on()              # only this one stays here


def test_a_job_made_before_the_server_was_set_up(scene, farm, tmp_path):
    queue.add_job(scene, "ANIMATION", animation="A", quality="draft")
    queue.snapshot(scene)
    bpy.ops.wm.save_mainfile()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Beta.blend"))
    sc = bpy.context.scene
    queue.on_load(sc)
    set_up(farm)
    job = sc.fresing.queue[0]
    assert "op:fresing.server_open_project" not in drawn(ui_server.draw_job, sc, job)        # this PC renders it
    v().render_on = "SERVER"
    text = drawn(ui_server.draw_job, sc, job)
    assert "op:fresing.server_open_project" in text and "Made before the render server" in text
    assert os.path.basename(ops_server.project_file(job)) == "Alpha.blend"
    blend = queue.store_job(job.job_id)["blend"]
    open(blend + P.OUTSIDE, "w").close()
    assert not ops_server.old_copy(sc, job)
