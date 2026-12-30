# 1011e – Vehicles together · second review · 30 Dec 2026
**Hold the set.** 1000d (875c992d9) and 0894e (4b3352444, report 3e977e443) are on main 979f138ee.<br>
0979 → 1000e → 0958 can follow queue order. Keep the newer 0888d after these.<br>
0891d waits for 4 and 9 and picture approval. 0893b was still running. Wait for 7, pictures and its full run.<br>
Keep 1006a last, after 0958, 0888d and final machine and body versions. Resolve 1–3, 6, 8 and 10 before recording.

## Findings by severity

Numbers stay as first reported so the lead's assignments still match. Vehicle paths below start in fresing_render/core/vehicles unless otherwise stated.

**1. The shape recorder crashes before it can check the trains.** On this merge run tests/test_vehicle_shapes.py's measure on [spec.design("rail_container_60")] and consume the first result. KeyError 'T'. Line 48 drops the triangles after hashing. assembly.py:62,157–161 now counts them for modular.fair, even for one carriage. Neither --record nor a cold check can finish. This is in the test helper. The normal builder still supplies T.
   - **1006a · S** — preserve triangle counts in tests/test_vehicle_shapes.py, exercise the train budget path, then record on the combined tree.

**3. Random bypasses the new shape versions on every truck sampled.** With no locks, spec.random_spec(7) gives truck_long_round, curtain, made=2. version_now says design.2 body/curtain.3 cab/long_round.2 wheels.2. Compare these for 0–199. All 73 trucks disagree, all 127 vans agree. Hold kind=truck and 200/200 disagree, including beverage at 26 and livestock at 0. spec.py:709–745 returns early. truck_uses.py:384 starts with read (spec.py:660), then :436–447 and :550–568 finish the choices without dating them. The library lookup (blender/vehicles.py:407–423,704–718) can take an earlier random truck under the same key before looking at pieces. Even a fresh one meets the Old test (ops_vehicles.py:671).
   - **1006a · S** — stamp the final generated spec in core/vehicles/truck_uses.py, check newly generated trailers too. Test both Random entry points and the project lookup. Leave existing saved instances alone.

**6. Same stamp, different finished shape.** After retaining triangle counts in the local measurement, compare 1006a's saved row with each measured row via tests/test_vehicle_shapes.py:99. For example truck_long_round keeps design.2 cab/long_round.2 wheels.2 but Close, Near and Light all differ. The recorder correctly refuses to overwrite these. This is separate from Random. A fresh default spec alone shows it. The disk stamp does not change the first project lookup.
   - **1006a with 0979 · M** — date the changes to shared geometry as well (kit.py:744–760, chassis/wheel.py:216). Keep the old table for comparison. Check the first affected piece before deciding which version should rise.

**11. The straight-track check accepts less room than the train occupies.** With core.vehicles.consist as c, c.fits(c.Row(c.new("electric")), c.Track(outline=(3.0,10))) gives no warning. The outline returns 2.900 m, but both door rails together span 3.0238 / 3.018 / 3.022 / 2.900 m from Close to Far. For metro_tube, a 2.75 m opening passes despite 2.7768 Close and 2.7708 Near. Control widths 2.8 and 2.55 respectively do warn. The rails can clip the structure while the check reads clear.
   - **Rail chat 1006b · M** — consist.py:473–478 and train_space.py:607–638 use an outline that omits projecting fittings. Include the rails (trains/cab_box.py:265, cab_rail.py:381) and exercise both straight and curved track.

**10. The largest width error was the gritter, 451 mm.** Use spec.random_spec(115, {"kind":"truck"}). The default plough is up, pointing right, permit=no. Both legal and problems return empty. The page says 2.51 m. Excluding mirrors, the splash flap to blade beam spans 2.958 / 2.961 / 2.958 m Close / Near / Light. Even the Far shell is 2.760 m. A 2.60 m gap looks sufficient by the page.
   - **1006a with 0894e · M** — same size calculation as 8. truck_space.py:615 adds the front attachment's length only. Include the turned blade and fittings (bodies/gritter.py:289,323,337,378–380) in clearance, and make any different road-rule width explicit.

