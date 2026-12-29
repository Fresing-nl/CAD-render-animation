# 0998e – Ground, sea and film · 29 Dec 2026

**Verdict – faults need follow-up.** Reviewed main `c9bbabd79` on Linux, including 0920 (0.2.725). Paths start in `fresing_render/`.

## Faults

1. **0946 – entering identical capacities clears a chart's own SAMPLE flag.** In `tests/test_lifting_0946.py:71–92` use `dict(BOOM, sample=True)` inside an otherwise ordinary mobile crane. Write and reread it, fill the template with the original 10 and 9 t, call `make.enter_chart`, then read again. The chart went from sample true to false. The app said “The SAMPLE mark is off: the charts are your own now.” The hook flag and 9.8 m/s survived. `core/lifting_library.py:1213–1238` carries only those two settings, and `blender/ops_lifting_make.py:405–407` clears the item mark. The chart flag feeds the readout and sheet (`core/lifting_reach.py:1442`, `blender/lifting_plan.py:686`). This is a valid file marked on the individual chart. I checked the saved flag, not a rendered sheet.
