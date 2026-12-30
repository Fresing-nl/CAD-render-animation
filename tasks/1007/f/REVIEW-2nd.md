# 1007f – A place from the map, all of it together (second AI, GPT-6, 30 Dec 2026)

**Verdict — faults. Hold for the lost-work and clearance fixes.** 0863c f3de48ce5, 0863d 9d21d357b, 1015a eda81465c, 0820c 9b691c157. Invented places only. 0863f excluded.

The task lists GPT-6.3 Astra · High. High fits the risk of lost edits and wrong heights. I can verify GPT-6 here, not the picker suffix or effort setting. I built none of these features. File paths below start in `fresing_render/` unless they name a task, test or tool.

## Faults

1. **Working during Make can silently undo a move.** Combined, `ops_real_place.set_up_test(scene, 200, far=True)`, then `ops_real_place.make(scene)` with nothing changed. While the worker runs, before it puts pieces down, move the first building 3 m east with `maker_site.move`. Its x went from −102.015 to −99.015. The replacement check now said “1 building”. Finish with `make_place.step`. The job said done, no question, x back at −102.015. The page explicitly says “You can go on in the main window meanwhile.” See 0863d `blender/ui_real_place.py:182–187`. `ops_real_place.py:358–373` checks once at the start. `make_place.py:475–489` deletes the old workshop without checking again. Compare the actual edits at both times, even if the user agreed to an earlier list of changes.
2. **Make it again discards a wall material without asking.** Combined Village, 180 m. Give every used material slot of wall w1 one new red material. `blender/maker_workshop.py:404–441` recognises it on the outside, top and inside. `ops_real_place.replaces` gives **[]**. Make at 300 m. The material went from two users to zero. Undo brought all three surfaces back. `core/place_fit.py:332–345` hashes the building settings but misses materials on the meshes. `blender/ops_real_place.py:351–373` then skips the question and `make_place._switch` removes the workshop. Inherited from 0863c. The protection during Rebuild all (`maker_far.py:149–154`) does not cover this route.
3. **Remove can target another garden.** In that same resize, pick garden 1 first. Its first corner was (−94.919, 24.867). After making the new square, with no second pick, `ops_extras.picked` returned a different garden 1 at (−164.407, 6.939). The panel says only “Garden” (`blender/ui_extras.py:25–36`). Remove acts on this new piece. `core/place_extras.py:305–315` starts numbering again. `blender/ops_extras.py:29–38,233–239` keeps the name in page state and looks it up on the new terrain. `ops_real_place.py:372–385` (1015a) leaves that choice in place. Undo checks the stored square but also leaves the piece name alone (lines 940–951).
4. **A road bridge leaves 1.15 m over the road below. No warning.** 1015a, `core/place_extras.py:524–546,550–570`, `core/extra_pieces.py:208–221`. Use `tests/test_place_extras.py:work(over)` with these changes. Square 260 m. Run secondary “Under” from (−150, 0) to (150, 0). Run the tertiary street north on x = 0 from −150 to +150, with the bridge between −60 and +60. Ground in metres is 0 for |y| ≤ 6, rises 0.9 per metre to 5.4 at |y| = 12, then level. The app checks height with piers, then discards every pier close to the high ground. This leaves 120 m unsupported (its own limit is 90), so the deck grows to 4.286 m deep **after** the clearance check. I intersected the drawn faces at (0, 0). Road z = 0.005 m, underside 1.1506 m. Required gap 4.2 m. The branch’s own `extra_faults.faults` reports “bridge 1 stands in Under at (2.75, -3.0, 1.15)”.
5. **Change can close a good crossing too.** On the ordinary 60 m `over` fixture, Change… → Deck depth 5 m. The setting passes the piece check. At the middle the gap between the same two surfaces falls from 4.431 m to 0.431 m. `blender/ops_extras.py:207–212` passes the new depth to `maker_extras.py:493–511`, which checks its range and refreshes the ground. It never tests the way under it. Check the final mesh after either route, or refuse the change.
6. **The jetty in Port stops short of the quay.** Use `tests/test_place_extras.py:place("port")`. At x = −160 the front of quay 1 runs through y ≈ −122.92. The jetty starts at −124.00, over bed at z = −17.24. Across that metre of water the plank top (−4.897) is also 0.70 m below the quay (−4.197). Look across it from the side. The input line already falls short (`tools/make_test_places.py:227`). `core/place_extras.py:706–740` stays within that line and picks the height before the adjacent wall is applied. There is no landing or warning.
7. **Farmland loses its marked bridge without a reason on screen.** Run 1015a `tests/test_place_extras.py:place("farmland")`. North Lane is marked bridge=yes, layer 1 over Straight Cut (`tools/make_test_places.py:379–381`). At (42, 330) the road is a bare strip at +0.558 m, water +0.087, bed −2.913. There is no deck, rail or pier, no entry in the list of skipped bridges. Change only the canal width from 14 m to 21 m in the input. Bridge 1 with two piers appears. `core/real_place.py:44,884–891,945–949` counts rivers from 20 m up for this test. This is the old short-span rule, applied even to an explicit bridge (`real_place.py:741–750,808–811`). The road itself crosses. Its top is only 0.47 m over the water, less than the 0.7 m clear under a bridge in `place_extras.py:28`. The mark is lost before `core/place_extras.py:367–370` gets it.

