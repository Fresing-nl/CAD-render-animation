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

### Design (0868a)

- `core/track_ride.py` – the machine over the ground: best rest of every set on what its tracks cover (a hollow shorter than
  the track is filled to the line over it), the frame on its pivots, the way every track runs.
- `core/track_sets.py` – the machine's text, which tracks make a set, the check, the words after a Build.
- `blender/track_ride.py` – reading the model, the joints (per set: up/down → tilt → side; per track a run joint it Follows),
  Try it, the drive's hooks, a machine on a joint of its own (`bake_joints`), model update, copy, remove.
- `blender/ops_track_ride.py`, `ui_track_ride.py` – the buttons, five pages of the Set-up window, 4 Motion > Machines on track sets.
- Numbers and names for others: `tasks/0868/TRACKSET-API.md`. Test model: `tools/make_test_tracksets.py`.
- Limits: tilt ±15°, side ±5°, play at a pivot ±0.30 m (level: cylinders ±0.50 m); all can be changed.

---

# 0868b – Ready-made tracks and digging chains

**Who:** worker · **Model:** Opus · effort Medium · **Status:** running (23 Dec), beside 0868a · **Branch:** `claude/beautiful-volta-u51gl6`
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
