# Task 0677 – every guide picture: retake / check / keep

Made by `tasks/0677/table.py` (14 Dec 2026, app 0.2.523). "retaken now" = `tools/guide_screens.py` panels mode run on the 4-core web machine (Linux, xvfb, real Blender 5.2.3), compared pixel by pixel with `tasks/0677/compare.py`.

| kind | retake | check | keep |
| --- | --- | --- | --- |
| side panel | 11 | 71 | 14 |
| window | 57 | 0 | 13 |
| 3D view | 11 | 2 | 0 |
| render | 0 | 0 | 55 |

## retake

| picture | kind | taken at | used in | why |
| --- | --- | --- | --- | --- |
| view_clash.png | 3D view | 0.2.273 | 110-animation | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| view_hover.png | 3D view | 0.2.200 | 090-motion/000-motion | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| view_joint_shown.png | 3D view | 0.2.374 | 090-motion/000-motion | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| view_joints.png | 3D view | 0.2.200 | 090-motion/000-motion | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| view_part_show_looks.png | 3D view | 0.2.389 | 020-start-here | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| view_rotary.png | 3D view | 0.2.205 | 090-motion/140-cnc | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| view_toolchange_arm.png | 3D view | 0.2.205 | 090-motion/160-tool-changes | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| view_toolchange_atc.png | 3D view | 0.2.213 | 090-motion/160-tool-changes | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| view_toolchange_hand.png | 3D view | 0.2.213 | 090-motion/160-tool-changes | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| view_toolpath.png | 3D view | 0.2.193 | 090-motion/130-milling | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| view_waycover.png | 3D view | 0.2.273 | 090-motion/040-way-covers | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| panel_2_structure.png | side panel | 0.2.440 | 070-structure | retaken now: 20% of pixels differ (399x927 -> 399x920) |
| panel_4_flex_chain.png | side panel | 0.2.286 | 090-motion/050-hoses | taken before 0.2.440: the side panel's look (0481a: bars, shaded rows, green line) |
| panel_5_scene.png | side panel | 0.2.440 | 100-scene/010-light-look | retaken now: 38% of pixels differ (399x940 -> 399x1047) |
| panel_5_surroundings.png | side panel | 0.2.440 | 100-scene/030-surroundings | retaken now: 38% of pixels differ (399x1262 -> 399x1369) |
| panel_6_lead_step.png | side panel | 0.2.323 | 110-animation | taken before 0.2.440: the side panel's look (0481a: bars, shaded rows, green line) |
| panel_7_queue.png | side panel | 0.2.440 | 120-queue | retaken now: 24% of pixels differ (399x997 -> 399x827) |
| panel_top_workspace.png | side panel | 0.2.150 | 010-layout | taken before 0.2.440: the side panel's look (0481a: bars, shaded rows, green line) |
| panel_update.png | side panel | 0.2.150 | 050-start | taken before 0.2.440: the side panel's look (0481a: bars, shaded rows, green line) |
| panel_update_done.png | side panel | 0.2.150 | 050-start | taken before 0.2.440: the side panel's look (0481a: bars, shaded rows, green line) |
| sidebar_sections.png | side panel | 0.2.440 | 010-layout | retaken now: 19% of pixels differ (399x800 -> 399x846) |
| step_bars.png | side panel | 0.2.389 | 110-animation | taken before 0.2.440: the side panel's look (0481a: bars, shaded rows, green line) |
| app_after_import.png | window | 0.2.200 | 010-layout | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| backups_window.png | window | 0.2.213 | 020-start-here | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| dialog_8_make_crane.png | window | 0.2.213 | 130-lifting | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| first_setup_company.png | window | 0.2.311 | 020-start-here | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| first_setup_done.png | window | 0.2.311 | 020-start-here | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| first_setup_hub.png | window | 0.2.311 | 020-start-here | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| first_setup_pc.png | window | 0.2.311 | 020-start-here | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| first_setup_welcome.png | window | 0.2.311 | 020-start-here | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| form_workspace_save.png | window | 0.2.213 | 020-start-here | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| gear_window.png | window | 0.2.402 | 130-lifting | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| help_menu.png | window | 0.2.150 | 010-layout | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| hub_card_progress.png | window | 0.2.211 | 140-tour | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| hub_card_ready.png | window | 0.2.211 | 140-tour | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| learn_question.png | window | 0.2.158 | 040-usage | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| learn_window.png | window | 0.2.340 | 030-learn | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| learning_list.png | window | 0.2.213 | 040-usage | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| left_hub.png | window | 0.2.194 | 030-learn | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| left_panel.png | window | 0.2.194 | 010-layout | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| lifting_plan_dxf.png | window | 0.2.293 | 130-lifting | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| lifting_plan_gear.png | window | 0.2.422 | 130-lifting | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| lifting_plan_sheet.png | window | 0.2.304 | 130-lifting | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| make_strip_narrow.png | window | 0.2.220 | 010-layout | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| make_strip_wide.png | window | 0.2.220 | 010-layout | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| material_picker.png | window | 0.2.293 | 080-looks | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| measure_menu.png | window | 0.2.286 | 090-motion/120-measure | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| quiet_header.png | window | 0.2.181 | 020-start-here | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| quiet_menus.png | window | 0.2.261 | 020-start-here | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| quiet_splash.png | window | 0.2.181 | 020-start-here | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| render_view_window.png | window | 0.2.333 | 010-layout | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| search_window.png | window | 0.2.422 | 020-start-here | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| settings_about.png | window | 0.2.359 | 020-start-here | tab strip says "Colours"; since 0.2.513 (0549b) it is "Look" |
| settings_assets.png | window | 0.2.359 | 020-start-here | tab strip says "Colours"; since 0.2.513 (0549b) it is "Look" |
| settings_backups.png | window | 0.2.359 | 020-start-here | tab strip says "Colours"; since 0.2.513 (0549b) it is "Look" |
| settings_colours.png | window | 0.2.389 | 020-start-here | tab strip says "Colours"; since 0.2.513 (0549b) it is "Look" |
| settings_exports.png | window | 0.2.359 | 020-start-here | tab strip says "Colours"; since 0.2.513 (0549b) it is "Look" |
| settings_general.png | window | 0.2.359 | 020-start-here | tab strip says "Colours"; since 0.2.513 (0549b) it is "Look" |
| settings_keys.png | window | 0.2.359 | 020-start-here | tab strip says "Colours"; since 0.2.513 (0549b) it is "Look" |
| settings_keys_changed.png | window | 0.2.359 | 020-start-here | tab strip says "Colours"; since 0.2.513 (0549b) it is "Look" |
| settings_lessons.png | window | 0.2.359 | 020-start-here | tab strip says "Colours"; since 0.2.513 (0549b) it is "Look" |
| settings_libraries.png | window | 0.2.374 | 020-start-here | tab strip says "Colours"; since 0.2.513 (0549b) it is "Look" |
| settings_locations.png | window | 0.2.359 | 020-start-here | tab strip says "Colours"; since 0.2.513 (0549b) it is "Look" |
| settings_panel.png | window | 0.2.359 | 020-start-here | tab strip says "Colours"; since 0.2.513 (0549b) it is "Look" |
| settings_part_show.png | window | 0.2.389 | 020-start-here | tab strip says "Colours"; since 0.2.513 (0549b) it is "Look" |
| settings_updates.png | window | 0.2.359 | 020-start-here | tab strip says "Colours"; since 0.2.513 (0549b) it is "Look" |
| setup_crane_chart.png | window | 0.2.156 | 130-lifting | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| setup_crane_luff.png | window | 0.2.156 | 130-lifting | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| setup_crane_masses.png | window | 0.2.156 | 130-lifting | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| setup_crane_other.png | window | 0.2.156 | 130-lifting | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| setup_window.png | window | 0.2.150 | 010-layout | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| usage_bar.png | window | 0.2.202 | 040-usage | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| usage_window.png | window | 0.2.359 | 040-usage | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| use_new_looks.png | window | 0.2.357 | 020-start-here | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| web3d_motions.png | window | 0.2.238 | 100-scene/210-web3d | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| window_import_options.png | window | 0.2.324 | 060-import | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| window_import_settings.png | window | 0.2.310 | 060-import | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| workspace_stars.png | window | 0.2.237 | 010-layout | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |
| xviews_window.png | window | 0.2.374 | 090-motion/100-exploded-views | taken before 0.2.440 – side / left panel and header look of that time (0481a, 0519, 0553b, 0564 later) |

