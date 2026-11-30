# 0457 – AI user tests, wave 1, block B6: CNC + offshore (findings only)

**Who:** worker · **Status:** done – findings · **Branch:** `task/0457-ai-user-tests-b6`
**Started by:** lead, 30 Nov 2026 (owner 10:0x: "Wave 2: B4–B6 user tests"; 0436's first-wave blocks after B1–B3) · **Model:** Opus · effort High (the block's worker); helpers as in the table below
**Area:** none in the app – findings only. Pushes touch only `tasks/0457-ai-user-tests-b6.md`, `tasks/0457/` and `TASKS.md`, each with `[skip ci]`. No version, no claim, no `[full run]`.
**Not:** any file outside `tasks/` – no code changes, also not to the driver in `tasks/0436/`.

## Do

Run **block B6 of 0436's first wave** exactly as 0436's report says: read its **"How to run"**, **"4. Rules
that keep findings real"**, **"6. Size and cost"** and **"7. Pilot"** (`tasks/0436-study-ai-user-tests.md`), the helper
brief `tasks/0436/brief_template.md`, the jobs in `tasks/0436/coverage.py` (`JOBS`) and the driver `tasks/0436/drive.py`
+ `fr_drive.py` (copy them out of the repository as "How to run" step 3 says).

| helper | persona | jobs | model |
|---|---|---|---|
| 1 | Joost, CNC application engineer | **C5** (Education workspace) | Opus · Medium |
| 2 | Ingrid, offshore project engineer | **O1 + O2** | Opus · Medium |
| 3 | Ingrid | **O3 + O4** | Opus · Medium |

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
- **O3 / O4** start from her projects of O1–O2: run helper 3 after helper 2 has saved (or give it the Learn window's sea-cable set – say which).
- The Learn window's cable-lay sets only – the demo vessel's equipment is private and not used here.

## Done when

- [x] Report in this file in 0436's format (sections 1–8: In short, rows worst first, worked well, missing features,
      did they finish, coverage reached via `coverage.py`, method notes, **fix tasks grouped by lane** with model ·
      effort and the files running tasks hold – check `git branch -r` and TASKS.md for 0444–0454)
- [x] Owner's picks box at the top; known rows counted, not repeated
- [x] Pictures for the worst rows in `tasks/0457/` (small crops); TASKS.md row "done – findings"

**Running beside it:** **0455** (B4 animator) and **0456** (B5 machines) – each its own session and machine, no shared files. Code tasks run beside; nothing here touches their files.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Opus, effort High), 30 Nov 2026. Block B6 on the tag **`v0.2.297`** (37d14a41),
on the 4-core web machine (15 GB, no graphics card; the real app under xvfb, drawn by llvmpipe). Three helpers (Opus ·
Medium), each with its own settings folder and home folder; helpers 1 and 2 at the same time, helper 3 after helper 2
had saved (it started from her two saved projects).

**What changed:** nothing in the app. This report, the pictures in `tasks/0457/`, the TASKS.md row.

