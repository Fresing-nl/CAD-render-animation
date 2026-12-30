"""Task 0706: backups after a crash, a recovery and with a team folder (rows 0668 E 3–6, 0663 "After a crash or a
recovery"). bpy as a module; the share is a stand-in folder with an accent, Blender's temp folder a tmp folder.

* E 3 – a never-saved project's backups stay on this PC (Documents) also with a backup folder set (owner's pick
  0668 choice 2): a colleague's never-saved work on the share is never offered, never cleaned.
* E 4 – drawing Settings > Backups writes nothing on the share (no probe, no folder made).
* E 5 – an old "Every (minutes)" of 45 reads as 30 (the range's end), not the default 5 (``test_settings_file.py``).
* E 6 – the box says where the backups really go when a backup folder is set.
* 0663 – the splash's Recover Last Session without Blender's quit.blend opens the newest autosave / backup with a
  plain line; a recovered or autosave project's first Save asks where; outputs and "– for the customer" follow the
  saved project; after a sudden stop Blender's own autosave, newer than the app's backup, is offered with "Fresing
  Render closed by itself at …".
"""

from __future__ import annotations

import os
import time
from datetime import datetime, timedelta

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import backups  # noqa: E402
from fresing_render.core import backups as core  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


def _prefs():
    from fresing_render.blender import prefs
    p = prefs.get()
    if p is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
        p = prefs.get()
    return p


@pytest.fixture()
def place(tmp_path, monkeypatch):
    """A fresh start: Documents, the state file and Blender's temp folder in tmp; no backup folder."""
    bpy.ops.wm.read_factory_settings(use_empty=False)
    docs = tmp_path / "Documents"
    docs.mkdir()
    temp = tmp_path / "temp"
    temp.mkdir()
    monkeypatch.setattr(backups, "documents", lambda: str(docs))
    monkeypatch.setattr(backups, "state_path", lambda: str(tmp_path / "config" / core.STATE_FILE))
    monkeypatch.setattr(backups, "temp_base", lambda: str(temp), raising=False)
    p = _prefs()
    p.backup_folder = ""
    backups.restart_clock()
    backups._S["asked"] = False
    backups._S["offered"] = set()
    yield {"docs": str(docs), "temp": str(temp), "root": tmp_path}
    p.backup_folder = ""
    backups._S["prev"] = {"project": "", "ended": True, "pid": 0}


@pytest.fixture()
def share(place):
    folder = place["root"] / "team share é"
    folder.mkdir()
    _prefs().backup_folder = str(folder)
    place["share"] = str(folder)
    return place


def _file(path: str, minutes_ago: float, body: bytes = b"BLENDER-test") -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(body)
    t = time.time() - minutes_ago * 60
    os.utime(path, (t, t))
    return path


def _colleague(share_folder: str, minutes_ago: float) -> str:
    """A never-saved backup as a colleague's older app wrote it into ``<share>/Unsaved projects``."""
    when = datetime.now() - timedelta(minutes=minutes_ago)
    return _file(os.path.join(share_folder, core.UNSAVED, core.backup_name(core.UNSAVED_NAME, when)), minutes_ago)


# ---------------------------------------------------------------------------
# 0668 E 3: never-saved backups stay on this PC
# ---------------------------------------------------------------------------

def test_a_never_saved_projects_backups_go_to_documents_with_a_team_folder(share):
    folder, note = backups.target_folder("")
    assert folder == core.unsaved_folder(share["docs"]) and note == ""
    assert not os.path.exists(os.path.join(share["share"], core.UNSAVED))


def test_a_colleagues_never_saved_backup_on_the_share_is_not_offered(share):
    theirs = _colleague(share["share"], 10)
    b, _mt = backups.offer()
    assert b is None or b.path != theirs


def test_my_cleaning_never_deletes_a_colleagues_never_saved_backups(share, monkeypatch):
    theirs = [_colleague(share["share"], m) for m in (30, 40, 50)]
    monkeypatch.setattr(backups, "settings", lambda: (True, 5, 1, 0))
    bpy.context.scene["mark"] = "mine"
    backups._S["changes"] += 1
    mine = backups.make(force=True)
    assert mine and os.path.dirname(mine) == core.unsaved_folder(share["docs"])
    assert all(os.path.exists(t) for t in theirs)


