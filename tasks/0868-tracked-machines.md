# 0868 – Heavy machines on tracks (0868a, b)

**Started by:** lead, 23 Dec 2026 · **Group:** "Tracked machine that digs and lays cable" = 0868 – 0871 + 0861b, c. **In the app by 2 January 2027:** the owner starts work with it on 4 January.
**This replaces point 2 of 0847f** (tracked machines); 0847f keeps the trailer and the crane.

**Rules for every part of 0868 – 0871**
1. New modules; `props.py`, `drive.py`, `paths.py` only get additions. Take only what is on `main`.
2. Worked out at Build and keyed or baked; no Python while playing or rendering, except the live ground (0861b).
3. Invented, plain test models only, sizes of your own choice. No real machine, project or company in this repository.
4. What the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry. New saved fields go into `fields.json`.
5. It must work with a simple concept model: 20 – 300 parts with plain names, made in a few days.
6. One green `[full run]`, `changes/<part>.md`, report, queued. Ask nothing that a sensible default settles.

---

# 0868a – Track sets that tilt with the ground

**Who:** worker · **Model:** Opus · effort High · **Status:** running (23 Dec) · **Branch:** `claude/funny-dijkstra-bo2y6a`
**Area:** new `core/track_ride.py`, `blender/track_ride.py`, `ops_track_ride.py`, `ui_track_ride.py`, one flow in `ui_setup.py`; hooks through `drive.MODELS`, `BAKE_HOOKS`, `joint_keys`. **Not:** wheels on the ground (0847c), wheels in a drive (0847g), keys by hand (0846d), how tracks are drawn (0868b)

A heavy machine stands on several track sets. A set holds one or more tracks and hangs on the frame at a pivot near its middle: it tilts forwards and backwards, and a little left to right.

1. **Set up a tracked machine…** in the Set-up window: the frame → the sets (proposed from the tracks of 4 Motion > Tracks and belts, or clicked parts) → the pivot of each set → how far it tilts both ways (± degrees, side tilt may be 0) → Check. Any number of sets from two; one, two or more tracks in a set, side by side or in line.
2. **On the ground:** every set lies on what is under its tracks: terrain, a floor, a ramp, the live ground when it is there. Read under the whole footprint, not at one point; a hollow shorter than the track is bridged.
3. **The frame** rests on the pivots. With four or more they rarely lie in one plane: ★ best plane through all, what is left said in mm per set · or "Frame stays level" with a cylinder stroke per set. A set at the end of its tilt or stroke is named, with the frame number.
4. **Drives:** the machine goes along a path (0846c) as a tracked machine (`drive_car.Tracked`); every track runs by its own way over the ground, also in a bend, backwards and on the spot. Track against ground: within 1 mm in 100 m on a straight line. Two tracks in one set each have their own way.
5. A machine that only slides along one joint, with no drive, gets the same tilt and running tracks.
6. **Try it:** sliders Forward, and tilt per set. Back to start.
7. Never trembles on a slope or standing still. Save, copy, model update, queue and 3D page tried; what cannot be done says so.

**An independent tester** (a subagent that did not write it): a 30 cm step under one set, a slope of 1 : 8 across, a trench edge, one set in the air, a turn on the spot, a mirrored model, a set with three tracks, a pivot far from the middle.
**Done when:** an invented machine on four sets of two tracks goes over a ramp and a rough beach: no track floats or sinks more than 3 cm outside bridged hollows · Build of 60 s of film under 20 s on the web machine · tour stop, clip in the report.

---

# 0868b – Ready-made tracks and digging chains

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (23 Dec), waits for the merge train · **Branch:** `claude/beautiful-volta-u51gl6`
**Area:** new `core/chain_make.py`, `blender/chain_make.py`; `tracks.py`, `ops_tracks.py`, `ui_tracks.py` (you own these three)

Today a track needs every link and shoe as a CAD part. A concept model has none.

1. **Make a track** in Tracks and belts: click the end wheels (or a plain block that stands for the track), give width and shoe length; the app makes shoes, links, rollers and sprocket teeth that fit. Kinds: crawler with single, double or triple grousers, flat pads, rubber.
2. **Make a digging chain:** round a boom, from two clicked wheels. Links with teeth in a pattern across the width (left, middle, right), scraper bars every so many links. Chain width, pitch, tooth size and pattern can be changed afterwards. Runs either way, speed in m/s.
3. **The boom may tilt or get longer** while it runs: chain and boom stay together. A longer boom keeps the pitch: links are added on the slack side, or the app says which length fits.
4. It is one drawn object per chain, not one per shoe: eight tracks of 90 shoes and a chain of 120 links together cost at most 5 ms a picture (web machine).
5. Looks: shoes and teeth in the app's worn steel, bright where they rub. The soil of 0861b sees track and chain as solid shapes: hand over simple hulls for them (note in `tasks/0861/`), not thousands of teeth.
6. They export with File > Export mesh and are in the size of the 3D print (0871).
7. CAD shoes, when there are any, keep working as today.