> **Owner's picks (missing features – choices, not fix tasks)**
> - **P1 What the Education workspace is for** (Joost, C5): today every learning set and lesson opens in **All
>   functions** (`tour.py` ~6974 `workspaces.use_all`), so picking Education changes nothing a teacher sees. Choices:
>   (a) learning sets keep the user's workspace when it is Education; (b) Education gets a chapter list of its own
>   (CNC, offshore, …) and keeps the trainees in it ("lock it to the CNC lessons"); (c) leave it – Education is a
>   tick-list only.
> - **P2 Lessons for more sets** (Joost; Ingrid ×2): the tool change, toolpath, double-arm, cable, drum and sea-cable sets
>   all say "Lesson coming". Which next – (a) tool change + toolpath (teaching), (b) cable over sheaves + into the sea,
>   (c) none for now.
> - **P3 One project from two** (Ingrid, O4, hurts 3): "pull my drum project into my vessel project". Today Import again
>   brings only the bare model, none of its cable set-up, and the drum's rope and the sea cable stay **two cables**.
>   Choices: (a) "Add a model with its set-up from another project" (joints, cables, drums); (b) a ready-made learning
>   set "lay vessel: drum → sheaves → chute → seabed" with one continuous cable; (c) both; (d) not now.
> - **P4 Offshore numbers in her units** (Ingrid ×3): sea state as Hs + period instead of Calm / Rough; water depth and
>   layback in metres (the fields are in mm next to results in m); bend radius at the chute and touchdown with a warning
>   below the cable's MBR.
> - **P5 A quick rough video** (Joost, Ingrid): a low-size or every-Nth-frame preview to check a sequence (here the
>   Time test promised 2.4–5.3 h). (a) a "Preview video" (quarter size, every 4th frame, no denoise); (b) the viewport
>   recorded as a video; (c) not now.
> - **P6 Cutting data in the mill lesson** (Joost): show feed per tooth and depth per pass the apprentices should
>   learn (see row 7 – the lesson's own numbers are not realistic).
> - **P7 "Which file do I send?"** (Ingrid, O3): the 3D page is a `.html` + a `.glb` side by side; say which to send
>   (or make it one file).

### 1. In short (for the owner)

- **No crash, no lost file.** Two of five jobs finished fully (cable over sheaves; cable into the sea), three partly
  (Education lessons; the client's 3D page; the method-statement video).
- **Worst new finding:** after she saved a learning set under her own name, the **Learning hub broke** – every stop said
  its project is missing and "0 of 59 made" (row 1, cause confirmed in the code).
- **Next worst:** Build & play silently put back the **background and light look** she had changed (the sea and weather
  get a warning, these not – row 2); in the mill lesson's *Build it yourself* the **finished part stays inside the
  block**, so the cut block is covered in stripes (row 3, repeated); the client's **3D page showed no cable and no
  seabed**, only an empty cut-away box (row 4, needs your PC); **Save as** saves twice and leaves its box open (row 5).
- **What worked:** the "Into the sea" numbers (layback, tensions, hanging length – "that is my language"), vessel motion
  with periods, the toolpath panel's correct results, the 4th / 5th axis sets, weather presets with hail at a time,
  the Ride-along camera, the 3D page on laptop and phone.
- **Your PC:** coolant jets in Live preview (stop 91), the 3D page's seabed and cable with a graphics card, a click in a
  drop-down list (Joint) picks the item, the Make windows next to the File menu.

### 2. Rows, worst first

Helpers: **H1** Joost (C5), **H2** Ingrid (O1 + O2), **H3** Ingrid (O3 + O4), **W** the worker.

| # | who | job | what they did → what happened | what should happen | how often | smallest repeat case | kind | hurts | lane | proposed fix | where |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | H2 | O2 | Opened a learning set from the hub, saved it as her own project in Documents (File > Save As > Other folder…), picked the next stop "53. Cable into the sea" > Go → "'Cable into the sea.blend' is missing: make the Learning hub again", the hub said "Only 0 test model projects of 59 are made", "Its project is not made yet". The files were all there (`tasks/0457/r1_hub_lost_after_save_as.png`). Way out: Fresing > Open the Learning hub | The hub keeps working from her copy (or her copy is no longer a hub project and says so) | 2 of 2 (after each Save As), cause confirmed (code read) | Learning hub > a stop > Go > File > Save As > Other folder… > Documents > Save > another stop > Go | wrong | 2 | Learning hub | Keep the tour folder in the project (or fall back to the standard hub folder) instead of deriving it from where the file now lies | `blender/tour.py` `tour_of_file` ~153: `folder = dirname(dirname(bpy.data.filepath))` – her Documents copy gives `/…/h_ingrid` (code read); `ops_tour.py` ~280 |
| 2 | H2 | O1 | 5 Scene & Render: Background Warehouse → **Vessel deck**, light look → Outdoor sun; Build & play → back to Warehouse and Product studio, no word (`r2_build_puts_background_back.png`). For the **sea state** the panel did say "Build puts back the start scene … Save into start scene" | The same line and button for the background and the light look (or keep her choice) | 2 of 2, confirmed (code read) | Hub stop 42 > Go > 5 Scene & Render > Background: Vessel deck > Build & play | lost work | 2 | Scene & Render | `start_scene_changes` also compares the start scene's surroundings and light look; the Background and Light look rows call `draw_start_scene` | `blender/states.py` `start_scene_changes` ~337 (`BUILD_KEYS` = sea, water, foam, waves only), `blender/ops_scene.py` `draw_start_scene` ~355 (called for sea, weather, vessel only – code read) |
| 3 | H1 W | C5 | Mill lesson, Build it yourself: pressed **Use as workpiece** himself → the test mill's FINISHED PART stays shown inside the block: after the cut the block is covered in stripes (orange when selected, green in another view); reopening the saved project shows the same (`r4_mill_finished_part_in_block.png`, `r4b_mill_reopened_stripes.png`). The step's "more" text says the part "is hidden" | The step hides it (as its Do it for me does) or asks him to, and is not done before | H1 2 of 2; W 1 of 1 on his saved file (FINISHED PART visible, same place as the stock – module read) | Learn… > Milling a slot > Build it yourself > steps 1–4 > select the block > Use as workpiece > … > Build & play | wrong | 2 | Learning (lessons) | Step "The workpiece": hide FINISHED PART / BALL MILL D6 when the user's own click sets the workpiece; done = workpiece set **and** those hidden | `blender/lessons/mill.py` step `milling.workpiece` ~191 (only `do=_workpiece` calls `tour._hide_finished`; `done` checks the workpiece only – code read) |
| 4 | H3 | O3 | Make > 3D page, Surroundings "As in the project", Animation ticked, Export → on the page the cut-away box behind the stern is **empty**: no cable under water, no seabed; it disappears after a zoom or drag; the page's own "Under the sea" tick changed nothing (`r5_page_cutaway_empty.jpg`) | The client sees the cable hang down to the seabed | 2 of 2 exports (suspected) | Open "Sea cable from vessel" > Make > 3D page > As in the project > Export > open the page | wrong (suspected) | 2 | Web 3D | W: her project holds "FR Sea: seabed", "soil section", "cut-away water" and the sea cable (module read), so the page should show them – repeat with the PC-check line `web3d.under` on this project and on your PC (the page drew in software here) | `blender/web3d_env.py` `under` ~237, `web/fr_page.js` (0430 / 0454 hold them) |
| 5 | H2 | O1, O2 | File > Save As → box "Save as a new project" > **Other folder…** > Documents > Save As in the file window → the file is saved, but the box stays open; its Save opens a second browser that asks to overwrite; a `.blend1` is left (`r3_save_as_box_stays.png`) | One save: the browser closes the box, or only picks the folder | 2 of 2, confirmed (code read) | File > Save As > type a name > Other folder… > a folder > Save As | friction | 2 | Project files | "Other folder…" closes the box first (or picks a folder only, then the box's Save saves) | `blender/project_name.py` ~179 / ~195 (`save_as_browse` is a button inside `invoke_props_dialog` – code read); 0419 holds it |
| 6 | H3 | O3 | 3D page window: Animation is grey with "**Build & play first**" → pressing it did nothing (the main Build & play worked) | It builds, as the main button does | 2 of 2 | Open a project without a built animation > Make > 3D page > Build & play first | wrong | 2 | Web 3D | Run the build in the main window (as `form_window` does for its OK) or say why not | `blender/ui_web3d.py` ~63 calls `fresing.anim_build` from the Make window (code read; why it does nothing not traced) |
| 7 | H1 | C5 | Mill lesson step 11 "The cut": Z down 25 mm in 0.8 s, then X 60 mm in 1.6 s, a Ø10 end mill in steel – a full 2.5 × D slot in one pass at ~2,000 mm/min | Numbers an apprentice may copy (a few mm per pass, a real feed), or a note that it is sped up | always, confirmed (code read) | Learn… > Milling a slot > step 11's card | wrong (teaching) | 2 | Learning (lessons) | Realistic slot (e.g. 3 passes, feed from the milling panel's typical feed) or the card says "sped up ×N" | `blender/lessons/mill.py` `SLOT` line 18 + step text ~221 |
| 8 | H2 H1 | O1, O2, C5 | Turning the view (middle drag) → under the floor, behind a hall wall or the seabed box; the model gone; back only with the camera-view button. Joost lost the mill the same way in a lesson | An easy "back to the model" (a Frame-all button in the header / left panel) | H2 2 of 2, H1 1 | Hub stop 42 > Go > middle drag 300 px | friction | 2 | Panels / view | A "Show the whole model" button next to the view's zoom buttons (Blender's View > Frame All exists but a non-Blender user does not find it) | `blender/quiet.py` header (0449 / 0429 hold it) |
| 9 | H1 H3 | C5, O4 | Animation step > **Joint** field: clicking an item in the drop-down list (X; CABLE) left the field empty; typing the name + Enter worked | A click picks it | H1 2 of 2, H3 2 of 2 (may be the driver: simulated click in a search list) | 6 Animation > + > Move joint / Run motor > Joint > click an item | wrong (suspected) | 2 | Animation panel | **Your PC first**: does a click in that list pick the joint? | `blender/ui_motion.py` (0422 waits on it) |
| 10 | H1 | C5 | Workspace **Education & training** (the only tick in the set-up) → every hub stop and lesson switches to **All functions** | Stays in Education | 3 of 3, confirmed (code read) | Workspace: Education > Open the Learning hub > a stop > Go | wrong (by design) | 2 | Workspaces / learning sets | → **Owner's pick P1** | `blender/tour.py` ~6974 `workspaces.use_all` |
| 11 | H3 | O4 | Camera step > Ride along > select the hull > **Use selected** → the warning line under it goes away and the rows move up; his next clicks landed in Duration (became 0) and Blend in. Same in Move / turn when unlocking | The panel stays still (CLAUDE.md rule) | 2 of 2 | 6 Animation > a Camera step > Ride along > select a part > Use selected > click Start | friction | 2 | Animation panel | Keep the warning's line (empty when nothing to say) | `blender/ui_motion.py` `_draw_camera_step` (0422 waits on it) |
| 12 | H1 | C5 | Mill lesson step 6 "Raw steel": the glow points at **More materials…**, not at the block's group; he picked "Steel, raw / mill scale" for the group that was selected → the step stayed open (suspected: another group) | The step selects (or points at) the block's group first | 1 of 1; the pointer confirmed (code read) | Learn… > Milling a slot > Build it yourself > step 6 | friction | 2 | Learning (lessons) | `point` at the block's row (or select it, as `_raw` does) | `blender/lessons/mill.py` step `looks.materials` ~198 (`point` = the materials button) |
| 13 | H1 | C5 | Coolant (flood) stop 91: the card speaks of two blue hoses squirting milky coolant; solid view and Live preview at frames 31 and 59 showed a ring and a bent pipe, no jets | Jets visible at least in Live preview | 2 of 2 (suspected – software drawing) | Hub stop 91 > Go > Live preview > frame 31 | wrong (suspected) | 2 | Machining | **Your PC**: Live preview of stop 91 | – |
| 14 | H1 | C5 | Unsaved lesson project > File > Save As → the browser opened in the app's own installed `…/extensions/…/data/` folder with the name `TEST.MILL.blend` | Documents, a plain name | 1 of 1, confirmed (code read: a new project is proposed in its first model's STEP folder) | Learn… > a lesson > File > Save As | friction | 1 | Project files | A learning set (or a STEP inside the app) proposes the user's projects folder | `blender/project_name.py` `proposed_path` (0419) |
| 15 | H2 H3 | O1–O4 | Words: water depth and layback fields in **mm** (20000 mm) next to results in m; "1 weather changes"; "Save into start scene" unclear to her; "keyframes / viewport" in Build & play's tooltip; the sea states Calm / Rough (Beaufort 6) | Her units; `plural()` | several | – | words | 1 | several | metres for sea lengths; `words.plural` for "weather change(s)" | `ui_paths*.py`, `ui_weather.py` |

