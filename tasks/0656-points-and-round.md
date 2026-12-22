# 0656 – Lift points and slings round a part in one set (0656a, 0656b)

**Started by:** lead, 22 Dec 2026, from prep P0656 (`tasks/0656_prep/DESIGN.md`, prototype `prep/0656-points-and-round`, never merged)
**Order:** **0656a** → **0656b**. Nothing new is saved (no `fields.json`, no format step).

## Owner's answers

- 11 and 14 Dec: build it. · **22 Dec, question 1: a load that hangs tilted is allowed, with a warning that says how to level it** ("hangs 6° off level – a sling of 1.85 m on point 1 would level it", amber). OK.
- Question 2 (a ready card "Padeye + sling round a part") was not put to him; the lead takes the ★: yes, one card.

## Since the prep: 0813 and 0824

0813 lets slings hang in the hook's steel: legs now start under a link (`Plan.drop`), and `lifting_rig.py`, `lifting_wrap.py`, `gear_nodes.py`, `gear_window.py` changed. 0824 changes the rating of slings in one line (`core/lifting_set.py`). Read both reports first. The prototype is older than both: take its design and `core/lifting_mixed.py`, and write its edits in the other files again on `main`'s text. Review 0829a (22 Dec) found ratings in the gear window that read too good (contingency, real angles and hitch, a spreader's own mass, side pull); its fix rows A – C come first, and this task keeps their rules for both kinds. A point's leg and a sling round the part must start at the same height under the hook.

---

# 0656a – It works: core, window, Rigging

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0813, 0824 and the fix rows A, B, C of review 0829a merged · **Branch:** the session's
**Area:** new `core/lifting_mixed.py`; `core/lifting_wrap.py`, `lifting_set.py`, `gear_points.py`; `blender/lifting_wrap.py`, `gear_window.py`, `gear_nodes.py`, `lifting_rig.py`, `ui_lifting.py`, `lifting_plan.py`, `ops_lifting_rig.py`
**Not:** card, test model, tour, PC check, guide (0656b) · lifts with several cranes (stay refused) · the 3D page · how gear looks (0825)

**Goal:** one gear set may have padeyes on one side and slings round the part on the other, to one hook or under one spreader. The canvas takes it, Put on the load draws it, Hang on the hook hangs and checks it.

1. DESIGN 3 – 5 is the contract. **The refusals go only in the same push as the legs, the drawing and the rating** (DESIGN 2: without them the points would silently get no sling and no check).
2. Off level by more than 1°: the tilt and the length that would level it, amber, in the window, in Rigging and on the plan sheet.
3. The set's one number: load ÷ the highest use of every item, lift points, their slings and shackles included.
4. Clicking (DESIGN 6): the selected node, else a round hole → lift point, else → sling. Put on writes the chain's length.
5. Rigging's header and list, "3 / 4 legs" from 3 supports, the gear list's angles, the poll at `ops_lifting_rig.py`.
6. A model update keeps both kinds; a part that is gone is said in words.
7. Turn the five tests of DESIGN 7 round. Two cranes, two spreaders and "half under the spreader" stay refused.

**Done when:**
- [ ] the prototype's checks green on today's `main`; + 2 points + 2 slings under LF-20; + a basket + a point in the app; + a strap on a padeye (tilted, with its words)
- [ ] in every hang test the legs' vertical forces add up to the load within 1 %
- [ ] with 3 or more supports no use is lower than the same set with lift points only (all three "3 / 4 legs" choices)
- [ ] sets with only points or only slings: the same numbers as before (existing tests unchanged)
- [ ] **an independent check by a helper that did not write it:** two supports against its own statics, three against C3 (a wrong force is dangerous and hard to see)
- [ ] Put on at most 1 s for one point + one sling under a beam (web machine)
- [ ] one green `[full run]`, `changes/0656a.md`, report, queued for the merge train

# 0656b – It shows: card, test model, tour, PC check, guide

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – waits: 0656a merged · **Branch:** the session's
**Area:** new `tools/make_test_mixed.py`; `core/lifting_set.py` (`template` only), `blender/ops_gear.py` (`CARDS`), new `tour_sets/lifting_mixed.py`, `pccheck/lines/lifting.py`, `core/functions/lifting.py`, `docs/guide/130-lifting.md`

1. Test model `test_mixed.step`: an invented pipe spool about 4 m long, a padeye on one end, plain pipe on the other, each part one solid; copies in `tests/data/` and `fresing_render/data/`.
2. The card "Padeye + sling round a part" (master link, chain with shackle, web sling choked).
3. Tour set `lifting_mixed`: one stop to one hook, one under a beam, made by the real clicks; a PC-check line; the function's entry with guide anchor `lifting-wrap-mixed`.
4. Guide: a section with a picture after "Slings round a part from a spreader", with one line on a load that hangs tilted; the "not both" sentence out; a guide question.

**Done when:** [ ] the stops' and the line's own checks green · [ ] one green `[full run]`, `changes/0656b.md`, report, queued

---

## Report – 0656a (0656b adds its own section below)

_Not started._
