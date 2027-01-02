# 1048a · The level for far away

Based on `origin/lead/join-c` at a77a7f9c6. Main was still 0.2.758 at the final fetch (3c63a3075), with no overlapping code changes. [Progress](PROGRESS.md) · [All 188 designs](table.md) · [References](REF.md)

**Result.** All 188 default designs passed the 50 mm geometry check. The largest displacement was **24.78 mm** on trailer_car_flat. All 359 sampled road-wheel positions on 72 designs matched, from 12 mm into the road to exactly on it. None ended above it. The lowest point of each measured part stayed put, including rail and water designs. Paint zones and material sets matched. The comparison covered 313,184 tagged lamp triangles, counting repeated parts, with identical corner positions and normals. Total triangles fell from 8,091,344 to 7,653,456 (5.4%). Every design got smaller.

**What changed.** Build uses one level per vehicle for the whole film. A close pass or a zoom keeps the near shape even on the first frame. The distance test allows for the size of the vehicle. It starts at 70 m at 35 mm and full HD. A longer lens or more pixels move that limit outwards. A truck set to Full keeps it. Clear returns to live distance selection. The film holds Distant even beyond 250 m to preserve the outline. In the unbuilt view the original Far shape still takes over there.

**How.** Adapted the connected pieces, 27 mm limit and extra camera switch from 0885a (5cb1887e8). They now apply to Near after the current sharing, triangle limits and splits, alongside the separate Light bake. The distant copy keeps the original corners it uses, the paint zones, lamp faces and moving pivots. A ship uses the same module budget as Near, including repeated parts. No new shape was drawn by hand. This favours fidelity over the small triangle counts in the earlier proposal.

**What to look at.** Same 35 mm perspective on both sides, from the baked van meshes. Both levels forced for comparison. An independent agent compared the earlier pairs with the reference photo and drawing, spotted the old angular tyres and then found a triangle of shade in the distant side panel. Keeping long panels intact removed it. The agent checked the corrected strip. Wheel heights come from the meshes.

![Van at five distances, Near on the left and Distant on the right](strip.jpg)

**Scope.** The checkout has 160 land and rail designs and 28 boats. It reserves a Cars category but has no passenger car design to measure. A car transporter is a trailer. The table covers default choices and measures changes in the geometry before rendering. It does not sample every option or prove temporal antialiasing on a graphics card.

The same framing within each pair, using the catalogue renderer on the actual placed pieces.

![Near and Distant for five assembled vehicles](fleet.jpg)

**Road contact.** The modular transporter had 5.72 mm of daylight under its tyres at both levels. The original 18 sides left a flat chord above the ground. Using 16 puts a corner at the bottom. The failing test now passes and all 16 sampled axle ends reach the road at both levels. Enlarged section below.

![Modular transporter tyre, original and repaired meshes](transporter.jpg)

## How to repeat the measurements

Run `~/venv/bin/python tools/vehicle_levels.py /tmp/vehicle-levels` in the checkout with bpy installed. Append a design ID for one model. It writes a JSON file for each design. The [table](table.md) gives the measured bound in millimetres and its equivalent at the five requested depths. Each retained triangle uses corners from the original mesh. A removed triangle must map onto an edge or point that remains. Interpolating the corner movements bounds the surface change. The five pixel columns are calculated at those depths, with separate perspective pictures for the van.

For this survey I reused the Near arrays from the first catalogue pass and regenerated Distant with the final thinning rule. The transporter was baked afresh after the repair. I checked the final results against the complete design lists. The validator also rejected the original transporter measurements. Disk round trips were tested separately. The film check rules out a level switch between sampled frames. I did not render a moving sequence of each design or measure GPU shimmer. Rebuild after changing the camera or picture size. Rigs, cuts or moving vehicles can make Build slower because they require frame evaluation.

## 2,000 vans

Linux, Intel Xeon Platinum 8573C, four CPU cores available, 16 GiB memory limit. Blender 5.2.3 through bpy, Python 3.13. Two separate processes ran the same scene on this shared machine, one with the joined code at a77a7f9c6 and one with this change. Catalogue jobs were also running. Elapsed times include contention.

I used the public van_draft, seeds 1 through 2,000, in repeating blue, red, white and yellow. One shared design, 50 columns 3.6 m apart and 40 rows 8 m apart on a paved plane. Both processes used the same batch placement, lamp refresh, sky and sun. The 35 mm camera moved from (−20, −38, 37) to (20, −38, 37) m over 61 frames looking towards (0, 90, 0). The choice took 6.36 s once. **140 Near, 1,860 Distant**. I timed frames 2–61 after the first frame with Blender's frame_set. This measures scene updates without drawing a viewport. The last frame used Cycles CPU at 960 × 540 with two samples and no denoising. Memory is the process peak resident set up to each step.

| Measurement | Joined branch | With whole-film choice |
| --- | ---: | ---: |
| Batch placement and first update | 1,175.16 s | 1,313.56 s |
| Median frame elapsed | 3.816 s | 3.951 s |
| Mean frame elapsed | 3.935 s | 4.249 s |
| Mean frames per second over the move | 0.254 | 0.235 |
| Mean process CPU time per frame | 3.892 s | 3.269 s |
| Peak through playback | 2,908 MiB | 2,974 MiB |
| Last picture elapsed | 98.22 s | 94.92 s |
| Last picture CPU time | 107.07 s | 101.41 s |
| Peak through picture | 4,431 MiB | 4,447 MiB |

**Trade-off.** Per-frame CPU time fell 16%. Elapsed frame time rose 8% on average and peak memory during playback rose 66 MiB. Placement also took longer. This single paired run gives no evidence of a playback speedup on screen. Most parked vans originally used Light or Far. Distant retains 54,584 of the 59,333 Near triangles for this van, much more geometry than either of those older levels. The film node group removes the live dependency on camera motion. The picture pair shows more of the dark glazing in the back rows.

| Joined branch | With whole-film choice |
| --- | --- |
| ![Before](control.jpg) | ![After](after.jpg) |

## Local checks and handoff

* The first cache check failed with a missing Distant key. The transporter test separately failed with a 5.716 mm gap. Both passed after repair.
* All five checks in tests/test_vehicle_distance.py passed across two invocations. They cover cached arrays, long faces, unsupported edges, a boat with an attachment, the transporter and the actual Blender instances on a three-frame move. A close pass holds Near on both sides. A second vehicle holds Distant. The same test exercises 4K, a long lens, moving vehicle keys, a manual choice, an older three-shape library and Clear.
* Three targeted checks in tests/test_vehicles.py passed during development for sharing, lamps and live switching. Three more passed in tests/test_truck_pieces.py and tests/test_vehicle_full.py for the eight wheels, lamp numbering and returning from Full.
* Local CI precheck passed with a warning that it could not list GitHub releases. The guide built and includes the new paragraph. The final code push requests one full run with [full run]. This environment permits Git transport to the selected repository but does not provide the Actions API. [Branch runs](https://github.com/Fresing-nl/CAD-render-animation/actions?query=branch%3Atask%2F1048a-far-level).
* The task-list push at the start was refused by automatic approval review because it would update main directly. All task changes are on task/1048a-far-level. No queue or merge.
* The brief specifies GPT-6.3 Astra · High. The runtime identifies itself as Codex based on GPT-6 and exposes no picker name or effort setting to verify. High was appropriate for the geometry and camera tests.
