# 1031 – The finished ones brought together (31 Dec, lead)

**Why:** on 31 December at noon the train stood still: 0.2.745 had landed, and everything that was still finished had been sent back by a conflict of a few lines. One chat a part joins them, tests once, and they land together. The old chats of these tasks do nothing more.

| Part | What | Who · model | Starts |
| --- | --- | --- | --- |
| **a** | The small ones: 0886, 1013f, 1013g, 1023g, 1023i | second AI · GPT-6.3 Astra · Medium | **now** |
| **b** | Real places, all of them in one | worker · Opus · High | **now** |

**Rules for both:** a new branch from the newest `main`; the tasks' branches are merged into it, never pushed to. **One merge a time, in the order given;** after each: `python3 tools/merge_train.py --settle` (`--install-driver` once before the first), the task's own tests, then a commit with `[skip ci]`. Both sides of a conflict stay unless the brief says otherwise; what one side meant is read in its report, not guessed. A fault you find in a task is mended here with a test. Each task keeps its `changes/<task>.md` and gets its own row under Done. **One `[full run]` at the end**; a second one only after a red one.
**If one task will not fit within about an hour of work:** leave it out, say why, go on with the others.

# 1031a – The small ones

**Branch:** `task/1031a-small-ones` · every push `[skip ci]`, only the last one `[full run]` instead · do not queue: the lead does, with `--also`

