# 0885 – Simple and detailed: every vehicle for close-ups, for traffic and for the distance

**Started by:** owner, 25 Dec 2026: "Vehicles should have simple and detailed versions. Think of close in view, traffic vehicles and such (the same for other vehicles)."
**Who:** worker · **Model:** Opus · effort High (render time, memory) · **Status:** waits for 0883a on `main` (same files) · **The table below holds now, for every vehicle task**
**Area:** `core/vehicles/bake.py`, `far.py`, `blender/vehicles.py`, its rows on the vehicle page, tests, PC check, tour stop, guide

## The four levels (rule for 0836, 0883, 0884)

| Level | Name in the code | Seen from | For | Whole vehicle, triangles | What it has |
| --- | --- | --- | --- | --- | --- |
| **Close-up** | `close` (new) | 1 – 5 m | the one the film is about | truck ≤ 300,000, trailer ≤ 200,000, van or car ≤ 200,000 | everything: joints with depth, seals, bolts, springs, hoses, inside, tyre tread, small letters |
| **Normal** | `near` | 5 – 25 m | beside the machine | ≤ 60,000, as today | the same shape, small things left out |
| **Traffic** | `light` | 25 – 120 m | streets, car parks, queues | ≤ 6,000, as today | right outline, glass, paint, lamps that work, wheels that turn and steer, no inside |
| **Far** | `far` | beyond | the distance, hundreds | ≤ 300, as today | outline and colour |

- The three of today keep their names, limits and pictures. **Close-up is added above them.** Normal comes from Close-up by leaving out and thinning, so a design is drawn once.
- All four have the same size, wheels, lamps and moving parts' places: changing the level never moves anything.
- A vehicle task whose kind has no Close-up yet says so; the level above is then Normal. Vans, cars, machines (0836e, f) get it in their round 2.

## What this task makes

1. **A choice per vehicle:** Automatic · Close-up · Normal · Traffic. **For the project:** "Traffic never better than …" and "Nothing better than …" for a slower PC. Vehicles placed in numbers (roads, car parks) start as Traffic, one placed by hand as Automatic; one of the street can be made the main one with a click.
2. **Automatic** goes by size in the camera's picture, for the whole film: a vehicle that comes close in one shot is Close-up there. No visible jump inside a shot: the better level is chosen for the whole shot, or changes where it cannot be seen. The 3D view works with Normal at most, unless one asks for more.
3. **Close-up is only made and loaded when a picture needs it,** and shared by module (0883a).
4. **Traffic vehicles are cheap to move:** 200 driving, with wheels, steering, trailers and lamps, no Python while playing.
5. The 3D page takes Traffic or Normal, by size.
6. A page for the owner's OK: one truck, one trailer and one van at all four levels, each from the distance it is meant for and beside each other from close by.

**Measure:** 1 Close-up + 20 Normal + 200 Traffic + 500 Far in one street: time to place, a frame while playing, render time, memory; the same with everything at Normal. Web machine; the owner's PC by a Heavy PC-check line.
**Done when:** the numbers above, an older project unchanged, tests, his OK, one green `[full run]`, queued.
