# 1007l – The generated world together

Second AI · Codex (GPT-6) · 30 Dec 2026 · findings only · local detached main `43b7ed3e0`. No GitHub run.

**Verdict — stop for a lost edit.** Before 1020f, separate the two records both called `pieces`. Before 1021b, check the final geometry after the AI says a change was made. These are local results with the conflict choices below. File lines in findings refer to the combined copy. Paths start under `fresing_render/`.

## Faults in order of harm

1. **Make it again silently resets a garden height.** In Blender 5.2.3 make `ops_real_place.test_kept(160)` with gardens, NL, default plants. Change garden 1's hedge from 1.42 to 1.72 m with `maker_extras.change`. Read it back, press Make it again once. No warning, job done, **1.42 m**. Start another Make and change it to 2.02 m while building. No wait at handover, again 1.42. At `core/place_fit.py:340–345,379–382` 1015a stores the garden settings under pieces. At `blender/place_changes.py:121–132,147–165` 1025 replaces that whole entry with Blender flags and material assignments. Same name, same transform and same materials hide the changed shape. Both approval checks (`blender/ops_real_place.py:418–420`, `blender/make_place.py:464–470,682–690`) miss it. In reverse, a moved wall or painted face can count as a garden. Keep the stamp settings and object rows separately, including across save and Undo. An older settings-only entry contains integers where 1025 expects lists. On the 160 m place I passed a settings-only place_fit.stamp as the previous record and make_place._stamp as current into place_changes.changed. It raised TypeError, an int is not subscriptable, at the kind lookup on line 160. This tests the two actual record shapes in memory. I did not open an older file.
2. **The AI misses a 30° turn of a house.** On a clean copy of the 160 m village rotate r1 about its centre by 30° in maker_site.move, no translation. Its first corner moves from (−106.810,8.855) to (−107.816,6.016). The warning knows one building and wrongly adds a bridge, quay, fence or garden. The new book still knows building/w29, centre (−102.01,5.56), area 67.2 m² and four walls. Both hand_changes and hand_notes return empty. A 2 m move does give a note. At `blender/maker_site.py:445–464` and `core/workshop_site.py:987–1008` the corners turn. `core/world_edits.py:981–998` compares centre, area and number of walls. Compare the actual ring too, ignoring cyclic start and winding. This can lose a rotated house if 1021b trusts the notes alone.
3. **An accepted removal can say done and draw the hedge again.** Make a 100 m empty map, one way from (−18,10) to (18,10), barrier=hedge. Catalogue it, accept a WorldSession world_take_away card for fence/w1, lay, write, then place_fit.work_out. Row 1 is laid, gone count 1, waits empty. The result still has the full 36 m mesh hedge 1. `core/world_draw.py:415–425` clears scrub. `core/real_place.py:1209–1211` has saved the line and `core/place_extras.py:1067–1092` builds it without the deletion. Control barrier=fence correctly reports a wait. Carry the map id through clipping, suppress all its spans and count success after fitting.
4. **A hand marking can beat the AI but lose to the country pass.** Make a 7 m residential street from (−152,0) to (152,0) at 52.37 N, 4.90 E. From no marking set a hand row to centre. Ask world_set_street for edges. It correctly refuses. Write gives centre. After work_out the street says none. `core/world_draw.py:248–271` writes before `core/place_crossings.py:278–281` assigns the defaults at `core/road_look.py:933–945`. Two Dutch cycle lanes deliberately cancel that line below 9 m. Resolve this before accepting, or explain why the hand choice must wait. A second catalogue otherwise risks treating an automatic change as the user's.
5. **Two proposed containers on the tracks pass both checks.** On dock below, catalogue the place and accept three world_put cards in order, all at turn 0. TREE at (−186.20,356.22), CONTAINER at (−80,157) and (300,163). Lay and write. All three are laid, all three correctly wait for drawing. Fit, build the street list and include the three proposed solids in world_check.planned at ground height using the THINGS dimensions, tree and container kinds. **No warning for either container.** The 6.06 × 2.44 × 2.59 m boxes each enclose both rail heads. I sampled t2 and t3 at 1 cm intervals. The nearest centre points were within 2.1 mm of the box centres. Heads 1.505 m apart, both tops 0.349 m above the proposed bases (`core/rail_net.py:357–361,375–390`). This is a bad placement admitted at planning time. The app has yet to put these props down.
   - `core/world_rules.py:199–262` asks about water, buildings, streets, fences, other things and doors. No railway. Nor does `core/world_check.py:167–224` see one. Pass occupied railway space, including height, to both before 1021b.
   - The AI placement list also matters in reverse. The checker did flag the new tree against City Road/tree/-1/2, just 2.3 mm away. Give the three footprints to the street planner as keep_clear (`core/place_street.py:263–274`). 678 street rows become 677, 30 findings become 29. The tree clash goes away. Rail clashes still go unreported. The extra three placements are a separate control, outside the eight-place totals.
