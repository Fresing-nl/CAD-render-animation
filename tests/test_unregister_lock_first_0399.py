"""Task 0399 (0394): ``unregister()`` lets the project's lock go FIRST, so a later step that fails can never leave the
``.inuse`` file of an open project behind. The first step that could fail is made to fail here; nothing else runs."""
from __future__ import annotations

import pytest

pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import compat, project_lock  # noqa: E402


def test_the_lock_goes_before_any_other_step_can_fail(monkeypatch):
    calls = []
    monkeypatch.setattr(project_lock, "unregister", lambda: calls.append("lock"))

    def boom():
        calls.append("compat")
        raise RuntimeError("a step that fails")

    monkeypatch.setattr(compat, "unregister", boom)
    with pytest.raises(RuntimeError, match="a step that fails"):
        fresing_render.unregister()
    assert calls == ["lock", "compat"]
