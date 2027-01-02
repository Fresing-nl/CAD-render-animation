# 1050 – The week to 9 January (lead, 2 Jan 2027, 16:00)

**Why now:** his limit at the second AI is full again until 9 January. His list of 1 January stands: **map generation · trucks · animation tools · speed · AI and the review mode · his January job.** Every part below belongs to one of them.
**Who:** second AI, one new chat a part, side by side · **Model:** GPT-6.3 Astra · High unless a part says Medium · do not queue, do not merge into `main`: the lead does · end with "READY FOR THE LEAD: <number>"

**Starts from:** `main` when 0.2.759 is on it, else **`origin/lead/join-c`** (1044c, 1041a, b, c, e, 1040d, 1021d in one; its full run goes). **Five parts need the new world: 1050a, 1050b, 1037k, 1046e, 1021f** start from `main` when 1041f is on it, else from **`origin/lead/join-b`**, the same with 1041f; four tests there are red, 1041f's round 3 mends them and nobody else does. Another start is named at the part. `main` once more at the end.

| His point | Part | What | Branch |
| --- | --- | --- | --- |
| Map | **1050a** | The whole world judged and measured: twelve places | `task/1050a-twelve-places` |
| Map | **1050b** | A town of thousands of houses stays quick | `task/1050b-town-stays-quick` |
| Map | **1043a, round 3** | The falling water, the lip, the brown brook | `task/1043a-rivers-and-falls` |
| Map | **1043d, round 2** | Ship lift, swing bridge, the land round a canal | `task/1043d-canals` |
| Map | **1037k** | Seasons for the whole place | `task/1037k-seasons` |
| Map | **1046c** | My own window, door, balcony in a style | `task/1046c-my-own-window` |
| Map | **1046e** | Check this front: a real street, house by house | `task/1046e-check-this-front` |
| Map | **1045** | Metro, trams and railway things by country | `task/1045-rail-by-country` |
| Map | **1047c, d** | Fish · the farm (`tasks/1047-nature-that-moves.md`; 1047b's core stands) | as there |
| Trucks | **1017d** | On and under the frame | `task/1017d-under-the-frame` |
| Trucks | **1017f** | Accessories fixed for real, sets, chance | `task/1017f-accessories` |
| Trucks | **1048a** | The level for far away, for every vehicle of today | `task/1048a-far-level` |
| Trucks | **1048b** | The truck crane's hook by its rope | `task/1048b-hook-by-rope` |
| Boats | **1042c, round 2** | The joined boats' red run | `task/1042c-boats` |
| Animation | **1050c** | People who hold up at two metres | `task/1050c-people` |
| Animation | **1050d** | An animator's day: three films made by hand | `task/1050d-animators-day` |
| Speed | **1050e** | The joined app measured, and what got slower mended | `task/1050e-measured` |
| AI, review | **1040f** | A colleague's notes (RV5) | `task/1040f-colleagues-notes` |
| AI, review | **1040g** | The AI looks at the film and proposes a fix (RV8) | `task/1040g-ai-looks-at-film` |
| AI, map | **1021f** | The tools the AI missed on the map | `task/1021f-tools-it-missed` |
| Care | **1050z** | Two library warnings, and the STEP reader's licence note · Medium | `task/1050z-libraries` |

## Rules for all

1. **Two kinds of end.** *Pictures for his OK* (a part that says so): every push `[skip ci]`, **no `[full run]`** before his answer; page after `tasks/OWNER-PAGES.md`. *All others:* the last code push carries `[full run]` and **no `[skip ci]`**; red because of you: mend all, push once more.
2. Look at the real thing before you draw: photos **and** drawings, named in a `REF.md` (what one sees, sizes, source or "guess"). Judged twice beside them by somebody who did not build it; what gives it away first is mended first.
3. **Small joints that were red tonight, look at them before your run:** a new line in `pccheck/lines/motion.py` or `scene.py` goes **in the middle of the file beside its neighbours, not at the end** (eight tasks met there) · guide search at most one row for two sections · a new window or popup into `tests/test_client_view_frozen.py` · saved fields by `tools/compat_fields.py --record`, none left at "guess".
4. **Undo and a collection:** a collection that is removed and brought back by Ctrl+Z was now and then in the file without its place (2 of 14 tries). Keep the collection, empty it, take its mark off (`blender/place_far.py`, `_drop`).
5. Times and sizes are measured, with the machine named. The app's own public examples only; nothing of a client, nothing private.
6. Report in `tasks/<number>/REPORT.md` (number without the letter / letter), PROGRESS.md with pictures at every step that works.

---

# 1050a – The whole world judged and measured

Findings first, then the mends that fit in a day. Takes the place of 1020f. **Starts from `origin/lead/join-b`** (the world of 1041f is in it).
1. **Twelve places** made by the app as a user does (Real place, his defaults, then with every detail on): a Dutch village, a town centre, a harbour, a river with a big bridge, a mountain road, a rail yard, a beach town, an industrial estate, a polder, a suburb, an airport's edge, a wood. Invented map data, as the tests use; 1, 4 and 25 km². Three pictures each: eye height, drone, far.
2. **Judged** beside photos of such places by somebody who did not build it: what gives it away, first to last, by place. Against 1020p's list (`tasks/1020/REF-judged.md`): gone, better, still there, new.
3. **Seams between the parts** that were joined by 1041f: road and path, path and yard, garden and fence, hedge and drive, wood edge and field, house and slope, rail and road, water and quay. What floats, doubles, sinks or is cut off. Every place also read by a program: things inside one another, things in the air, by kind and count.
4. **Measured:** time to make, memory, size of the project, time of a picture, playing speed; each for 1, 4, 25 km². What costs most, in a table.
5. **Mend** the ten worst that are small. The rest as a list with the part it belongs to.
**End:** full run for the mends. Page with the twelve places.

# 1050b – A town of thousands of houses stays quick

1018d and what 1050a's first numbers say. Does not wait for 1050a. Today each house is drawn when it is made; a town has thousands.
1. **Measure first:** 500, 2,000, 10,000 houses of 1036g with gardens: make, open, save, play, picture, memory. 11,000 parts of a machine beside them.
2. **Levels by distance to the camera's whole path,** worked out at Build; the same style and colours at every level (1018's twins), no house changes its look between two levels. Houses nobody can see in any picture cost nearly nothing.
3. **Fewer different looks and shapes:** share what is the same; a house one changed by hand stays its own.
4. Opening a project is not slower for a town that is not in the picture. A tile opens by itself when one works in it.
5. **Aim:** 10,000 houses: make under 60 s on the test machine, playing at most 1.25 x without them, project under 150 MB, a picture at most 1.3 x. Say honestly what was reached.
**End:** full run.

