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

---

## Report – 0829b (Places)

**Model:** Opus · effort Medium, right for this. **Two helpers:** one on the workshop (0624, 0625, 0632), one on the real place, backgrounds and plants (0801, 0802, 0638, 0814); I took buildings, roads, plants and dragging (0628, 0629, 0630, 0797) and how they work together. All numbers: 4-core web machine, Blender 5.2.3, no graphics card.

### In short

1. Undo, redo, save and open held: 12 random runs of 14 – 16 steps with the site tools; no crash anywhere. 21 findings.
2. **Move a hall with an animation built: the machine goes along, its hoses stay behind (6.2 m).** Build again cures it; nothing says so.
3. **Drag a machine up a hill, then move its hall or fit its ground: hall and ground go back to 0, the machine floats 2 m up.**
4. **A saved workshop loses its yard with "Add to it", and an added hall gets its doors on the wrong side of a shared wall.**
5. **An older project changes its background by itself after a visit to the Client view.**
6. Roof steel sticks up to 14 m out of an L-shaped hall; a mezzanine may stand through walls and doors unsaid.
7. Some map links give the wrong place; some height files in feet are read as metres.
8. At 25,000 parts: adding or removing a building about 6 s, moving one 1 s, dragging the machine 1.4 – 2.2 s.
9. Eight fix tasks below; F1 and F2 first.

### Findings, worst first

"Me" = I proved or repeated it myself; "helper" = proved by the helper's script, whose output I read.

