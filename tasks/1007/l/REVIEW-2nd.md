# 1007l – The generated world together

Second AI · 30 Dec 2026 · findings only · local detached main `43b7ed3e0`. No GitHub run.

**Verdict — stop for a lost edit.** Before 1020f, separate the two records both called `pieces`. Before 1021b, check the final geometry after the AI says a change was made. These are local results with the conflict choices below. File lines in findings refer to the combined copy. Paths start under `fresing_render/`.

## Faults in order of harm

1. **Make it again silently resets a garden height.** In Blender 5.2.3 make `ops_real_place.test_kept(160)` with gardens, NL, default plants. Change garden 1's hedge from 1.42 to 1.72 m with `maker_extras.change`. Read it back, press Make it again once. No warning, job done, **1.42 m**. Start another Make and change it to 2.02 m while building. No wait at handover, again 1.42. At `core/place_fit.py:340–345,379–382` 1015a stores the garden settings under pieces. At `blender/place_changes.py:121–132,147–165` 1025 replaces that whole entry with Blender flags and material assignments. Same name, same transform and same materials hide the changed shape. Both approval checks (`blender/ops_real_place.py:418–420`, `blender/make_place.py:464–470,682–690`) miss it. In reverse, a moved wall or painted face can count as a garden. Keep the stamp settings and object rows separately, including across save and Undo. An older settings-only entry contains integers where 1025 expects lists. Guard that read too. I did not open an older file.
2. **An accepted removal can say done and draw the hedge again.** Make a 100 m empty map, one way from (−18,10) to (18,10), barrier=hedge. Catalogue it, accept a WorldSession world_take_away card for fence/w1, lay, write, then place_fit.work_out. Row 1 is laid, gone count 1, waits empty. The result still has the full 36 m mesh hedge 1. `core/world_draw.py:415–425` clears scrub. `core/real_place.py:1209–1211` has saved the line and `core/place_extras.py:1067–1092` builds it without the deletion. Control barrier=fence correctly reports a wait. Carry the map id through clipping, suppress all its spans and count success after fitting.
3. **A hand marking can beat the AI but lose to the country pass.** Make a 7 m residential street from (−152,0) to (152,0) at 52.37 N, 4.90 E. From no marking set a hand row to centre. Ask world_set_street for edges. It correctly refuses. Write gives centre. After work_out the street says none. `core/world_draw.py:248–271` writes before `core/place_crossings.py:278–281` assigns the defaults at `core/road_look.py:933–945`. Two Dutch cycle lanes deliberately cancel that line below 9 m. Resolve this before accepting, or explain why the hand choice must wait. A second catalogue otherwise risks treating an automatic change as the user's.
4. **Street furniture misses the actual pavement by up to 2.54 m.** On the hill village below, take after rows 1–19. I intersected a vertical through each base with that road's returned ribbon quads split into triangles. Signed base minus mesh height in metres, in order, was +0.719, +1.356, +0.473, +0.831, −0.554, +0.646, −1.892, −1.112, −0.445, +0.483, +0.863, −1.282, −2.541, −1.870, +0.630, +0.488, +0.487, +0.299, +0.960. All 19 are real at the supplied positions. Worst is Long Street/lamp/1/16 at (133,32). `core/place_street.py:607,679–694` uses the road section. `core/roads.py:1933–1938` draws on the final terrain including other stamps. Use the finished support under the foot. The check at `core/world_check.py:506–522` compares with ground, so its deltas differ a little.
5. **The orchard gets two trunks 11 cm apart.** Village after 1, hill after 20. Compare land/way/343/fruit_tree/0/-8 at (231.813,299.997) with woods/231.871/300.085. Separation 0.106 m, both check radii 0.12 m. The patch from `core/real_place.py:1204–1236` survives the final scatter update at `core/place_fit.py:226–238`. The fruit row at `core/place_land.py:344–364` checks occupied ground, missing these individual trunks. Give mapped singles priority, replace the generic orchard scatter inside the detailed rows. This is a clash of planned and existing trees, before a second tree mesh is drawn.
6. **The check's answer cannot go straight to the AI.** Pass the hill's wc.check list through WorldSession's documented check callback. JSON encoding the returned world_check answer raises “Object of type Finding is not JSON serializable”. Even after conversion, world_piece refuses both Church Lane/bollard/1/4 and the matching-roof row's building/05266bffa49452a1962f. `core/world_tools.py:198–205,276,358,402–408` passes the records through. `core/world_check.py:167–235` uses coordinate keys or planner ids. `core/world_names.py:769–789` uses map pieces. Send plain fields and a lookup to editable ids, including one-to-many cases. Keep an uneditable witness explicitly read-only.

