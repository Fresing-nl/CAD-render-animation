# 1042h – Inside a bus

**JOINED** • 0888e at `a9772b41d` applied to `897ab9246` (includes 1038c) on the task branch only. No queue, integration into main or CI run.

- Kept the newer bus ends, frames, openings, signs, trim, old bus window choices and tests split across files. The plain interior gave way to 0888e. Row spacing has its own measurement, separate from the dot pitch of destination signs. Passenger clothing uses the two shared colours already in the app.
- 1023 findings • The wheelchair pad has two posts with feet and four clamps to its backing. A union joins each of the five bottle valves to the common pipe. The regression checks both gases. The old module failed the clamp count.
- With the newer exterior and a full load of people, the city bus used 321,976 triangles at Close-up and 60,174 at Normal before budgeting. Use the existing whole-vehicle budget as on trains. The filled checks share the expensive ends with the other whole-bus tests.

## First pair for the owner's look

[Comparison page](../../1042_page/h/README.md) · [Dimensions, drawings and photos](REF.md) · [Thirty issues ranked by the independent reviewer](REVIEW.md) · [Work log](PROGRESS.md)

Stopped at the low-floor city bus and high-floor touring coach. Double-decker stairs, other uses and the remaining types wait for the owner's answer. The integration brings in 0888e's pre-existing ordinary interiors for the family. Only these two designs offer the new Full interior. All pushes use `[skip ci]`. No request for CI, queue or merge. Fetched main again at `1a0f69da1`. Its changes since the starting point are task records and CI tooling. No bus or brief changes. Status updates stayed on the requested branch.

Model available here • Codex based on GPT-6. The requested GPT-6.3 Astra / High picker setting was unavailable to verify. This session could build the pair and check geometry locally. No comparison of effort settings was possible.

### What changed

- Both • The ordinary layout supplies the floor, rows and ceiling. Full adds formed supports, fasteners, shell and sewn covers, roof trim, grilles, speakers and a line 12 display. The truck supplies the driver’s suspension seat, dials and electronic pedals. The shared seat carriage now ends clear of the release and the spring tails follow the winding.
- City • Cab gate, mid-door ramp and folding seat each take 0–100%. Opening the ramp opens the doors. Closing the doors stows it. The tip seat folds beside the wheelchair rest. Pole joints, partition clips, stop labels, reader and webbing use the actual rail and pole positions.
- Coach • Raised the ceiling from 1.756 to 1.995 m over the aisle. Lockers have a shelf, liner, hinges, catches, reading lights and air nozzles. Seats have belts, nets and trays. Add the table, kitchen and toilet to see the dinette, cupboard with tanks, sink with drain, and washroom with bowl and basin. The 1.91 m mattress uses the first hold at least 1.95 m long and 0.78 m high, behind an existing flap. A shorter hold keeps its luggage.
- To reproduce the two comparison rows, use design `bus_city` or `bus_coach`, length `l3`, seed 3. Render with `tools/bus_inside_sheet.py` at Close-up on the joined branch and Full here. Looking forward from the aisle the camera is at x −7.4, y 0, z floor + 1.50 m. It looks at x 1, y 0, z floor + 1.12 m through a 19 mm lens. The views below the buses add light from the service pit.

### Geometry and movement

Used the placed triangles, with no added exceptions to 1023g. On the original Close-up models the checker returned two rows for the city floor artwork and none for the coach. Early Full checks exposed the sill tanks meeting the floor, folded tubing, the seat release through the carriage, a loose coach intake and a clearance issue at the ramp. The sign strokes are now planar, the tanks sit above the floor, the harness and pipes have new bends and an elbow joins the intake to the engine.

| Final checker run | City | Coach |
|---|---:|---:|
| Standard Full, shut | 0 | 0 |
| Full, new fittings and passenger doors open | 0 | 0 |

For the open check, passed the actual open passenger leaf nodes to the checker's `opened` input. Without that information it tests for a floor under the coach door outside the body. The coach included the kitchen, toilet, table and open luggage flaps. No passengers in these four checks.