| # | Class | What the user gets | Where | Proof | By |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | **Hoses left behind.** Hall made, animation built, hall moved 5 / 3 m and turned 30°: the machine moves, the hose ends are 6,247 mm off their fittings; the build stays on, no words. Built again: 0.0. Place takes the build off first; `maker_site._move_roots` does not | `blender/maker_site.py` `move` | `b/site/s2b.txt` B, D | me |
| 2 | 1 | **A machine that does not stand at 0** (0797 allows it) is not known to the tools that expect 0. Dragged into a store on a hill, store moved 1 m: machine 1.98 m above its floor. "Fit the pad": 2.14 m above the ground. Ready-made hall round it: 2.14 m above the floor. Problems list empty; Floor level is refused with "its floor stays at 0.00 m" while it is not 0 | `ground_drag.release`, `maker_site.move` / `set_level`, `maker_terrain.fit_pad` | `b/site/s1.txt`, `s1b.txt` | me |
| 3 | 1 | **A saved hall with a raised floor (2.5 m) buries the machine:** floor 2.5 m up through it, no note; typing 0 is refused. `maker_presets.use` does not call `machine_placed` | `blender/maker_presets.py`, `maker_site.set_level` | `b/workshop/s6_level.txt` | helper, run again by me |
| 4 | 1 | **Yards of a saved workshop:** "Add to it" drops them unsaid (2 halls, 1 yard); put round a machine 50 m away the hall goes, the yard stays | `core/workshop_presets.py` `PLACE_HOOKS`, `merge` | `b/repeat_workshop.txt` 1, `b/workshop/s1_yards_lost.txt` | both |
| 5 | 1 | **Doors mirrored:** a hall added so that it shares a wall has its doors at y 2 / 7 instead of −2 / −7; all four ready-made halls | `core/workshop_presets.py` `merge` (`o.at`) | `b/repeat_workshop.txt` 2, `b/workshop/s16*.txt` | both |
| 6 | 1 | **Older project (Sky, no look stored) changes by itself:** a light look tried in the Client view, back out: Plain → Real, stored, with the new open ground; a save keeps it | `blender/lock.py` `_put_look`, `props._background_changed` | `b/repeat_ground.txt` 1, `b/ground/s5_backgrounds.txt` | both |
| 7 | 1 | **Roof steel outside an L-shaped hall:** 720 of 2,472 points of the trusses, up to 13.9 m out (rafters 13.85 m); no problem said. A drawn hall gets this steel by itself | `core/workshop_steel.py` (the room's box, not its outline) | `b/workshop/s3_steel_L.txt` | helper, run again by me |
| 8 | 1 | **Mezzanine through things, nothing said:** two decks through each other, a stair through a deck, a deck through an office's walls, over an inner corner, across a 4.5 m roller door | `core/workshop_mezz.py` `check` | `b/workshop/s4_mezz_checks.txt` | helper |
| 9 | 1 | **Truss in front of a tall door, nothing said:** door 5.5 m, steel at 4.13 m | `core/workshop_steel.py` | `b/workshop/s12_steel_doors.txt` | helper |
| 10 | 1 | **Heights in feet read as metres** (3.28 x) when the file says feet only by its vertical system (EPSG 6360, 8228) | `core/geotiff.py` (reads key 4099, not 4096) | `b/ground/s2_geotiff.txt` | helper; code read by me |
| 11 | 1 | **−9999 not declared by the file** makes pits (−7,732 m) when a reduced picture is read | `core/geotiff.py` `UNSAID` | `b/ground/s2_geotiff.txt` | helper |
| 12 | 1 | **Map link with a view and a pin** gives the view's middle (Google `ll=…&q=…`, Apple, Bing, one OpenStreetMap form), 9 – 74 km off in the examples | `core/geo.py` `_LINKS` | `b/repeat_ground.txt` 4, `b/ground/s1_geo_sun.txt` | both |
| 13 | 1 | **Photo ground from a hand-made material** loses the values of Value / Colour nodes, curves and muted nodes: roughness 0.9 → 0.0 | `blender/ground_photo.py` `_copy_props` | `b/workshop/s9_photo_nodes.txt` | helper |
| 14 | 1 | **Loose walls after moving a building:** a wall taken out, the building moved 30 m: doors of a loose wall still drawn at the old place | `core/workshop.py` `changes` | `b/workshop/s14_loose.txt` | helper |
| 15 | 2 | **Damaged `.frsurr`:** a Python error instead of the plain sentence (138 of 1,500 copies with one bit changed). Blender keeps running | `core/workshop_presets.py`, `ops_maker_presets.py` | `b/workshop/s5_hostile.txt`, `s7_damaged_page.txt` | helper |
| 16 | 4 | **Adding a building, or removing one, takes a built animation off without a word** (its doors are joints). Terrain, yard, moving a store: stays | `maker_doors.py`, the page's line | `b/site/s2b.txt` A, C | me |
| 17 | 4 | **Ground through a road beside a new building or under a new yard:** up to 26 mm (−3 mm before) on 1 – 3 % of the road; beside it nothing is said | stamps 70 / 80 over the road's ground; `core/roads.problems` | `b/site/s4.txt`, `s4b.txt` | me |
| 18 | 4 | **"Floor lower by" 0.5 m with a terrain under Sky** opens a 0.5 m step round the terrain | `blender/surroundings.py` `_hole_key` | `b/ground/s5_backgrounds.txt` 4 | helper |
| 19 | 4 | **A building moved wholly inside another** is refused with "That building is no longer there." | `maker_site.move` | `b/site/s8.txt` | me |
| 20 | 4 | Coordinates refused though readable: percent-coded degrees, `/search/52.3702,+4.8952`, in brackets, "53.5373 N, 9,9180 E" | `core/geo.py` | `b/ground/s1_geo_sun.txt` | helper |
| 21 | 4 | 14 of 205 deck heights give a stair flight just over the app's own 3 m (3.03 m) | `core/workshop_mezz.py` `stair_steps` | `b/workshop/s4_mezz_checks.txt` | helper |

### Suspected, not proven

- Mezzanine, stair and marking tools in a **raised** hall: the click meets z = 0, so it may land metres off (`ops_maker_plan.py`); needs a real window.
- Cables, drums and vessel motion baked into a built animation: probably left behind as in 1 (only hoses were tried).
- Vessel deck / Quay with a workshop: "Workshop doors" count as the machine, so the ship may come out too large.
- Other code that sets the background may also store "Real" in an old project (`house_bake`, `shot_proposals`, `sales`, `asset_use`).
- Save as environment of a raised hall without a machine: comes in at that height elsewhere.

- A question, not a fault: a building dragged onto another or partly off the terrain shows red, but letting go still puts it there (the guide says "Nothing is refused").

### Fix tasks (numbers: the lead's)

| | Title | Findings | Files | Waits for | Model · effort |
| --- | --- | --- | --- | --- | --- |
| F1 | **Machine, building and ground keep one height; a move never leaves hoses behind** | 1, 2, 3, 16, 19 (+ cables suspected) | `blender/maker_site.py`, `ground_drag.py`, `maker_terrain.py` (pad), `maker_presets.py` (`use`), `ops_maker_site.py` | 0732 (terrain), 0820b if it changes `maker_presets.py` | Opus · High (saved projects, several tools) |
| F2 | **Saved workshops: yards, doors on a shared wall, damaged files** | 4, 5, 15 | `core/workshop_presets.py`, `blender/ops_maker_presets.py` | 0820b (sets) | Opus · Medium |
| F3 | **Roof steel inside the outline; steel and mezzanines checked against doors, walls, decks** | 7, 8, 9, 21 | `core/workshop_steel.py`, `core/workshop_mezz.py` | 0820a (roof steel, stairs) | Opus · High (geometry) |
| F4 | **Loose walls follow a moved building** | 14 | `core/workshop.py` | 0820a | Sonnet · Medium |
| F5 | **Backgrounds: Client view gives an old project back as it was; floor offset with a terrain** | 6, 18 | `blender/lock.py`, `surroundings.py` | 0815 (ship and quay) | Sonnet · Medium |
| F6 | **Map links and height files** | 10, 11, 12, 20 | `core/geo.py`, `core/geotiff.py` | nothing | Sonnet · Medium |
| F7 | **Photo ground copies the whole material** | 13 | `blender/ground_photo.py` | 0800 (grounds) | Sonnet · Medium |
| F8 | **Roads beside buildings and yards: no ground through, or said** | 17 | `core/workshop_site.py`, `core/roads.py`, `core/site_move.py` | 0629d | Opus · Medium |

"Waits for" is read from the running tasks' titles in TASKS.md, not from their branches. F2 – F7 touch different files and can run side by side (F3 and F4 both after 0820a).

### Reviewed

- **Undo:** `b/site/s3.txt` (12 runs in the real Blender: strokes, hills, buildings, yards, roads, plants, ponds, drags, removals; every undo, redo, one save + open); workshop tools and backgrounds in the real Blender too (`b/workshop/s10*`, `b/ground/s7*`).
- **Two tools after each other:** 8 random rows of site changes = the same settings built fresh (`s7.txt`); buildings moved onto each other and back (`s8.txt`); ~1,600 random workshop edits (finding 14 is the only stale part).
- **25,000 parts** (`s5.txt`, single runs unless a worst is given): building added 6.5 s, removed 6.2, moved 0.9 – 1.1; yard 3.3; road drawn 3.8, its point dragged 0.5 – 0.7; plants 3.3 – 4.5; hall with machine moved 1.2 – 1.4; machine dragged 1.4 – 2.2. No loop over every part was seen in the workshop code.
- **Picture against 3D view:** the show / hide switches of the 134 objects the tools made agree (`s6.txt`).
- **An older project** (written by 0.2.616): opens Plain, every plant in its place. **Sun:** within 0.02° of a separate calculation.
- **Entries:** the user-facing tasks have function, tour, PC-check and guide entries. No later merge has repaired a finding (`main`, 22 Dec). About 50 open points of the tasks' own reports were read and are not repeated here.

### Not reviewed

- 0629d and 0629e (not merged). Rendered pictures, EEVEE, the graphics card, Windows.
- The view tools with a real mouse; the Outdoor pages' texts and tooltips one by one.
- A real imported 25,000-part machine (ours were 25,000 small boxes); real map files (all invented).
- Mezzanines in the "same as built fresh" rows; poses kept after "Add to it"; "Add model from project" from start to end.

---

## Report – 0829c (App and motion)

**Model:** Opus · effort Medium, right for this. **Two helpers:** one on review, helper, looks and shots (0776 – 0780, 0783 – 0785), one on import, joints and cables (0751, 0753, 0754, 0759 – 0762, 0768, 0769, 0787, 0532e); I took the app and the merge train (0752, 0767, 0786, 0790 – 0792, 0809 – 0811, 0821 – 0823). All on the web machine, Linux, no graphics card, `main` 0.2.637.

### In short

1. 39 findings, **no crash found**. Undo and the crash fixes of this week held in what I tried; Windows itself was not tried.
2. **A project with a saved paint scheme cannot be pasted into another project**, and "Add model from project" fails on it too. Nothing is damaged. A one-line fix (older than this week: 14 Dec).
3. **A picture saved on a full disk is called "saved" but cannot be opened.** And Save picture… with a name typed without ".png" writes over the picture of that name without asking.
4. **Use this set-up on…** can make a copy move the wrong way (one jaw of a chuck goes outwards) and takes a mirrored door for the same door.
5. **Rollers under a dragged cable stand still** as soon as any step in the film pays out cable, even 1 mm.
6. **The motion check calls a right step wrong** ("goes down, but goes up") after a pose, and says "fine" where two steps pull at the same joint.
7. **Looks from words paints too much:** "wheel nuts black" also paints the wheel; "don't paint the covers red" paints them red.
8. **One part again** can lose painted faces and looks while the window says "nothing is lost".
9. The merge train lost 3 starts on 22 Dec because another chat pushed in that minute; once it stood still for 10 minutes.
10. Eleven fix tasks below. C1 – C3 first; all can be done side by side unless the table says otherwise.

### Findings, worst first

Details, line numbers and fix ideas: `c/app/FINDINGS.md` (A), `c/review/FINDINGS.md` (B1 and the task's number), `c/motion/FINDINGS.md` (M). Class: 1 wrong result or lost work · 2 crash · 3 slow · 4 words and small things. "Me" = found or run again by me, output read; "helper" = I ran the script again, the helper judged the output.

| # | Class | What the user gets | Where | Proof | By |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | **Paste into another project and Add model from project fail** when the project has a saved paint scheme ("bringing the model failed … nothing was added"). Without a scheme: 24 objects come in. Task 0551c, not one of this part's merges | `blender/copy.py:1562` | `c/review/bycatch.py` | me |
| 2 | 1 | **Full disk: "saved", but the PNG is cut off** (409,600 bytes of about 2 MB) and cannot be opened; not put in Pictures either. An earlier file of that name would be written over too (from the code) | `blender/render.py` `write_picture` | `c/app/save_and_train.txt` | me |
| 3 | 1 | **Save picture… as "Front"** while Front.png is there: written over, no question (31 → 2,078,953 bytes). Tried as the button's own call, not by clicks in the file window | `blender/last_picture.py` | `c/app/save_and_train.txt` | me |
| 4 | 1 | **Use this set-up on…: wrong direction, no word.** Chuck: jaws 1, 2, 4 go 2.50 mm in, jaw 3 2.50 mm out. A guide roller upside down over the cable turns backwards | `blender/same_setup.py` ~643 | `same_chuck`, `same_cage` | me |
| 5 | 1 | **A mirrored door counts as the same**, ticked; its hinge comes 0.8 m off | `same_setup.py` `_mesh_key` | `same_doors` | me |
| 6 | 1 | **Rollers stand still under a dragged cable** when any step pays out: 3.0 m of rim becomes 0.0 | `blender/paths_rollers.py` ~527 | `cable_both` | me |
| 7 | 1 | **One part again loses looks:** the whole part takes one body's look; faces painted on one copy are gone. The window says "nothing is lost". The workpiece, a screen and a body moved by hand go unsaid too | `blender/bodies.py` | `bodies_back`, `bodies_workpiece` | me; the last three: helper |
| 8 | 1 | **Red "The wrong way round" on a right step**, when the boom was raised by a pose, a lead motion or already stood high. Doing what it says would spoil the project | `blender/review_motions.py` `_promises` | `motions` M1 – M1c | me |
| 9 | 1 | **"Fine" when it is not:** a pose step and a joint step on the same boom at the same time; a pose past the limit, which Build itself warns about | `review_motions.py` | `motions` M2, M3 | me |
| 10 | 1 | **Looks from words: two-word names** paint too much, mostly unsaid ("boom cover red" → the boom and every cover) | `core/look_words.py` `plan` | `words` | me |
| 11 | 1 | **"don't", "never", "excluding", "bis auf", "uitgezonderd"** paint the opposite. In the import window there is no preview | `core/look_words.py` `NEGATION` | `words` | me ("don't"); the others: helper |
| 12 | 1 | **A tried value gets out through Copy:** Ctrl+C, try 80°, open another project, paste: 80° instead of 37.6° | `blender/clip_file.py` `flush` | `gate2` G1 | me |
| 13 | 1 | **Marks and Apply write into another project's review notes** after Save As over its place, although the list says whose they are | `blender/review_things.py` `store` | `folder` F2 | me |
| 14 | 1 | **Save As under a new name: all marks gone**, and the line that says so goes away at the next mark (partly by design: choice 1) | `review_marks.py`, `project_name.py` | `folder` F1 | me |
| 15 | 1 | **Find joints…: model moved while the window is open:** the arrows follow, the joints are made at the old place (2 m off) | `blender/auto_joints.py` `make` | `find_moved_between` | me |
| 16 | 1 | **A free cable end over plain rollers stays behind** when the model is moved 5 m | `blender/paths.py` `_ends` | `cable_both` | me |
| 17 | 1 | **A refused card takes the built film off**, no word, no undo step. Today only with the example cards | `blender/review_proposals.py` ~775 | `cards` C1 | me |
| 18 | 1 | **An old helper conversation makes its card in the next project** (as 17: before 0781) | `blender/helper.py` | `cards` C4 | me |
| 19 | 1 | **Use this set-up on… twice = two hoses on one part** | `same_setup.py` `_moved` | `same_hose_twice` | me |
| 20 | 1 | A try shows and renders in a second scene that shares the parts (rare) | `blender/review_try.py` `blocked` | `gate2` G2 | me |
| 21 | 1 | A new project saved under a deleted one's name takes over its review folder and number | `review_things.py` | `folder` F3b | me |
| 22 | 1 | One damaged, very deep line hides every mark | `core/review_store.py` | `folder` F4 | me |
| 23 | 1 | The order of the words decides who paints MOTOR GUARD; "tables" paints ADJUSTABLE FOOT | `look_words.py` | `words` | helper |
| 24 | 1 | Find joints… finds other things 5 – 10 m from the origin or turned 10° (fixed way covers join the slide, ticked). Cause not traced | `auto_joints.py` or the finder | `find_off` | helper |
| 25 | 1 | Find joints… makes a second joint beside the user's own one on the biggest part | `core/find_joints.py` `already` | `find_partial2` | helper |
| 26 | 3 | **A train that loses the race for `main` ends red and nothing starts the next step:** 3 times on 22 Dec; 12:46 → 12:56 nothing, once started by hand | `tools/merge_train.py` ~1214 | `c/app/train_race.txt` | me |
| 27 | 3 | **A test piece stopped at its 15 minutes** is not read by the train: "no test named", the train is halved (made-up job list, no real run) | `merge_train.py` `failed_logs` | `c/app/save_and_train.txt` | me |
| 28 | 4 | Lay line window: the length jumps from 25.777 to 24.972 m at Make the cable. Cause not traced | `blender/lay_window.py` | `lay_remove_roller` | helper |
| 29 | 4 | The rest: "Hold down lever" read as a promise; "all parts blue" not understood; parts of 30 mm framed too small; a part hidden by a card shows again after Stop; Split takes a built film off unsaid; a removed roller comes back unsaid; the reason "expected sequence size 4, got 0" on a full disk; the list rule of 0809 looks one call deep (5 of 32 places; Switch side reads an emptied row, six presses came out right) | see the three files | same | mixed |

(Rows 7, 23 and 29 hold several findings each: 39 in all.)

### Suspected, not proven

- 0767: with a second Blender scene the camera list may offer a camera of the other scene.
- 0769: a follower's limits are not swapped when its direction flips; a ticked target that got its own joints meanwhile is left out unsaid.
- 0754: a model update between the look and Make (as row 15). 0760: different parts with one name are split together; two bodies with different groups for one colour.
- 0783: an add-on switched on later than about 20 s after the start gives no line until a project is opened.

### Choices for the owner

1. **Save As under a new name: what happens to the review marks?** ★ a) they come along as a copy · b) Save As asks · c) as now, but the line stays until the notes are put back.
2. **A name like "Hold down lever"** in the motion check: ★ a) a joint's name gives only a yellow "look", a step's name a red "wrong" · b) as now.

