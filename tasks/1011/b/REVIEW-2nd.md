# 1011b – Lifting together · 30 Dec 2026

1. **Hold the combined lifting decision** until the checks below finish.
2. 0657e is already in main. Keep its company sizes.
3. 0986 can go first in queue order. Its only conflict here was in a report.
4. Send 0982 once, inside 0999a. The latter already contains its whole tip.
5. The 0999a chat needs both sides of the landing change and a fresh run on that combination.

## Merge in a throwaway copy

Fetched main `979f138ee` including 1000i and 0657e `72c7304ff`. Merged queued 0986 `32f54be00` (report after `defa1c788`), then unqueued 0982 `c49700a8d`, then unqueued 0999a `841f05a54` in number order. The latter includes `02498654a`, the merge of 0982. Paths below use the combined tree.

- Only application conflict, `fresing_render/blender/lifting_landing.py`, inside `_parts`. Keep main's first line (start at minus infinity), then 0982 from `if found is None` through the combined 200 limit, including the empty copies list on the other route. Keep the loop over originals and copies. Main's `heights` lines 108–110 supplies ground only for misses. Taking 0982's initial ground would hide measured surfaces below crane level. Taking main's whole hunk leaves the loop without a copies list.
- `tasks/0982-what-the-large-reviews-found.md` twice. Retain all distinct reports including 0986's addendum and 0982's follow-up. Skip the repeated 0984a. In `tasks/0999-overloads-that-stay-green.md` keep b and append a. For the trial use main's task list and tour numbering (deep_slot 245, not 240). At landing merge TASKS.md by row and regenerate tests/data/tour_dump_0585d3.json.