## Joining the work

- **Test basis.** I used temporary snapshots. 1015a starts at the older common base 4407de191. Bringing 0863c into it gave conflicts in the task text and tour dump, none in the running Python. For all four, I joined 0863d and 0820c, then brought in 1015a. I kept both sets of Python calls and definitions in memory on import. The optional asset scan still read conflict markers on disk (`core/tour_files.py:72`). I used the built-in looks. This checks the running paths below, not a finished merge of the UI, tours, lists and tests.

- **Keep both choices.** Run `git merge-tree --write-tree 9d21d357b eda81465c`. At `blender/make_place.py` 103–104 (0863d) against 102 (1015a), taking the first side silently switches gardens **on** even when unticked (`core/place_fit.py:174` defaults to True). Taking the second skips the far land. The gardens argument and the following far call are both needed. Try Village with gardens off and far land on. Keep both page rows too (`ui_real_place.py:58`), both tour shots, functions and PC checks. There are 13 conflicting files including the guide, lists, brief and UI test. 0863d with 0820c alone conflicts only in TASKS.md.

- **Make misses the faster buildings without a conflict.** The 700 m Village had 301 buildings and 2,087 scene objects both on 0863c and with 0820c. In the combined 250 m Village I counted 57 buildings, 346 workshop objects, zero joined. Rebuild all reduced them to 57 objects, all joined. `core/place_fit.py:239–243` supplies simple parts and `blender/make_place.py` (0863d, line 418) puts each down directly. This bypasses `maker_workshop.py:595–611`. A single move still left 346 because `maker_far.py:137–157` keeps existing unjoined rooms apart. The published speed-up on separate halls cannot be assumed on a map.

## Make again, Undo and travel

- **Cancel worked during placement.** After the 200 → 300 m repeat of fault 3, start another Make. Cancel when a temporary scene first holds garden pieces (69% here). All 108 original pieces remained, no builder scene remained and the change list was empty.

- Combined 250 m Village with invented hills. Move the first house 3 m east and remove the first garden. Both appeared in the replacement warning. Make again with Gardens off left zero gardens and kept the horizon. Blender Undo restored the edited 50 gardens (157,246 vertices), Redo removed them, Undo restored them. I set undo points myself in background Blender. Save, reopen and a fresh process opening just a relocated copy offline all kept the edits, credit and far land. Packed 2,048 × 1,024 image, maximum edge gap 0 m. The inputs here were invented in memory.
- A failed Save As (use an existing file as the parent folder) temporarily emptied all 50 meshes. Running the terrain safety timer `maker_terrain.refill_empty` restored all 157,246 vertices. Reopening the good save did too. Taking the terrain away removed the pieces and far land together. The workshop stayed separately editable.

## What is in the pictures (1015a)

- **Straight patches on the pale strip.** Open `tasks/1015_page/a/quay-after.jpg` at full size and follow the pale top beside the yellow kerb. `core/area_shapes.py:364–373` gives the long top face the slot **cope**. `blender/maker_extras.py:267–273` sends that to the road kerbstone look. `blender/maker_roads.py:343–369` takes the red channel of a world-position Voronoi colour at scale 1, mixes in two noises, then maps it to 62–122% brightness. The jumps at cell boundaries survive both mixes. These are colour changes within one face. The darker apron inland is a different surface.
- **Heap at the end, already noted by 1015a.** The input has no sand pile. In `tools/make_test_places.py:219–225,412–413` the land jumps 4.2 m at y = −110 m, while the waterline turns at −120 and goes up to +60 and +130. The quay builder samples behind the wall, splits runs by height and gives each a level top (`core/place_extras.py:906–955`). At an open end the bed rises back to that top over twice the depth and wraps round the end (`core/area_pieces.py:447,487–489,529–557`). At the join near (−90, −109.5), quay 1 ends at z = −4.197 and quay 2 starts at +0.002. At (−89, −117) I measured ground **2.15 m over** the sea. Take out just quay 2 and the same point is **2.05 m under**. This isolates the raised end bank.

