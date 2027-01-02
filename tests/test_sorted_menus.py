"""1052d – record the actual draw callbacks, including the app template and add-on hooks."""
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