6. **Planned street furniture misses the actual pavement by up to 2.54 m.** On the hill village below, take after rows 1–19. I intersected a vertical through each base with that road's returned ribbon quads split into triangles. Signed base minus mesh height in metres, in order, was +0.719, +1.356, +0.473, +0.831, −0.554, +0.646, −1.892, −1.112, −0.445, +0.483, +0.863, −1.282, −2.541, −1.870, +0.630, +0.488, +0.487, +0.299, +0.960. All 19 are real at the supplied positions. Worst is Long Street/lamp/1/16 at (133,32). `core/place_street.py:607,679–694` uses the road section. `core/roads.py:1933–1938` draws on the final terrain including other stamps. Use the finished support under the foot. The check at `core/world_check.py:506–522` compares with ground, so its deltas differ a little.
7. **The orchard gets two trunks 11 cm apart.** Village after 1, hill after 20. Compare land/way/343/fruit_tree/0/-8 at (231.813,299.997) with woods/231.871/300.085. Separation 0.106 m, both check radii 0.12 m. The patch from `core/real_place.py:1204–1236` survives the final scatter update at `core/place_fit.py:226–238`. The fruit row at `core/place_land.py:344–364` checks occupied ground, missing these individual trunks. Give mapped singles priority, replace the generic orchard scatter inside the detailed rows. This is a clash of planned and existing trees, before a second tree mesh is drawn.
8. **The check’s answer cannot go straight to the AI.** Pass the hill's wc.check list through WorldSession's documented check callback. JSON encoding the returned world_check answer raises “Object of type Finding is not JSON serializable”. Even after conversion, world_piece refuses both Church Lane/bollard/1/4 and the matching-roof row's building/05266bffa49452a1962f. `core/world_tools.py:198–205,276,358,402–408` passes the records through. `core/world_check.py:167–235` uses coordinate keys or planner ids. `core/world_names.py:769–789` uses map pieces. Send plain fields and a lookup to editable ids, including one-to-many cases. Keep an uneditable witness explicitly read-only.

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


**Second pass with the paint brush.** Before the red face, dab slot 2 sand at (32,28), radius 12 m, amount 1, update the tile (`blender/maker_terrain.py:626–652`). One tile written. Now 1025 also says “the painted ground”. Still only the street hand row and house outline note. Save, reopen and all three Undos preserved the five warning groups. This time I also fitted each separate replay and read it back from a new book. The edge lines and red brick survived fitting on Again and larger. Only edge lines stood on the moved square.

**One weir appears twice in the question.** In the 900 m river place click a 1 m drop 35% down Alder Brook, as at `tests/test_falls_real_place.py:70–91`. One water change, as expected. Pick WEIR. Five fall objects. The question now gives “waterfalls or rapids” twice, six bridges, quays, fences or gardens and one water colour as well as that water change. Nobody touched a garden. The same choice travels via falls and drops (`blender/make_place.py:687–690`, `core/place_fit.py:382–384`, `blender/place_changes.py:131–132,147–153`). Keep one comparison of choices. Derived water colours and fall meshes should follow it.

## Where the train must join the work

**Train warning.** Choosing one side wholesale loses either the caption timing for a film in pieces or the source credit for a real place. Repeat with a detached copy of that main and merge 0863c `f3de48ce5` first. The following lines refer to the first conflict marker in the unmerged file.

| Incoming | File and line | Keep and check |
|---|---|---|
| 0863c | `fresing_render/core/brand.py:287` | Keep both defaults, `caption_first=1` and `credit=()`. A resumed piece must use its original frame and a real-place quick look must still name its sources. |
| 0863c | `docs/COMPANY-USE.md:150` and `fresing_render/licenses/COMPANY-USE.md:150` | Take row 12 from 0863c including both Dutch services, row 13 from main including the resumed frames and checksums. Keep the two notices identical. |
| 0863c | `TASKS.md:889,909,1096` | Let the train settle by task number. Preserve newer unrelated statuses and move the landed task only once. |

### The remaining clashes, in train order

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

**Shared files** (same order). Settle TASKS by row as above. Remaining marker starts were 0863d 889, 0906c 849, 0850b 889/908/1085/1137, 1025 905/966, j 907/1098, 0863f and 1015a each 905, 0906b 849/910, 1021a 905/956/1086, 1020a and c each 889/910/1096/1126, b 905. At the same real-place guide line 41 for 1015a then 0906b keep Dutch detail, editable pieces and railway sections. At `tests/place_server.py:61,104,260` keep both fake services, URLs and routes. At `tests/test_place_fetch.py:746,790,805` distinguish whole-country from border cases and keep both failure suites. At `tests/test_make_place.py:474` keep both the grass clearance and the whole source credit checks.

Under `tests/data/` combine `guide_questions.json:492` (Dutch and gardens) and `compat/fields.json:23361,9296` (photo, extras and rail fields). Regenerate references from the union. `tour_dump_0585d3.json` hits 300 hunks at 2778–10388 with 0850b and 307 at 2789–16510 with 0906b, including stop ids and indices. `functions_dump.json:8660,8704` needs far and rail. `pccheck_dump_0585d1.json:6817,6829,6838,8988,9657,10330,10470,11201` needs falls, far and rail lines plus their indices.

