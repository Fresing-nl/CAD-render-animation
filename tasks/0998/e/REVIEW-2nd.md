# 0998e – Ground, sea and film · 29 Dec 2026

**Verdict – faults need follow-up.** Reviewed main `c9bbabd79` on Linux, including 0920 (0.2.725). Paths start in `fresing_render/`.

## Faults

1. **0946 – entering identical capacities clears a chart's own SAMPLE flag.** In `tests/test_lifting_0946.py:71–92` use `dict(BOOM, sample=True)` inside an otherwise ordinary mobile crane. Write and reread it, fill the template with the original 10 and 9 t, call `make.enter_chart`, then read again. The chart went from sample true to false. The app said “The SAMPLE mark is off: the charts are your own now.” The hook flag and 9.8 m/s survived. `core/lifting_library.py:1213–1238` carries only those two settings, and `blender/ops_lifting_make.py:405–407` clears the item mark. The chart flag feeds the readout and sheet (`core/lifting_reach.py:1442`, `blender/lifting_plan.py:686`). This is a valid file marked on the individual chart. I checked the saved flag, not a rendered sheet.

2. **0852m × 0920 – the set-down check misses a four-metre slot under the load.** Use `blade(slot_hold=30.)` in `tests/test_slot_app.py:22–62`. Add a 0.2 m cube as a part at (1, 0, 0.1) m, `lifting.new_load` and the test AT-40 at (1, 8, 0). Check the same standing pose before and after `dig(blade1, to=4., deep=4., step=.5)`. For `lifting_landing._look_at` use “put”, frame 100, pose [1,0,0,0,0,0,0] and the first `_look` as the previous reading. **No warning either time.** After digging, the highest of 100 scene rays on a 10 × 10 grid under the cube hit at −3.997 m. The checker returned zero gap within a micrometre, tips false. `blender/lifting_landing.py:95–104,119,610–622` starts with the crane's ground at zero and ignores discrepancies below it when checking an existing pose. This exercises the actual end check with a supplied pose, without building a lift film.

3. **0934 – the dust stays by the previous camera position.** In Blender use `soil_air.Dust` with the two dry sand sources from `tests/test_soil_look.py:189–195`, second at (32, 0), 50% dust, shift 0.05 m. Call `draw` at render detail, k = 0, camera at (0, 0, 3). Move it to (32, 0, 3), update the view layer and draw k = 0 again. The 96-cell block still started at x = −0.57 m, ending before x = 25. Draw 1 then 0 and it starts at +7.23 m, covering the second source. `blender/soil_air.py:185–194` reuses the block before reading the camera, which determines which source fits. Measured the volume in Blender, without rendering pixels.

## Checks and limits

- 397 tests passed for wet sand (0842c), landing on uneven ground (0852m), the parts guide including bolts and pipe (0859j), wading and soil effects (0934), charts and backup restore (0946), and slots (0920). Another 19 passed for slot films and the shoreline.
- 25 more passed for guide search (0947) and offline access, name clashes and incomplete packs (0943). I also checked the queue restart instructions against `blender/ops_queue_pc.py:59` and the floating limits against `blender/float_wet.py:214–216` and `blender/floaters.py:44`.
- Linux CPU, Blender 5.2.3 through Python, public examples only. No private material seen in the changes inspected. No Windows, GPU, full suite, finished film or printed sheet checked.
- Second AI, Codex (GPT-6). Brief assigns GPT-6.3 Astra · High. Exact picker and effort unavailable. High suited the chart and landing checks.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Keep the chart's SAMPLE mark when the capacities are unchanged | core/lifting_library.py, blender/ops_lifting_make.py, tests/test_lifting_0946.py | M |
| Check actual support below the crane's ground level at set-down | blender/lifting_landing.py, tests/test_slot_app.py | M |
| Redraw dust when the camera moves on the same frame | blender/soil_air.py, tests/test_soil_look.py | S |
