# 0929 – Heavy transporters: two under one load, also in reverse and on a ramp

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Branch:** the session's
**Started by:** lead, 28 Dec 2026, from `tasks/0889c/REVIEW-2nd.md` (the second AI's review of 0889c, with steps for each fault)
**Area:** `core/heavy_drive.py`, `core/heavy_bed.py`, `core/drive_plan.py` (only the piece numbers), `blender/transporter.py`; tests, guide, `changes/0929.md`. **Not:** supports and lashing between bed and load (0889d, waits for his OK on `claude/charming-einstein-aygxxj`: whoever lands second settles)

## Goal

What the film shows with one or two transporters is possible for real: the load never turns by itself, never leans more than allowed and never sinks into a bed. Where a move cannot be done, the app says so.

## What to mend (repeat each first with the review's steps)

1. **Reverse with two.** The second one is looked for only behind the first one's start. The lead ran `heavy_drive.behind` by itself: leader from 0 to −20 m, 10 m apart → the second stays at −10 m, they pass through each other, the load turns by 180°, no word. In reverse the rear one leads: work out its way first, the front one follows; also back and forth in one drive, and sideways (crab).
2. **"May lean 0°" and two beds on a ramp.** Each bed keeps to its own stroke after the shared sum (review: 0.50 m apart in height, 2.86° of lean, no warning). Both get heights that go together; what the stroke cannot do is said with the number, at Build and in the panel.
3. **Taking a load while the bed leans.** The gap is measured once and the rise followed at the bed's middle (review: 51 mm of bed inside the box). The touch is worked out at every picture where the bed's height or lean changes; the load then turns with the bed or the app says it touches at one end first.
4. **Every piece has its own number.** Read by the lead: `prepared` fills the number of the piece before with the next one's (`number += [i] * …`), so the first piece of a drive is not found.
5. **Two things picked that do not belong together** (one on the bed, one 40 m away) travel as one. Only what stands on the bed or on something that does goes along; the rest is named in one line.
6. **Guide and panel say the same:** slower with a load (the guide says so, the drive does not do it), and the load for each axle line beside what it may carry, marked "estimate" where it is one.

## Done when

- [ ] Each of the six as a test that fails before
- [ ] 200 random drives with two transporters (forward, reverse, both, ramps, uneven ground, every steering program): distance apart to 5 mm, the load's lean within what is allowed or a warning, no bed inside the load
- [ ] A tour stop or the example shows two transporters driving in reverse with one long load
- [ ] One green `[full run]`, `changes/0929.md`, report, queued (no OK needed: nothing new to look at)

---

## Report (filled in by the chat that did the task)
