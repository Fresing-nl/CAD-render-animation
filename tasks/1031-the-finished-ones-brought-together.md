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

### 1031a · The small finished ones brought together · 31 Dec 2026

All five branches joined in order on `task/1031a-small-ones` from `5d6618620`. The updated brief leaves 1022 to its own chat. Only the running row went to main. No queue or merge into main. [Progress](1031/a/PROGRESS.md).

- **0886** · Kept both `run_panel` and `vehicle_cab_panel` in the picture tool and regenerated the tour list.
- **1013f** · Kept the file review, resume and receipt rules together in row 13, the AI link in 14 and loopback in 15. Local work names both exceptions. Kept the 0990b report and the other reports once each.
- **1013g** · Already partly in 1013f. Kept the final receipt wording, including indefinite retention until confirmation and seven days only for unused project files. Checked references and compared both company pages byte for byte.
- **1023g** · Kept all reports and left the landed 1023d change note out. The cylinder follows the barrel pin frame through slew. Named Y hinges match the maker and explicit axes keep their right-handed turns. No change note for the tool.
- **1023i** · Kept the cable and landing checks, raised the stored check rules from 3 to 4, kept specific stale reasons and added hook room to the panel and guide. Each tandem hook keeps its own gear and checks its block and rope against its own crane. The event goes to the first overlap found. The shared load still needs a separate check.

**Local results** · Linux, Blender 5.2.3 Python module. 153 cab, truck and tour tests, 47 server and Client view checks, 31 privacy and About checks, 104 checker and rope tests, 39 lift path and tandem tests, and 10 guide source tests passed across runs. Guide built. The backup test needed writable settings and the server app tests needed loopback and an isolated queue.

**Before and after** · The KB-20 cylinder twisted on a 90° slew, the roof lid fell, and an explicit axis raised TypeError. All three tests now pass. With 40.50 kg of chain on West and 3.51 kg of wire on East, the tandem check missed a crossbar on East. It now flags only East and records the slider position. A rules-3 result stayed valid on main and now asks for a new check.

**Repeat checks** · Settle ran after every merge. On the two server merges it flagged local key counts in crane and workshop_crane. Rebuilding both sets on untouched main and the merged code gave identical files. Kept main’s recorded curves. The whole drag step exceeded 10% twice, while the plan’s work stayed under 5%. On the same four cores the branch passed at 9.48 / 10.22 ms without / with the plan (own work 0.224 ms), main failed at 10.04 / 11.91 ms. Thresholds unchanged.

**Handoff** · [Full run on the branch](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/tests.yml?query=branch%3Atask%2F1031a-small-ones). The report travels with the full run. No local Windows or GPU check. Codex on GPT-6, requested GPT-6.3 Astra · Medium. The exact picker label and effort are unavailable here. Medium suited the merges. No subagents.

**After [the first full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52975889546)** · Three integration faults. No raised tolerances or added exceptions.

- **Suite 6** · Check and the plan sheet now run the same hook search and show the same event. The two-hook sheet test first missed East at 37.44%. It now agrees, as do all five sea cases and 13 sheet tests. In the quay example at 0% the drawn rope meshes intersect the extensions on both pedestal cranes (66 and 48 overlapping face pairs). The warnings stay.
- **Suite 65** · The square-front hatch went 8.14 mm into the cowl lip. Moved its hinge forward 30 mm. The sweep and a new triangle test pass. All three Close-up cab sizes cleared the lip at every degree from 0 to 100.
- **Suite 57** · The new checker found a jet pipe going through a solid clamp and folded faces at the pump unions and girder elbows. Cut a seat for the pipe and gave the bends room. The 14 ship repair tests pass, including the pipe on deck, out and digging.
- **Windows install** · Timed out at 15 minutes without a self-test report. No change to Windows or CI. The second full run repeats it along with the three corrected suites. All 27 dredger tests also passed locally and the guide rebuilt.

**Evening return · 31 Dec 2026** · Joined main through `39bda1c55` (0.2.752) on the same branch. The newer truck work had landed since the 0.2.750 note.

