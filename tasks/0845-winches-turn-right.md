# 0845 – Winches and wheels turn right (0845a, b)

**Started by:** lead, 22 Dec 2026, from 0830c's report (`tasks/0830-a-customers-film.md`, rows 1 – 3). Wrong results nobody sees on the screen, in the kind of film the owner makes now.
**Private vessel:** no. Test on `test_lay`, `test_spool`, `test_paths_a` and 0830c's invented workboat (`tasks/0830/c/make_customer_step.py`).
**0830c's other fixes (C3 – C7):** later briefs; C6 waits for the owner's answer on the ship's draught.

| Part | Title | Starts |
| --- | --- | --- |
| **a** | Wheels turn right on a moving ship | done, waits for the merge train |
| **b** | The whole winch turns, not only its wire | after a and 0532g (same file `paths.py`) |

**Both:** measure angles, do not trust the eye · a test that failed before · an animation built before says once that it should be built again, when its wheels were wrong · one green `[full run]`, `changes/<part>.md`, report, queued.

---

# 0845a – Wheels turn right on a moving ship

**Who:** worker · **Model:** Opus · effort High (wrong result, hard to see) · **Status:** done, waits for the merge train · **Branch:** `claude/peaceful-dijkstra-hqdaxs`
**Area:** `blender/paths_rollers.py`, the comparison of places at Build, tests, a PC check line. `paths.py` only when the cause is there: 0532g works in it, so keep that change small and name it in the report

1. **The fault:** with Move with the sea on, Build turns drums, sheaves and rollers too little and not back. Load up 1.5 m and down: drum −253° instead of −330°, at the end +61° instead of 0°. On `test_lay`, 2.0 m paid out: 1146° without, about 700 – 750° with. Repeat: `tasks/0830/c/repeat_vessel_turns.py`.
2. **Where to look:** `after_bake` / `touching` find the wheel touched in 67 % of the frames instead of all. Wheel and cable seem to be compared at slightly different places while the ship moves: compare them in the ship's own frame.
3. **Done when** every wheel's angle is the same with and without vessel motion within 0.1° at every frame, back to its start; at 30, 50 and 100 %; lay line, hoist, drum, carousel, swivel sheave, and a track beside the cable.
4. A wheel that really is not touched part of the time still stands still then.
5. Look for the same fault in other followers: level wind, loading arm, tracks, hoses, tipping wires, a crane's hoist rope. List what was checked.

## Report – 0845a (22 Dec 2026)

**Result: every wheel turns the same on a moving ship as on a still one, at most 0.002° apart at every frame, and comes back
to its start.** Measured on the web machine (4 cores, Blender as a module), at 30, 50 and 100 % strength. Not tried on
Windows by hand.

**The cause.** A cable drawn in the app stands in the world; the wheels ride on the ship. No joint lies between them, so Build
took them as one body and held the wheels where CAD put them: up to 9 cm beside the cable. Now Build reads the ship's place in
the same pass through the frames and compares in the ship's own frame.