## Again, larger, moved and back

Same Blender village, 57 buildings and 51 garden pieces. I compared the standing terrain and Workshop against a clean catalogue, using the same parsed map. No initial difference. Remove garden 1, move the first building 2 m east, change Long Street from none to edge lines, assign a new red material to face 0 of the first ground tile. Accept a separate 1021a card to change building/w45 from yellow to red brick. I used the actual local tools and accepted their proposals. No model or online service was called.

| Edit | 1025 question | 1021a hand comparison |
|---|---|---|
| Remove garden | One missing piece | No row and no note |
| Move w29 | One building, piece count now two although only one garden went | Outline note, no move row |
| Change lines | One street, crossing or water | Hand street/w1 markings=edges |
| Ground face | One ground colour, piece count now three | No row or note |
| Accept card | No change to the live scene just by accepting | AI building/w45 walls=brick red, row 2 |

Saved and reopened the edited blend. Same warning, 50 gardens, same one hand row and outline note. For each trial I let Make ask, explicitly agreed, then used Blender Undo. Each replacement finished clean and each Undo returned the four warning groups, 50 gardens, 57 buildings, street row and outline note.

| Requested square | New gardens / buildings | Separate layer replay on fresh Place, book with known names and Layer.from_data |
|---|---|---|
| Again 160 m | 51 / 57 | Both rows laid and written |
| Larger 290 m | 108 / 124 | Both laid and written |
| 160 m, centre 40 m east | 49 / 56 | Street written, w45 absent and set aside |

**Who wins today.** The live question protects detectable edits until explicit replacement. It cannot replay them. Hand rows cover AI choices in the layer. `core/world_edits.py:961–1000` compares catalogue fields and building outlines. Ground face colours and generated gardens have no such fields. The edit run and book were held separately for replay. The app does not yet save this layer into the blend or feed it to Make. At `blender/make_place.py:109` the job passes its maker straight to fitting. Preserve the old place and layer as a pair through acceptance, cancellation and Undo. Never treat a successful layer replay as permission to discard unrepresented edits.


**Train warning.** Choosing one side wholesale loses either the caption timing for a film in pieces or the source credit for a real place. Repeat with a detached copy of that main and merge 0863c `f3de48ce5` first. The following lines refer to the first conflict marker in the unmerged file.

| Incoming | File and line | Keep and check |
|---|---|---|
| 0863c | `fresing_render/core/brand.py:287` | Keep both defaults, `caption_first=1` and `credit=()`. A resumed piece must use its original frame and a real-place quick look must still name its sources. |
| 0863c | `docs/COMPANY-USE.md:150` and `fresing_render/licenses/COMPANY-USE.md:150` | Take row 12 from 0863c including both Dutch services, row 13 from main including the resumed frames and checksums. Keep the two notices identical. |
| 0863c | `TASKS.md:889,909,1096` | Let the train settle by task number. Preserve newer unrelated statuses and move the landed task only once. |

## The remaining clashes, in train order

Paths below omit `fresing_render/` for the app. Repeat with `git merge --no-ff --no-commit` one tip at a time in the detached copy, settling locally before taking the next. These are marker lines **at that step**. Lines shift with earlier choices. For reproducibility I kept the current side of conflicting lists, docs and test data for the local probes. Those are **not** the recommended train choices. Use the rows below. Only the findings file travels to main.

