"""Task 0472: a job from Fresing ToolBox brings the app forward, with its box in view. Blender as a module (no window,
no Windows): ``winplace`` is stubbed with a recorder, the window and the popup too, so what is asked of Windows and
when is checked here – raised (or flashed when Windows refuses) once per job, never for an old job, in the Client view
or while this copy is busy; the popup opens once, waits for the window to be in front and for a modal tool to end; the
popup and the side panel draw the same rows; Import now from the popup imports the STEP file."""

import json
import os
import shutil
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

os.environ["FRESING_NO_TOOLBOX"] = "1"           # the app's own watcher stays off: the test makes its own
import fresing_render  # noqa: E402
from fresing_render import winplace  # noqa: E402
from fresing_render.blender import lock, ops_house, toolbox_inbox as ti, ui_house  # noqa: E402
from fresing_render.core import toolbox as tb  # noqa: E402

HERE = Path(__file__).parent
PIN = HERE / "data" / "toolbox" / "tbf-v0.2"
HOUSE = HERE / "data" / "house" / "hsf-v1.0.2" / "samples" / "sample-house.hpscene"
STEP = HERE / "data" / "test_crane_plain.step"
HP = "nl.fresing.house-planner"


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    ti._S["inbox"] = None
    fresing_render.unregister()


class Win:
    """Stands in for the main window."""
    width, height, x, y = 1600, 1000, 0, 0


@pytest.fixture
def stub(monkeypatch):
    """Windows stubbed: every call to winplace recorded with the key it names; ``rec["front"]`` = the answer of
    SetForegroundWindow / is the window in front; the popup recorded instead of opened."""
    rec = {"calls": [], "front": True, "modal": [], "boxes": []}
    win = Win()

    def raise_window(w, key=""):
        rec["calls"].append(("raise", w, key))
        return rec["front"]

    def flash(w, key=""):
        rec["calls"].append(("flash", w, key))
        return True

    monkeypatch.setattr(winplace, "available", lambda: True)
    monkeypatch.setattr(winplace, "raise_window", raise_window)
    monkeypatch.setattr(winplace, "flash", flash)
    monkeypatch.setattr(winplace, "is_front", lambda w, key="": rec["front"])
    monkeypatch.setattr(winplace, "handle", lambda w, key="": rec["handle"])
    monkeypatch.setattr(ti, "main_window", lambda: win)
    monkeypatch.setattr(ti, "_headless", lambda: False)
    monkeypatch.setattr(ti, "modal_tools", lambda w: list(rec["modal"]))
    monkeypatch.setattr(ti, "open_box", lambda jid, warp=True: rec["boxes"].append((jid, warp)) and None or "popup")
    # the last job's line ("The house could not be imported …") of a test file run before this one would show in the
    # side panel and not in the popup (task 0477a's run: test_toolbox_blender.py ran first in the same group)
    monkeypatch.setitem(ti._S, "last", None)
    rec["handle"] = 4242
    rec["win"] = win
    return rec


def _folder(tmp: Path) -> Path:
    root = tmp / "Tool box é"
    (root / "tools" / HP).mkdir(parents=True)
    shutil.copyfile(PIN / "samples" / "Toolbox" / "tools" / HP / "toolbox.json", root / "tools" / HP / "toolbox.json")
    return root


def _inbox(tmp_path):
    root = _folder(tmp_path)
    ti._S["forward"].clear()
    ti._S["last"] = None                      # (a result an earlier test file left on show: not this test's row)
    return root, ti.use_folder(root, keep=tmp_path / "kept", timer=False)


def _send(root, action="bake-house", files=(HOUSE,), age=0.0):
    jid = tb.send(root, HP, tb.ME, action, list(files), title="Sample", ret="import-bake"
                  if action == "bake-house" else None)
    if age:                                   # made earlier: job.json's ``created`` set back
        p = root / "tools" / tb.ME / "inbox" / jid / "job.json"
        doc = json.loads(p.read_text("utf-8"))
        doc["created"] = (datetime.now().astimezone() - timedelta(seconds=age)).isoformat(timespec="seconds")
        p.write_bytes(tb.to_bytes(doc))
    return jid


def _calls(rec):
    return [(what, key) for what, _w, key in rec["calls"]]


