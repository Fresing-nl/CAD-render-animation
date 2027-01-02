# 1044a – A changed model keeps its motion

## Design

The worker owns the branch, the model update, its checks and the guide. Match picked geometry in the part's own coordinates, then carry its axis through the new CAD placement. Check doubtful matches in the update report. Reuse the report for the other motion checks and actions.

An independent tester owns only scratch probes outside the checkout. Change a generic assembly in unexpected ways and check actual motion and warnings through the update. No edits to the branch.

## Report · 1 January 2027

Branch `task/1044a-model-update-holds` from main `2cc14acf6`, with 1038c. Generic test data only. No queue, merge, version change or edit on main. The running log is [PROGRESS.md](PROGRESS.md).

A picked axis now has its part ID on the joint. The joint frame at zero and the old CAD placement give its position and direction in that part. The update compares both revisions before replacing meshes. It uses the new placement for the rebuild and retains the original frame for rollback. A missing face, a choice between different axes or a disagreement between a shaft and its hole marks the joint. **Pick axis for** selects it and opens the usual picker.

**Parts** and **Motion** appear in the preview and applied report. Motion groups **Lost**, **Look at this**, **Moved along** and **Kept**. The first two groups name the items to check. The applied report checks what actually came back. Close it and use **Last model update** to reopen it. Each copy contributes its own results. The guide, tooltip, PC check `model.update_motion`, compatibility list and What's new are included.

### Where a place is kept

| Saved place | What follows, or what the user sees |
| --- | --- |
| Turning or sliding axis, picked shaft or hole | Compare the local lines, including a matching line on a moving part. An unchanged line wins. A relocated line needs a single old and new axis. Preserve the direction through a flip. Flag doubtful picks and offer the picker. |
| Flat face, older or manually entered axis | Check the local point and normal against the new triangles. Older joints can use a matching round member. An unconfirmed move calls for an axis check. |
| Joint stack, lead, follower, limits, saved poses | Rebuild in parent order, reattach the riders, restore values, ratios and numeric limits. Steps refer to the joint. A changed machine may need different travel limits. Check them before playing. Missing pose parts also appear in the existing loss report. |
| Cylinder barrel, rod, stages, two pins or ball ends | Rebuild from carrier-local frames. The cylinder code aims at the new rod pin and checks ball seats. Missing ends and changed carriers need a check. |
| Linkages, closed rings, drive joints | Rebuild from parts and joint references. Check changed supports and report failed rebuilds. |
| Track, belt, digging chain, wheel, block and pads | Refit the loop with its settings and speed joint. A failed fit names the loop and offers the right maker. Only orphan maker tags on the chosen wheels authorise the cleanup question. A confirmed removal remains undoable on failure. |
| Cable ends, contacts, guides, drawn clicks, drums, clips, hoses and drag chains | Refit on matched parts, remap drawn click IDs after a rename, check changed supports. A unique matching extra lane offers the closest route with its diameter and look. The click reruns cable drawing checks. |
| Lift point and sling wrap | Keep the local pick on its part. A reshaped support gets a specific warning to check Lifting gear before lifting. A missing support is named. |
| Snapped measurements, CNC work zero, label and trail point | Local coordinates follow placement. A different shape or missing part needs a check. The existing parts report also handles lost paint and decals. |
| Camera focus, target, riding part and animation steps | Focus follows its constraint target. A missing target leaves a warning. Aims and rides use part IDs. Fixed cameras and world-space path points keep their world positions. Steps with a missing joint or changed reference are called out. |

### Checks and measurements

