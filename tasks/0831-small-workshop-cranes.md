# 0831 – Small workshop cranes (0831a, 0831b)

**Started by:** lead, 22 Dec 2026 (owner, on 0639's hall of at least 30 × 15 m: "Also allow overhead cranes for smaller workshops, there are different types and sizes. they can get very small and be in small spaces.")
**Order:** 0626a → **0831a** → **0831b** (after 0626b too) → 0639d (the ready-made small workshop)

## Goal

A small workshop, down to a garage, can have a lifting crane that really fits it: a light crane under the ceiling or on its own frame, a single track, or a gantry on castors. They move in poses, lead motions and "Lift and move" like the big ones.

## Today (lead, `main` 22 Dec, the app's own rules worked out in plain Python – check again)

- The overhead crane is 5 – 35 m between its rails, 1 – 50 t, rail at least 2.5 m high (`core/workshop_crane.py` `SPAN`, `CAPACITY`, `RAIL_Z`).
- The smallest room that takes one (1 t, one girder, flat roof, no lamps): **6.5 m wide, 6.5 m long, 3.95 m eaves**, and the hook then reaches only 1.87 m. A 6 × 10 × 4 m room is refused ("crane_fit"); a 6 × 3.5 × 2.6 m garage is refused twice.
- 0626a (running) makes pillar and wall jibs from 0.25 t and 2 m reach, and gantries from 1 t and 4 m span. Nothing lighter.

## What exists in the real world (lead's research, `tasks/0831/SMALL-CRANES.md`: numbers and links)

| Kind | Where | Capacity | Size |
| --- | --- | --- | --- |
| **Light crane, hung** – two closed tracks under the ceiling or roof steel, a bridge pushed by hand | workshops with a roof that can carry it | 80 kg – 2 t (one girder), to 3.2 t (two) | bridge 2 – 14 m, shorter as the load grows |
| **Light crane on its own frame** – the same on 4 or 6 posts | weak ceilings, garages | 45 kg – 1.8 t | from about 1.2 m wide, 2.4 m long and 2.4 m high |
| **Single track (monorail)** | over a bench, a line, through a door | 80 kg – 2.5 t | any length, a support every 2 – 10 m |
| **Gantry on castors** | no fixed crane, moved by hand | 0.25 – 2 t | 2 – 7.9 m wide, 1.9 – 5 m high, height adjustable |
| **Jib** (0626a) | at one machine | from 80 kg | arm 2 – 7 m for the light ones |

## Rules for both parts

1. Invented, no maker's shape, profile or name in the app. Sizes are rules of thumb with their source in the code, for pictures and motion, not a design. The app never says that a crane is safe or that a ceiling can carry it.
2. A crane made before stays exactly as it was: parts, triangles, joints.
3. One frame, one rig: the groups `runway`, `bridge`, `trolley`, `hook`, `rope` and the joints bridge – trolley – hoist of 0617, so poses, lead motions, the 3D page and 0803's swing work unchanged. Read `tasks/0626/KINDS-API.md` first and follow 0626a's way of adding a kind.

---

# 0831a – Shapes and joints (no button)

**Who:** worker · **Model:** Opus · effort High (new shapes and mechanisms) · **Status:** done (26 Dec) · **Branch:** `claude/amazing-noether-03iamw`
**Area:** new `core/workshop_crane_light.py`; additive in `core/workshop_crane.py` (kinds, the hand-over) and `blender/workshop_crane.py`; tests
**Not:** the Workshop tab (0626b, 0831b) · the overhead crane's rope (0803c runs in it) · the gear window's hoists (0825c)

1. **Kind LIGHT:** two closed C-shaped tracks, a bridge of the same track under them (one or two girders), end stops, the trailing cable in loops. Hung on short rods with clamps every bay, or on its own frame (choice `supports`): posts with base plates and anchors, cross beams, 4 posts up to about 6 m, then more. The track's depth follows load and span (table in SMALL-CRANES.md). 0.08 – 3.2 t, span 1.2 – 10 m.
2. **Kind MONORAIL:** one such track with a trolley, hung or on posts. Joints: trolley and hoist only. Straight; bends are a later wish.
3. **Kind GANTRY_CASTORS:** two A-frames on four castors with brakes, a beam that is set higher or lower on pins, a trolley. The frame rolls both ways: one slide joint along its travel, one across. 0.25 – 2 t, 2 – 8 m wide, 1.9 – 5 m high.
4. **The hoist for these:** a compact electric chain hoist (body, chain bag, small hook, pendant on its cable) and a hand chain hoist as a choice. The load chain is a real chain near the camera, a simple one far away, and hangs on a **Hook modifier** (as 0803 does for ropes), so it can swing later. Find the height a chain hoist takes under its track in two makers' tables and write it with its source.
5. **0626a's jibs get lighter:** from 0.08 t, with this chain hoist up to 1 t. Jibs already made stay as they are.
6. `sizes`, `envelope`, `hook_point`, `rig`, `parts` for every kind, at any size in range, so 0831b can fit a room.
7. **Pictures for the owner:** each kind smallest and largest, a person beside it, eye height; the light crane in a 6 × 3.5 × 2.6 m garage.

**Done when:**
- [x] 200 random cranes per kind: closed solids, no part through another over the whole travel, at most 40,000 triangles
- [x] joints right at both limits, chain plumb, hook where `hook_point` says
- [x] an independent subagent that did not write it tried extreme sizes (smallest span with the largest load, 1.9 m high)
- [x] every kind of 0617 and 0626a: the same parts and joints as before (test)
- [x] the hand-over note `tasks/0831/LIGHT-API.md`
- [x] **the owner's OK on the pictures before queueing**
- [x] one green `[full run]`, report, queued with `--no-version`

# 0831b – In the Workshop tab, by the room's size

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (28 Dec) · **Branch:** the session's
**Area:** `core/workshop_runway.py`, `blender/maker_cranes.py`, `ops_maker_cranes.py`, step 6's rows, `maker_simple.py` (the crane's words), tour, PC check, guide

