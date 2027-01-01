# 1011b – Lifting together · 30 Dec 2026

1. **Do not land all as they stand.** The printed plan can still give a green sea chart for an overload.
2. 0657e is already in main. Send back the conflicting-unit case below.
3. 0986 can go first in queue order. Its only conflict here was in a report.
4. Send 0982 once, inside 0999a. 1016b follows them and needs both the shared spreader and the unequal legs.
5. 0999a waits for the sea chart to follow the gear pick and for Check to notice a support that changes shape. Retest both landing changes together.

## The plan prints a green sea chart beside a red overload

**Crane use red 104% and Chart at sea green 73%** in the same three-page PDF. Both refer to the same 1 t chart row. The sea height stays fixed throughout. This is separate from 1007a's wave-column problem.

1. In Blender 5.2.3 start `tests/sea_winch_scenes.py:35–49` on_deck("CALM"). Pedestal crane, winch Off, Waves Hs 1.5 m, dynamic factor 1.5. Turn over the deck to 180°, hoist 1,800 mm, main boom 40°, knuckle −45°, extension 1,000 mm. Put a 1.6 × 1 × 1 m box of 620 kg on deck at (1.90, −3.646, 0) m. Pick two points ±0.6 m from centre across its top. Use the two branches of `tests/test_gear_rating_0833a_app.py:65–72` with 3.25 t shackles, two 2 m grade 8 Ø10 chains from `tests/test_sling_steel.py`. Put on, Hang, Check the Hoist step as at `tests/test_lifting_0982.py:18–26`. Read the live checks. C1 and C11 both 72.88% green.
2. Include an intentionally heavy test row in that same table (grade 8 Ø60 mm, 112 t, within the accepted range). Pick that size on both legs with `fresing.gear_leg_set`. Leave the hook still. Read the live rows and export the plan before hanging again. The saved path correctly asks to Hang and Check again. C4 goes grey. **Live C11, the Now sheet and the PDF keep 728.8 kg**, even forcing the live read. The PDF warns about the old hang yet still prints green. I unpacked it and checked with `pdftotext -layout`. Clearing the two live caches alone turns C11 red at 104.11%.
3. Radius = 10.246 m, next 11 m at 1.5 m Hs gives 1,000 kg (`blender/deck_example.py:33–38,180–187`). No extra motion multiplier on a wave chart. Old 620 + 4 × 2.2 + 100 = 728.8 kg. New 620 + 4 × round(0.0223 × 60², 2) + 100 = **1,041.12 kg**. See `core/lifting_gear.py:38`, `core/sling_standard.py:669–688`. No shackle mass was entered.

`blender/lifting_path.py:95–106,272–297` sees the changed set. `blender/lifting_ship_rows.py:671–684,702–706` reuses the saved hang and a shorter key that lacks the current set and rigging mass. A forced read can return immediately on that key. The sheet falls back to those live rows at lifting_plan.py:733–744. A fresh calculation uses the new mass at lifting_ship_rows.py:292–299,374.

## A heavy chain on one crane can pass a tandem limit it exceeds

**Add this to 1016b.** The shared spreader below gives too much. With no spreader, the same split can also give one crane too little.

1. Use `tests/test_lifting_multi_sets.py:49–61,90–115,138–152`, straight_set on the two AT-100s. Beam 4.08 t, centred. West holds A on one 4.5 m Ø20 grade 8 company chain, 12.5 t. East holds B on one 4.5 m Ø14 wire, 2.12 t. Add the Ø20 chain row to the example table and use 0657e's stamp_row for both. Keep the fixture shackles, no entered mass. Set West's tandem limit to **16%** before Propose. Lift 1.5 m, travel 3 m in y, set down at 0.5 m. No proposal problems.
2. At 50% read West's TANDEM row from the exact played moment. It explicitly says **green**. The share bar gives the same use, 99.66%, with an overall amber status. The load is clear, the two nearly vertical hooks share 4,080 kg within 0.35 kg of half each. West at 11.665 m takes the 12 m chart row, 19,200 × 0.16 = **3,072 kg** allowed.
3. The eyes at ±4 m give 4,080 × 4 / 8 = 2,040 kg on each in the level case. Even that simple check gives West 3,080.50 kg. Using the small tilt as played, West's share in the solver is 2,039.652 kg. Add its 1,000 kg block and 4.5 × 9 = 40.50 kg chain. That gives **3,080.15 kg, 100.27%**. The wire weighs only 4.5 × round(0.004 × 14², 2) = 3.51 kg, all on East. The app charged each (40.50 + 3.51) / 2 = 22.005 kg. West therefore got 3,061.66 kg. No rounding of the displayed percent causes that missing 18.495 kg.

