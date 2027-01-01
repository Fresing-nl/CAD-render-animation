# 0885 – Simple and detailed: every vehicle for close-ups, for traffic and for the distance

**Started by:** owner, 25 Dec 2026: "Vehicles should have simple and detailed versions. Think of close in view, traffic vehicles and such (the same for other vehicles)."
**Two parts since 25 Dec evening: 0885a** the levels themselves, Traffic made better and a fifth level for further away – **can start** · **0885b** choosing the level in the app and by the camera – after a, and 0883b, 0887b on `main`
**Who:** worker · **Model:** Opus · effort High (render time, memory) · **The table and the depth rule below hold now, for every vehicle task**
**Area:** `core/vehicles/bake.py`, `far.py`, `blender/vehicles.py`, its rows on the vehicle page, tests, PC check, tour stop, guide

## Owner, 25 Dec evening, on the cabs' Traffic pictures: better, and one more for further away

> "Traffic, seen from 60 m, needs to be better for both. And there could possibly be one for traffic even further away."

So **Traffic gets about two and a half times the triangles**, and **"Traffic, further away"** (`distant`) comes between it and Far. The numbers are the lead's start; 0885a measures and may change them.

| Level | Seen from | Whole truck | Cab | Wheel | Body | Van itself | Whole van or car | May be off Normal's outline by |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Traffic `light` | 25 – 70 m | ≤ 15,000 (was 6,000) | 6,500 | 500 | 2,200 | 9,000 | ≤ 12,000 | 10 mm |
| **Traffic, further away `distant`** | 70 – 250 m | ≤ 2,500 | 900 | 90 | 350 | 1,000 | ≤ 1,500 | 27 mm |
| Far `far` | beyond 250 m | ≤ 300, as today | 76 | 22 | 44 | 120 | ≤ 300 | – |

Why these distances: in a picture 1,920 wide with a 40° lens one pixel is about 10 mm at 25 m, 27 mm at 70 m, 95 mm at 250 m (worked out by the lead). In 4K a pixel is half that: 0885b's choice goes by pixels, not by metres. **The outline counts, not only the number:** no hole, no spike, no bent edge, round wheels.
Where the table below still says four levels, 6,000 or "25 – 120 m", this one holds.

## 0885a – The levels: Traffic made better, one more for further away

**Status:** open – can start · **Starts from:** `main`, then merge `claude/nice-davinci-nob6wi` (0883e, holds 0883a); queues when 0883e is on `main`
**Area:** `core/vehicles/modular.py` (`LEVELS`, `Values.pick`, the limits), `bake.py`, `far.py`, `assembly.py`, `kit.light_only`, `BUDGET` in `truck_frame.py`, `blender/vehicle_pieces.py`, `blender/vehicles.py`, tests. **Beside it:** 0903a adds slots at the end of the same frame files: merge its pushes. The cabs' and the van's own Traffic shapes are 0883b's and 0887b's part 2
1. **The fifth level in the frame.** A module draws nothing new for it: it comes from Traffic by thinning, or from `distant=` where a module wants its own. Names, saved keys and pictures of today's levels stay; an older project opens unchanged.
2. **Thinning that keeps the outline:** flat stays flat, straight stays straight, a round thing keeps enough corners, no part left as a splinter; what falls below a pixel at its distance goes whole. Seen now in Traffic: wheels with eight corners, angular mudguards, a side deflector that became a spike.
3. **Check by picture, for every module there is** (cabs, axles, wheels, bodies, cranes, things, trailers, van): outline of Traffic and Distant beside Normal's, from the front corner and the side; a list of the worst twenty; mended in the frame or, where the module is at fault, in the module when its task is finished, else as a line in its brief.
4. **Measure** (web machine): 200 Traffic + 500 Distant in one street, before and after: time to place, project file, memory, a frame while playing, render time. If it costs more than a fifth in render time or memory, say so and propose lower numbers.
5. **Page for the owner's OK** `tasks/0885_page/a/`: a truck, a trailer and a van from 25, 60, 70, 150, 250 and 400 m, at the size of a film picture and enlarged, today's beside the new; and a street with all of them. Then stop: "WAITING FOR YOU:".
**Done when:** his OK, an older project unchanged, tests, one green `[full run]`, queued.

## The four levels (rule for 0836, 0883, 0884)

| Level | Name in the code | Seen from | For | Whole vehicle, triangles | What it has |
| --- | --- | --- | --- | --- | --- |
| **Close-up** | `close` (new) | 1 – 5 m | the one the film is about | truck ≤ 300,000, trailer ≤ 200,000, van or car ≤ 200,000, bus ≤ 300,000 (articulated, double-deck 400,000) | everything: joints with depth, seals, bolts, springs, hoses, inside, tyre tread, small letters |
| **Normal** | `near` | 5 – 25 m | beside the machine | ≤ 60,000, as today | the same shape, small things left out |
| **Traffic** | `light` | 25 – 120 m | streets, car parks, queues | ≤ 6,000, as today | right outline, glass, paint, lamps that work, wheels that turn and steer, no inside |
| **Far** | `far` | beyond | the distance, hundreds | ≤ 300, as today | outline and colour |

- The three of today keep their names, limits and pictures. **Close-up is added above them.** Normal comes from Close-up by leaving out and thinning, so a design is drawn once.
- All four have the same size, wheels, lamps and moving parts' places: changing the level never moves anything.
- A vehicle task whose kind has no Close-up yet says so; the level above is then Normal. Vans, cars, machines (0836e, f) get it in their round 2.

