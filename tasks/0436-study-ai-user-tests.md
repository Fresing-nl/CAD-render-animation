# 0436 – Study: AI user tests (persona sessions) – how to run them

**Who:** worker · **Status:** done – findings (30 Nov) · **Branch:** `task/0436-study-ai-user-tests`
**Started by:** lead, 30 Nov 2026 (owner 20 + 29 Nov) · **Model:** Opus · effort High
**Area:** none on `main` – findings, one pilot run on the newest `v0.2.*` tag (say which), scripts only in `tasks/0436/`.

## Do

The owner's plan (20 Nov, confirmed 29 Nov "after hunt 10"): AI sessions that use the app through its UI like
real users with different use cases – every function reached by 2–3 or more jobs, the whole test tour and the three
learning modes – and report bugs, UI friction, missing features and what worked. Hunts 9 and 10 (0380, 0411) are the
closest thing so far: read their "Helpers" and "Not tried" sections first.

1. **How a session acts like a user** on the web machine: what 0380 / 0411 did (module scripts vs the real app with a
   window, screenshots); what works without a graphics card; pressing the real buttons vs calling operators; reading
   what the user sees (panel text, small cropped pictures). What a session cannot do (GPU looks, Windows, the owner's
   2560 px screen) → a list for the owner's PC.
2. **Personas:** at least a sales person, a CAD engineer new to rendering, a skilled animator and a newcomer who does
   not know Blender – each with 3–5 realistic jobs in plain words from the owner's aims (CLAUDE.md section 1).
3. **Coverage:** every entry of `core/functions.py` mapped to jobs so each is reached by 2–3+ jobs; the whole test
   tour; View / Show me / Build it yourself.
4. **Rules that keep findings real:** the persona sees only what a user sees (no code while doing the job; code read
   afterwards only to find a cause, marked "(code read)"); repeat cases; what counts as "worked well".
5. **Report format:** hunt 10's row table + "what worked" + "missing feature"; how the lead turns it into fix tasks.
6. **Size and cost:** sessions per wave, time and usage per session, how many at once (all `[skip ci]`), how often
   (per wave, per release).
7. **Pilot:** one persona, two jobs, run as the method says; its rows and what the method needs changed.

Deliver a **"How to run"** section ready to become `docs/dev/ai-user-tests.md`, and the first wave proposed as rows
(persona × jobs, model · effort each).

## Done when

- [x] Every question answered with numbers where it says so; report filled in; TASKS.md row "done – findings"
- [x] Pushes touch only `tasks/` and `TASKS.md`, each with `[skip ci]` (no GitHub run); no version, no claim

