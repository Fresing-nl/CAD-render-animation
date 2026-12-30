# 1020g – What makes the far land believable?

**Meant to reach** a believable view beyond the square, from the ground and from a flight.

**Reached** six invented places in all 72 views, four treatments of the join and three choices for the same two views.

**Not part of it** are finished app renders. The simple foreground, lighting and water are stand-ins. The end of the road still needs a real destination, and some of the cranes repeat too neatly.

**Next** give the actual join to i and the background you choose to h. Keep both within today’s triangle limit.

**You pick** A, B or C. I recommend **B**. Follow the ditches in the left picture and look across the basin on the right. B is the first where the far bank reads as a port. Keep the existing water reflection in the app whichever you choose.

### A · Continue what is there

![A. The field lines run on, but the port still has houses on the far bank.](g/A.jpg)

### B · Add the right buildings and landmarks

![B. A village, tower and turbines on the left. Sheds, stacks, ship and cranes on the right.](g/B.jpg)

### C · Also vary the season and the light on the water

![C. Ochre fields and warmer foliage on the left. Broken reflections on the right.](g/C.jpg)

All three pairs use the same 50 m cameras and clear sky. A includes all four join ideas below. B replaces groups of houses in the view, reserving space for local silhouettes. C adds a late-season tint, stronger field texture, height and sun weighting in the haze and a crude mirrored pass. The last effect illustrates a cue to preserve in live view. Cycles already has glossy water. C’s reflected shapes are too sharp in places.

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

**How made.** A separate CPU triangle rasterizer projected the returned ground, canopy, trees and town, with the maker’s 2048 × 1024 colour and water data. A simple near plane and invented approach, approximate edge tint, contact shadows, analytic shoreline masks, grazing sky reflection and depth haze isolate the cues. The coast deliberately has grass in the supplied border colour where the near surface shows sand. This demonstrates a mismatch, not a bug report against the app. No Blender materials, atmospheric passes or real map data were captured. Ignore any clipped shadows, faceted near trees, unlit windows and the absence of reflected buildings in these baseline views.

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
| 05 · Follow a feature | Extended field pattern to an oblique tree belt, leaving openings. The ditch still stops early. | Moved the visual boundary to a line of sheds. The quay edge still stops. | Move the change of detail to a mapped dyke, wood edge, motorway or yard back. Leave the legal square and edit boundary alone. No invented hedge around every site. |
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
