# 0597 – Study: vessels on the sea round 2 – on today's sea, 0396's hand-over, the wake round 2 (findings only)

**Who:** worker · **Status:** running (10 Dec) · **Branch:** `claude/stoic-mendel-yw08un`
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

- [ ] report + pick page as above; round 1 re-checked on today's sea; the wake round 2 shown today vs new; what was
      measured vs. expected said plainly (machine named; nothing on a graphics card unless measured on the owner's PC)
- [ ] the vessel side of the shared drive / path tool written against 0598's note (or 0312's list, said so)
- [ ] TASKS.md: this row "done – findings" / "waits for the owner's picks"; pushed to `main` (`tasks/`-only, `[skip ci]`)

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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
