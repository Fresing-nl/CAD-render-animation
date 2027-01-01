# 1043e · Green, close by

[Owner’s pictures](../../1043_page/e/README.md) · [Progress](PROGRESS.md) · [Plant names for 1043h](API.md) · [References](REF.md) · [First comparison](COMPARE.md)

Built on `task/1043e-green` from `origin/task/1035z-whole-world` at `9f42aee40`. The branch is for the lead and the owner’s look. Every commit carries `[skip ci]`. No full run, queue or merge. Automatic approval review refused the helper’s attempt to mark the task running in TASKS.md on main because that write to main lacked explicit approval. The task notes and changes are on this branch.

Codex identified itself as GPT-6. The brief specified GPT-6.3 Astra · High. The exact model picker label and active effort were unavailable here. High was appropriate for the geometry, three drawing distances, wind and repeated visual checks. One independent agent, photo_review, made the first comparison and looked at two rounds of pictures. It changed no files. There was no agent code to combine.

## What changed

- Close herbs and shrubs grow from stems, with stalks, curved blades, folds, leaf margins and veins. The plant material retains its paler underside and transmitted light. Grass has changing lean, height, dryness and seed heads. Cut blades have blunt tips and walked-on tufts lie lower. Poppies and oxeyes have their own heads and leave seeds after flowering.
- Woodland now includes ferns, bramble, leaf litter, moss and broken limbs. Common temperate woods step up through herbs, thicket and young trees to mature trees. The map can still specify the tree. Other regions keep their own mixes. The park and ditch rules add worn grass, taller wet margins, nettles and sedges.
- The near tree forms reuse the close branching and root system. Young wood has shallower bark. Beech, birch, old oak and olive get distinct settings. The crowns share shapes by plant, variant, detail, age group and month. There are four seeded variants, with position, size, angle, tint and dryness varying across the ground. Repeats remain possible.
- Holly, yew, cherry laurel, Norway spruce, box and ivy keep foliage all year. The winter view shows holly fruit. The shared plant names are available to 1043h. No hedge layout or fence work here.
- The active camera’s horizontal position at Make selects fine plants within 3 m, lighter ones out to 10 m, and the existing tile choices beyond. Without a camera the centre is used. Extra tufts follow a curved strip up to 8 m away. A padded window prevents false edges across tiles. Existing point edits and exclusions still apply.
- Scene wind moves plants in passing gusts with different responses for herbs, shrubs and trees. Rotation about each foot gives greater displacement toward the tips. Litter, fallen wood, moss and flattened turf stay put. Individual leaves still move together. No frame handler or saved option was added.

## What the pictures changed

The [twenty tells](COMPARE.md) came from ten pairs before the build. There were 39 photo references and four drawings. The sizes in the reference sheet are estimates. After the first review I rounded middle-distance leaves, broke up the bark and litter, changed the moss, seed heads and side stubs and checked brighter views. After the second I curved the side shoots, moved holly fruit inward, changed the leaf folds and veins, and varied the broken ends. The bramble exceeded 100,000 triangles, so I reduced its shoot sections. The fruiting form checked at 92,100.

Open points from that list include angular leaves high in the canopy, some sparse turf between clumps, dense shade, similar-looking forks, simple seed heads and the regularity of distant garden trees. The close bark treatment does not replace every distant or conifer form. The pictures do not establish photographic realism.

## Edges at eye height

[Wood](../../1043_page/e/wood.jpg) · [Park](../../1043_page/e/lawn.jpg) · [Ditch](../../1043_page/e/bank.jpg)

Each row measures the longest chord and smallest inside angle of the sampled curve within 8 m on the invented half-metre grids. Measure successive plan points before adding the small offset that varies tuft placement. The second column says which edges get extra tufts. The other rows describe the same curve sampled on the underlying planting masks. These figures do not measure the shared ground paint or the distances between surviving plants.

| Site and planting edge | Extra tufts | Longest (cm) | Smallest angle |
| --- | --- | ---: | ---: |
| Wood, hay meadow | yes | 10.65 | 157.55° |
| Wood, herbs | yes | 10.67 | 150.32° |
| Wood, thicket | no | 10.67 | 149.71° |
| Wood, saplings | no | 10.66 | 148.89° |
| Wood, beech | no | 10.64 | 148.89° |
| Park, worn edge | no | 10.66 | 177.25° |
| Park, lawn | yes | 10.66 | 177.25° |
| Bank, hay meadow | yes | 10.66 | 153.39° |
| Bank, wood herbs | yes | 10.60 | 177.29° |
| Bank, ditch foot | yes | 10.66 | 177.25° |
| Bank, reed bed | yes | 10.66 | 153.39° |

