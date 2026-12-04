# 0484 – AI user tests, wave 3, block B8: test tour (findings only)

**Who:** worker · **Status:** done – findings · **Branch:** `claude/modest-darwin-hoz82j` (task files only)
**Started by:** lead, 3 Dec 2026 23:4x (owner 23:4x: "B7–B9 now"; 0436's first-wave blocks after B1–B6) · **Model:** Opus · effort High (the block's worker); helpers as in the table below
**Area:** none in the app – findings only. Pushes touch only `tasks/0484-ai-user-tests-b8.md`, `tasks/0484/` and `TASKS.md`, each with `[skip ci]`. No version, no claim, no `[full run]`.
**Not:** any file outside `tasks/` – no code changes, also not to the driver in `tasks/0436/`.

## Do

Run **block B8 of 0436's first wave** exactly as 0436's report says: read its **"How to run"**, **"4. Rules that keep
findings real"**, **"6. Size and cost"** and **"7. Pilot"** (`tasks/0436-study-ai-user-tests.md`), the helper brief
`tasks/0436/brief_template.md`, the jobs in `tasks/0436/coverage.py` (`JOBS`; the tour passes = `TOUR_PASSES`) and the
driver `tasks/0436/drive.py` + `fr_drive.py` (copy them out of the repository as "How to run" step 3 says).

| helper | persona | jobs | model |
|---|---|---|---|
| 1 | Test-tour runner | **tour pass 1** (`TOUR_PASSES` – the crane hub's sets first) | Sonnet · Medium |
| 2 | Test-tour runner | **tour pass 2** | Sonnet · Medium |
| 3 | Test-tour runner | **tour pass 3** | Sonnet · Medium |

**What waves 1 and 2 taught (read section 7 of `tasks/0455-ai-user-tests-b4.md`, `0456-…-b5.md`, `0457-…-b6.md`
before you start):**
- **Driver:** `drive.py start --home` – each helper its own `HOME` (Documents / Pictures / Videos / Desktop made);
  `browser.js` (Playwright, SwiftShader, 1366 × 768 / `--phone` 390 × 844) for the 3D page. **Real X clicks
  (`xdotool`) do not reach the app's UI while Blender runs with `--enable-event-simulate`** (B5) – use them only for
  what Blender reads outside its event queue (a render's break check). Keep these additions outside the repository and
  say in the report what you added (a later task moves the driver to `tools/`).
- **Brief lines to add:** `app.log` is off-limits to helpers; file names without brackets; "spend at least 20 minutes
  and 30 shots on each job before you call it done"; "before your answer, check the rules: no keys you did not read on
  the screen"; **the render lock: run `mkdir render_lock` alone, read its answer, then render** (B4: two chained
  `mkdir … &&` slipped).
- **Renders on 4 cores:** projects on **Draft**, the Time test; a video job gets a **2–3 s sample or a frame range**
  (B5: every Draft video estimate was 4.5–25.8 h). Final only small. A stuck render is known (0439 row 1 → 0444).
- **First click only focuses** – a driver limit, not a row.
- **Known rows:** waves 1–2's rows went to fix tasks 0444–0454 and 0459–0463 (most merged). A helper that meets one
  writes "known (04xx row N)" with its count – no new row. New rows only for what waves 1–2 did not report; a known row
  that is **still there after its fix merged** is a new row ("0444 row 1 still happens on v0.2.3NN").
- **Version:** the newest `v0.2.*` tag when you start (`git ls-remote --tags origin 'v0.2.*'`; 0.2.339 at the time of
  writing) – name it in the report.
- **Helpers' files:** only invented / openly licensed models from the repository and the Learn window's sets, under
  plain names. Never the owner's STEPs, never the private vessel's equipment (CLAUDE.md section 6), never the Fresing
  400 or a test model of its size class.
- At most 3 helpers at once, never two Final renders at once; the budget per helper as 0436 section 6.
- Missing features go to an **Owner's picks** box at the top of the report (choices written out); they are not fix
  tasks.

**Block notes:**
- The tour is the Learning hub since 0447 (0.2.337): Help > Learn…, every stop's **Go**, then the stop's check. In the
  learner's hub there is no OK / Problem (0447 B3 row 8): open the tour **from Help** (`ops_tour.TEST`) so the marks
  and Copy results show. Split the ~130 stops over the three passes as `coverage.py` does; pass 4 is B9's.
- A stop whose picture or words do not match what the app does is a row; a stop that only takes long on 4 cores is a
  number in section 5, not a row.

## Done when

- [x] Report in this file in 0436's format (sections 1–8: In short, rows worst first, worked well, missing features,
      did they finish, coverage reached via `coverage.py`, method notes, **fix tasks grouped by lane** with model ·
      effort and the files running tasks hold – check `git branch -r` and TASKS.md)
