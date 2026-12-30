**1011d · Roads and rails · 30 Dec 2026 · first merge check, review in progress**  
Hold the combined sign-off until the geometry checks below are in.  
1006b is already on main in 0.2.734. Keep it there.  
Take 0904c before 0989 as queued in `tasks/TRAIN.md:15,24`.  
0629f goes last and still needs the owner's picture approval and its full run.

## Merge notes

Fetched main `979f138ee`, 1006b `03add0062` (already an ancestor), 0904c `b2677915e` (only the report differs from queued `37370491d`), 0989 `b2603e8b1` and running 0629f `3dc9b401a`. Detached copy only.

- Plain Git merge of 0904c into that main stops in two files. In `TASKS.md` keep main's running rows for 0904g and 0905e2. Keep the existing Done entries and add 0904c there once. In `tests/data/tour_dump_0585d3.json` keep main's `lift_apart` and `lifting_steel` plus the new `rail_tracks` set and stop. Recount the stops together. Choosing either whole list loses work.
- The four diffs do not all edit `fresing_render/core/roads.py`. 1006b and 0989 do. The other two meet in `blender/maker_roads.py` and in what gets drawn.