def test_a_saved_project_still_goes_to_the_team_folder(share):
    proj = share["root"] / "jobs" / "Crane.blend"
    proj.parent.mkdir()
    bpy.ops.wm.save_as_mainfile(filepath=str(proj))
    assert backups.target_folder(str(proj))[0] == core.custom_folder(share["share"], str(proj))


# ---------------------------------------------------------------------------
# 0668 E 4 + E 6: the Settings page
# ---------------------------------------------------------------------------

class _Layout:
    """A stand-in layout that keeps the texts it is given."""

    def __init__(self, texts):
        self.__dict__["texts"] = texts

    def __getattr__(self, _n):
        return self

    def __setattr__(self, _n, _v):
        pass

    def __call__(self, *a, **k):
        if "text" in k:
            self.texts.append(str(k["text"]))
        return self


def _draw(monkeypatch):
    from fresing_render.blender import prefs, ui
    texts = []
    monkeypatch.setattr(ui, "wrap", lambda layout, ctx, text, **k: texts.append(text))
    monkeypatch.setattr(ui, "hint", lambda layout, ctx, text, **k: texts.append(text))
    prefs.draw_backups(_Layout(texts), prefs.get())
    return texts


def test_drawing_the_backups_page_writes_nothing_on_the_share(share, monkeypatch):
    proj = share["root"] / "jobs" / "Crane.blend"
    proj.parent.mkdir()
    bpy.ops.wm.save_as_mainfile(filepath=str(proj))
    calls = []
    real = backups._try_write
    monkeypatch.setattr(backups, "_try_write", lambda f: calls.append(f) or real(f))
    for _ in range(10):
        _draw(monkeypatch)
    assert calls == []
    assert not os.path.isdir(core.custom_folder(share["share"], str(proj)))


def test_the_page_says_the_team_folder_when_one_is_set(share, monkeypatch):
    proj = share["root"] / "jobs" / "Crane.blend"
    proj.parent.mkdir()
    bpy.ops.wm.save_as_mainfile(filepath=str(proj))
    texts = " | ".join(_draw(monkeypatch))
    assert "next to this project" not in texts
    assert core.custom_folder(share["share"], str(proj)) in texts
    assert "The folder is made with the first backup" in texts


def test_after_a_backup_the_page_shows_where_it_went(share, monkeypatch):
    proj = share["root"] / "jobs" / "Crane.blend"
    proj.parent.mkdir()
    bpy.ops.wm.save_as_mainfile(filepath=str(proj))
    path = backups.make(force=True)
    assert os.path.dirname(path) == core.custom_folder(share["share"], str(proj))
    texts = " | ".join(_draw(monkeypatch))
    assert os.path.dirname(path) in texts and "The folder is made" not in texts


# ---------------------------------------------------------------------------
# 0663: after a recovery – the first Save asks, outputs follow the saved project
# ---------------------------------------------------------------------------

def _open_stand_in(place, kind: str) -> str:
    if kind == "recovered":
        path = os.path.join(core.recovered_folder(place["docs"]), "Recovered project 2026-12-13 23-09.blend")
    else:
        path = os.path.join(place["temp"], "1281_autosave.blend")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


@pytest.mark.parametrize("kind", ["recovered", "autosave"])
def test_the_first_save_of_a_recovered_project_asks_where(place, monkeypatch, kind):
    from fresing_render.blender import project_name
    path = _open_stand_in(place, kind)
    assert backups.stand_in(path)
    asked = []
    monkeypatch.setattr(project_name, "_invoke_browser", lambda p: asked.append(p) or {"RUNNING_MODAL"})
    mt = os.path.getmtime(path)
    time.sleep(0.05)
    project_name.FRESING_OT_save.execute(type("Op", (), {"report": lambda *a: None})(), bpy.context)
    assert asked, "the first Save of a recovered project saved silently in its stand-in place"
    assert os.path.getmtime(path) == mt


@pytest.mark.parametrize("kind", ["recovered", "autosave"])
def test_outputs_of_a_recovered_project_are_not_put_next_to_it(place, kind):
    from fresing_render.blender import locations, render
    path = _open_stand_in(place, kind)
    folder = os.path.dirname(path)
    out = locations.output_dir(bpy.context.scene)
    fin = render.finished_dir(bpy.context.scene)
    stem = os.path.splitext(os.path.basename(path))[0]
    assert not out.startswith(folder) and not fin.startswith(folder)
    assert stem not in out and stem not in fin
    assert locations.project_name(bpy.context.scene) != stem


