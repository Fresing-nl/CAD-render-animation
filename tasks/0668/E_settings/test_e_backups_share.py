"""0668 area E – 0525's backup folder for a team, never-saved projects (bpy module, independent reviewer).

With Settings > Backups > Backup folder set to a share, every PC's never-saved backups land in ONE folder
``<share>/Unsaved projects`` (core.custom_folder(base, "")). Before 0525 that folder was each user's own Documents.

1. A colleague's never-saved backup is offered at MY start ("Work that was never saved …").
2. My backup's cleaning deletes the colleague's backups of a project of the same name (the first model's name).

Run from the repository root:
    ~/venv/bin/python -m pytest -q -p no:cacheprovider tasks/0668/E_settings/test_e_backups_share.py --rootdir tests
"""

from __future__ import annotations

import os
import sys
import time
from datetime import datetime, timedelta

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import backups  # noqa: E402
from fresing_render.core import backups as core  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def share(tmp_path, monkeypatch):
    from fresing_render.blender import prefs
    bpy.ops.wm.read_factory_settings(use_empty=False)
    docs = tmp_path / "Documents"
    docs.mkdir()
    monkeypatch.setattr(backups, "documents", lambda: str(docs))
    monkeypatch.setattr(backups, "state_path", lambda: str(tmp_path / "config" / core.STATE_FILE))
    p = prefs.get()
    if p is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
        p = prefs.get()
    folder = tmp_path / "team share é"
    folder.mkdir()
    p.backup_folder = str(folder)
    backups.restart_clock()
    yield str(folder)
    p.backup_folder = ""


def _colleague_backup(share: str, name: str, minutes_ago: float) -> str:
    """A file as a colleague's app writes it into the shared Unsaved folder (same pattern, same folder)."""
    folder = core.custom_folder(share, "")
    os.makedirs(folder, exist_ok=True)
    when = datetime.now() - timedelta(minutes=minutes_ago)
    path = os.path.join(folder, core.backup_name(name, when))
    with open(path, "wb") as fh:
        fh.write(b"BLENDER-colleague")
    t = time.time() - minutes_ago * 60
    os.utime(path, (t, t))
    return path


def test_a_colleagues_unsaved_backup_is_offered_at_my_start(share):
    theirs = _colleague_backup(share, "Unsaved project", 10)
    assert not bpy.data.filepath                       # my start: no project open
    b, _mt = backups.offer()
    print("offered:", b.path if b else None)
    assert b is None or b.path != theirs, "a colleague's never-saved work is offered to me at my start"


def test_my_backup_cleaning_deletes_a_colleagues_unsaved_backups(share, monkeypatch):
    theirs = [_colleague_backup(share, "Unsaved project", m) for m in (30, 40, 50)]
    monkeypatch.setattr(backups, "settings", lambda: (True, 5, 1, 0))     # on, 5 min, keep 1, no days
    bpy.context.scene["mark"] = "mine"
    backups._S["changes"] += 1
    mine = backups.make(force=True)
    print("mine:", mine)
    left = [t for t in theirs if os.path.exists(t)]
    print(f"colleague's files left: {len(left)} of {len(theirs)}")
    assert mine and os.path.dirname(mine) == core.custom_folder(share, "")
    assert len(left) == len(theirs), "my cleaning deleted a colleague's backups in the shared folder"


class _Any:
    """A stand-in layout: every call and attribute answers with itself (draw code runs, nothing is drawn)."""
    def __getattr__(self, _n):
        return self

    def __call__(self, *a, **k):
        return self

    def __setattr__(self, _n, _v):
        pass


def test_the_settings_page_writes_to_the_share_at_every_redraw(share, monkeypatch, tmp_path):
    """Settings > Backups' draw calls target_folder -> _try_write: a folder made and a probe file written + deleted on
    the share at EVERY redraw (an unreachable share on Windows blocks the redraw for its network time-out)."""
    from fresing_render.blender import prefs
    proj = tmp_path / "jobs" / "Crane.blend"
    proj.parent.mkdir()
    bpy.ops.wm.save_as_mainfile(filepath=str(proj))
    calls = []
    real = backups._try_write
    monkeypatch.setattr(backups, "_try_write", lambda f: calls.append(f) or real(f))
    for _ in range(10):
        prefs.draw_backups(_Any(), prefs.get())
    made = core.custom_folder(share, str(proj))
    print(f"probe writes on the share in 10 redraws: {len(calls)}; project folder made by drawing: "
          f"{os.path.isdir(made)}")
    assert len(calls) == 0, "drawing the Settings page writes on the share"
