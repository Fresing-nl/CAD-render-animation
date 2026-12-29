# 0996f – A haulier with a 60 t machine (second AI, GPT-6, 29 Dec 2026)

**Fault – two ways to choose the same outfit disagree by 20.4 t at the fifth wheel.** Do not treat successful coupling or a film as transport approval. These are the app's own figures. No real machine drawing supplied, so I tried a crated machine 7 × 3 × 3 m, Weight of the load 60 t.

Main `7d54416e1`, Linux, Blender 5.2.3 Python. Seconds since process start for guide actions through the app, excluding reading and typing.

1. 3.97 empty project. 7.36 Vehicles, long distance round nose high-roof sleeper 4 × 2 tractor, permit on. At 7.39 try the combination with Low loader > Deep loader with a goose neck, Crate as above. The vehicle configurator rejects it. “The trailer rests with 32.9 t on the truck, which can carry 12.5 t”.
2. 7.56 Put the same loaded three-axle trailer down separately 25 m behind. Drive along a path > Trailer > Couple a trailer. At 8.67 “'Deep bed before the wheels, semi-trailer, 3 axles, crate' hangs behind 'Long distance, round nose, high-roof sleeper cab, 4 x 2, tractor for a semi-trailer'. Its front is lifted 0.0402 m onto the fifth wheel”. One live coupling, no overload warning.
3. Repeated the coupling from empty in 9.02 s. Under `fresing_render/`, compare `core/vehicles/trailer_space.py:1062–63` with `blender/ops_vehicle_combos.py:183–189` and `blender/vehicle_combos.py:692–702`. The latter accepts the train. I stopped using that combination.
