# 0485 – AI user tests, wave 3, block B9: tour + share + owner's screen (findings only)

**Who:** worker · **Status:** done – findings (4 Dec, on v0.2.340) · **Branch:** `claude/dazzling-pascal-lfrc9a`
**Started by:** lead, 3 Dec 2026 23:4x (owner 23:4x: "B7–B9 now"; 0436's first-wave blocks after B1–B6) · **Model:** Opus · effort High (the block's worker); helpers as in the table below
**Area:** none in the app – findings only. Pushes touch only `tasks/0485-ai-user-tests-b9.md`, `tasks/0485/` and `TASKS.md`, each with `[skip ci]`. No version, no claim, no `[full run]`.
**Not:** any file outside `tasks/` – no code changes, also not to the driver in `tasks/0436/`.

## Do

Run **block B9 of 0436's first wave** exactly as 0436's report says: read its **"How to run"**, **"4. Rules that keep
findings real"**, **"6. Size and cost"** and **"7. Pilot"** (`tasks/0436-study-ai-user-tests.md`), the helper brief
`tasks/0436/brief_template.md`, the jobs in `tasks/0436/coverage.py` (`JOBS`; the tour passes = `TOUR_PASSES`) and the
driver `tasks/0436/drive.py` + `fr_drive.py` (copy them out of the repository as "How to run" step 3 says).

| helper | persona | jobs | model |
|---|---|---|---|
| 1 | Test-tour runner | **tour pass 4** | Sonnet · Medium |
| 2 | IT / company admin | **I2** – two settings folders, one project | Opus · Medium |
| 3 | Sales (S persona) | **S1 again on a 2560 × 1440 screen**, UI scale 100 % (the owner's screen) | Sonnet · Medium |
| 4 (later, alone) | Animator (A persona) | **A6** alone (B4's open point), then **A7b** – a drawn flex job (hose / cable drawn by clicking) on an arm **without** hoses (B5's open point; write the job in the persona's words in your report, outside `coverage.py`) | Opus · Medium |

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
- **Helper 3** runs the virtual screen at 2560 × 1440 (`drive.py start` with that size) – the owner's own screen.
  Rows here are what is too small, cut off or badly placed at that size; compare with B2's S1 rows (0440).
- **Helper 4** starts after helpers 1–3 are done (4 cores); A6 has its own HOME, no other helper's projects.
- The Share part: the 3D page (`browser.js`, laptop and `--phone`) and the picture / video outputs a salesman would send.

## Done when

- [x] Report in this file in 0436's format (sections 1–8: In short, rows worst first, worked well, missing features,
      did they finish, coverage reached via `coverage.py`, method notes, **fix tasks grouped by lane** with model ·
      effort and the files running tasks hold – check `git branch -r` and TASKS.md)
- [x] Owner's picks box at the top; known rows counted, not repeated
- [x] Pictures for the worst rows in `tasks/0485/` (small crops); report copied to `main` (`tasks/`-only push,
      `[skip ci]`); TASKS.md row "done – findings"
- [x] Nothing outside `tasks/` changed on `main`

**Running beside it:** **0483** (B7) and **0484** (B8) – each its own session and machine, no shared files. Code tasks run beside; nothing
here touches their files.


---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Opus, effort High), 3–4 Dec 2026. Block B9 on the tag **`v0.2.340`** (0b46b97d,
the newest `v0.2.*` when it started), on the 4-core web machine (no graphics card; the real app under xvfb, drawn by
llvmpipe). Four persona helpers, each with its own settings folder and home folder: H1 Bram (test-tour runner, Sonnet ·
Medium), H2 Ria (IT, two PCs, Opus · Medium), H3 Mark (sales, **2560 × 1440**, UI scale 100 %, Sonnet · Medium), H4
Sanne (animator, A6 + A7b, Opus · Medium).

**What changed:** nothing in the app. This report, the pictures in `tasks/0485/`, the TASKS.md row.