**8. All four road sweepers are wider than the page says.** spec.random_spec(seed, {"kind":"truck"}), seeds 25, 97, 122, 187. All are in road position with the gear up. Both problems and legal return empty. page.size_words says 2.50 m on 25 and 2.51 on the others. The two suction mouth wheels reach ±1.328 m at Close and Near. That is **2.656 m**, 106 mm beyond the ordinary 2.55 m width check, before mirrors. On 25 the shape shrinks to 2.510 at Light and 2.500 at Far. The side equipment disappears from that check.
   - **1006a / landed 0894e · M** — bodies/sweeper.py:299–305 puts the outer wheel at 1.24 + .06 with .028 half-width even when lifted. truck_space.py:604–616 counts the cab, body and crane but no side gear. Check swept-up fittings on the complete road vehicle in tests/test_truck_bodies_special.py.

**5. The displayed van width leaves out protruding handles.** For spec.random_spec(0), van_electric, page.py:95–97 prints the width from van_space.py:443–450, 1.985 m before rounding. Take the min and max y of the assembled pieces, dropping every part named MIRROR or containing MIRROR (spec.py:203). Both extremes are DOOR HANDLE. I measured 2.0433 m Close, 2.0427 Near and 2.0407 Light. Even excluding mirrors, a 2.00 m opening is too narrow. The Far shell is only 1.886 m. This concerns the vehicle page, separate from 1000d's selection measurement.
   - **Van chat 0887 · M** — distinguish nominal body width and clearance in van_space.py and page.py, check the handles at both sides in tests/test_van_frame.py.

**2. The back tyres go through the rear platform.** On the merged tree take spec.random_spec(174, {"kind":"truck"}). It accepts a day cab, 8×4 site truck, suction_dig on the road, 315/80R22.5, with no problems. tests/test_truck_frame.py:235 in_one_place returns two hits, each 620 × 270 × 50 mm (box overlap, with the surface also more than 40 mm inside the tyre). At axle 4, x −6.470 m, the platform spans z 986–1036 mm and covers both tread centres. Tyre crowns reach 1064 mm at Close, Near and Light. They show through the walking surface. One failing seed in 0–199 with kind held to truck.
   - **1006a · M** (assigned by the lead, tasks/answers/2026-12-30.md:233) — clear the last axle under bodies/suction_dig.py:230, check the overhang in truck_space.py and add 174 to tests/test_truck_bodies_special.py.

**7. Inside lamps cut through the cooling units.** From tests/test_closed_more.py use truck("reefer", rooms="two", open="rear", lights="strip"), then body(sp, "near"). Both strips cross both EVAPORATOR housings. Their centres are 800 mm off centre and the units reach 820 mm. Compare each INSIDE LAMP against each EVAPORATOR using mathutils.bvhtree.BVHTree.FromPolygons(V,T,all_triangles=True).overlap. I counted 214 intersecting triangle pairs Near and 400 Close. Switch to "round" and the first lamp still hits the front unit (38 and 58). Neither choice reports a problem. The fittings and lenses disappear into the equipment when looking inside.
   - **0893b with 0958 · S** — reefer.py:146–153 puts in the coolers, _inside.py:54–78,164–175 clears roof holes and other lamps only. Reserve both units before laying out the lamps. Extend tests/test_closed_more.py:164 to cover both light types. 139 targeted lamp, sixteen-door, new body, special truck and refuse checks passed without this combination.

