# 1007a – Seven finished tasks, second review · 30 Dec 2026

**Hold reliance on 0858e's green Chart at sea and 0890d’s partly filled spherical tanks.** The submitted tip 16ac832ad has already landed. Paths below start at `fresing_render/` unless stated.

## Faults

**1. In the app, Calm can give two green rows for an overload.** Repeat with Blender 5.2.3, `tests/sea_winch_scenes.py:35–49` on_deck("CALM"), `tests/ship_rows_scenes.py:24–42` box_on(mass=0.9), pedestal crane, Waves Hs 1.00 m, winch Off, dynamic factor 1.50. Force the live rows as in `tests/test_lifting_ship_rows.py:21–23`. Crane use and Chart at sea both green. Enter **1.03 m** and Crane use turns **red** while Chart at sea stays **green**. At 1.50 both are red. I exported the 1.03 case with lifting_plan.write_pdf (with_picture=False) and read the PDF text. **“Crane use red 103 %” and “Chart at sea green 74 %” appear on the same plan.**

- Scene Hs = 4√(Σ amplitude²/2) = 1.027638 m. Radius 10.24606 m goes to 11 m. The public crane's next higher column is Hs 1.5 m, capacity 1,000 kg. Gross 900 × 1.00 + 33.47 rigging + 100 block = 1,033.47 kg, **103.35%**. The app rounds Hs down to the 1 m column, 1,400 kg, **73.82%** under the 75% green limit. Calling chart_at_sea with the scene Hs gives red. No second dynamic factor belongs on a sea chart (HSG221 §§25,79 as cited at `core/lifting.py:1154–1158`). The next higher rule is the app's, `tasks/0858/SHIP-API.md:57`, `core/lifting.py:529–549`.
- `blender/lifting_ship_rows.py:37,143–145,301–308,619–630` lets 5 cm count as equal, even across a capacity step. The earlier independent test subtracts the same 5 cm at `tests/test_lifting_ship_rows_independent.py:160`. One decimal hides the difference on the sheet.

**2. The path can say 71.7% green where the full search says 107.5% red.** `core/lifting_ship_path.py:456–461,471–501` checks 3,000 poses and fills gaps only around the three worst samples per row. The next chart row can start inside another gap. `blender/lifting_ship_rows.py:837–848,860–867` passes that colour on, even for an incomplete search.

Repeat at the solver boundary with `tests/test_lifting_ship.py:16–40`'s lift, winch Off, load 8,200 kg, fixed level deck (20 samples 0.04 s apart, moves false). Use poses i = 0…3000, frame i+1, keep both ends. Tip 19 m high, bearing 0.0004i radians from the foot, radius in metres
`13.99 + .00999 exp(−((i−900)/80)²) + .0101 exp(−((i−1500)/8)²)`.
Run `SP.run(SP.worst(...))` with the default and then most=3001. Default skips only frame 1501, chooses 901 at 13.99999 m. All poses find 14.00010 m at 1501. The 1.5 m chart steps from 12 to 8 t there. Gross is 8.2 + 0.1 + 0.3 = 8.6 t. This isolates the selection rule with synthetic poses, without a Blender film.

**3. 0890d accepts a gas carrier below its own stability minimum.** Use `tests/test_ship_goods.py:21–23` with `lay("gas_carrier", length=290, beam=51.8, depth=30, draught=11.4, deck_kind="balls", deck_tanks=4, deck_across=46.8, deck_inside="lpg")`. Both spec.problems and layout.clashes give []. Figures show metacentric height (GM) **+0.42 m** and a **57.2 s** roll period. Correcting only the height of the liquid gives **−0.26 m**, below the app's +0.15 m minimum. The user gets a period for a model the app should flag.

- `core/boats/ship_parts/cargo_tanks.py:466–471` and `core/boats/ship_goods.py:20–26,40–43` start with a sphere, radius R = 22.6 m, 27,077.09 t full. At 21,608.93 t per tank the code scales the height of its centre like a rectangular hold, giving 0.7980523 × R = 18.0360 m above the bottom.
- At height z above the bottom a horizontal slice has area πz(2R − z). Solve πh²(R − h/3) = 21,608.93 / 0.56 for fill depth h = 32.1497 m. Divide the first moment by volume to get h(2R/3 − h/4)/(R − h/3) = 19.0171 m. I also summed 200,000 horizontal slices per tank. Across four tanks the ship's centre rises 4 × 21,608.93 × 0.98107 / 124,308.09 = 0.68217 m. GM = 0.42111 − 0.68217. Same sign reversal at depths 30.1 and 30.2 m. See `core/boats/ship_space.py:747–764,775–781,799` and `core/vessel_kinds.py:115–120`. This holds ballast and hull fixed, within the app's simplified model.

