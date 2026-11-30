# 0441 – AI user tests, wave 1, block B3: CAD engineer (findings only)

**Who:** worker · **Status:** done – findings · **Branch:** `task/0441-ai-user-tests-b3`
**Started by:** lead, 30 Nov 2026 (owner 07:4x: "AI user-test wave 1"; method = study 0436) · **Model:** Opus · effort
High (the block's worker); helpers as in the table below
**Area:** none in the app – findings only. Pushes touch only `tasks/0441-ai-user-tests-b3.md`, `tasks/0441/` and
`TASKS.md`, each with `[skip ci]`. No version, no claim, no `[full run]`.

## Do

Run **block B3 of 0436's first wave** exactly as 0436's report says: read its **"How to run"**, **"4. Rules that keep
findings real"**, **"6. Size and cost"** and **"7. Pilot"** (`tasks/0436-study-ai-user-tests.md`), the helper brief
`tasks/0436/brief_template.md`, the jobs in `tasks/0436/coverage.py` (`JOBS`) and the driver `tasks/0436/drive.py` +
`fr_drive.py` (copy them out of the repository as "How to run" step 3 says).

| helper | persona | jobs | model |
|---|---|---|---|
| 1 | CAD engineer (Inventor every day, new to rendering, knows no Blender) | **E1 + E6** | Opus · Medium |
| 2 | CAD engineer | **E2 + E5** | Opus · Medium |
| 3 | CAD engineer | **E3 + E4** | Opus · Medium |

- **Version:** the newest `v0.2.*` tag when you start (`git tag -l 'v0.2.*' | sort -V | tail -1`) – name it in the
  report.
- **Helpers' files:** only invented / openly licensed models from the repository, under plain names ("my Inventor
  assembly" = an invented test model; revision B = its second revision as the update tests use; the weldments = the
  repository's invented weld test models; E6's OBJ = a repository mesh). **Never the owner's STEPs** (the 0323 / 0340 /
  0370 STEPs are attach-only and not in the repository), never the Fresing 400 or a model of its size class, never the
  private vessel's equipment.
- **Painted / bare / partly painted import is 0340's** (starts today): note what E1 / E3 meet with paint, but leave
  the fix to 0340 (put such rows under lane "Looks / import – 0340").
- At most 3 helpers at once, never two Final renders at once; the budget per helper as 0436 section 6.
- Missing features go to an **Owner's picks** box at the top of the report (as 0411); they are not fix tasks.

## Done when

- [x] Report in this file in 0436's format (sections 1–8: In short, rows worst first, worked well, missing features,
      did they finish, coverage reached via `coverage.py`, method notes, **fix tasks grouped by lane** with model ·
      effort and the files running tasks hold)
- [x] Pictures for the worst rows in `tasks/0441/` (small crops); TASKS.md row "done – findings"

**Running beside it:** **0439** (B1 newcomers) and **0440** (B2 sales) – each its own session and machine, no shared
files. Code tasks of the 30 Nov wave run beside; nothing here touches their files.

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Opus, effort High), 30 Nov 2026, 06:50–07:35. Version **`v0.2.295`** (the
newest `v0.2.*` tag at the start), on the 4-core web machine (15 GB, no graphics card; the real app under xvfb, drawn
through llvmpipe). Driver and brief from 0436 (`tasks/0436/`), copied out as "How to run" says.

