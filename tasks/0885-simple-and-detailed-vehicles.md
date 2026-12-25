# 0885 – Simple and detailed: every vehicle for close-ups, for traffic and for the distance

**Started by:** owner, 25 Dec 2026: "Vehicles should have simple and detailed versions. Think of close in view, traffic vehicles and such (the same for other vehicles)."
**Who:** worker · **Model:** Opus · effort High (render time, memory) · **Status:** waits for 0883a on `main` (same files) · **The table and the depth rule below hold now, for every vehicle task**
**Area:** `core/vehicles/bake.py`, `far.py`, `blender/vehicles.py`, its rows on the vehicle page, tests, PC check, tour stop, guide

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

## What this task makes

1. **A choice per vehicle:** Automatic · Close-up · Normal · Traffic. **For the project:** "Traffic never better than …" and "Nothing better than …" for a slower PC. Vehicles placed in numbers (roads, car parks) start as Traffic, one placed by hand as Automatic; one of the street can be made the main one with a click.
2. **Automatic** goes by size in the camera's picture, for the whole film: a vehicle that comes close in one shot is Close-up there. No visible jump inside a shot: the better level is chosen for the whole shot, or changes where it cannot be seen. The 3D view works with Normal at most, unless one asks for more.
3. **Close-up is only made and loaded when a picture needs it,** and shared by module (0883a).
4. **Traffic vehicles are cheap to move:** 200 driving, with wheels, steering, trailers and lamps, no Python while playing.
5. The 3D page takes Traffic or Normal, by size.
6. A page for the owner's OK: one truck, one trailer and one van at all four levels, each from the distance it is meant for and beside each other from close by.

**Measure:** 1 Close-up + 20 Normal + 200 Traffic + 500 Far in one street: time to place, a frame while playing, render time, memory; the same with everything at Normal. Web machine; the owner's PC by a Heavy PC-check line.
**Done when:** the numbers above, an older project unchanged, tests, his OK, one green `[full run]`, queued.
