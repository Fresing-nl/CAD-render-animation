# 0788 – the speed checks among the tests

114 checks in 85 test files compare a measured time with a limit below 30 s (found by reading the code, `tasks/0788/scripts/speed.py` on the branch; 40 more only stop a test that hangs and stay where they are).
**steady** = already measured on processor time and the yardstick of `tests/steady.py`; **clock** = plain wall-clock time: goes red when other tests run beside it.
Red = how often it was red in the runs of 11 – 21 Dec.

| Test file | Check | Measured by | Limit in the code | Red |
| --- | --- | --- | --- | ---: |
| `test_lifting_path_app.py` | `test_drag_is_no_slower_with_the_plan` | steady | `live <= t_all / LP.LIVE_EVERY + 5` | 98 |
| `test_drum_side_0409_independent.py` | `test_wind_speed_ten_layers_twenty_turns` | steady | `steady.scaled(took, y) < 1.5` | 33 |
| `test_lead_dropdown.py` | `test_the_menu_draws_fast_with_many_lead_motions_and_reads_only` | steady | `ms < 5.0` | 22 |
| `test_lifting_multi_break.py` | `test_the_share_bars` | clock | `per < 1.0; per < 1.0` | 1 |
| `test_app_search.py` | `test_speed` | clock | `build < 2.0` |  |
| `test_asset_picker.py` | `test_the_window_draws_every_tab_with_many_items` | clock | `time.perf_counter() - t0 < 2.0` |  |
| `test_assets_bring.py` | `test_one_copy_per_id_and_version_answered_from_memory` | clock | `per < 0.002` |  |
| `test_backups_blender.py` | `test_a_manual_save_restarts_the_clock` | clock | `time.time() - backups._S["since"] < 5` |  |
| `test_cable_lay_0374_independent.py` | `test_a_spline_or_coil_is_read_as_short_bends_that_keep_to_the_cable` | clock | `took < 15.0` |  |
| `test_ci_precheck_0464.py` | `test_big_changed_files_are_judged_fast` | clock | `time.perf_counter() - t < 5.0` |  |
| `test_clash_pool.py` | `test_stop_ends_the_helpers_at_once` | clock | `time.monotonic() - t1 < 2.0` |  |
| `test_clash_pool.py` | `test_stop_during_a_check_ends_its_helpers` | clock | `time.monotonic() - t0 < 1.0` |  |
| `test_crash_hunt_small_0684.py` | `test_picture_helper_is_killed_with_the_app_and_ends_when_its_parent_is_gone` | clock | `time.monotonic() - t0 < 15` |  |
| `test_demo_cancel.py` | `test_make_it_waits_until_nothing_of_the_last_build_runs` | clock | `time.time() - t0 < 15` |  |
| `test_demo_cancel.py` | `test_make_it_after_cancel_waits_for_the_stop_and_goes_on` | clock | `time.time() - t0 < 15` |  |
| `test_demo_cancel.py` | `test_cancel_stops_a_build_that_does_not_stop_by_itself` | clock | `time.time() - t0 < 15` |  |
| `test_demo_cancel.py` | `test_without_the_buttons_watcher_the_timer_stops_and_wraps_up` | clock | `time.time() - t0 < 20` |  |
| `test_dxf_read.py` | `test_a_big_drawing_reads_quickly` | clock | `took < 5.0` |  |
| `test_film_piece.py` | `test_a_real_measurement_is_quick` | clock | `time.time() - t0 < 0.5` |  |
| `test_flex.py` | `test_a_built_animation_shows_every_frame` | clock | `took < 15.0` |  |
| `test_gcode_core.py` | `test_a_long_program_reads_quickly` | clock | `dt < 15.0` |  |
| `test_highlight.py` | `test_the_time_a_redraw_takes_stays_small` | clock | `each < limit` |  |
| `test_house_snow.py` | `test_open_sky_is_fast_and_right` | clock | `seconds < 5.0` |  |
| `test_hover.py` | `test_time_per_move_on_the_crane` | clock | `ms < 15` |  |
| `test_hover.py` | `test_point_time_per_move_on_the_crane` | clock | `ms < 15` |  |
| `test_importer.py` | `test_helpers_stop_when_the_reader_is_killed` | clock | `time.time() - t0 < 10` |  |
| `test_joint_batch_size.py` | `test_400_joints_in_one_batch` | clock | `dt < LIMIT_S` |  |
| `test_joint_own_chain.py` | `test_a_joint_on_a_25k_scene_touches_only_its_chain` | clock | `fast < one_whole` |  |
| `test_lead_motions_compose.py` | `test_a_loop_is_refused_with_words_and_never_hangs` | clock | `time.perf_counter() - t < 5` |  |
| `test_lifting_make.py` | `test_picture_is_a_png` | clock | `took < 10.0` |  |
| `test_lifting_multi_table.py` | `test_the_share_bars_read_in_well_under_a_millisecond` | clock | `per < 1.0` |  |
| `test_lifting_own_independent.py` | `test_two_hundred_frames_at_once_take_about_two_hundred_times_one` | clock | `t200 < 5.0` |  |
| `test_lifting_rigging.py` | `test_the_rope_runs_in_its_falls_and_a_hook_move_is_quick` | clock | `t_move < 0.2` |  |
| `test_lifting_wrap.py` | `test_the_wrap_is_quick` | clock | `best < 2.0` |  |
| `test_lifting_wrap_spreader.py` | `test_two_slings_on_a_pipe_under_a_spreader_in_well_under_a_second` | clock | `s < 1.0` |  |
| `test_liquid_independent.py` | `test_killed_helper_raises_helper_error_quickly_and_frees_memory` | clock | `time.time() - t0 < 10` |  |
| `test_locations.py` | `test_an_unreachable_folder_is_never_waited_for` | clock | `time.monotonic() - t0 < 0.4` |  |
| `test_locations_blender.py` | `test_an_unreachable_folder_does_not_slow_the_start` | clock | `took < 0.5` |  |
| `test_locations_independent.py` | `test_reach_never_blocks_and_takes_a_late_answer` | clock | `time.monotonic() - t0 < 0.1` |  |
| `test_locations_independent.py` | `test_the_approved_folder_is_never_waited_for` | clock | `time.monotonic() - t0 < 0.5` |  |
| `test_locations_independent.py` | `test_items_of_an_unreachable_folder_are_left_out_quickly` | clock | `time.monotonic() - t0 < 1.0` |  |
| `test_maker_simple.py` | `test_the_simple_page_draws_in_every_state` | clock | `time.perf_counter() - t0 < 0.05` |  |
| `test_mesh_import_fixes.py` | `run_job` | clock | `time.time() - t0 < timeout` |  |
| `test_mesh_independent.py` | `test_node_in_two_parents_and_a_cycle_do_not_hang` | clock | `time.time() - t0 < 10` |  |
| `test_mesh_independent.py` | `test_huge_count_in_an_accessor_with_a_buffer_view_is_refused_fast` | clock | `time.time() - t0 < 5` |  |
| `test_mesh_independent.py` | `run_job` | clock | `time.time() - t0 < timeout` |  |
| `test_mesh_independent.py` | `test_cancel_while_running_removes_its_folder` | clock | `time.time() - t0 < 20` |  |
| `test_mesh_reader.py` | `run_job` | clock | `time.time() - t0 < timeout` |  |
| `test_panel_cache.py` | `test_hidden_in_use_makes_no_whole_scene_pass` | clock | `(time.perf_counter() - t0) / 20 < 0.05` |  |
| `test_part_types.py` | `test_speed_on_a_big_model` | clock | `time.perf_counter() - t < 3.0` |  |
| `test_paths_core.py` | `test_touching_arcs_in_different_planes` | clock | `time.perf_counter() - t0 < 0.5` |  |
| `test_paths_core.py` | `test_read_what_is_no_line_or_arc` | clock | `took < 15.0` |  |
| `test_paths_independent.py` | `test_250_frames_of_12_wheels_take_no_time` | clock | `best < 1.0` |  |
| `test_phase2.py` | `test_big_groups_match_fast` | clock | `time.time() - t0 < 3.0` |  |
| `test_plan_terrain_0701.py` | `test_a_dxf_over_the_cap_is_refused_in_one_sentence` | clock | `took < 10.0` |  |
| `test_plan_terrain_0701.py` | `test_an_array_of_empty_blocks_is_refused_too` | clock | `time.perf_counter() - t0 < 10.0` |  |
| `test_queue_safety.py` | `wait_status` | clock | `time.time() - t0 < seconds` |  |
| `test_review_things_stress.py` | `test_part_ids_go_through_a_model_update` | clock | `time.process_time() - t0 < 20` |  |
| `test_roads_breakers.py` | `test_one_km_road_add_drag_remove_times` | clock | `t_add < 3.0; t_drag < 3.0; t_rem < 3.0` |  |
| `test_rule_sets.py` | `test_sorting_cost_of_the_changed_check` | clock | `(time.perf_counter() - t) / 200 < 0.005` |  |
| `test_screens_0579f.py` | `test_the_shape_drawing_looks_the_screen_up_on_its_part` | clock | `(time.perf_counter() - t) / 100 < 0.002` |  |
| `test_shape_hints.py` | `test_speed` | clock | `(time.perf_counter() - t0) / 50 < 0.02` |  |
| `test_step_meta.py` | `test_file_without_names_is_skipped_quickly` | clock | `time.perf_counter() - t < 1.0` |  |
| `test_step_meta.py` | `test_import_job_reads_names` | clock | `time.time() < deadline` |  |
| `test_terrain.py` | `test_dab_costs_stay_small` | clock | `best < 0.05` |  |
| `test_terrain_save_breakers.py` | `test_a_260_m_site_adds_at_most_3_mb_and_saves_fast` | clock | `took < 5.0` |  |
| `test_toolbox_forward.py` | `test_the_popup_and_the_side_panel_draw_the_same_rows_and_import_now_imports` | clock | `time.time() < deadline` |  |
| `test_travel_check.py` | `test_nothing_from_a_library_no_question_and_no_delay` | clock | `secs < 0.5` |  |
| `test_units.py` | `test_speed_is_far_below_a_redraw` | clock | `best_show < 10` |  |
| `test_update_window.py` | `test_0662_a_whole_update_with_its_window_file_end_to_end` | clock | `p["restarted"] <= time.time()` |  |
| `test_updates.py` | `_wait_for` | clock | `time.time() < end` |  |
| `test_updates.py` | `_fake_blender_process` | clock | `time.time() < end` |  |
| `test_usage_blender.py` | `test_counting_costs_next_to_nothing_per_click` | clock | `rec < 0.002` |  |
| `test_weather_fx.py` | `test_apply_again_is_cheap_and_keeps_the_objects` | clock | `time.perf_counter() - t < 0.02` |  |
| `test_weather_independent.py` | `test_dragging_a_weather_slider_stays_quick` | clock | `per < 0.5` |  |
| `test_weld_pool.py` | `test_a_hanging_helper_with_big_jobs_does_not_stop_the_master` | clock | `time.perf_counter() - t0 < 20` |  |
| `test_welds_independent.py` | `test_big_parts` | clock | `time.perf_counter() - t0 < 10.0` |  |
| `test_workshop.py` | `test_a_door_touches_three_parts_and_a_corner_is_quick` | clock | `best < 0.05` |  |
| `test_workshop.py` | `test_values_that_do_not_fit_are_named_and_built_with_a_safe_value` | clock | `time.perf_counter() - t < 0.5` |  |
| `test_workshop_0624.py` | `test_speed` | clock | `full < 2.0; one < 0.5` |  |
| `test_workshop_independent.py` | `test_small_and_big_wall_counts` | clock | `took < 20` |  |
| `test_workshop_independent.py` | `test_finding_lamps_without_end` | clock | `took < 0.5` |  |
| `test_workshop_runway.py` | `test_plan_and_check_are_quick` | clock | `(time.perf_counter() - t0) / 10 < 0.05` |  |
| `test_workshop_site.py` | `test_fit_level_balances_cut_and_fill_and_the_ground_follows` | clock | `took < 3.0` |  |
| `test_workshop_trace.py` | `test_the_study_plan_gives_seven_of_seven_walls_and_every_door` | clock | `took < 0.5` |  |
| `test_workshop_trace.py` | `test_many_lines_are_still_quick` | clock | `took < 5.0; (time.perf_counter() - t) / 50 < 0.02` |  |
| `test_workspaces.py` | `test_holding_the_lock_costs_little_on_a_big_model` | clock | `ms < 15` |  |
| `test_cable_lay_0374_independent.py` | `test_4500_moments_of_a_flat_gutter_lowered_to_the_seabed_take_well_under_2_s` | steady | `steady.scaled(took, y) < 1.2` |  |
| `test_cable_lay_0374_independent.py` | `test_4500_moments_of_a_tilted_gutter_beside_the_lay_are_fast_too` | steady | `steady.scaled(took, y) < 1.2` |  |
| `test_cable_sea_side_0408_independent.py` | `test_4500_moments_of_a_tipping_gutter_are_fast` | steady | `steady.scaled(took, y) < 1.5` |  |
| `test_cable_sea_side_0408_independent.py` | `test_a_spline_with_20_um_noise_reads_within_2_5_mm` | steady | `took < 15.0` |  |
| `test_cable_sea_side_0408_independent.py` | `test_a_coil_from_a_faceted_tube_with_rings_every_3_cm_reads` | steady | `took < 15.0` |  |
| `test_catenary_current.py` | `test_timing_build_and_live` | steady | `cur - still < 4.0; live < 0.15` |  |
| `test_cut_normals.py` | `test_twenty_thousand_triangles_are_quick` | steady | `best < 0.25` |  |
| `test_drum_side_0409_independent.py` | `test_many_layers_touch_and_wind_fast` | steady | `steady.scaled(took, y) < 2.0` |  |
| `test_flex_core.py` | `test_speed` | steady | `t5000 <= 15.0; tframes <= 15.0` |  |
| `test_flex_fit.py` | `test_fast_enough_for_a_fine_hose` | steady | `best < 0.3` |  |
| `test_hide_viewport.py` | `test_hide_does_not_search_the_file_for_every_part` | steady | `hide - flags < 0.25 * search` |  |
| `test_lightmap.py` | `test_unwrap_200k_triangles_fast` | steady | `dt < 5.0; dt2 < 5.0` |  |
| `test_material_picker.py` | `test_window_draws_quickly_with_every_material` | steady | `each < 0.02` |  |
| `test_mesh_faces.py` | `test_speed_100k` | steady | `dt < 2.0` |  |
| `test_mesh_faces.py` | `test_speed_isolated_triangles` | steady | `dt < 4.0` |  |
| `test_mesh_faces.py` | `test_speed_1m` | steady | `dt < 10.0` |  |
| `test_mesh_faces.py` | `test_speed_1m_height_field` | steady | `dt < 10.0` |  |
| `test_mesh_import_fixes.py` | `test_update_of_1500_mesh_parts_is_quick` | steady | `t_update < 2.0 * t_import + 2.0` |  |
| `test_motion_fixes.py` | `test_plan_of_260_parts_is_quick` | steady | `took < 0.5` |  |
| `test_paths_core.py` | `test_frames_are_fast` | steady | `t_many < 6.0 * t_few + 0.02` |  |
| `test_paths_core.py` | `test_read_a_300_m_route_with_15_arcs` | steady | `took < 5.0` |  |
| `test_paths_core.py` | `test_centreline_of_a_300_m_cable` | steady | `took_read < 10.0` |  |
| `test_scatter_breakers.py` | `test_a_whole_260_m_site_is_worked_out_quickly` | steady | `took < 1.5; took < 0.2` |  |
| `test_screen_models.py` | `test_adding_and_resizing_on_a_big_file_touches_only_its_own` | steady | `add < 4.0; second < 2.0; size < 2.0` |  |
| `test_screens.py` | `test_a_screen_touches_only_its_own_objects` | steady | `add < 2.0; sync < 0.5` |  |
| `test_tagged.py` | `test_one_walk_serves_every_hook` | steady | `steady.scaled(took, y) / 50 < 0.05` |  |
| `test_tour_clash.py` | `test_tour_set_has_no_clash` | steady | `took < SET_SECONDS` |  |