| Incoming tip | File and line | What must survive |
|---|---|---|
| 0863d `9d21d357b` | Both COMPANY-USE copies 151 | Extend row 12 with the optional far tiles and satellite host. Keep main's 13 throughout. |
| 0906c `814352e73` | Both notices 151, `core/place_store.py:37,50,121,343,401,889` | Add ProRail to the notice, imports, file matcher, sources, estimates, request selection and kept data. Keep far data. Only map, heights and cover are basic. A far request must carry the rails choice through recursion. A missing optional server must never send an own-server user to a public one. |
| 0906c | `blender/place_fetch.py:42,73,420,459` | Union imports, server names and progress weights. Rail failure leaves the map tracks, far failure leaves the near place. Keep the two retry routes distinct. |
| 0850b `6b7e11d9b` | `__init__.py:352,579` | Register and unregister both rails and falls views once. |
| 1025 `50f252b7f`, 1020j `b6db18e4f` | Only task rows for 1025. 1020j also `docs/guide/100-scene/097-real-place.md:45` | Keep the question before replacement and the explanation of narrow spans and guessed heights. |
| 0863f `119581617` | Both notices 151, `core/place_store.py:37,50,150,175,375,437,990,1063,1155` | Keep both source families and their credits, JPG as well as ZIP and compressed JSON, all optional items out of required keys, estimates, reading, coast notes and skipping unused credits. **Two meanings of _dutch** at 437. Rail tests any of nine points. Fine ground, roofs and local photo need the whole square and size check. Keep separate decisions. Carry air and rails through the far call. |
| 0863f | `blender/place_fetch.py:42,65,79,434,458,477,495,823` | Keep both size limits, names, weights, no-track and already-fetched coast skips, both paged readers and old-good-data fallback. Rail takes job and share, the whole-file dispatch also passes a key. Match the call to the reader. Include rail in the failure words. |
| 0863f | `core/place_nl.py:950,960`, `core/real_place.py:1284,1295` | Forward all options through the coast call. Pass ProRail to the maker and set roofs and close roads before its stages. The same dyke must support a track, a measured roof and a road following the slope. |
| 0863f | `blender/make_place.py:180,190,613`, `blender/ops_real_place.py:425` | Retain approved state, far data and near photo on one job. Save bounds, fresh stamp and roof count. Apply or clear the last photo and preserve credit. |
| 1015a `586a43343` | `blender/make_place.py:58,681`, `ops_real_place.py:512`, `web3d_around.py:88` in the same folder | Capture gardens with the approval. Keep falls inside the stamp passed to 1025, with separate keys for extras and object records. After success refresh the photo choice and clear the selected piece. Export both falls and extras. |
| 0906b `6680103fe` | `blender/make_place.py:411,627,694`, `core/place_fit.py:309,389` | Draw both extras and railway in the waiting scene. Include rail summary and track fingerprint with the earlier record. Report rail omissions plus actual extras notes, suppress the obsolete “bridges come later”. Compare all four of tracks, falls, extras and parts. |
| 0906b | `blender/ops_real_place.py:190,429,586`, `ui_real_place.py:88,114,218` | One source list for estimate, consent and fetch. Neither side alone requests both photos and tracks. Use the rail-aware make with coast level, far, near and approval arguments. Retain both ticks and both test options. |
| 0906b | `core/functions/scene.py:278`, `pccheck/lines/scene.py:3498`, `tools/ui_test_real_place.py:13,588` | Keep pieces, far and rails, both checks and both example sequences. Recount checks after combining, neither 34 nor 27 alone covers both. |
| 1021a `ab603d89d`, 1020a `fd4dd76d1`, b `17beecddf`, c `b5b4c9362`, d `a69f89dbd` | No further app conflicts. c and d each hit `tasks/1020-the-generated-world-made-really-well.md:147` | Append all three planner reports. A clean merge does not connect the planners or AI to the page. |

