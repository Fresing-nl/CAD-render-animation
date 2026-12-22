# 0829 – Independent review of what was merged from 0.2.594 on (0829a – 0829c, findings only)

**Who:** three workers side by side · **Model:** Opus · effort Medium · **Status:** open – all three can start
**Started by:** lead, 22 Dec 2026. The second AI's review after each merge (CLAUDE.md, "Saving usage") has not run once: no `REVIEW-2nd.md` exists. The owner has usage to spare this week.
**Area:** findings only: `tasks/0829/<a|b|c>/`, this file, the TASKS.md row. No app code, no version, no `[full run]`; pushes `[skip ci]`.

## The three parts

| Part | Merged tasks | Look hardest at |
| --- | --- | --- |
| **0829a Lifting and cranes** | 0655a – e, 0657a – d, 0735, 0748, 0807a, 0812, 0816, 0817, 0623d, 0813 and 0824 once merged | **a rating or a check that reads too good.** Hand calculations with sources, not the app's own functions; the gear window, the sheet and the 3D page say the same number |
| **0829b Places** | 0624a – d, 0625a – d, 0628a – c, 0629a – c, 0630a – b, 0632, 0638, 0797, 0801, 0802, 0814 | undo after every tool, save and open, a model of 25,000 parts, two tools after each other, the picture against the 3D view |
| **0829c App and motion** | 0751 – 0754, 0759 – 0762, 0767 – 0769, 0776 – 0780, 0783 – 0787, 0790 – 0792, 0809 – 0811, 0821 – 0823, 0532e | crashes, lost work, Windows-only paths, the merge train's tools, files saved half way, the Client view's lock |

Take only what is on `main` when you start. A task that is not merged yet: leave it out and say so.

## How (as 0551 and 0668)

1. Per merge: its report, its diff, its open points. Then hunt for wrong results, actions that touch every part, undo faults, words that promise something else, missing guide / tour / PC-check entries, saved fields not in `fields.json`.
2. **Prove each finding** with a small test, a real-app script or the shortest repeat. Not proven = "suspected", in a list of its own.
3. Check that a later merge has not repaired it already. Known open points of a report are no new findings: count them, do not repeat them.
4. At most 2 helper agents, each on merges it reads fresh. Repeat the worst findings yourself.
5. Worst first: 1 wrong result or lost work · 2 crash · 3 slow · 4 words and small things.

## Done when (each part)

- [ ] **In short** for the owner, at most 10 lines
- [ ] findings with proof, scripts and outputs in `tasks/0829/<part>/`
- [ ] fix rows grouped by file set: title, files, waits for, model · effort, so the lead can brief them side by side
- [ ] what was reviewed and what not

---

## Report – 0829a (each part adds its own section)

_Not started._