`blender/lifting_multi.py:339–353,364–370` counts legs instead of following their individual weights. `core/lifting_multi.py:499–508` uses that allocation. Inputs at `core/lifting_gear.py:38`, `core/sling_standard.py:669–688` and the AT-100 file below. This tests the crane limit, independent of the guide's exclusion of tandem sling strength checks.

## A deformed support can leave the checked path current

Propose `tests/test_lifting_ground_independent.py:430–433`'s beam onto BED with 0.10 m structure clearance. Check, then give BED a Basis and a relative shape key. In the latter lower its four top vertices by 0.60 m, value 1, update the view layer. Leave the object and all motion keys alone. I measured the evaluated top at 1.10 then 0.50 m. **No stale reason, no ground row, clearance still green.** Pressing Check without another edit adds a red GND row, “0.60 m above the part BED”. The user can keep a plan ending in air until someone checks again.

This differs from translating BED or keying its location. `blender/lifting_zones.py:403–427` sees the original corners through `blender/lifting_around.py:80–87`. `blender/lifting_path.py:541–555,855–867` accepts that unchanged key. 0986 reads evaluated vertices for How deep at `blender/wading_machine.py:187–205`. That protection does not extend to lifting.

## Contradictory units silently change a company's limit

In `tests/test_sling_steel.py:18–33` replace the two lists of rows with just a grade 8 Ø10 chain, wll 3150 and an Ø20 wire, wll 4350. Leave out labels and multiple-leg ratings. Set the supported text field `units` to `kg lb m`, then `lb kg m`. Both `lifting_library.validate` and `sling_standard.read` accepted both without a warning. The first gives **1.428816 and 1.973127 t**, the second **3.15 and 4.35 t**. A 2 t straight pull exceeds 3,150 lb but passes 3,150 kg. An ambiguous declaration can more than double a rating.

`core/sling_standard.py:321–341` asks only whether it saw each kind of unit. `core/lifting_library.py:145–153` lets the last mass win. The lower values remain inside the allowed size band (sling_standard.py:377–385). A single declared lb is 0.45359237 kg.

## A shared spreader goes on both charts twice

Use `tests/test_lifting_multi_sets.py:205–229`, two AT-100s, its 800 kg spreader, beam changed to 4 t. Stamp the two 3 m top legs with grade 8 Ø13 and both 2.5 m drops with Ø20 wire from `tests/test_sling_steel.py:18–33`. Give West and East their starts. Propose the tandem recipe at lines 148–152, up 1.5 m, travel 3 m in y, down to 0.5 m. No proposal problems. At slider 50%, exact played hang, nothing on the ground, **both C1 rows show 3.82 t, 19.87% instead of 3.42 t, 17.79%**.

- Symmetry gives (4,000 + 800) / 2 = 2,400 kg per hook, as played. Each adds 3 × 3.8 + 2.5 × 1.6 = 15.4 kg of legs and its 1,000 kg block. These fixture shackles have no mass supplied. At 11.876 m use the 12 m row, 19,200 kg. Against the 75% tandem limit that is 23.72%, shown as 26.50%. Line pull should be 282.91 kg equivalent, shown as 316.05. Sources under `fresing_render/` are `core/lifting_gear.py:37–42`, `data/lifting/AT-100/AT-100.json:16,1030,1036,3294,3405–3407` and the API RP 9B formula at `core/lifting.py:1105–1136`. Pull = gross × (K − 1) / (1 − K⁻ᴺ), N = 14, K = 1.0204.
- `blender/lifting_multi_sets.py:491–493` makes the spreader a body. `core/lifting_multi.py:892–894` includes it in the shares. Then `blender/lifting_multi.py:339–353,364–370` splits **830.8** kg from `blender/lifting_rig.py:837–847` and `core/lifting_set.py:947–950` across those same hooks. The extra 400 kg per crane can wrongly rule out a lift. This predates the new cable calculation. The tandem gear itself is expressly unchecked (guide 130, step 5 under Multi-crane lift).