**4. The sheet adds the hook block back in its explanation.** Repeat 1 at 1.03 m, supplying copies of the test charts with includes_hook_block=True via lifting.charts_of. Export again. The PDF correctly charges 0.93 t against the picked chart, but “How it came about” says “0.90 t load + 0.03 t rigging + 0.10 t hook block”. The reader gets 1.03 t. The physical block still hangs. Only the comparison with this chart excludes it. `core/lifting.py:567–575` observes the flag, `core/lifting_ship_path.py:560–566` always prints a plus, `blender/lifting_ship_rows.py:950–954` passes that to the table. This is separate from the column error.

**5. 0890d counts a low ore load and draws a high one.** Repeat `tests/test_ship_cargo.py:43–52`'s ship("bulk_carrier", length 200, deck_cover open, deck_inside ore, Near). The 0976d mass fault is fixed. Before ballast I get 14,157 / 58,783 / 66,790 t and 9.8 / 11.6 / 8.3 s roll for empty / grain / ore. But read the five entries in layout.goods and the joined HEAP vertices. Each floor is −11.093 m, centre −8.113 m. The rectangular fill used by the sum has its top at twice centre minus floor = **−5.133 m**. The lowest vertex of the drawn ore is **+0.334 m**, the highest +6.907 m, relative to still water. Even the lowest is 5.47 m above the fill level.

`core/boats/ship_space.py:775–781` and `ship_goods.py:20–26` lower the weight centre as the available tonnage runs out. `core/boats/ship_parts/cargo_hatches.py:45–46,107–118,184–187` draws a separate heap near the hatch to keep water out of sight. A viewer sees nearly full hatches on a ship whose roll uses a much lower load. This compares the app's two representations, not the stability of a real vessel.

**6. 0838c keeps a cross-current in the wash after it is switched off.** From `tests/test_wash_app.py:22–37,53–64` pick North Sea with current 0.5 m/s from 90°. Build Ahead 8 kn to Still (start 1 s, linear, 1 s, tail 3 s, 25 fps). Set Current to 0, scrub, save and reopen. At frames 25, 60 and 125, `fr_vw_wy` still reads −0.50, −1.20 and −2.50 m. The fourth point of stream 0 correctly moves from y = 10 to 3 m. With zero cross-flow and a straight course the transverse texture offset should stay zero. A fresh build with zero current gave 0.00 m at all three frames. In the edited film the foam pattern keeps sliding sideways inside a corrected stream.

`blender/vessel_work.py:352–362,409–424` remakes the keys on a current change but skips a channel that becomes constant. Its old curve survives because only `blender/animation.py:1699–1706` removes it on write. The shader adds that offset at `vessel_work.py:853–858`. The current test at `tests/test_wash_app.py:88–99` changes the setting before Build.

## Independent sums on the same lift

- **Swing and weight agree for the assumed motion.** From the 0.04 s deck transforms, form tip = origin + rotation × (25.987, 16.3461, 10.357) m. Difference twice, integrate the two horizontal pendulum equations by the trapezoidal rule with 2% damping, 600 s to settle and 600 s counted. Rotate the hanging vector back to the deck and resolve along and across the boom. Off/side 2.228°/1.202° against 2.229°/1.203° in the app. 2π√(8.10548/9.81) = 5.711 s, inside the warning band 0.75 × 7.0 to 1.25 × 14.6 s. C16 amber. Peak vertical acceleration 0.29183 m/s² gives ×1.02975 (about 1,064.2 kg equivalent), app ×1.02977. See `core/lifting_ship.py:440–462,497–506,815–830`. The entered 1.50 is the rigging allowance.
- **Heel from the lift is a declared exclusion**, `tasks/0858-cranes-on-ships.md:63–64`. For scale, take the same gross weight over the side at 16.3461 m from centre, previously centred, with no counterballast. Added moment 16.89 t·m. Using the small-angle balance in `core/boats/ship_space.py:766–771`, a hypothetical 500 t ship with loaded GM 1 m heels atan(16.89/500) = 1.94° towards the load. A steady 1.94° in the adverse direction could take 2.23° past 3°. This is a sensitivity example. The example crane does not establish those hull inputs. `blender/lifting_ship_rows.py:193–209,291–295,359–363` checks an existing tilt and uses prescribed waves. C12 green gives no assurance about that additional moment.

## Water together · 0862c, 0838c and 0949b

One Blender scene, 59 frames. Start with `tests/test_wash_app.py:22–37,53–64` at 8 kn. Make the detailed 120 × 90 m coast, slope 12, bars 0, plants off. Add the inland river as in `tests/test_wading_app.py:366–405`. Place the vessel at In water +27 m in y, at the new water level. Move two vertical cylinders (radius 0.4 m, height 6 m) +3 m in x from frame 1 to 26, both moving the water. Start one at world (−2, 122.68) m, 24 m aft of the first propeller in the wash and one in the river. Build a starboard DP step starting 1.2 s, duration 0.6 s, thrust 80%, tail 0.5 s. Prepare the water and jump 1 → 13 → 24 → 44 → 13.