- Swept all new controls together at 25 evenly spaced positions from shut to open. Compared the moving meshes with fixed parts and each overlapping pair of moving bounding boxes with triangle trees. Three moving nodes in the city, 56 in the coach with the dinette. Corrected the ramp at the step and removed the trays against the driver partition from rear-facing seats. No crossing between moving leaves on that sweep. Contact remains at pivots, locks, seals, stops and their mounting faces. The sweep samples a common fraction. Independent angle combinations remain unverified. Opening the existing passenger doors is a prerequisite for ramp travel.
- Rack bottom fittings clear the coach platform by 1.551 m. All 32 city and 46 coach riders in the paired seats contacted cloth or seams only in the full-load geometry sample. Both drivers touched cushion, back, mat and steering wheel. Ten standing riders are drawn in the city sample. The app limits the crowd it actually draws. Contact checks exclude each rider’s own footrest. Seat belts hang at the sides. The display is an illustration, independent of the exterior sign.
- The bus in parts was assembled through the app’s mesh builder with Full interiors at 65%. Every requested pose had a corresponding row in both builds. Cab steering keeps its original node. Tested card-reader orientation in both traffic directions. No interactive Blender session or export test.

### Dimensions, steering and static load estimates

[Reference table](REF.md) and [earlier bus engineering sources](../../0888/REF-buses.md), especially the front wheel lock and directive axle limits. City 12.200 m long, 6.350 m wheelbase. Coach 13.100 and 6.900 m. Both 2.550 m wide. The cited lengths and bases differ by less than 0.15%. The model's existing inner lock is 53°. With 2.10 m front track the outer angles at maximum curvature are 42.68° and 43.39° respectively. No steering link, cylinder or chassis spring design changed here.

| Layout and payload | Total t | Front t | Rear t | Static tip angle |
|---|---:|---:|---:|---:|
| City empty | 13.695 | 5.48 | 8.22 | 39.6° |
| City, 34 places counted by layout | 16.007 | 6.18 | 9.83 | 38.6° |
| City, plus 51 standing | 19.475 | 7.68 | **11.80** | 37.7° |
| Coach empty | 13.970 | 5.59 | 8.38 | 34.8° |
| Coach, 48 places counted by layout | 18.194 | 7.35 | 10.85 | 31.0° |

Empty masses and 68 / 88 kg per person come from the app. Its count includes a driver and a rear place in addition to the drawn pairs. Used the paired seat centres, driver and an estimated rear position 0.5 m from the rear for the longitudinal moments. The standing load is centred 3.61 m behind the front axle, as in the ten-person aisle sample. Rear reaction is 60% of empty weight plus each payload times its distance behind the front axle divided by wheelbase. The empty split is a guess. For static stability used arctan of 0.925 m half-track divided by loaded centre height. Assumed empty heights 1.12 / 1.33 m, seated centres 0.71 m above the platforms and standing centres 1 m above the floor. No allowance for suspension roll or cornering.

**Open engineering point** • The city rear estimate with every standing place filled exceeds the project's 11.5 t reference by 0.30 t. At that distribution 43 standing would fit. A measured empty axle split and actual passenger distribution are needed before changing capacity. The app's existing count uses gross weight. Treat these estimates as sensitivity checks only.

### Cost and verification

| Standard, unoccupied | Earlier Close-up | Full | Normal | Traffic |
|---|---:|---:|---:|---:|
| City bus | 223,840 · 51.58 s | 410,631 · 63.39 s | 48,464 | 3,275 |
| Touring coach | 234,917 · 56.71 s | 743,879 · 46.63 s | 49,537 | 3,726 |

Triangle counts are for the complete placed meshes. Seconds are single local builds without the scratch part cache. CPU contention differed, so the shorter coach time does not establish a speedup. Automatic keeps the previous distance levels and Far outline. Full builds the closed spaces too.

Local checks • 8 Full tests, 24 joined interior tests, 119 frame, parts and note tests, 35 shared seat and trim tests, 17 selected opening tests and the local CI precheck passed. The precheck could not list GitHub releases through the proxy. Of 43 additional whole-vehicle checks, 42 passed immediately. The occupied double-decker coach reached 6,179 triangles at Traffic. Its 81 occupants accounted for 1,944 triangles. The shared Traffic passenger now uses a tapered torso and octahedral head. Recounted the whole model at 5,918, under the 6,000 cap. This has no effect on Full.

The previously failing whole-vehicle test then passed at all three levels. A final combined run of the 32 interior tests passed. In 60 generated layouts, seed 31 put a coach's optional mirror foot 19 mm into the door header. Moved the arm mounting datum to at least 60 mm forward of the seam. All 24 selected layout tests then passed, including that seed. The two standard pictures use cameras and roof-mounted mirrors, respectively.

Both coach arm options passed the separate windscreen and open-door checks. The review page has 54 pictures. All local Markdown links and all 57 JPEG files under the two 1042h folders were checked. Each picture is below 300 kB. The branch is waiting for the owner's look. The lead handles queueing and integration.

READY FOR THE LEAD: 1042h
