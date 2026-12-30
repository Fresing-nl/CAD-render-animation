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

## Fix rows

| Chat | Title | Files | Size |
| --- | --- | --- | --- |
| 1006g, 1006h separately | Carry only each performance change forward after the clean 0879b lands and retest | Branch history, check outgoing STEP paths per 0949 | Small each |
