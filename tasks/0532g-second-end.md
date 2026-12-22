# 0532g – Cable-lay: the second end over the quadrant, on the one cable

**Who:** worker · **Model:** Opus · effort High (pieces as subagents: B Sonnet · Medium, C and D Opus · Medium) · **Status:** running · **Branch:** `claude/zen-rubin-zit66o`
**Started by:** lead, 22 Dec 2026 (study 0532: pick 1 A one cable, pick 3 warn, pick 4 pull at stations, note n3; prep P0532g)
**Private vessel:** no. The invented lay line (`tools/make_test_lay.py`) is the only model.
**Area:** new `core/second_end.py`, new `blender/second_end.py`; `blender/paths.py`, `paths_sea.py`, `spool.py`, `props.py` (four fields), `lay_stations.py`, `core/lay_line.py`, `core/lay_list.py`, `lay_window.py`, `ops_lay_window.py`, `ui_lay_window.py`, `ui_paths.py`, `ops_paths.py`; tests; tour, PC check, functions, guide
**Not:** `animation.py`, `joints.py` (0803a runs there) · a winch wire on the end · a curved route or layback (0532f) · the first-end pull-in (0532h) · anything of the private vessel

## Goal

At the end of a lay the cable's second end comes off the carousel, runs through the line, goes over the quadrant, is lowered with it and let go on the seabed: on the same one cable, with clicks.

## Owner's answers (22 Dec 2026)

- **1 and 2: you type the metres paid out, and the rest stays on the carousel**, as if the cable was cut there. OK.
- The other questions of `tasks/0532g_prep/DESIGN.md` were not put to him one by one; the lead takes the ★: **3** the app works out how far the vessel goes on while the quadrant goes down, so the pull at the seabed stays the same, with a tick to do it by hand · **4** one plain line "nothing holds the end here", Build goes on · **5** nothing lifts the quadrant on the test ship: plain joints · **6** 0772's lesson `second_end` changes to the one cable with the new buttons.

## Background

- 0532e (the Lay line window, 0.2.624) and 0772 (the lessons, 0.2.621) are merged. The prep was written before both: check its "Today's app" table on `main` first, and read 0772's **report** (its lesson uses `test_moving` with a stand-in for the quadrant, not the lay line).
- DESIGN.md has the measurements, the steps and clicks, the interfaces, the saved fields and the risks. The prototype does the whole job (651 of 651 frames, length constant within 0.01 mm): take `core/second_end.py`, `blender/second_end.py` and the tests from `prep/0532g-second-end`. Its `paths_sea.py` part hands a shortened wheel list through a module variable: rewrite that as an argument.
- `tasks/0532g_prep/scene.py` sets up and animates the job; `probe_cases.py` measures one case.

## Do

**Design first:** copy DESIGN's "Interfaces" and "Pieces" into this file and commit before any subagent starts.

1. **Piece A – the engine (you, first).** The three states by metres paid out; `add_later`, `comes_off`, `hold`, `unhold`, `forget` with plain refusals; carousel, followers and coil stop when the end is off; letting go of the held end. Then:
   - **the pick-up:** the quadrant takes the cable when the hanging curve touches it (today 5 frames late, a 0.28 m jump);
   - **the vessel's distance while lowering** (answer 3);
   - a quadrant above the chute's top: the sentence says to lower the quadrant, not "350° round the chute";
   - things riding on the cable keep their place after the end is off;
   - the top pull reads "–" once the cable lies on the seabed; check today's let go for the same fault.
2. **Piece B – panel and words** (after A): "The end comes off after … m" in the start's box, "Hold the end here" and "Holds the end from … m" on the quadrant's row, "Vessel goes on: … m" after the hold, Let go for this end, answer 4's line, tooltips. The panel stays still; one undo step per button.
3. **Piece C – the Lay line window** (beside B): the row "Quadrant – second end", proposed by Find stations, and the block under the list.
4. **Piece D – pulls and independent tests** (beside B), by an agent that did not write A: stations behind the end leave the table; paying back in through the hold and the off; two tensioners with grips; another water depth and diameter; a model update; save and reopen; the render queue; a changed animation time; undo after each button.
5. **Measure** before and after: Build of the 26 s job (prototype 1.8 – 2.1 s), a plain 26 s lay (1.5 s; must stay), one pose (16 – 37 ms), the same beside the Stress model.
6. PC-check line `cables.second_end`; function entry `paths.second_end`; tour stop in the `lay` set (0 clashes); guide section `#second-end`; search words; a guide question; the lesson (answer 6) with its pictures.

## Done when

- [ ] one cable item does the whole job; every frame has a path; its length from the off to the end constant within 1 mm
- [ ] no jump: the shape moves less than 0.15 m a frame at the pick-up, the hold, the let go and the settling
- [ ] the end stays on one spot of the quadrant within 1 mm; carousel, arm and sheaves stand still once the end is past
- [ ] lowering: no pile and no "too short" without typing a distance, also at 15 and 30 m of water
- [ ] posed by hand = built within 1 mm; saved and reopened the same; changed animation times still hold and let go right
- [ ] all of it with clicks, from the panel and from the Lay line window; every refusal says what to do
- [ ] Build never refuses because of a bend or a pull
- [ ] the existing cable, drum, lay and grip tests green; the four fields in `fields.json`; `since="next"`
- [ ] one green `[full run]`, `changes/0532g.md`, report with an "Owner's check" line (it also says whether his private demo kit must be run by hand), queued for the merge train
- [ ] a clip of the whole job in `tasks/0532g/` for the owner (no OK needed before queueing)

---

## Report (filled in by the chat that did the task)

_Not started._