## Changing the two hook assignments can leave the old rope angles

In the same tandem case, swap the starts with `lifting_multi_sets.give_start` (West n2, East n1) then call `holds_from_set`. Each hook now goes to the opposite top eye. At 50%, **stale is false**, both readouts still say **0.822°**. Rebuilding the core lift from the scene and asking for the same exact moment gives both PLUMB rows red and both legs **2,957 mm short**. The tips are nearly 6 m across from the new eyes with only 3 m legs. Disregard the solver's angle for that impossible hang. The old bars were amber overall and did not warn about crossed connections. Repeating with a 1 m separation limit, ui_lifting_multi.rows (lines 106–110) still returned 0.822° before and after the swap, overall status not checked.

This is a Blender data test. I did not establish a window button to swap these two set starts. `blender/lifting_multi_sets.py:87–97,281–302` leaves the direct holds list empty for this shared spreader. Neither `blender/lifting_multi_table.py:359–382,419–424` nor `blender/lifting_multi_gear.py:64–73` records which crane has which start.

## Forty changes after green

I used the same deck lift at **500 kg**. The baseline C1, C2, C4, C11 and C12 were green. This was a check of those rows. Clearance separately reported the nearby ship fittings, and no maximum line pull was entered. Restore the original input between edits. For set edits write the changed graph back to the load. For reach use deck_example.set_to on the built film. Check lifting_path.stale_reason and rows, then compare forced live rows with lifting_plan.info.

**40/40 saved paths asked to check again**, with the original uses removed. In the live and sheet comparison, **eight steel changes kept the old C11 number** in the green band. The heavier case above shows why this matters. Numbers in this table are the five separate edits in each group.

| Changed | Trials | Result |
| --- | --- | --- |
| Load | 1.2 t, 0.25 t, factor 1.9, factor 1.1, mass 0 | C1 and C11 moved together to 130.88, 35.88, 105.88, 65.88, 10.88%. |
| Rope | Replace both chains by Ø14 wire, Ø20, Ø14 with one length 1.5 m, both 3 m, both 2 m with WLL 0.24 t | C1 60.312, 60.64, 60.273, 60.468, 60.312%. C11 stayed 60.88% five times. |
| Chain | Both Ø6, Ø13, Ø10 at 2 t, Ø10 length 3 m, shorten both by two links | C1 60.32, 61.52, 60.88, 61.32, 60.88%. C11 stayed 60.88%. Three wrong. |
| Reach and heading | Extension 1,800 mm, main boom 25°, knuckle −30°, slew 140°, extension 0 | Crane keys changed. At 1,800 mm the next radius step gives 608.8 / 700 = 86.97%, both amber. |
| Crane | Pick the other crane, change range start to 0.15 rad, toggle Hold, Tilting, Use range | First reported a different selection, the others a changed setup. Switching Use range back still asked for Check. |
| Hole and fit | A bore 10 mm, B bore 28 mm, A plate 80 mm, B plate 40 mm, B bore 9 mm | Hang again, C4 grey. |
| Sea | Hs 2.5 m, dynamic factor 1.01, allowed motion 0.1 m, strength 10%, off-lead limit 0.01 rad | Check again. Reduced motion also withheld green at sea. |
| Lower company limits | Restamp v2 with single / two / four limits in t of 0.35 / 0.45 / 0.6, 0.4 / 0.5 / 0.65, only two down to 3.15, only four down to 4.8, 1 / 1.4 / 2.1 | All five asked to Hang again. The leg weights stayed the same. |

I also loaded the first lower table through the library. It offered v2 with the new limits. The existing stamp stayed valid until **Use the new one**. Both legs updated. C4 went grey, then after Hang and Check, **111.11% red** in the gear window, live, sheet and path. The smaller of 1.4 × 350 and the 450 kg tag is 450 kg. The individual leg check was 74.88%. See `blender/sling_tables.py:305–320,344–377` and `core/lifting_set.py:1399–1428`.

