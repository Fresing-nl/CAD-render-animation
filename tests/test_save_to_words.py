"""Task 0430 (hunt 10 row 25): Make > 3D page (and every output's Save to) read "Own folder: Ren…" – the folder's name
shared a row with "Save to" and was cut. It is a wrapped line of its own now."""

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.blender import ui_locations  # noqa: E402


class _Rec:
    def __init__(self, rows):
        self.rows = rows
        self.labels = []
        rows.append(self.labels)

    def __getattr__(self, name):
        if name in ("row", "column", "box", "split"):
            return lambda *a, **k: _Rec(self.rows)
        return lambda *a, **k: None

    def __setattr__(self, name, value):
        if name in ("rows", "labels"):
            object.__setattr__(self, name, value)

    def label(self, text="", **k):
        self.labels.append(text)

    def operator_menu_enum(self, *a, text="", **k):
        self.labels.append(text)


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def test_own_folder_reads_whole():
    sc = bpy.context.scene
    sc.fresing.out_folder = "/tmp/Renders for the customer/"
    rows = []
    ui_locations.draw_save_to(_Rec(rows), bpy.context, sc)
    text = " ".join(t for r in rows for t in r)
    assert "Save to own folder: Renders for the customer" in text
    assert not any("Save to" in r and len(r) > 1 for r in rows)    # nothing beside it to share the row's width
    sc.fresing.out_folder = ""
    rows = []
    ui_locations.draw_save_to(_Rec(rows), bpy.context, sc)
    assert any(r[:1] == ["Save to"] and len(r) == 2 for r in rows)  # a place: "Save to [place ▾]" as before
