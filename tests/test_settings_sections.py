"""Task 0585f: the Fresing Settings window's pages and sections (``core/settings_pages.py``, ``blender/ui_settings.py``)
and preferences declared in their feature's own module (``prefs.gather``).

The proof of the move: every row every tab draws is the same as on main before it (``tests/data/settings_rows_0585f.txt``,
made by ``tools/settings_rows.py`` from main 0.2.531). A lane run of a module that declares a section or preferences
runs this file (``tools/ci_groups.LANE_MARKS``)."""

import os
import subprocess
import sys
import types

import pytest

from fresing_render.core import settings_pages as SP

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))


def _d(layout, context, p):
    pass


# ---------------------------------------------------------------------------------------------------------------------
# without Blender

def test_problems_are_plain_sentences():
    pages = [SP.Page("a", "A", "X", 10), SP.Page("b", "B", "X", 10), SP.Page("a", "A2", "X", 30, gap="dots")]
    secs = [SP.Section("a", "one", 10, _d), SP.Section("a", "two", 10, _d), SP.Section("a", "one", 20, _d),
            SP.Section("nope", "x", 10, _d), SP.Section("b", "y", 10, "not a function"),
            SP.Section("b", "z", 20, _d, gap="wide")]
    text = " | ".join(SP.problems(pages, secs))
    for want in ("Two Settings pages have the key 'a'", "same order 10", "gap 'dots'",
                 "same order 10: give one a free number between its neighbours", "have the key 'one'",
                 "nobody declares: 'nope'", "its draw is not a function", "gap 'wide'"):
        assert want in text, want
    good = [SP.Page("a", "A", "X", 10, gap="line")]
    assert SP.problems(good, [SP.Section("a", "one", 10, _d), SP.Section("a", "two", 20, _d, gap="")]) == []


def test_ordered_by_number_then_key():
    secs = [SP.Section("a", "b", 20, _d), SP.Section("a", "a", 20, _d), SP.Section("a", "c", 10, _d)]
    assert [s.key for s in SP.ordered(secs)] == ["c", "a", "b"]


def test_a_lane_run_of_a_declaring_module_runs_these_checks():
    import ci_groups as G
    plan = G.lane_plan(["fresing_render/blender/view_nav.py"])
    assert not plan["full"], plan["why"]
    assert any("declares Settings sections" in w for w in plan["why"]), plan["why"]
    files = {f for job in plan["pytest"] for f in (job.get("files") or "").split()}
    assert "tests/test_settings_sections.py" in files


# ---------------------------------------------------------------------------------------------------------------------
# with Blender (bpy as a module)

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402


@pytest.fixture(scope="module")
def addon(tmp_path_factory):
    d = tmp_path_factory.mktemp("sections")
    os.environ["FRESING_SETTINGS_FILE"] = str(d / "fresing_settings.json")
    os.environ["FRESING_USAGE_FILE"] = str(d / "fresing_usage.json")
    fresing_render.register()
    from fresing_render.blender import prefs
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    yield prefs
    fresing_render.unregister()
    for k in ("FRESING_SETTINGS_FILE", "FRESING_USAGE_FILE"):
        os.environ.pop(k, None)


def test_every_tab_draws_the_rows_of_main(tmp_path):
    out = tmp_path / "rows.txt"
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "settings_rows.py"), str(out), "--repo", ROOT],
                   check=True, cwd=ROOT, timeout=300, capture_output=True)
    want = open(os.path.join(HERE, "data", "settings_rows_0585f.txt"), encoding="utf-8").read().splitlines()
    got = out.read_text(encoding="utf-8").splitlines()
    import difflib
    diff = list(difflib.unified_diff(want, got, "main", "now", lineterm="", n=1))
    assert not diff, "\n".join(diff[:60])


def test_every_page_draws_and_the_old_names_answer(addon):
    from fresing_render.blender import ui_settings
    keys = [pg.key for pg in ui_settings.pages()]
    assert keys == ["general", "locations", "exports", "materials", "assets", "panel", "colours", "units", "keys",
                    "lessons", "backups", "updates", "usage", "about"]
    assert ui_settings.draw_all(bpy.context) == keys
    assert ui_settings.KEYS == tuple(keys) and [t[0] for t in ui_settings.TABS] == keys
    assert ui_settings.tab("colours")[1] == "Look" and ui_settings.tab("nope") is None
    assert ui_settings.ARROW_SETTINGS[0] == "joint_arrow_slide" and len(ui_settings.ARROW_SETTINGS) == 6
    from fresing_render.blender import ui_settings as again
    assert SP.problems(again.pages(), [s for pg in again.pages() for s in again.sections(pg.key)]) == []
    # the General and Look pages' sections live in their feature modules
    where = {s.key: s.draw.__module__.rsplit(".", 1)[1] for s in ui_settings.sections("general")}
    assert where == {"general": "ui_settings", "text_size": "view_start", "view": "view_nav",
                     "import": "import_settings", "gpu": "gpu_choice", "render_pace": "render_pace",
                     "own_gear": "own_gear"}
    where = {s.key: s.draw.__module__.rsplit(".", 1)[1] for s in ui_settings.sections("colours")}
    assert where == {"look": "modes", "app_colour": "app_colour", "highlight": "app_colour",
                     "joint_arrows": "joint_show", "part_show": "part_show", "blender_switch": "blender_switch",
                     "back": "app_colour"}


