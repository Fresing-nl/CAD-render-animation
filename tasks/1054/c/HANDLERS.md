# What ran on a change and in a draw

## Change handlers

Highest mean milliseconds per call in any one measured action, times the calls in that action. Includes undo and redo hooks. A dash means the meter did not see a call. Times include any work called by the handler and time waiting for the processor.

### Remaining above 0.2 ms

Each action counts once if its mean for this handler exceeded 0.2 ms. This first table leaves out undo and redo. All readings below include them.

| Project | On a scene change | Actions over 0.2 ms | Worst mean, ms | Action |
|---|---|---:|---:|---|
| ship | `handlers._on_depsgraph` | 8/8 | 474.8498 | Select one |
| coast | `handlers._on_depsgraph` | 8/8 | 53.8911 | Select one |
| coast | `moving_water._on_depsgraph` | 2/8 | 26.0725 | Select one |
| coast | `web3d._changed` | 7/8 | 24.2842 | Number entered |
| ship | `web3d._changed` | 7/8 | 22.2712 | Show |
| coast | `usage._on_change` | 4/8 | 19.8270 | Hide |
| coast | `underwater._on_update` | 8/8 | 13.8971 | Number entered |
| coast | `hover._on_update` | 1/8 | 9.9898 | Select one |
| ship | `hide_later._watch` | 2/8 | 6.4589 | Hide |
| coast | `clash._on_depsgraph` | 3/8 | 4.1913 | Select many |
| coast | `hide_later._watch` | 1/8 | 3.7916 | Hide |
| coast | `maker_scatter._scene_changed` | 6/8 | 2.5349 | Hide |
| coast | `pattern._on_update` | 4/8 | 1.7220 | Hide |
| coast | `welds._depsgraph` | 1/8 | 1.5668 | Hide |
| coast | `floaters._on_depsgraph` | 1/8 | 1.5204 | Hide |
| coast | `cameras._pixel_angle_handler` | 5/8 | 1.1535 | Hide |
| ship | `machining._on_depsgraph` | 3/8 | 1.1265 | Select one |
| ship | `usage._on_change` | 2/8 | 0.8971 | Select one |
| ship | `cameras._pixel_angle_handler` | 2/8 | 0.8683 | Hide |
| ship | `maker_scatter._scene_changed` | 7/8 | 0.8511 | Select one |
| ship | `vehicle_combos._on_update` | 1/8 | 0.7727 | Select one |
| coast | `machining._on_depsgraph` | 2/8 | 0.7381 | Hide |
| ship | `linkages._on_depsgraph` | 1/8 | 0.6604 | Hide |
| ship | `moving_water._on_depsgraph` | 2/8 | 0.6453 | Select one |
| ship | `lock._after_change` | 2/8 | 0.5833 | Hide |
| ship | `hover._on_update` | 2/8 | 0.5511 | Hide |
| coast | `vessel_motion._on_depsgraph` | 1/8 | 0.5400 | Hide |
| coast | `lock._after_change` | 2/8 | 0.5285 | Hide |
| ship | `welds._depsgraph` | 2/8 | 0.5257 | Select one |
| ship | `winch_sea._on_depsgraph` | 2/8 | 0.3728 | Hide |
| ship | `soil._on_update` | 2/8 | 0.3554 | Select one |
| ship | `floaters._on_depsgraph` | 1/8 | 0.3522 | Hide |
| coast | `xviews._on_depsgraph` | 1/8 | 0.3366 | Select many |
| ship | `jets._on_depsgraph` | 1/8 | 0.3246 | Select one |
| coast | `jets._on_depsgraph` | 1/8 | 0.3195 | Hide |
| coast | `soil._on_update` | 1/8 | 0.3193 | Hide |
| coast | `backups._on_change` | 1/8 | 0.3135 | Hide |
| coast | `finish_view._changed` | 1/8 | 0.2906 | Slider, five exposure values |
| coast | `winch_sea._on_depsgraph` | 1/8 | 0.2834 | Hide |
| ship | `paths._on_depsgraph` | 1/8 | 0.2246 | Number entered |
| coast | `lifting_zones._bump` | 1/8 | 0.2187 | Hide |
| coast | `vehicle_combos._on_update` | 1/8 | 0.2077 | Hide |

## All callbacks at a change

### Coast

