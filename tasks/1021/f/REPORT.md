# 1021f · The tools the AI missed

[Five places and the two fixes](README.md) · [All pairs and both ballots](VOTES.md) · [Progress](PROGRESS.md) · [Layout sources and guesses](REF.md)

**101 of 101 requested changes held in the finished places.** The two blind readers preferred the edited picture in 39 and 38 of the 50 pairs. They agreed on nine losses, six of them in the British village. The planted-answer experiment in [1021c](../BENCH.md) measured recognition. Here the score measures delivery of an improvement list. It does not measure whether an AI can infer those 101 changes from a target photograph.

## What to try

Under **Real place… → Improve with AI… → Proposals → Change by hand…**, pick the change first and search by map name or position. One confirmation is one local Undo step. Review cards show the cost. Take back this run removes the accepted AI rows together and keeps hand choices.

| What changes | Address and choices | Cost |
|---|---|---:|
| House or yard | Use the building name with `world_change_building`. Setback is −5 to 5 m from the original position, positive back. Choose drive, path, lawn, terrace and shed separately. | 1 per field |
| Extra room or boundary | Extension or garage at the back. A hedge or fence on the left, right or back, as seen from the street. | 1 per field |
| Parked cars | 0–6 cars on the building's forecourt, subject to space | 1 per car, 1 to clear |
| Tree | Use the name seen in the view with `world_set_plants` for kind or height and `world_take_away` to remove it. | 1 per field |
| Ground | Use the area name with `world_set_ground`. | 1 |

The layer owns the field on its parent. Derived rooms, barriers and cars keep names made from that parent and their role. Plot geometry is checked against the map, reserved footprints, road edges and rail clearance before Review and again at Make. A drive through a tree on the harbour map was refused. I chose a narrower footpath before freezing that list.

![Two Review cards before acceptance. On top, a plot. Below, a single tree.](review.jpg)

The two rows above are separate proposals on a small invented test map. The original is on the left. The plot uses two cars, a path and drive, a setback, hedge, terrace, lawn, shed and extension. The second card changes tree/n7 to a seven metre conifer. Neither preview writes the objects. The tree test first refused an unseen name, then saw it from two positions, accepted, remade and removed just that tree. It is separate from the 101 file rows.

## Five places

Run from the root with the app's Python environment. Use a fresh folder and substitute each of the five place names in all three positions.

```sh
~/venv/bin/python tools/world_bench.py village /tmp/1021f-village tasks/1021/f/village.frworld
```

