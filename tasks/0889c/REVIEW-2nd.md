# Review of task 0889c – It drives, steers, lifts and levels (second AI, GPT-6 Codex, 28 Dec 2026)

**Verdict:** faults – a follow-up task is needed

## Faults (most serious first)

- `core/heavy_drive.py:456–490`, `blender/transporter.py:841–848,1055–1063` – two transporters swap ends under a long load in reverse. Put two four-line machines 10 m apart in line, the second following the first, with one box resting on both. Reverse straight for 20 m. The rear one starts at −10 m and finishes at −10 m while the leader goes from 0 to −20 m. They pass through each other and the box turns 180° without a warning. The search for the rear position runs out of path behind the start, then takes a point ahead.
- `core/heavy_bed.py:174–176,201–213`, `blender/transporter.py:860–870` – **May lean 0°** still let that box tilt 2.86° without a warning. Drive the same pair forward 33 m, up a ramp rising 1.2 m from x = 5 to 17 m, then flat. Each bed stayed horizontal but the front stood 0.50 m higher. Each clamps its own height after the shared calculation. Neither reports running out of stroke and the rigid load cuts into the beds.
- `blender/transporter.py:1088–1106` – Takes the load checks the gap once and follows the rise at the middle. Start a four-line bed at 1.30 m with a flat 4 × 2 m box centred over it at 1.45 m. Set Bed to 1.60 m and Front up to 3° together. I measured 51 mm of bed inside the box at the end, with no warning. At 0° the gap was zero.
- `core/heavy_drive.py:125,180`, `core/drive_plan.py:199,267–269` – each piece gets the next piece’s number. Plan two consecutive 10 m straights at 25 fps and 0.7 m/s. All 949 frames belong to the second piece and both start times are zero. A reader of the track cannot find the first piece.

## Smaller points

- `blender/transporter.py:1076–1083,1126–1133` – all listed objects travel as one. Add a box on the bed and a separate one 40 m away. A 10 m drive moved both 10 m. There is no warning about the second selection.
- The guide promises a slower drive with a load (line 61). New drives use 0.7 m/s and the model gets no load information. The panel gives estimated total capacity and the disclaimer, but no estimate per line.
- The task also restored a timeline preference in an unrelated UI test. I found no private equipment or client material in the changes or guide pictures.

## Done when, line by line

The shared 0889 brief gives four requirements and an independent check. All 78 tests in `test_heavy_drive`, `test_transporter` and `test_transporter_break` passed on Linux with Blender 5.2.3 as a Python module at `f3c8f7579`.

1. The steering programs, turn on the spot and waits passed. Paired reversing fails above.
2. Bed height, lean, ground sampling, stroke messages and the soil lookup are present. Two beds can exceed the allowed load tilt.
3. The ready sequences use ordinary Drive and Bed steps. The yard, corner, set-down and ramp with a settling barge passed.
4. The moving joint and hoses passed. Combined tilt and pickup fail above.
5. The independent random paths passed. On six extra runs over uneven ground, one per steering program, the largest measured wheel error was 0.024° or less and the single bed stayed level.

## What I could not check (and why)

The report says the clip was sent separately. I could not judge that clip or the owner’s approval. I did not exercise a live soil simulation, a moving ship in waves, a separate cable example, Windows or a GPU.
