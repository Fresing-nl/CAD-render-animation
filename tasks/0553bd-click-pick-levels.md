# 0553b + 0553d – Click pick T2 (the level row) and T4 (big levels fast)

**Started by:** lead, 11 Dec 2026 (study 0553 picked 7 Dec 15:37, all ★; 0553a done .423; prep P0553bd `tasks/0553bd_prep/` – DESIGN, results, header pictures; prototype on `prep/0553bd-click-pick`) · **Pieces and models:** each one's header below.

## Lead's review (11 Dec 2026) – read first

**The owner's answers (10 Dec 23:4x, DESIGN.md §6 – all ★):**
- **Q1 a big level without Blender's selection:** **not now** – 0553d makes the app's part fast and puts a Stress line
  on the owner's PC; he decides after those numbers.
- **Q2 deeper than 3:** keep the row Part · Sub · 1 · 2 · 3 · Top; the breadcrumb shows any depth and its crumbs pick it.
- **Q3 2 Structure's old field:** remove `pick_mode` too (before the baseline – no upgrade; a project that had Part opens
  with the user's level).
- **Q4 Page Up / Down after a sub-assembly picked in the list:** up / down from that sub-assembly; down does nothing.

**Order:** **0553b ∥ 0553d** – both can start now, side by side (DESIGN.md §4): 0553b only adds functions, 0553d changes
the select path – different functions in `pick.py` and `logic.py`. Whoever merges second merges `main` first.
0553c (Alt+click list) follows after 0553b.

**Running beside them (11 Dec 22:4x):**
- 0553b: `blender/lock.py`, `prefs.py` neighbours – **0647** (queued) changes `lock.py` / `ui_settings.py`; `blender/ui.py`
  – **0637** (running); `blender/props.py` (`pick_mode` out) – **0604a, 0627b, 0637** add their own classes. Different
  functions; whoever merges second merges `main`. The 3D view's header: the row goes beside 0519's / 0564's buttons –
  0647's switch lives in the **top bar**, not this header.
- 0553d: the Stress / Heavy line goes in `pccheck/lines/<area>.py` (0585d1) – **0627b** adds a Heavy line too; one
  line each.

**For every piece (lead, 11 Dec):**
- **Wave 0 is in** (0585c .451, 0585d3 .452, 0585e .454, 0585d1 .468; 0585d2 queued 11 Dec 22:04): a tour stop goes
  in its own `blender/tour_sets/<set>.py`; a PC-check line in `pccheck/lines/<area>.py`; function entries in
  `core/functions/<family>.py` once 0585d2 has merged (before that in `core/functions.py`); classes by a `CLASSES` tuple
  (`blender/registry.py` finds the module); a new operator declares `fr_client_view` / `fr_form` on its class (0585c)
  instead of a line in `lock.ALLOWED` / `form_window.WINDOWS`. Where the draft below names `tour.py`,
  `pccheck/checks.py`, `core/functions.py`, `__init__.py`'s module chain or `lock.ALLOWED`, read it as these.
