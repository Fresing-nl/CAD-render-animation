# 0583b – Test tour: "Lifting: plan and drawings" fails right after "Lifting: clearance and zones"

**Who:** worker · **Status:** done (0.2.447) · **Branch:** `task/0583b-tour-lifting-order`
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

- [x] the test fails before and passes after; the lifting set's stops pass in normal and reverse order
- [x] GitHub green, merged; report with what the earlier stop left behind

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Sonnet), 10 Dec 2026

**What changed:** the cause was not the lifting code. The automatic run renders a stop's picture (it makes the picture
small, and that refits the camera, which "Tour lifting zones" shares with the plan stop); the next stop's Go restored
the saved scene but not the camera's place, so the camera sat higher and elsewhere and the boom stood between it and
the load. `tour._shot` now stores the camera's place on the camera (key `tour_cam_<shot>`, not an `fr_` key) and
`tour.apply` puts it back after the saved scene. Version 0.2.447, tour.py only.

**Tested and measured:** reproduced first with the real automatic run (`FRESING_PCCHECK_ONLY=tour.build,tour.lifting_zones,tour.lifting_plan`:
plan FAILED with the same message; plan alone OK). New test `test_lifting_stops_pass_in_any_order` (stops rendered like the
automatic run, zones then plan, normal order, reverse order) fails before and passes after; all 21 tests of
`tests/test_tour_lifting.py` pass (2 min). GitHub: one `[full run]` green, one catch-up green, fast-forward to main.
2 runs. Every other lifting stop passes in both orders; no other stop was found failing.

**Open points / follow-up tasks:** other sets that share one camera between two stops are protected too (the fix is in
`apply`, for every saved scene). 0583a's pieces can now put these two stops next to each other.
