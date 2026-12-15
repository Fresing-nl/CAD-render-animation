# 0715 – Cable-lay L1b: a lay route an engineer can click

**Who:** worker · **Status:** done (0.2.552) · **Branch:** `claude/cad-render-task-0715-on7vj9`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** `blender/ops_drawn.py`, `blender/paths.py` (the route read-back only), `blender/drawn.py`, `blender/ui_paths.py` (the notice row), `tests/test_paths_lay.py`
**Not:** `lessons/lay.py` (0716), `grips.py` / `paths_sea.py` (0693)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0665-ai-user-tests-b13-animator-offshore.md` – F1 – rows 1, 2, 3, 4, 23 (start from `tasks/0665/repeat_route_clicks.py`)

## The owner's picks

- 0665 choice 1 ★ (a): fix the click route; the "Lay line" helper window (0532e, "later") comes forward after it – its row says so

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Coil → sheave → two rollers in line → chute is read, or refused naming the click and what to do; the prompt names the rollers between a tensioner's tracks and shows in the view; a flat face says "ends the cable here" before it ends the route; the refusal wrapped in full in the panel; the gizmo / left panel usable during a pick.
4. A test per refusal the helper met.

## Done when

- `repeat_route_clicks.py`'s four routes read (or each refused in a sentence that says the next click)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0715.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Measured on the 4-core web machine, test_lay.step (draft), bpy module unless named.**

Row by row (0665 F1):
- **Row 1** (repeat_route_clicks.py's four routes). On `main`: all 9 clicks drawn (25.78 m); without the tensioner
  rollers refused by the read-back ("… 77.9 mm beside the cable as it is drawn, 24.40 m from its start …"); one deck
  roller less **drawn – through the tensioner's bottom track** (25.59 m); the chute twice drawn round the chute's other
  side into the hull (22.05 m). Cause: a straight between two clicks may run through any part nobody clicked; only
  the read-back noticed it sometimes. Now (`paths.cuts_into` / `check_route`, before anything is made): all 9 drawn as
  before; both routes without the tensioners refused "The cable would run 11 mm into 'TRACK PAD' (in 'TENSIONER'), 4.6 m
  after 'GUIDE SHEAVE', before 'DECK ROLLER'. Go back to 'GUIDE SHEAVE' with Backspace, click the cable rollers between
  the tracks of 'TENSIONER' – one click on the tensioner takes them all – and go on from there."; the chute twice
  refused "… 18 mm into 'HULL', 0.1 m after 'STERN CHUTE': 'STERN CHUTE' was clicked twice in a row, so the cable passes
  it on its other side. Take the second click … back with Backspace". The read-back's own refusals are said between the
  user's clicks first (`_read_back_words`; not reproduced on this model, tested with its words). **Changed on purpose:**
  the one-deck-roller route that `main` drew is now refused (it ran through the track). The check: the route's middle
  line every half radius, a BVH nearest point per part near it (inside only when straight below a face – §8 knife
  edge), > 1 mm deep counts; not looked at: clicked parts, the start drum's assembly (rim fence), the part it replaces,
  parts named like a cable, made tracks / hoses / cables, hidden parts, the free end's drop; the frame that holds a
  clicked wheel (its assembly in the CAD structure) is left alone within 2 × its radius + 1 m and may touch up to half
  the cable on the spans next to it (the A-frames of test_paths_a.step: 1–5 mm). Margins measured: good lay routes
  touch at 0.0 mm, the skipped tensioner reaches 3.1 mm (Ø 20) / 11 mm (Ø 120). Cost: 0.04–0.23 s per check.
- **Row 2**: one click on any part of a tensioner whose tracks are not made (frame, pad, link) takes its cable rollers
  (`drawn.tensioner_rollers`: round parts square to the cable, within the cable's line along their axis, whose tops
  lie on one line – the line nearest the tensioner's middle), in the cable's order; Backspace takes them all back. The
  prompt names it. 0.13 s for both tensioners.
- **Row 3**: the hover says what a click does ("Flat face – a click here ENDS the cable", "a click takes the cable
  rollers between the tracks of 'TENSIONER'", "the cable passes on its other side"); a flat end of a part round all the
  way (a roller's end cap) is that roller, on the side clicked (`drawn.end_cap_hit`).
- **Row 4**: the whole refusal stays at the bottom of 4 Motion > Cables and paths (wrapped, red) while it is the
  newest message (`ops_drawn.notice`, nothing saved); the pick keeps its clicks. (`ui_left`'s message row is not in
  this task's area and still cuts it.)
- **Row 23**: during the pick only a click on the model's picture is the pick's (`ops_drawn.in_view`): the navigation
  gizmo, the left / side panel, the header and its menus, other areas pass through; the prompt is written at the top
  left of the view (`_draw_banner`, red for a refusal), not only in the status bar; a pick ended by Undo / a file /
  another pick says so.

Tests: `tests/test_paths_lay.py` +9 (the four routes, the fault before – `cuts_into` switched off draws the route
through the tensioner –, read-back wording, tensioner one click, flat face / end cap, notice, the gizmo / panels
regions); `tests/test_flex_drawn_independent.py`'s stand-in picker got the two new hooks. Real app
`tools/ui_test_lay_route.py` (META `layroute`, 15 checks, ~1 min): gizmo drag turns the view mid-pick, header click
no miss, hull hover words, Enter without tensioners refused (pick and clicks stay, panel keeps the sentence),
Backspace × 3, one click per tensioner, drawn over the 8 contacts – 15/15 locally. PC-check line `cables.lay_route`
(Full; 1.4 s locally); function entry `paths.draw_cable` `changed="next"` + the line; `tests/data/functions_dump.json`
updated for that line; guide section draw-cable; `changes/0715.md`. Locally green: test_paths_lay, flex_drawn(+
independent), flex_avoid, cable_lay_0374_independent, grips(+ui), paths_independent, paths_sea_independent,
paths_shared, spool_independent, lessons (389 tests), real app layroute + layline.

Open: `ui_left`'s message row still cuts long messages (another lane); the read-back's "'a bend' … overlap" refusals of
0665 were not reproduced on test_lay – their wording is tested, not their cause.

Runs: 1 lane (green), 2 `[full run]` (the first red on two own omissions – the colour inventory row for the view's
banner and the PC-check dump; the second green after re-running one piece twice: `test_lead_bars` and a drag timing
0.48 vs 0.47 ms, both outside this change), 1 run after `--land` (full: one piece red on a drum timing 1.54 vs 1.5 s
outside this change, green after re-running that piece). Released as 0.2.552.
