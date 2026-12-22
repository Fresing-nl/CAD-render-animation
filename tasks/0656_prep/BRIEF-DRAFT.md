# 0656a / b – Lift points and slings round a part in one set

> **DRAFT – lead review.** From prep P0656 (22 Dec 2026), `tasks/0656_prep/DESIGN.md`. The lead turns it into
> `tasks/0656-points-and-round.md` and fills in the owner's two answers (DESIGN section 8; the ★ is assumed below).

**Owner's answers behind it:** 11 Dec, 0604 answer 1 (refused for now) · 14 Dec, 0655 Q4 (build it now).
**Order:** 0655e merged → 0656a → 0656b. Prototype: `git show origin/prep/0656-points-and-round:<file>`; **never merge that
branch**. Nothing new is saved (no `fields.json`, no FORMAT step).

---

## 0656a – It works: core, window, Rigging

**Who:** worker · **Status:** open · **Branch:** `task/0656a-points-and-round`
**Model:** Opus · effort Medium (the solver part is proven in the prototype)
**Area:** new `core/lifting_mixed.py`; `core/lifting_wrap.py`, `lifting_set.py`, `gear_points.py`; `blender/lifting_wrap.py`,
`gear_window.py`, `gear_nodes.py`, `lifting_rig.py`, `ui_lifting.py`, `lifting_plan.py`, `ops_lifting_rig.py`

### Goal
One gear set may have padeyes on one side and slings round the part on the other, to one hook or under one spreader: the
canvas takes it, Put on the load draws it, Hang on the hook hangs and checks it.

### Do
1. Take the prototype's changes and its two test files (rename: without `_prep`). DESIGN 3 – 5 is the contract.
2. The words for a load that does not hang level (over 1°): the tilt and the length that would level it, amber.
3. The set's one number: load ÷ the highest use of every item, not only the slings round a part; the canvas's dots of
   lift points, their slings and shackles from the hang (`gear_nodes.rated`).
4. Clicking (DESIGN 6): the selected node, else a hole → lift point, else → sling. Put on writes the chain's length.
5. Rigging's header and list, "3 / 4 legs" from 3 supports, the gear list's angles, `ops_lifting_rig.py:226`.
6. A model update: both kinds stay; a part gone is said in words, never an error.
7. Turn the five tests of DESIGN 7 round. Two cranes, two spreaders and "half under the spreader" stay refused.

### Done when
- [ ] Prototype checks green; + 2 points + 2 slings under LF-20; + a basket + a point in the app; + a strap on a padeye
- [ ] In every hang test the legs' vertical forces add up to the load (within 1 %)
- [ ] With 3 or more supports no use is lower than the same set with lift points only (all three "3 / 4 legs" choices)
- [ ] Sets with only points or only slings: same numbers as before (existing tests unchanged)
- [ ] An independent check by a helper that did not write it: two supports against its own statics, three against C3 (a
      wrong force is dangerous and hard to see)
- [ ] Put on ≤ 1 s for one point + one sling under a beam (web machine); times in the report
- [ ] What's new in `changes/0656a.md`; report; queued for the merge train

### Not in this task
Card, test model, tour, PC check, guide (0656b) · multi-crane · the page (0735; tell its worker that a hang's `legs` now
hold both kinds).

---

## 0656b – It shows: card, test model, tour, PC check, guide

**Who:** worker · **Status:** open – after 0656a · **Branch:** `task/0656b-points-and-round-visible`
**Model:** Sonnet · effort Medium
**Area:** `tools/make_test_mixed.py` (new), `core/lifting_set.py` (`template` only), `blender/ops_gear.py` (`CARDS`), a new
`tour_sets/lifting_mixed.py`, `pccheck/lines/lifting.py`, `core/functions/lifting.py`, `docs/guide/130-lifting.md`

### Do
1. Test model `test_mixed.step`: an invented pipe spool about 4 m long, a padeye (round hole) on one end, plain pipe on the
   other, each part one solid; copies in `tests/data/` and `fresing_render/data/`. (`test_wrap.step` has no padeye.)
2. The card "Padeye + sling round a part" (master link, chain with shackle, web sling choked).
3. Tour set `lifting_mixed` with a stop to one hook and one under a beam, made by the real clicks (`pick_ray` on the
   hole and on the pipe); a PC-check line on it; the function's entry with guide anchor `lifting-wrap-mixed`.
4. Guide: a section with a picture after "Slings round a part from a spreader"; the "not both" sentence out; a search
   question.

### Done when
- [ ] Tour stops' and PC-check line's own checks green; `changes/0656b.md`; report; queued for the merge train

### Not in this task
How it hangs or is rated (0656a).
