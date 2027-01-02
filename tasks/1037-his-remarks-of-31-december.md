# 1037 – His remarks of 31 December (lead, 31 Dec, 18:00)

**From:** the owner's list of reviews, 31 Dec. His words stand in each part. What he said OK to goes in by 1036.
**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1037<part>-…` · every push `[skip ci]`, the last one `[full run]` · do not queue

| Part | What | Starts | His OK |
| --- | --- | --- | --- |
| **a** | The wake when a ship slows down, slowly and quickly; and a faster wake | **now**, from `task/1026d-one-order` (its one red test is a list of the guide, 1038b mends it) | clip |
| **b** | The wet at the hull, round 3 | **now** | clip |
| **c** | Loaders and dumpers, round 3: as they are really built, with their hydraulics | **now** | pictures |
| **d** | Fire and rescue trucks: the outside in detail, checked as an engineer would | 1036b is green | pictures |
| **e** | Inside the truck bodies: wheels, shelves, tools, lashing | 1036b is green; beside d | pictures |
| **f** | Yards, quays and fields by kind of work | **now**, from `task/1036f-workshops-and-yards` (green) | pictures |
| **g** | Fences, walls and hedges: winter, untrimmed, sizes, and which stands where | **now**, from `task/1031c-gardens-and-streets` (one test of the far land is mended in 1038b) | pictures |
| **h** | Things for quays, ports and yards that hold up close by | 1031c is green, and his pick between 1034a and b | pictures |
| **i** | Wear and rust on a chosen area only | 1036e is green | pictures |
| **j** | A look at two clips: fill, carry, empty; jets and sprays | done: `tasks/1037/CLIPS-2nd.md` | – |
| **k** | Seasons for the whole place, the far land with it | 1020h and 1035j on `main`; brief later (lead) | pictures |
| **l** | Fill, carry, empty, round 2 (0898b) | **now**, from `claude/sleepy-carson-atg0kp` | clip |
| **m** | Jets and sprays, round 2 (0898c) | **now**, from `claude/happy-bardeen-5xfn4a` | clip |

**For all parts:** the page for his look follows `tasks/OWNER-PAGES.md` (Meant to reach, Reached, Not part of it, Next, before the first picture; his remark quoted). **How a thing is built decides how it is drawn** (`tasks/1034-things-that-look-real.md`, points 1 – 4). Photos and makers' drawings are read first, links only, sizes with their source or "guess". Somebody who did not draw it holds the pictures against the photos and names what gives them away; that is mended, twice. New test files get a recorded time (`tools/ci_status.py --time`) before the full run. End with "READY FOR THE LEAD: 1037<part>".

# 1037a – The wake when a ship slows down

**His words (0838d, round 2):** "Looks better, what happens when boats/ships slow down, how does the water act then. Slow down slowly and quickly can look different and the waves it creates. And could we improve performance."
**Area:** `core/wake*.py`, `core/water_*.py` of 0838 and 1026d, their nodes and tests.
1. **Read first, write it down** (`tasks/1037/REF-slowing.md`): what really happens, with films and sources. To check there, not to take from here: a boat that comes off the plane sinks at the stern and her own stern wave catches up, lifts and passes her; the waves she made go on at their own speed while she falls behind them, so the V runs ahead past the bow; the white water at the stern stops being fed and fades in place; engines astern throw white water forward along the sides; a big ship takes minutes and kilometres and shows almost none of it.
2. **What the app must do:** each piece of wave keeps the speed and length it was born with. The speed of the ship now only decides what is born now. So it follows by itself that waves overtake a ship that slows. Hull trim and sinkage go along where the boat has them (0890, 0843).
3. **Five cases on one page and in one clip,** each beside a film's still: planing boat eases off over 10 s; the same, throttle shut; full astern; a 90 m ship slows over 3 minutes (speeded up, said so); speeding up again through her own waves. In a bend too.
4. **Nothing jumps:** no line that switches on or off; the height at a fixed point changes smoothly over frames (a test with numbers); the picture is the same whichever frame one starts from.
5. **Faster:** measure first, on one named machine: a frame with 1, 3 and 8 boats, split into waves, foam, the sea's mesh and drawing. Then mend what costs most: only waves that still have height, one table per hull instead of one per point, nothing for a boat that lies still for long. Aim: half of today's time with 3 boats, the same picture within 1 cm. Say what was reached, not only the aim.

# 1037b – The wet at the hull, round 3 (0864a)

**His words:** "Not yet. In this video the wet at the hull is higher than the waves, so not yet good."
**From:** `claude/sharp-shannon-675uvx`, with `main` merged in first (six files clash; `blender/surroundings.py` is the hard one) · **Reads:** 0864a's report, both rounds · clip as before: private repository `Fresing-nl/fresing-render-clips`, `0864a/clip.mp4`
1. **Find the reason first, with numbers.** At 40 places along the hull, for every frame: the height of the water **as it is drawn there** and the top of the wet band. How far does the band stand above the highest water of the last 20 seconds? Suspects: the band takes the sea's greatest wave and not what reached this place; it takes the open sea's height and not the water at the hull; the ship's own heave and roll is counted on one side only; the band never dries.
2. **The rule:** a place is wet when the drawn water was there. Its top is the highest water at **that** place in the last while, plus a little for run-up that depends on the wave there (sources; a few per cent of the wave, not a fixed height). It dries from the top down, in minutes in the sun, and only shine and darkness go, no hard line. Spray wets the bow higher, in drops and runs, only where spray is drawn.
3. **Test:** in calm water, Beaufort 3 and 6, ship lying, sailing and rolling: nowhere is the band's top more than that run-up above the highest drawn water, nowhere is drawn water above a dry hull. Tried on a quay wall and a pile too.
4. **The clip:** the same camera as before and one closer, 12 s, old and new beside one another, and one still with the highest water drawn as a thin line, so that he can see it.

# 1037c – Loaders and dumpers, round 3 (0891f)

**His words:** "I want them to be more detailed and realistic, take a deeper look in the engineering and how the hydraulics run to them and such."
**From:** `claude/elegant-davinci-jsod0d` with `main` merged in first (nine files) · 0891g (bulldozer, roller, grader) stands on the same branch's shapes and waits for this one
1. **One machine done fully first: the 20 t wheel loader.** His look at that one alone, before the others are touched: "READY FOR THE LEAD: 1037c, the first one".
2. **`tasks/1037/REF-loader.md` before drawing:** how it is built, from service manuals, makers' cutaways, parts books and photos: front and rear frame and the joint between them, both steering cylinders; the lifting arm as welded plates with their cross tube; the Z-linkage with its real pin places; axles with their hubs and the rear one that swings; engine, cooler, tank, counterweight; cab on its mounts; steps, rails, lamps, mirrors.
3. **The hydraulics as one circuit, not as decoration:** pump at the engine or gearbox → valve block in the front frame → steel pipes clamped along the frame and arm → hoses only where something turns → cylinder ports, two for each cylinder; steering lines across the middle joint; the third function to the quick coupler. Every line starts and ends in a fitting, has a diameter that suits its cylinder, a bend no tighter than its maker allows, and clamps at a real distance. Hoses move with the joint and keep their length: checked in 30 poses.
4. **Checked as an engineer would:** the bucket's reach, dump height, breakout and tipping angle against the maker's table (within 5 %); cylinders long enough at both ends; pins with bushes, bolts and grease nipples; nothing through anything over the whole movement; a machine that can steer to its real angle.
5. **Then the others,** by the same pieces: small and large loader, backhoe, skid steer, track loader, bent and stiff dumper, site dumpers. The dumper's tub cylinders, the bent joint, its suspension.
6. Close-up, Normal and Light as today; the Close-up may cost more, the other two not.

# 1037d – Fire and rescue trucks: outside (0894d)

**His words:** "Some of the parts on the outside could get some more details, and take a little look at the engineering."
**From:** 1036b's branch · read `tasks/0894/REF-special.md`, 0894d's report
1. First a list by a second pair of eyes: his five trucks from 1.5 m, all four sides and the roof, against photos: the twenty things that give them away, worst first. Those twenty are the work.
2. Likely among them: pump panel with gauges, valves, couplings and caps; roller shutters with their slats, bar handle and rail; hose reel; ladder on its rollers and the gantry that lowers it; light mast; outlets, handrails, treads and steps with fixings; beacons with a lens and a foot; reflective stripes that follow edges; hinges, seals and gaps of locker doors.
3. **Engineering:** axle loads with full tank and crew, roughly (sizes and weights with source); the turntable ladder's joint, its hydraulic and electric way through the middle, its legs with pads on the ground, reach against the maker's curve; pump driven by a shaft that exists; water pipes from tank to pump to monitor. What is wrong is mended; what is a guess is said.

# 1037e – Inside the truck bodies (0893b)

**His words:** "Looks good, but the parts used in interiors like the wheels, shelves and such can get more details and look more like the real thing."
**From:** 1036b's branch · new files under `core/vehicles/` for the things, the bodies only ask for them
Every thing that stands or hangs in 0893b's bodies, on a list with its number of uses; each drawn again so that it holds at 1 m: **spare and race wheels** (tyre with a real tread and side wall, writing left out; rim with nuts, valve, weights), **wheel racks**, **shelves and drawers** (folded steel, uprights with slots, hooks, stops, runners), tool cabinets, tool boards with outlines, benches, jacks, trolleys, fuel cans, gas bottles, straps with ratchets, lashing rails with holes and fittings in them, load bars, lamps, cable ducts, sockets, awning and tail lift inside, animals' partitions, meat rail and hooks, crates and pallets. Goods stand on the floor, are held as goods are held, and there is some disorder. Doors open: nothing in the way. The same number of things costs at most 1.5 x at Normal.

# 1037f – Yards, quays and fields by kind of work (0860h)

**His words:** "Looks decent, but for extra realism there should be different categories of industrial yards, quays and fields and place objects in its categories, and objects can have more details."
**From:** 1036f's branch · **Area:** `core/area_gen*.py`, `core/yard_goods*.py`, the panel's choice of use, tests
1. **What it has:** five uses for a yard, three for a quay, three for a field. **What it gets,** each with its own ground plan, traffic, things and disorder: *yards* – steel and pipe, cable and reels, containers, timber, building material, scrap and recycling, car and truck dealer, transport depot, machine hire, concrete plant, tank storage, offshore wind parts, boat repair, council depot; *quays* – containers, bulk, heavy lift, wind turbine parts, fishing, ferry and ro-ro, tanker, shipyard, passenger, laid-up; *fields* – building site, lay-down area, farm, solar park, wind park site, quarry, market garden, festival ground, sports.
2. **First a table** (`tasks/1037/REF-yards.md`): per kind three aerial photos and three from the ground (links): what stands where, how far apart, what never stands there, markings, fence, gate, surface, lamps, how full. The rules come out of that table, one file a kind, found by itself.
3. **Things belong to kinds.** Each of the 155 things gets the kinds it may stand in; what is missing is made. No thing in a place where it makes no sense: a test over 200 numbers of each kind.
4. **More detail:** the thirty most used things so that they hold at 1 m. Which way of drawing: the winner of 1034; not picked yet: do 1 – 3 first and say so.
5. A real place (0863) tells a yard its kind from the map (`industrial=`, `landuse=`, `harbour`, the name of the plot's use): the rule as plain data for 1035z.

# 1037g – Fences, walls and hedges (1015f)

**His words:** "Looks decent, there should be more types like one without its leaves in winter, not nicely trimmed ones. Different heights and sizes, such as different plank sizes. And the different ones should be placed logically, like for different types of neighbourhood, country and such."
**From:** 1031c's branch · **Area:** the fence shelf of 1015f, a new `core/fence_rules.py`, tests
1. **Hedges:** beech and hornbeam that keep brown leaves in winter, privet, hawthorn and others bare in winter with their real twigs, conifer, box, laurel, mixed country hedge; trimmed, last year's cut, grown out, with gaps, dead pieces, a post and wire inside; 0.4 to 3.5 m. Season comes from the scene's month.
2. **Fences and walls:** heights 0.4 – 2.4 m; planks 70 – 200 mm wide, 12 – 28 mm thick, gaps 0 – 60 mm, upright, lying, overlapping, both sides, with a leaning post, a changed plank, a rotten foot; posts of wood, concrete and steel; mesh, bar, chain link, palisade, wrought iron, post and rail, dry stone, brick with its cap and bond, render, gabions, concrete panels. Free sizes in the panel, real standard sizes offered first.
3. **Which one stands where:** 1015f’s table "which kinds where" is the start; it becomes a table by country (at least NL, BE, DE, UK, FR, ES, IT, DK, NO, PL, US, JP), by kind of neighbourhood (old town, 1930s rows, new estate, villa, farm, flats, industry, port, school, railway, motorway), by side (street, between neighbours, back, water) and by age of the house. Allowed heights at the street and behind it, with source. Neighbours often share one, some differ, one in a few is worn; the number decides, so it stays the same.
4. A walk down a street of six such places as pictures, summer and January, beside photos. A gate in the same kind as its fence. Nothing on a road, in a house, in water.

# 1037h – Things for quays, ports and yards, close by (1015d)

**His words:** "Looks decent but objects could get some more details. To be able to look real also closer up."
Waits for his pick between 1034a and 1034b: the way that wins is the way these are drawn. Then: 1015d's things in the order of how often they are used, fifteen a lot; each beside three photos at 1 m and 0.3 m; bollards, fenders, ladders, cleats, lamp posts, crane rails, stop blocks, hooks and slings, drums, pallets, containers, big bags first. Names, places and sizes stay (`tasks/1015/THINGS-API.md`). The small outside fittings of 0860c get **more variants** in the same go ("later even more variation of parts should be added").

# 1037i – Wear on a chosen area only (0921a)

**His words:** "Could an area be selected to adjust it separately from the rest? For example a machine is on a ship and gets lowered down into water, but not the entire machine goes down into the ocean, only a part of it. Then it would be nice to be able to select the area where water touches and do more rust or wear or so over that part."
**From:** 1036e's branch · read `tasks/0921/WEAR-API.md` · **Area:** a new `core/wear_areas.py`, `blender/wear_areas.py`, its panel section, "FR condition"
1. **An area is one of four:** *Below a height* (a level one drags in the view; **on the machine**, so it goes along when the machine moves), *In a box or a ball* that one places, *Chosen parts*, and **Where the water came**: Build or a button runs through the animation and keeps, per part, the highest line the sea reached. The last one is his example in one click.
2. Each area has 0921a's six sliders of its own, as **more or less than the rest**, a soft edge in cm and a ragged one (rust and salt do not end in a line), and an order when two overlap. Ready ones: *Splash zone* (most rust just above the water), *Under water* (growth, dull, little dust), *Rubbed by a cable*, *Walked on*.
3. Areas are saved with the project, follow a model update by part and place, copy along with a machine, and are undone in one step. They hold in the 3D view, renders, the queue and the server.
4. At all six sliders 0 the area is not to be seen. Cost: at most 5 % render time with three areas; nothing with none.
5. PC-check line, tour stop, guide with pictures, tooltips. The picture for him: a frame half lowered in the sea and back on deck, before and after.

# 1037j – A look at two clips

**His words:** 0898b, *fill, carry, empty*: "It is a decent test but far from good. Maybe ChatGPT should take a look at the video." 0898c, *jets and sprays*: "Looks pretty decent, have ChatGPT check the video out and see if it has something that is wrong."
**Findings only, no code, no run.** Read `tasks/CLIP-REVIEW.md`, `tasks/0898-vehicles-that-work-with-material.md` (briefs and reports of b and c). 0898c's clip: `tasks/0898/jets_clip.mp4` on `claude/happy-bardeen-5xfn4a`. **0898b's clip is on no branch: the owner attaches it** to the chat. If it is missing, do 0898c first and ask him for it in your last line.
- For each: what is wrong, by frame number, worst first; what a real one does there (film or photo, link); what to change, in words the builder can use.
- 0898b most of all: does the material fall, heap at its real angle, slide out and settle like sand, gravel or earth; does the volume stay the same from bucket to truck to heap; dust; does the machine carry the weight; the loop.
- 0898c: arc against speed and nozzle size, where it breaks into drops, mist and wind, what it does where it lands, runs down and wets.
- Write `tasks/1037/CLIPS-2nd.md` on `main` (`[skip ci]`) with an order of work for a round 2 of each and which faults are one cause.

# 1037l – Fill, carry, empty, round 2 (0898b)

**His words:** "It is a decent test but far from good. Maybe ChatGPT should take a look at the video."
**Read first:** `tasks/1037/CLIPS-2nd.md`, the part 0898b: it names what is wrong by picture number, which faults have one cause, and where in the code. · **Branch:** `task/1037l-fill-carry-empty` from `claude/sleepy-carson-atg0kp`, `main` merged in first · **Area:** `core/carried.py`, `blender/carried_draw.py`, `blender/carried_example.py`, tests, guide
1. **Is it the movement or the drawing?** At pictures 70, 76 and 94 lay the calculated pieces beside the drawn surface. Say which it is before you change anything; gravity is not the knob.
2. **No strings, no sheets:** neighbours that have moved apart are drawn apart, also when they left together; damp sand breaks into uneven clods, a single piece stays single. The same cause shows at the swing, at the bed and at the mixer: one mend.
3. **The heap forms:** clods land, roll down the flanks and stop at the material's own slope; the heap keeps the grain and the damp colour of what was dug. Sand, gravel and dry earth each once, dry earth with dust that drifts after the grains stop.
4. **The load has weight:** the body sinks a little on its springs when it fills and comes up when it empties, tyres on the ground; the tipping cylinder is there.
5. **The same amount everywhere:** a small table for pictures 0, 54, 76, 104, 145, 180 and the end: bucket, bed, in the air, spilled, on the ground; the sum stays.
6. **The clip:** slower swing, the truck's rear seen from a rear quarter, the mixer in a shot of its own, held until the last clods stop; starts with an empty bed. Speed: a frame no slower than before, same machine.
Seen by somebody who did not make it, beside the films named in the findings. **Done when:** the clip and the page for his look (`tasks/OWNER-PAGES.md`), its tests green locally, pushed with `[skip ci]`. No `[full run]` before his OK. "READY FOR THE LEAD: 1037l".

# 1037m – Jets and sprays, round 2 (0898c)

**His words:** "Looks pretty decent, have ChatGPT check the video out and see if it has something that is wrong."
**Read first:** `tasks/1037/CLIPS-2nd.md`, the part 0898c. The broad arc, the strands and the wet road stay as they are. · **Branch:** `task/1037m-jets` from `claude/happy-bardeen-5xfn4a`, `main` merged in first · **Area:** `core/jets.py`, its drawing and example, tests, guide
1. **What a wall does to the water:** a closed face stops the jet, spray goes back and to the sides, runs down in narrow trails, and a puddle grows where they arrive. Look from the side first whether water goes through at pictures 49 – 60.
2. **The bands at the falling end** (pictures 135 – 142): a steady supply may not look pulsed. Release times spread over the strands, fine drops of neighbouring groups overlap. The tufts at the spray bar may have the same cause: look.
3. **The spray bar's wet strip** comes from where the drops land: thinner and uneven towards its edge.
4. **Mist:** the nozzle set to Mist and named, in front of something dark, in still air and in a side wind, and after it is shut off.
5. **The clip:** one complete hit (dry, sweep on, hold, off, two seconds more), a start and a stop with dribble, the mist alone without the roof stream.
Seen by somebody who did not make it, beside the films named in the findings; speed of a frame before and after. **Done when:** clip and page for his look, tests green locally, `[skip ci]`; no `[full run]` before his OK. "READY FOR THE LEAD: 1037m".

## Reports

### 1037d – Fire and rescue trucks, outside

[Pictures for the owner](1037/d/PROGRESS.md) · [Twenty findings, photographs, dimensions, road reactions and reach](1037/d/REF.md) · [Module notes](layout/1037d.md)

- Built on `task/1037d-fire-outside`, bringing in the required 1036b base at `d6b60b4c3`. Only the running row went to main. Every push used `[skip ci]`. No CI run, queue or merge into main. The running row stays in place pending the owner’s look. The lead has the full run and integration after the owner has seen the pictures.
- A second agent that drew none of the parts compared all five original bodies from four sides and above at about 1.5 m, worst faults first. All twenty items addressed. It then compared twelve new views and seventeen in the second round with reference photographs. See the [two rounds of corrections](1037/d/REF.md#two-comparisons-after-building). The pictures are Blender renders from the geometry. The first trials use Close-up, the final views use Full. Smaller detail settings can omit fittings. The two mechanical cutaways and the turntable view omit surrounding parts.
- Shared code for the five bodies lives in `_fire.py` and the new `_fire_fittings.py`. Also changed the five `fire_*` body modules, `extras/blue_lights.py` and `looks/fire.py`. The shape cache keys for those bodies and lights changed. No release number assigned. Updated the guide and the entry for What's new.
- The rear pump connects to a shaft from the gearbox, tank suction and delivery to the selected monitors. On the examples, the former 5,000 l choice would give 18.23 t on an 18 t chassis. Allowing an extra tonne above the water for foam, crew and equipment selects a lighter 4×2 at 17.36 t. The three-axle 6,000 l example weighs 20.49 t.
- The ladder has a central hydraulic swivel, electrical slip ring, pinned lift and bend cylinders, bearing overlap in the leg cases and four grounded pads. The diagram check uses published projection and height bounds. At 75° the model's floor reaches 26.51 m, below the example's 30.9 m. The five-person projection is a guess. No structural, stability, terrain or hydraulic simulation. The roof ladder carrier is shown folded. Interiors belong to 1037e.
- Local checks with Blender Python. Twelve new checks first failed on the old geometry. All 84 tests in `tests/test_truck_fire.py` passed, then 10 focused checks including a new beacon test and two final window and beacon checks passed (85 distinct fire tests). All 15 fire cases in `tests/test_truck_bodies_special.py` passed. The guide built and 30 selected source and guide tests passed, with a size warning for the 36 MB offline guide. Four browser and search benchmark cases were left out. Checked all 20 linked JPEGs on the picture page, largest 82,144 bytes, and `git diff --check`. The initial cylinder test measured a rotating bounding box. It now measures the barrel along its axis, 690 mm within 1 mm at both ends of travel. No new test file. Reproduce the seven road estimates and six angles with `tasks/1037/d/loads.py`, pictures with `tasks/1037/d/pictures.py`.
- Requested model and effort were GPT-6.3 Astra · High. The session identified itself as GPT-6 Codex, with no more precise variant or effort exposed. High was appropriate for the geometry and load checks.

### 1037e – Inside the truck bodies · 1 January 2027

**Second AI on `task/1037e-truck-interiors`.** [Pictures for the owner](1037/e/PROGRESS.md) · [Counts and timings](1037/e/INVENTORY.md) · [References and sizes](1037/e/REF.md). Started with the 1036b prerequisite at `d6b60b4c3`, incorporated in `54b4e31f6`. The brief specified GPT-6.3 Astra · High. High was appropriate for the geometry and fit checks. This session identifies itself as GPT-6 and does not expose a more precise model or effort setting to verify.

**What changed.** Four shared modules under `core/vehicles/` build the wheels and restraints, workshop equipment, cargo fittings and room fittings. The bodies place them. The 9 m race team truck shows six spare wheels, a tool wall, a partly open drawer and a jack and fuel can in the free bay. The close wheel has 64 tread blocks, a separate rim, five pairs of spokes, nuts, a valve and a weight. No sidewall writing. Other examples include slotted uprights, a pierced lashing track, a folded lift with 1.5 mm between the two treads, a separate inlet for each gas hose and a pivot clear of the horse ramp. The guide and What's new describe where to look.

Loads use the stretches of floor clear of low side openings in boxes and reefers. Short stretches may take fewer pallets or cages. A pallet now supports its cartons at 144 mm, closing a 22 mm gap at Normal. Regenerated the quick-choice fingerprints with `tests/truck_body_prints.py`. Only the 24 open reefers with pallet loads changed out of 168 cases. The horse body can fit the last partition by shortening the leaf at the rear.

**Picture checks.** A separate read-only reviewer (`eyes`) compared the rendered parts with the references in two rounds. The first led to split spokes, shoulder cuts, a clearer jack, changes to the drawer and tools, trolley castors, carton seams, deeper crate grips and less regular hooks. The next led to a shorter rack brace and top tie, driver clips, vice swivel, shelf belts, moulded crate ribs, pallet bands that return under the cross boards, a clearer rail fitting and changes to the gas, stall, load bar and lift assemblies. I inspected the revised Cycles pictures. The shots use the application meshes and materials, with a soft light for the interior.

**Local checks.** Linux, AMD EPYC 9V74, four CPU quota, Blender 5.2.3 through bpy. The wheel test first failed on missing fittings. The custom side door test first failed when a cage reached 260 mm into the doorway. The longest beverage case reached 81,308 triangles. Reduced bottle caps behind other rows, kept the front detail and reran the limits. Close contact checks also exposed gaps at tote grips, pedals, catches and a grab rail. Fixed the supports. The folded-lift test initially compared the coordinates in the wrong direction and now checks the measured gap.

Ran the area tests in batches during the work, with targeted reruns after changes. `test_truck_closed.py` and `test_body_detail.py` gave 114 passes and the beverage limit failure above, then all three beverage limits passed. The two selections covering `test_closed_more.py` and the working poses gave 22 and 94 passes. `test_body_places.py` with `test_closed_works.py` gave 80 passes. The later checks overlap those batches. The limits and saved choices gave 33 passes, the fit checks 23, and the final folded-lift check passed. All twelve added cases live in the existing test file. No new test file. Separate close views of the three-car box with straps and nets and the 9.6 m race team truck half open and set up with awning walls stayed inside 80,000 triangles, kept the tread blocks and passed the contact check.

**Normal cost.** Repeated with rendering stopped, pinned to one CPU, identical options, median of seven timed body builds after a warm-up. Across 18 combinations, the sum of medians went from 4,828.31 to 5,017.08 ms (1.04×). The highest individual ratio was 1.33× for the clinic. Normal triangles were unchanged in 17. The last horse partition added 288 triangles. With equal numbers of partitions on both builds the separate two-stall case was 7,058 triangles both times, 192.39 → 160.03 ms. These are local build measurements. They do not predict frame rates.

**Open for the lead.** The pictures still need the owner's OK. No full CI run, queue or merge into main. No version changes. Check whether existing cached trucks need rebuilding on release. The linked studies cover the main assemblies but I could not verify eight relevant close views and a separate dimensioned drawing for every component. Unsourced sizes are guesses. The review still found a flat look to the small car deck perforations and the jack pump recess. Detail on hidden rows and minor props is simplified. The inventory counts the specified examples. I did not verify every possible mix of custom openings and loads, or physically simulate restraints.
