# Review of task 0874 – Into the sea (second AI, GPT-6, 28 Dec 2026)

**Verdict:** faults – a follow-up task is needed

## Faults (most serious first)

- `fresing_render/core/wading.py:410–443` – A short dip can give “no wave reaches it” when a wave does. The search only fills in gaps immediately before a hit at one of 24 stops. I used the Beaufort 4 sea from `tests/test_wading.py:164`, level 0, one minute, a level machine every 0.5 m from 0 to 115 m, bed at −5.4 m with a triangular dip to −6.25 m at 52.5 m between 50 and 55 m. The machine follows the bed, deck 6.4 m up, nine points at x and y offsets −1, 0, 1 m. Default stops gave no hit. Changing only to 231 stops gave first contact at **51 m**. Both found 0.15 m clearance. The existing steady slope test misses this.
- `fresing_render/core/wading.py:357–372` and `fresing_render/blender/wading_look.py:125–137` – The wet mark changes ends when a part turns over out of water. I dipped a 2 m cube centred at zero in water at −0.5 m, then lifted it clear and rolled it 180° about X. After 0.1 s the wet strength was still 0.9993. The edge went from −0.440 to −0.441 m along **current** up. The shader therefore wets the former top and dries the dipped face at once. A turning track link can show this.

## Smaller points

- `core/wading.py:456–463` drops the first contact distance if the deck later goes under. The 10 m test only asks for “under water”.
- The reported extra change in `surroundings.py` exceeds the one-line allowance. It prevents a second foam ring. The model has a generic generator in `tools/make_test_wading.py`. I found no private equipment in the task changes.

## Done when, line by line

1. Tracks follow the original submerged ground. The app test checks four positions starting in water. Following an already dug rut remains open.
2. The sea itself moves around parts. The tests check displacement and a near-zero edge.
3. The tool lowers the bed under water. The cloud was explicitly allowed to wait for 0861c. I could not verify the sand colour transition from the bed heights.
4. Wetness, drying and optional sand are present, with the rotation fault above.
5. The 2, 6 and 10 m cases and the shapes-only warning are present. First contact is unreliable.
6. Cut-away implemented. The report records all three camera heights.
7. Jump and replay are compared. `tests/test_wading_app.py:246–266` compares two reopens on the same machine. Both could agree and differ from the original build.
- The report records the invented 20 s film, web timings, owner approval and green full run. Queue and landing are in history (8d154d5fc, 262770b1e, d25095b99).

## What I could not check (and why)

Checked main at 182f5024b including fb1df9c8d. All 14 core and 16 Blender 5.2.3 app tests passed. No original 20 s clip in the task folder, second PC, Windows or GPU here. I did not run the render queue or independently verify every surf manoeuvre or the CI result.
