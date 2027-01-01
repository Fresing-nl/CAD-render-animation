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

### 1037g · Fences, walls and hedges · 1 January 2027

**For the lead** · [Six gardens, July and January](1037/g/README.md) · [progress](1037/g/PROGRESS.md) · [sources, assumptions and local height examples](1037/g/REF.md). Branch `task/1037g-fences` starts at 1031c `4f8d89a8d`. Only the running row went to main. The lead handles the owner's look, queue and merge.

**What changed**

- Privet, hawthorn and flowering hedges shed their leaves. Forked branches stand in two staggered rows. Beech and hornbeam keep different amounts of brown leaves. Mixed hedges include several species and wire. Clipping, last year's growth, long shoots, dead wood and gaps work with the scene month or a fixed season. The normal winter mesh passed the existing triangle limit after thinning the most distant branch tips.
- The Change form offers two board sections, standard heights and free sizes in the selected units. Upright or horizontal planks can overlap or alternate on both faces. Fixed bays and gates share the cut list. Added straps, latch, fixings, post materials, repairs, a stained and damaged foot, round bars, projecting coping and adjustable wall thickness. Reused the other 1015f kinds. The low end of the height range includes the two plain fences.
- The 1015f shares feed the country, neighbourhood, age and side choices. A street draw is shared on roughly two thirds of plots. A separate draw varies each line, with a 17% chance of wear. These are visual estimates. Map tags take priority. Matching mapped lines keep their identity from either end. Repeated local outlines use the house number. A narrow Italian garden test caught identical boundaries crowding out every shed. Including the number restored the variation without loosening clearance checks.
- Added checks across the width of mapped lines, gate movements and excluded ground. Existing fixed-season stamps keep their season. Optional details travel on the existing terrain stamps. No new saved Blender property or format number. Guide, What's new and [module notes](layout/1037g.md) included.

**Pictures and comparison** · Read the photographs and drawings first. The independent `visual_check` agent compared two rounds with the photos and did no drawing. Round one led to clearer gate edges, straps and latch, uneven worn timber, a cap over the brick, low branches and varied grass. Round two led to more crossing stems, rounded hedge ends, shoots down to the grass and space beside the pavement. Six selected numbers show four homes on the 1930s setting and two on the farm setting. The separate broken hedge shows what the wire holds. These are invented examples. The walk uses the same camera positions in both months. A later adjustment seats timber rails inside the posts behind the planks.

**Local checks** · Linux x86-64, AMD EPYC 9V74, four CPU allocation, Python 3.13 and Blender 5.2.3 as bpy. Cycles CPU at 960 × 595 for the street, 820 × 508 for the gap.

