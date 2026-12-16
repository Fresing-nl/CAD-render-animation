# 0611 – Multi-crane lift M3: the "Multi-crane lift…" window

**Who:** worker · **Status:** done (0.2.591, 16 Dec, branch `claude/vigilant-lamport-2smww5`) · **Branch:** your own (`task/0611-multi-crane-window` or the session's)
**Started by:** lead, 15 Dec 2026 (study 0573 picked 10 Dec 21:55, all ★; prep 0611 `tasks/0611_prep/`; its questions: owner 15 Dec 22:30, all as recommended) · **Model:** Opus ·
effort High
**Area:** new `fresing_render/blender/multi_window.py`, `ops_multi_window.py`, `multi_strip.py`,
`tour_sets/lifting_multi.py`, `tests/test_multi_window.py`, `test_multi_window_break.py`,
`tools/ui_test_multi_window.py`; additive: `lifting_multi_table.py` (0610's: a 5th number per crane, `curves`),
`props.py` (`FRMultiLift.draft`), `tests/data/compat/fields.json`, `panels.py` / `ops_setup.py` / `ops_make.py` (the
mark `fr_multi`), `ui_lifting.py` (one button), `__init__.py` (`multi_window.register()`), `pccheck/lines/lifting.py`
(one line), `core/functions/lifting.py` (one entry), `docs/guide/130-lifting.md` (one section + picture),
`docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`.
**Not:** `core/lifting_multi.py` (0609's – call it); `blender/lifting_multi.py` (0610's – call it; a fix there is a
one-line call-out in the report); `core/lead_strip.py` and 0572c's window (call them); the drop-down's ◆ / stop chips /
`in_menu` (**0572d**); plan sheets (**0612**); the 3D page (**0613**); `lifting_set.problems` (two starts in one gear
set stay refused – lead's answer 2 in 0610; only its **words** change, see the Lead's review).

## Lead's review (15 Dec 2026) – read before the draft's text below

**Answers to DESIGN §8:**

| Q | Answer |
| --- | --- |
| 1 how a crane is hooked | on the page, a crane per lift point + Nearest crane. The gear window's second start node: later, not here |
| 2 the draft saved | yes. `FRMultiLift.poses` (0610: the plan's poses as JSON) exists already: read `plan_to_data` first – if it can hold the recipe and the poses before Propose, use it and add **no** field; else `draft`, kind choice |
| 3 a crane's bars on the strip | **draggable here**: 0572c's `core/lead_strip.py` (`layout` / `hit` / `dragged`) is on `main` since 0.2.478, and pick 2 says a crane's own bars touch the lift up. After a drag: Check runs again, the lift says "touched by hand" as 0610's `made` fingerprint does |
| 4 lesson step | none |
| 5 the button | 8 Lifting plan > Rigging |
| 6 three cranes | three are enough; a fourth is refused with a sentence |

**Changed since 11 Dec:**
- **Since the draft (11 Dec) the way of working changed** – where the text below says otherwise, this counts: the guide is
  `docs/guide/` (one file per section; no `docs/USER-GUIDE.md`); new entries say `since="next"` / `added="next"`, What's new goes
  into `changes/0611.md`, `tools/stamps.py --land` writes the numbers after the claim (no `tour_versions.py --record`); tour sets are in
  `fresing_render/blender/tour_sets/`; **every modal asks `hover.undo_asked(op, event)` first** (0681) and every button that
  changes the project has `UNDO` (0722's test); timing checks use `tests/steady.py` if it is on `main` (0745b).
- **Never merge the prep branch.** Start from `main`, take its new files, do its edits of existing files again by hand.
- **0688 (14 Dec)** corrected each crane's hook load and the use bar, and made Propose / Delete quicker: the prep's measured shares and
  times are old; measure again. It left one thing for this task's real-app test: the table job's timer against Ctrl+Z.
- **0613a (about to merge)** adds `tour_sets/multi_lift.py` (a multi-crane lift for the 3D page). Look at it first: use its set and
  its set-up helper for your stop instead of a second set with the same two cranes, if it fits.
- **0664 row 1 – the reason this is wanted now:** a lifting engineer found no way in. "A tandem lift (shown). Multi-crane lifts: the
  window to set one up comes next." stands in `gear_nodes.py` (twice) and `core/lifting_set.py` (once): they now name the button,
  and in the gear window the sentence gets a button **Multi-crane lift…** that opens the window with those cranes and that load.
  (0657a changes `core/lifting_set.py` too: your one sentence only.)
- **0744 (splitting a hung load)** will add a phase to this window later (its SP2). Keep the page's sections and the strip's lanes as
  lists a later task can add to; build nothing of it.
- Findings §6 of the DESIGN (1 – 8) are part of the work.

**Running beside it (15 Dec 22:30):** see TASKS.md's lane line "Wave 15 Dec – who runs beside whom" and its new end "Group of 15 Dec
22:30". In short: 0722 (undo flags in many operator files, one line each), 0733 (`lock.py` unlock + PIN), 0734 (the 3D page's
JavaScript), 0611 (`multi_window.py` …), 0553c (`pick_list.py` …), 0532d (cables: `paths*.py`, `kinds.py`, `spool.py`,
`surroundings.py`), 0728 / 0729 / 0730 (`docs/img/` only), and the Surroundings / slings / units tasks that were already
running. In a file two tasks share, change only the functions your Area names; whoever merges second merges `main` and keeps
both sides' intent.

## Read first

- `tasks/0611_prep/DESIGN.md` (**the window, the interfaces, the pieces, findings §6, questions §8 with the lead's
  answers**), `real_app_run.log`, the pictures in `img/`.
- The prototype on **`prep/0611-multi-crane-window`** (commit 7cd481841): `multi_window.py`, `ops_multi_window.py`,
  the `lifting_multi_table.py` change, `tests/test_multi_window.py` (4/4), `tools/ui_test_multi_window.py` (18/18).
  Take them (DESIGN §1, §5), don't re-invent; never merge the prep branch.
- `tasks/0610-multi-crane-app.md` report + `tasks/0610_prep/DESIGN.md` (the lift item, `ML.*`, the table drivers);
  `tasks/0609/MULTI-LIFT-API.md` (`moment`, `plan_share`, problem sentences shown with the rows).
- 0572c's report and `core/lead_strip.py` (the strip, bars, stops; its Text-editor area technique).
- Study 0573 §2 (the set-up steps), §3 (the checks), picks 2, 4, 6, 7.

## The owner's picks this task builds (10 Dec 21:55)

2 load-first: drag the load's poses (or a recipe), the app writes each crane's motions, a crane's bars touch it up ·
4 played-live: the played share solid, the plan's share dashed · 6 found-renamed: events found by the app, renamed by
the user · 7 band-warn: the shaded hand-over band + a warning.

## The work

1. **P0 – API** (worker): from the prototype – the window (open, three areas, close, place remembered), the draft
   (`FRMultiLift.draft`, kind choice; `compat_fields.py --record` + mark it), the pose handle, `lifting_multi_table`'s
   5th number + `curves`. A lift whose crane is also in another lift: Propose refuses with one sentence (DESIGN §6.6).
2. **P1 – the page** (`ops_multi_window.py`, Sonnet · Medium): 1 Lift (New from the active load + placed cranes),
   2 Hooks (a crane per lift point, Nearest crane), 3 The load's way (recipe Upend with a tailing crane / Tandem; pose
   rows Go · Set · Remove; Add pose where the handle stands), 4 Limits (entered by the user – "Enter the offered
   limits" writes 75 % / 2° **with the user's name**; never the app's), Propose · Check, 5 Events (folded; rename).
   Problem sentences from 0609 shown with the rows. The button "Multi-crane lift…" in 8 Lifting plan > Rigging.
3. **P2 – the strip** (`multi_strip.py`, Opus · High): on 0572c's `core/lead_strip.py` – each crane's lane = its bars
   (**draggable** – prep Q3), the event chips as 0572c's stops (stacked when close, finding 2), plus
   this task's curve layer: played share solid, plan share dashed **from the first lift-off event on** (finding 3),
   the band shaded, Now dragged (exact moment at release). Gutter: per crane "t · use % · rope °" at Now;
   "working out…" until the table is ready.
4. **P3 – the visible bits** (Sonnet · Medium): tour set `lifting_multi` + stop `lifting_multi_window` (two AT-100s +
   the 12 t beam of 0610's PC-check line, shared helper; 0 clashes in `test_tour_clash.py`), PC-check line
   `lifting.multi_window` (picture + Propose s + strip ms), function entry `lifting.multi`, guide section "Multi-crane
   lift" + picture, search words + one guide question. No lesson step (Q4).
5. **P4 – independent tests** (Opus · Medium, an agent that wrote none of P0–P3): break the window – a crane removed
   while it is open, the load deleted, a reopen (draft back, table "working out…"), three cranes, Esc mid-drag,
   Ctrl+Z several times in a row and during a handle drag (CLAUDE.md §8, 0565), two lifts on one crane.
6. **Real-app test** `tools/ui_test_multi_window.py` from the prototype (G in its own step – finding 1); add the bar
   drag if P2 has it.

**Pieces and models:** P0 Opus · High (worker) → P1 Sonnet · Medium ∥ P2 Opus · High → P3 Sonnet · Medium → P4 Opus ·
Medium. The worker owns the shared files and the real-app test.

## Done when

- [x] "Multi-crane lift…" opens the window (page | lift view / strip), fits 1080p, comes back where it was put
- [x] a lift made, hooked, a recipe or poses dragged, Propose, Check – each crane's motions in its group, events found
- [x] the strip: shares solid / dashed, the band, chips (renamable), Now dragged moves the load; gutter numbers
- [x] the draft saved (`fields.json` kind choice); a reopen shows the poses and the recipe
- [x] tour set + stop, PC-check line, function entry, guide section + search words; no lesson step (Q4)
- [x] Tests added (incl. P4's); the GitHub run green; real-app test 18+ checks
- [x] `since="next"` on the new entry / stop / line, `added="next"` on the set; `changes/0611.md`
- [x] Report below filled in

## Not in this task

0572d's drop-down; 0612 sheets; 0613 page; the gear-window start node for a second crane (prep Q1); the mesh clash
along the slider (0572 pick 11).

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 15–16 Dec 2026 (branch `claude/vigilant-lamport-2smww5`).

**What changed:**
- **The Multi-crane lift window** (`blender/multi_window.py`, `ops_multi_window.py`, `multi_strip.py`; from the prep
  prototype `prep/0611-multi-crane-window`, rewritten): one app window (mark `fr_multi`, size kept as `multi`) with
  the page (sections `MW.SECTIONS`: Lift · Hooks · The load's way · Limits · Propose / Check · Events folded), the lift's
  view (pose handle "FR multi pose <lift>" tagged with the lift's uid + a see-through ghost of the load, one POST_VIEW
  batch) and the strip (empty Text editor, layers `multi_strip.LAYERS`: ground + band, crane lanes with their phases,
  share curves played solid / planned dashed from the lift-off, event chips in two rows, Now + gutter numbers, hint).
- **The draft** `FRMultiLift.draft` (JSON: recipe, numbers, poses; `fields.json` kind choice): Use the recipe (Upend
  with a tailing crane / Tandem), Add pose / Go / Set / Remove by hand; Propose works the lift out from it (0610's
  `propose`). A reopen shows the recipe and the poses.
- Strip: Now drag (0572c's `Drag` on the ruler), chip click = go there, **double-click = rename**, a crane's phase or its
  ends dragged = touched by hand → the table again + Check again; Esc puts it back; Ctrl+Z during a drag ends it and
  takes it back (`hover.undo_asked`). Event names near 100 % go left of their tick.
- Refusals in words: a fourth crane (0610's sentence), a crane already in another lift (Propose names the lift), a crane
  or the load gone, no pose. The offered limits (75 %, 2°) only with a typed name.
- Buttons: **8 Lifting plan > Rigging > Multi-crane lift…** and **Multi-crane lift…** in the Lifting gear window's
  header; the "comes next" sentences in `gear_nodes.py` (×2), `core/lifting_set.py` and the guide now name the button.
- `lifting_multi_table`: the plan's share per sample kept beside the bars (`_PLAN`, `curves(it)`); the bars stay four
  numbers a crane (0613a's readers).
- Tour set `multi_window` (order 608) + stop `lifting_multi_window`; PC-check line `lifting.multi_window` (picture of
  the strip drawn with NumPy, `multi_strip.picture`); function `lifting.multi`; guide section "Multi-crane lift" +
  picture `docs/img/multi_window.png`; 2 guide questions (a row in `docs/SEARCH-WORDS.md` was dropped: the list's bound is 100 rows, and the section's own text already finds tandem, tailing crane, two cranes, handover); `changes/0611.md`.

**Tested and measured** (web machine, 4 cores, bpy module / real Blender 5.2.3 under xvfb; two AT-100s and the 12 t beam):
- `tests/test_multi_window.py` 5 tests (mine). `tests/test_multi_window_break.py` 18 tests written by a subagent that
  wrote none of the code (crane or its model removed, load deleted, save + reopen, three cranes / a fourth refused, two
  lifts on one crane, undo flags, bar drag + Esc, garbage drafts, strip geometry at 300–1600 px): it found **6 faults**,
  all fixed – Add / Go / Set pose gave a traceback with the load gone; a draft whose args had the wrong type broke the
  window's button; long event names ran off a narrow strip; a renamed lift lost its pose handle; renaming an event to
  another event's name renamed the wrong stop (0610's `rename_event` matched stops by name – fixed in
  `lifting_multi.py`). Undo itself cannot run in the bpy module: the real-app test covers Ctrl+Z.
- Real app `tools/ui_test_multi_window.py`: 25/25 (open + layout 5.2 s, page draw 0.6 ms, strip draw 0.65 ms median,
  Now move 1.4 ms median / 2.1 max, ghost draw 0.8 ms, Propose from the page 3.6 s; window 1674 x 997 px).
- PC-check line `lifting.multi_window`: OK, 3.7 s (lift + recipe + Propose + Check 3.6 s, strip layout + hit 0.04 ms).
- Tour stop: Go + check pass, 0 clashes.

**Runs:** 5 full runs. 1 red – the new tour set named no test model (it now uses `test_loads.step`, moved 25 m along the
quay, clear of its skid). 2 red – one `W["…"] = np.…` line (the idprops check), the page counted in the left panel's order
(`ui_test_left.py`), my real-app check read the beam's place before an update. 3 red – two lifting-set tests still looked
for "comes next", the search-words list at 101 rows. 4 green (152 jobs). After the claim the land step's merge had
conflicts in 5 test files (lists other tasks also grew; the three dumps written again) – a full run, green (157 jobs,
12.5 min). Queue for the claim: about 6 h behind 13 tasks. The window's place is kept by the shared output-window
mechanism (key `multi`); the real-app test checks the reopen of the draft, not the window's place after a restart.

**Open points / follow-up tasks:**
- `tour_sets/multi_window.set_up` and 0613a's `tour_sets/multi_lift.set_up_beam` build the same beam: once both are on
  `main`, one can call the other (no code shared now, 0613a is not merged).
- Tester's note: within ~3 px of the seam between two touching crane phases a press on the later bar's start
  takes the earlier bar's end (`core/lead_strip.hit` first match, 0572c's) – crane phases always touch.
- Q1's gear-window start node for a second crane: not in this task.



**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
