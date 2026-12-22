# 0779 – Review RV3: review the motions in the app

**Who:** worker · **Status:** open – can start (0777, 0778 merged 22 Dec) · **Branch:** `task/0779-review-motions-in-the-app`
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

- [ ] the crane, gantry and ship reviewed in the real app, pictures dark and light (`tasks/0779/`)
- [ ] Client view refuses every change; tests for the marks falling off
- [ ] guide, tour, PC check, function stamps; merged after a green full run; report filled in (model and effort)

## Not in this task

A Changes tab or proposal cards (0780 / RV7); film notes.

---

## Report (filled in by the chat that did the task)