**Running beside it (30 Nov 01:xx – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`,
`web/fr_tools.js`) – holds the version claim · **0381a** hide_viewport (`handlers.py`, `joints.py`, `logic.py`,
`states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting.py`, `lifting_path.py`, `lifting_zones.py`,
`welds.py`, `weld_cad.py`, `pccheck/stress.py`) · **0399** follow-ups (`setup_crane.py`, `ops_motion.py`, `__init__.py`
line, the test-mill STEPs) · **0359** assets P6 (`assets.py`, `assets_looks.py`, `ops_assets.py`, `ui_assets.py`,
`form_window.py`, `ui.py`, `ui_topbar.py`, `core/assets_use.py`) · **0358** assets P4 (`installer/`,
`tools/build_release.py`, `tools/release_tools.py`, workflows, new `assets_install` files, `ui_settings.py` Assets tab) ·
**0408** cable-lay sea side (`paths_sea.py`, `core/catenary.py`, `core/paths.py`, `paths.py`) → **0409** drum side ·
**0410** picker names (`ui_material_picker.py`, `core/material_labels.py`) · **0412** Lifting L7 (`lifting_plan*.py`,
`ops_lifting*.py`, `ui_lifting.py`, `core/dxf.py`, `core/pdf.py`, `core/lifting_drawing.py`, `core/lifting_sheet.py`) ·
**0350a** old-project cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`,
`waycover.py`, `ops_waycover.py`; `handlers.py`, `joints.py`, `machining.py` after 0381a) · **0413** house v1.0.2
(`core/house_scene.py`, `core/house_hash.py`, `core/house_snow.py`, the example house) · **0417** Blender study (no code).
**This wave (30 Nov):** 0416a checked format list (`core/compat.py`, `blender/compat.py`, new `core/compat_fields.py`,
`tools/compat_fields.py`) · 0419 save over a colleague (`project_name.py`, `project_lock.py`) · 0420 Learn copy
(`learning.py`, `ops_learning.py`, `core/assets_small.py`) · 0421 Client view lock 3 (`lock.py`, `context_menu.py`;
`measure.py` after 0381a) · 0422 animation edits 2 (`animation.py`, `ui_motion.py`, `ops_motion.py`; after 0399) ·
0423 left panel (`ui_left.py`, `lead_motions.py`, `house_import.py`; `workspaces.py` after 0350a) · 0424 lifting
clearance (`lifting_zones.py`, `core/lifting_zones.py`, `core/lifting_path.py`, `lifting.py`; after 0381a + 0412) ·
0425 built-in models clean (`lifting_model/`, `data/lifting/`, `tools/make_lifting_cranes.py`, `tools/make_test_loads.py`,
`clash.py`, `ui_clash.py`) · 0426 small points (`ops_export_mesh.py`, `kinds.py`, `ui_flex.py`, `cable_looks.py`,
`welcome.py`, `ops_demo.py`) · 0427 coolant change (`liquid.py`, `ops_liquid.py`, `longjob.py`) · 0428 model-update
names (`reimport.py`) · 0429 workspaces small (`quiet.py`, `ops_workspace.py`, `core/functions.py` workspace lists) ·
0430 3D page clicks (`web3d.py`, `web/fr_page.js`, `ui_web3d.py`; after 0382) · 0431 children walks (`linkages.py`,
`section.py`, `fade.py`, `sequence.py`, `remove.py`, `joint_show.py`, `house_bake.py`, `doublearm.py`, `coolant.py`,
new `tree_maps.py`) · 0432 grille (`finishes.py`, `core/finishes.py`) · 0433 spindle run-up (`core/gcode.py`,
`ui_gcode.py`; `gcode.py` after 0350a) · 0434 learning-set framing (`tour.py` sets; after 0413) · 0435 PC check orbit
(`pccheck/stress.py`, new `pccheck/orbit_child.py`; after 0381a) · 0436 AI user tests study (no code). **On Monday
30 Nov 0340** (import + looks: `importer/`, `build.py`, `core/part_types.py`, `core/cad_materials.py`, `ops_import.py`,
new `import_settings.py` / `core/import_options.py`; `reimport.py` additively, after 0428) starts.
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2). **When 0416a has merged:** a new saved field needs its line in
`tests/data/compat/fields.json` (`python3 tools/compat_fields.py --record`, then mark it) – before your claim.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Opus, effort High), 30 Nov 2026. Pilot on the tag **`v0.2.295`** (1b43e40),
on the 4-core web machine (15 GB, no graphics card; the real app under xvfb, drawing through llvmpipe).

