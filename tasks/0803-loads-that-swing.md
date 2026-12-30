# 0803 – Loads that swing on the hook (0803a – 0803c)

**The prep is done; this part is the brief** (lead, 22 Dec 2026, from `tasks/0803_prep/DESIGN.md` and its draft; prototype `prep/0803-loads-that-swing`, never merged). The prep's own brief stands below it.
**Order:** **0803a** now → **0803b** and **0803c**, each when what it waits for is merged. The lead moved the workshop crane's rope from a to c, because 0626a is at work in that file.

## Owner's answers (22 Dec 2026)

- **New cranes start on Calm (3°), Lively is 8°, cranes you already have stay as they are (None).** OK.
- The other questions of DESIGN section 10 were not put to him one by one; the lead takes the ★: the last metre above the ground is guided, so the load sets down without swinging · a load on two cranes hangs straight and the app says so · with None nothing changes, also on a rolling ship.

## Goal

When a crane starts, stops or slews, its load follows a little late, swings and comes to rest. One setting per crane: **Load swings – None / Calm / Lively**. The physics give the timing; the size is held to the style.

---

# 0803a – The swing itself, worked out at Build (no button)

**Who:** worker · **Model:** Opus · effort Medium (the prep solved the hard part) · **Status:** done (22 Dec, on the merge train) · **Branch:** the session's
**Area:** new `core/swing.py`, new `blender/swing.py`; `blender/animation.py` (one call in `_bake`, one in `clear_keys`), `blender/joints.py`, `blender/props.py` (two fields at the end of `FRJoint`), `fields.json`, tests
**Not:** `core/workshop_crane.py`, `blender/workshop_crane.py` (0626a runs there; c) · every panel, default and plan sheet (b, c) · cables and paths (0532g runs there)

Take `core/swing.py`, `blender/swing.py` and the two tests from the prototype, not the branch as a whole. The setting is on the joint and starts at None, so nothing visible changes yet.

**Done when:**
- [x] called in `animation._bake` after the parts' keys and before the camera, and in `clear_keys`; None writes no key and costs no time
- [x] `FRJoint.swing` (None) and `swing_top` in `fields.json` as choice, carried by `joints.to_specs` / `rebuild_from_specs` (test: a model update keeps them)
- [x] a crane that only joints move is worked out from the joints' keys, without a pass through the frames; ships, tables and mechanisms keep the pass; the same directions either way (test); Build time before and after on the demo and the Stress model
- [x] the touch test looks at the hoist's own movement and never takes the sea for ground
- [x] the ship: the hoist wire's end stays on the hook block within 1 mm over a built film; None = today, to the last bit
- [x] the same swing at 24, 30 and 60 frames a second; Build twice = the same
- [x] Stop, Build again, undo after Build, save and reopen, the render queue: tested
- [x] the 3D page's Film swings, its sliders stay straight (test both)
- [x] a subagent that did not write it tried to break it (saved projects, a new solver)
- [x] one green `[full run]`, report, queued with `--no-version`

# 0803b – Placed cranes, own cranes and the lifting plan

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (28 Dec, on the merge train) · **Branch:** `claude/zen-davinci-e07at5`
**Area:** `blender/lifting.py`, `setup_crane.py`, `ui_lifting.py`, `lifting_rig.py` (the live ground row), `core/lifting_sheet.py`, tests, guide

**Done when:**
- [x] "Load swings" in 8 Lifting plan > Equipment, with a tooltip; a crane placed or set up from now on starts Calm, existing ones stay None (test with a project saved before)
- [x] the plan sheet and the panel carry DESIGN section 5's sentence when a crane swings; every number the same with None and Lively over a whole film (test)
- [x] the live "above the ground" row reads the still load
- [x] slings round a part, a spreader with its own model and 0813's links in the hook swing rigidly with the hook (test)
- [x] a load on two cranes: straight, said in one line in the lift's box
- [x] one green `[full run]`, `changes/0803b.md`, report, queued

### Report – 0803b (28 Dec 2026)

**What changed**
- **Load swings: None · Calm · Lively** in 8 Lifting plan > Equipment, for every crane. A crane placed or set up from now on starts Calm; a crane
  in a project stays None. The choice is the hoist joint's own (0803a's field): nothing new is stored on the crane.
- **The plan keeps the numbers of the load that hangs still**: height above the ground, clearance, the plan drawing, the exclusion zone, the
  CoG label. Before, those were read where the picture shows the load. The panel and the plan sheet say DESIGN section 5's sentence; the words
  take the same number of lines for every choice, so the rows below stay where they are.
