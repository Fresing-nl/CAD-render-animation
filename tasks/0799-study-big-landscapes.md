# 0799 – Study: big, dense landscapes that stay fast – what "Chlorophyll Engine" and others do

**Who:** worker + the owner's PC · **Model:** Opus · effort Medium · **Status:** done – findings (the owner's PC numbers to come) · **Branch:** claude/cool-newton-illkzk
**Started by:** lead, 22 Dec 2026 (owner: "'Chlorophyll Engine' and projects like this is something to look into for improvements on background generations and performance. and live preview")
**Area:** findings only: `tasks/0799-*.md`, `tasks/0799/`; prototype on its own branch only. No app code on `main`.
**Beside it:** 0793 (engine as live preview) – hand over what belongs there. 0795 / 0796 leave alone.

**This repository is public.** Pushes to `main` touch only this task's files and its row, each `[skip ci]`.

## Goal

Know which ideas make forests, grass and terrain of kilometres run smoothly, which of them work in our 3D view and which only in an engine – and what that gives a machine standing in such a landscape.

## Background

- **Chlorophyll Engine** (Toni Macaroni, one developer, own engine; videos and posts Nov – Dec 2026): 10 million trees on 15 km². From what the lead read in search results (the pages themselves were not opened): the graphics card first skips whole cells of trees (behind hills, outside the picture), shape detail follows the size on screen, light far away comes from a coarse voxel copy of the scene. **Its source is closed**, and the maker says it stays so. **Inspiration only: nothing of it is copied or recreated from its pictures.**
- `github.com/metaphorz/chlorophyll-engine` is somebody else's three.js project inspired by it: check its licence at the source before looking at its code; describe ideas, copy nothing.
- **Ours today:** 0627 terrain in tiles, 0628 plants and rocks (camera culling, light shapes far away; 100,000 trees rendered in 79.6 s against 99.3 s without culling, web machine), 0633 (realistic outdoors, later), 0635 / 0636 (generator, real places from map data: done, waiting for picks), 0645 (photo grounds).
- Cycles and a game engine differ: Cycles hardly cares how many copies there are, but shading leaves costs time; the 3D view cares about triangles and draw calls.

## Do