**Gaps.** Removing Ø10 grade 8 from the stock list was accepted without filling it. Omitting wll2 was accepted as optional. A null wire row, missing WLL on either material, missing chain grade or diameter, missing mass unit, kN, cm, 3150 as tonnes, or relabelling the tonne table kg without scaling all failed validation. A valid kg/mm round trip passed. Diameter is always in mm. See `core/sling_standard.py:32–50,389–449`.

## Independent sums

- **From the deck.** The 10 mm grade 8 row gives 3.15 t straight and 4.25 t for the pair up to 45° (LINX-8 p. 4 as transcribed in task 0657e). At 2 m and 0.6 m either side, angle = asin(0.6 / 2) = 17.46°. Each leg takes 250 / cos(angle) = 262.07 kg equivalent, 2.57 kN. Uses 8.32% of chain and 8.06% of shackle. Set use 500 / 4,250 = 11.76%. Both chart rows 608.8 / 1,000 = 60.88%. Two falls at K = 1.04 give 322.78 kg pull, no winch limit to colour it. The chart already covers motion (`core/lifting.py:1154–1158,1185–1195`, HSG221 as cited there).
- **Motion at that pose.** Using the scene's deck transforms at 0.04 s, I formed origin + rotation × (25.9870, −4.1461, 10.3570) m. The foot at (25.9870, 6.1000, 7) gives the radius above. The hanging length to the centre is 1.8 + 3.9241 m. I differenced positions twice and integrated each horizontal pendulum by the trapezoidal rule with 2% damping, 600 s to settle, 600 s measured. Turn the hanging vector back into deck coordinates. Maxima along and across the boom **2.0394° and 0.9813°**, 67.98% of 3°, matching C12. Period 2π√(5.7241 / 9.80665) = 4.80 s. Vertical movement ±0.230 m with winch Off. Peak acceleration 0.1501 m/s² gives ×1.01531, using 3.06% of the entered 0.50 extra. These match the free-hanging live results. The path withheld the pick-up check without a proposed landing. See `core/lifting_ship.py:32–37,440–457,497–506,815–830`.
- **Repeat with wire and reopen.** Two Ø14 legs of 2 m, 2.12 t each, same 500 kg box. Hoist over two seconds at 25 fps (sea_winch_scenes.film, Hoist target −850 mm, stopped at zero). The hanging length paid out at frames 1, 13, 26, 38 and 51 was 1,800, 1,556, 900, 284 and 0 mm. Saved and opened again, the same five readings. Ø14 gives round(0.004 × 14², 2) = 0.78 kg/m. All ten gross readings **603.12 kg** = 500 + 4 × 0.78 + 100. C2 262.07 / 2,120 = 12.36%. C4 500 / (1.4 × 2,120) = 16.85%. Check kept the hook-fit warning separate and red on reopening. The 2.12 t is the example company's own number. The built-in rope steps are planning values.
- **0999a with 0982.** No second cable or missing cable in the two-sling sample. The stored inputs decide whether a result is current. They add no mass (`blender/lifting_path.py:95–106,120–127,640–656`, `blender/lifting.py:1240–1256`). Repeat `tests/test_lifting_0999a.py:20–65`. I filtered upward contacts within 20 mm, taking the nearest outside both picks at 29.9522 and 32.3522 m. At frames 184 and 185 the supports are at 16.76752 and 36.75677 m. Span 19.98925 m once. Dry kg/m = entered wet kg/m + 1,025π × 0.06². Add 2 × 2.5 × (0.12 + 0.14 × 3) = 2.7 kg of slings and 450 kg block. At 10 kg/m I get **884.32 kg**. At frame 206 the first contact moves to 17.48408 m, giving **868.85 kg**. Frames 1 and 489 have only the block. The C10 peak at 184 was 98.65 kg on 10 falls, K = 1.0204, or 2.19% of 4.5 t.
- At 3,000 kg/m, frame 185 gives **60,652.18 kg** against 12,800 kg at 8 m (7.733 m radius), 473.85%, line pull 6,766.34 kg. A separate 2 t box at ×1.2 adds just 2,400 kg. Zero wet weight gives unknown while held. Sources are `blender/cable_lift.py:1237–1256,1287–1340`, `core/catenary.py:97–100,487`, `core/lifting_gear.py:80–85`, `data/lifting/AT-40/AT-40.json:16,3094,3108,3205`. The two-crane exception above is a separate calculation.