| Callback | Before | After | Action after the change |
|---|---:|---:|---|
| `undo_pre.live_made._on_undo_pre` | 544.9211 × 1 | 135.3993 × 1 | Undo |
| `depsgraph_update_post.handlers._on_depsgraph` | 24.4756 × 1 | 53.8911 × 1 | Select one |
| `depsgraph_update_post.moving_water._on_depsgraph` | 13.0385 × 1 | 26.0725 × 1 | Select one |
| `depsgraph_update_post.web3d._changed` | 6.9144 × 1 | 24.2842 × 1 | Number entered |
| `depsgraph_update_post.usage._on_change` | 24.7173 × 1 | 19.8270 × 1 | Hide |
| `undo_post.xview_trails._gone` | 39.8915 × 1 | 17.8495 × 1 | Undo |
| `depsgraph_update_post.underwater._on_update` | 24.6151 × 1 | 13.8971 × 1 | Number entered |
| `redo_post.xview_trails._gone` | 9.1782 × 1 | 12.3274 × 1 | Redo |
| `undo_post.maker_scatter.undo_post` | 66.7464 × 1 | 11.1856 × 1 | Undo |
| `depsgraph_update_post.hover._on_update` | 2.4447 × 1 | 9.9898 × 1 | Select one |
| `depsgraph_update_post.clash._on_depsgraph` | 0.6771 × 1 | 4.1913 × 1 | Select many |
| `depsgraph_update_post.hide_later._watch` | 4.1993 × 1 | 3.7916 × 1 | Hide |
| `undo_pre.ai_level._before_undo` | 0.0536 × 1 | 3.3312 × 1 | Undo |
| `undo_post.workspaces._after_undo` | 2.2676 × 1 | 3.1871 × 1 | Undo |
| `depsgraph_update_post.maker_scatter._scene_changed` | 29.6083 × 1 | 2.5349 × 1 | Hide |
| `depsgraph_update_post.pattern._on_update` | 17.1417 × 1 | 1.7220 × 1 | Hide |
| `depsgraph_update_post.welds._depsgraph` | 1.5844 × 1 | 1.5668 × 1 | Hide |
| `depsgraph_update_post.floaters._on_depsgraph` | 0.0843 × 1 | 1.5204 × 1 | Hide |
| `redo_post.workspaces._after_undo` | 1.5090 × 1 | 1.5139 × 1 | Redo |
| `undo_post.maker_roads.undo_post` | 0.1137 × 1 | 1.3405 × 1 | Undo |
| `depsgraph_update_post.cameras._pixel_angle_handler` | 5.4683 × 1 | 1.1535 × 1 | Hide |
| `redo_pre.ops_real_place._before_undo` | 0.0402 × 1 | 0.8037 × 1 | Redo |
| `depsgraph_update_post.machining._on_depsgraph` | 5.7142 × 1 | 0.7381 × 1 | Hide |
| `redo_post.maker_extras.refill` | 0.6092 × 1 | 0.7044 × 1 | Redo |
| `undo_post.maker_extras.refill` | 0.4094 × 1 | 0.6772 × 1 | Undo |
| `undo_post.vehicle_terrain.refill` | 0.2529 × 1 | 0.5961 × 1 | Undo |
| `undo_post.maker_simple._after_load` | 1.0179 × 1 | 0.5627 × 1 | Undo |
| `undo_post.paths._on_undo` | 0.6762 × 1 | 0.5418 × 1 | Undo |
| `depsgraph_update_post.vessel_motion._on_depsgraph` | 0.3947 × 1 | 0.5400 × 1 | Hide |
| `depsgraph_update_post.lock._after_change` | 4.8273 × 1 | 0.5285 × 1 | Hide |
| `redo_post.maker_simple._after_load` | 1.6791 × 1 | 0.5178 × 1 | Redo |
| `redo_post.vehicle_terrain.refill` | 4.7815 × 1 | 0.5015 × 1 | Redo |
| `undo_post.handlers._after_undo` | 1.3381 × 1 | 0.4164 × 1 | Undo |
| `redo_pre.review_things._before_undo` | 0.2797 × 1 | 0.3990 × 1 | Redo |
| `redo_post.handlers._after_undo` | 5.0401 × 1 | 0.3883 × 1 | Redo |
| `depsgraph_update_post.xviews._on_depsgraph` | 0.0044 × 1 | 0.3366 × 1 | Select many |
| `redo_pre.live_made._on_undo_pre` | 0.2341 × 1 | 0.3215 × 1 | Redo |
| `depsgraph_update_post.jets._on_depsgraph` | 0.6083 × 1 | 0.3195 × 1 | Hide |
| `depsgraph_update_post.soil._on_update` | 0.8059 × 1 | 0.3193 × 1 | Hide |
| `depsgraph_update_post.backups._on_change` | 0.3181 × 1 | 0.3135 × 1 | Hide |
| `depsgraph_update_post.finish_view._changed` | 0.0320 × 1 | 0.2906 × 1 | Slider, five exposure values |
| `redo_pre.close_up._out` | 0.1172 × 1 | 0.2906 × 1 | Redo |
| `depsgraph_update_post.winch_sea._on_depsgraph` | 8.1311 × 1 | 0.2834 × 1 | Hide |
| `depsgraph_update_post.lifting_zones._bump` | 0.1304 × 1 | 0.2187 × 1 | Hide |
| `undo_pre.close_up._out` | 0.6830 × 1 | 0.2093 × 1 | Undo |
| `depsgraph_update_post.vehicle_combos._on_update` | 0.2465 × 1 | 0.2077 × 1 | Hide |
| `depsgraph_update_post.loops._on_depsgraph` | 1.7490 × 1 | 0.2020 × 1 | Redo |
| `undo_pre.review_things._before_undo` | 23.1461 × 1 | 0.1924 × 1 | Undo |
| `redo_post.units_choice._after_undo` | 0.8392 × 1 | 0.1919 × 1 | Redo |
| `depsgraph_update_post.flex._on_depsgraph` | 1.8626 × 1 | 0.1706 × 1 | Colour |
| `undo_post.units_choice._after_undo` | 0.8465 × 1 | 0.1547 × 1 | Undo |
| `undo_pre.ground_pieces.plain` | 0.1268 × 1 | 0.1541 × 1 | Undo |
| `depsgraph_update_post.section._on_depsgraph` | 0.8413 × 1 | 0.1528 × 1 | Hide |
| `depsgraph_update_post.ui_transporter._changed` | 0.3213 × 1 | 0.1412 × 1 | Select one |
| `undo_post.close_up._out` | 0.3725 × 1 | 0.1354 × 1 | Undo |
| `undo_post.rails.undo_post` | 0.1996 × 1 | 0.1296 × 1 | Undo |
| `undo_post.review_things._after_undo` | 0.3348 × 1 | 0.1246 × 1 | Undo |
| `redo_pre.ground_pieces.plain` | 0.0762 × 1 | 0.1210 × 1 | Redo |
| `depsgraph_update_post.pick._on_update` | 0.3482 × 1 | 0.1097 × 1 | Hide |
| `depsgraph_update_post.review_marks._on_update` | 0.0041 × 1 | 0.1072 × 1 | Hide |
| `depsgraph_update_post.ui_review_film._changed` | 0.1742 × 1 | 0.1066 × 1 | Redo |
| `undo_pre.workspaces._before_undo` | 0.1656 × 1 | 0.1030 × 1 | Undo |
| `redo_post.maker_roads.undo_post` | 0.2890 × 1 | 0.0964 × 1 | Redo |
| `depsgraph_update_post.paths._on_depsgraph` | 24.5811 × 1 | 0.0947 × 1 | Hide |
| `depsgraph_update_post.linkages._on_depsgraph` | 0.0117 × 1 | 0.0944 × 1 | Select one |
| `redo_post.close_up._out` | 0.3333 × 1 | 0.0943 × 1 | Redo |
| `undo_post.lifting_path._load_post` | 0.0775 × 1 | 0.0931 × 1 | Undo |
| `undo_post.flex._on_undo` | 0.3097 × 1 | 0.0866 × 1 | Undo |
| `redo_post.lifting_path._load_post` | 0.7500 × 1 | 0.0857 × 1 | Redo |
| `redo_post.flex._on_undo` | 0.7804 × 1 | 0.0837 × 1 | Redo |
| `redo_post.review_things._after_undo` | 5.5629 × 1 | 0.0774 × 1 | Redo |
| `redo_post.paths._on_undo` | 0.2880 × 1 | 0.0740 × 1 | Redo |
| `undo_post.screens._forget` | 0.0531 × 1 | 0.0705 × 1 | Undo |
| `redo_post.web3d._changed` | 0.4102 × 1 | 0.0674 × 1 | Redo |
| `redo_post.screens._forget` | 0.2741 × 1 | 0.0644 × 1 | Redo |
| `undo_post.blender_switch._undo_post` | 4.1981 × 1 | 0.0624 × 1 | Undo |
| `redo_pre.workspaces._before_undo` | 0.2258 × 1 | 0.0572 × 1 | Redo |
| `redo_post.machining._on_undo` | 0.0427 × 1 | 0.0565 × 1 | Redo |
| `undo_post.machining._on_undo` | 0.0448 × 1 | 0.0544 × 1 | Undo |
| `undo_pre.ops_real_place._before_undo` | 0.0719 × 1 | 0.0514 × 1 | Undo |
| `undo_post.shore_maps._undo_post` | 0.1783 × 1 | 0.0490 × 1 | Undo |
| `undo_post.ops_real_place._on_undo` | 0.0482 × 1 | 0.0473 × 1 | Undo |
| `redo_post.maker_looks_floors._on_undo` | 0.0421 × 1 | 0.0472 × 1 | Redo |
| `undo_pre.flex._on_undo_pre` | 0.1509 × 1 | 0.0472 × 1 | Undo |
| `undo_post.live_made._on_undo_post` | 0.0320 × 1 | 0.0441 × 1 | Undo |
| `undo_post.gear_nodes._on_undo` | 0.6206 × 1 | 0.0429 × 1 | Undo |
| `redo_post.rails.undo_post` | 0.1443 × 1 | 0.0427 × 1 | Redo |
| `redo_post.hover._after_undo` | 0.2426 × 1 | 0.0423 × 1 | Redo |
| `undo_post.maker_looks_floors._on_undo` | 0.0358 × 1 | 0.0398 × 1 | Undo |
| `redo_post.blender_switch._undo_post` | 0.2080 × 1 | 0.0384 × 1 | Redo |
| `redo_post.gear_nodes._on_redo` | 0.9251 × 1 | 0.0381 × 1 | Redo |
| `undo_post.maker_scatter_view.undo_post` | 0.0330 × 1 | 0.0368 × 1 | Undo |
| `redo_post.ops_real_place._on_undo` | 0.0496 × 1 | 0.0347 × 1 | Redo |
| `undo_post.xviews._on_undo` | 0.0392 × 1 | 0.0332 × 1 | Undo |
| `undo_post.web3d._changed` | 0.0215 × 1 | 0.0310 × 1 | Undo |
| `redo_post.shore_maps._undo_post` | 0.2337 × 1 | 0.0299 × 1 | Redo |
| `undo_post.rail_beside.undo_post` | 0.0631 × 1 | 0.0292 × 1 | Undo |
| `redo_post.maker_scatter_view.undo_post` | 0.2238 × 1 | 0.0291 × 1 | Redo |
| `redo_pre.ai_level._before_undo` | 0.1708 × 1 | 0.0274 × 1 | Redo |
| `redo_post.rail_beside.undo_post` | 0.1692 × 1 | 0.0270 × 1 | Redo |
| `redo_post.xviews._on_undo` | 0.0960 × 1 | 0.0268 × 1 | Redo |
| `undo_post.hover._after_undo` | 0.0243 × 1 | 0.0252 × 1 | Undo |
| `redo_post.ops_anim_bars._ended` | 0.1552 × 1 | 0.0250 × 1 | Redo |
| `redo_post.live_made._on_undo_post` | 0.0175 × 1 | 0.0249 × 1 | Redo |
| `undo_post.ops_anim_bars._ended` | 0.1699 × 1 | 0.0240 × 1 | Undo |
| `undo_post.review_proposals._on_undo` | 0.0490 × 1 | 0.0228 × 1 | Undo |
| `undo_post.make_place._undo_post` | 0.0431 × 1 | 0.0224 × 1 | Undo |
| `redo_post.review_proposals._on_undo` | 0.4418 × 1 | 0.0223 × 1 | Redo |
| `undo_pre.drive_live._before` | 0.0277 × 1 | 0.0213 × 1 | Undo |
| `undo_post.review_motions._on_change` | 0.3297 × 1 | 0.0198 × 1 | Undo |
| `undo_post.ai_level._after_undo` | 0.0067 × 1 | 0.0183 × 1 | Undo |
| `undo_post.maker_site.forget` | 0.0716 × 1 | 0.0182 × 1 | Undo |
| `undo_post.pick._on_load` | 0.0172 × 1 | 0.0182 × 1 | Undo |
| `redo_post.make_place._undo_post` | 0.0461 × 1 | 0.0177 × 1 | Redo |
| `redo_post.review_motions._on_change` | 0.2332 × 1 | 0.0163 × 1 | Redo |
| `undo_post.spool._on_load` | 0.0157 × 1 | 0.0149 × 1 | Undo |
| `redo_post.maker_site.forget` | 0.1918 × 1 | 0.0148 × 1 | Redo |
| `undo_pre.hover._before_undo` | 0.0136 × 1 | 0.0145 × 1 | Undo |
| `redo_post.pick._on_load` | 0.1366 × 1 | 0.0144 × 1 | Redo |
| `undo_post.ui_transporter._reset` | 0.0198 × 1 | 0.0143 × 1 | Undo |
| `redo_post.spool._on_load` | 0.0132 × 1 | 0.0114 × 1 | Redo |
| `undo_pre.drive_view._forget` | 0.0181 × 1 | 0.0114 × 1 | Undo |
| `undo_pre.blender_switch._undo_pre` | 0.0181 × 1 | 0.0106 × 1 | Undo |
| `redo_pre.blender_switch._undo_pre` | 0.0104 × 1 | 0.0101 × 1 | Redo |
| `redo_post.ui_transporter._reset` | 0.0131 × 1 | 0.0100 × 1 | Redo |
| `redo_post.ops_parts._forget` | 0.0076 × 1 | 0.0097 × 1 | Redo |
| `redo_pre.drive_view._forget` | 0.0093 × 1 | 0.0090 × 1 | Redo |
| `undo_post.ops_parts._forget` | 0.0135 × 1 | 0.0090 × 1 | Undo |
| `redo_pre.flex._on_undo_pre` | 0.1180 × 1 | 0.0085 × 1 | Redo |
| `undo_pre.water_contact.reset` | 0.3365 × 1 | 0.0085 × 1 | Undo |
| `undo_post.clash._on_undo` | 0.0054 × 1 | 0.0083 × 1 | Undo |
| `redo_post.review_marks._on_undo` | 0.0055 × 1 | 0.0073 × 1 | Redo |
| `redo_pre.drive_live._before` | 0.0137 × 1 | 0.0073 × 1 | Redo |
| `undo_post.review_marks._on_undo` | 0.0068 × 1 | 0.0071 × 1 | Undo |
| `undo_post.maker_terrain.undo_post` | 0.0067 × 1 | 0.0070 × 1 | Undo |
| `undo_post.hide_later._unsure` | 0.0081 × 1 | 0.0067 × 1 | Undo |
| `undo_post.maker_water.undo_post` | 0.0063 × 1 | 0.0067 × 1 | Undo |
| `redo_post.ai_level._after_undo` | 0.0051 × 1 | 0.0066 × 1 | Redo |
| `redo_post.maker_water.undo_post` | 0.0065 × 1 | 0.0065 × 1 | Redo |
| `redo_post.clash._on_undo` | 22.8997 × 1 | 0.0064 × 1 | Redo |
| `redo_pre.hover._before_undo` | 0.0061 × 1 | 0.0064 × 1 | Redo |
| `undo_pre.soil._before_undo` | 0.0071 × 1 | 0.0064 × 1 | Undo |
| `undo_post.loops._forget` | 0.0034 × 1 | 0.0062 × 1 | Undo |
| `redo_post.hide_later._unsure` | 0.0147 × 1 | 0.0061 × 1 | Redo |
| `redo_post.tracks._on_load` | 0.0058 × 1 | 0.0061 × 1 | Redo |
| `undo_pre.film_check._drop` | 0.0127 × 1 | 0.0060 × 1 | Undo |
| `undo_pre.review_marks._before` | 0.0077 × 1 | 0.0060 × 1 | Undo |
| `undo_post.ops_key_states._gone` | 0.0043 × 1 | 0.0059 × 1 | Undo |
| `redo_post.ops_key_states._gone` | 0.0043 × 1 | 0.0058 × 1 | Redo |
| `redo_post.maker_scatter.undo_post` | 0.1398 × 1 | 0.0056 × 1 | Redo |
| `undo_post.maker_falls.forget` | 0.0057 × 1 | 0.0056 × 1 | Undo |
| `undo_post.moving_water._on_undo_post` | 0.0070 × 1 | 0.0056 × 1 | Undo |
| `undo_post.tracks._on_load` | 0.0052 × 1 | 0.0056 × 1 | Undo |
| `redo_pre.soil._before_undo` | 0.0040 × 1 | 0.0055 × 1 | Redo |
| `redo_post.loops._forget` | 0.0036 × 1 | 0.0053 × 1 | Redo |
| `undo_post.cable_run._forget` | 0.0050 × 1 | 0.0052 × 1 | Undo |
| `undo_pre.backups._forget_save` | 0.0060 × 1 | 0.0052 × 1 | Undo |
| `redo_post.maker_terrain.undo_post` | 0.0061 × 1 | 0.0051 × 1 | Redo |
| `undo_post.auto_joints._on_undo` | 4.1876 × 1 | 0.0051 × 1 | Undo |
| `undo_post.lock._forget_clean` | 0.0047 × 1 | 0.0050 × 1 | Undo |
| `undo_post.vehicle_rig.forget` | 0.6662 × 1 | 0.0050 × 1 | Undo |
| `undo_post.maker_coast.undo_post` | 0.0046 × 1 | 0.0048 × 1 | Undo |
| `redo_post.parts_arrows._forget` | 0.0040 × 1 | 0.0046 × 1 | Redo |
| `redo_post.maker_coast.undo_post` | 0.0058 × 1 | 0.0045 × 1 | Redo |
| `undo_post.parts_arrows._forget` | 0.0040 × 1 | 0.0045 × 1 | Undo |
| `redo_post.moving_water._on_undo_post` | 0.0078 × 1 | 0.0044 × 1 | Redo |
| `redo_pre.backups._forget_save` | 0.0038 × 1 | 0.0043 × 1 | Redo |
| `redo_pre.review_marks._before` | 0.0036 × 1 | 0.0042 × 1 | Redo |
| `undo_pre.make_place._undo_pre` | 0.0220 × 1 | 0.0041 × 1 | Undo |
| `redo_post.cable_run._forget` | 0.0039 × 1 | 0.0040 × 1 | Redo |
| `undo_post.setup_crane.forget` | 0.0041 × 1 | 0.0039 × 1 | Undo |
| `undo_pre.ops_anim_bars._before` | 0.0052 × 1 | 0.0039 × 1 | Undo |
| `redo_post.lock._forget_clean` | 0.0039 × 1 | 0.0038 × 1 | Redo |
| `redo_pre.film_check._drop` | 0.0032 × 1 | 0.0038 × 1 | Redo |
| `redo_post.setup_crane.forget` | 0.0028 × 1 | 0.0037 × 1 | Redo |
| `redo_post.vehicle_rig.forget` | 0.1658 × 1 | 0.0037 × 1 | Redo |
| `redo_pre.make_place._undo_pre` | 0.0032 × 1 | 0.0035 × 1 | Redo |
| `redo_pre.ops_anim_bars._before` | 0.1369 × 1 | 0.0034 × 1 | Redo |
| `undo_post.ground_cut._on_load` | 0.0030 × 1 | 0.0033 × 1 | Undo |
| `redo_post.maker_falls.forget` | 0.0031 × 1 | 0.0026 × 1 | Redo |
| `redo_post.review_notes.invalidate` | 0.0019 × 1 | 0.0026 × 1 | Redo |
| `undo_post.lifting_zones._bump` | 0.0949 × 1 | 0.0026 × 1 | Undo |
| `redo_post.ground_cut._on_load` | 0.1376 × 1 | 0.0025 × 1 | Redo |
| `redo_post.lifting_zones._bump` | 0.0036 × 1 | 0.0025 × 1 | Redo |
| `redo_pre.water_contact.reset` | 0.1487 × 1 | 0.0025 × 1 | Redo |
| `undo_post.review_notes.invalidate` | 0.0026 × 1 | 0.0024 × 1 | Undo |