<details>
<summary>All 607 marker lines in tests/data/tour_dump_0585d3.json</summary>

0850b — retain the far stop, the water stops and, at the rail step, the railway stops. Regenerate the following stop numbers in the combined order.

    2778, 2845, 2889, 2914, 2939, 2964, 2989, 3014, 3039, 3064, 3089, 3114, 3139, 3164, 3189, 3214
    3239, 3264, 3289, 3314, 3339, 3364, 3389, 3414, 3441, 3468, 3493, 3518, 3543, 3568, 3593, 3618
    3643, 3668, 3693, 3720, 3745, 3770, 3795, 3820, 3845, 3870, 3895, 3920, 3945, 3970, 3995, 4020
    4045, 4070, 4095, 4120, 4145, 4170, 4195, 4220, 4245, 4270, 4295, 4320, 4345, 4370, 4395, 4420
    4445, 4470, 4495, 4520, 4545, 4570, 4595, 4620, 4645, 4670, 4695, 4720, 4745, 4770, 4795, 4820
    4845, 4870, 4895, 4920, 4945, 4970, 4995, 5020, 5045, 5070, 5095, 5120, 5145, 5170, 5195, 5220
    5245, 5270, 5295, 5320, 5345, 5370, 5395, 5420, 5445, 5470, 5495, 5520, 5545, 5570, 5595, 5620
    5645, 5670, 5695, 5720, 5747, 5772, 5797, 5822, 5847, 5872, 5897, 5922, 5947, 5972, 5997, 6022
    6047, 6072, 6097, 6122, 6147, 6172, 6197, 6222, 6247, 6272, 6297, 6322, 6347, 6372, 6397, 6422
    6447, 6472, 6497, 6522, 6547, 6572, 6597, 6625, 6653, 6678, 6703, 6728, 6753, 6778, 6803, 6828
    6853, 6878, 6903, 6928, 6953, 6980, 7007, 7032, 7057, 7082, 7107, 7132, 7157, 7182, 7207, 7232
    7257, 7282, 7307, 7332, 7357, 7382, 7428, 7453, 7478, 7524, 7551, 7578, 7605, 7632, 7659, 7686
    7711, 7736, 7761, 7786, 7813, 7838, 7863, 7888, 7913, 7938, 7963, 7988, 8013, 8038, 8063, 8088
    8113, 8138, 8163, 8188, 8213, 8238, 8263, 8288, 8313, 8338, 8363, 8388, 8413, 8438, 8463, 8488
    8513, 8538, 8563, 8588, 8613, 8638, 8663, 8688, 8713, 8738, 8763, 8788, 8813, 8838, 8863, 8888
    8913, 8938, 8963, 8988, 9013, 9038, 9063, 9088, 9113, 9138, 9163, 9188, 9213, 9238, 9263, 9288
    9313, 9338, 9363, 9388, 9413, 9438, 9463, 9488, 9513, 9538, 9563, 9588, 9613, 9638, 9663, 9688
    9713, 9738, 9763, 9788, 9813, 9838, 9863, 9888, 9913, 9938, 9963, 9988, 10013, 10038, 10063, 10088
    10113, 10138, 10163, 10188, 10213, 10238, 10263, 10288, 10313, 10338, 10363, 10388

0906b — retain the far stop, the water stops and, at the rail step, the railway stops. Regenerate the following stop numbers in the combined order.

    2789, 2811, 2865, 2909, 2934, 2959, 2984, 3009, 3034, 3059, 3084, 3109, 3134, 3159, 3184, 3209
    3234, 3259, 3284, 3309, 3334, 3359, 3384, 3409, 3434, 3459, 3486, 3513, 3538, 3563, 3588, 3613
    3638, 3663, 3688, 3713, 3738, 3765, 3790, 3815, 3840, 3865, 3890, 3915, 3940, 3965, 3990, 4015
    4040, 4065, 4090, 4115, 4140, 4165, 4190, 4215, 4240, 4265, 4290, 4315, 4340, 4365, 4390, 4415
    4440, 4465, 4490, 4515, 4540, 4565, 4590, 4615, 4640, 4665, 4690, 4715, 4740, 4765, 4790, 4815
    4840, 4865, 4890, 4915, 4940, 4965, 4990, 5015, 5040, 5065, 5090, 5115, 5140, 5165, 5190, 5215
    5240, 5265, 5290, 5315, 5340, 5365, 5390, 5415, 5440, 5465, 5490, 5515, 5540, 5565, 5590, 5615
    5640, 5665, 5690, 5715, 5740, 5765, 5792, 5817, 5842, 5867, 5892, 5917, 5942, 5967, 5992, 6017
    6042, 6067, 6092, 6117, 6142, 6167, 6192, 6217, 6242, 6267, 6292, 6317, 6342, 6367, 6392, 6417
    6442, 6467, 6492, 6517, 6542, 6567, 6592, 6617, 6642, 6670, 6698, 6723, 6748, 6773, 6798, 6823
    6848, 6873, 6898, 6923, 6948, 6973, 6998, 7025, 7052, 7077, 7102, 7127, 7152, 7177, 7202, 7227
    7252, 7277, 7302, 7327, 7352, 7377, 7402, 7427, 7452, 7477, 7502, 7527, 7552, 7577, 7604, 7631
    7658, 7685, 7712, 7739, 7764, 7789, 7814, 7839, 7866, 7891, 7916, 7941, 7966, 7991, 8016, 8041
    8066, 8091, 8116, 8141, 8166, 8191, 8216, 8241, 8266, 8291, 8316, 8341, 8366, 8391, 8416, 8441
    8466, 8491, 8516, 8541, 8566, 8591, 8616, 8641, 8666, 8691, 8716, 8741, 8766, 8791, 8816, 8841
    8866, 8891, 8916, 8941, 8966, 8991, 9016, 9041, 9066, 9091, 9116, 9141, 9166, 9191, 9216, 9241
    9266, 9291, 9316, 9341, 9366, 9391, 9416, 9441, 9466, 9491, 9516, 9541, 9566, 9591, 9616, 9641
    9666, 9691, 9716, 9741, 9766, 9791, 9816, 9841, 9866, 9891, 9916, 9941, 9966, 9991, 10016, 10041
    10066, 10091, 10116, 10141, 10166, 10191, 10216, 10241, 10266, 10291, 10316, 10341, 10366, 10391, 10416, 10441
    14845, 16137, 16510