def test_a_new_job_raises_the_main_window_once_and_opens_its_box_once(tmp_path, stub):
    root, ib = _inbox(tmp_path)
    jid = _send(root)
    ti.look()
    assert [j.id for j in ti.waiting()] == [jid]
    assert _calls(stub) == [("raise", winplace.MAIN)]
    assert stub["calls"][0][1] is stub["win"]                 # the main window, by its handle's key
    assert stub["boxes"] == [(jid, True)]
    for _ in range(3):                                         # never again for the same job
        ti.look()
    assert _calls(stub) == [("raise", winplace.MAIN)] and stub["boxes"] == [(jid, True)]
    jid2 = _send(root)                                         # a second job: once more
    ti.look()
    assert _calls(stub) == [("raise", winplace.MAIN)] * 2 and stub["boxes"] == [(jid, True), (jid2, True)]


def test_refused_flashes_and_the_box_waits_for_the_window_to_come_forward(tmp_path, stub):
    root, ib = _inbox(tmp_path)
    stub["front"] = False                                      # Windows refuses SetForegroundWindow
    jid = _send(root)
    ti.look()
    ti.look()
    assert _calls(stub) == [("raise", winplace.MAIN), ("flash", winplace.MAIN)]
    assert stub["boxes"] == []                                 # not in front: no popup (no mouse moved)
    stub["front"] = True                                       # the owner clicked the flashing button
    ti.look()
    assert stub["boxes"] == [(jid, True)]
    assert _calls(stub) == [("raise", winplace.MAIN), ("flash", winplace.MAIN)]


def test_the_box_waits_while_a_modal_tool_runs(tmp_path, stub):
    root, ib = _inbox(tmp_path)
    stub["modal"] = ["TRANSFORM_OT_translate"]
    jid = _send(root)
    ti.look()
    assert _calls(stub) == [("raise", winplace.MAIN)] and stub["boxes"] == []
    stub["modal"] = []
    ti.look()
    assert stub["boxes"] == [(jid, True)]


def test_raised_but_still_behind_flashes_once(tmp_path, stub):
    root, ib = _inbox(tmp_path)
    stub["modal"] = ["X"]                                       # keeps the box from opening
    jid = _send(root)
    ti.look()
    ti._S["forward"][jid]["at"] -= ti.RAISE_CHECK + 1
    ti.look()
    ti.look()
    assert _calls(stub) == [("raise", winplace.MAIN), ("flash", winplace.MAIN)]


def test_a_main_window_windows_cannot_find_gets_its_box_after_a_while_without_moving_the_mouse(tmp_path, stub):
    root, ib = _inbox(tmp_path)
    stub["front"], stub["handle"] = False, 0
    jid = _send(root)
    ti.look()
    assert stub["boxes"] == []
    ti._S["forward"][jid]["at"] -= ti.NO_HANDLE + 1
    ti.look()
    assert stub["boxes"] == [(jid, False)]


def test_an_old_job_found_at_the_start_shows_only_in_the_side_panel(tmp_path, stub):
    root, ib = _inbox(tmp_path)
    jid = _send(root, age=ti.FRESH + 60)
    ti.look()
    assert [j.id for j in ti.waiting()] == [jid]
    assert stub["calls"] == [] and stub["boxes"] == []
    assert ti.age(ti.waiting()[0]) > ti.FRESH


def test_not_in_the_client_view(tmp_path, stub, monkeypatch):
    root, ib = _inbox(tmp_path)
    jid = _send(root)
    monkeypatch.setattr(lock, "ON", [False])
    ti.look()                                                   # taken (waiting) before the Client view went on …
    stub["calls"].clear()
    stub["boxes"].clear()
    ti._S["forward"].clear()
    monkeypatch.setattr(lock, "ON", [True])
    ti.look()
    assert ti.waiting() and stub["calls"] == [] and stub["boxes"] == []    # … nothing while it is on
    monkeypatch.setattr(lock, "ON", [False])
    ti.look()                                                   # off again within the two minutes: it comes forward
    assert _calls(stub) == [("raise", winplace.MAIN)] and stub["boxes"] == [(jid, True)]


def test_not_while_a_job_of_this_copy_runs(tmp_path, stub):
    root, ib = _inbox(tmp_path)
    sc = bpy.context.scene
    rt = ops_house.runtime(sc)
    rt["running"] = True                                        # a house bake of the owner's own
    try:
        jid = _send(root)
        ti.look()
        ti.look()
        assert ti.waiting() and stub["calls"] == [] and stub["boxes"] == []
    finally:
        rt["running"] = False
    ti.look()                                                   # free again, the job still fresh
    assert _calls(stub) == [("raise", winplace.MAIN)] and stub["boxes"] == [(jid, True)]


def test_not_windows_nothing_to_raise_but_the_box_opens(tmp_path, stub, monkeypatch):
    root, ib = _inbox(tmp_path)
    monkeypatch.setattr(winplace, "available", lambda: False)
    jid = _send(root)
    ti.look()
    assert stub["calls"] == [] and stub["boxes"] == [(jid, True)]
    assert ti._S["forward"][jid]["how"] == ""


