# 0455 – AI user tests, wave 1, block B4: animator (findings only)

**Who:** worker · **Status:** done – findings · **Branch:** `task/0455-ai-user-tests-b4`
**Started by:** lead, 30 Nov 2026 (owner 10:0x: "Wave 2: B4–B6 user tests"; 0436's first-wave blocks after B1–B3) · **Model:** Opus · effort High (the block's worker); helpers as in the table below
**Area:** none in the app – findings only. Pushes touch only `tasks/0455-ai-user-tests-b4.md`, `tasks/0455/` and `TASKS.md`, each with `[skip ci]`. No version, no claim, no `[full run]`.
**Not:** any file outside `tasks/` – no code changes, also not to the driver in `tasks/0436/`.

## Do

Run **block B4 of 0436's first wave** exactly as 0436's report says: read its **"How to run"**, **"4. Rules
that keep findings real"**, **"6. Size and cost"** and **"7. Pilot"** (`tasks/0436-study-ai-user-tests.md`), the helper
brief `tasks/0436/brief_template.md`, the jobs in `tasks/0436/coverage.py` (`JOBS`) and the driver `tasks/0436/drive.py`
+ `fr_drive.py` (copy them out of the repository as "How to run" step 3 says).

| helper | persona | jobs | model |
|---|---|---|---|
| 1 | Sanne, skilled animator | **A1 + A4** | Opus · Medium |
| 2 | Sanne | **A2 + A3** | Opus · Medium |
| 3 | Sanne | **A5 + A6** | Opus · Medium |

**What wave 1 taught (read the method notes of `tasks/0439-ai-user-tests-b1.md`, `tasks/0440-ai-user-tests-b2.md`, `tasks/0441-ai-user-tests-b3.md` – section 7 – before you start):**
- **Driver:** give each helper its **own `HOME`** in `drive.py start` (wave 1 mixed their Pictures / Documents);
  add **real keys and clicks** via `xdotool` (`apt-get install -y xdotool`; `key NAME real` / `click X Y real`) for
  when a simulated Esc or click does nothing. Key names in capitals (`A`). Keep these additions outside the repository
  and say in the report what you added (a later task moves the driver to `tools/`).
- **Brief lines to add:** `app.log` is off-limits to helpers; file names without brackets; "spend at least 20 minutes
  and 30 shots on each job before you call it done"; "before your answer, check the rules: no keys you did not read on
  the screen, the render lock before every long render".
- **Renders on 4 cores:** set the projects' quality to **Draft**, use the Time test and a short sample for videos;
  Final only small. A stuck render is **known** (0439 row 1 → task 0444): note it once, don't spend repeats on it.
- **First click only focuses** (B3 method note 1) – a driver limit, not a row.
- **Known rows:** wave 1's rows are being fixed (0444–0454). When a helper meets one, write it as "known (0439 row N)"
  with its count – no new row, no repeat. New rows only for what wave 1 did not report.

- **Version:** the newest `v0.2.*` tag when you start (`git tag -l 'v0.2.*' | sort -V | tail -1`; 0.2.297 at the time
  of writing) – name it in the report.
- **Helpers' files:** only invented / openly licensed models from the repository and the Learn window's sets, under
  plain names. Never the owner's STEPs, never the private vessel's equipment (CLAUDE.md section 6), never the Fresing
  400 or a test model of its size class.
- At most 3 helpers at once, never two Final renders at once; the budget per helper as 0436 section 6.
- Missing features go to an **Owner's picks** box at the top of the report (as 0440 did, with the choices written
  out); they are not fix tasks.
- **A4** ("queue the night's renders") starts from her projects of A1–A3: let helper 1 run A1, then A4 after helpers 2 / 3 have saved theirs (or give A4 the Learn window's crane if they are late – say which).
- She knows Blender: opening Full access when the app is in her way is in character – note **where** and **why** she did it (a row of its own kind: "left the app for Blender").

## Done when

- [x] Report in this file in 0436's format (sections 1–8: In short, rows worst first, worked well, missing features,
      did they finish, coverage reached via `coverage.py`, method notes, **fix tasks grouped by lane** with model ·
      effort and the files running tasks hold – check `git branch -r` and TASKS.md for 0444–0454)
- [x] Owner's picks box at the top; known rows counted, not repeated
- [x] Pictures for the worst rows in `tasks/0455/` (small crops); TASKS.md row "done – findings"

