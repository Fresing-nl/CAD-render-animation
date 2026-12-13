# 0606 – Own lifting gear O2: the "Make lifting gear" window

**Who:** worker · **Status:** open – can start (0605 and 0525 merged) · **Branch:** `task/0606-own-gear-window`
**Started by:** lead, 11 Dec 2026 (from prep P0606, `tasks/0606_prep/`) · **Model:** Opus · effort High
**Area:** new `blender/own_gear.py`, `own_gear_view.py`, `ops_own_gear.py`, `ui_own_gear.py`; shared: `props.py`
(additive), `prefs.py` + `ui_settings.py` (one row), `ui_lifting.py` (one button), `ops_setup.py` / `panels.py` /
`ops_make.py` (one line each), the function list, places, tour (`tour_sets/lifting.py`), PC check, guide. Registration:
a `CLASSES` tuple (task 0585e – never `__init__.py`'s list).
**Not:** `gear_window.py`, `ops_gear.py`, `gear_nodes.py` (0604), `core/lifting_own.py` (0605's – a fault there goes
back to the lead), `core/lifting_shapes.py` / `lifting_wrap.py` (0602 / 0603).

## Lead's review (11 Dec) – read first

**Owner's answers (11 Dec 17:23):** he said "Continue" to the ★ defaults the lead put to him – taken as his answers; if he changes one, the lead adds it here before the piece it touches starts.
- **Q1 sling angle:** both in a drop-down beside the number, as the prototype – **"from the plumb" first** (the
  default); the plate's own wording is typed as it reads.
- **Q2:** gear made from parts in the project and saved to the library keeps its model as an app-written `.glb` beside
  the item – yes.
- **Q3:** adjustable spreader positions are **named by their width** (4 m, 3 m, 2 m); a name stays editable.
- **Q4 – added to this task:** a gear used once or saved opens again in the same window from its card (**Edit…**),
  keeping its points and WLLs (0605's `LO.read`); saving over a library item asks first. One more Done-when line
  below.
- Wave 0 since the prep: the tour stop goes in `tour_sets/lifting.py` (0585d3); classes by `CLASSES` (0585e);
  `pccheck/checks.py` and `core/functions.py` are still one file each – if 0585d1 / 0585d2 merge first, follow their
  paste line (new area / family files).
- 0603 (slings, `claude/elegant-ramanujan-jkmpxe`) and 0617 / 0637 / 0647 wait for the owner's picture OK; whoever
  merges second merges `main` first.

## Goal

The owner makes his own lifting gear (a spreader, a lifting frame, a yoke) from its STEP file or from parts already in
the project, in one window that fits his 1080p screen: the app proposes where it hangs and where loads hang, he types
the WLL from the plate (one per hole position for an adjustable spreader) and clicks **Use once** – or **Save to my
library**, whichever he made the default in Settings.

## Background

- Study 0505, picks `1 both · 2 proposed · 3 use-once · 4 four · 5 model-or-plate`; the owner's note: the default of
  pick 3 changeable in Settings; fits 1080p (steps fold); a WLL per hole position and a top sling angle limit; his check
  = one of his own gear models on his PC.
- 0605's core: `tasks/0605/OWN-GEAR-API.md`, `core/lifting_own.py`, the test gear `test_gear_*.step` (invented).
- **Start from the prototype** on branch `prep/0606-own-gear-window` (32 / 32 real-app checks on the web machine):
  `git checkout origin/prep/0606-own-gear-window -- fresing_render/blender/own_gear.py fresing_render/blender/ops_own_gear.py fresing_render/blender/ui_own_gear.py tools/ui_test_own_gear.py`,
  then take its small shared-file lines by hand (`git diff origin/main origin/prep/0606-own-gear-window -- fresing_render/blender/props.py …`).
  Do **not** merge the prep branch (it holds 0605's branch as of 10 Dec).
- Design, measurements, interfaces, saved fields, risks: `tasks/0606_prep/DESIGN.md`; pictures `tasks/0606_prep/img/`.

## Design (the worker commits the final split here before spawning)

- The state API `own_gear.py` (DESIGN 4.2) is fixed first; the window and its drawing move to `own_gear_view.py`.
- Subagents (at most 3 at a time, `isolation: "worktree"`, first line of each brief: "`git merge task/0606-own-gear-window`
  in your worktree first"): **B** the gear's view (`own_gear_view.py`), **C** the page + operators (`ui_own_gear.py`,
  `ops_own_gear.py`), **D** independent tests written from DESIGN.md and this brief by an agent that did not write the
  code (`tests/test_own_gear_independent.py`, new real-app checks) – its findings go back to B / C; **E** guide text
  and pictures at the end (`sonnet`). Shared files stay with the worker.

### Final split (worker, 11 Dec)

- `blender/own_gear.py` – the state API (no window): `start_file` / `cancel_file` / `poll_job` / `read_file_now`,
  `take_objects`, `take`, `fill_fields` / `sync_fields`, `toggle`, `click_ray(origin, direction, click_as)`,
  `snapshot` / `undo` (50), `set_position`, `checks`, `step_done`, `first_open`, `advance`, `picture`,
  `use_once(scene)`, `save_library(folder)` (json + `.glb` in the item's frame with its round faces + `.png` + the STEP),
  `edit_project(scene, name)`, `edit_library(path)`, `in_project`, `library_target`, `is_own`, `hole_rays`.
- `core/lifting_own_model.py` – the `.glb` beside a library item: `write_glb`, `read_glb`, `runs`, `tri_axis_of`.
- `blender/own_gear_view.py` – the window: `open_window`, `layout_step`, `dress_view`, `frame`, `close`, `fit_size`,
  drawing, `hover_event`, `click`, keys; `register()` puts `WindowManager.own_gear_fields` on.
- `blender/ops_own_gear.py` – fields + operators (`fresing.own_gear_open / close / file / cancel / selected / step /
  tick / position / keep / edit / remove`, `frowngear.hover / pick / undo`); `ui_own_gear.py` – the page.
- B and C were done by the worker (the prototype held them; a split into subagents would have cost more than it
  saved); D = independent tests by a subagent; E = guide text by the worker.

## Done when

- [x] **Make lifting gear…** opens the window from 8 Lifting plan > Equipment; its size and place are kept; it fits
      1920 × 1080 at UI scale 1 (measured: the window ≤ 1920 × 1000 px with its title bar); at a larger UI scale it is
      capped to the main window and the page scrolls.
- [x] **Door 1:** *Pick a STEP file…* reads the file in the background (draft, `ImportJob`; nothing enters the project;
      progress in the page, Cancel); **door 2:** *Use the selected parts* takes the selected parts and their children.
- [x] The gear's own view shows only the gear (every object type off in that view); points proposed and ticked by
      0605's finder (green top, blue bottom, CoG); hovering a round hole lights it; a click ticks / unticks a point or
      adds a hole; a click on nothing says why in a line; **the window's own Ctrl+Z** undoes each click (50 steps);
      Ctrl+Z over the main window is Blender's.
- [x] Steps 1–5 fold, one open at a time, and the page opens the first step not done by itself; "6 Keep it" is always in
      view with at most two red and two amber lines from `LO.checks`.
- [x] 4 WLL and mass: the WLL is typed (red until typed, never guessed), **one per position** for an adjustable
      spreader (positions proposed by `LO.propose_positions`, named, the other positions' holes shown dim); own mass
      from the model, mass on the plate; **top sling angle limit** (as the owner answers DESIGN question 1).
- [x] **Use once** adds one `FROwnGear` row (data = `LO.project_copy`, the model as a mesh of the project, no object) in
      **one undo step**; **Save to my library** writes the item (format 1.1) + its STEP (door 2: + the model as the owner
      answers question 2) into Mine's "Lifting equipment" (`locations.save_folder("lifting")`); a name already there asks
      before it replaces.
- [x] **Settings > General > Own lifting gear:** which of the two is the default (`prefs.own_gear_keep`, default *Use
      once*), kept over a restart; the page shows the default first and blue and says where to change it. (A registered
      section if 0585f is on `main`.)
- [x] **Edit…** on a used or saved gear's card opens it in the window with its points and WLLs (lead, owner's Q4);
      saving over a library item asks first.
- [x] The gear's picture is made from its model (`gear_pictures.draw`) and shown in step 5.
- [x] Saved fields in `tests/data/compat/fields.json` (DESIGN section 5); the window-manager pointer has no `fr_` name.
- [x] `tests/test_own_gear.py` (state API, no window) and `tools/ui_test_own_gear.py` in `TESTS` / `MIN_CHECKS`; the
      test points the Mine folder at a temp folder (DESIGN 7).
- [x] Function list entry (`lifting_own_gear`, family lifting, guide anchor, tour stop, PC-check line), `core/places.py`
      if the page counts as a panel there, tooltips (`tools/tooltip_report.py` clean for the new buttons).
- [x] Tour stop in the `lifting` set (the H-frame made and used once; check = 1 top · 4 bottom · 1 row); PC-check line
      `lifting.own_gear` (Full; state API in the background, the window only with a screen); `MIN_LINES_*` raised.
- [x] Guide: a section "Make your own lifting gear" with the window's picture (test gear only), search words, a guide
      question.
- [x] Independent tester (subagent D) ran; its findings fixed or listed.
- [ ] **Owner's check** (his PC, his own gear model, numbered steps in the report): the window fits his screen at his
      scale, the proposed points are right or fixed in two clicks, Use once works.
- [x] Report filled in, merged (section 2 order: `[full run]` → claim → catch-up → fast-forward → unclaim).

## Not in this task

- The rigging drawing the gear's own model, the set graph, "a newer one is in your library" (0607).
- The bore of each hole / the shackle fit (0608: importer, `CACHE_VERSION`).
- The gear window (0546) and its nodes (`gear_window.py`, `ops_gear.py`, `gear_nodes.py`: 0604 works there) – only, after
  0604 is merged, a *Make lifting gear…* button on its cards strip if the lead wants it here.
- `core/lifting_own.py` (0605) – a fault found there goes back to the lead as a follow-up, not fixed on the side.
- The shared window table (DESIGN 4.4) unless the lead puts it in this task.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, branch `claude/vibrant-goldberg-mtw1g5`, 11 Dec 2026.

**What changed:**
- **The window** – `blender/own_gear_view.py` (the window, its layout, the gear's own 3D view with every object type
  off, markers, hover, clicks, the window's Ctrl+Z, `fit_size` = capped to the main window at any UI scale),
  `blender/own_gear.py` (the state API without a window: both doors, clicks along rays, 50 undo steps, fields, steps,
  picture, Use once, Save to my library, Edit… from the project and from the library), `blender/ops_own_gear.py`
  (the fields on the window manager `own_gear_fields`, 12 operators), `blender/ui_own_gear.py` (the page: steps 1–5,
  one open, the first not done opens by itself; "6 Keep it" always there, ≤ 2 red + 2 amber; point lists paged by 8),
  `core/lifting_own_model.py` (the app-written `.glb` beside a library item: model + round faces, owner's Q2).
- **Shared files:** `props.py` (`FROwnGear`: data, mesh, name, revision; `FRLifting.own_gear`), `prefs.py`
  (`own_gear_keep`, default Use once), Settings > General > Own lifting gear, 8 Lifting plan > Equipment (Make lifting
  gear…, "Own lifting gear in this project" with Edit… / X, Edit… on a picked library item made here),
  `ops_setup.PAGE_MARKS`, `panels.SIDE_MARKS`, `ops_make.place_key`, `__init__` (the view module's register).
- **Owner's answers:** Q1 sling angle with "from the plumb" first; Q2 `.glb` beside the item (door 2 has no STEP); Q3
  positions named by width, the name editable (kept through clicks); Q4 Edit… from the project and the library, a
  save over an item of the same name asks first.
- Tour stop `lifting_own_gear` (lifting set), PC-check line `lifting.own_gear` (Full), function `lifting.own_gear`,
  guide section `#lifting-own-gear` + picture (test gear only) + search words + a guide question, saved fields in
  `fields.json`, real-app test `owngear` (`TESTS` / `MIN_CHECKS` 30), `MIN_LINES_FULL` 252, `MIN_LINES_TOUR` 183.

**Tested and measured** (4-core web machine, invented test gear `test_gear_*.step`):
- Real app (`ui_test_own_gear.py`, Blender 5.2.3 under xvfb at 2560 × 1440): **32/32**. The window opens at
  1506 × 935 px with its title bar (fits 1920 × 1000); opened and laid out 3.65 s; the H-frame read + points 1.1 s
  (finder 19 ms), its picture 0.12 s; Use once 13 ms, 835 bytes of data + a 6,756-triangle mesh, no object, one undo
  step (Ctrl+Z / Ctrl+Shift+Z in the main window); the yoke from selected parts 0.12 s; Save wrote .json .glb .png
  .step; close and open again at the same size.
- `tests/test_own_gear.py` 8 + `tests/test_own_gear_independent.py` 97 (83 + 1 skipped as delivered, the rest the
  findings) – 104 passed, 1 skipped; the lifting / panels / settings / guide / functions / compat files 575 passed;
  tour stop and PC-check line (1.7 s) green locally.
- `fit_size`: 1920 × 1080 at 100 % and 125 % fit (tested); at 125 % the window is capped and the page scrolls.

**Subagents:** one – the independent tester (D, worktree), 97 cases from the brief / DESIGN / 0605's API. Its **10
findings, all fixed** (their tests now pass): (1) typed position WLLs lost when a top point was unticked and ticked
again, (2) a renamed position lost its name and WLL after any click – positions are now remembered by their load
points; (3) Ctrl+Z after a switch of "What it is" kept the new kind; (4) a name of only dots and (5) a 300-character
name gave a traceback / raw OSError – a red check "the name needs a letter or a digit" / "at most 80 characters";
(6) a truncated `.glb` and (7) a `.glb` from another program crashed Edit… – now refused in words; (8) negative axis
indexes in a `.glb` are dropped; (9) Ctrl+Z of a click wiped a WLL typed after it – typed values stay; (10) a click
in a hollow beam's tube added a bolted-joint pattern as a lift point – a click passes patterns over (the list still
adds one on purpose). Also from its notes: the "What it is" drop-down's items are kept alive (Blender's dynamic-enum
pitfall).

**Runs:** 4 full / catch-up runs. (1) `[full run]` red: the PC-check line's `since=` above the app's version before the
claim, tour versions / the split tour's dump not recorded, the left panel's test listing the window's page, my test
registering the add-on without unregistering (the next file in its piece failed), the idprops guard. (2) `[full run]`
red only by two skipped tests in one piece (one allowed): the independent file's skip removed. (3) `[full run]` green.
Claim waited ~1 h behind 0603 and 0617 (0.2.466). (4) merge of `main` (0585a: the count lists gone – `META` header on
`ui_test_own_gear.py`, 32 checks): full run, `quiet` and `lessoni` red on the runner, both green locally on the merged
code (148/148, 38/38); the two failed jobs re-run green. `main` then moved by task files only: merged again, fast-forward.
Leftover branch: `worktree-agent-af72d0a1178a87178` (local only, the tester's worktree; never pushed).

**Open points / follow-up tasks:**
- The hollow beam's Ø219 flange bores cannot be clicked (no round face has their centre – the importer's "largest
  radius per axis line", 0608); they can be added from the grey list.
- Twelve other modals still pass Ctrl+Z through while changing IDs (task 0565's list) – unchanged here; this window
  changes the project only through its two Keep buttons (one undo step each).
- **Owner's check** (his PC, after the update):
  1. Open your project, then **8 Lifting plan > Equipment > Make lifting gear…** – a window opens beside the main
     one; it should fit your screen without hanging off the bottom.
  2. Press **Pick a STEP file…** and pick the STEP file of one of your own spreaders or lifting frames. After a few
     seconds it shows on the right with green (top) and blue (load) markers.
  3. Check the points: click a wrong marker to untick it, click a hole to add one; **Ctrl+Z** over the window takes a
     click back.
  4. Type the **WLL** from its plate in step 4; step 6 then shows **Use once** in blue.
  5. Press **Use once** – the gear is listed under "Own lifting gear in this project" in 8 Lifting plan > Equipment.
  Tell the lead: did it fit, were the proposed points right (or how many clicks to fix), and did Use once work.