**Done when:** both made with clicks in under a minute each in the real app · running with 0868a's machine or a slide joint · pictures of three tracks and two chains in the report.

## Report 0868b

**Chat / date:** Claude Code on the web, 23 Dec 2026 · Opus, effort Medium – right for this: the shapes and the loop needed thought, nothing went in circles.

**What changed (4 Motion > Tracks and belts):**
- **Make a track:** click the drive wheel and the wheel at the other end + Enter, or one plain block. Shoes with one, two or three bars, flat pads, rubber; links, rollers and sprocket teeth that fit. The app picks the shoe length nearest to the typed one that gives whole shoes and whole teeth. A block is hidden while its track is there and comes back with −.
- **Make a digging chain:** click the wheel at the head and the one at the nose. Teeth left/middle/right, one by one, V or all across; a scraper bar every so many links; the teeth lean the way it runs.
- **Boom tilts and slides out:** the chain stays on it. A longer boom gets more links of the same length, coming out at the drive wheel; the panel names the lengths at which it closes exactly.
- Width, link length, height, pattern and speed in m/s can be changed afterwards (redrawn in 0.13 s). A size that does not fit is said in words and changes nothing.
- One drawn object per chain, worked out by Geometry Nodes: no Python while playing or rendering. Worn steel, bright where it rubs; the rust goes round with each link.
- File > Export mesh takes them along as they stand. For the soil: `tasks/0861/CHAIN-HULLS.md`.
- New: `core/chain_make.py`, `blender/chain_make.py`, test model `test_chains.step` (invented concept machine, 13 parts), tour set "Made tracks and digging chains" (2 stops), a PC-check line, guide section, function entries.

![Three tracks: triple grousers in place of a block, flat pads, rubber](0868/tracks.jpg)

![Two digging chains: teeth left, middle, right with scraper bars; one tooth a link](0868/digging_chains.jpg)

**Tested and measured** (4-core web machine, test_chains.step):
- Real app, by clicks: a track from a block 1 s, a track from two wheels 3 s, a digging chain 4 s, each with the test's own waiting; one Ctrl+Z takes it away (12 of 12 checks).
- Speed: 8 tracks of 89 shoes and a chain of 122 links together **3.8 – 4.3 ms a picture** (middle of 60 pictures, five times); up to 5.4 ms when other programs calculate. Limit was 5 ms.
- The drawing is where the formula says to 0.05 mm, at several speeds, tilts and boom lengths; the wheels turn one tooth a link.
- Clash check of the tour animation: 0. A model update, save and reopen, a renamed joint and a boom joint made after the chain all tried.

**GitHub runs:** two full runs. The first had 3 red checks of 165 jobs, all of this task: a tour title and a function title too long for the side panel, and a line written in a form the project forbids. Fixed together; I had not run those three checks here before the first push. The second: 2 jobs red for time only, green when run once more, nothing changed in between: "the lifting plan's drawing on the ground" (`liftdrawing`: its few-ms check read 28 ms) and "Start here after an update" (`startupdate`: over its 10 minutes, then 502 s). **That test needs a follow-up:** it builds every learning set new since 0.2.150 and took 335 – 584 s in seven earlier green runs of other tasks, against a limit of 600 s, so any task can get this red. My set adds to it like every new set.

**Open points:**
- It ran with slide joints and Run motor steps. **Not tried with 0868a's machine** – it is not on `main` yet. A track is an ordinary item of Tracks and belts with its own speed joint, so 0868a can drive it as it drives a CAD track; a check of the two together belongs to whichever lands second.
- At most boom lengths the last link at the drive wheel is not a whole one (hidden there in most views; the panel says at which lengths it closes).
- On a web 3D page a made chain stands still, and the export says so.
- 0871 (print): only the export was checked, not a print. Expected, not measured: teeth and shoe bars of a full-size machine get very thin at a small scale.
- 0861b: `soil.Tool` has one fixed shape; a boom that gets longer needs its longest body or a few (see the note).
- No independent tester ran (the brief names none): left to the second AI's review.
