# 0597 – Study: vessels on the sea round 2 – on today's sea, 0396's hand-over, the wake round 2 (findings only)

**Who:** worker · **Status:** done – findings (10 Dec) · **picked 22 Dec 2026 (all seven parts)** – briefs: next lead · **Branch:** `claude/stoic-mendel-yw08un`
**Started by:** lead, 10 Dec 2026 (owner 19:25: "Don't publish the old pages 0303, 0306, 0312: write round-2 studies for
them instead (0312 on today's sea with 0396's hand-over and the wake round 2 …)"; 19:26: some studies on Fable)
· **Model:** Fable · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0597-study-vessels-round-2.md`, `tasks/0597/`,
`tasks/0597_page/` and this task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim,
no app code on `main`.
**Replaces:** study **0312**'s pick page (23 Nov, never published – its pictures show the old sea). 0312's report and
prototype stay on branch `task/0312-study-vessels-on-the-sea` (`tools/vessels_proto/`, `tasks/0312_page/`): read them,
copy what still serves into `tasks/0597/` (say what you copied).
**Not:** building anything of 0403 (its prep is done and its brief comes from the lead); the cable-lay vessel's
equipment or the private demo kit (CLAUDE.md section 6 – the bare public ship with its deck crane may be used); the
Fresing 400; outside code (Ocean Physics Pro = ideas only, 0312's notes); the owner's or a client's models or pictures.
**Running beside it (10 Dec 19:3x):** **0598** vehicles round 2 (owns the shared drive / path tool – see 4.) · **0599**
people round 2 · **0578** hull foam per floating model (`surroundings.py`, `fields.json` – waits for the owner's OK on
pictures) · 0583d (CI files), 0585c / 0585d3 (operators, tour sets) · studies 0594 / 0595 / 0596. Prep branch
`prep/0403-sea-s3` = 0403's vessel motion on a Spec (read, don't change).

## The owner's picks (22 Dec 2026)

`0597 pick: tasks A,B,C,D,E,F,G; first wake; moves both; trail tuned; far drawn; roll 11; shore wait; shafts off; kinds all; notes: G · The same on the 3D web page---Able to toggle of.`

| Pick | Means for the build |
| --- | --- |
| tasks A – G | all seven groups, also **E** (waves on a shore) and **G** (the 3D page), which the lead had not advised |
| first wake | group A goes first; until B is there it works with "Ahead" on a straight course |
| moves both | a vessel can sail along a line; "Ahead" stays as the quick way, older projects unchanged |
| trail tuned | white ½ min, turquoise 1 – 3 min, calm lane ~10 min; a slider "Trail" |
| far drawn | waves drawn out to the farthest vessel; beyond that she moves only as the water shown |
| roll 11 | a floating container ±11° at Bft 4 (95 % of the time) |
| shore wait | on the user's **own terrain** (it is in the app now) |
| shafts off | a tick "Light shafts (slow)", off from the start |
| kinds all | all nine kinds; first repair the three faults in their numbers |
| **note on G** | **it can be switched off.** Lead's reading: a tick at Export… for the wake and the sailing vessels, and a button on the page itself; off = the page as light as today |

**For the lead who writes the briefs:** the page of 22 Dec says A, B, D and F have nothing left to wait for · C also needs the owner's 0598 picks · G needs A, B and the web page drawing the new sea (0407) · 0805 and 0815 run in `blender/surroundings.py`: check before the first sentence · 0837a – c (ships' lights, paint, more ships) belong beside these · 0804 (parallel lines near a low camera; foam that grows with speed) may ride with A · 0646's picks (water at the edge) touch the same files.

## Goal

The owner wants vessels that really sail on the app's sea – presets per vessel kind, driving and paths, things that
float and get hit, waves that break on a shore, the camera under water – and a much better ship wake. Since 0312 the sea
was rebuilt (0401–0405, 0554, 0578 running), so the design must be redone **on today's sea**: what 0312 found that still
holds, what changes, and the build tasks in today's Sea-lane order, with a pick page the owner can answer.

## Read first

- 0312's brief (on `main`) and its **report on its branch** (findings A–G, the shared drive / path list, build table
  A–J, open points).
- **0396** (`tasks/0396-study-sea-round-2.md` on `main`): the owner's picks at the top, the **F hand-over to 0312**
  (height as drawn – crest push undone by 3–5 fixed-point steps, detail tiles read from the bake, slope, orbital velocity
  for deep and finite depth, ω per row so 0312's per-wave shore tables fit) and the **wake round 2** note (owner 29 Nov
  18:4x, also in TASKS.md row 0312).
- The sea as it is now: 0401 (`core/sea.Spec`, `Drawn`), 0402 (`core/sea_types.py`, the 11 ocean types), 0404 (detail
  tiles, Low / Medium / High), 0405 (the fine sea follows the scene camera, curved horizon), 0554 (Hs / Tp up front),
  0578's branch (`claude/determined-noether-r1l6aa`: hull foam per floating model), 0531 (offshore units).
- **0403's prep** (`tasks/0403_prep/DESIGN.md`, `BRIEF-DRAFT.md`): vessel motion on a Spec (one set of hull gains,
  roll damping that grows, heading = "Waves from"), cables in a current, the wake in a current; its **Q4** leaves
  "sailing ahead through waves" (encounter frequency) to 0312's B – that is this study's.
- 0154 (`core/vessel_work.py`, `blender/vessel_work.py`: wake, Kelvin, bow wave, jets), 0085 (`core/vessel_motion.py`).
- **0571** (surroundings maker round 2): Outdoor O1 terrain in tiles (`core/terrain.py`), **O5 water / sea shore from the
  drawn sea – hand-over to 0312**; its pick page `tasks/0571_page/` (the owner has not pasted picks yet: design on its ★).
- 0407 (S7, reserved: the 3D page draws the same sea) – what the page needs from vessels, wake, floaters.

## Do

1. **Round 1 on today's sea.** Re-run 0312's measurements that matter on today's `main` (presets' hydrostatics, the
   drive model, the floaters, the shore tables, the under-water scene) and write one table: 0312 (23 Nov) · today · what
   changes in the design because of the new sea (the way 0571 section 1 did it). Everything 0312 found about the old sea
   (28 rows, deep water only, the swell of its own) is re-checked, not copied.
2. **Vessels that really travel** (0312's B) on the Spec: motion per frame from the waves the vessel **meets** – heading
   against each row's direction, speed → encounter frequency (0403 Q4), built on 0403's oscillator and gains, not beside
   them; several vessels at once; a vessel far from the scene camera when the fine sea (0404 tiles, 0405 rings) is round
   the camera; 0578's foam outline per floating model on a moving hull. Measure ms a frame on the stress model and with
   3 vessels; keys at Build, scripts-off safe, nothing in Python at playback.
3. **The wake round 2** (owner 29 Nov 18:4x – the part he asked for by name): (a) the **slick** behind the ship –
   calmer, glassier, lighter turquoise water; (b) a **long trail that fades over minutes** and lies where the vessel
   really sailed (a curved path, a turn, a stop – not a straight line aft); (c) the **narrower fast-boat wake** (trough,
   rooster tail) for RIB / CTV speeds; (d) **propeller churn** when sailing ahead; plus thruster wash on DP and the
   current (0403 Q8). Fit it to 0404's foam fade and white water so old and new foam look like one sea. Prototype
   **today vs round 2** side by side: stills at 2560 px (+ 100 % crops) by day and overcast, and one clip of a turning
   vessel whose trail fades; render times named (machine, samples). Say what the 3D page needs for it (0407 / J).
4. **Driving and paths – one tool with 0598.** Study **0598 owns the shared drive / path tool** (owner: "a drive / path
   recorder shared with 0312"). It pushes its interface note `tasks/0598/DRIVE-API.md` to `main` early: read it when it is
   there and design the **vessel's motion model and controls behind that interface** (the lever that stays, helm that
   returns, sideways and spin axes, Space = stop and hold, the heading channel off the path for crabbing / DP, follow a
   drawn path with the real line beside it). Where it does not fit vessels, write it in "For the lead" – never a second
   recorder. If 0598's note is not on `main` yet, use 0312's seven-point list as the contract and say so. The path curve
   (0306 found the camera path's Catmull–Rom makes front wheels jump; 0312 used it for vessels) is settled by 0598 –
   measure what it means for a vessel.
5. **Anything floats and can be hit** (0312's E) on the Spec: height as drawn and orbital velocity at finite depth (0396
   F), drift with wind and current (0403's current), the vessels' own waves; **calibrate the box's roll damping** (0312's
   container rolled ±29° on Bft 4); hits vessel ↔ floater ↔ floater; cost **batched** over all floaters (0312 measured one
   at a time: 1.2 ms per floater per frame). Keyed at Build, the same Build = the same keys.
6. **Waves that break on a shore** (0312's F) with **0571's terrain**: the shore band from the drawn sea (0571 O5), depth
   from the terrain, refraction round a curved coast by wave rays over the depth map (0312 tried straight shores only –
   try it now), breaking, foam, run-up and wet sand; the cost; what O1 / O5 must give the Sea lane (an interface note for
   the lead's 0571 briefs). The beach background stays with the Sea lane (0571: 0311's P2).
7. **The camera under water** (0312's G) on today's sea: the water body and the lens-dome split shot with 0405's rings
   and 0404's tiles, clarity (today's `sea_clarity` and the types' colours), light shafts / moving light on the seabed and
   bubbles (0312: designed, not tried – try the cheapest), the sun-disc spot 0312 saw through the dome.
8. **Presets** (0312's B) re-checked against today: Locations kind "Vessels" (0272), units (0536) and offshore units
   (0531), the vessel kinds' numbers; whether the public ship's hull is a good test (equipment never).
9. **Build tasks** re-cut the way study 0585 says (an API / core piece first, then 3–6 pieces side by side, one owner per
   file), placed in today's Sea-lane order (0578 → 0403 → …; 0406 / 0407 reserved), model · effort · size · waits for,
   and which shared files each touches (`surroundings.py`, `vessel_motion.py`, `vessel_work.py`, `animation.py` – a new
   step kind waits for **0585g**, the step kinds registry). Mark what 0403 already covers.
10. **Report + pick page** `tasks/0597_page/index.html` (one offline file + its pictures; replaces 0312's page): In short
    (plain words), round 1 vs today, the wake pictures first, prototype numbers, build tasks with ticks, **Choices for the
    owner** (≤ 8, ★ each), a Copy bar `0597 pick: …`, "For the lead" (shared files, 0598 / 0571 hand-overs). **Every
    list and table as HTML** (no markdown inside `<p>`), a `<meta name="claude:search">` line, pictures that open large
    on a click, **checked at 390 and 1280 px** (no sideways scroll, no script errors, every picture loads).

Subagents (CLAUDE.md section 2, at most 3): good jobs are the wake renders, the floaters' batch solver with its own tests,
and an independent check of the wake / floater numbers.

## Done when

- [x] report + pick page as above; round 1 re-checked on today's sea; the wake round 2 shown today vs new; what was
      measured vs. expected said plainly (machine named; nothing on a graphics card unless measured on the owner's PC)
- [x] the vessel side of the shared drive / path tool written against 0598's note (or 0312's list, said so)
- [x] TASKS.md: this row "done – findings" / "waits for the owner's picks"; pushed to `main` (`tasks/`-only, `[skip ci]`)

## Design (the worker's split, 10 Dec – the subagents' brief)

Everything of this study lives in `tasks/0597/<piece>/` (one owner per folder; scripts, tests, `results/*.json`,
pictures) and the page in `tasks/0597_page/`. No app file is changed. Subagents never run a git command that changes
anything, never push; the worker commits. Machine: the web machine (4 cores, no graphics card); timed measurements
are medians, the cores a piece may use are named in its brief.

| Piece | Folder | Brief items | Who |
| --- | --- | --- | --- |
| R – round 1 re-run, presets, drive / curve | `tasks/0597/r1/` | 1, 4 (numbers), 8 | subagent |
| T – travelling vessels on the Spec | `tasks/0597/travel/` | 2 | subagent |
| W – the wake round 2 (passage map, shader, pictures, clip) | `tasks/0597/wake/` | 3 | subagent |
| F – floaters batched + hits | `tasks/0597/floaters/` | 5 | subagent |
| S – shore: wave rays over 0571's terrain | `tasks/0597/shore/` | 6 | subagent |
| U – the camera under water on today's sea | `tasks/0597/under/` | 7 | subagent |
| C – independent check of W's and F's numbers | `tasks/0597/check/` | – | subagent that wrote neither |
| design, drive interface, build tasks, report, page | task file, `tasks/0597_page/` | 4, 9, 10 | worker |

**Interfaces between the pieces** (sea coordinates, SI: m, s, rad; a sea = `core/sea.Spec`, read through
`sea.drawn(spec)` → `Drawn.height / slope / velocity`, rows `(amp, dx, dy, k, phase, omega)`):

- **A track** (T, W, F, R share it): arrays over time `t[s]`, `x`, `y` (the hull's middle on the water), `psi` (heading,
  rad from +x, the bow's direction), `u` (speed over ground along the heading, m/s; sideways `v`), sampled per frame.
  `tasks/0597/travel/track.py` holds the helper (`Track`, `straight`, `turn`, `stop`, arc length `s(t)`).
- **Travelling motion** (T): `travel.motion(rows, track, length, beam, roll_period, gains=SPEC_GAINS) -> heave, roll,
  pitch per frame`, built on 0403's prototype (`raw_rows`, `oscillator`, growing roll damping): the excitation at the
  vessel's place and heading per frame, roll and pitch as oscillators integrated in time; on a straight track at a
  constant speed it must equal the closed form with the encounter frequency `omega_e = omega - k (d . V)`.
- **The wake's passage map** (W): one static picture per Build in the water's frame, texel = (signed distance to the
  track `d`, time the stern passed `T`, arc length there `s`, speed through the water there `U`); the shader reads it and
  works out age = t − T: slick, bubbles, foam, Kelvin waves along the curve. Near the stern (churn, trough, rooster
  tail) stays a formula in the vessel's frame. No picture sequence, nothing in Python at playback.
- **Floaters** (F): `floaters2.step(state, drawn, t, dt)` batched over all bodies; a vessel enters as its track + its
  waterline outline + its Kelvin height (`core/vessel_work.kelvin`).
- **Shore** (S): the depth map comes from 0571's terrain prototype (`tasks/0571/outdoor_proto/terrain.py`); per wave
  group two maps (phase so far, amplitude factor) from rays over the depth map.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 10 Dec 2026 (one session, branch `claude/stoic-mendel-yw08un`). Findings only:
no app file changed, no version, no claim. **Pick page:** `tasks/0597_page/index.html` (made by
`tasks/0597/make_page.py`, checked by `tasks/0597/check_page.js` at 390 and 1280 px). Prototypes, results and pictures:
`tasks/0597/<piece>/` – each folder has a README with one line per script.

**What changed:** nothing in the app. New on `main`: `tasks/0597/` (the prototypes), `tasks/0597_page/` (the pick page),
this report, the TASKS.md row.

**Subagents** (CLAUDE.md 2; at most 3 at a time, one owner per folder, none pushed or touched TASKS.md):

| Piece | Folder | What it did |
| --- | --- | --- |
| R – round 1, presets, the vessel behind the drive tool | `r1/` | 0312's numbers re-run; `drive_vessel.py` = the vessel as a DRIVE-API `Model`; the public ship as test hull; `FOR-0598.md` |
| T – travelling vessels | `travel/` | motion from the waves a vessel meets on 0403's prototype (`vm0403.py`, copied from `prep/0403-sea-s3`), keys, the stress model, a far vessel |
| W – the wake round 2 | `wake/` | the passage map, the water material, today / round 2 pictures and the clip |
| F – floaters | `floaters/` | the batched solver, roll damping, hits, drift, cost |
| S – shore | `shore/` | wave rays over a depth map, maps, breaking and run-up, `INTERFACE-0571.md` |
| U – under water | `under/` | the water body on today's sea, split view, caustics, shafts, specks |
| C – independent check | `check/` | wrote none of the code; tried to break R, T, F, S: `FINDINGS.md` |

**Re-done after the check:** F (the false wave drift: the waves' pressure now fades with depth, added mass in momentum
form, the fast water reading refined, a guard; roll re-measured on two seeds) and R (seven faults of the driving model
fixed, 19 → 51 tests). T's and S's faults (edge cases) are listed below for the build tasks, not fixed. W and U were not
part of the check (pictures; W has 13 tests that compare the nodes with the NumPy formulas in Cycles renders).

**Copied from 0312's branch** (`task/0312-study-vessels-on-the-sea`): `tools/vessels_proto/` (hulls, presets, drive and
their measure scripts → `r1/vessels_proto/`), `floaters.py` (→ `floaters/proto0312/`), `shore.py` (→ `shore/`). 0312's
pictures were not used.

**Tested and measured** – everything on the 4-core web machine (no graphics card), one core unless said, shared between
helpers: medians, they swing 15–20 %. Nothing was measured on the owner's PC or on a graphics card.

1. **Round 1 on today's sea** (table on the pick page, section 2). The same as 0312: hydrostatics of the 9 kinds (to the
   mm; 0.9–2.2 s per hull), the drive model's cost (0.10 ms per simulated s), the smoothing (19 points, 15 speed keys, 6
   crab keys, ≤ 0.82 m), the S-bend with 0312's pilot. Changed by the sea: the water is read **as drawn** (plain sines are
   6 cm rms / 62 cm worst off on the North Sea type, 34 cm / 2.2 m in a Storm); bow motion at a push-on 0.35 / 1.59 /
   2.79 m at Bft 3 / 4 / 5 (0312: 0.40 / 1.46 / 2.70) and 3.6 m on the North Sea type, 8.4 m in a Storm; 0312's shore
   tables do not fit the Spec's rows unchanged (a row's ω holds the current: period up to 26 % off on the North Sea, 31 %
   on Shallow coast – take the current out first); 0312's floaters on today's Bft 4: first hit 1.27 m/s, roll to 32.5°.
   Two faults in 0312's hull reader on a real imported ship (ray pairing: waterline 1.6 m too high on the public ship's
   six hull parts; zero tonnes where no ray crosses) – signed ray crossings give her waterline within 2 cm.
2. **Travelling vessels** (16 tests): built on 0403's `raw_rows` / `oscillator` / `SPEC_GAINS`; a straight run meets the
   encounter-frequency closed form within 0.02 % of the peak (the checker on its own waves: ≤ 0.11 %), 0 kn = 0403's
   motion (≤ 0.006 % against the untrimmed rows; `spec_motion` itself trims small terms: 1.7–5.3 %), 24 / 30 / 60 fps
   the same within 0.0003°. North Sea type, 124 m ship: time between waves 7.5 s standing, 6.4 s into them at 12 kn,
   10.1 s with them; Storm roll 12.9° at 6 kn on the stern quarter vs 9.8° standing. Keys: 9,006 per vessel per minute
   on every frame, 622–680 thinned to 1 mm / 0.01° (≤ 1.04 mm / 0.0103° at half frames); Build 0.05 s (60 s) / 0.6 s
   (10 min) per vessel. Frame change: small scene 0.6–1.0 ms (1 vessel), 1.0–1.8 ms (3); stress model (11,228 parts)
   126 ms with today's sine rig, 127–128 ms keyed, 135–151 ms with 3 vessels – within the machine's swing. A vessel far
   from the camera: gap between hull and drawn water 4.8 / 13.8 / 31 px at 300 m (North Sea / Atlantic / Storm, 2560 px,
   35 mm, a 40 m model); with the waves drawn out to the vessel (+6–23 % sea points) under 1 px at 300 m, a Storm keeps
   5–7 px from 600 m. Roll damping: one value per Build from the sea (from the run it was up to 23 % off). Planing
   boats are flagged, not modelled (a trim table of typical values). Expectations, not measured: roll damping growing
   with speed, a fine-sea patch under a far vessel.
3. **The wake round 2** (13 tests): a passage map per Build in the water's frame (distance to the stern's track, time
   of passage, arc length, speed through the water; float32, 2 m texels read within 1.5 cm; two layers when the track
   crosses itself). Making it: 0.03–0.16 s for a 10 min sail at 10 kn (0.8 MB EXR), 0.55 s for the turn, 2.6 s for a
   circle that crosses itself. Water material 1,169 nodes (today 1,213), one picture read, one new keyed number.
   Frame change: today 164 / 174 ms, round 2 129 / 165 ms. Render, same picture (640 × 360, 12 samples, 2 cores):
   today 22.5–26.4 s, round 2 22.1–26.8 s. Final pictures: six pairs at 2560 × 1440, 24 samples + denoise (aft day, top turn, stern close, fast boat, overcast on 3 cores while two other helpers ran – upper values; holding in a current on 4 cores, machine free), today / round 2 in minutes: 5.8 / 6.7 · 9.1 / 10.0 · 12.3 / 11.1 · 7.9 / 8.4 · 5.7 / 6.1 · 5.4 / 5.9 – round 2 +4 % in sum (−10 % … +15 %); all twelve with set-up 102 min. The clip (round 2 only – today's app cannot turn a vessel): 854 × 480, 141 frames, 10 samples, 16.8 s a frame, 39.6 min on 4 cores, 7 minutes of sailing at × 36, 5.0 MB. Fast boat: both sides at 20 kn (the app's limit), V 10.1°; above Froude ~1 the Kelvin crests inside the V fade. Holding in a 0.5 m/s current: a trail ~300 m down-current against today's patch of half a ship's length; no sideways thrusters. Not good yet: the fast boat sits too high and has no spray, two propeller streams merge at power, the DP trail is too even, the slick is only a lighter band towards the horizon. Lifetimes: white foam tied to the app's
   Foam fade (27 s e-fold at 10 kn), turquoise 22 s + 130 s, slick 400 s (22 % left after 10 min) – the last two tuned
   by eye. Sources (checked on the web by the worker): Rabaud & Moisy, PRL 110, 214503 (2013) and Moisy & Rabaud 2014
   (wake angle ≈ 0.20 / Fr above Froude ~0.5); Milgram et al. 1993 (width ∝ distance^(1/5)); Ocean Science 17, 1285
   (2021) (bubbles 10–30 min behind a 12 kn ship). Found in today's app: "Ahead" stops at 20 kn; the hull-foam belt
   grows 0.35 m per knot whatever the boat's size; "Bow: from the hull" read a RIB's bow at the wrong end; a fine
   pattern of parallel lines on the water close to a low camera is today's sea (both sides; the same at 24 and 96
   samples and at Low and Medium detail – `wake/results/moire.json`, most likely the sea mesh's own lines, not looked
   into further).
4. **Driving and paths** (51 tests): the vessel is a `Model` of DRIVE-API v1 (0598's note was on `main` in time; 0312's
   list was not needed); lever stays / helm returns in 1 s; steady turn = `r_min` (0.001 %); crash stop within 2 % of
   the kind's; coasting 7–22 lengths; astern 0.55 × ahead (our number); Space stops and stands (≤ 5 % past, < 0.1 m in
   the next 60 s); hold in a head current of 0.3 / 0.6 / 1.0 m/s: 0.00 m off after 10 min; from the side up to the
   kinds' side speed (0.7–1.0 kn), above it flagged "cannot hold"; 0.6 m/s cross current: crab 6.65° (CTV 10 kn), 8.30°
   (PSV 8 kn), 11.00° (tug 6 kn), ground speed as asked at 10 / 3 / 1 kn; S-bend mean off the line 3.2 m (tug), 1.5 m
   (CTV), 10.8 m (PSV). Reference point: the pivot (0.375 L from the bow) – heading off the path 3.7° vs 5.5° (tug),
   1.4° vs 2.8° (CTV), 11.9° vs 18.5° (PSV). The curve: Catmull–Rom's helm jumps 9° / 16° / 54°, the spline ≤ 0.6°; the
   vessel hardly feels it, the speed planner does. **16 mismatches** in `tasks/0597/r1/FOR-0598.md`.
5. **Floaters** (16 tests): batched 0.6 ms per floater per frame (1.9 / 6.8 / 60 / 620 ms for 1 / 10 / 100 / 1,000; exact
   reading 2.2 / 11 / 103 / 1,238), 94–98 % of it reading the water; fast reading 0.1 mm rms / 3 mm worst for a 6 m
   container (bodies over 10 m read exactly). Roll of the 20 ft container with 10 t, 2σ over 20 min, two seeds: 0312's
   damping ±20° (Bft 4) / ±23° (North Sea type), calibrated (3 % linear + edge eddies Cd 4 – our numbers) ±11° / ±14°,
   stronger (Cd 8) ±9° / ±11°. Hits: momentum kept to 5e-17; a tug 25 m off at 10 kn rocks a container 7.5°. Keys:
   ~2,780 per floater per minute at 1 mm / 0.1°, 100 floaters 20 MB (counted before the drift fix). **Wave drift is not
   right yet**: container 0.28 m/s on the North Sea type without wind or current (first version 0.55; should be under
   ~0.15), buoy 0.15 (Stokes ~0.07), pallet 0.02 (too slow).
6. **Shore** (11 tests): rays match the straight-beach tables within 0.02 rad / 0.24 % and are 3–4 × faster than the
   marched front (0.25–0.6 s vs 1.0–1.7 s per wave); waves ≥ 20 m get maps (35–45 of 64 rows), 8 groups (15–16 for the
   North Sea), 4 m texels, 5 MB per km²; making them 5–11 s per coast. Breaking at Hs = 0.78 × depth; run-up by
   Stockdon 2006 (the checker recomputed three cases: equal). Surf zone bay / beach / headland: North Sea 128 / 68 /
   40 m, Atlantic swell 180 / 124 / 72 m, Tropical 120 / 56 / 28 m. No Cycles picture of the surf; the cost in
   Geometry Nodes is an expectation.
7. **Under water**: the sea's own surface carries a water volume (the app's clarity, the ocean type's colour); from
   below the surface is glass with the wave normal turned, shadow rays pass it, a far wall 3 km out; nothing made per
   frame, no Python driver. Cost (1 core, Cycles on the processor): the water body × 1.4 in the 640 × 360 trial (73 s vs
   51 s), × 1.86 with caustics and specks in the finals (`under_hull` 638 s vs `today_hull` 343 s, 1920 × 1080, 16
   samples); lighter-up gradient +29 %, caustics +7 %, specks ~0, light shafts +110–120 %. The split view: a camera ray
   that crosses the surface closer than 0.35 m to the lens passes through it (0312's Boolean cost 8.5 s a frame). The
   clip: 48 frames at 480 × 270, 33 s a frame. Not good yet: the hull-foam sheet is opaque from below; the far sea above
   water looks pale in the split view; clarity 4 m shows nearly nothing at 6–8 m (the app's own meaning of clarity).
8. **Presets**: three faults in 0312's numbers (roll period puts KG above the deck for 6 of 9 kinds – store GM; the
   barge's tonnes and draught disagree; the yacht's draught includes her keel); Locations has 13 kinds today, "Vessels"
   is one more `Kind` line + a reader on the `sea_settings` pattern; units missing: kW, period s, °/min, vessel lengths.

**The independent check** (`tasks/0597/check/FINDINGS.md`): confirmed bit-for-bit repeats, no cross-talk between
floaters, momentum in hits, draughts, the roll claim on another seed, the encounter periods and signs, frame-rate
independence, the key thinning, Snell's law and shoaling, Stockdon, the turning circle. Found: the false wave drift
(cause: pressure without decay with depth – fixed in part), seven faults of the driving model (all fixed), edge cases
of `travel.motion` (no rows, one frame, uneven frame times; a clip that starts inside a turn is up to 2° off the full
run) and of `shore2.make_maps` (waves along the shore or from the land get an empty map; exactly 90° fails) – those two
lists are rules for the build tasks' tests.

**Build tasks** (pick page section 10; cut per study 0585: a core piece first, then pieces side by side, one owner per
file). Sea-lane order today: 0578 → 0403 → **A** the wake round 2 → **B** travelling vessels → **C** driving (after
0598's V0 and 0585g) → **D** floaters; **F** under water any time; **E** the shore after 0571's O1 / O5; **G** on the 3D
page with 0407. 0406 and 0407 stay reserved. 0403 already covers: the standing vessel on the type's 64 waves, heading =
"Waves from", today's wake band in a current, cables in a current.

| Piece | What | Owns | Model · effort | Size | Waits for |
| --- | --- | --- | --- | --- | --- |
| A1 | Wake core (API first): the track through the water, the passage map, the fields as formulas | new `core/wake.py` + tests; map files in the cache folder | Opus · High | M | 0403 |
| A2 | The water's material reads the map: foam, turquoise, slick, Kelvin waves along the curve | new `blender/wake.py`; one hook in `surroundings.py` (the worker) | Opus · High | M | A1 |
| A3 | Propeller churn, thruster wash on DP, the wake in a current | `core/vessel_work.py`, `blender/vessel_work.py` (after 0403's piece D) | Opus · Medium | S | A1 |
| A4 | The fast-boat wake: narrow V by speed and length, trough, rooster tail, trim | new `core/wake_fast.py`, `blender/wake_fast.py` | Opus · High | M | A1 |
| A5 | Panel rows, guide, pictures, PC check, tour stop, function entries | `ui_vessel_motion.py` (Vessel at work rows), guide, tour, PC check (the worker) | Sonnet · Medium | S | A2–A4 |
| B1 | Vessel list + track (API first): several vessels per scene, each with its line; motion from the waves she meets | `core/vessel_motion.py` (on 0403's), new `core/vessel_track.py`, `props.py` (adds), `fields.json` | Opus · High | M | 0403 |
| B2 | Keyed rig per vessel, Still / Level parts, the far-vessel rule | `blender/vessel_motion.py`, `ops_vessel_motion.py` | Opus · High | M | B1 |
| B3 | Vessel kinds: nine presets, Locations kind "Vessels", four units, hull reader (signed rays) | new `core/vessel_kinds.py`, `core/locations.py` (one line), `core/units.py` | Opus · Medium | S | B1 |
| B4 | Foam outline and wake per travelling vessel; the sea drawn out to the farthest vessel | `surroundings.py` (0578's outline per vessel), `blender/wake.py` | Opus · Medium | S | B2, A2, 0578 |
| B5 | Panel (list of vessels), guide, PC check incl. a Heavy line (3 vessels on the stress model), tour | `ui_vessel_motion.py`, guide, tour, PC check (the worker) | Sonnet · Medium | S | B2–B4 |
| C1 | The vessel's model behind the drive tool: lever, helm, thrusters, stop and hold, pilot, current | new `core/drive_vessel.py` + tests (prototype: `tasks/0597/r1/`) | Opus · High | M | 0598's drive core |
| C2 | The Sea lane's bake hook: a driven or drawn line → the vessel's keys, thrusters and wake | new `blender/drive_sea.py` (registers in the drive tool's bake hooks) | Opus · Medium | S | C1, B2, 0585g |
| C3 | Ready manoeuvres: come alongside, push on at a turbine, turn on the spot, tow a barge | new `core/manoeuvres.py` | Opus · Medium | S | C1 |
| D1 | Floaters core (API first): the batched solver, water as drawn, drift, calibrated roll damping | new `core/floaters.py` + tests (prototype: `tasks/0597/floaters/`) | Opus · High | M | 0403 |
| D2 | Floaters in the app: mark a part or prop as floating, Build keys them, thinned | new `blender/floaters.py`, `ops_floaters.py`, `ui_floaters.py` | Opus · Medium | M | D1 |
| D3 | Hits: vessel ↔ floater ↔ floater, a passing vessel's waves, wave drift calibrated | new `core/floater_hits.py` | Opus · High | S | D1; B1 for moving vessels |
| E1 | Shore core (API first): wave rays over the terrain's depth, the maps, breaking and run-up | new `core/shore.py` + tests (prototype: `tasks/0597/shore/`) | Opus · High | M | 0571 O1 |
| E2 | The sea in the shore band: waves from the maps, white water, the fine sea sized to the surf zone | new `blender/shore.py`, one hook in `surroundings.py` | Opus · High | L | E1, 0571 O5 |
| E3 | Wet sand and run-up on the terrain's material; maps re-made when the terrain changes | the terrain's material socket (0571), `blender/shore.py` | Opus · Medium | S | E2 |
| F1 | Under water: the water body, light from above, the hull and piles from below, the half-in view | new `blender/underwater.py`, one hook in `world.py` / `surroundings.py` | Opus · Medium | M | – |
| G1 | The 3D page: the wake's map as one texture and its formulas, vessels' and floaters' keys | `blender/web3d*.py`, `fr_page.js` (Web 3D lane, with 0407) | Opus · Medium | M | 0407, A2, B2 |

**Open points / follow-up tasks:**

- **For the lead – 0598:** it finished (DRIVE-API v2) without the 16 vessel points; its note says they are merged from
  here. They belong in the note (v3) before V0's brief: `tasks/0597/r1/FOR-0598.md`.
- **For the lead – 0571:** `tasks/0597/shore/INTERFACE-0571.md` (heights on tiles ≤ 2 m near the shore, the sea's own
  still level, the shore band and its offshore edge, a wetness input on the ground's material, a change stamp per tile).
- **For the lead – 0403 / 0578 / 0405:** 0403's brief needs no change (two wishes: roll damping from the sea, keep piece
  D's wake band small – A2 replaces it); 0578's outline must follow each vessel's own place and heading (B4); the sea's
  `near` from the farthest floating model (B4); a surf zone is wider than 0405's 60 m ring (E2).
- Floaters' wave drift (container 2 × too fast, pallet too slow) – piece D3.
- The wake: thrusters pushing sideways on DP, a fast boat's spray, more than two passages over one place, High sea
  detail with the round 2 material – pieces A3 / A4.
- Shore: no diffraction behind an island, no Cycles picture yet, rows along the shore.
- Travelling: roll damping growing with speed (needs a source), the far-vessel rule (the owner's choice 4).
- The kinds' side-thrust numbers are low as DP limits (0.7–1.0 kn of beam current).
- Round 2 replaces today's wake look – fine before the baseline; new saved data is choices only (the vessel list, a
  floater's mark, the trail slider, the under-water ticks); maps and keys are derived.
- Runs: none (findings only; every push `tasks/`-only).
