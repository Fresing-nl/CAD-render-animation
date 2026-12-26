# 0779 – Review RV3: review the motions in the app

**Who:** worker · **Status:** done · **Branch:** `claude/lucid-allen-fw2h70`
**Started by:** lead, 21 Dec 2026 (study 0749's RV3; owner's picks 13, 14, 20)
· **Model:** Opus · effort Medium (UI along the side-panel pattern, on 0776 – 0778's interfaces)
**Area:** new `blender/ui_review.py`, `ops_review.py`, `review_marks.py`; additive: `ui_left.py` (a Review section),
`core/places.py`, `core/functions.py`, the tour, the PC check, the guide, one lesson step.
**Not:** film notes (RV4), a colleague's page (RV5), the change list with take back (RV7), AI cards (0780 adds them here).
**Waits for:** nothing (0777 = 0.2.618 and 0778 = 0.2.617 are merged).
**Independent check:** the second AI's review after merge. No Claude breaker subagent (UI on checked interfaces).

## Goal

The first thing the owner sees in a review: a Motions list in the left panel of the main window, a card bar over the 3D
view for the selected motion with its checks in words and a test move, the right panel following, marks that fall off and
say why. The Client view only looks.

## Background (read only these)

- `tasks/0749-study-review-mode.md` "Review the motions" and the mock-up `tasks/0749/mockup.html`; DESIGN.md sections 1,
  5, 6.
- The owner's picks: the review lives in the main window – list in the left panel, card bar over the 3D view (13);
  motions first (14); Client view: the review looking only (20).
- 0776's report "Open": a list of many marks passes one `Look` to `link_to` (else every new link walks all parts);
  joints of a Full Copy scene share their ids – a mark there must not jump to the other scene's joint without a word.
- **Lead, 22 Dec, from the merged reports** (read "What changed" of 0777 and 0778 for the calls):
  - 0777: `review_try.fields(scene, kind, ref)` = what a card may offer; the buttons `fresing.review_try`, `_apply`, `_reset` are one
    undo step each. A new button that only looks, selects or poses says so with `fr_with_try = "<why>"`, else the gate refuses it.
    0777 added no PC-check line, tour stop, function entry or guide text: **they come with this task**, for the try too.
  - 0778: `blender/review_motions.py` lists the motions and runs the checks as a job. The first look at the settings takes ≤ 0.1 s: show
    it at once. A full check takes about 3 s per motion on 25,000 parts: start it by a button, with progress. **Stop takes effect after
    the motion being checked (up to about 7 s): say so on the bar.**
  - A test move looks at 5 – 8 moments, so a short clash between them can be missed: the card says "run Check for clashes to be sure".
  - Ctrl+Z after Apply leaves the "applied" record in the review folder (listed for RV7): do not show such a record as true.
- The side-panel look (`core/side_look.py`), `ui_colours` (dark and light), `lock.py` for the Client view.

## Do

1. Left panel "Review": the Motions list in base-outwards order, each row with its mark and one line; a click shows its
   parts (`part_show`) and opens its card.
2. The card bar over the 3D view: the checks in words, "Test move" (a try, 0777), Apply / Reset when a value is tried,
   "Mark checked"; keys as in the mock-up; nothing covers the model's moving parts.
3. Marks fall off with a reason ("the boom's limit changed since you checked it").
4. Client view: list and test move only (as a lead motion's slider today); no try, no Apply, no marks.
5. Function entry, tour stop, PC-check line, guide chapter, one lesson step on the crane; `changes/0779.md`.

## Done when

- [x] the crane, gantry and ship reviewed in the real app, pictures dark and light (`tasks/0779/`)
- [x] Client view refuses every change; tests for the marks falling off
- [x] guide, tour, PC check, function stamps; merged after a green full run; report filled in (model and effort)

## Not in this task

A Changes tab or proposal cards (0780 / RV7); film notes.

---

## Report (filled in by the chat that did the task)

**What changed.** New `core/review_bar.py` (the card's layout, clicks and typed values, no Blender), `blender/review_marks.py`
(list, card, test move, marks), `ui_review.py` (left panel **Review** + the card drawn over the 3D view), `ops_review.py`
(buttons and keys). The list runs from the base outwards, filter Unchecked / Remarks / All. A click on a row lights up the
motion's parts, picks its row in the right-hand panel and opens its card on the side with the fewest moving parts: the
checks in words, Test move + a slider, values to try (0777's try: Apply / Reset), Checked – next. Keys over the view:
arrows, Enter, Esc, T. A mark falls off by itself with its reason, and stands again when the change is taken back;
it never falls while a try is open. Check all runs 0778's job with progress and Stop (the bar says Stop waits for the motion
being checked). Client view: list, card and test move only. The try got its guide text, function entry and PC-check line here.
Crane lesson: a new step 6 "Check the motions: Review" (15 steps now, with 0754's Find joints).

**Pictures** (`tasks/0779/`): crane, gantry and ship (0659c's invented 25,000-part vessel), dark and light; the Client view.

**A crash found on the way, older than this task, fixed:** Ctrl+V of a model with joints stopped the app every time when
4 Motion > Joints was open (also on `main` of 22 Dec, without this task). The Move / turn window opened in the same call that added the copy's
joints, while the list on screen still pointed at the old rows. It opens from a timer now; the Copy test keeps the fold open
(before: 4 of 4 crashed, after: 4 of 4 green). Rule added to CLAUDE.md section 8.

**Tests.** `test_review_bar.py`, `test_review_app.py` (marks falling and coming back, Client view refuses try / Apply / mark /
check), real-app test `ui_test_review.py` (35 checks: clicks, slider, typed try, Enter / Esc / Ctrl+Z, marks, Client view),
PC-check line `motion.review`, tour stop "review", guide section with two pictures.

**Times** (real app, 4-core web machine without a graphics card):

| Model | Motions | List worked out | A card opened | One test-move step |
| --- | --- | --- | --- | --- |
| Crane (test model) | a few | 3.6 ms | 5–8 ms | 0.3–0.8 ms |
| Ship 25k (23,840 parts) | 12 | 79 ms | 160–290 ms | 66–98 ms |

The list is worked out only after a change, once the project is still. On the ship the test move therefore shows ~10–15
steps a second here; not measured on a graphics card.

**Open.**
- Marks need a saved project (they lie in the review folder beside it); the panel says so.
- Ctrl+Z after Apply leaves the "applied" record in the folder (known, RV7); the card does not show it as true.
- **For the lead – merge conflicts:** `tests/data/tour_dump_0585d3.json` numbers every tour stop, so each task with a new stop
  changes hundreds of lines. On 22 Dec 03:55, 5 of the 8 waiting branches tried against `main` conflicted there
  (tried: 0790, 0532e, 0657d, 0798, 0731, 0797, 0791, 0735): the train sends such a task back. Leaving the number out of that dump, or having the train write the dumps again, would solve it.
- **For the lead – lesson numbers:** two tasks that each add a step to one lesson raise the same `crane:N` links by one; git
  merges them silently as ONE raise. Settled by hand here (with 0754); worth a precheck.

**Independent check:** no breaker subagent, as the brief says; the second AI's review after the merge.

**Runs.** Three `[full run]`s, no lane run: 50950796483 red (the lesson's step numbers in older tests, the guide file's name, a
Client view list, the paste crash above; `quiet` once, a known flaky one); 50956340934 green, but `main` had moved on with
conflicts and 0754 – another new step in the same lesson – was landing; merged both once, 50961446849 green.
Sent back by the train on 22 Dec (conflicts in `CLAUDE.md` and `tests/test_client_view_frozen.py`; lists settled with `--settle`):
51063315484 green, but 0797 landed meanwhile and added a line at the same place in `blender/queue.py`: merged by hand, so one
more full run, 51067799793: green after its two failed jobs ran again (Ubuntu's package server did not answer; `quiet`, 148/148 here). The real-app test now waits for the test move (it looked once at 1.6 s: red under load).
With 0797 (drag over the ground) in: review 35/35 and grounddrag 27/27 in the real app; a press on the card is the card's.
Queued with `--as-merged`: the queue's check names 9 `lesson` numbers in `functions_dump.json` as "not what the side that changed
it has". On purpose: 0754 and 0779 each added a step to the crane lesson, so the merge of 0754 (c6773f82b) raised them by two;
checked against the 15 steps in `blender/lessons/crane.py`, and `tests/test_lessons.py` is green.

**Model and effort:** Opus · Medium – right.
