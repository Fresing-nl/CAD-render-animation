# 0517 – Sales in one click: brochure presets, RAL schemes, job cards, each weather, what Use sets

**Who:** worker · **Status:** done (0.2.443, 9 Dec) · **Branch:** `claude/vigilant-brown-r1i21e` (the web session's branch)
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium
**Area:** `core/weather.py` + `blender/weather.py` / `ui_weather.py` (presets, the "each weather" button), `blender/ops_queue_schemes.py` + the paint-scheme files (`rule_sets.py`, `ops_rule_sets.py`), `blender/states.py` (the Use box), `blender/ui_top.py` / `ops_workspace.py` (What's next cards), a new `core/ral.py` (the RAL Classic table – check its licence; RAL's own numbers and names are facts, colour values from an open source with credit, or measured values the owner approves); tests.
**Not:** the queue's inside (0515); the camera fit itself (0514's helper – call it).

## Owner's picks (4 Dec 2026 21:52)

S4 presets ★ · S5 ral ★ · S7 cards ★ · V6 button ★ · V7 say ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

Weather presets set the weather only; the camera stays. The queue's "Every paint scheme" lists the project's schemes; nothing takes RAL numbers at once. A newcomer goes step by step (Basics in the hub). The queue can do "each weather" but nobody found it from the weather panel. Saved scenes > Use also sets picture size, quality and weather on purpose (`states.py`) – the box says only "Colours / Pose / Visibility: as saved" (B1 picks 4, 7; B2 P5–P7, P10).

## Do

1. **Brochure presets** (S4): Morning mist, Night in the park, Clear noon, Overcast studio (owner may rename): weather + light + a camera fitted to the model (0514's helper) at a pleasing three-quarter view; one click, then the usual Make. Pictures of each preset on the crane and the vessel at 2560 px for the owner's OK (report).
2. **+ New scheme from RAL numbers…** (S5) in Paint schemes and in Every paint scheme: one RAL field per paint group (type "5015" → "Sky blue" shown), saved as a scheme.
3. **Job cards** (S7) in What's next: "A picture in morning light", "A short turntable video" (0514's e-mail clip), "Make a part move" – each asks 1–2 questions and calls the steps that exist; plain words (no "joint").
4. **Queue a picture in each weather…** (V6) in the weather panel: tick the weathers → one picture each into the queue.
5. **What Use sets** (V7): the box under Saved scenes lists everything Use sets ("Picture: HD, Final · Weather: clear · Colours / Pose / Visibility: as saved").
6. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] a brochure picture in two clicks; a RAL scheme from typed numbers; three job cards work on the crane; four weathers into the queue at once; the Use box lists what it sets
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

## Design (worker, 9 Dec 2026)

Names checked on `main` 0.2.440: `core/ral.py` exists (RAL Classic, `lookup`, Wikipedia values) – used, not new;
`cameras.fit_whole_model` (0514) and `cameras.turntable_camera(tag=, name=)`; weather presets in `core/weather.PRESETS`;
`states.save_shot` / `settings_json` / `WEATHER_KEYS`; `queue.add_job(kind="STILL", shot=)`, `queue.QUEUE_ONLY`;
`logic.save_scheme`; `materials_lib.needs_color`; `email_clip` (`fresing.email_clip`); `fresing.joint_add` (axis PICK).
The brief's `ops_workspace.py` cards and `rule_sets.py` are not needed (cards are in `ui_top.py`'s What's next; schemes
live in `logic.py` / `ops_main.py`, not in rule sets). The queue had **no** "each weather" yet (the brief's "Today" is
wrong there): a picture per weather is a hidden saved scene per weather, as Current view's.

- **`core/sales.py`** (no Blender): `BROCHURES` (4 presets: id, label, tooltip, light look or weather preset + hour,
  view direction, lens; numbers for an enum), `brochure_settings(id, background)` = the scene settings it sets,
  `weather_world(world_json, preset)` = a saved scene's world with that weather (sky background where the weather
  cannot show), `ral_looks(groups, codes)` = a scheme's looks from typed numbers, `use_lines(...)` = what Use sets.
- **`blender/sales.py`**: `apply_brochure(scene, id)` (settings + weather + the camera "Brochure camera", tag
  `fr_brochure`, fitted with `fit_whole_model` along the preset's direction), `queue_weathers(scene, names)` (the
  open project is not changed), `scheme_from_ral(scene, name, codes)`, `use_lines(shot)`.
- **`blender/ops_sales.py`**: `fresing.brochure`, `fresing.scheme_from_ral` (form window: one RAL field per paint group,
  the name shown beside it), `fresing.queue_weathers` (form window: one tick per weather), `fresing.job_card` (form
  window per card: PICTURE = light + now / queue; CLIP = light, then the e-mail clip; MOVE = turns / slides, then the
  axis picker on the selected part).
- UI: `ui.py` 5 Scene & Render (a "Brochure picture" row under Light look) and Paint schemes (+ from RAL),
  `ui_motion.py` Every paint scheme (+ from RAL) and Saved scenes (the Use box), `ui_weather.py` (Queue a picture in
  each weather…), `ui_top.py` What's next (three job cards).
