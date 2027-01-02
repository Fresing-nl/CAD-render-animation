# 1051c – Two entries at one place settle themselves

- 2 Jan 21:47 UTC – The replay kept all 45,619 entries checked. Seven files now settle, 74 more stop. The report explains why. Next, finish the local and GitHub checks.

![Replay results across 1,994 merges](replay.jpg)

- 2 Jan 21:36 UTC – The first run stopped before testing. Recorded the missing time for the new file. All 38 tests passed again and the planner accepted it. Next, check the replacement run.

![Measured test time accepted by the planner](timing.jpg)

- 2 Jan 21:33 UTC – A change to the same check on different lines now shows both versions. All 55 driver tests passed. Next, check the full run and count the entries in the replay.

![Two edits to one check stay open](guard.jpg)

- 2 Jan 21:28 UTC – Both entries survive in all four places. Fixed hidden entries and names that overwrite helpers. All 95 independent cases passed both ways. Next, measure the final driver against the old one.

![How the driver treated competing entries](checks.jpg)

- 2 Jan 21:22 UTC – Replayed 1,994 merges. Both field lists stopped on new keys with different file lists. Next, test whole entries and leave doubtful cases for a person.

![Why the two field lists stopped](baseline.jpg)
