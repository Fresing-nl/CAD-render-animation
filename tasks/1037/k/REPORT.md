# 1037k · Seasons for the whole place

[Pictures for the owner's OK](LOOK.md) · [Progress](PROGRESS.md) · [Photos, drawings and film](REF.md)

Built on `task/1037k-seasons` from `origin/lead/join-b` at `3c7e87b13`. At the start main lacked 1041f. I brought main at `3c63a3075` into this task branch at `6537583c0`. The only conflict was the task table. The project's row merge and shared-list checks settled it. I kept all pushes on the task branch, so the status row on main is unchanged.

The brief assigns GPT-6.3 Astra · High. This session identifies itself as GPT-6 based Codex and does not expose a picker label or effort setting. High was a reasonable request given the saved projects, shared plant meshes and the boundary with the far land.

## What to try

Make a place with trees and the far land. Change **Month** in **Real place** or beside **Real sun for this place**. Change **Day** there for the weeks in between. The sun can stay off. Use a rendered view. Open an older project, change the sun date and the existing place keeps its old look. Making the place again opts it in.

- One date drives the calendar. Latitude and ground elevation change the length of the growing season. South of the equator the seasons shift by six months. The old numeric month field remains readable in saved projects. The panel now uses the weather field directly.
- A generated ground channel distinguishes hard surfaces, grass, trees and crop plots. The brush clears the seasonal influence on a painted patch. The near ground and the distant picture share the edge sample and the same pattern for snow. The picture, road markings and photo credits stay in the project.
- A complete plant is grown once per variety and level of detail. The date selects leaves and petals on generated sources. The same stems and planting positions stay in place. Grass and reeds dry out, evergreen hedges retain foliage, and the ground under trees takes fallen leaf colour. For winter, nearby trees keep forked branches. A seasonal collection stays linked and empty when retired, ready for reuse after Undo.
- Generated roofs, branches and land use the slope and direction of the surface. Equator-facing slopes lose snow first. The carriageway has clearer tracks, grey slush and dirty edges. Ordinary visible inland water moves by up to 11.5 cm either side of its reference level, only in the picture. The survey, sea and engineered water profiles stay as made.
- The date update leaves user placements and paint data in place. A material shared with a separate user object checks the generated object's mark. Replayed edits to detailed objects are skipped. The guide, tooltip and What's new describe the change.

## What to look for

Three invented places made with the app's map tools and sample far land. The light, cameras and 21st day stay fixed. The lane has wheat, a hedge and a pond. The slope shows the later spring and contrasting firs. The farm shows the reversed calendar. The back field ends before the join, which crosses the middle of the two closer views.

An independent reviewer compared the renders twice with the photographs and tree film in [REF](REF.md). First came a dry road, pole-like winter trees, full autumn crowns, smooth crops and a green bank. I added wheel paths, kept nearby branches, thinned the leaves by variety and varied the rows and shallows. On the second pass the reviewer saw better branches, lighter spring foliage and clearer crop stages. The road still read as dry, the fields had regular stripes and the pond looked olive. I widened the slush, softened the tractor passes, varied them with the crop colour and cooled the pond. See the [road](look-0-road-1.jpg) and [water](look-0-far-1.jpg) after those changes.

**Limits.** The calendar estimates seasons without fetching a forecast. Buds show as sparse young leaves. Crop stages, fallen leaves and snow cover are surface effects. Individual stalks and drifts have no added height. Distant woods use a canopy colour and snow treatment. Some bare forks repeat. Crops follow one cereal calendar. The invented hills behind the lane are sample scenery. These examples do not predict a particular year or a local water level. A hand-painted ground patch and an independent object were checked. I did not try every way of copying or editing a generated plant or every combination of weather effects.

## Measurements and checks

Linux x86-64 cloud machine, Intel Xeon Platinum 8573C, four CPUs available under the quota, 16 GiB memory limit. Blender 5.2.3 Python module, Cycles on CPU. Other local tests and pictures were running at the same time. No client data or network requests to make the examples.

The benchmark asks for a 1,000 m square. Terrain tiles round this to 1,024 × 1,024 m, with 1,050,625 ground points, 39 buildings, 7 roads, 1,404 trees, 20 bushes, two rivers, a bridge, a tunnel and the far land. It uses the public 1035z example at 44° N. The two initial builds took 173.15 s and 135.09 s. The measured height gap at the boundary was 0 m in both.

Each [time in the chart](times.jpg) includes changing Month and updating the view layer. The initial Make and rendering time are separate.

| Fresh start | January | May | July | October | January again | July again |
|---|---:|---:|---:|---:|---:|---:|
| A, seconds | 0.429 | 1.149 | 0.281 | 0.632 | 0.171 | 0.203 |
| B, seconds | 0.836 | 0.615 | 0.097 | 0.855 | 0.166 | 0.357 |

All twelve changes were under ten seconds. Median 0.393 s, slowest 1.149 s. January and July differed from each other. Each month matched pixel for pixel on its return and in a new process. I checked the decoded RGB pixels of eight 640 × 360 pictures at three samples with a fixed seed. Blender changes time and memory metadata in the JPEG header. The benchmark checks brightness after an early trial with dim lighting.

- January RGB SHA-256 `8d4a2f7f0e1ededca1dd302fb3fe8a210e32e5e0a85f0e80367fa722c8e226a0`
- July RGB SHA-256 `b43701e55ee867c91e29ad6f70ecd71d685bd6b14f5e0899b3741d004012032b`

The 27 review JPEGs are 700 × 420 at five samples with denoising, 1,579,280 bytes altogether and 106,739 bytes at most each.

- Before wiring the calendar and paint protection, their tests failed. The first combined run also caught an undefined scene reference when restoring the weather. Fixed it in the restore path and reran the sun tests.
- The 84 checks covered the three new seasonal tests, `test_place_sun`, `test_place_far_scene`, `test_place_photo` and two cases from `test_joined_place`. In 1,232.26 s, 80 passed and four could not create the local test server in the sandbox. All four passed with loopback access in 488.89 s. The two joined-place checks exercise plant refill and the panel layout, and building a shape once per variant. This batch ran before the final road, pond and empty-collection refinements.
- After those refinements, 62 tests passed in 244.76 s across `test_place_seasons`, `test_place_seasons_scene`, `test_terrain` and `test_compat_fields`. The scene check saves and reopens a place, changes the month, compares leaf and water settings, retires an unused source collection and checks the old-project guard. The two batches overlap on the three season tests.
- Ran `tools/compat_fields.py --record` and marked the eight new keys as derived. No unclassified keys. The saved field names, enum numbers and defaults are unchanged.

In total 144 distinct cases passed across these batches and the separate panel test. The separate Make regression `tests/test_make_place.py::test_a_place_is_the_outdoor_tabs_own_pieces` failed on the second Make after deleting a house. `place_details.py` looked up the missing `r9` in the room list. This is the inherited failure assigned to 1041f round 3 by the brief. I left that code alone.

The guide built locally (38,602,592 bytes), including the new paragraph. I checked the panel layout through its Blender test. No desktop screenshot or Windows install check. The installed desktop Blender is 4.3. The 5.2.3 download and checksum returned HTTP 403 and xvfb-run is absent. A separate panel test passed in 25.62 s and verifies that the weather month is the only one offered even before fetching. No new window, popup or search row. All pushes carry `[skip ci]`. Zero full runs, no queue entry or merge into main. The pictures await the owner's OK.

## Repeat from the repository root

Use the project's Python environment. The first command makes the lane plus the road and boundary views. The next two make the hillside and farm. The last two build the kilometre square in separate processes and print the measurements and picture hashes.

```sh
python tasks/1037/k/pictures.py 0 /tmp/1037k
python tasks/1037/k/pictures.py 1 /tmp/1037k
python tasks/1037/k/pictures.py 2 /tmp/1037k
python tasks/1037/k/measure.py /tmp/1037k/a
python tasks/1037/k/measure.py /tmp/1037k/b
```
