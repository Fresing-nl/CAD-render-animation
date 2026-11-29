# 0414 – Open points re-check (findings only): old reports' loose ends on today's app

**Who:** worker · **Status:** open – can start · **Branch:** `task/0414-open-points-recheck` (task file + report only,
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

- [ ] All 22 points checked on a tag (or "can't tell" with the reason); measured points with today's numbers
- [ ] Fix tasks grouped by lane; report filled in, pushed to the branch with `[skip ci]`; TASKS.md row "done – findings"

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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine, the app version and the model):

**Open points / follow-up tasks:**

**Owner's check:**
