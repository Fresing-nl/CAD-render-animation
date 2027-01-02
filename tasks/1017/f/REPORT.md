# 1017f – Accessories fixed for real

## Design

The worker owns the cab fittings, their layout, the eight sets on the vehicle page, tests, pictures and documentation. Two read-only checks compare the renders against the linked references. The reviewers draw nothing and change no files. The cab supplies the roof crown and hatch limits, in metres. Only the chosen accessory ids and options use the existing truck lists.

## What to try

Open a public truck in **Change… → Things**. Pick Night, take off the low lights, then press Back twice. Lock the roof and change sets. For a fit refusal try a five-light sign on the high round cab, or a ladder on the short day cab. The original body, axle choices and load stay put. Choosing Plain fleet clears optional fittings. A permit and the body's working equipment keep priority.

The twelve new choices are four round driving lights, oval work lights, LED strip, light box, light box with five spots, marker rail, twin radio aerials, rear work lights, front roof beacons, low driving lamps, grille markers and guarded mirrors. The sets are ordinary edits to the existing lists and slots. There is no stored set or new project field. Random version 7 uses the job, cab finish and fleet choice. Previous random tables stay available. Automatic amber lights need working equipment, a job that uses them or a permit. A user can still deliberately select a beacon.

## What holds what

- The roof shoes follow the roof crown and slope. The bar returns outboard of the hatch. Horn pipes, leads, grommets, rubber, flanges, bolts, clamps, stays and pivots are pictured in [the line-up](README.md). Their sizes and hidden routes are inferred from the [references](REF.md).
- The cab carries the roof, side ladder and rear-wall fairings. The mirror slots travel on the doors. The marker boards and grille lamps use the service hatch where it moves. The bumper rails, stack and chain rack stay with the chassis. The cab with a bonnet keeps its own motion rules.
- The tank tread, box, chain rack and high stack now have additional supports or fasteners. The side exhaust already has two arms and straps, the tank skirts have stays and bolts, chains alternate on hooks and wheel covers have supports. The frame, axle and fender design stay with 1017d.
- Existing shapes have local revision numbers so an older mesh in the shape cache does not supply a new fitting. The app release number is unchanged.

## Independent looks

1. The first comparison with the real trucks picked out flat lamp faces, bright horn mouths, feet sitting level on a sloping roof and front supports ending short. I added reflector cells, dark throats and profiled feet. The mounting cleats now reach the backing sheet and the low guard has triangulated supports.
2. The second comparison found the ladder's front plate straddling a quarter-window seal. Both plates now use the strip between glass and locker. A ladder needs 450 mm between its fixing centres. The second eye also asked for a fresh roof view, a wider visor view and a higher camera at the steps.

Both reviewers, `first_eye` and `second_eye`, worked read-only. Neither drew, edited or merged anything. The earlier white roof view in Progress is an intermediate stage. [The later view](revised.jpg) shows what changed. A further look at the town truck revealed lights in front of the number plate. The test also found the electric cab. They now carry two short rails with the plate between them. The rail sits higher on the site and square-front cabs.

## Measurements and checks

Cloud Linux, Intel Xeon Platinum 8573C, four CPU cores available to the job, Blender 5.2.3 Python module, CPU rendering. The machine was shared with tests. These are local observations.

- Calls to the registered Blender operator for the eight sets on the same public site truck took 0.039 to 0.254 seconds per selection in background mode. The choice text took 738 to 877 characters. This includes the page update, not a live preview render. Back restored the starting truck every time. The new tour check and PC check line both ran directly.
- A separate sweep on all 19 standard cab sizes started with empty accessory lists. Of 228 individual choices, 205 fitted and 23 gave reasons. All 322 rubber seats on the accepted new roof fittings straddled the surveyed surface. The largest distance from any seat vertex to that surface was 7.35 mm or less, including the rubber thickness. The sweep and 152 set and Back checks took 53.0 seconds.
- The initial hatch clearance test exposed the rail over the opening. The mirror guard first exceeded the mesh limits on three types. Sizing the loop to the upright and reducing it with the mirror fixed that. A separate run checked all 32 applicable combinations of the selected mirror, visor, step and deflector designs on the six cab families at Near, Light and Close-up.
- Random truck suite, 29 passed. After refining the fleet rule I reran the random and door tests, including right-hand drive, and checked version 7 against the recorded 400-truck sample again. The earlier checksums remain unchanged.
- The guide built. The tooltip report found zero missing. Guide questions, source and Client view checks passed. The first combined run flagged the undo declaration and an overlong favourites label. The preview button now shares the other vehicle page buttons' exception because it changes only the pending truck. The corrected undo and function list runs passed, including the function snapshot regenerated with `tests/test_functions_split.py --write`. The saved field check returned OK.
- Final local accessory and equipment run, 68 selected tests passed in 93.55 seconds. This includes the new plate clearance test. The complete desktop and GitHub suites are pending the owner’s decision.
- The [review page](README.md) contains 32 cab views at 480 × 480 and twelve close-ups. The 44 JPEGs total 1,648,687 bytes. The largest is 52,344 bytes. All local links and images were checked.

## Still for the lead

The line-up uses the app's public trucks, Close-up geometry, studio light, simplified paint and blank plates. The first close-ups also use the app materials. The mounts and assigned movement were checked in code. The pictures do not establish clearance throughout every possible animated pose, body or optional bumper. The matching desktop Blender download returned HTTP 403. No interactive screenshot, live Ctrl+Z run or desktop tour was possible here. The page uses its existing window, and this work deletes no collections.

Started from `origin/task/1041d-one-truck` at `c7b0dc416` with the brief on main at `922095a16`. Only the task branch was pushed. Every commit uses `[skip ci]`. Awaiting the owner's picture decision before the lead runs full CI, queues or merges.

The session identifies itself as GPT-6 Codex. The geometry brief calls for GPT-6.3 Astra · High. I cannot verify the picker name or effort setting in this session. High is appropriate given the clearance defects the independent comparisons and mesh tests found.
