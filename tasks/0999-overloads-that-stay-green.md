# 0999 – Overloads that stay green

**Started by:** lead, 29 Dec 2026, from the second AI's reading of what landed (`tasks/0998/a/REVIEW-2nd.md`; its numbers 1 – 6 are used here, each with the way to repeat it)
**Order:** b can start now; a after 0858e is on `main` (same files) · **a and b never take each other's files**

**The rule behind both:** a load the app knows is counted everywhere, or the row says "not checked". A green row next to a red one for the same lift is the worst answer the app can give.
**First step in both:** repeat each fault as the review writes it. One that does not show is no fault: say so in the report. A test for each that fails before the fix.

# 0999a – The lift's checks count the load that hangs

**Who:** second AI (lead, 29 Dec 23:5x), in the chat of 0982, right after it: the same files · **Model:** GPT-6.3 Astra · High · **Status:** open, after 0982 is built · **Branch:** `task/0999a-checks-count-the-cable`, starts from `task/0982-lifting-no-wrong-green` · **Lead review before merge: yes**
**Area:** `blender/lifting_path.py`, `lifting_rig.py`, `lifting.py`, `ui_lifting.py`; tests; guide where a sentence changes

1. **Number 2:** the chart adds the hanging cable, the live checks (C1, C10) and the lift path do not: 60.65 t against 12.80 t stands red while C1 stays at 0.45 t and green. One function gives the load at a frame; chart, live rows, path, sheet and plan all ask it. Search every other reader of the load for the same gap and list them in the report.
2. **Number 4:** a hole made narrower after Hang keeps the old green row (27 % instead of 21 % red). What a check read is what makes it stale: hole, pin, thickness, edge, not the axis alone.
3. The time-point search must find the worst moment of a load that changes along the way (cable laid down, load set down), not only of the path.
4. (lead, 29 Dec evening; `tasks/0996/b/REVIEW-2nd.md`) "The set's own master link does not go round this hook" stands on the panel when one hangs the load, but not in Check afterwards and not on the PDF, where "Shackles, gear" is green. It stays a row of its own, red, in Check and on the sheet, with both sizes; the green row says what it covers. `lifting_plan.py`, `core/lifting_path.py`.

# 0999b – The transporter's weight, and what Shuffle and Remove take with them

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start · **Branch:** `task/0999b-hidden-weights` · **Lead review before merge: yes**
**Area:** `blender/transporter_load.py`, `ui_transporter.py`, `vehicle_loads.py`; tests; guide where a sentence changes. **Not:** `lifting*.py` (a), `ground_drag.py` (0890f runs there), `vehicle_sets.py` (0884m; when a fix needs one line in it, write it in the report)

1. **Number 3:** a weight typed on a transporter that now goes along with another stays hidden and wins: 7.45 t per line instead of 69.0, no warning. What the panel shows is what is counted; a hidden typed weight is shown or dropped, never used silently.
2. **Number 5:** a load made larger by a modifier (Array and others) is weighed as its plain mesh: 14.05 t per line instead of 53.3. Weigh what stands there.
3. **Number 1:** Shuffle takes a trailer away whose shape is animated through shape keys: count shape keys, their drivers and actions as "handled by the user".
4. **Number 6:** Remove says "it stays where it was" and moves a load that also had a parent of its own by 12 m. It really stays, at every frame, also with a parent that moves.

## Not in this task

New functions, other sums. The words of the panel stay but where they are wrong.

## Report

(a and b each their own)

### 0999b – 29 Dec 2026

**Result:** all four faults showed as the review writes them; all four are mended. Branch `claude/affectionate-franklin-ifbdcm` (a web session may push only there). **Not queued: waits for the lead's reading.**

| Review's number | Before | Now |
| --- | --- | --- |
| 3, a hidden typed weight | 7.45 t per line, no warning | 69.0 t against 48.8, a warning for each of the two beds |
| 5, six boxes by an Array | 31.4 t, 14.05 t per line, no warning | 188.4 t, 53.3 t per line, a warning; the drive takes as many frames as with the modifier applied |
| 1, a shape moved by shape keys | Shuffle took the trailer away | it stays |
| 6, a held load with its own parent | moved by 12 m | stays within 1 mm at every frame looked at, also with a parent that is keyed, driven or hangs on one that moves |

**What changed**

1. **Weight.** One function (`transporter_load.together`) finds who leads, as Build does; the panel, the reading and Build all take the weight typed for that one. A weight typed for another one
   does not count. While the shared weight is 0, the panel and a Build say: "Not counted: the 10.0 t typed for 'Rear', which goes along with 'Front'. Type the weight of the whole load for 'Front'".
   Found on the way, the same gap: with three in a row (the third goes along with the second) the panel showed another weight than Build used, and with a partner that is gone from the scene the
   panel showed that one's weight.
