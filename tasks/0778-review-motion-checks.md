# 0778 – Review RV2: the motion checks

**Who:** worker · **Status:** running · **Branch:** `claude/determined-hopper-e15lso`
**Started by:** lead, 21 Dec 2026 (study 0749's RV2; owner's pick 14: motions first)
· **Model:** Opus · effort High (geometry over every pose; big models)
**Area:** new `core/review_checks.py`, `blender/review_motions.py`, their tests. No shared file but a read of the clash
check and "left behind".
**Not:** the try (0777, beside), the UI (0779), the film rules (RV6).
**Waits for:** 0776 merged (a check names its thing by id). Runs beside 0777.
**Independent check:** a **Claude breaker subagent** (new geometry) – the planted-mistake models of 0749 plus models it
makes itself – and the second AI's review after merge.

## Goal

Every motion in a project is checked without AI and the result is said in words, not a score: a limit too small, an axis
the wrong way, a part left behind, two moving parts that meet, a mechanism whose links no longer close – in three levels,
from the base outwards, and on a big model as a job with progress and Stop.

## Background (read only these)

- `tasks/0749/DESIGN.md` sections 5 and 6 with their v2 / v3 changes; the prototype `tasks/0749/proto/review/checks.py`,
  `motions_bpy.py`, `planted.py`, `tests/test_motions.py` on the branch `claude/confident-mccarthy-3m80u6`.
- 0749's report "Small faults in the app the prototypes met" (a joint whose parts were all deleted stays "valid",
  limits typed lowest above highest sorted silently …) – the checks say these, they do not fix them.
- CLAUDE.md design rule: on big models only the parts a motion moves, and what is near them.

## Do

1. The seven checks of §5 in words, three levels, moving parts against each other too; the order from the base
   outwards (a fault high in the chain is said once, at its root).
2. `check_all(project)` as a job with progress and Stop; the first look on the 25k-part ship and the stress model under
   a time named in the report (measure, then set the bar).
3. The "checked" mark of §6: what makes it fall off (a change of the thing or of anything it hangs on), with the reason.
4. Results go to the review folder as records of kind "check" (0776's store).
5. Tests: every planted mistake found on crane, gantry and linkage; no false alarm on the tour's sets (list any).

## Done when

- [ ] all planted mistakes found, in words; the tour's sets without false alarms (or each listed with why)
- [ ] the time on the ship and the stress model in the report; Stop works
- [ ] breaker findings fixed or listed; merged after a green run; report filled in (model and effort, right or not)

## Not in this task

The list and card UI (0779); film checks (RV6); fixing the app faults the checks find (lead makes tasks).

---

## Design (worker, before the breaker)

- **`core/review_checks.py`** (no Blender): the seven kinds `IDS`, three levels; one function per kind that turns
  measured numbers into a check `{"id", "level", "says", "things", "numbers"}` (`left_behind`, `limits_settings`,
  `limits_wanted`, `follower_limits`, `against_steps`, `against_follower`, `way_round`, `rod_stroke`,
  `clash_on_the_way`, `nothing_moves`); the level rule (`inside` / `beyond`: inside what the film and the lead motions
  ask = problem, only beyond it = look); `merged` (several remarks of one kind = one line); `base_outwards` (the order);
  `said_once` (a remark made lower in the chain is said there only; a problem above a bad joint names it as the root);
  `print_of` / `why_fell` (the mark's print in 7 parts); `check_body` / `about` (a `check` line for 0776's store, kept
  shallow: lists as one text).
- **`blender/review_motions.py`**: `steps(scene)` = every motion as plain data in order (joints by carrier = the
  nearest joint above the arrow in Blender's parent chain, and after their leader; a joint's mechanism and cylinders
  right after it; lead motions; animation motion steps); `checks(scene, step, deep)`; the **test move** `sweep` (the
  joint through 5 values + the film's ends with `joints.set_value`, followers / cylinders / mechanisms follow, every
  part's world place read in one `foreach_get`, the pose put back in a `finally`; kept by a signature until the print,
  values, other joints or the file change; `forget()` at load / undo / redo); only the moved parts and what is near
  them are measured (boxes, then 0593's gaps with a BVH; the clash check's own `narrow` pair test, start depth taken
  off, moved bodies against each other too, a tool in its workpiece left out, at most 400 pair tests);
  `Job(scene)` = `check_all` as a job: `step(seconds)`, `stop()`, `progress`, `words`, `results`, `summary` (a test move
  never yields half way, so Stop leaves the pose as it was); `write(scene, results, store)` = one `check` line per
  motion; `mark_checked` / `marks_now` / `unchecked` = the mark (ids given at mark time to the thing, its leader,
  carriers, rows' joints).
- Shared files: `fresing_render/__init__.py` only gets the register / unregister call (an addition). No saved field
  (results and marks live in the review folder). No button (0779), so no function entry, PC-check line or tour stop.
- Tests: `tests/test_review_checks.py` (the rules), `tests/test_review_motions.py` (planted mistakes on crane, gantry,
  mechanisms; order; the job and Stop; records; marks stand / fall / come back; a real model update; every tour set
  without a problem, or listed in `KNOWN` with why).
- Breaker: one Claude subagent in a worktree, given the code and the brief, not this design's reasoning.

## Report (filled in by the chat that did the task)