def test_the_real_winplace_does_nothing_off_windows():
    assert not winplace.available()
    assert winplace.flash(Win(), winplace.MAIN) is False
    assert winplace.is_front(Win(), winplace.MAIN) is False
    assert winplace.handle(Win(), winplace.MAIN) == 0


class Layout:
    """Records what a draw function puts in a layout: labels and operator buttons (with their properties)."""

    def __init__(self, rows):
        self.rows = rows
        self.scale_y = 1.0
        self.alert = self.active = False

    def box(self):
        self.rows.append(("box",))
        return Layout(self.rows)

    row = column = lambda self, **kw: Layout(self.rows)

    def label(self, text="", icon="NONE"):
        self.rows.append(("label", text, icon))

    def operator(self, idname, text="", icon="NONE", depress=False):
        props = type("P", (), {})()
        self.rows.append(("op", idname, text, props))
        return props

    def separator(self, **kw):
        pass


def _flat(rows):
    return [r if r[0] != "op" else (r[0], r[1], r[2], vars(r[3])) for r in rows]


def test_the_popup_and_the_side_panel_draw_the_same_rows_and_import_now_imports(tmp_path, stub):
    root, ib = _inbox(tmp_path)
    ti._S.pop("last", None)          # task 0513: an earlier test file's last result (a refused house) is not this job's
    jid = _send(root, "import-step", (STEP,))
    ti.look()
    assert stub["boxes"] == [(jid, True)]
    j = ti.waiting()[0]
    side, popup = [], []
    ctx = bpy.context
    ui_house.draw_toolbox(Layout(side), ctx)
    op = bpy.types.FRESING_OT_toolbox_arrived
    me = type("Op", (), {"job": jid, "layout": Layout(popup)})()
    op.draw(me, ctx)
    assert _flat(side) == _flat(popup)
    buttons = [r for r in popup if r[0] == "op"]
    assert [(b[1], b[2], b[3].job) for b in buttons] == [("fresing.toolbox_start", "Import now", jid),
                                                         ("fresing.toolbox_not_now", "Not now", jid)]
    assert any(r[0] == "label" and j.title in r[1] for r in popup)
    # the popup's tooltip is plain; its buttons are the side panel's own operators (their tooltips)
    assert bpy.ops.fresing.toolbox_arrived.get_rna_type().description
    # Import now, as the popup's button calls it
    before = set(bpy.data.objects)
    ti_import = ti.import_dir
    try:
        ti.import_dir = lambda: tmp_path / "From the Toolbox"
        res = bpy.ops.fresing.toolbox_start(job=buttons[0][3].job)
        deadline = time.time() + 120
        while ti._S["import"] and time.time() < deadline:
            ti.look()
            time.sleep(0.2)
    finally:
        ti.import_dir = ti_import
    assert res == {"FINISHED"}
    st = json.loads((root / "tools" / tb.ME / "inbox" / jid / "status.json").read_text("utf-8"))
    assert st["state"] == "done", st
    assert set(bpy.data.objects) - before                       # the model came in


def test_the_popup_says_what_became_of_its_job(monkeypatch):
    """Task 0499 (B9 row 21): after a good bake the popup said "no longer waiting"."""
    from fresing_render.blender import ops_toolbox
    jobs = {"a": type("J", (), {"state": "done"})(), "b": type("J", (), {"state": "working"})(),
            "c": type("J", (), {"state": "cancelled"})()}
    monkeypatch.setattr(ti, "inbox", lambda: type("I", (), {"jobs": jobs})())
    assert ops_toolbox._gone_text("a")[0] == "Done \u2013 sent back to House Planner"
    assert ops_toolbox._gone_text("b")[0].startswith("Started")
    assert ops_toolbox._gone_text("c")[0] == "This job is no longer waiting"
    assert ops_toolbox._gone_text("zzz")[0] == "This job is no longer waiting"


def test_the_popup_after_the_job_went(tmp_path, stub):
    root, ib = _inbox(tmp_path)
    jid = _send(root)
    ti.look()
    ti.not_now(jid)
    rows = []
    me = type("Op", (), {"job": jid, "layout": Layout(rows)})()
    bpy.types.FRESING_OT_toolbox_arrived.draw(me, bpy.context)
    assert rows == [("label", "This job is no longer waiting", "INFO")]
    ti.look()
    assert jid not in ti._S["forward"]                          # forgotten once the job is gone
