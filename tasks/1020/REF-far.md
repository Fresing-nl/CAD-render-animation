# 1020g – What makes the far land believable?

**Meant to reach** a believable view beyond the square from ground level and in flight.

**Reached** six invented places in all 72 views, four treatments of the join and three choices for the same two views.

**Not part of it** are finished app renders or measured GPU performance. The simple foreground, lighting and water are stand-ins. The end of the road still needs a real destination, and some of the cranes repeat too neatly.

**Next** give the actual join to i and the background you choose to h. Keep both within today’s triangle limit.

**You pick** A, B or C. I recommend **B**. Follow the ditches in the left picture and look across the basin on the right. B is the first where the far bank reads as a port. Keep the existing water reflection in the app whichever you choose.

### A · Continue what is there

![A. The field lines run on, but the port still has houses on the far bank.](g/A.jpg)

### B · Add the right buildings and landmarks

![B. A village, tower and turbines on the left. Sheds, stacks, ship and cranes on the right.](g/B.jpg)

### C · Also vary the season and the light on the water

![C. Ochre fields and warmer foliage on the left. Broken reflections on the right.](g/C.jpg)

All three pairs use the same 50 m cameras, pitched down 9.9°, and clear sky. A includes all four join ideas below. B replaces groups of houses in the view, reserving space for local silhouettes. C adds a late-season tint, stronger field texture, height and sun weighting in the haze and a crude mirrored pass. The last effect illustrates a cue to preserve in live view. Cycles already has glossy water. C’s reflected shapes are too sharp in places.

