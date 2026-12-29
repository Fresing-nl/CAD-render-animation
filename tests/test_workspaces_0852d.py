"""Task 0852d: what a film for a customer needs is in the workspace that makes films. No Blender."""

from __future__ import annotations

import pytest

from fresing_render.core import workspaces as W

FILM = {"animation.clash", "animation.finishing", "animation.brand"}


@pytest.mark.parametrize("key", ["animator", "video", "builder"])
def test_clash_check_title_card_and_logo(key):
    ws = W.builtin(key)
    assert FILM <= W.shown_functions(ws)
    assert not {"FRESING_PT_clash", "FRESING_PT_finishing", "FRESING_PT_brand"} & W.hidden_panels(ws)


def test_lifting_plans_has_the_3d_page():
    ws = W.builtin("lifting")
    assert "web.export" in W.shown_functions(ws)          # Make > 3D page asks for this one
    assert "FRESING_PT_web3d" not in W.hidden_panels(ws)  # and its panel in 5


def test_essentials_stays_short():
    assert not FILM & W.shown_functions(W.builtin("essentials"))


class _Layout:
    """Stands in for a panel's layout: keeps the texts and the buttons drawn."""

    def __init__(self, seen=None):
        self.seen = [] if seen is None else seen

    def __getattr__(self, name):
        if name in ("column", "row", "box"):
            return lambda **kw: _Layout(self.seen)
        return lambda **kw: None

    def label(self, text="", **kw):
        self.seen.append(("text", text))

    def operator(self, idname, text="", **kw):
        op = type("Op", (), {})()
        self.seen.append((idname, text, op))
        return op


def test_essentials_says_where_they_are_and_the_button_takes_you_there(tmp_path, monkeypatch):
    bpy = pytest.importorskip("bpy")
    import fresing_render
    monkeypatch.setenv("FRESING_WORKSPACES_DIR", str(tmp_path / "Workspaces"))
    monkeypatch.setenv("FRESING_SETTINGS_FILE", str(tmp_path / "fresing_settings.json"))
    bpy.ops.wm.read_homefile(use_empty=True)
    fresing_render.register()
    try:
        from fresing_render.blender import ui_motion, workspaces
        sc = bpy.context.scene

        def drawn():
            lay = _Layout()
            ui_motion._essentials_hint(lay, bpy.context)
            return lay.seen

        workspaces.switch(sc, "Essentials")
        seen = drawn()
        assert "Animator" in " ".join(s[1] for s in seen if s[0] == "text")
        op = next(s for s in seen if s[0] == "fresing.workspace_pick")
        assert op[1] == "Switch to Animator"
        assert bpy.ops.fresing.workspace_pick(name=op[2].name) == {"FINISHED"}
        assert sc.fresing.ws_name == "Animator" and workspaces.shows(sc, "animation.clash")
        assert drawn() == []
        for other in ("All functions", "Video producer", "Reviewer"):
            workspaces.switch(sc, other)
            assert drawn() == []
    finally:
        fresing_render.unregister()