> **Owner's picks (missing features – choices, not fix tasks)**
> - **P1 How firmly the Client view is locked** (Mark, Ria). Today, by your pick for 0449: Fresing > Unlock… is one
>   click ("Leave the customer view?", no code), and the light looks (5 Scene & Render > Dark studio …) are allowed –
>   a customer changed the light, background and camera of the colleague's locked project (`lock.ALLOWED` holds
>   `fresing.light_look`). Choices: (a) keep it; (b) an optional unlock code in Settings (0449 said "may come later");
>   (c) light looks only change the view, never the saved project; (d) (b) + (c).
> - **P2 A short clip to e-mail** (Mark). On 4 cores the turntable queued 50 frames ≈ 70 min with no warning; the
>   video camera was not fitted (the boom left the picture) and had no title / end card / logo. (a) one button "Short
>   clip for e-mail": 5 s, small, fitted camera, brand kit's cards; (b) a warning before any video over ~1 h with an
>   offer to make it smaller; (c) both; (d) not now.
> - **P3 Text size on a big screen** (Mark at 2560 × 1440, 100 %): side-panel text ~11 px, status bar 10 px, the
>   left panel 250 px wide with cut lines. (a) the first-start set-up asks for the text size on screens over 2000 px;
>   (b) the app picks 125 % by itself there; (c) leave it to Blender's own setting.
> - **P4 A file someone else has open** (Ria): the message should say **who and on which PC** (it does) and offer
>   "Open read-only" / "Ask them to close it". (a) both; (b) read-only only; (c) as now.
> - **P5 A project from a newer version** (Ria): today it opens look-only; Save As makes a copy that is still marked
>   "newer" and can then be saved over. (a) "Work on a copy" that says what may be lost; (b) refuse Save As too; (c) as
>   now (see row 2).
> - **P6 Backups for a team** (Ria): every 5 min while something changes; a crash 2.5 min after the last one lost that
>   work without a word. (a) the backup time and folder in Settings (a share folder for the team); (b) labels on
>   backups ("before Restore", "saved"); (c) both; (d) as now.
> - **P7 My own Blender material** (Sanne): "let me register my own node material and keep it through a re-sort;
>   show me which parts have my own material; a search in that list". (a) a part with an own material is left alone
>   by Sort parts and marked in its part box; (b) Sort parts asks first; (c) as now – see row 1, which is a fix either way.
> - **P8 One folder to take home** (Mark): the picture, the video and the 3D page side by side in one "for the
>   customer" folder, without the queue's working folders.

### 1. In short (for the owner)

- **No crash; one case of lost work.** Sanne's own material (made in Shading) was thrown off her part by **3 Looks >
  Sort parts into groups** without a word – the material was left with no users and goes at the next save (row 1,
  confirmed in the code).
- **Share and backups (Ria, two PCs):** the in-use lock held every time – Eva's file was never overwritten – and the
  restart after a crash offered the newer backup (**0455 row 2 is fixed**). The words are the problem: saving over a
  file in use shows Blender's raw "Cannot open file … `.blend@` for writing: Is a directory" (row 3), the red "not
  saved" line stays after a later good save (row 4), and a look-only project from a newer version could be saved over
  as a copy (row 2).
- **Your screen (2560 × 1440, 100 %):** everything works, but it is small: text 10–12 px, the left panel 250 px with
  cut lines, the Make windows ~345 px wide and far from the Make button (rows 8, 9; P3).
- **Client view:** File menu now has only Save + Unlock… (0440 row 14 is fixed); but the **Learning hub stops panel
  still shows in the Client view** of a hub project (0440 row 3 still happens on v0.2.340, row 6).
- **Test tour pass 4:** 34 of 34 stops marked, 29 OK, 5 Problem. Toolpath stop 91's green lines cover the finished
  part (row 11); the tool-change stop 87 looked broken but is not – the tools are 4–6 mm and the first change comes at
  frame ~5,100 of ~5,900 (my repeat, row 12).
- **Drawn flex on an arm (A7b):** a click on the cylinder's rod picked the whole arm, and "Add cylinder" said why only
  in a cut-off status line; one barrel ring stays behind when the arm moves (row 5). She ran out of shots before the
  drawn hoses – A7b needs another run.
- **Your PC:** the Make windows' place (on Linux they open top-left), the logo on the blue tube in a Draft still (row
  15), and the redraw glitches at 2560 px.

### 2. Rows, worst first

Helpers: **H1** Bram (tour pass 4), **H2** Ria (I2), **H3** Mark (S1 at 2560 × 1440), **H4** Sanne (A6, A7b), **W** the
worker (repeats and code reads). Pictures in `tasks/0485/`.

