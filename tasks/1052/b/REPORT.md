# 1052b · Make a place in any shape

2 January 2027 · `task/1052b-any-shape` · [Progress and pictures](PROGRESS.md)

Started at `3272e3df3` on 1041f. I brought main into this branch and compared
`core/place_shape.py` byte for byte with 1052a. The drawing tools and the saved
`place_shape` field belong to 1052a. No change to the map requests, release number or queue.

## What uses the outline

| Question | Where it is answered |
| --- | --- |
| What did the user draw, and what was actually made? | `blender/make_place.py` reads the pending choice and includes it in the replacement question. `core/place_fit.py` passes it through the map reader. `core/terrain.py` saves the applied outline. No outline means the original grid. |
| Which buildings and lines stay? | `core/real_houses.py` tests the outer footprint’s area centroid. `core/real_place.py` and `core/place_outline.py` keep original junction numbers and split roads, fences, tracks and tree rows, including measured railway lengths when a line returns across an inlet. |
| What can I pick, sculpt or paint? | `Terrain.inside`, point windows, rays, brush falloff, paint and channel dabs in `core/terrain.py`. The rectangular window and heights are still available to the water and edge calculations. |
| Where do plants and objects belong? | `Terrain.keep` for scatter, `real_place` for individual trees and `place_fit` for channel masks, street and field objects, lights and greenery. Small objects use their placement point. |
| Where do the actual surfaces stop? | `blender/place_outline.py` installs the cut after street openings. It covers ground, ribbons, water meshes, the sea, extras and non-house detail meshes. `blender/place_far.py` adds or removes the other side using shared heights. The far copies have no terrain tag or grass channel. Roads there use surface colour. |
| Where can I set down or drive a machine? | `place_fit.dry_spot`, `make_place`, `ground_drag`, `vehicle_sets` and `vehicle_terrain` cover dry ground, contact samples, wheels, grip, ruts and fords. `floaters`, `wading` and `wading_machine` check water and the shoreline. |
| What does the web page or lift see? | `web3d_around` copies evaluated cut surfaces and skips empty tiles. `lifting_around` looks at the evaluated triangles and their fingerprint. |
| Which edits still fit? | `world_names` stores the outline in the book. `world_rules` checks entire fences and footprints across inlets. `world_ai` uses the made outline for trials, reuses named changes and rechecks retained proposals at acceptance. `make_place` replays detail edits by key. `core/place_outline.Brush` copies changed ground layers over the shared area at the same map centre. |

## Checks

- The square, circle, seven corners with an inlet and 60-point hand outline are shown on [flat land](flat.jpg), [a slope](slope.jpg) and [a shore](shore.jpg). The upper row is 200 m above the ground. The close row shows the adjoining surface in brown. [The picture script](edges.py) uses Blender’s evaluated geometry and diagnostic colours. [References](REF.md).
- On the same public village, the original 1041f build and this branch produced 621 meshes each. The SHA-256 of their ordered vertex coordinates, corner indices and polygon starts was identical, `b83e7f8c5723c9c4d93f6374c28a83937d30a0dac1421d481932d98ef421a7dd`. Reproduce with `measure.py legacy` on the two imports. The square test also compares every tile array.
- I saved an actual rectangle in the earlier build, then opened it with this branch. All 16 tiles came back with the original bounds, no cut and no replacement prompt. The sandbox denied a thumbnail write. Blender saved and reopened the project. Separate Blender tests cover undo, redo, save, reopen, removing far land, a retained brush stroke, an outside card and accepting an inside card after Make.
- The independent reviewer compared the joins with the references twice. The first pass found a 66.6 mm height difference on warped terrain despite matching areas. The two sides now have identical painted-ground viewport subdivision. A second look found the close shore test still using the cut sea. After the camera and water fixes the reviewer confirmed a continuous bank. Both road checks hit ground or street in all 491,576 positions per outline.
- I repeated the reviewer’s stress test with double-precision triangle intersections. Splitting a warped cell on both sides helped straight runs, but revealed a gap next to a shallow bend. At nearly straight bends the cut now uses a plan view and samples heights from the source surface. [The probe script](seam.py) tests positions 0.2 mm either side, every 12.5 cm or closer. In both modes all 20,572 pairs were covered, with no overlapping triangle interiors at the probes. The largest total projected area discrepancy was 0.000025 m² across 65,536 m². These are sample bounds.
- [Maximum differences across 0.4 mm](join.jpg) in the viewport and with the viewport modifier disabled were 0.53 and 0.53 mm for the circle, 0.48 and 0.50 mm for seven corners, 0.52 and 0.52 mm for the hand line, and 0.49 and 2.20 mm for the narrow river strip. That last value is the largest residual on the deliberately warped test grid. I reran the picture script and the probes after the correction. The square close-ups still show the original outer edge and its dark shadow.
- Blender 5.2.3 as a Python module on Linux. All 12 tests in `test_place_outline.py` and `test_place_outline_scene.py` passed. A broader core run passed 313 tests during development. I stopped longer Blender regression runs after ten and 53 passing cases respectively. Those runs were incomplete. The local CI precheck and guide build passed. The compatibility recorder added one existing derived key’s reader and no guesses.

