# 0572c – Lead motions L3: the edit window with bars

**Started by:** lead, 11 Dec 2026 (study 0572 picked 7 Dec 21:46, all ★; 0572b done .427; prep P0572c `tasks/0572c_prep/` – DESIGN, pictures; prototype on `prep/0572c-edit-bars`, 21 / 21 in the real app) · **Model:** Opus · effort High · **Branch:** `task/0572c-lead-bars`

## Lead's review (11 Dec 2026) – read first

**The lead's answers to DESIGN.md §7** (they were for the lead – the prep's proposals taken):
1. **Lesson step:** in **0572d**, as planned (one lesson step for the composite as a whole). 0572c adds the tour stop and
   the function entry with no `lesson=`.
2. **Stops:** the Stops list in the edit window (making, renaming, moving stops – DESIGN §3.6) = **0572c**; the stops'
   chips in the drop-down = 0572d.
3. **Drag a stop on the ruler** (hit part `STOP`): **in 0572c** – it is one more hit part.
4. **The window's size:** **720 × 960** (at 560 px a 1 % step is only 5.3 px).

**The stale wait is lifted:** the row said "still after 0480g" – 0480g merged on 8 Dec (.420). **Can start now.**
0611 (Multi-crane lift M3) waits for this task.

**Running beside it (11 Dec 22:4x):** no running task touches `ui_lead_motions.py`, `ops_lead_motions.py` or
`lead_motions.py`. The module lines in `__init__.py` are gone with 0585e (`CLASSES` tuples found by
`blender/registry.py`).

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

# 0572c – Lead motions L3: the edit window with bars – a strip of bars to drag, the bars' buttons, Record, the way back, the warning line