**Running beside it:** **0456** (B5 machines) and **0457** (B6 CNC + offshore) – each its own session and machine, no shared files. Code tasks run beside; nothing here touches their files.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker Opus · High), 30 Nov 2026, 09:40–11:20. Wave 1 block B4 on the tag
**`v0.2.297`** (37d14a41, the newest `v0.2.*` tag at the start), 4-core web machine, no graphics card, real app under
xvfb. Branch: `claude/pensive-bohr-ivobhu` (the session's branch).

**What changed:** nothing in the app. New: this report, two pictures in `tasks/0455/`, the TASKS.md row.

> ### Owner's picks (missing features – not fix tasks; please pick)
> | # | what Sanne asked for (her words) | who / jobs | choices |
> |---|---|---|---|
> | P1 | "One night queue for all my projects." Today the queue and its 22:00 start belong to one project; opening another project cancels the start ("The delayed start was cancelled: the project was closed") | H1 · A4 | (a) keep per project, say so where 22:00 is set · (b) a queue file outside the project that several projects add to · (c) a "Queue another project…" row that opens nothing |
> | P2 | "Let me render frames 300–320 as a draft MP4, or the whole film at 25 %. A 30-second minimum is useless for checking." Render animation ignores the timeline's Start / End; Build & play puts End back | H2 · A2, H3 · A5 (no draft video possible: 626 / 101 frames) | (a) "Draft: a piece" (from – to, s) under Video · (b) "every Nth frame" draft · (c) honour the timeline's Start / End with one line saying so |
> | P3 | "Show my labels and the title card in the viewport or the camera view." Labels, title / end card and logo are drawn only into the finished MP4 (code read: `callouts.py` – the boxes are put on by `video.build_sequence`); a time-test frame or queued still has none (`tasks/0455/r5_time_test_frame_no_labels.jpg`) | H2 · A2 | (a) an overlay in camera view · (b) the time test's frame with the labels on · (c) both |
> | P4 | "Let me key the joints myself – I to key, like everywhere in Blender." | H1 · A1 | (a) I on a joint's field adds a key to the built animation that Build keeps · (b) the field greyed after Build with "Stop it to move joints by hand" (today: it turns yellow, then shows 0 – row 13) |
> | P5 | "A camera path I can edit as a curve, not a key on every frame." | H1 · A1 | (a) Fly a path writes few keys (its points) · (b) a curve object she can edit |
> | P6 | "Let me add a machine from the Learning hub (or another project) into my project" / "copy and paste between projects". Ctrl+C / Ctrl+V refuses across projects ("Nothing to paste: select a model… and press Ctrl+C first"); Blender's Append of the hub's collection brought nothing visible | H3 · A5 | (a) "Add model from project…" in 1 Import · (b) Ctrl+C / Ctrl+V across projects · (c) only a line saying "use 1 Import > Imported models > Import again" |
> | P7 | "A weather timeline: changes as blocks I can slide, not just 'Add at playhead'." | H2 · A3 | (a) as asked · (b) a warning when two changes overlap (row 25) is enough |
> | P8 | "Let me resize the side panel." (dragging its edge did nothing through the driver – suspected driver) | H2 · A2 | check on your PC first |

### 1. In short (for the owner)

- **Three animator helpers ("Sanne", Blender every day) did the six jobs in the real app:** A1 yes, A3 mostly, A2, A4,
  A5 and A6 partly – **3 h 15 min of helper time, ~490 screenshots, no crash of the app** (one app was killed after an
  F12 render could not be stopped – known, task 0444).
- **New, worst:**
  1. **A House Planner house loses all its looks when a machine is imported next to it** – plaster, brick and oak become
     "Covers & panels", "Unsorted", "Glass parts" … and the house renders as a white box (row 1, repeated by the worker:
     52 of 52 house parts; cause in the code: every import sorts every part in the project).
  2. **After the app was killed, the restart offered only "Work that was never saved" (empty)** – the project's newer
     backup existed but was not offered; Sanne found it with Blender's File > Open (row 2, cause in the code).
  3. **A lead-motion step snapped the boom from 38° to 0 in one frame** and the trolley step before it came out flat;
     the warning that says so only flashed in the status bar (row 3, cause in the code).
  4. **A video cannot wait for the night:** both "Render animation" buttons start rendering at once; with 22:00 set,
     only that video starts now (row 4, code read). The night queue holds stills only.
  5. **Projects begun in a lesson or the Learning hub keep their output folder** (`Documents/Fresing Render/Lessons/
     Renders`, `…/Test tour/Renders`) after Save as in Documents – all three helpers (row 5, code read).
- **Known rows met again (counted, not repeated):** a render that Esc / ✕ cannot stop (0439 row 1 → 0444) 3 times; the
  Draft size line (0440 row 13 → 0444) 2 helpers; key edits lost at the next Build (hunt 10 rows 15 / 25 → 0422);
  windows over the main window's menus (0441 row 3) 3 helpers; set-up wizard rows (0439 row 6, 0440 row 19 → 0448);
  list tooltips "…_index" (0441 row 7 → 0451); the queue's silence and Final-first stills (0439 rows 2, 8 → 0445);
  the weather lesson pointer (→ 0446); the Learning hub's "about 3 minutes" (took 11–12, 0439 row 11 → 0447).
- **What worked:** the weather steps (every value keyable, "Flash at (s)"), Fly a path + "Add this view" + Look: At the
  model, the lead-motions editor, the time test's honest estimate, 22:00 with "Keep the app open and the PC on until
  then", logos on parts and on the 3D page with welds, the House Planner import itself, the Learn window.
- **Only your PC can check:** whether the Learn / output windows cover the main window's menus and questions on Windows
  (rows 9, 10 – no window manager here), Esc / ✕ on a running render (task 0444), a short draft video's time.

### 2. Rows, worst first

Helpers: **H1** = A1 + A4, **H2** = A2 + A3, **H3** = A5 + A6, **W** = worker. "(code read)" = cause found in the code
after all helpers were done; "repeated" = the worker did it again (Blender as a module).

| # | who | job | what Sanne did → what happened | what should happen | how often | smallest repeat case | kind | hurts | lane | proposed fix (one line) | where |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | H3 W | A5 | Imported the architect's house (File > Import House Planner scene…), then the crane (1 Import > Imported models > Import again) → the house lost every look: walls in "Covers & panels 34", "Unsorted 13", "Glass parts", "Signal towers & lamps"; it renders as a white box (`tasks/0455/r1_house_white_after_second_import.jpg`) | The house keeps its House Planner looks; sorting touches machine parts only | H3 1 of 1; **W repeated: 52 of 52 house parts** (plaster 22, brick 16, oak 3 … → FR groups) | Import the sample `.hpscene`, then any STEP import | wrong | 3 | Import / Looks | `sort_plan` / `apply_rules` leave the house's parts out (`house_import.parts`); also "Sort parts into groups" | `blender/logic.py` `sort_plan` ~118 (`build.iter_parts`), `apply_rules` ~141; `ops_import.finish_import` ~55 (code read + repeat) |
| 2 | H2 | A2 | F12 render could not be stopped → the app was killed. The restart offered only "Work that was never saved, from 09:59" (empty); "Restore a backup" listed nothing of her project. The newer backup (`…Test tour 0.2.297 files/Backups/Product video backup 10-13.blend`) was found only with Blender's File > Open | After an unclean end, offer the newest backup of the project that was open | 1 of 1 (code confirms) | Work in a saved project, kill the app, start again | lost work | 3 | Backups | Remember the last open project in the backup state file; at the next start offer its newer backup (or open it with the question) | `blender/backups.py` `offer` ~476 (no project open → only the unsaved folder), `core/backups.py` `folders` ~165 (code read) |
| 3 | H1 | A1 | Steps: Boom 0–3 s, Trolley 2–4 s → 500 mm, then a Lead motion step "Boom up and out" 4–8 s with "From where it is" ticked → at 4 s the boom snapped from 38° to 0 in one frame; the Trolley step gave no motion at all (flat 0 in the Graph Editor); the trolley came back when the lead step was unticked. No warning she saw while building – the text "'Boom' is not where 'Boom up and out' has it … it jumps there" appeared only later, during the time test | The lead step starts where the joints are (or the step row says so before Build); an earlier step is not wiped | 1 of 1 (code confirms the warning path) | Crane: the three steps above → Build & play → scrub 4 s | wrong | 3 | Motion (lead motions) | "From where it is" = from the joints' places at the step's start (work out the slider %), else the warning on the step's own row (a row that is always there); say which earlier step it overrides | `blender/lead_motions.py` ~505–535 (`lead_use_from` = the **slider's** place, `props.py` ~1730; the warning only via `self.report` in `ops_motion.anim_build` ~1154) (code read) |
| 4 | H1 | A4 | Night queue: 22:00 set ("Starts in 11 h 51 min – at 22:00"); wanted to add two videos for tonight → the only route, Make > Animation > Render animation (and 6 Animation's), starts it at once – its tooltip says "starts the queue"; with a delayed start set only that video starts now | A video can join the night (Add to queue / "now or at 22:00?") | seen 1 of 1, code confirms both buttons | Queue > Start later 22:00 → Make > Animation → hover / press Render animation | wrong | 3 | Render queue | With a delayed start set, Render animation asks "Now / With the others at 22:00"; 7 Render queue gets "Add this animation" without start | `ui_motion.py` ~1293 and `ui_top.py` ~442 (`op.start = True`), `ops_motion.FRESING_OT_queue_add` ~1365 (code read) |
| 5 | H1 H2 H3 | A1 A2 A3 A6 | Saved a lesson / Learning-hub project in Documents ("Crane film Sanne", "Hero Sanne") → renders, time tests and the 3D page still went to `Documents/Fresing Render/Lessons/Renders` or `…/Test tour/Renders`; "Show in folder" showed them there | Outputs follow the saved project ("Renders" next to it, as set up) | 3 helpers, H3 2 of 2 | Learn > any lesson / View → Save as in Documents → Render image | wrong | 2 | Learning sets | Lesson and hub projects store no output folder of their own (0440 row 7's 3D-page case → 0450) | `blender/lesson.py` `new_project` ~817 (`tour._fresh(…, Lessons/Renders)`), `blender/tour.py` `_fresh` ~6968 (code read) |
| 6 | H1 H2 | A1 A3 | Save As (File > Save As / Ctrl+Shift+S) of a Show me / Build it yourself project opened in the app's install folder `…/extensions/…/fresing_render/data/`, named `TEST.CRANE.blend` | Documents, with the lesson's name | 2 helpers, 1 of 1 each | Learn > Crane > Show me → File > Save As | wrong | 2 | Learning (lessons) | The lesson's new project proposes Documents and its own name (suspected cause: Blender's last folder = the model's import from the data folder; the name: 0441 row 11) | `blender/lesson.py` `new_project` ~808, `tour._fresh` (suspected) |
| 7 | H1 | A1 | Moved a boom key in the Graph Editor, changed the Boom step's Duration 3 → 2.5 s, Build & play → her key was replaced by the app's, no message she saw (an unchanged rebuild had said "your own keys of joint 'Boom' kept") | Keep the edit (shifted with the step) or ask first | 2 of 2 | Build → Graph Editor: G a key → Duration 3 → 2.5 → Build & play | lost work | 3 | Motion (animation) | **known kind:** hunt 10 rows 15 / 25 → **0422** points 2 and 6; add this case: a duration change moves every key (match by time within the step) | `blender/animation.py` `_merge_keys` ~403 (matches only the same frame and value) (code read) |
| 8 | H2 | A2 | Render > Render Image (F12) at frame 313 while setting up the video → it rendered at the hidden Picture settings (HD Final), not the video's Draft; Esc, Esc real, ✕ (also real) did nothing; File menu dead → app killed (→ row 2) | Say which settings F12 uses; Esc stops it | 1 of 1 + 4 stop tries | Product video set → Render > Render Image → Esc | wrong | 3 | Render | **known:** stopping = 0439 row 1 → **0444**; new: F12 says "Picture settings: HD, Final" before it starts | `blender/ops_main.py` `RenderStill` (0444's area) |
| 9 | H1 H2 H3 | A1 A2 A4 A6 | The Learn window and the Make output windows (Animation, Picture) lie over the main window: top-bar menus (Render, File, Fresing) open **behind** them and look dead; the Picture window covered Build & play; H3 could not close Learn (Esc, Esc real, a second click) | Menus and the left panel stay usable; Learn closes with its X / Esc | H2 3 of 3, H3 2 of 2, H1 2 | Make > Animation → click Render in the top bar | wrong (partly no window manager here) | 2 | Windows | **known kind:** 0441 row 3 (→ 0448); owner's PC: are menus usable with an output window open? | `blender/form_window.py`, `ops_make.py` (owner's PC first) |
| 10 | H3 | A6 | In a changed hub project: Learn > Welds **View** → Blender's "Save changes before closing? Welds.blend" opened **behind** the Learn window; View seemed to do nothing; found only via Ctrl+O | The question shows in front (in the Learn window) | 2 of 2 | Change a hub project → Fresing > Learn… > any View | wrong | 3 | Learning (hub) | Goes with **0447** (View asks before an unsaved project goes): its question in the Learn window | `blender/ops_learning.py` `FRESING_OT_learn_view` ~271 (`wm.open_mainfile` from a function window) |
| 11 | H2 | A2 | 7 Render queue: "−" on a Waiting job did nothing (normal and real click), after a Stop now; earlier a double click on Render animation had added 2 jobs without a word | The job goes; a second add asks | 2 of 2 | Queue: Stop now → select a Waiting job → − | wrong | 2 | Render queue | Mark a removed job skipped also when the queue is not running (likely cause: the status sync puts back every job of the last queue folder not skipped) | `ops_motion.py` ~1537 (`skip` only while running), `queue.py` ~872 (sync re-adds) (code read, cause likely) |
| 12 | H2 | A2 | People > Add person "for scale" next to the small product: at 1.75 m its shoe fills the frame; moving it with G was undone by Build & play; Edit points moves the path but not its first point | Start point draggable; a note when a person blocks the camera | 2 of 2 | Product video set → People > Add person → Build & play | friction | 2 | Props / people | Akin to 0440 row 9 (→ 0362): place the person beside the model, its start point editable | `blender/people*.py` (not read) |
| 13 | H1 | A1 | After Build: typed 300 mm in the Trolley field (4 Motion > Joints), hovered it, pressed I → the field turned yellow, after a frame change 0 mm, the key did nothing; the field's tooltip title is "fr_value" | Key the joint, or the field says keys come from steps | 2 of 2 | Build → frame 201 → Trolley 300 → I → change frame | wrong / left the app for Blender | 2 | Motion | Owner's pick P4; meanwhile grey the field while built ("Stop it to move joints by hand" is the row above) and a plain tooltip | `blender/ui_motion.py` `_value_row` ~33 (the motion empty's `["fr_value"]`) (code read) |
| 14 | H1 H3 | A1 A5 | Graph Editor: the joints' keys show only after Show Hidden and Only Show Selected off; channels "FR Joint Boom (motion) / fr_value"; camera keys one per frame. H3: "Edit keys in the Graph Editor" with a camera-only animation → "This animation moves no joint…" and nothing opens | The button opens the editor with the animation's keys showing, the camera's too | H1 always, H3 1 of 1 | Build → Edit keys in the Graph Editor | left the app for Blender | 2 | Motion (animation) | Into **0422** point 5: filters set so the keys show; open for a camera-only animation too | `ops_motion.py` `anim_graph` ~1213 (0422's area) |
| 15 | H1 | A4 | First queued stills (added before she set Draft) ran Final HD: "5 %" for 7.5 min, no time left, no size or quality per item | Each item shows its quality, size and time left | 1 of 1 | Queue > Current view → Start now | friction | 2 | Render queue | **known:** 0439 rows 2 / 8 → **0445** (add: quality + size on each row) | `blender/queue.py` (0445) |
| 16 | H1 H3 | A4 A5 A6 | Picture window says 960 × 540, the Draft file is 480 × 270 | Same number | H1 1, H3 2 of 2 | Picture: 540p + Draft → render | words | 1 | Render | **known:** 0440 row 13 → **0444** | – |
| 17 | H3 | A6 | Final 540p still showed 21 min: Esc, Esc, Esc real did nothing; the render window's ✕ stopped it | Esc stops it | 3 of 3 | Picture Final → Render image → Esc | friction | 2 | Render | **known:** 0439 row 1 → **0444** | – |
| 18 | H1 | A4 | 7 Render queue: "Start now" (to test) dropped the 22:00 plan; "Stop after this frame" changed nothing visible; "All scenes" pressed twice added Hero view / Exploded view twice | Keep the plan (or say it goes); "stopping after this frame…"; skip duplicates or say so | 1 / 1 / 2 of 2 | Start later 22:00 → Start now; All scenes ×2 | friction | 2 | Render queue | Into **0445**: words for Start now, a "stopping…" state, no silent duplicates | `ops_motion.py` `queue_start_now` ~1470 (by design: starts the delayed queue now), `queue_add` ALL_SHOTS ~1350 |
| 19 | H2 | A3 | Weather changes overlap with no word: Thunderstorm 2–7 s, Hail 6–11 s, Hot 8.4–13.4 s. The names differ between the picture grid and the list: Thunder / Thunderstorm, Grey sea / Grey North Sea, Sea mist / Fog / sea mist; clicking a preset picture does nothing (only the word under it) | Warn on overlap; one name each; the picture clicks | 1 of 1, always, 2 of 2 | Weather & time → Change in a video → Add at 50 / 150 / 210 | friction / words | 1 | Scene (weather) | One name per preset, a note on overlapping changes, the picture as a button | `blender/weather.py`, `ui_*` weather panel (0452 holds `weather.py`) |
| 20 | H2 | A3 | Weather lesson: the text said "Click the picture Grey sea", the highlight was on Clear day; picking Clear day still finished the step | Text and highlight agree | 2 of 2 | Learn > Weather > Build it yourself | words | 1 | Learning | **known:** the weather pointer → **0446** | – |
| 21 | H3 | A5 | Full access: G on the crane said "BOOM.ASM is locked in place – … right-click it > Unlock"; Blender's right-click menu there has no Unlock (unlocked in 2 Structure) | The hint fits the mode ("2 Structure > Locked in place") | 1 of 1 | Full access → click a part → G | words | 1 | Structure | Name 2 Structure in Full access | `blender/place.py` ~110 (not read further) |
| 22 | H3 | A5 | Full access after a second import: the side panel showed sections 5–8 above 1–4 | 1 to 8 | 2 of 2 | Full access → Import again → look at the side panel | friction | 1 | Panels | Check the order after an import in Full access (suspected: registration order) | `blender/panels.py` (not read) |
| 23 | H3 | A5 | After the House Planner import, What's next said "3 Looks > Sort parts into groups…" (which would sort the house – row 1) | House advice (camera, a machine next to it) | 1 of 1 | Import an `.hpscene` → What's next | words | 1 | Import / Looks | With F1: no sorting advice for a house | `blender/ui_top.py` (What's next) |
| 24 | H1 | A1 | Lead motions editor: Test took the built animation off without a word; Boom step To accepted 400° with limits −2…38° | Ask / note; clamp or warn | 1 / 1 | Edit lead motions… → Test; Step To 400 | friction / wrong | 1 | Motion | A line before Test; a limit note on the step row | `lead_motions.py` (`took_off`), `ui_motion.py` |
| 25 | H2 | A2 | "Save as a new project" > Other folder… > Save As: the file was saved, the first window stayed open with the old folder | It closes | 1 of 1 | Ctrl+Shift+S → Other folder… → Save As | friction | 1 | Projects | Close it after the save | `ops_*` save-as-new (not read) |
| 26 | H2 | A2 | People > Edit points put her in Edit Mode; Tab to leave: "That is a Blender key"; she used the mode list | Enter / Esc / Done leaves Edit points | 1 of 1 | People > Edit points → Tab | left the app for Blender | 1 | Props / people | A Done button (or Tab allowed while editing points) | `lock.py` `BLENDER_KEYS` (not read) |
| 27 | H3 | A5 | A Learning-hub project with only a selection change asked "Save changes before closing? Test tour 0.2.297.blend" | No question for a selection | 2 of 2 | Learn > Crane View → click a part → open another file | friction | 1 | Learning sets | – (Blender marks a selection as a change; note for 0447) | – |
| 28 | H3 | A6 | Wear 0.3 and Rust 0.4 on the plates group: no visible change in the Draft still | Visible | 1 of 1 (suspected) | 3 Looks > group > Wear / Rust → Draft | wrong (suspected) | 1 | Looks | Repeat on the owner's PC at Final first | – |
| 29 | H1 | A1 | The joint drop-down of a Move joint step: clicking "Trolley" did nothing (also real); typing + Return worked | Click picks | 3 of 3 | Step → Joint → click an entry | friction (suspected driver) | 1 | – | Owner's PC check | – |
| 30 | H1 H2 H3 | all | Words: list tooltips "blocks_index / Select List Item." (**known** 0441 row 7 → 0451); "fr_value" (row 13); "Test tour 0.2.297" as a project and folder name (0440 row 16 → 0450); the music picker filled with a folder + the logo browser lists `.wav` (0441 row 19 kind → 0444) | Plain words | many | – | words | 1 | several | Into each file's next task | – |

**Known rows met again (not repeated as rows above, counted):** render not stopped by Esc / ✕ – 3 times, 2 helpers
(0439 row 1); Draft size line – 3 (0440 row 13); key edits lost – 2 of 2 (hunt 10 row 15); windows over menus – 3
helpers (0441 row 3); set-up wizard: two-plus ticks give All functions but the open project stays Essentials (H3 1 of 1,
0439 row 6) and its Next / buttons move down when a hint appears (H3 2 of 2, 0440 row 19) → 0448; the Learning hub
promised "about 3 minutes" and took 11–12 (H2, H3; 0439 row 11 → 0447); the queue silent and Final first (0439 rows 2,
8); the weather pointer (→ 0446); the person in front of the camera (0440 row 9 → 0362).

### 3. What worked well (Sanne)

- **Learn window:** View / Show me / Build it yourself per set; Crane Show me with **Play on** ran the whole lesson and
  ended "Lesson finished: everything you made stays in the project"; the weather lesson in 4 steps.
- **6 Animation:** + animation, the step list with times ("Orbit 90° 0–14 s"), **Camera > Fly a path** with "Add this
  view" ×3 and **Look: At the model** – a flying camera in about a minute; an Orbit step right the first time.
- **"Built with your own keys"** / "your own keys of joint 'Boom' kept" when nothing else changed; the tooltip of "Stop
  it to move joints by hand" says plainly that hand keys go.
- **Lead motions editor:** new motion, Add joint, At 0 % / 100 %, Test – her own "Trolley in" worked.
- **Weather steps** are full steps: every value keyable (Lightning 0.70), "Flash at (s)" with an excellent tooltip;
  Live preview showed rain, a wet quay, puddles, then hard sun. Her verdict: "lovely and controllable; I'd use this."
- **Video finishing:** Product video settings (Title, Title card, End card), Brand kit & logo took the PNG at once,
  Music under the video (volume, fade), Add a label ("Click the spot…" → "Label added on 'HOUSING'"), People's "How it
  works" and Draw path with numbered points; a WAV that could not be read got a clear message.
- **Render queue:** "At … 22:00 → Starts in 11 h 51 min – at 22:00 · Keep the app open and the PC on until then"; the
  **time test** ("98 s per frame … about 8.9 h for 326 frames"; a real frame) – honest before a long video; Open log,
  Show in folder.
- **House:** File > "Import House Planner scene…" in seconds, its panel ("Moments to bake", "Bake and export…") clear;
  1 Import > Imported models with search and **Import again**.
- **Looks and web:** Logos & stickers (picture, Add decal…, click on the part, Width); the **3D page** in 20.6 s with
  texture size, camera views as buttons, **welds and logo on the page**; "Backup saved 10:07"; Save as a new project.

### 4. Missing features

In the Owner's picks box at the top (P1–P8). Also asked, small: "Tell me before a rebuild throws away my curve edits"
(H1 → row 7 / 0422), "Show quality and size per queue item, and the time left" (H1 → row 15 / 0445), "Edit the camera
keys in the Graph Editor from the button" (H3 → row 14 / 0422).

### 5. Did they finish?

| job | result | file | Sanne's verdict |
|---|---|---|---|
| A1 crane my way | **yes**, partly her way: 13 s "Sanne crane" – Boom, Trolley, Fly a path camera, the app's lead motion and her own "Trolley in"; her curve edits did not survive step changes | `Crane film Sanne.blend`, 435 KB | "Fast to block out, but my own keys are second-class." |
| A2 finish a video | **partly**: title, logo, music, 2 labels, 1 walking person set; no draft video (626 frames at ~140 s each here); 2 single draft frames without the labels; work lost once, found in a backup | `Product film Sanne.blend`, 816 KB | "Setting up is quick, but I can't preview what the client will see, and F12 nearly lost my afternoon." |
| A3 weather film | **mostly**: Clear day → Thunderstorm with lightning (flashes at 4 s and 5.5 s) → Hail → Hot and calm on the Quayside, 90° orbit; Live preview at 4 frames + a time-test frame; no video (frame count) | `Weather film Sanne.blend`, 6.0 MB | "The weather steps are lovely and controllable." |
| A4 night queue | **partly**: 22:00 set on the crane's queue (Hero view, Exploded view); time test done; one draft still rendered and right (`…/Lessons/Renders/Crane_film_Sanne_Queue_camera_480x270_draft.png`, 64 KB); **no videos** (row 4); the team's other projects arrived after her 10-minute window (method note) and a second project cannot join the queue (P1) | – | "Fine for one project's stills; a real night of several films isn't possible." |
| A5 house backdrop | **partly**: the crane in front of the house, 2 draft pictures; no video (time test: 89 min); the house a white box after the crane's import (row 1) | `House film Sanne.blend`, 490 KB | "Getting a machine next to the house cost me half the time, and it ate the house colours." |
| A6 look pass | **partly**: welds (View), the client's logo on a part, Wear / Rust, a Draft hero still (112 KB), the **3D page** (2.3 MB + 1.0 MB `.glb`) with welds and logo; the better still stopped at 21 min; finishes, painted faces, own material and light not reached (budget) | `Hero Sanne.blend`, 836 KB | "Welds, logo and web page are good. I lost a lot of time to the Learn window." |

### 6. Coverage reached

Planned functions (`tasks/0436/coverage.py` `JOBS`, coverage check on v0.2.297: exit 0) – **used** / *not reached*:

- **A1:** **animation.add, joint_step, build, lead_motion_step, motion.lead_motions, animation.camera_path,
  scene.camera** (Fit camera to the whole motion), animation.graph_keys (Blender's Graph Editor; the button by H3) ·
  *animation.fade, trails, motor, back_to_cad, help.blender_all (H3 used it in A5), help.blender_editors,
  help.quiet_menus, settings.keys, panel.task_workspaces, scene.start_scene_save*. Mode Show me: **used**.
- **A2:** **animation.labels, cards, music, brand, people, queue.video** (Render animation + time test) ·
  *animation.finishing, watermark, scene.props_detail, scene.props*.
- **A3:** **scene.weather, weather_presets, animation.weather_change, scene.lightning, hail, heat,
  animation.weather_step** (Background: Quayside) · *scene.sea_mist, night, sea_ground, looks.marine*. Mode Build it
  yourself: **used**.
- **A4:** **queue.still, queue.time_test, queue.start_later, panel.make** · *queue.video (row 4), queue.schemes,
  scene.render_view, help.backups (H2 used Restore a backup), settings.exports, scene.turntable*.
- **A5:** **house.import** · *house.toolbox (bake / export), scene.surroundings, scene.weather*.
- **A6:** **looks.welds** (View), **looks.decals, looks.rust, looks.adjust** (Wear), **web.welds** · *looks.weld_copy,
  weld_symbols, weld_list, weld_cad, faces, finishes, carbon, own_materials, rule_sets, rules, find, schemes,
  light_look, scene.light, xray, cutaway, web.light, looks.picker*.

**Not reached by B4 (for the next wave):** the A6 look functions above (give A6 alone to one helper), house.toolbox,
queue.schemes, scene.turntable, settings.keys / exports, the Blender-mode functions (help.blender_*, quiet menus),
animation.fade / trails / motor / back_to_cad, sea mist / night / marine looks.

### 7. Method notes

- **Driver additions (outside the repository, `~/persona_tools/`; for the task that moves the driver to `tools/`):**
  `drive.py start --home <folder>` gives each helper its own `HOME` (Documents, Pictures … made at start) – no mixing
  this time; `key NAME real` / `click X Y real` send real X events with `xdotool` (`fr_drive.py`: a key map
  ESC → Escape, RET → Return …; the click moves the pointer twice first); `browser.js` (Playwright, SwiftShader,
  1366 × 768: `wait`, `click`, `drag`, `wheel`, `shot`) for the 3D page – it showed the welds.
- **Brief lines added** as the task asked (app.log off-limits, names without brackets, ≥ 20 min / 30 shots per job,
  the rule check before the answer, Draft / time tests, real events as the second try). No helper read `app.log`, the
  settings folder or code.
- **Render lock slips (2):** H2 and H3 each chained `mkdir render_lock && …` so badly once that the render started
  although `mkdir` had failed (H2's was the unstoppable F12 – 8 min of shared cores; H3's a 20 s draft). Next brief:
  "run `mkdir` alone, read its answer, then render".
- **A4 needs the others' projects:** the product and house films arrived at 10:25 / 10:31, after H1's 10-minute window
  (H1 used crane + the Learn window's weather). Next wave: run A4 as a **fourth, later helper** (or by the worker)
  once A1–A3 / A5 are saved.
- **Budget:** H1 59 min, ~175 shots, 350 tool calls, 274,537 tokens; H2 67 min, ~170 shots, 380 calls, 298,675; H3
  69 min, ~145 shots, 378 calls, 298,976. **872,000 helper tokens** – 0436's ~1 million per block holds. Shots went
  over 150 for H1 / H2 (many small crops).
- **CPU only:** frames took 53–175 s at 960 × 540 Draft, so no draft video was finished – this made P2 / P3 hurt more
  here than on a PC with a graphics card. The Learning hub took 11–12 min with three apps on 4 cores.
- **Driver limits (not rows):** a double click does not rename a list row or open a folder in the file browser
  (typing paths works); the first click after a window opens only focuses; the Picture window drew blank until the
  mouse moved (H3, 2 of 2 – probably the same); dragging the side panel's edge did nothing (P8, check on your PC).
- **Worker repeats / code reads:** row 1 repeated with Blender as a module (house + crane import, 52 / 52 parts
  re-sorted); rows 2, 3, 4, 5, 7, 11, 13, 18 by code read; row 6 cause suspected.

### 8. Fix tasks grouped by lane (for the lead)

Running / waiting tasks that hold files (TASKS.md on `main`, 30 Nov ~11:00): **0381a** `logic.py` (running) · **0423**
`lead_motions.py`, `house_import.py`, `ui_left.py` (running) · **0399** `ops_motion.py` (open) → **0422** `animation.py`,
`ui_motion.py`, `ops_motion.py` (waits) · **0444** render stop (running) · **0445** `queue.py` (open) · **0446**
`lesson.py`, `lessons/*` (open) · **0447** `ops_learning.py`, `learning.py` (waits for 0420) · **0450** `tour.py` sets
(waits for 0434) · **0452** `weather.py`, `cameras.py`, `states.py` (waits) · **0359** `ui.py` (running) · **0350a**
`props.py` (running).

| task | rows | what | files | after | model · effort |
|---|---|---|---|---|---|
| **H1 – a house keeps its looks** | 1, 23 | Sorting (import, Sort parts into groups, rule sets) leaves the house's parts out; What's next gives house advice; a test: house + STEP import keeps every house material | `blender/logic.py` (`sort_plan`), `blender/ops_import.py` (if needed), `blender/ui_top.py` (What's next line), tests | **0381a** (`logic.py`); reads `house_import.parts` only (0423 holds the file – no edit) | Sonnet · Medium |
| **H2 – the backup after a crash** | 2 | The backup state remembers the last open project; at a start after an unclean end the question offers that project's newer backup ("Open it with its backup") | `blender/backups.py`, `core/backups.py`, `blender/ops_backups.py`, tests | – (free) | Sonnet · Medium |
| **H3 – lead-motion step starts where the joints are** | 3, 24 | "From where it is" = the joints' places at the step's start (work out the slider %), else a warning on the step row before Build; name the earlier step it overrides; Test asks before it takes the build off; step To beyond limits noted | `blender/lead_motions.py`, `blender/ui_motion.py` (step row), tests | **0423** and **0422** | Opus · Medium |
| **into 0422** (Animation keeps edits 2) | 7, 14 | A step's duration change keeps a hand edit (match by time within the step) or says so in the panel; Edit keys in the Graph Editor shows the keys (filters) and opens for a camera-only animation | `animation.py`, `ops_motion.py` (0422's own) | – | as 0422 |
| **into 0445** (queue words) | 11, 15, 18 | "−" removes a waiting job after Stop now; quality + size on each row; "stopping after this frame…"; Start now says the 22:00 plan goes; All scenes skips duplicates | `queue.py`, `ops_motion.py` queue operators (**after 0399**) | 0399 for `ops_motion.py` | as 0445 |
| **H4 – a video can wait for the night** | 4 | With a delayed start set, Render animation asks "Now / With the others at 22:00"; 7 Render queue: Add this animation (no start); tooltip | `ui_motion.py` ~1293, `ui_top.py` ~442, `ops_motion.py` `queue_add` | **0445**, **0422** | Sonnet · Medium |
| **into 0450 + 0446** (learning projects) | 5, 6 | Lesson and hub projects store no output folder (outputs follow the saved project); a lesson's Save As proposes Documents and the lesson's name | `tour.py` `_fresh` (0450), `lesson.py` `new_project` (0446) | as those | as those |
| **into 0447** (View asks) | 10 | Its "unsaved changes" question shows in the Learn window, not behind it | `ops_learning.py` | as 0447 | as 0447 |
| **H5 – animator small points** | 12, 19, 21, 22, 25, 26 | Weather: one name per preset, the picture clickable, a note on overlapping changes (after 0452); the person's start point editable; the Full-access Unlock hint; the panel order after an import; Save-as window closes; Edit points' Done | `weather.py` + its panel (after **0452**), `people*.py`, `place.py`, `panels.py`, the save-as operator, `lock.py` (after **0449**) | 0452, 0449 | Sonnet · Medium |
| **owner's PC** | 9, 17, 28, 29 | Output / Learn windows over menus; Esc on a render (0444); Wear / Rust in a Final still; a drop-down click | – | – | – |

**Tested and measured:** 3 helpers (Opus · Medium) on v0.2.297, 6 jobs, 3 h 15 min, ~490 shots, 872,000 tokens; the
worker's repeat of row 1 (Blender as a module: 52 / 52 house parts re-sorted after `fresing.import_step`); code reads
for rows 2–7, 11, 13, 14, 18; `tasks/0436/coverage.py` on the tag (exit 0).

**Runs:** none – every push touches only `tasks/` and `TASKS.md`, with `[skip ci]`.

**Subagents:** three persona helpers (general-purpose, Opus · effort Medium), each with only its brief (persona card,
two jobs, the driver, the rules); none read code or app files; none wrote to the repository. Re-done by the worker after
them: row 1's repeat, the code reads, the matching to wave 1's rows.

**Open points:**
- Move the driver to `tools/` with this block's additions (`--home`, `real`, `browser.js`) – 0436's open point.
- A4 as a later, fourth helper in the next wave; A6 alone (it is too big beside A5).
- The work is on the session's branch `claude/pensive-bohr-ivobhu` (the lead's earlier commit is on it too); the
  report files are under `tasks/` only.