</details>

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

**How I would act on those rows.** Fix the 21 physical rows first, including the orchard repeated on both terrains. For the other 96, the matching cars and van pairs are visible repeats by model, colour, size and turn, 6.6–39.6 m apart. Change the mix before moving a single parked car. All 26 spacing runs are cars, typically at a 6.6 m pitch. A proper marked row should be straight. Keep where bays demand it. Check the roof and colour runs against the terrace as a whole. Edge rows measure the longest uninterrupted strip on each road. Bare points mark a free patch of at least 625 m², sometimes a different patch after adding objects. Keep turning space open. See `core/world_check.py:619–745`. The extra rows alone give no reason to switch the planners off.

**Who expects whom.** Dock's 5 tracks and 6 quays leave the same 31 base pieces as port. `core/world_check.py:167–270` reads workshop, streets, equipped junctions, yards and selected plants. It never walks the rail network or the list of garden, quay and bridge meshes. The street planner leaves space for existing work including rail and access (`core/place_street.py:245–293`). Land takes masks (`core/place_land.py:179–190`). Neither reservation makes a solid in the check. Conversely a gate can split a single request into several solids. Paint, marks, scatter, car parks, ditches, bays and give/stop lines are skipped. The bare asphalt is therefore still a prompt even with a car park plan. The base comparison found the double orchard trunks. The extra AI controls found the repeated City Road tree and the hedge restored by extras. No evidence that every coincident plan is drawn twice. 1020f still has to apply the plans and check the result, including the access to a door after drawing the fence.

**Rail clearance control.** Take every port plan centre with x between −470 and 470 and within 3 m of either new siding. Six parked vehicles, a lamp and a bollard. None remained there in dock. All 678 dock street ids existed in port. 21 disappeared and 228 of the rest changed position and turn, up to 0.133 m horizontally at West Quay/lamp/0/2. Neither plan had duplicate ids. Re-submit the eight port dictionaries as edits in dock. All eight come back under left with reason “level crossing”. Submit just turn=0 for each and both the pieces and the reasons for these ids vanish. `core/place_street.py:313–326,710–726` can apply a patch only while the original is proposed. Keep the whole record for a user's move and show blocked edits. Keep the clearance.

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


**A concrete merge choice.** At (52.757304,5.313141), side 1,000 m, tick far land, satellite, local photo and rail. Before any fetch I compared three lists. With the photo side of the clash at `blender/ops_real_place.py:140–143,184–195` I got 11 keys, missing rail_nl. The rail helper at `blender/place_rails.py:30–33` alone gave eight, missing nl_photo, far_heights, far_cover and photo. The combined `core/place_store.py:415–431` with far, photo, air and rails true gave all 12. Use that single answer for request, consent and estimate. These alternatives describe conflict resolution. No server was contacted to fetch place data.

**The final tree count is stale.** Make village with gardens, then count distinct (x,y) in the broadleaf and conifer layers before and after fitting. Repeat on hill and river. Village and hill each say 784 in Blender, each has 769 in Ready. River says 1,747 and has 1,746. Coast 932, industrial 186 and farmland 440 agree. The missing positions were removed in fitting, no new positions on these six. `core/real_place.py:1357–1361` counts early. `blender/make_place.py:363,432–442` draws rd.scatter, then lines 715–730 report pl.counts. `core/place_street.py:301–305` reserves the old trees. I found no proposed street footprint within 0.8 m of a removed centre here. Pass the same final layers to all three consumers.

## Thirty things that give it away, at eye height

