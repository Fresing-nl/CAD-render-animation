# 0838 – The wake, round 2 (0838a – e, with 0804)

**Started by:** owner, 22 Dec 2026 (0597 picks: all groups, **the wake first**; trail "tuned")
**Private vessel:** no. Test on `test_thrusters`, the public demo's bare ship and invented boats. No cable-lay equipment in a picture (CLAUDE.md, section 6).

| Part | Title | Starts |
| --- | --- | --- |
| **a** | The wake's core: the track through the water, the passage map, the formulas | **now** (new files only) |
| **0804** | Two faults in today's sea: fine lines near a low camera, the foam belt round small boats | after 0805 and 0815 |
| **b** | The sea draws it: white, turquoise, calm lane, waves along the curve | after a, 0805, 0815; beside 0804, lands after it |
| **c** | Propeller churn, thruster wash when holding place, current | after b |
| **d** | The fast-boat wake | after b; beside c (other files) |
| **e** | Tour, guide, lesson step, pictures | after c and d |

## Goal

Behind a ship lies water she has sailed through: white and boiling at the stern, then turquoise, then a long calm lane that fades over minutes. It lies where she really went, also round a bend and after a stop.

## Read first

`tasks/0597-study-vessels-round-2.md` (the picks at the top, report point 3) · `tasks/0597/wake/README.md` and **`NOTES.md`** (constants and their sources, what did not work, section 7 = what the build decides) · the pictures `tasks/0597/wake/img/round2_*`. The prototype is the start: `wake2.py` (NumPy), `shader2.py` (nodes), `test_wake2.py` (13 tests).

## Decided (do not ask again)

| Question of NOTES section 7 | Answer |
| --- | --- |
| Does the vessel move? | Both (owner). 0839 makes her sail along a line. Until then, and for "Ahead" later too, she stands and the water passes: a straight course at the keyed speed. **a and b must take either one** |
| How long the trail stays | White ½ min, turquoise 1 – 3 min, calm lane about 10 min; one slider **Trail** 0 – 200 %, start value 100 % |
| More than two passages over one place | Two layers (first and last). Say it in the guide |
| Map size | Automatic, 2 m a point; no setting |
| Where the map is kept | The cache folder. Derived: made again when missing, never saved in the project |
| Today's look | Replaced, no switch for the old one (before the baseline). Speeds, steps and thrusters of an older project stay |

## Rules for every part

1. Nothing in Python while playing or rendering; the same Build gives the same picture; right at any frame, in the render queue and in both engines.
2. A frame change and a render at most 1.1 x today's, measured on the same scene (the study: no difference beyond the scatter).
3. **Without a Build** the wake shows too: moving the Speed slider changes the water at once, as today.
4. The first frame shows a ship that was already sailing: her trail is there from the start (as long as Trail asks), not growing out of the stern. A start from standstill grows it.
5. **b, c, d: pictures for the owner's OK before queueing** (today beside new, 2560 px, by day and overcast), then stop with "WAITING FOR YOU:".
6. One green `[full run]`, `changes/<part>.md` (a: no version), report, queued.

---

# 0838a – The wake's core

**Who:** worker · **Model:** Opus · effort High (new geometry) · **Status:** done (22 Dec) · **Branch:** `claude/sleepy-planck-4x2zkw`
**Area:** new `fresing_render/core/wake.py`, new `tests/test_wake.py`, `tasks/0838/WAKE-API.md`. No Blender file, no version (`--no-version`)
**Not:** `core/vessel_work.py`, `core/sea.py`, `surroundings.py` · the vessel's line itself (0839a owns `core/vessel_track.py`)

