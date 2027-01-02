# 0905 – Trains you put together, and that drive (0905a – g, p)

**Started by:** owner, 25 Dec 2026 (his words and **the rules for every part: `tasks/0904-railway-tracks.md`**) · **Order:** **p** now · a on p's part 1 · b, e on a's note

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **p** | Which real trains there are | Opus · Medium | **now** | – |
| **a** | The frame: a rail vehicle from modules, a train from vehicles, and what fits. No Blender | Opus · High | p's part 1 | – |
| **b** | The look, proven on two: a goods locomotive, a container wagon | Opus · High | a's note | **pictures** |
| **c** | Locomotives and wagons, all kinds | Opus · High | his OK on b | pictures |
| **d** | Passenger trains, metro, trams | Opus · High | his OK on b | pictures |
| **e** | Trains drive on the tracks | Opus · High | a's note, 0904a's note; in the app after 0904c | **clip** |
| **f** | Couple, shunt, load and unload, doors, pantograph | Opus · Medium | b, e | clip |
| **g** | Random by use, on the page, twelve ready trains | Opus · Medium | c or d; 0883m on `main` | line-up |

---

# 0905p – Which real trains there are

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done 25 Dec 2026 · **Area:** `tasks/0905/REF-trains.md` only (findings, `[skip ci]` pushes to `main`)

Per kind two or three real ones of different size and age, each number opened (link) / from a search / estimate. **Push family by family; part 1 = families 1 and 2 with bogies and couplings, a waits for it.**

1. **Locomotives:** diesel shunter small and heavy, diesel main line, electric for goods and for passengers, with two power sources, battery, old ones; one US one.
2. **Goods wagons:** container flat (40, 60, 80, 90 ft, articulated), flat with stakes, coil, sliding wall, box, open, hopper and self-tipping, tank, car carrier in two decks, pocket wagon for trailers, **heavy well wagon with many axles**, ballast wagon.
3. **Passenger trains:** intercity single and double deck, regional units, high speed, metro, light rail and tram low-floor, coach pulled by a locomotive, night train.
4. **What is under it and between:** bogies by kind (wheelbase, wheel, springs, brakes), distance between bogies, overhang, wheel and flange outline, buffers and screw coupling, central couplers, hoses, gangways, pantographs; the space it takes in a bend.
5. **Sizes, windows, doors, lamps:** length over buffers, width, height, floor height, glass, doors and how they move, lights front and rear by the rules (TSI, country), marks and boards in general words; weight empty and loaded, axle load, power, speed, how fast it starts and brakes, how many wagons usually behind it.
6. What one sees most in the Netherlands and in Dutch ports; which wagons carry **offshore, cable and heavy project cargo**; what is missing; what is too rare.

**Not:** designs, code, pictures in the repository. Track machines: 0907p.

### Report 0905p (25 Dec 2026)

**Made:** `tasks/0905/REF-trains.md`, pushed in three parts: locomotives, goods wagons, bogies and couplings · passenger trains, metro, trams, doors, lamps, weight, driving · the Netherlands and its ports, heavy cargo, what is missing. No code, no picture.

- **Where the numbers come from:** locomotives and passenger trains mostly from opened Wikipedia pages; law (wheels, buffers, lamps, doors, brakes) from the opened EU texts; Dutch trains and locomotive counts from two opened government reports. **Nearly all wagon numbers are from search extracts**: the owners' and makers' sheets are closed to web sessions. Glass, door sizes and most looks are estimates, marked so.
- **Found on the way:** 57 % of Dutch rail goods ride in containers; iron ore too, more and more. The average goods train is 496 m. Large land-cable drums, monopiles and offshore blades: no rail transport found, they go by water and road.
- **For 0905a:** coupling height is a range (940–1,065), shared bogies from the start, bogies in a tree only for well wagons. The list stands at the end of the file.
- **Open:** no dimensioned drawing was opened. 0905b needs one of its locomotive and one of its wagon before it starts. Adding 20 makers' hosts to the environment was asked for; the service refused the change, nothing was altered.
- **Checks:** `ci_precheck.py` reads the task tables; no tests run (nothing to test). No second reader checked the numbers.
- **Model · effort:** Opus · Medium: right. No subagents. No GitHub test run.

# 0905a – The frame

**Who:** worker · **Model:** Opus · effort High · **Status:** done (26 Dec) · **Starts from:** `main`, with 0883a's frame merged in when it is not on `main` (`claude/gracious-mccarthy-qlbccp`)
**Area:** new `core/vehicles/trains/`, `train_frame.py`, `train_space.py`; **`tasks/0905/TRAIN-API.md` early on `main`**