- Before the change the bare January hedge test found a solid body. The 28 new tests exercise 12 country codes × 11 neighbourhoods × 4 sides, replay, extremes, clearances and gate dimensions. `tools/ci_status.py --time tests/test_fence_rules.py` recorded 25 s.
- Final combined run of `test_barrier_kinds`, `test_fence_rules`, `test_garden_life`, `test_gardens_fit` and `test_life_break` passed all 180 tests in 146.38 s.
- During the build, 72 placement and garden checks passed. After the changes, 60 selected area, construction, reload and map tests passed, including the lowest heights. Four map and solid geometry checks passed separately. The checks overlap.
- 61 real-sun and selected Blender operator checks passed, including a change from summer to January and back on the same object. Three selected Blender checks also exercised the page buttons. 86 unit-field and tooltip tests passed. The guide built and the new text is present. The tooltip scan found zero missing descriptions. The compatibility scan produced only an unrelated rope source list difference, left out.
- Local precheck passed. It could not list GitHub releases and compared the version with main. The merge train owns the version and tour stamps. The [base run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53012157304) was red. Its failed job, [Linux suite 64](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53012157304/job/164145137380), names `test_place_far_break.py::test_the_edge_follows_undo_and_a_second_scene_has_its_own`. The brief assigns that test to 1038b. [Branch checks](https://github.com/Fresing-nl/CAD-render-animation/actions?query=branch%3Atask%2F1037g-fences) carry the live verdict.

**Full runs** · Two including the correction required by SECOND-AI. The [first run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53138445677) passed the Windows jobs and failed in two Linux suites. Suite 2 showed the 92/108 triangle fog lamp comparison from 1038a point 2. Suite 60 measured the tallest point of garden 4. With the new choices its roof hid the height increase of its hedge. The test now compares a garden with a hedge and no roof, keeps the same 0.3 m requirement and checks every other object. Both Blender edit and isolation tests passed locally after the correction in 171 s. The second `[full run]` contains only this test change and the report. See the latest branch checks above for its result.

**Scope and limits** · November through March is the winter estimate. Grass and the wider landscape belong to 1037k. Local examples guide the drawing and may concern a permit exemption, a sight line or a particular type of wall. They cannot establish planning permission. Countries outside the map reader's own outlines need the country setting or a country tag. Existing surveyed heights can exceed the editable ranges. I exercised the form through bpy. The matching standalone Blender was unavailable for a visual popup and mouse check. Windows and GPU rendering were outside this local check.

**Model and effort** · The brief requested GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and does not expose a picker or effort readout. High was appropriate for the geometry, date changes and placement checks. No code was delegated or merged.
### 1037f – Yards, quays and fields by kind of work

Second AI, 1 Jan 2027 · `task/1037f-yards-by-use` from `task/1036f-workshops-and-yards`. [Pictures and progress](1037/f/PROGRESS.md) · [References and spacing](1037/REF-yards.md).

**What changed** · Outdoor → Generate a yard, quay or field → Hold what matters → Used for now offers 14 yards, 10 quays and 9 fields. Each has a file in `core/area_gen_uses`. Its working areas, access, surface, goods, traffic and room for storage go together. Rules 2 keep the old menu positions. Rules 1 still rebuild a saved place, including when only the traffic level changes. The guide and What's new describe the choices.

- The table came first. It links three views from above and three at ground level per use, plus construction references. Some hosts supplied only captions or descriptions. Spacings and new dimensions are estimates for pictures.
- The allowed uses cover all 155 previous goods and 13 additions. The checks read the finished placements, including the entrance, water's edge and hall walls. They also check forbidden combinations and the vehicle types in use.
- For 1035z, `area_gen_uses.MAP_RULES` contains plain rows of kind, use and terms. `from_map(tags, kind=None)` reads industrial, harbour, landuse, use and name. A supplied kind takes precedence. An unknown or ambiguous match can return None. Connecting Real place belongs to 1035z.

**Picture checks** · The independent visual_check agent compared the tank yard, ferry and solar park with the references twice. First it found isolated tanks, generic traffic, short bays facing inland and sparse solar tables. I grouped tanks on common pipes, added a road tanker, lengthened and numbered the queues, reduced patching and filled out the solar grid. The second look found identical banks, insufficient turning room and a large loop through the panels. The final places vary tank diameters, leave a turning lane behind the quay edge and use one service track to the solar shed. The orange test crane stays in the space reserved for the user's machine. The tower supports follow the taper at each end. I also narrowed the fishing apron, put ranks of tubs by the landing and aligned the growing tunnels. The independent agent only reviewed pictures.

**Local checks** · AMD EPYC 9V45, four cores, Blender 5.2.3 LTS Python module, CPU Cycles, public test_crane_a.step. Six examples at 1000 × 670, Medium, number 5, 55% busy. The six final views took 18–31 seconds each to render here. The desktop click test runs on GitHub.

- Passed 200 numbers per use across S, M and L and three traffic levels (6,600 places), plus 1,000 per kind with the use left open. Rechecked the affected uses after the final picture changes. The 54 generator, layout and goods checks include the 36 original rules 1 hashes and regressions for the ferry lane, tanks and solar access.
- Passed 18 Blender checks including keeping hand changes, Again, Back, saving and the menu. On taking the final 1036f branch at `1b0985c46`, kept both added tests in `test_maker_area_save.py` and reran its five checks together. The fence test now always switches the style. It had been asking for the same palisade the steel yard already had.
- Guide, source and compatibility checks passed. The system browser blocked local file URLs and timed out. Ran the guide's browser assertions on the same generated HTML in memory with Playwright and Chromium at 1920 × 1080. The comparison with MiniSearch needed network access.
- Recorded times with `tools/ci_status.py --time` on all eight new test files (67–158 seconds). Local precheck passed with 178 jobs. The [first full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53138469311) exposed a second assumption that yard 2 started with mesh. Both Linux r3 and Windows p11 hit it in the PC check. The check now switches to the other style, then verifies the style and the record of a hand edit. Regenerated the PC check reference and passed both consistency checks.
- Ran the corrected maker.area PC check directly in Blender's Python module. Yard 16.1 s, quay 10.5 s, field 6.1 s, yard render 2.4 s. The crane stayed in place, the fence changed and the workshop got a road. Also took the published 1038a test changes through `62ca26d08`, the next commit after 1036f's `cd3d935b6`. The inherited suite 17 assertion now checks the planner's current advice and passed locally. Linux r25 passed all 18 lines but flagged heavy.work at 1.0 s against 0.3 s, also flagged on 1036f. No timing limits changed here.
- The [second full run](https://github.com/Fresing-nl/CAD-render-animation/actions?query=branch%3Atask%2F1037f-yards-by-use) goes with the PC check correction, as required for a failure from this work.

**Open** · The owner's picture review and the 1034a/b choice are pending. As point 4 directs, the thirty one-metre upgrades wait for that choice. No queue or merge by the second AI.

**Model and effort** · The brief specified GPT-6.3 Astra · High. The session identifies itself as GPT-6 Codex without a verifiable picker label or effort setting. High fits the geometry, saved layouts and two picture comparisons.

READY FOR THE LEAD: 1037f
