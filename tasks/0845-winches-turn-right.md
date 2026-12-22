# 0845 – Winches and wheels turn right (0845a, b)

**Started by:** lead, 22 Dec 2026, from 0830c's report (`tasks/0830-a-customers-film.md`, rows 1 – 3). Wrong results nobody sees on the screen, in the kind of film the owner makes now.
**Private vessel:** no. Test on `test_lay`, `test_spool`, `test_paths_a` and 0830c's invented workboat (`tasks/0830/c/make_customer_step.py`).
**0830c's other fixes (C3 – C7):** later briefs; C6 waits for the owner's answer on the ship's draught.

| Part | Title | Starts |
| --- | --- | --- |
| **a** | Wheels turn right on a moving ship | **now** |
| **b** | The whole winch turns, not only its wire | after a and 0532g (same file `paths.py`) |

**Both:** measure angles, do not trust the eye · a test that failed before · an animation built before says once that it should be built again, when its wheels were wrong · one green `[full run]`, `changes/<part>.md`, report, queued.

---

# 0845a – Wheels turn right on a moving ship

**Who:** worker · **Model:** Opus · effort High (wrong result, hard to see) · **Status:** open – **can start** · **Branch:** the session's
**Area:** `blender/paths_rollers.py`, the comparison of places at Build, tests, a PC check line. `paths.py` only when the cause is there: 0532g works in it, so keep that change small and name it in the report

1. **The fault:** with Move with the sea on, Build turns drums, sheaves and rollers too little and not back. Load up 1.5 m and down: drum −253° instead of −330°, at the end +61° instead of 0°. On `test_lay`, 2.0 m paid out: 1146° without, about 700 – 750° with. Repeat: `tasks/0830/c/repeat_vessel_turns.py`.
2. **Where to look:** `after_bake` / `touching` find the wheel touched in 67 % of the frames instead of all. Wheel and cable seem to be compared at slightly different places while the ship moves: compare them in the ship's own frame.
3. **Done when** every wheel's angle is the same with and without vessel motion within 0.1° at every frame, back to its start; at 30, 50 and 100 %; lay line, hoist, drum, carousel, swivel sheave, and a track beside the cable.
4. A wheel that really is not touched part of the time still stands still then.
5. Look for the same fault in other followers: level wind, loading arm, tracks, hoses, tipping wires, a crane's hoist rope. List what was checked.

---

# 0845b – The whole winch turns

**Who:** worker · **Model:** Opus · effort High · **Status:** open – waits: 0845a, 0532g · **Branch:** the session's
**Area:** `blender/spool.py`, `ops_spool.py`, `paths.py` (`draw_cable`), tests, guide section Drums and carousels

1. **A winch whose wire is a part of its own:** draw a route from that wire and drum, flanges and wire turn as one. The app finds the drum under the wire by the shared axis; when unsure it shows what it means to turn and asks.
2. The joint moves what really turns: not the frame, motor or bearings. A drum that already has a joint keeps it.
3. **Add drum afterwards** gives one angle, not two (85° and 70° today), and a wire off the underside turns the right way.
4. When it fails, everything is as before: today it stops with a program error and leaves the winch without a joint. Repeat: `tasks/0830/c/repeat_add_drum.py`; the last case needs a finished project, make one.
5. The note "its layers could not be set up … click the drum's barrel" names something that can be done: the barrel lies under the wire.