- **Two cranes on a load:** one line in the lift's box, *In the film the load hangs straight …*.
- **A loader crane's fixed hook** (not in the brief): the load hangs straight and the row says so. That hook is pinned to the boom and is no
  part of what the hoist carries: the slings would have swung about 7 cm out of it.
- **The plan's "worst moment"** is now the first of equally bad ones. Slewing at one radius uses the crane the same all along, and the last digit
  of a float picked the frame (79 or 109) that the sheet names.
- PC-check line and function `lifting.load_swings`, guide section *The load swings in the film*, search words, a guide question, the Equipment picture.
  **No tour stop of its own:** `load_swings` (0803c) shows the function; the function entry points to it.

**Tested and measured** (web machine, 4 cores, no graphics card)
- PC-check line: 6 t skid on an AT-40, slew 40° in 4 s: None 0°, Calm 2.7°, Lively 7.5°; Build of that film 0.18 s.
- Every number with None and with Lively the same (to 0.1 mm) at every 6th frame of a 526-frame film, with a container beside the load; the
  path check and the sheet asked for at the frame that leans most. The moment of the closest approach differs by up to 0.01 frame.
- The still places worked out against a scene whose loads really hang straight: within 0.02 mm, for the parts, the slings and the whole crane.
- Slings on lift points with the link in the hook, round a part, on a spreader, across, a spreader with its own model: rigid with the hook.
- **Found by the tests and fixed:** the live clearance said 1.11 m where 1.32 m was right while the load leaned (its parts hang by a constraint,
  not by a parent, so the first version missed them).
