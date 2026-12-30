# 1011a – The digging film together · 30 Dec 2026

**No, do not land all five tips as they stand.**  
0925 first, then 1006c once 0925 lands.  
0879b waits for 0925 and its single clean commit and green run.  
1006g and 1006h must take only their own work onto that clean base.  
1006g also waits for the clash check fix and green run. Film checks in progress.

## Findings

1. **Landing either speed branch as it stands brings back the history 0949 excludes.** Run
   `git merge-base --is-ancestor 8ac139fb6 5066eeeef` and repeat with `8a63eda12`. Both return 0.
   `git log --oneline 979f138ee..8ac139fb6 -- '*.step'` includes `cb27f2a88` before the replacement in `713e020e6`.
   See `tasks/0949-examples-are-plain-things.md`, general rule 3. Even after 0879b lands as one clean commit,
   merging that new main into either existing branch still leaves the earlier files reachable by the public release.
   Check the outgoing history of **both** descendants before queueing. The current example is the plain one.

## Snapshot

Fetched main `979f138ee`. Only 0925 queued here, at `274e1ac83`. Its tip `d87114033` adds only the report.
Unqueued in numerical order, 0879b `8ac139fb6`, 1006c `1c7b92bbc`, 1006g `5066eeeef` (still being repaired per
`tasks/answers/2026-12-30.md`, Midday), 1006h `8a63eda12`.

## Merge decisions in the disposable copy

- 0925 conflicts only in `TASKS.md`. Keep the current table for this review. The lead can move the finished row when it lands.
- 0879b against that tree, paths below `fresing_render/`. In `blender/paths_ground.py:375–385` take the resolution already in both performance branches. Rename the second result from ENDS to `run_behind`. Use that value or the typed length only if the caller supplied None. The lift asks for zero. Keep 0879b's ahead calculation and both calls with `runs_out=out`. Taking either conflict hunk alone loses information.
- In `blender/soil.py:376–424` take the incoming tracked direction after checking the slide, including both descriptions. For `blender/tour_sets/slot.py`, `core/functions/motion.py`, `pccheck/heavy.py` and the first conflict of `pccheck/lines/motion.py` keep the landed slot. Take the new Cable run PC check at the second conflict. Keep all three added function entries.
- In `tools/guide_screens.py:121,1605` keep main's wading example in both places and append the run panel with `test_run_box.step` to both. Keep main's 0920 brief and layout, `tests/test_slot_app.py`, `tests/test_soil_look.py` and both `tools/ci*_times.json` files in conflict.
- **Also check the clean additions.** At this merge `git diff --cached --name-status` adds `changes/0920.md` again. The release is already in `CHANGELOG.md:292` (0.2.725). Keep only 0879b's new entry from that branch when preparing the single commit. Both performance tips already omit the old entry.

## Fix rows

| Chat | Title | Files | Size |
| --- | --- | --- | --- |
| 1006g, 1006h separately | Carry only each performance change forward after the clean 0879b lands and retest | Branch history, check outgoing STEP paths per 0949 | Small each |