- **Smaller point, camera comparison.** `tasks/1015_page/a/index.html:24–31`. The four before/after pairs match within each pair. The close views replace 0863c’s eye views. Compare `gardens-before.jpg` (looking down the backs of the houses) with `tasks/0863c/village_eye.jpg` (across grass towards the crane), or `quay-before.jpg` with `harbour_eye.jpg`. Keep the close views, but the owner cannot compare those two old viewpoints directly as requested in `tasks/1015-a-real-place-looks-lived-in.md:28`. The separate tunnel picture does not show Industrial’s path.

## Credits

- **Visible pieces can get no credit, empty ones can keep it.** In combined Village, switch off rendering on the direct objects of the three collections in `make_place._parts`. Leave their children on. 51 garden objects and four far objects still had rendering on, yet `MP.credit` returned an empty list. Conversely remove terrain and workshop. The four remaining plant meshes had zero vertices and the map credit stayed. `blender/make_place.py:740–751` (0863d) only asks about direct objects, including empty ones, before looking at the far land. `maker_scatter.py:1057–1062` deliberately empties those meshes. The same list feeds the stamp and web page.

- **A project note can crowd out the satellite credit even with these four branches alone.** In 0863d repeat `tests/test_place_far_scene.py:154–162` with the user's own line first, as `blender/make_place.py:847–859` does. I used “Project review 2026” followed by three spaces, nine times. Render the resulting stamp at 1920 × 1080 in Blender 5.2.3, Cycles, one sample. The PNG ends at “Land cover and satellite photo: © ESA WorldCover project”. The whole Sentinel attribution and consortium are lost. I read the rendered letters. The plain 410-byte and a 506-byte control both drew to “consortium”. The 606-byte case fits the field. `note` (757–767) drops URLs once, with no second check on the combined length. Use this as a project-note case for the shared stamp fix in the 0863f review.
- The 3D page helper (`blender/web3d.py:2701`, `core/web3d_env.py:908–928`) returned a linked map credit and all four other links under “more sources”. Quick Look passes the sources separately (`blender/quick_look.py:425–427`). The stamp failure above was seen in a Cycles still.

## Six places, five ways

I made all 30 in Blender 5.2.3 on Linux. Each column gives scene objects after Make, before taking out the terrain and workshop and moving on. Use `tools/make_test_places.make_place(name)` with its 1 m grid, `make_place.make_now` and the matching square. Each branch column includes 0863c. For 0863d and All I used `core.place_far.Invented()` (hills behind every map, not a reconstruction of that coast). All 30 started with an empty change list. The notes still matter.

| Square, side | 0863c | +0863d | +1015a | +0820c | All | Far triangles | In the combined place |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Village 700 m | 2,087 | 2,089 | 2,361 | 2,087 | 2,363 | 125,594 | 301 houses, 273 gardens, 1 barrier |
| Port 900 m | 431 | 435 | 438 | 431 | 442 | 127,928 | 6 quays, jetty short of wall |
| Industrial 900 m | 529 | 531 | 533 | 529 | 535 | 127,928 | 1 bridge, 1 quay, 2 fences, path tunnel left open |
| River 900 m | 1,554 | 1,556 | 1,732 | 1,554 | 1,734 | 128,080 | 1 bridge, 177 gardens |
| Coast 900 m | 612 | 616 | 647 | 612 | 651 | 127,928 | 34 gardens and a jetty |
| Farmland 1,000 m | 422 | 424 | 429 | 422 | 431 | 128,104 | 2 gardens, 5 barriers, no bridge |

The new piece counts matched 1015a alone. The triangle counts matched 0863d alone. The map credit stayed after all 30 removals, including on 0863c alone. See Credits above for the empty objects.

## Time and memory with all four

Linux, AMD EPYC 9V74, four CPUs available, 16 GiB. Separate processes. Make through the final scene update, after reading the invented map, no download or render. `tools/make_test_places.big(kind, side)`, default seed 9, `real_place.make`, 1 m grid, default gardens and invented far land. Peak resident memory is for the whole Blender process.

| Square | Result | Elapsed building | Whole process CPU | Peak MiB |
| --- | --- | ---: | ---: | ---: |
| 1 km² country | 15 rivers, 0 houses | 96.9 s | 114 s | 1,317 |
| 1 km² dense town | 1,150 buildings, 653 gardens, 8,064 objects | ≈861 s | 688 s | 3,465 |
| 4 km² country | 128 buildings, 54 gardens, 7,418 trees | ≈514 s | 407 s | 5,328 |

- At 4 km² the app warned about size and two buildings reaching into a street. It put down 768 workshop objects, none joined. The longest single step in `make_place.TIMES` (0863d `blender/make_place.py:202–235,534`) was 22.6 s in “Sky, sea and cameras” (6.6 s in 1 km² country). These are measured background steps, not timings of mouse or keyboard response.
- Several jobs shared the CPUs. I subtracted only the pauses I made to stay within memory. Town recorded 1,535.4 s including ≈674 s paused. The large country run recorded 1,275.3 s including ≈761 s paused during extras. CPU seconds from Linux include startup and teardown but exclude suspension. For country alone I also timed CPU inside Make (77.6 s and 364.5 s). The two country maps have quite different contents. These numbers do not give a speed ratio between branches.
- For comparison only, 1015a’s report measured 1 km² dense town without/with gardens at 58.2/70.6 s and 3.60/3.78 GB on its machine. That met 1.3× there. No controlled proof of that limit for all four together.

