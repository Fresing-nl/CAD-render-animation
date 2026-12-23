# 0631e – Round 2: falling water made of drops (21 Dec 2026)

Findings only, no app code. Same test valley, camera and light for both routes: a 2 m fall over a rock step with three stones in its lip,
stones at its foot, wet rock behind it; further down a 1 m weir. Pictures and clips: `img/`.

| | R1 – worked out from the time | R2 – simulated once, played in a loop |
| --- | --- | --- |
| Whole fall | `r1_fall.jpg` | `r2_fall.jpg` |
| Foot, close | `r1_foot.jpg` | `r2_foot.jpg` |
| Weir | `r1_weir.jpg` | `r2_weir.jpg` |
| 3 s clip, 640 x 360 | `r1_fall_clip.mp4` | `r2_fall_clip.mp4` |
| Lighter level (Simple) | `r1_simple_fall.jpg`, `r1_simple_weir.jpg` | – |
| EEVEE | `r1_fall_eevee.jpg` | – |

Without falls: `none_*.jpg`. R2 made higher / wider: `r2_stretch_test.jpg` (as made, 1.5 x, 2 x as high, 1.5 x as wide).

## What each one is

- **R1:** every drop's start, throw, size, hit on the rock and splash is worked out once (1.0 million drops, about 200,000 in the air at a time;
  60 % hit rock); a Geometry Nodes tree plays them from the time. No simulation, no bake, no file. Ready in 24 – 29 s here (weir 11 s).
- **R2:** Blender's liquid simulation (cells of ~4.5 cm; 27 min for the fall, 29 min for the weir on 4 cores), packed into one 3 s loop.
  Mist, rock and the lip's water are R1's: the simulation makes no fine mist.

## What still looks fake

- **R1:** the falling water is very even, like heavy rain from side to side – too few thick ropes and holes –, and the foot boils too little.
- **R2:** it falls in four narrow streams with bare rock between them; up close single drops look like white beads. At the weir there is a hard
  dark line between the slope and the foam: the simulated foam starts too far down and does not roll.
- **Both:** the test valley's grass slope is plain; that is the prototype's ground, not the app's.

## Cost in Cycles

1600 x 900, 32 samples, 4-core test machine without a graphics card; each picture rendered once.

| | Without falls | R1 Detailed | R1 Simple | R2 |
| --- | --- | --- | --- | --- |
| Whole fall | 126 s | 378 s (3.0 x) | 258 s (2.0 x) | 266 s (2.1 x) |
| Weir | 63 s | 159 s (2.5 x) | 156 s (2.5 x) | 159 s (2.5 x) |
| Foot, close | 148 s | 1,079 s (7.3 x) | not measured | 788 s (5.3 x) |

- Simple = a third of the drops, 1.5 x as big, fewer and larger mist puffs. It helps at the fall, **not at the weir**: there the time does not go
  into the drops. Not looked into further.
- Close to the foot is expensive in both: many see-through layers (mist, splashes) behind each other. The build has to bring this down.
- EEVEE, R1: 475 s at 16 samples, drawn by the processor – says nothing about a graphics card. Nothing is black at the lip. EEVEE shows round
  drops instead of streaks (no motion blur in this set-up), so the water looks thinner than in Cycles.

## Limits

| | R1 | R2 |
| --- | --- | --- |
| Another height, width, rock | worked out again for the site | belongs to the rocks it was made for |
| File | none | fall 44 MB, weir 25 MB |
| Loop | none needed in the app, the time runs on (the clip jumps a little in the pool when a player repeats it) | crossed over during 1 s; the last-to-first step changes the picture 1.4 x as much as a normal step |

R2 used where it was not made, share of drops inside the rock: as made 8.5 %, moved 0.25 m 12.5 %, moved 0.5 m 21.3 %, mirrored 14.3 %, 0.8 x as wide 9.1 %,
1.25 x as wide 27.5 %. Without rocks 1.5 x as high still looks right; at 2 x the streams are straight columns and the splashes fly too high.

## My pick

**R1**, Detailed and Simple. It fits every river, height and stone the user makes, needs no file and no waiting for a simulation. For the build, taken from
what R2 does better: thicker ropes and holes in the falling water, and a foot that heaves and splashes off the stones.

## For the lead

- **If R2 is picked, how does it ship?** 25 – 45 MB per simulation, and one simulation fits one set of rocks: it would be ready-made falls (rocks
  included) in the assets pack, not something for any river. Too big for the app itself.
- **Proposed follow-up task: water that reacts to what is in it** (the owner's question, 21 Dec: "Does this water interact with objects like if a
  vehicle were to drive through the river?"). Today it does not: ponds, rivers and falls have no link to vehicles or parts, and neither 0598 (vehicles)
  nor 0631 plans it; 0597's wake is for ships on the sea. To look into, pictures first:
  1. a bow wave, a V-shaped wake and foam round wheels, legs and standing things, following the vehicle's path;
  2. drops thrown up by the wheels, by speed and depth – R1's drops can be reused: start = the wheel, not the lip;
  3. wet tyres and body up to the water line, dripping and wet tracks on the bank after the crossing;
  4. a warning when the water is too deep for the vehicle;
  5. cost: worked out at Build from the vehicle's path, only near the vehicle and the camera, with Simple / Detailed.
  Waits for: the picked look of 0631e, and 0598's drive core and vehicle rig (V0, V1). Suggested: a study with pictures, Opus · High.

## Not done

No app code, so no app tests ran. R1 Simple was not rendered at the foot; R2 has no Simple level and no EEVEE picture. R2's simulation files are not in the
repository (too big); `sim.py` and `compact.py` make them again.