| # | who | job | what they did → what happened | what should happen | how often | smallest repeat case | kind | hurts | lane | proposed fix | where |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | H4 | A6 | Made her own material "Sanne bronze" on BRANCH (Full access > Shading), back to All functions, **3 Looks > Sort parts into groups** → BRANCH back to "FR Colour #6B6E73", no word; her material now has 0 users ("0 Sanne bronze", `a6_own_material_zero_users.png`) – gone at the next save | Sort parts leaves a part with the user's own material alone (or asks), and says so | 2 of 2; confirmed (code read: `apply_rules` → `materials.assign` sets slot 0 whatever is there) | Shading > select a part > New material > back to All functions > 3 Looks > Sort parts into groups | lost work | 3 | Looks | `assign` (from Sort parts) skips a slot holding a material without `fr_material` / `fr_own_key`, counts it in the result line ("1 part kept its own material"); the part box shows it (P7) | `blender/logic.py` `apply_rules` ~163, `blender/materials.py` `assign` ~753 |
| 2 | H2 | I2 | Opened `Crane from Eva.blend` (saved by 0.2.361) → "Saving is off"; **Save As** a copy → later the close question **Save** wrote the copy; the copy still says "Saved by 0.2.361" (`i2_lookonly_save_on_close.jpg`). Eva's original untouched (W: 360,229 B, stamps 2 / 0.2.361) | Look-only means no save, or a copy that is plainly this version's own and says what may be lost | 2 of 2; W checked the files; by design today (compat keeps aside only files this app did not write; stamps are never lowered) | Open a project from a newer version > File > Save As > a name > change something > close > Save | wrong / words | 2 | Project format | First P5; then either Save As is refused too, or the copy says "made from a 0.2.361 project – some of it may be lost" | `blender/compat.py` save hook |
| 3 | H2 | I2 | Eva has `Crane for the fair` open; Ria **Save As** the same name → app note **and** Blender's raw "Cannot open file …/Crane for the fair.blend@ for writing: Is a directory", then a second window (`i2_save_over_is_a_directory.png`) | Only the app's "Not saved: someone has this project open …" | 2 of 2 (+1 with Save Copy); confirmed (code read: `_guard` makes an empty folder `<file>@` so Blender's write fails) | PC A opens a project; PC B opens it > File > Save As > same name > Save | words | 2 | Project files | Refuse in `save_pre` before Blender writes (or swallow Blender's report when `_guard` caused it) | `blender/project_lock.py` `_guard` ~238 |
| 4 | H2 | I2 | Eva closed her app; Ria pressed Ctrl+S twice → it saved, but the red line still says "In use by you … since 23:04 – not saved: use Save As…"; no "Saved" (`i2_stale_not_saved_line.png`) | The line clears (or says "Saved") after a good save | 2 of 2; confirmed (code read: `_say` sets `last_message`, nothing clears it) | As row 3, then PC A quits > PC B Ctrl+S | wrong | 2 | Project files | Clear `last_message` in the save-post handler when the lock is ours | `blender/project_lock.py` `_say` ~202 |
| 5 | H4 | A7b | Hydraulic arm, Cylinders: a click on the rod picked "ARM.ASM" (2 of 2); **Add cylinder** did nothing in the view – the reason only in a cut-off status line "'ARM.ASM' moves with joint … remove it from that joint first (the cylinder moves…"; found CYL.ROD in 2 Structure; with the barrel tube alone a ring and the hose fitting stay behind when the arm moves (`a7b_cylinder_ring_left_behind.jpg`) | A click on the rod picks the rod; the reason shows next to the button; parts of the barrel are offered | 2 of 2 (pick), 1 of 1 (ring) | Import an arm with a cylinder > Add rotate joint on the arm > Cylinders > click the rod > Add selected under Rod > Add cylinder | wrong / friction | 2 | Motion (cylinders) | The pick takes the part under the mouse, not its sub-assembly; the check's text in the panel (the panel stays still – on the button's row); "also take the parts fixed to the barrel?" | `blender/cylinders.py` ~395, `blender/ops_cylinders.py`, `blender/ui_motion.py` |
| 6 | H3 W | S1 | Client view of a hub project ("View of the crane hub, saved"): the left panel still shows **Learning hub stops** (`client_view_hub_stops.jpg`) | No learning panel in the Client view | 3 of 3; **0440 row 3 still happens on v0.2.340** (0449 merged; `ui_tour.py` not touched) | Learn… > crane > View > save > Workspace: Client view | wrong | 2 | Learning hub | The stops panel's `poll` asks `lock.on()` | `blender/ui_tour.py` panel "Learning hub stops" ~50 |
| 7 | H3 | S1 | Client view: 5 Scene & Render > **Dark studio** changed the light, background and camera of the locked project; Fresing > Unlock… is one click (`s1_unlock_one_click_2560.jpg`) | As the owner picks | 1 of 1; 4 of 4 | Client view > 5 Scene & Render > a light look | by design | 3 | – | → **Owner's pick P1** | `blender/lock.py` `ALLOWED` ~66 |
| 8 | H3 | S1 | At 2560 × 1440 every Make window (Picture, Video, 3D page), the Learn window, Settings (470 × 690) and What's new open at the far top-left, ~345 px wide, ~2,000 px from the Make button; the 3D page window is cut at the bottom; Settings opens on the last tab | Next to the button that opened them, sized for the screen | 4 of 4 | Make > Picture on a 2560 × 1440 screen | friction | 2 | Panels / windows | **Your PC first** (on Linux `winplace.py` does nothing, so the place is a test-machine thing); the size and the cut 3D page window are real: size from the screen (`window_place.first_place` with the screen's scale) | `core/window_place.py` `first_place` ~26, `blender/ops_make.py` |
| 9 | H3 | S1 | At 2560 × 1440, 100 %: left panel 250 px, text ~11 px, cut lines ("In use by you, in another Fresing Render window on…", "Save to: Next to the pr…"); right panel 290 px; status bar 10 px – the Client view's locked message is a 10 px line at the bottom; tooltips 640 × 70 cover the section tabs | Readable at the owner's screen | 4 of 4 | Start the app on 2560 × 1440 at 100 % | friction | 2 | Panels | → **Owner's pick P3**; wrap the long state lines | `blender/ui_left.py`, `blender/ui.py` |
| 10 | H3 | S1 | Video for the customer: the camera not fitted (the boom leaves the top of the picture), no title / end card / logo; the turntable queued 50 frames ≈ 70 min with no warning (`s1_video_frame3.jpg`) | A short fitted clip; a warning before a long one | 1 of 1; 2 of 2 | Client-view crane > Make > Video > Render animation | wrong / missing | 2 | Scene & Render / queue | → **Owner's pick P2**; the warning is a fix either way | `blender/queue.py`, `blender/turntable.py` |
| 11 | H1 | tour 4 | Stop 91 (toolpath): at the last frame the green toolpath lines cover the block, the finished part cannot be judged (`tour91_toolpath_covers_part.jpg`) | The lines fade / hide at the end, or the card says how to hide them | 2 of 2 | Learning hub > stop 91 > Go > last frame | wrong | 2 | Machining / tour | The stop's set hides the toolpath for its last shot (or the card names the toggle) | `blender/tour.py` toolpath set |
| 12 | H1 W | tour 4 | Stop 87 (tool changer): "no tools in the pockets, the spindle never goes to the carousel" 3 of 3 – W's repeat: T2 / T3 and the pocket copy T4 **are** there from frame 1 but are 4–6 mm on a ~1.4 m machine; the first change is at frame ~5,100–5,240 of ~5,900; Bram looked at frames ≤ 435 | The card says at which frame the first change is (or the stop starts there) and frames the carousel | 3 of 3 (H1); W: tools present | Learning hub > stop 87 > Go > frames 1–500 | friction | 2 | Learning hub (tour) | The stop's frame = the first change; the check counts what the card promises (`_check_atc` counts pocket copies on frame 1 only) | `blender/tour.py` `_check_atc` ~3776 |
| 13 | H1 | tour 4 | Help's tester entry is labelled **"Open the Learning hub"**, the same words as the learner's; File > Open of the tour file gives the learner hub without OK / Problem / Copy results | Two plain names ("Open the test tour (tester)") | 2 of 2; confirmed (code read: `tour_open` and `tour_take` both "Open the Learning hub") | Help menu and Fresing menu | words | 2 | Learning hub | Rename the tester entry | `blender/ops_tour.py` `FRESING_OT_tour_open` ~218, `blender/ui_topbar.py` ~70 |
| 14 | H4 | A6 | Materials window > **From a Blender material…**: the list starts on "Decal Client logo" and holds the app's "FR weld bead f46813d4", "FR weld heat 7c8aba40", "FR weld paint … #1A408C c05243"; typing "San" jumped to a weld bead (`a6_blender_material_list.jpg`) | Only her own materials, plain names, a search | 2 of 2; confirmed (code read: `blender_materials` drops only `fr_material` / `fr_own_key` and "FR sheet/picture/sticker/decal" – the weld materials and "Decal …" pass) | 3 Looks > More materials… > a material > From a Blender material… > the list | wrong / words | 2 | Looks (picker) | Tag the weld and decal materials (or filter "FR " and "Decal "); a search field | `blender/material_picker.py` `blender_materials` ~623 |
| 15 | H4 | A6 | Draft hero still: the client's logo on the blue tube is barely readable – its blue plate merges into the tube | Readable as in the view | 1 of 1 (suspected) | Hero project > Picture > Draft > Render image | wrong | 2 | Looks (decals) | **Your PC**: a Final still of a decal on a same-colour part | – |
| 16 | H1 | tour 4 | Typing a note when the note box had not opened (first click only focuses) → the letters went to the 3D view as keys: left panel gone, Measure started, parts selected | Letters outside a text field do nothing harmful in Essentials | 1 of 1 | Stop > Problem > type before the box shows | friction | 2 | Panels / keys | Outside Full access, plain letters in the 3D view do nothing (lock's key list) | `blender/lock.py` `BLENDER_KEYS` |
| 17 | H1 | tour 4 | Stop 95 (coolant on a 4th axis): first Go only a ring; second Go a grey-white pool on the table and a chip cloud; nothing on the bar; not blue | As the card | 1 of 2 (flaky) | Learning hub > stop 95 > Go twice > play | wrong (suspected) | 2 | Machining (liquid) | Repeat with the tour's check on a fresh hub; then on your PC | `blender/liquid.py` |
| 18 | H2 | I2 | Crash 2.5 min after the last 5-min backup: that work gone, nothing said; the backup list shows only times and sizes ("1 files, 454 kB together"), the confirm box no time | Say "up to 5 min may be lost"; labels; plural | 1 of 1; 2 of 2 | Save > work 3 min > kill > restart > Fresing > Restore a backup | missing / words | 1 | Backups | → **Owner's pick P6**; `words.plural` for "file(s)" | `blender/ops_backups.py` |
| 19 | H2 H3 | I2, S1 | Fresing menu: Unlock… appears only in the Client view, so the rows move – a click meant for Restore a backup / Learn… hit the row below (What's new) | Rows stay in place | 1 + 1 | Client view > Fresing > the 3rd row | friction | 1 | Panels | Unlock… at the end of the menu (or grey outside the Client view) | `blender/ui_topbar.py` ~58 |
| 20 | H1 | tour 4 | Stops 98 / 102 / 103: the cards name notes (volume, period, "0.000 cm³") that the side panel does not show (only Import and Lifting plan) | Where to read them | 3 stops | Stop 98 > Go | words | 1 | Learning hub (tour) | The card says where, or the stop opens that panel | `blender/tour.py` the stops' `where` |
| 21 | H1 | tour 4 | Stop 118: after a good bake the toast "This job is no longer waiting" stays | "Done – sent back to House Planner" or nothing | 2 of 2 | Stop 118 > bake | words | 1 | House | Close the popup when the job is done | `blender/ops_toolbox.py` ~91 |
| 22 | H1 | tour 4 | Stop 117 card: low evening sun, long shadows – solid view grey, the eye preview buttons change nothing; stop 104: Set-up window step 2 Spindle empty although the card says ready; stop 100: zebra stripes at the last frame; stop 89: toolpath thin black dashed, the card says orange; stop 99: a grey block from the previous stop at the top left | As each card | 1 each (100: 2 of 2) | each stop > Go | wrong (several suspected: solid view) | 1 | Learning hub (tour) | Each card says "Live preview" where it needs it; 99 clears the previous stop | `blender/tour.py` |
| 23 | H4 | A6 | After the restart: Recent Files "None yet" although she had saved; the recovery box's three times (unsaved 23:44, saved 23:45, backup 23:50) – which is newest unclear; after Open the backup the Materials window opened by itself | Recent lists it; the box orders the times | 1 of 1 | Save > stop > start | words / friction | 1 | Backups / start | Order and mark the newest; record the save in Recent | `blender/backups.py`, `blender/welcome.py` |
| 24 | H4 | A6 | Materials window: a click on a picture does nothing (only the name selects); after a finish pick Rule set says red "Changed in this …"; the part box says "Group: Colour #6B6E73" for a part with her own material | Picture selects; grey state; show the own material | 2 of 2; 1; 1 | More materials… > click a picture | friction / words | 1 | Looks (picker) | – | `blender/ops_material_picker.py`, `blender/ui.py` |
| 25 | H4 | A7b | Import STEP window: Ctrl+A in the path field → "That is a Blender key – Fresing > Show all of Blender…" and the path jumped to the home folder; a double click on a folder did not open it; the arm's pin could not be hovered (always "POST: Flat face") | Text keys work in a text field | 2 of 2; 1 | File > Import STEP… > Ctrl+A in the path | friction | 1 | Panels / keys | The key lock passes keys while a text field is edited | `blender/lock.py` |
| 26 | H3 | S1 | Client view: Space plays the timeline; the Turntable box text points to "6 Animation", hidden in the Client view; the Renders folder next to the colleague's project gets `_queue`, `_time_tests` and frame folders with `fingerprint.txt` | – | 1 each | Client view > Space | words / friction | 1 | Client view / queue | → P8 for the folder | `blender/lock.py`, `blender/queue.py` |
| 27 | H3 H4 | S1, A6 | 3D page: on the phone the boom sits under the round buttons (Iso front-right) and the sheets cover ~40 %; the page title is the file name; the CAD welds show as smooth fillets and a click on one says "Part – No name on this page" | – | 1 each (welds suspected) | Make > 3D page > open on a phone | friction | 1 | Web 3D | – | `web/fr_page.js` |
| 28 | H2 | I2 | Save as a new project > folder button > Documents > Accept → the field showed the old folder until a second try | – | 1 of 1 (suspected redraw) | File > Save As > folder button | friction | 1 | Project files | – | `blender/project_name.py` |

**Known rows met again (counted, not repeated):**

| known | earlier row | met again by | count | state |
|---|---|---|---|---|
| K30 Learning hub in the Client view | 0440 row 3 | H3, W | 3 | **still there after 0449 → row 6** |
| K29 Full access from the Client view | 0440 row 2 | H3 | 4 | fixed by 0449; now one-click Unlock… = P1 |
| K31 File > New / Open / Quit in the Client view | 0440 row 14 | H3, W | 1 | **fixed** (only Save + Unlock…; Ctrl+S saves the pose, as picked) |
| K33 "moved by Trolley out" | 0440 row 25 | H3 | 1 | still there |
| K26 restart offers nothing of the project | 0455 row 2 | H2 | 2 | **fixed** ("A backup from 23:22 is newer than your saved project (23:17)") |
| K7 extra windows over the main window, menus behind them | 0455 row 9 | H2, H3, H4, H1 | 1 + 3 + 1 + 1 | still there |
| K9 the panel jumps, the next click hits another button | – | H2, H3, H4 | 1 + 1 + 2 | still there |
| K6 "Select List Item." tooltips | 0441 row 7 | H4 | 2 | still there |
| K42 hex names in groups | 0441 row 16 | H4 | 1 | still there |
| K43 Rust not visible in a Draft still | – | H4 | 1 | still there |
| K40 welds deep in 3 Looks | – | H4 | 1 | still there |
| K16 named after the top assembly ("TEST.FLEX.HOSES") | – | H4 | 1 | still there |
| K22 coolant stop 94 without jets | 0457 row 13 | H1 | 1 | your PC |
| K20 the stop list long, Go under it | – | H1 | 3+ | still there |
| K5, K12, K28 | 0440 row 19, 0457 row 8, – | H1, H2 | 1, 1, 2 | still there / expected |
| K2, K11, K19 (picture: no minutes, Draft size, no Saved line) | 0439 rows 3 …, 0440 row 13 | H4 | – | **look fixed** ("About 1 min left", 960 × 540 file, Saved / Open / Show in folder) |

### 3. What worked well

- **The in-use lock** (Ria): Ctrl+S on the share refused with "Not saved: someone has this project open … Your changes
  are not saved over their project" + Save As…; Eva's file was safe in every try, the crashed PC's mark did not block Eva.
- **A newer project:** "A project from a newer Fresing Render · Saved by 0.2.361, newer than this one (0.2.340) · Update
  the app to work on it".
- **Backups:** the restart's "Work that was not saved … A backup from 23:22 is newer than your saved project"; Open the
  backup brought back all of Sanne's look work (logo, painted faces, welds, rust); Restore a backup: "Made every 5 min
  while something changes; the last 5 and one a day for 7 days are kept", the current work kept first, "Restored the
  backup from 23:17".
- **Client view:** Delete / X / G / A / H / Tab blocked with "Client view: the project is locked…"; the lead-motion
  sliders and Back to start; "Saved – it opens in the Client view, with this pose"; Eva's set-up travels to Ria's PC.
- **Outputs:** Picture window with Saved / Open / Show in folder / Close; a picture with the client's logo; the 3D page
  (22.5 s export) on laptop and phone with no console errors; the queue's Stop now and Time test (90.7 s a frame).
- **Test tour:** marks and notes came back after a restart; "5 problem" in red in the title; "34 stops of 136 marked";
  Copy results matched the results file; stop 77 in Live preview exactly as its card.
- **Arm:** hover names ("BASE.PIN: Shaft Ø60 mm – axis through its centre"), the Cylinders "How it works" and "Stroke 521
  mm of 1,132 mm", Hoses > Find and add all ("1 hose added: move a joint and it follows").

### 4. Missing features (in their words)

Ria: "tell me who has it open and let me open it read-only"; "a code on Unlock"; "let my team pick the backup folder on
the share"; "label the backups". Mark: "one button for a short clip for e-mail, framed, with our logo"; "warn me before a
one-hour video"; "one folder I take home". Sanne: "let me register my own node material and keep it through a re-sort",
"show me which parts have my own material", "a search in that list". Bram: a "Not stepped" mark; the stop's note values
in the view; a button "jump to the frame this stop is about". → the Owner's picks box.

### 5. Did they finish?

| helper | job | finished | result | their verdict |
|---|---|---|---|---|
| H1 Bram | tour pass 4 | yes | 34 / 34 marked, 29 OK, 5 Problem; `Test tour 0.2.340 results.txt` | "most stops do what the card says; the CNC stops need a frame to look at" |
| H2 Ria | I2 job 1 (share, newer project) | yes | `share/Crane for the fair.blend` 330 KB | "the lock works, the messages confuse; a look-only file got written on Save at close" |
| H2 Ria | I2 job 2 (crash, backups) | yes | `My crane.blend` 342 KB, 5 backups | "I'd trust the backups, but up to 5 min can go without a word" |
| H3 Mark | S1 at 2560 × 1440 | partly | picture 960 × 540 256 KB, 3D page 1.5 MB + 253 KB; video 3 frames only (cut camera, 4 cores) | "it works, but everything is tiny on my screen and the customer can unlock it" |
| H4 Sanne | A6 (look pass, continued after a restart) | yes | still 960 × 540 280 KB, 3D page 3.7 MB + 2.1 MB, project 845 KB | "good result, but the app ate my material without telling me" |
| H4 Sanne | A7b drawn flex on an arm | partly | import, rotate joint, cylinder, the CAD hose made to follow; **not** the drawn hoses, chain, route, film (shots used up) | "promising; the cylinder picking cost me time" |

**A7b, the job in the persona's words** (outside `coverage.py`): "My arm has a cylinder but no hoses in the CAD. Make it
luff, then draw the two hydraulic hoses from the valve block to the cylinder by clicking along the way I want them, a
drag chain along the boom with the cable, and make sure nothing runs through the valve block; then a short film of it
moving." Tested on `Hydraulic arm.step` – the public test model `tools/make_test_flex.py` (hoses model A) with its
cylinder hoses and cable taken out (26 parts).

### 6. Coverage reached

`tasks/0436/coverage.py` on v0.2.340: 243 functions; **8 have no job** – `help.save_in_use`, `import.leave_out`,
`import.settings`, `lifting.drawings`, `lifting.outlines`, `looks.use_new`, `panel.client_unlock`,
`settings.assets_update` (new since the plan); sets 59 of 61 have a job (`leave_out`, `painted` none). This block
reached two of the eight: `help.save_in_use` (H2) and `panel.client_unlock` (H3), and `import.settings` (H4's Import
settings box).

- **Tour pass 4:** stops 72–91, 93–104, 117, 118 – all 34 marked.
- **I2:** reached `panel.colleague_workspace`, `help.newer_project`, `help.backups`, `help.project_names`,
  `panel.client_view`; **not** `panel.own_workspaces`, `help.blender_keys` (seen only as the Ctrl+A message).
- **S1:** reached `panel.client_view`, `motion.lead_motions`, `animation.build`, `learn.hub`, `panel.colleague_workspace`,
  `structure.visibility`, plus `web.export` / `web.phone`, `scene.still`, `scene.turntable`, `queue.time_test`, `queue.video`, `scene.render_view`; **not** `view.measure`,
  `view.size`, `help.right_click`, `panel.task_workspaces`.
- **A6:** reached `looks.welds`, `looks.faces`, `looks.decals`, `looks.finishes`, `looks.rust`, `looks.own_materials`,
  `looks.rule_sets`, `looks.picker`, `looks.light_look`, `scene.light`, `web.welds`; **not** `looks.weld_copy`,
  `looks.weld_symbols`, `looks.weld_list`, `looks.carbon`, `looks.xray`, `looks.cutaway`, `looks.schemes`, `looks.find`,
  `looks.adjust` (the first run, which may have reached some, was lost – method note 2).
- **A7b:** reached `joints.rotate`, `joints.cylinder`, `joints.hover`, `motion.flex` (Find and add all), `flex.replace_cad`;
  **not** `flex.draw_hose`, `flex.draw_chain`, `flex.route` / `flex.avoid`, `flex.id_band`, the film.
- **Into the next wave:** A7b again (alone, a fresh budget), A6's weld copy / symbols / list and x-ray / cut-away, S1's
  measure and right-click, the 8 functions without a job (`coverage.py` should get them).

### 7. Method notes

1. **Driver additions (kept outside the repository, for the task that moves the driver to `tools/`):** `drive.py
   start --home` (default `h_<name>` beside the drive folder, makes Documents / Pictures / Videos / Desktop /
   Downloads, sets HOME); `TMPDIR=<drive>/tmp` per app (H2's Recover Last Session opened **another tester's** project
   from the shared `/tmp` – added after that); `xvfb-run -f <drive>/xauth`; `stop` now quits the app cleanly first
   (removes its in-use marks), then kills; new `crash` = kill -9 (its first version failed, so H2 used kill -9 by hand
   3×); `key NAME real` via `xdotool` for a render's Esc only; `browser.js` (Node Playwright, SwiftShader, laptop 1366 ×
   768 / `--phone` 390 × 844 with touch; serves local pages over http 127.0.0.1; steps click / tap / move / drag /
   wheel / key / type / wait / shot / reload; prints console errors).
2. **The container restarted at ~23:50** and killed H1 (part 1) and H4's first run. H1 was restarted as a continuation
   from its 30 saved marks and notes (results file kept); H4 was restarted fresh from her saved project (a stale
   `.inuse` was left there) – so A6 is "go on with the look pass after a restart", and her first run's answer is lost.
3. **H4 started while H1 still ran** (after the restart) – two apps on 4 cores, against "helper 4 after 1–3". No render
   ran twice at once (render lock).
4. **Both "PCs" of I2 run as the same user on the same machine name**, so the lock always says "In use by you … on
   this PC"; a real team sees the colleague's name and PC. Rows 3 and 4 do not depend on it.
5. **H3's first round** was under 20 minutes per job and was resumed; its phone failures were a reused browser folder
   (method), fine with a fresh one. H3 cut the step "Boom up" to 0.08 s to get any video on 4 cores.
6. **H4 used Blender knowledge** (Ctrl+A in text fields, Ctrl+S, the Shading workspace) – Sanne is an animator who
   knows Blender, so this is in role; job 2 got only 7 minutes (shot budget used up by job 1).
7. **Rule check:** no helper read app files, settings or `app.log`; H2 listed the share's Backups folder and read one
   `.inuse` file once (a file on the share, as an IT person would).
8. **Numbers:**

| helper | wall time | shots | tokens | tool calls |
|---|---|---|---|---|
| H1 Bram | 23:02–23:50 + 23:56–00:22 | ~175 (part 2) | 289,689 (part 2) | 368 (part 2) |
| H2 Ria | 23:02–23:37 (14 + 21 min) | ~157 | 310,714 | 335 |
| H3 Mark | 23:01–23:31 + resume | ~127 | 273,296 | 226 |
| H4 Sanne | 23:56–00:23 (20 + 7 min) | ~172 | 279,159 | 334 |

App waits: the tour made in 279 s; Go 15–35 s; imports ~15 s; Draft still ~1.5 min ("About 1 min left"); 3D page
export 22.5 s; Time test 90.7 s a frame (Draft); house bake ~30 s (the panel said "about 34 min").

### 8. Fix tasks grouped by lane

Files held now (TASKS.md + `git branch -r`, 4 Dec 00:3x): **0287** (`core/cad_materials.py`, materials library,
`blender/logic.py` groups), **0350b** (`build.py`, `logic.py` `upgrade_looks`, `materials.py`, `rule_sets.py`), **0304**
(`tour.py`, `lessons/`, learning), **0362** (surroundings, assets pack), **0402** (sea, `surroundings.py`), **0482** open
(`panel_cache.py`, side-panel lines).

| F | rows | lane | files | when | model · effort |
|---|---|---|---|---|---|
| **F1** Sort parts keeps an own material | 1, 24 (part box), 14 | Looks | `blender/logic.py` `apply_rules`, `blender/materials.py` `assign`, `blender/material_picker.py` `blender_materials`, `tests/test_rules*.py` | after **0350b** and **0287** (both hold `logic.py` / `materials.py`); P7 decides "leave alone" vs "ask" – the warning is needed either way | Sonnet · Medium |
| **F2** share messages | 3, 4, 28 | Project files | `blender/project_lock.py`, `blender/project_name.py` | can start | Sonnet · Medium |
| **F3** newer project copy | 2 | Project format | `blender/compat.py` | after P5 | Sonnet · Medium |
| **F4** Client view leftovers | 6, 19, 26 (Space), 16, 25 | Client view / keys | `blender/ui_tour.py` (poll), `blender/ui_topbar.py`, `blender/lock.py` | `ui_tour.py` after **0304** (it holds the hub); the rest can start | Sonnet · Medium |
| **F5** big screen | 8, 9 | Panels / windows | `core/window_place.py`, `blender/ops_make.py`, `blender/ui_left.py` | after your PC check of the place + P3 | Opus · Medium (Windows code) |
| **F6** cylinder picking | 5 | Motion | `blender/cylinders.py`, `blender/ops_cylinders.py`, `blender/ui_motion.py` | can start | Sonnet · Medium |
| **F7** tour stops 87 / 91 / 98–104 / 117 / 118 | 11, 12, 20, 21, 22 | Learning hub (tour) | `blender/tour.py`, `blender/ops_toolbox.py` | after **0304** (`tour.py`) | Sonnet · Medium |
| **F8** tester entry name | 13 | Learning hub | `blender/ops_tour.py`, `blender/ui_topbar.py` | with F4 or F7 | Sonnet · Low |
| – | 7, 10, 18, 26 (folder) | – | – | owner's picks P1, P2, P6, P8 (the long-video warning of row 10 is a fix once P2 is picked) | – |
| – | 15, 17, 27 | – | – | your PC first (15), a repeat (17), small (27) | – |

**Tested and measured:** four persona helpers in the real app (v0.2.340) – 6 jobs + tour pass 4, ~3 h of helper time,
~630 shots, ~1.15 M tokens; W's repeat of stop 87 (Blender as a module, `tour.apply`: tools present, first change at
frame ~5,100); W checked Ria's files (original 360,229 B untouched, the copy keeps 2 / 0.2.361) and Mark's Client-view
File menu (only Save + Unlock…) and hub stops panel; code reads for rows 1, 2, 3, 4, 6, 12, 13, 14. Machine: the 4-core
web machine, no graphics card.