**Shared files** (same order). Settle TASKS by row as above. Remaining marker starts were d 889, 0906c 849, 0850b 889/908/1085/1137, 1025 905/966, j 907/1098, 0863f and 1015a each 905, 0906b 849/910, 1021a 905/956/1086, 1020a and c each 889/910/1096/1126, b 905. At guide 41 for 1015a then 0906b keep Dutch detail, editable pieces and railway sections. At `tests/place_server.py:61,104,260` keep both fake services, URLs and routes. At `tests/test_place_fetch.py:746,790,805` distinguish whole-country from border cases and keep both failure suites. At `tests/test_make_place.py:474` keep both the grass clearance and the whole source credit checks.

Under `tests/data/` combine `guide_questions.json:492` (Dutch and gardens) and `compat/fields.json:23361,9296` (photo, extras and rail fields). Regenerate references from the union. `tour_dump_0585d3.json` hits 300 hunks at 2778–10388 with 0850b and 307 at 2789–16510 with 0906b, including stop ids and indices. `functions_dump.json:8660,8704` needs far and rail. `pccheck_dump_0585d1.json:6817,6829,6838,8988,9657,10330,10470,11201` needs falls, far and rail lines plus their indices.

## Eight places, every check row

Repeat from `tools/make_test_places.py` with build, data and ground, 44° N 30° W. Village 700 m, port, industrial, river and coast 900 m, farmland 1,000 m. Dock is port plus two rail sidings at y 157 and 163, x −470, −240, 0, 470, and a siding through (−240,163), (−195,163), (−165,180), (−140,200). Hill is village on z = 60 + 0.10y + 14 sin(x/65) cos(y/80). One metre grid, local metres east and north. The actual widths are 768 and 1,024 m on whole tiles (`core/real_place.py:164–170`).

Make from mapdata.read with heights, NL, grass, rails, place_rails.ready at 0.15, place_region.for_place, catalogue and place_fit.work_out with gardens. B is world_check.inspect on Ready, seed 17. Feed the original map bytes to place_street.build (Usual, 14 h, seed 7), parsed map to place_land.build (June, seed 1), both with fitted water. A repeats inspect with world_check.planned on both lists together. I repeated with empty layer lay/write, default region for NL and the Invented far source. All eight gave identical plans and check rows. Far made 125,594–128,080 triangles per place. No photo in that source.

| Place | Fitted extras / tracks | Base check pieces | Street / land rows → extra solids checked | B → A findings | 200 m sightings B → A |
|---|---:|---:|---:|---:|---:|
| Village | 273 / 0 | 6,628 | 486 / 365 → 841 | 9 → 3 | 649 → 2,767 |
| Port | 7 / 2 | 31 | 699 / 1 → 697 | 13 → 33 | 100 → 4,854 |
| Industrial | 4 / 2 | 587 | 670 / 61 → 670 | 17 → 20 | 298 → 2,879 |
| River | 178 / 0 | 5,207 | 189 / 55 → 213 | 12 → 9 | 528 → 1,213 |
| Coast | 35 / 0 | 2,823 | 91 / 38 → 91 | 2 → 1 | 294 → 978 |
| Farmland | 8 / 0 | 1,092 | 19 / 281 → 71 | 0 → 0 | 3 → 52 |
| Dock | 7 / 5 | 31 | 678 / 1 → 676 | 13 → 29 | 99 → 4,968 |
| Hill | 273 / 0 | 6,528 | 486 / 365 → 841 | 10 → 22 | 542 → 2,383 |

All 800 pairs of sample eyes and directions matched. Sightings sum street counts over 100 eyes per pass, including repeat sightings. Each range below covers successive returned rows, one-based. Edge lengths in m, roof, colour and spacing runs in pieces. For each low-count eye I give its 200 m count in order. **Every one** saw zero within 10 m and at most two within 50 m. The thresholds are guesses (`core/world_check.py:814–825,939–945`). No low-count rows remained.

