# 1011b – Lifting together · 30 Dec 2026

1. **Do not land all as they stand.** The printed plan can still give a green sea chart for an overload.
2. 0657e is already in main. Send back the conflicting-unit case below.
3. 0986 can go first in queue order. Its only conflict here was in a report.
4. Send 0982 once, inside 0999a. The latter already contains its whole tip.
5. 0999a waits for the live sea row to follow the gear pick, both landing changes and a fresh run.

## The plan prints a green sea chart beside a red overload

**Crane use red 104% and Chart at sea green 73%** in the same three-page PDF. Both refer to the same 1 t chart row. The sea height stays fixed throughout. This is separate from 1007a's wave-column problem.

1. In Blender 5.2.3 start `tests/sea_winch_scenes.py:35–49` on_deck("CALM"). Pedestal crane, winch Off, Waves Hs 1.5 m, dynamic factor 1.5. Turn over the deck to 180°, hoist 1,800 mm, main boom 40°, knuckle −45°, extension 1,000 mm. Put a 1.6 × 1 × 1 m box of 620 kg on deck at (1.90, −3.646, 0) m. Pick two points ±0.6 m from centre across its top. Use the two branches of `tests/test_gear_rating_0833a_app.py:65–72` with 3.25 t shackles, two 2 m grade 8 Ø10 chains from `tests/test_sling_steel.py`. Put on, Hang, Check the Hoist step as at `tests/test_lifting_0982.py:18–26`. Read the live checks. C1 and C11 both 72.88% green.
2. Include an intentionally heavy test row in that same table (grade 8 Ø60 mm, 112 t, within the accepted range). Pick that size on both legs with `fresing.gear_leg_set`. Leave the hook still. Read the live rows and export the plan before hanging again. The saved path correctly asks to Hang and Check again. C4 goes grey. **Live C11, the Now sheet and the PDF keep 728.8 kg**, even forcing the live read. The PDF warns about the old hang yet still prints green. I unpacked it and checked with `pdftotext -layout`. Clearing the two live caches alone turns C11 red at 104.11%.
3. Radius = 10.246 m, next 11 m at 1.5 m Hs gives 1,000 kg (`blender/deck_example.py:33–38,180–187`). No extra motion multiplier on a wave chart. Old 620 + 4 × 2.2 + 100 = 728.8 kg. New 620 + 4 × round(0.0223 × 60², 2) + 100 = **1,041.12 kg**. See `core/lifting_gear.py:38`, `core/sling_standard.py:669–688`. No shackle mass was entered.

`blender/lifting_path.py:95–106,272–297` sees the changed set. `blender/lifting_ship_rows.py:671–684,702–706` reuses the saved hang and a shorter key that lacks the current set and rigging mass. A forced read can return immediately on that key. The fresh calculation at lines 292–299 would use the new mass.

**Fix · 0999a with 0982 · S.** Include current gear inputs in the sea row key too, or grey the row while the hang is stale. Test the live row and printed plan after a Size pick, before a second Hang.

## Contradictory units silently change a company's limit

In the same example file keep just chain grade 8 Ø10, wll 3150 and wire Ø20, wll 4350. Set the supported text field `units` to `kg lb m`, then `lb kg m`. Both `lifting_library.validate` and `sling_standard.read` accepted both without a warning. The first gives **1.428816 and 1.973127 t**, the second **3.15 and 4.35 t**. A 2 t straight pull exceeds 3,150 lb but passes 3,150 kg. An ambiguous declaration can more than double a rating.

`core/sling_standard.py:321–341` asks only whether it saw each kind of unit. `core/lifting_library.py:145–153` lets the last mass win. The lower values remain inside the allowed size band (sling_standard.py:377–385). A single declared lb is 0.45359237 kg.

**Fix · 0657e · S.** Refuse conflicting units of one kind in the sling reader. Cover both orders and both steel kinds in test_sling_steel.py.

## A shared spreader goes on both charts twice

Use `tests/test_lifting_multi_sets.py:205–229`, two AT-100s, its 800 kg spreader, beam changed to 4 t. Stamp the two 3 m top legs with grade 8 Ø13 and both 2.5 m drops with Ø20 wire from `tests/test_sling_steel.py:18–33`. Give West and East their starts. Propose the tandem recipe at lines 151–154, up 1.5 m, travel 3 m in y, down to 0.5 m. No proposal problems. At slider 50%, exact played hang, nothing on the ground, **both C1 rows show 3.82 t, 19.87% instead of 3.42 t, 17.79%**.

- Symmetry gives (4,000 + 800) / 2 = 2,400 kg per hook, as played. Each adds 3 × 3.8 + 2.5 × 1.6 = 15.4 kg of legs and its 1,000 kg block. These fixture shackles have no mass supplied. At 11.876 m use the 12 m row, 19,200 kg. Against the 75% tandem limit that is 23.72%, shown as 26.50%. Line pull should be 282.91 kg equivalent, shown as 316.05. Sources under `fresing_render/` are `core/lifting_gear.py:37–42`, `data/lifting/AT-100/AT-100.json:16,1030,1036,3294,3405–3407` and the API RP 9B formula at `core/lifting.py:1105–1136`. Pull = gross × (K − 1) / (1 − K⁻ᴺ), N = 14, K = 1.0204.
- `blender/lifting_multi_sets.py:491–493` makes the spreader a body. `core/lifting_multi.py:892–894` includes it in the shares. Then `blender/lifting_multi.py:339–351,364–370` splits **830.8** kg from `blender/lifting_rig.py:837–847` and `core/lifting_set.py:947–950` across those same hooks. The extra 400 kg per crane can wrongly rule out a lift. This predates the new cable calculation. The tandem gear itself is expressly unchecked (guide 130, step 5 under Multi-crane lift).

**Fix · 0999a chat, separate tandem follow-up · M.** In lifting_multi.py and lifting_multi_sets.py exclude only spreaders already in the solved bodies from the mass shared again. Test both chart and line pull in test_lifting_multi_sets.py.

## Merge in a throwaway copy

Fetched main `979f138ee` including 1000i and 0657e `72c7304ff`. Merged queued 0986 `32f54be00` (report after `defa1c788`), then unqueued 0982 `c49700a8d`, then unqueued 0999a `841f05a54` in number order. The latter includes `02498654a`, the merge of 0982. Paths below use the combined tree.

- Only application conflict, `fresing_render/blender/lifting_landing.py`, inside `_parts`. Keep main's first line (start at minus infinity), then 0982 from `if found is None` through the combined 200 limit, including the empty copies list on the other route. Keep the loop over originals and copies. Main's `heights` lines 108–110 supplies ground only for misses. Taking 0982's initial ground would hide measured surfaces below crane level. Taking main's whole hunk leaves the loop without a copies list.
- `tasks/0982-what-the-large-reviews-found.md` twice. Retain all distinct reports including 0986's addendum and 0982's follow-up. Skip the repeated 0984a. In `tasks/0999-overloads-that-stay-green.md` keep b and append a. For the trial use main's task list and tour numbering (deep_slot 245, not 240). At landing merge TASKS.md by row and regenerate tests/data/tour_dump_0585d3.json.
