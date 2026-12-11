"""Workspaces small points (task 0391, hunt 9 rows 21, 22, 23, 30): Animator = Video producer's tools, Machine builder
keeps three Looks, no colleague window while a project is look-only, the colleague window's words and its way back,
the places named in the tour and the update check."""

import os

import pytest

from fresing_render.core import compat as C
from fresing_render.core import workspaces as W


def shown(key):
    return W.shown_functions(W.builtin(key))


def test_animator_has_the_video_producers_tools():
    ani = shown("animator")
    for fid in ("scene.weather_presets", "animation.weather_change", "animation.weather_step", "scene.start_scene_save",
                "scene.render_view", "queue.schemes", "animation.people", "scene.shapes"):
        assert fid in ani, fid
    # the other way round: nothing of Video producer's animation / scene / queue is missing in Animator
    vid = {f for f in shown("video") if f.split(".")[0] in ("animation", "scene", "queue")}
    assert vid <= ani, sorted(vid - ani)


def test_machine_builder_keeps_the_groups_looks_and_there_is_no_engineer_workspace():
    assert {"looks.rules", "looks.rule_sets", "looks.adjust", "looks.materials"} <= shown("builder")
    assert "engineer" not in W.BUILTIN


def test_the_newer_project_note_says_the_copy_is_look_only_too():
    text = C.newer_note("0.3.4", "0.2.261")
    assert "Save As too" in text and "Saving is off" in text      # task 0522: Save As is refused as well


def test_the_tour_and_the_update_check_name_where_things_are_now():
    here = os.path.join(os.path.dirname(__file__), "..", "fresing_render", "blender")
    tour = open(os.path.join(here, "tour_sets", "faces.py"), encoding="utf-8").read()   # task 0585d3: its set's file
    i = tour.index('stop("backups"')
    stop = tour[i:tour.index("since=", i)]
    assert "Preferences" not in stop and "Fresing Settings > Backups" in stop
    # task 0520: the switch is now one button in Fresing Settings > Updates (no trip through Full access)
    assert "Fresing Settings > Updates" in open(os.path.join(here, "updates.py"), encoding="utf-8").read()


bpy = pytest.importorskip("bpy")
from fresing_render.blender import workspaces  # noqa: E402


def test_the_colleague_window_says_the_login_in_plain_words():
    text = workspaces.colleague_text("anna.berg", "Video producer", "Essentials")
    assert "signed in to their PC as 'anna.berg'" in text and "Video producer" in text
    assert workspaces.colleague_text("", "x", "y").startswith("Another person")


def test_no_colleague_window_while_the_project_is_look_only(monkeypatch):
    from fresing_render.blender import compat
    started = []
    from types import SimpleNamespace as NS
    monkeypatch.setattr(workspaces, "bpy", NS(app=NS(background=False, timers=NS(register=lambda *a, **k: started.append(a)))))
    monkeypatch.delenv("FRESING_NO_WELCOME", raising=False)
    from fresing_render.blender import prefs
    monkeypatch.setattr(prefs, "get", lambda: type("P", (), {"ask_colleague_workspace": True})())
    monkeypatch.setattr(compat, "blocked", lambda scene=None: "Saved by a newer one")
    workspaces._popup_later(None)
    assert not started
    monkeypatch.setattr(compat, "blocked", lambda scene=None: "")
    workspaces._popup_later(None)
    assert started


def test_switch_to_theirs_is_in_the_workspace_menu_and_one_close_button():
    from fresing_render.blender import ops_workspace
    src = open(ops_workspace.__file__, encoding="utf-8").read()
    menu = src[src.index("class FRESING_MT_workspaces"):src.index("class FRESING_OT_family_toggle")]
    assert "fresing.workspace_theirs" in menu and "workspaces.THEIRS" in menu
    win = src[src.index("class FRESING_OT_colleague_workspace"):src.index("class FRESING_OT_workspace_theirs")]
    assert "invoke_popup" in win and "invoke_props_dialog" not in win and win.count('text="Close"') == 1


# ---------------------------------------------------------------------------------------------------------------
# task 0429 (hunt 10 rows 17, 23, 24)
# ---------------------------------------------------------------------------------------------------------------


def test_animator_and_video_producer_have_the_vessel_step_the_3d_page_and_the_weather_extras():
    for key in ("animator", "video"):
        have = shown(key)
        for fid in ("animation.vessel_step", "web.export", "web.film", "scene.night", "scene.lightning",
                    "scene.sea_mist", "scene.hail", "scene.heat"):
            assert fid in have, (key, fid)


def test_back_to_the_fresing_window_returns_to_the_workspace_the_list_left():
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    try:
        from fresing_render.blender import prefs, workspaces
        if prefs.get() is None:
            bpy.context.preferences.addons.new().module = prefs.ADDON_ID
        bpy.ops.wm.read_homefile(use_empty=True)
        scene = bpy.context.scene
        workspaces.switch(scene, "Sales")
        assert bpy.ops.fresing.workspace_pick(name=W.NAMES["full"]) == {"FINISHED"}
        assert workspaces.blender_ui(scene)
        assert bpy.ops.fresing.blender_all() == {"FINISHED"}
        assert workspaces.name_of(scene) == "Sales"
    finally:
        fresing_render.unregister()