1. **Read the makers' own words** (Chlorophyll's posts and videos, Unreal's foliage and landscape, The Isle, two or three open projects): each idea in two plain sentences, with a link and its licence.
2. **A table: idea × place** – our 3D view (Blender 5.2) · Cycles render · an engine window (0793): works / works partly / cannot, and why.
3. **Try the best two or three in our 3D view** on 0628's plants: for example cells skipped behind hills, three detail steps by size on screen, a flat or voxel stand-in far away. Test site 260 m and 2 km; 100,000 and 1 million plants.
4. **Measure:** pictures a second in the 3D view (web machine; a kit of at most 10 minutes for the owner's RTX 3090), a Cycles frame, memory, project size. A machine of 11,000 parts stands in the same view.
5. **Looks:** where our outdoors looks poor beside these projects – pictures side by side of our own scenes only, in words for the others: light under trees, grass edge, variety, distance haze. Input for 0633's brief.
6. **Generation:** which of their ways to place plants and rocks (by slope, water, height, distance to roads) our generator studies 0635 / 0636 do not have yet.

## Done when

- [x] the table of step 2 with sources
- [x] two or three ideas tried, numbers before and after, machine named
- [x] report: In short · recommended build tasks in order (files, model, effort) · what goes to 0633, 0635 and 0793 · at most 5 choices for the owner
- [x] this row "done – findings", pushed to `main` `[skip ci]`

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 22 Dec 2026 · Opus · effort Medium (right for this) · no subagents · no test run (findings only)

### In short

- **One idea is worth building: draw far plants in fewer, simpler pieces.** With 1 million plants on 2 km and a machine of 11,000 parts in
  view, a turn of the 3D view cost 1.9 – 3.2 s a picture (three runs) as the app draws today and 0.7 – 0.9 s with it; the machine without any plants costs
  0.63 – 0.71 s. (Test machine **without** a graphics card: only the comparison counts, not the speeds.)
- **It matters only for big sites.** 100,000 plants: a little faster on 2 km, nothing gained on 260 m.
- **Skipping what stands behind hills is not worth it**: it helps only low between hills, and adds nothing on top of the first idea.
- **A Cycles render gains nothing** (18.0 → 17.2 s, within the noise): 0628 already leaves out what the camera does not see.
- **Our outdoors looks poor through sameness, not through too few plants**: bare ground between trees, one tree size, one green, a hard grass
  edge. That is small work for 0633. Haze by distance **exists already** (Weather > Visibility).
- **The speed on the owner's RTX 3090 is not measured yet.** The kit is ready (below); its Windows start file has not been tried on Windows.

### 1. The makers' ideas

What I could open: YouTube gave the titles and maker of the two Chlorophyll videos, not their descriptions; X shows no post without scripts;
Reddit cannot be allowed for this session. So Chlorophyll's own words come **from search results' excerpts** of the posts ("excerpt" below).
Nothing was copied, no code of any of them was read.

| Idea, in two sentences | Who, source | Licence |
| --- | --- | --- |
| **Skip whole squares.** The graphics card first drops squares of trees that lie outside the picture or behind the ground, then goes finer, down to branches. What nobody sees costs almost nothing. | Chlorophyll (excerpt): [thread](https://knockout.chat/thread/90648/1), [post](https://x.com/ToniMacaroniy/status/2117711942081020027), [video](https://www.youtube.com/watch?v=VC_NUxbeA0E) | closed; the maker plans neither to sell nor to open it (excerpt) |
| **Detail by size on screen.** A tree gets as many triangles as its size in the picture deserves. The change is so small that no jump shows. | Chlorophyll (excerpt); [Godot, automatic mesh detail](https://docs.godotengine.org/en/stable/tutorials/3d/mesh_lod.html); [meshoptimizer](https://github.com/zeux/meshoptimizer) | Godot docs CC BY 3.0; meshoptimizer MIT |
| **A stand-in for a whole square.** Past a distance the single trees go and one block of small cubes (or one merged shape) stands for the square. It costs memory, which is loaded and dropped on the way. | Chlorophyll (excerpt); [Godot, visibility ranges](https://docs.godotengine.org/en/stable/tutorials/3d/visibility_ranges.html) | as above |
| **Leaves become dots.** Far away Unreal swaps leaf triangles for cubes of about one picture point, so a crown keeps its volume without flat cards. A tree of 41 million triangles is 12 parts repeated 2,160 times. | [Unreal 5.9, Nanite Foliage](https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-foliage) (read; Epic calls it experimental) | Unreal licence |
| **Light far away from a coarse copy.** Near light is worked out from the picture, far light from a rough cube copy of the scene round the camera. It gives light under trees without tracing rays. | Chlorophyll (excerpt), [wccftech](https://wccftech.com/custom-forest-engine-delivers-stunning-visuals-at-130-fps-on-an-rtx-3080-at-1440p-without-hardware-ray-tracing/) | closed |
| **Plants per 32 m square.** One list of plants per square and kind; a square switches detail or vanishes as a whole, its last step is a flat card and its far shadows are simple. | [Terrain3D](https://github.com/TokisanGames/Terrain3D) (read) | MIT |
| **Ready parts, simple rules.** In an earlier forest the Chlorophyll maker placed trees and rocks by slope and curvature of the ground, and let every tree carry all its detail steps and a flat card, shown by distance. Grass came from particles on the graphics card, masked off steep ground. | [80.lv, 5 Aug 2025](https://80.lv/articles/godot-developer-showcased-impressive-forest-scene-demo) (read) | article |
| **Leaves keep their share.** Ordinary thinning makes far trees bald; BroadLeaf thins the leaves in a way of its own so the crown stays full. | [80.lv, Tencent's Yixin Hu](https://80.lv/articles/broadleaf-developing-a-real-time-solution-for-rendering-trees/) (read) | article |
| **Areas that fill themselves.** An area has a kind; big plants come first, small ones as their "children" round them, and paths and buildings push plants away. Filters by height and density are built in. | [Unreal, PCG Biome](https://dev.epicgames.com/documentation/en-us/unreal-engine/procedural-content-generation-pcg-biome-core-and-sample-plugins-reference-guide-in-unreal-engine) (read) | Unreal licence |
| **Grass belongs to the ground.** Paint "grass" on the ground and blades grow there by themselves. | [Unreal, Grass Quick Start](https://dev.epicgames.com/documentation/en-us/unreal-engine/grass-quick-start-in-unreal-engine) (read) | Unreal licence |

- `metaphorz/chlorophyll-engine`: **no licence file** (nor one in its package file) = all rights reserved. Only its README was read (140 m squares, each switching
  between single trees and a cube stand-in by size on screen); its code was not opened.
- **The Isle:** its makers' news pages in the search results say nothing about how they draw plants. Not used.

### 2. Idea × place

| Idea | Our 3D view (Blender 5.2) | Cycles render | Engine window (0793) |
| --- | --- | --- | --- |
| Skip what is outside the picture | **partly** – 0628 draws every plant while you turn; Blender drops them late, one by one. Merged squares cure it | **works, have it** (0628) | works by itself |
| Skip what is behind hills | **works, little gain** (tried) | little gain expected (not tried); light and shadows need what is hidden | works; the card does it itself |
| Detail by size on screen | **works in three steps** (tried); a switch per square, not a smooth change | works partly, have two steps (0628) | works, smooth |
| One surface for a far wood | **works** (tried); needs a better colour | works; saves memory from about 1 million trees (0636 R6) | works |
| Cube stand-ins, leaves as dots | **cannot** – Blender's view has no such drawing | not needed: many copies of one tree cost Cycles little | Unreal yes (experimental); Godot not built in |
| Far light from a cube copy | **cannot** – not ours to change | not needed: Cycles works out the real light | works |
| Grass that grows from the painted ground | **have it**, near the camera (0628) | have it | works |

### 3 + 4. Tried and measured

**Where:** web machine, 4 cores Intel Xeon 2.1 GHz, **no graphics card** (drawn by the processor), Blender 5.2.3, Solid view 1374 × 925, the app's
invented test model of 11,228 parts in a clearing of 75 m. The middle of 4 – 6 pictures while turning; **three runs of the same case differ by up to ~40 %** (today, 1 million, stand: 1.9 – 2.6 s; mostly under 15 %).
*stand* = 8 m above the ground beside the machine, *high* = 260 m up (260 m site: 70 m).

Seconds per picture, stand / high:

| Site, plants | No plants | **Today** | A: skip behind hills | **B: three steps by size** | A + B |
| --- | --- | --- | --- | --- | --- |
| 2 km, 999,962 | 0.63 / 0.71 | **2.62 / 3.13** | 1.55 / 3.15 | **0.75 / 0.93** | 0.76 / 0.87 |
| 2 km, 100,013 | 0.58 / 0.58 | **0.74 / 0.84** | 0.66 / 0.94 | **0.64 / 0.72** | 0.67 / 0.72 |
| 260 m, 99,927 | 0.66 / 0.61 | **0.77 / 0.80** | 0.87 / 0.81 | **0.89 / 0.84** | 0.70 / 0.83 |

- **B** = near: the app's plants as now; middle (a tree under 40 picture points): every plant an 8-triangle crown, all plants of a 64 m square one
  mesh; far (under 12 points): one surface over the tree tops, bushes left out under 3 points. Turning costs nothing extra; **walking** costs 0.15 – 0.2 s when squares change
  (to be spread over several pictures in a build).
- **Does it look the same?** Standing: 0.5 – 0.9 % of the picture's points changed, the pictures look alike. From high up on 2 km: 25 – 36 % changed – the far wood is
  smoother and darker and **its edge shows**; that needs a speckled colour (`tasks/0799/img/view_high_…jpg`, today above, B below; `view_stand_…jpg`).
- **Memory of the whole program**, 1 million plants: today 4.3 GB, B 4.2 GB (no plants 2.3). **Making the squares:** 9.1 s for 1 million, 4.8 s for 100,000 on 2 km – once, and per changed square later.
- **Project size:** 11.4 MB either way when the shapes are emptied at a save, as 0628 does; 98.9 MB if they were kept. So: never save them.
- **Cycles**, 960 × 540, 16 samples, processor, stand: 1 million plants 18.0 s / 693 MB today, 17.2 s / 762 MB with A + B; 100,000 plants 16.2 s / 615 MB and 15.5 s / 618 MB. One render each: no real difference.
- **RTX 3090: not measured.** The kit measures the same cases, also in Material Preview. On a graphics card the gain may be smaller or larger.

**The kit:** `fresing_landscape_test.zip`, sent in the chat; on the branch in `tasks/0799/proto/kit/`. Its parts ran here in the real Blender one by one on a small
site (model made in 79 s, read in 83 s; table and result zip written); the `.bat` could not run here. Expected 6 – 10 minutes on his PC. Prototype: branch `claude/cool-newton-illkzk`, `tasks/0799/proto/` (`big.py`, `run.py`, `looks.py`) – not app code.

### 5. Looks (input for 0633)

`tasks/0799/img/looks_today_above_changed_below.jpg`: one made-up scene of ours, above as the app makes it, below with four cheap changes tried by hand.

| What looks poor | What the others do | What helped or is needed |
| --- | --- | --- |
| **Under the trees**: bare green ground, trunks stand on a lawn | forest floor, ferns, saplings, shade | bushes at 45 % and young trees (0.18 – 0.55 × size) under and before the wood: the wood closes. Still missing: a floor of leaves and twigs |
| **Grass edge**: long grass stops in a straight line, then smooth paint | blades thin out and shorten, the far ground has the same colour and speckle | not tried; blades shorter towards the paint's edge + the ground's colour taken from the blades |
| **Sameness**: every tree one green, 0.75 – 1.25 × size, one kind | colour, size and age differ per plant | a colour of its own per plant (hue, brightness): clearly better, also in grass; sizes 0.6 – 1.5 |
| **Shapes**: bushes are smooth balls, tree leaves far too large, crowns with loose leaves on top | leaves of real size, twigs | new bush and crown shapes – the biggest single gain, the most work |
| **Distance**: hills end as sharp as the foreground | light haze, paler and bluer | **the app has it**: Weather > Visibility. My mock-up was far too thick (a misty morning); a clear day wants about 15 – 20 km, on by default for a site of 1 km and more |

The changed picture took 58.7 s, today's 33.2 s (960 × 540, 48 samples, one render each) – more plants and more work per point together, not told apart. Also seen in both: Cycles' warning "96 > 64 closures" from the ground
material (known from 0628) – 0633 should bring that down first.

### 6. Placing rules that 0628 / 0635 / 0636 do not have

Have: kind of ground, slope, level pads kept free, paint, density, areas with tree clumps, woods from the map. **Missing**, in the order of gain:
1. **Undergrowth follows trees** – small plants placed round big ones (Unreal's "children").
2. **Wood's edge** – a belt of bushes and young trees along the outside of a wood.
3. **Clearings and clumps** – a slow noise that opens and thickens a layer, instead of an even spread.
4. **Distance to a road or building** – kept free up to x m, mown strip, then tall grass; thinning instead of a hard edge.
5. **Distance to water** – reeds and willows within x m, nothing in the water.
6. **Height** – from / to, with a soft border. 7. **Along a line** – hedges, rows of trees, fences (0636 names it too). 8. **Hollows and ridges** (curvature).

### Recommended build tasks, in order

| # | Task | Files | Model |
| --- | --- | --- | --- |
| 0 | The owner runs the kit; the lead reads the table | – | – |
| 1 | **Woods that look alive** (first part of 0633): colour per plant, wider sizes, undergrowth and wood's edge as layer choices, soft grass edge; ground closures under 64 | `core/scatter.py`, `core/plant_shapes.py`, `blender/maker_scatter.py`, the Outdoor tab's plants step | Opus · High (0633's own level) |
| 2 | **Rules for plants**: distance to road / building / water, height, clearings | `core/scatter.py`, `ops_maker_scatter.py`, the same step – after 1 (same files) and once roads and water are on the ground | Opus · Medium |
| 3 | **Big woods in the view** (idea B) – **only if the kit shows under ~20 pictures a second with 1 million plants** and the gain; switches itself on by plant count; squares made in steps, worked out again, never saved | new `core/scatter_cells.py`, new `blender/maker_scatter_view.py`, small hooks in `maker_scatter.py` | Opus · High |
| 4 | **Far woods as one surface in renders too** (0636 R6) – only with real places of 2 km and more | the same new files | Opus · Medium |

Not recommended: skipping behind hills (A); cube stand-ins; anything of the closed engine.

### Hand-over

- **0633:** all of step 5, rules 1 – 3 of step 6, `looks.py` on the branch as a quick before / after.
- **0635:** rules 3 – 6 as the generator's own settings per area kind. **0636:** rule 7; R6's far woods are proved in the view here (the surface over the tree tops, no gaps between squares), its colour is not.
- **0793:** forests, far light and leaves as dots are where an engine clearly wins; test one wood of 1 million plants there beside this kit's table (the same 2 km, 11,000 parts). Unreal's
  foliage system is still "experimental" in 5.9; in Godot use visibility ranges + plants per square (Terrain3D, MIT).

### Choices for the owner (at most 5)

1. **Looks before speed?** Recommended: yes – task 1 first, then 2.
2. **Big woods in the view (task 3):** build it only when the kit shows your PC needs it? Recommended: yes.
3. **How big should a site feel normal?** 260 m · **1 km (recommended)** · 2 km and more. 2 km makes tasks 3 and 4 worth it.
4. **Light haze on by default** for sites of 1 km and more (visibility about 20 km)? Recommended: yes.
5. **Tree and bush shapes:** better ones made by the app (free, plainer) · **in the Fresing assets pack (recommended)**, the app's own as the fallback.

**Tested and measured** (name the machine and the model): see 3 + 4. No app code changed.

**Open points / follow-up tasks:**
- The kit's numbers from the owner's PC; the `.bat` is untried on Windows.
- Chlorophyll's own posts and video descriptions could not be opened (only excerpts); if the owner copies a post's text into a chat, section 1 can be checked against it.
- Reddit cannot be added to the session's allowed sites. x.com, youtube.com and 80.lv were added to the environment "CAD-render-animation" (the owner allowed it); they can be taken out again.
