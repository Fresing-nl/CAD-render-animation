# 1011 – Read together, before it lands (findings only, no test run on GitHub)

**Started by:** lead, 30 Dec 2026, 04:1x. **How:** `AGENTS.md`, `tasks/SECOND-AI.md`. One file each to `main`, `[skip ci]`, as soon as it has something, and again as it grows: `tasks/1011/<part>/REVIEW-2nd.md`. No code, no branch pushed.

**What is new here:** each of these was built and tested alone. A dozen of them change the same files in the same night. So: a throw-away copy of `main`, **all branches of your part merged into it in the train's order** (`tasks/TRAIN.md`; those not queued yet after them, by number), conflicts settled with the least you can, and then the whole looked at as one app. Fetch the branches' newest state first; note which commit you read.

**In each file:** first, in five lines, for the lead: **may they all land? In which order? Which waits, for what?** Then the findings, worst first, each with the steps to repeat it, file and line, what it costs the user, and a fix row with the task whose chat should mend it. Then the conflicts: which files, and which side to keep, line by line where it is not plain. Leave out what a report already names as open. Say what you could not run.

| Part | Read together | Who · model |
| --- | --- | --- |
| **a** (first, needed by 2 January) | The digging film: 0925, 1006c, 0879b, 1006h, 1006g | second AI · GPT-6.3 Astra · High |
| **b** | Lifting: 0999a, 0982, 0657e, 0986 | second AI · GPT-6.3 Astra · High |
| **c** | Sea and water: 0850a, 0862e, 0838d, 0843b, 0863c | second AI · GPT-6.3 Astra · High |
| **d** | Roads and rails: 0629f, 0904c, 0989, 1006b | second AI · GPT-6.3 Astra · High |
| **e** | Vehicles: 0979, 0958, 0893b, 0894e, 0891d, 1006a, 1000d, 1000e | second AI · GPT-6.3 Astra · Medium |

Branches: `git branch -r` and the rows in `TASKS.md`. Those that still run are read as they stand; say so.

# 1011a – The digging film

The owner makes such a film from 4 January. Go his way, by the guide alone, with the app's plain example (`tasks/0949-examples-are-plain-things.md`; no machine that looks like a real one, none described): a line from the water over the beach, one wide bend, one turn on the spot, two cables lifted over, the opening beside the slot, labels with the depth, the pit at the end; 60 s, then 10 s changed and built again, saved, opened, played backwards, a piece of it rendered at Draft.
1. At 30 moments spread over the film: tool in the opening, depth on the label against the depth in the ground, cable on the slot's floor, captions against the box's own movement. Counted from the geometry, not from looking.
2. What does he see first when something is wrong, and does the app say what to do?
3. Time to build, seconds a picture with everything on, memory; before and after 1006g and 1006h.
4. **A list for him: ten lines at most, what to avoid in this version and how to get round it.**

# 1011b – Lifting

One lift from a ship's deck and one with two cranes on land, with 0657e's own chains and ropes. Work every number out yourself from the source the code names. Look for the wrong green: 40 changes after a green check (load, rope, chain, reach, crane picked, hole, sea, a company table with a lower limit), each must ask for a new check or stay right. Do 0999a's added weights and 0982's stored inputs count the same thing twice, or neither? Is a table of 0657e with a gap or a wrong unit refused?

# 1011c – Sea and water

All in one scene: a ship under way that holds her place, a fast boat, a hull in a river, a waterfall in the same river, a real place with a coast. What draws over what; one river with two owners (0850a's falls, 0862e's hulls, 0863c's map water); a wake that two tasks draw (`vessel_work.py`, `wake.py`, `web3d_wake.py`); a driven ship at 40 knots; saved, opened, copied; undo after each. Seconds a picture and memory, all on.

# 1011d – Roads and rails

`core/roads.py` is changed by four. A motorway with an interchange, a track that crosses it above, below and on the level, a yard, a road pinned by hand (0989) beside a slip road (0629f), lorries that drive all of it (1006b). Slopes to 6 %, left-hand traffic. No ground through a road, no pier on a road or a track, clear height under each bridge read back from what is drawn.

# 1011e – Vehicles

Every kind, at each distance, Random 200 times: builds, no two things in one place, wheels on the ground, the width that is said is the width that is there, doors outward. Two tasks that raise the same version number or write the same list: which number is right in the end? 1006a's list of shapes, made again on the whole.
