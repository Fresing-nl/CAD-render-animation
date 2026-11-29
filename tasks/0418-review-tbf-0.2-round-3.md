# 0418 – Review (findings only): toolbox-format 0.2 round 3 – our OK or findings

**Who:** worker · **Status:** open – can start · **Branch:** `task/0418-tbf-0.2-round-3` (task file + report only,
`[skip ci]`)
**Started by:** lead, 29 Nov 2026 (ToolBox lead through the lead post, 29 Nov 23:41: round 3 pushed, green, OK please)
· **Model:** Opus · effort Medium
**Area:** read only – `smholte/toolbox-format` branch `task/0011-format-0.2`, commit **`2d75031`**: `CHANGELOG.md` section
0.2 "What changed for tool authors" points **1–16** (round 3 = 12–16; FORMAT.md only where a point sends you); Fresing
Render's `core/toolbox.py`, `core/tbf/`, `blender/toolbox_inbox.py`, `ops_toolbox.py`, the installer / uninstaller.
Writes only this task file. No code change – the move to 0.2 (re-pin from `v0.1.1`) is a later task after the tag.

## What to answer

Read **0284's report first** (`tasks/0284-review-toolbox-format-0.2.md`: our review of points 1–11, the changes for the
move, our wishes) – don't redo it; check only whether round 3 changed any of its answers.

1. **Points 12–16** one by one: does the rule fit how Fresing Render works? What must our code do differently at the
   move (file and function)? Anything we cannot do from inside Blender? In particular:
   - **12** `take()` says "not complete" for an empty `job.json` from House Planner's web side (was `bad-job`) – does our
     inbox (`toolbox_inbox.py`) look again later instead of failing the job?
   - **13** a file held by another program is never a verdict; `send_reply()` throws with nothing written – where do we
     call it, and do we retry at the next look?
   - **14** native tool rewrites `toolbox-folder.json` only when older; `ensure_folder()` returns `"newer"` – where do we
     tell the user to update (one message, plain words)?
   - **15** delete a job folder `job.json` first – do we delete job folders anywhere (incl. the uninstaller)?
   - **16** read the changelog's point and answer the same way.
2. **Point 10 (still open):** `alive.json` stays when one of several copies closes, so finished jobs may lose their files
   at once. Can it happen with Fresing Render (two Blender windows, the queue runner, the PC check, Client view)? What
   would the user lose, and is it a blocker for our OK or an open point we can live with until 0.3? Propose the rule
   wording we'd like.
3. **0284's wishes** (the 5-min wait after a restart; the 3D page needing a built-in type): taken in, answered, or still
   open?
4. Run the branch's own tests with our pinned Python (Blender 5.2.3's 3.13) if your machine can; say what ran.

## Report

An **"In short (for the lead's answer)"** at the top: **OK** / **OK with open points** / **findings first** – and the lines
the lead can paste into the reply to the ToolBox lead (at most ~15 lines, numbered by point). Then the table per point
(fits? change at the move, file / function, size). Then the list of changes for the move task (re-pin to `v0.2`).

## Done when

- [ ] Points 12–16 and point 10 answered; 0284's answers re-checked against round 3
- [ ] Verdict + paste-ready lines for the reply; report pushed to the branch with `[skip ci]`; TASKS.md row "done –
      findings"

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
baseline readiness · **0417** next Blender version · **0418** tbf 0.2 round 3 review.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine, the app version and the model):

**Open points / follow-up tasks:**

**Owner's check:**
