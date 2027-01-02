"""Task 0585c: the Client view's allowed operators and the function-window kinds, frozen (independent test).

Until task 0585c, ``lock.ALLOWED`` (plus ``view_nav.OPS``) and ``form_window.WINDOWS`` / ``POPUPS`` were literal lists.
Since then each operator class says it in its own body – ``fr_client_view = "<why it is safe>"``,
``fr_form = "window"`` / ``"popup"`` – and ``lock.collect()`` / ``form_window.collect()`` build the sets.

The Client view is the customer's locked view: its safety must not move by one operator. The three lists below are
the sets of ``main`` at 4e7033ca (10 Dec 2026), read from the source AND from the registered add-on at run time, written
here by hand as literals by an agent that did not write the change. Change them only on purpose, in a task that says
why an operator joins or leaves the Client view.

Operators outside the add-on package: ``fresing.user_guide`` is defined by the app template
(``app_template/fresing_render/__init__.py``), which Blender as a Python module does not load. The template module
only defines functions, one operator class and a tuple of handlers (nothing runs at import), so the fixture loads it
under another module name (``fr_app_template_test``) – its class then exists as a Python subclass of
``bpy.types.Operator`` like in the real app, and ``collect()`` sees it. The PC check's ``fresing.pc_check`` /
``pc_check_cancel`` are in ``fresing_render.pccheck.ops``, which the add-on's register imports.
"""

import gc
import importlib.util
import os
import pathlib
import sys

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.core import usage as U  # noqa: E402

REPO = pathlib.Path(fresing_render.__file__).parent.parent
TEMPLATE = REPO / "app_template" / "fresing_render" / "__init__.py"
TEMPLATE_MODULE = "fr_app_template_test"

