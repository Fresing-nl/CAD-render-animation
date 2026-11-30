# 0456 – AI user tests, wave 1, block B5: machines (findings only)

**Who:** worker · **Status:** done – findings · **Branch:** `task/0456-ai-user-tests-b5` (pushed as `claude/brave-lamport-cno4mh`)
**Started by:** lead, 30 Nov 2026 (owner 10:0x: "Wave 2: B4–B6 user tests"; 0436's first-wave blocks after B1–B3) · **Model:** Opus · effort High (the block's worker); helpers as in the table below
**Area:** none in the app – findings only. Pushes touch only `tasks/0456-ai-user-tests-b5.md`, `tasks/0456/` and `TASKS.md`, each with `[skip ci]`. No version, no claim, no `[full run]`.
**Not:** any file outside `tasks/` – no code changes, also not to the driver in `tasks/0436/`.

## Do

Run **block B5 of 0436's first wave** exactly as 0436's report says: read its **"How to run"**, **"4. Rules
that keep findings real"**, **"6. Size and cost"** and **"7. Pilot"** (`tasks/0436-study-ai-user-tests.md`), the helper
brief `tasks/0436/brief_template.md`, the jobs in `tasks/0436/coverage.py` (`JOBS`) and the driver `tasks/0436/drive.py`
+ `fr_drive.py` (copy them out of the repository as "How to run" step 3 says).

| helper | persona | jobs | model |
|---|---|---|---|
| 1 | Sanne, skilled animator | **A7** (hydraulic arm: hoses, chains, cylinders) | Opus · Medium |
| 2 | Joost, CNC application engineer | **C1 + C4** | Opus · Medium |
| 3 | Joost | **C2 + C3** | Opus · Medium |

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
- **A7** covers the whole drawn-flex family B3 did not reach (`flex.*`, 8 functions – B3 section 6).
- Coolant and chips on 4 cores are slow: judge the set-up and the first seconds, not a full bake.

## Done when

- [x] Report in this file in 0436's format (sections 1–8: In short, rows worst first, worked well, missing features,
      did they finish, coverage reached via `coverage.py`, method notes, **fix tasks grouped by lane** with model ·
      effort and the files running tasks hold – check `git branch -r` and TASKS.md for 0444–0454)
- [x] Owner's picks box at the top; known rows counted, not repeated
- [x] Pictures for the worst rows in `tasks/0456/` (small crops); TASKS.md row "done – findings"

**Running beside it:** **0455** (B4 animator) and **0457** (B6 CNC + offshore) – each its own session and machine, no shared files. Code tasks run beside; nothing here touches their files.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Opus, effort High), 30 Nov 2026, 09:30–11:20. Version **`v0.2.297`** (the
newest `v0.2.*` tag at the start), on the 4-core web machine (15 GB, no graphics card; the real app under xvfb, drawn
through llvmpipe). Driver and brief from 0436 (`tasks/0436/`), copied out as "How to run" says, with the additions in
method note 1.

**What changed:** nothing in the app.

