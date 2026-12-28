# 0926 – Lift points and slings in one set: what the second AI found, mended

**Who:** worker · **Model:** Opus · effort Medium (four known faults, each with its steps) · **Status:** open – can start · **Branch:** the session's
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

- [ ] Each fault 1 – 4 has a test that fails before and passes after; 2 is tested over 200 random sets and every unit choice: hung with the lengths **read out of the words**, the load is level within the limit that is promised
- [ ] Sets with only lift points or only slings round a part give the same numbers as before, bar fault 4
- [ ] Real app: the 0.85 t beam of the review: Put on, Hang, Rigging and Check say the same
- [ ] An older project with such a set opens and says the new, right rows
- [ ] One green `[full run]`, `changes/0926.md`, report, queued

The independent look afterwards is the second AI's (`AGENTS.md`).

---

## Report (filled in by the chat that did the task)