**Known rows met again (counted, not repeated)** – wave 1's rows, fix tasks running or briefed:

| wave-1 row | met again by | count | fix task |
|---|---|---|---|
| 0439 row 4 / pilot 6 – the lesson's model a speck, the card on it | H1 (mill, Build it yourself step 3 "click a flat face") | +1 | 0446 |
| pilot 1 / 0446 point 3 – any Move-joint step is accepted | H1: mill step 11 took a second Move joint with its defaults (Z, 500 mm) as done; Build & play threw the head out of view (`lessons/mill.py` `_joint_steps(sc) >= 2`, code read) | +1 (now the **mill** lesson; hurts 3) | 0446 |
| 0439 row 7 – the lesson's last step queues a Final 1920 × 1080 picture | H1 (his Draft Time test waited behind it at 0 %) | +1 | 0446 / 0445 |
| 0439 row 8, 0440 row 5 – Time test: no sign where clicked, a second click queues a second test | H2 (3 clicks = 3 jobs), H3 2 of 2 | +2 | 0445 |
| 0439 row 11, 0441 row 20 – making the hub: "about 3 minutes" took 6–6.5; Open did nothing while it was made; the panel grew | H1, H2 | +2 | 0447 / 0448 |
| 0440 row 13 – Draft: the window says 960 × 540, the file is 480 × 270 | H1, H2 | +2 | 0444 |
| 0440 row 7 – outputs of a learning project go to `…/Test tour/Renders`, also after Save As to Documents | H1, H2, H3 – **every** learning set (cable, sea, mill, toolpath), pictures, time tests and the 3D page | +3 | 0450 covers the crane set only → widen to every set |
| 0441 row 3 – a second window over the main window's menus | H3: the Make windows (3D page, Animation) hid Build & play and the File menu; Ctrl+S did not save meanwhile | +1 | 0448 (Set-up window); your PC for the Make windows |
| 0441 row 7 – developer words in tooltips | H3: "queue_index / Select List Item.", "tree_index" | +1 | 0451 |
| 0441 row 8 – test-tour words to learners | H1 ("Open the **test tour** anyway?"), H2 ("Learning hub" vs folder "Test tour", "Make the whole tour", OK / Problem) | +2 | 0447 |
| 0441 row 16 – cut-off labels | H3: "Vessel mot…", "Cut-away behind the…", "5 Scene & Ren…" | +1 | each panel's next task |
| 0441 row 17 / pilot 8 – the side panel jumps to the glow | H1: during a lesson the right panel will not scroll, it snaps back to the glowing button (3 of 3); after Do it for me in a face pick the picker stayed on until Esc | +1 | 0446 (`highlight.py`) / 0448 (`panels.py`) |