1. `claude/affectionate-thompson-5ws5od` (**0886**). Clash: one list of panels in `tools/guide_screens.py`: both new names stay.
2. `task/1013f-server-files` (**1013f**), then `task/1013g-left-over-files` (**1013g**; it holds 0990b's text). Clash: `docs/COMPANY-USE.md` and its copy in `fresing_render/licenses/` (the two stay the same to the letter). `main`'s row 14 is the link for an AI app (0781); "Checks on this PC (loopback)" becomes **row 15**. Row 13 (own render server) says what 1013f **and** 1013g and 0990b say, once. "What never reaches the network" goes over in 1013g's "Local work", with `main`'s two exceptions, rows 13 and 14. References to row numbers are looked through.
3. `task/1023g-checker-better` (**1023g**): its `changes/1023d.md` has landed and goes; it gets none itself. **Two finds of others go in with it, a test each that fails before:** the checker turns a cylinder by the shortest way between two directions, so its eye leaves the pin once the crane slews (1023h, `_mobile`): it takes the pin's own axis along; and it takes a turn round Y the wrong way (1017k3, row 10: the roof lid must rise, the arm go forward).
4. `task/1023i-hook-has-room` (**1023i**). Clash with 1016b and others in `docs/guide/130-lifting.md`, `blender/lifting_path.py`, `blender/ui_lifting.py`: each hook with its own gear (1016b), and for each of them where its block cannot go (1023i). A test with two hooks and two different sets of gear.

(1022 goes in by its own chat, at the front.)

Report: what each clash was and how it was settled, one line each; "READY FOR THE LEAD: 1031a".

# 1031b – Real places, all of them in one

**Branch:** the session's · read `tasks/1007/l/REVIEW-2nd.md`, "Where the train must join the work" (the table of what must survive, line by line), and the reports named there
**First, on its own, at once:** **0863f** (`claude/nice-bell-ukoud4`, holds 0863c and 0863d) is green and clashes with `main` in three lines of `core/workshop_site.py`: `main` measures with `_shape_dist` and keeps `own` (0905g and others), 0863f leaves early when a point is far away (`self._away`). Both stay: the early way out first, then `main`'s measuring; check that the early way out also holds for `_shape_dist`'s shapes (a round outline). Your branch = `main` + 0863f, `[full run]`, queue **1031b's first half as 0863f** with `--also 0863c,0863d`. Do not wait for it: go on on a second branch that starts from it.

**Then, one after the other, on the second branch:**

| Order | Task | Branch | Mind |
| --- | --- | --- | --- |
| 1 | 1015a | `claude/wizardly-hamilton-edl371` | his OK is there; its newest commits (31 Dec, 06:16) already join 0863f and `main` 0.2.744: take them |
| 2 | 1021a, 1020a, 1021e | `task/1021e-edits-hold` (holds all three) | an edit by hand wins over a rule, always |
| 3 | 1025 | `task/1025-nothing-is-lost` | the two things below |
| 4 | 0850b | `claude/dazzling-tesla-0xmrza` | falls keep their place when the ground is made again |
| 5 | 1020b, 1020c | `task/1020b-along-the-street`, `task/1020c-the-land-between` | cores; **their one line each in the app now**, after 1015a's, off for a place that exists |
| 6 | 1020j | `task/1020j-first-mends` | |
| 7 | 0906b, 0906c | `claude/happy-carson-hpsg2t`, `claude/funny-archimedes-0xgkwd` | 0906c was tried with 0863f on 31 Dec: its report says what met. **0906b waits for his OK:** merge it last, so that it can stay out |

- **1025 and 1021e both guard edits.** One record, one rule. **1025's two things** (1007l, fault 1 and the weir): 1015a and 1025 store something under the same name `pieces`, so "Make it again" puts a hedge that was changed by hand back **without asking**: two names, both older forms read, also for a change made while the place is being built, over save, open and Undo; a waterfall counts once in the question. A test each that fails before.
- **After the last merge:** the page Real place in the real app; the three places of 0863c, the Dutch one of 0863f and one of 1007l's made again: seconds, memory, objects, longest standstill beside the numbers in their reports; the world check (1020a) on all five: its list, and what of it is new. Change ten things by hand in each, make it again, open it again: nothing lost, nothing asked twice.
- One `[full run]`, report, queue with `--also` for all that are in. What stayed out stands in the report's first line.

# 1031c – Gardens, yards, fences, streets and land, all in one (31 Dec, 15:40, lead)

**The owner, 31 Dec:** the garden layout goes in with today's things ("yes"); they are drawn again later by the way he picks in 1034.
**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Starts:** when 1031b's full run is green · **Branch:** `task/1031c-gardens-and-streets`, from `task/1031b-real-places` (or `main` when it has landed) · every push `[skip ci]`, the last one `[full run]`
1. **Merge in this order,** tests of the area after each: `task/1015g-gardens-fit-together` (it holds 1015c, d, e, f whole), `task/1028a-street-things`, `task/1028b-land-things`.
2. **What meets** (tried by the lead, 31 Dec): with 1031b only the guide `100-scene/097-real-place.md` (both texts stay), `compat/fields.json`, the stored tour (`merge_train.py --settle`). 1028a and b meet 1015g in `core/garden_things/__init__.py`: three shelves, each found by itself, no name twice; b also in `tools/colour_inventory.py` and `tests/test_garden_things.py`: all rows stay. The task file of 1028: `main`'s, with both reports.
3. **Names, places, sizes and choices of every thing are kept as they are:** 1034 replaces only how a thing is drawn. Say in `tasks/1015/THINGS-API.md` which call that is, so that one file a thing can be exchanged.
4. **Used by 1031b's streets and land** (1020b, c ask for things by name): each name they ask for is found now; what is still missing stands in the report.
5. One real place made with everything on: seconds, objects, memory beside 1031b's numbers; no thing in another, in a door, on a road or in water (1020a's check).
"READY FOR THE LEAD: 1031c". The lead queues it with `--also 1015c,1015d,1015e,1015f,1015g,1028a,1028b`.

---

## Reports

### 1031b, first half: 0863f with 0863c and 0863d on `main` (31 Dec 2026, Opus · High)

In: 0863c, 0863d, 0863f, on `main` 0.2.746. Queued by itself; the rest of 1031b follows on its own branch.

- **One clash of meaning:** `core/workshop_site.BuildingStamp.shape`. 0863c gave it an early way out for a house far away (speed), `main` had
  0834i's measuring beside a street. Both stay, the early way out first; a new test compares the two ways point by point.
- **Checked here:** the 13 test files of the three tasks, all green. The test of a square kilometre of town in ten seconds is red on this
  machine when other programs run and green alone.
- **Runs:** one `[full run]` (52967075365). One piece was red once: `test_server_0990b`, random interruption no. 90 of the server's films. The change
  touches none of the files it uses. The same test was green on this machine, and that one job was green when run again. It fails at random: worth a look.
- **Not tried:** the Dutch roof service itself (as 0863f's report says), Windows by hand, a graphics card.