- [x] Owner's picks box at the top; known rows counted, not repeated
- [x] Pictures for the worst rows in `tasks/0484/` (small crops); report copied to `main` (`tasks/`-only push,
      `[skip ci]`); TASKS.md row "done – findings"
- [x] Nothing outside `tasks/` changed on `main`

**Running beside it:** **0483** (B7) and **0485** (B9) – each its own session and machine, no shared files. Code tasks run beside; nothing
here touches their files.


---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Opus, effort High), 3–4 Dec 2026. Block B8 on the tag
**`v0.2.340`** (0b46b97), on the 4-core web machine (15 GB, no graphics card; the real app under xvfb, drawn by
llvmpipe). Three helpers, **Sonnet · Medium**, each with its own settings folder (`~/p_t1…3`) and its own home
(`~/h_t1…3`), all three at once. Each made its own Learning hub from Help (61 projects, 4.8–5 min each).

**What changed:** nothing in the app. This report, the pictures in `tasks/0484/`, the TASKS.md row.

> **Owner's picks (missing features and choices – not fix tasks)**
> - **P1 The tester's way in** (all three; pass 3 marked nothing because of it): the hub has two faces – the learner's
>   (View / Next) and the tester's (OK / Problem / Note… / Copy results) – and today only **Help > Open the Learning
>   hub** gives the tester's. The Fresing menu, the left panel, the splash and the "ready – Open it now" card after
>   Help > Make give the learner's, all under the same name. Choices: (a) Help's entry gets its own name ("Test tour
>   (OK / Problem)…") and the "Open it now" card after a make **from Help** opens the tester's face; (b) the hub always
>   has a small "Tester" switch that shows OK / Problem; (c) as now, the guide says "only from Help".
> - **P2 Go and Live preview** (pass 2: ~20 stops; pass 3: the sea stops): Go leaves the 3D view in the solid look, so
>   weather, sea, growth, stickers, finishes, marker bands, wear and the wake show only after Live preview. (a) Go turns
>   Live preview on for the stops whose look needs it (a flag per stop); (b) those stops' texts say "press Live
>   preview"; (c) Go shows a small rendered picture of the stop beside its text.
> - **P3 Stops whose text says "this stop saves / exports"** (114, 115, 116): Go does not make the file. (a) Go makes
>   it (5–40 s here); (b) the text says "press Export".
> - **P4 Lifting marks in the camera view:** the CoG symbol, the zones, the reach rings, the mat colours and the
>   outlines are never drawn while the 3D view looks through a camera – and every Lifting stop's Go looks through
>   one. (a) Draw them in the camera view of the 3D view too (they never go into a render); (b) only the tour's
>   Lifting stops leave the view in perspective at the camera's place.
> - **P5 Easier tour list** (H1, H2): "Find a stop by number"; OK / Problem / Next always at one place next to the list.

### 1. In short (for the owner)

- **No crash, no lost work.** 102 stops of passes 1–3 were each run with Go and looked at. **69 were marked**: 54 OK
  and 15 Problem (pass 1: 30 OK / 5 Problem, pass 2: 24 OK / 10 Problem). Pass 3
  looked at all 33 of its stops but could mark none (P1).
- **Worst:** the **Materials window** (stop 3 > More materials…) traps you. The mouse wheel scrolls the whole window, so
  its title row and ✕ scroll out of sight, and Esc does not close it. The tester restarted the app (row 1, repeated by
  me, cause found).
- **Next:** about **a third of the stops do not show what their text says right after Go**. The view stays solid
  (P2). The Lifting marks are never drawn in the camera view (P4). The web 3D stops do not export (P3). Two weather
  videos play past the moment the text describes. The drawn-hose stops look at the whole hall instead of the hose. The
  weld stops overlap. Several texts are older than the app (stops 105, 108, 119, 125, 127).
- **What worked:** every Go reached its sample in 5–15 s. Marks and notes survive a restart and land in the results
  file. The render window now says the time left and "Saved: … Open / Show in folder / Close" (K2, K3, K4 fixed).
  9:16 keeps the crane (K8 fixed). The Lifting path table, the model-update report, the Settings > Keys list and the
  Backups window matched their texts word for word.
- **Your PC:** the looks that need Live preview (weather, sea mist, thunder flash, marine growth, served bands,
  stickers) with a graphics card, and whether a Windows title bar keeps the Materials window closable.

### 2. Rows, worst first

Helpers: **H1** Tessa pass 1 (crane hub: 28, 32–37, 105–114, 116, 119–135), **H2** pass 2 (Looks, Import, cylinder,
chips, 115, 136), **H3** pass 3 (Motion 39–71), **W** the worker.

| # | who | stop | what they did → what happened | what should happen | how often | smallest repeat case | kind | hurts | lane | proposed fix | where |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | H2 W | 3 | Go, then 3 Looks > **More materials…**: the Materials window opened over the left panel; a mouse wheel over it scrolled the **whole window**, title row and ✕ went out of sight; Esc, Return and clicks did nothing; the tour's Go / OK sat under it. H2 quit the app (marks kept) (`r1_materials_window_scrolled.jpg`) | Title row and ✕ stay; Esc closes it like the function windows | H2 1 of 1, W 1 of 1 (wheel down 15, Esc over it) – cause confirmed (code read) | Help > Open the Learning hub > 3 > Go > right panel scroll to More materials… > wheel down over the window > Esc | lost work (the tester had to quit) | 3 | Windows / Looks | Esc closes the Materials window (and Settings); its title row + ✕ in a region that does not scroll | `blender/form_window.py` `FRESING_OT_form_key.poll` → `key_of` knows only `FORM_MARK` windows; the Materials window is `ops_setup.MATERIALS_MARK`, its ✕ drawn in the scrolling TOOLBAR page (`ui_material_picker.py`) |
| 2 | H3 H2 H1 | all | Help > Make the Learning hub… → "ready – **Open it now**" → the learner's face: no OK / Problem / Note… / Copy results; the stop tooltips still say "press OK or Problem". H3 did all 33 stops and could mark none. Only **Help > Open the Learning hub** opens the tester's face – the Fresing menu, left panel and splash items have the same name and give the learner's (`r2_tester_marks_only_from_help.jpg` = Help's face) | The way in after a make from Help is the tester's, or the two have different names | H3 33 of 33 stops unmarked; W 1 of 1 (Help entry gives the marks) – confirmed (code read) | Help > Make the Learning hub… > wait > Open it now > a stop > Go | wrong / words | 3 | Learning hub | → **P1**; until then: "Open it now" after a make from Help passes `test=True` | `blender/hub_progress.py` ~322 calls `fresing.tour_open` without `test`; `ops_tour.py` 0447 `TEST` |
| 3 | H3 W | 63, 68, 69 | Go on "the load and its CoG", "clearance and zones", "plan and drawings": no CoG symbol, no red zone, no rings, mats brown, no outlines – the ticks Reach rings / Exclusion zone / Footprint / Outlines are on; zooming does not help (`r3_lifting_zones_not_drawn.jpg`) | What the stop describes | 3 stops, cause confirmed (code read) | Help > Open the Learning hub > 68 > Go | wrong | 2 | Learning hub / Lifting | → **P4** | `tour.show_in_ui` sets `view_perspective = "CAMERA"`; `lifting.py` `_draw_cog` and `lifting_zones._draw` return when the view is a camera's |
| 4 | H2 H3 | 1, 5, 12–15, 17–27, 55, 56, 61 | Go → solid view: no wear, sticker art, cut-face shine, growth, sea, marker bands, weather, wake, jets, checker texture. With Live preview (H2: stops 13, 17–27) most matched. No stop says to press it (`r4_marine_solid_after_go.jpg`) | Go shows the look, or the text says Live preview | ~22 stops; confirmed (code read: `Stop` has no shading field, Go never switches) | Help > Open the Learning hub > 17 > Go | wrong / words | 2 | Learning hub | → **P2** | `blender/tour.py` `Stop`, `show_in_ui` |
| 5 | H1 H2 | 114, 115, 116 | "This stop saves the crane as a web 3D model": after Go the panel says "not exported", Open page grey; 116 left Light "Live only", bake Normal (text: Soft light baked, Draft). Export by hand worked; the page was fine (`r5_web3d_not_exported.png`) | Go makes the file, or the text says Export | 3 of 3, confirmed (code read) | Go 114 > 5 Scene & Render > Web 3D model | wrong / words | 2 | Learning hub | → **P3** | `tour.py` `_check_web3d`, `_check_web3d_light` do the export; `ops_tour.FRESING_OT_tour_go` runs `apply` + `show_in_ui` only, never `check` |
| 6 | H2 | 18, 21 | "Go shows it about halfway": the video played on to frame 112 of 113 (near black) before the first look; 21's lightning moment likewise gone (`r6_weather_step_end.jpg`) | It stands at the moment the text describes | 2 stops, cause confirmed (code read) | Go 18, wait 20 s | wrong | 2 | Learning hub | Stops whose text describes one moment: `play=False` (or pause at `at`) | `tour.py` `weather_step` `at=0.6, play=True`; `wx_thunder` `at=STORM_AT, play=True` |
| 7 | H3 | 44, 47–52 | Go on the drawn-hose / chain / cable stops: one far view of the hall, the clips, the chain and the six arches tiny or hidden (`r7_drawn_kinds_far.png`); at 44 a hall beam covers the top and hides the winch drum | A close view of what the stop is about | 5 of 5 + 1 | Go 51 | wrong | 2 | Learning hub (test sets) | A camera per stop (shot) in `flex_drawn`, a lower view at `cables` | `tour.py` set `flex_drawn` (no `shot=` on 47–49, 51, 52), `cables` |
| 8 | H2 | 6, 7 | Weld symbols overlap; numbers run to 13 while the text says 1–7; stop 7 "close up" looks the same as 6 (`r9_weld_labels_overlap.jpg`) | Readable labels; 7 close on the CAD weldment | 2 of 2 | Go 6, Go 7 | wrong | 2 | Learning hub / Welds | Each stop shows only its own weldment's labels and its own view | `tour.py` set `welds` (two weldments in one project) |
| 9 | H1 | 125 | Right-click on the boom > Hide, then Alt+H (twice) → the boom stays hidden (text: "H still hides the boom, Alt+H shows it again"); Delete opened the app's Remove window (text: "nothing happens") | Alt+H brings back what the app hid; text up to date | 2 of 2 – cause found (code read) | Go 125 > right-click the boom > Hide > Alt+H | wrong / words | 2 | Keys / context menu | Outside Full access Alt+H = the app's Show all (as Client view's `CLIENT_APP_KEYS` does); stop text: Delete opens Remove | `context_menu.FRESING_OT_ctx_hide` → `logic.set_hidden` (disabled in viewports); Blender's Alt+H clears only the eye; `lock.py` ~588 |
| 10 | H1 | 119 | Text: "Pick 'Client view' … pick 'All functions' again" → in the Client view the list is locked; Fresing > Unlock… > Leave it → **Full access** | The text follows 0449 | 1 of 1, by design (code read) | Go 119 > Workspace > Client view | words | 2 | Learning hub | Stop text: "Fresing > Unlock… brings Full access; pick All functions there" | `tour.py` stop `workspace`; `lock.FRESING_OT_client_unlock` (0449) |
| 11 | H2 | 136 | Go → "A newer backup … replace the saved project?" during the tour | No question at Go | 1 of 1 | Go 136 | friction | 2 | Learning hub | The stop's set-up answers or skips the question | `tour.py` `_backup_setup` |
| 12 | H1 H2 H3 | list | OK / Problem / Note… / Next sit under the stop's text, which is long (114: three screens): their place changes per stop; H2 lost 4 marks (the first click after the Note window only focused); H3 missed Next 3 times; a stale tooltip of stop 36 lay over the list (H3) | Buttons at one place next to the list | many | – | friction | 2 | Learning hub | Buttons above the text (or a fixed row), the text in a fold | `blender/ui_tour.py` (0304 holds it) – with **P5** |
| 13 | H1 | 105, 108 | 105: "the tour logo bottom right" – the picture has none (and a see-through background); 108: "a TEST TOUR watermark" – the Watermark panel says off | Text = set-up | 2 stops, confirmed (code read: the logo is the Finished video's `fin_logo`; `_check_finishing` wants `not fin.watermark`) | Go 105 > Render image (Draft) | words | 1 | Learning hub | Texts as the set-up is | `tour.py` stops `still`, `finishing`, set-up ~603–615 |
| 14 | H1 | 126, 127 | Settings opens scrolled down: tabs and ✕ hidden until a wheel up (3 of 3); text names 7 tabs, there are 12 | Top first; text lists them | 3 of 3 | Fresing > My usage | friction / words | 1 | Windows / Settings | Open at the top (with row 1) | `ui_settings.py`, `tour.py` stop `settings` |
| 15 | H2 | 10, 38, 2, 29, 27 | 10: each measure label has a grey ghost copy behind it, "Not a part" cut at the edge; 38: the cylinder list says Luff 2 mm / 0 mm while the rod is out 450 mm; 2: five pictures, text says four; 29: the two copies overlap, text says left and right; 27: pallet, barrier, IBC, gas rack, trolley not in view, a click on a person shows no pose / clothes | As written | 1 of 1 each (suspected for 10, 38) | Go on each | wrong / words | 1 | Learning hub (+ Measure, Cylinders) | Re-check each; 38 and 10 first on your PC | `tour.py`; `ui_measure*`, `ui_motion.py` cylinders |
| 16 | H3 | 61, 70 | 61: no checker on the base (solid view, see row 4); 70: "the Set-up window is on its step Check" – no window opens | As written | 1 of 1 each | Go 70 | words | 1 | Learning hub | Text: "Set up a crane… opens it on its step Check" | `tour.py` stop `crane_setup` |
| 17 | H1 H3 H2 | Help | The boss said "test tour": Help, Fresing and File have "Learning hub" only (the brief's old word); the "Results copied: paste them into the **lead chat**" message | Tester words | 3 of 3 | Help menu; Copy results | words | 1 | Learning hub | "paste them into an e-mail / your report" | `ops_tour.FRESING_OT_tour_copy` |
| 18 | H1 | 128 | The red warning "F9 is al…ide Full access the Fresing key wins" cut | Wraps | 1 of 1 | Settings > Keys > F12 → F9 | words | 1 | Settings | Wrap the line | `ui_settings.py` keys tab |

**Known rows met again (counted, not repeated)** – waves 1–2's rows; their fix tasks are merged:

| known row | met by | count | now |
|---|---|---|---|
| K14 – 0439 row 11, 0441 row 20 (making the hub: "about 2–3 minutes") | H1, H2, H3: 4.8–5 min with three apps | +3 | **still** (0447) – a number on 4 cores, not a fault |
| K15 – 0456 row 11 (Go and the buttons move; scroll every time) | H1, H2, H3 | +3 | **still** (0447 left the double-click open) → row 12 |
| K7 / K12 – 0440 rows 7, 16, 17 (outputs in the tour folder, "Test tour 0.2.340" names, "lead chat") | H1, H2 | +2 | **still** for the tour itself (0450 cleaned the learner's crane only) |
| K17 – 0441 row 3, 0455 row 9 (a window over the main menus) | H1 (Make window over Help), H2 (Materials, Note, Settings) | +2 | **still** → your PC (row 1 is the worst case) |
| K16 – 0456 row 12 (menu items move) | H2: a click for Settings hit "Show all of Blender" | +1 | **still** |
| K10 – 0440 row 10 (sea mist) | H2, stop 24, Live preview | +1 | **still** (suspected: software drawing) |
| K26 – 0457 row 4 (empty cut-away under the sea) | H2, stop 13, Live preview | +1 | **still** → your PC |
| K27 – 0455 row 28 (Wear invisible) | H2, stop 1 | +1 | **still** (solid view, row 4) |
| 0440 row 25 ("moved by Boom up" words) | H1: the "moved by" sliders stay at 0 % | +1 | **still** (words) |
| K2, K3, K4 (0439 rows 2, 3; 0440 row 13) | H1: "about 1 min left", "Saved: … Open / Show in folder / Close", "Draft saves half: 960 × 540" | – | **fixed** (0444, 0445) |
| K8 (0440 row 8), K11 (0440 row 15), K28 (0455 row 21), K25 (0456 row 2) | H1 (9:16 holds the crane; "(tick Animation)"; "Unlock so it can move"), H3 (Open it now did not freeze) | – | **fixed** |

### 3. What worked well

- **Tessa, pass 1 (H1):** Go on every stop in 5–8 s; Next goes to the next stop and runs its Go; Note… lands in the
  results file; the Picture window's time left and "Saved: … Open / Show in folder / Close"; Render this view
  (Quality, Size, Shape, Light, a dated file name); Start later "Starts in 1 h 00 min – at 00:24" with Cancel; every
  paint scheme "× 2 schemes"; 9:16 holds the crane; Settings > Keys: search "render", F12 → F9, Reset all; Use the new
  Fresing looks greyed with "No Fresing assets pack was found on this PC"; Learn… with View / Show me / Build it
  yourself per set; the demo made in ~3 min with "Open demo project"; the baked-light page (soft shadows, 3 motion
  sliders).
- **Tessa, pass 2 (H2):** marks survive an app restart; Copy results writes `Test tour 0.2.340 results.txt`; the Go
  tooltip; stops 11 (size line 5000 × 3000 × 500, "Exported 20 parts as STL in mm"), 19 (Save into start scene), 31
  ("18 kept, 2 left out"), 136 (Restore window, Settings > Backups) word for word; the weather presets 20, 22, 23, 25
  in Live preview; the vessel page with rain and sea, no console errors.
- **Tessa, pass 3 (H3):** "Make the Learning hub…" box (136 stops, 61 projects, folder) and its progress line with the
  project's name; stops 39–41, 53, 54, 57–60, 62–66 matched their text; the Lift path table (227 moments, "worst:
  red", Clearance 2.56 m at frame 525) and "Model updated: 19 parts, 1 new, 1 missing"; each stop's "Where:" line.

### 4. Missing features (in the testers' words)

- "Make Go turn Live preview on, or tell me to." (H2; H3: "say if something only shows in a picture") → **P2**
- "I need the OK / Problem buttons and Copy results." (H3) · "Make the test tour from Help – a clear name." (H1, H3) → **P1**
- "Go should do what the stop says, for example baking the light for 116." (H1) → **P3**
- "The stop text next to Go, OK / Problem close to the list, a Find stop by number." (H1, H2) → **P5**
- "Each stop should show me the thing it talks about, close up, not the whole hall." (H3) → row 7
- "A button to close a window that has no title bar." (H2) → row 1 · "A 'show whole model' button." (H2; known 0457 row 8)

### 5. Did they finish?

| helper | pass | stops looked at | marked | result file | verdict |
|---|---|---|---|---|---|
| H1 | 1 (35) | 35 | 35: 30 OK, 5 Problem | `~/h_t1/Documents/Fresing Render/Test tour/Test tour 0.2.340 results.txt` (machine-local) | "The app works fine; the problems are words and Go buttons that don't do what the text says. Videos and the queue not rendered (lock busy)." |
| H2 | 2 (34) | 34 | 34: 24 OK, 10 Problem | `~/h_t2/…/Test tour 0.2.340 results.txt` | "The tour works and the marking is useful. The Materials window trap and the missing 'switch Live preview on' are what I would send back." |
| H3 | 3 (33) | 33 | 0 (learner's face, row 2) | none | "I can go through the stops but can't mark or send them, and about a third don't show what the text says." |

Not rendered on 4 cores: the turntable, finished and queue videos (107, 108, 110), the labels picture (109) – the lock
was busy (H1). The still (Draft, 1 min 47 s) and Render this view (46 s) were.

### 6. Coverage reached

- **Stops:** passes 1–3 = **102 of 136 stops** (crane hub 35, Looks / Import / cylinder / chips / 115 / 136 = 34, Motion
  39–71 = 33), each Go'd and looked at; 69 marked. Pass 4 (72–91, 93–104, 117, 118 = 34) is B9's. Note for B9:
  `coverage.md`'s set split puts **92 (chips, set `mill`) and 115 (`web3d_env`, set `vessel`) in pass 2** – done here.
- **Functions:** 165 of the 192 `core/functions.py` entries that name a tour stop are named by a stop of passes 1–3
  (pass 1: 73, pass 2: 43, pass 3: 49); the other 27 are pass 4's.
- **`coverage.py` on v0.2.340** (exit 1): 243 functions; **8 reached by no job** – `help.save_in_use`,
  `import.leave_out`, `import.settings`, `lifting.drawings`, `lifting.outlines`, `looks.use_new`,
  `panel.client_unlock`, `settings.assets_update`; 2 sets in no job (`leave_out`, `painted`) – all 8 and both sets
  were reached by tour stops here (31, 30, 69, 131, 119, 129) → the next wave's jobs should name them.

### 7. Method notes

- **Numbers:**

  | helper | stops | wall time | tool calls | tokens (harness) | shots |
  |---|---|---|---|---|---|
  | H1 (Sonnet · Medium) | pass 1 | 2 + 48 min (+ 9 min lock wait) | 427 | ~332,000 | ~120 |
  | H2 (Sonnet · Medium) | pass 2 | 43 min | 384 | ~317,000 | ~105 named (205 files) |
  | H3 (Sonnet · Medium) | pass 3 | 2 + 23 min | 195 | ~228,000 | ~75 |
  | W (Opus · High) | set-up, briefs, 2 repeats in the real app, code reads, report | ~1 h 40 min | – | – | ~15 |

  Helpers together **~877,000 tokens** – within 0436's ~1 million per block.
- **My brief said "test tour"** (the task's word); the app says "Learning hub" everywhere. H1 and H3 stopped after one
  minute ("there is no test tour") instead of the 30-shot minimum; a message from "the boss" set them going again
  (H2 had found it alone). Next tour brief: name it **"the Learning hub, from the Help menu"**. Row 17 keeps the words
  part as a small row.
- **Sonnet helpers** did the tour's work well (concrete marks, stop numbers, notes) but gave up early once and wrote
  some rows loosely (H1 row 2 mixed the app's Hide with H; H3's "missing feature" for OK / Problem was the learner's face).
  Each worst row was repeated or read in code by the worker before it went in.
- **Driver additions** (outside the repository, `~/persona_tools/`, as B4–B6): `drive.py start --home` (own HOME with
  Documents / Pictures / Videos / Desktop / Downloads, `XDG_DOCUMENTS_DIR`), `key NAME real` through `xdotool`
  (installed with apt; used by nobody), `browser.js` (Playwright, SwiftShader, 1366 × 768 / `--phone`; H1 and H2 used
  it for the pages). **`type` cannot type ";", ":" or "("** – the unknown key stops the step list – so H2's notes were
  cut there; not an app row. Map them in `fr_drive.py` when the driver moves to `tools/`.
- **Render lock** held: no slips; H1 waited ~9 min at the start (H3's hub make held it) and left the video stops
  unrendered. Three hub makes at once are the heaviest part of a tour block – a later block could make the hub once and
  let the other two helpers start 5 min later.
- **First click only focuses** (all three) – the known driver limit; H2's 4 lost marks are partly that.
- The worker's repeats: row 1 (Materials window: wheel + Esc) and row 2 (Help's entry gives the marks) in the real app
  on the helpers' own settings folders; rows 3–11, 13 by code read. Rows 15 (10, 38), 16 not repeated.
- No helper read app files, `app.log` or the settings folders; they read the results text the app named.

### 8. Fix tasks grouped by lane (for the lead)

Running tasks that hold files here: **0304** (Learning hub round 2: `tour.py` additively, `ui_tour.py`,
`ops_learning.py`, `hub_progress.py`, `lessons/`); 0479 (Lifting core only, no `blender/lifting*.py`); 0481 (study,
branch only); 0483 / 0485 (findings).

| task | rows | lane | files | when | model · effort |
|---|---|---|---|---|---|
| **F1** tour stops show what they say | 3 (tour side, after **P4**), 4 (after **P2**), 5 (after **P3**), 6, 7, 8, 10, 11, 13, 14 (text), 15 (2, 29, 27), 16, 17 | Learning hub | `blender/tour.py` (stops, `show_in_ui`, sets `flex_drawn`, `cables`, `welds`, `_backup_setup`), `blender/ops_tour.py` (Go, Copy words), `tools/tour_versions.py` record | after **0304** merges (it holds `tour.py`, `ui_tour.py`, `hub_progress.py`) and the owner's P2–P4 | Opus · Medium |
| **F2** the tester's way in + the panel's buttons | 2, 12 (+ **P1**, **P5**) | Learning hub | `blender/hub_progress.py`, `blender/ui_tour.py`, `blender/ops_tour.py` (only `TEST`) | after **0304**; with F1 or right after it (both touch `ops_tour.py`) | Sonnet · Medium |
| **F3** windows you can always close | 1, 14 (scroll), 18 | Windows / Settings | `blender/form_window.py` (`FRESING_OT_form_key` for the Materials and Settings windows), `blender/ui_material_picker.py`, `blender/ui_settings.py`, `blender/ops_setup.py` | now (no running task holds them) | Sonnet · Medium |
| **F4** Alt+H after the app's Hide | 9 | Keys / context menu | `blender/lock.py` (`APP_KEYS`), `blender/context_menu.py` | now; the stop text goes with F1 | Sonnet · Medium |
| your PC | 15 (stop 10 ghost labels, stop 38 the cylinder's 2 mm), K10, K26, row 4's looks in Live preview | – | – | at your next tour run | – |

**Tested and measured:** see section 7 (4-core web machine, v0.2.340, three apps at once). **Runs:** none – every push
touches only `tasks/` and `TASKS.md`, with `[skip ci]`.

**Subagents:** three helpers (Sonnet · Medium, general-purpose), each only with its persona brief; H1 and H3 were sent
one correction ("the test tour is the Learning hub, open it from Help"). None read code or wrote to the repository.

**Open points / follow-up tasks:** F1–F4 above; the owner's picks P1–P5; B9 does pass 4 (34 stops); the driver's
`type` map (";", ":", "(") and the brief word "Learning hub" for the task that moves the driver to `tools/`. Branch:
the work is on `claude/modest-darwin-hoz82j` (the session's branch, only task files) – it can be deleted once read.

**Owner's check:** P1–P5; on your PC – does the Materials window keep a title bar with an X on Windows (row 1), and
do the Live-preview looks (weather, mist, thunder flash, growth, marker bands) show with the graphics card.
