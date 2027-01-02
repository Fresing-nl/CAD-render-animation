# 1042g · Linde estate and Kade crew pickup

JOINED · Started from main dd6826b91 with 1038c aboard. No family joins for g. Used 0836e2 and 0836e3 for dimensions only. Rechecked main at 1a0f69da1. Its changes touch no files in this work. Left merging to the lead.

**Round 2 · Waiting for the owner's look** · [Pictures](../../1042_page/g/README.md) · [Sources, overlay and thirty priorities](REF.md) · [Progress](PROGRESS.md)

Automatic approval review rejected the attempt to mark TASKS.md running on main because the task authorizes a push to the task branch only. Left the shared row alone. Every branch commit carries `[skip ci]`. No CI run requested, queue entry or merge.

The requested model was GPT-6.3 Astra at High. The runtime identifies itself as Codex on GPT-6 and does not expose a picker label or effort setting. I cannot verify the exact match. An independent second look proved useful, particularly for steering clearance.

## What changed

The two new vehicle types use the catalogue, frame, assembled levels, lamps and cab components. The same loft stations locate panels and windows. Full uses folded lips and inner faces on the principal pressings. The standard body cuts target 4 mm gaps. Glass sits 1 mm in from the outer surface. Each door has a pin axis, bush, handle, trim, pocket and latch. The bonnet opens 62°, doors 65°, estate hatch 100° and pickup gate 90°. The six percentages work in one-piece and split builds. In the latter the unposed parts remain available for animation.

