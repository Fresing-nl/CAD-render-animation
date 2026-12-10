# 0583b – Test tour: "Lifting: plan and drawings" fails right after "Lifting: clearance and zones"

**Who:** worker · **Status:** open – can start · **Branch:** `task/0583b-tour-lifting-order`
**Started by:** lead, 10 Dec 2026 (found by study 0583's trial 1; the owner's 0583 picks 10 Dec) · **Model:** Sonnet ·
effort Medium
**Area:** `fresing_render/blender/tour.py` (the two stops' Go / set-up, around lines 7330–7350), the lifting code a Go
calls only if the fault is there, a test in `tests/test_tour_lifting.py` (or a new small test file). Version: raise it
only if app code changes (then a tour `changed=` stamp as the precheck says).
**Not:** the CI layout (0583a); other stops.

## Goal

Each tour stop's Go sets everything it shows by itself, so the stops pass in any order – on the owner's PC (the whole
tour runs these two one after the other) and in 0583a's pieces (stops get new neighbours).

## Background

Study 0583 trial 1 (run 48462281670): the stop "Lifting: plan and drawings" failed with `'BOOM BASE SECTION' is between
the camera and the CoG` when it ran right after "Lifting: clearance and zones". Today they run in different halves on
GitHub, so it never shows there. Likely the earlier stop leaves a camera, crane pose or view the later Go does not set.

## Do

1. Reproduce: Go of `lifting_zones`, then Go + check of `lifting_plan`, in the bpy module (`tests/test_tour.py`'s
   set-up). A test that fails before the fix.
2. Fix so `lifting_plan`'s Go sets its own camera / crane pose / visibility (and the same for `lifting_zones` if it
   leans on what ran before it). The numbers each stop's check reads stay as they are.
3. One more look for the same kind of fault: run every stop of the `lifting` set in reverse order once and in the
   normal order once; list any other stop that fails in either and fix those the same way (or list them in the report
   for a follow-up if they are not lifting stops).
4. Lane run, one `[full run]`, the claim, merge (CLAUDE.md section 2).

## Done when

- [ ] the test fails before and passes after; the lifting set's stops pass in normal and reverse order
- [ ] GitHub green, merged; report with what the earlier stop left behind

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured:**

**Open points / follow-up tasks:**