**Seen once (not rows, check in the next wave):** H1 – the gloved hand seemed to sink into the block at ~frame 265 of the
manual tool change, and the change happens just above the part (no Z retract); the carousel's 8 tools are tiny pins on a
flat disc; after remaking the toolpath its step said "plays it in 10.0 s" (30.0 s before) while End stayed at frame 251.
H2 – the Joints list's values did not change while playing (redraw?); the left panel's "Light look: Product studio"
stayed after Outdoor sun; stop 42's saved camera has the hall's roof beam in front of the drum; one click went through a
menu to the window under it and added a "Queue Tour view" job. H3 – tooltips did not show on two buttons of the 3D page
window ("Build & play first", "Save to").

### 3. What worked well

- **Joost (H1):** the set-up's plain PC page ("Big models will be slow … only 4 processor cores"); the hub's Machining
  chapter (24 stops), each saying what to look for, Go / OK / Next (Next plays the stop); the 4th-axis slot wrapped round
  the bar and the 5-axis trunnion's 30° tilt "look right"; **Make a toolpath**: Leave stock, Step-down, Stepover, Scallop
  height, Coolant (M8) and correct results ("Finishing in 56 lines 1.41 mm apart" for a Ø10 ball at 0.05 mm, S9550 F1720 /
  F690, 38 min 42 s, a clear undercut warning); the milling panel's "No program: typical feed for steel (0.03 mm per
  tooth)" and "Flat end mill Ø10.0 mm, 40 mm long"; the step kinds Constant speed and Run G-code program; the Show me
  cards and Do it for me.
