# 1043c · Tunnels and underpasses

[Pictures for the owner](../../1043_page/c/README.md) · [Progress](PROGRESS.md) · [35 photos, drawings and first review](REF.md) · [Sections](SECTIONS.md) · [Edge measurements](EDGES.md) · [Builder notes](API.md)

Built on `task/1043c-tunnels` from `origin/task/1035z-whole-world` at `9f42aee40`. The branch is ready for the lead's review. All pushes use `[skip ci]`. No full run, queue or merge. No version, saved setting or new button. The existing **Inside tunnels** guide paragraph describes the change. Suggested release line for the combined world follows.

> **Inside tunnels** can now draw different entrances and linings by country and age. Longer roads get escape signs and ventilation. Cycle paths can slope down into tiled underpasses.

## What changed

- 40 sections, with 25 distinct entrance treatments built on shared structural families. 28 rows use a guideline width, height or proportion. Two more use a documented rail gauge. The other ten are visual estimates. The [table](SECTIONS.md) marks the basis of each. An inferred size alone cannot select another country's equipment rules.
- Road, shared tram, single and double track, metro, foot, bike, service and animal sections. One or two bores. Cast, immersed, bored, blasted, masonry and exposed rock examples. The walk, drain and paint use the same end coordinates outside and inside. A narrow strip fills the land between an angled cut and the terrain cells it touched.
- The near finish uses coordinates along the route and height for courses, grime, spray, tiles and joints. Added damp tracks, cabinet fronts, signal arrows, door hardware, landing plates, handrail supports, drain slots, cable supports and fan frames. Lamp cases vary from 0.88 to 1.68 m, fan barrels from 0.64 to 0.96 m diameter, doors from 1.35 to 1.54 m. Smaller fittings such as cameras, risers and emergency cabinets still share a pattern.
- The place builder passes the tunnel meshes, finish coordinates and lamp powers to Blender. A mapped city path with no street entrances can descend to an estimated depth and rise again. Its note names that guess. Group moves, deletes and material changes keep their existing keys. The builder reads explicit edits before map values and fills gaps from the catalogue.

## Why the pieces stand there

[Rule table and planner](../../../fresing_render/core/tunnel_rules.py) · [sources and applicability](REF.md). Lengths below are plan metres from the first lip. These drawings illustrate selected provisions. They cannot establish compliance, traffic capacity, evacuation safety or airflow.

| Example | Placement and reason |
|---|---|
| 35 m Dutch cycle passage | Lamps and transverse drain. No road equipment. |
| 620 m two-way road | One door at 310 keeps intervals below 500. Each half gets 13 pairs of arrows, spaced 23.85 m. At the first one the two rounded distances are 12 and 298. Emergency cabinets start near the openings and repeat at 124 m intervals inside. The water supply uses a separate 250 m maximum. |
| 1,200 m twins | Doors match across the two tubes at 400 and 800. A closed transverse link sits behind each pair. The Norwegian example instead uses 250 m maximum, stations at most 125 m apart and bays every 500 m. A French covered box uses 200 m exit spacing. |
| 1,600 m busy two-way box without shoulders | One bay at 800, exits every 400. Above 1,000 m, busy roads get mechanical ventilation. This low ceiling takes a duct. The shaft and building stand over the midpoint on land. The sign gantry and open boom precede the portal. |
| 3,400 m busy road | A control flag above 3,000 brings cameras and speakers closer together. In the test with a dip the sump is under the grate at the lowest supplied vertex, about 830 m in. A level road has no invented dip. |
| 1,150 m single bore carrying two rail tracks | One door at 575, signs at most 50 apart. Rail bores over 1,000 use 1,000 maximum for exits or 500 for cross passages. No road fans or signals. |

The default 3,000 vehicles per lane daily is a guess. The road examples apply the European pattern beyond its legal scope, with selected Norwegian and French variants. They also show exits on quieter long roads. Jets on the 620 m example are optional. Exact fan pitch, control equipment spacing, building position, lamp spacing and power are visual choices. Pairs of fans start 35 m in, every 100 m where they fit. Lamps are closer and brighter within 30 m of the ends. Gates show open lanes. Numbers on the side signs are near detail.

## Checks and measurements

