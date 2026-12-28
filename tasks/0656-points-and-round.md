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

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0813, 0833a and 0833b merged (0824 is in) · **Branch:** the session's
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

**Done.** One gear set takes lift points on one side and slings round the part on the other, to one hook or under one
spreader: the canvas takes it, Put on the load draws it, Hang on the hook hangs and checks it.

**What changed**
- New `core/lifting_mixed.py`: both kinds hang in one solve; each lift point's leg is rated with its shackle as it hangs. The
  refusal "not both – for now" went in the same push as legs, drawing and rating.
- Clicking: the selected node first, else a hole a shackle's pin fits is the next lift point, any other face the next sling.
- Put on the load shortens a lift point's chain in whole links until the load hangs level and writes that length into Rigging.
- Off level by more than 1°: amber words with the length that would level it, in the window, in Rigging and in the gear list
  of the plan sheet. A length is only named after it was hung as the words say it.
- The set's number counts every item: slings, lift point slings, shackles with their side pull, the spreader's mass. The
  numbers of the hang go through 0833a's one place (`gear_rating.py`), so window, Rigging and plan say the same.
- Rigging: "1 lift point + 1 sling", a C4 row for the lift points beside the one for the slings, "3 / 4 legs" from 3 supports.
  Hang on the hook can be pressed for a set with only slings round a part (it was grey).
- Model update: both kinds are kept, a lift point whose part is gone is said in words.
- Guide: only the sentence "not both" was corrected; the rest is 0656b's.

**Tested** (4-core web machine)
- `tests/test_lifting_mixed.py` (11), `test_lifting_mixed_app.py` (14: hook, 3 supports, SB-10, 2 + 2 under LF-20, basket +
  point, a strap off level and its length tried, all three "3 / 4 legs" choices against C3, update, panel words),
  `test_lifting_mixed_check.py` (28, by the independent helper). DESIGN 7's five tests turned round. Vertical forces add up to
  the load within 1 % in every hang tested.
- Sets with only one kind: 484 existing lifting and gear tests green without a change to their numbers.
- **Put on the load, one point + one sling under a beam: 0.58 – 0.92 s** (the first press; to a hook 0.40 s). Hang on the
  hook 0.2 – 0.4 s.
- **Independent check** (a subagent that did not write the code; its own statics, about 68 random hangs): forces within 1 %.
  It found five faults, all fixed: with "equalised" / "dnv" Rigging's row left out C3's marked rating (green where C3 is
  red); a lift point named like a sling took over its number; "no length levels it" where one does; lengths rounded to 10 mm
  that left 2.3° with two close padeyes; a chain length between two links. Also since then: a lift point below a branching
  sling is refused in words, and a lift point's sling more than 5° off the plumb under a spreader is said.

**Left open**
- `planned_by` for sets with **only** slings round a part (3 or more, "equalised" / "dnv") leaves out the same marked rating in
  Rigging's row; the gear window has it. Not changed here ("same numbers as before") – a small fix for the lead to plan.
- A shackle between a chain and the hook's link is not counted in the leg's length (as for slings round a part).
- On a load with several cranes both kinds stay refused, as briefed.
- Not looked at on Windows or with a graphics card. The clicks were tried once by hand on the pump skid's real padeyes (hole =
  point, face = sling, taken hole and full set refused in words); no test of its own yet – the test beam has no hole,
  0656b's test model brings one.

**Runs:** three. The first `[full run]` (52184305125): green at the first try, 14.8 min; a second one after the
merge train stopped on two tests that failed whatever tasks rode, both mended here: `ui_test_hide_later.py` (and
`ui_test_ball_ends.py`) left the app's pick level on Part for the next test in the job, and the PC check's exploded views now
sets its own level (on a PC with the row on Part it would have failed too); the Windows pieces' target is 7.6 min, so the
planned run is 9.6 min and no longer exactly the allowed 10. That second run (52284101441) was red: the PC check's
stored list was not written again after its line changed (my miss), and `lessoni` ("Show me still does the step", seen at
random before; 40/40 here); the third (52287659082) is green, 14.5 min. **Model:** Opus · Medium – right. **Subagents:** one (the independent check).

## Report – 0656b

**Done.** The card, the test model, two tour stops, the PC-check line, the function's entry and the guide section.

**What changed**
- Lifting gear window: card **Padeye + sling round a part** (`core/lifting_set.padeye_round_set`): crane hook, master link,
  web sling 2 t × 5 m choked with pads, 10 mm chain (4 m, shortened by Put on) with a 3.25 t bow shackle and a lift point.
  After the card the window says to click the padeye's hole, then the part.
- Test model `test_mixed.step` (`tools/make_test_mixed.py`): an invented pipe spool Ø610 × 4.4 m, 1 t, a flange at each end,
  a padeye with a Ø20 hole on one end, on two saddles; copies in `tests/data/` and `fresing_render/data/`.
- Tour: `tour_sets/lifting_mixed.py`, two sets (a stop's camera belongs to its set), one to one hook and one under the
  SB-10. PC-check line `lifting.mixed`, function `lifting.wrap_mixed`, guide section `lifting-wrap-mixed` with a picture.
- Under the beam the set is not the new card: it is *Beam + 2 slings round a part* with sling B taken off and a chain added,
  because a card under one hook cannot be turned into a set with both legs on a spreader's two padeyes.
- How it hangs and is rated is 0656a's and unchanged.

**Tested** (4-core web machine, no graphics card)
- PC-check line OK; 16 s in all (card to hung: one hook 8.8 s, first use of the gear shapes included; under the beam 2.2 s).
- Both tour stops' checks: level within 0.4°, no red or amber check, one hook rated 2.24 t for the 1 t spool.
- `test_lifting_mixed_app.py`: 5 new (the card, the two copies of the model, both clicks to hung, a taken hole and a full set
  refused in words) – the click test 0656a left open.
- The guide picture is the real app's window after Put on. The clicks in it, in the tour and in the PC check are the
  window's own ray (`pick_ray`), not mouse events.

**Left open** – nothing new. 0656a's open points stand.

**Runs:** the first full run was green after one job that hung on GitHub's checkout was re-run. Then two trains landed; merging
`main` needed the generated tour list made again by hand, which gave only a lane run, so a second `[full run]` followed
(with the set order 609 → 609.4, which a set of the vessel's cranes already had). It was green after re-running a hung
checkout and one failed check of `ui_test_forms.py` ("Make a crane… and the window closes"), which passed the second time –
not from this task's files; worth a look if it is seen again.
**Model:** Sonnet · Medium – right. **Subagents:** none.
