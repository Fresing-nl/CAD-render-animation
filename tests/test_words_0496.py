"""Task 0496 (0483 B7 rows 16-19): the Check now words, one start-up question at a time, the set-up file message,
the first-start family -> chapter words."""

from __future__ import annotations

import os
import time

import pytest

from fresing_render.core import first_setup as C

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import backups, ops_locations, updates, welcome  # noqa: E402
from fresing_render.core import backups as bcore  # noqa: E402
from fresing_render.core import locations as L  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


def test_online_access_off_says_where_the_switch_is():
    # task 0520 (P8): the place is now one button, "Allow online access" in Fresing Settings > Updates
    for word in ("Allow online access", "Fresing Settings > Updates"):
        assert word in updates.ONLINE_OFF
    doc = updates.FRESING_OT_update_check.__doc__
    assert "Allow online access" in doc and "\n" not in doc          # the tooltip is whole, one line


def test_each_family_names_its_own_chapter():
    titles = {"Motion": "Motion", "Machining": "Machining", "Output": "Pictures and videos"}
    assert C.chapter_words(["lifting"], titles) == "Motion (the Lifting stops)"
    assert C.chapter_words(["cnc"], titles).startswith("Machining")
    assert C.chapter_words(["quick"], titles) == "Pictures and videos"
    assert C.chapter_words([], titles) == ""
    assert C.chapter_words(["lifting"], titles) != C.chapter_words(["offshore"], titles)


def test_the_set_up_file_message_says_where_it_went(tmp_path):
    s = L.Setup(id="x", name="Ours", level="company", label="", version=1, date="", app="0")
    path = str(tmp_path / "Ours é.frsetup")
    assert f"Saved to {path}" in ops_locations.saved_text(path, s)


def test_the_backup_question_comes_before_whats_new(tmp_path, monkeypatch):
    bpy.ops.wm.read_homefile(app_template="")
    monkeypatch.setattr(backups, "enabled_here", lambda: True)
    monkeypatch.setattr(backups, "documents", lambda: str(tmp_path / "Documents"))
    monkeypatch.setattr(backups, "state_path", lambda: str(tmp_path / "config" / bcore.STATE_FILE))
    (tmp_path / "Documents").mkdir()
    bpy.context.scene["mark"] = "never saved"
    backups._S["changes"] += 1
    path = backups.make()
    assert path
    backups._S.update(asked=False, shown="", shown_at=0.0, offered=set())
    assert backups._welcome_open() is False                # the question no longer waits for What's new
    assert backups.question_open() is True and welcome._question_first() is True
    backups._S.update(asked=True, shown=path, shown_at=time.time(), offered={path})
    assert backups.question_open() is True                 # just shown: What's new still waits
    backups._S["shown_at"] = time.time() - backups.QUESTION_SECONDS - 1
    assert backups.question_open() is False and welcome._question_first() is False
