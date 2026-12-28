# 0926 – Lift points and slings in one set: what the second AI found, mended

**Who:** worker · **Model:** Opus · effort Medium (four known faults, each with its steps) · **Status:** done · **Branch:** the session's
**Started by:** lead, 28 Dec 2026, from `tasks/0656a/REVIEW-2nd.md` (the second AI's review of 0656a; the lead read the lines it names: they say what it says)
**Area:** `blender/lifting_wrap.py`, `core/lifting_mixed.py`, `core/gear_points.py`, `blender/gear_window.py`, one tooltip in `props.py`; in `blender/lifting_rig.py` **only `_point_row`**
(0852m works in that file now: whoever lands second settles it); tests, `changes/0926.md`, guide where a sentence changes.
**Not:** the lift's path, its start and end (0852m), `planned_by` in Rigging's row for sets with only slings round a part (0852m point 6), the ship's rows (0858e)

## Goal

A set with lift points and slings round a part says the truth: no green row on a slack sling, no length that does not level the load, no shackle that is not in the set, and a spreader kept in the
project works like one from the library.

## What to mend (repeat each one first; the steps stand in the review)

1. **A slack sling shows green.** `_point_row`: a leg that is not taut gives "slack – it carries nothing" and "Within entered limits". It becomes amber, as the solver's own row
   (`core/lifting_mixed.py`: "its sling is slack", "warn"), in Rigging, at Check and on the sheet. The row "Lift points" takes the worst of its parts.
2. **A length that is offered must level the load as it is written.** The words go through the user's units (`core/units_text.py`), which may round once more after the check: 2.025 m was tried, 2.02 m said, and the
   load hangs 2.27° off. The number that is said is the number that was tried, in every unit choice (metres with 1 – 3 decimals, mm, feet and inches): try what the words will say, or say as many decimals as it needs.
   0852m offers these lengths with one click: the exact value goes into the field, not the rounded one.
3. **A shackle that is not there.** A sling put straight on a lift point has no shackle; Hang on the hook draws one all the same (30 mm pin in an 18 mm hole). Put on and Hang draw the same: no shackle in the set, none in the
   picture. What the sling's end then hangs in must look right. And say it when an end cannot go through the hole.
4. **A spreader kept in the project** ("Use once", or saved in the project) is refused by Put on: "The spreader has no bottom padeye 1". `gear_points.refusal` calls `wrap_refusals` without the project's `lookup`. Look for
   every other call without it. Sets with only slings round a part have the same fault.
5. **The smaller points of the review:** the tooltip of Leg (a mixed set measures eye to eye); the test that accepts an empty message for no shackle and for a limit of zero; the sum of vertical forces checked in the hangs that leave it out.
6. **A load made with Box… is never seen by the clash check** (TASKS.md, "Problems found", 22 Dec). Repeat it first; mend it when it is still so and small, else say so in the report.

## Done when

- [x] Each fault 1 – 4 has a test that fails before and passes after; 2 is tested over 200 random sets and every unit choice: hung with the lengths **read out of the words**, the load is level within the limit that is promised
- [x] Sets with only lift points or only slings round a part give the same numbers as before, bar fault 4
- [x] Real app: the 0.85 t beam of the review: Put on, Hang, Rigging and Check say the same
- [x] An older project with such a set opens and says the new, right rows
- [x] One green `[full run]`, `changes/0926.md`, report, queued

The independent look afterwards is the second AI's (`AGENTS.md`).

---

## Report (filled in by the chat that did the task)

**Result (28 Dec 2026): all six points are mended.** Each of the faults 1 – 4 and 6 was repeated on the version before (0.2.704) with
the new tests: they fail there and pass now. All numbers below: the 4-core web machine and GitHub, not the owner's PC.

**What changed**
1. **Slack sling:** amber with "slack – it carries nothing" in Rigging and at Check, and the row "Lift points" with it. A sling that
   would also be over its limit stays red and says "now slack". An older project's stored row is read right when it is opened: no new
   Hang, the project is not changed. Its old "would level it" length is not repeated: "press Hang on the hook again for the length".
2. **Offered length:** the length is written in the user's units first, read back out of those words, hung, and only then said. When the
   user's decimals do not do, the words show more of them. 200 random sets x 11 unit choices (metres with 0 – 3 decimals,
   comma, mm, km, feet, feet + inches in 1/16 and 1/2): **none hangs more than 1° off with the length as it reads.** Before: in the first
   15 sets 24 of 77 offered lengths did not level the load, the worst seen 14° off.
3. **No shackle:** none drawn. The sling's own end goes through the hole and round the steel over it, the same by Put on and by Hang
   (looked at in pictures of a chain and a wire sling on the padeye of the test spool). A chain's link, a rope's eye or a web sling's
   bunched eye that is thicker than the hole is red: "… does not go through the hole – put a shackle between"; Put on then draws
   nothing, as with a shackle that does not fit. A box load keeps its welded lug. Under a spreader the padeye keeps its own shackle.
4. **Spreader kept in the project:** Put on, a drop or a paste on the canvas, the plan's gear list and the walk of a lift with two
   cranes read the project's own gear. A copy of the SB-10 kept in the project gives the library one's forces (within 0.1 %).
5. **Smaller:** the tooltip of Leg says both ways of measuring; no shackle and no WLL each have their own words and test (new: "the
   WLL of its sling is not known – it is not judged"); the vertical forces are summed up in the strap tests too.
6. **Clash check:** it was still so. A load made with Box… is in it now (Free way, the film's check and Review see it too). The three test
   tours with such loads still give 0 clashes.

**Tested:** new `test_lifting_mixed_0926.py` (+ `_b`, `_c`, `_d`: 50 sets each, about 2.5 min a file) and `_0926_app.py`, one test in
`test_clash.py`; new real-app test `tools/ui_test_lifting_mixed.py` (the review's 0.85 t beam: window, Rigging, Check and sheet, the length
typed as it reads: 39° off -> 0.08°; without shackles): 16 of 16, 46 s. The older tests of sets with only lift points or only slings round
a part pass unchanged.

**Runs:** one `[full run]` (52377141322 on `ee51c5749`): green at the first try, 15.5 min. No lane runs, no re-runs.

**For the lead**
- `lifting_rig.py`: besides `_point_row` one line in `result()` (it reads the older rows). For 0852m: `Mixed.levels` is the exact length to put
  into Leg, `Mixed.said` its words (`tasks/layout/0926.md`).
- **Open 1:** a set with *only* lift points and no shackle still gets a 30 mm shackle drawn by Hang on the hook (the older way of drawing;
  outside this brief, which keeps those sets as they are).
- **Open 2:** when a load hangs almost on end (75° in a test set-up of mine), Above the load does not leave room for the end that hangs down: Hang then
  refuses with "would hang … into the ground: hoist the hook up at least …". Seen while testing, not new, not changed.
- **Open 3:** a chain put straight in a hole far from the plate's edge is drawn with a connecting link long enough to reach round
  that edge (12 cm on the test spool); the app does not say that such a link is unusual.

**Model:** Opus · Medium, right for this. No subagents.
