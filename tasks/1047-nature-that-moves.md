# 1047 – Nature that moves: plants in the wind, birds, fish (lead, 2 Jan 2027)

**His words:** "And can we have animated plants, trees etc. That move with the wind or if something touches it? And further work on background animals like birds and fish in the ocean. These for not fresing render and game/Simulator." (The lead reads "not" as "both".)
**The game has its own two tests** (T0101 plants, T0102 animals, in The-Open-World). Shapes and the tables of how things move are made here once, without Blender, so that the game can take them.
**Animals:** study 0806 is done (22 December): `tasks/0806-study-animals.md`, its code in `tasks/0806/`, four clips. He has not answered its pick page; he now asks for more of it, so **its recommendations hold:** made by ourselves · birds first, then fish, then the far-off farm · two levels · **off as standard** · one button "Add life", one slider, one list.

| Part | What | Starts from | Branch |
| --- | --- | --- | --- |
| **a** | Plants that bend: wind, and what touches them | `origin/task/1043e-green` (its plants), `main` merged in when 1041f has landed | `task/1047a-plants-that-bend` |
| **b** | Life: the core, gulls in the air, birds that sit and fly up | `main` | `task/1047b-birds` |
| **c** | Under water: shoals, single fish, a seal, crabs, weed that swings | waits for b's "CORE STANDS" | `task/1047c-fish` |
| **d** | The farm, far off: cows with a better head and legs, sheep, crows | waits for b's "CORE STANDS" | `task/1047d-farm` |

**Who:** second AI, one new chat a part · **Model:** GPT-6.3 Astra · High · do not queue: the lead does · `[skip ci]` in every push, **no `[full run]` before his answer** · report in `tasks/1047/<part>/REPORT.md` · clips and page: `tasks/1047_page/<part>/` after `tasks/OWNER-PAGES.md`, each clip also as mp4 in `Fresing-nl/fresing-render-clips`, branch and folder `1047<part>`

## Rules for all

1. **The machine stays the subject.** Nothing that moves beside it may look like a mistake or a toy, or pass in front of what the film shows. Client view and lifting plans never show animals.
2. **The same film twice:** everything is worked out at Build from a number, or by nodes from the time; no Python while it plays. Undo, save, open: the same.
3. Never in the clash check, the parts list or the model update. Not in the 3D web page at first; the page says so.
4. **Judged as a clip, 10 s, beside film of the real thing** (links only) by somebody who did not build it, twice; what gives it away is mended. Stills hide what is wrong with a movement.
5. Cost beside a machine of 11,000 parts: playing speed, time of a picture, size of the project, before and after.

## a – Plants that bend

1. **One wind:** the app has wind for sea, rain and smoke (`python3 tools/notes.py weather`, `--area outdoors`, `--area sea`): the plants ask the same one. Gusts that travel over a field so that one sees them come; calm behind a building or a wood; from a breath to a storm.
2. **Each plant by what it is made of:** trunk slow and little, boughs with their own beat and a little late, twigs quicker, leaves flutter and turn their pale side; grass in waves, reed, conifers, palms, bare trees in winter, hedges stiff. 1043e turns whole plants about their foot: that stays for far away; near by it is not enough. Beats from published measurements, named.
3. **Touch:** wheels, tracks, people, a boom, a load on its hook, a cable that is dragged. Grass lies down along the path of the thing and gets up again slowly, stays flat where it is driven twice, is gone under tracks (the ruts of the app's soil come first). A branch is pushed aside and swings back. A bush gives way along a cab. **Worked out at Build from the film's own movement,** kept as a small map over time.
4. **Air from machines:** a helicopter and a fast lorry; exhaust.
5. Nothing bends through a wall, a machine or the ground; a plant close to a building swings less.
6. **Standard:** a little wind is on for new backgrounds if it costs under 5 % of a picture; old projects stay as they are. One slider in the background's panel, the rest under "More". Still pictures stay sharp: with motion blur off a frozen moment looks right.
7. Trees of 3 levels change level without a jump in their swing.
**Clips:** a field with gusts · a wood's edge in three winds · the app's excavator through high grass and along a hedge · a load set down in reed · a hundred trees from a drone. **Cost:** at most 1.10 x a picture, at most 1.25 x playing.

## b – Life: the core, and birds

0806's tasks L1 and L2, with its table of movement, its rules for keeping clear and its faults (legs like sticks close by, smooth as plastic at 4 m).
1. **The core** (`core/life.py`, `blender/life.py`): kinds are found by themselves, one file each: where it lives, path or place, table of the movement, near and far shape. Keeps clear of the machine over its whole movement, of cable, crane, load with its slings, camera and the space in front of the subject. Stored: kinds, amount, a number, what is left out. **Written down early in `tasks/1047/b/CORE.md`; as soon as gulls fly with it: push, and "CORE STANDS" in the report.** c and d start then.
2. **Gulls in the air** round ships, quays and wind turbines: flapping and gliding, into the wind (a's wind), hovering on the air over a bow or a roof, following a ship, landing on water and riding on the waves.
3. **Birds that sit:** on railings, bollards, roofs, masts, a quay's edge, on any STEP part that is flat enough (found by itself); they look round, walk a few steps, one flies up when something comes and the others after it; they come back. Gull, cormorant with wings spread, crow, pigeon; geese in a V high up.
4. **Close by better:** wing with single flight feathers at its edge, legs with joints, eye and beak; right from 4 m. Photos and drawings first, 25 of each kind.
5. "Add life" in Scene & Render: reads the scene and takes what fits; How much; the list.
**Clips:** gulls round the app's public ship · a quay where a lorry drives through sitting birds · a yard with crows behind an excavator · geese far off in the evening.

## c – Under water (after "CORE STANDS")

The camera under water is in the app (0841), the sea floor and its weed too (0805).
1. **Shoals** of horse mackerel, pouting and sprat round legs, piles and cables: turn as one, flash in the light, part for a diver, an underwater robot or a moving cable and close behind it. **Single fish** that stay by a stone: cod, wrasse, flatfish that lie in the sand and start up in a cloud. A seal that looks and goes; jellyfish; crabs and starfish that move slowly.
2. Tail beat follows speed; light and colour by depth as the sea has them; right from 1.5 m.
3. **Weed, and things on ropes, swing with the swell** (the sea's own numbers).
4. Beside survey work fish can be read as something seen there: the tooltip says so.
**Clips:** a monopile with a shoal · a cable on the bottom with flatfish · a tropical reef's fish as a look ahead, if 0805's floors allow it.

## d – The farm, far off (after "CORE STANDS")

Cows that graze, lie, get up and walk, head and front legs drawn again from photos and drawings (0806: right only from 25 m; aim 10 m) · sheep · horses · crows and gulls behind a plough · a dog only when asked for. On the place's own fields, inside their fences, off roads and out of ditches; no hoof slides on a slope. **Clips:** a meadow beside a road with a lorry passing; a dike with sheep.