- **Company use** · Kept 1031b’s real place and photo settings, row 12, the combined server rules in 13, AI link in 14 and loopback in 15. Checked every numbered row and both copies byte for byte.
- **Client view** · Kept the picture support and plant region dialogs together with server confirmation. The workspace count includes both Real place Cancel and server confirmation.
- **Truck parts and rig** · Kept the split cab cache key, both axle leaders, fifth wheel, cab and door parents. The loaded outfit test finds all five extra cab parts among 39 tractor parts, plus 18 trailer parts.
- **Cab assembly** · Kept the room survey, driving side, engine room, slots and Full detail with the moving panels and springs on each cab.
- **Hoses** · The round cab went 5 mm into the new fan shroud. Routed five lines per cab and attached both clips. Tests now include the ends, supports and 21 positions. A separate 201-point check on six Normal layouts found at least 11.85 mm clear, at most 7.28% length error. Limits unchanged.
- **Stored tour and reports** · Rebuilt the shared lists with `merge_train.py --settle`, kept both 1031 reports and all six Done rows.

**Evening results** · Linux with Blender 5.2.3. All 43 cab geometry tests and 11 Blender cab, truck and loaded size checks passed with the final supports. The rig, hinge, panel and tour checks passed too. Of 218 workspace, checker, lifting and dredger tests, 217 passed together. The drag ratio reached 1.114 under load against a limit of 1.10. The isolated retry passed at 10.70 / 11.66 ms without / with the plan. Of 107 server and privacy tests, 105 passed together. The render timeout and job takeover both passed on retry. No limits changed.

**Handoff** · Local precheck passed after committing the merge. Before that it read the old base and treated the tour's `next` as a number. The release API was unavailable here, so versions were compared against main. One [full run for this return](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/tests.yml?query=branch%3Atask%2F1031a-small-ones). The lead checks the GitHub verdict, queues and merges. Only the running row went directly to main. Codex on GPT-6, requested GPT-6.3 Astra · Medium. The exact model picker and effort are unavailable here. Medium suited the merge, High would suit the extra clearance work. No subagents.

### 1031b, first half: 0863f with 0863c and 0863d on `main` (31 Dec 2026, Opus · High)

In: 0863c, 0863d, 0863f, on `main` 0.2.746. Queued by itself; the rest of 1031b follows on its own branch.

- **One clash of meaning:** `core/workshop_site.BuildingStamp.shape`. 0863c gave it an early way out for a house far away (speed), `main` had
  0834i's measuring beside a street. Both stay, the early way out first; a new test compares the two ways point by point.
- **Checked here:** the 13 test files of the three tasks, all green. The test of a square kilometre of town in ten seconds is red on this
  machine when other programs run and green alone.
- **Runs:** one `[full run]` (52967075365). One piece was red once: `test_server_0990b`, random interruption no. 90 of the server's films. The change
  touches none of the files it uses. The same test was green on this machine, and that one job was green when run again. It fails at random: worth a look.