def test_a_saved_project_is_no_stand_in(place):
    proj = place["root"] / "jobs" / "Crane.blend"
    proj.parent.mkdir()
    bpy.ops.wm.save_as_mainfile(filepath=str(proj))
    assert not backups.stand_in(str(proj)) and backups.project_file() == str(proj)


# ---------------------------------------------------------------------------
# 0663: the splash's Recover Last Session
# ---------------------------------------------------------------------------

def test_the_splash_recovers_through_the_app(place):
    from fresing_render.blender import quiet
    assert "fresing.recover_last" in quiet.splash_lines()
    assert "wm.recover_last_session" not in quiet.splash_lines()


def test_blenders_recover_without_quit_blend_is_a_raw_error(place):
    """What the splash did before: Blender's own operator stops with "Cannot read file …quit.blend"."""
    import tempfile
    if os.path.isfile(os.path.join(tempfile.gettempdir(), "quit.blend")):
        pytest.skip("this machine has a quit.blend")
    with pytest.raises(RuntimeError, match="quit.blend"):
        bpy.ops.wm.recover_last_session()


def test_recover_without_quit_blend_opens_the_newest_autosave_with_a_plain_line(place):
    older = _file(os.path.join(place["temp"], "509_autosave.blend"), 90)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(place["temp"], "made.blend"))
    newest = os.path.join(place["temp"], "1281_autosave.blend")
    os.replace(os.path.join(place["temp"], "made.blend"), newest)
    t = time.time() - 120
    os.utime(newest, (t, t))
    assert os.path.getmtime(older) < os.path.getmtime(newest)
    res = bpy.ops.fresing.recover_last()
    assert res == {"FINISHED"}
    opened = bpy.data.filepath
    assert os.path.dirname(opened) == core.recovered_folder(place["docs"])
    msg = bpy.context.scene.fresing.last_message
    assert "Cannot read" not in msg and "quit.blend" not in msg
    assert datetime.fromtimestamp(t).strftime("%H:%M") in msg


def test_recover_with_nothing_to_recover_says_so(place):
    res = bpy.ops.fresing.recover_last()
    assert res == {"CANCELLED"}
    assert not bpy.data.filepath


# ---------------------------------------------------------------------------
# 0663: after a sudden stop, Blender's autosave newer than the app's backup
# ---------------------------------------------------------------------------

def test_a_newer_autosave_after_a_sudden_stop_is_offered_with_a_plain_line(place, monkeypatch):
    unsaved = os.path.join(core.unsaved_folder(place["docs"]),
                           core.backup_name("Crane", datetime.now() - timedelta(hours=9)))
    _file(unsaved, 9 * 60)
    auto = _file(os.path.join(place["temp"], "509_autosave.blend"), 3)
    backups._S["prev"] = {"project": "", "ended": False, "pid": 509}
    got = backups.autosave_offer()
    assert got is not None and got[0] == auto
    shown = []
    monkeypatch.setattr(backups, "_show", lambda **kw: shown.append(kw))
    from fresing_render.blender import welcome
    monkeypatch.setattr(welcome, "_window_override", lambda: {})
    assert backups.ask()
    assert shown and shown[0].get("autosave") == auto
    at = core.hm(os.path.getmtime(auto))                 # (with its day in the first minutes after midnight)
    assert core.closed_text(got[1], os.path.getmtime(auto)) == \
        f"Fresing Render closed by itself at {at} – your work from {at} is here."


def test_no_autosave_offer_after_a_clean_end_or_when_the_backup_is_newer(place):
    auto = _file(os.path.join(place["temp"], "509_autosave.blend"), 30)
    backups._S["prev"] = {"project": "", "ended": True, "pid": 509}
    assert backups.autosave_offer() is None
    backups._S["prev"] = {"project": "", "ended": False, "pid": 509}
    _file(os.path.join(core.unsaved_folder(place["docs"]),
                       core.backup_name("Crane", datetime.now() - timedelta(minutes=2))), 2)
    assert backups.autosave_offer() is None
    os.remove(auto)
    _file(os.path.join(place["temp"], "777_autosave.blend"), 1)        # another app's (another pid)
    assert backups.autosave_offer() is None
