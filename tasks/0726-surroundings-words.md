# 0726 – Surroundings words

**Who:** worker · **Status:** open – can start · **Branch:** `task/0726-surroundings-words` or the session's
**Started by:** lead, 15 Dec 2026 (0666 "Words" row; 0699 and 0621f have merged) · **Model:** Sonnet · effort Low
**Area (files you own):** tooltips of the picked door's fields in `blender/props.py`; `docs/guide/100-scene/070-workshop-doors.md`, `030-surroundings.md`; `core/functions/scene.py`
(`scene.sea_more` only); `core/workshop.py` (two problem lines in `check`)
**Waits for:** nothing. `core/workshop.py`: 0625a and 0630a are in the merge queue and change it – do your two lines last, after merging `main`

**Running beside it (15 Dec 23:30):** TASKS.md's lane line "Wave 15 Dec – who runs beside whom" and its end "Group of 15 Dec 23:30".
In a file two tasks share, change only the functions your Area names; whoever merges second merges `main` and keeps both
sides' intent.

## The rows

Read the proofs in `tasks/0666-review-surroundings-390-523.md` (doors B 0622b-1 / -2 / -3, page A 2, sea C 8). **Prove each on today's `main` first:** 0699 and 0700 changed the same pages, so some may be
done. A row that is done: say so and leave it.

1. Tooltip of the door's **Hinges** side: "seen from inside the room" is wrong when **Other side** is ticked. Say it so that it is right both ways.
2. Tooltip of **Swing**: what 180° does (the leaf goes 90 mm into its own wall, B 0622a-3). 0699's report says what was decided; the words follow it.
3. Guide, doors: "its joint keeps its name" – is it true now, for a door made again and for its style changed? Write what happens (`070-workshop-doors.md` line ~35).
4. Guide, surroundings: "under a second" for a change that 0666 measured slower on big models: give the measured range or drop the number.
5. `scene.sea_more` points at `hs`, which is no longer inside the **More** fold: its setting, title and guide link name what is in that fold today.
6. A **column section** the app does not know and a **roof light wider than its slope** are changed silently: one problem line each, naming what was typed and what is used (numbers
   with their kind, as the other problem lines do, so they show in the user's units).

## Done when

- rows 5 and 6 with a test that failed before; rows 1 – 4 read once more beside the app
- `tools/build_guide.py` and the guide tests pass; `changes/0726.md` (one or two lines)
- lane runs while building; ONE `[full run]`; queued and claimed as CLAUDE.md §2 on `main` says **at the moment your full run
  is green** (read §2 again then: the merge train of 0584e may be in force by that time); `main` contains your commit; the
  report below filled in (numbers with the machine they were measured on, runs needed, open points) and this row in TASKS.md
  set to done

## Report (filled in by the chat that did the task)

Done, 0.2.583. Rows 1, 2, 4, 5, 6 changed; rows 2 and 3 were mostly done by 0699 (checked on main).
- 1 Hinges tooltip: "seen from the side the door opens to" (inside, or outside with Other side).
- 2 Swing tooltip names the ~127° stop where the leaf meets the wall (0699's cap).
- 3 Guide: the joint you move keeps its name also through a Kind change (read `maker_doors.door_joints`); true today.
- 4 "Under a second" was not in the hall text; it said "also not on a big project": now says 3–4 s at 25,000 parts (0666's measurement, 4-core test machine).
- 5 `scene.sea_more` now points at `fetch` with a title of what the fold holds.
- 6 Two problem lines in `core/workshop.py` (unknown column section; roof lights wider than the slope, units-aware); test in `tests/test_workshop.py`.
Runs: one `[full run]` (red only on real-app `switch`, known flaky; one re-run green), catch-up green, main green. Open: none.
