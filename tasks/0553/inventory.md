# 0553 – every place a click picks (main 0.2.389, 6 Dec 2026)

Paths under `fresing_render/blender/`. "pick_mode" = 2 Structure's "A click in the view selects a: Subassembly | Part"
(`props.py` 5523, `ui.py` 522). "Blender select" = Blender's own `view3d.select`, so its click cycling applies.

| # | Click | What it picks today | pick_mode? | How | File:function |
|---|---|---|---|---|---|
| 1 | 3D view, left click | Blender selects the object under the mouse; then the app adds the part's **level-1 sub-assembly** (child of the top, wrappers skipped) + all below it; the clicked part stays active; 2 Structure follows | yes | Blender select → msgbus `LayerObjects.active` + depsgraph trigger → `_on_change` (compares `(active, selected)`) → `_on_active_changed` | handlers.py:69 `_on_change`, :116 `_on_active_changed`; logic.py:373 `subassembly_for_pick` |
| 2 | Shift+click | Blender toggle; the handler adds the sub-assembly again, takes nothing away | yes | Blender | as 1 |
| 3 | Ctrl+click | Blender "center + object": picks by **origin**, then the same expansion | yes | Blender | as 1 |
| 4 | Alt+click | Blender's Select Menu of the objects under the mouse (raw object names); the chosen one is expanded | yes | Blender `enumerate` | as 1 |
| 5 | Click a joint arrow / cylinder pin | the empty; its row in the joint / cylinder list | no | Blender + handler | handlers.py:128–140 |
| 6 | Double-click in the view | nothing of the app's (no DOUBLE_CLICK key anywhere) | – | – | – |
| 7 | Right-click / Menu key (outside Full access) | the part under the mouse → `target_of` (part, or its level-1 sub-assembly) selected with the part active; Zoom / Hide / Show only / Show in 2 Structure / Add joint act on the target; "Add a label here" on the part + point | yes | own `scene.ray_cast` (`ops_motion._raycast`, no weld look-through, no box index) | context_menu.py:368 `view_menu`, :113 `pick`, :85 `target_of` |
| 8 | Client view: H / Shift+H | same target, hidden in the view only | yes | own ray | context_menu.py:584–612 |
| 9 | Client view: left click | nothing stays selected (every object `hide_select`, `_hold` clears); `LAST_PICK` remembered; Measure's size uses `target_of(LAST_PICK)` | yes (size) | Blender select, taken back | lock.py:277–330; measure.py:1239 |
| 10 | 2 Structure, a row | **exactly that level**: a sub-assembly row = it + all below, a part row = the part (or all of a "×N" row); `ignore_next` → no expansion | no | own: `tree_index` set → `tree.on_index_changed` → `select_objects` | props.py:760; tree.py:227, :248 |
| 11 | 2 Structure row icons, Zoom to it | `fresing.tree_row` on the row's objects; Shift/Ctrl add | no | own | ops_panels.py:55–121 |
| 12 | 2 Structure row right-click | the row's object → zoom / hide / only | no | own | quiet.py:969 |
| 13 | Exploded views window + a click | after #1, its own msgbus: `clicked` = the part, `current` = `target_of`; a **Level** row lists the chain top → part and sets `current` | yes (`target_of`) | Blender + msgbus | xviews.py:792–839; ui_xviews.py:29 `levels`; ops_xviews.py:164 |
| 14 | Add joint | movers = the selection reduced to the top-most (so a sub-assembly after #1); the axis click = part + face | movers: yes | `hover.pick` | ops_motion.py:26, :232–330 |
| 15 | "Explodes:" line, `_target_subassembly` | active part → `subassembly_for_pick` | yes | – | ops_motion.py:71; panel_cache.py:76 |
| 16 | Cylinders: Pick in the view | the part under the mouse (never its sub-assembly) | no | `hover.pick` | ops_cylinders.py:131–200 |
| 17 | Cylinders: pins, double arm hub / hinge | part + face → axis | no | `hover.pick` | ops_cylinders.py:223–350; ops_doublearm.py:65 |
| 18 | Lift points | part (in the load) + point on the hole axis | no | `hover.pick` | ops_lifting_rig.py:29 |
| 19 | Lifting: Place crane, Hook to here, Set-down | a surface point | no | own ray loop | ops_lifting.py:56, 143, 657, 760 |
| 20 | Cables / tracks / drums | part (+ point / axis) per click | no | `hover.pick` | ops_paths.py:197; ops_tracks.py:153; ops_spool.py:49 |
| 21 | Hoses: Add hose (no click) | `clicked()` = the active part when the selection was a sub-assembly click – **undoes** #1 on purpose | undone | selection | ops_flex.py:52–72 |
| 22 | Shape the route, camera path | dots / the line on screen | no | screen space | ops_route.py:200; ops_camera_path.py:197 |
| 23 | Measure (M) | part + face / edge / corner / axis; welds, floor, slices looked through | no | own ray loop + `decals.through` | measure.py:408–469 |
| 24 | Decals: place | part + CAD face + point; afterwards selects only the part (no `ignore_next`: #1 may still expand it – read, not run) | indirectly | own ray | ops_decals.py:17, 129 |
| 25 | Labels: Add / Move point | part + point | no | `hover.pick` | ops_callouts.py:20 |
| 26 | Place: Pick an edge / mouse move | any mesh + edge; what moves = the top-most selected | indirectly | own ray | ops_place.py:440; place.py:69 |
| 27 | Paint faces | part + CAD face | no | own ray | ops_panels.py:419 |
| 28 | Other pickers (sharp spot, nozzles, CNC zero, tool, ATC pocket, way covers, crane set-up, welds, drawn hose) | part + point / axis | no | `hover.pick` | ops_scene.py:83; ops_coolant.py:67; ops_gcode.py:116 …; ops_waycover.py:71; ops_setup_crane.py:237; ops_welds.py:316; ops_drawn.py:112 |

## Notes
- **One rule, five callers**: `subassembly_for_pick` (level 1 under the effective top, whatever the depth) is asked by
  handlers.py:148, `context_menu.target_of` (and through it xviews, measure, the tour), ops_motion.py:77,
  panel_cache.py:85. A level choice changes all of them at one place.
- The app adds **no** key to `view3d.select`; Blender's own left / Shift / Ctrl / Alt click stay as they are
  (`blender_default.py`). So Blender's click cycling (a second click without moving the mouse = the next object in
  depth) reaches every user.
- `logic.Tree` keeps only parent → children by name: **no depth, no level helper** exists (`level_of`,
  `ancestor_at_level` would be new). Depth is only in the Structure rows (`FRTreeItem.depth`). `ui_xviews.levels` is
  the one chain list (top excluded → part).
- 0341 "One object per sub-assembly": a merged object is ONE object of kind part (`fr_merged`, `fr_members`, face
  attribute `fr_set`); a click selects it and the rule climbs to level 1 like any part; only the hover text knows the
  member under the mouse (`hover.member_at`).
- Rays differ: the right-click ray (`ops_motion._raycast`) neither looks through welds nor uses 0475's box index;
  `hover.cast` does both; Measure looks through welds and slices.
