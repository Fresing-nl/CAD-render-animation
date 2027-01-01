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

### 1037a · A ship slows down · 1 January 2027

**Chat and branch** · Second AI, Codex, `task/1037a-slowing-wake`, with the shared sea order from `task/1026d-one-order` at `5d551aaab`. The brief selected **GPT-6.3 Astra · High**. The session identifies itself as GPT-6 Codex and does not expose the exact picker setting. High was appropriate for keeping the same numbers across the mesh, shading, rig, floating objects and browser.

**For his look** · [Five comparisons and the 56-second clip](1037/a/REVIEW.md) · [Sources](1037/REF-slowing.md) · [Timings and accuracy](1037/a/TIMES.md) · [Progress](1037/a/PROGRESS.md).

**Changed** · The bow pressure and hollow follow the hull. A wave keeps its original speed and spacing as it runs away from its place of birth. A planing boat releases a following crest as she loses lift. The film reads short groups of waves in water coordinates, so it can play any frame first. The same crest lifts and pitches the boat and moves floating objects. A reversing stern jet spreads forward. The wake fades where she passed. A straight steady course, clear water, wave envelopes, expiry and shared map samples cut the work. [Where the calculations live](layout/1037a.md). The guide and What's new explain what to try.

**Checks** · The old calculation gave zero beyond the stopped bow on the first failing test. A gauge 5 m ahead of the final centre and 1 m to the side sampled at 30 frames/s gave 232 mm peak to peak after the sudden stop and 34 mm after easing off. The largest frame step was 7.85 mm or less and the change in that step under 0.56 mm. Reverse visits matched. Cycles read the group's height and slopes at 576 points. The built boat continued to pitch at zero knots. Clearing the film restored speed-controlled trim. The browser test reads the shader in Chromium. 186 local area checks passed across the core, independent wake tests, nodes, wash, fast and driven boats, mesh, web and floating objects. The new file's 13 tests passed and its time is recorded. The local precheck passed.

**Measured** · AMD EPYC 9V74, four CPUs, 320 × 200 water points, 9 m boats. Three at 26 knots took 218.48 → 63.02 ms, three just stopped 232.50 → 107.01 ms. Largest three-boat steady height change 0.032 mm. The old stop erased the waves so its picture necessarily changed. With the new waves held fixed the shortcuts changed height by less than 0.000001 mm in the stop. These are CPU sea-frame timings. Blender has one wake carrier and a separate rendering cost. The table gives 1, 3 and 8 boats and the split.

**Independent checks** · `visual_check` compared two rounds with the films. The first led to releasing the ridges on their own headings and widening reverse wash. The second led to softening the centre band, breaking up regular ripples and showing the older arc in a bend. It also found that moving a take half a second changed the crest, and a later throttle edit changed earlier water. Both have tests. I corrected those, removed a false ridge ahead before a stop and regenerated the film. No other agent wrote code. The starting branches both added tour and question entries. I kept both sets and settled the shared lists. A separate example export reported crane count differences during setup. I left that prerequisite's export unchanged.

**Limits and handoff** · The film is a CPU illustration of the app's fields with its own lighting and texture. The real stills illustrate individual features, with no known throttle orders. The stern bands can still look blunt and the trough dark. The one-second sampling, ten-second packet window, deep-water dispersion and response of the hull are visual approximations. The large ship covers 556 m in three minutes at the chosen speeds. The guide built. Its known section-list test still fails at `exploded-views` on this base (1038b). The standalone undo check skipped because the required Blender 5.2.3 executable was absent. The local app tests use the bpy module. The final push requests the full run. The lead has the review, queue and merge after the owner's look.

**First full run and correction** · [Run 53138508767](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53138508767) found two omissions in 1037a. I copied the updated film notice into the packaged notices and recorded the three rebuildable node group keys as derived. All 30 About and compatibility checks then passed locally. The guide section order and the capacity test for a simulated 33% growth in the test suite were red. The latter gives exactly the same 179 jobs on the untouched base at `cef3fcd5c`. The crane clash time limit and a truck fog-lamp comparison also failed on that runner. Both passed when rerun locally. No CI limits, truck, crane or guide lists were changed. Per SECOND-AI the correction requests another full run.


