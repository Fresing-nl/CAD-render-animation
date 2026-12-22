# 0778 – Review RV2: the motion checks

**Who:** worker · **Status:** done (0.2.617) · **Branch:** `claude/determined-hopper-e15lso`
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

- [x] all planted mistakes found, in words; the tour's sets without false alarms (or each listed with why)
- [x] the time on the ship and the stress model in the report; Stop works
- [x] breaker findings fixed or listed; merged after a green run; report filled in (model and effort, right or not)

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

**What changed.** New `core/review_checks.py` (the rules and the words, no Blender) and `blender/review_motions.py`
(the motions in order, the test move, the job, records, the mark); `__init__.py` only registers it. No button, saved
field, tour stop or PC-check line (the UI is 0779). The seven checks: left behind, limits, clash on the way, rod stroke,
against (rows / followers working against each other), way round (a step or name that promises up / out goes the other
way), nothing moves. Level rule: inside what the film and the lead motions ask = **problem**, only beyond it = **look**;
a fault high in the chain is said once, at its root. "Left behind" is judged in two poses: the pose the project stands in
(0593's 150 mm) and, for parts **touching** as drawn in CAD (≤ 1 mm), value 0 – so a slider left at its far end does not
hide a wheel that stays behind, and a tyre packed beside a folded outrigger is no false alarm. Results go to the review
folder as `check` lines (0776's store, writer `w-0778abcd` in tests). The mark falls off with the reason in words when
the thing, its leader, carriers, the joint it works on (axis, limits, a cylinder's stroke), its parts or the rows'
joints change, and stands again when the change is undone.

**Tests.** `tests/test_review_checks.py` (14), `tests/test_review_motions.py` (16 + one per tour set, 83),
`tests/test_review_motions_break.py` (29, the breaker's). Planted mistakes all found in words: crane (boom limit too
small, axis flipped → "should go up, but 'Boom' goes down" + the clash, trolley left behind, rod past its stroke, rows
against each other), gantry (Y limits too small for the program, Z flipped), linkage (beyond the film, a step it
cannot reach). Tour sets: no problem except five, each true as measured and listed in `KNOWN` with why – `place` (a
lead row for the trolley the set removed), `update` (only the boom has a joint: it passes through the trolley below
20°), `flex_drawn` (CAD hoses taken out of the hose list stand while the arm moves), `doublearm` (Z to −422 mm leaves
the Z rail 472 mm off), `workshop_crane` (the conductor line 9 mm from the bridge at the start, 146 mm at 6061 mm).

**Times** (4-core web machine, bpy module, test move of every motion; the first look of settings only is instant):

| Model | Objects | Motions | List | Settings only | Full check | Per motion median / max | Result |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Stress (topside) | 11,558 | 8 | 0.3 ms | 0.02 s | 12.4 s | 0.92 / 5.2 s | 0 problems, 6 looks |
| Ship 25k | 24,934 | 12 | 0.4 ms | 0.06 s | 34.0 s | 2.15 / 7.2 s | 0 problems, 10 looks |

Bar set from this: the first look ≤ 0.1 s; a full check about 3 s per motion on 25k. Stop takes effect after the
motion being checked (at most ~7 s on the ship), the pose is put back after Stop and after a whole check (tested), and a
job whose project was closed or undone stops itself with a sentence.

**Breaker** (Claude subagent in a worktree, given the code and the brief only): 20 findings, all fixed, its tests kept
in `test_review_motions_break.py` – a kept test move stale after a part was moved / hidden / the axis flipped twice, a
motor (one full turn), a clash missed when the slider stood elsewhere, way round read where the step does not move the
joint, Move cylinder beyond its stroke, a rod on a follower, two lead motions with the same fault, five marks that did
not fall (step limits, arm joint, coupling leader, lead slider values, cylinder stroke), left behind on a full-turn
joint and depending on the slider, a built animation, a joint with all parts deleted, long names with quotes, a
mechanism step out of reach, save and reopen, an edited program file, listing speed once ids are given, a job on a
closed project, names and set-up steps taken as promises of a direction, a cylinder whose arm joint was removed.
**Listed, not fixed:** writing ~120 step check lines is slow (0776's `link_to` / `_own_id` walk the store per line – a
0776 matter); the level of a remark can depend on the slider position (the range asked includes "now", on purpose); a
follower of a motor gives a big-reach look; a test move looks at 5–8 moments, so a clash that lasts only a few degrees
between them can be missed (the line says to run Check for clashes on an animation).

**Runs.** Lane run 50889400008 green; `[full run]` 50895662957 red: one real fault (a key `fr_program_abs` that nothing
writes, flagged by `test_compat_fields`) and two known flaky real-app pieces (`quiet`, `switch`); fixed and a second
`[full run]`. The job-count ceiling test (`test_ci_tools.py`) went to 157 with a note: the new files make 153 jobs, a
few more once their times are recorded; the third full run beside two others with a claim held then runs all but 26 of
its jobs at once (open point for the lead).

**Merged:** 0.2.617 – land run 50931961020 (catch-up, green after one re-run of the Windows Defender part), fast-forward b7caf14.

**Model and effort:** Opus · High – right: new geometry over every pose and two rounds of false alarms on the tour sets
needed it.
