# 1041a – Water, wake, jets and lifting tools

## Joining the approved work

Started from main with 1038c aboard. Only the running row went directly to main. The lead handles the queue and landing.

- **1037a** at `7aec18bfa`. The two sides of the tour test both had crane arrival. Kept main's longer list with cab and rail drive. The row merger kept the lead's current task statuses. The wake fields and both copies of the film credits came across together.
- **1037b**. Kept main's flood step, modifier order on a cache hit, live props, tugs, spare foam slots for stationary props and their tests. Put the measured contact grid and bow spray on top. Dropped the old wall and ship estimates. Kept both reports. The guide distinguishes foam that follows a jump from a wet trail that needs the intervening pictures.
- **Shared lists**. Ran the repository's merge driver and settlement tool. It also offered different key counts on the same eleven crane and workshop crane curves already reported in 1036 and 1037b. Kept main's recorded curves.

## Local checks

Linux, four CPU cores available, Blender 5.2.3 LTS Python module. The 13 slowing tests passed, then 107 wake, mesh, Cycles, web and tour checks.

The wet-edge check rendered a second band at strength 1.0 on a part that already carried its local wet coat. The shader now checks the same per-part film threshold as the river. A Cycles readback failed before and passed after the change, including the return to the sea band when the coat dries. The new PC check samples the bottom of the dip, so its recorded code changed with it.

- **0862d and 0862f** at `a65bf25fa`. Kept both the generated-yard and ford PC checks and both reports. Regenerated the missing ford tour and PC entries. Split the hook release note out of the ford entry so both have their own. All 14 checks passed. The hook test now compares positions, speeds and sizes of all live spray points with the water and runoff sources. Unused slots do not count.