| Scene (10 s) | Before, 100 % | Now, 30 / 50 / 100 % |
| --- | --- | --- |
| Lay line, 2.0 m paid out | rollers up to 445° short (701 of 1146°) | 0.000° |
| … with its four tracks | not measured apart | 0.000°, links and pads 0.00 mm |
| Hoist (0830c's workboat), load 1.5 m up and down | wheels wrong also without the sea, see below; up to 8.1° more with it | 0.000°; 345 – 351° at the top, 0° at the end |
| Wire between two parts that stand | wire up to 115 mm beside the ship | 0.00 mm |
| Drum with level wind, carousel with arm; sheaves of `test_paths_a`; swivel sheave; tracks (`test_tracks`) | right already | 0.000° |

**Found on the way, repaired, because the hoist could not be right without it: also on a still ship.** A wire clicked from the drum to the
load was read from the load. Its wheels then turned the wrong way in the view (rims ran out as the load went up) and stood at
0° after a Build. Now a drawn cable is read from the first click, and Build no longer takes the winch's payout off twice. A
wire already in a project keeps its direction until it is drawn again; its wheels do turn after a Build now.

**Also:** the sea switched on or changed after a Build now moves drawn wires too. A project built before says once on opening
that it should be built again, only when a wheel of it was wrong (the panel then reads "Built · changed").

**Other followers, checked at 50 and 100 %:**
- Level wind, loading arm, carousel, tracks and belts, drag chains: right (0.000°, at most 0.02 mm).
- Hoses: joints right; a hanging hose lies up to 5 mm elsewhere at 100 %, 3 mm at 50 %: it goes with the tilt, as it hangs plumb.
- A sea cable's protection pieces: up to 7 mm at 100 %, 4 mm at 50 %, taken as the same cause.
- A crane's hoist rope and drum (AT-40): right, at most 0.14 mm.
- Wires a winch keeps tight on a tilting frame (`test_moving`, stands for the tipping wires; the app has none of its own): right.
- `test_moving`'s let-go sheave: 6.5° apart, only in 8 frames just after the let-go near the seabed. Same before this task. I take it as
  real: the ship's heave changes how the cable lands. Not proved further.
- A wheel the cable reaches only part of the time (`test_later`): stands still while not reached, same angles on both ships.

**`paths.py` (0532g works in it), six small places:** `_can_move`, `read_cad` (`starts=`) with its call in `draw_cable`,
`_read_hook` + `_bake_steps` (the ship's place read along), `motion_changed` + new `needs_motion`, `_check_opened`, new `_start_was`
(a drawn cable laid again keeps its start). The rest is in
`paths_rollers.py`, `vessel_motion.ride` and `rebake.py`. No new saved field: the "rule" number lies in the text a wheel's coupling is
kept in.

**Tests:** `tests/test_paths_at_sea_0845.py` (7; all fail on the old code), one check in `test_paths_free_end.py` corrected (it took the start
post for the free end), PC check line `cables.wheels_at_sea`,
`tasks/0845/vessel_compare.py` = the measurements above, `tasks/0830/c/repeat_vessel_turns.py` now gives 1146° three times.

**Left open:** a drawn cable set to "Stays as drawn" does not go along with the ship (as before). 0845b: a wire off the drum's
underside now winds the right way too when drawn from the drum.

**Model:** Opus · effort High, right for this. No subagent; the second AI's review after the merge is the independent check.
**GitHub runs:** two full ones. The first (51191767129) was red twice: my new test file left the app registered for the next file (repaired), and
`crashstart` (task 0821's real-app test) failed at random. **For the lead:** the same `crashstart` checks were red in four other runs today, two of
them the merge train's (51164446509, 51187509425): it needs a look. The second (51194261856) is green, 172 jobs.

---

# 0845b – The whole winch turns

**Who:** worker · **Model:** Opus · effort High · **Status:** running (23 Dec) · **Branch:** `claude/peaceful-galileo-ewc0f8`
**Area:** `blender/spool.py`, `ops_spool.py`, `paths.py` (`draw_cable`), tests, guide section Drums and carousels

1. **A winch whose wire is a part of its own:** draw a route from that wire and drum, flanges and wire turn as one. The app finds the drum under the wire by the shared axis; when unsure it shows what it means to turn and asks.
2. The joint moves what really turns: not the frame, motor or bearings. A drum that already has a joint keeps it.
3. **Add drum afterwards** gives one angle, not two (85° and 70° today), and a wire off the underside turns the right way.
4. When it fails, everything is as before: today it stops with a program error and leaves the winch without a joint. Repeat: `tasks/0830/c/repeat_add_drum.py`; the last case needs a finished project, make one.
5. The note "its layers could not be set up … click the drum's barrel" names something that can be done: the barrel lies under the wire.
