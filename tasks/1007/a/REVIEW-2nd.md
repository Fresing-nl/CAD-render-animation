# 1007a – Seven finished tasks, second review · 30 Dec 2026

**Hold reliance on 0858e's green Chart at sea.** The submitted tip 16ac832ad has already landed. Paths below start at `fresing_render/` unless stated.

## Faults

**1. In the app, Calm can give two green rows for an overload.** Repeat with Blender 5.2.3, `tests/sea_winch_scenes.py:35–49` on_deck("CALM"), `tests/ship_rows_scenes.py:24–42` box_on(mass=0.9), pedestal crane, Waves Hs 1.00 m, winch Off, dynamic factor 1.50. Force the live rows as in `tests/test_lifting_ship_rows.py:21–23`. Crane use and Chart at sea both green. Enter **1.03 m** and Crane use turns **red** while Chart at sea stays **green**. At 1.50 both are red. I exported the 1.03 case with lifting_plan.write_pdf (with_picture=False) and read the PDF text. **“Crane use red 103 %” and “Chart at sea green 74 %” appear on the same plan.**

- Scene Hs = 4√(Σ amplitude²/2) = 1.027638 m. Radius 10.24606 m goes to 11 m. The public crane's next higher column is Hs 1.5 m, capacity 1,000 kg. Gross 900 × 1.00 + 33.47 rigging + 100 block = 1,033.47 kg, **103.35%**. The app rounds Hs down to the 1 m column, 1,400 kg, **73.82%** under the 75% green limit. Calling chart_at_sea with the scene Hs gives red. No second dynamic factor belongs on a sea chart (HSG221 §§25,79 as cited at `core/lifting.py:1154–1158`). The next higher rule is the app's, `tasks/0858/SHIP-API.md:57`, `core/lifting.py:529–549`.
- `blender/lifting_ship_rows.py:37,143–145,301–308,619–630` lets 5 cm count as equal, even across a capacity step. The earlier independent test subtracts the same 5 cm at `tests/test_lifting_ship_rows_independent.py:160`. One decimal hides the difference on the sheet.

**2. The path can say 71.7% green where the full search says 107.5% red.** `core/lifting_ship_path.py:456–461,471–501` checks 3,000 poses and fills gaps only around the three worst samples per row. The next chart row can start inside another gap. `blender/lifting_ship_rows.py:837–848,860–867` passes that colour on, even for an incomplete search.

Repeat at the solver boundary with `tests/test_lifting_ship.py:16–40`'s lift, winch Off, load 8,200 kg, fixed level deck (20 samples 0.04 s apart, moves false). Use poses i = 0…3000, frame i+1, keep both ends. Tip 19 m high, bearing 0.0004i radians from the foot, radius in metres
`13.99 + .00999 exp(−((i−900)/80)²) + .0101 exp(−((i−1500)/8)²)`.
Run `SP.run(SP.worst(...))` with the default and then most=3001. Default skips only frame 1501, chooses 901 at 13.99999 m. All poses find 14.00010 m at 1501. The 1.5 m chart steps from 12 to 8 t there. Gross is 8.2 + 0.1 + 0.3 = 8.6 t. This isolates the selection rule with synthetic poses, without a Blender film.

**3. The sheet adds the hook block back in its explanation.** Repeat 1 at 1.03 m, supplying copies of the test charts with includes_hook_block=True via lifting.charts_of. Export again. The PDF correctly charges 0.93 t against the picked chart, but “How it came about” says “0.90 t load + 0.03 t rigging + 0.10 t hook block”. The reader gets 1.03 t. The physical block still hangs. Only the comparison with this chart excludes it. `core/lifting.py:567–575` observes the flag, `core/lifting_ship_path.py:560–566` always prints a plus, `blender/lifting_ship_rows.py:950–954` passes that to the table. This is separate from the column error.

**4. 0890d counts a low ore load and draws a high one.** Repeat `tests/test_ship_cargo.py:43–52`'s ship("bulk_carrier", length 200, deck_cover open, deck_inside ore, Near). The 0976d mass fault is fixed. Before ballast I get 14,157 / 58,783 / 66,790 t and 9.8 / 11.6 / 8.3 s roll for empty / grain / ore. But read the five entries in layout.goods and the joined HEAP vertices. Each floor is −11.093 m, centre −8.113 m. The rectangular fill used by the sum has its top at twice centre minus floor = **−5.133 m**. The lowest vertex of the drawn ore is **+0.334 m**, the highest +6.907 m, relative to still water. Even the lowest is 5.47 m above the fill level.

`core/boats/ship_space.py:775–781` and `ship_goods.py:20–26` lower the weight centre as the available tonnage runs out. `core/boats/ship_parts/cargo_hatches.py:45–46,107–118,184–187` draws a separate heap near the hatch to keep water out of sight. A viewer sees nearly full hatches on a ship whose roll uses a much lower load. This compares the app's two representations, not the stability of a real vessel.

## Independent sums on the same lift

- **Swing and weight agree for the assumed motion.** From the 0.04 s deck transforms, form tip = origin + rotation × (25.987, 16.3461, 10.357) m. Difference twice, integrate the two horizontal pendulum equations by the trapezoidal rule with 2% damping, 600 s to settle and 600 s counted. Rotate the hanging vector back to the deck and resolve along and across the boom. Off/side 2.228°/1.202° against 2.229°/1.203° in the app. 2π√(8.10548/9.81) = 5.711 s, inside the warning band 0.75 × 7.0 to 1.25 × 14.6 s. C16 amber. Peak vertical acceleration 0.29183 m/s² gives ×1.02975 (about 1,064.2 kg equivalent), app ×1.02977. See `core/lifting_ship.py:440–462,497–506,815–830`. The entered 1.50 is the rigging allowance.
- **Heel from the lift is a declared exclusion**, `tasks/0858-cranes-on-ships.md:63–64`. For scale, take the same gross weight over the side at 16.3461 m from centre, previously centred, with no counterballast. Added moment 16.89 t·m. Using the small-angle balance in `core/boats/ship_space.py:766–771`, a hypothetical 500 t ship with loaded GM 1 m heels atan(16.89/500) = 1.94° towards the load. A steady 1.94° in the adverse direction could take 2.23° past 3°. This is a sensitivity example. The example crane does not establish those hull inputs. `blender/lifting_ship_rows.py:193–209,291–295,359–363` checks an existing tilt and uses prescribed waves. C12 green gives no assurance about that additional moment.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Use the next covering wave column for C1 and C11, show its Hs and test either side | blender/lifting_ship_rows.py, tests/test_lifting_ship_rows_independent.py | S |
| Check every pose for chart steps and withhold green where a worst case is unproved | core/lifting_ship_path.py, blender/lifting_ship_rows.py, tests/test_lifting_ship_path.py | M |
| Show the block as included when explaining a net chart | core/lifting_ship_path.py, tests/test_lifting_ship_rows_independent.py | S |
| Draw open holds from the counted fill and keep the sea outside the hull | core/boats/ship_space.py, ship_parts/cargo_hatches.py, tests/test_ship_goods.py | L |
