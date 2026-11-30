# 0414 – Open points re-check (findings only): old reports' loose ends on today's app

> **Lead 30 Nov – fix tasks:** G1 → 0430 · G2 → 0381a (paste line 29 Nov 00:5x) · G3 → 0431 · G4 → 0432 · G5 → 0433 ·
> G6 → 0426 · G7 → 0434 · G8 later (each file when its lane next changes it).

**Who:** worker · **Status:** done – findings · **Branch:** `claude/keen-feynman-piq0pf` (the session's own) (task file + report only,
`[skip ci]`)
**Started by:** lead, 29 Nov 2026 · **Model:** Opus · effort High
**Area:** none – findings only, no code on `main`. Work on the **newest `v0.2.*` tag at your start** (0.2.294 or newer –
say which). Small check scripts may go in `tasks/0414/` on your branch.

## Goal

Earlier reports left open points that never became a task. Many may be fixed by later work, some may have grown. Find
out for each one: **still there? how big today? which lane and file?** – so the lead can brief one fix wave (after hunt
10's fixes) instead of carrying a long list.

## The list (read each report's "Open points" section first: `awk '/^\*\*Open points/{p=1} p' tasks/NNNN-*.md`)

| # | From | Point |
| --- | --- | --- |
| 1 | 0215 row 21 | the last ~12 ms |
| 2 | 0219 | free-form edges; snap only in Faces mode |
| 3 | 0244 | an open fold's dashed line runs to the bottom of the function's frame (prototype only – check it is not in the app; note only) |
| 4 | 0242 | a stream read ends in a time-out |
| 5 | 0179 | pan with "upright" ~1.3× slow |
| 6 | 0105 | packed normals |
| 7 | 0058 | motion blur |
| 8 | 0096 | exact normals +33 ms |
| 9 | – | cables in wind |
| 10 | 0103 | spindle acceleration |
| 11 | 0142 | export +2 min on the demo |
| 12 | 0158 | pure black is read as "not given" |
| 13 | 0233 | `sequence` small at the start; `night` has no floodlit spot |
| 14 | 0257 | drops pass through the block's walls |
| 15 | 0270 | grille on a thick part shows its back face |
| 16 | 0327 | float32 matrices (~180 MB, little gain) – re-measure the gain only |
| 17 | 0346 | liquid in T-slot undercuts; drops through way covers |
| 18 | 0348 | the use bar is in the 3D view only |
| 19 | 0378 | between frames ~10 % slower |
| 20 | 0387 | no tour stop for Graph-Editor edit keys |
| 21 | 0366 | the `.children` table from 0372's report (which follow-ups per lane are still open) |
| 22 | 0062 | its follow-ups (report's open points) |

Leave out what other tasks already own: 0154 water effects on the page (→ 0407 / 0312), 0368 square groove round a pipe
(→ 0370), 0369 sea colour on the page (→ 0382), Solid-view speed on the Stress model (→ **0415**), hunt 9 rows 18 + 20
(→ 0287), and anything in hunt 10's scope (0411) – if a point turns out to be one of 0411's rows, say so and stop there.

## For each point

- **Still there?** yes / partly / fixed by (task / version) / can't tell (why). Repeat it the way the report did, on the
  tag; a measured point gets today's number next to the old one (same machine type, say which).
- **Size:** who notices it (sales / CAD engineer / animator / nobody yet), how often, cost to fix (S / M / L), risk.
- **Where:** lane, files (check they exist today), and whether a running or waiting task holds them (block below).
- **Proposal:** fix now / fold into task NNNN (name it) / later – and for "later", say what it saves, what it could break,
  and when it becomes worth it. Never "drop".

## Report

An **"In short (for the owner)"** list at the top (what is still real and worth doing). The table with the columns above.
Then proposed **fix tasks grouped by lane** (G1, G2 …) so two never share a file, model · effort each, with the files
held by running tasks named so the lead can order them. No fixes.

## Done when

- [x] All 22 points checked on a tag (or "can't tell" with the reason); measured points with today's numbers
- [x] Fix tasks grouped by lane; report filled in, pushed to the branch with `[skip ci]`; TASKS.md row "done – findings"

**Running beside it (29 Nov 23:2x – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0398** coolant idle cost (`liquid.py`, `pccheck/stress.py`) – holds the version claim (0.2.295) ·
**0381a** hide_viewport (`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`,
`surroundings.py`, `lifting.py`, `lifting_path.py`, `lifting_zones.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`)
– done, waits for the claim · **0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`,
`web/fr_tools.js`) – done, waits for the claim · **0400** CI (`.github/workflows/tests.yml`, `tools/ci_*.py`) – done,
waits for the claim · **0399** small follow-ups (`setup_crane.py`, `ops_motion.py`, `__init__.py`, `tools/make_test_mill.py`
+ the test-mill STEPs, `tools/machine_parts.py`) · **0359** assets P6 (`assets.py`, `ops_assets.py`, `ui_assets.py`,
`assets_looks.py`) · **0408** cable-lay sea side (`core/catenary.py`, `paths_sea.py`, `paths.py`, `core/paths.py`,
`core/flex_fit.py`) → **0409** drum side (`spool.py`, `core/spool.py`, `paths.py` drum entry) · **0410** picker names
(`ui_material_picker.py`) · **0411** hunt 10 (no code; branch `claude/charming-darwin-uzpcg4`) · **0412** Lifting L7 (new
`lifting_plan*` / `lifting_drawing` / `dxf` files, `ui_lifting.py`; `lifting_zones.py` after 0381a) · **0350a** old-project
cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`, `ops_waycover.py`;
`handlers.py`, `joints.py`, `machining.py` after 0381a) · **0413** house re-pin (`tests/data/house/`, the example house,
the tour's house stop) · waiting: **0397 → 0401** Sea S0 / S1 (`surroundings.py`, `core/sea.py`) after 0381a, **0358**
assets P4 (`installer/`, `tools/build_release.py`, `tools/release_tools.py`) after 0400. **Monday 30 Nov: 0340** (import +
looks: `importer/`, `build.py`, `core/part_types.py`, `materials.py`, the import popup), then 0342 → 0341 → 0345.
Research beside each other (no code on `main`): **0414** open-points re-check · **0415** Stress view speed · **0416**
baseline readiness · **0417** next Blender version.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Opus, effort High), 29 Nov 2026. Checked on the tag **`v0.2.294`** (5e0586d0),
on the 4-core web machine (Intel Xeon, 15 GB, no graphics card), Blender 5.2.3 as a Python module. Branch
`claude/keen-feynman-piq0pf` (the session's own branch; the brief named `task/0414-open-points-recheck`).

**What changed:** nothing in the app. This report, five check scripts in `tasks/0414/` (`p1_marine.py`, `p8_normals.py`,
`p13_sets.py`, `p15_grille.py`, `p21_children.py`, each says how to run it) and three small pictures `tasks/img/0414_*`.

### In short (for the owner)

- **Two points are bigger than their reports said:**
  - **A slow-down hidden in the "hide" task that waits to merge (0381a).** Each part it hides now also asks Blender for
    the part's children – 2.5 ms per part on an 11,000-part model (measured). Hiding 5,000 parts: about 10 s of the
    ~20 s 0381a itself measured. Easy to fix before or right after it merges. The same kind of slow call is still in
    eleven other places (0372's list, all still there): e.g. a mechanism on a big model, X-ray on many parts, a
    section before every render.
  - **The 3D-page panel makes every click slower on a real model.** With the Web 3D panel (or Make > 3D page) open,
    each click, selection or frame change costs ~80 ms on the small demo (870 parts) – 0215 left 12 ms on a 69-part
    scene. Fix with the next 3D-page task (after 0382).
- **Worth fixing, small:**
  - The **grille / perforated look on a thick part** shows a moiré of its front and back holes, and its sides are
    perforated too (picture). Anyone who puts it on a vent or speaker grille drawn as a solid sees it.
  - **Black marker bands** on a served cable come out yellow (pure black counts as "not set").
  - **Spindle run-up is not in the cycle time**: every M3 / M4 / speed change takes 0 s. A program with 10 tool changes
    runs maybe 10–50 s faster in the app than on the machine (an expectation: real spindles take ~1–5 s).
  - The **sequence learning set** still starts with the model small at the bottom edge of the picture.
- **Still real but later** (nobody has asked, or the cost is small): motion blur, cables swaying in wind, coolant drops
  through block walls and way covers, liquid in T-slot undercuts, the lift use bar in videos, measuring free-form edges
  on the 3D page, a slightly slow pan on a phone, packed normals (smaller pages), the clash check between frames ~13 %
  slower, 180 MB of clash memory, the exact milling normals +34 ms.
- **Already fixed:** "Model updated" twice (0389); the night learning set is no longer near-black (the crane is lit).
  0244's dashed line is not in the app (the prototype was never built in).

### The 22 points

Who notices: **S** sales, **E** CAD engineer, **A** animator, **–** nobody yet. Cost S / M / L. "Held by" = a running or
waiting task holds the file (block above; 0411's fix groups F1–F12 named where they take the file).

| # | Point (from) | Still there? – today's numbers | Who / how often | Cost · risk | Lane · files (held by) | Proposal |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | The Web 3D panel's estimate after each click (0215 row 21) | **Yes, larger.** `web3d.marine_estimate` is worked out again after every scene change (`_kept` keys on `_CHANGES` + the frame). Small public demo (870 parts, 73 bakes): **median 81 ms (44–104) after a selection change, 67 ms after a frame change**, 0.03 ms when nothing changed (`p1_marine.py`). 0215: 12 ms on a 69-part scene. Profile (5 calls, 64 ms each): `own_share_key` / `_object_attrs` 26 ms, `needs_own_bake` / `marine_looks.nodes_of` 15 ms, `objects` + `light_targets` 8 ms, `_mesh_area` 5 ms – every shown part, every time | E / A: every click while Web 3D or Make > 3D page is open on a model of hundreds of parts; a lag | S–M · low (a per-part key that only changes with the part's materials / mesh) | Web 3D · `blender/web3d.py` (**0382**) | Fix: **G1** after 0382 merges |
| 2 | Measuring on the page: edges between two free-form faces; snap only in Faces mode (0219) | **Yes.** `core/web3d_faces.edges` keeps only edges with a face row on one side (line 233); `fr_tools.js` `edgeAt` finds edges from the hovered face's row and is only called with `st.mode === 'faces'` (1221, 1284, 1293) | E measuring a cast or free-form part on a sent page; rare | M · low | Web 3D · `core/web3d_faces.py`, `blender/web3d.py`, `web/fr_tools.js` (**0382**) | Later: saves a "can't pick that edge" for cast parts; worth it when a customer measures free-form parts on a page. Could ride along with G1 |
| 3 | An open fold's dashed line to the frame's bottom (0244, prototype) | **Not in the app.** 0244's overlay (green frame, dashed fold line) was never built in: no draw handler or dash in `panels.py` / `ui*.py`; the full change of 0244's plan has no task yet (TASKS.md line 64) | – | – | – | Note only |
| 4 | A page waiting on a never-ending read ends in a time-out (0242) | **Yes, by design.** `_HOLD` (core/web3d_env.py ~628) stops after 30,000 reads or the first picture; a page that waits on a stream keeps the browser's clock still and `read_page` raises "did not finish in N s" → the PC-check lines say "not counted". No check page streams | – (only a future page with a stream, e.g. a video texture) | S · low | Web 3D · `core/web3d_env.py` (**0382**) | Later: when a page first reads a stream, report "time-out" as its own state |
| 5 | Pan on a phone held upright ~1.3 × slow (0179) | **Yes** (code unchanged): `OrbitControls` pans by the whole canvas height (`screenSpacePanning`, fr_page.js 1565) while the view is framed in the free area (`setViewOffset`, 2353). Not measured on a phone (expectation from the numbers, as 0179) | S showing a page on a phone; every pan, small | S · low (a patched pan scale) | Web 3D · `web/fr_page.js` (**0382**) | Fold into G1 (one line where the free area is known) |
| 6 | Packed normals (0105) | **Yes.** Normals go as int8 (`KHR_mesh_quantization`, core/web3d.py 251) through meshopt without the OCTAHEDRAL filter (filters only on animation, 748). 0105's estimate: normals 2.97 MB of the Heavy 17 MB, the gain a part of that – not measured | S sending pages; every page, a few % of its size | S–M · low (three.js' meshopt decoder has the filter) | Web 3D · `core/web3d.py` (free) | Later: worth it when page size matters again (e-mail limits); not with 0382's light work |
| 7 | Motion blur (0058; study 0069 #6) | **Not offered anywhere**: no `use_motion_blur` in the app; hose / cable shapes exist per whole frame only | A / S: every video with a turning spindle or fast moves (stop-motion look) | L · medium (study 0151: deforming blur 5–10 × slower; handler-driven things – milling mesh, mechanisms, flex and cable shapes – need in-between moments) | Scene & Render + flex / cables · `render.py`, `flex.py`, `paths.py` (**0408 / 0409**) | Later, as its own small study + build: blur only rigid moving parts first (spindle, joints), never the milled block |
| 8 | Exact milling normals +33 ms (0096) | **Yes, unchanged: +34 ms.** Toolpath test cut, 28,692 triangles (`p8_normals.py`): `cut_normals.corner_normals` today **98 ms**, the 0.2.75 code (before 0096) on the same mesh **64 ms** (0096: 81 → 114 ms). At detail Normal (48,666 triangles): 199 ms | – (runs once 0.3 s after scrubbing stops, and before a render) | S · low | CNC / milling · `core/cut_normals.py` (free) | Later: only if bigger milled blocks make the sharp shading come visibly late |
| 9 | Cables in wind (0081 "not in this task") | **Not there.** The weather has wind (Beaufort + direction, `core/weather.py` 28–84) but no cable, hoist wire, hose or hanging load reads it | A / S: storm or North Sea weather at sea – rain driven sideways while the hook wire hangs straight | M–L · medium (a side load in the catenary / flex solvers, sway over time, the clash check) | Cable paths / flex · `core/catenary.py`, `paths_sea.py`, `paths.py` (**0408 → 0409**), `core/flex.py` | Later: after 0408 / 0409; worth it when the owner makes storm videos with hanging loads |
| 10 | Spindle acceleration (0103) | **Yes.** `core/gcode.py`: a spindle start or speed change is a `SPINDLE` move with no time (832); `plan_accel` times only the axes. A program with N spindle starts / changes is short by N × the run-up (expectation: ~1–5 s each, machine-dependent) | E / S quoting a cycle time from the app; every program with tool changes | S · low (a "spindle run-up, s" setting, a pause at each start / change when acceleration is on) | CNC · `core/gcode.py` (free), `ui_gcode.py` (free), `props.py` (shared, additive), `blender/gcode.py` (**0350a**) only if the bake needs it | Fix: **G5** (after 0350a if `blender/gcode.py` is touched) |
| 11 | The web export ~2 min longer on the demo (0142) | **Can't tell as reported**: the demo that showed it (the cable-lay spread) is private since 0247 (0.2.188). The cost's cause is unchanged: the export's pass through the frames reads every cable and link at each frame (`web3d.Job._motion`, `_drawn.read`, web3d.py ~1960). The public demo has one moving wire | – on the public app | – | Web 3D · `blender/web3d.py` (**0382**) | Later: measure in the private kit when its export is next timed (owner's private workflow) |
| 12 | Pure black = "not given" (0158) | **Yes.** `cable_looks.py` 569–573: a colour shorter than 1e-6 takes the library's; `served_props` passes (0, 0, 0) through, so a black band renders traffic yellow, a black yarn the library's black | A wanting black bands; rare | S · none (store at least 1e-6 per channel) | Cable looks · `blender/cable_looks.py` (free; not one of 0408's files) | Fix: **G6** |
| 13 | Learning sets: `sequence` small at the start; `night` without a floodlit spot (0233) | **sequence: yes** – the step's first frame shows the assembled part ~1/8 of the picture wide at its lower edge (`tasks/img/0414_sequence_start.jpg`; set unchanged since 0.2.213). **night: partly fixed** – the crane is lit (mean brightness 0.28, 9 % of pixels > 0.5, `tasks/img/0414_night.jpg`), no longer near-black; the masts and their pool of light are still outside the frame (`p13_sets.py`, 480 × 270, 24 samples) | Learners opening the set; once each | S · low (a camera move in the set's build) | Tour sets · `blender/tour.py` (**0413** has the house stop there) | Fix: **G7** after 0413 (additive in the set's build) |
| 14 | Coolant drops pass through the block's walls (0257) | **Yes.** `core/coolant.splash` ends a drop only below `floor` or past `FAR` (741–742); the liquid's own drops (0346/0347) land on its charts, the splash's do not | A: close-ups of pocket milling with flood; drops leave the pocket sideways through the wall | M · low (test each drop against the cut block's height – the liquid's "table" chart has it) | CNC / coolant · `core/coolant.py`, `blender/coolant.py` (free; **0398** holds `liquid.py`) | Later: with the next coolant task after 0398 / F9 |
| 15 | Grille on a thick part shows its back face (0270 / 0274; the guide says so) | **Yes** – 20 mm plate at 40°: the front and back hole grids overlap into a moiré and the four sides are perforated too; 1 mm plate fine (`p15_grille.py`, `tasks/img/0414_grille_thick.jpg`). Red wall seen through: 39 % (1 mm) / 31 % (20 mm) of the plate | E / S: a vent or speaker grille drawn as a solid of a few mm; whenever seen at an angle | S–M · low (backfacing → see straight through, and holes only on the part's largest face pair) | Looks · `blender/finishes.py`, `core/finishes.py` (free; 0340 holds `materials.py` from Monday – not needed) | Fix: **G4** |
| 16 | Clash matrices as float32 (0327) – the gain only | **Gain unchanged: ~180 MB.** `blender/clash.py` 960 still keeps every part's matrix at every moment as float64 (T × P × 4 × 4); 0378 added the same for the moving empties only (few). Stress model: 251 moments × 11,228 parts × 64 B saved = 180 MB of 0327's ~1.0 GB extra (the open project 4–6 GB). Worked out from the array's shape (0327's measured 361 MB = 251 × 11,228 × 128 B exactly), not re-run | – | S · low (30 places read it, as 0327 said) | Clash · `blender/clash.py` (**F7** of 0411) | Later: only if a 16 GB laptop runs out during a clash check |
| 17 | Coolant liquid in T-slot undercuts; drops through way covers (0346) | **Yes.** Charts are made by rays from above (undercuts unseen); a part on another mover (a way-cover section on its own slide) is neither "riding" nor "still" and is no surface (`liquid.py` 577–590), so drops pass it and land hidden under it | A: close-ups of a T-slot table or covers; rare | M · medium (moving surfaces under the charts) | CNC / liquid · `blender/liquid.py` (**0398**, then **F9**) | Later: after F9 |
| 18 | The lift use bar only in the 3D view (0348) | **Yes, by design**: `lifting_path._draw_bar` is a screen overlay, skipped in camera view and never in renders; the lift data box carries the numbers into renders | S making a lift-plan video who wants the bar in it | M · low | Lifting · `blender/lifting_path.py` (**0381a**), **0412** running in the lane | Later: ask the owner whether videos need it; then a Lifting task after 0412 |
| 19 | The clash check between frames ~10 % slower (0378) | **Yes, unchanged**: no commit in `blender/clash.py` or `core/clash.py` from 0.2.285 (0378) to 0.2.294, so 0378's stress numbers stand (67.3 s against 59.4 s, 594 moments between against 540). Not re-run | – (about 8 s on an 11,000-part check) | M · medium (a tighter bound per chain must not miss clashes) | Clash · `core/clash.py`, `blender/clash.py` (**F7**) | Later: after F7 |
| 20 | No tour stop for Edit keys in the Graph Editor (0387) | **Yes**: `animation.graph_keys` (core/functions.py 813) names a PC-check line, no `tour=`. 0411 row 11 (the Graph Editor in a 60 px strip, F4) is the same function | A, through the tour; once | S · low | Tour + Motion · `blender/tour.py` (additive), F4's `animation.py` / `ui_motion.py` / `ops_motion.py` | Fold into **0411's F4** (the stop shows its fixed Graph Editor) |
| 21 | The `.children` table of 0372 | **All 11 rows still there** on the tag (same lines). **Measured** (`p21_children.py`, 11,000 objects): `ob.children` **2.5 ms** a call, `children_recursive` 2.45 ms, `users_collection` 0.66 ms; one parent → children map of the whole file **6 ms**. **A new 12th row comes with 0381a** (done, waits for the claim): `logic.set_visible_flags` asks `ob.children` for every part whose `hide_viewport` changes – 5,000 parts × 2.5 ms = **9.7 s** measured as the loop alone; 0381a's own report: hiding 4,876 parts takes ~20 s | E / A on big models: Hide / Show only / Show all, a mechanism, X-ray, a section before every render, Remove, Build with fades | S each · low (one map per operation; `weld_cad.children_map` exists) | see G2 / G3 | Fix: **G2** (Structure, after 0381a – or hand the one line to 0381a before it merges) + **G3** (the other rows) |
| 22 | 0062's follow-ups | (a) Web 3D PC-check lines still lenient: `web3d.player` tries twice "for a busy PC" (checks.py 4250), the page lines "not counted" when a page gave nothing – **still there**. (b) Real-app tests that open a panel by registering its class again – **still there** in ~19 `tools/ui_test_*.py` (cylinder, gcode, milling, video, studio, surroundings, linkage, callouts, clash …). (c) Client view: Properties editor and Python console still reach – **the owner's choice** (lock.py 28; 0411 row 13 says the same). (d) "Model updated" twice – **fixed by 0389** (ui.py 348). (e) The hand-overs (usage counting, lesson highlight, lifting workspace key) – **done** by 0181, 0230, Lifting L4 | (a) –; (b) – (tests pass; pictures show two title rows) | (a) S; (b) M (many files) | (a) Web 3D · `pccheck/checks.py` (shared; 0382 touched it); (b) Quality · `tools/ui_test_*.py` (free) | (a) fold into G1; (b) later, G8 (Sonnet), when a test of that list next changes |

Left out on purpose (owned elsewhere, as the brief says): water on the page, the square groove round a pipe, sea colour,
Stress Solid-view speed (0415), hunt 9 rows 18 + 20. None of the 22 points is one of 0411's rows; 20 touches 0411 row 11's
function (folded into F4 above).

### Proposed fix tasks, grouped by lane (no two share a file)

- **G1 – 3D page: a light estimate, phone pan, strict page checks** (Web 3D, **Opus · Medium**) – points **1**, 5, 22a
  (+ 2 if the owner wants it). Files: `blender/web3d.py` (`_marine_estimate`, `own_share_key`, `needs_own_bake`: a
  per-part key kept between clicks), `web/fr_page.js` (pan scale), `pccheck/checks.py` (the two web3d lines, additively).
  **After 0382** (holds `web3d.py`, `fr_page.js`, `fr_tools.js`, `web3d_env.py`). Measure on the small demo:
  ≤ 5 ms after a click.
- **G2 – Hide without the children cost** (Structure, **Sonnet · Medium**) – point **21**'s new row. File: `logic.py`
  (`set_visible_flags` and its three callers: one map per operation, or tag only parts that have decal children –
  `build` knows them). **0381a holds `logic.py`**: best handed to 0381a before it merges (one line + a map), else
  right after. Measure on the stress model: hide 4,876 fasteners, ~20 s now.
- **G3 – The other `.children` / `users_collection` calls** (several lanes, one owner, **Opus · Medium**) – point **21**,
  0372's rows. Files: `linkages.py`, `section.py`, `fade.py`, `sequence.py`, `remove.py`, `joint_show.py`,
  `house_bake.py`, `doublearm.py`, `coolant.py` (all free now) + a shared `children_map` moved from `weld_cad.py` to
  `build.py` (**0381a holds `weld_cad.py`; 0340 takes `build.py` on Monday** – so keep the helper in a new small module,
  e.g. `blender/tree_maps.py`, and leave `weld_cad.py` as it is). `lifting.py` 558 (**0381a**, then 0412's lane) left for
  the next Lifting task. Order: linkages (model update), section (every render), fade / X-ray, then the rest.
- **G4 – Grille and perforated on thick parts** (Looks, **Opus · Medium**) – point **15**. Files: `blender/finishes.py`,
  `core/finishes.py` (free). Picture test: a 1 mm and a 20 mm plate as `p15_grille.py`, no moiré on the thick one.
- **G5 – Spindle run-up in the cycle time** (CNC, **Sonnet · Medium**) – point **10**. Files: `core/gcode.py`,
  `ui_gcode.py`, `props.py` (one setting, additive), the guide's cycle-time section; `blender/gcode.py` only if the bake
  needs it (**0350a holds it**).
- **G6 – Black cable colours** (Cable looks, **Sonnet · Low**) – point **12**. File: `blender/cable_looks.py`
  (`served_props`: at least 1e-6 per channel) + a test. Free now (0408 / 0409 hold `paths.py`, not this file).
- **G7 – Learning sets: framing** (Tour sets, **Sonnet · Low**) – point **13** (`sequence` camera follows the parts out;
  `night` a mast and its light in frame) and point **20**'s stop if F4 does not take it. File: `blender/tour.py`
  (the two sets' builds + `tour_versions.py --record`). **After 0413** (holds the tour's house stop).
- **G8 – Real-app tests open panels the app's way** (Quality, **Sonnet · Low**) – point **22b**. Files:
  `tools/ui_test_*.py` (free; 0400 holds only `tools/ci_*.py`). Later, or each file when its lane next changes it.
- **Later, no task now** (what it saves · what it could break · when worth it): 2 measuring free-form edges (a missing
  edge pick · nothing · a customer measures cast parts on pages); 4 stream time-out (a clearer check message · nothing ·
  a page that streams); 6 packed normals (a few % of a page · decoding on old phones · page size matters); 7 motion
  blur (a film look · render time 1.5–10 × · the owner wants it – its own study + build); 8 exact normals (34 ms after
  scrubbing · nothing · bigger milled blocks); 9 cables in wind (realism at sea · cable solvers' stability · storm videos
  with hanging loads, after 0408 / 0409); 11 export time (minutes on the private demo · – · measure in the kit first);
  14 + 17 coolant drops and covers (close-up realism · liquid speed · after 0398 / F9); 16 float32 clash matrices
  (180 MB · 30 readers · a 16 GB laptop runs out); 18 the use bar in videos (a sales picture · – · the owner asks);
  19 between frames (~8 s on the stress model · a missed clash · after F7).

**Tested and measured** (4-core web machine, `v0.2.294`, Blender 5.2.3 as a module; scripts in `tasks/0414/`):
- p1 – small public demo (made by `tests/demo_made.py`, 1 min 35 s; 870 parts): the estimate 81 ms (median of 8) after a
  selection change, 67 ms after a frame change, 0.03 ms unchanged; profile above.
- p8 – toolpath test model (as `tests/test_toolmarks_done.py` `build_toolpath`), last frame: 28,692 triangles,
  `corner_normals` 98 ms today, 64 ms with `core/cut_normals.py` of v0.2.75 on the same mesh (best of 5); Normal detail
  48,666 triangles, 199 ms.
- p13 – tour sets `sequence` and `weather` built alone, Go to `sequence` and `night`, Cycles 480 × 270, 24 samples:
  pictures `tasks/img/0414_sequence_start.jpg`, `0414_night.jpg`; night mean 0.278, 51 % > 0.25, 9.4 % > 0.5.
- p15 – two boxes with "Plastic grille, fine holes" before a red emitting wall, 40°, Cycles 720 × 400, 32 samples:
  `tasks/img/0414_grille_thick.jpg`.
- p21 – 11,000 objects (110 sub-assemblies of 100 parts): per-call costs above; 5,000 × `ob.children` 9.73 s.
- Read on the tag (no run): points 2–7, 9–12, 14, 16–20, 22. Read on 0381a's branch: `logic.set_visible_flags` and its
  report's hide time. Read on 0411's branch: its rows and F groups, to keep the groups apart.
- Not done: a stress-model run (points 16, 19 – the code is unchanged since the numbers were measured), a phone (5),
  the private kit (11). No subagents. Runs on GitHub: none (`[skip ci]`).

**Open points / follow-up tasks:** G1–G8 above. G2 is the one to time: if 0381a has not merged yet, its one line can
take the map before the merge. Leftover branch: none besides this session's `claude/keen-feynman-piq0pf`.

**Owner's check:** nothing to do on the PC – findings only.
