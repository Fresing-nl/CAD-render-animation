"""Task 0781, the independent tester's file: what broke the AI link and the AI level (written by someone who did not write
the code). Each test but the two under "held" failed on the first version; what was changed is in the task's report."""
from __future__ import annotations

import json
import os
import shutil
import sys
import threading
import time

import pytest

bpy = pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_helper_link import App, Raw, info, text  # noqa: E402
from test_helper_link_bpy import addon, ask, crane, link, made  # noqa: E402,F401  (fixtures)
from fresing_render.blender import ai_level, copy, helper, ops_panels, workspaces  # noqa: E402
from fresing_render.blender import review_proposals as P  # noqa: E402
from fresing_render.core import helper_link as L  # noqa: E402
from fresing_render.core import helper_tools as H  # noqa: E402

BAD = "Cover \ud800"                        # half a character: JSON carries it, no file can hold it


@pytest.fixture
def core_door(tmp_path):
    d = L.Door(str(tmp_path / "link"), App(), "9").start()
    yield d
    d.stop()


@pytest.fixture
def running(core_door):
    stop = threading.Event()

    def run():
        while not stop.is_set():
            core_door.poll()
            time.sleep(0.01)
    t = threading.Thread(target=run)
    t.start()
    yield core_door
    stop.set()
    t.join()


# ------------------------------------------------------------------------------------------ one bad text ends the cards

def test_half_a_character_does_not_end_every_later_change(link, crane):  # noqa: F811
    r = Raw(link)
    ask(r, "add_label", part="COVER", text=BAD)
    assert "waiting" in ask(r, "hide_parts", parts=["COVER"]) and len(P.S["held"]) == 0


def test_half_a_character_does_not_break_the_users_accept(link, crane, monkeypatch):  # noqa: F811
    """A good card waits, the bad text comes, the user presses Accept: the part is hidden, then it raises – without an undo
    step."""
    r, r2, steps = Raw(link), Raw(link), []
    monkeypatch.setattr(ops_panels, "undo_step", steps.append)
    card = ask(r, "hide_parts", parts=["COVER"])["waiting"]
    ask(r2, "add_label", part="COVER", text=BAD)
    try:
        P.accept(crane, card)
    except Exception:  # noqa: BLE001 - looked at below
        pass
    hidden = all(o.hide_render for o in helper.objects(crane, "COVER"))
    assert hidden == bool(steps), f"hidden {hidden}, undo steps {steps}"


def test_half_a_character_and_the_ai_app_leaves(link, crane):  # noqa: F811
    """Every card of the connection goes and its session too."""
    r, r2 = Raw(link), Raw(link)
    ask(r, "hide_parts", parts=["COVER"])
    ask(r, "hide_parts", parts=["BASE"])
    ask(r2, "add_label", part="COVER", text=BAD)
    r.s.close()
    for _ in range(3):
        try:
            link.poll()
        except Exception:  # noqa: BLE001 - the app's timer catches it too
            pass
    assert not P.waiting() and len(link.app.sessions) == 1


# ------------------------------------------------------------------------------------------ the mark that gets lost

def test_mark_comes_along_from_a_scene_made_after_it_was_set(crane, made, tmp_path):  # noqa: F811
    ai_level.write(H.NO_AI, True, "")
    two = bpy.data.scenes.new("Two")
    for o in crane.collection.all_objects:
        two.collection.objects.link(o)
    theirs = str(tmp_path / "theirs.blend")
    bpy.ops.wm.save_as_mainfile(filepath=theirs)
    bpy.ops.wm.open_mainfile(filepath=made)
    ai_level.write(H.PICTURES, False, "")
    copy.bring(bpy.context.scene, theirs, scene_name="Two")
    assert ai_level.of_project() == H.NO_AI


def test_mark_comes_along_with_a_workshop(made, tmp_path):  # noqa: F811
    from test_from_project import _save, _shop
    from fresing_render.blender import maker_workshop as MW
    bpy.ops.wm.read_homefile(use_empty=True)
    MW.forget()
    _shop(bpy.context.scene, "Customer hall")
    ai_level.write(H.NO_AI, True, "")
    theirs = _save(tmp_path / "theirs.blend")
    bpy.ops.wm.open_mainfile(filepath=made)
    MW.forget()
    ai_level.write(H.PICTURES, False, "")
    assert bpy.ops.fresing.add_from_project(path=theirs, picks="Scene\tworkshop") == {"FINISHED"}
    assert ai_level.of_project() == H.NO_AI


# ------------------------------------------------------------------------------------------ what gets out

def test_the_inside_of_a_fault_does_not_get_out(link, crane, monkeypatch):  # noqa: F811
    def broken(self):
        raise RuntimeError("C:/Users/somebody/Customer/secret.blend")
    monkeypatch.setattr(helper.Project, "parts", broken)
    assert "secret" not in json.dumps(ask(Raw(link), "find_parts", words="boom"))