> **Owner's picks (missing features – they are not fix tasks by themselves)**
> 1. **A quick draft of a video** (Sanne A7, Joost C2; Joost C1 squeezed his film into 0.2 s to get 6 frames): a
>    Draft video of a 5 s film was **4.5 h** here, the 27 s mill program **11.2 h**, the person's tool change **25.8 h**
>    (CPU, no graphics card – on your RTX 3090 much less). Choices: **(a)** a frame range in Video ("from here to here",
>    also the timeline's Start / End), the Time test counts only that range; **(b)** a "Quick look" video – the 3D
>    view's own drawing (Blender's Playblast, which Sanne used outside the app: 126 frames in 5.5 min) saved into the
>    Renders folder; **(c)** both.
> 2. **Hoses in the clash check** (Sanne): "Check hoses that avoid parts" says the other hoses "bend on purpose and stay
>    out of the check" – so "no clashes" says nothing about her hoses. Choices: **(a)** check every hose against the
>    parts it does not end on; **(b)** only the result line says "4 hoses not checked".
> 3. **The program on the timeline** (Joost C2, C1): a mark at every M6, the program line now running ("line 29: T2
>    M6"), a button "next tool change", a G43 / M-code problem shown on its program line. Choices: **(a)** markers +
>    the line readout in the step; **(b)** also the program text beside the view, as Fusion's simulation.
> 4. **The program the app made, as a file** (Joost C4: "I found no Open or Save for it"). It is already written next
>    to the project (`<project> toolpath.ngc`, code read) – choices: **(a)** "Show in folder" beside Make toolpath;
>    **(b)** also "Save as…" to the machine's folder.
> 5. **Travel limits before Build** (Joost C1): "warn me when an axis goes past its travel". The mill's axes have
>    "Limits" off; a program past them builds silently.
> 6. **Zoom to the workpiece / look at the tool** (Joost C1: 15 shots to look at one drill depth – black stock, the
>    spindle head over it).
> 7. **The joint curves from the part** (Sanne): clicking the arm shows nothing in the Graph Editor – the keys sit on
>    hidden joint objects. Choices: **(a)** a button "Show its keys" in 4 Motion > Joints; **(b)** the app's own key
>    editor.

### 1. In short (for the owner)

- **Three helpers did all 5 jobs in the real app** (Sanne – animator – A7; Joost – CNC application engineer – C1 + C4
  and C2 + C3): C4 and C3 **yes**, A7, C1 and C2 **partly** (each lacked only a video draft – owner's pick 1).
  **3 h 21 min of helper time, ~550 screenshots, 1 hang, 0 lost work.**
- **The worst rows:**
  - **A Fusion program's second tool runs at the first tool's length** (row 1, worker repeat + code read): Fusion
    writes `G0 X Y` and then `G43 Z H2` after the M6 – the app takes "no G43" from the M6 and keeps T1's offset for all
    of T2. The step warns "has no G43 H2" while the line is there, and the drilled holes are drawn **12–28 mm** off
    (the clash check then reports the drill 28 mm inside the block). One line earlier (`G43 H2` right after the M6):
    no warning, no clash.
  - **"Open it now" after the Learning hub was made froze the app** for 10+ minutes (row 2, 1 of 1, not repeated – it
    needs a hub that is not made yet; code read: the open runs from inside the card's own event handler).
  - **Check (double-arm changer, rotary axes) quietly takes off the built animation** (row 3, 3 of 3, code read): 4
    Motion says "No animation built", the machine stands still, the left panel still says "74.7 s, 1868 frames".
  - **A changed step still says "Built · Space plays it again"** (row 4, both helpers, 4 of 4, code read): the old
    keys play, the clash check checks the old frames, the video estimate is the old one.
  - **The learning mill ("Milling a slot") clashes with its own way cover** once a program moves Y (row 5, worker
    repeat): its lesson makes X / Y / Z but not the Y way covers, so they stand still and the saddle runs into the
    back cover – "WAY COVER Y BACK 4 × SADDLE, 24.2 mm". The tour sets that use `_xyz` set them up.
- **What worked:** cylinders, mechanisms, way covers, drag chains, tracks and the assembly sequence as the hub shows
  them; step editing (Duration, Motion, Slow stop); own Graph Editor keys kept through Build & play; the clash check in
  13–15 s; Find the axes; Work zero in CAM words; the program read ("45 lines, 33 moves: 27.2 s on the machine, 2
  tools", tools taken from Fusion's comments); coolant from the program; Make toolpath in ~6 s with right scallop maths;
  the double-arm and rotary Check numbers ("0.00°", "the tool tip strays 0.0001 mm"); the 4th-axis slot and the coolant
  liquid "good for a customer demo".
- **Coverage:** 29 of the 45 functions the 5 jobs plan were used. The **drawn-flex family was not reached again** (B3 did
  not reach it either): Sanne picked the ready "Hoses and a cable" sample and watched the hub's stops; nobody drew a
  hose or a chain. Wave 3 needs a job that starts from an arm **without** hoses (section 6).
- **Only your PC can check:** how long a Draft video takes on the RTX 3090 (pick 1 depends on it), and that the
  carousel's tools show in their pockets at a normal zoom (row 14).

### 2. Rows, worst first

Helpers filled up to "hurts"; lane, fix and "where" are the worker's, after the jobs ("(code read)", "(worker
repeat)"). Rows two helpers met are merged. Rows seen once with hurts ≤ 2 and no confirmation are at the end ("seen
once"). Pictures in `tasks/0456/`.

| # | who | job | what they did → what happened | what should happen | how often | smallest repeat case | kind | hurts | lane | proposed fix | where |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Joost | C1 | His Fusion-style program (`T2 M6`, `S… M3`, `M7`, `G0 X0. Y0.`, `G43 Z15. H2`, `G81 …`) on the learning mill → step and Details: "T2 (M6 on line 29) is 12.0 mm shorter than T1 and has no G43 H2 … add G43 H2 after the M6" (`tasks/0456/g43_false_warning.png`). Worker repeat on the "Three tools" set: T2 drawn **28 mm** below the program for its whole section, clash "FR tool T2 (no G43 H2) × STOCK, 28.0 mm"; with `G43 H2` moved up one line: no warning, no clash | A G43 Hn for the new tool anywhere before its next M6 sets the offset from that line on (as LinuxCNC does; only the one rapid before it runs at T1's length) | 2 of 2 (helper) + 2 of 2 (worker repeat) | Any program: `T2 M6` / `G0 X Y` / `G43 Z H2` / cut, on any mill with two tools of different lengths | wrong | 3 | CNC (G-code) | Take the offset per move (`Move.h` – the reader already tracks it: h = 1 up to line 32, 0 from line 34 on) instead of per change; the check only for moves that really run at the old offset, naming that line | `blender/gcode.py` `length_mismatches` ~1676 and the length lift ~1709–1735 use `Change.h` (set at the M6, never changed by a later G43) (code read) |
| 2 | Sanne | A7 | First Learn… → Cylinder **View** made the Learning hub (11.5 min); its card said "ready – Open it now / Later" → Open it now: the app froze (tooltip stuck, mouse ignored, ~85 % CPU) for 10+ min; killed, the next start offered "Work that was never saved". After the restart a View opened in < 30 s | The hub opens | 1 of 1 (not repeated: it needs a hub not made yet, ~11 min) | Fresh settings → Fresing > Learn… → any View → wait → Open it now | crash (hang) | 3 | Learning hub | Open the hub from a one-shot timer after the card's modal has ended, not inside its event | `blender/hub_progress.py` ~299: `press("open")` calls `bpy.ops.fresing.tour_open("INVOKE_DEFAULT")` from `handle_event`, i.e. inside the card's modal (code read; cause suspected, not proved) |
| 3 | Joost | C2 | Tool changes (double-arm) > **Check**, and Rotary axes (5-axis) > **Check** → the results were right, but 4 Motion then said "No animation built: joints move by hand"; frame 500 – nothing moves; the left panel still "'Double-arm changer': 74.7 s, 1868 frames" (`tasks/0456/check_takes_off_animation.png`) | Check leaves the built animation (put it back after playing), or says "Check takes off the built animation – Build & play again" and offers it | 3 of 3 (2 double-arm, 1 rotary), code read | Learn > Double-arm tool changer > Go → 4 Motion > CNC machine > Tool changes > Check → type frame 500 | wrong | 2 | CNC (tool changes, rotary) | After the check's play, build again (or keep the keys aside and put them back); the left panel's line asks the built state | `blender/ops_doublearm.py` `invoke` ~218 and `blender/rotary.py` `start_check` ~546: `animation.clear_keys` on purpose (bug hunt 0068 row 11), nothing builds again (code read) |
| 4 | Sanne, Joost | A7, C1 | Changed a step (Arm down: Duration 2 → 4 → 3, Motion Slow stop; Joost: From / To line, Fit into 0.2 s) → the panel kept "Built · Space plays it again"; the Graph Editor and play showed the old keys and length; Joost's clash check checked frames 51–755 instead of the new 6; the video estimate stayed "242 frames, 4.2 h" beside "0.2 s · 6 frames" (`tasks/0456/built_after_change.jpg`) | A changed step marks the animation "changed – Build & play"; the estimate and the clash check follow | 4 of 4 (2 helpers), code read | Hoses and a cable stop → 6 Animation → Steps → Arm down → Duration 3 → play | wrong | 2 | Animation | An `update=` on the step's timing settings that marks the built animation out of date (as the G-code step's `step_changed` does for its own settings), the Built line says so; the Time test's old result goes | `blender/props.py` `FRAnimBlock.start / duration / easing` ~1385 have no `update` (code read) – an edit of `props.py` = a full run |
| 5 | Joost | C1 | Learn > **Milling a slot** View, Find the axes, his program, Work zero "Top, front left corner", Build & play → Clash check: "1 clash: WAY COVER Y BACK 4 – SADDLE, frames 51–755, 24.2 mm" (`tasks/0456/waycover_clash.jpg`). Worker repeat: the set's joints are only Y, X, Z (the lesson makes them) – the way covers stand still; the same program on the "Three tools" set (whose `_xyz` sets the covers up) moves Y 0…105 mm with no cover clash | The learning mill's covers follow Y in every mode (View, Show me, Build it yourself) | 1 of 1 + worker repeat | Learning mill → any program that moves Y > ~0 → Build & play → Clash check | wrong | 2 | Lessons (the mill) | The mill lesson's axes step also runs `waycover.set_up_test_mill` (or a lesson step "Way covers follow Y") | `blender/lessons/mill.py` (the axes step); `tour.build_mill` runs only the lesson; `tour._xyz` ~355 does it for the other mill sets (worker repeat + code read) |
| 6 | Sanne | A7 | Moved her own end key of "Luff" in the Graph Editor to frame 150 → Build & play kept it ("your own keys of joint 'Luff' kept") but the film stayed 126 frames: the slow end is cut | The film runs to the last own key, or the Built line says "your key at 150 is past the end (126)" | 2 of 2 builds | After the key move: Build & play → the ruler ends at 126 | wrong | 2 | Animation | `bake` stretches `frame_end` to the last kept key (as it does for G-code keys past the end), or says so | `blender/animation.py` (kept keys, `frame_end`) – not code-read |
| 7 | Joost, Joost | C2, C1 | Time test running → Make > Queue showed "0 % Milling: reading the motion of the bits" for ~4 min while its log was at 50 % (frame 326); it changed only when the mouse moved | The queue's progress redraws by itself in the Make window too | 2 helpers | Make > Animation > Time test → Make > Queue → leave the mouse still | wrong | 2 | Queue | Redraw every window's areas that show the queue (the Make window is a window of its own) | `blender/queue.py` `_redraw` ~615 tags only the VIEW_3D areas of `bpy.context.screen` – the current window (code read) |
| 8 | Joost | C1 | Time test sat at "Waiting" 2.5 min: the learning mill's queue held the lesson's "3/4 hero, high (selection)" picture, which ran first (stuck at 0 % – row 7); "−" did not remove it while it ran | The learning mill brings an empty queue (or a Draft job that says it is the lesson's) | 1 of 1, code read | Learn > Milling a slot View → 6 Animation > Time test → 7 Render queue | friction | 2 | Lessons (the mill) | The lesson's queue step adds its job when the user does that step (Show me / Build it yourself), not in View; or leave it unstarted at Draft | `blender/lessons/mill.py` ~163 / ~227 (`queue.still`) – the crane's same row is 0440 row 6 → 0450; 0446 only names the job (code read) |
| 9 | Joost | C1 | Program Details lines cut with "…" ("is 12.0 mm shorter than T1 and …points"; "the tool lengths come fr… tool keeps…"), no tooltip, the window cannot be widened; Coolant: "Liquid on the ma…", "Worked out: 385 frames, 67,838 cells, 1…" (Joost C3) | Wrapped | 2 of 2 + 1 | Run G-code step > Details; 4 Motion > CNC machine > Coolant on "Coolant liquid – 4th axis" | words | 2 | CNC (panels) | `ui.wrap` / `hint` for these lines | `blender/ui_gcode.py` (Details, Coolant) – not code-read |
| 10 | Sanne, Joost | A7, C1, C4 | Worked inside the learning project: Save As offered `…/Test tour/Test tour 0.2.297 files/` among the app's files; renders named "Milling_a_slot_…", "The_app_makes_the_toolpath_Tour_toolpath…"; never asked to save as his own | "Save as my project" (into Documents/Fresing Render) before the first change, names from the user's project | 3 (2 helpers) | Learn > View → change anything → File > Save As / Render | friction | 2 | Learning | With 0420's "Open a copy": the first change in a View project offers it | `blender/learning.py`, `ops_learning.py` (0420's area) |
| 11 | Sanne | A7 | Hub stops: Go sits under the 131-row list, so she scrolled every time; a double-click on a row does nothing; twice the click landed on OK or the next row | Double-click = Go, or Go beside the list | 4 | Learning hub stops → click a row → scroll to Go | friction | 2 | Learning hub | Double-click runs Go; Go at the top | `blender/ui_tour.py` (the stop panel) – the row jump is known (0441 row 17) |
| 12 | Joost | C1 | The Fresing menu's items moved up when the hub was made: a click on "Learn…" opened "What's new"; the What's next card said "Fresing > Open the Learning hub" before the menu had it | Items keep their place; the card names what is there | 1 | Fresing menu while the hub is made, then after | words | 1 | Learning hub | Keep the hub's item (greyed "being made…") | `blender/ui_topbar.py` – not code-read |
| 13 | Joost | C4 | Toolpath panel Coolant "Flood (M8)" → the CNC machine's Coolant was off, the step showed no coolant, no hint. "Show its step" did nothing visible. Step "4322 lines, 4297 moves" vs the panel's "4,336 moves" | A hint "coolant is off in 4 Motion > CNC machine > Coolant"; Show its step opens 6 Animation at it; one count | 1 each | Learn > The app makes the toolpath View → Make toolpath | friction / words | 1 | CNC (toolpath) | Three small lines | `blender/ui_machining.py`, `ops_toolpath.py` – not code-read |
| 14 | Joost | C1 | Air only from M7: Details "Air: … (air codes M7 / M9)" – on his machine M7 is mist; the reason only deep in Coolant > Codes | "M7 = mist = air with drops" next to "Air: on 1 time" | 1 | Step > Details | words | 1 | CNC (panels) | One line | `blender/ui_gcode.py` |

**Seen once (hurts ≤ 2, not confirmed):**
- Sanne: at frame 60 of her edited film one hose shows a sharp V and the orange cable seems to run inside the right post
  (playblast and view; the unedited sample showed none) – suspected; Hoses lane, check with the "Hoses and a cable"
  set after a Duration change.
- Joost C2: the 8-pocket carousel shows only arrows – no tool in a pocket or the spindle at normal zoom (4 frames);
  the pocket list says T1–T4 are there – suspected too small (**your PC**: zoom on the carousel).
- Joost C2: the program runs 2.2 s on the machine but the step lasts 3 min 17 s in "Real time" – ~55 s per change with
  500 ms per pocket set – suspected.
- Sanne: a Camera step goes after the motion (5 → 7 s); "during the whole animation" needed Start 0 by hand.
- Joost C3: words – the render's "Frame:200 | Time | Mem" line, the raw queue folder path in the status line, a set-up
  tooltip "You do cnc & machining".

**Known rows met again (no new row):**
- known (0441 row 17, panels jump after a click): 12 times (Sanne 3 – one was "Warn about near misses" pushing Check
  down –, Joost C1 + C4 6, Joost C2 + C3 3 – two hub-list clicks picked the next row).
- known (0441 row 7, list tooltips "…_index"): 4 times (`cylinders_index`, `queue_index`, `rows_index`,
  `pockets_index`).
- known (0440 row 13 → 0444, Draft saves half): 4 times – "Preview (540p) + Draft: 960 × 540 px" saved 480 × 270 (both
  Joosts, Render image and Render this view; code: `render.QUALITY["draft"]` = 50 %).
- known (0441 row 6, first start: CNC & machining ticked, the project in Essentials): 2 times.
- known (0440 row 5, queue: no answer where you clicked): 3 times (Joost C2 got a duplicate Time test).
- known (0439 row 11, the hub's progress: "about 3 min" took 6–11 min, "about 2 min left" for 4–7 min, the count
  jumps, its box half under the Learn window): 3 times.
- known (0439 row 4, the sample small in the view): several times (Sanne).
- known (0444's "pick a file first"): 1 – Accept with the folder selected gave the step a folder ("File not found:
  …/../../../../../persona_files/joost/").
- Not met: a render that cannot be stopped (0439 row 1 → 0444) – Joost's Stop now worked.

### 3. What worked well

- **Sanne (A7):** the hub's stops did what their texts say – the cylinder's barrel and rod stay together, scissor lift,
  4-bar and crank, way cover sections telescope, drag chains roll link by link, "A hose lies on a block", tensioner
  tracks and a belt, the assembly sequence ("a good end-of-film bonus"). Step editing is clear ("6.0 s · 151 frames",
  Smooth / Constant / Slow start / Slow stop). Her Graph Editor key **survived Build & play** with "your own keys of
  joint 'Luff' kept"; the Time test explained how to go back to the steps' keys. Camera step choices; Orbit 90° worked.
  Clash check 13–15 s with a plain result, back to "not checked" after a rebuild. Good tooltips.
- **Joost (C1, C4):** **Find the axes** at once; Tool / Workpiece pick ("'X' moves the workpiece (joint's + =
  program's −)"); Work zero in CAM words; Machine speeds with rapids, acceleration and "Read from LinuxCNC INI…"; the
  program read ("45 lines, 33 moves: 27.2 s on the machine (26.7 s without acceleration), 2 tools"); **Add T1 as Flat
  end mill** took Ø10 / Ø6 from Fusion's comments; coolant "From the program" ("flood 1 time, 16.5 s; mist 1 time,
  10.6 s"); Go to line…, From / To line, Fit into. **Make a toolpath:** "0.1 mm scallop with a Ø10 ball → 40 lines
  1.99 mm apart" – right; S / F per tool, machine time, the undercut warning; ~6 s. The Draft render with chips and the
  coolant hose ring "looks convincing".
- **Joost (C2, C3):** the double-arm Check ("Arm's axis to the spindle: 0.00°", "pull-out stroke 95 mm", BT40) and its
  times (grip 350 ms, half turn 600 ms) "realistic and readable for an application engineer"; the rotary Check ("A
  centre from the work zero: Y 0.00, Z −40.00 mm", "the tool tip strays 0.0001 mm", TCP); the 4th axis's wrapped helix
  and flats; coolant "Emulsion, about 14 l/min, M8 flood, M7 mist, M9 off", the bake's progress with Cancel, the milky
  sheet with drips; the person opens the doors, holds the tool at the trolley, never in it; hub stop texts with
  "Where: 4 Motion > …"; the "Render this view" tooltip.

### 4. Missing features (their words)

All in the Owner's picks box above. Sanne: "Give me a preview render – I can't wait 4.5 h for a draft." "Check the
hoses too." "Let me see the joint curves when I click the part." Joost: "Save the program the app made as an .ngc."
"Warn me when an axis goes past its travel, before I build." "Zoom to the workpiece or the tool." "A mark on the
timeline at every M6, and show which program line is running." "Let me render just from frame X to Y."

### 5. Did they finish?

| job | | what they made | verdict |
|---|---|---|---|
| A7 | partly | "Hoses and a cable" saved as her own "Arm film" (own timing, Slow stop, an own Graph key, an orbit camera, clash check "no clashes"); no app draft (4.5 h) – she made a Blender Playblast (126 frames) instead. Way covers and tracks only in their own samples (no sample has arm + covers + track) | "Motion set-up is quick and the steps are nice. But I can't trust 'no clashes' when hoses aren't checked, the 'Built' label lied to me twice, and I had to leave the app for my draft." |
| C1 | partly | His program on the learning mill with tools, chips (Realistic), coolant hoses and wet sheen, air from M7; a 6-frame EEVEE clip (0.24 s) – the Draft video was 11.2 h | "Looks like a real machine, but it tells me my G43 is missing when it isn't, and the mill hits its own cover – I would not show that to a customer yet." |
| C4 | yes | Toolpath made twice (rough + finish 4,336 moves; rough-only at 90° 3,427), Build & play, clash check "no clashes", a Draft picture | "Fast and the numbers are right; I want the program file and a bigger picture." |
| C2 | partly | All four changer kinds looked at and checked against the programs (by scrubbing and the .ngc in a text editor); the carousel's tools not seen; no clip (25.8 h, no range), one Draft time-test frame | "The double arm looks right, but finding the M6 cost me half an hour, and Check broke my animation." |
| C3 | yes | A, B, C turned as the programs say, Check confirmed TCP, the coolant liquid baked on the 4th axis (192 s), a Draft still | "Good for a customer demo, but the picture came out half the size I set." |

### 6. Coverage reached (`tasks/0436/coverage.py` plan vs what the helpers used)

`coverage.py` on `v0.2.297`: 235 functions, 40 jobs, 59 / 59 tour sets, learning modes 5 / 5 / 5 (exit 0).

| job | planned functions used | planned, not reached |
|---|---|---|
| A7 | machines.cylinder, machines.mechanism, machines.hoses, machines.chains, machines.waycover, machines.tracks, animation.sequence (all as hub stops), flex.avoid (its stop), animation.clash, animation.graph_keys, camera step (Orbit) | **flex.draw_hose, flex.draw_chain, flex.replace_cad, flex.route, flex.kinds, flex.chain_types, flex.id_band, flex.chain_fill**, joints.hover, poses.pose, animation.clash_model, animation.camera_path (a path), machines.waycover_two |
| C1 | cnc.machine, cnc.gcode, cnc.acceleration, cnc.tools, milling.from_cnc, milling.cut, milling.cut_look, milling.chips, cnc.air, cnc.coolant, milling.workpiece | milling.marks, panel.setup_window |
| C4 | milling.toolpath, milling.workpiece, cnc.machine | milling.fast_map, milling.marks |
| C2 | cnc.toolchange_person, cnc.atc, cnc.doublearm, cnc.tools, cnc.gcode, cnc.toolchange_hand (only as the person's) | – |
| C3 | cnc.rotary4, cnc.rotary5, cnc.liquid, cnc.coolant, milling.cut_look | tour sets liquid5, liquid_lab |

**Not reached by this block → the next wave:** the **drawn-flex family** a second time (B3 and B5) – a job that only
names "hoses, chains" lets the helper pick the ready sample. Wave 3: **A7b "draw them yourself"** – start from the
hydraulic arm **without** hoses (Build it yourself), draw two hoses and a drag chain, replace a CAD hose, route one
round a block, change the chain type and the ID band. Also `joints.hover`, `poses.pose`, `machines.waycover_two`,
`milling.marks` (both C1 and C4 planned it), `milling.fast_map`, `panel.setup_window` (Joost used the side panel only),
`animation.clash_model`.

### 7. Method notes

1. **Driver additions** (outside the repository, as the brief asked; for the later task that moves the driver to
   `tools/`): `drive.py start --home` (default `h_<name>` beside the `d_<name>` folder) – each helper its own `HOME`,
   so Documents / Renders no longer mixed; `fr_drive.py` verbs `click X Y [btn] [double] real`, `key NAME [mods] real`
   and `move X Y real` through `xdotool` (Blender's key names mapped: `ESC` → Escape, `RET` → Return …). **Finding:
   real X clicks do not reach the app's UI while Blender runs with `--enable-event-simulate`** – an xdotool click on
   "Skip set-up" moved the mouse but did nothing (2 of 2). So `real` helps only for what Blender reads outside its
   event queue (a render's break check); none of the helpers needed it.
2. **Brief additions that worked:** `app.log` off-limits (no helper read it), file names without brackets, "at least
   20 minutes and 30 shots per job" (Joost C4 had 17 min – the budget ran out), the rules check before the answer,
   Draft + Time test. The known-rows list in user words worked: the helpers named ~30 sightings as known instead of
   writing them as rows.
3. **Videos are not judgeable on 4 cores:** every Draft video estimate was 4.5–25.8 h; helpers squeezed a step to 6
   frames or left the app (Playblast). Wave 3 should give each video job a 2–3 s sample or a frame range, if pick 1
   brings one.
4. **The render lock** cost Joost C2 + C3 ~20 min of waiting, Sanne ~8 min; Joost C3 pressed Go on a coolant bake
   without the lock and it ran 192 s (over the "first seconds" rule).
5. **Scrubbing for M6 moments** cost Joost C2 ~120 small shots (playback ~2 frames/s here): his job's budget went
   over (≈ 205 shots for 150), as did Joost C1 + C4's (≈ 210).
6. **The worker's repeats** ran in Blender as a module (`tour.build_all(only=…)`, the program put into a G-code step,
   `animation.bake`, `clash.check`): rows 1 and 5, ~4 min each – cheaper than the driver. Row 2 was not repeated
   (a fresh hub takes ~11 min of the machine).
7. First clicks often only focused (all three) – a driver limit, not a row.

| helper | jobs | wall time | tool calls | tokens | shots |
|---|---|---|---|---|---|
| 1 (Opus · Medium) | A7 | 64 min | 292 | 263,362 | ~135 |
| 2 (Opus · Medium) | C1 + C4 | 68 min | 408 | 289,019 | ~210 |
| 3 (Opus · Medium) | C2 + C3 | 69 min | 308 | 289,902 | ~205 |
| worker (Opus · High) | set-up, driver additions, 3 repeat runs, code reads, report | ~110 min | – | – | ~8 |

Helpers together **842,000 tokens** – within 0436's ~1 million per block.

### 8. Fix tasks grouped by lane

Two never share a file. Running tasks that hold a file are named (`git branch -r` and TASKS.md at 11:15: running 0419,
0421, 0423, 0430, 0437, 0444; 0445–0454 open or waiting).

| task | rows | lane | files | model · effort | note |
|---|---|---|---|---|---|
| **H1 – A G43 after the M6 counts** (wrong motion: first) | 1 | CNC (G-code) | `blender/gcode.py` (`length_mismatches`, the length lift), `core/gcode.py` / `core/toolchange.py` if the offset moves from `Change` to the moves, a test with Fusion's layout (the program in this report's row 1) + the PC check's G-code line | Opus · Medium | no running task holds these files |
| **H2 – Check keeps the built animation** | 3 | CNC (tool changes, rotary) | `blender/ops_doublearm.py`, `blender/rotary.py`, `ops_gcode.py` if the rotary Check's operator is there | Sonnet · Medium | after H1 if both touch `gcode.py` |
| **H3 – A changed step says so; the film keeps the last own key** | 4, 6 + the camera-step row | Animation | `blender/props.py` (`FRAnimBlock` updates – a full run), `blender/animation.py`, `blender/ui_motion.py` (the Built line), the Time test's stored result | Opus · Medium | after **0451** if it edits `props.py` (its point 3 waits for 0350a) |
| → **0446** (lessons) | 5, 8 | Lessons | `blender/lessons/mill.py` (axes step: way covers; the queue step in View) | – | add to 0446's brief: it already holds `lessons/mill.py` |
| → **0447** (Learning hub) | 2, 11, 12 | Learning hub | `blender/hub_progress.py` (open from a timer), `ui_tour.py` (double-click = Go), `ui_topbar.py` (the hub's menu item) | – | add to 0447's brief (waits for 0420); `hub_progress.py` is in no other task |
| → **0445** (queue) | 7 | Queue | `blender/queue.py` `_redraw` (every window) | – | add to 0445's brief |
| → **0420** (Learn: open a copy) | 10 | Learning | `blender/learning.py`, `ops_learning.py` | – | add to 0420's brief: the first change in a View project offers the copy |
| **H4 – CNC small points** | 9, 13, 14 | CNC (panels, toolpath) | `blender/ui_gcode.py`, `ui_machining.py`, `ops_toolpath.py` | Sonnet · Low | after H2 if it draws Check's line in `ui_gcode.py` |
| → owner's picks 1–7 | – | – | – | – | pick 1 (a frame range) would sit with **0444** (`ops_make.py`, `render.py`) – after it merges |
| seen once | hose kink, carousel tools, Real time 55 s | Hoses, CNC | – | – | the owner's PC check of the carousel first |

**Owner's PC list from this block:** (1) a Draft video of a short step on the RTX 3090 – minutes per second of film
(pick 1); (2) Learn > Tool changer: do the four tools show in the carousel's pockets and the spindle at a normal zoom?
(3) after a fresh install: Learn… → View → "Open it now" – does the hub open?

**Tested and measured:** the three helpers in the real app (`v0.2.297`, fresh settings folders `p_sanne`, `p_joost1`,
`p_joost2`, own homes `h_*`); the worker's repeats in Blender 5.2.3 as a module – row 1 (the "Three tools" set, the
Fusion program as written and with `G43 H2` moved up: 28.0 mm clash vs none), row 5 (the "Milling a slot" set: joints
Y / X / Z only, the cover clash 24.2 mm; the "Three tools" set with its covers: Y 0…105 mm, no cover clash); code read
for rows 1–5, 7, 8 and the Draft size; the core reader on the program (`Move.h` 1 up to line 32, 0 from line 34);
`coverage.py` on v0.2.297 (exit 0).

**Runs:** none – every push touches only `tasks/` and `TASKS.md`, with `[skip ci]`.

**Subagents:** three persona helpers (general-purpose, Opus · Medium), each with only its brief from
`tasks/0436/brief_template.md` (persona card Sanne or Joost, its jobs, its folders, the known rows in user words) and
openly made models of the repository's Learn window under their sample names, plus one invented program
(`Customer bracket.ngc`: a Fusion-style LinuxCNC program, T1 Ø10 face + circle pocket, T2 Ø6 G81 at 4 holes). None
read code or `app.log`; none wrote to the repository. Re-done by the worker after them: rows 1 and 5 repeated, rows
merged across helpers, the Draft-size row and the file-browser row moved to known, the hub stop numbers checked by
name (the hub's list counts chapters, not `tour.py`'s stop order).

**Open points:**
- Row 2 (the hang) is one sighting with a suspected cause – 0447's worker should repeat it on a fresh settings folder
  before changing `hub_progress.py`.
- The drawn-flex family is still untested by a persona (section 6, job A7b).
- The driver additions (own `HOME`, `real` verbs) live outside the repository; the later driver task should take them
  and note that `real` clicks do not reach the UI under event simulation.
- Leftover folders on this machine only (`/home/user/p_*`, `d_*`, `h_*`, `persona_tools`, `persona_files`) – nothing
  of them is in the repository.