### 1037b – Wet at the hull, round 3 · 31 December

[Owner page](1037/b/PROGRESS.md) · [Highest water marked](1037/b/highest.jpg) · [Sources, method and results](1037/b/REF.md) · [All 13,000 readings](1037/b/readings.csv.gz)

His point was right. The ship moored in the quay scene shares a mesh with the wall. It inherited the wall's 1.9 multiplier on the whole sea's crest estimate, leaving a permanent 1.941 m damp height. The analytic surface also missed the displaced one by 16.6 cm RMS. The shader could extend the film even farther. This ship did not move. The fault showed up without any heave or roll.

At 40 stations through all 325 original frames the old top stood a median 1.07 m too high against the previous 20 seconds of drawn water. At the worst spot (frame 121, x = 1.5 m) water reached 0.883 m, the old effect reached 2.880 m and the new one reaches 0.936 m. Largest excess over the measured high fell from 1.997 m to 0.063 m. **All 13,000 new tops were within the local high plus the wash allowance.** The same independent rays hit the same water in the two runs.

- The material now follows intersections with the displaced sea in coordinates fixed to each part. Hull motion counts once. The extra wash uses 3% of the rise from a recent local trough, an artistic guess. Calm water adds nothing. The shine drains first. The darker mark holds for 20 seconds, then dries from the top down, about two minutes total in sun or five in shade. Only live bow spray touching the surface adds higher drops and runs.
- I measured the old fault before changing the shader. The old calm-water check still had a film strength of 0.583 at 4 cm above flat water. The new one leaves that point dry. The two independent picture checks picked out weak runoff and then a missing glint at the receding edge. I adjusted the streaks and tightened the reflection close to the wave. The paint, rust and white stripe stay put.
- Calm, Beaufort 3 and 6 each cover a stationary, sailing and rolling side, a quay and a pile. The Blender check transforms independent ray hits back into the moving part. All sample columns passed both bounds to 0.02 mm. Between columns there is interpolation. In the 40-station check it missed the instantaneous hit by at most 2.49 mm. At six points in the first picture the top was short by up to 1.17 mm. See the table and tolerance notes in the measurements.
- The contact grid starts at 12.5 cm and gets coarser on very large models. It costs ray casts each frame. It only remembers evaluated pictures. Going backwards clears the history and a jump forward misses intervening crests. The guide explains when to play from the start. The PC check now samples the dip before rendering the lifted crate and checks the film read by the shader.

The first film render exposed another fault. Cycles kept the first wetness image when its scene cache was on, even though the CPU measurements and single pictures were right. A two-picture render test reproduced it. Marking the image as changed after writing it fixed the test. I discarded that render and remade the full right side.

**Integration.** Started at `claude/sharp-shannon-675uvx` and merged main through `8a53c66fa` before the work. Resolved six conflicts, keeping the far shore, saved exposure choice and water-edge switch. Regenerated the affected lists. The merge helper also flagged 11 unrelated animation curves in the crane and workshop crane examples. Left the 0585g baseline as on main. The lead should check those against the full run. No version, queue or merge into main.

**Checks.** All 43 water-edge tests passed on Linux with bpy 5.2.3, including the persistent Cycles render. Another 25 checks of compatibility, spray, shoreline and contact passed, three overlapping. The two test files were timed with `tools/ci_status.py --time` (5 and 185 seconds recorded). The guide built. The local count, group, function, compatibility, tour, task and change-fragment checks passed. No Windows or GPU check here. The final push requests a full run. This session cannot read the GitHub Actions verdict.

**Review.** The 12-second side-by-side comparison has six seconds at the previous camera and six closer, 960 × 310 at 12.5 frames/s. The water is sampled at 25 frames/s. It is at `0864a/clip.mp4` on `task/1037b-wet-hull` in the private clips repository. The owner's branch instruction takes priority over that repository's usual main upload. The lead needs to use that branch for the phone review page and get his OK before queueing.

**Model and effort.** The brief specified GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and does not expose a picker label or effort setting. I cannot verify the exact selection. High fits the geometry and the need to distinguish a plausible picture from a correct measurement.