**What changed:** nothing in the app. New in `tasks/0436/`: `fr_drive.py` + `drive.py` (the driver: a session uses the
real app with the mouse, keys and screenshots only), `brief_template.md` (a helper's whole prompt), `coverage.py` +
`coverage.md` (personas, the 40 jobs and which jobs reach each function), this report, the TASKS.md row.

### In short (for the owner)

- **It works.** A helper that sees only the screen used the real app like a user: the welcome, the first-start
  set-up, the Learning hub, Show me, Build it yourself, an import and a picture – **2 jobs in 41 minutes, 121
  screenshots**. It found **12 real points** (1 that stops a newcomer) and listed what worked.
- **The worst pilot finding:** in the crane lesson's *Build it yourself*, a newcomer can make the trolley's joint
  point **up** instead of along the boom and give the animation step to the wrong joint – the lesson still says
  "done", and Build & play lifts the trolley off the boom (row 1; the cause confirmed in the lesson's code).
- **The plan:** 8 personas (newcomer, sales, CAD engineer, animator, CNC engineer, offshore engineer, lifting
  planner, team lead / IT) with 40 jobs in their own words. Every one of the app's **235 functions is reached by at
  least 2 jobs**, all **59 learning / test-tour sets** are used, View / Show me / Build it yourself 5 times each, and the
  whole test tour in 4 passes.
- **Cost (estimate from the pilot):** one helper with 2 jobs ≈ 45 min and ≈ 250,000 tokens; a block of 3 helpers + the
  worker ≈ 2 hours and ≈ 1 million tokens – about one bug hunt (0380, 0411). A full wave is **9 blocks**; run 2–3 a day,
  every ~15–20 releases.
- **Only your PC can check:** graphics-card looks and speed, Windows itself (Explorer, title bars, installer, file
  dialogs, DPI), the real mouse feel, sound, printing – list in section 1.

### 1. How a session acts like a user

**What 0380 / 0411 did:** three helpers, each with its own fresh settings folder of the real app under xvfb, plus Blender
as a Python module for logic checks. Their scripts stayed in the session's scratch folder; each wrote its own event
script (clicks at computed spots, keys, `import` screenshots) – which means the helper knew where the buttons were from
the code. Findings were real, but the helpers read code while they worked.

**What this study adds: a puppet driver** (`tasks/0436/fr_drive.py`, ~150 lines, no app code touched). The app runs with
`--enable-event-simulate` and a timer that reads one command file: mouse moves, clicks, drags (left / middle = turn the
view), wheel, keys with Ctrl / Shift / Alt, typing, waits and screenshots (whole or cropped). The helper picks the
pixel to click **from the screenshot**, like a person. It never calls an operator and never reads the scene. "Open" / "Show in folder" write the path to `opened.txt`. Measured:

| What | Result (web machine) |
|---|---|
| App start until the driver answers | ~20 s; a `do` with a click + shot 2–4 s |
| Fresh settings folder (`tools/web_install_app.py --user`) | 34 s |
| Clicks in the main window and in other windows (Set-up window, function windows) | work (the newest window under the point gets it) |
| Tooltips | work once a hover is **two** small moves (the pilot's one-move hover showed none in the side panel – fixed after the pilot, checked on "Import STEP…" and "Make") |
| Turning the view (middle drag) | works (added after the pilot) |
| "Open" / "Show in folder" | Linux has no file manager here: a stand-in `xdg-open` writes the path to `opened.txt` (added after the pilot – it gave a traceback before, row 2) |
| Reading what the user sees | screenshots read by the helper: 50 % overviews to find things, 1:1 crops ≤ 600 px to read text (≈ 2 shots per action) |
| Simulated events switch off parts of the app | the welcome + What's new + first-start set-up, usage counting (favourites / declutter), automatic backups, the graphics-card notice: the driver turns them back on with `FRESING_WELCOME_TEST`, `FRESING_USAGE_TEST`, `FRESING_BACKUP_TEST`, `FRESING_GPU_TEST` (seen working: the pilot met the set-up; the next start offered "Work that was never saved") |

**Pressing real buttons vs calling operators:** personas press real buttons only (the driver can do nothing else).
Operators (Blender as a module) stay with the worker, to repeat a row's cause fast after the helpers are done.

**What a session cannot do → the owner's PC list** (also in every wave report's "not tried"):
1. Anything on the graphics card: GPU renders and their time, EEVEE / viewport looks at full quality, the RTX denoiser,
   the graphics-card choice, live-preview speed (llvmpipe here: 15–22 s for a first picture of the stress model).
2. Windows itself: windows with title bars and their X (xvfb has no window manager – the pilot's render window had no
   close button, row 3), Explorer for Open / Show in folder, drag and drop from Explorer, Windows paths and accents,
   the installer, Start menu, Installed apps, Update now's restart, DPI scaling.
3. The owner's 2560 px screen **at its scale** (a session can use a 2560 × 1440 virtual screen for layout, not Windows'
   125 % / 150 % scaling) and a real mouse's feel (drag speed, double-click timing, wheel steps), keyboard layouts.
4. Sound (music under a video: only "the file has an audio track"), smooth playback, printing the plan sheet.
5. Real models: the owner's STEP files and big real assemblies (the stress model is the stand-in).
6. Use over days ("a week later": the app can be restarted, the calendar cannot be moved).

### 2. Personas

| key | persona | who | jobs |
|---|---|---|---|
| N | Lotte, newcomer | marketing office; never used Blender or 3D; plain words; takes the app's offers | N1–N6 |
| S | Mark, sales | shows machines to customers on a laptop; pictures, 3D page, video fast; not technical | S1–S6 |
| E | Pieter, CAD engineer new to rendering | Inventor; knows assemblies, constraints, units; wants it to move right and look right | E1–E6 |
| A | Sanne, skilled animator | knows Blender and 3ds Max; keys, curves, cameras; opens Full access when the app is in her way | A1–A7 |
| C | Joost, CNC application engineer | Fusion CAM, G-code, tools, coolant; a true milling video for a customer | C1–C5 |
| O | Ingrid, offshore project engineer | cable-lay and wind parks; sheaves, drums, payout, sea states; a method-statement video | O1–O4 |
| L | Ahmed, lifting planner | crane lifts at the yard; load charts; a plan sheet he can sign; a toolbox-talk video | L1–L3 |
| I | Ria, team lead / IT | installs for a team of 8; company folders, updates, PC check; colleagues' projects on the share | I1–I3 |

The jobs in each persona's own words, with their start (fresh, a Learn-window project, an own STEP): `JOBS` in
`tasks/0436/coverage.py` (40 jobs; the four the task asked for have 6–7 each).

### 3. Coverage

`~/venv/bin/python tasks/0436/coverage.py <repo at the tag>` (exit 1 on a gap) – on v0.2.295:

| What | Result |
|---|---|
| Functions in `core/functions.py` | 235 – **every one reached by ≥ 2 jobs** (200 by 2, 29 by 3, 6 by 4–6) |
| Test-tour / Learning sets | 59 – **all used by a job**; plus the whole tour (131 stops) in 4 passes of 32–34 stops (T1–T4, list in `coverage.md`) |
| Learning modes | View 5 jobs, Show me 5, Build it yourself 5 (crane, mill, weather lessons) |

The helpers never see the coverage list (it would steer them). Each helper reports what it really **used**; the worker
compares that with the plan and carries what the wave did not reach into the next one. A new function enters by its
`core/functions.py` entry: the check then fails until a job names it.

### 4. Rules that keep findings real

In "How to run" below. Two came from the pilot: (a) a "1 of 1" row stays when it is a crash, lost work **or hurts 3**,
and the worker repeats it or confirms the cause by code read (row 1 was confirmed that way); (b) the driver's own misses
(a lost first click, a hover without tooltip) are method notes, never rows – the pilot's row 13 (no tooltips in the side
panel) turned out to be the driver and was withdrawn.

