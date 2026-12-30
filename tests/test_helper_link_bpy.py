"""Task 0781: the link and the project's AI level on the real app (Blender as a module): every level × every kind of tool
through the door, a card accepted, skipped, taken down; the level in the project, its window, Ctrl+Z, a model brought in from
a customer's project; off = no port. The door is worked by hand here (no window: a timer never runs); the real app, its
timer and the mouse are in ``tools/ui_test_ai_link.py``.
"""
from __future__ import annotations

import datetime
import json
import os
import shutil
import socket
import sys
import time

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import fresing_render  # noqa: E402
from fresing_render.blender import ai_level, helper, helper_link, tour, workspaces  # noqa: E402
from fresing_render.blender import review_proposals as P  # noqa: E402
from fresing_render.blender import review_things as R  # noqa: E402
from fresing_render.core import ai_level as A  # noqa: E402
from fresing_render.core import helper_link as L  # noqa: E402
from fresing_render.core import helper_tools as H  # noqa: E402
from test_helper_link import Raw, text  # noqa: E402

YES = "2026-12-01"
KINDS = {"read": ("find_parts", {"words": "boom"}), "picture": ("view_picture", {}), "try": ("set_joint", {"joint": "Trolley", "value": 1}),
         "change": ("hide_parts", {"parts": ["COVER"]})}


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    helper_link.S["folder"] = str(tmp_path_factory.mktemp("link"))
    fresing_render.register()
    yield
    helper_link.stop()
    fresing_render.unregister()
    helper_link.S["folder"] = ""


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    path = next(m for m in tour.SETS["crane"].models if m.lower().endswith((".step", ".stp")))
    bpy.ops.wm.read_homefile(use_empty=True, load_ui=False)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    workspaces.use_all(bpy.context.scene)
    out = str(tmp_path_factory.mktemp("models") / "crane.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out)
    return out


@pytest.fixture
def crane(made, tmp_path):
    bpy.ops.wm.open_mainfile(filepath=shutil.copy(made, str(tmp_path / "crane.blend")))
    R.REMEMBER.clear()
    R._WHO.clear()
    R._WHO.update(id="w-0781abcd", name="Reviewer")
    return bpy.context.scene


class Clock:
    t = 100.0

    def __call__(self):
        return self.t


@pytest.fixture
def link(crane, monkeypatch):
    """The link of this project, a clock to turn, and no real render."""
    monkeypatch.setattr(helper.Project, "picture", lambda self, *a, **k: {"picture": "iVBORw0KGgo=", "type": "image/png",
                                                                          "of": "the 3D view"})
    assert helper_link.start() == ""
    door = helper_link.S["door"]
    door.clock = Clock()
    yield door
    helper_link.stop()


def ask(r, tool, **args):
    r.n = getattr(r, "n", 0) + 1
    r.say({"id": r.n, "call": tool, "args": args})
    return r.get()


# ------------------------------------------------------------------------------------------------ level x kind of tool

@pytest.mark.parametrize("client_view", [False, True])
@pytest.mark.parametrize("kind", list(KINDS))
@pytest.mark.parametrize("level", H.AI_LEVELS)
def test_every_level_and_every_kind_of_tool(link, crane, level, kind, client_view, monkeypatch):
    tool, args = KINDS[kind]
    assert (H.BY_NAME[tool].kind == H.CHANGE) == (kind == "change")
    ai_level.write(level, True, YES)
    if client_view:
        workspaces.switch(crane, "client")
    r = Raw(link, name="claude-desktop")
    m = ask(r, tool, **args)
    may = level != H.NO_AI and (kind != "picture" or level == H.PICTURES) and not (client_view and H.BY_NAME[tool].kind != H.READ)
    if may:
        assert "waiting" in m if kind == "change" else not m["error"] or "Trolley" in text(m)["refused"], m
        assert len(P.S["cards"]) == (kind == "change")
        return
    said = text(m)["refused"]
    assert m["error"] and not P.S["cards"] and "iVBOR" not in json.dumps(m)
    assert ("No AI" if level == H.NO_AI else "Text only" if kind == "picture" and level == H.TEXT else "Client view") in said


def test_no_ai_says_the_same_to_every_tool_and_names_no_part(link, crane):
    ai_level.write(H.NO_AI, True, "")
    r = Raw(link)
    said = {text(ask(r, t))["refused"] for t in [t.name for t in H.TOOLS] + ["no_such_tool", "BOOM"]}
    assert len(said) == 1 and "No AI" in said.pop()
    r.say({"id": 900, "tools": True})
    got = r.get()
    assert got["tools"] == [] and "No AI" in got["why"]


@pytest.mark.parametrize("level", H.AI_LEVELS)
def test_only_what_is_allowed_is_offered(link, crane, level):
    ai_level.write(level, False, "")
    r = Raw(link)
    r.say({"id": 1, "tools": True})
    got = r.get()
    assert [t["name"] for t in got["tools"]] == [t.name for t in H.offered(level, False)]
    for t in got["tools"]:
        assert t["annotations"]["readOnlyHint"] == (H.BY_NAME[t["name"]].kind != H.CHANGE)


# ------------------------------------------------------------------------------------------------ cards

def test_a_change_waits_for_accept(link, crane):
    r = Raw(link, name="claude-desktop")
    m = ask(r, "hide_parts", parts=["COVER"])
    card = m["waiting"]
    assert P.S["cards"][card]["state"] == P.WAITING and r.get(3) is None
    P.accept(crane, card)
    m = r.get()
    assert not m["error"] and text(m)["state"] == P.DONE and "Claude" in P.by(P.S["runs"][P.S["cards"][card]["run"]]["helper"])


def test_the_user_is_away(link, crane):
    r = Raw(link)
    card = ask(r, "hide_parts", parts=["COVER"])["waiting"]
    link.clock.t += 61
    assert text(r.get())["text"] == L.TOO_LATE
    assert text(ask(r, "card_state", card=card))["state"] == P.WAITING
    P.skip(crane, card)
    assert text(ask(r, "card_state", card=card))["state"] == P.SKIPPED


@pytest.mark.parametrize("how", ["closed before the minute", "closed after it", "link off"])
def test_when_the_card_stays(link, crane, how):
    """As the guide says it (task 1007h, finding 4)."""
    r = Raw(link)
    card = ask(r, "hide_parts", parts=["COVER"])["waiting"]
    if how == "link off":
        helper_link.stop()
    else:
        if how == "closed after it":
            link.clock.t += 61
            assert text(r.get())["text"] == L.TOO_LATE
        r.s.close()
        link.poll()
    assert P.S["cards"][card]["state"] == (P.SKIPPED if how == "closed before the minute" else P.WAITING)


def _kept(app):
    return [k["ses"].log for k in app.sessions.values()]


def test_no_answer_is_kept(link, crane):
    """Task 1007h, finding 3: the last twenty answers stayed, with their pictures, also after the level went down."""
    app = link.app
    ai_level.write(H.PICTURES, False, "")
    r = Raw(link)
    helper_link._tick()
    for tool, args in (("view_picture", {}), ("find_parts", {"words": "boom"})):
        ask(r, tool, **args)
        assert _kept(app) == [[]]
    assert helper._PARTS["rows"]
    ai_level.write(H.TEXT, False, "")
    helper_link._tick()                                     # nobody asks anything
    assert not app.sessions and helper._PARTS["rows"] is None
    assert "Text only" in text(ask(r, "view_picture"))["refused"] and not ask(r, "find_parts", words="boom")["error"]


@pytest.mark.parametrize("how", ["project", "off", "ten minutes", "level up"])
def test_what_was_kept_goes(link, crane, made, how, monkeypatch):
    app, r = link.app, Raw(link)
    ask(r, "find_parts", words="boom")
    helper_link._tick()
    assert app.sessions and helper._PARTS["rows"]
    if how == "project":
        bpy.ops.wm.open_mainfile(filepath=made)
    elif how == "level up":
        ai_level.write(H.PICTURES, False, "")
    elif how == "ten minutes":
        now = time.monotonic()
        monkeypatch.setattr(helper_link, "time", type("T", (), {"monotonic": staticmethod(lambda: now + 601)}))
    helper_link.stop() if how == "off" else helper_link._tick()
    assert bool(app.sessions) == (how == "level up")
    assert how in ("ten minutes", "level up") or helper._PARTS["rows"] is None


def test_an_answer_nobody_read_yet_goes_with_the_level(link, crane):
    ai_level.write(H.PICTURES, False, "")
    r = Raw(link)
    ask(r, "find_parts", words="boom")
    helper_link._tick()
    c = next(iter(link.conns.values()))
    c.out += b"a picture"
    ai_level.write(H.NO_AI, True, "")
    helper_link._tick()
    assert not link.conns and not c.out


@pytest.mark.parametrize("turn", [False, True])
@pytest.mark.parametrize("theirs, want", [((H.PICTURES, True, ""), (H.NO_AI, True, "not all")),
                                          ((H.PICTURES, True, "2026-12-20"), (H.TEXT, True, "several"))])
def test_two_customers_put_together_saved_and_opened(crane, tmp_path, theirs, want, turn):
    """Task 1007h, finding 2, in both orders."""
    a, b = (H.TEXT, True, YES), theirs
    if turn:
        a, b = b, a
    ai_level.write(*a)
    said = ai_level.take_over(b)
    assert ai_level.choices() == want and "customer" in said
    path = str(tmp_path / "both.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert ai_level.choices() == want == ai_level.of_file(shutil.copy(path, path + '.copy.blend')) and ai_level.of_project() == want[0]
    tip = ai_level.FRESING_OT_ai_level.description(bpy.context, None)
    assert "more than one customer" in tip and "2026" not in tip
    with pytest.raises(RuntimeError, match="all of them"):
        bpy.ops.fresing.ai_level(level=H.PICTURES, customer=True, date="")
    assert ai_level.choices() == want
    bpy.ops.fresing.ai_level(level=H.PICTURES, customer=True, date="21-12-2026")
    assert ai_level.choices() == (H.PICTURES, True, "2026-12-21")


def test_cancel_and_leaving(link, crane):
    r = Raw(link)
    card = ask(r, "hide_parts", parts=["COVER"])["waiting"]
    r.say({"cancel": 1})
    assert r.get(3) is None and P.S["cards"][card]["state"] == P.SKIPPED
    states = [x["state"] for x in R.store(crane, make=False).lines() if x["e"] == "record.set"]
    assert states == ["skipped"]
    card = ask(r, "hide_parts", parts=["BASE"])["waiting"]
    r.s.close()
    link.poll()
    assert P.S["cards"][card]["state"] == P.SKIPPED and not P.waiting()


def test_no_ai_set_while_the_card_waits(link, crane):
    """The user marks the model while a card stands: nothing more goes out, also not what Accept did."""
    r = Raw(link)
    card = ask(r, "hide_parts", parts=["COVER"])["waiting"]
    ai_level.write(H.NO_AI, True, "")
    P.accept(crane, card)
    m = r.get()
    assert m["error"] and "No AI" in text(m)["refused"] and "COVER" not in json.dumps(m)


def test_another_project_is_said_once(link, crane, made):
    r = Raw(link)
    assert not ask(r, "find_parts", words="boom")["error"]
    card = ask(r, "hide_parts", parts=["COVER"])["waiting"]
    bpy.ops.wm.open_mainfile(filepath=made)
    assert "Another project" in text(r.get())["refused"] and card not in P.S["cards"]
    assert "Another project is open" in text(ask(r, "find_parts", words="boom"))["refused"]
    assert not ask(r, "find_parts", words="boom")["error"]


def test_a_customers_project_opened_after_another(link, crane, made, tmp_path):
    """What was open before allowed pictures; the level of the one open now holds from its first call."""
    ai_level.write(H.PICTURES, False, "")
    r = Raw(link)
    assert not ask(r, "view_picture")["error"]
    bpy.ops.wm.open_mainfile(filepath=made)
    ai_level.write(H.NO_AI, True, "")
    for _ in range(2):
        assert "No AI" in text(ask(r, "find_parts", words="boom"))["refused"]


def test_busy(link, crane, monkeypatch):
    r = Raw(link)
    monkeypatch.setattr(helper_link, "busy", lambda _s: "a render is running")
    m = ask(r, "hide_parts", parts=["COVER"])
    assert m["error"] and "a render is running" in text(m)["refused"] and not P.S["cards"]
    assert not ask(r, "find_parts", words="boom")["error"]                  # reading goes on


def test_what_the_app_is_busy_with(link, crane, monkeypatch):
    from types import SimpleNamespace as N

    from fresing_render.blender import hover, ops_add_drag
    assert helper_link.busy(crane) == ""
    ob = N(mode="OBJECT")
    win = N(modal_operators=[N(bl_idname="FRESING_OT_add_drag")], view_layer=N(objects=N(active=ob)))
    monkeypatch.setattr(helper_link, "_windows", lambda: [win])
    monkeypatch.setitem(ops_add_drag.WATCH, "held", False)
    assert helper_link.busy(crane) == ""                                    # the watch that runs all the time
    for name in ("FRESING_OT_place_mouse", "TRANSFORM_OT_translate", "FRMAKER_OT_grab"):
        win.modal_operators[1:] = [N(bl_idname=name)]
        assert "mouse" in helper_link.busy(crane)
    del win.modal_operators[1:]
    ob.mode = "EDIT"
    assert "editing" in helper_link.busy(crane)
    ob.mode = "OBJECT"
    monkeypatch.setattr(hover, "active", lambda: True)
    assert "picking" in helper_link.busy(crane)


def test_an_ai_app_that_goes_round_in_circles(link, crane, monkeypatch):
    monkeypatch.setattr(helper_link, "MAX_WAITING", 2)
    r = Raw(link)
    for part in ("COVER", "BASE"):
        assert "waiting" in ask(r, "hide_parts", parts=[part])
    m = ask(r, "hide_parts", parts=["BOOM"])
    assert "2 changes wait" in text(m)["refused"] and len(P.waiting()) == 2


def test_an_answer_about_another_window_is_known(link, crane):
    """The AI app was answered by another window: this one says once that another project is open here."""
    r = Raw(link, False)
    from test_helper_link import info
    r.say({"hello": info(link)["code"], "client": "claude-desktop", "knows": "1-7"})
    assert r.get()["ok"]
    assert "Another project" in text(ask(r, "hide_parts", parts=["COVER"]))["refused"]
    assert "waiting" in ask(r, "hide_parts", parts=["COVER"])


def test_a_picture_that_fails_names_no_folder(crane, monkeypatch, capsys):
    from fresing_render.blender import helper as he
    run = H.Run("x", helper="mcp:claude-desktop")
    monkeypatch.setattr(he.H.Session, "call", lambda *_a: (_ for _ in ()).throw(OSError("/home/somebody/x.png")))
    assert "somebody" not in he.call(he.session(crane, run), "view_picture")["refused"]
    assert "somebody" in capsys.readouterr().out


def test_a_fault_in_a_tool_is_one_sentence_without_the_inside(link, crane, monkeypatch, capsys):
    def broken(*_a):
        raise RuntimeError("C:/Users/somebody/secret.blend")
    monkeypatch.setattr(helper, "call", broken)
    r = Raw(link)
    m = ask(r, "find_parts", words="boom")
    assert m["error"] and "secret" not in json.dumps(m)
    assert "secret" in capsys.readouterr().out


# ------------------------------------------------------------------------------------------------ off

def test_off_from_the_start_and_off_is_no_port(crane, tmp_path):
    assert helper_link.PREFS["ai_apps"].keywords.get("default") is False
    assert not helper_link.is_open() and helper_link.state_line() == ("Off: nothing can connect", False)
    assert not [f for f in os.listdir(helper_link.folder()) if f.endswith(".json")]
    helper_link.follow()                                                    # background: never by itself
    assert not helper_link.is_open()
    assert helper_link.start() == ""
    port = helper_link.S["door"].port
    socket.create_connection((L.HOST, port), timeout=2).close()
    helper_link.stop()
    assert not os.listdir(helper_link.folder())
    with pytest.raises(OSError):
        socket.create_connection((L.HOST, port), timeout=2).close()


def test_a_pc_that_refuses_the_port_says_so(crane, monkeypatch):
    def no(self):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr(L.Door, "start", no)
    assert "could not be opened" in helper_link.start()
    assert helper_link.state_line()[1] and not helper_link.is_open()
    helper_link.S["error"] = ""


# ------------------------------------------------------------------------------------------------ the project's level

def reopen(tmp_path, name="again.blend"):
    path = str(tmp_path / name)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    return bpy.context.scene


def test_a_project_nobody_set_opens_as_no_customers_model(crane):
    assert ai_level.choices() == (A.START, False, "") and not any(crane.fresing.is_property_set(n) for n in ai_level.NAMES)


def test_the_window_a_customers_model_starts_closed_and_opens_with_the_date(crane, tmp_path):
    op = bpy.ops.fresing.ai_level
    assert op(customer=True, level=H.PICTURES, date="") == {"FINISHED"}     # just marked: No AI, whatever stood there
    assert ai_level.of_project() == H.NO_AI
    with pytest.raises(RuntimeError, match="answer"):
        op(customer=True, level=H.TEXT, date="")
    assert ai_level.of_project() == H.NO_AI
    with pytest.raises(RuntimeError):
        op(customer=True, level=H.TEXT, date=(datetime.date.today() + datetime.timedelta(2)).strftime("%d-%m-%Y"))
    assert op(customer=True, level=H.TEXT, date="1-12-2026") == {"FINISHED"}
    assert reopen(tmp_path).fresing.ai_answer == YES
    assert ai_level.choices() == (H.TEXT, True, YES)
    assert op(customer=False, level=H.PICTURES, date="1-12-2026") == {"FINISHED"}
    assert ai_level.choices() == (H.PICTURES, False, "")


def test_every_scene_holds_it_and_the_most_closed_counts(crane):
    ai_level.write(H.TEXT, True, YES)
    two = bpy.data.scenes.new("Two")
    assert ai_level.of_project() == H.TEXT                                  # a scene nobody set takes nothing back
    two.fresing.ai_level = H.PICTURES
    assert ai_level.of_project() == H.TEXT
    two.fresing.ai_customer = True                                          # and one marked without a date closes all
    assert ai_level.of_project() == H.NO_AI
    ai_level.write(H.PICTURES, True, YES)
    assert {(s.fresing.ai_level, s.fresing.ai_answer) for s in bpy.data.scenes} == {(H.PICTURES, YES)}


def test_ctrl_z_does_not_open_a_customers_model(crane):
    ai_level.write(H.PICTURES, False, "")
    ai_level.write(H.NO_AI, True, "")
    ai_level._before_undo()
    for s in bpy.data.scenes:                                               # what Ctrl+Z brings back
        s.fresing.ai_level, s.fresing.ai_customer = H.PICTURES, False
    ai_level._after_undo()
    assert ai_level.choices() == (H.NO_AI, True, "")


def test_a_level_of_a_newer_version_is_no_ai(crane, tmp_path):
    ai_level.write(H.PICTURES, False, "")
    try:                                                                    # (as a newer app's fourth level would read)
        crane.fresing.bl_system_properties_get()["ai_level"] = 7
    except AttributeError:
        pytest.skip("this Blender gives no way to the stored number")
    assert ai_level.of_project() == H.NO_AI


def test_a_model_of_a_customers_project_brings_the_mark(crane, made, tmp_path):
    from fresing_render.blender import copy
    ai_level.write(H.TEXT, True, YES)
    theirs = str(tmp_path / "theirs.blend")
    bpy.ops.wm.save_as_mainfile(filepath=theirs)
    bpy.ops.wm.open_mainfile(filepath=made)
    ai_level.write(H.PICTURES, False, "")
    p = copy.bring(bpy.context.scene, theirs)
    assert ai_level.choices() == (H.TEXT, True, YES)
    assert any("customer's model came in" in n for n in p["notes"])
    ai_level.write(H.NO_AI, True, "")
    p = copy.bring(bpy.context.scene, theirs)                               # never opened further by it
    assert ai_level.of_project() == H.NO_AI


def test_the_saved_list_of_models_holds_the_mark(crane, made, tmp_path):
    assert ai_level.of_file(made) is None                                   # nobody chose anything there
    ai_level.write(H.TEXT, True, YES)
    path = str(tmp_path / "theirs.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    assert ai_level.of_file(path) == (H.TEXT, True, YES)
    ai_level.write(H.NO_AI, True, "")                                       # nothing but the level changed: saved again
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    assert ai_level.of_file(path) == (H.NO_AI, True, "")
    assert ai_level.of_file(str(tmp_path / "none.blend")) is None


def test_a_customers_project_without_a_model_holds_the_mark_too(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=False)
    path = str(tmp_path / "chair.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    assert ai_level.of_file(path) is None                                   # nobody chose anything: nothing is written
    for level in (H.TEXT, H.NO_AI):                                         # and again when only the level changed
        ai_level.write(level, True, YES)
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
        assert ai_level.of_file(path) == (level, True, YES)


def test_a_customers_project_used_as_a_prop(crane, made, tmp_path):
    from fresing_render.blender import asset_use
    ai_level.write(H.NO_AI, True, "")
    path = str(tmp_path / "prop.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=made)
    ai_level.write(H.PICTURES, False, "")
    assert asset_use._append(path, "objects")
    assert ai_level.of_project() == H.NO_AI and "customer's model came in" in asset_use._AI_SAID[0]


def test_a_date_no_answer_can_have():
    for odd in ("9999-12-31", "0001-01-01", "2019-12-31"):
        assert A.effective(H.PICTURES, True, odd) == H.NO_AI