## Same square, same machine

The picture script makes one invented square kilometre with mixed wood, beech, plantation and hay meadow on a 1 m grid. It calls Make with the camera at (0, 0, 1.65) m. These are Linux CPU times in Blender 5.2.3, Cycles, AgX, four samples and denoising at 640 × 360. Both checkouts use the same script and app sky at noon. Each full process drew the same frame three times. Peak resident memory is the process high-water mark, including Blender. Two extra fresh processes per checkout timed just Make. The numbers are local observations and vary with host load.

| Measure | Joined base | 1043e | Ratio |
| --- | ---: | ---: | ---: |
| Make, median of three | 29.870 s | 30.267 s | 1.013× |
| Peak by end of Make, median | 2,420 MiB | 2,495 MiB | 1.031× |
| Picture, median of three | 14.487 s | 11.759 s | 0.812× |
| Peak through all three pictures | 3,350 MiB | 3,704 MiB | 1.106× |

The four measured ratios are below 1.2×. The smaller picture time on this view does not predict a speedup elsewhere. The new shrubs hide part of the old view.

- Make in seconds, before 25.306 / 30.429 / 29.870, now 30.267 / 32.498 / 29.381. Corresponding peaks in MiB were 2,420 / 2,458 / 2,417 and 2,475 / 2,511 / 2,495.
- Frames in seconds, before 14.487 / 12.372 / 15.760, now 11.574 / 11.759 / 13.180. The earlier working version peaked at 3,988 MiB. Sharing a simpler folded leaf across the lighter canopy brought the peak down.

## Repeating the checks

From the checkout being measured, using Python with Blender available, point PICTURES at the absolute path to this branch’s [pictures.py](../../1043_page/e/pictures.py). Run the first command once per checkout and the second twice per checkout. The other commands are for this branch.

```sh
python "$PICTURES" OUT square
python "$PICTURES" OUT build
python "$PICTURES" OUT wood lawn bank
python "$PICTURES" OUT meadow floor bark olive ditch winter heath turf autumn
python -m pytest -q tests/test_green_close.py tests/test_green_plan.py tests/test_joined_place.py
python -m pytest -q tests/test_plant_regions_0818.py tests/test_plants_far_0818.py -k 'sets_fit or ivy or mown or trodden or laurel or fallen_limb or holly or moss_mat or fern'
```

The square and edge sites use automatic planting. The small specimen beds hold the positions and light fixed. The previous checkout substitutes the plants listed in the script where a new kind was missing. Morning, noon and grey use the app’s weather and sky. No real places or reference photo files were added.

The first new checks failed on the starting branch. The final close, planting and joined suite passed 41 checks with 93 warnings, including Blender deprecations. The selected plant catalogue and far checks passed 30 more. The new file has a recorded test time. Checks include 20 seeded maps, ten difficult 0863 maps, world clearance, a deleted fringe point, terrain heights, foliage through the year, mesh refill after clearing, and 25 wind frames at 4 m/s between still frames.

I also reran both map loops locally with the far expansion replaced by `green_plan.near_window(terrain, patches, (0., 0.))`. The same foot checks passed on all 30 maps. This extra run checks the central 10 m of each map, including the detailed 3 m, with unique point names.

## For the world

- On the joined base with the optional detailed rivers enabled, the generated bed crosses the camera on the flat 1.6 m ditch. Set `place_detail_rivers` to True in the bank example to repeat. The mesh named `FR place river 1/bed` spans 15.93 m vertically. At (−3.75, −0.4) m a ray from eye height meets it at 1.99 m, above the 1.65 m camera. The page uses the ordinary ditch with that option off. Pass this to 1043a. No river code changed.
- Make again after moving the camera to a different patch. A moving, continuously refreshed window would need the shared world builder. Far ground transitions still depend on the terrain finish.
- At the final fetch of main (1a0f69da1), 1041f still showed as running and the joined base was not yet on main. The lead owns the joined check, the owner decision and subsequent CI. No version, new button, guide command or saved format change.
