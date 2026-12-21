# 0779 – Review RV3: review the motions in the app

**Who:** worker · **Status:** open – waits for 0777 and 0778 · **Branch:** `task/0779-review-motions-in-the-app`
**Started by:** lead, 21 Dec 2026 (study 0749's RV3; owner's picks 13, 14, 20)
· **Model:** Opus · effort Medium (UI along the side-panel pattern, on 0776 – 0778's interfaces)
**Area:** new `blender/ui_review.py`, `ops_review.py`, `review_marks.py`; additive: `ui_left.py` (a Review section),
`core/places.py`, `core/functions.py`, the tour, the PC check, the guide, one lesson step.
**Not:** film notes (RV4), a colleague's page (RV5), the change list with take back (RV7), AI cards (0780 adds them here).
**Waits for:** 0777 and 0778 merged.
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