### Ship

| Callback | Before | After | Action after the change |
|---|---:|---:|---|
| `depsgraph_update_post.handlers._on_depsgraph` | 350.4166 × 1 | 474.8498 × 1 | Select one |
| `redo_post.workspaces._after_undo` | 17.6048 × 1 | 57.5460 × 1 | Redo |
| `redo_post.xview_trails._gone` | 24.0994 × 1 | 33.5694 × 1 | Redo |
| `depsgraph_update_post.lock._after_change` | 0.6530 × 1 | 22.6788 × 1 | Undo |
| `depsgraph_update_post.web3d._changed` | 4.6495 × 2 | 22.2712 × 2 | Show |
| `undo_post.xview_trails._gone` | 29.8496 × 1 | 21.6846 × 1 | Undo |
| `undo_post.workspaces._after_undo` | 19.3088 × 1 | 17.9038 × 1 | Undo |
| `depsgraph_update_post.paths._on_depsgraph` | 0.0372 × 1 | 8.5292 × 1 | Undo |
| `undo_post.maker_scatter.undo_post` | 9.5202 × 1 | 7.6485 × 1 | Undo |
| `depsgraph_update_post.hide_later._watch` | 4.5483 × 2 | 6.4589 × 2 | Hide |
| `redo_post.handlers._after_undo` | 1.2007 × 1 | 5.7935 × 1 | Redo |
| `depsgraph_update_post.maker_scatter._scene_changed` | 0.6416 × 1 | 5.2036 × 1 | Undo |
| `depsgraph_update_post.welds._depsgraph` | 0.4401 × 1 | 3.7817 × 1 | Redo |
| `depsgraph_update_post.usage._on_change` | 0.2476 × 1 | 3.4150 × 1 | Redo |
| `redo_pre.review_things._before_undo` | 1.0515 × 1 | 3.2971 × 1 | Redo |
| `undo_pre.close_up._out` | 0.0593 × 1 | 2.9234 × 1 | Undo |
| `depsgraph_update_post.cameras._pixel_angle_handler` | 0.3591 × 1 | 2.6411 × 1 | Redo |
| `undo_post.hover._after_undo` | 3.0873 × 1 | 2.1096 × 1 | Undo |
| `undo_post.handlers._after_undo` | 3.0848 × 1 | 1.5219 × 1 | Undo |
| `depsgraph_update_post.machining._on_depsgraph` | 0.7709 × 1 | 1.4386 × 1 | Redo |
| `depsgraph_update_post.winch_sea._on_depsgraph` | 0.2848 × 1 | 1.4005 × 1 | Redo |
| `depsgraph_update_post.soil._on_update` | 0.1073 × 1 | 1.0513 × 1 | Redo |
| `undo_pre.review_things._before_undo` | 0.3075 × 1 | 0.9035 × 1 | Undo |
| `depsgraph_update_post.vehicle_combos._on_update` | 0.1136 × 1 | 0.7727 × 1 | Select one |
| `depsgraph_update_post.linkages._on_depsgraph` | 0.0077 × 1 | 0.6604 × 2 | Hide |
| `depsgraph_update_post.moving_water._on_depsgraph` | 0.1752 × 1 | 0.6453 × 1 | Select one |
| `redo_pre.close_up._out` | 0.0691 × 1 | 0.6429 × 1 | Redo |
| `redo_post.units_choice._after_undo` | 0.2228 × 1 | 0.6428 × 1 | Redo |
| `depsgraph_update_post.clash._on_depsgraph` | 0.7823 × 1 | 0.5787 × 1 | Redo |
| `depsgraph_update_post.loops._on_depsgraph` | 0.0369 × 1 | 0.5737 × 1 | Redo |
| `depsgraph_update_post.hover._on_update` | 0.0633 × 1 | 0.5511 × 2 | Hide |
| `redo_pre.ground_pieces.plain` | 0.3065 × 1 | 0.5182 × 1 | Redo |
| `redo_post.paths._on_undo` | 0.0573 × 1 | 0.5140 × 1 | Redo |
| `undo_post.vehicle_terrain.refill` | 0.2793 × 1 | 0.4606 × 1 | Undo |
| `depsgraph_update_post.jets._on_depsgraph` | 0.0825 × 1 | 0.4536 × 1 | Redo |
| `redo_post.review_things._after_undo` | 0.3383 × 1 | 0.4311 × 1 | Redo |
| `redo_pre.ops_real_place._before_undo` | 0.0368 × 1 | 0.3741 × 1 | Redo |
| `depsgraph_update_post.vessel_motion._on_depsgraph` | 0.1634 × 1 | 0.3597 × 1 | Redo |
| `depsgraph_update_post.floaters._on_depsgraph` | 0.1491 × 1 | 0.3522 × 2 | Hide |
| `depsgraph_update_post.ui_review_film._changed` | 2.5792 × 1 | 0.3501 × 1 | Redo |
| `depsgraph_update_post.pick._on_update` | 0.2013 × 1 | 0.3419 × 1 | Redo |
| `depsgraph_update_post.backups._on_change` | 0.1079 × 1 | 0.3369 × 1 | Redo |
| `redo_pre.ai_level._before_undo` | 0.0244 × 1 | 0.2970 × 1 | Redo |
| `depsgraph_update_post.flex._on_depsgraph` | 0.0321 × 1 | 0.2834 × 1 | Redo |
| `depsgraph_update_post.underwater._on_update` | 0.1041 × 1 | 0.2745 × 1 | Redo |
| `redo_post.vehicle_terrain.refill` | 1.1668 × 1 | 0.2570 × 1 | Redo |
| `redo_post.maker_simple._after_load` | 0.0787 × 1 | 0.2489 × 1 | Redo |
| `redo_pre.soil._before_undo` | 0.0875 × 1 | 0.2469 × 1 | Redo |
| `undo_post.maker_water.undo_post` | 0.0527 × 1 | 0.2383 × 1 | Undo |
| `redo_post.maker_terrain.undo_post` | 0.0048 × 1 | 0.2338 × 1 | Redo |
| `undo_post.maker_terrain.undo_post` | 0.0061 × 1 | 0.1925 × 1 | Undo |
| `depsgraph_update_post.lifting_zones._bump` | 0.0043 × 1 | 0.1900 × 1 | Redo |
| `redo_pre.workspaces._before_undo` | 0.0678 × 1 | 0.1898 × 1 | Redo |
| `redo_post.rails.undo_post` | 0.0351 × 1 | 0.1860 × 1 | Redo |
| `undo_post.maker_extras.refill` | 0.0618 × 1 | 0.1834 × 1 | Undo |
| `depsgraph_update_post.finish_view._changed` | 0.0400 × 1 | 0.1824 × 1 | Redo |
| `redo_post.pick._on_load` | 0.0158 × 1 | 0.1807 × 1 | Redo |
| `redo_pre.flex._on_undo_pre` | 0.0077 × 1 | 0.1801 × 1 | Redo |
| `depsgraph_update_post.section._on_depsgraph` | 0.0434 × 2 | 0.1789 × 1 | Redo |
| `redo_pre.hover._before_undo` | 0.0059 × 1 | 0.1680 × 1 | Redo |
| `undo_post.review_things._after_undo` | 0.0861 × 1 | 0.1584 × 1 | Undo |
| `redo_pre.live_made._on_undo_pre` | 0.0201 × 1 | 0.1538 × 1 | Redo |
| `redo_pre.ops_anim_bars._before` | 0.0032 × 1 | 0.1529 × 1 | Redo |
| `depsgraph_update_post.pattern._on_update` | 0.0415 × 1 | 0.1519 × 1 | Redo |
| `undo_post.units_choice._after_undo` | 0.1176 × 1 | 0.1517 × 1 | Undo |
| `redo_post.web3d._changed` | 0.0213 × 1 | 0.1330 × 1 | Redo |
| `undo_post.close_up._out` | 0.0758 × 1 | 0.1285 × 1 | Undo |
| `undo_post.maker_simple._after_load` | 0.3859 × 1 | 0.1282 × 1 | Undo |
| `redo_pre.drive_live._before` | 0.0087 × 1 | 0.1273 × 1 | Redo |
| `redo_post.loops._forget` | 0.0045 × 1 | 0.1266 × 1 | Redo |
| `undo_post.rails.undo_post` | 0.5526 × 1 | 0.1206 × 1 | Undo |
| `undo_pre.workspaces._before_undo` | 0.0867 × 1 | 0.1174 × 1 | Undo |
| `redo_post.maker_roads.undo_post` | 0.0598 × 1 | 0.1035 × 1 | Redo |
| `undo_post.lifting_path._load_post` | 0.2066 × 1 | 0.0948 × 1 | Undo |
| `undo_post.flex._on_undo` | 0.0974 × 1 | 0.0882 × 1 | Undo |
| `undo_post.maker_roads.undo_post` | 0.0729 × 1 | 0.0879 × 1 | Undo |
| `undo_post.paths._on_undo` | 0.0642 × 1 | 0.0841 × 1 | Undo |
| `undo_post.hide_later._unsure` | 0.0673 × 1 | 0.0800 × 1 | Undo |
| `redo_post.blender_switch._undo_post` | 0.9777 × 1 | 0.0746 × 1 | Redo |
| `redo_post.lifting_path._load_post` | 0.0669 × 1 | 0.0706 × 1 | Redo |
| `undo_post.blender_switch._undo_post` | 0.0826 × 1 | 0.0694 × 1 | Undo |
| `undo_post.web3d._changed` | 0.0199 × 1 | 0.0687 × 1 | Undo |
| `undo_pre.ops_real_place._before_undo` | 0.0325 × 1 | 0.0641 × 1 | Undo |
| `redo_post.flex._on_undo` | 0.0689 × 1 | 0.0631 × 1 | Redo |
| `undo_post.screens._forget` | 0.4658 × 1 | 0.0609 × 1 | Undo |
| `undo_pre.ground_pieces.plain` | 0.0608 × 1 | 0.0597 × 1 | Undo |
| `redo_post.maker_extras.refill` | 0.0872 × 1 | 0.0576 × 1 | Redo |
| `redo_post.screens._forget` | 0.0468 × 1 | 0.0575 × 1 | Redo |
| `undo_post.machining._on_undo` | 0.0405 × 1 | 0.0504 × 1 | Undo |
| `redo_post.machining._on_undo` | 0.0489 × 1 | 0.0473 × 1 | Redo |
| `redo_post.close_up._out` | 0.2731 × 1 | 0.0445 × 1 | Redo |
| `undo_post.maker_looks_floors._on_undo` | 0.6714 × 1 | 0.0387 × 1 | Undo |
| `undo_post.gear_nodes._on_undo` | 0.0332 × 1 | 0.0369 × 1 | Undo |
| `redo_post.xviews._on_undo` | 0.0838 × 1 | 0.0338 × 1 | Redo |
| `undo_post.maker_scatter_view.undo_post` | 0.0794 × 1 | 0.0334 × 1 | Undo |
| `undo_post.ops_real_place._on_undo` | 0.0416 × 1 | 0.0316 × 1 | Undo |
| `undo_post.shore_maps._undo_post` | 0.0221 × 1 | 0.0315 × 1 | Undo |
| `undo_post.live_made._on_undo_post` | 0.0312 × 1 | 0.0311 × 1 | Undo |
| `redo_post.hover._after_undo` | 0.0280 × 1 | 0.0306 × 1 | Redo |
| `undo_post.xviews._on_undo` | 0.0238 × 1 | 0.0306 × 1 | Undo |
| `undo_pre.ai_level._before_undo` | 0.0215 × 1 | 0.0286 × 1 | Undo |
| `undo_pre.live_made._on_undo_pre` | 0.0461 × 1 | 0.0272 × 1 | Undo |
| `redo_post.gear_nodes._on_redo` | 0.0276 × 1 | 0.0258 × 1 | Redo |
| `undo_post.rail_beside.undo_post` | 0.0177 × 1 | 0.0245 × 1 | Undo |
| `undo_post.review_proposals._on_undo` | 0.0156 × 1 | 0.0243 × 1 | Undo |
| `redo_post.moving_water._on_undo_post` | 0.0048 × 1 | 0.0225 × 1 | Redo |
| `redo_post.shore_maps._undo_post` | 0.0152 × 1 | 0.0218 × 1 | Redo |
| `redo_post.ops_anim_bars._ended` | 0.0180 × 1 | 0.0195 × 1 | Redo |
| `redo_post.live_made._on_undo_post` | 0.0174 × 1 | 0.0187 × 1 | Redo |
| `redo_post.ops_real_place._on_undo` | 0.0338 × 1 | 0.0184 × 1 | Redo |
| `undo_post.review_motions._on_change` | 0.0113 × 1 | 0.0184 × 1 | Undo |
| `redo_post.maker_scatter_view.undo_post` | 0.0285 × 1 | 0.0178 × 1 | Redo |
| `undo_pre.drive_live._before` | 0.0320 × 1 | 0.0174 × 1 | Undo |
| `undo_post.ops_anim_bars._ended` | 0.0194 × 1 | 0.0172 × 1 | Undo |
| `undo_post.pick._on_load` | 0.0144 × 1 | 0.0166 × 1 | Undo |
| `undo_post.maker_site.forget` | 0.0144 × 1 | 0.0165 × 1 | Undo |
| `redo_post.rail_beside.undo_post` | 0.0232 × 1 | 0.0163 × 1 | Redo |
| `redo_pre.blender_switch._undo_pre` | 0.0097 × 1 | 0.0163 × 1 | Redo |
| `undo_post.make_place._undo_post` | 0.0177 × 1 | 0.0144 × 1 | Undo |
| `redo_post.review_proposals._on_undo` | 0.0148 × 1 | 0.0134 × 1 | Redo |
| `undo_post.ui_transporter._reset` | 0.0117 × 1 | 0.0134 × 1 | Undo |
| `redo_pre.drive_view._forget` | 0.0090 × 1 | 0.0118 × 1 | Redo |
| `redo_post.review_motions._on_change` | 0.0113 × 1 | 0.0110 × 1 | Redo |
| `undo_pre.blender_switch._undo_pre` | 0.0103 × 1 | 0.0107 × 1 | Undo |
| `undo_post.auto_joints._on_undo` | 0.0044 × 1 | 0.0104 × 1 | Undo |
| `redo_post.maker_looks_floors._on_undo` | 0.0215 × 1 | 0.0103 × 1 | Redo |
| `undo_pre.drive_view._forget` | 0.0115 × 1 | 0.0101 × 1 | Undo |
| `redo_post.maker_site.forget` | 0.0102 × 1 | 0.0099 × 1 | Redo |
| `redo_post.spool._on_load` | 0.0088 × 1 | 0.0099 × 1 | Redo |
| `redo_post.ops_parts._forget` | 0.0074 × 1 | 0.0098 × 1 | Redo |
| `undo_post.spool._on_load` | 0.0090 × 1 | 0.0097 × 1 | Undo |
| `undo_post.setup_crane.forget` | 0.0035 × 1 | 0.0094 × 1 | Undo |
| `undo_pre.soil._before_undo` | 0.0049 × 1 | 0.0093 × 1 | Undo |
| `depsgraph_update_post.xviews._on_depsgraph` | 0.0213 × 1 | 0.0091 × 1 | Select one |
| `undo_post.ops_parts._forget` | 0.0082 × 1 | 0.0090 × 1 | Undo |
| `depsgraph_update_post.ui_transporter._changed` | 0.0457 × 1 | 0.0089 × 1 | Redo |
| `redo_post.hide_later._unsure` | 0.0062 × 1 | 0.0088 × 1 | Redo |
| `undo_pre.water_contact.reset` | 0.0053 × 1 | 0.0086 × 1 | Undo |
| `redo_post.ui_transporter._reset` | 0.0092 × 1 | 0.0085 × 1 | Redo |
| `undo_pre.film_check._drop` | 0.0032 × 1 | 0.0081 × 1 | Undo |
| `undo_pre.flex._on_undo_pre` | 0.0082 × 1 | 0.0072 × 1 | Undo |
| `redo_post.make_place._undo_post` | 0.0077 × 1 | 0.0069 × 1 | Redo |
| `undo_pre.review_marks._before` | 0.0046 × 1 | 0.0067 × 1 | Undo |
| `redo_post.parts_arrows._forget` | 0.0036 × 1 | 0.0061 × 1 | Redo |
| `redo_pre.review_marks._before` | 0.0044 × 1 | 0.0061 × 1 | Redo |
| `undo_post.moving_water._on_undo_post` | 0.0063 × 1 | 0.0059 × 1 | Undo |
| `undo_post.review_marks._on_undo` | 0.0047 × 1 | 0.0059 × 1 | Undo |
| `undo_pre.hover._before_undo` | 0.0059 × 1 | 0.0059 × 1 | Undo |
| `redo_post.tracks._on_load` | 0.0043 × 1 | 0.0057 × 1 | Redo |
| `undo_post.ai_level._after_undo` | 0.0058 × 1 | 0.0057 × 1 | Undo |
| `undo_pre.backups._forget_save` | 0.0039 × 1 | 0.0054 × 1 | Undo |
| `redo_pre.backups._forget_save` | 0.0031 × 1 | 0.0053 × 1 | Redo |
| `undo_post.parts_arrows._forget` | 0.0041 × 1 | 0.0053 × 1 | Undo |
| `undo_post.clash._on_undo` | 0.0050 × 1 | 0.0052 × 1 | Undo |
| `undo_post.maker_falls.forget` | 0.0048 × 1 | 0.0052 × 1 | Undo |
| `undo_pre.make_place._undo_pre` | 0.0029 × 1 | 0.0052 × 1 | Undo |
| `redo_post.maker_water.undo_post` | 0.0090 × 1 | 0.0050 × 1 | Redo |
| `redo_post.ai_level._after_undo` | 0.0042 × 1 | 0.0049 × 1 | Redo |
| `undo_post.lock._forget_clean` | 0.0047 × 1 | 0.0049 × 1 | Undo |
| `depsgraph_update_post.review_marks._on_update` | 0.0053 × 1 | 0.0048 × 1 | Number entered |
| `undo_post.tracks._on_load` | 0.0044 × 1 | 0.0047 × 1 | Undo |
| `redo_post.maker_coast.undo_post` | 0.0039 × 1 | 0.0046 × 1 | Redo |
| `redo_post.review_marks._on_undo` | 0.0051 × 1 | 0.0046 × 1 | Redo |
| `undo_post.cable_run._forget` | 0.0040 × 1 | 0.0046 × 1 | Undo |
| `undo_post.maker_coast.undo_post` | 0.0042 × 1 | 0.0046 × 1 | Undo |
| `redo_post.ops_key_states._gone` | 0.0047 × 1 | 0.0045 × 1 | Redo |
| `redo_pre.make_place._undo_pre` | 0.0035 × 1 | 0.0045 × 1 | Redo |
| `undo_post.ground_cut._on_load` | 0.0022 × 1 | 0.0044 × 1 | Undo |
| `undo_post.ops_key_states._gone` | 0.0271 × 1 | 0.0044 × 1 | Undo |
| `undo_post.loops._forget` | 0.0036 × 1 | 0.0043 × 1 | Undo |
| `redo_post.lock._forget_clean` | 0.0036 × 1 | 0.0042 × 1 | Redo |
| `redo_post.cable_run._forget` | 0.0040 × 1 | 0.0041 × 1 | Redo |
| `redo_post.clash._on_undo` | 0.0045 × 1 | 0.0038 × 1 | Redo |
| `redo_pre.film_check._drop` | 0.0042 × 1 | 0.0038 × 1 | Redo |
| `undo_post.vehicle_rig.forget` | 0.0040 × 1 | 0.0037 × 1 | Undo |
| `undo_pre.ops_anim_bars._before` | 0.0042 × 1 | 0.0037 × 1 | Undo |
| `redo_pre.water_contact.reset` | 0.0019 × 1 | 0.0034 × 1 | Redo |
| `redo_post.maker_scatter.undo_post` | 0.0046 × 1 | 0.0033 × 1 | Redo |
| `undo_post.review_notes.invalidate` | 0.0018 × 1 | 0.0031 × 1 | Undo |
| `redo_post.ground_cut._on_load` | 0.0024 × 1 | 0.0027 × 1 | Redo |
| `redo_post.setup_crane.forget` | 0.0030 × 1 | 0.0024 × 1 | Redo |
| `undo_post.lifting_zones._bump` | 0.0023 × 1 | 0.0024 × 1 | Undo |
| `redo_post.lifting_zones._bump` | 0.0016 × 1 | 0.0023 × 1 | Redo |
| `redo_post.vehicle_rig.forget` | 0.0037 × 1 | 0.0021 × 1 | Redo |
| `redo_post.maker_falls.forget` | 0.0023 × 1 | 0.0020 × 1 | Redo |
| `redo_post.review_notes.invalidate` | 0.0022 × 1 | 0.0017 × 1 | Redo |

