**1011d · Roads and rails · 30 Dec 2026 · first merge check, review in progress**  
Hold the combined sign-off until the geometry checks below are in.  
1006b is already on main in 0.2.734. Keep it there.  
Take 0904c before 0989 as queued in `tasks/TRAIN.md:15,24`.  
0629f goes last and still needs the owner's picture approval and its full run.

## Merge notes

Fetched main `979f138ee`, 1006b `03add0062` (already an ancestor), 0904c `b2677915e` (only the report differs from queued `37370491d`), 0989 `b2603e8b1` and running 0629f `3dc9b401a`. Detached copy only.

- Plain Git merge of 0904c into that main stops in two files. In `TASKS.md` keep main's running rows for 0904g and 0905e2. Keep the existing Done entries and add 0904c there once. In `tests/data/tour_dump_0585d3.json` keep main's `lift_apart` and `lifting_steel` plus the new `rail_tracks` set and stop. Recount the stops together. Choosing either whole list loses work.
- The four diffs do not all edit `fresing_render/core/roads.py`. 1006b and 0989 do. The other two meet in `blender/maker_roads.py` and in what gets drawn.
- 0989 merges into that copy with two text conflicts. In `docs/guide/100-scene/090-outdoor-terrain.md` replace the two old **Height** lines with 0989's three lines including the 2 cm warning. Keep everything from `<a id="railway-tracks">` through the end of Yard from 0904c. In `tasks/0982-what-the-large-reviews-found.md` retain Report 0984a and append Report 0989. The source change in `roads.py` merges cleanly.
- 0629f conflicts only in two generated lists. In `tests/data/compat/fields.json` take the two insertions after the file lines of `FRMaker.interchange_height` and `interchange_turn` from 0629f, preserving the rail fields elsewhere. In the tour dump regenerate from the combined sets with `tests/test_tour_split.py --write`. Keep both the track hooks and the new lane and interchange functions in `maker_roads.py` as Git did.
- Plain Git conflicts in a scratch copy are not predictions of train failures. The list helper also flagged an unrelated crane animation during 0904c settlement. Neither task edits those curves. Kept main's original `tests/data/steps_0585g/dump.json.gz`.