- **Ingrid (H2):** the set-up's "Offshore & cable laying" tick; the hub's progress card with Hide / Stop making it; stop
  texts 42, 51, 53 say exactly what to see; the drum winds and pays out layer by layer; A-frame sheaves → V rollers →
  chute; **Into the sea**: "Layback 18.3 m, leaves at 65°, tension at seabed 1.6 kN, top 3.8 kN, hanging 25.9 m, weight
  in water 14 kg/m", live per frame; **Move with the sea**: "roll ±4.0° (every 11 s), pitch ±1.4° (every 7 s), heave
  ±1.02 m (every 8 s)"; the sea-state warning with Save into start scene; Make > Picture at Draft; reopened projects kept
  deck, sea and motion.
- **Ingrid (H3):** Make > 3D page's tooltips; "Surroundings: As in the project" brought sea, sky and vessel motion onto
  the page; the page on laptop and phone with ½× / 1× / 2×, Iso front-right / Tour view and a plain "no graphics card"
  banner; Weather presets with **Change in a video** + Add at playhead (hail visible in the Time test frame); Vessel at
  work "Ahead 1 kn" in the header; the Ride-along camera's tooltip ("on the carriage, the boom tip, a vessel");
  right-click > Move / turn ("Locked in place", Z = 3000 put the rig on deck); the red "Cable bends over the end of
  'HORN' – more bottom tension or a longer chute".

### 4. Missing features (in their words)