## Panel, menu and list draws

Highest total milliseconds for an outer callback in one measured redraw. The surrounding panel includes nested calls. Blender decides which panels are visible. A closed panel can still draw its heading.

### Coast

| Callback | Before | After | Action after the change |
|---|---:|---:|---|
| `FRESING_PT_scene.draw` | 113.76 | 1331.93 | 5 Scene & Render |
| `FRESING_PT_web3d.draw` | 350.42 | 731.53 | 5 Scene & Render expanded |
| `FRESING_PT_structure.draw` | 543.72 | 541.90 | 2 Structure |
| `FRESING_PT_looks.draw` | 49.59 | 304.61 | 3 Looks |
| `FRESING_PT_tabs.draw` | 42.49 | 219.86 | 4 Motion expanded |
| `FRESING_PT_parts.draw` | 42.64 | 133.33 | 2 Structure expanded |
| `FRESING_PT_import.draw` | 45.99 | 125.13 | 1 Import |
| `FRESING_PT_camera.draw` | 2.03 | 83.66 | 5 Scene & Render |
| `FRESING_PT_vessel_work.draw` | 44.78 | 76.79 | 5 Scene & Render expanded |
| `FRESING_PT_workspace.draw` | 106.53 | 74.97 | Right folded |
| `FRESING_PT_cables.draw` | 16.15 | 63.48 | 4 Motion expanded |
| `FRESING_PT_joints.draw` | 9.16 | 62.52 | 4 Motion expanded |
| `FRESING_PT_queue.draw` | 8.53 | 48.99 | Right folded |
| `FRESING_PT_make.draw` | 28.35 | 43.92 | 4 Motion expanded |
| `FRESING_PT_weather.draw` | 26.49 | 42.57 | 5 Scene & Render |
| `FRESING_PT_moving_water.draw` | 2.58 | 33.44 | 5 Scene & Render expanded |
| `FRESING_PT_hub.draw` | 19.84 | 33.07 | 2 Structure |
| `FRESING_PT_visibility.draw` | 10.03 | 32.84 | 2 Structure |
| `FRESING_PT_turntable.draw` | 6.36 | 32.42 | 5 Scene & Render expanded |
| `FRESING_PT_vehicle_supports.draw` | 5.36 | 32.16 | 4 Motion expanded |
| `FRESING_PT_cleanup.draw` | 63.98 | 26.35 | 2 Structure |
| `FRESING_PT_next.draw` | 48.70 | 26.30 | 5 Scene & Render |
| `FRESING_PT_left_quick.draw` | 4.73 | 24.10 | Select one |
| `FRESING_PT_big_ships.draw` | 1.28 | 23.97 | 4 Motion |
| `FRESING_PT_review.draw` | 3.08 | 23.80 | Select many |
| `FRESING_PT_ground_cut.draw` | 6.16 | 22.26 | 4 Motion expanded |
| `FRESING_PT_brand.draw` | 4.65 | 21.96 | 6 Animation expanded |
| `FRESING_PT_add_list.draw` | 15.89 | 21.32 | 7 Render queue expanded |
| `FRESING_PT_vehicles.draw` | 1.02 | 21.05 | 4 Motion expanded |
| `FRESING_PT_output.draw` | 1.49 | 17.67 | 5 Scene & Render |
| `FRESING_PT_transporters.draw` | 1.41 | 17.67 | 4 Motion expanded |
| `FRESING_PT_shots.draw` | 1.12 | 16.80 | 5 Scene & Render |
| `FRESING_PT_xray.draw` | 9.92 | 16.43 | 3 Looks expanded |
| `FRESING_PT_screens.draw` | 2.73 | 16.42 | 5 Scene & Render expanded |
| `FRESING_PT_milling.draw` | 15.92 | 16.33 | 4 Motion expanded |
| `FRESING_PT_cnc_changes.draw` | 3.94 | 15.28 | 4 Motion expanded |
| `FRESING_PT_road_vehicles.draw` | 1.98 | 14.03 | 5 Scene & Render |
| `FRESING_PT_place.draw` | 50.85 | 13.44 | 2 Structure expanded |
| `FRESING_PT_lifting.draw` | 10.22 | 12.66 | Right folded |
| `FRESING_PT_drive.draw` | 2.10 | 12.17 | 4 Motion expanded |
| `FRESING_PT_animation.draw` | 6.43 | 10.47 | 5 Scene & Render |
| `FRESING_PT_spools.draw` | 0.66 | 10.29 | 4 Motion expanded |
| `FRESING_PT_tracks.draw` | 1.93 | 10.06 | 4 Motion expanded |
| `FRESING_PT_wear.draw` | 3.12 | 9.53 | 3 Looks |
| `FRESING_PT_track_sets.draw` | 1.61 | 7.88 | 4 Motion expanded |
| `FRESING_PT_poses.draw` | 5.40 | 7.19 | 4 Motion |
| `FRESING_PT_vessel_motion.draw` | 5.35 | 6.74 | 5 Scene & Render expanded |
| `FRESING_PT_decals.draw` | 2.52 | 5.95 | 3 Looks expanded |
| `FRESING_PT_motion.draw` | 8.90 | 5.77 | Right folded |
| `FRESING_PT_floaters.draw` | 1.34 | 5.13 | 5 Scene & Render |
| `FRESING_PT_cnc.draw` | 4.56 | 4.97 | 4 Motion expanded |
| `FRESING_PT_soil.draw` | 2.75 | 4.94 | 4 Motion |
| `FRESING_PT_props.draw` | 1.74 | 4.86 | 5 Scene & Render expanded |
| `FRESING_PT_cylinders.draw` | 4.29 | 4.71 | 4 Motion |
| `FRESING_PT_cable_run.draw` | 1.72 | 4.10 | 4 Motion expanded |
| `FRESING_PT_platforms.draw` | 3.89 | 3.51 | 4 Motion expanded |
| `FRESING_PT_schemes.draw` | 0.46 | 3.43 | 3 Looks expanded |
| `FRESING_PT_milling_toolpath.draw` | 1.02 | 3.34 | 4 Motion expanded |
| `FRESING_PT_rules.draw` | 1.23 | 3.21 | 3 Looks expanded |
| `FRESING_PT_loops.draw` | 3.12 | 2.86 | 4 Motion expanded |
| `FRESING_PT_welds.draw` | 1.35 | 2.76 | 3 Looks expanded |
| `FRESING_PT_flex.draw` | 1.67 | 2.70 | 4 Motion expanded |
| `FRESING_PT_trails.draw` | 8.14 | 2.67 | 6 Animation expanded |
| `FRESING_PT_patterns.draw` | 5.53 | 2.64 | 2 Structure expanded |
| `FRESING_PT_mechanisms.draw` | 5.59 | 2.17 | 4 Motion expanded |
| `FRESING_PT_swashplates.draw` | 1.64 | 2.01 | 4 Motion expanded |
| `FRESING_PT_jets.draw` | 1.52 | 1.88 | 5 Scene & Render |
| `FRESING_PT_waycover.draw` | 0.80 | 1.88 | 4 Motion expanded |
| `FRESING_PT_watermark.draw` | 0.70 | 1.52 | 6 Animation expanded |
| `FRESING_PT_people.draw` | 4.03 | 1.20 | 6 Animation expanded |
| `FRESING_PT_cnc_rotary.draw` | 0.72 | 1.08 | 4 Motion expanded |
| `FRESING_PT_cnc_coolant.draw` | 0.52 | 0.90 | 4 Motion expanded |
| `FRESING_PT_cutaway.draw` | 1.48 | 0.83 | 3 Looks expanded |
| `FRESING_PT_labels.draw` | 0.83 | 0.81 | 6 Animation expanded |
| `FRESING_PT_clash.draw` | 1.83 | 0.68 | 6 Animation expanded |
| `FRESING_PT_faces.draw` | 2.51 | 0.65 | 3 Looks expanded |
| `FRESING_PT_find.draw` | 0.90 | 0.49 | 3 Looks |
| `FRESING_PT_cnc_tools.draw` | 0.41 | 0.36 | 4 Motion expanded |

