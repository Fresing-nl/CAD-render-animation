"""Task 0549a (prep prototype): the colour checklist – a drawing that picks its own colour is named and classified."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import colour_inventory as inv  # noqa: E402


def test_every_file_with_its_own_colours_is_classified():
    _rows, unclassified, stale, untested, stale_t, _app = inv.build()
    assert not unclassified, "add a row to tools/colour_inventory.py PLACES (what, ground, dark?, fix kind): " \
        + ", ".join(p for p, _c in unclassified)
    assert not untested, "add the test / tool to TESTS: " + ", ".join(p for p, _c in untested)
    assert not (stale + stale_t), "rows whose file no longer draws a colour: " + ", ".join(stale + stale_t)


def test_a_row_that_says_it_asks_ui_colours_does():
    assert not inv.asks_problems()


def test_still_to_fix_is_only_what_0549a_plans():
    # the pieces of 0549a take their files out of this list (row -> ASKS); the last piece makes it empty (--strict)
    planned = {
        "fresing_render/core/colours.py", "fresing_render/blender/app_colour.py", "fresing_render/blender/side_look.py",
        "fresing_render/core/make_icons.py", "fresing_render/blender/make_icons.py", "fresing_render/blender/ui_topbar.py",
        "fresing_render/blender/hub_progress.py", "fresing_render/blender/place_popups.py",
        "fresing_render/blender/ui_setup.py", "fresing_render/blender/highlight.py",
        "fresing_render/blender/joint_show.py", "fresing_render/blender/lifting.py",
        "fresing_render/blender/lifting_path.py", "fresing_render/blender/people.py",
        "fresing_render/blender/ops_route.py", "fresing_render/blender/ops_camera_path.py",
        "fresing_render/blender/xview_client.py", "fresing_render/blender/xviews.py",
        "fresing_render/blender/anim_bars.py", "fresing_render/blender/gear_nodes.py",
        "fresing_render/blender/part_show.py", "fresing_render/core/part_show.py",
    }
    assert set(inv.to_do()) <= planned, "a new place to fix – give it a piece: " + ", ".join(set(inv.to_do()) - planned)