# fmt: off
FROZEN_ALLOWED = [
    "fresing.about", "fresing.about_open",
    "fresing.ambientcg_credit", "fresing.ambientcg_resolution",     # task 0704: size + credit, as Use 360° photo
    "fresing.asset_page",                                           # task 0704: the Assets window's pages
    "fresing.asset_use_photo", "fresing.blender_editors",
    "fresing.blender_key", "fresing.camera_activate", "fresing.camera_add", "fresing.click_pick",
    "fresing.client_locked", "fresing.client_unlock",
    "fresing.close_up_view",  # 1036e: temporary render shapes, removed before save and undo
    "fresing.ctx_hide", "fresing.ctx_only", "fresing.ctx_show_all",
    "fresing.ctx_tree", "fresing.ctx_zoom", "fresing.cv_hide_key", "fresing.email_clip", "fresing.find_in_all",
    "fresing.find_in_go", "fresing.gear_window",
    "fresing.gear_window_close", "fresing.gpu_how", "fresing.gpu_notice", "fresing.gpu_use_card",
    "fresing.gpu_windows_page", "fresing.import_mesh", "fresing.import_row_look", "fresing.import_row_look_clear",
    "fresing.import_row_pick", "fresing.import_settings", "fresing.import_step", "fresing.instructions", "fresing.key_last_render",
    "fresing.key_render", "fresing.lead_back_to_start", "fresing.lead_keep_open", "fresing.lead_play",
    "fresing.lead_play_to_stop", "fresing.lead_test", "fresing.left_fold", "fresing.lesson_mode", "fresing.lesson_more", "fresing.lesson_stop",
    "fresing.lifting_ground",    # task 0660: the header button for the drawing on the ground
    "fresing.light_look", "fresing.look_use", "fresing.open_app_folder", "fresing.open_app_layout", "fresing.open_file",
    "fresing.open_folder", "fresing.open_read_only", "fresing.output_time_test", "fresing.part_show_clear",
    "fresing.part_zoom", "fresing.pc_check", "fresing.pc_check_cancel", "fresing.pick_crumb",
    "fresing.pick_from_list",                                       # task 0553c: a row tells Measure the part
    "fresing.pick_hdri", "fresing.pick_step",
    "fresing.place_cancel",                                         # task 0863c: stops a real place being fetched or made
    "fresing.polyhaven_resolution",                                 # task 0704: size, as Use 360° photo
    "fresing.preview", "fresing.queue_add", "fresing.queue_again", "fresing.queue_end_cancel", "fresing.queue_later", "fresing.queue_log",
    "fresing.queue_move", "fresing.queue_open", "fresing.queue_pace", "fresing.queue_remove", "fresing.queue_schemes",
    "fresing.queue_schemes_tick", "fresing.queue_start", "fresing.queue_start_cancel", "fresing.queue_start_later",
    "fresing.queue_start_now", "fresing.queue_stop", "fresing.rebake", "fresing.rebake_cancel",
    "fresing.release_notes", "fresing.render", "fresing.render_pace_reset", "fresing.render_view",
    "fresing.render_wait_cancel", "fresing.render_when_cool", "fresing.report_clear",
    # task 0779: the review's list and card – looking and a test move that puts the model back; no try, no mark
    "fresing.review_close", "fresing.review_go", "fresing.review_hover", "fresing.review_key", "fresing.review_move",
    "fresing.review_press",
    "fresing.save", "fresing.save_picture",
    "fresing.screen_pause_all",    # task 0579f: one Pause / Play of all screens
    "fresing.screen_pick", "fresing.screen_view", "fresing.screens_window",    # task 0579b2: the Screens window (View only)
    "fresing.self_test",
    "fresing.server_files",        # 1013f: confirm only the files of the already restricted queue
    "fresing.server_here",         # task 0878b: Render again on this PC, own jobs only (as fresing.queue_again)
    "fresing.shot_apply", "fresing.shot_save", "fresing.show_in_folder", "fresing.show_panel",
    "fresing.space_key", "fresing.speed", "fresing.speed_save", "fresing.text_size", "fresing.text_size_pick", "fresing.time_test_esc",
    "fresing.toolbox_not_now", "fresing.toolbox_report", "fresing.turntable", "fresing.units_copy", "fresing.units_delete", "fresing.units_rename",
    "fresing.units_save", "fresing.units_save_as", "fresing.units_tip", "fresing.units_use",
    "fresing.update_look",         # task 1000g: what a model update would lose, before anything changes
    "fresing.user_guide",
    "fresing.view_home", "fresing.view_menu", "fresing.view_pivot", "fresing.view_turn", "fresing.view_whole",
    "fresing.welcome", "fresing.welcome_answer", "fresing.weld_list", "fresing.weld_list_csv", "fresing.whats_new",
    "fresing.whats_new_guide", "fresing.xv_slide",
]
FROZEN_WINDOWS = [
    "fresing.about", "fresing.add_from_project", "fresing.ai_level", "fresing.assets_use_new", "fresing.backups_window",
    "fresing.coast_make", "fresing.coast_water",    # task 0873a
    "fresing.crane_arrive",                       # task 0847f
    "fresing.curve_shape",                        # task 0857b
    "fresing.demo_make", "fresing.drum_turns",    # task 0845b
    "fresing.find_in_all", "fresing.find_joints", "fresing.foundation", "fresing.foundation_sheet",
    "fresing.gcode_go_line", "fresing.gcode_report", "fresing.gear_save",
    "fresing.ground_style_save",    # task 0869b
    "fresing.group_add",
    "fresing.import_settings", "fresing.instructions", "fresing.job_card", "fresing.lay_window",    # task 0532e
    "fresing.lead_edit", "fresing.lead_keep_open",
    "fresing.learn_lessons", "fresing.learn_window", "fresing.library_add", "fresing.lifting_box",
    "fresing.lifting_make", "fresing.mat_from_blender", "fresing.mat_save", "fresing.one_part_again",
    "fresing.part_keep",    # task 0859i
    "fresing.pattern",    # task 0798
    "fresing.pc_check", "fresing.place_window", "fresing.plan_scale",
    "fresing.plants_region_place",    # task 0818d
    "fresing.pose_save",
    "fresing.print_model", "fresing.print_result",    # task 0871
    "fresing.queue_weathers", "fresing.remove", "fresing.render_view",
    "fresing.rule_set_new_empty", "fresing.rule_set_rename", "fresing.rule_set_save_as", "fresing.scheme_from_ral",
    "fresing.scheme_save", "fresing.screens_window", "fresing.sea_preset_save", "fresing.search",
    "fresing.shot_save",    # screens_window: task 0579b2
    "fresing.sling_tables",    # task 0657c
    "fresing.split_bodies",    # task 0760
    "fresing.terrain_grow", "fresing.terrain_hills", "fresing.test_drive", "fresing.text_size",    # terrain: task 0627b
    "fresing.tour_make", "fresing.tour_note",
    "fresing.update_look",         # task 1000g
    "fresing.usage_export", "fresing.usage_tidy",
    "fresing.use_setup_on",    # task 0769
    "fresing.veh_many", "fresing.veh_own_rename", "fresing.veh_page", "fresing.veh_save",    # tasks 0836g, 0883m
    "fresing.vehicle_preset_save", "fresing.vehicle_preset_use",
    "fresing.vis_save",
    "fresing.weld_list", "fresing.workspace_rename", "fresing.workspace_save", "fresing.ws_environment_save", "fresing.ws_preset_save", "fresing.xv_window",
]
FROZEN_POPUPS = [
    "fresing.backup_offer", "fresing.cable_end_off",    # task 0532g: the metres, one number
    "fresing.client_pin_set", "fresing.client_unlock", "fresing.close_ask", "fresing.colleague_workspace", "fresing.extra_change", "fresing.family_toggle",
    "fresing.film_answer", "fresing.film_note",  # 1040a: short questions beside the stopped film
    "fresing.gear_leg_length", "fresing.gear_unit_numbers", "fresing.gpu_how", "fresing.gpu_notice",
    "fresing.ground_bundle",  # 1044c: the sizes of the picked cables, outside Client view
    "fresing.library_add_own_kind",
    "fresing.library_add_texture_size", "fresing.library_keep",
    "fresing.lifting_chart_settings",  # task 0946: confirm hook block and wind before importing a CSV
    "fresing.lifting_understand", "fresing.loc_setup_changes", "fresing.loc_setup_update",
    "fresing.model_rename", "fresing.multi_event_name", "fresing.multi_offer",    # task 0611: a name each
    "fresing.open_app_layout", "fresing.pattern_remove", "fresing.picture_support",
    "fresing.plants_region_list",    # task 0818d: a list to pick from
    "fresing.rule_set_switch", "fresing.save_as",
    "fresing.save_picture",        # task 0835b: that name is there already – Keep both / Replace it
    "fresing.search_do",           # task 0852f: the question in the search window, narrow enough for it
    "fresing.server_files",        # 1013f: confirm before sending
    "fresing.speed",  # 1054a: local timings only
    "fresing.toolbox_arrived",
    "fresing.track_more_pairs",  # 1044b: confirm the previewed list of wheel pairs, outside Client view
    "fresing.travel_ask", "fresing.units_rename", "fresing.units_save_as", "fresing.update_install", "fresing.usage_clear",
    "fresing.vessel_tow_line",     # task 0843c: one length on the active tow
    "fresing.web3d_export", "fresing.welcome", "fresing.whats_new",
    "fresing.world_wish",         # 1021d: one line for the next request, unavailable in Client view
]
# fmt: on


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    d = tmp_path_factory.mktemp("client_view_frozen")
    os.environ["FRESING_WORKSPACES_DIR"] = str(d / "Workspaces")
    os.environ["FRESING_USAGE_FILE"] = str(d / U.FILE_NAME)
    fresing_render.register()
    if TEMPLATE_MODULE not in sys.modules:          # the app template's operator (see the docstring)
        spec = importlib.util.spec_from_file_location(TEMPLATE_MODULE, TEMPLATE)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        sys.modules[TEMPLATE_MODULE] = mod          # kept alive: collect() walks live classes
    yield
    fresing_render.unregister()
    for k in ("FRESING_WORKSPACES_DIR", "FRESING_USAGE_FILE"):
        os.environ.pop(k, None)