1. **Add crane by size** gets smaller answers. Where the overhead crane fits: as today (5 t / 10 t). Where it does not: a light crane that spans the room; hung when the room has a roof, else on its own frame. The Simple page's *Overhead crane* tick does the same, so it no longer ends in "No crane" in a small hall.
2. The kinds are also in the list, to be picked by hand in any room. The gantry on castors and the frame are put down by a click on the floor.
3. **The fit** for these kinds: track to ceiling, bridge to wall, doors, columns, lamps, other cranes. When the hook would stay under 1.5 m the line says so and names what helps ("Raise the eaves to 2.9 m or take the frame").
4. The line under a hung crane always says: "Hangs from the roof. The app does not check whether the roof can carry it."
5. "Lift and move" for every kind.
6. Tour stop (a garage with a light crane), PC-check line, function entry, search words (garage crane, light crane, workstation crane, monorail, chain hoist), a guide section with a picture and a guide question.

**Done when:**
- [ ] a test per row: 6 × 3.5 × 2.6 m, 7 × 6 × 3 m, 10 × 6 × 4 m (all refused today) get a crane with its hook at least 1.5 m high; 12 × 8 × 4.5 m and larger get the same crane as today
- [ ] each kind added, dragged, changed, undone, saved and opened again; a room made larger or smaller keeps the kind and the user's choices
- [ ] a real-app test
- [ ] one green `[full run]`, `changes/0831b.md`, report, queued for the merge train

## Not in this task

Bends, switches and extending bridges in the track · vacuum lifters and balancers · floor cranes (engine hoists) · a check of the roof's strength · the ready-made small workshop (0639d).

---

## Report – 0831a (0831b adds its own section below)