**4. 39 wheels float in Traffic on ten of 0891d's ready machines.** At rest on machine_telehandler_heavy, lowest tyre vertices in mm are −10.97 Close, −11.07 Near, **+44.28 Light**, −11.20 Far. For the other Light gaps, both farm telehandlers +39.92, compact +32.07, bent / straight / old boom lifts +17.75 / +17.48 / +17.67, trailer lift +11.98 to +14.56, scissor +2.35, mast lift +1.85. The vehicle appears to lift as the view changes. The compact's wheel span drops from a stated 1.56 to 1.539 m, the farm model's from 2.23 to 2.199 m.
   - Repeat tests/test_wheels_on_road.py:17–35 across **all** designs, including those off the menu. Use frame.drawn, each wheel's matrix and the lowest z after placement. For Close use model_of with the frame budget. For Far use the Near wheel's shell. Of 307 wheel placements on 62 designs with separate wheels, only those ten breach −13 to +0.5 mm. Other types with wheels in larger meshes are outside this count.
   - **0891d · M** — machine_parts/tele_small.py:463, lift_turntable.py:115, trailer_lift.py:43 and machine_kit.py:1176–80,1204–08 use their own low-sided wheels, outside kit.revolve's correction. Check the finished reduced mesh too (scissor_electric.py:240, _lift.py:73). Extend the kind list in test_wheels_on_road.py:12. Keep old saved wheels distinct.

**12. Far tracks lift off, and a transporter floats at Near.** Default machine_digger and machine_rope_crawler touch at Near and Light. Read the minimum z of assembly.put_together(...).far["V"] after placement, +23 and +28 mm respectively. machine_parts/runs.py:73 centres a box of height 1.9r at r. Separately, on default spmt, lowest z of the first wheel pair at Close/Near/Light is 0 / +5.72 / 0 mm (modular.spun of pair_1_1L), Far 0. No part touches at Near. Wheel-only tests skip the pair and track modules.
   - **0888d with the machine and transporter chats · S** — seat the track boxes and the 18-sided Near tyre including grooves (heavy_parts/pairs.py:27–40). Cover both in test_wheels_on_road.py.

**9. 0979's moving-part test goes red on 12 of 0891d's designs.** Run tests/test_vehicle_sweep.py, first failure per design at :126–129. Light, seed 3, steps of 10%. The new contacts exceed the test's 5 mm allowance. Under machine_ the first pairs include mast_lift pothole / BASE TUB 59.50 mm, telehandler wheel_fl / AXLE 21.38, telehandler_heavy boom_2 / BOOM 38.88 and boom_lift_straight boom / PIN 41.26. Also boom_lift_bent, boom_lift_old, spider, trailer_lift, telehandler_turning, telehandler_farm, telehandler_farm_old, telehandler_compact. This blocks landing together. A solid pin in its bearing or a sliding member inside an unmodelled hollow can be intentional. The test alone does not establish 12 visible faults.
   - **0891d with 0979 · M** — examine the actual moving pairs at machine_parts and test_vehicle_sweep.py:48–81. Correct solid clashes and distinguish designed fits from new contacts. Keep the existing depth guard.

## Merge decisions
- Merge 9aed175554 (0891d) after ca6dacc7ca (0979). In fresing_render/core/vehicles/machine_parts/places.py at MODULES (line 264), taking the incoming block whole rolls the forklift's closed cab back to 2. Taking ours drops the new cab inputs and budgets. Keep **cab 3** from 0979 and **cabin 2, canopy 2** with T17 budgets and n from 0891d. Standing and walking stay as written. These are separate keys.
- 1000e b7f301c124 conflicts in TASKS.md and tasks/1000-what-the-evening-of-29-dec-found.md. Keep main's other rows and reports, add only the 1000e row and report. Queue pins 57405cd78 and 3efe7920a differ from the first two tips only in task documents. 0958 0a99d7d69e merges cleanly.
- Preserve the automatic merge in places.py:135–140, including min x, positive s × turn and s × 75. Taking the entire 0891d file loses 0979's hinge fix even with cab 3.
- 0893b (1dfb214ede), bodies/_inside.py:13–14. Take FLOOR, cages, pallets from _closed and BASE, INSET, post_positions, spaced, spans from _places. Both sets of callers remain.
- 1006a (ab11ae8698), bodies/beverage.py:158, curtain.py:205, livestock.py:176. Keep the 0893b blocks including all fields and **3** in each. 1006a's 2 identifies the earlier width correction alone. In modular.py:224–226 keep wheels just after the module version **and** the trailing share. A train thinned to its budget needs its own key. Keep WHEEL_VERSION 2. In tasks/1006-what-the-night-of-29-dec-found.md append only the incoming 1006a report to main's reports. Keep main's tools/ci_times.json as the base for train settlement.

