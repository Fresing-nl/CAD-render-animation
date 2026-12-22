# 0780 – The helper's tools in Blender, and their cards in the review (0593 A2)

**Who:** worker · **Status:** running (22 Dec) · **Branch:** `claude/cad-render-animation-0780-dgisca`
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

**What changed.** The tools of 0774 now work on the open project (`blender/helper.py`): the reading tools answer from it,
and a changing tool writes nothing – its proposal waits on a **card** (`blender/review_proposals.py`). The app fills in what
stands now, how many parts it touches and what 0778's checks say; a changed limit is tried on the model first (0777's try)
and put back. The helper gets these checks in words with its answer, never just "ok".

**In the app:** left panel **Review > Proposed**, under the motions list so nothing above it moves: cards grouped by what was
asked ("by Claude Desktop", "by the app"), ✓ / × on each row and **Accept all**. A click on a row lights its parts up and
opens the card over the model: what would change, what stands now, the checks, Accept (Enter) / Skip / Accept all, arrows for
back and next. Only one card is open at a time: a motion's or a proposal's.

**How it behaves**
- Accept = one undo step; the value is read back into the record and the motion is checked again. Ctrl+Z puts the card back to
  waiting, a redo accepts it again.
- A card is done whole or not at all: when one of its values cannot be written, the others are taken back.
- A value the user changed meanwhile is said and not written; Accept again writes it.
- Accept all goes in order and stops at a card with a problem, which it opens.
- Run level "stops in doubt": what is fine is applied by itself; the first card in doubt stops the run. A new joint or
  cylinder, a joint's parts and an answer to a note always ask.
- What the app would refuse (a part that a cylinder moves already …) is said to the helper before a card appears.
- Client view: reading tools only, no card can be accepted or skipped. "No AI" refuses every tool. Both are read at each call.
- A project never saved keeps the records in memory and writes them at the first save.

**Different from the brief:** one tool call = one card, also when it holds several records (a joint with its two limits is one
Accept and one Ctrl+Z), as study 0749 section 11 has it. The brief said one card per record.

**Tests.** `tests/test_helper_bpy.py` (46): the 30 recorded requests replayed on the real functions (23 on the crane, 7 on the
gantry) with the same answers and proposals as the pure tests, every card accepted, one undo step each; and 16
tests of the cards. These run in Blender as a Python module, with the undo steps counted. The real app
(`tools/ui_test_review.py`, 35 → 45 checks) presses Accept, Enter, Skip and × and does Ctrl+Z twice and a redo for real.
PC-check line `motion.proposals`, tour stop "Proposed changes on cards" (an example of three cards), function entry, guide
section with a picture. No lesson step: without a helper there is nothing for the user to build himself.

**Pictures** (`tasks/0780/`): the card and the list in dark and light, the test crane.

**Measured** (4-core web machine, no graphics card): a card for a limit, tried on the crane and checked: 0.19 s. Not measured
on a large model.

**Runs:** one full run, green the first time (14.8 min, 169 jobs); a second full run after merging `main` (the push before it, without the full-run mark, only got a lane run), because task 0822 had added a line at the same place in `tests/test_undo_rule.py` (both lines kept). **Model · effort:** Opus · Medium, right for this task. No subagents.

**Open, for 0781**
- The door is `helper.session(scene, run, ai_level)` + `helper.call(session, tool, args)`, on Blender's main thread only. The AI
  level is an argument now; 0781 stores it with the project and passes it.
- The cards of a session are in memory: after reopening a project the records are in the review folder, but waiting cards are
  not shown again.
- The list shows at most 12 cards of a request; › on the card reaches the rest.
- Independent check: the second AI's review after the merge, as the brief says.