- **Re-check every name on `main` at the start:** the prep read 0.2.448 – 0.2.450; .451 – .468 have merged since.
- **The prep branch** is read with `git show origin/<prep branch>:<file>` – take what the draft names; never merge it.
- **CI (11 Dec, task 0653):** GitHub runs about 90–95 jobs at once (not Enterprise's 500); a full run is ~129 jobs and
  waits behind the others. Work with lane runs; push `[full run]` once, when the work is done.
- **The claim:** `git fetch origin && git merge origin/main` first (so you run the newest `tools/ci_status.py`), then
  `python3 tools/ci_status.py --claim --when-free` – never `--claim` alone (0584b's queue; on 11 Dec a branch older than
  0584b claimed past the queue with its old copy of the tool).
- **Saved data:** before the baseline only new fields under new names, enum items at the end with explicit numbers;
  refresh `tests/data/compat/fields.json` after merging `main` (others add fields too).

---

*Below: the prep's brief, checked by the lead. Where it differs from the review above, the review wins.*

# 0553b – Click pick T2: the level row Part · Sub · 1 · 2 · 3 · Top in the 3D view's header, the breadcrumb, Page Up / Page Down, kept per user

**Who:** worker · **Status:** open · **Branch:** `task/0553b-pick-row`
**Started by:** lead, 11 Dec 2026 · **Model:** Sonnet · effort Medium (Opus · Medium if Q4 or the header's width needs more
than the prototype's guess)
**Area:** `core/pick.py` (adds), `blender/pick.py` (adds `picked_depth`, `set_row`, `pick_depth`, two operators – **not**
`members` / `select_level`: 0553d), new `blender/pick_header.py`, `blender/logic.py` `pick_level` only, `blender/prefs.py`
(one EnumProperty), `blender/lock.py` (2 `APP_KEYS` rows, 2 `ALLOWED` names), `core/keys.py` (`OWN` + 2), `blender/ui.py`
(2 Structure's "Click selects" row out), `blender/props.py` (`pick_mode` – Q3), `core/functions.py`, `blender/tour.py`,
`pccheck/checks.py`, `docs/USER-GUIDE.md`, tests.
**Not:** the select path's speed (**0553d**), Alt+click "Pick from list" (**0553c**), `hover.py`.

## Goal

The owner chooses what a click picks in a row in the 3D view's header – Part · Sub · 1 · 2 · 3 · Top (start: 1, as
today) – sees where the pick sits in the model as a breadcrumb of buttons, and goes one level up / down with Page Up /
Page Down. The choice stays with him: every project, after a restart.

## Background

- Study 0553, owner's picks 7 Dec 15:37 (all ★): q1 row, q3 Page Up / Page Down (keys note: keep them, a user can change
  them in Settings > Keys; the text says "Fn + Up / Down on many compact and laptop keyboards"; never swap for `[` / `]`
  without asking), q4 breadcrumb, q7 per user, q8 2 Structure's row goes.
- 0553a (0.2.423) built the rule: `logic.chain_of`, `node_at`, `pick_level`, `pick_target`, `PICKED`; the app's own
  click `blender/pick.py`; `core/pick.py` `depth_of`, `next_depth`.
- **Prep P0553bd** (`tasks/0553bd_prep/`): DESIGN.md (files, interfaces, risks), `results.md`, header pictures. Take
  from branch **`prep/0553bd-click-pick`**: `core/pick.py` (ROW … `crumbs`), `blender/pick_header.py`,
  `blender/pick.py` `picked_depth` / `set_row` / `pick_depth` / `FRESING_OT_pick_step` / `FRESING_OT_pick_crumb`,
  `prefs.pick_level`, `logic.pick_level`, `tests/test_pick_level_row.py`, the prefs entry in `tests/test_click_pick.py`.
  Do **not** take its `members` / `select_level` / `Tree.members` (0553d's) nor its `_add_step_keys` (the keys go into
  `lock.APP_KEYS` here).
- **The store is `prefs.pick_level`**: `settings_store.py` (task 0283) keeps every preference in
  `fresing_settings.json` over a restart – no new file. Not a project field (nothing goes in `fields.json`).

## The work

1. Take the prototype's pieces (above); `logic.pick_level` reads `prefs.pick_level` (1 without preferences: a background
   Blender, a module test).
2. **Keys:** two rows in `lock.APP_KEYS` (`PAGE_UP` / `PAGE_DOWN`, Object Mode, `fresing.pick_step`, `up` True / False)
   and `core/keys.OWN["pick_up" | "pick_down"]` so Settings > Keys shows and changes them; `ALLOWED` gets the two
   operators (Client view: the row and the crumbs change the level; nothing is selected there).
3. **The header** (`pick_header.py`, appended to `VIEW3D_HT_header` – `quiet.swap` keeps appended items): "Pick:" + the
   row, then the breadcrumb of the active part's chain (picked crumb depressed, names cut at 22, the middle folded into
   "…" when narrow). Make the "…" a button that opens the folded crumbs (a small menu). Check the width guess
   (`OTHERS_PX`, `CHAR_PX`) in Full access and outside it at 1280 / 1600 / 2560 px and UI scale 1.0 / 1.25 (the prototype cut the last crumb off at 1600 px: measure the texts with `blf`, DESIGN.md §1.6); pictures in
   the report (cropped header strips).
4. **Page Up / Down** (q3): from what is picked, one level, the row follows (`core.id_of_depth`); stops at the ends.
   Q4 (lead): with a sub-assembly picked from the list and no part active.
5. **2 Structure** (q8): the "Click selects" row and its label go; one hint line "What a click picks: the row in the 3D
   view's header (Page Up / Page Down)". `props.pick_mode`: Q3 (★ remove; tour / PC check / stress set-ups that set it
   set the preference instead – `tour.py` ~l. 8647, `pccheck/checks.py` ~l. 9166, `pccheck/stress.py` ~l. 707).
