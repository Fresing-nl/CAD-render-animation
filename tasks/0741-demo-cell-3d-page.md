# 0741 – Demo 3D page: the automated cell (robot loads the mill, two blocks cut) from the 0594 prototype

**Who:** worker · **Status:** done – waiting for the owner (page on the branch) · **Branch:** `demo/0741-cell-3d-page` (made from
`claude/pensive-volta-4anr74`, study 0594's branch; **never merged**)
**Started by:** lead, 14 Dec 2026 23:4x – owner: "the test with a CNC mill and a robot arm – could that be made into a
3D web page?" · **Model:** Opus · effort Medium · **Place:** Claude Code on the web
**Area:** only the branch `demo/0741-cell-3d-page` (0594's prototype as it is, plus a script in `tasks/0741/`).
Pushes to `main`: this task file and its TASKS.md row only, each `[skip ci]`.
**Not:** no app change on `main`, no `[full run]`, no version, no claim, no merge. The real features are 0591's R0–R5
(robots), 0592's K0–K3 (belts) and 0594's cell clock – a later build. Never the Fresing 400; only the invented models of
the prototype (test mill, 0591's invented robot, belts, blocks, fence). Neutral names.

## Goal

One offline 3D page (the app's own "3D page" export, a single `.html` file) of 0594's invented cell that a sales
audience understands without words: the infeed belt brings a raw block, the robot opens nothing by hand – the mill's
doors open, the robot loads the vise, the doors close, the mill cuts (the material really goes), the robot unloads the
finished part onto the outfeed belt; the second block follows. Turnable, zoomable, the Film plays the whole cell, and the
page's sliders / stop chips show what the app's export gives today. Plus 3 pictures of the page (2560 × 1440).

## Facts (from study 0594 – check, don't trust)

- `tasks/0594-study-automated-cell.md` "The prototype" (line ~165) and `tasks/0594/proto/` on
  `claude/pensive-volta-4anr74`: `make_cell.py` writes the cell as one STEP (74 parts); `cell_bpy.py` imports it with
  the app's functions, makes the joints, sets the mill up as the app's CNC machine (work zero on the vise), builds the
  mill's steps (Run G-code twice, Move joint for vise and doors), keys the robot and the blocks with the app's key writer,
  and cuts the blocks (the second = the app's own workpiece; the **first is cut by a frame handler of the prototype** –
  the 3D page will not see that one unless you bake it).
- Numbers there: the cell is 170.3 s = 4,258 frames at 25 fps; a part cycle 79.8 s.
- The app's 3D page: `blender/web3d.py` (+ `core/web3d_keys.py` for keyed motion, `core/web3d_stock.py` – 0575 – for
  the cut stock, the Film, lead-motion sliders). Read their docstrings first; export from the app's own operator /
  function, as a user would.

## Do

1. Branch `demo/0741-cell-3d-page` from `claude/pensive-volta-4anr74`; merge `main` into it first (the page export has
   changed since 10 Dec) – if that conflicts beyond `tasks/`, branch from `main` instead and copy `tasks/0594/proto/` in.
   Run the prototype once (bpy module) to know it works.
2. **Findings first (15 min):** export the cell as it is and write down what the page shows and what is missing (the
   robot's keyed motion? the doors? the blocks riding the belts and the gripper? the cut on both blocks? the Film length
   / page size?). Say in the report which of these the export handles today.
3. **Make it whole, on the branch only:** what is missing, fix in the scene (e.g. bake the first block's cut as the app's
   workpiece does, so both blocks cut on the page), not in the app's code on `main`. If a gap needs an app change, say
   so in the report as a row for the lead – don't build it here.
4. **Size and speed:** the page should open in Chrome / Edge on a normal laptop. If the whole 170 s cell makes it too big
   (aim ≤ 40 MB, the report says the size), keep one full part cycle (~80 s) with both blocks visible and say so.
5. **Look:** a neutral light background, the cell centred, a good starting view (the robot and the open mill both seen),
   the app's standard page looks. Check it in headless Chromium: it opens, the Film plays, no console errors; take 3
   pictures at 2560 × 1440 (start view, the robot in the mill, a finished part on the outfeed belt).
6. Push to the branch: `tasks/0741/cell.page.html`, the pictures in `tasks/0741/img/`, the script that made it
   (`tasks/0741/make_page.py`), and the report at the end of this file (on the branch; copy this file with the report to
   `main` last, `[skip ci]`). End with "WAITING FOR YOU: the page is on `demo/0741-cell-3d-page`".

## Done when

- [x] `tasks/0741/cell.page.html` on the branch: opens offline, turns / zooms, the Film plays the cell (both blocks cut,
      or one cycle – said why), no console errors in headless Chromium
- [x] 3 pictures checked by you at full size; the page's size, the export time, the Film's length in the report
- [x] "What the export handles today / what it missed" as a short table – rows for the lead where the app needs work
- [x] Report filled in; nothing merged

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 14 Dec 2026 (Opus · Medium).

**What was made** (branch `demo/0741-cell-3d-page` = 0594's branch + `main` merged in; nothing merged anywhere):
- `tasks/0741/cell.page.html` – **2.33 MB**, one file, opens offline. The whole cell, **170.3 s** (4,258 frames at 25 fps),
  both blocks: infeed → robot → doors open → vise → doors close → **the cut (material goes)** → robot → outfeed, twice.
  The Film (▶ camera button) plays the whole cell with three camera moves per part; three saved views (1 Whole cell,
  2 Robot at the mill, 3 Outfeed). No cut to one cycle needed (aim was ≤ 40 MB).
- `tasks/0741/make_page.py` – builds the cell with 0594's prototype (`cell_bpy.build`) and exports with the app's own
  `web3d.export` (what Export… calls). On top of the prototype it adds, in the scene / the script only: 3 cameras + 8
  Camera steps (Move to) in the animation before Build (→ the app's Animation camera → the Film); block 1's cut written
  on the page (below); the safety fence hidden (it stands in front of every good view).
- `tasks/0741/check_page.js` (headless Chromium check + pictures), `check_result.json`, `numbers.json`,
  `img/1_start_view.png`, `img/2_robot_in_the_mill.png` (11.5 s: block 1 going into the vise),
  `img/3_finished_part_on_outfeed.png` (90 s: block 1 with pocket and holes) – 2560 × 1440, checked at full size.

**Tested and measured** (web machine: 4 cores Intel Xeon 2.1 GHz, Blender 5.2.3 as the venv's bpy, no graphics card;
Chromium headless with software WebGL):
| What | Measured |
|---|---|
| Prototype after merging `main` | runs as in 0594: 14 joints, G-code 53.2 s, cell 170.3 s, tool point vs plan 0.002 mm, bake 21 s |
| STEP + import + build + keys + both cuts | 19.5 s |
| **Export** (app's `web3d.export`, animation on) | **73.5 s** (block 2's cut read 9.1 s, block 1's 13.5 s) |
| Page | **2.33 MB** (model 1.6 MB: 72 parts, 15,702 triangles, 7 textures; each block's cut 0.31 MB; Film 11 KB, 344 keys) |
| Opens in headless Chromium | 2.1 s to ready; **no console errors**, no page errors |
| Film | on, plays (camera moves with the time); length 170.3 s |
| Both cuts on the page | checked by eye at 100 s and 170 s: both blocks show the pocket and the 4 holes |

Playing speed in headless Chromium is not a measure (software drawing: 1.1 s of film per 3 s at "Phone" quality); a
laptop with a graphics card was **not** tried here – the owner's PC is the check.

**What the export handles today / missed:**
| Part of the cell | Today's export | Here |
|---|---|---|
| Robot's keyed joints (A1–A6, fingers) | ✔ plays | – |
| Mill X/Y/Z, vise, doors (Build's steps) | ✔ plays | – |
| Blocks riding belts → gripper → vise → gripper → outfeed (keyed world places) | ✔ plays | – |
| Cut of the app's workpiece (block 2) | ✔ (task 0575 `fr_stock`) | – |
| **Cut of a second block** (block 1) | ✘ shows the raw block all film long | script runs 0575's recorder on the prototype's own timeline and writes it on block 1's node – **app gap = 0594's CL1** |
| Film | only with a built Animation camera – the prototype had none | 3 cameras + Camera steps added before Build |
| Page size for 170 s | ✔ 2.3 MB | – |
| **Start view** | ✘ always the page's own orbit of the whole model; the export cannot pick a saved view as the start (only `?orbit=` / `?at=` in the link) | the home view shows the whole cell – fine here |
| Page title | the file name ("cell") | – |

**Open points for the lead:**
- Row CL1 (every workpiece cut) should include the **page**: `web3d_stock.add` for each workpiece – ~15 lines once
  `machining` has a list (`make_page.py` `stock_of` is the shape of it).
- Row (small, web 3D lane): "start on saved view N" as an export choice – a sales page wants to open on its best view.
- Row (small): the page title could be the project's / animation's name instead of the file name.
- The robot is drawn in a pale white that washes out near the camera on the page (Live light) – a look choice, not a fault.
- Nothing merged; the branch can be deleted when the owner has the page.