- New: `tests/test_lifting_swing.py` (15 tests), one in `test_lifting_path.py`. Changed on purpose: `test_deck_cranes_independent.py` measures the Hold of an
  A-frame with Load swings on None (a new crane's hook now rises up to 5 mm when it swings).

**Runs:** two full runs. The first (52327722970) was red because of this change, in places the area's own tests do not reach:
- a load on a ship: the live clearance followed the ship's motion instead of the hook (0.2 – 0.3 m wrong at frames that lean); fixed at its cause;
- Build's note "the load hangs straight" now came for every lift with two cranes, as they start Calm: it comes only for a style picked by hand;
- tests that measure a winch or a sailing ship alone (`test_lifting_sea_independent.py`, `test_vessel_sail_breakers.py`) now set None.

  The second (52336014221): 173 of 175 jobs green at once. `test_library_keep.py` (a known random one) and the Windows PC check's guide search
  (53 ms, 50 allowed) were red; only those jobs were run again: green.

**Model · effort:** Opus · Medium, right for it. No subagents; the second AI's review comes after the merge.

**Open points**
- The live clearance looks at the still load; the clash check looks at the swinging one (as DESIGN says).
- A fixed hook that swings on its pin would need the hook under the hoist joint; not done.

---

# 0803c – The workshop's cranes and your own hoist joints

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (26 Dec, on the merge train) · **Branch:** `claude/sweet-brown-1tu4xw`
**Area:** `core/workshop_crane.py` (the rope only), `blender/workshop_crane.py` (the rope's driver), one row in `ops_maker_cranes.py` / step 6 Cranes and one in `ui_motion.py`; tour, PC check, functions, guide

This is where the owner's wish came from (11 Dec: the rope is "a solid cable straight down").

**Done when:**
- [x] the falls hang on a Hook modifier and lean with the block, for the overhead crane and 0626a's jibs and gantries; an older project's crane gets it at Build; 0617's two shape-key tests rewritten; the 3D page still shows the rope
- [x] the row in step 6 Cranes and for a hoist joint in 4 Motion, there with "Rope hangs from"; new workshop cranes start Calm, existing ones stay None
- [x] tour stop, PC-check line, function entry, guide section and search words
- [x] a short clip of the workshop crane for the owner in the report
- [x] one green `[full run]`, `changes/0803c.md`, report, queued

### Report – 0803c (26 Dec 2026)

**What changed**
- **The rope leans with the hook.** An overhead crane's falls – also a jib crane's and a gantry's – hang on the hoist joint by a Hook
  modifier (before: a driven shape key that only went down). A crane from an older project gets such a rope at Build, and
  only once its load swings; with None nothing changes. A copied crane's rope hangs on its own hook.
- **Load swings: None · Calm · Lively** – in the Surroundings maker, step 6 Cranes (new cranes start Calm, those in a project stay None), and for a
  hoist joint of your own in 4 Motion > Joints > *Set-up: what moves, axis, type*, for a slide within 10° of plumb. There "Rope hangs
  from" is written **Hangs from**: the longer label was cut off at the panel's normal width. It stays grey for the app's own
  cranes, which know it.
- Another choice after Build marks the film as changed (Build & play again). A crane the film does not move costs nothing.
- **3D page:** the rope leans in the Film; the sliders keep it straight. Older ropes go along as before.
- Tour stop `load_swings`, PC-check line `scene.load_swings`, function `joints.load_swings`, guide section *Loads that swing on the hook*,
  search words, two guide questions, picture of step 6 made again.
- **`ci_layout.TARGET_MIN` 6.5 → 7** (0908a brought the same change to `main` first): `main` stood at exactly the allowed 178 jobs, so any new test file failed
  `test_full_plan_covers_everything_once_and_fits_the_target`. The recorded times were three days old and too short (`test_parts_kinds.py` five
  times, it ran out of its 15 minutes): times of train 0.2.682 recorded. 171 jobs now, the planned length is the same (9.6 min).

**Clip for the owner:** `tasks/0803/workshop-crane-swing.mp4` (13 s, 160 kB: Calm beside Lively, an invented load).

**Tested and measured** (web machine, 4 cores, no graphics card)
- The tour's film (10 t crane, 8 m span, bridge runs 5.6 m in 3 s and stops): None 0°, Calm 2.8°, Lively 7.8°; Build 0.05 s.
- Overhead crane, pillar jib and gantry, straight and turned in the scene: rope on the block's and the trolley's sheaves within 0.2 mm
  in every frame looked at. An older project's rope: the same place as before within 0.1 mm.
- The page's rope against Blender's: within 1 mm (Python twin), 1.5 mm in a real browser.
- Drawing step 6 with two cranes: 1.4 ms (limit 5).
- Real app: step 6 Cranes 12 / 12, workshop crane 29 / 29. The set's two films: 0 clashes. New tests: `tests/test_workshop_crane_swing.py` (18).
  The old rope tests (shape key, driver) are rewritten for the new rope.
- Found by the new tests and fixed: a page saved while the load leaned showed the rope up to 17 cm off; a rope deleted
  by hand and made again hung beside its trolley; step 6 asked for the hoist by a look through the whole file at every redraw.

**Runs:** two full runs. The first (51887946548) was red: the undo test still expected None on a new crane (my change), one piece ran out of
  its 15 minutes (old test times, above), one GitHub machine hung while fetching the code. The second (51893631144): one machine hung the same way
  before any test; that piece alone was run again. **Seen twice in one morning: `actions/checkout` hanging until the job is stopped** – a time limit on that step would
  save the piece (for the CI lane).
  **Sent back once by the train** (26 Dec 06:46, conflicts with 0912, 0880a, 0856e): `main` merged in – its short `CLAUDE.md` and its `ci_layout.py`
  taken as they are, both tasks' lines kept in `joints.py` and `ui_motion.py`, the lists written again; then a third full run (51944512468): one machine hung
  fetching the code, and `test_parts_kinds.py` ran out of the 15 minutes (12 min on that machine). The parts library's checker looked at the same sizes
  again and again (11,366 looks, 4,712 different ones): each now once, 490 s of work became about 330 s, nothing left out. The fourth (51947073813): green but
  for one more machine that hung fetching the code; that piece alone was run again: green. That makes four such hangs in four full runs.

**Model · effort:** Opus · Medium, right for it. No subagents; the second AI's review comes after the merge.

**Open points**
- A file exported to the 3D page while the load leans holds the rope a little skewed until the page's own script draws it; only another glTF
  viewer shows that.
- A swinging quadrant that lays a cable (0865a's note) is not solved: Build says so, as before.
- 0803b (placed cranes, the lifting plan) still waits; until then a placed crane's hoist has the row in 4 Motion too.

## Not in these tasks

Two cranes swinging one load · wind · the load turning on its rope · a live swing while a slider is dragged · **loads made with Box… are never seen by the clash check** (a fault of today, on the lead's list).

## Report – 0803a (b and c add their own sections below)

A load on a crane's hook can swing; it is worked out at Build. There is no button yet, so nothing changes for the owner until 0803b and c.

**What it does.** A hoist joint says None, Calm (at most 3°) or Lively (at most 8°), and how far above it the rope comes off its sheave (`FRJoint.swing`, `swing_top`; None for every existing joint). Build works out a pendulum in real time and writes keys on ONE object per crane, the hoist joint's frame. Block, falls, slings and load follow it. The last metre above the ground is guided by hand; a load on two cranes hangs straight and Build says so.

**Numbers (web machine, 4 cores, no graphics card)**

| | None | Calm |
| --- | --- | --- |
| Build, Stress model (11,228 parts, 251 frames; read from the joints' keys) | 1.2 s | 3.5 – 3.9 s |
| the same, forced through every frame (to compare) | – | 19.2 s |
| Build, demo ship (1,489 frames; the sea moves the crane: every frame is read) | 16.2 s | 27.0 s |

- Demo ship, a Lively film of 10 s: the hook goes up to 0.91 m aside (6.1°); the hoist wire's end stays within 0.001 mm of the block (asked: 1 mm). None: every key, hook place and wire end the same to the last bit as with the new step taken out of Build.
- From the keys and through the frames: the same directions within 0.01° (limit of the test), with slew, luff, telescope and hoist moving.
- 24, 30 and 60 frames a second: within 3 % of the largest angle. Build twice: identical.
- Render queue: the load in its pictures within 15 mm of this Build; the swing moves it 362 mm.

**Tests:** `test_swing_core.py`, `test_swing_app.py`, `test_swing_build.py` (both ways of reading, model update, queue, the 3D page's Film and sliders), `test_swing_breakers.py`, `test_demo_project_swing.py`, `tools/ui_test_swing_undo.py` (real Blender: undo and redo round Build and Stop, 11 checks).

**The independent tester** (one subagent that did not write the code) found nine faults; its tests are in `test_swing_breakers.py`. Fixed: a hoist step in 0 s stopped Build; Hang, Set down and Reeve pressed while the load leans left it leaning after Stop; a frame's own delta place was wiped; a mirrored model swung the wrong way; a hook on a hook that cannot swing did not swing; the rotation mode was not put back. Said by Build instead: keys changed by hand, a slanted hoist. Accepted: a stretched model (all three under the limits below).

**Known limits, for b and c**
- **The workshop crane's drawn rope stays straight** until 0803c.
- Ships, mechanisms and cylinders cost a pass through the frames (demo: +11 s).
- The vessel's motion changed after Build: the swing is the old one; 6 Animation asks for Build & play.
- Keys changed by hand and kept at the next Build are not in the swing, as they are not in hoses and cables: Build says it.
- A hoist that runs more than 10° off plumb hangs plumb: Build says it. For c: do not offer the row on a slanted slide.
- The film gets longer through a kept key past its end: the last lean stays for those frames.
- A model stretched more one way than another swings a little off (0.2 m at twice the height).
- Not tried: a hoist that follows by table, a hoist on a cylinder, Use this set-up on…, templates.

**Not a visible function:** no tour stop, PC-check line, guide section or What's new (they come with b and c); queued with `--no-version`.

**Runs:** one `[full run]` (51181488206), green at the 5th attempt: every other job green at once; the job with `crashstart` was red four times (it closes Blender at 9 s, before the app has looked, on a slow runner – task 0832; 16 of 16 on the web machine), only that job was run again. **Model:** Opus · Medium was right.

---

# The prep's brief (done 22 Dec 2026)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** prep done (22 Dec)
**Started by:** lead, 22 Dec 2026 (owner, 11 Dec, at the workshop crane: the rope is "a solid cable straight down"; the load should "move around a little", and it must be possible to switch it off)
**Area of the prep:** `tasks/0803_prep/` on `main`; prototype on `prep/0803-loads-that-swing` only.

## Goal

When a crane starts, stops or slews, the load follows a little late, swings and comes to rest. One switch per crane, off for a plain technical film.

## Background

- Today every hook hangs straight down: workshop crane, mobile and crawler cranes, the ship's crane, a lift with two cranes.
- 0617's report has a sketch (open points). 0680 tried a swinging load: `swing.py`, 4.500 s against 4.486 s in theory on a 5 m rope, 4 µs a frame. The file is in `tasks/0680/proto/` on branch `claude/zen-darwin-0qwlqr`.
- Worked out **at Build** from the joints' keys, stored as keys: the same result at every Build, nothing runs while playing. The rope's length changes while hoisting, and that changes the swing.

## The prep works out

1. Which parts must follow: hook block, falls, gear, slings, the load, a camera that rides along. How that hangs together with `lifting_rope.py`, `lifting_rig.py` and slings round a part.
2. One simple setting in words (none, calm, lively) and what it means. Default for a new crane.
3. A load on two hooks, a load that touches the ground or is guided, a ship that rolls under her crane: do it, or leave the load straight and say so.
4. The checks: clash check with a swinging load; the lifting plan's numbers stay those of the still load, in plain words.
5. **Clips for the owner** (small, invented models): workshop crane stopping, mobile crane slewing, ship's crane in a sea; each still beside swinging.
6. `DESIGN.md`, `BRIEF-DRAFT.md` with pieces, model and effort, at most 5 questions.

## Done when

- [ ] period and damping checked against theory; twice the same result; frames per second of the film (24, 30, 60) do not change the swing
- [ ] the clips, the design and the draft are on `main`, `[skip ci]`; the prep's row says done

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