6. **Every visible change** (CLAUDE.md 6): guide "What a click picks" (`click-pick`) – the row, the breadcrumb, the keys
   with the Fn note, a cropped header picture; tooltips; function entries (`structure.click_pick` → the header,
   new `view.pick_row`); tour stop `pick_row` (crane set: Top, then Page Down twice, a crumb); PC-check line
   `app.pick_row` (row → pick, Page Up / Down, a crumb, the preference read back); `docs/SEARCH-WORDS.md` ("level",
   "assembly level", "select parent") + a guide question.

## Tests

- `tests/test_pick_level_row.py` (pure: ids, steps, crumbs – from the prototype; add the "…" menu's list).
- `tests/test_click_pick.py`: every caller follows the preference; Page Up / Down / a crumb select the right node and
  move the row; a restart keeps the level (write + read `fresing_settings.json` with `FRESING_SETTINGS_FILE`).
- real app `tools/ui_test_click_pick.py`: the row's buttons clicked, Page Up / Page Down pressed, a crumb clicked, the
  Client view, Full access; a key changed in Settings > Keys still works.
- lane runs; one `[full run]` (an edit of `ui.py` runs full anyway); claim; merged; released.

## Done when

- [ ] the row in the header (every workspace + the Client view), the breadcrumb, Page Up / Page Down (changeable in
      Settings > Keys), the level kept per user over a restart, 2 Structure's row gone
- [ ] guide + picture, tooltips, function entries, tour stop, PC-check line, search words
- [ ] report with an **Owner's check** (≤ 5 steps: Top in the row and click; Page Down twice; click a crumb; restart the
      app – the row still says what he left) and the PC-check line to read
- [ ] TASKS.md: this row done, 0553c "brief by the lead (0553b done)"

---

# 0553d – Click pick T4: big levels fast

**Who:** worker · **Status:** open · **Branch:** `task/0553d-big-levels`
**Started by:** lead, 11 Dec 2026 · **Model:** Opus · effort Medium
**Area:** `blender/logic.py` (`Tree.members`), `blender/pick.py` (`members`, `select_level`'s body – **not** the new
functions of 0553b), `blender/hover.py` (the box index after a load, its own load handler), `pccheck/heavy.py` or
`pccheck/stress.py` (one line), tests.
**Not:** the header row and the keys (**0553b**), the overlay alternative (Q1 – only if the owner picks it), Blender's
own update and undo (measure them, do not try to change them).

## Goal

A click on a big level (a deck of the stress model, the 100k ship's accommodation block) costs only what Blender itself
costs, and the owner's PC tells how long that is.

## Background

- 0553a's report, "What 0553d must do": (1) a kept member list per node; (2) a faster select / deselect; (3) the hover
  box index after a load (0.85 s on the first click at 100k); (4) the redraw of a big selection on the owner's PC.
- **Prep P0553bd** (`tasks/0553bd_prep/DESIGN.md` §1, `results.md`): Blender's update after **any** selection change is
  the floor – 87–111 ms on stress whatever is selected (one object, 11,540, or `select_set` to the same value), ~8–9 µs
  per shown object (55 ms with half hidden; ~960 ms at 100k); the app's handlers add nothing. The click's undo step is
  50–58 ms on stress (also per file). The click's own work with the prototype: part 1.9 / level 1 10 / top 38 ms on
  stress. `select_all` operators are not faster than the loop.
- Take from branch **`prep/0553bd-click-pick`**: `Tree.members` (`logic.py`), `pick.members` and `select_level`'s
  "by difference" body. Its measuring scripts: `tasks/0553bd_prep/measure_select.py`, `measure_floor.py`,
  `measure_click.py`, `measure_undo.py`.

## The work

1. **Member lists** (`Tree.members`, kept with the Tree – dropped with it): the prototype's; a test that a re-parent
   drops them (`drop_tree_cache`).
2. **Select by difference** without `context.selected_objects` per click: keep the last click's set (`pick._SEL`) and
   compare; fall back to the full loop when the selection changed by another way (a box, a row). Skip `visible_get()` per
   object where the tree can say it (hidden parts are "disabled in viewports" – `hide_viewport`).
3. **The box index after a load** (`hover.py`, own `load_post` handler + an idle timer in steps of ~40 ms, as
   `_prewarm_start`): the first click on the 100k ship no longer pays 0.85 s. Not in a background Blender.
4. **Measure** on stress (bpy module, the scripts above) and, if the 100k ship can be made in the session (0465's
   generator, `claude/study-whole-ship-cad-hwl39x`), there: click → done at part / 1 / top, split into the click's own
   work, Blender's update, the undo step. Before / after in the report.
5. **The owner's PC:** a Stress (or Heavy) line `stress.click_level` – a click at level 1 and top on the stress model:
   the click's work, Blender's update, the undo step (`ed.undo_push` only when not in the background), each a
   `ctx.metric`; Blender's redraw of the selection measured in the real app (`wm.redraw_timer` with the regions tagged,
   CLAUDE.md section 8). Raise the line counts.

