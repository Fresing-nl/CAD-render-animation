# 1043h · Fences, hedges, yards, quays, fields and drives

[Review page](../../1043_page/h/README.md) · [Earlier views, photographs, drawings and twenty faults](REF.md) · [Progress](PROGRESS.md) · [Interface](API.md)

Built on `task/1043h-yards-and-fences` from 1035z `9f42aee40`. Brought in 1037g `6e28aa9a8` and 1037f `5e91ba096` first as requested. The comparison checkout is `9a60f8300` with both present. The two joins keep the calendar and world detail options together and retain the current scissor clearance. All pushes went to this branch with `[skip ci]`. No queue, release, version change, push to main or request for CI. Full runs requested here — zero. The lead handles integration and the owner's decision.

The brief calls for GPT-6.3 Astra · High. The available identity is Codex on GPT-6. The model picker and effort setting were not visible to me. High is appropriate for the geometry, saved layouts and the visual comparisons.

## What changed

- 31 fence choices. Six board cuts share the stock size, layout, gaps and posts with a moving gate. Added arched and scalloped work, cottage pales, trellis, rails, braces and screens. Woven gates use the same laths as fixed panels. Bamboo and reed use bound stems. Swing gates have hinges and catches, sliders omit the hinges. Existing no-leaf barriers and the limits on wide openings remain.
- 15 named plant choices plus flowering and mixed. The [plant table](../../1043_page/h/README.md) gives winter behaviour and flowering months. Scene dates operate on a copy. Four cuts change the envelope and shoots. The specified height still sets the height of a high cut. Leaf shapes and colours share the existing material library. Tiny blooms, catkins and cones are calendar information only. A complete species name takes priority over a genus.
- 40 yard, 25 quay and 30 field uses. Added 62 rules with stock, buildings, fence, equipment and traffic choices. The work chooses a preferred approach. Numbers 5 through 10 give six plans per large use. Straight, elbow, hook, fork, return and ring reserve the truck sweep before filling the ground. Loading bays follow straight sections of the chosen lane. Marked walking strips go towards loading doors on hard sites. Some sites reverse out. The gate end of an out-and-back lane keeps its width. Sealing around repairs no longer hides all the paving inside.
- A bale field, sleeping tents and grain bins replace ambiguous arrangements from the first blind test. The two new goods share their meshes across copies. Fields keep the machine's working space clear.
- The [twelve country examples](../../1043_page/h/README.md) are starting guesses in metres. The user's edits take priority over map data, which take priority over local defaults. The free-space check fits the furnishings after the accesses. Shared entrances, farm access and shop delivery space have distinct rules. Small fixtures drop out at distance. The normal bike hoops share ring vertices. Rectangular fittings use eight corners and a bottom face.
- Existing menu numbers and old layouts stay in place. The three extended menus in the compatibility record retain all earlier identifiers and values, including the free choice. The compatibility recording includes just these three menus. I excluded an unrelated file-list change. No new project fields or button. New work uses rule set 3. The guide and What's new describe the changes.

## Looking and changing

Before drawing, I opened 32 reference photos covering at least ten countries, plus the linked drawings. The independent picture reviewer `eyes` compared earlier views to references and gave the twenty faults in [REF](REF.md). After the first look I separated the hedge silhouettes, added a path through the opening, varied timber age and added low intertwined growth. The next comparison led to a clearer view along the gravel, visible asphalt, a shorter Japanese setback, staggered grass, grouped loads near doors and corrected road patches.

Two separate reviewers saw ten numbered, unlabeled pictures each. I supplied only the numbered pictures and asked for one best guess per site. The scenes use the same medium size and number 5 with traffic at zero. Stock cars and ships remain. The first set is in `343ef6816`, the second in `c4781c88c`.

| Plot | Intended | First reviewer | Fresh reviewer |
| --- | --- | --- | --- |
| 1 | Tank storage | Chemical storage | Fuel storage |
| 2 | Solar | Solar farm | Solar farm |
| 3 | Car export | Vehicle ferry | Car ferry |
| 4 | Log sorting | Lumber yard | Sawmill |
| 5 | Hay | Livestock | Hay farming |
| 6 | Grain | Dry bulk | Grain shipping |
| 7 | Training | Soccer training | Football training |
| 8 | Cable | Cable distribution | Cable supply |
| 9 | Camping | Market | Campsite |
| 10 | Containers | Freight distribution | Freight distribution |

**8 of 10 on the second set**, counting the trade and accepting the timber and tank families. I counted 3 and 10 as misses. Both reviewers recognised the mode of transport there. Neither picked the specific use. The owner has the last word on the pictures.

## Local checks

Linux with the Blender 5.2.3 Python module. These are separate runs with overlap.