**Built (Opus · High), built on 0803c's branch.** No button yet (0831b).

- **Three new kinds** in `core/workshop_crane_light.py`: the light crane (hung or on its own frame, one or two girders), the single track, the
  gantry on castors; and the **chain hoist**, electric or by hand. Pillar and wall jibs start at 0.08 t and can have it up to 1 t; a jib made
  before keeps its rope hoist, parts and joints.
- **In Blender:** make, change from any kind to any other, copy, save, poses, lead motions, "Lift and move", load swing. The load chain
  has real links near the camera and is a plain tube far away; the trailing cable moves with the trolley and the bridge.
- **On the 3D web page** the chain and the trailing cable go along (the page's film, and a real browser against Blender).
- Hand-over for 0831b: `tasks/0831/LIGHT-API.md`. Notes: `tasks/layout/0831a.md`. New for 0831b: `C.zones(c)` answers for every kind.

**Measured** (4-core web machine, no graphics card)

- 200 random cranes a kind (and 200 small jibs): closed solids, no part through another over the whole travel, chain plumb, hook where `hook_point`
  says. Most triangles seen: 37,880 of 40,000 allowed. The links near the camera come on top (40 a link).
- Older kinds: same parts, triangles and joints as before (frozen test, and 419 random cranes against the older code by the tester).
- A garage of 6 × 3.5 × 2.6 m: 0.25 t or 0.5 t hung under the ceiling fits; hook up to 1.56 m (electric), 1.63 m (by hand).
- `SMALL-CRANES.md`: the makers' numbers for one girder were checked, the table for two girders is new; sources in the code.

**Independent tester (a subagent that did not write it):** about 850 extreme cranes, 236 changes of kind in Blender. Six faults, all fixed:
a changed crane also changed its copy (**the overhead, jib and gantry cranes had this too**); a low, long jib's cable went through its switch
box; a huge length stalled; 0.08 t and 3.2 t as Blender stores them were refused; two wheels overlapped with a small load on a long bridge;
bolts nobody could see. The pictures showed a seventh: the light crane's bridge had blank capacity plates (they looked inwards). Its test stays: `tests/test_workshop_crane_light_independent.py`.

**Changed on the way:** a jib's `K.start` now begins with the chain hoist; `core/web3d_doors.py` and `web/fr_doors.js` know a moving cable
("feed"); two new derived keys (`fr_crane_draw`, `fr_crane_end`).

**Pictures:** `tasks/0831/img/` (`tools/workshop_crane_light_pictures.py`). The owner's OK: 26 Dec 2026.

**Runs on GitHub:** four, none red for the cranes. The first `[full run]` had one red piece twice: `tests/test_ship_frame.py` (0890a, 440 s on the web machine, no
recorded time) overfilled its piece past 15 minutes. The second was needed for the plates; it carries the times of all 33 files that had none.
Its own red piece, twice: `tests/test_tour_clash_5.py` (541 s, 168 s recorded; it stopped the train of 0.2.689 too). The last run
records that time, so the file is cut over two pieces.

**Open / not made**

- For the lead: `tests/test_ship_frame.py` is over the 5 minutes a test file may take (0877a) and wants cutting.
- `tests/test_chips.py::test_queue_render_shows_chips` hit its 300 s limit on GitHub once more (93 s alone on the web machine).

- Castors do not swivel when the gantry rolls across.
- On the 3D page the trailing cable's thickness varies by up to a few mm where a loop hangs steeper than when it was drawn.
- After a change from a light crane to a single track, an old "Lift and move" keeps its row for the bridge that is gone (shown as missing).

**Model:** Opus · High was right (new geometry, Blender nodes, the page).

## Report – 0831b

**What changed**
- **Add crane** (6 Cranes) and the Simple page's **Overhead crane** tick pick a crane for every room: the overhead crane where it fits, as
  before; else a light crane under the roof; in a yard without a roof one on its own frame.
- Five kinds in the list, for any room: light crane, light crane on its own frame, single track, single track on posts, gantry on castors.
  The hung ones go into the room chosen below, the others are put down by a click on the floor. All can be dragged with Pick, changed on
  the page and lifted with *Lift and move*. A hung crane follows its room until a size is typed.
- The fit checks the roof and its steel, walls, columns, lamps, doors and other cranes. Hook under 1.5 m: the line says what helps and the
  help is worked out, not guessed. Under a hung crane always: "Hangs from the roof. The app does not check whether the roof can carry it."
- Tour set `workshop_garage`, PC check `maker.small_cranes`, function entry, search words, guide section with two pictures, two questions.
- New: `core/workshop_small.py`; notes: `tasks/layout/0831b.md`. New fields only show what the workshop text holds (`derived`).

**Measured** (this chat's 4-core Linux machine, no graphics card)

| Room (m) | Flat roof, no roof steel | Pitched roof with rafters, as the page makes it |
| --- | --- | --- |
| 6 × 3.5 × 2.6 | light crane 0.5 t, span 2.1 m, hook 1.68 m | light crane 0.125 t by hand, span 1.7 m, hook 1.51 m |
| 7 × 6 × 3 | 0.5 t, span 5.5 m, hook 2.05 m | 0.5 t, span 4.6 m, hook 1.62 m |
| 10 × 6 × 4 | 1 t, span 4.7 m, hook 2.89 m | 1 t, span 4.7 m, hook 2.50 m |
| 12 × 8 × 4.5 and larger | 5 t overhead crane, as before | see below |

- In the scene one is added in 0.7 – 0.8 s.
- **12 × 8 × 4.5 m on the Simple page**: with its rafters no overhead crane fitted there before either ("cannot stand in this hall"); it now
  gets a 1 t light crane. Without roof steel it keeps the 5 t crane.

**Tested:** 42 tests of the rules, 26 in the scene (each kind added, changed, dragged, saved, opened again, taken back; room larger and
smaller; Lift and move), the real app with mouse clicks (9 of 9), the tour set with 0 clashes, the pictures looked at.

**Found on the way**
- A pitched roof's rafters hang 0.45 m under the eaves at the walls: in the 2.6 m garage a crane as wide as the room had no place. It now
  takes tracks further in.
- The tour's clash check found the push-button pendant hanging through the mill's column.
- The Review list called a crane's bridge a problem in red: it took the whole way back to 0 as asked for. For a crane the app made, 0 is only
  one end of the track; it now looks at where the film uses the joint (`blender/review_motions.check_clash`, overhead cranes too).

**Left open**
- *Lift and move* leaves the pendant and the hand chain out, as with 0831a's small jibs: over a tall machine the cable can hang through it.
  The clash check reports it; the user moves the hook a little. The tour does that too. A follow-up could move the end by itself, but the
  app knows only the machine's box.
- No independent tester (the brief asks for none). Not tried on Windows or a graphics card.

**Model:** Opus · Medium was right. No subagents. GitHub: 3 full runs.
1. Red in one test: the Review list's false alarm on the new tour set (real, fixed).
2. Red in the real-app test `cameradoors`, twice: not from this task – *More rows* runs before it in the same job and left the time line
   high (on `main` too, the same red on 0889c's branch). 0889c's fix taken over word for word (`tools/ui_test_more_rows.py`).
3. Green after a re-run of two jobs: `test_library_keep.py::test_mine_has_the_two_folders` and PC check piece 1.

**For the lead (tests, not the cranes)**
- `test_library_keep.py::test_mine_has_the_two_folders` was red in runs 2 and 3 and passed each time it ran again. It asks for the folders
  before the helper thread has said whether they can be reached: it should wait first (`locations.wait_reach`).
- PC check "Learning hub (3 of 6)" took 399 s of its job's 600 s on a slow runner: a smaller share would keep it inside.
