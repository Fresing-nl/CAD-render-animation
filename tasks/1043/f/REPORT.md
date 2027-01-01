# 1043f · The far land in steps and 24 kinds of mountain

[Owner page and both clips](../../1043_page/f/README.md) · [Progress](PROGRESS.md) · [Ground references and first comparison](REF.md) · [Ten unmarked views](BLIND.md) · [API](../f-API.md)

Built from joined world `9f42aee40` on `task/1043f-far-land-and-mountains`. Owner review still due. All branch pushes carry `[skip ci]`. No full run, queue or merge. No push to main, including its task list. At the comparison check main was `1a0f69da1` with 1041f still running. I checked the relevant files against the measured main revision. The lead still needs to check the join when 1041f lands.

## What changed

- Guessed houses go from a pitched roof, chimney and door to a simpler house, thinning roof groups and finally a coloured outline. The three nominal crossings are 42, 18 and 9 projected pixels. An address fixes the height, scatter, palette, setbacks and garden gaps. Known outlines and tall marks are given priority. A guessed spire now has a nave.
- The eye for budgeting is the closest point of the square. A separate perspective rebuild takes its lens and picture width once. Making the place before there is a camera uses 1,663 focal pixels (1,920 wide at 60°). The layout stays fixed throughout the shot. This is a conservative size estimate. Driving far outside the square or zooming afterwards does not regenerate the scenery.
- Two scales of drift, changes of cover, nearby roads and rivers, ridges and individual size break up the transitions. The canopy budget counts exposed sides. The trees, woods and skyline cast shadows from the existing simple meshes. The horizon skirt cannot throw a shadow over the village. The existing daylight, weather, haze and ground colours are shared.
- Sixteen sets of rock, erosion, layering, vegetation and snow settings join the eight existing ones. [Regions and examples](../../1043_page/f/README.md#all-24-kinds) show the whole set. Real place uses the local heights above sea level, latitude, longitude, country and available map clues. The reason is marked as a guess. An explicit kind still goes straight to the shape builder.
- A mapped glacier now reaches the scene, even on a level shelf. The model varies between survey points, exposes debris and cuts the ice where the flow bends. The last triangles run below the bank. Glacier, wall and stone layers use the existing names and remake path. Individual wall and stone edits are passed on. Heights now compare to the correct survey row. Steep alpine shoulders lose turf and the cone has more crest relief. The narrower crater in the picture also uses a changed invented survey. Real measurements still constrain the summit.

## What the pictures showed

I opened 35 photographs from more than eight countries and three drawings before building. An independent reader compared ten pairs and listed twenty faults in [REF](REF.md). Another look found lone spires, flat hedges, repeated roofs, streak-free snow and a smooth glacier lip. I added the church body, hedge clumps, roof groups and setbacks, broken ice, moraine and stones. Eye-height checks then showed a rectangular wood behind the first trees. The canopy's shade had been used as a height by the cutout. The sides now have their own height values and the outside corners taper.

A separate reader saw only ten unmarked renders. **10/10 misses at five percentage points, 1/10 at ten** using the centre or a majority of visible samples. The tolerance was my choice. The guesses consistently fell beyond the actual square, often close. The broad location is still legible from road ends and an open strip. This is weak evidence for an invisible join. [Every line and view](BLIND.md) is available.

Both clips are 320 × 180, H.264, 10 fps, 200 frames and 20.000 s each, checked with ffprobe. Cycles CPU, two samples, denoising, standard outdoor sun at 32°. A 1.7 m eye travels 35 m along the field and the drone rises from 95 to 235 m. They isolate the far meshes outside a 1 km square. No object switches seen in the sampled frames. Across all 199 steps, median / maximum mean absolute RGB differences out of 255 were 2.80 / 3.06 walking and 6.80 / 8.04 flying. Low-sample shimmer remains. The clips preceded the last roof grouping and wood cutout changes. The town comparison and wood close-ups show those changes. The village uses the app's invented 384 m test scene with morning, noon and overcast settings. The mountain examples isolate relief with the app's own materials and light.

## Edge measurements

Run the repository venv on `tasks/1043/f/check.py edges` with contourpy installed. These are nominal size contours on a 2 m grid along the north of a test square, 1 km across and 3.1 km out, with a road and a river. No physical line joins the objects. For the ice use the half-cover contour across a straight mapped margin, sampled at 0.5 m. Ignore moves under 0.25 m and end a straight run at a heading change over one degree. Angles below are the largest local turn, not interior angles. The eye views are separate invented scenes looking across the corresponding changes.

| Edge | Longest run (m) | Sharpest turn (°) | Eye height |
|---|---:|---:|---|
| Houses 42 px |42.00|38.58|[Near](../../1043_page/f/levels/houses0.jpg)|
| Houses 18 px |34.01|78.59|[Middle](../../1043_page/f/levels/houses1.jpg)|
| Houses 9 px |46.32|29.76|[Outer](../../1043_page/f/levels/houses2.jpg)|
| Woods 48 px |25.12|37.39|[Near](../../1043_page/f/levels/woods0.jpg)|
| Woods 22 px |40.07|89.49|[Middle](../../1043_page/f/levels/woods1.jpg)|
| Woods 15 px |42.32|17.21|[Outer](../../1043_page/f/levels/woods2.jpg)|
| Hedge 17 px, centre of 7–27 px scatter |72.00|23.66|[Field](../../1043_page/f/levels/hedge0.jpg)|
| Ice margin |8.51|58.56|[Bank](../../1043_page/f/atlas/ice.jpg)|

## One square kilometre

Linux, four CPU cores, Blender Python 5.2.3. Median process CPU seconds over three builds and peak process RSS in MiB. For the picture, discard the first frame then take three more. Other checks were running, so timings are indicative. The main snapshot was `f424e1b8b`. Its far modules, light and sky were unchanged through `1a0f69da1`. The joined start has the mountain code that main still lacks.

| Work | Main seconds / MiB | Joined start seconds / MiB | 1043f seconds / MiB |
|---|---:|---:|---:|
| Far build |8.86 / 183.0|11.06 / 202.2|4.78 / 133.1|
| Same drone picture |6.38 / 761.5|5.40 / 730.7|4.81 / 738.0|
| Alpine surface |unavailable|5.55 / 194.1|4.97 / 169.3|

The far build uses the invented source, 201 × 201 inner grid and 2,048 × 1,024 colour sheet. 127,598 triangles against 125,740 on main and 131,070 at the joined start. More distant texture samples are interpolated between rows. The surface uses 2 m spacing, 500,000 triangles, and smaller work batches. Run `check.py land` or `check.py stone` separately in the checkout to repeat those builds. The picture uses a level inner valley, town shifted 790 m towards the square, far objects alone, 384 × 216, Cycles CPU, 4 samples, two threads, 32 mm, standard sun. Picture RSS was about 1% above the joined start and below main. The table measures the parts separately, not every world feature or a large glacier at once.

## Checks and handover

- 85 passed in the final mountain run over `test_mountain_shape.py`, `test_mountain_pieces.py` and the mountain, relief and shelf cases in `test_joined_place.py`. This includes the 24 surveys, random terrain, the broken rim case and the original crevasse and clearance checks. The first margin revision failed the clearance test. The next failed a new check on open mesh edges. Both now pass.
- The far checks covered `test_place_far.py`, `test_place_far_break.py`, `test_place_far_h.py` and `test_place_far_scene.py`. The first run reached 84 passes before the sandbox blocked the invented server's loopback socket. All seven remaining cases passed with loopback access, giving 91 far checks in total. All 13 district checks ran again after the wood fix. Results span development steps.
- `check.py maps` ran ten nasty maps and twenty seeds with mountains enabled. All grids were finite. Only the steep test square triggered the relief pass in that set. The world checker reported six street conflicts across seeds 0, 7, 12, 22 and 39. The same seeds, counts and first findings repeated with the feature disabled. No new conflicts seen.
- The guide built locally, the change note is in `changes/1043f.md`, and the [layout note](../../layout/1043f.md) records the row and mesh pitfalls. I checked the relative links and all 58 JPEGs. The largest is under 59 kB. No new test file or app dependency.
- The brief specified **GPT-6.3 Astra · High**. This session identifies itself as **GPT-6 Codex**. The precise picker label and effort setting are unavailable to verify. High was appropriate for the geometry and the cases where a wrong result still looked plausible.

## For the world

1. Check with 1041f once landed. No changes here to fetching, road construction, river joins or the shared map parser. In the invented village the roads fade into grass and the near rows end before the square. Check those joins with 1043b. Check the first trees against 1043e. A far wood can still look steep and dense if approached from outside.
2. Regional matches are examples, not geological identifications. Map hints only help where supplied. In particular the shared parser does not supply every volcano and dune hint. Low hills, drumlins and moorland can look similar. The complete atlas shows different invented surveys with the named kinds selected. It is not a recognition score.
3. The near shore, wall planting and distant views behind the British saddle from the initial comparison still need the wider scene. Far objects retain the grouped, unselectable scenery behaviour. There is no new country picker or per-house editing for the far land.
4. The owner should judge the pictures and motion first. No full run until the answer. The lead handles the queue and merge.
