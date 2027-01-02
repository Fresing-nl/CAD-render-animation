# 1041f – The world goes in

## Round 3 · 2 January · The world and the AI layer

I checked all four integration issues on `task/1041f-world-3`, from `origin/lead/join-b` at `3c7e87b13`. Nothing left out. [Pictures and steps](PROGRESS.md).

- **Removed houses.** Make failed on room `r9`. The workshop and terrain had dropped it, but the list for gardens, drives and fronts still had it. Removing the house now updates that list and the count together. [Before](canal-before.jpg) and [after making it again](canal-remade.jpg).
- **Wall finishes.** Both failures in `test_world_ai` were on Take back. The accepted red was still there after Make. Take back restored the early guess instead of the white front that had been visible. Make now records the original street design even when a card changes its finish. For brick shades outside the Workshop palette, the house keeps the local colour estimate. Brown brick is back in the village.
- **Order.** Map and fitting still supply the geometry. A specified finish takes priority over a generated one. The layer gives hand edits priority over cards. A hand-drawn door between blank bays still had six generated openings on the same wall in a separate check. An explicit layout now owns that wall, leaving its neighbours alone. Street changes use the detail choices and month of the last Make, including on Take back.
- **Bridge and far land.** The lead’s material fix stands. The bridge check stopped at the new confirmation for two hand edits. It now checks refusal first, then confirms and verifies the moved path and deleted water. The distant collection, full or held empty for Undo, stays out of the detail lookup and counts. Removing it alone records no edit.

### Four 240 m squares

Run `~/venv/bin/python tasks/1041/f/repeat.py` from the repository root. Each square went through Make, three separate accepted wall cards, then Make again. All twelve choices matched the layer, the catalogue and the Workshop walls. Building, part and detail identities and counts matched. No extra edit was reported.

| Place after the second Make | Buildings | Detail objects | Scene objects before and after |
| --- | ---: | ---: | ---: |
| [Canal](cards-canal.jpg) | 9 | 24 | 214 |
| [Bridge](cards-bridge.jpg) | 12 | 48 | 260 |
| [Park](cards-park.jpg) | 9 | 28 | 218 |
| [Chapel](cards-chapel.jpg) | 13 | 30 | 240 |

### Lead handoff

The world lot is unchanged. For 1041f after the lead’s other seven lots land, use the following list.

`--also 1020e,1020h,1020i,1035a,1035b,1035c,1035d,1035e,1035f,1035g,1035h,1035i,1035j,1035k,1035l,1035z`

- **Main.** Merged `0459f359c` and then `921bd858f` into this branch. Both merges were task notes only. The row driver kept 1041f under Done. The three regenerated lists matched. Main was still 0.2.758 at the last fetch, with no 0.2.759 train branch or tag. The lead’s `join-c` at `a77a7f9c6` is already an ancestor here. Allow for that overlap before landing. I did not queue or merge into main.
- **Other lots already in the base.** For cross-checking only, the lead’s seven lots and their own inputs are 1044c, 1040d, 1021d, 1041a (1037a, 1037b, 0862d, 0862f, 0898c, 1037m, 0858h), 1041b (1037d, 1037e, 0905f, 0904i, 0905h, 0904f2), 1041c (0887b2, 0908b, 0639d, 0927, 0894g, 0889d) and 1041e (1040c, 0955, 1006g, 1006h, 1006f, 1040a, 1040b, 1021b, 1021c).
- **Local checks.** Linux, Blender Python 5.2.3. Reproduced five failures on the supplied base. After the fixes 20 passed across the village remake, falls and joined places, seven passed in AI and handoff, and two far-land checks passed including Undo across scenes. The separate layer and hand-drawn front run had 107 passes, one overlapping. The guide built. The local precheck passed with the release list unavailable. The full-run timing check found no missing time on a file this branch brings.
- **CI.** One round 3 full run requested for the integration fixes. This environment supports repository Git operations but blocks the Actions API. I cannot verify the [run or its verdict](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/tests.yml?query=branch%3Atask%2F1041f-world-3). Windows and the full desktop suite remain with GitHub.
- **Model.** Codex GPT-6. The brief names GPT-6.3 Astra · High. I cannot verify the picker label or actual effort here. High suited the interaction between fitting, editing and Undo. No subagents.

## Earlier rounds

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

## Round 2 · 2 January

Merged main at `5313e272e`. The train recorded 1036g as landed. The task list was the only conflict. Used the train’s row merge and regenerated its lists.

- **Gardens.** I reproduced 108 gardens and 94 meshes on the 300 m village. Gardens 16, 17, 21, 31, 33, 40, 54, 57, 59, 75, 76, 87, 94 and 96 were open lawns without sheds. Each had a path before the drive pass. That pass cleared the path for any successful approach, even a car drive. The lawn is painted on the terrain, so there was nothing left for those 14 objects. The Windows run counted 95 drawn. I could not identify its individual missing IDs here.
- Make now associates a garden with the house that created it. The garden owns its editable path and reserves its width before the drive is fitted. The forecourt skips the second guessed walk. I measured 108 meshes for 108 gardens after the fix.
- **Mapped homes.** The same street planner now finishes both generated and mapped streets. New fitted homes use `varied=True` after siting. The nine canal houses took numbered designs. Their openings and supported wall finishes go onto the editable Workshop walls. The map keeps its footprint and roof. The Workshop representation does not copy every decorative part of a free-standing catalogue house. Unsuitable plots retain the previous fallback.
- **Settings and guide.** Registered Month without a separate subscript assignment. Added the Choosing the details anchor to the reading list and regenerated the function dump. Added Dutch crossing terms to the existing roads-country row. Updated the guide and What’s new.
- GitHub refused the separate r42 retry with HTTP 403. The original run 53218815561 reported 31 of 32 for the crane window. The full run requests that check again. No change to crane code or its test.
- **Checks on Linux.** 89 passed across joined places, forecourts, houses and street planning, including a new regression for path ownership and numbered homes. The village tour stop passed. Maker extras had 12 passes and one skip for standalone Blender 5.2.3. This machine has the 5.2.3 Python module and only 4.3.2 as a desktop app.
- The nine requested files plus module properties had 163 of 164 passing after reruns. This includes both search rankings, the pinned MiniSearch comparison and the guide anchors. Chromium could not create its profile in the sandbox. Outside it, the browser timed out even on a minimal page. The unchanged browser check remains for CI. The precheck passed with the release list. No queue or merge into main.
- Second full run requested for the integration failures. Codex GPT-6. The round specifies GPT-6.3 Astra · Medium. The picker and actual effort are unavailable here. Medium suited the integration work.