## check

| picture | kind | taken at | used in | why |
| --- | --- | --- | --- | --- |
| view_find_in.png | 3D view | 0.2.470 | 020-start-here | before the header's level row (0.2.481, 0553b) – retake if the header shows |
| view_right_click.png | 3D view | 0.2.470 | 020-start-here | before the header's level row (0.2.481, 0553b) – retake if the header shows |
| lead_bars.png | side panel | 0.2.469 | 090-motion/110-lead-motions | taken at 0.2.440 or later in another mode – not retaken here |
| panel_2_cleanup.png | side panel | 0.2.440 | 070-structure | taken at 0.2.440 or later in another mode – not retaken here |
| panel_2_place.png | side panel | 0.2.440 | 070-structure | taken at 0.2.440 or later in another mode – not retaken here |
| panel_2_visibility.png | side panel | 0.2.440 | 070-structure | taken at 0.2.440 or later in another mode – not retaken here |
| panel_3_cutaway.png | side panel | 0.2.440 | 080-looks | taken at 0.2.440 or later in another mode – not retaken here |
| panel_3_decals.png | side panel | 0.2.440 | 080-looks | taken at 0.2.440 or later in another mode – not retaken here |
| panel_3_faces.png | side panel | 0.2.440 | 080-looks | taken at 0.2.440 or later in another mode – not retaken here |
| panel_3_find.png | side panel | 0.2.440 | 080-looks | taken at 0.2.440 or later in another mode – not retaken here |
| panel_3_rules.png | side panel | 0.2.440 | 080-looks | taken at 0.2.440 or later in another mode – not retaken here |
| panel_3_schemes.png | side panel | 0.2.440 | 080-looks | taken at 0.2.440 or later in another mode – not retaken here |
| panel_3_welds.png | side panel | 0.2.440 | 080-looks | taken at 0.2.440 or later in another mode – not retaken here |
| panel_3_welds_cad.png | side panel | 0.2.440 | 080-looks | taken at 0.2.440 or later in another mode – not retaken here |
| panel_3_xray.png | side panel | 0.2.440 | 080-looks | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_air.png | side panel | 0.2.440 | 090-motion/140-cnc | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_chips.png | side panel | 0.2.440 | 090-motion/130-milling | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_cnc.png | side panel | 0.2.440 | 090-motion/140-cnc | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_coolant.png | side panel | 0.2.440 | 090-motion/130-milling | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_coupling.png | side panel | 0.2.440 | 090-motion/010-couplings | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_cylinders.png | side panel | 0.2.440 | 090-motion/020-cylinders | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_flex.png | side panel | 0.2.440 | 090-motion/050-hoses | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_flex_empty.png | side panel | 0.2.440 | 090-motion/050-hoses | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_milling.png | side panel | 0.2.440 | 090-motion/130-milling | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_motion.png | side panel | 0.2.440 | 090-motion/000-motion | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_motion_start.png | side panel | 0.2.440 | 090-motion/000-motion | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_poses.png | side panel | 0.2.440 | 090-motion/090-poses | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_rotary.png | side panel | 0.2.440 | 090-motion/140-cnc | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_toolchange_arm.png | side panel | 0.2.440 | 090-motion/160-tool-changes | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_toolchange_atc.png | side panel | 0.2.440 | 090-motion/160-tool-changes | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_toolchange_manual.png | side panel | 0.2.440 | 090-motion/160-tool-changes | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_toolpath.png | side panel | 0.2.440 | 090-motion/130-milling | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_tools.png | side panel | 0.2.440 | 090-motion/150-tools | taken at 0.2.440 or later in another mode – not retaken here |
| panel_4_waycover.png | side panel | 0.2.440 | 090-motion/040-way-covers | taken at 0.2.440 or later in another mode – not retaken here |
| panel_5_camera.png | side panel | 0.2.440 | 100-scene/170-camera | taken at 0.2.440 or later in another mode – not retaken here |
| panel_5_house.png | side panel | 0.2.440 | 100-scene/160-house | taken at 0.2.440 or later in another mode – not retaken here |
| panel_5_output.png | side panel | 0.2.440 | 100-scene/190-image-size | taken at 0.2.440 or later in another mode – not retaken here |
| panel_5_props.png | side panel | 0.2.440 | 100-scene/140-props | taken at 0.2.440 or later in another mode – not retaken here |
| panel_5_screens.png | side panel | 0.2.517 | 100-scene/140-props | taken at 0.2.440 or later in another mode – not retaken here |
| panel_5_shots.png | side panel | 0.2.440 | 100-scene/180-saved-scenes | taken at 0.2.440 or later in another mode – not retaken here |
| panel_5_turntable.png | side panel | 0.2.440 | 100-scene/200-turntable | taken at 0.2.440 or later in another mode – not retaken here |
| panel_5_vessel_motion.png | side panel | 0.2.440 | 100-scene/120-vessel-motion | taken at 0.2.440 or later in another mode – not retaken here |
| panel_5_vessel_work.png | side panel | 0.2.469 | 100-scene/130-vessel-work | taken at 0.2.440 or later in another mode – not retaken here |
| panel_5_weather.png | side panel | 0.2.440 | 100-scene/110-weather | taken at 0.2.440 or later in another mode – not retaken here |
| panel_5_web3d.png | side panel | 0.2.440 | 100-scene/210-web3d | taken at 0.2.440 or later in another mode – not retaken here |
| panel_6_brand.png | side panel | 0.2.440 | 110-animation | taken at 0.2.440 or later in another mode – not retaken here |
| panel_6_cards.png | side panel | 0.2.440 | 110-animation | taken at 0.2.440 or later in another mode – not retaken here |
| panel_6_clash.png | side panel | 0.2.440 | 110-animation | taken at 0.2.440 or later in another mode – not retaken here |
| panel_6_finishing.png | side panel | 0.2.440 | 110-animation | taken at 0.2.440 or later in another mode – not retaken here |
| panel_6_gcode.png | side panel | 0.2.440 | 110-animation | taken at 0.2.440 or later in another mode – not retaken here |
| panel_6_gcode_air.png | side panel | 0.2.440 | 110-animation | taken at 0.2.440 or later in another mode – not retaken here |
| panel_6_gcode_coolant.png | side panel | 0.2.440 | 090-motion/130-milling | taken at 0.2.440 or later in another mode – not retaken here |
| panel_6_gcode_toolchange.png | side panel | 0.2.440 | 090-motion/160-tool-changes | taken at 0.2.440 or later in another mode – not retaken here |
| panel_6_labels.png | side panel | 0.2.440 | 110-animation | taken at 0.2.440 or later in another mode – not retaken here |
| panel_6_music.png | side panel | 0.2.440 | 110-animation | taken at 0.2.440 or later in another mode – not retaken here |
| panel_6_people.png | side panel | 0.2.440 | 110-animation | taken at 0.2.440 or later in another mode – not retaken here |
| panel_6_trails.png | side panel | 0.2.440 | 110-animation | taken at 0.2.440 or later in another mode – not retaken here |
| panel_6_watermark.png | side panel | 0.2.440 | 110-animation | taken at 0.2.440 or later in another mode – not retaken here |
| panel_8_lifting.png | side panel | 0.2.440 | 130-lifting | taken at 0.2.440 or later in another mode – not retaken here |
| panel_8_lifting_equipment.png | side panel | 0.2.440 | 130-lifting | taken at 0.2.440 or later in another mode – not retaken here |
| panel_8_lifting_hook.png | side panel | 0.2.440 | 130-lifting | taken at 0.2.440 or later in another mode – not retaken here |
| panel_8_lifting_load.png | side panel | 0.2.440 | 130-lifting | taken at 0.2.440 or later in another mode – not retaken here |
| panel_8_lifting_path.png | side panel | 0.2.440 | 130-lifting | taken at 0.2.440 or later in another mode – not retaken here |
| panel_8_lifting_plan.png | side panel | 0.2.440 | 130-lifting | taken at 0.2.440 or later in another mode – not retaken here |
| panel_8_lifting_rigging.png | side panel | 0.2.440 | 130-lifting | taken at 0.2.440 or later in another mode – not retaken here |
| panel_8_lifting_zones.png | side panel | 0.2.440 | 130-lifting | taken at 0.2.440 or later in another mode – not retaken here |
| panel_cable_sea.png | side panel | 0.2.440 | 090-motion/060-cables | taken at 0.2.440 or later in another mode – not retaken here |
| panel_cables.png | side panel | 0.2.440 | 090-motion/060-cables | taken at 0.2.440 or later in another mode – not retaken here |
| panel_spools.png | side panel | 0.2.440 | 090-motion/070-drums | taken at 0.2.440 or later in another mode – not retaken here |
| panel_top_make.png | side panel | 0.2.440 | 010-layout | taken at 0.2.440 or later in another mode – not retaken here |
| panel_tour.png | side panel | 0.2.440 | 140-tour | taken at 0.2.440 or later in another mode – not retaken here |
| panel_tracks.png | side panel | 0.2.440 | 090-motion/080-tracks | taken at 0.2.440 or later in another mode – not retaken here |
| pick_row.png | side panel | 0.2.469 | 070-structure | taken at 0.2.440 or later in another mode – not retaken here |