- Linux, project Python, 276 area checks passed across the work. The initial wider run had 270 passes and one setup error creating a local socket. The blocked Dutch place test passed on its own with socket access. Five more tunnel checks were added since that run. The latest run of the 44 tunnel checks plus the joined land test passed, then the two catalogue checks passed again after adjusting the German three-lane entrance. The guide source and search suites passed all 32 checks. No full CI or Windows run.
- Area coverage was `test_tunnel_ways`, `test_joined_place::test_land_meets_the_new_surfaces`, `test_nasty_maps`, `test_world_check`, `test_rail_works`, `test_place_extras` and `test_place_extras_nl`. This includes twenty seeded maps, three section shapes on a 600 m bend at 5%, exact ground area around an angled opening, shared lip coordinates, covers, the low sump, bays, signed headroom, both rail lips, a mapped cycle passage and 40 × three detail levels.
- [Close edge measurements](EDGES.md) on a 90 m bend. The longest curved way step is 0.779 m, maximum turn 0.22°. Straight apron samples are 0.100 m apart. The retaining top came down from about 1.45 m to 0.293 m maximum, with a peak change of 9.82° on the test bank. Box corners are deliberate. The table covers the ground, running edges and opening outlines. It does not measure every little fitting or give a separate eye photograph for every section.
- [Render script](../../1043_page/c/render.py) uses Cycles, the app's sky, overcast branch, colour transform, materials and lamps. The page has eye, roughly 30 m and overhead pictures. Sun elevations 20° and 60°, plus overcast. The two old cameras were run on the base checkout. These are isolated invented ways on a common bank with continued road or rails outside the approach. No photos or map data were copied into the repository.
- Independent agent `photo_check` compared ten pairs before the build and reviewed the pictures twice. First pass led to the land cut, brighter interior, kerb, sign and horizon changes. Second pass led to changes to the distant bank, stair landing, stains and sign digits. Break checks caught doors floating in a bay, clearance below signs and silent fallback from a specified section. Those cases have regression checks. No agent branch or merge.

### Cost on the same invented square kilometre

Linux AMD EPYC 9V74, four CPU quota, Blender Python 5.2.3. Ran `tasks/1035/z/views.py whole OUTPUT 1000` once per checkout, sequentially, with one OpenBLAS thread. One 80 m secondary road tunnel, seven streets, 39 buildings and 1,404 trees. The unchanged timing script uses a fixed sun and a 640 × 360 three-sample overhead picture. Peak memory is the process high water mark after Make.

| Measure | 1035z 9f42aee40 | 1043c b5202aa3a | Ratio |
|---|---:|---:|---:|
| Make, seconds | 55.612 | 56.073 | 1.008 |
| Peak KiB | 2,916,924 | 2,769,008 | 0.949 |
| Saved bytes | 12,400,537 | 12,443,890 | 1.003 |
| Picture, seconds | 8.305 | 7.941 | 0.956 |

All below 1.2 on this scene. Background checks overlapped some of the builds. This is one observation, with no speed claim. Later changes to path fitting, national selection, fan sizing and extra sections do not apply to this short road. A square full of long bores was not timed.

## For the world

1. Recheck the lips with the other road and path parts when 1041f lands. The automatic place uses normal detail. The close examples call near directly. Make the camera route request near detail and reserve the full width of twin approaches and long ramps before planting or placing buildings. Terrain infill currently uses grass. A hard verge needs the neighbour's finish.
2. Keep fitted railway sites with 0904i to avoid doubling the tracks and lining. The new rail views use the section builder separately. Routes without fitted levels can still be refused for insufficient cover. Share the fitted levels, crossings and edits before applying these extra details to those railway sites.
3. Check the estimated ventilation building against water, property and structures. Its centre above a dry test bore is a placeholder for site-specific siting. Escape doors stay closed. There is no modelled evacuation route to the surface or simulation of airflow. Traffic and local rules need site data for real use.
4. The test banks still repeat, fine supports and some door and sign designs are simplified, and the canal towpath and animal approach planting need their neighbouring parts. The closest review views cover a sample of the catalogue. The owner should judge the look before the lead requests CI.

Task setting requested by the brief was **GPT-6.3 Astra · High**. The runtime identified Codex on GPT-6 without exposing a verifiable picker revision or effort. High was appropriate for the geometry and independent clearance checks.

At the last fetch, main `1a0f69da1` still marked 1041f running. The owner's branch-only instruction leaves the main task row, integration, review and queue to the lead. The first notes and references are on this branch. No release fragment for a separate version.
