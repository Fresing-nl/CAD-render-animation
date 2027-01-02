# 1046e · Check this front

## Result for the lead

The [final full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53336755797) on [c9a9fa9d9](https://github.com/Fresing-nl/CAD-render-animation/commit/c9a9fa9d917e60cae61405385bd24a1b13e8dd32) finished red after 33.5 minutes. Of 193 jobs, 180 passed, 8 skipped and 5 failed, including the overall verdict. The four failing test jobs reported five tests. All five also failed on the untouched starting commit. Suite 53 with the corrected import test passed, as did the previously unnamed failure in rest 2. The brief leaves the shared place failures with 1041f. No task was queued or merged into main.

| Suite | Failure reproduced on 3c7e87b13 |
| --- | --- |
| 52 | Handoff had no brown brick house to select. |
| 56 | Two Take Back tests retained a changed wall finish. |
| 80 | Remaking a bridge after moving and removing parts refused the two changes. |
| 81 | A second Make looked up missing room r9. |

[Street comparison](README.md) · [Progress](PROGRESS.md). Human timing on the desktop remains open.

## Design

The worker owns all files. Use the existing street and oriented wall names, a temporary card per house and one batch of hand edits in the place layer. Draw the card over the maker view. Keep the optional picture out of project data and the link. The linked app can fill the card from information it has separately, only during a permitted run. Changes are read from the layer for Review.

An independent reader gets just the drawing, controls and reference links. It enters the ten houses and judges the picture twice, without editing project files. Score levels, upper windows, street windows, door position, wall finish, wall colour, roof form, roof colour, dormer count and shop separately.

## What the lead can try

[Harbour Lane before and after](README.md) · [pictures in work order, newest first](PROGRESS.md) · [references](REF.md)

Make a place with houses, then choose **Outdoor > Real place… > Check this street**. Try changing the first mapped level count, say no, then change it again. Go to the next house. Apply the street, open **Review > Changes**, undo once, redo and make the place again.

* The front is an elevation drawn in the maker view. The arrows move along a mapped street. Each letter cycles a field. Shift reverses it. Nothing is written until Apply. The map tag uses the building source flags. Approval is for the proposed value and changing it asks again.
* The app writes a single run of hand rows in 1021's place layer. Real window and door rows use the existing workshop openings. Shop windows have low sills. Hand-only wall fields turn a gable and add dormers. The live update redraws the affected rooms. Make fits the surrounding ground again. Review reads the street rows directly from the project, even without an external review folder. To revise one, use the card again.
* The optional local JPEG or PNG uses a disposable preview buffer. Its pixels and path stay outside the edit layer and tool arguments. The link can suggest values from evidence given to the linked app separately. It needs **Text and pictures**, a live link, and a fresh code copied only after Yes. Each supplied field is marked sure or unsure. Each suggested card needs review before Apply. Stopping the link clears suggestions and retains manual corrections.
* A guide section, image, search question, function entry, tour stop, PC check, change note and matching company-use notices accompany the feature. Regenerated the function, tour and PC check dumps. The compatibility recorder found 2,935 settings and 1,440 keys. Its file did not change.

## Independent reading

The ten invented houses sit on a 150 m square of sample map data. Only the first house has a mapped level count. The baseline uses the outlines detail setting. The other details come from the place maker. The reader had the [drawing](street.jpg), controls and examples, without the answer key. This was a separate AI reader using a line of text per house through the same hand setters. It entered the answers without inspecting the implementation. No linked AI suggestions were used.

Each row below counts exact matches out of ten. The clock runs from the first prompt and then between completed entries. It includes a confirmation on the first house. It excludes making and rebuilding the place. The right column is read from the cards after rebuilding with the saved edits. It measures fields, not pixel resemblance.

| House | Entry in seconds | Map | After entry |
| --- | ---: | ---: | ---: |
| 1 | 11.73 | 3 | 10 |
| 2 | 2.61 | 7 | 10 |
| 3 | 2.41 | 5 | 10 |
| 4 | 2.38 | 2 | 10 |
| 5 | 2.28 | 3 | 10 |
| 6 | 2.67 | 5 | 10 |
| 7 | 2.95 | 4 | 10 |
| 8 | 2.26 | 4 | 10 |
| 9 | 3.22 | 4 | 10 |
| 10 | 3.33 | 1 | 10 |
| **Total** | **35.84** | **38** | **100** |

The ten-house run adds 10,239 bytes of compact layer JSON. Rebuilding produced 101 actual openings. Run `~/venv/bin/python tasks/1046/e/trial.py` from the repository root to score [the answers](answers.json). For another reading use `read_cards.py` with a fresh output filename. Keep the key in `trial.py` away from the reader.

**First visual check** · Against the harbour photograph and elevations, the reader missed the pointed gable facing the street. Added Peak, the ridge turn and attic glazing. Expanded the roof colours.

**Second visual check** · The reader recognised the gable, attic window and dormers. Brick looked like horizontal siding. Added staggered vertical joints to the preview and batched the drawing.

## Scope of the evidence

The trial does not establish a film maker's speed with the mouse and keys. Repeat on Windows with a human reader to judge 30 seconds per house and ten minutes per street. Only single-room editable buildings with mapped street fronts are offered. The upper window count repeats. Dormers need a pitched roof with room on the slope. The drawing simplifies heights and materials. No real address, private model or client picture was used.

The test machine was a Linux Cloud instance with an Intel Xeon Platinum 8573C, a four-CPU quota and about 18 GB of memory. Blender tests used bpy 5.2.3 LTS on Python 3.13. The installed desktop Blender was 4.3.2. The screenshots use that desktop's draw handler and the ten-house fixture. They show the controls and local reference drawn on screen. Loading the reference added no Blender Image. No full Windows desktop or external AI provider session was available.

The brief specifies GPT-6.3 Astra · High. The session identifies itself as Codex on GPT-6 and does not expose a picker variant or effort. High is appropriate here given the geometry, saved edits and permission checks.

## Verification

* The [3D proof](built.jpg) uses 70 workshop parts and 4,504 faces from the rebuilt street. [mesh.py](mesh.py) draws those faces in a fresh Blender scene with plain colours, opaque glazing and a ground plane. The 2,000 × 420 JPEG is 96,494 bytes. The separate [plain view](clay.jpg) makes the roof shapes easier to count.
* [buttons.py](buttons.py) replays the ten answers through the operator's button actions using the shorter direction around each choice list. With Next and confirmations the counts are 13, 6, 7, 13, 13, 8, 11, 9, 9 and 15. All ten cards matched before submission. The 104 presses produced 46 hand rows. This count excludes launching and final Apply.
* The core street, world edits and finish group passed 68 tests. Six focused tests then passed for door placement and the peak, map confirmation, undo and remake, AI permissions and both copies of the company-use text. The linked-app suites passed 132 tests with local sockets enabled. The suggestion test called the link handler directly, including bad inputs, repeated answers, permission withdrawal and retaining hand corrections.
* In the separate Blender integration test, ten three-level houses made 110 openings in a single run. One undo removed the whole batch. Redo, save, reopen and remake preserved the changes and the Review rows. Background Blender needs explicit undo boundaries for the test. The on-screen operator uses Blender's undo flag.
* The new Full PC check line passed in 67.2 s under concurrent load, including the example import and place build. The tour check found the first frontage. The guide built at 38.8 MB, above its 15 MB email warning. All five targeted guide checks passed, including question ranking and links. The new guide image is 114,520 bytes.
* The first function scan caught an overlong short title and a duplicate order. Fixed both. The new scan found no problems, and the function list and split-file checks passed. The tooltip report counted 937 controls, zero missing tooltips and 14 weak ones elsewhere.

## Branch and full run

Started from `origin/lead/join-b` at `3c7e87b13` because main lacked 1041f. Caught up with main through `3c63a3075` on this branch. No push to main, queue or merge into main. [Full run 53327718790](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53327718790) started on [71d4e1289](https://github.com/Fresing-nl/CAD-render-animation/commit/71d4e128946151810855fa9d01d7b583b648fcdb).

That first precheck stopped on a missing runtime for the new core test. Ran `~/venv/bin/python tools/ci_status.py --time tests/test_street_fronts.py tests/test_street_fronts_app.py`. All four tests passed again. The planner estimates were 6 and 68 seconds. The local timing precheck then had no errors. The second code push for CI was [74f6b2e84](https://github.com/Fresing-nl/CAD-render-animation/commit/74f6b2e84464d385f6da1fba81f421fdd2de6843) with the measured times.

**Reproduced on the unchanged starting point** · The street, Review and world AI group passed 17 tests and failed two. Both failures also occur on a clean archive of `3c7e87b13` at the very same assertions in `tests/test_world_ai.py`. The two cases are `test_stand_in_and_offline_cards` at line 108 and `test_undo_replacement_and_reopen` at line 167. Take Back leaves a red brick wall where white render was expected. This is the shared finish issue assigned to [1041f round 3](../../1041-his-yes-of-1-january.md) in the brief. I left the shared finish order alone.

[Run 53328215912](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53328215912) passed precheck. It found a regression in the 5,000-row file test. Adding two fields that can only be set by hand changed the fixed random sample to 83 usable rows. This reproduced locally. The revised test keeps all 5,000 rows, the original threshold of over 100 usable rows and the same checks after laying them. Its deliberately bad rows can still include hand-only fields. Its potentially valid rows sample only fields an outside file can set. A separate file test verifies rejection of both new fields with the right reason. All three street core tests passed with the timing tool, which revised the estimate to 2 s.

**Other existing failures** · The handoff test `test_page_actions_and_careless_answers` also failed with the same IndexError on [the lead's join-b run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53311730463). I ran the bridge test `test_bridge_is_not_a_machine_and_remake_cleans_up` separately on the unchanged starting point. The same two changed parts block a second Make at line 68 of `test_joined_place.py`.

The handoff failure was also reproduced locally at line 82 on `3c7e87b13`. On that same archive, `test_make_place.py::test_a_place_is_the_outdoor_tabs_own_pieces` failed on room r9. All five named failures outside the import test were thus independently reproduced on the unchanged branch base. The previous run also had a late job, Linux test suite rest 2, exit with no named test after 15.3 minutes. Its annotations gave only exit code 1. The log download was unavailable. The 67 edit and finish tests passed locally after the import fix.
