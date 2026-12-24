"""Task 0476c: the zoom icon on a list's clicked row (``blender/ops_part_show.py``)."""
import os
import re

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402,F401
import addon_utils  # noqa: E402
from fresing_render.blender import ops_part_show, part_rows, lock  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
UI_FILES = [f for f in os.listdir(os.path.join(ROOT, "fresing_render", "blender")) if f.startswith("ui") and f.endswith(".py")]


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    d = tmp_path_factory.mktemp("part zoom")
    os.environ["FRESING_SETTINGS_FILE"] = str(d / "fresing_settings.json")
    os.environ["FRESING_USAGE_FILE"] = str(d / "fresing_usage.json")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()
    for k in ("FRESING_SETTINGS_FILE", "FRESING_USAGE_FILE"):
        os.environ.pop(k, None)


def _template_lists():
    """{(collection, index property): {list class names}} from every template_list call in the ui files."""
    found = {}
    pat = re.compile(r'template_list\(\s*"(\w+)"\s*,\s*"[^"]*"\s*,\s*[\w.]+\s*,\s*"(\w+)"\s*,\s*[\w.]+\s*,\s*"(\w+)"', re.S)
    for f in UI_FILES:
        with open(os.path.join(ROOT, "fresing_render", "blender", f), encoding="utf-8") as fh:
            for cls, coll, idx in pat.findall(fh.read()):
                found.setdefault((coll, idx), set()).add(cls)
    return found


def test_every_list_of_the_table_has_its_own_list_class_that_gets_the_icon():
    lists = _template_lists()
    missing = [r.key for r in part_rows.ROWS if (r.coll, r.index) not in lists]
    # the lifting lists, a drum's followers and the track sets are drawn as rows of their own, not template_list (they have no list class to wrap)
    assert set(missing) <= {"cranes", "loads", "points", "followers", "track_sets"}, missing
    classes = [c for c in fresing_render._classes() if isinstance(c, type) and issubclass(c, bpy.types.UIList)]
    wrapped = {c.__name__ for c in classes if c.__dict__.get("_fr_zoom")}
    for r in part_rows.ROWS:
        cls = lists.get((r.coll, r.index))
        if cls:
            assert cls & wrapped, (r.key, cls)       # (the clash check's own "rows" list shares a name, not the owner)


class _Layout:
    def __init__(self):
        self.calls = []

    def operator(self, idname, **kw):
        class Op:
            pass
        op = Op()
        self.calls.append((idname, kw, op))
        return op


def test_the_icon_is_drawn_on_the_active_row_only():
    s = bpy.context.scene.fresing
    s.groups.add().name = "A"
    s.groups.add().name = "B"
    s.groups_index = 1
    lay = _Layout()
    assert not ops_part_show.draw_icon(lay, s, "groups_index", 0)
    assert ops_part_show.draw_icon(lay, s, "groups_index", 1)
    assert [c[0] for c in lay.calls] == ["fresing.part_zoom"]
    assert lay.calls[0][1]["icon"] == "ZOOM_SELECTED" and lay.calls[0][1]["emboss"] is False
    assert lay.calls[0][2].key == "groups"
    assert not ops_part_show.draw_icon(lay, s, "tree_index", 1)     # a list that is not in the table
    s.groups.clear()


def test_the_zoom_works_in_the_client_view():
    assert "fresing.part_zoom" in lock.ALLOWED