All in the **Owner's picks** box at the top (P1–P7). Asked by: Joost P1, P2, P5, P6 and "the lesson should zoom to the
machine and tell the apprentice which face to click" (= 0446 point 1); Ingrid P2, P3 (twice: H2 "a real lay vessel
sample", H3 hurts 3), P4 (3 ×), P5, P7 and "a button to jump back to the machine" (row 8).

### 5. Did they finish?

| job | result | file | verdict |
|---|---|---|---|
| C5 Education (H1) | **partly** – every CNC stop seen moving; the double-arm swap not caught (playback ~2 fps here), no coolant jets; the mill lesson done in Show me and Build it yourself (3 × Do it for me); a toolpath on the hub's sample; a Draft picture; no clip (Time test: 2.4 h) | `h_joost/Documents/Apprentice mill.blend` (527 kB); `…/Test tour/Renders/The_app_makes_the_toolpath_Tour_toolpath_480x270_draft.png` (139 kB) | "4th and 5th axis I can show; the tool changes and coolant I would check first. The apprentices will get stuck at clicking faces and scrolling, and the lesson lets wrong motions pass." |
| O1 cable over sheaves (H2) | **yes** – stop 42, payout 100 m/min, Vessel deck | `h_ingrid/Documents/Cable drum route.blend` (830 kB) | "Drum and route look right, the rope stays on the sheaves – but I had to fight the background resetting and the view." |
| O2 cable into the sea (H2) | **yes** – stop 53, Rough sea, moving with the sea | `h_ingrid/Documents/Sea cable from vessel.blend` (698 kB) | "Catenary and numbers believable; I'd want Hs and the bend radius before a client. The hub breaking after my save would have sent me to a colleague." |
| O3 3D page (H3) | **partly** – page made, opens on laptop and phone, but no cable / seabed (row 4) | `…/Test tour/Renders/Sea cable for client.html` (1.6 MB) + `.glb` (0.6 MB) | "The client sees a ship on a nice sea, but not the cable or the seabed – the part he pays for." |
| O4 method-statement video (H3) | **partly** – one project with vessel + drum rig (re-imported, rig lifted by hand), hail 2–6 s, Ride-along camera, cable into the sea; no video (Time test: 4.1 h for 151 frames) | `h_ingrid/Documents/Method statement video.blend` (6.6 MB); a Time-test frame | "Hail and a following camera are easy. Getting drum and sea cable into one story is guesswork, and they stay two cables." |

### 6. Coverage reached

Planned functions (`tasks/0436/coverage.py` `JOBS`, v0.2.297: 235 functions, every one by ≥ 2 jobs) against what the
helpers really used:

- **C5:** reached `cnc.toolchange_hand` (stop 82), `cnc.atc` (84), `cnc.doublearm` (85, swap not seen), `cnc.rotary4` (86),
  `cnc.rotary5` (87), `cnc.liquid` (91, jets not seen), `milling.toolpath` (88), `learn.show_me`, `learn.build`, `help.tour`;
  sets mill, atc, doublearm, rotary4, rotary5, liquid, toolpath; modes Show me + Build it yourself. **Not:**
  `cnc.toolchange_person`, `cnc.air`, `cnc.acceleration`, `milling.from_cnc`, `milling.fast_map`; Learn window **View**.
- **O1:** reached `offshore.cables`, `offshore.spool` (stop 51); **not:** `paths.draw_cable`, `paths.cable_kinds`,
  `offshore.swivel`, `joints.couplings`, `offshore.served_cable`; sets swivel, served.
- **O2:** reached `offshore.sea_cable`, `offshore.moving_cable`, `offshore.settle`, `offshore.vessel_motion`,
  `scene.surroundings`; **not:** `offshore.vessel_work` (H3 used it in O4), `offshore.thrusters`, `scene.sea_ground`,
  `looks.marine`, `animation.vessel_step`; sets vessel, marine.
- **O3:** reached `web.export`, `web.under` (failed, row 4), `web.moving`, `web.surroundings`, `web.player`,
  `web.page_views`, `web.phone`, `web.tools` (Slice, Fade the rest); **not:** `web.marine_detail`, `web.film`,
  `web.lead_motions`, `web.view_names`.
- **O4:** reached `animation.weather_step`, `scene.hail`, `animation.camera_path` (Ride along), `offshore.vessel_work`,
  `offshore.sea_cable` / `settle`; **not:** `queue.video` (no full video), `animation.lead_motion_step`,
  `animation.vessel_step`, `offshore.swivel`, `offshore.served_cable`, `paths.cable_kinds`.