# 1043a, round 3 – falling water

The lead's own look; his may follow on the Reviews page: what he writes there goes first.
1. **The falling water is white strips.** In photos water leaves the lip as a clear sheet, tears after some metres, turns to strings, arrows and drops, and one sees rock through it. Only the foot and where it hits rock is white. Six falls beside six photos of the same kind and height.
2. **The blue line at the lip** goes: colour of the water by depth, no seam between river and fall.
3. **The brown brook is purple.** Peat water is tea: clear and yellow-brown where thin, dark where deep; foam cream, not white. Measured colours from photos in shade and sun.
4. **River bed 16 m high at a ditch of 1.6 m** (1043e saw it, `place_detail_rivers`): find and mend, a test that failed first.
5. A ten-second clip of two falls and the brook.
**End:** pictures and clip for his OK.

# 1043d, round 2 – lift, swing bridge, land round a canal

1. **Ship lift:** drawn again after two real ones (a counterweight lift and an inclined one), with drawings: what carries the trough, guides, ropes or screws, gates at both ends, machine room, the canal bridge that leads to it.
2. **Swing bridge:** pivot pier, ring and rollers, end wedges, the gap at the ends, fenders, lamps, barriers on the road.
3. **The land round it:** towing path, grass slope, trees in rows, lock keeper's house, lamps, bollards, ladders, signs; from above it must not stand in an empty plain. Use the parts of 1043b, e, h where they are, by their branches' names in the report.
4. Water in the lock and the canal at its true level in each step; the quay close by stays as good as it is.
**End:** pictures for his OK.

