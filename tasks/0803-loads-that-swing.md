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

**Who:** worker · **Model:** Opus · effort Medium (the prep solved the hard part) · **Status:** open – can start · **Branch:** the session's
**Area:** new `core/swing.py`, new `blender/swing.py`; `blender/animation.py` (one call in `_bake`, one in `clear_keys`), `blender/joints.py`, `blender/props.py` (two fields at the end of `FRJoint`), `fields.json`, tests
**Not:** `core/workshop_crane.py`, `blender/workshop_crane.py` (0626a runs there; c) · every panel, default and plan sheet (b, c) · cables and paths (0532g runs there)

Take `core/swing.py`, `blender/swing.py` and the two tests from the prototype, not the branch as a whole. The setting is on the joint and starts at None, so nothing visible changes yet.

**Done when:**
- [ ] called in `animation._bake` after the parts' keys and before the camera, and in `clear_keys`; None writes no key and costs no time
- [ ] `FRJoint.swing` (None) and `swing_top` in `fields.json` as choice, carried by `joints.to_specs` / `rebuild_from_specs` (test: a model update keeps them)
- [ ] a crane that only joints move is worked out from the joints' keys, without a pass through the frames; ships, tables and mechanisms keep the pass; the same directions either way (test); Build time before and after on the demo and the Stress model
- [ ] the touch test looks at the hoist's own movement and never takes the sea for ground
- [ ] the ship: the hoist wire's end stays on the hook block within 1 mm over a built film; None = today, to the last bit
- [ ] the same swing at 24, 30 and 60 frames a second; Build twice = the same
- [ ] Stop, Build again, undo after Build, save and reopen, the render queue: tested
- [ ] the 3D page's Film swings, its sliders stay straight (test both)
- [ ] a subagent that did not write it tried to break it (saved projects, a new solver)
- [ ] one green `[full run]`, report, queued with `--no-version`

# 0803b – Placed cranes, own cranes and the lifting plan

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0803a and 0656a merged (same files `lifting_rig.py`, `ui_lifting.py`) · **Branch:** the session's
**Area:** `blender/lifting.py`, `setup_crane.py`, `ui_lifting.py`, `lifting_rig.py` (the live ground row), `core/lifting_sheet.py`, tests, guide

**Done when:**
- [ ] "Load swings" in 8 Lifting plan > Equipment, with a tooltip; a crane placed or set up from now on starts Calm, existing ones stay None (test with a project saved before)
- [ ] the plan sheet and the panel carry DESIGN section 5's sentence when a crane swings; every number the same with None and Lively over a whole film (test)
- [ ] the live "above the ground" row reads the still load
- [ ] slings round a part, a spreader with its own model and 0813's links in the hook swing rigidly with the hook (test)
- [ ] a load on two cranes: straight, said in one line in the lift's box
- [ ] one green `[full run]`, `changes/0803b.md`, report, queued

# 0803c – The workshop's cranes and your own hoist joints

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0803a and 0626a merged; beside 0626b and 0831a (whoever queues second merges `main`) · **Branch:** the session's
**Area:** `core/workshop_crane.py` (the rope only), `blender/workshop_crane.py` (the rope's driver), one row in `ops_maker_cranes.py` / step 6 Cranes and one in `ui_motion.py`; tour, PC check, functions, guide

This is where the owner's wish came from (11 Dec: the rope is "a solid cable straight down").

**Done when:**
- [ ] the falls hang on a Hook modifier and lean with the block, for the overhead crane and 0626a's jibs and gantries; an older project's crane gets it at Build; 0617's two shape-key tests rewritten; the 3D page still shows the rope
- [ ] the row in step 6 Cranes and for a hoist joint in 4 Motion, there with "Rope hangs from"; new workshop cranes start Calm, existing ones stay None
- [ ] tour stop, PC-check line, function entry, guide section and search words
- [ ] a short clip of the workshop crane for the owner in the report
- [ ] one green `[full run]`, `changes/0803c.md`, report, queued

## Not in these tasks

Two cranes swinging one load · wind · the load turning on its rope · a live swing while a slider is dragged · **loads made with Box… are never seen by the clash check** (a fault of today, on the lead's list).

## Report – 0803a (b and c add their own sections below)

_Not started._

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