**Who:** worker · **Status:** open · **Branch:** your own (`task/0572c-lead-bars` or the session's)
**Started by:** lead, 11 Dec 2026 (study 0572 picked 7 Dec 21:46, all ★; prep 0572c `tasks/0572c_prep/`) · **Model:** Opus ·
effort High
**Area:** new `fresing_render/core/lead_strip.py`, `blender/lead_strip.py`, `blender/ops_lead_strip.py`,
`tests/test_lead_strip.py`, `tests/test_lead_bars.py`, `tools/ui_test_lead_strip.py`; `blender/ui_lead_motions.py`
(`draw_editor` only), `blender/ops_lead_motions.py` (`FRESING_OT_lead_edit`: invoke, its properties, its size),
`blender/lead_motions.py` (two hooks: Record, redraw), `__init__.py` (module lines); appends to `tour.py`,
`pccheck/checks.py`, `core/functions.py`, `docs/USER-GUIDE.md` (+ a picture), `tools/ci_real_app.py`,
`tools/ci_check_pccheck.py`, `tests/data/tour_versions.json`.
**Not:** `core/lead_motions.py` (0572a's – call it; a real bug there, e.g. Record's 0 % bar: fix it in the smallest way
and say so); the drop-down (◆, stop chips, Show in the menu, Show every function's leave-out, the Client view) =
**0572d**; the 3D page = **0572e**; the clash check along the slider = later (pick 11); the crane lesson step =
**0572d** (lead: confirm – DESIGN §7 q1).

## Read first

- `tasks/0572c_prep/DESIGN.md` (**the design: where the strip goes and why, the interfaces, the page's order, what to
  take from the prototype**) and its pictures.
- The prototype on the branch **`prep/0572c-edit-bars`** (81d882c): `core/lead_strip.py`, `blender/lead_strip.py`,
  `blender/ops_lead_strip.py`, `tests/test_lead_strip.py`, `tools/ui_proto_lead_strip.py` – it ran 21/21 in the real
  app. Take it (DESIGN §5), don't re-invent it.
- `tasks/0572-study-lead-motions-of-lead-motions.md`: the owner's picks table, report §1 (rules), §3 (the mock-up:
  `tasks/0572_page/index.html`), §4.
- `tasks/0572a-lead-motions-core.md` Report: "Words for 0572c" (the guide's rule text, the sentences); `tasks/0572b-
  lead-motions-app.md` Report: "For 0572c" (the functions the window calls).
- 0480d's `blender/anim_bars.py` + `ops_anim_bars.py`: the same kind of drawing and drag on the time line.

## The owner's picks this task builds (7 Dec 21:46)

2 bars on a 0–100 % strip (joint rows get bars too) · 3 One after another by each motion's own time (equal bars when
unticked) · 4 the bar that started last has the joint + warning + "Put it after" · 5 up to 4 deep, a loop refused
with a sentence (Add) · 7 the way back = the same way reversed + "Make the way back" · 10 Record a composite.

## The work

1. **The strip** (DESIGN §1–2): the edit window gets its bottom area as an empty Text editor (laid out by
   `lead_strip.watch()` from `lead_edit.invoke`, timer steps after the page settled); the selected lead motion's rows
   as bars, one lane each, joint rows too; ruler 0 / 25 / 50 / 75 / 100 %, stops as ticks, pauses light, "Now" a line;
   app colour for the selected row, grey for the rest, red for a row with a problem (its sentence on hover). Drag a
   bar (move), its ends (start / end, at least 1 %), the ruler (the slider; the model and the children follow); whole
   per cent, Shift snaps to other bars' ends, stops and quarters; Esc puts it back; one Undo per drag. The strip
   redraws when a row or the slider changes anywhere (page, drop-down, ▶).
2. **The page** (`draw_editor`, DESIGN §3): the order there; the window opens at 720 × 960 (lead: confirm, §7 q4).
3. **The bars' buttons:** All at once · One after another (☑ each at its own pace, default on · Overlap % =
   `lead_overlap`) · Add pause after (the selected bar; 10 %) · Add [lead motion] (refused with 0572a's sentence on the
   warning line) · Backwards (in the row's details) · Make the way back · Record bars · "At each one's own pace: n s
   [Use]". The window's own choices are `lead_edit`'s properties (no saved field, DESIGN §2).
4. **The warning line** – always there: "No warnings: no joint is moved by two bars at once, nothing jumps." or the
   first of `core.warnings` (overlaps, jumps, bad rows) in red, "(+n more)" with all of them in its tooltip, and
   **Put it after** when the first is an overlap (`core.put_after(i = row a, j = row b)`). Worked out only when the
   rows change (≈ 14 ms), never per redraw.
5. **Record bars** (pick 10): Start → drag the sliders of the lead motions it should run (top bar, Keep open) → Stop:
   `core.from_recording(events, seconds)`; a stroke that is a jump (a click on a slider) still gets a bar of at least
   1 % (fix in the core, smallest way); lead motions it cannot hold are left out with the sentence; the rows are
   replaced (ask first when it has rows); the lead motion's Seconds become the recording's length (lead: confirm).
6. **Stops in the window** (lead: confirm §7 q2): a small list (name, at %), Add stop at Now, Stops at the bar ends,
   Remove; renames go through `FRLeadStop.name` (0572b's `stop_renamed`).
7. **Guide** (Lead motions chapter): "Bars on the slider" with 0572a's rule text, the buttons, Record, the way back, a
   picture of the window (`tools/guide_screens.py`); `docs/SEARCH-WORDS.md` ("timeline", "sequence", "gantt" →
   this section); a question in `tests/data/guide_questions.json`.
8. **Function entry** `motion.lead_bars` (family motion, panel the editor, button `fresing.lead_bars`, guide anchor,
   tour stop, PC-check line, since); **tour stop** `lead_bars` in the crane hub set ("Set up" = Boom up + Trolley out
   one after another; check: the bars' windows and the joints at 50 %); **PC-check line** `motion.lead_bars` (Full:
   a composite laid out One after another by own pace, a bar dragged by the operator's own code, the warning text,
   Make the way back); raise `MIN_LINES_FULL`, `MIN_LINES_TOUR`, `MIN_CHECKS["tour"]`.

## Tests

- `tests/test_lead_strip.py` (layout, hit, drag, snap – the prototype's 6 + a 0 % bar, a stop tick if §7 q3 says yes);
  `tests/test_lead_bars.py` (each button on the crane: windows, undo, refusals word for word, Record with a jump and a
  pause, the way back = `core.way_back`, the warning line's text and Put it after).
- Real app `tools/ui_test_lead_strip.py` (group motion): the prototype's 21 checks + Esc over the strip (drag running
  and not), the strip redraws after a page edit, the window closed and opened again; a picture of the strip checked
  for the app colour on the selected bar.
- An **independent tester** (a subagent that did not write the code) breaks the strip and the buttons from this brief.
- Unchanged and green: `test_lead_motions*.py`, `test_lead_motions_composite.py`, `ui_test_lead_composite.py`,
  `test_form_window.py`, `test_web3d_lead*.py`.

## Done when

- [ ] the strip in the edit window: bars for every row, drag / ends / ruler, Shift snap, Esc, one Undo per drag
- [ ] the buttons, Add with the refusal, Backwards, Make the way back, Record bars, the own-pace time + Use
- [ ] the warning line always there + Put it after; stops in the window (if confirmed)
- [ ] guide section + picture, function entry, tour stop, PC-check line; tests green on GitHub; merged with a version
- [ ] report: "In short", the strip's draw ms and a drag's ms (crane + stress model), "For 0572d", "Open points"
- [ ] TASKS.md: this row done; **0572d** "brief by the lead (0572c done)"

## Not in this task

See **Not** at the top. No change to `core/web3d_lead.py`, `fr_page.js`, `ui_topbar.py`, `lock.py`.

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 11 Dec 2026, branch `claude/charming-cannon-cr8gr5` → **0.2.478** (12 Dec 2026).

### In short

Edit lead motions… (720 × 960) now has a **strip of bars** at its bottom: one bar per row (joint rows and lead motions
it runs), the ruler = the slider, the stops as ticks. Drag a bar, its ends, a stop's tick or the ruler; Shift snaps
to the other bars' ends, the stops and the quarters; Esc / right mouse put it back; one Undo per drag. Above it: All at
once, One after another (at each one's own pace or equal, Overlap %), Add pause after, Add (with the loop / depth
refusal said on the line), Backwards, Make the way back, Record bars, "At each one's own pace: n s [Use]", the
**warning line** (always two lines + "+n more" / All warnings + Put it after) and a **Stops** list (name, at, Remove,
Add stop at Now, Stops at the bar ends). Guide section "Bars on the slider" (`#lead-bars`) with its picture, function
`motion.lead_bars`, tour stop `lead_bars` (crane hub set: "Set up" = Boom up, then Trolley out), PC-check line
`motion.lead_bars` (Full). No new saved field (the window's own choices are the operator's properties; one fold key
`fr_lead_more` marked "name" in `fields.json`).

### Measured

| What | Crane (test model) | Stress model (11,542 objects, Draft) |
| --- | --- | --- |
| The strip's draw (real app, xvfb, web machine) | median 5.5 ms, slowest 14.8 ms | not drawn there; its bars + layout 0.06 ms (the draw does not depend on the model) |
| A bar drag, one mouse move (model follows) | 0.12 ms (PC line: slowest 0.12–0.17 ms) | **19 ms** median (slowest 114 ms) – the slider itself 23 ms (slowest 102) |
| The warnings worked out (only when rows change) | – | 0.4 ms |
| The strip laid out after the button | 2.7–3.7 s (xvfb: the split waits for the page to settle) | – |

The stress drag was **129 ms** at first: a row's Starts at / Ends at have an `update=` callback (a whole-scene
evaluation per set, CLAUDE.md 8) and `lead_motions.row_changed` finds the lead motion by `path_from_id` (84 ms a call
there). The drag now writes the raw values and applies the lead motion it holds.

### Tests

- `tests/test_lead_strip.py` 10 (core: layout, hit, drag, snap, 0 % bar, stop tick); `tests/test_lead_bars.py` 16 (every
  button on the crane, refusals word for word, Record with a jump and a pause, the way back = `core.way_back`, the
  warning line + Put it after, drag / Esc / Shift); **`tests/test_lead_bars_independent.py` 34** by an independent
  tester subagent (did not write the code): **14 of 34 failed first** – all fixed: drag ends past 0 / 100 %, a row typed
  backwards drawn as a sliver and dragged outside, the last of 10–11 squeezed lanes "hidden" by rounding, Shift with
  nothing in reach not in whole per cent, Shift's reach not scaled with the UI, Put it after leaving a 0 % bar (the
  earlier bar ends at 100 %: it now gives up room), a refusal shown on the next lead motion's line, a red bar staying
  red after its lead motion was renamed into place; two doubtful ones taken as asked (One after another gives a still
  child 1 %; Stops at the bar ends keeps the user's own named stops).
- Real app `tools/ui_test_lead_strip.py` 31/31 (strip laid out by itself, app colour on the selected bar, end / body /
  stop / ruler drags, Esc in a drag, one Undo per drag ×3, redraw after a page edit, buttons, Record, Esc closes the
  window, reopen); `ui_test_lead_motions.py` 28/28 (it now waits for the strip before its picture), `ui_test_lead_composite.py`
  17/17. `test_lead_motions*.py`, `test_web3d_lead*.py`, `test_form_window.py` unchanged and green.
- **0572a's core, one fix** (a real bug, smallest change): `from_recording` gave a click on a slider (a jump, no time)
  a bar of 0 % – it now gets `min_width` (1 %).
- **Colours after merging main** (task 0549a's rule came in meanwhile): the strip's own ink on its ground (hint, the
  ruler's numbers, the hover outline, pauses) now asks `ui_colours` (`lead_strip.ink()`, on the theme's Text editor back;
  Dark unchanged); rows for `lead_strip.py` and its real-app test in `tools/colour_inventory.py`.
- Runs: 4 runs + 1 re-run of one job. `[full run]` 1 red (4 pieces: tour versions, the function / tour / PC-check
  snapshots, a PC-check `since` newer than the branch version), `[full run]` 2 green (130 jobs); after the claim the
  merge of `main` ran full: red on the colour inventory (task 0549a's new rule, fixed) and on 0647's Blender switch test;
  the fix's run red only on that switch test again (passes locally alone and with its piece's tests, failed the same way
  in `main`'s own run 48923025015, passed in 0622a's) → "Re-run failed jobs": green.

### For 0572d

- The drop-down can read `lead_strip.bars_of(scene, lm)` / `core/lead_strip.layout` for a small strip if wanted; a
  composite's stops are `lm.stops` (sorted, names unique).
- `lead_motions.row_changed(row)` costs ~84 ms on a big model (`owner_of` → `path_from_id`): anything per mouse move
  should apply the lead motion it already holds.
- The edit window's Esc runs through the "Text" keymap (`fresing.form_key`, head) – the strip is a Text editor.

### Open points

- One after another on a lead motion that moves nothing (0 s at its own pace) gives it a 1 % bar that overlaps the next
  by 1 % (a warning only when both move one joint).
- The strip is laid out 2.7–3.7 s after the window opens on the web machine (xvfb); on a real PC expected quicker, not
  measured.
- Stress-model numbers are from the bpy module (no drawing); the owner's PC not measured.
- **Flaky on GitHub, not this task's:** `tools/ui_test_switch.py` (task 0647) – "the pill is drawn (with no mouse move)"
  and "the fill slid" saw 0 top-bar draws in 3 runs (2 of this branch, `main`'s 48923025015); a re-run of the job passed.
  Worth a look in the lane of 0647 (the top bar's first draw after the setting is switched on).
- Light theme: the strip's own ink follows the theme; the bars' greys and the white names on them stay as on Dark (they
  read on their own grey) – not looked at with a light theme in the real app.