# 1037k – Seasons for the whole place

His words, 31 December: seasons for the whole place, the far land with it. Today single plants know the month.
1. **One setting, the month** (the app's own, where weather and sun have their date): spring, summer, autumn, winter and the weeks between, by region: a Norwegian May is not a Dutch one; south of the line it turns round.
2. **Everything follows:** trees bare, in bud, in leaf, coloured, leaves on the ground; fields ploughed, sown, green, ripe, stubble; grass; hedges that stay green; flowers; reed; gardens; water low or high; **snow** lying on roofs, ground, branches, edges, gone first on roads and south sides, dirty beside the road; the far land and its picture with it, no border between.
3. Nothing one painted or placed changes by itself. An older project keeps its look until asked.
4. Changing the month takes under 10 s for 1 km²; the same place twice gives the same picture.
**End:** pictures for his OK: three places, four seasons, near and far; the border near–far in autumn and snow.

# 1046c – My own window, door or balcony in a style

Starts from `origin/task/1046a-block-to-building`.
1. **Pick what you have:** an object in the project, a STEP part, one saved before. Say "this is a window / door / balcony / gate / lamp"; the app reads size, front side, wall depth; one look, yes.
2. **Put it in a style,** or on one side, one storey, one opening. It goes in the wall with its reveal, sill and lintel; a wall too narrow says so. Sizes that may stretch are marked (frame stays, glass grows), else it keeps its size and the wall gives way.
3. At a distance it gets a light twin made by itself.
4. Saved as mine, used in the next project; the style stays as it was for other houses.
5. Works for the houses of a map, a block (1046a) and the Workshop.
**End:** pictures for his OK: five things of one's own (made for it) on four buildings, near and from across the street.

# 1046e – Check this front

1046d's advice, approved by the lead as a trial: **a film maker makes ten houses of a real street right, in ten minutes.** Read `tasks/1046/d/REPORT.md`, METHOD.md and BRIEF-DRAFT.md on `origin/task/1046d-the-real-front`. Starts from `origin/lead/join-b`.
1. **By hand first, without any picture and any network:** "Check this street": the houses come one after the other, large, with what the map knows. He clicks levels, windows on a level, door place, wall, colour, roof, dormers, shop; big buttons, keys, the front changes as he clicks. Under 30 s a house. What the map measured is marked and asks before it is changed.
2. **Changes live in 1021's edit layer** (`core/world_edits`): one undo for the street, kept when the place is made again, listed in Review > Changes.
3. **A picture he has himself** may lie beside the card while he clicks: never on the wall, never saved in the project, never sent anywhere.
4. **With the AI app** he has linked, and only at level "Text and pictures" and after his yes for this run: the same card comes filled in, each answer with sure / unsure. Without it: step 1. No fetching of street pictures by the app in this part.
5. **Proof:** ten invented fronts as "truth"; somebody who did not build it enters them from a drawing: time a house, how many of ten fields right, beside the map's own guess.
**End:** full run, and a page with one street: map's guess · after ten minutes by hand.

# 1045 – Metro, trams and railway things by country

His words of 1 January: types by region and country, one type a city, coloured insides; more bridges, signals and masts by country. Read `tasks/0904*`, `tasks/0905*`, 1041b's report.
1. **Metro and tram:** eight of each, each as one finds them in a region (wide or narrow body, height of floor, one or two cabs, doors, bogies, rail or rubber tyres, third rail or wire). Invented liveries and names; no real line's look. **A city has one or two types, not ten:** the place decides, can be changed.
2. **Insides with colour:** six sets (seat cloth, poles, floor, lamps, walls) that fit together; older and newer.
3. **Railway things by country,** ten countries: masts and arms, signals, signs, buffers, platform edges and lamps, crossings, noise walls, relay houses, and five more bridges. Sizes from guidelines.
4. The map's lines choose them by country; the user changes one or all.
**End:** pictures for his OK: eight and eight from the side, six insides, a stretch of line in ten countries.

# 1017d – On and under the frame

Starts from `origin/task/1041d-one-truck` (one truck, its run goes). Read `tasks/1017/REF-inside.md` point 4 and the rules of `tasks/1017-trucks-in-full-detail.md`. His words: even more detailed, full drivetrain, made so that it fits all sizes, accessories and attachments.
1. **A space map first,** as 1017's cabs have one: what stands on, in and under the frame for every wheelbase, axle set, tank, battery, crane, leg and body. Pipes and cables find their way in it, in clips, round what hangs there, and give way when something is added.
2. **Engine and gearbox whole** at Full: block, head, turbo, manifold, pumps, belts, mounts, clutch housing, shaft with its joints and middle bearing; exhaust with its box. Electric and gas trucks have their own.
3. **Air:** compressor, dryer, tanks, valves, lines to every brake. **Brakes** seen through the rim: disc or drum, caliper, chamber, slack, sensor. **Steering** from box to wheel; the second steered axle too. Cables in looms to lamps, sensors, tail board, coupling.
4. All of it moves with 1019a's springs and steering: no line stretches or is cut, nothing touches the road.
5. **Look with an engineer's eye,** independent: where does this get its power, air, oil, cooling; how is it taken off; what would rub through. List, then mend.
6. Triangles: Full at most 1.5 million for the whole truck; Normal as it is.
**End:** pictures for his OK: six trucks from below, three open frames, one without its body, close-ups, and a clip of the suspension working.

# 1017f – Accessories fixed for real, sets, chance

Starts from `origin/task/1041d-one-truck`. Beside 1017d: this part keeps to what sits **on the cab, the sides and the back of the cab**; the frame is 1017d's.
1. **Every accessory of today** (bars, lamps, horns, visors, mirrors' guards, side pipes, tanks' covers, boxes, steps, beacons, aerials, signs, spoilers, wind deflectors, tool boxes, chains, fenders): how is it held in real life? Bracket, bolts, rubber, cable through the wall. Drawn so.
2. Fits each of the 19 cab sizes; where not, it says why. Two things never claim one place. Tilts with the cab or stays on the frame, as in real life; doors, hatch and steps stay free.
3. **Twelve new ones** from photos. **Eight sets** by use (long distance, building site, heavy haulage, timber, milk, night, classic, plain fleet), put on in one click, then changed piece by piece.
4. **Chance that a driver would choose:** a fleet truck is plain, a show truck is not; never a beacon without a reason.
**End:** a line-up for his OK: eight sets on four cabs, twelve close-ups of fixings.

# 1048a – The level for far away

0885a has his OK with the words: "make sure it works well with the updated vehicles". It was left out of 1041c because the vehicles have changed since. Take it from `claude/determined-turing-n3ysjo`.
1. **Every vehicle on the joined branch** (cars, vans, trucks, trailers, buses, machines, trains, boats if there): a shape for further away, made from the near one by rule, not drawn by hand; kept in the bake like the others.
2. At 25, 50, 100, 200, 400 m beside its near shape: outline within 5 cm, wheels on the road, colours and lamps the same, no flicker while the camera moves. A table of all; those that fail are mended or named.
3. Chosen by itself over the camera's whole path; nothing changes level in view nearer than it may.
4. 2,000 vehicles on a place: playing, memory and a picture, before and after.
**End:** full run. A strip of pictures in the report.

# 1048b – The truck crane's hook by its rope

0897b has his OK with the words: "also use reeling in and out the cable for the hook". Take it from `claude/bold-johnson-5qlsxu`.
1. The hook goes up and down **by its rope**: the drum turns by the true length, layer on layer; the falls stay parallel; no rope through the boom; the block hangs plumb, also while the boom moves.
2. The arm moves only to reach: the order is swing, boom, rope, as a crane driver does it. Loader cranes without a rope keep working by their cylinders.
3. Click the thing, click the place: one film step more, no new window. The rope never runs dry: said before Build.
4. Works with every truck crane on the joined branch and with 1044b's crane inside a model.
**End:** full run, and a clip of 15 s for his look afterwards.

# 1042c, round 2 – the joined boats' red run

Run 53230074714, your own joints; the two boats for his look stay as they are on top.
- `test_ship_mended`: `DECK PIPE`, `PUMP HOSE`, `GIRDER PIPE`, `HOIST ROPE`, `FRAME HOSE`, `FRAME ROPE`, `CRANE WIRE` are parts no list knows.
- `test_ship_moves_joints`: at Light the paddle wheels fore and aft lose their joints.
- `test_ship_levels` [1], [4]: at Light `mob` and `door_stern` get lost.
- `test_ship_whole::test_visible_hull_is_closed`: open hulls: sloop, tour boat, beam trawler, canoe, fire boat, fishing cutter, harbour launch, houseboat, jet craft, kayak, landing craft, motor yacht, open boat, paddle board … : first ask whether the check understands an open boat, then mend shapes.
- `test_ship_frame`, `test_ship_frame_b` ran out of their time: cut them.
**End:** the joined part alone (without the two new boats) on a branch `task/1042c-boats-joined`, full run green; the lead queues that one. The two boats wait for his word.

# 1050c – People who hold up at two metres

His words in the game test: much better people; and the passengers in the new bus "still look like dolls next to all this" (lead). The people of 0157 move well and are plain. Read `tasks/0303*`, `tasks/0599*` (sources and their licences), 0157's notes. **Made by ourselves,** no bought or scanned body whose licence does not allow it; if you take a base body, its licence is checked at the source and named.
1. **Two people first,** a woman and a man, in work clothes: body, hands with fingers, face, hair, clothes with folds, seams, zips, boots, helmet, vest, gloves. Right at 2 m for somebody who does other work; a good side and back view. Not a portrait of anybody.
2. **The same bones as 0157:** every walk, grab, sit and wave of today works on them, without skin through cloth.
3. **Made to vary:** height, build, age, skin, hair, clothes by job (quay, building site, office, driver, passenger, street), so that twenty stand together and no two are alike.
4. Three levels; 500 in a street cost at most what today's cost.
5. Sitting: on bus, truck, metro seats **on** the seat, hands where hands go.
**End:** pictures and two clips for his OK: two people at 2 m and 10 m beside photos, twenty together, one walking, one at a machine, one at the wheel.

# 1050d – An animator's day

His list names the animation tools. **Somebody makes three films with the app as he would, through its buttons, and writes down where it hurts.** Findings first, then mends. Public examples only.
1. **Three films of 20 to 30 s, from an empty project to the MP4:** a) a machine taken apart and together with captions; b) a crane loads a truck that drives off through a place; c) a tool at work on the sea floor or in the ground, five camera scenes. At Draft; the point is the way, not the picture.
2. **Count:** clicks, windows, minutes, waits over 5 s, things looked for in vain, things done twice, things only possible in Blender itself. Each stop: where, what one expected, what happened, how bad (1 to 3).
3. **What an animator expects and did not find,** each beside what is there: moving a key and seeing it at once, speed curves in plain words, arcs, hold, overlap, copy a move to another part, a move mirrored, retiming a whole film, two takes side by side, sound marks. No tool is named by a maker's name.
4. **Mend the small ones** (say: under two hours each) at once. For the larger ones a brief draft each, best gain for its work first, in `tasks/1050/d/NEXT.md`.
**End:** full run for the mends; the three films for his look.

