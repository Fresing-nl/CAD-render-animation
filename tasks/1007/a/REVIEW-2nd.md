# 1007a – Seven finished tasks, second review · 30 Dec 2026

**Hold reliance on 0858e's green Chart at sea.** First finding on the submitted code (16ac832ad, also on main). Paths below start at `fresing_render/` unless stated.

## Faults

**1. The path can say 71.7% green where the full search says 107.5% red.** `core/lifting_ship_path.py:456–461,471–501` checks 3,000 poses and fills gaps only around the three worst samples per row. The next chart row can start inside another gap. `blender/lifting_ship_rows.py:837–848,860–867` passes that colour on, even for an incomplete search.

Repeat at the solver boundary with `tests/test_lifting_ship.py:16–40`'s lift, winch Off, load 8,200 kg, fixed level deck (20 samples 0.04 s apart, moves false). Use poses i = 0…3000, frame i+1, keep both ends. Tip 19 m high, bearing 0.0004i radians from the foot, radius in metres
`13.99 + .00999 exp(−((i−900)/80)²) + .0101 exp(−((i−1500)/8)²)`.
Run `SP.run(SP.worst(...))` with the default and then most=3001. Default skips only frame 1501, chooses 901 at 13.99999 m. All poses find 14.00010 m at 1501. The 1.5 m chart steps from 12 to 8 t there. Gross is 8.2 + 0.1 + 0.3 = 8.6 t. This isolates the selection rule with synthetic poses, without a Blender film.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Check every pose for chart steps and withhold green where a worst case is unproved | core/lifting_ship_path.py, blender/lifting_ship_rows.py, tests/test_lifting_ship_path.py | M |
