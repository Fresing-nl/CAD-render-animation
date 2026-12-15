# 0611 – Multi-crane lift M3: the "Multi-crane lift…" window

**Who:** worker · **Status:** running (15 Dec, branch `claude/vigilant-lamport-2smww5`) · **Branch:** your own (`task/0611-multi-crane-window` or the session's)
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

- [ ] "Multi-crane lift…" opens the window (page | lift view / strip), fits 1080p, comes back where it was put
- [ ] a lift made, hooked, a recipe or poses dragged, Propose, Check – each crane's motions in its group, events found
- [ ] the strip: shares solid / dashed, the band, chips (renamable), Now dragged moves the load; gutter numbers
- [ ] the draft saved (`fields.json` kind choice); a reopen shows the poses and the recipe
- [ ] tour set + stop, PC-check line, function entry, guide section + search words; no lesson step (Q4)
- [ ] Tests added (incl. P4's); the GitHub run green; real-app test 18+ checks
- [ ] `since="next"` on the new entry / stop / line, `added="next"` on the set; `changes/0611.md`
- [ ] Report below filled in

## Not in this task

0572d's drop-down; 0612 sheets; 0613 page; the gear-window start node for a second crane (prep Q1); the mesh clash
along the slider (0572 pick 11).

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
