# 0483 – AI user tests, wave 3, block B7: lifting + IT (findings only)

**Who:** worker · **Status:** done – findings (4 Dec, on v0.2.340) · **Branch:** `task/0483-ai-user-tests-b7`
**Started by:** lead, 3 Dec 2026 23:4x (owner 23:4x: "B7–B9 now"; 0436's first-wave blocks after B1–B6) · **Model:** Opus · effort High (the block's worker); helpers as in the table below
**Area:** none in the app – findings only. Pushes touch only `tasks/0483-ai-user-tests-b7.md`, `tasks/0483/` and `TASKS.md`, each with `[skip ci]`. No version, no claim, no `[full run]`.
**Not:** any file outside `tasks/` – no code changes, also not to the driver in `tasks/0436/`.

## Do

Run **block B7 of 0436's first wave** exactly as 0436's report says: read its **"How to run"**, **"4. Rules that keep
findings real"**, **"6. Size and cost"** and **"7. Pilot"** (`tasks/0436-study-ai-user-tests.md`), the helper brief
`tasks/0436/brief_template.md`, the jobs in `tasks/0436/coverage.py` (`JOBS`; the tour passes = `TOUR_PASSES`) and the
driver `tasks/0436/drive.py` + `fr_drive.py` (copy them out of the repository as "How to run" step 3 says).

| helper | persona | jobs | model |
|---|---|---|---|
| 1 | Lifting planner (0436's L persona) | **L1 + L3** | Opus · Medium |
| 2 | Lifting planner | **L2** | Opus · Medium |
| 3 | IT / company admin (I persona) | **I1 + I3** | Sonnet · Medium |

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
- **Lifting:** the Lifting plans workspace as merged up to 0424 (0.2.325) and 0412's printed plan. **0458's gear
  builder is not built yet** (0479 G1 runs, its window is G2): a helper who looks for a lifting-gear builder writes it as
  "missing – planned (0458)", not as a new feature row. 0424's open point (the tour lift is red because the skid is set
  down 1.8 m from the IBC) is known.
- **I3 (after an update):** start on the tag before the newest one, then update in the app (Help > Updates) to the
  newest; write what What's new and the test tour showed.

## Done when

- [x] Report in this file in 0436's format (sections 1–8: In short, rows worst first, worked well, missing features,
      did they finish, coverage reached via `coverage.py`, method notes, **fix tasks grouped by lane** with model ·
      effort and the files running tasks hold – check `git branch -r` and TASKS.md)
- [x] Owner's picks box at the top; known rows counted, not repeated
- [x] Pictures for the worst rows in `tasks/0483/` (small crops); report copied to `main` (`tasks/`-only push,
      `[skip ci]`); TASKS.md row "done – findings"
- [x] Nothing outside `tasks/` changed on `main`

**Running beside it:** **0484** (B8) and **0485** (B9) – each its own session and machine, no shared files. Code tasks run beside; nothing
here touches their files.


---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Opus, effort High), 3–4 Dec 2026. Block B7 on the tag **`v0.2.340`**
(Ria's job 1 on **`v0.2.339`**, then the in-app update to 0.2.340), on the 4-core web machine (15 GB, no graphics card;
the real app under Xvfb, drawn by llvmpipe). Three helpers at once, each with its own settings folder and HOME.

**What changed:** nothing in the app. This report, the pictures in `tasks/0483/`, the TASKS.md row.