### Fix tasks (numbers: the lead's)

| | Title | Findings | Files | Waits for | Model · effort |
| --- | --- | --- | --- | --- | --- |
| C1 | **Paste and Add model with a paint scheme** | 1 | `blender/copy.py` + a test with a scheme | nothing (0798 also changes `copy.py`: the one line first, or into 0798) | Sonnet · Medium |
| C2 | **A picture is only "saved" when it can be opened; no silent overwrite** – write beside it, read it back, then put it in place; words for a full disk | 2, 3 | `blender/render.py`, `last_picture.py` | 0800 (`render.py`) | Opus · Medium |
| C3 | **Use this set-up on…: right direction, real likeness, hoses count** | 4, 5, 19 + suspected limits | `blender/same_setup.py` | nothing | Opus · High (geometry) |
| C4 | **Cables: rollers under drag and payout, free end on rollers, Lay line length and words** | 6, 16, 28 | `blender/paths_rollers.py`, `paths.py`, `lay_window.py` | 0532g (same files) | Opus · High |
| C5 | **One part again keeps or names everything** | 7, 29 (Split and the film) | `blender/bodies.py`, `ops_bodies.py` | nothing | Opus · Medium |
| C6 | **Motion check walks the film as Build does** (poses, lead motions, where it stands) | 8, 9, choice 2 | `blender/review_motions.py`, `core/review_checks.py` | 0807b (`review_motions.py`) | Opus · Medium |
| C7 | **Looks from words: names of two words, "not" words, order** | 10, 11, 23 | `core/look_words.py` | nothing | Opus · Medium |
| C8 | **Review notes stay with their project; a try never gets out; cards leave the film alone** | 12, 13, 14, 17, 18, 20, 21, 22, choice 1 | `blender/review_things.py`, `review_marks.py`, `review_try.py`, `review_proposals.py`, `helper.py`, `clip_file.py`, `project_name.py`, `core/review_store.py` | nothing; **before 0781** | Opus · Medium |
| C9 | **Find joints…: the same wherever the model stands** | 15, 24, 25 | `blender/auto_joints.py`, `core/auto_joints.py`, `core/find_joints.py` | nothing | Opus · High |
| C10 | **Merge train: try again at once when `main` moved; read stopped pieces** | 26, 27 | `tools/merge_train.py`, its test | no train tool task running | Opus · High (merge tooling) |
| C11 | **Small: list rule through every call level, framing of small parts** | 29 | `tests/test_list_items_rule.py`, the places it names, `blender/cameras.py` | C3, C4, C6, C9 (same files); 0798 (`cameras.py`) | Sonnet · Medium |

