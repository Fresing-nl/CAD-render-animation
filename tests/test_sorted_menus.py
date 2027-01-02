"""1052d – record the actual draw callbacks, including the app template and add-on hooks."""

SECS = 12      # until a run has recorded it (task 1022)
import importlib.util
from pathlib import Path

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import apptools, quiet, ui_topbar  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module", autouse=True)
def addon():
    spec = importlib.util.spec_from_file_location("template_menus", ROOT / "app_template/fresing_render/__init__.py")
    template = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(template)
    template.register()
    fresing_render.register()
    yield
    fresing_render.unregister()
    template.unregister()


def ids(words):
    return ["fresing." + word for word in words.split()]


def test_both_menus():
    work = quiet.lines(ui_topbar.TOPBAR_MT_fresing.draw)
    assert work == (ids("search xv_window screens_window assets_use_new demo_make backups_window")
                    + ["TOPBAR_MT_fresing_show"] + ids("settings first_setup usage_window client_unlock"))
    show = quiet.lines(bpy.types.TOPBAR_MT_fresing_show.draw)
    assert show == ids("show_panel blender_editors blender_all")
    tools = quiet.lines(bpy.types.TOPBAR_MT_fresing_tools.draw)
    assert tools == ids("tour_test pc_check self_test picture_support open_app_folder")
    menu = bpy.types.TOPBAR_MT_help
    try:
        assert quiet.swap(menu, quiet._help)
        quiet._help_line(True)
        help_rows = [item for draw in menu._dyn_ui_initialize() for item in quiet.lines(draw)]
        assert help_rows == (ids("user_guide tour_take learn_lessons learn_window whats_new update_check")
                             + [apptools.MENU] + ids("welcome about") + [quiet.HELP_MENU])
        all_rows = work + show + help_rows + tools
        assert len(set(all_rows)) == len(all_rows)
    finally:
        quiet._help_line(False)
        quiet.unswap(menu)


@pytest.mark.parametrize("width", (1280, 1920, 2560))
@pytest.mark.parametrize("scale", (1.0, 1.5, 2.0))
def test_top_bar(width, scale):
    from types import SimpleNamespace as NS

    class Bar(quiet._Rec):
        def popover(self, panel, **kw):
            self.operator(panel, **kw)

        def operator(self, name, **kw):
            self.seen.append((name, kw["text"], kw["icon"]))

    ctx = NS(window=NS(width=width), preferences=NS(system=NS(ui_scale=scale)), scene=bpy.context.scene)
    bar = Bar()
    ui_topbar._draw_in_editor_menus(NS(layout=bar), ctx)
    assert bar.seen[0] == ui_topbar.MENU
    buttons, words, icons = zip(*bar.seen[1:])
    assert buttons == ("TOPBAR_PT_fresing_lead", "TOPBAR_PT_fresing_measure", "fresing.maker", "fresing.ai_level")
    assert len(set(icons)) == 4
    if width / scale < 1600:
        assert not any(words)
    else:
        assert words[:3] == ("Lead motions", "Measure", "Surroundings")


def test_hub_keeps_its_place(monkeypatch):
    from fresing_render.blender import ops_tour, updates
    rows = quiet.lines(updates._draw_help)
    monkeypatch.setattr(ops_tour, "progress_text", lambda: "Making: 2 of 8")
    assert quiet.lines(updates._draw_help) == rows[:1] + ["fresing.tour_cancel"] + rows[1:]


def test_go_there_names_the_visible_command():
    from fresing_render.blender import usage
    for fid, path in (("help.pc_check", "Help > Something is wrong › PC check"),
                      ("help.demo", "Fresing menu (top bar) › Make demo project"),
                      ("help.tour", "Help menu › Open the Learning hub")):
        assert usage.open_menu(bpy.context, fid).endswith(path)


def test_support_stays_in_place_without_a_picture(monkeypatch):
    from types import SimpleNamespace
    from fresing_render.blender import last_picture
    for excerpt in ("", "Picture saved"):
        layout = quiet._Rec()
        monkeypatch.setattr(last_picture, "support_excerpt", lambda: excerpt)
        last_picture._picture_help(SimpleNamespace(layout=layout), bpy.context)
        assert layout.seen == ["fresing.picture_support"]
        assert layout.enabled == bool(excerpt)