**Runs:** none – every push touches only `tasks/` and `TASKS.md`, with `[skip ci]`.

**Subagents:** four persona helpers (general-purpose; H1 and H3 Sonnet · Medium, H2 and H4 Opus · Medium), each with only
its brief (0436's template + wave 1–2's lines: app.log off-limits, no brackets in names, ≥ 20 min / 30 shots per job,
the rule check, Draft and the render lock alone, `key ESC real`, the K-list of known rows); none read code or wrote to the
repository. H1 and H4 were started a second time after the container restart. Re-done after them: rows' causes by code
read, stop 87 repeated by W, Ria's files checked.

**Open points:**
- A7b (drawn hoses on an arm) is only half done – run it again alone in the next wave.
- Row 8 (window place) and row 15 (logo) need your PC; row 17 a repeat.
- The driver additions (`--home`, `TMPDIR`, clean `stop`, `crash`, `real`, `browser.js`) live outside the repository.
- `coverage.py` has 8 functions without a job (section 6).
- Branch: `claude/dazzling-pascal-lfrc9a` (pushed; the same files are on `main`) – it can be deleted once read.

**Owner's check:** the picks P1–P8; on your PC: open Make > Picture on your 2560 × 1440 screen – does the window open
next to the Make button and is the text readable at 100 %?