[72 views and photographs](#where-to-look-in-the-72-views) · [Four seam trials](#how-to-cross-the-edge) · [Technique costs](#what-to-spend-on-the-picture) · [Twenty objects](#twenty-background-objects) · [Brief for h](#brief-for-h)

**First finding for h and i.** Follow the road across the join first. More triangles on the horizon cannot carry a lane, ditch or tree row across the last metre of the square.

## What 0863d already does

Read in detached `9d21d357b`, [report](https://github.com/Fresing-nl/CAD-render-animation/blob/9d21d357bdd59e0db29ec4e294915c4f0fa366f8/tasks/0863d-the-far-land.md) and [layout](https://github.com/Fresing-nl/CAD-render-animation/blob/9d21d357bdd59e0db29ec4e294915c4f0fa366f8/tasks/layout/0863d.md). Line numbers below refer to that revision of [core/place_far.py](https://github.com/Fresing-nl/CAD-render-animation/blob/9d21d357bdd59e0db29ec4e294915c4f0fa366f8/fresing_render/core/place_far.py).

- **Shape** (432–455, 475–510, 533–554, 640–702). Rings already spread out from the square. Its border hands over heights, colour and water levels. The height correction spreads further for a larger edit. A matched height can still leave a kink in the slope. Keep the shared edge and refresh after sculpting.
- **Pattern** (627–637, 819–862). The edge colour is averaged along the rim and fades from 5 to 130 m. A line painted into that average loses its width and direction. The fields outside come from a different parcel rule. The optional photo can replace the dry colour, including any old lighting in it.
- **Scale** (881–918, 1001–1052). Woods already have a raised surface and individual trees. A house already has gables and roof faces. What is missing is the street plan. Town cover admits jittered points with a 26 m starting pitch. A quay district and a suburb can therefore get the same little pitched roofs.

**Budget.** The 0863d report measured 148,988 / 148,516 / 149,990 triangles for hills / polder / coast. That last case has room for **ten** more under 150,000. Even one 14-triangle house needs something else to give way. Reassign the existing allowance before adding detail. Keep the 3 MB height ceiling and measure the 5% turning limit again on the Heavy scene.

## Six small trials with the actual maker

One call to `work_out` each, Linux CPU (4 core quota), no files fetched, no suite run. Invented height and cover functions supplied through `Invented`, 1 km square, 5 m edge samples, 30 km reach, sea at −2 m for coast and port, photo off. Fixed noise seeds 13, 14 and 18, with 8 for the hills and 46 and 28 for the peaks. The invented surface adds 12 m over wood to allow for the canopy correction at line 663. These are elapsed seconds for those inputs, including sampling, excluding display. MB counts the returned NumPy arrays by size, excluding scratch space, Python, Blender and GPU copies.

| Scene | Seconds | MB | Ground | Wood surface | Single trees | Town | Total triangles |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hills | 4.45 | 15.06 | 85,728 | 8,372 | 19,240 | 5,390 | 118,730 |
| Polder | 2.47 | 15.06 | 85,728 | 0 | 0 | 36,400 | 122,128 |
| Coast | 3.01 | 14.81 | 85,728 | 12,418 | 17,394 | 0 | 115,540 |
| Town edge | 2.17 | 16.70 | 85,728 | 13,512 | 19,474 | 31,276 | 149,990 |
| Port | 1.57 | 15.06 | 85,728 | 0 | 0 | 36,400 | 122,128 |
| Mountains | 5.02 | 15.00 | 85,728 | 7,048 | 19,240 | 5,390 | 117,406 |

Here the **town** runs out first. The port and polder both reach the same 2,600-house ceiling. Swapping the models without first distinguishing the use of the land would still leave houses along a working quay. An empty sea and a port need different skylines even when the water material is identical.

## Where to look in the 72 views

Each row below links to **12 views** and a real photograph for comparison. Read the cells left to right as clear / haze / low sun / overcast. Each letter gives my first **far** giveaway in that frame. Look beyond the deliberately simple foreground.

| Study and reference | Eye 1.7 m | 30 m | 150 m | What to compare in the photo |
|---|---|---|---|---|
| [Hills](g/land0.jpg) · [Val d’Orcia](<https://commons.wikimedia.org/wiki/File:Panorama_della_Val_d%27Orcia_da_Via_del_Casello%2C_Pienza.jpg>) | W W W W | J J W J | T W T W | Crowns make an uneven, broken line. Roads run up to groups of houses. |
| [Polder](g/land1.jpg) · [Piestpolders](<https://commons.wikimedia.org/wiki/File:Netherlands,_Kaag_en_Braassem,_Hoogmade,_Piestpolders_(4).jpg>) | S S S S | J J J J | P J P P | Following one water line explains the next field and the row beyond. |
| [Coast](g/land2.jpg) · [Dishoek](<https://commons.wikimedia.org/wiki/File:Strand_Westduin_bij_Dishoek,_Zeeland.jpg>) | B B B B | P P P P | B P B B | A wet strand, a dry one and dune relief give three different edges. |
| [Town edge](g/land3.jpg) · [Louth](<https://commons.wikimedia.org/wiki/File:New_housing_on_the_east_side_of_Louth,_aerial_2025_-_geograph.org.uk_-_8194816.jpg>) | T T T T | J J J J | T T T T | Roof ridges turn in groups, following routes, leaving usable spaces. |
| [Port](g/land4.jpg) · [Waalhaven](<https://commons.wikimedia.org/wiki/File:Waalhaven_basin_1_-_Port_of_Rotterdam_-_north_quay_-_Westerstuw_-_port_cranes.jpg>) | S S S S | T J T T | T T T T | Long sheds, a straight apron, gaps under booms, several heights above the water. |
| [Mountains](g/land5.jpg) · [Surenen](<https://commons.wikimedia.org/wiki/File:Surenenpass_(West_side)_-_Surenen_(Stierenbach_valley)_-_mountain_Schlossberg_(Urner_Alps)_-_Titlis_top_panoramic_view_01_(cropped).jpg>) | R W R R | R W R R | W W T W | Look for secondary ridges, gullies and breaks in the tree line. |

**Rank by first impression count.** T town pattern or wrong building type 18, J simultaneous ends 13, W solid wood edge 12, P abrupt change of ground pattern 8, S missing skyline cues 8, B bare shore 7, R angular relief 6. One observer, one direction per place, no claim of prevalence elsewhere. In a moving shot put J first because the viewer can follow the same stripe through the join.

**How made.** A separate CPU triangle rasterizer projected the returned ground, canopy, trees and town, with the maker’s 2048 × 1024 colour and water data. A simple near plane and invented approach, approximate edge tint, contact shadows, analytic shoreline masks, grazing sky reflection and depth haze isolate the cues. The coast has grass in the supplied border colour where the near surface shows sand. This demonstrates a mismatch, not a bug report against the app. No Blender materials, atmospheric passes or real map data were captured. Ignore any clipped shadows, faceted near trees, unlit windows and the absence of reflected buildings in these baseline views.

Square centred on zero, north edge at y = 500 m. Look north from y = 220 m, x = 0 (polder −5, port −33), horizontal field 60°. Pitch down about 2°, 7°, 15° respectively, mountains −9°, −4°, 11° to include the peaks. Visibility 40 / 4.4 / 24 / 17.5 km, low sun about 6.5°. The 150 m mountain frame looks down into the valley. In haze the distant rock largely disappears while the nearer wood stays obvious. Count the break you can still see.

## How to cross the edge

![Polder. Starting view, thinning, continuation, colour, field boundary and combination.](g/join1.jpg)

![Port. The same six treatments in the same order.](g/join4.jpg)

| Panel | Polder | Port | Decision for i |
|---|---|---|---|
| 01 · Starting view | Road, trees, water and stripes all end at one distance. | Yard markings and apron stop together. | Check from above as well as along the road. |
| 02 · Thin out over 340 m | Let the tree row thin by a seeded draw and fade fine grain. The row outlives the ditch. | Extra lamps and fading grain scarcely change the view. | Use 200–500 m for incidental detail only. Skip alternate items progressively in irregular groups. Preserve trunk height and spacing of a deliberate avenue. |
| 03 · Continue lines | Carried the road, marking phase, both ditches and tree rows 650 m beyond the edge. Biggest single gain. | Stripe, kerb and lights lead to the far bank. There is now a house in the way. | Reserve the route **before** placing buildings. Continue actual widths, direction, level and spacing to a junction, bend, culvert or hidden end. |
| 04 · Share colours | Pulling both sides toward one grass colour reduces the join but washes out the crops. | One concrete colour quiets the mottled ground behind. Houses still stand in the yard. | One table per surface and month, sampled by both sides in linear colour. Match roughness, grain size and light response too. Keep distinct crops. |
| 05 · Follow a feature | Extended field pattern to an oblique tree belt, leaving openings. The ditch still stops early. | Moved the visual boundary to a line of sheds. The quay edge still stops. | Move the change of detail to a mapped dyke, wood edge, motorway or yard back. Leave the selected square and edit boundary alone. No invented hedge around every site. |
| 06 · Together | Eye follows water and road beyond the change of crop. | Approach reads continuously. A different building rule is still essential. | Start with 03 + 04. Use 02 for loose detail, 05 only with evidence. B removes the housing conflict in this port view. |

**Separate shape from appearance.** Edge height can agree while the next low-resolution face changes slope and catches the low sun as a bright band. At 1 km the first ring is roughly 13 m away. A rise of 0.30 m in that interval after a flat road gives 2.3% slope change even with a zero step. Share edge vertices, carry the last cross section and slope into the next strip, then ease to the far samples. Pin water levels and banks separately. Recompute normals from both sides, preserve wet masks and shadow direction, and let one mesh own each strip. Never stack two coplanar surfaces.

For i, measure along both sides after sculpt, reload and sea-level edits, including corners. Apply its ≤10 mm step and ≤1.5 percentage point slope-change checks, gap and overlap checks, then compare the materials under low sun and grey sky. Verify the change from matching eye and 10 m views and a travelling shot. The studies here change the **visible** join only and do not certify those tolerances.

**Trial sizes.** In these two views the simple study geometry, including the foreground, went from 123,316 / 122,378 triangles at 01 to 131,170 / 122,698 at A, then **112,063 / 87,416** at B and C (polder / port). The savings are from dropping whole areas of generic houses in this experiment. A real map has to retain known buildings and budget the other directions too. Illustrative CPU raster time at 1,000 × 500 for A, B, C respectively was 0.51 / 0.46 / 0.61 s for polder and 0.47 / 0.48 / 0.45 s for port. Single draws, scene already assembled, no inference about Blender speed.

## Twenty background objects

**Starting guesses for invented places.** Sizes in metres, counts per km² of the **matching use only**, including the zeros. Examples of eligible ground are a freight terminal within a port and a turbine site within farmland. Do not scatter these rates over the 2,827 km² disc. Apply line spacing and clearances first, subtract mapped and hand-placed objects and cap by visibility and cost. A range starting at zero often means leave the entire district empty. A named landmark needs evidence in real-place mode.

Forms read left to right with camera distance **0–0.8 / 0.8–3 / 3–10 / 10–30 km**. Dash means omit. “Paint” means merge into ground or block colour. Keep a mapped skyline if it still projects large enough. At 1,920 px across 60°, a 10 m house is 5.5 px at 3 km and 1.7 px at 10 km. A 150 m rotor tip height still spans 8.3 px at 30 km before curvature, occlusion and haze. Use actual lens, frame width and depth. Remove tiny trim below 2 px, keep a silhouette above 4 px and use different in/out thresholds to prevent flicker.

| Object | Typical size | Where and how many | Forms by distance | Available in 0863d checkout |
|---|---|---|---|---|
| 1 House | 9 × 13, ridge 9 | suburb 400–1,200 | outline + roof / paired gables / roof band / paint | Yes H, far gables too |
| 2 Barn | 18 × 42 × 10 | farming 1–8 | roof + annex / two pitches / light ridge / — | Yes H, barn use |
| 3 Warehouse | 55 × 110 × 14 | logistics 20–65 | bays + parapet / long hall / slab / paint | Yes H |
| 4 Church tower | 8 × 8 × 38 | village centre 0–2 | belfry + spire / shaft + cap / spire / — | Partial H, church use and roof, need steeple |
| 5 Roof chimney | 0.8 × 0.8 × 2 above roof | older housing 150–650 | prism / roof notch / — / — | Need separate far detail |
| 6 Industrial stack | Ø5 × 90 | process industry 0–6 | tapered bands / shaft / stripe / line | Need |
| 7 Silo | Ø9 × 26 | grain terminal 5–40 | group + cones / cylinders / scalloped block / — | Yes H, tank family |
| 8 Storage tank | Ø35 × 17 | tank farm 12–90 | drum + rim / drum / oval group / paint | Yes H |
| 9 Water tower | Ø16 head, 36 high | settled district 0–1 | legs + bowl / stem + head / profile / — | Partial H, tank only |
| 10 Radio mast | 65 high, 2 wide | developed land 0–2 | lattice + aerials / taper / line / — | Need |
| 11 Turbine | 95 hub, Ø110 rotor | wind farm 1–5 | tower + nacelle + blades / tapered rotor / moving profile / sparse rotor | Demo T, simplify |
| 12 Power pylon and span | 42 high, 14 arms, 300 span | corridor crossing 2–5 | lattice + sag / frame + cable / fork / — | Need grid type, rail wires differ |
| 13 Quay crane | 85 high, 60 outreach | container berth 3–14 | legs + trolley / open frame / boom / profile | Partial G, need ship-to-shore outline |
| 14 Cargo ship | 185 × 30, bridge 32 high | occupied basin 0–4 | hull + bridge / deck blocks / hull stripe / — | Yes S, simplify |
| 15 Container stack | 12 × 2.44 × 2.6 each, 3–5 high | box yard 300–1,800 stacks | boxes / bands / coloured yard / paint | Partial S, cargo boxes |
| 16 Yard light | 20 high, head 3 | work yard 12–50 | post + rack / post + dot / night point / — | Partial L, taller rack needed |
| 17 Avenue tree | 14 high, Ø8 crown | lanes 40–180 | trunk + crown / clump / broken row / paint | Yes V, far tree too |
| 18 Wood edge tree | 12–22 high | woodland 300–1,500 exposed crowns | irregular crown / crown group / canopy / paint | Yes V and far canopy |
| 19 Van or car | 4.7 × 1.9 × 1.6 | active roads 5–80 at once | body / box + lamp pair / night point / — | Yes C |
| 20 Rail support | 8 high, 55 span | electrified corridor 12–36 | pole + arm + wire / pole / — / — | Need. R has power tags and a generic bar helper |

**Where to look**, relative to `fresing_render/` at the study revision. “Yes” means an existing source shape or builder. Only the cases marked far are already in the far maker. “Need” means I found no matching ready far shape. A different crane type or a tag alone does not qualify.

- **H** · `core/real_houses.py` 63–149, 252–268, 330–343 and `core/real_tables.py` 204–210 give outlines, uses, roofs and round tanks. Respect yards and holes. The real-place maker has these inputs inside the square. Far cover alone has none of the footprint detail.
- **T, G, S** · `demo_model/turbine.py` 115–153 and blade sections, `core/workshop_crane_kinds.py` 1–52, `core/boats/designs/container_ship.py`, `core/boats/ship_parts/cargo_boxes.py` 33–128. Take dimensions or a cheap silhouette. Never load a full detailed fleet in the distance.
- **L, V, C, R** · `core/road_look.py` 824, `core/car_parks.py` 110, `core/plant_shapes.py` 409 and 588–778, `core/quay_place.py` 217–292, `core/car_park_cars.py` 267, `core/real_rails.py` 148–186 and `core/rail_shapes.py` 134. The rail helper draws round bar along points.

## What the smaller trials changed

These are isolated numerical or image studies on the same CPU. Timings are single observations. They exclude app integration, file downloads, acceleration structures and GPU upload.

### Keep a line even when a height sample misses it

- The north midpoint of the first ring came out at y = 512.879 m. Raising the whole flat polder border by 0.30 / 1 / 3 m and calling `heights_of` left **zero** sampled step. The first outward grade against a level approach was −0.244 / −0.624 / −1.020%. The 2.3% example above illustrates a risk without smoothing. These three actual cases stayed inside i’s slope target.
- Slide a 7 m wide ditch, 4 m flat bottom, depth 0.65 m, across a regular cross-section grid in half-metre offsets. At 4 m spacing all 8 phases see the bottom. At 13 m only 13 of 26 phases even see a depression and 9 see bottom. At 32 m the counts are 13 and 9 of 64. Use explicit bank and bed lines in the join, then a water stripe. More noise cannot restore a missed channel.
- Sampled six nested 97² grids at 10, 20, 40, 80, 160 and 320 m on the invented hills. Height evaluation took 8 ms, float heights 0.226 MB. A full inner level and five levels with 48² central cells removed need 87,552 triangles **before** stitching. Reach is only ±15.36 km. Another level adds 13,824. A wholesale switch costs more than the present 85,728 ground triangles even before attaching to the square. For flight, move a small area of extra detail over the fixed mesh and retire detail behind it.

![Mountain relief and haze comparison](g/relief.jpg)

At left are the original samples. In the middle I displaced only higher ground using ridged 135 m noise, easing in away from the border. A separate 8 m sampling grid from 0.5 to 7 km north took 18 ms, zero change below 55 m, up to 74 m elsewhere. **Reject that amplitude.** It sharpens the triangular teeth and invents spurs. Try rock normals first, then small drainage-aligned cuts limited by local relief, zero at measured points, ridges that define the skyline, water, buildings and earthworks. At right the upper slopes keep more contrast. That helps more than the extra teeth.

### Separate colour from illumination

On a synthetic 2048 × 1024 single-channel tile I used two crop reflectances (0.09, 0.18), fine stripes, a 30% gain jump and diagonal shadows at 36% brightness. Normalising each half by its per-crop median took the mean absolute error from 0.02855 to 0.01300. Fading dark outliers back to cover and retaining 55% of the remaining variation gave **0.00440**. Mean jump across the centre columns fell from 0.04633 to 0.00050. Both steps together took 0.13 s. This deliberately favourable experiment knows the true cover and tile split. A dark crop can look like a shadow. Use overlapping same-cover samples, confidence and a neutral fallback. Never promise recovery of occluded detail.

In a second calculation I mixed cover, slope, elevation, month and a synthetic photo on 2.10 million samples of the mountain terrain. Dry crop brightness went from 0.092 to 0.164 before mixing, exposed rock faded in from 55 to 95% grade, snow from 950 to 1,300 m with steep faces excluded. Photo detail contributed up to 45% with a shadow mask. A separate roughness channel used cover, season, rock, snow and a low-ground wetness proxy. Mean crop brightness changed from 0.107 to 0.162, roughness from 0.755 to 0.718. Both mixes took 0.155 s with masks already computed. These are working values only. Low ground alone is a poor predictor of wetness. Use actual drainage and water proximity.

On a horizontal 10 km ray the existing 40 km clear-air coefficient transmits 38% of the contrast. Trial optical depth scaled by exp(−mean height / 1,200 m) left 42% at 150 m, 76% at 1,500 m. A factor up to 1.58 towards the sun took those to 26% and 64%. These are example weights, not a calibration. Integrate along a sloping path for production. The low-sun proxy can glow through the mountain. Check sun visibility first.

### Can trees turn with the camera?

![A wood clump midway between baked views. Mixing gives two transparent edges.](g/wood.jpg)

13 overlapping ellipsoids, seed 411, 160 × 160 × 80 density cells. Sum extinction along the view and exponentiate to give light passing through. At 22.5° compare with the fine projection. Mean absolute transmission error over the full frame was **0.106** for the nearest of eight directions, **0.093** mixing its two neighbours, **0.036** for a 40 × 40 × 20 averaged volume. The mixed image has two ghosts. The coarse volume loses the small holes. Eight 160 × 80 float masks took 0.79 s to make and 0.41 MB. One coarse projection took 2.5 ms, density 0.128 MB. This measures a clump against itself, without multiple scattering or actual foliage. Keep solid crowns with small gaps on exposed edges. Use the existing canopy inside.

### Buildings, movement and the long view

- **Footprints.** Passed 400 invented 10 × 14 m map-shaped rectangles, 20 per row, first row y = 487…501 m then every 32 m, through `core/real_houses.py:63–102` and `height_of`. At square half-widths 500 / 850 / 1,200 m the counts kept were **0 / 220 / 400** in 0.011 / 0.191 / 0.341 s. The two-metre margin rightly rejects cut buildings. A separate far pass starting at the edge would lose the straddlers twice. Clean complete outlines in a padded area once, give each a single owner by ID, then simplify. A bigger rectangle alone cannot supply absent data. B uses invented rectangular footprints, grouped roofs, chimneys and a tower. It does not retrieve real outlines.
- **Water.** For air into water at index 1.33, unpolarised Fresnel reflection is 2.0% straight down, 34.7% at 10° above the surface and 89.6% at 1°. Preserve the reflected sky and dark hull at grazing angles. C mirrors the geometry about a nominal flat plane and jitters the sample. The study cannot settle ripple scale, sea-level accuracy or ray noise.

![Low sun, rotor movement and lit window accents](g/turn.jpg)

- **Motion.** At 12 rpm a half-second advances 36°. At 24 fps and 1,920 px across 60°, a 50 m blade tip at 1.5 km can move 2.9 px/frame. A two-second projection of 80 vehicle points at 14 m/s across the view at 1 km, 32 smoke samples drifting 4 m/s and rising 2.5 m/s at 2.2 km, and 18 bird points at 12 m/s with a small bob at 850 m gave mean shifts 0.97 / 0.15 / 0.99 px per frame. Coordinates for 49 frames took 0.102 MB and under 1 ms total. Only the rotors and window accents were drawn. Tiny points can flicker. Start with rotors and paired vehicle lights at dusk. Leave smoke and birds opt-in.
- **Panorama.** Projected the invented hills from eight headings 45° apart into a 2,048 × 128 cylindrical RGB strip. 1.05 s and 0.79 MB, a sampling exercise without seam repair or export. At this resolution only 341 samples span 60°. Use around 12k horizontally for a 1,920 px shot. A fixed panorama misses sideways motion near the image centre by roughly focal length in pixels × travel / depth. For a 10 m move the errors at 0.5 / 3 / 10 / 30 km are 33 / 5.5 / 1.7 / 0.55 px. Reprojecting or actually drawing the nearer 3 km fixes the first example. The first frozen layer can still slip 5.5 px. A 100 m flight makes every error ten times larger. Bake for a locked viewpoint, keep geometry for travel.

![Moving right. Fixed strip, near geometry with a baked distance, and full geometry.](g/flight.jpg)

A second bake at 50 m used eight views of the invented mountains, 4,096 × 320 RGB, 3.93 MB and 3.72 s. Move 100 m right with the same heading. Compared with drawing everything from the new position, the mean absolute byte difference per colour channel fell from 11.32 for the frozen view to 1.29 with live pixels inside 3 km. Measured on the middle 380 rows of a 960 × 480 view, before the horizontal crop shown. The foreground road moves out of view correctly. Look above the wood for the remaining discontinuity on the rock face. The composite uses full geometry to identify the near pixels. It measures the visual limit of that split, not a speedup.

## What to spend on the picture

Use the first six measurements as the starting point. The table gives **planning estimates**, not Blender timings. Each row assumes one 1 km² site plus 30 km outwards, only the stated batch of extra detail near the square or along the shot. Time is extra CPU preparation per build unless marked per frame. MB is **working allowance** for that option, before Blender and GPU duplication, with raw sizes where calculable. Work is person-days including integration and checks. Rows overlap. Do not add them up as a forecast. Live costs describe what to measure on the owner’s GPU. A flight can see the sides and tops that an eye-level still hides.

| Technique and picture gain | Added time / MB / work, estimate | Live view | Moving camera or flight |
|---|---|---|---|
| 1 · Camera-centred fine rings bring back a close bank after leaving the site. [Geometry clipmaps](https://developer.nvidia.com/gpugems/gpugems2/part-i-geometric-complexity/chapter-2-terrain-rendering-using-gpu-based-geometry) | 0.1–0.5 s / 5–12 MB / 5–9 days for a moving patch | Stick with fixed rings for ordinary orbit. Replace cells, never overlay another ground. | Snap updates to whole cells, blend to coarse heights at outer edges. Prefetch along the path. Do not move the edited border. |
| 2 · Erosion, secondary ridges, ditches, headlands and banks give relief at low sun. | 0.05–0.4 s / 2–6 MB / 3–6 days for a local height and normal patch | Normals for unresolved texture. Spend actual vertices at bank breaks. | Anchor to world coordinates. Constrain drainage downhill, spare flats, coasts and infrastructure. Suppress unsupported changes in real-place mode. |
| 3 · One cover, slope, elevation and month table for colour and roughness carries a field across the edge. | 0.1–0.5 s / 2.1 MB for one 8-bit 2048 × 1024 roughness plane / 2–4 days | Reuse existing colour texture and water mask. Filter tramlines with distance. | World-space parcel IDs keep colour and furrows still. Recompute on month change, never on a camera turn. |
| 4 · Optional satellite modulation preserves large patterns without baked tile boundaries. | 0.3–1.5 s / 16–64 MB scratch in strips / 3–5 days, plus existing 9–31 MB photo download when chosen | Bake once into existing dry colour. Keep current credit and offline fallback. | No view-dependent corrections. Check the same field under opposite sun angles. No dark duplicate shadow. |
| 5 · Height, distance and sun haze separates ridges. [Bruneton](https://ebruneton.github.io/precomputed_atmospheric_scattering/) | <0.1 s / <1 MB for analytic parameters / 2–4 days | One extinction calculation with existing weather. Avoid another whole-screen fog pass. | Follow altitude smoothly through valleys. Keep sky direction, mirrors and the fade into the rim consistent. |
| 6 · 500 irregular crowns with light through gaps make a broken forest edge. [Leaf shading](https://developer.nvidia.com/gpugems/gpugems3/part-i-geometry/chapter-4-next-generation-speedtree-rendering) | 0.05–0.4 s / 1–3 MB / 2–4 days | Reassign up to 13,000 existing single-tree triangles. Limit cutout layers. | Trunks, varied heights and shaded interiors survive side motion. Keep canopy tops for overflight. |
| 7 · Eight-direction cards for 1,000 middle-distance clumps fill holes cheaply. | 1–10 s once to bake / 8.4 MB for four kinds × eight 256² RGBA8 views / 3–5 days | 2,000 triangles, but overlapping alpha pixels still cost time. | At 45° changes edges pop. Mixing ghosts. Switch to crowns for close travel and overhead views. |
| 8 · Volume for a backlit grove gives internal depth. [Transmittance](https://pbr-book.org/4ed/Volume_Scattering/Transmittance) | 0.2–2 s / 16.8 MB for one 512 × 512 × 32 half-float density block / 5–10 days | 16–64 samples per covered pixel can dominate a view. Keep off by default. | Continuous turn, soft outline, noisy at low samples. Restrict to a hero shot. |
| 9 · Footprint blocks with real roof axes, chimneys, occasional spire and selected warm windows. | 0.3–1.2 s / 2–8 MB / 4–7 days for 400 complete outlines already available | Replace random blocks. Bake window masks, no lamp per window. | Preserve courtyards, end walls and roof direction. A solid roof must replace a façade card before climbing. |
| 10 · 20–60 landmarks make the horizon belong to a place. | 0.05–0.4 s / 0.5–3 MB / 3–6 days for first families | Budget about 4,000 triangles. Preserve openings under booms, remove railings first. | Keep tall objects solid. Fade unresolved wires by coverage, never turn a pylon or ship to face the camera. |
| 11 · Rotors and car lights give scale. Smoke follows wind, birds cross the skyline. | 0.1–0.5 s / 1–4 MB / 2–4 days for rotors and points, another 3–6 for plumes and flocks | Use transforms and emissive pairs, a few soft plume slices and grouped bird strokes. Pause expensive effects while dragging. | Derive phase from time and stable ID. Seek backwards, scrub and check motion blur. Suppress subpixel flicker and avoid reflected duplicate suns. |
| 12 · Grazing water returns sky, hulls and cranes to the basin. | <0.1 s / <1 MB to align existing looks / 1–3 days. Optional half-HD reflection colour + depth about 6.2 MB | Existing glossy path first. A planar pass redraws reflected objects each frame. | Recompute from the current viewpoint. Match sea height, ripple scale, roughness and normal direction across the edge. Screen-only reflections can lose offscreen cranes. |
| 13 · Bake the app’s own distant land once around the shot and retain near geometry for parallax. | 5–40 s per bake / 75.5 MB for 12,288 × 1,024 RGBA8 + 16-bit depth / 4–7 days | Cheap lookup after bake. Use a horizon strip with the live sky above. Include a separate rear layer to fill exposed holes if reprojecting. | Only for a locked tripod or tightly bounded move. Invalidate on sun, edit, weather, height or season changes. Revert to mesh on travel. |
| 14 · Ready sky with land immediately supplies fine distant detail for an invented backdrop. | 0.5–4 s from local disk / 67 MB per 4,096 × 2,048 RGBA half-float before mipmaps / 1–2 days to select and align via existing assets | One environment lookup. Rotate horizon and key light together. Check a chrome surface. | No translational parallax. Fixed shadows and unrelated terrain betray a flight or a real place. Skip for h. |

**Lighting and data contracts.** In `blender/outdoor_looks.py:90–157` the clear-air contribution already limits distance to three times distance from the edge and fades the rim from 21 to 29.1 km. Cycles uses a sky portal, EEVEE a glossy approximation. Retain the position and coverage outputs for the weather compositor. Apply only the additional optical depth once, including at the join. Lines 172–213 already mix water at IOR 1.33 with a roughness of 0.16 and bumped normals. Lines 222–273 already cut holes and shade crowns. My simpler baseline overstates the solidity of the woods and omits the app’s actual reflected objects. Check these three effects in the real renderer before spending more.

For the ground, pick the base from cover and month, increase exposed rock on steep slopes, use elevation with region for snow and tree limits, and darken damp banks while lowering roughness. Derive roughness from the material and wetness, never from photograph brightness alone. The 0863d report identifies the optional 2021 WorldCover Sentinel-2 composite as CC BY 4.0. Preserve the existing separate consent, attribution and change notice for modified imagery. No satellite image was used here.

**Ready skies, source judgement.** [Kloofendal 48d Partly Cloudy](https://polyhaven.com/a/kloofendal_48d_partly_cloudy) has real grassy hills, rock and midday sun. Useful behind invented rolling ground, wrong behind a flat polder or working quay. Compare [Kloppenheim 06 Pure Sky](https://polyhaven.com/a/kloppenheim_06_puresky) for sunrise with the app’s own land. [Poly Haven’s asset terms](https://polyhaven.com/license) allow commercial use and redistribution of CC0 assets without required attribution. Website previews and API access have separate terms. Use the existing Assets route in [Company use, row 10](../../docs/COMPANY-USE.md), including online restrictions. No downloaded sky, preview, photo or map belongs in this study. Extra searches ran out of connector credits. These examples cover one provider. No other provider’s rights are assumed.

## Brief for h

**Build toward B.** The goal is to follow a route out of the square and recognise the district by its skyline, including from a moving camera. Give i the physical joint. Give h the continuation beyond it and the distant objects. No AI, additional download or new sky required for the default.

| Order | Work to hand over | Expected gain and cost for the first pass |
|---|---|---|
| 1 · Keep the route | Agree with i on one list of crossings. Carry stable ID, centre and tangent, width and crossfall, levels, material, wet edges, marking and row phase, known end, source and confidence. Reserve corridors before population. Share parcel colour and fade only loose detail over roughly 340 m. | Targets the 13 simultaneous ends and part of the 8 pattern breaks. High value at 30 m. About 3–5 days for h, 0.1–0.5 s preparation, 2–6 MB and up to 6k reassigned triangles. |
| 2 · Make the district legible | In `core/place_far.py` separate use and placement from the mesh budget. Respect available complete footprints, industrial yards, shipping lanes and land cover. Group inferred roofs by street. Begin with halls, tanks, ship profiles, cranes, spires and turbines. Keep treetops inside woods and spend individual crowns on visible gaps and edges. | Targets 18 wrong town patterns, 8 empty skylines and some wood edges. Biggest difference from A to B. About 7–12 days, 0.4–1.5 s, 4–12 MB. Replace generic blocks. Reserve 4k triangles for landmarks first. |
| 3 · Match light and distance | In `blender/outdoor_looks.py` and the existing weather path, compare B with C under opposite suns. Unify wetness, elevation and month. Preserve water reflections and add height-aware haze only where it improves separation. Trial rotors after stills agree. | Better valley depth, shore and low-sun continuity. Smaller gain in ordinary clear polder views. About 4–8 days, 0.2–1 s, 2–8 MB held, no second ground mesh. Keep satellite correction and moving patches separate if needed. |

**An example allocation for these squares** is 85,728 ground + 6,000 continuation + 27,000 woods + 25,000 buildings + 4,000 landmarks = **147,728**. Count the actual stitched ground first. If it grows, drop invisible backs of distant groups only where unseen throughout the shot, then trim small inferred detail, combine roof masses or paint the least visible patches. Never sacrifice the seam, a known route or a user edit. For unrestricted orbit use complete closed silhouettes. Keep geometry stable through a shot.

**Data and ownership.** Accept existing authorised inputs only. A complete mapped feature wins over inference. If only town cover is available, mark layout as a guess, keep named landmarks out and retain a working offline fallback. Seed by place number, kind and lasting feature ID in world coordinates. Store editable source pieces separately from the grouped display meshes. Keep the existing accidental-selection, Fit and clash exclusions for the far display. Explicitly editing, moving or deleting a piece must survive regeneration, undo and reopening. The camera may change its detail, never its position or identity.

**Show before accepting.** Repeat the two 50 m views and the worst of the 72, then a slow orbit and a flight crossing the join in both directions. Compare live, Cycles still, film and reflections at identical frames, especially silhouettes, window switching, wires, water and fog. Vary lens, season and sea level. Include an old saved place, no photo, partial coverage, missing files, cancelled rebuild, manual changes and 0863a’s nasty maps. Check i’s grade and gap limits, 150,000 triangles, ≤3 MB of heights and ≤5% extra turn time against Heavy without far land. The old CPU report was already near that last limit. Measure build, peak memory and frame times again on CPU and the owner’s GPU. Send 1, 4 and 25 km² results to 1020f. The 1.2× town generation limit in the opening brief applies to b and c together.

**Scope and limits.** Second AI, 30 December 2026. The assignment lists GPT-6.3 Astra · High. The session identifies GPT-6 without a verifiable picker variant or effort setting. High effort fits the geometry and motion comparisons. Findings and original study pictures only. No app code changed. No task branch pushed. No test suite run. All findings commits marked `[skip ci]`. No production flight, hardware benchmark, real-place accuracy check or licence review beyond the cited material. The rankings and budgets guide a build choice. They are not acceptance results.

READY FOR THE LEAD: 1020g