[Workload at the scored revision](https://github.com/Fresing-nl/CAD-render-animation/tree/50729b292/tasks/1021/f). Each process built one invented 160 m square with a 1 m terrain step. It took ten pictures, opened one file through Review, accepted the cards and took the same ten pictures again. No client data, downloaded map, external model link or real address. All measurements below are elapsed seconds on Linux x86-64, Intel Xeon Platinum 8573C, four CPU equivalents, 16 GiB limit, Blender 5.2.3 LTS as bpy. Some processes overlapped.

| Place | Right / asked | Cost | Check findings before → after | Birch edit / tie / original | Pine edit / tie / original | Make | First views | Accept | Last views |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| British village | 22/22 | 22 | 7 → 7 | 4 / 0 / 6 | 3 / 1 / 6 | 31.5 | 31.6 | 78.5 | 35.1 |
| Italian town | 16/16 | 16 | 1 → 1 | 7 / 0 / 3 | 7 / 0 / 3 | 19.1 | 4.1 | 30.6 | 4.7 |
| Danish harbour | 21/21 | 23 | 4 → 4 | 8 / 2 / 0 | 8 / 2 / 0 | 21.7 | 18.4 | 43.9 | 13.9 |
| Dutch canal | 21/21 | 26 | 3 → 3 | 10 / 0 / 0 | 10 / 0 / 0 | 21.7 | 3.7 | 27.3 | 5.2 |
| French farm | 21/21 | 22 | 1 → 1 | 10 / 0 / 0 | 10 / 0 / 0 | 27.5 | 7.8 | 50.6 | 9.5 |
| **Total** | **101/101** | **109** | **16 → 16** | **39 / 2 / 9** | **38 / 3 / 9** | | | | |

Checked the requested name, field and value against both the saved layer and the finished inventory, plus the displacement of each moved house. No rows were waiting or set aside. All fifty camera records matched and every frame changed. The lists contain 23 drives, 20 paths, 19 parking counts for 27 cars, 18 moves, six extra rooms, five boundaries, five terraces, two sheds, two lawns and one field material. The checker still found issues on all five maps. Equal counts alone do not prove absence of collisions.

Two independent AI readers saw the same pictures without filenames, labels, lists or change history. For each reader the pair order and edited side were shuffled separately across ten sheets of five pairs at 372 pixels square. Each judged which looked more convincing or called a tie. The cameras share streets and the readers share a model family. These are preferences on this set.

## What still gives it away

- The readers noticed hollow openings and cars apparently standing on grass. The follow-up kept the mapped glazing, used a framed door and centred the ground samples. The village and town rechecks held all 38 changes. The final surface check repeated all 16 town rows. [Follow-up views](README.md#after-the-votes) are outside the votes. A separate move test also caught a change of roof colour. The finish now uses the original centre.
- The plot is an estimate based on a rectangular building and its street. It cannot see land ownership, vehicle turning room, legal access, or a route round obstacles. There is one extra rear volume, one boundary and one straight path. A garage does not imply a drive to it. Editing the plot replaces the guessed garden.
- These solid views simplify the surface and plants. Thin paving can vanish at distance. A blank facade gives little evidence about actual windows. Unseen trees cannot be selected by the linked helper from a picture, and trees in a painted area use grid names. A saved map is needed for refitting.
- The street grid, plain large buildings and angular distant trees remain visible. Land under roads and building pads keeps the fitted surface. Cars in the street have a separate count.

## Checks and handoff

The task started at `3c7e87b13` on `origin/lead/join-b`. The branch took main at `3c63a3075`, keeping main's task list. No queue entry, version change or merge to main.

- 82 plot, edit, tool and finish tests passed. 80 guide, compatibility, function and tour checks passed. The guide built with its new section and the tooltip check found zero missing descriptions.
- 13 tests passed together for the app, Client view, Undo and the corrected change-limit message. A simulated interrupted write recovered both original cars and kept the collection. After the roof fix, 22 app, plot and finish checks passed again. These sets overlap.
- The new PC check moved building/w29 back one metre in 58.6 s. The repository precheck passed in full mode. The local app tests ran in Blender's Python module. There was no interactive 5.2.3 desktop session here. The matching download returned HTTP 403.
- The wider world run initially had 75 passes and four failures. The change-limit wording was mine and passed after correction. The two wall tests in test_world_ai and the missing brown-brick example in test_world_handoff are the existing [1041f round 3 cases](../../1041-his-yes-of-1-january.md#1041f-round-3--the-world-and-the-ai-layer-in-one-place). The brief reserves those fixes for 1041f.

The brief names GPT-6.3 Astra · High. This session identifies itself as Codex in the GPT-6 family. The exact picker label and effort are unavailable here. High was appropriate for the fitting, replay and visual checks.

## Final verification

[Replay on the final code](README.md#same-changes-on-the-final-code) used the same five inputs without revision. The same 101 rows held with no waiting or set-aside changes. All 50 views had the original cameras and changed pixels. The remaining checker messages concerned right-angled grids, empty street edges and few street items. In the scored harbour pair, one reported empty stretch increased from 55.8 to 99.0 m even though the total finding count stayed the same.

Five more invented layouts checked a garage, both shed finishes, a forward move, fences on three sides, right and rear hedges and zero, one and six cars. All 24 requested fields held and the Workshop read the saved rooms back.

[Run 53327992524](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53327992524) stopped before the test jobs. The full-push check needed timings for the two new files. I ran both through the repository timing tool, recorded 6 and 66 s, and ran the same push-specific check successfully. The replacement [full run on 23ea47831](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53328491953) uses the same application code.

## Full run for the lead

**[Final full run 53337890114](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53337890114) on `7c8987678` finished red.** GitHub reported 176 jobs passed, eight failed including the verdict, eight skipped. It took 47.9 minutes.

The earlier run on `23ea47831` found missing snapshots and a mismatch between the PC check and its readers. I used the three test scripts' `--write` commands to refresh functions_dump.json, tour_dump_0585d3.json and pccheck_dump_0585d1.json. The PC check now uses the same integer order as its neighbours. The car preview reuses the panel colour for its fallback. All 13 tests in the four affected files and the plot app file passed locally. These corrections leave the scored map inputs and the fitting code unchanged.

- [Plot app tests](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53337890114/job/165184008064) and [plot layer tests](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53337890114/job/165184008153) passed without handing work over. The four previously failing jobs 1, 15, 41 and 47 passed. The Windows PC check p10 passed. Linux real-app groups r10 and r34 passed but passed some work on to other runners, so their group status alone cannot confirm every individual line.
- **1041f round 3** owns the named failures in suites 52, 56, 80 and 81 under the week brief. These concern the missing brown-brick example, the accepted wall finish after Make, the bridge remake asking about two changed parts, and the missing room r9. I left those fixes to 1041f.
- **Unresolved** — [test suite rest 1](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53337890114/job/165193512098), [rest 2](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53337890114/job/165193512137) and [real app rest3](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53337890114/job/165193512155) returned exit 1 without a named failing test. The status tool could not download their logs. GitHub denied the real-app artifact download with HTTP 403. Their cause remains unverified. Please check these jobs alongside the 1041f integration.

The branch is `task/1021f-tools-it-missed`. The last code push requested the full run. Only the report and progress changed afterwards.
