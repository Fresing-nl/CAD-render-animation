# DRAFT – lead review (prep 0611, 11 Dec 2026) – not a task brief yet

# 0611 – Multi-crane lift M3: the "Multi-crane lift…" window

**Who:** worker · **Status:** open · **Branch:** your own (`task/0611-multi-crane-window` or the session's)
**Started by:** lead, <date> (study 0573 picked 10 Dec 21:55, all ★; prep 0611 `tasks/0611_prep/`) · **Model:** Opus ·
effort High
**Area:** new `fresing_render/blender/multi_window.py`, `ops_multi_window.py`, `multi_strip.py`,
`tour_sets/lifting_multi.py`, `tests/test_multi_window.py`, `test_multi_window_break.py`,
`tools/ui_test_multi_window.py`; additive: `lifting_multi_table.py` (0610's: a 5th number per crane, `curves`),
`props.py` (`FRMultiLift.draft`), `tests/data/compat/fields.json`, `panels.py` / `ops_setup.py` / `ops_make.py` (the
mark `fr_multi`), `ui_lifting.py` (one button), `__init__.py` (`multi_window.register()`), `pccheck/lines/lifting.py`
(one line), `core/functions/lifting.py` (one entry), `docs/USER-GUIDE.md` (one section + picture),
`docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`.
**Not:** `core/lifting_multi.py` (0609's – call it); `blender/lifting_multi.py` (0610's – call it; a fix there is a
one-line call-out in the report); `core/lead_strip.py` and 0572c's window (call them); the drop-down's ◆ / stop chips /
`in_menu` (**0572d**); plan sheets (**0612**); the 3D page (**0613**); `lifting_set.problems` (two starts in one gear
set stay refused – lead's answer 2 in 0610, unless the lead answers prep question 1 otherwise).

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
   (draggable if the lead says so, prep Q3), the event chips as 0572c's stops (stacked when close, finding 2), plus
   this task's curve layer: played share solid, plan share dashed **from the first lift-off event on** (finding 3),
   the band shaded, Now dragged (exact moment at release). Gutter: per crane "t · use % · rope °" at Now;
   "working out…" until the table is ready.
4. **P3 – the visible bits** (Sonnet · Medium): tour set `lifting_multi` + stop `lifting_multi_window` (two AT-100s +
   the 12 t beam of 0610's PC-check line, shared helper; 0 clashes in `test_tour_clash.py`), PC-check line
   `lifting.multi_window` (picture + Propose s + strip ms), function entry `lifting.multi`, guide section "Multi-crane
   lift" + picture, search words + one guide question. Lesson step: per prep Q4.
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
- [ ] tour set + stop, PC-check line, function entry, guide section + search words; lesson step per Q4
- [ ] Tests added (incl. P4's); the GitHub run green; real-app test 18+ checks
- [ ] version fields: `since=` on the new entry / stop / line; `tools/tour_versions.py --record`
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