### Dependency check outside the eight
1006a contains 0888d at 4fe64e770. Both that snapshot and 0979 independently went from bake.CODE 5 to 6. The actual queued 0888d (b75177268, report eb4d5c49c) already separates them. **Keep 6.w1** (bake.py:19,22), including the relaxed code argument in modular.piece_file. This disk stamp is separate from wheels.2 and truck_uses.VERSION 3 (0894e). The suction hit at 174 repeats with that newer dependency too.

On that extra merge, keep 0893b's three body definitions at 3 with checks and options. Add tyres_up to each asks tuple and over_tyres=.10, retaining frame_z for livestock. Keep beverage's hem and both tyre_at guards. In curtain.py:82 keep the roof and rear choices but use b.hem(.080) for the non-board low. Keep shut at :91 and move the incoming smooth rail's interval into shut at :110, from low − .010 × (not b.tyres) to low + .055. A whole-block choice loses either the opening roof or wheel clearance.

The separate 0888d check passed all 500 test_truck_frame.wild cases, including 61 and 207. That generator misses Random 174. The final cab merge passed all 41 checks in test_vehicle_faults.py, including the ten-step opening and the Open setting. A trial taking the incoming places.py whole failed seven of them.

## The whole shape list (6)
Remade locally, without replacing the checked-in JSON. Used 1006a's measure, mesh, entry and check_version. For the train budget only, retained len(T) after hashing and collected all refusals instead of stopping at the first. Recomputed the entries against the final merged sources. Linux, Python 3.13, bpy 5.2.3, NumPy 2.5.4, manifold3d 3.5.4. The list includes hidden designs. Close falls back to Near where that is how the recorder works.

| Compared with ab11ae8698 | Designs |
| --- | ---: |
| Same stamp and shape | 33 |
| New stamp and changed shape | 90 |
| **Changed shape with same stamp** | **23** |
| New (0891d) | 12 |
| Removed | 0 |
| Total now | 158 |

- All **632** distance entries built. Recorder digest of the candidate list **e3b0851941bc03c89f2f**, source ddf9a5e173b56c3a48b2. This is diagnostic only. The 23 refusals are against the branch table, not proof that all those stamps shipped.
- Close, Near and Light differ at unchanged stamp for truck_long_round, truck_town, truck_long_square, truck_site, truck_electric, truck_old_bonnet, bus_articulated, telehandler_site, forklift_heavy_16t.
- Close and Near differ for forklift_diesel_cab, forklift_electric_round, forklift_gas_old, telehandler_compact, telehandler_rotating, van_city, van_large, van_medium, van_large_old, van_electric, van_old, truck_draft, van_draft, spmt. No same-stamp Far changes.
- Keep one list, regenerated after the fixes using PYTHONPATH=. python tests/test_vehicle_shapes.py --record. A new disk code alone does not satisfy check_version. Do not copy one side's JSON over the other. The 1006a wheel revision 2 distinguishes the first correction, but a second shape under that stamp needs a fresh affected module or design number. For a shared wheel fix after wheels.2 use 3. For spmt and both drafts, currently 1, use 2 if the changed geometry stays.

## Checks on the combined tree

- Built 158 designs × four distances. Compared placed widths and ground levels across 30 kinds, including 28 beyond truck and van. Width here means outer span excluding mirrors. A nominal body width, a legal width and a space allowance can differ. The arm lamps on semi_flat_long, semi_heavy_flat and semi_long_flat add 65 mm at Near. Conversely, spmt_frame.py:275 allows 130 mm each side of the bed. Its 2.69 m allowance exceeds the 2.510 m straight Near mesh.
- Ran tests/test_vehicle_sweep.py and tests/test_wheels_on_road.py together. **14 failed, 131 passed, 28 expected failures**. Twelve failures are in 9 and two in 4. The Light sweep checks hinge names, solid volumes and moving parts against their parent at ten positions. Known contacts are excluded from the findings.
- For each distinct cab in the 200 truck draws, swung the largest panel of each side door at 10% intervals through full opening at Light and Near. All 11 cab variants opened outward. The smallest mean displacement away from the centre was 44.8 mm. Far is a static shell.