## Merge in a throwaway copy

Fetched main `979f138ee` including 1000i and 0657e `72c7304ff`. Merged queued 0986 `32f54be00` (report after `defa1c788`), then unqueued 0982 `c49700a8d`, then unqueued 0999a `841f05a54` in number order. The latter includes `02498654a`, the merge of 0982. All source lines refer to the combined tree. Application paths start at `fresing_render/`.

- Only application conflict, `fresing_render/blender/lifting_landing.py`, inside `_parts`. Keep main's first line (start at minus infinity), then 0982 from `if found is None` through the combined 200 limit, including the empty copies list on the other route. Keep the loop over originals and copies. Main's `heights` at lines 108–110 supplies ground only for misses. Taking 0982's initial ground would hide measured surfaces below crane level. Taking main's whole hunk leaves the loop without a copies list.
- `tasks/0982-what-the-large-reviews-found.md` twice. Retain all distinct reports including 0986's addendum and 0982's follow-up. Skip the repeated 0984a. In `tasks/0999-overloads-that-stay-green.md` keep b and append a. For the trial use main's task list and tour numbering (deep_slot 245, not 240). At landing merge TASKS.md by row and regenerate tests/data/tour_dump_0585d3.json. Both the copied deck test (test_lifting_0982.py:197) and the 4 m slot test (test_slot_app.py:386) passed together with that application resolution.

## Local checks and limits

**Assigned in 1011b** — GPT-6.3 Astra · High. High suits the independent sums and comparisons between the path, live view and print. The session identifies itself as Codex (GPT-6). I cannot verify the picker variant or effort setting here.

**121 local tests passed** on the combined tree, with warnings. These are existing tests, separate from the forty changes and the reproductions above.

- 109 in `tests/test_{lifting_0982,lifting_0999a,lifting_landing,sling_steel,sling_steel_app,lifting_multi_sets,lifting_multi_app,vehicles_0986,lifting_ship_rows}.py`.
- 10 in `test_lifting_multi_0688.py`, `test_lifting_multi_sheet_app.py` and `test_slot_app.py::test_1000i_set_down_over_a_slot`.
- 2 in `test_ship_moves.py::test_keyed_side_ramp_follows_the_deck` and `test_wading_moved_0963.py::test_100_poses_say_what_a_project_just_opened_says`.

**What I could not verify**

- I used Linux with Blender 5.2.3 through `bpy`, using operators and scene data. I did not run the Windows interface or establish an end-to-end window route for assigning the two starts. The tandem findings use the same Blender functions as the set tests.
- Blender could not write a desktop thumbnail. The saved deck project itself reopened and played. I ran no GitHub checks.
- I used the example charts, tables and cited equations as given in the repository. I did not independently verify the original standards, equipment certificates or a physical lift.

## Fix rows

| Chat | Change and test | Files | Size |
| --- | --- | --- | --- |
| 0999a with 0982 | Include the current set and rigging mass in the sea row key or grey the row while the hang is stale. Check live and PDF after Size, before a second Hang. | `blender/lifting_ship_rows.py`, `tests/test_lifting_ship_rows.py` | S |
| 1016b | Charge each hook its own gear. Split only shared mass. Test the unequal legs both ways round at a limit. | `blender/lifting_multi.py`, `blender/lifting_multi_sets.py`, `tests/test_lifting_multi_sets.py` | M |
| 0982 via 0999a | Include evaluated support changes in the path check. Test beside the sinking bed and keep the drag speed check. | `blender/lifting_zones.py`, `tests/test_lifting_0982.py` | M |
| 0657e | Reject conflicting mass or length units. Test both orders with both kinds of steel. | `core/sling_standard.py`, `tests/test_sling_steel.py` | S |
| 1016b | Remove only spreader mass already in the solved bodies from the second sum. Test chart and line pull. | `blender/lifting_multi.py`, `blender/lifting_multi_sets.py`, `tests/test_lifting_multi_sets.py` | M |
| 1016b follow-up | Include each crane's start in both saved keys. Test the swap. | `blender/lifting_multi_table.py`, `blender/lifting_multi_gear.py`, `tests/test_lifting_multi_sets.py` | S |