### 5. Report format

As hunt 10, plus "What worked", "Missing features", "Did they finish?", "Coverage reached" and "Method notes" – in "How
to run". The helper fills the row columns up to "hurts"; the worker adds lane, fix and file after the code read.

### 6. Size and cost

| | Pilot (measured) | Per block of 3 helpers + worker (estimate) | Full wave (estimate) |
|---|---|---|---|
| Jobs | 2 | 5–6 | 40 jobs + 4 tour passes |
| Wall time | helper 42 min (job 1 16 min; job 2 25 min, of which 19 min a Final render on the CPU) | ~2 h (helpers in parallel ~1 h, worker's repeats + code read + report ~1 h) | 9 blocks: 3–4 days at 2–3 blocks a day |
| Screenshots | 121 (86 + 35) | ~350 | ~3,000 |
| Helper's tool calls | 240 | ~720 | – |
| Tokens | helper 239,000 (measured by the harness) | ~1 million (3 helpers + worker) – about one bug hunt | ~9 million |

- **How many at once:** each block is its own web session (its own 4-core machine), so blocks do not share a processor;
  the limits are the owner's usage and the lead's reading (~3 reports a day). Inside a block: 3 helpers at most, and
  never two Final renders at once (the brief's 3-minute render rule).
- **All `[skip ci]`:** findings only, pushes touch `tasks/` and `TASKS.md` only – no GitHub run, no claim.
- **How often:** a full wave every ~15–20 releases (as hunts 9 / 10) or before a release the owner shows to others; a
  small wave (2 blocks: the personas whose functions changed since the last wave + the newcomer) after a lane finishes
  a big feature. Not per release.
- **Model per helper:** the pilot ran on Opus. Plain personas (newcomer, sales, IT) and the tour passes may run on
  **Sonnet · Medium** – the first block runs one Sonnet newcomer next to an Opus one to see whether it finds as much;
  domain personas (engineer, animator, CNC, offshore, lifting) on **Opus · Medium**. The block's worker: **Opus · High**.

### 7. Pilot – Lotte (newcomer), jobs N1 and N2, on v0.2.295

One helper (Opus, its own fresh settings folder, the brief now in `brief_template.md`), no access to code; the worker
read code afterwards for rows 1 and 2 only. **N1** (learn to make a machine move): **partly** – she saw the boom go up in
Show me (after pressing Build & play herself) and did every Build-it-yourself step, but her result moved the wrong part.
**N2** (a flyer picture of `Crane A.step`): **yes** – `~/Pictures/Fresing Render/Crane_A_3_4_hero_high_1920x1080.png`,
1920 × 1080, white background; "it would go on a flyer, perhaps with a little more room round the boom".

| # | job | what Lotte did → what happened | what should happen | how often | kind | hurts | lane | where |
|---|---|---|---|---|---|---|---|---|
| 1 | N1 | Build it yourself, "The trolley runs along the boom": she clicked the boom's **top face** ("click along the boom") → a slide joint pointing **up**; the lesson said done. "A step: the boom goes up": + > Move joint went to done at once with the trolley's joint and no 35°. Build & play lifted the trolley off the boom; the boom never moved | Say which face to click; accept only an axis along the boom and a Move joint step on the boom (35°) | 1 of 1, cause confirmed (code read) | wrong | 3 | Learning (lessons) | `blender/lessons/crane.py`: `joints.stack` done = any SLIDE joint on TROLLEY.ASM; `_has_joint_step` = any JOINT step on any joint |
| 2 | N2 | Show in folder / Open under the saved picture → a raw Python traceback (`xdg-open` not found); the error box covered Open | A plain line with the path when opening fails | 2 of 2 + 1 | wrong (mostly the test machine: Windows has Explorer) | 1 | Render output | `blender/files.py` `open_path` / `show_in_folder`: no try (code read); driver now has a stand-in |
| 3 | N2 | After Render image the picture filled the screen with no Close / Save; she found Esc by guessing; where it was saved showed only after closing | "Saved to …" on the picture, a visible Close | 1 of 1 | friction (partly no window manager here) | 2 | Render | owner's PC: does the window have its X? |
| 4 | N1 | Show me, step 9 "Build and play … plays them": the time line stayed at frame 1 until she pressed Build & play | It plays, or the text says "press Build & play" | 1 of 1 (suspected) | wrong | 2 | Learning | – |
| 5 | N1 | Show me, step 10 Explode: the animation kept looping, nothing came apart (in Build it yourself it did) | The explode is seen | 1 of 1 (suspected) | wrong | 1 | Learning | – |
| 6 | N1 | Build it yourself, step 3: the crane ~40 px in an empty grid; the lesson card over the boom pin she had to click; ~6 tries to hover "BOOM.PIN: Shaft" | The view frames the crane; the card stays off the part | 1 of 1 | friction | 2 | Learning | – |
| 7 | N2 | The render window showed a grey checker (see-through) with "White, endless" picked; the saved PNG is white | Show what is saved | 1 of 1 | wrong | 1 | Render | – |
| 8 | N1 | After clicking a glowing button the side panel jumped (to the top or to Motion); she scrolled to find the next glow | The panel stays put or scrolls to the next glow | 4 of 4 | friction | 2 | Learning (highlight) | – |
| 9 | N1 | First-start set-up: two ticks (Sales, Making machines move) → All functions for a beginner; the panel said Essentials until the hub opened | Owner decides: two ticks ≠ everything for a newcomer | 1 of 1 | friction | 1 | Start / workspaces | – |
| 10 | N1 | "Open the Learning hub" while it was still being made: no window, a short status-bar line | "Still making it, about N min" where she clicked | 2 of 2 | friction | 1 | Learning | – |
| 11 | N1 | Words she could not follow: "Cycles", "second Blender", "lead motion … took the built animation off (its keys would put the joints back…)", "TROLLEY.ASM slide", "Untitled.blend", the tour's "press Go, look, then OK or Problem", tooltip "You do making machines move" | Plain words | many | words | 1 | several | – |
| 12 | N2 | The set-up said renders go "Next to the project (Renders)"; unsaved, they went to `~/Pictures/Fresing Render` without a word | Say so when the project is not saved | 1 of 1 | words | 1 | Render / locations | – |

**What worked well (Lotte):** the 6-step welcome (tabs, Back / Next, Skip, a plain PC verdict, "Make it now" for the hub
in the background with a progress bar and "ready – Open it now"); the Learn window's two-line explanation of View /
Show me / Build it yourself and its "unsaved changes are lost" warning; the glowing buttons with the card "Do it where
it glows – or Do it for me"; hovering a part names it ("BOOM.PIN: Shaft Ø100 mm – axis through its centre") and draws
the axis; job 2 with no help: What's next > 1 Import > Import STEP… > the path typed > White, endless > 3/4 hero, high >
the one blue Render image; a file name that says what it is.

**Missing features (her words):** "Tell me which face to click – show me the arrow I should get, and warn me when it
points the wrong way." · "When the picture is done, give me a Save as… / Copy button on it, like in PowerPoint." · "How
long will the picture take? Show minutes, not just %."

**What the method needed changed (done, except the last two):** a hover of two moves (tooltips), middle-drag to turn the
view, a `do` that waits as long as its waits (one `wait 300` timed out), a stand-in for Explorer (`opened.txt`), the
render rule (a Final 1920 × 1080 took 19 min on the CPU), "Used" in the helper's answer (for coverage); open: a window
manager for title bars (none installed; `openbox` from apt is untried), and the pilot shows nothing about a Sonnet
helper (block 1 compares).

**Pilot's fix tasks (for the lead, findings of a one-helper pilot):** rows 1, 4, 5, 6, 8, 10 → one Learning-lane task
(`blender/lessons/crane.py`, `lesson.py`, `highlight.py`, `ops_learning.py`; 0420 holds `learning.py`, `ops_learning.py`
now – after it), **Sonnet · Medium** (Opus if row 1's axis check needs the joint's direction); rows 3, 7, 12 + row 2's
plain message → a small Render-output task (`files.py`, the render window), Sonnet · Low, rows 3 / 7 checked on the
owner's PC first; row 9 → owner's pick; row 11 → each file's next task.

### How to run (ready to become `docs/dev/ai-user-tests.md`)

**What it is.** An AI user test is a helper (a subagent) that plays one persona and does that persona's jobs in the
**real app**, seeing only the screen and acting only with the mouse and keys. Its findings are what a user meets:
bugs, friction, words, missing features – and what worked. A **wave** is a set of such sessions on one release tag.

**Who runs it.** One worker session per **block** (3 persona helpers + the worker, Opus · High for the worker,
model per helper in the wave table). The worker sets up, briefs, watches the budget, reproduces the worst rows, reads
code only afterwards to find causes, and writes the report. Findings only: the pushes touch only `tasks/` and
`TASKS.md`, each with `[skip ci]`; no version, no claim.

**Set-up (worker, ~1 min per helper).**
1. Work on the newest `v0.2.*` tag, not `main`: `git worktree add ~/fr_tag v0.2.NNN` (say which in the report).
2. One fresh settings folder per helper: `~/venv/bin/python tools/web_install_app.py --user ~/p_<persona>` (34 s;
   from the tag's worktree, so it installs that version).
3. Copy the driver out of the repository so the helper never needs to look inside it:
   `cp tasks/0436/drive.py tasks/0436/fr_drive.py ~/persona_tools/` (until it moves to `tools/`, see open points).
4. The persona's own files (the STEP "a colleague emailed", a house package) go to `~/persona_files/` under plain
   names (`Crane A.step`); never the owner's files, never the private vessel.
5. The helper starts its own app: `python3 ~/persona_tools/drive.py start --user ~/p_<persona> --drive ~/d_<persona>`
   (virtual screen 1920 × 1080; one 2560 × 1440 block per wave with `--size 2560x1440` for the owner's screen). The
   driver sets `FRESING_WELCOME_TEST`, `FRESING_USAGE_TEST`, `FRESING_BACKUP_TEST`, `FRESING_GPU_TEST`: without them
   simulated events switch off the welcome, What's new, the first-start set-up, usage counting (favourites, declutter),
   automatic backups and the graphics-card notice – things a real user does see.

**The driver** (`fr_drive.py` inside the app, `drive.py` for the helper): `click X Y [right|double]`, `move X Y`
(+ `wait 1.5` = a tooltip), `drag` (`middle` turns the view), `wheel`, `key NAME [ctrl shift alt]`, `type "text"`, `wait S`, `shot NAME
[X Y W H]`. Screen pixels, top-left 0 0; the click goes to the newest window under the point (function windows, the
Set-up window). It never calls an operator and never reads the scene.

**The helper's brief** (`brief_template.md` – change only the persona card, the jobs, the folders and the screen
size): the persona card (who, what they know, what they don't, how patient), 2 jobs in the
persona's own words, the driver's verbs, the rules below, the budget, the answer format. **Never** in a brief: function
ids, panel names, tour stop or lesson ids, the coverage list, code paths, "how the app does it" – each of these steers
the helper to the answer and hides the friction a user meets.

**Rules that keep findings real.**
- The helper sees only the screen (shots, tooltips) and acts only through the driver. It does not read, list or grep
  the repository, the installed extension or its settings folder, and never uses Blender's Python console. Allowed,
  as a user would: `ls` of a folder the app says it saved into, opening a saved picture / video frame / page, the user
  guide when the app opens it (read the built guide's chapter), a 3D page in the machine's Chromium (Playwright).
- Only the persona's knowledge: a non-Blender persona uses no Blender shortcut it did not read on the screen; the
  animator persona may.
- **Code is read only by the worker, after all the helper's jobs are done**, to find causes – marked "(code read)".
  A helper that read code is spent for later jobs.
- **Repeat cases:** a row says how often ("2 of 2"); a step that went wrong is tried a second time the same way before
  it is a row. A "1 of 1" row is kept only for a crash or lost work, and the worker repeats it (driver or module)
  before the report. Each row has its smallest repeat case, click by click.
- **"Worked well"** = the persona finished the step on the first try, without help from outside the app, understood
  the words, and got what it wanted. Write it concretely (which button, which text). It is kept so a fix does not
  break it, and so the owner sees the balance.
- **Not findings:** times on the web machine (no graphics card, llvmpipe drawing, CPU renders), the driver's own
  misses (a click that needed the mouse moved first), the virtual screen's size. They go under "Method notes".
- Stop a job when it is done or when the persona would give up (~10 minutes stuck on one step = a row "hurts 3").

**Budget per helper.** 2 jobs, ≤ 75 minutes, ≤ 150 shots (the pilot: 42 minutes, 121 shots, ~240,000 tokens).
Shots: overview at 50 % (`convert … -resize 50%`), text from 1:1 crops ≤ 600 × 600 – a full 1920 × 1080 shot costs
about 4 times a crop. A render that shows more than ~3 minutes left is stopped and made smaller (a method note).

**The report** (in the wave's task file, like hunt 10):
1. **In short (for the owner)** – crashes, lost work, the three worst frictions, what worked, in plain words.
2. **Rows**, worst first: `# | who | job | what you did → what happened | what should happen | how often | smallest
   repeat case | kind | hurts | lane | proposed fix (one line) | where`. Helpers fill up to "hurts"; the worker adds
   lane, fix and where after reading code ("(code read)" when only read). Kinds: crash / lost work / wrong / friction /
   words / missing feature. Hurts: 3 stops the user, 2 slows a lot, 1 small.
3. **What worked well** – per persona, concrete.
4. **Missing features** – in the persona's words, with who asked and in how many jobs; the owner picks, they are not
   fix tasks by themselves.
5. **Did they finish?** – per job: yes / partly / no and why; the result's file, size and the persona's verdict.
6. **Coverage reached** – per job, the planned functions (`tasks/0436/coverage.py`) the helper really used, and what
   the wave did not reach (goes into the next wave).
7. **Method notes** – what got in the way that a user would not have; what to change in the briefs or the driver.
8. **Fix tasks grouped by lane** (F1, F2 …, two never share a file, model · effort each), naming the files that
   running tasks hold – as hunt 10.

**How the lead turns it into work.** Crash and lost-work rows → fix tasks at once (F1 …). Wrong / friction / words →
grouped per lane into the next task of that lane, or one fix task per lane when there are 3+ rows. Missing features →
the owner's pick list (a box in the report, as 0411's "Owner's picks"). "Worked well" → stays in the report; a later
wave re-checks it. Rows that come back in the next wave are re-checked like 0380 → 0411 ("holds / partly / still
stands").

**Size and cadence.** One wave = 40 jobs + 4 tour passes = 24 helpers = 8 blocks of 3. Not every release: a **full
wave every ~15–20 releases** (hunts 9 and 10 were 16–24 apart) or before a release the owner shows to others; a **small
wave** (2 blocks: the personas whose functions changed since the last wave, plus the newcomer) after a big lane is
done. All findings-only, `[skip ci]`, at most 3 blocks at once (the lead reads ~3 reports a day).

### First wave (proposed)

9 blocks, each one worker session (**Opus · High**) running 3 helpers with the brief template; jobs from
`tasks/0436/coverage.py`. Helpers' model: **S** = Sonnet · Medium, **O** = Opus · Medium.

| block | helper 1 | helper 2 | helper 3 |
|---|---|---|---|
| B1 newcomers | N1 + N2 (S – compare with the Opus pilot) | N3 + N4 (O) | N5 + N6 (S) |
| B2 sales | S1 + S2 (S) | S3 + S4 (S) | S5 + S6 (S) |
| B3 engineer | E1 + E6 (O) | E2 + E5 (O) | E3 + E4 (O) |
| B4 animator | A1 + A4 (O) | A2 + A3 (O) | A5 + A6 (O) |
| B5 machines | A7 (O) | C1 + C4 (O) | C2 + C3 (O) |
| B6 CNC + offshore | C5 (O) | O1 + O2 (O) | O3 + O4 (O) |
| B7 lifting + IT | L1 + L3 (O) | L2 (O) | I1 + I3 (S) |
| B8 test tour | T1 crane hub (S) | T2 (S) | T3 (S) |
| B9 tour + share + owner's screen | T4 (S) | I2 – two settings folders, one project (O) | S1 again at 2560 × 1440 (S) |

Order: B1 first (it checks the Sonnet question and the fixed pilot rows), then B2–B4 (the most-used functions), then
B5–B9. Each block's report is one task file `tasks/04xx-ai-user-tests-bN.md`, findings only.

**Tested and measured** (4-core web machine, no graphics card, v0.2.295): the driver (start, click, hover + tooltip,
middle drag, keys, crops) by the worker on a fresh settings folder; the pilot (one helper, 42 min, 240 tool calls,
239,000 tokens, 121 shots); `coverage.py` on v0.2.295 (exit 0: 235 / 235 functions ≥ 2 jobs, 59 / 59 sets, modes 5 / 5 / 5);
code read for pilot rows 1 and 2. **Runs:** none – every push touches only `tasks/` and `TASKS.md`, with `[skip ci]`.

**Subagents:** one – the pilot helper (Opus, general-purpose), with only the persona brief; it read no code and wrote
nothing to the repository. Re-done after it: row 13 withdrawn (driver), rows 1–2's causes by code read.

**Open points / follow-up tasks:**
- Move the driver to `tools/` (`tools/fr_drive.py`, `tools/drive.py`) and the "How to run" section to
  `docs/dev/ai-user-tests.md` with the first wave's task – a docs-only change (no test names the driver; a small test
  of `drive.py`'s command file could come with it).
- Try a window manager in the session (`apt-get install -y openbox`, then start it inside xvfb-run) so windows get
  title bars; until then rows about closing windows are checked on the owner's PC.
- B1 says whether Sonnet helpers find as much as Opus; adjust the wave table's models after it.
- Branch: the work is on `claude/relaxed-pascal-jtg2oo` (the session's branch, not `task/0436-…`); it can be deleted
  once read.