- **Into the next wave:** the "not" lists above – above all `queue.video` with the offshore set (needs more cores or P5),
  `cnc.air`, `milling.fast_map`, the swivel / served-cable / thrusters / marine sets and the Learn window's **View**.

### 7. Method notes

- **Numbers:**

  | helper | jobs | wall time | tool calls | tokens | shots |
  |---|---|---|---|---|---|
  | H1 Joost (Opus · Medium) | C5 | 47 min | 404 | 306,703 | ~170 |
  | H2 Ingrid (Opus · Medium) | O1 + O2 | 40 min | 298 | 266,405 | ~143 |
  | H3 Ingrid (Opus · Medium) | O3 + O4 | 44 min | 389 | 302,032 | ~200 |
  | W (Opus · High) | set-up, driver additions, repeats (mill file), code reads, report | ~1 h 45 min in all | – | – | ~10 |

  Helpers together **875,000 tokens**; block wall time ~1 h 45 min (H1 + H2 at once, then H3). Two apps at once on 4
  cores worked (no freeze); W's one repeat ran while H3 worked.
- **Driver additions (outside the repository, `~/persona_tools/`):** `drive.py start --home` – each helper its own HOME
  (default `h_<name>` beside its drive folder, with Documents / Pictures / Videos / Desktop made), so H3 found H2's
  projects in "her" Documents; `key NAME real` / `click X Y real` through `xdotool` (`apt-get install -y xdotool`);
  `browser.js` (Playwright, SwiftShader WebGL, laptop 1366 × 768 / `--phone` 390 × 844, click / drag / wheel / key, the
  console's errors). **Measured:** with `--enable-event-simulate` the app ignores real X events – two real clicks on
  "Skip set-up" did nothing, the simulated click worked (xdotool did reach the display). Only a render's Esc check reads
  the window system directly, so `key ESC real` is for stopping a render and nothing else; the brief now says so.
- **The helpers had the repository's CLAUDE.md in their context** (H3 said so; a subagent of a web session gets the
  session's project instructions). None used it for steps, but it names panels and functions – a leak the brief cannot
  close. When the driver moves to `tools/`, run helpers from a session or folder whose context holds no CLAUDE.md, or
  say in the brief that it is not the persona's knowledge.
- **Renders on 4 cores:** Draft pictures 17–25 s; every video's Time test said 96–100 s per frame at 960 × 540 Draft
  (2.4–5.3 h) – no video job can finish on this machine (O4, C5's clip). A wave with video jobs needs more cores or P5.
- **Playback ~2 fps** without a graphics card: tool changes judged by sampling frames (H1); the double-arm swap and the
  coolant jets go to the owner's PC.
- **Render lock:** kept, with two slips – H1 started a 15 s toolpath while H2 held the lock; the set-up's PC check
  renders by itself without the lock (cannot be avoided).
- **Budget:** H1 (~170) and H3 (~200) went over 150 shots (frame sampling, many small crops); H2's job 2 (15 min) and
  H3's job 1 (17.5 min) stayed under the 20-minute minimum – they had finished.
- **Rules:** no helper read app files or app.log. H2 and H3 used Ctrl+A in text fields before seeing it on screen
  (Windows habit, a slip); H3 text-searched the user guide (a user would scroll).
- **`drive.py stop` kills the app:** it leaves the project's `.inuse` lock (`Sea cable from vessel.blend.inuse`,
  `Method statement video.blend.inuse`). H3 opened the first without a complaint; a "stop" that quits the app would be
  cleaner (`quit` exists in fr_drive).
- **The set-up came back at H3's start** in the same settings folder: H2 had left it through "Make it now" at the hub
  step (her `fresing_start.json` then said "later 2"); H3 pressed Skip. Not a row – check in the next wave whether
  leaving the set-up through Make it now counts as finished.
- **First click only focuses** (all three, often) – the known driver limit, not rows.
- **O3 / O4 start:** helper 3 started from helper 2's saved projects (same settings folder and home), not from the Learn
  window's sea-cable set.

### 8. Fix tasks grouped by lane

Files held now (TASKS.md, `git branch -r`, 30 Nov 11:15): 0444 (`ops_main.py`, `render.py`, `files.py`, `ops_make.py` …),
0445 (`queue.py`), 0446 (`lesson.py`, `highlight.py`, `lessons/`), 0447 (`learning.py`, `ops_learning.py`, `ui_tour.py`,
`ops_tour.py`), 0448 (`first_setup.py`, `panels.py`, …), 0449 (`lock.py`, `ui_left.py`, `quiet.py`, `ops_workspace.py`),
0450 (`tour.py` crane set), 0452 (`states.py`, `cameras.py`, `weather.py`), 0454 (`ui_web3d.py`, `web/fr_page.js`),
0419 (`project_name.py`, `project_lock.py`), 0422 waiting (`animation.py`, `ui_motion.py`, `ops_motion.py`), 0430
(`web3d.py`, `web/fr_page.js`), 0434 (`tour.py` sets), 0381a (`states.py`).

| F | rows | lane | files | when | model · effort |
|---|---|---|---|---|---|
| **F1** mill lesson | 3, 7, 12 (+ known: step 11 any Move joint) | Learning (lessons) | `blender/lessons/mill.py`, `tests/test_lessons.py` | **into 0446** if it has not started (it holds `lessons/`), else right after it | Sonnet · Medium |
| **F2** a learning project saved elsewhere | 1 (+ known 0440 row 7 for every set) | Learning hub | `blender/tour.py` `tour_of_file`, `blender/ops_tour.py` | after 0447 and 0434 / 0450 (they hold `ops_tour.py` and `tour.py`); tell 0450 that the outputs' folder is in **every** learning set, not only the crane | Sonnet · Medium |
| **F3** Build puts back the background | 2 | Scene & Render | `blender/states.py` `start_scene_changes`, `blender/ops_scene.py`, the Background / Light look rows (`ui.py` or `ui_scene*.py`) | after 0452 and 0381a (`states.py`) | Sonnet · Medium |
| **F4** Save as | 5, 14 | Project files | `blender/project_name.py` | after 0419 | Sonnet · Medium |
| **F5** 3D page at sea | 4, 6 | Web 3D | first a repeat: PC-check line `web3d.under` on her project + your PC; then `blender/web3d_env.py`, `blender/ui_web3d.py` | after 0454 and 0430 | Opus · Medium |
| **F6** animation panel | 9 (after your PC check), 11 | Animation | `blender/ui_motion.py` | into 0422 (it waits on `ui_motion.py`) | Sonnet · Low |
| – | 8 (a "back to the model" button) | Panels / view | `blender/quiet.py` header | after 0449 / 0429 – or an owner's pick | Sonnet · Low |
| – | 10 | – | – | owner's pick P1 | – |
| – | 13, row 9 | – | – | your PC first | – |
| – | 15 (words) | several | `ui_paths*.py`, `ui_weather.py` | each file's next task | – |

**Tested and measured:** three persona helpers in the real app (v0.2.297) – 5 jobs, ~131 minutes, ~510 shots, 875,000
tokens; W's repeat of row 3 (Joost's saved project in a fourth settings folder + Blender as a module: FINISHED PART
shown at the stock's place); module read of row 4's project (seabed, soil section, cut-away water and the sea cable are
there); code reads for rows 1, 2, 3, 5, 6, 7, 10, 11, 12, 14 and the known mill step 11. `coverage.py` on v0.2.297:
exit 0 (235 / 235 functions ≥ 2 jobs, 59 / 59 sets).

**Runs:** none – every push touches only `tasks/` and `TASKS.md`, with `[skip ci]`.

**Subagents:** three persona helpers (general-purpose, Opus · Medium), each with only its brief (0436's template with
wave 1's lines added: app.log off-limits, no brackets in names, ≥ 20 min / 30 shots per job, the rule check before the
answer, Draft and the render lock, `key ESC real`); none read code or wrote to the repository. Re-done after them: rows'
causes by code read, row 3 repeated by W, row 4 checked in the saved project.

**Open points:**
- Row 4 (3D page without cable / seabed) and rows 9 / 13 need a repeat on the owner's PC or with the PC-check line
  before a fix.
- The driver additions (`--home`, `real`, `browser.js`) live outside the repository; the task that moves the driver to
  `tools/` should take them (and a `stop` that quits the app cleanly).
- Video jobs (O4, C5's clip, A3 / A4 of other blocks) cannot finish on a 4-core web machine.
- Branch: `task/0457-ai-user-tests-b6` (pushed; the same commits are on `main`) – it can be deleted once read.
