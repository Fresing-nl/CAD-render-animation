# 0617 – Surroundings C1: the overhead crane – one shared module, real joints, and it looks real

**Who:** worker · **Status:** open – can start · **Branch:** the web session's branch
**Started by:** lead, 10 Dec 2026 (study 0571 picked 22:22 – picks table at the top of
`tasks/0571-study-surroundings-maker-round-2.md`) · **Model:** Opus · effort High
**Area (only these):** new `fresing_render/core/workshop_crane.py` (no Blender), new
`fresing_render/blender/workshop_crane.py`, their tests (`tests/test_workshop_crane*.py` + an independent test file), a
real-app test; appends to `tour.py`, `pccheck/checks.py`, `core/functions.py`, `docs/USER-GUIDE.md`, `__init__.py`
(module lines).
**Not:** the maker window or a runway drawn by the user (0619 / 0623); jib and gantry cranes (0626); WLL, charts and
lifting checks (Lifting L8 / 0614); `core/surroundings.py`'s scenery crane `_crane` and the one-click halls (0570's
builds swap it in after the owner's 0570 picks); `core/lifting_shapes.py` (0603 works there).
**Running beside it (10 Dec 22:3x):** 0618 (`core/workshop.py`) and 0619 (the maker window) – no shared file except the
files every task appends to; whoever merges second merges `main`.

## Goal

One overhead crane the whole app shares: a hall's bridge crane as an app-made model whose bridge, trolley and hoist are
the app's own joints, so it plays on a lead-motion slider today – and that **looks like a real crane** in a render.

## Background

- Read study 0571's report §2.7, "Note for 0570" and the prototype `tasks/0571/proto/workshop_crane.py` (+ how
  `proto/scene.py` makes it a model with joints, the rope's simple-expression driver, the lead motion "Lift and move").
  The prototype is the design for the rig; **its look is not** (see below).
- **Owner's picks (10 Dec 22:22):** `crane=C1` (this module first, on its own), `jib=W6` (jib / gantry later, same
  module – keep room for them in the data, build none).
- **Owner's note, and his words on the study's pictures: "It doesn't look real yet. I agree!"** The prototype's crane
  is an orange box with a cylinder on top. Yours must stand a close-up: box or rolled-section girders with flanges and
  end plates, end carriages with wheels on a rail, the runway beams with their rail and end stops, a trolley with a
  rope drum, motor and gearbox shapes, reeved falls down to a hook block with sheaves and a hook with a latch, a
  festoon or conductor line along the bridge, a pendant or a radio box, a capacity plate (the entered t – text drawn by
  the app, no maker's name or logo, nothing copied from a real make), buffers, a walkway + handrail on the bigger
  ones. Paint, bare steel, rope and rubber from the app's own materials, with wear where a real one has it.
  **Real sizes** (0258): section depths that fit the span and the capacity, hook and block sizes that fit the capacity.
- Big-model rules (0468 / 0498): the crane is one small model of its own; nothing here walks the scene.

## Do

1. `core/workshop_crane.py`: `Crane(span, length, rail_z, capacity_t, girders, hook_low, …)`, `parts(crane)` = the
   shapes per moving group (runway, bridge, trolley, hook block, rope, pendant), `rig(crane)` = three stacked SLIDE
   joints with limits (bridge along the runway, trolley across, hoist down). Single and double girder; 1–50 t;
   spans 5–35 m. Triangle budget: say what you chose and why (the prototype had 1,288 – too few to look real; stay
   light enough for several cranes in one hall).
2. `blender/workshop_crane.py`: makes it as an **app-made model** (a root marked like an import, so `joints.create`
   takes it, it plays in lead motions and the clash check); the rope stretched by a simple-expression driver (works
   with scripts off); the falls stay plumb; `make(scene, crane, at=…)` / `remake` in place (no new objects on a change
   of span or height – rewrite the meshes). Saved: the crane's choices only (CLAUDE.md 6: new fields recorded in
   `tests/data/compat/fields.json`); meshes are made again.
3. A way to see it without the maker: a tour set + stop ("Overhead crane": the crane over the test mill, a lead motion
   "Lift and move"), a PC-check line with a picture, the function entry and a short guide section. No button in the
   side panel yet – 0623 and 0570's workshop background place it.
4. **Pictures for the owner's OK before the claim:** 2560 px at the Final look – the whole crane in a plain hall
   shell, a close-up of the trolley and hook block, a close-up of an end carriage on its rail, single vs double girder,
   5 t vs 32 t; a short clip of the lead motion. Then stop with **"WAITING FOR YOU:"** and the pictures (pushed on the
   branch). His OK → claim and merge; his remarks → another round.
