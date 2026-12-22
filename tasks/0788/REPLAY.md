# 0788 – the runs of 11 – 21 Dec played again, with skipping

605 full and catch-up runs, in the order they ran. Per test it was worked out which pieces of code and which files it uses (recorded on
GitHub's machines with the prototype, run [50930147770](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/50930147770)); a test whose pieces were the same as in an earlier green run of any branch
keeps that result. The first 20 runs only fill the memory. A full run = 19.6 processor-hours (average GitHub processor).

| How careful | Hours left a run: half within · average · 9 of 10 within | Average share | Real reds found again · not |
| --- | --- | ---: | ---: |
| whole files | 18.9 · 15.0 · 19.5 | 76 % | 332 · 1 |
| only functions that really ran | 18.8 · 14.5 · 19.4 | 74 % | 332 · 1 |
| + a new entry in a list does not count | 18.5 · 12.5 · 19.3 | 64 % | 329 · 4 |
| + the app's start-up code counts only where the test leads to it | 5.8 · 8.6 · 18.7 | 44 % | 326 · 7 |
| + the short tests that read the app's lists always run | 6.4 · 9.1 · 18.7 | 46 % | 330 · 3 |
| **+ what the second attack found: `core/` and Blender's own calls count (recommended)** | **8.5 · 10.5 · 19.0** | **54 %** | **330 · 3** |
| + every start-up and load function counts for every test | 18.4 · 12.4 · 19.3 | 63 % | 331 · 2 |

With the recommended row: the first run of a branch 15.0 h (half of them within), later runs on the same branch 7.2 h, `main` 2.5 h.

| Day | Full runs | Hours without skipping | Hours with | Left |
| --- | ---: | ---: | ---: | ---: |
| 11 Dec | 81 | 1,535 | 921 | 60% |
| 12 Dec | 121 | 2,333 | 1,341 | 57% |
| 13 Dec | 37 | 719 | 257 | 36% |
| 14 Dec | 102 | 2,000 | 1,285 | 64% |
| 15 Dec | 112 | 2,227 | 1,229 | 55% |
| 16 Dec | 63 | 1,265 | 533 | 42% |
| 17 Dec | 3 | 61 | 26 | 43% |
| 21 Dec | 57 | 1,156 | 480 | 42% |

**Limits of this replay.** The record of what a test uses is from 22 Dec and stands for all eleven days; on the server every green test
renews its own. Tests that no longer exist or have no record (the demo's) are counted as always run. "Chance" and "real" were told apart by
re-runs on the same code and, where there was none, by reading what the test said.

# Every red result it would not have run again (125)

3 are real faults, 122 are not: the same code was green elsewhere, or the test measured the time or the date.

## Real faults – 3 red results

| Test | Check | Times red | Of those green on a re-run | Days | What it said (one of them) |
| --- | --- | ---: | ---: | --- | --- |
| `test_workspaces_small_points.py` | `test_animator_has_the_video_producers_tools` | 1 | 0 | 21 Dec | `AssertionError: ['animation.lift_shares']` |
| `real app: anim_bars` |  | 1 | 0 | 21 Dec | `2/24 passed (25 s)` |
| `real app: owngear` |  | 1 | 0 | 21 Dec | `31/32 passed (50 s)` |

## Speed limits – 61 red results

| Test | Check | Times red | Of those green on a re-run | Days | What it said (one of them) |
| --- | --- | ---: | ---: | --- | --- |
| `test_lifting_path_app.py` | `test_drag_is_no_slower_with_the_plan` | 31 | 24 | 11 – 15 Dec | `assert 0.4542267999966043 <= (0.05 * 9.006168950000415)` |
| `test_drum_side_0409_independent.py` | `test_wind_speed_ten_layers_twenty_turns` | 29 | 18 | 11 – 15 Dec | `[LEBUS] AssertionError: 1.5606669790000183` |
| `test_maker_workshop_visible.py` | `test_the_tours_workshop_round_the_mill` | 1 | 0 | 16 Dec | `assert (2.035893334999969 < 2.0)` |

## Chance – 53 red results

| Test | Check | Times red | Of those green on a re-run | Days | What it said (one of them) |
| --- | --- | ---: | ---: | --- | --- |
| `real app: switch` |  | 14 | 9 | 12 – 21 Dec | `21/23 passed (32 s)` |
| `real app: liftdrawing` |  | 14 | 7 | 13 – 15 Dec | `12/13 passed (76 s)` |
| `real app: lessoni` |  | 6 | 5 | 12 – 15 Dec | `32/38 passed (212 s)` |
| `real app: quiet` |  | 6 | 1 | 14 – 21 Dec | `146/148 passed (128 s)` |
| `real app: names` |  | 4 | 0 | 13 – 15 Dec | `16/19 passed (35 s)` |
| `real app: welds` |  | 2 | 2 | 11 – 15 Dec | `22/23 passed (36 s)` |
| `test_modes.py` | `test_switch_both_ways_puts_every_field_back` | 2 | 2 | 14 – 15 Dec | `assert 236.65229199997384 < 200` |
| `P:web3d.surroundings` |  | 2 | 2 | 16 – 21 Dec | `chromium without a window gave no answer: the browser did not finish in 45 s` |
| `real app: leadmotions` |  | 1 | 1 | 12 Dec | `26/28 passed (67 s)` |
| `real app: libraries` |  | 1 | 1 | 14 Dec | `45/48 passed (35 s)` |
| `test_step_kinds_0585g.py` | `test_the_dump_equals_the_one_made_on_main_before_the_move` | 1 | 0 | 15 Dec | `AssertionError: lay / Steps 0585g: Build differs` |

## Calendar date – 8 red results

| Test | Check | Times red | Of those green on a re-run | Days | What it said (one of them) |
| --- | --- | ---: | ---: | --- | --- |
| `test_toolbox_independent.py` | `test_a_second_window_started_later_does_not_take_or_kill_the_first_windows_job` | 4 | 0 | 21 Dec | `TypeError: 'NoneType' object is not subscriptable` |
| `test_toolbox.py` | `test_jobs_left_by_an_earlier_run` | 4 | 0 | 21 Dec | `FileNotFoundError: [Errno 2] No such file or directory: '/tmp/pytest-of-runner/pytest-0/test_jobs_left_by_an_e` |
