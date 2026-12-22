# 0829 – Independent review of what was merged from 0.2.594 on (0829a – 0829c, findings only)

**Who:** three workers side by side · **Model:** Opus · effort Medium · **Status:** open – all three can start
**Started by:** lead, 22 Dec 2026. The second AI's review after each merge (CLAUDE.md, "Saving usage") has not run once: no `REVIEW-2nd.md` exists. The owner has usage to spare this week.
**Area:** findings only: `tasks/0829/<a|b|c>/`, this file, the TASKS.md row. No app code, no version, no `[full run]`; pushes `[skip ci]`.

## The three parts

| Part | Merged tasks | Look hardest at |
| --- | --- | --- |
| **0829a Lifting and cranes** | 0655a – e, 0657a – d, 0735, 0748, 0807a, 0812, 0816, 0817, 0623d, 0813 and 0824 once merged | **a rating or a check that reads too good.** Hand calculations with sources, not the app's own functions; the gear window, the sheet and the 3D page say the same number |
| **0829b Places** | 0624a – d, 0625a – d, 0628a – c, 0629a – c, 0630a – b, 0632, 0638, 0797, 0801, 0802, 0814 | undo after every tool, save and open, a model of 25,000 parts, two tools after each other, the picture against the 3D view |
| **0829c App and motion** | 0751 – 0754, 0759 – 0762, 0767 – 0769, 0776 – 0780, 0783 – 0787, 0790 – 0792, 0809 – 0811, 0821 – 0823, 0532e | crashes, lost work, Windows-only paths, the merge train's tools, files saved half way, the Client view's lock |

Take only what is on `main` when you start. A task that is not merged yet: leave it out and say so.

## How (as 0551 and 0668)

1. Per merge: its report, its diff, its open points. Then hunt for wrong results, actions that touch every part, undo faults, words that promise something else, missing guide / tour / PC-check entries, saved fields not in `fields.json`.
2. **Prove each finding** with a small test, a real-app script or the shortest repeat. Not proven = "suspected", in a list of its own.
3. Check that a later merge has not repaired it already. Known open points of a report are no new findings: count them, do not repeat them.
4. At most 2 helper agents, each on merges it reads fresh. Repeat the worst findings yourself.
5. Worst first: 1 wrong result or lost work · 2 crash · 3 slow · 4 words and small things.

## Done when (each part)

- [ ] **In short** for the owner, at most 10 lines
- [ ] findings with proof, scripts and outputs in `tasks/0829/<part>/`
- [ ] fix rows grouped by file set: title, files, waits for, model · effort, so the lead can brief them side by side
- [ ] what was reviewed and what not

---

## Report – 0829a (each part adds its own section)

**Status:** done – findings (22 Dec 2026). Run on `main` as of 0.2.637, on the 4-core web machine (Blender as a Python
module, and real Blender in the background for undo and save; no windowed app). `main` got no app change while this ran.

### In short

1. **The lift plan's own checks (C2 – C4) are right about load and contingency, but the gear window and the sheet's gear list can be too good.** Four causes; the worst runs show a green tick or amber where the plan or a hand calculation says red.
2. They leave out the **contingency**, the real **sling angle and hitch** round a part, the **spreader's own mass**, and the loss from a **shackle pulled sideways** (that last one the plan leaves out too).
3. The gear window keeps its **old green tick after the load's mass changes** (3 t → 12 t).
4. A **sling table written in kg or lb** is read as tonnes: 500 kg becomes 500 t. Only a file not made by the app.
5. **At sea** neither plan nor sheet says that the ship's motion is not in the numbers.
6. **Overhead crane:** the Simple page's default hall puts the runway across its own roller doors (4.4 m door, 2.55 m free) and says "Fits.". Lift and move is not worked out again when the hall changes.
7. **Saving a sling table can replace another one** of the same name, or a colleague's newer version, without asking.
8. Held up: 20,000 random gear sets against a separate hand calculation, the gear on the 3D page (0.17 mm), all tools on a moving ship (0.01 mm).
9. No crash in normal use. 22 findings, 9 fix rows below. **Until row A is in: trust the plan's rows, not the tick in the gear window – and for a shackle pulled sideways, Put on's words.**

### Findings, worst first

"Repeated" = found by a helper agent and run again by me. Scripts with their output beside them: `tasks/0829/a/`.