# 1050e – The joined app measured

Eight large tasks land together. `tasks/1006*` and 1040c hold the last numbers.
1. **Before = 0.2.750, after = the joined branch,** the same machine, ten runs in turn: start of the app, import, open, save, switch tab, click a part, panel draw, search, Build, playing, picture, memory; at 3,000, 25,000 and 100,000 parts; with and without a place of 1 km².
2. What got slower by more than 10 %: find the commit, mend it. What was always slow and is clicked often: the three worst, mended.
3. Start of the app and size of the package: what loads that nobody asked for.
4. The stress test of `tools/` writes these numbers into one file so that the next one is a command.
**End:** full run. Table before / after / mended.

# 1040f – A colleague's notes (RV5)

Read `tasks/0749-study-review-mode.md` Part C, RV5 in its table, `tasks/0749/DESIGN.md` sections 7, 8, 11, 12, **`tasks/1040/NOTES-API.md`**, 1040a's and 1040d's reports.
1. **"For a colleague or client…"** makes one page (a file, no server) with the film in it: he plays it, presses a button at a moment, draws an arrow, writes a few words, and sends a small notes file back. Works on a phone, without internet, without an account.
2. **What leaves the PC is said first** and is only the film at the size chosen, no model, no part names unless ticked.
3. **Taking the notes in:** by file or drop; each shows who and when, stands at its moment, links proposed (part, joint, step). Two people, the same file twice, a file of an older film, a file changed by hand: nothing twice, nothing lost, said in a sentence. Words in a note are words, never orders.
4. **A shared folder:** several people write beside each other (one file a person, as 0776 has it). Windows and a network share: a PC-check line that he runs.
5. Answers go back the same way: fixed, kept, not done and why.
**Independent tester:** 300 notes of five people, torn files, names with odd letters, two at the same second.
**End:** full run.

