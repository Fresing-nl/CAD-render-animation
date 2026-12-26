# 0439 – AI user tests, wave 1, block B1: newcomers (findings only)

**Who:** worker · **Status:** done – findings (30 Nov) · **Branch:** `task/0439-ai-user-tests-b1`
**Started by:** lead, 30 Nov 2026 (owner 07:4x: "AI user-test wave 1"; method = study 0436) · **Model:** Opus · effort
High (the block's worker); helpers as in the table below
**Area:** none in the app – findings only. Pushes touch only `tasks/0439-ai-user-tests-b1.md`, `tasks/0439/` and
`TASKS.md`, each with `[skip ci]`. No version, no claim, no `[full run]`.

## Do

Run **block B1 of 0436's first wave** exactly as 0436's report says: read its **"How to run"**, **"4. Rules that keep
findings real"**, **"6. Size and cost"** and **"7. Pilot"** (`tasks/0436-study-ai-user-tests.md`), the helper brief
`tasks/0436/brief_template.md`, the jobs in `tasks/0436/coverage.py` (`JOBS`) and the driver `tasks/0436/drive.py` +
`fr_drive.py` (copy them out of the repository as "How to run" step 3 says).

| helper | persona | jobs | model |
|---|---|---|---|
| 1 | newcomer (as the pilot's Lotte) | **N1 + N2** | **Sonnet · Medium** – compare with the Opus pilot: does it find rows 1–12 too? |
| 2 | newcomer | **N3 + N4** | Opus · Medium |
| 3 | newcomer | **N5 + N6** | Sonnet · Medium |

- **Version:** the newest `v0.2.*` tag when you start (`git tag -l 'v0.2.*' | sort -V | tail -1`; 0.2.295 at the time
  of writing) – name it in the report.
- **Re-check the pilot's 12 rows** (0436 section 7) as "holds / partly / still stands", like 0411 did for 0380.
- **Helpers' files:** only invented / openly licensed models from the repository, under plain names (`Crane A.step`).
  Never the owner's STEPs, never the private vessel's equipment (CLAUDE.md section 6), never the Fresing 400 or a test
  model of its size class. N6's house: the repository's example house.
- At most 3 helpers at once, never two Final renders at once; the budget per helper as 0436 section 6.
- Missing features go to an **Owner's picks** box at the top of the report (as 0411); they are not fix tasks.

## Done when

- [x] Report in this file in 0436's format (sections 1–8: In short, rows worst first, worked well, missing features,
      did they finish, coverage reached via `coverage.py`, method notes, **fix tasks grouped by lane** with model ·
      effort and the files running tasks hold)
- [x] A line on the Sonnet question (helper 1 vs the Opus pilot): keep Sonnet for plain personas or not
- [x] Pictures for the worst rows in `tasks/0439/` (small crops); TASKS.md row "done – findings"

**Running beside it:** **0440** (B2 sales) and **0441** (B3 engineer) – each its own session and machine, no shared
files. Code tasks of the 30 Nov wave run beside; nothing here touches their files.

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Opus, effort High), 30 Nov 2026, 06:48–08:05. Wave on the tag **`v0.2.295`**
(1b43e40 – the newest `v0.2.*` tag at the start; the same tag as the 0436 pilot), 4-core web machine, no graphics card,
the real app under xvfb (1920 × 1080), driven only by `tasks/0436/drive.py` + `fr_drive.py`.

**What changed:** nothing in the app. This report, small pictures in `tasks/0439/`, the TASKS.md row.

> **Owner's picks (missing features – not fix tasks)**
> 1. **A quick clip:** "Just give me a quick 10-second clip to send by mail, I don't care if it's not perfect" (helper 2,
>    N3) – Small + Fast preview still estimated 46–60 min here (CPU); on your PC it may be minutes – check before picking.
> 2. **Say how long before a picture starts** – all three helpers ("tell me how long first", "minutes, not just %").
>    The video's Time test already does this; a picture does not (row 2).
> 3. **The tidy-up offer sooner:** "a tidy-up that doesn't wait for 10 starts" (helper 3, N5: the declutter question
>    comes after 10 app starts – `THRESHOLD_DEFAULT`; she had 5).
> 4. **One button for the newcomer's job:** "Take a picture of the house in the morning" (helper 3); "a plain 'make it
>    move' path without the words joint and slide" (helper 1).
> 5. **Two ticks in the first-start set-up = All functions** for a newcomer? (pilot row 9, met again by all three –
>    row 6 is the bug part; whether two ticks should give everything is yours).
> 6. **Set-up's last page offers the house:** ticked "Houses from House Planner", the last page offered only "Import your
>    first STEP" (helper 3; Import House Planner scene is only under File).
> 7. "Make the sunset and the storm picture in one go" (helper 2) – the queue can, she did not find it from the weather
>    panel.

