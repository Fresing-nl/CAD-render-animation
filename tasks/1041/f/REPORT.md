# 1041f – The world goes in

All sixteen inputs are included in `task/1041f-world`. I started from 1035z at `9f42aee40` with its fifteen merges. Nothing was dropped for time.

`--also 1020e,1020h,1020i,1035a,1035b,1035c,1035d,1035e,1035f,1035g,1035h,1035i,1035j,1035k,1035l,1035z`

## What to check

- **Removing far land from a copied terrain deleted the original’s objects.** The new test reproduced that loss. Removal now unlinks the collection from its own terrain first, marks the parent changed for Blender and frees only unused objects. The test passes through Remove, Undo and Redo.
- **The intermittent CI failure remains unconfirmed.** The original `test_the_edge_follows_undo_and_a_second_scene_has_its_own` passed before and after the change. I also ran 80 trials varying earlier Undo steps and view-layer updates. I could not reproduce the intermittent single-scene failure or establish that the linked case explains all three CI runs. The original assertions remain.
- In **Real place**, Rivers and falls, Footpaths and cycleways, and Moor brook each start off. All other detail choices start on. A mapped peat stream keeps the ordinary brook colour until selected. Further visual work belongs to 1043.
- At the **[tunnel](bore.jpg)** the shoulder continues the road’s crossfall. The edge lines stay above the ground and end at a change of width.
- Along the **[canal](canal.jpg)** nine homes have [windows and street-facing doors](houses.jpg). Replacing simple shells initially broke wall edits. The mapped layout now cuts openings into the original Workshop walls. User openings take precedence. I limited this fallback to single residential outlines of 25–350 m², up to 15 m high, without courtyards or surveyed roofs.
- For the **[full square](whole.jpg)** I connected five isolated examples on the invented map. [The closer view](district.jpg) shows some of its 136 buildings and 5.2 km of streets. User maps keep their own footprints.
- When detailed houses replaced shells, Make could skip the chance to press **Stop** at 70%. The test failed twice. Stop now gets a turn before the uninterrupted scene switch.

## Saved place

The last Make records the ground details to use when Blender rebuilds empty tiles and structures. This restored the original cut beneath a tunnel that had dropped from 5 m to 4.64 m. Regression checks cover the bridge deck, tunnel and quay.

I saved the original mixed square with main at `7731cb609` and opened that file on [main](old-main.jpg) and [this branch](old-joined.jpg) without pressing Make. All 650 meshes matched by name, face and vertex counts, vertex coordinates, material names and render visibility. Both gaps to the far land measured 0 m. The two JPEGs differed by under 0.07 of 255 per colour channel on average, with a maximum difference of 8.

## Cost

Make first took 51.29 s against 29.40 s (1.74×). Two bushes grew their branches six times. Building each variant’s detail levels together now grows them twice. All 32 seeded comparisons of the faster distance calculation gave identical coordinates and branch parents. Unused shell materials are skipped. The second pair measured 46.86 s against 33.96 s (1.38×).

The final pair below includes the editable houses and main’s Windows split. Repeat with the [1035z procedure](../../1035/z/COST.md) using `cost` and 1000. Both use the same original map, far land and 640 × 360 three-sample Cycles camera in fresh processes. All sixteen detail choices are enabled on the joined branch.

| Measure | Main | Joined | Ratio |
| --- | ---: | ---: | ---: |
| Make, seconds | 30.38 | 42.08 | 1.385× |
| Peak memory through Make, MiB | 2,242.85 | 2,670.36 | 1.191× |
| Saved file, MB | 9.31 | 12.94 | 1.390× |
| Picture, seconds | 7.46 | 6.64 | 0.890× |

## Integration

- `TASKS.md` clashed on the first sync. Kept main’s newer reviews and assignments. All seventeen rows move under Done on this branch with one release note each.
- `tasks/1040-his-priorities-of-1-january.md` had two reports inserted together. Kept main’s 1040e report and the complete 1035z report.
- `merge_train.py --settle` regenerated the tour, PC check and function records. They match main. The compatibility scan also recorded the bridge marker’s second source file.
- Main at `1a0f69da1` includes 1038c and 1040e. Windows install i and j are split. 1036g had yet to land, so its five house parts stay out as instructed. No queue, release or merge to main.

## Local checks and handoff

- Linux, Blender Python 5.2.3. Passing groups included 734 checks of world parts, 30 tunnel checks, 85 far-land and seam checks, 18 saved-setting checks, 164 selected plant and integration checks and 96 Workshop checks. Groups overlap.
- The combined Make and joined-place run had 42 passes and three failures. Two expectations assumed that the park had no suitable building outlines and that only the chapel had a door. Corrected both and fixed late cancellation. All 14 joined-place tests, 12 follow-up checks and eight editing and replacement tests passed. I repeated late cancellation and the three Undo cases with the final houses. All four passed.
- All 189 CI helper tests passed. All 22 incoming test files have recorded times. The user guide built. The tooltip scan found 935 controls, none missing and 14 weak descriptions. The precheck passed locally. GitHub’s release list could not be read here.
- I cannot see GitHub Actions runs here, so I cannot give a run number or remote verdict. [Runs for task/1041f-world](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/tests.yml?query=branch%3Atask%2F1041f-world). The full desktop and Windows suites remain for CI.
- Codex (GPT-6). The brief specifies GPT-6.3 Astra · High. I cannot verify the picker label or effort setting here. High suited the Undo, compatibility and timing work.
