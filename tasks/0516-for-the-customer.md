# 0516 – For the customer: one folder, the 3D page as one file, Film ticked by itself

**Who:** worker · **Status:** open – can start (0513, 0515 done); `ops_web3d.py` / `web3d*.py` before **0364** starts (the lead keeps that order; 0512 then follows both) · **Branch:** `task/0516-for-the-customer`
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

**Chat / date:** Claude Code on the web, 6–7 Dec 2026 (branch `claude/cad-render-task-0516-f7ws59` – the session's own
branch name, not `task/0516-…`).

**What changed:**
- **S1 – For the customer folder.** New `core/customer.py` (no Blender): a saved project on the standard export place
  (Next to the project) gets `<project> – for the customer` beside it. Finished pictures (Render image, Render this view,
  the queue's pictures – Preview / Final / Best), finished videos (the queue's MP4, not a From – to piece) and the 3D
  page go there; **working files stay in Renders**: Draft pictures and videos, pieces, Time tests, quick looks, a video's
  frames, the page's `.glb`. An own folder or another export place wins (everything there, as before); a project not saved
  yet keeps Pictures\Fresing Render and the Web 3D panel says why. `render.finished_dir` / `dir_for`, `output_path(finished=)`;
  queue rows carry `finished_dir` (an older row without it falls back to `out_dir`); the runner's and Render image's line
  says "Saved to <project> – for the customer: <file>" (Show in folder was already beside both). **Draft counts as a
  working file** – my reading of "finished"; the brief listed only Time tests, quick looks and frames.
- **S2 – one file.** The page has held the model inside since task 0175 (`fr_page.js` never reads the `.glb`), so **no
  load-time change and nothing to measure** between "one file" and "two files": the page was always the one file. What
  changed: the export's file window picks the page (`*.html`) and starts in the customer folder; only the page lands
  there, the `.glb` is written to Renders; the panel's box names the file to send with "Saved to … · Show in folder".
  Above 100 MB a `.zip` of the page is made beside it ("send this one"; the page packed, about a quarter smaller) – **the
  page only, not "both"**: the `.glb` is already inside the page, a second copy would double the zip. A smaller re-export
  removes an old zip. A `.glb` path given by a script still writes both side by side (tests, PC check, tour).
- **S3 – Film ticked by itself.** `FRWeb3D.animation_unticked` (new stored choice) + `animation_shown` (get/set, not
  stored): Animation is on when the user ticked it, or when the built animation's camera moves and the user has not
  unticked it. `web3d.include_animation` is what the export uses. Compat field lines added (choice / derived).
- Tooltips (operator, both new properties), guide ("Where are my renders?" + anchor `for-the-customer`, Web 3D steps 5–7,
  Film), function entry `web.for_customer`, PC-check line `outputs.customer` (MIN_LINES_FULL 215), tour stop `web3d`
  (text + check: Animation ticks itself, the page holds the model, `send` is the page), real-app test `customer`
  (motion group, 18 checks).
- **Brief names checked on `main`:** `core/outputs.py` already existed (task 0353's format numbers) – the new module is
  `core/customer.py`. `blender/video.py`, `blender/web3d_film.py` and `web/fr_page.js` needed no change (the MP4 path is
  in `queue.render_animation`; the page already loads the packed model).

**Tested and measured** (web machine, 4 cores, no graphics card):
- `tests/test_customer.py` 19 passed (pure rules + Blender module: pictures, queue rows, the page + zip, the tick);
  `test_web3d.py`, `test_web3d_panel.py`, `test_render_stop.py`, `test_functions.py`, the workspaces tests: passed.
- PC check `outputs.customer` OK in 3.5 s (crane page 1.5 MB, the model inside, Film on).
- Real app `customer`: export of the crane through the modal path 4.6 s; Render image Preview 960 × 540 on the CPU 64 s.
- `test_web3d_film_blender.py::test_the_page_shows_blenders_camera` fails now and then **on unchanged `main` too**
  (a headless-Chromium timing: 0.07° at frame 110, or 1° at frame 13) – not this task; noted below.
- Browsers: only Chromium here. The page uses no `fetch` and no second file, so `file://` rules of Firefox / Safari
  do not apply; DecompressionStream needs Firefox 113+ / Safari 16.4+. **Edge, Firefox and Safari by double-click: the
  owner's check below.**

**Owner's check** (on your PC, after the update):
1. Open a saved project, 5 Scene & Render > Render image: the line says "Saved to <project> – for the customer: …";
   Show in folder opens that folder next to your project.
2. 6 Animation: build an animation whose camera moves. 5 Scene & Render > Web 3D model: **Animation** is ticked by itself.
3. Export… : the file window is already in the "for the customer" folder; Export. The folder holds ONE `.html`.
4. Double-click that file: it opens in Edge; right-click > Open with > Firefox (and Chrome) – it opens there too.
5. Untick Animation, Build & play again: it stays unticked.

**Runs:** 3 on GitHub. Full run 1 red on three small points (the PC-check line and the function stamped with a later
version than the branch's, the tour record not re-recorded, `test_ci_tools`' lane plan for `web3d.py` now also picking
the `customer` real-app test – allowed); full run 2 green; the catch-up after merging `main` (0512's travel check in
`ops_web3d.py`, conflict settled by hand: both kept) ran full. Waited ~4 h for the version claim behind 0551f, 0404,
0480i, 0532b, 0545 and 0512. Released as **0.2.400**. No subagents.

**Open points / follow-up tasks:**
- The Film test above (`test_the_page_shows_blenders_camera`) is flaky on `main` – a follow-up for the Web 3D lane.
- Safari (Mac) cannot be checked here or on the owner's Windows PC.