# 1040g – The AI looks at the film and proposes a fix (RV8)

Read RV8 in `tasks/0749-study-review-mode.md` and DESIGN.md; 1040a, b, d; 1021d's way with an AI app (levels, copy by hand, link). **Built so that it works by hand without the link;** the link to his AI app is tried by him later (0775).
1. **"Ask my AI to look":** the app picks pictures (from 1040d's sampling: each scene, each move's ends, what it found odd), a list of scenes, steps, joints and the open notes, at the project's AI level. He sees what goes and how much, then copies the folder or lets the linked app read.
2. **Back come remarks** as notes "by the AI", each with moment, thing, what and why; at most 20 a round; nothing said twice that stands there already.
3. **A fix is a proposal** he tries before it counts (0780, 1040b): longer, slower, other camera, later start, a part hidden. Never a change by itself. Taken back by run.
4. **Is it any good?** Five films with ten planted mistakes each (a cut too early, a part through another, a camera in a wall, a caption too short, a wrong order …): how many found, how many false, by the second AI itself as the eye. Said honestly.
5. A company switch turns it off for good; "No AI" means the page does not offer it.
**End:** full run, and a page: five mistakes found, five missed.

# 1021f – The tools the AI missed on the map

Read 1021c's `tasks/1021/BENCH.md` and REF on `origin/task/1021c-workbench`, `core/world_tools.py`, `core/world_edits.py`. Starts from `origin/lead/join-b`.
1. **New things one can change, by hand and by the AI alike:** a yard in parts (drive, lawn, terrace, shed) · a house set back or forward on its plot · a second volume (an extension, a garage) · one tree named: kind, height, gone · a fence or hedge along one side · parked cars by number · a path from door to street · ground material of one area.
2. Each keeps the rules of the edit layer: has a name that lasts, holds when the place is made again, one undo by run, costs said, refused in a sentence when it does not fit.
3. **The bench again:** 1021c's five places, one round each, before and after: changes right, and two judges who do not know which is which.
4. What it still cannot see or do, as a list.
**End:** full run, and a page with the five places.

# 1050z – Libraries

Medium. 1. GitHub reports one moderate weakness in a package we use (Security > Dependabot, 1): which, does it reach the app or only the tools, newer version, tests. 2. **The STEP reader we ship, `cadquery-ocp` 8.0.1.1.0 and its proxy, were withdrawn by their makers with the words "License fixes in newer release".** Read at the source what was wrong, whether it touches us (what we ship, `THIRD-PARTY-NOTICES.md`, the licences folder), and take the newer one if the reader gives the same result on all test models, the same speed and size. Cache version as the rules say. 3. All other pinned packages: withdrawn, outdated, licence changed? A table.
**End:** full run with the Windows install.