## Tests

- `tests/test_click_pick.py`: member lists = `descendants` on the test tree, dropped with the tree; by difference keeps
  the right selection after Shift+click, a row click, a box select (simulated), Undo.
- a speed test with a budget on an invented tree of ~10,000 empties (top level click ≤ 60 ms on the web machine).
- lane runs; one `[full run]`; claim; merged; released.

## Done when

- [ ] the click's own work at top ≤ 40 ms on stress and ≤ 150 ms on the 100k ship (if measured); no 0.85 s first click
- [ ] the numbers in the report: before / after, Blender's update and undo named as Blender's
- [ ] the Stress / Heavy line with the three numbers, so the owner's PC says what a big level costs there
- [ ] report with an **Owner's check** (run the PC check's Stress part; read `stress.click_level`) and a line for Q1
      (overlay or not) with the PC's numbers
- [ ] TASKS.md: this row done

## Report 0553b (worker, 11 Dec 2026, branch `claude/nice-meitner-8q36y8`)

**What changed:** the 3D view's header has the row **Pick: Part · Sub · 1 · 2 · 3 · Top** (start 1) and, next to it, the
breadcrumb of the picked part's chain (picked crumb pressed in, names cut at 22 characters; crumbs that do not fit fold
into a **…** button that opens a menu of them). Page Up / Page Down = one level up / down from what is picked, the row
follows, they stop at the whole model and at the part; after a sub-assembly picked in the 2 Structure list Page Up goes
up from it, Page Down does nothing (Q4). The keys are Fresing's own (`lock.APP_KEYS` + `core/keys.OWN` `pick_up` /
`pick_down`: Settings > Keys can change them; the text says "Fn + Up / Down on many compact and laptop keyboards").
The level is `prefs.pick_level` – kept per user over a restart by `settings_store`, no file of its own, nothing in the
project; `logic.pick_level` reads it (1 without preferences). 2 Structure's "Click selects" row and the scene field
`pick_mode` are gone (Q3; one hint line points to the header). The row + breadcrumb are in every workspace and the Client
view (`fr_client_view` on the two operators; there Page Up / Down only move the row). Files: `core/pick.py` (ROW,
`plan` – the fit as a pure function, `step`, `id_of_depth`), `blender/pick_header.py` (new), `blender/pick.py`
(`picked_depth`, `listed_depth`, `set_row`, `row_id`, `pick_depth`, `fresing.pick_step`, `fresing.pick_crumb`),
`prefs.py`, `logic.py`, `lock.py`, `keys.py`, `ui.py`, `props.py`; function entries `help.pick_row` (+ `structure.click_pick`
now on the header), tour stop `pick_row` (crane set), PC-check line `app.pick_row`, guide "The level row, the breadcrumb
and Page Up / Page Down" (`pick-row`, picture `docs/img/pick_row.png` from `tools/pick_row_pictures.py`), search words +
two guide questions. Tests that set `pick_mode` now set the row through `tests/pickrow.py` (a `conftest` fixture puts it
back to 1 after each test).
**Not taken from the prototype:** its `_add_step_keys` (the keys are in `lock.APP_KEYS`), `members` / `select_level`
(0553d). **Changed from the prototype:** the fold uses text widths measured with `blf` and the header's own buttons
measured once per mode (quiet 450 px, Full access 1060 px at UI scale 1) and degrades when it still does not fit: the
last crumb, then the top go into the "…" menu; the picked crumb always stays.

