# Redraw requests in the app

Counted calls in Python using its syntax tree. The base has 211 calls in 153 files. The branch has 215 callers in 153 files, including calls to the new region helper. Its one internal tag is counted at each caller instead. This counts places in code. The tests below count actual requests for a single event. Neither measures redraws Blender schedules on its own.

| Event and test setup | Before | After |
|---|---|---|
| Turn or cancel in one view with header and two sides | Whole area | One view |
| Move to a hit with two views available | Both areas | One view |
| Cross to a different area with a hit | Both areas | One new view and one erase |
| Change pick list row | Whole area | View only, all four panes in quad view |
| Pulse shared highlight in two views | Both areas | Both views only |
| Hover a path | All 3D areas | Pointed view only |

See [the count tests](../../../tests/test_interface_cost.py). A release that changes the scene or closes a tool may need a header, Measure or another window too.

## Callers after the changes

The argument after each function is the target as written in the file. WINDOW and HEADER are the explicit region filters.

| File | Before | After | Function and target |
|---|---:|---:|---|
| blender/gear_window.py | 8 | 8 | `pick → GN` (L502), `pick_wrap → GN` (L525), `redraw → a` (L1128), `redraw → GN` (L1129), `_show_load → view` (L1329), `hover_event → a` (L1378), `hover_event → x` (L1382), `FRGEAR_OT_window_pick.invoke → context.area` (L1728) |
| blender/pick_list.py | 5 | 5 | `close → ar` (L375), `FRESING_OT_pick_from_list.invoke → WINDOW` (L483), `FRESING_OT_pick_from_list._picked → a` (L507), `FRESING_OT_pick_from_list.modal → WINDOW` (L533), `FRESING_OT_pick_from_list.modal → WINDOW` (L542) |
| blender/ui_left.py | 5 | 5 | `set_side_width → area` (L104), `squeezed_side → area` (L138), `fit_side → area` (L170), `fit_width → area` (L205), `set_width → area` (L228) |
| blender/gcode.py | 4 | 4 | `_redraw → area` (L613), `_on_frame → region` (L2106), `look_at_tool → area` (L2176), `look_back → area` (L2194) |
| blender/ops_anim_bars.py | 4 | 4 | `FRESING_OT_anim_bar_drag.invoke → context.area` (L550), `FRESING_OT_anim_bar_drag._modal → area` (L604), `FRESING_OT_anim_bar_drag._clear → ar` (L665), `FRESING_OT_anim_bar_hover.invoke → area` (L751) |
| blender/ops_gear_nodes.py | 4 | 4 | `FRGEAR_OT_strip_click.invoke → area` (L54), `FRGEAR_OT_unfold.invoke → area` (L79), `FRGEAR_OT_fold.execute → context.area` (L100), `FRGEAR_OT_strip_hover.invoke → r` (L123) |
| blender/place_popups.py | 4 | 4 | `_redraw → ar` (L356), `FRESING_OT_unlock_popup.invoke → area` (L525), `FRESING_OT_unlock_popup.modal → self._area` (L568), `FRESING_OT_lock_again.modal → ar` (L643) |
| blender/view_nav.py | 4 | 4 | `heal → area` (L168), `heal → area` (L189), `FRESING_OT_view_turn.modal → WINDOW` (L565), `FRESING_OT_view_turn._apply → WINDOW` (L590) |
| blender/drive_view.py | 1 | 3 | `_set_hover → WINDOW` (L234), `_set_hover → WINDOW` (L239), `redraw → a` (L277) |
| blender/maker_window.py | 3 | 3 | `redraw → a` (L68), `frame → area` (L270), `look_down → area` (L291) |
| blender/ops_add_drag.py | 3 | 3 | `_redraw → region` (L120), `FRESING_OT_add_drag.invoke → region` (L399), `FRESING_OT_add_drag._watch → region` (L447) |
| blender/ops_ground_drag.py | 3 | 3 | `Hold.say → self.region` (L275), `_redraw → a` (L543), `_look → a` (L710) |
| blender/ops_lead_strip.py | 3 | 3 | `_redraw_window → ar` (L39), `FRESING_OT_lead_bar_drag.modal → context.area` (L171), `FRESING_OT_lead_bar_hover.invoke → context.area` (L214) |
| blender/ops_setup.py | 2 | 3 | `redraw_all → area` (L113), `_show_tab → area` (L319), `open_window → HEADER` (L663) |
| blender/panels.py | 3 | 3 | `redraw → area` (L256), `_after_draw → region` (L656), `_after_draw → region` (L667) |
| blender/ui_header.py | 3 | 3 | `show_panel → area` (L71), `show_whole → area` (L305), `FRESING_OT_lifting_ground.execute → area` (L380) |
| blender/anim_bars.py | 2 | 2 | `show_ghost → area` (L682), `redraw_timelines → ar` (L766) |
| blender/blender_switch.py | 2 | 2 | `_tag_right → region` (L172), `redraw_bar → area` (L299) |
| blender/context_menu.py | 2 | 2 | `frame → area` (L481), `FRESING_OT_ctx_tree.execute → r` (L608) |
| blender/gear_nodes.py | 2 | 2 | `tag_redraw → a` (L636), `home → area` (L2286) |
| blender/hover.py | 1 | 2 | `move → WINDOW` (L1060), `_redraw → WINDOW` (L1106) |
| blender/lesson.py | 2 | 2 | `frame → area` (L1106), `_redraw → area` (L1244) |
| blender/lift_readout.py | 2 | 2 | `Readout.move → region` (L131), `Readout.tick → area` (L159) |
| blender/multi_window.py | 2 | 2 | `redraw → a` (L429), `frame → view` (L604) |
| blender/ops_import.py | 2 | 2 | `frame_views → area` (L121), `show_import_panel → area` (L184) |
| blender/ops_main.py | 2 | 2 | `_redraw → area` (L1184), `_redraw → area` (L1187) |
| blender/ops_tour.py | 2 | 2 | `_show_tab → area` (L414), `_redraw → area` (L575) |
| blender/ops_video.py | 2 | 2 | `FRESING_OT_brand_auto_colors.execute → context.area` (L106), `_redraw_all → region` (L385) |
| blender/own_gear_view.py | 2 | 2 | `redraw → a` (L91), `frame → view` (L240) |
| blender/pick.py | 2 | 2 | `pick_depth → a` (L282), `FRESING_OT_click_pick.invoke → a` (L412) |
| blender/soil.py | 2 | 2 | `redraw → a` (L1867), `redraw → r` (L1871) |
| pccheck/click_child.py | 2 | 2 | `measure → a` (L116), `measure → a` (L124) |
| blender/addon_guard.py | 1 | 1 | `_tick → area` (L94) |
| blender/app_colour.py | 1 | 1 | `_redraw → a` (L193) |
| blender/asset_pictures.py | 1 | 1 | `_redraw → area` (L248) |
| blender/assets_install.py | 1 | 1 | `_redraw → area` (L314) |
| blender/auto_joints.py | 1 | 1 | `redraw → area` (L896) |
| blender/cable_mark.py | 1 | 1 | `refresh → area` (L157) |
| blender/cable_run.py | 1 | 1 | `words_again.do → area` (L775) |
| blender/clash.py | 1 | 1 | `_redraw → area` (L1337) |
| blender/devices.py | 1 | 1 | `_tick → r` (L162) |
| blender/drive_dots.py | 1 | 1 | `Drives.pick → a` (L463) |
| blender/editors.py | 1 | 1 | `apply → area` (L309) |
| blender/find_in.py | 1 | 1 | `sidebar → r` (L216) |
| blender/flex.py | 1 | 1 | `_settle → area` (L3189) |
| blender/floaters.py | 1 | 1 | `_redraw → a` (L748) |
| blender/gear_pictures.py | 1 | 1 | `_redraw → area` (L409) |
| blender/highlight.py | 1 | 1 | `redraw → r` (L339) |
| blender/hub_progress.py | 1 | 1 | `redraw → area` (L139) |
| blender/joint_show.py | 1 | 1 | `_redraw → area` (L229) |
| blender/keys.py | 1 | 1 | `_redraw → area` (L246) |
| blender/lead_strip.py | 1 | 1 | `redraw → a` (L368) |
| blender/lifting_multi_sea.py | 1 | 1 | `_tick → a` (L846) |
| blender/lifting_multi_table.py | 1 | 1 | `_redraw → area` (L832) |
| blender/lifting_path.py | 1 | 1 | `_redraw → area` (L327) |
| blender/lifting_zones.py | 1 | 1 | `_redraw → area` (L67) |
| blender/linkages.py | 1 | 1 | `_settle → area` (L751) |
| blender/lock.py | 1 | 1 | `_topbar_redraw.later → area` (L507) |
| blender/make_place.py | 1 | 1 | `redraw → r` (L307) |
| blender/material_picker.py | 1 | 1 | `redraw → area` (L178) |
| blender/measure.py | 1 | 1 | `_redraw_views → area` (L67) |
| blender/modes.py | 1 | 1 | `_redraw → a` (L157) |
| blender/more_rows.py | 1 | 1 | `_made → a` (L164) |
| blender/moving_water.py | 1 | 1 | `_redraw → r` (L1951) |
| blender/multi_strip.py | 1 | 1 | `FRESING_OT_multi_strip_hover.invoke → context.area` (L635) |
| blender/online.py | 1 | 1 | `FRESING_OT_allow_online.execute → area` (L113) |
| blender/ops_assets.py | 1 | 1 | `_redraw → area` (L72) |
| blender/ops_callouts.py | 1 | 1 | `_redraw → area` (L17) |
| blender/ops_camera_moves.py | 1 | 1 | `_redraw → area` (L46) |
| blender/ops_camera_path.py | 1 | 1 | `_redraw → area` (L135) |
| blender/ops_clash.py | 1 | 1 | `_redraw → area` (L20) |
| blender/ops_copy.py | 1 | 1 | `FRESING_OT_use_setup_on._progress → area` (L398) |
| blender/ops_decals.py | 1 | 1 | `_redraw → area` (L41) |
| blender/ops_demo.py | 1 | 1 | `_redraw → area` (L395) |
| blender/ops_doublearm.py | 1 | 1 | `FRESING_OT_cnc_arm_check._pose → area` (L244) |
| blender/ops_drawn.py | 1 | 1 | `_banner_redraw → context.area` (L193) |
| blender/ops_drive_live.py | 1 | 1 | `FRESING_OT_drive_live._picture → self.area` (L453) |
| blender/ops_export_mesh.py | 1 | 1 | `_redraw → area` (L542) |
| blender/ops_floaters.py | 1 | 1 | `_redraw → area` (L14) |
| blender/ops_free_way.py | 1 | 1 | `_redraw → area` (L20) |
| blender/ops_from_project.py | 1 | 1 | `_redraw → area` (L746) |
| blender/ops_gcode.py | 1 | 1 | `FRESING_OT_cnc_rotary_check._pose → area` (L1046) |
| blender/ops_house.py | 1 | 1 | `_redraw → area` (L41) |
| blender/ops_jets.py | 1 | 1 | `_redraw → area` (L18) |
| blender/ops_lead_motions.py | 1 | 1 | `_redraw → area` (L93) |
| blender/ops_libraries.py | 1 | 1 | `_redraw → area` (L32) |
| blender/ops_library_keep.py | 1 | 1 | `_refresh → area` (L45) |
| blender/ops_lifting.py | 1 | 1 | `_redraw → area` (L29) |
| blender/ops_lifting_make.py | 1 | 1 | `_redraw → area` (L34) |
| blender/ops_liquid.py | 1 | 1 | `_redraw → area` (L17) |
| blender/ops_locations.py | 1 | 1 | `_redraw → area` (L27) |
| blender/ops_make.py | 1 | 1 | `switch → area` (L426) |
| blender/ops_maker_terrain.py | 1 | 1 | `frame_on_terrain → area` (L273) |
| blender/ops_motion.py | 1 | 1 | `_redraw → area` (L23) |
| blender/ops_panels.py | 1 | 1 | `FRESING_OT_paint_faces._redraw → area` (L526) |
| blender/ops_paths.py | 1 | 1 | `_redraw → area` (L115) |
| blender/ops_pattern.py | 1 | 1 | `redraw → a` (L54) |
| blender/ops_people.py | 1 | 1 | `_redraw → area` (L57) |
| blender/ops_print_model.py | 1 | 1 | `_redraw → area` (L37) |
| blender/ops_product_video.py | 1 | 1 | `FRESING_OT_product_video.execute → area` (L39) |
| blender/ops_real_place.py | 1 | 1 | `FRESING_OT_place_show_changes.execute → area` (L913) |
| blender/ops_review.py | 1 | 1 | `FRESING_OT_review_hover.invoke → context.area` (L735) |
| blender/ops_route.py | 1 | 1 | `_redraw → area` (L151) |
| blender/ops_rule_sets.py | 1 | 1 | `_redraw → area` (L119) |
| blender/ops_scene.py | 1 | 1 | `_redraw → area` (L18) |
| blender/ops_screen_models.py | 1 | 1 | `_redraw → area` (L21) |
| blender/ops_screen_shape.py | 1 | 1 | `_redraw → area` (L305) |
| blender/ops_screen_video.py | 1 | 1 | `FRESING_OT_screen_lighter.modal → area` (L769) |
| blender/ops_screens.py | 1 | 1 | `_redraw → area` (L33) |
| blender/ops_screens_window.py | 1 | 1 | `FRESING_OT_screen_view.execute → area` (L116) |
| blender/ops_sea.py | 1 | 1 | `_redraw → area` (L19) |
| blender/ops_server.py | 1 | 1 | `redraw → area` (L42) |
| blender/ops_setup_crane.py | 1 | 1 | `_redraw → area` (L26) |
| blender/ops_sling_tables.py | 1 | 1 | `_form_changed → area` (L390) |
| blender/ops_toolpath.py | 1 | 1 | `_redraw → area` (L20) |
| blender/ops_vehicle_supports.py | 1 | 1 | `FRESING_OT_supports_move.modal → a` (L391) |
| blender/ops_vessel_motion.py | 1 | 1 | `_redraw → area` (L15) |
| blender/ops_waycover.py | 1 | 1 | `FRESING_OT_waycover_add.modal → a` (L98) |
| blender/ops_web3d.py | 1 | 1 | `_redraw → area` (L23) |
| blender/ops_welds.py | 1 | 1 | `_redraw → area` (L205) |
| blender/ops_xviews.py | 1 | 1 | `FRESING_OT_xv_drag._apply → self.region` (L526) |
| blender/part_show.py | 1 | 1 | `_redraw → WINDOW` (L570) |
| blender/place_fetch.py | 1 | 1 | `tick → area` (L1266) |
| blender/project_lock.py | 1 | 1 | `_redraw → area` (L631) |
| blender/project_name.py | 1 | 1 | `_redraw_when_changed.again → area` (L301) |
| blender/props.py | 1 | 1 | `_redraw_views → area` (L61) |
| blender/queue.py | 1 | 1 | `_redraw → area` (L2412) |
| blender/rail_drive_view.py | 1 | 1 | `Trains.pick → a` (L352) |
| blender/render_pace.py | 1 | 1 | `_redraw → area` (L94) |
| blender/review_marks.py | 1 | 1 | `redraw → ar` (L250) |
| blender/run_dots.py | 1 | 1 | `Run.pick → a` (L300) |
| blender/sales.py | 1 | 1 | `redraw → area` (L192) |
| blender/search_window.py | 1 | 1 | `redraw_window → area` (L251) |
| blender/shore_maps.py | 1 | 1 | `_redraw → area` (L433) |
| blender/shot_proposals.py | 1 | 1 | `FRESING_OT_shot_light.execute → area` (L876) |
| blender/side_look.py | 1 | 1 | `_redraw → r` (L430) |
| blender/toolbox_inbox.py | 1 | 1 | `redraw → area` (L403) |
| blender/tour.py | 1 | 1 | `show_in_ui → area` (L1597) |
| blender/tour_sets/crane.py | 1 | 1 | `_finish_view_on → area` (L1410) |
| blender/tree.py | 1 | 1 | `on_index_changed → area` (L450) |
| blender/ui_lifting_multi.py | 1 | 1 | `_look_later.tick → area` (L69) |
| blender/units_choice.py | 1 | 1 | `redraw → area` (L273) |
| blender/updates.py | 1 | 1 | `_redraw → area` (L130) |
| blender/video.py | 1 | 1 | `look_later.run → area` (L121) |
| blender/web3d_around.py | 1 | 1 | `_finish_time → area` (L790) |
| blender/weld_symbols.py | 1 | 1 | `redraw → area` (L293) |
| blender/welds.py | 1 | 1 | `_changed → area` (L71) |
| blender/winch_sea.py | 1 | 1 | `_tick → a` (L916) |
| blender/workspaces.py | 1 | 1 | `_redraw → area` (L452) |
| blender/xview_client.py | 1 | 1 | `_redraw_bar → a` (L290) |
| blender/xviews.py | 1 | 1 | `redraw → a` (L1402) |
| pccheck/lines/app.py | 1 | 1 | `app_switch.draw_once → area` (L3517) |
| pccheck/lines/workspaces.py | 1 | 1 | `panel_side_look → region` (L446) |
