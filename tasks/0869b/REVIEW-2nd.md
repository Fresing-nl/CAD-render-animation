# Review of task 0869b – A look into the ground (second AI, GPT-6, 28 Dec 2026)

**Verdict:** faults – a follow-up task is needed

## Faults (most serious first)

I reproduced these in Blender 5.2.3 with the app test's flat terrain and a single visible model part. I used a straight line from (−10, 0) to (10, 0), seen from the right, a 4 m opening centred at zero, a typed 0.4 m wide slot and the depth line at 50%.

1. **A shallow cable can read too deep.** `fresing_render/blender/ground_cut_marks.py:52–64` starts the downward ray 5 cm below ground. Select a closed rectangular part spanning x = −1 to 1 m, centred on the slot, top 2 cm below ground, bottom 42 cm below. The ray starts inside. The evaluated dimension runs to **42 cm**, the underside. The deep cable in `tests/test_ground_cut_app.py:256–281` never crosses that 5 cm threshold.
2. **“Behind everything” can leave a buried part behind the wall.** `blender/ground_cut.py:186–197,315–333,394–400` checks only vertices within reach. Use a straight box from x = −8 to 8 m, y = 0.7 to 0.9 m, z = −1.2 to −1 m, vertices at its ends only. It crosses the opening. The search found nothing, the wall stayed 0.28 m behind centre and the selected depth line had zero vertices. Shortening the box to x = ±1 m gave the correct 0.98 m setback and the line appeared.
3. **Changing the opening can keep the old result.** With the long box, select “The whole way”. Still 0.28 m and no line. Switch “Cut the ground open” off and back on without changing anything else. Now 0.98 m and the line appears. `blender/ground_cut_settings.py:78` only redraws, but `ground_cut.py:318–325,696–705` needs the new opening to decide how far to search.

## Smaller points

- The scale honours the project's distance unit, including feet, beyond the requested metres (`ground_cut_marks.py:243–254`). The panel and guide carry the illustration warning.
- The example, generated model and pictures show the invented trencher. I found no private equipment.

## Done when, line by line

1. Line, drive, offset, travelling window and animated opening are present. Changing the window has fault 3.
2. One to five named layers, grain, colours, mixed soil and groundwater are present.
3. Automatic clearance fails in case 2. A typed distance is available.
4. Scale, labels and moving depth line are present. Cases 1 and 2 affect the reading.
5. The typed slot works on still terrain without live sand. I used it above.
6. Beach and underwater stills show the shared cut. The report compares Cycles and EEVEE geometry and records a queue comparison. The queue test compares the final picture and checks that the opening changed.
- I inspected the three stills and round-two comparisons. I checked all 126 frames of the 5.04 s land clip. The cut opens smoothly and the dimension follows the cable. The report records owner approval of the pictures and a green full run. Tour and guide are present. The six grounds, four styles, folded controls and saved styles match the owner's second round.

## What I could not check (and why)

Reviewed main at a20266d8c, including 693af772c, 47013fa38 and 1a7739d46. All 67 ground cut, marks, app and style tests passed. I did not repeat the queue or two-engine renders or confirm separate owner approval of the clip. The land clip cannot show waterline flicker. This machine runs Linux without the owner's graphics card.