> **Owner's picks (missing features – they are not fix tasks by themselves)**
> 1. **"Copy this crane next to it, 4 m to the side" – one button** (E6; a second import lands exactly on the first).
> 2. **Zoom where the mouse points, as in a CAD program** (E5, 3+ times; Blender's "Zoom to Mouse Position" is off
>    and the app does not set it).
> 3. **Assembly instructions as numbered step pictures / a PDF with the part list** (E4: "I only found a video and
>    one exploded pose").
> 4. **Show the model's source file / revision and let me rename it** (E1: after the update nothing says "rev B";
>    the model is called after the STEP's root, `TEST.CRANE`, twice).
> 5. **How long a picture takes, before I start – in minutes – and stop it** (E3; the pilot asked the same).
> 6. **Couple a track to my drive motor or a cable joint, not a made-up speed joint** (E5).
> 7. **The weld list as a semicolon CSV for a Dutch Excel** (E3, suspected need).
> 8. **The CNC set-up window only when I want it** (E5: "don't make me finish a CNC wizard I don't need").

### 1. In short (for the owner)

- **Three CAD-engineer helpers ("Pieter", Inventor every day, no Blender) did all 6 jobs in the real app:** E1 and E6
  yes, E5 yes for what was asked, E2, E3 and E4 partly. **72 minutes of helper time, ~450 screenshots, 0 crashes.**
- **One lost-work row:** in the Learn window, **View** throws away an unsaved project **without asking** – Show me,
  Build it yourself and Open a copy do ask (row 1, confirmed in the code).
- **The worst three frictions:**
  - **The crane lesson turns the boom down through the base** when Pieter made the boom's joint himself and then let
    the lesson go on: the lesson accepts a joint pointing either way, then gives +35° (row 2, 2 of 2, cause confirmed
    in the code – the pilot's row 1 in another form).
  - **The Set-up window cannot be closed from inside the app:** its own "Close" exists in the code but no button
    shows it; "Done" leaves it open. On this screen (no title bars) it also covered the File / Fresing menus (row 3,
    3 of 3; your PC has the window's X – please check).
  - **A STEP folder added in the first-start set-up is not where Import STEP… opens:** it goes after the empty
    ready-made folder (row 4, confirmed in the code).
- **What worked:** update to revision B ("19 parts kept, 1 new, 1 missing", work kept), the supplier's GLB and its
  update, the model tree matching Inventor's, the RAL picker, the Place panel in mm, welds picked click by click with
  ISO 2553 symbols and a weld list / CSV, the Inventor weld beads read as 6 welds, the 3D page for the customer
  (3.4 s), the clash check ("1 clash … deepest 6.0 mm"), the assembly sequence, way covers ("5 sections · 125 mm
  each") and a whole belt in ~6 clicks.
- **Only your PC can check:** stopping a running render with ✕ / Esc (it did not stop here, but plain Blender here
  does not stop either – a test-machine limit, method note 2), the Set-up window's X, and the "first click only
  focuses" in file windows (method note 1).

### 2. Rows, worst first

Helpers filled up to "hurts"; lane, fix and "where" are the worker's, after the jobs ("(code read)"). Rows two helpers
or the pilot met are merged. Rows seen once with hurts ≤ 2 and no code confirmation are at the end ("seen once").

| # | who | job | what Pieter did → what happened | what should happen | how often | smallest repeat case | kind | hurts | lane | proposed fix | where |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | E2 | E2 | Finished the crane lesson ("Save it to keep it"), then Learn… → Cylinder **View** → his lesson project was replaced, no question. Show me / Build it yourself from Learn did ask "changes are lost" | Ask before an unsaved project is thrown away – every button | 1 of 1, cause confirmed (code read) | Change anything in a project → Fresing > Learn… → any set's View | lost work | 2 | Learning | `invoke` with the same `is_dirty` question as `learn_lesson` / `learn_start` / `learn_project` | `blender/ops_learning.py` `FRESING_OT_learn_view` has no `invoke` and calls `wm.open_mainfile` (code read) |
| 2 | E2 (+ pilot row 1) | E2 | Crane lesson, Build it yourself: clicked BOOM.PIN himself → Do it for me / "Go on as Show me" → Build & play: the boom turned **down** through the base plate and below the floor; in pure Show me and View it goes up. Picture `tasks/0441/r2_boom_down.png` (left Show me, right his) | The lesson checks the arrow's direction (or flips it) before the 35° step | 2 of 2, cause confirmed (code read) | Learn → Crane → Build it yourself → step "The boom turns" → Add rotate joint → click BOOM.PIN → Do it for me → Go on as Show me → Build & play | wrong | 2 | Learning (lessons) | `done` only when the joint's +angle lifts the boom (or the step flips it, as the "more" text tells the user to); the step's angle follows the joint's sign | `blender/lessons/crane.py`: step `joints.rotate` `done` = any ROTATE joint on BOOM.ASM; `_step` sets `to_angle = +35°` whatever the arrow (code read) |
| 3 | E2 | E5 | CNC mill: Set-up window… → the window stayed over the main window's top left; File and Fresing menus opened **under** it (`tasks/0441/r3_setup_window_over_menu.png`); "Done" said "Still open in 'Set up a CNC mill': Spindle…" and stayed; no close button. Got out with File + N (keyboard) | A Close in the window; Done closes it when all is done | 3 of 3 | Import Gantry.step → Set-up window… → File | friction (no way out here) | 3 here | Set-up window | Draw "Close the Set-up window" in the window (bottom row next to Done); Done closes when every step is done. Owner's PC: the title bar's X, and do menus open over it? | `blender/ops_setup.py` `FRESING_OT_setup_close` is registered but drawn nowhere (code read); `ui_setup.py` |
| 4 | E1 | E6 | First-start set-up step 4: Add my STEP models folder… → the share. Import STEP… still opened the empty `Documents/Fresing Render/Library/STEP models` ("No items", `tasks/0441/r4_import_opens_empty_folder.png`); only after Settings > Locations > ▲ on the share row did it open the share. "Import STEP… opens in the first one" is said only on that page | A folder the user adds in the set-up goes first (or the set-up asks which opens first) | 1 of 1 + re-checked after ▲, cause confirmed (code read) | Fresh settings → set-up step 4 → Add my STEP models folder… → finish → File > Import STEP… | wrong | 2 | Locations / first start | The set-up's Add puts the folder first (or above the ready-made one while that one is empty) | `core/locations._add_mine` appends; the ready-made Library folder is first; `blender/first_setup.py` 571 (code read) |
| 5 | E2 (+ pilot rows 1, 6) | E2 | Crane lesson: the lesson card sits over the pin it asks for (10+ hovers, turning the view); "click along the boom" – every face he reached gave an axis across the boom; he gave up and pressed Do it for me | The card moves off the part; the text says which face (the boom's end) or a long face gives "along" | 2 of 2 | Learn → Crane → Build it yourself → steps 3 and 4 | friction / words | 2 | Learning (lessons) | With row 2: say the face, keep the card off `parts` | `blender/lesson.py` `place_card`, `lessons/crane.py` step texts |
| 6 | E1, E3 (+ pilot row 9) | E1, E3 | First-start set-up said "New projects start in: All functions", but the project already open stayed in Essentials (no welds, no animation) until File > New project | The open, empty project follows the choice | 2 helpers + pilot | Fresh start → set-up step 2: tick 2–3 kinds → Close → Workspace still Essentials | wrong | 1 | Start / workspaces | When the open project is the untouched start project, switch it too | `blender/first_setup.py` `apply_work` sets only `prefs.default_workspace` (code read) |
| 7 | E1, E2, E3 | all | Developer words in lists: every tree row's tooltip "tree_index / Select List Item."; "groups_index", "rows_index"; right-click on a tree row opens Blender's raw menu (Insert Keyframe, Add Driver…, "tree_index"); Undo History lists tooltip sentences and "Select List Item" | Plain words; the app's own right-click (Hide, Zoom to it…) or none | 2 of 2 (E1) + 2 helpers | 2 Structure → hover a row / right-click it | words | 2 | Words / UI lists | A `name` + `description` for every list index property; outside Full access the button menu on a list row = the app's menu | `blender/props.py`: 36 `*_index: IntProperty(default=0)` without name / description (code read); `UI_MT_button_context_menu` is not quieted (only learning appends to it) |
| 8 | E2, E3 (+ pilot row 11) | E2, E4 | The Learning hub panel shows the test tour's words to a learner: "pick a stop, press Go… OK or Problem", "0 stops of 131 marked", Note…, Copy results | Learners see View / Next; the test words only in a test tour | 2 helpers + pilot | Open the Learning hub → pick a stop | words | 1 | Learning (hub) | Hide OK / Problem / marks outside a test tour (Help > test tour) | the hub's stop panel (`ui_tour.py` / `ui_left.py` – 0423 holds `ui_left.py`) |
| 9 | E3 | E3 | Looked for welds in the Welding workspace: Structure, Make, Scene & Render – ~8 min until the fold deep in 3 Looks under the material groups | In the Welding workspace Welds is near the top (or a section of its own) | 1 of 1, by design (code read) | Workspace Welding → look at sections 1–5 | friction | 2 | Welds / workspaces | Welding workspace opens 3 Looks at Welds, or Welds moves up there | `core/places.py` (Welds under Looks), `core/workspaces.py` |
| 10 | E2 | E5 | Way covers: Add section is far below the Structure tree; each of sections 2–5 = scroll up, click the row, scroll down; the wheel scrolls the tree when over it | Pick sections in the view (or a small list in the Way cover box) | 4 of 4 | Way covers → Add section for sections 2–5 | friction | 2 | Motion (way covers) | "Add section" waits for a click in the view, as Add track does | `blender/ui_waycover.py`, `ops_waycover.py` |
| 11 | E1, E3 | E1, E3 | The model and the project are named after the STEP's root, not the file: "TEST.CRANE" twice in the tree, TEST.CRANE.001 in Import; project and save file "TEST.WELDMENT.CAD" | The file's name (and the user can rename the model) | 2 helpers | Import Crane A.step twice / File > Save As | words | 1 | Import | Owner's pick 4 | – |
| 12 | worker | E3 | The saved picture: weld 1's symbol box runs off the picture's left edge (`tasks/0441/r14_weld_label_cut.png`) | Symbol boxes stay inside the picture | 1 of 1 (in the saved PNG) | Frame weldment → welds + Weld symbols + Show in renders → Make > Picture, camera "Side" | wrong | 1 | Welds / labels | Keep a symbol's box inside the picture (as labels' boxes are placed) | `blender/weld_symbols.label_todo` checks only the anchor point inside the picture (code read) |
| 13 | E2 | E5 | Add track: the click meant for the top pulley went through its hole into the plate behind → "Wheel 2: BELT FRAME" accepted | Refuse a part that is not round all the way | 1 of 1 (suspected) | Add track → click a pulley's centre hole | wrong | 1 | Motion (tracks) | Wheels: `is_round` (as cables use) instead of "has a round face" | `blender/ops_tracks._refuse` refuses only "no round face" (code read) |
| 14 | E2 | E5 | Add a Run motor step on the second track → put after the first (5–10 s), not with it; fixed by Start = 0 | Run motors of one drive together, or ask | 1 of 1, by design (code read) | Two tracks → Add a Run motor step on each | friction | 1 | Motion (tracks) | Start a new motor step with the other motor steps of the same drive | `blender/ops_tracks.py` start = end of the last step |
| 15 | E2 | E2 | Cylinders' how-to says "Shift+click for several", Mechanisms' says "Ctrl+click" | One way (Shift, as in the view) | confirmed (code read) | 4 Motion > Cylinders / Mechanisms > How it works | words | 1 | Motion | One word | `blender/ui_motion.py` 462 / 562 |
| 16 | E1, E3 | E1, E3 | A material group keeps "Colour #333333" after RAL 7035; names with hex codes; cut labels "Paint, s…", "Split by l…", weld list "Length (…" | The group takes the RAL name; no cut-off labels | always | 3 Looks → a group → magnifier → RAL 7035 | words | 1 | Looks / import – 0340 | With 0340's group names | 0340 (starts today) |
| 17 | E3 (+ pilot row 8) | E3 | After a material choice (and after Check for clashes) the side panel jumped up; the next clicks hit other buttons | The panel stays still | 2 of 2 | 3 Looks → group → Material → Paint, satin | friction | 1 | Panels | The pilot's row 8 task (keep the scroll) | `blender/panels.py` (code not read) |
| 18 | E1 | E1 | Set-up step 2: ticking boxes added a line and pushed Next down (the click hit the text); step 3's results grew the panel under the mouse | The window stays still ("the panel stays still" rule) | 2 | Set-up step 2: tick 2 boxes, click where Next was | friction | 1 | Start | Keep the line drawn when empty | `blender/first_setup.py` |
| 19 | E3, E2 | E3, E5 | A file window's Accept / Import with no file picked → "The picture file was not found: …/e3/" or "File not found: …/e2/" (a folder); the red box then covered Import | Import / Accept greyed until a file is picked; the message names "no file picked" | 2 helpers (both after a first click that only focused) | Import STEP… → type the folder → Import without clicking a file | words | 1 | Import / decals | "Pick a file first" when the path is a folder | `ops_main` import, `ops_decals` picture (code not read) |
| 20 | E2 | E2 | Learning hub progress jumped from project 4 back to 1; the panel said 10 while the menu said 14; "about 3 min" became 7 | Steady progress | 1 of 1 | Open the Learning hub while it is made | friction | 1 | Learning (hub) | – | (pilot row 10's task) |

**Seen once, not confirmed (hurts ≤ 2):** E6 – a right-click on the OBJ conveyor picked one of its parts ("Cover",
locked in place); the whole model moved only by its tree row + Place (friction 2). · E6 – OBJ import's "No credit line
in the file: check its licence" (warning sign) on a supplier's file (words 1). · E1 – the "Model updated: 19 kept…"
box of the STEP crane stayed under the mesh crane's block (words 1). · E6 – Import's STEP folders list cut at the
window's bottom; both rows "STEP models · Mine" (friction 1). · E5 – Hide after Build silently took the built animation
off ("Build again") (friction 1). · E3 – a Queue window opened unasked from the Make list icon; the 3D page window opened
scrolled (friction 1). · E3 – material list of ~80 opens scrolled to the bottom (0410 is on the picker). · E3 – the weld
list CSV of an unsaved project is "project – weld list.csv" in the home folder (words 1). · E1 – after G Y 3000 the moved
copy's row said "Locked" again (suspected).

**Withdrawn after the worker's repeat / code read:** *the Preview render could not be stopped* (E3, ~7 min; the worker
repeated it 6 of 6 – but in plain Blender on this machine a simulated Esc never stops a render and a simulated ✕ stops it
only when the render is not in a window of its own: a test-machine limit, method note 2, **owner's PC**). · *Fresing >
User guide opened nothing* (it opened at once for the worker: `opened.txt`). · *no weld symbols in the picture* (they
are in the saved PNG; the helper judged the half-done render – row 12 is what is really wrong). · *the set-up file
carries the personal `Documents` folder* (it holds only the share folder and the workspace). · *the picture used the
"Side" camera* (E3 clicked Side by accident; "Render this view" exists).

### 3. What worked well (Pieter)

- **Update to new revision…** (E1): "19 parts kept, 1 new (BOOM.LAMP), 1 missing (ISO 4017…)" with Select new parts;
  his RAL colour and the hidden cover survived. The supplier's GLB came in and updated the same way (10 kept, 1 new),
  with its credit line. "Import again" from the stored copy in 8 s. "The update is better than I feared."
- **The model tree** looked like Inventor's (BOOM.ASM, TROLLEY.ASM, ISO bolts ×4; Y.ASM > X.ASM > Z.ASM), with
  Subassembly / Part.
- **RAL picker** (magnifier, type "7035"); **Place** panel (Position in mm, World / Model axes); the move readout
  "D: 3000 = 3 m along global Y"; the OBJ import's unit guess "mm, 1,200 units = 1.2 m"; **Y up** after import fixed
  the Inventor model standing on end.
- **Save my set-up as a file…** at the end of the first-start set-up and its tooltip ("good for folders on a network
  share every PC can reach").
- **Hover labels:** "BOOM.PIN: Shaft Ø100 mm – axis through its centre", "Wheel 1: DRIVE SPROCKET", "TRACK PAD: has
  no pin or hole at each end: click a link of the chain".
- **How it works** folds (Cylinders, Mechanisms, Hoses and drag chains, Tracks); joints that stack ("the moves add
  up"); Ctrl+Z; **Find the axes** picked X, Y, Z right.
- **Way covers:** the carriage section explained, "5 sections · 125 mm each", sections nest when moved. **Tracks:**
  the whole belt in ~6 clicks ("58 links of 40 mm, Loop 2.319 m"), pads ride on the links, Add a Run motor step in
  the panel.
- **Welds:** Add weld… click by click with "1 of 2 / 2 of 2", the seam in green "155 mm · all round · 109°", "These
  faces do not meet"; ISO 2553 symbols in the view; the Weld list window and Export CSV; the Inventor beads: "6 welds
  from the CAD file (3 Looks > Welds)" with fillet a4 / a5, single-V butt, intermittent 4×30 (20). "The weld part is
  better than Inventor Studio."
- **3D page:** Export… 3.4 s, 0.3 MB, Open page – "exactly something the customer can look at".
- **Clash check:** "1 clash, click one to see it" → zooms in, red, "frames 49–51, deepest 6.0 mm". **Assembly
  sequence:** Take apart / Put together, Outside in, Overlap 0 = one part after another. **Explode** + save as a pose.

### 4. Missing features (Pieter's words)

In the **Owner's picks** box at the top (8). Also asked: "A plain right-click menu in the tree, like Inventor's
browser" (E1 – row 7), "Import should open our share – I told the set-up already" (E1 – row 4), "Let me close that
Set-up window" (E2 – row 3), "Tell me which face to click for 'along'" (E2 – row 5), "A search box in the material list"
(E3 – 0410).

### 5. Did they finish?

| job | result | file | Pieter's verdict |
|---|---|---|---|
| E1 import, order, revision B | **yes** – imported, cover hidden, base RAL 7035, updated to rev B with the work kept; the GLB in and updated | `persona_files/e1/Crane A.blend` (512 KB) | "The update is better than I feared." |
| E6 layout, OBJ, share folder | **yes, with detours** – two cranes 4.5 m apart, the conveyor 2.5 m beside; the share made the first STEP folder (after Settings ▲); `Our set-up.frsetup` (368 B) for colleagues | `persona_files/e1/Hall layout.blend` (519 KB) | "Got there, but I had to find the Settings page and an unlock myself – a colleague would phone." |
| E2 make it move | **partly** – saw hinges, slides, a telescopic cylinder, a scissor, hoses and a drag chain move in the samples and read how each is made; his own 2 lesson joints moved the boom the wrong way (row 2); nothing of his own saved | – | "The motion tools are really good once you know which face to click." |
| E5 gantry, covers, belt | **yes for the parts asked** – gantry X / Y / Z, the way cover sliding with its axis, belt + top track in a 6 s animation; not the bottom track, no video | `persona_files/e2/TEST.GANTRY.blend` (439 KB), `Telescopic Way Cover.blend` (397 KB), `TEST.TRACKS.blend` (734 KB) | "That set-up window that won't go away would make me phone support." |
| E3 weldment review | **partly** – welds, symbols, weld list (CSV 314 B), logo on the main tube, painted post / raw tube, the 3D page (1.6 MB + 0.3 MB glb), the Inventor welds taken; the picture (1.1 MB) from the wrong camera | `~/Pictures/Fresing Render/Frame weldment web 3D.html` | "Finding it and the picture render were painful." |
| E4 clash + instructions | **partly** – clash check run and read, one-by-one assembly sequence built, exploded pose saved; no instruction document or video (owner's pick 3) | – | "Clash check is quick and clear. Assembly works but I still need my step sheets." |

### 6. Coverage reached (`tasks/0436/coverage.py` plan vs what the helpers used)

| job | planned functions used | planned, not reached |
|---|---|---|
| E1 | import.step, import.update, import.mesh, import.up_axis, import.again, structure.tree, structure.visibility (+ looks.picker) | looks.find, looks.rules, looks.rule_sets, structure.cleanup, structure.remove (tooltip read only), help.project_names, import.drop |
| E6 | import.two_copies (by Import again), import.mesh, import.up_axis, import.again, structure.move, structure.place, structure.copy (found late), settings.locations | import.update (done in E1), import.drop, structure.remove, structure.cleanup, looks.find, looks.rules, looks.rule_sets, import.export_mesh |
| E2 | joints.rotate, joints.slide, joints.stack, joints.hover, joints.move, machines.cylinder / mechanism / hoses / chains (View + How it works), panel.setup_window; learn View, Show me, Build it yourself | joints.cad_position, joints.couplings, poses.pose, flex.draw_hose, flex.draw_chain, flex.replace_cad, flex.avoid, flex.route, flex.kinds, flex.chain_types, flex.id_band, flex.chain_fill |
| E5 | machines.waycover, machines.tracks, panel.setup_window, animation.motor | machines.waycover_two, joints.couplings, joints.cad_position |
| E3 | looks.welds, looks.weld_symbols, looks.weld_list, looks.weld_cad, looks.decals, panel.more_workspaces (Welding), web.welds (3D page with welds) | looks.weld_copy, looks.faces, looks.finishes (materials picked instead), looks.carbon, looks.rust, looks.adjust, looks.own_materials, looks.picker, import.export_mesh |
| E4 | animation.clash, animation.sequence, poses.explode | animation.clash_model, looks.xray, looks.cutaway, view.measure, view.size, import.export_mesh, animation.back_to_cad, animation.fade, animation.trails, animation.product_video |

**Not reached by this block → the next wave:** the whole **drawn-flex family** (`flex.*`, 8 functions – A7 also plans
them), `joints.couplings`, `joints.cad_position`, `poses.pose`, `machines.waycover_two`, the **looks finishing set**
(`looks.faces`, `finishes`, `carbon`, `rust`, `adjust`, `own_materials`, `weld_copy` – A6 also plans them), the **rule
sets** (`looks.find`, `rules`, `rule_sets` – A6), `structure.cleanup` / `remove`, `import.drop`, `import.export_mesh`
and E4's back half (`clash_model`, `xray`, `cutaway`, `measure`, `size`, `back_to_cad`, `fade`, `trails`). E2 and E4
were too big for one job each: split them in wave 2 (E2a joints + cylinder + scissor, E2b hoses and drag chains drawn;
E4a clash, E4b instructions + cut-away + measure).

### 7. Method notes

1. **The first click often only focuses** (all three helpers, 5+ times each): in a file window after typing, on a
   menu of the top bar, on the splash, in a newly opened window – the second click acts. The worker saw the same
   (splash User guide, Fresing menu). CLAUDE.md section 8 knows it under xvfb. Not rows; **owner's PC**: does Save /
   Import / a file row need two clicks? Two rows (19, the logo's folder) came from it.
2. **A render cannot be stopped through the driver.** Control in plain Blender 5.2.3 on this machine
   (`--factory-startup`, simulated events): Esc never stopped a render, ✕ in the status bar stopped it only when the
   render showed in the main window ("SCREEN"), not when it opened its own window ("WINDOW", Blender's default – the
   app's). So E3's 7-minute stuck render is not a finding; **owner's PC**: ✕ and Esc during a Preview render.
3. **No window manager:** windows have no title bar (the Set-up window could not be moved or closed; row 3 keeps only
   what the code confirms). `openbox` is still untried (0436's open point).
4. **Three apps on 4 cores:** the Learning hub took ~7 min to make (promised ~3), E3's Preview 1920 × 1080 took ~7 min
   on the CPU – not findings.
5. **Budget:** helper 2 went over (≈ 200 shots for 150) – most were 1-pixel hover probes for small faces. E2 + E5 is too
   much for one helper: give E2 alone, or E5 with a short job.
6. **Rules:** helper 3 read the tail of its own `app.log` once while waiting for the guide (it acted on nothing); the
   brief should name `app.log` as off-limits. No helper read code. The persona file names may not hold brackets (the
   driver types only letters, digits, space and `. - _ , /`) – the brief said so.
7. **Typing paths** instead of double-clicking folders (a double-click did not open a folder through the driver).

| helper | jobs | wall time | tool calls | tokens | shots |
|---|---|---|---|---|---|
| 1 (Opus · Medium) | E1 + E6 | 14 min | 239 | 243,688 | 121 |
| 2 (Opus · Medium) | E2 + E5 | 34 min | 500 | 356,353 | 189 |
| 3 (Opus · Medium) | E3 + E4 | 24 min | 277 | 259,828 | 137 |
| worker (Opus · High) | set-up, repeats (render ×6, guide, controls ×4), code reads, report | ~45 min | – | – | ~25 |

Helpers together **860,000 tokens** – the 0436 estimate of ~1 million for a block holds.

### 8. Fix tasks grouped by lane

Two never share a file. Running tasks that hold a file are named.

| task | rows | lane | files | model · effort | note |
|---|---|---|---|---|---|
| **F1 – View asks before an unsaved project goes** (lost work: at once) | 1 | Learning | `blender/ops_learning.py` (`learn_view` + an `invoke`) | Sonnet · Low | **0420** (open, Learning, same file) can take it – add it to its brief |
| **F2 – Crane lesson checks what the user built** | 2, 5, 8, 20 + pilot rows 1, 4, 5, 6, 8, 10 | Learning (lessons) | `blender/lessons/crane.py`, `lesson.py`, `highlight.py`, the hub's stop panel | Opus · Medium (the axis direction) | the pilot's Learning task grows by rows 2, 5, 8, 20; after 0420 (ops_learning) and **0423** (holds `ui_left.py`) |
| **F3 – Set-up window: Close and Done** | 3 | Set-up window | `blender/ui_setup.py`, `ops_setup.py` | Sonnet · Medium | owner checks the X on his PC first |
| **F4 – First start: the user's own STEP folder first; the open project takes the workspace** | 4, 6, 18 | Start / locations | `core/locations.py`, `blender/locations.py`, `blender/first_setup.py` | Sonnet · Medium | – |
| **F5 – Plain words in lists and menus** | 7, 15, 19 | Words | `blender/props.py` (index names / descriptions – an edit of `props.py` = a full run), `quiet.py` (the button menu on list rows), `ui_motion.py` (one word), the import / picture file-not-found text | Sonnet · Medium | after **0416a** if it edits `props.py` |
| **F6 – Motion small points** | 10, 13, 14 | Motion (way covers, tracks) | `blender/ops_waycover.py`, `ui_waycover.py`, `ops_tracks.py`, `tracks.py` | Sonnet · Medium | – |
| **F7 – Welds: in sight in the Welding workspace, symbols inside the picture** | 9, 12 | Welds | `core/places.py` / `core/workspaces.py` (or the Welding workspace's open fold), `blender/weld_symbols.py` | Sonnet · Medium | – |
| → **0340** | 16 | Looks / import – 0340 | – | – | group names after a RAL pick, cut labels |
| → each lane's next task | 11, 17 and "seen once" | Import, Panels | – | – | 11 = owner's pick 4; 17 with the pilot's panel-jump row |

**Owner's PC list from this block:** (1) a Preview render: does ✕ / Esc stop it? (2) the Set-up window: is there an X,
and do File / Fresing menus open over it? (3) file windows: does one click on Save / Import / a file row act?

**Tested and measured:** the three helpers in the real app (v0.2.295, fresh settings folders `p_e1` … `p_e3`); the
worker's repeats in the real app through the driver (the render stop 6 of 6, User guide from the splash and the
Fresing menu); 4 control runs of plain Blender 5.2.3 for the render stop; code read for rows 1–4, 6, 7, 9, 12–15;
`coverage.py` on v0.2.295 (exit 0). **Runs:** none – every push touches only `tasks/` and `TASKS.md`, with
`[skip ci]`.

**Subagents:** three persona helpers (general-purpose, Opus · Medium), each with only its brief from
`tasks/0436/brief_template.md` (persona card "Pieter", two jobs, its folders) and the invented test models under plain
names (`test_crane_a/b` as `Crane A.step` / `Crane A rev B.step`, `test_mesh_crane(_b).glb`, `test_mesh_parts.obj`
as the supplier's conveyor, `test_machine.step` on the "share", `test_gantry`, `test_waycover_a`, `test_tracks`,
`test_weldment`, `test_weldment_cad_inventor`, an invented logo). None read code; none wrote to the repository.
Re-done after them by the worker: 5 rows withdrawn (render stop, guide, weld symbols, set-up file, camera), rows
merged across helpers and the pilot.

**Open points:** the brief template – add `app.log` to the files a helper may not read, and say "file names without
brackets"; E2 and E4 split for wave 2. Branch: `task/0441-ai-user-tests-b3` (findings only, can be deleted once read).