- Stored: nothing new in a project (a brochure sets existing settings and makes an ordinary camera; the scheme is an
  ordinary scheme; the weather pictures are hidden saved scenes as Current view's).

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 9 Dec 2026. No subagents.

**What changed:**
- **Brochure picture** (5 Scene & Render, under Light look): four buttons – Morning mist, Night in the park, Clear noon,
  Overcast studio. One click sets the weather (or, for the studio, the Product look with the weather off) and a camera
  "Brochure camera" fitted to the whole model at a three-quarter view (0514's `fit_whole_model`, a direction per
  preset). The button stays pressed while that light and camera are on. Then the usual Make > Picture.
- **New scheme from RAL numbers…** in Paint schemes and in 7 Render queue > Every paint scheme: a window with one field
  per paint group, the colour's name beside it ("RAL 5015 Sky blue"), a wrong number refused in the window; saved as an
  ordinary scheme, ticked for the queue. The project's own colours stay. `core/ral.py` already existed (Wikipedia
  values, credited) – used, nothing new.
- **Queue a picture in each weather…** in the weather panel: tick weathers (4 ticked by default), one picture each into
  the queue (a hidden saved scene per weather, as Current view's). The open project is not changed. The brief's "the
  queue can do each weather" was wrong: nothing did yet.
- **Job cards** under What's next: "A picture in morning light" (light + now / into the queue), "A short turntable
  video" (light, then 0514's e-mail clip), "Make a part move" (turns / slides, then the axis picker on the selected
  part; says so when nothing is selected). No "joint" in their words.
- **What Use sets**: the box under Saved scenes now starts "Use sets:" and lists Picture (shape, size, quality),
  Background / weather, Colours / Pose / Visibility (one line when all are as saved), exploded view and cuts.
- New files: `core/sales.py`, `blender/sales.py`, `blender/ops_sales.py`; `tests/test_sales.py`,
  `tools/ui_test_sales.py`. Nothing new is stored in a project (ordinary camera, scheme, hidden scenes).
- PC-check line `scene.sales`; tour stops brochure, ralscheme, eachweather, usebox, jobcards; function entries
  scene.brochure, looks.scheme_from_ral, queue.each_weather, panel.job_cards (scene.save changed); guide sections with
  anchors, search words and questions. No lesson steps (the crane lesson has no step for these, as for the e-mail clip).

**Tested and measured** (4-core web machine, test crane; the public demo ship for the pictures):
- `tests/test_sales.py` 10 passed; guide, search, functions, places, form-window tests passed; `tests/test_tour.py`
  214 passed (the first run found the brochure and job-card checks leaving the weather on for the next stops of the
  set – they now put the stop's scene back).
- PC check `import.crane,scene.sales`: OK in 5.9 s (brochure 0.22 s, the crane at 0.94 of the picture).
- Real app `ui_test_sales.py`: 26 / 26 (Morning mist 0.27 s).
- Brochure pictures 2560 x 1440, Cycles 32 samples + denoise on the CPU: crane 98–125 s each, the crane at 0.94 of the
  picture in all four. The public demo ship (`demo_vessel.step`, 106 parts): 109–137 s each, also at 0.94. The first ship render drowned it in white (the preset's mist suits a 2 m machine): the mist and haze now thin with the model's size (`core.sales.brochure_weather(size=)`), the crane unchanged. Pictures: `tasks/img/0517_crane_*.jpg`, `tasks/img/0517_vessel_*.jpg` (2560 x 1440).
- GitHub: 4 runs. 48281256171 cancelled by my own newer push; 48283605919 `[full run]` red on 4 small faults (job cards and brochure shown in the Client view, `fr_brochure` not recorded in fields.json, the crane set's record, a `since=` above the app version); 48300285668 `[full run]` green (72 min, a busy day); after the claim (took 0.2.443 over from 0480e, which had sat 45 min) 48317455334 ran **full**, not catch-up, because two conflicts in `tools/ci_real_app.py` and `tools/ci_check_pccheck.py` (main's applayout test + PC-check line) were settled by hand – green in 35 min; main fast-forwarded to ca6d981a.

**Owner's check** (after the update):
1. Import the test crane (or your model), open **5 Scene & Render**, under Light look click **Morning mist**: the view
   shows the whole model in misty morning light. Press F12.
2. Under **Paint schemes** click **New scheme from RAL numbers…**, type 5015 for one group: "Sky blue" shows; Save.
3. In the weather panel click **Queue a picture in each weather…**, keep the four ticks, Queue, then **Start queue**:
   four pictures.
4. In the left panel's **What's next** click **A picture in morning light** and **Make it now**.
5. Look at the four brochure pictures below and say which presets to keep or rename.

**Open points / follow-up tasks:**
- The owner's OK on the four presets (names, light, direction) – the pictures are in `tasks/img/0517_*.jpg`.
- Night in the park is dark on the crane (no park lights there); a model with its own lights reads better.
