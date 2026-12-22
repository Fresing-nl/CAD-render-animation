# 0800 – the ways compared (22 Dec 2026)

## The other four pairs, and weather

Pictures: `round6_1_sand_mud.jpg`, `round6_4_sand_asphalt.jpg`, `round6_5_mud_rock.jpg`, `round6_6_photos.jpg` (today's app left,
new right), `round6_7_weather_and_views.jpg` (rain, snow, a shore, eight grounds, EEVEE, the solid view).

### Measured

Same machine, picture size and rules as below: seconds, best of 3, one render at a time, in one go. The machine drifts by up to
15 %, so a few % mean nothing.

| View | sand – mud: `main` / **new** | sand on asphalt | mud – rock | two photo grounds | Limit |
| --- | --- | --- | --- | --- | --- |
| Eye height | 5.5 / **4.5** (0.82 x) | 5.9 / **5.2** (0.88 x) | 6.1 / **4.7** (0.77 x) | 7.7 / **7.1** (0.92 x) | 1.25 x |
| Near, camera at 1.5 m | 8.2 / **6.7** (0.82 x) | 8.1 / **7.1** (0.88 x) | 8.8 / **7.6** (0.86 x) | 10.4 / **10.1** (0.97 x) | 1.25 x |
| From a crane | 6.6 / **5.1** (0.77 x) | 7.5 / **5.6** (0.75 x) | 8.7 / **5.3** (0.61 x) | 11.7 / **9.5** (0.81 x) | 1.1 x |
| At 1 m | 8.8 / **7.3** (0.83 x) | 8.8 / **7.5** (0.85 x) | 9.4 / **7.5** (0.80 x) | 11.3 / **10.0** (0.88 x) | 1.5 x |

The first two pairs with the finished code (best of 2, `main` not timed again): sand – dirt 5.5 / 7.5 / 6.0 / 8.1 s, gravel – grass
5.8 / 9.0 / 5.8 / 11.1 s (same order of views): at most 1.12 x round 5's `main` numbers. A stroke, brush 2 m / 8 m: 29 / 50 ms, the
longest 70 ms. Saved project 1.9 MB. The app's ground pictures: 14.2 MB.

### What was found and changed

- **Rock** is now big slabs with layers and mostly shut joints (cells before); mud lies in its cracks. **Mud** has lumps, crumbs, dark wet places.
- **Sand on asphalt or concrete** is blown over it in streaks. Beside grass or rock a made ground keeps its painted edge exactly.
- **Eight grounds at once** came past Cycles' limit of shader parts (106 of 64: parts would be left out). Each ground is now one matt
  and one mirroring shader instead of a Principled BSDF that is only used where it is wet.
- **Snow and puddles** were cut off along straight lines: the weather's pattern was read from each terrain tile's own corner. On the
  terrain it now follows the world. The grass and the stones get wet and snowy too.
- **Photo grounds** needed no change. They look a little darker and stronger than today: dry ground no longer has a shine over it.

## Round 5: sharp at 1 m, real blades, no repeat from the crane

Pictures: `round5_2_sand_dirt.jpg`, `round5_3_gravel_grass.jpg` (round 4 left, round 5 right).

### Measured

Same machine, picture size and rules as below; seconds, best of 3 each, all in one evening, one render at a time. The machine
drifts by up to 15 %, so a few % mean nothing.

| View | sand – dirt: `main` / round 4 / **round 5** | gravel – grass: `main` / round 4 / **round 5** | Round 5 against `main` | Limit |
| --- | --- | --- | --- | --- |
| Eye height | 5.2 / 4.3 / **5.2** | 6.6 / 4.5 / **5.2** | 1.00 x, 0.79 x | 1.25 x |
| Near, camera at 1.5 m | 7.8 / 6.2 / **7.4** | 8.6 / 7.4 / **9.1** | 0.95 x, 1.06 x | 1.25 x |
| From a crane | 6.3 / 5.2 / **5.5** | 8.1 / 5.1 / **5.4** | 0.87 x, 0.67 x | 1.1 x |
| At 1 m | 8.7 / 6.5 / **6.8** | 9.9 / 9.6 / **10.2** | 0.78 x, 1.03 x | 1.5 x |