**Class 1 – a rating or check that reads too good**

| # | What | Numbers | Where | Proof |
| --- | --- | --- | --- | --- |
| 1 | **Contingency is not in the gear window or the sheet's gear list** – the guide says the load's mass is multiplied by it, and that the window is never greener than the sheet | Box 6 t, two 5 t slings at ~45°, contingency 1.3: window and list 86 % (amber); the plan's C2 on the same sheet **111 % red**. At 1.0 all say 86 % | `gear_window.py` `_load_input`, `lifting_plan.py` `gear_of` | `ratings/out_contingency.txt` |
| 2 | **Slings round a part: the window does not use the real angle and hitch** (`solve` passes no `hitch`, Put on stores no angles) | Pipe 1.15 t in one basket, sling 0.75 t × 2.5 m: window "Rating 1.50 t", 77 % green; list 1.05 t, **110 %**; plan C4 **110 % red** | `gear_nodes.py` `solve`, `gear_window.py` `put_on_wraps` | `ratings/out_basket.txt` |
| 3 | **A spreader's own mass is not counted for the gear above it** | One 5 t leg above, load 4.9 t: app 98 %; by hand 105 % (SB-10), 120 % (SB-25), 126 % (LF-20), 150 % (SB-50) | `core/lifting_set.py` `rate` | `ratings/out_own_mass.txt` |
| 4 | **A shackle pulled sideways**: the loss is only in Put on's words, not in the window's tick, the list or the plan's C4 | Box 3.6 t: Put on "carries 3.33 t – less than the load's 3.60 t"; window 4.75 t, 76 % green; list the same; C4 54 % ok | `gear_window.py`, `lifting_plan.py`, `lifting_rig.py` / `lifting_hang.py` `checks` | `ratings/out_side_load.txt` |
| 5 | **The window keeps its old tick when the load's mass changes** | 3 t → 12 t: still "Rating 7.00 t · load 3 t", green; the sheet uses 12 t; solved again: red | `lifting.load_changed` never solves the gear again | `ratings/out_mass_changed.txt` |
| 6 | **A sling table's units are ignored** (repeated). The app itself always writes t | 500 kg → 500 t, 900 lb → 900 t. Two such 0.5 t slings choked: 2.80 t; by hand 1.4 × 0.5 × 0.8 = 0.56 t | `core/sling_standard.py` `problems`, `read` | `page_sea_tables/t1_tables_core.txt` A, `t2_tables_app.txt` 3 |
| 7 | **At sea, nothing says dynamic load is left out** (repeated). The offshore checks are planned (study 0616); the missing sentence is the finding – `NOT_DONE` names it but is never shown | Rough sea: hook heaves 1.16 m, up to 6 % of g; every row and sheet line the same as on a still sea | `core/lifting.py` `NOT_DONE`, `LEAVES_OUT` | `page_sea_tables/s1_sea_plan.txt` |
| 8 | **Check along the path misses the ship's motion in the clearance** (repeated); its result also reads as out of date at another frame | Path check 3.17 m amber; the pose shown reaches **2.96 m red** at frame 37 (3.05 m needed) | `blender/lifting_path.py` `check`, `_key_now` | `page_sea_tables/s2_clearance_at_sea.txt` |

**Class 1 – overhead crane says "Fits." when it does not**

