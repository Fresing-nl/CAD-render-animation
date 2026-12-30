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