Round 5 is slower than round 4 in every view (4 – 23 %): the price of the grain picture and the lawn. Saved project 1.9 MB. A
stroke, brush 2 m / 8 m: 22 / 57 ms (`main` 5 / 10), the longest 68 ms. The app's ground pictures: 14.0 MB (round 4: 13.7).

### What each technique did

| Technique | Result |
| --- | --- |
| **A fine grain picture over every ground near the camera** ([detail textures](https://gamedeveloper.com/programming/detail-textures), [in Unreal](https://dev.epicgames.com/documentation/unreal-engine/adding-detail-textures-to-unreal-engine-materials), [Frostbite's terrain](https://www.advances.realtimerendering.com/s2007/Andersson-TerrainRendering(Siggraph07)-CourseNotes.pdf)) | Built: one small picture (`fine.webp`) for all grounds, its own size and strength for each |
| **A lawn of short real blades between the tufts** ([grass in patches](https://www.cg.tuwien.ac.at/research/publications/2013/JAHRMANN-2013-IGR/JAHRMANN-2013-IGR-paper.pdf)) | Built, up to 6 m from the camera |
| **The grass as one mesh instead of copies** (measured here) | Built: the 1 m view 12.9 → 10.4 s. Copies that overlap this closely are slow to search |
| **Fewer, larger pieces of lawn** (measured here) | Built: another 10.4 → 8.9 s |
| **A cheaper material on the blades** | Dropped: 12.7 against 12.9 s |
| **Far pictures without a repeat inside** ([ways to hide a repeat](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.4/manual/Shader-Graph-Sample-Terrain-Solutions.html), [by-example tiling](https://jcgt.org/published/0011/03/05/paper-lowres.pdf)) | Built ahead of time by the tile maker: 3 x 3 tiles laid from turned pieces. Nothing extra to work out in a render |

The sources were read as search summaries only.

## Round 4: quicker, and what was still wrong in round 3

Pictures: `round4_2_sand_dirt.jpg`, `round4_3_gravel_grass.jpg` (round 3 left, round 4 right).

### Measured

Same machine, picture size and rules as below. Seconds; `main` = best of 6, rounds 3 and 4 = best of 3, all in one evening,
one render at a time. The machine drifts by up to 15 %, so a few % mean nothing.

| View | sand – dirt: `main` / round 3 / **round 4** | gravel – grass: `main` / round 3 / **round 4** | Round 4 against `main` | Limit |
| --- | --- | --- | --- | --- |
| Eye height | 5.0 / 5.5 / **5.0** | 6.0 / 6.0 / **5.1** | 1.00 x, 0.85 x | 1.25 x |
| Near, camera at 1.5 m | 7.6 / 9.4 / **6.3** | 9.1 / 9.3 / **7.6** | 0.83 x, 0.84 x | 1.25 x |
| From a crane | 6.9 / 6.1 / **5.0** | 8.0 / 5.9 / **5.5** | 0.72 x, 0.69 x | 1.1 x |
| At 1 m | 8.8 / 9.7 / **7.0** | 9.8 / 10.1 / **9.0** | 0.80 x, 0.92 x | 1.5 x |

Saved project: 1.8 MB, as `main` (round 3: 2.3). A stroke, brush 2 m / 8 m: 22 / 41 ms (`main` 5 / 10); the first stroke of a
new ground 0.05 – 0.08 s. Limit + 0.1 s.

### Where the time went, and what each technique did

In round 3's near view of sand – dirt a plain grey ground takes 4.0 s; the ground's shader added 4.5 s, the clods and relief 0.2 s.
One picture look-up is only about 0.35 s: the rest was some ninety small sums at every sample. Round 4's shader adds about 2.7 s.

| Technique | Result |
| --- | --- |
| **One ground per sample, by a toss** ([stochastic texture filtering](https://arxiv.org/pdf/2305.05810), [terrain with stochastic sampling](https://ensapra.com/2023/06/texturing-the-world)) | Built. A sample never works out two grounds; the samples average to the mix. It also gives sand its dusting of single grains |
| **Leave out the side a mix does not show** ([Blender manual](https://docs.blender.org/manual/en/latest/render/cycles/optimizations/nodes.html)) | Built, now for every choice: near or far, wet or dry, which ground |
| **Sums once per terrain point instead of at every sample** (own idea) | Built: heights, borders and worn or damp tones are stored on the terrain |
| **A plain colour for light that bounces off the ground** (usual in film renderers) | Built: no picture is read for it |
| **A simple matt shader where it is dry** | Built: the full shader cost 0.8 s more |
| **Lay the picture a second way to hide its repeat** ([tiling and blending](https://unity.com/blog/engine-platform/procedural-stochastic-texturing-in-unity), [hex tiling](https://jcgt.org/published/0011/03/05/paper.pdf)) | Built in its simplest form: two ways, one read per sample. Three ways as in the papers cost more than they show |
| **Rougher reading of the pictures** ("Closest") | Dropped: no gain |
| **Blender 5.2's texture cache** ([article](https://digitalproduction.com/2026/05/12/blender-5-2-lts-targets-texture-heavy-renders/)) | Not tried: it saves memory for very large pictures, ours are small |

### What changed in the look

- **Sand** thins out to single grains instead of flaking like plaster; clods are rounded lumps of soil, not slabs; the ripples are gone but for traces.
- **Borders** wander, with sharp and wide stretches and loose patches. A painted path stays whole ([wind-blown sand](https://pubs.usgs.gov/gip/deserts/eolian) as the example).
- **Grass:** tufts take the colour of the ground they stand on, grow in clumps, get smaller and fewer with distance, and let the
  sun through ([how a game does it](https://github.com/2Retr0/GodotGrass)). Bare spots are soft.

The sources were read as search summaries only.

# Round 3

**Result: C + D + E is built.** Real tufts, stones and clods near the camera (C), true relief close by (D), and a ground
that costs far fewer look-ups (E). B is not needed any more and blurs near the camera; F is dropped. That differs from
the lead's guess (B + C): E alone brought the cost down, so B's one advantage, speed, no longer pays for its blur.

Pictures: `ways_2_sand_dirt.jpg`, `ways_3_gravel_grass.jpg` (one row a way; eye height, near, crane).
Prototypes: `ways.py`. Round 2 beside round 3: `round3_2_sand_dirt.jpg`, `round3_3_gravel_grass.jpg`.

## Measured

4-core web machine, Cycles on the processor, 960 x 540, 24 samples, one render at a time. Seconds, best of 2 (A: of 3), in the
order eye / near / crane. The machine drifts by up to 15 % between runs: small differences between rows mean nothing.

| Way | sand – dirt | gravel – grass | Project saved (compressed) | Most memory |
| --- | --- | --- | --- | --- |
| `main` (before 0800) | 5.0 / 7.2 / 6.6 | 6.2 / 8.7 / 7.2 | – | – |
| A · as round 2 | 8.8 / 13.0 / 11.9 | 8.1 / 10.6 / 10.3 | 6.4 MB on a bare site | not measured |
| B · painted once | 3.9 / 4.7 / 5.2 | 3.3 / 4.9 / 5.0 | 9.2 MB | 0.81 – 0.89 GB |
| C · real things (on E) | 5.9 / 8.9 / 6.6 | 5.8 / 10.5 / 6.2 | 0.6 MB | 0.80 – 0.89 GB |
| D · real relief (on E) | 6.5 / 9.4 / 6.8 | 5.5 / 7.5 / 6.1 | 0.6 MB | 0.94 GB |
| E · fewer look-ups | 5.2 / 8.0 / 6.2 | 4.8 / 7.1 / 5.5 | 0.6 MB | 0.73 – 0.83 GB |
| F · border strips | 4.2 / 5.5 / 5.2 | 4.1 / 5.2 / 5.5 | 1.2 MB | 0.86 – 0.92 GB |
| **C + D + E, built** | see below | see below | 0.6 MB | 0.91 GB |

- The project is the test crane on a 64 m site; "bare site" = a 128 m site without a machine. B's pictures could be left out of the
  file and painted again at every open (2.4 s here), so its size is a choice, not a limit.
- Memory is the whole program's highest, Blender included.
- B, F and E were measured before the node trees were made smaller; the pictures did not change by one digit.
- **3D view:** the same for A, C, D, E and F – pieces and relief are for renders only, the solid view is untouched. B would
  need its pictures in the solid view too. Speed on a graphics card can only be measured on the owner's PC.

## What each way cannot do

- **A · as now.** Slow, and what shows is a cross-fade: no thickness, no edge.
- **B · painted once.** The quickest. At 4 cm a point the ground is a blur as soon as the camera is within some 5 m. Sharp
  at 1 m needs about 2 mm a point: a 64 m site would be about 1,000 million points instead of 1.8 million. It must also be painted
  again after every stroke.
- **C · real things.** Gives grass its real end. Costs most in the near view of grass. On sand – dirt it adds little by itself.
- **D · real relief.** Gives sand its thickness and the clods their shadow. Only worth it within 4.5 m. Nothing for gravel – grass.
- **E · fewer look-ups.** Saves a third of A's time in the near view and about half from the crane. Flat close by.
- **F · border strips.** Quick, but the strip shows as a band with an edge of its own, it repeats, and it folds over itself in
  tight bends (the black spikes; a finished version could hide those). Every pair of grounds needs its own strip: 28 pairs.

## What is built

- Each ground has one picture of colour + the **order** in which its spots give way, one of relief, and one small picture for
  far away. Far ground takes only the small one; the app chooses this itself, by how much ground one picture point covers.
- A ground that does not show at a spot costs only its order, not its relief.
- Tufts, stones, clods and relief follow the same formula as the picture, so they stand exactly where it shows that ground.
  They are made when a render starts and are never in a saved project.
- Worn, damp, stony and bare places over 2 – 40 m come from the place in the world: no repeat.

## Against the limits

Measured last, with the finished code, one render at a time, `main` (this branch's starting point) and round 3 in turn, best of 3:

| View | sand – dirt: `main` → round 3 | gravel – grass: `main` → round 3 | Limit |
| --- | --- | --- | --- |
| Eye height | 5.3 → 6.0 s (1.13 x) | 5.3 → 5.9 s (1.11 x) | 1.25 x |
| Near, camera at 1.5 m | 7.5 → 8.2 s (1.09 x) | 8.0 → 9.1 s (1.14 x) | 1.25 x |
| From a crane (ground far) | 6.1 → 6.1 s (1.00 x) | 8.0 → 5.8 s (0.73 x) | 1.1 x |
| At 1 m | 8.0 → 7.9 s (0.99 x) | 8.9 → 9.3 s (1.04 x) | 1.5 x |

| Other | `main` | Round 2 | Round 3 | Limit |
| --- | --- | --- | --- | --- |
| Saved project (bare 128 m site, 3 grounds), uncompressed | 1.8 MB | 9.8 MB | 2.3 MB | + 1 MB |
| The same, compressed | 0.19 MB | 6.4 MB | 0.21 MB | |
| One stroke, brush 2 m / 8 m (middle value) | 5 / 14 ms | 25 / 67 ms | 16 / 39 ms | + 100 ms |
| First stroke of a ground the site did not have | not measured | 0.2 s | 0.07 – 0.12 s | + 100 ms |
| Once, when a render starts | – | – | + 0.6 s | |

- Each further ground painted adds about 0.2 MB (uncompressed): a site with all eight comes near + 1.5 MB – an estimate, not measured.
- The app itself carries 13.7 MB of ground pictures (24 files). A copy that leaves the PC (travel check) takes along those it uses.

## How others do it

Read as search summaries and documentation pages, not tried here.

- **A, E:** blending by height is the standard way in games; the same sources limit the number of grounds a point looks up.
  [Texture splatting](https://en.wikipedia.org/wiki/Texture_splatting) ·
  [height blending in Blender](https://blenderartists.org/t/gamedev-net-article-on-more-advanced-terrain-texture-blending-possible-in-bge/581301) ·
  [more than 4 layers in Unity](https://medium.com/@sinitsyndev/removing-the-4-layer-limit-for-height-based-blending-in-unity-terrain-urp-c0ba85444f58)
- **B:** Unreal's Runtime Virtual Textures paint the mixed ground once and read it back.
  [Performance](https://mythiclemon.com/articles/runtime-virtual-texture-landscape-performance-ue5/) ·
  [how they work](https://alchemy-fox.de/blog/en/posts/runtime-virtual-textures.html)
- **D:** Blender 5.0 made adaptive subdivision a normal part of
  [Cycles](https://developer.blender.org/docs/release_notes/5.0/cycles/). Not used: it cuts whole tiles, ours only the squares near the camera.
- **Yardsticks for the look** (linked only, never copied): [dirt](https://polyhaven.com/a/dirt_aerial_02) ·
  [grass and rock](https://polyhaven.com/a/aerial_grass_rock)