- 58 checks on the combined starting point. 171 fence and hedge checks in the first build.
- 361 passed across place_forecourt, fence_rules, barrier_kinds, world_check, the changed-object and calendar check from maker_extras, and nasty_maps. After refinements 54 frontage checks and 24 targeted gate and hedge checks passed. The two new goods fit their recorded bounds in every seed and refer only to known materials.
- 38 passed for area_gen and maker_area_save, including save, reopen and the panel. The area_gen rerun passed all 34 tests present then. After adding checks for the gravel fade and the new goods, all six focused tests passed. Compared sorted JSON digests for all 33 older rule-set-2 uses at M, number 5, against the starting checkout. All matched. The frozen rule-set-1 tests also passed.
- All six large approaches for each of the 95 uses passed overlap, stock and route checks. Another 54 small, medium and large layouts exercised the three revised uses. The drive suite includes 20 rotated lots with obstructions and 0863a outlines.
- [Twenty generated maps](maps.py), seeds 0–19, across the twelve countries produced 6,726 drive mesh pieces. The world checker sampled 100 views per map. It flagged 16 long road edges and 18 sparse views. The starting checkout gave the same counts per code on each seed. The checker does not inspect every small furnishing as an individual obstacle.
- Built the HTML guide and checked the new board and drive text. Ran the file notes lookup and checked the task diff for whitespace errors. No hosted tests, Windows check or complete release suite.

## Measured edges

[Measurement script](edges.py) · [Eye-height pictures](../../1043_page/h/README.md). Maximum sampled chord and change of direction, in metres and degrees. The hedge check follows both sides and the crest of the outer and inner lofts across the plant table on an eight-metre line. The gravel check varies length and phase. The work check follows both rendered edges of strips in the 570 large plans. Manufactured straight members, square joints, paint corners, gates and plot corners are deliberate. Other terrain or hand edits can change the measurements.

| Edge | Longest segment | Largest turn |
| --- | ---: | ---: |
| Square hedge | 0.162 | 30.58° |
| Rounded hedge | 0.160 | 32.11° |
| High hedge | 0.160 | 32.00° |
| Wild hedge | 0.151 | 33.93° |
| Gravel to grass | 0.132 | 6.70° |
| Yard lane, asphalt or concrete | 1.267 | 4.71° |
| Quay lane, asphalt or concrete | 1.263 | 4.73° |
| Yard and quay tyre bands | 1.075 | 4.74° |
| Field gravel track | 1.097 | 4.72° |
| Stoned entrance | 0.483 | 0° |
| Field ruts | 1.070 | 4.72° |
| Truck axle paths | 0.484 | 2.56° |
| Straight crane rail foundations in yard and quay | 26 and 156.2 | 0° |

The first hedge loft doubled back by nearly 179° at some ends. Keeping the displacement in the section plane and easing the skin between stems removed those folds. Gravel at the road and the yard track use different treatments. The drive has a grass shoulder sampled every 13 cm. The field uses a noisy fade in the finish across the shoulders and end caps. The measured track is the supporting strip.

## One square kilometre

[Before](../../1043_page/h/old-town.jpg) · [After](../../1043_page/h/town.jpg) · [Reproduction script](measure.py)

| Measure | Combined starting point | This branch | Ratio |
| --- | ---: | ---: | ---: |
| Make plans | 41.08 s | 41.35 s | 1.01 |
| Build through scene objects | 41.98 s | 43.70 s | 1.04 |
| Build CPU time | 37.89 s | 41.75 s | 1.10 |
| Build peak memory | 1,648.9 MiB | 1,675.2 MiB | 1.02 |
| Picture including setup and write | 13.00 s | 12.70 s | 0.98 |
| Peak including render | 1,958.4 MiB | 2,004.3 MiB | 1.02 |

I ran the same script by absolute path from each checkout with two CPU cores per process on the same host. The test reuses the 1035f invented Dutch town with 720 normal plots, 11,520 then 14,400 pieces. The picture draws their meshes in batches, shared wood and beech boundaries, nine roads and plain house blocks. It uses Cycles with five samples at 720 × 460, the app sky and the benchmark's own ground. The three large plot calculations include tanks, ferry and solar. Their goods do not appear in the town render. The measurements apply to the sampled town. Close-up foliage and a busy port full of vehicles would have different costs.

The first run under competing workloads exceeded the time target. I reduced the normal bike geometry and reused vertices. A paired single-core check gave 1.07× build time. The app's extra background terrain covered much of the benchmark street surface in that check, so I turned that layer off on both sides and repeated the comparison above.

## For the world

- The ship and its moving ramp, a continuous join across the public road edge, and regional house and tree models need the corresponding world owners. The camera examples use the earlier invented street as context. The drive meshes come from this branch. Country profiles are estimates and insufficient on their own to identify a country.
- Some aprons still have open corners, the grass and hedge leaves repeat up close, and gates in wide openings can be posts only. The six circulation patterns share the same clearance model. Walking strips illustrate the layout. They cannot establish pedestrian or vehicle safety.
- Check integration with 1041f when it lands. At the last main check (1a0f69da1) the task was still marked running. I left the shared task board and main untouched. Only the lead should queue or merge after the owner's answer.

## Repeating the checks

Use the repository's Blender Python environment from the repository root. For the comparison pictures run the same script by absolute path from the comparison checkout.

```sh
python tasks/1043/h/edges.py
python tasks/1043/h/maps.py
python tasks/1043/h/measure.py town
python tasks/1043/h/pictures.py fence profiles hedge-winter hedge-spring driveDK driveJP edgeGB 30mBE
python tasks/1043/h/pictures.py plot01 plot02 plot03 plot04 plot05 plot06 plot07 plot08 plot09 plot10
python tasks/1043/h/pictures.py along01 along03 along05
```

For the old views use `old-town`, `old-driveDK`, `old-fence` and `old-hedge-winter`. All pictures are invented. The review scene uses the app's sky and light at morning, noon and in grey weather. The blind score belongs to the ten pictures at the cited commit.