"Waits for" comes from the files changed on the running tasks' branches on 22 Dec; branches not pushed yet are not in it.

### Reviewed and held

- **Real app** (0786): 120 x Add step and 120 x Save pose while the film plays and the mouse goes over the panel: no stop.
- **Merges since 0.2.592:** 206 merges, no app or test line lost that was not settled on purpose (`.json` places counted, not read one by one).
- **Client view:** Mark, Try, Accept, Skip, Accept all refused; the test move leaves pose and file as they were.
- **Import:** nested colours right; joints found on turned models 30 m off (but row 24); held-still parts with joint words never ticked.
- **Cables:** a pulley reached later within 0.5 mm and 0.04° of plain geometry; drag only and payout only right.
- **Speed:** 11,003 objects: Use this set-up on… looks in 0.27 s, 499 copies take 26 s without progress shown.
- **Shots:** 80 mm to 800 m, long and thin, 5 km off the origin: every rule kept.
- Read, no fault found: 0751, 0753, 0761, 0783, 0790, 0810, 0811, 0821. No later merge had repaired a finding (0.2.637). About 40 open points in the helpers' tasks' own reports were counted (mine read, not counted) and are not repeated.

### Not reviewed

- **Windows itself**, the graphics card, rendered pictures.
- **Ctrl+Z after** Split, One part again, Use this set-up on… and Find joints' Make: by reading each is one step, not pressed.
- Clicks in a real window for everything but the 0786 test; Client view for the import and joint buttons.
- 0752 and 0791: only their reports. 0761: no hard shape of our own. 0811 with a second window; 0821's windows under load.
- Missing guide, tour or PC-check entries and `fields.json`: left to the checks GitHub runs.