I compared the same two views of each place in Blender with and without far land. Use Make with gardens and rails, then the Invented far source on the finished border, 70 km clip end. Eyes 1.65 m above local ground, aim down 6 m per 100 m, 25 mm on 36 mm, daylight, Cycles CPU 352 × 198, three samples, denoised, two bounces. These are checks of shapes and layout. The application draws the fitted scene here. Treat the separate 1020b/c lists as proposals. In particular the dock frame does **not** show its 169 proposed parked cars. The distant snowy ridges come from the Invented fixture (`core/place_far.py:396–426`). I excluded their geography from the ranking.

**View key and photos I opened.** The maps are invented so the references show their real counterparts by kind. Numbers 1 and 2 mean E1 and E2 of `tasks/1020/REF-judged.md` at the lines below, in order. The higher photos help with the pattern of the district only.

| Views | Camera reference | Comparison |
|---|---|---|
| V village | 114 | [Marken](https://commons.wikimedia.org/wiki/File:Calle_principal_Marken.JPG), [Noordwijk street](https://commons.wikimedia.org/wiki/File:Noordwijk%2C_straatzicht_Heilige_Geestweg-Raadhuisstraat_foto2_2014-04-13_11.59.jpg) |
| P port | 159 | [Rotterdam ECT](https://commons.wikimedia.org/wiki/File:9-028_Rotterdam_ECT.jpg), [waterfront](https://commons.wikimedia.org/wiki/File:Port_of_Rotterdam,_2012.jpg) |
| I industrial | 174 | [loading bays](https://commons.wikimedia.org/wiki/File:Modern_loading_dock.jpg), [Trier works from above](https://commons.wikimedia.org/wiki/File:Trier_Industriegebiet_ZewenH2.jpg) |
| F farmland | 189 | [Stingsloot](https://commons.wikimedia.org/wiki/File:Netherlands%2C_Kaag_en_Braassem%2C_Stingsloot.JPG) |
| R river | 204 | [Maas at Grave](https://commons.wikimedia.org/wiki/File:Maas_grave.jpg) |
| C coast | 219 | [Zuid-Kennemerland](https://commons.wikimedia.org/wiki/File:Duinen_in_Nationaal_Park_Zuid-Kennemerland.jpg), [Noordwijk from above](https://commons.wikimedia.org/wiki/File:Zicht_over_Noordwijk_aan_Zee.jpg) |
| D dock | (−190,154) → (120,165) and (120,97) → (103,−96) | [freight line](https://commons.wikimedia.org/wiki/File:Railion_189_075_-_Trein_Betuweroute.jpg) plus P |
| H hill | same as V | [Vijlen](https://commons.wikimedia.org/wiki/File:Vijlen,_kerk_in_straatzicht_foto4_2010-09-04_12.57.JPG), [Eys](https://commons.wikimedia.org/wiki/File:Eys.jpg) |

Ranked by what breaks the illusion first from those eyes. Each row gives the way to see it, the cue the photo supplies, the place to start looking under `core/` and the owner. This is a work list for the requested visual pass, including work already planned. It does not charge those open items as new regressions.

| # | Eye and difference | File and line | Who |
|---:|---|---|---|
| 1 | V1, H1. Both gables and the long sides are blind. White recessed windows and front doors give the Marken houses their storeys. | real_houses.py:394–424 | 1018 |
| 2 | H1–2. Grass climbs in wedges against the house corners. Vijlen has short level plots with retaining walls between street and slope. | real_place.py:1048–1069, place_extras.py:1238 | 1020i |
| 3 | I1–2, D2. Blank hall walls run right down to the slab. The loading photo has deep black door reveals, dock seals and raised sills. | real_houses.py:408–422 | 1018 |
| 4 | P2, D1. A pale apron fills half the frame with nothing to show scale. At ECT, boxes, low carriers and barriers divide working space from circulation. | real_tables.py:134–136, place_land.py:613–646 | 1015d |
| 5 | F2. The lane ends square in grass. Its grade 4 map track actually continues east. Keep a worn thread through it, like the farm approaches at Stingsloot. | real_roads.py:648–663, real_place.py:1129–1162 | 1020e |
| 6 | P1–2. Black scallops flank a straight road on a pale slab. The terminal has intentional paving joints and narrow changes of finish. | ground_looks.py:190–198,223–245 | 1020e |
| 7 | D1, P1. Far land closes the horizon but still leaves a port with low green hills and no working skyline. ECT has cranes at several distances. | place_far.py:1001–1054 | 1020h |
| 8 | V2. A path meets a blank wall, without a step or threshold. Marken has a door at the end of each access. Share the actual door location. | extra_pieces.py:725–746, place_extras.py:1238 | 1015b |
| 9 | R2. The water reads as a slit behind grass. At Grave reeds, open water and a contrasting far bank form distinct bands. | real_water.py:379–422, place_land.py:648–656 | 1020e |
| 10 | H1. The repeated roofs climb in lockstep. Vijlen's tower, stepped cornices and varied ridges give the street a centre. Respect mapped special buildings. | real_houses.py:256–290, place_fit.py:139–156 | 1018 |
| 11 | D1. Detailed sleeper ends lead to an empty vanishing point. The freight photo has varied wagon bodies moving in one line. Offer a parked consist only on a usable siding. | place_rails.py:49–57 | New, siding use |
| 12 | F1. The farm reads as sealed brown blocks of one material. Stingsloot has long, low byres with contrasting roofs and ends. | place_fit.py:144–163 | 1018 |
| 13 | C1. A green carpet extends across the dunes. The reserve has pale exposed sand and grey scrub in connected masses. | real_tables.py:119–123, real_place.py:1204–1220 | 1028b |
| 14 | I2. The junction lamp and sign are followed by a near-empty street. A working entrance needs a visible destination and wayfinding at the turn. | road_look.py:769–843, place_street.py:461–491 | 1028a |
| 15 | P2. The quay lip has almost no silhouette. Rotterdam has a dark edge with upright posts against light water. Add mooring points and fenders. | area_pieces.py:433–450, place_extras.py:985 | 1015d |
| 16 | H2. The footway passes high beside a low roof. Vijlen connects levels with steps and short walled entrances. Give the plot a walkable approach. | extra_pieces.py:731–742, place_extras.py:1238 | 1020i |
| 17 | R1. The bridge approach reads like ordinary asphalt continuing through a field. Give the rail a visible lead-in and a joint at the deck. | place_extras.py:394–431, extra_pieces.py:285–300 | 1020i |
| 18 | D2. The road and freight strip fade into open ground. In the rail photo the corridor remains legible to the last wagon. Carry track and verge across the edge. | place_far.py:609–640 | 1020i |
| 19 | V1. The two nearest houses have almost the same outline, colour and eave. Marken varies trim and roof finish within a family. | place_fit.py:116–124,139–155 | 1018 |
| 20 | F2. No field entrance reads from the fork. The low posts and wires at Stingsloot point to a crossing. Use the planned gate on an access line. | place_land.py:429–455 | 1028b |
| 21 | I1. Clean paving meets the hall across its whole length. The loading photo has painted approaches with dirty paths between them. Place the wear from tyre paths. | ground_looks.py:305–338 | 1020e |
| 22 | V2. The gap between homes reads as one common grassy lot. Low fences, bikes and small private edges separate neighbours in Marken. | place_extras.py:1175–1222, extra_pieces.py:725–746 | 1015c |
| 23 | R2. The opposite tree line forms a strip of almost even height. At Grave a few single crowns stand well ahead of the woods. | place_far.py:881–949 | 1020h |
| 24 | C2. The path climbs almost straight and broad, with a soft mottled centre. The reserve trail pinches and bends around clumps. Protect a narrow tread. | real_place.py:1133–1142,1154–1162 | 1020e |
| 25 | D1. The shoulder goes from dark ballast straight to pale paving. The rail photo shows a second band of drainage and verge. Fit a drain or service strip to the yard. | rail_bed.py:53–68,366–390 | 1020i |
| 26 | F1. The fork lacks wheel sweep and loose material at the turn. Farm edges wear most where access narrows beside the grass. | real_place.py:1129–1142, ground_looks.py:325–338 | 1020e |
| 27 | I2. No line of dock numbers or small lamps gives a sense of bay width. The photo repeats a plate and a fitting above each door. | real_houses.py:408–422 | 1015b |
| 28 | V1. A crisp crossing leads to very little street life. A single parked car and cycle at Marken give immediate human scale. Keep their door clearance. | place_street.py:515–551,589–610 | 1028a |
| 29 | H1. The slope beside the uphill walk is a plain green cut. At Vijlen shrubs and garden planting break the top of the wall. | place_extras.py:1238, extra_pieces.py:725–746 | 1015c |
| 30 | R1, F2. Empty middle distance makes the far land look much closer. At Grave and Stingsloot there are small intervening tree groups, roofs and field lines. | place_far.py:783–799,949–1001 | 1020h |

## Time and memory

Linux, four CPU quota, 16 GiB, Python 3.13, one BLAS thread. Separate fresh processes. Elapsed seconds and highest sampled whole-process resident MiB per part (25 ms polling). Memory includes previous parts still live. Peaks cannot be added and short spikes can be missed. Other local review work shared the machine. Read as one run on this machine, not a speed guarantee.

Repeat with `tools/make_test_places.big("town", side, seed=9)`, 1,000 then 2,000 m, farmland heights, 1 m spacing, NL. Grass forced on even for the larger one. Same options and order as the ledger, with empty layer replay. Actual grids 1,025² and 2,049². The towns had respectively 1,150 and 5,002 buildings, 71 and 338 roads, 15,190 and 68,800 m of road, 72 and 379 candidate crossings, three rivers each. No rail or bridge in this recipe. This measures the CPU work through final geometry and planned solids, excluding network, Blender object creation, rendering and a model call.

**Whole run.** 3 min 24 s and 23 min 24 s. Four times the requested area cost 6.9 times the elapsed time. Crossings plus street and extra meshes took 914.56 s, 65% of the larger run. The two new plans together took 12.30 s there. Start with the surfaces.

| Stage, including setup | 1 km² s | MiB | 4 km² s | MiB |
|---|---:|---:|---:|---:|
| Make invented input and heights | 0.411 | 129 | 0.573 | 402 |
| Read map | 0.103 | 57 | 0.301 | 92 |
| Whole first Place with rail preparation | 21.539 | 233 | 123.195 | 801 |
| Region lookup | 0.405 | 352 | 0.341 | 667 |
| Catalogue | 1.748 | 308 | 8.390 | 689 |
| Empty layer lay and write | 0.001 | 308 | <0.001 | 689 |
| Fit setup with prebuilt Place | <0.001 | 308 | <0.001 | 689 |
| Crossings | 50.593 | 315 | 408.908 | 701 |
| Fit extras | 25.044 | 317 | 194.426 | 778 |
| Final plants | 10.072 | 318 | 110.077 | 704 |
| Mesh roads, crossings and extras | 71.177 | 469 | 505.652 | 1,704 |
| Final water | 0.574 | 480 | 0.755 | 1,726 |
| Dress and build house parts | 4.147 | 556 | 9.693 | 2,075 |
| Before check | 6.077 | 579 | 14.112 | 2,099 |
| Street plan | 3.214 | 579 | 7.660 | 2,115 |
| Land plan | 3.652 | 645 | 4.641 | 2,278 |
| Convert to solids | 0.016 | 615 | 0.065 | 2,151 |
| After check | 5.175 | 615 | 15.427 | 2,167 |
| **Elapsed and OS high water mark** | **203.948** | **644** | **1,404.218** | **2,278** |

OS peak uses ru_maxrss, stage samples use resident pages. They can differ slightly on rounding and accounting. For instance the 1 km² region stage raised the running OS peak to 401 MiB despite the 352 MiB sample. Fitted extra meshes 651 / 2,758. Street rows 1,292 / 4,838, land rows one each, extra solids 1,292 / 4,838. Check counts 41 → 10 and 96 → 29. This is a dense town with little work for the field planner. The farm in the ledger is the better land check.

**Far land measured separately.** Fresh process, same two grid sizes on a flat border, no sea, Invented source, photo requested but unavailable. 127,928 triangles in 8.148 s at 232 MiB process peak and 142,280 in 7.466 s at 353 MiB. Each time covers work_out alone, memory includes the border. These controls are outside the totals. A single faster larger run tells little about scaling.

**Inside the first Place.** Seconds from the maker's own ticks in the full runs. I repeated the same stages separately for the memory columns, matching the counts (`core/real_place.py:1382–1403`). Initial allocation, closing and ready are included in the whole Place time below. A zero is below displayed precision or an empty stage.

| Part | 1 km² s | MiB | 4 km² s | MiB |
|---|---:|---:|---:|---:|
| Sort | 0.056 | 94 | 0.139 | 253 |
| Heights | 0.386 | 111 | 1.062 | 324 |
| Land | 0.068 | 118 | 0.201 | 343 |
| Quays | 0 | 118 | 0 | 344 |
| Waters | 0.040 | 131 | 0.047 | 395 |
| Rivers | 0.114 | 147 | 0.201 | 428 |
| Rail | 0 | 147 | 0 | 396 |
| Ways | 0.037 | 147 | 0.112 | 398 |
| Roads | 6.145 | 148 | 35.687 | 443 |
| Stamps | 0.003 | 148 | 0.003 | 443 |
| Houses | 4.168 | 161 | 24.265 | 509 |
| Paint | 0.220 | 224 | 1.144 | 736 |
| First plants | 10.248 | 228 | 60.220 | 776 |

**Where the work repeats.** I also sampled the main Python stack about every 7 ms on a separate 1 km² repeat. These are shares of samples in a stage, including calls inside it. They overlap. Do not treat them as seconds saved.

1. Crossings refresh the terrain. Extras refresh it again. `core/terrain.py:636,666–673` appeared in 62.6% of 5,548 crossing and 56.8% of 4,726 extra samples. Trace the touched tiles between `core/place_crossings.py:268–284` and `core/place_extras.py:165–195`. Keep the second pass wherever a new garden, bank or junction actually changes ground.
2. While making the street meshes, 70.9% of 9,213 samples passed through `core/road_junctions.py:1927`, 48.5% through `core/terrain.py:960` and 37.0% through `core/roads.py:368`. Reuse the fitted surface queries within one unchanged terrain version. The stage also draws extras (`core/place_fit.py:239–251`).
3. `core/real_place.py:1223–1236` grows plants. `core/place_fit.py:212–238` copies layer settings then grows points again after crossings and paths. 73.1% of 1,231 second plant samples passed through scatter.update. Keep the final exclusions. When fitting follows, world_draw.write can skip its own intermediate tile update with plants=False (`core/world_draw.py:42–64`). The empty layer did no such update in these timings.
4. Street reads the original bytes again to recover tagged nodes the parsed map loses (`core/place_street.py:149–166`). Preserve the nodes with the first read. Land already takes the parsed map. Both accept the same fitted Water. A partial street edit also builds an unedited plan first at lines 710–726.
5. The two inspections rebuild base pieces, indices and visibility (`core/world_check.py:211–222,914–945`). Keep both for this review. A normal make can use one final inspection. If comparing, reuse immutable base records and sample locations. Visibility must change with the new solids.

## Limits and completion

| 1007l request | What I checked |
|---|---|
| 1 · clashes | All 14 tips in order on detached main. 726 conflict markers including the 607 generated tour ones. Choices above are for the lead. |
| 2 · eight places | Two core passes on each. All 193 findings accounted for, plus separate controls. Every place also built locally in Blender, including a second pair of views with far land. |
| 3 · edits | Make again, larger, moved, Undo, save and open on the mixed scene. Separate accepted AI cards, replays and final comparisons. |
| 4 · quantities | Checked actual names, levels, angles, distances, gauge, drive side and counts at the handovers. |
| 5 · cost | Both town sizes and stage measurements above. |
| 6 · eye height | Sixteen camera positions, 32 local pictures and linked reference photos, thirty ranked differences. |

**What I could not prove**

- The six places and two variants have no real address. An exact same-site photograph does not exist. I used the 1020p references and additional comparable real streets, docks and hills. The local pictures are for judgement of large features. No claims about fine textures, full-size pictures, flicker or film.
- Everything on means the applicable local inputs and makers, plus the separate planners. A Dutch photo, measured roof, ProRail list or user-selected waterfall cannot be fetched from these Atlantic maps. The separate invented controls above cover those interfaces. No live map provider, real customer's data, remote AI, user session, network failure or real server consent flow was tested.
- No single saved scene yet contains the planner lists and the edit layer. I exercised what 1021a hands to its caller, including the waiting states. The three prop footprints are a proposed placement check. The result after 1020f, 1021b and the lead's merge can only be checked when those exist. No previous release blend, Windows run, full suite or GitHub run. Blender's local thumbnail and preferences cache writes were restricted. The project saves and reopens succeeded.
- I inspected the combined change list and searched added text for private paths and equipment references. Both added compressed map examples identify their invented generator. No private material found in that check. I did not audit every image pixel or binary payload. Only this review is published.
- The brief assigns **GPT-6.3 Astra · High**. The session identifies itself as **Codex (GPT-6)** and does not expose a verifiable picker label or effort. High was appropriate for the edit loss, physical checks and merge order.

## Fix rows for the lead

S = one local correction. M = several linked changes. L = shared data or geometry across makers. Paths below follow the same app root. The visual rows above name the existing owners.

| Priority and title | Files to start with | Size |
|---|---|---|
| 1 · Separate extra settings from object records, read either old shape, preserve late edits and Undo | core/place_fit.py, blender/place_changes.py, blender/make_place.py, tests/test_make_place.py | M |
| 2 · Detect a turned outline and keep unsupported hand edits through replacement | core/world_edits.py, core/world_names.py, blender/ops_real_place.py | M |
| 3 · Remove the original hedge spans when the accepted card removes the hedge | core/world_draw.py, core/real_place.py, core/place_extras.py | M |
| 4 · Keep approved street settings through country fitting or state why they cannot apply | core/world_draw.py, core/place_crossings.py, core/road_look.py | M |
| 5 · Share rail, crossing, access and accepted prop footprints with the rules and final check | core/world_rules.py, core/place_rails.py, core/place_street.py, core/world_check.py | L |
| 6 · Seat the feet on the fitted road, including the correct side and height under each foot | core/place_street.py, core/roads.py, core/world_check.py | M |
| 7 · Give one owner to orchard planting, reserve final trees and report their final count | core/place_land.py, core/place_fit.py, core/place_street.py, blender/make_place.py | M |
| 8 · Give the AI plain check results with their editable targets and distinguish witnesses | core/world_check.py, core/world_names.py, core/world_tools.py | M |
| 9 · Translate regional defaults before building the roads and rails, keep explicit tags | core/place_region.py, core/place_fit.py, core/real_rails.py, core/road_look.py | M |
| 10 · Combine the Dutch, far and rail requests and credit what was used | core/place_store.py, blender/place_fetch.py, blender/ops_real_place.py, blender/ui_real_place.py | M |
| 11 · Count a weir once and suppress its derived warnings | blender/place_changes.py, blender/make_place.py, core/place_fit.py | S |
| 12 · Preserve credit and original caption frame, reconcile guide and generated references in train order | core/brand.py, both COMPANY-USE copies, tests/data and the shared files above | M |
| 13 · Reuse final surface queries and restrict repeat refreshes to changed areas | core/terrain.py, core/road_junctions.py, core/place_crossings.py, core/place_extras.py, core/place_fit.py | L |
| 14 · Share original nodes, fitted water and immutable check inputs | core/mapdata.py, core/place_street.py, core/place_land.py, core/world_check.py | M |
| 15 · Review the first five eye views again once fitted details are drawn | core/real_houses.py, core/place_extras.py, core/real_place.py, core/place_land.py, core/real_roads.py | L |

READY FOR THE LEAD: 1007l
