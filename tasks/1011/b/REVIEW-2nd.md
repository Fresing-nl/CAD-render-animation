# 1011b – Lifting together · 30 Dec 2026

1. **Hold the combined lifting decision** until the checks below finish.
2. 0657e is already in main. Keep its company sizes.
3. 0986 can go first in queue order. Its only conflict here was in a report.
4. Send 0982 once, inside 0999a. The latter already contains its whole tip.
5. The 0999a chat needs both sides of the landing change and a fresh run on that combination.

## A shared spreader goes on both charts twice

Use `tests/test_lifting_multi_sets.py:205–229`, two AT-100s, its 800 kg spreader, beam changed to 4 t. Stamp the two 3 m top legs with grade 8 Ø13 and both 2.5 m drops with Ø20 wire from `tests/test_sling_steel.py:18–33`. Give West and East their starts. Propose the tandem recipe at lines 151–154, up 1.5 m, travel 3 m in y, down to 0.5 m. No proposal problems. At slider 50%, exact played hang, nothing on the ground, **both C1 rows show 3.82 t, 19.87% instead of 3.42 t, 17.79%**.

- Symmetry gives (4,000 + 800) / 2 = 2,400 kg per hook, as played. Each adds 3 × 3.8 + 2.5 × 1.6 = 15.4 kg of legs and its 1,000 kg block. These fixture shackles have no mass supplied. At 11.876 m use the 12 m row, 19,200 kg. Against the 75% tandem limit that is 23.72%, shown as 26.50%. Line pull should be 282.91 kg equivalent, shown as 316.05. Sources under `fresing_render/` are `core/lifting_gear.py:37–42`, `data/lifting/AT-100/AT-100.json:16,1030,1036,3294,3405–3407` and the API RP 9B formula at `core/lifting.py:1105–1136`. Pull = gross × (K − 1) / (1 − K⁻ᴺ), N = 14, K = 1.0204.
- `blender/lifting_multi_sets.py:491–493` makes the spreader a body. `core/lifting_multi.py:892–894` includes it in the shares. Then `blender/lifting_multi.py:339–351,364–370` splits **830.8** kg from `blender/lifting_rig.py:837–847` and `core/lifting_set.py:947–950` across those same hooks. The extra 400 kg per crane can wrongly rule out a lift. This predates the new cable calculation. The tandem gear itself is expressly unchecked (guide 130, step 5 under Multi-crane lift).

**Fix · 0999a chat, separate tandem follow-up · M.** In lifting_multi.py and lifting_multi_sets.py exclude only spreaders already in the solved bodies from the mass shared again. Test both chart and line pull in test_lifting_multi_sets.py.

## Merge in a throwaway copy

Fetched main `979f138ee` including 1000i and 0657e `72c7304ff`. Merged queued 0986 `32f54be00` (report after `defa1c788`), then unqueued 0982 `c49700a8d`, then unqueued 0999a `841f05a54` in number order. The latter includes `02498654a`, the merge of 0982. Paths below use the combined tree.

- Only application conflict, `fresing_render/blender/lifting_landing.py`, inside `_parts`. Keep main's first line (start at minus infinity), then 0982 from `if found is None` through the combined 200 limit, including the empty copies list on the other route. Keep the loop over originals and copies. Main's `heights` lines 108–110 supplies ground only for misses. Taking 0982's initial ground would hide measured surfaces below crane level. Taking main's whole hunk leaves the loop without a copies list.
- `tasks/0982-what-the-large-reviews-found.md` twice. Retain all distinct reports including 0986's addendum and 0982's follow-up. Skip the repeated 0984a. In `tasks/0999-overloads-that-stay-green.md` keep b and append a. For the trial use main's task list and tour numbering (deep_slot 245, not 240). At landing merge TASKS.md by row and regenerate tests/data/tour_dump_0585d3.json.
