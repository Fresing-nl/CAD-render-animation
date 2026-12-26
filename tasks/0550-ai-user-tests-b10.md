# 0550 – AI user tests, wave 4, block B10: what the night of 5–6 Dec brought, used through the app (findings only)

**Who:** worker · **Status:** done – findings (7 Dec, on v0.2.389) · **Branch:** `task/0550-ai-user-tests-b10`
**Started by:** lead, 6 Dec 2026 23:5x (owner: "go all out" – research tasks; the app moved from 0.2.340 (B7–B9) to
0.2.389 with 49 versions no AI tester has used) · **Model:** Opus · effort High (the block's worker); helpers in the table
**Area:** none in the app – findings only. Pushes touch only `tasks/0550-ai-user-tests-b10.md`, `tasks/0550/` and
`TASKS.md`, each with `[skip ci]`. No version, no claim, no `[full run]`.
**Not:** any file outside `tasks/` – no code changes, also not to the driver in `tasks/0436/`.

## Owner's picks (7 Dec 2026) – the missing features P1–P7

| # | Asked | His pick | Where it goes |
| --- | --- | --- | --- |
| P1 | A parts list for Excel | **(a)** Make > Parts list (CSV): name, file, count, group, material, mass when known (box 19:1x) | **0568** |
| P2 | Own textures and photos | **(a)** a downloaded texture folder becomes a material in one pick; no .jpg 360° photos for now (19:1x) | **0509** (Lead's addition: one maps-to-material maker for Poly Haven and + Add my own…) |
| P3 | A camera path that closes | **(a)** a tick "Closed loop", on by itself for a curve made from an orbit (14:1x) | 0551d |
| P4 | A quick film on a big model | **(a)** Quick look and From – to next to a long Time test result (14:1x) | 0559 |
| P5 | Leaving the Client view | **(a)** back to the workspace before (19:1x) | **0569** |
| P6 | Joint limits and machine travel | **(b)** "Clamped by the joint's limit …" + the CNC travel check named (14:1x) | 0558 |
| P7 | The ship moves with the sea | **(a)** next in the Sea lane (19:1x) | **0403** (after 0405) |

## Do

Run a block in the way of **0436's first wave** (read `tasks/0436-study-ai-user-tests.md` "How to run", "4. Rules that
keep findings real", "6. Size and cost", "7. Pilot"; the helper brief `tasks/0436/brief_template.md`; the driver
`tasks/0436/drive.py` + `fr_drive.py`, copied out of the repository as "How to run" step 3 says) and what waves 1–3
taught (section 7 of `tasks/0455-…-b4.md`, `0456-…-b5.md`, `0457-…-b6.md`, and the "What waves 1 and 2 taught" list in
`tasks/0485-ai-user-tests-b9.md` – the driver limits, `--home` per helper, the render lock, Draft renders, known rows).

**The version:** the newest `v0.2.*` tag when you start (0.2.389 at the time of writing; more may merge while you run –
name the one you used).

**New jobs – the features since 0.2.340** (write each job in the persona's words in `tasks/0550/jobs.md` first, the way
`coverage.py`'s `JOBS` are written; never tell a helper where a button is):

| helper | persona | jobs (what they want done, in their words) | model |
|---|---|---|---|
| 1 | Animator (A) | an exploded view of the crane made in its window, two pieces moved by hand, reopened later (0480c); steps that start together / last the whole animation (0480b); hand keys kept after a Build (0527); a camera path as a curve (0528); a CNC program on the time line with Look at the tool (0530) | Opus · Medium |
| 2 | Sales (S) | a quick look of the product in seconds (0513); a piece of the film only; a picture with labels before it is made + an e-mail clip (0514); a night queue of three outputs (0515); a client view where looks tried are not saved (0518) | Sonnet · Medium |
| 3 | Offshore / CAD engineer (E) | a ship built from modules brought from another project (0523, "Add model from project"); the sea cable in metres with a sea state in Hs / Tp and a bend-radius warning (0531); the joint arrows in their new types (0502); one Build of a cable line beside a big model (0532a's speed – the stress model) | Opus · Medium |
| 4 (after 1–3, alone) | Designer (D) | a material from Poly Haven / ambientCG and a 360° photo of his own kept for the next project (0506, 0507 – if the web machine is refused the sites, say so in one line and test the rest offline: "+ Add my own…", Keep…, the company switch); models named after their file, Open read-only, CSV for Excel (0522); the first start and text size (0519) | Sonnet · Medium |

Rules as before: only invented / openly licensed models from the repository and the Learn window's sets; never the
owner's STEPs, the private vessel's equipment or the Fresing 400; at most 3 helpers at once; never two Final renders at
once; spend at least 20 minutes and 30 shots on each job; no keys the helper did not read on the screen; known rows
(waves 1–3) are counted, not repeated; a known row still there after its fix merged is a new row.

## Done when

- [x] `tasks/0550/jobs.md` (the new jobs) and the report in this file in 0436's format (In short, rows worst first,
      worked well, missing features, did they finish, coverage, method notes, **fix tasks grouped by lane** with model ·
      effort and the files running tasks hold – check `git branch -r` and TASKS.md)
- [x] an **Owner's picks** box at the top for missing features (choices written out); pictures for the worst rows in
      `tasks/0550/` (small crops)
- [x] TASKS.md: this row "done – findings"; report pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Opus, effort High), 6–7 Dec 2026. Block B10 on the tag **`v0.2.389`** (f8693e94,
the newest `v0.2.*` when it started; 0.2.390 / 0.2.391 merged while it ran and were not used), on the 4-core web machine
(no graphics card; the real app under xvfb, drawn by llvmpipe). Four persona helpers, each with its own settings folder,
home folder, temp folder and screen: **A** Sanne (animator, Opus · Medium), **S** Mark (sales, Sonnet · Medium), **E**
Pieter (offshore / CAD engineer, Opus · Medium), **D** Femke (designer, 2560 × 1440, Sonnet · Medium, alone after the
other three). **W** = the worker (repeats, code reads).

**What changed:** nothing in the app. This report, `tasks/0550/jobs.md` (the 15 jobs in the personas' words), the
pictures in `tasks/0550/`, the TASKS.md row.

> **Owner's picks (missing features – choices, not fix tasks)**
> - **P1 A parts list for Excel** (Femke: "I looked everywhere – Make, the seven sections, right-click in Structure,
>   Settings, File"). (a) Make > **Parts list (CSV)**: name, file, count, group, material, mass when known; (b) the same
>   from a right-click on a Structure row (that sub-assembly only); (c) both; (d) not now.
> - **P2 Own textures and photos** (Femke). Today "+ Add my own…" takes a 360° photo as .hdr / .exr only, and "From
>   file" takes no texture pictures. (a) **a downloaded texture folder** (colour / roughness / normal … as Poly Haven and
>   ambientCG give them) becomes a material in one pick; (b) **.jpg 360° photos** too; (c) both; (d) wait for the online
>   sources (0509 / 0510).
> - **P3 A camera path that closes** (Sanne: Orbit 360 > Make it a curve gives an open path with a gap, `a10_orbit_curve_open.jpg`).
>   (a) a tick "Closed loop" on a flown path, on by itself for a curve made from an orbit; (b) only for the orbit;
>   (c) as now.
> - **P4 A quick film on a big model** (Pieter, 11,228 parts: the smallest film he could find was 4.7 h on EEVEE, 5.5 h
>   on Draft; Mark asked for "a film in seconds" and also never found Quick look / From – to). (a) the Video box
>   offers **Quick look** and **From – to** right next to the Time test's result when it says more than ~30 min; (b) a
>   "half size / every 2nd frame" choice; (c) both; (d) as now – it is there, only not found (row 9).
> - **P5 Leaving the Client view** (Mark): Fresing > Unlock… > Leave it ends in **Full access**, not in the workspace he
>   came from (by design, the dialog says so). (a) back to the workspace before; (b) as now.
> - **P6 Joint limits and machine travel** (Sanne, Pieter): a limit clamps silently (a program to X 20 on a joint with
>   Max 10 just stops at 10; Pieter's boom 40° became 38°). (a) one line "Clamped by the joint's limit at 10 mm" in the
>   step and the joint's row; (b) (a) + the CNC travel check (0530, in CNC machine > Machine) named there; (c) as now.
> - **P7 The ship moves with the sea** (Pieter): the vessel motion still uses "Calm / Rough" while the sea is drawn as
>   an ocean type ("until a later version", the app says – 0531's open point). (a) next in the Sea lane; (b) later.

### 1. In short (for the owner)

- **No crash, no lost file.** One function is broken: **Add model from project** shows a red "This window could not draw
  its form (cannot access local variable 'bpy' …)" as soon as a project is picked – no model list, no "Beside what is
  there" tick; Add then brings the whole project (row 1, 3 of 3, cause found in the code: one line). The review 0551
  missed it.
- **Exploded views (0480c):** making one is quick and clear. But a reopened project shows the crane **assembled** until
  the Exploded views window is opened (row 2), and the other way round: with the window closed the view **stays shown,
  and Build & play then makes an exploded film** – its start scene takes the exploded places (row 3, confirmed in the
  code).
- **Your text size is lost at every restart** (Femke, 125 % and 150 %): the first-start setting is saved in Blender's
  preferences, which the app template does not read back – the same Blender behaviour as lesson 0278 (row 4, measured).
  At 125 / 150 % the first-start window is too small to read and the mouse wheel shrinks it further (row 5).
- **Offshore:** the sea cable in metres, the MBR warning and the sea summary worked well. Hs / Tp are hidden under
  "More" (row 11); the worst bend over the whole lay is not shown anywhere (row 18).
- **Sales:** labels before the render, the Short clip for e-mail, the night queue and the Client view all worked. Mark
  never found **Quick look** or **From – to** when he wanted a film "in seconds" (row 9, P4); the logo on a still is not
  previewed in the camera view (row 13).
- **Drop-down lists:** a click on an item in a search list ("Sits on", a step's Joint) picks nothing; typing the name
  works – 6 of 6 for two helpers. Known since 0457 row 9 ("your PC first", may be the driver).
- **On your PC please:** row 4 (does 125 % stay after a restart?) and a click in a step's Joint list (row 6).

### 2. Rows, worst first

Pictures in `tasks/0550/`. "Hurts" 3 = stops the job or loses work, 2 = costs minutes or gives a wrong result, 1 = small.

| # | who | job | what they did → what happened | what should happen | how often | smallest repeat case | kind | hurts | lane | proposed fix | where |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | E | E7, E10 | File > **Add model from project…** > picks a project → red "This window could not draw its form (cannot access local variable 'bpy' where it is not associated with a value)"; no model list; Add brings the whole project, the winch lands at 0,0,0 inside the topside (`e7_from_project_form_error.png`) | the list of the project's models with ticks, "Beside what is there" | 3 of 3; **confirmed** (code read: `picture()` has `import bpy.utils.previews` inside the function, so `bpy` is local and its first line `if bpy.app.background …` always fails; no test calls `picture()`) | any project > File > Add model from project… > pick a saved project | wrong | 3 | Copy / From project | `import bpy.utils.previews` at the top of the module; a test that draws the form with a picked project | `blender/ops_from_project.py` `picture()` ~64 (called ~110, ~202); `form_window.py:644` shows the error |
| 2 | A | A8 | Made an exploded view, moved two pieces, saved, reopened (splash Open, Open Recent, saved with the window closed) → the crane is **assembled**; only Fresing > Exploded views shows it again ("2 moved") (`a8_reopened_assembled.jpg`) | the project opens as she left it, or says "Exploded view 'View 1' – open it to show it" | 4 of 4; by design today (`xviews.py`: places derived, reset round a save, shown when the window opens) | explode, close the window, save, reopen | wrong (to her) | 2 | Exploded views | show the kept view at load when it was shown at save (or one line on the left panel) | `blender/xviews.py` (`_save_post`, load) |
| 3 | A | A8, A9 | Closed the Exploded views window – the view **stays shown** ("for a picture") → **Build & play** builds the film from the exploded places; the start scene "As the model is now" takes them (`a9_film_built_exploded.jpg`) | Build starts from the assembled model (or asks "start from the exploded view?") | 2 of 2; **confirmed** (code read: `ops_xviews.py:62` Close leaves the view shown; nothing in `animation.py`, `states.py`, `handlers.py` knows the view) | explode, Close, + a step, Build & play | wrong | 3 | Exploded views / Animation | Build and "save start scene" take the CAD places of a shown view's pieces, or ask; belongs with 0480f's "Explode to <view>" step | `blender/xviews.py`, `ops_xviews.py:62`, `animation.py` (start scene) |
| 4 | D | D4 | Set-up > Text size 125 %, then 150 % → after a restart (also a clean Quit) back at 100 %; Blender's Preferences > Resolution Scale also back at 1.0 | the size stays | 2 of 2 + **W 1 of 1** (W: `userpref.blend` holds 1.25; read without the template 1.25, with `--app-template fresing_render` 1.0 – lesson 0278) | Set-up > Text size 125 % > quit > start | lost setting | 3 | First start | keep the size in a Fresing config file (`fresing_layout.json` or its own) and set `ui_scale` at every start | `blender/view_start.py` `set_text_size`, `blender/first_setup.py` |
| 5 | D | D4 | At 125 / 150 % the first-start (set-up) window is too small: Next and the language row cut off, no scroll; the mouse wheel makes it **narrower** ("Welc…"); the first 150 % click gave a blank grey window ~1 min; "Set up again" opens even smaller with the Text size row cut | the window grows with the text, or scrolls | 3 of 3 | 2560 × 1440, Set-up > 150 % | wrong | 3 | First start | size from the text size (`SIZE` × scale), no wheel zoom in that region, a scroll | `blender/first_setup.py` `open_window` ~466 (`SIZE`, `kept_size`) |
| 6 | A, E | A9, E10 | A click on an item in a search drop-down ("Sits on" list, a step's Joint list "Cable Wire rope") picks nothing; the panel scrolls; typing the name + Return works | the click picks it | A 4 of 4, E 2 of 2 | a step > Joint field > click an item | wrong | 2 | – | **known 0457 row 9** ("your PC first", may be the driver) – counted, not a new row | – |
| 7 | A | A9 | Joint list > **Show its keys** opens the Graph Editor in the timeline's place; top bar > Back to Previous → the bottom stays the Graph Editor (no frame field, no play) | Back puts the timeline back | 2 of 2 | a joint with keys > Show its keys > Back to Previous | wrong | 2 | Animation | Show its keys remembers the area's type and Back / Esc puts it back | `blender/ops_motion.py` ~1550 (`SHOWN_KEYS`) |
| 8 | E | E7, E10 | Brought a winch module into a project whose own model (Topside) was imported there → **File > Save As** proposes the winch's name and its STEP's folder | the first model of this project | 2 of 2; **confirmed** (code read: `first_model()` takes `min(PROP_IMPORTED)`, and a brought model keeps its import time from the other project). The folder being the app's own data folder is a method effect (the module's STEP was there) | import A, Add model from project (B imported earlier) > Save As | wrong | 2 | Project files | a brought model does not count as first (or its import time is the time it was brought) | `blender/project_name.py` `first_model()` 39–49 |
| 9 | S, E | S7, E10 | Wanted "a film in seconds" / "a cheaper film" → Fast preview (EEVEE 66.7 s a frame, 2.3 h) and steps cut to 0.05 s; Pieter: 4.7–5.5 h on 11,228 parts; **neither found Quick look or From – to** (0513) | the Time test's result offers them | 2 helpers | big model > Video > Time test | missing (found) | 2 | Video | P4 – a line under a long Time test: "Too long? Quick look · From – to" | `blender/ui_video.py` (Time test result) |
| 10 | S | S7 | Video box > **Time test** (2 frames): no progress, no Stop, no time there; the left strip says "Rendering this job only in the background (/root/p_S/…" (an internal path); 8 min at "Rendering the first frame"; Esc nothing; Stop only in 7 Render queue > Stop now | progress and Stop where it was started | 1 (long) | Video > Time test on a slow PC | friction | 2 | Video / queue | progress + Stop in the Video box, no path in the strip | `blender/ui_video.py`, `ui_left.py` (strip) |
| 11 | E | E8 | Wanted the sea as Hs 2.5 m / Tp 8 s → the main rows are "How rough (Bft)" and "Sea state"; Hs / Tp only under the fold "More: waves, swell, c…" (did not open on the first 3–4 clicks); the ocean types' tooltips give no Hs / Tp; typed 2.50 / 8 → the summary says "Hs 2.6 m, Tp 7.9 s", Bft stays 5.0 (`e8_hs_tp_under_more.png`) | Hs / Tp typed up front, the summary shows what was typed | 1 (job) | 5 Scene & Render > sea > More | words / friction | 2 | Sea | Hs and Tp on the main rows (Simple), tooltips with Hs / Tp, the summary rounds to the typed digits | `blender/ui_sea.py`, `core/sea_types.py` `CONTROLS` |
| 12 | A | A11 | X joint with Limits on, Max 10 mm; the program goes to 20 → stops at 10, no word in the G-code step or Details; 0530's travel check is in CNC machine > Machine (she did not find it) | a line where the step is | 2 of 2 | joint limit below the program's travel > Build | missing | 2 | CNC | P6 | `blender/gcode.py` (Build result), `ui_gcode.py` |
| 13 | S | S8 | Brand kit > **Logo on still images > Corner** – not shown in the camera view; the video's Finishing > Logo is (`s8_still_logo_not_in_camera_view.jpg`) | see the still's logo before rendering | 1 | 5 Scene & Render > Brand kit > logo corner, camera view | missing | 2 | Scene & Render | the camera-view overlay (0514) draws the still logo too | `blender/finish_view.py` |
| 14 | A, S | A9, S7 | Added a slide joint for the trolley / turned the boom up → **the trolley and the cylinder stay behind** in mid-air; the fix ("Sits on") is in a fold; no hint | parts on the boom ride with it, or a line "TROLLEY is not on the boom – Sits on…" | A 1, S 1 (film) | Crane A: boom joint + trolley joint > boom +20° | friction | 2 | Motion | when a new joint's parts touch a moving part: say so / offer "Sits on" | `blender/joints.py`, `ui_motion.py` |
| 15 | D | D2 | Opened Eva's file read-only, **Save as a new project** → the red "Read-only – open by you, in another Fresing Render…" strip stays | the strip goes with the new file | 1 | open read-only > Save as a new project | wrong | 2 | Project files | clear the read-only state on the save-as | `blender/project_lock.py`, `ui_left.py` |
| 16 | D | D4 | The set-up says "Change it later in Blender's Preferences > Interface > Resolution Scale" – Edit has no Preferences outside Full access, no Settings tab has the text size; found via Fresing > Show all of Blender | Fresing Settings > General has Text size | 1 | read the set-up's text size step | words | 2 | First start / Settings | a Text size row in Settings > General (with row 4's file) | `blender/view_start.py`, `ui_settings.py` |
| 17 | E | E9 | Joint arrows' settings only in Fresing > Settings… > Colours > Joint arrows, not near "Show joint arrows"; a rotate arrow has one head only ("head the positive way"); the limit wedge has no numbers (`e9_arrow_settings_in_colours.png`) | settings next to the tick; both ways; numbers at the wedge ends | 1 | 4 Motion > Show joint arrows | friction / missing | 2 | Motion (arrows) | a "…" next to Show joint arrows opening that page; wedge end numbers | `blender/joint_show.py`, `ui_motion.py` |
| 18 | E | E8 | The MBR check shows the bend at the frame shown only; nothing gives the tightest bend over the whole lay, nothing marked in the view | "Tightest: R 0.8 m at frame 212 (touch-down)" + a red mark | 1 | sea cable + animation | missing | 2 | Cable-lay | worst bend over the built frames in the cable box | `blender/ui_paths.py`, `paths_sea.py` (0532d's MBR) |
| 19 | S | S7, S8 | **Short clip for e-mail** made a second animation "E-mail clip" and a camera without a word; the list shifted and his next tick hit another step; queue entries relabelled 1080p → 540p after a Size change (suspected) | say what it makes | 3 | the Short clip for e-mail button | friction | 1 | Video | 0551e already asks first – check it covers the "made a new animation" line | `blender/ops_video.py` (0551e) |
| 20 | D | D1 | + Add my own… (360° photo) copied Yard 360.hdr into Library/HDRI but said nothing; the Photo field kept the old path until the list entry was picked; .jpg not offered | "Added – Yard 360" and picked | 1 | Background > Photo > + Add my own… | friction | 2 | Libraries | a "Kept as …" line and pick it; jpg = P2 | `blender/ops_library_keep.py` (0508 holds the picker) |
| 21 | S | S9 | Queue: rendering started after the second job was added, without Start queue | starts only on Start queue | 2 of 2 – **not confirmed**: the add buttons never start it (`ui_motion.py:1504–1512`, `op.start = False`); most likely his earlier Time test still running | – | – | 1 | Render queue | none until repeated | – |
| 22 | E | E7, E9 | The brought winch's cable arrow and label "Cable Wire rope · 0.0 mm" sit at the crane's base, ~9 m from the winch | at the winch | 2 views, 1 project (suspected) | crane module (moved +9 m) + winch module brought in | wrong | 1 | Cable-lay / arrows | a repeat first | `blender/joint_show.py` |
| 23 | A | A8 | Spread 1.0 → 1.5 (and 2) + Explode: the two hand-moved pieces keep their absolute place – the boom runs into the pulled-out trolley | hand moves scale with Spread (or stay relative to the parent) | 2 of 2 | explode, move one piece, Spread 2 | friction | 1 | Exploded views | with 0551b | `blender/xviews.py` |
| 24 | A | A8 | Make an exploded view **from a pose** only in 4 Motion > Poses & exploded views; the window's + New / Explode always from the CAD pose | in the window | 1 | Exploded views window | missing | 1 | Exploded views | a "From pose ▾" in the window | `blender/ui_xviews.py` |
| 25 | A | A9 | After an accidental "Stop it to move joints by hand" and a new Build, her own key was back at the old value (−800; a Graph-Editor edit to −562 gone) | the edit stays | 1 of 2 (suspected) | – | lost work (suspected) | 2 | Animation | a repeat with 0551d's brief | `blender/animation.py` (hand keys) |
| 26 | S | S10 | Client view: Dark studio, then Background Quayside → the light look switched to "Outdoor sun" | the light stays or says so | 1 | Client view > light look > background | words | 1 | Scene & Render | say "Quayside brings its own light" | `blender/world.py` |
| 27 | D | D2 | Right-click on a Structure row shows Blender items (Copy Data Path, Copy as New Driver, Reset to Default Value); the row says "TEST.CRANE" where Import said "Crane A" | the app's own items; the model's name | 1 | right-click a Structure row | words | 1 | Structure | the row menu without Blender's items; the root row shows the model name | `blender/ui.py` (Structure list) |
| 28 | E | E10 | Time test's old line "130.0 s per frame … 5.5 h" stays after Quality changed to Fast preview | the line goes grey / "changed – test again" | 1 | Time test, change Quality | words | 1 | Video | stamp the line with its settings | `blender/ui_video.py` |

**Small rows (1 each, words):** E – the joint list column cuts "20 mm" to "20 m"; the Copy tooltip names no cables /
drums (the copy did bring "1 cable, 1 drum"); right-click Copy selects one part (BASE FRAME), not the module; the Move /
turn window's text cut at the bottom ("…Update to new"); two water depths (sea 35 m, cable Into the sea 15 m – the
tooltip says 0 = the sea's). A – G on a piece of an exploded view says "'TEST.CRANE' is locked in place – Unlock", not
"Drag in the view"; Drag in the view: 50 px moves more than 1 m; the finished learning sample "Three tools and the hand"
says "T1 has no part in the model … Click it" (T2, T3 too); the Graph Editor shows metres (−0.75) where the panel says
mm; the step "To the end" shows 0–4 s in a 5 s film (1 s hold); tool-change marks "T2 (M6)" hidden in the default short
timeline; Look at the tool is a murky grey X-ray close-up; the Favourites / "Shown" tooltips stay drawn beside an
opened window (3 of 3); Fresing > Open the Learning hub did nothing once (the left panel's button worked); the Learning
hub's "about 3 min left" does not count down (it took 4–5.5 min). D – a new empty project greys tabs 2–8 without a word;
"Save changes before closing?" > Save saved but did not go on to the new project (and named "Untitled.blend"); the
material search "carbon" also finds Polycarbonate and Glass. S – the two label boxes "Hydraulic cylinder" and "Boom"
overlap in the picture; a 3.68 s e-mail clip is nearly all title and end card on the short test film (design).

**Known rows met again (counted, not repeated):** K1 (windows over windows) A 2, E 1, D 1, S several; K2 (panel jumps,
next click hits another button) A 1, E 3, S many, D 3; K3 ("Select List Item." tooltips) A 5, E 4, D 1; K4 (windows
open top-left) E 4, S, D; K5 (a click that only focused) A 2, E 4, D ~6; 0457 row 9 (row 6) A 4, E 2; 0485 row 24
(Materials window: a click on the tile's picture does nothing) D 3 of 3 – **still there** after the asset-picker work
on `main` up to 0.2.389 (0508, which redoes that window, is still running – check it there). 0531's open point (row P7)
– the app says so itself.

**Not repeated:** S row "Add rotate joint did nothing in Essentials" (10+ tries, ~20 min) – W repeated it in a fresh
folder in Essentials: the pick started at once (hover "BASE: Flat face – axis at right angles to it"). 0 of 1, so most
likely K2 / K5 (clicks that went elsewhere); Mark's 20 minutes are a method note.

### 3. What worked well

- **Exploded views window (A):** Explode in one click, the Level row, X / Y / Z in mm, Keep in place, the Spread
  tooltip; Render this view renders it exploded; "Make an exploded view from this pose" → "Boom up: 19 parts moved as in
  the pose".
- **Steps and hand keys (A):** Starts With above / Lasts To the end; the trolley step stretched 0–6 then 0–8; a key at
  frame 60 "Build & play keeps it" survived 4 Builds and a Graph-Editor G edit; the dialog "Build moves your own keys –
  joint 'TROLLEY.ASM slide': your key at frame 119 → 89.5 (its step got another time). Undo (Ctrl+Z) after the Build puts
  them back"; I in the view → "That is a Blender key – Fresing > Show all of Blender".
- **Camera path (A):** Fly a path, Add this view × 4, Edit in view (drag, click, X, Esc), the camera follows at once;
  Make it a curve within 246 mm of the old camera, the old orbit unticked.
- **CNC (A):** the running line "line 10: T2 M6 G43 H2"; Next tool change "T3 (M6 on line 17) at frame 223" wraps; Back
  from the tool puts the view back.
- **Hover (A, D):** "BOOM.PIN: Shaft Ø100 mm – axis through its centre".
- **Sales (S):** Fit camera to the whole motion ("Iso front-right fitted on 16 moments"); labels click + type, seen in
  the camera view; Finishing "Show in the camera view" Film | Title card | End card; the logo error "The logo cannot be
  read: pick a PNG or JPG picture"; Short clip "the first 5 s of Animation, 3.6 s, about 1.6 MB – fits in an e-mail";
  queue estimates "Frame 2 of 9 on CPU (138.1 s per frame, about 16 min left)" (right), Stop after this frame / Stop now,
  "Added after the queue started: it renders at the next Start queue…"; **Start later** "Starts in 2 min – at 00:01 …
  Keep the PC on until then …" started on time and rendered 4 jobs; Client view "Looks you try here are not saved" – the
  project came back exactly.
- **Offshore (E):** three modules, 15 joints kept through save / reopen; Copy / Paste in Move / turn brought the winch
  with its cable and drum ("Cable Wire rope (2)" pays out on its own); "Min. bend (m)" tooltip "0 = 10 × Ø … type the
  data sheet's"; "Bend at 'HORN': R 2 m, at the touch-down R 13.89 m"; red "Bend at the touch-down: R 0.8 m – under the
  MBR"; tension at seabed and top; the sea summary "Bft 5 · sea state 5 Rough · Hs 2.6 m, Tp 7.9 s"; Import settings
  "4876 bolts, nuts and washers", "Meshing part 1151 of 1995"; render and Time test in the background with the app usable.
- **Designer (D):** the 6-step set-up; "Product design & R&D + Quick render" from step 2's ticks; "No graphics card …
  rendered on the processor"; the model card "Crane A, from Crane A.step · imported 7 Dec, 20 parts, read in 1 s";
  Save As proposes "Crane A.blend" (named after the file, 0522); "Save as my material…" → "Carbon fibre" under Mine in
  a second project; "Yard 360 · Mine" in a second project, the render showed it; Eva's file in use → "Open read-only",
  "Saving is off: Save As… makes your own copy", Save refused, **Eva's file byte for byte the same** (md5);
  "Crane for the fair (1)".

### 4. Missing features (in their words)

- Femke: "a parts list I can open in Excel"; "load the texture folder I downloaded"; "a jpg 360° photo"; "remember my
  text size"; "decimal comma" (0536's units lane).
- Pieter: "type Hs and Tp up front"; "the ship moves with the sea I set"; "the tightest bend over the whole lay, in red";
  "rotate arrows both ways with the limit numbers, the settings next to the joints"; "put the module next to the
  topside"; "a quick, cheap film of the big model".
- Sanne: "a closed loop for the camera path"; "the trolley sits on the boom when I add its joint"; "tool-change marks
  visible without making the timeline bigger"; "a slower drag / nudge for exploded pieces"; "From a pose in the
  Exploded views window"; "tell me when a limit stops the machine".
- Mark: "the logo on a still before I render"; "a button: film of the boom up and down" without making joints; "the
  trolley and cylinder come along or tell me"; "a real short test render in seconds"; "back to my own screen after the
  customer"; "a sample logo".

### 5. Did they finish?

| job | done? | what was left / made |
|---|---|---|
| A8 exploded view, two pieces by hand, reopen | yes | opens assembled (row 2); `Crane A.blend` 494 KB, a Draft still 1756 × 1182 in 2 min 05 |
| A9 steps together / to the end, hand keys | yes | film built exploded once (row 3) |
| A10 camera path as a curve | yes | path open (P3); the camera crops the crane |
| A11 CNC program, Look at the tool | yes | limits clamp silently (row 12) |
| S7 quick look | partly | used Fast preview + 0.05 s steps instead: a 9-frame 960 × 540 draft; "would have called the office about the joint" |
| S8 labels before + e-mail clip | yes | still 480 × 270, clip 489 KB 3.68 s |
| S9 night queue | yes | Start later at 00:01, 4 jobs by 00:07 |
| S10 Client view | yes | ends in Full access (P5) |
| E7 ship from modules | yes | via Copy / Paste, not the broken window (row 1); `Deck modules E7.blend` 1.02 MB |
| E8 sea cable, Hs / Tp, MBR | yes | `Cable sea E8.blend` 1.29 MB |
| E9 joint arrows | partly | settings found in Colours only (row 17) |
| E10 cable Build beside the stress model | partly | Build & play of a 6 s film ~15 s, playback ~1.5 fps; film not rendered (4.7–5.5 h) |
| D1 material + own 360° photo kept | partly | online sources off here (hosts refused, 0509 / 0510 not in yet); own material and own .hdr kept for the next project |
| D2 named after the file, read-only, CSV | partly | no CSV (P1) |
| D3 first start, text size | partly | lost at restart (row 4), window too small (row 5) |

### 6. Coverage reached

`tasks/0436/coverage.py` on v0.2.389: **281 functions; 46 have no job in the plan** – among them
`animation.camera_curve`, `email_clip`, `finish_in_view`, `piece`, `quick_look`, `starts_with`, `cnc.look_tool`,
`program_timeline`, `travel`, `help.joined_workspace`, `open_read_only`, `save_in_use`, `text_size`, `tour_test`,
`view_whole`, `import.from_project`, `leave_out`, `model_name`, `settings`, `joints.hand_keys`, `show_keys`, the new
`lifting.*`, `looks.use_new`, `machines.track_drive`, `milling.toolpath_file`, `offshore.sea_bends`,
`panel.client_unlock`, `poses.exploded_views`, `queue.one_queue`, `time_first`, `scene.add_own`, `ocean_types`,
`sea_more`, `sea_presets`, `settings.assets_update`, `colours`, `joint_arrows`, `libraries`, `usage.tidy`. Tour sets
without a job: `basics`, `from_project`, `leave_out`, `painted`. `jobs.md` gives most of these a job in the personas'
words.

**Reached in this block:** `poses.exploded_views`, `animation.starts_with`, `joints.hand_keys`, `joints.show_keys`,
`animation.camera_curve`, `animation.camera_path`, `cnc.program_timeline`, `cnc.look_tool`, `joints.rotate`,
`joints.hover`, `animation.finish_in_view`, `animation.labels`, `animation.brand`, `animation.email_clip`,
`queue.time_first`, `queue.start_later`, `queue.one_queue`, `panel.client_view`, `panel.client_unlock`,
`import.from_project` (broken), `import.settings`, `import.model_name`, `offshore.cables`, `offshore.sea_cable`,
`offshore.sea_bends`, `scene.ocean_types`, `scene.sea_more`, `settings.joint_arrows`, `settings.colours`,
`scene.surroundings`, `scene.add_own`, `settings.libraries`, `help.open_read_only`, `help.save_in_use`,
`help.text_size`. **Not reached:** `animation.quick_look`, `animation.piece` (row 9), `cnc.travel` (row 12),
`scene.sea_presets`, `machines.track_drive`, `milling.toolpath_file`, the `lifting.*` functions, `looks.use_new`,
`settings.assets_update`, `usage.tidy`, `help.tour_test`.

### 7. Method notes

1. **Driver additions** (outside the repository, as in 0485): explicit `--display` per helper (`xvfb-run -n`; the
   default hash put two helpers on one display), the rest as 0485's note 1.
2. **Under 20 minutes per job:** most jobs took 6–12 minutes before the helper said done; A was resumed once (16 min
   more). E's E10 took 35 min, mostly waiting (clicks on the 11,228-part project took 10–30 s each).
3. **Render lock:** E waited ~10 min, A ~3 min; **S missed it once** (23:47–23:49, two renders at once – S's Time
   test times from that window are not used). The first-start wizard's "Your PC" step renders without asking the lock.
4. **Mark's 20 minutes on Add rotate joint** (not repeated by W) were clicks lost to K2 / K5; no window manager under
   xvfb (Linux paths in texts, Settings > Exports shows Windows-style paths on Linux).
5. **`drive.py stop`** (clean quit, then kill) left the next start asking about "Work that was never saved" (A's N7: about
   the Learning hub project, not hers).
6. **Eva and Femke** run as the same user on the same PC, so the in-use popup says "You, in another Fresing Render
   window on this PC" (as 0485's note 4).
7. **Models:** test_crane_a (A, S, D, W), test_crane_b on the "share" (Eva), E's modules made from the crane and
   `paths.set_up_test_model(winch=True)`, and the stress model (11,228 placed / 1,995 unique parts, 206 MB, made in 93 s,
   import ~4.5 min "read in 210 s on 3 cores"; "Building assembly structure" stood at 25 % over a minute with no time).
   Nothing of the owner's, the vessel kit or the Fresing 400.
8. **Rule check:** no helper read app code, settings or `app.log`.
9. **Numbers:**

| helper | wall time | shots | app waits |
|---|---|---|---|
| A Sanne | 23:01–23:40 + 23:40–23:57 | 288 | import 20 s; Draft view 2 min 05; Build & play 5–8 s; Learning hub ~5.5 min ("about 3 min") |
| S Mark | 23:01–00:08 | ~221 | Fast preview EEVEE 66.7 s / frame; Draft 540p 101–138 s / frame; hub ~5 min |
| E Pieter | 23:01–23:59 | 237 | stress import ~4.5 min; Add from project onto 11k ~30 s; Build & play ~15 s; Fit camera 29 s; Time test 130 s / frame Draft, 111.9 EEVEE |
| D Femke | 00:09–00:32 | 172 | Draft 886 × 585 in 45 s |

Tokens: A's two parts 334,595 (416 tool calls); the other helpers' counts were not kept.

### 8. Fix tasks grouped by lane

Files held now (TASKS.md + `git branch -r`, 7 Dec 00:4x): **0480d** (`animation.py` steps, time line), **0480f** (play an
exploded view: `xviews.py`, `animation.py`), **0480i** (realistic take-apart, `xviews` / `core/freeways*`), **0476a**
(`joint_show.py`, show a row's parts), **0508** (asset picker, `ui_material_picker`, library windows), **0512** / **0516**
(`ops_web3d.py`, `web3d*`), **0532b** (`paths.py`, `ui_paths.py`, cable-lay files), **0536g** (`ui_motion.py` texts),
**0536h** (texts everywhere), **0545** (lifting canvas), **0551e** (`finish_view.py`, `ops_video.py`), **0551f**,
**0350c** (sea), **0404** (sea detail), **0524** done (`copy.py` free). Waiting: **0551b** (exploded-view fixes), **0551c**
(from project + Place), **0551d** (Build record, hand keys, camera curve), **0551h** (arrows + cable words).

| F | rows | lane | files | when | model · effort |
|---|---|---|---|---|---|
| **F1** Add model from project draws its form; the first model's name | 1, 8 | Copy / From project | `blender/ops_from_project.py` (`picture`), `blender/project_name.py` (`first_model`), `tests/test_from_project.py` | **into 0551c's brief** (same files, 0524 is done) – row 1 is one line and could go first on its own | Sonnet · Medium |
| **F2** a shown exploded view and Build; reopen; Spread; from a pose | 2, 3, 23, 24 | Exploded views | `xviews.py`, `ops_xviews.py`, `ui_xviews.py`, `animation.py` (start scene) | row 3 **into 0480f's brief** if it has not merged (it adds "Explode to <view>"); rows 2, 23, 24 **into 0551b's** | Opus · Medium |
| **F3** text size kept; first-start window at 125 / 150 %; Settings has Text size | 4, 5, 16 | First start | `blender/view_start.py`, `blender/first_setup.py`, `blender/ui_settings.py` (General) | can start; real-app test with a restart (`ui_test_left_restart.py` way) | Sonnet · Medium (Opus if the window size needs `ui_left.fit_width`) |
| **F4** Animator round | 7, 12 (after P6), 14, 25 | Animation / Motion | `ops_motion.py` (Show its keys), `gcode.py` result line, `joints.py` (sits-on hint) | after **0480d** and **0536g** (`ops_motion.py`, `ui_motion.py`); row 25 into **0551d** | Opus · Medium |
| **F5** Sea and cable words | 11, 18, 22 | Sea / Cable-lay | `ui_sea.py`, `core/sea_types.py`, `ui_paths.py`, `paths_sea.py` | row 11 after **0350c** / **0404**; rows 18, 22 after **0532b** (with 0532d's MBR) | Sonnet · Medium |
| **F6** Arrows next to the joints | 17 | Motion (arrows) | `joint_show.py`, `ui_motion.py`, `ui_settings.py` | **into 0551h's brief** (after 0476a) | Sonnet · Medium |
| **F7** Video box: Time test progress / Stop, stale line, Quick look offered, still logo in camera view | 9 (after P4), 10, 13, 28, 19 | Video / Scene & Render | `ui_video.py`, `ui_left.py` (strip), `finish_view.py` | after **0551e** (`finish_view.py`, `ops_video.py`) | Sonnet · Medium |
| **F8** Share and Structure words | 15, 27, small rows of D | Project files / Structure | `project_lock.py`, `ui_left.py`, `ui.py` (Structure menu) | can start (`ui.py`: only an addition to the row menu) | Sonnet · Low |
| **F9** own photo kept says so | 20 | Libraries | `ops_library_keep.py` | after **0508** (check its picker first) | Sonnet · Low |
| – | 6, 21, 26 | – | – | 6: your PC first (known 0457 row 9); 21: not confirmed; 26: with the Scene & Render lane's next task | – |
| – | P1–P7 | – | – | owner's picks | – |

**Tested and measured:** four persona helpers in the real app (v0.2.389) – 15 jobs, ~3.5 h of helper time, ~918 shots;
W: the S row repeated (0 of 1), the text size measured with and without the app template, code reads for rows 1, 3,
8, 21 and the xviews design (row 2). Machine: the 4-core web machine, no graphics card.

**Runs:** none – every push touches only `tasks/` and `TASKS.md`, with `[skip ci]`.

**Subagents:** four persona helpers (general-purpose; S and D Sonnet · Medium, A and E Opus · Medium), each with only its
brief (0436's template + waves 1–3's lines, the K-list); none read code or wrote to the repository. A resumed once.
Re-done after them: the causes of rows 1, 3, 4, 8 by W, S's row 1 repeated.

**Open points:**
- Row 4 and row 6 need your PC; rows 22 and 25 a repeat.
- The driver additions (`--display`, `--home`, `TMPDIR`, clean `stop`, `crash`, `real`) live outside the repository.
- `coverage.py` lists 46 functions without a job; `jobs.md` gives them jobs for the next wave (quick look and From – to
  need a helper told the goal "a film in seconds" again, without a hint).
- 0485 row 24 (the tile picture click) is still there on 0.2.389 – check it in 0508.

**Owner's check:** the picks P1–P7; on your PC: Set-up > Text size 125 %, close the app, start it – is the text still
large? And in 6 Animation, a step's Joint field: does a click on a name in the list pick it?
