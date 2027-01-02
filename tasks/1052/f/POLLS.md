# What needs a model?

Checked the original 1041f branch for Blender polls using model_count, machine_count, model roots, _has_model, _scene_ok and surroundings_first, including inherited polls. The rows group buttons that use the same test. Workspace, Client view, read-only, selection and running-job restrictions still apply.

| File in blender/ and original check | Needs an import? | What it uses now |
| --- | --- | --- |
| ui_top, surroundings_first, ui, ui_motion — sections, tabs, Make, Make header | No | All eight tabs. Still, animation and queue can show just the scene. The dismissible What's next card gives the starting hint. |
| ui_weather, ui_video, ui_callouts — Weather, Branding, Watermark, Finishing, Labels, Cards, Music | No | Settings open. A film is still required for its finishing, cards and music. |
| ui_add_list, ops_lay_window — Add and the lay window and its list buttons | No | Camera and weather steps, or planning a cable. A route picked on a part still needs that part. |
| ops_sales.queue_weathers | No | A camera. |
| ops_video.email_clip, email_clip.make | No for film | A film for its first seconds. Turning round needs parts. |
| ui_clash, ui_coolant, ui_fade, ui_flex, ui_gcode, ui_machining, ui_paths, ui_platforms, ui_spool, ui_swashplate, ui_track_ride, ui_tracks, ui_vehicle_rig, ui_vessel_motion, ui_waycover, ui_web3d | No for the section | Show the settings or say what part is needed. Milling still checks its own setup and availability. |
| context_menu.ctx_label, ops_callouts.callout_add, ops_decals.decal_add, ops_panels.paint_faces, ops_screens.screen_add | Stand-in | A part to point at or a flat face. |
| ops_fade.xray_selected and trail_add, ops_motion.joint_add and explode, ops_section.cut_add | Stand-in | Selected parts or assemblies. |
| ops_drawn._Picker, ops_flex._Op, ops_paths._Op, ops_spool._Op, ops_tracks._Op, ops_vehicle_rig._Op | Stand-in | Pick fittings, wheels, a route, drum, track or body. The tools also check the kind of part or rig. |
| ops_welds.weld_add, weld_parts, weld_cad_find | Stand-in | Faces or parts. Finding existing welds checks for CAD beads. |
| ops_xviews.xv_window | No | Shows help and entry buttons when empty. |
| ops_xviews.xv_explode, xv_new, xv_from_pose, xv_from_saved_pose | Stand-in | Includes samples. Workshop doors alone do not enable these. |
| ops_xviews.xv_import_settings | Yes | A source model with import settings. |
| ops_sales.brochure | No | The scene camera fit when there are no parts. |
| ops_sales.job_card, parts_list.parts_list | Stand-in | Subject of the shot, job or parts list. |
| ops_setup_crane.crane_pick, axes, make, make_click, cylinder, sheave, hook, winch, corner, track, groups, check and save, ops_lifting_deck.crane_adopt | A crane root | For setting up a user's crane. Built-in cranes and test loads work without an import. |
| ops_instructions.instructions, ops_product_video.product_video, ops_scene.turntable and output_time_test, machine outputs in Make | Yes | Output of an imported machine, excluding workshop internals and test pieces. |
| ui_maker_mezz._scene_ok | No | Checks the workshop and room, never the imported machine. |
