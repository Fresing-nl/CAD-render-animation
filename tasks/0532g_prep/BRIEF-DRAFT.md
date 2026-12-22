# DRAFT – lead review (prep 0532g, 22 Dec 2026) – not a brief yet

# 0532g – Cable-lay: the second end over the quadrant on the one cable

**Who:** worker · **Status:** open · **Branch:** `task/0532g-second-end`
**Started by:** lead, <date> (study 0532: pick 1 A, pick 3 warn ★, pick 4 stations ★, note n3; prep 0532g 22 Dec)
**Model:** Opus · effort High (piece B: Sonnet · Medium; pieces C, D: Opus · Medium)
**Waits for:** 0532e and 0772 merged. Read 0772's **report** first (it was empty when this was written).
**Private vessel:** no – the order of the stations comes from the picks table; the invented lay line is the only model.
**Area:** new `core/second_end.py`, new `blender/second_end.py`; `blender/paths.py`, `paths_sea.py`, `spool.py`, `props.py` (three or four
fields), `lay_stations.py`, `core/lay_line.py`, `core/lay_list.py`, `lay_window.py`, `ops_lay_window.py`, `ui_lay_window.py`, `ui_paths.py`,
`ops_paths.py`; new `tests/test_second_end.py`, `tests/test_second_end_independent.py`; additions to `pccheck/lines/motion.py`,
`core/functions/offshore.py`, `tour_sets/lay.py`, `docs/guide/090-motion/060-cables.md`, `docs/SEARCH-WORDS.md`,
`tests/data/guide_questions.json`, `tests/data/compat/fields.json`, `changes/0532g.md`.

## Goal

At the end of a lay the cable's second end comes off the carousel, runs through the line, goes over the quadrant, is lowered with it and let
go on the seabed – on the same one cable, with clicks.

## Owner's picks – read first

Study 0532's picks table. Prep answers (owner, <date>): 1 <…> · 2 <…> · 3 <…> · 4 <…> · 5 <…> · 6 <…> (questions at the end of
`tasks/0532g_prep/DESIGN.md`).

## Today (prep's check on `main`, 22 Dec – check again after 0532e and 0772)

- The start on a carousel cannot be let go, and a quarter disc cannot be clicked into the route (DESIGN "Today's app").
- The prototype does the whole job: take `core/second_end.py`, `blender/second_end.py` and the tests from `prep/0532g-second-end`. Its
  `paths_sea.py` part hands a shortened wheel list through a module variable: rewrite that as an argument.
- Its scene and probes are in `tasks/0532g_prep/` (`scene.py` sets up and animates the job; `probe_cases.py` measures one case).

## Do

**Design first:** copy DESIGN's "Interfaces" and "Pieces" into this file and commit, before any subagent starts.

1. **Piece A – the engine (you, first).** The three states by metres paid out; `add_later`, `comes_off`, `hold`, `unhold`, `forget` with plain
   refusals; the carousel, its followers and the coil stop when the end is off; letting go of the held end. Then:
   - **the pick-up:** the quadrant takes the cable when the hanging curve touches it (today 5 frames late and a 0.28 m jump);
   - **the vessel's distance while lowering** (question 3), so the seabed pull stays what it was;
   - **a quadrant above the chute's top:** the sentence says to lower the quadrant, not "350° round the chute";
   - riders on the cable keep their place on it after the end is off;
   - the top pull reads "–" once the cable lies on the seabed; check today's let go for the same fault.
2. **Piece B – panel and words** (after A): the start's box ("The end comes off after … m"), the quadrant's row ("Hold the end here", "Holds the
   end from … m"), the speed joint's line after the hold ("Vessel goes on: … m"), Let go for this end, the note of question 4, tooltips. The
   panel stays still. Every button has one undo step.
3. **Piece C – the Lay line window** (beside B): the row "Quadrant – second end", proposed by Find stations, and the block under the list.
4. **Piece D – pulls and independent tests** (beside B): stations behind the end leave the table; tests by an agent that did not write A:
   paying back in through the hold and the off, two tensioners with grips, another water depth and Ø, a model update, save and reopen, the
   render queue, a changed animation time, undo after each button.
5. **Measure** (before / after): Build of the 26 s job (prototype 1.8–2.1 s; cable 0.6–0.8 s), a plain 26 s lay (1.5 s; must stay), one
   pose (16–37 ms), the same beside the stress model.
6. PC-check line `cables.second_end`; function entry `paths.second_end`; tour stop in the `lay` set (0 clashes: the quadrant must pass clear
   of the chute and the hull); guide section `#second-end`; search words (second end, quadrant, lowering); a guide question; the lesson per
   question 6. Old project: opens without a crash – nothing more before the baseline.

## Done when

- [ ] one cable item does the whole job; every frame has a path; its length from the off to the end constant within 1 mm
- [ ] no jump: the shape moves less than 0.15 m a frame at the pick-up, the hold, the let go and the settling of the test job
- [ ] the end stays on one spot of the quadrant within 1 mm; carousel, arm and sheaves stand still once the end is past
- [ ] lowering: no pile and no "too short" on the test job without typing a distance (question 3), also at 15 and 30 m of water
- [ ] posed by hand = built within 1 mm; saved and reopened the same; an animation with changed times still holds and lets go right
- [ ] all of it with clicks, from the panel and from the Lay line window; every refusal says what to do
- [ ] Build never refuses because of a bend or a pull (pick 3)
- [ ] the existing cable, drum, lay and grip tests green
- [ ] the four settings in `fields.json`; `since="next"` on new entries; `changes/0532g.md`
- [ ] lane runs; **one `[full run]`** green; report pushed; queued for the merge train
- [ ] report with an **"Owner's check"** line; says whether his private demo kit must be run by hand (`paths.py`, `spool.py` changed)
- [ ] TASKS.md: this row done; **0532h can be briefed (lead)**

## Not in this task

A winch wire on the end (question 4), a curved route, layback or tension steps during a lay (0532f), the first-end pull-in (0532h), anything of
the private vessel.

---

## Report (filled in by the chat that did the task)