### 1. In short (for the owner)

- **Three newcomer helpers, 6 jobs, 100 minutes of helper time, ~650,000 tokens.** No crash, no lost work.
- **The worst: a picture cannot be stopped.** Once Render image / Render this view / Make > Picture runs, Esc and the
  ✕ next to "Rendering…" do nothing and the main window takes no clicks until it is done – **all three helpers** (one
  waited 29 min, one closed the app). I repeated it with a *real* key press and mouse click (not the test driver): same.
  In plain Blender on the same machine, and with Blender's own render started inside the app, Esc / ✕ stop it at once –
  so it is the app's render button (row 1, cause narrowed by experiment). **On your PC:** start a Final render of the
  crane, press Esc – does it stop?
- **Lessons:** both lessons tried (crane, mill) start with the model as a speck under the step card (pilot row 6 again),
  "Build and play" in Show me does not play (pilot row 4, now in the mill lesson too), the mill lesson quietly queues a
  full-size picture that blocks the newcomer's own video test, and "Build it yourself" after Show me goes on at step 10
  instead of letting her start.
- **The first-start set-up** says "New projects start in: All functions" and she lands in Essentials – all three
  helpers (pilot row 9 again).
- **Worked well:** the 6-step welcome, the Learn window (lessons by name, View / Show me / Build it yourself), the Show
  me step cards with the glowing button, the weather preset pictures, Import House Planner scene (8 s), the video's Time
  test ("about 1.8 h for 61 frames at 960x540" told her to change settings), Draft pictures with "Saved … Open / Show in
  folder".
- **Sonnet:** keep it for plain personas, with two brief changes (section "Sonnet or Opus").

### 2. Rows (worst first)

Helpers: **H1** = N1 + N2 (Sonnet), **H2** = N3 + N4 (Opus), **H3** = N6 + N5 (Sonnet); **W** = the worker's repeat.
Rows met by one helper only once (and hurting less than 3) are in the list under the table.