The way of 0883a and `TRUCK-API.md`: one short text of choices, modules found by name, levels, facts, refusals in words. **A vehicle** = body + bogies or single axles + couplings + things (pantograph, tanks, lamps, load). **A train** = vehicles in an order, each turned either way; articulated ones share a bogie. What fits: coupling heights, gauge of the track, length of a platform, bend too tight, load over the axle load. Loads: containers, trailers (0884), vehicles (0895's slots), the user's own model on a flat or well wagon. Plain shapes of the right size for all families, so e can start.

## Report 0905a (26 Dec 2026)

**What there is.** Any rail vehicle is one short text of choices, and any train a row of such vehicles. There are 83 real sorts at their real length and weight (locomotives, goods wagons, coaches and trainsets, metro, tram, field railway, some American) and 14 ready rows: intercity, double deck, high speed, regional, metro, tram, container wagons in two halves, a twenty-axle heavy wagon, a steam engine with its tender. Everything has a plain shape of the right size. The note for the other tasks: `TRAIN-API.md` (on `main` since 26 Dec).

- **What fits is said in a sentence:** couplings, heights, track gauge, tightest bend, buffers that can lock, axle load, platform length and step, room beside and above the track, a climb too steep for the pull, no wire.
- **Weights go to every axle**, also through shared bogies, beams and bodies that hang between two others.
- **Loads:** containers, timber, pipes, plates, coils, machines; other vehicles, trailers with their king pin on the stand, and a model of the user's own.
- **Nothing to see in the app yet:** no button offers rail vehicles, and a street or yard never draws one by chance.

**Tested.** 265 tests of its own; the vehicle, truck and trailer tests pass. The lengths and weights of 15 whole trains lie within 1 m and 13 % of the real ones in `REF-trains.md`; room in a bend of 150 m within 9 mm of its table. A train of 50 vehicles is worked out within 0.3 s (the test's limit). A second equal wagon makes no new shape in Blender. Pictures of the plain shapes were looked at, none kept.

**An independent tester** (subagent, had not written the code) found 13 faults, among them an error message in place of a sentence, loads standing in one another, and a trailer beside its stand. All are mended with a test each, except the last point below. It also worked out the weights of 700 random vehicles itself: right but for one case, now refused.

**GitHub.** One `[full run]` (51863565986): every test job green but two, which GitHub stopped at their 15 minutes; one hung while fetching the repository, before any test. Both green when run once more. The first push's lane run was cancelled by the full run.

**Model and effort:** Opus · High, right for it.

**Left open**
- On very low wagons tail boards and lamps stand up to 0.6 m above the wagon and are not counted in its height.
- Two lists of a ready row put together with `+` count as one unit; the note says to use `join` or `add`.
- The American well wagon for two containers high is still a flat one (0905b, c). Doors, couplings that open and the pantograph on its wire: 0905f.
- Shared files touched: one line each in `spec.py`, `assembly.py`, `blender/vehicles.py`, some in `vehicles/__init__.py`. Notes on the modules: `tasks/layout/0905a.md`.

# 0905b – The look, proven on two

**Who:** worker · **Model:** Opus · effort High · **Status:** done 28 Dec 2026 · **Page** `tasks/0905_page/b/`; stops once after the locomotive for his OK

Modern electric or diesel **goods locomotive**, then a **container wagon** with containers. Measured against drawings as 0883b's cabs (outline, windows, steps in depth), bogies with springs, dampers, brakes and pipes; couplings with their chain; roof gear with insulators. `TRAIN-WAY.md` = what c and d work by.

### Report 0905b (26 Dec 2026) – part 1, the locomotive; waits for his OK

**Made:** an electric goods locomotive, four axles, two cabs, on 0905a's frame: cab, machine room with roof, bogies, buffers and screw coupling, pantographs and roof line, boxes and plough. Page: `tasks/0905_page/b/index.html`
(pictures and tables, `tasks/0905/make_page.py`); the real sizes and where they come from: `tasks/0905/REF-looks.md`; new files: `tasks/layout/0905b.md`. Other electric sorts of the frame already use the same pieces.

- **Measured** (`tests/train_measure.py`): all 26 sizes inside their limits, largest difference 16 mm (height) and 12 mm (over the handrails); 15 steps in depth, each at least as deep as asked. **The maker's drawing was not opened:** its sites are closed to
  this session and the request to allow them was refused by the service (nothing changed). So doors, windows and boxes were measured in photographs, good to about 50 mm.
- **Triangles:** 296,800 close by, 56,200 at Normal, 3,200 in traffic. On the 4-core web machine; no graphics card.
- **Three rounds of comparing;** the last by a helper that did not build it. Its ten largest differences and what became of them:
  1. pantograph too short and with a lattice arm → arms 1.90 and 2.20 m, one grey tube, the knee over the cab's roof · 2. cab black behind the glass → light walls, blinds half down · 3. daylight between the wheels → gear cases, deeper middle, sand
  boxes and air duct before the first wheel (some light still shows just over the rail, as on the photo) · 4. two equal dampers like a toy → one thick one against swinging in an arm from the body, one upright on its foot · 5. boxes like kitchen units → four different
  ones at different depths, one an air pump with pipes and cables · 6. thin buffers with a panel on them → thicker heads, a smear without an edge · 7. all hoses alike → two hang free, two hung up; larger taps; the coupling hung up · 8. roof line ending in the air →
  joined to both pantographs, steps in height, horns, an aerial · 9. gutter like a zip → a deep gutter with brackets every 37 cm · 10. spotless → less copper-coloured discs, bare plough, pictures with a little dust. **Not done:** faintly wavy side sheets.
  Its drawing faults (gap at a damper, square corner under the cab, bitten buffer sleeve, cut window corners, number missing at Normal) are mended.
- **Shared with other vehicles:** a pantograph has a size now (`small` keeps within its place as before, `large` for this locomotive); `materials VERSION` 4.
- **Tests:** `test_train_looks.py` (new), `test_train_frame.py`, `test_train_note.py`; the vehicle, cab and sheet tests. No full run on GitHub yet – that is after the wagon.
- **Open:** container wagon with containers, `TRAIN-WAY.md`, full run, queue. 0905b stands on 0883b and 0905a and can only be queued once both are on `main`.
- **Model · effort:** Opus · High: right.

### Report 0905b (28 Dec 2026) – part 2: his remarks, the choices, the container wagon

**His answer** (`tasks/answers/2026-12-28.md`): "Looks good. Could possibly have a little detail on the side wall … a little logo or so, a Fr decal or something else … Also some configurability, like a number change." **Made:**

- **The side:** a large Fr emblem in the middle, or his own logo (brand kit), a word, nothing; joints between the sheets with a slight wave; three ready looks (covers = the standard, air grilles, plain); number, name and small print behind the cab door.
- **To choose on the locomotive:** number (typed; counts up along a train, with the right check digit), name, twelve paint schemes with free colours (new: two halves, works), wear, dirt, round or slim lamps, screw coupling, automatic coupler or both, plough, pantographs up or
  down, boxes on the roof and below. All of them `Field`s: the vehicle window draws them by itself. What does not fit is refused with a sentence.
- **Typed text is new for every vehicle** (`words.py`, `spec.Text`): written by the material, not drawn in the shape, so forty numbers cost one shape.
- **The container wagon** (60 ft; also 40, 80, 90 ft): deep frame, bogie with springs and brakes, brake gear, steps and pole, pins under every foot of every container; containers of 20, 30, 40, 45 ft, two heights, ten colours or the wagon's, each with its own number and owner's name.
- **Measured:** 14 sizes of the wagon, all inside their limits, largest difference 5 mm; the locomotive as in part 1. Triangles close by / Normal / traffic: locomotive 298,600 / 56,300 / 3,200, wagon with two containers 118,000 / 28,000 / 1,200 (4-core web machine, no graphics card).
- **Compared with photographs by a helper that did not build it** (ten differences on the wagon): 1 frame too shallow → 740 deep with a long bend · 2 bogie a clean box → a frame that hangs in one bend, pipe and clips · 3 too clean → a worn look to choose (dents: no) · 4 bogie in the wagon's
  red → dark · 5 springs one looks through → tight · 6 daylight below → the deeper frame hides it · 7 pins at even distances → where containers' feet are · 8 thin door seal, flat hinges → thicker, proud · 9 wire-thin step → grating, pole, bars under the buffers · 10 jagged smear on
  the buffer → an even dark face. Its drawing faults (print behind a rib, black squares at the doors, a handle in the buffer plate) are mended.
- **Faults our own tests found:** the own logo stopped with an error; equal wagons in a train were written out one by one; pins that held nothing; number and mark half behind a bracket (now they look for a free place on every length of wagon; a test holds it).
- **Open:** a train of equal wagons has equal containers (mixed ones: 0905c2). Letters on a container break up when seen along its folds, as on real ones. Trains are not in the vehicle window yet (drafts until 0905c, d): in the app one sees only the two new paint schemes, on trucks too.
- **Runs:** the first full run (52390754225) was red in three tests, all from this task: two lists without the new texts, and a truck's wheel arch 4.5 mm into the turned wheel – a shared search for the front face had been changed for the long train and moved truck parts a little. Mended;
  all 61 road vehicles compared with `main`: the same shapes to a thousandth of a millimetre. The second full run: 52398676474, green (67 min). Sent back once (29 Dec): 0893a's rows for doors and windows and the typed texts met in `ui_vehicles.py`; both stand
  now. Third full run 52414855906, green on its third attempt: three jobs had only passed their time limit, no check failed (`tour.make_3` takes about 460 s, recorded 209.5; 0931 records it).
- **Sent back a second time (29 Dec):** 0883m, 0894b and 0931 had landed in `vehicles.py`, `page.py`, `paint.py`. Settled: a train takes its emblem, word or logo first, every other vehicle the own logo in any paint; the two new
  schemes have their colours' names on the truck page; the patterns' reach on a wide locomotive goes on in the new `colours_at`. Git could not see one thing: both sides had raised the material's version to the same number for different
  nodes; it is 7 now, so a project of either side gets the joined material. Fourth full run 52476851023, green (27 min; one job hung in GitHub's own checkout and was run again).
  **Model · effort:** Opus · High: right; the session became very long.

# 0905c – Locomotives and wagons · 0905d – Passenger trains, metro, trams

**Who:** worker each · **Model:** Opus · effort High · **Status:** wait for his OK on b. Families 1 and 2 (c) and 3 (d) of p, by `TRAIN-WAY.md`; too much for one session: c1 locomotives, c2 wagons, d1 trains, d2 metro and tram. Inside of passenger trains with seats, light and people as far as one sees through the windows (0888e's seats when they are there).

**Lead, 28 Dec – four tasks, c1, c2, d1, d2, all can start:** merge `claude/great-noether-tznltb` first (and its later pushes), queue after 0905b. By `TRAIN-WAY.md`; number, name, paint schemes, own logo and swappable parts on every one (`tasks/answers/2026-12-28.md`, section 0905b: no bare side wall). **c1:** heavy electric with six axles · diesel main line ·
diesel or battery shunter · two-way loco for a yard · an old one. **c2 waits until 0905b's container wagon is built** (same wagon frame). In the order given; when the session grows long, stop after a finished one and name the rest. Page for his OK, then "WAITING FOR YOU:".

### Report 0905c1 (28 Dec 2026) – three locomotives; waits for his OK

**Page:** https://claude.ai/artifact/NCfVSECL7UH7whEgZA2vNE (his, private) = `tasks/0905_page/c1/index.html` (pictures, choices, size tables). **Built, in the brief's order:** the heavy electric one with six axles (`electric_six`), the diesel for the line with six axles (`diesel_six`), the shunter with a hood (`shunter_new`).
**Not built, the rest of c1:** the two-way locomotive for a yard and an old one. The brief says stop after a finished one when the session grows long; a new session takes them from this branch.

- **New shapes** (`trains/`): `cab_seventy`, `body_seventy`, `cab_low`, `body_low`, `body_hood` + `walk` (hood, cab right across, walkway, steps, lamps), `gear_six` (three axles, large and usual; axles in a stiff frame, evenly or not), the `diesel` bogie, `screw_wide` (buffer heads 560 mm), `rail_blades`, `fuel_tank`. Ids of the plain ones are kept.
  The hood parts also dress `diesel_hood`, `diesel_dutch`, `shunter_two / three / four / battery`, `us_six`: they lay out and stay within the limits; only `diesel_hood` and `shunter_three` are looked at in a picture.
- **To choose on each:** number, mark (Fr, own logo, a word), the twelve paint schemes, coupling, length, dirt, and its own: sides (electric), air conditioning, tank depth, a typed name (diesel), where the cab stands, its length, hood height and width, deep or shallow frame, number, size and spacing of the axles (shunter).
- **Sizes:** every one in the tables within its tolerance (`tests/train_measure.py <start>`); published ones to a few millimetres, those from photos ± 50 mm. Sources: `REF-looks.md`. Weakest: the hood's width on the shunter.
- **Triangles** Close / Normal / Traffic: electric 277,980 / 56,035 / 3,284 · diesel 243,718 / 47,914 / 3,154 · shunter 157,836 / 41,178 / 1,324. Limits 300,000 / 60,000 / 6,000.
- **Independent reviewer** (subagent, had not built it, photographs beside our pictures): said none was real at 20 m. Put right: empty light bogies (now dark, with sand boxes, second springs, cylinders), dampers that ended in the air, the shunter's roof (a tall lid, now thin and low), its evenly spaced axles, the pole lamp, rails that ended in the air,
  the empty data table, the row of black holes, the electric one's bare roof and its flat plough. **Not followed:** the diesel's brow and grille (the photo shows the same shape). **Left as it is:** the pantograph and the lamps' glass are 0905b's, the brown wheel face too; the electric one's dark band is still broken up more than the real one's.
  Not looked at again by the reviewer after the changes.
- **Two faults found on the way.** (1) 0905b's last change to where the search for a cab's front face starts broke things on a long cab: on **0905b's own electric locomotive the radiator's frame ran 3 m back into the cab**, on the diesel here lamps and window frames fell inside. Now a number on the cab's shell (`Shell.ahead`), 9 m for trains, 3 m for trucks as before; a test holds it. **If 0905b lands first, its locomotive has that fault until this lands.**
  (2) The weight of uneven axles in one frame did not add up; `forces` counts it, and the builder's ballast stands over their middle.
- **Tests:** new `tests/test_train_locos.py`; run here: it, `test_train_looks`, `test_train_frame`, `test_train_note`, `test_train_texts`, the truck cab tests. The first push ran in full by itself (52407024176; no failure among the jobs that had finished) and was replaced by the `[full run]` of `fbbff8869`: **read its result before queueing.** After his OK: 0905b on `main`, merge `main` (a catch-up run if nothing else changed), queue.
- Model Opus · High: right for the cabs and hoods. One subagent (the reviewer).

### Report 0905c2 (28 Dec 2026) – goods wagons; waits for his OK

**Page: `tasks/0905_page/c2/index.html`.**

- **Built, in the look of 0905b's container wagon, 17 wagons in six families:** open (two sizes) · hopper (coal, ballast, grain) · tank (oil, gas with sun shield, cement silo) · coil wagon with hoods that slide · flat (stakes up, down or none; timber wagon; six axles) · closed (sliding walls on two and
  four axles, box wagons). Every one has number, name, mark, paint schemes, wear and swappable ends; doors, hoods, stakes, ladder, roof and goods can be chosen where the real one has them. Loads: coal, sand, scrap and more loose goods, logs, pipes, plates, coils, a machine.
- **His remark (the mark on the hopper stood off the leaning flap):** mended. A check now measures every mark, number and text on all wagons against the metal; it found nine more on eight wagons, all mended, and stays as a test. Marks on tanks are no longer cut where the barrel's
  shape is coarse (`blender/vehicles.py`; road vehicles use the same code).
- **A train of equal wagons can carry different containers** (left over from 0905b): `consist.mixed(train, seed)`. No button yet, like the rest of the trains.
- **Writing on medium light paint** (a yellow wagon) was white and hard to read: now dark, like the mark. Only trains use it.
- **Measured beside the real ones:** the table on the page. Largest differences: box wagon's door 120 mm wider, six-axle wagon's floor 92 mm longer.
- **Independent review** (an agent that did not build it, with photos beside our pictures): 10 larger faults, among them coal through the walls, coil holders in the air, beams that stopped short, pleated silo cones, a missing Z in the class letters. All mended except the American wagons (below). Not mended
  from its small ones: dents in the hopper are soft, the ballast hopper's upper part is a little low, steel coils' faces are blotchy.
- **Open:** pocket wagon, car carrier, low bed wagons, self-tipping, the halves for heavy loads, tender, field railway tub: plain shape as before. **American hopper and tank wagon** have a new body, but European couplers, bogies and handles: not on the page, they need their own coupler and bogie first.
  Class letters are written in capitals only.
- **Tests:** `tests/test_wagon_looks.py` (69), one new in `test_train_texts.py`; the train files all green on the 4-core web machine. **Runs:** no full run yet; it comes after his OK, together with his remarks. Lane runs on GitHub wait for a free machine (28 Dec, 23:30 UTC): see the branch.
- **Model · effort:** Opus · High: right for the shapes; the session became very long (a split in two halves would have been cheaper).

# 0905e – Trains drive on the tracks

**Who:** worker · **Model:** Opus · effort High · **Status:** the core is built, full run green (26 Dec; report below) · the part in the app = **0905e2**: 0904c and this core on `main`
**Area:** new `core/rail_drive.py`, `blender/rail_drive.py`, a step kind in `steps/`, rows in 4 Motion > Drive along a path. By `tasks/0846/CORE-API.md` and `APP-API.md`; the drive's own code changes only by additions

1. **Every bogie stands on the rails by itself:** place, direction, slope and lean from the track at that metre; the body lies on its bogies, wheels turn by their way, the train bends in a curve and over a turnout as the real one does. Forward, backward, through turnouts.
2. **In three clicks:** pick the train, click where it goes; the way through the net and the turnouts' positions come by themselves, changeable. Stops, speeds; it starts and brakes as heavy as it is; with a slight sway and a nod at joints and turnouts.
3. **By hand:** keys and controller of the drive tool, turnouts ahead set with left and right.
4. **The user's own model on rails:** its wheel sets are found (0847a's finder), or a crane or machine runs on rails of its own.
5. Couplings, hoses and gangways follow; the pantograph follows the wire (0904f). Level crossings close (0904e).
6. 60 wagons over 5 km: nothing in Python while playing, Build's time measured; wheels at most 3 mm beside the rail.

**Independent tester (yes, a solver). Clip for his OK:** a goods train through a yard's turnouts, close at a bogie, then from above.

### Design 0905e2 (30 Dec 2026) – points 2 to 4 in the app

New files only; the drive tool gets a line where the fold is drawn. Step kind `TRAIN`, number 23. Shared with 0905g: the mark `fr_train` on a vehicle.

| File | What |
| --- | --- |
| `core/rail_keys.py` | poses → few keys: all curves of an object thinned at once in blocks; a wheelset's angles with its roll as one number |
| `blender/rail_drive.py` | the list `scene.fresing.trains` (name, `trip` = `rail_drive.to_text`, `hand` = `rail_hand.take`, which of both plays, its vehicles); put a train down, take one that stands there, the user's own model; the ride kept; Build (`prepare`, `bake`, `cleared`) |
| `blender/rail_drive_view.py` | its way in the view, the `Source` of `drive_view`: stops, turnouts, drag, wheel, right click |
| `blender/rail_live.py` | by hand: what `ops_drive_live` drives, on `rail_hand.Driver` |
| `blender/ops_rail_drive.py`, `ui_rail_drive.py`, `steps/rail_drive.py` | tools and buttons, the fold "Trains on tracks" in 4 Motion > Drive along a path, the step |

- **Three clicks:** Send a train… → click the train (left out when it is selected) → click where it goes. More clicks = more stops; a click on a turnout on its way = the other way; Enter ends. The step is in the animation by itself.
- **Keys:** each vehicle's place, its bogies and wheelsets as they hang on it (they are its children), all thinned to about 1 mm. Nothing runs while it plays. Stop puts the train at the start of its way: that needs nothing stored.
- **The user's own model:** its wheels from its set-up in 4 Motion (0847a), else the finder; without wheels it stands on its length. Its wheels turn when they have joints.
- Not here: turnouts drawn moving (0904d), two trains that see each other, "Get on the rails" for road-rail machines (0907a's note).

### Report 0905e2 (30 Dec 2026) – trains drive in the app; waits for his OK on the clip

**What there is.** 4 Motion > Drive along a path > **Trains on tracks**. A ready-made train is put on a track with a click. **Send it along the track…**: click the
train, click where it goes, Enter – the way through the turnouts, its length and time show before the click, and the train is in the animation. Its way has dots
in the view (drag a stop to another track, click a turnout for the other way, the wheel for how long it stands). **Drive it yourself…** with keys or a controller,
left and right set the turnout ahead. The user's own crane or machine on rails goes the same way. A **Train** step; nothing in Python while it plays.

**Changed beside the plan:** tracks (or a train) open 4 Motion and 6 Animation also when no machine is in the project: both stayed shut and the panel could not be
reached. Found in the first picture of the real app.

**Measured** (on the 4-core cloud machine, on the objects Blender moves, against the rails):

| What | Result |
| --- | --- |
| 60 wagons over 5 km (12,926 frames at 25 a second) | Build 14 s, 2.0 million keys (first 7.9 million, 24 s), project file 39 MB; put down in 5 s |
| … wheels beside / over the rail | at most 0.8 / 1.0 mm (asked: 3 mm) |
| Goods train through a yard's turnouts and back | at most 0.9 / 0.9 mm; Build 0.3 s |
| Rolling against the way it went | within 0.006 rad |

**Independent tester** (an agent that did not write it, 24 scripts, its own sums): the driving held – all 7 ready trains, hills, bends with cant, reversals,
24 to 60 fps, at most 0.96 mm beside and 1.15 mm over the rail; undo in the real Blender, save and reload, deleted parts, wrong numbers. Thirteen points around it:
eleven mended, the crane rail (below) only said in the guide, of the last, a handful of small ones, two stay. A test for each where a script can see it (`tests/test_rail_drive_faults.py`): a copied wagon took the other train's vehicles; an own model slid
back between two steps, its wheels did not turn without a set-up (they are set up by themselves now), it stood at its old start after a change while built; two
trains with one name; trains that touch at a turnout or on a crossing were not said; changed tracks left their trains where they were; one warning per wagon;
Send and then Esc changed what a train plays; a step's length after another train was picked; words in the guide; yellow dots without a choice. Two trifles stay:
an own model's wheel joints begin at 0 when it is taken; an old path drive and a train on one model are said only by Build when both were there before.

**Open for the lead:** the kind **Crane rail** is as wide as a train's track (1,435 mm): a portal crane's own wide rails cannot be drawn. The guide says so; wider
rails would be a setting in `rail_net` (0904's lane). A turntable or traverser the train rides on is probably not drawn turning either (0904d; not tried).

**Runs:** one lane push, which ran everything (`rails.py`, `drive.py` are shared): 169 jobs, 33 min, all green but two lists that did not know the new tour set
(mended). The real app: 28 of 28 checks. PC check: `motion.train` and `heavy.train` (scaled down) pass here. **Opus · High** was right: a solver's keys and thirteen
faults found from outside.

**Clip:** `0905e2/clip.mp4` in the private clips repository, made by `tasks/0905/clip_e2.py` (24 s: over the turnout, close at a bogie, from above).

**Seen in the clip, for 0904g (tracks, not this task's files):** inside a yard's turnout, between the two inner rails, the gravel between the sleepers is pitch black
while it is fine outside them (clip second 8.5 to 9.5, camera 1 m over the rail): it looks as if the ballast has a hole there. Not looked into here. A plain wheel shows no turning, so
the clip's maker paints a stripe on the locomotive's wheels (the clip only; measured 21.5 degrees in 3 frames on all four wheelsets).

**Not in it, said to the owner with the clip:** the blades of a turnout do not move with the train (0904d). **0907a's "Get on the rails"** button for road-rail
machines is not built; it needs `rail_drive.take` for the machine once its rail wheels are down.

### Report 0905d1 (29 Dec 2026) – passenger trains; his OK 29 Dec

- **Built:** regional, intercity, double deck, high speed (motors under every car, or a power car), coaches behind a locomotive with a cab car, sleeping cars; also a diesel railcar and the light train. Two bodies, five
  noses, four bogies, bellows, roof unit, seats, people, light inside, a lit sign over the screen. What can be chosen: 19 rows on the page. [Page](https://claude.ai/artifact/E5YoxkLSBo9mxRH811o9Fk), its source in `tasks/0905_page/d1/`.
- **Changed outside the train folder:** `core/vehicles/train_space.py` (four bogies at one end carry what stands on that end; 44.4 of 50.2 t before), lamp kinds `inside` and `sign`.
- **Measured** (against published sizes, standards and photos, table on the page): the largest difference is 18 mm, in the width. Triangles of one car: close-up 163,000–224,000, Normal 35,000–43,000, Traffic 1,800–2,600; all inside the limits.
- **Tested on the 4-core web machine:** 483 vehicle, lamp and list tests green in one go, the 21 of `test_lamps.py` green on their own. In one process with them they stop with "already registered": `test_train_texts.py` (0905b) switches
  the extension on and leaves it on.
- **After his OK, the two points of `tasks/0976/e`, each with a test:** (1) `consist.fits` counts how far a car swings out in a bend: the coach of 2.83 m in a bend of 150 m needs 3.44 m, a track with 2.88 m now says so.
  Real tracks have a little more room in tight bends; no source that opens gave the rule, so `Track(wider=…)` is there for who knows it and is 0 otherwise. A track window (0905e2) that fills in a real outline should know this:
  with 0 it is stricter than a real railway. (2) A vehicle whose pieces together are over 300,000 / 60,000 / 6,000 triangles gives a few hundredths of every piece (`modular.fair`). Normal, before → after: coach 61,278 → 54,317, double deck end car 60,072 → 54,914, high speed middle car 62,474 → 55,951; double deck at Close-up 305,656 → 283,648. What is inside
  the limit keeps its shape. `rail_diesel_six` 4 (61,718) does not come over it on this branch: 17 seeds, 51,820 at most. The heavy one belongs to another branch (most likely 0905c1) and gets the same rule once this is on `main`.
- **Found on the way:** at Normal the driver's door lay across part of its own window on all five noses. Mended, with a test. So the page's picture at Normal shows the older door; no new pictures were made.
- **Random:** the new parts are drawn already; the ready cars stay out of the vehicle window until 0905g.
- **Independent look:** one helper that did not build it compared an earlier set of pictures with photos. It found the coupler standing out of the closed high speed nose, half an emblem, a broken seam, an empty space beside the
  bogies and more; put right, the cover with a test for all five noses. The pictures were made again after that; nobody independent has looked at the new ones.
- **Open:** roof nearly empty (no cable from the pantograph), sides cleaner than real ones, simple people, the plain automatic coupler (0905b's), wide buffers (0905c1). Metro and tram: 0905d2.
- **Runs:** one `[full run]`, 52604612232, started 29 Dec 20:14 UTC, done 21:41 UTC: **green at the first try**, 178 jobs passed, 8 skipped, no job run again. **Model · effort:** as in the row; right for the noses and sides, more than the lists and pictures needed.

### Report 0905g (30 Dec 2026) – trains on the vehicle page; his OK on the line-up 30 Dec

- **Built:** the vehicle window has the type **Trains**. A line for each kind of vehicle, front first; how many of it; "Add behind it…" with what does not couple in grey and why; turn round, take out; "Change all alike" or "Only this
  one"; length, weight, power, speed and tightest bend in words, and a warning when the locomotive cannot pull it. Random by use, twelve ready trains, Save as mine for a whole train. One click puts it down, near a track on its rails,
  also in a bend; white lamps in front, red at the rear; Change… opens the whole train again. Many at once…: "Wagons in rows" and "Wagons on the tracks".
- **Line-up of the twelve:** `tasks/0905_page/g/lineup.jpg` (made with `lineup.py` and `sheet.py` beside it).
- **What `main` shows today:** 6 of the 12 ready trains (container 90/60 ft, regional, double deck, intercity, night, high speed) and 5 of the 10 uses. The other six trains need the vehicles of 0905c1, 0905c2 and 0905d2, which wait for his
  OK. They come on the page by themselves when those land (tried in a throw-away copy with all three branches: 12 trains, all 10 uses). A use that has no vehicles yet is grey and says so.
- **Tested on the 4-core web machine:** 60 random trains for each use, no fault, none too heavy, 15 to 551 m long, 4 to 15 ms each. Two new test files (29 + 15 tests); the vehicle, train, list and guide tests green; the new real-app test (`ui_test_train_page.py`) 13 of 13.
- **Measured in the real app there (no graphics card):** a train of 4 put down in 5.3 s, 23 wagons on three yard tracks in 23.8 s, both with shapes made for the first time.
- **For others:** `tasks/layout/0905g.md` (what 0905e2 and 0905f call). The lists of functions, check lines and stops were written again (`--write`).
- **Found on the way:** `test_bus_open.py` and `test_train_texts.py` left the app switched on for the next test file in the same process (red in the lane run); both switch it off again now.
- **Runs:** first `[full run]` 52679151741 red in one job of 159, twice: real-app `loops` after `panel`. Not the trains: `panel` leaves the Ctrl+click hint learned away, so the side panel is 47 px shorter and `loops` clicked beside the lever; the new real-app test only changed which tests share a job. Both tests now set the hint themselves (seen red, then green, in that order on the web machine). So a second `[full run]`, 52684193901: **green**, 17.7 min. **Model · effort:** as in the row; right.
- **After his OK, `main` taken in (0.2.738):** the three test repairs of this branch were on `main` already from other tasks (`test_bus_open.py`, `ui_test_loops.py`, `ui_test_panel.py`): `main`'s are kept. Wagons are left on yard, port and factory tracks only: "Side line" is a branch line with trains at 80 km/h, no siding (test added). The third `[full run]` 52817483643 on 8c8b6c6 is green; its piece 45 was started a second time: all 814 tests and the self-test had passed, but the slow machine went over the 19 minutes (task 1022).
- **Open:** trains do not drive in the app yet (0905e2). Nobody independent has tried it.

### Report 0905d2 (29 Dec 2026) – metro and trams, round 1

- **Built:** metro (end and middle car), metro for a round tunnel, low-floor tram (end, hanging and short body), old tram. Two bodies, four fronts, four bogies, a coupling with its contacts beside it, tram bellows, seats, people, light
  inside, a lit sign, indicators, mirrors or cameras. What can be chosen: 20 rows on the page. [Page](https://claude.ai/artifact/WfRBpxVHd5MVsHW69MuNP5), its source in `tasks/0905_page/d2/`.
- **By eye:** no photo could be opened (the photo site limits automatic downloads). Lengths, widths, heights, floors and wheels are published numbers; fronts, inside and small parts are drawn from knowledge. Links in `REF-looks.md`.
- **Changed in 0905d1's files:** `cab_rail.py` (sheets may bring their own section and extras; the cab's back wall as wide as the car is there), `body_car.py` (hooks; what hangs under a low car fits its room), `_side.py` (a car is as wide
  as asked: 10 to 24 mm more), `end_gangway.py`, `end_auto.py`, `gear_coach.py`; the tools `coach_sheet.py`, `train_sheet.py` (it showed old shapes after a change in another file).
- **Measured** (table on the page): every size inside its published range or at most 5 mm from its number. Triangles of one car: close-up 65,000–207,000, Normal 15,000–43,000, Traffic 800–2,800; all inside the limits.
- **Found by the tests and by looking, put right:** wires and boxes that hung below the rail, a cover that hid the open wheels, tips of the cab standing out of the car, a seam at the tram's roof.
- **Tested:** after the last change on the test machine: `test_city_looks.py` 33, `test_coach_looks.py` 17, `test_coach_noses.py` 22, and the size check of the seven metro and tram cars in `test_train_frame.py`, all passed. The other cars of that file passed before the last shared changes, not run again here. GitHub's run of 18610786a (all tests, 52484020734) had not finished when this was written. GitHub's `[full run]` comes after his OK.
- **Independent look:** none yet; the page says so.
- **Open:** roof cable from the pantograph, few small labels, simple people, the tram's coupling behind its flap is not drawn, doors open with 0905f.
- **Runs:** lane runs only so far. **Model · effort:** as in the row; right for this.

### Report 0905d2, round 2 (29 – 30 Dec 2026) – more details, after photos; goes in

His words: "More details, and look at photos" (`tasks/answers/2026-12-29.md`, second rounds); on the result, 30 Dec: "Looks ok, but want more realistic interior … and more detailed / realistic drivetrain." It goes in, the wish is **0905h**. Same [page](https://claude.ai/artifact/WfRBpxVHd5MVsHW69MuNP5).

- **Photos:** metro 13, round tunnel 10, tram 19, old tram 15; links only, in `REF-looks.md`, no picture in the repository. A camera fitted to two photos of each kind, ours rendered under it.
- **Three rounds beside them**, the third by a helper that did not build them: `DIFF-0905d2.md` (fifteen differences a kind from the first two rounds, then the helper's plain mistakes, all mended, and its largest differences, mended or left open).
- **Redrawn:** all four fronts (`front_city.py`), sides with sills, hatches, hinges, vents and labels (`side_city.py`), what stands on the roof (`roof_city.py`: cabinet, resistor, flat cooler, cable from the pantograph, one with four
  arms), inside (`inside_city.py`), the driver's desk (`desk_city.py`), bogies (dampers, sand pipes, hoses, stops), the old tram's rod (`tram_rod`). New choices: roof things, the rod, the old tram's face.
- **Changed in shared files:** `cab_rail.py`, `body_car.py`, `_side.py`, `end_gangway.py`, `end_auto.py`, `roof_loco.py`, and `gear_loco.py` (wheels of .28 to .32 m have no axle between them). The coach and locomotive tests are green; the coaches keep their shape.
- **Measured:** table on the page; the largest difference is 5 mm, the metro's width. Triangles of one car: close-up 84,000–251,000, Normal 19,000–45,000, Traffic 800–3,100; all inside the limits.
- **For the lead:** since 0.2.729 a bus's destination sign on `main` takes the train's look (no glow, other lens), because 0905d1's lamp has the same name; this task puts it right.
- **With 1006b on `main`** (30 Dec, a car's height agrees at all four distances): the metro's flat cooler (its simple shape was 16 mm too low, its eyes 27 mm too high) and the foot of a tram's hanging part (25 mm) are put right; main's low cable between trams is not drawn, because a tram's wires run from roof to roof.
- **Open:** the end of the page and the last table of `DIFF-0905d2.md`.
- **Found by the last look at the pictures:** a train's sign and its light inside were off by day, and the trains' lamp "sign" (0905d1) replaced the buses' lamp of the same name (0888b): now `train_sign`, both burn by day (`lamps.ALL_DAY`). The passage between two tram bodies was closed by its own frame; posts ended in the air. All with a test.
- **Tests on the 4-core web machine**, with `main` merged: the metro and tram files 52, `test_train_frame.py` 257, coaches, locomotives, notes, lamps, 1006b's, texts, places of trains on the rails: all passed.
- **Tests' time on GitHub:** `test_city_looks.py` took 10 minutes there; now three files (`test_city_sizes.py`, `test_city_fit.py`, shared `city_pieces.py`), each about 2 – 3 minutes on the 4-core web machine. `test_train_frame.py` takes 13 minutes and was recorded as 2: its real time is in `ci_times.json` now. It should be cut too, by whoever is alone in that file.
- **Making a car the first time** (4-core web machine, one core, close-up; kept on disk afterwards): metro end car 30 s, tram end 8 s; for comparison a coach 22 s, a double-deck car 26 s. Worth a look in 0905h.
- **Runs:** two lane runs, then the `[full run]` with `main` merged (a first one was stopped in its first minutes, to cut the slow test file). **Model · effort:** as in the row; one helper for the photos, one for the independent look. Right for this: the helper's look was worth it.

## Report 0905e, the core (26 Dec 2026) – the part in the app is still open, it waits for 0904c on `main`

**Made** (no Blender, nothing to see in the app yet): `core/rail_pose.py` (a train's place on the rails), `core/rail_drive.py` (a trip: way,
turnouts, speeds, sway), `core/rail_hand.py` (by hand). How the part in the app uses them: `tasks/0905/DRIVE-API.md`.
- Every bogie and wheelset stands on the rails at its own metre; the body lies on its bogies; wheels turn by their way; couplings bend.
- A trip = train, start, goals. The way, the turnouts' positions and the reversals come by themselves; "another way" at any turnout, both ways of a
  three-way too. Speeds by track, branch, train and goal; it starts and brakes by its weight and climb; turntables and traversers move by themselves.
- By hand with the drive tool's keys; left and right set the next turnout ahead. What was driven is kept as a take and played again the same.
- The user's own model: `rail_drive.own` makes it from the wheels 0847a's finder found.

**Changed in others' files:** `rail_net.py` (0904a), two faults in the way-finder: it could take a longer way than needed, and a train that turned back
could turn off at a turnout it still stood on. `drive.py`: one property added (`Recorder.states`).

**Measured** (4-core web machine, without Blender): 1 locomotive + 60 wagons over 5 km (a film of 573 s, 14,328 pictures, 61 bodies, 366 bogies and
wheelsets): the plan 0.09 s, all places 8.6 s. Build's time in Blender is **not measured**, that belongs to the part in the app. Wheels beside the rail
(limit 3 mm): goods and passenger trains in bends of 150 m and more at most 0.2 mm, a twenty-axle heavy wagon in 80 m 0.4 mm, a tram in 20 m 0.9 mm,
trams in 18 – 25 m up to 1.5 mm in the tester's runs. In bends the net itself calls too tight (a locomotive in 7 – 19 m) it is 5 – 16 mm.

**Independent tester** (one subagent, did not write the code): 13 faults, all mended, its 85 tests stay (`tests/test_rail_drive_breakers.py`). The worst:
a hand-driven take jerked with a real, uneven timer; a three-way turnout never offered its right way. After mending: 202 random trips and 66 km by
hand with an uneven timer, no jump, no turnout moving under a wheel.

**Open:** the whole part in the app (three clicks, the step, Build, the clip for his OK), hoses and gangways, pantograph (0904f), level crossings (0904e).
Two trains do not see each other. By hand not onto a turntable; a trip cannot begin on one. The sway's strength is a guess until he sees it.

**Runs:** two full runs. The first stopped for a reason outside this task: `tests/test_parts_kinds.py` takes 356 s and was recorded as 44.5 s, so its job ran
into the 15 minutes (as 0903a found); the real time is recorded here too. The second is green (51877321950, 184 jobs).

**Lands after 0883a, 0905a and 0904a:** this branch stands on theirs, and the train refuses a branch without a version while 0883a's text in `changes/` is
still there. Then: merge `main`, wait for green, `merge_train.py --queue --task 0905e --no-version`.

**Model · effort:** Opus · High, right for this.

# 0905f – Couple, shunt, load · 0905g – Random and the page

**f** (Opus · Medium, after b, e): ready moves as 0884j: couple and uncouple, shunt a wagon to a siding, doors, pantograph up and down, tipping and hopper wagons with 0898's material, containers by crane or reach stacker, lamps that change with the direction. Clip.
**g** (Opus · Medium, after c or d; 0883m on `main`): put together on the vehicle page, Random by use (container, bulk, mixed, regional, intercity, work train), save as mine, twelve ready ones, standing wagons in a yard.

# 0905h – Metro and trams: an inside to render in, and what drives them

**Started by:** owner, 30 Dec 2026, on 0905d2: "Looks ok, but want more realistic interior to be able to use for realistic renders, and want more detailed/realistic drivetrain."
**Who:** worker · **Model:** Opus · effort High · **Status:** built, waits for his OK on the pictures (31 Dec 2026) · **Area:** `core/vehicles/trains/inside_city.py`, `desk_city.py`, new `core/vehicles/trains/saloon/`, the bogies of metro and tram, looks for them, tests, page `tasks/0905_page/h/`

1. **A camera stands inside.** A fourth level, "Inside", loaded only when a camera is in the car or the user asks: the saloon and the cab from the reading, piece by piece, with gaps, edges, thickness and fixings; floor, seats, poles, doors, lamps, screens, signs, bellows. From the seat, from the door, from the end, day and night, with the tunnel or street outside.
2. **Materials that hold at 0.5 m:** cloth with its weave and wear, rubber, laminate, brushed steel with hand marks, scratched windows, dirt in corners. New to worn by the known sliders.
3. **People** as the app has them, sitting and standing where people do, or none.
4. **What drives them:** bogies as the reading says, motor to gearbox to wheel with their mounts, both spring stages, brakes, cables and hoses to the body with both ends in a real place; low-floor bogies without an axle. Wheels, motors' couplings and springs move with 0905e's drive. The third rail shoe and the pantograph with their cables.
5. **It also serves the other trains:** the pieces lie in files that 0905d1's cars can use; which of them would gain is a list, not done here.
6. The other levels keep their limits; "Inside" has one of its own in the report, with memory and a picture's time.
**Page for his OK** (`tasks/OWNER-PAGES.md`): eight pictures inside, four of the bogies from the pit, a grey one of each, photos as links. Then "WAITING FOR YOU:"; one `[full run]`, report, queue.

### Report 0905h (31 Dec 2026) – built; waits for his OK on the pictures; no full run yet

[The page](https://claude.ai/artifact/PAvwGKygF93rPvg7unXZ7h), its source `tasks/0905_page/h/`.

**There now.** Full detail for metro cars and trams: the saloon drawn whole (`core/vehicles/trains/saloon/`, note `tasks/layout/0905h.md`), four cabs, the bogies built up from motor to wheel, the passage and
the bearing between two tram bodies, roofs. **Camera inside** on the vehicle's panel puts a camera on a seat, at a door, at the end or behind the driver; it rides with the car, and the car gets Full detail in the
same step. Materials for half a metre, new to worn by the known slider. People sit, stand at the post or hold a strap; nobody where a camera may stand. Function, tour stop, PC check line, guide section and question are in.

**The brief, point by point.** 1 in part: the inside is loaded by the button or by choosing Full detail; a camera placed by hand does not load it. 2, 3 yes. 4 yes, but for the hydraulic unit and small valves; the parts
stand where 0905e's drive turns them, the drive in the app is 0905e2. 5 the list below. 6 the other levels keep their limits.

**The reading (1024f).** Its 15 faults are mended at Full, measured on the drawn shapes. Of its 82 rows 50 are drawn, 28 in part, 4 not: door motor and belt, the folding doors' pins and rollers, the hydraulic unit, the
roof's cable pipes. In part, among others: no folding seats in the wheelchair place, no latch and edge switches at the doors, no levelling valve, no lifting eyes.

**Also changed at the plainer levels** (faults the work turned up): groups of four in the short trams have room for knees (they stood 0.12 m apart) and a lone row fills what is left over; a row no longer sticks out of a
short car's end; the round-tunnel metro's underside is open over its wheels and springs (it ran through both); the springs of the low bogies carry the car; the metro's passage is no longer closed by a wall; the bodies' roof
hoses and damper meet; posts reach the floor; straps end where their rail ends.

**Measured** on the 4-core web machine, partly under load, before the last small fixes. Limit of Full: body 1,500,000 triangles, head 420,000, bogie 200,000.

| Whole car at Full | Triangles | More in the project | Made once | More memory while making |
| --- | --- | --- | --- | --- |
| Metro, middle car, few people | 1,557,375 | 34.9 MB | 56 s | 645 MB |
| Metro, middle car, nobody | 1,315,498 | 25.9 MB | 13 s | 471 MB |
| Metro, end car | 1,742,712 | 41.2 MB | 74 s | 611 MB |
| Round tunnel, few / many people | 1,324,761 / 1,492,993 | 31.2 / 41.4 MB | 61 / 153 s | 441 / 684 MB |
| Tram, middle body | 437,908 | 11.4 MB | 18 s | 188 MB |
| Old tram | 1,307,086 | 30.1 MB | 36 s | 356 MB |

A picture of 560 pixels with 10 samples took 12–40 s on the processor, one of the page (1400 pixels, 48 samples) 2.5–13 minutes while the tests ran beside it. On a graphics card: not measured.

**Which other cars would gain from these pieces** (not done): regional and double-deck cars – sills, emergency release, door guides; intercity cars – the seats' brackets, ceiling lids, lamp trays; sets with shared bogies – the
sliding plate in the passage; electric stock – motor coupling, return brush, hose loop to the body, the collector's checks.

**Tests.** New: `test_saloon.py`, `test_saloon_seats.py`, `test_train_inside.py`, `test_city_drive.py`, `test_city_cab.py`. GitHub runs so far: none (branch pushed with `[skip ci]`). Locally green: the metro, tram and saloon files, coaches and noses, `test_train_frame.py`, all seven files of sorts, train scene, page, texts and looks, the vehicle files, functions and guide.
The last round found one slip of mine (the opened floor tripped over cars without wheel boxes); mended, and every file that was red ran again green.
Two tests of `test_vehicle_sweep.py` (`truck_site`, `truck_electric`) are red here and **also on the trucks' own branch (1019c)**, which this branch holds: not from this task. Two recorded lists were written again because of the
new function: `functions_dump.json`, `pccheck_dump_0585d1.json`.

**Before it can queue:** 1019c on `main` (this branch contains an earlier state of it), `main` merged in, `test_compat_fields.py`, one `[full run]`.

**Known, left open.** The old tram has the new tram's desk with screens. Street windows glow strongly at night. In a low tram nobody sits on benches over a wheel box (their feet would hang). People on a full bench touch at the
elbows. Small gaps of 5–20 mm at ceiling edges, a tilt handle and window catches. The camera button was tried in the bpy module and by the PC check's trial, not on Windows. Speed on the owner's PC: only he can tell.

**Helpers.** Two builders (bogies, roofs and joints; cabs and people), one independent checker who had not written any of it. All tests had passed when the checker found seats in the air in the short trams, a camera inside a
passenger and parts through the old tram's roof; mending that turned up locks drawn 3 m under the metro and the underside through its springs, and only the finished pictures showed a black strip over the doors of two cars and a floor plate drawn twice in one place, black from below – now each has a test. The machine restarted once; the helpers' open work was saved and
merged by hand. Model Opus, effort High: right for the shapes and the bogies; the texts and page needed less.
