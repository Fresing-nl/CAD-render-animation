# 0996f – A haulier with a 60 t machine (second AI, GPT-6, 29 Dec 2026)

**Fault – separate coupling accepts a fifth-wheel load 20.4 t over the configurator’s limit.** Do not treat successful coupling or a film as transport approval. These are the app's own figures. No real machine drawing supplied, so I tried a crated machine 7 × 3 × 3 m, Weight of the load 60 t.

Main `7d54416e1`, Linux, Blender 5.2.3 Python. Seconds since process start for guide actions through the app, excluding reading and typing.

1. 3.97 empty project. 7.36 Vehicles, long distance round nose high-roof sleeper 4 × 2 tractor, permit on. At 7.39 try the combination with Low loader > Deep loader with a goose neck, Crate as above. The vehicle configurator rejects it. “The trailer rests with 32.9 t on the truck, which can carry 12.5 t”.
2. 7.56 Put the same loaded three-axle trailer down separately 25 m behind. Drive along a path > Trailer > Couple a trailer. At 8.67 “'Deep bed before the wheels, semi-trailer, 3 axles, crate' hangs behind 'Long distance, round nose, high-roof sleeper cab, 4 x 2, tractor for a semi-trailer'. Its front is lifted 0.0402 m onto the fifth wheel”. One live coupling, no overload warning.
3. Repeated the coupling from empty in 9.02 s. Under `fresing_render/`, compare `core/vehicles/trailer_space.py:1062–63` with `blender/ops_vehicle_combos.py:183–189` and `blender/vehicle_combos.py:692–702`. The latter accepts the train. I stopped using that combination.

## Fault – Size loses over half a metre of height and width

Choose Modular heavy-load trailer > Heavy modules, eight axle lines instead. Same crate. On a fresh check the configurator accepted the combination with the 4 × 2 (permit on). Model figures only, 8.3 t on the pin, 76.6 t on the lines, 24.88 t empty. I would ask the carrier to verify the tractor, trailer, distribution and permits independently.

- 4.69 s empty. Outdoor, flat terrain 160 × 160 m at 0.5 m, 5.57. Country roads (−74,0) to (74,0) at 5.89 and (0,−74) to (0,74) at 6.31. Roundabout at (0,0), diameter 44 m at 7.34. Place tractor facing east at (−42,−1.7), trailer at (−68,−1.7) by 10.48. Couple at 12.68.
- 12.69 Select both top objects. Measure, **“Size: 20.12 × 2.50 × 3.75 m”** on 39 parts. The crate alone is 3 m wide. The deck is nominally 1.175 m high plus the 3 m crate. Repeated before and after the 700 × 360 picture at 17.04 s. Crate clearly visible.
- 12.72 independent check. Take those same 39 parts, use `blender/vehicles.py:639–657` solid with near detail, transform each shape's vertices by part world matrix times placement and subtract world minima from maxima. **20.220 × 3.114 × 4.288 m** in this road pose. These are scene extents including lean, not clearance above the pavement. `blender/measure.py:1223–1242,1286–1310` reads the part meshes directly for turned parts. The trailer body has just 34 source vertices reaching 1.34 m. The displayed crate reaches Z 4.209 m. Do not copy Size to a permit or a customer picture.

## Route and picture

- First choice was test_mill.step (4.88 s) and the standard tractor (30.44 s), eight lines (30.96 s), couple (32.85 s). I found no Load choice for that imported machine. Heavy transporters > Add selected belongs to another vehicle. I went back to Vehicles > Load > Crate. The trailer choices and Weight of the load deserve an example in the guide.
- With the roads above and crate, Drive along a path at 4 m/s. At 12.41 s draw through (−42,−1.7), (−34,−2), (−26,−6), (−19,−12), (−10,−17), (0,−18.5), (10,−16), (18,−10), (21,0), (19,10), (13,18), (6,25), (2,34), (1.7,51). At 13.34 Show the room it needs, “6.41 m of room at the widest place, 5.84 m under the wheels” and “Red: 'FR road Roundabout 1' stands in its way”. Build at 15.63, 959 frames, no warning there. I could not tell which obstacle to move from that name.
- Lashing rings under Along the bed are fittings. I found no tie-down calculation. On another pass import a throwaway STEP with four orange bands at 9.22 s, couple by 13.83, Place bands over crate at 13.87. Labels > Add a label on crate, type dimensions at 13.88. At 23.38 the still looked convincing. Draw at 23.74, red for the bands at 24.54, Build at 27.09. At 27.10 they stayed at X −53.87 m through frames 1, 479 and 959 as the trailer drove off. Place alone gives no attachment.

## Fault – Show the room it needs marks the trailer's own fittings red

- Fresh run, empty 3.21 s, terrain 4.12, roads 4.38 and 4.81, roundabout 6.03. At 7.47 use 10 m ring and turn off splitter islands. Tractor 10.16, trailer with rings 10.31, couple 12.35. For a moving illustration use library Flat bars fixed to the trailer body as four bands, at 12.49, 12.58, 12.66 and 12.76. Each has two sides 100 × 20 × 3100 mm and a top 100 × 20 × 3040 mm. Centres along the trailer at X −7.30, −5.55, −3.75, −2.00 m. The combined straight scene extents including them were 20.220 × 3.135 × 4.302 m.
- 13.01 Draw as before but replace the four clicks between the start and (0,−18.5) with (−31,−1.6), (−24,−1.8), (−18,−4), (−13,−10), (−8,−15). 13.82 Show the room it needs. “Red: 'Flat bar 4', 'Flat bar 7', 'Flat bar 10' and 9 more stand in its way”. All red face centres were back at the start, X −56.63 to −51.12 m. Repeat without the bars, same road and path, 16.98 s, no red, same 6.53 m sweep and 5.95 m under wheels.
- 16.55 Build. At 19.05 checked every one of 971 frames. All twelve bar origins stayed within 0.021 mm of their fixed positions relative to the trailer. `blender/combo_room.py:94,172–193` excludes moving names via `vehicle_combos.py:1232–38`. `ground_drag.py:140–158` follows children, missing the Fix it to relation.
- Frame 479, high three-quarter view on the turn, Add a label on the crate. At 31.09 s checked the 960 × 540 PNG. Four bands and “60 t | straight: 20.22 x 3.13 x 4.30 m” readable. Manually entered from the separate geometry check, no automatic update. Six CPU samples.

**Limits.** The bars illustrate the appearance only. No actual restraint design, surveyed route, axle certification or permit check. I did not establish the vehicle-page clicks in Windows. GPT-6, effort setting unavailable. The extra load and geometry checks were warranted.

## Five things that would help most

1. Repeat the tractor capacity check when coupling separate vehicles – `fresing_render/blender/vehicle_combos.py` (medium).
2. Measure the displayed vehicle and its load, including the crate – `fresing_render/blender/measure.py` (medium).
3. Count attached parts with the moving outfit in the swept path – `fresing_render/blender/combo_room.py` (medium).
4. Offer a carried STEP load and visible lashings beside Crate – `fresing_render/core/vehicles/trailer_loads/plain.py` (large).
5. Add a straight loaded size label that updates when the load changes – `fresing_render/blender/callouts.py` (medium).
