# 0907 – Work on the track: service vehicles and the train that builds track (0907a – d, p)

**Started by:** owner, 25 Dec 2026: "And service trucks. And a train-track building train" · **Rules: `tasks/0904-railway-tracks.md`** · **Order:** **p** now, the rest by the table

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **p** | Which real track vehicles and machines there are, and how they work step by step | Opus · Medium | **done** – `tasks/0907/REF-work.md` | – |
| **a** | Vehicles for road and rail: truck, van, excavator, platform | Opus · High | p's part 1; 0883a and 0905e on `main` | **clip** |
| **b** | Machines that look after the track | Opus · High | his OK on 0905b, p's part 2 | pictures |
| **c** | **The train that builds track, the look** | Opus · High | his OK on 0905b, p's part 3 | **pictures** |
| **d** | **It works: track appears behind it** | Opus · High | c, 0904b, 0905e | **clip** |

---

# 0907p – Which real ones there are, and how they work

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (25 Dec 2026) · **Area:** `tasks/0907/REF-work.md` only (findings, `[skip ci]` pushes to `main`)

Each number opened (link) / from a search / estimate. **Push part by part.**

1. **Service vehicles for road and rail:** trucks (crane, platform, overhead-line work, welding, washing), vans and pick-ups, excavators with their tools (sleeper gripper, tamping head, ballast bucket), loaders, trailers on rail, platforms that lift people. The rail wheels: where, how they come down, what drives, how they get on the rails at a crossing. And ordinary service trucks beside the track: what stands on a work site.
2. **Machines that look after track:** tamper, ballast regulator, stabiliser, ballast cleaner, rail grinder, measuring train, weed sprayer, snow plough, overhead-line train, rail crane, long-rail train, work wagons, small hand machines and trolleys.
3. **The train that builds or renews track:** two or three real ones of different kinds (new track; renewal in one pass; laying whole panels with a crane or gantry; putting in a turnout). Order of the wagons, lengths, how sleepers get from the wagons to the front (gantry cranes on rails along the train), how old sleepers and rails come out and new ones go in, how the rail is threaded in and bent, spacing, clips, speed in metres an hour, what follows (ballast, tamping, welding), people and where they stand. **As a table: step, which part moves, from where to where, how long.** Links to films and drawings.
4. For each: what one sees close by, colours and lights in general words, warning gear. What is too rare.
5. What he could use it for beyond railways: machines that lay something behind them while they drive (cable, pipe, mats).

**Not:** designs, code, pictures in the repository.

## Report 0907p (25 Dec 2026)

**Result:** `tasks/0907/REF-work.md`, five parts, pushed one by one. Findings only: no code, no pictures, no test run.

- **For a:** four ways to drive on rails and what turns in each; a wheeled and a tracked excavator in numbers from the maker's sheets (the machine rises 190 mm on its rail
  gear); "Get on the rails" in 8 steps, one axle at a time.
- **For b:** 14 machines and wagons with sizes, how each works, an order to make them (tamper first).
- **For c and d:** two trains step by step as tables. Advice: **new track first** (nothing before it, track behind it), renewal as the second setting of the same train. Pace to
  draw: **one sleeper every 5–6 s**, about 350 m/h. Gantry: 0–18 km/h, own rails 2,806–2,930 apart, 18–30 sleepers a trip. The Indian train's numbers add up: 24 wagons = 1.5 km = 104 sleepers a wagon.
- **Beyond railways:** four kinds of "thing left behind", 12 uses.
- **Opened and read:** the two makers' pages and brochures on renewal and laying trains, used-machine pages, two excavator sheets, the Dutch safety rules, Wikipedia. **Search only:** small
  road-rail trucks, platforms, rail cranes, grinders, panels, turnouts, part 5. **Films: titles only, none watched.**
- **Open:** the times of one tamping dive, crew numbers, working speeds of some machines are estimates (list at the end of the file); the Dutch rules read are the 2013 edition.
- **Environment:** five makers' sites were added to its allowed list with the owner's OK; two larger lists were refused by the service.
- Opus · Medium was right. No helper agents, no GitHub runs (`[skip ci]`).