- **Not tried:** the Dutch roof service itself (as 0863f's report says), Windows by hand, a graphics card.

### 1031b: the rest, all of them in one (31 Dec 2026, Opus · High)

**Out: 0906b ("Railways" in Real place). His OK on its pictures is still open on `main`; its branch `claude/happy-carson-hpsg2t` is untouched and goes in alone.
Everything else is in:** 1015a, 1021a, 1020a, 1021e, 1025, 0850b, 1020b, 1020c, 1020j, 0906c, in that order, on `main` 0.2.747. Of 1020b and 1020c the app cannot
draw bins, street cabinets, skips, car parks and the lines of sports grounds yet: the page counts them under "Not drawn yet" (1028a).

**New in the app** (page Real place, box 4 Make, both off, a place that stands stays as it is): **Street things** (Off, Few, Usual, Many) and **Land in detail**.
Ditches, tracks and crops are written into the ground, fences stand as pieces that can be changed, lamps, signs, cars, bollards and single trees are one object each.
A PC check line, a guide section with a picture, a new picture of the page. No tour stop of its own.

**Where the tasks met, and how it was settled**
- *One word for two things.* 1015a and 1025 both kept a record called `pieces` in the project, with different contents. Now `extras`, `pieces` and `falls`; both older
  forms are read. Tests: a hedge made higher is asked about while the place is built, after saving and opening and after Undo; a weir counts once.
- *Houses and streets.* 1021a (written before 0834i) put a house back without telling it which ground it stands on. After saving and opening, its bank ran over the
  street: 1,156 ground points, up to 0.58 m. Mended, and a copied ground now has its own houses. 1021e's test of 5,000 rows found it; a second test holds the copy.
- *Falls and 3D page.* The page takes both 0850b's falls and 1015a's pieces. Trees of the new choices stay off it: 17 of them would fill it.
- *0906c without 0906b.* Its reader and maker are in, nothing asks ProRail for anything yet.
- *Found while building the two choices:* a field's ground was worked out but not written down (a test found it); two of about 700 lamps on a steep hill stood 21 and
  37 cm in the bank (the world check found one). Both mended, each with a test.

**The five places** (invented; web machine, 4 cores, no graphics card, Blender as a module, one at a time). 0863c's report has times for other squares only, so "before"
is the same place made with 0863f's code of today.

| Place | Seconds: before → now → both choices on | Longest standstill (s) | Most memory (GB) | Objects |
| --- | --- | --- | --- | --- |
| Village 700 m, 301 buildings (0863c) | 23 → 29 → 34 | 1.0 → 1.1 → 2.0 | 1.9 → 1.9 → 2.0 | 2,087 → 2,361 → 3,206 |
| Harbour 900 m (0863c) | 10 → 11 → 15 | 0.8 → 0.8 → 1.1 | 1.8 → 1.8 → 1.9 | 430 → 437 → 1,066 |
| Dunes 900 m (0863c) | 15 → 16 → 18 | 0.9 → 1.0 → 1.0 | 2.1 → 2.1 → 2.4 | 611 → 646 → 732 |
| Dutch dyke village 460 m, 40 true roofs (0863f) | 12 → 13 → 15 | 1.4 → 1.4 → 1.4 | 1.5 → 1.5 → 1.5 | 484 → 517 → 654 |
| Village on a hill 700 m (1007l) | 25 → 31 → 36 | 1.2 → 1.2 → 1.9 | 1.9 → 1.9 → 2.0 | 2,087 → 2,361 → 3,206 |

**The world check on them** (both choices off → on; numbers of findings; 1007l's table in brackets)
| Place | Off | On | New when on |
| --- | --- | --- | --- |
| Village | 11 (9) | 2 (3) | two like cars in sight of each other |
| Harbour | 13 (13) | 31 (33) | 21 pairs of like cars, 8 rows of cars at even distances |
| Dunes | 2 (2) | 1 (1) | two like cars |
| Dyke village | 8 | 5 | nothing |
| Hill | 11 (10) | 2 (22) | two like cars |

1007l's 19 feet above or under the pavement on the hill are gone, and the two fruit trees 11 cm apart. Left as found: six like roofs in a row (village, hill); in the
dyke village a house of the invented map stands across its street. The like cars in the harbour are the planner's choice: 1020k.

**Ten changes by hand in each place** (both choices on): a building moved, one taken away, a wall coloured, a wall deleted, a hedge made higher or a piece removed, a
street coloured, the ground raised, a track added, plants rubbed out, a lamp or tree moved; the harbour has no plants: one more thing deleted; the hill also a weir.
Saved and opened: all there, the same question. Make it again: asked once. **Keep mine**: nothing lost. **Put it down anyway**: a new place, nothing asked after it,
also after saving and opening. The Dutch place was made again without the page's question (its data does not come through the page here). One fault found: a deleted
lamp was not named once a building had changed too (mended, with a test; the question itself came).

**Checked here:** the page in the real app 34 of 34 (4.8 min; both new choices stand in box 4, a look at the picture); about 60 test files of the joined
tasks; `test_map_to_pieces` "ten seconds" and `test_nasty_rails` "one line" are red with other programs running and green alone. PC check line `maker.place_things`: OK, 28 s.
**Not tried:** Windows by hand, a graphics card, a real fetch, 4 km² with both choices on (a place takes 4,000 loose things, the page says the rest).

**Full runs:** 52975995856 stopped by hand's own next push (the lamp not named, above). 52976832565 red in two pieces: the app's own search did not find the new guide
section by its question (mine: its words were missing in `docs/SEARCH-WORDS.md`), and the lifting-gear canvas drew 190 pieces in 157.6 ms where 150 is allowed (by the
clock; nothing of it is changed here). 52981074797: green, no job run again.

**For others:** 1020k (planners): like cars in a row; the hedge of an orchard. 1028a draws bins, cabinets, skips, car parks, sports lines: add the kind in
`core/place_things.py` (`LATER` → a shape) and `blender/maker_things.py`. 0906b: merge `main`, its tick belongs beside the two new ones in box 4.
**Model and effort:** right; no subagents. Branches that can go once this has landed: those named in the rows of the joined tasks, but not `claude/happy-carson-hpsg2t`.

### 1031c – Gardens, yards, fences and street things in one (31 Dec 2026)

[Progress and pictures](1031/c/PROGRESS.md) · [Drawing calls for 1034](1015/THINGS-API.md) · [Repeat the village check](1031/c/village.py)

Started at 1031b `7fcb2ac4c` (green run 52981074797) with the brief from main. Joined 1015g `71277f673` including c, d, e and f,
then 1028a `5758b2644`, then 1028b `b38c2675e`. Settled and tested each in turn. All seven are in. Both guide passages, both uses
of `fr_tone`, the tour and the colour inventory are together. Kept main's 1028 brief and both reports. The land branch had a design
note, so its handover records what was verified here. Each task has its own Done row. Kept the existing change notes and covered
1015c, 1015e and 1028a in the 1031c note.

**What fits together**

- The garden, street and land shelves have 68, 44 and 53 names. Each can be read separately. The combined reader rejects duplicates.
  The 75 yard things keep their own reader. Five names occur in both readers (`bollard`, `shelter`, `site_hut`, `cone`, `picnic_table`).
  The reader selects the right drawing. A street lamp had displaced a small garden lamp in a tidy garden. The recipe keeps its garden lamp.
- The [street](1020/STREET-API.md) and [land](1020/LAND-API.md) planners resolve all 12 and 9 requested kinds respectively.
  The request carries the drawing and its choices as plain data. Planning also works without Blender. A street bench and a wayside bench
  keep their own drawings. Only the planners' fitted pieces go into the scene. A request still needs a safe position and direction.
- The maker now draws fitted bins, cabinets and skips. Equal models share a mesh. Their colour and wear stay on each object.
  The planner reserves room for the whole outline, including after an edit. Two bins that fit in the Netherlands would have put
  two Japanese cages through each other. The test now leaves room for one cage. The sizes, positions and choices of the models stay intact.
- **Still missing** are the maker's car parks and sports lines, which it counts as undrawn. The sign models carry 30, 50 and 80.
  A different mapped limit has no drawing. Barley, oats, rice and soy in the crop table have no model. They keep their painted fields.
  Unsupported values give an empty `ask` (`None`), so no other crop or speed is shown. Drawing replacements belong to 1034.

**The 700 m village** has 301 buildings. Gardens and land were on, with the usual amount of street furniture, as in 1031b.
The two local rows use the same offline map, script and Linux machine with four CPU cores and Blender 5.2.3 as a Python module.
Each ran in a fresh process. Other checks shared the machine, so the times are indicative. Peak memory is for the process at the end of the build.

| Build | Seconds | Objects | Peak memory | Longest step |
| --- | ---: | ---: | ---: | ---: |
| 1031b as published | 34 | 3,206 | 2.0 GB | 2.0 s |
| 1031b repeated here | 112.87 | 3,206 | 1,890.8 MiB | 5.37 s |
| 1031c here | 112.22 | 3,298 | 3,146.1 MiB | 5.76 s |

Peak memory rose by 1,255.3 MiB. It was already 3,168.3 MiB in a separate build after 1015g, before the street and land shelves.

**For 1020l, evening measurement.** The peak comes in `make_place._after`, at the end of “Sky, sea and cameras”.
Both builds reached it between the 0.995 progress update and the call to `surroundings.refresh_ground`.
That call added nothing to the peak. The difference was already present when the scene went into the project.

Same offline village again on Linux with Blender 5.2.3. Main 0.2.752 took 107.77 s for 3,206 objects and this branch
took 118.28 s for 3,298. Other tests shared the four CPU cores. Each column gives the process peak so far in MiB.

| Last step completed | Main 0.2.752 | 1031c |
| --- | ---: | ---: |
| Plan plants | 739.7 | 739.9 |
| Plan streets, including garden shapes | 739.7 | 1,466.1 |
| Build streets | 848.7 | 1,661.6 |
| Build bridges, quays, fences and gardens | 858.7 | 2,144.8 |
| Put the scene in the project | 1,181.7 | 2,474.5 |
| Update the view layer | 1,671.1 | 2,940.1 |
| Finish sky, sea and cameras | 1,860.0 | 3,144.6 |

The first large difference appears in `place_fit.work_out` under “streets”, where the planner also builds the garden
shapes. In a separate run without Blender,
the peak went from 322.5 MiB just before the first `extra_pieces.shape` call to 1,040.5 MiB by the start of “water”.
On main it stayed at 319.9 MiB through that loop.

The shape arrays still held by the plan total 872.9 MiB here against 53.9 MiB on main. Gardens with hedges alone
account for 825.6 MiB against 10.0 MiB, including 820.9 MiB at Normal detail in this build. These are sums of array
sizes, separate from the process peaks. No memory changes here. Run `python3 tasks/1031/c/village.py` in a fresh
Linux Blender Python environment to see the peaks at the planner and scene steps and the five largest groups of shapes.

The 92 extra objects are 70 bins and 22 cabinets. There was no skip in this village. 1020a checked the scene with all 933 loose
objects at their actual positions and 100 views. No overlap, blocked door, road obstruction or object in water was reported.
The same two warnings appeared in both builds. Two cars on Church Lane share a pose and six roofs repeat in a row.

**Local checks**

- After 1015g, 998 tests passed across gardens, yards, fences, Blender meshes, place extras, stress cases and compatibility.
  This includes the Dutch example rerun with its local server. The standalone Blender 5.2.3 test was skipped here.
  Its child script ran separately in the Blender module with all 21 checks passing, including Undo, Redo, save and reopen.
- After 1028a, 287 street, garden and layout checks passed. After 1028b, 57 land and eight shared checks passed.
  Repeated the 18 compatibility checks and the Undo script. The guide built with both sections.
- The joined planners and maker passed seven catalogue, 16 street, 29 land and ten scene and placement tests.
  Checked all 17 profiles including the default against the street requests and the three fitted models.

**Evening follow-up, 31 Dec**

The first full run (52994111789) stopped in precheck for missing test times. Merged main 0.2.752 (`8bf314264`)
into this branch. The tour and PC check keep their 0.2.750 introductions and the dry stone wall example with age 0.8.
Regenerated the shared records. Both PC checks passed in Blender 5.2.3 on Linux with CPU renders. The garden check
found 108 gardens, 45 with a shed. The street and land check found 250 things including 46 cars and 41 lamps.
The `real_place_pieces` tour stop passed its Go and check test.

After the merge, the full-run timing check named 12 new files. `ci_status.py --time` ran all 978 tests successfully
and recorded 2 to 192 seconds per file. The timing check now finds no missing time on this branch. Its remaining
warnings concern files already on main. Another 49 planner and scene tests passed, including changing one fence,
moving a lamp, saving, reopening, rebuilding and removing the place.

The local precheck passed in full mode with 174 jobs planned. The timing check was also called with the branch
name and `[full run]`, as it is on GitHub.

**For the lead** the second full run is on `task/1031c-gardens-and-streets`. No local Windows, GPU or live map test.
The train owns version and tour stamps. Once green, use `--also 1015c,1015d,1015e,1015f,1015g,1028a,1028b`. This worker did not queue or merge into main.

**Model and effort** requested GPT-6.3 Astra · High. The session identifies itself as GPT-6 Codex and does not expose
the picker variant or effort. High was appropriate for the geometry and compatibility checks. No subagents.