def _mods():
    from fresing_render.blender import form_window, lock
    return lock, form_window


def _walk(cls):
    for sub in cls.__subclasses__():
        yield sub
        yield from _walk(sub)


def _app_operators() -> dict:
    """{idname: class} of every fresing operator of the add-on and the app template (not test throwaways)."""
    out = {}
    for c in _walk(bpy.types.Operator):
        idname = getattr(c, "bl_idname", "")
        mod = getattr(c, "__module__", "") or ""
        if isinstance(idname, str) and idname.startswith("fresing.") and (
                mod.startswith("fresing_render") or mod == TEMPLATE_MODULE):
            out[idname] = c
    return out


def _diff(built, frozen) -> str:
    return (f"\n  built but not frozen (joined): {sorted(set(built) - set(frozen))}"
            f"\n  frozen but not built (left):   {sorted(set(frozen) - set(built))}")


def test_frozen_lists_have_no_repeats():
    for name, lst in (("ALLOWED", FROZEN_ALLOWED), ("WINDOWS", FROZEN_WINDOWS), ("POPUPS", FROZEN_POPUPS)):
        assert len(lst) == len(set(lst)), name
        assert lst == sorted(lst), name
    assert not set(FROZEN_WINDOWS) & set(FROZEN_POPUPS)


def test_every_frozen_id_is_a_real_operator():
    ops = _app_operators()
    for lst in (FROZEN_ALLOWED, FROZEN_WINDOWS, FROZEN_POPUPS):
        assert not [i for i in lst if i not in ops], [i for i in lst if i not in ops]


def test_client_view_set_is_exactly_the_frozen_one():
    lock, _ = _mods()
    lock.collect()
    assert lock.ALLOWED == set(FROZEN_ALLOWED), "the Client view's allowed set moved:" + _diff(lock.ALLOWED,
                                                                                              FROZEN_ALLOWED)
    assert lock.PROBLEMS == [], lock.PROBLEMS


