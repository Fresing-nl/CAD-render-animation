# 0741 – Demo 3D page: the automated cell (robot loads the mill, two blocks cut) from the 0594 prototype

**Who:** worker · **Status:** open – can start · **Branch:** `demo/0741-cell-3d-page` (made from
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

- [ ] `tasks/0741/cell.page.html` on the branch: opens offline, turns / zooms, the Film plays the cell (both blocks cut,
      or one cycle – said why), no console errors in headless Chromium
- [ ] 3 pictures checked by you at full size; the page's size, the export time, the Film's length in the report
- [ ] "What the export handles today / what it missed" as a short table – rows for the lead where the app needs work
- [ ] Report filled in; nothing merged

## Report (filled in by the chat that did the task)

**Chat / date:**

**What was made:**

**Tested and measured** (name the machine):

**What the export handles today / missed:**

**Open points for the lead:**