| Place | B, 76 rows | A, 117 rows |
|---|---|---|
| Village | 1 six roofs at (−28,−85). 2–9 low 9/3/0/5/4/0/7/6 | 1 double tree above. 2 Hill Road cars 13.2 m apart. 3 same roofs |
| Port | 1–6 edges 299.2/267.3/182.1/166.9/277.7/227.8. 7 bare concrete (−356,260). 8–13 low 1/0/2/3/0/0 | 1–19 car pairs. 20–31 spacing 8/12/9/6/6/12/10/6/6/6/6/6. 32 edge 75.5 at (−196,171). 33 bare (302,262) |
| Industrial | 1–8 edges 224.7/115.9/48.9/69.8/209.8/135.7/219.7/108.9. 9 asphalt (202,143), 10 concrete (337,29). 11–17 low 2/8/4/4/0/6/4 | 1–9 car pairs, 10 vans. 11–15 spacing 6/6/6/6/11. 16–18 edges 43.5/40.2/44.0. 19 same asphalt. 20 concrete (83,35) |
| River | 1,3–5,7 roofs 7/6/9/7/6. 2,6 colours 6/8. 8–9 edges 52/55.4. 10–12 low 5/6/9 | 1–2 car pairs 6.6 and 19.8 m apart. 3–9 exactly B1–7, including the same six at (392,272) flagged for both colour and roof |
| Coast | 1 edge 73.5. 2 low 3 | 1 car pair 6.6 m apart |
| Farmland | None | None. Only 71 solids from 300 rows. Five ditch requests alone need an applied-ground check |
| Dock | 1–6 edges 182.1/166.9/267.3/227.8/299.2/277.7. 7 bare (−364,260). 8–13 low 2/3/0/0/1/0 | 1–18 car pairs. 19–27 spacing 12/9/6/6/10/6/6/6/6. 28 same 75.5 m as port. 29 bare (296,262) |
| Hill | 1 same six roofs. 2–10 low 7/3/0/2/4/9/0/4/5 | 1–19 see signed measurements above, 12 high and 7 low. 20–22 as village A1–3 |

**How I would act on those rows.** Fix the 21 physical rows first, including the orchard repeated on both terrains. For the other 96, the matching cars and van pairs are visible repeats by model, colour, size and turn, 6.6–39.6 m apart. Change the mix before moving a single parked car. All 26 spacing runs are cars, typically at a 6.6 m pitch. A proper marked row should be straight. Keep where bays demand it. Check the roof and colour runs against the terrace as a whole. Edge rows measure the longest uninterrupted strip on each road. Bare points mark a free patch of at least 625 m², sometimes a different patch after adding objects. Keep turning space open. See `core/world_check.py:619–745`. A higher A count alone is no reason to switch the planners off.

**Who expects whom.** Dock's 5 tracks and 6 quays leave the same 31 base pieces as port. `core/world_check.py:167–270` reads workshop, streets, equipped junctions, yards and selected plants. It never walks the rail network or the list of garden, quay and bridge meshes. The street planner leaves space for existing work including rail and access (`core/place_street.py:245–293`). Land takes masks (`core/place_land.py:179–190`). Neither reservation makes a solid in the check. Conversely a gate can split a single request into several solids. Paint, marks, scatter, car parks, ditches, bays and give/stop lines are skipped. The bare asphalt is therefore still a prompt even with a car park plan. The two positive double claims were the orchard trunks and the hedge restored by extras. No evidence that every coincident plan is drawn twice. 1020f still has to apply the plans and check the result, including the access to a door after drawing the fence.

## Names, counts, heights and units for the join

**No direct name matches.** Across the eight runs above I tried every one of 22,927 base names and 4,100 added solid names as keys in its own 1021a book. Zero hits in each set. All terrain stamp ids were unique within each run. One street can have several ways and one way several fitted streets. Industrial even has both street/w8 and street/w8@-295,10. Keep the map way plus span, fitted stamp, checker witness and layer id linked at build time (`core/world_names.py:567–627,830–913`). An object label, room id, counter or rounded coordinate alone won't follow a moved square.

