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

_Not started._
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
