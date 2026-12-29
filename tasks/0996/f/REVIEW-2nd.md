# 0996f – A haulier with a 60 t machine (second AI, GPT-6, 29 Dec 2026)

**Fault – two ways to choose the same outfit disagree by 20.4 t at the fifth wheel.** Do not treat successful coupling or a film as transport approval. These are the app's own figures. No real machine drawing supplied, so I tried a crated machine 7 × 3 × 3 m, Weight of the load 60 t.

Main `7d54416e1`, Linux, Blender 5.2.3 Python. Seconds since process start for guide actions through the app, excluding reading and typing.

1. 3.97 empty project. 7.36 Vehicles, long distance round nose high-roof sleeper 4 × 2 tractor, permit on. At 7.39 try the combination with Low loader > Deep loader with a goose neck, Crate as above. The vehicle configurator rejects it. “The trailer rests with 32.9 t on the truck, which can carry 12.5 t”.
2. 7.56 Put the same loaded three-axle trailer down separately 25 m behind. Drive along a path > Trailer > Couple a trailer. At 8.67 “'Deep bed before the wheels, semi-trailer, 3 axles, crate' hangs behind 'Long distance, round nose, high-roof sleeper cab, 4 x 2, tractor for a semi-trailer'. Its front is lifted 0.0402 m onto the fifth wheel”. One live coupling, no overload warning.
3. Repeated the coupling from empty in 9.02 s. Under `fresing_render/`, compare `core/vehicles/trailer_space.py:1062–63` with `blender/ops_vehicle_combos.py:183–189` and `blender/vehicle_combos.py:692–702`. The latter accepts the train. I stopped using that combination.

## Fault – Size loses over half a metre of height and width

Choose Modular heavy-load trailer > Heavy modules, eight axle lines instead. Same crate. On a fresh check the configurator accepted the combination with the 4 × 2 (permit on). Model figures only, 8.3 t on the pin, 76.6 t on the lines, 24.88 t empty. I would ask the carrier to verify the tractor, trailer, distribution and permits independently.

- 4.69 s empty. Outdoor, flat terrain 160 × 160 m at 0.5 m, 5.57. Country roads (−74,0) to (74,0) at 5.89 and (0,−74) to (0,74) at 6.31. Roundabout at (0,0), diameter 44 m at 7.34. Place tractor facing east at (−42,−1.7), trailer at (−68,−1.7) by 10.48. Couple at 12.68.
- 12.69 Select both top objects. Measure, **“Size: 20.12 × 2.50 × 3.75 m”** on 39 parts. The crate alone is 3 m wide. The deck is nominally 1.175 m high plus the 3 m crate. Repeated before and after the 700 × 360 picture at 17.04 s. Crate clearly visible.
- 12.72 independent check. Take those same 39 parts, use `blender/vehicles.py:639–657` solid with near detail, transform each shape's vertices by part world matrix times placement and subtract world minima from maxima. **20.220 × 3.114 × 4.288 m** in this road pose. These are scene extents including lean, not clearance above the pavement. `blender/measure.py:1223–1242,1286–1310` reads the part meshes directly for turned parts. The trailer body has just 34 source vertices reaching 1.34 m. The displayed crate reaches Z 4.209 m. Do not copy Size to a permit or a customer picture.