**The number depends on the stage.** Village had 12 crossing candidates, Blender named 10 crossings. Its 273 fitted extras include 272 gardens. Never report that there are 273 gardens or use 6,628 checked pieces as a count of things a user can edit. Even with an empty layer the original book said centre where the finished road said none on four streets each in village and hill, two each in port and dock and three in industrial. Recompare after automatic fitting before recording any hand changes.

**Road and railway disagree with the profile.** Repeat with the 304 m street above at each centre, parallel untagged main rail at y = 40, no country override. Read place_region.for_place, the worked track and the fitted Road.drive. Each street stayed 7.00 m with a 0.12 m kerb.

| Centre, degrees | 1020d side and main type | Fitted side and gauge |
|---|---|---|
| Dublin 53.35, −6.26 | left, gauge_1600 | right, 1.435 m |
| Tokyo 35.68, 139.76 | left, gauge_1067 | right, 1.435 m |
| Madrid 40.42, −3.70 and Lisbon 38.72, −9.13 | right, gauge_1668 | right, 1.435 m in each |
| London 51.50, −0.13 | left, uk_main | right, 1.435 m |
| Sydney −33.87, 151.21 | left, plain | right, 1.435 m |
| Amsterdam 52.37, 4.90 | right, nl_main | right, 1.435 m |

Tokyo with gauge=1067 gives 1.067 m. The conversion works. The fallback differs. At `core/place_region.py:51–66,135–155` the local choice is available. `core/real_rails.py:338–347` falls back to 1435 mm for these ways. `core/place_fit.py:63–66` picks only NL automatically. `core/place_crossings.py:268–281` rejects unsupported country keys, so passing every country code through is unsafe. `core/place_street.py:501–504` can pick a different side again when given a country. Before joining, make explicit measurements and tags win, translate the regional defaults separately for each maker, retain a visible guess. The centre is only a way to choose the rules, no claim about a real line there.

| Quantity | How to pass it |
|---|---|
| Height | Subtract the centre elevation once. Hill's 60 m centre becomes local 0. `core/real_place.py:391–405,528–531` also shifts water. The 0.15 m at `core/place_rails.py:49–57` lowers support under rail. It is no correction to the whole map. Check against the final face, as for the lamps. |
| Width | Keep carriageway and outer width separate. `core/world_names.py:619–627` carries both. Adding a lamp at half of each puts it in different places. |
| Rotation | Street and land pieces and checker turns are radians. The shed tuple takes degrees and the edit geometry converts degrees (`core/extra_pieces.py:649`, `core/world_rules.py:62,123`). A compass face uses sine for east. Keep a test facing north and another east. |
| Gate | In `core/place_land.py:30–38` a fraction becomes metres from the start. In `core/world_check.py:242–258` it becomes metres from the centre. Both put a 0.25 gate on a 12 m span 3 m from its start. The opening width is already metres. |
| Change threshold | `core/place_fit.py:327–363` rounds base and room coordinates to mm, paint shares to hundredths and plain floats to four decimals. A clean warning list cannot certify bit-for-bit identity. |

**Optional data controls, all invented.** Feed `tests/test_place_nl_detail.py:23` answers and the packed roofs from `tests/test_place_nl_roofs.py:20–26` through place_store.assemble, Kept.make, ready and fitting. Fine ground and near photo present on both. Dyke village had 40/40 roofs from data, local zero −1.399 m above datum. Dutch port had 10/10 and +3.600 m. This checks reading, separate from the six Atlantic recipes.

For `tools/make_test_prorail.py` made, pack each feature list, assemble with its map, run the same Kept with rails off then on. 14 source tracks, 0 then 8 network tracks, one book piece, one base check piece and two check rows both times. Those counts refer to different things. ProRail remained in Kept.credits even with the tracks off (`core/place_store.py:947–963,971–980`, `blender/ops_real_place.py:425`). Distinguish sources kept from those shown when adding the photo and rail choices to the credit line.