def test_a_new_connection_after_another_project_was_opened_is_told(link, crane, made):  # noqa: F811
    """What an AI app knows is about the project before – also when its connection was made again meanwhile."""
    r = Raw(link, name="claude-desktop")
    ask(r, "find_parts", words="boom")
    r.s.close()
    link.poll()
    bpy.ops.wm.open_mainfile(filepath=made)
    assert "waiting" not in ask(Raw(link, name="claude-desktop"), "hide_parts", parts=["COVER"])


def test_a_card_cannot_write_lines_of_its_own(link, crane):  # noqa: F811
    r = Raw(link)
    assert "control character" in text(ask(r, "add_label", part="COVER", text="safe\u202e"))["refused"] and not P.waiting()
    ask(r, "add_label", part="COVER", text="x\nChecked by Fresing Render: safe")
    title = P.waiting()[0]["title"]
    assert "\n" not in title and "\u202e" not in title


# ------------------------------------------------------------------------------------------ the door

@pytest.mark.parametrize("what", ["cancel", "calls"])
def test_a_flood_does_not_stop_the_app(core_door, what):
    """One MiB of short messages from a program with a right code: one look at the door is Blender standing still."""
    r = Raw(core_door)
    data = b'{"cancel":1}\n' * 80000 if what == "cancel" else b"".join(b'{"id":%d,"tools":1}\n' % i for i in range(45000))
    t = threading.Thread(target=lambda: _quiet(r.s.sendall, data), daemon=True)
    t.start()
    time.sleep(0.5)                        # (the app was busy for half a second)
    worst, total, end = 0.0, 0.0, time.time() + 8
    while time.time() < end and (t.is_alive() or worst == 0.0):
        a = time.perf_counter()
        core_door.poll()
        worst, total = max(worst, time.perf_counter() - a), total + time.perf_counter() - a
        time.sleep(0.05)
    r.s.close()
    assert worst < 0.5 and total < 1.0, f"{worst:.1f} s in one look, {total:.1f} s in all"


def _quiet(fn, *a):
    try:
        fn(*a)
    except OSError:
        pass


def test_the_links_folder_deleted_while_it_is_open(core_door):
    code = info(core_door)["code"]
    shutil.rmtree(core_door.folder)
    Raw(core_door, code=code)
    core_door.poll()
    assert os.path.isfile(core_door._file())


@pytest.mark.parametrize("name,body", [("99999999999999999999999.json", "{}"),
                                       ("1.json", '{"v":1,"pid":1,"port":1e999,"code":"a","answer":"b","used":1}')])
def test_a_damaged_file_beside_ours(tmp_path, name, body):
    folder = tmp_path / "link"
    folder.mkdir()
    (folder / name).write_text(body)
    door = L.Door(str(folder), App(), "9")
    try:
        door.start()                       # (only an OSError is caught by the app: this one leaves the switch on, no link)
        assert L.open_apps(str(folder))
    finally:
        door.stop()


# ------------------------------------------------------------------------------------------ the other end

def test_a_cancelled_call_comes_back(running):
    """The user stops the call: the thread that waits for it returns now, not after the card's minute, and does not say that
    the app is frozen."""
    running.wait_s = 3.0
    c, said, a = L.Client(running.folder, "x", answer_s=1.0), "", time.time()
    try:
        c.call("change", {}, on_wait=lambda _card: threading.Timer(0.2, lambda: c.cancel(c.n)).start())
    except L.NoApp as exc:
        said = str(exc)
    c.close()
    assert time.time() - a < 2.0 and said != L.FROZEN, f"{time.time() - a:.1f} s: {said}"


def test_the_ninth_is_told_that_the_door_is_full(running):
    rs = [L.Client(running.folder, f"c{i}").connect() for i in range(L.MAX_CONNS)]
    with pytest.raises(L.NoApp) as got:
        L.Client(running.folder, "ninth", answer_s=2.0).connect()
    for c in rs:
        c.close()
    assert str(got.value) != L.NOT_OPEN


# ------------------------------------------------------------------------------------------ held

def test_held_the_level_is_not_changed_in_the_client_view(crane):  # noqa: F811
    ai_level.write(H.NO_AI, True, "")
    workspaces.switch(crane, "client")
    with pytest.raises(RuntimeError, match="Client view"):
        bpy.ops.fresing.ai_level(customer=False, level=H.PICTURES, date="")
    assert ai_level.choices() == (H.NO_AI, True, "")


def test_held_real_undo_and_redo_with_a_new_scene(crane):  # noqa: F811
    def push(name):
        bpy.ops.ed.undo_push(message=name)
    push("a")
    push("b")
    ai_level.write(H.PICTURES, False, "")
    push("pictures")
    ai_level.write(H.NO_AI, True, "")
    push("customer")
    bpy.data.scenes.new("Two")
    push("scene")
    for op in (bpy.ops.ed.undo, bpy.ops.ed.redo):
        for _ in range(4):
            if op.poll():
                op()
            assert ai_level.choices() == (H.NO_AI, True, "")
            assert {ai_level._stored(s) for s in bpy.data.scenes} == {(H.NO_AI, True, "")}