**Tested and measured (on the 4-core web machine, real Blender 5.2.3 under xvfb):** `tests/test_pick_level_row.py` (7),
`tests/test_click_pick.py` (row ids, Page Up / Down on a tree, a crumb, a sub-assembly picked in the list, the level
written to and read back from the settings file), real app `tools/ui_test_click_pick.py` 54 / 54 (Page Up / Down pressed
as keys, a crumb, the folded list, a changed key moves the operator), PC-check lines `app.pick_row` + `app.click_pick`
OK, tour stop `pick_row` + `click_pick` OK, guide tests. Header pictures (real app, a deep chain of 7 invented names):
quiet window at 1280 px – the top, the part and the middle go into "…", the picked crumb shows whole; at 1600 px the
top, the picked crumb and the part show, the rest fold; Full access at 1600 px the same, at 2560 px all 7 crumbs fit.
(The prototype cut the last crumb off at 1600 px.) Not measured: UI scale 1.25 (the widths are divided by the scale;
`blf` is asked at the scale) – look at it on your PC.

**Open points / follow-up:** 0553c (Alt+click list) can be briefed. The crane test model's chain is only 3 deep, so the
folded "…" menu is exercised by the pure tests and the invented chain only. UI scale 1.25 and a header with another
add-on's buttons: the room is an estimate – if a crumb is cut off at the right, Ctrl+wheel scrolls the header.

**Owner's check (5 steps):** 1. Update the app (Update now) and open a project with a model. 2. In the 3D view's header
find **Pick: Part · Sub · 1 · 2 · 3 · Top** – it should say **1** (green). 3. Click **Top** in the row, then click a
part: the whole model turns orange and the breadcrumb right of the row shows the chain with the model pressed in. 4.
Press **Page Down** twice (on a laptop: Fn + Down): each press picks one level down, the row follows; click a name in
the breadcrumb to pick that level. 5. Close the app and start it again: the row still says what you left. PC check:
open Fresing > PC check, run Full and read the line **app.pick_row** (should be OK).

**Merged 12 Dec 2026 as 0.2.481.** Runs: 6 full / catch-up runs. Failures that were real: stop title over 32 characters, the Client-view allow-list count, the tour-versions record, the colour inventory's row for `pick_header.py`. Not caused by the change: one lessons test and one cancelled runner (re-run), one drum test (1.5005 against 1.5, passes here). No version clash.

## Report (filled in by the chat that did the task) – 0553d

**Chat / date:** Claude Code on the web, 11–12 Dec 2026, branch `claude/friendly-wozniak-9ozmsr`.

**What changed:**
- `logic.Tree.members(node)`: the node and everything under it, kept per node with the part tree (dropped with it);
  `pick.members` uses it – no walk per click.
- `pick.select_level`: changes the selection only by the difference. The last click's selection is kept (`_SEL`)
  through its own update and through moves; any other update of the scene (another selection, the eye, Hide,
  objects added / removed, undo, load) drops it and the next click reads the selection again. Which objects may be
  selected is read once with `context.selectable_objects` (kept by the same rule) instead of `visible_get()` +
  `hide_select` per object; the sets are worked out in C (`intersection`, difference). Levels of ≤ 256 objects still
  ask their objects one by one.
- `hover.py`: the click says its update is only its selection (`own_selection`) – the boxes of the hover / click ray
  are kept through it (before, every click made them stale, so the next click's ray was Blender's whole-scene ray).
  The boxes are also made in idle pieces of ~40 ms after a load or an undo (`warm`, own `load_post`; not in the
  background). Note: task 0525's `view_nav` already makes them in one go when the view stands still after a load;
  whichever comes first, the other sees them made.
- New Stress line **`stress.click_level`** (`pccheck/stress.py`, after `stress.hover`): a click on the model's deepest
  part at level 1 and at the top, 3 times each from the part alone – the app's work, Blender's update; and in a second
  Fresing Render with a window (`pccheck/click_child.py`, plain bpy, as `orbit_child.py`) Blender's redraw of the
  selected level and the click's undo step. `since` = 0.2.469 now, raised to the claimed version at the claim.
- CLAUDE.md section 8: what made the boxes stale, `selectable_objects`, `select_set`'s floor.

**Tested and measured** (web machine, 4 cores, no graphics card; Blender 5.2.3 as a module unless "window"):

| Model | | before (main) | after |
| --- | --- | ---: | ---: |
| stress topside (11,542 objects, Draft) | click's work, part → level 1 (3,699) | 8.5 ms | 5.3 ms |
| | click's work, part → top (11,540) | 27.7 ms | 15.4 ms |
| | the next click's ray | 13 ms (Blender's ray, every click) | 0.55 ms (boxes) |
| | Blender's update after the click | 72–91 ms | same (Blender's) |
| 100k ship (0465's maker, 101,782 objects, Draft) | click's work, part → level 1 | 91.5 ms | 50.8 ms |
| | click's work, part → top (101,780) | 256 ms | 152 ms |
| | the next click's ray | 117 ms (every click) | 3.1 ms |
| | first ray after opening | 114–135 ms | 3.0 ms once the idle boxes are made (11 pieces, 0.56 s in all, longest 89–97 ms) |
| | Blender's update after the click | 759–772 ms | same (Blender's) |