2. **Modifiers.** The shape as it stands is weighed: modifiers, shape keys, copies that nodes only place, also inside a collection instance. A Mirror of a half with its cut closed leaves one wall
   inside; it counted as open and 62.8 t weighed 2.4 t: such walls are left out now.
3. **Shuffle.** Shape keys on a vehicle's own part count as the user's, moving or not. No line in `vehicle_sets.py` was needed.
4. **Remove.** The thing keeps its parent and its hold; the hold points at a small empty ("… stand") where the vehicle was. The same for a Child Of the user made himself, when the thing has a parent
   or keys. On a moving ship a machine rides on as before.

**Tested** (4-core web machine): `tests/test_hidden_weights_0999b.py`, 33 tests, among them 100 loads by chance with parents that move and 40 random ways to link three transporters. Its first 30
tests ran on the old code: 28 failed. Green too: the transporter, vehicle set and vehicle keep files (135 tests).

**For the lead**
- A project where the weight was typed **only** for the second transporter gave that weight before. It now gives the estimate, and says so.
- Left as it is: after a Build, **scaling** a load does not refresh the panel until the keys are cleared (moving is the film itself, so 0961 leaves these out); a modifier or a mesh edit does refresh it.
- A load of **only** copies placed by nodes, or of a curve or text, is not seen by the bed at all (`ground_drag._shapes`, not in this task): Build says that it stands on nothing and stays.
- `transporter._with_it` (the metres to the farthest partner, for the drive's plan) still looks one link far, not along a chain of three.

**Runs:** one `[full run]`, 52611822480 (commit 30d11f12): **green on its second attempt.** The first had 2 red jobs of 186, both outside this change; "Re-run failed jobs" once, no new push:
- `test_auto_joints.py::test_stress_model_steady`: 11.1 s of the 10 s allowed. 8.3 s on the web machine with the code this branch started from. Task 0988's run 52607017021 was red on it the same day (10.1 s).
- real app `readyjoints`, "Esc puts it back" (27/28: the hook stayed turned). 28/28 on the web machine with this change. Run 52581990657 (`claude/brave-dirac-mvl17e`) was red with the same number the same day.

Neither cause was looked for; both may want a small task. GitHub's list still shows spare copies of the job "real app r50" as "queued": the copy that ran is job 162854430827, green.

**Model:** Opus · High, right for 4 and the Mirror; 1 and 3 alone would have been Medium.

### 0999a – what the hook carries

Started on 0982 and brought in its 30 December fixes. No transporter files changed. New tests in tests/test_lifting_0999a.py use the existing sample cable, spreader, box and landing scenes.

1. Repeated 0998a finding 2. At frame 185 with two slings and 3,000 kg/m, the chart read 60.65 t against 12.80 t, 474% red. Check and the drawing still had 0.45 t, C1 4% green and C10 1% green. Now the rows and drawing match the chart. The line pulls 6.77 t against 4.50 t. At 10 kg/m the gross is 884.3 kg. At zero the weight is unknown. A separate 2 t box at 1.2 adds exactly 2.4 t.
2. Repeated the 18 to 10 mm hole edit from finding 4. I could reproduce the missed change. I could not reproduce 27% green on top of 0982 because the beam's top slings already lacked a known limit. The stale hang now asks for Hang again. The new hang says 21% red because a 14 mm pin cannot pass through a 10 mm hole. The test also changes the plate, shackle size and picked mesh. Pin and jaw sizes come from the set and resolved gear. The rim comes from the picked part.
3. Starting Check at the empty hook used to give 0.45 t even at the worst moment. The search now samples each cable picture as well as the keys and the continuous motion between them. The 489-frame example peaked at about 684% crane use near frame 206 and 150% line pull at frame 184. Compared both maxima with a frame-by-frame pass and replayed the reported moments. A separate test starts Check at the end of a lift onto a bed and finds the loaded peak before set-down.
4. Repeated the 90 t box on the AT-500. The 85% working load check passed while the hook warning existed only in the hang notes. Hook fit now has its own red row giving the 483 × 270 mm link and the 630 × 353 mm one drawn. Verified the live and path rows and unpacked the written PDF. Raised the hang and path rules so a saved result without the new checks expires.

#### Other readers checked

- lifting.load_at gets the carried cable and gear from cable_lift's contacts and visibility keys. Two slings count the span once. The hook block remains the chart's responsibility. The chart, Hook to here, Load panel total, line pull, lifting_path live and path rows, use bar and film data use those numbers. lift_readout and core/lift_place use the pose checks and give the reason for an unknown weight.
- lifting_plan uses the pictured frame for the chart, step and drawing. lifting_zones uses it for the reach rings, support footprints and HTML sheet. The sheet names the cable at C1's own moment. Updated both drawing comparisons to use the step's frame, including an independent replay in Blender.
- lifting_ship_rows checks the ordinary lift free of its bed. Its wave calculations assume one constant mass, so they cannot give a green rating for a changing cable. winch_sea uses the box for motion. lifting_hook_choice selects a loader crane's hook before the lift. The cable step requires a rope hook. Propose clears the film before lifting_path and lifting_landing plan the next lift.
- lifting_rig, lifting_inhook, lifting_wrap, gear_rating, gear_window, ui_gear, the gear list in lifting_plan, parts_list and the Load header describe the selected load and the gear on its own legs. lifting_multi, lifting_multi_table and lifting_multi_plan divide a different, shared lift among cranes. The lifting tour reads the rigging mass, and the deck, crane-making and two-hook examples use the chart readout. No extra cable was added to these separate gear or shared-load calculations.

#### Verification

The four original regression cases failed before the fixes. Five now pass including set-down. On the combined branch 25 selected cases passed, including the 0982 follow-up, two independent drawing comparisons, the seven rules fixtures and the drag test. The earlier 16-case run also covered the three cable gear choices and the plan exports. Linux, Blender 5.2.3 as a Python module. Guide built. Precheck passed with the release lookup unavailable locally. No local Windows or physical lift test. Saved the unfinished branch without CI on resuming, then requested one [full run] on the finished branch. Codex GPT-6, requested GPT-6.3 Astra · High. Exact picker and effort unavailable. High suits the risk. No subagents.

#### Follow-up to run 52666522557

Suites 18 and 38 passed a small plan containing only side pull or rigging ratings to the row reader. The reader expected every plan to have the new hook_fit field. Reproduced the exception in the unchanged side-pull test and made the warning optional. The test still checks the exact 38° sideways pull and 108% use. The actual hook mismatch still prints red. After the fix 33 side-pull, path and 0999a tests passed, then 34 mixed-rigging and own-gear tests passed. The owner limited the branch to one full run. The local CI planner would turn even an unmarked repair push into another full run, so the repair uses [skip ci].

#### 0999a and 0982 together after 1000i

Continued from `841f05a54`, including 0982. Merged main `af283acf2` in `9b87dd5ee`. Landing measures both original and copied parts, including hits below the crane. Only a miss falls back to ground. The copied deck under the resting beam and 1000i’s 4 m slot passed together. Regenerating the tour kept deep_slot at 245. The merge tool also flagged crane animation keys. The same two sets built from untouched main matched the merged result locally, so the stored animation data stays as on main.

Reproduced both findings assigned to this branch in 1011b before fixing them.

- After picking two heavier chains, the PDF still gave 73% for Chart at sea beside 104% for Crane use. With no second Hang, both now read 104%. The live and sheet checks use 1,041.12 kg on the 1 t wave chart instead of 728.8 kg. The test changes Size on both legs, reads the ordinary and forced live rows and checks the written PDF.
- Lowering the bed’s top by 0.60 m with a shape key left the old path current. The path now turns grey and another Check reports the gap in red. The first fix also expired the path when playing the cable. The check now follows user modifiers and shape keys and leaves the app’s cable motion to the frame load calculation.

Linux with Blender 5.2.3 as a Python module. The merged branch passed 102 local tests before the two review fixes. All ten side-pull tests passed, including the small plan without hook fit. On the final code `3f1f0048d`, ten targeted tests passed together. They covered all five 0999a cases, the copied deck, the slot, both new regressions and the drag test. With 600 nearby parts, the AT-40 took 5.19 ms per drag step with the ground drawing on and 3.00 ms off, zero scene passes during motion. Guide built. Precheck passed. No physical lift or local Windows test.

Codex GPT-6. The brief requested GPT-6.3 Astra · High. I cannot verify the picker variant or effort. High suited the interactions between the live rows, playback and print. No subagents.

One combined [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52764961049) on `3f1f0048d`, **green on attempt 2**. On the first attempt 159 jobs passed and Linux suite 40 timed out during pytest at the 19 minute limit. My request to retry failed jobs returned HTTP 403. The same run was subsequently retried and suite 40 passed in 17.2 minutes. The final verdict passed. I also ran its 34 files locally with four pytest workers. 1,041 passed in 18 min 40 s, with one browser check skipped in test_lead_loops_0695. No second full run. Both tasks stay on this branch for the lead.