def test_every_allowed_operator_says_why():
    lock, _ = _mods()
    lock.collect()
    print("\nThe Client view's allowed operators (task 0585c):")
    for idname in sorted(lock.ALLOWED):
        print(f"  {idname} – {lock.REASONS.get(idname, '(NO REASON)')}")
    no_reason = sorted(i for i in lock.ALLOWED
                       if not isinstance(lock.REASONS.get(i), str) or not lock.REASONS[i].strip())
    assert not no_reason, no_reason
    assert set(lock.REASONS) == lock.ALLOWED, _diff(lock.REASONS, lock.ALLOWED)


def test_form_window_sets_are_exactly_the_frozen_ones():
    _, fw = _mods()
    fw.collect()
    assert set(fw.WINDOWS) == set(FROZEN_WINDOWS), "WINDOWS moved:" + _diff(fw.WINDOWS, FROZEN_WINDOWS)
    assert set(fw.POPUPS) == set(FROZEN_POPUPS), "POPUPS moved:" + _diff(fw.POPUPS, FROZEN_POPUPS)
    assert fw.PROBLEMS == [], fw.PROBLEMS


def test_not_one_operator_moved_in_or_out_of_the_client_view():
    lock, _ = _mods()
    lock.collect()
    frozen = set(FROZEN_ALLOWED)
    ops = _app_operators()
    assert len(ops) > 500                                    # the walk found the app's operators
    wrong = sorted(i for i in ops
                   if lock.allowed(i) != (i in frozen or i.startswith(lock.ALLOWED_PREFIXES)))
    assert not wrong, wrong
    # a few that must never work in the Client view (they change the model)
    for i in ("fresing.joint_pick_axis", "fresing.group_remove", "fresing.library_add"):
        if i in ops:
            assert not lock.allowed(i), i


def _throwaway(name: str, body: dict):
    ns = {"bl_idname": f"fresing.{name}", "bl_label": name, "__module__": "test_client_view_frozen_throwaway"}
    ns.update(body)
    return type(f"FRESING_OT_{name}", (bpy.types.Operator,), ns)


def _mentions(lines, cls) -> bool:
    return any(cls.bl_idname in str(ln) or cls.__name__ in str(ln) for ln in lines)


def test_broken_declarations_are_refused():
    lock, fw = _mods()
    made = []
    try:
        empty = _throwaway("zz_t1", {"fr_client_view": ""})
        number = _throwaway("zz_t2", {"fr_client_view": 5})
        none = _throwaway("zz_t3", {"fr_client_view": None})
        silent = _throwaway("zz_t4", {})
        parent = _throwaway("zz_t5", {"fr_client_view": "only looks (test)"})
        child = type("FRESING_OT_zz_t6", (parent,), {"bl_idname": "fresing.zz_t6", "bl_label": "zz_t6",
                                                   "__module__": "test_client_view_frozen_throwaway"})
        typo = _throwaway("zz_t7", {"fr_form": "windwo"})
        win = _throwaway("zz_t8", {"fr_form": "window"})
        pop = _throwaway("zz_t9", {"fr_form": "popup"})
        made = [empty, number, none, silent, parent, child, typo, win, pop]

        lock.collect()
        for c in (empty, number, none):
            assert c.bl_idname not in lock.ALLOWED and not lock.allowed(c.bl_idname), c.bl_idname
            assert _mentions(lock.PROBLEMS, c), (c.bl_idname, lock.PROBLEMS)
        assert len(lock.PROBLEMS) == 3, lock.PROBLEMS
        assert not lock.allowed(silent.bl_idname) and not _mentions(lock.PROBLEMS, silent)
        assert lock.allowed(parent.bl_idname) and lock.REASONS[parent.bl_idname] == "only looks (test)"
        assert not lock.allowed(child.bl_idname), "an inherited fr_client_view must not count"
        assert not _mentions(lock.PROBLEMS, child)
        assert lock.ALLOWED == set(FROZEN_ALLOWED) | {parent.bl_idname}

        fw.collect()
        assert typo.bl_idname not in fw.WINDOWS and typo.bl_idname not in fw.POPUPS
        assert len(fw.PROBLEMS) == 1 and _mentions(fw.PROBLEMS, typo), fw.PROBLEMS
        assert win.bl_idname in fw.WINDOWS and win.bl_idname not in fw.POPUPS
        assert pop.bl_idname in fw.POPUPS and pop.bl_idname not in fw.WINDOWS
    finally:
        del made
        empty = number = none = silent = parent = child = typo = win = pop = c = None   # noqa: F841 (gone for gc)
        gc.collect()
        lock.collect()
        fw.collect()
    assert not [c for c in _walk(bpy.types.Operator) if getattr(c, "bl_idname", "").startswith("fresing.zz_t")]
    assert lock.ALLOWED == set(FROZEN_ALLOWED) and lock.PROBLEMS == []
    assert set(fw.WINDOWS) == set(FROZEN_WINDOWS) and set(fw.POPUPS) == set(FROZEN_POPUPS) and fw.PROBLEMS == []