1. **The track** comes in as plain arrays per time: `t, x, y, psi, u, v` (metres, seconds, radians; the hull's middle; `u, v` through the water). A helper makes them for "Ahead": a straight course from the keyed speeds, with the lead-in of rule 4.
2. **The passage map** from the prototype: distance to the stern's track, time of passage, way sailed there, speed there; 32-bit; two layers when she crosses her own way. Write and read it in the cache folder with a fingerprint of what it was made from.
3. **Straight at one speed needs no map:** the same four numbers in closed form, so the slider works live. Both ways give the same water within 2 cm / 0.1 s.
4. **The fields** as one formula each on (distance, age, speed, way behind the stern): white, bubbles, calm lane, arms, Kelvin waves along the curve, churn, trough, rooster tail. The constants with their source or "by eye", as in NOTES section 3. `trail` scales the lifetimes, never the strength at the stern.
5. **Leaves no gap to today:** at Froude under 0.45 the Kelvin waves equal `core/vessel_work.kelvin`; the white's life follows the sea's Foam fade.
6. **Edges the study named:** sailing astern (the leading end leaves the trail), lying still, a stop in the middle, one frame, uneven times, a point given twice, not-a-number refused in words. A hull drifting sideways: the band as wide as the hull is seen from her direction through the water (new, NOTES section 6 "not done").
7. `WAKE-API.md` early on `main` (`[skip ci]`): names, units, the map's channels, one example. 0839 and the web page (0844) read it.
8. **A subagent that did not write it tries to break it** (brute force against the map: bends, loops, stops, astern).

**Done when:**
- [x] the prototype's NumPy tests pass on the new module, plus those of 3 and 6
- [x] map of 10 minutes at 10 knots ≤ 0.2 s, a bend ≤ 0.6 s, a loop ≤ 3 s on the web machine
- [x] one green `[full run]`; report

## Report 0838a

**Chat / date:** worker (Claude Code on the web), 22 Dec 2026. Opus · High: right for this (new geometry; the first version had faults only a second pair of eyes found).

**What changed:** new `core/wake.py` (NumPy only, nothing in the app uses it yet), `tests/test_wake.py` (47 tests), `tests/test_wake_independent.py` (24, by the tester), `tasks/0838/WAKE-API.md` (the contract: an early text is on `main`, the final one comes with the train). No version.

- The track, "Ahead" with its lead-in, the closed form for one straight course, the passage map with its cache folder, all fields. Constants with their source or "by eye" beside them.
- 0839a's `Track` fits as it is: `wake.track(t, x, y, psi, u, v, current=)`.

**Decided beyond the brief** (all in WAKE-API.md):

| What | Why |
| --- | --- |
| Which two passages a place keeps: those that went **over** it (first and last), else the two nearest | "First and last within 150 m" left no white behind her on 3 survey legs or in a figure of eight |
| Read the map twice, Linear and Closest; where they differ by more than a point, Closest counts | Else a hairline of foam where two passages meet (the prototype had it) |
| The picture lies turned along her course; a third picture `wide` only when her width changes (drifting, turning over) | Size; drifting sideways |
| Her direction = the mean of 10 s, the trail point swings over in no less than 10 s | A ship holding her place: shakes of 6 cm/s "sailed" 1,900 m and the trail jumped 60 m |
| The calm lane ends between 10 and 15 min (x Trail); lead-in 15 min | A trail needs an end |
| Propeller churn only above 0.5 – 2 kn | A cap of churn stood past the place where she turned back; lying still is 0838c's |

**Tested and measured** (web machine, 4 cores; the invented 120 m ship)

| | Goal | Measured |
| --- | --- | --- |
| Map, 10 min at 10 kn, straight | 0.2 s | 0.08 – 0.10 s |
| … gently winding | – | 0.21 s |
| A bend | 0.6 s | 0.22 s |
| A loop (two layers) | 3 s | 0.6 s |
| 30 min winding (ship; a RIB at 30 kn) | – | 1.2 s |
| 30 min of circles, RIB | – | 6.4 s |
| Closed form against map | 2 cm, 0.1 s | under 0.01 mm, 0.0001 s (60 set-ups, by the tester, before its findings were fixed; held to the goal by both test files since) |
| Map against brute force in and beside bends (3 tracks, 1,200 places) | – | at most 0.15 m, 0.16 s, 0.8 m of way |
| Waves below Froude 0.45 | today's | within 0.1 mm |

**The subagent** (did not write the module; its own brute force): 7 findings, 11 of its 24 tests failed. Fixed: the missing white (3 legs 30 % → 0, 8 legs 74 % → 0.6 %, figure of eight 47 % → 0 where she passes at most twice), the holding ship, a damaged cache picture that stopped the Build, time and way skewed along the straight leg after a bend (up to 7 m), missing input refused in words, left-overs in the cache folder. One of its tests was changed: its figure of eight came back to the start a third time, so the film ends just before. Not fixed: the coarse edges below.

**GitHub:** one `[full run]` (51192645493) and one lane run before it. The full run had one red piece, `heavy.web3d_turn` ("the browser opened no debugging connection", nothing to do with this task); that one job run again was green (3.6 min).

**Open points**

- **For 0838b:** the study's nodes (`shader2.py`) need the two readings, `beam` / `lead` per place and Trail. `fields()` is the reference to compare with. Not looked at in Blender, only drawn from NumPy.
- **For 0838b / the lead – more than two legs close together:** her waves use the same two passages, so with three or more legs within 150 m of each other the V stops about 1½ leg spacings to the side, with an edge. A third layer would mend it and costs only the films that need it. Judge it on a picture.
- **Narrow boats:** the map has 2 m a point. A RIB that passes within a few metres of her own trail gets coarse edges: on a widening spiral 16 % of the seconds have less than half their white. Straight or ordinary bends are not touched.
- **Turning back:** where she stops and goes astern the older trail ends in a fairly hard edge (over about 4 m); 0838c's wash will lie there.
- A hold with shakes of 0.4 m/s for 30 min (far more than a real one) takes 8 s to map and still adds way.
- For the guide (0838e): "first and last" holds only where she sails over the **same water** three times.
- For CLAUDE.md, section 3 (lead): `wake.py (task 0838a: the water behind a vessel – track, passage map, fields; tasks/0838/WAKE-API.md)`.

---

# 0804 – Two faults in today's sea

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (23 Dec 2026), on the merge train; lands before 0838b · **Branch:** the session's
**Area:** `core/sea.py` (`hull_foam_width`, `_strength`), the sea's mesh and shading in `blender/surroundings.py`, tests

1. **Fine parallel lines in the water near a low camera.** Repeat: `tasks/0597/wake/render_final.py --moire`, `trials/moire_full_*.jpg`. Known: the same with 24 and 96 samples, at Low and Medium; about 8 pixels apart; they run to the camera's foot. Suspect: the sea mesh's own lines in the shading. **Prove the cause first** (other cell sizes, smooth or flat, bump off, one wave), then mend it at Low, Medium and High.
2. **The foam belt** grows 0.35 m per knot whatever the boat: 8 – 10 m of white round a 9 m boat at 20 knots. Make it follow the hull's length and beam; a 120 m ship at 10 knots stays as today within 5 %.
3. **"Bow: from the hull"** reads a small boat with outboards the wrong way round. Mend it, or ask in the panel when the two ends are nearly alike.
4. Before / after pictures at 100 %, close to the water, by day and overcast.

## Report 0804

**Chat / date:** worker (Claude Code on the web), 23 Dec 2026. Opus · Medium in the brief. No subagent.

**1 – The fine lines: not the sea's mesh.** One thing changed at a time, same picture (stern, low camera, Low): finer mesh, flat shading, no hull foam, no waves on the mesh – the lines stay. Without the ship's own **divergent waves** (the short ones of her V) they are gone. Close to her track those were 0.7 m long at 10 kn and drawn with slope 0.78, while water breaks at 0.44; about 8 pixels each in a 2560 px picture. Mended in two places:
- `core/vessel_work.DIVERGENT_FROM` (0.35, 0.75), was (0.1, 0.4): the shortest ones start further from her track. `core/wake.py` (0838a) reads the same constant.
- They fade by the **picture's own pixels** (`KELVIN_SEEN`: whole from 35 pixels a wave, gone below 13), was by distance only. It reads `fr_pixel_angle`, so a 4K picture shows more of them than a small one.

**2 – The foam belt** follows each hull's length and beam (`core/sea.hull_foam_share`). Width each side at Beaufort 2:

| Hull | 0 / 10 / 20 kn now | before |
| --- | --- | --- |
| RIB, 8.4 x 1.8 m | 0.26 / 0.78 / 1.31 m | 1.7 / 5.2 / 8.7 m |
| Crew boat, 19.5 x 4 m | 0.47 / 1.44 / 2.4 m | 1.7 / 5.2 / 8.7 m |
| Ship, 120 x 27 m | exactly as before | |

**3 – "Bow: From the hull"**: when both ends are nearly equally wide (within 15 %) the shoulders decide. The RIB now reads the right way round; the ship, the vessel deck, the crew boat and hulls alike at both ends read as before. The tooltip says to pick the bow by hand when the ends are alike.

**4 – Pictures** in `tasks/0804/img/` (left before, right after): `lines_low_day`, `lines_low_overcast`, `lines_medium_day`, `lines_high_day_new` (after only), `side_low_day`, `belt_rib_day`, `belt_rib_overcast`, `belt_crew_day`.

**An older project** with a moving vessel gets its sea made again with the new belt and waves; a sea without a sailing vessel is not touched.

**Tested:** `tests/test_sea_faults_0804.py` (9 tests; 8 fail on the code before), 3 cases more in `test_vessel_work_current.py`. GitHub: one `[full run]` (51285660314), green at the first go, no lane runs. Render times before / after the same within scatter (22.7 / 23.0 s, 47.7 / 49.4 s, 42.8 / 42.6 s; web machine, 4 cores, no graphics card).

**Not checked:** EEVEE (the web machine cannot start it) and anything on the owner's PC.

**Open points**
- **For 0838b:** use `KELVIN_SEEN` with `fr_pixel_angle` in the new wave nodes too, or the lines come back.
- **For 0838b / d:** a hard light stripe beside the RIB is the outer edge of the old V of waves. It was there before; the narrower belt no longer hides it. Today's waves are also not capped by a boat's length (`wake.py` does that).
- Faint broad streaks at 1 kn, seen only with the contrast raised, are the sea's own crossing waves; left alone.
- `test_maker_water.py::test_real_undo_redo_and_open_in_a_real_blender` fails on the web machine with the real Blender, on `main`'s code just the same (check `undo_core`), so not from this task. GitHub **skips** it (no real Blender at that path in the pytest jobs), so no run shows it: for the lead, a small task in the maker lane.

---

# 0838b – The sea draws the new wake

**Who:** worker · **Model:** Opus · effort High (render time, both engines) · **Status:** done (23 Dec 2026), on the merge train · **Branch:** `claude/practical-wright-wan6gi`
**Area:** new `blender/wake.py`; one hook in `surroundings.py` (`_wake_shader` / `_water_shader`), `blender/vessel_work.py` (`water_nodes`, `drift_nodes`: the Kelvin and trail part), the slider in `ui_vessel_motion.py` > Vessel at work, `props.py` (adds at the end), `fields.json`, PC check line, functions entry

1. The material reads 0838a's map or its closed form; one new keyed number (the way sailed), beside today's speed channel.
2. **Looks:** white with the white caps' own lace; milky turquoise; the **calm lane**: smaller waves damped, no white caps, a slightly lighter tone. Never a flat ribbon: edges wander, the lane is subtle towards the horizon.
3. **Trail** slider under Speed. Nothing else is added to the first rows.
4. A speed that changes in the film (slow down, stop, go on) leaves the right water. After a stop the wave pattern calms down instead of standing frozen.
5. A sea with no vessel, a still vessel and the wind park cost nothing extra. An ocean type change stays in place, without remaking the nodes (0702: 1.9 s on 25,000 parts).
6. Look into the water's colour at Tropical, Baltic, Storm, by night, in the cut-away and with 0805's floor in shallow water.
7. Measure: frame change, render, making the material; small scene and the 25,000-part ship.

**Pictures:** the study's `aft_day`, `aft_overcast`, `stern_close`, and one with a stop.

---

## Report 0838b

**Chat / date:** worker (Claude Code on the web), 23 Dec 2026. Opus · High: right for this (new geometry in the shader). No subagent.

**What changed**
- New `blender/wake.py`: one group node in the water's material. It shows nothing (still), the live wake (one speed) or the wake of a film whose speed changes, from 0838a's map made at Build (cache folder, never in the project, made again when missing). `TRACKS` is where 0839b puts a sailing vessel's track.
- White, turquoise, calm lane (smaller waves, no white caps, a little lighter and smoother), her waves. **Trail** 0–200 % under Speed; it works at once, also on a built film.
- **The waves of the ship had the wrong sign in their phase since task 0154**: `x + y tan θ`, it is `x − y tan θ`. Many were up to 2.8 x too short: the main cause of the comb of fine lines. Mended in `core/vessel_work.py` and `core/wake.py`; a test holds them to the rule for waves that keep their place behind a ship.
- Her waves reach the shader as an exact slope, not through a Bump node (that works the height out three times): this brought the render from 1.2 x to under 1.1 x. The hard light stripe along the V's edge (0804's open point) went with it.
- 0804 is merged in: its `KELVIN_SEEN` / `fr_pixel_angle` fade is in the new nodes, its test runs on them.
- The foam belt round the hull turns a stern's corner in 15° steps: its points stood 10 m apart there and the waves came through with a ragged edge (also in the app before this).
- Removed: `_wake_shader`, `_kelvin_nodes`, `drift_nodes`, `_flow_nodes`. No switch for the old look.