## Done when, line by line

- **0863c, 1–3** — location, consent, fetching and preview are the baseline. The six runs start at the stored map. **4–5** — native editable pieces and Undo worked in the cases above. Coast used invented heights. **6** — guesses and the omitted path tunnel were named, North Lane was missed. **7** — machine placement unchanged, not exercised. **8–9** — the credit and replacement guarantees fail above.
- **0863d, 1–2** — the stored edge joined exactly in the moved Village. The combined test `test_place_far_scene.py::test_an_older_place_gets_it_with_one_button_and_only_what_is_missing` passed against a local invented server. It checked the separate photo question, only the missing files, the credit changing with the photo and an offline rebuild of the horizon. Credit failures above. **3–4** — the edge followed a 4 m terrain edit. The land, woods, trees and houses resisted selection, cast no near shadows and stayed out of the parts list. Water and haze were not checked in motion. **5** — removal and offline reload worked. **6** — triangle cap met in the six runs. The branch reports ≤2.4 MB heights and +4.9% CPU view time. **7–8** — boundary tests and pictures are covered in its report. I did not repeat the whole set or give picture approval.
- **1015a, 1–3** — bridge and quay failures above. Industrial named the missing tunnel as allowed. **4–5** — fences present, garden guesses named and the tick worked, no gardens in Port or Industrial. **6** — edits recorded but selection can point elsewhere. **7** — adding a waterfall and changing it to a rapid both counted as edits (`make_place.py:577–584`). **8** — see measurements. The final span case escaped the published checks. Eye views above.
- **0820c, 1–4** — report has a named CPU setup, before/after table, lamp comparison and Heavy check. It covers the turn and inside-speed aims and explains its misses. The map path bypasses grouping. I found no extra feature to remove. No private customer content seen in the inspected changes or pictures.

**Four targeted tests passed together** (285 warnings). In `tests/test_place_far_scene.py`, the older-place test above, `test_its_edge_follows_the_ground` and `test_it_stands_with_the_place_and_nobody_can_pick_it`. In `tests/test_maker_extras.py`, `test_a_waterfall_or_rapid_of_the_users_own_is_named_before_the_place_is_made_again`.

## What I could not prove

- A relocated file in another Blender process tests portability of the built scene. A second physical PC, Windows paths, a different GPU, and an offline remake from a real project's source folder remain unverified.
- I could not check live services, tides, the owner’s machine or interactive timing. I did not produce a full movie, 3D bundle or delivery archive. I checked the supplied images, measured geometry and rendered stamps. I did not render each of the 30 builds. No full test suite, CI, queue action or owner approval.

## Fix rows

| Where | Title | Files (with matching tests) | Size |
| --- | --- | --- | --- |
| 0863c | Check for new edits before replacing a running scene | `ops_real_place.py`, `make_place.py` | M |
| 0863c + 0820c | Count hand-applied materials before Make again | `maker_workshop.py`, `make_place.py`, `place_fit.py` | M |
| 1015a | Clear the picked piece on a new place and on Undo of a replacement | `ops_real_place.py`, `ops_extras.py` | S |
| 1015a | Check the last span and actual clearance after pier removal and Change | `place_extras.py`, `extra_pieces.py`, `maker_extras.py` | L |
| 1015a + 0863c | Carry marked crossings over small waterways through to the bridge check | `real_place.py`, `place_extras.py` | M |
| 1015a | Join the jetty to the finished quay or flag the gap | `place_extras.py`, `make_test_places.py` | M |
| 0863c + 0863d | Credit drawn children and far land, ignore empty plant meshes | `make_place.py`, `place_far.py` | S |
| 0863d | Reserve room for sources when the user has a stamp note | `make_place.py`, `test_place_far_scene.py` | M |
| 1015a | Keep the concrete grain continuous across the cope | `maker_extras.py`, `maker_roads.py` | S |
| 1015a | Treat adjoining wall ends together and match the test bank to the water | `area_pieces.py`, `place_extras.py`, `make_test_places.py` | M |
| 0820c + 0863c | Use the same building grouping on Make and Rebuild all | `make_place.py`, `maker_workshop.py`, `maker_far.py` | L |
| 0863d + 1015a | Exercise all four Gardens × Far land choices after merging | `make_place.py`, `ui_real_place.py`, `test_make_place.py`, tours and PC checks | M |
| 1015a | Add the two original eye views to the comparison | `tasks/1015_page/a/` | S |
