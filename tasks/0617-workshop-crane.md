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

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
