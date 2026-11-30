# 0436 – coverage of the first wave (made by `coverage.py` on v0.2.295)

Which jobs reach each entry of `core/functions.py` if the persona does the job the obvious way. The helpers never see
this list (it would steer them); the worker compares it with what each helper really used (its rows and its "used"
list) and names what the wave did not reach. Job ids: see the task file, "First wave".

Test-tour passes (every stop's Go + OK / Problem, by the tour's own sets, ~33 stops each):
T1 `crane` (33) · T2 `looks faces decals welds cutaway measure mill marine finishes served vessel weather props import
cylinder` (32) · T3 `linkage waycover waycover2 hoses chains cables flex_avoid flex_drawn spool tracks sea_cable
vessel_work moving_cable swivel copies update mesh lifting crane_setup lifting_make` (32) · T4 `clash sequence
productvideo sequenceframe people place copy operator gantry tools marks atc doublearm rotary4 rotary5 toolpath air
coolant liquid4 liquid5 liquid liquid_lab house` (34).

```
235 functions, 40 jobs, 8 personas {'N': 6, 'S': 6, 'E': 6, 'A': 7, 'C': 5, 'O': 4, 'L': 3, 'I': 3}
jobs per function: {2: 200, 3: 29, 4: 4, 5: 1, 6: 1}
tour sets used by a job: 59 of 59; not by a job: none (all 59 in the 4 tour passes)
learning modes: {'view': 5, 'show': 5, 'build': 5}
```