| # | who | job | what she did → what happened | what should happen | how often | smallest repeat case | kind | hurts | lane | proposed fix (one line) | where |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | H1 H2 H3 W | N2 N4 N6 | A picture rendering: Esc over the picture, the ✕ next to "Rendering… n%" and the File menu do nothing; the app takes no clicks until the render ends (H1 waited 29 min, H3 closed the app at 12 % of ~70 min, H2 gave up) | Esc / ✕ stop it, as in Blender | H1 5 of 5, H2 Esc 3/3 ✕ 3/3, H3 2 of 2; W: driver Esc 1/1, driver ✕ 1/1, **real** X Esc (xdotool) 1/1, real click on ✕ 1/1 – all failed. Control: plain Blender 5.2.3, same machine: real Esc and real ✕ cancel; Blender's own `render.render` started inside the app: ✕ cancels | Open a project with a camera, 5 Scene & Render > Quality Final > Render image, wait 10 s, press Esc / click ✕ | wrong | 3 | Render | The app's render must leave Blender's cancel working: no Fresing modal handler on the render window ahead of Blender's (wait with a timer / the render handlers), and a test that cancels | `blender/ops_main.py` `RenderStill.execute` ~1069–1083 + `modal` (code read + experiment: during the app's render the render window holds `FRESING_OT_render` **before** `RENDER_OT_render`; with only Blender's the ✕ works); also `ops_render_view.py`, Make > Picture |
| 2 | H1 H2 H3 | N2 N4 N6 | A picture starts at once at the panel's quality (Final for a first picture; Make > Picture asks nothing) and shows only "n %" – no minutes, no warning that it is long | Say the expected time first or while it runs; offer Draft for a first look | 3 of 3 helpers | Make > Picture, or Render image at Final | friction / missing feature | 2 | Render | A still's status line shows time left from the first samples; Make > Picture names its quality | `blender/ops_main.py`, `render.py`, `ops_make.py` |
| 3 | H1 W (pilot 3) | N2 | A Final 1920 × 1080 picture finished: the picture window had no "Saved … Open / Show in folder / Close" line – only a File menu; Esc closed it; she never learned where it was saved (H1 found the file only because the app had already written it; an Alt+S slip opened a save dialog) | The saved line and Close always show | H1 1 of 1; pilot 1 of 1; W: at **Draft** (960 × 540) the window is small and shows "Saved … Open · Show in folder · Close"; at 1920 × 1080 the window covers the screen and its top line is not seen | Render image at Final 1920 × 1080 on a 1920 × 1080 screen, let it finish | wrong (suspected: the test screen) | 2 | Render | **Your PC first:** a Final 1920 × 1080 picture on a 1920 × 1080 screen – is the top line with Saved / Close visible? If not: size the picture window to the screen | `ops_main.py` `_fit_render_view`, the render window's size (suspected) |
| 4 | H1 H2 (pilot 6) | N1 N3 | Lessons start with the model as a speck in a big grid and the step card on top of it (crane: Show me; mill: steps 2–6); she zooms with the wheel | The view frames the model; the card stands beside it | H1 1 of 1, H2 every step 2–6, pilot 1 | Learn… > Milling a slot > Show me > Next | friction | 2 | Learning | Frame the lesson's model at its start and when a step names parts; `place_card` keeps off the model | `blender/lesson.py` (`place_card`), `highlight.py`, `tour.py` set framing (0434 frames the learning sets – check after it) |
| 5 | H2 (pilot 4) | N3 | Mill Show me step 12 "Done: Build and play": the view froze on frame 1, nothing played until she pressed Build & play herself | It plays, or the card says "press Build & play" | H2 1 of 1 + pilot 1 of 1 (crane) = 2 lessons | Learn… > Milling a slot > Show me > Next to step 12, wait 20 s | wrong | 2 | Learning | Show me's Build & play step starts playback (or says to) | `blender/lesson.py`, `lessons/mill.py`, `lessons/crane.py` |
| 6 | H1 H2 H3 (pilot 9) | N1 N3 N6 | First-start set-up: 2–3 ticks → "New projects start in: All functions"; the window, the imported crane / house and the hub showed Essentials. H3: after each restart the start screen read "All functions" with only "1 Import" and "8 Lifting plan" in the side panel – "looked broken" | What the set-up says is what she gets | H1 1, H2 1, H3 4 of 4 | Fresh settings folder, set-up step 2: tick 2 boxes, finish, import a model | wrong / words | 2 | Start / workspaces | Apply the chosen workspace to the open (untouched) start project too, or say "from your next new project" | `blender/first_setup.py` ~168 (`prefs.default_workspace`), `workspaces.py` `default_name` (code read; the open start project keeps the start workspace – suspected cause) |
| 7 | H2 | N3 | Mill lesson step 13 "A picture of the cut" puts a 1920 × 1080 Final picture in the queue without a word; her 2-frame video Time test then waited behind it at "0 %" for 8 min, no time left shown | The lesson says it queued a picture (or queues a Draft); the queue shows time left / what it waits for | 1 of 1, cause confirmed (code read) | Learn… > Milling a slot > Show me to the end > Make > Animation > Time test > 7 Render queue | friction | 2 | Learning + Queue | The lesson's queued still at Draft and named in the card; the queue row shows "waiting behind 1 picture" | `blender/lessons/mill.py` `_still` (`queue_add(kind="STILL")`, step `queue.still`) |
| 8 | H2 | N3 | Time test: no answer in the Animation window; a second click added a second test; then Make > Queue said "Report: Error – The queue is already running" | "Added to the queue, waiting behind N" and progress where she clicked | 2 of 2 | Make > Animation > Time test twice > Make > Queue | friction / words | 2 | Queue | A line under Time test with its place in the queue; a second click says it is already queued; no "Error" for a running queue | `blender/ops_queue*.py`, `queue.py` (not read) |
| 9 | H1 | N1 | After Show me to step 9 she pressed "Build it yourself": it went on at step 10 "Exploded view" – she wanted to do the joints herself; 7 × Back ended at "Lesson finished" (the buttons moved under her clicks – suspected) | "Build it yourself" from Show me says "go on from step 10" and offers "start from the beginning" | 1 of 1 (Back: suspected) | Learning hub > Show me > Next to step 9 > Build it yourself | friction / words | 2 | Learning | Name the step it goes on from; a "Start again yourself" choice; Back / Next keep their place | `blender/lesson.py` `place` (code read: by design a lesson stands at the first step not done) |
| 10 | H1 | N1 | Learning hub, Motion list: "30. Joint: the boom turns" → the crane lesson opened at "2 of 12, Pick a light look", not at the boom | Opens at its own step (the button's own tooltip says "at its own step, the steps before it are done for you") | 1 of 1 (suspected) | Learning hub > Motion > item 30 | wrong (suspected) | 2 | Learning | Check `open_lesson(at=)` from the hub list | `blender/ops_learning.py` `FRESING_OT_learn_lesson` / `_open_later(at=)` (0420 holds the file) |
| 11 | H1 H2 (pilot 10) | N1 N3 | Making the Learning hub: "Open the Learning hub" did nothing while it was made (H1 2 of 2); the card said "project 2 of 59" while the status bar said "11 of 59", "about 1 min left" grew to 2, the promised "about 3 minutes" took 4–9.5 min; text ran past the card | One count, a time that only goes down, the button says "still making it" | H1 2 of 2, H2 4 ×, pilot 2 of 2 | Fresh settings folder > set-up step 5 > Make it now > Open the Learning hub | wrong / friction | 2 | Learning | One progress source for card and status bar; the button greyed with "N of 59" | `blender/learning.py` / `ops_learning.py` (0420 holds them) |
| 12 | H1 (pilot 12) | N2 | Unsaved project: the picture went to `~/Pictures/Fresing Render` without a word; the set-up had said "Next to the project (Renders)" | Say where it went (saved project: H3 and W saw "Saved …/Renders/…" – that works) | 1 of 1 + pilot 1 of 1 | New project, import, Render this view, never save | words | 2 | Render | "Saved to Pictures\Fresing Render (the project is not saved yet)" | `render.py` `default_output_dir` / `locations.py` (code read in 0436) |

**Seen once (one helper, 1 of 1, hurts ≤ 2 – kept for the next wave to re-check):** H3: reopening a project saved
during a render showed an empty checker picture window over everything (Esc closed it) · H3: "Weather & time" hidden
behind "2 hidden, in use – Show" in the house project, folded · H3: Sunrise preset reads "06:21 … wet" and the Morning
09:00 eye replaced it – which is "morning light"? · H3: the imported house selected (orange) and too close, no camera
until 3/4 hero · H3: My usage shows "Nothing yet" for most-used and "–" for Render & export after renders · H3: What's
new says only "Fixes and improvements: see the release notes …" · H2: **Weather lesson step 3 says "Click the picture
Grey sea" while the glow sits on Clear day** (`once_weather_pointer.png`; cause by code read: the step in
`lessons/weather.py` has no `point=`, so the function's first button glows – a one-line fix, goes with F2) · H2: clicking
a preset's picture did nothing, only its word (1 of 1) · H2: the queue's "−" has no tooltip · H2: tooltips stayed on
screen after the mouse left (2 ×) · H2: red "1 part matches no rule … Unsorted" and "'Mill a slot' was not checked for
clashes" in a sample lesson – "did I break it?" · H1: the crane small in its finished picture (3/4 hero, white) · H1:
words "TEST.CRANE", "38 in the cache", "Stacked joints", "Lead motions", "(0/131)".

Pictures (`tasks/0439/`): `r1_render_cannot_stop.jpg` (H2's sunset render over the whole screen),
`r1_status_bar_app.png` (W: the app's "Rendering… 2 % ✕" that does not cancel), `r3_finished_render_no_header.jpg`
(H1's finished Final picture), `r4_crane_lesson_view_tiny.jpg`, `r4_mill_lesson_view_tiny.jpg`,
`r6_setup_tick_text.png` (the set-up's "New projects start in: All functions"), `r11_hub_count.jpg` ("2 of 59" on the
card), `once_weather_pointer.png`.

### Pilot's 12 rows re-checked (same tag, so the code is unchanged – "met again" is what the helpers saw)

| pilot row | what | B1 | |
|---|---|---|---|
| 1 | Crane Build it yourself accepts a joint pointing up and any Move joint step | not reached (H1 never got to the joint steps – row 9) | **still stands** (code unchanged) |
| 2 | Show in folder / Open → traceback without `xdg-open` | not met (the driver's stand-in) – H3 and W used Open / Show in folder fine | still stands on a PC without a file manager only (low) |
| 3 | Finished picture: no Close / Save line | met again (H1) | **partly** – at Draft size the line shows (W); at 1920 × 1080 the window is too tall for the test screen → your PC (row 3) |
| 4 | Show me "Build and play" does not play | met again in the **mill** lesson (H2) | **still stands** (row 5) |
| 5 | Show me Explode not seen | not reached | not re-checked |
| 6 | Lesson view does not frame the model; card on top | met again (H1 crane, H2 mill) | **still stands** (row 4) |
| 7 | Picture window shows a checker for "White, endless" | met again (H1's finished picture, `r3_…`) | **still stands** |
| 8 | Side panel jumps after a glowing button | H1: Back / Next moved under her clicks (suspected) | partly |
| 9 | Two ticks → All functions, panel says Essentials | met again by all three (H3 4 of 4) | **still stands** (row 6) |
| 10 | Open the Learning hub while it is made: nothing | met again (H1 2 of 2) + count / time faults (H2) | **still stands** (row 11) |
| 11 | Words | met again (H1, H2, H3 – list above) | still stands |
| 12 | Picture went to Pictures without a word (unsaved project) | met again (H1) | **still stands** (row 12) |

### 3. What worked well

- **H1 (N1, N2):** set-up steps 1–6 with a tooltip on each tick; Show me doing the boom's rotate joint, the trolley's
  slide joint, a camera and Build & play – "the boom went up, she saw it move"; the Next tooltip ("in Show me the app does
  the step first"); Import STEP… with a typed path, the import in seconds.
- **H2 (N3, N4):** the Learn window ("Milling a slot (13 steps)", "Weather and time of day (4 steps)", View / Show me /
  Build it yourself) – "exactly what Lotte wanted"; the step cards "Done: The bit (4 of 13)" and the green glow; the
  Time test's plain answer and the Quality list's "Fast preview (EEVEE)"; the weather preset pictures (Sunset, Storm,
  Thunder …) – "the sunset render looked great after 30 s"; the queue's "Start later" and "Keeps going if you close the
  app".
- **H3 (N6, N5):** File > Import House Planner scene… (8 s, "52 surfaces, 4 moments to bake"); light, camera and the
  Houses workspace kept over 5 restarts; Recent files and "Work that was never saved"; 3/4 hero + Render this view; a
  Draft picture in 65 s with "Saved to … Open / Show in folder"; picking "Houses" or "Quick render" in the workspace list
  cut the side panel down to what she used; the set-up's plain PC verdict ("Big models will be slow on this PC").

### 4. Missing features (their words; the owner's picks above)

"I want to see how long the picture takes, and a Stop button that works" (H1, H2, H3) · "A quick preview picture, and a
message telling me where the picture is saved, with a Show in folder button" (H1 – the saved line exists, row 3) · "A
plain 'make it move' path without the words joint and slide" (H1) · "Just give me a quick 10-second clip to send by
mail" (H2) · "Make the sunset and the storm picture in one go, and tell me how long first" (H2) · "A button that says
'Take a picture of the house in the morning'" (H3) · "A tidy-up that doesn't wait for 10 starts" (H3) · "Show windows,
doors and a roof on the house" (H3 – the made-up sample house has none; a House Planner question, not the app's).

### 5. Did they finish?

| job | helper | result | why | file / verdict |
|---|---|---|---|---|
| N1 learn to make a machine move | H1 Sonnet | **partly** | saw the boom move in Show me; Build it yourself went on at step 10 and she got lost (row 9) | – · "I could not do it myself" |
| N2 flyer picture + find the file | H1 Sonnet | **yes, late** | Final render 29 min with no way to stop (row 1); not told where it went (rows 3, 12) | `~/Pictures/Fresing Render/Crane_A_View_2026-11-30_070655.png`, 1920 × 1080, 393 KB · "would have asked a colleague after 10 min" |
| N3 learn milling + clip for the boss | H2 Opus | **partly** | all 13 Show me steps; no clip – Small + Fast preview estimated 46–60 min here (CPU), stopped at frame 2 | – · "The lesson was nice, but I can't send my boss anything" |
| N4 sunset + storm picture | H2 Opus | **no** | Make > Picture started Final at once and could not be stopped (row 1) | – · "It locked me out – I'd ask a colleague" |
| N6 house picture, morning light | H3 Sonnet | **partly** | Final could not be stopped, app closed; then a Draft picture | `~/Documents/Renders/Made-up_sample_house_3_4_hero_high_960x540_draft.png`, 1.47 MB · "needs the full-quality picture" |
| N5 tidy the app, what's new | H3 Sonnet | **yes (thin)** | workspace list → Houses; My usage, learning list, What's new looked at; no declutter offer (needs 10 starts); job took 2 min | – |

### 6. Coverage reached

Planned functions (`tasks/0436/coverage.py` `JOBS`, v0.2.295) against what the helpers report they used: **N1** 12 of
23 (welcome, first set-up, hub, Show me, Build it yourself, left panel, Essentials, the joint / animation / Build steps
watched in Show me, `joints.stack`, `poses.explode` reached only as a step name, the Fr menu) · **N2** 4 of 16
(`import.step`, `scene.render_view`, `scene.still`, `help.project_names`) · **N3** 10 of 13 (not: `learn.build`,
`learn.question`, `learn.list`) · **N4** 5 of 9 (not: `learn.fresing_projects`, `animation.weather_change`,
`scene.lightning`, `scene.night`) · **N5** 5 of 11 (`usage.my_usage`, `learn.list`, `learn.next`, `panel.workspace`,
`help.whats_new`) · **N6** 5 of 6 (not `house.toolbox`) – **41 of 78 ≈ 53 %**; learning modes: View 0, Show me 4, Build
it yourself 1 (partly). **Not reached, into the next wave:** `motion.lead_motions`, `help.tour`, `help.quiet_window`,
`help.show_panel`, `import.drop`, `looks.light_look` / `looks.materials` / `looks.picker` (N2), `structure.tree`,
`scene.blur`, `scene.shapes`, `settings.exports`, `help.backups`, `learn.question`, `learn.fresing_projects`,
`animation.weather_change`, `scene.lightning`, `scene.night`, `usage.favourites`, `usage.declutter`,
`panel.workspace_stars`, `panel.families`, `usage.profiles`, `house.toolbox`, View mode. The render blocker (row 1) cost
most of N2, N4 and N6's reach.

### 7. Method notes

- **Numbers:** H1 43 min, 135 tool calls, ~60 shots, 211,000 tokens; H2 41 min, 186 calls, ~115 shots, 225,000; H3
  16 min, 145 calls, ~69 shots, 213,000 (6 app starts). Worker: set-up 5 min, repeats + code read ~40 min. All inside
  0436's budget (≤ 75 min, ≤ 150 shots).
- **A real key and click:** the driver's Esc goes through Blender's event simulation, which may not reach what a real
  key reaches (a render's break is checked on real window-system events). `xdotool` (`apt-get install -y xdotool`, a few
  seconds) sends real X events; it settled row 1. Proposal for the driver: `key NAME real` / `click X Y real` via
  xdotool, used when a simulated Esc or click does nothing.
- **The render rule** (stop a render showing > 3 min) and the CPU made every Final / video job here end early – N2, N3,
  N4, N6 all met it. A newcomer block should start with **Draft as the project's quality** or run on a machine with more
  cores; until then picture jobs on this machine show friction, not the result.
- **The render lock** (`mkdir /home/user/render_lock`) kept two Final renders apart for H2 and H3; H1 took it only after
  its render had started (a rule slip), so for ~25 min two renders shared the 4 cores. No finding depends on it.
- **One home folder for all helpers:** pictures and projects of H1 and H3 landed in the same `~/Pictures` / `~/Documents`.
  Give each helper its own `HOME` in `drive.py start` next time.
- **"A week later" (N5):** the app counts starts, not days – the declutter question needs 10 starts; the brief asked for
  5. Next time ask for ≥ 10 starts, or say the job is "find how to tidy it" without waiting for an offer.
- **The Final-size picture window** is taller than the 1080-pixel virtual screen (no window manager): its top line may
  be off-screen (row 3). The 2560 × 1440 block (B9) or a window manager would show it.
- Helpers' own notes: key names must be capitals (`A`, not `a`) – put it in the brief; the first click after a window
  change sometimes only focused it (driver, not a row).
- Persona slips: H1 pressed Alt+S once (a Blender key Lotte could not know); its find of the saved file came from the
  app's own auto-save, not from that.

### Sonnet or Opus (the task's question)

Same jobs as the Opus pilot (N1 + N2): the **Sonnet** helper found **12 rows** (pilot 12) in 43 min (pilot 41) with
about half the shots (~60 vs 121) and ~211,000 tokens (pilot 239,000). It met **8 of the pilot's 12 rows again** (3, 6,
7, 8 partly, 9, 10, 11, 12) and found the new worst one (row 1) – but it **missed pilot row 1** (it never reached the
joint steps), slipped on the persona rule (Alt+S) and on the render-lock rule. The second Sonnet helper (H3) finished both
jobs in 16 min, job 2 in 2 minutes – thin. The **Opus** helper (H2) gave 13 rows with counted repeats ("Esc 3 of 3, ✕ 3
of 3"), the deepest lesson rows and no rule slips. **Verdict: keep Sonnet for plain personas** (sales, IT, the tour
passes) – it finds the surface rows at the same token cost – **with two brief lines added:** "spend at least 20 minutes
and 30 shots on each job before you call it done or give up" and "before your answer, check the rules list: no keys you
did not read on the screen, the render lock before every long render". **Jobs that run a lesson in Build it yourself or
need depth (N1, N3 and every domain persona) on Opus.**

### 8. Fix tasks grouped by lane (for the lead)

| | lane | rows | files | model · effort | held by running tasks |
|---|---|---|---|---|---|
| **F1** | Render | 1 (first), 2, 12, + pilot 2's plain message | `blender/ops_main.py` (`RenderStill`), `ops_render_view.py`, `render.py` (status / time left / "saved to" words), `files.py`, `ops_make.py` (Picture) | **Opus · Medium** (event handling; the test must cancel the app's render the way a user does – a real-app test with a control: Blender's own render cancels) | none (0389 holds only the message rows of `ui.py`) |
| **F2** | Learning (lessons) | 4, 5, 7 (the lesson half), 9, the weather pointer, pilot 1, 5 | `blender/lesson.py`, `highlight.py`, `lessons/crane.py`, `lessons/mill.py`, `lessons/weather.py` | Sonnet · Medium (**Opus** if it takes pilot row 1's axis check) | 0434 frames the learning sets in `tour.py` – row 4 after it |
| **F3** | Learning (hub) | 10, 11 | `blender/learning.py`, `ops_learning.py` | Sonnet · Medium | **after 0420** (holds both) |
| **F4** | Start / workspaces | 6 (+ owner's picks 5, 6) | `blender/first_setup.py`, `workspaces.py` | Sonnet · Medium | `workspaces.py` **after 0350a** (and 0423 if its top-card call lands there) |
| **F5** | Render queue | 7 (the queue half), 8, the "−" tooltip | `blender/ops_queue*.py`, `queue.py`, the queue panel's draw | Sonnet · Medium | none |
| – | your PC | 3 (and pilot 3, 7) | – | – | a Final 1920 × 1080 picture on a 1920 × 1080 screen: is the "Saved … Close" line visible, is the background white? Then into F1 |

Rows 1–2 of F1 and row 6 of F4 are the ones a newcomer cannot get past; F1 first.

**Tested and measured:** three persona helpers on v0.2.295 (findings above). Worker repeats: row 1 with the driver
(Esc, ✕), with real X events (`xdotool` Esc, click on ✕), in plain Blender 5.2.3 `--factory-startup` (Esc and ✕
cancel), and inside the app with Blender's own `render.render` (✕ cancels) + the windows' modal operators logged during
each render; row 3 at Draft size. Code read for rows 1, 6, 7, 9, 10, 12 and the weather pointer. `coverage.py` on
v0.2.295: exit 0. **Runs:** none – every push touches only `tasks/` and `TASKS.md`, with `[skip ci]`.

**Subagents:** three persona helpers (general-purpose; H1 Sonnet · Medium, H2 Opus · Medium, H3 Sonnet · Medium), each
with only the persona brief (0436's template, the jobs, its own settings and drive folders); none read code or wrote to
the repository. Re-done after them: row 1 repeated and narrowed by the worker; the weather pointer's cause by code read.

**Open points:** the driver's `real` keys (xdotool) and a `HOME` per helper – with 0436's "move the driver to `tools/`"
task; the brief lines for Sonnet helpers and N5's ≥ 10 starts – into `brief_template.md` with that task. Branch
`task/0439-ai-user-tests-b1` holds the same commits as `main` and can be deleted.
