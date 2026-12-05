# 0516 – For the customer: one folder, the 3D page as one file, Film ticked by itself

**Who:** worker · **Status:** waits – after **0513** and **0515** have merged; `ops_web3d.py` / `web3d*.py` before **0364** starts (the lead keeps that order; 0512 then follows both) · **Branch:** `task/0516-for-the-customer`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium
**Area:** a new `core/outputs.py` (no Blender: where a finished output goes), `blender/render.py`, `blender/video.py`, `blender/queue.py` (only the output path), `blender/ops_web3d.py`, `blender/web3d.py`, `blender/web3d_film.py`, `blender/ui_web3d.py`, `core/web3d.py`, `web/fr_page.js` (load a packed model); tests.
**Not:** the player's look; the asset cap of exports (0364); the travel check (0512).

## Owner's picks (4 Dec 2026 21:52)

S1 folder ★ · S2 one-file ★ · S3 auto ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

Pictures, videos and the 3D page land in the queue's and the export's own folders; the 3D page is an `.html` and a `.glb` side by side – both needed, testers did not know which to send; Film is grey until an animation's camera moves, then you tick it (B2 P3, P9; B6 P7; B9 P8).

## Do

1. **For the customer** folder next to the project (`<project> – for the customer/`): finished pictures, videos and 3D pages land there; working files (Time tests, quick looks, frames) stay in Renders. Every Make ends with "Saved to … · Show in folder". A project not saved yet: Renders as today, one line why.
2. **One file** 3D page: the model packed inside the `.html` (base64 or a data block the page reads – measure the load time against today's two files on the crane and the stress model's page); above ~100 MB the export makes a `.zip` of both and says "send this one". Check it opens by double-click in Chrome, Edge, Firefox and Safari (Firefox / Safari file:// rules – the Viewer notes in 0269 say what they refuse).
3. **Film** ticked by itself as soon as an animation's camera moves; unticking is kept (a stored "user unticked" flag, new name).
4. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] every finished output in the customer folder; a one-file page of the crane opens by double-click in four browsers; Film ticks itself
- [ ] tests (pure Python where it can, real-app test for what the user clicks); lane runs; **one `[full run]`** green;
      version claim; merged; released; report with an **"Owner's check"** line (what he does on his PC, ≤ 5 steps)
- [ ] TASKS.md: this row done; the Status lines of the tasks that waited for this one

**Running beside it now (lead 4 Dec 22:1x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.362): **0498** `__init__.py`, `blender/animation.py`, `fade.py`, `props.py`, `tree.py`,
  `pccheck/stress.py`
- running: **0480a** `ops_gcode.py`, `ui_gcode.py`, `product_video.py`, `props.py` · **0477a** `prefs.py`,
  `ui_settings.py`, `settings_store.py`, `app_colour.py`, `joint_show.py`, `place_popups.py`, `make_icons.py`, new
  `tint_draw.py`, `core/colours.py`, `core/settings_file.py` · **0501** `spool.py`, `ui_spool.py`, `core/spool.py`,
  `props.py` · **0360** `assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py` · **0488a** `copy.py`, `cylinders.py`, `handlers.py`, `joints.py`, `linkages.py`, `logic.py`,
  `ops_cylinders.py`, `ops_linkages.py`, `ops_setup_crane.py`, `own_chain.py`, `place.py`, `setup_crane.py`,
  `lifting_rig_out.py` · **0506** new `libraries.py` / `ops_libraries.py`, `ui_assets.py` · green: **0385**
  `.github/workflows/assets-release.yml`
- briefed, waiting: **0502 → 0476a → 0481a** (`prefs.py`, `ui_settings.py`; 0481a also `panels.py`, `ui.py` `fold`,
  `ui_left.py`, `ui_top.py`, `highlight.py`) · **0476b** (list indexes in `props.py`, `welds.py`, `tree.py`) · **0480b**
  (`animation.py`, `ops_motion.py`, `ui_motion.py`, `lessons/crane.py`) → **0480c** (new `xviews` files,
  `form_window.WINDOWS`, `ui_topbar.py`, `ui_motion.py`) · **0507** (`locations.py`, `libraries.py`, `ui.py` 360° row) →
  **0508** (material picker files, `world.py`, `ui.py` strips, `lock.ALLOWED` if needed) → 0509–0512
- this wave (user-test picks, 0513–0533) – each task's Area line names its files; the order between them is in each
  Status line
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops): add only; whoever merges second adds one
  more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
