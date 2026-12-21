# 0780 – The helper's tools in Blender, and their cards in the review (0593 A2)

**Who:** worker · **Status:** open – waits for 0774 and 0779 · **Branch:** `task/0780-helper-tools-in-blender`
**Started by:** lead, 21 Dec 2026 (0593's A2, changed by 0749 §9; owner's picks 7, 8)
· **Model:** Opus · effort Medium (calls the app's own functions; the hard parts – ids, try, checks – exist by then)
**Area:** new `blender/helper.py`, `blender/review_proposals.py`, `tests/test_helper_bpy.py`; additive: a "Proposed"
part in 0779's list and card bar.
**Not:** the link for an AI app (0781), the whole change list with whose value and take back (RV7), an Ask box.
**Waits for:** 0774 (the tool layer) and 0779 (the review list) merged.
**Independent check:** the second AI's review after merge.

## Goal

Each tool of 0774 does its work through the app's own functions: reading tools answer from the open project; a changing
tool's proposals become records with `before`, `parts` and `checks` filled by the app, shown as cards in the review –
Accept, Skip, and "Accept all" for a plan the user has seen; one undo step per accepted card; the written value read
back into its record.

## Background (read only these)

- `tasks/0774/TOOLS.md`; `tasks/0749/DESIGN.md` sections 3 and 9; `tasks/0593/proto/helper_bpy.py`.
- The owner's picks: "Every step" (cards, Accept all for a plan seen) and "Stops when in doubt" (7); changes as cards in
  the review list (8).
- The functions the crane lesson uses: `joints.create`, `joints.set_value`, `cylinders.create`, the block and anim
  operators. `props.py`, `animation.py`, `joints.py`, `cylinders.py`: **not edited**.

## Do

1. A `ProposalSink` for 0774 that turns proposals into records (0776's store), fills them from the project, runs the
   test move as a try (0777) and the checks (0778), and returns the checks in words to the caller – never "ok".
2. "Proposed" in the review list: one card per record, grouped by run ("by Claude Desktop", "by the app"); Accept /
   Skip / Accept all; the run level decides when it stops.
3. Reading tools answer from the open project; the Client view and the project's AI level go through 0774's gate.
4. A test driver that replays 0774's recorded calls against the real app (crane, gantry): the same results as 0774's
   pure tests, now with real joints.

## Done when

- [ ] the 30 recorded requests replayed in the real app: proposals, checks and refusals as expected
- [ ] one undo step per accepted card; Skip leaves no trace but its record
- [ ] cards in dark and light (picture); merged after a green full run; report filled in (model and effort)

## Not in this task

Any network or port (0781); whose value / take back (RV7).

---

## Report (filled in by the chat that did the task)
