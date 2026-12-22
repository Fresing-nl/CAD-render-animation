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

**Who:** worker · **Model:** Opus · effort High (new geometry) · **Status:** running (22 Dec) · **Branch:** `claude/sleepy-planck-4x2zkw`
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
- [ ] the prototype's NumPy tests pass on the new module, plus those of 3 and 6
- [ ] map of 10 minutes at 10 knots ≤ 0.2 s, a bend ≤ 0.6 s, a loop ≤ 3 s on the web machine
- [ ] one green `[full run]`; report

---

# 0804 – Two faults in today's sea

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0805, 0815 (same file) · **Branch:** the session's
**Area:** `core/sea.py` (`hull_foam_width`, `_strength`), the sea's mesh and shading in `blender/surroundings.py`, tests

1. **Fine parallel lines in the water near a low camera.** Repeat: `tasks/0597/wake/render_final.py --moire`, `trials/moire_full_*.jpg`. Known: the same with 24 and 96 samples, at Low and Medium; about 8 pixels apart; they run to the camera's foot. Suspect: the sea mesh's own lines in the shading. **Prove the cause first** (other cell sizes, smooth or flat, bump off, one wave), then mend it at Low, Medium and High.
2. **The foam belt** grows 0.35 m per knot whatever the boat: 8 – 10 m of white round a 9 m boat at 20 knots. Make it follow the hull's length and beam; a 120 m ship at 10 knots stays as today within 5 %.
3. **"Bow: from the hull"** reads a small boat with outboards the wrong way round. Mend it, or ask in the panel when the two ends are nearly alike.
4. Before / after pictures at 100 %, close to the water, by day and overcast.

---

# 0838b – The sea draws the new wake

**Who:** worker · **Model:** Opus · effort High (render time, both engines) · **Status:** open – waits: 0838a, 0805, 0815 · **Branch:** the session's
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

# 0838c – Propeller churn, holding place, current

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0838b · **Branch:** the session's
**Area:** `core/vessel_work.py`, `blender/vessel_work.py`, tests

1. **Churn when sailing ahead:** one stream per propeller, from the thruster list (place, size, load), running together behind the stern. At full load they still read as separate streams close to the transom (the study's ran into one field).
2. **Holding place (DP):** each thruster's wash where it really goes, also sideways, broken up and uneven, with its own load. It drifts away with the current and fades. Not a ruler-straight band (the study's fault).
3. The current turns and carries all of it, as 0403 does for today's trail; "Trail from" keeps its meaning.
4. Turning on the spot, pushing sideways and a change from one to another in the film: no jump.

**Pictures:** stern close at half and full load, holding place in 0.5 m/s, pushing sideways from above.

---

# 0838d – The fast-boat wake

**Who:** worker · **Model:** Opus · effort High (shape in the water) · **Status:** open – waits: 0838b · **Branch:** the session's
**Area:** new `core/wake_fast.py`, `blender/wake_fast.py`; the speed limit in `props.py`

1. **The narrow V** by speed and length (Froude number; sources in NOTES section 3). Slow boats keep the wide one; no jump between.
2. **The hollow behind the transom and the rooster tail as real shape** in the sea's mesh, cut finer only there. Its cost while playing was never measured: measure it; over 20 ms a frame, only in renders.
3. **Lift and trim from the hull** (length, beam, draught, weight), not by eye: the study's boat stood too high, on its outboards. Look at it from the side.
4. **Spray** at the bow and beside the hull, from points, few and cheap. When it does not look real, leave it out and say so.
5. The speed goes up to 45 knots; above what the hull's kind can do the field says so and still does it.
6. A 9 m RIB and a 24 m crew boat at 10, 20 and 30 knots.

**Pictures:** both boats from the side and from behind, 20 and 30 knots.

---

# 0838e – Tour, guide, lesson

**Who:** worker · **Model:** Sonnet · effort Low · **Status:** open – waits: 0838c, 0838d
**Area:** tour set `vessel`, guide section Vessel at work, `docs/SEARCH-WORDS.md`, guide questions, pictures in `docs/img/`

One stop for a ship at 10 knots with a stop in the film, one for the fast boat, one for holding place. The guide says in five lines what the water shows and why, what Trail does, and that a third passage over one place is not drawn.