### Ship

| Callback | Before | After | Action after the change |
|---|---:|---:|---|
| `FRESING_PT_import.draw` | 118.36 | 2331.77 | 1 Import |
| `FRESING_PT_web3d.draw` | 343.95 | 1226.16 | 5 Scene & Render expanded |
| `FRESING_PT_cables.draw` | 470.34 | 268.41 | 4 Motion expanded |
| `FRESING_PT_looks.draw` | 67.62 | 210.79 | 3 Looks |
| `FRESING_PT_cleanup.draw` | 75.24 | 191.80 | 2 Structure |
| `FRESING_PT_workspace.draw` | 252.50 | 184.76 | Undo |
| `FRESING_PT_structure.draw` | 110.27 | 176.81 | Select many |
| `FRESING_PT_xray.draw` | 59.65 | 129.84 | 3 Looks |
| `FRESING_PT_weather.draw` | 47.59 | 126.68 | 5 Scene & Render expanded |
| `FRESING_PT_parts.draw` | 68.66 | 104.22 | 2 Structure expanded |
| `FRESING_PT_add_list.draw` | 77.43 | 84.46 | Left open |
| `FRESING_PT_scene.draw` | 10.86 | 74.69 | 5 Scene & Render |
| `FRESING_PT_cnc_changes.draw` | 7.86 | 73.63 | 4 Motion expanded |
| `FRESING_PT_vehicle_supports.draw` | 64.67 | 73.04 | 4 Motion |
| `FRESING_PT_left_quick.draw` | 7.68 | 45.28 | Undo |
| `FRESING_PT_motion.draw` | 1.91 | 37.50 | Left folded |
| `FRESING_PT_next.draw` | 26.41 | 30.09 | 1 Import |
| `FRESING_PT_turntable.draw` | 3.93 | 29.06 | 5 Scene & Render expanded |
| `FRESING_PT_swashplates.draw` | 1.70 | 28.24 | 4 Motion expanded |
| `FRESING_PT_milling.draw` | 7.14 | 22.89 | 4 Motion |
| `FRESING_PT_faces.draw` | 2.64 | 21.44 | 3 Looks expanded |
| `FRESING_PT_make.draw` | 6.33 | 19.60 | Left open |
| `FRESING_PT_joints.draw` | 9.16 | 16.46 | 4 Motion expanded |
| `FRESING_PT_road_vehicles.draw` | 8.52 | 15.36 | 5 Scene & Render expanded |
| `FRESING_PT_place.draw` | 24.51 | 15.33 | 2 Structure expanded |
| `FRESING_PT_hub.draw` | 4.48 | 13.21 | 8 Lifting plan expanded |
| `FRESING_PT_animation.draw` | 2.84 | 12.93 | Left folded |
| `FRESING_PT_queue.draw` | 3.89 | 10.63 | 7 Render queue expanded |
| `FRESING_PT_brand.draw` | 3.56 | 10.45 | 6 Animation expanded |
| `FRESING_PT_tabs.draw` | 44.06 | 8.67 | Left open |
| `FRESING_PT_wear.draw` | 49.65 | 8.42 | 3 Looks expanded |
| `FRESING_PT_ground_cut.draw` | 42.60 | 8.09 | 4 Motion expanded |
| `FRESING_PT_decals.draw` | 2.40 | 7.39 | 3 Looks expanded |
| `FRESING_PT_lifting.draw` | 5.54 | 7.27 | Left folded |
| `FRESING_PT_welds.draw` | 2.06 | 7.05 | 3 Looks expanded |
| `FRESING_PT_poses.draw` | 3.53 | 6.76 | 4 Motion |
| `FRESING_PT_screens.draw` | 7.57 | 6.57 | 5 Scene & Render expanded |
| `FRESING_PT_mechanisms.draw` | 7.03 | 6.26 | 4 Motion expanded |
| `FRESING_PT_review.draw` | 3.64 | 6.08 | 6 Animation |
| `FRESING_PT_rules.draw` | 4.05 | 5.67 | 3 Looks expanded |
| `FRESING_PT_shots.draw` | 0.88 | 5.58 | 5 Scene & Render |
| `FRESING_PT_camera.draw` | 4.88 | 5.53 | 5 Scene & Render |
| `FRESING_PT_cnc.draw` | 13.57 | 5.22 | 4 Motion expanded |
| `FRESING_PT_clash.draw` | 1.55 | 5.15 | 6 Animation |
| `FRESING_PT_props.draw` | 3.00 | 5.09 | 5 Scene & Render expanded |
| `FRESING_PT_transporters.draw` | 1.50 | 4.09 | 4 Motion expanded |
| `FRESING_PT_moving_water.draw` | 4.77 | 3.90 | 5 Scene & Render expanded |
| `FRESING_PT_soil.draw` | 5.18 | 3.67 | 4 Motion |
| `FRESING_PT_waycover.draw` | 3.62 | 3.64 | 4 Motion |
| `FRESING_PT_cylinders.draw` | 5.29 | 3.57 | 4 Motion |
| `FRESING_PT_output.draw` | 3.78 | 3.41 | 5 Scene & Render |
| `FRESING_PT_loops.draw` | 2.13 | 3.17 | 4 Motion |
| `FRESING_PT_trails.draw` | 1.83 | 3.10 | 6 Animation expanded |
| `FRESING_PT_milling_toolpath.draw` | 1.47 | 2.93 | 4 Motion expanded |
| `FRESING_PT_track_sets.draw` | 2.31 | 2.20 | 4 Motion |
| `FRESING_PT_patterns.draw` | 7.37 | 2.14 | 2 Structure expanded |
| `FRESING_PT_vehicles.draw` | 1.20 | 1.94 | 4 Motion |
| `FRESING_PT_cable_run.draw` | 1.77 | 1.93 | 4 Motion |
| `FRESING_PT_labels.draw` | 1.27 | 1.65 | 6 Animation expanded |
| `FRESING_PT_spools.draw` | 0.71 | 1.62 | 4 Motion |
| `FRESING_PT_drive.draw` | 3.22 | 1.55 | 4 Motion expanded |
| `FRESING_PT_tracks.draw` | 1.54 | 1.45 | 4 Motion expanded |
| `FRESING_PT_floaters.draw` | 2.01 | 1.26 | 5 Scene & Render expanded |
| `FRESING_PT_schemes.draw` | 0.88 | 1.15 | 3 Looks expanded |
| `FRESING_PT_jets.draw` | 1.42 | 1.06 | 5 Scene & Render expanded |
| `FRESING_PT_people.draw` | 3.91 | 1.03 | 6 Animation expanded |
| `FRESING_PT_flex.draw` | 5.00 | 0.91 | 4 Motion expanded |
| `FRESING_PT_big_ships.draw` | 1.78 | 0.90 | 4 Motion expanded |
| `FRESING_PT_find.draw` | 0.82 | 0.80 | 3 Looks expanded |
| `FRESING_PT_cnc_tools.draw` | 4.13 | 0.77 | 4 Motion expanded |
| `FRESING_PT_cutaway.draw` | 1.55 | 0.68 | 3 Looks expanded |
| `FRESING_PT_platforms.draw` | 5.96 | 0.66 | 4 Motion |
| `FRESING_PT_cnc_rotary.draw` | 1.01 | 0.64 | 4 Motion expanded |
| `FRESING_PT_vessel_motion.draw` | 0.62 | 0.63 | 5 Scene & Render |
| `FRESING_PT_watermark.draw` | 0.93 | 0.56 | 6 Animation expanded |
| `FRESING_PT_visibility.draw` | 3.02 | 0.38 | 2 Structure expanded |
| `FRESING_PT_cnc_coolant.draw` | 1.73 | 0.34 | 4 Motion expanded |
| `FRESING_PT_vessel_work.draw` | 0.70 | 0.23 | 5 Scene & Render expanded |
