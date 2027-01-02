# 1046a · A block becomes a building

- **Meant to reach:** Draw a building for a film, or start with a STEP block or a map house.
- **Reached:** All twelve examples changed when I pulled a wall. With rendering under way, the corner house took 0.27 s and the courtyard took 1.17 s.
- **Not part of it:** Narrow curves stay blank. Ivy and pipes belong to 1046b and your own window designs to 1046c.
- **Next:** The lead will check the shapes against the references and try the controls in Blender 5.2.3. The full run waits for your answer.

[See the twelve examples](../../1046_page/a/README.md) · [Progress](PROGRESS.md) · [Photos, drawings and film](REF.md)

## What changed

2 January 2027 · Second AI · `task/1046a-block-to-building` from main at `c80ccb751`, which includes 1036g. The brief requested GPT-6.3 Astra · High. The session identifies itself as GPT-6 Codex and does not expose a more precise model or effort setting. High effort is appropriate for the geometry and the risk of losing a user's changes.

* In **Surroundings maker → Outdoor**, choose a kind and a style or leave the lists alone. The guess uses dimensions and the map country. Draw two corners, lift and click. **More** gives the other tools. The wire outline follows the mouse. Committing a pull rebuilds one mesh.
* **Pick mesh** reads the evaluated world shape of a closed mesh, including mirrored STEP parts. It welds seams, joins overlapping solid shells, places the foot on the ground and hides the original. Removing the building restores the original. The limit is 20,000 input triangles.
* **Replace map house** converts a site building into an independently editable exterior. It takes the Workshop footprints, open yards, roof directions and profiles. It checks a copy for contents that would go away and checks machines before replacement. The old doors and interior layout go with the old Workshop building. Undo brings it back. The ground calculation leaves out the pad that will disappear.
* A solid union supplies the outside faces, with the original block and side recorded. Only the exposed area gets walls and roof. The 1018 drawers and 1036g styles supply the openings, reveals and finishes. A storey keeps its source side and floor number when a wing covers it. Its choices remain in the recipe and a sentence explains an opening that cannot fit. Narrow pieces and the top triangles close with solid wall.
* **Pick side → Side and storey** offers a style, blank, glass, shop, gate or reset. Facing the nearest road takes priority for the entrance. The existing neighbour rules close occupied bays. A plinth continues below the wall down slopes. Short flights of steps lead up to the door.
* Guide, guide search question, What's new, function list, tour, PC check and saved-field inventory included. No new dependency. I looked at the linked references before drawing. The buildings and dimensions are invented. I did not access the commercial add-on or its materials.

## Measurements

Linux, Intel Xeon Platinum 8370C at 2.80 GHz, Blender 5.2.3 LTS Python module. Each row is one public example on clear ground, in the same order as the picture page. Run `python tools/block_pictures.py --measure` with the project Python. Milliseconds are medians of three repetitions after one warm-up per shape. Make includes the Outdoor build and view layer update. Change includes reading the saved shape, moving its first front 2.50 m out, replacing the mesh and updating the view. Neither time includes rendering or the user's mouse movement. The previous app lacked this operation.

Triangle counts are for the unpulled building at each drawing level, counting every placed piece. Outdoor uses Full. The last column is the cost of drawing the entire building at Close. All the film stills use Full, including the 5 m view.

| Building | Make ms | Change ms | Make during render ms | Change during render ms | Block | Light | Full | Close |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Office and low hall | 93 | 89 | 290 | 312 | 269 | 1971 | 6205 | 151553 |
| Harbour tower | 94 | 99 | 703 | 664 | 486 | 2546 | 12132 | 146690 |
| Corner house | 181 | 231 | 248 | 274 | 242 | 1791 | 13577 | 187949 |
| School | 201 | 353 | 142 | 191 | 308 | 1678 | 7282 | 93128 |
| Offices in front | 78 | 79 | 121 | 108 | 181 | 1305 | 3653 | 28935 |
| Passage | 123 | 114 | 102 | 137 | 374 | 1978 | 6240 | 127672 |
| Round corner | 59 | 74 | 195 | 434 | 226 | 1346 | 5484 | 182130 |
| Sloping roof | 26 | 43 | 239 | 102 | 48 | 408 | 982 | 11632 |
| Setbacks | 142 | 147 | 261 | 282 | 366 | 2800 | 14958 | 223091 |
| Gate lodge | 67 | 74 | 137 | 106 | 101 | 734 | 5510 | 60720 |
| Courtyard | 349 | 389 | 1589 | 1173 | 954 | 8420 | 72717 | 447867 |
| Warehouse | 53 | 55 | 313 | 332 | 114 | 716 | 2486 | 24712 |

The first pair of times was measured with the renderer stopped. Changes ranged from 43 to 389 ms. The second pair was measured while Cycles was rendering other examples. Tests were running in both cases. Eleven changes stayed under a second during rendering, including both houses. The four-wing hotel with the courtyard took 1.17 s. Hardware and other work on the PC affect these times.

## Local checks and limits

The 25 new tests passed across the geometry and Blender runs. The 78 existing compatibility, undo, site and building tests passed, with Blender deprecation warnings. The built guide passed the four selected checks for images, links, chapter coverage and finding the right section in the first three results.

* Blender 5.2.3 Python and the project's importer converted a new 12 × 8 × 6 m STEP box, then restored it. Other tests cover a reflected mesh, joined shells, a bridge, an unsupported tower, rotated roofs, a covered choice, pulling out a bay, steps, shop and gate limits, a nearby house, rejected input, save and reopen. A raised-pad test first left the new building 1.35 m above the ground. It now stands at 0 m after removal. A separate failing test caught trim against the high wall and now passes.
* The map tests use Workshop site buildings and terrain in Blender. They exercise replacement and the roof calculation without downloading a live map. The original source stays hidden for a mesh conversion. For a map replacement use Undo to restore the previous Workshop building. A new shape building is an independent object. It samples roads, ground and neighbours on creation and on its own edits. It does not refit the rest of the street when another object moves.
* The new tour stop and its Go check passed. The local PC check ran only `maker.shape_building` with the public test crane. The office pull took 0.22 s there. Guide search, the 29 function list tests and a build of the single-file guide passed. I checked the picture in the built page. The tooltip scan reported no missing tooltip and no weak one on the new controls.
* I exercised Draw and Pull with simulated mouse events in the installed Blender 4.3.2 graphical app under a virtual display. The test process omitted an unavailable 5.2 property option. This older build left the maker sidebar too narrow. The [controls picture](controls.jpg) shows the actual controls in a separate popup at a usable width. One early quit with the maker open crashed in 4.3.2. Closing the maker first and unregistering gave a clean exit on repeat. Blender 5.2.3 was available here as a Python module only. Check the actual maker width, mouse use and quitting with the window open on the target app.
* These are exterior film models. Openings fit complete upright rectangular areas. Small facets around a curve stay solid. The in-view drawing tool makes axis-aligned blocks, rounds one corner and can raise the back of a roof. Use a mesh for other outlines. Self-intersections and non-manifold input are outside the closed-block workflow. The stored building uses the Outdoor tools for edits. Changing the original STEP part does not update the copy.

## For the lead

Compare the examples with the [references](REF.md) independently, especially the covered passage, high and low roofs, and how the shop turns the corner. No independent picture review has taken place in this chat. The lead handles review and the queue. Every push used `[skip ci]`. No full run or merge. I left the running row on main untouched because the start message authorised the task branch only.