5. Speed: make and remake times, one slider step (on the web machine – say so).

## Done when

- [ ] single + double girder over the capacity and span range; joints with limits; rope and falls right at every hook
      height; lead motion plays; 0 clashes in the tour animation
- [ ] the owner's OK on the pictures (his words quoted in the report)
- [ ] tour stop, PC-check line, function entry, guide section; saved choices recorded; an independent test file
- [ ] tests green on GitHub, merged with a version (CLAUDE.md 7), report filled in; TASKS.md: 0623 / 0626 "after 0617"
      lifted

## Not in this task

Runways drawn in the maker, several cranes on one runway (0623); jib / gantry (0626); lifting checks.

---

## Design (as built)

- **`core/workshop_crane.py`** (no Blender): `Crane` = the choices (span, runway length, rail height, capacity, girders,
  lowest hook, supports HALL / COLUMNS, bay, PENDANT / RADIO, walkway, colour, `runway` on / off, name; `kind` keeps room
  for 0626's jib and gantry – only "BRIDGE" is built). `fitted()` brings any input inside what can be made, `problems()`
  says why in plain words. `sizes()` = every dimension from rules of thumb (wheel series 125–800 mm by wheel load, rope
  0.085 x sqrt(line pull) on 2 / 4 / 8 falls, sheaves 21 d, drum 20 d and more, box girder about span / 20, rolled
  girder for the single). `parts()` = triangles per moving group and piece, each piece with its looks; `rig()` = the
  three slide joints with limits; `hook_point()`, `rope_length()`, `reeving()`; `from_runway()` for 0623.
- **`blender/workshop_crane.py`**: a model root marked like an import (`fr_kind`, `fr_uid`, `fr_root`) with the
  sub-assemblies Runway > Bridge > Trolley > Hook, every piece one mesh object. Every object stays at the identity:
  the sizes live in the meshes, so `remake` rewrites meshes and moves no object and no joint. The rope is one mesh
  with a shape key "Lower" (lower ends 10 m down) driven by the hoist joint with a simple expression – a driven
  object scale would read as "moved by hand" (`joints.free_moves`). Looks are material groups of the scene ("Crane
  paint", "Crane rails" …), so 3 Looks changes them. Saved: the root's `fr_wcrane` (the choices as JSON, kind
  *choice*) and each object's `fr_wcrane_part` (which piece it is, kind *name*).
- **Triangle budget:** the crane itself 19,800–35,100 (limit 40,000), the runway at most 400 a metre (a test holds
  both). Why: round parts need 24–32 sides and main members chamfers to stand a close-up (the study's 1,288 did not);
  one test mill is ~150,000, so several cranes in a hall stay light.

## Report (filled in by the chat that did the task)

**Chat / date:** worker (web, `claude/cool-knuth-6t3dw7`), 10–11 Dec 2026 – **done: merged, version 0.2.465**
(`main` at `ec907bb9`; release `v0.2.465`).

**What changed:**

- New `core/workshop_crane.py` and `blender/workshop_crane.py` (Design above): single and double girder, 1–50 t,
  spans 5–35 m; runway beams with rails, clips and red end stops, a conductor line, own columns when asked; end
  carriages with flanged wheels, buffers and travel drives; box or rolled girders with end plates and capacity plates
  (the entered tonnes, no name); a crab (double) or an underslung hoist (single) with rope drum, gearbox, brake motor,
  sheaves; 2 / 4 / 8 falls to a hook block with sheaves, a hook and its latch; pendant or radio box; walkway and
  handrail on the bigger ones.
- Three stacked slide joints with limits (bridge, trolley, hoist); `lift_and_move()` makes the lead motion.
- Seen without the maker: tour set + stop "Overhead crane" (10 t over the test mill), PC-check line
  `scene.overhead_crane` with a picture, function entry `scene.overhead_crane`, guide section "Overhead crane"
  (5 Scene & Render), search words and a guide question.
- Tests: `tests/test_workshop_crane.py` (118), `tests/test_workshop_crane_blender.py` (25),
  `tests/test_workshop_crane_independent.py` (105 cases, by an agent that did not write the code), real-app test
  `tools/ui_test_workshop_crane.py` (29 checks). `tools/workshop_crane_pictures.py` renders the pictures below.

**Pictures (round 1)** – `tasks/0617/`, 2560 x 1440 px, made by `tools/workshop_crane_pictures.py` on the web
machine's processor (4 cores, no graphics card). **The app's Final set-up, but 128 samples a pixel instead of Final's
512** – a true Final picture did not finish in 35 minutes here; on the owner's graphics card Final is the normal
choice. The hall shell (floor, two walls, plain columns) is only the picture script's.

| File | Shows | Render time |
| --- | --- | --- |
| `1_whole.png` | the whole crane (15 m, 10 t, double girder) in the hall shell | 8 min |
| `2_trolley.png` | the trolley from above: drum, gearbox, motor, rails, end stops | 17 min |
| `3_hook.png` | the hook block: 4 falls, sheaves, hook with its latch | 11 min |
| `4_carriage.png` | an end carriage on its rail: wheels, buffer, rail clips | 25 min |
| `5_girders.png` | double girder (left) next to single girder (right), both 5 t, on their own columns | 13 min |
| `6_capacity.png` | 32 t (left: 8 falls, walkway and handrail) next to 5 t (right) | 12 min |
| `7_lift_and_move.mp4` | the lead motion "Lift and move", 8 s, 960 x 540 px, 24 samples (preview look) | 23 min |

**The owner's OK (11 Dec 2026), his words:** "It looks good. colours should also be easily selected by the user for
the crane parts (with a few sections to change) there should also be posibility for wireless controller, and have this
be included in scene and posibility to not include in scene. is the cable simulated when accelerating it that it isnt
just a solit cable straight down the same for the lifted object that it might move arround alittle simulated (the
simulation part can be toggled on and off)"

**Round 2 – his wishes, as far as they fit this task's area:**

- **A colour per section.** The crane's choices have four colours: `colour` (the bridge: girders, end carriages,
  handrail), `colour_trolley`, `colour_hook` (both empty = as the bridge) and `colour_runway` (empty = grey RAL 7001);
  `core.SECTIONS` names them for the maker's colour rows (0623). Each section is a material group of its own in
  3 Looks ("Crane paint", "Crane trolley", "Crane hook block", "Crane runway"; a crane in other colours gets groups
  named with the colour), so the colours can be changed there today. A remake repaints only the section that
  changed; a part the user moved to a group of their own stays there.
- **Radio remote in the scene, or not.** Control "RADIO" (was: only a receiver on the bridge) now also makes a
  hand-held remote (two joysticks, emergency stop, aerial) on a small stand beside the start of the runway – behind
  the bridge's parking place, where the hook never comes. The remote is an object of its own, unlocked: the user may
  move it (into a person's hands); a remake leaves a moved remote where it is. `remote=False` leaves it and its
  stand out. 1,232 triangles; the heaviest crane is now 36,276 (limit 40,000).
- **Not done here – the swinging rope and load:** today the rope hangs straight down and nothing swings. A swing
  needs a pendulum worked out from the bridge's and trolley's acceleration at Build, a hook block that can tilt, a
  load on the hook (the Lifting lane's rigging) and an on / off switch – outside this task's area (`animation.py`,
  the lifting lane). **Follow-up task for the lead** (see open points).
- `8_colours_remote.png`: a crane with a blue bridge, orange trolley, yellow hook block, dark grey runway and the
  radio remote on its stand in front (same settings as pictures 1–6).
- No independent tester for round 2 (a small addition along the existing pattern; 8 new tests by the worker, the
  independent file's 105 cases still pass).

**Tested and measured** (web machine, 4 cores, no graphics card; Blender 5.2.3):

| Crane | Triangles (crane + runway) | Falls · rope · wheel |
| --- | --- | --- |
| 5 m · 1 t · single | 19,824 + 592 (10 m) | 2 · 6 mm · 125 mm |
| 8 m · 5 t · single | 23,360 + 724 (16 m) | 4 · 10 mm · 200 mm |
| 15 m · 10 t · double | 28,088 + 5,184 (24 m) | 4 · 14 mm · 315 mm |
| 28 m · 32 t · double | 34,488 + 8,244 (40 m) | 8 · 18 mm · 630 mm |
| 35 m · 50 t · double | 33,924 + 12,120 (60 m) | 8 · 22 mm · 710 mm |

Swept: 7 spans x 10 capacities x single / double x both supports = 280 cranes; the heaviest 35,044 triangles, the
runway at most 344 a metre; every mesh finite.

- Make: 0.53–0.68 s (shapes 0.05–0.07 s of it); remake (new span / height / capacity) 0.10–0.18 s; one slider step of
  the lead motion 0.5 ms (bpy module; the PC-check line: make 0.53 s, remake 0.10 s, a step 0.46 ms); in the real app
  made in 0.55 s, changed in 0.15 s.
- Rope: its lowest point is on the hook block's sheave axis within 0.01 mm at every hook height tried, in the real
  app too, also in a project reopened with Python scripts off (the driver is a simple expression).
- Clash check: 0 rows along Lift and move on the crane alone and in the tour animation over the test mill. It found
  one real fault on the way: the bridge's current collector ran through a runway beam stiffener (fixed).

**Independent tests (subagent, did not write the code):** 105 cases written from the brief; it found **18 faults**,
all fixed, its tests now pass without marks: the hook could go under the floor (and `fitted()` was not stable); on
walkway cranes the crab's hoist drive ran through the bridge cabinet; the single-girder trolley ran through the
pendant; the collector arm cut the conductor line on shallow girders; monorail wheel flanges sat in the girder's
flange; the end stops' gussets were inside-out; a remake with the runway off lost a sub-assembly, did not repaint a
new colour, did not bring back a removed hoist joint's rope driver and made a 4th joint after a deleted sub-assembly;
`remove()` left the rope in the clash check's leave-out list; NaN / wrong types in saved data and in `make(at=)` /
`lift_and_move`; **8 falls were not plumb** (27–35 mm, 3.1°) – the upper sheaves now sit turned in forks under a
beam; a conductor-line bracket cut the monorail's side plate (5 m span); the crab's frame touched the handrail's end
return (50 t, short spans). Not tested by it: undo, and the app's own clash check on every size (the tour's is).

**Subagents:** two read-only Explore agents at the start (materials; app-made models and joints) and the independent
tester above. Nothing of theirs was merged by hand except the tester's test file; its findings were fixed by the worker.

**GitHub runs:** 2 lane runs (the first red: the tour stop stood after the Output group and the version stamps
named a later version – both bookkeeping; the second green, 20 min); 1 `[full run]` (green, 33 min, 61 jobs); after
the claim a second full run instead of a catch-up, because the merge of `main` needed hand work (below) – 133 jobs,
12 min, one job red for a reason outside this task (`test_drum_side_0409_independent`'s time box: 1.54 s against
1.5 s on a busy runner), that one job re-run: green; `main`'s own run was a docs run (the last merge brought only
task-list files) and published the release.

**The claim:** the `[full run]` was green at 18:12 (Amsterdam); the claim was held by 0627a, then taken by 0620a and
by 0603 seconds after it came free (a poll every ~10 s was too slow – a direct `--claim --task 0617` every 2 s got
it at 19:46); held 19:46–20:39 (53 min: merge by hand, local tests, the run, a re-run of one job, a second merge of
task-list files).

**The merge of `main` (by hand, so a full run):** `main` had split the test tour into one file per set (0585d3) and
made every real-app test declare itself (0585a). The crane's set and stop moved to
`blender/tour_sets/workshop_crane.py` (`order=645` / `1045`), its real-app test got a `META`, the lists in
`ci_check_pccheck.py` / `ci_real_app.py` are `main`'s, `tests/data/tour_dump_0585d3.json` written again (only the
crane's set and stop added, the later stops' numbers moved by one).

**Open points / follow-up tasks:**

- **Owner's wish, 11 Dec: the rope and the load swing a little when the crane speeds up and stops, switchable on /
  off.** A task of its own (suggested: a damped pendulum in `core/`, driven by the joints' built keys; the hook
  block on two tilt joints under the trolley, the rope's falls following; the load = what hangs on the hook in the
  lifting plan; a tick box "Swing" per crane; baked at Build so playing costs nothing).
- **Owner's wish, 11 Dec: colours "easily selected by the user"** – the choices and the groups are there; the colour
  rows and the Pendant / Radio / remote choice belong in the maker window (0623's brief should name them:
  `core.SECTIONS`, `control`, `remote`).

- "Update to new revision…" and the Up-axis buttons still show for an app-made root (outside this task's area).
- The drum, wheels and sheaves do not turn with the motion; no festoon cable to the trolley (a conductor line is
  drawn); the hook does not swivel.
- With supports "HALL" the runway beams need the hall's columns (0618) – the pictures' shell has plain ones.
- The session's machine was restarted twice during long renders (nothing was lost that was pushed); pictures are
  pushed one by one since.
- For 0623: `fitted()` raises a rail that is too low for the crane without a word (up to +1.2 m: 35 m / 50 t single
  at 2.5 m); `problems()` says it – the maker window should show that line.
- After `remove()` the crane's material groups stay (they may be in use) and a lead motion made for it still names
  the removed joints.
