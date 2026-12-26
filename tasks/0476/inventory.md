# 0476 – Inventory: every row that stands for parts, and what a click does today

Code as on `main` 3 Dec 2026 (0.2.333). "Index" = the list's `*_index` property; the panel row is in the `ui_*.py`
named. Part counts: test crane / mill = the Learning hub's tour sets; Stress = `tools/make_test_stress.py` (11,228
parts, 58 groups); ship = 0465's generator at 100k (98,933 parts, 88 groups). "measured" = counted in this study.

**In one line:** of ~40 lists, three react to a click – the Structure tree (selects), clash rows (select + red + zoom)
and joints / mechanisms (green overlay). Every other list's index has no `update=`: a click only moves the row
highlight and shows the row's settings. 41 of 42 index properties live in `blender/props.py` (welds: `welds.py:217`).
There is no shared "row → parts" helper: each feature has its own (`flex.parts_of`, `paths.parts_of`,
`tracks.parts_of`, `waycover.parts_of`, `cylinders.members`, `linkages.members`, `joints.members`,
`section.target_parts`, `lifting.load_parts`, `logic.parts_in_group`, `sequence.movers`).

| # | Where (panel · list · file:line) | Stands for – parts from | A click today | Parts on a row |
| --- | --- | --- | --- | --- |
| 1 | 2 Structure · tree · `ui.py:515`, index `props.py:4967` `update=_tree_index_changed` → `tree.on_index_changed` (`tree.py:248`) | a subassembly with all below it or a part – `tree.row_objects` | **selects** the visible parts, first one active (`tree.select_objects`); Zoom = `view3d.view_selected` | 1 … whole model; ship's accommodation block 36,505 (measured) |
| 2 | 2 Structure · visibility sets · `ui.py:614`, `props.py:5328` | the parts a set hides / shows | nothing | 1 … thousands |
| 3 | 3 Looks · groups (paint / look groups) · `ui.py:798`, `props.py:4984` | a group's members – `logic.parts_in_group` (a pass over every sortable part per call: 45 ms Stress, ~300 ms ship, measured) | nothing; buttons **Select its parts** (`fresing.group_select`, `ops_main.py:285`) and Show only these | crane 2 – 13; Stress 1 – 3,408; ship 1 – 21,568 (measured) |
| 4 | 3 Looks · Find & sort results · `ui.py:997`, `props.py:5003` | one found part (tick boxes) | nothing; "Select the ticked parts" | 1 per row |
| 5 | 3 Looks · sorting rules · `ui.py:1037`, `props.py:5006` | the parts a rule catches – no helper (the sort plan) | nothing | 0 … thousands |
| 6 | 3 Looks · paint schemes · `ui.py:1080`, `props.py:5008` | the whole model in another scheme | nothing | whole model |
| 7 | 3 Looks · welds · `ui_welds.py:200`, `welds.py:217` | a weld's two parts – `part_a` / `part_b` | nothing (symbols drawn by `weld_symbols`) | 2 |
| 8 | 3 Looks · decals · `ui_decals.py` (no list: one per part) | its part | "Select" (`fresing.decal_select`) | 1 |
| 9 | 5 Scene · cuts (slices) · `ui_section.py:48`, `props.py:5357` | the parts a cut opens – `section.target_parts` | nothing | 1 … whole model |
| 10 | 4 Motion · joints · `ui_motion.py:208/232`, `props.py:5280` `update=_joint_clicked` | the joint's moving set + riders – `joint_show.joint_parts` | **green overlay** + arrow (`joint_show.show`), never a selection | crane Boom: the boom and what rides on it; ship 12 joints (sets not counted) |
| 11 | 4 Motion · mechanisms · `ui_motion.py:650`, `props.py:5292` `update=_mechanism_clicked` | the links – `joint_show.mechanism_parts` | **green overlay** | a few – tens |
| 12 | 4 Motion · cylinders · `ui_motion.py:484`, `props.py:5288` | barrel + rod (+ stages) – `cylinders.members` | nothing; "Select parts" (`ops_cylinders.py:76`) | 2 – 6 |
| 13 | 4 Motion · poses · `ui_motion.py:733`, `props.py:5300` | every joint's value (whole model) | nothing (Go to pose) | whole model |
| 14 | 4 Motion · lead motions · `ui_lead_motions.py:156`, `props.py:5303`; its rows `:204` | the joints of its rows → their moving sets | nothing (rows below) | tens – thousands |
| 15 | 4 Motion · milling bits · `ui_machining.py:91`, `props.py:2035` | the bit's part | nothing | 1 |
| 16 | 4 Motion · CNC tools / pockets · `ui_gcode.py:295/444/479`, `props.py:2574/2615` | the tool's part / the pocket's part | nothing | 1 |
| 17 | 4 Motion · way covers + sections · `ui_waycover.py:86/108`, `props.py:5407/3637` | a section's parts – `waycover.parts_of` | nothing; "Select the section's parts" | mill: 1 – 4 per section |
| 18 | 4 Motion · hoses / drag chains · `ui_flex.py:256`, `props.py:5419` | the hose or every chain link – `flex.parts_of` | nothing; "Select" (`fresing.flex_select`) | 1 (hose) – hundreds (chain links) |
| 19 | 4 Motion · cables + contacts + riders · `ui_paths.py:432/514/374`, `props.py:5422/3336/3404` | the cable part; a contact's carrier; a rider – `paths.parts_of` | nothing | 1 – tens |
| 20 | 4 Motion · drums / carousels · `ui_spool.py:92`, `props.py:5424` | the spool part(s) and followers | nothing | 1 – 5 |
| 21 | 4 Motion · tracks + wheels · `ui_tracks.py:93/128`, `props.py:5427/3588` | every link / pad – `tracks.parts_of`; a wheel | nothing | 1 – hundreds |
| 22 | 4 Motion · coolant nozzles · `ui_coolant.py:81`, `props.py:2366` | the nozzle part | nothing | 1 |
| 23 | 4 Motion · person actions · `ui_people.py:131`, `props.py:479` | the person + the part it works on | nothing | 1 – 2 |
| 24 | 5 Scene · vessel "Stays still" / thrusters · `ui_vessel_motion.py:113/185`, `props.py:3883/3827` | a subassembly kept still; a thruster part | nothing | 1 – thousands |
| 25 | 5 / 6 · saved scenes (shots) · `ui_motion.py:798`, `props.py:5330` | a camera + visibility (whole model) | nothing | whole model |
| 26 | 6 Animation · steps · `ui_motion.py:1146`, `props.py:1846` | what the step moves – `sequence.movers`, a joint's set, a fade's parts | nothing | 1 – thousands |
| 27 | 6 Animation · labels (callouts) + picture cards · `ui_callouts.py:58/113`, `props.py:5344/1910` | the label's part | nothing; "Select part" | 1 |
| 28 | 6 Animation · trail lines · `ui_fade.py:86`, `props.py:5354` | the part that leaves the trail | nothing | 1 |
| 29 | 6 Animation · clash check rows · `ui_clash.py:152/164`, `props.py:3712` `update=_clash_row_picked` → `clash.show_row` | the two parts (stored by object name) | **time line to the deepest moment, both selected, red overlay, zoom** | 2 |
| 30 | 7 Render queue · `ui_motion.py:1453`, `props.py:5374` | a job (whole model) | nothing | – |
| 31 | Lifting · cranes, loads, lift points · `ui_lifting*.py`, `ops_lifting.py:402/419` | the load's parts – `lifting.load_parts`; the crane | nothing | 1 – thousands |
| 32 | Measurements (top-bar popover) · `ops_measure.py:261/295` | two points on parts | nothing | 2 |
| 33 | Import settings rows / tree · `import_settings.py:1294/1417` | parts not made yet (the cache) | – (no objects yet) | – |
| 34 | Right-click menu · `context_menu.py` "Zoom to it" (`context_menu.frame`) | the part under the mouse | zooms by boxes, no selection – works in the Client view | 1 |

**Draw handlers that can be on at the same time** (all `POST_VIEW` / `POST_PIXEL` in the 3D view): clash red
(`clash.show_red`), lesson part looks + side-panel pointer (`highlight.py`), joint_show, weld picking (`ops_welds`),
picker hover magenta (`hover.py`), weld symbols, measurements, lifting overlays, people, route shaping (`ops_route`),
place pop-ups, hub progress, lesson card, gpu choice, editors.

**Client view:** parts cannot be selected there (`lock.py`), so a selection shows nothing; an overlay and
`context_menu.frame` work. `lifting_rig_out.py:367` takes pictures with `screen.screenshot_area` – an overlay that is
on would be in them.

**Keys and rows (Blender 5.2.3):** a `UIList` row has no hover callback (only a tooltip through an operator's
`description`); Ctrl+click on a list row is Blender's rename; Esc in a 3D view goes to the "Frames" keymap first (add it
there with `head=True`, as `form_window.py` does).