- Red first on the stationary axis, missing or competing holes, the absent motion preview, a lost chain, silent maker cleanup, the extra lane and a stale cable click after a roller rename. More tests caught a flip losing its pick and duplicated results for model copies.
- **14 passed** on Blender's Python module 5.2.3 in `tests/test_update_{motion,loops,lanes}_1044a.py`. Includes a failed update and rollback, reopening the report, keeping a user's joint, refusing cleanup without confirmation, checking lift and measurement picks, focus and step aim, and drawing the sixth cable once.
- Three consecutive STEP revisions of a generic machine with two tracks, a chain on a swinging arm, five drawn cables, a shaft and a cylinder. Longer frame, moved shaft, larger shaft and wheel, added cover, renamed roller and deleted bracket. Each revision drives the joints or their leaders and checks rotating centres within 0.1 mm, all three running loops, the cylinder and all five routes. A separate seeded test runs 30 changes in placement, local axis and radius.
- **Independent tester** wrote and ran scratch STEP probes only. The original 500 mm move gave 707.107 mm of walk in a quarter turn without a warning. On replay, nine clear cases including baked geometry, tilt, reverse direction, a rider, a new pick and a frame bore stayed within 0.0007 mm. A pick on a second model reached x = 0.7 m. Missing, competing and deleted bores and three shaft/hole disagreements were flagged before and after Update. I replayed with the Motion rows printed. No tester code was merged.
- PC check measured **0.0001 mm** of walk after the 500 mm move. Separate overlapping runs passed 201 model, chain, joint, cylinder, coupling and copy tests, 83 update and copy checks, and 66 registration, compatibility, undo and PC checks. The repository precheck passed with the full plan.

- The 37.5 MB guide built. 33 guide checks passed across the initial run and retry. The installed browser blocks local file URLs. A separate headless browser via Playwright ran the page checks and measured 1108 px for the Motion and Scene contents against a 1032 px limit. Both generated contents lists compare identical to main. No navigation or style changes are included.

### Boundaries and verification still needed

- A STEP file gives geometry and placements. A single round feature replaced by an unrelated single feature may look like a move. A moved flat face that cannot be confirmed at its old local point needs another pick. A warning does not stop playback. Forcing a turn with a known bad axis can still give large drift. Check marked joints first.
- The lane offer needs all saved clicks to match new parts with one common transform and a unique nearest neighbour. Partial patterns, equal neighbours and cables without saved clicks need manual routing. The report stores the most recent update. It records the update. Check safety again after subsequent edits.
- The packaged extension built. The local desktop Blender 4.3.2 refused the extension's 5.2 minimum, and this machine lacks xvfb-run. The packaged test in `tools/ui_test_update_look.py` now checks Motion before the choices and after Update as part of the existing click, cancel, apply and Undo flow. The packaged update-window test passed in GitHub job r32. The new axis-picker shortcut and the cleanup dialog were not separately mouse-tested here. The final push requests the full GitHub run. This report precedes the verdict.
- The brief specified GPT-6.3 Astra · High. This session identifies itself as Codex based on GPT-6. The exact variant and effort are unavailable here. High is appropriate for the geometry and recovery risks.

### GitHub precheck correction

[Run 53216365838](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53216365838) stopped before the test jobs. The local precheck had passed in checks-only mode. The push check also requires measured times on new test files. Ran `tools/ci_status.py --time` on all three files. All 14 passed again. Planner times are 42 s for lanes, 21 s for loops and 28 s for motion. The branch-specific timing check now reports no errors. The correction requests a fresh full run.

### Full run corrections

[Run 53216845622](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53216845622) passed precheck and the packaged Update window with its new motion assertions (real app r32). It caught two outdated test references and a paint-only update waiting for a second window because of the default still camera. The same interruption affected the packaged import settings test (r40).

- Regenerated `tests/data/functions_dump.json` and `tests/data/pccheck_dump_0585d1.json` with the respective split tests' `--write` commands. Only the new PC check and its registration were added.
- An unchanged camera alone no longer opens a second window. The report retains the camera. The failed settings cases reproduced locally and now pass. Ten update-related import settings tests and 34 function list, PC check, model update and motion tests passed with these corrections.
- Windows install i hit its 15-minute timeout. Its missing self-test report and incomplete uninstall were also reported. No installer changes on this task. All six Linux follow-up jobs passed. The new push requests the full checks again after the failures above.