**Measured** (web machine, 4 cores, no graphics card; new / before)

| | Small scene | 25,000-part ship |
| --- | --- | --- |
| Frame change, live | 48 / 51 ms | 146 / 147 ms |
| Frame change, film | 49 / 57 ms | 157 / 161 ms |
| Frame change, still vessel | 48 / 48 ms | 146 / 147 ms |
| Making the water's material | 6.8 / 8.7 s | 11.9 / 14.4 s |
| Ocean type change, in place | 2.8 / 3.0 s | 4.5 / 4.2 s |
| Speed slider, one step | 0.25 / 0.26 s | 9.8 / 9.9 s |
| Trail slider, one step | 0.05 s | 0.39 s |
| Build with a stop | 1.2 / 0.15 s | 4.1 / 3.0 s |

Render, ms a sample at 400 x 225, mean of two runs each: film sailing 318 / 316 (1.01 x), film after a stop 312 / 290 (1.08 x: before, there was no trail left to draw), live 303 / 292 (1.04 x). Single runs scatter by up to 15 %. The ship was measured before 0804 was merged in, its render not at all.

**Pictures** (`tasks/0838/img/b_*.jpg`; today above, new below; sent to the owner at 2560 px): `aft_day`, `aft_overcast`, `stern_close`, `stop` (55 s after she lies still).