# 0907a – For road and rail

**Who:** worker · **Model:** Opus · effort High · Rail gear as a module on 0883's trucks, 0887's vans, 0908d's excavators and 0891's platforms, and for the user's own vehicle. **Move "Get on the rails":** drives onto a level crossing, lines up, gear comes down, off it goes along the track (0905e); and off again. Work: crane lifts a rail or sleepers, platform under the overhead line. Clip for his OK.

**Lead, 28 Dec – can start, with what is on `main` today:**
- **Truck and van first** (0883, 0887). The excavator on wheels (0908d) and the platform (0891d) are not built: make their rail gear as modules that fit by numbers, and say in the note what they need.
- Tracks cannot be drawn in the app yet (0904c waits). Build the move on a track from 0904a's and 0904b's modules with 0905e's core (`tasks/0905/DRIVE-API.md`), film the clip there; **its button in the app comes with 0905e2**, so
  write a hand-over note `tasks/0907/ROADRAIL-API.md`.
- Read first: `tasks/0907/REF-work.md` part 1 (one axle at a time is a safety rule), `tasks/0836/VEHICLE-API.md` section 7, `tasks/0885/SMOOTH.md`. After the clip stop with "WAITING FOR YOU:".

**Design:** numbers rule, shapes follow. `core/rail_gear.py` (a gear in numbers: two axles on arms, how the vehicle stands on them) → `core/road_rail.py` (the whole way on and off, from `park_plan` on the ground and
`rail_drive` on the track) → `core/vehicles/rail_parts.py` (the shapes) as things of the truck and van frames → `blender/road_rail.py` (its pieces in the scene). Hand-over: `tasks/0907/ROADRAIL-API.md`.

## Report 0907a (28 Dec 2026)

**Built**
- **Rail gear for trucks and vans**: an axle with rail wheels before the bumper and one at the rear, arms and rams that reach, folded up on the road. On the vehicle page (0836g, landed meanwhile) both can be ticked today.
- **"Get on the rails", worked out**: onto a level crossing, in line with the track, front axle down, a little to and fro, rear axle down, lamps change, off along the track, back, and off again in reverse order.
- **Overhead line platform**, a new truck body: up on its mast, swings out to either side.
- **For the user's own vehicle** the gear is made from its tyres and its length (`fit_on`). **For the excavator (0908d) and the platform on wheels (0891d)** the gear is there in numbers; the note says what those two need.
- **To choose** (his rule of 28 Dec: what differs on real ones is a choice; the vehicle page draws them by itself): the colour of the arms, rail wheels with holes or closed, tyres or motors that drive (truck); the
  platform's width, railing, lockers or an open floor. Paint, lettering and logo by 0883k as on every truck. No swappable parts (0903a): its slots are places on a cab or a van's body, the gear is a thing of the frame.
- **His answers of 28 Dec, section 0907a:** the search finds "truck that drives on rails" (a heading of its own in the guide and its words in `docs/SEARCH-WORDS.md`); the clip lies in the private clips repository (`0907a/clip.mp4`), it never was on this branch.
- Clip `0907a/clip.mp4` in the private clips repository (52 s): on, along, the van, the platform at the wire, the crane with a bundle of sleepers, the gear up, off. Made by `tools/road_rail_clip.py`.

**Not there / open**
- **No button for the move**: tracks cannot be drawn in the app yet. It comes with **0905e2**, which finds all it needs in the note.
- The crane's and the platform's work in the clip is moved by the clip's script, not by a ready move in the app.
- Flat ground, a straight and level track where it gets on. It looks right, it is no proof for a real railway.
- Sizes from published numbers in `REF-work.md`; the others are estimates after photos, marked in `rail_gear.SIZES`.