| function | family | jobs |
|---|---|---|
| `animation.add` | animation | N1 A1 |
| `animation.back_to_cad` | animation | E4 A1 |
| `animation.brand` | video | S3 A2 |
| `animation.build` | animation | N1 N3 S1 A1 L3 |
| `animation.camera_path` | animation | A1 A7 O4 |
| `animation.cards` | video | S3 A2 |
| `animation.clash` | animation | E4 A7 |
| `animation.clash_model` | animation | E4 A7 |
| `animation.fade` | animation | E4 A1 |
| `animation.finishing` | video | S3 A2 |
| `animation.graph_keys` | animation | A1 A7 |
| `animation.joint_step` | animation | N1 A1 |
| `animation.labels` | video | S3 A2 |
| `animation.lead_motion_step` | animation | S3 A1 O4 |
| `animation.motor` | animation | E5 A1 |
| `animation.music` | video | S3 A2 |
| `animation.people` | animation | S4 A2 |
| `animation.product_video` | animation | S3 E4 |
| `animation.sequence` | animation | E4 A7 |
| `animation.trails` | animation | E4 A1 |
| `animation.vessel_step` | animation | O2 O4 |
| `animation.watermark` | video | S3 A2 |
| `animation.weather_change` | animation | N4 A3 |
| `animation.weather_step` | animation | A3 O4 |
| `cnc.acceleration` | cnc | C1 C5 |
| `cnc.air` | cnc | C1 C5 |
| `cnc.atc` | cnc | C2 C5 |
| `cnc.coolant` | cnc | C1 C3 |
| `cnc.doublearm` | cnc | C2 C5 |
| `cnc.gcode` | cnc | C1 C2 |
| `cnc.liquid` | cnc | C3 C5 |
| `cnc.machine` | cnc | C1 C4 |
| `cnc.rotary4` | cnc | C3 C5 |
| `cnc.rotary5` | cnc | C3 C5 |
| `cnc.toolchange_hand` | cnc | C2 C5 |
| `cnc.toolchange_person` | cnc | C2 C5 |
| `cnc.tools` | cnc | C1 C2 |
| `flex.avoid` | machines | E2 A7 |
| `flex.chain_fill` | machines | E2 A7 |
| `flex.chain_types` | machines | E2 A7 |
| `flex.draw_chain` | machines | E2 A7 |
| `flex.draw_hose` | machines | E2 A7 |
| `flex.id_band` | machines | E2 A7 |
| `flex.kinds` | machines | E2 A7 |
| `flex.replace_cad` | machines | E2 A7 |
| `flex.route` | machines | E2 A7 |
| `help.about` | help | I1 I3 |
| `help.backups` | help | N2 A4 I2 |
| `help.blender_all` | help | A1 I3 |
| `help.blender_editors` | help | A1 I3 |
| `help.blender_keys` | help | S1 I2 |
| `help.demo` | help | S5 I3 |
| `help.demo_kits` | help | S5 I3 |
| `help.first_setup` | help | N1 I1 |
| `help.fr_mark` | help | N1 I1 |
| `help.newer_project` | help | S1 I2 |
| `help.pc_check` | help | I1 I3 |
| `help.project_names` | help | N2 E1 I2 |
| `help.quiet_menus` | help | A1 I3 |
| `help.quiet_window` | help | N1 S6 |
| `help.right_click` | help | S1 S6 |
| `help.settings` | help | I1 I3 |
| `help.show_panel` | help | N1 S6 |
| `help.start_here` | help | N1 S6 |
| `help.tools` | help | I1 I3 |
| `help.tour` | help | N1 I3 C5 |
| `help.updates` | help | I1 I3 |
| `help.welcome` | help | N1 I3 |
| `help.whats_new` | help | N5 I3 S6 |
| `help.windows` | help | L2 I1 |
| `house.import` | house | A5 N6 |
| `house.toolbox` | house | A5 N6 |
| `import.again` | import | E1 E6 |
| `import.drop` | import | N2 E1 E6 |
| `import.export_mesh` | import | E3 E4 E6 |
| `import.mesh` | import | E1 E6 |
| `import.step` | import | N2 E1 |
| `import.two_copies` | import | E1 E6 |
| `import.up_axis` | import | E1 E6 |
| `import.update` | import | E1 E6 |
| `joints.cad_position` | motion | E2 E5 |
| `joints.couplings` | motion | E2 E5 O1 |
| `joints.hover` | motion | E2 A7 |
| `joints.move` | motion | N1 E2 |
| `joints.rotate` | motion | N1 E2 |
| `joints.slide` | motion | N3 E2 |
| `joints.stack` | motion | N1 E2 |
| `learn.build` | help | N1 N3 C5 |
| `learn.fresing_projects` | help | N4 I3 |
| `learn.hub` | help | N1 S1 S6 |
| `learn.list` | help | N3 N5 |
| `learn.next` | panel | N5 I3 S6 |
| `learn.question` | panel | N3 N5 S6 |
| `learn.show_me` | help | N1 N3 N4 C5 |
| `learn.window` | help | N1 N3 N4 |
| `lifting.chart_entry` | lifting | L2 L3 |
| `lifting.clearance` | lifting | L1 L3 |
| `lifting.cog` | lifting | L1 L3 |
| `lifting.crane_setup` | lifting | L2 L3 |
| `lifting.data_box` | lifting | L1 L3 |
| `lifting.first_use` | lifting | L1 L3 |
| `lifting.hang` | lifting | L1 L3 |
| `lifting.hook` | lifting | L1 L3 |
| `lifting.load` | lifting | L1 L3 |
| `lifting.make` | lifting | L2 L3 |
| `lifting.path` | lifting | L1 L2 L3 |
| `lifting.place` | lifting | L1 L2 |
| `lifting.reeve` | lifting | L1 L3 |
| `lifting.rig` | lifting | L1 L3 |
| `lifting.setup` | lifting | L1 L3 |
| `lifting.sheet` | lifting | L1 L3 |
| `lifting.zones` | lifting | L1 L3 |
| `looks.adjust` | looks | E3 A6 |
| `looks.carbon` | looks | E3 A6 |
| `looks.cutaway` | looks | E4 A6 |
| `looks.decals` | looks | E3 A6 |
| `looks.faces` | looks | E3 A6 |
| `looks.find` | looks | E1 A6 E6 |
| `looks.finishes` | looks | E3 A6 |
| `looks.light_look` | scene | N2 A6 N6 |
| `looks.marine` | looks | A3 O2 |
| `looks.materials` | looks | N2 N3 |
| `looks.own_materials` | looks | E3 A6 |
| `looks.picker` | looks | N2 E3 A6 |
| `looks.rule_sets` | looks | E1 A6 E6 |
| `looks.rules` | looks | E1 A6 E6 |
| `looks.rust` | looks | E3 A6 |
| `looks.schemes` | looks | S4 A6 |
| `looks.weld_cad` | looks | E3 A6 |
| `looks.weld_copy` | import | E3 A6 |
| `looks.weld_list` | looks | E3 A6 |
| `looks.weld_symbols` | looks | E3 A6 |
| `looks.welds` | looks | E3 A6 |
| `looks.xray` | looks | E4 A6 |
| `machines.chains` | machines | E2 A7 |
| `machines.cylinder` | machines | E2 A7 |
| `machines.hoses` | machines | E2 A7 |
| `machines.mechanism` | machines | E2 A7 |
| `machines.tracks` | machines | E5 A7 |
| `machines.waycover` | machines | E5 A7 |
| `machines.waycover_two` | machines | E5 A7 |
| `milling.chips` | milling | N3 C1 |
| `milling.cut` | milling | N3 C1 |
| `milling.cut_look` | milling | C1 C3 |
| `milling.fast_map` | milling | C4 C5 |
| `milling.from_cnc` | milling | C1 C5 |
| `milling.marks` | milling | C1 C4 |
| `milling.toolpath` | milling | C4 C5 |
| `milling.workpiece` | milling | N3 C1 C4 |
| `motion.lead_motions` | motion | N1 S1 A1 |
| `offshore.cables` | offshore | O1 O4 |
| `offshore.moving_cable` | offshore | O2 O4 |
| `offshore.sea_cable` | offshore | O2 O4 |
| `offshore.served_cable` | offshore | O1 O4 |
| `offshore.settle` | offshore | O2 O4 |
| `offshore.spool` | offshore | O1 O4 |
| `offshore.swivel` | offshore | O1 O4 |
| `offshore.thrusters` | offshore | S5 O2 |
| `offshore.vessel_motion` | offshore | S5 O2 |
| `offshore.vessel_work` | offshore | S5 O2 |
| `panel.client_view` | panel | S1 I2 |
| `panel.colleague_workspace` | panel | S1 I2 |
| `panel.essentials` | panel | N1 I3 |
| `panel.families` | panel | N5 I3 |
| `panel.left` | panel | N1 S6 |
| `panel.make` | panel | N2 N3 S2 A4 |
| `panel.more_workspaces` | panel | E3 I3 |
| `panel.next` | panel | N1 S6 |
| `panel.own_workspaces` | panel | I1 I2 |
| `panel.sections` | panel | N1 S6 |
| `panel.setup_window` | panel | E2 E5 C1 |
| `panel.task_workspaces` | panel | S1 A1 I3 |
| `panel.workspace` | panel | N5 I3 |
| `panel.workspace_stars` | panel | N5 S6 |
| `paths.cable_kinds` | offshore | O1 O4 |
| `paths.draw_cable` | offshore | O1 O4 |
| `poses.explode` | motion | N1 E4 |
| `poses.pose` | motion | E2 A7 |
| `queue.schemes` | queue | S4 A4 |
| `queue.start_later` | queue | S3 A4 |
| `queue.still` | queue | S3 S4 A4 |
| `queue.time_test` | queue | S3 A4 |
| `queue.video` | queue | N3 S3 A2 A4 L3 O4 |
| `scene.blur` | scene | N2 S4 |
| `scene.camera` | scene | N2 A1 |
| `scene.hail` | scene | A3 O4 |
| `scene.heat` | scene | S5 A3 |
| `scene.light` | scene | A6 N6 |
| `scene.lightning` | scene | N4 A3 |
| `scene.night` | scene | N4 S5 A3 |
| `scene.props` | scene | S4 A2 |
| `scene.props_detail` | scene | S4 A2 |
| `scene.render_view` | scene | N2 A4 |
| `scene.save` | scene | N2 S4 |
| `scene.sea_ground` | scene | A3 O2 |
| `scene.sea_mist` | scene | S5 A3 |
| `scene.shapes` | scene | N2 S4 |
| `scene.start_scene_save` | scene | S4 A1 |
| `scene.still` | scene | N2 N4 N6 |
| `scene.surroundings` | scene | S4 S5 A5 O2 |
| `scene.turntable` | scene | S3 A4 |
| `scene.weather` | scene | N4 A3 A5 N6 |
| `scene.weather_presets` | scene | N4 S5 A3 |
| `settings.assets` | help | I1 I3 |
| `settings.exports` | help | N2 A4 I1 |
| `settings.graphics` | help | I1 I3 |
| `settings.keys` | help | A1 S6 |
| `settings.locations` | help | I1 E6 |
| `structure.cleanup` | import | E1 E6 |
| `structure.copy` | import | E1 E6 |
| `structure.move` | import | E1 E6 |
| `structure.place` | import | E1 E6 |
| `structure.remove` | import | E1 E6 |
| `structure.tree` | import | N2 E1 |
| `structure.visibility` | import | S1 E1 |
| `usage.declutter` | panel | N5 S6 |
| `usage.favourites` | panel | N5 S6 |
| `usage.my_usage` | help | N5 S6 |
| `usage.profiles` | help | N5 I1 |
| `view.measure` | scene | S1 E4 |
| `view.size` | scene | S1 E4 |
| `web.export` | web | S2 O3 |
| `web.film` | web | S2 O3 |
| `web.lead_motions` | web | S2 O3 |
| `web.light` | web | S2 A6 |
| `web.marine_detail` | web | O3 O4 |
| `web.moving` | web | O3 O4 |
| `web.page_views` | web | S2 O3 |
| `web.phone` | web | S2 O3 |
| `web.player` | web | S2 O3 |
| `web.surroundings` | web | S2 O3 |
| `web.tools` | web | S2 O3 |
| `web.under` | web | O3 O4 |
| `web.view_names` | web | S2 O3 |
| `web.welds` | web | E3 A6 |