## keep

air_blast.jpg (201), blender_switch.png (474), carbon.jpg (232), coolant.jpg (201), coolant_liquid.jpg (258), cutaway.jpg (200), decals.jpg (200), demo_overview.jpg (184), finishes_sheet.jpg (220), first_setup_work.png (474), gear_wrap.png (492), gear_wrap_crop.jpg (492), instructions_step.png (469), lead_motions_editor.png (469), lead_motions_menu.png (493), lesson_lay.jpg (517), lesson_show_me.jpg (182), lifting_marks_camera.png (361), look_fresing_light.png (492), looks.jpg (200), maker_doors.jpg (492), maker_plan.png (449), maker_scale.png (449), maker_terrain.png (466), maker_terrain_map.png (466), maker_workshop_inside.jpg (469), maker_workshop_outside.jpg (469), maker_workshop_rooms.png (469), maker_workshop_simple.png (469), material_sheet.jpg (232), milling_marks.jpg (201), own_gear_use.jpg (474), own_gear_use_crop.jpg (474), own_gear_window.png (463), panel_1_import.png (440), panel_1_import_start.png (440), panel_1_imported_models.png (440), panel_3_looks.png (440), panel_3_rule_sets.png (440), panel_6_animation.png (440), panel_6_back_to_cad.png (440), panel_6_camera_path.png (440), panel_6_camera_ride.png (440), panel_6_fade.png (440), panel_6_motor.png (440), panel_6_product_video.png (440), panel_6_sequence.png (440), panel_top_tabs.png (440), people_meet.jpg (200), props_lineup.jpg (122), props_people.jpg (122), render_crane.jpg (200), rust.jpg (232), screens.jpg (512), screens_ready.jpg (517), screens_shape.jpg (517), steps_together.jpg (374), steps_together_crop.png (374), toolchange_person.jpg (193), toolchange_person_trolley.jpg (193), tools.jpg (34), view_cables_looks.jpg (216), view_cables_luffed.jpg (216), view_cables_rope.jpg (216), view_cables_served.jpg (123), view_cables_winch.jpg (216), view_chain_types.jpg (213), view_drawn_cable.jpg (216), view_drawn_hose.jpg (210), view_flex_avoid.jpg (220), view_flex_before_after.jpg (210), view_flex_chains.jpg (213), view_flex_kinds.jpg (210), view_sea_cutaway.jpg (99), view_spools.jpg (216), view_spools_full.jpg (310), view_tracks.jpg (99), web3d_phone.jpg (139), welds.jpg (220), xviews_drag.png (374), xviews_inside.jpg (374), xviews_trails.jpg (446)
