# 1037i2 – Wear that one believes

**2 January 2027 · awaiting the owner’s answer** · `task/1037i2-wear-that-shows`

[Open the pictures](../../1037_page/i2/README.md) · [48 reference photographs](../../1037/i2/REF.md) · [Independent comparisons](../../1037/i2/REVIEWS.md) · [Progress](../../1037/i2/PROGRESS.md) · [Code notes](../../layout/1037i2.md)

## What changed

The owner wanted to judge more parts and different kinds of wear. The page shows eight working parts, an imported STEP boom and pin, and a second view of the frame at a fixed water height. Each has a real-photo link and renders at 1 m and 30 cm. The twelve finishes also have a pair each, shown one at a time at full strength. All 44 renders are of generic examples. The photographs stay at their sources.

The existing area selection, measured water reach, four quick settings and signed controls remain. **New to old** brings in contact wear and chips before thin rust, lifted paint and pitting. Age adds salt and growth automatically only on a measured sea area. **More** gives twelve overrides. Moving the age again clears the overrides. The guide and both change fragments travel with this branch.

Part coordinates and an object seed break up the pattern without UVs. Motion, part role, edges, face direction and height bias the wear. Steel can take orange oxide. Stainless, aluminium, rubber and chrome stay clear of that layer. A regression test caught typed positions clearing the finish. It now moves the height twice and checks the chosen finish survives.

## What the pictures prove and what remains

- Two independent AI readers each picked the real picture in **10 of 10 pairs in both rounds**. The first fixes restored reflections on the cylinder, sharpened the transitions and changed the working edges. The second broke up scratches, varied corrosion near fixings and wore through the hook saddle. Both rounds used the same real photos with the sides shuffled. The final refinements have no third blind score. The owner still needs to judge the result. The bolt trails can still look regular and the oil on the rod is subtle. Checking the track at 30 cm caught bright bumps on polished steel. The final mud layer is shallower and rubbing wipes out its relief.
- Contact is estimated from joints, shape and names. There is no collision history. Runs use up to eight nearby points on named heads or seams. Unnamed geometry can miss these cues. Relief changes surface normals. It leaves the CAD silhouette and dimensions intact. The original sea scan still samples whole frames and keeps up to nine planes per part.
- The eight examples use individual combinations from More. The extra pair uses the repository’s `tests/data/test_crane_a.step`, draft import, BOOM and BOOM.LUFF.PIN isolated, RAL 5015 satin and raw steel, no UV layers on either mesh. One Chosen parts area at 77% age, without overrides.
- In the HTML page, Chromium decoded every image and followed the section navigation at widths of 390 and 1260 pixels. Local file navigation was restricted, so the layout check embedded the local images in memory. The Markdown page has the same pairs and its local links were checked separately.

## Base and clashes

Started from `origin/task/1037i-wear-areas` at `3c3c0377c`. Integrated the specified base `ebaaac36c` with 1038c into the work branch at `9f03aff33`.

- `TASKS.md` kept the newer owner answer for 1037i and the separate round two row.
- `fresing_render/pccheck/heavy.py` kept the new goods train check from main and the water reach check from 1037i.
- `tests/data/functions_dump.json` recorded the previously missing looks.wear_areas function.
- `tests/data/pccheck_dump_0585d1.json` recorded both wear checks and the corresponding check name.
- `tests/data/tour_dump_0585d3.json` recorded the existing wear_areas stop in the current tour.
- The settle check also found extra animation keys in crane and workshop crane in the Steps 0585g dump. Neither wear task changed those animations. Kept main’s baseline. The difference remains unverified on GitHub.

## Timing

I timed a warmed Linux CPU render of the welded frame with the same camera, lights, materials, samples and denoising throughout. The only change between pictures was the area. The sequence was off, on, on, off, off, on, on, off. I measured the render including the JPEG write and excluded setting up the area.

The first small check improved from 1.46× to 1.02× at 384 × 288. The larger check exposed a **1.364×** cost. Sharing a single bump profile still cost 1.366×. Calculating the local slope of each raised or recessed patch brought that to 1.294×. The final shader also skips extra bevel rays for diffuse bounces and reduces the number of noise evaluations.

**Final comparison at 640 × 480, six Cycles samples and three bounces**

| Frame | Four renders in seconds | Median |
| --- | --- | --- |
| Clean | 5.739, 5.525, 4.881, 4.728 | 5.203 s |
| Worn | 6.451, 5.892, 6.976, 6.439 | 6.445 s |

**1.239×** from the unrounded medians against the 1.25× limit. The margin is small and times vary. This is one CPU scene. Its finish has no mud. The last mud-only correction affects the track, bucket and examples with earth enabled. GPU speed and a worst case across all settings remain unmeasured.

Reproduce with `~/venv/bin/python tools/wear_finish_pictures.py FOLDER --bench --px 640 --samples 6 --only frame`. For the example pictures use `--px 720 --samples 6` in place of the benchmark flags and `--single --px 520 --samples 4` for the individual finishes.

## Local checks and handover

- Blender 5.2.3 Python module on Linux. All ten wear area tests passed, including STEP update, separate copies, undo, reopening, the two panel views, tilted water reach, age order, typed height and Cycles pixels. On a face with no UVs, an isolated film changes paint and raw steel only. Pitting changes the surface normals inside the chosen area while leaving the other half identical. `tools/ci_status.py --time tests/test_wear_areas.py` recorded the time.
- All 34 existing tests in `tests/test_condition.py` and `tests/test_wear_0921a.py` passed again after the speed changes. The test warnings include Blender deprecations.
- Built the guide. The tooltip scan reported zero missing and 14 weak entries elsewhere. Registered the derived UI fields and the fold name in the compatibility inventory. No change to the project format version.
- The local precheck passed. GitHub API access was unavailable for listing releases or runs. The version and lifting_make tour fingerprint stay with the train as required by CLAUDE.md.
- No desktop screenshot of the running panel. The available Blender desktop was 4.3.2 and could not register an existing file property. The Blender 5.2.3 runtime exercised the panel code. No Windows, GPU or GitHub run here.
- The task branch carries both change fragments, the existing next stamps and one Done row marked train for each number. These are for landing after approval. No queue, no merge into main, no release and no full run. Each push used `[skip ci]`.
- **For the lead after the owner answers** · Refresh the base from main before the full run. The Windows install i timeout split in 1040e landed on main at `1a0f69da1` after this branch took its base. The fix is outside this branch. Queue arguments after green are `--task 1037i2 --also 1037i`. Both tasks land together.

**Model and effort** · The brief specified GPT-6.3 Astra · High. The runtime identifies itself as Codex based on GPT-6 and did not expose a picker label or effort setting. High was appropriate for the geometry, material isolation, comparisons and profiling.

READY FOR THE LEAD: 1037i2
