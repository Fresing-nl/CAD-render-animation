# 0817 – Lifting on a moving ship: the load moves with the deck once, and one spreader after a model update

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (on the merge train) · **Branch:** claude/wonderful-tesla-gseljr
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

- [x] the three faults are repeated, explained and gone; tests hold them
- [x] the still-sea places are the same as before to the last digit
- [x] an older project with such a lift opens right; a short line in `changes/0817.md` tells that a film made before may look different
- [x] a look at the pictures: one film frame before beside after, in `tasks/0817/`
- [x] ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

**Result:** a lift on a moving ship is right: crane, hook, slings, load, spreader, own gear and mats stand within 0.01 mm of
the same lift on a still sea moved with the deck (web machine, test models). After a model update there is one spreader.
Picture: `tasks/0817/film_frame_before_after.jpg` (frame 56, the box beam under the SB-10; before: the slings float beside it).

**The three faults, repeated first** (largest error over 3 slider places and 4 moments, mm):

| Lift | before | after |
| --- | --- | --- |
| Load on one crane: lift points / slings round a pipe / under a spreader / across two padeyes / box under own gear | 203 / 225 / 174 / 206 / 483 | ≤ 0.006 |
| Two cranes: the beam (spreader) | 315 | ≤ 0.006 |
| Crane mats | 180 – 562 | ≤ 0.006 |

1. *Twice:* as the lead thought. The load's model (or box) rides on the ship, and the hook it hangs on rides too. Now a hung load
   first loses the motion of what it stands on (constraint "FR vessel off"), then gets the hook's.
2. *None:* as the lead thought. The empties a multi-crane lift hangs on, and the mats, were in no list. They now ride like the crane.
3. *Two spreaders:* as the lead thought. The update put the slings on again with a spreader of their own, while the one on
   the hook was still there. Now what hangs on the hook is left alone, and slings whose part has the same section in the same
   place stay exactly as drawn; only changed ones are worked out again. (Working out an unchanged sling again moved it up to
   ~14 mm: the solver's own spread.)

**From ship to quay, in one line:** set down on the deck a load rides with the ship; set down on something that does not ride (a
part marked Still, the user's own object, the seabed) it stays there, until it is hung again.

- Hang and Set down now hold the ship still while they work it out, so the moment you press them does not matter.
- `lifting_rig.py`: only `_attach` and `_detach` changed (`after_model_update` needed nothing). Also touched outside the brief's area:
  `ops_lifting.py`, `ops_lifting_rig.py` (the buttons), `web3d_env.vessel_modes`.
- New saved key `fr_ashore` (choice) on the empty of a load set down on something still. No upgrade code: a lift from before gets its
  constraints when the project opens.

**Tests:** `tests/test_lifting_at_sea.py`, 33 tests: six ways to lift, mats, the workshop crane, deck to deck, down on a quay, crane or
rigging removed, off / on, Stop, save and open, Ctrl+Z, model update (six set-ups, still and at sea, two updates in a row and once set down),
the 3D page for all six lifts, the Film for the five on one crane. On the old code 29 fail (some only because the new functions are not there). Switched off, every
place is the same to the last digit and no constraint is left. Locally the lifting, vessel, sea and page tests: 4,095 passed; one
speed check (`test_drag_is_no_slower_with_the_plan`) failed beside four busy processes and passed 3 of 3 alone.

**Older projects:** the six lifts saved at sea with the code from before this task and opened with the new: ≤ 0.007 mm off (180 – 569 mm
when opened with the old code). Done once by hand, not a kept test.

**GitHub:** one `[full run]`, green the first time (run 51073559578, 13.4 min, 168 jobs). No lane runs before it.

**Open points**
- A load hung **while the ship was moving** in an older version keeps the small offset stored then: press Hang on the hook again (in What's new).
- Set down over open water finds the sea's surface before the seabed (as before; not changed here).
- Lift path > Propose reads the moment shown; at sea, propose with vessel motion off.
- The load does not swing (0803).
- No separate check by someone who did not write it: the second AI's review after the merge (section 2).

**Model and effort:** Opus · Medium: right.