### Random and loads
- Seeds 0–199 unrestricted and again holding kind=truck. All 400 layouts built, with 18 and 62 attached trailers respectively. No identical piece key at an identical position and turn within a layout. All 80 trailers had current stamps. All separately placed wheel meshes stayed in the ground band at all four distances. The 73 unrestricted trucks passed in_one_place, the held series found 174.
- Full four-distance meshes for **200/200 Random trucks**, six designs. With mirrors excluded, five exceeded the stated width by more than 30 mm at Close and Near (8 and 10). At Light only 115 still did. Another 68 had smaller excesses over 1 mm at Near, e.g. seed 55, 26 mm across the lashing rings. Far was over 30 mm narrower than stated on 84 trucks. Do not use Far for clearance. Measured from the placed vertices, with the recorder's Far shell, omitting textures.
- All four tests in test_size_with_load.py (1000d) and all 72 in test_transporter_second_lot_1000e.py passed together on the combined code across two runs. Only the moving deck case needed a retry after installing the missing pinned OpenCascade module.

## What remains unproved

- The unrestricted series covered layout, stamps, duplicate placements and separate wheels for all 200. The additional full mesh comparison on that series stopped after seeds 0–11 because van builds took several minutes each. The complete 200 four-distance Random run held kind to truck.
- Duplicate placements, the truck overlap test and moving-part sweeps cannot exclude every intersection of fixed parts or every possible option pairing. I did not establish outward travel for every hinge at Close, or prove that every new machine contact is visible.
- Local geometry review only. No Windows UI, GPU picture approval, production project replay or GitHub run. The lookup risk in 3 follows from the key and lookup order. I did not reproduce a user's saved project losing a shape.
- Reviewer identified as Codex GPT-6. The brief specified GPT-6.3 Astra · Medium. The exact active picker label and effort were unavailable. Medium looks appropriate for this review.

## Fix rows

| Finding | Owning chat | Work | Files | Size |
| --- | --- | --- | --- | --- |
| 1 | 1006a | Keep train triangle counts | tests/test_vehicle_shapes.py | S |
| 3 | 1006a | Stamp finished Random choices | truck_uses.py, spec.py, tests/test_truck_frame.py | S |
| 6 | 1006a + 0979 | Separate changed shapes and record once | kit.py, chassis/wheel.py, affected modules, tests/test_vehicle_shapes.py and its list | M |
| 11 | 1006b | Include door rails in track clearance | consist.py, train_space.py, trains/cab_box.py, trains/cab_rail.py | M |
| 8, 10 | 1006a + 0894e | Measure raised road gear | truck_space.py, bodies/gritter.py, bodies/sweeper.py, tests/test_truck_bodies_special.py | M |
| 5 | 0887 | Show van clearance with handles | van_space.py, page.py, tests/test_van_frame.py | M |
| 2 | 1006a | Clear the rear axle | bodies/suction_dig.py, truck_space.py, tests/test_truck_bodies_special.py | M |
| 7 | 0893b + 0958 | Keep lamps clear of cooling units | bodies/reefer.py, bodies/_inside.py, tests/test_closed_more.py | S |
| 4 | 0891d | Seat reduced wheels | machine_kit.py, machine_parts files in 4, tests/test_wheels_on_road.py | M |
| 12 | 0888d + machine and transporter owners | Seat tracks and wheel pairs | machine_parts/runs.py, heavy_parts/pairs.py, tests/test_wheels_on_road.py | S |
| 9 | 0891d + 0979 | Check new contacts and repair clashes | machine_parts, tests/test_vehicle_sweep.py | M |