## Depth: built from pieces, not drawn on a skin (rule for every vehicle task, owner 25 Dec)

> "The vehicles should also have more depth in 3D. The blue one is the work in progress of 0883b, the grey one is a Volvo; the Volvo has a lot more 3D depth in it, so more details, like trucks have. And also the suspension of the cab etc."

(Spelling put right by the lead. He put three close-ups of 0883b's first cab beside a maker's picture of a Volvo FH Aero.)

**The difference (lead, from the pictures and `cab_kit.py` at 14:22):** ours is one smooth body with openings cut into it; grille, lamps, vents and handle lie in or on that one surface. The real one is **many pieces with a thickness of their own, in front of and behind each other,** and each edge throws a shadow.

1. **Every piece that is a separate piece on the real one is a separate piece here:** own outline, own surface (its own offset and curve, not the body's), an edge turned inwards, a gap to its neighbour, something dark behind the gap. On a truck's front: the band under the screen · the front hatch · the grille's frame, the grille, a second layer behind it, the cooler behind that · lamp housings that run round the corner · the bumper in three pieces that stands out from the hatch · the lip under it · corner deflectors with air between them and the cab · the step fairing. On the side: door with its lower part, frame, seal, wheel arch as a piece on top, side skirts, roof deflector, sun visor on its brackets.
2. **Steps in depth are measured** on the reference as the outline is: a table "piece · in front of / behind its neighbour · mm · ours". A front seen from the side and a cut through it at three heights are part of the picture set. As a start until measured: joints 4 – 8 mm wide and at least 15 mm deep, hatch over bumper 20 – 60 mm, grille 40 – 100 mm behind its frame, lamp glass to reflector 50 mm or more.
3. **Nothing is a line on paint.** A crease is a real bend with a radius, a flap has a gap all round, a handle sits in a bowl with a hand's room behind it.
4. **What is under and behind it is there:** springs, dampers, arms, brackets, hoses, cable trays, wheel housings with a liner. One must never look into an empty black hole.
5. **The test is a grey picture:** one mid-grey for everything, low sun from the side, beside the real one from the same corner. The pieces must be told apart by their shadows alone. This picture is on every page he gets, for every vehicle, at Close-up and at Normal; Normal keeps the pieces and their steps and loses the small things.
6. Triangles go to these pieces first, letters and bolts last. Rule 2 of 0883 stays: the way it is built comes from real ones; badge, name, grille pattern and lamp signature are our own; no picture of a make in the repository.

Holds for trucks (0883), trailers (0884), vans, cars and machines (0836). A sheet he has already seen (vans, forklifts) gets it in round 2.

## What 0885b makes (the app's side; after 0885a, and 0883b, 0887b on `main`)

1. **A choice per vehicle:** Automatic · Close-up · Normal · Traffic · Traffic, further away. **For the project:** "Traffic never better than …" and "Nothing better than …" for a slower PC. Vehicles placed in numbers (roads, car parks) start as Traffic, one placed by hand as Automatic; one of the street can be made the main one with a click.
2. **Automatic** goes by size in the camera's picture, for the whole film: a vehicle that comes close in one shot is Close-up there. No visible jump inside a shot: the better level is chosen for the whole shot, or changes where it cannot be seen. The 3D view works with Normal at most, unless one asks for more.
3. **Close-up is only made and loaded when a picture needs it,** and shared by module (0883a).
4. **Traffic vehicles are cheap to move:** 200 driving, with wheels, steering, trailers and lamps, no Python while playing.
5. The 3D page takes Traffic or Normal, by size.
6. A page for the owner's OK: one truck, one trailer and one van at all four levels, each from the distance it is meant for and beside each other from close by.

**Measure:** 1 Close-up + 20 Normal + 200 Traffic + 500 Far in one street: time to place, a frame while playing, render time, memory; the same with everything at Normal. Web machine; the owner's PC by a Heavy PC-check line.
**Done when:** the numbers above, an older project unchanged, tests, his OK, one green `[full run]`, queued.

## Smooth surfaces (rule for every vehicle, machine, boat and ship, owner 25 Dec, late evening)

> "There are some bumps, not fine curves. This should be made nice. And a check for these kinds of surfaces around the machine should be made."

1. **What is one even curve on the real one is one here:** no flats round a corner, no waver in an edge, no streaks or wedges in the reflection. The outline is a true curve, not a row of short straight pieces; more triangles do not cure it.
2. **Checked all round before he sees a page,** with `tools/smooth_check.py` (made by 0891b part 2; how: `tasks/0885/SMOOTH.md`). Until it is on `main`: the grey picture and one with striped light, from all sides, looked at close by. The striped picture is on his page.
3. What is meant to be uneven (welded plate, ribs, cast letters, wear) is named with its reason.
4. Everything made before this rule: `tasks/0910-smooth-surfaces-everywhere.md`.

## Everything that differs on real ones can be chosen (owner, 28 Dec 2026)

"Configurable" stands in three of his seven answers of 28 December (concrete mixer, locomotive, city bus). **For every vehicle, machine, train, boat and ship:** paint schemes and own logo (0883k), numbers and names typed by the user, parts that can be swapped (0903a), as `Field`s with plain names, so that the vehicle window draws them by
itself (`tasks/0836/PAGE.md`). Covers, flaps and doors open as parts, with something to see behind them. The full text: top of the evening part of `tasks/answers/2026-12-28.md`.