The initial catalogue lookup failed before the new types existed. The [first review page](https://github.com/Fresing-nl/CAD-render-animation/blob/17e9e7ccb1d68484713a6f9afee3cf7a635d8b96/tasks/1042_page/g/README.md) shows the parked estate and quay pickup on main beside the first designs. The thirty priorities in REF came from looking at those main models. No third vehicle was built.

The second reviewer found steering interference at 20°, a gap by the boot floor, and fixed parts cutting across the driveline. Moved the springs and links inboard, split the calipers around the discs, lined the boot, provided a prop shaft tunnel, relieved the load floor above the tyres and rerouted the exhaust, fuel line and intake. A folded spring end introduced a self crossing. Separate anchor pieces fixed it.

## Round 2 · Response to the owner's request for real vehicles

I went back to the photographs and searched for the manufacturers’ 2D views and dimension tables. [REF](REF.md) links the documents and distinguishes published figures from estimates. I used the figures and descriptions extracted from the drawings. Direct PDF downloads returned 403 and the alternate document service was out of credits. I could inspect the car photographs directly. I repeated the five photo overlays per vehicle and projected the Full models into [Linde](../../1042_page/g/car.svg) and [Kade](../../1042_page/g/pickup.svg) drawings. The blue edges are the actual models. The orange lines show reference dimensions.

- **Linde.** The Superb Combi sets the scale. V90 and Passat photos informed the rake, tapering side glass, roof rails, shoulders, rear pillar and hatch. The bonnet has pressed ribs and the door skins have a continuous lower recess. The new front has a vertical grille, inset lamps with separate optics and a lower intake. The plate sits higher on the hatch.
- **Kade.** The Amarok drawing sets axle and bed positions. I used Ranger and Amarok photos for the cab, front corners, flared arches, two grille bars, C-shaped lights and braced bar over the bed. The rear has a pressed gate and new bumper details. A wing insert failed the width check. I reduced its projection and reran the check.
- **Both.** I changed the wheel faces, revised the trim and refitted the door hardware and inner panels where the new skins fouled during opening. I ran the opening and wheel sweeps again. The review page pairs the first version with the revision from matching cameras, using simplified studio materials and the application's plate lettering.

## Repeating the checks

Use a Python environment with bpy, NumPy and pytest at the repository root. Local Blender Python was 5.2.3.

- `python -m pytest -q tests/test_car_pair.py tests/test_vehicle_found.py` covers the catalogue, settings round trip, hinge radii, gate travel, sizes, quality budgets, running gear, loads and discovery. All 14 passed on the revised pair in 126.34 s. The 1023g build checker returns zero rows on each Full model closed, halfway and open. No checker allowance or baseline changed.
- `python tasks/1042/g/checks.py` builds fresh Full models. For each vehicle it compares the six groups to fixed geometry at 25 evenly spaced positions, then all 15 pairs on a 25 × 25 grid. It checks each front wheel over 25 steering angles and 25 suspension heights and each rear wheel at 25 heights, and checks brake clearance at rest. It checks selected pipe and shaft endpoints and obstacles. No intersections in these sweeps. These are sampled triangle surface checks. They do not prove continuous clearance or exclude one solid wholly inside another.
- During the first build a headless Blender scene added both types in turn, changed to Full with the front left door and gate at 100%, then returned to Automatic with them closed. Both gained the Full geometry and returned to their ordinary levels. Local `python3 tools/ci_precheck.py` passed as a planning check during development. The optional GitHub release lookup was unavailable. No jobs were dispatched.

## Dimensions and static estimates

[Sources and guesses](REF.md). Measured overall length includes plates, height includes rails, body width excludes mirrors, handles and steps. The mesh envelopes are within 2% of the design sizes.

| Measure | Linde | Kade |
| --- | ---: | ---: |
| Measured length × width × height, m | 4.941 × 1.854 × 1.485 | 5.423 × 1.945 × 1.880 |
| Wheelbase, m | 2.839 | 3.270 |
| Kerb turning diameter, m | 11.1 | 12.8 |
| Computed inside / outside angle | 42.93° / 31.51° | 41.25° / 31.44° |
| Empty front / rear, kg | 945 / 630 | 1091 / 1033 |
| Added load, kg | 549 | 950 |
| Loaded front / rear, kg | 1034 / 1090 | 1013 / 2061 |
| Ideal lateral tip threshold, empty / loaded | 1.45 / 1.29 g | 1.06 / 0.93 g |

The estate front share of 60% and pickup test load of 950 kg are assumptions. Estimated empty centre heights are 0.540 and 0.765 m. Assumed cargo centres are 2.38 and 3.54 m aft of the front axle at heights of 0.798 and 1.098 m. Rear load increases by cargo mass times its longitudinal distance divided by wheelbase. Half the narrower track divided by combined centre height gives the rigid, level-ground tip estimate. These figures do not establish permissible axle ratings, tyre grip or dynamic stability. Ackermann angles use the outside tyre circle. The assumed travel is 44 mm rebound to 45 mm bump, with at least 21 mm of damper rod engagement. No powered lift cylinders are fitted.

## Shape cost

One local build per level, elapsed seconds including geometry generation. Timings vary with other rendering on the machine. Earlier props use the main parking and quay generators converted to triangle meshes. They have no matching Full or distance levels. For Far the time includes assembling the ordinary models that supply it.

| Level | Linde triangles | Seconds | Kade triangles | Seconds |
| --- | ---: | ---: | ---: | ---: |
| Main prop | 3,178 | 0.117 | 506 | 0.016 |
| Far | 240 | 12.46 | 234 | 5.69 |
| Traffic | 10,433 | 3.38 | 10,461 | 1.49 |
| Normal | 56,749 | 8.96 | 55,986 | 4.57 |
| Close-up | 184,587 | 19.29 | 183,275 | 6.17 |
| Full, first look | 424,500 | 13.76 | 436,829 | 6.46 |
| Full, revised | 473,034 | 9.92 | 478,851 | 16.41 |

The ordinary levels stay under 300, 12,000, 60,000 and 200,000 triangles respectively. Full stays under 1.5 million.

## Still visible or unproved

- The stripe tool on the painted Full panels flagged 181 places on Linde (147 before) and 192 on Kade (204 before). The largest angles dropped to 44.0° under the estate sill and 24.5° along the tailgate. Folded edges contribute. The increase in the estate count and the visible ripples along the window corners and wings merit further work. These are separate from the build check. The photo fits show proportions. They cannot verify 1 cm accuracy.
- The inner door cards remain simple. The torsion springs, hinges and locks show the principle. Their holding torque, detents and deformation are not simulated. The suspension is drawn at ride height. The wheel sweep applies steering and height to the meshes for verification. Full suspension articulation, moving lamp wiring, hydraulic brake runs and individual attachment clearances remain incomplete.
- Selected lines and moving groups were checked. No claim of universal clearance for the fixed shell, trim, frame and mechanical parts. The right-hand configuration was checked at the settings level. The detailed sweep used left-hand drive.
- Await the owner's judgement on the two bodies before further surface refinement or more vehicles. No SUV work, full CI, queueing or merge in this delivery.