| # | What | Numbers | Where | Proof |
| --- | --- | --- | --- | --- |
| 9 | **The runway stands across the roller doors** in the Simple page's own hall with Overhead crane ticked (repeated) | 30 × 20 m, eaves 6 (default): door 4.0 × 4.4 m, beam at 2.55 m, bracket at 1.59 m. Eaves 7: 3.55 m. 24 × 12 m: 3.20 m | `core/workshop_runway.py` `_plan_runway`, `maker_simple.py` | `cranes/simple_page.txt` |
| 10 | **Lift and move goes stale when the hall changes** (repeated) | Hook ended at 3.00 m over a 2.50 m machine; eaves 8 → 6 m: 1.00 m, **1.5 m inside it**; a wall moved 6 m: 6 m beside it | `maker_cranes.py`, `workshop_crane.py` `lift_rows` | `cranes/hall_edit.txt` |
| 11 | **"to over the machine" when the hook cannot get there** | Machine 5 m high, eaves 6 m: hook ends 0.59 m below its top; machine outside the hall: 14.13 m away | `lift_rows`, `maker_cranes.py` `lift_points` | `cranes/in_blender.txt` C |
| 12 | **Add crane twice in one room: two cranes inside each other** (repeated) | Same rails, same height, same place; no word about it | `ops_maker_cranes.py`, `core/workshop_runway.py` `plan` | `cranes/two_cranes.txt` 2 |
| 13 | **An open sectional door runs through the crane** | Eaves 6, door 4.2 m, 10 t: the door lies at 4.63 m, through girders and hook block. Clear at 7 / 4.2 and 8 / 5.0 m. (Door taken as a flat 6 cm slab) | `core/workshop_runway.py`, `core/workshop_doors.py` | `cranes/door_and_crane.txt` |
| 14 | **The new hook plates show more than the drawn rope lifts** – the plate is the chart's maximum, as 0807a's brief asked; the number of falls is older | KB-200: plate 52 t, winch and falls about 4.8 t; AT-500: 500 / 117 t. All 12 classes at 9 – 54 %. (Rope strength from the usual formula, not looked up) | `lifting_model/equipment.py`, `hooks.py` `load_words` | `cranes/reeving.txt` |

**Class 1 – lost work, sling tables** (all repeated)

| # | What | Numbers | Where | Proof |
| --- | --- | --- | --- | --- |
| 15 | **Save replaces another item of the same name without asking** | Every new table is called "My slings"; a spreader "Yoke 12" was replaced by a table "Yoke 12" | `core/sling_draft.py` `save` | `t1` C, `t2` 1 |
| 16 | **Two people on one table: the last save wins, the version goes down** | v4 → v2, width 48 back to 45, no word | `core/sling_draft.py` `next_version`, `save` | `t1` C |
| 17 | **"Save a separate table" keeps the old table's identity** | Choosing Company A gives Company B; A's slings are offered B as "newer" | `ops_sling_tables.py`, `core/sling_draft.py` | `t1` C |
| 18 | **Automatic takes the table with the highest version, not the first** as Settings says | Saving Alpha twice switches the colours from Beta to Alpha | `core/sling_standard.py` `choose` | `t1` D |

**Classes 2 – 4**

| # | Class | What | Proof |
| --- | --- | --- | --- |
| 19 | 2 (contrived, partly older) | One broken file (a 400-digit number, or JSON nested very deep) stops the whole lifting library, cranes too: `core/lifting_library.py` `read_item` (repeated) | `t1` B, `t2` 5 |
| 20 | 4 | The Size list offers sizes the button refuses: 8 of 10 US sizes converted from lb, and 32.1 t typed in the window: `ops_gear.py` (repeated) | `t2` 4 |
| 21 | 4 / 3 | Open… and New table drop unsaved edits without a word; each redraw of the table window writes and deletes 2 small files in the folder (repeated) | `t2` 2, 6 |
| 22 | 4 | The overhead crane's plate can round up (4.996 t → "5 t"; repeated), and a table row may be labelled with another WLL than its own ("2 t · 5 t · 50 mm") | `two_cranes` 3, `t1` F |

Findings 1 – 5 mostly sit in code from before 0.2.594 (0546, 0547, 0604), but break what 0689, 0812, 0816 and the guide promise.

### Suspected (read, not proven)

- Baskets with legs at 45 – 60° from vertical may read up to 2× too good in the window, and chokes tighter than 120° too: same cause as 2.
- The rule for 3 / 4 legs changed in the panel may leave the old tick, as in 5.
- A lift with several cranes never rates slings or shackles, and nothing says "not checked".
- A piece without a WLL is skipped in the rating without a word.
- A library sling given another Size keeps its old name and kg/m (`page_sea_tables/t3_library_sling.txt`; the app may never make such a set).
- A machine taller than the girder is hit by the travelling bridge; no check of crane against machine was found.

### Held up