def test_the_moved_preferences_are_on_the_class_with_their_module(addon):
    prefs = addon
    names = {p.identifier for p in prefs.FRESING_AP_prefs.bl_rna.properties}
    moved = {"view_pointer": "view_nav", "import_ask": "import_settings", "import_saved": "import_settings",
             "own_gear_keep": "own_gear", "hover_highlight": "hover", "new_project_name": "project_name",
             "default_workspace": "workspaces", "ask_colleague_workspace": "workspaces", "workspace_stars": "workspaces",
             "look_mode": "modes", "app_colour": "app_colour", "highlight_same": "app_colour",
             "lesson_colour": "app_colour", "joint_arrow_slide": "joint_show", "joint_arrow_size": "joint_show",
             "part_show_structure": "part_show", "part_show_single": "part_show", "lesson_button": "highlight",
             "lesson_section": "highlight", "lesson_part": "highlight", "lesson_play_on": "lesson"}
    assert set(moved) <= names
    for name, mod in moved.items():
        assert prefs.FROM[name] == mod and name not in prefs.OWN, name
    assert prefs.OWN >= {"library_path", "default_template", "default_rule_set", "settings_tab", "live_preview"}
    assert prefs.gather() == prefs.FROM                         # the same again changes nothing


def _tmp_package(monkeypatch, files: dict):
    """A package of its own in sys.modules holding the given modules (name -> attributes)."""
    pkg = types.ModuleType("fr0585f_pkg")
    pkg.__path__ = []
    monkeypatch.setitem(sys.modules, "fr0585f_pkg", pkg)
    for name, attrs in files.items():
        mod = types.ModuleType(f"fr0585f_pkg.{name}")
        mod.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, f"fr0585f_pkg.{name}", mod)
    return "fr0585f_pkg"


def test_gather_puts_a_modules_prefs_on_a_class_and_says_when_a_name_is_twice(addon, monkeypatch):
    prefs = addon
    from bpy.props import BoolProperty, IntProperty

    class FR0585F_PG_try(bpy.types.PropertyGroup):
        pass

    pkg = _tmp_package(monkeypatch, {
        "feat_a": {"PREFS": {"try_flag": BoolProperty(name="Try", default=True)}},
        "feat_b": {"PREFS": {"try_count": IntProperty(name="Count", default=3)}},
        "feat_c": {"PREFS": {"try_flag": BoolProperty(name="Again")}},
        "feat_d": {},                                          # a line PREFS = but no dict after its import
    })
    got = prefs.gather(cls=FR0585F_PG_try, modules=["feat_a", "feat_b"], package=pkg)
    assert got == {"try_flag": "feat_a", "try_count": "feat_b"}
    bpy.utils.register_class(FR0585F_PG_try)
    try:
        names = {p.identifier for p in FR0585F_PG_try.bl_rna.properties}
        assert {"try_flag", "try_count"} <= names
        assert FR0585F_PG_try.bl_rna.properties["try_count"].default == 3
    finally:
        bpy.utils.unregister_class(FR0585F_PG_try)
    with pytest.raises(RuntimeError, match=r"'try_flag' is declared twice \(feat_a.py and feat_c.py\)"):
        prefs.gather(cls=FR0585F_PG_try, modules=["feat_a", "feat_c"], package=pkg)
    with pytest.raises(RuntimeError, match=r"feat_d.py has a line PREFS = but no PREFS dict"):
        prefs.gather(cls=FR0585F_PG_try, modules=["feat_d"], package=pkg)
    with pytest.raises(RuntimeError, match=r"'library_path' is declared twice \(prefs.py and feat_e.py\)"):
        _tmp_package(monkeypatch, {"feat_e": {"PREFS": {"library_path": BoolProperty()}}})
        prefs.gather(modules=["feat_e"], package="fr0585f_pkg")


def test_a_new_section_needs_no_edit_of_ui_settings(addon, monkeypatch):
    """A feature module with one SETTINGS_SECTIONS line shows its rows at its order on its page."""
    from fresing_render.blender import ui_settings
    from settings_rows import Rec

    def draw_try(layout, context, p):
        layout.label(text="A section of its own")

    name = "zz_try_0585f"
    mod = types.ModuleType(f"fresing_render.blender.{name}")
    mod.SETTINGS_SECTIONS = (SP.Section("general", "try", 45, draw_try),)
    monkeypatch.setitem(sys.modules, mod.__name__, mod)
    real = ui_settings._modules
    monkeypatch.setattr(ui_settings, "_modules", lambda: real() + [name])
    ui_settings.forget()
    try:
        out = []
        ui_settings.draw_general(Rec(out), bpy.context)
        text = "\n".join(out)
        assert "A section of its own" in text
        assert text.index("text='Import'") < text.index("A section of its own") < text.index("text='Graphics')")
        # the same order twice on a page stops the page with the plain sentence
        mod.SETTINGS_SECTIONS = (SP.Section("general", "try", 40, draw_try),)
        ui_settings.forget()
        with pytest.raises(RuntimeError, match="same order 40: give one a free number"):
            ui_settings.pages()
    finally:
        monkeypatch.undo()
        ui_settings.forget()
    assert [s.key for s in ui_settings.sections("general")][3:5] == ["import", "gpu"]
