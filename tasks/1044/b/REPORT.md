# 1044b – Find joints and a built-in crane

1 January 2027 · second AI · `task/1044b-joints-and-built-in-crane` · based on main at `2cc14acf6`, including 1038c.

Codex identifies this session as GPT-6. The brief requested GPT-6.3 Astra · High. I cannot verify the picker label or effort setting here. High was appropriate for the geometry, lifting and rollback checks. No subagents. I used the public test machines only.

## Find joints

Find joints starts from a named base when it can identify one, otherwise the largest body. A light pedestal now carries the first turn and the elbow rides on it. A flat gap by itself or a tight round fit without a movement clue stays unticked. The row tells the user what to check.

I measured **the initial ticks** on the same nine public STEP imports at draft quality before and after the change. I took the rows from `find_joints.rows_of`, included the joints inside ticked mechanisms and cylinders, and compared the result with the links and axes in `tests/data/auto_joints` using `tests/test_auto_joints_score.py`. Each cell gives right / wrong / missed. A missed joint can still be in the list for review.

| Machine | Before | After |
| --- | --- | --- |
| Gantry | 3 / 1 / 1 | 3 / 0 / 1 |
| Mill | 4 / 0 / 0 | 4 / 0 / 0 |
| Cylinder A | 11 / 0 / 0 | 11 / 0 / 0 |
| Linkage A | 22 / 0 / 0 | 22 / 0 / 0 |
| Sequence | 1 / 0 / 0 | 1 / 0 / 0 |
| Sequence frame | 0 / 0 / 1 | 0 / 0 / 1 |
| Crane | 4 / 0 / 1 | 4 / 0 / 1 |
| Four-axis machine | 4 / 0 / 1 | 4 / 0 / 1 |
| Tool changer | 29 / 0 / 2 | 29 / 0 / 2 |
| **Nine machines** | **78 / 1 / 6** | **78 / 0 / 6** |
| Fixed frame, 1 cross tube | 0 / 1 / 0 | 0 / 0 / 0 |
| Fixed frame, 2 cross tubes | 0 / 2 / 0 | 0 / 0 / 0 |
| Fixed frame, 5 cross tubes | 0 / 5 / 0 | 0 / 0 / 0 |
| Fixed frame, 8 cross tubes | 0 / 8 / 0 | 0 / 0 / 0 |
| Fixed frame, 24 cross tubes | 0 / 24 / 0 | 0 / 0 / 0 |

The five frames are generated in `tests/test_joints_1044b.py` with gaps of 0.2–0.6 mm. They have no intended motion. The extra gantry tick was the tight spindle mount. The six misses remain. A moving fit and a mounting fit can look identical in STEP.

## Picks and results

- **Crane from hook** walks back from the hoist to the slew and shows the joints before Enter. Both Lift a cable over and Carry a part can do this at the hook pick. Backspace drops the proposal. Two cranes on the same STEP still answer to their own hooks after save and reopen. A confirmed crane is a new library item with no invented load chart. Check its limits and rigging.
- **Carry a part** takes the button and three model picks, plus Enter for a new crane. It uses the chosen point or a prepared load's lift points, proposes a separate lift animation and saves two crane poses. Both ends must be reachable and include the steps to take and put down the load. The pump skid stood within 5 mm of the ground at both ends of the built animation. An unreachable drop restored the previous crane pose and left no new load. The crawler's own hook also carried the separate skid frame. Physical rope stock and capacity still depend on the equipment data supplied.
- **Rig a folding crane** takes the button, five picks and Enter. It expects nested house, main boom, folding boom and hook groups with recognisable axes and a straight rope. A wrong rope pick left no joints. Use manual setup for ambiguous pins or a different arrangement.
- **More wheel pairs** found seven additional pairs from one loop. Preview and confirm made eight loops on 16 wheels. Matching uses repeated wheel meshes in the same model with matching spacing and aligned axes. Ambiguous pairs are skipped. These are counts of the new actions. I did not time an operator repeating the old workflow.
- **Print** shows the eye width needed and material available. The fixed option leaves the original joint in place. The thicker option changes this print only and still checks for interference. The small test hinge cleared its turn from 0° to 80° in 4° steps. The PC check at 1 in 150 produced 14 closed pieces and four moving joints with at least 0.20 mm clearance.
- **Smaller picks** brought a shaft-end pick 22.36 mm off centre to within 0.001 mm of the pin axis. The track-set pick counted 2 tracks instead of 24 items with the whole tree selected. A tight wire over one sheave shows length change. The speed-step warning names the step and the setting. A real drum still shows winch payout.

## Verification

Linux x86-64, AMD EPYC 9V74, Blender 5.2.3 Python module. New cases failed before the fixes. Checks included 7 frame and joint regressions, 43 Find joints app tests, 50 automatic-joint tests including the stress test rerun with access to the process memory counter, 25 hover tests, the track-set and matching-pair tests, 30 cable-lift tests, 12 crane and deck tests, 9 final hook and carry checks, 33 print tests and 15 moving-cable tests. Some selections overlap.

The seven targeted PC checks passed. They cover gantry ticks, the vessel's own cranes, repeated tracks, the print, folding, carry and moving cable. The new hook and wheel-pair stops passed Go. The guide built and the tooltip report found zero missing. Undo, registration, forms, guide-source and PC-check reference checks passed. The repository precheck passed with the full plan.

The guide and search suite passed 45 checks directly. Chromium blocked the guide's local file URL. The remaining browser check passed with the same generated page served over loopback HTTP in Chromium through Playwright.

## Full-run follow-up, 2 January

GitHub stopped run 53216996785 at Precheck before the suites started. I ran both new files through the repository timing tool (15 tests passed), added the measured time headers and verified the GitHub timing check directly.

Run 53217383467 ran the packaged app. The 16 deck-crane checks passed, including the new click on the orange hook block and confirmation of its joint list. The same run found errors outside those steps. The lifting panel now uses the current scene, and a crane without entered masses has the support fields needed to mark its ground check as unchecked. A rack clicked in place of a hook now gets a pick correction before any planning notice. Cable clicks keep the chosen side of a roller end while joint picks use the shaft centre.

I regenerated the function, tour and PC-check dumps with the three split tests' own write commands. The wheel preview belongs to the popup list only. The Client view permissions are unchanged. The colour inventory records the crane picker's existing theme alert.

The local reruns passed 48 hover, roller-end and wire checks, 51 crane and lifting-path checks, the existing-project panel test and 18 list, popup and colour checks. The panel test, missing support data and wrong hook pick are covered in the new crane tests.

## Handoff

The last push requests the corrected full run. Its result is pending at the time of this commit. Standalone Blender 5.2.3 was unavailable locally. Packaged clicks run on GitHub. No version claimed, queue entry or merge.
