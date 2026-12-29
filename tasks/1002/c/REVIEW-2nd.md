# 1002c – The eight together (second AI, 29 Dec 2026)

**Verdict so far** – Hold 0905d1 for the cab check. All eight merge without a hand edit to code.

## Faults

1. **0905d1 accepts an incompatible locomotive cab.** In `fresing_render/core/vehicles/train_space.py:95,441–448,607–611`, the new `Layout.needs(radius=None)` replaces the method that checks module requirements. Building a layout now asks for a width and throws the answer away. In `core/vehicles/trains/cab_box.py:451` the upright cab still requires a long box.
   - With `core.vehicles.spec` as `S`, take `S.new("rail_loco", design="rail_diesel_hood")` and change `head` to `loco_cab`. The hood gives only `hood`. Both `S.why_not` and `S.problems` are clear, the change succeeds and `consist.Row(...).faults()` is empty. Same on `rail_shunter_three` and `rail_diesel_middle`. A builder can save a combination the old layout rejected. Passenger stock is still behind the scenes.

## Fix rows

| Title | Files under fresing_render unless named | Size |
| --- | --- | --- |
| Give the bend width and the module check separate names. Test both on the same layout | core/vehicles/train_space.py, core/vehicles/consist.py, tests/test_train_frame.py | S |

## What I put together

In a detached copy, combine main `495adace7` with train 0.2.727 `69d09a1b1`. Use the train's merge driver, task rows and shared lists. Take the six named in the waiting list in order, then the two outside it in brief order. Use branch tips including reports.

| Task | Tip |
| --- | --- |
| 0884m | `2e2a1f983` |
| 0985 | `f354deb69` |
| 0629e | `31b4e1a5a` |
| 0893d | `b3c0b25a9` |
| 0925 | `85d00c9c9` |
| 0905d1 | `afdca9fc6` |
| 0888d | `8abc1dea2` |
| 0855a | `3a21e4663` |