- Medians of 10 parts (5 deepest + 5 middle), each click from the part alone. "Done when" top ≤ 40 ms on stress: 15 ms
  ✔; ≤ 150 ms on the 100k ship: **152 ms – just over**. What is left is Blender's own `select_set`, ~0.9 µs an object
  (~95 ms for 100k; no faster way exists – `select_all` costs the whole update inside), plus ~40 ms of set work.
- Blender's part with a window (`click_child.py`, real Blender under xvfb, software drawing – the owner's PC draws on
  the RTX 3090): stress update 71 ms, **undo step 43–44 ms**, redraw of the selection 0.40 s (part) / 0.44 s (level 1) /
  0.57 s (top). The redraw here is software drawing and says nothing about the PC – that is what the line is for.
- Tests: `tests/test_click_pick_fast.py` (24: member lists = descendants, kept, a big child's list kept, dropped at a
  re-parent; by difference after Shift+click, a box select, a row, the eye, a move, undo / load; hidden and not
  selectable parts both ways; the boxes kept through the click's own update only, for one update, 2 s; made in pieces =
  made at once; started again on a change; nothing in the background; a top click on 10,111 objects 14–16 ms against a
  budget of 60; the line's command, numbers, levels; the child in a real window). Locally green: the click-pick, hover,
  stress, panel-cache, tree tests (137) and the real-app `clickpick` test (42/42). The Stress line in the real installed
  app (`tools/ci_stress.py --small`, only its 3 lines): OK, top redraw 269 ms, undo 8 ms on the small model.
- Runs: 2 full runs. Run 1 (48894890837) red on one test: `tests/test_pccheck_split.py`'s frozen dump of every PC-check
  line must be written again by a task that adds a line (`python tests/test_pccheck_split.py --write`). Run 2
  (48898971877) green – it waited ~1 h for runners (GitHub ran ~7 jobs at a time that night).
- **Merged 12 Dec 2026 as 0.2.483.** Catch-up 1 (48927820157, 0.2.476) green, but the claim was given back before the
  fast-forward (main had moved by queue commits) and 0549a took 0.2.476 – queued again. Catch-up 2 (48959758415, 0.2.483)
  red on one piece: `tests/test_lead_bars.py::test_add_and_its_refusals_word_for_word` (`boom.rows` read 0 – the test
  holds a lead-motion item across `lead_motions.add`, a stale collection reference, CLAUDE.md §8; passes here in the same
  file order; not this change) – that job re-run green. 3 runs with tests in all, no version clash.

**Owner's check** (on your PC, after the update):
1. Fresing > Help > Fresing Render PC check… > **Stress** (10–20 minutes), Start.
2. In the text block read the line **`stress.click_level`**: "top: the app's work", "top: Blender's update",
   "top: Blender's redraw of the selection", "top: Blender's undo step" (and the same for level 1).
3. Send the text block to the lead chat.

**Q1 (a big level without Blender's selection – overlay or not):** on this machine a top click on the stress model is
15 ms of the app's work against ~75 ms update + ~44 ms undo + the redraw that is Blender's; on the 100k ship 152 ms
against ~770 ms update (+ an expected ~0.4 s undo). The app's part is now the small one; whether Blender's ~1.2 s on a
100k model is too slow on the PC is what `stress.click_level` will tell (redraw on the RTX 3090). Recommendation: decide
with the PC's numbers; the overlay is the only way under Blender's floor.

**Open points / follow-up tasks:**
- The first level-1 click after a load on the 100k ship still took ~1.0 s (max of the 10): the 2 Structure list's
  first `tree.follow_view` and the first member lists (stress: `follow_view` 53 ms the first time, 0 after). Not
  in this task's files – a follow-up for the Structure lane if it matters on the PC.
- `view_nav` (0525) makes the boxes in one go after a load (~0.6 s blocking at 100k); it could use `hover.warm`'s pieces.
- 0553b merges beside this: it does not touch `members` / `select_level`; its tests set `prefs.pick_level`, this
  task's tests call `select_level` with explicit levels.