**Tested on the 4-core web machine**
- 21 tests of the numbers, the way and the shapes, 2 in the scene; the truck and van frame tests with the new things and the new body.
- 24 moments of each work shot looked through for solids that go through each other: none (the sling lies in its own hook on purpose).
- Rail wheels on the rail within 3 mm (PC-check line `scene.rail_gear`, 84 s beside a render). The way is worked out in 1 – 1.5 s, 5,200 moments of it read in 0.03 s.
- Triangles, near: truck 1,716 and 1,772 an axle (at most 1,800), van 1,192 (at most 1,200). Close: truck 18,076 / 17,996 (20,000), van 11,676 (12,000).
- `smooth_check` (not on `main`; a copy from its branch): 3 places left on a gear's axle, all at the ends of round rams and on the arm's bend; 25 small ones on the platform body (collars, the control box). Left so.
- `tests/data/functions_dump.json` rewritten for the new entry "Rail gear", as its test says.
- Found on the first clip: a shape over its limit is thinned by the app without a word, and a tried shape stays in the cache until its `version` goes up. The rail wheels were crumpled; now they are inside the limit as drawn.
- One rule taken back: "a front axle needs a rear axle" made both impossible to pick one after the other. Now either can be ticked, and `why_not` says what is missing.

- The clip looked through picture by picture after the wheels were redrawn: no jump between two pictures, nothing through anything (24 moments a shot).

**Second round of the clip (29 Dec, `tasks/answers/2026-12-29.md`; `tools/road_rail_clip.py` only):**
1. The hook has the ring from the start. The slings keep their length, lie slack on the sleepers and tighten before the load lifts; slack again when it stands.
2. Back onto the road: a new shot from the side, both pairs down, the rear up, then the front up. The drive off follows.
3. The platform: the truck stands 8 m before the mast (its arm crossed the people), the camera goes up over the wire and looks along it.
   Found on the way: a helmet came within about 0.2 m of the wire. Now a little up, swing out, then up: 1.34 m beside it when the helmets pass its height.
4. The landing is seen from above the side board, closer.
Checked at 24 moments a shot: nothing solid goes through anything but the ring and slings in their hook.

**Runs on GitHub:** 52380287568 red on the search question (mended); a `[full run]` stopped by the next push, when his answers asked for more; **52395549711** the one that counts: every piece green but r58, a speed check of the lifting-gear
window (160.6 ms, limit 150; not touched here) – that job run again: green, so the whole run is green. The clip's second round (scene script only) started 52411631331 by itself, all tests again: its result is on the run's page.

**Model · effort:** Opus · High, right for the way and the gear's numbers. No subagents.

# 0907b – Machines that look after the track

**Who:** worker · **Model:** Opus · effort High · Tamper with units that dive into the ballast in step with the sleepers, regulator with plough and brush, grinder with sparks, rail crane, overhead-line train, ballast wagons that empty (0898). Each with its ready move. May be split by family.

# 0907c – The train that builds track, the look

**Who:** worker · **Model:** Opus · effort High · One of p's part 3, chosen by the worker with two others named, on 0905's frame: working machine with its long beam, tracks or bogies under it, sleeper chute, rail guides, clip machines, sleeper wagons with gantries, power wagon, people's places. An invented one mixed from several, no make. Pictures for his OK: whole, the laying part close, the gantry with sleepers.

# 0907d – It works

**Who:** worker · **Model:** Opus · effort High

1. **Behind it lies track, before it none** (or the old one): sleepers one by one at their distance, rails sinking into place, clips on, ballast after; exactly 0904's track, so what it leaves is an ordinary track. Tied to **metres driven, not to time**: slower, faster, backwards and a jump into the middle are right.
2. Gantries bring sleepers forward and go back, stacks on the wagons shrink as they should; the count is right.
3. **Three clicks:** pick the train, pick a track, "Build it"; from where to where, speed. New track, or old one replaced.
4. The core as a tool of its own for later: "something appears behind a machine by metres driven" – mats, pipe, kerbs, and the user's own part as the thing laid.
5. Nothing in Python while playing; 500 m of laying measured.

**Independent tester (yes). Clip for his OK:** 30 seconds, from the side at the laying part, from above, and from a gantry.
