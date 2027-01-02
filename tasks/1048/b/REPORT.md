# 1048b – The hook by its rope

[15 s film](lift.mp4) · [Progress and pictures](PROGRESS.md) · [Photographs, drawings, films and dimensions](REF.md)

## What to try

On a truck with a stiff telescopic crane, or a loader with **Rope winch**, open **4 Motion → Truck crane → Lift something…**. Click the load and its landing. Each pair adds one film step. The last winch lift includes folding. A second pickup keeps the legs out in between. Stop restores the load and the winding. The original plain hook still works by cylinders and keeps its separate folding step.

For a crane in a STEP model use **Carry a part…** in Lifting. It uses 1044b’s existing lift path with its individual joint moves and pickup and release poses. The public crawler now takes the weight on its slide, winds the hook clear, then slews. The straight CAD rope is hidden where a unique named line can be recognised on the block axis. Removing the reeving brings it back. Existing specified reeving takes precedence.

## What changed

- Ported the approved 0897b lift, controls, guide, test tour and PC check from `claude/bold-johnson-5qlsxu` at `726d9fa4a`. Adapted the moving geometry, supports and reach to the joined truck range. No new window. The PC check sits among its neighbours. The field record and function, tour and PC check lists were updated.
- The truck planner lifts clear on the rope, turns, changes reach and pays out at the landing. It compensates for changes of head height during the stroke. The drum angle, traverse, live end and visible turns use the same five-layer path. Payout includes the falls, extension, changing wrap at the head and span from drum to guide. Three turns stay on the drum. A shortage is reported at the click, before Build.
- Two comparisons by the independent visual reviewer `judge`. The first led to a new return wheel and tangent points, raising the drum off the boom, a latch and wider framing. The second caught daylight at the latch hinge and an absent axle between the lower wheels. Both were fixed. Only the app’s public material and invented cargo appear here.

## Checks on this machine

Linux cloud worker, Intel Xeon Platinum 8573C, four CPU cores, Python 3.13, Blender 5.2.3 as a Python module. Timings are wall times with other tests or the CPU render running.

| Check | Result |
| --- | --- |
| Truck range, rope geometry, layer changes and reserve | 39 passed in 58.37 s |
| Plain arm paths and independent collision cases | 31 passed in 48.12 s and 45 passed in 87.11 s |
| Truck animation in Blender | 9 plain-hook tests passed. Both winch tests passed in 68.30 s, including two moves of the same pump |
| 1044b model and existing lifting controls | 8 passed in 54.80 s |
| Client view, Undo rules, search and the three registration lists | 40 passed in 533.82 s |
| Local CI precheck and guide | Precheck passed in 238.4 s. The guide built at 38.6 MB |
| Truck tour and clash checks | 4 passed in 186.31 s. The tour project was 6,282,578 bytes |
| Additional bed pickups | 26 of 26, with loaders at both ends, demountable and stiff cranes |

The four-part example rose 2.032 m while the measured winding grew from 57.639 to 65.767 m. The head stayed still. The film cuts between the block, drum, full truck and landing, with time compressed. It uses the actual keyed truck lift before the return to road position was combined into the final step. The combined step was then tested through Build and Stop.

Cycles saved the last frame at 17 min 43.547 s. The H.264 file is 996,993 bytes, 768 × 432 pixels, 150 frames at 10 fps and 15.000 s long. All frames decoded without errors.

## Follow-up to the first full run

[GitHub run 53329409339](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53329409339) found collisions in the random crane checks. The stand-alone drawing folded the arm for **Ready to lift** but left the attachment hanging. It now stows the hook and tool with the arm. The truck option no longer appears on folding vans. On a rear timber crane the tank strap and holder now leave 10 mm to the underrun guard. On a stiff crane behind the cab the default work angle is 75° to clear the front rail. A turn entered by the user still wins. The stiff crane starts and ends over the bed, so checking the space for it now includes the ready pose.

The render server also needs to keep the last pictures when a crane step extends the film during Build. Added the truck crane to its list and tested that it sends the full sequence. The first run finished in 61.5 min with seven failing test jobs across these cases.

On the same worker, 88 tests passed in 390.05 s with four workers, including the two random collision suites, cranes against complete trucks and vans, hoist geometry and both animated winch tests. Five more bed and frame checks passed in 12.18 s. All 20 render-server frame checks passed in 35.41 s. The [Linux desktop job r26](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53329409339/job/165158405747) passed, including the truck crane click and Undo test. Its six desktop tests together took 12 min 35 s. The log download returned HTTP 403, so there is no individual time for the truck crane test.

## Limits and handoff

- These are motion estimates. Use a checked load chart for real lifting. The moving crane uses the main arms with a hook in place of an optional jib or grab. Rail and secondary supports stay at their mounting positions. The stiff boom is limited to 42° in these lifts. The inner line has about 14 mm of centreline clearance to the shortest model’s boom at that angle. Steeper positions can cut into the box. A close landing can therefore be refused.
- A model with only a hoist slide provides no measured winch or rope route. The single-line example uses a compact winch under the head, sized from the gap to the hook. Check inferred hardware, travel and clearances on other models. The supplied public skid starts partly inside its neighbouring motor. Lifting reports that overlap.
- The desktop click and Ctrl+Z test could not run here. The matching Blender executable was absent and the official download returned HTTP 403. The 90 s in its test metadata is a scheduling allowance pending a measured run. The plain-hook test budget uses the 217 s upper bound of a combined local run. A broad tour run was stopped and the truck stops selected separately.
- Started `task/1048b-hook-by-rope` at `origin/lead/join-c` (`a77a7f9c6`) because main was at 0.2.758. No main or task-list push, version claim, queue or merge. [Full run for the branch](https://github.com/Fresing-nl/CAD-render-animation/actions?query=branch%3Atask%2F1048b-hook-by-rope). The corrective push requests another full run. See the branch link for the latest result.
- Builder identified by this session as GPT-6 Codex. The requested picker setting was GPT-6.3 Astra, High. This session exposes neither that exact picker label nor an effort readout. High was appropriate for the geometry and travel checks.

READY FOR THE LEAD: 1048b
