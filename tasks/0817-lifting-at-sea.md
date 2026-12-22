# 0817 – Lifting on a moving ship: the load moves with the deck once, and one spreader after a model update

**Who:** worker · **Model:** Opus · effort Medium · **Status:** running · **Branch:** claude/wonderful-tesla-gseljr
**Started by:** lead, 22 Dec 2026 (0735's report, "Open points"; owner 22 Dec: write the brief)
**Area:** `blender/vessel_motion.py` (`followers`), `blender/lifting.py` and `blender/lifting_multi*.py` (what rides on the deck), `blender/lifting_wrap.py` (`after_model_update`, `put_on`, `take_off`); in `blender/lifting_rig.py` only `_attach`, `_detach` and `after_model_update`; their tests
**Not:** `_draw`, `_draw_wrap_spreader` and `core/lifting_shapes.py`: **0813 runs there** · the crane models (0807b – d run) · ratings (0816) · swinging loads (0803)

## Goal

A film of a lift on a ship at sea is right: crane, hook, slings, load and mats move together with the deck. After a model update there is one spreader, not two.

## Background

All found by 0735 while comparing the 3D page with the app. They are faults of the app; the page copies them.

1. **A load on one crane gets the ship's motion twice** (326 – 624 mm off). Probably: the load's model root rides on the ship
   (`vessel_motion.followers` takes every model root), and the load's parts hang on the hook (`FR hang`), which already rides on the ship.
2. **The beam of a two-crane lift and the crane mats get no motion** (301 – 640 mm off). Probably: neither is in `followers`; only loads made as a box are.
3. **After a model update the spreader, its top legs and the link are drawn twice** (`FR spreader …` and `FR gear …`). Probably:
   `lifting_wrap.after_model_update` puts the slings on again and draws a spreader of its own, while the one that hangs on the hook is still there; `take_off` only removes the first kind.

"Probably" = the lead read the code and did not run it. Repeat each case first and say what the cause really is.

## Do

1. A test per fault, red first. Compare places with the same lift on a still sea, moved with the deck: at most 1 mm apart.
2. Repair 1 and 2 for every way to lift: a model as load, a box, two cranes, slings round a part, a spreader, own gear, the workshop crane on a deck, mats.
3. The whole course: load on deck → hung → lifted → set down on deck, and set down on something that does **not** ride along (a quay, the seabed). Say in one line what the app does with a load that changes from ship to quay.
4. Repair 3, also with own gear, with two loads, and after two updates in a row.
5. Save and open, Ctrl+Z, Stop, vessel motion switched off and on: no constraint left behind, nothing jumps.
6. The 3D page and the Film show the same places (0735's comparison, now with vessel motion).

## Done when

- [ ] the three faults are repeated, explained and gone; tests hold them
- [ ] the still-sea places are the same as before to the last digit
- [ ] an older project with such a lift opens right; a short line in `changes/0817.md` tells that a film made before may look different
- [ ] a look at the pictures: one film frame before beside after, in `tasks/0817/`
- [ ] ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

_Not started._