**Looked at:** Tropical, Baltic, Storm, by night, the cut-away, 12 m of water with 0805's floor; Cycles and EEVEE (real Blender under xvfb, by software) show the same wake.

**Tested:** `tests/test_wake_nodes.py` (the nodes against the core's numbers, live and from the map), `tests/test_wake_app.py`, a PC-check line `scene.wake`, 0838a's two test files unchanged. The recorded Build of 0585g got the five new keys `fr_wk_…`; nothing else in it changed.

**The owner's OK** on the pictures: 23 Dec, late evening. Then `main` merged (0804, 0839b, 0840b and others): both sides kept, the recorded lists written again, Trail is number 1172 in the function list.

**GitHub:** full runs: two before the OK, one after the merge. The first (51295774542) was red: three recorded lists / the guide search had not followed the change, and `tourui` ran out of time. The second (51299195565) was green, 14.7 min. The one after the merge (51445699216) was green at the first go, 42.6 min, much of it waiting for runners.

**Open points**
- **The calm lane** beyond the turquoise is hardly to be seen from the bridge in these pictures; in the settings it is one number (`blender/wake.py`, `CALM`).
- **For the lead: the Speed slider takes ~10 s a step on the 25,000-part ship**, before this task just the same (0.3 s in a small scene). Worth a task of its own.
- **0838a's:** with three or more legs within 150 m of each other the V stops with an edge. Not judged on a picture: no vessel sails such a track before 0839b.
- **0838c:** the thrusters' jets are drawn as before: at Ahead they show as grey speckle beside the wake on the thrusters test model.
- The real-app test of the whole test tour (`tourui`) needs 8 of its 10 minutes and ran out of time once on a slow runner. Not from this task (14.5 s against 15.9 s before, for the vessel's set).
- The owner's PC: nothing of this was seen on a graphics card yet.

---

# 0838c – Propeller churn, holding place, current

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done, for the merge train (29 Dec) · **Branch:** the session's
**Area:** `core/vessel_work.py`, `blender/vessel_work.py`, tests

1. **Churn when sailing ahead:** one stream per propeller, from the thruster list (place, size, load), running together behind the stern. At full load they still read as separate streams close to the transom (the study's ran into one field).
2. **Holding place (DP):** each thruster's wash where it really goes, also sideways, broken up and uneven, with its own load. It drifts away with the current and fades. Not a ruler-straight band (the study's fault).
3. The current turns and carries all of it, as 0403 does for today's trail; "Trail from" keeps its meaning.
4. Turning on the spot, pushing sideways and a change from one to another in the film: no jump.
5. **The foam belt of a turned hull** (added 23 Dec, review 0865a, finding 7; also `blender/surroundings.py` `_hull_foam_arrays`): length and beam are taken along the world's axes, so at 45° a RIB's belt grows from 0.60 to 0.86 m, a barge's from 2.6 to 4.0 m. Take them along the hull. `tasks/0865/a/places/s1_foam_turned.txt` becomes a test.

**Pictures:** stern close at half and full load, holding place in 0.5 m/s, pushing sideways from above.

## Report 0838c (24 – 29 Dec 2026; Opus · Medium, the right choice; no subagent, so the second AI's review after the merge is the independent check)

**What changed**
- **One stream per propeller, whatever she does** (`core/wash.py`): the water is followed in parcels, each from where, whither and how hard it was blown out. Ahead they are separate streams at the transom that run together further back; holding place and turning they go where each thruster points, slow down, spread, break into patches, turn milky and drift off with the current. Place, size and depth of each propeller are read from the model.
- **No jump:** a thruster that stops leaves its water to fade; one that swings round starts anew beside the old stream. Live from the sliders without a Build; a film's streams are keyed at Build (thinned), nothing runs in Python.
- **The wake's own white right behind the stern** starts lower (`FOAM_NEAR` 0.45 → 0.30), so the streams show.
- **The foam belt** takes length and beam along the hull. RIB 0.62 m, barge 2.69 m, ship 4.07 m at every angle; at 0° the arrays are `main`'s bit for bit. (The brief's 0.60 / 2.59 / 4.03 m are the review's; `main` gives 0.62 / 2.69 / 4.07 at 0° today, so the test holds those.)
- "Trail from" keeps its meaning: it is about the wake of a still vessel; the propellers' water drifts in any current.

**Measured** (web machine, 4 cores, processor; public demo ship, `main` against this branch)

| | `main` | new |
| --- | --- | --- |
| Frame change in a film with four manoeuvres, median | 48.8 ms | 49.7 ms (1.02 x) |
| Render, stern close, 480 x 270, 16 samples, median of 4 | 7.15 s | 7.4 s (1.04 x) |
| Build of that film (1,851 frames) | 1.0 s | 1.1 s |

A first version rendered 1.17 x: the streams stood in a bump's height, which is worked out three times. Now they are its strength.

**Pictures** (`tasks/0838/img/c_*.jpg`; today above, new below; sent to the owner at 2560 px; by day and overcast): `stern_half` (4.5 kn = half load), `stern_full` (12 kn), `holding_place` (0.5 m/s current from 50° off the bow, half thrust), `sideways` (from above, 80 % thrust, no current). **His answer (24 Dec):** change the turquoise and the foam along the hull. **His pick (29 Dec), "We'll do your pick":** the paler turquoise and the ragged, narrow foam – built in for good (section "The pick").

**The pick (29 Dec)** (`tasks/0838/img/c_pick.jpg`)
- **Milky water:** pulled 55 % towards a grey-green, as bright as before (`wake.PALE`). The older wake and the 3D page take it too.
- **Foam along the hull:** solid white with holes that open towards its edge, in a belt 1.7 x narrower than its strip (`surroundings.HULL_FOAM`). Half see-through pixels in the belt: 75 % before, 33 % now (`tests/test_wake_look_0838c.py`, red on `main`). For every vessel at sea; an older project gets it when its sea is next made.
- **The two lines beside the wake:** loose patches about 7 m long, no stripe; the 3D page's shader draws them too.
- **Held against photos** (looked at only, nothing copied; Wikimedia Commons): [wake on the Außenweser](https://commons.wikimedia.org/wiki/File:2017-06-06_Wartende_Schiffe_auf_Reede_Au%C3%9Fenweser_(612).jpg), [Conmar Gulf's wake](https://commons.wikimedia.org/wiki/File:2017-03-19_Hecksee_der_CONMAR_GULF_02.jpg), [Viking Grace's two streams](https://commons.wikimedia.org/wiki/File:2019-06-15_Viking_Grace_from_Stockholm_21.jpg): the water between the white is a pale grey-green, the foam ragged pieces with holes. **A hull lying in a current:** only a small [river ferry on its cable](https://commons.wikimedia.org/wiki/File:Uperis,_2018-08-26.jpg) was found, no ship at sea: hardly any foam at its hull. Neither B nor C is worse than the other choice there, so both stay.
- **Measured again** against `main` of 29 Dec: frame change 49.1 → 49.7 ms (1.01 x), render 7.85 → 8.0 s (1.02 x).
- `bake` in `vessel_work.py` has `main`'s arguments. 0864a adapts to it when it merges.

**Both engines:** the real Blender under xvfb draws the same streams in Cycles and EEVEE (software drawing), ahead and sideways. **GitHub:** one lane run (51654311989), green at the first go, 14 min. One `[full run]` (52603002780, 79 min, much of it waiting for machines) with one red piece: `test_auto_joints.py::test_stress_model_steady`, 10.2 s of the 10.0 s allowed, no wrong joint; this task touches no joint code. That one job run again was green. The limit leaves that test little room (for the lead).

**Sources:** the jet slows down as V = V0 x 2.8 D / x (Blaauw & van de Kaa 1978, quoted in the [PIANC World Congress 2018 paper 163](https://coms.events/pianc-panama/data/full_papers/full_paper_163.pdf)); V0 = 1.6 n D √KT ([Froehlich, riprap sizing](https://www.researchgate.net/profile/David-Froehlich-3/publication/268594055_Screwed-up_Riprap_Sizing_Rock_Linings_to_Resist_Ship_Propeller-jets)). How wide it spreads and how fast the white fades are by eye.

**Open points**
- All thrusters get the same load from Sideways and Turning (one Thrust slider), as before; the streams take a load of their own where one is keyed.
- A vessel that sails along a line (0839b): her streams follow her bends, but her propellers' loads still come from Vessel at work, not from her speed (for 0843b).

---

# 0838d – The fast-boat wake

**Who:** worker · **Model:** Opus · effort High (shape in the water) · **Status:** can start (30 Dec), from 0838c's finished branch: `tasks/answers/2026-12-30.md` · **Branch:** the session's
**Area:** new `core/wake_fast.py`, `blender/wake_fast.py`; the speed limit in `props.py`

1. **The narrow V** by speed and length (Froude number; sources in NOTES section 3). Slow boats keep the wide one; no jump between.
2. **The hollow behind the transom and the rooster tail as real shape** in the sea's mesh, cut finer only there. Its cost while playing was never measured: measure it; over 20 ms a frame, only in renders.
3. **Lift and trim from the hull** (length, beam, draught, weight), not by eye: the study's boat stood too high, on its outboards. Look at it from the side.
4. **Spray** at the bow and beside the hull, from points, few and cheap. When it does not look real, leave it out and say so.
5. The speed goes up to 45 knots; above what the hull's kind can do the field says so and still does it.
6. A 9 m RIB and a 24 m crew boat at 10, 20 and 30 knots.

**Pictures:** both boats from the side and from behind, 20 and 30 knots.

---

## Report 0838d (30 Dec 2026; Opus · High)

**What changed**
- **How she lies** (`core/wake_fast.py`): the app reads her hull from below (length, beam, draught, weight, the V of her bottom, where her weight sits; an outboard's leg or a rudder is no hull) and works out trim, rise and how deep her transom runs. The rig of vessel motion carries it, with Vessel motion on or off; Still and Level parts have it taken out again. A boat on a line (0839b) lies the same way.
- **The water behind her** is real shape in the sea's mesh, cut finer only there: the hollow behind the transom, its closing, the hump (rooster tail), ridges and white beside her. The nodes and the core are the same shape within 2 cm (test).
- **Spray:** three thin torn sheets on each side off her chines, in closed form. Loose drops were tried first and looked like confetti; they are gone. Nothing is thrown up at the bow itself: a planing bow is out of the water.
- **The narrow V** was in 0838a/b already; tested now: 19.47° when slow, no step larger than 0.5° for 0.1 knot, 6.6° for the RIB at 30 knots.
- **Speed up to 45 knots** (was 20), in the panel and in the step. The lines under the buttons say how she lies, how deep the hollow is, and when a hull like hers does not usually go that fast.
- **Why the study's boat stood too high, on its outboards:** its maker left the water level at 0. The lift was not the cause.

**Numbers of the two example boats** (as the app reads them)

| | RIB, 8.1 m on the water, 3.7 t | Crew boat, 21.7 m, 89 t |
| --- | --- | --- |
| 10 knots: bow up / rise / hollow | 2.9° / 0 / 0.2 m | as at rest |
| 20 knots | 4.9° / 0.1 m / 0.7 m | 4.6° / 0.2 m / 1.4 m |
| 30 knots | 4.1° / 0.2 m / 0.5 m | 5.4° / 0.2 m / 1.9 m |
| 45 knots | 2.6° / 0.3 m / 0.3 m | 4.6° / 0.6 m / 1.4 m |
| the panel says "faster than usual" above | 38 knots | 26 knots |

**Measured** (web machine, 4 cores, processor; the same scene with and without the new parts; other work ran beside it, so ± 5 ms)

| | without | with |
| --- | --- | --- |
| Frame change while playing, RIB / crew boat | 28.6 / 37.5 ms | 37.7 / 50.4 ms (+ 9 / + 13) |
| Render, 640 x 360, 16 samples, RIB / crew boat | 12.4 / 12.6 s | 14.4 / 13.5 s (1.16 x / 1.07 x) |

- At a render's fineness the hollow alone took + 31 ms a frame (measured one step coarser than it is now), over the brief's 20 ms, so the 3D view draws it with 64 times fewer cells; a render always takes the fine one. The first pictures at 2560 px showed saw teeth along the shadow's edge in the hollow: one step finer in renders took them away. That is a fixed second or two a picture, so it weighs less in a large one. **More than 1.1 x for a fast boat**, playing and in a small render; the brief's own limit for the hollow (20 ms) holds. A slow vessel has none of it: no modifier, no object, the same shader as before.
- Moving Speed: 0.13 – 0.18 s per change on the test boat.

**Both engines:** the real Blender under xvfb draws it in Cycles and in EEVEE (software drawing).

**Pictures** (`tasks/0838/img/d_*.jpg`, sent to the owner on 30 Dec): each boat by day and overcast, from the side and from behind: today at 20 knots, new at 20, new at 30 (today's field stops at 20); both close at 30 knots.

**Sources – not checked.** Trim and wetted length follow Savitsky's method (1964), the hollow's length is of the kind Savitsky & Morabito (2010) give. Both were written **from memory**: the pages could not be opened from here. The results look right for such boats (3 – 5° bow up); the height of the hump, the ridges, the white and the sheets are by eye.

**Tests:** `test_wake_fast.py`, `test_wake_fast_nodes.py`, `test_wake_fast_app.py`, `test_wake_fast_undo.py` (undo and redo in the real Blender). They found that a boat put on a line lost her trim, and that the foam beside her stopped at a hard edge; both mended. PC check line `scene.fast_boat`.

**Open points**
- One fast boat a sea (the scene's own vessel); other vessels on lines neither lift nor leave a hollow: for 0839d. Her speed on a line is still the one of Vessel at work, as for the wake.
- A catamaran gets one hollow, not two.
- The 3D page shows the narrow V, not the hollow.
- For 0838e: the tour stop, the lesson and the panel's picture at a fast speed. The guide's text is in.

---

# 0838e – Tour, guide, lesson

**Who:** worker · **Model:** Sonnet · effort Low · **Status:** open – waits: 0838c, 0838d
**Area:** tour set `vessel`, guide section Vessel at work, `docs/SEARCH-WORDS.md`, guide questions, pictures in `docs/img/`

One stop for a ship at 10 knots with a stop in the film, one for the fast boat, one for holding place. The guide says in five lines what the water shows and why, what Trail does, and that a third passage over one place is not drawn.


---

# 0838d, round 2 – the wave runs out to the sides, and it holds for large slow ships

**Who:** the chat of 0838d · **Model:** Opus · effort High · **Status:** open – can start (30 Dec 2026)
**Starts from:** its own branch `claude/epic-tesla-fryke3`, `main` merged in (0843b is there now)

The owner, 30 Dec: "Looks much better but not yet too realistic. The waves need to spread out for a while, and also for larger slower ships this should be tested." He sent four photos of others; they stay out of this repository. What the lead sees in them, beside our pictures:

| | In the photos | Ours today |
| --- | --- | --- |
| **A fast RIB from above** | Three separate bands of white: a wide one on each side that begins **at the front third of the hull**, where the spray lands, and the propellers' band between them. Dark smooth water between the bands. After two to three boat lengths the outer bands tear into lace with dark holes, drift apart and are still there far behind | Outer bands begin at the stern, are cut off hard where they begin, and hardly spread |
| **Looking back from the stern on calm water** | **Two steep, smooth ridges run out to both sides as far as one can see.** Glassy inner faces with fine ripples along them, foam only on the outer crests; one narrow white tail in the middle that forks | Flat: white paint on the sea. No ridge is seen at all |
| **Large ships from above, four kinds** | Little white. Thin threads of foam peel off the bow and run along the hull, curl up beside it, break, start again further aft; a separate field of churned water behind the stern. One with a broad bow wave and feathered rows of small waves outside it | Not looked at yet |
| **A motor cruiser in a bend** | The whole wake follows the bend, the outer side is thicker | to be shown |

And in our own pictures: the middle band looks **smeared along the way**, like motion blur; no grain, no lace, no edges.

**What to do**
1. **The ridges.** The arms are real height in the sea's mesh, run outward behind the boat at their own angle and speed, and get lower slowly: seen for at least 20 boat lengths for a fast boat, 5 ship lengths for a large ship, and to the edge of the picture on calm water. Their height by a formula with its source. They go on over the ordinary sea, and a glassy sea must be possible for the picture.
2. **The bands of white** begin where the spray lands on this hull at this speed, thin out into lace, drift apart, die by age and not by a straight line. White is made of grain that stays where it lies on the water; nothing is drawn out along the way.
3. **Large slow ships:** 90 m at 8 knots, 150 m at 12, 230 m at 16, and a barge under tow at 5. Bow wave, threads of foam along the hull, the shoulder and stern waves, the churned field, the calm lane. What `wake.py` gives today first, as pictures; then what is missing.
4. **In a bend and after a stop.** The outer side of a bend thicker.
5. **1011c, findings 8 and 9** (`tasks/1011/c/REVIEW-2nd.md`): spray and hollow go with a **driven** boat, at the speed the drive has, and "Still" does not take them away.
6. Stays: rule 2 of this page (1.1 x), nothing in Python while playing. Where the ridges cost more, a coarser mesh for the view and a word in the report.

**An independent look before the pictures go to him:** an agent that did not write it gets the table above and the pictures and says for each row whether it is there now.
**Pictures for his OK,** today beside new, 2560 px: the RIB from above, from the stern on calm water and in a bend; the crew boat; the four large ships from above and from the side; one short clip in which the ridges are seen running out. By `tasks/OWNER-PAGES.md`. Then "WAITING FOR YOU:".

## Report 0838d, round 2 (30 Dec 2026; Opus · High – right for it: new water shapes in three places that have to agree)

**His two points**
- **"The waves need to spread out for a while."** Every vessel's waves are now real height in the sea (`blender/wake_waves.py`, a modifier on the sea's mesh). Behind the RIB at 28 knots the two ridges are 0.4 – 0.5 m from top to trough up to 10 boat lengths, 0.34 m at 20 and 0.16 m at 30, all of it in the sea's shape (the crew boat's 0.5 – 0.65 m and 0.3 m); on a glassy sea they run to the edge of the picture.
- **"Larger slower ships."** Tried with 88 m at 8 knots, 145 m at 12, 225 m at 16 and a 91 m barge at 5 (invented hulls, `tasks/0838/make_ships.py`). Their waves start at the bow and again at the stern; at 5 ship lengths they are 0.13, 0.22, 0.31 and 0.05 m high. New: a wave at the bow, threads of foam along the hull, short broken rows off the bow, a churned field with whitish water between the foam.

**What changed besides**
- **White is grain** that lies still on the water, for every wake. A fast boat has three bands: the outer two begin a third of her length behind the bow, tear after some lengths, drift apart and die by age. Nothing is drawn out along the way any more. The propellers' streams (0838c) were drawn over the middle band of a fast boat and cut the corners of a bend: they fade as she comes up to speed.
- **In a bend** ridges and bands follow her, the outer band is thicker (from how her way bends in the film's own map; no new picture). After a stop the waves lie down and the white goes by age.
- **1011c, 8 and 9: mended.** Hollow, spray, trim and the sea's fine part go with a driven boat at the drive's speed, whatever the panel says ("Still" too), also when she is the second vessel. Found on the way: a driven boat under 20 m got the wake of a 20 m one; the hollow vanished some 100 m from the start.
- **The independent look** (an agent that had not written it, one line per thing the lead saw in the photos) found seven faults in the first finished pictures. Mended: spray cut off like plates at the hull; ridges that hooked at their far end (now straight waves of their own); foam in cells of one size; the middle band as two dotted rails; a ship's churned water palest at the stern; the same threads on every ship; no bow wave; a grey film behind the slow barge. **A second look** at the mended pictures found more, mended too: dark cracks in the water beside a big ship's bow (the finer part of the sea's mesh was narrower than her bow wave), spray sheets that ended in a straight line where they cut into the raised water, a straight stripe of light between a fast boat's bands (her calm lane), white that began too far aft. Found while mending: the ridges had height in a render only up to 8 boat lengths, where the sea's own faces get long – the shading alone drew them on. Now the far faces are cut finer the longer they are (up to 32 x), without gaps where the pieces meet. Left: the towed barge's 5 – 8 cm waves have height beside her only, the shading draws the rest; the wave at a ship's bow is low; the barge pushes no water up in front of her.
- After "Make the fine sea" the waves' height was missing until the next change (found by an old test).

**Measured** (web machine, 4 cores, processor)

| Frame change while playing | without | with her waves (and hollow) |
| --- | --- | --- |
| RIB at 28 knots | 53 – 55 ms | 51 – 65 ms |
| 225 m ship at 16 knots | 60 – 61 ms | 69 – 77 ms |

- First try: + 110 ms (RIB) and + 190 ms (ship), all of it from cutting the sea's mesh finer. Now only a render cuts it; the 3D view lifts the points it has (the RIB's ridges to about 5 boat lengths; the shading draws them on). **A ship is still a little over 1.1 x while playing** (about + 10 ms).
- Render, 640 x 360, 8 samples, today and new in turns, 9 renders each, the middle one's processor seconds: RIB from above 41.6 → 47.4 (**1.14 x**), 225 m ship from the side 24.5 → 30.0 (**1.22 x**) – **over the 1.1 x**. At 2560 px it is no better (seconds on the clock, one render each, 8 samples): 230 m ship from above 110 → 135 (1.22 x), from the side 86 → 115 (**1.33 x**), the barge 121 → 136 and 99 → 105, the RIB from the stern 101 → 101; the other "today" pictures were rendered beside tests and say nothing. The first version of the new white alone was at 1.35 x; half its noises are gone since.

**Sources.** Boats' wave heights: Bhowmik et al. 1991 (measured beside twelve boats); its numbers are confirmed by a paper that quotes them (Frontiers in Marine Science 2023). Ships': the form of Kriebel & Seelig 2005, seen in two reports that use it; the factor for a blunt or a fine bow is from memory. **The original papers could not be opened from here.** The measured heights are means well off the vessel's way; close by they are raised by eye (x 1.5 – 2.6). All the white is by eye.

**Open points**
- The 3D web page has the new heights in its shading, not in its shape, and not the new white (bands, threads).
- `test_vessel_sail_breakers.py::test_undo_after_a_crane…` fails here with the real Blender (it needs `manifold3d` since `core/vehicles`); not from this task, skipped on GitHub. `test_web3d_sea.py::test_the_short_waves_come_after_the_page…` fails on this machine without this task's changes too.
- For 0838e: tour stop, lesson, panel picture at a fast speed.