## Time and memory

[Measurement script](measure.py) · Linux on AMD EPYC 9V74, one CPU core selected, 16 GiB container limit. A fresh Blender process per case. The same 384 m square contains an invented river and houses. The circle has radius 192 m. The 384 × 86 m strip follows the water. Elapsed time covers Make through a view layer update, without fetching or far land. Peak is process RSS. Growth subtracts the peak at the start of Make.

| Shape | Area | Houses | Elapsed | CPU | Peak | Growth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Square | 147,456 m² | 360 | 19.17 s | 18.89 s | 1,355 MiB | 907 MiB |
| Circle | 115,812 m² | 304 | 18.85 s | 18.60 s | 1,272 MiB | 824 MiB |
| River strip | 33,024 m² | 40 | 6.95 s | 6.88 s | 840 MiB | 392 MiB |

I let the other local tests finish or stopped them before the table run. When checks were competing on the same host, elapsed times varied from 35.62 to 66.68 seconds for the square, 39.78 to 59.11 for the circle and 10.57 to 14.99 for the strip. Use the table for comparison. [Chart](cost.jpg).

A second isolated run with the app’s step timers took 18.50 s, 18.70 s and 9.77 s respectively. The circle saved 1.01 s in the worker and 0.56 s putting the houses in the scene. The final “Sky, sea and cameras” stage took 7.48 s for the circle against 4.88 s for the square. This stage includes evaluating the scene. Those times locate the delay without identifying a single cause.

## Open points for the lead

- **Cost does not yet follow area.** The circle used 98% of the time and 91% of the extra peak RAM for 79% of the area. The river strip used 36% and 43% for 22% of the area. Filtering before building the houses helps. The editable height and paint grids still cover the fetch rectangle, and cutting a curved edge costs time. I used strips of 64 rows for grid masks. I did not replace the rectangular store.
- The circle mesh uses chords within 5 mm of the mathematical circle. The probes cover the test paths. They cannot rule out every small height difference, water configuration or complicated junction. I did not check every vehicle or railway combination on a live map.
- The replacement test covers a ground brush and named building cards at an unchanged centre. Brush replay copies the changed layers at overlapping samples. A proposal with missing targets or no surviving named marks needs fresh review. I did not prove that arbitrary face-level changes or every kind of card can be replayed. Keep the existing question.
- 1052a owns the drawing UI. In a temporary copy of `7e8d69ad6` with the 1052b modules, all three Blender tests passed using the registered `maker.place_shape` property. I did not merge the branches or operate the interactive map.

## Session and handover

The brief assigned GPT-6.3 Astra · High. The runtime identifies itself as Codex based on GPT-6. The model-picker label and actual effort were unavailable for verification. High was appropriate for the geometry and project replacement checks. One separate reviewer did the two visual checks and the independent ground and road probes, without changing repository files.

Code push `f3148fed5` passed the [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53355538540). GitHub reported success after 54.8 minutes, including the final verdict. No queue entry and no merge into main.