- **Sea.** The stronger of wake and wash supplies the pale colour. Breaking water and whitecaps, wake white, then propeller white combine by maximum. Two half-white patches stay half white. Wash adds surface relief. Local moving foam mixes over that result, before the underwater and cut effects. See `blender/surroundings.py:2704–2726,2827–2873`, `blender/wading.py:137–157`, `blender/wading_look.py:20–67`. All three inputs were present on the same sea material. The hull fringe rides about 4 cm above the waves on separate geometry. Its holes show what is underneath. Spray has its own geometry too, so depth decides which covers which (`surroundings.py:2024,3474,3527`, `moving_water_look.py:229–349`).
- **Wet surfaces.** The river gets ripples, disturbed colour and foam. The band had 1,632 vertices. The sea pile carried wetness 1.0, which suppresses a duplicate band there (`blender/moving_water_look.py:188–213`, `blender/moving_water.py:989–994,1428–1432`). Fine drops across the scene numbered 0, 1,280, 1,776, 0, 1,280. Both water grids returned to frame 13 and the first wash point returned to (2, 122.68) m at strength 0.11821.
- **Wall seconds per picture** including writing PNG, after preparation, Cycles CPU at 384 × 216, four samples, no denoising, other checks sharing the machine. Sea close-up frames 12, 13, 14 took **11.42, 10.49, 10.76 s**. River view at 13 took **8.37 s** in that same scene. I could see the white streaks around the sea pile and the brown disturbance ahead of the river pile. These small, noisy frames only check overlap.

Reopening at 13 also put the wash source at world (22, 122.68) m, the propeller's exact x and y after the sea object's translation. In a wider view the white trails run from the stern past the pile. This frame took **33.43 s** at eight samples with denoising and heavier concurrent work.

## Throw-away train

Repeated each merge against its actual first parent from c2c40af20, compared the application tree to the train's result, then used the recorded resolution for the next step. In order, the second parents were

- 0862c e264218b3 → 0858e 16ac832ad → 0890d e9a070eeb → 0884m 2e2a1f983 → 0825b 5859fe575 → 0629e 31b4e1a5a → 0893d b3c0b25a9
- 0905d1 afdca9fc6 → 0891b cb9ba2170 → 0949b e58da5195 → 0838c 56c0e6f6d.

All seven tips had landed by 95f094048. Git needed decisions in TASKS.md, two tour dumps and tools/ci_times.json. No conflicting application file or difference under fresing_render. 0925 was sent back at .729. Its correction already contains .729, so forcing it into its earlier queue slot would bring those later changes forward. I merged ad7b57975 onto b6e93c8eb, then repeated with the newer 274e1ac83 on the same base. Both clean.

- **0858e × 0825b.** In `blender/lifting_rig.py:1075,1855` the heave-unit warning and wire material both survive. `blender/lifting_wrap.py:739–749,765,778` keeps the frame under the unit and the link materials. The held lift in fault 1 still counts its rigging. I also used `tests/test_gear_slings.py:124–137` with 2.5 m legs at 0.44 rad, all 30 wire, chain, web and round sizes, near and far. Took both bar radii from line 145's test, also interchanged upper and lower. Maximum vertex intrusion against the exact cylinders was 0.157 mm (web), under 1 mm. This supplements the mesh tests.
- **0862c × 0925.** The changed interface is the spray writer in `blender/moving_water.py`. The repaired test at `tests/test_ground_cut_slot.py:281–320` sends two drops through the real writer and inspects both the evaluated mesh and point cloud with the cut on and off. Both kinds disappeared only inside the cut. The revised node check passed too (709 nodes).

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Use the next covering wave column for C1 and C11, show its Hs and test either side | blender/lifting_ship_rows.py, tests/test_lifting_ship_rows_independent.py | S |
| Check every pose for chart steps and withhold green where a worst case is unproved | core/lifting_ship_path.py, blender/lifting_ship_rows.py, tests/test_lifting_ship_path.py | M |
| Use spherical liquid centroids for partly filled tanks and retest the GM limit | core/boats/ship_goods.py, core/boats/ship_parts/cargo_tanks.py, tests/test_ship_goods.py | M |
| Show the block as included when explaining a net chart | core/lifting_ship_path.py, tests/test_lifting_ship_rows_independent.py | S |
| Draw open holds from the counted fill and keep the sea outside the hull | core/boats/ship_space.py, ship_parts/cargo_hatches.py, tests/test_ship_goods.py | L |
| Clear obsolete wash curves on a current edit and compare with a fresh build after reopening | blender/vessel_work.py, tests/test_wash_app.py | S |