- Rating: 20,000 random sets against separate hand rules (`ratings/hand_vs_rate.py`): 19,973 not too good; the other 27 are all "two slings in one line", task 0824's known point. The same check on the rating before 0816 caught 105 of 2,000, so it does find faults. It holds no spreader mass, basket or side pull: those are findings 2 – 4.
- By hand: a basket's hang and the plan's C2 / C4 with contingency. A set with two starts is refused in words.
- 3D page: gear within 0.17 mm of Blender at four slider places, also exported from a rough sea; two-crane shares equal the app's.
- At sea: every tool tried on a moving deck within 0.01 mm of the still sea; the hung load never wrongly out of date.
- Overhead crane: two cranes on one runway stay apart (closest 0.29 m), hook heights within 1 cm, undo / redo, save and reopen, remove.
- Sling tables: NaN, empty, half and binary files, negative WLL and read-only folders are refused in words.
- Tests run: `test_compat_fields`, `test_functions`, `test_lifting_shackled_0812`, `_0816`, `test_lifting_across`: 505 passed.

### Known open points of the reports (counted, not repeated)

About 60: 0655a – e 15, 0657a – d 4, 0735 7 (one repaired by 0817), 0748 4, 0807a 9, 0812 3 and 0816 4 (one of 0812's repaired by 0816), 0817 5, 0623d 3 plus 7 of 0623 / 0623a.

### Fix rows for the lead

| Row | Title | Findings | Files | Waits for | Model · effort |
| --- | --- | --- | --- | --- | --- |
| **A** (first) | The gear window and the sheet's list say what the plan says: contingency, real angles and hitch, side pull, solved again when load or rule changes | 1, 2, 4 (window + list), 5 | `gear_nodes.py`, `gear_window.py`, `lifting_plan.py`, `lifting.py`, `core/lifting_gear_list.py` | 0824 (same rating) | Opus · High |
| **B** | A spreader's own mass counts for the gear above it | 3 | `core/lifting_set.py` | 0824 (same file) | Opus · Medium |
| **C** | A shackle pulled sideways in the plan's C4 | 4 (plan) | `lifting_rig.py`, `core/lifting_hang.py` | 0813 (same files) | Opus · Medium |
| **D** | Sling tables: units, save without losing work, separate table, Automatic, sizes | 6, 15 – 18, 20, 21, the label of 22 | `core/sling_standard.py`, `core/sling_draft.py`, `ops_sling_tables.py`, `ops_gear.py` | – | Opus · Medium |
| **E** | At sea: the plan and sheet say what is left out; the path check follows the ship | 7, 8 | `core/lifting.py`, `lifting_path.py`, `lifting_plan.py` (the note) | A (`lifting_plan.py`) | Opus · Medium |
| **F** | Overhead crane against doors, and a second Add in one room | 9, 12, 13 | `core/workshop_runway.py`, `core/workshop_doors.py`, `maker_simple.py`, `ops_maker_cranes.py` | – | Opus · Medium |
| **G** | Lift and move: made again or flagged when the hall changes, honest words; plate rounds down | 10, 11, the plate of 22 | `maker_cranes.py`, `workshop_crane.py`, `core/workshop_crane.py` | – (0831 small cranes likely touches the same files) | Opus · Medium |
| **H** | A broken file never stops the lifting library | 19 | `core/lifting_library.py` | – | Sonnet · Medium |
| **I** | Hook plates and falls that agree – **the owner chooses first**: more falls drawn, or a plate for the falls drawn | 14 | `lifting_model/equipment.py`, `hooks.py`, the 12 crane files | the owner's choice | Opus · Medium |

D, F, G and H can run side by side now; so can A and C once 0824 and 0813 are merged. B may ride with A.

### Reviewed / not reviewed

- **Reviewed:** 0655a – e, 0657a – d, 0735, 0748, 0807a, 0812, 0816, 0817, 0623d. Hardest: ratings, checks, sheet, page, sea, sling tables, overhead crane.
- **Left out, not merged when this ran:** 0813, 0824.
- **Not reviewed:** clicks and drags in the windowed app, 0655's undo, renders and looks, the page in a real browser, Film, Windows (a table open on a share), speed on 25,000 parts, cranes in buildings on the terrain and in L-shaped rooms, set down at sea, tour stops and PC-check lines (seen in the code, not run).
- **Helpers:** two agents, one on 0807a / 0623d / 0748, one on 0735 / 0817 / 0657a – d. I ran again the ones marked "repeated"; 11, 13 and 14 rest on the helper's script.
- **Model · effort:** Opus · Medium was right. No runs on GitHub.
