# 1044c – The cable run says it right

Branch `task/1044c-cable-run-says-it-right` started at `2cc14acf6` on main with 1038c. Only generic test machines and ground were used. [Work in order, newest first](PROGRESS.md).

## What changed and how to repeat it

1. On the track of the example box select the last wheel and press **This part digs**. It used to take the wheel's rotation. Now the message names the wheel and asks for the arm. The arm already chosen stays in place.
2. **Check bends** reads the line without building the film. On two 60 m legs with a lifted turn, a 1.2 m guide in a 1 m slot puts 100 mm into each wall. Both straights are flagged for width. They have no bend radius to fix. With a fitting guide, the missing 3 m from 57 to 60 m still show red. The tool and the machine reach different metres at lift and lowering. On a return 0.3 m beside a 100 m outward leg the warning belongs to the return. Without cables there is no crossing with earlier cables. A real loop and a tight bend have separate tests.
3. **Depth line** labels the top of a cable below old ground. Words the user entered are kept. See the measurement below.
4. **Several cables…** takes five wheels in order, then Enter, the top and foot of one guide, then one list such as `100 Power; 120 Power; 60 Data; 120 Power; 100 Power`. The button, five wheels, two guide points, field and confirmation add up to ten mouse clicks, plus Enter and paste. This is a count of the steps. The operator tests check the five actual diameters, kinds, wheels and drawn paths. A short list, a negative size and a repeated wheel leave no partial set.
5. The ground used to lose the strip when the slot closed. Its footprint now stays in the material. The wet centre is darker. Loose banks catch the scene light.
6. Repeating the same drive check with freshly read ground used to call the planner twice. The test stops if the second call runs it. Changing the terrain invalidates the plan. Editing one deck vertex within the original bounds changes the ground key. Moving the depth mark uses the existing cut. Changing the opening length still rebuilds it.
7. Enter 18 km/h and switch to Excavator. The field keeps 18. The reported speed explains the limit and the track stays at or below 1.5 m/s. Speed dots take priority on a normal drive. Cable run uses section speeds.

## One section, frame 1

In `test_ground_cut.step` the test puts a flat cable top under a 120 mm ridge. At the middle of the opening (x = 0, near edge y = 0.01 m), a ray hits the uncut mesh. The terrain calculation uses the same point. The cable height comes from its mesh and the ends of the line come from the evaluated mark. All heights below are in metres.

| Reading | Before | After |
| --- | ---: | ---: |
| Ground visible before opening | 0.117601 | 0.117601 |
| Ground calculated | 0.117600 | 0.117600 |
| Cable top | −0.680000 | −0.680000 |
| Mark, upper end | 0.060000 | 0.117600 |
| Mark, lower end | −0.680000 | −0.680000 |
| Cover on the line | 0.740000 | 0.797600 |

The old half-metre samples straddled the ridge. The local cut now samples at 125 mm with a budget for long lines. The largest disagreement here fell from 57.6 mm to less than 0.01 mm. The picture rounds the cover to 0.80 m. The 10 mm check is for this measured section. Very long lines can use coarser samples.

## Standard Sky light

The same wet sand, open and refilling, after 17 m of digging. Cycles on CPU renders the evaluated ground tiles with the app materials. Both views keep their camera and light.

| View | Before | After |
| --- | --- | --- |
| Above | ![Before from above](above-before.jpg) | ![After from above](above-after.jpg) |
| Slant | ![Before at a slant](slant-before.jpg) | ![After at a slant](slant-after.jpg) |

## Checks and limits

- Each row started with a failing test. The regression tests use the same wheel, machine and cable operators, the run geometry behind the buttons and the evaluated Blender meshes. A second panel test caught a green tick alongside an uncut stretch. The tick now stays with an uninterrupted, fitting run.
- On the generic run of about 300 m, the **Check bends** test took 0.41 s after clearing the previous result. The test stops if the check builds a film and requires less than 30 s. Import and example setup are outside this time. The drive test checks reuse by detecting a second planner call. I did not time a five-minute production job.
- Local passes on Linux with Blender 5.2.3 as a Python module included 187 run geometry and break tests, 17 cable run app tests, 26 drive app tests including the deck edit, 36 ground cable tests plus the dialog test, 134 soil and slot tests, seven depth tests, four label tests and 17 style tests. I stopped the duplicate combined run once its depth and label tests had passed. The separate style run finished. The new PC check `motion.cable_list` passed on CPU in 10.5 s.
- Three undo checks passed after giving **Check bends** an undo step. A first read of saved terrain can restore its tile nodes. The local real-app metadata and PC-check coverage checks returned no problems. The tooltip report found no missing text. Its 14 weak entries were outside the changed controls.
- The guide built. The guide source, search comparisons and unit tooltip checks passed. Managed Chromium blocked local file navigation. The same browser test passed using Playwright to load the generated guide HTML into Chromium in memory. That checks the contents and keyboard actions, leaving direct file opening unverified here.
- The standalone Blender archive returned HTTP 403. The packaged app scripts now check the end wheel and five consecutive wheel clicks. The latter cancels after the five picks. The separate operator and PC tests lay the list through the guide. A complete physical click count and the packaged app result are still to be confirmed.
- The final push requests one [full run](https://github.com/Fresing-nl/CAD-render-animation/actions?query=branch%3Atask%2F1044c-cable-run-says-it-right), including the packaged tests. This environment permits Git over HTTPS for the selected repository and blocks GitHub API calls. The run status is unverified here. No queue or merge.

The brief requested GPT-6.3 Astra · High. The session identifies itself as Codex based on GPT-6 and does not expose a more precise model or effort setting. High effort suited the geometry, Blender and timing checks. No subagents.