> **Owner's picks (missing features – choices, not fix tasks)**
> - **P1 Typing a load chart** (Ahmed L2, hurts 2): today "Enter the chart of your real crane…" only opens a file
>   window for a CSV; the format is only in the user guide. (a) a chart table in the app (boom-length columns × radius
>   rows, as on a data sheet); (b) "Save an empty chart (CSV for Excel)" + the format shown in the file window; (c) both.
> - **P2 Boom length in the plan** (Ahmed ×2): Hook to here / Above the load always take the shortest boom that
>   reaches. (a) a boom-length choice (the chart column) for the plan; (b) keep it, but name the boom length at every
>   step and at the worst moment on the sheet (that part is in fix L-F2 anyway); (c) both.
> - **P3 Crane form fields** (Ahmed L2): pad size, tail swing radius, and a line saying whether the crane's mass includes
>   the counterweight; which of "spread full" / "front to rear" is which.
> - **P4 Clearance kinds** (Ahmed L2): today one distance (default OSHA 3.05 m to power lines) for every obstacle, also
>   between two cranes' hook blocks. (a) separate machine-to-machine and load-to-structure distances; (b) only rename the
>   default's words; (c) leave it.
> - **P5 Sign-off boxes on the plan sheet** (Ahmed L1): Prepared by / Checked by / Approved by (today only Checked by).
> - **P6 See the data box before the video** (Ahmed L3; same as B4 P3, B5/B6 P5 – still asked): the box is a label and
>   is drawn only into the finished video; a 2–3 s sample or a picture with the labels would show it.
> - **P7 One name for the test tour** (Ria I3): What's new says "Make the tour", "0 new test models, 1 changed"; the
>   result is the "Learning hub"; Help has no "test tour". Pick one word for the admin.
> - **P8 Online access from the app** (Ria, hurts 2): Updates and Assets say "online access is off" but offer no switch;
>   (a) an "Allow online access" button there (Blender's preference, with the plain consequence); (b) the full path in
>   words only.
> - **P9 Progress while Update now runs** (Ria): the window freezes and is gone ~2 min; a small "Downloading… /
>   Installing… / Starting again" window (the helper's own) would reassure an admin.

### 1. In short (for the owner)

- **No crash, no lost work.** 5 jobs: 2 finished (own crane with its chart; the update), 2 partly (lift plan; team
  install), 1 not (the toolbox-talk video – 13 h on this processor).
- **Worst finding:** "Above the load" and then "Hang on the hook" left the **pump skid hanging in the ground**. You see
  only the pump tops in the view and the picture, and the plan PDF's side view draws the skid under the ground line. No
  warning anywhere (row 1, `tasks/0483/r1_*`; cause confirmed in the code). Ahmed: "I would not sign it."
- **Next:**
  - Hang refuses short slings without a word you can see (row 2).
  - The Lifting panel jumps under the mouse: a click landed on "Propose again" and wiped his check (row 3).
  - The plan sheet's words: no boom length per step, step counts that disagree, codes instead of names (row 6).
  - The learning projects still call themselves **"Test tour"** in saved projects, renders and the share's export
    folder (row 5) – after 0447 / 0450 merged.
- **What worked:** every capacity Ahmed checked against his own chart was right, including the conservative "next
  longer radius / boom" rule and the 14.8 t example. Also right: the leg forces, the shackle %, the ground pressure. The
  PDF has a title block and views to scale. Ria's team folders, export place and set-up file are clear ("Different from
  standard" with an undo each); they stayed after the update; Update now worked and What's new was readable.
- **Your PC:** whether a company PC behind a firewall shows Blender's red "Could not read asset listing 'Online
  Essentials'" (row 16); the Preferences window's close button (no window manager here).

### 2. Rows, worst first

Helpers: **H1** Ahmed (L1 + L3), **H2** Ahmed (L2), **H3** Ria (I1 + I3). "(code read)" = cause seen in the code of
v0.2.340 by the worker afterwards.

| # | who | job | what they did → what happened | what should happen | how often | smallest repeat case | kind | hurts | lane | proposed fix | where |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | H1 H2 | L1, L2 | Hook & capacity › **Above the load** (clearance 2,000 mm, legs 4,000 mm) → Rigging › **Hang on the hook**: the skid hangs ~0.3 m **below the ground** (panel "CoG … z −0.304 m"); view and render show only the pump tops (`r1_render_skid_in_ground.jpg`), the PDF side view draws it under the ground line (`r1_pdf_load_under_ground.png`, step 1 "Hook 2 860 mm"); no warning. H2: once hung, Above the load measures from the hanging load, so the hook only goes up (clearance 20 m → hook 27 m, then 15 m → "out of reach"); **Set down** left a 12 t container floating 27 m up | Above the load leaves room for the slings; hanging into the ground (or setting down in the air) is refused or warned, in the panel and on the sheet | H1 1 sequence seen in view, panel, render, PDF; H2 2 of 2 (hook) + 1 (set down) | Lifting sample → Above the load → Hang on the hook | wrong | 3 | Lifting | Above the load = load's resting top + rigging height + clearance; hang / set down check the load's lowest point against the ground and the surfaces under it; a red row on the sheet | `blender/lifting.py` `above_load` = CoG xy, `load_top + clearance` – no rigging height, measured where the load is now; `blender/lifting_rig.py` `hang` / `set_down`: no ground check (code read) |
| 2 | H2 H1 | L2, L1 | **Hang on the hook** with 3,000 mm legs on the 20 ft container: nothing happened, no message; 5,000 mm worked. H1: Hang before the hook was over the load made the load jump to the crane's hook (9.99 m, boom flat, "outside the chart") | Say why in the Rigging box ("legs too short for the lift points' spread"); hang only once the hook is over the load, or say so | H2 2 of 2, H1 1 | Lifting sample → Load: Use selected parts → Find lift points → Hang on the hook | wrong / friction | 2 | Lifting | The refusal (and every Lifting message) next to the button that caused it; "How it works" lists Hook before Rigging | `ops_lifting_rig.py` `FRESING_OT_lifting_hang` reports to the status bar and `plan.message`, which `ui_lifting.py` draws at the **top** of 8 Lifting plan, out of sight; `steps(...)` lists Rigging (3) before Hook & capacity (4) (code read) |
| 3 | H2 H1 | L2, L1 | After Above the load / Hang / Check / Propose the side panel grows or scrolls, the next click lands elsewhere: his number into the timeline's End (12000), a click meant for Set-down point pressed **Propose again** (his check results gone), a click folded Rigging | Rows under the mouse stay put ("the panel stays still") | H2 3 times | Hook & capacity › Above the load → click Clearance where it was | friction | 2 | Lifting | Result lines on rows that are always there; Propose again asks when it throws a check away | `blender/ui_lifting.py` |
| 4 | H1 | L1 | Set-down point… → click the ground: the only sign is a status line that fades; no marker in the view (2 of 2). First proposed path: "0.00 m: the rigging … to CONTAINER SHELL"; the magnifier showed the skid ~10 m from it (1 of 1, not repeated) | A marker where it goes down; the right object and distance | 2 of 2 / 1 of 1 | Set-down point… → click | friction | 1 | Lifting | A drawn set-down marker; the second part: repeat first | `blender/lifting_path.py`, `lifting_zones.py` |
| 5 | H1 H2 H3 | L1, L2, I3 | **Known (0440 row 16, 0441 row 8, 0455 rows 5–6 → 0450 in 0.2.335, 0447 in 0.2.337) – still happens on v0.2.340**: his saved "Pump skid lift" still shows "Learning hub stops … Go: 62. Lifting: a crane placed", cameras "Tour lifting …", the picture `Pump_skid_lift_Tour_lifting_960x540_draft.png`; Save As proposes `…/Test tour/Test tour 0.2.340 files` and "Lifting plan (1)"; the chart's CSV file window opens there with the name "Lifting plan, crane from numbers.blend"; Ria's render landed in the share as `Exports/Test tour 0.2.340/Test_tour_0.2.340_View_….png` | A learning project saved under one's own name is his; files and folders get his names | 3 helpers | Learn › Lifting plan View → File › Save As | words / friction | 2 | Learning hub | One rename of the hub's project names (cameras, saved scenes, export folder) when saved elsewhere; file windows start in Documents | `blender/tour.py` names, `ops_tour.py`; the chart's file window `ops_lifting*.py` |
| 6 | H1 H2 | L1, L2 | **Plan sheet (PDF) words**: header "Chart SAMPLE – 360°, boom 10.8 m" while the worst moment used 8.62 t at 12 m (another boom); no boom length per step; clearance "–" on every step; "Frame 974.0"; panel "9 steps (21 joint moves)", page 1 "4 steps", pages "Step 1 of 5"; rigging "CH8-4L-13, SH-4" (panel "Shackle 8.5 t", "C3 / C4"); labels overlap in the plan view; the PDF title "Lift plan Œ Pump skid" (broken dash) | Each step and the worst moment name boom length and chart row; one step count; the measured clearance; names as in the panel; whole frames | always | Any plan → Plan sheet (PDF)… | words | 2 | Lifting (sheet) | Sheet text fixes; the title written as Unicode | `blender/lifting_zones.py` `plan_sheet`, `blender/lifting_plan.py` (PDF metadata) |
| 7 | H2 | L2 | The red **"SAMPLE – not for real lifts… Enter the chart of your real crane"** stayed after his own crane with his chart was active; went only when he removed the sample AT-100 | Name the crane it is about | 1 of 1, confirmed (code read) | Sample + own crane placed → 8 Lifting plan | words | 2 | Lifting | "The AT-100 in this plan is a SAMPLE …" | `ui_lifting.py` `_sample_line` shows when **any** crane is a sample |
| 8 | H1 | L1 | Sling "Chain 4-leg 5.3 t": on a tag that is the set's WLL, here it is per leg (only the tooltip says) | "Chain 4-leg, 5.3 t per leg" | always | Rigging › Sling | words | 2 | Lifting | Label text | `ui_lifting.py` / gear names |
| 9 | H2 | L2 | Clearance between his hook block and the sample crane's hook block judged with "3.05 m needed – OSHA … from power lines" | A machine-to-machine distance named so (pick P4) | 1, confirmed (code read) | Two cranes → Check along the path | words | 1 | Lifting | Words now; P4 later | `core/lifting_zones.py` `REQUIRED_DEFAULT` / `REQUIRED_SOURCE` for every obstacle |
| 10 | H2 | L2 | Make a crane: Name stayed "My AT-40" after Start from → AT-100; the new YC-60 said "The hoist rope is one piece (placed before rope reeving came)", the Reeve tooltip spoke of "8 falls … on the AT-100" | Name follows the class; a new crane is reeved; texts name the selected crane | 1 each | Make a crane… → Start from AT-100; Place now… | words | 1 | Lifting | Texts | `ui_lifting_make.py`, `ops_lifting_make.py` |
| 11 | H1 H2 | L1, L2 | Cut-off texts: "Changed since it w…long the path again.", "Clearance nee…", "Counterweight behind the slew a…", saved scene "Lifting: H…rane use"; status bar "crane use 41 %", panel 42 % | Whole text; one rounding | several | Change the mat after a check | words | 1 | Lifting | Wrap / shorter words | `ui_lifting.py` |
| 12 | H1 | L3 | Ticked **Lift data box** (tooltip "in renders and videos"): no box in the Draft picture, the time-test frames or the queued frames; the whole video ~13.6 h here. Timeline End = 2 was ignored by the queue ("Frame 3 of 1166") | The tooltip says "in the finished video"; a sample (P6) | 3 of 3 outputs | Tick → Make › Picture | words (+ known B4 P3, B5/B6 P5) | 2 | Lifting / Animation | Tooltip text now | `props.py` `data_box` description; labels drawn by `video.build_sequence` |
| 13 | H1 | L3 | Time test (2 frames) in the Animation window: nothing changed there; the second press showed it running in 7 Render queue | **Known (0440 row 5 → 0445 in 0.2.322) – still happens** | 2 of 2 | Make › Animation › Time test | friction | 1 | Render queue | Say where it went, in the window clicked | `ops_make.py` / `queue.py` |
| 14 | H3 | I1 | **PC check (Quick)** from Fresing › Tools and checks: the app showed only a fading status line; the Desktop report read "Still running… DID NOT FINISH" (she read it at 1 min and believed it stopped at "Short EEVEE video … running"); a second Start said "**Not done – the reason is at the bottom of the main window**" – nothing there; she cancelled once. It did finish: 5 OK, 2 failed, 300 s (the EEVEE line 298 s on the shared CPU; "about 3 minutes" promised) | A visible "PC check running – step 7 of 7, n min" until the report opens; a refusal said in the window | 3 of 3 starts (her reading), cause confirmed (worker: app's own lines + report) | PC check… › Quick › Start, then Start again | friction / words | 2 | PC check / function windows | A small progress line (top bar or the window) while it runs; form windows show the operator's message themselves | `pccheck/ops.py` (`"A PC check is still running"` as a status report), `blender/form_window.py` ~461 |
| 15 | H3 | I1 | The PC check on a PC with no graphics card: "Graphics card found" and "Still on the graphics card" red FAILED with "Update the NVIDIA driver (535 or newer)", while the same report says the PC has no graphics card | "No graphics card – skipped (renders on the processor)" | 3 of 3 | PC check on a PC without NVIDIA | words | 1 | PC check | Skip with words when `pc.gpu` found none | `pccheck/runner.py` `need_gpu` |
| 16 | H3 | I1, I3 | Updates and Assets: "online access is off" – no switch; the Check now tooltip cut off "…in Full…"; she found Full access › Preferences › System › Network herself. After switching it on: Blender's red "Could not read asset listing 'Online Essentials', see Info Editor" at every start (Blender's own remote library; this machine's network) | A button / the full path (P8); the red line on a firewalled company PC: **your PC / a company PC** | 1 + 3 of 3 starts | Settings › Updates | friction / words | 2 | Settings / updates | P8; the tooltip whole | `blender/updates.py`, `ui_settings.py` |
| 17 | H3 | I3 | After the update's restart three things at once: splash, "Work that was never saved, from 23:03 – Open the backup / Cancel", the red asset line; with "Make the tour" the hub's progress box over the backup question. The "Updated to 0.2.340" fold pushes the left panel down; Show me waited at "Next in the Lesson panel", under it | One question at a time; the update note folds | 3 of 3 starts | Update now → restart | friction | 1 | Start / backups | Order the start-up boxes | `welcome.py`, backups start check, `ui_left.py` |
| 18 | H3 | I1 | Set-up step 4 "Where renders go" offers only the two built-ins (a team folder only in Settings › Exports); "Save as a set-up file…" saved without a "Saved to …" (file mode `-rw-------`, perhaps the machine's umask); Settings window narrow, paths cut ("…/Templ…") | A "Choose a folder…" in step 4; "Saved to …"; whole paths as tooltips | 1 each | Set-up step 4; Settings › Locations › Save as a set-up file… | friction | 1 | Settings / first start | Small texts and one choice | `first_setup.py`, `ops_locations.py`, `ui_settings.py` |
| 19 | H2 | L2 | First-start set-up step 2: ticking Lifting plans said "The Learning hub opens on its chapter Motion"; the hub suggested Motion stops | Its lifting chapter | 1 | Set-up › 2 Your work › Lifting plans | words | 1 | First start / hub | Map the family to its chapter | `first_setup.py` |
| 20 | H1 | L1 | Load Source "Estimate" with Contingency 1.00 gets no hint (the tooltip says up to 1.3); saving made `Backups/` and `.blend1` in his Documents; the PDF written to Documents/Renders without asking, "Open the PDF" opened it twice | A hint; extra files in a sub-folder | 1 each | Load panel; File › Save ×2 | words / friction | 1 | Lifting / project files | Small | `ui_lifting.py`; backups place |

**Seen once, not kept as rows (no crash, not repeated):** H1 – "the worst clearance changes with the limit" (3,050 mm:
1.07 m at frame 391; 1,000 mm: 0.79 m at frame 925): **worker's repeat** on his saved project in a background Blender,
quick search and frame-by-frame reference at 1.0 m and 3.05 m: **1.07 m at frame 411.75 all four times** – his two
checks ran on two different proposed paths. H1 – the load slewed over / into the crane's cab is not flagged ("the crane
itself not counted"). H2 – removing the sample AT-100 left its four mats (perhaps scenery).

**Known, counted:** turning the view under the floor (0457 row 8) – H1 2×; a menu opening behind an output window
(0455 row 9) – H1 1×, H3 1× (Blender's Preferences window, no close button without a window manager). The render-stop,
Draft-size, set-up Next and Import-STEP-folder rows did **not** come back (H1: Draft 960 × 540 right, "Stop after this
frame" at once; H3: Import STEP… opened the share's STEP folder).

### 3. What worked well

- **Ahmed (L1, L3):**
  - The "Planning aid only" text, the SAMPLE marks and "I understand".
  - Every number he checked was right: gross load 6.60 + 0.08 + 0.45 = 7.13 t; the legs' vertical parts add up to the
    load; plan leg load = 3.3 t / cos, conservatively taken as "two legs carry"; shackle % against 4.75 t; crane use
    7.13 / 8.62 = 83 % at the next longer radius row; outrigger 20.1 t on a 1.44 m mat = 95 kPa.
  - "Changed since it was checked" warns of stale results; the magnifier jumps to the worst moment; "In words" reads
    like a lift plan.
  - The PDF: 7 pages, title block, plan and side views to scale, pad table.
  - Draft picture 960 × 540 as said; "Stop after this frame" at once; the time test gave per-frame and total time.
- **Ahmed (L2):**
  - The plan reads **his** chart exactly: 24.6 m boom at 11.53 m → "Chart row 12 m (next longer radius), 14.80 t".
    Also 13.60 / 7.70 / 11.90 / 6.50 / 30.40 t at other spots, and "outside the chart (its longest radius is 8 m)" for
    the 10.2 m boom.
  - After the CSV: "chart entered. The SAMPLE mark is off".
  - Make a crane: a clear form, ranges in the tooltips; "YC-60 crane is in your library (5.5 s)".
  - Ground pressure 176 kPa on 1.2 m mats, 113 kPa on 1.5 m; Edit › Undo History saved him.
- **Ria (I1):**
  - The set-up's "Your PC" step: plain words on no graphics card, cores, memory.
  - "Add my STEP models folder…" put the share first, and Import STEP… opened it.
  - Settings › Locations "Different from standard" lists every change with its own undo.
  - Exports "Team exports · Mine, default".
  - The set-up file window (Name, Level Company, ticks).
  - About: version, GPL, "works offline", "Using it in a company".
  - The PC check report compares with the last run (−27 % import).
- **Ria (I3):**
  - The update notice gives the size and time ("93 MB, about a minute") and its What's new fold.
  - Update now worked; "Updated to 0.2.340 … Everything else is as it was" was true: folders, exports and set-up file
    were kept.
  - Make the tour: "Only the new and changed" (Crane, 4 s) or the whole tour (61 projects, ~4 min) with an honest
    progress box and Hide / Stop.
  - Render this view's new settings window (0467) put the file on the team share at the Draft size it showed.

### 4. Missing features (in their words)

Each is in the Owner's picks box above.

- "Let me type the chart into a table like the data sheet, or give me an Excel template." (Ahmed L2)
- "Let me pick the boom length myself." (Ahmed ×2)
- "Pad size, tail swing, and 'is the counterweight in the 36 t?' must be in the crane form." (Ahmed L2)
- "A separate clearance between machines, not the power-line rule." (Ahmed L2)
- "Prepared by / Approved by boxes." (Ahmed L1)
- "Let me render just the first 3 seconds, and show me the data box before I wait 13 hours." (Ahmed L3)
- "Mark where I set the load down." (row 4)
- "Warn me when the load swings over the cab." (seen once)
- "Show me the PC check live with a verdict at the end." (row 14)
- "Progress while the update installs." (Ria)
- "One clear test tour." (Ria)
- "A Projects folder on the share" – no kind for it in Locations. (Ria)
- "Point the update address at our own network folder" – the field is shown but not editable. (Ria)

### 5. Did they finish?

| job | result | file | verdict |
|---|---|---|---|
| L1 lift plan + print | **partly** – plan and PDF made, but the skid hangs in the ground on it (row 1); sample chart | `h_ahmed1/Documents/Pump skid lift.blend` (1.08 MB); `…/Renders/Pump skid lift – lift plan.pdf` (670 KB, 7 A4 pages) | "I would not sign it – the skid is under the ground, the chart is a sample, no Approved-by box." |
| L3 toolbox-talk video | **no** – 13 h 35 min left at Draft on this processor; 4 frames, no data box in them | `…/Renders/Pump_skid_lift_Lift_Pump_skid_960x540_draft_…/` (4 PNG) | "13 hours and I can't even see the box first." |
| L2 own crane + chart | **yes, with effort** – the CSV format found in the guide | `h_ahmed2/Documents/YC-60 lift plan.blend` (1.07 MB), `…/Renders/YC-60 lift plan – lift plan.pdf` (99 KB, 6 pages), the crane in `Library/Lifting equipment/YC-60 crane/` | "The numbers are right and conservative – I trust the check. I need a chart table and control over the boom length before daily use." |
| I1 team install | **partly** – folders, export place, set-up file `/root/share/Our set-up.frsetup` (388 B); the PC check misread as hung (row 14); no assets pack (online off, no pack here) | – | "Good setup screens, but the check that should reassure me looks like it hangs." |
| I3 after an update | **yes** (third try, see method notes) – updated 0.2.339 → 0.2.340 in the app, What's new read, settings kept, the tour made, Render this view tried | `/root/share/Exports/Test tour 0.2.340/…png` (244 KB) | "The update was easy. The only worry is the window that vanishes for two minutes and the strange error afterwards." |

### 6. Coverage reached

`coverage.py` on **v0.2.340: exit 1** – 243 functions; **8 are reached by no job** (new since 0436):
`help.save_in_use`, `import.leave_out`, `import.settings`, `lifting.drawings` (DXF), `lifting.outlines`,
`looks.use_new`, `panel.client_unlock`, `settings.assets_update`. They need jobs before the next wave (the lead's
`coverage.py` update). Sets: 59 of 61 used by a job (`leave_out`, `painted` only in the tour passes).

| job | planned and used | planned, not used |
|---|---|---|
| L1 | lifting.first_use, load, cog, hook, rig, hang, path, clearance, sheet | place (the sample had its crane), setup, reeve, zones |
| L2 | lifting.make, chart_entry, place, path, help.windows (+ reeve, hang, sheet) | crane_setup |
| L3 | lifting.data_box, queue.video, path | animation.build (the proposal built it) |
| I1 | help.first_setup, settings, settings.locations, exports, assets, graphics, help.pc_check, tools, about, windows, updates | panel.own_workspaces, usage.profiles, help.fr_mark |
| I3 | help.whats_new, updates, tour, help.welcome (splash), learn (Show me), help.settings, help.blender_all (job 1), panel.essentials (seen) | panel.families, more_workspaces, task_workspaces, help.demo_kits, help.demo, learn.fresing_projects, help.blender_editors, help.quiet_menus, help.pc_check after the update |

**Into the next wave:** lifting.zones / setup / crane_setup / drawings / outlines, panel.own_workspaces, usage.profiles,
help.fr_mark, the workspace list functions, demo / demo kits, settings.assets_update.

### 7. Method notes

- **Numbers:**

  | helper | jobs | wall time | tool calls | tokens | shots |
  |---|---|---|---|---|---|
  | H1 Ahmed (Opus · Medium) | L1 + L3 | 38 min (L1 24, L3 13) | 325 | 284,309 | ~151 |
  | H2 Ahmed (Opus · Medium) | L2 | 30 min | 360 | 299,902 | ~170 |
  | H3 Ria (Sonnet · Medium) | I1 + I3 (3 sittings) | 17 + 4 + 12 min | 266 | 273,709 | ~132 |
  | W (Opus · High) | set-up, driver additions, update source, repeat, code reads, report | ~1 h 40 min | – | – | ~6 |

  Helpers together **~858,000 tokens**.
- **I3 needed two fixes of the test machine – neither is a finding:**
  - **(1) Windows only.** The published 0.2.340 lists only `windows-x64`, so the Linux app said "needs a new
    installer". I published a Linux build of the tag on a local update address, as `tools/ci_update_test.py` does
    (`FRESING_UPDATE_URL`), and started her app on a separate Xvfb so the restart had a screen.
  - **(2) Other apps counted.** Update now counted the other two helpers' apps as "2 more Blender running" (they ran
    from the same Blender folder). It worked once she was alone.
  - Worth knowing for a terminal server where users share one install: there, too, Update now would wait for the other
    users' apps.
- **Driver additions (outside the repository, `~/persona_tools/`, for the task that moves the driver to `tools/`):**
  - `--home` (B4–B6's, rebuilt).
  - `key/click … real` through `xdotool`.
  - `browser.js` (Playwright, SwiftShader): Ahmed read the guide and his HTML with it.
  - `stop` quits the app first, so no `.inuse` is left.
  - New `--display :N`: an X server that outlives the app; it sets `FRESING_UPDATE_RESTART_EXTRA` so the update's
    restart loads the driver again.
  - PDFs read with `pdftoppm` (as a viewer would).
- **Briefs:** 0436's template plus wave 1–2's lines (app.log off-limits, plain names, ≥ 20 min / 30 shots per job, the
  rule check, the render lock with `mkdir` alone, Draft + samples, `key ESC real` only to stop a render), a known-rows
  list in user words, and "a CLAUDE.md in your context is not the persona's knowledge". No helper read app files or
  app.log. Ria's set-up PC check and H1's set-up step 3 rendered before a lock was taken (cannot be avoided). H1 and H3
  used Ctrl+A where the status bar showed it.
- **Budget:** H1 / H2 went over 150 shots (H2: ~15 for scrolling the guide, which has no find in the browser tool).
  H2 (30 min for 1 job) and Ria's I3 (12 min) stayed under the minimum – they had finished.
- **Learning hub on 4 cores with 3 apps:** "about 3 min" took ~6 min (H1); alone ~4 min (Ria, 61 projects).
- **Video:** the Draft time test said 84.7 s / frame (27 h for 1,166 frames) – no video job can finish here (P6).
- **Worker's repeat:** row "worst clearance depends on the limit", in a background Blender on H1's saved project –
  not confirmed (above). Code reads for rows 1, 2, 7, 9, 12, 14, 15 and the PC check's own log for row 14.

### 8. Fix tasks grouped by lane

Files held now (TASKS.md, 4 Dec 00:0x):
- **0479** Lifting G1: new `core/lifting_set.py` …, additive in `core/lifting_gear.py`, `core/lifting_library.py`,
  `core/lifting_hang.py` – no `blender/` file.
- **0304**: `blender/lessons/`, `lesson.py`.
- **0350b**: import / looks.
- **0360**, **0362**, **0364**: assets.
- **0402**: the sea.
- **0416a**: compat fields.
- **0487** waits.

Lifting is one lane: L-F1 and L-F2 run one after the other, after 0479 (and 0458's G2 if the lead puts it first).

| F | rows | lane | files | when | model · effort |
|---|---|---|---|---|---|
| **L-F1** the load stays out of the ground; messages where you click | 1, 2, 3, 4 (marker), 7, 8, 10, 11, 12 (tooltip), 20 (hint) | Lifting | `blender/lifting.py` (`above_load`), `lifting_rig.py` (`hang`, `set_down`), `ops_lifting_rig.py`, `ops_lifting.py`, `ui_lifting.py`, `ui_lifting_make.py`, `ops_lifting_make.py`, `props.py` (`data_box` text), a PC-check / tour check that the hung load is above the ground; `core/lifting_hang.py` only if needed (after 0479) | **after 0479** | Opus · Medium (the rigging height and the ground / surface test) |
| **L-F2** plan sheet words | 6, 9 | Lifting (sheet) | `blender/lifting_zones.py` (`plan_sheet`, words), `blender/lifting_plan.py` (PDF title), `core/lifting_zones.py` (`REQUIRED_SOURCE` words) | after L-F1 | Sonnet · Medium |
| **H-F3** learning projects stop being "Test tour" | 5 | Learning hub | `blender/tour.py` (names when saved elsewhere, export folder), `ops_tour.py`; the chart file window's start folder (`ops_lifting*.py` – give that line to L-F1 instead if it runs first) | after 0304 if it touches `tour.py`, else now | Sonnet · Medium |
| **P-F4** PC check while it runs; no-card lines | 14, 15 | PC check / function windows | `pccheck/ops.py`, `pccheck/runner.py` (`need_gpu`), `blender/form_window.py` (the refusal shown in the window) | now | Sonnet · Medium |
| **U-F5** updates and settings words | 16 (tooltip), 17, 18, 19 | Settings / start | `blender/updates.py` (the tooltip), `ui_settings.py`, `ops_locations.py`, `first_setup.py`, `welcome.py` (start boxes one at a time) | now (none held) | Sonnet · Medium |
| – | 13 | Render queue | `ops_make.py` / `queue.py`: into that lane's next task | – | Sonnet · Low |
| – | P1–P9 | – | owner's picks | – | – |
| – | 16 (the red asset line) | – | your PC / a company PC behind a firewall first | – | – |

**Tested and measured:**
- Three persona helpers in the real app: v0.2.340 for Ahmed, v0.2.339 → 0.2.340 for Ria. 5 jobs, ~121 helper
  minutes, ~450 shots, ~858,000 tokens.
- W's repeat of the clearance row on H1's project (a background Blender with his settings folder, `lifting_path.check`
  at 1.0 / 3.05 m, quick and reference): not confirmed.
- PDF text and side view read with `pdftotext` / `pdftoppm`.
- Code reads for rows 1, 2, 7, 9, 12, 14, 15.
- The PC check's own lines for row 14.
- `coverage.py` on v0.2.340: exit 1, 8 functions in no job.

**Runs:** none – every push touches only `tasks/` and `TASKS.md`, with `[skip ci]`.

**Subagents:**
- Three persona helpers (general-purpose): two Opus · Medium (Ahmed), one Sonnet · Medium (Ria, resumed twice for I3
  after the test machine was fixed). Each had only its brief. None read code or wrote to the repository.
- Re-done after them: the clearance row repeated by W (withdrawn); Ria's "PC check stops" re-read from the report
  (it finished, row 14 rewritten as friction); her update blocks moved to method notes.

**Open points / follow-up tasks:** L-F1, L-F2, H-F3, P-F4, U-F5 above; owner's picks P1–P9; `coverage.py` needs jobs for
the 8 new functions; the driver additions (`--display`, the update restart) go with the driver's move to `tools/`.
Branch: `task/0483-ai-user-tests-b7` (the same commits are on `main`) – it can be deleted once read.

**Owner's check:** row 16's red "Online Essentials" line on a PC behind a company firewall; nothing else needs your PC
before the fixes.
